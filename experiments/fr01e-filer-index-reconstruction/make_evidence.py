"""Build the sanitized FR-01E evidence record from the private trial summaries.

The committed JSON contains only source-neutral trial names, hashes, structures,
counts, timing and publication metadata. It does not include private paths,
tokens, material captures or raw transcripts. Run after all native trials and
the publication steps:

    PYTHONPATH=src python experiments/fr01e-filer-index-reconstruction/make_evidence.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIVATE = Path('C:/DeskMateLab/private-evidence/fr01e-filer-index-reconstruction')
OUT = ROOT / 'docs/evidence/fr01e-index-reconstruction-20261215.json'

_spec = importlib.util.spec_from_file_location('fr01e_structure', HERE / 'structure.py')
structure = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(structure)

#: Manual Find observations read from the recorded count message boxes. The
#: trial summary records the bytes and timing; the count is application UI
#: output, so its independent oracle reading is recorded separately.
FIND_OBSERVATIONS = {
    'find-case-equal': {
        'field': 'FTXT_A', 'operator': 'Equal', 'value': 'ALPHA',
        'selected': 3, 'total': 21,
        'reading': 'case-insensitive equality: Alpha, ALPHA and alpha match',
    },
    'find-not-equal': {
        'field': 'FTXT_A', 'operator': 'Not equal', 'value': 'ALPHA',
        'selected': 18, 'total': 21,
        'reading': 'complement of the case-insensitive equality set',
    },
    'find-range': {
        'field': 'FTXT_A', 'operator': 'From... to...',
        'value': 'R020', 'value2': 'R025', 'selected': 6, 'total': 21,
        'reading': 'both endpoints inclusive; matches the six present values R020-R025',
    },
    'find-ge': {
        'field': 'FTXT_A', 'operator': 'Greater or equal', 'value': 'R024',
        'selected': 5, 'total': 21,
        'reading': 'matches R024, R025, R026, ZOO and zz under the same collation; not numeric-only',
    },
    'find-duplicates': {
        'field': 'FTXT_A', 'operator': 'Equal', 'value': 'DUPL',
        'selected': 4, 'total': 21,
        'reading': 'all four duplicate keys match',
    },
    'find-sorted-range': {
        'field': 'FTXT_A', 'operator': 'From... to...',
        'value': 'R020', 'value2': 'R025', 'selected': 6, 'total': 21,
        'reading': 'same inclusive count as the unsorted copy; saved bytes byte-identical to input',
    },
    'find-carmaint-blank-comments': {
        'field': 'Comments', 'operator': 'Equal', 'value': '',
        'selected': None, 'total': 6,
        'reading': 'empty Value did not execute and produced no Count message; saved bytes unchanged',
    },
    'find-carmaint-numeric-ge': {
        'field': 'Mileage', 'operator': 'Greater or equal', 'value': '10',
        'selected': 3, 'total': 6,
        'reading': 'includes stored Mileage 9; masked typed value displayed 1.0 glyphs; lexical versus scaled numeric comparison unresolved',
    },
    'find-carmaint-date-range': {
        'field': 'Date', 'operator': 'From... to...',
        'value': '01022026', 'value2': '11052026', 'selected': 2, 'total': 6,
        'reading': 'date mask displayed 01/02/2026 and 11/05/2026; CASEA and CASEB inclusive; blank and 12/31/2026 excluded',
    },
    'find-reopen': {
        'field': 'FTXT_A', 'operator': 'Equal', 'value': 'DUPL',
        'selected': 4, 'total': 21,
        'reading': 'reopened Find reset controls to no field/None/blank but kept predicate line text; saved bytes identical',
    },
    'find-then-add': {
        'field': 'FTXT_A', 'operator': 'Equal', 'value': 'DUPL',
        'selected': 4, 'total': 21,
        'reading': 'Ctrl+E added ZZZZ as ID 37 at the end of the 21-record unsorted group, saving 22 records; Find did not filter the add',
    },
    'find-then-delete': {
        'field': 'FTXT_A', 'operator': 'Equal', 'value': 'DUPL',
        'selected': 4, 'total': 21,
        'reading': 'Ctrl+Delete removed only current record ID 18, saving 20 records with one 0x44 retired row; not a bulk delete of the four selected records',
    },
}

#: Published captures and their read-back meaning.
CAPTURES = [
    {'file': 'carmaint-built-values.png', 'trial': 'build-carmaint-values',
     'demonstrates': 'the CARMAINT six-row sorted state after adding the CASE rows through the Add form'},
    {'file': 'find-case-equal.png', 'trial': 'find-case-equal',
     'demonstrates': 'Find equality count for mixed-case ALPHA'},
    {'file': 'find-range.png', 'trial': 'find-range',
     'demonstrates': 'Find inclusive range count for R020 to R025'},
    {'file': 'find-carmaint-numeric-ge.png', 'trial': 'find-carmaint-numeric-ge',
     'demonstrates': 'Find numeric Greater or equal count for Mileage 10'},
    {'file': 'find-carmaint-date-range.png', 'trial': 'find-carmaint-date-range',
     'demonstrates': 'Find date-mask range count on the CARMAINT example'},
    {'file': 'sorted-add.png', 'trial': 'life-add-42',
     'demonstrates': 'the saved post-add sorted QRECORD view'},
]

#: Sessions that reached launch and then ended without a completed stable
#: trial summary. Their guest time is unknown, not zero.
FAILED_ATTEMPTS = [
    {'trial': 'sort-41-desc', 'kind': 'sort-attempt',
     'reason': 'host command timed out after launch; guest shut down and reservation released with reason',
     'ownership': 'verified shutdown; released in registry',
     'guest_time_ms': None, 'guest_time_note': 'unknown, not zero',
     'reservation': 'res-287918d0c217'},
    {'trial': 'life-edit-key-42 (first attempt)', 'kind': 'edit-key',
     'reason': 'harness ValueError: navigate() was nested as a list in the edit action list; replay raised before extraction',
     'ownership': 'verified shutdown; released in registry',
     'guest_time_ms': None, 'guest_time_note': 'unknown, not zero',
     'reservation': 'res-ff81e94d717b'},
]


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def route_for(key_values):
    if not key_values:
        return None
    raw = ''.join(str(item) for item in key_values).encode('ascii', 'replace')
    return (raw[:9] + b'\x01').ljust(10, b'\x00').hex()


def trial_entry(name, data):
    saved_path = PRIVATE / 'native' / 'saved' / name / 'QRECORD.FIL'
    if saved_path.is_file():
        try:
            summary = structure.summary(saved_path.read_bytes())
        except Exception:
            summary = data.get('receipt_structure') or {}
    else:
        summary = data.get('receipt_structure') or {}
    descriptor = summary.get('data_table') or {}
    groups = summary.get('group_ranges') or {}
    routes = {}
    route_matches = {}
    for key, group in groups.items():
        if not group.get('tuples'):
            continue
        if group.get('sentinel'):
            routes[key] = 'sentinel'
            continue
        routes[key] = group['routing_hex']
        expected = route_for(group.get('last_key'))
        route_matches[key] = bool(expected and expected == group['routing_hex'])
    ids = summary.get('index_order_ids') or []
    keys = summary.get('index_order_keys') or []
    compact_keys = [item[0] if len(item) == 1 else item for item in keys]
    entry = {
        'trial': name,
        'kind': data.get('kind'),
        'candidate_sha256': data.get('candidate_sha256'),
        'records': descriptor.get('count'),
        'data_sort_ordinals': descriptor.get('sort_ordinals'),
        'index_pages': summary.get('index_pages'),
        'data_pages': summary.get('data_pages'),
        'group_occupancy': [group['tuples'] for group in groups.values()],
        'routes': routes,
        'routes_match_terminal_field_prefix': route_matches,
        'size': data.get('saved', {}).get('size'),
        'sha256': data.get('saved', {}).get('sha256'),
        'saved_equal_to_candidate': data.get('saved', {}).get('equal_to_candidate'),
        'next_id_token': summary.get('next_id_token'),
        'window': 'visible',
        'ownership': data.get('ownership'),
        'emulated_guest_ms': data.get('emulated_guest_ms'),
    }
    if ids:
        if len(ids) <= 45:
            entry['index_order_ids'] = ids
        else:
            entry['index_order_ids_sample'] = {'first': ids[:10], 'last': ids[-10:]}
    if compact_keys:
        if len(compact_keys) <= 45:
            entry['index_order_keys'] = compact_keys
        else:
            entry['index_order_keys_sample'] = {
                'first': compact_keys[:5], 'last': compact_keys[-5:]}
    return entry


def main():
    trials_dir = PRIVATE / 'native' / 'trials'
    entries = []
    for path in sorted(trials_dir.glob('*.json')):
        entries.append(trial_entry(path.stem, json.loads(path.read_text(encoding='utf-8'))))
    by_name = {entry['trial']: entry for entry in entries}
    measured_ms = sum(entry['emulated_guest_ms'] or 0 for entry in entries)
    measured_count = sum(1 for entry in entries if entry['emulated_guest_ms'] is not None)
    for name, observation in FIND_OBSERVATIONS.items():
        if name in by_name:
            by_name[name]['find_observation'] = observation
    record = {
        'schema_version': 1,
        'campaign': 'format-fr01e-filer-index-reconstruction',
        'as_of': '2026-12-15',
        'branch': 'freebuff/format-fr01e-filer-index-reconstruction',
        'base_commit': 'e70f6e7a015364bcc4ac4e9ba515012614a8c630',
        'purpose': 'Measure explicit Sort reconstruction against incremental index maintenance, record lifecycle under a sort order, Find comparison semantics, and bounded reader/writer implications',
        'reuse': {
            'base': 'FR-01D mouse-ready base reused read-only',
            'interaction': 'DIALOG-INPUT-001 qualified keyboard-only Records -> Find and Records -> Sort sequences and visible session runner',
            'copy': 'shared guarded FC.EXE DOS copy helper',
            'preflight': 'MDIAG plus resident MOUSE.COM and INT 33h advancing-tick check before Filer',
            'interaction_requalification_performed': False,
        },
        'environment': {
            'application': 'Tandy DeskMate Filer / Form Setup 3.05',
            'desktop': 'DeskMate 3.05.00',
            'guest_os': 'MS-DOS 5.00',
            'emulator': '86Box automation build',
            'window': 'visible',
            'host_os': 'Windows laboratory host',
            'mouse_driver': 'Logitech Mouse Driver V6.00 PS/2',
        },
        'trials': entries,
        'failed_attempts': FAILED_ATTEMPTS,
        'accounting': {
            'completed_trials': len(entries),
            'measured_sessions': measured_count,
            'measured_sessions_ms': measured_ms,
            'failed_sessions': len(FAILED_ATTEMPTS),
            'failed_sessions_guest_ms': None,
            'failed_sessions_guest_time': 'unknown, not zero',
            'recorded_launches': len(entries) + len(FAILED_ATTEMPTS),
            'recorded_guest_ms': measured_ms,
            'prelaunch_conflicts': [
                {'reason': 'port 8806 was exclusively reserved by another campaign; reservation failed before launch and the campaign moved to port 8810',
                 'counted_as_launch': False}
            ],
            'fr01c_dialog_reference': {
                'completed_native_sessions': 9,
                'recorded_guest_ms': 531984,
                'source': 'docs/evidence/agent-usage/freebuff-dialog-input-001-20261215-completion.json',
            },
            'fr01d_reference': {
                'recorded_launches': 33,
                'recorded_guest_ms': 2993783,
                'source': 'docs/evidence/fr01d-index-allocation-20261214.json',
            },
            'dialog_and_fr01d_combined': {
                'recorded_launches': 42,
                'recorded_guest_ms': 3525767,
            },
            'all_three_combined': {
                'recorded_launches': 42 + len(entries) + len(FAILED_ATTEMPTS),
                'recorded_guest_ms': 3525767 + measured_ms,
            },
            'reservations_held': 0,
            'unrelated_uncertain_reservation_untouched': True,
        },
        'publication': {
            'fixtures': 'tests/fixtures/application-generated/filer/qrecord-explicit-sort-*-20261215.fil and qrecord-sorted-*-20261215.fil',
            'manifest': 'tests/fixtures/application-generated/manifest.json',
            'captures': 'website/src/assets/reference/fr01e-filer-index-reconstruction/',
            'capture_manifest': 'website/reference-images.json',
            'observations': CAPTURES,
            'grant': 'standing synthetic-research and documentary-image permissions; no commercial media and no personal data',
        },
    }
    OUT.write_text(json.dumps(record, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('wrote', OUT.name, 'trials', len(entries), 'measured_ms', measured_ms)


if __name__ == '__main__':
    main()
