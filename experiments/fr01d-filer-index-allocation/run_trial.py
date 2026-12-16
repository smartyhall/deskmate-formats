"""FR-01D native sessions: sorted routed-index allocation and conditional Find.

Campaign ``format-fr01d-filer-index-allocation``. Every session clones this
campaign's own mouse-ready base (a clone of the FR-01C mouse-ready parent),
proves the resident diagnostic is advancing, then drives native Filer 3.05 over
the authenticated automation socket.

Two families:

* ``s-t***`` delivers a one-record QRECORD whose DATA descriptor declares sort
  ordinal ``1`` and nothing else changed, then inserts records natively until
  the table holds the stated total. That measures whether the declaration alone
  changes group fill, routing keys and page allocation from the FR-01C
  no-ordinal control.
* ``u-t***`` starts from the same base without the ordinal, grows natively,
  then invokes Records -> Sort, so the effect of the command itself is separate
  from the effect of having the declaration in the file.

The gates are the FR-01C ones, unchanged: campaign registration, the reviewed
installed controller with ``filer_writer.py`` the only permitted difference,
the measured mouse-readiness receipt, and reservation ownership released only
after a verified stop.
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

_fr01_spec = importlib.util.spec_from_file_location(
    'fr01_lifecycle_run_trial', ROOT / 'experiments' / 'fr01-filer-lifecycle' / 'run_trial.py')
fr01 = importlib.util.module_from_spec(_fr01_spec)
_fr01_spec.loader.exec_module(fr01)

_structure_spec = importlib.util.spec_from_file_location(
    'fr01c_structure',
    ROOT / 'experiments' / 'fr01c-filer-index-boundaries' / 'structure.py')
structure = importlib.util.module_from_spec(_structure_spec)
_structure_spec.loader.exec_module(structure)
import profiles  # noqa: E402

import deskmate_formats  # noqa: E402
from deskmate_formats import filer  # noqa: E402
from deskmate_formats.automation.client import Client  # noqa: E402
from deskmate_formats.automation.pointer import MemoryMouseOracle, Pointer, PointerError  # noqa: E402
from deskmate_formats.lab import launch as lab_launch  # noqa: E402
from deskmate_formats.lab import launcher as lab_launcher  # noqa: E402
from deskmate_formats.lab import resources as lab_resources  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    'fr01b_controller_gate',
    ROOT / 'experiments' / 'fr01b-filer-writer-expansion' / 'controller_gate.py')
gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate)

PORT = 8794
PRIVATE = ROOT / 'local-results' / 'fr01d'
fr01.PORT = PORT
fr01.PRIVATE = PRIVATE
fr01.WORK_ROOT = fr01.MACHINES / 'fr01d-local'

FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated' / 'filer'
CAMPAIGN = 'format-fr01d-filer-index-allocation'
PREFLIGHT_KIND = 'fr01d-mouse-readiness'
PREFLIGHT_VERSION = 1
EVIDENCE_KIND = 'measured'
NATIVE = PRIVATE / 'native'
BASE_NAME = 'fr01d-mouse-base'
BASE_PARENT = f'trial:{BASE_NAME}'
SEALED_PARENT = 'fr01c-mouse-base'
MDIAG_SHA256 = 'b79d1f1379cdde704c2b00c8ca51a837e836476313d0c9969794207c6bbf6066'
CTRL_E = 0x1e
CTRL = 0x1d
RECORD_KEYS = {'first': 0x21, 'next': 0x31, 'previous': 0x19, 'last': 0x26}
#: Records menu geometry measured from the FR-01C ``w-probe-menu`` capture at
#: 640x480: items sit at x=140 and these y coordinates.
MENU = {'find': (140, 223), 'sort': (140, 240), 'count': (140, 257)}


def boot():
    return [('step', 22000), ('type', 'VER\n'), ('step', 600), ('shot', 'dos'),
            ('type', 'CD \\DESKMATE\n'), ('step', 300),
            ('type', 'MDIAG\n'), ('step', 900),
            ('mousecheck', 'session-preflight'),
            ('type', 'DESK FILER\n'), ('step', 6000)]


def deliver_sorted_base():
    """Cold boot, replace QRECORD.FIL with the sorted one-record specimen."""
    return [('step', 22000), ('type', 'VER\n'), ('step', 600), ('shot', 'dos'),
            ('floppy', 0, 'PENDING'), ('step', 600)] \
        + dos_copy.replace_actions(
            r'A:\SORT1.FIL', r'C:\DESKMATE\QRECORD.FIL', tag='SORT', shot='copied-sorted')


def open_database(*, suffix=''):
    return [('type', 'QRECORD.FIL'), ('step', 300), ('tap', fr01.DOWN),
            ('step', 200), ('tap', fr01.ENTER), ('step', 2200),
            ('shot', f'opened{suffix}')]


def count_records(*, suffix=''):
    return [('tap', fr01.F4), ('step', 250)] + [('tap', fr01.DOWN)] * 10 + [
        ('step', 200), ('tap', fr01.ENTER), ('step', 1500), ('shot', f'count{suffix}'),
        ('tap', fr01.ENTER), ('step', 800)]


def close_and_save(*, suffix=''):
    return [('tap', fr01.ESC), ('step', 2500), ('shot', f'saved{suffix}')]


def values_for(total, *, width=4, order='ascending', kind='sequence'):
    if kind == 'duplicate':
        return ['DUPL'] * (total - 1)
    if kind == 'prefix':
        return [f'PRE{index:02d}' for index in range(total - 1)]
    keys = [key(index, width) for index in range(total - 1)]
    return keys[::-1] if order == 'descending' else keys


def key(index, width=4):
    if width == 4:
        return f'R{index + 16:03d}'
    if width == 6:
        return f'R{index + 16:03d}AA'
    raise ValueError(f'unsupported key width {width}')


def insert(value):
    return [('mod', CTRL, CTRL_E), ('step', 550), ('type', value), ('step', 260)]


def growth_actions(total, *, width=4, order='ascending', kind='sequence', sorted=True):
    actions = deliver_sorted_base() if sorted else boot()
    actions += [('type', 'CD \\DESKMATE\n'), ('step', 300),
                ('type', 'MDIAG\n'), ('step', 900),
                ('mousecheck', 'session-preflight'),
                ('type', 'DESK FILER\n'), ('step', 6000)] if sorted else []
    actions += open_database()
    for value in values_for(total, width=width, order=order, kind=kind):
        actions += insert(value)
    actions += [('step', 400), ('shot', 'grown')] + count_records() + close_and_save()
    return actions


def sort_by_first_column():
    """Choose the only field in Sort Records and confirm it.

    Geometry from the ``p-sort-dialog`` capture: Fields FTXT_A, Sort Order
    empty, ``Add to Sort`` at (210, 296) and ``OK`` at (350, 296).
    """
    return [('shot', 'sort-dialog'),
            ('pointer-click', 100, 150, 'field-FTXT_A'), ('step', 400),
            ('pointer-click', 100, 150, 'field-FTXT_A-again'), ('step', 400),
            ('pointer-click', 210, 296, 'add-to-sort'), ('step', 400),
            ('pointer-click', 210, 296, 'add-to-sort-again'), ('step', 900),
            ('shot', 'sort-order'),
            ('pointer-click', 350, 296, 'sort-ok'), ('step', 400),
            ('pointer-click', 350, 296, 'sort-ok-again'), ('step', 2500),
            ('shot', 'sorted')]


def sort_selected_field():
    """Select FTXT_A explicitly, add it, confirm the order, then accept.

    The first probe clicked ``Add to Sort`` and left Sort Order empty, so this
    action list selects the field in the list first and presses Enter on the
    focused button before OK.
    """
    return [('shot', 'sort-dialog'),
            ('pointer-click', 100, 150, 'field-FTXT_A'), ('step', 400),
            ('pointer-click', 100, 150, 'field-FTXT_A-again'), ('step', 400),
            ('pointer-click', 210, 296, 'add-to-sort'), ('step', 400),
            ('pointer-click', 210, 296, 'add-to-sort-again'), ('step', 900),
            ('shot', 'sort-order-after-click'),
            ('pointer-click', 350, 296, 'sort-ok'), ('step', 400),
            ('pointer-click', 350, 296, 'sort-ok-again'), ('step', 2500),
            ('shot', 'sorted')]


def sort_space_activation():
    """Focus ``Add to Sort`` and activate it with Space, not Enter.

    Enter activates the dialog's default button, which closed the dialog without
    adding a key. Space acts on the focused button.
    """
    return [('shot', 'sort-dialog'),
            ('pointer-click', 100, 150, 'field-FTXT_A'), ('step', 400),
            ('pointer-click', 100, 150, 'field-FTXT_A-again'), ('step', 400),
            ('pointer-click', 210, 296, 'add-to-sort'), ('step', 400),
            ('tap', fr01.SPACE), ('step', 900), ('shot', 'sort-order-after-space'),
            ('pointer-click', 350, 296, 'sort-ok'), ('step', 400),
            ('pointer-click', 350, 296, 'sort-ok-again'), ('step', 2500),
            ('shot', 'sorted')]


def sort_field_probe():
    """Try the field list's own activation before the button."""
    return [('shot', 'sort-dialog'),
            ('pointer-click', 100, 150, 'field-FTXT_A'), ('step', 400),
            ('tap', fr01.ENTER), ('step', 900), ('shot', 'after-enter-on-field'),
            ('pointer-double', 100, 150, 'field-FTXT_A-double'), ('step', 900),
            ('shot', 'after-double-field'),
            ('pointer-click', 210, 296, 'add-to-sort'), ('step', 900),
            ('shot', 'sort-order'),
            ('pointer-click', 350, 296, 'sort-ok'), ('step', 400),
            ('pointer-click', 350, 296, 'sort-ok-again'), ('step', 2500),
            ('shot', 'sorted')]


