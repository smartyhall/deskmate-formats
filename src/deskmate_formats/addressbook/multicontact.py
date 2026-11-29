"""Bounded multicontact Address Book writer from the measured 3.05 lineage.

The measured profile is a ten-page 10,240-byte PERSONAL.ADR whose stored order
matches plain bytewise (LastName, FirstName) comparison. FirstName and LastName
accept only the measured name domain: non-empty upper-case A-Z and spaces. The
current-record field is one digit and the index array is one page, so the
structural limit is nine contacts, but only **five** contacts were ever created
natively; six to nine are a structural extrapolation, not native compatibility.

Measured behaviour that this module encodes (see
``docs/research/addressbook-multicontact-20261129.md``):

* a new contact is appended at the DATA page tail and inserted into the index at
  its sorted position;
* the two-byte row prefix is the page-local row ordinal ``0x10 + position``,
  not a persistent identifier;
* a same-length field edit rewrites only the changed bytes;
* a length-growing edit of the last physical row grows it in place;
* a length-growing edit of any other row is a delete plus tail append, so the
  row moves and every following row is renumbered;
* shrinking any field is unmeasured and refused;
* a same-length rename that would change the contact's index position is
  unmeasured and refused, because no native specimen records a reordering
  rename;
* deletion compacts the chain immediately and decrements both counters;
* the CONFIG "current record" digit follows the edited record's 1-based index
  position.

Multi-page growth, allocator reuse, case-insensitive or non-ASCII collation,
lower-case, digit or punctuation names, whole-name ties, empty names, field
shrinking and reordering renames are unsupported and rejected rather than
guessed. Fields other than FirstName, LastName, City and WorkPhone are refused
for the same reason.
"""
import struct

from deskmate_formats.database import DatabaseError, require
from .personal import CONTACT_SCHEMA, Contact, parse_bytes

PAGE = 1024
DATA_PAGE = 4
INDEX_PAGE = 5
CONFIG_PAGE = 8
DATA_AT = DATA_PAGE * PAGE
ENTRIES_AT = INDEX_PAGE * PAGE + 40
COUNT_AT = 0x431
NEXT_AT = 0x43B
CURRENT_AT = CONFIG_PAGE * PAGE + 0x0B
ORDINAL_BASE = 0x10
SLOTS = {'first_name': 1, 'last_name': 2, 'city': 4, 'work_phone': 8}
DEFAULTS = {11: b'Birthday', 13: b'Anniversary', 15: b'n'}
WIDTHS = {slot: width for slot, (_, width, _) in enumerate(CONTACT_SCHEMA)}
SLOT_NAMES = {slot: name for slot, (name, _, _) in enumerate(CONTACT_SCHEMA)}
MAX_ENTRIES = (PAGE - 40) // 6
# Structural limits follow from one current-record digit and a one-page index.
STRUCTURAL_MAX_CONTACTS = 9
# The largest book any native specimen in this campaign reached.
NATIVE_TESTED_MAX_CONTACTS = 5
NAME_SLOTS = frozenset({1, 2})
NAME_ALPHABET = frozenset(b'\x20' + bytes(range(0x41, 0x5B)))
MARKER = 0x03
FIELD_SEPARATOR = 0x01
ROW_END = 0x02


class Row:
    """One DATA-page row: prefix ordinal, page offset and sixteen raw fields."""

    __slots__ = ('ordinal', 'offset', 'fields')

    def __init__(self, ordinal, offset, fields):
        self.ordinal = ordinal
        self.offset = offset
        self.fields = tuple(fields)

    def tobytes(self):
        prefix = bytes((0x80 | (self.ordinal >> 8), self.ordinal & 0xFF))
        return prefix + bytes((FIELD_SEPARATOR,)).join(self.fields) + bytes((FIELD_SEPARATOR, ROW_END))

    @property
    def length(self):
        return len(self.tobytes())

    def copy_with(self, **changes):
        fields = list(self.fields)
        for name, value in changes.items():
            fields[SLOTS[name]] = value
        return Row(self.ordinal, self.offset, fields)

    def key(self):
        return (self.fields[SLOTS['last_name']], self.fields[SLOTS['first_name']])


