"""Bounded, opt-in record appender for one measured DeskMate 3.05 Filer profile.

The writer implements one operation: append a single record to a database whose
DATA table holds exactly one ``K`` column of the measured 22-byte width. It
rewrites the DATA stream terminator, the directory record count and next-ID
token, and the six-byte index tuples from the asserted insertion position to the
end of the populated index group. It never renumbers existing rows and never
rewrites schema, LAYOUTS or GRAPHICS bytes.

Measured basis, FR-01 (``filer-lifecycle-20261129.md``) and FR-01C
(``filer-index-boundaries-20261214.md``):

- A record is ``0x80``, one ID byte, the fields joined by ``0x01``, then
  ``0x01 0x02``; the live row stream ends with one ``0x03`` in each DATA page.
- Every measured Filer database numbers its first record ``16`` and its
  ``next-ID`` token is ``16 + live row count``.
- An insert appends the row physically and places its tuple at the position the
  caller asserts. This module cannot compare application collation, so for a
  nonempty table the caller asserts the final position. Native Filer appends a
  new tuple at the end of the open group even when a later key sorts earlier, so
  the assertion is the stored order, not the collated order.
- **Groups fill to their 41-slot capacity, not to 20 tuples.** FR-01C measured
  group occupancy 19, 20 and 21 (one group, all 21 tuples) and 40, 41 and 42
  (41 in the first group, then a second group). The 20-tuple chunking in the
  175-record CARMAINT specimen is that table's sorted-index rebuild, and it is
  not a rule this profile follows.
- **The second index page appears at the 165th tuple, not the 81st.** A page
  holds four groups of 41 tuples; FR-01C measured 164 tuples on one index page
  and 165 tuples over two pages, with the new page appended at the end of the
  file and chained from the first index page.
- **Every routing key stays the sentinel** ``FF…FF 00`` in this profile. A
  finite route needs a declared sort ordinal, which the measured DATA
  descriptor does not have, so the writer never writes one.
- **A full DATA page continues on a new page.** FR-01C measured 127 eight-byte
  rows on the first DATA page and the 128th row at offset 0 of a page appended
  at the end of the file; each page keeps its own ``0x03`` terminator.

The file grows by appended pages only, never by moving existing ones, and the
header's packed-12 chain words and extent marker are rewritten exactly as the
native saves show them. The appended pages, the chain words and the extent
position are derived from the planned layout, not copied from the output, and
the finished result is compared with them and re-read against the source
outside the bytes the operation owns.

The source is validated before any byte is written: each measured table is
declared once, the two 5-digit directory tokens keep their fixed width, the
header carries exactly one extent marker at the file end, populated index
groups are contiguous from the first group and full except the last, and every
tuple names a row that starts inside a page of the DATA chain. A source that
fails any of these is refused with a named code, never repaired.

The live row header is two big-endian bytes: the live marker bit 0x8000 plus a
15-bit record identifier. FR-01G measured a 241st native record at identifier
0x0110 (272), so the allocator skips the low sixteen identifiers of each
256-identifier block: ordinal *n* (zero based) receives
`0x100 * (n // 0xF0) + 0x10 + (n % 0xF0)`. Identifiers 16-255 use the same
bytes as before. The 15-bit live header and 16-bit index tuple structurally
represent IDs 16-32767 (32,752 values), and the measured allocator covers
30,720 live slots within that range: ordinal 30,719 is `0x7FFF` and ordinal
30,720 would be `0x8010`, refused as `unsupported_record_id`. Native trials
observed only IDs 16-255, 272-511 and 528 and established 481 live records;
writing a structurally representable identifier is not a native qualification
claim or a claim about Filer's practical capacity. `encode_row` frames any
structurally valid live ID in 16-32767, while `append_record` accepts and emits
only the measured allocator sequence. The writer does not delete records and
emits no retired-row tombstone; retired `0x44` rows use a measured one-byte ID
header (16-255), extended retired-row framing above 255 is unresolved, and a
source containing any retired row is refused.

`fields` is the value of the single measured column: either the `str` or
`bytes` value itself, or a one-element `list`/`tuple` of it. Any other object
— a mapping, set, `bytearray`, generator, number or `None` — is refused as
`unsupported_field_type`, and so is a non-string element inside a sequence.
The declared `FTXT_A` width is pinned to the measured 22 bytes as well: a
source that declares any other width is refused with `unsupported_schema`. A
value may fill its column exactly; one byte more is `field_too_wide`.

This is not a general Filer writer and it is not a supported profile of the
shared reader. Every refusal is a named code.
"""
from __future__ import annotations

