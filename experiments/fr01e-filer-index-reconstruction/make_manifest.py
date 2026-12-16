"""Publish FR-01E native Filer saves with manifest provenance and sidecars.

The private campaign tree holds the exact extracted ``DESKMATE/QRECORD.FIL``
from every stopped trial. This helper publishes the representative native
saves of the reconstruction, lifecycle, and boundary work, writes manifest
entries with their measured structure and digests, and verifies those entries
without the private tree in ``--check`` mode.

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
    'fr01e_structure', HERE / 'structure.py')
structure = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(structure)

FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated'
PRIVATE = Path(os.environ.get(
    'FR01E_PRIVATE', 'C:/DeskMateLab/private-evidence/fr01e-filer-index-reconstruction'))
SIDECAR = ('SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall\n'
           'SPDX-License-Identifier: GPL-3.0-or-later OR CC-BY-4.0\n')
PREFLIGHT = ('FR-01E reused the already-qualified FR-01D mouse-ready base; each '
             'visible session ran MDIAG and the session mouse-readiness check '
             '(resident C:\\DOS\\MOUSE.COM driver, INT 33h ticks advancing) and '
             'delivered its candidate through the shared guarded FC.EXE copy '
             'procedure before Filer opened.')

#: Published native saves. ``source`` names the published parent when the trial
#: started from committed bytes; builder-derived candidates record their tool
#: builder and delivered digest instead.
SPECIMENS = [
    {'trial': 'sort-42-asc', 'published': 'qrecord-explicit-sort-42-asc-20261215.fil',
     'source': 'filer/qrecord-native-group-42-20261214.fil',
     'demonstrates': 'explicit Sort of the ascending 42-record input saves DATA and index page bytes identical to the FR-01D incremental sorted-42 profile, with groups 20/22 and route R034',
     'expected': 'One index page, groups 20/22, route R034 then sentinel; DATA and index pages match qrecord-sorted-42-20261214.fil, directory table order differs'},
    {'trial': 'sort-101', 'published': 'qrecord-explicit-sort-101-20261215.fil',
     'demonstrates': 'explicit Sort of ascending 101-record input saves four groups 20/20/20/41 on one index page',
     'expected': 'Index pages [7], groups 20/20/20/41, routes R034, R054, R074, sentinel'},
    {'trial': 'sort-102', 'published': 'qrecord-explicit-sort-102-20261215.fil',
     'demonstrates': 'explicit Sort of ascending 102-record input appends a second index page with group 4 holding 22 tuples; an earlier index page can contain non-full group tails',
     'expected': 'Index pages [7, 8], groups 20/20/20/20/22, routes R034, R054, R074, R094, sentinel'},
    {'trial': 'sort-prefix-all', 'published': 'qrecord-explicit-sort-prefix-42-20261215.fil',
     'demonstrates': 'all 42 keys share the prefix PRE; group 0 PRE00-PRE19 has route PRE19 (the full terminal-field prefix), so no shortened shared-prefix route was observed for these five-byte keys',
     'expected': 'One index page, groups 20/22, route PRE19 then sentinel; all keys PRE00-PRE41'},
    {'trial': 'sort-duplicates-all', 'published': 'qrecord-explicit-sort-duplicates-42-20261215.fil',
     'demonstrates': '42 identical DUPL keys save as groups 21/21 with route DUPL; equal-key record IDs are reversed to 57..16 from the ascending input',
     'expected': 'One index page, groups 21/21, route DUPL then sentinel; IDs 57..16'},
    {'trial': 'sort-mixed', 'published': 'qrecord-explicit-sort-mixed-21-20261215.fil',
     'demonstrates': 'explicit Sort of 21 mixed case/numeric/duplicate keys gives DOS case-insensitive primary order and reversed equal-key IDs, with one group of 21 and sentinel routes',
     'expected': 'One index page, group 21, keys aardvark, Alpha, ALPHA, alpha, beta, BETA, Beta, DUPL x4, R019-R026, ZOO, zz'},
    {'trial': 'sort-85-desc', 'published': 'qrecord-explicit-sort-85-desc-20261215.fil',
     'demonstrates': 'explicit Sort of 85 descending-distinct keys saves four groups 22/21/21/21 on one index page, unlike the ascending 102-record two-page result',
     'expected': 'One index page, groups 22/21/21/21, finite routes on the first three groups and sentinel last'},
    {'trial': 'sort-clear-order-42', 'published': 'qrecord-explicit-sort-clear-42-20261215.fil',
     'strict': False,
     'demonstrates': 'clearing Sort Order on the sorted 42-record save removes the DATA sort ordinal and restores physical order F7Q9, R056..R016 in groups 41/1 with all routes sentinel; the native save leaves a stale directory tail that the strict directory reader refuses',
     'expected': 'Groups 41/1, no sort ordinals, all routes sentinel; strict parse refused at the nonzero directory tail'},
    {'trial': 'life-add-42', 'published': 'qrecord-sorted-add-43-20261215.fil',
     'source': 'filer/qrecord-explicit-sort-42-asc-20261215.fil',
     'demonstrates': 'adding R057 to the explicitly sorted 42-record save inserts a 43rd tuple',
     'expected': '43 records; measured occupancy, routes and order from the native save'},
    {'trial': 'life-add-42-resort', 'published': 'qrecord-sorted-re-sort-after-add-43-20261215.fil',
     'source': 'filer/qrecord-sorted-add-43-20261215.fil',
     'demonstrates': 'explicit Sort again after the add',
     'expected': '43 records; measured occupancy, routes and order from the native save'},
    {'trial': 'life-edit-key-42', 'published': 'qrecord-sorted-edit-key-42-20261215.fil',
     'source': 'filer/qrecord-explicit-sort-42-asc-20261215.fil',
     'demonstrates': 'editing a sort-key value in the explicitly sorted 42-record save',
     'expected': '42 records; measured occupancy, routes and order from the native save'},
    {'trial': 'life-del-first-42', 'published': 'qrecord-sorted-delete-first-41-20261215.fil',
     'source': 'filer/qrecord-explicit-sort-42-asc-20261215.fil',
     'demonstrates': 'deleting the first index record of the explicitly sorted 42-record save',
     'expected': '41 records; measured occupancy, routes and order from the native save'},
    {'trial': 'life-del-middle-42', 'published': 'qrecord-sorted-delete-middle-41-20261215.fil',
     'source': 'filer/qrecord-explicit-sort-42-asc-20261215.fil',
     'demonstrates': 'deleting a middle index record of the explicitly sorted 42-record save',
     'expected': '41 records; measured occupancy, routes and order from the native save'},
    {'trial': 'life-del-page-102', 'published': 'qrecord-sorted-delete-page-80-20261215.fil',
     'source': 'filer/qrecord-explicit-sort-102-20261215.fil',
     'demonstrates': 'deleting the 22 tuples in group 4 eliminates that group and the second index page',
     'expected': '80 records on one index page; measured occupancy and order from the native save'},
    {'trial': 'life-del-page-102-resort', 'published': 'qrecord-sorted-re-sort-after-page-delete-80-20261215.fil',
     'source': 'filer/qrecord-sorted-delete-page-80-20261215.fil',
     'demonstrates': 'explicit Sort again after the group/page elimination',
     'expected': '80 records; measured occupancy, routes and order from the native save'},
]

ORIGIN = ('Native Filer 3.05 save of a synthetic QRECORD-schema database on a '
          'disposable clone of the reused FR-01D mouse-ready base. '
          '{demonstrates}.')
GENERATION = ('experiments/fr01e-filer-index-reconstruction/run_trial.py {trial} '
              'with keyboard-only Records -> Sort or the measured lifecycle '
              'shortcuts. The committed bytes are the extracted '
              'DESKMATE/QRECORD.FIL, unmodified.')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_trial(private, name):
    path = private / 'native' / 'trials' / f'{name}.json'
    if not path.is_file():
        raise SystemExit(f'{name}: private trial summary is missing: {path}')
    return json.loads(path.read_text(encoding='utf-8'))


def build_entry(specimen, *, saved, summary, trial, fixtures):
    candidate_sha = trial['candidate_sha256']
    entry = {
        'path': f"filer/{specimen['published']}",
        'size': len(saved),
        'sha256': digest(saved),
        'application': 'Tandy DeskMate Filer / Form Setup',
        'version': 'DeskMate 3.05.00',
        'experiment': '2026-12-15 FR-01E native index reconstruction and lifecycle measurements',
        'origin': ORIGIN.format(demonstrates=specimen['demonstrates']),
        'expected_content': specimen['expected'],
        'generation_method': GENERATION.format(trial=specimen['trial']),
        'evidence_class': 'Native Filer save of synthetic test records',
        'synthetic_data': True,
        'native_saved': True,
        'preflight': PREFLIGHT,
        'campaign': 'format-fr01e-filer-index-reconstruction',
        'records_total': summary['data_table']['count'],
        'index_tuples': summary['tuple_count'],
        'index_pages': summary['index_pages'],
        'data_pages': summary['data_pages'],
        'group_occupancy': [value['tuples'] for value in summary['group_ranges'].values()],
        'routing_keys': ['sentinel' if value['sentinel'] else value['routing_hex']
                         for value in summary['group_ranges'].values()],
        'data_sort_ordinals': summary['data_table']['sort_ordinals'],
        'strict_reader': 'accepted' if specimen.get('strict', True) else 'refused_native_stale_tail',
    }
    source = specimen.get('source')
    if source:
        source_path = fixtures / source
        source_bytes = source_path.read_bytes()
        if digest(source_bytes) != candidate_sha:
            raise SystemExit(f"{specimen['trial']}: source digest disagrees with candidate")
        entry['source_path'] = source
        entry['source_sha256'] = candidate_sha
    else:
        entry['delivered_candidate'] = trial['candidate']
        entry['candidate_sha256'] = candidate_sha
    return entry


def entry_problems(entry, specimen, *, saved, fixtures):
    problems = []
    if entry.get('size') != len(saved) or entry.get('sha256') != digest(saved):
        problems.append(f"{specimen['published']}: size or digest disagrees with the file")
    summary = structure.summary(saved)
    for field, expected in (
            ('records_total', summary['data_table']['count']),
            ('index_tuples', summary['tuple_count']),
            ('index_pages', summary['index_pages']),
            ('data_pages', summary['data_pages']),
            ('group_occupancy', [value['tuples'] for value in summary['group_ranges'].values()]),
            ('data_sort_ordinals', summary['data_table']['sort_ordinals'])):
        if entry.get(field) != expected:
            problems.append(f"{specimen['published']}: {field} disagrees with the bytes")
    source = specimen.get('source')
    if source:
        if entry.get('source_path') != source:
            problems.append(f"{specimen['published']}: source_path disagrees")
        if entry.get('source_sha256') != digest((fixtures / source).read_bytes()):
            problems.append(f"{specimen['published']}: source_sha256 disagrees")
    if problems:
        return problems
    return []


def check(*, fixtures=FIXTURES, verbose=True):
    manifest = json.loads((fixtures / 'manifest.json').read_text(encoding='utf-8'))
    by_path = {entry['path']: entry for entry in manifest['fixtures']}
    problems = []
    for specimen in SPECIMENS:
        if specimen.get('skip'):
            continue
        relative = f"filer/{specimen['published']}"
        entry = by_path.get(relative)
        if entry is None:
            problems.append(f'{relative}: missing manifest entry')
            continue
        saved = (fixtures / relative).read_bytes()
        problems.extend(entry_problems(entry, specimen, saved=saved, fixtures=fixtures))
    if problems:
        raise SystemExit('manifest check failed:\n  ' + '\n  '.join(problems))
    count = sum(1 for specimen in SPECIMENS if not specimen.get('skip'))
    if verbose:
        print(f'manifest check passed: {count} FR-01E specimens')
    return count


def publish(*, fixtures=FIXTURES, private=PRIVATE, verbose=True):
    manifest_path = fixtures / 'manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    index = {entry['path']: position for position, entry in enumerate(manifest['fixtures'])}
    for specimen in SPECIMENS:
        if specimen.get('skip'):
            continue
        trial = load_trial(private, specimen['trial'])
        saved_path = private / 'native' / 'saved' / specimen['trial'] / 'QRECORD.FIL'
        if not saved_path.is_file():
            raise SystemExit(f"{specimen['trial']}: private trial output is missing")
        saved = saved_path.read_bytes()
        summary = structure.summary(saved)
        entry = build_entry(specimen, saved=saved, summary=summary, trial=trial,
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
        target.with_name(target.name + '.license').write_text(SIDECAR, encoding='utf-8')
        if verbose:
            print(relative, entry['sha256'], f"records={entry['records_total']}",
                  f"index_pages={entry['index_pages']}")
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
                             encoding='utf-8')
    return sum(1 for specimen in SPECIMENS if not specimen.get('skip'))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    if args.check:
        check()
        return 0
    publish()
    check()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
