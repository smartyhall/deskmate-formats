"""Integration tests for the selected-scope runner.

These execute ``tools/run_ci_selection.py`` in a subprocess against a temporary
checkout. Inspecting the command it would build, or the manifest it reads, is not
enough: the defect this pins is an import failure that only appears when the
child interpreter actually loads a portable module, and only that execution can
show a sibling helper resolving, a test module keeping a single identity, a real
failure propagating as a non-zero status, and an invalid selection failing
closed without running anything.
"""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "tools/run_ci_selection.py"
PORTABLE = ROOT / "tests/portable"


def _write(root: Path, files: dict[str, str]) -> None:
    for relative, content in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(content), encoding="utf-8")


class RunnerCase(unittest.TestCase):
    """Build a throwaway checkout and run the real runner script in it."""

    def setUp(self) -> None:
        self.directory = tempfile.mkdtemp(prefix="selected-runner-")
        self.root = Path(self.directory)
        target = self.root / "tools/run_ci_selection.py"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(RUNNER, target)

    def tearDown(self) -> None:
        shutil.rmtree(self.directory, ignore_errors=True)

    def checkout(self, files: dict[str, str]) -> None:
        _write(self.root, files)

    def manifest(
        self,
        modules: list[str],
        omitted: list[str] | None = None,
        *,
        mode: str = "selected-portable-modules",
        category: str = "format-isolated",
    ) -> Path:
        path = self.root / "ci-selection/selection-manifest.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "classification": {"category": category},
            "selection": {
                "mode": mode,
                "rule": "format-import-closure",
                "modules": modules,
                "omitted": [] if omitted is None else omitted,
            },
        }), encoding="utf-8")
        return path

    def execute(
        self, *arguments: str, pythonpath: str | None = None,
    ) -> subprocess.CompletedProcess[str]:
        environment = dict(os.environ)
        if pythonpath is not None:
            environment["PYTHONPATH"] = pythonpath
        return subprocess.run(
            [sys.executable, str(self.root / "tools/run_ci_selection.py"),
             *arguments],
            cwd=self.root,
            env=environment,
            capture_output=True,
            text=True,
        )

    def assert_refused(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertNotIn("Ran ", result.stdout + result.stderr)


class SelectedExecutionTests(RunnerCase):
    def test_selected_module_runs_with_a_bare_sibling_helper(self):
        self.checkout({
            "tests/portable/synthetic_helper.py": "INTERNAL = 7\n",
            "tests/portable/test_calendar_like.py": """
                import unittest

                from synthetic_helper import INTERNAL

                class CalendarLike(unittest.TestCase):
                    def test_bare_sibling_helper_resolves(self):
                        self.assertEqual(INTERNAL, 7)
            """,
        })
        manifest = self.manifest([
            "tests.portable.test_calendar_like",
        ])
        result = self.execute("--manifest", str(manifest))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Ran 1 test", result.stderr)
        self.assertIn("test_bare_sibling_helper_resolves (test_calendar_like",
                      result.stderr)
        self.assertIn("selected: tests/portable/test_calendar_like.py",
                      result.stdout)

    def test_selected_module_may_import_another_portable_test_module(self):
        self.checkout({
            "tests/portable/test_provider.py": """
                import unittest

                EXTRA = 41

                class Provider(unittest.TestCase):
                    def test_provider_case(self):
                        self.assertEqual(EXTRA, 41)
            """,
            "tests/portable/test_consumer.py": """
                import unittest

                from test_provider import EXTRA

                class Consumer(unittest.TestCase):
                    def test_imported_test_module_helper(self):
                        self.assertEqual(EXTRA, 41)
            """,
        })
        manifest = self.manifest([
            "tests.portable.test_consumer",
            "tests.portable.test_provider",
        ])
        result = self.execute("--manifest", str(manifest))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Ran 2 tests", result.stderr)

    def test_imported_test_module_keeps_one_identity_and_runs_once(self):
        # The provider records every import. The consumer imports it bare before
        # the loader reaches it, so a runner that loaded the same file as
        # ``tests.portable.test_provider`` would import it twice and collect its
        # tests under two module identities.
        self.checkout({
            "tests/portable/test_provider.py": """
                from pathlib import Path
                import unittest

                EXTRA = 41
                Path(__file__).with_name("provider-imports.txt").open(
                    "a", encoding="utf-8").write("import\\n")

                class Provider(unittest.TestCase):
                    def test_provider_case(self):
                        self.assertTrue(True)
            """,
            "tests/portable/test_consumer.py": """
                import unittest

                from test_provider import EXTRA

                class Consumer(unittest.TestCase):
                    def test_imported_constant(self):
                        self.assertEqual(EXTRA, 41)
            """,
        })
        manifest = self.manifest([
            "tests.portable.test_consumer",
            "tests.portable.test_provider",
        ])
        result = self.execute("--manifest", str(manifest))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(
            result.stderr.count(
                "test_provider_case (test_provider.Provider.test_provider_case) ... ok"
            ),
            1,
            result.stderr,
        )
        imports = (PORTABLE / "provider-imports.txt")
        self.assertFalse(imports.exists(), "helper wrote outside the sandbox")
        records = (self.root / "tests/portable/provider-imports.txt").read_text(
            encoding="utf-8").splitlines()
        self.assertEqual(records, ["import"])

    def test_installed_or_source_project_modules_stay_importable(self):
        try:
            import deskmate_formats  # noqa: F401
        except ImportError:  # pragma: no cover - the suite itself needs it
            self.skipTest("deskmate_formats is not importable in this interpreter")
        self.checkout({
            "tests/portable/test_installed.py": """
                import unittest

                import deskmate_formats

                class Installed(unittest.TestCase):
                    def test_project_import_available(self):
                        self.assertTrue(deskmate_formats.__name__)
            """,
        })
        manifest = self.manifest(["tests.portable.test_installed"])
        source = str(ROOT / "src")
        result = self.execute("--manifest", str(manifest), pythonpath=source)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_relative_pythonpath_entry_resolves_against_the_repository(self):
        # CI jobs pass ``PYTHONPATH=src`` relative to the repository root; the
        # runner must resolve it there, because its child runs from that root.
        self.checkout({
            "src/deskmate_formats.py": "MARKER = 'sandbox'\n",
            "tests/portable/test_source.py": """
                import unittest

                import deskmate_formats

                class Source(unittest.TestCase):
                    def test_relative_entry_resolved(self):
                        self.assertEqual(deskmate_formats.MARKER, 'sandbox')
            """,
        })
        manifest = self.manifest(["tests.portable.test_source"])
        result = self.execute("--manifest", str(manifest), pythonpath="src")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_failing_selected_test_propagates_its_status(self):
        self.checkout({
            "tests/portable/test_failing.py": """
                import unittest

                class Failing(unittest.TestCase):
                    def test_selected_failure_is_reported(self):
                        self.fail("selected failure")
            """,
        })
        manifest = self.manifest(["tests.portable.test_failing"])
        result = self.execute("--manifest", str(manifest))
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("FAILED (failures=1)", result.stderr)
        self.assertIn("selected failure", result.stderr)

    def test_omitted_modules_are_reported_and_not_executed(self):
        self.checkout({
            "tests/portable/test_selected.py": """
                import unittest

                class Selected(unittest.TestCase):
                    def test_selected_passes(self):
                        self.assertTrue(True)
            """,
            "tests/portable/test_never.py": """
                import unittest

                class Never(unittest.TestCase):
                    def test_omitted_would_fail(self):
                        self.fail("this module must not run")
            """,
        })
        manifest = self.manifest(
            ["tests.portable.test_selected"],
            ["tests.portable.test_never"],
        )
        result = self.execute("--manifest", str(manifest))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Ran 1 test", result.stderr)
        self.assertIn("omitted:  tests/portable/test_never.py", result.stdout)
        self.assertNotIn("this module must not run", result.stderr)


class FailClosedTests(RunnerCase):
    def test_missing_manifest_runs_nothing(self):
        result = self.execute(
            "--manifest", str(self.root / "ci-selection/absent.json"))
        self.assert_refused(result)
        self.assertIn("Selection manifest unavailable", result.stderr)

    def test_full_selection_is_refused_by_the_selected_step(self):
        manifest = self.manifest(
            ["tests.portable.test_selected"], mode="full-portable-suite")
        result = self.execute("--manifest", str(manifest))
        self.assert_refused(result)
        self.assertIn("refusing to run the selected-scope step", result.stderr)

    def test_empty_selection_is_refused(self):
        result = self.execute("--manifest", str(self.manifest([])))
        self.assert_refused(result)
        self.assertIn("names no modules", result.stderr)

    def test_absent_module_is_refused_before_anything_runs(self):
        self.checkout({
            "tests/portable/test_present.py": """
                import unittest

                class Present(unittest.TestCase):
                    def test_passes(self):
                        self.assertTrue(True)
            """,
        })
        manifest = self.manifest([
            "tests.portable.test_present",
            "tests.portable.test_absent",
        ])
        result = self.execute("--manifest", str(manifest))
        self.assert_refused(result)
        self.assertIn("Selected module does not exist", result.stderr)

    def test_unexpected_module_reference_is_refused(self):
        self.checkout({
            "tests/portable/test_present.py": "import unittest\n",
        })
        for modules in (
            ["tests.portable.__init__.py"],
            ["../../etc/passwd"],
            ["tests.test_ci_scope"],
            ["test_present"],
        ):
            with self.subTest(modules=modules):
                result = self.execute(
                    "--manifest", str(self.manifest(modules)))
                self.assert_refused(result)
                self.assertIn("Refusing unexpected module reference",
                              result.stderr)

    def test_repeated_module_identity_is_refused(self):
        self.checkout({
            "tests/portable/test_present.py": """
                import unittest

                class Present(unittest.TestCase):
                    def test_passes(self):
                        self.assertTrue(True)
            """,
        })
        manifest = self.manifest([
            "tests.portable.test_present",
            "tests.portable.test_present",
        ])
        result = self.execute("--manifest", str(manifest))
        self.assert_refused(result)
        self.assertIn("repeats module identities", result.stderr)


class DiscoverySemanticsTests(unittest.TestCase):
    def test_portable_directory_is_not_a_package(self):
        # Discovery imports ``tests/portable/test_x.py`` as the top-level module
        # ``test_x``; package-relative imports are therefore not part of the
        # portable contract, and the runner must not invent a package identity.
        self.assertFalse((PORTABLE / "__init__.py").exists())
        self.assertFalse((ROOT / "tests/__init__.py").exists())


if __name__ == "__main__":
    unittest.main()
