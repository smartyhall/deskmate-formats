"""Regression tests for shared invariant qualification (CI-OPT-002b).

CI-OPT-002b moves three checks into one shared Linux job and makes every required
context depend on that job's results. The risk it introduces is not a slower run;
it is a required context that stays green because the work it reports never
happened. These tests pin the two mechanisms that prevent that:

* structural — the shared job exists once, owns exactly the invariant checks, is
  not one of the four required names, and every required context both declares the
  dependency and fails on every non-success result from either prerequisite;
* contractual — the selection manifest records which job owns which check and which
  shared results each required context depends on, and the validator refuses a
  manifest that reroutes, duplicates, drops or un-declares them.

The workflow is read as text. The project has no YAML dependency by design, so the
parser below asserts the literal strings that carry meaning rather than pretending
to validate arbitrary YAML.
"""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later

import re
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
CI = ROOT / ".github/workflows/ci.yml"

sys.path.insert(0, str(ROOT / "tools"))
import ci_scope  # noqa: E402

REVISION = "d" * 40
CODE_PATH = "src/deskmate_formats/calendar.py"
SITE_PATHS = {"website/src/_includes/base.njk"}

# Which committed workflow step executes each check the manifest names. Keeping
# the map here means a renamed step, or a check that no longer has a step, fails a
# test instead of drifting out of the manifest.
INVARIANT_STEPS = {
    "reuse_lint": "License declarations (REUSE)",
    "static_analysis": "Static analysis",
    "repository_audit": "Audit repository content",
}
PLATFORM_STEPS = {
    "manifest_validation": "Validate the selection manifest (fail closed)",
    "wheel_build": "Build wheel and source archive",
    "wheel_install": "Install built wheel",
    "import_and_entry_points": "Check imports and CLI entry points",
    "portable_suite": "Portable tests only (no lab fixtures)",
    "observer_tests_without_image": "Observer tests without image dependency",
    "deployment_portability_tests": (
        "Deployment script portability tests (synthetic; no VM media)"
    ),
    "mcp_stdio_integration": (
        "Official MCP SDK stdio integration (synthetic native peer)"
    ),
}


def source(path=CI):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def job_blocks(text):
    """Return each top-level job's raw lines, keyed by job id."""
    lines = text.splitlines()
    start = next(
        position for position, line in enumerate(lines) if line.rstrip() == "jobs:"
    )
    blocks, current = {}, None
    for line in lines[start + 1:]:
        match = re.match(r"^ {2}([A-Za-z0-9_.-]+):\s*$", line)
        if match:
            current = match.group(1)
            blocks[current] = []
            continue
        if current is not None:
            blocks[current].append(line)
    return blocks


def step_blocks(block):
    """Split one job block into its ``- `` step entries."""
    starts = [
        position for position, line in enumerate(block)
        if re.match(r"^ {6}- ", line)
    ]
    return [
        block[position:(starts[follow + 1] if follow + 1 < len(starts) else len(block))]
        for follow, position in enumerate(starts)
    ]


def step_name(step):
    for line in step:
        match = re.match(r"^ {6}- name: (.+)$", line)
        if match:
            return match.group(1).strip()
    return None


def step_names(block):
    return [name for name in (step_name(step) for step in step_blocks(block)) if name]


def job_settings(block):
    """Return the job's own indent-4 ``key: value`` settings."""
    settings = {}
    for line in block:
        match = re.match(r"^ {4}([A-Za-z0-9_.-]+): (.+)$", line)
        if match:
            settings[match.group(1)] = match.group(2).strip()
    return settings


# The complete prerequisite gate. It is pinned literally because substring
# assertions on its two halves both hold when `||` is weakened to `&&`, and a
# conjunction skips the gate whenever only one prerequisite failed.
GATE_CONDITION = (
    "if: ${{ needs.changes.result != 'success' "
    "|| needs.invariants.result != 'success' }}"
)


def build(paths, *, event="pull_request", root=ROOT):
    return ci_scope.build_manifest(
        event=event, paths=set(paths), revision=REVISION, root=root,
        generated_at="2026-12-01T00:00:00Z",
    )


def gate_step(text):
    """Return the required context's prerequisite gate step from a workflow text."""
    return next(
        step for step in step_blocks(job_blocks(text)["portable"])
        if step_name(step) == "Require successful qualification prerequisites"
    )


def assert_complete_gate(test, text):
    """Assert the gate is the complete logical OR of both prerequisites and exits."""
    gate = gate_step(text)
    test.assertEqual(
        [line.strip() for line in gate if line.strip().startswith("if:")],
        [GATE_CONDITION],
    )
    test.assertTrue(any("exit 1" in line for line in gate))


