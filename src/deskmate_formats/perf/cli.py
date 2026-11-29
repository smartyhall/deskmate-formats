"""Command line for performance qualification.

Subcommands:

``run``        instrumented test execution with a machine-readable report
``microbench`` bounded host microbenchmarks
``compare``    before/after comparison that states whether conditions matched
``coverage``   re-judge the host-sampling coverage of recorded reports

Every numeric option is validated here as well as in the library: a negative
repetition count or a zero sampling interval is a configuration error, not a
measurement, and must not be silently replaced by a default or a clamp.
"""

from __future__ import annotations

import argparse
from dataclasses import replace
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import unittest

from . import completeness, microbench, report
from .runner import RunResult, run_suite
from .sanitize import public_projection


PROFILES: dict[str, dict[str, object]] = {
    "portable": {
        "patterns": ("test_*.py",),
        "description": "Full portable verification suite (no lab fixtures).",
    },
    "supervisor": {
        "patterns": ("test_supervisor*.py",),
        "description": "Supervisor process ownership, protocol and Git fixtures.",
    },
    "observer": {
        "patterns": ("test_observer*.py",),
        "description": "Observer HTTP, journal and Codex child-process fixtures.",
    },
    "stress": {
        "patterns": (
            "test_supervisor_driver.py",
            "test_supervisor_timeouts.py",
            "test_supervisor_s2_live.py",
            "test_observer_codex_exec.py",
            "test_observer_codex_wrapper.py",
        ),
        "repeat": 3,
        "description": "Process-synchronization stress profile; repeats the "
                       "synchronization-heavy modules.",
    },
    "focused": {
        "patterns": (),
        "description": "One module or test id supplied with --module/--test.",
    },
}

DEFAULT_START = "tests/portable"


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _positive_int(value: int | None, default: int, flag: str) -> int:
    resolved = default if value is None else value
    if not isinstance(resolved, int) or isinstance(resolved, bool) or resolved < 1:
        raise SystemExit(f"{flag} must be a positive integer (got {value!r})")
    return resolved


def build_suite(*, profile: str, patterns: tuple[str, ...], start: str,
                module: str | None = None, test: str | None = None) -> unittest.TestSuite:
    loader = unittest.TestLoader()
    # ``discover`` inserts the start directory itself; the explicit forms do not,
    # and the portable suite imports its fixtures as top-level modules.
    resolved_start = str(Path(start).resolve())
    if resolved_start not in sys.path:
        sys.path.insert(0, resolved_start)
    if test:
        return loader.loadTestsFromNames([test])
    if module:
        names = [module] if module.startswith("test_") else [f"test_{module}"]
        return loader.loadTestsFromNames(names)
    if not patterns:
        raise SystemExit(
            f"profile '{profile}' needs --module or --test (for example --module "
            "test_supervisor_task_git)"
        )
    suites = []
    for pattern in patterns:
        suites.append(loader.discover(start, pattern=pattern, top_level_dir=start))
    return unittest.TestSuite(suites)


