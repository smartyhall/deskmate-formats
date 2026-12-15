"""FR-01B native *requalification* trials for the Filer writer.

The five original trials (A0-A4) ran without the mandatory mouse-readiness
preflight. Their observations and receipts are preserved, but they are not
policy-compliant native qualification and this runner does not relabel them.
Each trial here clones a stopped mouse-ready parent, optionally copies a
candidate database over `QRECORD.FIL` from a virtual floppy, opens it in
native Filer, checks Records -> Count, closes with Escape and extracts the
whole DOS tree.

These gates run before any application experiment, because the original trials
were performed without them:

1. **Registration.** The checked-out branch must pass the registry's own
   campaign validator, and the campaign must already be registered on that
   branch. A branch that cannot be registered legitimately is refused before
   any reservation is requested.
2. **Controller identity.** The imported launcher must carry the
   default-registry resolution from PR #276, and the *installed* controller must
   be the reviewed whole-package identity that laboratory maintenance 002
   deployed (``controller_gate``): ``verdict: verified``, ``origins.kind:
   installed`` and the approved installation digest. The gate then measures the
   executed code rather than trusting a list: an isolated subprocess imports the
   modules this runner uses, including ``automation.pointer``, and reports the
   whole import closure; the campaign package tree is compared with the
   installation with only the Filer writer under test permitted to differ; and
   every module this process imported must be the installation's bytes. The
   approved revision is the reviewed merge commit, not this writer branch. A
   stale, editable, ambiguous or shadowed installation, a stale dependency and an
   unexpected checkout module are refused rather than worked around or replaced
   here.
3. **Mouse readiness.** ``--preflight`` names a receipt written by
   ``preflight.py`` for the exact base image a trial clones. It must bind this
   campaign, the checked-out branch, the reviewed controller source commit,
   identity scheme and installation digest, the verified controller origin, the
   base trial identity, the disk, boot configuration and NVRAM digests, the
   sealed ancestor, the launcher and the diagnostic digest, and show a resident
   guest driver, ``INT 33h`` presence, an advancing diagnostic and a completed
   per-axis pointer calibration. Every session additionally re-proves the
   resident diagnostic is advancing *before* the application action list runs.
   A receipt is therefore not transferable between campaigns, branches,
   controller revisions, execution routes or machines.
4. **Ownership.** A supplied reservation must belong to this campaign,
   controller, instance, machine and port. The launched process identity is
   checked against its spawn receipt. A reservation is released only after the
   process is verified stopped; an uncertain outcome leaves it held.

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
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools' / 'experimental'))
sys.path.insert(0, str(ROOT / 'experiments' / 'fr01-filer-lifecycle'))

import run_trial as fr01  # noqa: E402
import draw_floppy  # noqa: E402
import dos_copy  # noqa: E402

#: The controller modules this runner executes. They are imported here so the
#: gate can check where each one actually came from in this process; the
#: installed closure is measured separately. ``automation_client``,
#: ``process_health`` and ``process_tree`` are also reached through the launcher,
#: and importing them here keeps the loaded-module check from depending on that.
import deskmate_formats  # noqa: E402
from deskmate_formats import filer, filer_writer  # noqa: E402
from deskmate_formats.automation import client as automation_client  # noqa: E402, F401
from deskmate_formats.automation.client import Client  # noqa: E402
from deskmate_formats.automation.pointer import MemoryMouseOracle, PointerError  # noqa: E402
from deskmate_formats.lab import launch as lab_launch  # noqa: E402
from deskmate_formats.lab import launcher as lab_launcher  # noqa: E402
from deskmate_formats.lab import resources as lab_resources  # noqa: E402
from deskmate_formats.observer import process_health  # noqa: E402, F401
from deskmate_formats.supervisor import process_tree  # noqa: E402, F401

sys.path.insert(0, str(Path(__file__).resolve().parent))
import controller_gate as gate  # noqa: E402

PORT = 8791
PRIVATE = ROOT / 'local-results' / 'fr01b'
fr01.PORT = PORT
fr01.PRIVATE = PRIVATE
fr01.WORK_ROOT = fr01.MACHINES / 'fr01b-local'

FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated' / 'filer'
CAMPAIGN = 'format-fr01b-filer-writer-expansion'
PREFLIGHT_KIND = 'fr01b-mouse-readiness'
#: Receipt contract version. Version 3 adds the verified execution-route binding
#: to the controller binding of version 2.
PREFLIGHT_VERSION = 3
#: Only measured laboratory evidence may stand as a readiness receipt.
EVIDENCE_KIND = 'measured'
#: Requalification evidence never shares a location with the original trials.
REQUALIFICATION = PRIVATE / 'requalification'
#: Corrected base: a campaign-owned clone of the sealed one-record parent with
#: the shipped guest mouse driver loaded at boot and MDIAG installed.
BASE_PARENT = 'trial:fr01b-mouse-base'
BASE_NAME = 'fr01b-mouse-base'
#: The sealed ancestor every corrected trial must descend from.
SEALED_PARENT = 'rsx-filer-text-20261117-f-clean-one'
#: Published digest of the independently authored guest diagnostic.
MDIAG_SHA256 = 'b79d1f1379cdde704c2b00c8ca51a837e836476313d0c9969794207c6bbf6066'


def empty():
    return (FIXTURES / 'qrecord-empty.fil').read_bytes()


def one():
    return (FIXTURES / 'qrecord-one.fil').read_bytes()


def copy_and_open(name):
    """Replace the parent's QRECORD.FIL from A: and open it in Filer."""
    return [('step', 22000), ('type', 'VER\n'), ('step', 600), ('shot', 'dos'),
            ('floppy', 0, 'PENDING'), ('step', 600)] \
        + dos_copy.replace_actions(
            f'A:\\{name}', r'C:\DESKMATE\QRECORD.FIL', tag='BASE', shot='copied') \
        + [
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
    'rq-a0-control': {'parent': BASE_PARENT, 'actions': open_and_close_only()},
    # A1: writer appends a second record whose key sorts after the existing one.
    'rq-a1-second-after': {'parent': BASE_PARENT, 'actions': copy_and_open('QSECOND.FIL')},
    # A2: writer appends a third record, built from the one-record native parent.
    'rq-a2-third-after': {'parent': BASE_PARENT, 'actions': copy_and_open('QTHIRD.FIL')},
    # A3: writer inserts a tuple at position 0, shifting the existing tuple.
    'rq-a3-first-before': {'parent': BASE_PARENT, 'actions': copy_and_open('QFIRST.FIL')},
    # A4: writer appends a record whose key equals the existing one.
    'rq-a4-duplicate-key': {'parent': BASE_PARENT, 'actions': copy_and_open('QDUP.FIL')},
}

