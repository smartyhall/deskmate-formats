#!/usr/bin/env python3
"""Check that importing portable tests cannot change where the package comes from.

A test run has a *test origin*: the copy of ``deskmate_formats`` the modules
actually execute. CI installs a built wheel and runs the suite from the
repository checkout, so the intended origin is the installation. A test module
that inserts ``<checkout>/src`` on ``sys.path`` at import time defeats that: the
first module to import the package then decides whether the run exercises the
wheel or the checkout, and the answer depends on import order.

This tool measures the property instead of assuming it. It imports portable test
modules by their discovery identity (bare name, ``tests/portable`` and the
repository root on the path, exactly as ``tools/run_ci_selection.py`` does),
records every path entry an import adds and the origin of ``deskmate_formats``
after each one, and fails on:

* a path entry added by a test import that resolves inside ``<root>/src``;
* an origin that changes during the import sequence;
* an origin that appears during the import sequence from an undeclared checkout
  path entry (that is, ``<root>/src`` was not already on the inherited path);
* an import that raises, because discovery would fail on it too.

The origin kind is reported as ``installed`` when the package resolved from
outside the checkout, ``checkout`` when it resolved from ``<root>/src`` because
that entry was already on the inherited path, and ``absent`` when it did not
resolve at all. A ``checkout`` origin is a declared checkout run, not an
installed-package qualification: evidence must say which one it measured.

Usage::

    python tools/check_test_origins.py                     # inventory order
    python tools/check_test_origins.py --orders inventory,reversed
    python tools/check_test_origins.py --module test_a --module test_b
    python tools/check_test_origins.py --json-out /tmp/origins.json

Exit status is 0 only when every requested order is qualified.
"""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PORTABLE_DIRECTORY = "tests/portable"
SCHEMA_VERSION = 1
SOURCE_DIRECTORY = "src"


def portable_modules(root: Path, directory: str) -> list[str]:
    """Return the bare module identities ``unittest`` discovery would import."""
    path = root / directory
    if not path.is_dir():
        return []
    return sorted(item.stem for item in path.glob("test_*.py"))


def normalized(path_entry: str) -> str:
    """Return one ``sys.path`` entry as an absolute path."""
    target = Path(path_entry or os.getcwd())
    try:
        return str(target.resolve())
    except OSError:  # pragma: no cover - an unresolvable entry is reported as written
        return str(target)


def inside(path: str, base: Path) -> bool:
    """Return True when ``path`` is inside ``base``."""
    try:
        Path(path).resolve().relative_to(base.resolve())
        return True
    except (ValueError, OSError):
        return False


def import_environment(root: Path, directory: str) -> dict[str, str]:
    """Return the child environment the selected-scope runner establishes."""
    environment = dict(os.environ)
    entries = [str(root / directory), str(root)]
    inherited = environment.get("PYTHONPATH")
    if inherited:
        entries.extend(
            entry if not entry or os.path.isabs(entry) else str(root / entry)
            for entry in inherited.split(os.pathsep)
        )
    environment["PYTHONPATH"] = os.pathsep.join(entries)
    return environment


def _package_origin() -> str | None:
    module = sys.modules.get("deskmate_formats")
    origin = getattr(module, "__file__", None)
    return None if origin is None else str(Path(origin).resolve())


def probe(root: Path, directory: str, modules: list[str]) -> dict:
    """Import the modules in order and record paths, origins and failures."""
    import importlib

    start_path = [normalized(entry) for entry in sys.path]
    try:
        importlib.import_module("deskmate_formats")
        absent_reason = None
    except Exception as error:  # a missing installation is a reported state
        absent_reason = f"{type(error).__name__}: {error}"
    start_origin = _package_origin()
    records = []
    for name in modules:
        before_path = [normalized(entry) for entry in sys.path]
        before_origin = _package_origin()
        error = None
        try:
            importlib.import_module(name)
        except (Exception, SystemExit) as failure:
            error = f"{type(failure).__name__}: {failure}"
        after_origin = _package_origin()
        added = [entry for entry in (normalized(item) for item in sys.path)
                 if entry not in before_path]
        records.append({
            "module": name,
            "ok": error is None,
            "error": error,
            "added_path_entries": added,
            "deskmate_formats_origin": after_origin,
            "origin_changed": before_origin != after_origin,
            "origin_appeared": before_origin is None and after_origin is not None,
        })
    return {
        "python": sys.version.split()[0],
        "root": str(root.resolve()),
        "portable_directory": directory,
        "start_path": start_path,
        "start_origin": start_origin,
        "installation_absent_reason": absent_reason,
        "imports": records,
        "end_origin": _package_origin(),
    }