from . import database, filer

FIRST_RECORD_ID = 16
ROW_MARKER = 0x80
ROW_PREFIX = 0x8000
RECORD_ID_BLOCK = 0x100
RECORD_IDS_PER_BLOCK = 0xF0
MAX_RECORD_ID = 0x7FFF
ROW_TERMINATOR = b'\x01\x02'
ROW_LIST_END = 0x03
INDEX_ENTRY_SIZE = 6
PAGE = database.PAGE_SIZE
INDEX_HEADER_SIZE = database.INDEX_HEADER_SIZE
GROUP_BYTES = database.INDEX_GROUP_BYTES
GROUP_CAPACITY = database.INDEX_GROUP_CAPACITY
GROUPS_PER_PAGE = 4
ROUTING_SENTINEL = database.INDEX_SENTINEL
MEASURED_COLUMN = 'FTXT_A'
MEASURED_COLUMN_KIND = 'K'
MEASURED_COLUMN_WIDTH = 22
MEASURED_TABLES = frozenset({'DBCOLS', 'LAYOUTS', 'DATA'})
COUNT_TOKEN = 4
NEXT_ID_TOKEN = 6
END_OF_CHAIN = 0xFF8
EXTENT_MARKER = 0xFFF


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


def record_id_for_ordinal(ordinal):
    """Return the measured Filer identifier for a zero-based live ordinal.

    FR-01G observed native IDs 16-255 for the first 240 live records and the
    241st record at 0x0110 (272): the low sixteen identifiers of each 256-ID
    block are skipped. Block starts 16, 272 and 528 were observed natively
    through 481 records; higher ordinals follow the same measured formula but
    are not natively qualified.
    """
    _refuse(type(ordinal) is int and ordinal >= 0, 'unsupported_record_id',
            'record ordinal must be a non-negative integer')
    block, slot = divmod(ordinal, RECORD_IDS_PER_BLOCK)
    return block * RECORD_ID_BLOCK + FIRST_RECORD_ID + slot


def encode_row(record_id, fields, columns):
    """Return the row bytes and the encoded fields they contain."""
    _refuse(type(record_id) is int and FIRST_RECORD_ID <= record_id <= MAX_RECORD_ID,
            'unsupported_record_id',
            'the measured live row header carries a 15-bit record identifier 16-32767')
    _refuse(len(columns) == 1 and columns[0].kind == MEASURED_COLUMN_KIND,
            'unsupported_column_type', 'only the measured single K column is written')
    values = _field_values(fields)
    _refuse(len(values) == len(columns), 'field_count_mismatch',
            f'row has {len(values)} fields; schema has {len(columns)} columns')
    encoded = tuple(_encode_field(value, columns[index], index)
                    for index, value in enumerate(values))
    return ((ROW_PREFIX | record_id).to_bytes(2, 'big')
            + b'\x01'.join(encoded) + ROW_TERMINATOR), encoded


# ------------------------------------------------------------------ reading
def _decimal(token, offset):
    _refuse(bool(token) and all(48 <= byte <= 57 for byte in token), 'invalid_metadata',
            f'expected ASCII decimal at {offset:#06x}')
    return int(token)


