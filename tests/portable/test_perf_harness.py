"""Portable tests for the performance qualification harness itself.

The comparison tests build reports directly instead of timing real runs: a
comparison rule must be pinned by its inputs, not by whatever the host happened
to measure while the test ran.
"""

from __future__ import annotations

import functools
import importlib.machinery
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from unittest import mock

from deskmate_formats.perf import cli, hostload, microbench, report, sanitize
from deskmate_formats.perf import runner as runner_module
from deskmate_formats.perf.runner import SubprocessTracer, _source_revision, run_suite

import perf_harness_cases as cases


def _run(case_types, *, trace=None, trace_git=False, interval=60.0):
    trace = bool(trace if trace is not None else trace_git)
    loader = unittest.TestLoader()
    suite = unittest.TestSuite(loader.loadTestsFromTestCase(case) for case in case_types)
    return run_suite(suite, label="harness", profile="test", trace_processes=trace,
                     trace_git_commands=trace_git, sample_interval=interval,
                     verbosity=0, stream=io.StringIO())


def self_measurement(test):
    """Skip a test that starts its own instrumented run inside an instrumented one.

The harness patches ``subprocess`` and ``unittest`` process-wide and refuses a
    nested claim, which is the correct behaviour: two runs would attribute each
    other's events.  A suite that measures the harness therefore cannot execute
    these tests while it is itself instrumented.  Saying so is a skip with a
    stated reason, not an error that reads like a product regression; the
    ordinary (uninstrumented) hosted checks still run every one of them.
    """
    @functools.wraps(test)
    def wrapper(*args, **kwargs):
        if runner_module.instrumentation_active():
            raise unittest.SkipTest(
                "the harness cannot measure itself: its instrumentation is "
                "process-wide and a nested run is refused by design"
            )
        return test(*args, **kwargs)

    return wrapper


def self_measurement_class(cls):
    """Apply :func:`self_measurement` to every test method on ``cls``.

    A class fixture that started its own instrumented run would be lost rather
    than skipped: unittest reports one ``setUpClass`` skip and the class's tests
    never produce records, which reads as "discovered but never executed" and
    makes an otherwise clean instrumented report look incomplete.  Skipping
    each test keeps discovery reconciled with execution and states the same
    reason once per test.
    """
    for name, value in list(vars(cls).items()):
        if name.startswith("test_") and callable(value):
            setattr(cls, name, self_measurement(value))
    return cls


def _git_environment():
    env = {key: value for key, value in os.environ.items()
           if not key.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_AUTHOR_NAME="Synthetic", GIT_AUTHOR_EMAIL="source@example.invalid",
               GIT_COMMITTER_NAME="Synthetic", GIT_COMMITTER_EMAIL="source@example.invalid")
    return env


def _init_repository(directory):
    """A repository with one commit, and one tracked file to make dirty later."""
    def git(*arguments):
        return subprocess.run(["git", *arguments], cwd=directory, check=True,
                              env=_git_environment(), capture_output=True)

    git("init", "-q", "-b", "main")
    (Path(directory) / "tracked.txt").write_text("one\n", encoding="utf-8")
    git("add", "tracked.txt")
    git("commit", "-q", "-m", "one")


_CAPTURED: list[dict] = []


class _BlockedClassProbe(unittest.TestCase):
    """Its class fixture reads the progress file, as a blocked one would."""

    @classmethod
    def setUpClass(cls):
        path = Path(os.environ["DESKMATE_PERF_PROGRESS"])
        _CAPTURED.append(json.loads(path.read_text(encoding="utf-8")))

    def run_probe(self):
        return None


class _TeardownClassProbe(unittest.TestCase):
    """Its class teardown reads the progress file, as a blocked one would."""

    @classmethod
    def tearDownClass(cls):
        path = Path(os.environ["DESKMATE_PERF_PROGRESS"])
        _CAPTURED.append(json.loads(path.read_text(encoding="utf-8")))

    def run_probe(self):
        return None


class _ProgressProbe(unittest.TestCase):
    """Read the progress file from inside a running test.

    The method is deliberately not named ``test_*``: the class is constructed
    explicitly by the one test that uses it, and a second discovery of it would
    fail outside that test's environment variable.
    """

    def run_probe(self):
        path = Path(os.environ["DESKMATE_PERF_PROGRESS"])
        _CAPTURED.append(json.loads(path.read_text(encoding="utf-8")))


def _record(identifier, seconds, *, outcome="success", iteration=0, message=""):
    return {
        "test_id": identifier,
        "module": identifier.rsplit(".", 2)[0] if identifier.count(".") > 2 else identifier,
        "case": "Case",
        "name": identifier.rsplit(".", 1)[-1],
        "outcome": outcome,
        "message": message,
        "wall_seconds": seconds,
        "cpu_seconds": 0.1,
        "setup_seconds": 0.0,
        "teardown_seconds": 0.0,
        "spawn_count": 0,
        "spawn_seconds": 0.0,
        "git_calls": 0,
        "git_spawn_seconds": 0.0,
        "git_run_seconds": 0.0,
        "python_spawns": 0,
        "git_commands": {},
        "iteration": iteration,
    }


def _report(tests, *, revision="a" * 40, digest="digest-1", dirty=False,
            python=("CPython", "3.13.17"), platform_name="Windows-10-10.0.19045-SP0",
            cpu=10.0, memory=3_000_000_000, interval=5.0, iterations=1, schema=2,
            wall=100.0, matches_source=True, trace=True, discovered=None,
            suite_errors=None, untracked="untracked-1", progress=None):
    suite_errors = list(suite_errors or ())
    cpu_max = None if cpu is None else cpu + 5
    cpu_min = None if cpu is None else cpu - 5
    return {
        "schema_version": schema,
        "meta": {
            "profile": "portable",
            "label": "synthetic",
            "started_utc": "2026-01-01T00:00:00Z",
            "finished_utc": "2026-01-01T00:01:40Z",
            "wall_seconds": wall,
            "tests": len(tests),
            "outcomes": {},
            "trace_processes": trace,
            "trace_git_commands": False,
            "sample_tests": False,
            "sample_interval": interval,
            **({} if progress is None else {
                "diagnostics": {"progress_file": progress,
                                "progress_overhead_seconds": 0.01 if progress else None},
            }),
            "iteration": 0,
            "iterations": iterations,
            "discovered_tests": len(tests) + len(suite_errors) if discovered is None else discovered,
            "source": {
                "revision": revision,
                "branch": "synthetic",
                "dirty": dirty,
                "worktree_digest": digest,
                "untracked_digest": untracked,
                "untracked_files": 0 if untracked is None else 1,
                "complete": revision is not None,
                "state": "stable" if revision is not None else "unknown",
            },
            "source_changed": revision is None,
            "package": {
                "name": "deskmate_formats",
                "version": "0.1.0.dev0",
                "distribution_version": "0.1.0.dev0",
                "origin": "<path>/src/deskmate_formats",
                "expected_origin": "<path>/src/deskmate_formats",
                "matches_source": matches_source,
                "source_on_path": True,
                "source_first": True,
                "modules": {"runner": "<path>/runner.py"},
            },
        },
        "environment": {
            "python_version": python[1],
            "python_implementation": python[0],
            "platform": platform_name,
            "cpu_count": 6,
        },
        "host": {
            "summary": {
                "samples": 20,
                "cpu_total_percent": {"mean": cpu, "median": cpu,
                                      "max": cpu_max, "min": cpu_min},
                "memory_available_bytes": {"mean": memory, "min": memory},
            },
            "sampling": {
                "interval": interval,
                "samples": 20,
                "expected_at_least": 20,
                "complete": True,
                "error": None,
            },
            "samples": [],
        },
        "tests": tests,
        "suite_errors": suite_errors,
    }


def _warnings(comparison):
    return " | ".join(comparison["warnings"])


