"""Qualify mouse readiness for the FR-01B native requalification.

The FR-01B trials were originally performed without the mouse-readiness
preflight that the standing policy requires. This script performs it on a
campaign-owned derivative of the sealed one-record parent and writes the
receipt that ``run_trial.py`` demands before any application experiment.

Steps, each of which must succeed:

1. rebuild the committed ``MDIAG.COM`` diagnostic and verify its published
   digest instead of copying an unverified binary;
2. refuse anything but the reviewed installed controller — the whole-package
   `package-tree-sha256-v1` identity and the measured execution closure, with the
   campaign package tree compared against the installation and only the Filer
   writer permitted to differ — or a launcher without the PR #276
   default-registry resolution; neither is replaced or bypassed here;
3. clone the sealed parent into this campaign's own working directory
   (a sealed baseline is never modified);
4. within the guest, back up ``AUTOEXEC.BAT``, append the shipped
   ``C:\\DOS\\MOUSE.COM`` so the driver loads at boot, and install ``MDIAG.COM``;
5. **cold boot** the clone again and, before any application starts, prove the
   driver is resident (``INT 33h`` present, diagnostic ticks advancing) and
   measure the pointer's per-axis response with the qualified facility;
6. write the version-3 receipt bound to the campaign, the checked-out branch,
   the controller source commit, scheme, installation digest and verified
   origin, the verified execution route (closure scheme, entry modules, module
   count, closure digest and the one permitted difference), the base trial, the
   sealed ancestor, the disk digest, the boot configuration and NVRAM, the
   launcher and the diagnostic, and mark it as measured evidence, so it cannot
   stand in for another campaign, branch, controller revision, execution route
   or parent. The script re-runs the contract on its own receipt before writing
   it.

    python preflight.py --controller <name> --token-file <path>

The full session receipts and captures stay in the private campaign tree; the
sanitized receipt is written beside them for publication. A reservation is
released only after the process is verified stopped; an uncertain stop leaves
it held.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT / 'local-results' / 'fr01b'
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools' / 'experimental'))

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    'fr01b_run_trial', Path(__file__).with_name('run_trial.py'))
campaign = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(campaign)
fr01 = campaign.fr01
from deskmate_formats.automation.client import Client  # noqa: E402
from deskmate_formats.automation.pointer import (  # noqa: E402
    MemoryMouseOracle, Pointer, PointerError)
import dos_copy  # noqa: E402

MDIAG_SHA256 = 'b79d1f1379cdde704c2b00c8ca51a837e836476313d0c9969794207c6bbf6066'
EVIDENCE = campaign.REQUALIFICATION / 'preflight'


def build_diagnostic():
    """Rebuild MDIAG.COM and its one-file floppy, refusing an unexpected binary."""
    out = EVIDENCE / 'mdiag'
    image = EVIDENCE / 'mdiag.img'
    builder = ROOT / 'tools' / 'experimental' / 'guest_mouse_diag' / 'build.py'
    subprocess.run([str(Path(sys.executable)), str(builder), '--out', str(out),
                    '--floppy', str(image)], check=True, capture_output=True, text=True)
    program = (out / 'MDIAG.COM').read_bytes()
    actual = hashlib.sha256(program).hexdigest()
    if actual != MDIAG_SHA256:
        raise SystemExit(f'MDIAG.COM digest {actual} does not match the published '
                         f'{MDIAG_SHA256}; refusing to use an unverified diagnostic')
    return out / 'MDIAG.COM', image, actual


def patch_actions(image):
    """Install the diagnostic and load the shipped driver at boot."""
    return [
        ('step', 22000), ('type', 'VER\n'), ('step', 600), ('shot', 'dos'),
        ('floppy', 0, str(image)), ('step', 600),
    ] + dos_copy.replace_actions(
        r'A:\MDIAG.COM', r'C:\DOS\MDIAG.COM', tag='MDIAG') \
      + dos_copy.replace_actions(
        r'C:\AUTOEXEC.BAT', r'C:\AUTOEXEC.ORI', tag='AUTOEXEC') + [
        ('type', 'ECHO MOUSE>>C:\\AUTOEXEC.BAT\n'), ('step', 700),
        ('type', 'TYPE C:\\AUTOEXEC.BAT\n'), ('step', 900), ('shot', 'autoexec'),
        ('type', 'VER\n'), ('step', 400), ('shot', 'patched'),
        # 86Box persists an attached floppy path in 86box.cfg. Eject before the
        # session ends, or the next launch is refused because the configuration
        # references a writable image outside this reservation's machine.
        ('eject', 0), ('step', 600), ('shot', 'ejected'),
    ]


def verify_actions():
    """Cold boot, then load the resident diagnostic from the DOS prompt."""
    return [
        ('step', 22000), ('type', 'VER\n'), ('step', 600),
        ('type', 'TYPE C:\\AUTOEXEC.BAT\n'), ('step', 900), ('shot', 'cold-autoexec'),
        ('type', 'MDIAG\n'), ('step', 1200), ('shot', 'mdiag'),
        ('mouseverify', 'driver-and-pointer'),
    ]


def verify_pointer(client):
    """Prove driver residency, then measure the pointer response per axis."""
    try:
        oracle = MemoryMouseOracle.discover(client)
        live = oracle.verify_live()
    except (PointerError, OSError, ValueError) as exc:
        return {'ok': False, 'error': f'{type(exc).__name__}: {exc}'}
    result = {'live': live, 'driver_resident': live['ticks_delta'] > 0}
    pointer = Pointer(client, oracle=oracle, press_ms=200)
    try:
        origin = pointer.home()
        calibration = pointer.calibrate()
    except (PointerError, OSError, ValueError) as exc:
        result['ok'] = False
        result['error'] = f'{type(exc).__name__}: {exc}'
        return result
    payload = calibration.as_dict()
    result['ok'] = bool(result['driver_resident'] and payload.get('curves'))
    result['home'] = origin
    result['calibration'] = {'ok': bool(payload.get('curves')),
                             'ratio': payload.get('x_ratio'),
                             'y_ratio': payload.get('y_ratio'),
                             'curves': payload.get('curves'),
                             'screen': payload.get('screen'),
                             'clamp': payload.get('clamp'),
                             'skipped': payload.get('skipped'),
                             'spread': payload.get('spread'),
                             'emulated_ms': payload.get('emulated_ms')}
    sample = pointer.oracle.read()
    result['post_calibration_sample'] = sample
    return result


def replay(machine, actions, shots):
    token = machine / 'automation.token'
    records = []
    with Client(token, port=campaign.PORT, timeout=60) as client:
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
            elif kind == 'eject':
                client.floppy(action[1])
            elif kind == 'shot':
                label = action[1]
                observation, png = client.observe(framebuffer=True)
                path = shots / f'{label}.png'
                path.write_bytes(png)
                records.append({'label': label, 'ms': observation['status']['ms'],
                                'png_sha256': hashlib.sha256(png).hexdigest()})
            elif kind == 'mouseverify':
                check = verify_pointer(client)
                records.append({'label': action[1], 'check': check})
                if not check['ok']:
                    raise RuntimeError(f'mouse readiness failed: {check}')
            elif kind == 'copycheck':
                records.append(dos_copy.verify_copy(
                    client, tag=action[1], label=action[2]))
            else:
                raise ValueError(f'unknown action {kind}')
        status = client.status()
        client.quit()
    return {'shots': records, 'final_status_ms': status.get('ms')}


def _write_session(receipt, purpose):
    out = EVIDENCE / f'{purpose}-session.json'
    out.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    return out


def run_session(machine, actions, shots, args, *, purpose):
    evidence = EVIDENCE / f'{purpose}-reservation.json'
    evidence.parent.mkdir(parents=True, exist_ok=True)
    args.reservation = None
    reservation = campaign.reserve(machine, args, evidence)
    args.reservation = reservation
    receipt = {'purpose': purpose, 'reservation': reservation}
    receipt['launcher'] = campaign.launcher_identity()
    try:
        launched = campaign.launch_registered(args)
        problems = campaign.launch_problems(launched, reservation=reservation,
                                            instance=args.instance, port=args.port)
        if problems:
            raise RuntimeError('the launched process identity is uncertain:\n  '
                               + '\n  '.join(problems))
        receipt['launch'] = launched
        receipt['replay'] = replay(machine, actions, shots)
    except BaseException as exc:
        receipt['ownership'] = {'shutdown': 'not attempted', 'release': 'held',
                                'error': f'{type(exc).__name__}: {exc}'}
        _write_session(receipt, purpose)
        raise
    try:
        campaign.lab_launch.shutdown(None, campaign=args.campaign,
                                     controller=args.controller,
                                     token_file=Path(args.token_file),
                                     reservation=reservation,
                                     instance=args.instance)
    except Exception as exc:
        receipt['ownership'] = {'shutdown': 'failed', 'release': 'held',
                                'error': f'{type(exc).__name__}: {exc}'}
        _write_session(receipt, purpose)
        raise
    stopped = fr01.wait_stopped(machine)
    if not stopped:
        receipt['ownership'] = {'shutdown': 'unverified', 'release': 'held'}
        receipt['stopped'] = False
        _write_session(receipt, purpose)
        raise RuntimeError('emulator did not stop; reservation held and the base image '
                           'was not copied')
    try:
        state = campaign.release_after_stop(
            stopped, lambda: campaign.release(
                reservation, args, f'mouse preflight {purpose}: verified shutdown'))
    except Exception as exc:
        receipt['ownership'] = {'shutdown': 'verified', 'release': 'uncertain',
                                'error': f'{type(exc).__name__}: {exc}'}
        _write_session(receipt, purpose)
        raise
    receipt['ownership'] = {'shutdown': 'verified', 'release': state}
    receipt['stopped'] = stopped
    receipt['session'] = str(_write_session(receipt, purpose))
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--campaign', default=campaign.CAMPAIGN)
    parser.add_argument('--controller', required=True)
    parser.add_argument('--token-file', type=Path, required=True)
    parser.add_argument('--instance', default='fr01b-preflight')
    parser.add_argument('--ttl', type=float, default=1800)
    parser.add_argument('--port', type=int, default=campaign.PORT)
    args = parser.parse_args(argv)
    args.reservation = None
    branch = campaign.current_branch()
    problems = campaign.registration_problems(args.campaign, branch)
    if problems:
        raise SystemExit('campaign registration check failed:\n  ' + '\n  '.join(problems))
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    shots = EVIDENCE / 'shots'
    shots.mkdir(parents=True, exist_ok=True)
    program, image, program_sha256 = build_diagnostic()
    identity = campaign.launcher_identity()
    problems = campaign.launcher_problems(identity)
    if problems:
        raise SystemExit('launcher identity check failed:\n  ' + '\n  '.join(problems))
    report = campaign.controller_report()
    route, problems = campaign.controller_check(report)
    if problems:
        raise SystemExit('installed controller identity check failed:\n  '
                         + '\n  '.join(problems))
    controller = campaign.installed_controller(report, route)
    platform_build = fr01.parent_dir('qrecord-one') / fr01.IMG
    base = fr01.WORK_ROOT / campaign.BASE_NAME
    if not base.exists():
        base = fr01.clone('qrecord-one', campaign.BASE_NAME)
    patch_receipt = run_session(base, patch_actions(image),
                                shots, args, purpose='patch')
    verify_receipt = run_session(base, verify_actions(), shots, args, purpose='verify')
    check = next(record['check'] for record in verify_receipt['replay']['shots']
                 if record['label'] == 'driver-and-pointer')
    calibration = check['calibration']
    receipt = {
        'kind': campaign.PREFLIGHT_KIND,
        'version': campaign.PREFLIGHT_VERSION,
        'campaign': campaign.CAMPAIGN,
        'branch': branch,
        'evidence_kind': campaign.EVIDENCE_KIND,
        'created_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'ok': bool(check['ok'] and calibration['ok']),
        'base': {'trial': campaign.BASE_PARENT,
                 'name': campaign.BASE_NAME,
                 'parent': campaign.SEALED_PARENT,
                 'image': fr01.IMG,
                 'sha256': fr01.sha256(base / fr01.IMG),
                 'machine_sha256': campaign.machine_sha256(base),
                 'config_sha256': campaign.sha256_file(base / '86box.cfg')},
        'platform_parent_sha256': fr01.sha256(platform_build),
        'launcher': identity,
        'controller': controller,
        'diagnostic': {'program': program.name, 'sha256': program_sha256,
                       'source': 'tools/experimental/guest_mouse_diag'},
        'driver': {'name': 'Logitech Mouse 6.00',
                   'file': 'C:\\DOS\\MOUSE.COM',
                   'startup': 'appended to C:\\AUTOEXEC.BAT in this campaign-owned clone',
                   'resident': check.get('driver_resident') is True,
                   'int33_present': check.get('driver_resident') is True,
                   'int33_evidence': ('MDIAG.COM refuses to install its record unless '
                                      'INT 33h function 0 returns FFFFh, and the record '
                                      'was found and advanced'),
                   'evidence': 'MDIAG001 record advancing under the driver',
                   'sample': check.get('live', {}).get('sample')},
        'pointer': {'live': check.get('live'),
                    'home': check.get('home'),
                    'calibration': calibration,
                    'post_calibration_sample': check.get('post_calibration_sample')},
        'sessions': {'patch': patch_receipt.get('reservation'),
                     'verify': verify_receipt.get('reservation'),
                     'patch_receipt': patch_receipt.get('session'),
                     'verify_receipt': verify_receipt.get('session')},
        'sealed_baseline_modified': False,
    }
    problems = campaign.preflight_problems(
        receipt, base_sha256=receipt['base']['sha256'],
        base_machine_sha256=receipt['base']['machine_sha256'],
        base_trial=campaign.BASE_PARENT, launcher=identity,
        branch=branch, controller=controller, route=route)
    if problems:
        raise SystemExit('the measured receipt does not satisfy its own contract:\n  '
                         + '\n  '.join(problems))
    out = EVIDENCE / 'mouse-readiness.json'
    out.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    sanitized = {
        'kind': receipt['kind'], 'version': receipt['version'],
        'campaign': receipt['campaign'], 'branch': receipt['branch'],
        'evidence_kind': receipt['evidence_kind'],
        'created_at': receipt['created_at'],
        'ok': receipt['ok'],
        'controller': {key: controller[key] for key in
                       ('source_commit', 'identity_scheme', 'installation_digest',
                        'module_count', 'wheel_sha256', 'origin_kind', 'verdict',
                        'execution_route')},
        'base': receipt['base'],
        'driver': {key: receipt['driver'][key]
                   for key in ('name', 'file', 'startup', 'resident', 'int33_present',
                               'int33_evidence')},
        'pointer': {'live': {'ticks_delta': receipt['pointer']['live']['ticks_delta'],
                             'emulated_ms': receipt['pointer']['live']['emulated_ms'],
                             'sample': receipt['pointer']['live']['sample']},
                    'calibration': receipt['pointer']['calibration']},
        'diagnostic': receipt['diagnostic'],
        'sealed_baseline_modified': False,
    }
    (EVIDENCE / 'mouse-readiness.sanitized.json').write_text(
        json.dumps(sanitized, indent=1), encoding='utf-8')
    print(json.dumps(sanitized, indent=1))
    return 0 if receipt['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
