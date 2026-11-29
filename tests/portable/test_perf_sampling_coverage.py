"""Regressions for the host-sampling coverage criterion (``coverage-v1``).

The criterion is a pure function of a recorded timeline, so most of these tests
drive it with synthetic clocks rather than waiting on a real one: a rule about
"a whole interval was skipped" must be pinned by its inputs, not by whatever the
host happened to do while the test ran.

The preserved-run tests replay the gap profiles of the three measurements
published with PR #251 (``docs/evidence/quiet-host-001-iteration-*.public.json``)
so that the corrected criterion is shown to accept them for the reason it
claims -- full temporal coverage, not a widened tolerance.  The full files are
replayed by the campaign's own evidence script; the histograms below are exact
for this criterion, which reads gaps and endpoints only.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest

from deskmate_formats.perf import cli, completeness, hostload, report
from deskmate_formats.perf import runner as runner_module

INTERVAL = 5.0
#: Per-sample cost measured in the three preserved runs (17.9-21.8 ms).  It is
#: a parameter here so the tests can show what it does and does not excuse.
COST = 0.0218


def timeline_offsets(window, interval=INTERVAL, cost=COST):
    """Offsets of a sampler that ticks every ``interval`` and costs ``cost``.

    This is the shape ``HostTimeline`` produces: an opening sample at zero, one
    sample per completed ``interval + cost`` wait, and a closing sample taken
    one cost before the window ends.
    """
    offsets = [0.0]
    at = 0.0
    while at + interval + cost <= window - cost:
        at += interval + cost
        offsets.append(at)
    offsets.append(window - cost)
    return offsets


def offsets_from_gaps(gaps):
    offsets = [0.0]
    for gap in gaps:
        offsets.append(offsets[-1] + gap)
    return offsets


def assess(offsets, window, **kwargs):
    kwargs.setdefault("interval_seconds", INTERVAL)
    # A coverage claim needs a failure count: ``None`` means "not recorded" and
    # cannot certify that no attempt failed.  Tests that mean "none failed" say
    # so, and the ones about missing metadata pass ``failed=None`` explicitly.
    kwargs.setdefault("failed", 0)
    return completeness.assess_coverage(offsets=offsets, window_seconds=window, **kwargs)


def sampling_part(window, offsets, *, attempts=None, failed=0, error=None,
                  costs=(), resolution=0.0, window_source="measured-monotonic"):
    """One iteration's recorded timeline, as a merge or a reassessment carries it."""
    return {
        "interval": INTERVAL,
        "window_seconds": window,
        "offsets_seconds": list(offsets),
        "attempts": len(offsets) if attempts is None else attempts,
        "failed": failed,
        "error": error,
        "stopped_late": False,
        "sample_costs_seconds": list(costs),
        "resolution_seconds": resolution,
        "window_source": window_source,
    }


