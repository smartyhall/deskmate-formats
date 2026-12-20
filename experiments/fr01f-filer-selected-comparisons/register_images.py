"""Publish the representative FR-01F documentary captures.

Captures are copied from the stopped private trial shot directories named by
their receipts, hashed and registered under website/reference-images.json with
REUSE sidecars. The source PNGs remain unchanged in private evidence.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = Path('C:/DeskMateLab/private-evidence/fr01f-filer-selected-records')
MANIFEST = ROOT / 'website' / 'reference-images.json'
ASSETS = ROOT / 'website' / 'src' / 'assets' / 'reference' / 'format-fr01f'
SIDECAR = ('SPDX-FileCopyrightText: Tandy Corporation (underlying software interface)\n'
           'SPDX-License-Identifier: LicenseRef-DeskMate-Documentary-Capture\n')

MEMBERSHIP_HEADING = '2. Direct selected-record membership and traversal'
COMPARISON_HEADING = '3. Typed comparison semantics on CARMAINT'
INTERACTION_HEADING = '4. Interaction conventions and validation'

ENTRIES = [
    {
        'id': 'ui.filer.fr01f-membership-count',
        'trial': 'membership-pilot', 'shot': 'count.png',
        'file': 'ui.filer.fr01f-membership-count.png',
        'caption': (
            'Native Filer Find on the synthetic 16-record QRECORD fixture with '
            'FTXT_A Greater or equal T09 reports 8 records selected out of 16. '
            'Keyboard-only Ctrl+First, Ctrl+Next, Ctrl+Previous and Ctrl+Last '
            'traversal of the selected set recorded the membership T09 through '
            'T16 in physical selected order T11, T14, T09, T12, T15, T13, T16, '
            'T10. Selection membership, count and display order are distinct; '
            'the saved file stayed byte-identical.'),
        'alt': (
            'Filer message box over an empty QRECORD record view reading 8 '
            'records are selected out of the 16 in the file, with T11 in the '
            'top-left record field.'),
        'section_heading': MEMBERSHIP_HEADING,
    },
    {
        'id': 'ui.filer.fr01f-membership-first',
        'trial': 'membership-pilot', 'shot': 'nav-first.png',
        'file': 'ui.filer.fr01f-membership-first.png',
        'caption': (
            'After Find FTXT_A Greater or equal T09 and Ctrl+First, keyboard '
            'selection traversal showed selected record T11, not the first '
            'record in display order. Repeated Ctrl+Next visited T14, T09, T12, '
            'T15, T13, T16 and T10 while skipping the eight nonselected records.'),
        'alt': (
            'Filer record view with T11 in the top-left value field and the '
            'First, Next, Prev and Last buttons along the bottom.'),
        'section_heading': MEMBERSHIP_HEADING,
    },
    {
        'id': 'ui.filer.fr01f-membership-last',
        'trial': 'membership-pilot', 'shot': 'nav-last.png',
        'file': 'ui.filer.fr01f-membership-last.png',
        'caption': (
            'Ctrl+Last after the same unsorted Find showed selected record T10. '
            'In the original trial Ctrl+Next at T10 stayed on T10; the dedicated '
            '2026-12-18 backward trial observed Ctrl+Last T10 followed by ten '
            'Ctrl+Previous presses traversing T16, T13, T15, T12, T09, T14 and T11 '
            'and then staying on T11 for the eighth, ninth and tenth presses, and '
            'Ctrl+First T11 followed by Ctrl+Previous also staying on T11. Selected-set '
            'traversal saturates at both ends and does not wrap.'),
        'alt': (
            'Filer record view with T10 in the top-left value field and the '
            'First, Next, Prev and Last buttons along the bottom.'),
        'section_heading': MEMBERSHIP_HEADING,
    },
    {
        'id': 'ui.filer.fr01f-membership-sorted-first',
        'trial': 'membership-sorted-find', 'shot': 'nav-first.png',
        'file': 'ui.filer.fr01f-membership-sorted-first.png',
        'caption': (
            'On the natively sorted 16-record save with the same Find FTXT_A '
            'Greater or equal T09 (8 of 16), Ctrl+First showed T09 and Ctrl+Next '
            'visited T09 through T16. The dedicated 2026-12-18 backward trial '
            'observed Ctrl+First T09 then Ctrl+Previous staying on T09, and Ctrl+Last '
            'T16 then ten Ctrl+Previous presses traversing T15 through T09 and staying '
            'on T09. The selected membership matched the unsorted pilot, but traversal '
            'followed sorted index/display order; saved bytes matched the sorted '
            'candidate.'),
        'alt': (
            'Filer record view with T09 in the top-left value field on the '
            'sorted QRECORD database.'),
        'section_heading': MEMBERSHIP_HEADING,
    },
    {
        'id': 'ui.filer.fr01f-membership-backward-lower-bound',
        'trial': 'membership-backward-unsorted', 'shot': 'nav-back-08.png',
        'file': 'ui.filer.fr01f-membership-backward-lower-bound.png',
        'caption': (
            'Dedicated backward-navigation trial on the unsorted 16-record fixture '
            'with Find FTXT_A Greater or equal T09 (8 of 16). Ctrl+Last showed T10; '
            'seven Ctrl+Previous presses traversed T16, T13, T15, T12, T09, T14 and '
            'the first selected record T11; this eighth press beyond the first stayed '
            'on T11, as did the ninth and tenth presses and Ctrl+First followed by '
            'Ctrl+Previous. The selected set was visited in reverse physical selected '
            'order and the lower bound did not wrap.'),
        'alt': (
            'Filer record view with T11 in the top-left value field after repeated '
            'Ctrl+Previous traversal from Ctrl+Last on the unsorted QRECORD '
            'database.'),
        'section_heading': MEMBERSHIP_HEADING,
    },
    {
        'id': 'ui.filer.fr01f-membership-sorted-backward-lower-bound',
        'trial': 'membership-backward-sorted', 'shot': 'nav-back-08.png',
        'file': 'ui.filer.fr01f-membership-sorted-backward-lower-bound.png',
        'caption': (
            'Dedicated backward-navigation trial on the natively sorted 16-record save '
            'with Find FTXT_A Greater or equal T09 (8 of 16). Ctrl+Last showed T16; '
            'seven Ctrl+Previous presses traversed T15, T14, T13, T12, T11, T10 and '
            'the first selected record T09; this eighth press beyond the first stayed '
            'on T09, as did the ninth and tenth presses and Ctrl+First followed by '
            'Ctrl+Previous. The selected set was visited in reverse sorted order and '
            'the lower bound did not wrap.'),
        'alt': (
            'Filer record view with T09 in the top-left value field after repeated '
            'Ctrl+Previous traversal from Ctrl+Last on the sorted QRECORD '
            'database.'),
        'section_heading': MEMBERSHIP_HEADING,
    },
    {
        'id': 'ui.filer.fr01f-compare-text-range',
        'trial': 'cmp-text-range', 'shot': 'count.png',
        'file': 'ui.filer.fr01f-compare-text-range.png',
        'caption': (
            'Native Filer Find on the 13-record CARMAINT comparison save with '
            'Serviced by: From alpha to beta reports 8 records selected out of '
            '13. Direct selected-set enumeration recorded ALFA2 and R01 through '
            'R07: K-column text comparison is case-insensitive and both range '
            'bounds are inclusive. The saved file stayed byte-identical.'),
        'alt': (
            'CARMAINT form behind a Filer message box reading 8 records are '
            'selected out of the 13 in the file, with R02 shown at left.'),
        'section_heading': COMPARISON_HEADING,
    },
    {
        'id': 'ui.filer.fr01f-compare-mileage-ge',
        'trial': 'cmp-mileage-ge', 'shot': 'count.png',
        'file': 'ui.filer.fr01f-compare-mileage-ge.png',
        'caption': (
            'Mileage Greater or equal with typed 10 (shown under the numeric '
            'mask as ",  1.0") reports 9 records selected out of 13. Direct '
            'membership is R02 through R10: stored strings "2", "5" and "9" '
            'compare greater than "10" at the first character. K-column '
            'numeric-looking values use lexical string comparison, not '
            'numeric comparison.'),
        'alt': (
            'CARMAINT form behind a Filer message box reading 9 records are '
            'selected out of the 13 in the file, with R02 shown at left.'),
        'section_heading': COMPARISON_HEADING,
    },
    {
        'id': 'ui.filer.fr01f-compare-next-ge',
        'trial': 'cmp-next-ge', 'shot': 'count.png',
        'file': 'ui.filer.fr01f-compare-next-ge.png',
        'caption': (
            'Next Scheduled : (kind N) Greater or equal with typed 10 reports 6 '
            'records selected out of 13. Direct membership is R04, R05, R06, '
            'R07, R08 and R10 (stored numeric 10, 20, 100, 200, 1000 and 11), '
            'excluding 0, 2, 5, 9 and blanks. Unlike the K-column Mileage and '
            'Cost controls, this N field compares numerically.'),
        'alt': (
            'CARMAINT form behind a Filer message box reading 6 records are '
            'selected out of the 13 in the file.'),
        'section_heading': COMPARISON_HEADING,
    },
    {
        'id': 'ui.filer.fr01f-compare-date-range',
        'trial': 'cmp-date-range', 'shot': 'value2-typed.png',
        'file': 'ui.filer.fr01f-compare-date-range.png',
        'caption': (
            'Date From... to... with typed 01012027 and 12312027 displays '
            '01/01/2027 and 12/31/2027 under the MM/DD/YYYY mask; the trial then '
            'reported 9 records selected out of 13. Direct membership was R02 '
            'through R10: comparison is lexical over the stored MMDDYYYY digits, '
            'not chronological, so 2026 rows with months 02, 11 and 12 and the '
            '2028-01-01 row R10 fall inside the range while some 2027 dates '
            'would not.'),
        'alt': (
            'Filer Find Records dialog with Date selected, From... to... marked, '
            'the Value boxes showing 01/01/2027 and 12/31/2027 and the predicate '
            'line reading Date is from 01/01/2027 to.'),
        'section_heading': COMPARISON_HEADING,
    },
    {
        'id': 'ui.filer.fr01f-probe-range-tab',
        'trial': 'probe-tab-from-to', 'shot': 'after-value2-tab.png',
        'file': 'ui.filer.fr01f-probe-range-tab.png',
        'caption': (
            'With From... to... selected and R01 and R10 typed, Tab from the '
            'first Value moved to the second Value and a further Tab moved to '
            'the OK button. The predicate line updated from "from R01 to" to '
            '"from R01 to R10" only when focus left the second Value; a '
            'further Tab moved to CLEAR.'),
        'alt': (
            'Filer Find Records dialog with From... to... selected, R01 and '
            'R10 in the two Value boxes, the OK button highlighted and the '
            'predicate line reading Find records where: from R01 to R10.'),
        'section_heading': INTERACTION_HEADING,
    },
    {
        'id': 'ui.filer.fr01f-probe-blank-second',
        'trial': 'probe-from-blank-second', 'shot': 'after-enter-blank2.png',
        'file': 'ui.filer.fr01f-probe-blank-second.png',
        'caption': (
            'With From... to... selected, R01 in the first Value and the second '
            'Value left blank, Enter did not execute the Find. Filer showed '
            '"You must enter a value in the edit field." with an OK button.'),
        'alt': (
            'Filer Message dialog over the Find Records dialog reading You must '
            'enter a value in the edit field.'),
        'section_heading': INTERACTION_HEADING,
    },
    {
        'id': 'ui.filer.fr01f-probe-letter-mask',
        'trial': 'probe-next-letters', 'shot': 'letters-typed.png',
        'file': 'ui.filer.fr01f-probe-letter-mask.png',
        'caption': (
            'In the Next Scheduled : (kind N) Value control, typing AB12 '
            'discarded the letters and kept the digits, displayed as " 1.2" '
            'under the field mask; Enter then executed the Find. The '
            'numeric-looking Mileage control rejected AB and left the value '
            'blank, so Enter showed the edit-field validation message.'),
        'alt': (
            'Filer Find Records dialog with Next Scheduled : selected, Greater '
            'or equal marked, the Value box showing " , 1.2" and the predicate '
            'line naming Next Scheduled : as greater than or equal to.'),
        'section_heading': INTERACTION_HEADING,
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
        target.with_name(target.name + '.license').write_bytes(SIDECAR.encode('utf-8'))
        width, height = int.from_bytes(data[16:20], 'big'), int.from_bytes(data[20:24], 'big')
        entry = {
            'id': spec['id'],
            'path': f"format-fr01f/{spec['file']}",
            'source_id': f"deskmate-visual-fr01f-{spec['id'].split('fr01f-')[-1]}",
            'caption': spec['caption'],
            'alt': spec['alt'],
            'page_id': 'research.filer-selected-comparisons',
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