class SharedJobStructureTests(unittest.TestCase):
    def setUp(self):
        self.jobs = job_blocks(source())
        self.shared = self.jobs[ci_scope.SHARED_JOB_ID]
        self.matrix = self.jobs["portable"]

    def test_shared_job_runs_once_on_one_linux_runner(self):
        settings = job_settings(self.shared)
        self.assertEqual(settings.get("runs-on"), "ubuntu-latest")
        self.assertEqual(settings.get("if"), "${{ always() }}")
        self.assertEqual(settings.get("needs"), "changes")

    def test_shared_job_name_cannot_be_mistaken_for_a_required_context(self):
        name = job_settings(self.shared).get("name")
        self.assertEqual(name, ci_scope.SHARED_JOB_NAME)
        self.assertNotIn(name, ci_scope.REQUIRED_CONTEXTS)
        # The four protected names are still produced by the matrix job alone.
        self.assertEqual(
            job_settings(self.matrix).get("name"),
            "${{ matrix.os }} / Python ${{ matrix.python }}",
        )

    def test_only_the_shared_job_runs_the_invariant_checks(self):
        shared_steps = step_names(self.shared)
        matrix_steps = step_names(self.matrix)
        for check, step in INVARIANT_STEPS.items():
            with self.subTest(check=check):
                self.assertIn(step, shared_steps)
                self.assertNotIn(step, matrix_steps)

    def test_each_leg_installs_the_reuse_cli_its_tests_invoke(self):
        # Consolidating the licensing *check* does not make REUSE optional for the
        # matrix. The portable suite drives the Supervisor checkpoint validation,
        # which runs `python -m reuse lint` on the controller interpreter, so the
        # tool is a test dependency of all four legs. At head 9eb8a05 every leg
        # installed only `build`; the reuse step exited 1 with no module and four
        # Supervisor tests failed on all four legs (run 46621613576).
        install = next(
            step for step in step_blocks(self.matrix)
            if step_name(step) == "Install the build backend and the test dependencies"
        )
        run = " ".join(install)
        self.assertIn('"reuse[charset-normalizer]"', run)
        self.assertIn("python -m pip install build", run)

    def test_the_portable_suite_still_depends_on_the_reuse_cli(self):
        # The reason the dependency is retained above. If the Supervisor procedures
        # ever stop invoking REUSE, this test is the place that says so, rather than
        # the matrix install quietly carrying an unused tool.
        procedures = (
            ROOT / "src/deskmate_formats/supervisor/procedures.py"
        ).read_text(encoding="utf-8")
        self.assertIn('return ["-m", "reuse", "lint"]', procedures)
        workspace = (
            ROOT / "src/deskmate_formats/supervisor/workspace.py"
        ).read_text(encoding="utf-8")
        self.assertIn('("reuse", ("tool", "-m", "reuse", "lint"))', workspace)

    def test_required_contexts_keep_platform_specific_qualification(self):
        matrix_steps = step_names(self.matrix)
        for check, step in PLATFORM_STEPS.items():
            with self.subTest(check=check):
                self.assertIn(step, matrix_steps)
        # Wheel building, installation and import qualification specifically must
        # never leave the four required contexts (objective item 4).
        for step in ("Build wheel and source archive", "Install built wheel",
                     "Check imports and CLI entry points"):
            with self.subTest(step=step):
                self.assertIn(step, matrix_steps)

    def test_shared_job_builds_the_archives_the_audit_reads(self):
        # tools/audit_repository.py walks dist/ and inside each archive. An audit
        # without a build would report success having examined no packaged content,
        # which is exactly the quiet reduction this change must avoid.
        names = step_names(self.shared)
        self.assertIn("Build archives for the repository audit", names)
        self.assertLess(
            names.index("Build archives for the repository audit"),
            names.index(INVARIANT_STEPS["repository_audit"]),
        )
        build_step = next(
            step for step in step_blocks(self.shared)
            if step_name(step) == "Build archives for the repository audit"
        )
        self.assertTrue(any("python -m build" in line for line in build_step))


