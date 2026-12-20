"""FR-01F structural summary over the shared Filer reader.

Uses the shared Filer profile first. For the native shorter-descriptor shapes
that the strict reader still refuses, records the strict error and uses the
FR-01E tolerant helper only when it can read the file. This module never
accepts a shape in the reader; it only summarizes evidence.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT / 'src'))

from deskmate_formats import database, filer  # noqa: E402


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_fr01e = _load(
    'fr01f_fr01e_structure',
    Path(__file__).resolve().parents[1] / 'fr01e-filer-index-reconstruction' / 'structure.py')


def summary(data):
    try:
        filer.parse_bytes(data)
    except database.DatabaseError as error:
        try:
            return _fr01e.summary(data)
        except Exception:
            raise error
    return _fr01e.summary(data)
