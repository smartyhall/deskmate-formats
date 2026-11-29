"""Layer A: a bidirectional null-modem file trial between two DOS stations.

This drives the real guests through their authenticated automation sockets and
relays each station's COM port to the other's exactly as ``bridge.py`` does, but
with an ordered native script so both directions can be measured in one receipt:

1. Station A creates a synthetic text payload with DEBUG and sends it with
   ``COPY /B PAYA.TXT COM1:``; station B is already running
   ``COPY COM1: RECVA.TXT``, so DOS writes a native file.
2. Station B creates a synthetic binary payload with DEBUG and sends it with
   ``COPY /B PAYB.BIN COM1:``; station A is running ``COPY COM1: RECVB.BIN``.

The receipt keeps five populations apart: what each guest transmitted
(``observed``), what the relay offered, what the destination device queued
(``accepted``), the destination port's aggregate ``port_consumed``, and
``verified`` bytes, which only an external check of the stopped image can set.

Each source file ends with one Ctrl+Z, the DOS end-of-input convention, and the
binary copy (``/B``) transmits it because binary mode does not treat it as an
EOF marker in the source.  The receiving ``COPY <device>: <file>`` stops at that
byte.  The sentinel is not part of either payload, so a received file is
expected to equal the payload byte for byte; the tool reports the exact
difference when it does not, including a received trailing sentinel.
"""
import argparse
import hashlib
import json
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))

from deskmate_formats.automation.client import Client  # noqa: E402
from deskmate_formats.telecom.link import LinkError, NullModem, SerialPort  # noqa: E402

TEXT_PAYLOAD = (b'DESKMATE TELECOM 002 LAYER A\r\n'
                b'STATION A TO STATION B\r\n'
                b'SYNTHETIC TEXT PAYLOAD\r\n')
BINARY_PAYLOAD = bytes([0x00, 0x01, 0x02, 0x03, 0x2B, 0x2B, 0x2B, 0x04,
                        0x05, 0x06, 0x2B, 0x41, 0x1B, 0x5B, 0x30, 0x6D,
                        0x7F, 0x80, 0x8E, 0x9A, 0xA0, 0xAA, 0xBF, 0xC0,
                        0xC7, 0xD1, 0xE0, 0xF0, 0xFE, 0xFF, 0x2D, 0x2B])
EOF = b'\x1a'
#: The qualified Layer A character device. COM2 carries DeskMate Telecom.
DEFAULT_COM = 1
DEBUG_LINE_BYTES = 16
#: The shipset keeps DEBUG in DOS; the guest PATH does not include it.
DEBUG_COMMAND = 'C:\\DOS\\DEBUG'


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def debug_commands(name, data):
    """DEBUG script that writes ``data`` byte for byte to ``name``.

    ``E`` writes the bytes, ``RCX`` sets the write length, ``W`` writes and ``Q``
    leaves.  Sixteen bytes per line keeps each command well inside DEBUG's line
    buffer, and the address advances so a longer payload stays reproducible.
    """
    if not data:
        raise ValueError('DEBUG cannot create an empty file this way')
    lines = [DEBUG_COMMAND, 'N ' + name]
    for offset in range(0, len(data), DEBUG_LINE_BYTES):
        chunk = data[offset:offset + DEBUG_LINE_BYTES]
        lines.append('E %04X %s' % (0x100 + offset, ' '.join('%02X' % byte for byte in chunk)))
    lines.append('RCX')
    lines.append('%04X' % len(data))
    lines.append('W 100')
    lines.append('Q')
    return lines



def port_matches(state, com):
    """True when the station's attached character device is the intended port."""
    return state.get('port') == com and state.get('device') == 'automation'


def ready_problems(prompt, pending):
    """Problems that must be fixed before the trial may mutate the guests."""
    problems = []
    if not prompt:
        problems.append('no DOS prompt on screen')
    if pending:
        problems.append(f'{pending} bytes still queued on the serial port')
    return problems


def drain(station, receipt, journal):
    """Read whatever is still in flight and account for it in the receipt."""
    try:
        data, meta = station.serial.receive_all()
    except LinkError as exc:
        receipt.setdefault('final_output', {})[station.name] = {'error': str(exc)}
        journal({'event': 'final_receive_error', 'station': station.name, 'error': str(exc)})
        return None
    record = {'bytes': len(data), 'pos': meta['pos'],
              'taken': meta.get('initial_taken'), 'pending': meta.get('initial_pending')}
    if data:
        record['sha256'] = sha256(data)
        record['data'] = data.hex() if len(data) <= 512 else data[:512].hex() + '...'
    receipt.setdefault('final_output', {})[station.name] = record
    journal({'event': 'final_receive', 'station': station.name, 'bytes': len(data)})
    return data


