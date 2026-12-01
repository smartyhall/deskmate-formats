"""FR-03 Home Organizer container trials: one disposable RSX guest per trial.

Each trial clones a named stopped parent into this campaign's private machine
directory, launches the qualified visible automation build held at zero,
replays one recorded input sequence over the authenticated loopback socket,
stops the guest, and extracts the DOS tree for whole-file comparison.

Campaign experiment automation only. Guest transport is
`deskmate_formats.automation.client`; private receipts contain guest bytes and
stay outside Git.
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

from deskmate_formats.automation.client import Client  # noqa: E402

MACHINES = Path(os.environ.get('DESKMATE_LAB_MACHINES', 'C:/DeskMateLab/machines'))
WORK_ROOT = MACHINES / 'fr03-local'
PRIVATE = ROOT / 'local-results' / 'fr03'
SEVENZIP = Path('C:/Program Files/7-Zip/7z.exe')
PYTHON = Path(sys.executable)
PORT = 8773
SEED = 3
IMG = 'rsx-dos5-working.img'
PARENT = 'rsx-corkboard-20261123'

ENTER, ESC, TAB, SPACE = 0x1c, 0x01, 0x0f, 0x39
UP, DOWN, LEFT, RIGHT = 0x148, 0x150, 0x14b, 0x14d
CTRL = 0x1d
F1, F2, F3, F4, F5, F10 = 0x3b, 0x3c, 0x3d, 0x3e, 0x3f, 0x44


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def clone(trial):
    source, target = MACHINES / PARENT, WORK_ROOT / trial
    if target.exists():
        raise FileExistsError(f'{target} already exists; inspect it deliberately')
    target.mkdir(parents=True)
    shutil.copyfile(source / IMG, target / IMG)
    shutil.copyfile(source / '86box.cfg', target / '86box.cfg')
    shutil.copytree(source / 'nvr', target / 'nvr')
    (target / 'automation.token').unlink(missing_ok=True)
    return target


def launch(machine):
    process = subprocess.run(
        [str(PYTHON), str(ROOT / 'tools' / '86box_launch.py'), '--machine', str(machine),
         '--mode', 'visible', '--port', str(PORT), '--seed', str(SEED)],
        capture_output=True, text=True, timeout=240, check=False)
    if process.returncode != 0:
        raise RuntimeError(f'launch failed: {process.stdout.strip()} {process.stderr.strip()}')
    return json.loads(process.stdout)


def replay(machine, actions, shots):
    token = machine / 'automation.token'
    records = []
    with Client(token, port=PORT, timeout=90) as client:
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
            elif kind == 'ptr':
                client.mouse(action[1], action[2], action[3] if len(action) > 3 else 0)
            elif kind == 'click':
                # Park the pointer at the top-left corner, then move to the target.
                client.mouse(-3000, -3000, 0)
                client.mouse(action[1], action[2], 0)
                client.step(120)
                client.mouse(0, 0, 1)
                client.step(80)
                client.mouse(0, 0, 0)
                records.append({'click': [action[1], action[2]]})
            elif kind == 'shot':
                label = action[1]
                observation, png = client.observe(framebuffer=True)
                path = shots / f'{label}.png'
                path.write_bytes(png)
                try:
                    text = client.text().get('text') or client.text().get('rows')
                except Exception:
                    text = None
                records.append({'label': label, 'ms': observation['status']['ms'],
                                'png_sha256': hashlib.sha256(png).hexdigest(),
                                'text': text})
            elif kind == 'wait':
                client.wait_text(action[1], action[2])
                records.append({'waited_for': action[1]})
            else:
                raise ValueError(f'unknown action {kind}')
        status = client.status()
        client.quit()
    return {'actions': len(actions), 'shots': records, 'final_status_ms': status.get('ms')}


def wait_stopped(machine, timeout=180):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not (machine / 'automation.token').exists():
            return True
        time.sleep(0.5)
    return False


def extract(image, destination):
    destination.mkdir(parents=True, exist_ok=True)
    result = subprocess.run([str(SEVENZIP), 'x', '-y', f'-o{destination}', str(image)],
                            capture_output=True, text=True, timeout=300, check=False)
    if result.returncode != 0:
        raise RuntimeError(f'extraction failed: {result.stdout[-400:]}')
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


def run(trial, actions):
    machine = clone(trial)
    shots = PRIVATE / 'shots' / trial
    shots.mkdir(parents=True, exist_ok=True)
    receipt = {'trial': trial, 'parent': PARENT,
               'parent_image_sha256': sha256(MACHINES / PARENT / IMG)}
    receipt['launch'] = launch(machine)
    receipt['replay'] = replay(machine, actions, shots)
    receipt['stopped'] = wait_stopped(machine)
    receipt['image_sha256'] = sha256(machine / IMG)
    parent = extract(MACHINES / PARENT / IMG, PRIVATE / 'parents' / PARENT)
    child = extract(machine / IMG, PRIVATE / 'trials' / trial)
    before, after = manifest(parent), manifest(child)
    changed = sorted(n for n in after if before.get(n) != after[n])
    receipt['changed'] = changed
    receipt['added'] = sorted(set(after) - set(before))
    receipt['details'] = {}
    for name in changed:
        if name.upper().endswith(('.DB', '.COL', '.CFG', '.FIL', '.CLN', '.ADR')):
            left = (parent / name).read_bytes()
            right = (child / name).read_bytes()
            receipt['details'][name] = {
                'before_sha256': before[name], 'after_sha256': after[name],
                'before_size': len(left), 'after_size': len(right),
                'changed_ranges': byte_diff(left, right)}
    (PRIVATE / f'{trial}.json').write_text(json.dumps(receipt, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: receipt[k] for k in ('trial', 'changed', 'added', 'details')}, indent=1))
    return receipt


# ------------------------------------------------------------------ sequences

def boot_desktop(settle=14000):
    return [('step', settle), ('shot', 'dos'),
            ('type', 'CD \\DESKMATE\n'), ('step', 500),
            ('type', 'DESK\n'), ('step', 9000), ('shot', 'desktop')]


def home_organizer():
    return [('tap', RIGHT), ('step', 400), ('tap', ENTER), ('step', 2500),
            ('shot', 'home-organizer')]


TRIALS = {
    # Pipeline probe: reach the Desktop and Home Organizer, capture the menu.
    'probe-home': boot_desktop() + home_organizer() + [
        ('shot', 'ho-menu'), ('tap', ESC), ('step', 800), ('shot', 'ho-after-esc')],
    # Menu-shape probe: navigate the Home Organizer columns and open panels.
    'probe-ho2': boot_desktop() + home_organizer() + [
        ('step', 4000), ('shot', 'ho-settled'),
        ('tap', DOWN), ('step', 500), ('shot', 'ho-down1'),
        ('tap', DOWN), ('step', 500), ('shot', 'ho-down2'),
        ('tap', RIGHT), ('step', 600), ('shot', 'ho-right1'),
        ('tap', RIGHT), ('step', 600), ('shot', 'ho-right2'),
        ('tap', ESC), ('step', 1200), ('shot', 'ho-esc')],
    # Application-entry probe: open each target application's editor.
    'probe-apps': boot_desktop() + home_organizer() + [
        ('step', 4000), ('tap', ENTER), ('step', 3000), ('shot', 'collections-open'),
        ('tap', ESC), ('step', 1500), ('shot', 'back1'),
        ('tap', DOWN), ('step', 300), ('tap', DOWN), ('step', 300),
        ('tap', DOWN), ('step', 400), ('shot', 'sel-ic'),
        ('tap', ENTER), ('step', 4000), ('shot', 'ic-open'),
        ('tap', ESC), ('step', 1500), ('shot', 'back2'),
        ('tap', RIGHT), ('step', 400), ('tap', RIGHT), ('step', 400),
        ('tap', DOWN), ('step', 250), ('tap', DOWN), ('step', 250),
        ('tap', DOWN), ('step', 250), ('tap', DOWN), ('step', 400), ('shot', 'sel-notebook'),
        ('tap', ENTER), ('step', 4500), ('shot', 'notebook-open'),
        ('tap', ESC), ('step', 1500), ('shot', 'notebook-esc')],
    # Keyboard path probe for the Collections open dialog and Financial Notebook.
    'probe-notebook': boot_desktop() + home_organizer() + [
        ('step', 4000), ('tap', RIGHT), ('step', 500), ('tap', RIGHT), ('step', 500),
        ('tap', DOWN), ('step', 250), ('tap', DOWN), ('step', 250),
        ('tap', DOWN), ('step', 250), ('tap', DOWN), ('step', 500), ('shot', 'nb-selected'),
        ('tap', ENTER), ('step', 5000), ('shot', 'nb-first'),
        ('tap', F3), ('step', 800), ('shot', 'nb-item-menu'),
        ('tap', DOWN), ('step', 300), ('shot', 'nb-item-down1'),
        ('tap', DOWN), ('step', 300), ('shot', 'nb-item-down2'),
        ('tap', ESC), ('step', 800), ('shot', 'nb-menu-esc'),
        ('tap', ESC), ('step', 1200), ('shot', 'nb-esc1'),
        ('tap', ESC), ('step', 2500), ('shot', 'nb-desk')],
    # H13 attempt: begin a new Financial Notebook card through the File menu.
    'h13-add': boot_desktop() + home_organizer() + [
        ('step', 4000), ('tap', RIGHT), ('step', 500), ('tap', RIGHT), ('step', 500),
        ('tap', DOWN), ('step', 250), ('tap', DOWN), ('step', 250),
        ('tap', DOWN), ('step', 250), ('tap', DOWN), ('step', 500),
        ('tap', ENTER), ('step', 5000), ('shot', 'h13-open'),
        ('tap', F1), ('step', 900), ('shot', 'h13-file-menu'),
        ('tap', ESC), ('step', 600),
        ('tap', TAB), ('step', 400), ('shot', 'h13-tab1'),
        ('tap', TAB), ('step', 400), ('shot', 'h13-tab2'),
        ('tap', TAB), ('step', 400), ('shot', 'h13-tab3'),
        ('tap', ESC), ('step', 1200), ('shot', 'h13-esc1'),
        ('tap', ESC), ('step', 2500), ('shot', 'h13-desk')],
    # H15: add one category to the existing LABCOLL collection.
    'h15-category': boot_desktop() + home_organizer() + [
        ('step', 4000), ('tap', ENTER), ('step', 2500),
        ('click', 200, 375), ('step', 900), ('shot', 'h15-selected'),
        ('click', 370, 358), ('step', 3500), ('shot', 'h15-editor'),
        ('click', 106, 127), ('step', 1800), ('shot', 'h15-cat-dialog'),
        ('type', 'LABTWO CATEGORY'), ('step', 500), ('shot', 'h15-cat-typed'),
        ('tap', ENTER), ('step', 1500), ('shot', 'h15-cat-accepted'),
        ('tap', ESC), ('step', 1200), ('shot', 'h15-esc1'),
        ('tap', ESC), ('step', 1500), ('shot', 'h15-esc2'),
        ('tap', ESC), ('step', 2500), ('shot', 'h15-desk')],
    # Collections dialog probe: create a collection through the NEW button.
    'probe-col-new': boot_desktop() + home_organizer() + [
        ('step', 4000), ('tap', ENTER), ('step', 3000),
        ('click', 404, 332), ('step', 1500), ('shot', 'col-new'),
        ('type', 'LABTWO'), ('step', 400), ('shot', 'col-named'),
        ('tap', ENTER), ('step', 2000), ('shot', 'col-after'),
        ('tap', ESC), ('step', 1200), ('shot', 'col-back')],
    # H10: open Home Organizer and leave without an edit.
    'h10-noedit': boot_desktop() + home_organizer() + [
        ('step', 4000), ('shot', 'h10-menu'), ('tap', ESC), ('step', 1500),
        ('shot', 'h10-back'), ('tap', ESC), ('step', 1000), ('shot', 'h10-desk')],
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('trial', choices=sorted(TRIALS) + ['list'])
    args = parser.parse_args()
    if args.trial == 'list':
        print('\n'.join(sorted(TRIALS)))
        return
    run(args.trial, TRIALS[args.trial])


if __name__ == '__main__':
    main()
