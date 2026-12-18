"""FR-01F native selected-record membership, comparisons and index boundaries.

The tests read the committed FR-01F native Filer saves and the sanitized
evidence record directly. They pin the direct membership observations, typed
comparison results, long-prefix routes, record IDs through 255, bounded
stale-tail acceptance and publication metadata.
"""
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

from deskmate_formats import database, filer

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated'
FILER = FIXTURES / 'filer'
EXAMPLE = ROOT / 'tests' / 'fixtures' / 'example-derived'
EXAMPLE_FILER = EXAMPLE / 'filer'
SENTINEL = database.INDEX_SENTINEL

MEMBERSHIP_IDS = [21, 17, 27, 24, 19, 26, 16, 29, 22, 31, 18, 23, 28, 20, 25, 30]
PREFIX_LONG_ROUTE = bytes.fromhex('41424344454647484901')
SPLIT_PREFIX_ROUTE = bytes.fromhex('53484152454450524501')


def manifest():
    return json.loads((FIXTURES / 'manifest.json').read_text(encoding='utf-8'))


def example_manifest():
    return json.loads((EXAMPLE / 'manifest.json').read_text(encoding='utf-8'))


def evidence():
    return json.loads((ROOT / 'docs' / 'evidence' /
                       'fr01f-selected-comparisons-20261217.json').read_text(encoding='utf-8'))


