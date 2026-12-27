"""FR-01G native Filer 3.05 identifier-lifecycle, token and index trials.

Reuses the qualified FR-01F visible session runner, guarded DOS copy helper,
mouse-ready baseline procedure and keyboard Records/Find/Sort/Add/Delete routes.
Each trial clones the retained FR-01F mouse-ready baseline copy, proves guest
diagnostic and mouse readiness, runs one visible keyboard-only action list,
stops the guest, extracts DESKMATE/QRECORD.FIL and writes a stable trial JSON.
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
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT / 'src'))
    sys.path.insert(0, str(ROOT / 'tools'))
    sys.path.insert(0, str(ROOT / 'tools' / 'experimental'))

import dos_copy  # noqa: E402
import candidates  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    'fr01g_dialog_session',
    ROOT / 'experiments' / 'dialog-input-001' / 'session.py')
session = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(session)

from deskmate_formats.lab import resources as lab_resources  # noqa: E402

CAMPAIGN = 'format-fr01g-filer-identifier-lifecycle'
PRIVATE = Path('C:/DeskMateLab/private-evidence/fr01g-filer-identifier-lifecycle')
FR01F_PRIVATE = Path('C:/DeskMateLab/private-evidence/fr01f-filer-selected-records')
MACHINES = session.MACHINES
WORK_ROOT = MACHINES / 'fr01g-local'
BASE = WORK_ROOT / 'fr01g-mouse-base'
PORT = int(os.environ.get('DESKMATE_FR01G_PORT', '8901'))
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
            purpose='FR-01G Filer identifier lifecycle, next-ID and sorted index research',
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


def navigate(key, label=None, *, delay=350):
    actions = [('mod', CTRL, key), ('step', delay)]
    if label:
        actions.append(('shot', label))
    return actions


def delete_current_record():
    return [
        ('mod', CTRL, CTRL_DELETE), ('step', 800), ('shot', 'delete-confirm'),
        ('tap', ENTER), ('step', 1300), ('shot', 'record-deleted'),
    ]


def add_record(value, *, label='add'):
    return [
        ('mod', CTRL, CTRL_E), ('step', 900), ('shot', f'{label}-open'),
        ('type', value), ('step', 500), ('shot', f'{label}-typed'),
        ('tap', ESC), ('step', 900), ('shot', f'{label}-escape1'),
        ('tap', ENTER), ('step', 800), ('shot', f'{label}-enter'),
        ('tap', ESC), ('step', 900), ('shot', f'{label}-escape2'),
    ]


def close_and_save(extra=True):
    actions = [('tap', ESC), ('step', 2500), ('shot', 'saved')]
    return actions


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


def open_find():
    return [('tap', F4), ('step', 300)] + [('tap', DOWN)] * 8 + [
        ('step', 250), ('tap', ENTER), ('step', 1500), ('shot', 'find-dialog')]


def predicate_actions(field_index, operator, value=None, value2=None):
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
        actions += [('type', value), ('step', 500), ('shot', 'value-typed')]
    if value2 is not None:
        actions += [
            ('tap', TAB), ('step', 400), ('shot', 'value2-focus'),
            ('type', value2), ('step', 500), ('shot', 'value2-typed'),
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


def add_carmaint_rows(rows):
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


def edit_field(old_length, value):
    return [
        ('tap', END), ('step', 250),
    ] + [('tap', BACKSPACE), ('step', 90)] * old_length + [
        ('step', 250), ('type', value), ('step', 500), ('shot', 'field-edited'),
    ]


def trial_actions(spec):
    kind = spec['kind']
    if kind == 'add':
        return boot_and_open() + add_record(spec['value']) + close_and_save()
    if kind == 'delete':
        actions = boot_and_open()
        for repeat in range(spec.get('repeats', 1)):
            if spec.get('position') == 'first':
                actions += navigate(CTRL_FIRST, 'target')
            elif spec.get('position') == 'middle':
                actions += navigate(CTRL_FIRST, 'target-first')
                for index in range(spec.get('next_count', 0)):
                    actions += navigate(CTRL_NEXT,
                                        'nav-next' if index == 0 else None,
                                        delay=spec.get('nav_delay', 350))
                actions += [('step', 500), ('shot', 'target')]
            elif spec.get('position') == 'last':
                actions += navigate(CTRL_LAST, 'target')
            actions += delete_current_record()
        if spec.get('then_add'):
            actions += add_record(spec['then_add'], label='add-after-delete')
        actions += close_and_save()
        return actions
    if kind == 'sort':
        actions = boot_and_open() + open_sort()
        if spec.get('clear', True):
            actions += clear_sort_order()
        actions += add_sort_key(spec.get('field_index', 1))
        if spec.get('field_index2'):
            actions += add_sort_key(spec['field_index2'])
        actions += finish_sort() + close_and_save()
        return actions
    if kind == 'reopen-count':
        return boot_and_open() + count_actions() + close_and_save()
    if kind == 'add-carmaint':
        return boot_and_open() + add_carmaint_rows(spec['rows'])
    if kind == 'find-edit':
        actions = boot_and_open() + open_find() + predicate_actions(
            spec.get('field_index', 1), spec['operator'],
            spec.get('value'), spec.get('value2'))
        actions += [('tap', ENTER), ('step', 3300), ('shot', 'find-result')]
        actions += count_actions()
        actions += navigate(CTRL_FIRST, 'nav-first', delay=700)
        actions += edit_field(spec['old_length'], spec['new_value'])
        actions += navigate(CTRL_FIRST, 'post-edit-first', delay=700)
        for index in range(1, spec.get('next_steps', 9) + 1):
            actions += navigate(CTRL_NEXT, f'post-edit-next-{index:02d}',
                                delay=600)
        actions += count_actions()
        actions += close_and_save()
        return actions
    raise ValueError(f'unknown trial kind {kind!r}')


TRIALS = {
    'add241': {
        'kind': 'add',
        'candidate': ('fixture', 'qrecord-native-id255-240-20261217.fil'),
        'value': 'X01',
    },
    'total239-add1': {
        'kind': 'add', 'candidate': ('build', 'total-239'), 'value': 'X01',
    },
    'writer-total480-add1': {
        'kind': 'add', 'candidate': ('build', 'total-480'), 'value': 'W01',
    },
    'writer-total481-count': {
        'kind': 'reopen-count', 'candidate': ('saved', 'writer-total480-add1'),
    },
    'del-first': {
        'kind': 'delete',
        'candidate': ('fixture', 'qrecord-native-id255-240-20261217.fil'),
        'position': 'first',
    },
    'del-middle-add-2': {
        'kind': 'delete',
        'candidate': ('fixture', 'qrecord-native-id255-240-20261217.fil'),
        'position': 'middle', 'next_count': 20, 'nav_delay': 450, 'then_add': 'NEWM',
    },
    'del-id255': {
        'kind': 'delete',
        'candidate': ('fixture', 'qrecord-native-id255-240-20261217.fil'),
        'position': 'last',
    },
    'del-first-two': {
        'kind': 'delete',
        'candidate': ('fixture', 'qrecord-native-id255-240-20261217.fil'),
        'position': 'first', 'repeats': 2,
    },
    'del-first-add': {
        'kind': 'delete',
        'candidate': ('fixture', 'qrecord-native-id255-240-20261217.fil'),
        'position': 'first', 'then_add': 'NEWX',
    },
    'del-id255-add': {
        'kind': 'delete',
        'candidate': ('fixture', 'qrecord-native-id255-240-20261217.fil'),
        'position': 'last', 'then_add': 'NEWX',
    },
    'sort-id255': {
        'kind': 'sort',
        'candidate': ('fixture', 'qrecord-native-id255-240-20261217.fil'),
        'field_index': 1,
    },
    'sort-after-del-first': {
        'kind': 'sort',
        'candidate': ('saved', 'del-first'),
        'field_index': 1,
    },
    'carmaint-add-dups': {
        'kind': 'add-carmaint',
        'candidate': ('example', 'carmaint-fr01f-comparison-13-20261217.fil'),
        'rows': (
            ('R01', '01032026', 'alpha', '10', '10', '10', 'DUPONE'),
            ('R01', '01042026', 'ALPHA', '20', '20', '20', 'DUPTWO'),
            ('R01', '01032026', 'beta', '30', '30', '30', 'DUPTHREE'),
        ),
    },
    'sel-edit-nomatch': {
        'kind': 'find-edit',
        'candidate': ('fixture', 'qrecord-sorted-membership-16-20261217.fil'),
        'field_index': 1, 'operator': 'ge', 'value': 'T09',
        'old_length': 3, 'new_value': 'T01',
        'next_steps': 9,
    },
}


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
    if kind == 'fr01f_saved':
        return (FR01F_PRIVATE / 'native' / 'saved' / value / 'QRECORD.FIL').read_bytes()
    raise ValueError(f'unknown candidate kind {kind!r}')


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
    summary = {key: stable_payload[key] for key in (
        'trial', 'candidate', 'candidate_sha256', 'saved', 'emulated_guest_ms',
        'reservation', 'shots_dir', 'structure_error')}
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
