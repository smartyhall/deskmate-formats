"""Publish the representative FR-01G documentary captures."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = Path('C:/DeskMateLab/private-evidence/fr01g-filer-identifier-lifecycle')
MANIFEST = ROOT / 'website' / 'reference-images.json'
ASSETS = ROOT / 'website' / 'src' / 'assets' / 'reference' / 'format-fr01g'
SIDECAR = ('SPDX-FileCopyrightText: Tandy Corporation (underlying software interface)\n'
           'SPDX-License-Identifier: LicenseRef-DeskMate-Documentary-Capture\n')
DELETE_HEADING = '4. Deletion, retired rows and additions after deletion'
SORTED_HEADING = '5. Sorted index maintenance'
SELECTED_HEADING = '6. Selected-set mutation'

ENTRIES = [
    {
        'id': 'ui.filer.fr01g-delete-first-confirm',
        'trial': 'del-first-add', 'shot': 'delete-confirm.png',
        'file': 'ui.filer.fr01g-delete-first-confirm.png',
        'caption': (
            'Native Filer delete confirmation on the 240-record ID-16-255 save '
            'after Ctrl+First targeted the first record F7Q9. Enter confirmed '
            'the delete; the saved file kept a 0x44 retired-row tombstone at '
            'the original offset, removed only its index tuple, wrote token5 '
            '001, and did not renumber the remaining live IDs.'),
        'alt': (
            'Filer record view with F7Q9 in the top-left field and a Filer '
            'Message box reading Delete record ? with OK and CANCEL buttons.'),
        'section_heading': DELETE_HEADING,
    },
    {
        'id': 'ui.filer.fr01g-add-after-delete',
        'trial': 'del-first-add', 'shot': 'add-after-delete-typed.png',
        'file': 'ui.filer.fr01g-add-after-delete-typed.png',
        'caption': (
            'After deleting the first record in the same native session, Ctrl+E '
            'opened a blank form and typed NEWX. The saved file has NEWX as a '
            'new 240th live record with identifier 272 (header 81 10) at the '
            'next physical offset; retired ID 16 was not reused and token5 '
            'stayed 001 while next-ID advanced to 00273.'),
        'alt': (
            'Filer record view showing NEWX in the top-left value field after '
            'the delete-and-add trial.'),
        'section_heading': DELETE_HEADING,
    },
    {
        'id': 'ui.filer.fr01g-count-481',
        'trial': 'writer-total481-count', 'shot': 'count.png',
        'file': 'ui.filer.fr01g-count-481.png',
        'caption': (
            'Cold reopen of the 481-record native save and F4 Records Count. '
            'Filer reported "481 records are selected out of the 481 in the '
            'file." Closing and saving reproduced the input bytes exactly '
            '(SHA-256 1954ce8b...f69fe), with no identifier change, token '
            'rewrite or index reshaping.'),
        'alt': (
            'Filer Message box reading 481 records are selected out of the '
            '481 in the file, with an OK button, over the record view.'),
        'section_heading': '2. Identifier exhaustion and native row framing',
    },
    {
        'id': 'ui.filer.fr01g-delete-middle-confirm',
        'trial': 'del-middle-add-2', 'shot': 'delete-confirm.png',
        'file': 'ui.filer.fr01g-delete-middle-confirm.png',
        'caption': (
            'Native delete confirmation after 20 Ctrl+Next steps reached middle '
            'record R035 (ID 36) on the 240-record ID-16-255 save. The saved '
            'file kept a 0x44 retired-row tombstone for ID 36 at its original '
            'offset 0x18a0, left every other live ID unchanged, and the '
            'following NEWM addition received fresh ID 272 instead of reusing '
            'the middle identifier.'),
        'alt': (
            'Filer record view with R035 in the top-left field and a Filer '
            'Message box reading Delete record ? with OK and CANCEL buttons.'),
        'section_heading': DELETE_HEADING,
    },
    {
        'id': 'ui.filer.fr01g-selected-edit-count',
        'trial': 'sel-edit-nomatch', 'shot': 'count.png',
        'file': 'ui.filer.fr01g-selected-edit-count.png',
        'caption': (
            'Sorted 16-record membership fixture after native Find FTXT_A >= '
            'T09 and editing the selected T09 row to T01. Filer Count then '
            'reported "7 records are selected out of the 16 in the file." '
            'The saved file kept ID 22 at its physical offset, placed T01 at '
            'the front of the sorted index ahead of ID 21 T01, and left live '
            'counts, next-ID token 00032 and sort ordinal [1] unchanged.'),
        'alt': (
            'Filer Message box reading 7 records are selected out of the 16 in '
            'the file, with OK focused, over the record view showing T01.'),
        'section_heading': SELECTED_HEADING,
    },
    {
        'id': 'ui.filer.fr01g-carmaint-duplicate-key',
        'trial': 'carmaint-add-dups', 'shot': 'add-row-02.png',
        'file': 'ui.filer.fr01g-carmaint-duplicate-key.png',
        'caption': (
            'The third synthetic row being entered on the sorted CARMAINT save: '
            'Car R01, Date 01/03/2026, Serviced by beta, and Comments DUPTHREE. '
            'Together with DUPONE (same Car and Date) and DUPTWO (Date '
            '01/04/2026), the saved index sorts by Car then Date and places '
            'the two duplicate complete composite keys with the higher record '
            'ID first (ID 31 before ID 29).'),
        'alt': (
            'CARMAINT form with the red car illustration above fields showing '
            'Car R01, Date 01/03/2026, Serviced by beta and Comments DUPTHREE.'),
        'section_heading': SORTED_HEADING,
    },
    {
        'id': 'ui.filer.fr01g-sort-240',
        'trial': 'sort-id255', 'shot': 'sorted.png',
        'file': 'ui.filer.fr01g-sort-240.png',
        'caption': (
            'Sort Records dialog on the 240-record ID-16-255 save with FTXT_A '
            'in Sort Order and OK focused (the capture precedes the final '
            'dialog close). The saved result used sort ordinal [1], kept IDs '
            '16-255 and next-ID 00272, and created three index pages with '
            'groups 30, nine groups of 20, then 29 and an empty slot.'),
        'alt': (
            'Filer Sort Records dialog showing FTXT_A in the Fields list and '
            'Sort Order box with the OK button highlighted.'),
        'section_heading': SORTED_HEADING,
    },
    {
        'id': 'ui.filer.fr01g-sort-after-delete',
        'trial': 'sort-after-del-first', 'shot': 'sorted.png',
        'file': 'ui.filer.fr01g-sort-after-delete.png',
        'caption': (
            'Sort Records dialog on the reopened del-first save (239 live '
            'records, retired ID 16). Sorting on FTXT_A preserved the 0x44 '
            'tombstone, token5 001 and next-ID 00272, kept live IDs 17-255, '
            'and saved a three-index-page layout with groups 30, nine groups '
            'of 20, and 29.'),
        'alt': (
            'Filer Sort Records dialog showing FTXT_A in Sort Order with R016 '
            'visible in the record view behind it.'),
        'section_heading': DELETE_HEADING,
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
        source = Path(trial['shots_dir']) / spec['shot']
        data = source.read_bytes()
        target = ASSETS / spec['file']
        target.write_bytes(data)
        target.with_name(target.name + '.license').write_bytes(SIDECAR.encode('utf-8'))
        width, height = int.from_bytes(data[16:20], 'big'), int.from_bytes(data[20:24], 'big')
        entry = {
            'id': spec['id'],
            'path': f"format-fr01g/{spec['file']}",
            'source_id': f"deskmate-visual-fr01g-{spec['id'].split('fr01g-')[-1]}",
            'caption': spec['caption'],
            'alt': spec['alt'],
            'page_id': 'research.filer-identifier-lifecycle',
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
