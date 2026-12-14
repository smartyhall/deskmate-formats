"""Publish the FR-01B native-observation specimens and their manifest entries.

Copies the four application-saved QRECORD databases out of the campaign's
private extraction tree into the committed synthetic-fixture directory, writes
REUSE sidecars and writes manifest records with exact digests and provenance.
The five original sessions did not complete the mandatory mouse-readiness
preflight, so every entry says so and does not claim preflight qualification.

The record count is **derived from the saved database**, never from the number
of values the writer appended: the appended values describe one insertion, the
saved database describes the whole table. Each trial also carries the count the
native Records -> Count dialog actually reported, and generation refuses when
the structural count and that observation disagree. ``--check`` re-runs the
same reconciliation over the committed fixtures without the private lab, so a
manifest that contradicts its own files fails visibly.

    python make_manifest.py            # publish, needs the private campaign tree
    python make_manifest.py --check    # verify committed fixtures and entries
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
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

#: trial, DOS candidate name, published name, parent fixture, appended values,
#: asserted position, expected native order, and the Records -> Count
#: observation retained from the native session.
SPECIMENS = [
    {'trial': 'a1-second-after', 'dos_name': 'QSECOND.FIL',
     'published': 'qrecord-native-append-second-20261207.fil',
     'parent': 'filer/qrecord-one.fil', 'appended': ['M9K2'], 'position': 1,
     'expected': 'F7Q9 (ID 16) at 0x1800 then M9K2 (ID 17) at 0x1808; index order 16, 17',
     'observed': {'selected': 2, 'total': 2},
     'observation': 'Records -> Count showed 2 selected of 2'},
    {'trial': 'a2-third-after', 'dos_name': 'QTHIRD.FIL',
     'published': 'qrecord-native-append-third-20261207.fil',
     'parent': 'filer/qrecord-empty.fil', 'appended': ['F7Q9', 'M9K2', 'Z9Q5'],
     'position': None,
     'expected': 'F7Q9, M9K2 and Z9Q5 as IDs 16, 17, 18 at 0x1800, 0x1808 and 0x1810; index 16, 17, 18',
     'observed': {'selected': 3, 'total': 3},
     'observation': 'Records -> Count showed 3 selected of 3'},
    {'trial': 'a3-first-before', 'dos_name': 'QFIRST.FIL',
     'published': 'qrecord-native-prepend-first-20261207.fil',
     'parent': 'filer/qrecord-one.fil', 'appended': ['A1B2'], 'position': 0,
     'expected': 'F7Q9 (ID 16) at 0x1800 then A1B2 (ID 17) at 0x1808; index order 17, 16',
     'observed': {'selected': 2, 'total': 2},
     'observation': 'Records -> Count showed 2 selected of 2'},
    {'trial': 'a4-duplicate-key', 'dos_name': 'QDUP.FIL',
     'published': 'qrecord-native-duplicate-key-20261207.fil',
     'parent': 'filer/qrecord-one.fil', 'appended': ['F7Q9'], 'position': 1,
     'expected': 'two equal F7Q9 keys as IDs 16 and 17 at 0x1800 and 0x1808; index order 16, 17',
     'observed': {'selected': 2, 'total': 2},
     'observation': 'Records -> Count showed 2 selected of 2'},
]

#: The 2026-12-13 preflight-qualified requalification reproduced every saved file
#: byte for byte from a mouse-ready base. It is recorded beside the original
#: observation so a published specimen carries both facts.
REQUALIFICATION = {
    'campaign': 'format-fr01b-filer-writer-expansion',
    'date': '2026-12-13',
    'procedure': 'docs/research/fr01b-requalification-20261213.md',
    'native_count': None,
    'same_bytes': True,
    'preflight': ('version-3 measured receipt: resident C:\\DOS\\MOUSE.COM driver, '
                  'INT 33h present, advancing MDIAG.COM record and a completed '
                  'per-axis pointer calibration'),
    'controller': 'reviewed a47bb6c installation, verified and installed, 14-module execution closure',
}
#: The requalification trial that reproduced each original trial's saved bytes.
REQUALIFIED_BY = {
    'a1-second-after': ('rq-a1-second-after', {'selected': 2, 'total': 2}),
    'a2-third-after': ('rq-a2-third-after', {'selected': 3, 'total': 3}),
    'a3-first-before': ('rq-a3-first-before', {'selected': 2, 'total': 2}),
    'a4-duplicate-key': ('rq-a4-duplicate-key', {'selected': 2, 'total': 2}),
}

ORIGIN = ('Tool-generated QRECORD-schema database written by '
          'deskmate_formats.filer_writer.append_record, delivered on a virtual '
          'floppy and opened in native Filer 3.05. {observation}; Escape saved '
          'it, and the extracted file is byte-identical to the candidate. The '
          'session did not complete the mandatory mouse-readiness preflight, so '
          'this is an observed native save, not preflight-qualified native '
          'acceptance.')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def derive_counts(data):
    """Structural counts of a saved QRECORD database, independent of the writer."""
    from deskmate_formats import filer

    table = filer.parse_bytes(data).table('DATA')
    return {
        'records_total': table.record_count,
        'index_tuples': len(table.entries),
        'physical_rows': len(table.rows),
        'record_ids': [entry.record_id for entry in table.entries],
        'next_id_candidate': table.next_id_candidate,
    }


def verify_counts(specimen, *, saved, baseline_total):
    """Reconcile the saved database with the native observation.

    Raises ``ValueError`` when the structural count, the appended value count
    and the retained ``Records -> Count`` observation do not agree. Returning a
    count here means all three sources were checked, so a manifest assertion is
    never generated from one of them alone.
    """
    counts = derive_counts(saved)
    observed = specimen['observed']
    appended = len(specimen['appended'])
    problems = []
    if observed['selected'] != observed['total']:
        problems.append(f"the retained observation selects {observed['selected']} "
                        f"of {observed['total']}")
    if counts['records_total'] != observed['total']:
        problems.append(f"the saved database holds {counts['records_total']} records "
                        f"but the native count reported {observed['total']}")
    if counts['records_total'] != baseline_total + appended:
        problems.append(f"the saved database holds {counts['records_total']} records "
                        f"but {baseline_total} parent records plus {appended} "
                        f"appended values predicts {baseline_total + appended}")
    if counts['index_tuples'] != counts['records_total']:
        problems.append(f"{counts['index_tuples']} index tuples for "
                        f"{counts['records_total']} records")
    if counts['physical_rows'] != counts['records_total']:
        problems.append(f"{counts['physical_rows']} physical rows for "
                        f"{counts['records_total']} records")
    if len(set(counts['record_ids'])) != len(counts['record_ids']):
        problems.append('duplicate record identifiers in the saved index')
    if problems:
        raise ValueError(f"{specimen['trial']}: " + '; '.join(problems))
    return counts


def appended_description(specimen):
    fields = specimen['appended']
    if specimen['position'] is not None:
        return (f"filer_writer.append_record over {specimen['parent']} with "
                f"{fields!r}, index_position={specimen['position']}")
    return (f"filer_writer.append_record over {specimen['parent']} with {fields!r}, "
            "appended one record at a time at the end of the index")


def build_entry(specimen, *, saved, counts, parent_bytes):
    """Assemble one manifest entry from a verified database and its parents."""
    observed = specimen['observed']
    return {
        'path': f"filer/{specimen['published']}",
        'size': len(saved),
        'sha256': digest(saved),
        'application': 'Tandy DeskMate Filer / Form Setup',
        'version': 'DeskMate 3.05.00',
        'experiment': ('2026-12-07 FR-01B native observation of a nonempty-table '
                       'append (preflight not completed)'),
        'origin': ORIGIN.format(observation=specimen['observation']),
        'expected_content': (specimen['expected']
                             + '; DATA count and next-ID advance, and no other '
                               'byte of the file changes.'),
        'generation_method': appended_description(specimen),
        'evidence_class': 'Native Filer save of tool-generated data',
        'synthetic_data': True,
        'native_saved': True,
        'source_path': specimen['parent'],
        'source_sha256': digest(parent_bytes),
        'appended_values': len(specimen['appended']),
        'records_selected': observed['selected'],
        'records_total': counts['records_total'],
        'native_count_observation': specimen['observation'],
        'index_tuples': counts['index_tuples'],
        'requalification': requalification(specimen),
    }


def requalification(specimen):
    """The preflight-qualified run that reproduced this specimen's bytes."""
    trial, observed = REQUALIFIED_BY[specimen['trial']]
    return dict(REQUALIFICATION, trial=trial, native_count=observed,
                same_sha256=True)


