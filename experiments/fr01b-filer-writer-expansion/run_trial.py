"""FR-01B native acceptance trials for the Filer writer.

Each trial clones a stopped mouse-ready parent, optionally copies a candidate
database over `QRECORD.FIL` from a virtual floppy, opens it in native Filer,
checks Records -> Count, closes with Escape and extracts the whole DOS tree.

Two gates run before any application experiment, because the original five
trials were performed without them:

1. **Mouse readiness.** ``--preflight`` names a receipt written by
   ``preflight.py`` for the exact base image a trial clones. It must show a
   resident guest driver, a live diagnostic and a completed per-axis pointer
   calibration. Every session additionally re-proves the resident diagnostic is
   advancing *before* the application action list runs, and the trial aborts if
   it is not.
2. **Launcher identity.** The launcher module Python actually imported is
   hashed and inspected for the default-registry resolution that PR #276 added.
   A stale installed wheel is refused rather than worked around, and the
   identity is recorded in the receipt.

Registration is not optional: an emulator is only requested under a registry
reservation created by this campaign, launched through
``deskmate_formats.lab.launch.launch``. The transport, clone, extraction and
whole-tree comparison helpers are the qualified FR-01 campaign automation
(`experiments/fr01-filer-lifecycle/run_trial.py`).
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import inspect
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools' / 'experimental'))
sys.path.insert(0, str(ROOT / 'experiments' / 'fr01-filer-lifecycle'))

import run_trial as fr01  # noqa: E402
import draw_floppy  # noqa: E402

import deskmate_formats  # noqa: E402
from deskmate_formats import filer, filer_writer  # noqa: E402
from deskmate_formats.automation.client import Client  # noqa: E402
from deskmate_formats.automation.pointer import MemoryMouseOracle, PointerError  # noqa: E402
from deskmate_formats.lab import launch as lab_launch  # noqa: E402
from deskmate_formats.lab import launcher as lab_launcher  # noqa: E402
from deskmate_formats.lab import resources as lab_resources  # noqa: E402

PORT = 8791
PRIVATE = ROOT / 'local-results' / 'fr01b'
fr01.PORT = PORT
fr01.PRIVATE = PRIVATE
fr01.WORK_ROOT = fr01.MACHINES / 'fr01b-local'

FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated' / 'filer'
CAMPAIGN = 'format-fr01b-filer-writer-expansion'
PREFLIGHT_KIND = 'fr01b-mouse-readiness'
#: Corrected base: a campaign-owned clone of the sealed one-record parent with
#: the shipped guest mouse driver loaded at boot and MDIAG installed.
BASE_PARENT = 'trial:fr01b-mouse-base'
BASE_NAME = 'fr01b-mouse-base'


def empty():
    return (FIXTURES / 'qrecord-empty.fil').read_bytes()


def one():
    return (FIXTURES / 'qrecord-one.fil').read_bytes()


def copy_and_open(name):
    """Overwrite the parent's QRECORD.FIL from A: and open it in Filer."""
    return [('step', 22000), ('type', 'VER\n'), ('step', 600), ('shot', 'dos'),
            ('floppy', 0, 'PENDING'), ('step', 600),
            (f'type', f'COPY A:\\{name} C:\\DESKMATE\\QRECORD.FIL\n'), ('step', 900),
            ('type', 'Y\n'), ('step', 1800), ('shot', 'copied'),
            ('type', 'CD \\DESKMATE\n'), ('step', 300),
            ('type', 'MDIAG\n'), ('step', 900),
            ('mousecheck', 'session-preflight'),
            ('type', 'DESK FILER\n'), ('step', 6000),
            ('type', 'QRECORD.FIL'), ('step', 300), ('tap', fr01.DOWN), ('step', 200),
            ('tap', fr01.ENTER), ('step', 1800), ('shot', 'opened'),
            ('tap', fr01.F4), ('step', 250)] + [('tap', fr01.DOWN)] * 10 + [
            ('step', 200), ('tap', fr01.ENTER), ('step', 1500), ('shot', 'count'),
            ('tap', fr01.ENTER), ('step', 800), ('tap', fr01.ESC), ('step', 1800),
            ('shot', 'saved')]


def open_and_close_only():
    """Negative control: open the base's own one-record file, Count, close."""
    return [('step', 22000), ('type', 'VER\n'), ('step', 400),
            ('type', 'CD \\DESKMATE\n'), ('step', 300),
            ('type', 'MDIAG\n'), ('step', 900),
            ('mousecheck', 'session-preflight'),
            ('type', 'DESK FILER\n'), ('step', 6000),
            ('type', 'QRECORD.FIL'), ('step', 300), ('tap', fr01.DOWN), ('step', 200),
            ('tap', fr01.ENTER), ('step', 1800), ('shot', 'opened'),
            ('tap', fr01.F4), ('step', 250)] + [('tap', fr01.DOWN)] * 10 + [
            ('step', 200), ('tap', fr01.ENTER), ('step', 1500), ('shot', 'count'),
            ('tap', fr01.ENTER), ('step', 800), ('tap', fr01.ESC), ('step', 1800),
            ('shot', 'saved')]