class PublishedFixturesTest(unittest.TestCase):
    def test_membership_sort_keeps_identity_and_sorted_display_separate(self):
        path = FILER / 'qrecord-sorted-membership-16-20261217.fil'
        snapshot = filer.parse_file(path)
        table = snapshot.table('DATA')
        self.assertEqual(table.record_count, 16)
        self.assertEqual(table.tokens[8:], (b'1',))
        self.assertEqual(table.index_pages, (7,))
        self.assertEqual(table.data_pages, (6,))
        self.assertEqual(tuple(len(g.entries) for g in table.index_groups), (16, 0, 0, 0))
        self.assertTrue(all(g.routing_key == SENTINEL for g in table.index_groups))
        self.assertEqual([e.record_id for e in table.entries], MEMBERSHIP_IDS)
        physical = sorted(table.rows, key=lambda row: row.offset)
        self.assertEqual([row.fields[0].decode('ascii') for row in physical],
                         ['T07', 'T02', 'T11', 'T05', 'T14', 'T01', 'T09', 'T12',
                          'T04', 'T15', 'T06', 'T03', 'T13', 'T08', 'T16', 'T10'])
        self.assertEqual([row.fields[0].decode('ascii') for row in table.rows],
                         [f'T{i:02d}' for i in range(1, 17)])

    def test_long_and_split_prefix_routes_use_first_nine_key_bytes(self):
        for name, route, terminal in (
                ('qrecord-sorted-prefix-long-42-20261217.fil', PREFIX_LONG_ROUTE,
                 b'ABCDEFGHIJKL19'),
                ('qrecord-sorted-prefix-split-42-20261217.fil', SPLIT_PREFIX_ROUTE,
                 b'SHAREDPREB09')):
            with self.subTest(name=name):
                table = filer.parse_file(FILER / name).table('DATA')
                self.assertEqual(table.record_count, 42)
                self.assertEqual(tuple(len(g.entries) for g in table.index_groups),
                                 (20, 22, 0, 0))
                self.assertEqual(table.index_groups[0].routing_key, route)
                self.assertEqual(database.index_prefix((terminal,), (1,)), route)
                self.assertTrue(all(g.routing_key == SENTINEL
                                    for g in table.index_groups[1:]))
                keys = [row.fields[0].decode('ascii') for row in table.rows]
                self.assertEqual(len(set(keys)), 42)
        long_keys = [row.fields[0].decode('ascii') for row in
                     filer.parse_file(FILER / 'qrecord-sorted-prefix-long-42-20261217.fil')
                     .table('DATA').rows]
        self.assertTrue(all(key.startswith('ABCDEFGHIJKL') for key in long_keys))
        split_keys = [row.fields[0].decode('ascii') for row in
                      filer.parse_file(FILER / 'qrecord-sorted-prefix-split-42-20261217.fil')
                      .table('DATA').rows]
        self.assertEqual({key[:10] for key in split_keys},
                         {f'SHAREDPRE{letter}' for letter in 'ABCDE'})

    def test_native_save_uses_every_one_byte_identifier_16_to_255(self):
        table = filer.parse_file(
            FILER / 'qrecord-native-id255-240-20261217.fil').table('DATA')
        self.assertEqual(table.record_count, 240)
        self.assertEqual(table.index_pages, (7, 9))
        self.assertEqual(table.data_pages, (6, 8))
        self.assertEqual(tuple(len(g.entries) for g in table.index_groups),
                         (41, 41, 41, 41, 41, 35, 0, 0))
        ids = sorted(row.record_id for row in table.rows)
        self.assertEqual(ids, list(range(16, 256)))
        self.assertEqual(table.next_id_candidate, 272)
        added = {row.fields[0].decode('ascii'): row.record_id
                 for row in table.rows if row.fields[0].startswith(b'N')}
        self.assertEqual(added, {f'N{i:02d}': 245 + i for i in range(1, 11)})
        self.assertTrue(all(g.routing_key == SENTINEL for g in table.index_groups))

    def test_carmaint_comparison_fixture_structure_and_values(self):
        path = EXAMPLE_FILER / 'carmaint-fr01f-comparison-13-20261217.fil'
        table = filer.parse_file(path).table('DATA')
        self.assertEqual(table.record_count, 13)
        self.assertEqual(table.tokens[8:], (b'3', b'1'))
        physical = sorted(table.rows, key=lambda row: row.offset)
        self.assertEqual([row.record_id for row in physical], list(range(16, 29)))
        self.assertEqual([e.record_id for e in table.entries], list(range(17, 29)) + [16])
        rows = {row.fields[2].decode('ascii'): row.fields for row in table.rows}
        self.assertEqual(set(rows), {'ZULU7Q9', 'ALFA2', 'MIKE7Q9',
                                    *{f'R{i:02d}' for i in range(1, 11)}})
        self.assertEqual(rows['ZULU7Q9'][3], b'SHOP7Q9')
        self.assertEqual(rows['ALFA2'][3], b'BAY2')
        self.assertEqual(rows['MIKE7Q9'][3], b'CCC3')
        for original in ('ZULU7Q9', 'ALFA2', 'MIKE7Q9'):
            self.assertEqual(rows[original][0], b'')
            self.assertEqual(rows[original][1], b'')
            self.assertEqual(rows[original][4:], (b'', b'', b''))
        expected_r01 = (b'01012026', b'0', b'R01', b'alpha', b'ONE', b'0', b'0')
        expected_r10 = (b'01012028', b'11', b'R10', b'zz', b'TEN', b'11', b'11')
        self.assertEqual(rows['R01'], expected_r01)
        self.assertEqual(rows['R10'], expected_r10)

    def test_published_entries_match_files_and_sidecars(self):
        entries = {entry['path']: entry for entry in manifest()['fixtures']}
        names = ('qrecord-sorted-membership-16-20261217.fil',
                 'qrecord-sorted-prefix-long-42-20261217.fil',
                 'qrecord-sorted-prefix-split-42-20261217.fil',
                 'qrecord-native-id255-240-20261217.fil')
        for name in names:
            with self.subTest(name=name):
                data = (FILER / name).read_bytes()
                entry = entries[f'filer/{name}']
                self.assertEqual(entry['size'], len(data))
                self.assertEqual(entry['sha256'], hashlib.sha256(data).hexdigest())
                self.assertEqual(entry['campaign'], 'format-fr01f-filer-selected-records')
                self.assertTrue(entry['synthetic_data'])
                self.assertTrue(entry['native_saved'])
                sidecar = (FILER / (name + '.license')).read_text(encoding='utf-8')
                self.assertIn('GPL-3.0-or-later OR CC-BY-4.0', sidecar)
        example_entries = {entry['path']: entry for entry in example_manifest()['fixtures']}
        self.assertEqual(len(example_entries), 12)
        entry = example_entries['filer/carmaint-fr01f-comparison-13-20261217.fil']
        data = (EXAMPLE_FILER / 'carmaint-fr01f-comparison-13-20261217.fil').read_bytes()
        self.assertEqual(entry['size'], len(data))
        self.assertEqual(entry['sha256'], hashlib.sha256(data).hexdigest())
        self.assertFalse(entry['synthetic_data'])
        self.assertTrue(entry['third_party_content'])
        sidecar = (EXAMPLE_FILER / 'carmaint-fr01f-comparison-13-20261217.fil.license').read_text(
            encoding='utf-8')
        self.assertIn('LicenseRef-Third-Party-Tandy-Example-Document', sidecar)