def sort_right_arrow():
    """Move the highlighted field into Sort Order with the keyboard."""
    return [('shot', 'sort-dialog'), ('tap', fr01.RIGHT), ('step', 900),
            ('shot', 'after-right'),
            ('pointer-click', 350, 296, 'sort-ok'), ('step', 400),
            ('pointer-click', 350, 296, 'sort-ok-again'), ('step', 2500),
            ('shot', 'sorted')]


def menu_item(name):
    """Open the Records menu and choose an item by keystroke.

    Measured on 2026-12-14: eight Down presses from the opened menu reach
    ``Find...`` (the capture is ``sort-dialog`` because the probe that found it
    was aiming at Sort), and nine reach ``Sort...``.
    """
    steps = {'find': 8, 'sort': 9, 'count': 10}[name]
    return [('tap', fr01.F4), ('step', 300)] + [('tap', fr01.DOWN)] * steps + [
        ('step', 250), ('tap', fr01.ENTER), ('step', 1200)]


TRIALS = {
    's-t002': {'total': 2, 'sorted': True},
    's-t019': {'total': 19, 'sorted': True},
    's-t020': {'total': 20, 'sorted': True},
    's-t021': {'total': 21, 'sorted': True},
    's-t040': {'total': 40, 'sorted': True},
    's-t041': {'total': 41, 'sorted': True},
    's-t042': {'total': 42, 'sorted': True},
    's-t061': {'total': 61, 'sorted': True},
    's-t062': {'total': 62, 'sorted': True},
    's-t079': {'total': 79, 'sorted': True},
    's-t080': {'total': 80, 'sorted': True},
    's-t081': {'total': 81, 'sorted': True},
    's-t082': {'total': 82, 'sorted': True},
    's-t101': {'total': 101, 'sorted': True},
    's-t102': {'total': 102, 'sorted': True},
    's-t021-dup': {'total': 21, 'sorted': True, 'kind': 'duplicate'},
    's-t021-prefix': {'total': 21, 'sorted': True, 'kind': 'prefix'},
    's-t042-dup': {'total': 42, 'sorted': True, 'kind': 'duplicate'},
    's-t042-prefix': {'total': 42, 'sorted': True, 'kind': 'prefix'},
    'u-t021-sort': {'total': 21, 'sorted': False, 'invoke_sort': True},
    'u-t042-sort': {'total': 42, 'sorted': False, 'invoke_sort': True},
    'p-sort-dialog': {'total': 21, 'sorted': False, 'invoke_sort': True},
    'u-t021-sorted': {'total': 21, 'sorted': False, 'sort_now': True},
    'u-t042-sorted': {'total': 42, 'sorted': False, 'sort_now': True},
    'u-t042-sorted2': {'total': 42, 'sorted': False, 'sort_now': 'selected'},
    'u-t042-sorted3': {'total': 42, 'sorted': False, 'sort_now': 'space'},
    'p-sort-field': {'total': 42, 'sorted': False, 'sort_now': 'probe'},
    'p-sort-right': {'total': 42, 'sorted': False, 'sort_now': 'right'},
}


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


