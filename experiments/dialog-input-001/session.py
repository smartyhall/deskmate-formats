"""DIALOG-INPUT-001 native session harness.

One disposable clone of the mouse-ready Filer base, owned through the shared
laboratory registry, driven over the authenticated 86Box socket. Every attempt
has its own unique id, machine directory, screenshot directory and receipt
path, so a rerun or a failure never overwrites an earlier attempt receipt.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / 'tools'
sys.path.insert(0, str(TOOLS / 'experimental'))

from deskmate_formats.automation.client import Client  # noqa: E402
from deskmate_formats.automation.pointer import (  # noqa: E402
    MemoryMouseOracle, Pointer, PointerError)
import dos_copy  # noqa: E402
from deskmate_formats.lab import launch as lab_launch  # noqa: E402
from deskmate_formats.lab import launcher as lab_launcher  # noqa: E402
from deskmate_formats.lab import resources as lab_resources  # noqa: E402

MACHINES = Path(os.environ.get('DESKMATE_LAB_MACHINES', 'C:/DeskMateLab/machines'))
WORK_ROOT = MACHINES / 'dialog-input-001'
PRIVATE = Path('C:/DeskMateLab/private-evidence/dialog-input-001')
BASE = MACHINES / 'fr01d-local' / 'fr01d-mouse-base'
IMG = 'rsx-dos5-working.img'
SEVENZIP = Path('C:/Program Files/7-Zip/7z.exe')
CAMPAIGN = 'dialog-input-001'
PORT = int(os.environ.get('DESKMATE_DIALOG_PORT', '8797'))
SEED = 1
FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated' / 'filer'
TOKEN = PRIVATE / 'token.txt'

#: Recorded native scancodes (set 1; 0x100 marks an E0 prefix).
ENTER, ESC, TAB, SPACE = 0x1c, 0x01, 0x0f, 0x39
UP, DOWN, LEFT, RIGHT = 0x148, 0x150, 0x14b, 0x14d
CTRL = 0x1d
F1, F2, F3, F4, F5 = 0x3b, 0x3c, 0x3d, 0x3e, 0x3f
CTRL_E = 0x1e

#: Read-only review gate used by FR-01B/FR-01D to prove the installed package
#: identity. It is loaded only for the identity fields; launches use the
#: installed laboratory package.
_gate_spec = importlib.util.spec_from_file_location(
    'dialog_controller_gate',
    ROOT / 'experiments' / 'fr01b-filer-writer-expansion' / 'controller_gate.py')
gate = importlib.util.module_from_spec(_gate_spec)
_gate_spec.loader.exec_module(gate)


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def new_attempt(trial):
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    return f'{trial}-{stamp}-{secrets.token_hex(3)}'


def write_new_json(path, payload):
    """Write a receipt once; never overwrite an existing attempt receipt."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=1)
    with path.open('x', encoding='utf-8') as handle:
        handle.write(text)
    return path


def clone_base(attempt):
    target = WORK_ROOT / attempt
    if target.exists():
        raise FileExistsError(f'{target} already exists')
    if not (BASE / IMG).exists():
        raise FileNotFoundError(f'mouse-ready base missing: {BASE}')
    target.mkdir(parents=True)
    shutil.copyfile(BASE / IMG, target / IMG)
    shutil.copyfile(BASE / '86box.cfg', target / '86box.cfg')
    shutil.copytree(BASE / 'nvr', target / 'nvr')
    (target / 'automation.token').unlink(missing_ok=True)
    return target


def current_branch():
    result = subprocess.run(
        ['git', '-C', str(ROOT), 'rev-parse', '--abbrev-ref', 'HEAD'],
        capture_output=True, text=True, check=False)
    name = result.stdout.strip()
    return name if result.returncode == 0 and name and name != 'HEAD' else None


def registration_problems(campaign, branch):
    problems = []
    if not branch or not lab_resources._BRANCH.fullmatch(branch):
        return [f'checked-out branch {branch!r} is not a campaign branch']
    with lab_resources.open_registry(None) as registry:
        record = registry.campaign(campaign)
    if record is None:
        problems.append(f'campaign {campaign!r} is not registered')
    elif record.branch != branch:
        problems.append(f'registered branch {record.branch!r} is not {branch!r}')
    return problems


def controller_identity():
    report = gate.installed_report()
    problems = gate.report_problems(report)
    if problems:
        raise SystemExit('installed controller identity check failed: '
                         + '; '.join(problems))
    return {
        'package': report.get('package'),
        'installation_digest': report.get('installation_digest'),
        'module_count': report.get('module_count'),
        'wheel_sha256': report.get('wheel_sha256'),
        'verdict': report.get('verdict'),
        'installation': report.get('installation') or report.get('install'),
    }


