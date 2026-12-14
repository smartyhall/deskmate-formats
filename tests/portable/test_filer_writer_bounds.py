"""Bounded source validation and independent verification controls for the writer.

Independent review of PR #291 found that the writer accepted source states no
native save produced: a tuple parked in a later group while an earlier one was
empty, a tuple that named a page outside the DATA chain or an offset past its
page, a missing or moved extent marker, a duplicated table descriptor, and a
directory token that was not the measured fixed width. It also found that the
appended-page check compared the output with itself.

These controls mutate one valid fixture or writer output in one way each and
assert the specific named refusal. Two further controls corrupt the expected
values handed to ``_verify`` and show that the combined check is not
tautological: the same call passes with the planned values and fails with a
deranged appended page or chain word.
"""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import unittest

from deskmate_formats import database, filer_writer

FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures/application-generated/filer'
PAGE = database.PAGE_SIZE
GROUP_0 = 0x1C28
GROUP_BYTES = database.INDEX_GROUP_BYTES


def fixture(name):
    return (FIXTURES / f'qrecord-{name}.fil').read_bytes()


def set_link(data, page, value):
    """Write one packed-12 header link word, preserving its neighbour half."""
    at = 0x20 + page + page // 2
    word = int.from_bytes(data[at:at + 2], 'big')
    if page % 2:
        word = (word & 0xF000) | (value & 0xFFF)
    else:
        word = (word & 0x000F) | ((value & 0xFFF) << 4)
    data[at:at + 2] = word.to_bytes(2, 'big')


def descriptors(data):
    """The directory descriptors as (name, offset, tokens), read independently."""
    found, cursor = [], PAGE
    while data[cursor] != filer_writer.ROW_LIST_END:
        end = data.find(filer_writer.ROW_TERMINATOR, cursor, 2 * PAGE)
        tokens = tuple(data[cursor:end].split(b'\x01'))
        found.append((tokens[1].decode('ascii'), cursor, tokens))
        cursor = end + 2
    return found


def grow(total, *, width=4):
    """A writer-built table of `total` records, in the measured insertion order."""
    source = fixture('empty')
    for number in range(total):
        source = filer_writer.append_record(
            source, [f'R{number + 16:03d}'], index_position=number)
    return source