class HostLoadTests(unittest.TestCase):
    def test_sampler_reports_identity_and_pressure(self):
        sampler = hostload.HostSampler()
        first = sampler.sample()
        self.assertRegex(first.at_utc, r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
        self.assertGreater(first.process_count or 0, 0)
        if first.memory_total_bytes is not None:
            self.assertGreater(first.memory_total_bytes, 0)
            self.assertIsNotNone(first.memory_available_bytes)
            self.assertLessEqual(first.memory_available_bytes, first.memory_total_bytes)
        # A second sample may still have no CPU figure if the counters did not move.
        second = sampler.sample()
        if second.cpu_total_percent is not None:
            self.assertGreaterEqual(second.cpu_total_percent, 0.0)
            self.assertLessEqual(second.cpu_total_percent, 100.0)

    def test_windows_kernel_time_excludes_idle(self):
        # GetSystemTimes reports kernel time including idle. 80 idle, 90 kernel
        # (10 of it busy) and 10 user is 20% busy; summed naively it reads 55.6%.
        times = hostload._windows_times(80, 90, 10)
        sampler = hostload.HostSampler()
        sampler._previous = (0, 0, 0)
        self.assertEqual(sampler._deltas(times), (20.0, 10.0, 10.0))

    def test_a_backward_counter_makes_the_interval_unknown(self):
        sampler = hostload.HostSampler()
        sampler._previous = (100, 100, 100)
        self.assertEqual(sampler._deltas((50, 120, 120)), (None, None, None))
        # The new counters stay the baseline, so the next interval can be read.
        self.assertEqual(sampler._previous, (50, 120, 120))

    def test_each_timeline_owns_its_cpu_baseline(self):
        first = hostload.HostTimeline(interval=60.0)
        second = hostload.HostTimeline(interval=60.0)
        self.assertIsNot(first.sampler, second.sampler)

    def test_timeline_rejects_an_unusable_interval(self):
        for bad in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                hostload.HostTimeline(interval=bad)

    def test_missing_process_memory_fields_stay_unknown(self):
        memory = hostload.ProcessMemory(working_set_bytes=None,
                                        peak_working_set_bytes=1024,
                                        private_bytes=None)
        self.assertEqual(memory.as_dict()["working_set_bytes"], None)
        self.assertEqual(memory.as_dict()["peak_working_set_bytes"], 1024)

    def test_summary_handles_missing_cpu(self):
        summary = hostload.summarize_samples([hostload.HostSample(at_utc="2026-01-01T00:00:00Z")])
        self.assertEqual(summary["samples"], 1)
        self.assertIsNone(summary["cpu_total_percent"]["mean"])
        self.assertIsNone(summary["memory_available_bytes"]["min"])

    def test_environment_describes_interpreter(self):
        environment = hostload.describe_environment()
        expected = ".".join(str(part) for part in sys.version_info[:3])
        self.assertEqual(environment["python_version"], expected)
        self.assertEqual(environment["python_executable"], sys.executable)
        self.assertGreater(environment["cpu_count"], 0)


class SourceIdentityTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp(prefix="deskmate-source-identity-"))
        self.addCleanup(shutil.rmtree, self.directory, True)

    def _environment(self):
        return _git_environment()

    def _git(self, *arguments):
        return subprocess.run(["git", *arguments], cwd=self.directory, check=True,
                              env=self._environment(), capture_output=True)

    def test_absent_repository_is_unknown_not_clean(self):
        info = _source_revision(self.directory)
        self.assertFalse(info["complete"])
        self.assertIsNone(info["revision"])
        # "clean" and "not a repository" must not look the same.
        self.assertIsNone(info["dirty"])
        self.assertIsNone(info["worktree_digest"])
        self.assertTrue(info["failed_commands"])
        for failure in info["failed_commands"]:
            self.assertNotIn("stderr", failure)

    def test_digest_pins_the_uncommitted_change(self):
        if shutil.which("git") is None:
            self.skipTest("git is not available")
        self._git("init", "-q", "-b", "main")
        (self.directory / "file.txt").write_text("one\n", encoding="utf-8")
        self._git("add", "file.txt")
        self._git("commit", "-q", "-m", "one")
        clean = _source_revision(self.directory)
        self.assertTrue(clean["complete"])
        self.assertFalse(clean["dirty"])
        self.assertRegex(clean["worktree_digest"], r"^[0-9a-f]{64}$")
        (self.directory / "file.txt").write_text("two\n", encoding="utf-8")
        dirty = _source_revision(self.directory)
        self.assertTrue(dirty["dirty"])
        self.assertTrue(dirty["complete"])
        self.assertNotEqual(clean["worktree_digest"], dirty["worktree_digest"])

    def test_untracked_file_contents_are_bound(self):
        if shutil.which("git") is None:
            self.skipTest("git is not available")
        _init_repository(self.directory)
        untracked = self.directory / "extra_case.py"
        untracked.write_text("VALUE = 1\n", encoding="utf-8")
        first = _source_revision(self.directory)
        self.assertTrue(first["dirty"])
        self.assertTrue(first["complete"])
        self.assertEqual(first["untracked_files"], 1)
        self.assertRegex(first["untracked_digest"], r"^[0-9a-f]{64}$")

        # Same pathname, same ``??`` classification, different bytes.  The
        # tracked-file digest cannot see this; the untracked digest must.
        untracked.write_text("VALUE = 2\n", encoding="utf-8")
        second = _source_revision(self.directory)
        self.assertEqual(second["dirty"], first["dirty"])
        self.assertEqual(second["worktree_digest"], first["worktree_digest"])
        self.assertNotEqual(second["untracked_digest"], first["untracked_digest"])
        self.assertTrue(second["complete"])

    def test_untracked_files_beyond_the_budget_are_not_qualified(self):
        if shutil.which("git") is None:
            self.skipTest("git is not available")
        _init_repository(self.directory)
        (self.directory / "large_untracked.bin").write_bytes(b"x" * (1_048_576 + 1))
        info = _source_revision(self.directory)
        self.assertTrue(info["untracked_truncated"])
        self.assertIsNone(info["untracked_digest"])
        # Unbound bytes must not read as a qualified identity.
        self.assertFalse(info["complete"])

    def test_untracked_aggregate_budget_refuses_the_file_that_would_exceed_it(self):
        (self.directory / "first.bin").write_bytes(b"a" * 3_000)
        (self.directory / "second.bin").write_bytes(b"b" * 3_000)
        with mock.patch.object(runner_module, "_UNTRACKED_MAX_TOTAL_BYTES", 4_096):
            info = runner_module._untracked_identity(
                self.directory, b"first.bin\0second.bin\0")
        # The first file fits; the second is refused *before* its bytes are
        # read, so the digest cannot quietly describe only part of the tree.
        self.assertEqual(info["untracked_files"], 1)
        self.assertEqual(info["untracked_bytes"], 3_000)
        self.assertEqual(info["untracked_reason"], "over_budget")
        self.assertTrue(info["untracked_truncated"])
        self.assertIsNone(info["untracked_digest"])

    def test_untracked_symbolic_link_is_refused_without_following_it(self):
        target = self.directory / "outside.txt"
        target.write_text("private\n", encoding="utf-8")
        link = self.directory / "redirect.txt"
        try:
            os.symlink(target, link)
        except (OSError, NotImplementedError, AttributeError):
            self.skipTest("symbolic links are not available to this account")
        info = runner_module._untracked_identity(self.directory, b"redirect.txt\0")
        self.assertEqual(info["untracked_reason"], "nonregular")
        self.assertTrue(info["untracked_truncated"])
        self.assertIsNone(info["untracked_digest"])
        self.assertEqual(info["untracked_files"], 0)

    def test_untracked_file_that_grows_between_listing_and_reading_is_refused(self):
        target = self.directory / "growing.bin"
        target.write_bytes(b"small\n")
        real_open = os.open

        def grow_then_open(path, flags, *arguments, **keywords):
            # The file is listed at one size and read at another, as a build
            # step writing into the tree between the two syscalls would do.
            Path(path).write_bytes(Path(path).read_bytes() + b"more\n")
            return real_open(path, flags, *arguments, **keywords)

        with mock.patch.object(runner_module.os, "open", grow_then_open):
            info = runner_module._untracked_identity(self.directory, b"growing.bin\0")
        self.assertEqual(info["untracked_reason"], "changed")
        self.assertTrue(info["untracked_truncated"])
        self.assertIsNone(info["untracked_digest"])

    def test_untracked_read_cannot_run_past_the_remaining_budget(self):
        (self.directory / "bounded.bin").write_bytes(b"x" * 4)
        real_read = os.read

        def overlong(descriptor, count):
            # A descriptor that keeps producing bytes must be stopped by the
            # reader, not by the file happening to end.
            return real_read(descriptor, count) + b"y" * count

        with mock.patch.object(runner_module, "_UNTRACKED_MAX_TOTAL_BYTES", 8), \
                mock.patch.object(runner_module.os, "read", overlong):
            info = runner_module._untracked_identity(self.directory, b"bounded.bin\0")
        self.assertEqual(info["untracked_reason"], "over_budget")
        self.assertTrue(info["untracked_truncated"])
        self.assertIsNone(info["untracked_digest"])

    def test_untracked_identity_reports_no_filename(self):
        (self.directory / "confidential-name.py").write_text("VALUE = 1\n", encoding="utf-8")
        bound = runner_module._untracked_identity(self.directory, b"confidential-name.py\0")
        self.assertRegex(bound["untracked_digest"], r"^[0-9a-f]{64}$")
        refused = runner_module._untracked_identity(self.directory, b"../confidential-name.py\0")
        for info in (bound, refused):
            self.assertNotIn("confidential-name", json.dumps(info))
            self.assertNotIn(str(self.directory), json.dumps(info))


