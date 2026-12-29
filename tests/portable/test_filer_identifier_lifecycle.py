"""FR-01G native Filer identifier lifecycle, next-ID token and index maintenance.

Pins the committed FR-01G native saves, the 15-bit row header, the measured
allocator cursor, retired-row tombstones and publication metadata.
"""
import hashlib
import json
from pathlib import Path
import unittest

from deskmate_formats import database, filer, filer_writer

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated'
FILER = FIXTURES / 'filer'
EXAMPLE_FILER = ROOT / 'tests' / 'fixtures' / 'example-derived' / 'filer'


def manifest():
    return json.loads((FIXTURES / 'manifest.json').read_text(encoding='utf-8'))


def evidence():
    return json.loads((ROOT / 'docs' / 'evidence' /
                       'fr01g-identifier-lifecycle-20261227.json').read_text(encoding='utf-8'))


def table(name):
    return filer.parse_file(FILER / name).table('DATA')


class IdentifierExhaustionTest(unittest.TestCase):
    def test_native_241st_record_uses_the_second_identifier_block(self):
        data = (FILER / 'qrecord-native-add241-241-20261227.fil').read_bytes()
        snapshot = filer.parse_bytes(data)
        t = snapshot.table('DATA')
        self.assertEqual(t.record_count, 241)
        self.assertEqual(t.tokens, (b'T', b'DATA', b'6', b'01', b'00241', b'000', b'00273', b'7'))
        self.assertEqual(t.data_pages, (6, 8))
        self.assertEqual(t.index_pages, (7, 9))
        self.assertEqual(tuple(len(g.entries) for g in t.index_groups),
                         (41, 41, 41, 41, 41, 36, 0, 0))
        ids = sorted(row.record_id for row in t.rows)
        self.assertEqual(ids, list(range(16, 256)) + [272])
        self.assertEqual(t.rows[-1].record_id, 272)
        self.assertEqual(t.rows[-1].fields, (b'X01',))
        self.assertEqual(t.rows[-1].raw[:2], b'\x81\x10')
        self.assertEqual(t.rows[-1].offset, 0x237E)
        self.assertEqual(t.rows[239].record_id, 255)
        self.assertEqual(t.rows[239].raw[:2], b'\x80\xff')
        self.assertEqual(t.entries[-1].record_id, 272)
        self.assertEqual(t.entries[-1].page, 8)
        self.assertTrue(all(g.routing_key == database.INDEX_SENTINEL
                            for g in t.index_groups))
        self.assertEqual(filer_writer.append_record(
            (FILER / 'qrecord-native-id255-240-20261217.fil').read_bytes(),
            ['X01'], index_position=240), data)

    def test_239_record_candidate_reaches_token_272_at_the_240th_record(self):
        t = table('qrecord-native-total239-add1-240-20261227.fil')
        self.assertEqual(t.record_count, 240)
        self.assertEqual(t.tokens, (b'T', b'DATA', b'6', b'01', b'00240', b'000', b'00272', b'7'))
        self.assertEqual(sorted(row.record_id for row in t.rows),
                         list(range(16, 256)))
        self.assertEqual(t.rows[-1].record_id, 255)
        self.assertEqual(t.rows[-1].fields, (b'X01',))
        self.assertEqual(t.rows[-1].raw[:2], b'\x80\xff')
        self.assertEqual(tuple(len(g.entries) for g in t.index_groups),
                         (41, 41, 41, 41, 41, 35, 0, 0))

    def test_native_add_to_writer_480_candidate_reaches_id_528_and_token_529(self):
        data = (FILER / 'qrecord-native-writer480-add481-20261227.fil').read_bytes()
        t = filer.parse_bytes(data).table('DATA')
        self.assertEqual(t.record_count, 481)
        self.assertEqual(t.tokens, (b'T', b'DATA', b'6', b'01', b'00481', b'000', b'00529', b'7'))
        self.assertEqual(t.data_pages, (6, 8, 10, 12))
        self.assertEqual(t.index_pages, (7, 9, 11))
        self.assertEqual(tuple(len(g.entries) for g in t.index_groups),
                         (41,) * 11 + (30,))
        ids = sorted(row.record_id for row in t.rows)
        self.assertEqual(ids, list(range(16, 256)) + list(range(272, 512)) + [528])
        last = t.rows[-1]
        self.assertEqual((last.record_id, last.offset, last.fields),
                         (528, 13080, (b'W01',)))
        self.assertEqual(last.raw[:2], b'\x82\x10')
        self.assertEqual((t.entries[-1].page, t.entries[-1].record_id), (12, 528))
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         '1954ce8bee1f3015e1db427e653cae756dcd8519445d8b7ab2e38c88420f69fe')

    def test_cold_reopen_count_of_481_save_preserves_bytes(self):
        record = evidence()
        trial = next(item for item in record['trials']
                     if item['trial'] == 'writer-total481-count')
        data = (FILER / 'qrecord-native-writer480-add481-20261227.fil').read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        self.assertEqual(trial['records'], 481)
        self.assertEqual(trial['sha256'], digest)
        self.assertEqual(trial['candidate_sha256'], digest)
        self.assertEqual(trial['size'], len(data))
        self.assertTrue(trial['saved_equal_to_candidate'])

    def test_shared_profile_still_refuses_the_wide_identifier(self):
        data = (FILER / 'qrecord-native-add241-241-20261227.fil').read_bytes()
        with self.assertRaises(database.DatabaseError) as caught:
            database.parse_bytes(data, allow_retired=True,
                                 allow_legacy_filer_schema=True,
                                 allow_chained_indexes=True)
        self.assertEqual(caught.exception.code, 'unsupported_layout')