class NamedRefusalTest(unittest.TestCase):
    def refused(self, data, code, *, index_position=None):
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            filer_writer.append_record(bytes(data), ['ZZZ'], index_position=index_position)
        self.assertEqual(caught.exception.code, code, str(caught.exception))

    def test_a_populated_group_after_an_empty_one_is_refused(self):
        """The review's example: page 9's lone tuple moved out of group 0."""
        data = bytearray(fixture('native-page-165-20261214'))
        at = 9 * PAGE + database.INDEX_HEADER_SIZE
        moved = bytes(data[at:at + 6])
        data[at:at + 6] = bytes(6)
        data[at + 2 * GROUP_BYTES:at + 2 * GROUP_BYTES + 6] = moved
        self.refused(data, 'noncontiguous_index_groups', index_position=165)

    def test_a_short_group_before_the_last_is_refused(self):
        data = bytearray(grow(42))
        last = bytes(data[GROUP_0 + 40 * 6:GROUP_0 + 41 * 6])
        data[GROUP_0 + 40 * 6:GROUP_0 + 41 * 6] = bytes(6)
        data[GROUP_0 + GROUP_BYTES + 6:GROUP_0 + GROUP_BYTES + 12] = last
        self.refused(data, 'unsupported_index_state', index_position=42)

    def test_a_tuple_must_name_a_page_in_the_data_chain(self):
        data = bytearray(fixture('native-page-165-20261214'))
        data[GROUP_0:GROUP_0 + 2] = (1).to_bytes(2, 'little')
        self.refused(data, 'invalid_index_target', index_position=165)

    def test_a_tuple_offset_must_stay_inside_its_page(self):
        data = bytearray(fixture('native-page-165-20261214'))
        data[GROUP_0 + 2:GROUP_0 + 4] = (0x0400).to_bytes(2, 'little')
        self.refused(data, 'invalid_index_target', index_position=165)

    def test_a_tuple_must_name_the_start_of_a_row(self):
        data = bytearray(fixture('native-page-165-20261214'))
        data[GROUP_0:GROUP_0 + 2] = (6).to_bytes(2, 'little')
        data[GROUP_0 + 2:GROUP_0 + 4] = (0x11).to_bytes(2, 'little')
        self.refused(data, 'invalid_index_target', index_position=165)

    def test_a_tuple_identifier_must_match_its_row(self):
        data = bytearray(fixture('native-page-165-20261214'))
        data[GROUP_0 + 4:GROUP_0 + 6] = (0x99).to_bytes(2, 'little')
        self.refused(data, 'unsupported_index_state', index_position=165)

    def test_the_extent_marker_must_name_the_file_end(self):
        missing = bytearray(fixture('native-page-165-20261214'))
        set_link(missing, 10, 0)
        self.refused(missing, 'invalid_extent_marker', index_position=165)

        # Header words 0 and 1 are not inside any page chain, so a marker moved
        # there tests the extent rule rather than the chain reader.
        moved = bytearray(fixture('native-page-165-20261214'))
        set_link(moved, 10, filer_writer.END_OF_CHAIN)
        set_link(moved, 0, filer_writer.EXTENT_MARKER)
        self.refused(moved, 'invalid_extent_marker', index_position=165)

        duplicated = bytearray(fixture('native-page-165-20261214'))
        set_link(duplicated, 0, filer_writer.EXTENT_MARKER)
        self.refused(duplicated, 'invalid_extent_marker', index_position=165)

        free = bytearray(fixture('native-page-165-20261214'))
        set_link(free, 0, 0xFFE)
        self.refused(free, 'invalid_extent_marker', index_position=165)

    def test_a_measured_table_may_be_declared_only_once(self):
        data = bytearray(fixture('one'))
        name, start, tokens = descriptors(data)[0]
        self.assertEqual(name, 'DBCOLS')
        first = bytes(data[start:data.find(filer_writer.ROW_TERMINATOR, start,
                                           2 * PAGE) + 2])
        marker = data.find(bytes([filer_writer.ROW_LIST_END]), PAGE, 2 * PAGE)
        self.assertGreater(marker, start)
        data[marker:marker + 1 + len(first)] = first + bytes([filer_writer.ROW_LIST_END])
        self.refused(data, 'duplicate_table_descriptor', index_position=1)

    def test_directory_tokens_keep_their_five_digit_width(self):
        data = bytearray(fixture('native-page-165-20261214'))
        table = next(item for item in descriptors(data) if item[0] == 'DATA')
        at = table[1] + sum(len(token) + 1 for token in table[2][:4])
        self.assertEqual(bytes(data[at:at + 5]), b'00165')
        for replacement in (b' 0165', b'0016\x00', b'0016 '):
            with self.subTest(token=replacement):
                changed = bytearray(data)
                changed[at:at + 5] = replacement
                self.refused(changed, 'invalid_metadata_width', index_position=165)


class ChainGrowthTest(unittest.TestCase):
    """Both chains grow at their measured boundaries and nowhere else."""

    def test_data_chain_grows_on_the_129th_row(self):
        source = grow(127)
        self.assertEqual(filer_writer._profile(source)['data_pages'], [6])
        grown = filer_writer.append_record(source, ['R143'], index_position=127)
        profile = filer_writer._profile(grown)
        self.assertEqual(profile['data_pages'], [6, 8])
        self.assertEqual(profile['index_pages'], [7])
        self.assertEqual(database.page_link(grown, 6), 8)
        self.assertEqual(database.page_link(grown, 8), filer_writer.END_OF_CHAIN)
        self.assertEqual(database.page_link(grown, 9), filer_writer.EXTENT_MARKER)

    def test_index_chain_grows_on_the_165th_tuple(self):
        """The 164-record native save plus one record is the 165-record save."""
        source = fixture('native-page-164-20261214')
        grown = filer_writer.append_record(source, ['R179'], index_position=164)
        self.assertEqual(grown, fixture('native-page-165-20261214'))
        profile = filer_writer._profile(grown)
        self.assertEqual(profile['data_pages'], [6, 8])
        self.assertEqual(profile['index_pages'], [7, 9])
        self.assertEqual(database.page_link(grown, 7), 9)
        self.assertEqual(database.page_link(grown, 9), filer_writer.END_OF_CHAIN)
        self.assertEqual(database.page_link(grown, 10), filer_writer.EXTENT_MARKER)


