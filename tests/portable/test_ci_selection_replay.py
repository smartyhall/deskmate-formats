"""Regression tests for replay qualification semantics.

An unavailable historical revision is a missing measurement, not a pass. These
tests pin the rule that only a replay in which every requested case replayed and
agreed with its reviewed expectation can exit successfully, and that the
diagnostic mode cannot be read as a qualification.
"""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later

import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import ci_selection_replay as replay  # noqa: E402

UNAVAILABLE = {
    "id": "unavailable-history",
    "intent": "revisions absent from this clone",
    "base": "0" * 40,
    "head": "1" * 40,
    "expected": {"category": "non-site"},
}

SUCCESSFUL = {
    "id": "prose-only",
    "intent": "documentation prose",
    "paths": ["docs/research/ci-opt-003-selective-testing-20261207.md"],
    "expected": {
        "category": "documentation-prose",
        "mode": "selected-portable-modules",
    },
}


class ReplayQualificationTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp(prefix="ci-replay-test-"))

    def run_replay(self, cases, *flags):
        cases_path = self.directory / "cases.json"
        output_path = self.directory / "replay.json"
        cases_path.write_text(json.dumps({"cases": cases}), encoding="utf-8")
        status = replay.main([
            "--cases", str(cases_path), "--output", str(output_path), *flags,
        ])
        return status, json.loads(output_path.read_text(encoding="utf-8"))

    def test_unavailable_case_is_recorded_and_not_a_pass(self):
        result = replay.replay(UNAVAILABLE)
        self.assertEqual(result["disposition"], "unavailable")
        self.assertFalse(result["available"])
        self.assertIn("not available", result["error"])

    def test_one_unavailable_case_fails_the_run(self):
        status, evidence = self.run_replay([SUCCESSFUL, UNAVAILABLE])
        self.assertEqual(status, 1)
        self.assertEqual(evidence["dispositions"].get("pass"), 1)
        self.assertEqual(evidence["dispositions"].get("unavailable"), 1)
        self.assertFalse(evidence["qualification"]["complete"])
        self.assertFalse(evidence["qualification"]["qualified"])

    def test_entirely_unavailable_replay_fails(self):
        status, evidence = self.run_replay([UNAVAILABLE, dict(UNAVAILABLE, id="second")])
        self.assertEqual(status, 1)
        self.assertEqual(evidence["dispositions"], {"unavailable": 2})
        self.assertEqual(evidence["qualification"]["available_cases"], 0)
        self.assertFalse(evidence["qualification"]["qualified"])

    def test_genuinely_successful_replay_passes(self):
        status, evidence = self.run_replay([SUCCESSFUL])
        self.assertEqual(status, 0)
        self.assertTrue(evidence["qualification"]["complete"])
        self.assertTrue(evidence["qualification"]["qualified"])
        self.assertEqual(evidence["results"][0]["disposition"], "pass")

    def test_disagreement_still_fails(self):
        case = dict(SUCCESSFUL, id="wrong-expectation",
                    expected={"category": "non-site"})
        status, evidence = self.run_replay([case])
        self.assertEqual(status, 1)
        self.assertEqual(evidence["results"][0]["disposition"], "disagreement")
        self.assertFalse(evidence["qualification"]["qualified"])

    def test_diagnostic_mode_cannot_report_success(self):
        status, evidence = self.run_replay([SUCCESSFUL, UNAVAILABLE], "--permissive")
        self.assertEqual(status, 2)
        self.assertTrue(evidence["qualification"]["permissive"])
        self.assertFalse(evidence["qualification"]["complete"])
        self.assertFalse(evidence["qualification"]["qualified"])

    def test_empty_case_file_fails(self):
        status, evidence = self.run_replay([])
        self.assertEqual(status, 1)
        self.assertEqual(evidence["qualification"]["requested_cases"], 0)
        self.assertFalse(evidence["qualification"]["qualified"])


if __name__ == "__main__":
    unittest.main()
