"""FR-08 native record lifecycle: retained deletion and an annual occasion.

Both fixtures are actual application-written files from the 2026-11-29 campaign;
the raw-byte expectations below are literal file positions, not parser output.
"""
from pathlib import Path
import json
import struct
import unittest

from deskmate_formats import interchange
from deskmate_formats.calendar.cli import format_listing
from deskmate_formats.calendar.maintenance import normalize_index
from deskmate_formats.calendar.personal import CalendarParseError, parse_bytes, parse_file
from deskmate_formats.calendar.writer import TARGET, append_appointment, capacity
from deskmate_formats.preservation import bundle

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


# The annual-occasion row's own Date field: +0 year, +1 month, +2 day.
OCCASION_MONTH = 0x1E55
OCCASION_DAY = 0x1E56


def _without_retired_row(data):
    """Derive a synthetic snapshot with the same occasion and no tombstone.

    The published fixture also carries the FR-08 deletion tombstone, so a refusal
    tested only on it could pass because of the retained row rather than because
    of the annual occasion. This removes the 42-byte retired row from its data
    page, closes the gap, repairs the following index offsets and clears the
    retained-row token. It is a test-only derivation of the committed fixture.
    """
    db = parse_bytes(data, profile='sdk')
    retired, = db.metadata['retired_rows']
    raw = bytes.fromhex(retired['raw_hex'])
    start, length = retired['offset'], len(raw)
    table = db.metadata['tables']['PERSONAL']
    page = start // 1024
    page_end = (page + 1) * 1024
    assert data[start:start + length] == raw
    body = data[start + length:page_end]
    output = bytearray(data[:start] + body + bytes(page_end - start - len(body)) + data[page_end:])
    local = start - page * 1024 + length
    base = table['index_page'] * 1024 + 0x28
    for entry in range(table['record_count']):
        page_number, offset, ident = struct.unpack_from('<HHH', output, base + 6 * entry)
        if page_number == page and offset >= local:
            struct.pack_into('<HHH', output, base + 6 * entry, page_number, offset - length, ident)
    output[0x43B:0x43E] = b'000'  # No retained rows remain in the derived page.
    return bytes(output)