class RunnerTests(unittest.TestCase):
    def test_records_identity_outcome_and_fixture_time(self):
        result = _run([cases.FastCase, cases.SlowCase])
        self.assertTrue(result.successful)
        records = {record.name: record for record in result.records}
        self.assertEqual(records["test_immediate"].outcome, "success")
        slow = records["test_deliberate_delay"]
        self.assertGreaterEqual(slow.wall_seconds, 0.2)
        self.assertGreaterEqual(slow.setup_seconds, 0.04)
        self.assertGreaterEqual(slow.teardown_seconds, 0.04)
        self.assertEqual(slow.module, "perf_harness_cases")
        self.assertEqual(slow.case, "SlowCase")
        self.assertGreaterEqual(result.wall_seconds, slow.wall_seconds)

    def test_failure_is_recorded_without_changing_semantics(self):
        result = _run([cases.FailureCase])
        self.assertFalse(result.successful)
        record = result.records[0]
        self.assertEqual(record.outcome, "failure")
        self.assertIn("synthetic failure", record.message)

    def test_failure_message_is_redacted_when_recorded(self):
        result = _run([cases.PathMessageCase])
        record = result.records[0]
        self.assertEqual(record.outcome, "failure")
        self.assertIn("<path>", record.message)
        self.assertNotIn("Users", record.message)
        self.assertNotIn("evidence.json", record.message)

    def test_subtest_outcomes_use_the_failure_exception(self):
        result = _run([cases.SubtestFailureCase, cases.SubtestErrorCase])
        outcomes = {record.case: record.outcome for record in result.records}
        self.assertEqual(outcomes["SubtestFailureCase"], "failure")
        self.assertEqual(outcomes["SubtestErrorCase"], "error")

    def test_class_level_error_is_kept_as_a_suite_issue(self):
        result = _run([cases.BrokenSetupCase])
        self.assertFalse(result.successful)
        self.assertEqual(result.records, [])
        self.assertEqual(len(result.suite_errors), 1)
        self.assertEqual(result.suite_errors[0]["outcome"], "error")
        self.assertIn("synthetic class fixture failure", result.suite_errors[0]["message"])
        self.assertEqual(result.meta["discovered_tests"], 2)

        summary = report.summarize(result.as_dict())
        self.assertEqual(summary["totals"]["suite_errors"], 1)
        self.assertEqual(summary["totals"]["failures"], 1)
        self.assertEqual(summary["failures"][0]["scope"], "suite")
        kinds = {issue["kind"] for issue in summary["integrity"]}
        self.assertIn("not-executed", kinds)

    @self_measurement
    def test_subprocess_tracing_counts_spawns(self):
        result = _run([cases.SpawnCase], trace=True)
        record = result.records[0]
        self.assertEqual(record.subprocess_calls, 1)
        self.assertGreaterEqual(record.spawn_count, 1)
        self.assertGreaterEqual(record.python_spawns, 1)
        self.assertGreater(record.spawn_max_seconds, 0.0)
        self.assertGreater(record.subprocess_seconds, 0.0)

    def test_untraced_runs_report_zero_spawns(self):
        result = _run([cases.SpawnCase], trace=False)
        self.assertEqual(result.records[0].spawn_count, 0)

    @self_measurement
    def test_hook_bookkeeping_is_recorded_as_a_lower_bound(self):
        result = _run([cases.SpawnCase], trace=True)
        instrumentation = result.meta["instrumentation"]
        self.assertTrue(instrumentation["process_tracing"])
        self.assertGreaterEqual(instrumentation["spawn_events_observed"], 1)
        self.assertGreater(instrumentation["hook_bookkeeping_seconds"], 0.0)
        self.assertIn("lower bound", instrumentation["overhead_boundary"])
        untraced = _run([cases.SpawnCase], trace=False)
        self.assertEqual(untraced.meta["instrumentation"]["events_observed"], 0)
        self.assertIsNone(untraced.meta["instrumentation"]["hook_bookkeeping_seconds"])

    def test_progress_file_names_the_test_that_is_running(self):
        directory = Path(tempfile.mkdtemp(prefix="deskmate-perf-progress-"))
        self.addCleanup(shutil.rmtree, directory, True)
        path = directory / "progress.json"
        _CAPTURED.clear()
        os.environ["DESKMATE_PERF_PROGRESS"] = str(path)
        self.addCleanup(os.environ.pop, "DESKMATE_PERF_PROGRESS", None)
        loader = unittest.TestLoader()
        suite = unittest.TestSuite([_ProgressProbe("run_probe"),
                                    loader.loadTestsFromTestCase(cases.SlowCase)])
        result = run_suite(suite, sample_interval=60.0, verbosity=0,
                           stream=io.StringIO(), progress=path)
        self.assertTrue(result.successful)
        self.assertTrue(result.meta["diagnostics"]["progress_file"])
        # The file named the probe test *while it was running*, which is what a
        # stalled suite needs: the name of the test that has not returned.
        self.assertEqual(_CAPTURED[0]["test_id"],
                         "test_perf_harness._ProgressProbe.run_probe")
        self.assertEqual(_CAPTURED[0]["state"], "running")
        # A dotted identifier carries no path, and the file is small.
        self.assertNotIn(str(directory), json.dumps(_CAPTURED[0]))
        self.assertLess(path.stat().st_size, 512)
        # After a clean run the file says so; keeping the last started test
        # would make a finished suite look like one that never returned.
        final = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(final["state"], "finished")
        self.assertTrue(final["successful"])
        self.assertEqual(final["tests_run"], 2)
        # The write cost sits inside the suite clock and is stated, not implied.
        # The described region is the whole write path, preparation included.
        diagnostics = result.meta["diagnostics"]
        self.assertGreater(diagnostics["progress_overhead_seconds"], 0.0)
        self.assertLessEqual(diagnostics["progress_overhead_seconds"],
                             result.wall_seconds)
        self.assertEqual(diagnostics["progress_file_iterations"], 1)
        self.assertEqual(diagnostics["progress_overhead_unknown_iterations"], 0)
        self.assertIn("payload preparation", diagnostics["boundary"])
        self.assertIn("running", diagnostics["progress_states"])
        self.assertIn("finished", diagnostics["progress_states"])

    def test_a_class_level_fixture_is_named_while_it_runs(self):
        directory = Path(tempfile.mkdtemp(prefix="deskmate-perf-progress-"))
        self.addCleanup(shutil.rmtree, directory, True)
        path = directory / "progress.json"
        _CAPTURED.clear()
        os.environ["DESKMATE_PERF_PROGRESS"] = str(path)
        self.addCleanup(os.environ.pop, "DESKMATE_PERF_PROGRESS", None)
        result = run_suite(unittest.TestSuite([_BlockedClassProbe("run_probe")]),
                           sample_interval=60.0, verbosity=0, stream=io.StringIO(),
                           progress=path)
        self.assertTrue(result.successful)
        # A blocked setUpClass has no test of its own; without the fixture
        # dispatch state the file would still name whatever ran before it.  The
        # state says "dispatched", and index 0 is the dispatch that can run
        # setUpClass rather than one unittest's guard will return from.
        self.assertEqual(_CAPTURED[0]["state"], "class-fixture-dispatch")
        self.assertEqual(_CAPTURED[0]["fixture_dispatch_index"], 0)
        self.assertIn("_BlockedClassProbe", _CAPTURED[0]["test_id"])
        states = result.meta["diagnostics"]["progress_states"]
        self.assertIn("class-fixture-dispatch", states)
        self.assertIn("finished", states)

    def test_a_final_class_teardown_is_named_while_it_runs(self):
        directory = Path(tempfile.mkdtemp(prefix="deskmate-perf-progress-"))
        self.addCleanup(shutil.rmtree, directory, True)
        path = directory / "progress.json"
        _CAPTURED.clear()
        os.environ["DESKMATE_PERF_PROGRESS"] = str(path)
        self.addCleanup(os.environ.pop, "DESKMATE_PERF_PROGRESS", None)
        result = run_suite(unittest.TestSuite([_TeardownClassProbe("run_probe")]),
                           sample_interval=60.0, verbosity=0, stream=io.StringIO(),
                           progress=path)
        self.assertTrue(result.successful)
        # The last test has already returned, so without a teardown state the
        # file would still name it and a block inside tearDownClass would read
        # as a blocked test instead of a blocked final fixture.
        self.assertEqual(_CAPTURED[0]["state"], "class-teardown-dispatch")
        self.assertIn("_TeardownClassProbe", _CAPTURED[0]["test_id"])
        states = result.meta["diagnostics"]["progress_states"]
        self.assertIn("class-teardown-dispatch", states)
        self.assertIn("finished", states)

    def test_repeat_fixture_dispatches_are_numbered_per_owner(self):
        directory = Path(tempfile.mkdtemp(prefix="deskmate-perf-progress-"))
        self.addCleanup(shutil.rmtree, directory, True)
        path = directory / "progress.json"
        writer = runner_module._ProgressWriter(path)
        writer.fixture_dispatch("class-fixture-dispatch", "m.C")
        first = json.loads(path.read_text(encoding="utf-8"))
        writer.fixture_dispatch("class-fixture-dispatch", "m.C")
        second = json.loads(path.read_text(encoding="utf-8"))
        # unittest dispatches the fixture handler for every test in a class but
        # only the first dispatch can run setUpClass; the index says which is
        # which instead of presenting every dispatch as a fixture executing.
        self.assertEqual(first["state"], "class-fixture-dispatch")
        self.assertEqual(first["fixture_dispatch_index"], 0)
        self.assertEqual(second["fixture_dispatch_index"], 1)

    def test_progress_diagnostics_are_reported_as_absent_when_unused(self):
        result = _run([cases.FastCase])
        diagnostics = result.meta["diagnostics"]
        self.assertFalse(diagnostics["progress_file"])
        self.assertEqual(diagnostics["progress_file_iterations"], 0)
        # No file was written, so the cost is a measured zero rather than an
        # unknown: this run's own report can say what it did.  The counter is
        # for merges that include a report which cannot say at all.
        self.assertEqual(diagnostics["progress_overhead_seconds"], 0.0)
        self.assertEqual(diagnostics["progress_overhead_unknown_iterations"], 0)

    @self_measurement
    def test_spawn_and_run_events_are_counted_separately(self):
        result = _run([cases.SpawnCase], trace=True)
        instrumentation = result.meta["instrumentation"]
        # One ``subprocess.run`` produces one call event *and* one spawn event;
        # a single total would overstate process launches.
        self.assertGreaterEqual(instrumentation["spawn_events_observed"], 1)
        self.assertGreaterEqual(instrumentation["run_events_observed"], 1)
        self.assertEqual(
            instrumentation["events_observed"],
            instrumentation["spawn_events_observed"] + instrumentation["run_events_observed"],
        )

    def test_an_unwritable_progress_file_never_fails_the_run(self):
        directory = Path(tempfile.mkdtemp(prefix="deskmate-perf-progress-"))
        self.addCleanup(shutil.rmtree, directory, True)
        # A directory cannot be replaced by a file: the diagnostic must give up
        # rather than take the measurement with it.
        result = run_suite(unittest.TestLoader().loadTestsFromTestCase(cases.FastCase),
                           sample_interval=60.0, verbosity=0, stream=io.StringIO(),
                           progress=directory)
        self.assertTrue(result.successful)
        self.assertTrue(result.meta["diagnostics"]["progress_file"])

    @self_measurement
    def test_instrumentation_state_is_readable(self):
        self.assertFalse(runner_module.instrumentation_active())
        tracer = SubprocessTracer()
        tracer.install()
        try:
            self.assertTrue(runner_module.instrumentation_active())
        finally:
            tracer.uninstall()
        self.assertFalse(runner_module.instrumentation_active())

    @self_measurement
    def test_git_subcommands_are_counted_when_sampled(self):
        result = _run([cases.GitCase], trace_git=True)
        record = result.records[0]
        self.assertEqual(record.git_commands.get("init"), 1)
        self.assertEqual(record.git_commands.get("rev-parse"), 1)
        self.assertEqual(sum(record.git_commands.values()), record.git_calls)

    @self_measurement
    def test_git_subcommands_are_not_sampled_by_default(self):
        result = _run([cases.GitCase], trace=True)
        record = result.records[0]
        self.assertGreaterEqual(record.git_calls, 2)
        self.assertEqual(record.git_commands, {})

    @self_measurement
    def test_git_creation_latency_is_separate_from_call_duration(self):
        result = _run([cases.GitCase], trace=True)
        record = result.records[0]
        self.assertGreater(record.git_spawn_seconds, 0.0)
        self.assertGreater(record.git_run_seconds, 0.0)
        # A call contains its own process creation, so the call sum cannot be
        # smaller than the creation sum.
        self.assertGreaterEqual(record.git_run_seconds + 1e-6, record.git_spawn_seconds)

    def test_post_execution_source_query_cannot_inflate_suite_duration(self):
        real = runner_module._source_revision
        calls = []

        def delayed(directory):
            calls.append(directory)
            if len(calls) == 2:  # the post-execution qualification only
                time.sleep(0.4)
            return real(directory)

        with mock.patch.object(runner_module, "_source_revision", delayed):
            result = _run([cases.FastCase])

        timing = result.meta["timing"]
        self.assertEqual(len(calls), 2)
        self.assertGreaterEqual(timing["post_source_seconds"], 0.35)
        # The suite took milliseconds; the deliberately slow provenance query
        # must not appear in its duration.
        self.assertLess(result.wall_seconds, 1.0)
        self.assertAlmostEqual(result.wall_seconds, timing["execution_seconds"], places=3)
        self.assertGreater(timing["harness_seconds"], result.wall_seconds)
        self.assertGreaterEqual(
            timing["harness_seconds"],
            timing["pre_source_seconds"] + timing["execution_seconds"]
            + timing["post_source_seconds"],
        )

    def test_untracked_content_change_during_a_run_breaks_source_identity(self):
        if shutil.which("git") is None:
            self.skipTest("git is not available")
        repository = Path(tempfile.mkdtemp(prefix="deskmate-run-identity-"))
        self.addCleanup(shutil.rmtree, repository, True)
        _init_repository(repository)
        target = repository / "untracked_case.py"
        target.write_text("VALUE = 1\n", encoding="utf-8")
        os.environ["DESKMATE_PERF_UNTRACKED"] = str(target)
        self.addCleanup(os.environ.pop, "DESKMATE_PERF_UNTRACKED", None)

        suite = unittest.TestSuite(
            [unittest.TestLoader().loadTestsFromTestCase(cases.UntrackedMutationCase)]
        )
        result = run_suite(suite, source_directory=repository, sample_interval=60.0,
                           verbosity=0, stream=io.StringIO())
        self.assertTrue(result.successful)
        self.assertTrue(result.meta["source_changed"])
        self.assertIsNone(result.meta["source"]["revision"])
        self.assertEqual(result.meta["source"]["state"], "changed")

    def test_git_subcommand_parsing_skips_global_options(self):
        from deskmate_formats.perf.runner import _git_subcommand
        self.assertEqual(_git_subcommand(["git", "-c", "core.autocrlf=false", "rev-parse", "HEAD"]),
                         "rev-parse")
        self.assertEqual(_git_subcommand("git log -1 --oneline"), "log")
        self.assertEqual(_git_subcommand([Path("git.exe"), "status"]), "status")
        self.assertEqual(_git_subcommand([Path("git"), "rev-parse"]).lower(), "rev-parse")
        self.assertEqual(_git_subcommand(["git"]), "unknown")

    def test_peak_working_set_delta_starts_from_the_peak(self):
        result = _run([cases.SlowCase])
        record = result.records[0]
        if record.working_set_peak_before is None or record.working_set_peak_after is None:
            self.skipTest("the host does not report process peak working set")
        self.assertEqual(
            record.peak_working_set_delta,
            max(0, record.working_set_peak_after - record.working_set_peak_before),
        )

    def test_run_records_before_and_after_identity(self):
        result = _run([cases.FastCase])
        self.assertIn("source_before", result.meta)
        self.assertIn("source_after", result.meta)
        self.assertEqual(result.meta["iterations"], 1)
        self.assertIn("matches_source", result.meta["package"])
        # The index is evidence; the gate is whether anything earlier could
        # supply the package (the discovery directory precedes it legitimately).
        self.assertIn("source_index", result.meta["package"])
        self.assertIsInstance(result.meta["package"]["source_first"], bool)
        self.assertNotIn("working_directory", result.meta)
        self.assertNotIn("command", result.meta)

    def test_invalid_measurement_configuration_is_rejected(self):
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromTestCase(cases.FastCase)
        for bad in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                run_suite(suite, sample_interval=bad, stream=io.StringIO())
        with self.assertRaises(ValueError):
            run_suite(suite, iteration=-1, stream=io.StringIO())

    @self_measurement
    def test_instrumented_runs_cannot_overlap(self):
        tracer = SubprocessTracer()
        tracer.install()
        try:
            suite = unittest.TestLoader().loadTestsFromTestCase(cases.FastCase)
            with self.assertRaises(RuntimeError):
                run_suite(suite, trace_processes=True, sample_interval=60.0,
                          stream=io.StringIO())
        finally:
            tracer.uninstall()
        # The hooks are restored, so a later run still works.
        self.assertTrue(_run([cases.FastCase]).successful)