def registration_problems(campaign, branch):
    if not branch:
        return ['the checked-out branch is not a named branch; refusing to reserve']
    pattern = getattr(lab_resources, '_BRANCH', None)
    if pattern is None:
        return ['the installed registry does not expose its campaign-branch validator']
    problems = []
    if not pattern.fullmatch(branch):
        problems.append(f'the registry cannot register campaign {campaign!r} on branch '
                        f'{branch!r}: invalid campaign branch')
    try:
        with lab_resources.open_registry(None) as registry:
            record = registry.campaign(campaign)
    except (OSError, lab_resources.ResourceError) as exc:
        return [f'the default registry could not be read: {exc}']
    if record is None:
        problems.append(f'campaign {campaign!r} is not registered in the default registry')
    elif record.branch != branch:
        problems.append(f'the registered branch {record.branch!r} is not the checked-out '
                        f'branch {branch!r}')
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
        problems.append('the imported launch() does not resolve the default registry')
    if not Path(identity.get('launch_module', '')).is_file():
        problems.append('the imported launch module has no readable file')
    return problems


def preflight_problems(receipt, *, base_sha256, base_machine_sha256=None,
                       base_trial=None, campaign=CAMPAIGN, launcher=None,
                       branch=None, controller=None, route=None):
    if not isinstance(receipt, dict):
        return ['preflight receipt is not a JSON object']
    problems = []
    if receipt.get('kind') != PREFLIGHT_KIND:
        problems.append(f"preflight kind is {receipt.get('kind')!r}")
    if receipt.get('version') != PREFLIGHT_VERSION:
        problems.append('preflight version mismatch')
    if receipt.get('campaign') != campaign:
        problems.append(f"preflight campaign is {receipt.get('campaign')!r}")
    if receipt.get('evidence_kind') != EVIDENCE_KIND:
        problems.append('preflight is not measured laboratory evidence')
    if branch is not None and receipt.get('branch') != branch:
        problems.append('preflight was measured on a different branch')
    recorded = receipt.get('controller')
    problems.extend(gate.binding_problems(recorded, expected_route=route))
    if controller is not None and isinstance(recorded, dict):
        for field in ('source_commit', 'installation_digest', 'origin_kind'):
            if recorded.get(field) != controller.get(field):
                problems.append(f'preflight was measured with a different controller ({field})')
    if receipt.get('ok') is not True:
        problems.append('preflight receipt is not marked ok')
    if receipt.get('sealed_baseline_modified') is not False:
        problems.append('preflight does not state that the sealed baseline was unmodified')
    base = receipt.get('base') or {}
    if base.get('sha256') != base_sha256:
        problems.append('preflight receipt was measured on a different base image')
    if base_trial is not None and base.get('trial') != base_trial:
        problems.append(f"preflight qualifies base trial {base.get('trial')!r}")
    if base.get('parent') != SEALED_PARENT:
        problems.append(f"preflight base descends from {base.get('parent')!r}")
    if base_machine_sha256 is not None and base.get('machine_sha256') != base_machine_sha256:
        problems.append('preflight was measured with a different boot configuration or NVRAM')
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
    pointer = receipt.get('pointer') or {}
    live = pointer.get('live') or {}
    delta = live.get('ticks_delta')
    if not isinstance(delta, int) or delta <= 0:
        problems.append('preflight did not observe an advancing guest diagnostic')
    calibration = pointer.get('calibration') or {}
    if calibration.get('ok') is not True:
        problems.append('preflight pointer calibration did not complete')
    return problems


