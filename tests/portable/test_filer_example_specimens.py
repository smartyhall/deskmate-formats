"""Published CARMAINT specimens: lifecycle findings and section preservation.

The specimens are native saves of the example document shipped with DeskMate.
The strict parser accepts the unsorted ones and refuses the two sorted files and
the 175-record file by design; those three are read here with a small tolerant
reader so the measured native state can still be asserted.
"""
from pathlib import Path
import hashlib
import json
import unittest

from deskmate_formats import database, filer

ROOT = Path(__file__).resolve().parents[1] / 'fixtures/example-derived'
FIXTURES = ROOT / 'filer'
PAGE = database.PAGE_SIZE
THREE_ROW = 'carmaint-three-row-20261129.fil'


def read(name):
    return (FIXTURES / name).read_bytes()


def values(row):
    """The two populated CARMAINT fields; the schema's other five are empty."""
    return row.fields[2], row.fields[3]


def descriptor(data):
    """Tokens of the DATA descriptor, without judging the directory tail."""
    cursor = PAGE
    while data[cursor] != 3:
        end = data.find(b'\x01\x02', cursor, 2 * PAGE)
        tokens = data[cursor:end].split(b'\x01')
        if tokens[1] == b'DATA':
            return [token.decode('ascii') for token in tokens], end
        cursor = end + 2
    raise AssertionError('DATA descriptor missing')


def chain(data, page):
    pages = [page]
    while True:
        link = database.page_link(data, page)
        if link >= len(data) // PAGE:
            return pages
        pages.append(link)
        page = link


def rows(data, pages):
    """Physical rows across the chain; each native page ends with its own 0x03."""
    out = []
    for number, page in enumerate(pages):
        cursor, limit = page * PAGE, (page + 1) * PAGE
        while cursor < limit:
            if data[cursor] == 0x03:
                if number == len(pages) - 1:
                    return out
                break
            if data[cursor] == 0x00:
                break
            assert data[cursor] == 0x80, hex(data[cursor])
            end = data.find(b'\x01\x02', cursor + 2, limit)
            assert end > 0
            out.append({'offset': cursor, 'length': end + 2 - cursor,
                        'id': data[cursor + 1],
                        'fields': tuple(data[cursor + 2:end].split(b'\x01'))})
            cursor = end + 2
    return out


def entries(data, pages):
    found = []
    for page in pages:
        for group in range(4):
            base = page * PAGE + database.INDEX_HEADER_SIZE + database.INDEX_GROUP_BYTES * group
            for slot in range(database.INDEX_GROUP_CAPACITY):
                at = base + 6 * slot
                target = int.from_bytes(data[at:at + 2], 'little')
                offset = int.from_bytes(data[at + 2:at + 4], 'little')
                ident = int.from_bytes(data[at + 4:at + 6], 'little')
                if (target, offset, ident) == (0, 0, 0):
                    break
                found.append({'id': ident, 'page': target, 'offset': offset})
    return found


