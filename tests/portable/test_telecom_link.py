"""Serial endpoint and null-modem relay behaviour, against a fake client.

The fake client mimics the automation device's read and write receipts,
including its position accounting, its loss counter and the queue count it
returns for a write.  These tests pin the rule that an attempted write is not a
delivery and that an unverifiable transfer fails closed.
"""
import unittest

from deskmate_formats.telecom.link import (
    ACCEPTED, PARTIAL, REJECTED, UNKNOWN, DeliveryError, LinkError, NullModem,
    SerialPort, encode_text,
)


class FakeClient:
    """Replays programmable read chunks and reports writes the test dictates."""

    def __init__(self, port=2, chunks=(), write_reply=None):
        self.port = port
        self.chunks = list(chunks)
        self.write_reply = write_reply
        self.calls = []
        self.pos = 0
        self.writes = []

    def info(self):
        return {'serial': [{'port': self.port, 'device': 'automation'}]}

    def _call(self, command):
        self.calls.append(command)
        if command.startswith('serial read'):
            _, _, _, start, _maximum = command.split()
            start = int(start)
            chunk = self.chunks.pop(0) if self.chunks else {'data': ''}
            raw = bytes.fromhex(chunk['data'])
            self.pos = chunk.get('pos', self.pos + len(raw))
            return {'ok': True, 'port': self.port, 'data': chunk['data'],
                    'from': start, 'next': start + len(raw), 'pos': self.pos,
                    'ms': chunk.get('ms', 1), 'lost': chunk.get('lost', 0),
                    'taken': chunk.get('taken', 0)}
        if command.startswith('serial write'):
            payload = bytes.fromhex(command.rsplit(' ', 1)[1])
            self.writes.append(payload)
            if self.write_reply is not None:
                return dict(self.write_reply)
            return {'ok': True, 'port': self.port, 'queued': len(payload)}
        if command.startswith('serial lines'):
            return {'ok': True}
        raise AssertionError('unexpected command ' + command)


def ports(*chunks, write_reply=None):
    client_a = FakeClient(port=2, chunks=chunks[0] if chunks else ())
    client_b = FakeClient(port=2, chunks=chunks[1] if len(chunks) > 1 else ())
    if write_reply is not None:
        client_a.write_reply = write_reply
        client_b.write_reply = write_reply
    return (SerialPort(client_a, port=2, name='a'),
            SerialPort(client_b, port=2, name='b'))


class SerialPortTests(unittest.TestCase):
    def test_receive_returns_hex_decoded_bytes_and_advances(self):
        client = FakeClient(chunks=[{'data': '414243'}, {'data': '44'}])
        port = SerialPort(client, port=2, name='a')
        data, meta = port.receive()
        self.assertEqual(data, b'ABC')
        self.assertEqual(meta['next'], 3)
        self.assertEqual(meta['retained'], 0)
        second, meta = port.receive()
        self.assertEqual(second, b'D')
        self.assertEqual(meta['from'], 3)

    def test_receive_reports_retained_bytes(self):
        client = FakeClient(chunks=[{'data': '41', 'pos': 9}])
        _, meta = SerialPort(client, port=2).receive()
        self.assertEqual(meta['retained'], 8)

    def test_receive_survives_an_empty_read(self):
        data, _ = SerialPort(FakeClient(chunks=[{'data': ''}]), port=2).receive()
        self.assertEqual(data, b'')

    def test_malformed_read_reply_is_refused(self):
        class Missing(FakeClient):
            def _call(self, command):
                return {'ok': True, 'port': 2, 'data': '', 'from': 0, 'next': 0,
                        'pos': 0}

        with self.assertRaises(LinkError):
            SerialPort(Missing(), port=2).receive()

    def test_inconsistent_read_span_is_refused(self):
        class Short(FakeClient):
            def _call(self, command):
                return {'ok': True, 'port': 2, 'data': '414243', 'from': 0,
                        'next': 2, 'pos': 2, 'ms': 1, 'lost': 0}

        with self.assertRaises(LinkError):
            SerialPort(Short(), port=2).receive()

    def test_reported_loss_is_surfaced_not_hidden(self):
        _, meta = SerialPort(FakeClient(chunks=[{'data': '41', 'lost': 7}]), port=2).receive()
        self.assertEqual(meta['lost'], 7)

    def test_send_returns_an_accepted_receipt(self):
        client = FakeClient()
        receipt = SerialPort(client, port=2).send(b'ABC')
        self.assertEqual(receipt.status, ACCEPTED)
        self.assertEqual(receipt.accepted, 3)
        self.assertEqual(client.writes, [b'ABC'])

    def test_send_classifies_partial_rejection_and_unknown(self):
        for reply, status in (({'ok': True, 'port': 2, 'queued': 2}, PARTIAL),
                              ({'ok': True, 'port': 2, 'queued': 0}, REJECTED),
                              ({'ok': True, 'port': 2}, UNKNOWN)):
            receipt = SerialPort(FakeClient(write_reply=reply), port=2).send(b'ABCDE')
            self.assertEqual(receipt.status, status)

    def test_send_refuses_an_over_reported_queue(self):
        reply = {'ok': True, 'port': 2, 'queued': 99}
        with self.assertRaises(LinkError):
            SerialPort(FakeClient(write_reply=reply), port=2).send(b'ABC')

    def test_send_rejects_empty_payloads(self):
        with self.assertRaises(ValueError):
            SerialPort(FakeClient()).send(b'')

    def test_missing_port_is_a_link_error(self):
        class NoPort(FakeClient):
            def info(self):
                return {'serial': []}

        with self.assertRaises(LinkError):
            SerialPort(NoPort(), port=2).state()

    def test_wrong_backend_is_refused(self):
        class Wrong(FakeClient):
            def info(self):
                return {'serial': [{'port': 2, 'device': 'pipe'}]}

        with self.assertRaises(LinkError):
            SerialPort(Wrong(), port=2).check_attached()

    def test_line_control_keeps_previous_values(self):
        port = SerialPort(FakeClient(), port=2)
        port.set_lines(dcd=1)
        port.set_lines(ri=1)
        self.assertEqual(port._lines, {'cts': 1, 'dsr': 1, 'dcd': 1, 'ri': 1})


