"""FR-01E native Filer 3.05 index reconstruction and Find-semantics trials.

The harness reuses the qualified DIALOG-INPUT-001 visible session runner and
its guarded DOS copy procedure. Each trial clones the already-qualified
FR-01D mouse-ready base into the FR-01E machine tree, delivers one tool-built
or committed candidate through a virtual floppy, proves the guest diagnostic
and mouse readiness, runs a keyboard-only action list, stops the guest, and
extracts the saved DESKMATE/QRECORD.FIL byte for byte.

The campaign repeats no interaction qualification: keyboard Records -> Find and
Records -> Sort sequences are the ones qualified in DIALOG-INPUT-001.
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
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools' / 'experimental'))

import dos_copy  # noqa: E402
import candidates  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    'fr01e_dialog_session',
    ROOT / 'experiments' / 'dialog-input-001' / 'session.py')
session = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(session)

from deskmate_formats.lab import resources as lab_resources  # noqa: E402

CAMPAIGN = 'format-fr01e-filer-index-reconstruction'
PRIVATE = Path('C:/DeskMateLab/private-evidence/fr01e-filer-index-reconstruction')
MACHINES = session.MACHINES
WORK_ROOT = MACHINES / 'fr01e-local'
BASE = MACHINES / 'fr01d-local' / 'fr01d-mouse-base'
PORT = 8810
TOKEN = PRIVATE / 'token.txt'
FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated' / 'filer'
EXAMPLE = ROOT / 'tests' / 'fixtures' / 'example-derived' / 'filer'

# Point the shared session runner at this campaign's isolated paths.
session.PRIVATE = PRIVATE
session.WORK_ROOT = WORK_ROOT
session.BASE = BASE
session.CAMPAIGN = CAMPAIGN
session.PORT = PORT
session.TOKEN = TOKEN

# Reuse the session runner but make the reservation purpose truthful.
def _reserve(machine, attempt, evidence, ttl=1800):
    token = TOKEN.read_text(encoding='utf-8').strip()
    with lab_resources.open_registry(None) as registry:
        reservation = registry.reserve(
            CAMPAIGN, session.CONTROLLER, token,
            instances=[{'name': 'dialog', 'machine': str(machine),
                        'port': PORT, 'disk': None,
                        'evidence': str(evidence)}],
            kind='instances',
            purpose='FR-01E native index reconstruction, lifecycle and Find semantics',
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


def open_sort():
    return [('tap', F4), ('step', 300)] + [('tap', DOWN)] * 9 + [
        ('step', 250), ('tap', ENTER), ('step', 1500), ('shot', 'sort-dialog')]


def clear_sort_order():
    return [
        ('tap', TAB), ('step', 250),
        ('tap', TAB), ('step', 250),
        ('tap', TAB), ('step', 250),
        ('tap', ENTER), ('step', 800), ('shot', 'cleared'),
    ]


def add_sort_key(field_index):
    """Select the field (1-based in the dialog Fields list) and add it."""
    return [('tap', DOWN), ('step', 280), ('shot', 'field-selected')] + \
        [('tap', DOWN), ('step', 200)] * (field_index - 1) + [
        ('tap', TAB), ('step', 280), ('tap', ENTER), ('step', 750),
        ('shot', 'key-added'),
    ]


def finish_sort():
    return [
        ('tap', TAB), ('step', 250), ('tap', TAB), ('step', 250),
        ('shot', 'ok-focus'),
        ('tap', SPACE), ('step', 2600), ('shot', 'sorted'),
    ]


def sort_actions(field_index=1, *, clear=True):
    actions = boot_and_open() + open_sort()
    if clear:
        actions += clear_sort_order()
    actions += add_sort_key(field_index) + finish_sort()
    actions += [('tap', ESC), ('step', 2500), ('shot', 'saved')]
    return actions


def clear_order_only_actions():
    """Clear an existing Sort Order and confirm without adding a field."""
    return boot_and_open() + open_sort() + clear_sort_order() + [
        ('tap', TAB), ('step', 250), ('shot', 'after-tab1'),
        ('tap', TAB), ('step', 250), ('shot', 'after-tab2'),
        ('tap', SPACE), ('step', 2500), ('shot', 'cleared-applied'),
        ('tap', ESC), ('step', 2500), ('shot', 'saved'),
    ]


def open_find():
    return [('tap', F4), ('step', 300)] + [('tap', DOWN)] * 8 + [
        ('step', 250), ('tap', ENTER), ('step', 1500), ('shot', 'find-dialog')]


def predicate_actions(field_index, operator, value=None, value2=None):
    """Build the qualified keyboard-only Find predicate."""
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
        actions += [('type', value), ('step', 600)]
    if value2 is not None:
        actions += [
            ('tap', TAB), ('step', 400), ('shot', 'value2-focus'),
            ('type', value2), ('step', 600),
        ]
    actions += [('step', 200), ('shot', 'predicate')]
    return actions


def execute_and_count():
    return [
        ('tap', ENTER), ('step', 3300), ('shot', 'find-result'),
        ('tap', F4), ('step', 350),
    ] + [('tap', DOWN), ('step', 160)] * 10 + [
        ('step', 300), ('shot', 'count-menu'),
        ('tap', ENTER), ('step', 1700), ('shot', 'count'),
        ('tap', ENTER), ('step', 700),
    ]


def close_and_save():
    return [('tap', ESC), ('step', 2500), ('shot', 'saved')]


def find_actions(field_index, operator, value=None, value2=None, *,
                 count=True, after_find=None):
    actions = boot_and_open() + open_find() + \
        predicate_actions(field_index, operator, value, value2)
    actions += [('tap', ENTER), ('step', 3300), ('shot', 'find-result')]
    if count:
        # The predicate already executed above; count uses the current selection.
        actions += [
            ('tap', F4), ('step', 350),
        ] + [('tap', DOWN), ('step', 160)] * 10 + [
            ('step', 300), ('shot', 'count-menu'),
            ('tap', ENTER), ('step', 1700), ('shot', 'count'),
            ('tap', ENTER), ('step', 700),
        ]
    if after_find:
        actions += after_find
    actions += close_and_save()
    return actions


def navigate(key):
    return [('mod', CTRL, key), ('step', 500)]


def add_record(value):
    return [
        ('mod', CTRL, CTRL_E), ('step', 700),
        ('type', value), ('step', 450), ('shot', 'record-entered'),
    ]


def delete_current_record():
    return [
        ('mod', CTRL, CTRL_DELETE), ('step', 800), ('shot', 'delete-confirm'),
        ('tap', ENTER), ('step', 1300), ('shot', 'record-deleted'),
    ]


def edit_field(old_length, value):
    return [
        ('tap', END), ('step', 250),
    ] + [('tap', BACKSPACE), ('step', 90)] * old_length + [
        ('step', 250), ('type', value), ('step', 500), ('shot', 'field-edited'),
    ]


def add_carmaint_rows(rows):
    """Add CARMAINT records through Ctrl+E and its dialog field order.

    The qualified DIALOG-INPUT-001 probe established the field order used in
    the Add form: Car, Date, Serviced by, Next Scheduled, Mileage, Cost,
    Comments. Each row is a tuple of seven values (blank fields use '').
    """
    actions = []
    for row in rows:
        actions += [('mod', CTRL, CTRL_E), ('step', 800)]
        for index, value in enumerate(row):
            if index:
                actions += [('tap', TAB), ('step', 220)]
            if value:
                actions += [('type', value), ('step', 280)]
        actions += [('step', 150), ('shot', f'add-row-{len(actions)}')]
    actions += [('tap', ESC), ('step', 2200), ('shot', 'rows-added')]
    actions += close_and_save()
    return actions


def clear_order_actions_for_trial(name, *, count=False):
    return boot_and_open() + open_sort() + clear_sort_order() + [
        ('tap', TAB), ('step', 250), ('shot', 'after-tab1'),
        ('tap', TAB), ('step', 250), ('shot', 'after-tab2'),
        ('tap', SPACE), ('step', 2600), ('shot', 'cleared-applied'),
    ] + close_and_save()


def delete_at(key, *, repeats=1):
    actions = []
    for _ in range(repeats):
        actions += navigate(key) + delete_current_record()
    return actions


# ------------------------------------------------------------------ trials
def candidate_for(spec):
    kind = spec['candidate'][0]
    value = spec['candidate'][1]
    if kind == 'fixture':
        return (FIXTURES / value).read_bytes()
    if kind == 'example':
        return (EXAMPLE / value).read_bytes()
    if kind == 'build':
        return candidates.BUILDERS[value]()
    if kind == 'saved':
        path = PRIVATE / 'native' / 'saved' / value / 'QRECORD.FIL'
        return path.read_bytes()
    if kind == 'last_saved':
        path = sorted((PRIVATE / 'native' / 'saved').glob('*/QRECORD.FIL'),
                      key=lambda item: item.stat().st_mtime)[-1]
        return path.read_bytes()
    raise ValueError(f'unknown candidate kind {kind!r}')


def trial_actions(name, spec):
    kind = spec['kind']
    if kind == 'sort':
        return sort_actions(spec.get('field_index', 1))
    if kind == 'sort-clear':
        return clear_order_actions_for_trial(name, count=spec.get('count', False))
    if kind == 'find':
        after = None
        mode = spec.get('after_find')
        if mode == 'add':
            after = add_record(spec['add_value'])
        elif mode == 'delete':
            after = [('mod', CTRL, CTRL_DELETE), ('step', 800),
                     ('shot', 'delete-confirm'), ('tap', ENTER),
                     ('step', 1300), ('shot', 'record-deleted')]
        elif mode == 'reopen':
            after = open_find() + [('shot', 'reopened-find')]
        return find_actions(
            spec.get('field_index', 1), spec['operator'],
            spec.get('value'), spec.get('value2'),
            count=spec.get('count', True), after_find=after)
    if kind == 'add':
        return boot_and_open() + add_record(spec['value']) + close_and_save()
    if kind == 'edit-key':
        actions = boot_and_open() + navigate(CTRL_FIRST)
        for _ in range(spec.get('next_count', 0)):
            actions += navigate(CTRL_NEXT)
        actions += edit_field(spec['old_length'], spec['value']) + close_and_save()
        return actions
    if kind == 'edit-nonkey':
        actions = boot_and_open() + navigate(CTRL_FIRST)
        for _ in range(spec.get('next_count', 0)):
            actions += navigate(CTRL_NEXT)
        actions += [('tap', TAB), ('step', 180)] * spec.get('tabs', 0)
        actions += edit_field(spec['old_length'], spec['value']) + close_and_save()
        return actions
    if kind == 'delete':
        actions = boot_and_open()
        for _ in range(spec.get('repeats', 1)):
            if spec.get('position') == 'first':
                actions += navigate(CTRL_FIRST)
            elif spec.get('position') == 'middle':
                actions += navigate(CTRL_FIRST)
                for _ in range(spec.get('next_count', 0)):
                    actions += navigate(CTRL_NEXT)
            elif spec.get('position') == 'last':
                actions += navigate(CTRL_LAST)
            actions += delete_current_record()
        actions += close_and_save()
        return actions
    if kind == 'add-carmaint':
        return boot_and_open() + add_carmaint_rows(spec['rows'])
    raise ValueError(f'unknown trial kind {kind!r}')


TRIALS = {
    # Native reconstruction paired controls: same physical rows/IDs as the
    # incremental noisy fixtures, then explicit Records -> Sort.
    'sort-41': {'kind': 'sort', 'candidate': ('build', 'total-41')},
    'sort-41-desc': {'kind': 'sort', 'candidate': ('build', 'total-41-desc')},
    'sort-42-asc': {'kind': 'sort',
                    'candidate': ('fixture', 'qrecord-native-group-42-20261214.fil')},
    'sort-42-desc': {'kind': 'sort',
                     'candidate': ('fixture', 'qrecord-native-group-42-desc-20261214.fil')},
    'sort-42-zigzag': {'kind': 'sort', 'candidate': ('build', 'total-42-zigzag')},
    'sort-22': {'kind': 'sort', 'candidate': ('build', 'total-22')},
    'sort-22-desc': {'kind': 'sort', 'candidate': ('build', 'total-22-desc')},
    'sort-84': {'kind': 'sort', 'candidate': ('build', 'total-84')},
    'sort-85': {'kind': 'sort', 'candidate': ('build', 'total-85')},
    'sort-85-desc': {'kind': 'sort', 'candidate': ('build', 'total-85-desc')},
    'sort-101': {'kind': 'sort', 'candidate': ('build', 'total-101')},
    'sort-102': {'kind': 'sort', 'candidate': ('build', 'total-102')},
    'sort-prefix-all': {'kind': 'sort', 'candidate': ('build', 'prefix-all-42')},
    'sort-duplicates-all': {'kind': 'sort', 'candidate': ('build', 'duplicates-all-42')},
    # Already-sorted input: repeated Sort with the same key.
    'sort-idempotent-42': {
        'kind': 'sort',
        'candidate': ('fixture', 'qrecord-native-sort-42-20261215.fil'),
    },
    'sort-idempotent-asc-42': {
        'kind': 'sort',
        'candidate': ('saved', 'sort-42-asc'),
    },
    'sort-clear-order-42': {
        'kind': 'sort-clear',
        'candidate': ('fixture', 'qrecord-native-sort-42-20261215.fil'),
    },
    # Lifecycle from the explicit sort output of the same ascending rows.
    'life-add-42': {
        'kind': 'add', 'candidate': ('saved', 'sort-42-asc'), 'value': 'R057',
    },
    'life-add-42-resort': {
        'kind': 'sort', 'candidate': ('saved', 'life-add-42'),
    },
    'life-edit-key-42': {
        'kind': 'edit-key', 'candidate': ('saved', 'sort-42-asc'),
        'old_length': 4, 'value': 'Z999', 'next_count': 5,
    },
    'life-edit-key-42-resort': {
        'kind': 'sort', 'candidate': ('saved', 'life-edit-key-42'),
    },
    'life-edit-nonkey-carmaint': {
        'kind': 'edit-nonkey', 'candidate': ('saved', 'build-carmaint-values'),
        'next_count': 1, 'tabs': 2, 'old_length': 4, 'value': 'NEW1',
    },
    'life-del-first-42': {
        'kind': 'delete', 'candidate': ('saved', 'sort-42-asc'),
        'position': 'first',
    },
    'life-del-middle-42': {
        'kind': 'delete', 'candidate': ('saved', 'sort-42-asc'),
        'position': 'middle', 'next_count': 5,
    },
    'life-del-last-42': {
        'kind': 'delete', 'candidate': ('saved', 'sort-42-asc'),
        'position': 'last',
    },
    'life-del-group-22': {
        'kind': 'delete', 'candidate': ('saved', 'sort-22'),
        'position': 'last',
    },
    'life-del-group-22-resort': {
        'kind': 'sort', 'candidate': ('saved', 'life-del-group-22'),
    },
    'life-del-group-42': {
        'kind': 'delete', 'candidate': ('saved', 'sort-42-desc'),
        'position': 'last', 'repeats': 21,
    },
    'life-del-group-42-resort': {
        'kind': 'sort', 'candidate': ('saved', 'life-del-group-42'),
    },
    'life-del-page-102': {
        'kind': 'delete', 'candidate': ('saved', 'sort-102'),
        'position': 'last', 'repeats': 22,
    },
    'life-del-page-102-resort': {
        'kind': 'sort', 'candidate': ('saved', 'life-del-page-102'),
    },
    # Mixed-value Find semantics on unsorted and explicitly sorted copies.
    'sort-mixed': {'kind': 'sort', 'candidate': ('build', 'mixed')},
    'find-case-equal': {
        'kind': 'find', 'candidate': ('build', 'mixed'),
        'field_index': 1, 'operator': 'eq', 'value': 'ALPHA',
    },
    'find-case-lower': {
        'kind': 'find', 'candidate': ('build', 'mixed'),
        'field_index': 1, 'operator': 'eq', 'value': 'alpha',
    },

    'find-not-equal': {
        'kind': 'find', 'candidate': ('build', 'mixed'),
        'field_index': 1, 'operator': 'ne', 'value': 'ALPHA',
    },
    'find-range': {
        'kind': 'find', 'candidate': ('build', 'mixed'),
        'field_index': 1, 'operator': 'from_to', 'value': 'R020', 'value2': 'R025',
    },
    'find-ge': {
        'kind': 'find', 'candidate': ('build', 'mixed'),
        'field_index': 1, 'operator': 'ge', 'value': 'R024',
    },
    'find-le': {
        'kind': 'find', 'candidate': ('build', 'mixed'),
        'field_index': 1, 'operator': 'le', 'value': 'R022',
    },
    'find-duplicates': {
        'kind': 'find', 'candidate': ('build', 'mixed'),
        'field_index': 1, 'operator': 'eq', 'value': 'DUPL',
    },
    'find-duplicates-sorted': {
        'kind': 'find', 'candidate': ('saved', 'sort-mixed'),
        'field_index': 1, 'operator': 'eq', 'value': 'DUPL',
    },
    'find-sorted-case': {
        'kind': 'find', 'candidate': ('saved', 'sort-mixed'),
        'field_index': 1, 'operator': 'eq', 'value': 'ALPHA',
    },
    'find-sorted-range': {
        'kind': 'find', 'candidate': ('saved', 'sort-mixed'),
        'field_index': 1, 'operator': 'from_to', 'value': 'R020', 'value2': 'R025',
    },
    'find-then-add': {
        'kind': 'find', 'candidate': ('build', 'mixed'),
        'field_index': 1, 'operator': 'eq', 'value': 'DUPL',
        'after_find': 'add', 'add_value': 'ZZZZ',
    },
    'find-then-delete': {
        'kind': 'find', 'candidate': ('build', 'mixed'),
        'field_index': 1, 'operator': 'eq', 'value': 'DUPL',
        'after_find': 'delete',
    },
    'find-reopen': {
        'kind': 'find', 'candidate': ('build', 'mixed'),
        'field_index': 1, 'operator': 'eq', 'value': 'DUPL',
        'after_find': 'reopen',
    },
}

# CARMAINT value-building and key-change trials are added after inspecting the
# native form output; the initial candidate starts from the published 3 rows.
CARMAINT_ROWS = (
    ('CASEA', '01022026', 'SVC1', '2', '9', '100', 'ONE'),
    ('CASEB', '11052026', 'SVC2', '10', '10', '20', 'TWO'),
    ('CASEZ', '12312026', 'SVC3', '100', '100', '9', 'ZZZ'),
)
TRIALS['build-carmaint-values'] = {
    'kind': 'add-carmaint',
    'candidate': ('example', 'carmaint-three-row-20261129.fil'),
    'rows': CARMAINT_ROWS,
}
for _name, _field, _op, _value in (
        ('find-carmaint-numeric-ge', 5, 'ge', '10'),
        ('find-carmaint-numeric-le', 5, 'le', '20'),
        ('find-carmaint-blank-comments', 7, 'eq', None)):
    TRIALS[_name] = {
        'kind': 'find', 'candidate': ('saved', 'build-carmaint-values'),
        'field_index': _field, 'operator': _op, 'value': _value,
    }
TRIALS['find-carmaint-date-range'] = {
    'kind': 'find', 'candidate': ('saved', 'build-carmaint-values'),
    'field_index': 2, 'operator': 'from_to',
    'value': '01022026', 'value2': '11052026',
}


def run(name):
    spec = TRIALS[name]
    output_dir = PRIVATE / 'native' / 'trials'
    output_dir.mkdir(parents=True, exist_ok=True)
    stable = output_dir / f'{name}.json'
    if stable.exists():
        raise SystemExit(f'trial {name!r} already ran; refusing to overwrite {stable}')
    data = candidate_for(spec)
    actions = trial_actions(name, spec)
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
        'candidate': spec['candidate'],
        'candidate_sha256': hashlib.sha256(data).hexdigest(),
        'candidate_size': len(data),
        'attempt': receipt['attempt'],
        'receipt': receipt['receipt_path'],
        'reservation': receipt.get('reservation'),
        'ownership': receipt.get('ownership'),
        'emulated_guest_ms': receipt.get('emulated_guest_ms'),
        'saved': {
            'path': str(target),
            'size': len(saved_bytes),
            'sha256': hashlib.sha256(saved_bytes).hexdigest(),
            'equal_to_candidate': saved_bytes == data,
        },
        'receipt_structure': receipt.get('structure'),
        'structure_error': receipt.get('structure_error'),
    }
    stable.write_text(json.dumps(stable_payload, indent=1), encoding='utf-8')
    summary = {
        key: stable_payload[key]
        for key in ('trial', 'candidate', 'candidate_sha256', 'saved',
                    'emulated_guest_ms', 'reservation')
    }
    summary['structure_error'] = stable_payload['structure_error']
    if receipt.get('structure'):
        stats = receipt['structure']
        summary['order'] = {
            'records': stats['data_table']['count'],
            'sort_ordinals': stats['data_table']['sort_ordinals'],
            'index_pages': stats['index_pages'],
            'data_pages': stats['data_pages'],
            'groups': {key: value['tuples']
                       for key, value in stats['group_ranges'].items()},
            'keys': [item[0] for item in stats['index_order_keys']],
            'ids': stats['index_order_ids'],
        }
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
