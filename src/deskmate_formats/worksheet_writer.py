"""Build the measured DeskMate 3.05 Worksheet profile without native capture.

This writer is deliberately narrower than the reader. It emits the fixed
Page Setup prefix, the 100 default column widths, five packed cell lists with
counted dummies, a string pool, and the measured ``0x71E0``-based pointer
rebasing rule. It accepts only empty sheets, single-line labels, and plain
numbers at user-grid coordinates, because those are the only categories whose
serialized form and default status words are established across the native
corpus.

Refused rather than approximated: formulas and cached results, named inputs,
multi-cell text blocks, number or alignment formats chosen through the native
Cells dialog, column widths other than the default, and any cell whose value
or address falls outside the measured profile.

The whole layout is preflighted before anything is packed: total serialized
size, string-pool offsets, counted-list spans, the pad-size word and the
16-bit pointer bounds are validated, so an out-of-scope workload surfaces as
``WorksheetWriteError`` instead of a struct, overflow or attribute error.

Qualification: the writer reproduces the *measured* examples, which are six
numeric values with the native two-decimal display string and single-line
ASCII labels. Accepting any finite binary64, and any string that code page 437
can encode, is extrapolated from the record layout and the codec rather than
observed natively, and a dense 99 by 99 grid does not fit the 16-bit pad size
at all. Those limits bound representability, not a tested capacity.

The pointer rule is a property of the layout, not of a remembered session:
``start = 0x71E0 + (cells_start - 176)``, and ``end - start = count * size``.
A tool-written file that uses another base still opens natively, but native
Save As normalizes it back to this base.
"""
from dataclasses import dataclass
import math
from pathlib import Path
from struct import pack
import sys

from .worksheet import (
    CELL_SIZES,
    DUMMY_COORDINATE,
    PAGE_SETUP_SIZE,
    TOPLIST_SIZE,
    TOPLIST_START,
    WorksheetFormatError,
    parse_bytes,
)

# Measured across all 44 native specimens; byte-identical in every one.
PAGE_SETUP = bytes.fromhex('0e574b530005 1e281e05 64281e05 4642380000000001'.replace(' ', ''))
DEFAULT_COLUMN_WIDTH = 10
MEASURED_COLUMN_WIDTHS = (DEFAULT_COLUMN_WIDTH,) * 100
CELL_REGION_START = TOPLIST_START + len(CELL_SIZES) * TOPLIST_SIZE
POINTER_BASE = 0x71E0
LIST_STATUSES = (0x000A, 0x0002, 0x0002, 0x0002, 0x0000)
LABEL_STATUS = 0x000A
NUMBER_STATUS = 0x0002
MIN_COORDINATE = 1
MAX_COORDINATE = DUMMY_COORDINATE - 1
MAX_LABEL_BYTES = 255
MAX_CELLS = 0xFFFF - 1
# The pad-size word is 16 bit, so no serialized file can exceed this length.
MAX_FILE_SIZE = 0xFFFF + PAGE_SETUP_SIZE

assert len(PAGE_SETUP) == PAGE_SETUP_SIZE
assert CELL_REGION_START == 176


class WorksheetWriteError(ValueError):
    """A value or structure outside the measured, writable Worksheet profile."""


@dataclass(frozen=True)
class LabelCell:
    """A single-line label, the category native Enter commits for typed text."""

    row: int
    column: int
    text: str


@dataclass(frozen=True)
class NumberCell:
    """A plain number; the display string uses the native default two decimals."""

    row: int
    column: int
    value: float


def _require(condition, message):
    if not condition:
        raise WorksheetWriteError(message)


def _coordinate(cell):
    row, column = cell.row, cell.column
    _require(type(row) is int and type(column) is int, 'row and column must be integers')
    _require(MIN_COORDINATE <= row <= MAX_COORDINATE,
             f'row {row} outside the measured grid {MIN_COORDINATE}..{MAX_COORDINATE}')
    _require(MIN_COORDINATE <= column <= MAX_COORDINATE,
             f'column {column} outside the measured grid {MIN_COORDINATE}..{MAX_COORDINATE}')
    return row, column


def _label_bytes(cell):
    _require(type(cell) is LabelCell, f'unsupported cell type {type(cell).__name__}')
    _require(type(cell.text) is str, 'label text must be a string')
    _require(cell.text != '', 'an empty label is a cleared cell, not a writable label')
    _require('\x00' not in cell.text, 'a label cannot contain NUL')
    _require(not any(ord(c) < 32 for c in cell.text),
             'multi-line and control text require the unsupported text-block profile')
    try:
        raw = cell.text.encode('cp437')
    except UnicodeEncodeError as error:
        raise WorksheetWriteError('label text is not representable in code page 437') from error
    _require(len(raw) <= MAX_LABEL_BYTES, f'label longer than {MAX_LABEL_BYTES} bytes')
    return raw