class ReaderBoundaryTest(unittest.TestCase):
    def test_filer_profile_accepts_native_stale_tails_but_default_stays_strict(self):
        for path in (FILER / 'qrecord-explicit-sort-clear-42-20261215.fil',
                     EXAMPLE_FILER / 'carmaint-sort-serviced-key-20261129.fil',
                     EXAMPLE_FILER / 'carmaint-sort-empty-key-20261129.fil'):
            with self.subTest(path=path.name):
                data = path.read_bytes()
                filer.parse_bytes(data)
                with self.assertRaises(database.DatabaseError) as caught:
                    database.parse_bytes(data, allow_retired=True,
                                         allow_legacy_filer_schema=True)
                self.assertEqual(caught.exception.code, 'unsupported_layout')

    def test_arbitrary_directory_tail_remains_refused_by_filer_profile(self):
        original = (FILER / 'qrecord-sorted-membership-16-20261217.fil').read_bytes()
        # Put an arbitrary nonzero byte after the last descriptor's terminator.
        tail_variant = bytearray(original)
        cursor = database.PAGE_SIZE
        while tail_variant[cursor] != 3:
            end = tail_variant.find(b'\x01\x02', cursor, 2 * database.PAGE_SIZE)
            cursor = end + 2
        directory_end = cursor
        tail_variant[directory_end + 1] = 0x58
        with self.assertRaises(database.DatabaseError) as caught:
            filer.parse_bytes(bytes(tail_variant))
        self.assertEqual(caught.exception.code, 'unsupported_layout')
        self.assertEqual(caught.exception.offset, directory_end)


