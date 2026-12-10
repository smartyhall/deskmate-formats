"""Regression tests for mutation-control result classification.

A timeout, a control that cannot run and a mutation an assertion caught are
different results. These tests pin that distinction and the serialisation of a
timed-out child's captured stderr, which is byte-valued on some interpreters.
"""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later

import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import ci_selection_mutation_check as mutation  # noqa: E402


def result(returncode, tail="", timed_out=False):
    return {
        "returncode": returncode,
        "timed_out": timed_out,
        "output_tail": tail,
    }


class OutcomeTests(unittest.TestCase):
    def test_assertion_failure_is_distinguished(self):
        self.assertEqual(
            mutation.outcome(result(1, "FAILED (failures=2)")),
            "assertion-failure",
        )

    def test_errors_alone_are_not_assertion_failures(self):
        self.assertEqual(
            mutation.outcome(result(1, "FAILED (errors=1)")),
            "execution-error",
        )

    def test_assertion_failure_is_not_hidden_by_an_unrelated_error(self):
        self.assertEqual(
            mutation.outcome(result(1, "FAILED (failures=1, errors=2)")),
            "assertion-failure",
        )

    def test_missing_module_is_an_unavailable_environment(self):
        self.assertEqual(
            mutation.outcome(result(
                1, "ModuleNotFoundError: No module named 'synthetic'"
            )),
            "unavailable-environment",
        )

    def test_passed_and_timeout_are_distinct(self):
        self.assertEqual(mutation.outcome(result(0)), "passed")
        self.assertEqual(mutation.outcome(result(None, timed_out=True)), "timeout")


class DispositionTests(unittest.TestCase):
    def test_assertion_detection_is_reported_as_detected(self):
        self.assertEqual(
            mutation.disposition(
                result(0), result(1, "FAILED (failures=1)")
            ),
            "detected",
        )

    def test_timeout_is_not_reported_as_detection(self):
        self.assertEqual(
            mutation.disposition(result(0), result(None, timed_out=True)),
            "timeout",
        )

    def test_failed_baseline_is_unavailable(self):
        self.assertEqual(
            mutation.disposition(result(1, "FAILED (errors=1)"), None),
            "unavailable",
        )

    def test_passing_mutation_is_a_miss(self):
        self.assertEqual(
            mutation.disposition(result(0), result(0)), "missed"
        )

    def test_execution_error_is_not_detection(self):
        self.assertEqual(
            mutation.disposition(result(0), result(1, "Traceback ... ValueError")),
            "execution-error",
        )


class DecodingTests(unittest.TestCase):
    def test_non_utf8_stderr_is_decoded_instead_of_losing_the_evidence(self):
        outcome = mutation.execute(
            [
                sys.executable,
                "-c",
                "import sys\nsys.stderr.buffer.write(b'\\x90')\n"
                "sys.stderr.flush()\n",
            ],
            30,
        )
        self.assertIsInstance(outcome["output_tail"], str)
        json.dumps(outcome)


class TimeoutSerialisationTests(unittest.TestCase):
    def test_timed_out_stderr_is_text_before_serialisation(self):
        outcome = mutation.execute(
            [
                sys.executable,
                "-c",
                (
                    "import sys, time\n"
                    "sys.stderr.write('partial mutation output')\n"
                    "sys.stderr.flush()\n"
                    "time.sleep(30)\n"
                ),
            ],
            2,
        )
        self.assertTrue(outcome["timed_out"])
        self.assertIsInstance(outcome["output_tail"], str)
        self.assertIn("partial mutation output", outcome["output_tail"])
        json.dumps(outcome)  # must not raise TypeError
        self.assertEqual(mutation.outcome(outcome), "timeout")


if __name__ == "__main__":
    unittest.main()
