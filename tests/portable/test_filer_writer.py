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
        """Inside a full group only the append position is measured (FR-01C)."""
        source = load('empty')
        for number in range(41):
            source = filer_writer.append_record(
                source, [f'R{number:03d}'], index_position=number)
        self.assertEqual(filer.parse_bytes(source).table('DATA').record_count, 41)
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            filer_writer.append_record(source, ['ZZZ'], index_position=0)
        self.assertEqual(caught.exception.code, 'unsupported_index_position')
        # The measured rebuild opens the next group for an append at the end.
        grown = filer_writer.append_record(source, ['ZZZ'], index_position=41)
        table = filer.parse_bytes(grown).table('DATA')
        self.assertEqual([len(group.entries) for group in table.index_groups],
                         [41, 1, 0, 0])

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

    def test_dbcols_with_too_few_schema_fields_is_refused_before_indexing(self):
        """A DBCOLS descriptor must declare all five fields the reader indexes.

        The descriptor token is shortened to four columns. The reader must raise
        its named refusal before it reads name, owner, position, width and kind,
        not raise IndexError or fall through to an incidental row mismatch.
        """
        source = bytearray(load('empty'))
        at = source.index(b'T\x01DBCOLS\x01')
        token = source.index(b'\x0106\x01', at) + 1
        self.assertEqual(source[token:token + 2], b'06')
        source[token:token + 2] = b'04'
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            filer_writer.append_record(bytes(source), ['F7Q9'])
        self.assertEqual(caught.exception.code, 'unsupported_schema')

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
        """A finite route and a short non-last group are refused before writing.

        The measured profile keeps every routing key at the sentinel and fills
        every group but the last to its 41-slot capacity; a file that does
        either differently is a state this writer has not reproduced.
        """
        routed = bytearray(load('one'))
        routed[0x1C00:0x1C0A] = b'Z' * 9 + b'\x00'
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            filer_writer.append_record(bytes(routed), ['ZZZ'], index_position=1)
        self.assertEqual(caught.exception.code, 'unsupported_index_state')

        source = load('empty')
        for number in range(42):
            source = filer_writer.append_record(
                source, [f'R{number:03d}'], index_position=number)
        uneven = bytearray(source)
        group0, group1 = 0x1C28, 0x1C28 + 246
        uneven[group1 + 6:group1 + 12] = uneven[group0 + 6 * 40:group0 + 6 * 41]
        uneven[group0 + 6 * 40:group0 + 6 * 41] = bytes(6)
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            filer_writer.append_record(bytes(uneven), ['ZZZ'], index_position=42)
        self.assertEqual(caught.exception.code, 'unsupported_index_state')

    def test_inconsistent_next_id_token_is_refused(self):
        source = bytearray(load('one'))
        table = filer.parse_bytes(bytes(source)).table('DATA')
        at = table.token_offset(6)
        source[at:at + 5] = b'00019'
        self.assert_refused('unsupported_counters', ['F7Q9'], source=bytes(source),
                            index_position=1)

    def test_growth_reaches_the_measured_page_boundaries(self):
        """41-slot groups, then a second DATA page, then a second index page.

        FR-01C measured 41 and 42 tuples in one and two groups, 127 rows on the
        first DATA page, and 164 on one index page against 165 on two.
        """
        source, marks = load('empty'), {}
        for number in range(165):
            source = filer_writer.append_record(
                source, [f'R{number:03d}'], index_position=number)
            if number + 1 in (41, 42, 127, 128, 164, 165):
                marks[number + 1] = filer_writer._profile(source)
        self.assertEqual([len(group['entries']) for group in marks[41]['groups']],
                         [41, 0, 0, 0])
        self.assertEqual([len(group['entries']) for group in marks[42]['groups']],
                         [41, 1, 0, 0])
        self.assertEqual(len(marks[127]['data_pages']), 1)
        self.assertEqual(len(marks[128]['data_pages']), 2)
        self.assertEqual(len(marks[164]['index_pages']), 1)
        self.assertEqual(len(marks[165]['index_pages']), 2)
        self.assertEqual(marks[165]['data_pages'], [6, 8])
        self.assertEqual(marks[165]['index_pages'], [7, 9])
        self.assertEqual(len(source), 10240)
        self.assertEqual(database.page_link(source, 10), 0xFFF)

    def test_record_identifiers_cross_to_the_second_block_at_272(self):
        """FR-01G: the 241st native record is ID 0x0110 (272), token 273.

        IDs 16-255 fill the first block; the low sixteen identifiers of the
        next 256-ID block are skipped. The 240-record candidate token 272 and
        the native 241st record at 272 were measured on 2026-12-27.
        """
        self.assertEqual(
            [filer_writer.record_id_for_ordinal(n)
             for n in (0, 238, 239, 240, 241, 478, 479, 480)],
            [16, 254, 255, 272, 273, 510, 511, 528])
        source = load('empty')
        for number in range(240):
            source = filer_writer.append_record(
                source, [f'{number:03d}'], index_position=number)
        table = filer.parse_bytes(source).table('DATA')
        self.assertEqual((table.record_count, table.next_id_candidate), (240, 272))
        grown = filer_writer.append_record(source, ['ZZZ'], index_position=240)
        table = filer.parse_bytes(grown).table('DATA')
        self.assertEqual(table.record_count, 241)
        self.assertEqual(table.next_id_candidate, 273)
        self.assertEqual(table.rows[239].record_id, 255)
        self.assertEqual(table.rows[240].record_id, 272)
        self.assertEqual(table.rows[239].raw[:2], b'\x80\xff')
        self.assertEqual(table.rows[240].raw[:2], b'\x81\x10')
        self.assertEqual(table.entries[-1].record_id, 272)
        self.assertEqual((table.entries[-1].page, table.entries[-1].record_id),
                         (8, 272))
        self.assertEqual(table.rows[240].offset, 0x2292)
        self.assertEqual(table.index_groups[-1].routing_key, database.INDEX_SENTINEL)
        for ordinal in (0, 239, 240, 479, 480):
            ident = filer_writer.record_id_for_ordinal(ordinal)
            with self.subTest(ordinal=ordinal, ident=ident):
                _, encoded = filer_writer.encode_row(ident, [b'K'], filer_writer._profile(source)['columns'])
                self.assertEqual(len(encoded), 1)
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            filer_writer.encode_row(0x8000, [b'K'], filer_writer._profile(source)['columns'])
        self.assertEqual(caught.exception.code, 'unsupported_record_id')
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            filer_writer.record_id_for_ordinal(-1)
        self.assertEqual(caught.exception.code, 'unsupported_record_id')

    def test_extended_identifier_framing_and_source_consistency(self):
        source = (FIXTURES / 'qrecord-native-add241-241-20261227.fil').read_bytes()
        columns = filer_writer._profile(source)['columns']
        for ident, header in ((0x00FF, b'\x80\xff'), (0x0100, b'\x81\x00'),
                              (0x0110, b'\x81\x10'), (0x7FFF, b'\xff\xff')):
            with self.subTest(ident=ident):
                row, _ = filer_writer.encode_row(ident, ['K'], columns)
                self.assertEqual(row[:2], header)
        self.assertEqual(filer_writer.record_id_for_ordinal(30719), 0x7FFF)
        self.assertEqual(filer_writer.record_id_for_ordinal(30720), 0x8010)
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            filer_writer.encode_row(0x8010, ['K'], columns)
        self.assertEqual(caught.exception.code, 'unsupported_record_id')
        table = filer.parse_bytes(source).table('DATA')
        extended = table.entries[-1]
        truncated = bytearray(source)
        truncated[extended.address:extended.address + 6] = bytes((0x81, 0x01, 0x02, 0x03, 0, 0))
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            filer_writer.append_record(bytes(truncated), ['ZZZ'], index_position=241)
        self.assertEqual(caught.exception.code, 'unsupported_data_stream')
        disagreement = bytearray(source)
        disagreement[extended.index_offset + 4:extended.index_offset + 6] = (273).to_bytes(2, 'little')
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            filer_writer.append_record(bytes(disagreement), ['ZZZ'], index_position=241)
        self.assertEqual(caught.exception.code, 'unsupported_index_state')
        wide = bytearray(source)
        wide[extended.index_offset + 4:extended.index_offset + 6] = (0x8000).to_bytes(2, 'little')
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            filer_writer.append_record(bytes(wide), ['ZZZ'], index_position=241)
        self.assertEqual(caught.exception.code, 'unsupported_index_state')
        self.assertEqual((filer_writer.MAX_RECORD_ID, len(range(16, 32768)), 128 * 240),
                         (0x7FFF, 32752, 30720))

    def test_writer_identifier_boundaries_and_retired_row_refusals(self):
        """Live framing is 16-32767, allocator emission is narrower, no tombstones."""
        source = (FIXTURES / 'qrecord-native-add241-241-20261227.fil').read_bytes()
        columns = filer_writer._profile(source)['columns']
        for bad in (15, -1, 0x8000, True, 16.0):
            with self.subTest(record_id=bad):
                with self.assertRaises(filer_writer.FilerWriteError) as caught:
                    filer_writer.encode_row(bad, ['K'], columns)
                self.assertEqual(caught.exception.code, 'unsupported_record_id')
        self.assertEqual(filer_writer.encode_row(16, ['K'], columns)[0][:2], b'\x80\x10')
        self.assertEqual(filer_writer.encode_row(0x7FFF, ['K'], columns)[0][:2], b'\xff\xff')
        # Structurally valid live IDs outside the measured allocator sequence are
        # accepted by the reader but refused as writer sources.
        table = filer.parse_bytes(source).table('DATA')
        row, entry = table.rows[-1], table.entries[-1]
        for ident in (256, 0x7FFF):
            with self.subTest(allocator_gap=ident):
                structural = bytearray(source)
                structural[row.offset:row.offset + 2] = (0x8000 | ident).to_bytes(2, 'big')
                structural[entry.index_offset + 4:entry.index_offset + 6] = ident.to_bytes(
                    2, 'little')
                self.assertEqual(
                    filer.parse_bytes(bytes(structural)).table('DATA').rows[-1].record_id,
                    ident)
                with self.assertRaises(filer_writer.FilerWriteError) as caught:
                    filer_writer.append_record(bytes(structural), ['ZZZ'], index_position=241)
                self.assertEqual(caught.exception.code, 'unsupported_record_ordinals')
        # A native save with a 0x44 retired row is refused; the writer never
        # emits a tombstone and has no extended retired-row encoding.
        retired = (FIXTURES / 'qrecord-native-del-first-239-20261227.fil').read_bytes()
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            filer_writer.append_record(retired, ['ZZZ'], index_position=239)
        self.assertEqual(caught.exception.code, 'unsupported_layout')

    def test_writer_reproduces_the_native_241st_record_save_exactly(self):
        source = (FIXTURES / 'qrecord-native-id255-240-20261217.fil').read_bytes()
        grown = filer_writer.append_record(source, ['X01'], index_position=240)
        native = (FIXTURES / 'qrecord-native-add241-241-20261227.fil').read_bytes()
        self.assertEqual(grown, native)
        table = filer.parse_bytes(grown).table('DATA')
        self.assertEqual(table.next_id_candidate, 273)
        self.assertEqual(table.rows[-1].record_id, 272)
        self.assertEqual(table.rows[-1].fields, (b'X01',))

    def test_writer_spans_index_and_data_pages_through_the_second_id_block(self):
        source = load('empty')
        for number in range(480):
            source = filer_writer.append_record(
                source, [f'W{number:03d}'], index_position=number)
        table = filer.parse_bytes(source).table('DATA')
        self.assertEqual(table.record_count, 480)
        self.assertEqual(table.next_id_candidate, 528)
        self.assertEqual(table.rows[239].record_id, 255)
        self.assertEqual(table.rows[240].record_id, 272)
        self.assertEqual(table.rows[-1].record_id, 511)
        self.assertEqual(table.data_pages, (6, 8, 10, 12))
        self.assertEqual(table.index_pages, (7, 9, 11))
        self.assertEqual(tuple(len(g.entries) for g in table.index_groups),
                         (41,) * 11 + (29,))
        grown = filer_writer.append_record(source, ['W480'], index_position=480)
        table = filer.parse_bytes(grown).table('DATA')
        self.assertEqual(table.record_count, 481)
        self.assertEqual(table.next_id_candidate, 529)
        self.assertEqual(table.rows[-1].record_id, 528)
        self.assertEqual(table.rows[-1].raw[:2], b'\x82\x10')
        self.assertEqual(tuple(len(g.entries) for g in table.index_groups),
                         (41,) * 11 + (30,))


