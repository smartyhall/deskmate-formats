"""Publish the FR-01D sorted-profile specimens with manifest entries.

Copies the application-saved QRECORD databases out of the campaign's private
extraction tree into the committed synthetic-fixture directory, writes REUSE
sidecars and writes manifest records with exact digests, structure and
provenance. Every specimen comes from a session that ran the measured
mouse-readiness preflight and re-proved the resident diagnostic before Filer
started.

Only trials whose native ``Records -> Count`` message was read and agreed with
the saved bytes are published. The 102-record trial is excluded: its Count
message box rendered empty, so its native count is unverified even though its
saved structure is complete.

    python make_manifest.py            # publish, needs the private campaign tree
    python make_manifest.py --check    # verify committed fixtures and entries
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT / 'src'))

_spec = importlib.util.spec_from_file_location('fr01d_structure', HERE / 'structure.py')
structure = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(structure)
import profiles  # noqa: E402

FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated'
PRIVATE = ROOT / 'local-results' / 'fr01d' / 'native'
SIDECAR = ('SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall\n'
           'SPDX-License-Identifier: GPL-3.0-or-later OR CC-BY-4.0\n')
PREFLIGHT = ('version-1 measured receipt read by this campaign: resident '
             r'C:\DOS\MOUSE.COM driver, INT 33h present, advancing MDIAG.COM '
             'record and a completed per-axis pointer calibration')

SPECIMENS = [
    {'trial': 's-t042', 'published': 'qrecord-sorted-42-20261214.fil',
     'observed_total': 42,
     'demonstrates': 'the 42-record save holds 20 tuples in group 0 and 22 in group 1, '
                     'consistent with a full-group split, and the first finite route '
                     'R034 is the terminal tuple prefix',
     'expected': 'One index page, groups 20 and 22, route R034 then the sentinel'},
    {'trial': 's-t082', 'published': 'qrecord-sorted-82-20261214.fil',
     'observed_total': 82,
     'demonstrates': 'the saved layout at 82 tuples is four finite groups of 20, 20, 20 '
                     'and 22 on one index page',
     'expected': 'One index page, groups 20/20/20/22, routes R034, R054, R074 then '
                 'the sentinel'},
    {'trial': 's-t042-dup', 'published': 'qrecord-sorted-42-dup-20261214.fil',
     'observed_total': 42,
     'demonstrates': 'F7Q9 plus 41 copies of DUPL save as groups 21 and 21 with route '
                     'DUPL; this single case is not a general median rule',
     'expected': 'One index page, groups 21 and 21, route DUPL then the sentinel'},
    {'trial': 's-t042-prefix', 'published': 'qrecord-sorted-42-prefix-20261214.fil',
     'observed_total': 42,
     'demonstrates': 'F7Q9 plus PRE00-PRE40 save as groups 20 and 22; group 0 is F7Q9 '
                     'plus PRE00-PRE18 with route PRE18, so it is not an all-shared-prefix '
                     'group and route shortening for one is unmeasured',
     'expected': 'One index page, groups 20 and 22, route PRE18 then the sentinel'},
]

ORIGIN = ('Native Filer 3.05 save of a QRECORD-schema database whose DATA descriptor '
          'declares sort ordinal 1, grown one record at a time through the form on a '
          'disposable campaign-owned clone of the FR-01C mouse-ready base. '
          '{demonstrates}. Records -> Count showed {total} selected out of {total} in '
          'the file.')

GENERATION = ('experiments/fr01d-filer-index-allocation/run_trial.py {trial} with the '
              'mouse-readiness receipt consumed; the delivered one-record profile was '
              'profiles.build_one() and the values were typed in insertion order. The '
              'committed bytes are the extracted DESKMATE/QRECORD.FIL, unmodified.')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_specimen(specimen, *, saved):
    summary = structure.summary(saved)
    total = summary['data_table']['count']
    if summary['tuple_count'] != total or summary['physical_row_count'] != total:
        raise ValueError(f"{specimen['trial']}: tuple, row and count totals disagree")
    if total != specimen['observed_total']:
        raise ValueError(f"{specimen['trial']}: the database holds {total} records but "
                         f"the native count reported {specimen['observed_total']}")
    if summary['data_table']['sort_ordinals'] != [1]:
        raise ValueError(f"{specimen['trial']}: DATA sort ordinals are not the measured [1]")
    return summary


def build_entry(specimen, *, saved, summary, parent_bytes):
    return {
        'path': f"filer/{specimen['published']}",
        'size': len(saved),
        'sha256': digest(saved),
        'application': 'Tandy DeskMate Filer / Form Setup',
        'version': 'DeskMate 3.05.00',
        'experiment': '2026-12-14 FR-01D sorted routed-index allocation measurement',
        'origin': ORIGIN.format(demonstrates=specimen['demonstrates'],
                                total=specimen['observed_total']),
        'expected_content': specimen['expected'],
        'generation_method': GENERATION.format(trial=specimen['trial']),
        'evidence_class': 'Native Filer save of synthetic test records',
        'synthetic_data': True,
        'native_saved': True,
        'preflight': PREFLIGHT,
        'campaign': 'format-fr01d-filer-index-allocation',
        'source_path': 'filer/qrecord-one.fil',
        'source_sha256': digest(parent_bytes),
        'delivered_profile': {
            'derivation': ('qrecord-one.fil with the token 1 added to the DATA '
                           'descriptor and two zero bytes removed from the directory '
                           'page end'),
            'sha256': digest(profiles.build_one()),
        },
        'records_total': summary['data_table']['count'],
        'records_selected': summary['data_table']['count'],
        'native_count_observation': (f"Records -> Count showed "
                                     f"{specimen['observed_total']} selected out of "
                                     f"{specimen['observed_total']}"),
        'data_sort_ordinals': summary['data_table']['sort_ordinals'],
        'index_tuples': summary['tuple_count'],
        'index_pages': summary['index_pages'],
        'data_pages': summary['data_pages'],
        'group_occupancy': [value['tuples'] for value in summary['group_ranges'].values()],
        'routing_keys': ['sentinel' if value['sentinel'] else value['routing_hex']
                         for value in summary['group_ranges'].values()],
    }


def entry_problems(entry, specimen, *, saved, parent_bytes):
    if entry.get('size') != len(saved) or entry.get('sha256') != digest(saved):
        return [f"{specimen['published']}: size or digest does not match the file"]
    try:
        summary = verify_specimen(specimen, saved=saved)
    except ValueError as exc:
        return [str(exc)]
    problems = []
    for field, expected in (
            ('records_total', summary['data_table']['count']),
            ('index_pages', summary['index_pages']),
            ('data_pages', summary['data_pages']),
            ('data_sort_ordinals', summary['data_table']['sort_ordinals']),
            ('group_occupancy', [value['tuples']
                                 for value in summary['group_ranges'].values()]),
            ('source_sha256', digest(parent_bytes))):
        if entry.get(field) != expected:
            problems.append(f"{specimen['published']}: {field} disagrees with the bytes")
    if entry.get('origin') != ORIGIN.format(demonstrates=specimen['demonstrates'],
                                            total=specimen['observed_total']):
        problems.append(f"{specimen['published']}: origin does not match the observation")
    return problems


def check(*, fixtures=FIXTURES, verbose=True):
    manifest = json.loads((fixtures / 'manifest.json').read_text(encoding='utf-8'))
    by_path = {entry['path']: entry for entry in manifest['fixtures']}
    parent = (fixtures / 'filer/qrecord-one.fil').read_bytes()
    problems = []
    for specimen in SPECIMENS:
        relative = f"filer/{specimen['published']}"
        entry = by_path.get(relative)
        if entry is None:
            problems.append(f'{relative}: missing manifest entry')
            continue
        problems.extend(entry_problems(entry, specimen,
                                       saved=(fixtures / relative).read_bytes(),
                                       parent_bytes=parent))
    if problems:
        raise SystemExit('manifest check failed:\n  ' + '\n  '.join(problems))
    if verbose:
        print(f'manifest check passed: {len(SPECIMENS)} sorted-profile specimens')
    return len(SPECIMENS)


def publish(*, fixtures=FIXTURES, private=PRIVATE, verbose=True):
    manifest_path = fixtures / 'manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    index = {entry['path']: position for position, entry in enumerate(manifest['fixtures'])}
    parent = (fixtures / 'filer/qrecord-one.fil').read_bytes()
    for specimen in SPECIMENS:
        saved_path = private / 'saved' / specimen['trial'] / 'QRECORD.FIL'
        if not saved_path.is_file():
            raise SystemExit(f"{specimen['trial']}: private trial output is missing")
        saved = saved_path.read_bytes()
        summary = verify_specimen(specimen, saved=saved)
        entry = build_entry(specimen, saved=saved, summary=summary, parent_bytes=parent)
        target = fixtures / entry['path']
        if target.exists() and target.read_bytes() != saved:
            raise SystemExit(f"{entry['path']}: a committed fixture has different bytes")
        relative = entry['path']
        if relative in index:
            existing = manifest['fixtures'][index[relative]]
            if existing.get('sha256') != entry['sha256']:
                raise SystemExit(f'{relative}: refusing to change a published digest')
            manifest['fixtures'][index[relative]] = entry
        else:
            index[relative] = len(manifest['fixtures'])
            manifest['fixtures'].append(entry)
        target.write_bytes(saved)
        target.with_name(target.name + '.license').write_text(SIDECAR, encoding='utf-8')
        if verbose:
            print(relative, entry['sha256'], f"records={entry['records_total']}",
                  f"index_pages={entry['index_pages']}")
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
                             encoding='utf-8')
    return len(SPECIMENS)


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
