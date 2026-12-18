"""FR-01F native Filer 3.05 selected-membership and comparison trials.

Reuses the qualified DIALOG-INPUT-001 visible session runner, guarded DOS copy
procedure, FR-01E qualified Records -> Find/Sort keyboard sequences and the
FR-01F fresh mouse-ready base built from the sealed DeskMate 3.05 baseline.
Every trial clones that base, mounts a tool-built or committed candidate on a
virtual floppy, proves guest diagnostic and mouse readiness, runs one visible
keyboard-only action list, stops the guest, extracts DESKMATE/QRECORD.FIL and
writes a stable per-trial JSON record beside the attempt receipt.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import os
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# Only a direct script run bootstraps the checkout. Importing this harness as a
# module (as the portable tests do) must not move the package origin or leak
# the checkout onto the shared sys.path.
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT / 'src'))
    sys.path.insert(0, str(ROOT / 'tools'))
    sys.path.insert(0, str(ROOT / 'tools' / 'experimental'))

import dos_copy  # noqa: E402
import candidates  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    'fr01f_dialog_session',
    ROOT / 'experiments' / 'dialog-input-001' / 'session.py')
session = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(session)

from deskmate_formats.lab import resources as lab_resources  # noqa: E402

CAMPAIGN = 'format-fr01f-filer-selected-records'
PRIVATE = Path('C:/DeskMateLab/private-evidence/fr01f-filer-selected-records')
FR01E_PRIVATE = Path('C:/DeskMateLab/private-evidence/fr01e-filer-index-reconstruction')
MACHINES = session.MACHINES
WORK_ROOT = MACHINES / 'fr01f-local'
BASE = WORK_ROOT / 'fr01f-mouse-base'
PORT = int(os.environ.get('DESKMATE_FR01F_PORT', '8899'))
TOKEN = PRIVATE / 'token.txt'
FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated' / 'filer'
EXAMPLE = ROOT / 'tests' / 'fixtures' / 'example-derived' / 'filer'

session.PRIVATE = PRIVATE
session.WORK_ROOT = WORK_ROOT
session.BASE = BASE
session.CAMPAIGN = CAMPAIGN
session.PORT = PORT
session.TOKEN = TOKEN


def _reserve(machine, attempt, evidence, ttl=1800):
    token = TOKEN.read_text(encoding='utf-8').strip()
    with lab_resources.open_registry(None) as registry:
        reservation = registry.reserve(
            CAMPAIGN, session.CONTROLLER, token,
            instances=[{'name': 'dialog', 'machine': str(machine),
                        'port': PORT, 'disk': None,
                        'evidence': str(evidence)}],
            kind='instances',
            purpose='FR-01F Filer selected-record membership and comparison semantics',
            ttl_seconds=ttl)
        return reservation.id


session.reserve = _reserve

ENTER, ESC, TAB, SPACE = session.ENTER, session.ESC, session.TAB, session.SPACE
UP, DOWN, LEFT, RIGHT = session.UP, session.DOWN, session.LEFT, session.RIGHT
CTRL = session.CTRL
F1, F2, F3, F4, F5 = session.F1, session.F2, session.F3, session.F4, session.F5
CTRL_E = session.CTRL_E
CTRL_FIRST, CTRL_NEXT, CTRL_PREVIOUS, CTRL_LAST = 0x21, 0x31, 0x19, 0x26
CTRL_DELETE = 0x20
END, BACKSPACE = 0x14f, 0x0e

OPERATOR_UP = {'from_to': 1, 'ge': 2, 'le': 3, 'ne': 4, 'eq': 5}


def boot_and_open():
    return [
        ('step', 22000), ('type', 'VER\n'), ('step', 600), ('shot', 'dos'),
        ('floppy', 0, None), ('step', 600),
    ] + dos_copy.replace_actions(
        r'A:\QRECORD.FIL', r'C:\DESKMATE\QRECORD.FIL',
        tag='BOOT', shot='copied') + [
        ('type', 'CD \\DESKMATE\n'), ('step', 300),
        ('type', 'MDIAG\n'), ('step', 900),
        ('mousecheck', 'session-preflight'),
        ('type', 'DESK FILER\n'), ('step', 6000),
        ('type', 'QRECORD.FIL'), ('step', 300), ('tap', DOWN),
        ('step', 200), ('tap', ENTER), ('step', 2200), ('shot', 'opened'),
    ]


def open_find():
    return [('tap', F4), ('step', 300)] + [('tap', DOWN)] * 8 + [
        ('step', 250), ('tap', ENTER), ('step', 1500), ('shot', 'find-dialog')]


def predicate_actions(field_index, operator, value=None, value2=None,
                      *, value_delay=600, raw_values=False):
    """Build the qualified keyboard-only Find predicate.

    ``raw_values`` permits typing characters that a field mask may reject; it
    only changes pacing/labels, not the delivered keys.
    """
    actions = [('tap', DOWN), ('step', 300)] + \
        [('tap', DOWN), ('step', 180)] * (field_index - 1)
    actions += [
        ('step', 300), ('shot', 'field-selected'),
        ('tap', TAB), ('step', 400), ('shot', 'operator-focus'),
    ]
    actions += [('tap', UP), ('step', 200)] * OPERATOR_UP[operator]
    actions += [
        ('step', 250), ('tap', SPACE), ('step', 400),
        ('shot', 'operator-selected'),
        ('tap', TAB), ('step', 400), ('shot', 'value-focus'),
    ]
    if value is not None:
        actions += [('type', value), ('step', value_delay), ('shot', 'value-typed')]
    if value2 is not None:
        actions += [
            ('tap', TAB), ('step', 400), ('shot', 'value2-focus'),
            ('type', value2), ('step', value_delay), ('shot', 'value2-typed'),
        ]
    actions += [('step', 200), ('shot', 'predicate')]
    return actions


def count_actions():
    return [
        ('tap', F4), ('step', 350),
    ] + [('tap', DOWN), ('step', 160)] * 10 + [
        ('step', 300), ('shot', 'count-menu'),
        ('tap', ENTER), ('step', 1700), ('shot', 'count'),
        ('tap', ENTER), ('step', 700),
    ]


def navigate(key, label=None, *, delay=600):
    actions = [('mod', CTRL, key), ('step', delay)]
    if label:
        actions.append(('shot', label))
    return actions


def close_and_save():
    return [('tap', ESC), ('step', 2500), ('shot', 'saved')]


def open_sort():
    return [('tap', F4), ('step', 300)] + [('tap', DOWN)] * 9 + [
        ('step', 250), ('tap', ENTER), ('step', 1500), ('shot', 'sort-dialog')]


def clear_sort_order():
    return [('tap', TAB), ('step', 250)] * 3 + [
        ('tap', ENTER), ('step', 800), ('shot', 'cleared')]


def add_sort_key(field_index):
    return [('tap', DOWN), ('step', 280), ('shot', 'field-selected')] + \
        [('tap', DOWN), ('step', 200)] * (field_index - 1) + [
        ('tap', TAB), ('step', 280), ('tap', ENTER), ('step', 750),
        ('shot', 'key-added')]


def finish_sort():
    return [
        ('tap', TAB), ('step', 250), ('tap', TAB), ('step', 250),
        ('shot', 'ok-focus'),
        ('tap', SPACE), ('step', 2600), ('shot', 'sorted'),
    ]


def add_carmaint_rows(rows):
    """Add CARMAINT rows through Ctrl+E in the qualified form field order."""
    actions = []
    for index, row in enumerate(rows):
        actions += [('mod', CTRL, CTRL_E), ('step', 800)]
        for field, value in enumerate(row):
            if field:
                actions += [('tap', TAB), ('step', 220)]
            if value:
                actions += [('type', value), ('step', 280)]
        actions += [('step', 150), ('shot', f'add-row-{index:02d}')]
    actions += [('tap', ESC), ('step', 2200), ('shot', 'rows-added')]
    actions += close_and_save()
    return actions


def add_qrecord_rows(values):
    actions = []
    for index, value in enumerate(values):
        actions += [
            ('mod', CTRL, CTRL_E), ('step', 800),
            ('type', value), ('step', 450), ('shot', f'add-row-{index:02d}'),
        ]
    actions += [('tap', ESC), ('step', 2500), ('shot', 'rows-added')]
    actions += close_and_save()
    return actions


def candidate_for(spec):
    kind, value = spec['candidate']
    if kind == 'fixture':
        return (FIXTURES / value).read_bytes()
    if kind == 'example':
        return (EXAMPLE / value).read_bytes()
    if kind == 'build':
        return candidates.BUILDERS[value]()
    if kind == 'saved':
        return (PRIVATE / 'native' / 'saved' / value / 'QRECORD.FIL').read_bytes()
    if kind == 'fr01e_saved':
        return (FR01E_PRIVATE / 'native' / 'saved' / value / 'QRECORD.FIL').read_bytes()
    raise ValueError(f'unknown candidate kind {kind!r}')


def find_actions(spec):
    actions = boot_and_open() + open_find() + predicate_actions(
        spec.get('field_index', 1), spec['operator'],
        spec.get('value'), spec.get('value2'))
    actions += [('tap', ENTER), ('step', 3300), ('shot', 'find-result')]
    if spec.get('count', True):
        actions += count_actions()
    if spec.get('navigation') == 'membership':
        actions += navigate(CTRL_FIRST, 'nav-first', delay=700)
        for index in range(1, spec.get('next_steps', 9) + 1):
            actions += navigate(CTRL_NEXT, f'nav-next-{index:02d}')
        for index in range(1, spec.get('prev_steps', 4) + 1):
            actions += navigate(CTRL_PREVIOUS, f'nav-prev-{index:02d}')
        actions += navigate(CTRL_LAST, 'nav-last', delay=700)
        actions += navigate(CTRL_NEXT, 'nav-next-after-last', delay=700)
        actions += navigate(CTRL_PREVIOUS, 'nav-prev-after-last', delay=700)
    if spec.get('navigation') == 'membership-backward':
        # Explicit lower-bound evidence: Ctrl+First then Ctrl+Previous, then the
        # complete backward traversal from Ctrl+Last with extra Previous steps
        # beyond the first selected record.
        actions += navigate(CTRL_FIRST, 'nav-first', delay=700)
        actions += navigate(CTRL_PREVIOUS, 'nav-prev-after-first', delay=700)
        actions += navigate(CTRL_LAST, 'nav-last', delay=700)
        for index in range(1, spec.get('backward_steps', 10) + 1):
            actions += navigate(CTRL_PREVIOUS, f'nav-back-{index:02d}')
    if spec.get('after_find') == 'reopen':
        actions += open_find() + [('shot', 'reopened-find')]
    actions += close_and_save()
    return actions


def trial_actions(spec):
    kind = spec['kind']
    if kind == 'find':
        return find_actions(spec)
    if kind == 'add-carmaint':
        return boot_and_open() + add_carmaint_rows(spec['rows'])
    if kind == 'add-qrecord':
        return boot_and_open() + add_qrecord_rows(spec['rows'])
    if kind == 'sort':
        return boot_and_open() + open_sort() + clear_sort_order() + \
            add_sort_key(spec.get('field_index', 1)) + finish_sort() + \
            [('tap', ESC), ('step', 2500), ('shot', 'saved')]
    if kind == 'sort-clear':
        return boot_and_open() + open_sort() + clear_sort_order() + [
            ('tap', TAB), ('step', 250), ('tap', TAB), ('step', 250),
            ('shot', 'ok-focus'),
            ('tap', SPACE), ('step', 2600), ('shot', 'cleared-applied'),
        ] + close_and_save()
    if kind == 'probe':
        return boot_and_open() + PROBE_ACTIONS[spec['probe']]()
    raise ValueError(f'unknown trial kind {kind!r}')


TRIALS = {
    'membership-pilot': {
        'kind': 'find', 'candidate': ('build', 'membership-16'),
        'field_index': 1, 'operator': 'ge', 'value': 'T09',
        'navigation': 'membership', 'next_steps': 10, 'prev_steps': 4,
    },
}

#: Native Add form field order: Car, Date, Serviced by, Next Scheduled,
#: Mileage, Cost, Comments. The three existing rows keep blanks in Date,
#: Next Scheduled, Mileage, Cost and Comments.
FR01F_CARMAINT_ROWS = (
    ('R01', '01012026', 'alpha', '0', '0', '0', 'ONE'),
    ('R02', '01022026', 'ALPHA', '2', '2', '2', 'TWO'),
    ('R03', '11052026', 'Alpha', '9', '9', '9', 'THREE'),
    ('R04', '12312026', 'aLPHA', '10', '10', '10', 'FOUR'),
    ('R05', '01012027', 'beta', '20', '20', '20', 'FIVE'),
    ('R06', '02032027', 'BETA', '100', '100', '100', 'SIX'),
    ('R07', '12312027', 'Beta', '200', '200', '200', 'SEVEN'),
    ('R08', '01022027', 'aardvark', '1000', '1000', '1000', 'EIGHT'),
    ('R09', '05062027', 'ZOO', '5', '5', '5', 'NINE'),
    ('R10', '01012028', 'zz', '11', '11', '11', 'TEN'),
)
TRIALS['build-carmaint-fr01f'] = {
    'kind': 'add-carmaint',
    'candidate': ('example', 'carmaint-three-row-20261129.fil'),
    'rows': FR01F_CARMAINT_ROWS,
}
TRIALS['membership-sort'] = {
    'kind': 'sort', 'candidate': ('build', 'membership-16'),
    'field_index': 1,
}
TRIALS['membership-sorted-find'] = {
    'kind': 'find', 'candidate': ('saved', 'membership-sort'),
    'field_index': 1, 'operator': 'ge', 'value': 'T09',
    'navigation': 'membership', 'next_steps': 10, 'prev_steps': 4,
}
TRIALS['membership-backward-unsorted'] = {
    'kind': 'find', 'candidate': ('build', 'membership-16'),
    'field_index': 1, 'operator': 'ge', 'value': 'T09',
    'navigation': 'membership-backward', 'backward_steps': 10,
}
TRIALS['membership-backward-sorted'] = {
    'kind': 'find', 'candidate': ('saved', 'membership-sort'),
    'field_index': 1, 'operator': 'ge', 'value': 'T09',
    'navigation': 'membership-backward', 'backward_steps': 10,
}
TRIALS['sort-prefix-long'] = {
    'kind': 'sort', 'candidate': ('build', 'prefix-long-42'),
    'field_index': 1,
}
TRIALS['sort-prefix-long-split'] = {
    'kind': 'sort', 'candidate': ('build', 'prefix-long-split-42'),
    'field_index': 1,
}
TRIALS['ids-230-add10'] = {
    'kind': 'add-qrecord', 'candidate': ('build', 'total-230'),
    'rows': tuple(f'N{index:02d}' for index in range(1, 11)),
}

CARMAINT = ('saved', 'build-carmaint-fr01f')


def _find(field_index, operator, value=None, value2=None, **extra):
    spec = {
        'kind': 'find', 'candidate': CARMAINT,
        'field_index': field_index, 'operator': operator,
        'value': value, 'value2': value2,
        'navigation': 'membership', 'next_steps': extra.pop('next_steps', 13),
        'prev_steps': extra.pop('prev_steps', 2),
    }
    spec.update(extra)
    return spec


TRIALS.update({
    # Text comparisons on Serviced by: (all 13 rows populated).
    'cmp-text-eq': _find(3, 'eq', 'ALPHA'),
    'cmp-text-ne': _find(3, 'ne', 'ALPHA'),
    'cmp-text-le': _find(3, 'le', 'beta'),
    'cmp-text-ge': _find(3, 'ge', 'beta'),
    'cmp-text-range': _find(3, 'from_to', 'alpha', 'beta'),
    # Comments: three existing rows have blank Comments.
    'cmp-comments-ne': _find(7, 'ne', 'ONE'),
    'cmp-comments-ge': _find(7, 'ge', 'A'),
    # Mileage numeric-looking masked Value across all operators.
    'cmp-mileage-eq': _find(5, 'eq', '10'),
    'cmp-mileage-ne': _find(5, 'ne', '10'),
    'cmp-mileage-le': _find(5, 'le', '20'),
    'cmp-mileage-ge': _find(5, 'ge', '10'),
    'cmp-mileage-range': _find(5, 'from_to', '10', '20'),
    # Cost and Next Scheduled: masked currency and kind N controls.
    'cmp-cost-ge': _find(6, 'ge', '10'),
    'cmp-cost-range': _find(6, 'from_to', '10', '20'),
    'cmp-next-ge': _find(4, 'ge', '10'),
    'cmp-next-range': _find(4, 'from_to', '10', '20'),
    # Date field: masked MM/DD/YYYY display, cross-year controls.
    'cmp-date-eq': _find(2, 'eq', '01022026'),
    'cmp-date-ne': _find(2, 'ne', '01022026'),
    'cmp-date-le': _find(2, 'le', '01022026'),
    'cmp-date-ge': _find(2, 'ge', '01012027'),
    'cmp-date-range': _find(2, 'from_to', '01012027', '12312027'),
    'cmp-date-equal-range': _find(2, 'from_to', '01022026', '01022026'),
    # Interaction probes.
    'probe-tab-from-to': {
        'kind': 'probe', 'candidate': CARMAINT, 'probe': 'tab-from-to',
    },
    'probe-tab-ge': {
        'kind': 'probe', 'candidate': CARMAINT, 'probe': 'tab-ge',
    },
    'probe-none-enter': {
        'kind': 'probe', 'candidate': CARMAINT, 'probe': 'none-enter',
    },
    'probe-from-blank-second': {
        'kind': 'probe', 'candidate': CARMAINT, 'probe': 'from-blank-second',
    },
    'probe-mileage-letters': {
        'kind': 'probe', 'candidate': CARMAINT, 'probe': 'mileage-letters',
    },
    'probe-next-letters': {
        'kind': 'probe', 'candidate': CARMAINT, 'probe': 'next-letters',
    },
})


def _probe_tab_from_to():
    return open_find() + [
        ('tap', DOWN), ('step', 300),
        ('tap', TAB), ('step', 350),
        ('tap', UP), ('step', 220), ('tap', SPACE), ('step', 350),
        ('shot', 'from-selected'),
        ('tap', TAB), ('step', 350), ('shot', 'value1-focus'),
        ('type', 'R01'), ('step', 500), ('shot', 'value1-typed'),
        ('tap', TAB), ('step', 350), ('shot', 'value2-focus'),
        ('type', 'R10'), ('step', 500), ('shot', 'value2-typed'),
        ('tap', TAB), ('step', 350), ('shot', 'after-value2-tab'),
        ('tap', TAB), ('step', 350), ('shot', 'after-second-tab'),
    ]


def _probe_tab_ge():
    return open_find() + [
        ('tap', DOWN), ('step', 300),
        ('tap', TAB), ('step', 350),
        ('tap', UP), ('step', 220), ('tap', UP), ('step', 220),
        ('tap', SPACE), ('step', 350), ('shot', 'ge-selected'),
        ('tap', TAB), ('step', 350), ('shot', 'value1-focus'),
        ('tap', TAB), ('step', 350), ('shot', 'after-value1-tab'),
        ('tap', TAB), ('step', 350), ('shot', 'after-second-tab'),
    ]


def _probe_none_enter():
    return open_find() + [
        ('tap', DOWN), ('step', 300), ('shot', 'field-selected'),
        ('tap', TAB), ('step', 350), ('shot', 'operator-focus'),
        ('tap', ENTER), ('step', 1200), ('shot', 'after-enter-none'),
    ]


def _probe_from_blank_second():
    return open_find() + [
        ('tap', DOWN), ('step', 300),
        ('tap', TAB), ('step', 350),
        ('tap', UP), ('step', 220), ('tap', SPACE), ('step', 350),
        ('tap', TAB), ('step', 350),
        ('type', 'R01'), ('step', 500),
        ('tap', TAB), ('step', 350), ('shot', 'value2-focus'),
        ('tap', ENTER), ('step', 1200), ('shot', 'after-enter-blank2'),
    ]


def _probe_mileage_letters():
    return open_find() + [
        ('tap', DOWN), ('step', 250),
    ] + [('tap', DOWN), ('step', 180)] * 4 + [
        ('tap', TAB), ('step', 350),
        ('tap', UP), ('step', 220), ('tap', UP), ('step', 220),
        ('tap', SPACE), ('step', 350),
        ('tap', TAB), ('step', 350), ('shot', 'value-focus'),
        ('type', 'AB'), ('step', 700), ('shot', 'letters-typed'),
        ('tap', ENTER), ('step', 1400), ('shot', 'after-enter'),
    ]


def _probe_next_letters():
    return open_find() + [
        ('tap', DOWN), ('step', 250),
    ] + [('tap', DOWN), ('step', 180)] * 3 + [
        ('tap', TAB), ('step', 350),
        ('tap', UP), ('step', 220), ('tap', UP), ('step', 220),
        ('tap', SPACE), ('step', 350),
        ('tap', TAB), ('step', 350), ('shot', 'value-focus'),
        ('type', 'AB12'), ('step', 700), ('shot', 'letters-typed'),
        ('tap', ENTER), ('step', 1600), ('shot', 'after-enter'),
    ]


PROBE_ACTIONS = {
    'tab-from-to': _probe_tab_from_to,
    'tab-ge': _probe_tab_ge,
    'none-enter': _probe_none_enter,
    'from-blank-second': _probe_from_blank_second,
    'mileage-letters': _probe_mileage_letters,
    'next-letters': _probe_next_letters,
}


def run(name, *, spec_override=None):
    spec = spec_override or TRIALS[name]
    output_dir = PRIVATE / 'native' / 'trials'
    output_dir.mkdir(parents=True, exist_ok=True)
    stable = output_dir / f'{name}.json'
    if stable.exists():
        raise SystemExit(f'trial {name!r} already ran; refusing to overwrite {stable}')
    data = candidate_for(spec)
    actions = trial_actions(spec)
    receipt = session.run(
        name, actions, candidates={'QRECORD.FIL': data},
        extract_saved=True, headless=False)
    saved = receipt.get('saved') or {}
    if not saved.get('path'):
        raise RuntimeError(f'{name}: no saved QRECORD.FIL extracted')
    saved_path = Path(saved['path'])
    saved_bytes = saved_path.read_bytes()
    if hashlib.sha256(saved_bytes).hexdigest() != saved.get('sha256'):
        raise RuntimeError(f'{name}: extracted bytes do not match receipt digest')
    target_dir = PRIVATE / 'native' / 'saved' / name
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / 'QRECORD.FIL'
    target.write_bytes(saved_bytes)
    stable_payload = {
        'trial': name,
        'kind': spec['kind'],
        'spec': spec,
        'candidate': spec['candidate'],
        'candidate_sha256': hashlib.sha256(data).hexdigest(),
        'candidate_size': len(data),
        'attempt': receipt['attempt'],
        'receipt': receipt['receipt_path'],
        'shots_dir': receipt.get('shots_dir'),
        'reservation': receipt.get('reservation'),
        'ownership': receipt.get('ownership'),
        'emulated_guest_ms': receipt.get('emulated_guest_ms'),
        'saved': {
            'path': str(target),
            'size': len(saved_bytes),
            'sha256': hashlib.sha256(saved_bytes).hexdigest(),
            'equal_to_candidate': saved_bytes == data,
        },
        'structure_error': receipt.get('structure_error'),
    }
    stable.write_text(json.dumps(stable_payload, indent=1), encoding='utf-8')
    summary = {
        key: stable_payload[key]
        for key in ('trial', 'candidate', 'candidate_sha256', 'saved',
                    'emulated_guest_ms', 'reservation', 'shots_dir')
    }
    summary['structure_error'] = stable_payload['structure_error']
    print(json.dumps(summary, indent=1))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial', nargs='?')
    parser.add_argument('--list', action='store_true')
    args = parser.parse_args(argv)
    if args.list:
        for name, spec in TRIALS.items():
            print(name, spec)
        return 0
    if not args.trial:
        parser.error('trial name required')
    if args.trial not in TRIALS:
        parser.error(f'unknown trial {args.trial!r}')
    return run(args.trial)


if __name__ == '__main__':
    raise SystemExit(main())
