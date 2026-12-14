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

* a path entry added by a test import that resolves inside ``<root>/src``, which
  includes inserting a directory the run already has, because that reorders the
  path;
* a package that resolves inside the checkout but outside ``<root>/src``, which
  is a checkout-root or portable-directory shadow;
* a package outside the checkout that is not the file of an installed
  distribution, which has no verified origin;
* an origin that changes during the import sequence;
* an origin that appears during the import sequence from an undeclared checkout
  path entry (that is, ``<root>/src`` was not already on the inherited path);
* an import that raises, because discovery would fail on it too.

The origin kind is ``installed`` only when the package resolves to the file of an
installed distribution in a ``site-packages`` directory of this interpreter,
``checkout`` when it resolved from ``<root>/src`` because that entry was already
on the inherited path, ``checkout-shadow`` for a checkout copy outside
``<root>/src``, ``external`` for a copy outside the checkout that is not that
installed file, and ``absent`` when it did not resolve at all. A ``checkout``
origin is a declared checkout run, not an installed-package qualification:
evidence must say which one it measured. ``installed_origin_verified`` is true
only when every order is qualified with an ``installed`` origin.

Output a test module prints while it is imported goes to stderr, so it cannot
corrupt the machine-readable report on stdout.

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
from collections import Counter
import contextlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PORTABLE_DIRECTORY = "tests/portable"
SCHEMA_VERSION = 1
SOURCE_DIRECTORY = "src"
INSTALLED_DISTRIBUTION = "deskmate-formats"
SITE_DIRECTORIES = ("site-packages", "dist-packages")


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


def path_entries() -> list[str]:
    """Return the current ``sys.path`` as normalized entries, with duplicates."""
    return [normalized(entry) for entry in sys.path]


def added_entries(before: list[str], after: list[str]) -> list[str]:
    """Return the entries an import added, counting repeats.

    Membership alone is not enough: a module that inserts a directory the run
    already has adds no new distinct entry but does reorder the path, so the
    extra copy must be reported.
    """
    remaining = Counter(before)
    added = []
    for entry in after:
        if remaining[entry]:
            remaining[entry] -= 1
        else:
            added.append(entry)
    return added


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


def installed_package_file(distribution_name: str = INSTALLED_DISTRIBUTION) -> str | None:
    """Return this interpreter's installed ``deskmate_formats/__init__.py``."""
    from importlib import metadata

    try:
        distribution = metadata.distribution(distribution_name)
        located = Path(distribution.locate_file("deskmate_formats/__init__.py"))
    except Exception:  # not installed, or metadata that cannot be read
        return None
    try:
        return str(located.resolve())
    except OSError:  # pragma: no cover - an unreadable install is not verified
        return str(located)


def in_site_packages(path: str) -> bool:
    """Return True when ``path`` sits in a ``site-packages`` of this interpreter."""
    try:
        parts = Path(path).resolve().parts
    except OSError:  # pragma: no cover - an unresolvable path is not verified
        parts = Path(path).parts
    return any(part in SITE_DIRECTORIES for part in parts)


def probe(root: Path, directory: str, modules: list[str]) -> dict:
    """Import the modules in order and record paths, origins and failures.

    Output printed while a module is imported is sent to stderr: the report on
    stdout must stay machine readable whatever a collection module prints.
    """
    import importlib

    start_path = path_entries()
    try:
        with contextlib.redirect_stdout(sys.stderr):
            importlib.import_module("deskmate_formats")
        absent_reason = None
    except Exception as error:  # a missing installation is a reported state
        absent_reason = f"{type(error).__name__}: {error}"
    start_origin = _package_origin()
    records = []
    for name in modules:
        before_path = path_entries()
        before_origin = _package_origin()
        error = None
        try:
            with contextlib.redirect_stdout(sys.stderr):
                importlib.import_module(name)
        except (Exception, SystemExit) as failure:
            error = f"{type(failure).__name__}: {failure}"
        after_path = path_entries()
        after_origin = _package_origin()
        records.append({
            "module": name,
            "ok": error is None,
            "error": error,
            "added_path_entries": added_entries(before_path, after_path),
            "removed_path_entries": added_entries(after_path, before_path),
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


def classify_origin(root: Path, origin: str | None, package_file: str | None) -> str:
    """Name where the package came from, and refuse to guess the installation.

    The verified installation is checked first, because the documented setup puts
    a virtual environment inside the checkout (``.venv``): that installation is
    genuine even though it sits under the checkout root. A checkout-root or
    portable-directory copy is still a shadow, because it is not the file the
    distribution reports.
    """
    if origin is None:
        return "absent"
    if (package_file is not None
            and normalized(origin) == normalized(package_file)
            and in_site_packages(origin)):
        return "installed"
    if inside(origin, root / SOURCE_DIRECTORY):
        return "checkout"
    if inside(origin, root):
        return "checkout-shadow"
    return "external"


def evaluate(root: Path, result: dict, declared_installation: Path | None = None) -> dict:
    """Decide whether one probe order kept a single, declared test origin.

    ``declared_installation`` lets a test name the installed file it built; a real
    run reads it from this interpreter's distribution metadata.
    """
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
    package_file = (str(declared_installation) if declared_installation is not None
                    else installed_package_file())
    origin_kind = classify_origin(root, origin, package_file)
    package_shadows = [] if origin_kind != "checkout-shadow" else [{"origin": origin}]
    unattributed = [] if origin_kind != "external" else [
        {"origin": origin, "installed_package_file": package_file}]
    qualified = not (contaminating or origin_changes or undeclared or import_failures
                     or package_shadows or unattributed)
    return {
        "modules": len(result["imports"]),
        "origin": origin,
        "origin_kind": origin_kind,
        "installed_package_file": package_file,
        "package_shadows": package_shadows,
        "unattributed_origin": unattributed,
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
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise SystemExit(
            f"The origin probe report is not JSON: {error}\n{completed.stdout.strip()}"
        ) from error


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
    parser.add_argument("--installed-file", type=Path, help=argparse.SUPPRESS)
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
        verdict = evaluate(root, raw, arguments.installed_file)
        reports.append({"order": label, "verdict": verdict,
                        "start_origin": raw["start_origin"],
                        "installation_absent_reason": raw["installation_absent_reason"]})
        print(f"{label}: {verdict['modules']} modules, origin "
              f"{verdict['origin_kind']}, "
              f"{'qualified' if verdict['qualified'] else 'NOT qualified'}")
        for entry in verdict["contaminating_path_entries"]:
            print(f"  contaminating: {entry['module']} added {entry['entry']}")
        for shadow in verdict["package_shadows"]:
            print(f"  package shadow inside the checkout: {shadow['origin']}")
        for entry in verdict["unattributed_origin"]:
            print(f"  unverified origin {entry['origin']} (installed package file: "
                  f"{entry['installed_package_file']})")
        for change in verdict["origin_changes"]:
            print(f"  origin changed after {change['module']}: {change['origin']}")

    origins = {report["start_origin"] for report in reports}
    consistent = len(origins) == 1
    if not consistent:
        print("Origin differs between import orders: " + ", ".join(sorted(
            "absent" if origin is None else origin for origin in origins)))
    qualified = consistent and all(report["verdict"]["qualified"] for report in reports)
    installed = bool(reports) and qualified and all(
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
            "An installed origin means the run exercised the file of an installed "
            "distribution, and installed_origin_verified is true only when every "
            "order is qualified with that origin. A checkout origin came from an "
            "inherited PYTHONPATH entry and is a source run, not installed-package "
            "qualification. A checkout shadow and an external copy are neither."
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