def evaluate(root: Path, result: dict) -> dict:
    """Decide whether one probe order kept a single, declared test origin."""
    source = root / SOURCE_DIRECTORY
    declared = {normalized(entry) for entry in result["start_path"]}
    contaminating = []
    origin_changes = []
    undeclared = []
    import_failures = []
    for record in result["imports"]:
        if not record["ok"]:
            import_failures.append({"module": record["module"], "error": record["error"]})
        for entry in record["added_path_entries"]:
            if inside(entry, source):
                contaminating.append({"module": record["module"], "entry": entry})
                if normalized(entry) not in declared:
                    undeclared.append({"module": record["module"], "entry": entry})
        if record["origin_changed"]:
            origin_changes.append({
                "module": record["module"],
                "origin": record["deskmate_formats_origin"],
            })
    origin = result["end_origin"]
    if origin is None:
        origin_kind = "absent"
    elif inside(origin, source):
        origin_kind = "checkout"
    else:
        origin_kind = "installed"
    qualified = not (contaminating or origin_changes or undeclared or import_failures)
    return {
        "modules": len(result["imports"]),
        "origin": origin,
        "origin_kind": origin_kind,
        "contaminating_path_entries": contaminating,
        "undeclared_checkout_entries": undeclared,
        "origin_changes": origin_changes,
        "import_failures": import_failures,
        "qualified": qualified,
    }


def run_probe(root: Path, directory: str, modules: list[str], timeout: int) -> dict:
    """Run one probe order in a fresh interpreter and return its raw report."""
    command = [sys.executable, str(Path(__file__).resolve()), "--probe",
               "--root", str(root), "--portable-directory", directory]
    for name in modules:
        command.extend(["--module", name])
    completed = subprocess.run(
        command, cwd=str(root), env=import_environment(root, directory),
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout,
    )
    if completed.returncode != 0:
        raise SystemExit(
            "The origin probe failed to run: "
            f"{completed.returncode}\n{completed.stderr.strip()}"
        )
    return json.loads(completed.stdout)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=ROOT,
                        help="checkout root the portable directory belongs to")
    parser.add_argument("--portable-directory", default=PORTABLE_DIRECTORY)
    parser.add_argument("--module", action="append", default=[],
                        help="explicit import order; repeat for each module")
    parser.add_argument("--orders", default="inventory",
                        help="comma-separated orders: inventory and/or reversed")
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--probe", action="store_true", help=argparse.SUPPRESS)
    arguments = parser.parse_args(argv)

    root = arguments.root.resolve()
    directory = arguments.portable_directory
    if arguments.probe:
        result = probe(root, directory, arguments.module)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0

    inventory = portable_modules(root, directory)
    requested = [item.strip() for item in arguments.orders.split(",") if item.strip()]
    orders: list[tuple[str, list[str]]] = []
    if arguments.module:
        orders.append(("explicit", list(arguments.module)))
    for order in requested:
        if order == "inventory":
            orders.append(("inventory", list(inventory)))
        elif order == "reversed":
            orders.append(("reversed", list(reversed(inventory))))
        else:
            parser.error(f"unknown order {order!r}; use inventory or reversed")
    if not orders:
        parser.error("no order requested")

    reports = []
    for label, modules in orders:
        raw = run_probe(root, directory, modules, arguments.timeout)
        verdict = evaluate(root, raw)
        reports.append({"order": label, "verdict": verdict,
                        "start_origin": raw["start_origin"],
                        "installation_absent_reason": raw["installation_absent_reason"]})
        print(f"{label}: {verdict['modules']} modules, origin "
              f"{verdict['origin_kind']}, "
              f"{'qualified' if verdict['qualified'] else 'NOT qualified'}")
        for entry in verdict["contaminating_path_entries"]:
            print(f"  contaminating: {entry['module']} added {entry['entry']}")
        for change in verdict["origin_changes"]:
            print(f"  origin changed after {change['module']}: {change['origin']}")

    origins = {report["start_origin"] for report in reports}
    consistent = len(origins) == 1
    if not consistent:
        print("Origin differs between import orders: " + ", ".join(sorted(
            "absent" if origin is None else origin for origin in origins)))
    qualified = consistent and all(report["verdict"]["qualified"] for report in reports)
    installed = bool(reports) and all(
        report["verdict"]["origin_kind"] == "installed" for report in reports)

    document = {
        "tool": "check_test_origins",
        "schema_version": SCHEMA_VERSION,
        "root": str(root),
        "portable_directory": directory,
        "orders": reports,
        "origin_consistent_across_orders": consistent,
        "installed_origin_verified": installed,
        "qualified": qualified,
        "note": (
            "An installed origin means the run exercised an installed package. "
            "A checkout origin came from an inherited PYTHONPATH entry and is a "
            "source run, not installed-package qualification."
        ),
    }
    if arguments.json_out:
        arguments.json_out.write_text(
            json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("Origin of deskmate_formats: "
          + ", ".join(sorted({report["verdict"]["origin_kind"] for report in reports})))
    print("Test origins " + ("qualified" if qualified else "NOT qualified"))
    return 0 if qualified else 1


if __name__ == "__main__":
    sys.exit(main())
