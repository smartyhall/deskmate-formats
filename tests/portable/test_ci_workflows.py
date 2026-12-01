"""Contract tests for the committed CI scheduling and selection wiring.

These read the workflow sources as text. They deliberately assert literal
strings: the four required check contexts are matched by job name, and the
concurrency groups are the scheduling contract, so a rewrite that changes either
must fail here rather than silently alter what a required check means.
"""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
CI = ROOT / ".github/workflows/ci.yml"
QUALIFICATION = ROOT / ".github/workflows/reference-qualification.yml"
PREVIEW = ROOT / ".github/workflows/reference-preview.yml"

sys.path.insert(0, str(ROOT / "tools"))
import ci_scope  # noqa: E402

PR_GROUP = (
    "group: ${{ github.event_name == 'pull_request' && "
    "format('{0}-pr-{1}', github.workflow, "
    "github.event.pull_request.number) || format('{0}-run-{1}', "
    "github.workflow, github.run_id) }}"
)
PR_CANCEL = "cancel-in-progress: ${{ github.event_name == 'pull_request' }}"


def source(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def indented_block(text, key):
    """Return the stripped, deeper-indented lines of the first `key:` mapping."""
    lines = text.splitlines()
    for position, line in enumerate(lines):
        if line.strip() != f"{key}:":
            continue
        indent = len(line) - len(line.lstrip())
        block = []
        for following in lines[position + 1:]:
            if not following.strip():
                continue
            if len(following) - len(following.lstrip()) <= indent:
                break
            block.append(following.strip())
        return block
    raise AssertionError(f"mapping {key!r} is missing")


class ConcurrencyTests(unittest.TestCase):
    def assert_event_aware_group(self, text):
        block = indented_block(text, "concurrency")
        self.assertIn(PR_GROUP, block)
        self.assertIn(PR_CANCEL, block)
        # A bare `true` would cancel non-PR qualification runs; group identity
        # alone does not protect a queued run.
        self.assertNotIn("cancel-in-progress: true", block)

    def test_ci_cancels_only_superseded_pull_request_runs(self):
        self.assert_event_aware_group(source(CI))

    def test_reference_qualification_uses_the_same_distinction(self):
        text = source(QUALIFICATION)
        self.assert_event_aware_group(text)
        self.assertNotIn("reference-qualification-${{ github.ref }}", text)


class RequiredContextTests(unittest.TestCase):
    def test_matrix_still_produces_the_four_required_names(self):
        text = source(CI)
        self.assertIn("name: ${{ matrix.os }} / Python ${{ matrix.python }}", text)
        self.assertIn("os: [ubuntu-latest, windows-latest]", text)
        self.assertIn("python: ['3.13', '3.14']", text)
        for operating_system, version in (
            ("ubuntu-latest", "3.13"),
            ("ubuntu-latest", "3.14"),
            ("windows-latest", "3.13"),
            ("windows-latest", "3.14"),
        ):
            with self.subTest(operating_system=operating_system, version=version):
                self.assertIn(
                    f"{operating_system} / Python {version}",
                    ci_scope.REQUIRED_CONTEXTS,
                )

    def test_required_context_validates_the_manifest_before_running(self):
        text = source(CI)
        self.assertIn("Download the selection manifest", text)
        self.assertIn("python tools/ci_scope.py validate", text)
        self.assertIn("EXPECTED_PORTABLE: ${{ needs.changes.outputs.portable }}", text)
        self.assertIn("if-no-files-found: error", text)

    def test_licence_lint_runs_in_every_required_context(self):
        lines = source(CI).splitlines()
        index = next(
            position for position, line in enumerate(lines)
            if line.strip() == "- name: License declarations (REUSE)"
        )
        following = [line.strip() for line in lines[index + 1:index + 8]]
        run_index = next(
            position for position, line in enumerate(following)
            if line.startswith("run:")
        )
        self.assertFalse(
            [line for line in following[:run_index] if line.startswith("if:")],
            "the REUSE lint must not be conditional: a site-only diff still needs it",
        )
        self.assertEqual(following[run_index], "run: python -m reuse lint")

    def test_site_only_message_describes_the_preview_workflow_accurately(self):
        text = source(CI)
        self.assertNotIn("full tests covered by reference preview", text)
        self.assertIn("does not run the portable suite or REUSE", text)
        # The reference preview workflow itself must still not run REUSE, or the
        # corrected message would become the stale one.
        self.assertNotIn("reuse lint", source(PREVIEW))


class QualificationCoverageTests(unittest.TestCase):
    def test_nightly_full_matrix_is_scheduled(self):
        schedule = indented_block(source(CI), "schedule")
        self.assertTrue(
            any(line.startswith("- cron:") for line in schedule),
            "a nightly schedule entry is required",
        )

    def test_manual_full_override_is_dispatchable(self):
        dispatch = indented_block(source(CI), "workflow_dispatch")
        self.assertTrue(any(line.startswith("full:") for line in dispatch))

    def test_portable_suite_is_still_discovered_whole_when_selected(self):
        self.assertIn(
            "python -m unittest discover -s tests/portable -v", source(CI)
        )


if __name__ == "__main__":
    unittest.main()
