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
import subprocess
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stdout
import io

from deskmate_formats import filer, filer_writer

ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT = ROOT / 'experiments/fr01b-filer-writer-expansion'
FIXTURES = ROOT / 'tests/fixtures/application-generated/filer'


def load(name):
    """Load an experiment script without leaking its path setup to other tests.

    These runners put their own directories, and the checkout's ``src``, on
    ``sys.path`` when they execute. That is right for a script, but a portable
    test process shares its path with every other module: leaving the checkout
    first made ``test_lab_provenance`` report a shadow installation, because a
    checkout copy then preceded the installed controller.
    """
    original = list(sys.path)
    try:
        spec = importlib.util.spec_from_file_location(f'fr01b_{name}', EXPERIMENT / f'{name}.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path[:] = original


def two_record_database():
    source = (FIXTURES / 'qrecord-one.fil').read_bytes()
    return filer_writer.append_record(source, ['M9K2'], index_position=1)


class ImportPathTest(unittest.TestCase):
    """A loaded runner must not leave the checkout on the shared import path."""

    def test_loading_a_runner_restores_the_import_path(self):
        before = list(sys.path)
        load('run_trial')
        self.assertEqual(sys.path, before)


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
        cls.branch = 'freebuff/format-FR01B-filer-writer-expansion'

    def good_controller(self):
        return {'source_commit': 'a47bb6c0489d30bd7c6a61b6f82c6ef267f6bbae',
                'identity_scheme': 'package-tree-sha256-v1',
                'installation_digest':
                    'd47e55d4b0a46ce612a773eff5dbf6cf185580033b891db6accb8aa02144c47b',
                'module_count': 148,
                'wheel_sha256':
                    'be58fdc676a08cf0eea3162c32dc2d96a4c430fde5df5307509445359aaaa9b5',
                'origin_kind': 'installed', 'verdict': 'verified',
                'execution_route': self.good_route()}

    def good_route(self):
        """The execution route a receipt binds: measured closure, one permitted diff."""
        return {'scheme': self.runner.gate.EXECUTION_CLOSURE_SCHEME,
                'entry_modules': list(self.runner.gate.ENTRY_MODULES),
                'closure_modules': self.runner.gate.APPROVED_CLOSURE_MODULES,
                'closure_digest': self.runner.gate.APPROVED_CLOSURE_DIGEST,
                'package_files': 304,
                'permitted_differences': list(self.runner.gate.PERMITTED_DIFFERENCES)}

    def good_receipt(self):
        return {
            'kind': self.runner.PREFLIGHT_KIND,
            'version': self.runner.PREFLIGHT_VERSION,
            'campaign': self.runner.CAMPAIGN,
            'branch': self.branch,
            'evidence_kind': self.runner.EVIDENCE_KIND,
            'ok': True,
            'sealed_baseline_modified': False,
            'controller': self.good_controller(),
            'base': {'trial': self.runner.BASE_PARENT,
                     'parent': self.runner.SEALED_PARENT,
                     'sha256': 'a' * 64,
                     'machine_sha256': 'c' * 64},
            'launcher': {'launch_module_sha256': '1' * 64,
                         'launcher_module_sha256': '2' * 64},
            'diagnostic': {'sha256': self.runner.MDIAG_SHA256},
            'driver': {'name': 'Logitech Mouse 6.00', 'resident': True,
                       'int33_present': True,
                       'int33_evidence': 'MDIAG record found and advancing'},
            'pointer': {'live': {'ticks_delta': 2},
                        'calibration': {'ok': True,
                                        'curves': {'x': [[4, 2]], 'y': [[4, 2]]}}},
        }

    def test_complete_receipt_is_accepted(self):
        self.assertEqual(
            self.runner.preflight_problems(self.good_receipt(), base_sha256='a' * 64), [])
        self.assertEqual(self.runner.preflight_problems(
            self.good_receipt(), base_sha256='a' * 64, branch=self.branch,
            controller=self.good_controller(),
            launcher=self.good_receipt()['launcher']), [])

    def test_previous_receipt_contract_version_is_refused(self):
        for previous in (1, 2):
            receipt = self.good_receipt()
            receipt['version'] = previous
            problems = self.runner.preflight_problems(receipt, base_sha256='a' * 64)
            self.assertTrue(any('preflight version' in problem for problem in problems))

    def test_receipt_without_an_execution_route_is_refused(self):
        receipt = self.good_receipt()
        del receipt['controller']['execution_route']
        problems = self.runner.preflight_problems(receipt, base_sha256='a' * 64)
        self.assertTrue(any('no controller execution route' in problem
                            for problem in problems))

    def test_receipt_execution_closure_must_be_the_approved_one(self):
        receipt = self.good_receipt()
        receipt['controller']['execution_route']['closure_digest'] = '0' * 64
        problems = self.runner.preflight_problems(receipt, base_sha256='a' * 64)
        self.assertTrue(any('execution closure digest' in problem
                            for problem in problems))

    def test_receipt_with_an_unapproved_permitted_difference_is_refused(self):
        receipt = self.good_receipt()
        receipt['controller']['execution_route']['permitted_differences'] = [
            'filer_writer.py', 'automation/pointer.py']
        problems = self.runner.preflight_problems(receipt, base_sha256='a' * 64)
        self.assertTrue(any('permits' in problem for problem in problems))

    def test_receipt_from_another_execution_route_is_refused_when_consumed(self):
        route = self.good_route()
        other = dict(route, closure_digest='f' * 64)
        problems = self.runner.preflight_problems(
            self.good_receipt(), base_sha256='a' * 64, route=other)
        self.assertTrue(any('different controller execution route' in problem
                            for problem in problems))

    def test_synthetic_observation_cannot_qualify_a_native_trial(self):
        receipt = self.good_receipt()
        receipt['evidence_kind'] = 'synthetic'
        problems = self.runner.preflight_problems(receipt, base_sha256='a' * 64)
        self.assertTrue(any('measured laboratory evidence' in problem for problem in problems))
        del receipt['evidence_kind']
        problems = self.runner.preflight_problems(receipt, base_sha256='a' * 64)
        self.assertTrue(any('measured laboratory evidence' in problem for problem in problems))

    def test_receipt_from_another_branch_is_refused(self):
        problems = self.runner.preflight_problems(
            self.good_receipt(), base_sha256='a' * 64, branch='freebuff/another-branch')
        self.assertTrue(any('measured on branch' in problem for problem in problems))

    def test_receipt_from_another_controller_revision_is_refused(self):
        controller = self.good_controller()
        controller['installation_digest'] = 'f' * 64
        problems = self.runner.preflight_problems(
            self.good_receipt(), base_sha256='a' * 64, controller=controller)
        self.assertTrue(any('different controller' in problem
                            for problem in problems))
        receipt = self.good_receipt()
        receipt['controller'] = {}
        problems = self.runner.preflight_problems(receipt, base_sha256='a' * 64)
        self.assertTrue(any('controller identity' in problem for problem in problems))

    def test_unverified_controller_origin_in_a_receipt_is_refused(self):
        receipt = self.good_receipt()
        receipt['controller']['origin_kind'] = 'checkout'
        problems = self.runner.preflight_problems(receipt, base_sha256='a' * 64)
        self.assertTrue(any('origin_kind' in problem for problem in problems))

    def test_requalification_uses_separate_trial_identifiers(self):
        self.assertNotIn('a1-second-after', self.runner.TRIALS)
        self.assertIn('rq-a1-second-after', self.runner.TRIALS)
        self.assertEqual(self.runner.HISTORICAL_TRIALS['a1-second-after'],
                         'rq-a1-second-after')
        self.assertEqual(self.runner.REQUALIFICATION.name, 'requalification')

    def test_original_trial_identifier_is_never_re_run(self):
        with self.assertRaises(SystemExit) as caught:
            self.runner.main(['a1-second-after', '--controller', 'c',
                              '--token-file', str(Path(__file__))])
        self.assertEqual(caught.exception.code, 2)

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

    def test_other_base_trial_is_refused_even_with_equal_bytes(self):
        problems = self.runner.preflight_problems(
            self.good_receipt(), base_sha256='a' * 64, base_trial='trial:other-base')
        self.assertTrue(any('qualifies base trial' in problem for problem in problems))

    def test_incompatible_boot_configuration_is_refused(self):
        problems = self.runner.preflight_problems(
            self.good_receipt(), base_sha256='a' * 64, base_machine_sha256='d' * 64)
        self.assertTrue(any('boot configuration' in problem for problem in problems))

    def test_other_campaign_receipt_is_refused(self):
        receipt = self.good_receipt()
        receipt['campaign'] = 'another-campaign'
        problems = self.runner.preflight_problems(receipt, base_sha256='a' * 64)
        self.assertTrue(any('preflight campaign' in problem for problem in problems))

    def test_unpublished_diagnostic_is_refused(self):
        receipt = self.good_receipt()
        receipt['diagnostic']['sha256'] = 'e' * 64
        problems = self.runner.preflight_problems(receipt, base_sha256='a' * 64)
        self.assertTrue(any('MDIAG' in problem for problem in problems))

    def test_different_launcher_build_is_refused(self):
        problems = self.runner.preflight_problems(
            self.good_receipt(), base_sha256='a' * 64,
            launcher={'launch_module_sha256': '3' * 64,
                      'launcher_module_sha256': '4' * 64})
        self.assertTrue(any('different launcher build' in problem for problem in problems))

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
        self.assertIn('rq-a1-second-after', text)
        self.assertIn('historical, not re-run', text)
        self.assertIn('preflight required: yes', text)

    def test_trial_without_preflight_is_refused(self):
        with self.assertRaises(SystemExit) as caught:
            self.runner.main(['rq-a1-second-after', '--controller', 'c',
                              '--token-file', str(Path(__file__))])
        self.assertEqual(caught.exception.code, 2)


class RegistrationGateTest(unittest.TestCase):
    """A branch the registry cannot admit is refused before any reservation."""

    @classmethod
    def setUpClass(cls):
        cls.runner = load('run_trial')

    def test_invalid_branch_is_refused_by_the_registry_validator(self):
        problems = self.runner.branch_problems('format-fr01b-test', 'Freebuff/Bad Branch')
        self.assertTrue(any('cannot register' in problem for problem in problems))

    def test_valid_branch_passes_the_offline_registration(self):
        self.assertEqual(
            self.runner.branch_problems('format-fr01b-test', 'freebuff/fr01b-test'), [])

    def test_unregistered_campaign_is_refused(self):
        registry = types.SimpleNamespace(campaign=lambda name: None)
        problems = self.runner.registration_problems(
            'format-fr01b-test', 'freebuff/fr01b-test', registry=registry)
        self.assertTrue(any('not registered' in problem for problem in problems))

    def test_registered_branch_must_equal_the_checked_out_branch(self):
        registry = types.SimpleNamespace(
            campaign=lambda name: types.SimpleNamespace(branch='freebuff/other'))
        problems = self.runner.registration_problems(
            'format-fr01b-test', 'freebuff/fr01b-test', registry=registry)
        self.assertTrue(any('registered branch' in problem for problem in problems))


class ControllerGateTest(unittest.TestCase):
    """Only the reviewed installation, and the code it really runs, may run a trial.

    Every installation and checkout used here is a disposable synthetic tree, so
    the controls prove the gate's rules and never the shared installation. The
    tree carries the modules the runner imports and the transitive dependencies a
    hand-kept list used to miss.
    """

    FILES = {
        '__init__.py': b'init',
        'automation/__init__.py': b'automation',
        'automation/client.py': b'client',
        'automation/pointer.py': b'pointer',
        'lab/__init__.py': b'lab',
        'lab/launch.py': b'launch',
        'lab/launcher.py': b'launcher',
        'lab/resources.py': b'resources',
        'observer/__init__.py': b'observer',
        'observer/events.py': b'events',
        'observer/process_health.py': b'health',
        'supervisor/__init__.py': b'supervisor',
        'supervisor/process_tree.py': b'tree',
        'filer_writer.py': b'writer-installed',
    }

    @classmethod
    def setUpClass(cls):
        cls.runner = load('run_trial')
        cls.gate = cls.runner.gate

    # ---------------------------------------------------------------- fixtures
    def dotted(self, relative):
        """The module name a package-relative path is imported as."""
        if relative == '__init__.py':
            tail = ''
        elif relative.endswith('/__init__.py'):
            tail = relative[:-len('/__init__.py')].replace('/', '.')
        else:
            tail = relative[:-3].replace('/', '.')
        return 'deskmate_formats' + (f'.{tail}' if tail else '')

    def write(self, package, overrides=None, *, omit=()):
        package = Path(package)
        for relative, data in self.FILES.items():
            if relative in omit:
                continue
            path = package / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((overrides or {}).get(relative, data))
        return package

    def installed(self, root, overrides=None, **options):
        return self.write(Path(root) / 'site-packages' / 'deskmate_formats',
                          overrides, **options)

    def checkout(self, root, overrides=None, **options):
        return self.write(Path(root) / 'src' / 'deskmate_formats',
                          overrides, **options)

    def probe(self, package):
        """An import-closure payload shaped like the isolated probe's report."""
        modules = {}
        for relative in self.FILES:
            path = Path(package) / relative
            if not path.is_file():
                continue
            modules[self.dotted(relative)] = {'file': str(path),
                                              'sha256': self.gate.sha256_file(path)}
        return {'ok': True, 'package': str(package), 'failures': [],
                'modules': modules}

    def loaded(self, package):
        return dict(self.probe(package)['modules'])

    def report(self, package, **overrides):
        report = {
            'ok': True, 'exit_code': 0, 'verdict': 'verified',
            'identity_scheme': self.gate.APPROVED_SCHEME,
            'installation_digest': self.gate.APPROVED_INSTALLATION_DIGEST,
            'module_count': self.gate.APPROVED_MODULES,
            'origins': {'kind': 'installed'},
            'checks': [{'check': name, 'ok': True}
                       for name in self.gate.REQUIRED_CHECKS],
            'distribution': {'metadata_kind': 'wheel', 'installed': True,
                             'wheel_sha256': self.gate.APPROVED_WHEEL_SHA256,
                             'entry_point_matches': True},
            'shadows': [], 'also_installed': [],
            'package': str(package),
        }
        report.update(overrides)
        return report

    def check(self, installation, checkout, *, probe=None, loaded=None,
              expected_digest=None, expected_modules=None):
        """Verify one synthetic installation against one synthetic checkout."""
        probe = self.probe(installation) if probe is None else probe
        loaded = self.loaded(checkout) if loaded is None else loaded
        modules = probe.get('modules') if isinstance(probe, dict) else None
        if expected_digest is None and isinstance(modules, dict):
            expected_digest = self.gate.closure_digest(modules)
        if expected_modules is None and isinstance(modules, dict):
            expected_modules = len(modules)
        return self.gate.route_check(
            self.report(installation), installation=installation, checkout=checkout,
            probe=probe, loaded=loaded, expected_closure_digest=expected_digest,
            expected_closure_modules=expected_modules)

    # ------------------------------------------------------------------ rules
    def test_reviewed_installation_on_matching_checkout_is_accepted(self):
        with tempfile.TemporaryDirectory() as temporary:
            installation = self.installed(temporary)
            checkout = self.checkout(temporary,
                                     {'filer_writer.py': b'writer-branch'})
            identity, problems = self.check(installation, checkout)
            self.assertEqual(problems, [])
            self.assertEqual(identity['closure_modules'], len(self.FILES))
            self.assertEqual(identity['permitted_differences'], ['filer_writer.py'])
            self.assertEqual(identity['scheme'],
                             self.gate.EXECUTION_CLOSURE_SCHEME)

    def test_stale_automation_pointer_module_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            installation = self.installed(temporary)
            checkout = self.checkout(temporary, {'automation/pointer.py': b'stale'})
            _, problems = self.check(installation, checkout)
            self.assertTrue(any('automation/pointer.py' in problem
                                for problem in problems))
            self.assertTrue(any('stale' in problem for problem in problems))

    def test_stale_transitive_dependency_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            installation = self.installed(temporary)
            checkout = self.checkout(temporary, {'observer/events.py': b'stale'})
            _, problems = self.check(installation, checkout)
            self.assertTrue(any('observer/events.py' in problem
                                for problem in problems))

    def test_stale_imported_module_is_refused_even_with_a_clean_tree(self):
        with tempfile.TemporaryDirectory() as temporary:
            installation = self.installed(temporary)
            checkout = self.checkout(temporary)
            loaded = self.loaded(checkout)
            stale = Path(temporary) / 'stale.py'
            stale.write_bytes(b'stale pointer')
            loaded['deskmate_formats.automation.pointer'] = {
                'file': str(stale), 'sha256': self.gate.sha256_file(stale)}
            _, problems = self.check(installation, checkout, loaded=loaded)
            self.assertTrue(any('deskmate_formats.automation.pointer' in problem
                                for problem in problems))

    def test_unexpected_module_origin_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            installation = self.installed(temporary)
            checkout = self.checkout(temporary)
            elsewhere = Path(temporary) / 'elsewhere'
            elsewhere.mkdir()
            (elsewhere / 'pointer.py').write_bytes(b'pointer')
            loaded = self.loaded(checkout)
            loaded['deskmate_formats.automation.pointer'] = {
                'file': str(elsewhere / 'pointer.py'),
                'sha256': self.gate.sha256_file(elsewhere / 'pointer.py')}
            _, problems = self.check(installation, checkout, loaded=loaded)
            self.assertTrue(any('unexpected controller execution origin' in problem
                                for problem in problems))

    def test_unexpected_checkout_module_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            installation = self.installed(temporary)
            checkout = self.checkout(temporary)
            (checkout / 'automation' / 'debug.py').write_bytes(b'debug')
            _, problems = self.check(installation, checkout)
            self.assertTrue(any('automation/debug.py' in problem
                                for problem in problems))
            self.assertTrue(any('unexpected checkout module' in problem
                                for problem in problems))

    def test_module_missing_from_the_checkout_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            installation = self.installed(temporary)
            checkout = self.checkout(temporary, omit=('observer/events.py',))
            _, problems = self.check(installation, checkout)
            self.assertTrue(any('observer/events.py' in problem
                                for problem in problems))
            self.assertTrue(any('stale or incomplete' in problem
                                for problem in problems))

    def test_executed_module_outside_the_installation_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            installation = self.installed(temporary)
            checkout = self.checkout(temporary)
            elsewhere = Path(temporary) / 'elsewhere'
            elsewhere.mkdir()
            (elsewhere / 'pointer.py').write_bytes(b'pointer')
            probe = self.probe(installation)
            probe['modules']['deskmate_formats.automation.pointer'] = {
                'file': str(elsewhere / 'pointer.py'),
                'sha256': self.gate.sha256_file(elsewhere / 'pointer.py')}
            _, problems = self.check(installation, checkout, probe=probe)
            self.assertTrue(any('unexpected controller execution origin' in problem
                                for problem in problems))

    def test_import_probe_answering_from_a_checkout_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            installation = self.installed(temporary)
            checkout = self.checkout(temporary)
            probe = self.probe(installation)
            probe['package'] = str(checkout)
            _, problems = self.check(installation, checkout, probe=probe)
            self.assertTrue(any('shadow or checkout answered' in problem
                                for problem in problems))

    def test_failed_import_probe_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            installation = self.installed(temporary)
            checkout = self.checkout(temporary)
            probe = {'ok': False, 'package': str(installation), 'modules': {},
                     'failures': [{'module': 'deskmate_formats.automation.pointer',
                                   'error': 'ImportError: broken pointer module'}]}
            _, problems = self.check(installation, checkout, probe=probe)
            self.assertTrue(any('could not import' in problem and 'pointer' in problem
                                for problem in problems))

    def test_unreadable_import_probe_is_refused(self):
        completed = subprocess.CompletedProcess(args=[], returncode=0,
                                               stdout='', stderr='boom')
        probe = self.gate.closure_probe(run=lambda *a, **k: completed)
        self.assertTrue(probe.get('error'))
        with tempfile.TemporaryDirectory() as temporary:
            problems = self.gate.closure_problems(
                probe, installation=self.installed(temporary))
            self.assertTrue(problems)

    def test_closure_digest_must_be_the_approved_one(self):
        with tempfile.TemporaryDirectory() as temporary:
            installation = self.installed(temporary)
            checkout = self.checkout(temporary)
            _, problems = self.check(installation, checkout,
                                     expected_digest='0' * 64)
            self.assertTrue(any('executed closure digest' in problem
                                for problem in problems))

    def test_unreadable_provenance_report_is_refused(self):
        completed = subprocess.CompletedProcess(args=[], returncode=0,
                                               stdout='not a report', stderr='boom')
        report = self.gate.installed_report(run=lambda *a, **k: completed)
        problems = self.runner.controller_problems(report)
        self.assertTrue(any('no readable report' in problem for problem in problems))

    def test_nonzero_provenance_exit_is_refused(self):
        payload = json.dumps(self.report('C:/reviewed/controller'))
        completed = subprocess.CompletedProcess(args=[], returncode=3,
                                               stdout=payload, stderr='')
        report = self.gate.installed_report(run=lambda *a, **k: completed)
        problems = self.gate.report_problems(report)
        self.assertTrue(any('exited 3' in problem for problem in problems))

    def test_matching_checkout_beside_stale_installation_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            installation = self.installed(temporary)
            report = self.report(installation, installation_digest='0' * 64)
            problems = self.runner.controller_problems(report)
            self.assertTrue(any('is not the reviewed' in problem for problem in problems))

    def test_editable_installation_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            installation = self.installed(temporary)
            report = self.report(installation, origins={'kind': 'checkout'},
                                 distribution={
                                     'metadata_kind': 'editable',
                                     'installed': False,
                                     'wheel_sha256': self.gate.APPROVED_WHEEL_SHA256,
                                     'entry_point_matches': True})
            problems = self.runner.controller_problems(report)
            self.assertTrue(any('origin kind' in problem for problem in problems))
            self.assertTrue(any('not an installed wheel' in problem
                                for problem in problems))

    def test_ambiguous_installation_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            installation = self.installed(temporary)
            problems = self.runner.controller_problems(
                self.report(installation, origins={'kind': 'ambiguous'}))
            self.assertTrue(any('origin kind' in problem for problem in problems))

    def test_incorrect_expected_digest_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            installation = self.installed(temporary)
            report = self.report(installation, installation_digest='e' * 64)
            problems = self.runner.controller_problems(report)
            self.assertTrue(any('is not the reviewed' in problem for problem in problems))

    def test_inventory_only_verification_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            installation = self.installed(temporary)
            report = self.report(installation, verdict='inventory-only',
                                 checks=[{'check': name, 'ok': True}
                                         for name in self.gate.REQUIRED_CHECKS
                                         if name != 'matches_expected_digest'])
            problems = self.runner.controller_problems(report)
            self.assertTrue(any("not 'verified'" in problem for problem in problems))
            self.assertTrue(any('matches_expected_digest' in problem
                                for problem in problems))

    def test_shadow_installation_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            installation = self.installed(temporary)
            problems = self.runner.controller_problems(
                self.report(installation, shadows=['/another/site-packages']))
            self.assertTrue(any('shadowed' in problem for problem in problems))

    def test_an_unapproved_installation_is_never_reported_as_verified(self):
        report = self.runner.controller_report()
        problems = self.runner.controller_problems(report)
        if report.get('installation_digest') == self.gate.APPROVED_INSTALLATION_DIGEST:
            self.assertEqual(problems, [])
        else:
            self.assertTrue(problems)

    def test_reservation_must_match_campaign_controller_instance_and_port(self):
        with tempfile.TemporaryDirectory() as temporary:
            machine = Path(temporary) / 'trial'
            entry = types.SimpleNamespace(
                campaign='format-fr01b-test', controller='ctl',
                instances={'fr01b-trial': types.SimpleNamespace(
                    machine=str(machine), port=8791, state='reserved')})
            self.assertEqual(self.runner.reservation_problems(
                entry, campaign='format-fr01b-test', controller='ctl',
                instance='fr01b-trial', machine=machine, port=8791), [])
            problems = self.runner.reservation_problems(
                entry, campaign='another-campaign', controller='ctl',
                instance='fr01b-trial', machine=machine, port=8791)
            self.assertTrue(any('belongs to campaign' in problem for problem in problems))

    def test_launch_without_a_trustworthy_spawn_receipt_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            receipt = Path(temporary) / 'launch.json'
            record = {'pid': 4242, 'lab_reservation': 'r', 'lab_instance': 'i',
                      'port': 8791, 'lab_ticket_sha256': 'f' * 64,
                      'process_identity': {'pid': 4242}}
            receipt.write_text(json.dumps(record), encoding='utf-8')
            launched = {'reservation': 'r', 'instance': 'i', 'port': 8791,
                        'state': 'running', 'pid': 4242, 'receipt': str(receipt)}
            self.assertEqual(self.runner.launch_problems(
                launched, reservation='r', instance='i', port=8791), [])
            record['process_identity'] = None
            receipt.write_text(json.dumps(record), encoding='utf-8')
            problems = self.runner.launch_problems(
                launched, reservation='r', instance='i', port=8791)
            self.assertTrue(any('process identity' in problem for problem in problems))

    def test_unverified_stop_keeps_the_reservation_held(self):
        released = []
        state = self.runner.release_after_stop(False, lambda: released.append(True))
        self.assertEqual(state, 'held')
        self.assertEqual(released, [])
        state = self.runner.release_after_stop(True, lambda: released.append(True))
        self.assertEqual(state, 'released')
        self.assertEqual(released, [True])


if __name__ == '__main__':
    unittest.main()
