"""FR-08 native record lifecycle: retained deletion and an annual occasion.

Both fixtures are actual application-written files from the 2026-11-29 campaign;
the raw-byte expectations below are literal file positions, not parser output.
"""
from pathlib import Path
import unittest

from deskmate_formats.calendar.maintenance import normalize_index
from deskmate_formats.calendar.personal import parse_bytes, parse_file

FIXTURES = Path(__file__).parents[1] / 'fixtures/application-generated/calendar'
DELETED = FIXTURES / 'native-delete-save-20261129.cln'
ANNUAL = FIXTURES / 'native-annual-occasion-save-20261129.cln'
SOURCE = FIXTURES / 'sdk-30-days-allocator-tool-generated.cln'


class NativeDeletionTests(unittest.TestCase):
    def setUp(self):
        self.data = DELETED.read_bytes()
        self.source = SOURCE.read_bytes()

    def test_retained_row_index_and_counters(self):
        self.assertEqual(len(self.data), 8192)
        self.assertEqual(len(self.source), 8192)
        # The record count includes the internal/control row: 62 -> 61.
        self.assertEqual(self.source[0x435:0x43A], b'00062')
        self.assertEqual(self.data[0x435:0x43A], b'00061')
        # Deleting a non-maximum ID leaves the next-ID candidate at max live + 1.
        self.assertEqual(self.data[0x43F:0x444], b'00078')
        # The opaque descriptor token moves 000 -> 001 on this deletion.
        self.assertEqual(self.source[0x43B:0x43E], b'000')
        self.assertEqual(self.data[0x43B:0x43E], b'001')
        # Only the deleted row's prefix changes; its payload stays in place.
        self.assertEqual(self.source[0x1A28:0x1A2A], b'\x80\x35')
        self.assertEqual(self.data[0x1A28:0x1A2A], b'\x44\x35')
        self.assertEqual(self.source[0x1A2A:0x1A52], self.data[0x1A2A:0x1A52])
        # The following row keeps its address: no compaction in this layout.
        self.assertEqual(self.data[0x1A52:0x1A54], b'\x80\x36')

    def test_parser_preserves_retired_row_and_group_shape(self):
        db = parse_file(DELETED, profile='sdk')
        self.assertEqual(len(db.appointments), 60)
        self.assertEqual(db.metadata['page_count'], 8)
        table = db.metadata['tables']['PERSONAL']
        self.assertEqual(table['record_count'], 61)
        self.assertEqual(table['next_id_candidate'], 78)
        self.assertEqual([group['entry_count'] for group in table['index_groups']],
                         [40, 21, 0, 0])
        retired, = db.metadata['retired_rows']
        self.assertEqual((retired['offset'], retired['record_id']), (0x1A28, 53))
        self.assertEqual(bytes.fromhex(retired['raw_hex'])[:2], b'\x44\x35')
        self.assertNotIn(53, {row.record_id for row in db.appointments})
        # The full retained payload remains available, ending in the row terminator.
        self.assertTrue(bytes.fromhex(retired['raw_hex']).endswith(b'\x01\x02'))

    def test_maintenance_still_refuses_the_deletion_profile(self):
        with self.assertRaisesRegex(ValueError, 'measured month maintenance profile'):
            normalize_index(self.data, experimental=True)


class NativeAnnualOccasionTests(unittest.TestCase):
    def setUp(self):
        self.data = ANNUAL.read_bytes()
        self.deleted = DELETED.read_bytes()

    def test_record_bytes_and_classification(self):
        row = bytes.fromhex('80 4e 61 6c 65 01 69 01 01 80 01 bc 01 31 01 '
                            '46 52 30 38 20 41 4e 4e 49 56 01 02'.replace(' ', ''))
        self.assertEqual(self.data[0x1E52:0x1E52 + len(row)], row)
        self.assertEqual(self.data[0x1E52 + len(row)], 0x03)
        db = parse_file(ANNUAL, profile='sdk')
        self.assertEqual(len(db.appointments), 60)
        occasion, = db.annual_occasions
        self.assertEqual((occasion.calendar_name, occasion.record_id), ('PERSONAL', 78))
        self.assertEqual((occasion.occasion_month, occasion.occasion_day), (11, 4))
        self.assertEqual(occasion.description, 'FR08 ANNIV')
        self.assertIsNone(occasion.date)
        self.assertIsNone(occasion.start_time)
        self.assertIsNone(occasion.alarm_enabled)
        self.assertEqual(db.metadata['tables']['PERSONAL']['record_count'], 62)

    def test_insert_allocates_a_new_id_and_leaves_the_tombstone(self):
        self.assertEqual(self.data[0x435:0x43A], b'00062')
        self.assertEqual(self.data[0x43F:0x444], b'00079')
        self.assertEqual(self.data[0x1A28:0x1A2A], b'\x44\x35')
        retired, = parse_file(ANNUAL, profile='sdk').metadata['retired_rows']
        self.assertEqual(retired['record_id'], 53)

    def test_live_appointments_keep_identity_across_the_second_save(self):
        before = {row.record_id: (row.offset, row.raw_hex)
                  for row in parse_file(DELETED, profile='sdk').appointments}
        after = {row.record_id: (row.offset, row.raw_hex)
                 for row in parse_file(ANNUAL, profile='sdk').appointments}
        self.assertEqual(before, after)

    def test_marker_is_narrow_and_other_values_are_not_reclassified(self):
        mutated = bytearray(self.data)
        mutated[0x1E52 + 13] = 0x71  # Protected byte inside the annual row.
        changed = parse_bytes(bytes(mutated), profile='sdk')
        self.assertEqual(changed.annual_occasions, ())
        self.assertEqual(len(changed.appointments), 61)

    def test_maintenance_still_refuses_the_retained_row_profile(self):
        with self.assertRaisesRegex(ValueError, 'measured month maintenance profile'):
            normalize_index(self.data, experimental=True)


if __name__ == '__main__':
    unittest.main()
