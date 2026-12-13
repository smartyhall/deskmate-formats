"""Bounded, opt-in record appender for one measured DeskMate 3.05 Filer profile.

The writer implements one measured operation only: append a single record to a
database whose DATA table holds exactly one ``K`` column, whose DATA area is one
page, and whose index fits on the first page. It rewrites the DATA stream
terminator, the directory record count and next-ID token, and the six-byte
tuples from the asserted insertion position to the end of the populated index
group (one new tuple plus any tuples shifted by it). It never invents pages,
never renumbers existing rows and never rewrites schema, LAYOUTS or GRAPHICS
bytes.

Measured basis (docs/research/filer-lifecycle-20261129.md):

- A record is ``0x80``, one ID byte, the fields joined by ``0x01``, then
  ``0x01 0x02``; the live row stream ends with a single ``0x03``.
- Every measured Filer database numbers its first record ``16`` and its
  ``next-ID`` token is ``16 + live row count``. The token is not a free-list
  high-water mark.
- An insert appends the row physically and places its tuple in collation order.
  This module cannot compare application collation, so for a nonempty table the
  caller asserts the tuple's final position. Any position in the populated
  group is accepted, and tuples after it shift up by one slot; the writer only
  checks that the shift stays inside that group's six-byte-slot capacity. A
  position in an earlier populated group is refused, and so is a missing
  assertion. Placement is a structural extrapolation, not a native-accepted
  result: FR-01B measured native acceptance for appending after the last tuple
  and for a key that sorts first, and the empty-to-one QRECORD file (G21) for
the empty table.

The measured profile is pinned rather than inferred. Every source state is
checked before any byte is constructed, and the finished result is re-read and
compared with the source outside the bytes the operation owns.

`fields` is the value of the single measured column: either the `str` or
`bytes` value itself, or a one-element `list`/`tuple` of it. Any other object
— a mapping, set, `bytearray`, generator, number or `None` — is refused as
`unsupported_field_type`, and so is a non-string element inside a sequence.
The declared `FTXT_A` width is pinned to the measured 22 bytes as well: a
source that declares any other width is refused with `unsupported_schema`, so
this is one measured profile rather than a range of widths. A value may fill its
column exactly (`len(value) == column.width`); one byte more is
`field_too_wide`.

This is not a general Filer writer and it is not a supported profile of the
shared reader. Every refusal is a named code.
"""
from __future__ import annotations

from . import database, filer

FIRST_RECORD_ID = 16
ROW_MARKER = 0x80
ROW_TERMINATOR = b'\x01\x02'
ROW_LIST_END = 0x03
INDEX_ENTRY_SIZE = 6
MEASURED_COLUMN = 'FTXT_A'
MEASURED_COLUMN_KIND = 'K'
MEASURED_COLUMN_WIDTH = 22
MEASURED_TABLES = frozenset({'DBCOLS', 'LAYOUTS', 'DATA'})
COUNT_TOKEN = 4
NEXT_ID_TOKEN = 6


class FilerWriteError(ValueError):
    """A refused writer request; `code` is stable and publishable."""

    def __init__(self, code, message):
        self.code = code
        super().__init__(f'{code}: {message}')


def _refuse(condition, code, message):
    if not condition:
        raise FilerWriteError(code, message)


def _encode_field(value, column, position):
    _refuse(isinstance(value, (str, bytes)), 'unsupported_field_type',
            f'field {position} must be str or bytes, not {type(value).__name__}')
    _refuse(column.kind == MEASURED_COLUMN_KIND, 'unsupported_column_type',
            f'column {column.name} is kind {column.kind!r}; only measured K columns are written')
    try:
        raw = value.encode('ascii') if isinstance(value, str) else bytes(value)
    except UnicodeEncodeError as error:
        raise FilerWriteError('unsupported_field_value',
                              f'field {position} is not ASCII') from error
    # 0x00 is not a measured field byte: native rows shorten by omitting
    # trailing characters, never by embedding NULs.
    _refuse(all(0x20 <= byte <= 0x7E for byte in raw), 'unsupported_field_value',
            f'field {position} must be printable ASCII without NULs or control bytes')
    _refuse(not any(byte in raw for byte in (0x01, 0x02, 0x03, 0x80)),
            'unsupported_field_value', f'field {position} contains a framing byte')
    _refuse(len(raw) <= column.width, 'field_too_wide',
            f'field {position} is {len(raw)} bytes; column {column.name} allows {column.width}')
    return raw