class DeletionAndReuseTest(unittest.TestCase):
    def test_delete_first_writes_tombstone_and_keeps_next_cursor(self):
        t = table('qrecord-native-del-first-239-20261227.fil')
        self.assertEqual(t.record_count, 239)
        self.assertEqual(t.tokens, (b'T', b'DATA', b'6', b'01', b'00239', b'001', b'00272', b'7'))
        self.assertEqual(tuple(len(g.entries) for g in t.index_groups),
                         (40, 41, 41, 41, 41, 35, 0, 0))
        self.assertEqual(sorted(row.record_id for row in t.rows),
                         list(range(17, 256)))
        self.assertEqual(len(t.retired_rows), 1)
        retired = t.retired_rows[0]
        self.assertEqual((retired.record_id, retired.offset, retired.fields),
                         (16, 6144, (b'F7Q9',)))
        self.assertEqual((FILER / 'qrecord-native-del-first-239-20261227.fil')
                         .read_bytes()[6144:6146].hex(), '4410')
        self.assertNotIn(16, [entry.record_id for entry in t.entries])

    def test_delete_last_writes_tombstone_and_shrinks_last_group(self):
        t = table('qrecord-native-del-id255-239-20261227.fil')
        self.assertEqual(t.record_count, 239)
        self.assertEqual(t.tokens, (b'T', b'DATA', b'6', b'01', b'00239', b'001', b'00272', b'7'))
        self.assertEqual(tuple(len(g.entries) for g in t.index_groups),
                         (41, 41, 41, 41, 41, 34, 0, 0))
        self.assertEqual(sorted(row.record_id for row in t.rows),
                         list(range(16, 255)))
        retired = t.retired_rows[0]
        self.assertEqual((retired.record_id, retired.offset, retired.fields),
                         (255, 9079, (b'N10',)))
        self.assertEqual((FILER / 'qrecord-native-del-id255-239-20261227.fil')
                         .read_bytes()[9079:9081].hex(), '44ff')

    def test_two_first_deletions_count_retired_rows_in_token_five(self):
        t = table('qrecord-native-del-first-two-238-20261227.fil')
        self.assertEqual(t.record_count, 238)
        self.assertEqual(t.tokens, (b'T', b'DATA', b'6', b'01', b'00238', b'002', b'00272', b'7'))
        self.assertEqual(tuple(len(g.entries) for g in t.index_groups),
                         (39, 41, 41, 41, 41, 35, 0, 0))
        self.assertEqual(sorted(row.record_id for row in t.rows),
                         list(range(18, 256)))
        self.assertEqual([(r.record_id, r.offset, r.fields) for r in t.retired_rows],
                         [(16, 6144, (b'F7Q9',)), (17, 6152, (b'R016',))])
        data = (FILER / 'qrecord-native-del-first-two-238-20261227.fil').read_bytes()
        self.assertEqual(data[6144:6146].hex(), '4410')
        self.assertEqual(data[6152:6154].hex(), '4411')

    def test_clean_middle_deletion_and_addition_do_not_reuse_the_hole(self):
        data = (FILER / 'qrecord-native-del-middle-add-240-20261227.fil').read_bytes()
        t = filer.parse_bytes(data).table('DATA')
        self.assertEqual(t.record_count, 240)
        self.assertEqual(t.tokens, (b'T', b'DATA', b'6', b'01', b'00240', b'001', b'00273', b'7'))
        self.assertEqual(tuple(len(g.entries) for g in t.index_groups),
                         (40, 41, 41, 41, 41, 36, 0, 0))
        self.assertEqual([(r.record_id, r.offset, r.fields) for r in t.retired_rows],
                         [(36, 6304, (b'R035',))])
        self.assertEqual(data[6304:6306].hex(), '4424')
        ids = sorted(row.record_id for row in t.rows)
        self.assertEqual(ids, [i for i in range(16, 256) if i != 36] + [272])
        added = t.rows[-1]
        self.assertEqual((added.record_id, added.offset, added.fields),
                         (272, 9086, (b'NEWM',)))
        self.assertEqual(added.raw[:2], b'\x81\x10')
        self.assertEqual((t.entries[-1].page, t.entries[-1].record_id), (8, 272))
        self.assertNotIn(36, [entry.record_id for entry in t.entries])

    def test_add_after_early_delete_allocates_272_and_retains_tombstone(self):
        t = table('qrecord-native-del-first-add-240-20261227.fil')
        self.assertEqual(t.record_count, 240)
        self.assertEqual(t.tokens, (b'T', b'DATA', b'6', b'01', b'00240', b'001', b'00273', b'7'))
        self.assertEqual(tuple(len(g.entries) for g in t.index_groups),
                         (40, 41, 41, 41, 41, 36, 0, 0))
        self.assertEqual(t.retired_rows[0].record_id, 16)
        self.assertEqual(t.retired_rows[0].fields, (b'F7Q9',))
        added = t.rows[-1]
        self.assertEqual((added.record_id, added.offset, added.fields),
                         (272, 9086, (b'NEWX',)))
        self.assertEqual(added.raw[:2], b'\x81\x10')
        self.assertFalse(any(row.record_id == 16 for row in t.rows))
        self.assertEqual(t.entries[-1].record_id, 272)
        self.assertEqual(t.entries[-1].page, 8)

    def test_add_after_late_delete_does_not_reuse_highest_id(self):
        t = table('qrecord-native-del-id255-add-240-20261227.fil')
        self.assertEqual(t.record_count, 240)
        self.assertEqual(t.tokens, (b'T', b'DATA', b'6', b'01', b'00240', b'001', b'00273', b'7'))
        self.assertEqual(tuple(len(g.entries) for g in t.index_groups),
                         (41, 41, 41, 41, 41, 35, 0, 0))
        self.assertEqual(t.retired_rows[0].record_id, 255)
        self.assertEqual(t.retired_rows[0].offset, 9079)
        added = t.rows[-1]
        self.assertEqual((added.record_id, added.offset, added.fields),
                         (272, 9086, (b'NEWX',)))
        self.assertEqual(added.raw[:2], b'\x81\x10')
        self.assertFalse(any(row.record_id == 255 for row in t.rows))
        self.assertEqual(t.entries[-1].record_id, 272)

    def test_shared_profile_requires_retired_row_opt_in(self):
        data = (FILER / 'qrecord-native-del-first-239-20261227.fil').read_bytes()
        with self.assertRaises(database.DatabaseError) as caught:
            database.parse_bytes(data, allow_retired=False,
                                 allow_legacy_filer_schema=True,
                                 allow_chained_indexes=True, id_limit=0x8000)
        self.assertEqual(caught.exception.code, 'unsupported_layout')


