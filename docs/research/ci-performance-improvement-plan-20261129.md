# CI performance improvement plan

**Status:** plan and roadmap. Phases 1b–6 remain unimplemented. **Phase 1a
(CI-OPT-002) is implemented on a review branch** and is recorded in
[CI scheduling and auditable selection manifests](ci-scheduling-and-selection-manifests-001-20261201.md),
which also lists the hosted behaviour that only an integration run can confirm.
**Phase 1a′ (CI-OPT-002b) was implemented on a review branch and measured: the result
is negative**, recorded in
[OS-independent CI invariant consolidation](ci-invariant-consolidation-001-20261201.md).
Dependency verification leaves only REUSE, Ruff and the repository audit genuinely
invariant, and REUSE is also a test dependency the matrix must keep installing, so
the shared job does not remove its install either. Hosted measurement puts the
removed work at 31.7 s and the shared job at 31 s: a wash on aggregate runner
minutes and ~20 s worse on elapsed time. That record recommends withdrawal rather
than merge, and this plan's 1.5–2 runner-minute Phase 1a′ estimate is not achievable.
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
recount the module inventory at the implementation base (2,100 test methods at
`5ebf9db`, 2,115 at `08dafa2`, not the 2,080 measured at `cddb7ef`).

## Phase 1a — Scheduling and the selection manifest (CI-OPT-002)

| Change | Evidence | Risk | Verification |
| --- | --- | --- | --- |
| Cancel superseded **pull-request** runs only: group keyed by workflow + PR number with `cancel-in-progress: true` | `ci.yml` has no `concurrency` block at all | Very low | Two pushes to one PR: the earlier run reports `cancelled`, the later one completes |
| Non-PR events (`push`, `schedule`, `workflow_dispatch`) get a group unique per run (`github.run_id`) with `cancel-in-progress: false`; narrow `reference-qualification.yml` from `github.ref` the same way | A `github.ref` group with cancellation on would let a newer `main` push cancel a running run and replace a pending one | Very low | Two pushes to `main` in quick succession: neither run is cancelled or replaced, and both report |
| Selection manifest emitted for every run, with the four required contexts keeping their literal names and failing when the manifest is missing, empty, unparsable or names an absent module | Baseline §5.3 and §5.5; the manifest is the only thing that makes a skip auditable | Low | Remove or corrupt the manifest in a test branch: every required context fails |
| Site-only diffs report REUSE through one of the four required contexts, and a REUSE failure fails it; correct the skip message to describe what `reference-preview` actually runs | Baseline §2.6: the lint runs only when `portable` is `true`, and `reference-preview` is not a required context | Low | A site-only PR with one image sidecar deleted: a required context fails. With the sidecar restored: it passes |
| Nightly scheduled full matrix (`schedule` on `main`) | Restores coverage that lighter routine runs would otherwise defer | Low | One scheduled run per day, full selection, fails visibly |
| Manual full-test override (`workflow_dispatch` with a `full` input) | Reviewer tool for any suspicious diff | Low | Dispatch run records `full: true` in the selection manifest |

**Explicitly out of scope for CI-OPT-002:** invariant-check consolidation (below).
The two changes touch the same workflow file but have different review gates, and
only one of them has a measured saving.

## Phase 1a′ — OS-independent invariant consolidation (CI-OPT-002b)

Separately identified and separately reviewed, because it changes which job runs
which check and its net saving is projected, not measured.

| Change | Evidence | Risk | Verification |
| --- | --- | --- | --- |
| Consolidate OS-independent audits into one Linux job: REUSE, wheel build, install, import check, observer tests, MCP stdio tests, repository audit, Ruff, deployment tests | Bundle estimate ~58 s Windows + ~26 s Ubuntu per leg = 2.8 duplicated runner min/PR, but only ~32 s of it is genuinely invariant | Low | **Measured 2026-12-01: 31.7 s removed vs 31 s added ≈ 0.01 runner min/PR, +21–25 s elapsed — negative result, recommend withdrawal** (report §11) |
| Keep platform-specific installation, packaging and import checks on both operating systems | Windows install/build is 21–29 s and behaves differently (copy-mode venvs, no symlink privilege) | — | Both OS legs still build and install the wheel and run `tools/check_install.py` |

**Explicit non-goal:** consolidation must not claim an elapsed-time reduction — the
four legs run in parallel today, so what it buys is aggregate minutes and fewer
failure surfaces. After paying the retained job's fixed cost the net is projected at
1.5–2 runner minutes per pull request and must be measured.

*Corrected at implementation (2026-12-01).* Measured hosted step costs and a
dependency review show that wheel build, install, import qualification, the observer
suite, the MCP stdio suite and the deployment-script suite are platform-observable
and must stay in all four contexts, so the movable subset is only REUSE, Ruff and
the repository audit. The projected net is therefore **0.34–0.55 runner minutes per
pull request**, with zero elapsed-time change; see
[the campaign record](ci-invariant-consolidation-001-20261201.md) §4 and §5.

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

