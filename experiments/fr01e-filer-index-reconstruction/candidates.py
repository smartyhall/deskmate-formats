"""Deterministic unsorted QRECORD candidates for FR-01E native Sort trials.

Every candidate is tool-generated from the committed empty or one-record
QRECORD fixture through the qualified FR-01C writer, which native Filer 3.05
accepts. Native Filer performs the measured Sort and saves the published
result. The writer is used only to avoid repeating already-qualified native
growth trials; no candidate contains a declared sort ordinal.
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

#: A scrambled set that exercises case, equality/inequality, duplicates,
#: ASCII ordering and inclusive-looking range boundaries.
MIXED_KEYS = (
    'R023', 'alpha', 'DUPL', 'ZOO', 'ALPHA', 'R020', 'zz', 'Beta',
    'DUPL', 'R025', 'aardvark', 'R022', 'BETA', 'R026', 'Alpha',
    'DUPL', 'R019', 'beta', 'R021', 'DUPL', 'R024',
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


def build_total(total, *, descending=False):
    """F7Q9 plus ascending or descending R016.. keys, total records."""
    if total < 1 or total > 241:
        raise ValueError('total outside the measured one-byte row-ID range')
    keys = [f'R{index:03d}' for index in range(16, 16 + total - 1)]
    if descending:
        keys.reverse()
    return _build('qrecord-one.fil', 1, keys)


def build_keys(keys):
    return _build('qrecord-empty.fil', 0, keys)


def build_mixed():
    return build_keys(MIXED_KEYS)


def build_zigzag(total=42):
    keys = [f'R{index:03d}' for index in range(16, 16 + total - 1)]
    zigzag = []
    while keys:
        zigzag.append(keys.pop(0))
        if keys:
            zigzag.append(keys.pop())
    return _build('qrecord-one.fil', 1, zigzag)



def build_prefix_all(count=42):
    return build_keys([f'PRE{index:02d}' for index in range(count)])


def build_duplicates_all(count=42, value='DUPL'):
    return build_keys([value] * count)


BUILDERS = {
    'total-22': lambda: build_total(22),
    'total-22-desc': lambda: build_total(22, descending=True),
    'total-41': lambda: build_total(41),
    'total-41-desc': lambda: build_total(41, descending=True),
    'total-42': lambda: build_total(42),
    'total-42-zigzag': build_zigzag,
    'total-84': lambda: build_total(84),
    'total-85': lambda: build_total(85),
    'total-85-desc': lambda: build_total(85, descending=True),
    'total-101': lambda: build_total(101),
    'total-102': lambda: build_total(102),
    'mixed': build_mixed,
    'prefix-all-42': lambda: build_prefix_all(42),
    'duplicates-all-42': lambda: build_duplicates_all(42),
}

if __name__ == '__main__':
    for name, builder in BUILDERS.items():
        data = builder()
        print(name, len(data), digest(data))