class Book:
    """Validated measured-profile book with its DATA page and index model."""

    def __init__(self, raw):
        self.raw = bytes(raw)
        require(len(self.raw) == 10240, 'unsupported_layout',
                'only the measured ten-page ADR profile is supported')
        try:
            parse_bytes(self.raw)
        except DatabaseError as exc:
            raise DatabaseError('unsupported_schema', str(exc)) from exc
        self.page = self.raw[DATA_AT:DATA_AT + PAGE]
        self.rows, self.marker = _decode_rows(self.page)
        require(0 < len(self.rows) <= STRUCTURAL_MAX_CONTACTS, 'unsupported_capacity',
                'the ten-page profile structurally holds one to nine contacts')
        require([row.ordinal for row in self.rows]
                == [ORDINAL_BASE + n for n in range(len(self.rows))],
                'unsupported_layout', 'row prefixes are not page-local ordinals')
        self.count = len(self.rows)
        require(self.raw[COUNT_AT:COUNT_AT + 5] == _counter(self.count),
                'unsupported_layout', 'DATA count token disagrees with the row chain')
        require(self.raw[NEXT_AT:NEXT_AT + 5] == _counter(ORDINAL_BASE + self.count),
                'unsupported_layout',
                'the next-number token is not 16 + row count; allocation state unmeasured')
        self.current = _decode_current(self.raw, self.count)
        self.entries = _decode_entries(self.raw, self.count)
        # The stored index order is authoritative: resolve each locator to its row.
        located = {(DATA_PAGE, row.offset, row.ordinal): row for row in self.rows}
        require(len(located) == self.count, 'unsupported_layout', 'row locators collide')
        try:
            self.ordered = [located[tuple(entry)] for entry in self.entries]
        except KeyError as exc:
            raise DatabaseError('unsupported_layout', 'index entry locates no row', exc.args[0]) from exc
        require(sorted(located.values(), key=lambda row: row.key()) == self.ordered,
                'unsupported_collation',
                'stored index order is not plain LastName/FirstName byte order')
        keys = [row.key() for row in self.ordered]
        require(len(keys) == len(set(keys)), 'unsupported_collation',
                'duplicate full names have no measured ordering')
        ordered = self.ordered
        expected = [(DATA_PAGE, row.offset, row.ordinal) for row in ordered]
        require(self.entries == expected, 'unsupported_layout',
                'index entries do not locate the rows they sort')
        require([row.offset for row in self.rows] == [offset for _, offset in _offsets(self.rows)],
                'unsupported_layout', 'row chain is not contiguous')
        for row in self.rows:
            for slot, value in enumerate(row.fields):
                require(len(value) <= WIDTHS[slot], 'invalid_record',
                        f'{SLOT_NAMES[slot]} exceeds its declared width', row.offset)
                require(all(32 <= byte < 127 for byte in value), 'unsupported_encoding',
                        f'{SLOT_NAMES[slot]} is not printable ASCII', row.offset)
            for slot in sorted(NAME_SLOTS):
                value = row.fields[slot]
                require(value, 'unsupported_value',
                        f'{SLOT_NAMES[slot]} is empty; only named contacts are measured',
                        row.offset)
                require(set(value) <= NAME_ALPHABET, 'unsupported_collation',
                        f'{SLOT_NAMES[slot]} uses characters outside the measured A-Z/space name domain',
                        row.offset)
                require(value.strip(b' '), 'unsupported_collation',
                        f'{SLOT_NAMES[slot]} contains no letters', row.offset)

    def position(self, row):
        """Zero-based index (display) position of a physical row."""
        return self.ordered.index(row)

    def assemble(self, rows, count, current):
        output = bytearray(self.raw)
        page = bytearray(self.page)
        at = 0
        for row in rows:
            data = row.tobytes()
            page[at:at + len(data)] = data
            at += len(data)
        page[at] = MARKER
        # The reader requires a zero tail; measured deletion compacts and zeroes it.
        page[at + 1:] = bytes(PAGE - at - 1)
        output[DATA_AT:DATA_AT + PAGE] = page
        entries = bytearray(6 * MAX_ENTRIES)
        for n, row in enumerate(sorted(rows, key=lambda item: item.key())):
            struct.pack_into('<HHH', entries, 6 * n, DATA_PAGE, row.offset, row.ordinal)
        output[ENTRIES_AT:ENTRIES_AT + 6 * MAX_ENTRIES] = entries
        output[COUNT_AT:COUNT_AT + 5] = _counter(count)
        output[NEXT_AT:NEXT_AT + 5] = _counter(ORDINAL_BASE + count)
        digit = str(current).encode('ascii')
        require(len(digit) == 1, 'unsupported_capacity',
                'current-record digit wider than the one measured position')
        output[CURRENT_AT:CURRENT_AT + 1] = digit
        return bytes(output)


