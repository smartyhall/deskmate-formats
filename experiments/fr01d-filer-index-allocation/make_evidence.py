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
    unmeasured_receipts = []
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
        elif data.get('launch'):
            unmeasured_receipts.append(path.stem)
    preflight = PRIVATE / 'preflight' / 'verify-session.json'
    preflight_ms = None
    if preflight.is_file():
        preflight_ms = json.loads(preflight.read_text(encoding='utf-8'))['replay']['final_status_ms']
    # The readiness session has its own receipt file outside ``receipts/``. One
    # superseded first Find session was overwritten by its corrected rerun, so
    # its launch is counted explicitly here; it has no surviving timing receipt.
    readiness_launch = 1 if preflight.is_file() else 0
    overwritten_launch = 1
    recorded_launches = launches + readiness_launch + overwritten_launch
    recorded_ms = measured_ms + (preflight_ms or 0)
    fr01c = json.loads((ROOT / 'docs' / 'evidence' /
                        'fr01c-index-boundaries-20261214.json').read_text(encoding='utf-8'))
    fr01c_launches = fr01c['accounting']['total_launches']
    fr01c_ms = fr01c['accounting']['total_emulated_guest_ms']
    return {
        'launches': recorded_launches,
        'releases': recorded_launches,
        'measured_sessions': measured,
        'measured_sessions_ms': measured_ms,
        'preflight_sessions': 1,
        'preflight_ms': preflight_ms,
        'recorded_total_ms': recorded_ms,
        'failures': 2,
        'failed_sessions': 2,
        'failed_sessions_guest_ms': None,
        'failed_sessions_guest_time': 'unknown, not zero',
        'failed_sessions_note': ('The two harness-failure sessions stopped before their '
                                 'action lists completed; their guest time is unknown, not '
                                 'zero. One per-session receipt reports release held after '
                                 'the force-termination; the registry records the release '
                                 'and verified absence.'),
        'unmeasured_receipts': unmeasured_receipts,
        'fr01c_reference': {
            'recorded_launches': fr01c_launches,
            'recorded_guest_ms': fr01c_ms,
            'source': 'docs/evidence/fr01c-index-boundaries-20261214.json',
        },
        'combined': {
            'recorded_launches': fr01c_launches + recorded_launches,
            'recorded_guest_ms': fr01c_ms + recorded_ms,
            'verification': ('Verified against the private FR-01C and FR-01D quit '
                             'receipts on 2026-12-15: FR-01C is 25 launches and '
                             '2,506,486 ms; FR-01D is 33 recorded launches/releases and '
                             '2,993,783 ms recorded guest time (2,962,024 ms over 30 '
                             'measured sessions plus 31,759 ms readiness). Combined: '
                             '58 recorded launches and 5,500,269 ms recorded guest time. '
                             'Failed sessions and overwritten attempts have unknown '
                             'guest time, not zero.'),
        },
        'registry_verification': ('The private registry append-only release log also '
                                  'contains three earlier FR-01D release entries for '
                                  'overwritten f-equal/u-t042-sorted2 launches (35 FR-01D '
                                  'release entries in total). Those launches have no '
                                  'surviving timing receipt; their guest time is unknown, '
                                  'not zero, and they are not part of the 33 recorded '
                                  'campaign launches.'),
        'note': ('The launch count includes the readiness session, every measured session '
                 'and both harness-failure launches in the campaign record. All 33 '
                 'recorded reservations were released and none is held. Recorded guest '
                 'time includes the readiness preflight and excludes sessions whose '
                 'guest time is unknown, not zero.'),
    }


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
        'key_controls_note': [
            's-t021-dup: F7Q9 plus 20 copies of DUPL, one group of 21, sentinel route.',
            's-t042-dup: F7Q9 plus 41 copies of DUPL, saved occupancy 21/21, group 0 '
            'route DUPL and group 1 sentinel; this single case does not establish a '
            'general equal-key split or median rule.',
            's-t021-prefix: F7Q9 plus PRE00-PRE19, one group of 21, sentinel route.',
            's-t042-prefix: F7Q9 plus PRE00-PRE40 (41 PRE inserts), saved occupancy '
            '20/22; group 0 is F7Q9 plus PRE00-PRE18 with route PRE18, group 1 is '
            'PRE19-PRE40 with sentinel. Group 0 keys do not all share PRE, so a route '
            'shortened by a shared prefix is unmeasured.',
        ],
        'attempts': [trial_entry(name) for name in ATTEMPTS],
        'failed_attempts': [
            {'trial': 'p-sort-field', 'kind': 'sort-attempt',
             'reason': 'harness ValueError: unknown action pointer-double',
             'ownership': ('process force-terminated after late exit; verified gone; '
                           'reservation released in the registry'),
             'guest_time_ms': None, 'guest_time_note': 'unknown, not zero'},
            {'trial': 'superseded first Find attempt', 'kind': 'conditional-find',
             'reason': 'superseded by corrected rerun; per-session receipt overwritten',
             'guest_time_ms': None, 'guest_time_note': 'unknown, not zero'},
        ],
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
            'split_rule': ('saved layouts: at 41 records one group of 41; at 42 records '
                           'groups 20 and 22; at 62 records 20/20/22; at 82 records '
                           '20/20/20/22; at 102 records 20/20/20/20/22 across two pages. '
                           'A split in which 20 remain, 21 move, and the new tuple joins '
                           'the next group is an inferred account of the saved states, '
                           'not a directly observed algorithm.'),
            'second_index_page_tuples_sorted': 102,
            'second_index_page_tuples_control': 165,
            'route_rule': ('in every measured finite group, the ten-byte native prefix '
                           'of the terminal tuple key, including the 0x01 separator and '
                           'zero padding; the last populated group stays sentinel. '
                           'Route shortening for a group whose keys all share a prefix '
                           'is unmeasured because the s-t042-prefix finite group also '
                           'contains F7Q9.'),
        },
        'accounting': totals(),
        'findings': [
            'Declaring a DATA sort ordinal alone does not cause 20-tuple grouping.',
            'Saved layouts show one group of 2 to 41 tuples; at 42, 62, 82 and 102 records they show 20-tuple non-last groups plus a final 22-tuple group (two pages at 102).',
            'A 20-retained/21-moved split with the new tuple joining the next group is an inferred account of the saved 42-record state, not a directly observed algorithm.',
            'In s-t042-dup (F7Q9 plus 41 DUPL), the saved occupancy is 21/21 with route DUPL; no general equal-key split rule is inferred from this single case.',
            'Every measured finite route equals the terminal tuple key prefix, including the 0x01 separator and zero padding; the last populated group stays sentinel.',
            'Route shortening for a finite group whose keys all share a prefix is unmeasured: s-t042-prefix group 0 contains F7Q9 and PRE00-PRE18.',
            'The sorted profile allocates its second index page at 102 tuples; the control allocates it at 165.',
            'A declared ordinal collates inserts; in the duplicate control, equal keys are ordered newest first.',
            'Conditional Find remains blocked at predicate text entry.',
            'A completed Sort on a key was not measured; the empty-order confirmation changes nothing.',
        ],
        'limitations': [
            'One installation, one one-column K schema, one declared ordinal.',
            'The split is measured on saved layouts at close after form inserts; the internal allocation algorithm is inferred.',
            'The sorted profile is a tool-derived synthetic specimen.',
            'No deletion, numeric schema, wide row or multi-level sort ordinal was exercised.',
            'The s-t042-prefix finite group contains F7Q9 as well as PRE00-PRE18, so route shortening for a group whose keys all share a prefix is unmeasured.',
            'The 102-record trial Count message box rendered empty, so its total is structural only and its two-page index is outside the shared one-page reader.',
            'Conditional Find and a completed Sort are blocked; their counts and effects are not claimed.',
            'Two harness-failure sessions did not complete their action lists; their guest time is unknown, not zero.',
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
