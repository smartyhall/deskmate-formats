"""Add the FR-01C documentary captures to the reference image manifest.

The two published captures are native Filer message boxes from trials that ran
the mouse-readiness preflight. Digests and sizes are read from the files, so the
manifest cannot describe bytes it does not have.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / 'website' / 'reference-images.json'
ASSETS = ROOT / 'website' / 'src' / 'assets' / 'reference' / 'format-fr01c'

ENTRIES = [
    {
        'id': 'ui.filer.fr01c-165-record-count',
        'path': 'format-fr01c/ui.filer.fr01c-165-record-count.png',
        'source_id': 'deskmate-visual-fr01c-165-record-20261214',
        'caption': (
            'Native Filer 3.05 reports "165 records are selected out of the 165 in '
            'the file" for a QRECORD database grown one record at a time in a '
            'policy-compliant session. The saved file holds four full 41-tuple index '
            'groups on one page and a single tuple on a second index page, which '
            'places the measured second-page boundary at 165 records rather than at '
            '81. Captured 2026-12-14 after the mandatory mouse-readiness preflight.'),
        'alt': (
            'Filer message box reading 165 records are selected out of the 165 in '
            'the file, with the title bar naming C:\\DESKMATE\\QRECORD.FIL and an OK '
            'button.'),
        'page_id': 'research.filer-index-boundaries',
        'section_heading': 'The second index page appears at the 165th tuple',
    },
    {
        'id': 'ui.filer.fr01c-42-record-count',
        'path': 'format-fr01c/ui.filer.fr01c-42-record-count.png',
        'source_id': 'deskmate-visual-fr01c-42-record-20261214',
        'caption': (
            'Native Filer 3.05 reports "42 records are selected out of the 42 in the '
            'file". The saved database holds 41 index tuples in the first group and '
            'one in the second, which is where the measured group boundary falls: '
            'a group fills to its 41-slot capacity and no redistribution happens at '
            '20 tuples. Captured 2026-12-14 after the mandatory mouse-readiness '
            'preflight.'),
        'alt': (
            'Filer message box reading 42 records are selected out of the 42 in the '
            'file, with the title bar naming C:\\DESKMATE\\QRECORD.FIL and an OK '
            'button.'),
        'page_id': 'research.filer-index-boundaries',
        'section_heading': 'The group boundary is 41 tuples, not 20',
    },
]

RIGHTS = ('Historical UI documentation under the operator\'s 2026-11-21 '
          'documentary-image authorization. Original interface: Tandy Corporation. '
          'Original vendor rights are retained. Captured in the campaign\'s own '
          'emulated guest with synthetic test records after the mandatory '
          'mouse-readiness preflight.')


def main():
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    by_id = {entry['id']: entry for entry in manifest['images']}
    for spec in ENTRIES:
        asset = ASSETS / Path(spec['path']).name
        data = asset.read_bytes()
        width, height = int.from_bytes(data[16:20], 'big'), int.from_bytes(data[20:24], 'big')
        entry = dict(spec)
        entry.update({
            'sha256': hashlib.sha256(data).hexdigest(),
            'source_sha256': hashlib.sha256(data).hexdigest(),
            'size': len(data),
            'width': width,
            'height': height,
            'origin': 'documentary-software-ui-capture',
            'rights_note': RIGHTS,
        })
        if spec['id'] in by_id:
            manifest['images'][manifest['images'].index(by_id[spec['id']])] = entry
        else:
            manifest['images'].append(entry)
        print(spec['id'], entry['sha256'], entry['size'], f'{width}x{height}')
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
                        encoding='utf-8')
    print('images now', len(manifest['images']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
