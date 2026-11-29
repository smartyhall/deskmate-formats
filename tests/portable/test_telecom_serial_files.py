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


if __name__ == '__main__':
    unittest.main()
