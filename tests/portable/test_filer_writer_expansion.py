"""Controls for the FR-01B experiment gates and manifest reconciliation.

The campaign's first submission described three two-record databases as
"1 selected of 1" because the publisher counted the values it appended rather
than the records the database holds. These controls keep the native
observation, the appended-value count and the structural count separate, and
they keep the corrected runner from starting an application experiment without
the mouse-readiness gate.
"""
import importlib.util
import json
from pathlib import Path
import unittest
from contextlib import redirect_stdout
import io

from deskmate_formats import filer, filer_writer

ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT = ROOT / 'experiments/fr01b-filer-writer-expansion'
FIXTURES = ROOT / 'tests/fixtures/application-generated/filer'


def load(name):
    spec = importlib.util.spec_from_file_location(f'fr01b_{name}', EXPERIMENT / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def two_record_database():
    source = (FIXTURES / 'qrecord-one.fil').read_bytes()
    return filer_writer.append_record(source, ['M9K2'], index_position=1)


class ManifestCountTest(unittest.TestCase):
    """The saved database, not the appended values, supplies the total."""

    @classmethod
    def setUpClass(cls):
        cls.module = load('make_manifest')

    def test_structural_count_reads_the_whole_database(self):
        counts = self.module.derive_counts(two_record_database())
        self.assertEqual(counts['records_total'], 2)
        self.assertEqual(counts['index_tuples'], 2)
        self.assertEqual(counts['physical_rows'], 2)
        self.assertEqual(len(counts['record_ids']), 2)

    def test_appended_value_count_is_not_the_total(self):
        specimen = {'trial': 'a1-second-after', 'appended': ['M9K2'],
                    'observed': {'selected': 1, 'total': 1}}
        with self.assertRaises(ValueError) as caught:
            self.module.verify_counts(specimen, saved=two_record_database(),
                                      baseline_total=1)
        self.assertIn('the saved database holds 2 records', str(caught.exception))
        self.assertIn('native count reported 1', str(caught.exception))

    def test_retained_two_of_two_reconciles(self):
        specimen = {'trial': 'a1-second-after', 'appended': ['M9K2'],
                    'observed': {'selected': 2, 'total': 2}}
        counts = self.module.verify_counts(specimen, saved=two_record_database(),
                                           baseline_total=1)
        self.assertEqual(counts['records_total'], 2)

    def test_selection_must_realise_every_record(self):
        specimen = {'trial': 'a1-second-after', 'appended': ['M9K2'],
                    'observed': {'selected': 1, 'total': 2}}
        with self.assertRaises(ValueError):
            self.module.verify_counts(specimen, saved=two_record_database(),
                                      baseline_total=1)

    def test_parent_plus_appended_values_must_match(self):
        specimen = {'trial': 'a1-second-after', 'appended': ['M9K2', 'Z9Q5'],
                    'observed': {'selected': 2, 'total': 2}}
        with self.assertRaises(ValueError) as caught:
            self.module.verify_counts(specimen, saved=two_record_database(),
                                      baseline_total=1)
        self.assertIn('predicts 3', str(caught.exception))

    def test_committed_manifest_describes_the_two_and_three_record_specimens(self):
        self.module.check(verbose=False)
        manifest = json.loads((ROOT / 'tests/fixtures/application-generated/manifest.json')
                              .read_text(encoding='utf-8'))
        by_path = {entry['path']: entry for entry in manifest['fixtures']}
        second = by_path['filer/qrecord-native-append-second-20261207.fil']
        third = by_path['filer/qrecord-native-append-third-20261207.fil']
        self.assertEqual((second['records_selected'], second['records_total'],
                          second['appended_values']), (2, 2, 1))
        self.assertEqual((third['records_selected'], third['records_total'],
                          third['appended_values']), (3, 3, 3))
        self.assertEqual(second['origin'],
                         self.module.ORIGIN.format(
                             observation='Records -> Count showed 2 selected of 2'))

    def test_entry_reconciliation_rejects_the_original_defect(self):
        specimen = next(item for item in self.module.SPECIMENS
                        if item['trial'] == 'a1-second-after')
        saved = (FIXTURES / specimen['published']).read_bytes()
        parent = (ROOT / 'tests/fixtures/application-generated' / specimen['parent']).read_bytes()
        entry = self.module.build_entry(
            specimen, saved=saved,
            counts=self.module.derive_counts(saved), parent_bytes=parent)
        self.assertEqual(self.module.entry_problems(entry, specimen, saved=saved,
                                                    parent=parent), [])
        entry['records_total'] = 1
        entry['records_selected'] = 1
        problems = self.module.entry_problems(entry, specimen, saved=saved, parent=parent)
        self.assertTrue(any('records_total' in problem for problem in problems))
        self.assertTrue(any('records_selected' in problem for problem in problems))


class PreflightGateTest(unittest.TestCase):
    """A trial may not start without a measured, passing readiness receipt."""

    @classmethod
    def setUpClass(cls):
        cls.runner = load('run_trial')

    def good_receipt(self):
        return {
            'kind': self.runner.PREFLIGHT_KIND,
            'ok': True,
            'base': {'sha256': 'a' * 64},
            'driver': {'name': 'Logitech Mouse 6.00', 'resident': True,
                       'int33_present': True},
            'pointer': {'live': {'ticks_delta': 2},
                        'calibration': {'ok': True,
                                        'curves': {'x': [[4, 2]], 'y': [[4, 2]]}}},
        }

    def test_complete_receipt_is_accepted(self):
        self.assertEqual(
            self.runner.preflight_problems(self.good_receipt(), base_sha256='a' * 64), [])

    def test_missing_driver_is_refused(self):
        receipt = self.good_receipt()
        receipt['driver']['resident'] = False
        receipt['driver']['int33_present'] = False
        problems = self.runner.preflight_problems(receipt, base_sha256='a' * 64)
        self.assertTrue(any('resident' in problem for problem in problems))

    def test_stale_diagnostic_is_refused(self):
        receipt = self.good_receipt()
        receipt['pointer']['live']['ticks_delta'] = 0
        problems = self.runner.preflight_problems(receipt, base_sha256='a' * 64)
        self.assertTrue(any('advancing' in problem for problem in problems))

    def test_missing_calibration_axis_is_refused(self):
        receipt = self.good_receipt()
        del receipt['pointer']['calibration']['curves']['y']
        problems = self.runner.preflight_problems(receipt, base_sha256='a' * 64)
        self.assertTrue(any('y curve' in problem for problem in problems))

    def test_other_base_image_is_refused(self):
        problems = self.runner.preflight_problems(self.good_receipt(), base_sha256='b' * 64)
        self.assertTrue(any('different base image' in problem for problem in problems))

    def test_launcher_without_default_registry_resolution_is_refused(self):
        identity = {'resolves_default_registry': False,
                    'launch_module': str(Path(__file__))}
        problems = self.runner.launcher_problems(identity)
        self.assertTrue(any('default registry' in problem for problem in problems))

    def test_current_launcher_identity_is_accepted(self):
        self.assertEqual(self.runner.launcher_problems(self.runner.launcher_identity()), [])

    def test_listing_needs_no_trial_and_no_private_lab(self):
        stream = io.StringIO()
        with redirect_stdout(stream):
            self.assertEqual(self.runner.main(['--list']), 0)
        text = stream.getvalue()
        self.assertIn('a1-second-after', text)
        self.assertIn('preflight required: yes', text)

    def test_trial_without_preflight_is_refused(self):
        with self.assertRaises(SystemExit) as caught:
            self.runner.main(['a1-second-after', '--controller', 'c',
                              '--token-file', str(Path(__file__))])
        self.assertEqual(caught.exception.code, 2)


if __name__ == '__main__':
    unittest.main()