#: The original preflight-deficient identifiers. Their bytes, receipts,
#: screenshots and observations are preserved; they are never re-run under these
#: names, so a requalification cannot overwrite or silently supersede them.
HISTORICAL_TRIALS = {
    'a0-control': 'rq-a0-control',
    'a1-second-after': 'rq-a1-second-after',
    'a2-third-after': 'rq-a2-third-after',
    'a3-first-before': 'rq-a3-first-before',
    'a4-duplicate-key': 'rq-a4-duplicate-key',
}


def build_candidate(fields, parent, *, index_position):
    source = parent()
    return filer_writer.append_record(source, fields, index_position=index_position)


def candidate_set(name):
    """Return {DOS name: bytes} for the requested requalification trial."""
    if name == 'rq-a1-second-after':
        return {'QSECOND.FIL': build_candidate(['M9K2'], one, index_position=1)}
    if name == 'rq-a2-third-after':
        two = build_candidate(['M9K2'], one, index_position=1)
        return {'QTHIRD.FIL': build_candidate(['Z9Q5'], lambda: two, index_position=2)}
    if name == 'rq-a3-first-before':
        return {'QFIRST.FIL': build_candidate(['A1B2'], one, index_position=0)}
    if name == 'rq-a4-duplicate-key':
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


def machine_sha256(machine):
    """Digest of a parent's boot configuration and NVRAM, not just its disk."""
    machine = Path(machine)
    digest = hashlib.sha256()
    paths = [machine / '86box.cfg']
    nvr = machine / 'nvr'
    if nvr.is_dir():
        paths.extend(sorted(path for path in nvr.rglob('*') if path.is_file()))
    for path in paths:
        digest.update(path.relative_to(machine).as_posix().encode('utf-8') + b'\0')
        digest.update(path.read_bytes())
    return digest.hexdigest()


def current_branch():
    """The named branch this checkout is on, or None when it cannot be read."""
    result = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', '--abbrev-ref', 'HEAD'],
                            capture_output=True, text=True, check=False)
    name = result.stdout.strip()
    return name if result.returncode == 0 and name and name != 'HEAD' else None


