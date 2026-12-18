"""Publish FR-01F native Filer saves with manifest provenance and sidecars.

The private campaign tree holds the exact extracted ``DESKMATE/QRECORD.FIL``
from every stopped trial. This helper publishes the representative native
saves of the membership, long-prefix routing, identifier-bound and CARMAINT
comparison work, writes manifest entries with their measured structure and
digests, and verifies those entries without the private tree in ``--check``
mode.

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

_spec = importlib.util.spec_from_file_location(
    'fr01f_structure', HERE / 'structure.py')
structure = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(structure)

APP_FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated'
EXAMPLE_FIXTURES = ROOT / 'tests' / 'fixtures' / 'example-derived'
PRIVATE = Path(os.environ.get(
    'FR01F_PRIVATE', 'C:/DeskMateLab/private-evidence/fr01f-filer-selected-records'))
APP_SIDECAR = ('SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall\n'
               'SPDX-License-Identifier: GPL-3.0-or-later OR CC-BY-4.0\n')
EXAMPLE_SIDECAR = (
    'SPDX-FileCopyrightText: Tandy Corporation (CARMAINT example document distributed with DeskMate 3.05)\n'
    'SPDX-License-Identifier: LicenseRef-Third-Party-Tandy-Example-Document\n'
    'SPDX-FileComment: Native save of the CARMAINT example document; original GRAPHICS and LAYOUTS retained. '
    'Provenance, modification and research purpose: tests/fixtures/example-derived/manifest.json.\n')
PREFLIGHT = (
    'FR-01F built a fresh mouse-ready campaign base from the sealed DeskMate 3.05 '
    'host baseline; each visible session ran MDIAG and the session mouse-readiness '
    'check (resident C:\\\\DOS\\\\MOUSE.COM driver, INT 33h ticks advancing) and '
    'delivered its candidate through the shared guarded FC.EXE copy procedure before '
    'Filer opened.')
VENDOR_NOTICE = (
    'CARMAINT is the Automotive Maintenance and Repair Records example document '
    'distributed with DeskMate. Its GRAPHICS section retains the original card '
    'artwork and its LAYOUTS section retains the original form layout; Tandy '
    'Corporation retains all rights and this project does not relicense them.')

#: Application-generated native saves.
APP_SPECIMENS = [
    {
        'trial': 'membership-sort',
        'published': 'qrecord-sorted-membership-16-20261217.fil',
        'demonstrates': 'explicit Sort of the 16 unique synthetic membership keys T07,T02,T11,T05,T14,T01,T09,T12,T04,T15,T06,T03,T13,T08,T16,T10 saves ascending key order T01-T16 while retaining the inserted physical record IDs, so display/index order differs from record identity',
        'expected': '16 records, DATA sort ordinal [1], one group of 16 with all-sentinel routes, index keys T01-T16 and index record IDs 21,17,27,24,19,26,16,29,22,31,18,23,28,20,25,30',
    },
    {
        'trial': 'sort-prefix-long',
        'published': 'qrecord-sorted-prefix-long-42-20261217.fil',
        'demonstrates': 'explicit Sort of 42 keys sharing the 12-byte prefix ABCDEFGHIJKL extends beyond the ten-byte routing construction, exposing the native finite route for keys longer than the routing slot',
        'expected': '42 records with keys ABCDEFGHIJKL00-ABCDEFGHIJKL41; measured occupancy and route bytes from the native save',
    },
    {
        'trial': 'sort-prefix-long-split',
        'published': 'qrecord-sorted-prefix-split-42-20261217.fil',
        'demonstrates': 'explicit Sort of 42 keys sharing a nine-byte SHAREDPRE prefix with distinguishing tenth bytes A-E probes the boundary where the route reaches the tenth key byte',
        'expected': '42 records with keys SHAREDPREA00-SHAREDPREE41 in groups of 20/22; group 0 route is SHAREDPRE followed by 01, matching the shared reader ten-byte route prefix construction',
    },
    {
        'trial': 'ids-230-add10',
        'published': 'qrecord-native-id255-240-20261217.fil',
        'demonstrates': 'native Filer opened a 230-record tool-built QRECORD candidate with IDs 16-245, then Ctrl+E added ten records N01-N10 through ID 255 and saved 240 live records using every one-byte identifier from 16 through 255',
        'expected': '240 records with IDs 16-255 contiguous (N01-N10 = IDs 246-255), next-ID token 00272, DATA pages [6, 8], index pages [7, 9], groups 41/41/41/41/41/35/0/0',
    },
]

EXAMPLE_SPECIMENS = [
    {
        'trial': 'build-carmaint-fr01f',
        'published': 'carmaint-fr01f-comparison-13-20261217.fil',
        'demonstrates': 'three shipped CARMAINT rows plus ten synthetic comparison rows with unique Car IDs R01-R10, case-varied Serviced by values, distinguishing Date and numeric strings, and Comments ONE-TEN',
        'expected': '13 records in physical order ZULU7Q9, ALFA2, MIKE7Q9, R01-R10 with IDs 16-28; Car-order index; DATA sort ordinals [3, 1]',
    },
]

APP_ORIGIN = (
    'Native Filer 3.05 save of synthetic QRECORD-schema test records on a '
    'disposable clone of the FR-01F mouse-ready base. {demonstrates}.')
APP_GENERATION = (
    'experiments/fr01f-filer-selected-comparisons/run_trial.py {trial} with '
    'keyboard-only Records -> Sort or Ctrl+E Add. The committed bytes are the '
    'extracted DESKMATE/QRECORD.FIL, unmodified.')
EXAMPLE_ORIGIN = (
    'Native Filer 3.05 save of the shipped CARMAINT document with synthetic '
    'comparison rows added through Ctrl+E. {demonstrates}. The extracted digest '
    'equals the guest digest.')
EXAMPLE_GENERATION = (
    'experiments/fr01f-filer-selected-comparisons/run_trial.py {trial}. The '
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
        'experiment': '2026-12-17 FR-01F selected-record membership, typed comparisons and index boundaries',
        'origin': APP_ORIGIN.format(demonstrates=specimen['demonstrates']),
        'expected_content': specimen['expected'],
        'generation_method': APP_GENERATION.format(trial=specimen['trial']),
        'evidence_class': 'Native Filer save of synthetic test records',
        'synthetic_data': True,
        'native_saved': True,
        'preflight': PREFLIGHT,
        'campaign': 'format-fr01f-filer-selected-records',
        'records_total': summary['data_table']['count'],
        'index_tuples': summary['tuple_count'],
        'index_pages': summary['index_pages'],
        'data_pages': summary['data_pages'],
        'group_occupancy': [value['tuples'] for value in summary['group_ranges'].values()],
        'routing_keys': ['sentinel' if value['sentinel'] else value['routing_hex']
                         for value in summary['group_ranges'].values()],
        'data_sort_ordinals': summary['data_table']['sort_ordinals'],
        'strict_reader': 'accepted',
        'delivered_candidate': trial['candidate'],
        'candidate_sha256': trial['candidate_sha256'],
    }


def build_example_entry(specimen, *, saved, summary, trial, fixtures):
    source = 'filer/carmaint-three-row-20261129.fil'
    source_bytes = (fixtures / source).read_bytes()
    if digest(source_bytes) != trial['candidate_sha256']:
        raise SystemExit(f"{specimen['trial']}: parent digest disagrees with candidate")
    return {
        'application': 'Tandy DeskMate Filer',
        'version': 'DeskMate 3.05.00 (Tandy 1000 RSX release)',
        'experiment': '2026-12-17 FR-01F selected-record membership and typed comparisons',
        'evidence_class': 'native example-document specimen; synthetic comparison rows added',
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
        'modifications': 'Ten synthetic rows added through the native form (Car R01-R10, Comments ONE-TEN).',
        'parent': source,
        'source_sha256': trial['candidate_sha256'],
        'campaign': 'format-fr01f-filer-selected-records',
        'records_total': summary['data_table']['count'],
        'index_pages': summary['index_pages'],
        'data_pages': summary['data_pages'],
        'data_sort_ordinals': summary['data_table']['sort_ordinals'],
        'strict_reader': 'accepted',
    }


def summary_matches(entry, summary):
    problems = []
    for field, expected in (
            ('records_total', summary['data_table']['count']),
            ('index_pages', summary['index_pages']),
            ('data_pages', summary['data_pages']),
            ('data_sort_ordinals', summary['data_table']['sort_ordinals'])):
        if entry.get(field) != expected:
            problems.append(f"{entry['path']}: {field} disagrees with the bytes")
    if 'index_tuples' in entry and entry['index_tuples'] != summary['tuple_count']:
        problems.append(f"{entry['path']}: index_tuples disagrees with the bytes")
    if 'group_occupancy' in entry and entry['group_occupancy'] != [
            value['tuples'] for value in summary['group_ranges'].values()]:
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
        summary = structure.summary(saved)
        problems.extend(summary_matches(entry, summary))
    if problems:
        raise SystemExit('manifest check failed:\n  ' + '\n  '.join(problems))
    if verbose:
        print(f'manifest check passed: {len(specimens)} FR-01F specimens in {manifest_path.name}')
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
    publish_group(EXAMPLE_SPECIMENS, fixtures=EXAMPLE_FIXTURES,
                  manifest_path=EXAMPLE_FIXTURES / 'manifest.json',
                  entry_builder=build_example_entry, sidecar=EXAMPLE_SIDECAR)
    check()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
