"""Bounded Filer writer: exact native reproduction, framing and refusals."""
from pathlib import Path
import unittest

from deskmate_formats import database, filer, filer_writer

FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures/application-generated/filer'


def load(state):
    return (FIXTURES / f'qrecord-{state}.fil').read_bytes()


class FilerWriterNativeTest(unittest.TestCase):
    def test_reproduces_native_single_record_exactly(self):
        self.assertEqual(filer_writer.append_record(load('empty'), ['F7Q9']), load('one'))

    def test_append_frames_row_count_token_and_index(self):
        second = filer_writer.append_record(load('one'), ['M9K2'])
        table = filer.parse_bytes(second).table('DATA')
        self.assertEqual((table.record_count, table.next_id_candidate), (2, 18))
        self.assertEqual([(row.offset, row.record_id, row.fields) for row in table.rows],
                         [(0x1800, 16, (b'F7Q9',)), (0x1808, 17, (b'M9K2',))])
        self.assertEqual([(entry.page, entry.in_page_offset, entry.record_id)
                          for entry in table.entries], [(6, 0, 16), (6, 8, 17)])
        self.assertEqual(second[0x1800:0x1811], b'\x80\x10F7Q9\x01\x02\x80\x11M9K2\x01\x02\x03')

    def test_empty_table_uses_the_first_index_slot(self):
        written = filer_writer.append_record(load('empty'), ['F7Q9'])
        self.assertEqual(written[0x1C28:0x1C2E], b'\x06\x00\x00\x00\x10\x00')

    def test_input_is_not_mutated(self):
        empty = bytearray(load('empty'))
        original = bytes(empty)
        filer_writer.append_record(empty, ['F7Q9'])
        self.assertEqual(bytes(empty), original)


class FilerWriterRefusalTest(unittest.TestCase):
    def assert_refused(self, code, fields, source=None, **kwargs):
        with self.assertRaises((filer_writer.FilerWriteError, database.DatabaseError)) as caught:
            filer_writer.append_record(load('empty') if source is None else source, fields, **kwargs)
        self.assertEqual(caught.exception.code, code)

    def test_field_wider_than_column(self):
        self.assert_refused('field_too_wide', ['X' * 23])

    def test_field_count_mismatch(self):
        self.assert_refused('field_count_mismatch', ['A', 'B'])

    def test_non_ascii_and_framing_bytes(self):
        self.assert_refused('unsupported_field_value', ['F7\u00e9'])
        self.assert_refused('unsupported_field_value', ['F7\x01Q9'])

    def test_unmeasured_index_position(self):
        self.assert_refused('unsupported_index_position', ['F7Q9'], source=load('one'),
                            index_position=0)

    def test_non_filer_container(self):
        calendar = (FIXTURES.parent / 'calendar' / 'e02-86box-historical-match.cln').read_bytes()
        self.assert_refused('unsupported_schema', ['X'], source=calendar)

    def test_capacity_refusal_stops_before_an_uneven_profile(self):
        source, code = load('empty'), None
        for number in range(300):
            try:
                source = filer_writer.append_record(source, [f'R{number:03d}'])
            except filer_writer.FilerWriteError as error:
                code = error.code
                break
        self.assertIn(code, {'index_group_full', 'data_page_full'})
        self.assertLess(filer.parse_bytes(source).table('DATA').record_count, 300)


class FilerFixtureRegressionTest(unittest.TestCase):
    """Every committed Filer fixture is classified, never silently accepted."""

    #: The only committed Filer specimen the default profile refuses, by name.
    REFUSED = {'qrecord-index-defect-20261127.fil': 'unsupported_layout'}

    def test_committed_fixtures_are_each_classified(self):
        seen = {}
        for path in sorted(FIXTURES.glob('*.fil')):
            with self.subTest(name=path.name):
                try:
                    filer.parse_file(path)
                    seen[path.name] = 'accepted'
                except database.DatabaseError as error:
                    seen[path.name] = error.code
        refused = {name: code for name, code in seen.items() if code != 'accepted'}
        self.assertEqual(refused, self.REFUSED)
        self.assertGreater(len(seen), 20)

    def test_shorter_sorted_descriptor_stays_rejected(self):
        """Synthetic reproduction of the native 3.05 sorted-descriptor shape.

        Native Sort drops the descriptor's trailing ordinals and leaves the
        previous terminator and marker in place, so the directory tail is no
        longer zero. The shared parser's default profile is deliberately not
        widened for this shape, and the writer never emits it.
        """
        native = bytearray(load('one'))
        end = native.index(b'\x01\x02', 0x440)
        variant = bytearray(native)
        variant[end + 2] = 0x02
        with self.assertRaises(database.DatabaseError) as caught:
            filer.parse_bytes(bytes(variant))
        self.assertEqual(caught.exception.code, 'unsupported_layout')