def _merge(results: list[RunResult]) -> RunResult:
    """Combine repeated iterations without editing any of them.

    Editing the first result made its own per-iteration fields describe the
    whole run, and the measurements that had already been taken could not be
    recovered afterwards.  The merged result is built from the collected
    records instead, so every iteration stays inspectable on its own.
    """
    if not results:
        raise ValueError("nothing to merge: no iteration produced a result")
    if len(results) == 1:
        return results[0]

    first, last = results[0], results[-1]
    # Renumber records that a caller ran without an iteration, so the merged
    # report never carries two records under one identity.  Copies are used:
    # each input result stays exactly as it was measured.
    records = []
    for index, result in enumerate(results):
        for record in result.records:
            records.append(record if record.iteration == index
                           else replace(record, iteration=index))
    samples = [sample for result in results for sample in result.samples]
    issues = [issue for result in results for issue in result.suite_errors]
    sources = [result.meta.get("source") or {} for result in results]
    identities = {
        (source.get("revision"), source.get("worktree_digest"),
         source.get("untracked_digest"), source.get("state"))
        for source in sources
    }
    stable = (
        len(identities) == 1
        and all(source.get("state") == "stable" and source.get("revision") for source in sources)
    )
    if stable:
        source = sources[0]
    else:
        source = {
            "revision": None,
            "branch": None,
            "dirty": None,
            "worktree_digest": None,
            "untracked_digest": None,
            "untracked_reason": None,
            "observed_utc": (last.meta.get("source_after") or {}).get("observed_utc"),
            "complete": False,
            "state": "changed",
            "failed_commands": [
                failure
                for result in results
                for failure in (result.meta.get("source") or {}).get("failed_commands", [])
            ],
        }

    # Provenance overhead is summed rather than dropped: an iteration whose
    # identity queries took longer is still comparable, but the report should
    # let a reader see what the harness itself cost.
    timings = [result.meta.get("timing") or {} for result in results]
    timing = {
        "iterations": len(results),
        "harness_started_utc": timings[0].get("harness_started_utc"),
        "execution_seconds": round(sum(result.wall_seconds for result in results), 6),
        "harness_seconds": round(
            sum(float(entry.get("harness_seconds") or 0.0) for entry in timings), 6
        ),
        "execution_boundary": timings[0].get("execution_boundary"),
    }
    for key in ("pre_source_seconds", "pre_package_seconds", "post_source_seconds"):
        timing[key] = round(
            sum(float(entry.get(key) or 0.0) for entry in timings), 6
        )

    per_iteration_instrumentation = [result.meta.get("instrumentation") or {}
                                     for result in results]
    per_iteration_diagnostics = [result.meta.get("diagnostics") or {}
                                 for result in results]

    def _known(entries: list[dict], key: str) -> tuple[float | None, int]:
        """Sum the known values and count the iterations that measured nothing.

        An untraced iteration has no bookkeeping figure; treating that as zero
        would turn "not measured" into a measurement.  When no iteration
        measured it, the total stays ``None``; otherwise the total is the sum of
        what was measured, with the unknown iterations counted beside it.
        """
        values = [entry.get(key) for entry in entries]
        missing = sum(1 for value in values if value is None)
        if missing == len(values):
            return None, missing
        return round(sum(float(value) for value in values if value is not None), 6), missing

    bookkeeping, bookkeeping_unknown = _known(per_iteration_instrumentation,
                                              "hook_bookkeeping_seconds")
    instrumentation = {
        "process_tracing": any(bool(entry.get("process_tracing"))
                               for entry in per_iteration_instrumentation),
        "git_commands": any(bool(entry.get("git_commands"))
                            for entry in per_iteration_instrumentation),
        "per_test_host_sample": all(bool(entry.get("per_test_host_sample"))
                                    for entry in per_iteration_instrumentation),
        "spawn_events_observed": sum(int(entry.get("spawn_events_observed") or 0)
                                     for entry in per_iteration_instrumentation),
        "run_events_observed": sum(int(entry.get("run_events_observed") or 0)
                                   for entry in per_iteration_instrumentation),
        "events_observed": sum(int(entry.get("events_observed") or 0)
                               for entry in per_iteration_instrumentation),
        # Every observed event's bookkeeping is summed, not averaged: the cost
        # is paid once per event, so a mean across iterations would describe a
        # workload that never ran.
        "hook_bookkeeping_seconds": bookkeeping,
        "hook_bookkeeping_unknown_iterations": bookkeeping_unknown,
        "overhead_boundary": per_iteration_instrumentation[0].get("overhead_boundary"),
    }
    progress_overhead, progress_unknown = _known(per_iteration_diagnostics,
                                                 "progress_overhead_seconds")
    diagnostics = {
        "progress_file": any(bool(entry.get("progress_file"))
                             for entry in per_iteration_diagnostics),
        "progress_file_iterations": sum(1 for entry in per_iteration_diagnostics
                                        if entry.get("progress_file")),
        "progress_overhead_seconds": progress_overhead,
        "progress_overhead_unknown_iterations": progress_unknown,
        "progress_states": sorted({state
                                   for entry in per_iteration_diagnostics
                                   for state in (entry.get("progress_states") or ())}),
        # Any iteration's statement will do, but take the first that made one: a
        # merge may include a report written before the field existed.
        "boundary": next((entry.get("boundary") for entry in per_iteration_diagnostics
                          if entry.get("boundary")), None),
    }

    meta = dict(first.meta)
    meta.update({
        "iterations": len(results),
        # Each iteration owns a separate timeline, and a merge must not reuse
        # the first one's: its window, offsets and attempts describe only its
        # own slice of the merged run.
        "host_sampling": _merge_sampling([result.meta.get("host_sampling") or {}
                                          for result in results]),
        "instrumentation": instrumentation,
        "diagnostics": diagnostics,
        "iteration_wall_seconds": [round(result.wall_seconds, 3) for result in results],
        "timing": timing,
        "iteration_outcomes": [result.outcomes for result in results],
        "iteration_discovered_tests": [result.meta.get("discovered_tests") for result in results],
        "iteration_suite_errors": [len(result.suite_errors) for result in results],
        "executed_tests": len(records),
        "discovered_tests": sum(int(result.meta.get("discovered_tests") or 0)
                                for result in results),
        "source_before": first.meta.get("source_before"),
        "source_after": last.meta.get("source_after"),
        "source": source,
        "source_changed": not stable,
        "package": last.meta.get("package"),
    })
    return RunResult(
        records=records,
        samples=samples,
        suite_errors=issues,
        started_utc=first.started_utc,
        finished_utc=last.finished_utc,
        wall_seconds=sum(result.wall_seconds for result in results),
        successful=all(result.successful for result in results),
        meta=meta,
    )


