"""Temporal coverage of the background host sampler.

The harness observes host conditions on a background thread so that a test's own
clock is not charged for the observation.  Whether that timeline *covered* a run
is a different question from how many samples it holds.  A sample costs time to
take -- reading the platform counters, then copying them into a record -- so a
correctly working sampler of interval ``I`` over a window ``W`` produces about
``2 + W / (I + c)`` samples for a per-sample cost ``c``, never ``W / I``.  The
accounting this module replaces compared the count against ``W / I + 2``, so a
run whose samples spanned every second of its own window was still reported as
under-covered once the cost exceeded ``I / W`` of the run: at ``W = 1380 s`` and
``c = 22 ms`` that is a 1-2 sample "shortfall" on a 5 s interval.

Criterion ``coverage-v1``
=========================

Counts are *reported*; coverage is *measured*.  The criterion is a property of
the recorded timeline, so it can be evaluated on a run's own evidence later
without repeating the run:

1. **Resolution must be usable.**  The timestamp resolution must be finer than
   the sampling interval.  At a 1 s resolution a 10 s gap cannot be told apart
   from a 9 s one, so a skipped sampling instant could not be detected at all.
2. **No sampling attempt may fail.**  A failed attempt is a moment the host was
   not observed, and it is counted as such rather than absorbed by a quota that
   more successful samples could fill.
3. **The window must be bracketed at both ends.**  The first and last samples
   must lie within one interval of the window's start and end.  A sampler that
   dies mid-run, or a timeline whose closing sample was never taken, fails here
   however many samples it collected first.
4. **No scheduled sampling instant may go unobserved.**  A gap of at least
   ``2 * interval`` means a whole cadence passed without a sample.  This is the
   test for a genuinely missing observation: it is a property of the schedule,
   not of a per-sample cost, so a sampler that spends 22 ms on each 5 s interval
   is not punished for it while a sampler that loses one interval of 5 s is.
   The configured interval is ``I``; the sampled stream is expected to tick at
   ``I + c``.  Two consecutive instants are therefore ``2 * I + 2 * c`` apart,
   and only a gap wider than ``2 * I`` -- after the measurement's own uncertainty
   is added, never subtracted -- is evidence that an instant was skipped.

Measurement uncertainty enters in the strict direction only.  A quantised
timestamp can make a true gap look *shorter* (a 10.04 s gap records as 10 s at a
1 s resolution), so the recorded resolution is **added** before the comparison.
No allowance is subtracted from a threshold to admit a measurement, and there is
no tunable tolerance: the only inputs are the configured interval, the recorded
window, the sample offsets, their resolution, and the attempt/failure counts.

Two different uncertainties are involved and only one of them is a timestamp
resolution.  An offset is a clock reading, so its uncertainty is the clock's.
The *moment the host was observed* lies somewhere inside the sample body, so it
is uncertain by up to the sample's own cost; that cost is reported
(``sample_cost_seconds``, ``sample_cost_max_seconds``) and deliberately never
used as a threshold.  The consequence is stated rather than hidden: the
criterion certifies that no scheduled instant passed unobserved, but it cannot
certify an observation rate finer than ``interval + cost``.  A sampler that
spends most of its interval sampling is reported through
``cadence_drift_seconds``, which a reader comparing two runs can see.

The criterion deliberately does **not** certify cadence.  A sampler that runs
uniformly slower than configured is reported through ``effective_cadence_seconds``
and ``cadence_drift_seconds``; if it is slower by a whole interval, rule 4 fires
because an instant was passed without a sample.  Sampling overhead, scheduler delay below one interval, and timer granularity are
all cadence effects and are reported rather than treated as missing coverage.

A **merged repetition is not one timeline**.  The harness writes a report
between iterations, so the seconds between one iteration's window closing and
the next one opening were never observed.  Concatenating the offsets and summing
the windows would count that unobserved join as observed time, and could turn an
iteration's uncovered tail into a short interior gap -- making the merged record
look complete when a constituent run did not cover its own window.  A merged
record is therefore judged per iteration (``assess_iterations``): every
iteration keeps its own window, its own endpoints and its own verdict, and the
merged verdict is complete only when every constituent is.  No gap is measured
across an iteration boundary, because none was observed there.

For a report rebuilt from second-resolution UTC stamps the window comes from the
monotonic suite clock while the offsets do not.  Truncation can shorten an
interior or opening gap by up to the resolution, which is why the resolution is
added there; it can also lengthen the recorded *closing* gap.  The endpoint test
is therefore conservative at the end and bounding at the start: a legacy verdict
is never more permissive than the record supports, and may reject a timeline
whose closing sample is within one second of the interval.

Every quantity keeps its own name because they answer different questions:

``attempted``
    Times the sampler was asked for a sample, successful or not.
``successful``
    Samples recorded.  This is the "sample count" and is *not* a coverage claim.
``temporal coverage``
    Whether the recorded window was observed throughout, as decided by rules
    1-4 above.
``measurement uncertainty``
    The timestamp resolution, the per-sample cost distribution, and the largest
    observed gap.  These bound what the coverage verdict could resolve.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import math
from typing import Any, Iterable, Sequence

#: Bumped when the rules change in a way that would read a recorded verdict
#: differently.  A report states the criterion it was judged by so an older
#: boolean is never silently reinterpreted.
CRITERION = "coverage-v1"

#: One second: the resolution of an ``at_utc`` timestamp recorded with
#: ``strftime("%Y-%m-%dT%H:%M:%SZ")``.  Times are truncated, not rounded, so a
#: recorded gap can be up to one second shorter than the interval it measures.
LEGACY_UTC_RESOLUTION_SECONDS = 1.0

#: A monotonic ``perf_counter`` reading has no useful quantisation at the scale
#: of a sampling interval.  Zero states "this record is not limited by its
#: timestamps", which is different from "the limitation was not recorded".
MONOTONIC_RESOLUTION_SECONDS = 0.0

#: Reason codes.  These are stable strings: evidence and tests name them.
#: (The only tolerance in the module is an arithmetic epsilon for float sums,
#: applied where a span is compared with the window it came from.)
TOO_FEW_SAMPLES = "too-few-samples"
RESOLUTION_INSUFFICIENT = "resolution-insufficient"
SAMPLE_FAILURES = "sample-failures"
STOPPED_LATE = "stopped-late"
START_UNCOVERED = "start-uncovered"
END_UNCOVERED = "end-uncovered"
MISSED_OBSERVATION = "missed-observation"
WINDOW_ENDPOINTS_UNVERIFIABLE = "endpoints-unverifiable"
SAMPLE_FAILURES_UNRECORDED = "sample-failures-unrecorded"
INTERVAL_INCONSISTENT = "interval-inconsistent"
CLOCK_REVERSED = "clock-reversed"
WINDOW_INCONSISTENT = "window-inconsistent"
WINDOW_UNKNOWN = "window-unknown"

_REASON_TEXT = {
    TOO_FEW_SAMPLES: "fewer than two samples, so no interval can be measured",
    RESOLUTION_INSUFFICIENT: (
        "the timestamp resolution is not finer than the sampling interval, so a"
        " skipped sampling instant could not be detected"
    ),
    SAMPLE_FAILURES: "at least one sampling attempt failed, leaving that moment unobserved",
    STOPPED_LATE: (
        "the sampler thread was still running when the timeline closed, so the"
        " closing sample was taken while another was in flight"
    ),
    START_UNCOVERED: "the first sample is more than one interval into the window",
    END_UNCOVERED: "the last sample is more than one interval before the window ends",
    MISSED_OBSERVATION: (
        "at least one scheduled sampling instant has no sample; a gap of two"
        " intervals or more is not sampling overhead"
    ),
    CLOCK_REVERSED: "the recorded sample times are not monotonic, so no interval can be trusted",
    WINDOW_INCONSISTENT: "the samples span more than the window they are said to cover",
    WINDOW_UNKNOWN: "the observation window was not recorded",
    WINDOW_ENDPOINTS_UNVERIFIABLE: (
        "the window was inferred from the samples themselves, so its endpoints"
        " were never checked against an independent edge"
    ),
    SAMPLE_FAILURES_UNRECORDED: (
        "the record does not state how many sampling attempts failed, so it"
        " cannot certify that none did"
    ),
    INTERVAL_INCONSISTENT: "the merged iterations were sampled at different intervals",
}

#: Canonical order for reason codes, so a record's reasons do not depend on the
#: order the rules happened to fire in.
_REASON_ORDER = (
    CLOCK_REVERSED,
    TOO_FEW_SAMPLES,
    RESOLUTION_INSUFFICIENT,
    WINDOW_UNKNOWN,
    WINDOW_INCONSISTENT,
    WINDOW_ENDPOINTS_UNVERIFIABLE,
    SAMPLE_FAILURES,
    SAMPLE_FAILURES_UNRECORDED,
    STOPPED_LATE,
    START_UNCOVERED,
    END_UNCOVERED,
    MISSED_OBSERVATION,
    INTERVAL_INCONSISTENT,
)


def _reason_key(reason: str) -> int:
    try:
        return _REASON_ORDER.index(reason)
    except ValueError:
        return len(_REASON_ORDER)


def _round(value: float | None, places: int = 6) -> float | None:
    return None if value is None else round(float(value), places)


def _median(values: Sequence[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2.0


@dataclass(frozen=True)
class Coverage:
    """One judged timeline: counts, coverage geometry and its uncertainty."""

    complete: bool
    reasons: tuple[str, ...]
    interval_seconds: float
    resolution_seconds: float
    window_seconds: float | None
    span_seconds: float | None
    attempted: int | None
    successful: int
    failed: int | None
    start_gap_seconds: float | None
    end_gap_seconds: float | None
    effective_cadence_seconds: float | None
    median_gap_seconds: float | None
    max_gap_seconds: float | None
    missed_observations: int
    sample_cost_seconds: float | None
    sample_cost_max_seconds: float | None
    sample_cost_source: str
    cadence_drift_seconds: float | None
    window_source: str
    #: Empty for a single timeline.  A merged run carries one entry per judged
    #: iteration, so a failure can be attributed to the run that had it.
    iterations: tuple[dict[str, Any], ...] = ()

    def explain(self) -> str:
        """A sentence naming every reason the timeline did not cover its run."""
        if self.iterations and not self.complete:
            failing = [entry for entry in self.iterations if not entry.get("complete")]
            described = []
            for entry in failing:
                text = "; ".join(_REASON_TEXT.get(str(reason), str(reason))
                                for reason in entry.get("reasons") or ())
                window = entry.get("window_seconds")
                label = f"iteration {int(entry.get('index', 0)) + 1}"
                if window is not None:
                    label += f" ({_round(window, 1)} s window)"
                described.append(f"{label}: {text}")
            return (f"{self.successful} samples across {len(self.iterations)} iteration"
                    " windows; " + "; ".join(described))
        if self.complete:
            if self.iterations:
                return (f"{self.successful} samples across {len(self.iterations)} iteration"
                        " windows, each covered with no missed sampling instant")
            return (
                f"{self.successful} samples over"
                f" {_round(self.window_seconds, 1) or 0.0} s cover the window with no"
                f" missed sampling instant"
            )
        detail = "; ".join(_REASON_TEXT.get(reason, reason) for reason in self.reasons)
        counts = (f"{self.successful} samples"
                  + (f" from {self.attempted} attempts" if self.attempted is not None else ""))
        return f"{counts}: {detail}"

    def as_dict(self) -> dict[str, Any]:
        return {
            "criterion": CRITERION,
            "complete": self.complete,
            "reasons": list(self.reasons),
            "interval_seconds": _round(self.interval_seconds),
            "resolution_seconds": _round(self.resolution_seconds),
            "window_seconds": _round(self.window_seconds),
            "span_seconds": _round(self.span_seconds),
            "attempted": self.attempted,
            "successful": self.successful,
            "failed": self.failed,
            "start_gap_seconds": _round(self.start_gap_seconds),
            "end_gap_seconds": _round(self.end_gap_seconds),
            "effective_cadence_seconds": _round(self.effective_cadence_seconds),
            "median_gap_seconds": _round(self.median_gap_seconds),
            "max_gap_seconds": _round(self.max_gap_seconds),
            "missed_observations": self.missed_observations,
            "sample_cost_seconds": _round(self.sample_cost_seconds),
            "sample_cost_max_seconds": _round(self.sample_cost_max_seconds),
            "sample_cost_source": self.sample_cost_source,
            "cadence_drift_seconds": _round(self.cadence_drift_seconds),
            "window_source": self.window_source,
            "iterations": [dict(entry) for entry in self.iterations],
            "explanation": self.explain(),
        }


def assess_coverage(
    *,
    interval_seconds: float,
    offsets: Iterable[float],
    window_seconds: float | None = None,
    resolution_seconds: float = MONOTONIC_RESOLUTION_SECONDS,
    attempted: int | None = None,
    failed: int | None = None,
    error: str | None = None,
    stop_timeout: bool = False,
    sample_costs: Iterable[float] | None = None,
    window_source: str = "measured-monotonic",
) -> Coverage:
    """Judge one recorded timeline against ``coverage-v1``.

    ``offsets`` are seconds from the start of the observation window, in the
    same monotonic clock where the harness recorded them; ``window_seconds`` is
    how long that window lasted.  Both come from the same clock, so a sample
    taken just before the timeline closed has an offset a little below the
    window and a large discrepancy is an endpoint that was never observed.
    """
    interval = float(interval_seconds)
    if not math.isfinite(interval) or interval <= 0:
        raise ValueError(f"sampling interval must be positive and finite, not {interval_seconds!r}")
    resolution = float(resolution_seconds)
    if not math.isfinite(resolution) or resolution < 0:
        raise ValueError(f"timestamp resolution must be finite and non-negative, not {resolution_seconds!r}")

    points = [float(value) for value in offsets]
    costs = [float(value) for value in (sample_costs or ()) if value is not None]
    reasons: list[str] = []

    reversed_clock = any(not math.isfinite(value) for value in points) or any(
        later < earlier for earlier, later in zip(points, points[1:])
    )
    if reversed_clock:
        reasons.append(CLOCK_REVERSED)
        points = []

    if resolution >= interval:
        # Without this the rules below cannot fire: at a resolution as coarse as
        # the interval, a skipped instant is indistinguishable from a slow one.
        reasons.append(RESOLUTION_INSUFFICIENT)

    span: float | None = None
    start_gap: float | None = None
    end_gap: float | None = None
    gaps: list[float] = []
    missed = 0
    window: float | None
    if window_seconds is None:
        window = None
        reasons.append(WINDOW_UNKNOWN)
    else:
        window = float(window_seconds)
        if not math.isfinite(window) or window < 0:
            window = None
            reasons.append(WINDOW_UNKNOWN)

    successful = len(points)
    if successful < 2:
        reasons.append(TOO_FEW_SAMPLES)
    else:
        span = points[-1] - points[0]
        gaps = [later - earlier for earlier, later in zip(points, points[1:])]
        if window is not None:
            if span > window + 2.0 * resolution + 1e-9 * max(1.0, window):
                # The samples claim more time than the window they describe, so
                # one of the two clocks is wrong and neither can be trusted.
                reasons.append(WINDOW_INCONSISTENT)
            start_gap = points[0]
            end_gap = max(0.0, window - points[-1])
        # One cadence is the most a sample may be late before the window's edge
        # is unobserved.  Resolution can only widen the gap, never narrow it.
        if start_gap is not None and start_gap > interval + resolution:
            reasons.append(START_UNCOVERED)
        if end_gap is not None and end_gap > interval + resolution:
            reasons.append(END_UNCOVERED)
        for gap in gaps:
            # Two consecutive scheduled instants are one interval apart; a gap
            # that reaches two intervals means one instant produced no sample.
            # The recorded uncertainty is added, so a coarse clock can only make
            # the criterion stricter than the truth.
            instants = int(math.floor((gap + resolution) / interval))
            missed += max(0, instants - 1)
        if missed:
            reasons.append(MISSED_OBSERVATION)

    if failed is None:
        # "No attempt failed" is a claim, and a record that does not state the
        # count cannot support it.  Silence is not a clean run.
        reasons.append(SAMPLE_FAILURES_UNRECORDED)
    elif failed > 0 or error:
        # A timeline that degraded is degraded whether or not the count agrees.
        reasons.append(SAMPLE_FAILURES)
    if stop_timeout:
        reasons.append(STOPPED_LATE)

    if window_source == "samples-only":
        # The window was inferred from the samples, so the endpoint rules are
        # satisfied by construction: there is no independent edge to compare
        # against.  Interior gaps remain checkable, but coverage of the run's own
        # window cannot be certified from this record.
        reasons.append(WINDOW_ENDPOINTS_UNVERIFIABLE)

    cadence = span / (successful - 1) if span is not None and successful > 1 else None
    return Coverage(
        complete=not reasons,
        reasons=tuple(sorted(set(reasons), key=_reason_key)),
        interval_seconds=interval,
        resolution_seconds=resolution,
        window_seconds=window,
        span_seconds=span,
        attempted=attempted,
        successful=successful,
        failed=failed,
        start_gap_seconds=start_gap,
        end_gap_seconds=end_gap,
        effective_cadence_seconds=cadence,
        median_gap_seconds=_median(gaps),
        max_gap_seconds=max(gaps) if gaps else None,
        missed_observations=missed,
        sample_cost_seconds=_median(costs),
        sample_cost_max_seconds=max(costs) if costs else None,
        sample_cost_source="measured" if costs else "unavailable",
        cadence_drift_seconds=(cadence - interval) if cadence is not None else None,
        window_source=window_source,
    )


def assess_iterations(
    parts: Sequence[dict[str, Any]],
    *,
    interval_seconds: float | None = None,
) -> Coverage:
    """Judge a merged run as one timeline per iteration.

    A repeated run is not a single observation window: the harness writes its
    report between iterations, and those seconds were never sampled.  Shifting
    the offsets onto a summed window would count that unobserved join as
    observed time, which can turn one iteration's uncovered tail into a short
    interior gap and make the merge look complete.  Each part is therefore
    judged on its own window, with its own endpoints, and the merged verdict is
    complete only when every part is.

    ``parts`` are recorded sampling states (``interval``, ``window_seconds``,
    ``offsets_seconds``, ``attempts``, ``failed``, ``error``, ``stopped_late``,
    ``sample_costs_seconds``, ``resolution_seconds``, ``window_source``).  Every
    aggregate below is a sum, a maximum or a median of the parts; no number is
    derived from an interval that was never observed.
    """
    if not parts:
        raise ValueError("a merged timeline needs at least one iteration")

    judged: list[Coverage] = []
    entries: list[dict[str, Any]] = []
    intervals: set[float] = set()
    gaps: list[float] = []
    costs: list[float] = []
    for index, part in enumerate(parts):
        interval = part.get("interval") or interval_seconds
        if not interval:
            raise ValueError(
                "an iteration records no sampling interval, so its coverage cannot be judged"
            )
        intervals.add(float(interval))
        resolution = part.get("resolution_seconds")
        coverage = assess_coverage(
            interval_seconds=float(interval),
            offsets=part.get("offsets_seconds") or (),
            window_seconds=part.get("window_seconds"),
            resolution_seconds=(MONOTONIC_RESOLUTION_SECONDS if resolution is None
                                else float(resolution)),
            attempted=part.get("attempts"),
            failed=part.get("failed"),
            error=part.get("error"),
            stop_timeout=bool(part.get("stopped_late")),
            sample_costs=part.get("sample_costs_seconds"),
            window_source=str(part.get("window_source") or "measured-monotonic"),
        )
        judged.append(coverage)
        points = [float(value) for value in part.get("offsets_seconds") or ()]
        gaps.extend(later - earlier for earlier, later in zip(points, points[1:])
                    if later >= earlier)
        costs.extend(float(value) for value in part.get("sample_costs_seconds") or ())
        entries.append({
            "index": index,
            "interval_seconds": _round(coverage.interval_seconds),
            "window_seconds": _round(coverage.window_seconds),
            "successful": coverage.successful,
            "attempted": coverage.attempted,
            "failed": coverage.failed,
            "complete": coverage.complete,
            "reasons": list(coverage.reasons),
            "start_gap_seconds": _round(coverage.start_gap_seconds),
            "end_gap_seconds": _round(coverage.end_gap_seconds),
            "max_gap_seconds": _round(coverage.max_gap_seconds),
            "missed_observations": coverage.missed_observations,
            "effective_cadence_seconds": _round(coverage.effective_cadence_seconds),
            "explanation": coverage.explain(),
        })

    windows = [coverage.window_seconds for coverage in judged]
    window = None if any(value is None for value in windows) else sum(
        value for value in windows if value is not None
    )
    spans = [coverage.span_seconds for coverage in judged]
    span = None if any(value is None for value in spans) else sum(
        value for value in spans if value is not None
    )
    attempted = (sum(coverage.attempted for coverage in judged
                     if coverage.attempted is not None)
                 if all(coverage.attempted is not None for coverage in judged) else None)
    failed = (sum(coverage.failed for coverage in judged if coverage.failed is not None)
              if all(coverage.failed is not None for coverage in judged) else None)
    successful = sum(coverage.successful for coverage in judged)
    sampled_intervals = sum(max(0, coverage.successful - 1) for coverage in judged)
    cadence = span / sampled_intervals if span is not None and sampled_intervals else None
    resolution = max((coverage.resolution_seconds for coverage in judged), default=0.0)
    interval = next(iter(intervals)) if len(intervals) == 1 else judged[0].interval_seconds

    reasons = {reason for coverage in judged for reason in coverage.reasons}
    if len(intervals) > 1:
        reasons.add(INTERVAL_INCONSISTENT)
    sources = {str(part.get("window_source") or "measured-monotonic") for part in parts}
    window_source = sources.pop() if len(sources) == 1 else "mixed"
    if window is None:
        window_source = "unknown"

    return Coverage(
        complete=not reasons,
        reasons=tuple(sorted(reasons, key=_reason_key)),
        interval_seconds=interval,
        resolution_seconds=resolution,
        window_seconds=window,
        span_seconds=span,
        attempted=attempted,
        successful=successful,
        failed=failed,
        start_gap_seconds=judged[0].start_gap_seconds,
        end_gap_seconds=judged[-1].end_gap_seconds,
        effective_cadence_seconds=cadence,
        median_gap_seconds=_median(gaps),
        max_gap_seconds=max(gaps) if gaps else None,
        missed_observations=sum(coverage.missed_observations for coverage in judged),
        sample_cost_seconds=_median(costs),
        sample_cost_max_seconds=max(costs) if costs else None,
        sample_cost_source="measured" if costs else "unavailable",
        cadence_drift_seconds=(cadence - interval) if cadence is not None else None,
        window_source=window_source,
        iterations=tuple(entries),
    )


def explain_failure(coverage: dict[str, Any] | None) -> str:
    """Render a recorded coverage block for an integrity note or a comparison."""
    if not coverage:
        return "host sampling coverage was not recorded"
    reasons = coverage.get("reasons") or []
    detail = "; ".join(_REASON_TEXT.get(str(reason), str(reason)) for reason in reasons)
    counts = f"{coverage.get('successful')} samples"
    if coverage.get("attempted") is not None:
        counts += f" from {coverage.get('attempted')} attempts"
    window = coverage.get("window_seconds")
    if window is not None:
        counts += f" over {float(window):.1f} s"
    return counts + (f": {detail}" if detail else "")


def _epoch(seconds: object) -> float | None:
    """Parse a recorded UTC timestamp, or return ``None`` rather than guess."""
    if not isinstance(seconds, str) or not seconds:
        return None
    for pattern in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S.%fZ"):
        try:
            return datetime.strptime(seconds, pattern).replace(tzinfo=timezone.utc).timestamp()
        except ValueError:
            continue
    return None


def reassess_report(report: dict[str, Any]) -> dict[str, Any]:
    """Re-judge a recorded report's host timeline without modifying it.

    A schema-3 report carries its own monotonic offsets, window, resolution and
    attempt counts, so the reassessment reproduces the run-time verdict rather
    than approximating it.  An older report carries second-resolution UTC
    stamps and a suite wall time; those are enough for the criterion but not for
    its finest resolution, and the limitations are stated in the result.

    The input is only read.  A campaign can therefore publish a reassessment of
    preserved measurements without editing the records it reassesses.
    """
    host = report.get("host") or {}
    sampling = host.get("sampling") or {}
    meta = report.get("meta") or {}
    limitations: list[str] = []

    interval = sampling.get("interval")
    if interval is None:
        interval = meta.get("sample_interval")
    if not interval:
        raise ValueError("the report records no host sampling interval, so coverage cannot be judged")

    observations = sampling.get("observations") or {}
    parts = [part for part in observations.get("iterations") or () if isinstance(part, dict)]
    if parts:
        # A merged report keeps one timeline per iteration; the report-writing
        # gaps between them were never observed, so it is judged the same way a
        # live merge is: each part on its own window, then composed.
        coverage = assess_iterations(parts, interval_seconds=float(interval))
        source = "recorded-monotonic-iterations"
        if len(parts) > 1:
            limitations.append(
                "merged report: each iteration was judged on its own window, and no"
                " gap was measured across an iteration boundary because none was"
                " observed there"
            )
    elif observations.get("offsets_seconds") and observations.get("window_seconds") is not None:
        coverage = assess_coverage(
            interval_seconds=float(interval),
            offsets=observations["offsets_seconds"],
            window_seconds=observations["window_seconds"],
            resolution_seconds=float(observations.get("resolution_seconds")
                                     or MONOTONIC_RESOLUTION_SECONDS),
            attempted=observations.get("attempts"),
            failed=observations.get("failed"),
            error=observations.get("error"),
            stop_timeout=bool(observations.get("stopped_late")),
            sample_costs=observations.get("sample_costs_seconds"),
            window_source=str(observations.get("window_source") or "measured-monotonic"),
        )
        source = "recorded-monotonic"
    else:
        stamps = [_epoch(sample.get("at_utc")) for sample in host.get("samples") or ()]
        times = [value for value in stamps if value is not None]
        if len(times) != len(stamps):
            limitations.append("some recorded samples carry no parseable UTC timestamp")
        started = _epoch(meta.get("started_utc"))
        window = meta.get("wall_seconds")
        if started is None or window is None:
            limitations.append(
                "the run's start time or wall duration was not recorded, so the window"
                " was taken from the samples themselves; its endpoints could not be"
                " checked independently, and the record therefore cannot certify them"
            )
            origin = times[0] if times else 0.0
            window = (times[-1] - origin) if times else None
            window_source = "samples-only"
        else:
            origin = started
            window_source = "recorded-wall-clock"
        # An ``at_utc`` stamp is truncated to the second, so the recorded offset
        # is up to one second short of the truth; the criterion adds that back.
        offsets = [value - origin for value in times]
        coverage = assess_coverage(
            interval_seconds=float(interval),
            offsets=offsets,
            window_seconds=window,
            resolution_seconds=LEGACY_UTC_RESOLUTION_SECONDS,
            # An older report counted samples, not attempts: recording the count
            # as the attempt total would claim every attempt succeeded.
            attempted=None,
            failed=sampling.get("failures"),
            error=sampling.get("error"),
            stop_timeout=False,
            window_source=window_source,
        )
        source = "utc-seconds"
        limitations.append(
            "reassessed from second-resolution UTC stamps: failures and attempts were"
            " not separately recorded, and the sampler thread's stop state is unknown"
        )

    return {
        "criterion": CRITERION,
        "input_schema_version": report.get("schema_version"),
        "input_criterion": sampling.get("criterion"),
        "input_complete": sampling.get("complete"),
        "reassessment_source": source,
        "limitations": limitations,
        "coverage": coverage.as_dict(),
    }
