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
import subprocess
import sys

import ci_scope

ROOT = Path(__file__).resolve().parents[1]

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


def selection_for(path: str) -> list[str]:
    manifest = ci_scope.build_manifest(
        event="pull_request", paths={path}, revision="0" * 40, root=ROOT,
        generated_at="2026-12-07T00:00:00Z",
    )
    selection = manifest["selection"]
    if selection["mode"] != ci_scope.SELECTED_SELECTION:
        raise SystemExit(
            f"{path} did not produce a reduced selection: {selection['mode']}"
        )
    return selection["modules"]


def run(modules: list[str], timeout: int) -> dict:
    environment = dict(os.environ)
    environment["PYTHONPATH"] = str(ROOT / "src")
    try:
        completed = subprocess.run(
            [sys.executable, "-m", "unittest", *modules],
            cwd=ROOT, capture_output=True, text=True, env=environment,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as expired:
        # A mutation that hangs the selected suite is a detected defect, but it is
        # recorded as a timeout rather than as a clean failure so the distinction
        # survives into the evidence.
        return {
            "returncode": None,
            "timed_out": True,
            "output_tail": (expired.stderr or "")[-400:],
        }
    return {
        "returncode": completed.returncode,
        "timed_out": False,
        "output_tail": "\n".join(completed.stderr.strip().splitlines()[-6:]),
    }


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
        modules = selection_for(control["path"])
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
        detected = bool(
            baseline["returncode"] == 0
            and (mutated["timed_out"] or mutated["returncode"] != 0)
        )
        restored = path.read_bytes() == original
        if not (detected and restored):
            failed += 1
        results.append({
            "id": control["id"],
            "group": control["group"],
            "changed_path": control["path"],
            "mutation": {"find": control["find"], "replace": control["replace"]},
            "defect": control["defect"],
            "selected_module_count": len(modules),
            "baseline": baseline,
            "mutated": mutated,
            "restored": restored,
            "disposition": "detected" if detected and restored else "missed",
        })
        print(
            f"{control['id']:32s} modules={len(modules):3d} "
            f"baseline={baseline['returncode']} mutated={mutated['returncode']} "
            f"{results[-1]['disposition']}"
        )
    output = {
        "schema_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        ),
        "generator": "tools/ci_selection_mutation_check.py",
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
