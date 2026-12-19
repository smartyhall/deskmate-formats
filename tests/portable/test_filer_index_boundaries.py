"""FR-01C: measured Filer index group and page boundaries, and writer reproduction.

The campaign measured where a native Filer index opens a new group and a new
page. These controls keep the published specimens, the structure reader, the
campaign's manifest and the writer's reproduction tied to those measurements,
without needing an emulator: every assertion reads a committed file.
"""
import importlib.util
import json
from pathlib import Path
import sys
import unittest

from deskmate_formats import database, filer, filer_writer

ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT = ROOT / 'experiments/fr01c-filer-index-boundaries'
FIXTURES = ROOT / 'tests/fixtures/application-generated/filer'
GROUP_CAPACITY = database.INDEX_GROUP_CAPACITY


def load(name):
    """Import one campaign helper by path without changing the run's origin.

    CI installs a wheel and runs this suite from the checkout, so the origin of
    ``deskmate_formats`` is the installation. A helper that inserted
    ``<checkout>/src`` would silently replace it, and whether that happened would
    depend on import order. The path is therefore restored on every exit, so even
    a helper that fails cannot leak an entry into the run.
    """
    saved = list(sys.path)
    spec = importlib.util.spec_from_file_location(f'fr01c_{name}', EXPERIMENT / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = saved
    return module


def load_path(path, name):
    """Import one campaign module by path, restoring the path on every exit."""
    saved = list(sys.path)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = saved
    return module


def fixture(name):
    return (FIXTURES / name).read_bytes()


class ControllerAllowanceTest(unittest.TestCase):
    """The approved installation stays the executed controller after #289.

    CI-OPT-004 changed one packaged module after the reviewed installation was
    built, and application library 004 later synchronized its fixture allowlist.
    That module is not in the execution closure, so it cannot change what a
    launch runs, but its bytes differ from the installation. The gate may accept
    it only at the exact reviewed digest, and the campaign's writer stays the
    only permitted difference.
    """

    @classmethod
    def setUpClass(cls):
        cls.gate = load_path(
            ROOT / 'experiments/fr01b-filer-writer-expansion/controller_gate.py',
            'fr01c_controller_gate')

    def test_the_reviewed_merge_module_is_pinned_to_its_digest(self):
        relative = 'supervisor/repository_audit.py'
        pinned = self.gate.REVIEWED_POST_INSTALLATION_MERGES[relative]
        self.assertEqual(self.gate.sha256_file(ROOT / 'src/deskmate_formats' / relative),
                         pinned)
        self.assertEqual(self.gate.reviewed_merge_problems({relative: pinned}), [])
        self.assertTrue(self.gate.reviewed_merge_problems({relative: '0' * 64}))
        self.assertEqual(self.gate.reviewed_merge_problems({}), [])
        self.assertEqual(self.gate.PERMITTED_DIFFERENCES, ('filer_writer.py',))


class HelperImportTest(unittest.TestCase):
    """Loading a campaign helper cannot move the run's package origin.

    The helpers are standalone scripts, so they bootstrap the checkout only for a
    direct ``python path/to/helper.py`` run. Importing them, which this suite
    does, must leave ``sys.path`` and the resolved package exactly as they were.
    """

    def test_every_helper_import_keeps_the_path_and_the_package_origin(self):
        origin = sys.modules['deskmate_formats'].__file__
        for name in ('structure', 'candidates', 'make_manifest', 'make_evidence',
                     'register_images'):
            with self.subTest(helper=name):
                before = list(sys.path)
                module = load(name)
                self.assertIsNotNone(module)
                self.assertEqual(sys.path, before,
                                 f'{name}.py changed sys.path when it was imported')
                self.assertEqual(sys.modules['deskmate_formats'].__file__, origin)

    def test_each_helper_reads_the_same_bounded_reader_or_writer(self):
        self.assertIs(load('structure').database, database)
        self.assertIs(load('candidates').filer_writer, filer_writer)
        self.assertIs(load('make_manifest').structure.database, database)
        self.assertIs(load('make_evidence').structure.database, database)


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

    def test_the_shared_reader_accepts_the_measured_chained_index_and_wide_ids(self):
        """FR-01E extended the bounded Filer reader over the FR-01C native save."""
        snapshot = filer.parse_bytes(fixture('qrecord-native-page-165-20261214.fil'))
        table = snapshot.table('DATA')
        self.assertEqual(table.record_count, 165)
        self.assertEqual(table.index_pages, (7, 9))
        self.assertEqual(table.data_pages, (6, 8))
        self.assertEqual([len(group.entries) for group in table.index_groups],
                         [41, 41, 41, 41, 1, 0, 0, 0])
        self.assertEqual({row.record_id for row in table.rows},
                         set(range(16, 181)))
        for name in ('qrecord-native-page-164-20261214.fil',
                     'qrecord-native-page-165-w6-20261214.fil'):
            with self.subTest(name=name):
                filer.parse_bytes(fixture(name))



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
        self.assertEqual(evidence['writer_reproduction']['controls_compared'], 16)
        self.assertEqual([entry['trial'] for entry in evidence['candidate_acceptance']],
                         ['w-t042', 'w-t165', 'w-t042-nav', 'w-t165-nav'])
        self.assertEqual([entry['trial'] for entry in evidence['contract_probes']],
                         ['w-probe-menu'])
        self.assertEqual(evidence['sessions']['reservations_held'], 0)
        self.assertEqual(evidence['acceptance_navigation']['accelerators']['last'], 'Ctrl+L')
        self.assertIn('not a rule of the Filer allocator', ' '.join(evidence['findings']))
