"""Tests for the versioned CI selection manifest and its fail-closed validation.

Schema version 2 adds the documentation and format tiers. These tests pin the
parts a later edit is most likely to loosen by accident: the four required
contexts, the mandatory checks that run for every portable selection, the rule
that an unresolved or fallback classification can never reduce coverage, and the
recomputation that refuses a manifest whose selection does not follow from its
own changed paths.
"""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later

import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import ci_scope  # noqa: E402
import ci_test_dependencies  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
REVISION = "b" * 40
SITE_PATHS = {"website/src/_includes/base.njk", "docs/site/page-map.json"}
CODE_PATH = "src/deskmate_formats/calendar/personal.py"
# A format group with a recorded hosted qualification, so its closure executes.
QUALIFIED_CODE_PATH = "src/deskmate_formats/draw.py"
PROSE_PATH = "docs/research/ci-performance-baseline-001-20261129.md"
ARTICLE_PATH = "docs/history/introduction.md"
FULL = ci_scope.FULL_SELECTION
SELECTED = ci_scope.SELECTED_SELECTION
SITE = ci_scope.SITE_ONLY_SELECTION


def build(paths, *, event="pull_request", fallback=None, full_requested=None):
    return ci_scope.build_manifest(
        event=event, paths=set(paths), revision=REVISION, root=ROOT,
        fallback=fallback, full_requested=full_requested,
        generated_at="2026-12-07T00:00:00Z",
    )


def clone(manifest):
    return json.loads(json.dumps(manifest))


def problems(manifest, *, event="pull_request", portable=None, revision=REVISION,
             gating=True):
    if portable is None:
        portable = str(manifest["selection"]["portable_matrix"]).lower()
    return ci_scope.validate_manifest(
        manifest, expected_event=event, expected_portable=portable,
        expected_revision=revision, root=ROOT, require_gating=gating,
    )