def branch_problems(campaign, branch):
    """Ask the registry's own branch pattern whether this branch is admissible."""
    if not branch:
        return ['the checked-out branch is not a named branch; refusing to reserve']
    pattern = getattr(lab_resources, '_BRANCH', None)
    if pattern is None:
        return ['the installed registry does not expose its campaign-branch validator; '
                'refusing to reserve']
    if not pattern.fullmatch(branch):
        return [f'the registry cannot register campaign {campaign!r} on branch '
                f'{branch!r}: invalid campaign branch']
    return []


def registration_problems(campaign, branch, *, registry=None):
    """Refuse a branch the registry cannot admit, or a campaign registered elsewhere."""
    problems = branch_problems(campaign, branch)
    try:
        if registry is None:
            with lab_resources.open_registry(None) as opened:
                record = opened.campaign(campaign)
        else:
            record = registry.campaign(campaign)
    except (OSError, lab_resources.ResourceError) as exc:
        problems.append(f'the default registry could not be read: {exc}')
        return problems
    if record is None:
        problems.append(f'campaign {campaign!r} is not registered in the default '
                        'registry; register it from its real branch before reserving')
    elif record.branch != branch:
        problems.append(f'the registered branch {record.branch!r} is not the checked-out '
                        f'branch {branch!r}; refusing to reserve under a different identity')
    return problems


def controller_report():
    """Read the installed controller's own whole-package provenance report."""
    return gate.installed_report()


def controller_check(report, *, checkout=ROOT / 'src', probe=None, loaded=None):
    """Verify the installed controller and return its execution route and problems.

    The route is measured, not listed: it is the closure the installed
    interpreter imports, compared with the approved closure, together with the
    whole-package comparison and the origin of every module this process loaded.
    """
    problems = gate.report_problems(report)
    if problems or not isinstance(report, dict):
        return None, problems
    installation = report.get('package')
    if not installation:
        return None, problems + ['the installed controller report names no package '
                                 'directory']
    package = Path(checkout) / 'deskmate_formats'
    return gate.route_check(report, installation=installation, checkout=package,
                            probe=probe, loaded=loaded)


def controller_problems(report, *, checkout=ROOT / 'src', probe=None, loaded=None):
    """Refuse anything but the reviewed installation and its executed modules."""
    return controller_check(report, checkout=checkout, probe=probe,
                            loaded=loaded)[1]


def installed_controller(report, route=None):
    """The reviewed identity and execution route a readiness receipt records."""
    return gate.binding(report, route)


def launcher_problems(identity):
    """Refuse a launcher that predates the integrated default-registry correction."""
    problems = []
    if identity.get('resolves_default_registry') is not True:
        problems.append('the imported launch() does not resolve the default registry '
                        '(PR #276 correction absent); refusing to request an emulator')
    if not Path(identity.get('launch_module', '')).is_file():
        problems.append('the imported launch module has no readable file')
    return problems


