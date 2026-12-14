"""Regression tests for test-origin isolation in the portable suite.

The CI matrix installs a wheel and then runs the portable suite from the
repository checkout, so the intended *test origin* is the installation. Two
defects broke that, and both are covered here:

* ``test_86box_launch`` and ``test_telecom_reachability`` put ``<checkout>/src``
  on ``sys.path`` while they were loaded, so a discovery run could import the
  checkout instead of the installed wheel;
* ``test_input_delivery`` loaded ``tools/86box_client.py``, which inserted the
  same checkout path, so the origin depended on which module imported
  ``deskmate_formats`` first. That is the order dependence behind the withdrawn
  Draw selection: ``test_preservation`` then resolved its CLI from a different
  copy than when it ran alone.

The checks are behavioural where they can be: ``tools/check_test_origins.py``
imports the real modules in a fresh interpreter and reports what happened. A
synthetic shadow module proves the check can fail, so a passing run is not a
check that cannot detect anything.
"""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PORTABLE = ROOT / 'tests' / 'portable'
ORIGINS_TOOL = ROOT / 'tools' / 'check_test_origins.py'

SPEC = importlib.util.spec_from_file_location('check_test_origins', ORIGINS_TOOL)
origins = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(origins)

# The reported Draw interaction: the two modules, in both useful orders.
DRAW_ORDER = ('test_input_delivery', 'test_preservation')
PLAIN_TEXT_TEST = 'test_preservation.DetectionTest.test_plain_text_requires_explicit_selection'
# Any statement that puts a checkout source entry on the path, whether the
# literal is inside the call or reached through a nested expression.
SOURCE_INSERTION = re.compile(r"sys\.path\.(insert|append)\(.*['\"]src['\"]")
# A synthetic module that imports nothing from the package and prints nothing.
CLEAN_MODULE = (
    'import unittest\n\n\n'
    'class SyntheticTest(unittest.TestCase):\n'
    '    def test_nothing(self):\n'
    '        pass\n'
)


def run_tool(root, *arguments, inherited_path=True, source_path=None):
    """Run the origin check as its own process, as a required check would.

    A synthetic checkout is run without the inherited ``PYTHONPATH`` so that no
    checkout path is declared in advance: the shadow module must be the only
    reason its path appears. ``source_path`` declares one on purpose.
    """
    environment = dict(os.environ)
    if source_path is not None:
        environment['PYTHONPATH'] = str(source_path)
    elif not inherited_path:
        environment.pop('PYTHONPATH', None)
    completed = subprocess.run(
        [sys.executable, str(ORIGINS_TOOL), '--root', str(root), *arguments],
        cwd=str(ROOT), env=environment, capture_output=True, text=True,
        encoding='utf-8', errors='replace', timeout=1800,
    )
    return completed


