"""The sorted-table profile FR-01D delivers to native Filer and its native saves.

The campaign separates one variable: the DATA descriptor's declared sort
ordinal. The builder tests pin that the delivered profile changes nothing else.
The specimen tests read the four committed native saves directly and reconcile
their structure with the strict Filer reader and the Preservation Workbench.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

from deskmate_formats import database, filer, filer_writer
from deskmate_formats.preservation import bundle

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures/application-generated/filer'

_spec = importlib.util.spec_from_file_location(
    'fr01d_profiles', ROOT / 'experiments' / 'fr01d-filer-index-allocation' / 'profiles.py')
profiles = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(profiles)

BASE = (FIXTURES / 'qrecord-one.fil').read_bytes()

SENTINEL = database.INDEX_SENTINEL
NATIVE_SPECIMENS = {
    'qrecord-sorted-42-20261214.fil': {
        'occupancy': (20, 22, 0, 0),
        'routes': (bytes.fromhex('52303334010000000000'), SENTINEL, SENTINEL, SENTINEL),
        'keys': ('F7Q9',) + tuple(f'R{index:03d}' for index in range(16, 57)),
        'ids': tuple(range(16, 58)),
    },
    'qrecord-sorted-42-dup-20261214.fil': {
        'occupancy': (21, 21, 0, 0),
        'routes': (bytes.fromhex('4455504c010000000000'), SENTINEL, SENTINEL, SENTINEL),
        'keys': ('DUPL',) * 41 + ('F7Q9',),
        'ids': tuple(range(57, 15, -1)),
    },
    'qrecord-sorted-42-prefix-20261214.fil': {
        'occupancy': (20, 22, 0, 0),
        'routes': (bytes.fromhex('50524531380100000000'), SENTINEL, SENTINEL, SENTINEL),
        'keys': ('F7Q9',) + tuple(f'PRE{index:02d}' for index in range(41)),
        'ids': tuple(range(16, 58)),
    },
    'qrecord-sorted-82-20261214.fil': {
        'occupancy': (20, 20, 20, 22),
        'routes': (bytes.fromhex('52303334010000000000'),
                   bytes.fromhex('52303534010000000000'),
                   bytes.fromhex('52303734010000000000'), SENTINEL),
        'keys': ('F7Q9',) + tuple(f'R{index:03d}' for index in range(16, 97)),
        'ids': tuple(range(16, 98)),
    },
}


class SortedProfileTest(unittest.TestCase):
    def test_declares_one_sort_ordinal_on_data(self):
        data = profiles.build_one()
        table = filer.parse_bytes(data).table('DATA')
        self.assertEqual(table.tokens[8:], (b'1',))
        self.assertEqual(filer.parse_bytes(data).table('DATA').record_count, 1)

    def test_keeps_length_and_every_page_after_the_directory(self):
        data = profiles.build_one()
        self.assertEqual(len(data), len(BASE))
        self.assertEqual(data[:database.PAGE_SIZE], BASE[:database.PAGE_SIZE])
        self.assertEqual(data[2 * database.PAGE_SIZE:], BASE[2 * database.PAGE_SIZE:])

    def test_directory_changes_only_by_the_inserted_ordinal(self):
        data = profiles.build_one()
        start = data.index(b'T\x01DATA\x01')
        end = BASE.index(b'\x01\x02', BASE.index(b'T\x01DATA\x01'))
        self.assertEqual(data[start:end + 4],
                         BASE[start:end] + b'\x011\x01\x02')
        # The moved directory tail is still zero and ends at the page boundary.
        marker = data.index(b'\x03', end + 4)
        self.assertFalse(any(data[marker + 1:2 * database.PAGE_SIZE]))

    def test_writer_refuses_a_declared_sort_ordinal(self):
        """Routing keys are unmeasured for writing in this campaign."""
        with self.assertRaises(filer_writer.FilerWriteError) as caught:
            filer_writer.append_record(profiles.build_one(), ['R016'], index_position=1)
        self.assertEqual(caught.exception.code, 'unsupported_layout')


class CommittedSpecimenTest(unittest.TestCase):
    def test_native_specimens_group_occupancy_routes_and_index_order(self):
        for name, expected in NATIVE_SPECIMENS.items():
            with self.subTest(specimen=name):
                table = filer.parse_file(FIXTURES / name).table('DATA')
                self.assertEqual(table.tokens[8:], (b'1',))
                self.assertEqual(table.record_count, len(expected['keys']))
                self.assertEqual(table.data_pages, (6,))
                groups = table.index_groups
                self.assertEqual(tuple(len(group.entries) for group in groups),
                                 expected['occupancy'])
                self.assertEqual(tuple(group.routing_key for group in groups),
                                 expected['routes'])
                self.assertEqual(tuple(row.fields[0].decode('ascii') for row in table.rows),
                                 expected['keys'])
                self.assertEqual(tuple(row.record_id for row in table.rows), expected['ids'])
                for group in groups:
                    if group.entries and group.routing_key != SENTINEL:
                        terminal = next(row for row in table.rows
                                        if row.offset == group.entries[-1].address)
                        self.assertEqual(group.routing_key,
                                         database.index_prefix(terminal.fields, (1,)))

    def test_native_specimens_match_reader_and_workbench_classification(self):
        for name, expected in NATIVE_SPECIMENS.items():
            with self.subTest(specimen=name):
                path = FIXTURES / name
                # The strict one-page reader accepts all four committed specimens.
                snapshot = filer.parse_bytes(path.read_bytes())
                self.assertEqual(snapshot.table('DATA').record_count, len(expected['keys']))
                # The Workbench exports them through the same bounded Filer profile.
                result = bundle.prepare(path)
                self.assertEqual(result.manifest['application'], 'filer')
                self.assertEqual(result.manifest['profile'], 'filer-3.05-bounded-dmdb')
                self.assertEqual({item['code'] for item in result.manifest['diagnostics']},
                                 {'filer_layout_opaque', 'filer_fields_untyped',
                                  'csv_text_safety_prefix'})
                content = json.loads(result.files['content.json'])
                self.assertEqual(content['data_columns'], ['FTXT_A'])
                self.assertEqual(tuple(row['values'][0] for row in content['data_records']),
                                 expected['keys'])
                self.assertEqual(tuple(row['storage_record_id']
                                       for row in content['data_records']), expected['ids'])
                csv_lines = result.files['records.csv'].decode('utf-8').splitlines()
                self.assertEqual(csv_lines[0], 'FTXT_A')
                self.assertEqual(tuple(csv_lines[1:]), expected['keys'])


class KeyboardSortSpecimenTest(unittest.TestCase):
    """The native keyboard-only Sort output from DIALOG-INPUT-001."""

    NAME = 'qrecord-native-sort-42-20261215.fil'
    SHA256 = '47d25e6c1398053de1b732dd5acad571e61551399cbdf7fa450de7903c2e543e'

    def path(self):
        return FIXTURES / self.NAME

    def test_published_bytes_manifest_and_source_provenance(self):
        data = self.path().read_bytes()
        self.assertEqual(len(data), 8192)
        self.assertEqual(hashlib.sha256(data).hexdigest(), self.SHA256)
        manifest = json.loads(
            (FIXTURES.parent / 'manifest.json').read_text(encoding='utf-8'))
        entry = next(item for item in manifest['fixtures']
                     if item['path'] == f'filer/{self.NAME}')
        self.assertEqual(entry['size'], len(data))
        self.assertEqual(entry['sha256'], self.SHA256)
        self.assertEqual(entry['campaign'], 'dialog-input-001')
        self.assertEqual(entry['source_path'],
                         'filer/qrecord-native-group-42-desc-20261214.fil')
        self.assertTrue(entry['synthetic_data'])
        self.assertTrue(entry['native_saved'])
        source = (FIXTURES / 'qrecord-native-group-42-desc-20261214.fil').read_bytes()
        self.assertEqual(hashlib.sha256(source).hexdigest(), entry['source_sha256'])
        self.assertEqual(entry['data_sort_ordinals'], [1])
        self.assertEqual(entry['group_occupancy'], [21, 21, 0, 0])
        self.assertEqual(entry['routing_keys'][0], '52303335010000000000')
        self.assertEqual(entry['routing_keys'][1:], ['sentinel'] * 3)

    def test_structure_index_order_and_reopen_oracles(self):
        path = self.path()
        snapshot = filer.parse_bytes(path.read_bytes())
        table = snapshot.table('DATA')
        expected_keys = ('F7Q9',) + tuple(f'R{index:03d}' for index in range(16, 57))
        expected_ids = (16,) + tuple(range(57, 16, -1))
        self.assertEqual(table.tokens[8:], (b'1',))
        self.assertEqual(table.record_count, 42)
        self.assertEqual(table.data_pages, (6,))
        groups = table.index_groups
        self.assertEqual(tuple(len(group.entries) for group in groups),
                         (21, 21, 0, 0))
        self.assertEqual(groups[0].routing_key,
                         bytes.fromhex('52303335010000000000'))
        self.assertEqual(groups[1].routing_key, SENTINEL)
        self.assertEqual(tuple(row.fields[0].decode('ascii') for row in table.rows),
                         expected_keys)
        self.assertEqual(tuple(row.record_id for row in table.rows), expected_ids)
        # Reopen through the independent Preservation Workbench path too.
        result = bundle.prepare(path)
        self.assertEqual(result.manifest['profile'], 'filer-3.05-bounded-dmdb')
        content = json.loads(result.files['content.json'])
        self.assertEqual(tuple(row['values'][0] for row in content['data_records']),
                         expected_keys)
        self.assertEqual(tuple(row['storage_record_id']
                               for row in content['data_records']), expected_ids)


if __name__ == '__main__':
    unittest.main()