def preflight_problems(receipt, *, base_sha256, base_machine_sha256=None,
                       base_trial=None, campaign=CAMPAIGN, launcher=None,
                       branch=None, controller=None, route=None):
    """Validate a mouse-readiness receipt against the base a trial clones.

    The disk digest alone is not enough: the receipt must also name this
    campaign, the checked-out branch, the reviewed controller source commit,
    identity scheme and installation digest, the verified controller origin,
    the base trial it qualifies, the sealed ancestor, the boot configuration and
    NVRAM, the launcher build and the diagnostic build. A receipt from another
    campaign, branch, controller revision, machine or launcher therefore cannot
    stand in for this one.
    """
    if not isinstance(receipt, dict):
        return ['preflight receipt is not a JSON object']
    problems = []
    if receipt.get('kind') != PREFLIGHT_KIND:
        problems.append(f"preflight kind is {receipt.get('kind')!r}, expected {PREFLIGHT_KIND!r}")
    if receipt.get('version') != PREFLIGHT_VERSION:
        problems.append('preflight version is '
                        f"{receipt.get('version')!r}, expected {PREFLIGHT_VERSION}")
    if receipt.get('campaign') != campaign:
        problems.append(f"preflight campaign is {receipt.get('campaign')!r}, expected {campaign!r}")
    if receipt.get('evidence_kind') != EVIDENCE_KIND:
        problems.append('preflight receipt does not record measured laboratory '
                        f"evidence (evidence_kind is {receipt.get('evidence_kind')!r}, "
                        f'expected {EVIDENCE_KIND!r}); a synthetic observation cannot '
                        'qualify a native trial')
    if branch is not None and receipt.get('branch') != branch:
        problems.append(f"preflight was measured on branch {receipt.get('branch')!r}, "
                        f'not the checked-out branch {branch!r}')
    recorded = receipt.get('controller')
    problems.extend(gate.binding_problems(recorded, expected_route=route))
    if controller is not None and isinstance(recorded, dict):
        for key in ('source_commit', 'installation_digest', 'origin_kind'):
            if recorded.get(key) != controller.get(key):
                problems.append('preflight was measured with a different controller '
                                f'({key}: {recorded.get(key)!r} != '
                                f'{controller.get(key)!r})')
    if receipt.get('ok') is not True:
        problems.append('preflight receipt is not marked ok')
    if receipt.get('sealed_baseline_modified') is not False:
        problems.append('preflight does not state that the sealed baseline was unmodified')
    base = receipt.get('base') or {}
    if base.get('sha256') != base_sha256:
        problems.append('preflight receipt was measured on a different base image '
                        f"({base.get('sha256')!r} != {base_sha256!r})")
    if base_trial is not None and base.get('trial') != base_trial:
        problems.append(f"preflight qualifies base trial {base.get('trial')!r}, "
                        f'not {base_trial!r}')
    if base.get('parent') != SEALED_PARENT:
        problems.append(f"preflight base descends from {base.get('parent')!r}, "
                        f'not the sealed {SEALED_PARENT!r}')
    if base_machine_sha256 is not None and base.get('machine_sha256') != base_machine_sha256:
        problems.append('preflight receipt was measured with a different boot '
                        'configuration or NVRAM')
    if launcher is not None:
        recorded = receipt.get('launcher') or {}
        for key in ('launch_module_sha256', 'launcher_module_sha256'):
            if recorded.get(key) != launcher.get(key):
                problems.append('preflight was measured with a different launcher build '
                                f'({key})')
                break
    diagnostic = receipt.get('diagnostic') or {}
    if diagnostic.get('sha256') != MDIAG_SHA256:
        problems.append('preflight did not use the published MDIAG.COM build')
    driver = receipt.get('driver') or {}
    if driver.get('resident') is not True:
        problems.append('preflight did not observe a resident guest mouse driver')
    if driver.get('int33_present') is not True:
        problems.append('preflight did not observe INT 33h present')
    if not driver.get('name'):
        problems.append('preflight did not record the driver identity')
    if not driver.get('int33_evidence'):
        problems.append('preflight did not record how INT 33h presence was established')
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


def load_preflight(path, *, base_sha256, base_machine_sha256=None,
                   base_trial=None, launcher=None, branch=None, controller=None,
                   route=None):
    path = Path(path)
    if not path.is_file():
        raise SystemExit(f'mouse-readiness preflight receipt not found: {path}')
    try:
        receipt = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise SystemExit(f'preflight receipt is not readable JSON: {exc}')
    problems = preflight_problems(receipt, base_sha256=base_sha256,
                                  base_machine_sha256=base_machine_sha256,
                                  base_trial=base_trial, launcher=launcher,
                                  branch=branch, controller=controller, route=route)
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
            elif kind == 'copycheck':
                records.append(dos_copy.verify_copy(
                    client, tag=action[1], label=action[2]))
            else:
                raise ValueError(f'unknown action {kind}')
        status = client.status()
        client.quit()
    return {'actions': len(actions), 'shots': records, 'final_status_ms': status.get('ms')}


# ---------------------------------------------------------------- ownership

def reservation_problems(entry, *, campaign, controller, instance, machine, port):
    """Refuse a reservation that is not exactly this campaign's instance."""
    if entry is None:
        return ['the reservation does not exist']
    problems = []
    if entry.campaign != campaign:
        problems.append(f'reservation belongs to campaign {entry.campaign!r}, not {campaign!r}')
    if entry.controller != controller:
        problems.append('reservation belongs to another controller')
    item = entry.instances.get(instance)
    if item is None:
        problems.append(f'reservation has no instance {instance!r}')
        return problems
    if Path(item.machine).resolve() != Path(machine).resolve():
        problems.append('the reserved machine directory is not this trial\u2019s machine')
    if item.port != int(port):
        problems.append(f'reservation declares port {item.port}, not {port}')
    if item.state != 'reserved':
        problems.append(f'reservation instance is {item.state!r}, not awaiting launch')
    return problems


