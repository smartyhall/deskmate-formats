"""The synthetic transfer corpus must be reproducible and byte-exact."""
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

from deskmate_formats.telecom import corpus


class CorpusTests(unittest.TestCase):
    def test_two_builds_are_identical(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            left = corpus.build(first)
            right = corpus.build(second)
            self.assertEqual(left, right)
            for record in left['files']:
                data = (Path(first) / record['name']).read_bytes()
                self.assertEqual(sha256(data).hexdigest(), record['sha256'])

    def test_sizes_cover_the_block_cases_the_report_names(self):
        sizes = {record['name']: record['bytes'] for record in corpus.build(tempfile.mkdtemp())['files']}
        self.assertEqual(sizes['block-1024.bin'], 1024)
        self.assertEqual(sizes['block-128.bin'], 128)
        self.assertEqual(sizes['unaligned-1000.bin'] % 128, 104)
        self.assertEqual(sizes['control-highbit.bin'], 0x20 + 0x81)

    def test_compare_reports_identity_and_differences(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'source.bin'
            same = Path(directory) / 'same.bin'
            short = Path(directory) / 'short.bin'
            source.write_bytes(b'ABCDEFGH')
            same.write_bytes(b'ABCDEFGH')
            short.write_bytes(b'ABCDE')
            self.assertTrue(corpus.compare(source, same)['identical'])
            record = corpus.compare(source, short)
            self.assertFalse(record['identical'])
            self.assertEqual(record['first_difference_offset'], 5)
            self.assertEqual(record['truncated_bytes'], 3)
            self.assertEqual(record['padding_bytes'], 0)


if __name__ == '__main__':
    unittest.main()