def load_preflight(path, **kwargs):
    path = Path(path)
    if not path.is_file():
        raise SystemExit(f'mouse-readiness preflight receipt not found: {path}')
    receipt = json.loads(path.read_text(encoding='utf-8'))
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


def replay(machine, actions, shots, port, *, pointer_calibrate=False):
    token = machine / 'automation.token'
    records = []
    with Client(token, port=port, timeout=60) as client:
        client.hold()
        pointer = None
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
            elif kind == 'pointer-double':
                if pointer is None:
                    oracle = MemoryMouseOracle.discover(client)
                    oracle.verify_live()
                    pointer = Pointer(client, oracle=oracle, press_ms=200)
                    pointer.home()
                    pointer.calibrate()
                receipt = pointer.double_click_at(action[1], action[2])
                records.append({'label': action[3], 'target': [action[1], action[2]],
                                'ok': receipt.ok, 'actual': receipt.actual})
                if not receipt.ok:
                    raise RuntimeError(f'pointer double-click failed: {receipt.detail}')
            elif kind == 'pointer-click':
                if pointer is None:
                    oracle = MemoryMouseOracle.discover(client)
                    oracle.verify_live()
                    pointer = Pointer(client, oracle=oracle, press_ms=200)
                    origin = pointer.home()
                    calibration = pointer.calibrate()
                    records.append({'label': 'pointer-calibration', 'home': origin,
                                    'calibration': calibration.as_dict()})
                receipt = pointer.click_at(action[1], action[2])
                records.append({'label': action[3], 'click': {'target': [action[1], action[2]],
                                                              'ok': receipt.ok,
                                                              'actual': receipt.actual}})
                if not receipt.ok:
                    raise RuntimeError(f'pointer click failed: {receipt.detail}')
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
                    raise RuntimeError(f'in-session mouse readiness failed: {check}')
            elif kind == 'copycheck':
                records.append(dos_copy.verify_copy(
                    client, tag=action[1], label=action[2]))
            else:
                raise ValueError(f'unknown action {kind}')
        status = client.status()
        client.quit()
    return {'actions': len(actions), 'shots': records, 'final_status_ms': status.get('ms')}


