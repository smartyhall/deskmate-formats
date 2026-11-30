# CI performance improvement plan

**Status:** plan and roadmap only. **Nothing in this document is implemented.**
Companion to [CI performance baseline 001](ci-performance-baseline-001-20261129.md),
which supplies every measurement quoted here.

**Objective.** Reduce the elapsed time between opening a pull request and a
trustworthy merge decision, without reducing meaningful regression coverage.

**Non-negotiables, repeated here because every phase is reviewed against them:**

- The four required check identities stay exactly
  `ubuntu-latest / Python 3.13`, `ubuntu-latest / Python 3.14`,
  `windows-latest / Python 3.13` and `windows-latest / Python 3.14`.
- Aggregation is fail-closed: a failed, cancelled, missing or unexpectedly skipped
  prerequisite is never read as success.
- Mixed changes select the **union** of applicable groups; unknown or ambiguous
  changes select **full** testing; a classification failure selects full testing or
  explicitly fails qualification.
- Scheduled testing supplements pull-request testing; it never replaces it for
  merge decisions.
- No test is deleted, no assertion weakened, no timeout raised to hide a failure.
- No ruleset or branch-protection change during any phase of this plan.
- Every selection is explained in machine-readable form.
- Production Supervisor Git-operation optimizations stay with the Supervisor
  campaign; this plan covers CI scheduling only.
- No live emulator, shared laboratory resource or shared Python installation is
  touched.

## Phase 0 — Baseline and dependency inventory

**Done** in [the baseline report](ci-performance-baseline-001-20261129.md): hosted
timings for six runs, local attribution from the three preserved PR #251
projections, an import-based dependency matrix, the four required contexts verified
against ruleset 26284411, a routing matrix, a sharding inventory, and a benchmarking
protocol.

Repeat only what changes: re-read the ruleset before each implementation phase, and
recount the module inventory at the implementation base (2,096 tests at `5ebf9db`,
not the 2,080 measured at `cddb7ef`).

## Phase 1a — Scheduling and redundant invariant checks

| Change | Evidence | Risk | Verification |
| --- | --- | --- | --- |
| Cancel superseded runs on the same PR (`concurrency`, `cancel-in-progress: true` for `pull_request`; `false` for `push` on `main`) | `ci.yml` has no `concurrency`; `reference-qualification.yml` already uses one | Very low | Two pushes to one test branch: the earlier run reports `cancelled`, the later one completes |
| Consolidate OS-independent audits into one Linux job: REUSE, wheel build, install, import check, observer tests, MCP stdio tests, repository audit, Ruff, deployment tests | ~58 s Windows + ~26 s Ubuntu per leg, 4 repeats = ~2.8 runner min/PR | Low | Before/after on one PR: identical step conclusions on the merged job; per-platform install/import/packaging checks retained on both OSes |
| Keep platform-specific installation, packaging and import checks on both operating systems | Windows install/build is 24–33 s and behaves differently (copy-mode venvs, no symlink privilege) | — | Both OS legs still build and install the wheel and run `tools/check_install.py` |
| Nightly scheduled full matrix (`schedule` on `main`) | Restores coverage that lighter routine runs would otherwise defer | Low | One scheduled run per day, full selection, fails visibly |
| Manual full-test override (`workflow_dispatch` with a `full` input) | Reviewer tool for any suspicious diff | Low | Dispatch run records `full: true` in the selection manifest |

**Explicit non-goal:** consolidation must not reduce elapsed time claims — the four
legs run in parallel today, so what it buys is aggregate minutes and fewer failure
surfaces.

## Phase 1b — Selective CI and Supervisor isolation (early priority)

1. **Documentation-aware routing.** Classify a diff into the categories of baseline
   §5.1 (internal prose, published article, shared site, isolated format, Supervisor,
   packaging, CI infrastructure, mixed, deleted/renamed, unknown). Internal prose runs
   only the documentation-consuming tests and the licence/publication checks;
   published articles additionally run the page-map and generated-link checks and
   affected-route browser qualification.
2. **Supervisor isolation.** Separate the Supervisor and orchestration tests into
   their own Windows and Linux jobs. For independently isolated file-format changes,
   omit them **only** after the dependency boundary is re-verified at that revision:
   the rule is "no file-format module imports `supervisor`", plus a kept set of
   contract tests (`test_repository_audit`, `test_reference_pages`,
   `test_format_readiness`, `test_ci_scope`, and the changed application's own
   tests).
3. **Preserve the full inventory.** The Supervisor group remains in the repository,
   runs on every Supervisor, packaging, CI-infrastructure and mixed change, on the
   nightly run, and on manual full dispatch.
4. **Fail-closed aggregation.** One job per required context keeps the literal name
   and `needs:` the selection job; if the selection is missing, empty, unparsable or
   references an absent module, the required job fails.

**Expected effect (projected, baseline §5.2):** Windows critical path ~848 s → ~227 s
for format-only changes and ~105 s for prose-only changes, with no increase in runner
minutes and a large decrease for those categories.

