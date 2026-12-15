#!/usr/bin/env python3
"""Execute representative reduced selections through the real selected-scope runner.

The pull request that introduces selective routing changes CI infrastructure, so
its own hosted run executes the full suite. That proves the full path and says
nothing about the reduced one: only running a classified selection through
``tools/run_ci_selection.py`` shows that its modules import, discover and pass.

This harness builds manifests with the production classifier, then executes them
in a real subprocess and records what actually ran: exit status, the unittest
count, the selected and omitted module counts, and the wall time. It also runs
the refusal paths (full-suite fallback, malformed manifest) to show they fail
closed rather than reporting an empty success.

Usage::

    python tools/qualify_selected_execution.py [--output PATH] [--only NAME]

The output is sanitized JSON evidence: no environment paths beyond the platform
and interpreter version, no credentials.
"""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import ci_scope  # noqa: E402

RUNNER = "tools/run_ci_selection.py"
RAN = re.compile(r"^Ran (\d+) tests? in ", re.MULTILINE)

CALENDAR_SOURCE = "src/deskmate_formats/calendar/personal.py"
DRAW_SOURCE = "src/deskmate_formats/draw.py"
TELECOM_TEST = "tests/portable/test_telecom_fatdisk.py"
PROSE_DOCUMENT = "docs/research/ci-opt-003-selective-testing-20261207.md"
FALLBACK_PATHS = (CALENDAR_SOURCE, "pyproject.toml")
REPLAY_CASES = ROOT / "docs/ci/selection-replay-cases.json"


def article_source() -> str:
    """Return one documentation source the reference site publishes."""
    sources = sorted(
        path for path in ci_scope.page_sources(ROOT)
        if path.startswith("docs/") and path.endswith(".md")
        and not ci_scope.is_site_path(path)
    )
    if not sources:  # pragma: no cover - the repository publishes pages
        raise SystemExit("no published documentation source in the page map")
    return sources[0]


def metadata_document() -> str:
    """Return the inert metadata path from the reviewed replay cases."""
    cases = json.loads(REPLAY_CASES.read_text(encoding="utf-8"))["cases"]
    for case in cases:
        if case.get("id") != "path-set-inert-documentation-metadata":
            continue
        for path in case.get("paths", []):
            if path.startswith("docs/") and path.endswith(".json"):
                return path
    raise SystemExit("no inert documentation metadata path in replay cases")


def scenarios() -> list[dict]:
    return [
        {
            "name": "documentation-prose",
            "paths": [PROSE_DOCUMENT],
            "expect": "selected",
        },
        {
            "name": "documentation-article",
            "paths": [article_source()],
            "expect": "selected",
        },
        {
            "name": "documentation-metadata",
            "paths": [metadata_document()],
            "expect": "selected",
        },
        {
            "name": "calendar-format",
            "paths": [CALENDAR_SOURCE],
            "expect": "selected",
        },
        {
            # Draw passed a hosted qualification at 217047b, was withdrawn on
            # 2026-12-13, and was requalified by CI-OPT-005 after the CI-OPT-004
            # import-origin correction.
            "name": "draw-format",
            "paths": [DRAW_SOURCE],
            "expect": "selected",
        },
        {
            "name": "changed-test-reverse-dependency",
            "paths": [TELECOM_TEST],
            "expect": "selected",
            "required_modules": [
                "tests.portable.test_telecom_fatdisk",
                "tests.portable.test_telecom_verify_transfer",
            ],
        },
        {
            "name": "conservative-full-fallback",
            "paths": list(FALLBACK_PATHS),
            "expect": "full-refused",
        },
        {
            "name": "malformed-manifest",
            "manifest_text": "{not json",
            "expect": "refused",
        },
        {
            # A qualified category whose manifest drops the omitted list no
            # longer accounts for every portable module, so validation refuses it
            # before the runner starts.
            "name": "inconsistent-manifest",
            "paths": [DRAW_SOURCE],
            "override": {"selection": {"omitted": []}},
            "expect": "validate-refused",
        },
    ]


def revision() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True,
        check=True,
    )
    return result.stdout.strip()


def _count(label: str, text: str) -> int:
    return text.count(f"  {label}: ")


def validate(manifest_path: Path, head: str) -> subprocess.CompletedProcess[str]:
    """Run the required-context manifest validation the workflow runs first."""
    environment = dict(os.environ)
    environment.update({
        "EVENT_NAME": "pull_request",
        "MANIFEST_PATH": str(manifest_path),
        "EXPECTED_PORTABLE": "true",
        "GITHUB_SHA": head,
    })
    environment.pop("GITHUB_OUTPUT", None)
    return subprocess.run(
        [sys.executable, "tools/ci_scope.py", "validate"],
        cwd=ROOT, capture_output=True, text=True,
        encoding="utf-8", errors="replace", env=environment,
    )