def launch_problems(launched, *, reservation, instance, port):
    """Refuse a launch whose process identity or spawn receipt is uncertain."""
    problems = []
    if launched.get('reservation') != reservation:
        problems.append('launch result names a different reservation')
    if launched.get('instance') != instance:
        problems.append('launch result names a different instance')
    if launched.get('port') != int(port):
        problems.append('launch result names a different automation port')
    if launched.get('state') != 'running':
        problems.append(f"launch settled as {launched.get('state')!r}, not running")
    pid = launched.get('pid')
    if type(pid) is not int or isinstance(pid, bool) or pid <= 0:
        problems.append('launch result has no usable process identifier')
    record = None
    path = launched.get('receipt')
    if path:
        try:
            record = json.loads(Path(path).read_text(encoding='utf-8'))
        except (OSError, ValueError):
            record = None
    if not isinstance(record, dict):
        problems.append('the spawn receipt is missing or unreadable')
    else:
        if record.get('pid') != pid:
            problems.append('the spawn receipt names a different process')
        if record.get('lab_reservation') != reservation:
            problems.append('the spawn receipt belongs to a different reservation')
        if record.get('lab_instance') != instance:
            problems.append('the spawn receipt belongs to a different instance')
        if record.get('port') != int(port):
            problems.append('the spawn receipt belongs to a different port')
        if not record.get('lab_ticket_sha256'):
            problems.append('the spawn receipt has no launch ticket digest')
        if not record.get('process_identity'):
            problems.append('the spawn receipt has no process identity')
    return problems


def release_after_stop(stopped, release):
    """Release only after a verified stop; an uncertain stop stays held."""
    if not stopped:
        return 'held'
    release()
    return 'released'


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