def launcher_identity():
    return {
        'resolved': lab_launch.launcher(),
        'launch_module': str(Path(lab_launch.__file__).resolve()),
        'launch_module_sha256': sha256_file(lab_launch.__file__),
        'launcher_module': str(Path(lab_launcher.__file__).resolve()),
        'launcher_module_sha256': sha256_file(lab_launcher.__file__),
    }


def mouse_session(client):
    try:
        oracle = MemoryMouseOracle.discover(client)
        live = oracle.verify_live()
    except (PointerError, OSError, ValueError) as exc:
        return {'ok': False, 'error': f'{type(exc).__name__}: {exc}'}
    return {'ok': live['ticks_delta'] > 0, 'address': hex(oracle.address),
            'ticks_delta': live['ticks_delta'], 'emulated_ms': live['emulated_ms'],
            'sample': live['sample']}


def replay(machine, actions, shots, port):
    token = machine / 'automation.token'
    records = []
    calibration = None
    pointer = None

    def ensure_pointer():
        nonlocal pointer, calibration
        if calibration is not None:
            return
        oracle = MemoryMouseOracle.discover(client)
        live = oracle.verify_live()
        pointer = Pointer(client, oracle=oracle, press_ms=200)
        origin = pointer.home()
        cal = pointer.calibrate()
        calibration = {'home': origin, 'calibration': cal.as_dict(),
                       'live': live}
        records.append({'label': 'pointer-calibration', **calibration})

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
                records.append({'label': 'type', 'text': action[1],
                                'ms': client.status()['ms']})
            elif kind == 'tap':
                client.tap(action[1])
            elif kind == 'mod':
                client.key('down', action[1])
                client.tap(action[2])
                client.key('up', action[1])
            elif kind == 'floppy':
                client.floppy(action[1], action[2])
                records.append({'label': 'floppy', 'drive': action[1]})
            elif kind == 'mousecheck':
                check = mouse_session(client)
                records.append({'label': action[1], 'mouse': check})
                if not check['ok']:
                    raise RuntimeError(f'session mouse readiness failed: {check}')
            elif kind == 'copycheck':
                text = client.text() or {}
                check = dos_copy.copy_check(text.get('lines', []), tag=action[1])
                records.append({'label': action[2], 'copy_check': check,
                                'ms': client.status()['ms']})
                if not check['ok']:
                    raise RuntimeError(f'copy marker check {action[2]} failed: {check}')
            elif kind == 'shot':
                label = action[1]
                observation, png = client.observe(framebuffer=True)
                (shots / f'{label}.png').write_bytes(png)
                records.append({'label': label, 'ms': observation['status']['ms'],
                                'png_sha256': hashlib.sha256(png).hexdigest()})
            elif kind == 'click':
                ensure_pointer()
                receipt = pointer.click_at(action[1], action[2])
                records.append({'label': action[3], 'kind': 'click',
                                'target': [action[1], action[2]],
                                'ok': receipt.ok, 'actual': receipt.actual,
                                'detail': receipt.detail,
                                'ms': client.status()['ms']})
                if not receipt.ok:
                    raise RuntimeError(f'click {action[3]} failed: {receipt.detail}')
            elif kind == 'clicks':
                ensure_pointer()
                count, x, y, label = action[1], action[2], action[3], action[4]
                for index in range(count):
                    receipt = pointer.click_at(x, y)
                    records.append({'label': f'{label}-{index + 1}',
                                    'kind': 'click', 'target': [x, y],
                                    'ok': receipt.ok, 'actual': receipt.actual,
                                    'detail': receipt.detail,
                                    'ms': client.status()['ms']})
                    if not receipt.ok:
                        raise RuntimeError(f'click {label}-{index + 1} failed: '
                                           f'{receipt.detail}')
                    if index + 1 < count:
                        for _ in range(60):
                            client.step(10)
            elif kind == 'double':
                ensure_pointer()
                receipt = pointer.double_click_at(action[1], action[2])
                records.append({'label': action[3], 'kind': 'double-click',
                                'target': [action[1], action[2]],
                                'ok': receipt.ok, 'actual': receipt.actual,
                                'detail': receipt.detail,
                                'ms': client.status()['ms']})
                if not receipt.ok:
                    raise RuntimeError(f'double-click {action[3]} failed: '
                                       f'{receipt.detail}')
            elif kind == 'move':
                ensure_pointer()
                receipt = pointer.move_to(action[1], action[2])
                records.append({'label': action[3], 'kind': 'move',
                                'target': [action[1], action[2]],
                                'ok': receipt.ok, 'actual': receipt.actual,
                                'detail': receipt.detail,
                                'ms': client.status()['ms']})
                if not receipt.ok:
                    raise RuntimeError(f'move {action[3]} failed: {receipt.detail}')
            else:
                raise ValueError(f'unknown action {kind}')
        status = client.status()
        client.quit()
    return {'actions': len(actions), 'records': records,
            'final_status_ms': status.get('ms')}