**Expected effect (projected, baseline §5.2):** Windows job ~832 s → ~227 s for
format-only changes and ~107 s for prose-only changes, against the all-leg mean; each
selection must still be replayed through the classifier before the number is quoted
as anything but a projection.

**Validation:** for each category, a real historical PR's paths are replayed through
the classifier offline; the selected set must contain every test module that imports
a changed module (static import graph), plus the contract tests. Any disagreement
blocks the implementation.

## Phase 2 — Windows test sharding

Evaluate, do not assume, that splitting helps. From baseline §6: two shards give a
projected 467 s critical path (from 832 s) for ~+1.7 runner minutes per Python leg;
three shards give 345 s for ~+3.4; four shards give 285 s for ~+5.1. A Supervisor/rest
split projects 707 s on the critical path and exists only for selection, not for
sharding.

Requirements before adoption:

- module-boundary partitioning only; no test is moved between modules;
- the four required contexts keep their literal names, backed by an aggregator job;
- duplicated fixed cost (~102 s per Windows shard) and the extra runner acquisition
  latency are measured, not projected;
- fixture isolation re-checked by a real disjoint-shard run: `TaskRepo` builds one
  template per process, so each shard pays ~1–2 s and ~6 Git spawns, and a
  single-process pass is not evidence that a shard starting mid-order sees the same
  state; check `setUpModule`, module-level caches, environment variables and shared
  temp directories;
- no intra-process shard parallelism locally, where process creation is the scarce
  resource;
- instrumented runs are never used in CI.

## Phase 3 — Browser qualification

**The current routine run is already route-scoped.** `changed-pages.cjs` selects the
changed routes and, for template or stylesheet changes, the hubs; the workflow then
adds eleven hub routes and every reviewed Faxback document route, and runs all three
engines × three profiles on that set with axe. A Phase 3 saving therefore cannot come
from "qualifying only the affected routes" — that is what happens today. It has to
come from changing one of the dimensions:

- fewer **engines or profiles** for article-only diffs (a visual-coverage decision
  that needs operator sign-off, not just a CI change), or
- per-route timing data from `qualification-results` showing a cheap subset that can
  be sampled, or
- browser-binary caching, which Phase 5 owns rather than this phase.

Until one of those is quantified from the harness's own results, the speedup is
**unquantified**. For scale, the measured baseline is 280 s of job time (223 s
qualifying, 40 s installing browsers, 17 s of setup, dependency installation and
upload) and 283 s of elapsed time; the 60–150 s figure in the earlier revision had no
identified work reduction behind it.

- For **shared layout, CSS, navigation or infrastructure** changes, keep routine
  qualification across engines and profiles.
- Keep the conservative fallback: unmapped or shared changes qualify broadly, and
  the comprehensive level remains dispatch-only.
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
- Justification: the 3.14 legs cost 15.9–17.9 runner minutes per PR (mean 16.7 of
  34.1) and set the critical path in **two** of the four measured runs, by 15 s and
  29 s; in the other two they finished 58 s and 134 s behind. The saving is in runner
  minutes, and the latency effect is 0–29 s — measured for a hypothetical removal,
  not assumed in either direction.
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
- Publication reliability (three `Deploy` failures in one minute on 2026-11-29, each
  reporting `Fetching artifact metadata failed` and no `github-pages` artifact) is an
  operational item. **The cause is not established:** the fresh-main guard passed in
  the inspected failure, and the workflow's own REST artifact-index check is not the
  index `deploy-pages` consults. The work is to reproduce and observe, not to relax
  the guard or skip verification of published bytes.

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
| 1 | CI-OPT-002 | Concurrency keyed by event; selection manifest + fail-closed aggregator; site-only REUSE in a required context; nightly + manual full | Independent review; no routing change |
| 2 | CI-OPT-002b | Consolidate OS-independent invariant checks | **Measured 2026-12-01: negative (~0.01 runner min, +21–25 s elapsed); recommend withdrawal** |
| 3 | CI-OPT-003 | Documentation-aware tiers A/B with T1/T2 format selection | Selection-correctness replay required |
| 4 | CI-OPT-004 | Supervisor isolation for isolated format changes | Dependency-boundary re-verification at the implemented revision |
| 5 | CI-OPT-005 | Windows sharding evaluation | Measured duplicate cost, disjoint-shard run and aggregator-name proof |
| 6 | CI-OPT-006 | Python matrix tiering | Reviewer acceptance of the 0–29 s latency trade-off |
| 7 | CI-OPT-007 | Caching and post-merge duplication | Hit-rate measurement; publication safety preserved |

Each assignment is independently reviewable, does not self-merge, and ships with the
selection manifest and a before/after record using baseline §8's protocol.

## What must never be traded away

- A green required check that did not run the work it claims to have run.
- A shard or matrix leg whose name no longer matches a required context.
- A "skip" that is indistinguishable from a pass in the job summary.
- Coverage of publication, licensing or provenance boundaries.
- The ability to force full testing by hand.
