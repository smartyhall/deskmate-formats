"""Publish FR-01G native Filer saves with manifest provenance and sidecars.

    python make_manifest.py            # publish, needs the private campaign tree
    python make_manifest.py --check    # verify committed fixtures and entries
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT / 'src'))

_spec = importlib.util.spec_from_file_location('fr01g_structure', HERE / 'structure.py')
structure = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(structure)

APP_FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated'
EXAMPLE_FIXTURES = ROOT / 'tests' / 'fixtures' / 'example-derived'
PRIVATE = Path(os.environ.get(
    'FR01G_PRIVATE', 'C:/DeskMateLab/private-evidence/fr01g-filer-identifier-lifecycle'))
APP_SIDECAR = ('SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall\n'
               'SPDX-License-Identifier: GPL-3.0-or-later OR CC-BY-4.0\n')
EXAMPLE_SIDECAR = (
    'SPDX-FileCopyrightText: Tandy Corporation (CARMAINT example document distributed with DeskMate 3.05)\n'
    'SPDX-License-Identifier: LicenseRef-Third-Party-Tandy-Example-Document\n'
    'SPDX-FileComment: Native save of the CARMAINT example document; original GRAPHICS and LAYOUTS retained. '
    'Provenance, modification and research purpose: tests/fixtures/example-derived/manifest.json.\n')
PREFLIGHT = (
    'FR-01G reused the qualified FR-01F mouse-ready baseline fr01f-mouse-ready-20261217 '
    '(image SHA-256 53ff39c492b8929c2b1b163704190a27533bf0c4a5d20f74dff7af7b33b43eb2, '
    'config SHA-256 39f83906156d7aabc1cbabfaf0769788dbbc3da5fa069edfd2ee798898b35d47) '
    'copied to a disposable working base with its manifest removed. Each visible session ran '
    'the session preflight and delivered its candidate through the shared guarded FC.EXE copy '
    'procedure before Filer opened.')
VENDOR_NOTICE = (
    'CARMAINT is the Automotive Maintenance and Repair Records example document '
    'distributed with DeskMate. Its GRAPHICS section retains the original card '
    'artwork and its LAYOUTS section retains the original form layout; Tandy '
    'Corporation retains all rights and this project does not relicense them.')

APP_SPECIMENS = [
    {
        'trial': 'add241',
        'published': 'qrecord-native-add241-241-20261227.fil',
        'demonstrates': 'native Ctrl+E append of X01 to the 240-record ID-16-255 specimen saved 241 live records; the 241st row uses the two-byte live header 81 10 (identifier 272) and DATA tokens became count 241, token5 000, next-ID 00273',
        'expected': '241 records with IDs 16-255 and 272; last physical row X01 at offset 0x237e; next-ID token 273; DATA pages [6, 8], index pages [7, 9], groups 41/41/41/41/41/36/0/0; index last tuple page 8 ID 272',
    },
    {
        'trial': 'total239-add1',
        'published': 'qrecord-native-total239-add1-240-20261227.fil',
        'demonstrates': 'writer-built 239-record candidate (keys F7Q9, R016-R253, IDs 16-254, token 255) opened in native Filer, Ctrl+E appended X01 and saved 240 records with IDs 16-255 contiguous and next-ID token 00272, showing the token jumps to 272 when the 240th live record is reached',
        'expected': '240 records with IDs 16-255 contiguous; last physical row X01 ID 255; next-ID token 272; DATA tokens 00240/000/00272; groups 41/41/41/41/41/35/0/0',
    },
    {
        'trial': 'writer-total480-add1',
        'published': 'qrecord-native-writer480-add481-20261227.fil',
        'demonstrates': 'native Filer opened the writer-built 480-record candidate (IDs 16-255 and 272-511, token 528), Ctrl+E appended W01 and saved 481 live records with the new identifier 528 (header 82 10), token 002 529 and pages [6,8,10,12]/[7,9,11]; the native save equals the writer 481-record output byte for byte',
        'expected': '481 records IDs 16-255, 272-511 and 528; W01 at offset 0x3318 with header 82 10; DATA tokens 00481/000/00529; groups 41 x 11 then 30; index last tuple page 12 ID 528; SHA-256 1954ce8bee1f3015e1db427e653cae756dcd8519445d8b7ab2e38c88420f69fe',
    },
    {
        'trial': 'sort-id255',
        'published': 'qrecord-sorted-id255-240-20261227.fil',
        'demonstrates': 'explicit Sort of the 240-record ID-16-255 specimen on FTXT_A created a three-index-page sorted layout (pages 7,9,10) with 12 groups [30,20,20,20,20,20,20,20,20,20,30,0], finite terminal-key routes for groups 0-9, sentinel on the last populated group, and DATA sort ordinal [1]; live IDs, physical rows and next-ID token 00272 were unchanged',
        'expected': '240 records with IDs 16-255; DATA tokens 00240/000/00272 and sort ordinal [1]; DATA pages [6, 8], index pages [7, 9, 10]; index key order F7Q9, N01-N10, R016-R244; group routes equal the first nine terminal key bytes + 01 for groups 0-9 and sentinel for group 10',
    },
    {
        'trial': 'sort-after-del-first',
        'published': 'qrecord-sorted-after-del-first-239-20261227.fil',
        'demonstrates': 'reopening the del-first save (239 live records, retired ID 16, token5 001, next-ID 00272) and applying explicit Sort on FTXT_A preserved the retired row and token5, did not reuse or renumber ID 16, created a three-index-page sorted layout [30,20 x 9,29,0] with terminal-key routes, and only added sort ordinal [1]',
        'expected': '239 live records with IDs 17-255; one retired row ID 16 at 0x1800; DATA tokens 00239/001/00272 and sort ordinal [1]; DATA pages [6, 8], index pages [7, 9, 10]; index keys N01-N10, R016-R244 ascending; group routes finite terminal-prefix for groups 0-9, sentinel for groups 10-11',
    },
    {
        'trial': 'sel-edit-nomatch',
        'published': 'qrecord-sorted-sel-edit-16-20261227.fil',
        'demonstrates': 'native Find FTXT_A >= T09 on the sorted 16-record membership fixture, then editing selected T09 to T01: the edited record kept logical ID 22 and its physical offset, rose to the front of the saved index as T01 ahead of ID 21 T01 (higher ID first for the duplicate key), no identifier was allocated or retired, and after returning to record view F4 Count reported 7 records selected out of 16',
        'expected': '16 live records with IDs 16-31; zero retired rows; DATA tokens 00016/000/00032 and sort ordinal [1]; edited T09 row ID 22 at offset 0x182a now T01; no T09 entry; index begins (22,T01),(21,T01),(17,T02); one index group of 16 with sentinel routes',
    },
    {
        'trial': 'del-first',
        'published': 'qrecord-native-del-first-239-20261227.fil',
        'demonstrates': 'native deletion of first record F7Q9 (ID 16) from the 240-record specimen left a 0x44 retired-row tombstone at its original offset, removed only its index tuple, wrote token5 001 and kept next-ID token 00272; no live ID was renumbered',
        'expected': '239 live records with IDs 17-255 unchanged; one retired row ID 16; DATA tokens 00239/001/00272; group 0 40 tuples, all other groups unchanged; first index key moved past F7Q9',
    },
    {
        'trial': 'del-first-add',
        'published': 'qrecord-native-del-first-add-240-20261227.fil',
        'demonstrates': 'native deletion of first record F7Q9 (ID 16) followed by Ctrl+E adding NEWX to the same session saved 240 live records: the retired ID 16 was not reused, NEWX received identifier 272 with header 81 10 after ID 255 at the end of the physical stream, token5 remained 001 and next-ID advanced to 00273',
        'expected': '240 live records IDs 17-255 and 272; one retired row ID 16; NEWX physical row at final offset 0x237e with header 81 10; DATA tokens 00240/001/00273; groups 40/41/41/41/41/36/0/0; index last tuple page 8 ID 272',
    },
    {
        'trial': 'del-middle-add-2',
        'published': 'qrecord-native-del-middle-add-240-20261227.fil',
        'demonstrates': 'native navigation of 20 Ctrl+Next steps to middle record R035 (ID 36), deletion with Ctrl+Delete, and Ctrl+E addition NEWM in one session: ID 36 became a 0x44 retired-row tombstone at its original offset, IDs 16-35 and 37-255 were unchanged, the first index group shrank 41 to 40, and the addition received fresh identifier 272 with header 81 10 after ID 255 rather than reusing the middle hole',
        'expected': '240 live records IDs 16-35, 37-255 and 272; one retired row ID 36 R035 at offset 0x18a0; NEWM ID 272 header 81 10 at offset 0x237e; DATA tokens 00240/001/00273; groups 40/41/41/41/41/36/0/0; index last tuple page 8 ID 272',
    },
    {
        'trial': 'del-first-two',
        'published': 'qrecord-native-del-first-two-238-20261227.fil',
        'demonstrates': 'two consecutive native deletions of the first live record (F7Q9 ID 16, then R016 ID 17) wrote two 0x44 retired-row tombstones at their original offsets, left live IDs 18-255 unchanged, advanced token5 to 002 and kept next-ID token 00272; no renumbering or compaction occurred',
        'expected': '238 live records IDs 18-255; retired rows ID 16 at 0x1800 and ID 17 at 0x1808; DATA tokens 00238/002/00272; groups 39/41/41/41/41/35/0/0; index entries 238',
    },
    {
        'trial': 'del-id255-add',
        'published': 'qrecord-native-del-id255-add-240-20261227.fil',
        'demonstrates': 'native deletion of last record N10 (ID 255) followed by Ctrl+E adding NEWX saved 240 live records: retired ID 255 was not reused and the next-ID cursor did not roll back; NEWX received identifier 272 at the next physical offset after the retired row, token5 remained 001 and next-ID advanced to 00273',
        'expected': '240 live records IDs 16-254 and 272; one retired row ID 255 at offset 0x2377; NEWX ID 272 header 81 10 at offset 0x237e; DATA tokens 00240/001/00273; groups 41/41/41/41/41/35/0/0; index last tuple page 8 ID 272',
    },
    {
        'trial': 'del-id255',
        'published': 'qrecord-native-del-id255-239-20261227.fil',
        'demonstrates': 'native deletion of last record N10 (ID 255) from the 240-record specimen left a 0x44 retired-row tombstone at its original offset, removed its tuple, wrote token5 001 and kept next-ID token 00272; the last index group shrank 35 to 34 and earlier IDs stayed unchanged',
        'expected': '239 live records with IDs 16-254 unchanged; one retired row ID 255 at offset 0x2377; DATA tokens 00239/001/00272; groups 41/41/41/41/41/34/0/0',
    },
]

EXAMPLE_SPECIMENS = [
    {
        'trial': 'carmaint-add-dups',
        'published': 'carmaint-fr01g-dups-16-20261227.fil',
        'demonstrates': 'native Ctrl+E append of three synthetic rows with duplicate primary Car R01, two secondary Dates (01032026 and 01042026), and two duplicate complete composite keys (Car R01 + Date 01032026) into the sorted multi-key CARMAINT save; DATA sort ordinals stay [3,1], index order is Car then Date, duplicate complete keys place the higher record ID first (31 before 29), and 16 records remain one sentinel-routed group on one index page',
        'expected': '16 records with new IDs 29, 30, 31; DATA tokens 00016/000/00032 and sort ordinals [3,1]; DATA page [8], index page [9], group occupancy [16,0,0,0] with sentinel routes; index order Car R01 rows by Date 01012026, 01032026 (IDs 31 then 29), 01042026',
        'modifications': 'Three synthetic rows added through the native form (Car R01; Serviced alpha/ALPHA/beta; Comments DUPONE/DUPTWO/DUPTHREE).',
    },
]

APP_ORIGIN = (
    'Native Filer 3.05 save of synthetic QRECORD-schema test records on a '
    'disposable clone of the FR-01G working base. {demonstrates}.')
APP_GENERATION = (
    'experiments/fr01g-filer-identifier-lifecycle/run_trial.py {trial} with '
    'keyboard-only Filer routes. The committed bytes are the extracted '
    'DESKMATE/QRECORD.FIL, unmodified.')
EXAMPLE_ORIGIN = (
    'Native Filer 3.05 save of the shipped CARMAINT document with synthetic '
    'rows added through Ctrl+E. {demonstrates}. The extracted digest equals '
    'the guest digest.')
EXAMPLE_GENERATION = (
    'experiments/fr01g-filer-identifier-lifecycle/run_trial.py {trial}. The '
    'committed bytes are the extracted DESKMATE/QRECORD.FIL, unmodified.')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_trial(private, name):
    path = private / 'native' / 'trials' / f'{name}.json'
    if not path.is_file():
        raise SystemExit(f'{name}: private trial summary is missing: {path}')
    return json.loads(path.read_text(encoding='utf-8'))


def build_app_entry(specimen, *, saved, summary, trial, fixtures=None):
    return {
        'path': f"filer/{specimen['published']}",
        'size': len(saved),
        'sha256': digest(saved),
        'application': 'Tandy DeskMate Filer / Form Setup',
        'version': 'DeskMate 3.05.00',
        'experiment': '2026-12-27 FR-01G record identifier lifecycle, next-ID token and index maintenance',
        'origin': APP_ORIGIN.format(demonstrates=specimen['demonstrates']),
        'expected_content': specimen['expected'],
        'generation_method': APP_GENERATION.format(trial=specimen['trial']),
        'evidence_class': 'Native Filer save of synthetic test records',
        'synthetic_data': True,
        'native_saved': True,
        'preflight': PREFLIGHT,
        'campaign': 'format-fr01g-filer-identifier-lifecycle',
        'records_total': summary['data_table']['count'] if 'data_table' in summary else summary['record_count'],
        'index_tuples': summary.get('tuple_count', len(summary.get('index_order_ids', []))),
        'index_pages': summary['index_pages'],
        'data_pages': summary['data_pages'],
        'group_occupancy': [value['tuples'] for value in summary['groups']],
        'data_sort_ordinals': summary.get('data_sort_ordinals', []),
        'retired_rows': summary['retired_row_count'],
        'data_tokens': summary['data_tokens'],
        'next_id_token': summary['next_id_token'],
        'strict_reader': 'accepted',
        'delivered_candidate': trial['candidate'],
        'candidate_sha256': trial['candidate_sha256'],
    }


def build_example_entry(specimen, *, saved, summary, trial, fixtures):
    return {
        'application': 'Tandy DeskMate Filer',
        'version': 'DeskMate 3.05.00 (Tandy 1000 RSX release)',
        'experiment': '2026-12-27 FR-01G sorted-index duplicate-key maintenance',
        'evidence_class': 'native example-document specimen; synthetic rows added',
        'synthetic_data': False,
        'third_party_content': True,
        'vendor_notice': VENDOR_NOTICE,
        'source_document': 'DESKMATE\\CARMAINT.FIL as shipped in the DeskMate 3.05 installation.',
        'native_opened': True,
        'native_saved': True,
        'path': f"filer/{specimen['published']}",
        'size': len(saved),
        'sha256': digest(saved),
        'origin': EXAMPLE_ORIGIN.format(demonstrates=specimen['demonstrates']),
        'expected_content': specimen['expected'],
        'modifications': specimen.get('modifications', 'Synthetic rows added through the native form.'),
        'parent': 'filer/carmaint-fr01f-comparison-13-20261217.fil',
        'source_sha256': trial['candidate_sha256'],
        'campaign': 'format-fr01g-filer-identifier-lifecycle',
        'records_total': summary['record_count'],
        'index_pages': summary['index_pages'],
        'data_pages': summary['data_pages'],
        'group_occupancy': [value['tuples'] for value in summary['groups']],
        'strict_reader': 'accepted',
    }


def summary_matches(entry, summary):
    problems = []
    expected_records = (summary['data_table']['count'] if 'data_table' in summary
                        else summary['record_count'])
    for field, expected in (
            ('records_total', expected_records),
            ('index_pages', summary['index_pages']),
            ('data_pages', summary['data_pages'])):
        if entry.get(field) != expected:
            problems.append(f"{entry['path']}: {field} disagrees with the bytes")
    if 'group_occupancy' in entry and entry['group_occupancy'] != [
            value['tuples'] for value in summary['groups']]:
        problems.append(f"{entry['path']}: group_occupancy disagrees with the bytes")
    return problems


def publish_group(specimens, *, fixtures, manifest_path, entry_builder, sidecar):
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    index = {entry['path']: position for position, entry in enumerate(manifest['fixtures'])}
    for specimen in specimens:
        trial = load_trial(PRIVATE, specimen['trial'])
        saved_path = PRIVATE / 'native' / 'saved' / specimen['trial'] / 'QRECORD.FIL'
        if not saved_path.is_file():
            raise SystemExit(f"{specimen['trial']}: private trial output is missing")
        saved = saved_path.read_bytes()
        summary = structure.summary(saved)
        entry = entry_builder(specimen, saved=saved, summary=summary, trial=trial,
                              fixtures=fixtures)
        target = fixtures / entry['path']
        if target.exists() and target.read_bytes() != saved:
            raise SystemExit(f"{entry['path']}: committed fixture has different bytes")
        relative = entry['path']
        if relative in index:
            existing = manifest['fixtures'][index[relative]]
            if existing.get('sha256') not in (None, entry['sha256']):
                raise SystemExit(f'{relative}: refusing to change a published digest')
            manifest['fixtures'][index[relative]] = entry
        else:
            index[relative] = len(manifest['fixtures'])
            manifest['fixtures'].append(entry)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(saved)
        target.with_name(target.name + '.license').write_text(sidecar, encoding='utf-8')
        print(relative, entry['sha256'], f"records={entry['records_total']}",
              f"index_pages={entry['index_pages']}")
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
                             encoding='utf-8')


def check_group(specimens, *, fixtures, manifest_path, verbose=True):
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    by_path = {entry['path']: entry for entry in manifest['fixtures']}
    problems = []
    for specimen in specimens:
        relative = f"filer/{specimen['published']}"
        entry = by_path.get(relative)
        if entry is None:
            problems.append(f'{relative}: missing manifest entry')
            continue
        path = fixtures / relative
        if not path.is_file():
            problems.append(f'{relative}: missing fixture file')
            continue
        saved = path.read_bytes()
        if entry.get('size') != len(saved) or entry.get('sha256') != digest(saved):
            problems.append(f'{relative}: size or digest disagrees with the file')
        problems.extend(summary_matches(entry, structure.summary(saved)))
    if problems:
        raise SystemExit('manifest check failed:\n  ' + '\n  '.join(problems))
    if verbose:
        print(f'manifest check passed: {len(specimens)} FR-01G specimens')
    return len(specimens)


def check(*, verbose=True):
    app = check_group(APP_SPECIMENS, fixtures=APP_FIXTURES,
                      manifest_path=APP_FIXTURES / 'manifest.json', verbose=verbose)
    example = check_group(EXAMPLE_SPECIMENS, fixtures=EXAMPLE_FIXTURES,
                          manifest_path=EXAMPLE_FIXTURES / 'manifest.json', verbose=verbose)
    return app + example


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    if args.check:
        check()
        return 0
    publish_group(APP_SPECIMENS, fixtures=APP_FIXTURES,
                  manifest_path=APP_FIXTURES / 'manifest.json',
                  entry_builder=build_app_entry, sidecar=APP_SIDECAR)
    if EXAMPLE_SPECIMENS:
        publish_group(EXAMPLE_SPECIMENS, fixtures=EXAMPLE_FIXTURES,
                      manifest_path=EXAMPLE_FIXTURES / 'manifest.json',
                      entry_builder=build_example_entry, sidecar=EXAMPLE_SIDECAR)
    check()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