def _number(cell):
    _require(type(cell) is NumberCell, f'unsupported cell type {type(cell).__name__}')
    value = cell.value
    _require(type(value) in (int, float), 'number value must be an int or float')
    try:
        value = float(value)
    except (OverflowError, TypeError, ValueError) as error:
        raise WorksheetWriteError(
            'number value cannot be represented as a binary64 value') from error
    _require(math.isfinite(value), 'non-finite numbers are not a measured Worksheet value')
    return value


def _display(value):
    """Native default fixed-decimal text, measured as two places."""
    return f'{value:.2f}'.encode('ascii')


def _reject_known_unsupported(cells):
    for cell in cells:
        name = type(cell).__name__
        if name in ('FormulaCell', 'InputCell', 'TextBlockCell'):
            raise WorksheetWriteError(f'{name} is outside the measured writable profile')


def _cell_sequence(cells):
    """Return the cells as a tuple, refusing a non-iterable input deliberately."""
    if cells is None:
        return ()
    try:
        return tuple(cells)
    except TypeError as error:
        raise WorksheetWriteError(
            'cells must be an iterable of LabelCell and NumberCell') from error


def _preflight(records, pool_offsets, pool_length):
    """Refuse a layout whose 16-bit fields would overflow before packing.

    Every emitted value is validated here so an out-of-scope workload surfaces
    as ``WorksheetWriteError`` rather than as a struct, overflow or attribute
    error from the packing loop. The measured profile has never exceeded a
    handful of cells, so these limits bound *representability*, not a tested
    capacity: a dense 99 by 99 grid does not fit in the 16-bit pad size at all.
    """
    body_length = sum(size * (len(records[category]) + 1) for category, size in CELL_SIZES)
    total = CELL_REGION_START + body_length + pool_length
    _require(total <= MAX_FILE_SIZE,
             f'serialized worksheet would be {total} bytes, beyond the 16-bit pad-size '
             f'limit of {MAX_FILE_SIZE}')
    for offset in pool_offsets.values():
        stored = body_length + offset + CELL_REGION_START - TOPLIST_START
        _require(stored <= 0xFFFF,
                 'string-pool offset does not fit the 16-bit cell field at this size')
    position = CELL_REGION_START
    for category, size in CELL_SIZES:
        count = len(records[category]) + 1
        _require(count <= 0xFFFF, f'{category} list would be too long for a 16-bit count')
        span = size * count
        start = POINTER_BASE + (position - CELL_REGION_START)
        _require(span <= 0xFFFF and start + span <= 0xFFFF,
                 f'{category} list would end at pointer {start + span}, beyond the '
                 '16-bit pointer range (65535)')
        position += span