def _counter(value):
    return f'{value:05d}'.encode('ascii')


def _decode_current(raw, count):
    digit = raw[CURRENT_AT:CURRENT_AT + 1]
    require(digit.isdigit(), 'unsupported_layout', 'current-record field is not a digit')
    value = int(digit)
    require(1 <= value <= count, 'unsupported_layout',
            'current-record digit is outside the contact range')
    require(raw[CURRENT_AT + 1:CURRENT_AT + 2] == b',', 'unsupported_layout',
            'current-record field is not the measured comma list')
    return value


def _decode_rows(page):
    rows = []
    at = 0
    while page[at] & 0x80:
        ordinal = ((page[at] & 0x7F) << 8) | page[at + 1]
        cursor = at + 2
        fields = []
        for _ in range(len(CONTACT_SCHEMA)):
            end = page.find(bytes((FIELD_SEPARATOR,)), cursor)
            require(end >= 0, 'unsupported_layout', 'unterminated DATA field', at)
            fields.append(bytes(page[cursor:end]))
            cursor = end + 1
        require(page[cursor] == ROW_END, 'unsupported_layout', 'row lacks its 02 terminator', at)
        rows.append(Row(ordinal, at, fields))
        if page[cursor + 1] == MARKER:
            return rows, cursor + 1
        require(page[cursor + 1] & 0x80, 'unsupported_layout', 'unexpected row framing', at)
        at = cursor + 1
    raise DatabaseError('unsupported_layout', 'DATA page does not begin with a row')


def _decode_entries(raw, count):
    entries = []
    for n in range(MAX_ENTRIES):
        triple = struct.unpack_from('<HHH', raw, ENTRIES_AT + 6 * n)
        if n >= count:
            require(triple == (0, 0, 0), 'unsupported_layout',
                    'index array holds unmeasured trailing entries', ENTRIES_AT + 6 * n)
            continue
        entries.append(triple)
    return entries


def _renumber(rows):
    return [Row(ORDINAL_BASE + n, offset, row.fields)
            for n, (row, offset) in enumerate(_offsets(rows))]


def _offsets(rows):
    at = 0
    for row in rows:
        yield row, at
        at += row.length


def _checked(source, output, allowed):
    """Structural postcondition plus an exact allowlist of changeable spans."""
    book = Book(output)
    changed = [n for n, (before, after) in enumerate(zip(source, output)) if before != after]
    outside = [n for n in changed if not any(start <= n < start + length for start, length in allowed)]
    require(not outside, 'postcondition', 'operation modified bytes outside the measured spans',
            outside[0] if outside else None)
    require(len(output) == len(source), 'postcondition', 'file length changed; page growth unmeasured')
    return book


