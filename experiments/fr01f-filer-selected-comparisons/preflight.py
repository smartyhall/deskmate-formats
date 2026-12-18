"""Build and verify a fresh FR-01F mouse-ready base from a sealed baseline.

The recorded FR-01D mouse-ready base image is no longer present on the
laboratory host. This script therefore clones the sealed
``applib-001-host-desk305-20261128`` DeskMate 3.05.00 image (never modifying the
sealed baseline) into an FR-01F parent, patches the clone inside the guest to
append the shipped ``C:\\DOS\\MOUSE.COM`` startup line and install the rebuilt,
digest-checked ``MDIAG.COM``, copies the stopped patched image to the campaign's
mouse-ready base, and cold-boots a disposable clone of that base to prove the
driver is resident and the diagnostic record advances.

    PYTHONPATH=src python experiments/fr01f-filer-selected-comparisons/preflight.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# Only a direct script run bootstraps the checkout. Importing this harness as a
# module must not move the package origin or leak the checkout onto sys.path.
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT / 'src'))
    sys.path.insert(0, str(ROOT / 'tools'))
    sys.path.insert(0, str(ROOT / 'tools' / 'experimental'))

import dos_copy  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    'fr01f_dialog_session',
    ROOT / 'experiments' / 'dialog-input-001' / 'session.py')
session = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(session)

from deskmate_formats.lab import resources as lab_resources  # noqa: E402

CAMPAIGN = 'format-fr01f-filer-selected-records'
PRIVATE = Path('C:/DeskMateLab/private-evidence/fr01f-filer-selected-records')
MACHINES = session.MACHINES
LOCAL = MACHINES / 'fr01f-local'
PARENT = LOCAL / 'fr01f-sealed-parent'
BASE = LOCAL / 'fr01f-mouse-base'
SEALED = Path('C:/DeskMateLab/baselines/applib-001-host-desk305-20261128')
SEALED_IMAGE = SEALED / 'applib-001-host.img'
IMG = 'rsx-dos5-working.img'
PORT = 8812
TOKEN = PRIVATE / 'token.txt'
MDIAG_SHA256 = 'b79d1f1379cdde704c2b00c8ca51a837e836476313d0c9969794207c6bbf6066'

session.PRIVATE = PRIVATE
session.WORK_ROOT = LOCAL
session.BASE = PARENT
session.CAMPAIGN = CAMPAIGN
session.PORT = PORT
session.TOKEN = TOKEN


def reserve(machine, attempt, evidence, ttl=1800):
    token = TOKEN.read_text(encoding='utf-8').strip()
    with lab_resources.open_registry(None) as registry:
        reservation = registry.reserve(
            CAMPAIGN, session.CONTROLLER, token,
            instances=[{'name': 'dialog', 'machine': str(machine),
                        'port': PORT, 'disk': None,
                        'evidence': str(evidence)}],
            kind='instances',
            purpose='FR-01F mouse-ready base preflight',
            ttl_seconds=ttl)
        return reservation.id


session.reserve = reserve


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def clean_config():
    text = (SEALED / '86box.cfg').read_text(encoding='utf-8-sig')
    lines = []
    for line in text.splitlines():
        if line.strip().startswith('hdd_01_fn'):
            lines.append(f'hdd_01_fn = {IMG}')
        elif line.strip().startswith('fdd_01_fn'):
            continue
        else:
            lines.append(line)
    return '\r\n'.join(lines) + '\r\n'


def prepare_parent():
    if (PARENT / IMG).exists():
        return
    PARENT.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SEALED_IMAGE, PARENT / IMG)
    (PARENT / '86box.cfg').write_text(clean_config(), encoding='utf-8', newline='')
    if not (PARENT / 'nvr').exists():
        shutil.copytree(SEALED / 'nvr', PARENT / 'nvr')


def build_diagnostic():
    out = PRIVATE / 'mdiag'
    image = PRIVATE / 'mdiag.img'
    builder = ROOT / 'tools' / 'experimental' / 'guest_mouse_diag' / 'build.py'
    subprocess.run([str(Path(sys.executable)), str(builder), '--out', str(out),
                    '--floppy', str(image)], check=True,
                   capture_output=True, text=True)
    program = (out / 'MDIAG.COM').read_bytes()
    actual = hashlib.sha256(program).hexdigest()
    if actual != MDIAG_SHA256:
        raise SystemExit(f'MDIAG.COM digest {actual} does not match {MDIAG_SHA256}')
    return program, actual


def patch_actions(diagnostic_floppy):
    return [
        ('step', 22000), ('type', 'VER\n'), ('step', 600), ('shot', 'dos'),
        ('floppy', 0, str(diagnostic_floppy)), ('step', 600),
    ] + dos_copy.replace_actions(
        r'A:\MDIAG.COM', r'C:\DOS\MDIAG.COM', tag='MDIAG') \
      + dos_copy.replace_actions(
        r'C:\AUTOEXEC.BAT', r'C:\AUTOEXEC.ORI', tag='AUTOEXEC') + [
        ('type', 'ECHO MOUSE>>C:\\AUTOEXEC.BAT\n'), ('step', 700),
        ('type', 'TYPE C:\\AUTOEXEC.BAT\n'), ('step', 900), ('shot', 'autoexec'),
        ('type', 'VER\n'), ('step', 400), ('shot', 'patched'),
    ]


def verify_actions():
    return [
        ('step', 22000), ('type', 'VER\n'), ('step', 600), ('shot', 'dos'),
        ('type', 'TYPE C:\\AUTOEXEC.BAT\n'), ('step', 900), ('shot', 'cold-autoexec'),
        ('type', 'MDIAG\n'), ('step', 1200), ('shot', 'mdiag'),
        ('mousecheck', 'driver-and-pointer'),
    ]


def main():
    PRIVATE.mkdir(parents=True, exist_ok=True)
    prepare_parent()
    program, program_sha = build_diagnostic()
    state = PRIVATE / 'preflight-state.json'
    if not state.exists():
        patch = session.run('preflight-patch',
                            patch_actions(PRIVATE / 'mdiag.img'), headless=False)
        patched_image = Path(patch['machine']) / IMG
        if not patched_image.exists():
            raise SystemExit('patched image is missing')
        BASE.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(patched_image, BASE / IMG)
        (BASE / '86box.cfg').write_text(clean_config(), encoding='utf-8', newline='')
        if not (BASE / 'nvr').exists():
            shutil.copytree(SEALED / 'nvr', BASE / 'nvr')
        state.write_text(json.dumps({
            'patch_attempt': patch['attempt'],
            'patch_receipt': patch.get('receipt_path'),
            'base_image_sha256': sha256_file(BASE / IMG),
            'base_config_sha256': sha256_file(BASE / '86box.cfg'),
            'diagnostic_sha256': program_sha,
        }, indent=2), encoding='utf-8')
    session.BASE = BASE
    verify = session.run('preflight-verify', verify_actions(), headless=False)
    mouse = [record['mouse'] for record in verify['replay']['records']
             if record.get('label') == 'driver-and-pointer']
    summary = {
        'campaign': CAMPAIGN,
        'sealed_baseline': str(SEALED),
        'sealed_image_sha256': sha256_file(SEALED_IMAGE),
        'parent_image_sha256': sha256_file(PARENT / IMG),
        'base_image_sha256': sha256_file(BASE / IMG),
        'base_config_sha256': sha256_file(BASE / '86box.cfg'),
        'diagnostic_sha256': program_sha,
        'patch_receipt': json.loads(state.read_text(encoding='utf-8')).get('patch_receipt'),
        'verify_attempt': verify['attempt'],
        'verify_receipt': verify.get('receipt_path'),
        'verify_emulated_guest_ms': verify.get('emulated_guest_ms'),
        'mouse_checks': mouse,
        'ownership': verify.get('ownership'),
    }
    out = PRIVATE / 'preflight-summary.json'
    out.write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary, indent=2))
    if not mouse or not all(item.get('ok') for item in mouse):
        raise SystemExit('cold-boot mouse readiness failed')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