class PortableOriginTests(unittest.TestCase):
    def test_portable_inventory_keeps_one_package_origin(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'origins.json'
            completed = run_tool(ROOT, '--orders', 'inventory', '--json-out', str(output))
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            report = json.loads(output.read_text(encoding='utf-8'))
        self.assertTrue(report['qualified'])
        verdict = report['orders'][0]['verdict']
        self.assertEqual(verdict['contaminating_path_entries'], [])
        self.assertEqual(verdict['undeclared_checkout_entries'], [])
        self.assertEqual(verdict['origin_changes'], [])
        self.assertEqual(verdict['import_failures'], [])
        # Which origin was measured is evidence, not a detail: an installed
        # origin qualifies the wheel, a checkout origin is a source run.
        self.assertIn(verdict['origin_kind'], ('installed', 'checkout'))
        # An installed origin is verified only by a qualified run that measured
        # the installation; anything else must not claim it.
        self.assertEqual(report['installed_origin_verified'],
                         report['qualified'] and verdict['origin_kind'] == 'installed')

    def test_every_module_load_keeps_the_origin_in_either_draw_order(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'draw.json'
            completed = run_tool(
                ROOT, '--module', DRAW_ORDER[0], '--module', DRAW_ORDER[1],
                '--orders', 'inventory', '--json-out', str(output))
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            forward = json.loads(output.read_text(encoding='utf-8'))
            completed = run_tool(
                ROOT, '--module', DRAW_ORDER[1], '--module', DRAW_ORDER[0],
                '--orders', 'inventory', '--json-out', str(output))
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            backward = json.loads(output.read_text(encoding='utf-8'))
        for report in (forward, backward):
            verdict = report['orders'][0]['verdict']
            self.assertTrue(verdict['qualified'])
            self.assertEqual(verdict['contaminating_path_entries'], [])
            self.assertEqual(verdict['origin_changes'], [])
        self.assertEqual(forward['orders'][0]['verdict']['origin'],
                         backward['orders'][0]['verdict']['origin'])

    def test_plain_text_selection_passes_after_input_delivery(self):
        environment = origins.import_environment(ROOT, 'tests/portable')
        completed = subprocess.run(
            [sys.executable, '-m', 'unittest', '-v', DRAW_ORDER[0], PLAIN_TEXT_TEST],
            cwd=str(ROOT), env=environment, capture_output=True, text=True,
            encoding='utf-8', errors='replace', timeout=900,
        )
        self.assertEqual(completed.returncode, 0,
                         completed.stdout[-4000:] + completed.stderr[-4000:])
        self.assertIn('test_plain_text_requires_explicit_selection', completed.stderr)
        self.assertIn('OK', completed.stderr)

    def test_no_portable_module_inserts_the_checkout_source(self):
        offenders = []
        for path in sorted(PORTABLE.glob('*.py')):
            for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
                if SOURCE_INSERTION.search(line):
                    offenders.append(f'{path.name}:{number}: {line.strip()}')
        self.assertEqual(offenders, [],
                         'a portable module puts the checkout source on sys.path: '
                         + '; '.join(offenders))


class OriginDetectionTests(unittest.TestCase):
    """The check must fail on the defect it claims to detect."""

    def checkout(self, directory, module_source, package_at='src'):
        checkout = Path(directory) / 'checkout'
        (checkout / 'src').mkdir(parents=True)
        portable = checkout / 'tests' / 'portable'
        portable.mkdir(parents=True)
        (portable / 'test_synthetic.py').write_text(module_source, encoding='utf-8')
        if package_at is not None:
            package = checkout / package_at / 'deskmate_formats'
            package.mkdir(parents=True)
            (package / '__init__.py').write_text('', encoding='utf-8')
        return checkout

    def test_a_shadow_source_insertion_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            # The placeholder keeps this file itself out of the static scan
            # above: the generated module is what inserts the path.
            checkout = self.checkout(directory, (
                'import sys\n'
                'from pathlib import Path\n'
                'sys.path.insert(0, str(Path(__file__).resolve().parents[2]'
                ' / "@SOURCE@"))\n'
                'import unittest\n\n\n'
                'class SyntheticTest(unittest.TestCase):\n'
                '    def test_nothing(self):\n'
                '        pass\n'
            ).replace('@SOURCE@', 'src'))
            completed = run_tool(checkout, '--orders', 'inventory', inherited_path=False)
        self.assertEqual(completed.returncode, 1, completed.stdout + completed.stderr)
        self.assertIn('test_synthetic', completed.stdout)
        self.assertIn('contaminating', completed.stdout)
        self.assertIn('NOT qualified', completed.stdout)

    def test_a_clean_synthetic_module_is_qualified(self):
        with tempfile.TemporaryDirectory() as directory:
            checkout = self.checkout(directory, (
                'import unittest\n\n\n'
                'class SyntheticTest(unittest.TestCase):\n'
                '    def test_nothing(self):\n'
                '        pass\n'
            ))
            completed = run_tool(checkout, '--orders', 'inventory',
                                 source_path=checkout / 'src')
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertNotIn('NOT qualified', completed.stdout)
        self.assertIn('origin checkout', completed.stdout)

    def test_an_inherited_source_path_without_insertion_is_qualified(self):
        with tempfile.TemporaryDirectory() as directory:
            checkout = self.checkout(directory, CLEAN_MODULE)
            completed = run_tool(checkout, '--orders', 'inventory',
                                 source_path=checkout / 'src')
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn('origin checkout', completed.stdout)

    def test_a_duplicate_source_insertion_is_reported(self):
        """A second copy of a directory already on the path still reorders it."""
        with tempfile.TemporaryDirectory() as directory:
            checkout = self.checkout(directory, (
                'import sys\n'
                'from pathlib import Path\n'
                'sys.path.insert(0, str(Path(__file__).resolve().parents[2]'
                ' / "@SOURCE@"))\n'
                'import unittest\n\n\n'
                'class SyntheticTest(unittest.TestCase):\n'
                '    def test_nothing(self):\n'
                '        pass\n'
            ).replace('@SOURCE@', 'src'))
            completed = run_tool(checkout, '--orders', 'inventory',
                                 source_path=checkout / 'src')
        self.assertEqual(completed.returncode, 1, completed.stdout + completed.stderr)
        self.assertIn('contaminating', completed.stdout)
        self.assertIn('NOT qualified', completed.stdout)

    def test_a_checkout_root_package_shadow_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            checkout = self.checkout(directory, CLEAN_MODULE, package_at='')
            completed = run_tool(checkout, '--orders', 'inventory', inherited_path=False)
        self.assertEqual(completed.returncode, 1, completed.stdout + completed.stderr)
        self.assertIn('package shadow inside the checkout', completed.stdout)
        self.assertIn('NOT qualified', completed.stdout)

    def test_an_installation_inside_the_checkout_venv_is_accepted(self):
        """The documented setup puts ``.venv`` inside the checkout (README)."""
        with tempfile.TemporaryDirectory() as directory:
            checkout = self.checkout(directory, CLEAN_MODULE, package_at=None)
            site = checkout / '.venv' / 'Lib' / 'site-packages'
            installed = site / 'deskmate_formats' / '__init__.py'
            installed.parent.mkdir(parents=True)
            installed.write_text('', encoding='utf-8')
            completed = run_tool(checkout, '--orders', 'inventory',
                                 '--installed-file', str(installed), source_path=site)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn('origin installed', completed.stdout)

    def test_a_checkout_root_shadow_is_rejected_with_a_declared_installation(self):
        with tempfile.TemporaryDirectory() as directory:
            checkout = self.checkout(directory, CLEAN_MODULE, package_at='')
            site = Path(directory) / 'venv' / 'Lib' / 'site-packages'
            installed = site / 'deskmate_formats' / '__init__.py'
            installed.parent.mkdir(parents=True)
            installed.write_text('', encoding='utf-8')
            completed = run_tool(checkout, '--orders', 'inventory',
                                 '--installed-file', str(installed), inherited_path=False)
        self.assertEqual(completed.returncode, 1, completed.stdout + completed.stderr)
        self.assertIn('package shadow inside the checkout', completed.stdout)

    def test_an_external_copy_is_not_a_verified_installation(self):
        with tempfile.TemporaryDirectory() as directory:
            checkout = self.checkout(directory, CLEAN_MODULE)
            external = Path(directory) / 'external'
            (external / 'deskmate_formats').mkdir(parents=True)
            (external / 'deskmate_formats' / '__init__.py').write_text('', encoding='utf-8')
            output = Path(directory) / 'origins.json'
            completed = run_tool(checkout, '--orders', 'inventory',
                                 '--json-out', str(output), source_path=external)
            report = json.loads(output.read_text(encoding='utf-8'))
        self.assertEqual(completed.returncode, 1, completed.stdout + completed.stderr)
        self.assertEqual(report['orders'][0]['verdict']['origin_kind'], 'external')
        self.assertFalse(report['installed_origin_verified'])

    def test_import_output_does_not_corrupt_the_report(self):
        """A module that prints while it is imported must not break the JSON."""
        with tempfile.TemporaryDirectory() as directory:
            checkout = self.checkout(directory, 'print("collection note")\n' + CLEAN_MODULE)
            environment = dict(os.environ)
            environment['PYTHONPATH'] = str(checkout / 'tests' / 'portable')
            probe = subprocess.run(
                [sys.executable, str(ORIGINS_TOOL), '--probe', '--root', str(checkout),
                 '--module', 'test_synthetic'],
                cwd=str(checkout), env=environment, capture_output=True, text=True,
                encoding='utf-8', errors='replace', timeout=600)
            raw = json.loads(probe.stdout)
            output = Path(directory) / 'origins.json'
            completed = run_tool(checkout, '--orders', 'inventory', '--json-out', str(output))
            report = json.loads(output.read_text(encoding='utf-8'))
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertTrue(report['qualified'])
        # The probe report is pure JSON on stdout; the module's print went to stderr.
        self.assertEqual([record['module'] for record in raw['imports']], ['test_synthetic'])
        self.assertIn('collection note', probe.stderr)


if __name__ == '__main__':
    unittest.main()