def run_scenario(scenario: dict, manifest_path: Path, head: str) -> dict:
    validation = validate(manifest_path, head)
    record = {
        "name": scenario["name"],
        "changed_paths": list(scenario.get("paths", [])),
        "validation_exit_code": validation.returncode,
        "validation_problems": [
            line for line in validation.stderr.splitlines()
            if line.startswith("Selection manifest invalid")
        ][:5],
        "exit_code": None,
        "tests_run": 0,
        "selected_lines": 0,
        "omitted_lines": 0,
        "duration_seconds": 0.0,
        "failure_lines": [],
        "output_tail": "",
    }
    if scenario["expect"] == "validate-refused":
        return record
    started = time.monotonic()
    completed = subprocess.run(
        [sys.executable, RUNNER, "--manifest", str(manifest_path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=dict(os.environ),
    )
    record.update({
        "exit_code": completed.returncode,
        "tests_run": int(match.group(1)) if (match := RAN.search(completed.stderr)) else 0,
        "selected_lines": _count("selected", completed.stdout),
        "omitted_lines": _count("omitted", completed.stdout),
        "duration_seconds": round(time.monotonic() - started, 1),
        "failure_lines": [
            line for line in completed.stderr.splitlines()
            if line.startswith(("FAILED (", "ModuleNotFoundError", "ImportError"))
        ][:5],
        "output_tail": "\n".join(completed.stderr.splitlines()[-6:]),
    })
    return record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--only", action="append", default=[])
    arguments = parser.parse_args(argv)

    head = revision()
    directory = Path(tempfile.mkdtemp(prefix="ci-opt-003-qualification-"))
    records: list[dict] = []
    ok = True
    for scenario in scenarios():
        if arguments.only and scenario["name"] not in arguments.only:
            continue
        manifest_path = directory / f"{scenario['name']}.json"
        if "manifest_text" in scenario:
            manifest_path.write_text(scenario["manifest_text"], encoding="utf-8")
            manifest = None
        else:
            manifest = ci_scope.build_manifest(
                event="pull_request",
                paths=set(scenario["paths"]),
                revision=head,
                root=ROOT,
                generated_at=datetime.now(timezone.utc).strftime(
                    "%Y-%m-%dT%H:%M:%SZ"),
            )
            if "override" in scenario:  # a manifest the validator must refuse
                manifest["selection"].update(scenario["override"]["selection"])
            manifest_path.write_text(
                json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        record = run_scenario(scenario, manifest_path, head)
        if manifest is None:
            record["category"] = None
            record["mode"] = None
            record["selected_modules"] = None
            record["omitted_modules"] = None
            expected_exit = 1
        else:
            selection = manifest["selection"]
            record["category"] = manifest["classification"]["category"]
            record["mode"] = selection["mode"]
            record["selected_modules"] = len(selection["modules"])
            record["omitted_modules"] = len(selection["omitted"])
            if scenario["expect"] == "selected":
                expected_exit = 0
            else:
                expected_exit = 1
        record["expectation"] = scenario["expect"]
        required = scenario.get("required_modules", [])
        record["required_modules_present"] = [
            name for name in required
            if manifest is not None and name in manifest["selection"]["modules"]
        ]
        problems = []
        # A malformed or inconsistent manifest must fail validation, whether the
        # scenario calls that a refusal or a validation refusal. A full-suite
        # manifest is valid and is refused by the runner instead.
        expected_validation = (
            1 if scenario["expect"] in ("refused", "validate-refused") else 0
        )
        if record["validation_exit_code"] != expected_validation:
            problems.append(
                f"validation exit {record['validation_exit_code']}, expected "
                f"{expected_validation}")
        if scenario["expect"] != "validate-refused" and record["exit_code"] != expected_exit:
            problems.append(
                f"exit {record['exit_code']}, expected {expected_exit}")
        if scenario["expect"] == "hosted-unqualified":
            # The reduction is withheld, not activated: the required context runs
            # the whole suite and the manifest records the candidate closure.
            if record["mode"] != ci_scope.FULL_SELECTION:
                problems.append(
                    f"expected the full suite, got {record['mode']!r}")
            withheld = (
                (manifest["selection"].get("qualification") or {})
                .get("candidate") or {}
            )
            if not withheld.get("modules"):
                problems.append("no withheld candidate selection was recorded")
            record["withheld_candidate_modules"] = len(
                withheld.get("modules") or [])
        if scenario["expect"] == "selected":
            if record["selected_lines"] != record["selected_modules"]:
                problems.append("selected module count does not match the manifest")
            if record["omitted_lines"] != record["omitted_modules"]:
                problems.append("omitted module count does not match the manifest")
            if record["tests_run"] <= 0:
                problems.append("no test executed")
            if len(record["required_modules_present"]) != len(required):
                problems.append("a required module is missing from the selection")
        record["problems"] = problems
        ok = ok and not problems
        records.append(record)
        print(
            f"{record['name']:<32} mode={record['mode']!s:<24} "
            f"exit={record['exit_code']} tests={record['tests_run']:>3} "
            f"selected={record['selected_lines']:>3} "
            f"omitted={record['omitted_lines']:>3} "
            f"{'OK' if not problems else 'PROBLEM: ' + '; '.join(problems)}"
        )
        for line in record["failure_lines"]:
            print(f"    {line}")

    evidence = {
        "schema_version": 1,
        "generator": "tools/qualify_selected_execution.py",
        "generated_at_utc": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "source_revision": head,
        "platform": platform.platform(),
        "python_version": platform.python_version(),
        "interpreter": f"CPython {platform.python_version()}",
        "runner": RUNNER,
        "scenarios": records,
        "all_expectations_met": ok,
        "limitations": [
            "One host only: this qualification executed the selected scope on the "
            "platform above in the single interpreter version recorded. It does "
            "not qualify the other required context (the hosted matrix runs it).",
            "Reduced routing remains disabled for hosted runs until the required "
            "contexts have executed a validated selected selection on a real pull "
            "request; see docs/ci/hosted-qualification-procedure.md.",
        ],
    }
    if arguments.output:
        arguments.output.parent.mkdir(parents=True, exist_ok=True)
        arguments.output.write_text(
            json.dumps(evidence, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        print(f"Wrote {arguments.output}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
