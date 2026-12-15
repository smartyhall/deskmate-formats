"""Build the synthetic sorted-table profile FR-01D delivers to native Filer.

The campaign asks one question: does declaring DATA sort ordinals change how
native Filer groups its index? The measured QRECORD profile (FR-01C) declares
none. This module derives the same one-record table with exactly one declared
sort ordinal, and nothing else changed, so the two profiles differ only in that
token.

The rewrite keeps the file length and every page boundary: the ordinal is
inserted into the DATA descriptor before its ``0x01 0x02`` terminator and two
zero bytes are removed from the end of the directory page. No other byte moves.

    python profiles.py <out.fil>
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated' / 'filer'
TERMINATOR = b'\x01\x02'
PAGE = 1024


def descriptors(data):
    """Yield (name, start, end) for each directory descriptor, in page 1."""
    cursor, limit = PAGE, 2 * PAGE
    while cursor < limit and data[cursor] != 0x03:
        end = data.find(TERMINATOR, cursor, limit)
        if end < 0:
            raise ValueError(f'missing descriptor terminator at {cursor}')
        tokens = bytes(data[cursor:end]).split(b'\x01')
        yield tokens[1].decode('ascii'), cursor, end
        cursor = end + 2


def declare_sort_ordinal(source):
    """Return the same table with ``1`` declared as the DATA sort ordinal."""
    data = bytearray(source)
    target = next((item for item in descriptors(data) if item[0] == 'DATA'), None)
    if target is None:
        raise ValueError('no DATA descriptor')
    _, _, end = target
    data[end:end] = b'\x011'
    # The directory page carried a zero tail; remove what the insert consumed.
    if any(data[PAGE * 2 - 2:PAGE * 2]):
        raise ValueError('directory page does not end in the expected zero tail')
    del data[PAGE * 2 - 2:PAGE * 2]
    if len(data) != len(source):
        raise ValueError('rewrite changed the file length')
    return bytes(data)


def build_one():
    """The one-record sorted specimen, from the committed one-record fixture."""
    return declare_sort_ordinal((FIXTURES / 'qrecord-one.fil').read_bytes())


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 1:
        print('usage: profiles.py <out.fil>', file=sys.stderr)
        return 2
    data = build_one()
    Path(argv[0]).write_bytes(data)
    print(hashlib.sha256(data).hexdigest(), len(data))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
