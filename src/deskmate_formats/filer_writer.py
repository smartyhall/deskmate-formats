"""Bounded, opt-in record appender for measured DeskMate 3.05 Filer databases.

The writer implements one measured operation only: append a single record to the
last DATA page of a database whose DATA table already exists, whose page chain
the strict reader accepts, and whose index fits on one page. It rewrites the
DATA stream terminator, the directory record count and next-ID token, and one
six-byte index tuple. It never invents pages, never renumbers existing rows and
never rewrites schema, LAYOUTS or GRAPHICS bytes.

Measured basis (docs/research/filer-lifecycle-20261129.md):

- A record is ``0x80``, one ID byte, the fields joined by ``0x01``, then
  ``0x01 0x02``; the live row stream ends with a single ``0x03``.
- Every measured Filer database numbers its first record ``16`` and its
  ``next-ID`` token is ``16 + live row count``. The token is not a free-list
  high-water mark.
- An insert appends the row physically and places its tuple in collation order.
  This module cannot compare application collation, so the caller supplies the
  ordinal and owns that claim; the default appends after every existing tuple.

This is not a general Filer writer and it is not a supported profile of the
shared reader. Every refusal is a named code.
"""
from __future__ import annotations

from . import database, filer

FIRST_RECORD_ID = 16
ROW_MARKER = 0x80
ROW_TERMINATOR = b'\x01\x02'
ROW_LIST_END = b'\x03'
INDEX_ENTRY_SIZE = 6


class FilerWriteError(ValueError):
    """A refused writer request; `code` is stable and publishable."""

    def __init__(self, code, message):
        self.code = code
        super().__init__(f'{code}: {message}')


def _refuse(condition, code, message):
    if not condition:
        raise FilerWriteError(code, message)


def _encode_field(value, column, position):
    try:
        raw = value.encode('ascii') if isinstance(value, str) else bytes(value)
    except UnicodeEncodeError as error:
        raise FilerWriteError('unsupported_field_value',
                              f'field {position} is not ASCII') from error
    _refuse(all(0x20 <= byte <= 0x7E or byte == 0x00 for byte in raw), 'unsupported_field_value',
            f'field {position} is not printable ASCII')
    _refuse(b'\x01' not in raw and b'\x02' not in raw and b'\x03' not in raw
            and b'\x80' not in raw, 'unsupported_field_value',
            f'field {position} contains a framing byte')
    _refuse(len(raw) <= column.width, 'field_too_wide',
            f'field {position} is {len(raw)} bytes; column {column.name} allows {column.width}')
    if column.kind == 'N':
        _refuse(all(0x30 <= byte <= 0x39 for byte in raw), 'unsupported_field_value',
                f'numeric column {column.name} accepts digits only')
    return raw


def encode_row(record_id, fields, columns):
    """Return one measured row: marker, ID byte, joined fields, terminator."""
    _refuse(0 <= record_id <= 0xFF, 'unsupported_record_id',
            'the measured row framing carries the ID in one byte')
    encoded = [_encode_field(value, columns[i], i) if i < len(columns) else value
               for i, value in enumerate(fields)]
    _refuse(len(encoded) == len(columns), 'field_count_mismatch',
            f'row has {len(encoded)} fields; schema has {len(columns)} columns')
    body = b'\x01'.join(encoded)
    return bytes([ROW_MARKER, record_id]) + body + ROW_TERMINATOR


def _data_stream_end(data, table):
    """Offset of the live row-list terminator after the last physical row."""
    if table.rows:
        return table.rows[-1].end
    return table.data_pages[0] * database.PAGE_SIZE


def _write_index_tuple(data, table, entry):
    """Place one tuple at `entry` ordinal inside the last used index group."""
    populated = [group for group in table.index_groups if group.entries]
    if not populated:
        offset = table.index_page * database.PAGE_SIZE + database.INDEX_HEADER_SIZE
        _refuse(not any(data[offset:offset + INDEX_ENTRY_SIZE]), 'unsupported_index_state',
                'the first index slot of an empty table is not clear')
        data[offset:offset + INDEX_ENTRY_SIZE] = entry
        return offset
    group = populated[-1]
    room = database.INDEX_GROUP_CAPACITY - len(group.entries)
    _refuse(room >= 1, 'index_group_full',
            'the measured index group is full; a second group is unmeasured for this writer')
    offset = group.entries[-1].index_offset + INDEX_ENTRY_SIZE
    _refuse(not any(data[offset:offset + INDEX_ENTRY_SIZE]), 'unsupported_index_state',
            'the slot after the last measured tuple is not clear')
    data[offset:offset + INDEX_ENTRY_SIZE] = entry
    return offset


def append_record(source, fields, *, index_position=None):
    """Return `source` bytes with one record appended, or raise FilerWriteError.

    `index_position` is the ordinal the new tuple takes in the table's own
    order. Only the last position is measured; any other value is refused
    because this module cannot establish the application's collation.
    """
    data = bytearray(source)
    snapshot = filer.parse_bytes(bytes(data))
    _refuse(snapshot.data[:4] == b'\x03FIL', 'unsupported_schema', 'not a measured Filer container')
    table = snapshot.table('DATA')
    _refuse(index_position in (None, len(table.entries)), 'unsupported_index_position',
            'only appending after the last measured tuple is supported')

    record_id = FIRST_RECORD_ID + len(table.rows)
    row = encode_row(record_id, fields, table.columns)
    last_page = table.data_pages[-1]
    end = _data_stream_end(bytes(data), table)
    page_limit = (last_page + 1) * database.PAGE_SIZE
    _refuse(end + len(row) + len(ROW_LIST_END) <= page_limit, 'data_page_full',
            f'the row needs {len(row)} bytes and only {page_limit - end - 1} remain on page {last_page}')

    data[end:end + len(row)] = row
    data[end + len(row):end + len(row) + 1] = ROW_LIST_END

    count = len(table.rows) + 1
    for index, value in ((4, count), (6, FIRST_RECORD_ID + count)):
        token = f'{value:05d}'.encode('ascii')
        at = table.token_offset(index)
        _refuse(at + 5 <= len(data), 'unsupported_layout', 'directory token outside the file')
        data[at:at + 5] = token

    entry = last_page.to_bytes(2, 'little') + (end - last_page * database.PAGE_SIZE).to_bytes(2, 'little') \
        + record_id.to_bytes(2, 'little')
    _write_index_tuple(data, table, entry)

    result = bytes(data)
    check = filer.parse_bytes(result)
    written = check.table('DATA')
    _refuse(written.record_count == count, 'writer_verification_failed', 'record count did not advance')
    _refuse(written.rows[-1].offset == end, 'writer_verification_failed', 'appended row not where written')
    _refuse(written.rows[-1].record_id == record_id, 'writer_verification_failed', 'appended ID mismatch')
    _refuse(len(written.entries) == len(table.entries) + 1, 'writer_verification_failed',
            'index entry not appended')
    return result
