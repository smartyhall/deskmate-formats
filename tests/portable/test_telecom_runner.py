"""Runner-level regressions for the paired modem session script.

These tests replace the automation client, serial port and modem pair with
mocks, so no emulator, socket or guest is involved.  They pin two runner rules:
a failed baseline read must stop every initial guest action, and any setup or
initial-action failure must still produce an incomplete session receipt.
"""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from deskmate_formats.telecom.link import ACCEPTED, LinkError, SendReceipt

spec = importlib.util.spec_from_file_location(
    'telecom_pair_modems',
    Path(__file__).resolve().parents[2] / 'tools/telecom_lab/pair_modems.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class FakeClient:
    """Records guest key events, optionally failing like a busy input queue."""

    def __init__(self, key_error=None):
        self.key_error = key_error
        self.keys = []
        self.typed = []

    def key(self, action, code):
        self.keys.append((action, code))
        if self.key_error is not None:
            raise self.key_error

    def type_ascii(self, text):
        self.typed.append(text)


class FakeSerial:
    """A serial port whose baseline either succeeds or raises LinkError."""

    def __init__(self, error=None):
        self.error = error
        self.sent = []
        self.receive_calls = 0

    def send(self, data):
        self.sent.append(bytes(data))
        return SendReceipt(len(data), len(data), ACCEPTED)

    def receive_all(self):
        self.receive_calls += 1
        if self.error is not None:
            raise self.error
        return b'', {
            'from': 0, 'next': 0, 'pos': 0, 'lost': 0, 'retained': 0,
            'last_ms': 0, 'ms': 0, 'pending': 0, 'taken': 0,
            'taken_total': 0, 'consumed_delta': 0, 'baseline': True,
            'initial_taken': 0, 'initial_pending': 0, 'reads': 1,
            'drained': True,
        }

    def set_lines(self, **values):
        pass


class RunnerBaselineTests(unittest.TestCase):
    def station(self, label, client=None, serial=None):
        client = client if client is not None else FakeClient()
        serial = serial if serial is not None else FakeSerial()
        modem = runner.VirtualModem(
            number='5550100', config=runner.ModemConfig(baud=300, echo=False),
            name=label)
        modem.sink = serial.send
        return {'client': client, 'serial': serial, 'modem': modem, 'label': label}

    def args(self, receipt, *extra):
        return ['--a-machine', 'a', '--b-machine', 'b', '--seconds', '0',
                '--receipt', str(receipt), *extra]

    def test_failed_baseline_sends_no_initial_guest_actions(self):
        client = FakeClient()
        station_a = self.station(
            'a', client=client, serial=FakeSerial(error=LinkError('endpoint busy')))
        station_b = self.station('b')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipt.json'
            with mock.patch.object(runner, 'build_station',
                                   side_effect=[station_a, station_b]), \
                    mock.patch.object(runner, 'ModemPair',
                                      side_effect=AssertionError('session must not start')), \
                    mock.patch.object(runner.time, 'sleep', lambda seconds: None), \
                    contextlib.redirect_stdout(io.StringIO()):
                code = runner.main(self.args(
                    path, '--execute-autolog', '--a-ctrl-chords', '14'))
            receipt = json.loads(path.read_text(encoding='utf-8'))

        events = [event['event'] for event in receipt['events']]
        self.assertEqual(code, 1)
        self.assertEqual(receipt['status'], 'incomplete')
        self.assertTrue(receipt['aborted'])
        self.assertEqual(receipt['baseline']['status'], 'failed')
        self.assertIsNone(receipt['accounting'])
        self.assertEqual(receipt['termination']['status'], 'incomplete')
        self.assertIn('baseline_failed', events)
        self.assertNotIn('autolog_execute_requested', events)
        self.assertNotIn('ctrl_chord', events)
        self.assertEqual(client.keys, [])
        self.assertEqual(station_a['serial'].receive_calls, 1)

    def test_setup_failure_writes_an_incomplete_receipt(self):
        client = FakeClient()
        station_a = self.station('a', client=client)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipt.json'
            with mock.patch.object(
                    runner, 'build_station',
                    side_effect=[station_a, RuntimeError('automation token missing')]), \
                    mock.patch.object(runner.time, 'sleep', lambda seconds: None), \
                    contextlib.redirect_stdout(io.StringIO()):
                code = runner.main(self.args(
                    path, '--execute-autolog', '--a-ctrl-chords', '14'))
            receipt = json.loads(path.read_text(encoding='utf-8'))

        events = [event['event'] for event in receipt['events']]
        self.assertEqual(code, 1)
        self.assertEqual(receipt['status'], 'incomplete')
        self.assertEqual(receipt['baseline']['status'], 'not_reached')
        self.assertIsNotNone(receipt['a'])
        self.assertIsNone(receipt['b'])
        self.assertIsNone(receipt['accounting'])
        self.assertIn('setup_failed', events)
        self.assertIn('setup failed', receipt['last_error'])
        self.assertEqual(client.keys, [])
        self.assertNotIn('autolog_execute_requested', events)
        self.assertNotIn('ctrl_chord', events)

    def test_initial_action_failure_writes_an_incomplete_receipt(self):
        client = FakeClient(key_error=RuntimeError('input queue unavailable'))
        station_a = self.station('a', client=client)
        station_b = self.station('b')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipt.json'
            with mock.patch.object(runner, 'build_station',
                                   side_effect=[station_a, station_b]), \
                    mock.patch.object(runner.time, 'sleep', lambda seconds: None), \
                    contextlib.redirect_stdout(io.StringIO()):
                code = runner.main(self.args(path, '--execute-autolog'))
            receipt = json.loads(path.read_text(encoding='utf-8'))

        events = [event['event'] for event in receipt['events']]
        self.assertEqual(code, 1)
        self.assertEqual(receipt['status'], 'incomplete')
        self.assertEqual(receipt['baseline']['status'], 'established')
        self.assertIsNotNone(receipt['accounting'])
        self.assertEqual(receipt['termination']['status'], 'incomplete')
        self.assertIn('initial_action_failed', events)
        self.assertNotIn('autolog_execute_requested', events)
        self.assertIn('initial action failed', receipt['last_error'])


if __name__ == '__main__':
    unittest.main()