class SortedIndexMaintenanceTest(unittest.TestCase):
    def test_explicit_sort_of_240_records_uses_three_index_pages(self):
        t = table('qrecord-sorted-id255-240-20261227.fil')
        self.assertEqual(t.record_count, 240)
        self.assertEqual(t.tokens, (b'T', b'DATA', b'6', b'01', b'00240', b'000', b'00272', b'7', b'1'))
        self.assertEqual(t.data_pages, (6, 8))
        self.assertEqual(t.index_pages, (7, 9, 10))
        self.assertEqual(tuple(len(g.entries) for g in t.index_groups),
                         (30, 20, 20, 20, 20, 20, 20, 20, 20, 20, 30, 0))
        by = {row.offset: row for row in t.rows}
        keys = [by[entry.address].fields[0] for entry in t.entries]
        self.assertEqual(keys[:4], [b'F7Q9', b'N01', b'N02', b'N03'])
        self.assertEqual(keys[-1], b'R244')
        self.assertEqual(keys, sorted(keys))
        self.assertEqual([e.record_id for e in t.entries[:3]], [16, 246, 247])
        groups = t.index_groups
        for index in range(10):
            terminal = by[groups[index].entries[-1].address].fields[0]
            self.assertEqual(groups[index].routing_key,
                             (terminal[:9] + b'\x01').ljust(10, b'\x00'))
        self.assertEqual(groups[10].routing_key, database.INDEX_SENTINEL)
        self.assertEqual(groups[11].routing_key, database.INDEX_SENTINEL)
        self.assertEqual(len((FILER / 'qrecord-sorted-id255-240-20261227.fil').read_bytes()), 11264)


    def test_edit_in_sorted_membership_moves_key_and_keeps_identity(self):
        data = (FILER / 'qrecord-sorted-sel-edit-16-20261227.fil').read_bytes()
        t = filer.parse_bytes(data).table('DATA')
        self.assertEqual(t.record_count, 16)
        self.assertEqual(t.tokens, (b'T', b'DATA', b'6', b'01', b'00016', b'000', b'00032', b'7', b'1'))
        self.assertEqual(t.retired_rows, ())
        self.assertEqual(sorted(row.record_id for row in t.rows), list(range(16, 32)))
        by = {row.offset: row for row in t.rows}
        fields = [by[entry.address].fields[0].decode('ascii') for entry in t.entries]
        self.assertEqual(fields, ['T01', 'T01', 'T02', 'T03', 'T04', 'T05', 'T06',
                                  'T07', 'T08', 'T10', 'T11', 'T12', 'T13',
                                  'T14', 'T15', 'T16'])
        self.assertEqual([(entry.record_id, by[entry.address].fields[0].decode())
                          for entry in t.entries[:3]],
                         [(22, 'T01'), (21, 'T01'), (17, 'T02')])
        edited = next(row for row in t.rows if row.record_id == 22)
        self.assertEqual((edited.offset, edited.fields, edited.raw[:2]),
                         (6186, (b'T01',), b'\x80\x16'))
        self.assertNotIn(b'T09', [row.fields[0] for row in t.rows])
        self.assertEqual(tuple(len(g.entries) for g in t.index_groups), (16, 0, 0, 0))
        self.assertEqual(t.data_pages, (6,))
        self.assertEqual(t.index_pages, (7,))

    def test_sort_after_deletion_keeps_tombstone_and_does_not_reuse_id(self):
        t = table('qrecord-sorted-after-del-first-239-20261227.fil')
        self.assertEqual(t.record_count, 239)
        self.assertEqual(t.tokens, (b'T', b'DATA', b'6', b'01', b'00239', b'001', b'00272', b'7', b'1'))
        self.assertEqual(t.index_pages, (7, 9, 10))
        self.assertEqual(tuple(len(g.entries) for g in t.index_groups),
                         (30, 20, 20, 20, 20, 20, 20, 20, 20, 20, 29, 0))
        self.assertEqual([(r.record_id, r.offset, r.fields) for r in t.retired_rows],
                         [(16, 6144, (b'F7Q9',))])
        self.assertEqual(sorted(row.record_id for row in t.rows),
                         list(range(17, 256)))
        by = {row.offset: row for row in t.rows}
        self.assertEqual(by[t.entries[0].address].fields[0], b'N01')
        self.assertEqual(t.entries[0].record_id, 246)
        self.assertEqual(by[t.entries[-1].address].fields[0], b'R244')
        self.assertEqual(t.index_groups[10].routing_key, database.INDEX_SENTINEL)


