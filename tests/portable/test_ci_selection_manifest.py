"""Tests for the versioned CI selection manifest and its fail-closed validation."""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later

import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import ci_scope  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
REVISION = "b" * 40
SITE_PATHS = {"website/src/_includes/base.njk", "docs/site/page-map.json"}
CODE_PATH = "src/deskmate_formats/calendar.py"


def build(paths, *, event="pull_request", fallback=None, full_requested=None):
    return ci_scope.build_manifest(
        event=event, paths=set(paths), revision=REVISION, root=ROOT,
        fallback=fallback, full_requested=full_requested,
        generated_at="2026-12-01T00:00:00Z",
    )


def clone(manifest):
    return json.loads(json.dumps(manifest))


class ManifestEmissionTests(unittest.TestCase):
    def test_site_only_diff_skips_the_matrix_but_keeps_licensing(self):
        manifest = build(SITE_PATHS)
        selection = manifest["selection"]
        self.assertFalse(selection["portable_matrix"])
        self.assertFalse(selection["full"])
        self.assertEqual(selection["mode"], ci_scope.SITE_ONLY_SELECTION)
        self.assertEqual(selection["modules"], [])
        self.assertEqual(
            selection["omitted"], ci_scope.portable_modules(ROOT)
        )
        self.assertTrue(manifest["checks"]["reuse_lint"])
        self.assertIsNone(manifest["fallback"])
        self.assertEqual(manifest["classification"]["category"], "site-only")

    def test_mixed_diff_selects_the_union_of_requiring_paths(self):
        manifest = build(SITE_PATHS | {CODE_PATH})
        self.assertTrue(manifest["selection"]["portable_matrix"])
        self.assertTrue(manifest["selection"]["full"])
        self.assertEqual(manifest["classification"]["category"], "mixed")
        self.assertEqual(
            manifest["classification"]["other_paths"], [CODE_PATH]
        )
        self.assertEqual(
            manifest["selection"]["modules"], ci_scope.portable_modules(ROOT)
        )
        self.assertEqual(manifest["selection"]["omitted"], [])

    def test_unknown_path_stays_conservative(self):
        manifest = build({"LICENSING.md", "tools/ci_scope.py"})
        self.assertTrue(manifest["selection"]["portable_matrix"])
        self.assertEqual(manifest["classification"]["category"], "non-site")

    def test_empty_or_failed_classification_falls_back_to_full(self):
        empty = build(set())
        self.assertTrue(empty["selection"]["portable_matrix"])
        self.assertEqual(empty["fallback"], "empty-selection")
        self.assertEqual(empty["classification"]["category"], "unknown")

        failed = build({CODE_PATH}, fallback="classifier-error")
        self.assertTrue(failed["selection"]["portable_matrix"])
        self.assertEqual(failed["fallback"], "classifier-error")

    def test_scheduled_and_manual_runs_always_select_everything(self):
        scheduled = build(set(), event="schedule")
        self.assertEqual(scheduled["classification"]["category"], "scheduled")
        self.assertTrue(scheduled["selection"]["full"])
        self.assertEqual(scheduled["concurrency_basis"], "unique-per-run")
        self.assertTrue(scheduled["qualification_scope"]["scheduled_full_matrix"])

        dispatch = build(set(), event="workflow_dispatch", full_requested=True)
        self.assertEqual(dispatch["classification"]["category"], "manual")
        self.assertTrue(dispatch["selection"]["full"])
        self.assertTrue(dispatch["qualification_scope"]["manual_full_override"])

    def test_dispatch_override_cannot_reduce_coverage(self):
        manifest = build(
            {CODE_PATH}, event="workflow_dispatch", full_requested=False,
        )
        self.assertTrue(manifest["selection"]["full"])
        self.assertTrue(manifest["selection"]["portable_matrix"])
        self.assertIn("full matrix stands", manifest["classification"]["reason"])

    def test_pull_request_is_keyed_by_number_other_events_by_run(self):
        self.assertEqual(
            build(SITE_PATHS)["concurrency_basis"], "pull-request-number"
        )
        self.assertEqual(
            build({CODE_PATH}, event="push")["concurrency_basis"], "unique-per-run"
        )

    def test_qualification_scope_records_the_trigger_prediction(self):
        # A leading-article path triggers routine browser qualification.
        article = build({"docs/reference/tandy-filer-format.md"})
        self.assertTrue(
            article["qualification_scope"]["reference_browser_qualification"][
                "trigger_expected"
            ]
        )
        self.assertTrue(
            article["qualification_scope"]["reference_site_preview"][
                "trigger_expected"
            ]
        )
        # A code-only path predicts neither reference workflow.
        code = build({CODE_PATH})
        self.assertFalse(
            code["qualification_scope"]["reference_browser_qualification"][
                "trigger_expected"
            ]
        )
        self.assertFalse(
            code["qualification_scope"]["reference_site_preview"][
                "trigger_expected"
            ]
        )
        # A push run never triggers routine qualification.
        pushed = build({CODE_PATH}, event="push")
        self.assertFalse(
            pushed["qualification_scope"]["reference_browser_qualification"][
                "trigger_expected"
            ]
        )

    def test_manifest_records_the_four_required_contexts_literally(self):
        self.assertEqual(
            build({CODE_PATH})["required_contexts"],
            [
                "ubuntu-latest / Python 3.13",
                "ubuntu-latest / Python 3.14",
                "windows-latest / Python 3.13",
                "windows-latest / Python 3.14",
            ],
        )