def reservation_problems(entry, *, campaign, controller, instance, machine, port):
    if entry is None:
        return ['the reservation does not exist']
    problems = []
    if entry.campaign != campaign:
        problems.append(f'reservation belongs to campaign {entry.campaign!r}')
    if entry.controller != controller:
        problems.append('reservation belongs to another controller')
    item = entry.instances.get(instance)
    if item is None:
        return problems + [f'reservation has no instance {instance!r}']
    if Path(item.machine).resolve() != Path(machine).resolve():
        problems.append("the reserved machine directory is not this trial's machine")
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
        for field, expected in (('pid', pid), ('lab_reservation', reservation),
                                ('lab_instance', instance), ('port', int(port))):
            if record.get(field) != expected:
                problems.append(f'the spawn receipt disagrees on {field}')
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
            purpose=f'{CAMPAIGN} native sorted-index experiment',
            ttl_seconds=args.ttl)
        return reservation.id


def release(reservation, args, reason):
    token = Path(args.token_file).read_text(encoding='utf-8').strip()
    with lab_resources.open_registry(None) as registry:
        registry.release(reservation, campaign=args.campaign,
                         controller=args.controller, token=token, reason=reason)


def launch_mode(args):
    return 'headless' if getattr(args, 'headless', False) else 'visible'