class FailClosedDependencyTests(unittest.TestCase):
    def setUp(self):
        self.shared = " ".join(job_blocks(source())[ci_scope.SHARED_JOB_ID])
        self.matrix = " ".join(job_blocks(source())["portable"])

    def test_required_contexts_depend_on_the_shared_results(self):
        self.assertIn("needs: [changes, invariants]", self.matrix)
        self.assertIn("if: ${{ always() }}", self.matrix)

    def test_every_non_success_state_fails_the_required_context(self):
        # `!= 'success'` covers failure, cancellation, skip and any future result
        # name. An equality gate against one bad state would let the others pass.
        self.assertIn("if: ${{ needs.changes.result != 'success'", self.matrix)
        self.assertIn("needs.invariants.result != 'success'", self.matrix)
        for prerequisite in ("changes", "invariants"):
            with self.subTest(prerequisite=prerequisite):
                self.assertNotIn(f"needs.{prerequisite}.result == 'success'", self.matrix)
        for result in ("failure", "cancelled", "skipped"):
            with self.subTest(result=result):
                self.assertNotIn(f"needs.invariants.result == '{result}'", self.matrix)

    def test_required_context_does_not_continue_past_a_failed_gate(self):
        assert_complete_gate(self, source())
        for line in gate_step(source()):
            if line.strip().startswith("continue-on-error"):
                self.fail("a failing prerequisite gate must not continue on error")

    def test_gate_assertion_rejects_a_weakened_conjunction(self):
        # Mutation control for the assertion above. Substring checks on the two
        # halves of the condition still hold when `||` becomes `&&`, so the whole
        # condition has to be pinned for the regression to be real.
        weakened = source().replace(
            GATE_CONDITION, GATE_CONDITION.replace(" || ", " && ")
        )
        self.assertNotEqual(weakened, source())
        joined = " ".join(job_blocks(weakened)["portable"])
        self.assertIn("if: ${{ needs.changes.result != 'success'", joined)
        self.assertIn("needs.invariants.result != 'success'", joined)
        with self.assertRaises(AssertionError):
            assert_complete_gate(self, weakened)

    def test_shared_job_is_itself_fail_closed_on_classification(self):
        self.assertIn("needs: changes", self.shared)
        self.assertIn("if: ${{ always() }}", self.shared)
        self.assertIn("if: ${{ needs.changes.result != 'success' }}", self.shared)
        self.assertIn("exit 1", self.shared)

    def test_no_job_marks_a_failed_prerequisite_as_neutral(self):
        text = source()
        self.assertNotIn("continue-on-error: true", text)


class ManifestAllocationTests(unittest.TestCase):
    def test_full_selection_records_the_complete_allocation(self):
        allocation = build({CODE_PATH})["check_allocation"]
        shared = allocation["shared_invariant_job"]
        self.assertEqual(shared["id"], ci_scope.SHARED_JOB_ID)
        self.assertEqual(shared["name"], ci_scope.SHARED_JOB_NAME)
        self.assertEqual(shared["runner"], "ubuntu-latest")
        self.assertEqual(sorted(shared["allocated_checks"]),
                         sorted(ci_scope.INVARIANT_CHECKS))
        self.assertEqual(sorted(shared["active_checks"]),
                         sorted(ci_scope.INVARIANT_CHECKS))
        self.assertEqual(shared["unconditional_checks"], ["reuse_lint"])

    def test_site_only_selection_keeps_licensing_and_nothing_else_shared(self):
        allocation = build(SITE_PATHS)["check_allocation"]
        shared = allocation["shared_invariant_job"]
        self.assertEqual(shared["active_checks"], ["reuse_lint"])
        self.assertEqual(
            allocation["required_contexts"]["active_platform_checks"],
            ["manifest_validation"],
        )

    def test_every_required_context_declares_the_shared_dependency(self):
        allocation = build({CODE_PATH})["check_allocation"]
        contexts = allocation["required_contexts"]["contexts"]
        self.assertEqual(sorted(contexts), sorted(ci_scope.REQUIRED_CONTEXTS))
        for name, entry in contexts.items():
            with self.subTest(context=name):
                self.assertIn(ci_scope.SHARED_JOB_ID, entry["depends_on"])
                self.assertIn("changes", entry["depends_on"])
                self.assertEqual(sorted(entry["inherits_shared_checks"]),
                                 sorted(ci_scope.INVARIANT_CHECKS))

    def test_allocation_names_only_checks_the_workflow_actually_runs(self):
        shared_steps = step_names(job_blocks(source())[ci_scope.SHARED_JOB_ID])
        matrix_steps = step_names(job_blocks(source())["portable"])
        allocation = build({CODE_PATH})["check_allocation"]
        self.assertEqual(
            sorted(allocation["shared_invariant_job"]["allocated_checks"]),
            sorted(INVARIANT_STEPS),
        )
        self.assertEqual(
            sorted(allocation["required_contexts"]["platform_checks"]),
            sorted(PLATFORM_STEPS),
        )
        for check in allocation["shared_invariant_job"]["allocated_checks"]:
            self.assertIn(INVARIANT_STEPS[check], shared_steps)
        for check in allocation["required_contexts"]["platform_checks"]:
            self.assertIn(PLATFORM_STEPS[check], matrix_steps)

    def test_manifest_is_valid_for_both_selection_modes(self):
        for paths, portable in (({CODE_PATH}, "true"), (SITE_PATHS, "false")):
            manifest = build(paths)
            with self.subTest(portable=portable):
                self.assertEqual(
                    ci_scope.validate_manifest(
                        manifest, root=ROOT, expected_portable=portable,
                    ),
                    [],
                )


