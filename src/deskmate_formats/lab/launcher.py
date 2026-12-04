"""Launch a private Windows research machine, visibly by default, held at 0 ms.

This is the same qualified launch path that used to live only in
``tools/86box_launch.py``, moved into the package so an installed wheel can invoke
it by module name. ``tools/86box_launch.py`` remains a compatibility entry point.

All guest control remains in the automation client. No GUI clicks, host key
injection, cross-session launch, token printing or emulator modifications are
performed.

Ownership
---------
With ``--lab-registry``, ``--lab-reservation``, ``--lab-instance`` and
``--lab-ticket`` the launcher proves that the *exact* reservation holds every
resource this instance needs, and redeems a one-shot ticket the authenticated
controller minted. The controller token itself never reaches this process, so the
capability that authorises ownership does not travel through a command line.
Without those arguments the launcher behaves exactly as before: a legacy campaign
can start a machine it already owns, and that path is documented as outside the
registry's enforcement boundary.
"""

import argparse
import configparser
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import socket
import stat
import subprocess
import sys
import time
import uuid

from deskmate_formats.automation.client import Client, ProtocolError

#: Repository root when running from a checkout, else None. Used only for the
#: "do not launch a machine that lives inside the repository" guard.
ROOT = Path(__file__).resolve().parents[3]
if not (ROOT / 'tools').is_dir():
    ROOT = None
MODES = ('visible', 'headless', 'background')

#: Failures a *starting* emulator can produce before it is ready to answer.
#: They are retried until the readiness deadline; anything else ends the wait.
#: ``TimeoutError`` is ``socket.timeout``: under three concurrent launches the
#: automation server accepted the connection but did not reply inside the client's
#: three-second bound, and letting that propagate aborted the whole readiness wait.
#: The emulators were running and held; two of three launches were reported
#: ``startup_failed`` and their instances settled ``uncertain`` for that reason.
READY_RETRY_ERRORS = (ConnectionError, FileNotFoundError, ProtocolError, TimeoutError)


def command(executable, machine, global_config, port, seed):
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError('invalid loopback port')
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError('seed must be an unsigned 32-bit integer')
    return [str(executable), '--vmpath', str(machine), '--global', str(global_config),
            '--automation', f'tcp:127.0.0.1:{port}', '--automation-hold',
            '--automation-seed', str(seed), '--nohook']


def child_environment(runtime, mode, environment=None):
    if mode not in MODES:
        raise ValueError('unknown display mode')
    env = dict(os.environ if environment is None else environment)
    env['PATH'] = str(runtime) + os.pathsep + env.get('PATH', '')
    env['QT_QPA_PLATFORM'] = 'offscreen' if mode == 'headless' else 'windows'
    return env


def observer_preferences(machine, run):
    """Back up before changing only host input preferences on a working profile."""
    cfg = machine / '86box.cfg'
    if (machine / 'baseline-manifest.json').exists() or not cfg.stat().st_mode & stat.S_IWRITE:
        raise ValueError('clone the sealed/read-only baseline into a writable working directory')
    original = cfg.read_bytes()
    parser = configparser.ConfigParser(interpolation=None)
    parser.read_string(original.decode('utf-8-sig'))
    # This revision's keyboard_input() applies the capture gate to socket keys too.
    # Keep the proven uncaptured socket path; --nohook and SW_SHOWNOACTIVATE
    # reduce host interference without claiming a host-input firewall.
    wanted = {'General': {'kbd_req_capture': '0'},
              'Input devices': {'mouse_input_mode_initial': '0'}}
    changed = any(not parser.has_option(s, k) or parser[s][k] != v
                  for s, fields in wanted.items() for k, v in fields.items())
    if changed:
        with (run / '86box.cfg.before').open('xb') as out:
            out.write(original)
        for section, fields in wanted.items():
            if not parser.has_section(section):
                parser.add_section(section)
            parser[section].update(fields)
        with cfg.open('w', encoding='utf-8', newline='\n') as out:
            parser.write(out)
    return hashlib.sha256(cfg.read_bytes()).hexdigest()


