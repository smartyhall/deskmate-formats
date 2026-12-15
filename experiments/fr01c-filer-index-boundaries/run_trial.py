"""FR-01C native sessions: Filer index group and page boundaries.

Campaign ``format-fr01c-filer-index-boundaries``. Every session clones the
campaign's own mouse-ready base, proves the resident diagnostic is advancing,
then drives native Filer 3.05 over the authenticated automation socket. Guest
input is never injected on the host.

Two families of trial:

* ``n-t***`` grows the base's one-record ``QRECORD.FIL`` by native record
  inserts until it holds exactly the stated total. This measures what *native*
  Filer allocates and rebuilds at 19/20/21 and 79/80/81/82 tuples, without a
  tool-generated candidate in the guest.
* ``w-***`` copies a writer-built candidate over ``QRECORD.FIL``, opens it,
  counts it, closes it and extracts the result. Those trials test the writer's
  reproduction of the measured layout; they cannot measure native allocation,
  because the layout was already in the file the writer produced.

Gates, all of which run before any reservation is requested:

1. **Registration.** The checked-out branch must pass the registry's own
   campaign-branch validator, and this campaign must be registered on it.
2. **Controller identity.** The installed controller must be the reviewed
   whole-package identity, and the executed code must be its bytes except for
   ``filer_writer.py``, the writer under test (see ``controller_gate``).
3. **Mouse readiness.** ``--preflight`` names a receipt measured on the exact
   base image a trial clones. Every session re-proves the resident diagnostic
   before the application action list runs.
4. **Ownership.** A supplied reservation must be this campaign's, controller,
   instance, machine and port; the launched process identity is checked against
   its spawn receipt; a reservation is released only after a verified stop.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools' / 'experimental'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import draw_floppy  # noqa: E402
import dos_copy  # noqa: E402

# The qualified FR-01 transport helpers are loaded by path: this module is also
# called run_trial.py, so an ordinary import would resolve to itself.
_fr01_spec = importlib.util.spec_from_file_location(
    'fr01_lifecycle_run_trial', ROOT / 'experiments' / 'fr01-filer-lifecycle' / 'run_trial.py')
fr01 = importlib.util.module_from_spec(_fr01_spec)
_fr01_spec.loader.exec_module(fr01)
import structure  # noqa: E402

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

# The controller gate is the FR-01B one, unchanged: it pins the reviewed
# installation and the one permitted checkout difference. Importing it keeps a
# single implementation instead of a diverging copy.
_spec = importlib.util.spec_from_file_location(
    'fr01b_controller_gate',
    ROOT / 'experiments' / 'fr01b-filer-writer-expansion' / 'controller_gate.py')
gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate)

PORT = 8793
PRIVATE = ROOT / 'local-results' / 'fr01c'
fr01.PORT = PORT
fr01.PRIVATE = PRIVATE
fr01.WORK_ROOT = fr01.MACHINES / 'fr01c-local'

FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated' / 'filer'
CAMPAIGN = 'format-fr01c-filer-index-boundaries'
PREFLIGHT_KIND = 'fr01c-mouse-readiness'
PREFLIGHT_VERSION = 1
EVIDENCE_KIND = 'measured'
NATIVE = PRIVATE / 'native'
BASE_NAME = 'fr01c-mouse-base'
BASE_PARENT = f'trial:{BASE_NAME}'
SEALED_PARENT = 'rsx-filer-text-20261117-f-clean-one'
MDIAG_SHA256 = 'b79d1f1379cdde704c2b00c8ca51a837e836476313d0c9969794207c6bbf6066'
CTRL_E = 0x1e


def one_record():
    return (FIXTURES / 'qrecord-one.fil').read_bytes()


# ---------------------------------------------------------------- actions
def boot():
    """Cold boot to the DOS prompt, prove readiness, then start Filer."""
    return [('step', 22000), ('type', 'VER\n'), ('step', 600), ('shot', 'dos'),
            ('type', 'CD \\DESKMATE\n'), ('step', 300),
            ('type', 'MDIAG\n'), ('step', 900),
            ('mousecheck', 'session-preflight'),
            ('type', 'DESK FILER\n'), ('step', 6000)]


def open_database(*, suffix=''):
    """Start the form editor's file list and open QRECORD.FIL."""
    return [('type', 'QRECORD.FIL'), ('step', 300), ('tap', fr01.DOWN),
            ('step', 200), ('tap', fr01.ENTER), ('step', 2200),
            ('shot', f'opened{suffix}')]