class ManifestValidationTests(unittest.TestCase):
    def assertValid(self, manifest, **expectations):
        problems = ci_scope.validate_manifest(manifest, root=ROOT, **expectations)
        self.assertEqual(problems, [])

    def assertInvalid(self, manifest, fragment, **expectations):
        problems = ci_scope.validate_manifest(manifest, root=ROOT, **expectations)
        self.assertTrue(problems, "the manifest was accepted")
        joined = " | ".join(problems)
        self.assertIn(fragment, joined)

    def test_every_event_produces_a_valid_manifest(self):
        cases = (
            ("pull_request", SITE_PATHS, None),
            ("pull_request", {CODE_PATH}, None),
            ("pull_request", SITE_PATHS | {CODE_PATH}, None),
            ("push", SITE_PATHS, None),
            ("push", {CODE_PATH}, None),
            ("push", set(), None),
            ("pull_request", {"AGENTS.md"}, "invalid-revision"),
            ("workflow_dispatch", set(), None),
            ("schedule", set(), None),
        )
        for event, paths, fallback in cases:
            manifest = build(paths, event=event, fallback=fallback)
            with self.subTest(event=event, paths=sorted(paths)):
                self.assertValid(
                    manifest,
                    expected_event=event,
                    expected_portable="true"
                    if manifest["selection"]["portable_matrix"] else "false",
                    expected_revision=REVISION,
                )

    def test_valid_manifest_round_trips_through_a_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "selection-manifest.json"
            path.write_text(json.dumps(build(SITE_PATHS)), encoding="utf-8")
            problems = ci_scope.validate_manifest(
                ci_scope.load_manifest(path), root=ROOT,
                expected_portable="false",
            )
        self.assertEqual(problems, [])

    def test_missing_empty_and_malformed_manifests_are_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            missing = directory / "absent.json"
            with self.assertRaises(ci_scope.ManifestError):
                ci_scope.load_manifest(missing)
            empty = directory / "empty.json"
            empty.write_text("  \n", encoding="utf-8")
            with self.assertRaises(ci_scope.ManifestError):
                ci_scope.load_manifest(empty)
            malformed = directory / "malformed.json"
            malformed.write_text('{"schema_version": 1,', encoding="utf-8")
            with self.assertRaises(ci_scope.ManifestError):
                ci_scope.load_manifest(malformed)
            not_an_object = directory / "list.json"
            not_an_object.write_text("[]", encoding="utf-8")
            with self.assertRaises(ci_scope.ManifestError):
                ci_scope.load_manifest(not_an_object)

    def test_unsupported_schema_version_is_refused(self):
        manifest = build({CODE_PATH})
        manifest["schema_version"] = ci_scope.SCHEMA_VERSION + 1
        self.assertInvalid(manifest, "unsupported schema_version")

    def test_nonexistent_module_is_refused(self):
        manifest = build({CODE_PATH})
        manifest["selection"]["modules"].append("tests/portable/test_absent.py")
        self.assertInvalid(manifest, "modules that do not exist")

    def test_missing_module_is_an_inconsistent_full_selection(self):
        manifest = build({CODE_PATH})
        manifest["selection"]["modules"].pop()
        self.assertInvalid(manifest, "does not match the modules discovered")

    def test_empty_full_selection_is_refused(self):
        manifest = build({CODE_PATH})
        manifest["selection"]["modules"] = []
        self.assertInvalid(manifest, "names no test modules")

    def test_site_only_selection_must_record_what_it_omits(self):
        manifest = build(SITE_PATHS)
        manifest["selection"]["omitted"] = []
        self.assertInvalid(manifest, "must record the modules it omits")

    def test_site_only_selection_must_keep_licensing(self):
        manifest = build(SITE_PATHS)
        manifest["checks"]["reuse_lint"] = False
        self.assertInvalid(manifest, "checks.reuse_lint must be true")

    def test_inconsistent_portable_flag_is_refused(self):
        manifest = build(SITE_PATHS)
        manifest["selection"]["portable_matrix"] = True
        manifest["selection"]["full"] = True
        manifest["checks"]["portable_matrix"] = True
        manifest["qualification_scope"]["portable_matrix"] = True
        self.assertInvalid(manifest, "must not run the portable matrix")

    def test_workflow_gated_value_must_agree_with_the_manifest(self):
        manifest = build(SITE_PATHS)
        self.assertInvalid(
            manifest, "disagrees with the value the workflow gated on",
            expected_portable="true",
        )

    def test_site_category_cannot_name_a_non_site_path(self):
        manifest = build(SITE_PATHS)
        manifest["changed_paths"].append(CODE_PATH)
        self.assertInvalid(manifest, "does not match the classified site")

    def test_scheduled_run_cannot_claim_reduced_coverage(self):
        manifest = build(set(), event="schedule")
        manifest["selection"]["mode"] = ci_scope.SITE_ONLY_SELECTION
        manifest["selection"]["full"] = False
        manifest["selection"]["portable_matrix"] = False
        manifest["selection"]["modules"] = []
        manifest["selection"]["omitted"] = ci_scope.portable_modules(ROOT)
        manifest["checks"]["portable_matrix"] = False
        manifest["qualification_scope"]["portable_matrix"] = False
        self.assertInvalid(manifest, "full portable matrix")

    def test_stale_event_and_revision_are_refused(self):
        manifest = build({CODE_PATH})
        self.assertInvalid(manifest, "does not match this run's event",
                           expected_event="push")
        self.assertInvalid(manifest, "does not match this run's revision",
                           expected_revision="c" * 40)

    def test_renamed_required_context_is_refused(self):
        manifest = build({CODE_PATH})
        manifest["required_contexts"][0] = "ubuntu-latest / Python 3.13 (shard 1)"
        self.assertInvalid(manifest, "four required check contexts")

    def test_fallback_must_be_a_known_reason(self):
        manifest = build({CODE_PATH}, fallback="classifier-error")
        manifest["fallback"] = "looks-fine"
        self.assertInvalid(manifest, "not a recognised fail-closed reason")

    def test_fallback_cannot_be_attached_to_a_confident_selection(self):
        manifest = build({CODE_PATH})
        manifest["fallback"] = "classifier-error"
        self.assertInvalid(manifest, "the classification is 'non-site'")

    def test_concurrency_basis_is_checked(self):
        manifest = build(SITE_PATHS)
        manifest["concurrency_basis"] = "unique-per-run"
        self.assertInvalid(manifest, "concurrency_basis must be")

    def test_qualification_scope_flags_are_checked(self):
        manifest = build({CODE_PATH}, event="workflow_dispatch")
        manifest["qualification_scope"]["manual_full_override"] = False
        self.assertInvalid(manifest, "manual_full_override must be True")


if __name__ == "__main__":
    unittest.main()