def launch_registered(args):
    return lab_launch.launch(
        None, campaign=args.campaign, controller=args.controller,
        token_file=Path(args.token_file), reservation=args.reservation,
        instance=args.instance, mode=launch_mode(args), seed=fr01.SEED, timeout=180)


def analyse(data):
    result = structure.summary(data)
    result['parses_with_strict_reader'] = True
    try:
        filer.parse_bytes(data)
    except Exception as exc:
        result['parses_with_strict_reader'] = False
        result['strict_reader_error'] = f'{type(exc).__name__}: {exc}'
    table = result['data_table']
    result['sort_ordinals'] = table['sort_ordinals']
    route_matches = {}
    for group, expected in result['routing_expected'].items():
        actual = result['group_ranges'][group]['routing_hex']
        route_matches[group] = (expected is not None and actual == expected)
    result['route_matches_terminal_prefix'] = route_matches
    return result


def write_receipt(receipt, trial):
    (NATIVE / 'receipts').mkdir(parents=True, exist_ok=True)
    out = NATIVE / 'receipts' / f'{trial}.json'
    out.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    return out


def build_trial(name, trial):
    actions = growth_actions(trial['total'], width=trial.get('width', 4),
                             order=trial.get('order', 'ascending'),
                             kind=trial.get('kind', 'sequence'),
                             sorted=trial.get('sorted', True))
    if trial.get('invoke_sort') or trial.get('sort_now'):
        actions = actions[:-len(count_records()) - len(close_and_save())]
        actions += menu_item('sort')
        if trial.get('sort_now') == 'right':
            actions += sort_right_arrow()
        elif trial.get('sort_now') == 'probe':
            actions += sort_field_probe()
        elif trial.get('sort_now') == 'space':
            actions += sort_space_activation()
        elif trial.get('sort_now') == 'selected':
            actions += sort_selected_field()
        elif trial.get('sort_now'):
            actions += sort_by_first_column()
        else:
            actions += [('shot', 'sort-dialog'), ('tap', fr01.ESC), ('step', 500)]
        actions += count_records() + close_and_save()
    base = profiles.build_one() if trial.get('sorted', True) else None
    return actions, ({'SORT1.FIL': base} if base is not None else {})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial', nargs='?')
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--preflight', type=Path, required=False)
    parser.add_argument('--campaign', default=CAMPAIGN)
    parser.add_argument('--controller')
    parser.add_argument('--token-file', type=Path)
    parser.add_argument('--reservation')
    parser.add_argument('--instance', default='fr01d-trial')
    parser.add_argument('--port', type=int, default=PORT)
    parser.add_argument('--ttl', type=float, default=1800)
    parser.add_argument('--headless', action='store_true')
    parser.add_argument('--pointer-calibrate', action='store_true')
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

    trial = dict(TRIALS[args.trial])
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
    receipt = {'trial': args.trial, 'kind': trial.get('kind', 'sequence'),
               'port': args.port, 'window': launch_mode(args), 'branch': branch,
               'preflight': {'path': str(args.preflight.resolve()),
                             'kind': preflight.get('kind'),
                             'version': preflight.get('version'),
                             'base_trial': preflight.get('base', {}).get('trial'),
                             'base_sha256': preflight.get('base', {}).get('sha256'),
                             'base_machine_sha256': preflight.get('base', {}).get('machine_sha256')},
               'controller': {'identity': controller, 'verified_execution_route': route},
               'launcher': identity,
               'growth': {'total': trial['total'], 'sorted': trial.get('sorted', True),
                          'invoke_sort': trial.get('invoke_sort', False),
                          'values': values_for(trial['total'], width=trial.get('width', 4),
                                               order=trial.get('order', 'ascending'),
                                               kind=trial.get('kind', 'sequence'))},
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
        receipt['replay'] = replay(machine, actions, shots, args.port,
                                   pointer_calibrate=args.pointer_calibrate)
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
        receipt['structure'] = analyse(data)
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
                            'sort_ordinals': stats['sort_ordinals'],
                            'data_pages': stats['data_pages'],
                            'size': stats['size'],
                            'routes_match': stats['route_matches_terminal_prefix']}
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
