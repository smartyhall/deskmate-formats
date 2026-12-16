"""Publish the representative FR-01E documentary captures.

Captures are copied from the stopped private trial shot directories named by
their receipts, hashed and registered under website/reference-images.json with
REUSE sidecars. The source PNGs remain unchanged in private evidence.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = Path('C:/DeskMateLab/private-evidence/fr01e-filer-index-reconstruction')
MANIFEST = ROOT / 'website' / 'reference-images.json'
ASSETS = ROOT / 'website' / 'src' / 'assets' / 'reference' / 'format-fr01e'
SIDECAR = ('SPDX-FileCopyrightText: Tandy Corporation (underlying software interface)\n'
           'SPDX-License-Identifier: LicenseRef-DeskMate-Documentary-Capture\n')

ENTRIES = [
    {
        'id': 'ui.filer.fr01e-carmaint-nonkey-edit',
        'trial': 'life-edit-nonkey-carmaint', 'shot': 'field-edited.png',
        'file': 'ui.filer.fr01e-carmaint-nonkey-edit.png',
        'caption': (
            'Native Filer 3.05 shows the shipped CARMAINT six-row example during the '
            'in-place edit of CASEA row ID 19: Serviced by changed from SVC1 to NEW1. '
            'The saved file kept sort ordinals [3, 1], group occupancy 6, and the same '
            'index key and ID order, showing a non-key edit did not move the tuple.'),
        'alt': (
            'CARMAINT Automotive Maintenance and Repair Records form in Filer with '
            'the CASEA car record, car illustration, and the Serviced by field '
            'showing NEW1 highlighted.'),
        'section_heading': '2. Record lifecycle under a native sort order',
    },
    {
        'id': 'ui.filer.fr01e-find-case-equal',
        'trial': 'find-case-equal', 'shot': 'count.png',
        'file': 'ui.filer.fr01e-find-case-equal.png',
        'caption': (
            'Native Filer Find on the mixed 21-record QRECORD database with FTXT_A '
            'equal ALPHA reports 3 records selected out of 21. The count is consistent '
            'with case-insensitive equality for Alpha, ALPHA, and alpha, but the selected '
            'rows were not enumerated. The saved file remained byte-identical.'),
        'alt': (
            'Filer message box over QRECORD reading 3 records are selected out of '
            'the 21 in the file, with the top-left value field showing alpha.'),
        'section_heading': '3. Selection semantics and count observations',
    },
    {
        'id': 'ui.filer.fr01e-find-range',
        'trial': 'find-range', 'shot': 'count.png',
        'file': 'ui.filer.fr01e-find-range.png',
        'caption': (
            'Native Filer Find on the mixed 21-record QRECORD database with FTXT_A '
            'From R020 to R025 reports 6 records selected out of 21. The count is '
            'consistent with inclusive endpoints and the six present values R020 through '
            'R025, but the selected rows were not enumerated; the saved bytes were unchanged.'),
        'alt': (
            'Filer message box over QRECORD reading 6 records are selected out of '
            'the 21 in the file, with R023 shown at top left.'),
        'section_heading': '3. Selection semantics and count observations',
    },
    {
        'id': 'ui.filer.fr01e-find-ge',
        'trial': 'find-ge', 'shot': 'count.png',
        'file': 'ui.filer.fr01e-find-ge.png',
        'caption': (
            'Native Filer Find on the mixed 21-record QRECORD database with FTXT_A '
            'Greater or equal R024 reports 5 records selected out of 21. The count is '
            'consistent with collation-wide text comparison covering R024, R025, R026, '
            'ZOO, and zz, but the selected rows and comparison routine were not directly '
            'observed; saved bytes were unchanged.'),
        'alt': (
            'Filer message box over QRECORD reading 5 records are selected out of '
            'the 21 in the file, with ZOO shown at top left.'),
        'section_heading': '3. Selection semantics and count observations',
    },
    {
        'id': 'ui.filer.fr01e-find-carmaint-numeric',
        'trial': 'find-carmaint-numeric-ge', 'shot': 'count.png',
        'file': 'ui.filer.fr01e-find-carmaint-numeric.png',
        'caption': (
            'Native Filer Find on the six-row CARMAINT example with Mileage Greater '
            'or equal and typed value 10 reports 3 records selected out of 6. The count '
            'is consistent with including the record whose stored Mileage is 9, but the '
            'selected rows were not enumerated; the masked value display and count do '
            'not establish numeric comparison, and the saved file was byte-identical.'),
        'alt': (
            'CARMAINT form behind a Filer message box reading 3 records are selected '
            'out of the 6 in the file, with CASEA visible.'),
        'section_heading': '3. Selection semantics and count observations',
    },
    {
        'id': 'ui.filer.fr01e-find-carmaint-date',
        'trial': 'find-carmaint-date-range', 'shot': 'count.png',
        'file': 'ui.filer.fr01e-find-carmaint-date.png',
        'caption': (
            'Native Filer Find on the six-row CARMAINT example with Date From '
            '01022026 to 11052026 (the date mask displays 01/02/2026 and '
            '11/05/2026) reports 2 records selected out of 6. The count is consistent '
            'with including both endpoint dates CASEA and CASEB and excluding blank and '
            '12/31/2026 values, but the selected rows were not enumerated. Saved bytes '
            'remained identical.'),
        'alt': (
            'CARMAINT form behind a Filer message box reading 2 records are selected '
            'out of the 6 in the file.'),
        'section_heading': '3. Selection semantics and count observations',
    },
]

RIGHTS = ('Historical UI documentation under the operator\'s 2026-11-21 '
          'documentary-image authorization. Original interface: Tandy Corporation. '
          'Original vendor rights are retained. Captured in the campaign\'s own '
          'emulated guest with synthetic QRECORD test records or the shipped '
          'CARMAINT example after the mandatory mouse-readiness preflight.')


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    by_id = {entry['id']: entry for entry in manifest['images']}
    for spec in ENTRIES:
        trial = json.loads((PRIVATE / 'native' / 'trials' / f"{spec['trial']}.json").read_text(encoding='utf-8'))
        receipt = json.loads(Path(trial['receipt']).read_text(encoding='utf-8'))
        source = Path(receipt['shots_dir']) / spec['shot']
        data = source.read_bytes()
        target = ASSETS / spec['file']
        target.write_bytes(data)
        target.with_name(target.name + '.license').write_text(SIDECAR, encoding='utf-8')
        width, height = int.from_bytes(data[16:20], 'big'), int.from_bytes(data[20:24], 'big')
        entry = {
            'id': spec['id'],
            'path': f"format-fr01e/{spec['file']}",
            'source_id': f"deskmate-visual-fr01e-{spec['id'].split('fr01e-')[-1]}",
            'caption': spec['caption'],
            'alt': spec['alt'],
            'page_id': 'research.filer-index-reconstruction',
            'section_heading': spec['section_heading'],
            'sha256': hashlib.sha256(data).hexdigest(),
            'source_sha256': hashlib.sha256(data).hexdigest(),
            'size': len(data),
            'width': width,
            'height': height,
            'origin': 'documentary-software-ui-capture',
            'rights_note': RIGHTS,
        }
        if spec['id'] in by_id:
            manifest['images'][manifest['images'].index(by_id[spec['id']])] = entry
        else:
            manifest['images'].append(entry)
        print(entry['id'], entry['sha256'][:16], entry['size'], f'{width}x{height}',
              'from', spec['trial'], spec['shot'])
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
                        encoding='utf-8')
    print('images now', len(manifest['images']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
