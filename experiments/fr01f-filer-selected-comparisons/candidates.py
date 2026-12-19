"""Deterministic FR-01F candidates over the qualified unsorted Filer writer.

Candidates are inputs only. Native Filer performs every measured Find, Add,
Sort and clear operation and saves the extracted result. The builder reuses
the FR-01E qualified unsorted single-field QRECORD profile; it never writes a
sort ordinal, a sorted route or a stale directory tail.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT / 'src'))

from deskmate_formats import filer_writer  # noqa: E402

FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated' / 'filer'
EXAMPLE = ROOT / 'tests' / 'fixtures' / 'example-derived' / 'filer'

#: Unique identifiers in deliberately non-sorted physical order:
#: T07 T02 T11 T05 T14 T01 T09 T12 T04 T15 T06 T03 T13 T08 T16 T10.
MEMBERSHIP_KEYS = (
    'T07', 'T02', 'T11', 'T05', 'T14', 'T01', 'T09', 'T12',
    'T04', 'T15', 'T06', 'T03', 'T13', 'T08', 'T16', 'T10',
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def _build(base_name, initial_count, keys):
    data = (FIXTURES / base_name).read_bytes()
    count = initial_count
    for value in keys:
        data = filer_writer.append_record(
            data, [value], index_position=None if count == 0 else count)
        count += 1
    return data


def build_keys(keys):
    return _build('qrecord-empty.fil', 0, keys)


def build_membership():
    return build_keys(MEMBERSHIP_KEYS)


def build_prefix_long(count=42, prefix='ABCDEFGHIJKL'):
    """All keys share a prefix far longer than the ten-byte routing key."""
    return build_keys([f'{prefix}{index:02d}' for index in range(count)])


def build_prefix_long_split(count=42):
    """Shared nine-byte prefix with a distinguishing tenth byte per record."""
    keys = [f'SHAREDPRE{chr(65 + index // 10)}{index:02d}'
            for index in range(count)]
    return build_keys(keys)


def build_total(total, *, descending=False):
    if total < 1 or total > 241:
        raise ValueError('total outside the measured one-byte row-ID range')
    keys = [f'R{index:03d}' for index in range(16, 16 + total - 1)]
    if descending:
        keys.reverse()
    return _build('qrecord-one.fil', 1, keys)


BUILDERS = {
    'membership-16': build_membership,
    'prefix-long-42': lambda: build_prefix_long(42),
    'prefix-long-split-42': lambda: build_prefix_long_split(42),
    'total-180': lambda: build_total(180),
    'total-230': lambda: build_total(230),
}

if __name__ == '__main__':
    for name, builder in BUILDERS.items():
        data = builder()
        print(name, len(data), digest(data))