def reserve(machine, attempt, evidence, ttl=1800):
    token = TOKEN.read_text(encoding='utf-8').strip()
    with lab_resources.open_registry(None) as registry:
        reservation = registry.reserve(
            CAMPAIGN, CONTROLLER, token,
            instances=[{'name': 'dialog', 'machine': str(machine),
                        'port': PORT, 'disk': None,
                        'evidence': str(evidence)}],
            kind='instances',
            purpose='DIALOG-INPUT-001 native dialog input and control activation',
            ttl_seconds=ttl)
        return reservation.id


CONTROLLER = None


def release(reservation, reason):
    token = TOKEN.read_text(encoding='utf-8').strip()
    with lab_resources.open_registry(None) as registry:
        registry.release(reservation, campaign=CAMPAIGN, controller=CONTROLLER,
                         token=token, reason=reason)


def wait_stopped(machine, timeout=120):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not (machine / 'automation.token').exists():
            return True
        time.sleep(0.5)
    return False


def extract(image, destination):
    destination.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [str(SEVENZIP), 'x', '-y', f'-o{destination}', str(image)],
        capture_output=True, text=True, timeout=180, check=False)
    if result.returncode != 0:
        raise RuntimeError(f'extraction failed: {result.stdout[-400:]} '
                           f'{result.stderr[-400:]}')
    return destination


