"""Exercise the bounded Worksheet writer and its refusals.

The writer reproduces the measured empty and label profiles byte for byte.
Numbers and multiple cells are checked for exact structural semantics, because
native dummy records carry allocator residue that is not part of the format.
Every refusal is a condition the measured corpus never produced.
"""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from deskmate_formats import worksheet, worksheet_writer as writer


FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures/application-generated/worksheet'
TOOL = FIXTURES / 'tool-generated'


def raw(name):
    return (FIXTURES / (name + '.wks')).read_bytes()


def populated(data):
    return {(c.row, c.column): c for c in worksheet.parse_bytes(data).cells if not c.dummy}


def summary(data):
    return {(row, column): (cell.category, cell.text, cell.numeric_value)
            for (row, column), cell in populated(data).items()}


class WriterProfileTest(unittest.TestCase):
    def test_empty_sheet_is_byte_identical_to_the_native_empty_save(self):
        self.assertEqual(writer.build([]), raw('w00'))
        self.assertEqual(writer.build(), raw('w00'))
        sheet = worksheet.parse_bytes(writer.build())
        self.assertEqual((sheet.extreme_row, sheet.extreme_column), (0, 0))
        self.assertEqual([t.count for t in sheet.toplists], [1] * 5)

    def test_single_label_is_byte_identical_to_the_native_label_save(self):
        built = writer.build([writer.LabelCell(1, 1, 'ALPHA7')])
        self.assertEqual(built, raw('w01'))
        for name, text in (('w12', 'BETA77'), ('w13', 'ALPHA7LONG')):
            self.assertEqual(writer.build([writer.LabelCell(1, 1, text)]), raw(name))

    def test_number_semantics_match_every_native_numeric_control(self):
        cases = {'w02': [123.0], 'w03': [12.5], 'w04': [-7.0],
                 'wnum': [0.0, 1.0, 123456789.0]}
        for name, values in cases.items():
            cells = [writer.NumberCell(1, index + 1, value) for index, value in enumerate(values)]
            built = writer.build(cells)
            self.assertEqual(summary(built), summary(raw(name)), name)
            self.assertEqual(built[122:125], raw(name)[122:125], name)

    def test_multiple_positions_mixed_categories_and_a_sparse_boundary(self):
        cells = [writer.NumberCell(1, 1, 2.0), writer.NumberCell(1, 2, 3.0),
                 writer.LabelCell(3, 2, 'MIX7'), writer.LabelCell(5, 4, 'FNORD')]
        built = writer.build(cells)
        self.assertEqual(summary(built), {
            (1, 1): ('number', '2.00', 2.0), (1, 2): ('number', '3.00', 3.0),
            (3, 2): ('label', 'MIX7', None), (5, 4): ('label', 'FNORD', None)})
        sheet = worksheet.parse_bytes(built)
        self.assertEqual((sheet.extreme_row, sheet.extreme_column), (5, 4))

        boundary = writer.build([writer.NumberCell(99, 99, 42.0)])
        parsed = worksheet.parse_bytes(boundary)
        self.assertEqual((parsed.extreme_row, parsed.extreme_column), (99, 99))
        self.assertEqual(summary(boundary), {(99, 99): ('number', '42.00', 42.0)})

    def test_order_is_canonical_in_each_list(self):
        cells = [writer.NumberCell(2, 2, 1.0), writer.LabelCell(4, 1, 'B'),
                 writer.NumberCell(1, 2, 2.0), writer.LabelCell(1, 1, 'A')]
        built = writer.build(cells)
        labels = [c for c in worksheet.parse_bytes(built).cells
                  if c.category == 'label' and not c.dummy]
        numbers = [c for c in worksheet.parse_bytes(built).cells
                   if c.category == 'number' and not c.dummy]
        self.assertEqual([(c.column, c.row) for c in labels], [(1, 1), (1, 4)])
        self.assertEqual([(c.column, c.row) for c in numbers], [(2, 1), (2, 2)])
        # Reversing the input must not change a single output byte.
        self.assertEqual(writer.build(list(reversed(cells))), built)

    def test_written_files_parse_with_the_measured_pointer_rebasing(self):
        built = writer.build([writer.NumberCell(7, 3, -1.5), writer.LabelCell(2, 9, 'POINTER')])
        self.assertEqual(writer.check_pointers(built), writer.POINTER_BASE)
        sheet = worksheet.parse_bytes(built, expect_pointer_base=writer.POINTER_BASE)
        self.assertEqual(len(sheet.toplists), 5)
        self.assertEqual(sheet.pad_size, len(built) - 22)

    def test_tool_generated_fixtures_are_reproducible(self):
        cases = {
            'fr06c3.wks': [writer.NumberCell(1, 1, 123.0)],
            'fr06c4.wks': [writer.NumberCell(1, 1, 2.0), writer.NumberCell(1, 2, 3.0),
                           writer.LabelCell(3, 2, 'MIX7'), writer.LabelCell(5, 4, 'FNORD')],
            'fr06c5.wks': [writer.NumberCell(99, 99, 42.0)],
        }
        for name, cells in cases.items():
            path = TOOL / name
            with self.subTest(name=name):
                committed = path.read_bytes()
                self.assertEqual(writer.build(cells), committed)
                self.assertEqual(sha256(committed).hexdigest(),
                                 sha256(writer.build(cells)).hexdigest())


