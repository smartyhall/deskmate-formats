"""FR-01 Filer lifecycle trials: one disposable guest, one measured database.

Every trial clones a named stopped parent disk into a private machine
directory, launches the qualified automation build held at zero, replays a
recorded keystroke sequence over the authenticated loopback socket, stops the
guest, and extracts the whole DOS tree for byte comparison.

This is campaign experiment automation, not reusable transport. Guest control
is delegated to `deskmate_formats.automation.client` and the visible/headless
launcher in `tools/86box_launch.py`. Private receipts contain guest bytes and
must stay outside Git.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools' / 'experimental'))

from deskmate_formats.automation.client import Client  # noqa: E402
import dos_copy  # noqa: E402

MACHINES = Path(os.environ.get('DESKMATE_LAB_MACHINES', 'C:/DeskMateLab/machines'))
WORK_ROOT = MACHINES / 'fr01-local'
PRIVATE = ROOT / 'local-results' / 'fr01'
SEVENZIP = Path('C:/Program Files/7-Zip/7z.exe')
PYTHON = Path(sys.executable)
PORT = 8771
SEED = 1
IMG = 'rsx-dos5-working.img'

# Recorded native scancodes (set 1; 0x100 marks an E0 prefix).
ENTER, ESC, TAB, SPACE = 0x1c, 0x01, 0x0f, 0x39
UP, DOWN, LEFT, RIGHT = 0x148, 0x150, 0x14b, 0x14d
CTRL = 0x1d
F1, F2, F3, F4, F5 = 0x3b, 0x3c, 0x3d, 0x3e, 0x3f

PARENTS = {
    'f00': 'rsx-filer-text-20261117-f00',
    'f02': 'rsx-filer-text-20261117-f02',
    'f04': 'rsx-filer-text-20261117-f04',
    'f07': 'rsx-filer-text-20261117-f07',
    'pressure': 'rsx-filer-text-20261117-f-pressure',
    'qrecord-one': 'rsx-filer-text-20261117-f-clean-one',
}


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


# ---------------------------------------------------------------- guest setup

def parent_dir(parent):
    """Resolve a shipped parent, or a stopped machine this campaign produced."""
    if parent.startswith('trial:'):
        path = WORK_ROOT / parent.split(':', 1)[1]
        if not (path / IMG).exists():
            raise FileNotFoundError(f'parent trial machine missing: {path}')
        return path
    return MACHINES / PARENTS[parent]


def clone(parent, trial):
    """Copy a stopped parent machine into this campaign's own working directory."""
    source = parent_dir(parent)
    target = WORK_ROOT / trial
    if target.exists():
        raise FileExistsError(f'{target} already exists; inspect or remove it deliberately')
    target.mkdir(parents=True)
    shutil.copyfile(source / IMG, target / IMG)
    shutil.copyfile(source / '86box.cfg', target / '86box.cfg')
    shutil.copytree(source / 'nvr', target / 'nvr')
    (target / 'automation.token').unlink(missing_ok=True)
    return target


def launch(machine):
    process = subprocess.run(
        [str(PYTHON), str(ROOT / 'tools' / '86box_launch.py'), '--machine', str(machine),
         '--mode', 'headless', '--port', str(PORT), '--seed', str(SEED)],
        capture_output=True, text=True, timeout=180, check=False)
    if process.returncode != 0:
        raise RuntimeError(f'launch failed: {process.stdout.strip()} {process.stderr.strip()}')
    return json.loads(process.stdout)


# ---------------------------------------------------------------- replay

def replay(machine, actions, shots):
    """Run the recorded action list against the held machine."""
    token = machine / 'automation.token'
    records = []
    with Client(token, port=PORT, timeout=60) as client:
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
            elif kind == 'floppy':
                client.floppy(action[1], action[2])
                records.append({'label': action[2], 'floppy': action[1]})
            elif kind == 'copycheck':
                records.append(dos_copy.verify_copy(
                    client, tag=action[1], label=action[2]))
            elif kind == 'snapshot':
                label = action[1]
                source = machine / IMG
                target = PRIVATE / 'snapshots' / f'{label}-{machine.name}.img'
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
                records.append({'label': label, 'snapshot': str(target),
                                'sha256': sha256(target),
                                'ms': client.status()['ms']})
            elif kind == 'mouse':
                client.mouse(action[1], action[2], action[3] if len(action) > 3 else 0)
            elif kind == 'mod':
                client.key('down', action[1])
                client.tap(action[2])
                client.key('up', action[1])
            elif kind == 'shot':
                label = action[1]
                observation, png = client.observe(framebuffer=True)
                path = shots / f'{label}.png'
                path.write_bytes(png)
                records.append({'label': label, 'ms': observation['status']['ms'],
                                'png_sha256': hashlib.sha256(png).hexdigest()})
            else:
                raise ValueError(f'unknown action {kind}')
        status = client.status()
        client.quit()
    return {'actions': len(actions), 'shots': records, 'final_status_ms': status.get('ms')}