def _write_receipt(receipt, trial):
    (REQUALIFICATION / 'receipts').mkdir(parents=True, exist_ok=True)
    out = REQUALIFICATION / 'receipts' / f'{trial}.json'
    out.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    return out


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
        print('historical, not re-run: ' + ', '.join(HISTORICAL_TRIALS))
        print(f'preflight required: yes ({PREFLIGHT_KIND}); base={BASE_NAME}')
        return 0
    if not args.trial:
        parser.error('a trial name is required unless --list is given')
    if args.trial in HISTORICAL_TRIALS:
        parser.error(f'the original {args.trial!r} session is preserved as historical '
                     'evidence and is not re-run under its own identifier; use '
                     f'{HISTORICAL_TRIALS[args.trial]!r} for requalification')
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

    branch = current_branch()
    problems = registration_problems(args.campaign, branch)
    if problems:
        raise SystemExit('campaign registration check failed:\n  ' + '\n  '.join(problems))
    identity = launcher_identity()
    problems = launcher_problems(identity)
    if problems:
        raise SystemExit('launcher identity check failed:\n  ' + '\n  '.join(problems))
    installed = controller_report()
    route, problems = controller_check(installed)
    if problems:
        raise SystemExit('installed controller identity check failed:\n  '
                         + '\n  '.join(problems))
    controller = installed_controller(installed, route)

    trial = dict(TRIALS[args.trial])
    parent = fr01.parent_dir(trial['parent'])
    preflight = load_preflight(
        args.preflight, base_sha256=fr01.sha256(parent / fr01.IMG),
        base_machine_sha256=machine_sha256(parent),
        base_trial=trial['parent'], launcher=identity,
        branch=branch, controller=controller)

    REQUALIFICATION.mkdir(parents=True, exist_ok=True)
    shots = REQUALIFICATION / 'shots' / args.trial
    shots.mkdir(parents=True, exist_ok=True)
    machine = fr01.clone(trial['parent'], args.trial)
    problems = preflight_problems(
        preflight, base_sha256=fr01.sha256(machine / fr01.IMG),
        base_machine_sha256=machine_sha256(machine),
        base_trial=trial['parent'], launcher=identity,
        branch=branch, controller=controller, route=route)
    if problems:
        raise SystemExit('the cloned parent does not match the readiness receipt:\n  '
                         + '\n  '.join(problems))
    candidates = {}
    if args.trial != 'rq-a0-control':
        candidates = candidate_set(args.trial)
        image_dir = REQUALIFICATION / 'candidates' / args.trial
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
                             'version': preflight.get('version'),
                             'evidence_kind': preflight.get('evidence_kind'),
                             'branch': preflight.get('branch'),
                             'base_trial': preflight.get('base', {}).get('trial'),
                             'base_sha256': preflight.get('base', {}).get('sha256'),
                             'base_machine_sha256': preflight.get('base', {}).get('machine_sha256'),
                             'diagnostic_sha256': preflight.get('diagnostic', {}).get('sha256'),
                             'driver': preflight.get('driver')},
               'controller': {'branch': branch, 'identity': controller,
                              'verified_execution_route': route},
               'launcher': identity,
               'candidates': {name: {'size': len(data),
                                     'sha256': hashlib.sha256(data).hexdigest()}
                              for name, data in candidates.items()}}
    evidence = REQUALIFICATION / 'receipts' / f'{args.trial}-reservation.json'
    evidence.parent.mkdir(parents=True, exist_ok=True)
    given_reservation = args.reservation
    if given_reservation:
        with lab_resources.open_registry(None) as registry:
            entry = registry.reservation(given_reservation)
        problems = reservation_problems(entry, campaign=args.campaign,
                                        controller=args.controller,
                                        instance=args.instance, machine=machine,
                                        port=args.port)
        if problems:
            raise SystemExit('the supplied reservation is not usable:\n  '
                             + '\n  '.join(problems))
        args.reservation = given_reservation
    else:
        args.reservation = reserve(machine, args, evidence)
    try:
        verified = lab_launch.verify_instance(
            None, args.reservation, args.instance, machine=machine,
            port=args.port, controller=args.controller)
    except lab_launch.LaunchError as exc:
        raise SystemExit(f'the reservation is not usable: {exc}')
    receipt['reservation'] = {'id': args.reservation, 'instance': args.instance,
                              'created_by_runner': bool(not given_reservation),
                              'verified': verified}
    try:
        launched = launch_registered(args)
        problems = launch_problems(launched, reservation=args.reservation,
                                   instance=args.instance, port=args.port)
        if problems:
            raise RuntimeError('the launched process identity is uncertain:\n  '
                               + '\n  '.join(problems))
        receipt['launch'] = launched
        receipt['replay'] = replay(machine, trial['actions'], shots)
    except BaseException as exc:
        receipt['ownership'] = {'shutdown': 'not attempted', 'release': 'held',
                                'error': f'{type(exc).__name__}: {exc}'}
        _write_receipt(receipt, args.trial)
        raise
    try:
        lab_launch.shutdown(None, campaign=args.campaign, controller=args.controller,
                            token_file=Path(args.token_file),
                            reservation=args.reservation, instance=args.instance)
    except Exception as exc:
        receipt['ownership'] = {'shutdown': 'failed', 'release': 'held',
                                'error': f'{type(exc).__name__}: {exc}'}
        _write_receipt(receipt, args.trial)
        raise
    stopped = fr01.wait_stopped(machine)
    if not stopped:
        receipt['ownership'] = {'shutdown': 'unverified', 'release': 'held'}
        receipt['stopped'] = False
        _write_receipt(receipt, args.trial)
        raise RuntimeError('emulator did not stop; reservation held and disk not copied')
    try:
        state = release_after_stop(
            stopped, lambda: release(args.reservation, args,
                                     f'{args.trial}: verified shutdown after requalification'))
    except Exception as exc:
        receipt['ownership'] = {'shutdown': 'verified', 'release': 'uncertain',
                                'error': f'{type(exc).__name__}: {exc}'}
        _write_receipt(receipt, args.trial)
        raise
    receipt['ownership'] = {'shutdown': 'verified', 'release': state}
    receipt['stopped'] = stopped
    parent_root = PRIVATE / 'parents' / trial['parent'].replace(':', '-')
    if not (parent_root / 'manifest.json').exists():
        fr01.extract(fr01.parent_dir(trial['parent']) / fr01.IMG, parent_root)
        (parent_root / 'manifest.json').write_text(
            json.dumps(fr01.manifest(parent_root), indent=1), encoding='utf-8')
    trial_root = fr01.extract(machine / fr01.IMG, REQUALIFICATION / 'extracts' / args.trial)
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
    out = _write_receipt(receipt, args.trial)
    summary = {key: receipt[key] for key in ('trial', 'stopped', 'saved', 'ownership')}
    summary['changed'] = receipt['database']['changed']
    summary['receipt'] = str(out)
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