def _parent_bytes(specimen, *, fixtures=FIXTURES):
    return (fixtures / specimen['parent']).read_bytes()


def entry_problems(entry, specimen, *, saved, parent):
    """Reconcile one manifest entry with its file, its parent and its observation."""
    problems = []
    if entry.get('size') != len(saved) or entry.get('sha256') != digest(saved):
        problems.append(f'{specimen["published"]}: manifest size or digest does not match the file')
        return problems
    try:
        counts = verify_counts(specimen, saved=saved,
                               baseline_total=derive_counts(parent)['records_total'])
    except ValueError as exc:
        return [str(exc)]
    if entry.get('records_total') != counts['records_total']:
        problems.append(f"{specimen['published']}: entry declares records_total="
                        f"{entry.get('records_total')!r}; the database holds "
                        f"{counts['records_total']}")
    if entry.get('records_selected') != specimen['observed']['selected']:
        problems.append(f"{specimen['published']}: entry declares records_selected="
                        f"{entry.get('records_selected')!r}; the observation is "
                        f"{specimen['observed']['selected']}")
    if entry.get('appended_values') != len(specimen['appended']):
        problems.append(f"{specimen['published']}: entry declares appended_values="
                        f"{entry.get('appended_values')!r}; the trial appended "
                        f"{len(specimen['appended'])}")
    if entry.get('origin') != ORIGIN.format(observation=specimen['observation']):
        problems.append(f"{specimen['published']}: origin does not match the retained observation")
    if entry.get('requalification') != requalification(specimen):
        problems.append(f"{specimen['published']}: requalification record does not match the "
                        'preflight-qualified run that reproduced these bytes')
    return problems