class NullModemTests(unittest.TestCase):
    def test_bytes_reach_the_other_station_unchanged(self):
        a, b = ports([{'data': '53544154494f4e2041'}], [{'data': '4241434b'}])
        bridge = NullModem(a, b)
        events = bridge.pump()
        self.assertEqual([event['direction'] for event in events], ['a_to_b', 'b_to_a'])
        self.assertIn('serial write 2 53544154494f4e2041', b.client.calls)
        self.assertIn('serial write 2 4241434b', a.client.calls)
        self.assertEqual(bridge.totals, {'a_to_b': 9, 'b_to_a': 4})
        summary = bridge.accounting_summary()
        self.assertEqual(summary['observed'], 13)
        self.assertEqual(summary['accepted'], 13)
        self.assertIsNone(summary['consumed'])
        self.assertEqual(summary['verified'], 0)

    def test_reported_loss_fails_closed_and_is_journaled(self):
        a, b = ports([{'data': '41', 'lost': 3}], [])
        bridge = NullModem(a, b)
        with self.assertRaises(DeliveryError):
            bridge.pump()
        self.assertEqual(bridge.accounting.observed_lost, 3)
        self.assertEqual(bridge.totals, {'a_to_b': 0, 'b_to_a': 0})
        self.assertEqual(bridge.events[-1]['event'], 'delivery_failure')
        self.assertEqual(b.client.writes, [])

    def test_non_strict_relay_records_loss_and_continues(self):
        a, b = ports([{'data': '4142', 'lost': 2}], [])
        bridge = NullModem(a, b, strict=False)
        bridge.pump()
        self.assertEqual(bridge.totals['a_to_b'], 2)
        self.assertEqual(bridge.accounting.observed_lost, 2)
        self.assertEqual(b.client.writes, [b'AB'])

    def test_partial_write_fails_closed_and_is_not_counted_as_delivery(self):
        a, b = ports([{'data': '41424344'}], [], write_reply={'ok': True, 'port': 2, 'queued': 2})
        bridge = NullModem(a, b)
        with self.assertRaises(DeliveryError):
            bridge.pump()
        self.assertEqual(bridge.totals['a_to_b'], 0)
        self.assertEqual(bridge.accounting.partial, 4)
        self.assertEqual(bridge.accounting.accepted, 0)

    def test_rejected_write_fails_closed(self):
        a, b = ports([{'data': '41'}], [], write_reply={'ok': True, 'port': 2, 'queued': 0})
        with self.assertRaises(DeliveryError):
            NullModem(a, b).pump()

    def test_unknown_acceptance_fails_closed(self):
        a, b = ports([{'data': '41'}], [], write_reply={'ok': True, 'port': 2})
        with self.assertRaises(DeliveryError):
            NullModem(a, b).pump()

    def test_encode_text_is_ascii_only(self):
        self.assertEqual(encode_text('A'), b'A\r\n')
        with self.assertRaises(ValueError):
            encode_text('é')


if __name__ == '__main__':
    unittest.main()