def _descriptors(data):
    """Read the three measured table descriptors, refusing anything else."""
    cursor, limit, found = PAGE, 2 * PAGE, []
    while cursor < limit and data[cursor] != ROW_LIST_END:
        end = data.find(ROW_TERMINATOR, cursor, limit)
        _refuse(end > 0, 'unsupported_layout', 'missing table descriptor terminator')
        tokens = tuple(data[cursor:end].split(b'\x01'))
        _refuse(len(tokens) >= 8 and tokens[0] == b'T', 'unsupported_layout',
                'unknown table descriptor')
        try:
            name = tokens[1].decode('ascii')
        except UnicodeDecodeError as error:
            raise FilerWriteError('unsupported_layout', 'non-ASCII table name') from error
        for index in (COUNT_TOKEN, NEXT_ID_TOKEN):
            token = tokens[index]
            _refuse(len(token) == 5 and all(48 <= byte <= 57 for byte in token),
                    'invalid_metadata_width',
                    f'directory token {index} is {token!r}; the measured descriptor '
                    'writes exactly five ASCII digits')
        found.append({'name': name, 'offset': cursor, 'tokens': tokens,
                      'data_page': _decimal(tokens[2], cursor),
                      'columns': _decimal(tokens[3], cursor),
                      'count': _decimal(tokens[4], cursor),
                      'next_id': _decimal(tokens[6], cursor),
                      'index_page': _decimal(tokens[7], cursor),
                      'sort_ordinals': tokens[8:],
                      'token_offsets': {index: cursor + sum(len(token) + 1
                                                            for token in tokens[:index])
                                        for index in (COUNT_TOKEN, NEXT_ID_TOKEN)}})
        cursor = end + 2
    _refuse(found and cursor < limit and data[cursor] == ROW_LIST_END, 'unsupported_layout',
            'missing directory marker')
    return found


def _links(data):
    """Every packed-12 header link word, including the extent position."""
    pages = len(data) // PAGE
    return {page: database.page_link(data, page) for page in range(pages + 1)}


def _extent_problems(data):
    """Refuse a header whose extent marker is absent, moved or duplicated.

    The measured header writes ``FF8`` (end of chain) for every page that is not
    linked onward, one ``FFF`` extent word at the index of the page past the last
    page, and nothing else in the link region. A free marker (``FFE``) or a
    second extent word is a state no native save produced.
    """
    pages = len(data) // PAGE
    links = _links(data)
    if links[pages] != EXTENT_MARKER:
        return f'the extent marker is not the header word for page {pages}'
    for page, value in links.items():
        if page == pages:
            continue
        if value == EXTENT_MARKER:
            return f'header word {page} also carries the extent marker'
        if value != END_OF_CHAIN and not 2 <= value < pages:
            return f'header word {page} is {value:#05x}, not end-of-chain or a file page'
    return None


def _chain(data, start):
    pages, page = [], start
    while True:
        _refuse(2 <= page < len(data) // PAGE and page not in pages, 'invalid_chain',
                'cyclic or out-of-file page chain')
        pages.append(page)
        link = database.page_link(data, page)
        if link == END_OF_CHAIN:
            return pages
        _refuse(2 <= link < len(data) // PAGE, 'invalid_chain',
                'unsupported/free/extent marker inside a page chain')
        page = link


def _page_rows(data, page, field_count):
    """Read one page's row stream; it ends with one 0x03 and zero tail bytes."""
    cursor, limit, rows = page * PAGE, (page + 1) * PAGE, []
    while cursor < limit and data[cursor] != ROW_LIST_END:
        _refuse(data[cursor] >= ROW_MARKER, 'unsupported_data_stream',
                f'unexpected byte 0x{data[cursor]:02x} in the DATA stream at {cursor:#06x}')
        end = data.find(ROW_TERMINATOR, cursor + 2, limit)
        _refuse(end >= 0, 'unsupported_data_stream', f'row without a terminator at {cursor:#06x}')
        ident = int.from_bytes(data[cursor:cursor + 2], 'big') - ROW_PREFIX
        _refuse(FIRST_RECORD_ID <= ident <= MAX_RECORD_ID, 'unsupported_data_stream',
                f'invalid record header at {cursor:#06x}')
        body = data[cursor + 2:end]
        fields = tuple(body.split(b'\x01')) if body else ()
        _refuse(len(fields) == field_count, 'unsupported_layout',
                f'row at {cursor:#06x} has {len(fields)} fields, not {field_count}')
        rows.append({'offset': cursor, 'id': ident, 'fields': fields,
                     'end': end + 2})
        cursor = end + 2
    _refuse(cursor < limit and data[cursor] == ROW_LIST_END, 'unsupported_data_stream',
            f'DATA page {page} has no list terminator')
    _refuse(not any(data[cursor + 1:limit]), 'unsupported_layout',
            f'DATA page {page} has a nonzero tail after its terminator')
    return rows, cursor