def _validate_value(slot, value):
    require(type(value) is str, 'unsupported_value', 'field values must be strings')
    require(len(value) <= WIDTHS[slot], 'unsupported_value',
            f'{SLOT_NAMES[slot]} requires at most {WIDTHS[slot]} characters')
    require(all(32 <= ord(char) < 127 for char in value), 'unsupported_encoding',
            f'{SLOT_NAMES[slot]} requires printable ASCII')
    if slot in NAME_SLOTS:
        require(value, 'unsupported_value',
                f'{SLOT_NAMES[slot]} is empty; only named contacts are measured')
        require(all(ord(char) in NAME_ALPHABET for char in value), 'unsupported_collation',
                f'{SLOT_NAMES[slot]} requires upper-case A-Z and spaces only')
        require(value.strip(' '), 'unsupported_collation',
                f'{SLOT_NAMES[slot]} contains no letters')
    # Blank City and Work Phone cells are ordinary in this profile; only the
    # name columns carry a measured non-empty requirement.


def _default_fields(first_name, last_name, city, work_phone):
    fields = [b''] * len(CONTACT_SCHEMA)
    fields[SLOTS['first_name']] = first_name.encode('ascii')
    fields[SLOTS['last_name']] = last_name.encode('ascii')
    fields[SLOTS['city']] = city.encode('ascii')
    fields[SLOTS['work_phone']] = work_phone.encode('ascii')
    for slot, value in DEFAULTS.items():
        fields[slot] = value
    return fields


def append_contact(source, contact, *, experimental=False):
    """Append one ordinary ASCII contact to a measured-profile book."""
    require(experimental is True, 'unsupported_profile',
            'multicontact writing requires experimental=True')
    require(isinstance(contact, Contact), 'unsupported_value', 'expected validated Contact')
    for field in sorted(SLOTS):
        _validate_value(SLOTS[field], getattr(contact, field))
    book = Book(source)
    require(book.count < STRUCTURAL_MAX_CONTACTS, 'unsupported_capacity',
            'the ten-page profile structurally holds at most nine contacts')
    fields = _default_fields(contact.first_name, contact.last_name,
                             contact.city, contact.work_phone)
    rows = _renumber(book.rows + [Row(0, 0, fields)])
    marker = book.marker
    added = len(Row(0, 0, fields).tobytes())
    require(marker + added + 2 <= PAGE - 1, 'unsupported_capacity',
            'row does not fit the measured DATA page tail')
    count = len(rows)
    current = 1 + sorted(rows, key=lambda row: row.key()).index(rows[-1])
    output = book.assemble(rows, count, current)
    allowed = [(DATA_AT, PAGE), (ENTRIES_AT, 6 * MAX_ENTRIES),
               (COUNT_AT, 5), (NEXT_AT, 5), (CURRENT_AT, 1)]
    rest = _checked(source, output, allowed)
    require([row.fields for row in rest.rows] == [row.fields for row in rows],
            'postcondition', 'appended contact did not survive re-reading')
    added_fields = tuple(fields)
    actual = [row.fields for row in rest.ordered]
    require([row for row in actual if row != added_fields] == _identity(book.rows),
            'postcondition', 'append changed a pre-existing contact or its relative order')
    require(rest.current == actual.index(added_fields) + 1, 'postcondition',
            'current-record digit does not follow the appended contact')
    return output


def _identity(rows):
    """Display-order field tuples, the exact state a caller expects to preserve."""
    return [row.fields for row in sorted(rows, key=lambda row: row.key())]


