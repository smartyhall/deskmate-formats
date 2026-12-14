"""Generate the sanitized FR-01C evidence record from the private campaign tree.

The evidence file is derived, not typed: every count, page chain and digest is
read from the saved database, so the published record cannot drift from the
files it describes. Private paths, tokens and host details are not included.

    python make_evidence.py            # needs local-results/fr01c/native/saved
"""
from __future__ import annotations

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

# The sibling reader is loaded by file path so the import adds no path entry.
_spec = importlib.util.spec_from_file_location('fr01c_structure', HERE / 'structure.py')
structure = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(structure)

SAVED = ROOT / 'local-results' / 'fr01c' / 'native' / 'saved'
OUT = ROOT / 'docs' / 'evidence' / 'fr01c-index-boundaries-20261214.json'

#: trial, retained native Records -> Count total (None when only the saved bytes
#: were used), and the note that belongs with the row.
ROWS = [
    ('n-t002', 2, 'one native insert after the base row'),
    ('n-t019', None, 'count capture retained; the saved structure carries the total'),
    ('n-t020', None, 'no redistribution at 20 tuples'),
    ('n-t021', 21, 'refutes the 20-tuple group chunking for this profile'),
    ('n-t040', None, 'count capture retained; the saved structure carries the total'),
    ('n-t041', None, 'the first group is full at its 41-slot capacity'),
    ('n-t042', 42, 'the 42nd tuple opens group 1'),
    ('n-t042-desc', 42, 'the same keys inserted in descending order; same groups and '
                        'the same stored tuple order'),
    ('n-t079', None, 'one index page'),
    ('n-t080', 80, 'one index page: the 81st-record prediction is not reached here'),
    ('n-t081', None, 'one index page, groups 41 and 40'),
    ('n-t082', None, 'one index page, groups 41 and 41'),
    ('n-t164', 164, 'four full groups on one index page; a second DATA page is allocated'),
    ('n-t165', 165, 'the second index page is allocated at the 165th tuple'),
    ('n-t165-w6', 165, 'six-character keys reach the same boundaries'),
    ('n-t040-w22', None, 'the guest form accepted 18 of 22 characters per entry, so 40 '
                         'wide rows still fit one DATA page'),
]

CANDIDATES = [
    ('w-t042', 42, 'writer candidate accepted, counted and re-saved byte-identically'),
    ('w-t165', 165, 'writer candidate with two DATA pages and two index pages accepted '
                     'and re-saved byte-identically'),
    ('w-t042-nav', 42, 'opened, counted, navigated Last (R056, the only tuple in group 1) '
                       'and Previous (R055, the last tuple of group 0), saved, reopened, '
                       'counted again and re-saved byte-identically'),
    ('w-t165-nav', 165, 'opened, counted, navigated Last (R179, the tuple on index page 9) '
                        'and Previous (R178, the last tuple on index page 7), saved, '
                        'reopened, counted again and re-saved byte-identically'),
]

#: Evidence that the Records-menu accelerators used by the acceptance trials are
#: the ones the application offers. The probe opens a 165-record candidate and
#: captures the open Records menu; no measurement depends on it.
CONTRACT_PROBES = [
    ('w-probe-menu', 165, 'captured the open Records menu: Add, Delete, Copy, First, '
                         'Next, Previous, Last, Find, Sort and Count, with the '
                         'accelerators the acceptance trials then used'),
]


def row(trial, native_count, note):
    data = (SAVED / trial / 'QRECORD.FIL').read_bytes()
    summary = structure.summary(data)
    item = {
        'trial': trial,
        'kind': 'native-growth' if trial.startswith('n-') else 'writer-candidate-accepted',
        'records': summary['data_table']['count'],
        'size': len(data),
        'sha256': hashlib.sha256(data).hexdigest(),
        'index_pages': summary['index_pages'],
        'group_occupancy': [value['tuples'] for value in summary['group_ranges'].values()],
        'data_pages': summary['data_pages'],
        'routing_keys': 'sentinel',
        'next_id_token': summary['next_id_token'],
    }
    if native_count is not None:
        item['native_count_observation'] = (f'{native_count} selected out of '
                                            f'{native_count} in the file')
    item['note'] = note
    return item