def _groups(data, index_pages):
    groups = []
    for ordinal, page in enumerate(index_pages):
        for index in range(GROUPS_PER_PAGE):
            routing_offset = page * PAGE + 10 * index
            base = page * PAGE + INDEX_HEADER_SIZE + GROUP_BYTES * index
            entries = []
            for slot in range(GROUP_CAPACITY):
                at = base + INDEX_ENTRY_SIZE * slot
                target, offset, ident = (int.from_bytes(data[at + position:at + position + 2],
                                                       'little')
                                        for position in (0, 2, 4))
                if (target, offset, ident) == (0, 0, 0):
                    _refuse(not any(data[at:base + GROUP_BYTES]), 'unsupported_index_state',
                            f'index tuples are not packed from {base:#06x}')
                    break
                entries.append({'tuple_at': at, 'page': target, 'offset': offset,
                                'id': ident})
            groups.append({'page_ordinal': ordinal, 'page': page, 'group': index,
                           'base': base, 'routing_offset': routing_offset,
                           'routing': data[routing_offset:routing_offset + 10],
                           'entries': entries})
    return groups


def _columns(data, table):
    """Read the measured DBCOLS definitions for one table, by declared position."""
    _refuse(table['columns'] >= 5, 'unsupported_schema',
            'DBCOLS declares fewer than the five measured schema fields '
            '(name, owner, position, width, kind)')
    rows = []
    for page in _chain(data, table['data_page']):
        page_rows, _ = _page_rows(data, page, table['columns'])
        rows.extend(page_rows)
    positions = {}
    for row in rows:
        values = row['fields']
        name, owner, position, width, kind = (values[0].decode('ascii', 'replace'),
                                              values[1].decode('ascii', 'replace'),
                                              _decimal(values[2], row['offset']),
                                              _decimal(values[3], row['offset']),
                                              values[4].decode('ascii', 'replace'))
        _refuse(position not in positions.setdefault(owner, {}), 'unsupported_schema',
                f'duplicate column position {position} for {owner}')
        positions[owner][position] = database.Column(name, width, kind, tuple(values))
    return positions


