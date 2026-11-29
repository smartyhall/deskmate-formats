"""Portable tests for the Layer A trial script generation.

The live trial drives real guests; these tests cover the deterministic part that
must be exact for a repeat run: the DEBUG program that creates the binary
payload, its line chunking, and the payload identities the receipt records.
"""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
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


class PortAndGuardTest(unittest.TestCase):
    def test_default_port_is_the_qualified_com1(self):
        self.assertEqual(serial_files.DEFAULT_COM, 1)

    def test_port_matches_requires_the_automation_device(self):
        self.assertTrue(serial_files.port_matches({'port': 1, 'device': 'automation'}, 1))
        self.assertFalse(serial_files.port_matches({'port': 2, 'device': 'automation'}, 1))
        self.assertFalse(serial_files.port_matches({'port': 1, 'device': 'pipe'}, 1))
        self.assertFalse(serial_files.port_matches({}, 1))

    def test_prompt_and_queue_must_be_verified_before_mutation(self):
        self.assertEqual(serial_files.ready_problems(True, 0), [])
        self.assertEqual(serial_files.ready_problems(False, 0), ['no DOS prompt on screen'])
        self.assertEqual(serial_files.ready_problems(True, 3),
                         ['3 bytes still queued on the serial port'])
        self.assertEqual(len(serial_files.ready_problems(False, 3)), 2)


class FakeSerial:
    def __init__(self, data=b'', error=None):
        self.data = data
        self.error = error

    def receive_all(self):
        if self.error:
            raise self.error
        return self.data, {'pos': 100, 'initial_taken': 2, 'initial_pending': 0}


class FakeStation:
    def __init__(self, name, serial):
        self.name = name
        self.serial = serial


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
        receipt = {'stations': {'a': {'prompt': False, 'ready_problems': ['no DOS prompt on screen']}},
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