class SortedDuplicateInsertionTest(unittest.TestCase):
    def test_multi_key_sorted_insert_orders_duplicate_composite_keys_by_higher_id(self):
        path = EXAMPLE_FILER / 'carmaint-fr01g-dups-16-20261227.fil'
        snapshot = filer.parse_file(path)
        t = snapshot.table('DATA')
        self.assertEqual(t.record_count, 16)
        self.assertEqual(t.tokens[8:], (b'3', b'1'))
        self.assertEqual(sorted(row.record_id for row in t.rows),
                         list(range(16, 32)))
        self.assertEqual(t.data_pages, (8,))
        self.assertEqual(t.index_pages, (9,))
        self.assertEqual(tuple(len(g.entries) for g in t.index_groups),
                         (16, 0, 0, 0))
        self.assertTrue(all(g.routing_key == database.INDEX_SENTINEL
                            for g in t.index_groups))
        rows = {row.offset: row for row in t.rows}
        ordered = [(e.record_id, rows[e.address].fields[2].decode('ascii'),
                    rows[e.address].fields[0].decode('ascii'))
                   for e in t.entries]
        self.assertEqual(ordered[2:7], [
            (19, 'R01', '01012026'),
            (31, 'R01', '01032026'),
            (29, 'R01', '01032026'),
            (30, 'R01', '01042026'),
            (20, 'R02', '01022026'),
        ])
        self.assertEqual([(row.offset, row.record_id) for row in
                          sorted(t.rows, key=lambda r: r.offset)[-3:]],
                         [(8610, 29), (8648, 30), (8686, 31)])
        values = {row.record_id: row.fields for row in t.rows}
        self.assertEqual(values[29][4], b'DUPONE')
        self.assertEqual(values[30][4], b'DUPTWO')
        self.assertEqual(values[31][4], b'DUPTHREE')

    def test_example_derived_duplicate_fixture_is_manifested(self):
        example_manifest = json.loads((EXAMPLE_FILER.parent / 'manifest.json')
                                      .read_text(encoding='utf-8'))
        entries = {entry['path']: entry for entry in example_manifest['fixtures']}
        data = (EXAMPLE_FILER / 'carmaint-fr01g-dups-16-20261227.fil').read_bytes()
        entry = entries['filer/carmaint-fr01g-dups-16-20261227.fil']
        self.assertEqual(entry['sha256'], hashlib.sha256(data).hexdigest())
        self.assertEqual(entry['campaign'], 'format-fr01g-filer-identifier-lifecycle')
        self.assertFalse(entry['synthetic_data'])
        self.assertTrue(entry['third_party_content'])
        self.assertEqual(entry['parent'], 'filer/carmaint-fr01f-comparison-13-20261217.fil')
        sidecar = (EXAMPLE_FILER / 'carmaint-fr01g-dups-16-20261227.fil.license').read_text(
            encoding='utf-8')
        self.assertIn('LicenseRef-Third-Party-Tandy-Example-Document', sidecar)


