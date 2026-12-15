"""The synthetic sorted-table profile FR-01D delivers to native Filer.

The campaign separates one variable: the DATA descriptor's declared sort
ordinal. These tests pin that the builder changes nothing else a reader or the
writer can see.
"""
import importlib.util
from pathlib import Path
import unittest

from deskmate_formats import database, filer, filer_writer

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures/application-generated/filer'

_spec = importlib.util.spec_from_file_location(
    'fr01d_profiles', ROOT / 'experiments' / 'fr01d-filer-index-allocation' / 'profiles.py')
profiles = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(profiles)

BASE = (FIXTURES / 'qrecord-one.fil').read_bytes()


class SortedProfileTest(unittest.TestCase):
    def test_declares_one_sort_ordinal_on_data(self):
        data = profiles.build_one()
        table = filer.parse_bytes(data).table('DATA')
        self.assertEqual(table.tokens[8:], (b'1',))
        self.assertEqual(filer.parse_bytes(data).table('DATA').record_count, 1)

    def test_keeps_length_and_every_page_after_the_directory(self):
        data = profiles.build_one()
        self.assertEqual(len(data), len(BASE))
        self.assertEqual(data[:database.PAGE_SIZE], BASE[:database.PAGE_SIZE])
        self.assertEqual(data[2 * database.PAGE_SIZE:], BASE[2 * database.PAGE_SIZE:])

    def test_directory_changes_only_by_the_inserted_ordinal(self):
        data = profiles.build_one()
        start = data.index(b'T\x01DATA\x01')
        end = BASE.index(b'\x01\x02', BASE.index(b'T\x01DATA\x01'))
        self.assertEqual(data[start:end + 4],
                         BASE[start:end] + b'\x011\x01\x02')
        # The moved directory tail is still zero and ends at the page boundary.
        marker = data.index(b'\x03', end + 4)
        self.assertFalse(any(data[marker + 1:2 * database.PAGE_SIZE]))

    def test_writer_refuses_a_declared_sort_ordinal(self):
        """Routing keys are unmeasured for writing in this campaign."""
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            filer_writer.append_record(profiles.build_one(), ['R016'], index_position=1)
        self.assertEqual(caught.exception.code, 'unsupported_layout')


if __name__ == '__main__':
    unittest.main()