class ManifestAllocationValidationTests(unittest.TestCase):
    def assertRefused(self, manifest, fragment):
        problems = ci_scope.validate_manifest(manifest, root=ROOT)
        self.assertTrue(problems, "the manifest was accepted")
        self.assertIn(fragment, " | ".join(problems))

    def test_missing_allocation_is_refused(self):
        manifest = build({CODE_PATH})
        del manifest["check_allocation"]
        self.assertRefused(manifest, "check_allocation is missing")

    def test_shared_job_cannot_be_renamed_to_a_required_context(self):
        manifest = build({CODE_PATH})
        manifest["check_allocation"]["shared_invariant_job"]["name"] = (
            "ubuntu-latest / Python 3.13"
        )
        self.assertRefused(manifest, "cannot be mistaken for a required context")

    def test_moving_a_platform_check_into_the_shared_job_is_refused(self):
        manifest = build({CODE_PATH})
        manifest["check_allocation"]["shared_invariant_job"][
            "allocated_checks"
        ].append("wheel_build")
        self.assertRefused(manifest, "must own exactly the OS-independent checks")

    def test_moving_an_invariant_check_back_into_a_context_is_refused(self):
        manifest = build({CODE_PATH})
        contexts = manifest["check_allocation"]["required_contexts"]
        entry = contexts["contexts"][ci_scope.REQUIRED_CONTEXTS[0]]
        entry["platform_checks"].append("reuse_lint")
        entry["active_platform_checks"].append("reuse_lint")
        self.assertRefused(manifest, "must not duplicate the shared invariant checks")

    def test_dropping_a_shared_check_from_a_context_is_refused(self):
        manifest = build({CODE_PATH})
        contexts = manifest["check_allocation"]["required_contexts"]
        contexts["contexts"][ci_scope.REQUIRED_CONTEXTS[0]][
            "inherits_shared_checks"
        ] = ["reuse_lint"]
        self.assertRefused(manifest, "must inherit every shared invariant check")

    def test_required_context_that_stops_depending_on_the_shared_job_is_refused(self):
        manifest = build({CODE_PATH})
        contexts = manifest["check_allocation"]["required_contexts"]
        contexts["contexts"][ci_scope.REQUIRED_CONTEXTS[2]]["depends_on"] = ["changes"]
        self.assertRefused(manifest, "must depend on the shared invariant checks")

    def test_all_required_contexts_must_make_the_same_dependency_claim(self):
        manifest = build({CODE_PATH})
        manifest["check_allocation"]["required_contexts"]["depends_on"] = ["changes"]
        self.assertRefused(
            manifest, "must depend on both the change classification"
        )

    def test_missing_required_context_in_the_allocation_is_refused(self):
        manifest = build({CODE_PATH})
        contexts = manifest["check_allocation"]["required_contexts"]["contexts"]
        del contexts[ci_scope.REQUIRED_CONTEXTS[1]]
        self.assertRefused(manifest, "must name exactly the four required check contexts")

    def test_context_cannot_claim_a_different_runner_or_interpreter(self):
        manifest = build({CODE_PATH})
        contexts = manifest["check_allocation"]["required_contexts"]["contexts"]
        contexts[ci_scope.REQUIRED_CONTEXTS[3]]["python"] = "3.12"
        self.assertRefused(manifest, "does not match its matrix runner and interpreter")

    def test_site_only_allocation_cannot_keep_the_invariant_checks_active(self):
        manifest = build(SITE_PATHS)
        manifest["check_allocation"]["shared_invariant_job"]["active_checks"] = list(
            ci_scope.INVARIANT_CHECKS
        )
        self.assertRefused(manifest, "active_checks must be")

    def test_site_only_context_cannot_claim_platform_checks(self):
        manifest = build(SITE_PATHS)
        contexts = manifest["check_allocation"]["required_contexts"]
        contexts["contexts"][ci_scope.REQUIRED_CONTEXTS[0]][
            "active_platform_checks"
        ] = list(ci_scope.PLATFORM_CHECKS)
        self.assertRefused(
            manifest, "must run only manifest validation for a site-only selection"
        )

    def test_licensing_cannot_become_a_selection_gated_shared_check(self):
        manifest = build({CODE_PATH})
        shared = manifest["check_allocation"]["shared_invariant_job"]
        shared["unconditional_checks"] = []
        shared["selection_gated_checks"] = list(ci_scope.INVARIANT_CHECKS)
        self.assertRefused(
            manifest, "checks.reuse_lint must be an unconditional shared check"
        )

    def test_shared_check_lists_must_partition_the_allocation(self):
        manifest = build({CODE_PATH})
        shared = manifest["check_allocation"]["shared_invariant_job"]
        shared["selection_gated_checks"] = ["static_analysis"]
        self.assertRefused(manifest, "must partition allocated_checks")

    def test_an_unconditional_check_must_also_be_active(self):
        # "Ruff and the audit always run" and "Ruff and the audit are inactive"
        # are contradictory claims the partition check cannot see, because it only
        # compares the two declarations with each other.
        manifest = build(SITE_PATHS)
        shared = manifest["check_allocation"]["shared_invariant_job"]
        shared["unconditional_checks"] = list(ci_scope.INVARIANT_CHECKS)
        shared["selection_gated_checks"] = []
        self.assertRefused(manifest, "unconditional_checks must also be active")

    def test_the_aggregate_platform_inventory_cannot_be_reduced(self):
        manifest = build({CODE_PATH})
        contexts = manifest["check_allocation"]["required_contexts"]
        contexts["platform_checks"] = [
            "manifest_validation", *ci_scope.GUARDED_PLATFORM_CHECKS
        ]
        self.assertRefused(
            manifest, "must declare the complete platform-check inventory"
        )

    def test_a_context_platform_inventory_cannot_be_reduced(self):
        manifest = build({CODE_PATH})
        contexts = manifest["check_allocation"]["required_contexts"]["contexts"]
        contexts[ci_scope.REQUIRED_CONTEXTS[1]]["platform_checks"] = [
            "manifest_validation", *ci_scope.GUARDED_PLATFORM_CHECKS
        ]
        self.assertRefused(
            manifest,
            "required context 'ubuntu-latest / Python 3.14' must declare the "
            "complete platform-check inventory",
        )

    def test_context_cannot_give_up_platform_qualification(self):
        manifest = build({CODE_PATH})
        contexts = manifest["check_allocation"]["required_contexts"]
        reduced = [
            check for check in ci_scope.PLATFORM_CHECKS
            if check not in ci_scope.GUARDED_PLATFORM_CHECKS
        ] + ["manifest_validation"]
        contexts["platform_checks"] = reduced
        contexts["contexts"][ci_scope.REQUIRED_CONTEXTS[0]][
            "platform_checks"
        ] = reduced
        self.assertRefused(manifest, "must keep platform-specific qualification")

    def test_full_selection_must_run_every_platform_check(self):
        manifest = build({CODE_PATH})
        contexts = manifest["check_allocation"]["required_contexts"]
        contexts["active_platform_checks"] = ["manifest_validation"]
        self.assertRefused(
            manifest, "a full selection must run every platform check"
        )

    def test_shared_job_must_depend_on_the_classification_only(self):
        manifest = build({CODE_PATH})
        manifest["check_allocation"]["shared_invariant_job"]["depends_on"] = []
        self.assertRefused(
            manifest, "must depend on the change classification only"
        )

    def test_consistent_rerouting_is_still_refused(self):
        # Everything is self-consistent: the audit moves into the required
        # contexts, every list agrees, and only the allocation contract can see
        # that four machines would run an OS-independent check again.
        manifest = build({CODE_PATH})
        allocation = manifest["check_allocation"]
        shared = allocation["shared_invariant_job"]
        shared["allocated_checks"] = ["reuse_lint", "static_analysis"]
        shared["selection_gated_checks"] = ["static_analysis"]
        shared["active_checks"] = ["reuse_lint", "static_analysis"]
        contexts = allocation["required_contexts"]
        contexts["inherited_checks"] = ["reuse_lint", "static_analysis"]
        for context in contexts["contexts"].values():
            context["inherits_shared_checks"] = ["reuse_lint", "static_analysis"]
        manifest["checks"]["repository_audit"] = True
        self.assertRefused(manifest, "must own exactly the OS-independent checks")


if __name__ == "__main__":
    unittest.main()