def _merge_sampling(states: list[dict[str, object]]) -> dict[str, object]:
    """Join per-iteration timelines into a composite coverage record.

    A merge is *not* one timeline.  The harness writes a report between
    iterations, and the seconds it spends doing so were never sampled, so the
    offsets must not be concatenated onto a summed window: that would place
    unobserved time inside the merged window and could turn one iteration's
    uncovered tail into a short interior gap, letting a repeated run pass host
    qualification that an iteration failed.  Each iteration is instead kept
    whole beside the others in ``iterations`` and judged on its own window.

    A missing window in any iteration still makes the merged window unknown,
    because a sum of one unknown and one known value is not a measurement.
    """
    parts: list[dict[str, object]] = []
    for state in states:
        nested = state.get("iterations")
        if isinstance(nested, list) and nested:
            parts.extend(dict(part) for part in nested if isinstance(part, dict))
        else:
            parts.append(dict(state))
    parts = [dict(part, index=index) for index, part in enumerate(parts)]
    interval = next((part.get("interval") for part in parts if part.get("interval")), None)
    windows = [part.get("window_seconds") for part in parts]
    known = bool(parts) and all(window is not None for window in windows)
    window = (sum(float(value) for value in windows if value is not None)
              if known else None)
    attempts = (sum(int(part.get("attempts") or 0) for part in parts)
                if all(part.get("attempts") is not None for part in parts) else None)
    failed = (sum(int(part.get("failed") or 0) for part in parts)
              if all(part.get("failed") is not None for part in parts) else None)
    errors = sorted({str(part["error"]) for part in parts if part.get("error")})
    return {
        "interval": interval,
        "attempts": attempts,
        "failed": failed,
        "error": ",".join(errors) or None,
        "stopped_late": any(bool(part.get("stopped_late")) for part in parts),
        "window_seconds": window,
        # No single offset axis exists: the iterations were not sampled
        # continuously, so their offsets are stored per iteration instead.
        "offsets_seconds": [],
        "sample_costs_seconds": [],
        "resolution_seconds": completeness.MONOTONIC_RESOLUTION_SECONDS,
        "window_source": "unknown" if window is None else "measured-monotonic",
        "iterations": parts,
    }


def _write(path: Path | None, text: str) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")


def _command_run(arguments: argparse.Namespace) -> int:
    if arguments.list_profiles:
        for name, entry in PROFILES.items():
            print(f"{name:12s} {entry['description']}")
        return 0

    profile = PROFILES[arguments.profile]
    patterns = tuple(profile["patterns"])  # type: ignore[arg-type]
    repeat = _positive_int(arguments.repeat, int(profile.get("repeat", 1)), "--repeat")  # type: ignore[arg-type]
    top = _positive_int(arguments.top, 25, "--top")
    start = arguments.start
    source = Path(arguments.source).resolve()

    results: list[RunResult] = []
    for iteration in range(repeat):
        suite = build_suite(profile=arguments.profile, patterns=patterns, start=start,
                            module=arguments.module, test=arguments.test)
        discovered = suite.countTestCases()
        if discovered == 0:
            raise SystemExit(
                f"no tests were discovered for profile '{arguments.profile}' in '{start}';"
                " refusing to record an empty run as a successful measurement"
            )
        try:
            result = run_suite(
                suite,
                label=arguments.label,
                profile=arguments.profile,
                trace_processes=arguments.trace_processes,
                trace_git_commands=arguments.trace_git_commands,
                sample_interval=arguments.sample_interval,
                sample_tests=arguments.sample_tests,
                verbosity=arguments.verbosity,
                stream=sys.stderr,
                source_directory=source,
                iteration=iteration,
                progress=(Path(arguments.progress_file)
                          if getattr(arguments, "progress_file", None) else None),
            )
        except ValueError as error:
            raise SystemExit(f"invalid measurement configuration: {error}") from None
        missing = discovered - len(result.records) - len(result.suite_errors)
        if missing > 0:
            print(f"warning: {missing} of {discovered} discovered tests produced no record"
                  f" (suite-level errors: {len(result.suite_errors)})", file=sys.stderr)
        results.append(result)
        if repeat > 1:
            print(f"iteration {iteration + 1}/{repeat}: {result.wall_seconds:.1f} s,"
                  f" {result.outcomes}", file=sys.stderr)

    combined = _merge(results)
    payload = combined.as_dict()
    summary = report.summarize(payload, top=top)
    markdown = report.to_markdown(summary)

    _write(Path(arguments.json_out) if arguments.json_out else None,
           json.dumps(payload, indent=2))
    _write(Path(arguments.public_out) if arguments.public_out else None,
           json.dumps(public_projection(payload), indent=2))
    _write(Path(arguments.summary_out) if arguments.summary_out else None,
           json.dumps(summary, indent=2))
    _write(Path(arguments.md_out) if arguments.md_out else None, markdown)
    if arguments.print_markdown:
        print(markdown)
    return 0 if combined.successful else 1