#: Records-menu navigation accelerators, read from the native capture the
#: contract probe trial `w-probe-menu` saved on 2026-12-14: Ctrl+F First,
#: Ctrl+N Next, Ctrl+P Previous, Ctrl+L Last. Count has no accelerator, so it
#: keeps the measured F4 + ten Down + Enter path the growth trials used.
CTRL = 0x1d
RECORD_KEYS = {'first': 0x21, 'next': 0x31, 'previous': 0x19, 'last': 0x26}


def goto(item, *, settle_ms=900):
    """Move the open form to a named record through its menu accelerator."""
    return [('mod', CTRL, RECORD_KEYS[item]), ('step', settle_ms)]


def count_records(*, suffix=''):
    """Records -> Count, capture the message, dismiss it."""
    return [('tap', fr01.F4), ('step', 250)] + [('tap', fr01.DOWN)] * 10 + [
        ('step', 200), ('tap', fr01.ENTER), ('step', 1500), ('shot', f'count{suffix}'),
        ('tap', fr01.ENTER), ('step', 800)]


def close_and_save(*, suffix=''):
    """Escape out of the form, which is what makes native Filer rebuild."""
    return [('tap', fr01.ESC), ('step', 2500), ('shot', f'saved{suffix}')]


def navigate(*steps):
    """Walk the open form to named records and capture each position."""
    actions = []
    for item, label in steps:
        actions += goto(item) + [('shot', label)]
    return actions


def values_for(total, *, width=4, order='ascending'):
    """Values inserted by a growth trial, in insertion order.

    The base row's key is ``F7Q9``; every generated key sorts after it, so a
    native insert lands at the end of the collation order. ``order='descending'``
    inserts the same keys in the opposite physical order, which separates the
    stored order from the collation order without changing any key.
    """
    keys = [key(index, width) for index in range(total - 1)]
    return keys[::-1] if order == 'descending' else keys


def key(index, width=4):
    if width == 4:
        return f'R{index + 16:03d}'
    if width == 6:
        return f'R{index + 16:03d}AA'
    if width == 22:
        return f'R{index + 16:03d}' + 'X' * 18
    raise ValueError(f'unsupported key width {width}')


def growth_actions(total, *, width=4, order='ascending'):
    """Insert records one at a time until the database holds `total`."""
    actions = boot() + open_database()
    for value in values_for(total, width=width, order=order):
        actions += [('mod', 0x1d, CTRL_E), ('step', 550), ('type', value), ('step', 260)]
    actions += [('step', 400), ('shot', 'grown')] + count_records() + close_and_save()
    return actions


def candidate_actions(name, *, navigation=None, reopen=False, probe=False):
    """Deliver a writer candidate to the guest, then exercise it natively.

    The acceptance form opens the candidate, counts it, walks the records the
    caller names, saves, reopens, counts again and saves. `probe` only opens the
    candidate and captures the Records menu, so the accelerators above are read
    from a native capture instead of guessed.
    """
    actions = [('step', 22000), ('type', 'VER\n'), ('step', 600), ('shot', 'dos'),
               ('floppy', 0, 'PENDING'), ('step', 600)] \
        + dos_copy.replace_actions(
            f'A:\\{name}', r'C:\DESKMATE\QRECORD.FIL', tag='CAND', shot='copied') \
        + [
               ('type', 'CD \\DESKMATE\n'), ('step', 300),
               ('type', 'MDIAG\n'), ('step', 900),
               ('mousecheck', 'session-preflight'),
               ('type', 'DESK FILER\n'), ('step', 6000)] + open_database()
    if probe:
        return actions + [('tap', fr01.DOWN), ('step', 300), ('tap', fr01.DOWN),
                          ('step', 500), ('shot', 'down-key'),
                          ('tap', fr01.F4), ('step', 400), ('shot', 'records-menu'),
                          ('tap', fr01.ESC), ('step', 600)] + close_and_save()
    actions += count_records()
    if navigation:
        actions += navigate(*navigation)
    actions += close_and_save()
    if reopen:
        # Escape from the form saves the file and exits Filer to the DOS prompt,
        # so reopening means starting Filer again from C:\DESKMATE.
        actions += [('type', 'DESK FILER\n'), ('step', 6000)] \
            + open_database(suffix='-reopened') + count_records(suffix='-reopened') \
            + close_and_save(suffix='-reopened')
    return actions


