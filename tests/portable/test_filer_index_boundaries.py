"""FR-01C: measured Filer index group and page boundaries, and writer reproduction.

The campaign measured where a native Filer index opens a new group and a new
page. These controls keep the published specimens, the structure reader, the
campaign's manifest and the writer's reproduction tied to those measurements,
without needing an emulator: every assertion reads a committed file.
"""
import importlib.util
import json
from pathlib import Path
import unittest

from deskmate_formats import database, filer_writer

ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT = ROOT / 'experiments/fr01c-filer-index-boundaries'
FIXTURES = ROOT / 'tests/fixtures/application-generated/filer'
GROUP_CAPACITY = database.INDEX_GROUP_CAPACITY


def load(name):
    spec = importlib.util.spec_from_file_location(f'fr01c_{name}', EXPERIMENT / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fixture(name):
    return (FIXTURES / name).read_bytes()


class StructureReaderTest(unittest.TestCase):
    """The tolerant reader describes pages, groups and chains as data."""

    @classmethod
    def setUpClass(cls):
        cls.structure = load('structure')

    def summary(self, name):
        return self.structure.summary(fixture(name))

    def test_group_capacity_is_41_and_the_42nd_tuple_opens_group_1(self):
        single = self.summary('qrecord-native-group-21-20261214.fil')
        self.assertEqual(single['index_pages'], [7])
        self.assertEqual([value['tuples'] for value in single['group_ranges'].values()],
                         [21, 0, 0, 0])
        full = self.summary('qrecord-native-group-42-20261214.fil')
        self.assertEqual([value['tuples'] for value in full['group_ranges'].values()],
                         [GROUP_CAPACITY, 1, 0, 0])
        self.assertEqual(GROUP_CAPACITY, 41)

    def test_one_page_holds_four_full_groups_and_the_next_tuple_opens_a_page(self):
        page = self.summary('qrecord-native-page-164-20261214.fil')
        self.assertEqual(page['index_pages'], [7])
        self.assertEqual([value['tuples'] for value in page['group_ranges'].values()],
                         [41, 41, 41, 41])
        self.assertEqual(page['data_pages'], [6, 8])
        self.assertEqual(page['size'], 9216)
        self.assertEqual(database.page_link(fixture(
            'qrecord-native-page-164-20261214.fil'), 9), 0xFFF)

        grown = self.summary('qrecord-native-page-165-20261214.fil')
        self.assertEqual(grown['index_pages'], [7, 9])
        self.assertEqual([value['tuples'] for value in grown['group_ranges'].values()],
                         [41, 41, 41, 41, 1, 0, 0, 0])
        self.assertEqual(grown['size'], 10240)

    def test_the_new_index_page_is_chained_and_the_extent_marker_moves(self):
        data = fixture('qrecord-native-page-165-20261214.fil')
        self.assertEqual(database.page_link(data, 7), 9)
        self.assertEqual(database.page_link(data, 9), 0xFF8)
        self.assertEqual(database.page_link(data, 10), 0xFFF)
        self.assertEqual(data[9 * database.PAGE_SIZE:9 * database.PAGE_SIZE + 40],
                         (b'\xff' * 9 + b'\x00') * 4)
        first = data[9 * database.PAGE_SIZE + 40:9 * database.PAGE_SIZE + 46]
        self.assertEqual(first, (8).to_bytes(2, 'little') + (296).to_bytes(2, 'little')
                         + (0xB4).to_bytes(2, 'little'))
        # Page 8 holds the rows after the first DATA page filled, so the 165th
        # row starts at offset 296: 38 eight-byte rows, the last at 296.

    def test_every_routing_key_is_the_sentinel(self):
        for name in ('qrecord-native-group-21-20261214.fil',
                     'qrecord-native-group-42-20261214.fil',
                     'qrecord-native-page-164-20261214.fil',
                     'qrecord-native-page-165-20261214.fil',
                     'qrecord-native-page-165-w6-20261214.fil'):
            with self.subTest(name=name):
                summary = self.summary(name)
                self.assertTrue(all(value['sentinel'] for value in summary['group_ranges'].values()))

    def test_insertion_order_survives_the_save(self):
        summary = self.summary('qrecord-native-group-42-desc-20261214.fil')
        keys = [entry[0] for entry in summary['index_order_keys']]
        self.assertEqual(keys[0], 'F7Q9')
        self.assertEqual(keys[1], 'R056')
        self.assertEqual(keys[-1], 'R016')
        self.assertEqual([row['fields'][0] for row in summary['physical_rows']], keys)
        self.assertEqual([value['tuples'] for value in summary['group_ranges'].values()],
                         [41, 1, 0, 0])

    def test_key_width_does_not_move_the_boundary(self):
        summary = self.summary('qrecord-native-page-165-w6-20261214.fil')
        self.assertEqual(summary['index_pages'], [7, 9])
        self.assertEqual([value['tuples'] for value in summary['group_ranges'].values()],
                         [41, 41, 41, 41, 1, 0, 0, 0])
        widths = {len(entry[0]) for entry in summary['index_order_keys'] if entry[0] != 'F7Q9'}
        self.assertEqual(widths, {6})

    def test_the_shared_strict_reader_still_refuses_a_chained_index(self):
        with self.assertRaises(database.DatabaseError) as caught:
            filer_writer.filer.parse_bytes(fixture('qrecord-native-page-165-20261214.fil'))
        self.assertIn(caught.exception.code, ('unsupported_layout', 'long/unknown '
                                              'record ID framing'))


class WriterReproductionTest(unittest.TestCase):
    """The writer rebuilds every published native save byte for byte."""

    @classmethod
    def setUpClass(cls):
        cls.candidates = load('candidates')

    def test_every_published_native_save_is_reproduced(self):
        for name, total, options in (
                ('qrecord-native-group-21-20261214.fil', 21, {}),
                ('qrecord-native-group-42-20261214.fil', 42, {}),
                ('qrecord-native-group-42-desc-20261214.fil', 42, {'order': 'descending'}),
                ('qrecord-native-page-164-20261214.fil', 164, {}),
                ('qrecord-native-page-165-20261214.fil', 165, {}),
                ('qrecord-native-page-165-w6-20261214.fil', 165, {'width': 6})):
            with self.subTest(name=name):
                self.assertEqual(self.candidates.build(total, **options), fixture(name))

    def test_eighty_and_eighty_one_records_stay_on_one_index_page(self):
        """The refuted prediction, from the writer the boundary measurements changed."""
        for total in (79, 80, 81, 82):
            with self.subTest(total=total):
                profile = filer_writer._profile(self.candidates.build(total))
                self.assertEqual(len(profile['index_pages']), 1)
                self.assertEqual(len(profile['data_pages']), 1)

    def test_an_unsupported_key_width_is_refused(self):
        with self.assertRaises(ValueError):
            self.candidates.build(3, width=5)


class ManifestTest(unittest.TestCase):
    """The published specimens and their entries reconcile without the lab."""

    @classmethod
    def setUpClass(cls):
        cls.manifest = load('make_manifest')

    def test_committed_entries_reconcile(self):
        self.assertEqual(self.manifest.check(verbose=False), 6)

    def test_each_entry_states_the_measured_structure(self):
        manifest = json.loads((ROOT / 'tests/fixtures/application-generated/manifest.json')
                              .read_text(encoding='utf-8'))
        by_path = {entry['path']: entry for entry in manifest['fixtures']}
        page = by_path['filer/qrecord-native-page-165-20261214.fil']
        self.assertEqual(page['records_total'], 165)
        self.assertEqual(page['index_pages'], [7, 9])
        self.assertEqual(page['data_pages'], [6, 8])
        self.assertEqual(page['group_occupancy'], [41, 41, 41, 41, 1, 0, 0, 0])
        self.assertEqual(set(page['routing_keys']), {'sentinel'})
        self.assertEqual(page['native_count_observation'],
                         'Records -> Count showed 165 selected out of 165')
        self.assertTrue(page['preflight'].startswith('version-1 measured receipt'))


class EvidenceTest(unittest.TestCase):
    """The sanitized evidence record agrees with the published fixtures."""

    def test_evidence_trials_match_the_committed_structure(self):
        evidence = json.loads((ROOT / 'docs/evidence/fr01c-index-boundaries-20261214.json')
                              .read_text(encoding='utf-8'))
        by_trial = {trial['trial']: trial for trial in evidence['trials']}
        self.assertEqual(by_trial['n-t165']['index_pages'], [7, 9])
        self.assertEqual(by_trial['n-t165']['records'], 165)
        self.assertEqual(by_trial['n-t081']['index_pages'], [7])
        self.assertEqual(by_trial['n-t164']['records'], 164)
        self.assertEqual(evidence['boundaries']['group_capacity_tuples'], 41)
        self.assertEqual(evidence['boundaries']['second_index_page_threshold_tuples'], 165)
        self.assertEqual(evidence['writer_reproduction']['byte_identical'], 15)
        self.assertEqual(len(evidence['candidate_acceptance']), 2)
        self.assertIn('not a rule of the Filer allocator', ' '.join(evidence['findings']))