def _field_values(fields):
    """Normalize the caller's field argument without consuming an arbitrary
    iterable: a bare str/bytes is one value, list/tuple is a sequence, and any
    other type is a stable refusal rather than a TypeError or silent coercion."""
    if isinstance(fields, (str, bytes)):
        return (fields,)
    if isinstance(fields, (list, tuple)):
        return tuple(fields)
    raise FilerWriteError('unsupported_field_type',
                          'fields must be str, bytes or a list/tuple of values, '
                          f'not {type(fields).__name__}')


def encode_row(record_id, fields, columns):
    """Return the row bytes and the encoded fields they contain."""
    _refuse(0 <= record_id <= 0xFF, 'unsupported_record_id',
            'the measured row framing carries the ID in one byte')
    _refuse(len(columns) == 1 and columns[0].kind == MEASURED_COLUMN_KIND,
            'unsupported_column_type', 'only the measured single K column is written')
    values = _field_values(fields)
    _refuse(len(values) == len(columns), 'field_count_mismatch',
            f'row has {len(values)} fields; schema has {len(columns)} columns')
    encoded = tuple(_encode_field(value, columns[index], index)
                    for index, value in enumerate(values))
    return bytes([ROW_MARKER, record_id]) + b'\x01'.join(encoded) + ROW_TERMINATOR, encoded


def _scan_rows(data, table):
    """Read the one-page DATA stream physically, without trusting the index."""
    page = table.data_pages[0]
    cursor, limit, rows = page * database.PAGE_SIZE, (page + 1) * database.PAGE_SIZE, []
    while cursor < limit:
        marker = data[cursor]
        if marker == ROW_LIST_END:
            return rows, cursor
        _refuse(marker == ROW_MARKER, 'unsupported_data_stream',
                f'unexpected byte 0x{marker:02x} in the DATA stream at {cursor}')
        end = data.find(ROW_TERMINATOR, cursor + 2, limit)
        _refuse(end >= 0, 'unsupported_data_stream', 'row without a terminator')
        body = data[cursor + 2:end]
        rows.append({'offset': cursor, 'end': end + 2,
                     'record_id': data[cursor + 1],
                     'fields': tuple(body.split(b'\x01')) if body else ()})
        cursor = end + 2
    raise FilerWriteError('unsupported_data_stream', 'DATA stream has no list terminator')


def _check_profile(snapshot):
    """Refuse every source state outside the measured profile, before writing."""
    _refuse({other.name for other in snapshot.tables} == MEASURED_TABLES,
            'unsupported_schema', 'expected exactly the DBCOLS, LAYOUTS and DATA tables')
    table = snapshot.table('DATA')
    _refuse(len(table.columns) == 1
            and table.columns[0].name == MEASURED_COLUMN
            and table.columns[0].kind == MEASURED_COLUMN_KIND
            and table.columns[0].width == MEASURED_COLUMN_WIDTH,
            'unsupported_schema',
            f'expected the measured single {MEASURED_COLUMN} K column of '
            f'{MEASURED_COLUMN_WIDTH} bytes')
    _refuse(len(table.tokens) == 8 and table.tokens[5] == b'000',
            'unsupported_layout', 'expected the measured eight-token DATA descriptor')
    _refuse(len(table.data_pages) == 1, 'unsupported_data_pages',
            'only a single-page DATA chain is measured')
    _refuse(not table.retired_rows, 'unsupported_retired_rows',
            'retained 0x44 rows are outside the measured profile')
    rows, end = _scan_rows(snapshot.data, table)
    _refuse(len(rows) == table.record_count == len(table.entries), 'unsupported_counters',
            'directory count, physical rows and index tuples disagree')
    _refuse([row['record_id'] for row in rows] ==
            [FIRST_RECORD_ID + ordinal for ordinal in range(len(rows))],
            'unsupported_record_ordinals', 'record IDs are not 16 + physical ordinal')
    _refuse(all(rows[index]['end'] == rows[index + 1]['offset']
                for index in range(len(rows) - 1)),
            'unsupported_data_stream', 'physical rows are not contiguous')
    _refuse(table.next_id_candidate == FIRST_RECORD_ID + len(rows), 'unsupported_counters',
            'next-ID token is not 16 + live row count')
    _refuse(len(table.index_groups) == 4, 'unsupported_index_state',
            'expected four measured index groups')
    _refuse(all(group.routing_key == database.INDEX_SENTINEL for group in table.index_groups),
            'unsupported_index_state',
            'key-routed index groups are unmeasured for writing')
    populated = [group for group in table.index_groups if group.entries]
    _refuse(len(populated) <= 1, 'unsupported_index_state',
            'only one populated index group is measured')
    if populated:
        expected = populated[0].entries[0].index_offset
        for entry in populated[0].entries:
            _refuse(entry.index_offset == expected, 'unsupported_index_state',
                    'index tuples are not contiguous from the group base')
            expected += INDEX_ENTRY_SIZE
    by_address = {row['offset']: row for row in rows}
    _refuse({entry.address for entry in table.entries} == set(by_address),
            'unsupported_index_state',
            'index entries and physical rows do not correspond one to one')
    _refuse(all(by_address[entry.address]['record_id'] == entry.record_id
                for entry in table.entries), 'unsupported_index_state',
            'index tuple identifier disagrees with its row')
    return table, rows, end