class EvidenceTest(unittest.TestCase):
    def test_evidence_accounting_trials_and_probes(self):
        record = evidence()
        self.assertEqual(record['campaign'], 'format-fr01f-filer-selected-records')
        self.assertEqual(len(record['trials']), 37)
        accounting = record['accounting']
        self.assertEqual(accounting['completed_trials'], 37)
        self.assertEqual(accounting['successful_sessions'], 37)
        self.assertEqual(accounting['measured_sessions'], 37)
        self.assertEqual(accounting['measured_sessions_ms'], 6268220)
        self.assertEqual(accounting['failed_sessions'], 1)
        self.assertEqual(accounting['recorded_launches'], 38)
        self.assertIsNone(accounting['failed_sessions_guest_ms'])
        self.assertEqual(accounting['failed_sessions_guest_time'], 'unknown, not zero')
        self.assertEqual(accounting['reservations_held'], 0)
        self.assertTrue(accounting['unrelated_uncertain_reservation_untouched'])
        by_name = {t['trial']: t for t in record['trials']}
        self.assertEqual(sum(1 for t in record['trials'] if t['kind'] == 'find'), 26)
        self.assertEqual(sum(1 for t in record['trials'] if t['kind'] == 'probe'), 6)
        self.assertEqual(sum(1 for t in record['trials'] if 'find_observation' in t), 26)
        self.assertEqual(sum(1 for t in record['trials'] if 'probe_observation' in t), 6)
        self.assertEqual(sum(1 for t in record['trials'] if 'index_observation' in t), 4)
        for trial in record['trials']:
            if trial['kind'] in ('find', 'probe'):
                self.assertTrue(trial['saved_equal_to_candidate'], trial['trial'])
            if trial['kind'] in ('find', 'probe'):
                self.assertIsNone(trial['structure_error'], trial['trial'])
        self.assertEqual(by_name['membership-pilot']['find_observation']['membership'],
                         ['T11', 'T14', 'T09', 'T12', 'T15', 'T13', 'T16', 'T10'])
        self.assertEqual(by_name['membership-sorted-find']['find_observation']['membership'],
                         [f'T{i:02d}' for i in range(9, 17)])
        backward = {
            'membership-backward-unsorted': (['T16', 'T13', 'T15', 'T12', 'T09',
                                              'T14', 'T11'], 'T11', 'T10'),
            'membership-backward-sorted': (['T15', 'T14', 'T13', 'T12', 'T11',
                                            'T10', 'T09'], 'T09', 'T16'),
        }
        for name, (cycle, first, last) in backward.items():
            with self.subTest(trial=name):
                observation = by_name[name]['find_observation']
                self.assertEqual(observation['count_text'],
                                 '8 records are selected out of the 16 in the file.')
                self.assertEqual((observation['selected'], observation['total']), (8, 16))
                self.assertEqual(observation['selected_membership'],
                                 [f'T{i:02d}' for i in range(9, 17)])
                self.assertEqual(observation['ctrl_first'], first)
                self.assertEqual(observation['ctrl_previous_after_first'], first)
                self.assertEqual(observation['ctrl_last'], last)
                self.assertEqual(observation['backward_traversal_order'],
                                 [last] + cycle)
                self.assertEqual(observation['previous_steps'], cycle + [first] * 3)
                self.assertEqual(observation['previous_steps_to_first'], 7)
                self.assertEqual(observation['extra_previous_steps_after_first'], 3)
                self.assertEqual(observation['previous_saturates_at'], first)
                self.assertTrue(observation['previous_after_first_saturated'])
        follow_up = record['follow_up']
        self.assertEqual(follow_up['date'], '2026-12-18')
        self.assertEqual(follow_up['trials'],
                         ['membership-backward-unsorted', 'membership-backward-sorted'])
        self.assertFalse(follow_up['unrelated_trials_rerun'])
        self.assertEqual(follow_up['accounting_delta'], {
            'completed_trials': 2, 'measured_sessions_ms': 338642,
            'recorded_launches': 2, 'published_captures': 2})
        self.assertEqual(by_name['cmp-mileage-ge']['find_observation']['membership'],
                         [f'R{i:02d}' for i in range(2, 11)])
        self.assertEqual(by_name['cmp-next-range']['find_observation']['membership'],
                         ['R04', 'R05', 'R10'])
        self.assertEqual(by_name['cmp-date-le']['find_observation']['membership'],
                         ['ALFA2', 'MIKE7Q9', 'R01', 'R02', 'R05', 'R10', 'ZULU7Q9'])
        self.assertEqual(by_name['cmp-date-range']['find_observation']['membership'],
                         [f'R{i:02d}' for i in range(2, 11)])
        for name in ('probe-tab-from-to', 'probe-tab-ge', 'probe-none-enter',
                     'probe-from-blank-second', 'probe-mileage-letters',
                     'probe-next-letters'):
            self.assertIn('observed', by_name[name]['probe_observation'])
        self.assertEqual(by_name['probe-from-blank-second']['probe_observation']
                         ['validation_message'], 'You must enter a value in the edit field.')
        self.assertEqual(by_name['probe-mileage-letters']['probe_observation']
                         ['validation_message'], 'You must enter a value in the edit field.')
        self.assertIsNone(by_name['probe-none-enter']['probe_observation']
                          ['validation_message'])
        self.assertEqual(by_name['probe-next-letters']['probe_observation']['displayed'],
                         ',  1.2')
        self.assertEqual(by_name['sort-prefix-long']['index_observation']['finite_route_hex'],
                         PREFIX_LONG_ROUTE.hex())
        self.assertEqual(by_name['sort-prefix-long-split']['index_observation']
                         ['finite_route_hex'], SPLIT_PREFIX_ROUTE.hex())
        ids = by_name['ids-230-add10']['index_observation']
        self.assertEqual((ids['saved_records'], ids['saved_min_id'], ids['saved_max_id']),
                         (240, 16, 255))
        self.assertTrue(ids['all_ids_16_255_present'])
        baseline = record['reusable_baseline']
        self.assertEqual(baseline['id'], 'fr01f-mouse-ready-20261217')
        self.assertEqual(baseline['image_sha256'],
                         '53ff39c492b8929c2b1b163704190a27533bf0c4a5d20f74dff7af7b33b43eb2')
        self.assertIn('reconstruction', baseline)
        tooling = record['tooling_observations']
        self.assertIn('port_allocation_contention', tooling)
        self.assertIn('orphaned_emulator_recovery', tooling)
        self.assertIn('follow_up', tooling)

    def test_reference_capture_entries_match_published_assets_and_report(self):
        manifest = json.loads((ROOT / 'website' / 'reference-images.json').read_text(encoding='utf-8'))
        entries = {entry['id']: entry for entry in manifest['images']
                   if entry['id'].startswith('ui.filer.fr01f-')}
        self.assertEqual(len(entries), 13)
        assets = ROOT / 'website' / 'src' / 'assets' / 'reference'
        for entry in entries.values():
            with self.subTest(entry=entry['id']):
                data = (assets / entry['path']).read_bytes()
                self.assertEqual(entry['sha256'], hashlib.sha256(data).hexdigest())
                self.assertEqual(entry['size'], len(data))
                self.assertEqual((entry['width'], entry['height']), (640, 480))
                self.assertEqual(entry['page_id'], 'research.filer-selected-comparisons')
                self.assertEqual(entry['source_sha256'], entry['sha256'])
                sidecar = (assets / (entry['path'] + '.license')).read_text(encoding='utf-8')
                self.assertIn('LicenseRef-DeskMate-Documentary-Capture', sidecar)
        record = evidence()
        publication = record['publication']
        self.assertEqual(publication['captures'],
                         'website/src/assets/reference/format-fr01f/')
        captures = publication['observations']
        self.assertEqual({item['id'] for item in captures}, set(entries))
        for item in captures:
            expected = 'website/src/assets/reference/' + entries[item['id']]['path']
            self.assertEqual(item['path'], expected)
            self.assertTrue((ROOT / item['path']).is_file())
        report_path = ROOT / 'docs' / 'research' / 'filer-selected-comparisons-20261217.md'
        report = report_path.read_text(encoding='utf-8')
        embeds = re.findall(r'!\[[^\]]*\]\(([^)]+)\)', report)
        self.assertEqual(len(embeds), 13)
        for embed in embeds:
            self.assertTrue((ROOT / 'docs' / 'research' / embed).resolve().is_file(), embed)
        for heading in {entry['section_heading'] for entry in entries.values()}:
            self.assertIn('## ' + heading + '\n', report)
        page_map = json.loads((ROOT / 'docs' / 'site' / 'page-map.json').read_text(encoding='utf-8'))
        page = next(p for p in page_map['pages'] if p['id'] == 'research.filer-selected-comparisons')
        self.assertEqual(page['source'], 'docs/research/filer-selected-comparisons-20261217.md')
        self.assertEqual(page['slug'], 'research/filer-selected-comparisons')
        self.assertEqual(page['date'], '2026-12-17')

    def test_interaction_register_carries_general_and_application_findings(self):
        register = json.loads((ROOT / 'docs' / 'interaction' / 'register.json').read_text(encoding='utf-8'))
        self.assertIn('fr01f', register['sources'])
        observations = {o['id']: o for c in register['conventions']
                        for o in c['observations']}
        for obs_id in ('OBS-018', 'OBS-019', 'OBS-020', 'OBS-021', 'OBS-022', 'OBS-023'):
            self.assertEqual(observations[obs_id]['source'], 'fr01f')
        self.assertTrue(any(c['id'] == 'ENV-SELECTED-SET-NAVIGATION'
                            for c in register['conventions']))
        self.assertTrue(any(a['profile'] == 'filer-dialog-305-86box' and
                            a['convention'] == 'ENV-SELECTED-SET-NAVIGATION' and
                            'OBS-021' in a['observations']
                            for a in register['assessments']))
        obs = observations['OBS-021']['statement']
        self.assertIn('Ctrl+First T11 followed by Ctrl+Previous staying on T11', obs)
        self.assertIn('Ctrl+First T09 followed by Ctrl+Previous staying on T09', obs)
        self.assertIn('lower-bound saturation was directly observed', obs)


