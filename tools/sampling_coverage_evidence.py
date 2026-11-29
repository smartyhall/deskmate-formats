#!/usr/bin/env python3
"""Regenerate the sampling-coverage evidence for reliability campaign 002.

The campaign answers one question -- whether the harness's host timeline covered
the runs it measured -- and its evidence has to be checkable without a full
suite.  This tool therefore does two bounded things and nothing else:

1. it replays the three preserved PR #251 projections through the current
   criterion, recording each input's SHA-256 before and after so a reader can
   see the records were not edited;
2. it drives real ``HostTimeline`` threads on a controlled clock, and hands the
   criterion stated offset sequences whose right answer is known in advance, so
   the rule's behaviour is demonstrated rather than asserted;
3. it states the merged-iteration case both ways -- the concatenated reading
   that let an uncovered tail pass, and the per-iteration composition that
   refuses it -- so the correction is visible in the evidence, not only in the
   tests.

It launches no emulator, runs no test suite and writes one JSON file.  Every
experiment states whether its verdict came from a measured timeline or from
stated geometry; neither is presented as a native observation.
"""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import platform
import sys
import threading

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from deskmate_formats.perf import completeness, hostload  # noqa: E402

PRESERVED = tuple(
    ROOT / "docs" / "evidence" / f"quiet-host-001-iteration-{index}.public.json"
    for index in (1, 2, 3)
)
OUTPUT = ROOT / "docs" / "evidence" / "performance-harness-sampling-coverage-002-20261129.json"

INTERVAL = 5.0
#: Per-sample cost measured in the preserved runs (17.9, 17.9 and 21.2 ms).
COST = 0.0218

MEASURED = "measured timeline (real sampler thread, controlled clock)"
STATED = "stated geometry (synthetic offsets)"
RECORDED = "recorded timeline (preserved second-resolution UTC stamps)"


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _offsets_from_gaps(gaps):
    offsets = [0.0]
    for gap in gaps:
        offsets.append(offsets[-1] + gap)
    return offsets


def _timeline_offsets(window, interval=INTERVAL, cost=COST):
    """The shape a working sampler produces: open, tick, close."""
    offsets = [0.0]
    at = 0.0
    while at + interval + cost <= window - cost:
        at += interval + cost
        offsets.append(at)
    offsets.append(window - cost)
    return offsets


class _FakeClock:
    """A monotonic clock the driver advances, so no interval is waited for."""

    def __init__(self, step=0.001):
        self.now = 0.0
        self.step = step

    def __call__(self):
        self.now += self.step
        return self.now


class _Sampler:
    def __init__(self, *, fail_every=0):
        self.calls = 0
        self.fail_every = fail_every

    def sample(self):
        self.calls += 1
        if self.fail_every and self.calls % self.fail_every == 0:
            raise OSError("synthetic sampler failure")
        return hostload.HostSample(at_utc="2026-01-01T00:00:00Z")


def _drive(planned, *, sampler=None):
    """Run a real ``HostTimeline`` thread for ``planned`` scheduled intervals."""
    clock = _FakeClock()
    served = {"count": 0}

    def wait(_stop, timeout):
        if served["count"] >= planned:
            return True
        served["count"] += 1
        clock.now += timeout
        return False

    timeline = hostload.HostTimeline(interval=INTERVAL, sampler=sampler or _Sampler(),
                                     clock=clock, wait=wait)
    with timeline:
        while served["count"] < planned:  # the worker never sleeps
            threading.Event().wait(0.001)
    return timeline


def _coverage(offsets, window, *, resolution=0.0, attempts=None, failed=0, error=None,
              stop_timeout=False, costs=(), window_source="measured-monotonic"):
    return completeness.assess_coverage(
        interval_seconds=INTERVAL,
        offsets=offsets,
        window_seconds=window,
        resolution_seconds=resolution,
        attempted=attempts,
        failed=failed,
        error=error,
        stop_timeout=stop_timeout,
        sample_costs=costs,
        window_source=window_source,
    ).as_dict()