class PackagePathOrderingTests(unittest.TestCase):
    def test_a_path_entry_without_the_package_does_not_shadow_the_source(self):
        source = str(Path(sys.modules["deskmate_formats"].__file__).resolve().parent.parent)
        unrelated = Path(tempfile.mkdtemp(prefix="deskmate-perf-path-"))
        self.addCleanup(shutil.rmtree, unrelated, True)
        self.assertTrue(runner_module._source_wins_import([str(unrelated), source], source))
        self.assertEqual(runner_module._source_wins_import([str(unrelated), source], source), True)
        # An entry that really does import the package must win the comparison.
        (unrelated / "deskmate_formats").mkdir()
        (unrelated / "deskmate_formats" / "__init__.py").write_text("", encoding="utf-8")
        self.assertFalse(runner_module._source_wins_import([str(unrelated), source], source))
        # A source that is not on the path at all cannot be first.
        self.assertFalse(runner_module._source_wins_import([str(unrelated)], source))

    def test_a_directory_that_is_not_a_package_is_not_a_candidate(self):
        directory = Path(tempfile.mkdtemp(prefix="deskmate-perf-path-"))
        self.addCleanup(shutil.rmtree, directory, True)
        (directory / "deskmate_formats").mkdir()
        self.assertFalse(runner_module._provides_package(str(directory)))
        (directory / "deskmate_formats" / "__init__.py").write_text("", encoding="utf-8")
        self.assertTrue(runner_module._provides_package(str(directory)))

    def _source_root(self) -> str:
        return str(Path(sys.modules["deskmate_formats"].__file__).resolve().parent.parent)

    def _scratch(self) -> Path:
        directory = Path(tempfile.mkdtemp(prefix="deskmate-perf-path-"))
        self.addCleanup(shutil.rmtree, directory, True)
        return directory

    def test_a_module_file_ahead_of_the_source_shadows_it(self):
        directory = self._scratch()
        (directory / "deskmate_formats.py").write_text("", encoding="utf-8")
        source = self._source_root()
        verdict = runner_module._import_shadowing([str(directory), source], source)
        self.assertFalse(verdict.wins)
        self.assertTrue(verdict.certain)
        self.assertEqual(verdict.shadowing, [{"position": 0, "category": "module-file"}])
        # The verdict carries categories and positions, never pathnames.
        self.assertNotIn(str(directory), json.dumps(verdict.shadowing))

    def test_an_extension_module_ahead_of_the_source_shadows_it(self):
        directory = self._scratch()
        # The interpreter's own suffix list, so the ABI tag is part of the name
        # (``deskmate_formats.cp313-win_amd64.pyd``) rather than a guess here.
        tagged = "deskmate_formats" + importlib.machinery.EXTENSION_SUFFIXES[0]
        (directory / tagged).write_text("", encoding="utf-8")
        source = self._source_root()
        # An entry *after* the source cannot shadow it.
        self.assertTrue(runner_module._source_wins_import([source, str(directory)], source))
        verdict = runner_module._import_shadowing([str(directory), source], source)
        self.assertFalse(verdict.wins)
        self.assertEqual(verdict.shadowing[0]["category"], "extension-module")

    def test_an_archive_ahead_of_the_source_shadows_it(self):
        directory = self._scratch()
        source = self._source_root()
        empty = directory / "empty.zip"
        with zipfile.ZipFile(empty, "w") as archive:
            archive.writestr("unrelated_module.py", "")
        self.assertTrue(runner_module._source_wins_import([str(empty), source], source))
        populated = directory / "packages.zip"
        with zipfile.ZipFile(populated, "w") as archive:
            archive.writestr("deskmate_formats/__init__.py", "")
        verdict = runner_module._import_shadowing([str(populated), source], source)
        self.assertFalse(verdict.wins)
        self.assertEqual(verdict.shadowing[0]["category"], "archive-member")

    def test_an_uninspectable_entry_is_not_read_as_harmless(self):
        directory = self._scratch()
        source = self._source_root()
        with mock.patch.object(runner_module, "_entry_names",
                               side_effect=PermissionError("denied")):
            verdict = runner_module._import_shadowing([str(directory), source], source)
        self.assertFalse(verdict.wins)
        # A candidate that could not be ruled out is not a proven first place
        # either, so the verdict is uncertified rather than clean.
        self.assertFalse(verdict.certain)
        self.assertEqual(verdict.shadowing[0]["category"], "uninspectable")

    def test_a_namespace_portion_does_not_shadow_a_regular_package(self):
        directory = self._scratch()
        (directory / "deskmate_formats").mkdir()
        self.assertIsNone(runner_module._path_entry_shadow(str(directory)))

    def test_a_plain_file_entry_is_not_a_candidate(self):
        directory = self._scratch()
        note = directory / "notes.txt"
        note.write_text("", encoding="utf-8")
        self.assertIsNone(runner_module._path_entry_shadow(str(note)))
        self.assertIsNone(runner_module._path_entry_shadow(str(directory / "absent")))

    def test_an_extension_package_initialiser_ahead_of_the_source_shadows_it(self):
        directory = self._scratch()
        package = directory / "deskmate_formats"
        package.mkdir()
        # A package whose ``__init__`` is an extension module: the directory has
        # no ``__init__.py``, so a name check for one would call it harmless.
        (package / ("__init__" + importlib.machinery.EXTENSION_SUFFIXES[0])).write_text(
            "", encoding="utf-8")
        source = self._source_root()
        verdict = runner_module._import_shadowing([str(directory), source], source)
        self.assertFalse(verdict.wins)
        self.assertEqual(verdict.shadowing[0]["category"], "extension-package")

    def test_a_zip_subpath_ahead_of_the_source_shadows_it(self):
        directory = self._scratch()
        archive = directory / "packages.zip"
        with zipfile.ZipFile(archive, "w") as bundle:
            bundle.writestr("vendor/deskmate_formats/__init__.py", "")
        # zipimport accepts ``archive.zip/vendor`` as a path entry; it has no
        # stat of its own, so a filesystem-only inspection would miss it.
        entry = str(archive) + "/vendor"
        source = self._source_root()
        verdict = runner_module._import_shadowing([entry, source], source)
        self.assertFalse(verdict.wins)
        self.assertEqual(verdict.shadowing, [{"position": 0, "category": "archive-member"}])
        self.assertNotIn(str(directory), json.dumps(verdict.shadowing))

    def test_a_not_a_directory_stat_is_treated_as_a_possible_archive_subpath(self):
        # On POSIX, ``stat("archive.zip/member")`` raises ENOTDIR, not ENOENT.
        # The entry is still importable through zipimport, so the archive finder
        # must decide; treating the error as an inspection failure would make an
        # importable subpath look uninspectable.
        directory = self._scratch()
        archive = directory / "packages.zip"
        with zipfile.ZipFile(archive, "w") as bundle:
            bundle.writestr("vendor/deskmate_formats/__init__.py", "")
        entry = str(archive) + "/vendor"
        original = os.stat

        def _stat(path, *arguments, **keywords):
            if os.path.normcase(str(path)) == os.path.normcase(entry):
                raise NotADirectoryError(20, "Not a directory", str(path))
            return original(path, *arguments, **keywords)

        with mock.patch.object(os, "stat", side_effect=_stat):
            category = runner_module._path_entry_shadow(entry)
        self.assertEqual(category, "archive-member")

    def test_a_stat_failure_that_is_not_a_missing_path_stays_uninspectable(self):
        directory = self._scratch()
        source = self._source_root()
        entry = str(directory)
        original = os.stat

        def _stat(path, *arguments, **keywords):
            if os.path.normcase(str(path)) == os.path.normcase(entry):
                raise PermissionError(13, "Permission denied", str(path))
            return original(path, *arguments, **keywords)

        with mock.patch.object(os, "stat", side_effect=_stat):
            verdict = runner_module._import_shadowing([entry, source], source)
        # A permission failure is neither a missing path nor an archive subpath:
        # "we could not look" stays uninspectable, and it withholds certainty.
        self.assertFalse(verdict.wins)
        self.assertFalse(verdict.certain)
        self.assertEqual(verdict.shadowing,
                         [{"position": 0, "category": "uninspectable"}])

    def test_a_custom_meta_path_finder_removes_certainty_without_being_called(self):
        calls = []

        class _Finder:
            @staticmethod
            def find_spec(fullname, path=None, target=None):
                calls.append(fullname)
                return None

        source = self._source_root()
        with mock.patch.object(sys, "meta_path", [_Finder(), *sys.meta_path]):
            verdict = runner_module._import_shadowing([source], source)
        # Nothing earlier on the path, so the path verdict is "first" -- but a
        # finder ahead of PathFinder can answer without the path, so absence of
        # shadowing was not established.  It is not executed to find out:
        # calling it would perform the import this report exists to avoid.
        self.assertTrue(verdict.wins)
        self.assertFalse(verdict.certain)
        self.assertEqual(calls, [])
        self.assertEqual(verdict.gaps, [{"position": 0, "category": "meta-path-finder"}])

    def test_a_custom_path_hook_removes_certainty(self):
        def _hook(path):
            raise ImportError("not this hook's business")

        source = self._source_root()
        with mock.patch.object(sys, "path_hooks", [*sys.path_hooks, _hook]):
            verdict = runner_module._import_shadowing([source], source)
        self.assertTrue(verdict.wins)
        self.assertFalse(verdict.certain)
        self.assertIn("path-hook", [gap["category"] for gap in verdict.gaps])

    def test_certainty_is_true_when_no_mechanism_was_missed(self):
        directory = self._scratch()
        source = self._source_root()
        verdict = runner_module._import_shadowing([str(directory), source], source)
        self.assertTrue(verdict.wins)
        if verdict.gaps:      # a plugin in this interpreter installed its own hook
            self.assertFalse(verdict.certain)
            self.skipTest(f"this interpreter installs {len(verdict.gaps)} custom hook(s)")
        self.assertTrue(verdict.certain)

    def test_a_spy_path_hook_is_never_invoked(self):
        directory = self._scratch()
        (directory / "deskmate_formats").mkdir()
        (directory / "deskmate_formats" / "__init__.py").write_text("", encoding="utf-8")
        calls = []

        def _spy(path):
            calls.append(path)
            raise ImportError("this hook refuses every path")

        entry = str(directory)
        sys.path_importer_cache.pop(entry, None)
        self.addCleanup(sys.path_importer_cache.pop, entry, None)
        with mock.patch.object(sys, "path_hooks", [_spy, *sys.path_hooks]), \
                mock.patch.object(importlib.machinery.PathFinder, "find_spec",
                                  side_effect=AssertionError("PathFinder was used")):
            category = runner_module._path_entry_shadow(entry)
        # Resolution builds the standard finder directly.  Going through
        # PathFinder would have run the hook on this path, which is the boundary
        # the report states and this test pins.
        self.assertEqual(category, "package-directory")
        self.assertEqual(calls, [])

    def test_a_spy_cached_finder_is_never_invoked(self):
        directory = self._scratch()
        (directory / "deskmate_formats.py").write_text("", encoding="utf-8")
        calls = []

        class _Spy:
            def find_spec(self, fullname, path=None, target=None):
                calls.append(fullname)
                raise AssertionError("the cached finder must not be consulted")

        entry = str(directory)
        sys.path_importer_cache[entry] = _Spy()
        self.addCleanup(sys.path_importer_cache.pop, entry, None)
        category = runner_module._path_entry_shadow(entry)
        self.assertEqual(category, "module-file")
        self.assertEqual(calls, [])

    def test_a_cached_nonstandard_finder_withholds_certainty(self):
        directory = self._scratch()
        source = self._source_root()
        entry = str(directory)

        class _Finder:
            @staticmethod
            def find_spec(fullname, path=None, target=None):
                return None

        sys.path_importer_cache[entry] = _Finder()
        self.addCleanup(sys.path_importer_cache.pop, entry, None)
        verdict = runner_module._import_shadowing([entry, source], source)
        # Nothing was executed and nothing here can shadow the source, but a real
        # import would consult that finder for that path instead of the entry's
        # contents, so the absence is not proven.
        self.assertTrue(verdict.wins)
        self.assertFalse(verdict.certain)
        self.assertEqual(verdict.gaps, [{"position": 0, "category": "cached-finder"}])


