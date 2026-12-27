"""Deterministic FR-01G candidates over the qualified unsorted Filer writer.

Candidates are inputs only. Native Filer performs every Add, Delete, Sort and
Find operation and saves the extracted result.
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


def digest(data):
    return hashlib.sha256(data).hexdigest()


def _build_total(total):
    data = (FIXTURES / 'qrecord-one.fil').read_bytes()
    count = 1
    for index in range(16, 16 + total - 1):
        data = filer_writer.append_record(
            data, [f'R{index:03d}'], index_position=count)
        count += 1
    return data


BUILDERS = {
    'total-239': lambda: _build_total(239),
    'total-238': lambda: _build_total(238),
    'total-480': lambda: _build_total(480),
}

if __name__ == '__main__':
    for name, builder in BUILDERS.items():
        data = builder()
        print(name, len(data), digest(data))