def _command_microbench(arguments: argparse.Namespace) -> int:
    known = {benchmark.name for benchmark in microbench.BENCHMARKS}
    unknown = sorted(set(arguments.name or ()) - known)
    if unknown:
        raise SystemExit(
            f"unknown benchmark name(s): {', '.join(unknown)};"
            f" available: {', '.join(sorted(known))}"
        )
    try:
        result = microbench.run_microbenchmarks(
            iterations=arguments.iterations,
            names=arguments.name,
            sample_interval=arguments.sample_interval,
        )
    except ValueError as error:
        raise SystemExit(f"invalid measurement configuration: {error}") from None
    markdown = microbench.to_markdown(result)
    _write(Path(arguments.json_out) if arguments.json_out else None,
           json.dumps(result, indent=2))
    _write(Path(arguments.md_out) if arguments.md_out else None, markdown)
    if arguments.print_markdown:
        print(markdown)
    return 0


def _command_compare(arguments: argparse.Namespace) -> int:
    before = json.loads(Path(arguments.before).read_text(encoding="utf-8"))
    after = json.loads(Path(arguments.after).read_text(encoding="utf-8"))
    comparison = report.compare(before, after)
    markdown = report.compare_markdown(comparison)
    _write(Path(arguments.json_out) if arguments.json_out else None,
           json.dumps(comparison, indent=2))
    _write(Path(arguments.md_out) if arguments.md_out else None, markdown)
    if arguments.print_markdown:
        print(markdown)
    return 0


def _command_coverage(arguments: argparse.Namespace) -> int:
    """Re-judge recorded reports without repeating or editing them.

    Nothing about the input is written: the verdicts are derived from each
    report's own record, so a preserved measurement can be reassessed under the
    current criterion while its original bytes stay exactly as published.
    """
    entries = []
    for path in arguments.reports:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        meta = payload.get("meta") or {}
        entries.append({
            # The path is not reported: it names the account and the checkout.
            "input": {
                "label": meta.get("label"),
                "started_utc": meta.get("started_utc"),
                "schema_version": payload.get("schema_version"),
            },
            **completeness.reassess_report(payload),
        })
    result = {
        "criterion": completeness.CRITERION,
        "reports": entries,
        "complete": all(entry["coverage"]["complete"] for entry in entries),
    }
    markdown = _coverage_markdown(result)
    _write(Path(arguments.json_out) if arguments.json_out else None,
           json.dumps(result, indent=2))
    _write(Path(arguments.md_out) if arguments.md_out else None, markdown)
    if arguments.print_markdown:
        print(markdown, end="")
    return 0 if result["complete"] else 1