def _index_slot(table, position):
    """Absolute offset of the tuple slot at `position`, and its group's free room.

    `position` counts tuples in the table's own order; the slot is inside the
    group that already holds that ordinal, so a shift never crosses groups.
    """
    populated = [group for group in table.index_groups if group.entries]
    if not populated:
        return (table.index_page * database.PAGE_SIZE + database.INDEX_HEADER_SIZE,
                database.INDEX_GROUP_CAPACITY, 0)
    seen = 0
    for group in populated:
        if position < seen + len(group.entries):
            base = group.entries[0].index_offset
            return (base + INDEX_ENTRY_SIZE * (position - seen),
                    database.INDEX_GROUP_CAPACITY - len(group.entries),
                    len(group.entries))
        seen += len(group.entries)
    group = populated[-1]
    base = group.entries[0].index_offset
    return (base + INDEX_ENTRY_SIZE * len(group.entries),
            database.INDEX_GROUP_CAPACITY - len(group.entries), len(group.entries))


def _verify(source, result, *, table, end, row, fields, record_id, tuple_offset, entry,
            index_position, group_tail):
    """Re-read the output; it may differ from the source only in owned bytes."""
    owned = sorted([(end, end + len(row) + 1),
                    (tuple_offset, group_tail),
                    (table.token_offset(COUNT_TOKEN), table.token_offset(COUNT_TOKEN) + 5),
                    (table.token_offset(NEXT_ID_TOKEN), table.token_offset(NEXT_ID_TOKEN) + 5)])
    _refuse(len(source) == len(result), 'writer_verification_failed', 'file length changed')
    last = 0
    for start, stop in owned:
        _refuse(source[last:start] == result[last:start], 'writer_verification_failed',
                f'unrelated bytes {last:#x}-{start:#x} changed')
        last = max(last, stop)
    _refuse(source[last:] == result[last:], 'writer_verification_failed',
            'unrelated bytes after the last owned span changed')

    written = filer.parse_bytes(result)
    _refuse({other.name for other in written.tables} == MEASURED_TABLES,
            'writer_verification_failed', 'table set changed')
    after = written.table('DATA')
    _refuse(after.record_count == len(table.rows) + 1
            and after.next_id_candidate == FIRST_RECORD_ID + len(table.rows) + 1,
            'writer_verification_failed', 'record counters did not advance')
    _refuse(len(after.rows) == len(table.rows) + 1
            and len(after.entries) == len(table.entries) + 1,
            'writer_verification_failed', 'row or tuple count did not advance')
    kept = {item.offset: (item.record_id, item.raw) for item in after.rows}
    _refuse(kept.get(end) == (record_id, row), 'writer_verification_failed',
            'appended row is not at the written offset')
    for item in table.rows:
        _refuse(kept.get(item.offset) == (item.record_id, item.raw),
                'writer_verification_failed', 'an existing row changed or moved')
    _refuse([entry.fields for entry in after.rows if entry.offset == end] == [fields],
            'writer_verification_failed', 'appended fields do not re-read as written')
    expected = list(table.entries)
    expected.insert(index_position, None)
    _refuse(len(expected) == len(after.entries), 'writer_verification_failed',
            'tuple count differs from the assertion')
    for position, (before, current) in enumerate(zip(expected, after.entries)):
        if position == index_position:
            continue
        moved = INDEX_ENTRY_SIZE if position > index_position else 0
        _refuse((before.index_offset + moved, before.page, before.in_page_offset,
                 before.record_id)
                == (current.index_offset, current.page, current.in_page_offset,
                    current.record_id),
                'writer_verification_failed', 'an existing tuple changed or moved unexpectedly')
    created = after.entries[index_position]
    _refuse((created.index_offset, created.page, created.in_page_offset, created.record_id)
            == (tuple_offset, table.data_pages[0], end - table.data_pages[0] * database.PAGE_SIZE,
                record_id),
            'writer_verification_failed', 'appended tuple is not where asserted')
    _refuse(result[tuple_offset:tuple_offset + INDEX_ENTRY_SIZE] == entry,
            'writer_verification_failed', 'appended tuple bytes differ')