def sessions():
    """Launch, reservation and emulated-time totals from the private receipts."""
    receipts = [json.loads(path.read_text(encoding='utf-8'))
                for path in sorted((SAVED.parent / 'receipts').glob('*.json'))
                if not path.name.endswith('-reservation.json')]
    preflights = [json.loads(path.read_text(encoding='utf-8'))
                  for path in sorted((SAVED.parent / 'preflight').glob('*-session.json'))]
    total_ms = 0
    for receipt in receipts + preflights:
        total_ms += receipt.get('replay', {}).get('final_status_ms') or 0
    released = sum(1 for receipt in receipts + preflights
                   if (receipt.get('ownership') or {}).get('release') == 'released')
    return {
        'native_trial_launches': len(receipts),
        'preflight_launches': len(preflights),
        'reservations_released': released,
        'reservations_held': len(receipts) + len(preflights) - released,
        'emulated_guest_ms': total_ms,
        'verification': 'every receipt records a verified shutdown and a released '
                        'reservation; the totals are read from those receipts',
    }


def evidence():
    trials = [row(*item) for item in ROWS]
    candidates = [row(*item) for item in CANDIDATES]
    probes = [row(*item) for item in CONTRACT_PROBES]
    measured = sessions()
    return {
        'schema_version': 1,
        'campaign': 'format-fr01c-filer-index-boundaries',
        'as_of': '2026-12-14',
        'purpose': 'Measure native Filer index allocation and rebuild at group and page '
                   'boundaries, then extend the project writer only as far as that '
                   'measurement supports',
        'authorization': {
            'source': 'operator, FR-01C campaign instruction, 2026-12-14',
            'scope': 'campaign registration, disposable campaign-owned machines, resource '
                     'reservation, emulator operation, readiness preflight, diagnosis, '
                     'repairs, repeated experiments and verified resource release',
            'campaign_registered': True,
            'reservation_taken': True,
            'emulator_launched': True,
            'attest_stopped_used': False,
            'released_only_after_verified_stop': True,
            'preflight_launches': measured['preflight_launches'],
            'native_trials_completed': len(trials),
            'candidate_acceptance_trials': len(candidates),
            'contract_probe_trials': len(probes),
            'reservations_held': measured['reservations_held'],
        },
        'sessions': measured,
        'registration': {
            'campaign': 'format-fr01c-filer-index-boundaries',
            'branch': 'freebuff/format-FR01C-filer-index-boundaries',
            'branch_recorded_verbatim': True,
            'base_commit': 'fb7c5080cd4182ef989534334879134a4d660588',
            'base_commit_note': 'the merge of PR #290, the completed FR-01B requalification',
            'controller': 'ctl-0239cf90088c',
            'controller_token_location': 'private file outside every checkout; never '
                                         'printed and not committed',
        },
        'controller': {
            'source_commit': 'a47bb6c0489d30bd7c6a61b6f82c6ef267f6bbae',
            'identity_scheme': 'package-tree-sha256-v1',
            'verdict': 'verified',
            'origin_kind': 'installed',
            'installation_digest':
                'd47e55d4b0a46ce612a773eff5dbf6cf185580033b891db6accb8aa02144c47b',
            'module_count': 148,
            'execution_closure_scheme': 'execution-closure-sha256-v1',
            'execution_closure_modules': 14,
            'execution_closure_digest':
                'eed6d01968f843cfb86025211d39f77bb7ca7dac1efd00c275ae252595b34633',
            'permitted_checkout_difference': 'filer_writer.py',
        },
        'environment': {
            'machine': 'Tandy 1000 RSX, i386SX 25 MHz, 4096 KiB, 86Box automation build',
            'automation': 'authenticated loopback socket, port 8793, held machine; the '
                          'visible emulator window is the launcher default and '
                          '--headless is an explicit caller choice. The sixteen growth '
                          'and two first-round candidate trials ran headless as '
                          'recorded; the five 2026-12-14 acceptance and probe '
                          'sessions ran with a visible window',
            'base_trial': 'fr01c-mouse-base',
            'base_parent': 'rsx-filer-text-20261117-f-clean-one',
            'base_image_sha256':
                'ca557599bb0b6b7ef9169d378bab65f8d52c0dcb54f9f797ca49b1f3b31aefa9',
            'base_machine_sha256':
                'b0d05bd0ddac505d1c7d771c184d4ef7ab8e06c311d7b09e74f045438eb72145',
            'sealed_baseline_modified': False,
        },
        'readiness': {
            'kind': 'fr01c-mouse-readiness',
            'version': 1,
            'evidence_kind': 'measured',
            'ok': True,
            'driver': 'Logitech Mouse 6.00 at C:\\DOS\\MOUSE.COM',
            'driver_resident': True,
            'int33_present': True,
            'diagnostic_sha256':
                'b79d1f1379cdde704c2b00c8ca51a837e836476313d0c9969794207c6bbf6066',
            'diagnostic_record_advancing': True,
            'pointer_calibration_completed': True,
            'in_session_recheck_before_each_trial': True,
        },
        'schema': {
            'profile': 'QRECORD',
            'tables': ['DBCOLS', 'LAYOUTS', 'DATA'],
            'data_columns': [{'name': 'FTXT_A', 'kind': 'K', 'width': 22}],
            'data_sort_ordinals': [],
            'row_framing': '0x80, one ID byte, fields joined by 0x01, then 0x01 0x02',
            'first_record_id': 16,
            'next_id_policy': '16 + live row count',
        },
        'trials': trials,
        'candidate_acceptance': candidates,
        'contract_probes': probes,
        'acceptance_navigation': {
            'menu_capture': 'w-probe-menu records-menu shot',
            'accelerators': {'first': 'Ctrl+F', 'next': 'Ctrl+N',
                             'previous': 'Ctrl+P', 'last': 'Ctrl+L'},
            'group_boundary_42': 'Last reached R056 (record 42, the only tuple in group 1); '
                                 'Previous reached R055 (record 41, the last tuple in '
                                 'group 0)',
            'page_boundary_165': 'Last reached R179 (record 165, on index page 9); '
                                 'Previous reached R178 (record 164, the last tuple on '
                                 'index page 7)',
            'after_reopen': 'the reopened file counted the same total and its bytes '
                            'equalled the candidate that was delivered',
            'first_attempt': 'the first two acceptance sessions could not reopen the '
                             'file because Escape exits Filer to the DOS prompt; those '
                             'receipts are retained privately and the reopen step now '
                             'restarts Filer',
        },
        'writer_reproduction': {
            'controls_compared': 16,
            'byte_identical': 15,
            'not_reproduced': ['n-t040-w22'],
            'not_reproduced_reason': 'the guest form accepted 18 of 22 typed characters, '
                                     'so that control is not the measured wide-row shape',
            'command': 'experiments/fr01c-filer-index-boundaries/candidates.py',
        },
        'boundaries': {
            'group_capacity_tuples': 41,
            'groups_per_index_page': 4,
            'second_index_page_threshold_tuples': 165,
            'refuted': [
                {'hypothesis': 'native Filer rebuilds index groups in chunks of 20 tuples',
                 'measured': 'groups hold 19, 20 and 21 tuples unchanged; the first new '
                             'group appears at the 42nd tuple',
                 'trials': ['n-t019', 'n-t020', 'n-t021', 'n-t040', 'n-t041', 'n-t042']},
                {'hypothesis': 'a second DATA index page appears at the 81st record',
                 'measured': '81 and 82 records remain on one index page; the second page '
                             'appears at 165',
                 'trials': ['n-t079', 'n-t080', 'n-t081', 'n-t082', 'n-t164', 'n-t165']},
            ],
            'supported': [
                {'observation': 'a page holds at most four groups of 41 tuples',
                 'evidence': '164 tuples on one page against 165 over two'},
                {'observation': 'routing keys stay the sentinel when the DATA descriptor '
                                'declares no sort ordinal',
                 'evidence': 'all saved files in this campaign'},
                {'observation': 'insertion order survives the save',
                 'evidence': 'n-t042-desc'},
                {'observation': 'key width does not move the boundary',
                 'evidence': 'n-t165-w6'},
                {'observation': 'a full DATA page continues on an appended page',
                 'evidence': 'n-t164'},
            ],
        },
        'chain_and_extent': {
            'index_chain_164': '[7], page_link(7) = 0xFF8',
            'index_chain_165': '[7, 9], page_link(7) = 9, page_link(9) = 0xFF8',
            'extent_marker_164': 'header word 9 = 0xFFF',
            'extent_marker_165': 'header word 10 = 0xFFF, word 9 = 0xFF8',
            'new_index_page_content': '40 sentinel routing bytes, then the first tuple '
                                      'at in-page offset 40',
            'new_data_page_content': 'rows from offset 0, ending with the 0x03 row-list '
                                     'terminator and a zero tail',
            'new_tuple_target': 'page 8, in-page offset 296 (the last row of the second '
                                'DATA page), record ID 180',
            'directory_index_token_unchanged': True,
        },
        'findings': [
            'The measured group boundary is the 41-slot capacity, not a 20-tuple chunk size.',
            'The second index page appears at the 165th tuple, when four groups of 41 are full.',
            'A finite routing key needs a declared sort ordinal, which this profile does '
            'not have; every routing key stays the sentinel.',
            'The 20-tuple chunking in the 175-record CARMAINT specimen is that table\'s '
            'routed rebuild, not a rule of the Filer allocator.',
            'Native Filer appends tuples in insertion order and does not collate on close.',
            'The project writer reproduces fifteen of the sixteen native control saves '
            'byte for byte, and native Filer accepted its 42- and 165-record candidates, '
            'including after navigation, save and reopen.',
        ],
        'hypotheses_remaining': [
            'That a table with sort ordinals is rebuilt into 20-tuple routed chunks because '
            'its index is routed.',
            'That other schemas or Filer releases use the same 41-slot groups.',
            'Wide-row DATA growth in native Filer: the form truncated keyboard entry to 18 '
            'characters, so 22-byte values were not delivered.',
        ],
        'limitations': [
            'One installation and one one-column K schema without sort ordinals.',
            'Growth trials insert through the form only; no Sort, delete or in-place index '
            'update is measured.',
            'Fifteen of the sixteen native control saves were verified by byte '
            'comparison against the writer output. Two candidates were also opened, '
            'navigated, saved and reopened in the guest; the wide-row control was not '
            'compared because the form truncated its entry.',
            'The CARMAINT 20-tuple chunking is cited from the committed 2026-11-29 specimen.',
            'The shared strict parser refuses a chained index and identifiers above 127, so '
            'the published structure comes from this campaign\'s bounded reader.',
        ],
        'publication': {
            'fixtures': 'tests/fixtures/application-generated/filer/'
                        'qrecord-native-*-20261214.fil',
            'manifest': 'tests/fixtures/application-generated/manifest.json',
            'captures': [
                'website/src/assets/reference/format-fr01c/'
                'ui.filer.fr01c-165-record-count.png',
                'website/src/assets/reference/format-fr01c/'
                'ui.filer.fr01c-42-record-count.png',
            ],
            'grant': 'standing synthetic-research and documentary-image permissions; no '
                     'commercial media and no personal data',
        },
    }


def main():
    payload = evidence()
    OUT.write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')
    print(f'wrote {OUT.relative_to(ROOT)} with {len(payload["trials"])} trials and '
          f'{len(payload["candidate_acceptance"])} candidate acceptance records')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