class ManifestTest(unittest.TestCase):
    def test_every_specimen_matches_its_manifest_entry(self):
        manifest = json.loads((ROOT / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['rights_basis'],
                         'LicenseRef-Third-Party-Tandy-Example-Document')
        self.assertEqual(len(manifest['fixtures']), 11)
        for entry in manifest['fixtures']:
            with self.subTest(name=entry['path']):
                path = ROOT / entry['path']
                data = path.read_bytes()
                self.assertEqual(len(data), entry['size'])
                self.assertEqual(hashlib.sha256(data).hexdigest(), entry['sha256'])
                self.assertFalse(entry['synthetic_data'])
                self.assertTrue(entry['third_party_content'])
                self.assertIn('Tandy', entry['vendor_notice'])
                self.assertIn('GRAPHICS', entry['vendor_notice'])
                sidecar = path.with_name(path.name + '.license').read_text(encoding='utf-8')
                self.assertIn('LicenseRef-Third-Party-Tandy-Example-Document', sidecar)
                self.assertNotIn('GPL-3.0-or-later', sidecar)


class NativeStateTest(unittest.TestCase):
    def test_shared_reader_accepts_unsorted_and_multi_page_example_specimens(self):
        # The two shorter sorted descriptors still leave the strict shared
        # directory reader unable to accept their native stale tail. FR-01E
        # extended the Filer profile over chained indexes and IDs through 255,
        # so the 175-record growth specimen now opens too.
        refused = {'carmaint-sort-empty-key-20261129.fil',
                   'carmaint-sort-serviced-key-20261129.fil'}
        for path in sorted(FIXTURES.glob('*.fil')):
            with self.subTest(name=path.name):
                if path.name in refused:
                    with self.assertRaises(database.DatabaseError) as caught:
                        filer.parse_file(path)
                    self.assertEqual(caught.exception.code, 'unsupported_layout')
                else:
                    filer.parse_file(path)
        growth = filer.parse_file(FIXTURES / 'carmaint-growth-175-records-20261129.fil').table('DATA')
        self.assertEqual((growth.record_count, growth.index_pages,
                          max(row.record_id for row in growth.rows)), (175, (9, 15), 190))

    def test_three_row_baseline_is_positional(self):
        table = filer.parse_bytes(read(THREE_ROW)).table('DATA')
        physical = sorted(table.rows, key=lambda row: row.offset)
        self.assertEqual([(row.offset, row.record_id, values(row)) for row in physical],
                         [(0x2000, 16, (b'ZULU7Q9', b'SHOP7Q9')),
                          (0x2018, 17, (b'ALFA2', b'BAY2')),
                          (0x202B, 18, (b'MIKE7Q9', b'CCC3'))])
        self.assertEqual((table.record_count, table.next_id_candidate), (3, 19))
        self.assertEqual([entry.record_id for entry in table.entries], [17, 18, 16])

    def test_growth_moves_the_row_and_reassigns_identifiers(self):
        table = filer.parse_bytes(read('carmaint-grow-middle-physical-20261129.fil')).table('DATA')
        physical = sorted(table.rows, key=lambda row: row.offset)
        self.assertEqual([(row.offset, row.record_id, values(row)) for row in physical],
                         [(0x2000, 16, (b'ZULU7Q9', b'SHOP7Q9')),
                          (0x2018, 17, (b'MIKE7Q9', b'CCC3')),
                          (0x202D, 18, (b'ALFA2', b'BAY2-EXT'))])
        self.assertEqual([entry.record_id for entry in table.entries], [18, 17, 16])

    def test_delete_compacts_and_renumbers(self):
        deleted = filer.parse_bytes(read('carmaint-delete-middle-physical-20261129.fil')).table('DATA')
        self.assertEqual([(row.offset, row.record_id, values(row))
                          for row in sorted(deleted.rows, key=lambda row: row.offset)],
                         [(0x2000, 16, (b'ZULU7Q9', b'SHOP7Q9')),
                          (0x2018, 17, (b'MIKE7Q9', b'CCC3'))])
        self.assertEqual((deleted.record_count, deleted.next_id_candidate), (2, 18))
        removed = filer.parse_bytes(read('carmaint-delete-last-index-20261129.fil')).table('DATA')
        self.assertEqual([values(row) for row in sorted(removed.rows, key=lambda row: row.offset)],
                         [(b'ZULU7Q9', b'SHOP7Q9'), (b'ALFA2', b'BAY2')])

    def test_insert_after_delete_never_reuses_the_freed_span(self):
        for name, length in (('carmaint-insert-equal-after-delete-20261129.fil', 21),
                             ('carmaint-insert-longer-after-delete-20261129.fil', 56)):
            with self.subTest(name=name):
                table = filer.parse_bytes(read(name)).table('DATA')
                physical = {row.offset: row for row in table.rows}
                self.assertEqual((physical[0x2018].record_id, values(physical[0x2018])),
                                 (17, (b'MIKE7Q9', b'CCC3')))
                self.assertEqual((physical[0x202D].record_id, len(physical[0x202D].raw)),
                                 (18, length))
                # Appended after the compacted stream, never into the freed span.
                self.assertEqual(physical[0x202D].offset, physical[0x2018].end)

    def test_sorted_files_rewrite_tuple_order_and_shorten_the_descriptor(self):
        parent = read('carmaint-three-row-car-sorted-20261129.fil')
        parent_tokens, _ = descriptor(parent)
        parent_pages = chain(parent, int(parent_tokens[7]))
        self.assertEqual(len(parent_tokens), 10)
        for name, order, token_count in (
                ('carmaint-sort-serviced-key-20261129.fil', [18, 17, 16], 9),
                ('carmaint-sort-empty-key-20261129.fil', [16, 17, 18], 8)):
            with self.subTest(name=name):
                data = read(name)
                tokens, end = descriptor(data)
                self.assertEqual(chain(data, int(tokens[7])), parent_pages)
                self.assertEqual([entry['id'] for entry in entries(data, parent_pages)], order)
                self.assertEqual(len(tokens), token_count)
                start = int(tokens[2]) * PAGE
                self.assertEqual(data[start:start + 0x41], parent[start:start + 0x41])
                self.assertTrue(any(data[end + 2:2 * PAGE]))

    def test_growth_reaches_four_data_pages_and_two_index_pages(self):
        data = read('carmaint-growth-175-records-20261129.fil')
        tokens, _ = descriptor(data)
        data_pages = chain(data, int(tokens[2]))
        index_pages = chain(data, int(tokens[7]))
        self.assertEqual(data_pages, [8, 14, 16, 17])
        self.assertEqual(index_pages, [9, 15])
        self.assertEqual((tokens[4], tokens[6]), ('00175', '00191'))
        physical = rows(data, data_pages)
        self.assertEqual(len(physical), 175)
        self.assertEqual([row['id'] for row in physical], list(range(16, 191)))
        self.assertEqual([sum(1 for row in physical if (row['offset'] // PAGE) == page)
                          for page in data_pages], [56, 56, 56, 7])
        self.assertEqual(len(entries(data, index_pages)), 175)


class SectionPreservationTest(unittest.TestCase):
    """Every specimen keeps the shipped pages that the campaign never edited."""

    PAGES = ((2, 3), (4, 10, 5), (6, 11, 12, 13))  # DBCOLS, LAYOUTS, GRAPHICS

    def test_unrelated_tables_are_byte_identical_across_the_collection(self):
        base = read('carmaint-two-row-f04-20261129.fil')
        for name in sorted(path.name for path in FIXTURES.glob('*.fil')):
            with self.subTest(name=name):
                data = read(name)
                for pages in self.PAGES:
                    for page in pages:
                        self.assertEqual(data[page * PAGE:(page + 1) * PAGE],
                                         base[page * PAGE:(page + 1) * PAGE])