TRIALS = {
    # A0: negative control on the native one-record file, no candidate.
    'a0-control': {'parent': BASE_PARENT, 'actions': open_and_close_only()},
    # A1: writer appends a second record whose key sorts after the existing one.
    'a1-second-after': {'parent': BASE_PARENT, 'actions': copy_and_open('QSECOND.FIL')},
    # A2: writer appends a third record, built from the one-record native parent.
    'a2-third-after': {'parent': BASE_PARENT, 'actions': copy_and_open('QTHIRD.FIL')},
    # A3: writer inserts a tuple at position 0, shifting the existing tuple.
    'a3-first-before': {'parent': BASE_PARENT, 'actions': copy_and_open('QFIRST.FIL')},
    # A4: writer appends a record whose key equals the existing one.
    'a4-duplicate-key': {'parent': BASE_PARENT, 'actions': copy_and_open('QDUP.FIL')},
}


def build_candidate(fields, parent, *, index_position):
    source = parent()
    return filer_writer.append_record(source, fields, index_position=index_position)


def candidate_set(name):
    """Return {DOS name: bytes} for the requested trial."""
    if name == 'a1-second-after':
        return {'QSECOND.FIL': build_candidate(['M9K2'], one, index_position=1)}
    if name == 'a2-third-after':
        two = build_candidate(['M9K2'], one, index_position=1)
        return {'QTHIRD.FIL': build_candidate(['Z9Q5'], lambda: two, index_position=2)}
    if name == 'a3-first-before':
        return {'QFIRST.FIL': build_candidate(['A1B2'], one, index_position=0)}
    if name == 'a4-duplicate-key':
        return {'QDUP.FIL': build_candidate(['F7Q9'], one, index_position=1)}
    raise KeyError(name)


# ---------------------------------------------------------------- gates

def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def launcher_identity():
    """Identity of the launcher implementation this interpreter actually loads."""
    source = inspect.getsource(lab_launch.launch)
    return {
        'launch_module': str(Path(lab_launch.__file__).resolve()),
        'launch_module_sha256': sha256_file(lab_launch.__file__),
        'launcher_module': str(Path(lab_launcher.__file__).resolve()),
        'launcher_module_sha256': sha256_file(lab_launcher.__file__),
        'resolves_default_registry': 'default_registry()' in source,
        'package_module': str(Path(deskmate_formats.__file__).resolve()),
        'recorded_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
    }


def launcher_problems(identity):
    """Refuse a launcher that predates the integrated default-registry correction."""
    problems = []
    if identity.get('resolves_default_registry') is not True:
        problems.append('the imported launch() does not resolve the default registry '
                        '(PR #276 correction absent); refusing to request an emulator')
    if not Path(identity.get('launch_module', '')).is_file():
        problems.append('the imported launch module has no readable file')
    return problems


def preflight_problems(receipt, *, base_sha256):
    """Validate a mouse-readiness receipt against the base image a trial clones."""
    if not isinstance(receipt, dict):
        return ['preflight receipt is not a JSON object']
    problems = []
    if receipt.get('kind') != PREFLIGHT_KIND:
        problems.append(f"preflight kind is {receipt.get('kind')!r}, expected {PREFLIGHT_KIND!r}")
    if receipt.get('ok') is not True:
        problems.append('preflight receipt is not marked ok')
    base = receipt.get('base') or {}
    if base.get('sha256') != base_sha256:
        problems.append('preflight receipt was measured on a different base image '
                        f"({base.get('sha256')!r} != {base_sha256!r})")
    driver = receipt.get('driver') or {}
    if driver.get('resident') is not True:
        problems.append('preflight did not observe a resident guest mouse driver')
    if driver.get('int33_present') is not True:
        problems.append('preflight did not observe INT 33h present')
    if not driver.get('name'):
        problems.append('preflight did not record the driver identity')
    pointer = receipt.get('pointer') or {}
    live = pointer.get('live') or {}
    delta = live.get('ticks_delta')
    if not isinstance(delta, int) or delta <= 0:
        problems.append('preflight did not observe an advancing guest diagnostic')
    calibration = pointer.get('calibration') or {}
    if calibration.get('ok') is not True:
        problems.append('preflight pointer calibration did not complete')
    curves = calibration.get('curves') or {}
    for axis in ('x', 'y'):
        if not curves.get(axis):
            problems.append(f'preflight pointer calibration has no {axis} curve')
    return problems