def _coverage_markdown(result: dict[str, object]) -> str:
    reports = result.get("reports") or []
    lines = [
        "# Host-sampling coverage reassessment",
        "",
        f"- Criterion: `{result.get('criterion')}`",
        "- The reassessed reports were read, never modified.",
        "",
        "| Run | Interval | Samples | Attempted | Window | Cadence | Max gap | Missed | Complete |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for entry in reports:
        coverage = entry["coverage"]
        label = (entry.get("input") or {}).get("label") or "unlabelled"
        attempted = coverage.get("attempted")
        lines.append(
            f"| `{label}` | {coverage.get('interval_seconds')} s"
            f" | {coverage.get('successful')}"
            f" | {attempted if attempted is not None else 'not recorded'}"
            f" | {coverage.get('window_seconds')} s"
            f" | {coverage.get('effective_cadence_seconds')} s"
            f" | {coverage.get('max_gap_seconds')} s"
            f" | {coverage.get('missed_observations')}"
            f" | {coverage.get('complete')} |"
        )
    failures = [entry for entry in reports if not entry["coverage"]["complete"]]
    if failures:
        lines += ["", "## Reasons", ""]
        for entry in failures:
            label = (entry.get("input") or {}).get("label") or "unlabelled"
            lines.append(f"- `{label}`: {entry['coverage'].get('explanation')}")
    limitations = sorted({text for entry in reports for text in entry.get("limitations") or ()})
    if limitations:
        lines += ["", "## Limitations of the reassessment", ""]
        lines += [f"- {text}" for text in limitations]
    return "\n".join(lines) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="deskmate-test-perf",
        description="Performance qualification for the portable test suite.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    run = subparsers.add_parser("run", help="run an instrumented test profile")
    run.add_argument("--profile", default="portable", choices=sorted(PROFILES))
    run.add_argument("--module", help="single test module (focused profile)")
    run.add_argument("--test", help="single dotted test id")
    run.add_argument("--start", default=DEFAULT_START, help="discovery directory")
    run.add_argument("--source", default=".",
                     help="checkout whose revision and import origin describe this run")
    run.add_argument("--label", default="", help="free-form label for this measurement")
    run.add_argument("--repeat", type=int, default=None,
                     help="override profile repetitions (positive integer)")
    run.add_argument("--top", type=int, default=25, help="rows in the ranking")
    run.add_argument("--trace-git-commands", action="store_true",
                     help="count the Git subcommand of every spawn (implies tracing)")
    run.add_argument("--trace-processes", action="store_true",
                     help="record subprocess spawn latency and Git calls per test")
    run.add_argument("--sample-tests", action="store_true",
                     help="record a host sample per test (adds a few milliseconds each)")
    run.add_argument("--sample-interval", type=float, default=5.0,
                     help="seconds between background host samples (positive)")
    run.add_argument("--verbosity", type=int, default=1, choices=(0, 1, 2))
    run.add_argument("--progress-file",
                     help="overwrite this file with the test currently running "
                          "(diagnostics for a blocked suite; not a measurement)")
    run.add_argument("--json-out", help="write the machine-readable run report (private)")
    run.add_argument("--public-out",
                     help="write the sanitized projection of the run report (publishable)")
    run.add_argument("--summary-out", help="write the derived summary as JSON")
    run.add_argument("--md-out", help="write the markdown summary")
    run.add_argument("--print-markdown", action="store_true", help="print the markdown summary")
    run.add_argument("--list-profiles", action="store_true", help="list available profiles")
    run.set_defaults(handler=_command_run)

    bench = subparsers.add_parser("microbench", help="run bounded host microbenchmarks")
    bench.add_argument("--iterations", type=int, default=8)
    bench.add_argument("--name", action="append", help="restrict to a named benchmark")
    bench.add_argument("--sample-interval", type=float, default=5.0)
    bench.add_argument("--json-out")
    bench.add_argument("--md-out")
    bench.add_argument("--print-markdown", action="store_true")
    bench.set_defaults(handler=_command_microbench)

    comparison = subparsers.add_parser("compare", help="compare two run reports")
    comparison.add_argument("--before", required=True)
    comparison.add_argument("--after", required=True)
    comparison.add_argument("--json-out")
    comparison.add_argument("--md-out")
    comparison.add_argument("--print-markdown", action="store_true")
    comparison.set_defaults(handler=_command_compare)

    coverage = subparsers.add_parser(
        "coverage", help="re-judge host-sampling coverage of recorded reports")
    coverage.add_argument("reports", nargs="+",
                          help="run report JSON files to reassess (they are not modified)")
    coverage.add_argument("--json-out")
    coverage.add_argument("--md-out")
    coverage.add_argument("--print-markdown", action="store_true")
    coverage.set_defaults(handler=_command_coverage)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    arguments = parser.parse_args(list(sys.argv[1:] if argv is None else argv))
    return int(arguments.handler(arguments))


if __name__ == "__main__":
    raise SystemExit(main())
