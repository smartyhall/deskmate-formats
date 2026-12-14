"""Publish the FR-01C native index-boundary specimens with manifest entries.

Copies the application-saved QRECORD databases out of the campaign's private
extraction tree into the committed synthetic-fixture directory, writes REUSE
sidecars and writes manifest records with exact digests, structure and
provenance. Every specimen here comes from a session that ran the measured
mouse-readiness preflight and re-proved the resident diagnostic before Filer
started.

Counts and structure are derived from the saved bytes with the campaign's own
tolerant reader, because the shared strict parser stops at record identifiers
of 128 and above and at a second index page. Each entry also records the
``Records -> Count`` total the native dialog showed, and generation refuses when
that observation and the structural count disagree. ``--check`` repeats the
reconciliation over the committed files without the private lab.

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

# Loading this module must not change where ``deskmate_formats`` comes from: a
# portable test imports it by path, and in CI the installed wheel is the intended
# origin. A direct script run still resolves the checkout source.
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT / 'src'))

# The sibling reader is loaded by file path for the same reason: no import-time
# path entry, and the campaign's own reader is what runs.
_spec = importlib.util.spec_from_file_location('fr01c_structure', HERE / 'structure.py')
structure = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(structure)

FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated'
FILER = FIXTURES / 'filer'
PRIVATE = ROOT / 'local-results' / 'fr01c' / 'native'
SIDECAR = ('SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall\n'
           'SPDX-License-Identifier: GPL-3.0-or-later OR CC-BY-4.0\n')

PREFLIGHT = ('version-1 measured receipt read by this campaign: resident '
             r'C:\DOS\MOUSE.COM driver, INT 33h present, advancing MDIAG.COM '
             'record and a completed per-axis pointer calibration')

#: trial, published name, the retained native Records -> Count total, and what
#: the specimen demonstrates. The total is read off the trial's own count
#: capture; the structural total must agree with it.
SPECIMENS = [
    {'trial': 'n-t021', 'published': 'qrecord-native-group-21-20261214.fil',
     'observed_total': 21,
     'demonstrates': '21 tuples occupy one group, so the 20-tuple group chunking '
                     'seen in the sorted CARMAINT index is not this profile\'s rule',
     'expected': 'One index page, group 0 holds all 21 tuples, every routing key '
                 'is the sentinel'},
    {'trial': 'n-t042', 'published': 'qrecord-native-group-42-20261214.fil',
     'observed_total': 42,
     'demonstrates': 'the 42nd tuple opens group 1 after group 0 fills its 41 slots',
     'expected': 'One index page, groups 41 and 1, every routing key sentinel'},
    {'trial': 'n-t042-desc', 'published': 'qrecord-native-group-42-desc-20261214.fil',
     'observed_total': 42,
     'demonstrates': 'inserting the same keys in descending order leaves the group '
                     'boundary and the tuple order unchanged: Filer appends tuples in '
                     'insertion order and does not collate them on close',
     'expected': 'One index page, groups 41 and 1, index order F7Q9 then R056 down '
                 'to R016, physical order the same insertion order'},
    {'trial': 'n-t164', 'published': 'qrecord-native-page-164-20261214.fil',
     'observed_total': 164,
     'demonstrates': '164 tuples fill four groups on one index page, and the row '
                     'stream continues on a second DATA page',
     'expected': 'Index pages [7], groups 41/41/41/41; DATA pages [6, 8]; 9216 bytes'},
    {'trial': 'n-t165', 'published': 'qrecord-native-page-165-20261214.fil',
     'observed_total': 165,
     'demonstrates': 'the 165th tuple allocates a second index page, not the 81st',
     'expected': 'Index pages [7, 9], groups 41/41/41/41 then 1; DATA pages [6, 8]; '
                 '10240 bytes'},
    {'trial': 'n-t165-w6', 'published': 'qrecord-native-page-165-w6-20261214.fil',
     'observed_total': 165,
     'demonstrates': 'six-character keys reach the same boundaries, so key length '
                     'does not move the group or page threshold',
     'expected': 'Index pages [7, 9], groups 41/41/41/41 then 1; DATA pages [6, 8]'},
]

ORIGIN = ('Native Filer 3.05 save of a QRECORD-schema database grown one record at '
          'a time through the form, on a disposable campaign-owned clone of the '
          'sealed one-record parent. {demonstrates}. Records -> Count showed '
          '{total} selected out of {total} in the file.')

GENERATION = ('experiments/fr01c-filer-index-boundaries/run_trial.py {trial} with the '
              'mouse-readiness receipt consumed; values R016.. inserted in '
              '{order} order at key width {width}. The committed bytes are the '
              'extracted DESKMATE/QRECORD.FIL, unmodified.')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_specimen(specimen, *, saved):
    """Reconcile the saved bytes with the retained native count observation."""
    summary = structure.summary(saved)
    total = summary['data_table']['count']
    if summary['tuple_count'] != total or summary['physical_row_count'] != total:
        raise ValueError(f"{specimen['trial']}: tuple, row and count totals disagree")
    if total != specimen['observed_total']:
        raise ValueError(f"{specimen['trial']}: the database holds {total} records but "
                         f"the native count reported {specimen['observed_total']}")
    return summary


def build_entry(specimen, *, saved, summary, parent_bytes):
    width = 6 if specimen['trial'].endswith('-w6') else 4
    order = 'descending' if 'desc' in specimen['trial'] else 'insertion'
    return {
        'path': f"filer/{specimen['published']}",
        'size': len(saved),
        'sha256': digest(saved),
        'application': 'Tandy DeskMate Filer / Form Setup',
        'version': 'DeskMate 3.05.00',
        'experiment': '2026-12-14 FR-01C native index group and page boundary measurement',
        'origin': ORIGIN.format(demonstrates=specimen['demonstrates'],
                                total=specimen['observed_total']),
        'expected_content': specimen['expected'],
        'generation_method': GENERATION.format(trial=specimen['trial'], order=order,
                                               width=width),
        'evidence_class': 'Native Filer save of synthetic test records',
        'synthetic_data': True,
        'native_saved': True,
        'preflight': PREFLIGHT,
        'campaign': 'format-fr01c-filer-index-boundaries',
        'source_path': 'filer/qrecord-one.fil',
        'source_sha256': digest(parent_bytes),
        'records_total': summary['data_table']['count'],
        'records_selected': summary['data_table']['count'],
        'native_count_observation': (f"Records -> Count showed "
                                     f"{specimen['observed_total']} selected out of "
                                     f"{specimen['observed_total']}"),
        'index_tuples': summary['tuple_count'],
        'index_pages': summary['index_pages'],
        'data_pages': summary['data_pages'],
        'group_occupancy': [value['tuples'] for value in summary['group_ranges'].values()],
        'routing_keys': ['sentinel' if value['sentinel'] else value['routing_hex']
                         for value in summary['group_ranges'].values()],
    }


def entry_problems(entry, specimen, *, saved, parent_bytes):
    problems = []
    if entry.get('size') != len(saved) or entry.get('sha256') != digest(saved):
        return [f"{specimen['published']}: size or digest does not match the file"]
    try:
        summary = verify_specimen(specimen, saved=saved)
    except ValueError as exc:
        return [str(exc)]
    if entry.get('records_total') != summary['data_table']['count']:
        problems.append(f"{specimen['published']}: records_total disagrees with the bytes")
    if entry.get('index_pages') != summary['index_pages']:
        problems.append(f"{specimen['published']}: index_pages disagrees with the bytes")
    if entry.get('data_pages') != summary['data_pages']:
        problems.append(f"{specimen['published']}: data_pages disagrees with the bytes")
    if entry.get('group_occupancy') != [value['tuples']
                                       for value in summary['group_ranges'].values()]:
        problems.append(f"{specimen['published']}: group_occupancy disagrees with the bytes")
    if entry.get('source_sha256') != digest(parent_bytes):
        problems.append(f"{specimen['published']}: source digest is not the parent fixture")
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
        print(f'manifest check passed: {len(SPECIMENS)} native specimens')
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
            raise SystemExit(f"{entry['path']}: a committed fixture has different bytes; "
                             'refusing to overwrite it')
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
    parser.add_argument('--check', action='store_true',
                        help='verify the committed fixtures without the private lab')
    args = parser.parse_args(argv)
    if args.check:
        check()
        return 0
    publish()
    check()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