def script_outcome(receipt):
    """Summarise how far the script got, keeping completion apart from verification.

    A completed script means the ordered native commands were issued without a
    guard failing; it says nothing about whether a file arrived.  Only an
    external run of ``verify_transfer.py`` against the stopped image can set
    ``verified_transfer``.
    """
    errors = []
    if 'error' in receipt:
        errors.append(receipt['error'])
    for name, station in sorted(receipt.get('stations', {}).items()):
        if station.get('prompt') is False:
            errors.append(f'{name}: prompt not verified')
        for problem in station.get('ready_problems', []) or []:
            errors.append(f'{name}: {problem}')
    for name, record in sorted(receipt.get('final_output', {}).items()):
        if record.get('error'):
            errors.append(f'{name}: final read failed: {record["error"]}')
    leftover = {name: record['bytes']
                for name, record in receipt.get('final_output', {}).items()
                if record.get('bytes')}
    return {
        'script_completed': not errors and not leftover,
        'errors': errors,
        'unexpected_final_bytes': leftover,
        'verified_transfer': bool(receipt.get('verified_transfer', False)),
    }


class Station:
    def __init__(self, name, machine, port, com):
        self.name = name
        self.client = Client(Path(machine) / 'automation.token', port=port, timeout=20)
        self.serial = SerialPort(self.client, port=com, name=name)

    def screen(self):
        return [line.rstrip() for line in (self.client.text() or {}).get('lines', [])]

    def type_slow(self, text, chunk=10, gap=0.12):
        """Type in small chunks so the guest's BIOS keyboard buffer keeps up.

        Paced input (``pace_ms``) is only available on a held machine, and the
        relay must run in real time, so the pausing is done here instead.
        """
        for start in range(0, len(text), chunk):
            self.client.type_ascii(text[start:start + chunk])
            time.sleep(gap)

    def command(self, text, settle=1.2):
        self.type_slow(text + '\r')
        time.sleep(settle)

    def type_line(self, text, settle=1.0):
        self.type_slow(text)
        time.sleep(settle)

    def clear_prompt(self):
        """Abort a device prompt left by an earlier run and return to the prompt."""
        text = ' '.join(self.screen())
        if 'Abort, Retry' in text:
            self.client.tap(0x1E)                       # 'A' aborts the failed device
            time.sleep(0.3)
            self.client.tap(0x1C)
        else:
            self.client.key('down', 0x1D)                # Ctrl+C interrupts COPY
            self.client.tap(0x2E)
            self.client.key('up', 0x1D)
            time.sleep(0.3)
            self.client.tap(0x1C)
        time.sleep(0.6)
        return [line for line in self.screen() if line][-2:]

    def capture(self, directory, label):
        png = self.client.framebuffer()[0]
        target = Path(directory) / f'{self.name}-{label}.png'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(png)
        return str(target)

    def close(self):
        self.client.close()