def _thread_experiments():
    experiments = []
    timeline = _drive(6, sampler=_Sampler())
    state = timeline.sampling_state()
    experiments.append({
        "experiment": "sampling overhead with a full window",
        "mechanism": "a working sampler thread; each gap is one interval plus the"
                     " cost of the sample it takes",
        "verdict_source": MEASURED,
        "attempts": state["attempts"],
        "successful": len(state["offsets_seconds"]),
        "window_seconds": round(state["window_seconds"], 6),
        "gaps_seconds": [round(b - a, 6) for a, b in
                         zip(state["offsets_seconds"], state["offsets_seconds"][1:])],
        "coverage": _coverage(state["offsets_seconds"], state["window_seconds"],
                              attempts=state["attempts"], failed=state["failed"],
                              costs=state["sample_costs_seconds"]),
    })

    sampler = _Sampler(fail_every=2)
    timeline = _drive(6, sampler=sampler)
    state = timeline.sampling_state()
    experiments.append({
        "experiment": "deliberate sampling failures",
        "mechanism": "every second attempt raises; the timeline keeps sampling and"
                     " counts the loss instead of hiding it behind a quota",
        "verdict_source": MEASURED,
        "attempts": state["attempts"],
        "sampler_calls": sampler.calls,
        "failed": state["failed"],
        "error": state["error"],
        "successful": len(state["offsets_seconds"]),
        "coverage": _coverage(state["offsets_seconds"], state["window_seconds"],
                              attempts=state["attempts"], failed=state["failed"],
                              error=state["error"]),
    })
    return experiments


def _stated_experiments():
    experiments = []

    def record(name, mechanism, coverage, extra=None):
        experiments.append({
            "experiment": name,
            "mechanism": mechanism,
            "verdict_source": STATED,
            "coverage": coverage,
            **(extra or {}),
        })

    window = 600.0
    offsets = _timeline_offsets(window)
    record("uniform cadence with sampling cost",
           "the preserved runs' shape: 5 s interval, 22 ms per sample",
           _coverage(offsets, window, attempts=len(offsets), costs=[COST] * len(offsets)))

    gaps = [INTERVAL + COST] * 40
    gaps[20] = 2 * (INTERVAL + COST)
    record("one missing interval",
           "one scheduled sample absent from an otherwise uniform stream",
           _coverage(_offsets_from_gaps(gaps), sum(gaps), attempts=len(gaps) + 1))

    gaps = [INTERVAL + COST] * 40
    gaps[20] = 8.0
    record("delayed sampler under load",
           "one sample three seconds late, as preserved iteration 3 records",
           _coverage(_offsets_from_gaps(gaps), sum(gaps), attempts=len(gaps) + 1))

    gaps = [INTERVAL + COST] * 20 + [120.0] + [INTERVAL + COST] * 20
    record("long gap of twenty-four cadences",
           "the sampler thread starved for two minutes",
           _coverage(_offsets_from_gaps(gaps), sum(gaps), attempts=42))

    record("sampler stopped early",
           "the timeline closed while the sampler was still in flight, so the"
           " closing sample was not the run's last observed moment",
           _coverage(_timeline_offsets(window), window, attempts=130, stop_timeout=True))

    record("sampler died two intervals in",
           "two samples then nothing, over a ten-minute window",
           _coverage([0.0, INTERVAL + COST], window, attempts=2))

    record("coarse timer granularity",
           "every gap is the interval plus the 15.6 ms Windows timer quantum",
           _coverage(_offsets_from_gaps([INTERVAL + 0.0156] * 60),
                     60 * (INTERVAL + 0.0156), attempts=61,
                     costs=[0.0156] * 61))

    record("second-resolution clock, full coverage",
           "the preserved records' timestamps: truncated to the second, with 6-8 s"
           " gaps that are quantisation of a 5 s cadence",
           _coverage(_offsets_from_gaps([5.0] * 40 + [6.0, 7.0, 8.0] + [5.0] * 40),
                     sum([5.0] * 40 + [6.0, 7.0, 8.0] + [5.0] * 40),
                     resolution=completeness.LEGACY_UTC_RESOLUTION_SECONDS,
                     window_source="recorded-wall-clock"))

    record("second-resolution clock, one skipped instant",
           "a 10.04 s gap truncated to 9 s by a 1 s clock; the uncertainty is"
           " added, so the loss is still detected",
           _coverage(_offsets_from_gaps([5.0] * 40 + [9.0] + [5.0] * 40),
                     sum([5.0] * 40 + [9.0] + [5.0] * 40),
                     resolution=completeness.LEGACY_UTC_RESOLUTION_SECONDS,
                     window_source="recorded-wall-clock"))

    record("clock coarser than the interval",
           "a 5 s interval with a 5 s timestamp resolution cannot resolve a"
           " skipped instant, so no coverage claim is made",
           _coverage(_timeline_offsets(window), window, resolution=INTERVAL))
    return experiments