def run(trial, actions, *, candidates=None, extract_saved=False, headless=False,
        extract_dir=None):
    global CONTROLLER
    PRIVATE.mkdir(parents=True, exist_ok=True)
    WORK_ROOT.mkdir(parents=True, exist_ok=True)
    attempt = new_attempt(trial)
    branch = current_branch()
    problems = registration_problems(CAMPAIGN, branch)
    if problems:
        raise SystemExit('campaign registration check failed: ' + '; '.join(problems))
    # Resolve the campaign's controller id from the private registry so the
    # receipt records exactly which controller token was used.
    with lab_resources.open_registry(None) as registry:
        matches = [item for item in registry.controllers(CAMPAIGN)
                   if not item.revoked]
    if len(matches) != 1:
        raise SystemExit(f'expected one active controller for {CAMPAIGN}, '
                         f'found {[item.id for item in matches]}')
    CONTROLLER = matches[0].id
    machine = clone_base(attempt)
    shots = PRIVATE / 'shots' / attempt
    shots.mkdir(parents=True, exist_ok=True)
    evidence = PRIVATE / 'evidence' / attempt
    evidence.mkdir(parents=True, exist_ok=True)
    receipt_path = PRIVATE / 'receipts' / f'{attempt}.json'
    identity = controller_identity()
    launcher = launcher_identity()
    receipt = {
        'schema_version': 1,
        'campaign': CAMPAIGN,
        'trial': trial,
        'attempt': attempt,
        'branch': branch,
        'started_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'window': 'headless' if headless else 'visible',
        'port': PORT,
        'base': {'path': str(BASE), 'image_sha256': sha256_file(BASE / IMG),
                 'machine_sha256': None},
        'controller': {**identity, 'id': CONTROLLER,
                       'token_file': 'private file outside every checkout'},
        'launcher': launcher,
        'machine': str(machine),
        'shots_dir': str(shots),
    }
    if candidates:
        digest = {}
        for name, data in candidates.items():
            digest[name] = {'size': len(data),
                            'sha256': hashlib.sha256(data).hexdigest()}
        # The candidate floppy is writable guest media. Keep it inside the
        # machine directory that the reservation leases before it is mounted.
        image = machine / 'candidate.img'
        image_data = draw_floppy.data_floppy(candidates)
        image.write_bytes(image_data)
        actions = [(a[0], a[1], str(image)) if a[0] == 'floppy' else a
                   for a in actions]
        receipt['candidates'] = digest
        receipt['candidate_image'] = {
            'path': str(image),
            'size': len(image_data),
            'sha256': hashlib.sha256(image_data).hexdigest(),
            'owned_by_machine_lease': True,
        }
    reservation = reserve(machine, attempt, evidence)
    receipt['reservation'] = {'id': reservation, 'created_by_runner': True,
                              'machine': str(machine),
                              'candidate_media_inside_machine': bool(candidates)}
    try:
        args = argparse.Namespace(
            campaign=CAMPAIGN, controller=CONTROLLER, token_file=TOKEN,
            reservation=reservation, instance='dialog', port=PORT,
            headless=headless)
        launched = lab_launch.launch(
            None, campaign=CAMPAIGN, controller=CONTROLLER, token_file=TOKEN,
            reservation=reservation, instance='dialog',
            mode='headless' if headless else 'visible', seed=SEED, timeout=180)
        if not isinstance(launched, dict) or launched.get('state') != 'running':
            raise RuntimeError(f'unexpected launch result: {launched}')
        receipt['launch'] = launched
        try:
            receipt['replay'] = replay(machine, actions, shots, PORT)
            receipt['emulated_guest_ms'] = receipt['replay'].get('final_status_ms')
        except BaseException as exc:
            receipt['emulated_guest_ms'] = None
            receipt['replay_error'] = f'{type(exc).__name__}: {exc}'
            raise
    except BaseException as exc:
        receipt['ownership'] = {'shutdown': 'not completed', 'release': 'held',
                                'error': f'{type(exc).__name__}: {exc}'}
        # Try a graceful shutdown; keep the reservation if the process state
        # cannot be verified stopped.
        try:
            lab_launch.shutdown(None, campaign=CAMPAIGN, controller=CONTROLLER,
                                token_file=TOKEN, reservation=reservation,
                                instance='dialog')
            stopped = wait_stopped(machine)
            if stopped:
                release(reservation, f'{trial}: verified shutdown after failure')
                receipt['ownership'] = {'shutdown': 'verified', 'release': 'released',
                                        'error': f'{type(exc).__name__}: {exc}'}
            else:
                receipt['ownership'] = {'shutdown': 'unverified', 'release': 'held',
                                        'error': f'{type(exc).__name__}: {exc}'}
        except Exception as cleanup_exc:
            receipt['ownership'] = {'shutdown': 'failed', 'release': 'held',
                                    'error': f'{type(exc).__name__}: {exc}',
                                    'cleanup_error': f'{type(cleanup_exc).__name__}: '
                                                     f'{cleanup_exc}'}
        write_new_json(receipt_path, receipt)
        raise
    try:
        lab_launch.shutdown(None, campaign=CAMPAIGN, controller=CONTROLLER,
                            token_file=TOKEN, reservation=reservation,
                            instance='dialog')
    except Exception as exc:
        receipt['ownership'] = {'shutdown': 'failed', 'release': 'held',
                                'error': f'{type(exc).__name__}: {exc}'}
        write_new_json(receipt_path, receipt)
        raise
    stopped = wait_stopped(machine)
    if not stopped:
        receipt['ownership'] = {'shutdown': 'unverified', 'release': 'held'}
        receipt['stopped'] = False
        write_new_json(receipt_path, receipt)
        raise RuntimeError('emulator did not stop; reservation held')
    try:
        release(reservation, f'{trial}: verified shutdown')
    except Exception as exc:
        receipt['ownership'] = {'shutdown': 'verified', 'release': 'uncertain',
                                'error': f'{type(exc).__name__}: {exc}'}
        write_new_json(receipt_path, receipt)
        raise
    receipt['ownership'] = {'shutdown': 'verified', 'release': 'released'}
    receipt['stopped'] = stopped
    if extract_saved:
        destination = Path(extract_dir) if extract_dir else (
            PRIVATE / 'extracts' / attempt)
        root = extract(machine / IMG, destination)
        saved = root / 'DESKMATE' / 'QRECORD.FIL'
        if saved.exists():
            data = saved.read_bytes()
            receipt['saved'] = {
                'path': str(saved),
                'size': len(data),
                'sha256': hashlib.sha256(data).hexdigest(),
            }
            analyze = structure_module()
            if analyze is not None:
                try:
                    receipt['structure'] = analyze.summary(data)
                except Exception as exc:
                    receipt['structure_error'] = f'{type(exc).__name__}: {exc}'
        else:
            receipt['saved'] = None
    receipt['finished_at'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
    out = write_new_json(receipt_path, receipt)
    receipt['receipt_path'] = str(out)
    return receipt


_STRUCTURE = None


def structure_module():
    global _STRUCTURE
    if _STRUCTURE is None:
        spec = importlib.util.spec_from_file_location(
            'dialog_structure',
            ROOT / 'experiments' / 'fr01d-filer-index-allocation' / 'structure.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _STRUCTURE = module
    return _STRUCTURE


import draw_floppy  # noqa: E402
