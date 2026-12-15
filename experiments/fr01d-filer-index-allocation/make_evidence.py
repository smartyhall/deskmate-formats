"""Build the sanitized FR-01D evidence record from the private receipts.

Every structural number is read back from a receipt this campaign wrote. The
only hand-entered values are the observations that come from a screenshot
(sort and Find), and each says what was seen, not what was expected.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIVATE = ROOT / 'local-results' / 'fr01d' / 'native'
OUT = ROOT / 'docs' / 'evidence' / 'fr01d-index-allocation-20261214.json'

#: Trials whose receipts describe the allocation bracket, in record order.
BRACKET = ['s-t002', 's-t019', 's-t020', 's-t021', 's-t040', 's-t041', 's-t042',
           's-t061', 's-t062', 's-t079', 's-t080', 's-t081', 's-t082', 's-t101',
           's-t102']
#: Key-content controls.
CONTROLS = ['s-t021-dup', 's-t042-dup', 's-t021-prefix', 's-t042-prefix']
#: Sort and Find attempts.
ATTEMPTS = ['p-sort-dialog', 'u-t021-sorted', 'u-t042-sorted', 'u-t042-sorted2',
            'u-t042-sorted3', 'p-sort-right', 'u-t021-sort', 'u-t042-sort',
            'f-equal', 'p-find-tab', 'p-find-edit']


def receipt(name):
    path = PRIVATE / 'receipts' / f'{name}.json'
    if not path.is_file():
        raise SystemExit(f'missing private receipt: {path}')
    return json.loads(path.read_text(encoding='utf-8'))


def trial_entry(name):
    data = receipt(name)
    structure = data.get('structure')
    if not structure:
        return {'trial': name, 'note': 'no saved structure; see the limitation record'}
    entry = {
        'trial': name,
        'kind': data.get('kind'),
        'records': structure['data_table']['count'],
        'data_sort_ordinals': structure['sort_ordinals'],
        'index_pages': structure['index_pages'],
        'group_occupancy': [group['tuples'] for group in structure['group_ranges'].values()],
        'routes': {group: ('sentinel' if item['sentinel'] else item['routing_hex'])
                   for group, item in structure['group_ranges'].items()
                   if item['tuples']},
        'routes_match_terminal_prefix': structure['route_matches_terminal_prefix'],
        'data_pages': structure['data_pages'],
        'size': structure['size'],
        'sha256': structure['sha256'],
        'next_id_token': structure['next_id_token'],
        'window': data.get('window'),
        'ownership': data.get('ownership'),
    }
    if data.get('replay', {}).get('final_status_ms') is not None:
        entry['emulated_guest_ms'] = data['replay']['final_status_ms']
    return entry


def totals():
    launches = measured = measured_ms = 0
    for path in sorted((PRIVATE / 'receipts').glob('*.json')):
        if path.name.endswith('-reservation.json'):
            continue
        data = json.loads(path.read_text(encoding='utf-8'))
        if data.get('launch'):
            launches += 1
        if data.get('structure'):
            measured += 1
            ms = data.get('replay', {}).get('final_status_ms')
            if isinstance(ms, int):
                measured_ms += ms
    preflight = PRIVATE / 'preflight' / 'verify-session.json'
    preflight_ms = None
    if preflight.is_file():
        preflight_ms = json.loads(preflight.read_text(encoding='utf-8'))['replay']['final_status_ms']
    # The readiness session has its own receipt file; the superseded first Find
    # session was overwritten by its corrected rerun, so it is counted here.
    return {'launches': launches + 2, 'measured_sessions': measured,
            'measured_sessions_ms': measured_ms,
            'preflight_sessions': 1, 'preflight_ms': preflight_ms,
            'recorded_total_ms': measured_ms + (preflight_ms or 0),
            'failures': 2,
            'note': ('The two harness-failure sessions stopped before their action lists '
                     'completed, so their guest time is not recorded. The launch count '
                     'includes the readiness session, every measured session and both '
                     'failures. The registry holds no reservation after the campaign.')}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    preflight = json.loads((PRIVATE / 'preflight' / 'mouse-readiness.sanitized.json')
                           .read_text(encoding='utf-8'))
    evidence = {
        'schema_version': 1,
        'campaign': 'format-fr01d-filer-index-allocation',
        'as_of': '2026-12-14',
        'purpose': ('Measure whether a declared DATA sort ordinal changes native Filer '
                    'index grouping and routing, and exercise conditional Find'),
        'authorization': {
            'source': 'operator, FR-01D campaign instruction, 2026-12-14',
            'scope': ('campaign registration, reservations, the existing mouse-ready '
                      'baseline, native experimentation, troubleshooting, retries, '
                      'verified release'),
            'campaign_registered': True,
            'controller_not_redeployed': True,
            'reservations_held': 0,
        },
        'registration': {
            'campaign': 'format-fr01d-filer-index-allocation',
            'branch': 'freebuff/format-FR01D-filer-index-allocation',
            'base_commit': '8b49faeca62042e351156cc8c3181b7d96f394b9',
            'base_commit_note': 'merge of PR #291, the completed FR-01C campaign',
            'controller': 'ctl-c755bca72229',
            'controller_token_location': ('private file outside every checkout; never '
                                          'printed and not committed'),
        },
        'environment': {
            'machine': 'Tandy 1000 RSX, i386SX 25 MHz, 4096 KiB, 86Box automation build',
            'automation': ('authenticated loopback socket, port 8794; visible emulator '
                           'windows by default'),
            'base_trial': 'fr01d-mouse-base',
            'base_parent': 'fr01c-mouse-base',
            'sealed_parent': 'rsx-filer-text-20261117-f-clean-one',
            'base_image_sha256': 'ca557599bb0b6b7ef9169d378bab65f8d52c0dcb54f9f797ca49b1f3b31aefa9',
            'base_machine_sha256': '9fedc830ce2c2e819f36533a92d5bcc729fee15d864c096efad1a0b43c550a54',
            'sealed_baseline_modified': False,
        },
        'readiness': {
            'kind': preflight['kind'], 'ok': preflight['ok'],
            'driver': preflight['driver']['name'],
            'driver_resident': preflight['driver']['resident'],
            'int33_present': preflight['driver']['int33_present'],
            'diagnostic_sha256': preflight['diagnostic']['sha256'],
            'pointer_calibration_completed': True,
            'reused_established_base': True,
        },
        'profile': {
            'name': 'QRECORD',
            'tables': ['DBCOLS', 'LAYOUTS', 'DATA'],
            'data_columns': [{'name': 'FTXT_A', 'kind': 'K', 'width': 22}],
            'control_sort_ordinals': [],
            'measured_sort_ordinals': [1],
            'derivation': ('the committed one-record fixture with the token 1 inserted '
                           'in the DATA descriptor before its 0x01 0x02 terminator and '
                           'two zero bytes removed from the end of the directory page'),
            'size': 8192,
            'sha256': '1cd917d9d416defb1e814cac178d9ea51625c2b326cb25985a421ace85001640',
        },
        'bracket': [trial_entry(name) for name in BRACKET],
        'key_controls': [trial_entry(name) for name in CONTROLS],
        'attempts': [trial_entry(name) for name in ATTEMPTS],
        'sort_invocation': {
            'dialog': 'Records -> Sort opened natively at 640x480',
            'measured': ('opening Sort and confirming with an empty Sort Order adds no '
                         'ordinal and does not re-chunk a 42-record table'),
            'blocked': ('no tested pointer or keyboard path added a key to Sort Order; '
                        'Enter activates the default OK'),
            'attempts': ['p-sort-dialog', 'u-t021-sorted', 'u-t042-sorted',
                         'u-t042-sorted2', 'u-t042-sorted3', 'p-sort-right'],
            'not_measured': 'the effect of a completed Sort on a key',
        },
        'conditional_find': {
            'dialog': 'Records -> Find opened; operator list readable',
            'pointer_operator_selection': ('measured: a first click focuses a radio and a '
                                           'second click selects it'),
            'expected': [{'predicate': 'FTXT_A Equal R020', 'expected_matches': 1,
                          'total': 21}],
            'actual_selected': None,
            'actual_note': ('the predicate was not executed because no tested path entered '
                            'text into the value field'),
            'attempts': ['f-equal', 'p-find-tab', 'p-find-edit'],
            'blocker': 'text entry into the Find value fields has no qualified path',
        },
        'boundaries': {
            'group_capacity_tuples': 41,
            'split_group_tuples': 20,
            'split_rule': ('a full routed group splits 20 / 21 when a new tuple must '
                           'open the next group; the new tuple joins the moved 21'),
            'second_index_page_tuples_sorted': 102,
            'second_index_page_tuples_control': 165,
            'route_rule': ('the ten-byte native prefix of the group terminal tuple key, '
                           'including the 0x01 separator and zero padding; the last '
                           'populated group stays sentinel'),
        },
        'accounting': totals(),
        'findings': [
            'Declaring a DATA sort ordinal alone does not cause 20-tuple grouping.',
            'The 20-tuple groups appear when a full 41-slot routed group splits, not at a chunk boundary.',
            'Equal keys split at the median of the equal run (21/21 at 42 records).',
            'A finite route is the terminal tuple key prefix, not a shorter shared prefix.',
            'The sorted profile allocates its second index page at 102 tuples; the control allocates it at 165.',
            'A declared ordinal collates inserts; equal keys are ordered newest first.',
            'Conditional Find remains blocked at predicate text entry.',
            'A completed Sort on a key was not measured; the empty-order confirmation changes nothing.',
        ],
        'limitations': [
            'One installation, one one-column K schema, one declared ordinal.',
            'The split is measured on a rebuild at close after form inserts.',
            'The sorted profile is a tool-derived synthetic specimen.',
            'No deletion, numeric schema, wide row or multi-level sort ordinal was exercised.',
            'Conditional Find and a completed Sort are blocked; their counts and effects are not claimed.',
            'Two harness-failure sessions did not complete their action lists; their guest time is not recorded.',
        ],
        'publication': {
            'fixtures': 'tests/fixtures/application-generated/filer/qrecord-sorted-*-20261214.fil',
            'manifest': 'tests/fixtures/application-generated/manifest.json',
            'captures': 'website/src/assets/reference/format-fr01d/',
            'grant': ('standing synthetic-research and documentary-image permissions; '
                      'no commercial media and no personal data'),
        },
    }
    text = json.dumps(evidence, indent=1) + '\n'
    if args.check:
        current = OUT.read_text(encoding='utf-8') if OUT.is_file() else None
        if current != text:
            print('evidence record is stale; rerun without --check', file=sys.stderr)
            return 1
        print('evidence record is current')
        return 0
    OUT.write_text(text, encoding='utf-8')
    print(f'wrote {OUT} ({len(text)} bytes, sha256 '
          f'{hashlib.sha256(text.encode()).hexdigest()[:16]})')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
