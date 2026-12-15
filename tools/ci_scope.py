#!/usr/bin/env python3
"""Classify GitHub Actions changes and explain every selection in a manifest.

This is intentionally a small, conservative classifier. Unknown, deleted, mixed,
unresolvable or shared changes run the full cross-platform portable suite.

Schema version 2 adds the CI-OPT-003 tiers. A diff may now select three things:

* the whole portable suite (T3, the default and the only answer for anything the
  classifier is not confident about);
* the tests that consume documentation (tier A/B), for a change that is only
  documentation prose or a published reference article;
* the reverse import closure of one qualified file-format group (T1), for a
  change confined to that group's own modules and tests.

Every reduced selection is *recomputed* from the recorded changed paths when the
manifest is validated, and the required job runs exactly the modules the
manifest names. A manifest that is missing, empty, malformed, names an absent
module, disagrees with its own changed-path classification, or cannot account for
a mandatory check fails the required context. So does one that omits a contract
test, or that reduces coverage for an unknown, unclassified or fallback run.

Usage::

    python tools/ci_scope.py               # classify this event, write the manifest
    python tools/ci_scope.py validate      # fail closed on a bad selection manifest

Environment for classification: ``EVENT_NAME``, ``PR_BASE_SHA``, ``BEFORE_SHA``,
``GITHUB_SHA``, optional ``MANUAL_FULL`` (the dispatch override input),
``MANIFEST_PATH`` (default ``ci-selection/selection-manifest.json``) and
``GITHUB_OUTPUT``.

Environment for validation: ``MANIFEST_PATH``, ``EVENT_NAME``,
``EXPECTED_PORTABLE`` (the value the workflow gated on) and ``GITHUB_SHA``.
All three expectations are required: the validator is what a required check runs,
so a missing or empty gating output must fail it rather than mean "unspecified".
On success it republishes ``portable``, ``mode``, ``observer`` and ``mcp`` to
``GITHUB_OUTPUT``, and the required job gates its later steps on that validated
selection rather than on the raw job output.
"""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import ast
from datetime import datetime, timezone
import fnmatch
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import ci_test_dependencies as dependencies

SCHEMA_VERSION = 2
DEFAULT_MANIFEST_PATH = "ci-selection/selection-manifest.json"
SITE_DIRS = ("website/", "docs/site/")
SITE_WORKFLOWS = frozenset({
    ".github/workflows/reference-preview.yml",
    ".github/workflows/reference-publish.yml",
})
PAGE_MAP = "docs/site/page-map.json"
PORTABLE_DIRECTORY = "tests/portable"
PORTABLE_DISCOVERY = "python -m unittest discover -s tests/portable -v"
SELECTION_RUNNER = "python tools/run_ci_selection.py"

# The four required check contexts. They are matched by job name, so these
# strings and the matrix job name in ci.yml must stay literally identical.
REQUIRED_CONTEXTS = (
    "ubuntu-latest / Python 3.13",
    "ubuntu-latest / Python 3.14",
    "windows-latest / Python 3.13",
    "windows-latest / Python 3.14",
)

KNOWN_EVENTS = frozenset({"pull_request", "push", "schedule", "workflow_dispatch"})
FULL_SELECTION = "full-portable-suite"
SITE_ONLY_SELECTION = "site-only-licensing"
SELECTED_SELECTION = "selected-portable-modules"
SELECTION_MODES = frozenset({
    FULL_SELECTION, SITE_ONLY_SELECTION, SELECTED_SELECTION,
})
FALLBACK_REASONS = frozenset({
    "classifier-error",
    "invalid-revision",
    "unsupported-event",
    "empty-selection",
})
DIFF_CATEGORIES = frozenset({
    "site-only",
    "documentation-prose",
    "documentation-article",
    "documentation-metadata",
    "format-isolated",
    "mixed",
    "non-site",
    "unknown",
})
EVENT_CATEGORIES = frozenset({"scheduled", "manual"})
CATEGORIES = DIFF_CATEGORIES | EVENT_CATEGORIES | {"unclassified"}
UNRESOLVED_CATEGORIES = frozenset({"unknown", "unclassified"})

# The categories whose selection is narrower than the whole portable suite.
REDUCED_CATEGORIES = frozenset({
    "documentation-prose",
    "documentation-article",
    "documentation-metadata",
    "format-isolated",
})
DOCUMENTATION_CATEGORIES = frozenset({
    "documentation-prose",
    "documentation-article",
    "documentation-metadata",
})

# The tier each category belongs to. Published so a reviewer reads the reduction
# from the manifest instead of inferring it, and asserted by the validator.
CATEGORY_TIERS = {
    "site-only": "site-licensing",
    "documentation-prose": "documentation",
    "documentation-article": "documentation",
    "documentation-metadata": "documentation",
    "format-isolated": "format",
    "mixed": "full-suite",
    "non-site": "full-suite",
    "unknown": "full-suite",
    "unclassified": "full-suite",
    "scheduled": "full-suite",
    "manual": "full-suite",
}

# The rule that produced a reduced selection, named in the manifest.
CATEGORY_RULES = {
    "site-only": "site-licensing",
    "documentation-prose": "documentation-consumers",
    "documentation-article": "documentation-consumers",
    "documentation-metadata": "documentation-consumers",
    "format-isolated": "format-import-closure",
}

