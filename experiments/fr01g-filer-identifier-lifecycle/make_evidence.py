"""Build the sanitized FR-01G evidence record from private trial summaries.

    PYTHONPATH=src python experiments/fr01g-filer-identifier-lifecycle/make_evidence.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIVATE = Path('C:/DeskMateLab/private-evidence/fr01g-filer-identifier-lifecycle')
OUT = ROOT / 'docs/evidence/fr01g-identifier-lifecycle-20261227.json'

_spec = importlib.util.spec_from_file_location('fr01g_structure', HERE / 'structure.py')
structure = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(structure)


def trial_entry(name, data):
    saved_path = PRIVATE / 'native' / 'saved' / name / 'QRECORD.FIL'
    summary = structure.summary(saved_path.read_bytes()) if saved_path.is_file() else {}
    ids = summary.get('physical_ids') or []
    entry = {
        'trial': name,
        'kind': data.get('kind'),
        'spec': data.get('spec'),
        'candidate': data.get('candidate'),
        'candidate_sha256': data.get('candidate_sha256'),
        'records': summary.get('record_count'),
        'data_tokens': summary.get('data_tokens'),
        'next_id_token': summary.get('next_id_token'),
        'retired_row_count': summary.get('retired_row_count'),
        'retired_rows': summary.get('retired_rows'),
        'data_pages': summary.get('data_pages'),
        'index_pages': summary.get('index_pages'),
        'group_occupancy': summary.get('group_occupancy'),
        'physical_id_sample': {'first': ids[:10], 'last': ids[-10:]} if len(ids) > 20 else ids,
        'size': data.get('saved', {}).get('size'),
        'sha256': data.get('saved', {}).get('sha256'),
        'saved_equal_to_candidate': data.get('saved', {}).get('equal_to_candidate'),
        'window': 'visible',
        'ownership': data.get('ownership'),
        'emulated_guest_ms': data.get('emulated_guest_ms'),
        'structure_error': summary.get('strict_error'),
    }
    order_ids = summary.get('index_order_ids') or []
    order_keys = summary.get('index_order_keys') or []
    if len(order_ids) <= 45:
        entry['index_order_ids'] = order_ids
        entry['index_order_keys'] = order_keys
    else:
        entry['index_order_ids_sample'] = {'first': order_ids[:8], 'last': order_ids[-8:]}
        entry['index_order_keys_sample'] = {'first': order_keys[:5], 'last': order_keys[-5:]}
    return entry


def main():
    trials_dir = PRIVATE / 'native' / 'trials'
    entries = [trial_entry(path.stem, json.loads(path.read_text(encoding='utf-8')))
               for path in sorted(trials_dir.glob('*.json'))]
    measured_ms = sum(entry['emulated_guest_ms'] or 0 for entry in entries)
    checks = {
        'candidate_sha256': lambda e: e['candidate_sha256'],
        'saved_sha256': lambda e: e['sha256'],
        'records': lambda e: e['records'],
        'data_tokens': lambda e: e['data_tokens'],
        'next_id_token': lambda e: e['next_id_token'],
        'retired_row_count': lambda e: e['retired_row_count'],
        'group_occupancy': lambda e: e['group_occupancy'],
        'saved_equal_to_candidate': lambda e: e['saved_equal_to_candidate'],
    }
    record = {
        'schema_version': 1,
        'campaign': 'format-fr01g-filer-identifier-lifecycle',
        'as_of': '2026-12-27',
        'branch': 'freebuff/filer-record-identifier-lifecycle-research',
        'base_commit': '5a6a7524456c38d6d36531ca8c9cfa3bd018b494',
        'purpose': ('Measure Filer 3.05 record-identifier exhaustion and reuse, the DATA next-ID '
                    'token rule, deletion tombstones, sorted-index maintenance with duplicate '
                    'composite keys, and selected-set mutation after a matching-field edit.'),
        'reuse': {
            'base': 'qualified FR-01F mouse-ready baseline fr01f-mouse-ready-20261217 copied to fr01g-mouse-base with the manifest removed for mutable use',
            'interaction': 'FR-01E/FR-01F keyboard-only Records, Sort, Find, Add, Delete and Ctrl+First/Next/Last routes; FR-01F visible session runner and guarded FC.EXE DOS copy helper',
            'preflight': 'FR-01F mouse-ready preflight retained; no preflight rebuild',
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
        'accounting': {
            'completed_trials': len(entries),
            'successful_sessions': len(entries),
            'measured_sessions': len(entries),
            'measured_sessions_ms': measured_ms,
            'failed_sessions': 0,
            'failed_sessions_guest_ms': None,
            'recorded_launches': len(entries),
            'recorded_guest_ms': measured_ms,
            'prelaunch_conflicts': [
                {'reason': 'the laboratory global concurrency limit of 3 was held by two uncertain reservations (including the abandoned DIALOG-INPUT-001 reservation res-73065ac7db79 left untouched) and another campaign running one emulator; trials were retried sequentially on loopback port 8901 and launched when a slot freed',
                 'counted_as_launch': False}
            ],
            'reservations_held': 0,
            'unrelated_uncertain_reservations_untouched': True,
        },
        'reusable_baseline': {
            'id': 'fr01f-mouse-ready-20261217',
            'classification': 'reusable qualified mouse-ready research baseline reused read-only; copied to disposable working base',
            'image_sha256': '53ff39c492b8929c2b1b163704190a27533bf0c4a5d20f74dff7af7b33b43eb2',
            'config_sha256': '39f83906156d7aabc1cbabfaf0769788dbbc3da5fa069edfd2ee798898b35d47',
        },
        'publication': {
            'fixtures': 'tests/fixtures/application-generated/filer/qrecord-*-20261227.fil and tests/fixtures/example-derived/filer/carmaint-fr01g-dups-16-20261227.fil',
            'manifest': 'tests/fixtures/application-generated/manifest.json and tests/fixtures/example-derived/manifest.json',
            'captures': 'website/src/assets/reference/format-fr01g/',
            'capture_manifest': 'website/reference-images.json',
            'observations': [
                'ui.filer.fr01g-delete-first-confirm',
                'ui.filer.fr01g-add-after-delete',
                'ui.filer.fr01g-delete-middle-confirm',
                'ui.filer.fr01g-count-481',
                'ui.filer.fr01g-selected-edit-count',
                'ui.filer.fr01g-carmaint-duplicate-key',
                'ui.filer.fr01g-sort-240',
                'ui.filer.fr01g-sort-after-delete',
            ],
            'evidence_record': 'docs/evidence/fr01g-identifier-lifecycle-20261227.json',
            'grant': 'standing synthetic-research, example-derived and documentary-image permissions',
        },
        'discarded_attempts': [
            {'trial': 'del-middle-add',
             'reason': 'queued navigation at 120 ms per step outran the Filer screen; the save showed a partly edited row and an anomalous index tuple and was excluded from semantic evidence',
             'private_retention': 'native/invalid-trials and native/invalid-saved',
             'replacement': 'del-middle-add-2 with 20 steps at 450 ms'},
        ],
    }
    OUT.write_text(json.dumps(record, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('wrote', OUT.name, 'trials', len(entries), 'measured_ms', measured_ms)


if __name__ == '__main__':
    main()