@self_measurement_class
class ReportTests(unittest.TestCase):
    """Report fixtures derived from one real instrumented run.

    The run is built on first use and cached for the class, so an
    uninstrumented run pays for it once.  It is built lazily rather than in
    ``setUpClass`` so that a test which skips for self-measurement never
    reaches it.
    """

    @classmethod
    def _fixture(cls):
        cached = cls.__dict__.get("_fixture_cache")
        if cached is None:
            result = _run([cases.FastCase, cases.SlowCase, cases.FailureCase], trace=True)
            cached = (result, result.as_dict())
            cls._fixture_cache = cached
        return cached

    @property
    def result(self):
        return self._fixture()[0]

    @property
    def payload(self):
        return self._fixture()[1]

    def test_ranking_puts_the_slowest_test_first(self):
        summary = report.summarize(self.payload)
        ranking = summary["ranking"]
        self.assertEqual(ranking[0]["test_id"],
                         "perf_harness_cases.SlowCase.test_deliberate_delay")
        durations = [entry["wall_seconds"] for entry in ranking]
        self.assertEqual(durations, sorted(durations, reverse=True))

    def test_ranking_order_is_pinned_by_fixed_durations(self):
        # The real-run ranking above also exercises aggregation, but its order
        # should not depend on how the host scheduled two sleeps.
        payload = _report([_record("m.C.fast", 0.1), _record("m.C.slow", 5.0),
                           _record("m.C.middle", 2.0)])
        ranking = report.summarize(payload)["ranking"]
        self.assertEqual([entry["test_id"] for entry in ranking],
                         ["m.C.slow", "m.C.middle", "m.C.fast"])
        self.assertAlmostEqual(ranking[0]["share_percent"], 70.42, delta=0.01)

    def test_pareto_and_totals_are_consistent(self):
        summary = report.summarize(self.payload)
        pareto = summary["pareto"]
        self.assertLessEqual(pareto["tests_for_target"], pareto["tests_total"])
        self.assertGreaterEqual(pareto["tests_for_target"], 1)
        totals = summary["totals"]
        self.assertEqual(totals["tests"], 3)
        self.assertEqual(totals["failures"], 1)
        self.assertLessEqual(totals["attributed_wall_seconds"], totals["suite_wall_seconds"] + 0.01)

    def test_modules_aggregate_tests(self):
        summary = report.summarize(self.payload)
        module = next(entry for entry in summary["modules"]
                      if entry["module"] == "perf_harness_cases")
        self.assertEqual(module["tests"], 3)
        self.assertEqual(module["failures"], 1)
        # A single module holds every test, so its share rounds to 100%.
        self.assertAlmostEqual(module["share_percent"], 100.0, delta=1.0)

    def test_markdown_mentions_each_test(self):
        markdown = report.to_markdown(report.summarize(self.payload))
        self.assertIn("test_deliberate_delay", markdown)
        self.assertIn("Host conditions", markdown)
        self.assertIn("Limitations", markdown)
        self.assertIn("Parent-process CPU", markdown)

    def test_duplicate_identity_is_flagged(self):
        payload = _report([_record("m.C.test_one", 1.0), _record("m.C.test_one", 2.0)])
        summary = report.summarize(payload)
        kinds = {issue["kind"] for issue in summary["integrity"]}
        self.assertIn("duplicate-identity", kinds)
        self.assertEqual(summary["totals"]["distinct_tests"], 1)

    def test_discovered_versus_executed_is_reported(self):
        payload = _report([_record("m.C.test_one", 1.0)], discovered=4)
        summary = report.summarize(payload)
        self.assertEqual(summary["totals"]["not_executed"], 3)
        kinds = {issue["kind"] for issue in summary["integrity"]}
        self.assertIn("not-executed", kinds)

    def test_empty_run_is_an_integrity_issue(self):
        summary = report.summarize(_report([]))
        kinds = {issue["kind"] for issue in summary["integrity"]}
        self.assertIn("empty-run", kinds)