# Hosted qualification records: the evidence that one reduced category may narrow
# a required context. A category or format group with no record here keeps the
# whole portable suite, and the manifest records the selection it withheld.
#
# The record lives in the classifier on purpose. Activation is then a reviewed
# code change that cites a hosted run in all four required contexts, not a side
# effect of classifying a diff: a category that was never exercised hosted cannot
# reduce coverage by being classified, and a new format group starts out on the
# full suite until its own record exists.
#
# Each record names the disposable stacked pull request that produced it, the
# head it ran, and the evidence document. Qualification never comes from a
# scheduled, manual or local run: only the ordinary pull-request workflow of a
# real change in all four required contexts counts.
HOSTED_QUALIFIED = {
    "documentation-prose": {
        "qualified_at": "2026-12-13",
        "category": "documentation-prose",
        "group": None,
        "rule": "documentation-consumers",
        "qualification_pull_request": 286,
        "head": "a43def5e64a6244891bf21551f26957b2ce7fd61",
        "workflow_run": (
            "https://github.com/smartyhall/deskmate-formats/actions/runs/"
            "49059405956"
        ),
        "evidence": (
            "docs/evidence/ci-opt-003-hosted-qualification-20261213.json"
        ),
    },
    # CI-OPT-006 earned records. Each cites the wave-2 reduced run of its
    # disposable qualification pull request, executed with the wave-1
    # full-suite bootstrap run and this activation gate in force. Wave 3
    # revalidates the delivered records on the final tree.
    "documentation-article": {
        "qualified_at": "2026-12-15",
        "category": "documentation-article",
        "group": None,
        "rule": "documentation-consumers",
        "qualification_pull_request": 297,
        "head": "bc9c15504487b7175a0b7ae2918db2a896d2d4d6",
        "workflow_run": (
            "https://github.com/smartyhall/deskmate-formats/actions/runs/"
            "49494587016"
        ),
        "evidence": (
            "docs/evidence/"
            "ci-opt-006-expanded-selective-qualification-20261215.json"
        ),
    },
    "documentation-metadata": {
        "qualified_at": "2026-12-15",
        "category": "documentation-metadata",
        "group": None,
        "rule": "documentation-consumers",
        "qualification_pull_request": 298,
        "head": "7780c10792a232b69d7d04c539ea1a5de5d3d1b8",
        "workflow_run": (
            "https://github.com/smartyhall/deskmate-formats/actions/runs/"
            "49494598335"
        ),
        "evidence": (
            "docs/evidence/"
            "ci-opt-006-expanded-selective-qualification-20261215.json"
        ),
    },
    # Requalified by CI-OPT-005 after the 2026-12-13 withdrawal. The withdrawal
    # was not a property of the Draw tests: CI-OPT-004 removed every import-time
    # insertion of <checkout>/src, so the copy of deskmate_formats a selected
    # module imports no longer depends on which module was imported first. The
    # requalification run executed the group's closure in all four required
    # contexts with this record in force, which is the only reason the validator
    # accepted a reduced mode. The closure grew to 28 of 176 modules and 645 tests
    # each when FR-01C added its boundary tests and changed test_preservation; the
    # revalidation run cited here executed that larger closure against the
    # integrated tree.
    "format-isolated:draw": {
        "qualified_at": "2026-12-14",
        "category": "format-isolated",
        "group": "draw",
        "rule": "format-import-closure",
        "qualification_pull_request": 292,
        "head": "cad925bd2ef694545d30a8b1b3d6fadc71e6695e",
        "workflow_run": (
            "https://github.com/smartyhall/deskmate-formats/actions/runs/"
            "49424993034"
        ),
        "evidence": (
            "docs/evidence/ci-opt-005-draw-requalification-20261214.json"
        ),
    },
    # CI-OPT-006 earned format-group records, citing each wave-2 reduced run.
    "format-isolated:calendar": {
        "qualified_at": "2026-12-15",
        "category": "format-isolated",
        "group": "calendar",
        "rule": "format-import-closure",
        "qualification_pull_request": 299,
        "head": "4aa9b927cfff792b4af590403d33a054969181c3",
        "workflow_run": (
            "https://github.com/smartyhall/deskmate-formats/actions/runs/"
            "49498591243"
        ),
        "evidence": (
            "docs/evidence/"
            "ci-opt-006-expanded-selective-qualification-20261215.json"
        ),
    },
    "format-isolated:addressbook": {
        "qualified_at": "2026-12-15",
        "category": "format-isolated",
        "group": "addressbook",
        "rule": "format-import-closure",
        "qualification_pull_request": 300,
        "head": "40e284d3ee333f6cfa9b23783c056fc3afde1f23",
        "workflow_run": (
            "https://github.com/smartyhall/deskmate-formats/actions/runs/"
            "49498599106"
        ),
        "evidence": (
            "docs/evidence/"
            "ci-opt-006-expanded-selective-qualification-20261215.json"
        ),
    },
    "format-isolated:telecom": {
        "qualified_at": "2026-12-15",
        "category": "format-isolated",
        "group": "telecom",
        "rule": "format-import-closure",
        "qualification_pull_request": 301,
        "head": "3271a7bd1027e07163cbe278ff4980f1672d9079",
        "workflow_run": (
            "https://github.com/smartyhall/deskmate-formats/actions/runs/"
            "49494625059"
        ),
        "evidence": (
            "docs/evidence/"
            "ci-opt-006-expanded-selective-qualification-20261215.json"
        ),
    },
    "format-isolated:filer": {
        "qualified_at": "2026-12-15",
        "category": "format-isolated",
        "group": "filer",
        "rule": "format-import-closure",
        "qualification_pull_request": 302,
        "head": "da11e53dcef85dd3dff96e99134e26895c1a85d3",
        "workflow_run": (
            "https://github.com/smartyhall/deskmate-formats/actions/runs/"
            "49494628596"
        ),
        "evidence": (
            "docs/evidence/"
            "ci-opt-006-expanded-selective-qualification-20261215.json"
        ),
    },
    "format-isolated:worksheet": {
        "qualified_at": "2026-12-15",
        "category": "format-isolated",
        "group": "worksheet",
        "rule": "format-import-closure",
        "qualification_pull_request": 303,
        "head": "d37b0580ef27aba3eabd6d64f7fcc62acff9dd37",
        "workflow_run": (
            "https://github.com/smartyhall/deskmate-formats/actions/runs/"
            "49494636322"
        ),
        "evidence": (
            "docs/evidence/"
            "ci-opt-006-expanded-selective-qualification-20261215.json"
        ),
    },
    "format-isolated:text": {
        "qualified_at": "2026-12-15",
        "category": "format-isolated",
        "group": "text",
        "rule": "format-import-closure",
        "qualification_pull_request": 304,
        "head": "093d56447ab99f6c7b081faf32266d5e2579ba87",
        "workflow_run": (
            "https://github.com/smartyhall/deskmate-formats/actions/runs/"
            "49494643017"
        ),
        "evidence": (
            "docs/evidence/"
            "ci-opt-006-expanded-selective-qualification-20261215.json"
        ),
    },
    "format-isolated:corkboard": {
        "qualified_at": "2026-12-15",
        "category": "format-isolated",
        "group": "corkboard",
        "rule": "format-import-closure",
        "qualification_pull_request": 305,
        "head": "67c66600175c6b359d95b38b18dad6da8670fc0a",
        "workflow_run": (
            "https://github.com/smartyhall/deskmate-formats/actions/runs/"
            "49494653189"
        ),
        "evidence": (
            "docs/evidence/"
            "ci-opt-006-expanded-selective-qualification-20261215.json"
        ),
    },
    "format-isolated:print-companion": {
        "qualified_at": "2026-12-15",
        "category": "format-isolated",
        "group": "print-companion",
        "rule": "format-import-closure",
        "qualification_pull_request": 306,
        "head": "5f1892a698d3088d573b79b7e1382068842b36cc",
        "workflow_run": (
            "https://github.com/smartyhall/deskmate-formats/actions/runs/"
            "49494660653"
        ),
        "evidence": (
            "docs/evidence/"
            "ci-opt-006-expanded-selective-qualification-20261215.json"
        ),
    },
}
# Withdrawn record, kept here rather than deleted so the decision is auditable.
#
# `format-isolated:draw` passed its hosted qualification at 217047b on
# 2026-12-13 (pull request #287, run 49053528731, 25 of 170 modules and 554 tests
# in all four contexts). Integrating origin/main a47bb6c afterwards made the
# 25-module closure fail one test deterministically: test_preservation's
# in-process CLI capture is empty when test_input_delivery ran earlier in the
# same process. The same set passes without test_input_delivery, and the full
# suite is green. The reduction was therefore not safe on that revision, the
# record was withdrawn and the group ran the whole portable suite again.
#
# CI-OPT-005 restored it on 2026-12-14 under the rule this comment always
# stated: the interaction was fixed (in origin, by CI-OPT-004) and a hosted run
# of the group was green at the head that carries the fix. The entry stays as
# the history of the withdrawal, not as a live state.
WITHDRAWN_QUALIFICATIONS = {
    "format-isolated:draw": {
        "qualified_at": "2026-12-13",
        "withdrawn_at": "2026-12-13",
        "reason": (
            "the 25-module closure fails test_preservation after "
            "test_input_delivery in one process on origin/main a47bb6c"
        ),
        "qualification_pull_request": 287,
        "head": "217047b6d0a97b276e2e5512adaf6a62ede5fa8e",
        "workflow_run": (
            "https://github.com/smartyhall/deskmate-formats/actions/runs/"
            "49053528731"
        ),
        "evidence": (
            "docs/evidence/ci-opt-003-hosted-qualification-20261213.json"
        ),
        "restored_at": "2026-12-14",
        "restored_by": "CI-OPT-005",
        "restored_note": (
            "requalified hosted at 87087de on 2026-12-14 after CI-OPT-004 "
            "removed the import-time checkout insertion; the entry above is the "
            "live record and this one stays as the auditable history"
        ),
    },
}
QUALIFICATION_STATUSES = frozenset({
    "hosted-qualified", "awaiting-hosted-qualification", "not-reduced",
})

# The classification each event is allowed to produce. A category that cannot
# belong to the event is an inconsistency rather than a detail: `scheduled` or
# `manual` on a diff event would otherwise be a way to borrow the full selection
# of the nightly run, and `site-only` on a scheduled run a way to claim reduced
# coverage.
EVENT_CATEGORY_ALLOWED = {
    "pull_request": DIFF_CATEGORIES | {"unclassified"},
    "push": DIFF_CATEGORIES | {"unclassified"},
    "schedule": frozenset({"scheduled"}),
    "workflow_dispatch": frozenset({"manual"}),
}

# Path filters of the two reference workflows, evaluated against a changed-path
# set. This predicts a trigger; it does not replace GitHub's own filtering.
PREVIEW_PREFIXES = ("website/", "docs/")
PREVIEW_PATHS = frozenset({
    "tools/check_reference_pages.py",
    "tools/reference_route_baseline.py",
    ".github/workflows/reference-preview.yml",
    ".github/workflows/reference-publish.yml",
})
QUALIFICATION_REFERENCE = ".github/workflows/reference-qualification.yml"
QUALIFICATION_PREFIXES = ("website/", "qualification/", "docs/site/")
SHA = re.compile(r"[0-9a-f]{40}")

_GRAPH_CACHE: dict[str, dependencies.DependencyGraph] = {}


def graph_for(root: Path | str = Path(".")) -> dependencies.DependencyGraph:
    """Return the dependency graph for a checkout, reusing one per path."""
    key = str(Path(root).resolve())
    if key not in _GRAPH_CACHE:
        _GRAPH_CACHE[key] = dependencies.DependencyGraph(Path(root))
    return _GRAPH_CACHE[key]


def is_site_path(path: str) -> bool:
    """Return True when this path belongs solely to the published website."""
    return path.startswith(SITE_DIRS) or path in SITE_WORKFLOWS


def needs_portable(paths: set[str]) -> bool:
    """Return True unless every changed path belongs solely to the website."""
    return not paths or any(not is_site_path(path) for path in paths)


def changed_paths(event: str, previous: str, base: str, head: str) -> set[str]:
    """Compare PR merge result to its base, or a push commit to its predecessor."""
    start = base if event == "pull_request" else previous if event == "push" else ""
    if not all(SHA.fullmatch(value or "") for value in (start, head)):
        raise ValueError("missing or invalid Git revision; full CI required")
    if start == "0" * 40:
        raise ValueError("new branch or initial push; full CI required")
    result = subprocess.run(
        ["git", "diff", "--no-renames", "--name-only", "-z", start, head],
        check=True, capture_output=True,
    )
    return {item.decode("utf-8", "surrogateescape")
            for item in result.stdout.split(b"\0") if item}


def portable_modules(root: Path | str = Path(".")) -> list[str]:
    """Return the dotted module names unittest discovery imports.

    Dotted names are the unit the required job runs and the manifest records, so
    the inventory, the selection and the command all speak the same language.
    """
    directory = Path(root) / PORTABLE_DIRECTORY
    if not directory.is_dir():
        return []
    return sorted(
        f"tests.portable.{path.stem}"
        for path in directory.rglob("test*.py")
        if path.is_file()
    )


def page_sources(root: Path | str = Path(".")) -> frozenset[str]:
    """Return the documentation sources the reference site publishes."""
    path = Path(root) / PAGE_MAP
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
        pages = document["pages"]
    except (OSError, ValueError, KeyError, TypeError):
        # Without a readable page map no document can be proven unpublished, so
        # every documentation change must be treated as a published article.
        return frozenset()
    sources = set()
    for page in pages:
        if isinstance(page, dict) and isinstance(page.get("source"), str):
            sources.add(page["source"])
    return frozenset(sources)


