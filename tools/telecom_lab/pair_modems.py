"""Run a paired virtual-modem session between the two campaign stations.

This is the campaign-owned Layer B facility: each station's COM port is an 86Box
``automation`` character device, so it is visible to the emulator as an ordinary
serial port while the host code in this file supplies the modem behaviour.  One
loop reads what each guest wrote, feeds it to its virtual modem, ticks the modem
timers (guard time, ring cadence), and writes back everything the modem has to
say.  Carrier and ring are driven onto the guest's modem status lines.

Timing comes from one monotonic host clock.  The two guests boot independently
and their ``ms`` counters are not comparable, so a guest timestamp is recorded
as provenance only and is never used for guard or ring timing.  Each serial
receipt is one batch: the modem sees those bytes as arriving together.

Byte accounting is explicit.  A failed initial baseline read, a guest receipt's
loss counter, a write the destination only partly queued, and a write whose
acceptance was not reported all abort the session with the receipt preserved;
the runner never continues a transfer over a delivery it cannot establish.
``port_consumed`` is derived from the pinned ``taken`` counter and is one
aggregate port population: it includes CONNECT/RING/echo and anything queued
before the baseline, so it is not the relayed peer-payload count.  Only an
external check can set ``verified``, so the transport reports it as zero.  An
aborted session withholds buffered payload instead of offering it to the failed
destination; the receipt reports it under ``termination.undelivered`` with its
hex identity.

Every exit writes a receipt.  A setup failure, a failed baseline read and an
initial guest action that raises all end the run before the relay loop and
produce `status: "incomplete"`; no Autolog or Ctrl-chord input follows a failed
baseline.

Nothing here invents application behaviour: the modem is a Hayes-style subset
documented in ``deskmate_formats.telecom.modem``, and every byte either guest
sent or received is journaled.
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Imported as a module this file must not change sys.path: an import-time
# insertion of the checkout source would make the origin of deskmate_formats
# depend on import order. A direct script run still resolves the checkout.
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT / 'src'))

from deskmate_formats.automation.client import Client  # noqa: E402
from deskmate_formats.telecom.link import LinkError, SerialPort  # noqa: E402
from deskmate_formats.telecom.modem import ModemConfig, ModemPair, VirtualModem  # noqa: E402


def host_ms():
    """One monotonic millisecond clock shared by every modem timer."""
    return int(time.monotonic() * 1000)


def build_station(machine, port, com, number, baud, auto_answer, label):
    client = Client(Path(machine) / 'automation.token', port=port)
    client.execution_state(False)
    serial = SerialPort(client, port=com, name=label)
    serial.check_attached()
    config = ModemConfig(baud=baud, echo=False, verbose=True, auto_answer=auto_answer)
    modem = VirtualModem(number=number, config=config, name=label)
    modem.sink = serial.send
    return {'client': client, 'serial': serial, 'modem': modem, 'label': label}


CONTROL_ACTIONS = ('key', 'keys', 'text', 'click', 'capture')
CONTROL_MODIFIERS = {'ctrl': 0x1D, 'alt': 0x38}
CONTROL_MAX_CODES = 32
CONTROL_MAX_TEXT = 256
CONTROL_LABEL = re.compile(r'[A-Za-z0-9._-]{1,64}')


class ControlCommandError(ValueError):
    """A control instruction that failed validation before any mutation."""


def _bounded_int(value, low, high, field):
    if type(value) is not int or not low <= value <= high:
        raise ControlCommandError(f'{field} must be an integer {low}..{high}')
    return value


def validate_control(command, stations):
    """Return a normalized instruction, or raise before anything is sent.

    Everything a driver can get wrong is refused here rather than discovered
    half-way through a mutation: unknown actions, unknown or absent stations,
    unknown modifiers (which must never silently become Ctrl), out-of-range key
    codes, oversized code lists, non-ASCII text and unsafe capture labels.
    """
    if not isinstance(command, dict):
        raise ControlCommandError('control command must be a JSON object')
    action = command.get('action')
    if action not in CONTROL_ACTIONS:
        raise ControlCommandError(f'unknown action {action!r}')
    name = command.get('station')
    if not isinstance(name, str) or stations.get(name) is None:
        raise ControlCommandError(f'unknown station {name!r}')
    clean = {'station': name, 'action': action}
    if action == 'key':
        mods = command.get('mods', [])
        if not isinstance(mods, list):
            raise ControlCommandError('mods must be a list')
        for mod in mods:
            if mod not in CONTROL_MODIFIERS:
                raise ControlCommandError(f'unknown modifier {mod!r}')
        clean['mods'] = list(mods)
        clean['code'] = _bounded_int(command.get('code'), 1, 0x7F, 'code')
    elif action == 'keys':
        codes = command.get('codes')
        if not isinstance(codes, list) or not 1 <= len(codes) <= CONTROL_MAX_CODES:
            raise ControlCommandError(
                f'codes must be a list of 1..{CONTROL_MAX_CODES} key codes')
        clean['codes'] = [_bounded_int(code, 1, 0x7F, 'code') for code in codes]
        gap = command.get('gap', 0.2)
        if type(gap) not in (int, float) or not 0 <= gap <= 5:
            raise ControlCommandError('gap must be a number of seconds 0..5')
        clean['gap'] = float(gap)
    elif action == 'text':
        text = command.get('text')
        if not isinstance(text, str) or not 1 <= len(text) <= CONTROL_MAX_TEXT:
            raise ControlCommandError(
                f'text must be a string of 1..{CONTROL_MAX_TEXT} characters')
        if any(ord(ch) > 0x7F for ch in text):
            raise ControlCommandError('text must be ASCII')
        clean['text'] = text
    elif action == 'click':
        clean['x'] = _bounded_int(command.get('x'), 0, 8191, 'x')
        clean['y'] = _bounded_int(command.get('y'), 0, 8191, 'y')
    else:  # capture
        label = command.get('label')
        directory = command.get('directory')
        if not isinstance(label, str) or not CONTROL_LABEL.fullmatch(label):
            raise ControlCommandError('label must match [A-Za-z0-9._-]{1,64}')
        if not isinstance(directory, str) or not directory.strip():
            raise ControlCommandError('directory must be a non-empty path')
        clean['label'] = label
        clean['directory'] = directory
    return clean


def run_control(stations, path, journal):
    """Execute one queued control instruction while the relay owns the sockets.

    The relay keeps the automation connection for the whole session, so an
    interactive step has to be handed to it rather than opened beside it.  The
    instruction is validated before anything is sent, its intent is journaled
    before the mutation, and its outcome afterwards.  A successful automation
    call is reported as an accepted request, never as a completed guest action:
    the relay cannot see whether the application acted on the input.

    A malformed instruction produces a controlled failure receipt instead of an
    exception escaping the relay loop.  A modifier is tracked as soon as a
    key-down is attempted, so a press that fails after possible delivery is still
    released, and any press or release that cannot be confirmed is reported as
    ``uncertain`` rather than assumed clean.
    """
    target = Path(path)
    if not target.exists():
        return
    raw = None
    result = {'ok': False, 'accepted': False, 'guest_action_verified': False}
    try:
        try:
            raw = json.loads(target.read_text(encoding='utf-8'))
        except (OSError, ValueError) as exc:
            raise ControlCommandError(f'unreadable control command: {exc}') from exc
        command = validate_control(raw, stations)
    except ControlCommandError as exc:
        result['command'] = raw
        result['error'] = str(exc)
        result['phase'] = 'validation'
        journal({'event': 'control_rejected', 'command': raw, 'error': str(exc)})
        target.unlink(missing_ok=True)
        Path(str(path) + '.result').write_text(json.dumps(result, indent=1), encoding='utf-8')
        return

    target.unlink(missing_ok=True)
    result['command'] = command
    result['accepted'] = True
    journal({'event': 'control_intent', 'command': command})
    station = stations[command['station']]
    client = station['client']
    #: Codes this instruction tried to hold down.  Recorded before the call,
    #: because a key-down that raises may still have reached the guest.
    attempted = []
    #: Codes whose key-down the automation endpoint acknowledged.
    pressed = []

    def release_modifiers():
        """Release every modifier this instruction attempted to press.

        Returns ``(state, error)``.  The state is ``released`` only when every
        press was acknowledged and every release was confirmed, and ``uncertain``
        otherwise: a key-down that failed after possible delivery, or a release
        that raised, leaves the guest keyboard state unknown, and a stuck
        modifier corrupts later input.  Uncertainty is reported, never raised.
        """
        state = 'released'
        error = None
        if len(pressed) != len(attempted):
            state = 'uncertain'
            error = 'modifier press could not be verified'
        while attempted:
            code = attempted.pop()
            try:
                client.key('up', code)
            except Exception:  # noqa: BLE001 - uncertainty is reported, not raised
                state = 'uncertain'
                error = 'modifier release could not be verified'
            else:
                if code in pressed:
                    pressed.remove(code)
        pressed.clear()
        return state, error

    try:
        action = command['action']
        if action == 'key':
            for mod in command['mods']:
                code = CONTROL_MODIFIERS[mod]
                attempted.append(code)      # before the call: delivery is unknown
                client.key('down', code)
                pressed.append(code)
            client.tap(command['code'])
            state, error = release_modifiers()
            result['modifier_state'] = state
            # A modifier that may still be held leaves later instructions
            # unreliable, so the instruction is not reported as clean.
            result['ok'] = state == 'released'
            if error:
                result['error'] = error
        elif action == 'keys':
            for code in command['codes']:
                client.tap(code)
                time.sleep(command['gap'])
            result['ok'] = True
        elif action == 'text':
            client.type_ascii(command['text'])
            result['ok'] = True
        elif action == 'click':
            from deskmate_formats.automation.pointer import MemoryMouseOracle, Pointer
            oracle = MemoryMouseOracle.discover(client)
            pointer = Pointer(client, oracle)
            client.hold()
            time.sleep(0.2)
            try:
                receipt = pointer.click_at(command['x'], command['y'])
            finally:
                release_modifiers()
                client.release()
            result['detail'] = receipt.detail
            result['pointer_ok'] = bool(receipt.ok)
            result['ok'] = bool(receipt.ok)
            if not receipt.ok:
                result['error'] = receipt.detail or 'pointer click failed'
        else:  # capture
            png = client.framebuffer()[0]
            target_png = Path(command['directory']) / f"{station['label']}-{command['label']}.png"
            target_png.parent.mkdir(parents=True, exist_ok=True)
            target_png.write_bytes(png)
            result['capture'] = str(target_png)
            result['ok'] = True
    except Exception as exc:  # noqa: BLE001 - report to the driver, do not abort
        result['ok'] = False
        result['error'] = str(exc)
        if attempted:
            result['modifier_state'], release_error = release_modifiers()
            if release_error:
                result['modifier_error'] = release_error
    journal({'event': 'control_outcome', 'command': command, 'ok': result['ok'],
             'accepted': result['accepted'], 'error': result.get('error'),
             'modifier_state': result.get('modifier_state'),
             'modifier_error': result.get('modifier_error'),
             'guest_action_verified': result['guest_action_verified']})
    Path(str(path) + '.result').write_text(json.dumps(result, indent=1), encoding='utf-8')

def journal_modem_output(station, journal):
    """Wrap a station's modem sink so every byte offered to its guest is logged."""
    serial = station['serial']

    def sink(data):
        receipt = serial.send(data)
        journal({'event': 'modem_to_guest', 'station': station['label'],
                 'bytes': len(data), 'data': bytes(data).hex(),
                 'queued': receipt.queued, 'status': receipt.status,
                 'pending': receipt.pending})
        return receipt

    station['modem'].sink = sink


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--a-machine', required=True)
    parser.add_argument('--b-machine', required=True)
    parser.add_argument('--a-port', type=int, default=8761)
    parser.add_argument('--b-port', type=int, default=8762)
    parser.add_argument('--a-com', type=int, default=2)
    parser.add_argument('--b-com', type=int, default=2)
    parser.add_argument('--a-number', default='5550100')
    parser.add_argument('--b-number', default='5550100')
    parser.add_argument('--baud', type=int, default=300)
    parser.add_argument('--a-auto-answer', type=int, default=0)
    parser.add_argument('--b-auto-answer', type=int, default=1)
    parser.add_argument('--seconds', type=float, default=120.0)
    parser.add_argument('--execute-autolog', action='store_true',
                        help='send Ctrl+E to station A once so its Autolog list runs')
    parser.add_argument('--execute-autolog-b', action='store_true',
                        help='send Ctrl+E to station B first, so its Autolog list '
                             'is reading the port when the call arrives')
    parser.add_argument('--a-ctrl-chords', default='',
                        help='comma-separated scancodes to send to A as Ctrl+<code> '
                             'chords, 1.5 s apart (e.g. 14,12 for Ctrl+T then Ctrl+E)')
    parser.add_argument('--capture-dir',
                        help='save both stations\' framebuffers every --capture-every seconds')
    parser.add_argument('--capture-every', type=float, default=15.0)
    parser.add_argument('--a-text', default='',
                        help='text typed on station A after --action-delay seconds')
    parser.add_argument('--b-ctrl-chords', default='',
                        help='comma-separated scancodes sent to B as Ctrl chords '
                             'after the connection (e.g. 14 for Ctrl+T)')
    parser.add_argument('--a-ctrl-chords-post', default='',
                        help='comma-separated scancodes sent to A as Ctrl chords '
                             'after the connection (e.g. 14 for Ctrl+T)')
    parser.add_argument('--b-text', default='',
                        help='text typed on station B after its terminal is up')
    parser.add_argument('--action-delay', type=float, default=6.0)
    parser.add_argument('--receipt', required=True)
    parser.add_argument('--control',
                        help='JSON control file polled during the session: write one '
                             'object {station, action, ...} and the relay executes it, '
                             'journals it and writes <control>.result')
    args = parser.parse_args(argv)

    events = []

    def journal(event):
        events.append(event)
        print(json.dumps(event), flush=True)

    began = time.time()
    station_a = None
    station_b = None
    pair = None
    aborted = False
    baseline_error = None
    last_error = None

    def write_receipt():
        """Write a receipt for every exit, including setup and action failures."""
        if pair is not None:
            termination = pair.termination
        else:
            termination = {'status': 'incomplete' if aborted else 'complete',
                           'accepted': 0, 'pending': None, 'port_consumed': 0,
                           'verified': 0, 'undelivered': [],
                           'undelivered_bytes': 0, 'reason': last_error}

        def station_view(station, number, com):
            if station is None:
                return None
            return {'number': number, 'com': com,
                    'modem': station['modem'].events,
                    'capabilities': station['modem'].capabilities()}

        if baseline_error:
            baseline_status = 'failed'
        elif station_a is None or station_b is None:
            baseline_status = 'not_reached'
        else:
            baseline_status = 'established'
        receipt = {
            'a': station_view(station_a, args.a_number, args.a_com),
            'b': station_view(station_b, args.b_number, args.b_com),
            'totals': dict(pair.totals) if pair is not None else {'a_to_b': 0, 'b_to_a': 0},
            'offered': dict(pair.offered) if pair is not None else {'a_to_b': 0, 'b_to_a': 0},
            'accounting': pair.accounting_summary() if pair is not None else None,
            'termination': termination,
            'baseline': {'status': baseline_status, 'error': baseline_error},
            'timing': {'clock': 'host monotonic milliseconds',
                       'guest_ms_role': 'provenance only; guests are independently clocked',
                       'receipt_granularity': 'one guest timestamp per batch'},
            'events': events,
            'elapsed_s': round(time.time() - began, 3),
            'aborted': aborted or termination['status'] != 'complete',
            'status': ('incomplete' if aborted or termination['status'] != 'complete'
                       else 'complete'),
            'last_error': last_error,
        }
        Path(args.receipt).write_text(json.dumps(receipt, indent=1), encoding='utf-8')
        print(f"receipt {args.receipt}: {len(events)} events, totals {receipt['totals']}, "
              f"status {receipt['status']}")
        return receipt

    try:
        try:
            station_a = build_station(args.a_machine, args.a_port, args.a_com,
                                      args.a_number, args.baud, args.a_auto_answer, 'a')
            station_b = build_station(args.b_machine, args.b_port, args.b_com,
                                      args.b_number, args.baud, args.b_auto_answer, 'b')
        except Exception as exc:
            aborted = True
            last_error = f'setup failed: {exc}'
            journal({'event': 'setup_failed', 'error': str(exc)})

        if not aborted:
            for station in (station_a, station_b):
                journal_modem_output(station, journal)
                # Attach at the port's current position: bytes a guest wrote
                # before this session belong to an earlier trial and are already
                # recorded there.  The first read also establishes the
                # taken-counter baseline and input-queue depth; if it fails there
                # is no baseline to qualify, so no guest action or session starts.
                try:
                    history, meta = station['serial'].receive_all()
                except LinkError as exc:
                    baseline_error = (f"{station['label']}: initial baseline "
                                      f"read failed: {exc}")
                    journal({'event': 'baseline_failed',
                             'station': station['label'], 'error': str(exc)})
                    aborted = True
                    last_error = baseline_error
                    break
                journal({'event': 'baseline', 'station': station['label'],
                         'from': meta['from'], 'next': meta['next'], 'pos': meta['pos'],
                         'lost': meta['lost'], 'taken': meta['initial_taken'],
                         'pending': meta['initial_pending'], 'reads': meta['reads'],
                         'drained': meta['drained']})
                if history:
                    journal({'event': 'skipped_history', 'station': station['label'],
                             'bytes': len(history), 'data': history.hex(),
                             'next': meta['next'], 'reads': meta['reads'],
                             'drained': meta['drained']})

        if not aborted:
            try:
                pair = ModemPair(station_a['modem'], station_b['modem'], journal=journal)
            except Exception as exc:
                aborted = True
                last_error = f'session setup failed: {exc}'
                journal({'event': 'session_setup_failed', 'error': str(exc)})

        # No initial guest action may follow a setup or baseline failure.  An
        # action that does fail is recorded and ends the run before the loop, so
        # the receipt still describes the incomplete session.
        if not aborted and args.execute_autolog_b:
            try:
                time.sleep(2.0)
                client = station_b['client']
                client.key('down', 0x1D)
                client.key('down', 0x12)
                client.key('up', 0x12)
                client.key('up', 0x1D)
                journal({'event': 'autolog_execute_requested', 'station': 'b'})
                time.sleep(3.0)
            except Exception as exc:
                aborted = True
                last_error = f'initial action failed: {exc}'
                journal({'event': 'initial_action_failed',
                         'action': 'execute_autolog_b', 'error': str(exc)})

        if not aborted and args.execute_autolog:
            try:
                time.sleep(2.0)
                client = station_a['client']
                client.key('down', 0x1D)          # left Ctrl
                client.key('down', 0x12)          # E
                client.key('up', 0x12)
                client.key('up', 0x1D)
                journal({'event': 'autolog_execute_requested', 'station': 'a'})
            except Exception as exc:
                aborted = True
                last_error = f'initial action failed: {exc}'
                journal({'event': 'initial_action_failed',
                         'action': 'execute_autolog', 'error': str(exc)})

        if not aborted and args.a_ctrl_chords:
            try:
                client = station_a['client']
                for field in args.a_ctrl_chords.split(','):
                    code = int(field, 16)
                    time.sleep(1.5)
                    client.key('down', 0x1D)
                    client.key('down', code)
                    client.key('up', code)
                    client.key('up', 0x1D)
                    journal({'event': 'ctrl_chord', 'station': 'a', 'code': hex(code)})
            except Exception as exc:
                aborted = True
                last_error = f'initial action failed: {exc}'
                journal({'event': 'initial_action_failed',
                         'action': 'a_ctrl_chords', 'error': str(exc)})

        started = time.time()
        next_capture = started if args.capture_dir else None
        # Typing and terminal switching must follow the connection: a guest that
        # is still in its Autolog editor would otherwise receive them as edits.
        due = []
        connected_at = None
        post_actions = []
        while not aborted and time.time() - started < args.seconds:
            now = host_ms()
            for event in events:
                if event.get('event') == 'connection' and connected_at is None:
                    connected_at = time.time()
                    # Both terminals must be switched after the connection: a
                    # station still in its Autolog editor would take the typed
                    # text as script edits rather than terminal input.
                    if args.b_ctrl_chords:
                        post_actions.append((connected_at + 12.0, 'b_chords'))
                    if args.a_ctrl_chords_post:
                        post_actions.append((connected_at + 16.0, 'a_chords'))
                    if args.a_text:
                        post_actions.append((connected_at + 20.0, 'a_text'))
                    if args.b_text:
                        post_actions.append((connected_at + 34.0, 'b_text'))
            due.extend(post_actions)
            post_actions.clear()
            for when, action in list(due):
                if time.time() < when:
                    continue
                due.remove((when, action))
                try:
                    if action in ('a_text', 'b_text'):
                        # Type in small chunks: the live machine has no paced
                        # input, and the BIOS keyboard buffer drops a long
                        # burst (a 26-character line previously lost a byte).
                        text = args.a_text if action == 'a_text' else args.b_text
                        side = 'a' if action == 'a_text' else 'b'
                        target = station_a['client'] if side == 'a' else station_b['client']
                        for start in range(0, len(text), 4):
                            target.type_ascii(text[start:start + 4])
                            time.sleep(0.2)
                        journal({'event': 'typed', 'station': side, 'data': text,
                                 'chunks': (len(text) + 3) // 4})
                    else:
                        side = 'b' if action == 'b_chords' else 'a'
                        station = station_b if side == 'b' else station_a
                        codes = (args.b_ctrl_chords if side == 'b'
                                 else args.a_ctrl_chords_post)
                        for field in codes.split(','):
                            code = int(field, 16)
                            station['client'].key('down', 0x1D)
                            station['client'].key('down', code)
                            station['client'].key('up', code)
                            station['client'].key('up', 0x1D)
                            journal({'event': 'ctrl_chord', 'station': side, 'code': hex(code)})
                            time.sleep(1.0)
                except Exception as exc:
                    journal({'event': 'action_error', 'action': action, 'error': str(exc)})
            if args.control:
                run_control({'a': station_a, 'b': station_b}, args.control, journal)
            try:
                pair.pump([station_a['serial'], station_b['serial']], now)
            except LinkError as exc:
                # A loss, partial acceptance or unverifiable write means the
                # session can no longer be trusted; keep the receipt and stop.
                # Closing as aborted withholds any buffered payload instead of
                # offering it to the destination that already failed.
                last_error = str(exc)
                aborted = True
                pair.abort(now, last_error)
                break
            if next_capture is not None and time.time() >= next_capture:
                next_capture = time.time() + args.capture_every
                stamp = int(time.time() - started)
                for station in (station_a, station_b):
                    try:
                        png, frame = station['client'].framebuffer()
                    except Exception as exc:  # capture is evidence, not control flow
                        journal({'event': 'capture_error', 'station': station['label'],
                                 'error': str(exc)})
                        continue
                    target = Path(args.capture_dir) / f"{station['label']}-{stamp:04d}.png"
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(png)
                    journal({'event': 'capture', 'station': station['label'],
                             'path': str(target), 'ms': frame.get('ms')})
            time.sleep(0.05)
    finally:
        # A healthy session forwards anything a modem still holds so an
        # interrupted plus run is not lost.  An aborted one records those bytes
        # as undelivered instead of writing them to the failed destination.
        if pair is not None:
            try:
                pair.close(host_ms(), aborted=aborted)
            except LinkError as exc:
                last_error = str(exc)
                aborted = True
        receipt = write_receipt()
    return 0 if receipt['status'] == 'complete' else 1


if __name__ == '__main__':
    raise SystemExit(main())
