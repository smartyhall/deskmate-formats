"""Publish the FR-01B native acceptance specimens and their manifest entries.

Copies the four application-saved QRECORD databases out of the campaign's
private extraction tree into the committed synthetic-fixture directory, writes
REUSE sidecars and appends manifest records with exact digests and provenance.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated'
FILER = FIXTURES / 'filer'
PRIVATE = ROOT / 'local-results' / 'fr01b'
SIDECAR = ('SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall\n'
           'SPDX-License-Identifier: GPL-3.0-or-later OR CC-BY-4.0\n')

#: trial, DOS candidate name, published name, parent fixture, insertion fields,
#: asserted position, expected native order.
SPECIMENS = [
    ('a1-second-after', 'QSECOND.FIL', 'qrecord-native-append-second-20261207.fil',
     'filer/qrecord-one.fil', ['M9K2'], 1,
     'F7Q9 (ID 16) at 0x1800 then M9K2 (ID 17) at 0x1808; index order 16, 17'),
    ('a2-third-after', 'QTHIRD.FIL', 'qrecord-native-append-third-20261207.fil',
     'filer/qrecord-empty.fil', ['F7Q9', 'M9K2', 'Z9Q5'], None,
     'F7Q9, M9K2 and Z9Q5 as IDs 16, 17, 18 at 0x1800, 0x1808 and 0x1810; index 16, 17, 18'),
    ('a3-first-before', 'QFIRST.FIL', 'qrecord-native-prepend-first-20261207.fil',
     'filer/qrecord-one.fil', ['A1B2'], 0,
     'F7Q9 (ID 16) at 0x1800 then A1B2 (ID 17) at 0x1808; index order 17, 16'),
    ('a4-duplicate-key', 'QDUP.FIL', 'qrecord-native-duplicate-key-20261207.fil',
     'filer/qrecord-one.fil', ['F7Q9'], 1,
     'two equal F7Q9 keys as IDs 16 and 17 at 0x1800 and 0x1808; index order 16, 17'),
]

ORIGIN = ('Tool-generated QRECORD-schema database written by '
          'deskmate_formats.filer_writer.append_record, delivered on a virtual '
          'floppy and opened in native Filer 3.05. Records -> Count reported '
          '{count} selected of {count}; Escape saved it, and the extracted file '
          'is byte-identical to the candidate.')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    manifest_path = FIXTURES / 'manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    known = {entry['path'] for entry in manifest['fixtures']}
    for trial, dos_name, published, parent, fields, position, expected in SPECIMENS:
        saved = PRIVATE / 'extracts' / trial / 'DESKMATE' / 'QRECORD.FIL'
        candidate = PRIVATE / 'candidates' / trial / dos_name
        if saved.read_bytes() != candidate.read_bytes():
            raise SystemExit(f'{trial}: saved file differs from its candidate')
        target = FILER / published
        shutil.copyfile(saved, target)
        target.with_name(target.name + '.license').write_text(SIDECAR, encoding='utf-8')
        relative = f'filer/{published}'
        if relative in known:
            raise SystemExit(f'{relative} is already manifested')
        source = ROOT / 'tests' / 'fixtures' / 'application-generated' / parent
        count = len(fields)
        manifest['fixtures'].append({
            'path': relative,
            'size': target.stat().st_size,
            'sha256': digest(target),
            'application': 'Tandy DeskMate Filer / Form Setup',
            'version': 'DeskMate 3.05.00',
            'experiment': '2026-12-07 FR-01B native acceptance of a nonempty-table append',
            'origin': ORIGIN.format(count=count),
            'expected_content': expected + '; DATA count and next-ID advance, and no other byte of the file changes.',
            'generation_method': (
                f'filer_writer.append_record over {parent} with {fields!r}'
                + (f', index_position={position}' if position is not None else
                   ', appended one record at a time at the end of the index')),
            'evidence_class': 'Native Filer save of tool-generated data',
            'synthetic_data': True,
            'native_saved': True,
            'source_path': parent,
            'source_sha256': digest(source),
        })
        print(relative, digest(target))
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