def update_field(source, position, field, value, *, experimental=False):
    """Set one verified field of the contact at a zero-based index position."""
    require(experimental is True, 'unsupported_profile',
            'multicontact writing requires experimental=True')
    require(field in SLOTS, 'unsupported_value',
            f'only {sorted(SLOTS)} have controlled field evidence')
    slot = SLOTS[field]
    _validate_value(slot, value)
    book = Book(source)
    require(type(position) is int and 0 <= position < book.count, 'unsupported_value',
            'index position outside the contact range')
    target = book.ordered[position]
    replacement = list(target.fields)
    replacement[slot] = value.encode('ascii')
    old = target.fields[slot]
    require(len(replacement[slot]) >= len(old), 'unsupported_shrink',
            'a shorter field has no native specimen; shrinking is unmeasured')
    replacement_row = Row(target.ordinal, target.offset, replacement)
    if replacement_row.key() != target.key():
        keys = [row.key() for row in book.ordered]
        keys[position] = replacement_row.key()
        require(len(set(keys)) == len(keys), 'unsupported_collation',
                'the rename would duplicate a full name that has no measured ordering')
        require(sorted(keys).index(replacement_row.key()) == position, 'unsupported_collation',
                'a rename that changes the index position has no native specimen')
    physical = book.rows.index(target)
    if len(replacement[slot]) == len(old):
        rows = [Row(row.ordinal, row.offset, replacement if row is target else row.fields)
                for row in book.rows]
        output = book.assemble(rows, book.count, position + 1)
        field_at = DATA_AT + target.offset + 2 + sum(len(value) + 1 for value in target.fields[:slot])
        allowed = [(field_at, len(old) or 1), (CURRENT_AT, 1)]
    elif physical == len(book.rows) - 1:
        rows = [Row(row.ordinal, row.offset, replacement if row is target else row.fields)
                for row in book.rows]
        growth = len(replacement[slot]) - len(old)
        require(book.marker + growth + 2 <= PAGE - 1, 'unsupported_capacity',
                'grown row does not fit the measured DATA page tail')
        output = book.assemble(rows, book.count, position + 1)
        allowed = [(DATA_AT + target.offset, len(rows[-1].tobytes()) + 1), (CURRENT_AT, 1)]
    else:
        moved = Row(0, 0, replacement)
        rows = _renumber([row for row in book.rows if row is not target] + [moved])
        require(book.marker + moved.length + 2 <= PAGE - 1, 'unsupported_capacity',
                'moved row does not fit the measured DATA page tail')
        output = book.assemble(rows, book.count, position + 1)
        allowed = [(DATA_AT, PAGE), (ENTRIES_AT, 6 * MAX_ENTRIES), (CURRENT_AT, 1)]
    rest = _checked(source, output, allowed)
    expected = [tuple(replacement) if row is target else row.fields for row in book.ordered]
    require([row.fields for row in rest.ordered] == expected, 'postcondition',
            'update changed an unrelated contact or its display position')
    require(rest.count == book.count, 'postcondition', 'contact count changed')
    require(rest.current == position + 1, 'postcondition',
            'current-record digit does not follow the edited contact')
    return output


def delete_contact(source, position, *, experimental=False):
    """Delete the contact at a zero-based index position and compact the chain."""
    require(experimental is True, 'unsupported_profile',
            'multicontact writing requires experimental=True')
    book = Book(source)
    require(type(position) is int and 0 <= position < book.count, 'unsupported_value',
            'index position outside the contact range')
    require(book.count > 1, 'unsupported_capacity',
            'deleting the last contact has no measured empty-book target')
    target = book.ordered[position]
    rows = _renumber([row for row in book.rows if row is not target])
    count = len(rows)
    current = min(position + 1, count)
    output = book.assemble(rows, count, current)
    allowed = [(DATA_AT, PAGE), (ENTRIES_AT, 6 * MAX_ENTRIES),
               (COUNT_AT, 5), (NEXT_AT, 5), (CURRENT_AT, 1)]
    rest = _checked(source, output, allowed)
    require(rest.count == book.count - 1, 'postcondition', 'contact count did not decrease')
    require(target.fields not in [row.fields for row in rest.rows],
            'postcondition', 'deleted contact is still present')
    expected = [row.fields for row in book.ordered if row is not target]
    require([row.fields for row in rest.ordered] == expected, 'postcondition',
            'deletion changed an unrelated contact or its display position')
    require(rest.current == current, 'postcondition',
            'current-record digit does not follow the deletion')
    return output
