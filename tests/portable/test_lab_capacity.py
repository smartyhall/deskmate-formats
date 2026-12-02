"""Capacity measurement against synthetic processes.

These tests assert that the measurement works and that it reports what it observed,
not that this host has any particular amount of anything: the numbers are the
campaign's record, not a portable expectation.
"""

import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest

from deskmate_formats.lab import capacity


class HostSnapshotTests(unittest.TestCase):
    def test_snapshot_reports_cpu_memory_and_storage(self):
        with TemporaryDirectory() as directory:
            snapshot = capacity.host_snapshot(directory)
        self.assertGreaterEqual(snapshot["logical_cpus"], 1)
        self.assertTrue(snapshot["memory"], "no memory counters were available")
        self.assertGreater(snapshot["memory"]["total_physical_bytes"], 0)
        self.assertGreaterEqual(snapshot["storage"]["total_bytes"],
                                snapshot["storage"]["free_bytes"])

    def test_unreadable_storage_is_reported_as_absent_not_zero(self):
        snapshot = capacity.host_snapshot(Path("/nonexistent/laboratory/path"))
        self.assertEqual(snapshot["storage"], {})


class ProcessSampleTests(unittest.TestCase):
    def test_own_process_is_measured(self):
        rows = capacity.process_usage([os.getpid()])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["pid"], os.getpid())

    def test_absent_processes_are_omitted(self):
        self.assertEqual(capacity.process_usage([4_000_000_000]), [])
        self.assertEqual(capacity.process_usage([0, -1, "not-a-pid"]), [])

    def test_cpu_delta_of_a_busy_child_is_positive(self):
        child = subprocess.Popen(
            [sys.executable, "-c", "import time\nt=time.process_time()+2.0\n"
                                   "while time.process_time()<t: pass"])
        self.addCleanup(lambda: (child.kill(), child.wait(timeout=30))
                        if child.poll() is None else None)
        before = capacity.comparable(capacity.process_usage([child.pid]))
        self.assertEqual(capacity.delta(before, before), 0.0)
        time.sleep(0.3)
        after = capacity.comparable(capacity.process_usage([child.pid]))
        if before["cpu_seconds"] is None or after["cpu_seconds"] is None:
            self.skipTest("this platform exposes no per-process CPU counter")
        consumed = capacity.delta(before, after)
        self.assertIsNotNone(consumed)
        self.assertGreater(consumed, 0)

    def test_delta_is_withheld_when_the_process_count_changes(self):
        self.assertIsNone(capacity.delta({"processes": 1, "cpu_seconds": 1.0},
                                         {"processes": 2, "cpu_seconds": 5.0}))

    def test_comparable_totals_ignore_missing_counters(self):
        totals = capacity.comparable([
            {"working_set_bytes": 10, "cpu_seconds": 1.0},
            {"working_set_bytes": None, "cpu_seconds": 2.0},
        ])
        self.assertEqual(totals, {"processes": 2, "working_set_bytes": 10,
                                  "cpu_seconds": 3.0})
        self.assertEqual(capacity.comparable([]),
                         {"processes": 0, "working_set_bytes": None, "cpu_seconds": None})


if __name__ == "__main__":
    unittest.main()
