"""Relay the two stations' serial ports byte for byte (a host null modem).

Layer A of the campaign uses this to prove direction and byte integrity; Layer C
uses it when both native terminals already believe they are online, so the
application, not the transport, is what carries the conversation.  The emulator
is not told anything about the peer: bytes one guest wrote are offered to the
other guest's receiver unchanged, and every transfer is journaled.

The relay is strict.  A failed initial baseline read, a report that the guest's
UART dropped bytes, or a write the destination device did not fully queue
aborts the session with its receipt instead of continuing over a transfer that
can no longer be verified.  The receipt's accounting states exactly which bytes
were observed, offered and accepted, and derives aggregate ``port_consumed``
bytes from the pinned ``taken`` counter.  That counter is port-level and
includes any bytes queued before the baseline, so it is not compared with the
peer-payload totals.  ``verified`` stays zero: only an external check can
confirm that the native application processed the bytes.
"""
import argparse
import json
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
from deskmate_formats.telecom.link import DeliveryError, LinkError, NullModem, SerialPort  # noqa: E402


def station(machine, port, com, label):
    client = Client(Path(machine) / 'automation.token', port=port)
    client.execution_state(False)
    serial = SerialPort(client, port=com, name=label)
    serial.check_attached()
    return client, serial


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--a-machine', required=True)
    parser.add_argument('--b-machine', required=True)
    parser.add_argument('--a-port', type=int, default=8761)
    parser.add_argument('--b-port', type=int, default=8762)
    parser.add_argument('--com', type=int, default=2)
    parser.add_argument('--seconds', type=float, default=60.0)
    parser.add_argument('--a-line', action='append', default=[],
                        help='text typed on A, then Enter (repeatable)')
    parser.add_argument('--b-line', action='append', default=[],
                        help='text typed on B, then Enter (repeatable)')
    parser.add_argument('--line-delay', type=float, default=4.0)
    parser.add_argument('--capture-dir')
    parser.add_argument('--receipt', required=True)
    args = parser.parse_args(argv)

    client_a, serial_a = station(args.a_machine, args.a_port, args.com, 'a')
    client_b, serial_b = station(args.b_machine, args.b_port, args.com, 'b')
    events = []

    def journal(event):
        events.append(event)
        print(json.dumps(event), flush=True)

    baseline_error = None
    for name, serial in (('a', serial_a), ('b', serial_b)):
        # The first read establishes the position, taken-counter baseline and
        # queue depth.  A failed baseline read is not an empty baseline: the
        # relay is not started, because it could not qualify what it observes.
        try:
            history, meta = serial.receive_all()
        except LinkError as exc:
            baseline_error = f'{name}: initial baseline read failed: {exc}'
            journal({'event': 'baseline_failed', 'station': name, 'error': str(exc)})
            break
        journal({'event': 'baseline', 'station': name,
                 'from': meta['from'], 'next': meta['next'], 'pos': meta['pos'],
                 'lost': meta['lost'], 'taken': meta['initial_taken'],
                 'pending': meta['initial_pending'], 'reads': meta['reads'],
                 'drained': meta['drained']})
        if history:
            journal({'event': 'skipped_history', 'station': name,
                     'bytes': len(history), 'data': history.hex(),
                     'lost': meta['lost'], 'reads': meta['reads'],
                     'drained': meta['drained']})

    bridge = NullModem(serial_a, serial_b, journal=journal, strict=True)
    started = time.time()
    due = []
    for index, text in enumerate(args.a_line):
        due.append((started + args.line_delay * (index + 1), client_a, text, 'a'))
    for index, text in enumerate(args.b_line):
        due.append((started + args.line_delay * (len(args.a_line) + index + 1),
                    client_b, text, 'b'))
    stamp = 0
    aborted = baseline_error is not None
    if aborted:
        journal({'event': 'session_aborted', 'error': baseline_error})
    try:
        while not aborted and time.time() - started < args.seconds:
            try:
                bridge.pump()
            except DeliveryError as exc:
                journal({'event': 'session_aborted', 'error': str(exc)})
                aborted = True
                break
            for when, client, text, label in list(due):
                if time.time() < when:
                    continue
                due.remove((when, client, text, label))
                client.type_ascii(text)
                client.tap(0x1C)
                journal({'event': 'typed', 'station': label, 'text': text})
            if args.capture_dir and time.time() - started >= stamp:
                for name, client in (('a', client_a), ('b', client_b)):
                    png = client.framebuffer()[0]
                    path = Path(args.capture_dir) / f'{name}-{stamp:04d}.png'
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(png)
                journal({'event': 'capture', 'stamp': stamp})
                stamp += 5
            time.sleep(0.05)
    finally:
        termination = bridge.termination(aborted=aborted)
        receipt = {'totals': bridge.totals, 'offered': bridge.offered,
                   'accounting': bridge.accounting_summary(),
                   'termination': termination,
                   'baseline': {'status': 'failed' if baseline_error else 'established',
                                'error': baseline_error},
                   'events': events, 'elapsed_s': round(time.time() - started, 3),
                   'aborted': termination['status'] != 'complete',
                   'status': termination['status'],
                   'last_error': baseline_error}
        Path(args.receipt).write_text(json.dumps(receipt, indent=1), encoding='utf-8')
        print(f"receipt {args.receipt}: totals {bridge.totals}, "
              f"status {receipt['status']}")


if __name__ == '__main__':
    main()