class EmissionTests(unittest.TestCase):
    def test_site_only_diff_skips_the_matrix_but_keeps_licensing(self):
        manifest = build(SITE_PATHS)
        selection = manifest["selection"]
        self.assertEqual(selection["mode"], SITE)
        self.assertFalse(selection["portable_matrix"])
        self.assertEqual(selection["modules"], [])
        self.assertEqual(selection["omitted"], ci_scope.portable_modules(ROOT))
        self.assertTrue(manifest["checks"]["reuse_lint"])
        self.assertEqual(manifest["classification"]["tier"], "site-licensing")
        self.assertEqual(problems(manifest), [])

    def test_documentation_prose_selects_only_consumers_and_contracts(self):
        manifest = build({PROSE_PATH})
        selection = manifest["selection"]
        self.assertEqual(manifest["classification"]["category"],
                         "documentation-prose")
        self.assertEqual(manifest["classification"]["tier"], "documentation")
        self.assertIsNone(manifest["classification"]["group"])
        self.assertEqual(selection["mode"], SELECTED)
        self.assertTrue(selection["portable_matrix"])
        self.assertFalse(selection["full"])
        self.assertIn("tests.portable.test_repository_audit", selection["modules"])
        self.assertIn("tests.portable.test_reference_pages", selection["modules"])
        self.assertIn("tests.portable.test_ci_scope", selection["modules"])
        self.assertLess(len(selection["modules"]), 40)
        self.assertTrue(selection["omitted"])
        self.assertEqual(
            sorted(selection["modules"] + selection["omitted"]),
            ci_scope.portable_modules(ROOT),
        )
        self.assertEqual(problems(manifest), [])

    def test_published_article_is_its_own_category_with_the_same_selection(self):
        prose = build({PROSE_PATH})
        article = build({ARTICLE_PATH})
        self.assertEqual(article["classification"]["category"],
                         "documentation-article")
        self.assertEqual(
            article["classification"]["tier"], "documentation",
        )
        # Both tiers derive the same documentation closure. The article tier
        # narrows only when its own hosted record exists; otherwise it runs the
        # whole suite and records that same closure as a withheld candidate.
        if "documentation-article" in ci_scope.HOSTED_QUALIFIED:
            self.assertEqual(article["selection"]["mode"], SELECTED)
            self.assertEqual(
                article["selection"]["qualification"]["status"],
                "hosted-qualified",
            )
            self.assertEqual(
                article["selection"]["modules"], prose["selection"]["modules"],
            )
        else:
            self.assertEqual(article["selection"]["mode"], FULL)
            self.assertEqual(
                article["selection"]["qualification"]["status"],
                "awaiting-hosted-qualification",
            )
            self.assertEqual(
                article["selection"]["qualification"]["candidate"]["modules"],
                prose["selection"]["modules"],
            )
        self.assertTrue(
            article["qualification_scope"]["reference_browser_qualification"][
                "trigger_expected"
            ]
        )
        self.assertEqual(problems(article), [])

    def test_documentation_metadata_is_bounded_to_inert_documentation(self):
        paths = {
            ARTICLE_PATH,
            "docs/evidence/86box-guest-canary.json",
            "docs/evidence/86box-guest-canary.json.license",
            "docs/research/ci-opt-003-selective-testing-20261207.md.license",
            "README.md",
        }
        manifest = build(paths)
        classification = manifest["classification"]
        self.assertEqual(classification["category"], "documentation-metadata")
        self.assertEqual(classification["tier"], "documentation")
        self.assertIsNone(classification["group"])
        selection = manifest["selection"]
        qualification = selection["qualification"]
        if "documentation-metadata" in ci_scope.HOSTED_QUALIFIED:
            self.assertEqual(selection["mode"], SELECTED)
            self.assertEqual(qualification["status"], "hosted-qualified")
            modules = selection["modules"]
        else:
            self.assertEqual(selection["mode"], FULL)
            self.assertEqual(
                qualification["status"], "awaiting-hosted-qualification",
            )
            modules = qualification["candidate"]["modules"]
        self.assertIn("tests.portable.test_repository_audit", modules)
        self.assertIn("tests.portable.test_reference_pages", modules)
        self.assertIn("tests.portable.test_ci_scope", modules)
        self.assertLess(len(modules), 40)
        self.assertEqual(problems(manifest), [])

    def test_documentation_metadata_selects_test_readers_of_inert_data(self):
        manifest = build({"docs/evidence/historical-utility-qualification-001.json"})
        self.assertEqual(
            manifest["classification"]["category"], "documentation-metadata",
        )
        selection = manifest["selection"]
        modules = (
            selection["modules"] if selection["mode"] == SELECTED
            else selection["qualification"]["candidate"]["modules"]
        )
        self.assertIn("tests.portable.test_historical_utility_fixtures", modules)
        self.assertEqual(problems(manifest), [])

    def test_consumed_documentation_json_keeps_the_full_suite(self):
        for path in (
            "docs/research/format-readiness-matrix.json",
            "docs/research/campaign-inventory.json",
            "docs/evidence/ci-opt-003-hosted-qualification-20261213.json",
        ):
            with self.subTest(path=path):
                manifest = build({path})
                self.assertEqual(manifest["classification"]["category"], "non-site")
                self.assertEqual(manifest["selection"]["mode"], FULL)
                self.assertEqual(
                    manifest["selection"]["qualification"]["status"],
                    "not-reduced",
                )
                self.assertEqual(problems(manifest), [])

    def test_documentation_metadata_does_not_absorb_code_or_governance(self):
        for paths in (
            {PROSE_PATH, CODE_PATH},
            {"README.md", "LICENSING.md"},
            {"docs/evidence/86box-guest-canary.json", "tools/ci_scope.py"},
            {"docs/evidence/historical-utility-qualification-001.json",
             "docs/tools/update.py"},
            {"docs/tools/update.py"},
            {"docs/run.sh"},
            {"docs/artifact.exe"},
        ):
            with self.subTest(paths=sorted(paths)):
                manifest = build(paths)
                self.assertIn(
                    manifest["classification"]["category"],
                    ("non-site", "mixed"),
                )
                self.assertEqual(manifest["selection"]["mode"], FULL)
                self.assertEqual(problems(manifest), [])

    def test_documentation_metadata_pattern_can_match_json(self):
        for pattern in (
            "report-*",
            "archival-*",
            "report-*.json",
            "*.JSON",
            "report-?.json",
            "*.md",
            "report-*.md",
            "report-?.txt",
        ):
            with self.subTest(pattern=pattern):
                self.assertEqual(
                    ci_scope._pattern_can_match_json(pattern),
                    pattern not in {"*.md", "report-*.md", "report-?.txt"},
                )

    def test_documentation_metadata_indirect_consumers_fall_back(self):
        cases = (
            (
                "concatenated path",
                'from pathlib import Path\n'
                'P = Path("docs/research") / ("data-" + "set.json")\n',
                {"docs/research/data-set.json": True},
            ),
            (
                "f-string filename pattern",
                'from pathlib import Path\n'
                'for i in range(2):\n'
                '    p = Path("docs/evidence") / f"run-{i}.json"\n',
                {
                    "docs/evidence/run-1.json": True,
                    "docs/evidence/other.json": False,
                },
            ),
            (
                "directory scan",
                'from pathlib import Path\n'
                'for p in Path("docs/research").rglob("*.json"):\n'
                '    pass\n',
                {"docs/research/any.json": True},
            ),
            (
                "wildcard filename without explicit extension",
                'from pathlib import Path\n'
                'for p in Path("docs/research").glob("report-*"):\n'
                '    pass\n',
                {
                    "docs/research/report-2026.json": True,
                    "docs/research/other.json": False,
                },
            ),
            (
                "archival wildcard without explicit extension",
                'from pathlib import Path\n'
                'for p in Path("docs/research").glob("archival-*"):\n'
                '    pass\n',
                {
                    "docs/research/archival-research-009-reconciliation.json": True,
                    "docs/research/other.json": False,
                },
            ),
            (
                "markdown-only wildcard does not consume JSON",
                'from pathlib import Path\n'
                'for p in Path("docs/research").glob("*.md"):\n'
                '    pass\n',
                {"docs/research/any.json": False},
            ),
            (
                "root JSON scan",
                'from pathlib import Path\n'
                'ROOT = Path(__file__).resolve().parents[1]\n'
                'for p in ROOT.rglob("*.json"):\n'
                '    pass\n',
                {"docs/evidence/other.json": True},
            ),
            (
                "root os.walk enumeration",
                'import os\n'
                'from pathlib import Path\n'
                'ROOT = Path(__file__).resolve().parents[1]\n'
                'for current, dirs, files in os.walk(ROOT):\n'
                '    pass\n',
                {"docs/research/any.json": True},
            ),
            (
                "root os.listdir enumeration",
                'import os\n'
                'from pathlib import Path\n'
                'ROOT = Path(__file__).resolve().parents[1]\n'
                'for name in os.listdir(ROOT):\n'
                '    pass\n',
                {"docs/evidence/any.json": True},
            ),
            (
                "implicit-root os.listdir enumeration",
                'import os\n'
                'for name in os.listdir():\n'
                '    pass\n',
                {"docs/research/any.json": True},
            ),
            (
                "root Path.iterdir enumeration",
                'from pathlib import Path\n'
                'ROOT = Path(__file__).resolve().parents[1]\n'
                'for p in ROOT.iterdir():\n'
                '    pass\n',
                {"docs/research/any.json": True},
            ),
            (
                "unknown computed filename",
                'from pathlib import Path\n'
                'def load(name):\n'
                '    return Path("docs/research") / name\n',
                {"docs/research/any.json": True},
            ),
            (
                "direct literal",
                'DATA = "docs/research/direct.json"\n',
                {"docs/research/direct.json": True},
            ),
        )
        for label, source, expectations in cases:
            with self.subTest(label=label), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / "tools").mkdir()
                (root / "tools" / "consumer.py").write_text(
                    source, encoding="utf-8",
                )
                for path, consumed in expectations.items():
                    self.assertEqual(
                        ci_scope.documentation_json_consumed(path, root),
                        consumed,
                        path,
                    )
                    self.assertEqual(
                        ci_scope.is_documentation_metadata(path, root),
                        not consumed,
                        path,
                    )

    def test_documentation_metadata_refuses_dynamic_evidence_discovery(self):
        # The sampling-coverage tool discovers iteration receipts through an
        # f-string under docs/evidence. That family stays full-suite while an
        # unrelated evidence receipt and an inert research JSON remain bounded.
        fallback = build({
            "docs/evidence/quiet-host-001-iteration-1.public.json",
        })
        self.assertEqual(fallback["selection"]["mode"], FULL)
        self.assertEqual(problems(fallback), [])
        for path in (
            "docs/evidence/quiet-host-001-comparison-20261129.json",
            "docs/research/archival-research-009-reconciliation.json",
        ):
            with self.subTest(path=path):
                manifest = build({path})
                self.assertEqual(
                    manifest["classification"]["category"],
                    "documentation-metadata",
                )
                self.assertEqual(manifest["selection"]["mode"], SELECTED)
                self.assertEqual(problems(manifest), [])
        archival = build({
            "docs/research/archival-research-009-reconciliation.json",
        })
        self.assertIn(
            "tests.portable.test_archival_research_009",
            archival["selection"]["modules"],
        )

    def test_prose_and_article_mixed_is_an_article(self):
        manifest = build({PROSE_PATH, ARTICLE_PATH})
        self.assertEqual(manifest["classification"]["category"],
                         "documentation-article")

    def test_format_change_selects_the_closure_and_contracts(self):
        # A recorded group selects its closure. The record is patched rather than
        # assumed, because the committed set changes as groups are qualified and
        # withdrawn; what must not change is what a record does to a selection.
        record = {
            "qualified_at": "2026-12-13",
            "category": "format-isolated",
            "group": "draw",
            "rule": "format-import-closure",
            "qualification_pull_request": 287,
            "head": "2" * 40,
            "workflow_run": "https://github.com/example/actions/runs/1",
            "evidence": "docs/evidence/example.json",
        }
        with mock.patch.dict(
            ci_scope.HOSTED_QUALIFIED,
            {"format-isolated:draw": record},
            clear=False,
        ):
            manifest = build({QUALIFIED_CODE_PATH})
            selection = manifest["selection"]
            self.assertEqual(manifest["classification"]["category"],
                             "format-isolated")
            self.assertEqual(manifest["classification"]["tier"], "format")
            self.assertEqual(manifest["classification"]["group"], "draw")
            self.assertEqual(selection["mode"], SELECTED)
            self.assertEqual(selection["rule"], "format-import-closure")
            for name in (
                "tests.portable.test_draw_writer",
                "tests.portable.test_repository_audit",
                "tests.portable.test_ci_selection_manifest",
            ):
                self.assertIn(name, selection["modules"])
            self.assertNotIn(
                "tests.portable.test_telecom_modem", selection["modules"])
            self.assertEqual(problems(manifest), [])

    def test_withdrawn_group_keeps_the_full_suite_until_it_is_requalified(self):
        # A withdrawal is not a permanent state, and a group is requalified by a
        # record, not by a comment: whichever state the record is in decides the
        # mode, and the withdrawal itself stays auditable either way.
        self.assertIn("format-isolated:draw", ci_scope.WITHDRAWN_QUALIFICATIONS)
        manifest = build({QUALIFIED_CODE_PATH})
        selection = manifest["selection"]
        if "format-isolated:draw" in ci_scope.HOSTED_QUALIFIED:
            self.assertEqual(selection["mode"], SELECTED)
            self.assertEqual(
                selection["qualification"]["status"], "hosted-qualified",
            )
            self.assertIn(
                "tests.portable.test_draw_writer", selection["modules"])
        else:
            self.assertEqual(selection["mode"], FULL)
            self.assertEqual(
                selection["qualification"]["status"],
                "awaiting-hosted-qualification",
            )
            candidate = selection["qualification"]["candidate"]
            self.assertIn(
                "tests.portable.test_draw_writer", candidate["modules"])
        self.assertEqual(problems(manifest), [])

    def test_format_group_without_a_hosted_record_keeps_the_full_suite(self):
        # The classifier still derives the Calendar closure, but no hosted run
        # has exercised that group, so the required context runs everything and
        # the manifest records the selection it withheld. The record is patched
        # out rather than assumed absent, because the delivered set changes as
        # groups are qualified and what must stay true is what a missing record
        # does to a selection.
        with mock.patch.dict(ci_scope.HOSTED_QUALIFIED, clear=True):
            manifest = build({CODE_PATH})
            selection = manifest["selection"]
            self.assertEqual(manifest["classification"]["group"], "calendar")
            self.assertEqual(selection["mode"], FULL)
            self.assertEqual(
                selection["qualification"]["status"],
                "awaiting-hosted-qualification",
            )
            self.assertEqual(
                selection["qualification"]["key"],
                "format-isolated:calendar",
            )
            candidate = selection["qualification"]["candidate"]
            self.assertIn("tests.portable.test_calendar", candidate["modules"])
            self.assertEqual(
                sorted(candidate["modules"] + candidate["omitted"]),
                ci_scope.portable_modules(ROOT),
            )
            self.assertTrue(manifest["checks"]["observer_suite"])
            self.assertTrue(manifest["checks"]["mcp_suite"])
            self.assertEqual(problems(manifest), [])

    def test_qualified_categories_record_their_hosted_run(self):
        qualification = build({PROSE_PATH})["selection"]["qualification"]
        self.assertEqual(qualification["status"], "hosted-qualified")
        evidence = qualification["evidence"]
        self.assertRegex(evidence["head"], r"^[0-9a-f]{40}$")
        self.assertTrue(
            evidence["workflow_run"].startswith("https://github.com/")
        )
        self.assertIn("hosted-qualification", evidence["evidence"])
        self.assertIn(evidence["qualified_at"], "2026-12-13")

    def test_withdrawn_record_keeps_its_evidence(self):
        # A withdrawal is a decision with a reason, not a deletion: the hosted
        # run that once qualified the group stays auditable.
        record = ci_scope.WITHDRAWN_QUALIFICATIONS["format-isolated:draw"]
        self.assertTrue(record["reason"])
        self.assertRegex(record["head"], r"^[0-9a-f]{40}$")
        self.assertTrue(record["workflow_run"].startswith("https://github.com/"))

    def test_mixed_and_unknown_diffs_run_the_full_suite(self):
        for paths in (
            SITE_PATHS | {PROSE_PATH},
            {PROSE_PATH, CODE_PATH},
            {"ops/unclassified/notes.txt"},
            {"LICENSING.md"},
            {"tools/ci_scope.py"},
            {"tests/fixtures/application-generated/calendar/x.cln"},
        ):
            with self.subTest(paths=sorted(paths)):
                manifest = build(paths)
                self.assertEqual(manifest["selection"]["mode"], FULL)
                self.assertTrue(manifest["selection"]["full"])
                self.assertEqual(manifest["selection"]["omitted"], [])
                self.assertTrue(manifest["checks"]["observer_suite"])
                self.assertTrue(manifest["checks"]["mcp_suite"])
                self.assertEqual(problems(manifest), [])

    def test_empty_or_failed_classification_falls_back_to_full(self):
        empty = build(set())
        self.assertEqual(empty["fallback"], "empty-selection")
        self.assertEqual(empty["classification"]["category"], "unclassified")
        self.assertEqual(empty["selection"]["mode"], FULL)
        self.assertEqual(problems(empty), [])

        failed = build({CODE_PATH}, fallback="classifier-error")
        self.assertEqual(failed["classification"]["category"], "unclassified")
        self.assertEqual(failed["selection"]["mode"], FULL)
        self.assertEqual(problems(failed), [])

    def test_scheduled_and_manual_runs_always_select_everything(self):
        scheduled = build(set(), event="schedule")
        self.assertEqual(scheduled["classification"]["category"], "scheduled")
        self.assertTrue(scheduled["selection"]["full"])
        self.assertTrue(scheduled["qualification_scope"]["scheduled_full_matrix"])
        self.assertEqual(problems(scheduled, event="schedule"), [])

        dispatch = build(set(), event="workflow_dispatch", full_requested=False)
        self.assertEqual(dispatch["classification"]["category"], "manual")
        self.assertTrue(dispatch["selection"]["full"])
        self.assertIn("full matrix stands", dispatch["classification"]["reason"])
        self.assertEqual(problems(dispatch, event="workflow_dispatch"), [])

    def test_reduced_mode_cannot_be_produced_for_scheduled_runs(self):
        manifest = clone(build(set(), event="schedule"))
        manifest["classification"]["category"] = "documentation-prose"
        manifest["classification"]["tier"] = "documentation"
        manifest["selection"]["mode"] = SELECTED
        manifest["selection"]["full"] = False
        self.assertTrue(problems(manifest, event="schedule"))

    def test_pull_request_is_keyed_by_number_other_events_by_run(self):
        self.assertEqual(
            build(SITE_PATHS)["concurrency_basis"], "pull-request-number"
        )
        self.assertEqual(
            build({CODE_PATH}, event="push")["concurrency_basis"], "unique-per-run"
        )

    def test_required_contexts_are_literal_and_unrenamed(self):
        for manifest in (build(SITE_PATHS), build({PROSE_PATH}), build({CODE_PATH})):
            self.assertEqual(
                manifest["required_contexts"], list(ci_scope.REQUIRED_CONTEXTS)
            )
        self.assertEqual(
            ci_scope.REQUIRED_CONTEXTS,
            (
                "ubuntu-latest / Python 3.13",
                "ubuntu-latest / Python 3.14",
                "windows-latest / Python 3.13",
                "windows-latest / Python 3.14",
            ),
        )

    def test_schema_version_is_published_and_current(self):
        self.assertEqual(build({PROSE_PATH})["schema_version"],
                         ci_scope.SCHEMA_VERSION)
        self.assertGreaterEqual(ci_scope.SCHEMA_VERSION, 2)


