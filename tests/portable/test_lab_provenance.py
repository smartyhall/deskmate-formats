"""The installation provenance preflight, exercised without an emulator.

No registry is opened, no reservation is taken and no 86Box executable is needed:
the preflight reads files, so these tests are ordinary portable tests. The control
that matters is the stale-module one, because a stale launch module on a current
base commit is exactly what PRs #279 and #281 met.
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from deskmate_formats.lab import provenance

SRC = Path(__file__).resolve().parents[2] / "src"
LAB = SRC / "deskmate_formats" / "lab"


class PreflightCase(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))

    def source_tree(self):
        """A disposable source tree whose lab package can be altered at will."""
        tree = self.root / "source"
        shutil.copytree(LAB, tree / "src" / "deskmate_formats" / "lab")
        return tree

    def preflight(self, *arguments):
        environment = dict(os.environ)
        environment["PYTHONPATH"] = os.pathsep.join(
            [str(SRC)] + ([environment["PYTHONPATH"]]
                          if environment.get("PYTHONPATH") else []))
        # A registry location that does not exist proves the preflight does not
        # need one: any attempt to open it would fail before the report printed.
        environment["DESKMATE_LAB_REGISTRY"] = str(self.root / "absent-registry")
        return subprocess.run([sys.executable, "-m", "deskmate_formats.lab.cli",
                               "preflight", *arguments],
                              capture_output=True, text=True, env=environment, timeout=120)

    def test_report_identifies_every_launch_module(self):
        report = provenance.report()
        self.assertEqual(set(report["modules"]), set(provenance.MODULES))
        self.assertEqual(len(report["installation_digest"]), 64)
        self.assertTrue(report["ok"], report["checks"])
        self.assertFalse(report["verified_against"],
                         "a bare identity report must not claim a comparison")

    def test_report_matches_the_source_tree_it_is_compared_with(self):
        report = provenance.report(source=SRC.parent)
        self.assertTrue(report["verified_against"])
        self.assertEqual(report["source"]["differences"], [])
        self.assertTrue(report["ok"], report["checks"])

    def test_source_comparison_accepts_a_lab_directory(self):
        self.assertEqual(provenance.source_lab(LAB), LAB.resolve())
        self.assertEqual(provenance.source_lab(SRC), LAB.resolve())
        self.assertIsNone(provenance.source_lab(self.root))

    def test_report_detects_one_stale_launch_module(self):
        tree = self.source_tree()
        stale = tree / "src" / "deskmate_formats" / "lab" / "launch.py"
        stale.write_text(stale.read_text(encoding="utf-8") + "\n# pre-#276 revision\n",
                         encoding="utf-8")
        report = provenance.report(source=tree)
        self.assertFalse(report["ok"])
        self.assertEqual(report["source"]["differences"], ["launch"])
        self.assertNotEqual(report["source"]["installation_digest"],
                            report["installation_digest"])

    def test_report_detects_a_missing_module(self):
        tree = self.source_tree()
        (tree / "src" / "deskmate_formats" / "lab" / "launcher.py").unlink()
        report = provenance.report(source=tree)
        self.assertFalse(report["ok"])
        self.assertIn("launcher", report["source"]["differences"])

    def test_installation_digest_depends_on_names_and_contents(self):
        reference = provenance.module_digests(LAB)
        renamed = {"__init__": reference["__init__"], "launch": reference["launch"]}
        self.assertNotEqual(provenance.installation_digest(reference),
                            provenance.installation_digest(renamed))
        changed = dict(reference, launch="0" * 64)
        self.assertNotEqual(provenance.installation_digest(reference),
                            provenance.installation_digest(changed))
        self.assertEqual(provenance.installation_digest(dict(reversed(list(reference.items())))),
                         provenance.installation_digest(reference))

    def test_expected_digest_is_compared_and_mismatch_is_reported(self):
        identity = provenance.report()["installation_digest"]
        self.assertTrue(provenance.report(expect=identity)["ok"])
        mismatch = provenance.report(expect="0" * 64)
        self.assertFalse(mismatch["ok"])
        self.assertIn("matches_expected_digest",
                      [item["check"] for item in mismatch["checks"]])

    def test_shadow_candidates_reports_another_installation_once(self):
        other = self.root / "other"
        (other / "deskmate_formats").mkdir(parents=True)
        (other / "deskmate_formats" / "__init__.py").write_text("", encoding="utf-8")
        package = provenance.package_directory()
        # The imported installation is not a shadow of itself, and one directory
        # reached twice is one installation rather than two.
        self.assertEqual(provenance.shadow_candidates(package, [str(package.parent)]), [])
        self.assertEqual(provenance.shadow_candidates(
            package, [str(package.parent), str(other), str(other) + os.sep]),
            [(other / "deskmate_formats").resolve()])

    def test_precedence_decides_between_a_shadow_and_a_later_copy(self):
        # Running from a checkout, the installed wheel comes later on the path and
        # cannot shadow the source tree. Treating it as a shadow would fail every
        # developer preflight and teach the reader to ignore the check.
        package = provenance.package_directory()
        other = self.root / "other"
        (other / "deskmate_formats").mkdir(parents=True)
        (other / "deskmate_formats" / "__init__.py").write_text("", encoding="utf-8")
        installed = other / "deskmate_formats"
        entries = [str(other), str(package.parent)]
        self.assertEqual(provenance.package_position(installed, entries), 0)
        self.assertEqual(provenance.package_position(package, entries), 1)
        self.assertLess(provenance.package_position(installed, entries),
                        provenance.package_position(package, entries))

    def test_distribution_identity_reports_an_entry_point_verdict(self):
        identity = provenance.distribution_identity()
        if not identity["installed"]:
            self.assertFalse(identity["installed"])
            return
        self.assertIn(identity["entry_point_matches"], (True, False))
        self.assertNotIn("url", identity, "a report must not publish the wheel's location")

    def test_preflight_cli_succeeds_against_a_matching_source(self):
        completed = self.preflight("--source", str(SRC.parent))
        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        payload = json.loads(completed.stdout)
        self.assertTrue(payload["ok"], payload["checks"])
        self.assertTrue(payload["verified_against"])
        self.assertNotIn(str(self.root), json.dumps(payload),
                         "the report must not echo the registry location")

    def test_preflight_cli_exit_three_is_distinct_from_a_refusal(self):
        completed = self.preflight("--expect", "0" * 64)
        self.assertEqual(completed.returncode, 3, completed.stderr)
        self.assertFalse(json.loads(completed.stdout)["ok"])

    def test_preflight_cli_refuses_a_source_without_a_laboratory_package(self):
        completed = self.preflight("--source", str(self.root))
        self.assertEqual(completed.returncode, 3, completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertIn("matches_source", [item["check"] for item in payload["checks"]])


if __name__ == "__main__":
    unittest.main()
