#!/usr/bin/env python3
"""Classify GitHub Actions changes and explain every selection in a manifest.

This is intentionally a small, conservative allowlist. Unknown, deleted, mixed,
or unresolvable changes run the full cross-platform matrix.

Phase 1a (CI-OPT-002) changes no routine test selection. It makes the existing
selection auditable: every run writes a versioned selection manifest, and each
required check context validates that manifest before it runs any test. A
manifest that is missing, empty, malformed, inconsistent or names a test module
that does not exist fails the job. The one behavioural correction is licensing:
the REUSE lint now runs in every required context, including a site-only diff
that skips the portable matrix.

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
On success it republishes ``portable`` and ``mode`` to ``GITHUB_OUTPUT``, and the
required job gates its later steps on that validated selection rather than on the
raw job output.
"""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys

SCHEMA_VERSION = 1
DEFAULT_MANIFEST_PATH = "ci-selection/selection-manifest.json"
SITE_DIRS = ("website/", "docs/site/")
SITE_WORKFLOWS = frozenset({
    ".github/workflows/reference-preview.yml",
    ".github/workflows/reference-publish.yml",
})
PORTABLE_DIRECTORY = "tests/portable"
PORTABLE_DISCOVERY = "python -m unittest discover -s tests/portable -v"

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
SELECTION_MODES = frozenset({FULL_SELECTION, SITE_ONLY_SELECTION})
FALLBACK_REASONS = frozenset({
    "classifier-error",
    "invalid-revision",
    "unsupported-event",
    "empty-selection",
})
DIFF_CATEGORIES = frozenset({"site-only", "mixed", "non-site", "unknown"})
EVENT_CATEGORIES = frozenset({"scheduled", "manual"})
CATEGORIES = DIFF_CATEGORIES | EVENT_CATEGORIES | {"unclassified"}
UNRESOLVED_CATEGORIES = frozenset({"unknown", "unclassified"})