def wait_stopped(machine, timeout=120):
    """Wait for the launched process to exit so the image is not copied mid-write."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not (machine / 'automation.token').exists():
            return True
        time.sleep(0.5)
    return False


# ---------------------------------------------------------------- extraction

def extract(image, destination):
    destination.mkdir(parents=True, exist_ok=True)
    result = subprocess.run([str(SEVENZIP), 'x', '-y', f'-o{destination}', str(image)],
                            capture_output=True, text=True, timeout=180, check=False)
    if result.returncode != 0:
        raise RuntimeError(f'extraction failed: {result.stdout[-400:]} {result.stderr[-400:]}')
    return destination


def manifest(root):
    return {str(path.relative_to(root)).replace('\\', '/'): sha256(path)
            for path in sorted(root.rglob('*'))
            if path.is_file() and path.name != 'manifest.json'}


def byte_diff(before, after):
    ranges, start = [], None
    for offset in range(max(len(before), len(after))):
        left = before[offset] if offset < len(before) else None
        right = after[offset] if offset < len(after) else None
        if left != right and start is None:
            start = offset
        elif left == right and start is not None:
            ranges.append([start, offset])
            start = None
    if start is not None:
        ranges.append([start, max(len(before), len(after))])
    return ranges


def database_changes(parent_root, trial_root):
    before_manifest = manifest(parent_root)
    after_manifest = manifest(trial_root)
    changed = sorted(name for name in after_manifest
                     if before_manifest.get(name) != after_manifest[name])
    added = sorted(set(after_manifest) - set(before_manifest))
    removed = sorted(set(before_manifest) - set(after_manifest))
    details = {}
    for name in changed:
        if name.upper().endswith(('.FIL', '.CFG')):
            before = (parent_root / name).read_bytes()
            after = (trial_root / name).read_bytes()
            details[name] = {
                'before_sha256': before_manifest[name],
                'after_sha256': after_manifest[name],
                'before_size': len(before),
                'after_size': len(after),
                'changed_ranges': byte_diff(before, after),
            }
    return {'changed': changed, 'added': added, 'removed': removed,
            'files': len(after_manifest), 'details': details}


# ---------------------------------------------------------------- trials

def boot():
    return [('step', 12000), ('type', 'VER\n'), ('step', 300),
            ('type', 'CD \\DESKMATE\n'), ('step', 300), ('type', 'DESK FILER\n'), ('step', 6000)]


def open_first_listed(extra_down=0):
    """Enter the file list and open the highlighted database."""
    return [('tap', DOWN)] * (1 + extra_down) + [('step', 180), ('tap', ENTER), ('step', 1650)]


def insert(car, serviced, comments=None, fields_to_comments=6):
    steps = [('mod', CTRL, 0x1e), ('step', 500), ('type', car), ('step', 300)]
    for _ in range(fields_to_comments):
        steps += [('tap', TAB), ('step', 100)]
    steps += [('step', 350), ('type', serviced), ('step', 420)]
    return steps


def menu_items(menu, downs=8):
    return [('tap', menu), ('step', 250)] + [('tap', DOWN)] * downs + [('step', 150), ('tap', ENTER), ('step', 1250)]


TRIALS = {
    # Menu and dialog shape probes: no save, no edit.
    'probe-menus': {
        'parent': 'f02',
        'actions': boot() + open_first_listed() + [
            ('tap', F4), ('step', 300), ('shot', 'records-menu'), ('tap', ESC), ('step', 350),
            ('tap', F1), ('step', 300), ('shot', 'file-menu'), ('tap', ESC), ('step', 350),
            ('tap', F2), ('step', 300), ('shot', 'edit-menu'), ('tap', ESC), ('step', 350),
            ('shot', 'form'), ('step', 300), ('tap', ESC), ('step', 1500)],
    },
    # G12a: apply the descriptor the native Sort dialog already carries (Car, Date).
    'g12-sort-existing': {
        'parent': 'f02',
        'actions': boot() + open_first_listed() + menu_items(F4, 9) + [
            ('shot', 'g12-dialog'), ('step', 400),
            ('tap', TAB), ('step', 250), ('tap', TAB), ('step', 250), ('tap', TAB), ('step', 250),
            ('tap', ENTER), ('step', 1900), ('shot', 'g12-sorted'),
            ('tap', ESC), ('step', 1500), ('shot', 'g12-dos')],
    },
    # G11: nonterminal (first physical row) growth, snapshotted before close.
    'g11-preclose': {
        'parent': 'f04',
        'actions': boot() + open_first_listed() + [
            ('mod', CTRL, 0x31), ('step', 600), ('shot', 'g11-first-row'),
            ('tap', TAB), ('step', 250), ('tap', TAB), ('step', 400),
            ('tap', 0x14f), ('step', 300),
            ('type', 'X'), ('step', 500), ('shot', 'g11-dirty'),
            ('snapshot', 'g11-before-close'), ('step', 200),
            ('tap', ESC), ('step', 1600), ('shot', 'g11-after-close')],
    },
    # A three-row clone in insertion order, the base for position and reuse rows.
    'three-row': {
        'parent': 'f02',
        'actions': boot() + open_first_listed() + [
            ('mod', CTRL, 0x1e), ('step', 600), ('type', 'MIKE7Q9'), ('step', 350),
            ('tap', TAB), ('step', 220), ('tap', TAB), ('step', 220), ('type', 'CCC3'), ('step', 500),
            ('shot', 'three-row-entry'),
            ('tap', ESC), ('step', 1700), ('shot', 'three-row-closed')],
    },
    # G12 base: a third row whose Serviced by value sorts ahead of both.
    'sort-base': {
        'parent': 'f02',
        'actions': boot() + open_first_listed() + [
            ('mod', CTRL, 0x1e), ('step', 600), ('type', 'MIKE7Q9'), ('step', 350),
            ('tap', TAB), ('step', 220), ('tap', TAB), ('step', 220), ('type', 'AAA1'), ('step', 500),
            ('shot', 'sort-base-entry'),
            ('tap', ESC), ('step', 1700)],
    },
    # G12: sole Serviced by key, which reverses the Car order of the base.
    'g12-sort-serviced': {
        'parent': 'trial:sort-base',
        'actions': boot() + open_first_listed() + menu_items(F4, 9) + [
            ('shot', 'g12-dialog'), ('step', 300),
            ('tap', TAB), ('step', 200), ('tap', TAB), ('step', 200), ('tap', TAB), ('step', 200),
            ('tap', ENTER), ('step', 600), ('shot', 'g12-cleared'),
            ('tap', TAB), ('step', 200), ('tap', DOWN), ('step', 200), ('tap', DOWN), ('step', 300),
            ('shot', 'g12-field-picked'),
            ('tap', TAB), ('step', 200), ('tap', ENTER), ('step', 600), ('shot', 'g12-key-added'),
            ('tap', TAB), ('step', 200), ('tap', ENTER), ('step', 1900), ('shot', 'g12-sorted'),
            ('tap', ESC), ('step', 1600), ('shot', 'g12-closed')],
    },
    # G12b: verified sole Serviced by key after CLEAR.
    'g12-serviced-key': {
        'parent': 'trial:sort-base',
        'actions': boot() + open_first_listed() + menu_items(F4, 9) + [
            ('tap', TAB), ('step', 200), ('tap', TAB), ('step', 200), ('tap', TAB), ('step', 200),
            ('tap', ENTER), ('step', 700), ('shot', 'g12b-cleared'),
            ('tap', DOWN), ('step', 200), ('tap', DOWN), ('step', 300), ('shot', 'g12b-field-picked'),
            ('tap', TAB), ('step', 200), ('tap', ENTER), ('step', 700), ('shot', 'g12b-key-added'),
            ('tap', TAB), ('step', 200), ('tap', ENTER), ('step', 1900), ('shot', 'g12b-sorted'),
            ('tap', ESC), ('step', 1600)],
    },
    # G15: grow the middle record of the three-row set.
    'g15-middle-grow': {
        'parent': 'trial:three-row',
        'actions': boot() + open_first_listed() + [
            ('mod', CTRL, 0x31), ('step', 600),
            ('tap', TAB), ('step', 220), ('tap', TAB), ('step', 300),
            ('tap', 0x14f), ('step', 250), ('type', '-EXT'), ('step', 500),
            ('shot', 'g15-dirty'), ('tap', ESC), ('step', 1700)],
    },
    # G16: delete the middle record of the three-row set.
    'g16-middle-delete': {
        'parent': 'trial:three-row',
        'actions': boot() + open_first_listed() + [
            ('mod', CTRL, 0x31), ('step', 600), ('shot', 'g16-middle'),
            ('mod', CTRL, 0x20), ('step', 800), ('shot', 'g16-confirm'),
            ('tap', ENTER), ('step', 1200), ('shot', 'g16-deleted'),
            ('tap', ESC), ('step', 1700)],
    },
    # G18: delete the middle row, then insert an equal-length row.
    'g18-reuse-equal': {
        'parent': 'trial:three-row',
        'actions': boot() + open_first_listed() + [
            ('mod', CTRL, 0x31), ('step', 600),
            ('mod', CTRL, 0x20), ('step', 800), ('tap', ENTER), ('step', 1200),
            ('mod', CTRL, 0x1e), ('step', 800), ('type', 'ZETA7Q9'), ('step', 350),
            ('tap', TAB), ('step', 220), ('tap', TAB), ('step', 220), ('type', 'DDD4'), ('step', 500),
            ('shot', 'g18-inserted'), ('tap', ESC), ('step', 1700)],
    },
    # G19: delete the middle row, then insert a row forty bytes longer.
    'g19-reuse-longer': {
        'parent': 'trial:three-row',
        'actions': boot() + open_first_listed() + [
            ('mod', CTRL, 0x31), ('step', 600),
            ('mod', CTRL, 0x20), ('step', 800), ('tap', ENTER), ('step', 1200),
            ('mod', CTRL, 0x1e), ('step', 800), ('type', 'ZETA7Q9'), ('step', 350),
            ('tap', TAB), ('step', 220), ('tap', TAB), ('step', 220), ('type', 'DDD4'), ('step', 400),
            ('tap', TAB), ('step', 250), ('type', 'L' * 40), ('step', 600),
            ('shot', 'g19-inserted'), ('tap', ESC), ('step', 1700)],
    },
    # G12c: three Downs reach Serviced by after CLEAR, confirmed on screen.
    'g12-serviced-verified': {
        'parent': 'trial:sort-base',
        'actions': boot() + open_first_listed() + menu_items(F4, 9) + [
            ('tap', TAB), ('step', 200), ('tap', TAB), ('step', 200), ('tap', TAB), ('step', 200),
            ('tap', ENTER), ('step', 700),
            ('tap', DOWN), ('step', 200), ('tap', DOWN), ('step', 200), ('tap', DOWN), ('step', 300),
            ('shot', 'g12c-field'), ('tap', TAB), ('step', 250), ('tap', ENTER), ('step', 700),
            ('shot', 'g12c-key-added'), ('tap', TAB), ('step', 250), ('tap', ENTER), ('step', 1900),
            ('shot', 'g12c-sorted'), ('tap', ESC), ('step', 1600)],
    },
    # G15b: grow the middle physical row (ALFA2, first in index order).
    'g15b-middle-physical': {
        'parent': 'trial:three-row',
        'actions': boot() + open_first_listed() + [
            ('tap', TAB), ('step', 220), ('tap', TAB), ('step', 300),
            ('tap', 0x14f), ('step', 250), ('type', '-EXT'), ('step', 500),
            ('shot', 'g15b-dirty'), ('tap', ESC), ('step', 1700)],
    },
    # G16b: delete the middle physical row (ALFA2).
    'g16b-middle-physical': {
        'parent': 'trial:three-row',
        'actions': boot() + open_first_listed() + [
            ('shot', 'g16b-target'), ('mod', CTRL, 0x20), ('step', 800),
            ('shot', 'g16b-confirm'), ('tap', ENTER), ('step', 1200), ('shot', 'g16b-deleted'),
            ('tap', ESC), ('step', 1700)],
    },
    # G18b: delete the middle physical row, then insert an equal-length row.
    'g18b-reuse-middle': {
        'parent': 'trial:three-row',
        'actions': boot() + open_first_listed() + [
            ('mod', CTRL, 0x20), ('step', 800), ('tap', ENTER), ('step', 1200),
            ('mod', CTRL, 0x1e), ('step', 800), ('type', 'ZETA7Q9'), ('step', 350),
            ('tap', TAB), ('step', 220), ('tap', TAB), ('step', 220), ('type', 'DDD4'), ('step', 500),
            ('shot', 'g18b-inserted'), ('tap', ESC), ('step', 1700)],
    },
    # G19b: delete the middle physical row, then insert a row forty bytes longer.
    'g19b-reuse-longer': {
        'parent': 'trial:three-row',
        'actions': boot() + open_first_listed() + [
            ('mod', CTRL, 0x20), ('step', 800), ('tap', ENTER), ('step', 1200),
            ('mod', CTRL, 0x1e), ('step', 800), ('type', 'ZETA7Q9'), ('step', 350),
            ('tap', TAB), ('step', 220), ('tap', TAB), ('step', 220),
            ('type', 'D' * 44), ('step', 700),
            ('shot', 'g19b-inserted'), ('tap', ESC), ('step', 1700)],
    },
    # G12d: apply the confirmed sole key (Tab twice from Add to Sort reaches OK).
    'g12-serviced-applied': {
        'parent': 'trial:sort-base',
        'actions': boot() + open_first_listed() + menu_items(F4, 9) + [
            ('tap', TAB), ('step', 200), ('tap', TAB), ('step', 200), ('tap', TAB), ('step', 200),
            ('tap', ENTER), ('step', 700),
            ('tap', DOWN), ('step', 200), ('tap', DOWN), ('step', 200), ('tap', DOWN), ('step', 300),
            ('tap', TAB), ('step', 250), ('tap', ENTER), ('step', 700),
            ('tap', TAB), ('step', 250), ('tap', TAB), ('step', 250),
            ('tap', ENTER), ('step', 1900), ('shot', 'g12d-sorted'),
            ('tap', ESC), ('step', 1700)],
    },
    # G13: calibrated pointer move onto the Equal radio button.
    'g13-pointer-move': {
        'parent': 'f02',
        'actions': [('step', 12000), ('type', 'VER\n'), ('step', 400),
                    ('type', 'MOUSE\n'), ('step', 1200),
                    ('type', 'CD \\DESKMATE\n'), ('step', 300),
                    ('type', 'DESK FILER\n'), ('step', 6000),
                    ('tap', DOWN), ('step', 180), ('tap', ENTER), ('step', 1650),
                    ('tap', F4), ('step', 250)] + [('tap', DOWN)] * 8 + [
                    ('step', 150), ('tap', ENTER), ('step', 1300),
                    ('mouse', -3000, -3000), ('step', 800), ('shot', 'origin'),
                    ('mouse', 9286, 21857), ('step', 1000), ('shot', 'target')],
    },
    # G13: Car equals ZULU7Q9 using the calibrated guest pointer.
    'g13-find-equal-pointer': {
        'parent': 'f02',
        'actions': [('step', 12000), ('type', 'VER\n'), ('step', 400),
                    ('type', 'MOUSE\n'), ('step', 1200),
                    ('type', 'CD \\DESKMATE\n'), ('step', 300),
                    ('type', 'DESK FILER\n'), ('step', 6000),
                    ('tap', DOWN), ('step', 180), ('tap', ENTER), ('step', 1650),
                    ('tap', F4), ('step', 250)] + [('tap', DOWN)] * 8 + [
                    ('step', 150), ('tap', ENTER), ('step', 1300),
                    ('mouse', -3000, -3000), ('step', 700),
                    ('mouse', -7000, -4256), ('step', 900), ('shot', 'g13e-on-equal'),
                    ('mouse', 0, 0, 1), ('step', 250), ('mouse', 0, 0, 0), ('step', 600),
                    ('shot', 'g13e-equal-clicked'),
                    ('mouse', 9040, -920), ('step', 900),
                    ('mouse', 0, 0, 1), ('step', 250), ('mouse', 0, 0, 0), ('step', 500),
                    ('type', 'ZULU7Q9'), ('step', 600), ('shot', 'g13e-value-typed'),
                    ('mouse', -1829, 13459), ('step', 900),
                    ('mouse', 0, 0, 1), ('step', 250), ('mouse', 0, 0, 0), ('step', 1400),
                    ('shot', 'g13e-result'), ('step', 900), ('shot', 'g13e-result-settled')],
    },
    # G13: positive-direction pointer move from the anchored corner onto Equal.
    'g13-equal-click': {
        'parent': 'f02',
        'actions': [('step', 12000), ('type', 'VER\n'), ('step', 400),
                    ('type', 'MOUSE\n'), ('step', 1200),
                    ('type', 'CD \\DESKMATE\n'), ('step', 300),
                    ('type', 'DESK FILER\n'), ('step', 6000),
                    ('tap', DOWN), ('step', 180), ('tap', ENTER), ('step', 1650),
                    ('tap', F4), ('step', 250)] + [('tap', DOWN)] * 8 + [
                    ('step', 150), ('tap', ENTER), ('step', 1300),
                    ('mouse', -3000, -3000), ('step', 800),
                    ('mouse', 2288, 17594), ('step', 1000), ('shot', 'g13c-before-click'),
                    ('mouse', 0, 0, 1), ('step', 300), ('mouse', 0, 0, 0), ('step', 800),
                    ('shot', 'g13c-after-click')],
    },
    # G13 probe: reverse tab from the field list, then select an operator.
    'g13-shifttab': {
        'parent': 'f02',
        'actions': [('step', 12000), ('type', 'VER\n'), ('step', 400),
                    ('type', 'CD \\DESKMATE\n'), ('step', 300),
                    ('type', 'DESK FILER\n'), ('step', 6000),
                    ('tap', DOWN), ('step', 180), ('tap', ENTER), ('step', 1650),
                    ('tap', F4), ('step', 250)] + [('tap', DOWN)] * 8 + [
                    ('step', 150), ('tap', ENTER), ('step', 1300),
                    ('mod', 0x2a, TAB), ('step', 400), ('shot', 'shift-tab'),
                    ('tap', DOWN), ('step', 400), ('shot', 'op-down'),
                    ('tap', SPACE), ('step', 500), ('shot', 'op-space')],
    },
    # G13 calibration: measure how emulator mouse deltas map to guest pixels.
    'g13-mouse-scale': {
        'parent': 'f02',
        'actions': [('step', 12000), ('type', 'VER\n'), ('step', 400),
                    ('type', 'MOUSE\n'), ('step', 1200),
                    ('type', 'CD \\DESKMATE\n'), ('step', 300),
                    ('type', 'DESK FILER\n'), ('step', 6000),
                    ('tap', DOWN), ('step', 180), ('tap', ENTER), ('step', 1650),
                    ('tap', F4), ('step', 250)] + [('tap', DOWN)] * 8 + [
                    ('step', 150), ('tap', ENTER), ('step', 1300),
                    ('mouse', -3000, -3000), ('step', 700), ('shot', 'scale-origin'),
                    ('mouse', 1000, 0), ('step', 700), ('shot', 'scale-x1000'),
                    ('mouse', 0, 1000), ('step', 700), ('shot', 'scale-y1000')],
    },
    # G13 probe: load the shipped DOS mouse driver, then look at the pointer.
    'g13-mouse-probe': {
        'parent': 'f02',
        'actions': [('step', 12000), ('type', 'VER\n'), ('step', 400),
                    ('type', 'MOUSE\n'), ('step', 1200), ('shot', 'mouse-loaded'),
                    ('type', 'CD \\DESKMATE\n'), ('step', 300),
                    ('type', 'DESK FILER\n'), ('step', 6000),
                    ('tap', DOWN), ('step', 180), ('tap', ENTER), ('step', 1650),
                    ('tap', F4), ('step', 250)] + [('tap', DOWN)] * 8 + [
                    ('step', 150), ('tap', ENTER), ('step', 1300), ('shot', 'find-open'),
                    ('mouse', -640, -480), ('step', 600), ('shot', 'pointer-anchored'),
                    ('mouse', 232, 163), ('step', 700), ('shot', 'pointer-equal')],
    },
    'probe-sort-tabmap': {
        'parent': 'f02',
        'actions': boot() + open_first_listed() + menu_items(F4, 9) + [
            ('shot', 'tab0'), ('step', 250),
            ('tap', TAB), ('step', 250), ('shot', 'tab1'),
            ('tap', TAB), ('step', 250), ('shot', 'tab2'),
            ('tap', TAB), ('step', 250), ('shot', 'tab3'),
            ('tap', TAB), ('step', 250), ('shot', 'tab4'),
            ('tap', TAB), ('step', 250), ('shot', 'tab5'),
            ('tap', TAB), ('step', 250), ('shot', 'tab6'),
            ('tap', ESC), ('step', 400), ('tap', ESC), ('step', 1500)],
    },
    'probe-find-keys': {
        'parent': 'f02',
        'actions': boot() + open_first_listed() + menu_items(F4, 8) + [
            ('step', 300), ('type', 'e'), ('step', 500), ('shot', 'key-e'),
            ('type', 'n'), ('step', 400), ('shot', 'key-n'),
            ('type', 'g'), ('step', 400), ('shot', 'key-g'),
            ('type', '='), ('step', 400), ('shot', 'key-equals'),
            ('tap', TAB), ('step', 300), ('type', 'ZULU7Q9'), ('step', 400),
            ('shot', 'typed-after-tab'),
            ('tap', ENTER), ('step', 900), ('shot', 'after-enter')],
    },
    'probe-sort-space': {
        'parent': 'f02',
        'actions': boot() + open_first_listed() + menu_items(F4, 9) + [
            ('step', 300), ('tap', TAB), ('step', 250), ('tap', SPACE), ('step', 500), ('shot', 'space1'),
            ('tap', TAB), ('step', 250), ('tap', SPACE), ('step', 500), ('shot', 'space2'),
            ('tap', TAB), ('step', 250), ('tap', SPACE), ('step', 500), ('shot', 'space3'),
            ('tap', TAB), ('step', 250), ('tap', SPACE), ('step', 500), ('shot', 'space4'),
            ('tap', ESC), ('step', 400), ('shot', 'after-esc'),
            ('tap', ESC), ('step', 1500)],
    },
    'probe-sort-keys': {
        'parent': 'f02',
        'actions': boot() + open_first_listed() + menu_items(F4, 9) + [
            ('step', 300), ('tap', TAB), ('step', 300), ('shot', 'sort-tab1'),
            ('tap', TAB), ('step', 300), ('shot', 'sort-tab2'),
            ('tap', TAB), ('step', 300), ('shot', 'sort-tab3'),
            ('tap', TAB), ('step', 300), ('shot', 'sort-tab4'),
            ('tap', SPACE), ('step', 600), ('shot', 'sort-after-space'),
            ('tap', ESC), ('step', 400), ('shot', 'sort-after-esc'),
            ('tap', ESC), ('step', 1500)],
    },
    'probe-sort': {
        'parent': 'f02',
        'actions': boot() + open_first_listed() + menu_items(F4, 9) + [
            ('shot', 'sort-dialog'), ('step', 400), ('tap', ESC), ('step', 600),
            ('shot', 'sort-cancelled'), ('tap', ESC), ('step', 1500)],
    },
    # G13: a valid conditional Find on a two-record clone.
    'g13-find-equal': {
        'parent': 'f02',
        'actions': boot() + open_first_listed() + menu_items(F4, 8) + [
            ('shot', 'g13-dialog'), ('step', 300),
            ('mouse', -640, -480), ('step', 500),
            ('mouse', 232, 163), ('step', 500), ('shot', 'g13-pointer-equal'),
            ('mouse', 0, 0, 1), ('step', 200), ('mouse', 0, 0, 0), ('step', 400),
            ('shot', 'g13-equal-selected'),
            ('mouse', 190, -8), ('step', 400),
            ('mouse', 0, 0, 1), ('step', 200), ('mouse', 0, 0, 0), ('step', 400),
            ('shot', 'g13-value-focus'),
            ('type', 'ZULU7Q9'), ('step', 500), ('shot', 'g13-value-typed'),
            ('mouse', 25, 117), ('step', 300),
            ('mouse', 0, 0, 1), ('step', 200), ('mouse', 0, 0, 0), ('step', 900),
            ('shot', 'g13-result'), ('step', 900), ('shot', 'g13-result-settled')],
    },
    # G14: a predicate that matches nothing, then cancel.
    'g14-find-none': {
        'parent': 'f02',
        'actions': boot() + open_first_listed() + menu_items(F4, 8) + [
            ('step', 300), ('mouse', -640, -480), ('step', 500),
            ('mouse', 232, 163), ('step', 500),
            ('mouse', 0, 0, 1), ('step', 200), ('mouse', 0, 0, 0), ('step', 400),
            ('mouse', 190, -8), ('step', 400),
            ('mouse', 0, 0, 1), ('step', 200), ('mouse', 0, 0, 0), ('step', 400),
            ('type', 'NOSUCH7'), ('step', 500), ('shot', 'g14-value-typed'),
            ('mouse', 25, 117), ('step', 300),
            ('mouse', 0, 0, 1), ('step', 200), ('mouse', 0, 0, 0), ('step', 900),
            ('shot', 'g14-result'), ('step', 600),
            ('tap', ESC), ('step', 600), ('shot', 'g14-cancelled'),
            ('tap', ESC), ('step', 1500)],
    },
    'probe-find': {
        'parent': 'f02',
        'actions': boot() + open_first_listed() + menu_items(F4, 8) + [
            ('shot', 'find-dialog'), ('step', 300),
            ('tap', TAB), ('step', 300), ('shot', 'find-tab1'),
            ('tap', TAB), ('step', 300), ('shot', 'find-tab2'),
            ('tap', TAB), ('step', 300), ('shot', 'find-tab3'),
            ('tap', DOWN), ('step', 400), ('shot', 'find-operator-down'),
            ('tap', SPACE), ('step', 400), ('shot', 'find-operator-space'),
            ('tap', ESC), ('step', 500), ('tap', ESC), ('step', 1500)],
    },
    # G10 negative control: reopen, read, leave without an edit.
    'g10-f04': {
        'parent': 'f04',
        'actions': boot() + open_first_listed() + [('shot', 'g10-open'), ('step', 800),
                                                   ('shot', 'g10-read'), ('step', 400),
                                                   ('tap', ESC), ('step', 1500),
                                                   ('shot', 'g10-dos')],
    },
    'g10-f07': {
        'parent': 'f07',
        'actions': boot() + open_first_listed() + [('shot', 'g10-f07-open'), ('step', 800),
                                                   ('shot', 'g10-f07-read'), ('step', 400),
                                                   ('tap', ESC), ('step', 1500)],
    },
}


def candidate_floppy():
    """Build a floppy carrying one tool-generated one-record Filer database."""
    sys.path.insert(0, str(ROOT / 'tools' / 'experimental'))
    import draw_floppy
    from deskmate_formats import filer_writer

    empty = (ROOT / 'tests' / 'fixtures' / 'application-generated' / 'filer'
             / 'qrecord-empty.fil').read_bytes()
    candidate = filer_writer.append_record(empty, ['M9K2'])
    target = PRIVATE / 'g21'
    target.mkdir(parents=True, exist_ok=True)
    (target / 'QTOOL.FIL').write_bytes(candidate)
    image = target / 'candidate.img'
    image.write_bytes(draw_floppy.data_floppy({'QTOOL.FIL': candidate}))
    return image, hashlib.sha256(candidate).hexdigest()


def growth_actions(count):
    """Insert `count` short records in one session, then close the form."""
    steps = boot() + open_first_listed()
    for number in range(count):
        car = f'R{number:03d}'
        serviced = f'S{number:03d}'
        steps += [('mod', CTRL, 0x1e), ('step', 320), ('type', car), ('step', 140),
                  ('tap', TAB), ('step', 140), ('tap', TAB), ('step', 140),
                  ('type', serviced), ('step', 260)]
    steps += [('shot', 'growth-final'), ('tap', ESC), ('step', 2200)]
    return steps


TRIALS.setdefault('g17-growth', {'parent': 'trial:three-row',
                                 'actions': growth_actions(172)})

TRIALS['g21-acceptance'] = {
    'parent': 'qrecord-one',
    'prepare': 'candidate-floppy',
    'actions': [('step', 12000), ('type', 'VER\n'), ('step', 400),
                ('floppy', 0, 'PENDING'), ('step', 600)]
               + dos_copy.replace_actions(
                   r'A:\QTOOL.FIL', r'C:\DESKMATE\QRECORD.FIL', tag='G21', shot='g21-copied')
               + [
                ('type', 'CD \\DESKMATE\n'), ('step', 300),
                ('type', 'DESK FILER\n'), ('step', 6000),
                ('type', 'QRECORD.FIL'), ('step', 300), ('tap', DOWN), ('step', 200),
                ('tap', ENTER), ('step', 1800), ('shot', 'g21-opened'),
                ('tap', F4), ('step', 250)] + [('tap', DOWN)] * 10 + [
                ('step', 200), ('tap', ENTER), ('step', 1500), ('shot', 'g21-count'),
                ('tap', ENTER), ('step', 800), ('tap', ESC), ('step', 1800),
                ('shot', 'g21-saved')],
}


def run(name):
    trial = TRIALS[name]
    PRIVATE.mkdir(parents=True, exist_ok=True)
    shots = PRIVATE / 'shots' / name
    shots.mkdir(parents=True, exist_ok=True)
    machine = clone(trial['parent'], name)
    if trial.get('prepare') == 'candidate-floppy':
        image, candidate_sha = candidate_floppy()
        trial = dict(trial)
        trial['actions'] = [(a[0], a[1], str(image)) if a[0] == 'floppy' else a
                            for a in trial['actions']]
    else:
        candidate_sha = None
    receipt = {'trial': name, 'parent': trial['parent'], 'port': PORT,
               'candidate_sha256': candidate_sha,
               'seed': SEED, 'mode': 'headless', 'started': time.strftime('%Y-%m-%dT%H:%M:%S')}
    receipt['launch'] = launch(machine)
    receipt['replay'] = replay(machine, trial['actions'], shots)
    receipt['stopped'] = wait_stopped(machine)
    if not receipt['stopped']:
        raise RuntimeError('emulator did not stop; disk not copied')

    parent_root = PRIVATE / 'parents' / trial['parent'].replace(':', '-')
    if not (parent_root / 'manifest.json').exists():
        extract(parent_dir(trial['parent']) / IMG, parent_root)
        (parent_root / 'manifest.json').write_text(
            json.dumps(manifest(parent_root), indent=1), encoding='utf-8')
    trial_root = extract(machine / IMG, PRIVATE / 'extracts' / name)
    receipt['disk'] = {'before_sha256': sha256(parent_dir(trial['parent']) / IMG),
                       'after_sha256': sha256(machine / IMG)}
    receipt['database'] = database_changes(parent_root, trial_root)
    (PRIVATE / 'receipts').mkdir(exist_ok=True)
    out = PRIVATE / 'receipts' / f'{name}.json'
    out.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    summary = {key: receipt[key] for key in ('trial', 'stopped')}
    summary['changed'] = receipt['database']['changed']
    summary['added'] = receipt['database']['added']
    summary['removed'] = receipt['database']['removed']
    summary['receipt'] = str(out)
    if candidate_sha:
        summary['candidate_sha256'] = candidate_sha
    print(json.dumps(summary, indent=1))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial', nargs='?')
    parser.add_argument('--list', action='store_true')
    args = parser.parse_args(argv)
    if args.list:
        for name, trial in TRIALS.items():
            print(f"{name:24} parent={trial['parent']}")
        return 0
    if not args.trial:
        parser.error('name a trial or use --list')
    return run(args.trial)


if __name__ == '__main__':
    raise SystemExit(main())
