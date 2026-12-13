"""Bounded Filer writer: exact native reproduction, profile checks and refusals."""
from pathlib import Path
import unittest

from deskmate_formats import database, filer, filer_writer

FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures/application-generated/filer'
EXAMPLE = Path(__file__).resolve().parents[1] / 'fixtures/example-derived/filer'


def load(state):
    return (FIXTURES / f'qrecord-{state}.fil').read_bytes()


def carmaint():
    return (EXAMPLE / 'carmaint-three-row-20261129.fil').read_bytes()


class FilerWriterNativeTest(unittest.TestCase):
    def test_reproduces_native_single_record_exactly(self):
        self.assertEqual(filer_writer.append_record(load('empty'), ['F7Q9']), load('one'))

    def test_reproduces_the_natively_accepted_g21_record(self):
        accepted = load('tool-m9k2-20261129')
        self.assertEqual(filer_writer.append_record(load('empty'), ['M9K2']), accepted)

    def test_reproduces_native_two_record_append_exactly(self):
        """FR-01B A1: the native save of a nonempty-table append."""
        self.assertEqual(
            filer_writer.append_record(load('one'), ['M9K2'], index_position=1),
            load('native-append-second-20261207'))

    def test_reproduces_native_three_record_append_exactly(self):
        """FR-01B A2: two appends over the empty native file."""
        two = filer_writer.append_record(load('empty'), ['F7Q9'])
        three = filer_writer.append_record(two, ['M9K2'], index_position=1)
        self.assertEqual(filer_writer.append_record(three, ['Z9Q5'], index_position=2),
                         load('native-append-third-20261207'))

    def test_reproduces_native_first_position_insert_exactly(self):
        """FR-01B A3: a key that sorts before the existing one, tuple shifted."""
        self.assertEqual(
            filer_writer.append_record(load('one'), ['A1B2'], index_position=0),
            load('native-prepend-first-20261207'))

    def test_reproduces_native_duplicate_key_append_exactly(self):
        """FR-01B A4: an equal sort key is accepted and preserved as a second tuple."""
        self.assertEqual(
            filer_writer.append_record(load('one'), ['F7Q9'], index_position=1),
            load('native-duplicate-key-20261207'))

    def test_append_frames_row_count_token_and_index(self):
        second = filer_writer.append_record(load('one'), ['M9K2'], index_position=1)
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

    def test_only_the_owned_bytes_differ(self):
        source = load('one')
        result = filer_writer.append_record(source, ['M9K2'], index_position=1)
        table = filer.parse_bytes(source).table('DATA')
        owned = sorted([(0x1808, 0x1813), (0x1C2E, 0x1C34),
                        (table.token_offset(4), table.token_offset(4) + 5),
                        (table.token_offset(6), table.token_offset(6) + 5)])
        for start, stop in owned:
            self.assertNotEqual(source[start:stop], result[start:stop])
        last = 0
        for start, stop in owned:
            self.assertEqual(source[last:start], result[last:start])
            last = stop
        self.assertEqual(source[last:], result[last:])


