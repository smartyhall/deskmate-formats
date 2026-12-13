#!/usr/bin/env python3
"""Replay historical changes through the CI classifier and record the selection.

Each case is either a real merged pull request (identified by its merge base and
head revisions) or a named path set derived from one. The tool records the exact
changed-path inventory, the classification, the selected modules, the mandatory
checks and every disagreement with the reviewed expectation. It never repairs a
disagreement: an unexpected classification is a finding, not something to
explain away.

A case whose revisions are absent from this clone is recorded as ``unavailable``.
That is not a pass: the command exits non-zero unless every requested case
replays and agrees with its expectation, so an incomplete run cannot be read as
a successful qualification. ``--permissive`` exists for diagnostics in a shallow
clone; it still exits with status 2 and labels the evidence as diagnostic-only.

Usage::

    python tools/ci_selection_replay.py \
        --cases docs/ci/selection-replay-cases.json \
        --output /tmp/replay.json [--permissive]
"""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

import ci_scope
import ci_test_dependencies

ROOT = Path(__file__).resolve().parents[1]
REVISION = "0" * 40


def _git(*arguments: str) -> str:
    completed = subprocess.run(
        ["git", *arguments], cwd=ROOT, check=True, capture_output=True, text=True,
    )
    return completed.stdout


def _revision_exists(revision: str) -> bool:
    completed = subprocess.run(
        ["git", "cat-file", "-e", revision + "^{commit}"],
        cwd=ROOT, capture_output=True,
    )
    return completed.returncode == 0


def changed_paths(case: dict) -> list[str]:
    if "paths" in case:
        return sorted(set(case["paths"]))
    base, head = case["base"], case["head"]
    if not (_revision_exists(base) and _revision_exists(head)):
        raise LookupError(f"{base[:12]}..{head[:12]} is not available in this clone")
    output = _git("diff", "--no-renames", "--name-only", "-z", base, head)
    return sorted({item for item in output.split("\0") if item})


def replay(case: dict) -> dict:
    """Classify one case and compare it with the reviewed expectation."""
    result = {
        "id": case["id"],
        "intent": case["intent"],
        "kind": "paths" if "paths" in case else "pull-request",
        "notes": case.get("notes", ""),
    }
    if "paths" not in case:
        result["pull_request"] = case.get("pull_request")
        result["base"] = case["base"]
        result["head"] = case["head"]
        result["derived_from"] = case.get("derived_from")
    try:
        paths = changed_paths(case)
    except (LookupError, subprocess.CalledProcessError) as error:
        # An absent revision is a missing measurement, not a passing case.
        result["disposition"] = "unavailable"
        result["available"] = False
        result["error"] = str(error)
        return result

    manifest = ci_scope.build_manifest(
        event="pull_request", paths=set(paths), revision=REVISION,
        root=ROOT, generated_at="2026-12-07T00:00:00Z",
    )
    selection = manifest["selection"]
    classification = manifest["classification"]
    problems = ci_scope.validate_manifest(
        manifest, expected_event="pull_request",
        expected_portable=str(selection["portable_matrix"]).lower(),
        expected_revision=REVISION, root=ROOT, require_gating=True,
    )
    expected = case["expected"]
    disagreements = []
    for key in ("category", "mode", "group"):
        if key in expected and expected[key] != (
            classification.get(key) if key != "mode" else selection.get("mode")
        ):
            disagreements.append(
                f"{key}: expected {expected[key]!r}, got "
                f"{(classification.get(key) if key != 'mode' else selection.get('mode'))!r}"
            )
    qualification = selection.get("qualification") or {}
    candidate = qualification.get("candidate") or {}
    contract = set(ci_test_dependencies.CONTRACT_TESTS)
    selected_short = {
        name.rsplit(".", 1)[-1] for name in selection["modules"]
    }
    missing_contract = sorted(contract - selected_short)
    if selection["mode"] != ci_scope.SITE_ONLY_SELECTION and missing_contract:
        disagreements.append(
            "contract tests missing from the selection: "
            + ", ".join(missing_contract)
        )
    if problems:
        disagreements.extend(f"manifest validation: {problem}" for problem in problems)

    result.update({
        "available": True,
        "changed_paths": paths,
        "changed_path_count": len(paths),
        "category": classification["category"],
        "tier": classification["tier"],
        "group": classification["group"],
        "reason": classification["reason"],
        "mode": selection["mode"],
        "rule": selection["rule"],
        "qualification_status": qualification.get("status"),
        "qualification_key": qualification.get("key"),
        "candidate_module_count": len(candidate.get("modules") or []),
        "selected_modules": selection["modules"],
        "omitted_module_count": len(selection["omitted"]),
        "mandatory_checks": {
            key: value for key, value in manifest["checks"].items()
        },
        "disagreements": disagreements,
        "disposition": "pass" if not disagreements else "disagreement",
    })
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument(
        "--permissive",
        action="store_true",
        help=(
            "diagnostics only: allow unavailable cases, still exit 2 and label "
            "the evidence as not a qualification"
        ),
    )
    arguments = parser.parse_args(argv)
    document = json.loads(Path(arguments.cases).read_text(encoding="utf-8"))
    cases = document["cases"]
    results = [replay(case) for case in cases]
    dispositions: dict[str, int] = {}
    for result in results:
        dispositions[result["disposition"]] = (
            dispositions.get(result["disposition"], 0) + 1
        )
    unavailable = dispositions.get("unavailable", 0)
    complete = bool(results) and unavailable == 0
    qualified = complete and dispositions.get("pass", 0) == len(results)
    output = {
        "schema_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        ),
        "generator": "tools/ci_selection_replay.py",
        "cases_file": arguments.cases,
        "inventory": {
            "portable_modules": len(ci_scope.portable_modules(ROOT)),
            "contract_tests": list(ci_test_dependencies.CONTRACT_TESTS),
        },
        "dispositions": dispositions,
        "qualification": {
            "requested_cases": len(results),
            "available_cases": len(results) - unavailable,
            "unavailable_cases": unavailable,
            "complete": complete,
            "qualified": qualified,
            "permissive": arguments.permissive,
            "basis": (
                "every requested case replayed and agreed with its reviewed "
                "expectation"
                if qualified
                else "not a successful qualification: at least one case is "
                "unavailable, disagrees or was not requested"
            ),
        },
        "results": results,
    }
    Path(arguments.output).write_text(
        json.dumps(output, indent=2) + "\n", encoding="utf-8",
    )
    for result in results:
        print(f"{result['disposition']:12s} {result['id']}")
        for disagreement in result.get("disagreements", []):
            print(f"    {disagreement}")
        if result["disposition"] == "unavailable":
            print(f"    unavailable: {result.get('error', 'revision not present')}")
    if qualified:
        return 0
    if not results:
        print("No replay cases were requested; nothing was qualified.", file=sys.stderr)
        return 1
    if arguments.permissive and dispositions.get("disagreement", 0) == 0:
        print(
            "DIAGNOSTIC ONLY: " + str(unavailable) + " of " + str(len(results))
            + " case(s) could not be replayed. This run is not a successful "
            "qualification and the evidence records it as incomplete.",
            file=sys.stderr,
        )
        return 2
    if unavailable:
        print(
            "Replay incomplete: " + str(unavailable) + " of " + str(len(results))
            + " case(s) are unavailable in this clone. Use --permissive only for "
            "diagnostics; it cannot qualify the replay.",
            file=sys.stderr,
        )
    return 1


if __name__ == "__main__":
    sys.exit(main())