TRIALS = {
    'n-t002': {'total': 2},
    'n-t019': {'total': 19},
    'n-t020': {'total': 20},
    'n-t021': {'total': 21},
    'n-t040': {'total': 40},
    'n-t041': {'total': 41},
    'n-t042': {'total': 42},
    'n-t079': {'total': 79},
    'n-t080': {'total': 80},
    'n-t081': {'total': 81},
    'n-t082': {'total': 82},
    'n-t164': {'total': 164},
    'n-t165': {'total': 165},
    'n-t042-desc': {'total': 42, 'order': 'descending'},
    'n-t040-w22': {'total': 40, 'width': 22},
    'n-t081-w6': {'total': 81, 'width': 6},
    'n-t165-w6': {'total': 165, 'width': 6},
}

#: Writer-candidate trials: the guest's QRECORD.FIL is replaced by a
#: tool-built file so native Filer can accept or reject the writer's layout.
#: Each entry names the DOS file name and the candidate builder.
def _candidate(total, *, width=4, order='ascending'):
    import candidates
    return candidates.build(total, width=width, order=order)


CANDIDATES = {
    # Two groups on one index page: the group boundary the writer now opens.
    'w-t042': {'filename': 'QW042.FIL', 'build': lambda: _candidate(42)},
    # Two DATA pages and two index pages: the page boundary the writer now opens.
    'w-t165': {'filename': 'QW165.FIL', 'build': lambda: _candidate(165)},
    # Targeted acceptance: navigate across the group boundary, save and reopen.
    'w-t042-nav': {'filename': 'QW042N.FIL', 'build': lambda: _candidate(42),
                   'navigation': (('last', 'navigated-last'),
                                  ('previous', 'navigated-previous')),
                   'reopen': True},
    # Targeted acceptance: navigate across the index and DATA page boundaries.
    'w-t165-nav': {'filename': 'QW165N.FIL', 'build': lambda: _candidate(165),
                   'navigation': (('last', 'navigated-last'),
                                  ('previous', 'navigated-previous')),
                   'reopen': True},
    # Contract probe: capture the open Records menu so its item indexes are read
    # from a native capture. No measurement depends on this trial.
    'w-probe-menu': {'filename': 'QW165P.FIL', 'build': lambda: _candidate(165),
                     'probe': True},
}


# ---------------------------------------------------------------- gates
def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def launcher_identity():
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
    result = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', '--abbrev-ref', 'HEAD'],
                            capture_output=True, text=True, check=False)
    name = result.stdout.strip()
    return name if result.returncode == 0 and name and name != 'HEAD' else None


def registration_problems(campaign, branch, *, registry=None):
    if not branch:
        return ['the checked-out branch is not a named branch; refusing to reserve']
    pattern = getattr(lab_resources, '_BRANCH', None)
    if pattern is None:
        return ['the installed registry does not expose its campaign-branch validator; '
                'refusing to reserve']
    problems = []
    if not pattern.fullmatch(branch):
        problems.append(f'the registry cannot register campaign {campaign!r} on branch '
                        f'{branch!r}: invalid campaign branch')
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
        problems.append(f'campaign {campaign!r} is not registered in the default registry; '
                        'register it from its real branch before reserving')
    elif record.branch != branch:
        problems.append(f'the registered branch {record.branch!r} is not the checked-out '
                        f'branch {branch!r}; refusing to reserve under a different identity')
    return problems


