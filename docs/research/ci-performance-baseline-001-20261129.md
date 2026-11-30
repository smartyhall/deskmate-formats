# CI performance baseline 001

Status: **measurement, analysis and planning only.** No workflow, branch protection,
production code, test, fixture, supported Python version or timeout was changed.
The campaign establishes a reproducible pre-optimization baseline for selective CI,
Supervisor test isolation, Windows test sharding, Python matrix tiering and the
elimination of redundant work.

**Campaign:** `ci-performance-baseline-001` (Freebuff)
**Branch:** `freebuff/ci-performance-baseline-001`
**Base:** `origin/main` `5ebf9db9b1932b46215091d5d1538bc1c912860d` (PR #255 merge)
**Assigned:** 2026-11-29; **measured and written:** 2026-11-30 UTC. The filename
keeps the campaign's assigned date because the deliverable path was fixed by the
assignment and matches the receipt naming used by peer campaigns.

Companion documents:
[CI performance improvement plan](ci-performance-improvement-plan-20261129.md) (the
roadmap the assignment requires to be preserved),
[sanitized evidence summary](../evidence/ci-performance-baseline-001-20261129.json),
[PR #251 quiet-host qualification](quiet-host-performance-qualification-001-20261129.md),
[PR #252 harness reliability 002](https://github.com/smartyhall/deskmate-formats/pull/252)
(open at this writing), the
[portable performance harness](portable-test-performance-harness.md), and the
[2026-11-26 Windows study](windows-test-performance-20261126.md).

**Visual exemplars: not applicable.** This campaign measured timings and produced no
visual state; no image was fabricated or republished.

## 1. Executive summary and principal findings

Four hosted pull-request runs of `Portable tests and packaging` (`ci.yml`) took
**776–1003 s of elapsed time** and **31.2–36.3 aggregate runner minutes** each. The
critical path in every one of them was the **`windows-latest / Python 3.13`** job;
the two Ubuntu legs together were 16–20% of runner minutes. The portable test step
alone is **646–851 s on Windows** against **108–147 s on Ubuntu** for the same
suite. That 6× platform gap, and not the repository's own code volume, is what
pull-request latency is made of.

The decisive local finding is attribution. The preserved full-suite reports put
**83.1% of attributed test wall time in the Supervisor subsystem** (27 modules,
290 tests, 1145.7 s of 1379.0 s) and **93.5% of all 11 160 Git calls** in the same
group. Outside the Supervisor group the entire portable suite costs **239.9 s**.
An isolated file-format change, such as the Print Companion or Calendar work this
repository mostly does, therefore pays for roughly **83% of the suite that cannot
observe it**: exactly two test modules outside the Supervisor naming convention
import the Supervisor package at all.

Principal findings, each expanded in its section:

1. **The Windows 3.13 leg is the critical path** in all four measured runs; elapsed
   time is that job plus 8–38 s of run start-up (§2.2).
2. **Operating-system-independent work is repeated four times per pull request**
   (REUSE, wheel build, install, import check, repository audit, Ruff, deployment
   tests) for about **2.8 runner minutes** of duplicated effort and no elapsed-time
   change (§2.4).
3. **The Python 3.14 legs cost 16–18 runner minutes per pull request** and never
   determine the critical path (§2.5).
4. **Supervisor tests are 83% of local wall time and 93.5% of Git calls**, and their
   import boundary is essentially clean (§3, §4).
5. **A format-only selection would keep 1,806 tests** and cut the Windows job from
   ~848 s to ~227 s (projected); a docs-only selection would cut it to ~105 s (§5).
6. **Two-way module-boundary sharding cuts the projected Windows critical path to
   467 s** at the cost of about **+1.7 aggregate runner minutes per Python leg**;
   three-way gives 345 s and four-way 285 s at progressively higher cost (§6).
7. **The four required check identities are unchanged and still match the active
   ruleset**; any sharding or aggregation design must preserve those exact names or
   the ruleset stops enforcing the work (§5.4, §6.3).
8. **PR #251 merged, PR #252 did not**, and #252 is now **conflicted** against main
   because it was stacked on #251's head (§3.1).
9. **The observed 3% run-to-run drift is a matched-control observation, not a
   significance threshold**; no campaign may adopt it as one (§3.4).
10. **Two existing hosted states deserve mention but not this campaign's repair**:
    the site-only skip message claims coverage that `reference-preview` does not
    provide, and superseded/failed publication runs report as red on `main` (§2.6).

## 2. Hosted CI baseline and critical-path analysis

### 2.1 Runs examined

Six run IDs were assigned; all six were retrieved read-only through the GitHub REST
API (no workflow was dispatched, and no dummy pull request was created).

| Run | Workflow | Event | Head | Conclusion | Queue | Elapsed | Runner min |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 46286679578 | Portable tests and packaging | pull_request | `edd5382651` | success | 0 s | 776 s | 31.2 |
| 46287486254 | Portable tests and packaging | pull_request | `1d5ecca06e0` | success | 0 s | 893 s | 35.0 |
| 46287530725 | Portable tests and packaging | pull_request | `ff3dacbf42` | success | 0 s | 1003 s | 36.3 |
| 46288395607 | Portable tests and packaging | pull_request | `401d2e5271` | success | 0 s | 830 s | 32.6 |
| 46290625157 | Reference browser qualification | pull_request | `1bd0fba52f` | success | 0 s | 283 s | 4.6 |
| 46290625107 | Reference site preview | pull_request | `1bd0fba52f` | success | 0 s | 20 s | 0.3 |

Queue delay is **0 s at run level in all six** (`created_at` equals
`run_started_at`). Job start-up latency is not zero and is part of the critical
path: the `changes` job starts 2–3 s in, the Ubuntu legs 8–21 s, the
`windows-latest / Python 3.13` leg **8–37 s** in and the 3.14 Windows leg 8–10 s. The 37 s case is run
46287530725, which is also the slowest run.

Aggregate runner minutes are the sum of job durations. **Billed minutes are a
different quantity and were not inferred.** The `/timing` endpoint reports
`total_ms: 0` for every job of all six runs, which is consistent with a public
repository whose Actions usage is not billed; that is an observation about the API
response, not a billing claim.

### 2.2 Where elapsed time goes

Per-leg durations for the four `ci.yml` runs:

| Run | win 3.13 | win 3.14 | ubu 3.13 | ubu 3.14 | `changes` |
| --- | --- | --- | --- | --- | --- |
| 46286679578 | 736 s | 762 s | 173 s | 195 s | 6 s |
| 46287486254 | 867 s | 883 s | 152 s | 188 s | 7 s |
| 46287530725 | **965 s** | 858 s | 191 s | 160 s | 6 s |
| 46288395607 | 822 s | 764 s | 170 s | 199 s | 4 s |

Elapsed minus the longest Windows job is 8–38 s in every run, so **the critical
path is the Windows 3.13 leg**: no other job can finish later, and shortening any
other leg cannot shorten a run. The portable test step inside that job is
646/719/765/851 s (mean 730 s); the remaining 90–114 s is fixed per-leg work.

### 2.3 Cost by function (mean of eight legs per OS)

| Function | Windows (s) | Ubuntu (s) |
| --- | --- | --- |
| Regression testing (`Portable tests only`) | 730.1 | 131.1 |
| Package build (`python -m build`) | 24.1 | 7.5 |
| Dependency installation (build tools, observer extra, MCP extra, schema tools, base wheel) | 32.9 | 13.8 |
| Observer tests without the image extra | 9.5 | 4.9 |
| Official MCP SDK stdio integration | 6.6 | 4.5 |
| Repository publication audit | 5.5 | 4.4 |
| Checkout | 9.4 | 2.6 |
| Import/entry-point check | 3.5 | 1.8 |
| REUSE licence declarations | 2.4 | 2.4 |
| Deployment-script portability tests | 1.2 | 0.1 |
| Ruff | 0.4 | 0.1 |
| **Fixed cost per leg (non-test)** | **~102** | **~45** |

Browser qualification (`reference-qualification.yml`, routine level) is
**280 s**: 40 s installing Chromium, Firefox and WebKit, 223 s qualifying, and
~17 s of setup. The site preview (`reference-preview.yml`) is **20 s** end to end.

### 2.4 Repeated work across matrix legs

The same 18-step job is executed four times. The OS-independent subset — REUSE,
wheel build, wheel install, import check, observer tests, observer-extra install,
schema-tool install, repository audit, Ruff and deployment tests — totals
**~58 s on Windows and ~26 s on Ubuntu per leg**, i.e. about **2.8 runner minutes
per pull request** spent doing identical work on four machines. It is fully
parallel today, so consolidating it would **not** reduce elapsed time; it would
reduce aggregate minutes and the number of places a single flaky installation can
fail. The portable suite itself is *not* OS-independent (646–851 s versus
108–147 s), which is the opposite conclusion and is why per-platform regression
execution must stay.

`reference-preview` on a pull request also runs `tools/audit_repository.py` and
`tools/check_reference_pages.py`, and `reference-publish` runs both again plus
`npm test` and the build on merge. Those post-merge repetitions are cheap in
seconds but are genuine duplicates (§8, Phase 5).

### 2.5 Python matrix cost

The 3.14 legs cost **957–1071 s of runner time per pull request** across both
operating systems (Windows 762–883 s, Ubuntu 160–199 s) and in all four runs
finished **before** the Windows 3.13 leg, so they contributed nothing to elapsed
time. Dropping 3.14 from *routine* pull-request runs would therefore remove
**16–18 runner minutes of 31–36** per pull request without changing latency, provided
interpreter-sensitive changes and the scheduled/manual full runs keep both
versions.

### 2.6 Failures, cancellations and omissions

- **None of the six runs failed or was cancelled.** The `focused` and
  `comprehensive` qualification jobs are `skipped` by their `if:` conditions, which
  the API reports with no start time (-1 s duration). That is intentional design.
- **Publication is not part of these six runs but is part of the merge-to-trust
  story.** Three `Publish DeskMate reference` runs failed within one minute on
  2026-11-29 (18:21:14, 18:21:40, 18:22:14). The failure is in the `Deploy` step:
  `Fetching artifact metadata failed` / `No artifacts named "github-pages" were
  found for this workflow run`, reported by `actions/deploy-pages`. The
  fresh-main guard passed in the inspected run; this was an artifact-service
  failure, not a stale-SHA rejection. A later main push published successfully.
  Each failed run consumed ~34 s. No repair was attempted here.
- **Two workflows are not in the assignment's file list and do run on every pull
  request**: GitHub's dynamic **CodeQL** workflow (four `Analyze` jobs —
  python 74 s, javascript-typescript 66 s, actions 37 s, java-kotlin 106 s;
  ~283 s runner minutes, ~106 s wall) and **Dependabot** update-graph. Their cost
  is real but outside `ci.yml`'s ownership; the java-kotlin analysis of a
  Python/JavaScript repository is recorded as an observation for the operator, not
  as a recommendation to change settings.
- **The site-only skip message overstates its coverage.** When
  `tools/ci_scope.py` classifies a diff as site-only, every portable step is gated
  off and one step prints *"Site-only changes; required portable matrix status
  completed; full tests covered by reference preview."* `reference-preview.yml`
  runs the source-map check, the classifier's own tests, the publication audit,
  `npm test`, the build, the generated-link audit and the theme check — it does
  **not** run the portable suite or REUSE. So the sentence "full tests covered by
  reference preview" is inaccurate, and a site-only change currently gets no
  REUSE licence check anywhere (a new image without a sidecar could merge). Both
  facts are existing behaviour and neither was changed.

## 3. Local profiling reconciliation

### 3.1 Preserved evidence and its integration status

- **PR #251 is merged** (`c629057`, head `d21e17f` as at planning). Its three
  instrumented full-suite projections, conditions file and comparison file are in
  `docs/evidence/` and were read, never edited.
- **PR #252 is open and now conflicted.** Its head is `833313a`, stacked on #251's
  head; because #251 merged first, #252's diff against `main` re-adds #251's files
  and the API reports `mergeStateStatus: DIRTY`. The campaign therefore preserves
  **original verdicts as recorded** and treats #252 as a *proposed reassessment*
  that is not yet in main. Nothing in this report depends on #252 landing.

### 3.2 The measurements, re-derived from the projections

Read from the schema-2 files, not restated from prose:

| Quantity | Iteration 1 | Iteration 2 | Iteration 3 |
| --- | --- | --- | --- |
| Suite wall | 1380.056 s | 1399.866 s | 1421.484 s |
| Discovered / executed | 2080 / 2080 | 2080 / 2080 | 2080 / 2080 |
| Success / skipped / failed | 2017 / 63 / 0 | 2017 / 63 / 0 | 2017 / 63 / 0 |
| Attributed test wall (Σ) | 1378.991 s | 1398.864 s | 1420.485 s |
| Unattributed (suite − Σ) | 1.065 s | 1.002 s | 1.000 s |
| Setup / teardown | 227.299 / 0.774 s | 230.693 / 1.063 s | 235.905 / 0.791 s |
| Git calls | 11 160 | 11 160 | 11 160 |
| Process spawns | 11 836 | 11 836 | 11 836 |
| `subprocess.run` calls | 11 630 | 11 630 | 11 630 |
| Python spawns | 618 | 618 | 618 |
| Git call duration (Σ, non-exclusive) | 918.328 s | 928.257 s | 925.478 s |
| Subprocess call duration (Σ) | 1040.784 s | 1048.744 s | 1047.577 s |
| Parent CPU | 266.625 s | 276.359 s | 290.750 s |

PR #251's reported 2,080 tests, 2,017 successes, 63 skips, zero failures, exactly
11,160 Git calls, exactly 11,836 spawns and suite walls of 1,380.06/1,399.87/
1,421.48 s are all reproduced. **No number was re-measured and none was restated.**

Two bookkeeping notes from reading the projections:

- `spawn_count` sums to **11 836** while `meta.instrumentation.spawn_events_observed`
  is **11 838**; `subprocess_calls` sums to **11 630** while `run_events_observed` is
  **11 632**. The two-event difference in each case is work outside any test's timed
  region (discovery and process-level setup), which is exactly what the harness's
  own boundary note predicts. Not double counting: one `run` call produces one call
  event **and** one spawn event, and the field names distinguish them.
- `subprocess_seconds` (1 040.8 s) is larger than `git_run_seconds` (918.3 s) because
  Git is 88% of subprocess time, not all of it; both are sums of overlapping calls,
  so neither is an exclusive wall-clock interval.

**Skip reconciliation.** The instrumented run skips 63 tests. 18 are the harness's
own self-measurement skips (instrumentation is process-wide, so `test_perf_harness`
cannot measure itself); the other 45 are environmental and execute in ordinary
uninstrumented discovery: 22 POSIX/pidfd semantics, 7 symlink-privilege cases in
`test_campaign_env`, 4 missing `mcp` extra, 3 missing FontTools, 2 missing capstone,
2 symlink refusals in `test_supervisor_deterministic`, 2 POSIX process-tree cases,
1 PyMuPDF, 1 preservation symlink, 1 draw symlink. So instrumented and ordinary
discovery agree on the 2,080-test inventory; they differ in 18 outcomes, not in the
workload.

**Inventory now.** At the measured revision `cddb7ef`, static `def test_` counting
over `tests/portable` yields exactly **2,080** methods in **149** modules — the same
2,080 the harness discovered, which validates static counting as a cheap inventory
proxy. At this campaign's base `5ebf9db` the tree has **150 modules and 2,096 test
methods**, one added module (`test_print_companion`) plus 16 tests. A future
before/after pair must reconcile against its own base, not against 2,080.

### 3.3 Reconciliation of the previously reported module figures

The campaign brief cites **348.4 s** for `test_supervisor_editing` and **299.5 s**
for `test_supervisor_s2_live`. Both are **iteration 3's** values:

| Module | Iter 1 | Iter 2 | Iter 3 | Mean | Previously cited |
| --- | --- | --- | --- | --- | --- |
| `test_supervisor_editing` | 344.161 | 338.867 | **348.364** | 343.797 | 348.4 |
| `test_supervisor_s2_live` | 294.624 | 309.827 | **299.458** | 301.303 | 299.5 |

They are not averages, and they do not disagree with the preserved evidence; they
are single-run samples from it. The three-iteration means are 1.3% lower and 0.6%
higher respectively, both inside the matched-control drift band of §3.4. Git calls
and spawns for these modules are **identical in all three runs** (3,498/3,610 and
3,566/3,590), which is why the *counts* are the load-independent facts to plan with
and the seconds are not.

### 3.4 The 3% drift is an observation, not a threshold

With identical code, host and flags, the suite took 1,380.056 → 1,399.866 →
1,421.484 s: a **41.43 s range = 3.00%**, monotonic. PR #252's analysis is right
that three sequential points cannot separate drift from warm-up, cache
accumulation or a background process, and that an order statistic of three samples
supports no coverage probability. This report uses the 3% band only to say *what a
sequential A/B cannot resolve*, never as a pass/fail tolerance. PR #252's proposed
interleaved design (A B B A blocks, pre-registered decision rule, published control
band) is adopted in §8 as the comparison protocol.

## 4. Ranked subsystem costs and Git-call attribution

### 4.1 Subsystem shares (iteration 1; denominator = 1,379.0 s attributed)

| Subsystem | Modules | Tests | Wall (s) | Share | Git calls | Git duration (s) |
| --- | --- | --- | --- | --- | --- | --- |
| **Supervisor** | 27 | 290 | **1 145.73** | **83.08%** | **10 436** | **834.6** |
| Other mixed/format | 78 | 869 | 71.62 | 5.19% | 43 | 3.6 |
| Campaign environment | 1 | 88 | 68.19 | 4.94% | 421 | 49.0 |
| Performance harness | 1 | 116 | 34.07 | 2.47% | 260 | 31.1 |
| Archive formats | 8 | 103 | 18.33 | 1.33% | 0 | 0.0 |
| Observer/MCP | 6 | 84 | 13.43 | 0.97% | 0 | 0.0 |
| Calendar | 12 | 91 | 10.47 | 0.76% | 0 | 0.0 |
| Draw | 3 | 30 | 7.16 | 0.52% | 0 | 0.0 |
| Worksheet | 2 | 47 | 3.11 | 0.23% | 0 | 0.0 |
| Telecom | 8 | 192 | 2.46 | 0.18% | 0 | 0.0 |
| Preservation | 4 | 20 | 2.25 | 0.16% | 0 | 0.0 |
| Address Book | 3 | 35 | 0.94 | 0.07% | 0 | 0.0 |
| Filer | 3 | 39 | 0.49 | 0.04% | 0 | 0.0 |
| 86Box observer | 4 | 27 | 0.41 | 0.03% | 0 | 0.0 |
| Faxback, music, corkboard, font | 8 | 49 | 0.33 | 0.02% | 0 | 0.0 |

Three-iteration means give the same shape: Supervisor **1,159.59 s of 1,399.45 s
(82.86%)**, everything else 239.86 s.

### 4.2 The expensive modules

| Module | Tests | Iter-1 wall (s) | Share | Git calls | Spawns | Setup (s) |
| --- | --- | --- | --- | --- | --- | --- |
| `test_supervisor_editing` | 13 | 344.16 | 24.96% | 3 498 | 3 610 | 68.81 |
| `test_supervisor_s2_live` | 13 | 294.62 | 21.37% | 3 566 | 3 590 | 29.85 |
| `test_supervisor_timeouts` | 8 | 104.82 | 7.60% | 950 | 994 | 32.80 |
| `test_supervisor_driver` | 34 | 73.03 | 5.30% | 0 | 80 | 0.04 |
| `test_campaign_env` | 88 | 68.19 | 4.94% | 421 | 449 | 30.27 |
| `test_supervisor_execution_source` | 17 | 57.13 | 4.14% | 342 | 433 | 22.80 |
| `test_supervisor_task_queue` | 7 | 46.24 | 3.35% | 573 | 573 | 0.34 |
| `test_supervisor_bridge` | 8 | 42.42 | 3.08% | 506 | 510 | 12.99 |
| `test_supervisor_deterministic` | 25 | 37.33 | 2.71% | 111 | 164 | 0.04 |
| `test_perf_harness` | 116 | 34.07 | 2.47% | 260 | 261 | 0.31 |
| `test_pointer` | 70 | 32.99 | 2.39% | 0 | 0 | 0.00 |
| `test_supervisor_deterministic_cli` | 5 | 31.97 | 2.32% | 286 | 302 | 14.36 |

Concentration is extreme: the **top 10 tests are 39.1%** of attributed wall, the
top 20 are 49.0%, the top 50 are 65.5%, the top 100 are 79.0% and the top 200 are
90.3%. The five slowest tests are four Supervisor live/editing scenarios and one
timeout scenario, all Git- and spawn-dominated:

| Test | Wall (s) | Git calls | Git duration (s) | Spawns |
| --- | --- | --- | --- | --- |
| `s2_live…installed_source_pin…synthetic_image` | 129.87 | 1 682 | 127.5 | 1 683 |
| `editing…live_profile_and_all_grants…` | 109.01 | 1 301 | 101.8 | 1 311 |
| `editing…failure_scenarios_retain_and_never_replay` | 104.09 | 870 | 77.8 | 923 |
| `s2_live…faults_are_durable_and_never_replay` | 74.20 | 835 | 59.8 | 853 |
| `timeouts…portable_full_timeout…` | 21.81 | 185 | 16.0 | 195 |

**Setup is not spread evenly**: 227.3 s of setup (16.5% of the suite) is
concentrated in refusal-oriented fixtures — `test_supervisor_editing` alone spends
68.8 s in `setUp`, `test_supervisor_timeouts` 32.8 s, `test_campaign_env` 30.3 s.
Teardown is negligible (0.77 s suite-wide).

`test_pointer` is the one heavy module with **zero Git calls and zero spawns**
(70 tests, 33.0 s of pure parent CPU). It is CPU-bound, unaffected by any
Git-routing change, and unexplained by this evidence; it is listed as an open
measurement item (§9).

### 4.3 Git-call attribution

Suite-wide: **11,160 calls, 918.3 s of summed call duration = 66.5% of the 1,380 s
suite wall, 82.3 ms per call**. Git is **93.5% of calls and 90.9% of Git duration
inside the Supervisor group** (10,436 calls, 834.6 s).

| Subcommand | Calls | Share of calls | Side (inferred from code paths) |
| --- | --- | --- | --- |
| `cat-file` | 3 251 | 29.13% | production blob/ancestry reads |
| `ls-tree` | 1 253 | 11.23% | production blob lookup |
| `symbolic-ref` | 1 151 | 10.31% | production tip check |
| `rev-parse` | 923 | 8.27% | fixture commits, identity |
| `show-ref` | 887 | 7.95% | production tip check |
| `config` | 824 | 7.38% | production `_check_repository` |
| `hash-object` | 672 | 6.02% | test-fixture writes |
| `update-index` | 672 | 6.02% | test-fixture writes |
| `merge-base` | 417 | 3.74% | production ancestry check |
| `status` | 407 | 3.65% | fixture/harness identity |
| `commit` | 200 | 1.79% | fixture writes |
| everything else | 1 704 | 15.27% | mixed |

**Duration per subcommand is not measured and is not reported as if it were.** The
harness records call duration per *test*, not per subcommand, so any per-subcommand
seconds figure would be a proportional allocation. What is measured is: the total
(918.3 s), the per-test and per-module distribution, and the call counts. The
`side` column above is **inferred** from reading `supervisor/task_git.py` against
the counts, and is labelled as inference; PR #251 §6 and the optimisation-arms plan
already derive the same map from focused traces.

### 4.4 What can be isolated, and what cannot

`grep`-level dependency inventory over the base revision:

- **30 of 150 portable test modules import `deskmate_formats.supervisor`**: 28
  `test_supervisor*` modules, `test_draw_comparison_audit` (the publication audit
  validator) and `test_task_fixture_isolation` (the `TaskRepo` template). Two
  fixture helpers (`task_fixture.py`, `app_server_fixture.py`) import it as well.
- **No file-format implementation imports the Supervisor package.** The only
  non-Supervisor internal importers of `supervisor` are `campaign_env/launch.py`,
  `campaign_env/probe.py` and `perf/microbench.py`; `calendar.py`, `worksheet.py`,
  `print_companion.py`, `filer_writer.py` and the archive/preservation modules do
  not.
- **Documentation is consumed by executable checks** in specific, listable places:
  `docs/research/format-readiness-matrix.json` (`test_format_readiness`),
  `docs/site/page-map.json` (`test_reference_pages`, 0.43 s),
  `docs/archive-capabilities{,.json}` (`test_archive_capabilities`),
  `docs/evidence/historical-utility-qualification-001.json`
  (`test_historical_utility_fixtures`), `docs/preservation-manifest-v1.schema.json`
  (`test_preservation`, 2.30 s), `docs/history/figures`
  (`test_prepare_history_figures`) and `docs/ecosystem`
  (`test_tvdog_references`). `tools/audit_repository.py` walks the **entire** tree,
  so it is affected by any file, and `tools/check_reference_pages.py` reads the
  page map.
- Shared infrastructure that a format change genuinely needs is small:
  `test_repository_audit` 4.19 s, `test_reference_pages` 0.43 s,
  `test_format_readiness` 1.21 s, `test_ci_scope` <0.01 s.

So the boundary is real but must be stated conservatively: **"does not import" is a
lower bound on impact, not proof of independence.** A format module can still be
observed by a shared contract test that reads its bytes through the package, and by
the publication audit; the routing matrix in §5 keeps both.

## 5. Proposed test dependency and routing matrix

### 5.1 Change categories and the tests each needs

Shown as **existing observed behaviour** (what the committed classifier and
workflows do today, from `tools/ci_scope.py`, its tests, and the four logged
classifications) versus **proposed behaviour** (a design for later review, not
implemented here).

| # | Change category | Example paths | Today (observed) | Proposed selection |
| --- | --- | --- | --- | --- |
| A | Internal research prose | `docs/research/*.md`, `docs/evidence/*.json`, `AGENTS.md` | full 4-leg matrix (`portable=true`) | doc-consuming tests only + REUSE + publication audit + doc-validation |
| B | Published reference article | `docs/reference/*.md`, `docs/hubs/*.md` | full matrix + preview + routine qualification | page-map/reference-pages + generated-link audit + affected-route qualification |
| C | Shared website layout/CSS | `website/src/**`, `website/lib/**` | portable **skipped**; preview + routine qualification | unchanged, plus REUSE on the site leg *(gap §2.6)* |
| D | Isolated format work | `src/deskmate_formats/print_companion.py`, `tests/portable/test_print_companion.py`, fixtures | full matrix | app module tests + contract/audit tests (T1), or all non-Supervisor tests (T2) |
| E | Supervisor / process management | `src/deskmate_formats/supervisor/**` | full matrix | full matrix (Supervisor group is the cost; no saving is available) |
| F | Dependency / packaging | `pyproject.toml`, `MANIFEST.in` | full matrix | full matrix, both Pythons |
| G | CI / shared infrastructure | `.github/workflows/**`, `tools/**`, `qualification/**` | full matrix | full matrix + all workflows |
| H | Mixed categories | D + C | union (full matrix) | union of A–G selections |
| I | Deleted / renamed | `git diff --no-renames` yields delete + add | both paths classified; rename of a site file stays site-only | unchanged, and a rename out of `website/` selects full |
| J | Unknown path or failed classification | any path outside the allowlist; invalid SHA; `git diff` failure | **full matrix** (fail-closed, unit-tested) | unchanged, plus an explicit `full-fallback` reason in the manifest |

Observed evidence for the "today" column: run 46287530725 logged
`Changed paths: 15; portable matrix required: True`, and the three other `ci.yml`
runs behaved the same. The site-only branch is exercised by
`tests/portable/test_ci_scope.py`, not by any of the six runs.

### 5.2 Projected cost of the proposed selection

Local mean wall per selected set, and the hosted Windows projection. The scale is
**0.522**, derived as the mean hosted Windows test step (730.1 s) divided by the
mean local suite (1 399.45 s); the projection is `local × 0.522 + 102 s` of fixed
job cost. Across all eight observed Windows legs the mean job was **832.1 s**, and
the projection reproduces it exactly for the full suite — the only reason the
factor is used. On the four Python 3.13 legs alone the mean job was **847.5 s**.
See §9 for the limits of this scale.

| Selection | Local test wall | Projected Windows job | Elapsed vs the 832 s all-leg mean |
| --- | --- | --- | --- |
| T3 — full suite (today) | 1 399.4 s | 832 s | baseline |
| T2 — all non-Supervisor | 239.9 s | 227 s | −73% |
| T1 — format app + contract/audit tests | ~10–30 s | 107–118 s | −86 to −87% |
| A — docs prose consumers | ~5–10 s | 105–107 s | −87% |
| B — reference article | ~2 s (+ preview/qualification) | ~103 s | preview/qualification dominate |
| E — Supervisor change | 1 159.6 s | 707 s | −15% |

T1 and T2 keep the whole regression inventory in the repository; they change only
which modules a given diff executes. The projected numbers are **projections**; a
hosted measurement is required after implementation (§8).

### 5.3 Machine-readable selection explanation

Every implementation must publish, as a workflow artifact and in the job summary,
a document of the shape:

```json
{"schema_version": 1, "category": "format-isolated", "reason": "all changed paths are src/deskmate_formats/<app>.py, tests/portable/test_<app>.py or app fixtures",
 "selected": ["tests.portable.test_calendar", "tests.contract.repository_audit"],
 "omitted": ["tests.portable.test_supervisor_editing"],
 "fallback": null, "full": false}
```

with `fallback` naming the fail-closed path (`unknown-path`, `invalid-revision`,
`classifier-error`, `empty-selection`) when full testing was selected instead.
A selection that is empty, unparsable, or names a module that does not exist must
**fail** the job, never pass it.

### 5.5 Superseded runs, redundant validation and post-merge duplication

Three separate opportunities, each measurable today:

- **Superseded pull-request runs are not cancelled.** `ci.yml` has no
  `concurrency` block, so every push to an active pull request starts another
  30–36 runner-minute matrix that runs to completion even after a newer commit
  exists. `reference-qualification.yml` already cancels superseded runs
  (`concurrency` on `github.ref`, `cancel-in-progress: true`); `ci.yml` does not.
  The observed merge burst on 2026-11-29 (three merges in 61 s) is what a busy
  branch looks like from the queue side. Cancellation must apply to
  `pull_request` only: the `push` to `main` job must never be cancelled, because it
  is the post-merge gate.
- **Redundant validation across legs and workflows.** The OS-independent subset
  described in §2.4 runs four times per pull request within `ci.yml`, and
  `tools/audit_repository.py` plus `tools/check_reference_pages.py` also run in
  `reference-preview.yml` on the same pull request. Consolidating the invariant
  subset into one Linux job removes about 2.1–2.3 runner minutes per pull request
  without touching platform-specific installation, packaging or import checks.
- **Duplicate post-merge work.** A merge to `main` starts a fresh full `ci.yml`
  matrix (~26–30 Windows runner minutes), a fresh preview build, a publication
  run that repeats the map/build/link checks, and a fresh CodeQL analysis — even
  though the same revision was just tested on its pull request. Full post-merge
  testing and publication are **not** to be removed; the opportunity is to avoid
  paying for the identical PR run when the merged commit is byte-identical to a
  tested head (a reviewed equivalent, per §Phase 5 of the plan), and otherwise to
  keep both.
- **Publication is serialised, correctly.** `reference-publish.yml` uses
  `cancel-in-progress: false`, which is right: a deployment must never be
  cancelled by a newer one. Its cost is that stale runs fail their fresh-main
  guard on purpose, which shows as red on `main` even though nothing is broken.

### 5.4 Required-check identities and fail-closed aggregation

The active ruleset (`Protect main — tested pull requests`, id 26284411, enforcement
`active`) requires exactly four contexts, in this API order:

```
ubuntu-latest / Python 3.13
windows-latest / Python 3.13
ubuntu-latest / Python 3.14
windows-latest / Python 3.14
```

There is no classic branch protection on `main` (`404 Branch not protected`), the
ruleset has `strict_required_status_checks_policy: false`, requires zero approving
reviews, and allows merge, squash and rebase. **A required check is matched by job
name.** If a matrix ever produces per-shard names such as
`windows-latest / Python 3.13 (shard 2)`, the four required contexts no longer
match anything and the ruleset silently stops gating the work. Any sharding or
consolidation design must therefore keep one job per required context whose name is
literally unchanged, `needs:` every shard, and fails when any shard fails, is
cancelled or is skipped. That aggregator is the load-bearing safeguard for the whole
roadmap.

## 6. Proposed Windows sharding inventory

### 6.1 Method

Modules are never split, so each shard's per-module `setUpClass` cost stays with its
module and is not duplicated. Only the **job fixed cost (~102 s on Windows)** is
duplicated per shard. Partitions are greedy longest-processing-time over the
three-iteration mean module wall, which balances to within 0.05% here.

### 6.2 Partitions

| k | Shard loads (local s) | Projected Windows job per shard | Projected critical path | Aggregate Windows minutes per Python leg |
| --- | --- | --- | --- | --- |
| 1 (today) | 1 399.4 | 832 | **848 (measured, 3.13 leg)** | **13.9** |
| 2 | 699.7 + 699.7 | 467 | **467** | 15.6 |
| 3 | 466.5 × 3 | 345 | **345** | 17.3 |
| 4 | 349.9 × 4 | 285 | **285** | 19.0 |

Shard composition for k=2 (largest member first):
shard A — `test_supervisor_editing`, `test_supervisor_driver`,
`test_supervisor_execution_source`, `test_supervisor_bridge` (642.9 s Supervisor);
shard B — `test_supervisor_s2_live`, `test_supervisor_timeouts`, `test_campaign_env`,
`test_supervisor_task_queue` (516.7 s Supervisor). Both shards remain
Supervisor-dominated; a "Supervisor versus everything else" split is **worse for
latency** (815 s versus 248 s, critical path ~817 s) and is only useful for
*selection*, not for sharding.

k=4 also separates the heavy Supervisor modules, which is attractive because
`test_supervisor_editing` (343.8 s mean) and `test_supervisor_s2_live` (301.3 s)
cannot be split without touching the tests themselves.

### 6.3 Duplicated setup, isolation risks and runner consumption

- **Duplicated per-shard cost:** ~102 s of fixed job work (checkout, Python setup,
  build, installs, audits) per Windows shard. k=2 costs **+1.7 aggregate minutes per
  Python leg**, ~+3 per pull request across 3.13 and 3.14; k=3 costs ~+7; k=4 costs
  ~+10. Against that, k=2 cuts elapsed **~381 s (−45%)**.
- **Fixture isolation:** `TaskRepo` builds **one template repository per process**
  and clones it per test. Splitting modules across processes means each shard builds
  its own template (~1–2 s and ~6 Git spawns), which is measurable but small. No
  test depends on state created by a module in another shard, because the harness
  already runs modules in one process and passes with that isolation; the risk to
  check is any future cross-module shared state.
- **Ports and sockets:** several Supervisor tests bind ephemeral loopback ports
  (`test_supervisor_task_http`, `test_supervisor_http`). Shards run on separate
  runners, so contention is not an issue there; do **not** parallelise shards inside
  one local process.
- **Runner availability:** four Windows shards per Python version request up to 8
  Windows runners per pull request. The observed job start latency is already 10–37 s
  with 5 jobs; more concurrent Windows jobs may increase that latency, which the
  projection does not model.
- **Instrumentation:** sharding must run **uninstrumented** (as CI does today). The
  performance harness refuses a second concurrent instrumented run in one process,
  and is not used by CI.

## 7. Implementation roadmap

The full roadmap, with safeguards and review gates, is preserved in
[the improvement plan](ci-performance-improvement-plan-20261129.md). In brief:

| Phase | Content | Evidence-backed effect |
| --- | --- | --- |
| 0 | This baseline | — |
| 1a | Cancel superseded PR runs; consolidate OS-independent audits; nightly full matrix; manual full override | −2.8 runner min/PR (consolidation); elapsed on superseded runs |
| 1b | Documentation-aware routing + Supervisor isolation | −70% Windows elapsed for format-only changes; −87% for docs-only |
| 2 | Duration-balanced Windows shards | 848 → 467 s (k=2) or 285 s (k=4) critical path, at +3–10 runner min/PR |
| 3 | Route-scoped browser qualification | 280 → ~60–150 s projected for article-only changes |
| 4 | Python 3.13 primary, 3.14 lighter for routine changes | −16 runner min/PR, elapsed unchanged |
| 5 | Caching; PR/post-merge duplicate removal | ~2–3 min/PR plus publication reliability |
| 6 | Extend routing to further subsystems | only after boundaries are demonstrated |

## 8. Before/after benchmarking protocol

For each implementation campaign, using the existing harness and no new paid
services:

1. **Pin revisions.** Record the implementation base SHA and the selected change
   sets: docs-only, format-only, Supervisor, mixed, and a packaging change. Reuse
   the historical PRs named in §5.1 as the change-set definitions.
2. **Match environments.** Same runner labels and image, same Python patch version,
   same step set. A hosted comparison must use the same workflow revision except
   for the change under test.
3. **Report the three quantities separately**: queue delay (run created →
   started, plus per-job start latency), execution time (job and run), and
   **aggregate runner minutes**. Never present one as another.
4. **Reconcile test identity and outcomes.** Discovery count, executed count,
   skips, failures and module inventory must be listed on both sides. A selection
   that omits tests must show the omission and its reason, not merely a green job.
5. **Verify selection correctness independently**: for every changed module, the
   selected set must include each test module that imports it, computed from the
   import graph, plus the contract/audit tests. Any disagreement fails the check.
6. **Treat local variation explicitly.** Interleave arms (`A B B A` blocks,
   k ≥ 4, pre-registered statistic) per PR #252 §7; publish the matched-control
   band from the same host, day and flags. Do not convert any band into a CI gate.
7. **Measure each optimization independently.** Concurrency, consolidation,
   routing, sharding, matrix tiering and caching each get their own before/after;
   combined effects are not additive and must not be summed.
8. **Label every claim** `measured`, `projected` or `hypothesis`. The numbers in §5
   and §6 of this report are projections and are labelled as such.
9. **Fresh local baseline when a matched local pair is needed.** PR #251's runs are
   schema 2, and PR #252 changes the completeness meaning and bumps to schema 3, so
   a future comparison must re-baseline under the then-current schema rather than
   compare a boolean that answered a different question. Requirements: same host,
   quiet gate, campaign-owned environment, one discarded warm-up, three recorded
   runs, and the interleaved design above.
10. **No absolute timing threshold becomes a required check.** Durations on shared
    runners stay observations.

Ranking of the proposed optimizations by evidence, complexity and regression risk:

| Rank | Optimization | Evidence strength | Complexity | Regression risk |
| --- | --- | --- | --- | --- |
| 1 | Cancel superseded PR runs | Direct (no `concurrency` in `ci.yml`; qualification already has it) | Trivial | Very low |
| 2 | Documentation-aware routing (A/B, C unchanged) | 83% of wall in Supervisor; docs consumers listable | Medium | Low–medium |
| 3 | Supervisor isolation for format changes | Import boundary measured; 239.9 s remainder | Medium | Medium |
| 4 | Python matrix tiering | 3.14 never on critical path | Low | Low (policy-sensitive) |
| 5 | OS-independent audit consolidation | 2.8 min/PR duplicated | Low | Low |
| 6 | Windows sharding | Module costs measured | Medium–high | Medium (runner/name risk) |
| 7 | Browser-qualification route scoping | 223 s measured | Medium | Medium (visual coverage) |
| 8 | Dependency/browser caching | Not measured here | Low | Low |
| 9 | Production Git-call batching (`task_git.py`) | 66.5% of wall attributable to Git | High | High — separate campaign |

## 9. Outstanding measurement requirements and limitations

- **Hosted-to-local scale is an assumption.** The Windows test step is 646–851 s
  hosted (mean 730.1 s) against ~1,400 s local *traced*; the 0.522 factor is used
  only for projections and happens to reproduce the measured 847.5 s mean job from
  the full suite. It may mix three effects (tracing overhead, runner speed, VM
  contention) and must be replaced by measurement after the first implementation.
- **Tracing overhead is still unquantified** (PR #251 §8); a matched uninstrumented
  full-suite control is required before any suite-wide local speedup is claimed.
- **Local evidence is Windows-only**, one host, CPython 3.13.17, six vCPUs. POSIX
  local behaviour is unmeasured.
- **Billed minutes are unavailable**; `/timing` returns zero for every job. Only
  aggregate runner execution minutes are reported.
- **Per-subcommand Git duration is inferred**, not measured; only counts and
  per-test totals are observed.
- **`test_pointer` (33.0 s, zero Git, zero spawns) is unexplained** and needs a
  focused profile before any claim that all remaining cost is I/O.
- **The six runs cover one workflow family**; the publication and CodeQL costs in
  §2.6 were read from adjacent runs, not from the assigned IDs.
- **`mergeStateStatus` and job timings are point-in-time**; PR #252 may merge, and
  the base may move, after this report.
- **No hosted measurement of a selective workflow exists**, because none was
  implemented and no dummy pull request was created.

## 10. Recommended first implementation assignment

**CI-OPT-002 — scheduling and explanation scaffolding (no routing change).**

Scope, deliberately small and independently reviewable:

1. Add a `concurrency` group to `ci.yml` cancelling superseded runs on the same
   pull request (`cancel-in-progress` true for `pull_request`, false for `push` on
   `main`). `reference-qualification.yml` already does this; `ci.yml` does not.
2. Make the classifier emit a machine-readable selection manifest with the exact
   four required contexts unchanged, and make each matrix leg fail if the manifest
   is missing, empty or unparsable. Include the site-only case, whose message in
   §2.6 must be corrected to describe the coverage `reference-preview` actually
   provides.
3. Add a scheduled nightly full-matrix run and a manual `workflow_dispatch` full
   override, without altering any pull-request job name.
4. Correction only, no consolidation yet: add REUSE lint to the site path so a
   site-only change cannot merge without licence declarations.

**CI-OPT-003** then implements the documentation-aware tiers (A, B) with T1/T2
format selection and a fail-closed aggregator. **CI-OPT-004** adds Supervisor
isolation, and **CI-OPT-005** evaluates sharding with the §6 inventory. Production
Git batching stays with the Supervisor campaign, separate from CI scheduling, per
the assignment's safeguard.

## 11. Evidence, provenance and reproduction

- Hosted: GitHub REST API `/actions/runs/{id}`, `/jobs`, `/timing`, and job logs for
  the six assigned runs, read read-only; raw JSON, summaries and analysis scripts
  retained privately under the campaign's evidence directory.
- Local: the three schema-2 projections committed by PR #251
  (`docs/evidence/quiet-host-001-iteration-{1,2,3}.public.json`), re-analysed, not
  re-run. Input files were not modified.
- Ruleset: `/repos/.../rulesets/26284411` and the branch-protection endpoint.
- Selection examples: `gh` changed-file lists for PRs #238, #242, #245, #246, #251
  and #254, plus reconstructed path sets for the deleted, renamed, unknown and
  empty-diff cases, classified by calling the committed
  `tools/ci_scope.py:needs_portable` directly.
- Static inventory: `def test_` counting at `cddb7ef` and at `5ebf9db`.

Limitations of publication: this report contains no private paths, credentials,
raw logs or third-party material. The sanitized evidence JSON carries only
durations, counts, verdicts and public revisions.