def _profile(data):
    """Describe the measured structure without accepting anything unmeasured."""
    _refuse(len(data) >= 2 * PAGE and len(data) % PAGE == 0 and data[:4] == b'\x03FIL',
            'unsupported_schema', 'expected a Filer database: whole pages and the FIL header')
    tables = _descriptors(data)
    names = [table['name'] for table in tables]
    _refuse(set(names) == MEASURED_TABLES, 'unsupported_schema',
            'expected exactly the DBCOLS, LAYOUTS and DATA tables')
    _refuse(len(names) == len(MEASURED_TABLES), 'duplicate_table_descriptor',
            'a measured table is declared more than once')
    by_name = {table['name']: table for table in tables}
    columns = _columns(data, by_name['DBCOLS'])
    _refuse(set(columns) == set(MEASURED_TABLES), 'unsupported_schema',
            'DBCOLS does not define every measured table')
    data_table = by_name['DATA']
    _refuse(len(data_table['tokens']) == 8 and data_table['tokens'][5] == b'000',
            'unsupported_layout', 'expected the measured eight-token DATA descriptor')
    _refuse(not data_table['sort_ordinals'], 'unsupported_layout',
            'a declared sort ordinal implies native routing keys, which are unmeasured '
            'for writing')
    _refuse(data_table['columns'] == 1, 'unsupported_schema',
            'expected exactly one DATA column')
    column = columns['DATA'].get(1)
    _refuse(column is not None and column.name == MEASURED_COLUMN
            and column.kind == MEASURED_COLUMN_KIND and column.width == MEASURED_COLUMN_WIDTH,
            'unsupported_schema',
            f'expected the measured single {MEASURED_COLUMN} K column of '
            f'{MEASURED_COLUMN_WIDTH} bytes')
    data_pages = _chain(data, data_table['data_page'])
    index_pages = _chain(data, data_table['index_page'])
    metadata = {0, 1}
    for name in ('DBCOLS', 'LAYOUTS'):
        metadata.update(_chain(data, by_name[name]['data_page']))
        metadata.update(_chain(data, by_name[name]['index_page']))
    _refuse(metadata.isdisjoint(data_pages) and metadata.isdisjoint(index_pages),
            'invalid_chain', 'a DATA page is shared with another table or the metadata')
    _refuse(not (set(data_pages) & set(index_pages)), 'invalid_chain',
            'a DATA page is also an index page')
    extent = _extent_problems(data)
    _refuse(extent is None, 'invalid_extent_marker', extent or '')
    rows = []
    terminators = {}
    for page in data_pages:
        page_rows, end = _page_rows(data, page, data_table['columns'])
        terminators[page] = end
        rows.extend(page_rows)
    _refuse(not any(row['fields'] and len(row['fields'][0]) > MEASURED_COLUMN_WIDTH
                    for row in rows), 'unsupported_schema', 'a row exceeds the column width')
    groups = _groups(data, index_pages)
    populated = [group for group in groups if group['entries']]
    _refuse(populated == groups[:len(populated)], 'noncontiguous_index_groups',
            'populated index groups are not contiguous from the first group')
    for group in groups:
        _refuse(len(group['entries']) <= GROUP_CAPACITY, 'unsupported_index_state',
                f'index group {group["group"]} of page {group["page"]} exceeds '
                f'{GROUP_CAPACITY} tuples')
        _refuse(group['routing'] == ROUTING_SENTINEL, 'unsupported_index_state',
                'key-routed index groups are not the measured profile of this table')
    for group in populated[:-1]:
        _refuse(len(group['entries']) == GROUP_CAPACITY, 'unsupported_index_state',
                'a group other than the last populated one is not full')
    entries = [entry for group in groups for entry in group['entries']]
    _refuse(len(entries) == data_table['count'] == len(rows), 'unsupported_counters',
            'directory count, physical rows and index tuples disagree')
    _refuse([row['id'] for row in rows] == [record_id_for_ordinal(ordinal)
                                            for ordinal in range(len(rows))],
            'unsupported_record_ordinals', 'record IDs are not the measured allocator sequence')
    _refuse(data_table['next_id'] == record_id_for_ordinal(len(rows)), 'unsupported_counters',
            'next-ID token is not the measured allocator cursor')
    by_address = {row['offset']: row for row in rows}
    data_page_set = set(data_pages)
    for entry in entries:
        _refuse(entry['page'] in data_page_set, 'invalid_index_target',
                f'a tuple names page {entry["page"]}, which is not in the DATA chain')
        _refuse(0 <= entry['offset'] < PAGE, 'invalid_index_target',
                f'a tuple names in-page offset {entry["offset"]}, outside the page')
        _refuse(entry['page'] * PAGE + entry['offset'] in by_address,
                'invalid_index_target', 'a tuple does not name the start of a row')
    _refuse({entry['page'] * PAGE + entry['offset'] for entry in entries} == set(by_address),
            'unsupported_index_state', 'index entries and physical rows do not correspond '
            'one to one')
    _refuse(all(by_address[entry['page'] * PAGE + entry['offset']]['id'] == entry['id']
                for entry in entries), 'unsupported_index_state',
            'index tuple identifier disagrees with its row')
    return {'data': data_table, 'columns': (column,), 'rows': rows, 'groups': groups,
            'populated': populated, 'entries': entries, 'data_pages': data_pages,
            'index_pages': index_pages, 'terminators': terminators}


def _check_profile(snapshot):
    """Refuse every source state outside the measured profile, before writing.

    Kept as the public entry point the earlier campaign's tests call; it now
    accepts a byte string or an already-read profile.
    """
    if isinstance(snapshot, (bytes, bytearray, memoryview)):
        return _profile(bytes(snapshot))
    return _profile(snapshot.data)


