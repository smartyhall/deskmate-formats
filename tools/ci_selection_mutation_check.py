#!/usr/bin/env python3
"""Check that a reduced selection detects a defect the full suite would detect.

For each control the tool derives the selection a changed module selects, runs
that selection unmutated (it must pass), applies a one-line semantic mutation,
runs the same selection again (it must fail) and restores the file. The mutation
is a real behavioural change to the module, not an artificial import error.

The check is deliberately narrow: it demonstrates detection for the module it
mutates, on this host and interpreter. It is not evidence that the omitted tests
add no value for other defects.

Usage::

    python tools/ci_selection_mutation_check.py --output /tmp/mutations.json
"""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import ci_scope
import ci_test_dependencies as dependencies
import run_ci_selection

ROOT = Path(__file__).resolve().parents[1]

_TAIL_LINES = 20
_TAIL_CHARS = 4000
_FAILURE_SUMMARY = re.compile(r"^FAILED \(([^)]*)\)", re.MULTILINE)

CONTROLS = (
    {
        "id": "corkboard-row-terminator",
        "group": "corkboard",
        "path": "src/deskmate_formats/corkboard.py",
        "find": "TERMINATOR = b'\\x0D'",
        "replace": "TERMINATOR = b'\\x0A'",
        "defect": "the stored row terminator becomes the byte the application drops",
    },
    {
        "id": "draw-palette-size",
        "group": "draw",
        "path": "src/deskmate_formats/draw.py",
        "find": "PALETTE_SIZE = 64",
        "replace": "PALETTE_SIZE = 65",
        "defect": "the stored palette size no longer matches the measured format",
    },
    {
        "id": "calendar-index-header-size",
        "group": "calendar",
        "path": "src/deskmate_formats/calendar/personal.py",
        "find": "INDEX_HEADER_SIZE = 0x28",
        "replace": "INDEX_HEADER_SIZE = 0x29",
        "defect": "the index header size no longer matches the measured record layout",
    },
)


def selection_for(path: str) -> tuple[list[str], bool]:
    """Return the closure the classifier derives, and whether it is qualified.

    A local mutation control needs the closure, not permission to activate it. A
    format group without a hosted qualification keeps the full suite in CI, so
    the classifier records its closure as a withheld candidate; the control still
    tests that closure and records that the category is not hosted-qualified.
    """
    manifest = ci_scope.build_manifest(
        event="pull_request", paths={path}, revision="0" * 40, root=ROOT,
        generated_at="2026-12-07T00:00:00Z",
    )
    selection = manifest["selection"]
    if selection["mode"] == ci_scope.SELECTED_SELECTION:
        return selection["modules"], True
    qualification = selection.get("qualification") or {}
    candidate = qualification.get("candidate") or {}
    modules = candidate.get("modules")
    if isinstance(modules, list) and modules:
        return modules, False
    raise SystemExit(
        f"{path} produced neither a selection nor a withheld candidate: "
        f"{selection['mode']}"
    )


def text_value(value: object) -> str:
    """Return captured output as text.

    ``subprocess.run(text=True)`` still hands ``TimeoutExpired`` byte strings on
    some interpreters. A byte value would make the evidence file unserialisable
    exactly when a timeout is the result worth recording, so every capture is
    decoded before it is stored.
    """
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return str(value)


def output_tail(value: object) -> str:
    """Return a bounded, text-only tail of captured output."""
    lines = text_value(value).strip().splitlines()[-_TAIL_LINES:]
    return "\n".join(lines)[-_TAIL_CHARS:]


def execute(
    command: list[str], timeout: int,
    environment: dict[str, str] | None = None,
) -> dict:
    """Run a command and return a JSON-serialisable result."""
    try:
        # The selected tests emit CP437 bytes. Decoding with the host locale
        # (cp1252 on this host) kills the reader thread and loses the output that
        # classifies the result, so decoding is explicit and lossy rather than
        # locale-dependent.
        completed = subprocess.run(
            command, cwd=ROOT, capture_output=True, text=True,
            encoding="utf-8", errors="replace",
            env=environment, timeout=timeout,
        )
    except subprocess.TimeoutExpired as expired:
        # A mutation that hangs the selected suite is a real finding, but it is
        # not the same finding as an assertion failure, so it is recorded as a
        # timeout rather than as a clean failure.
        return {
            "returncode": None,
            "timed_out": True,
            "output_tail": output_tail(expired.stderr or expired.stdout),
        }
    return {
        "returncode": completed.returncode,
        "timed_out": False,
        "output_tail": output_tail(completed.stderr),
    }