class IdentifierFramingRegressionTest(unittest.TestCase):
    """Reader framing, truncation and index-to-row consistency for FR-01G IDs."""

    def setUp(self):
        self.data = (FILER / 'qrecord-native-add241-241-20261227.fil').read_bytes()
        self.table = filer.parse_bytes(self.data).table('DATA')
        self.extended = self.table.entries[-1]

    def test_single_byte_to_extended_transition_uses_two_byte_headers(self):
        t = self.table
        self.assertEqual((t.rows[239].record_id, t.rows[239].raw[:2]),
                         (255, b'\x80\xff'))
        self.assertEqual((t.rows[240].record_id, t.rows[240].raw[:2]),
                         (272, b'\x81\x10'))
        self.assertEqual(self.extended.record_id, 272)

    def test_structurally_representable_identifier_is_not_measured_capacity(self):
        row = self.table.rows[-1]
        index = self.extended
        data = bytearray(self.data)
        data[row.offset:row.offset + 2] = b'\xff\xff'  # 0x8000 | 0x7fff
        data[index.index_offset + 4:index.index_offset + 6] = (0x7fff).to_bytes(2, 'little')
        t = filer.parse_bytes(bytes(data)).table('DATA')
        self.assertEqual((t.rows[-1].record_id, t.entries[-1].record_id),
                         (32767, 32767))
        self.assertEqual(t.record_count, 241)
        self.assertEqual(t.next_id_candidate, 273)
        largest_native = max(
            row.record_id for name in (
                'qrecord-native-add241-241-20261227.fil',
                'qrecord-native-writer480-add481-20261227.fil')
            for row in table(name).rows)
        self.assertEqual(largest_native, 528)

    def test_truncated_extended_row_encodings_are_refused(self):
        row = self.table.rows[-1]
        truncated = bytearray(self.data)
        truncated[row.offset:row.offset + 6] = bytes((0x81, 0x01, 0x02, 0x03, 0, 0))
        with self.assertRaises(database.DatabaseError) as caught:
            filer.parse_bytes(bytes(truncated))
        self.assertEqual(caught.exception.code, 'invalid_record')
        self.assertIn('missing page-bounded row terminator', str(caught.exception))
        low_prefix = bytearray(self.data)
        low_prefix[row.offset] = 0x01
        with self.assertRaises(database.DatabaseError) as caught:
            filer.parse_bytes(bytes(low_prefix))
        self.assertEqual(caught.exception.code, 'invalid_record')
        self.assertIn('unknown row prefix/ID', str(caught.exception))

    def test_extended_index_and_row_identifiers_must_agree(self):
        row = self.table.rows[-1]
        index = self.extended
        bad_row = bytearray(self.data)
        bad_row[row.offset + 1] = 0x11  # row ID 273, index ID 272
        with self.assertRaises(database.DatabaseError) as caught:
            filer.parse_bytes(bytes(bad_row))
        self.assertEqual(caught.exception.code, 'invalid_record')
        self.assertIn('index/row ID mismatch', str(caught.exception))
        self.assertIn('at 0x237E', str(caught.exception))
        bad_entry = bytearray(self.data)
        bad_entry[index.index_offset + 4:index.index_offset + 6] = (273).to_bytes(2, 'little')
        with self.assertRaises(database.DatabaseError) as caught:
            filer.parse_bytes(bytes(bad_entry))
        self.assertEqual(caught.exception.code, 'invalid_record')
        self.assertIn('index/row ID mismatch', str(caught.exception))
        over_range = bytearray(self.data)
        over_range[index.index_offset + 4:index.index_offset + 6] = (0x8000).to_bytes(2, 'little')
        with self.assertRaises(database.DatabaseError) as caught:
            filer.parse_bytes(bytes(over_range))
        self.assertEqual(caught.exception.code, 'unsupported_layout')
        self.assertIn('long/unknown record ID framing', str(caught.exception))


