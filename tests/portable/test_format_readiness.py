"""Portable checks for the format research readiness matrix."""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import verify_format_readiness as readiness  # noqa: E402


class MatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = readiness.load(root=ROOT)

    def test_integrated_matrix_is_valid(self):
        self.assertTrue(readiness.validate(copy.deepcopy(self.data), ROOT))

    def test_profiles_and_families_are_complete(self):
        profiles = self.data["profiles"]
        families = self.data["families"]
        self.assertGreaterEqual(len(profiles), 40)
        self.assertGreaterEqual(len(families), 20)
        names = {profile["family"] for profile in profiles}
        self.assertGreaterEqual(len(names), 15)

    def test_duplicate_profile_is_rejected(self):
        data = copy.deepcopy(self.data)
        data["profiles"].append(copy.deepcopy(data["profiles"][0]))
        with self.assertRaises(readiness.MatrixError):
            readiness.validate(data, ROOT)

    def test_unknown_readiness_level_is_rejected(self):
        data = copy.deepcopy(self.data)
        data["profiles"][0]["readiness"]["independent_encoding"] = "probably-fine"
        with self.assertRaises(readiness.MatrixError):
            readiness.validate(data, ROOT)

    def test_missing_evidence_path_is_rejected(self):
        data = copy.deepcopy(self.data)
        data["profiles"][0]["evidence"].append("docs/research/does-not-exist.md")
        with self.assertRaises(readiness.MatrixError):
            readiness.validate(data, ROOT)

    def test_missing_campaign_spec_is_rejected(self):
        data = copy.deepcopy(self.data)
        data["campaigns"][0]["spec"] = "docs/research/format-readiness/campaigns/99-missing.md"
        with self.assertRaises(readiness.MatrixError):
            readiness.validate(data, ROOT)

    def test_unknown_campaign_dependency_is_rejected(self):
        data = copy.deepcopy(self.data)
        data["campaigns"][0]["depends_on"].append("no-such-campaign")
        with self.assertRaises(readiness.MatrixError):
            readiness.validate(data, ROOT)

    def test_profile_outside_a_family_is_rejected(self):
        data = copy.deepcopy(self.data)
        data["families"][0]["profiles"].pop()
        with self.assertRaises(readiness.MatrixError):
            readiness.validate(data, ROOT)

    def test_parallel_plan_names_integrated_campaigns(self):
        parallel = self.data["parallelization"]
        campaigns = {campaign["id"] for campaign in self.data["campaigns"]}
        self.assertTrue(set(parallel["exclusive_native_guest"]) <= campaigns)
        for item in parallel["parallel_native_and_static"]:
            self.assertIn(item["native"], campaigns)

    def test_report_is_deterministic(self):
        first = readiness.report(self.data)
        second = readiness.report(self.data)
        self.assertEqual(first, second)
        self.assertIn("profiles", first)
        self.assertIn("fair", first.replace("families", "fair"))

    def test_cli_json_is_stable(self):
        path = ROOT / "docs/research/format-readiness-matrix.json"
        self.assertEqual(readiness.main([str(path)]), 0)
        self.assertEqual(readiness.main([str(path), "--json"]), 0)


if __name__ == "__main__":
    unittest.main()