class ComparisonTests(unittest.TestCase):
    def test_repeated_iterations_are_matched_by_identity(self):
        before = _report([_record("m.C.test_a", 1.0, iteration=0),
                          _record("m.C.test_a", 2.0, iteration=1)], iterations=2)
        after = _report([_record("m.C.test_a", 0.5, iteration=0),
                         _record("m.C.test_a", 1.0, iteration=1)], iterations=2)
        comparison = report.compare(before, after)
        self.assertTrue(comparison["comparable"])
        self.assertEqual(comparison["workload"]["common"], 2)
        self.assertEqual(sorted(item["iteration"] for item in comparison["per_test"]), [0, 1])
        self.assertEqual(comparison["workload"]["repeats_before"], {"m.C.test_a": 2})

    def test_repeated_identities_are_not_collapsed_to_the_last_one(self):
        before = _report([_record("m.C.test_a", 1.0, iteration=0),
                          _record("m.C.test_a", 9.0, iteration=1)], iterations=2)
        after = _report([_record("m.C.test_a", 0.5, iteration=0),
                         _record("m.C.test_a", 3.0, iteration=1)], iterations=2)
        comparison = report.compare(before, after)
        first = next(item for item in comparison["per_test"] if item["iteration"] == 0)
        self.assertEqual(first["before_seconds"], 1.0)
        self.assertEqual(first["after_seconds"], 0.5)

    def test_missing_iteration_is_not_comparable(self):
        before = _report([_record("m.C.test_a", 1.0, iteration=0),
                          _record("m.C.test_a", 2.0, iteration=1)], iterations=2)
        after = _report([_record("m.C.test_a", 1.0, iteration=0)], iterations=2)
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        self.assertEqual(comparison["workload"]["only_before"], ["m.C.test_a#1"])
        self.assertIn("workload", _warnings(comparison))

    def test_extra_test_is_not_comparable(self):
        before = _report([_record("m.C.test_a", 1.0)])
        after = _report([_record("m.C.test_a", 1.0), _record("m.C.test_b", 1.0)])
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        self.assertEqual(comparison["workload"]["only_after"], ["m.C.test_b#0"])

    def test_repetition_count_change_is_not_comparable(self):
        before = _report([_record("m.C.test_a", 1.0, iteration=0)])
        after = _report([_record("m.C.test_a", 1.0, iteration=0),
                         _record("m.C.test_a", 1.0, iteration=1)], iterations=2)
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        self.assertIn("repetitions", _warnings(comparison))

    def test_outcome_change_is_not_comparable(self):
        before = _report([_record("m.C.test_a", 1.0)])
        after = _report([_record("m.C.test_a", 1.0, outcome="failure")])
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        self.assertIn("outcomes", _warnings(comparison))
        self.assertEqual(len(comparison["outcome_changes"]["new_failures"]), 1)
        self.assertEqual(comparison["outcome_changes"]["resolved"], [])

    def test_newly_resolved_failure_is_also_reported(self):
        before = _report([_record("m.C.test_a", 1.0, outcome="error")])
        after = _report([_record("m.C.test_a", 1.0)])
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        self.assertEqual(len(comparison["outcome_changes"]["resolved"]), 1)

    def test_skip_change_is_not_comparable(self):
        before = _report([_record("m.C.test_a", 1.0, outcome="skipped")])
        after = _report([_record("m.C.test_a", 1.0)])
        self.assertFalse(report.compare(before, after)["comparable"])

    def test_suite_error_difference_is_not_comparable(self):
        before = _report([_record("m.C.test_a", 1.0)])
        after = _report([_record("m.C.test_a", 1.0)],
                        suite_errors=[{"test_id": "setUpClass (m.C)",
                                       "outcome": "error", "message": "synthetic"}])
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        self.assertIn("outcomes", _warnings(comparison))

    def test_interpreter_mismatch_is_not_comparable(self):
        before = _report([_record("m.C.test_a", 1.0)], python=("CPython", "3.13.17"))
        after = _report([_record("m.C.test_a", 1.0)], python=("CPython", "3.14.0"))
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        self.assertIn("interpreter", _warnings(comparison))

    def test_platform_mismatch_is_not_comparable(self):
        before = _report([_record("m.C.test_a", 1.0)], platform_name="Windows-10")
        after = _report([_record("m.C.test_a", 1.0)], platform_name="Linux-6.8")
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        self.assertIn("platform", _warnings(comparison))

    def test_unknown_source_identity_is_not_comparable(self):
        before = _report([_record("m.C.test_a", 1.0)])
        after = _report([_record("m.C.test_a", 1.0)], revision=None)
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        self.assertIn("source", _warnings(comparison))

    def test_imported_package_outside_the_source_is_not_comparable(self):
        before = _report([_record("m.C.test_a", 1.0)])
        after = _report([_record("m.C.test_a", 1.0)], matches_source=False)
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        self.assertIn("package", _warnings(comparison))

    def test_different_trace_settings_are_not_comparable(self):
        before = _report([_record("m.C.test_a", 1.0)], trace=True)
        after = _report([_record("m.C.test_a", 1.0)], trace=False)
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        self.assertIn("instrumentation", _warnings(comparison))

    def test_enabling_progress_diagnostics_is_not_comparable(self):
        before = _report([_record("m.C.test_a", 1.0)], progress=False)
        after = _report([_record("m.C.test_a", 1.0)], progress=True)
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        self.assertIn("progress diagnostics", _warnings(comparison))

    def test_unrecorded_progress_diagnostics_are_unknown_not_equal(self):
        before = _report([_record("m.C.test_a", 1.0)], progress=False)
        after = _report([_record("m.C.test_a", 1.0)])
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        details = _warnings(comparison)
        self.assertIn("instrumentation", details)
        self.assertIn("progress diagnostics", details)

    def test_two_pre_diagnostics_reports_stay_comparable(self):
        # A report without the field came from code that wrote no progress file,
        # so both sides paid nothing for it: the pair remains comparable, and the
        # field's absence is still visible through _run_identity.
        before = _report([_record("m.C.test_a", 1.0)])
        after = _report([_record("m.C.test_a", 1.0)])
        self.assertIsNone(report._run_identity(before)["progress_diagnostics"])
        self.assertIsNone(report._run_identity(after)["progress_diagnostics"])
        comparison = report.compare(before, after)
        self.assertTrue(comparison["comparable"])
        self.assertNotIn("progress diagnostics", _warnings(comparison))

    def test_different_sample_interval_is_not_comparable(self):
        before = _report([_record("m.C.test_a", 1.0)], interval=5.0)
        after = _report([_record("m.C.test_a", 1.0)], interval=60.0)
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        self.assertIn("sample interval", _warnings(comparison))

    def test_schema_mismatch_is_not_comparable(self):
        before = _report([_record("m.C.test_a", 1.0)], schema=1)
        after = _report([_record("m.C.test_a", 1.0)], schema=2)
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        self.assertIn("schema", _warnings(comparison))

    def test_missing_host_cpu_is_not_comparable(self):
        before = _report([_record("m.C.test_a", 1.0)], cpu=None)
        after = _report([_record("m.C.test_a", 1.0)], cpu=None)
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        self.assertIn("not observed", _warnings(comparison))

    def test_missing_memory_is_not_comparable(self):
        before = _report([_record("m.C.test_a", 1.0)])
        after = _report([_record("m.C.test_a", 1.0)], memory=None)
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        self.assertIn("memory was not observed", _warnings(comparison))

    def test_zero_memory_is_not_turned_into_a_ratio(self):
        before = _report([_record("m.C.test_a", 1.0)], memory=0)
        after = _report([_record("m.C.test_a", 1.0)], memory=0)
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        self.assertIn("zero", _warnings(comparison))

    def test_unlike_host_load_is_not_comparable(self):
        before = _report([_record("m.C.test_a", 1.0)], cpu=10.0)
        after = _report([_record("m.C.test_a", 1.0)], cpu=40.0)
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        self.assertIn("CPU", _warnings(comparison))
        self.assertEqual(comparison["delta_label"], "observation")
        self.assertIn("not a speedup claim", report.compare_markdown(comparison))

    def test_qualified_comparison_is_labelled_improvement(self):
        before = _report([_record("m.C.test_a", 4.0)], wall=10.0)
        after = _report([_record("m.C.test_a", 2.0)], wall=6.0)
        comparison = report.compare(before, after)
        self.assertTrue(comparison["comparable"], comparison["warnings"])
        self.assertEqual(comparison["delta_label"], "improvement")
        self.assertEqual(comparison["totals"]["delta_seconds"], -4.0)
        self.assertTrue(comparison["improved"])
        markdown = report.compare_markdown(comparison)
        self.assertIn("Most improved tests", markdown)
        self.assertNotIn("not a speedup claim", markdown)

    def test_qualified_slowdown_is_labelled_regression(self):
        before = _report([_record("m.C.test_a", 2.0)], wall=6.0)
        after = _report([_record("m.C.test_a", 4.0)], wall=10.0)
        comparison = report.compare(before, after)
        self.assertTrue(comparison["comparable"])
        self.assertEqual(comparison["delta_label"], "regression")
        self.assertIn("Most regressed tests", report.compare_markdown(comparison))

    def test_unbound_untracked_source_cannot_be_qualified(self):
        before = _report([_record("m.C.test_a", 1.0)], untracked=None)
        after = _report([_record("m.C.test_a", 1.0)], untracked=None)
        comparison = report.compare(before, after)
        source = [entry for entry in comparison["qualification"]
                  if entry["dimension"] == "source"][0]
        self.assertEqual(source["status"], "unknown")
        self.assertIn("untracked", source["detail"])
        self.assertFalse(comparison["comparable"])
        self.assertEqual(comparison["delta_label"], "observation")

    def test_differing_untracked_content_is_reported_not_hidden(self):
        before = _report([_record("m.C.test_a", 1.0)], untracked="u1")
        after = _report([_record("m.C.test_a", 0.5)], untracked="u2")
        source = [entry for entry in report.compare(before, after)["qualification"]
                  if entry["dimension"] == "source"][0]
        self.assertEqual(source["status"], "matched")
        self.assertIn("different uncommitted changes", source["detail"])

    def test_qualification_names_every_dimension(self):
        comparison = report.compare(_report([_record("m.C.test_a", 1.0)]),
                                    _report([_record("m.C.test_a", 1.0)]))
        dimensions = [entry["dimension"] for entry in comparison["qualification"]]
        self.assertEqual(dimensions, list(report._DIMENSIONS))
        self.assertTrue(all(entry["status"] == "matched"
                            for entry in comparison["qualification"]))

    def test_markdown_lists_workload_differences(self):
        before = _report([_record("m.C.test_a", 1.0), _record("m.C.test_b", 1.0)])
        after = _report([_record("m.C.test_a", 1.0)])
        markdown = report.compare_markdown(report.compare(before, after))
        self.assertIn("Workload differences", markdown)
        self.assertIn("m.C.test_b#0", markdown)

    def test_real_runs_within_one_process_compare_as_observations(self):
        # The same dirty checkout within one process is characterized, but the
        # two runs' wall times are still not a controlled experiment.
        before = _run([cases.SlowCase]).as_dict()
        after = _run([cases.SlowCase]).as_dict()
        comparison = report.compare(before, after)
        self.assertEqual(comparison["workload"]["common"], 1)
        self.assertEqual(comparison["workload"]["only_before"], [])
        self.assertIn("Before/after", report.compare_markdown(comparison))