class FilerWriterIndexPositionTest(unittest.TestCase):
    """A caller-asserted position inside the populated group, and its shift."""

    def test_first_position_shifts_the_existing_tuple_by_one_slot(self):
        source = load('one')
        result = filer_writer.append_record(source, ['A1B2'], index_position=0)
        table = filer.parse_bytes(result).table('DATA')
        self.assertEqual([(entry.index_offset, entry.record_id) for entry in table.entries],
                         [(0x1C28, 17), (0x1C2E, 16)])
        self.assertEqual(result[0x1C28:0x1C2E],
                         b'\x06\x00\x08\x00\x11\x00')
        self.assertEqual(result[0x1C2E:0x1C34], source[0x1C28:0x1C2E])

    def test_appending_after_the_last_tuple_keeps_the_control_layout(self):
        source = load('one')
        result = filer_writer.append_record(source, ['M9K2'], index_position=1)
        self.assertEqual(source[0x1C28:0x1C2E], result[0x1C28:0x1C2E])
        self.assertEqual(result[0x1C2E:0x1C34], b'\x06\x00\x08\x00\x11\x00')

    def test_a_shift_cannot_overflow_the_measured_group(self):
        source = load('empty')
        for number in range(41):
            source = filer_writer.append_record(
                source, [f'R{number:03d}'], index_position=number)
        self.assertEqual(filer.parse_bytes(source).table('DATA').record_count, 41)
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            filer_writer.append_record(source, ['ZZZ'], index_position=0)
        self.assertEqual(caught.exception.code, 'index_group_full')

    def test_a_shift_leaves_no_other_byte_changed(self):
        source = load('one')
        result = filer_writer.append_record(source, ['A1B2'], index_position=0)
        table = filer.parse_bytes(source).table('DATA')
        owned = [(0x1808, 0x1811), (0x1C28, 0x1C34),
                 (table.token_offset(4), table.token_offset(4) + 5),
                 (table.token_offset(6), table.token_offset(6) + 5)]
        self.assertEqual(len(source), len(result))
        changed = [offset for offset in range(len(source)) if source[offset] != result[offset]]
        self.assertTrue(changed)
        for offset in changed:
            self.assertTrue(any(start <= offset < stop for start, stop in owned),
                            f'unowned byte changed at 0x{offset:04X}')