def is_documentation_prose(path: str) -> bool:
    """Return True for a Markdown file under docs that is not site infrastructure."""
    return (
        path.startswith("docs/")
        and path.endswith(".md")
        and not is_site_path(path)
    )


# Documentation-only changes may carry inert documentary metadata as well as
# Markdown: structured research metadata and evidence receipts under docs/,
# REUSE sidecars, and the documentation links in the root README. They must not
# include JSON or other resources that non-test tooling reads, so the bounded
# check below refuses any docs JSON whose path or file name appears in source,
# tool, site-build or workflow code. Test readers stay covered because the
# dependency graph still selects every test that names the changed path.
_TOOLING_ROOTS = (
    "src",
    "tools",
    "website/scripts",
    "website/lib",
    ".github/workflows",
)
_TOOLING_SUFFIXES = frozenset({
    ".py", ".cjs", ".js", ".mjs", ".yml", ".yaml", ".njk", ".json",
})
_TOOLING_TEXT_CACHE: dict[str, list[tuple[str, str]]] = {}
_TOOLING_RULE_CACHE: dict[str, tuple[tuple[str, str | None], ...]] = {}
_DOCUMENTATION_JSON_CACHE: dict[tuple[str, str], bool] = {}
_SCAN_CALLS = frozenset({
    "glob", "rglob", "iglob", "iterdir", "listdir", "scandir", "walk",
})
_PATH_CONSTRUCTORS = frozenset({
    "Path", "PurePath", "PurePosixPath", "PureWindowsPath", "join", "joinpath",
})


def _tooling_texts(root: Path | str) -> list[tuple[str, str]]:
    """Return non-test source, tool, site and workflow text once per checkout."""
    key = str(Path(root).resolve())
    cached = _TOOLING_TEXT_CACHE.get(key)
    if cached is not None:
        return cached
    base = Path(root)
    texts: list[tuple[str, str]] = []
    for relative in _TOOLING_ROOTS:
        directory = base / relative
        if not directory.is_dir():
            continue
        for path in sorted(directory.rglob("*")):
            if not path.is_file() or path.suffix not in _TOOLING_SUFFIXES:
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            texts.append((path.relative_to(base).as_posix(), text))
    for path in sorted(base.glob("website/*")):
        if not path.is_file() or path.suffix not in {".cjs", ".js", ".mjs"}:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        texts.append((path.relative_to(base).as_posix(), text))
    _TOOLING_TEXT_CACHE[key] = texts
    return texts


def _assignments(tree: ast.Module) -> dict[str, ast.expr]:
    values: dict[str, ast.expr] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    values[target.id] = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            if node.value is not None:
                values[node.target.id] = node.value
    return values


