"""Serial endpoint and null-modem relay behaviour, against a fake client."""
import unittest

from deskmate_formats.telecom.link import (
    LinkError, NullModem, SerialPort, encode_text,
)


class FakeClient:
    """Records automation commands and replays a programmable byte stream."""

    def __init__(self, port=2, chunks=()):
        self.port = port
        self.chunks = list(chunks)
        self.calls = []

    def info(self):
        return {'serial': [{'port': self.port, 'device': 'automation'}]}

    def _call(self, command):
        self.calls.append(command)
        if command.startswith('serial read'):
            return {'ok': True, 'port': self.port, 'data': self.chunks.pop(0) if self.chunks else '',
                    'from': 0, 'next': 1, 'pos': 1, 'ms': 1, 'lost': 0, 'taken': 0}
        if command.startswith('serial write'):
            return {'ok': True, 'port': self.port, 'queued': 1}
        if command.startswith('serial lines'):
            return {'ok': True}
        raise AssertionError('unexpected command ' + command)


class SerialPortTests(unittest.TestCase):
    def test_receive_returns_hex_decoded_bytes(self):
        client = FakeClient(chunks=['414243'])
        port = SerialPort(client, port=2, name='a')
        data, meta = port.receive()
        self.assertEqual(data, b'ABC')
        self.assertEqual(meta['next'], 1)

    def test_receive_survives_an_empty_read(self):
        client = FakeClient(chunks=[''])
        data, _ = SerialPort(client, port=2).receive()
        self.assertEqual(data, b'')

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
        client_a = FakeClient(chunks=['53544154494f4e2041'])
        client_b = FakeClient(chunks=['4241434b'])
        a = SerialPort(client_a, port=2, name='a')
        b = SerialPort(client_b, port=2, name='b')
        bridge = NullModem(a, b)
        events = bridge.pump()
        self.assertEqual([event['direction'] for event in events], ['a_to_b', 'b_to_a'])
        # A's bytes are written to B's port and B's bytes to A's port; each
        # station's own read follows its write in the same pump.
        self.assertIn('serial write 2 53544154494f4e2041', client_b.calls)
        self.assertIn('serial write 2 4241434b', client_a.calls)
        self.assertEqual(bridge.totals, {"a_to_b": 9, "b_to_a": 4})

    def test_encode_text_is_ascii_only(self):
        self.assertEqual(encode_text('A'), b'A\r\n')
        with self.assertRaises(ValueError):
            encode_text('é')