class RetiredRowFramingTest(unittest.TestCase):
    """The measured 0x44 retired-row header carries only one ID byte (16-255)."""

    def setUp(self):
        self.data = (FILER / 'qrecord-native-del-first-239-20261227.fil').read_bytes()
        self.offset = filer.parse_bytes(self.data).table('DATA').retired_rows[0].offset

    def test_measured_0x44_retired_header_accepts_only_ids_16_to_255(self):
        self.assertEqual(self.data[self.offset:self.offset + 2], b'\x44\x10')
        retired = filer.parse_bytes(self.data).table('DATA').retired_rows[0]
        self.assertEqual((retired.record_id, retired.retired, retired.raw[:2]),
                         (16, True, b'\x44\x10'))
        for name, offset, ident, raw in (
                ('qrecord-native-del-first-two-238-20261227.fil', 6144, 16, b'\x44\x10'),
                ('qrecord-native-del-first-two-238-20261227.fil', 6152, 17, b'\x44\x11'),
                ('qrecord-native-del-middle-add-240-20261227.fil', 6304, 36, b'\x44\x24'),
                ('qrecord-native-del-id255-239-20261227.fil', 9079, 255, b'\x44\xff')):
            with self.subTest(name=name, ident=ident):
                data = (FILER / name).read_bytes()
                row = next(item for item in filer.parse_bytes(data).table('DATA').retired_rows
                           if item.offset == offset)
                self.assertEqual((row.record_id, row.retired, row.raw[:2]),
                                 (ident, True, raw))
                self.assertEqual(data[offset:offset + 2], raw)
        # Synthetic one-byte retired IDs are accepted within the measured range;
        # they are structural checks, not new native observations.
        base = (FILER / 'qrecord-sorted-delete-first-41-20261215.fil').read_bytes()
        base_offset = filer.parse_bytes(base).table('DATA').retired_rows[0].offset
        for ident in (16, 200, 255):
            with self.subTest(synthetic=ident):
                candidate = bytearray(base)
                candidate[base_offset:base_offset + 2] = bytes((0x44, ident))
                row = filer.parse_bytes(bytes(candidate)).table('DATA').retired_rows[0]
                self.assertEqual((row.record_id, row.retired, row.raw[:2]),
                                 (ident, True, bytes((0x44, ident))))

    def test_extended_retired_row_candidates_are_refused(self):
        # No extended retired-row encoding is established for IDs above 255.
        # Non-0x44 candidate headers and 0x44 low IDs are rejected even when the
        # live ID bound is widened to the full 15-bit range.
        cases = ((b'\x45\x00', 'unsupported_layout'),
                 (b'\x45\x10', 'unsupported_layout'),
                 (b'\x84\x10', 'unsupported_layout'),
                 (b'\x80\x10', 'unsupported_layout'),
                 (b'\x44\x00', 'invalid_record'),
                 (b'\x44\x0f', 'invalid_record'))
        for header, code in cases:
            candidate = bytearray(self.data)
            candidate[self.offset:self.offset + 2] = header
            with self.subTest(header=header.hex(), reader='filer'):
                with self.assertRaises(database.DatabaseError) as caught:
                    filer.parse_bytes(bytes(candidate))
                self.assertEqual(caught.exception.code, code)
            with self.subTest(header=header.hex(), reader='id_limit=0x8000'):
                with self.assertRaises(database.DatabaseError) as caught:
                    database.parse_bytes(
                        bytes(candidate), allow_retired=True,
                        allow_legacy_filer_schema=True, allow_chained_indexes=True,
                        id_limit=0x8000)
                self.assertEqual(caught.exception.code, code)
        # The widest accepted one-byte retired ID is 255, not an extended range.
        widest = bytearray(self.data)
        widest[self.offset:self.offset + 2] = b'\x44\xff'
        row = filer.parse_bytes(bytes(widest)).table('DATA').retired_rows[0]
        self.assertEqual((row.record_id, row.raw[:2]), (255, b'\x44\xff'))