class CoverageGeometryTests(unittest.TestCase):
    def test_sampling_cost_does_not_lose_coverage(self):
        # The exact PR #251 iteration 1 window: 276 samples over 1380.056 s.
        window = 1380.055822
        offsets = timeline_offsets(window)
        coverage = assess(offsets, window, attempted=len(offsets), failed=0,
                          sample_costs=[COST] * len(offsets))
        self.assertTrue(coverage.complete, coverage.explain())
        self.assertEqual(coverage.successful, 276)
        self.assertEqual(coverage.missed_observations, 0)
        self.assertAlmostEqual(coverage.effective_cadence_seconds, INTERVAL + COST, places=2)
        self.assertAlmostEqual(coverage.sample_cost_seconds, COST, places=6)
        # The rule that was replaced would have called this run under-covered:
        # it compared the count against int(window / interval) + 2.
        self.assertLess(len(offsets), int(window / INTERVAL) + 2 - 1)

    def test_one_missing_interval_is_detected(self):
        gaps = [INTERVAL + COST] * 20 + [2 * (INTERVAL + COST)] + [INTERVAL + COST] * 20
        coverage = assess(offsets_from_gaps(gaps), sum(gaps))
        self.assertFalse(coverage.complete)
        self.assertEqual(coverage.missed_observations, 1)
        self.assertIn(completeness.MISSED_OBSERVATION, coverage.reasons)
        self.assertLessEqual(coverage.max_gap_seconds, 2 * (INTERVAL + COST))

    def test_a_long_gap_counts_every_missed_instant(self):
        gaps = [INTERVAL + COST] * 10 + [120.0] + [INTERVAL + COST] * 10
        coverage = assess(offsets_from_gaps(gaps), sum(gaps))
        self.assertFalse(coverage.complete)
        # 120 s of a 5 s cadence is 24 intervals, so 23 instants produced nothing.
        self.assertEqual(coverage.missed_observations, 23)

    def test_a_dead_sampler_fails_the_endpoint_not_only_the_count(self):
        coverage = assess([0.0, INTERVAL + COST], 600.0, attempted=2, failed=0)
        self.assertFalse(coverage.complete)
        self.assertIn(completeness.END_UNCOVERED, coverage.reasons)
        # The gap between the two samples is ordinary; what is unobserved is
        # everything after the last one, which the endpoint rule must catch.
        self.assertGreater(coverage.end_gap_seconds, 500.0)
        self.assertEqual(coverage.missed_observations, 0)

    def test_a_lost_opening_sample_fails_the_start_endpoint(self):
        offsets = timeline_offsets(600.0)[1:]
        coverage = assess(offsets, 600.0)
        self.assertFalse(coverage.complete)
        self.assertIn(completeness.START_UNCOVERED, coverage.reasons)

    def test_failed_attempts_are_not_covered_by_successful_neighbours(self):
        window = 600.0
        offsets = timeline_offsets(window)
        coverage = assess(offsets, window, attempted=len(offsets) + 3, failed=3,
                          error="OSError")
        self.assertFalse(coverage.complete)
        self.assertEqual(coverage.reasons, (completeness.SAMPLE_FAILURES,))
        self.assertEqual(coverage.attempted, len(offsets) + 3)

    def test_a_late_stop_is_reported_even_with_perfect_geometry(self):
        window = 600.0
        coverage = assess(timeline_offsets(window), window, stop_timeout=True)
        self.assertFalse(coverage.complete)
        self.assertEqual(coverage.reasons, (completeness.STOPPED_LATE,))

    def test_a_clock_that_goes_backwards_is_refused(self):
        coverage = assess([0.0, 100.0, 50.0], 200.0)
        self.assertFalse(coverage.complete)
        self.assertIn(completeness.CLOCK_REVERSED, coverage.reasons)
        self.assertIsNone(coverage.span_seconds)

    def test_a_window_shorter_than_the_samples_is_refused(self):
        offsets = timeline_offsets(600.0)
        coverage = assess(offsets, 300.0)
        self.assertFalse(coverage.complete)
        self.assertIn(completeness.WINDOW_INCONSISTENT, coverage.reasons)

    def test_an_empty_timeline_has_no_coverage(self):
        coverage = assess([], 600.0)
        self.assertFalse(coverage.complete)
        self.assertIn(completeness.TOO_FEW_SAMPLES, coverage.reasons)


class CadenceVersusCoverageTests(unittest.TestCase):
    def test_timer_granularity_is_not_a_missing_observation(self):
        # A Windows timer rounds a 5 s wait up by about 15.6 ms.
        gaps = [INTERVAL + 0.0156] * 60
        coverage = assess(offsets_from_gaps(gaps), sum(gaps), resolution_seconds=0.0)
        self.assertTrue(coverage.complete, coverage.explain())
        self.assertEqual(coverage.missed_observations, 0)

    def test_scheduler_delay_below_one_interval_is_tolerated(self):
        # Preserved iteration 3 contains one 8 s gap on a 5 s interval: a sample
        # arrived late under load, which is a cadence effect, not missing data.
        gaps = [INTERVAL + COST] * 100
        gaps[50] = 8.0
        coverage = assess(offsets_from_gaps(gaps), sum(gaps))
        self.assertTrue(coverage.complete, coverage.explain())
        self.assertEqual(coverage.max_gap_seconds, 8.0)
        self.assertGreater(coverage.cadence_drift_seconds, 0)

    def test_a_uniformly_slower_sampler_is_not_called_missing(self):
        # Every gap is under two intervals, so nothing was skipped; the achieved
        # cadence is reported so a reader can see the observer was coarser.
        gaps = [INTERVAL * 1.4] * 50
        coverage = assess(offsets_from_gaps(gaps), sum(gaps))
        self.assertTrue(coverage.complete, coverage.explain())
        self.assertAlmostEqual(coverage.effective_cadence_seconds, INTERVAL * 1.4, places=6)
        self.assertAlmostEqual(coverage.cadence_drift_seconds, INTERVAL * 0.4, places=6)

    def test_two_interval_cadence_is_detected_as_missing(self):
        # A sampler ticking at twice its configured interval skips every other
        # instant even though its own gaps look uniform.
        gaps = [2 * INTERVAL] * 40
        coverage = assess(offsets_from_gaps(gaps), sum(gaps))
        self.assertFalse(coverage.complete)
        self.assertEqual(coverage.missed_observations, 40)

    def test_a_short_run_is_covered_by_its_two_endpoints(self):
        coverage = assess([0.0, 0.1], 0.12)
        self.assertTrue(coverage.complete, coverage.explain())
        self.assertEqual(coverage.missed_observations, 0)