def _string_pattern(
    node: ast.expr, values: dict[str, ast.expr], seen: frozenset[str] = frozenset(),
) -> str | None:
    """Return a literal path pattern with * for computed pieces, if path-like."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in values and node.id not in seen:
            resolved = _string_pattern(
                values[node.id], values, seen | {node.id},
            )
            return resolved if resolved is not None else "*"
        return "*"
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for value in node.values:
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                parts.append(value.value)
            else:
                parts.append("*")
        return "".join(parts)
    if isinstance(node, ast.BinOp):
        if isinstance(node.op, ast.Add):
            return (
                (_string_pattern(node.left, values, seen) or "*")
                + (_string_pattern(node.right, values, seen) or "*")
            )
        if isinstance(node.op, ast.Mod):
            base = _string_pattern(node.left, values, seen)
            return None if base is None else re.sub(
                r"%[-+ #0-9.]*[sdifrxX]", "*", base,
            )
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        if node.func.attr == "format":
            base = _string_pattern(node.func.value, values, seen)
            return None if base is None else re.sub(r"\{[^{}]*\}", "*", base)
    return None


def _path_tokens(
    node: ast.expr | None, values: dict[str, ast.expr],
    seen: frozenset[str] = frozenset(),
) -> list[str | None] | None:
    """Split a path expression into literal components and *dynamic* None tokens."""
    if node is None:
        return None
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        value = node.value.replace("\\", "/").strip()
        if value in ("", "."):
            return []
        return [part for part in value.split("/") if part and part != "."]
    if isinstance(node, ast.Name):
        if node.id in values and node.id not in seen:
            resolved = _path_tokens(
                values[node.id], values, seen | {node.id},
            )
            return resolved if resolved is not None else [None]
        return [None]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        left = _path_tokens(node.left, values, seen)
        right = _path_tokens(node.right, values, seen)
        return (left if left is not None else [None]) + (
            right if right is not None else [None]
        )
    if isinstance(node, (ast.JoinedStr, ast.BinOp)) and not (
        isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div)
    ):
        pattern = _string_pattern(node, values, seen)
        if pattern is None:
            return [None]
        return [part for part in pattern.replace("\\", "/").split("/")
                if part and part != "."]
    if isinstance(node, ast.Call):
        function = node.func
        name = (
            function.id if isinstance(function, ast.Name)
            else function.attr if isinstance(function, ast.Attribute) else None
        )
        if isinstance(function, ast.Attribute) and function.attr == "format":
            pattern = _string_pattern(node, values, seen)
            if pattern is None:
                return [None]
            return [part for part in pattern.replace("\\", "/").split("/")
                    if part and part != "."]
        if name in {"resolve", "absolute", "expanduser"} and isinstance(
            function, ast.Attribute,
        ):
            return _path_tokens(function.value, values, seen)
        if name in {"parent", "parents"}:
            return [None]
        if name in _PATH_CONSTRUCTORS:
            if not node.args:
                return [None]
            first = node.args[0]
            if isinstance(first, ast.Name) and first.id in {"__file__", "cwd"}:
                return [None]
            if isinstance(first, ast.Call):
                inner = first.func
                inner_name = (
                    inner.id if isinstance(inner, ast.Name)
                    else inner.attr if isinstance(inner, ast.Attribute)
                    else None
                )
                if inner_name in {"cwd", "getcwd"}:
                    return [None]
            tokens = _path_tokens(first, values, seen) or []
            for extra in node.args[1:]:
                tokens = tokens + (_path_tokens(extra, values, seen) or [None])
            return tokens
        if name in {"join", "joinpath"}:
            tokens: list[str | None] = []
            for argument in node.args:
                tokens.extend(_path_tokens(argument, values, seen) or [None])
            return tokens
        if name in {"str", "fspath"} and node.args:
            pattern = _string_pattern(node, values, seen)
            if pattern is not None:
                return [part for part in pattern.replace("\\", "/").split("/")
                        if part and part != "."]
        return [None]
    if isinstance(node, ast.Attribute):
        if node.attr in {"resolve", "absolute", "expanduser"}:
            return _path_tokens(node.value, values, seen)
        if node.attr in {"parent", "parents"}:
            return [None]
        return [None]
    if isinstance(node, ast.Subscript):
        return _path_tokens(node.value, values, seen)
    return None


def _root_reference(
    node: ast.expr | None, values: dict[str, ast.expr],
    seen: frozenset[str] = frozenset(),
) -> bool:
    """Return True when an expression resolves to the checkout root."""
    if node is None:
        return False
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value.strip() in ("", ".", "./")
    if isinstance(node, ast.Name):
        if node.id in {"__file__", "cwd", "getcwd"}:
            return True
        if node.id in values and node.id not in seen:
            return _root_reference(values[node.id], values, seen | {node.id})
        return False
    if isinstance(node, ast.Call):
        name = (
            node.func.id if isinstance(node.func, ast.Name)
            else node.func.attr if isinstance(node.func, ast.Attribute) else None
        )
        if name in {"cwd", "getcwd"}:
            return True
        if name in {"resolve", "absolute", "expanduser"} and isinstance(
            node.func, ast.Attribute,
        ):
            return _root_reference(node.func.value, values, seen)
        if name in _PATH_CONSTRUCTORS and node.args:
            return _root_reference(node.args[0], values, seen)
        return False
    if isinstance(node, ast.Attribute):
        if node.attr in {"resolve", "absolute", "expanduser"}:
            return _root_reference(node.value, values, seen)
        if node.attr in {"parent", "parents"}:
            return _root_reference(node.value, values, seen)
        return False
    if isinstance(node, ast.Subscript):
        return _root_reference(node.value, values, seen)
    return False


def _pattern_can_match_json(pattern: str) -> bool:
    if "json" in pattern.lower():
        return True
    if not any(character in pattern for character in "*?["):
        return False
    # A wildcard can select JSON files without spelling "json": "report-*"
    # matches "report-1.json" and "archival-*" matches archival JSON names.
    # Treat it as potentially JSON unless the literal tail fixes a different
    # file extension.
    tail = re.split(r"[*?\[]", pattern)[-1]
    if "." in tail:
        extension = tail.rsplit(".", 1)[1].lower()
        if extension and all(character.isalnum() for character in extension):
            return "json".endswith(extension)
    return True


def _normalise_relative(pattern: str) -> str:
    while pattern.startswith("**/"):
        pattern = pattern[3:]
    return pattern


def _rules_from_tokens(tokens: list[str | None] | None) -> list[tuple[str, str | None]]:
    if not tokens or "docs" not in tokens:
        return []
    start = tokens.index("docs")
    rest = tokens[start:]
    dynamic = [
        index for index, token in enumerate(rest)
        if token is None or any(character in token for character in "*?[")
    ]
    if not dynamic:
        full = "/".join(token for token in rest if token is not None)
        if not full.lower().endswith(".json") or "/" not in full:
            return []
        directory, _, basename = full.rpartition("/")
        return [(directory, basename)]
    first = dynamic[0]
    prefix = "/".join(token for token in rest[:first] if token is not None)
    if not prefix:
        return []
    if first < len(rest) - 1:
        # A wildcard or computed directory component can select any JSON below
        # the prefix; do not attempt to narrow it.
        return [(prefix, None)]
    token = rest[first]
    pattern = "*" if token is None else token
    if not _pattern_can_match_json(pattern):
        return []
    return [(prefix, _normalise_relative(pattern))]


def _python_rules(path: Path) -> list[tuple[str, str | None]]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (OSError, SyntaxError, UnicodeDecodeError):
        return []
    values = _assignments(tree)
    rules: list[tuple[str, str | None]] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.BinOp, ast.JoinedStr, ast.Call)):
            continue
        if isinstance(node, ast.Call):
            function = node.func
            name = (
                function.id if isinstance(function, ast.Name)
                else function.attr if isinstance(function, ast.Attribute)
                else None
            )
            if name in _SCAN_CALLS:
                receiver_node: ast.expr | None = None
                pattern_node: ast.expr | None = None
                implicit_root = False
                if isinstance(function, ast.Attribute):
                    receiver_node = function.value
                    if (
                        isinstance(receiver_node, ast.Name)
                        and receiver_node.id == "os"
                    ):
                        if node.args:
                            receiver_node = node.args[0]
                        else:
                            # listdir() and scandir() default to the current
                            # directory, which is the checkout root in CI.
                            receiver_node = None
                            implicit_root = True
                        pattern_node = None
                    elif node.args and name in {"glob", "rglob", "iglob"}:
                        pattern_node = node.args[0]
                elif node.args:
                    receiver_node = node.args[0]
                receiver = _path_tokens(receiver_node, values)
                pattern = (
                    _string_pattern(pattern_node, values)
                    if pattern_node is not None else None
                )
                if pattern is not None and "docs" in pattern.replace("\\", "/"):
                    rules.extend(_rules_from_tokens(
                        [part for part in pattern.replace("\\", "/").split("/")
                         if part and part != "."],
                    ))
                elif receiver and "docs" in receiver:
                    start = receiver.index("docs")
                    prefix_parts = receiver[start:]
                    if any(
                        token is None or any(c in token for c in "*?[")
                        for token in prefix_parts
                    ):
                        rules.append(("docs", None))
                    else:
                        prefix = "/".join(token for token in prefix_parts if token)
                        candidate_pattern = _normalise_relative(
                            pattern if pattern is not None else "*",
                        )
                        if _pattern_can_match_json(candidate_pattern):
                            rules.append((prefix, candidate_pattern))
                elif (
                    (implicit_root or _root_reference(receiver_node, values))
                    and (
                        pattern is None
                        or "json" in pattern.lower()
                        or _pattern_can_match_json(pattern)
                    )
                ):
                    # Repository-root enumeration can reach docs JSON even when
                    # no filename pattern is given (os.walk, os.listdir,
                    # os.scandir, Path.iterdir).
                    rules.append(("docs", None))
        tokens = _path_tokens(node, values)
        rules.extend(_rules_from_tokens(tokens))
    return rules


def _text_rules(texts: list[tuple[str, str]]) -> list[tuple[str, str | None]]:
    rules: list[tuple[str, str | None]] = []
    for _source, text in texts:
        for match in re.finditer(r"[\"'`]([^\"'`]*docs/[^\"'`]*)[\"'`]", text):
            candidate = match.group(1)
            if not any(character in candidate for character in "*?${"):
                continue
            candidate = re.sub(r"\$\{[^{}]*\}", "*", candidate)
            parts = [part for part in candidate.split("/") if part and part != "."]
            rules.extend(_rules_from_tokens(parts))
    return rules


def _tooling_rules(root: Path | str) -> tuple[tuple[str, str | None], ...]:
    key = str(Path(root).resolve())
    cached = _TOOLING_RULE_CACHE.get(key)
    if cached is not None:
        return cached
    base = Path(root)
    rules: set[tuple[str, str | None]] = set()
    for relative, text in _tooling_texts(root):
        # Parse files that mention docs or perform directory enumeration even
        # without naming docs or JSON, because a repository-root scan can reach
        # docs JSON through os.walk/os.listdir/Path.iterdir.
        if "docs" not in text and not any(
            token in text for token in (_SCAN_CALLS | {"glob.", "walk("})
        ):
            continue
        if relative.endswith(".py"):
            rules.update(_python_rules(base / relative))
        elif relative.endswith((".js", ".cjs", ".mjs")):
            rules.update(_text_rules([(relative, text)]))
    cached = tuple(sorted(
        rules, key=lambda item: (item[0], item[1] is not None, item[1] or ""),
    ))
    _TOOLING_RULE_CACHE[key] = cached
    return cached


def _rule_matches(rule: tuple[str, str | None], path: str) -> bool:
    prefix, relative = rule
    if path == prefix or not path.startswith(prefix + "/"):
        return False
    if relative is None:
        return path.endswith(".json")
    return fnmatch.fnmatchcase(path[len(prefix) + 1:], relative)


def documentation_json_consumed(path: str, root: Path | str = Path(".")) -> bool:
    """Return True when tooling can name, discover or load this docs JSON.

    The check fails closed. A path or file name in source, tool, site-build or
    workflow code is treated as machine-consumed, even when the reference is
    only an evidence citation. String concatenation and f-string paths are
    folded or treated as wildcard patterns; directory scans and dynamically
    computed docs paths refuse a reduction. Portable test references remain in
    the dependency graph, which selects every test that reads the changed path.
    """
    key = (str(Path(root).resolve()), path)
    cached = _DOCUMENTATION_JSON_CACHE.get(key)
    if cached is not None:
        return cached
    name = Path(path).name
    consumed = any(
        path in text or name in text for _source, text in _tooling_texts(root)
    )
    if not consumed:
        consumed = any(_rule_matches(rule, path) for rule in _tooling_rules(root))
    if not consumed:
        candidate = Path(root) / path
        try:
            if candidate.is_symlink():
                consumed = True
            elif (
                os.name != "nt" and candidate.is_file()
                and candidate.stat().st_mode & 0o111
            ):
                consumed = True
        except OSError:
            consumed = True
    _DOCUMENTATION_JSON_CACHE[key] = consumed
    return consumed


def is_documentation_metadata(path: str, root: Path | str = Path(".")) -> bool:
    """Return True for an inert documentation-only or documentary-metadata path."""
    if is_site_path(path):
        return False
    if is_documentation_prose(path):
        return True
    if path in ("README.md", "README.md.license"):
        return True
    if path.startswith("docs/") and path.endswith(".license"):
        return True
    if path.startswith("docs/") and path.endswith(".json"):
        return not documentation_json_consumed(path, root)
    return False


def _vanished_modules(paths: set[str], root: Path | str) -> list[str]:
    """Return changed source or test modules that do not exist at this revision.

    A deleted or renamed-away module has no node in the dependency graph, so the
    reverse closure cannot name the tests that used to import it. Reduced
    selection is therefore refused for such a change rather than computed from a
    graph that cannot see what was removed.
    """
    graph = graph_for(root)
    vanished = []
    for path in sorted(paths):
        if path.startswith("src/") and path.endswith(".py"):
            if path not in graph.source_by_path:
                vanished.append(path)
        elif path.startswith(PORTABLE_DIRECTORY + "/") and path.endswith(".py"):
            if not (Path(root) / path).is_file():
                vanished.append(path)
    return vanished


def classify(paths: set[str] | list[str], root: Path | str = Path(".")) -> dict:
    """Return the category, tier, group and reason for a set of changed paths.

    Order matters. A site-only diff keeps its existing treatment. A diff made
    only of documentation Markdown is a documentation tier, split into prose and
    published article. A diff confined to one qualified format group may select
    that group's dependency closure. Everything else is full testing; a decision
    the classifier cannot justify narrowly is never narrowed.
    """
    paths = set(paths)
    if not paths:
        return {
            "category": "unknown",
            "tier": CATEGORY_TIERS["unknown"],
            "group": None,
            "reason": "no changed paths were resolved; full CI required",
        }
    site = sorted(path for path in paths if is_site_path(path))
    if len(site) == len(paths):
        return {
            "category": "site-only",
            "tier": CATEGORY_TIERS["site-only"],
            "group": None,
            "reason": (
                "every changed path is a site path; the portable matrix is "
                "skipped and licence declarations (REUSE) still run in each "
                "required context"
            ),
        }
    prose = sorted(path for path in paths if is_documentation_prose(path))
    if len(prose) == len(paths):
        published = sorted(set(prose) & set(page_sources(root)))
        if published:
            return {
                "category": "documentation-article",
                "tier": CATEGORY_TIERS["documentation-article"],
                "group": None,
                "reason": (
                    f"documentation-only diff including "
                    f"{len(published)} published source(s); the documentation "
                    "consumers and the repository, publication and selection "
                    "contracts run, and the reference preview and browser "
                    "qualification workflows keep their own path-filtered scope"
                ),
            }
        return {
            "category": "documentation-prose",
            "tier": CATEGORY_TIERS["documentation-prose"],
            "group": None,
            "reason": (
                "documentation-only diff of Markdown that the reference site "
                "does not publish; the documentation consumers and the "
                "repository, publication and selection contracts run"
            ),
        }
    documentation = sorted(
        path for path in paths if is_documentation_metadata(path, root)
    )
    if len(documentation) == len(paths):
        published = sorted(
            path for path in documentation
            if is_documentation_prose(path) and path in page_sources(root)
        )
        return {
            "category": "documentation-metadata",
            "tier": CATEGORY_TIERS["documentation-metadata"],
            "group": None,
            "reason": (
                "documentation-only diff of Markdown, inert documentary "
                "metadata, REUSE sidecars or the root README"
                + (
                    f", including {len(published)} published documentation "
                    "source(s)"
                    if published else ""
                )
                + "; the documentation consumers and the repository, "
                "publication and selection contracts run. JSON or other "
                "resources that tooling consumes stay outside this rule"
            ),
        }
    vanished = _vanished_modules(paths, root)
    if vanished:
        return {
            "category": "mixed" if site else "non-site",
            "tier": CATEGORY_TIERS["mixed" if site else "non-site"],
            "group": None,
            "reason": (
                f"{len(vanished)} changed source or test module(s) no longer "
                "exist at this revision (" + ", ".join(vanished[:3]) + "); a "
                "deleted or renamed-away module has no dependency node, so the "
                "reverse closure cannot name the tests that used it and the "
                "full portable matrix runs"
            ),
        }
    group = graph_for(root).group_for(paths)
    if group is not None:
        return {
            "category": "format-isolated",
            "tier": CATEGORY_TIERS["format-isolated"],
            "group": group,
            "reason": (
                f"every changed path belongs to the {group!r} format group; the "
                "reverse import closure of the changed modules plus the contract "
                "tests run"
            ),
        }
    if site:
        return {
            "category": "mixed",
            "tier": CATEGORY_TIERS["mixed"],
            "group": None,
            "reason": (
                f"{len(paths) - len(site)} of {len(paths)} changed paths are "
                "outside the site allowlist and the diff is not documentation or "
                "one isolated format group; the full portable matrix runs"
            ),
        }
    return {
        "category": "non-site",
        "tier": CATEGORY_TIERS["non-site"],
        "group": None,
        "reason": (
            "no changed path is inside the site allowlist and the diff is not "
            "documentation or one isolated format group; the full portable "
            "matrix runs"
        ),
    }


def _selection_modules(
    category: str, paths: set[str], root: Path | str,
) -> list[str]:
    """Return the portable modules a reduced classification requires."""
    if category not in REDUCED_CATEGORIES:
        return []
    graph = graph_for(root)
    required = graph.required_tests(paths)
    return dependencies.selection_dotted(required)


def qualification_key(category: str, group: str | None) -> str:
    """Return the hosted-qualification key a classification is recorded under."""
    return f"{category}:{group}" if category == "format-isolated" else category


def hosted_qualification(category: str, group: str | None) -> dict | None:
    """Return the hosted qualification recorded for a reduced classification."""
    if category not in REDUCED_CATEGORIES:
        return None
    return HOSTED_QUALIFIED.get(qualification_key(category, group))


def _qualification_block(
    category: str, group: str | None, selected: list[str], modules: list[str],
) -> dict:
    """Return the qualification state of one derived selection.

    A reduced category that has no hosted record is withheld rather than
    activated: the block keeps the candidate selection it would have run, so a
    reader sees the reduction the classifier proposed and the full suite the
    required context actually ran.
    """
    not_reduced = {
        "status": "not-reduced", "key": None, "evidence": None,
        "candidate": None,
    }
    if category not in REDUCED_CATEGORIES:
        return not_reduced
    if not selected or set(selected) >= set(modules):
        # Nothing narrower than the whole suite was derived, so there is no
        # reduction to qualify.
        return not_reduced
    key = qualification_key(category, group)
    evidence = hosted_qualification(category, group)
    if evidence is None:
        return {
            "status": "awaiting-hosted-qualification",
            "key": key,
            "evidence": None,
            "candidate": {
                "mode": SELECTED_SELECTION,
                "rule": CATEGORY_RULES[category],
                "modules": list(selected),
                "omitted": sorted(set(modules) - set(selected)),
                "reason": (
                    f"no hosted qualification is recorded for {key!r}, so the "
                    "whole portable suite runs; the candidate closure is "
                    "recorded and not executed"
                ),
            },
        }
    return {
        "status": "hosted-qualified",
        "key": key,
        "evidence": dict(evidence),
        "candidate": None,
    }


def _as_bool(value: object) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        text = value.strip().lower()
        if text == "true":
            return True
        if text == "false":
            return False
    return None


def _preview_scope(event: str, paths: set[str]) -> dict:
    if event in ("pull_request", "push"):
        triggered = any(
            path.startswith(PREVIEW_PREFIXES) or path in PREVIEW_PATHS
            for path in paths
        )
        return {
            "trigger_expected": triggered,
            "basis": "reference-preview.yml path filters applied to the changed paths",
        }
    return {
        "trigger_expected": None,
        "basis": "reference-preview.yml is not triggered by this event; a manual "
                 "dispatch of it is an operator decision recorded outside this manifest",
    }


def _qualification_scope(event: str, paths: set[str]) -> dict:
    if event == "pull_request":
        triggered = any(
            path.startswith(QUALIFICATION_PREFIXES)
            or path == QUALIFICATION_REFERENCE
            or (path.startswith("docs/") and path.endswith(".md"))
            for path in paths
        )
        return {
            "trigger_expected": triggered,
            "level": "routine",
            "basis": "reference-qualification.yml path filters applied to the "
                     "changed paths; routine is the only pull-request level",
        }
    if event == "workflow_dispatch":
        return {
            "trigger_expected": None,
            "level": "operator-selected",
            "basis": "the qualification level comes from the dispatch input and is "
                     "not derivable from this manifest",
        }
    return {
        "trigger_expected": False,
        "level": None,
        "basis": "reference-qualification.yml has no push, schedule or "
                 "workflow_dispatch trigger other than a manual dispatch",
    }


def derive_selection(
    category: str, paths: set[str], root: Path | str = Path("."),
) -> dict:
    """Return the selection a manifest must record for this classification.

    This is the single source of truth: the classifier writes it, and the
    validator recomputes it from the recorded changed paths, so a manifest that
    claims a different selection than its own classification is refused.

    A reduced classification is only narrowed when it carries a hosted
    qualification record. Until then the whole suite runs and the block records
    the candidate selection that was withheld. A new format group is therefore
    conservative on the day it is added.
    """
    paths = set(paths)
    modules = portable_modules(root)
    group = graph_for(root).group_for(paths) if category == "format-isolated" else None
    if category == "site-only":
        return {
            "mode": SITE_ONLY_SELECTION,
            "rule": CATEGORY_RULES["site-only"],
            "modules": [],
            "omitted": list(modules),
            "command": None,
            "discovery": None,
            "qualification": _qualification_block(
                category, group, [], modules,
            ),
        }
    selected: list[str] = []
    if category in REDUCED_CATEGORIES:
        selected = _selection_modules(category, paths, root)
    qualification = _qualification_block(category, group, selected, modules)
    if qualification["status"] != "hosted-qualified":
        # The whole suite stays the answer when the classification requires it,
        # when the closure is every module anyway, or when this category has not
        # passed its hosted qualification.
        return {
            "mode": FULL_SELECTION,
            "rule": "full-suite",
            "modules": list(modules),
            "omitted": [],
            "command": PORTABLE_DISCOVERY,
            "discovery": PORTABLE_DIRECTORY,
            "qualification": qualification,
        }
    omitted = sorted(set(modules) - set(selected))
    return {
        "mode": SELECTED_SELECTION,
        "rule": CATEGORY_RULES[category],
        "modules": list(selected),
        "omitted": omitted,
        "command": SELECTION_RUNNER,
        "discovery": None,
        "qualification": qualification,
    }


def build_manifest(
    *,
    event: str,
    paths: set[str] | None,
    revision: str = "",
    root: Path | str = Path("."),
    fallback: str | None = None,
    full_requested: bool | None = None,
    generated_at: str | None = None,
) -> dict:
    """Build the versioned selection manifest for one run."""
    paths = set(paths or ())
    site = sorted(path for path in paths if is_site_path(path))
    other = sorted(path for path in paths if not is_site_path(path))
    scheduled = event == "schedule"
    manual = event == "workflow_dispatch"
    if fallback is None and event in ("pull_request", "push") and not paths:
        # No changed paths on a diff event means the diff could not be resolved.
        # That is a fail-closed condition, not an empty selection to run.
        fallback = "empty-selection"

    if fallback is not None:
        category, nominal = "unclassified", "unknown"
        reason = f"selection fell back to full testing: {fallback}"
    elif scheduled or manual:
        nominal = category = "scheduled" if scheduled else "manual"
        reason = (
            "nightly scheduled qualification always selects the full portable matrix"
            if scheduled
            else "a manual dispatch always selects the full portable matrix"
        )
        if manual and full_requested is False:
            reason += (
                "; a dispatch run has no diff base, so an unset override cannot "
                "reduce coverage and the full matrix stands"
            )
    else:
        decision = classify(paths, root)
        category, nominal = decision["category"], decision["category"]
        reason = decision["reason"]

    group = decision["group"] if fallback is None and event not in (
        "schedule", "workflow_dispatch") else None
    tier = CATEGORY_TIERS[category]
    selection = derive_selection(nominal, paths, root)
    # An unresolved classification can never be derived from a diff, and a
    # fallback always runs everything; both are enforced here rather than trusted
    # to the caller.
    if fallback is not None or category in UNRESOLVED_CATEGORIES:
        selection = derive_selection("non-site", paths, root)

    observer = bool(
        selection["mode"] == FULL_SELECTION
        or any(".test_observer" in name for name in selection["modules"])
    )
    mcp = bool(
        selection["mode"] == FULL_SELECTION
        or "tests.portable.test_mcp_stdio" in selection["modules"]
    )

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "generator": "tools/ci_scope.py",
        "generated_at_utc": generated_at,
        "event": event,
        "source_revision": revision,
        "concurrency_basis": (
            "pull-request-number" if event == "pull_request" else "unique-per-run"
        ),
        "classification": {
            "category": category,
            "tier": tier,
            "group": group,
            "reason": reason,
            "changed_path_count": len(paths),
            "site_paths": site,
            "other_paths": other,
        },
        "selection": {
            "portable_matrix": selection["mode"] != SITE_ONLY_SELECTION,
            "full": selection["mode"] == FULL_SELECTION,
            "mode": selection["mode"],
            "rule": selection["rule"],
            "discovery": selection["discovery"],
            "command": selection["command"],
            "modules": selection["modules"],
            "omitted": selection["omitted"],
            "qualification": selection["qualification"],
            "basis": (
                "tools/ci_test_dependencies.py reverse import closure plus the "
                "contract tests; recomputed on validation"
                if selection["mode"] == SELECTED_SELECTION
                else "whole portable suite"
                if selection["mode"] == FULL_SELECTION
                else "portable suite intentionally omitted; licensing still checked"
            ),
        },
        "fallback": fallback,
        "checks": {
            "reuse_lint": True,
            "portable_matrix": selection["mode"] != SITE_ONLY_SELECTION,
            "packaging_and_install": selection["mode"] != SITE_ONLY_SELECTION,
            "static_analysis": selection["mode"] != SITE_ONLY_SELECTION,
            "repository_audit": selection["mode"] != SITE_ONLY_SELECTION,
            "observer_suite": observer,
            "mcp_suite": mcp,
        },
        "qualification_scope": {
            "portable_matrix": selection["mode"] != SITE_ONLY_SELECTION,
            "reuse_lint": True,
            "reference_site_preview": _preview_scope(event, paths),
            "reference_browser_qualification": _qualification_scope(event, paths),
            "scheduled_full_matrix": scheduled,
            "manual_full_override": manual,
        },
        "required_contexts": list(REQUIRED_CONTEXTS),
        "changed_paths": sorted(paths),
    }
    return manifest


class ManifestError(ValueError):
    """A selection manifest could not be read at all."""


def load_manifest(path: Path | str) -> dict:
    """Read a manifest, refusing a missing, empty or unparsable document."""
    path = Path(path)
    if not path.is_file():
        raise ManifestError(f"selection manifest is missing: {path}")
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise ManifestError(f"selection manifest is empty: {path}")
    try:
        manifest = json.loads(text)
    except json.JSONDecodeError as error:
        raise ManifestError(f"selection manifest is not valid JSON: {error}") from error
    if not isinstance(manifest, dict):
        raise ManifestError("selection manifest root must be a JSON object")
    return manifest


def _strings(value: object) -> list[str] | None:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        return None
    return list(value)


def _duplicates(items: list[str]) -> list[str]:
    """Return the values that appear more than once, sorted."""
    counts: dict[str, int] = {}
    for item in items:
        counts[item] = counts.get(item, 0) + 1
    return sorted(item for item, count in counts.items() if count > 1)


def validate_manifest(
    manifest: object,
    *,
    expected_event: str | None = None,
    expected_portable: str | bool | None = None,
    expected_revision: str | None = None,
    root: Path | str = Path("."),
    require_gating: bool = False,
) -> list[str]:
    """Return every reason this manifest must not be read as a successful check.

    ``require_gating`` is the hosted-CI mode. The required jobs gate their
    substantive steps on the classifier's outputs, so an absent, empty or unusable
    expectation is itself a failure: an unspecified expectation is
    indistinguishable from a lost job output, and reading the second as the first
    is how a reduced selection would qualify a run that should have run everything.
    Callers that only inspect a manifest leave it off and pass what they have.
    """
    problems: list[str] = []

    def fail(message: str) -> None:
        problems.append(message)

    if not isinstance(manifest, dict):
        return ["manifest root is not a JSON object"]

    if require_gating:
        if not expected_event:
            fail("EXPECTED_EVENT is missing; this manifest cannot be tied to the "
                 "run that produced it")
        if expected_portable is None or expected_portable == "":
            fail("EXPECTED_PORTABLE is missing or empty; the workflow gated on an "
                 "output that was never produced")
        if not expected_revision:
            fail("EXPECTED_REVISION is missing; this manifest cannot be tied to "
                 "the revision being tested")

    if manifest.get("schema_version") != SCHEMA_VERSION:
        fail(f"unsupported schema_version {manifest.get('schema_version')!r}; "
             f"expected {SCHEMA_VERSION}")

    event = manifest.get("event")
    if not isinstance(event, str) or event not in KNOWN_EVENTS:
        fail(f"event {event!r} is not a GitHub event this repository runs on")
    elif expected_event and event != expected_event:
        fail(f"manifest event {event!r} does not match this run's event "
             f"{expected_event!r}")

    revision = manifest.get("source_revision")
    if not isinstance(revision, str) or not SHA.fullmatch(revision):
        fail("source_revision is not a 40-character Git revision")
    elif expected_revision and revision != expected_revision:
        fail("manifest source_revision does not match this run's revision")

    basis = manifest.get("concurrency_basis")
    if event in KNOWN_EVENTS:
        wanted = "pull-request-number" if event == "pull_request" else "unique-per-run"
        if basis != wanted:
            fail(f"concurrency_basis must be {wanted!r} for a {event} run")

    classification = manifest.get("classification")
    if not isinstance(classification, dict):
        fail("classification is missing or not an object")
        classification = {}
    category = classification.get("category")
    if category not in CATEGORIES:
        fail(f"classification.category {category!r} is not a known category")
    tier = classification.get("tier")
    if category in CATEGORY_TIERS and tier != CATEGORY_TIERS[category]:
        fail(f"classification.tier must be {CATEGORY_TIERS[category]!r} for "
             f"category {category!r}")
    group = classification.get("group")
    if category == "format-isolated":
        if not isinstance(group, str) or not group:
            fail("a format-isolated classification must name its group")
        elif group not in dependencies.ISOLATED_GROUPS:
            fail(f"classification.group {group!r} is not a qualified format group")
    elif group is not None:
        fail(f"classification.group must be null for category {category!r}")

    site_paths = _strings(classification.get("site_paths"))
    other_paths = _strings(classification.get("other_paths"))
    if site_paths is None:
        fail("classification.site_paths is not a list of strings")
    if other_paths is None:
        fail("classification.other_paths is not a list of strings")
    if not isinstance(classification.get("reason"), str) or not classification["reason"]:
        fail("classification.reason is missing or empty")

    # Apply the site allowlist to every classified path. Checking only that the two
    # lists partition `changed_paths` would accept a manifest that moved a source
    # file into `site_paths` and also into `changed_paths`.
    if site_paths is not None:
        outside = sorted(path for path in site_paths if not is_site_path(path))
        if outside:
            fail("classification.site_paths names paths outside the site "
                 "allowlist: " + ", ".join(outside[:5]))
        repeated = _duplicates(site_paths)
        if repeated:
            fail("classification.site_paths repeats paths: "
                 + ", ".join(repeated[:5]))
    if other_paths is not None:
        inside = sorted(path for path in other_paths if is_site_path(path))
        if inside:
            fail("classification.other_paths names site paths: "
                 + ", ".join(inside[:5]))
        repeated = _duplicates(other_paths)
        if repeated:
            fail("classification.other_paths repeats paths: "
                 + ", ".join(repeated[:5]))

    changed = _strings(manifest.get("changed_paths"))
    if changed is None:
        fail("changed_paths is not a list of strings")
    else:
        repeated = _duplicates(changed)
        if repeated:
            fail("changed_paths repeats paths: " + ", ".join(repeated[:5]))
    count = classification.get("changed_path_count")
    if not isinstance(count, int) or isinstance(count, bool):
        fail("classification.changed_path_count is not an integer")
    elif changed is not None and count != len(changed):
        fail("classification.changed_path_count does not match changed_paths")

    if changed is not None and site_paths is not None and other_paths is not None:
        if sorted(changed) != sorted(site_paths + other_paths):
            fail("changed_paths does not match the classified site and other paths")
        if category == "site-only":
            if not site_paths:
                fail("a site-only classification names no site path")
            if other_paths:
                fail("a site-only classification names paths outside the site allowlist")
        elif category in REDUCED_CATEGORIES or category in ("mixed", "non-site"):
            if not other_paths:
                fail(f"a {category} classification names no non-site path")
            if category == "mixed" and not site_paths:
                fail("a mixed classification names no site path")
            if category in REDUCED_CATEGORIES and site_paths:
                fail(f"a {category} classification names site paths")
            if category == "non-site" and site_paths:
                fail("a non-site classification names site paths")
        elif category in EVENT_CATEGORIES and (site_paths or other_paths):
            fail(f"a {category} selection must not be derived from a diff")

    # Event and category must be a legal pair.
    if event in KNOWN_EVENTS and category in CATEGORIES:
        allowed = EVENT_CATEGORY_ALLOWED[event]
        if category not in allowed:
            fail(f"a {event} run cannot be classified {category!r}; allowed "
                 f"categories are {', '.join(sorted(allowed))}")

    fallback = manifest.get("fallback")
    if fallback is not None and fallback not in FALLBACK_REASONS:
        fail(f"fallback {fallback!r} is not a recognised fail-closed reason")
    # An unresolved classification and a fallback are the same state, in both
    # directions: neither may appear without the other.
    if category in UNRESOLVED_CATEGORIES and fallback is None:
        fail(f"a {category} classification must record the fallback reason that "
             "produced it")
    if fallback is not None and category not in UNRESOLVED_CATEGORIES:
        fail(f"fallback {fallback!r} is set but the classification is {category!r}; "
             "a fallback must be unresolved")

    selection = manifest.get("selection")
    if not isinstance(selection, dict):
        fail("selection is missing or not an object")
        selection = {}
    portable = selection.get("portable_matrix")
    if not isinstance(portable, bool):
        fail("selection.portable_matrix is not a boolean")
        portable = None
    mode = selection.get("mode")
    if mode not in SELECTION_MODES:
        fail(f"selection.mode {mode!r} is not a known selection mode")
    full = selection.get("full")
    if not isinstance(full, bool):
        fail("selection.full is not a boolean")
    elif mode in SELECTION_MODES and full != (mode == FULL_SELECTION):
        fail("selection.full disagrees with selection.mode")
    if mode in SELECTION_MODES and portable is not None:
        if (mode != SITE_ONLY_SELECTION) != portable:
            fail("selection.mode disagrees with selection.portable_matrix")

    modules = _strings(selection.get("modules"))
    omitted = _strings(selection.get("omitted"))
    if modules is None:
        fail("selection.modules is not a list of strings")
        modules = []
    if omitted is None:
        fail("selection.omitted is not a list of strings")
        omitted = []
    discovered = set(portable_modules(root))
    nonexistent = sorted(
        module for module in modules + omitted
        if module not in discovered
        or not (Path(root) / (module.replace(".", "/") + ".py")).is_file()
    )
    if nonexistent:
        fail("selection names modules that do not exist at this revision: "
             + ", ".join(nonexistent[:5]))
    # Duplicates have to be rejected explicitly: comparing sets would hide a list
    # that repeats an entry.
    for name, values in (("modules", modules), ("omitted", omitted)):
        repeated = _duplicates(values)
        if repeated:
            fail(f"selection.{name} repeats entries: " + ", ".join(repeated[:5]))
    overlap = sorted(set(modules) & set(omitted))
    if overlap:
        fail("selection.modules and selection.omitted overlap: "
             + ", ".join(overlap[:5]))

    # Every module must be accounted for exactly once, and the selection must
    # actually be narrower than the suite when it claims a reduced mode.
    if set(modules) | set(omitted) != discovered:
        fail("selection.modules and selection.omitted do not account for every "
             "portable module at this revision")
    rule = selection.get("rule")
    discovery = selection.get("discovery")
    command = selection.get("command")
    if mode == FULL_SELECTION:
        if portable is False:
            fail("a full selection must run the portable matrix")
        if not modules:
            fail("a full selection names no test modules")
        elif omitted:
            fail("a full selection must not omit modules")
        if discovery != PORTABLE_DIRECTORY:
            fail(f"a full selection must discover {PORTABLE_DIRECTORY!r}")
        if command != PORTABLE_DISCOVERY:
            fail("a full selection must record the command "
                 f"{PORTABLE_DISCOVERY!r} that the required job runs")
        if rule != "full-suite":
            fail("a full selection must record the 'full-suite' rule")
    elif mode == SELECTED_SELECTION:
        if portable is False:
            fail("a selected selection must run the portable matrix")
        if not modules:
            fail("a selected selection names no test modules")
        if not omitted:
            fail("a selected selection must record the modules it omits")
        if discovery is not None:
            fail("a selected selection must not record a discovery directory")
        if command != SELECTION_RUNNER:
            fail("a selected selection must record the command "
                 f"{SELECTION_RUNNER!r} that the required job runs")
        if rule not in set(CATEGORY_RULES.values()) - {"site-licensing"}:
            fail(f"a selected selection records an unknown rule {rule!r}")
        if set(modules) == discovered:
            fail("a selected selection must select fewer than every module")
    elif mode == SITE_ONLY_SELECTION:
        if portable is True:
            fail("a site-only selection must not run the portable matrix")
        if modules:
            fail("a site-only selection must not name portable test modules")
        if not omitted:
            fail("a site-only selection must record the modules it omits")
        if discovery is not None or command is not None:
            fail("a site-only selection must not record a discovery directory or "
                 "command")
        if rule != "site-licensing":
            fail("a site-only selection must record the 'site-licensing' rule")

    # A reduced selection is only legitimate when it carries the hosted
    # qualification record that activated it. Without this check, any edit to
    # the classifier could narrow a required context that no hosted run has
    # exercised, which is exactly what the record exists to prevent.
    qualification = selection.get("qualification")
    if not isinstance(qualification, dict):
        fail("selection.qualification is missing or not an object")
        qualification = {}
    status = qualification.get("status")
    if status not in QUALIFICATION_STATUSES:
        fail(f"selection.qualification.status {status!r} is not a known state")
    if mode == SELECTED_SELECTION and status != "hosted-qualified":
        fail(
            "a selected selection requires a hosted qualification record; its "
            f"status is {status!r}. An unqualified category must run the whole "
            "portable suite."
        )
    if status == "hosted-qualified" and mode != SELECTED_SELECTION:
        fail("a hosted qualification may only be recorded for a selected selection")
    if status == "awaiting-hosted-qualification":
        if mode != FULL_SELECTION:
            fail("a category awaiting hosted qualification must run the full matrix")
        candidate = qualification.get("candidate")
        if not isinstance(candidate, dict):
            fail("an unqualified category must record the candidate selection "
                 "it withheld")
        elif candidate.get("mode") != SELECTED_SELECTION:
            fail("the withheld candidate must be a selected-portable-modules "
                 "selection")
    if status == "hosted-qualified":
        evidence = qualification.get("evidence")
        if not isinstance(evidence, dict):
            fail("a hosted qualification must record its evidence")
        else:
            for field in (
                "qualified_at", "category", "rule", "qualification_pull_request",
                "head", "workflow_run", "evidence",
            ):
                if not evidence.get(field):
                    fail(f"a hosted qualification must record {field!r}")
            if not SHA.fullmatch(str(evidence.get("head") or "")):
                fail("a hosted qualification must record the head revision it ran")
            if not str(evidence.get("workflow_run") or "").startswith(
                "https://github.com/"
            ):
                fail("a hosted qualification must record the workflow run that "
                     "produced it")
            if evidence.get("category") != category:
                fail("a hosted qualification must match the classification category")

    # Nothing unresolved and nothing that fell back may reduce coverage, and a
    # reduced classification may not be served by the full suite either: the
    # manifest must describe the selection its own classification implies.
    if category in ("mixed", "non-site") and mode != FULL_SELECTION:
        fail(f"a {category} classification must run the full matrix")
    if category in UNRESOLVED_CATEGORIES and mode != FULL_SELECTION:
        fail(f"a {category} classification must run the full matrix")
    if fallback is not None and mode != FULL_SELECTION:
        fail(f"fallback {fallback!r} must run the full matrix")
    if category == "site-only" and mode != SITE_ONLY_SELECTION:
        fail("a site-only classification must not run the portable matrix")
    if category in REDUCED_CATEGORIES and mode == SITE_ONLY_SELECTION:
        fail(f"a {category} classification must run the portable matrix")
    if category in EVENT_CATEGORIES and mode != FULL_SELECTION:
        fail(f"a {category} run must select the full portable matrix")

    # Recompute the classification and the selection from the recorded changed
    # paths. This is what makes an inconsistent manifest fail rather than report
    # a scope it never derived: a manifest cannot name a selection the classifier
    # would not have produced for the paths it itself lists.
    if (
        changed is not None
        and event in ("pull_request", "push")
        and category in DIFF_CATEGORIES - {"unknown"}
        and fallback is None
    ):
        derived = classify(set(changed), root)
        if derived["category"] != category:
            fail(f"classification is inconsistent with the changed paths: they "
                 f"classify as {derived['category']!r}, not {category!r}")
        elif derived["group"] != group:
            fail("classification.group does not match the group the changed paths "
                 "belong to")
        expected = derive_selection(category, set(changed), root)
        if expected["mode"] != mode:
            fail(f"selection.mode {mode!r} disagrees with the mode this "
                 f"classification requires ({expected['mode']!r})")
        if expected["modules"] != modules:
            missing = sorted(set(expected["modules"]) - set(modules))
            extra = sorted(set(modules) - set(expected["modules"]))
            detail = []
            if missing:
                detail.append("missing " + ", ".join(missing[:5]))
            if extra:
                detail.append("unexpected " + ", ".join(extra[:5]))
            fail("selection.modules disagrees with the dependency-derived "
                 "selection for these changed paths"
                 + (f" ({'; '.join(detail)})" if detail else ""))
        if expected["omitted"] != omitted:
            fail("selection.omitted disagrees with the dependency-derived "
                 "selection for these changed paths")
        if expected["command"] != command:
            fail("selection.command is not the command this classification runs")
        if expected["rule"] != rule:
            fail(f"selection.rule {rule!r} disagrees with the rule this "
                 f"classification uses ({expected['rule']!r})")
        if expected["qualification"] != qualification:
            fail("selection.qualification disagrees with the hosted qualification "
                 "record this classification carries")

    if event in ("schedule", "workflow_dispatch"):
        if mode != FULL_SELECTION or full is not True:
            fail(f"{event} runs must select the full portable matrix; reduced "
                 "coverage is never acceptable for a scheduled or manual run")

    if expected_portable not in (None, ""):
        wanted_portable = _as_bool(expected_portable)
        if wanted_portable is None:
            fail(f"unusable expected portable selection {expected_portable!r}")
        elif portable is not None and portable != wanted_portable:
            fail("selection.portable_matrix disagrees with the value the workflow "
                 "gated on; the selection is inconsistent")

    checks = manifest.get("checks")
    if not isinstance(checks, dict):
        fail("checks is missing or not an object")
        checks = {}
    if checks.get("reuse_lint") is not True:
        fail("checks.reuse_lint must be true: licence declarations are the one "
             "check that also runs for a site-only diff")
    for name in (
        "portable_matrix", "packaging_and_install", "static_analysis",
        "repository_audit",
    ):
        if portable is not None and checks.get(name) is not portable:
            fail(f"checks.{name} disagrees with the selected scope")
    expected_observer = bool(
        mode == FULL_SELECTION
        or any(".test_observer" in name for name in modules)
    )
    expected_mcp = bool(
        mode == FULL_SELECTION or "tests.portable.test_mcp_stdio" in modules
    )
    for name, wanted in (("observer_suite", expected_observer),
                         ("mcp_suite", expected_mcp)):
        if checks.get(name) is not wanted:
            fail(f"checks.{name} must be {wanted} for this selection")

    scope = manifest.get("qualification_scope")
    if not isinstance(scope, dict):
        fail("qualification_scope is missing or not an object")
        scope = {}
    if portable is not None and scope.get("portable_matrix") is not portable:
        fail("qualification_scope.portable_matrix disagrees with the selection")
    if scope.get("reuse_lint") is not True:
        fail("qualification_scope.reuse_lint must be true")
    for key in ("reference_site_preview", "reference_browser_qualification"):
        if not isinstance(scope.get(key), dict):
            fail(f"qualification_scope.{key} is missing or not an object")
    for key, wanted in (
        ("scheduled_full_matrix", event == "schedule"),
        ("manual_full_override", event == "workflow_dispatch"),
    ):
        if scope.get(key) is not wanted:
            fail(f"qualification_scope.{key} must be {wanted} for a {event} run")

    contexts = _strings(manifest.get("required_contexts"))
    if contexts is None:
        fail("required_contexts is not a list of strings")
    elif len(contexts) != len(REQUIRED_CONTEXTS) or (
        sorted(contexts) != sorted(REQUIRED_CONTEXTS)
    ):
        fail("required_contexts must name exactly the four required check contexts")

    return problems


def _append_summary(text: str) -> None:
    summary = os.getenv("GITHUB_STEP_SUMMARY")
    if not summary:
        return
    with Path(summary).open("a", encoding="utf-8") as stream:
        stream.write(text if text.endswith("\n") else text + "\n")


def _summary(manifest: dict) -> str:
    selection = manifest.get("selection", {})
    classification = manifest.get("classification", {})
    modules = selection.get("modules") or []
    omitted = selection.get("omitted") or []
    mode = selection.get("mode")
    qualification = selection.get("qualification") or {}
    candidate = qualification.get("candidate") or {}
    if mode == FULL_SELECTION:
        executed = f"all {len(modules)} portable modules (whole-suite discovery)"
    elif mode == SELECTED_SELECTION:
        executed = f"{len(modules)} selected portable modules"
    else:
        executed = "no portable module (licensing and manifest validation only)"
    lines = [
        "### CI selection manifest",
        "",
        f"- Event: `{manifest.get('event')}`"
        f" (scheduled full run: `{manifest.get('event') == 'schedule'}`;"
        f" manual full run: `{manifest.get('event') == 'workflow_dispatch'}`)",
        f"- Revision: `{manifest.get('source_revision')}`",
        f"- Classification: `{classification.get('category')}`"
        f" (tier `{classification.get('tier')}`"
        + (f", group `{classification.get('group')}`"
           if classification.get("group") else "")
        + ")",
        f"- Reason: {classification.get('reason')}",
        f"- Selection: `{mode}` via rule `{selection.get('rule')}`",
        f"- Hosted qualification: `{qualification.get('status')}`"
        + (f" (`{qualification.get('key')}`)" if qualification.get("key") else "")
        + (
            f"; withheld candidate: {len(candidate.get('modules') or [])} "
            "module(s), none executed"
            if candidate else ""
        ),
        f"- Executed: {executed}",
        f"- Intentionally omitted: {len(omitted)} portable module(s)"
        + (f" — e.g. {', '.join(omitted[:5])}" if omitted else ""),
        f"- Mandatory checks: REUSE `{manifest.get('checks', {}).get('reuse_lint')}`,"
        f" repository audit `{manifest.get('checks', {}).get('repository_audit')}`,"
        f" packaging/install `{manifest.get('checks', {}).get('packaging_and_install')}`",
        f"- Observer suite: `{manifest.get('checks', {}).get('observer_suite')}`;"
        f" MCP stdio suite: `{manifest.get('checks', {}).get('mcp_suite')}`",
        f"- Fallback: `{manifest.get('fallback')}`",
        f"- Changed paths: {classification.get('changed_path_count')}",
        "",
    ]
    return "\n".join(lines)


def classify_command() -> int:
    """Classify the current event, write the manifest and publish its outputs."""
    event = os.getenv("EVENT_NAME", "")
    revision = os.getenv("GITHUB_SHA", "")
    paths: set[str] = set()
    fallback: str | None = None
    if event not in KNOWN_EVENTS:
        fallback = "unsupported-event"
        print(f"Unsupported event {event!r}; running full CI.")
    elif event in ("pull_request", "push"):
        # Scheduled and dispatched runs select the full matrix by construction;
        # a diff base is neither available nor meaningful for them.
        try:
            paths = changed_paths(
                event, os.getenv("BEFORE_SHA", ""), os.getenv("PR_BASE_SHA", ""),
                revision,
            )
        except ValueError as error:
            # A classification problem must never be interpreted as a site-only diff.
            print(f"Unable to classify changes safely: {error}; running full CI.")
            paths, fallback = set(), "invalid-revision"
        except (OSError, subprocess.CalledProcessError) as error:
            print(f"Unable to classify changes safely: {error}; running full CI.")
            paths, fallback = set(), "classifier-error"

    manifest = build_manifest(
        event=event,
        paths=paths,
        revision=revision,
        fallback=fallback,
        full_requested=_as_bool(os.getenv("MANUAL_FULL")),
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    selection = manifest["selection"]
    print(f"Changed paths: {len(paths)}; category: "
          f"{manifest['classification']['category']}; portable selection: "
          f"{selection['mode']}")
    print(f"Reason: {manifest['classification']['reason']}")
    print(f"Selected modules: {len(selection['modules'])}; "
          f"omitted: {len(selection['omitted'])}")
    for path in sorted(paths):
        print(f"  {path}")

    manifest_path = Path(os.getenv("MANIFEST_PATH") or DEFAULT_MANIFEST_PATH)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8",
    )
    print(f"Selection manifest: {manifest_path}")

    output = os.getenv("GITHUB_OUTPUT")
    if output:
        with Path(output).open("a", encoding="utf-8") as stream:
            stream.write(
                f"portable={'true' if selection['portable_matrix'] else 'false'}\n"
                f"full={'true' if selection['full'] else 'false'}\n"
                f"mode={selection['mode']}\n"
                f"manifest={manifest_path.as_posix()}\n"
            )
    _append_summary(_summary(manifest))
    return 0


def validate_command() -> int:
    """Fail closed unless the selection manifest is complete and consistent."""
    manifest_path = Path(os.getenv("MANIFEST_PATH") or DEFAULT_MANIFEST_PATH)
    try:
        manifest = load_manifest(manifest_path)
    except ManifestError as error:
        print(f"Selection manifest invalid: {error}", file=sys.stderr)
        return 1
    problems = validate_manifest(
        manifest,
        expected_event=os.getenv("EVENT_NAME"),
        expected_portable=os.getenv("EXPECTED_PORTABLE"),
        expected_revision=os.getenv("GITHUB_SHA"),
        require_gating=True,
    )
    if problems:
        for problem in problems:
            print(f"Selection manifest invalid: {problem}", file=sys.stderr)
        return 1
    selection = manifest["selection"]
    checks = manifest.get("checks", {})
    print(f"Selection manifest valid: {selection['mode']} ({selection['rule']}); "
          f"{len(selection['modules'])} selected module(s), "
          f"{len(selection['omitted'])} omitted module(s).")
    # Republish the scope that was validated. The required job gates every later
    # step on these outputs, so the tests it runs are the ones this validation
    # approved rather than whatever the classifier's job output happened to say.
    output = os.getenv("GITHUB_OUTPUT")
    if output:
        with Path(output).open("a", encoding="utf-8") as stream:
            stream.write(
                "portable="
                f"{'true' if selection['portable_matrix'] else 'false'}\n"
                f"mode={selection['mode']}\n"
                f"observer={'true' if checks.get('observer_suite') else 'false'}\n"
                f"mcp={'true' if checks.get('mcp_suite') else 'false'}\n"
            )
    _append_summary(_summary(manifest))
    return 0


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if not arguments:
        return classify_command()
    if arguments == ["validate"]:
        return validate_command()
    print(f"Unknown argument(s): {' '.join(arguments)}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
