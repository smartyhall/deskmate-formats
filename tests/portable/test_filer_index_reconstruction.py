"""FR-01E native index reconstruction and lifecycle specimens.

The tests read committed native Filer saves directly. They pin the explicit
Sort outcomes, the multi-page reader extension, equal-key ordering, the
cleared-order stale-tail refusal and the lifecycle mutations published by the
campaign.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

from deskmate_formats import database, filer
from deskmate_formats.preservation import bundle

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated'
FILER = FIXTURES / 'filer'
SENTINEL = database.INDEX_SENTINEL

_spec = importlib.util.spec_from_file_location(
    'fr01e_structure', ROOT / 'experiments' / 'fr01d-filer-index-allocation' / 'structure.py')
structure = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(structure)

ACCEPTED = {
    'qrecord-explicit-sort-42-asc-20261215.fil': {
        'records': 42, 'index_pages': (7,), 'data_pages': (6,),
        'groups': (20, 22, 0, 0),
        'routes': (bytes.fromhex('52303334010000000000'), SENTINEL, SENTINEL, SENTINEL),
    },
    'qrecord-explicit-sort-101-20261215.fil': {
        'records': 101, 'index_pages': (7,), 'data_pages': (6,),
        'groups': (20, 20, 20, 41),
        'routes': (bytes.fromhex('52303334010000000000'),
                   bytes.fromhex('52303534010000000000'),
                   bytes.fromhex('52303734010000000000'), SENTINEL),
    },
    'qrecord-explicit-sort-102-20261215.fil': {
        'records': 102, 'index_pages': (7, 8), 'data_pages': (6,),
        'groups': (20, 20, 20, 20, 22, 0, 0, 0),
        'routes': (bytes.fromhex('52303334010000000000'),
                   bytes.fromhex('52303534010000000000'),
                   bytes.fromhex('52303734010000000000'),
                   bytes.fromhex('52303934010000000000'),
                   SENTINEL, SENTINEL, SENTINEL, SENTINEL),
    },
    'qrecord-explicit-sort-85-desc-20261215.fil': {
        'records': 85, 'index_pages': (7,), 'data_pages': (6,),
        'groups': (22, 21, 21, 21),
        'routes': (bytes.fromhex('52303336010000000000'),
                   bytes.fromhex('52303537010000000000'),
                   bytes.fromhex('52303738010000000000'), SENTINEL),
    },
    'qrecord-explicit-sort-prefix-42-20261215.fil': {
        'records': 42, 'index_pages': (7,), 'data_pages': (6,),
        'groups': (20, 22, 0, 0),
        'routes': (bytes.fromhex('50524531390100000000'), SENTINEL, SENTINEL, SENTINEL),
    },
    'qrecord-explicit-sort-duplicates-42-20261215.fil': {
        'records': 42, 'index_pages': (7,), 'data_pages': (6,),
        'groups': (21, 21, 0, 0),
        'routes': (bytes.fromhex('4455504c010000000000'), SENTINEL, SENTINEL, SENTINEL),
    },
    'qrecord-explicit-sort-mixed-21-20261215.fil': {
        'records': 21, 'index_pages': (7,), 'data_pages': (6,),
        'groups': (21, 0, 0, 0),
        'routes': (SENTINEL, SENTINEL, SENTINEL, SENTINEL),
    },
}

LIFECYCLE = {
    'qrecord-sorted-add-43-20261215.fil': {'records': 43},
    'qrecord-sorted-edit-key-42-20261215.fil': {'records': 42},
    'qrecord-sorted-delete-first-41-20261215.fil': {'records': 41},
    'qrecord-sorted-delete-middle-41-20261215.fil': {'records': 41},
    'qrecord-sorted-delete-page-80-20261215.fil': {'records': 80, 'index_pages': (7,)},
    'qrecord-sorted-re-sort-after-add-43-20261215.fil': {'records': 43},
    'qrecord-sorted-re-sort-after-page-delete-80-20261215.fil': {
        'records': 80, 'index_pages': (7,)},
}


def manifest():
    return json.loads((FIXTURES / 'manifest.json').read_text(encoding='utf-8'))


class ReconstructionSpecimensTest(unittest.TestCase):
    def test_explicit_sort_specimens_match_the_measured_structure(self):
        for name, expected in ACCEPTED.items():
            with self.subTest(specimen=name):
                path = FILER / name
                snapshot = filer.parse_file(path)
                table = snapshot.table('DATA')
                self.assertEqual(table.tokens[8:], (b'1',))
                self.assertEqual(table.record_count, expected['records'])
                self.assertEqual(table.index_pages, expected['index_pages'])
                self.assertEqual(table.data_pages, expected['data_pages'])
                self.assertEqual(tuple(len(group.entries) for group in table.index_groups),
                                 expected['groups'])
                self.assertEqual(tuple(group.routing_key for group in table.index_groups),
                                 expected['routes'])
                # The Workbench reopens the same bounded profile and row order.
                result = bundle.prepare(path)
                self.assertEqual(result.manifest['profile'], 'filer-3.05-bounded-dmdb')
                content = json.loads(result.files['content.json'])
                self.assertEqual(tuple(row['values'][0] for row in content['data_records']),
                                 tuple(row.fields[0].decode('ascii') for row in table.rows))

    def test_explicit_ascending_42_matches_incremental_pages_but_not_directory_order(self):
        explicit = (FILER / 'qrecord-explicit-sort-42-asc-20261215.fil').read_bytes()
        incremental = (FILER / 'qrecord-sorted-42-20261214.fil').read_bytes()
        self.assertEqual(explicit[6 * database.PAGE_SIZE:],
                         incremental[6 * database.PAGE_SIZE:])
        self.assertNotEqual(explicit[:2 * database.PAGE_SIZE],
                            incremental[:2 * database.PAGE_SIZE])

    def test_prefix_and_duplicate_routes_and_equal_key_order(self):
        table = filer.parse_file(
            FILER / 'qrecord-explicit-sort-duplicates-42-20261215.fil').table('DATA')
        self.assertEqual(tuple(row.record_id for row in table.rows),
                         tuple(range(57, 15, -1)))
        self.assertEqual(tuple(row.fields[0] for row in table.rows), (b'DUPL',) * 42)
        prefix = filer.parse_file(
            FILER / 'qrecord-explicit-sort-prefix-42-20261215.fil').table('DATA')
        self.assertEqual(tuple(row.fields[0].decode('ascii') for row in prefix.rows),
                         tuple(f'PRE{index:02d}' for index in range(42)))
        self.assertEqual(prefix.index_groups[0].routing_key,
                         database.index_prefix((b'PRE19',), (1,)))

    def test_mixed_sort_uses_dos_case_insensitive_primary_order(self):
        table = filer.parse_file(
            FILER / 'qrecord-explicit-sort-mixed-21-20261215.fil').table('DATA')
        keys = tuple(row.fields[0].decode('ascii') for row in table.rows)
        self.assertEqual(keys, (
            'aardvark', 'Alpha', 'ALPHA', 'alpha', 'beta', 'BETA', 'Beta',
            'DUPL', 'DUPL', 'DUPL', 'DUPL', 'R019', 'R020', 'R021', 'R022',
            'R023', 'R024', 'R025', 'R026', 'ZOO', 'zz'))
        ids = {row.fields[0].decode('ascii'): row.record_id
               for row in table.rows if row.fields[0] in (b'alpha', b'ALPHA', b'Alpha')}
        self.assertGreater(ids['Alpha'], ids['ALPHA'])
        self.assertGreater(ids['ALPHA'], ids['alpha'])

    def test_clearing_sort_order_leaves_native_stale_tail_and_physical_order(self):
        path = FILER / 'qrecord-explicit-sort-clear-42-20261215.fil'
        data = path.read_bytes()
        with self.assertRaises(database.DatabaseError) as caught:
            filer.parse_bytes(data)
        self.assertEqual(caught.exception.code, 'unsupported_layout')
        self.assertEqual(caught.exception.offset, 0x46A)
        summary = structure.summary(data)
        self.assertEqual(summary['data_table']['sort_ordinals'], [])
        self.assertEqual([group['tuples'] for group in summary['group_ranges'].values()],
                         [41, 1, 0, 0])
        self.assertTrue(all(group['sentinel'] for group in summary['group_ranges'].values()))
        self.assertEqual(summary['index_order_keys'][:3],
                         [['F7Q9'], ['R056'], ['R055']])

    def test_nonzero_tail_in_an_earlier_index_page_group_is_still_refused(self):
        data = bytearray((FILER / 'qrecord-explicit-sort-102-20261215.fil').read_bytes())
        # First zero slot after 20 entries in page 7 group 0.
        slot = 7 * database.PAGE_SIZE + database.INDEX_HEADER_SIZE + 6 * 20
        self.assertEqual(data[slot:slot + 6], b'\x00' * 6)
        data[slot] = 1
        with self.assertRaises(database.DatabaseError) as caught:
            filer.parse_bytes(bytes(data))
        self.assertEqual(caught.exception.code, 'invalid_index')

    def test_page_growth_specimens_now_open_through_shared_reader(self):
        for name, pages in (('qrecord-native-page-164-20261214.fil', (7,)),
                            ('qrecord-native-page-165-20261214.fil', (7, 9)),
                            ('qrecord-native-page-165-w6-20261214.fil', (7, 9))):
            with self.subTest(name=name):
                table = filer.parse_file(FILER / name).table('DATA')
                self.assertEqual(table.index_pages, pages)
                self.assertEqual(table.record_count, 164 if name.endswith('164-20261214.fil') else 165)
                self.assertEqual(max(row.record_id for row in table.rows),
                                 179 if name.endswith('164-20261214.fil') else 180)


class LifecycleSpecimensTest(unittest.TestCase):
    def test_lifecycle_fixtures_have_expected_record_and_page_counts(self):
        for name, expected in LIFECYCLE.items():
            with self.subTest(name=name):
                snapshot = filer.parse_file(FILER / name)
                table = snapshot.table('DATA')
                self.assertEqual(table.record_count, expected['records'])
                if 'index_pages' in expected:
                    self.assertEqual(table.index_pages, expected['index_pages'])

    def test_add_edit_and_resort_keep_local_group_changes(self):
        added = filer.parse_file(FILER / 'qrecord-sorted-add-43-20261215.fil').table('DATA')
        self.assertEqual(tuple(len(g.entries) for g in added.index_groups), (20, 23, 0, 0))
        self.assertEqual(added.entries[-1].record_id, 58)
        self.assertEqual(added.index_groups[0].routing_key,
                         database.index_prefix((b'R034',), (1,)))
        self.assertEqual((FILER / 'qrecord-sorted-re-sort-after-add-43-20261215.fil').read_bytes(),
                         (FILER / 'qrecord-sorted-add-43-20261215.fil').read_bytes())
        edited = filer.parse_file(FILER / 'qrecord-sorted-edit-key-42-20261215.fil').table('DATA')
        self.assertEqual(tuple(len(g.entries) for g in edited.index_groups), (19, 23, 0, 0))
        self.assertEqual(edited.entries[-1].record_id, 21)
        self.assertEqual(edited.rows[-1].fields[0], b'Z999')
        self.assertEqual([row.record_id for row in edited.rows if row.record_id == 21][0], 21)

    def test_deletions_leave_tombstones_or_remove_tail_pages(self):
        first = filer.parse_file(
            FILER / 'qrecord-sorted-delete-first-41-20261215.fil').table('DATA')
        middle = filer.parse_file(
            FILER / 'qrecord-sorted-delete-middle-41-20261215.fil').table('DATA')
        for table, retired_id in ((first, 16), (middle, 21)):
            self.assertEqual(table.record_count, 41)
            self.assertEqual(tuple(len(g.entries) for g in table.index_groups), (19, 22, 0, 0))
            self.assertEqual([row.record_id for row in table.retired_rows], [retired_id])
            self.assertEqual(database.index_prefix((b'R034',), (1,)),
                             table.index_groups[0].routing_key)
        deleted = filer.parse_file(
            FILER / 'qrecord-sorted-delete-page-80-20261215.fil').table('DATA')
        self.assertEqual((deleted.record_count, deleted.index_pages,
                          len(deleted.retired_rows)), (80, (7,), 0))
        self.assertEqual(tuple(len(g.entries) for g in deleted.index_groups),
                         (20, 20, 40, 0))
        self.assertEqual((FILER / 'qrecord-sorted-re-sort-after-page-delete-80-20261215.fil').read_bytes(),
                         (FILER / 'qrecord-sorted-delete-page-80-20261215.fil').read_bytes())

    def test_published_entries_match_files_and_sidecars(self):
        entries = {entry['path']: entry for entry in manifest()['fixtures']}
        for name in list(ACCEPTED) + list(LIFECYCLE) + [
                'qrecord-explicit-sort-clear-42-20261215.fil']:
            with self.subTest(name=name):
                path = FILER / name
                data = path.read_bytes()
                entry = entries[f'filer/{name}']
                self.assertEqual(entry['size'], len(data))
                self.assertEqual(entry['sha256'], hashlib.sha256(data).hexdigest())
                self.assertEqual(entry['campaign'], 'format-fr01e-filer-index-reconstruction')
                self.assertTrue(entry['synthetic_data'])
                self.assertTrue(entry['native_saved'])
                sidecar = path.with_name(path.name + '.license').read_text(encoding='utf-8')
                self.assertIn('GPL-3.0-or-later OR CC-BY-4.0', sidecar)


class EvidenceAndCaptureTest(unittest.TestCase):
    def test_evidence_accounting_trials_and_find_readings(self):
        evidence = json.loads((ROOT / 'docs' / 'evidence' /
                               'fr01e-index-reconstruction-20261215.json').read_text(encoding='utf-8'))
        self.assertEqual(evidence['campaign'], 'format-fr01e-filer-index-reconstruction')
        self.assertEqual(len(evidence['trials']), 35)
        accounting = evidence['accounting']
        self.assertEqual(accounting['completed_trials'], 35)
        self.assertEqual(accounting['measured_sessions_ms'], 5566660)
        self.assertEqual(accounting['recorded_launches'], 37)
        self.assertEqual(accounting['failed_sessions'], 2)
        self.assertIsNone(accounting['failed_sessions_guest_ms'])
        self.assertEqual(accounting['reservations_held'], 0)
        self.assertEqual(accounting['all_three_combined'],
                         {'recorded_launches': 79, 'recorded_guest_ms': 9092427})
        by_name = {trial['trial']: trial for trial in evidence['trials']}
        expected = {
            'find-case-equal': (3, 21), 'find-not-equal': (18, 21),
            'find-range': (6, 21), 'find-ge': (5, 21),
            'find-duplicates': (4, 21), 'find-sorted-range': (6, 21),
            'find-carmaint-numeric-ge': (3, 6),
            'find-carmaint-date-range': (2, 6),
            'find-reopen': (4, 21), 'find-then-add': (4, 21),
            'find-then-delete': (4, 21),
        }
        for name, counts in expected.items():
            observation = by_name[name]['find_observation']
            self.assertEqual((observation['selected'], observation['total']), counts)
        self.assertIsNone(by_name['find-carmaint-blank-comments']['find_observation']['selected'])
        self.assertTrue(by_name['find-case-equal']['saved_equal_to_candidate'])
        self.assertTrue(by_name['find-sorted-range']['saved_equal_to_candidate'])
        self.assertEqual(by_name['find-then-add']['records'], 22)
        self.assertEqual(by_name['find-then-delete']['records'], 20)
        self.assertEqual(by_name['sort-42-zigzag']['records'], 42)

    def test_reference_capture_entries_match_published_assets(self):
        manifest = json.loads((ROOT / 'website' / 'reference-images.json').read_text(encoding='utf-8'))
        entries = {entry['id']: entry for entry in manifest['images']
                   if entry['id'].startswith('ui.filer.fr01e-')}
        self.assertEqual(len(entries), 6)
        assets = ROOT / 'website' / 'src' / 'assets' / 'reference'
        for entry in entries.values():
            with self.subTest(entry=entry['id']):
                data = (assets / entry['path']).read_bytes()
                self.assertEqual(entry['sha256'], hashlib.sha256(data).hexdigest())
                self.assertEqual(entry['size'], len(data))
                self.assertEqual((entry['width'], entry['height']), (640, 480))
                sidecar = (assets / (entry['path'] + '.license')).read_text(encoding='utf-8')
                self.assertIn('LicenseRef-DeskMate-Documentary-Capture', sidecar)


if __name__ == '__main__':
    unittest.main()