# The classification each event is allowed to produce. A category that cannot
# belong to the event is an inconsistency rather than a detail: `scheduled` or
# `manual` on a diff event would otherwise be a way to borrow the full selection
# of the nightly run, and `site-only` on a scheduled run a way to claim reduced
# coverage.
EVENT_CATEGORY_ALLOWED = {
    "pull_request": frozenset(
        {"site-only", "mixed", "non-site", "unknown", "unclassified"}
    ),
    "push": frozenset(
        {"site-only", "mixed", "non-site", "unknown", "unclassified"}
    ),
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
    """Return the repository-relative module paths unittest discovery executes."""
    directory = Path(root) / PORTABLE_DIRECTORY
    if not directory.is_dir():
        return []
    return sorted(
        path.relative_to(root).as_posix()
        for path in directory.rglob("test*.py")
        if path.is_file()
    )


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
    modules = portable_modules(root)
    scheduled = event == "schedule"
    manual = event == "workflow_dispatch"

    if fallback is not None:
        portable = True
        mode, category = FULL_SELECTION, "unclassified"
        reason = f"selection fell back to full testing: {fallback}"
    elif scheduled or manual:
        portable = True
        mode = FULL_SELECTION
        category = "scheduled" if scheduled else "manual"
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
    elif not paths:
        portable = True
        mode, category, fallback = FULL_SELECTION, "unknown", "empty-selection"
        reason = "no changed paths were resolved; full CI required"
    elif other:
        portable = True
        mode = FULL_SELECTION
        category = "mixed" if site else "non-site"
        reason = (
            f"{len(other)} of {len(paths)} changed paths are outside the site "
            "allowlist; the full portable matrix runs"
            if site
            else "no changed path is inside the site allowlist; the full portable "
                 "matrix runs"
        )
    else:
        portable = False
        mode, category = SITE_ONLY_SELECTION, "site-only"
        reason = (
            "every changed path is a site path; the portable matrix is skipped and "
            "licence declarations (REUSE) still run in each required context"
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
            "reason": reason,
            "changed_path_count": len(paths),
            "site_paths": site,
            "other_paths": other,
        },
        "selection": {
            "portable_matrix": portable,
            # Phase 1a has no partial selection: the portable suite is either run
            # whole or skipped with licensing still checked.
            "full": mode == FULL_SELECTION,
            "mode": mode,
            "discovery": PORTABLE_DIRECTORY if portable else None,
            "command": PORTABLE_DISCOVERY if portable else None,
            "modules": modules if portable else [],
            "omitted": [] if portable else modules,
        },
        "fallback": fallback,
        "checks": {
            "reuse_lint": True,
            "portable_matrix": portable,
            "packaging_and_install": portable,
            "static_analysis": portable,
            "repository_audit": portable,
        },
        "qualification_scope": {
            "portable_matrix": portable,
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
        elif category in ("mixed", "non-site"):
            if not other_paths:
                fail(f"a {category} classification names no non-site path")
            if category == "mixed" and not site_paths:
                fail("a mixed classification names no site path")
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
        fail("selection.full disagrees with selection.mode; Phase 1a has no "
             "partial selection")
    if mode in SELECTION_MODES and portable is not None:
        if (mode == FULL_SELECTION) != portable:
            fail("selection.mode disagrees with selection.portable_matrix")
    # The required job runs the recorded command, so what it records must be what
    # this manifest was validated as selecting.
    discovery = selection.get("discovery")
    command = selection.get("command")
    if portable is True:
        if discovery != PORTABLE_DIRECTORY:
            fail(f"a full selection must discover {PORTABLE_DIRECTORY!r}")
        if command != PORTABLE_DISCOVERY:
            fail("a full selection must record the command "
                 f"{PORTABLE_DISCOVERY!r} that the required job runs")
    elif portable is False:
        if discovery is not None or command is not None:
            fail("a site-only selection must not record a discovery directory or "
                 "command")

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
        module for module in modules
        if module not in discovered or not (Path(root) / module).is_file()
    )
    if nonexistent:
        fail("selection names modules that do not exist at this revision: "
             + ", ".join(nonexistent[:5]))
    # Duplicates have to be rejected explicitly: comparing `set(modules)` with the
    # discovered set would hide a list that repeats an entry.
    for name, values in (("modules", modules), ("omitted", omitted)):
        repeated = _duplicates(values)
        if repeated:
            fail(f"selection.{name} repeats entries: " + ", ".join(repeated[:5]))
    overlap = sorted(set(modules) & set(omitted))
    if overlap:
        fail("selection.modules and selection.omitted overlap: "
             + ", ".join(overlap[:5]))

    if mode == FULL_SELECTION:
        if portable is False:
            fail("a full selection must run the portable matrix")
        if not modules:
            fail("a full selection names no test modules")
        elif omitted:
            fail("a full selection must not omit modules")
        elif set(modules) != discovered:
            fail("a full selection does not match the modules discovered at this "
                 "revision")
    elif mode == SITE_ONLY_SELECTION:
        if portable is True:
            fail("a site-only selection must not run the portable matrix")
        if modules:
            fail("a site-only selection must not name portable test modules")
        if not omitted:
            fail("a site-only selection must record the modules it omits")
        elif set(omitted) != discovered:
            fail("omitted modules do not match the modules present at this revision")

    # Nothing unresolved and nothing that fell back may reduce coverage.
    if category in ("mixed", "non-site") and portable is False:
        fail(f"a {category} classification must not skip the full matrix")
    if category in UNRESOLVED_CATEGORIES and portable is False:
        fail(f"a {category} classification must not skip the full matrix")
    if fallback is not None and portable is False:
        fail(f"fallback {fallback!r} must not skip the full matrix")
    if category == "site-only" and portable is True:
        fail("a site-only classification must not run the portable matrix")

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
    lines = [
        "### CI selection manifest",
        "",
        f"- Event: `{manifest.get('event')}`",
        f"- Revision: `{manifest.get('source_revision')}`",
        f"- Category: `{classification.get('category')}`",
        f"- Reason: {classification.get('reason')}",
        f"- Selection: `{selection.get('mode')}` "
        f"(portable matrix: `{selection.get('portable_matrix')}`)",
        f"- Fallback: `{manifest.get('fallback')}`",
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
    print(f"Changed paths: {len(paths)}; portable matrix required: "
          f"{selection['portable_matrix']}")
    print(f"Selection: {selection['mode']}; "
          f"reason: {manifest['classification']['reason']}")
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
    print(f"Selection manifest valid: {selection['mode']}; "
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
