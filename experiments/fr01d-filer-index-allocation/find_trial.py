"""FR-01D conditional Find sessions through the qualified pointer facility.

The campaign's second question is whether native Filer's Records -> Find can be
driven, and what it reports. This module delivers a known native database,
opens it, opens the Find dialog from the Records menu, sets a predicate with
pointer clicks and typed text, and captures what Filer selects.

The pointer is calibrated in the running session, in the same 640x480 graphics
mode as the dialog, before the first click. No host input is injected.

    python find_trial.py f-equal --preflight <path> --controller <id> --token-file <path>
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

_spec = importlib.util.spec_from_file_location(
    'fr01d_run_trial', Path(__file__).with_name('run_trial.py'))
run = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run)

sys.path.insert(0, str(ROOT / 'tools' / 'experimental'))
import draw_floppy  # noqa: E402
import dos_copy  # noqa: E402
from deskmate_formats.automation.client import Client  # noqa: E402
from deskmate_formats.automation.pointer import MemoryMouseOracle, Pointer  # noqa: E402
from deskmate_formats.lab import resources as lab_resources  # noqa: E402

fr01 = run.fr01
NATIVE = run.NATIVE

#: Dialog geometry, read from the 640x480 capture `u-t021-sort` saved on
#: 2026-12-14 (the Records menu item reached there opens Find Records).
RADIO = {'equal': (240, 166), 'not_equal': (240, 188), 'less_equal': (240, 210),
         'greater_equal': (240, 230), 'from_to': (240, 252), 'none': (240, 274)}
VALUE1 = (500, 155)
VALUE2 = (500, 205)
OK = (430, 275)
CLEAR = (505, 275)
CANCEL = (580, 275)

#: Every trial names a saved native database and one predicate.
TRIALS = {
    'f-equal': {'source': 's-t021', 'operator': 'equal', 'value': 'R020',
                'expected': 1, 'total': 21},
    'f-range': {'source': 's-t021', 'operator': 'from_to', 'value': ('R020', 'R025'),
                'expected': 6, 'total': 21},
    'f-less': {'source': 's-t021', 'operator': 'less_equal', 'value': 'R018',
               'expected': 3, 'total': 21},
    'f-none': {'source': 's-t021', 'operator': 'none', 'value': None,
               'expected': 21, 'total': 21},
    'p-find-tab': {'source': 's-t021', 'operator': 'equal', 'value': 'PROBE',
                   'expected': 1, 'total': 21, 'probe': True},
    'p-find-edit': {'source': 's-t021', 'operator': 'equal', 'value': 'EDIT',
                    'expected': 1, 'total': 21, 'probe': True},
}


def trial_probe(value):
    """A probe passes no value but still wants the keyboard walk."""
    return value == 'PROBE'


def find_actions(source, operator, value):
    filename = 'FIND.FIL'
    actions = [('step', 22000), ('type', 'VER\n'), ('step', 600), ('shot', 'dos'),
               ('floppy', 0, 'PENDING'), ('step', 600)] \
        + dos_copy.replace_actions(
            f'A:\\{filename}', r'C:\DESKMATE\QRECORD.FIL', tag='FIND', shot='copied') \
        + [
               ('type', 'CD \\DESKMATE\n'), ('step', 300),
               ('type', 'MDIAG\n'), ('step', 900),
               ('mousecheck', 'session-preflight'),
               ('type', 'DESK FILER\n'), ('step', 6000)]
    actions += run.open_database()
    actions += [('tap', fr01.F4), ('step', 300)] + [('tap', fr01.DOWN)] * 8 + [
        ('step', 250), ('tap', fr01.ENTER), ('step', 1500), ('shot', 'find-dialog')]
    # The measured dialogs treat the first click on a control as focus only, so
    # every control is clicked twice: the second click activates it.
    actions += [('pointer-click', *RADIO[operator], f'operator-{operator}'),
                ('step', 400),
                ('pointer-click', *RADIO[operator], f'operator-{operator}-again'),
                ('step', 700), ('shot', 'operator')]
    if value == 'EDIT':
        actions += [('pointer-double', *VALUE1, 'value-field-double-click'),
                    ('step', 500), ('type', 'R020'), ('step', 500),
                    ('shot', 'typed-after-double-click'), ('shot', 'predicate')]
    elif trial_probe(value):
        # Find out where Tab puts keyboard focus before typing anywhere.
        for index in range(4):
            actions += [('tap', fr01.TAB), ('step', 500), ('shot', f'tab{index}')]
        actions += [('type', 'R020'), ('step', 500), ('shot', 'typed-after-tabs')]
    elif value is not None:
        actions += [('pointer-click', *VALUE1, 'value-field'),
                    ('step', 300), ('pointer-click', *VALUE1, 'value-field-again')]
        if isinstance(value, tuple):
            actions += [('type', value[0]), ('step', 300),
                        ('pointer-click', *VALUE2, 'value2-field'),
                        ('type', value[1]), ('step', 300)]
        else:
            actions += [('type', value), ('step', 300)]
        actions += [('shot', 'predicate')]
    actions += [('pointer-click', *OK, 'ok'), ('step', 400),
                ('pointer-click', *OK, 'ok-again'), ('step', 2000), ('shot', 'result')]
    actions += [('tap', fr01.ESC), ('step', 900), ('shot', 'after-escape'),
                ('mod', 0x1d, run.RECORD_KEYS['first']), ('step', 700),
                ('shot', 'first'), ('mod', 0x1d, run.RECORD_KEYS['next']), ('step', 700),
                ('shot', 'next'), ('mod', 0x1d, run.RECORD_KEYS['last']), ('step', 700),
                ('shot', 'last')]
    actions += run.close_and_save()
    return actions, {filename: (NATIVE / 'saved' / source / 'QRECORD.FIL').read_bytes()}


def replay(machine, actions, shots, port):
    token = machine / 'automation.token'
    records, pointer = [], None
    with Client(token, port=port, timeout=60) as client:
        client.hold()
        for action in actions:
            kind = action[0]
            if kind == 'step':
                remaining = action[1]
                while remaining > 0:
                    quantum = min(1000, remaining)
                    client.step(quantum)
                    remaining -= quantum
            elif kind == 'type':
                client.type_ascii(action[1], pace_ms=85)
            elif kind == 'tap':
                client.tap(action[1])
            elif kind == 'mod':
                client.key('down', action[1])
                client.tap(action[2])
                client.key('up', action[1])
            elif kind == 'floppy':
                client.floppy(action[1], action[2])
            elif kind == 'mousecheck':
                check = run.mouse_session(client)
                records.append({'label': action[1], 'mouse': check})
                if not check['ok']:
                    raise RuntimeError(f'in-session mouse readiness failed: {check}')
            elif kind == 'copycheck':
                records.append(dos_copy.verify_copy(
                    client, tag=action[1], label=action[2]))
            elif kind == 'pointer-double':
                if pointer is None:
                    oracle = MemoryMouseOracle.discover(client)
                    oracle.verify_live()
                    pointer = Pointer(client, oracle=oracle, press_ms=200)
                    pointer.home()
                    pointer.calibrate()
                receipt = pointer.double_click_at(action[1], action[2])
                records.append({'label': action[3], 'target': [action[1], action[2]],
                                'ok': receipt.ok, 'actual': receipt.actual,
                                'detail': receipt.detail})
                if not receipt.ok:
                    raise RuntimeError(f'pointer double-click {action[3]} failed: {receipt.detail}')
            elif kind == 'pointer-click':
                if pointer is None:
                    oracle = MemoryMouseOracle.discover(client)
                    oracle.verify_live()
                    pointer = Pointer(client, oracle=oracle, press_ms=200)
                    pointer.home()
                    calibration = pointer.calibrate()
                    records.append({'label': 'pointer-calibration',
                                    'calibration': calibration.as_dict()})
                receipt = pointer.click_at(action[1], action[2])
                records.append({'label': action[3], 'target': [action[1], action[2]],
                                'ok': receipt.ok, 'actual': receipt.actual,
                                'detail': receipt.detail})
                if not receipt.ok:
                    raise RuntimeError(f'pointer click {action[3]} failed: {receipt.detail}')
            elif kind == 'shot':
                label = action[1]
                observation, png = client.observe(framebuffer=True)
                (shots / f'{label}.png').write_bytes(png)
                records.append({'label': label, 'ms': observation['status']['ms'],
                                'png_sha256': hashlib.sha256(png).hexdigest()})
            else:
                raise ValueError(f'unknown action {kind}')
        status = client.status()
        client.quit()
    return {'actions': len(actions), 'shots': records, 'final_status_ms': status.get('ms')}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial', nargs='?')
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--preflight', type=Path)
    parser.add_argument('--campaign', default=run.CAMPAIGN)
    parser.add_argument('--controller')
    parser.add_argument('--token-file', type=Path)
    parser.add_argument('--reservation')
    parser.add_argument('--instance', default='fr01d-find')
    parser.add_argument('--port', type=int, default=run.PORT)
    parser.add_argument('--ttl', type=float, default=1800)
    parser.add_argument('--headless', action='store_true')
    args = parser.parse_args(argv)
    fr01.PORT = args.port
    if args.list:
        for name, trial in TRIALS.items():
            print(name, trial)
        return 0
    if not args.trial:
        parser.error('a trial name is required unless --list is given')
    if args.trial not in TRIALS:
        parser.error(f'unknown trial {args.trial!r}')
    if args.preflight is None:
        parser.error('--preflight is required')
    missing = [flag for flag, value in
               (('--controller', args.controller), ('--token-file', args.token_file))
               if not value]
    if missing:
        parser.error('registry ownership credentials are required; missing ' + ', '.join(missing))
    trial = TRIALS[args.trial]
    branch = run.current_branch()
    problems = run.registration_problems(args.campaign, branch)
    if problems:
        raise SystemExit('campaign registration check failed:\n  ' + '\n  '.join(problems))
    identity = run.launcher_identity()
    problems = run.launcher_problems(identity)
    if problems:
        raise SystemExit('launcher identity check failed:\n  ' + '\n  '.join(problems))
    installed = run.gate.installed_report()
    route, problems = run.controller_check(installed)
    if problems:
        raise SystemExit('installed controller identity check failed:\n  '
                         + '\n  '.join(problems))
    controller = run.gate.binding(installed, route)
    parent = fr01.parent_dir(run.BASE_PARENT)
    preflight = run.load_preflight(
        args.preflight, base_sha256=fr01.sha256(parent / fr01.IMG),
        base_machine_sha256=run.machine_sha256(parent), base_trial=run.BASE_PARENT,
        launcher=identity, branch=branch, controller=controller)
    shots = NATIVE / 'shots' / args.trial
    shots.mkdir(parents=True, exist_ok=True)
    machine = fr01.clone(run.BASE_PARENT, args.trial)
    problems = run.preflight_problems(
        preflight, base_sha256=fr01.sha256(machine / fr01.IMG),
        base_machine_sha256=run.machine_sha256(machine), base_trial=run.BASE_PARENT,
        launcher=identity, branch=branch, controller=controller, route=route)
    if problems:
        raise SystemExit('the cloned parent does not match the readiness receipt:\n  '
                         + '\n  '.join(problems))
    actions, candidates = find_actions(trial['source'], trial['operator'], trial['value'])
    image_dir = NATIVE / 'candidates' / args.trial
    image_dir.mkdir(parents=True, exist_ok=True)
    for filename, data in candidates.items():
        (image_dir / filename).write_bytes(data)
    image = image_dir / 'candidate.img'
    image.write_bytes(draw_floppy.data_floppy(candidates))
    actions = [(action[0], action[1], str(image)) if action[0] == 'floppy' else action
               for action in actions]
    receipt = {'trial': args.trial, 'kind': 'conditional-find', 'branch': branch,
               'window': run.launch_mode(args), 'port': args.port,
               'predicate': {'source': trial['source'], 'operator': trial['operator'],
                             'value': trial['value'], 'expected_matches': trial['expected'],
                             'expected_total': trial['total']},
               'preflight': {'kind': preflight.get('kind'),
                             'base_sha256': preflight.get('base', {}).get('sha256'),
                             'base_machine_sha256': preflight.get('base', {}).get('machine_sha256')},
               'controller': {'identity': controller, 'verified_execution_route': route},
               'launcher': identity,
               'candidates': {name: {'size': len(data),
                                     'sha256': hashlib.sha256(data).hexdigest()}
                              for name, data in candidates.items()}}
    evidence = NATIVE / 'receipts' / f'{args.trial}-reservation.json'
    evidence.parent.mkdir(parents=True, exist_ok=True)
    given = args.reservation
    if args.reservation:
        with lab_resources.open_registry(None) as registry:
            entry = registry.reservation(args.reservation)
        problems = run.reservation_problems(entry, campaign=args.campaign,
                                            controller=args.controller,
                                            instance=args.instance, machine=machine,
                                            port=args.port)
        if problems:
            raise SystemExit('the supplied reservation is not usable:\n  ' + '\n  '.join(problems))
    else:
        args.reservation = run.reserve(machine, args, evidence)
    verified = run.lab_launch.verify_instance(
        None, args.reservation, args.instance, machine=machine, port=args.port,
        controller=args.controller)
    receipt['reservation'] = {'id': args.reservation, 'instance': args.instance,
                              'created_by_runner': not bool(given), 'verified': verified}
    try:
        launched = run.launch_registered(args)
        problems = run.launch_problems(launched, reservation=args.reservation,
                                       instance=args.instance, port=args.port)
        if problems:
            raise RuntimeError('the launched process identity is uncertain:\n  '
                               + '\n  '.join(problems))
        receipt['launch'] = launched
        receipt['replay'] = replay(machine, actions, shots, args.port)
    except BaseException as exc:
        receipt['ownership'] = {'shutdown': 'not attempted', 'release': 'held',
                                'error': f'{type(exc).__name__}: {exc}'}
        run.write_receipt(receipt, args.trial)
        raise
    try:
        run.lab_launch.shutdown(None, campaign=args.campaign, controller=args.controller,
                                token_file=Path(args.token_file),
                                reservation=args.reservation, instance=args.instance)
    except Exception as exc:
        receipt['ownership'] = {'shutdown': 'failed', 'release': 'held',
                                'error': f'{type(exc).__name__}: {exc}'}
        run.write_receipt(receipt, args.trial)
        raise
    stopped = fr01.wait_stopped(machine)
    if not stopped:
        receipt['ownership'] = {'shutdown': 'unverified', 'release': 'held'}
        run.write_receipt(receipt, args.trial)
        raise RuntimeError('emulator did not stop; reservation held')
    state = run.release_after_stop(
        stopped, lambda: run.release(args.reservation, args,
                                     f'{args.trial}: verified shutdown'))
    receipt['ownership'] = {'shutdown': 'verified', 'release': state}
    receipt['stopped'] = stopped
    trial_root = fr01.extract(machine / fr01.IMG, NATIVE / 'extracts' / args.trial)
    saved = trial_root / 'DESKMATE' / 'QRECORD.FIL'
    if saved.exists():
        data = saved.read_bytes()
        receipt['saved'] = {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
        receipt['structure'] = run.analyse(data)
        receipt['saved']['records'] = receipt['structure']['data_table']['count']
        published = NATIVE / 'saved' / args.trial
        published.mkdir(parents=True, exist_ok=True)
        (published / 'QRECORD.FIL').write_bytes(data)
    out = run.write_receipt(receipt, args.trial)
    print(json.dumps({'trial': args.trial, 'stopped': stopped,
                      'ownership': receipt['ownership'], 'receipt': str(out),
                      'predicate': receipt['predicate'],
                      'saved': receipt.get('saved')}, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