class TimestampResolutionTests(unittest.TestCase):
    def test_a_resolution_as_coarse_as_the_interval_is_insufficient(self):
        window = 600.0
        coverage = assess(timeline_offsets(window), window, resolution_seconds=INTERVAL)
        self.assertFalse(coverage.complete)
        self.assertIn(completeness.RESOLUTION_INSUFFICIENT, coverage.reasons)

    def test_uncertainty_can_only_make_the_criterion_stricter(self):
        # Truncated second-resolution stamps make a true gap look up to a second
        # shorter.  A 10.04 s gap recorded as 9 s must still fail, because the
        # resolution is added before the comparison rather than subtracted.
        gaps = [INTERVAL] * 40
        gaps[20] = 9.0
        coverage = assess(offsets_from_gaps(gaps), sum(gaps),
                          resolution_seconds=completeness.LEGACY_UTC_RESOLUTION_SECONDS)
        self.assertFalse(coverage.complete)
        self.assertGreaterEqual(coverage.missed_observations, 1)

    def test_legacy_granularity_alone_does_not_fail_a_full_run(self):
        gaps = [INTERVAL] * 40 + [6.0, 7.0, 8.0] + [INTERVAL] * 40
        coverage = assess(offsets_from_gaps(gaps), sum(gaps),
                          resolution_seconds=completeness.LEGACY_UTC_RESOLUTION_SECONDS)
        self.assertTrue(coverage.complete, coverage.explain())


class PreservedRunReassessmentTests(unittest.TestCase):
    """The three PR #251 projections, re-judged without editing them."""

    #: (suite wall seconds, sample count, exact gap histogram) read from
    #: ``docs/evidence/quiet-host-001-iteration-<n>.public.json``.
    PRESERVED = {
        "quiet-baseline-iter1": (1380.055822, 276, {5.0: 269, 6.0: 6}, False),
        "quiet-baseline-iter2": (1399.865962, 280, {4.0: 1, 5.0: 273, 6.0: 4, 7.0: 1}, True),
        "quiet-baseline-iter3": (1421.484254, 284, {3.0: 1, 5.0: 276, 6.0: 5, 8.0: 1}, False),
    }

    def _offsets(self, histogram):
        gaps = sorted(gap for gap, count in histogram.items() for _ in range(count))
        return offsets_from_gaps(gaps)

    def test_every_preserved_run_covers_its_own_window(self):
        for label, (window, samples, histogram, _old_verdict) in self.PRESERVED.items():
            with self.subTest(label=label):
                offsets = self._offsets(histogram)
                self.assertEqual(len(offsets), samples)
                coverage = assess(
                    offsets, window,
                    resolution_seconds=completeness.LEGACY_UTC_RESOLUTION_SECONDS,
                    attempted=None, failed=0,
                )
                self.assertTrue(coverage.complete, coverage.explain())
                self.assertEqual(coverage.missed_observations, 0)
                self.assertLess(coverage.effective_cadence_seconds, INTERVAL + 0.05)

    def test_the_replaced_rule_rejected_two_of_the_three(self):
        # This is the discrepancy the criterion corrects: the same records, read
        # by ``len(samples) >= int(wall / interval) + 1``.
        verdicts = {}
        for label, (window, samples, _histogram, old) in self.PRESERVED.items():
            verdicts[label] = samples >= int(window / INTERVAL) + 1
            self.assertEqual(verdicts[label], old, label)
        self.assertEqual(sorted(verdicts.values()), [False, False, True])

    def test_reassessing_a_report_without_offsets_uses_its_utc_stamps(self):
        window = 600.0
        stamps = ["2026-01-01T00:00:00Z"]
        seconds = 0
        for _ in range(120):
            seconds += 5
            if seconds > window:
                break
            stamps.append("2026-01-01T00:%02d:%02dZ" % divmod(seconds, 60))
        payload = {
            "schema_version": 2,
            "meta": {"started_utc": "2026-01-01T00:00:00Z", "finished_utc": "2026-01-01T00:10:00Z",
                     "wall_seconds": window, "label": "legacy"},
            "host": {
                "sampling": {"interval": INTERVAL, "samples": len(stamps), "complete": False,
                             "error": None, "failures": 0},
                "samples": [{"at_utc": stamp} for stamp in stamps],
            },
        }
        before = copy.deepcopy(payload)
        result = completeness.reassess_report(payload)
        self.assertEqual(result["reassessment_source"], "utc-seconds")
        self.assertIsNone(result["coverage"]["attempted"])
        self.assertTrue(result["coverage"]["complete"], result["coverage"]["explanation"])
        self.assertTrue(result["limitations"])
        # Reassessment reads; it never rewrites the record it judges.
        self.assertEqual(payload, before)

    def test_a_window_inferred_from_samples_cannot_certify_endpoints(self):
        # Without a recorded start time the window is made of the samples
        # themselves, so the endpoint rules pass by construction.  The record
        # still says the interior was covered, but not that the run's own edges
        # were observed -- and a qualification verdict must not claim more.
        stamps = ["2026-01-01T00:%02d:%02dZ" % divmod(5 * index, 60)
                  for index in range(20)]
        payload = {
            "schema_version": 2,
            "meta": {"label": "no-start", "wall_seconds": None},
            "host": {"sampling": {"interval": INTERVAL, "samples": len(stamps),
                                  "complete": True, "error": None, "failures": 0},
                     "samples": [{"at_utc": stamp} for stamp in stamps]},
        }
        result = completeness.reassess_report(payload)
        self.assertEqual(result["reassessment_source"], "utc-seconds")
        self.assertEqual(result["coverage"]["window_source"], "samples-only")
        self.assertFalse(result["coverage"]["complete"])
        self.assertIn(completeness.WINDOW_ENDPOINTS_UNVERIFIABLE,
                      result["coverage"]["reasons"])
        self.assertEqual(result["coverage"]["missed_observations"], 0)
        self.assertTrue(any("endpoints" in text for text in result["limitations"]))

    def test_an_unrecorded_failure_count_cannot_certify_coverage(self):
        window = 600.0
        stamps, seconds = ["2026-01-01T00:00:00Z"], 0
        while seconds < window:
            seconds += 5
            stamps.append("2026-01-01T00:%02d:%02dZ" % divmod(seconds, 60))
        payload = {
            "schema_version": 2,
            "meta": {"label": "no-failure-count",
                     "started_utc": "2026-01-01T00:00:00Z",
                     "wall_seconds": window},
            "host": {"sampling": {"interval": INTERVAL, "samples": len(stamps),
                                  "complete": True, "error": None},
                     "samples": [{"at_utc": stamp} for stamp in stamps]},
        }
        result = completeness.reassess_report(payload)
        self.assertFalse(result["coverage"]["complete"])
        self.assertIn(completeness.SAMPLE_FAILURES_UNRECORDED,
                      result["coverage"]["reasons"])
        self.assertIsNone(result["coverage"]["failed"])

    def test_the_legacy_endpoint_bound_is_applied_conservatively(self):
        # Truncated stamps can make the closing gap look longer than it was, so
        # a recorded 6.5 s tail is refused even though the true tail may be
        # within one interval.  The uncertainty is never used as slack.
        offsets = offsets_from_gaps([INTERVAL] * 40)
        coverage = assess(offsets, sum([INTERVAL] * 40) + 6.5,
                          resolution_seconds=completeness.LEGACY_UTC_RESOLUTION_SECONDS)
        self.assertFalse(coverage.complete)
        self.assertEqual(coverage.reasons, (completeness.END_UNCOVERED,))

    def test_reassessing_a_monotonic_record_reproduces_the_run_time_verdict(self):
        window = 600.0
        offsets = timeline_offsets(window)
        state = {"interval": INTERVAL, "attempts": len(offsets), "failed": 0,
                 "window_seconds": window, "offsets_seconds": offsets,
                 "sample_costs_seconds": [COST] * len(offsets),
                 "resolution_seconds": 0.0, "window_source": "measured-monotonic"}
        coverage = runner_module._coverage_of(state, INTERVAL)
        payload = {
            "schema_version": 3,
            "meta": {"label": "synthetic"},
            "host": {"sampling": {"criterion": completeness.CRITERION,
                                  "interval": INTERVAL,
                                  "complete": coverage.complete,
                                  "coverage": coverage.as_dict(),
                                  "observations": dict(state, stopped_late=False, error=None)},
                     "samples": [{"at_utc": "2026-01-01T00:00:00Z"}] * len(offsets)},
        }
        before = copy.deepcopy(payload)
        result = completeness.reassess_report(payload)
        self.assertEqual(result["reassessment_source"], "recorded-monotonic")
        self.assertEqual(result["coverage"], coverage.as_dict())
        self.assertEqual(payload, before)
        self.assertFalse(result["limitations"])


