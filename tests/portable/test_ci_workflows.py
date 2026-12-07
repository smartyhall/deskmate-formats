"""Contract tests for the committed CI scheduling and selection wiring.

These read the workflow sources as text. They deliberately assert literal
strings: the four required check contexts are matched by job name, the
concurrency groups are the scheduling contract, and the fail-closed prerequisite
gate is what stops a skipped job from satisfying branch protection, so a rewrite
that changes any of them must fail here rather than silently alter what a
required check means.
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

# Reviewed immutable commits for the two artifact actions this workflow uses.
# A tag can be moved; a commit cannot. Keep the version comment for updates.
PINNED_ARTIFACT_ACTIONS = (
    (
        "actions/upload-artifact",
        "ea165f8d65b6e75b540449e92b4886f43607fa02",
        "v4.6.2",
    ),
    (
        "actions/download-artifact",
        "d3f86a106a0bac45b974a628896c90dbdf5c8093",
        "v4.3.0",
    ),
)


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


class FailClosedPrerequisiteTests(unittest.TestCase):
    """A skipped required context is not a passing one.

    GitHub skips a job whose `needs` dependency failed or was cancelled, and a
    skipped job leaves the required context unsatisfied on the pull request but
    reports nothing that fails. The matrix job therefore has to start anyway and
    fail itself.
    """

    def test_required_job_starts_even_when_its_prerequisite_did_not(self):
        block = indented_block(source(CI), "portable")
        self.assertIn("if: ${{ always() }}", block)
        self.assertIn("needs: changes", block)

    def test_unhappy_prerequisite_fails_the_required_job(self):
        block = indented_block(source(CI), "portable")
        self.assertIn("if: ${{ needs.changes.result != 'success' }}", block)
        self.assertIn("exit 1", block)
        # A success-only gate would silently skip the failing step and leave the
        # job green with nothing behind it.
        self.assertNotIn("if: ${{ needs.changes.result == 'success' }}", block)
        for result in ("failure", "cancelled", "skipped"):
            with self.subTest(result=result):
                gate = "needs.changes.result != 'success'"
                self.assertNotIn(
                    f"needs.changes.result == '{result}'", " ".join(block)
                )
                self.assertIn(gate, " ".join(block))


class ValidatedScopeTests(unittest.TestCase):
    """The job must run the scope the validator approved, not the raw job output."""

    def test_validate_step_publishes_what_it_validated(self):
        block = indented_block(source(CI), "portable")
        self.assertIn("id: selection", block)
        self.assertIn("run: python tools/ci_scope.py validate", block)

    def test_every_substantive_step_gates_on_the_validated_selection(self):
        block = indented_block(source(CI), "portable")
        validated = [
            line for line in block
            if line.startswith("if: ${{ steps.selection.outputs.")
        ]
        self.assertGreaterEqual(len(validated), 12)
        self.assertFalse(
            [
                line for line in block
                if "needs.changes.outputs.portable ==" in line
                and line.startswith("if:")
            ],
            "steps must not gate on the classifier's unvalidated output",
        )


class SelectiveScopeWorkflowTests(unittest.TestCase):
    """A reduced selection is executed through the validated manifest only.

    The workflow must not decide a scope of its own: the full inventory step and
    the selected-scope step are both gated on the mode the validator republished,
    and the observer/MCP prerequisites follow the validated selection rather than
    running unconditionally.
    """

    def test_full_inventory_runs_only_for_a_full_selection(self):
        block = indented_block(source(CI), "portable")
        index = block.index(
            "run: python -m unittest discover -s tests/portable -v"
        )
        self.assertEqual(
            block[index - 1],
            "if: ${{ steps.selection.outputs.mode == 'full-portable-suite' }}",
        )

    def test_reduced_selection_runs_the_validated_module_list(self):
        block = indented_block(source(CI), "portable")
        index = block.index(
            "run: python tools/run_ci_selection.py --manifest "
            "ci-selection/selection-manifest.json"
        )
        self.assertEqual(
            block[index - 1],
            "if: ${{ steps.selection.outputs.mode == "
            "'selected-portable-modules' }}",
        )

    def test_reduced_selection_is_not_a_skip_or_a_second_discovery(self):
        text = source(CI)
        self.assertNotIn("selected-portable-modules' }}\n        run: echo", text)
        self.assertNotIn("continue-on-error", text)

    def test_observer_and_mcp_follow_the_validated_selection(self):
        block = indented_block(source(CI), "portable")
        for resource in ("observer", "mcp"):
            with self.subTest(resource=resource):
                gates = [
                    line for line in block
                    if line == (
                        f"if: ${{{{ steps.selection.outputs.{resource} "
                        "== 'true' }}"
                    )
                ]
                self.assertEqual(len(gates), 2)

    def test_validator_republishes_the_scope_the_job_runs(self):
        text = source(CI)
        self.assertIn("id: selection", text)
        self.assertIn("run: python tools/ci_scope.py validate", text)
        self.assertIn(
            "EXPECTED_PORTABLE: ${{ needs.changes.outputs.portable }}", text
        )

    def test_no_substantive_step_reads_the_unvalidated_output(self):
        block = indented_block(source(CI), "portable")
        self.assertFalse([
            line for line in block
            if line.startswith("if:") and "needs.changes.outputs" in line
        ])

    def test_every_mode_is_recorded_for_the_job_summary(self):
        text = source(CI)
        for mode in (
            "site-only-licensing",
            "selected-portable-modules",
            "full-portable-suite",
        ):
            with self.subTest(mode=mode):
                self.assertIn(f"steps.selection.outputs.mode == '{mode}'", text)


class ActionPinningTests(unittest.TestCase):
    def test_artifact_actions_are_pinned_to_reviewed_commits(self):
        text = source(CI)
        for action, sha, version in PINNED_ARTIFACT_ACTIONS:
            with self.subTest(action=action):
                self.assertIn(f"uses: {action}@{sha} # {version}", text)
                self.assertNotIn(f"uses: {action}@v4", text)

    def test_pinned_commits_are_full_revisions(self):
        for action, sha, version in PINNED_ARTIFACT_ACTIONS:
            with self.subTest(action=action):
                self.assertRegex(sha, r"^[0-9a-f]{40}$")
                self.assertRegex(version, r"^v\d+\.\d+\.\d+$")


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

    def test_routine_routing_is_unchanged(self):
        # The site allowlist and the conservative default are Phase 1a's routing
        # contract; a later phase may change them deliberately, not by accident.
        self.assertEqual(ci_scope.SITE_DIRS, ("website/", "docs/site/"))
        self.assertTrue(ci_scope.needs_portable({"LICENSING.md"}))
        self.assertFalse(ci_scope.needs_portable({"website/src/base.njk"}))


if __name__ == "__main__":
    unittest.main()