class SanitizeTests(unittest.TestCase):
    def test_redact_text_scrubs_windows_unc_and_home_paths(self):
        # Built at run time: the repository audit (correctly) rejects a literal
        # host path in tracked source.
        drive = "C:" + os.sep
        # A UNC path is always backslash-delimited, whatever the host's
        # separator is: this is the shape a Windows report actually contains.
        unc = "\\\\" + "server" + "\\" + "share"
        posix_home = "/" + "home/" + "someone/private/notes.md"
        text = (f"failed at {drive}Users{os.sep}someone{os.sep}AppData{os.sep}Local"
                f"{os.sep}Temp{os.sep}tmp123{os.sep}f.json"
                f" and {unc}{os.sep}private{os.sep}evidence.json"
                f" and {posix_home}")
        redacted = sanitize.redact_text(text)
        self.assertNotIn("someone", redacted)
        self.assertNotIn("evidence.json", redacted)
        self.assertNotIn("server", redacted)
        self.assertIn("<path>", redacted)
        self.assertIn("<home>", redacted)

    def test_redact_text_replaces_known_roots(self):
        redacted = sanitize.redact_text("under /srv/deskmate/worktree/report.json now",
                                        roots=("/srv/deskmate/worktree",))
        self.assertNotIn("worktree", redacted)
        self.assertIn("<path>", redacted)

    def test_public_projection_drops_private_fields(self):
        payload = _run([cases.FastCase]).as_dict()
        payload["meta"]["working_directory"] = str(Path.cwd())
        payload["meta"]["command"] = "python " + str(Path.cwd() / "runner.py")
        payload["tests"][0]["message"] = str(Path.cwd() / "private.json")
        projected = sanitize.public_projection(payload)
        serialized = json.dumps(projected)
        self.assertNotIn("working_directory", projected["meta"])
        self.assertNotIn("command", projected["meta"])
        self.assertNotIn(str(Path.cwd()), serialized)
        self.assertNotIn("private.json", serialized)
        self.assertNotIn("python_executable", projected["environment"])
        self.assertIn("python_executable_name", projected["environment"])

    def test_public_projection_keeps_measurements(self):
        payload = _run([cases.SlowCase]).as_dict()
        projected = sanitize.public_projection(payload)
        self.assertEqual(projected["tests"][0]["wall_seconds"],
                         payload["tests"][0]["wall_seconds"])
        self.assertEqual(projected["schema_version"], payload["schema_version"])
        self.assertIn("summary", projected["host"])
        self.assertTrue(projected["meta"]["package"]["origin_recorded"])