def controller_check(report, *, checkout=ROOT / 'src', probe=None, loaded=None):
    problems = gate.report_problems(report)
    if problems or not isinstance(report, dict):
        return None, problems
    installation = report.get('package')
    if not installation:
        return None, problems + ['the installed controller report names no package directory']
    package = Path(checkout) / 'deskmate_formats'
    return gate.route_check(report, installation=installation, checkout=package,
                            probe=probe, loaded=loaded)


def launcher_problems(identity):
    problems = []
    if identity.get('resolves_default_registry') is not True:
        problems.append('the imported launch() does not resolve the default registry; '
                        'refusing to request an emulator')
    if not Path(identity.get('launch_module', '')).is_file():
        problems.append('the imported launch module has no readable file')
    return problems


def preflight_problems(receipt, *, base_sha256, base_machine_sha256=None,
                       base_trial=None, campaign=CAMPAIGN, launcher=None,
                       branch=None, controller=None, route=None):
    """Revalidate a readiness receipt against the base this trial clones."""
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
        problems.append('preflight receipt does not record measured laboratory evidence '
                        f"(evidence_kind is {receipt.get('evidence_kind')!r})")
    if branch is not None and receipt.get('branch') != branch:
        problems.append(f"preflight was measured on branch {receipt.get('branch')!r}, "
                        f'not the checked-out branch {branch!r}')
    recorded = receipt.get('controller')
    problems.extend(gate.binding_problems(recorded, expected_route=route))
    if controller is not None and isinstance(recorded, dict):
        for field in ('source_commit', 'installation_digest', 'origin_kind'):
            if recorded.get(field) != controller.get(field):
                problems.append('preflight was measured with a different controller '
                                f'({field}: {recorded.get(field)!r} != '
                                f'{controller.get(field)!r})')
    if receipt.get('ok') is not True:
        problems.append('preflight receipt is not marked ok')
    if receipt.get('sealed_baseline_modified') is not False:
        problems.append('preflight does not state that the sealed baseline was unmodified')
    base = receipt.get('base') or {}
    if base.get('sha256') != base_sha256:
        problems.append('preflight receipt was measured on a different base image '
                        f"({base.get('sha256')!r} != {base_sha256!r})")
    if base_trial is not None and base.get('trial') != base_trial:
        problems.append(f"preflight qualifies base trial {base.get('trial')!r}, not {base_trial!r}")
    if base.get('parent') != SEALED_PARENT:
        problems.append(f"preflight base descends from {base.get('parent')!r}, not the sealed "
                        f'{SEALED_PARENT!r}')
    if base_machine_sha256 is not None and base.get('machine_sha256') != base_machine_sha256:
        problems.append('preflight receipt was measured with a different boot configuration '
                        'or NVRAM')
    if launcher is not None:
        recorded = receipt.get('launcher') or {}
        for field in ('launch_module_sha256', 'launcher_module_sha256'):
            if recorded.get(field) != launcher.get(field):
                problems.append(f'preflight was measured with a different launcher build ({field})')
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


def load_preflight(path, **kwargs):
    path = Path(path)
    if not path.is_file():
        raise SystemExit(f'mouse-readiness preflight receipt not found: {path}')
    try:
        receipt = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise SystemExit(f'preflight receipt is not readable JSON: {exc}')
    problems = preflight_problems(receipt, **kwargs)
    if problems:
        raise SystemExit('mouse-readiness preflight is not satisfied:\n  '
                         + '\n  '.join(problems))
    return receipt


def mouse_session(client):
    try:
        oracle = MemoryMouseOracle.discover(client)
        live = oracle.verify_live()
    except (PointerError, OSError, ValueError) as exc:
        return {'ok': False, 'error': f'{type(exc).__name__}: {exc}'}
    return {'ok': live['ticks_delta'] > 0, 'address': hex(oracle.address),
            'ticks_delta': live['ticks_delta'], 'emulated_ms': live['emulated_ms'],
            'sample': live['sample']}