def _composition_experiments():
    """The merged-iteration defect, stated: joined reading versus composition."""
    uncovered = {
        "interval": INTERVAL, "window_seconds": 6.1,
        "offsets_seconds": [0.0, 0.1], "attempts": 2, "failed": 0,
        "error": None, "stopped_late": False,
        "sample_costs_seconds": [0.006, 6.0],
        "resolution_seconds": 0.0, "window_source": "measured-monotonic",
    }
    complete = {
        "interval": INTERVAL, "window_seconds": 1.2,
        "offsets_seconds": [0.0, 0.1, 1.1], "attempts": 3, "failed": 0,
        "error": None, "stopped_late": False,
        "sample_costs_seconds": [0.01, 0.01, 0.01],
        "resolution_seconds": 0.0, "window_source": "measured-monotonic",
    }
    return [{
        "experiment": "merged iterations with an uncovered tail",
        "mechanism": "the reported example: a 5 s interval, samples at 0 and 0.1 s in"
                     " a 6.1 s window (the closing sample took six seconds), then a"
                     " complete 1.2 s iteration. The harness writes a report between"
                     " iterations, so the join was never sampled.",
        "verdict_source": STATED,
        "joined_reading": _coverage([0.0, 0.1, 6.1, 6.2, 7.2], 7.3, attempts=5),
        "joined_reading_note": "concatenating the offsets onto a summed window turns"
                               " the 6 s tail into a 6 s interior gap, under the two"
                               " interval threshold, and reports complete",
        "per_iteration_reading": completeness.assess_iterations(
            [uncovered, complete]).as_dict(),
        "per_iteration_note": "each iteration is judged on its own window; the first"
                              " is end-uncovered and the merge is incomplete",
    }]


def main() -> int:
    inputs = []
    reassessments = []
    for path in PRESERVED:
        before = _digest(path)
        payload = json.loads(path.read_text(encoding="utf-8"))
        sampling = (payload.get("host") or {}).get("sampling") or {}
        wall = float(payload["meta"]["wall_seconds"])
        samples = len(((payload.get("host") or {}).get("samples") or ()))
        interval = float(sampling["interval"])
        old_expected = max(2, int(wall / interval) + 2)
        inputs.append({
            "file": path.name,
            "bytes": path.stat().st_size,
            "sha256_before": before,
            "sha256_after": _digest(path),
            "schema_version": payload.get("schema_version"),
            "suite_wall_seconds": round(wall, 6),
            "samples": samples,
            "recorded_expected_at_least": sampling.get("expected_at_least"),
            "recorded_complete": sampling.get("complete"),
            "recomputed_count_rule": {
                "rule": "samples >= int(wall / interval) + 1",
                "expected_at_least": old_expected,
                "verdict": samples >= old_expected - 1,
            },
        })
        reassessments.append({"file": path.name, **completeness.reassess_report(payload)})

    result = {
        "campaign": "freebuff/performance-harness-reliability-002",
        "criterion": completeness.CRITERION,
        "generated_by": "tools/sampling_coverage_evidence.py",
        "interpreter": f"{platform.python_implementation()} {platform.python_version()}",
        "scope": "read-only replay of three preserved projections; real sampler threads"
                 " on a controlled clock; stated synthetic geometry. No test suite, no"
                 " emulator, no production Supervisor.",
        "preserved_inputs": inputs,
        "preserved_reassessment": reassessments,
        "thread_experiments": _thread_experiments(),
        "stated_experiments": _stated_experiments(),
        "composition_experiments": _composition_experiments(),
    }
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUTPUT.relative_to(ROOT)}")
    for entry in reassessments:
        coverage = entry["coverage"]
        print(f"  {entry['file']}: complete={coverage['complete']}"
              f" samples={coverage['successful']}"
              f" missed={coverage['missed_observations']}"
              f" cadence={coverage['effective_cadence_seconds']}")
    for entry in result["composition_experiments"]:
        print(f"  [composition] {entry['experiment']}:"
              f" joined={entry['joined_reading']['complete']}"
              f" per-iteration={entry['per_iteration_reading']['complete']}"
              f" reasons={entry['per_iteration_reading']['reasons']}")
    for group in ("thread_experiments", "stated_experiments"):
        for entry in result[group]:
            print(f"  [{group}] {entry['experiment']}:"
                  f" complete={entry['coverage']['complete']}"
                  f" reasons={entry['coverage']['reasons']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