class Relay:
    """Pump the NullModem in a thread so typing and relay share one process."""

    def __init__(self, bridge, period=0.02):
        self.bridge = bridge
        self.period = period
        self.error = None
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self._stop.is_set():
            try:
                self.bridge.pump()
            except LinkError as exc:
                self.error = str(exc)
                return
            self._stop.wait(self.period)

    def start(self):
        self._thread.start()
        return self

    def stop(self):
        self._stop.set()
        self._thread.join(timeout=5)
        if self.error:
            raise LinkError(self.error)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--a-machine', required=True)
    parser.add_argument('--b-machine', required=True)
    parser.add_argument('--a-port', type=int, default=8771)
    parser.add_argument('--b-port', type=int, default=8772)
    parser.add_argument('--com', type=int, default=DEFAULT_COM,
                        help='character device the DOS-level trial uses; the '
                             'qualified Layer A port is COM1 (default 1)')
    parser.add_argument('--baud', type=int, default=9600)
    parser.add_argument('--capture-dir', required=True)
    parser.add_argument('--receipt', required=True)
    parser.add_argument('--settle', type=float, default=1.2)
    args = parser.parse_args(argv)

    events = []

    def journal(event):
        events.append(event)
        print(json.dumps(event), flush=True)

    receipt = {'trial': 'layer-a-bidirectional', 'verified_transfer': False,
               'stations': {'a': {}, 'b': {}},
               'payloads': {
                   'text': {'bytes': len(TEXT_PAYLOAD), 'sha256': sha256(TEXT_PAYLOAD),
                            'data': TEXT_PAYLOAD.hex()},
                   'binary': {'bytes': len(BINARY_PAYLOAD), 'sha256': sha256(BINARY_PAYLOAD),
                              'data': BINARY_PAYLOAD.hex()}},
               'steps': [], 'events': events}
    a = b = None
    bridge = None
    relay = None
    try:
        a = Station('a', args.a_machine, args.a_port, args.com)
        b = Station('b', args.b_machine, args.b_port, args.com)
        problems = []
        for station in (a, b):
            station.serial.check_attached()
            state = station.serial.state()
            receipt['stations'][station.name]['serial_before'] = state
            if station.client.status()['held']:
                raise SystemExit(f'station {station.name} is held; release it first')
            if not port_matches(state, args.com):
                problems.append(f"{station.name}: port {state.get('port')} is not COM{args.com}")
            receipt['stations'][station.name]['cleared'] = station.clear_prompt()
        if problems:
            raise SystemExit('; '.join(problems))
        history = {}
        for station in (a, b):
            data, meta = station.serial.receive_all()
            history[station.name] = {'skipped': data.hex(), 'pos': meta['pos'],
                                     'taken': meta['initial_taken'],
                                     'pending': meta['initial_pending']}
            journal({'event': 'baseline', 'station': station.name, 'pos': meta['pos'],
                     'taken': meta['initial_taken'], 'pending': meta['initial_pending'],
                     'skipped_bytes': len(data)})
            receipt['stations'][station.name]['baseline'] = {
                'pos': meta['pos'], 'taken': meta['initial_taken'],
                'pending': meta['initial_pending'], 'skipped_bytes': len(data)}
        guard_problems = []
        for station in (a, b):
            screen = station.screen()
            prompt = any('>' in line for line in screen)
            baseline = receipt['stations'][station.name]['baseline']
            problems = ready_problems(prompt, baseline['pending'])
            receipt['stations'][station.name]['prompt'] = prompt
            receipt['stations'][station.name]['prompt_tail'] = [line for line in screen if line][-3:]
            receipt['stations'][station.name]['ready_problems'] = problems
            guard_problems.extend(f'{station.name}: {problem}' for problem in problems)
        if guard_problems:
            raise SystemExit('; '.join(guard_problems))
        bridge = NullModem(a.serial, b.serial, journal=journal, strict=True)
        relay = Relay(bridge).start()

        mode = f'MODE COM{args.com}:{args.baud},N,8,1'
        for station in (a, b):
            station.command(mode, settle=max(args.settle, 1.5))
            receipt['steps'].append({'station': station.name, 'action': 'mode',
                                     'command': mode,
                                     'serial': station.serial.state()})
        for station in (a, b):
            receipt['stations'][station.name]['capture_mode'] = station.capture(
                args.capture_dir, 'layer-a-mode')

        def create_payload(station, name, data):
            """Create a guest-native source file with DEBUG and show its DIR line."""
            station.command(DEBUG_COMMAND, settle=1.0)
            for line in debug_commands(name, data)[1:]:
                station.type_line(line + '\r',
                                  settle=0.35 if line.startswith('E ') else 0.25)
            time.sleep(1.0)
            station.command(f'DIR {name}', settle=1.5)
            return {'station': station.name, 'action': 'create', 'file': name,
                    'bytes': len(data), 'sha256': sha256(data),
                    'debug': debug_commands(name, data),
                    'tail': [line for line in station.screen() if line][-8:]}

        def transfer(receiver, sender, name, received):
            receiver.command(f'COPY COM{args.com}: {received}', settle=0.8)
            time.sleep(0.6)
            sender.command(f'COPY /B {name} COM{args.com}:', settle=1.2)
            time.sleep(4.0)
            return {'action': 'transfer', 'direction': f'{sender.name}_to_{receiver.name}',
                    'source': name, 'received': received,
                    'sender_tail': [line for line in sender.screen() if line][-4:],
                    'receiver_tail': [line for line in receiver.screen() if line][-6:]}

        receipt['steps'].append(create_payload(a, 'PAYA.TXT', TEXT_PAYLOAD + EOF))
        receipt['steps'].append(transfer(b, a, 'PAYA.TXT', 'RECVA.TXT'))
        for station in (a, b):
            receipt['stations'][station.name]['capture_text'] = station.capture(
                args.capture_dir, 'layer-a-text')

        receipt['steps'].append(create_payload(b, 'PAYB.BIN', BINARY_PAYLOAD + EOF))
        receipt['steps'].append(transfer(a, b, 'PAYB.BIN', 'RECVB.BIN'))
        for station in (a, b):
            receipt['stations'][station.name]['capture_binary'] = station.capture(
                args.capture_dir, 'layer-a-binary')

        # Drain whatever is still in flight before closing the transport.
        time.sleep(2.0)
        relay.stop()
        relay = None
        time.sleep(0.5)
        for station in (a, b):
            drain(station, receipt, journal)
        for station in (a, b):
            receipt['stations'][station.name]['status'] = station.serial.state()
        receipt['transport'] = {'totals': bridge.totals, 'offered': bridge.offered,
                                'accounting': bridge.accounting_summary(),
                                'termination': bridge.termination(aborted=bridge.failed)}
    except (LinkError, SystemExit, OSError) as exc:
        receipt['error'] = str(exc)
        journal({'event': 'trial_error', 'error': str(exc)})
    finally:
        if relay is not None:
            try:
                relay.stop()
            except LinkError as exc:
                journal({'event': 'relay_error', 'error': str(exc)})
        for station in (a, b):
            if station is not None:
                station.close()
        receipt['outcome'] = script_outcome(receipt)
        Path(args.receipt).write_text(json.dumps(receipt, indent=1), encoding='utf-8')
        print(f'receipt {args.receipt}')
        print(json.dumps(receipt['outcome'], indent=1))
    return 0 if receipt['outcome']['script_completed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