# ---------------------------------------------------------------- replay
def replay(machine, actions, shots, port):
    token = machine / 'automation.token'
    records = []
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
            elif kind == 'floppy':
                client.floppy(action[1], action[2])
                records.append({'label': action[2], 'floppy': action[1]})
            elif kind == 'eject':
                client.floppy(action[1])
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
                    raise RuntimeError('in-session mouse readiness failed before the '
                                       f'application action list: {check}')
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
            purpose=f'{CAMPAIGN} native index boundary experiment',
            ttl_seconds=args.ttl)
        return reservation.id


def release(reservation, args, reason):
    token = Path(args.token_file).read_text(encoding='utf-8').strip()
    with lab_resources.open_registry(None) as registry:
        registry.release(reservation, campaign=args.campaign,
                         controller=args.controller, token=token, reason=reason)


def launch_mode(args):
    """Visible windows are the default; headless is an explicit caller choice."""
    return 'headless' if getattr(args, 'headless', False) else 'visible'


def launch_registered(args):
    return lab_launch.launch(
        None, campaign=args.campaign, controller=args.controller,
        token_file=Path(args.token_file), reservation=args.reservation,
        instance=args.instance, mode=launch_mode(args), seed=fr01.SEED, timeout=180)


# ---------------------------------------------------------------- analysis
def analyse(data, candidate=None):
    """Structural description of a saved database plus a candidate comparison."""
    result = structure.summary(data)
    result['parses_with_strict_reader'] = True
    strict = {}
    try:
        strict['tables'] = [{'name': table.name, 'records': table.record_count,
                             'data_pages': list(table.data_pages),
                             'index_page': table.index_page}
                            for table in filer.parse_bytes(data).tables]
    except Exception as exc:  # the strict profile refuses a chained index
        result['parses_with_strict_reader'] = False
        strict['error'] = f'{type(exc).__name__}: {exc}'
    result['strict_reader'] = strict
    if candidate is not None:
        result['equals_candidate'] = data == candidate
        result['candidate_sha256'] = hashlib.sha256(candidate).hexdigest()
    return result


def write_receipt(receipt, trial):
    (NATIVE / 'receipts').mkdir(parents=True, exist_ok=True)
    out = NATIVE / 'receipts' / f'{trial}.json'
    out.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    return out