def outcome(result: dict) -> str:
    """Classify one run without conflating its failure modes."""
    if result.get("timed_out"):
        return "timeout"
    if result.get("returncode") == 0:
        return "passed"
    tail = result.get("output_tail") or ""
    if "ModuleNotFoundError" in tail or "No module named" in tail:
        return "unavailable-environment"
    match = _FAILURE_SUMMARY.search(tail)
    if match is not None and re.search(r"\bfailures=[1-9]\d*", match.group(1)):
        # One or more assertions failed. An unrelated error in the same run does
        # not hide that detection, but a run with errors only does not count.
        return "assertion-failure"
    return "execution-error"


def disposition(baseline: dict, mutated: dict | None) -> str:
    """Return a control's disposition from what the two runs actually did.

    ``detected`` means the unmutated selection passed and the mutated selection
    failed a relevant assertion. A timeout, an execution error or an import
    failure is recorded as itself: none of them demonstrates that an assertion
    caught the defect.
    """
    if mutated is None or outcome(baseline) != "passed":
        return "unavailable"
    found = outcome(mutated)
    if found == "assertion-failure":
        return "detected"
    if found == "passed":
        return "missed"
    return found


def run(modules: list[str], timeout: int) -> dict:
    # Same execution semantics as the selected-scope runner: bare module names,
    # with ``tests/portable`` on the path so portable sibling imports resolve.
    # Loading ``tests.portable.test_x`` here would exercise an import environment
    # no required context ever uses.
    names = [run_ci_selection.bare_module(module) for module in modules]
    if any(name is None for name in names):
        raise SystemExit(f"unexpected module reference in {modules!r}")
    environment = run_ci_selection.execution_environment()
    environment["PYTHONPATH"] = os.pathsep.join([
        environment["PYTHONPATH"], str(ROOT / "src"),
    ])
    return execute([sys.executable, "-m", "unittest", *names], timeout, environment)


class _DirectSelectionOnly(dependencies.DependencyGraph):
    """The previous behaviour: a changed test is selected but not a seed."""

    def required_tests(self, changed: list[str] | set[str]) -> set[str]:
        by_path = {path: name for name, path in self.tests.items()}
        changed = list(changed)
        plain = [path for path in changed if path not in by_path]
        required = super().required_tests(plain)
        required |= {by_path[path] for path in changed if path in by_path}
        return required


REVERSE_DEPENDENCY_CONTROL = {
    "id": "telecom-test-helper-consumer",
    "path": "tests/portable/test_telecom_fatdisk.py",
    "dependent": "test_telecom_verify_transfer",
    # A helper that writes the payload prefix and zeroes the rest: the provider's
    # own tests read five bytes, so they still pass, while the consumer, which
    # verifies a 28-byte payload digest, must fail.
    "find": "image[start:start + len(payload)] = payload",
    "replace": (
        "image[start:start + len(payload)] = payload[:5] + "
        "bytes(len(payload) - 5)"
    ),
    "defect": "the shared image builder truncates the payload after five bytes",
}


