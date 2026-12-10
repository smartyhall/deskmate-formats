#!/usr/bin/env python3
"""Run exactly the portable modules a validated selection manifest names.

The required context downloads and validates the manifest before this runs.
This script is the execution side of that contract: it refuses a manifest that
was not already validated as a reduced selection, refuses a module the manifest
does not name or that does not exist at this revision, and reports what it ran
and what it intentionally omitted. It never decides a scope of its own.

Discovery import semantics
--------------------------
``python -m unittest discover -s tests/portable`` puts ``tests/portable`` on
``sys.path`` and imports each module by its *bare* name (``test_calendar``).
Portable tests rely on that: they import sibling helpers (``synthetic``,
``calendar_corpus``) and each other (``from test_telecom_fatdisk import
build_image``) without a package prefix. Loading ``tests.portable.test_calendar``
instead leaves those imports unresolvable, and a module that a sibling imports
bare would then exist under two identities, so its tests would run twice.

This runner therefore executes ``python -m unittest -v <bare names...>`` from the
repository root with ``tests/portable`` and the root on ``PYTHONPATH``: the same
top-level modules, the same helper imports, one identity per module. Only the
validated module list is passed, so the executed inventory is the selected one.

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
import re
import subprocess
import sys

DEFAULT_MANIFEST_PATH = "ci-selection/selection-manifest.json"
SELECTED_SELECTION = "selected-portable-modules"
PORTABLE_DIRECTORY = "tests/portable"
ROOT = Path(__file__).resolve().parents[1]
MODULE_REFERENCE = re.compile(r"tests\.portable\.([A-Za-z_][A-Za-z0-9_]*)")


def _summary(text: str) -> None:
    target = os.getenv("GITHUB_STEP_SUMMARY")
    if not target:
        return
    with Path(target).open("a", encoding="utf-8") as stream:
        stream.write(text if text.endswith("\n") else text + "\n")


def bare_module(module: object) -> str | None:
    """Return the discovery identity of a manifest module, or None.

    Discovery imports ``tests/portable/test_calendar.py`` as ``test_calendar``,
    not as ``tests.portable.test_calendar``, and the runner must reproduce that
    identity: it is what makes a sibling's ``import test_calendar`` resolve to
    the module the loader already imported instead of a second copy of it.
    """
    if not isinstance(module, str):
        return None
    match = MODULE_REFERENCE.fullmatch(module)
    return match.group(1) if match is not None else None


def execution_environment() -> dict[str, str]:
    """Return the child environment discovery would have established.

    ``tests/portable`` comes first so a bare sibling helper resolves to the
    portable directory itself. The repository root follows, for the ``tools``
    namespace the portable contract tests import. Any ``PYTHONPATH`` the job set
    (an editable source tree, for example) is preserved after both.
    """
    environment = dict(os.environ)
    entries = [str(ROOT / PORTABLE_DIRECTORY), str(ROOT)]
    inherited = environment.get("PYTHONPATH")
    if inherited:
        # A relative entry (``PYTHONPATH=src``) is written relative to the
        # repository root, so it is resolved there rather than against whatever
        # directory this process happens to run from.
        entries.extend(
            entry if not entry or os.path.isabs(entry) else str(ROOT / entry)
            for entry in inherited.split(os.pathsep)
        )
    environment["PYTHONPATH"] = os.pathsep.join(entries)
    return environment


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
    names: list[str] = []
    paths: list[str] = []
    for module in modules:
        name = bare_module(module)
        if name is None:
            print(f"Refusing unexpected module reference {module!r}", file=sys.stderr)
            return 1
        path = ROOT / PORTABLE_DIRECTORY / f"{name}.py"
        if not path.is_file():
            print(f"Selected module does not exist: {module}", file=sys.stderr)
            return 1
        names.append(name)
        paths.append(path.relative_to(ROOT).as_posix())
    repeated = sorted({name for name in names if names.count(name) > 1})
    if repeated:
        # Two references to one module would run its tests twice and report a
        # scope the validator did not approve.
        print(
            "Selection repeats module identities: " + ", ".join(repeated),
            file=sys.stderr,
        )
        return 1

    omitted = selection.get("omitted") or []
    classification = manifest.get("classification") or {}
    print(
        f"Selected scope: {len(names)} of "
        f"{len(names) + len(omitted)} portable modules "
        f"(rule {selection.get('rule')}; category "
        f"{classification.get('category')})"
    )
    print(
        "Import environment: bare module names from "
        f"{PORTABLE_DIRECTORY} (unittest discovery identity), repository root on "
        "the path for installed and source modules"
    )
    for path in paths:
        print(f"  selected: {path}")
    for entry in omitted:
        name = bare_module(entry)
        path = f"{PORTABLE_DIRECTORY}/{name}.py" if name else str(entry)
        print(f"  omitted:  {path}")
    _summary(
        "### Portable tests executed\n\n"
        f"- Selection mode: `{selection.get('mode')}`"
        f" (rule `{selection.get('rule')}`)\n"
        f"- Category: `{classification.get('category')}`\n"
        f"- Executed {len(names)} module(s); omitted {len(omitted)} under the "
        "approved selection rule.\n"
    )

    try:
        completed = subprocess.run(
            [sys.executable, "-m", "unittest", "-v", *names],
            cwd=ROOT,
            env=execution_environment(),
        )
    except OSError as error:
        print(f"Unable to start the selected test run: {error}", file=sys.stderr)
        return 1
    return completed.returncode


if __name__ == "__main__":
    sys.exit(main())