class _CountedSampler:
    """Deterministic sampler: counts calls and can fail on a schedule."""

    def __init__(self, *, fail_every=0):
        self.calls = 0
        self.fail_every = fail_every

    def sample(self):
        self.calls += 1
        if self.fail_every and self.calls % self.fail_every == 0:
            raise RuntimeError("synthetic sampler failure")
        return hostload.HostSample(at_utc="2026-01-01T00:00:00Z")


class _GatedSampler:
    """Blocks in the second sample until the test releases it.

    Waiting on an event the test controls makes "the sampler was still working
    when the timeline closed" a fact rather than a race against a sleep.
    """

    def __init__(self, gate):
        self.calls = 0
        self.gate = gate
        self.blocked = threading.Event()

    def sample(self):
        self.calls += 1
        if self.calls == 2:
            self.blocked.set()
            self.gate.wait(timeout=5.0)
        return hostload.HostSample(at_utc="2026-01-01T00:00:00Z")


class _FakeClock:
    """A monotonic clock the test advances, so no interval is waited for."""

    def __init__(self, step=0.001):
        self.now = 0.0
        self.step = step

    def __call__(self):
        self.now += self.step
        return self.now


def _drive(interval, planned, *, sampler=None, step=0.001, join_timeout=None):
    """Run a timeline for a fixed number of scheduled intervals.

    ``wait`` advances the fake clock by exactly one interval and reports "not
    stopped" until the plan is used up, so the recorded offsets and the window
    are exact and the test never sleeps for a sampling interval.
    """
    clock = _FakeClock(step)
    state = {"served": 0, "planned": planned}

    def wait(_stop, timeout):
        if state["served"] >= state["planned"]:
            return True
        state["served"] += 1
        clock.now += timeout
        return False

    timeline = hostload.HostTimeline(interval=interval, sampler=sampler or _CountedSampler(),
                                     clock=clock, wait=wait, join_timeout=join_timeout)
    with timeline:
        while state["served"] < planned:  # bounded: the worker is not sleeping
            time.sleep(0.001)
    return timeline