def reverse_dependency_control(timeout: int) -> dict:
    """Check that a changed test's importers are selected, and only because of it."""
    control = REVERSE_DEPENDENCY_CONTROL
    graph = dependencies.DependencyGraph(ROOT)
    modules = dependencies.selection_dotted(graph.required_tests([control["path"]]))
    removed = dependencies.selection_dotted(
        _DirectSelectionOnly(ROOT).required_tests([control["path"]])
    )
    selected = f"tests.portable.{control['dependent']}" in modules
    removed_selection = f"tests.portable.{control['dependent']}" not in removed
    path = ROOT / control["path"]
    original = path.read_bytes()
    needle = control["find"].encode("utf-8")
    replacement = control["replace"].encode("utf-8")
    result = {
        "id": control["id"],
        "changed_path": control["path"],
        "dependent": control["dependent"],
        "mutation": {"find": control["find"], "replace": control["replace"]},
        "defect": control["defect"],
        "selected_module_count": len(modules),
        "selection_includes_dependent": selected,
        "selection_without_reverse_dependencies_omits_dependent": removed_selection,
    }
    if needle not in original:
        result.update({
            "disposition": "unavailable",
            "reason": "mutation site not found; the helper changed under the control",
        })
        return result
    baseline = run(modules, timeout)
    removed_baseline = run(removed, timeout)
    try:
        path.write_bytes(original.replace(needle, replacement, 1))
        mutated = run(modules, timeout)
        mutated_without = run(removed, timeout)
    finally:
        path.write_bytes(original)
    found = disposition(baseline, mutated)
    # The control must fail when the reverse-dependency behaviour is removed:
    # without the dependent module in the selection the defect goes unseen.
    removal_matters = (
        removed_selection
        and outcome(removed_baseline) == "passed"
        and outcome(mutated_without) == "passed"
    )
    if found == "detected" and not removal_matters:
        # The mutation was caught, but not because of the behaviour under test.
        found = "control-invalid"
    restored = path.read_bytes() == original
    if not restored:
        found = "restore-failed"
    result.update({
        "baseline": baseline,
        "baseline_outcome": outcome(baseline),
        "mutated": mutated,
        "mutated_outcome": outcome(mutated),
        "without_reverse_dependencies": {
            "selection_includes_dependent": False,
            "baseline": removed_baseline,
            "baseline_outcome": outcome(removed_baseline),
            "mutated": mutated_without,
            "mutated_outcome": outcome(mutated_without),
        },
        "restored": restored,
        "detected": found == "detected",
        "removal_of_reverse_dependencies_misses_the_defect": removal_matters,
        "disposition": found,
    })
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--only", action="append", default=None)
    parser.add_argument("--timeout", type=int, default=900)
    arguments = parser.parse_args(argv)
    controls = [
        control for control in CONTROLS
        if arguments.only is None or control["id"] in arguments.only
    ]
    results = []
    failed = 0
    for control in controls:
        modules, hosted = selection_for(control["path"])
        path = ROOT / control["path"]
        # Bytes, not text: a text rewrite normalises line endings on a Windows
        # checkout with autocrlf, which would leave the control file modified.
        original = path.read_bytes()
        needle = control["find"].encode("utf-8")
        replacement = control["replace"].encode("utf-8")
        if needle not in original:
            results.append({
                "id": control["id"],
                "disposition": "unavailable",
                "reason": "mutation site not found; the module changed under the control",
            })
            failed += 1
            continue
        baseline = run(modules, arguments.timeout)
        mutated = None
        try:
            path.write_bytes(original.replace(needle, replacement, 1))
            mutated = run(modules, arguments.timeout)
        finally:
            path.write_bytes(original)
        found = disposition(baseline, mutated)
        restored = path.read_bytes() == original
        if not restored:
            found = "restore-failed"
        if found != "detected":
            failed += 1
        results.append({
            "id": control["id"],
            "group": control["group"],
            "changed_path": control["path"],
            "mutation": {"find": control["find"], "replace": control["replace"]},
            "defect": control["defect"],
            "selected_module_count": len(modules),
            "hosted_qualified": hosted,
            "baseline": baseline,
            "baseline_outcome": outcome(baseline),
            "mutated": mutated,
            "mutated_outcome": outcome(mutated) if mutated is not None else "not-run",
            "restored": restored,
            "disposition": found,
        })
        print(
            f"{control['id']:32s} modules={len(modules):3d} "
            f"baseline={baseline['returncode']} mutated={mutated['returncode']} "
            f"{results[-1]['disposition']}"
        )
    reverse = None
    if (arguments.only is None
            or REVERSE_DEPENDENCY_CONTROL["id"] in arguments.only):
        reverse = reverse_dependency_control(arguments.timeout)
        if reverse["disposition"] != "detected":
            failed += 1
        print(
            f"{reverse['id']:32s} modules={reverse['selected_module_count']:3d} "
            f"dependent={reverse['selection_includes_dependent']} "
            f"removal-misses={reverse.get('removal_of_reverse_dependencies_misses_the_defect')} "
            f"{reverse['disposition']}"
        )

    output = {
        "schema_version": 2,
        "generated_at_utc": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        ),
        "generator": "tools/ci_selection_mutation_check.py",
        "reverse_dependency_control": reverse,
        "limitations": (
            "One semantic mutation per format group, on this host and interpreter, "
            "against the selected set only. It demonstrates detection, not the "
            "absence of value in the omitted modules."
        ),
        "results": results,
    }
    Path(arguments.output).write_text(
        json.dumps(output, indent=2) + "\n", encoding="utf-8",
    )
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