class PublicationTest(unittest.TestCase):
    def test_published_app_fixtures_and_evidence_are_consistent(self):
        entries = {entry['path']: entry for entry in manifest()['fixtures']}
        names = ('qrecord-native-add241-241-20261227.fil',
                 'qrecord-native-total239-add1-240-20261227.fil',
                 'qrecord-native-writer480-add481-20261227.fil',
                 'qrecord-sorted-id255-240-20261227.fil',
                 'qrecord-sorted-after-del-first-239-20261227.fil',
                 'qrecord-native-del-first-239-20261227.fil',
                 'qrecord-native-del-first-two-238-20261227.fil',
                 'qrecord-native-del-id255-239-20261227.fil',
                 'qrecord-native-del-first-add-240-20261227.fil',
                 'qrecord-native-del-id255-add-240-20261227.fil',
                 'qrecord-native-del-middle-add-240-20261227.fil',
                 'qrecord-sorted-sel-edit-16-20261227.fil')
        record = evidence()
        by_trial = {item['trial']: item for item in record['trials']}
        self.assertEqual(record['campaign'], 'format-fr01g-filer-identifier-lifecycle')
        self.assertEqual(by_trial['add241']['records'], 241)
        self.assertEqual(by_trial['add241']['next_id_token'], 273)
        self.assertIsNone(by_trial['add241']['structure_error'])
        for name in names:
            with self.subTest(name=name):
                data = (FILER / name).read_bytes()
                entry = entries[f'filer/{name}']
                self.assertEqual(entry['size'], len(data))
                self.assertEqual(entry['sha256'], hashlib.sha256(data).hexdigest())
                self.assertEqual(entry['campaign'], 'format-fr01g-filer-identifier-lifecycle')
                self.assertTrue(entry['synthetic_data'])
                self.assertTrue(entry['native_saved'])
                sidecar = (FILER / (name + '.license')).read_text(encoding='utf-8')
                self.assertIn('GPL-3.0-or-later OR CC-BY-4.0', sidecar)

    def test_published_captures_are_manifested_and_match_their_sources(self):
        manifest = json.loads((ROOT / 'website' / 'reference-images.json')
                              .read_text(encoding='utf-8'))
        entries = {entry['id']: entry for entry in manifest['images']}
        expected = {
            'ui.filer.fr01g-delete-first-confirm': 'del-first-add',
            'ui.filer.fr01g-add-after-delete': 'del-first-add',
            'ui.filer.fr01g-delete-middle-confirm': 'del-middle-add-2',
            'ui.filer.fr01g-count-481': 'writer-total481-count',
            'ui.filer.fr01g-selected-edit-count': 'sel-edit-nomatch',
            'ui.filer.fr01g-carmaint-duplicate-key': 'carmaint-add-dups',
            'ui.filer.fr01g-sort-240': 'sort-id255',
            'ui.filer.fr01g-sort-after-delete': 'sort-after-del-first',
        }
        pages = json.loads((ROOT / 'docs' / 'site' / 'page-map.json')
                           .read_text(encoding='utf-8'))
        page = next(item for item in pages['pages']
                    if item['id'] == 'research.filer-identifier-lifecycle')
        report = (ROOT / page['source']).read_text(encoding='utf-8')
        for ident, trial in expected.items():
            with self.subTest(id=ident):
                entry = entries[ident]
                self.assertEqual(entry['page_id'], 'research.filer-identifier-lifecycle')
                self.assertEqual(entry['origin'], 'documentary-software-ui-capture')
                self.assertIn(entry['section_heading'], report)
                path = (ROOT / 'website' / 'src' / 'assets' / 'reference' /
                        entry['path'])
                data = path.read_bytes()
                self.assertEqual(entry['sha256'], hashlib.sha256(data).hexdigest())
                self.assertEqual(entry['size'], len(data))
                self.assertEqual((entry['width'], entry['height']), (640, 480))
                self.assertGreater(len(entry['caption']), 80)
                self.assertGreater(len(entry['alt']), 40)
                sidecar = path.with_name(path.name + '.license').read_text(encoding='utf-8')
                self.assertIn('LicenseRef-DeskMate-Documentary-Capture', sidecar)


if __name__ == '__main__':
    unittest.main()