# ------------------------------------------------------------------ planning
def _index_target(profile, index_position):
    """Where the new tuple goes: (group, tuple offset, tuples to shift, grows page)."""
    groups = profile['groups']
    populated = profile['populated']
    if not populated:
        _refuse(index_position == 0, 'unsupported_index_position',
                'an empty table has exactly one measured tuple position')
        return groups[0], groups[0]['base'], 0, False
    last = populated[-1]
    seen = sum(len(group['entries']) for group in groups[:groups.index(last)])
    _refuse(index_position <= len(profile['entries']), 'unsupported_index_position',
            'a new tuple cannot be placed beyond the last populated tuple')
    if len(last['entries']) < GROUP_CAPACITY:
        _refuse(seen <= index_position <= seen + len(last['entries']),
                'unsupported_index_position',
                'a position in an earlier populated group is unmeasured; only the group '
                'that holds the last tuple may be shifted')
        offset = last['base'] + INDEX_ENTRY_SIZE * (index_position - seen)
        return last, offset, len(last['entries']) - (index_position - seen), False
    # The last populated group is full: the measured rebuild opens the next group,
    # and only an append at the end of the table reaches it.
    _refuse(index_position == len(profile['entries']), 'unsupported_index_position',
            'the populated index group is full; only the append position is measured '
            'when a new group must be opened')
    if last['group'] < GROUPS_PER_PAGE - 1:
        target = groups[groups.index(last) + 1]
        return target, target['base'], 0, False
    # Every group on the last index page is full: the measured rebuild appends a
    # new index page and puts the tuple in its first group.
    return {'group': 0, 'base': None}, None, 0, True


def _set_page_link(data, page, value):
    """Write one MSB-first packed-12 link, preserving the shared neighbour half."""
    at = 0x20 + page + page // 2
    _refuse(0 <= page and at + 2 <= PAGE, 'unsupported_layout',
            'link word outside the header page')
    word = int.from_bytes(data[at:at + 2], 'big')
    if page % 2:
        word = (word & 0xF000) | (value & 0xFFF)
    else:
        word = (word & 0x000F) | ((value & 0xFFF) << 4)
    data[at:at + 2] = word.to_bytes(2, 'big')
    return at, at + 2