**Validation:** for each category, a real historical PR's paths are replayed through
the classifier offline; the selected set must contain every test module that imports
a changed module (static import graph), plus the contract tests. Any disagreement
blocks the implementation.

## Phase 2 — Windows test sharding

Evaluate, do not assume, that splitting helps. From baseline §6: two shards give a
projected 467 s critical path (from 848 s) for ~+1.7 runner minutes per Python leg;
three shards give 345 s for ~+3.4; four shards give 285 s for ~+5.1. A Supervisor/rest
split is worse for latency (~817 s) and exists only for selection.

Requirements before adoption:

- module-boundary partitioning only; no test is moved between modules;
- the four required contexts keep their literal names, backed by an aggregator job;
- duplicated fixed cost (~102 s per Windows shard) and the extra runner acquisition
  latency are measured, not projected;
- fixture isolation re-checked: `TaskRepo` builds one template per process, so each
  shard pays ~1–2 s and ~6 Git spawns;
- no intra-process shard parallelism locally, where process creation is the scarce
  resource;
- instrumented runs are never used in CI.

## Phase 3 — Browser qualification

- For **ordinary published-article updates**, qualify only the affected routes plus
  the navigation/hub set already selected by `changed-pages.cjs` (7 hubs, 6 documents,
  plus mapped routes), and keep the mandatory shared checks.
- For **shared layout, CSS, navigation or infrastructure** changes, keep routine
  qualification across engines and profiles.
- Keep the conservative fallback: unmapped or shared changes qualify broadly, and
  the comprehensive level remains dispatch-only.
- The measured baseline is 280 s (223 s qualifying, 40 s installing browsers); a
  route-scoped article run is projected at 60–150 s and must be measured.
- Never reduce the profile set for a shared-layout change; visual coverage is not
  negotiable for chrome changes.

## Phase 4 — Python matrix optimization

- Make **3.13 the primary routine regression interpreter**; run **3.14 as a lighter
  verification** for changes that are not interpreter-sensitive.
- Keep **both versions fully covered** for interpreter-sensitive changes (packaging,
  install, `venv`/`subprocess`/`pathlib` semantics, encoding, C-extension behaviour,
  `pyproject.toml`), for the nightly full matrix and for manual full runs.
- Both versions remain supported; this is a testing-frequency adjustment, not a
  compatibility-policy change.
- Justification: the 3.14 legs never determined the critical path in four measured
  runs and cost 16–18 runner minutes per PR.
- Risk to manage: a 3.14-only regression that is not interpreter-specific would be
  found on the nightly run instead of the PR. That delay must be an accepted,
  documented trade-off by the reviewer, not an unstated side effect.

## Phase 5 — Caching and duplicate-work elimination

- Evaluate dependency caching (`pip` build tools, `npm install` in `website/` and
  `qualification/`, Playwright browser cache) with measured hit rates; a cache that
  saves 4 s of `npm install` but costs 10 s of upload/restore is a regression.
- Remove duplication between pull-request and post-merge runs only where an
  independently reviewed equivalent mechanism exists.
- **Preserve** full post-merge testing and main-branch publication unless that
  equivalent mechanism is approved.
- Publication reliability (three `Deploy` failures in one minute on 2026-11-29, from
  a GitHub artifact-metadata failure) is an operational item, not a reason to relax
  the fresh-main guard or to skip verification of published bytes.

## Phase 6 — Further dependency-aware regression selection

Extend selection to another subsystem only when all three hold:

1. its import boundary is demonstrated (preferably by the same static-graph check);
2. its tests are not relied on by a shared contract test;
3. a replayed historical PR shows the selection would have caught the regressions
   that the full suite caught in that area.

Candidates in order of measured cost after the Supervisor group: campaign
environment (68.3 s), performance harness (34.3 s), archive formats (18.3 s),
observer/MCP (13.4 s), Calendar (10.5 s), Draw (7.2 s).

## Sequencing, effort and review gates

| Order | Assignment | Content | Review gate |
| --- | --- | --- | --- |
| 1 | CI-OPT-002 | Concurrency; selection manifest + fail-closed aggregator; nightly + manual full; site-path REUSE correction | Independent review; no routing change |
| 2 | CI-OPT-003 | Documentation-aware tiers A/B with T1/T2 format selection | Selection-correctness replay required |
| 3 | CI-OPT-004 | Supervisor isolation for isolated format changes | Dependency-boundary re-verification at the implemented revision |
| 4 | CI-OPT-005 | Windows sharding evaluation | Measured duplicate cost and aggregator-name proof |
| 5 | CI-OPT-006 | Python matrix tiering | Reviewer acceptance of the 3.14 delay trade-off |
| 6 | CI-OPT-007 | Caching and post-merge duplication | Hit-rate measurement; publication safety preserved |

Each assignment is independently reviewable, does not self-merge, and ships with the
selection manifest and a before/after record using baseline §8's protocol.

## What must never be traded away

- A green required check that did not run the work it claims to have run.
- A shard or matrix leg whose name no longer matches a required context.
- A "skip" that is indistinguishable from a pass in the job summary.
- Coverage of publication, licensing or provenance boundaries.
- The ability to force full testing by hand.