def build_trial(name, trial):
    """Resolve the action list and any candidate bytes for a trial."""
    if name in CANDIDATES:
        entry = CANDIDATES[name]
        filename = entry['filename']
        candidate = entry['build']()
        actions = candidate_actions(filename, navigation=entry.get('navigation'),
                                    reopen=entry.get('reopen', False),
                                    probe=entry.get('probe', False))
        return actions, {filename: candidate}
    return growth_actions(trial['total'], width=trial.get('width', 4),
                          order=trial.get('order', 'ascending')), {}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial', nargs='?')
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--preflight', type=Path,
                        help='mouse-readiness receipt for the base image')
    parser.add_argument('--campaign', default=CAMPAIGN)
    parser.add_argument('--controller')
    parser.add_argument('--token-file', type=Path)
    parser.add_argument('--reservation', help='use an existing reservation')
    parser.add_argument('--instance', default='fr01c-trial')
    parser.add_argument('--port', type=int, default=PORT)
    parser.add_argument('--ttl', type=float, default=1800)
    parser.add_argument('--headless', action='store_true',
                        help='run the emulator without a visible window (default: visible)')
    args = parser.parse_args(argv)
    fr01.PORT = args.port
    if args.list:
        for name, trial in TRIALS.items():
            print(f"{name:12} native growth to {trial['total']} records"
                  f" (width {trial.get('width', 4)})")
        for name, entry in CANDIDATES.items():
            print(f"{name:12} writer candidate {entry['filename']}")
        print(f'base={BASE_PARENT}; preflight required: {PREFLIGHT_KIND}')
        return 0
    if not args.trial:
        parser.error('a trial name is required unless --list is given')
    if args.trial not in TRIALS and args.trial not in CANDIDATES:
        parser.error(f'unknown trial {args.trial!r}')
    if args.preflight is None:
        parser.error('--preflight is required: no application experiment runs without '
                     'the mouse-readiness gate')
    missing = [flag for flag, value in
               (('--controller', args.controller), ('--token-file', args.token_file))
               if not value]
    if missing:
        parser.error('registry ownership credentials are required; missing ' + ', '.join(missing))

    branch = current_branch()
    problems = registration_problems(args.campaign, branch)
    if problems:
        raise SystemExit('campaign registration check failed:\n  ' + '\n  '.join(problems))
    identity = launcher_identity()
    problems = launcher_problems(identity)
    if problems:
        raise SystemExit('launcher identity check failed:\n  ' + '\n  '.join(problems))
    installed = gate.installed_report()
    route, problems = controller_check(installed)
    if problems:
        raise SystemExit('installed controller identity check failed:\n  '
                         + '\n  '.join(problems))
    controller = gate.binding(installed, route)

    trial = dict(TRIALS.get(args.trial, {}))
    parent = fr01.parent_dir(BASE_PARENT)
    preflight = load_preflight(
        args.preflight, base_sha256=fr01.sha256(parent / fr01.IMG),
        base_machine_sha256=machine_sha256(parent), base_trial=BASE_PARENT,
        launcher=identity, branch=branch, controller=controller)

    NATIVE.mkdir(parents=True, exist_ok=True)
    shots = NATIVE / 'shots' / args.trial
    shots.mkdir(parents=True, exist_ok=True)
    machine = fr01.clone(BASE_PARENT, args.trial)
    problems = preflight_problems(
        preflight, base_sha256=fr01.sha256(machine / fr01.IMG),
        base_machine_sha256=machine_sha256(machine), base_trial=BASE_PARENT,
        launcher=identity, branch=branch, controller=controller, route=route)
    if problems:
        raise SystemExit('the cloned parent does not match the readiness receipt:\n  '
                         + '\n  '.join(problems))
    actions, candidates = build_trial(args.trial, trial)
    receipt = {'trial': args.trial, 'kind': 'native' if not candidates else 'candidate',
               'port': args.port, 'window': launch_mode(args), 'branch': branch,
               'preflight': {'path': str(args.preflight.resolve()),
                             'kind': preflight.get('kind'),
                             'version': preflight.get('version'),
                             'evidence_kind': preflight.get('evidence_kind'),
                             'base_trial': preflight.get('base', {}).get('trial'),
                             'base_sha256': preflight.get('base', {}).get('sha256'),
                             'base_machine_sha256': preflight.get('base', {}).get('machine_sha256')},
               'controller': {'identity': controller, 'verified_execution_route': route},
               'launcher': identity,
               'growth': ({'total': trial['total'], 'width': trial.get('width', 4),
                           'order': trial.get('order', 'ascending'),
                           'values': values_for(trial['total'], width=trial.get('width', 4),
                                                order=trial.get('order', 'ascending'))}
                          if 'total' in trial else None),
               'candidates': {name: {'size': len(data),
                                     'sha256': hashlib.sha256(data).hexdigest()}
                              for name, data in candidates.items()}}
    if candidates:
        image_dir = NATIVE / 'candidates' / args.trial
        image_dir.mkdir(parents=True, exist_ok=True)
        for filename, data in candidates.items():
            (image_dir / filename).write_bytes(data)
        image = image_dir / 'candidate.img'
        image.write_bytes(draw_floppy.data_floppy(candidates))
        actions = [(action[0], action[1], str(image)) if action[0] == 'floppy' else action
                   for action in actions]
    evidence = NATIVE / 'receipts' / f'{args.trial}-reservation.json'
    evidence.parent.mkdir(parents=True, exist_ok=True)
    given = args.reservation
    if given:
        with lab_resources.open_registry(None) as registry:
            entry = registry.reservation(given)
        problems = reservation_problems(entry, campaign=args.campaign,
                                        controller=args.controller,
                                        instance=args.instance, machine=machine,
                                        port=args.port)
        if problems:
            raise SystemExit('the supplied reservation is not usable:\n  ' + '\n  '.join(problems))
    else:
        args.reservation = reserve(machine, args, evidence)
    try:
        verified = lab_launch.verify_instance(
            None, args.reservation, args.instance, machine=machine, port=args.port,
            controller=args.controller)
    except lab_launch.LaunchError as exc:
        raise SystemExit(f'the reservation is not usable: {exc}')
    receipt['reservation'] = {'id': args.reservation, 'instance': args.instance,
                              'created_by_runner': bool(not given), 'verified': verified}
    try:
        launched = launch_registered(args)
        problems = launch_problems(launched, reservation=args.reservation,
                                   instance=args.instance, port=args.port)
        if problems:
            raise RuntimeError('the launched process identity is uncertain:\n  '
                               + '\n  '.join(problems))
        receipt['launch'] = launched
        receipt['replay'] = replay(machine, actions, shots, args.port)
    except BaseException as exc:
        receipt['ownership'] = {'shutdown': 'not attempted', 'release': 'held',
                                'error': f'{type(exc).__name__}: {exc}'}
        write_receipt(receipt, args.trial)
        raise
    try:
        lab_launch.shutdown(None, campaign=args.campaign, controller=args.controller,
                            token_file=Path(args.token_file),
                            reservation=args.reservation, instance=args.instance)
    except Exception as exc:
        receipt['ownership'] = {'shutdown': 'failed', 'release': 'held',
                                'error': f'{type(exc).__name__}: {exc}'}
        write_receipt(receipt, args.trial)
        raise
    stopped = fr01.wait_stopped(machine)
    if not stopped:
        receipt['ownership'] = {'shutdown': 'unverified', 'release': 'held'}
        receipt['stopped'] = False
        write_receipt(receipt, args.trial)
        raise RuntimeError('emulator did not stop; reservation held and disk not copied')
    try:
        state = release_after_stop(
            stopped, lambda: release(args.reservation, args,
                                     f'{args.trial}: verified shutdown'))
    except Exception as exc:
        receipt['ownership'] = {'shutdown': 'verified', 'release': 'uncertain',
                                'error': f'{type(exc).__name__}: {exc}'}
        write_receipt(receipt, args.trial)
        raise
    receipt['ownership'] = {'shutdown': 'verified', 'release': state}
    receipt['stopped'] = stopped
    parent_root = PRIVATE / 'parents' / BASE_PARENT.replace(':', '-')
    if not (parent_root / 'manifest.json').exists():
        fr01.extract(parent / fr01.IMG, parent_root)
        (parent_root / 'manifest.json').write_text(
            json.dumps(fr01.manifest(parent_root), indent=1), encoding='utf-8')
    trial_root = fr01.extract(machine / fr01.IMG, NATIVE / 'extracts' / args.trial)
    receipt['database'] = fr01.database_changes(parent_root, trial_root)
    saved = trial_root / 'DESKMATE' / 'QRECORD.FIL'
    if saved.exists():
        data = saved.read_bytes()
        receipt['saved'] = {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
        candidate = next(iter(candidates.values())) if candidates else None
        receipt['structure'] = analyse(data, candidate)
        receipt['saved']['records'] = receipt['structure']['data_table']['count']
        receipt['saved']['ids'] = receipt['structure']['index_order_ids']
        receipt['saved']['keys'] = receipt['structure']['index_order_keys']
        published = NATIVE / 'saved' / args.trial
        published.mkdir(parents=True, exist_ok=True)
        (published / 'QRECORD.FIL').write_bytes(data)
    out = write_receipt(receipt, args.trial)
    summary = {key: receipt[key] for key in ('trial', 'stopped', 'saved', 'ownership')}
    summary['changed'] = receipt['database']['changed']
    summary['receipt'] = str(out)
    if 'structure' in receipt:
        stats = receipt['structure']
        summary['index'] = {'pages': stats['index_pages'],
                            'groups': {key: value['tuples']
                                       for key, value in stats['group_ranges'].items()},
                            'routing': {key: ('sentinel' if value['sentinel']
                                              else value['routing_hex'])
                                        for key, value in stats['group_ranges'].items()},
                            'data_pages': stats['data_pages'],
                            'size': stats['size']}
        if 'equals_candidate' in stats:
            summary['equals_candidate'] = stats['equals_candidate']
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