class FilerFixtureRegressionTest(unittest.TestCase):
    """Every committed Filer fixture is classified, never silently accepted."""

    #: The committed application-generated Filer specimens the Filer profile
    #: refuses, by name. The index defect is the malformed page chain. FR-01F
    #: accepted the bounded native stale directory residue on the explicit-sort
    #: clear specimen; malformed tails stay refused.
    REFUSED = {
        'qrecord-index-defect-20261127.fil': 'unsupported_layout',
    }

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

    def test_only_the_bounded_native_stale_tail_shape_is_accepted(self):
        """Native shorter descriptors leave a bounded residue; other tails fail.

        The Filer profile accepts the measured native residues (02 03, or prior
        decimal ordinal tokens ending 01 02 03). The default shared profile
        stays strict, and arbitrary nonzero tails remain refused.
        """
        clear = bytearray((FIXTURES / 'qrecord-explicit-sort-clear-42-20261215.fil').read_bytes())
        self.assertTrue(filer.parse_bytes(bytes(clear)))
        with self.assertRaises(database.DatabaseError) as caught:
            database.parse_bytes(bytes(clear), allow_retired=True, allow_legacy_filer_schema=True)
        self.assertEqual(caught.exception.code, 'unsupported_layout')
        bad = bytearray(clear)
        bad[0x46B:0x46D] = b'X\x03'
        with self.assertRaises(database.DatabaseError) as caught:
            filer.parse_bytes(bytes(bad))
        self.assertEqual(caught.exception.code, 'unsupported_layout')
