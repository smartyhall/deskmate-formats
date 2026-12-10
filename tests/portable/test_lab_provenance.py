"""The installation provenance preflight, exercised without an emulator.

No registry is opened, no reservation is taken and no 86Box executable is needed:
the preflight reads files, so these tests are ordinary portable tests. The controls
that matter are the stale-dependency one, because a launch also runs code outside
``lab``, and the inventory-versus-verified one, because a green inventory must not
read as proof of currency. A third control keeps a checkout from qualifying the
installed controller: a source tree can match itself while the installation beside
it is stale.

The command-line tests run against a synthetic installation: a copy of the package
plus distribution metadata for it. That makes the metadata and the imported package
one installation, as they are on the shared controller, and it lets a source tree
be altered without touching the installed one.
"""

from contextlib import contextmanager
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
PACKAGE = SRC / "deskmate_formats"
LAB = PACKAGE / "lab"


@contextmanager
def working_directory(path):
    """Run inside ``path``, which is what an empty ``sys.path`` entry means."""
    previous = os.getcwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(previous)


class PreflightCase(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        # A marker that can appear in neither a legitimate installation path nor a
        # JSON escaping of one, so the assertion holds on Windows and Linux.
        self.registry = str(self.root / "private-registry-locator")

    def source_tree(self):
        """A disposable package tree whose modules can be altered at will."""
        tree = self.root / "source"
        shutil.copytree(PACKAGE, tree / "src" / "deskmate_formats")
        return tree

    def installation(self, direct_url=None):
        """A package tree plus distribution metadata that describes that tree."""
        install = self.root / "install"
        shutil.copytree(PACKAGE, install / "deskmate_formats")
        metadata = install / "deskmate_formats-0.1.0.dev0.dist-info"
        metadata.mkdir()
        (metadata / "METADATA").write_text(
            "Metadata-Version: 2.1\nName: deskmate-formats\nVersion: 0.1.0.dev0\n",
            encoding="utf-8")
        (metadata / "entry_points.txt").write_text(
            "[console_scripts]\ndeskmate-lab = deskmate_formats.lab.cli:main\n",
            encoding="utf-8")
        if direct_url is not None:
            (metadata / "direct_url.json").write_text(json.dumps({
                "url": direct_url,
                "archive_info": {"hash": "sha256=" + "ab" * 32},
            }), encoding="utf-8")
        return install

    def preflight(self, *arguments, install=None, path=None):
        environment = dict(os.environ)
        environment["PYTHONPATH"] = str(
            path if path is not None else (self.installation() if install is None else install))
        # A registry location that does not exist proves the preflight does not
        # need one: any attempt to open it would fail before the report printed.
        environment["DESKMATE_LAB_REGISTRY"] = self.registry
        return subprocess.run([sys.executable, "-m", "deskmate_formats.lab.cli",
                               "preflight", *arguments],
                              capture_output=True, text=True, env=environment, timeout=120)

    # Identity ---------------------------------------------------------------

    def test_identity_covers_the_whole_package_including_dependencies(self):
        report = provenance.report()
        self.assertEqual(report["identity_scheme"], provenance.SCHEME)
        for name in ("lab/launch.py", "lab/resources.py", "lab/cli.py",
                     "observer/process_health.py", "supervisor/process_tree.py",
                     "automation/client.py"):
            self.assertIn(name, report["modules"])
        self.assertGreater(report["module_count"], 100,
                           "the identity must cover the package, not six modules")
        self.assertTrue(report["ok"], report["checks"])

    def test_a_bare_checkout_report_cannot_verify_the_installation(self):
        # These tests import the source checkout, so the report speaks about the
        # checkout. It must not read as an inventory of the installed controller.
        report = provenance.report()
        self.assertFalse(report["verified_against"])
        self.assertEqual(report["verdict"], "checkout")
        self.assertIn("not the installed controller", report["note"])

    def test_report_matches_the_source_tree_but_does_not_qualify_the_installation(self):
        report = provenance.report(source=SRC.parent)
        self.assertTrue(report["verified_against"])
        self.assertEqual(report["verdict"], "checkout")
        self.assertEqual(report["source"]["differences"], [])
        self.assertEqual(report["source"]["installation_digest"],
                         report["installation_digest"])
        self.assertTrue(report["ok"], report["checks"])
        self.assertIn("checkout only", report["note"])

    def test_source_package_accepts_a_checkout_a_src_tree_and_a_package(self):
        self.assertEqual(provenance.source_package(SRC.parent), PACKAGE.resolve())
        self.assertEqual(provenance.source_package(SRC), PACKAGE.resolve())
        self.assertEqual(provenance.source_package(PACKAGE), PACKAGE.resolve())
        self.assertEqual(provenance.source_package(LAB), PACKAGE.resolve())
        self.assertIsNone(provenance.source_package(self.root))

    def test_report_detects_a_stale_launch_module(self):
        tree = self.source_tree()
        stale = tree / "src" / "deskmate_formats" / "lab" / "launch.py"
        stale.write_text(stale.read_text(encoding="utf-8") + "\n# pre-#276 revision\n",
                         encoding="utf-8")
        report = provenance.report(source=tree)
        self.assertFalse(report["ok"])
        self.assertEqual(report["verdict"], "failed")
        self.assertEqual(report["source"]["differences"], ["lab/launch.py"])
        self.assertNotEqual(report["source"]["installation_digest"],
                            report["installation_digest"])

    def test_report_detects_a_stale_internal_dependency(self):
        # `lab.launch` and `lab.resources` verify process termination with
        # `observer.process_health` and reach `supervisor.process_tree`. Six
        # laboratory modules alone reported a match while these could be stale.
        tree = self.source_tree()
        package = tree / "src" / "deskmate_formats"
        for relative in ("observer/process_health.py", "supervisor/process_tree.py"):
            stale = package / relative
            stale.write_text(stale.read_text(encoding="utf-8") + "\n# stale dependency\n",
                             encoding="utf-8")
        report = provenance.report(source=tree)
        self.assertFalse(report["ok"])
        self.assertEqual(report["source"]["differences"],
                         ["observer/process_health.py", "supervisor/process_tree.py"])

    def test_report_names_a_missing_and_an_unexpected_module(self):
        tree = self.source_tree()
        package = tree / "src" / "deskmate_formats"
        # The installation has a module the source cannot produce.
        (package / "lab" / "extra.py").write_text("# not in the installation\n",
                                                  encoding="utf-8")
        # The source has a module the installation lacks.
        (package / "lab" / "launcher.py").unlink()
        report = provenance.report(source=tree)
        self.assertFalse(report["ok"])
        self.assertEqual(report["source"]["missing"], ["lab/extra.py"])
        self.assertEqual(report["source"]["unexpected"], ["lab/launcher.py"])
        self.assertIn("missing: lab/extra.py", report["checks"][-1]["detail"])
        self.assertIn("unexpected: lab/launcher.py", report["checks"][-1]["detail"])

    def test_compare_separates_stale_from_absent_and_extra_modules(self):
        installed = {"lab/cli.py": "a", "lab/extra.py": "b", "lab/launch.py": "stale"}
        reference = {"lab/cli.py": "a", "lab/launch.py": "current", "lab/resources.py": "c"}
        result = provenance.compare(installed, reference)
        self.assertEqual(result["differences"], ["lab/launch.py"])
        self.assertEqual(result["missing"], ["lab/resources.py"])
        self.assertEqual(result["unexpected"], ["lab/extra.py"])
        self.assertFalse(result["matches"])
        self.assertTrue(provenance.compare(reference, dict(reference))["matches"])

    def test_installation_digest_depends_on_names_and_contents(self):
        reference = provenance.module_digests(PACKAGE)
        renamed = {"__init__.py": reference["__init__.py"],
                   "lab/launch.py": reference["lab/launch.py"]}
        self.assertNotEqual(provenance.installation_digest(reference),
                            provenance.installation_digest(renamed))
        changed = dict(reference, **{"lab/launch.py": "0" * 64})
        self.assertNotEqual(provenance.installation_digest(reference),
                            provenance.installation_digest(changed))
        self.assertEqual(provenance.installation_digest(dict(reversed(list(reference.items())))),
                         provenance.installation_digest(reference))

    def test_expected_digest_is_compared_and_mismatch_is_reported(self):
        identity = provenance.report()["installation_digest"]
        matched = provenance.report(expect=identity)
        self.assertTrue(matched["ok"])
        # The digest belongs to the checkout these tests import, so even a match
        # cannot identify the installed controller.
        self.assertEqual(matched["verdict"], "checkout")
        mismatch = provenance.report(expect="0" * 64)
        self.assertFalse(mismatch["ok"])
        self.assertEqual(mismatch["verdict"], "failed")
        self.assertIn("matches_expected_digest",
                      [item["check"] for item in mismatch["checks"]])

    # Path precedence and shadowing -----------------------------------------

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

    def test_an_empty_path_entry_means_the_current_directory(self):
        # `sys.path` contains "" for a script run from its own folder. Skipping it
        # missed an installation that really does precede the imported one.
        install = self.installation()
        elsewhere = self.root / "elsewhere" / "deskmate_formats"
        elsewhere.mkdir(parents=True)
        (elsewhere / "__init__.py").write_text("", encoding="utf-8")
        with working_directory(install):
            self.assertEqual(provenance.package_position(
                install / "deskmate_formats", [""]), 0)
            self.assertEqual(provenance.package_position(
                install / "deskmate_formats", ["", str(install)]), 0)
            self.assertEqual(provenance.shadow_candidates(elsewhere, [""]),
                             [(install / "deskmate_formats").resolve()])

    def test_precedence_decides_between_a_shadow_and_a_later_copy(self):
        # Running from a checkout, the installed wheel comes later on the path and
        # cannot shadow the source tree. Treating it as a shadow would fail every
        # developer preflight and teach the reader to ignore the check.
        first = self.root / "first" / "deskmate_formats"
        second = self.root / "second" / "deskmate_formats"
        for package in (first, second):
            package.mkdir(parents=True)
            (package / "__init__.py").write_text("", encoding="utf-8")
        entries = [str(first.parent), str(second.parent)]
        self.assertEqual(provenance.package_position(first, entries), 0)
        self.assertEqual(provenance.package_position(second, entries), 1)
        self.assertLess(provenance.package_position(first, entries),
                        provenance.package_position(second, entries))

    # Origins and distribution metadata --------------------------------------

    def test_distribution_identity_reports_an_entry_point_verdict(self):
        identity = provenance.distribution_identity()
        if not identity["installed"]:
            self.assertFalse(identity["installed"])
            return
        self.assertIn(identity["entry_point_matches"], (True, False))
        self.assertNotIn("url", identity, "a report must not publish the wheel's location")

    def test_imported_modules_come_from_the_imported_package(self):
        package = provenance.package_directory()
        state = provenance.origin_consistency(
            package, provenance.distribution_identity(package))
        self.assertTrue(state["ok"], state["detail"])
        self.assertIn(state["kind"], ("installed", "checkout"))
        self.assertEqual(state["outside_package"], [])
        for name, origin in state["origins"].items():
            self.assertIsNotNone(origin, name)
            resolved = Path(origin).resolve()
            self.assertTrue(resolved == package or package in resolved.parents, name)

    def test_an_inconsistent_installation_identity_fails(self):
        package = provenance.package_directory()
        distribution = provenance.distribution_identity(package)
        if not distribution["installed"]:
            self.skipTest("no installed distribution metadata for this interpreter")
        # Metadata that places the package inside the installation, but not at the
        # directory that was imported: the two are different installations.
        mismatched = dict(distribution, location=str(package.parent),
                          package_location=str(self.root / "elsewhere"))
        state = provenance.origin_consistency(package, mismatched)
        self.assertFalse(state["ok"])
        self.assertEqual(state["kind"], "inconsistent")
        self.assertTrue(state["distribution_package"])
        self.assertIn("origins_consistent",
                      [item["check"] for item in provenance.report()["checks"]])

    # Command line -----------------------------------------------------------

    def test_preflight_cli_reports_an_inventory_and_says_so(self):
        completed = self.preflight()
        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        payload = json.loads(completed.stdout)
        self.assertTrue(payload["ok"], payload["checks"])
        self.assertEqual(payload["verdict"], "inventory-only")
        self.assertFalse(payload["verified_against"])
        self.assertIn("inventory only", payload["note"])
        # The installation itself lives under the temporary directory, so its paths
        # are legitimate. Only the private registry locator must be absent.
        self.assertNotIn("private-registry-locator", json.dumps(payload),
                         "the report must not echo the registry location")

    def test_preflight_cli_does_not_expose_a_recorded_wheel_location(self):
        private = "file:///C:/private-lab/wheels/deskmate_formats-0.1.0.dev0-py3-none-any.whl"
        install = self.installation(direct_url=private)
        completed = self.preflight("--source", str(SRC.parent), install=install)
        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["distribution"]["wheel_sha256"], "ab" * 32)
        self.assertNotIn("private-lab", completed.stdout)
        self.assertNotIn("file:///", completed.stdout)
        self.assertNotIn("url", payload["distribution"])

    def test_preflight_cli_verifies_against_a_matching_source(self):
        completed = self.preflight("--source", str(SRC.parent))
        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        payload = json.loads(completed.stdout)
        self.assertTrue(payload["ok"], payload["checks"])
        self.assertEqual(payload["verdict"], "verified")
        self.assertTrue(payload["verified_against"])
        self.assertEqual(payload["origins"]["kind"], "installed")
        self.assertTrue(payload["origins"]["same_installation"])

    def test_preflight_cli_detects_a_changed_dependency(self):
        tree = self.source_tree()
        stale = tree / "src" / "deskmate_formats" / "observer" / "process_health.py"
        stale.write_text(stale.read_text(encoding="utf-8") + "\n# stale\n", encoding="utf-8")
        completed = self.preflight("--source", str(tree))
        self.assertEqual(completed.returncode, 3, completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["verdict"], "failed")
        self.assertEqual(payload["source"]["differences"], ["observer/process_health.py"])

    def test_a_matching_checkout_cannot_qualify_a_stale_installation(self):
        # The checkout matches its own source. Beside it, the installation that a
        # launch would run has a stale process-health module. The result may not be
        # `verified`, and it must name the stale installation.
        install = self.installation()
        stale = install / "deskmate_formats" / "observer" / "process_health.py"
        stale.write_text(stale.read_text(encoding="utf-8") + "\n# stale installed copy\n",
                         encoding="utf-8")
        completed = self.preflight("--source", str(SRC.parent),
                                    path=os.pathsep.join([str(SRC), str(install)]))
        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        payload = json.loads(completed.stdout)
        self.assertTrue(payload["ok"], payload["checks"])
        self.assertEqual(payload["verdict"], "checkout")
        self.assertEqual(payload["origins"]["kind"], "checkout")
        self.assertTrue(payload["source"]["matches"])
        self.assertFalse(payload["installed"]["matches"])
        self.assertEqual(payload["installed"]["differences"],
                         ["observer/process_health.py"])
        self.assertIn("does not match the source", payload["note"])
        self.assertIn("process_health.py", payload["note"])

    def test_preflight_cli_exit_three_is_distinct_from_a_refusal(self):
        completed = self.preflight("--expect", "0" * 64)
        self.assertEqual(completed.returncode, 3, completed.stderr)
        self.assertFalse(json.loads(completed.stdout)["ok"])

    def test_preflight_cli_refuses_a_source_without_a_package(self):
        completed = self.preflight("--source", str(self.root))
        self.assertEqual(completed.returncode, 3, completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertIn("matches_source", [item["check"] for item in payload["checks"]])


if __name__ == "__main__":
    unittest.main()