class RejectionTests(unittest.TestCase):
    def assert_rejected(self, manifest, fragment, **kwargs):
        found = problems(manifest, **kwargs)
        self.assertTrue(found, "the manifest was accepted but should not be")
        self.assertTrue(
            any(fragment in problem for problem in found),
            f"no problem mentioned {fragment!r}; got {found}",
        )

    def test_supported_schema_only(self):
        manifest = clone(build({PROSE_PATH}))
        manifest["schema_version"] = ci_scope.SCHEMA_VERSION + 1
        self.assert_rejected(manifest, "unsupported schema_version")

    def test_stale_or_mismatched_revision(self):
        manifest = clone(build({PROSE_PATH}))
        self.assert_rejected(manifest, "does not match this run's revision",
                             revision="c" * 40)

    def test_missing_gating_inputs_are_failures(self):
        manifest = build({PROSE_PATH})
        self.assert_rejected(manifest, "EXPECTED_PORTABLE is missing",
                             portable="")

    def test_portable_disagreement_with_the_workflow_output(self):
        manifest = build({PROSE_PATH})
        self.assert_rejected(manifest, "disagrees with the value the workflow",
                             portable="false")

    def test_empty_selection_is_refused(self):
        manifest = clone(build({PROSE_PATH}))
        manifest["selection"]["modules"] = []
        self.assert_rejected(manifest, "names no test modules")

    def test_nonexistent_module_is_refused(self):
        manifest = clone(build({PROSE_PATH}))
        manifest["selection"]["modules"].append("tests.portable.test_absent")
        self.assert_rejected(manifest, "do not exist at this revision")

    def test_reduced_classification_cannot_be_served_by_a_full_selection(self):
        manifest = clone(build({PROSE_PATH}))
        manifest["selection"].update({
            "mode": FULL, "full": True, "rule": "full-suite",
            "modules": ci_scope.portable_modules(ROOT), "omitted": [],
            "command": ci_scope.PORTABLE_DISCOVERY,
            "discovery": ci_scope.PORTABLE_DIRECTORY,
        })
        manifest["checks"].update({"observer_suite": True, "mcp_suite": True})
        self.assert_rejected(manifest, "disagrees with the mode")

    def test_selection_must_follow_from_the_recorded_changed_paths(self):
        # A manifest that drops one derived module is an omission, not a scope.
        manifest = clone(build({PROSE_PATH}))
        dropped = manifest["selection"]["modules"].pop()
        manifest["selection"]["omitted"].append(dropped)
        self.assert_rejected(manifest, "dependency-derived selection")

    def test_selection_must_not_add_an_unrelated_module(self):
        manifest = clone(build({PROSE_PATH}))
        added = "tests.portable.test_lab_storage"
        self.assertNotIn(added, manifest["selection"]["modules"])
        manifest["selection"]["modules"].append(added)
        manifest["selection"]["omitted"].remove(added)
        self.assert_rejected(manifest, "dependency-derived selection")

    def test_contract_test_may_not_be_omitted(self):
        manifest = clone(build({CODE_PATH}))
        contract = "tests.portable.test_repository_audit"
        manifest["selection"]["modules"].remove(contract)
        manifest["selection"]["omitted"].append(contract)
        kinds = " ".join(problems(manifest))
        self.assertIn("missing", kinds)

    def test_category_must_match_the_changed_paths(self):
        manifest = clone(build({CODE_PATH}))
        manifest["classification"]["category"] = "documentation-prose"
        manifest["classification"]["tier"] = "documentation"
        manifest["classification"]["group"] = None
        self.assert_rejected(manifest, "inconsistent with the changed paths")

    def test_group_is_required_and_must_be_qualified(self):
        manifest = clone(build({CODE_PATH}))
        manifest["classification"]["group"] = None
        self.assert_rejected(manifest, "must name its group")
        manifest = clone(build({CODE_PATH}))
        manifest["classification"]["group"] = "invented"
        self.assert_rejected(manifest, "not a qualified format group")
        manifest = clone(build({PROSE_PATH}))
        manifest["classification"]["group"] = "calendar"
        self.assert_rejected(manifest, "must be null")

    def test_command_rule_and_discovery_are_pinned_to_the_mode(self):
        manifest = clone(build({PROSE_PATH}))
        manifest["selection"]["command"] = "python -m unittest discover"
        self.assert_rejected(manifest, "must record the command")
        manifest = clone(build({PROSE_PATH}))
        manifest["selection"]["rule"] = "full-suite"
        self.assert_rejected(manifest, "rule")
        manifest = clone(build({PROSE_PATH}))
        manifest["selection"]["discovery"] = ci_scope.PORTABLE_DIRECTORY
        self.assert_rejected(manifest, "discovery")

    def test_every_module_must_be_accounted_for_exactly_once(self):
        manifest = clone(build({PROSE_PATH}))
        manifest["selection"]["omitted"].pop()
        self.assert_rejected(manifest, "account for every portable module")

    def test_module_duplicates_overlap_and_count_are_refused(self):
        manifest = clone(build({PROSE_PATH}))
        manifest["selection"]["modules"].append(
            manifest["selection"]["modules"][0]
        )
        self.assert_rejected(manifest, "repeats entries")
        manifest = clone(build({PROSE_PATH}))
        manifest["selection"]["omitted"].append(
            manifest["selection"]["modules"][0]
        )
        self.assert_rejected(manifest, "overlap")
        manifest = clone(build({PROSE_PATH}))
        manifest["classification"]["changed_path_count"] = 5
        self.assert_rejected(manifest, "changed_path_count")

    def test_path_lists_must_partition_and_respect_the_site_allowlist(self):
        manifest = clone(build({PROSE_PATH}))
        manifest["classification"]["site_paths"] = ["src/deskmate_formats/text.py"]
        self.assert_rejected(manifest, "outside the site allowlist")
        manifest = clone(build({PROSE_PATH}))
        manifest["changed_paths"].append("src/deskmate_formats/text.py")
        manifest["classification"]["other_paths"].append(
            "src/deskmate_formats/text.py"
        )
        manifest["classification"]["changed_path_count"] += 1
        self.assert_rejected(manifest, "inconsistent with the changed paths")

    def test_tier_must_match_category(self):
        manifest = clone(build({PROSE_PATH}))
        manifest["classification"]["tier"] = "full-suite"
        self.assert_rejected(manifest, "classification.tier")

    def test_event_category_pairs_are_legal_only(self):
        manifest = clone(build({PROSE_PATH}))
        manifest["classification"]["category"] = "scheduled"
        manifest["classification"]["tier"] = "full-suite"
        manifest["fallback"] = "empty-selection"
        self.assert_rejected(manifest, "cannot be classified")

    def test_fallback_and_unresolved_are_equivalent(self):
        manifest = clone(build(set()))
        manifest["fallback"] = None
        self.assert_rejected(manifest, "must record the fallback")
        manifest = clone(build({PROSE_PATH}))
        manifest["fallback"] = "classifier-error"
        self.assert_rejected(manifest, "a fallback must be unresolved")

    def test_reduced_coverage_for_unresolved_or_fallback_is_refused(self):
        manifest = clone(build(set()))
        manifest["selection"].update({
            "mode": SELECTED, "full": False, "rule": "format-import-closure",
            "modules": ["tests.portable.test_ci_scope"],
            "omitted": [name for name in ci_scope.portable_modules(ROOT)
                        if name != "tests.portable.test_ci_scope"],
            "command": ci_scope.SELECTION_RUNNER, "discovery": None,
        })
        self.assert_rejected(manifest, "must run the full matrix")

    def test_selected_selection_requires_a_hosted_record(self):
        # The Calendar closure exists, but claiming it as the executed scope is
        # refused: only a recorded hosted qualification may narrow a context.
        with mock.patch.dict(ci_scope.HOSTED_QUALIFIED, clear=True):
            manifest = clone(build({CODE_PATH}))
            candidate = manifest["selection"]["qualification"]["candidate"]
            manifest["selection"].update({
                "mode": SELECTED, "full": False, "rule": candidate["rule"],
                "modules": candidate["modules"],
                "omitted": candidate["omitted"],
                "command": ci_scope.SELECTION_RUNNER, "discovery": None,
            })
            manifest["checks"].update({
                "observer_suite": False, "mcp_suite": False,
            })
            self.assert_rejected(manifest, "requires a hosted qualification record")

    def test_hosted_record_must_cite_its_run_and_head(self):
        manifest = clone(build({PROSE_PATH}))
        manifest["selection"]["qualification"]["evidence"]["workflow_run"] = ""
        self.assert_rejected(manifest, "workflow run")
        manifest = clone(build({PROSE_PATH}))
        manifest["selection"]["qualification"]["evidence"]["head"] = "main"
        self.assert_rejected(manifest, "head revision")
        manifest = clone(build({PROSE_PATH}))
        manifest["selection"]["qualification"]["status"] = "trusted"
        self.assert_rejected(manifest, "not a known state")

    def test_withheld_candidate_must_stay_recorded(self):
        # Patch out the hosted records so Calendar is withheld regardless of
        # which groups have already been qualified; the withheld candidate must
        # remain recorded rather than disappear into a selected mode.
        with mock.patch.dict(ci_scope.HOSTED_QUALIFIED, clear=True):
            manifest = clone(build({CODE_PATH}))
            manifest["selection"]["qualification"]["candidate"] = None
            self.assert_rejected(manifest, "candidate")

    def test_mandatory_checks_cannot_be_switched_off(self):
        manifest = clone(build({PROSE_PATH}))
        manifest["checks"]["reuse_lint"] = False
        self.assert_rejected(manifest, "checks.reuse_lint must be true")
        manifest = clone(build({PROSE_PATH}))
        manifest["checks"]["repository_audit"] = False
        self.assert_rejected(manifest, "checks.repository_audit")
        manifest = clone(build({PROSE_PATH}))
        manifest["checks"]["observer_suite"] = True
        self.assert_rejected(manifest, "checks.observer_suite")

    def test_observer_and_mcp_flags_are_derived(self):
        self.assertTrue(build({CODE_PATH})["checks"]["mcp_suite"] is False or
                        "tests.portable.test_mcp_stdio" in
                        build({CODE_PATH})["selection"]["modules"])
        full = build({"tools/ci_scope.py"})
        self.assertTrue(full["checks"]["observer_suite"])
        self.assertTrue(full["checks"]["mcp_suite"])

    def test_qualification_scope_agrees_with_the_selection(self):
        manifest = clone(build({PROSE_PATH}))
        manifest["qualification_scope"]["portable_matrix"] = False
        self.assert_rejected(manifest, "qualification_scope.portable_matrix")
        manifest = clone(build({PROSE_PATH}))
        manifest["qualification_scope"]["manual_full_override"] = True
        self.assert_rejected(manifest, "manual_full_override")

    def test_required_contexts_are_exactly_the_four(self):
        manifest = clone(build({PROSE_PATH}))
        manifest["required_contexts"] = list(ci_scope.REQUIRED_CONTEXTS[:-1])
        self.assert_rejected(manifest, "four required check contexts")
        manifest["required_contexts"] = [
            "ubuntu-latest / Python 3.13 (docs)",
            *ci_scope.REQUIRED_CONTEXTS[1:],
        ]
        self.assert_rejected(manifest, "four required check contexts")