def build(cells=()):
    """Return the bytes of a worksheet holding the given cells.

    Coordinates are one based. Cells may be given in any order; each list is
    written sorted by column then row, which is the order the reader and the
    native application use. A worksheet with no cells is the measured empty
    save and is byte-identical to the native ``W00`` profile.
    """
    cells = _cell_sequence(cells)
    _reject_known_unsupported(cells)
    _require(len(cells) <= MAX_CELLS, 'too many cells for the counted lists')

    labels, numbers = [], []
    pool, pool_offsets = bytearray(), {}
    seen = set()
    for cell in cells:
        _require(type(cell) in (LabelCell, NumberCell),
                 f'unsupported cell type {type(cell).__name__}; only LabelCell and '
                 'NumberCell can be written')
        row, column = _coordinate(cell)
        _require((row, column) not in seen, f'duplicate cell at row {row} column {column}')
        seen.add((row, column))
        if type(cell) is LabelCell:
            labels.append((column, row, _label_bytes(cell)))
        elif type(cell) is NumberCell:
            numbers.append((column, row, _number(cell)))
        else:
            raise WorksheetWriteError(f'unsupported cell type {type(cell).__name__}')

    # Deterministic pool: labels first in cell order, then numbers, so an
    # independent caller can predict every stored offset. Every cell gets its
    # own entry, because native identical labels are separate copies (W09/W10)
    # and the reader resolves each stored offset to exactly one cell.
    ordered = [('label', entry) for entry in sorted(labels)] + \
              [('number', entry) for entry in sorted(numbers)]
    records = {'label': [], 'number': [], 'formula': [], 'input': [], 'text_block': []}
    for category, (column, row, payload) in ordered:
        text = payload if category == 'label' else _display(payload)
        pool_offsets[(category, column, row)] = len(pool)
        pool += text + b'\x00'
        records[category].append((row, column, pool_offsets[(category, column, row)]))

    _preflight(records, pool_offsets, len(pool))

    extreme_row = max((c.row for c in cells), default=0)
    extreme_column = max((c.column for c in cells), default=0)

    def status(category):
        return LABEL_STATUS if category == 'label' else NUMBER_STATUS if category == 'number' else 0

    # Lay out the five lists with their counted dummies before writing pointers.
    # The pool starts after the whole cell region, so every string offset needs
    # that final length first. Offsets are relative to TOPLIST, not to the pool.
    body_length = sum(size * (len(records[category]) + 1) for category, size in CELL_SIZES)
    body = bytearray()
    layout = []
    number_values = {entry[:2]: entry[2] for entry in numbers}
    for category, size in CELL_SIZES:
        entry = records[category]
        start = CELL_REGION_START + len(body)
        for row, column, pool_offset in entry:
            offset = pool_offset + CELL_REGION_START + body_length - TOPLIST_START
            if category == 'number':
                body += pack('<BBHHd', row, column, status(category), offset,
                             number_values[(column, row)])
            else:
                body += pack('<BBHH', row, column, status(category), offset)
                body += b'\x00' * (size - 6)
        body += pack('<BB', DUMMY_COORDINATE, DUMMY_COORDINATE) + b'\x00' * (size - 2)
        layout.append((start, len(body), len(entry) + 1))

    pad_size = CELL_REGION_START - PAGE_SETUP_SIZE + len(body) + len(pool)
    head = bytearray(PAGE_SETUP)
    head += bytes(MEASURED_COLUMN_WIDTHS)
    head += pack('<BBH', extreme_row, extreme_column, pad_size)
    for index, (category, size) in enumerate(CELL_SIZES):
        start, end, count = layout[index]
        pointer = POINTER_BASE + (start - CELL_REGION_START)
        head += pack('<5H', pointer, pointer + size * count, size,
                     LIST_STATUSES[index], count)
    return bytes(head + body + pool)


def write_new(path, cells=()):
    """Write ``build(cells)`` to ``path`` and return the written bytes."""
    data = build(cells)
    parse_bytes(data)
    Path(path).write_bytes(data)
    return data


def check_pointers(data):
    """Return the shared pointer base, refusing a file that breaks the rule.

    Both measured invariants are checked here independently of the reader's
    optional validation: every list's declared size must be the canonical
    record size, ``end - start`` must equal ``count * size`` for that list, and
    all five start pointers must share one base under
    ``start = base + (cells_start - 176)``. The span test does not wrap: no
    native specimen shows a list whose end pointer is below its start pointer,
    so a wrapped pair is refused rather than reinterpreted.
    """
    sheet = parse_bytes(data)
    bases = set()
    for (category, expected_size), entry in zip(CELL_SIZES, sheet.toplists):
        if entry.cell_size != expected_size:
            raise WorksheetFormatError(
                f'{category} list declares size {entry.cell_size}, expected {expected_size}')
        span = entry.end_pointer - entry.start_pointer
        if span != expected_size * entry.count:
            raise WorksheetFormatError(
                f'{category} end pointer spans {span} bytes but {entry.count} records of '
                f'{expected_size} require {expected_size * entry.count}')
        bases.add(entry.start_pointer - (entry.cells_start - CELL_REGION_START))
    if len(bases) != 1:
        raise WorksheetFormatError(f'inconsistent pointer rebasing across lists: {sorted(bases)}')
    return bases.pop()


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('destination')
    parser.add_argument('--label', action='append', default=[], metavar='ROW:COL=TEXT')
    parser.add_argument('--number', action='append', default=[], metavar='ROW:COL=VALUE')
    args = parser.parse_args(argv)
    try:
        cells = []
        for spec in args.label:
            address, _, text = spec.partition('=')
            row, _, column = address.partition(':')
            cells.append(LabelCell(int(row), int(column), text))
        for spec in args.number:
            address, _, value = spec.partition('=')
            row, _, column = address.partition(':')
            cells.append(NumberCell(int(row), int(column), float(value)))
        data = write_new(args.destination, cells)
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(f'{args.destination} {len(data)} bytes')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