class AnnualOccasionConsumerTests(unittest.TestCase):
    """Every Calendar consumer must see the occasion as its own category."""

    def setUp(self):
        self.data = ANNUAL.read_bytes()
        self.database = parse_bytes(self.data, profile='sdk')

    def test_reader_json_preserves_the_occasion(self):
        document = self.database.to_dict()
        self.assertEqual((document['appointment_count'], len(document['appointments'])), (60, 60))
        self.assertEqual(document['annual_occasion_count'], 1)
        occasion, = document['annual_occasions']
        self.assertEqual(occasion['kind'], 'annual-occasion')
        self.assertEqual((occasion['occasion_month'], occasion['occasion_day']), (11, 4))
        self.assertEqual(occasion['description'], 'FR08 ANNIV')
        self.assertEqual(occasion['calendar_name'], 'PERSONAL')
        self.assertEqual((occasion['offset'], occasion['offset_hex']), (0x1E52, '0x1E52'))
        self.assertEqual((occasion['record_id'], occasion['record_id_hex']), (78, '0x4E'))
        self.assertEqual(occasion['index_offset'], 0x142E)
        self.assertEqual(occasion['raw_hex'][:14], '80 4e 61 6c 65')
        self.assertEqual(len(bytes.fromhex(occasion['raw_hex'])), occasion['length'])
        self.assertEqual(set(occasion['undecoded_fields']),
                         {'Date', 'DayOfWeek', 'Duration', 'StartTime', 'EndTime', 'Protected'})
        self.assertTrue(any('1980 placeholder' in note for note in occasion['warnings']))
        self.assertNotIn(78, {item['record_id'] for item in document['appointments']})
        calendar, = document['calendars']
        self.assertEqual(calendar['name'], 'PERSONAL')
        self.assertEqual(calendar['annual_occasion_count'], 1)
        self.assertEqual(calendar['annual_occasions'], document['annual_occasions'])

    def test_cli_counts_and_lists_occasions_separately(self):
        listing = format_listing(self.database)
        self.assertIn('Calendar database: 60 user appointment(s), 1 annual occasion(s), '
                      '1 internal/control record(s)', listing)
        self.assertIn('Calendar PERSONAL: 60 appointment(s), 1 annual occasion(s), '
                      '1 internal/control record(s)', listing)
        self.assertIn('PERSONAL ID 0x4E | annual occasion 11-04 | FR08 ANNIV', listing)

    def test_preservation_previews_and_reports_standard_export_omission(self):
        result = bundle.prepare(ANNUAL)
        found = [item['code'] for item in result.manifest['diagnostics']]
        self.assertIn('calendar_annual_occasion_scope', found)
        self.assertIn('calendar_annual_occasion_omitted', found)
        self.assertIn('interchange_unsupported_record', found)
        self.assertNotIn('interchange-v1.json', result.files)
        content = json.loads(result.files['content.json'])
        self.assertEqual(content['annual_occasion_count'], 1)
        self.assertEqual(content['annual_occasions'][0]['occasion_day'], 4)
        preview = result.files['preview.html'].decode('utf-8')
        self.assertIn('Annual occasions: month and day only, no year, time or recurrence', preview)
        self.assertIn('<td>11</td><td>04</td><td>FR08 ANNIV</td>', preview)
        self.assertEqual(result.files['calendar-01.ics'].count(b'BEGIN:VEVENT'), 60)

    def test_interchange_refuses_then_reports_each_occasion(self):
        with self.assertRaises(interchange.InterchangeError) as caught:
            interchange.export_calendar(self.database)
        self.assertEqual(caught.exception.code, 'unsupported_record')
        self.assertEqual(caught.exception.path, '$.native.annual_occasions[0]')
        self.assertIn('no year-less recurrence field', str(caught.exception))
        result = interchange.export_calendar(self.database, lossy=True)
        self.assertEqual([issue.code for issue in result.issues], ['omitted_annual_occasion'])
        self.assertEqual(result.issues[0].path, '$.native.annual_occasions[0]')
        self.assertEqual(len(result.document['items']), 60)
        self.assertEqual(result.document['source_sha256'], self.database.sha256)

    def test_writer_and_maintenance_paths_refuse_an_occasion(self):
        for name, call in (('capacity', lambda: capacity(self.data, profile='sdk')),
                           ('append', lambda: append_appointment(self.data, TARGET, profile='sdk')),
                           ('maintenance', lambda: normalize_index(self.data, experimental=True))):
            with self.subTest(path=name), self.assertRaisesRegex(ValueError, 'annual-occasion rows'):
                call()

    def test_occasion_refusal_does_not_depend_on_the_retained_row(self):
        clean = _without_retired_row(self.data)
        parsed = parse_bytes(clean, profile='sdk')
        self.assertEqual(parsed.metadata['retired_rows'], [])
        self.assertEqual(len(parsed.records), 62)
        self.assertEqual(len(parsed.appointments), 60)
        self.assertEqual(len(parsed.annual_occasions), 1)
        table = parsed.metadata['tables']['PERSONAL']
        self.assertEqual((table['record_count'], table['next_id_candidate']), (62, 79))
        self.assertEqual(table['raw_tokens_hex'][5], '30 30 30')
        # Removing the tombstone moved rows but changed no appointment payload.
        self.assertEqual([r.raw_hex for r in parsed.appointments],
                         [r.raw_hex for r in self.database.appointments])
        with self.assertRaisesRegex(ValueError, 'annual-occasion rows'):
            capacity(clean, profile='sdk')
        with self.assertRaisesRegex(ValueError, 'annual-occasion rows'):
            append_appointment(clean, TARGET, profile='sdk')

    def test_month_day_are_storable_values_not_a_recurrence_rule(self):
        def occasions(month_byte, day_byte):
            mutated = bytearray(self.data)
            mutated[OCCASION_MONTH] = month_byte
            mutated[OCCASION_DAY] = day_byte
            return parse_bytes(bytes(mutated), profile='sdk').annual_occasions

        record, = occasions(0x61 + 2, 0x61 + 30)
        self.assertEqual((record.occasion_month, record.occasion_day), (2, 30))
        self.assertTrue(any('no date in any year' in note for note in record.warnings))
        record, = occasions(0x61 + 2, 0x61 + 29)
        self.assertEqual((record.occasion_month, record.occasion_day), (2, 29))
        self.assertTrue(any('29 February' in note for note in record.warnings))
        record, = occasions(0x61 + 1, 0x61 + 31)
        self.assertEqual((record.occasion_month, record.occasion_day), (1, 31))
        self.assertFalse(any('29 February' in note or 'no date in any year' in note
                             for note in record.warnings))
        for month_byte, day_byte in ((0x61 + 13, 0x61 + 4), (0x61, 0x61 + 4),
                                     (0x61 + 2, 0x61 + 32)):
            with self.subTest(month=month_byte, day=day_byte), \
                    self.assertRaises(CalendarParseError) as caught:
                occasions(month_byte, day_byte)
            self.assertEqual(caught.exception.code, 'invalid_date')


if __name__ == '__main__':
    unittest.main()