class WriterCapacityTest(unittest.TestCase):
    def test_an_oversized_pool_is_refused_as_a_write_error(self):
        cells = [writer.LabelCell(row, column, 'Y' * 250)
                 for column in range(1, 21) for row in range(1, 21)][:300]
        with self.assertRaises(writer.WorksheetWriteError) as raised:
            writer.build(cells)
        self.assertIn('pad-size limit', str(raised.exception))

    def test_a_list_that_exceeds_the_16_bit_pointer_range_is_refused(self):
        # Inside the pad-size limit but past the addressable pointer window.
        cells = [writer.LabelCell(row, column, 'A')
                 for column in range(1, 100) for row in range(1, 100)][:6500]
        with self.assertRaises(writer.WorksheetWriteError) as raised:
            writer.build(cells)
        self.assertIn('pointer range', str(raised.exception))

    @staticmethod
    def _labels(count):
        return [writer.LabelCell(row, column, 'A')
                for column in range(1, 100) for row in range(1, 100)][:count]

    def test_the_0x10000_end_pointer_boundary_is_refused(self):
        # 6,050 one-byte labels plus two numbers put the last end pointer at
        # exactly 65536, which the 16-bit pack cannot encode.
        cells = self._labels(6050) + [writer.NumberCell(99, 99, 1.0),
                                      writer.NumberCell(98, 99, 2.0)]
        with self.assertRaises(writer.WorksheetWriteError) as raised:
            writer.build(cells)
        self.assertIn('pointer range', str(raised.exception))
        self.assertIn('65536', str(raised.exception))

    def test_the_adjacent_representable_end_pointer_builds(self):
        cells = self._labels(6049) + [writer.NumberCell(99, 99, 1.0),
                                      writer.NumberCell(98, 99, 2.0)]
        data = writer.build(cells)
        sheet = worksheet.parse_bytes(data)
        self.assertEqual(sheet.toplists[-1].end_pointer, 65_530)
        self.assertLessEqual(sheet.toplists[-1].end_pointer, 0xFFFF)
        self.assertEqual(writer.check_pointers(data), writer.POINTER_BASE)

    def test_refusal_happens_before_anything_is_written(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'refused.wks'
            with self.assertRaises(writer.WorksheetWriteError):
                writer.write_new(path, [writer.NumberCell(1, 1, 10 ** 400)])
            self.assertFalse(path.exists())

    def test_a_large_but_representable_sheet_still_builds(self):
        cells = [writer.LabelCell(row, column, 'Q' * 40)
                 for column in range(1, 21) for row in range(1, 41)][:800]
        data = writer.build(cells)
        self.assertLessEqual(len(data), writer.MAX_FILE_SIZE)
        sheet = worksheet.parse_bytes(data, expect_pointer_base=writer.POINTER_BASE)
        self.assertEqual(len([c for c in sheet.cells if not c.dummy]), 800)
        self.assertEqual(writer.check_pointers(data), writer.POINTER_BASE)


class PointerHelperTest(unittest.TestCase):
    def test_check_pointers_rejects_a_corrupted_end_pointer(self):
        built = writer.build([writer.LabelCell(1, 1, 'ALPHA7')])
        for index in range(5):
            corrupted = bytearray(built)
            at = 126 + index * 10 + 2
            corrupted[at:at + 2] = (int.from_bytes(corrupted[at:at + 2], 'little') + 2).to_bytes(2, 'little')
            with self.subTest(list=index), self.assertRaises(worksheet.WorksheetFormatError):
                writer.check_pointers(bytes(corrupted))

    def test_check_pointers_rejects_a_wrapped_end_pointer(self):
        built = bytearray(writer.build([writer.NumberCell(1, 1, 1.0)]))
        at = 126 + 10
        start = int.from_bytes(built[at:at + 2], 'little')
        built[at + 2:at + 4] = ((start - 100) & 0xFFFF).to_bytes(2, 'little')
        with self.assertRaises(worksheet.WorksheetFormatError):
            writer.check_pointers(bytes(built))

    def test_check_pointers_rejects_a_corrupted_start_pointer(self):
        built = writer.build([writer.NumberCell(2, 3, 12.5)])
        corrupted = bytearray(built)
        corrupted[126:128] = (int.from_bytes(corrupted[126:128], 'little') + 4).to_bytes(2, 'little')
        with self.assertRaises(worksheet.WorksheetFormatError):
            writer.check_pointers(bytes(corrupted))

    def test_check_pointers_rejects_a_mismatched_record_size(self):
        built = writer.build([writer.LabelCell(1, 1, 'ALPHA7')])
        corrupted = bytearray(built)
        corrupted[130:132] = (8).to_bytes(2, 'little')
        with self.assertRaises(worksheet.WorksheetFormatError):
            writer.check_pointers(bytes(corrupted))

    def test_check_pointers_accepts_every_native_specimen(self):
        for path in sorted(FIXTURES.glob('*.wks')):
            with self.subTest(name=path.name):
                self.assertEqual(writer.check_pointers(path.read_bytes()), writer.POINTER_BASE)


class WriterRefusalTest(unittest.TestCase):
    def test_unsupported_cell_types_are_refused(self):
        class FormulaCell:
            row, column = 1, 1

        class InputCell:
            row, column = 1, 1

        class TextBlockCell:
            row, column = 1, 1

        for cell in (FormulaCell(), InputCell(), TextBlockCell()):
            with self.subTest(cell=type(cell).__name__), \
                    self.assertRaises(writer.WorksheetWriteError):
                writer.build([cell])

    def test_out_of_range_and_duplicate_coordinates_are_refused(self):
        for cell in (writer.LabelCell(0, 1, 'A'), writer.LabelCell(1, 0, 'A'),
                     writer.LabelCell(100, 1, 'A'), writer.LabelCell(1, 100, 'A'),
                     writer.LabelCell(-1, 1, 'A'), writer.NumberCell(1, 256, 1.0)):
            with self.subTest(cell=cell), self.assertRaises(writer.WorksheetWriteError):
                writer.build([cell])
        with self.assertRaises(writer.WorksheetWriteError):
            writer.build([writer.LabelCell(2, 3, 'A'), writer.NumberCell(2, 3, 1.0)])

    def test_unrepresentable_labels_are_refused(self):
        for text in ('', 'a\x00b', 'line\rbreak', 'tab\there', '\u2603'):
            with self.subTest(text=repr(text)), self.assertRaises(writer.WorksheetWriteError):
                writer.build([writer.LabelCell(1, 1, text)])
        with self.assertRaises(writer.WorksheetWriteError):
            writer.build([writer.LabelCell(1, 1, 'A' * 256)])

    def test_non_finite_and_mistyped_numbers_are_refused(self):
        for value in (float('nan'), float('inf'), float('-inf'), '123', True, None):
            with self.subTest(value=value), self.assertRaises(writer.WorksheetWriteError):
                writer.build([writer.NumberCell(1, 1, value)])

    def test_unsupported_objects_are_refused_without_incidental_errors(self):
        for value in (42, None, 'label', b'X', object()):
            with self.subTest(value=type(value).__name__), \
                    self.assertRaises(writer.WorksheetWriteError):
                writer.build([value])
        with self.assertRaises(writer.WorksheetWriteError):
            writer.build(42)

    def test_oversized_integer_conversion_is_refused(self):
        with self.assertRaises(writer.WorksheetWriteError):
            writer.build([writer.NumberCell(1, 1, 10 ** 400)])

    def test_invalid_or_unresolved_pointer_relationships_are_refused(self):
        built = bytearray(writer.build([writer.LabelCell(1, 1, 'ALPHA7')]))
        for offset in (126, 136, 146, 156, 166):
            broken = bytearray(built)
            broken[offset] ^= 0x01
            with self.subTest(offset=offset), self.assertRaises(worksheet.WorksheetFormatError):
                worksheet.parse_bytes(broken, expect_pointer_base=writer.POINTER_BASE)
        for offset, word in ((128, 0), (128, 0x72)):
            broken = bytearray(built)
            broken[offset:offset + 2] = word.to_bytes(2, 'little')
            with self.assertRaises(worksheet.WorksheetFormatError):
                worksheet.parse_bytes(broken, expect_pointer_base=writer.POINTER_BASE)
        with self.assertRaises(worksheet.WorksheetFormatError):
            worksheet.parse_bytes(built, expect_pointer_base=0x6CE0)

    def test_malformed_serialized_structures_are_refused(self):
        built = writer.build([writer.NumberCell(2, 2, 12.5), writer.LabelCell(1, 3, 'TEXT')])
        for offset in (0, 22, 122, 124, 176):
            broken = bytearray(built)
            broken[offset] = 0xFF
            with self.subTest(offset=offset), self.assertRaises(worksheet.WorksheetFormatError):
                worksheet.parse_bytes(broken)
        for limit in (0, 22, 175, len(built) - 1):
            with self.subTest(limit=limit), self.assertRaises(worksheet.WorksheetFormatError):
                worksheet.parse_bytes(built[:limit])

    def test_write_new_refuses_to_emit_an_unreadable_file(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'one.wks'
            data = writer.write_new(path, [writer.LabelCell(1, 1, 'ALPHA7')])
            self.assertEqual(path.read_bytes(), data)
            self.assertEqual(data, raw('w01'))


class CorpusRegressionTest(unittest.TestCase):
    def test_every_native_specimen_still_parses_and_rebases(self):
        paths = sorted(FIXTURES.glob('*.wks'))
        self.assertEqual(len(paths), 44)
        for path in paths:
            with self.subTest(name=path.name):
                data = path.read_bytes()
                sheet = worksheet.parse_bytes(data, expect_pointer_base=writer.POINTER_BASE)
                self.assertEqual(sheet.size, len(data))
                self.assertEqual(sheet.sha256, sha256(data).hexdigest())
                self.assertEqual(sheet.pad_size, len(data) - 22)
                self.assertEqual(writer.check_pointers(data), writer.POINTER_BASE)

    def test_unknown_source_profile_is_refused(self):
        data = bytearray(raw('w01'))
        data[0] = 0x0F
        with self.assertRaises(worksheet.WorksheetFormatError):
            worksheet.parse_bytes(bytes(data))


if __name__ == '__main__':
    unittest.main()