def check(*, fixtures=FIXTURES, verbose=True):
    """Verify the committed fixtures against their manifest entries.

    No private lab input is needed: the database bytes are authoritative for
    the structural count, and each entry must declare that same total together
    with the retained native observation. Returns the number of entries checked.
    """
    manifest_path = (fixtures / 'manifest.json' if (fixtures / 'manifest.json').exists()
                     else fixtures / 'filer' / '..' / 'manifest.json')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    by_path = {entry['path']: entry for entry in manifest['fixtures']}
    problems = []
    for specimen in SPECIMENS:
        relative = f"filer/{specimen['published']}"
        entry = by_path.get(relative)
        if entry is None:
            problems.append(f'{relative}: missing manifest entry')
            continue
        problems.extend(entry_problems(entry, specimen,
                                       saved=(fixtures / relative).read_bytes(),
                                       parent=_parent_bytes(specimen, fixtures=fixtures)))
    if problems:
        raise SystemExit('manifest check failed:\n  ' + '\n  '.join(problems))
    if verbose:
        print(f'manifest check passed: {len(SPECIMENS)} native specimens, '
              f'totals {[s["observed"]["total"] for s in SPECIMENS]}')
    return len(SPECIMENS)


def publish(*, fixtures=FIXTURES, private=PRIVATE, verbose=True):
    """Copy, hash and upsert the manifest entries from the private campaign tree."""
    manifest_path = fixtures / 'manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    index = {entry['path']: position for position, entry in enumerate(manifest['fixtures'])}
    filer_dir = fixtures / 'filer'
    for specimen in SPECIMENS:
        saved_path = private / 'extracts' / specimen['trial'] / 'DESKMATE' / 'QRECORD.FIL'
        candidate_path = private / 'candidates' / specimen['trial'] / specimen['dos_name']
        if not saved_path.exists() or not candidate_path.exists():
            raise SystemExit(f"{specimen['trial']}: private trial output is missing")
        saved = saved_path.read_bytes()
        if saved != candidate_path.read_bytes():
            raise SystemExit(f"{specimen['trial']}: saved file differs from its candidate")
        parent = _parent_bytes(specimen, fixtures=fixtures)
        counts = verify_counts(specimen, saved=saved,
                               baseline_total=derive_counts(parent)['records_total'])
        target = filer_dir / specimen['published']
        if target.exists() and target.read_bytes() != saved:
            raise SystemExit(f"{specimen['trial']}: a committed fixture already "
                             'exists with different bytes; refusing to overwrite it')
        entry = build_entry(specimen, saved=saved, counts=counts, parent_bytes=parent)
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
            print(relative, entry['sha256'], f"records_total={counts['records_total']}")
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
