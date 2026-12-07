#!/usr/bin/env python3
"""Run exactly the portable modules a validated selection manifest names.

The required context downloads and validates the manifest before this runs.
This script is the execution side of that contract: it refuses a manifest that
was not already validated as a reduced selection, refuses a module the manifest
does not name or that does not exist at this revision, and reports what it ran
and what it intentionally omitted. It never decides a scope of its own.

Usage::

    python tools/run_ci_selection.py [--manifest PATH]

Exit status is the unittest run's. A missing or inconsistent manifest exits 1
without running any test, so a required context cannot pass having run nothing
while claiming a selection.
"""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

DEFAULT_MANIFEST_PATH = "ci-selection/selection-manifest.json"
SELECTED_SELECTION = "selected-portable-modules"
ROOT = Path(__file__).resolve().parents[1]


def _summary(text: str) -> None:
    target = os.getenv("GITHUB_STEP_SUMMARY")
    if not target:
        return
    with Path(target).open("a", encoding="utf-8") as stream:
        stream.write(text if text.endswith("\n") else text + "\n")


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    manifest_path = Path(
        os.getenv("MANIFEST_PATH") or DEFAULT_MANIFEST_PATH
    )
    if arguments:
        if len(arguments) == 2 and arguments[0] == "--manifest":
            manifest_path = Path(arguments[1])
        else:
            print(f"Unknown argument(s): {' '.join(arguments)}", file=sys.stderr)
            return 2
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(f"Selection manifest unavailable: {error}", file=sys.stderr)
        return 1
    selection = manifest.get("selection") if isinstance(manifest, dict) else None
    if not isinstance(selection, dict):
        print("Selection manifest has no selection; refusing to run", file=sys.stderr)
        return 1
    if selection.get("mode") != SELECTED_SELECTION:
        # A full or site-only selection has its own step. Running this one with
        # such a manifest would either duplicate the suite or run nothing, and
        # neither is what the required context reported.
        print(
            f"Selection mode is {selection.get('mode')!r}, not "
            f"{SELECTED_SELECTION!r}; refusing to run the selected-scope step",
            file=sys.stderr,
        )
        return 1

    modules = selection.get("modules")
    if not isinstance(modules, list) or not modules:
        print("Selection names no modules; refusing to run", file=sys.stderr)
        return 1
    paths = []
    for module in modules:
        if not isinstance(module, str) or not module.startswith("tests.portable."):
            print(f"Refusing unexpected module reference {module!r}", file=sys.stderr)
            return 1
        path = ROOT / (module.replace(".", "/") + ".py")
        if not path.is_file():
            print(f"Selected module does not exist: {module}", file=sys.stderr)
            return 1
        paths.append(path.relative_to(ROOT).as_posix())

    omitted = selection.get("omitted") or []
    classification = manifest.get("classification") or {}
    print(
        f"Selected scope: {len(modules)} of "
        f"{len(modules) + len(omitted)} portable modules "
        f"(rule {selection.get('rule')}; category "
        f"{classification.get('category')})"
    )
    for path in paths:
        print(f"  selected: {path}")
    for path in omitted:
        print(f"  omitted:  {path}")
    _summary(
        "### Portable tests executed\n\n"
        f"- Selection mode: `{selection.get('mode')}`"
        f" (rule `{selection.get('rule')}`)\n"
        f"- Category: `{classification.get('category')}`\n"
        f"- Executed {len(modules)} module(s); omitted {len(omitted)} under the "
        "approved selection rule.\n"
    )

    completed = subprocess.run(
        [sys.executable, "-m", "unittest", "-v", *modules],
        cwd=ROOT,
    )
    return completed.returncode


if __name__ == "__main__":
    sys.exit(main())