class IndependentVerificationTest(unittest.TestCase):
    """`_verify` compares the output with planned values, not with itself."""

    def verify(self, *, expected_appended, expected_links):
        source = fixture('one')
        result = filer_writer.append_record(source, ['M9K2'], index_position=1)
        profile = filer_writer._profile(source)
        appended = {'pages': 0, 'index_pages': 0, 'data_pages': 0, 'spans': [],
                    'data_page': None, 'index_page': None}
        filer_writer._verify(
            source, result, profile=profile, row=b'\x80\x11M9K2\x01\x02',
            encoded=(b'M9K2',), record_id=17, data_page=6, row_offset=0x1808,
            tuple_offset=0x1C2E, shifted=0, index_position=1, appended=appended,
            expected_appended=expected_appended, expected_links=expected_links)

    def links(self):
        source = fixture('one')
        return {page: database.page_link(source, page)
                for page in range(len(source) // PAGE + 1)}

    def test_the_planned_values_pass(self):
        self.verify(expected_appended=b'', expected_links=self.links())

    def test_a_deranged_appended_page_fails(self):
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            self.verify(expected_appended=b'\x00', expected_links=self.links())
        self.assertEqual(caught.exception.code, 'writer_verification_failed')

    def test_a_deranged_appended_index_page_fails(self):
        """The multi-page plan is compared too, not only the no-growth path."""
        source = fixture('native-page-164-20261214')
        result = filer_writer.append_record(source, ['R179'], index_position=164)
        profile = filer_writer._profile(source)
        appended = {'pages': 1, 'index_pages': 1, 'data_pages': 0, 'spans': [],
                    'data_page': None, 'index_page': 9}
        links = {page: database.page_link(source, page) for page in range(9)}
        links[7] = 9
        links[9] = filer_writer.END_OF_CHAIN
        links[10] = filer_writer.EXTENT_MARKER
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            filer_writer._verify(
                source, result, profile=profile, row=b'\x80\xb4R179\x01\x02',
                encoded=(b'R179',), record_id=0xB4, data_page=8, row_offset=0x2128,
                tuple_offset=9 * PAGE + 40, shifted=0, index_position=164,
                appended=appended, expected_appended=b'', expected_links=links)
        self.assertEqual(caught.exception.code, 'writer_verification_failed')

    def test_a_deranged_chain_word_fails(self):
        links = self.links()
        links[3] = filer_writer.END_OF_CHAIN
        links[2] = 3
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            self.verify(expected_appended=b'', expected_links=links)
        self.assertEqual(caught.exception.code, 'writer_verification_failed')


class ReproductionStillHoldsTest(unittest.TestCase):
    """The hardening must not change the bytes the measured saves contain."""

    def test_the_committed_boundary_specimens_are_reproduced(self):
        for name, total, options in (
                ('native-group-21-20261214', 21, {}),
                ('native-group-42-20261214', 42, {}),
                ('native-group-42-desc-20261214', 42, {'order': 'descending'}),
                ('native-page-164-20261214', 164, {}),
                ('native-page-165-20261214', 165, {}),
                ('native-page-165-w6-20261214', 165, {'width': 6})):
            with self.subTest(name=name):
                self.assertEqual(self.build(total, **options), fixture(name))

    def build(self, total, *, order='ascending', width=4):
        keys = [f'R{number + 16:03d}' + ('AA' if width == 6 else '')
                for number in range(total - 1)]
        if order == 'descending':
            keys = keys[::-1]
        source = fixture('one')
        count = 1
        for value in keys:
            source = filer_writer.append_record(source, [value], index_position=count)
            count += 1
        return source


if __name__ == '__main__':
    unittest.main()