class TimelineAccountingTests(unittest.TestCase):
    def test_attempts_costs_and_offsets_describe_one_timeline(self):
        sampler = _CountedSampler()
        timeline = _drive(INTERVAL, 8, sampler=sampler)
        state = timeline.sampling_state()
        self.assertEqual(state["attempts"], sampler.calls)
        self.assertEqual(state["attempts"], 8 + 2)  # opening sample, 8 waits, closing sample
        self.assertEqual(state["failed"], 0)
        self.assertEqual(len(state["offsets_seconds"]), len(timeline.samples))
        self.assertEqual(len(state["sample_costs_seconds"]), len(timeline.samples))
        self.assertEqual(state["offsets_seconds"], sorted(state["offsets_seconds"]))
        self.assertGreaterEqual(state["window_seconds"], state["offsets_seconds"][-1])
        self.assertFalse(state["stopped_late"])
        # Every gap is the interval plus the two clock reads a sample costs.
        offsets = state["offsets_seconds"]
        gaps = [b - a for a, b in zip(offsets, offsets[1:])]
        # The closing sample is taken immediately at the end of the window, not
        # one interval later, so only the interior gaps follow the cadence.
        for gap in gaps[:-1]:
            self.assertAlmostEqual(gap, INTERVAL + 2 * 0.001, places=6)
        self.assertLess(gaps[-1], INTERVAL)
        coverage = runner_module._coverage_of(state, INTERVAL)
        self.assertTrue(coverage.complete, coverage.explain())
        self.assertEqual(coverage.missed_observations, 0)

    def test_failed_samples_are_counted_not_silently_dropped(self):
        sampler = _CountedSampler(fail_every=2)
        timeline = _drive(INTERVAL, 8, sampler=sampler)
        state = timeline.sampling_state()
        self.assertGreater(state["failed"], 0)
        self.assertEqual(state["error"], "RuntimeError")
        self.assertEqual(state["attempts"], sampler.calls)
        self.assertEqual(len(state["offsets_seconds"]) + state["failed"], state["attempts"])
        coverage = runner_module._coverage_of(state, INTERVAL)
        self.assertFalse(coverage.complete)
        self.assertIn(completeness.SAMPLE_FAILURES, coverage.reasons)

    def test_a_thread_that_outlives_its_join_budget_is_recorded(self):
        # A sampler still working when the join budget expires leaves the run's
        # tail unobserved; the timeline must record that instead of assuming the
        # closing sample settled it.  ``Thread.join(0)`` waits forever in
        # CPython, so the budget is a small positive number here.
        gate = threading.Event()
        sampler = _GatedSampler(gate)
        timeline = hostload.HostTimeline(interval=0.01, sampler=sampler,
                                         join_timeout=0.001)
        with timeline:
            self.assertTrue(sampler.blocked.wait(timeout=5.0))
        self.assertTrue(timeline.stopped_late)
        # The closing sample was taken while another was in flight, so the state
        # is read only after the worker has stopped appending.
        gate.set()
        timeline._thread.join(timeout=5.0)
        state = timeline.sampling_state()
        self.assertTrue(state["stopped_late"])
        self.assertEqual(state["attempts"], sampler.calls)
        coverage = runner_module._coverage_of(state, 0.01)
        self.assertFalse(coverage.complete)
        self.assertIn(completeness.STOPPED_LATE, coverage.reasons)

    def test_state_is_repeatable_and_serialisable(self):
        timeline = _drive(INTERVAL, 4)
        first = timeline.sampling_state()
        second = timeline.sampling_state()
        self.assertEqual(first, second)
        json.dumps(first)  # a report must be serialisable without a custom encoder
        self.assertNotIn("samples", first)


def _minimal_report(*, sampling, schema=3, wall=600.0):
    return {
        "schema_version": schema,
        "meta": {"profile": "portable", "label": "synthetic",
                 "started_utc": "2026-01-01T00:00:00Z",
                 "finished_utc": "2026-01-01T00:10:00Z",
                 "wall_seconds": wall, "tests": 1, "outcomes": {"success": 1},
                 "discovered_tests": 1, "executed_tests": 1,
                 "source": {"revision": "a" * 40, "complete": True, "state": "stable"},
                 "source_changed": False,
                 "package": {"name": "deskmate_formats", "origin": "<path>",
                             "matches_source": True}},
        "environment": {"python_implementation": "CPython", "python_version": "3.13.17",
                        "platform": "synthetic", "cpu_count": 6},
        "host": {"summary": {"samples": 120,
                             "cpu_total_percent": {"mean": 10.0, "median": 10.0,
                                                   "max": 12.0, "min": 8.0},
                             "memory_available_bytes": {"mean": 3_000_000_000,
                                                       "min": 2_900_000_000}},
                 "sampling": sampling, "samples": []},
        "tests": [{"test_id": "m.Case.test_a", "module": "m", "case": "Case",
                   "name": "test_a", "outcome": "success", "message": "",
                   "wall_seconds": 1.0, "cpu_seconds": 0.5, "iteration": 0}],
        "suite_errors": [],
    }