class MicrobenchTests(unittest.TestCase):
    def test_bounded_benchmark_reports_statistics(self):
        result = microbench.run_microbenchmarks(iterations=1, names=["thread_start_join"],
                                                sample_interval=60.0)
        self.assertEqual(result["schema_version"], microbench.SCHEMA_VERSION)
        entry = result["benchmarks"][0]
        self.assertEqual(entry["name"], "thread_start_join")
        self.assertEqual(entry["iterations"], 1)
        self.assertGreaterEqual(entry["median_seconds"], 0.0)
        self.assertIn("thread_start_join", microbench.to_markdown(result))

    def test_unknown_benchmark_name_is_rejected(self):
        with self.assertRaises(ValueError):
            microbench.run_microbenchmarks(iterations=1, names=["not-a-benchmark"],
                                           sample_interval=60.0)

    def test_nonpositive_iterations_are_rejected(self):
        for bad in (0, -1):
            with self.assertRaises(ValueError):
                microbench.run_microbenchmarks(iterations=bad, names=["thread_start_join"],
                                               sample_interval=60.0)


class CommandLineTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp(prefix="deskmate-perf-cli-"))
        self.addCleanup(shutil.rmtree, self.directory, True)

    def test_module_entry_point_exists(self):
        self.assertIsNotNone(importlib.util.find_spec("deskmate_formats.perf.__main__"))

    def test_nonpositive_repeat_is_rejected(self):
        with self.assertRaises(SystemExit):
            cli.main(["run", "--profile", "focused", "--test",
                      "perf_harness_cases.FastCase.test_immediate", "--repeat", "0"])

    def test_empty_discovery_is_rejected(self):
        with self.assertRaises(SystemExit) as raised:
            cli.main(["run", "--profile", "portable", "--start", str(self.directory)])
        self.assertIn("no tests were discovered", str(raised.exception))

    def test_progress_file_option_records_the_running_test(self):
        path = self.directory / "progress.json"
        code = cli.main(["run", "--profile", "focused", "--test",
                         "perf_harness_cases.FastCase.test_immediate",
                         "--progress-file", str(path), "--verbosity", "0"])
        self.assertEqual(code, 0)
        recorded = json.loads(path.read_text(encoding="utf-8"))
        # One test ran, so the closing state is written and names the outcome.
        self.assertEqual(recorded["state"], "finished")
        self.assertEqual(recorded["tests_run"], 1)
        self.assertTrue(recorded["successful"])
        self.assertIn("elapsed_seconds", recorded)

    def test_nonpositive_sample_interval_is_rejected(self):
        with self.assertRaises(SystemExit) as raised:
            cli.main(["run", "--profile", "focused", "--test",
                      "perf_harness_cases.FastCase.test_immediate",
                      "--sample-interval", "0"])
        self.assertIn("sample_interval", str(raised.exception))

    def test_unknown_microbench_name_is_rejected(self):
        with self.assertRaises(SystemExit) as raised:
            cli.main(["microbench", "--name", "not-a-benchmark"])
        self.assertIn("unknown benchmark", str(raised.exception))

    def test_nonpositive_microbench_iterations_are_rejected(self):
        with self.assertRaises(SystemExit):
            cli.main(["microbench", "--iterations", "0"])

    def test_merge_keeps_iterations_intact(self):
        first = _run([cases.FastCase])
        second = _run([cases.FastCase])
        self.assertEqual(first.meta["iterations"], 1)
        first_records = list(first.records)
        merged = cli._merge([first, second])
        # The inputs are untouched, so their own iteration data is still true.
        self.assertEqual(first.meta["iterations"], 1)
        self.assertEqual(first.records, first_records)
        self.assertEqual(len(merged.records), 2)
        self.assertEqual([record.iteration for record in merged.records], [0, 1])
        self.assertEqual(merged.meta["iterations"], 2)
        self.assertEqual(len(merged.meta["iteration_outcomes"]), 2)
        # An untraced merge still states its instrumentation rather than
        # omitting the field a reader uses to qualify it.
        # Unmeasured bookkeeping stays unknown, never zero.
        self.assertIsNone(merged.meta["instrumentation"]["hook_bookkeeping_seconds"])
        self.assertEqual(
            merged.meta["instrumentation"]["hook_bookkeeping_unknown_iterations"], 2
        )
        self.assertFalse(merged.meta["instrumentation"]["process_tracing"])
        # Both iterations are current reports that wrote no progress file, so
        # their progress cost is a measured zero, not an unknown.
        self.assertEqual(merged.meta["diagnostics"]["progress_overhead_seconds"], 0.0)
        self.assertEqual(
            merged.meta["diagnostics"]["progress_overhead_unknown_iterations"], 0
        )
        # A merge presents the same progress fields as a single iteration, so a
        # reader does not have to special-case one shape or the other.
        self.assertEqual(set(first.meta["diagnostics"]),
                         set(merged.meta["diagnostics"]))
        self.assertEqual(merged.meta["diagnostics"]["progress_file_iterations"], 0)

    @self_measurement
    def test_merge_keeps_measured_bookkeeping_and_counts_the_unknown(self):
        traced = _run([cases.SpawnCase], trace=True)
        untraced = _run([cases.SpawnCase], trace=False)
        merged = cli._merge([traced, untraced])
        instrumentation = merged.meta["instrumentation"]
        self.assertAlmostEqual(
            instrumentation["hook_bookkeeping_seconds"],
            traced.meta["instrumentation"]["hook_bookkeeping_seconds"],
            places=6,
        )
        self.assertEqual(instrumentation["hook_bookkeeping_unknown_iterations"], 1)
        self.assertTrue(instrumentation["process_tracing"])

    def test_merge_of_nothing_is_rejected(self):
        with self.assertRaises(ValueError):
            cli._merge([])


if __name__ == "__main__":
    unittest.main()
