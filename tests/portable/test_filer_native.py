"""Exercise the inspector against exact Form Setup and Filer output."""
import importlib.util
from pathlib import Path
from struct import unpack_from
import unittest

from deskmate_formats import database, filer, filer_writer

FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures/application-generated/filer'
RAWREPORT = (Path(__file__).resolve().parents[2]
             / 'experiments/fr01-filer-lifecycle/rawreport.py')


def load_rawreport():
    """Load the campaign's diagnostic reader without packaging the experiment."""
    spec = importlib.util.spec_from_file_location('fr01_rawreport', RAWREPORT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FilerNativeTest(unittest.TestCase):
    def test_empty_and_one_record(self):
        empty, saved = (filer.parse_file(FIXTURES / f'qrecord-{state}.fil')
                        for state in ('empty', 'one'))
        for snapshot in (empty, saved):
            self.assertEqual([table.name for table in snapshot.tables], ['DBCOLS', 'DATA', 'LAYOUTS'])
            self.assertEqual(len(snapshot.data), 8192)
            table = snapshot.table('DATA')
            self.assertEqual([(c.name, c.width, c.kind) for c in table.columns], [('FTXT_A', 22, 'K')])
            self.assertEqual((table.data_pages, table.index_page), ((6,), 7))
        self.assertEqual(empty.table('DATA').rows, ())
        self.assertEqual(empty.table('DATA').next_id_candidate, 16)
        table = saved.table('DATA')
        self.assertEqual((table.record_count, table.next_id_candidate), (1, 17))
        row, = table.rows
        self.assertEqual((row.offset, row.record_id, row.fields), (0x1800, 16, (b'F7Q9',)))
        self.assertEqual(saved.data[0x1800:0x1809], b'\x80\x10F7Q9\x01\x02\x03')
        self.assertEqual(unpack_from('<HHH', saved.data, 0x1C28), (6, 0, 16))
        changed = {i for i, (a, b) in enumerate(zip(empty.data, saved.data)) if a != b}
        self.assertEqual(changed, {0x435, 0x43F, *range(0x1800, 0x1809), 0x1C28, 0x1C2C})

    def test_inspection_reports_index_and_values(self):
        result = filer.inspect_file(FIXTURES / 'qrecord-one.fil')
        self.assertEqual(result['data_index'], [{
            'index_offset': 0x1C28, 'page': 6, 'in_page_offset': 0, 'record_id': 16,
        }])
        self.assertEqual(result['data_rows'][0]['fields'], ['F7Q9'])
        self.assertEqual(result['data_rows'][0]['fields_hex'], ['46375139'])
        self.assertEqual(result['retired_data_rows'], [])

    def test_damaged_filer_and_calendar_fail(self):
        raw = bytearray((FIXTURES / 'qrecord-one.fil').read_bytes())
        raw[0x1C2C] = 0x11
        with self.assertRaises(database.DatabaseError):
            filer.parse_bytes(raw)
        calendar = FIXTURES.parent / 'calendar/e02-86box-historical-match.cln'
        with self.assertRaisesRegex(database.DatabaseError, 'expected Filer'):
            filer.parse_file(calendar)


@unittest.skipUnless(RAWREPORT.is_file(), 'the experiment tree is not packaged')
class FilerRawReportTest(unittest.TestCase):
    """The diagnostic reader keeps the row and list terminators distinct."""

    def setUp(self):
        self.rawreport = load_rawreport()

    def test_rows_end_at_the_row_terminator_not_the_list_terminator(self):
        empty = self.rawreport.report((FIXTURES / 'qrecord-empty.fil').read_bytes())
        self.assertEqual(empty['rows'], [])
        self.assertEqual(empty['row_list_end'],
                         {'offset': 0x1800, 'byte': '0x03', 'terminator': True})

        one = self.rawreport.report((FIXTURES / 'qrecord-one.fil').read_bytes())
        self.assertEqual(len(one['rows']), 1)
        row = one['rows'][0]
        self.assertNotIn('error', row)
        self.assertEqual((row['offset'], row['length'], row['fields']),
                         (0x1800, 8, ['F7Q9']))
        self.assertEqual(row['raw_hex'], b'\x80\x10F7Q9\x01\x02'.hex())
        self.assertEqual(one['row_list_end'],
                         {'offset': 0x1808, 'byte': '0x03', 'terminator': True})

    def test_a_second_row_is_not_swallowed_and_the_list_still_ends(self):
        source = filer_writer.append_record((FIXTURES / 'qrecord-one.fil').read_bytes(),
                                            ['M9K2'], index_position=1)
        result = self.rawreport.report(source)
        self.assertEqual([row['fields'] for row in result['rows']], [['F7Q9'], ['M9K2']])
        self.assertEqual([row['raw_hex'][-4:] for row in result['rows']], ['0102', '0102'])
        self.assertEqual(result['row_list_end'],
                         {'offset': 0x1810, 'byte': '0x03', 'terminator': True})