class ReportIntegrationTests(unittest.TestCase):
    def _incomplete_sampling(self):
        window = 600.0
        gaps = [INTERVAL] * 40 + [120.0] + [INTERVAL] * 40
        offsets = offsets_from_gaps(gaps)
        coverage = assess(offsets, sum(gaps), attempted=len(offsets), failed=0)
        return {"interval": INTERVAL, "criterion": completeness.CRITERION,
                "attempts": len(offsets), "samples": len(offsets), "failures": 0,
                "complete": coverage.complete, "error": None,
                "coverage": coverage.as_dict(),
                "observations": {"window_seconds": sum(gaps),
                                 "offsets_seconds": offsets,
                                 "resolution_seconds": 0.0,
                                 "window_source": "measured-monotonic",
                                 "attempts": len(offsets), "failed": 0,
                                 "stopped_late": False, "error": None}}, window

    def test_integrity_names_the_missing_observations(self):
        sampling, _ = self._incomplete_sampling()
        issues = report.summarize(_minimal_report(sampling=sampling))["integrity"]
        kinds = [issue["kind"] for issue in issues]
        self.assertIn("host-sampling-incomplete", kinds)
        detail = next(issue["detail"] for issue in issues
                      if issue["kind"] == "host-sampling-incomplete")
        self.assertIn("scheduled sampling instant", detail)
        self.assertIn("samples from", detail)

    def test_a_complete_run_is_not_flagged(self):
        window = 600.0
        offsets = timeline_offsets(window)
        coverage = assess(offsets, window, attempted=len(offsets), failed=0)
        sampling = {"interval": INTERVAL, "criterion": completeness.CRITERION,
                    "attempts": len(offsets), "samples": len(offsets), "failures": 0,
                    "complete": coverage.complete, "error": None,
                    "coverage": coverage.as_dict(),
                    "observations": {"window_seconds": window,
                                     "offsets_seconds": offsets,
                                     "resolution_seconds": 0.0,
                                     "window_source": "measured-monotonic",
                                     "attempts": len(offsets), "failed": 0,
                                     "stopped_late": False, "error": None}}
        issues = report.summarize(_minimal_report(sampling=sampling))["integrity"]
        self.assertNotIn("host-sampling-incomplete", [issue["kind"] for issue in issues])

    def test_a_legacy_false_verdict_keeps_its_original_wording(self):
        sampling = {"interval": INTERVAL, "samples": 20, "expected_at_least": 25,
                    "complete": False, "error": None, "failures": 0}
        issues = report.summarize(_minimal_report(sampling=sampling, schema=2))["integrity"]
        detail = next(issue["detail"] for issue in issues
                      if issue["kind"] == "host-sampling-incomplete")
        self.assertIn("less than its sampling interval implies", detail)

    def test_comparison_stays_unqualified_and_explains_why(self):
        sampling, _ = self._incomplete_sampling()
        before = _minimal_report(sampling=sampling)
        after = _minimal_report(sampling=dict(sampling, complete=True, coverage=None))
        comparison = report.compare(before, after)
        self.assertFalse(comparison["comparable"])
        host = next(entry for entry in comparison["qualification"]
                    if entry["dimension"] == "host")
        self.assertEqual(host["status"], "unknown")
        self.assertIn("scheduled sampling instant", host["detail"])


class _TinyCase(unittest.TestCase):
    """One real test, deliberately not named ``test_*`` so discovery skips it."""

    def check_work(self):
        self.assertTrue(True)


def _tiny_suite():
    return unittest.TestSuite([_TinyCase("check_work")])


def _run_tiny():
    import io

    return runner_module.run_suite(_tiny_suite(), label="merge", profile="tiny",
                                   trace_processes=False, trace_git_commands=False,
                                   sample_interval=0.05, verbosity=0,
                                   stream=io.StringIO())


