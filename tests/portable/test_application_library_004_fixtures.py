"""Check the Application Library 004 synthetic fixture bytes and provenance."""

from hashlib import sha256
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests/fixtures/application-generated"
MANIFEST = FIXTURES / "manifest.json"
LICENSE = "GPL-3.0-or-later OR CC-BY-4.0"

CASES = {
    "outliner/launch-20261217.out": {
        "size": 882,
        "sha256": "9019194ce3933705799c79ed0393364210f0ad134d825d0e93fec903fbfc4b7b",
        "markers": [
            b"Outline", b"Heading", b"Subheading", b"Topic", b"Subtopic",
            b"Quarterly Launch Plan", b"Product Launch", b"Engineering",
            b"Firmware freeze", b"Beta test",
        ],
    },
    "macros/open-calc-20261217.dat": {
        "size": 48,
        "sha256": "23b77e2306866598a4fbe131e6d6e241dc94cd1daf5afb32566952d10cb24418",
        "markers": [b"ALT+C", b"OPEN CALC", b"DESKTOP.PDM"],
    },
}


class ApplicationLibrary004FixtureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        entries = json.loads(MANIFEST.read_text(encoding="utf-8"))["fixtures"]
        cls.entries = {entry["path"]: entry for entry in entries}

    def test_manifest_entries_match_published_bytes_and_reuse_sidecar(self):
        for name, case in CASES.items():
            with self.subTest(name=name):
                entry = self.entries[name]
                data = (FIXTURES / name).read_bytes()
                self.assertEqual((len(data), sha256(data).hexdigest()),
                                 (case["size"], case["sha256"]))
                self.assertEqual((entry["size"], entry["sha256"]), (case["size"], case["sha256"]))
                self.assertIs(entry["synthetic_data"], True)
                self.assertIs(entry["native_saved"], True)
                for field in ("application", "version", "experiment", "origin",
                              "expected_content", "generation_method", "evidence_class"):
                    self.assertTrue(entry[field].strip(), field)
                sidecar = (FIXTURES / (name + ".license")).read_text(encoding="utf-8")
                self.assertIn(f"SPDX-License-Identifier: {LICENSE}", sidecar)

    def test_outliner_launch_contains_only_synthetic_outline_labels(self):
        data = (FIXTURES / "outliner/launch-20261217.out").read_bytes()
        for marker in (b"Outline", b"Heading", b"Subheading", b"Topic", b"Subtopic"):
            self.assertIn(marker, data)
        for marker in (b"Quarterly Launch Plan", b"Product Launch", b"Engineering",
                       b"Firmware freeze", b"Beta test"):
            self.assertEqual(data.count(marker), 1, marker)
        self.assertNotIn(b"LANGUAGE", data)
        self.assertNotIn(b"DESKBOOK", data)

    def test_macro_companion_storage_contains_synthetic_macro_record(self):
        data = (FIXTURES / "macros/open-calc-20261217.dat").read_bytes()
        for marker in CASES["macros/open-calc-20261217.dat"]["markers"]:
            self.assertIn(marker, data)
        self.assertNotIn(b"Quarterly", data)


if __name__ == "__main__":
    unittest.main()