def _verify(source, result, *, profile, row, encoded, record_id, data_page, row_offset,
            tuple_offset, shifted, index_position, appended, expected_appended,
            expected_links):
    """Re-read the output; it may differ from the source only in owned bytes."""
    page_base = data_page * PAGE
    owned = [(row_offset, row_offset + len(row) + 1),
             (tuple_offset, tuple_offset + INDEX_ENTRY_SIZE * (shifted + 1)),
             (profile['data']['token_offsets'][COUNT_TOKEN],
              profile['data']['token_offsets'][COUNT_TOKEN] + 5),
             (profile['data']['token_offsets'][NEXT_ID_TOKEN],
              profile['data']['token_offsets'][NEXT_ID_TOKEN] + 5)]
    for start, stop in appended['spans']:
        owned.append((start, stop))
    last = 0
    limit = len(source)
    for start, stop in sorted(owned):
        start, stop = min(start, limit), min(stop, limit)
        if start > last:
            _refuse(source[last:start] == result[last:start], 'writer_verification_failed',
                    f'unrelated bytes {last:#06x}-{start:#06x} changed')
        last = max(last, stop)
    if last < limit:
        _refuse(source[last:limit] == result[last:limit], 'writer_verification_failed',
                'unrelated bytes after the last owned span changed')
    _refuse(result[len(source):] == expected_appended, 'writer_verification_failed',
            'the appended pages are not the planned bytes')
    for page, value in sorted(expected_links.items()):
        _refuse(database.page_link(result, page) == value, 'writer_verification_failed',
                f'header link word {page} is not the planned {value:#05x}')

    written = _profile(result)
    _refuse(written['data']['count'] == len(profile['rows']) + 1
            and written['data']['next_id'] == record_id_for_ordinal(len(profile['rows']) + 1),
            'writer_verification_failed', 'record counters did not advance')
    _refuse(len(written['rows']) == len(profile['rows']) + 1
            and len(written['entries']) == len(profile['entries']) + 1,
            'writer_verification_failed', 'row or tuple count did not advance')
    kept = {item['offset']: (item['id'], item['fields']) for item in written['rows']}
    _refuse(kept.get(row_offset) == (record_id, encoded), 'writer_verification_failed',
            'the appended row is not at the written offset')
    for item in profile['rows']:
        _refuse(kept.get(item['offset']) == (item['id'], item['fields']),
                'writer_verification_failed', 'an existing row changed or moved')
    expected = list(profile['entries'])
    expected.insert(index_position, None)
    _refuse(len(expected) == len(written['entries']), 'writer_verification_failed',
            'tuple count differs from the assertion')
    for position, (before, current) in enumerate(zip(expected, written['entries'])):
        if position == index_position:
            continue
        moved = INDEX_ENTRY_SIZE if position > index_position else 0
        _refuse((before['tuple_at'] + moved, before['page'], before['offset'], before['id'])
                == (current['tuple_at'], current['page'], current['offset'], current['id']),
                'writer_verification_failed', 'an existing tuple changed or moved unexpectedly')
    created = written['entries'][index_position]
    _refuse((created['tuple_at'], created['page'], created['offset'], created['id'])
            == (tuple_offset, data_page, row_offset - page_base, record_id),
            'writer_verification_failed', 'the appended tuple is not where asserted')
    ordinal = 0
    for spec in written['groups']:
        if ordinal <= index_position < ordinal + len(spec['entries']):
            _refuse(spec['entries'][index_position - ordinal]['tuple_at'] == tuple_offset,
                    'writer_verification_failed',
                    'the appended tuple is not in the planned group and slot')
            break
        ordinal += len(spec['entries'])
    _refuse([entry['fields'] for entry in written['rows']
             if entry['offset'] == row_offset] == [encoded], 'writer_verification_failed',
            'the appended fields do not re-read as written')
    expected_data = profile['data_pages'] + ([appended['data_page']]
                                            if appended['data_pages'] else [])
    expected_index = profile['index_pages'] + ([appended['index_page']]
                                              if appended['index_pages'] else [])
    _refuse(written['data_pages'] == expected_data, 'writer_verification_failed',
            'the DATA chain did not grow as planned')
    _refuse(written['index_pages'] == expected_index, 'writer_verification_failed',
            'the index chain did not grow as planned')
    _refuse(database.page_link(result, len(result) // PAGE) == EXTENT_MARKER,
            'writer_verification_failed', 'the extent marker is not at the new file end')
    # Cross-check the shared Filer reader whenever the result fits its page
    # bound; the reader supports chained index pages and live IDs 16-32767.
    if len(result) <= database.MAX_PAGES * database.PAGE_SIZE:
        table = filer.parse_bytes(result).table('DATA')
        _refuse((table.record_count, len(table.rows), len(table.entries),
                 len(table.retired_rows))
                == (len(written['rows']), len(written['rows']), len(written['entries']), 0),
                'writer_verification_failed', 'the shared parser disagrees with the result')


def append_record(source, fields, *, index_position=None):
    """Return `source` bytes with one record appended, or raise FilerWriteError.

    `fields` is the single column's value: a `str`/`bytes` value or a
    one-element list/tuple of one. `index_position` is the ordinal the new
    tuple takes in the table's own order. For a nonempty table the caller must
    pass it explicitly because this module cannot establish the application's
    collation; it may name any position in the group that holds the last tuple,
    and tuples after it shift up one six-byte slot. When that group is full the
    measured rebuild opens the next group, and only the append position is
    accepted. An empty table needs no assertion and has exactly one position.
    """
    original = bytes(source)
    profile = _profile(original)
    rows = profile['rows']
    if rows:
        _refuse(index_position is not None, 'index_position_required',
                'a nonempty table needs an explicit caller-owned index position')
        _refuse(type(index_position) is int and 0 <= index_position <= len(rows),
                'unsupported_index_position',
                f'index position {index_position!r} is outside 0..{len(rows)}')
    else:
        _refuse(index_position in (None, 0), 'unsupported_index_position',
                'an empty table has exactly one measured position')
        index_position = 0
    record_id = record_id_for_ordinal(len(rows))
    _refuse(record_id <= MAX_RECORD_ID, 'unsupported_record_id',
            'the measured row header carries a 15-bit record identifier')
    row, encoded = encode_row(record_id, fields, profile['columns'])
    group, tuple_offset, shifted, grows_index = _index_target(profile, index_position)

    pages = len(original) // PAGE
    next_page = pages
    data_page = profile['data_pages'][-1]
    terminator = profile['terminators'][data_page]
    grows_data = terminator + len(row) + 1 > (data_page + 1) * PAGE
    if grows_data:
        data_page = next_page
        next_page += 1
    new_index_page = None
    if grows_index:
        new_index_page = next_page
        next_page += 1
    row_offset = data_page * PAGE if grows_data else terminator
    if grows_index:
        tuple_offset = new_index_page * PAGE + INDEX_HEADER_SIZE

    data = bytearray(original)
    if next_page > pages:
        data.extend(bytes(next_page * PAGE - len(data)))
    if grows_index:
        # A fresh index page carries the measured four sentinel routing keys.
        base = new_index_page * PAGE
        data[base:base + INDEX_HEADER_SIZE] = database.INDEX_HEADER
    data[row_offset:row_offset + len(row)] = row
    data[row_offset + len(row)] = ROW_LIST_END
    count = len(rows) + 1
    for index, value in ((COUNT_TOKEN, count),
                         (NEXT_ID_TOKEN, record_id_for_ordinal(count))):
        at = profile['data']['token_offsets'][index]
        _refuse(at + 5 <= len(data), 'unsupported_layout', 'directory token outside the file')
        data[at:at + 5] = f'{value:05d}'.encode('ascii')
    entry = (data_page.to_bytes(2, 'little')
             + (row_offset - data_page * PAGE).to_bytes(2, 'little')
             + record_id.to_bytes(2, 'little'))
    moved = bytes(data[tuple_offset:tuple_offset + INDEX_ENTRY_SIZE * shifted])
    data[tuple_offset:tuple_offset + INDEX_ENTRY_SIZE * (shifted + 1)] = entry + moved

    spans = []
    if grows_data:
        at, stop = _set_page_link(data, profile['data_pages'][-1], data_page)
        spans.append((at, stop))
    if grows_index:
        at, stop = _set_page_link(data, profile['index_pages'][-1], new_index_page)
        spans.append((at, stop))
    for page in range(pages, next_page):
        at, stop = _set_page_link(data, page, END_OF_CHAIN)
        spans.append((at, stop))
    at, stop = _set_page_link(data, next_page, EXTENT_MARKER)
    spans.append((at, stop))

    # The expected append is built from the planned layout, never copied from the
    # bytes just written: a wrong routing header, terminator, chain word or extent
    # position cannot agree with itself here.
    planned = {}
    if grows_data:
        planned[data_page] = row + bytes([ROW_LIST_END]) + bytes(PAGE - len(row) - 1)
    if grows_index:
        planned[new_index_page] = (database.INDEX_HEADER + entry
                                   + bytes(PAGE - INDEX_HEADER_SIZE - INDEX_ENTRY_SIZE))
    appended = {'pages': next_page - pages, 'index_pages': 1 if grows_index else 0,
                'data_pages': 1 if grows_data else 0, 'spans': spans,
                'data_page': data_page if grows_data else None,
                'index_page': new_index_page}
    expected_appended = b''.join(planned[page] for page in sorted(planned))
    expected_links = {page: database.page_link(original, page) for page in range(pages)}
    if grows_data:
        expected_links[profile['data_pages'][-1]] = data_page
    if grows_index:
        expected_links[profile['index_pages'][-1]] = new_index_page
    for page in range(pages, next_page):
        expected_links[page] = END_OF_CHAIN
    expected_links[next_page] = EXTENT_MARKER
    result = bytes(data)
    _verify(original, result, profile=profile, row=row, encoded=encoded,
            record_id=record_id, data_page=data_page, row_offset=row_offset,
            tuple_offset=tuple_offset, shifted=shifted,
            index_position=index_position, appended=appended,
            expected_appended=expected_appended, expected_links=expected_links)
    return result