class FilerWriterRefusalTest(unittest.TestCase):
    def assert_refused(self, code, fields, source=None, **kwargs):
        with self.assertRaises((filer_writer.FilerWriteError, database.DatabaseError)) as caught:
            filer_writer.append_record(load('empty') if source is None else source, fields, **kwargs)
        self.assertEqual(caught.exception.code, code)

    def test_field_wider_than_column(self):
        self.assert_refused('field_too_wide', ['X' * 23])

    def test_field_count_mismatch(self):
        self.assert_refused('field_count_mismatch', ['A', 'B'])

    def test_non_ascii_framing_nul_and_control_bytes(self):
        self.assert_refused('unsupported_field_value', ['F7\u00e9'])
        self.assert_refused('unsupported_field_value', ['F7\x01Q9'])
        self.assert_refused('unsupported_field_value', [b'F7\x00Q9'])
        self.assert_refused('unsupported_field_value', ['F7\tQ9'])

    def test_non_string_field_values_are_not_silently_encoded(self):
        self.assert_refused('unsupported_field_type', [7])
        self.assert_refused('unsupported_field_type', [None])
        self.assert_refused('unsupported_field_type', memoryview(b'F7Q9'))

    def test_invalid_field_sequence_types_are_refused_stably(self):
        """Non-sequence arguments raise the named code, not TypeError."""
        for bad in (7, None, 3.5, {'K': 'X'}, {'X'}, bytearray(b'F7Q9'),
                    memoryview(b'F7Q9'), (value for value in ('F7Q9',))):
            with self.subTest(fields=type(bad).__name__):
                self.assert_refused('unsupported_field_type', bad)
        self.assert_refused('field_count_mismatch', ('A', 'B'))

    def test_measured_column_width_boundary(self):
        source = load('empty')
        width = filer.parse_bytes(source).table('DATA').columns[0].width
        self.assertEqual(width, 22)
        written = filer_writer.append_record(source, 'X' * width)
        self.assertEqual(filer.parse_bytes(written).table('DATA').rows[0].fields[0],
                         b'X' * width)
        self.assert_refused('field_too_wide', ['X' * (width + 1)])

    def test_declared_width_is_pinned_to_the_measured_column(self):
        """A mutated DBCOLS width is refused, not accepted from a 1-255 range."""
        source = load('empty')
        table = filer.parse_bytes(source).table('DBCOLS')
        row = next(item for item in table.rows
                   if item.fields[0] == filer_writer.MEASURED_COLUMN.encode())
        at = row.offset + 2 + sum(len(field) + 1 for field in row.fields[:3])
        self.assertEqual(source[at:at + 2], b'22')
        self.assertEqual(filer_writer.MEASURED_COLUMN_WIDTH, 22)
        for declared in (b'21', b'23', b'99'):
            with self.subTest(width=declared):
                changed = bytearray(source)
                changed[at:at + 2] = declared
                self.assert_refused('unsupported_schema', ['F7Q9'], source=bytes(changed))

    def test_bare_value_and_one_element_sequence_are_equivalent(self):
        self.assertEqual(filer_writer.append_record(load('empty'), 'F7Q9'), load('one'))
        self.assertEqual(filer_writer.append_record(load('empty'), ['F7Q9']), load('one'))
        self.assertEqual(filer_writer.append_record(load('empty'), ('F7Q9',)), load('one'))
        self.assertEqual(filer_writer.append_record(load('empty'), b'F7Q9'), load('one'))

    def test_numeric_columns_are_not_supported(self):
        numeric = database.Column('MILEAGE', 4, 'N', ())
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            filer_writer.encode_row(16, ['1234'], (numeric,))
        self.assertEqual(caught.exception.code, 'unsupported_column_type')

    def test_measured_schema_is_pinned(self):
        self.assert_refused('unsupported_schema', ['X'], source=carmaint())

    def test_index_position_beyond_the_populated_group_is_refused(self):
        self.assert_refused('unsupported_index_position', ['F7Q9'], source=load('one'),
                            index_position=2)
        self.assert_refused('unsupported_index_position', ['F7Q9'], source=load('empty'),
                            index_position=1)
        self.assert_refused('unsupported_index_position', ['F7Q9'], source=load('one'),
                            index_position=-1)

    def test_nonempty_table_requires_an_explicit_index_assertion(self):
        self.assert_refused('index_position_required', ['F7Q9'], source=load('one'))

    def test_non_filer_container(self):
        calendar = (FIXTURES.parent / 'calendar' / 'e02-86box-historical-match.cln').read_bytes()
        self.assert_refused('unsupported_schema', ['X'], source=calendar)

    def test_unmeasured_index_states_are_refused(self):
        """Key routing and multiple populated groups are refused before writing."""
        from dataclasses import replace

        snapshot = filer.parse_bytes(load('one'))
        table = snapshot.table('DATA')
        groups = list(table.index_groups)
        groups[1] = replace(groups[1], entries=groups[0].entries)
        for label, broken in (
                ('routed', replace(table, index_groups=tuple(
                    [replace(groups[0], routing_key=b'Z' * 9 + b'\x00')] + groups[1:]))),
                ('two groups', replace(table, index_groups=tuple(groups)))):
            with self.subTest(label):
                changed = replace(snapshot, tables=tuple(
                    broken if other.name == 'DATA' else other for other in snapshot.tables))
                with self.assertRaises(filer_writer.FilerWriteError) as caught:
                    filer_writer._check_profile(changed)
                self.assertEqual(caught.exception.code, 'unsupported_index_state')

    def test_inconsistent_next_id_token_is_refused(self):
        source = bytearray(load('one'))
        table = filer.parse_bytes(bytes(source)).table('DATA')
        at = table.token_offset(6)
        source[at:at + 5] = b'00019'
        self.assert_refused('unsupported_counters', ['F7Q9'], source=bytes(source),
                            index_position=1)

    def test_index_capacity_refusal_stops_before_an_uneven_profile(self):
        source, code = load('empty'), None
        for number in range(300):
            try:
                written = filer_writer.append_record(
                    source, [f'R{number:03d}'], index_position=filer.parse_bytes(source).table(
                        'DATA').record_count)
            except filer_writer.FilerWriteError as error:
                code = error.code
                break
            source = written
        self.assertEqual(code, 'index_group_full')
        self.assertEqual(filer.parse_bytes(source).table('DATA').record_count, 41)

    def test_data_page_capacity_refusal(self):
        source, code = load('empty'), None
        for number in range(60):
            try:
                written = filer_writer.append_record(
                    source, [f'{number:03d}' + 'X' * 19], index_position=filer.parse_bytes(
                        source).table('DATA').record_count)
            except filer_writer.FilerWriteError as error:
                code = error.code
                break
            source = written
        self.assertEqual(code, 'data_page_full')


class FilerFixtureRegressionTest(unittest.TestCase):
    """Every committed Filer fixture is classified, never silently accepted."""

    #: The only committed application-generated Filer specimen the default
    #: profile refuses, by name.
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
