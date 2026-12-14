"""Portable tests for the Layer A trial, its guards and its preflight boundary.

The live trial drives real guests; these tests cover the deterministic parts that
must be exact for a repeat run: the DEBUG program that creates the binary
payload, its line chunking, the payload identities the receipt records, the
final-output accounting, and the read-only preflight that has to refuse before
any guest command is typed.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

# The package comes from the installation (or PYTHONPATH=src); only the tool
# directory is added, so the origin cannot depend on import order.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools' / 'telecom_lab'))

import serial_files  # noqa: E402


class DebugProgramTest(unittest.TestCase):
    def test_writes_each_byte_and_sets_length(self):
        data = bytes(range(0x40))
        lines = serial_files.debug_commands('B:PAY.BIN', data)
        self.assertEqual(lines[0], serial_files.DEBUG_COMMAND)
        self.assertEqual(lines[1], 'N B:PAY.BIN')
        self.assertTrue(lines[-4].startswith('RCX'))
        self.assertEqual(lines[-3], '0040')
        self.assertEqual(lines[-2], 'W 100')
        self.assertEqual(lines[-1], 'Q')
        self.assertEqual(lines[0:2], [serial_files.DEBUG_COMMAND, 'N B:PAY.BIN'])
        writes = [line for line in lines if line.startswith('E ')]
        self.assertEqual(len(writes), 4)
        self.assertEqual(writes[0].split()[1], '0100')
        self.assertEqual(writes[-1].split()[1], '0130')
        recovered = bytes(int(token, 16) for line in writes for token in line.split()[2:])
        self.assertEqual(recovered, data)

    def test_chunks_stay_within_debug_line_length(self):
        lines = serial_files.debug_commands('PAY.BIN', bytes(range(256)))
        for line in lines:
            self.assertLess(len(line), 64, line)
        writes = [line for line in lines if line.startswith('E ')]
        self.assertEqual(len(writes), 16)

    def test_empty_payload_is_refused(self):
        with self.assertRaises(ValueError):
            serial_files.debug_commands('PAY.BIN', b'')


class PayloadTest(unittest.TestCase):
    def test_payloads_are_distinct_synthetic_data(self):
        self.assertNotEqual(serial_files.TEXT_PAYLOAD, serial_files.BINARY_PAYLOAD)
        self.assertNotIn(b'\x1a', serial_files.TEXT_PAYLOAD)
        self.assertNotIn(b'\x1a', serial_files.BINARY_PAYLOAD)
        self.assertIn(0x2B, serial_files.BINARY_PAYLOAD)
        self.assertIn(0xFF, serial_files.BINARY_PAYLOAD)
        self.assertTrue(serial_files.TEXT_PAYLOAD.endswith(b'\r\n'))

    def test_payload_lengths_are_fixed(self):
        self.assertEqual(len(serial_files.TEXT_PAYLOAD), 78)
        self.assertEqual(len(serial_files.BINARY_PAYLOAD), 32)


class FakeClient:
    """Records automation calls; nothing here types into a guest."""

    def __init__(self, held=False):
        self.calls = []
        self.held = held

    def status(self):
        self.calls.append(('status',))
        return {'held': self.held}

    def key(self, direction, code):
        self.calls.append(('key', direction, code))

    def tap(self, code):
        self.calls.append(('tap', code))

    def type_ascii(self, text):
        self.calls.append(('type', text))


class FakeSerial:
    def __init__(self, data=b'', error=None, state=None):
        self.data = data
        self.error = error
        self.state_value = (state if state is not None
                            else {'port': 1, 'device': 'automation'})

    def check_attached(self):
        pass

    def state(self):
        return dict(self.state_value)

    def receive_all(self):
        if self.error:
            raise self.error
        return self.data, {'pos': 100, 'initial_taken': 2, 'initial_pending': 0}


class FakeStation:
    def __init__(self, name, serial, lines=None, client=None):
        self.name = name
        self.serial = serial
        self.lines = list(lines) if lines is not None else ['C:\\>']
        self.client = client or FakeClient()
        self.commands = []
        self.recovered = 0

    def screen(self):
        return list(self.lines)

    def command(self, text, settle=0.0):
        self.commands.append(text)

    def type_line(self, text, settle=0.0):
        self.commands.append(text)

    def capture(self, directory, label):
        return str(Path(directory) / f'{self.name}-{label}.png')

    def recover_prompt(self):
        self.recovered += 1
        return list(self.lines)

    def close(self):
        pass


class PortAndGuardTest(unittest.TestCase):
    def test_default_port_is_the_qualified_com1(self):
        self.assertEqual(serial_files.DEFAULT_COM, 1)

    def test_port_matches_requires_the_automation_device(self):
        self.assertTrue(serial_files.port_matches({'port': 1, 'device': 'automation'}, 1))
        self.assertFalse(serial_files.port_matches({'port': 2, 'device': 'automation'}, 1))
        self.assertFalse(serial_files.port_matches({'port': 1, 'device': 'pipe'}, 1))
        self.assertFalse(serial_files.port_matches({}, 1))

    def test_prompt_must_be_a_real_dos_prompt(self):
        self.assertEqual(serial_files.dos_prompt(['C:\\>']), 'C:\\>')
        self.assertEqual(serial_files.dos_prompt(['A:\\DOS>']), 'A:\\DOS>')
        self.assertIsNone(serial_files.dos_prompt(['C:\\>DIR']))
        self.assertIsNone(serial_files.dos_prompt(['Volume in drive C is DESKMATE',
                                                   '1 File(s) copied']))
        self.assertIsNone(serial_files.dos_prompt([]))
        self.assertEqual(serial_files.prompt_state(['C:\\>']), 'dos')
        self.assertEqual(serial_files.prompt_state(['Abort, Retry, Fail?']), 'device_error')
        self.assertEqual(serial_files.prompt_state(['Processing...']), 'unknown')

    def test_a_greater_than_character_is_not_a_prompt(self):
        station = FakeStation('a', FakeSerial(), lines=['C:\\>TYPE A.TXT', 'A > B'])
        record, _ = serial_files.inspect_station(station, 1)
        self.assertFalse(record['prompt'])
        self.assertEqual(record['prompt_state'], 'unknown')
        self.assertEqual(record['ready_problems'],
                         ['no DOS prompt on the last screen line'])

    def test_prompt_and_queue_must_be_verified_before_mutation(self):
        self.assertEqual(serial_files.ready_problems('dos', 0), [])
        self.assertEqual(serial_files.ready_problems('unknown', 0),
                         ['no DOS prompt on the last screen line'])
        self.assertEqual(serial_files.ready_problems('device_error', 0),
                         ['unexpected device-error prompt (Abort, Retry)'])
        self.assertEqual(serial_files.ready_problems('dos', 3),
                         ['3 bytes still queued on the serial port'])
        self.assertEqual(len(serial_files.ready_problems('device_error', 3)), 2)


class PreflightBoundaryTest(unittest.TestCase):
    def inspect(self, station, com=1):
        receipt = {'stations': {station.name: {}}}
        problems = serial_files.preflight((station,), com, receipt, [].append)
        return receipt, problems

    def test_preflight_reads_without_typing(self):
        station = FakeStation('a', FakeSerial())
        receipt = {'stations': {'a': {}}}
        events = []
        problems = serial_files.preflight((station,), 1, receipt, events.append)
        self.assertEqual(problems, [])
        self.assertEqual(station.client.calls, [('status',)],
                         'a preflight may read state, not press keys')
        self.assertEqual(station.commands, [])
        self.assertEqual(station.recovered, 0)
        self.assertTrue(receipt['stations']['a']['prompt'])
        self.assertEqual(receipt['preflight'], {'ready': True, 'problems': []})
        self.assertEqual([event['event'] for event in events], ['baseline', 'preflight'])

    def test_unexpected_prompt_refuses_without_recovery(self):
        station = FakeStation('b', FakeSerial(), lines=['Abort, Retry, Fail?'])
        receipt, problems = self.inspect(station)
        self.assertEqual(problems, ['b: unexpected device-error prompt (Abort, Retry)'])
        self.assertEqual(station.recovered, 0)
        self.assertEqual(station.commands, [])
        self.assertFalse(receipt['preflight']['ready'])

    def test_both_stations_are_inspected_even_after_a_failure(self):
        bad = FakeStation('a', FakeSerial(), lines=['Processing...'])
        good = FakeStation('b', FakeSerial())
        receipt = {'stations': {'a': {}, 'b': {}}}
        problems = serial_files.preflight((bad, good), 1, receipt, [].append)
        self.assertEqual(len(problems), 1)
        self.assertEqual(receipt['stations']['b']['prompt_state'], 'dos')

    def test_wrong_port_and_held_state_are_refused(self):
        station = FakeStation('a',
                              FakeSerial(state={'port': 2, 'device': 'automation'}),
                              client=FakeClient(held=True))
        _, problems = self.inspect(station)
        self.assertIn('a: port 2 is not COM1', problems)
        self.assertIn('a: station is held; release it first', problems)

    def test_recovery_is_explicit_and_must_produce_a_prompt(self):
        station = FakeStation('b', FakeSerial(), lines=['Abort, Retry, Fail?'])
        receipt = {'stations': {'b': {}}}
        self.assertTrue(serial_files.preflight((station,), 1, receipt, [].append))
        station.lines = ['C:\\>']
        problems = serial_files.recover((station,), 1, receipt, [].append)
        self.assertEqual(problems, [])
        self.assertEqual(station.recovered, 1)
        self.assertEqual(receipt['stations']['b']['prompt_state_before_recovery'],
                         'device_error')
        self.assertEqual(receipt['stations']['b']['recovery']['prompt_state_after'], 'dos')
        self.assertTrue(receipt['preflight']['recovery_attempted'])

    def test_recovery_that_leaves_an_unknown_screen_still_refuses(self):
        station = FakeStation('b', FakeSerial(), lines=['Processing...'])
        receipt = {'stations': {'b': {}}}
        serial_files.preflight((station,), 1, receipt, [].append)
        problems = serial_files.recover((station,), 1, receipt, [].append)
        self.assertEqual(station.recovered, 1)
        self.assertEqual(problems, ['b: no DOS prompt on the last screen line'])
        self.assertFalse(receipt['preflight']['ready'])

    def test_recovery_is_not_attempted_for_a_wrong_port(self):
        station = FakeStation('a',
                              FakeSerial(state={'port': 2, 'device': 'automation'}))
        receipt, _ = self.inspect(station)
        problems = serial_files.recover((station,), 1, receipt, [].append)
        self.assertEqual(station.recovered, 0, 'keystrokes cannot fix a port mismatch')
        self.assertTrue(problems)


class MainBoundaryTest(unittest.TestCase):
    """main() must refuse before it types into either guest."""

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.a = FakeStation('a', FakeSerial())
        self.b = FakeStation('b', FakeSerial(), lines=['Abort, Retry, Fail?'])
        self.receipt = Path(self.directory.name) / 'receipt.json'

    def argv(self, *extra):
        return ['--a-machine', 'A', '--b-machine', 'B',
                '--capture-dir', self.directory.name,
                '--receipt', str(self.receipt), *extra]

    def factory(self, name, machine, port, com):
        return self.a if name == 'a' else self.b

    def run_main(self, *extra):
        with mock.patch.object(serial_files, 'Station', self.factory):
            status = serial_files.main(self.argv(*extra))
        return status, json.loads(self.receipt.read_text(encoding='utf-8'))

    def test_refusal_types_into_neither_station(self):
        status, receipt = self.run_main()
        self.assertEqual(status, 1)
        self.assertIn('preflight refused', receipt['error'])
        self.assertEqual(self.a.commands, [])
        self.assertEqual(self.b.commands, [])
        self.assertEqual((self.a.recovered, self.b.recovered), (0, 0))
        self.assertFalse(receipt['preflight']['ready'])
        self.assertFalse(receipt['outcome']['script_completed'])
        self.assertNotIn('transport', receipt, 'no relay may be started')

    def test_a_clean_pair_reaches_the_first_guest_command(self):
        self.b.lines = ['C:\\>']
        bridge = mock.Mock()
        bridge.totals = {'a_to_b': 0, 'b_to_a': 0}
        bridge.offered = {'a_to_b': 0, 'b_to_a': 0}
        bridge.failed = False
        bridge.accounting_summary.return_value = {'a_to_b': 0}
        bridge.termination.return_value = {
            'status': 'complete', 'accepted': 0, 'pending': 0, 'port_consumed': 0,
            'verified': 0, 'undelivered': [], 'undelivered_bytes': 0, 'reason': None}
        with mock.patch.object(serial_files, 'Station', self.factory), \
                mock.patch.object(serial_files, 'NullModem', return_value=bridge), \
                mock.patch.object(serial_files, 'Relay', return_value=mock.Mock()), \
                mock.patch.object(serial_files.time, 'sleep', lambda *_: None):
            status = serial_files.main(self.argv())
        receipt = json.loads(self.receipt.read_text(encoding='utf-8'))
        self.assertTrue(receipt['preflight']['ready'])
        self.assertEqual(self.a.commands[0], 'MODE COM1:9600,N,8,1')
        self.assertEqual(self.b.commands[0], 'MODE COM1:9600,N,8,1')
        self.assertEqual(status, 0, receipt.get('error'))

    def test_explicit_recovery_runs_only_under_its_flag(self):
        def stuck():
            self.b.recovered += 1
            self.b.lines = ['Processing...']
            return list(self.b.lines)

        self.b.recover_prompt = stuck
        status, receipt = self.run_main('--recover-guests')
        self.assertEqual(status, 1)
        self.assertEqual(self.b.recovered, 1)
        self.assertEqual(self.b.commands, [],
                         'a recovery that does not produce a prompt must not start')
        self.assertIn('no DOS prompt', receipt['error'])


class DrainAndOutcomeTest(unittest.TestCase):
    def test_final_output_is_accounted_for(self):
        receipt = {}
        events = []
        data = serial_files.drain(FakeStation('a', FakeSerial(b'SOH' + bytes([1]))),
                                  receipt, events.append)
        self.assertEqual(data, b'SOH' + bytes([1]))
        self.assertEqual(receipt['final_output']['a']['bytes'], 4)
        self.assertEqual(receipt['final_output']['a']['sha256'],
                         serial_files.sha256(b'SOH' + bytes([1])))
        self.assertEqual(events[0]['event'], 'final_receive')

    def test_final_read_failure_is_recorded_not_swallowed(self):
        receipt = {}
        events = []
        serial_files.drain(FakeStation('b', FakeSerial(error=serial_files.LinkError('gone'))),
                           receipt, events.append)
        self.assertIn('error', receipt['final_output']['b'])
        self.assertEqual(events[0]['event'], 'final_receive_error')
        self.assertFalse(serial_files.script_outcome(receipt)['script_completed'])

    def test_completed_script_is_not_a_verified_transfer(self):
        receipt = {'stations': {'a': {'prompt': True, 'ready_problems': []},
                                'b': {'prompt': True, 'ready_problems': []}},
                   'final_output': {'a': {'bytes': 0}, 'b': {'bytes': 0}}}
        outcome = serial_files.script_outcome(receipt)
        self.assertTrue(outcome['script_completed'])
        self.assertFalse(outcome['verified_transfer'])

    def test_failed_guard_blocks_completion(self):
        receipt = {'stations': {'a': {'prompt': False, 'ready_problems': ['no DOS prompt on the last screen line']}},
                   'error': 'a: port 2 is not COM1'}
        outcome = serial_files.script_outcome(receipt)
        self.assertFalse(outcome['script_completed'])
        self.assertEqual(len(outcome['errors']), 3)

    def test_leftover_bytes_block_completion(self):
        receipt = {'stations': {'a': {'prompt': True, 'ready_problems': []}},
                   'final_output': {'a': {'bytes': 4}}}
        outcome = serial_files.script_outcome(receipt)
        self.assertFalse(outcome['script_completed'])
        self.assertEqual(outcome['unexpected_final_bytes'], {'a': 4})


if __name__ == '__main__':
    unittest.main()
