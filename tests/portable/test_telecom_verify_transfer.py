"""Portable tests for the stopped-image verifier.

The verifier is the only step that may call a received file verified, so its
comparison and its read-only guarantee are tested here against a synthetic FAT
image and synthetic source files, with no guest and no emulator.
"""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# The package comes from the installation (or PYTHONPATH=src); only the tool
# directory is added, so the origin cannot depend on import order.
sys.path.insert(0, str(ROOT / 'tools' / 'telecom_lab'))
sys.path.insert(0, str(ROOT / 'tests' / 'portable'))

import verify_transfer  # noqa: E402
from test_telecom_fatdisk import build_image  # noqa: E402


class VerifierTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.image = self.root / 'disk.img'
        self.payload = b'LAYER A SYNTHETIC PAYLOAD\r\n'
        build_image(self.image, payload=self.payload, size=len(self.payload))

    def digest(self):
        return hashlib.sha256(self.image.read_bytes()).hexdigest()

    def test_extract_reports_identity_and_is_read_only(self):
        before = self.digest()
        record = verify_transfer.extract(self.image, 'HELLO.TXT', self.root / 'out.bin')
        self.assertEqual(record['bytes'], len(self.payload))
        self.assertEqual(record['sha256'], hashlib.sha256(self.payload).hexdigest())
        self.assertEqual((self.root / 'out.bin').read_bytes(), self.payload)
        self.assertEqual(self.digest(), before, 'extraction must not modify the image')

    def test_exact_comparison_verifies(self):
        source = self.root / 'source.bin'
        source.write_bytes(self.payload)
        receipt = self.root / 'receipt.json'
        code = verify_transfer.main(['--image', str(self.image), '--guest-path', 'HELLO.TXT',
                                     '--source', str(source), '--output', str(self.root / 'out.bin'),
                                     '--receipt', str(receipt)])
        self.assertEqual(code, 0)
        data = json.loads(receipt.read_text(encoding='utf-8'))
        self.assertTrue(data['verified'])
        self.assertTrue(data['comparison']['identical'])

    def test_non_exact_comparison_fails_and_reports_the_offset(self):
        source = self.root / 'source.bin'
        source.write_bytes(b'X' + self.payload[1:])
        receipt = self.root / 'receipt.json'
        code = verify_transfer.main(['--image', str(self.image), '--guest-path', 'HELLO.TXT',
                                     '--source', str(source), '--output', str(self.root / 'out.bin'),
                                     '--receipt', str(receipt)])
        self.assertEqual(code, 1)
        data = json.loads(receipt.read_text(encoding='utf-8'))
        self.assertFalse(data['verified'])
        self.assertEqual(data['comparison']['first_difference_offset'], 0)

    def test_length_difference_is_reported(self):
        source = self.root / 'source.bin'
        source.write_bytes(self.payload[:-1])
        receipt = self.root / 'receipt.json'
        verify_transfer.main(['--image', str(self.image), '--guest-path', 'HELLO.TXT',
                              '--source', str(source), '--output', str(self.root / 'out.bin'),
                              '--receipt', str(receipt)])
        comparison = json.loads(receipt.read_text(encoding='utf-8'))['comparison']
        self.assertFalse(comparison['identical'])
        self.assertEqual(comparison['source']['bytes'], len(self.payload) - 1)
        self.assertEqual(comparison['received']['bytes'], len(self.payload))

    def test_missing_guest_file_is_a_controlled_failure(self):
        receipt = self.root / 'receipt.json'
        code = verify_transfer.main(['--image', str(self.image), '--guest-path', 'NOPE.TXT',
                                     '--output', str(self.root / 'out.bin'),
                                     '--receipt', str(receipt)])
        self.assertEqual(code, 1)
        data = json.loads(receipt.read_text(encoding='utf-8'))
        self.assertIn('error', data)
        self.assertFalse(data['verified'])

    def test_extraction_without_a_source_is_not_verified(self):
        receipt = self.root / 'receipt.json'
        code = verify_transfer.main(['--image', str(self.image), '--guest-path', 'HELLO.TXT',
                                     '--output', str(self.root / 'out.bin'),
                                     '--receipt', str(receipt)])
        self.assertEqual(code, 0)
        self.assertFalse(json.loads(receipt.read_text(encoding='utf-8'))['verified'])


if __name__ == '__main__':
    unittest.main()