class DocumentLoadingTests(unittest.TestCase):
    def test_missing_empty_and_malformed_manifests_are_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing.json"
            with self.assertRaises(ci_scope.ManifestError):
                ci_scope.load_manifest(missing)
            empty = Path(directory) / "empty.json"
            empty.write_text("   \n", encoding="utf-8")
            with self.assertRaises(ci_scope.ManifestError):
                ci_scope.load_manifest(empty)
            malformed = Path(directory) / "bad.json"
            malformed.write_text("{not json", encoding="utf-8")
            with self.assertRaises(ci_scope.ManifestError):
                ci_scope.load_manifest(malformed)
            array = Path(directory) / "array.json"
            array.write_text("[]", encoding="utf-8")
            with self.assertRaises(ci_scope.ManifestError):
                ci_scope.load_manifest(array)


class CliTests(unittest.TestCase):
    def run_main(self, arguments, environment):
        output = io.StringIO()
        with mock.patch.dict(os.environ, environment, clear=False), \
                contextlib.redirect_stdout(output), \
                contextlib.redirect_stderr(output):
            code = ci_scope.main(arguments)
        return code, output.getvalue()

    def test_validate_command_republishes_the_validated_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest_path = Path(directory) / "selection.json"
            manifest = build({PROSE_PATH})
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            output_path = Path(directory) / "output"
            code, text = self.run_main(
                ["validate"],
                {
                    "MANIFEST_PATH": str(manifest_path),
                    "EVENT_NAME": "pull_request",
                    "EXPECTED_PORTABLE": "true",
                    "GITHUB_SHA": REVISION,
                    "GITHUB_OUTPUT": str(output_path),
                    "GITHUB_STEP_SUMMARY": "",
                },
            )
            self.assertEqual(code, 0, text)
            written = output_path.read_text(encoding="utf-8")
            self.assertIn("portable=true", written)
            self.assertIn(f"mode={SELECTED}", written)
            self.assertIn("observer=false", written)
            self.assertIn("mcp=false", written)

    def test_validate_command_fails_closed_without_the_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            code, text = self.run_main(
                ["validate"],
                {
                    "MANIFEST_PATH": str(Path(directory) / "absent.json"),
                    "EVENT_NAME": "pull_request",
                    "EXPECTED_PORTABLE": "true",
                    "GITHUB_SHA": REVISION,
                },
            )
            self.assertEqual(code, 1)
            self.assertIn("selection manifest is missing", text)

    def test_classify_command_writes_a_valid_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest_path = Path(directory) / "selection.json"
            with mock.patch.object(
                ci_scope, "changed_paths", return_value={PROSE_PATH},
            ):
                code, text = self.run_main(
                    [],
                    {
                        "EVENT_NAME": "pull_request",
                        "GITHUB_SHA": REVISION,
                        "MANIFEST_PATH": str(manifest_path),
                        "GITHUB_OUTPUT": "",
                    },
                )
            self.assertEqual(code, 0, text)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["classification"]["category"],
                             "documentation-prose")
            self.assertEqual(problems(manifest), [])


class DependencyInventoryContractTests(unittest.TestCase):
    def test_contract_tests_are_all_present(self):
        discovered = set(ci_scope.portable_modules(ROOT))
        for name in ci_test_dependencies.CONTRACT_TESTS:
            with self.subTest(name=name):
                self.assertIn(f"tests.portable.{name}", discovered)


if __name__ == "__main__":
    unittest.main()