def load_preflight(path, *, base_sha256):
    path = Path(path)
    if not path.is_file():
        raise SystemExit(f'mouse-readiness preflight receipt not found: {path}')
    try:
        receipt = json.loads(path.read_text(encoding='utf-8'))
    except ValueError as exc:
        raise SystemExit(f'preflight receipt is not valid JSON: {exc}')
    problems = preflight_problems(receipt, base_sha256=base_sha256)
    if problems:
        raise SystemExit('mouse-readiness preflight is not satisfied:\n  '
                         + '\n  '.join(problems))
    return receipt


def mouse_session(client):
    """Prove the resident diagnostic is advancing in this live session."""
    try:
        oracle = MemoryMouseOracle.discover(client)
        live = oracle.verify_live()
    except (PointerError, OSError, ValueError) as exc:
        return {'ok': False, 'error': f'{type(exc).__name__}: {exc}'}
    return {'ok': live['ticks_delta'] > 0,
            'address': hex(oracle.address),
            'ticks_delta': live['ticks_delta'],
            'emulated_ms': live['emulated_ms'],
            'sample': live['sample']}


# ---------------------------------------------------------------- replay

def replay(machine, actions, shots):
    """Run the action list, including the in-session mouse readiness check."""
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
            elif kind == 'snapshot':
                label = action[1]
                source = machine / fr01.IMG
                target = PRIVATE / 'snapshots' / f'{label}-{machine.name}.img'
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.read_bytes())
                records.append({'label': label, 'snapshot': str(target),
                                'sha256': fr01.sha256(target),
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
            elif kind == 'mousecheck':
                check = mouse_session(client)
                records.append({'label': action[1], 'mouse': check})
                if not check['ok']:
                    raise RuntimeError(
                        'in-session mouse readiness failed before the application '
                        f'action list: {check}')
            else:
                raise ValueError(f'unknown action {kind}')
        status = client.status()
        client.quit()
    return {'actions': len(actions), 'shots': records, 'final_status_ms': status.get('ms')}


# ---------------------------------------------------------------- ownership

def reserve(machine, args, evidence):
    token = Path(args.token_file).read_text(encoding='utf-8').strip()
    with lab_resources.open_registry(None) as registry:
        reservation = registry.reserve(
            args.campaign, args.controller, token,
            instances=[{'name': args.instance, 'machine': str(machine),
                        'port': args.port, 'disk': None,
                        'evidence': str(evidence)}],
            kind='instances',
            purpose=f'{CAMPAIGN} native acceptance requalification',
            ttl_seconds=args.ttl)
        return reservation.id


def release(reservation, args, reason):
    token = Path(args.token_file).read_text(encoding='utf-8').strip()
    with lab_resources.open_registry(None) as registry:
        registry.release(reservation, campaign=args.campaign,
                         controller=args.controller, token=token, reason=reason)


def launch_registered(args):
    """Launch through the corrected registry-aware launcher (default registry)."""
    return lab_launch.launch(
        None,  # None exercises the PR #276 default-registry resolution
        campaign=args.campaign, controller=args.controller,
        token_file=Path(args.token_file), reservation=args.reservation,
        instance=args.instance, mode='headless', seed=fr01.SEED, timeout=180)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial', nargs='?')
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--preflight', type=Path,
                        help='mouse-readiness receipt for the base image')
    parser.add_argument('--campaign', default=CAMPAIGN)
    parser.add_argument('--controller')
    parser.add_argument('--token-file', type=Path)
    parser.add_argument('--reservation',
                        help='use an existing reservation instead of creating one')
    parser.add_argument('--instance', default='fr01b-trial')
    parser.add_argument('--port', type=int, default=PORT)
    parser.add_argument('--ttl', type=float, default=1800)
    args = parser.parse_args(argv)
    if args.list:
        for name, trial in TRIALS.items():
            print(f'{name:20} parent={trial["parent"]}')
        print(f'preflight required: yes ({PREFLIGHT_KIND}); base={BASE_NAME}')
        return 0
    if not args.trial:
        parser.error('a trial name is required unless --list is given')
    if args.trial not in TRIALS:
        parser.error(f'unknown trial {args.trial!r}')
    if args.preflight is None:
        parser.error('--preflight is required: no application experiment runs '
                     'without the mouse-readiness gate')
    missing = [flag for flag, value in
               (('--controller', args.controller), ('--token-file', args.token_file))
               if not value]
    if missing:
        parser.error('registry ownership credentials are required; missing '
                     + ', '.join(missing))
    base_sha256 = fr01.sha256(fr01.parent_dir(TRIALS[args.trial]['parent']) / fr01.IMG)
    preflight = load_preflight(args.preflight, base_sha256=base_sha256)
    identity = launcher_identity()
    problems = launcher_problems(identity)
    if problems:
        raise SystemExit('launcher identity check failed:\n  ' + '\n  '.join(problems))

    trial = dict(TRIALS[args.trial])
    PRIVATE.mkdir(parents=True, exist_ok=True)
    shots = PRIVATE / 'shots' / args.trial
    shots.mkdir(parents=True, exist_ok=True)
    machine = fr01.clone(trial['parent'], args.trial)
    candidates = {}
    if args.trial != 'a0-control':
        candidates = candidate_set(args.trial)
        image_dir = PRIVATE / 'candidates' / args.trial
        image_dir.mkdir(parents=True, exist_ok=True)
        for filename, data in candidates.items():
            (image_dir / filename).write_bytes(data)
        image = image_dir / 'candidate.img'
        image.write_bytes(draw_floppy.data_floppy(candidates))
        trial['actions'] = [(a[0], a[1], str(image)) if a[0] == 'floppy' else a
                            for a in trial['actions']]
    receipt = {'trial': args.trial, 'parent': trial['parent'], 'port': args.port,
               'preflight': {'path': str(args.preflight.resolve()),
                             'kind': preflight.get('kind'),
                             'base_sha256': preflight.get('base', {}).get('sha256'),
                             'driver': preflight.get('driver')},
               'launcher': identity,
               'candidates': {name: {'size': len(data),
                                     'sha256': hashlib.sha256(data).hexdigest()}
                              for name, data in candidates.items()}}
    evidence = PRIVATE / 'receipts' / f'{args.trial}-reservation.json'
    evidence.parent.mkdir(parents=True, exist_ok=True)
    given_reservation = args.reservation
    if given_reservation:
        args.reservation = given_reservation
    else:
        args.reservation = reserve(machine, args, evidence)
    receipt['reservation'] = {'id': args.reservation, 'instance': args.instance,
                              'created_by_runner': bool(not given_reservation)}
    receipt['launch'] = launch_registered(args)
    receipt['replay'] = replay(machine, trial['actions'], shots)
    stopped = False
    try:
        lab_launch.shutdown(None, campaign=args.campaign, controller=args.controller,
                            token_file=Path(args.token_file),
                            reservation=args.reservation, instance=args.instance)
        stopped = fr01.wait_stopped(machine)
        release(args.reservation, args, f'{args.trial}: verified shutdown after requalification')
        receipt['ownership'] = {'shutdown': 'verified', 'release': 'released'}
    except Exception as exc:  # keep the reservation held rather than claim a release
        receipt['ownership'] = {'shutdown': 'failed', 'release': 'held',
                                'error': f'{type(exc).__name__}: {exc}'}
        receipt['stopped'] = stopped
        (PRIVATE / 'receipts').mkdir(exist_ok=True)
        out = PRIVATE / 'receipts' / f'{args.trial}.json'
        out.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
        raise
    if not stopped:
        raise RuntimeError('emulator did not stop; disk not copied')
    receipt['stopped'] = stopped
    parent_root = PRIVATE / 'parents' / trial['parent'].replace(':', '-')
    if not (parent_root / 'manifest.json').exists():
        fr01.extract(fr01.parent_dir(trial['parent']) / fr01.IMG, parent_root)
        (parent_root / 'manifest.json').write_text(
            json.dumps(fr01.manifest(parent_root), indent=1), encoding='utf-8')
    trial_root = fr01.extract(machine / fr01.IMG, PRIVATE / 'extracts' / args.trial)
    receipt['database'] = fr01.database_changes(parent_root, trial_root)
    saved = trial_root / 'DESKMATE' / 'QRECORD.FIL'
    if saved.exists():
        data = saved.read_bytes()
        receipt['saved'] = {'size': len(data),
                            'sha256': hashlib.sha256(data).hexdigest()}
        if candidates:
            name, candidate = next(iter(candidates.items()))
            receipt['saved']['equals_candidate'] = data == candidate
        try:
            table = filer.parse_bytes(data).table('DATA')
            receipt['saved']['records'] = table.record_count
            receipt['saved']['ids'] = [entry.record_id for entry in table.entries]
            receipt['saved']['fields'] = [
                [value.decode('ascii', 'replace') for value in row.fields]
                for row in sorted(table.rows, key=lambda item: item.offset)]
        except Exception as exc:  # record the refusal rather than failing the trial
            receipt['saved']['parse_error'] = f'{type(exc).__name__}: {exc}'
    (PRIVATE / 'receipts').mkdir(exist_ok=True)
    out = PRIVATE / 'receipts' / f'{args.trial}.json'
    out.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    summary = {key: receipt[key] for key in ('trial', 'stopped', 'saved', 'ownership')}
    summary['changed'] = receipt['database']['changed']
    summary['receipt'] = str(out)
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