def windows_state(pid):
    """Read-only Win32 diagnostics, independent of .NET MainWindowHandle caching."""
    if os.name != 'nt':
        raise OSError('window diagnostics require Windows')
    user = ctypes.WinDLL('user32', use_last_error=True)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.ProcessIdToSessionId.argtypes = [wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    kernel.ProcessIdToSessionId.restype = wintypes.BOOL
    session = wintypes.DWORD()
    if not kernel.ProcessIdToSessionId(pid, ctypes.byref(session)):
        raise ctypes.WinError(ctypes.get_last_error())
    user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user.GetWindowThreadProcessId.restype = wintypes.DWORD
    user.IsWindowVisible.argtypes = [wintypes.HWND]
    user.IsWindowVisible.restype = wintypes.BOOL
    user.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user.GetWindowTextW.restype = ctypes.c_int
    user.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user.GetWindowRect.restype = wintypes.BOOL
    user.GetClipCursor.argtypes = [ctypes.POINTER(wintypes.RECT)]
    user.GetClipCursor.restype = wintypes.BOOL
    user.GetForegroundWindow.restype = wintypes.HWND

    class GuiInfo(ctypes.Structure):
        _fields_ = [('cbSize', wintypes.DWORD), ('flags', wintypes.DWORD),
                    ('active', wintypes.HWND), ('focus', wintypes.HWND),
                    ('capture', wintypes.HWND), ('menu_owner', wintypes.HWND),
                    ('move_size', wintypes.HWND), ('caret', wintypes.HWND),
                    ('caret_rect', wintypes.RECT)]

    user.GetGUIThreadInfo.argtypes = [wintypes.DWORD, ctypes.POINTER(GuiInfo)]
    user.GetGUIThreadInfo.restype = wintypes.BOOL
    windows = []
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    @callback_type
    def collect(hwnd, unused):
        owner = wintypes.DWORD()
        thread = user.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid:
            title = ctypes.create_unicode_buffer(1024)
            user.GetWindowTextW(hwnd, title, len(title))
            rect = wintypes.RECT()
            bounds = None
            if user.GetWindowRect(hwnd, ctypes.byref(rect)):
                bounds = [rect.left, rect.top, rect.right, rect.bottom]
            info = GuiInfo()
            info.cbSize = ctypes.sizeof(info)
            capture = int(info.capture or 0) if user.GetGUIThreadInfo(thread, ctypes.byref(info)) else None
            windows.append({'hwnd': int(hwnd), 'title': title.value,
                            'visible': bool(user.IsWindowVisible(hwnd)),
                            'bounds': bounds, 'capture_hwnd': capture})
        return True

    user.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
    user.EnumWindows.restype = wintypes.BOOL
    if not user.EnumWindows(collect, 0):
        raise ctypes.WinError(ctypes.get_last_error())
    rect = wintypes.RECT()
    clip = None
    if user.GetClipCursor(ctypes.byref(rect)):
        clip = [rect.left, rect.top, rect.right, rect.bottom]
    return {'session_id': session.value, 'windows': windows, 'cursor_clip': clip,
            'foreground_hwnd': int(user.GetForegroundWindow() or 0)}


def config_media(machine):
    """Absolute paths an emulator configuration references.

    Used only to refuse a configuration that reaches outside the machine directory
    into an undeclared writable path. The registry cannot know what a guest writes,
    so this is a conservative check on what the configuration itself declares, not
    a proof that nothing else is touched.
    """
    cfg = machine / '86box.cfg'
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read_string(cfg.read_bytes().decode('utf-8-sig'))
    except (configparser.Error, UnicodeDecodeError) as error:
        raise ValueError('machine configuration is not readable; clone and normalise '
                         'it before launching') from error
    suffixes = ('.img', '.ima', '.vhd', '.vfd', '.iso', '.bin', '.cfg', '.nvr')
    found = set()
    for section in parser.sections():
        for _, value in parser.items(section):
            candidate = value.strip().strip('"')
            if (len(candidate) > 3 and os.path.isabs(candidate)
                    and candidate.lower().endswith(suffixes)):
                found.add(candidate)
    return found


def redeem(registry_dir, reservation, instance, ticket, machine, port):
    """Spend this attempt's one-shot ticket, after proving it is this instance's.

    Two invocations of one command can both pass the read-only proof; the registry's
    atomic redemption is what leaves exactly one of them holding the attempt. Only
    that invocation may publish settlement evidence afterwards, so a replay is
    refused here -- where nothing is written -- rather than in the region that
    records a refusal.

    Token-free: the launcher never receives the controller token that authorises
    ownership, only a one-shot ticket whose digest the registry stored. A replayed
    command finds the ticket spent, and an instance that is not ``starting`` cannot
    be launched at all.
    """
    from deskmate_formats.lab import launch as lab
    lab.verify_instance(registry_dir, reservation, instance, ticket=ticket,
                        machine=machine, port=port)
    lab.consume_launch_ticket(registry_dir, reservation, instance, ticket)
    return {'reservation': reservation, 'instance': instance}


def declared_media(registry_dir, reservation, machine):
    """Refuse a configuration reaching writable media this reservation never declared.

    A path the configuration names outside the machine directory but that the
    reservation did not declare could be another campaign's writable image, so it is
    refused here. This runs after redemption, which is what makes the refusal
    attributable to the attempt that spent the ticket rather than to a replay.
    """
    import os as _os
    from deskmate_formats.lab import launch as lab
    from deskmate_formats.lab import resources
    declared = lab.declared_media(registry_dir, reservation)
    root = resources.canonical_path(str(machine))
    separator = _os.sep
    for path in config_media(machine):
        canonical = resources.canonical_path(path)
        if canonical == root or canonical.startswith(root.rstrip(separator) + separator):
            continue
        if canonical in declared:
            continue
        raise ValueError('the machine configuration references a writable path this '
                         'reservation did not declare')


def attempt(lab, port, mode, seed):
    """Identity of one launch attempt, as the controller can verify it.

    The ticket digest is the value only the launcher invocation of this attempt can
    learn from the controller, so a receipt carrying it belongs to this attempt.
    Port, mode and seed are recorded with it so a receipt stays attributable when a
    reservation holds more than one instance.
    """
    record = {'mode': mode, 'port': port, 'seed': seed,
              'lab_reservation': None, 'lab_instance': None, 'lab_ticket_sha256': None}
    if lab is not None:
        record.update(lab_reservation=lab[1], lab_instance=lab[2],
                      lab_ticket_sha256=hashlib.sha256(lab[3].encode('utf-8')).hexdigest())
    return record


def refuse(receipt_target, attempt, error):
    """Publish a refusal that certainly happened, for the attempt that ordered it.

    Called only from the region above ``Popen`` **and** only after this invocation
    spent the attempt's ticket, so the record is positive evidence the controller can
    act on. A replayed command is refused during redemption and never reaches here,
    so it can neither replace the record of a launch that already happened nor claim
    that no emulator exists. The write is exclusive for the same reason: an existing
    record for the attempt is never overwritten.

    The spawn receipt is written *after* ``Popen``; when that write is lost nothing is
    published here, and the controller keeps the instance uncertain instead of
    inferring a refusal from silence.
    """
    if receipt_target is None:
        return
    record = dict(attempt, state='refused-before-spawn',
                  error=f'{type(error).__name__}: {error}'[:500])
    try:
        with Path(receipt_target).open('x', encoding='utf-8') as out:
            out.write(json.dumps(record, indent=2))
    except OSError:
        return


def launch(executable, machine, runtime, mode='visible', port=8765, seed=1, timeout=20,
           lab=None, receipt_target=None):
    receipt_file = Path(receipt_target) if receipt_target is not None else None
    attempt_record = attempt(lab, port, mode, seed)
    # Only the invocation that spent this attempt's ticket may publish a refusal for
    # it. Redemption is therefore the first thing a ticketed launch does, and a
    # replayed command -- one whose ticket is already spent -- is refused there with
    # nothing written. A legacy launch has no ticket, so it has no attempt the
    # controller can verify and publishes no settlement evidence either.
    redeemed = False
    try:
        if lab is not None:
            redeem(lab[0], lab[1], lab[2], lab[3], machine, port)
            redeemed = True
            declared_media(lab[0], lab[1], machine)
        if os.name != 'nt':
            raise OSError('this launcher currently targets Windows')
        if mode not in MODES or timeout <= 0:
            raise ValueError('invalid display mode or startup timeout')
        executable, machine, runtime = (Path(p).resolve(strict=True)
                                        for p in (executable, machine, runtime))
        command(executable, machine, 'validation-only', port, seed)
        if ROOT is not None and machine.is_relative_to(ROOT):
            raise ValueError('use a private machine outside the repository')
        if not executable.is_file() or not runtime.is_dir():
            raise ValueError('use an executable/runtime and a private machine outside the repository')
        cfg = machine / '86box.cfg'
        if (machine / 'baseline-manifest.json').exists() or not cfg.stat().st_mode & stat.S_IWRITE:
            raise ValueError('clone the sealed/read-only baseline into a writable working directory')
        if (machine / 'automation.token').exists():
            raise ValueError('token already exists; inspect process state/stale token before launching')
        initial = windows_state(os.getpid())
        if mode == 'visible' and initial['session_id'] == 0:
            raise ValueError('visible launch requires the interactive user session, not service session 0')
        # Check without contacting or disturbing any existing automation service.
        # The probe binds loopback explicitly; it never binds a wildcard address.
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.bind(('127.0.0.1', port))
        run = machine / ('launch-' + uuid.uuid4().hex)
        run.mkdir()
        config_hash = observer_preferences(machine, run)
        global_config = run / '86box-global.cfg'
        global_config.write_text('[Emulator]\ndo_auto_pause = 0\ndo_auto_dialog_pause = 0\n',
                                 encoding='ascii')
        args = command(executable, machine, global_config, port, seed)
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        # Request display without taking keyboard focus; background preserves legacy SW_HIDE.
        startup.wShowWindow = 4 if mode == 'visible' else 0
        receipt = dict(attempt_record, command=args, creationflags=0,
                       show_window=startup.wShowWindow, config_sha256=config_hash,
                       executable_sha256=hashlib.sha256(executable.read_bytes()).hexdigest(),
                       caller_session_id=initial['session_id'],
                       foreground_before=initial['foreground_hwnd'], state='starting')
        if receipt_file is None:
            receipt_file = run / 'launch.json'
        if not receipt_file.parent.is_dir():
            receipt_file.parent.mkdir(parents=True)
    except (OSError, ValueError, RuntimeError) as refusal:
        # Every statement above precedes Popen, so no emulator can be running yet.
        # Publishing it is still reserved to the invocation that redeemed the ticket:
        # a registry refusal (spent ticket, wrong reservation, wrong port) says this
        # command is not the attempt, and must leave the attempt's record alone.
        if redeemed:
            refuse(receipt_file, attempt_record, refusal)
        raise
    with (run / 'startup.log').open('xb') as log:
        process = subprocess.Popen(args, cwd=machine, env=child_environment(runtime, mode),
            startupinfo=startup, creationflags=0, stdin=subprocess.DEVNULL,
            stdout=log, stderr=subprocess.STDOUT)
    receipt['pid'] = process.pid
    # Write the spawn record before the readiness wait, so a failed or timed-out
    # readiness still leaves a trustworthy source for the process identity.
    try:
        from deskmate_formats.observer.process_health import process_health_identity
        receipt['process_identity'] = process_health_identity(process.pid)
    except Exception:
        receipt['process_identity'] = None
    receipt_file.write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    try:
        deadline = time.monotonic() + timeout
        ready = False
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(f'emulator exited ({process.returncode}); inspect {run / "startup.log"}')
            token_file = machine / 'automation.token'
            if token_file.exists() and token_file.stat().st_size >= 64:
                try:
                    with Client(token_file, port=port, timeout=min(timeout, 3)) as client:
                        status, identity = client.status(), client.info()
                    window = windows_state(process.pid)
                    if mode != 'visible' or any(w['visible'] and '86Box' in w['title'] for w in window['windows']):
                        ready = True
                        break
                except READY_RETRY_ERRORS:
                    pass  # The only requests here are authentication, status and info.
            time.sleep(0.1)
        if not ready:
            raise TimeoutError('startup/window readiness timed out; inspect launch receipt; no automatic kill')
        if status.get('held') is not True or status.get('paused') is not False or status.get('ms') != 0:
            raise RuntimeError('machine did not start held and unpaused at 0 ms')
        if window['session_id'] != initial['session_id']:
            raise RuntimeError('unexpected process session')
        receipt.update(state='ready', status=status, info=identity, window_state=window)
    except Exception as exc:
        receipt.update(state='startup_failed', error=str(exc))
        raise
    finally:
        receipt_file.write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    return receipt_file, receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--machine', required=True, type=Path)
    parser.add_argument('--exe', type=Path, default=Path('C:/DeskMateLab/builds/86box-automation/src/86Box.exe'))
    parser.add_argument('--runtime', type=Path, default=Path('C:/msys64/ucrt64/bin'))
    parser.add_argument('--mode', choices=MODES, default='visible')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--seed', type=int, default=1)
    parser.add_argument('--timeout', type=float, default=20,
                        help='startup/window readiness window in seconds')
    parser.add_argument('--lab-registry', type=Path,
                        help='private lab registry the reservation lives in')
    parser.add_argument('--lab-reservation')
    parser.add_argument('--lab-instance')
    parser.add_argument('--lab-ticket',
                        help='one-shot launch ticket minted by the authenticated controller')
    parser.add_argument('--receipt', type=Path,
                        help='write the launch receipt here as soon as the process exists')
    args = parser.parse_args()
    lab = None
    if args.lab_reservation or args.lab_instance or args.lab_registry or args.lab_ticket:
        if not (args.lab_registry and args.lab_reservation and args.lab_instance
                and args.lab_ticket):
            raise ValueError('--lab-registry, --lab-reservation, --lab-instance and '
                             '--lab-ticket must be given together')
        lab = (args.lab_registry, args.lab_reservation, args.lab_instance, args.lab_ticket)
    path, receipt = launch(args.exe, args.machine, args.runtime, args.mode, args.port,
                           args.seed, timeout=args.timeout, lab=lab,
                           receipt_target=args.receipt)
    print(json.dumps({'pid': receipt['pid'], 'mode': receipt['mode'],
                      'state': receipt['state'], 'private_receipt': str(path),
                      'process_identity': receipt.get('process_identity')}, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError) as exc:
        print(f'86Box launch: {exc}', file=sys.stderr)
        raise SystemExit(2)