def append_record(source, fields, *, index_position=None):
    """Return `source` bytes with one record appended, or raise FilerWriteError.

    `fields` is the single column's value: a `str`/`bytes` value or a
    one-element list/tuple of one. `index_position` is the ordinal the new
    tuple takes in the table's own order. For a nonempty table the caller must
    pass it explicitly because this module cannot establish the application's
    collation; any position in the populated group is accepted, and tuples
    after it shift up one six-byte slot. An empty table needs no assertion and
    has exactly one position.
    """
    original = bytes(source)
    table, rows, end = _check_profile(filer.parse_bytes(original))
    if rows:
        _refuse(index_position is not None, 'index_position_required',
                'a nonempty table needs an explicit caller-owned index position')
        _refuse(type(index_position) is int and 0 <= index_position <= len(table.entries),
                'unsupported_index_position',
                f'index position {index_position!r} is outside 0..{len(table.entries)}')
    else:
        _refuse(index_position in (None, 0), 'unsupported_index_position',
                'an empty table has exactly one measured position')
        index_position = 0
    _refuse(index_position <= len(table.entries), 'unsupported_index_position',
            'a new tuple cannot be placed beyond the last populated tuple')
    record_id = FIRST_RECORD_ID + len(rows)
    row, encoded = encode_row(record_id, fields, table.columns)
    page = table.data_pages[0]
    page_limit = (page + 1) * database.PAGE_SIZE
    _refuse(end + len(row) + 1 <= page_limit, 'data_page_full',
            f'the row needs {len(row)} bytes and only {page_limit - end - 1} remain on the page')
    tuple_offset, room, occupied = _index_slot(table, index_position)
    _refuse(room >= 1, 'index_group_full',
            'the measured index group is full; a second group is unmeasured for this writer')
    group_end = tuple_offset + INDEX_ENTRY_SIZE * (occupied - index_position)
    _refuse(not any(original[group_end:group_end + INDEX_ENTRY_SIZE]),
            'unsupported_index_state', 'the slot after the shifted tuples is not clear')

    data = bytearray(original)
    data[end:end + len(row)] = row
    data[end + len(row)] = ROW_LIST_END
    count = len(rows) + 1
    for index, value in ((COUNT_TOKEN, count), (NEXT_ID_TOKEN, FIRST_RECORD_ID + count)):
        token = f'{value:05d}'.encode('ascii')
        at = table.token_offset(index)
        _refuse(at + 5 <= len(data), 'unsupported_layout', 'directory token outside the file')
        data[at:at + 5] = token
    entry = (page.to_bytes(2, 'little')
             + (end - page * database.PAGE_SIZE).to_bytes(2, 'little')
             + record_id.to_bytes(2, 'little'))
    shifted = bytes(data[tuple_offset:group_end])
    data[tuple_offset:group_end + INDEX_ENTRY_SIZE] = entry + shifted

    result = bytes(data)
    _verify(original, result, table=table, end=end, row=row, fields=encoded,
            record_id=record_id, tuple_offset=tuple_offset, entry=entry,
            index_position=index_position, group_tail=group_end + INDEX_ENTRY_SIZE)
    return result