EXPERIMENT = ROOT / 'experiments' / 'fr01f-filer-selected-comparisons'
TOOLS_EXPERIMENTAL = ROOT / 'tools' / 'experimental'


def load_experiment_module(name, path):
    """Load an FR-01F experiment script without leaking its import path.

    The scripts bootstrap the checkout for a direct script run. Loading one as
    a module must not leave the checkout or tools directories on the shared
    path, whether the load succeeds or fails.
    """
    original = list(sys.path)
    try:
        sys.path.insert(0, str(EXPERIMENT))
        sys.path.insert(0, str(TOOLS_EXPERIMENTAL))
        spec = importlib.util.spec_from_file_location(f'fr01f_{name}_test', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path[:] = original


def load_experiment(name):
    return load_experiment_module(name, EXPERIMENT / f'{name}.py')


def added_path_entries(before, after):
    remaining = Counter(before)
    added = []
    for entry in after:
        if remaining[entry]:
            remaining[entry] -= 1
        else:
            added.append(entry)
    return added


def inside(path, base):
    try:
        Path(path).resolve().relative_to(base.resolve())
        return True
    except ValueError:
        return False


class ImportIsolationTest(unittest.TestCase):
    """Loading the FR-01F harness cannot move the run's package origin."""

    def test_loading_the_harness_restores_the_import_path(self):
        before = list(sys.path)
        module = load_experiment('run_trial')
        self.assertIsNotNone(module)
        self.assertEqual(sys.path, before)

    def test_loading_the_harness_does_not_add_the_checkout_source(self):
        source = ROOT / 'src'
        origin = sys.modules['deskmate_formats'].__file__
        for name in ('run_trial', 'preflight'):
            with self.subTest(script=name):
                saved = list(sys.path)
                try:
                    sys.path.insert(0, str(EXPERIMENT))
                    sys.path.insert(0, str(TOOLS_EXPERIMENTAL))
                    spec = importlib.util.spec_from_file_location(
                        f'fr01f_{name}_probe', EXPERIMENT / f'{name}.py')
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    added = added_path_entries(saved, sys.path)
                    self.assertEqual(
                        [entry for entry in added if inside(entry, source)], [])
                    self.assertEqual(sys.modules['deskmate_formats'].__file__, origin)
                finally:
                    sys.path[:] = saved

    def test_loader_restores_the_path_when_import_fails(self):
        before = list(sys.path)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'broken_harness.py'
            path.write_text(
                'import sys\n'
                'from pathlib import Path\n'
                'sys.path.insert(0, str(Path(__file__).resolve().parent))\n'
                'raise RuntimeError("intentionally broken harness")\n',
                encoding='utf-8')
            with self.assertRaisesRegex(RuntimeError, 'intentionally broken'):
                load_experiment_module('broken_harness', path)
        self.assertEqual(sys.path, before)


class BackwardNavigationHarnessTest(unittest.TestCase):
    def test_backward_trials_include_full_traversal_and_extra_previous(self):
        module = load_experiment('run_trial')
        expected = {
            'membership-backward-unsorted': ['T16', 'T13', 'T15', 'T12', 'T09',
                                             'T14', 'T11'],
            'membership-backward-sorted': ['T15', 'T14', 'T13', 'T12', 'T11',
                                           'T10', 'T09'],
        }
        for name, cycle in expected.items():
            with self.subTest(trial=name):
                trial = module.TRIALS[name]
                self.assertEqual(trial['kind'], 'find')
                self.assertEqual(trial['navigation'], 'membership-backward')
                self.assertEqual(trial['field_index'], 1)
                self.assertEqual((trial['operator'], trial['value']), ('ge', 'T09'))
                self.assertEqual(trial['backward_steps'], 10)
                self.assertGreater(trial['backward_steps'], len(cycle))
                actions = module.find_actions(trial)
                nav = []
                for index, action in enumerate(actions):
                    if action[0] != 'mod':
                        continue
                    self.assertEqual(actions[index + 2][0], 'shot')
                    nav.append((action[2], actions[index + 2][1]))
                self.assertEqual(nav, [
                    (module.CTRL_FIRST, 'nav-first'),
                    (module.CTRL_PREVIOUS, 'nav-prev-after-first'),
                    (module.CTRL_LAST, 'nav-last'),
                ] + [(module.CTRL_PREVIOUS, f'nav-back-{index:02d}')
                     for index in range(1, trial['backward_steps'] + 1)])


if __name__ == '__main__':
    unittest.main()