class MergedIterationTests(unittest.TestCase):
    def test_a_merge_keeps_each_iteration_timeline(self):
        first, second = _run_tiny(), _run_tiny()
        merged = cli._merge([first, second])
        payload = merged.as_dict()
        sampling = payload["host"]["sampling"]
        observations = sampling["observations"]
        windows = [first.meta["host_sampling"]["window_seconds"],
                   second.meta["host_sampling"]["window_seconds"]]
        self.assertAlmostEqual(observations["window_seconds"], sum(windows), places=6)
        self.assertEqual(observations["attempts"],
                         first.meta["host_sampling"]["attempts"]
                         + second.meta["host_sampling"]["attempts"])
        # No single offset axis exists across the join, and none is invented.
        self.assertEqual(observations["offsets_seconds"], [])
        self.assertEqual(len(observations["iterations"]), 2)
        for index, part in enumerate(observations["iterations"]):
            self.assertEqual(part["index"], index)
            self.assertEqual(part["offsets_seconds"],
                             sorted(part["offsets_seconds"]))
            self.assertIsNotNone(part["window_seconds"])
        self.assertEqual(payload["schema_version"], runner_module.SCHEMA_VERSION)
        self.assertEqual(sampling["criterion"], completeness.CRITERION)
        self.assertTrue(sampling["complete"], sampling["coverage"]["explanation"])
        self.assertEqual(len(sampling["coverage"]["iterations"]), 2)

    def test_an_uncovered_iteration_is_not_repaired_by_a_complete_one(self):
        uncovered = sampling_part(6.1, [0.0, 0.1], costs=[0.006, 6.0])
        complete = sampling_part(1.2, [0.0, 0.1, 1.1], costs=[0.01] * 3)
        merged = cli._merge_sampling([uncovered, complete])
        self.assertEqual(len(merged["iterations"]), 2)
        self.assertEqual(merged["offsets_seconds"], [])
        self.assertAlmostEqual(merged["window_seconds"], 7.3)
        coverage = runner_module._coverage_of(merged, INTERVAL)
        self.assertFalse(coverage.complete)
        self.assertIn(completeness.END_UNCOVERED, coverage.reasons)
        self.assertFalse(coverage.iterations[0]["complete"])
        self.assertTrue(coverage.iterations[1]["complete"])
        # Merging reads its inputs; it must not annotate or edit them.
        self.assertEqual(uncovered["offsets_seconds"], [0.0, 0.1])
        self.assertNotIn("index", uncovered)

    def test_a_merged_report_is_reassessed_per_iteration(self):
        uncovered = sampling_part(6.1, [0.0, 0.1], costs=[0.006, 6.0])
        complete = sampling_part(1.2, [0.0, 0.1, 1.1], costs=[0.01] * 3)
        sampling = {
            "interval": INTERVAL, "criterion": completeness.CRITERION,
            "attempts": 5, "samples": 5, "failures": 0,
            # Deliberately wrong: a reassessment must derive the verdict, not
            # trust the boolean it is re-judging.
            "complete": True, "error": None,
            "coverage": {"complete": True, "reasons": []},
            "observations": {
                "window_seconds": 7.3, "attempts": 5, "failed": 0,
                "stopped_late": False, "error": None,
                "resolution_seconds": 0.0, "window_source": "measured-monotonic",
                "offsets_seconds": [],
                "iterations": [uncovered, complete],
            },
        }
        result = completeness.reassess_report(_minimal_report(sampling=sampling))
        self.assertEqual(result["reassessment_source"], "recorded-monotonic-iterations")
        self.assertFalse(result["coverage"]["complete"])
        self.assertIn(completeness.END_UNCOVERED, result["coverage"]["reasons"])
        self.assertIn("iteration 1", result["coverage"]["explanation"])
        self.assertTrue(any("iteration boundary" in text
                            for text in result["limitations"]))

    def test_an_iteration_without_a_window_makes_the_merge_unknown(self):
        first = _run_tiny()
        second = _run_tiny()
        second.meta = dict(second.meta)
        second.meta["host_sampling"] = dict(second.meta["host_sampling"],
                                            window_seconds=None)
        payload = cli._merge([first, second]).as_dict()
        sampling = payload["host"]["sampling"]
        self.assertIsNone(sampling["observations"]["window_seconds"])
        self.assertFalse(sampling["complete"])


class IterationCompositionTests(unittest.TestCase):
    """A merged repetition is judged per iteration, not as one joined stream.

    The finding these pin: concatenating the offsets made an iteration's
    uncovered tail look like a short interior gap, so a repeated run could pass
    host qualification that one of its iterations failed.
    """

    #: The reported example: a 5 s interval, two samples 0.1 s apart, and a
    #: 6.1 s window (the closing sample took six seconds), followed by a
    #: complete short iteration.
    UNCOVERED_TAIL = sampling_part(6.1, [0.0, 0.1], costs=[0.006, 6.0])
    COMPLETE_SHORT = sampling_part(1.2, [0.0, 0.1, 1.1], costs=[0.01] * 3)

    def test_an_uncovered_tail_is_not_absorbed_by_the_next_iteration(self):
        parts = [self.UNCOVERED_TAIL, self.COMPLETE_SHORT]
        # What the merge used to do: shift the second iteration onto the first's
        # window and judge the concatenation.  The 6 s tail becomes a 6 s
        # interior gap, under the 10 s two-interval threshold.
        flattened = [0.0, 0.1, 6.1, 6.2, 7.2]
        joined = completeness.assess_coverage(interval_seconds=INTERVAL,
                                              offsets=flattened, window_seconds=7.3,
                                              failed=0)
        self.assertTrue(joined.complete, "the joined reading is the defect this pins")
        composed = completeness.assess_iterations(parts)
        self.assertFalse(composed.complete)
        self.assertIn(completeness.END_UNCOVERED, composed.reasons)
        self.assertEqual(composed.missed_observations, 0)
        self.assertEqual(len(composed.iterations), 2)
        self.assertFalse(composed.iterations[0]["complete"])
        self.assertTrue(composed.iterations[1]["complete"])
        self.assertIn("iteration 1 (6.1 s window)", composed.explain())

    def test_an_uncovered_start_in_one_iteration_survives_composition(self):
        late = sampling_part(8.0, [5.5, 5.6, 7.9])
        composed = completeness.assess_iterations([self.COMPLETE_SHORT, late])
        self.assertFalse(composed.complete)
        self.assertIn(completeness.START_UNCOVERED, composed.reasons)
        self.assertTrue(composed.iterations[0]["complete"])
        self.assertIn(completeness.START_UNCOVERED, composed.iterations[1]["reasons"])

    def test_failed_attempts_in_one_iteration_survive_composition(self):
        failing = sampling_part(1.2, [0.0, 0.1, 1.1], attempts=4, failed=1,
                                error="OSError")
        composed = completeness.assess_iterations([self.COMPLETE_SHORT, failing])
        self.assertFalse(composed.complete)
        self.assertIn(completeness.SAMPLE_FAILURES, composed.reasons)
        self.assertTrue(composed.iterations[0]["complete"])
        self.assertFalse(composed.iterations[1]["complete"])

    def test_a_single_sample_iteration_survives_composition(self):
        thin = sampling_part(1.2, [0.0])
        composed = completeness.assess_iterations([thin, self.COMPLETE_SHORT])
        self.assertFalse(composed.complete)
        self.assertIn(completeness.TOO_FEW_SAMPLES, composed.reasons)
        self.assertTrue(composed.iterations[1]["complete"])

    def test_complete_iterations_compose_to_complete(self):
        parts = [dict(self.COMPLETE_SHORT) for _ in range(3)]
        composed = completeness.assess_iterations(parts)
        self.assertTrue(composed.complete, composed.explain())
        self.assertEqual(composed.successful, 9)
        self.assertAlmostEqual(composed.window_seconds, 3.6)
        self.assertEqual(composed.missed_observations, 0)
        self.assertEqual(len(composed.iterations), 3)
        # The join is not sampled time: no gap is measured across it.
        self.assertAlmostEqual(composed.max_gap_seconds, 1.0, places=6)

    def test_a_missing_window_in_one_iteration_cannot_be_summed(self):
        unknown = sampling_part(None, [0.0, 0.1])
        composed = completeness.assess_iterations([unknown, self.COMPLETE_SHORT])
        self.assertFalse(composed.complete)
        self.assertIsNone(composed.window_seconds)
        self.assertIn(completeness.WINDOW_UNKNOWN, composed.reasons)

    def test_mixed_intervals_are_refused(self):
        other = sampling_part(1.2, [0.0, 0.5, 1.0])
        other["interval"] = 1.0
        composed = completeness.assess_iterations([self.COMPLETE_SHORT, other])
        self.assertFalse(composed.complete)
        self.assertIn(completeness.INTERVAL_INCONSISTENT, composed.reasons)


class CoverageCommandTests(unittest.TestCase):
    def test_the_command_reassesses_without_modifying_its_input(self):
        window = 600.0
        stamps, seconds = ["2026-01-01T00:00:00Z"], 0
        for _ in range(200):
            seconds += 5
            if seconds > window:
                break
            stamps.append("2026-01-01T00:%02d:%02dZ" % divmod(seconds, 60))
        payload = {
            "schema_version": 2,
            "meta": {"label": "preserved", "started_utc": "2026-01-01T00:00:00Z",
                     "finished_utc": "2026-01-01T00:10:00Z", "wall_seconds": window},
            "host": {"sampling": {"interval": INTERVAL, "samples": len(stamps),
                                  "complete": True, "error": None, "failures": 0},
                     "samples": [{"at_utc": stamp} for stamp in stamps]},
        }
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "run.json"
            source.write_text(json.dumps(payload), encoding="utf-8")
            original = source.read_bytes()
            out = Path(directory) / "coverage.json"
            code = cli.main(["coverage", str(source), "--json-out", str(out)])
            self.assertEqual(code, 0)
            self.assertEqual(source.read_bytes(), original)
            result = json.loads(out.read_text(encoding="utf-8"))
        self.assertTrue(result["complete"])
        self.assertEqual(result["criterion"], completeness.CRITERION)
        self.assertNotIn(str(directory), json.dumps(result))
        self.assertTrue(result["reports"][0]["coverage"]["complete"])


if __name__ == "__main__":
    unittest.main()
