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

**Reconciled with `main` at `08dafa26`** (PR #257 merge) after the first review
round: `origin/main` was merged into the campaign branch so this revision ships
against the current base. Every hosted and local observation stays pinned to the
revision that produced it (`5ebf9db` for the workflow set, `cddb7ef` for the local
projections); §3.2 records the inventory delta at `08dafa2`, and no measurement was
re-taken. **Review corrections:** 26 review threads were raised against the first
pushed head `d4c0d96`; §12 records each disposition, and §11 records how the derived
numbers are recomputed from the published observations.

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
**776–1003 s of elapsed time** and **31.2–36.3 aggregate runner minutes** each. A
**Windows leg was the critical path in every one of them, but not the same leg**: the
`windows-latest / Python 3.14` job finished last in two runs (by 15 s and 29 s) and
the `windows-latest / Python 3.13` job in the other two (by 58 s and 134 s). The two
Ubuntu legs together were 16–20% of runner minutes. The portable test step alone is
**646–851 s on Windows** against **108–147 s on Ubuntu** for the same suite, so that
platform gap is the dominant term in pull-request elapsed time.

The decisive local finding is attribution. The preserved full-suite reports put
**83.1% of iteration 1's attributed test wall time in the Supervisor subsystem**
(27 modules, 290 tests, 1145.7 s of 1379.0 s) and **93.5% of all 11 160 Git calls**
in the same group. Outside the Supervisor group the entire portable suite costs
**239.9 s**. An isolated file-format change therefore re-runs a test group that
accounts for roughly **83% of the suite's wall time** and whose package is imported
by **28 of 150** test modules (§4.4). Whether omitting it is safe is a routing
decision that a replayed selection must test (§8); this baseline measures the cost
side of that trade only.

Principal findings, each expanded in its section:

1. **A Windows leg is the critical path** in all four measured runs. Which
   interpreter wins is a coin toss within a few tens of seconds: 3.14 finished last
   in 46286679578 (776 s against 747 s) and 46287486254 (893 s against 878 s), and
   3.13 finished last in 46287530725 (1002 s against 868 s) and 46288395607 (830 s
   against 772 s). Elapsed time is the last job's completion instant plus 0–1 s of
   run bookkeeping (§2.2).
2. **Operating-system-independent work is repeated four times per pull request**
   (REUSE, wheel build, install, import check, repository audit, Ruff, deployment
   tests) for about **2.8 runner minutes** of duplicated effort and no elapsed-time
   change (§2.4).
3. **The Python 3.14 legs cost 15.9–17.9 runner minutes per pull request** (mean
   16.7). They set the critical path in two of the four runs, by 15 s and 29 s, so a
   lighter 3.14 leg is a runner-minute saving whose latency effect is small and
   must be measured, not dismissed (§2.5).
4. **Supervisor tests are 83% of local wall time and 93.5% of Git calls**, and the
   package is imported by 28 of 150 test modules — 26 `test_supervisor*` modules
   and two specially named ones (§3, §4).
5. **A format-only selection would keep 1,810 of 2,100 tests** at the campaign base
   and cut the projected Windows job from ~832 s to ~227 s; a docs-only selection
   would cut it to ~107 s (§5).
6. **Two-way module-boundary sharding cuts the projected Windows critical path to
   467 s** at the cost of about **+1.7 aggregate runner minutes per Python leg**;
   three-way gives 345 s and four-way 285 s at progressively higher cost (§6).
7. **The four required check identities are unchanged and still match the active
   ruleset.** A sharding or aggregation design that renames them does not silently
   relax gating: the four contexts are simply never reported, so the pull request
   cannot merge. Preserving the exact names is still the requirement (§5.5, §6.3).
8. **PR #251 merged, PR #252 did not**, and #252 is now **conflicted** against main
   because it was stacked on #251's head (§3.1).
9. **The observed 3% run-to-run drift is a matched-control observation, not a
   significance threshold**; no campaign may adopt it as one (§3.4).
10. **Two existing hosted states deserve mention but not this campaign's repair**:
    on a site-only diff the skip message claims coverage that `reference-preview`
    does not provide, and no required context checks licence declarations for such a
    diff; and failed publication runs report as red on `main` (§2.6).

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
| 46290625157 | Reference browser qualification | pull_request | `1bd0fba52f` | success | 0 s | 283 s | 4.67 |
| 46290625107 | Reference site preview | pull_request | `1bd0fba52f` | success | 0 s | 20 s | 0.28 |

Queue delay is **0 s at run level in all six** (`created_at` equals
`run_started_at`). Job start-up latency is not zero and is part of the critical
path: the `changes` job starts 2–3 s in, the Ubuntu legs 8–21 s, the
`windows-latest / Python 3.13` leg **8–37 s** in and the 3.14 Windows leg 8–14 s. The 37 s case is run
46287530725, which is also the slowest run.

Aggregate runner minutes are the sum of executed job durations; the three `skipped`
jobs in the browser-qualification run are excluded (the API reports them with a
duration of −1, and including them would subtract 2 s from the total). **Billed
minutes are unavailable and are recorded as `null`.** The only billing-adjacent
observation is that the `/timing` endpoint returned `total_ms: 0` for every job of
all six runs; that is the API's value for this repository, not a measurement of
zero billed usage and not evidence about a billing plan.

### 2.2 Where elapsed time goes

Every job starts 2–37 s after the run, so the quantity that determines elapsed time
is each job's **completion instant measured from the run's start**, not its duration.
Start → end offsets, in seconds:

| Run | 3.13 Windows | 3.14 Windows | 3.13 Ubuntu | 3.14 Ubuntu | Last job | Elapsed − last end |
| --- | --- | --- | --- | --- | --- | --- |
| 46286679578 | 11 → 747 | 14 → **776** | 184 | 206 | 3.14 Windows | 0 s |
| 46287486254 | 11 → 878 | 10 → **893** | 163 | 199 | 3.14 Windows | 0 s |
| 46287530725 | 37 → **1002** | 10 → 868 | 201 | 181 | 3.13 Windows | 1 s |
| 46288395607 | 8 → **830** | 8 → 772 | 178 | 207 | 3.13 Windows | 0 s |

Elapsed minus the last completion instant is **0–1 s in all four runs**, so elapsed
time is the last job's completion instant plus run bookkeeping. The last job is a
Windows leg every time, but the two Windows legs are only 15–134 s apart, so the
critical path is "the slower Windows leg", not one interpreter: 3.14 finished last
in 46286679578 (by 29 s) and 46287486254 (by 15 s), 3.13 in 46287530725 (by 134 s)
and 46288395607 (by 58 s).

The portable test step inside that job is 646–851 s for 3.13 and 666–766 s for 3.14
(mean 730.1 s across the eight legs); the remaining 90–117 s is fixed per-leg work
(§2.3).

*Correction:* an earlier revision compared elapsed time with the **durations** of the
Windows 3.13 jobs (736/867/965/822 s) and concluded that leg determined every run.
That comparison omitted each job's 8–37 s start delay, which is exactly what turns a
duration into a completion instant; the corrected comparison is above, and every
dependent claim in §1, §5, §6, §7 and the companion plan now follows it.

### 2.3 Cost by function (mean of eight legs per OS)

| Function | Windows (s) | Ubuntu (s) |
| --- | --- | --- |
| Regression testing (`Portable tests only`) | 730.1 | 131.1 |
| Package build (`python -m build`) | 24.1 | 7.5 |
| Dependency installation (build tools, observer extra, MCP extra, schema tools, base wheel) | 33.0 | 13.9 |
| Observer tests without the image extra | 9.5 | 4.9 |
| Official MCP SDK stdio integration | 6.6 | 4.5 |
| Repository publication audit | 5.5 | 4.4 |
| Checkout | 9.4 | 2.6 |
| Import/entry-point check | 3.5 | 1.8 |
| REUSE licence declarations | 2.4 | 2.4 |
| Deployment-script portability tests | 1.2 | 0.1 |
| Ruff | 0.4 | 0.1 |
| Action setup, teardown and job bookkeeping | 3.6 | 1.9 |
| **Sum of the step means** | **829.4** | **175.1** |

The eight input legs for `Build wheel and source archive` are 28/23/22/23/25/29/21/22 s
(Windows, mean 24.1 s) and 9/6/6/9/7/9/8/6 s (Ubuntu, mean 7.5 s), so the published
means are the arithmetic means of the observations.

The step means sum to **2.7 s (Windows) and 3.4 s (Ubuntu) below the job means** of
832.1 s and 178.5 s, because each step's seconds are reported separately from the
job's start and completion timestamps. The projection in §5.2 therefore uses the
**job-level remainder** — mean job minus mean test step — which is **102.0 s on
Windows** (range 90–117 s across the eight legs) and **47.4 s on Ubuntu**.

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

`reference-preview` on a pull request runs `tools/audit_repository.py` and
`tools/check_reference_pages.py`. On merge, `reference-publish` repeats the page-map
validation, `npm test`, the build and the generated-link audit, but **not**
`tools/audit_repository.py`. Those post-merge repetitions are cheap in seconds but
are genuine duplicates (§8, Phase 5).

### 2.5 Python matrix cost

The 3.14 legs cost **957–1071 s of runner time per pull request** across both
operating systems — 15.9–17.9 runner minutes, mean 16.7, of 31.2–36.3 total
(Windows 762–883 s, Ubuntu 160–199 s). They finished **before** the Windows 3.13 leg
in two runs and **after** it in two, by 15 s and 29 s. Removing them from *routine*
pull-request runs would therefore have shortened elapsed time by **0 s in two runs
and 15–29 s in the other two**, while removing 16.7 of 34.1 mean runner minutes.

The saving is in runner minutes, not latency: the two Windows legs are close enough
that either can be last, so a lighter 3.14 leg buys runners and costs nothing in the
runs where it already finishes first. The 0–29 s effect is measured; whether a
lighter 3.14 leg on a different runner image would keep it off the critical path is
not, and §8 requires a hosted before/after for this change like any other.

### 2.6 Failures, cancellations and omissions

- **None of the six runs failed or was cancelled.** The `focused` and
  `comprehensive` qualification jobs are `skipped` by their `if:` conditions, which
  the API reports with no start time (-1 s duration). That is intentional design.
- **Publication is not part of these six runs but is part of the merge-to-trust
  story.** Three `Publish DeskMate reference` runs failed within one minute on
  2026-11-29 (18:21:14, 18:21:40, 18:22:14). Each failed in the `Deploy` step with
  `Fetching artifact metadata failed` / `No artifacts named "github-pages" were
  found for this workflow run`, reported by `actions/deploy-pages`; each consumed
  ~34 s and a later main push published successfully. The **symptom** is established;
  the cause is not. The fresh-main guard passed in the inspected run, which rules
  out a stale-SHA rejection *for that run* but does not identify why the deployer
  could not see the artifact; the workflow's own `Wait for Pages artifact indexing`
  step queries the REST artifact index, which is not the index `deploy-pages`
  consults, so a green indexing step is not evidence about the deploy attempt
  either. §Phase 5 carries the symptom, not a diagnosis. No repair was attempted
  here.
- **Two workflows are not in the assignment's file list and do run on every pull
  request**: GitHub's dynamic **CodeQL** workflow and **Dependabot** update-graph.
  On run 46298739353 (PR #257 head `63f8335d`) the four `Analyze` jobs totalled
  **322 runner seconds — 5.4 runner minutes** — with python 82 s,
  javascript-typescript 62 s, actions 35 s and java-kotlin 143 s; the java-kotlin
  job, at 143 s, is the longest job and therefore sets that run's wall time. Their
  cost is real but outside `ci.yml`'s ownership; the java-kotlin analysis of a
  Python/JavaScript repository is recorded as an observation for the operator, not
  as a recommendation to change settings.
- **The site-only skip message overstates its coverage, and no required context
  checks licences for such a diff.** When `tools/ci_scope.py` classifies a diff as
  site-only, every portable step is gated off — including the REUSE lint, which runs
  only when `portable` is `true` — and one step prints *"Site-only changes; required
  portable matrix status completed; full tests covered by reference preview."*
  `reference-preview.yml` runs the source-map check, the classifier's own tests, the
  publication audit, `npm test`, the build, the generated-link audit and the theme
  check — it does **not** run the portable suite or REUSE. So the message is
  inaccurate, and a site-only diff currently gets no REUSE licence check anywhere.
  Because `reference-preview` is not one of the four required contexts, a REUSE
  failure there could not block a merge even if the check were added to it: §10
  therefore requires the correction to report through a required context. Both
  facts are existing behaviour and neither was changed.

## 3. Local profiling reconciliation

### 3.1 Preserved evidence and its integration status

- **PR #251 is merged** (`c629057`, head `d21e17f` as at planning). Its three
  instrumented full-suite projections, conditions file and comparison file are in
  `docs/evidence/` and were read, never edited.
- **PR #252 is open and blocked.** At this revision its head is `567af76` against
  base `5ebf9db` and the API reports `mergeStateStatus: BLOCKED`; when the campaign
  measured, the head was `833313a`, stacked on #251's head `d21e17f`, and the API
  reported `DIRTY`, so the branch has been reconciled since. The campaign preserves
  **original verdicts as recorded** and treats #252 as a *proposed reassessment* that
  is not in main. Nothing in this report depends on #252 landing.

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
cannot measure itself); the other 45 are **environmental and platform-dependent** —
they depend on the operating system, privileges or installed extras, so ordinary
uninstrumented discovery on the same Windows host skips them too: 22 POSIX/pidfd
semantics, 7 symlink-privilege cases in `test_campaign_env`, 4 missing `mcp` extra,
3 missing FontTools, 2 missing capstone, 2 symlink refusals in
`test_supervisor_deterministic`, 2 POSIX process-tree cases, 1 PyMuPDF, 1
preservation symlink, 1 draw symlink. So instrumented and ordinary discovery cover
the same 2,080 tests and differ in 18 outcomes — the harness's own tests, which are
skipped only while instrumentation is active — not in the workload.

**Inventory now.** At the measured revision `cddb7ef`, static counting of `def test_`
methods over `tests/portable` yields exactly **2,080** methods in **149** modules —
the same 2,080 the harness discovered, which validates static counting as a cheap
inventory proxy. The same predicate gives **150 modules and 2,100 methods** at this
campaign's base `5ebf9db` (`test_print_companion` plus 20 tests) and **151 modules
and 2,115 methods** at the reconciled `main` `08dafa2`
(`test_calendar_record_lifecycle` plus 15 tests, from PR #257). A future before/after
pair must reconcile against its own base, not against 2,080.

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

### 4.1 Subsystem shares (iteration 1; denominator = 1,378.99 s attributed)

| Subsystem | Modules | Tests | Wall (s) | Share | Git calls | Git duration (s) |
| --- | --- | --- | --- | --- | --- | --- |
| **Supervisor** | 27 | 290 | **1 145.73** | **83.08%** | **10 436** | **834.6** |
| Other mixed/format | 56 | 869 | 71.62 | 5.19% | 43 | 3.6 |
| Campaign environment | 1 | 88 | 68.19 | 4.94% | 421 | 49.0 |
| Performance harness | 1 | 116 | 34.07 | 2.47% | 260 | 31.1 |
| Archive formats | 9 | 103 | 18.33 | 1.33% | 0 | 0.0 |
| Observer/MCP | 13 | 84 | 13.43 | 0.97% | 0 | 0.0 |
| Calendar | 12 | 91 | 10.47 | 0.76% | 0 | 0.0 |
| Draw | 3 | 30 | 7.16 | 0.52% | 0 | 0.0 |
| Worksheet | 3 | 47 | 3.11 | 0.23% | 0 | 0.0 |
| Telecom | 8 | 192 | 2.46 | 0.18% | 0 | 0.0 |
| Preservation | 1 | 20 | 2.25 | 0.16% | 0 | 0.0 |
| Address Book | 3 | 35 | 0.94 | 0.07% | 0 | 0.0 |
| Filer | 3 | 39 | 0.49 | 0.04% | 0 | 0.0 |
| 86Box observer | 4 | 27 | 0.41 | 0.03% | 0 | 0.0 |
| Faxback | 2 | 8 | 0.23 | 0.02% | 0 | 0.0 |
| Music | 1 | 13 | 0.07 | 0.01% | 0 | 0.0 |
| Corkboard | 1 | 22 | 0.02 | 0.00% | 0 | 0.0 |
| Font | 1 | 6 | 0.01 | 0.00% | 0 | 0.0 |
| **Total** | **149** | **2 080** | **1 378.99** | **100.00%** | **11 160** | **918.3** |

Each measured module carries exactly one subsystem label, so the rows are a
partition of the measured inventory and the columns sum to it: 149 modules, 2,080
tests, 1,378.99 s of attribution (100.00% against the iteration-1 denominator) and
11,160 Git calls. *Correction:* an earlier revision mixed two groupings, so its
module column summed to 168 and its largest row read 78 modules; the table is now
derived from the module records only.

Three-iteration means give the same shape against their own denominator: Supervisor
**1,159.59 s of 1,399.45 s (82.86%)**, everything else 239.86 s. The sanitized
evidence carries the two windows as separate arrays — `subsystem_shares_iteration_1`
with its 1,378.99 s denominator and `subsystem_shares_mean` with its 1,399.45 s
denominator — so no array divides one observation window by another.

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

`test_pointer` is the one heavy module with **zero traced Git calls and zero
spawns** (70 tests, 32.99 s of wall). It is also the one module whose parent CPU is
measured at essentially its whole wall time — 33.03 s — so it is CPU-bound in this
sample rather than waiting on a subprocess, and no Git-routing change can affect it.
Why 70 pointer tests take 33 s is not explained by this evidence; it is listed as an
open measurement item (§9).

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
| everything else (14 subcommands) | 503 | 4.51% | mixed |

**Duration per subcommand is not measured and is not reported as if it were.** The
harness records call duration per *test*, not per subcommand, so any per-subcommand
seconds figure would be a proportional allocation. What is measured is: the total
(918.3 s), the per-test and per-module distribution, and the call counts. The
`side` column above is **inferred** from reading `supervisor/task_git.py` against
the counts, and is labelled as inference; PR #251 §6 and the optimisation-arms plan
already derive the same map from focused traces.

### 4.4 What can be isolated, and what cannot

`grep`-level dependency inventory over the base revision:

- **28 of 150 portable test modules import `deskmate_formats.supervisor`** at the
  campaign base `5ebf9db`: 26 `test_supervisor*` modules, `test_draw_comparison_audit`
  (the publication audit validator) and `test_task_fixture_isolation` (the `TaskRepo`
  template). The predicate is a static AST scan of every `tests/portable/test_*.py`
  at that exact revision for `import deskmate_formats.supervisor`,
  `from deskmate_formats import supervisor` or `from deskmate_formats.supervisor…`;
  the categories sum to the 28. At the measured `cddb7ef` the same predicate finds 28
  of 149. Two non-test fixture helpers (`task_fixture.py`,
  `app_server_fixture.py`) import the package as well.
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
| C | Shared website layout/CSS | `website/src/**`, `website/lib/**` | portable **skipped**; preview + routine qualification | unchanged, plus REUSE reported through a required context *(gap §2.6)* |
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
**0.522** — mean hosted Windows test step (730.1 s) ÷ mean local suite (1 399.45 s) —
and the projection is `local × 0.522 + 102.0 s` of job-level fixed cost (§2.3). The
full-suite row therefore equals the all-leg mean job **by construction**:
1 399.45 × 0.522 + 102.0 = 832.1 s. That identity is arithmetic consistency between
two constants, not validation. The one independent check is the split by
interpreter: the four Windows 3.13 legs averaged **847.5 s** (15.4 s above the model)
and the four 3.14 legs **817 s** (15.1 s below), so the model is optimistic for 3.13
and pessimistic for 3.14 by roughly equal amounts. See §9 for the limits of this
scale.

| Selection | Local test wall | Projected Windows job | Change vs the 832 s all-leg mean |
| --- | --- | --- | --- |
| T3 — full suite (today) | 1 399.4 s | 832 s | baseline |
| T2 — all non-Supervisor | 239.9 s | 227 s | −73% |
| T1 — Calendar app + contract/audit tests | 16.3 s | 111 s | −87% |
| A — docs prose consumers | 9.4 s | 107 s | −87% |
| B — reference article | not measured separately | — | preview/qualification dominate (plan Phase 3) |
| E — Supervisor change | 1 159.6 s | 707 s | −15% |

The sets are fixed, not ranges. **T1** = the 12 Calendar modules (10.47 s mean plus
`test_repository_audit` 4.19 s, `test_reference_pages` 0.43 s,
`test_format_readiness` 1.21 s and `test_ci_scope` ~0 s) = 16.3 s. **A** = those four
contract modules plus `test_archive_capabilities`, `test_historical_utility_fixtures`,
`test_preservation`, `test_prepare_history_figures` and `test_tvdog_references` =
9.4 s. T1 and T2 keep the whole regression inventory in the repository; they change
only which modules a given diff executes. Every value in the last two columns is a
**projection**; a hosted measurement is required after implementation (§8).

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

### 5.4 Superseded runs, redundant validation and post-merge duplication

Three separate opportunities, each measurable today:

- **Superseded pull-request runs are not cancelled.** `ci.yml` has no
  `concurrency` block, so every push to an active pull request starts another
  31–36 runner-minute matrix that runs to completion even after a newer commit
  exists. `reference-qualification.yml` has a `concurrency` block, but its group is
  `github.ref` with `cancel-in-progress: true` for every event, so a `push` run on
  `main` can cancel a running qualification job, and — because GitHub queues at most
  one pending run per group, with the newest replacing the older pending one — a
  queued post-merge qualification run can be replaced before it starts. Neither is
  acceptable for a non-PR gate.

  The required behaviour for any implementation is therefore:

  - **`pull_request`**: group keyed by workflow **and** pull-request number,
    `cancel-in-progress: true`. A superseded PR run may be cancelled; that is the
    whole saving.
  - **`push`, `schedule`, `workflow_dispatch`**: a group that is **unique per run**
    (include `github.run_id`) with `cancel-in-progress: false`. A non-PR run can then
    be neither cancelled nor replaced in the queue, so every merged revision keeps
    its post-merge gate and every dispatched qualification run executes.
  - **The same rule in `reference-qualification.yml`**, whose current `github.ref`
    group would otherwise let a `main` push replace a pending qualification run.

  `cancel-in-progress: false` on its own does not protect a *pending* run; only the
  group key does. No workflow was changed here.
- **Redundant validation across legs and workflows.** The OS-independent subset
  described in §2.4 runs four times per pull request within `ci.yml` (2.8 combined
  runner minutes), and `tools/check_reference_pages.py` also runs in
  `reference-preview.yml` on the same pull request. Consolidating the invariant
  subset into one Linux job removes three of the four copies; after paying the
  retained job's own fixed cost, the net saving is **projected at roughly 1.5–2
  runner minutes per pull request** and must be measured. Consolidation is a
  separate assignment (§10, CI-OPT-002b) because the measured duplication does not
  settle the net figure.
- **Duplicate post-merge work.** A merge to `main` starts a fresh full `ci.yml`
  matrix (~26–30 Windows runner minutes), a fresh preview build, a publication
  run that repeats the map/build/link checks, and a fresh CodeQL analysis — even
  though the same revision was just tested on its pull request. Full post-merge
  testing and publication are **not** to be removed; the opportunity is to avoid
  paying for the identical PR run when the merged commit is byte-identical to a
  tested head (a reviewed equivalent, per §Phase 5 of the plan), and otherwise to
  keep both.
- **Publication is serialised, and that part is right.** `reference-publish.yml`
  uses a fixed group with `cancel-in-progress: false`, so a running deployment is
  never cancelled by a newer one. A fixed group still allows a *pending* run to be
  replaced, so the per-run-uniqueness rule above applies to non-PR events here too.
  The observed red runs on `main` are not stale-SHA rejections: the fresh-main guard
  passed in the inspected failure (§2.6), so the guard's cost is not what produced
  them.

### 5.5 Required-check identities and fail-closed aggregation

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
`windows-latest / Python 3.13 (shard 2)`, the four required contexts are never
reported. GitHub does not read a missing required check as satisfied — it waits, and
the pull request stays unmergeable — so the failure mode is a blocked merge rather
than a quiet bypass. Either way the design must keep one job per required context
whose name is literally unchanged, `needs:` every shard, and fails when any shard
fails, is cancelled or is skipped. That aggregator is the load-bearing safeguard
for the whole roadmap.

## 6. Proposed Windows sharding inventory

### 6.1 Method

Modules are never split, so each shard's per-module `setUpClass` cost stays with its
module and is not duplicated. Only the **job fixed cost (~102 s on Windows)** is
duplicated per shard. Partitions are greedy longest-processing-time over the
three-iteration mean module wall, which balances to within 0.05% here.

### 6.2 Partitions

| k | Shard loads (local s) | Projected Windows job per shard | Projected critical path | Aggregate Windows minutes per Python leg |
| --- | --- | --- | --- | --- |
| 1 (today) | 1 399.4 | 832 | **832** (all-leg mean; observed 3.13 mean 847.5) | **13.9** |
| 2 | 699.7 + 699.7 | 467 | **467** | 15.6 |
| 3 | 466.5 × 3 | 345 | **345** | 17.3 |
| 4 | 349.9 × 4 | 285 | **285** | 19.0 |

The k = 1 row is the calibration row of §5.2, so it reads 832 s and not the 847.5 s
mean of the four Windows 3.13 jobs: comparing a sharded projection against one
leg's observation would overstate the reduction by 15 s.

Shard composition for k=2 (largest member first):
shard A — `test_supervisor_editing`, `test_supervisor_driver`,
`test_supervisor_execution_source`, `test_supervisor_bridge` (642.9 s Supervisor);
shard B — `test_supervisor_s2_live`, `test_supervisor_timeouts`, `test_campaign_env`,
`test_supervisor_task_queue` (516.7 s Supervisor). Both shards remain
Supervisor-dominated. A "Supervisor versus everything else" split projects 707 s and
227 s, so its critical path is **707 s** — the same 15.6 aggregate runner minutes per
leg as balanced k = 2, but 240 s slower on the critical path. The Supervisor boundary
is therefore useful for *selection*, not for sharding.

k=4 also separates the heavy Supervisor modules, which is attractive because
`test_supervisor_editing` (343.8 s mean) and `test_supervisor_s2_live` (301.3 s)
cannot be split without touching the tests themselves.

### 6.3 Duplicated setup, isolation risks and runner consumption

- **Duplicated per-shard cost:** ~102 s of fixed job work (checkout, Python setup,
  build, installs, audits) per Windows shard. k=2 costs **+1.7 aggregate runner
  minutes per Python leg** (+3.4 per pull request across both Python versions), k=3
  +3.4 per leg (+6.8) and k=4 +5.1 per leg (+10.2). Against that, k=2 cuts the
  projected critical path by **365 s (−44%)** from the 832 s all-leg mean. Measured
  against the 847.5 s 3.13 mean the same partition implies −380 s, but that mixes an
  all-leg model with one leg's observation and is not used here.
- **Fixture isolation is unproven, not established.** `TaskRepo` builds **one
  template repository per process** and clones it per test, so each shard builds its
  own template (~1–2 s and ~6 Git spawns) — measurable but small. The only
  observation available is that the suite passes when every module runs in one
  process in discovery order. That is **not** evidence that a shard starting
  mid-order sees the same state: a module that initialises process-wide state which
  a later module relies on would pass serially and fail when split. Adoption
  therefore requires a real disjoint-shard run plus a check for cross-module state
  (`setUpModule`, module-level caches, environment variables, shared temp
  directories) before any timing claim is treated as the cost of sharding.
- **Ports and sockets:** several Supervisor tests bind ephemeral loopback ports
  (`test_supervisor_task_http`, `test_supervisor_http`). Shards run on separate
  runners, so contention is not an issue there; do **not** parallelise shards inside
  one local process.
- **Runner availability:** four Windows shards per Python version request up to 8
  Windows runners per pull request. The observed job start latency is already 8–37 s
  with 5 jobs; more concurrent Windows jobs may increase that latency, which the
  projection does not model.
- **Instrumentation:** sharding must run **uninstrumented** (as CI does today). The
  performance harness refuses a second concurrent instrumented run in one process,
  and is not used by CI.

## 7. Implementation roadmap

The full roadmap, with safeguards and review gates, is preserved in
[the improvement plan](ci-performance-improvement-plan-20261129.md). In brief:

| Phase | Assignment | Content | Evidence-backed effect |
| --- | --- | --- | --- |
| 0 | — | This baseline | — |
| 1a | CI-OPT-002 | Concurrency keyed by event; selection manifest with fail-closed aggregation; site-only REUSE through a required context; nightly full matrix; manual full override | elapsed on superseded PRs; closes the site-only licensing gap |
| 1a | CI-OPT-002b | Consolidate the OS-independent invariant checks into one job | 2.8 duplicated runner min/PR measured; ~1.5–2 net, projected |
| 1b | CI-OPT-003 | Documentation-aware tiers A/B with T1/T2 format selection | −73% projected Windows job for format changes; −87% for prose |
| 1b | CI-OPT-004 | Supervisor isolation for isolated format changes | the T2 row of §5.2; boundary re-verified at the implementation base |
| 2 | CI-OPT-005 | Duration-balanced Windows shards | 832 → 467 s (k=2) or 285 s (k=4) projected critical path, at +3.4–10.2 runner min/PR |
| 3 | — | Route-scoped browser qualification | **unquantified** until a reduction in route × engine × profile work is identified |
| 4 | CI-OPT-006 | Python 3.13 primary, 3.14 lighter for routine changes | −16.7 runner min/PR; elapsed −0 to 29 s in two of four runs |
| 5 | CI-OPT-007 | Caching; PR/post-merge duplicate removal | ~2–3 min/PR projected; the publication symptom is diagnosed separately |
| 6 | — | Extend routing to further subsystems | only after boundaries are demonstrated |

## 8. Before/after benchmarking protocol

For each implementation campaign, using the existing harness and no new paid
services:

1. **Pin revisions.** Record the implementation base SHA and bind each of the five
   cases to the exact revisions or path set below. `base` is the merge commit's first
   parent, so `git diff --name-only <base> <head>` reproduces each path set.

   | Case | Historical binding | Exact inputs |
   | --- | --- | --- |
   | docs-only | PR #245, merge `db66227` | base `5ed1659`; 3 paths: `AGENTS.md`, `CONTRIBUTING.md`, `LICENSING.md` |
   | format-only (T1/T2) | PR #254, merge `3dded51`, format subset | base `c629057`; `src/deskmate_formats/print_companion.py`, `tests/portable/test_print_companion.py` (+ sidecar), the three `tests/fixtures/application-generated/print-companion/` files (+ sidecars) and `tests/fixtures/application-generated/manifest.json` — 10 of the PR's 27 paths; the other 17 (docs, website, tools) belong to the mixed case |
   | Supervisor | path set; no historical single-purpose PR | `src/deskmate_formats/supervisor/**` plus `tests/portable/test_supervisor_*.py`; the expected selection is the full matrix |
   | mixed | PR #255, merge `5ebf9db` | base `3dded51`; all 27 paths, including `src/deskmate_formats/text.py`, `src/deskmate_formats/preservation/graphic_docs.py`, `tests/portable/test_text_native.py`, `tests/portable/test_preservation.py`, `website/reference-images.json` and the FR-04 images |
   | packaging | path set; no historical single-purpose PR | `pyproject.toml`, `MANIFEST.in`; the expected selection is the full matrix on both interpreters |

   *Correction:* the earlier revision pointed at “the historical PRs named in §5.1”,
   which gave example paths but no revisions; the table is now the binding.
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
| 1 | Cancel superseded PR runs | Direct (no `concurrency` in `ci.yml`; qualification's group covers every event and needs narrowing) | Trivial | Very low |
| 2 | Documentation-aware routing (A/B, C unchanged) | 83% of wall in Supervisor; docs consumers listable | Medium | Low–medium |
| 3 | Supervisor isolation for format changes | Import boundary measured; 239.9 s remainder | Medium | Medium |
| 4 | Python matrix tiering | 3.14 is last in two of four runs by 15–29 s; 16.7 runner min/PR | Low | Low (policy-sensitive) |
| 5 | OS-independent audit consolidation | 2.8 min/PR duplicated | Low | Low |
| 6 | Windows sharding | Module costs measured | Medium–high | Medium (runner/name risk) |
| 7 | Browser-qualification route scoping | 223 s measured qualifying; **no reduction identified yet** | Medium | Medium (visual coverage) |
| 8 | Dependency/browser caching | Not measured here | Low | Low |
| 9 | Production Git-call batching (`task_git.py`) | 66.5% of wall attributable to Git | High | High — separate campaign |

## 9. Outstanding measurement requirements and limitations

- **Hosted-to-local scale is an assumption, and its calibration is an identity.** The
  Windows test step is 646–851 s hosted (mean 730.1 s) against ~1,400 s local
  *traced*; the 0.522 factor and the 102.0 s fixed cost are calibrated on the all-leg
  mean job, so they reproduce its 832.1 s by construction (§5.2). Against the
  interpreter splits the model is optimistic by 15.4 s for 3.13 and pessimistic by
  15.1 s for 3.14. It also mixes three unquantified effects — tracing overhead,
  runner speed, VM contention — and must be replaced by measurement after the first
  implementation.
- **Tracing overhead is still unquantified** (PR #251 §8); a matched uninstrumented
  full-suite control is required before any suite-wide local speedup is claimed.
- **Local evidence is Windows-only**, one host, CPython 3.13.17, six vCPUs. POSIX
  local behaviour is unmeasured.
- **Billed minutes are unavailable.** `/timing` returned `total_ms: 0` for every job;
  the evidence records that value in its own field and sets `billed_minutes` to
  `null`. Only aggregate runner execution minutes are reported.
- **Step durations do not reconcile exactly with job durations** (2.7 s on Windows,
  3.4 s on Ubuntu per leg), so §2.3 reports both the sum of the step means and the
  job-level remainder the projection actually uses.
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
- **Review corrections are marked in place**, and §12 is their full disposition
  list. Nothing in this revision was re-measured; every changed number is a
  recomputation from the observations the first revision published.

## 10. Recommended implementation assignments

**CI-OPT-002 — scheduling, and a manifest that explains every selection.**

Scope, deliberately small, separately reviewable, and with **no routing change**:

1. Add `concurrency` to `ci.yml`: group by workflow **and** PR number with
   `cancel-in-progress: true` for `pull_request`, and a **per-run** group
   (`github.run_id`) with `cancel-in-progress: false` for `push`, `schedule` and
   `workflow_dispatch`. Narrow `reference-qualification.yml` the same way, so its
   `push` runs can be neither cancelled nor replaced in the queue (§5.4).
2. Emit a machine-readable selection manifest. Each required context keeps its exact
   name and **fails** when the manifest is missing, empty, unparsable or names an
   absent module.
3. On a site-only diff, replace the message the preview does not support with what
   `reference-preview` actually runs, and **report REUSE through one of the four
   required contexts** so that a site-only change cannot merge without licence
   declarations (§2.6). The job layout is the implementer's choice; the requirement
   is that a REUSE failure fails a required context. Adding the lint to
   `reference-preview.yml` alone does not satisfy it.
4. Add a nightly scheduled full matrix and a manual `workflow_dispatch` full
   override, without altering any pull-request job name.

**Explicitly out of scope for CI-OPT-002:** consolidating the OS-independent
invariant checks. That moves to **CI-OPT-002b** (Phase 1a of the plan) and is
reviewed on its own with a measured before/after, because it changes which job runs
which check and its net saving is only projected.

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
- Static inventory: `def test_` counting of `def test_` methods at `cddb7ef`,
  `5ebf9db` and `08dafa2`, and an AST import scan at the same three revisions for
  the Supervisor import boundary.
- Reconciliation: `origin/main` was merged at `08dafa26` (PR #257). §3.2 records the
  inventory at that revision; no hosted or local measurement was re-taken, and the
  observations stay pinned to the revisions that produced them.
- Derivation: every derived number is computed from the published observations by a
  single script (`recompute.py`, retained privately with the raw evidence). Its
  outputs are the `derivation` blocks in the evidence JSON — formula, inputs and
  observation window — so the report and the machine-readable file can be checked
  against the same arithmetic rather than drifting independently.
- Observation windows: hosted timings were observed on 2026-11-29 between 17:04 and
  18:26 UTC (the six assigned runs) plus 46298739353 for the CodeQL figures; local
  timings are PR #251's three projections at `cddb7ef`; the review round and this
  revision are 2026-11-30 UTC.

Limitations of publication: this report contains no private paths, credentials,
raw logs or third-party material. The sanitized evidence JSON carries only
durations, counts, verdicts and public revisions.

## 12. Review dispositions

Twenty-six review threads were raised against the first pushed head `d4c0d96` (two
Codex threads and twenty-four CodeRabbit threads). Every one is answered below and
resolved on the pull request; “corrected” means this revision changes the text or
evidence, and “no change” means the finding did not reproduce against the
observations.

| # | Review point | Disposition |
| --- | --- | --- |
| 1 | Critical path must use completion instants, not durations | **Corrected** §2.2: start → end offsets; 3.13 last in two runs, 3.14 in two, elapsed − last end = 0–1 s. |
| 2 | `subsystem_shares_iteration_1` mixed means with the iteration-1 denominator | **Corrected**: iteration-1 array and mean array are separate, each with its own denominator and a 100.00% column. |
| 3 | Completion receipt reports 0 portable tests although 34 ran | **Corrected**: `portable_tests_executed` = 34, unit `tests`. |
| 4 | Startup receipt says “two merges” but lists three PRs | **Corrected**: three merges (#251, #254, #255); planning revision kept separate. |
| 5 | `billed_minutes: 0` encodes unavailable data as zero | **Corrected**: `billed_minutes: null`, with the API's `total_ms: 0` in its own field. |
| 6 | Skipped jobs subtracted from runner minutes (run 46290625157) | **Corrected**: skipped jobs excluded, total 4.67 min, records kept. |
| 7 | Build-step means should be 24.5 s and 7.1 s | **No change**: the eight observations are 28/23/22/23/25/29/21/22 (mean 24.1 s) and 9/6/6/9/7/9/8/6 (mean 7.5 s); the report and evidence agree with the observations. |
| 8 | Subsystem totals and shares use one observation window | **Corrected**, as #2. |
| 9 | Supervisor importer counts disagree between report and evidence | **Corrected**: 28 of 150 at `5ebf9db` (26 by name + 2), predicate and revision stated in both artifacts. |
| 10 | Critical path and Phase 4 justification | **Corrected**: §2.5 and plan Phase 4 say 3.14 sets the path in two runs; tiering is argued from runner minutes. |
| 11 | `audit_repository.py` is not duplicated by `reference-publish` | **Corrected** §2.4: duplicates are the page-map check, `npm test`, the build and the link audit. |
| 12 | Artifact-service cause attributed without evidence | **Corrected**: symptom recorded; guard passed, cause not established, index-check difference noted. |
| 13 | CodeQL cost reported in runner minutes instead of seconds | **Corrected**: 322 runner seconds (5.4 runner minutes) on run 46298739353, longest job 143 s. |
| 14 | Environmental skips said to execute when tracing is off | **Corrected**: the 45 depend on platform, privileges or extras and are skipped in ordinary discovery too. |
| 15 | Subsystem module counts sum to 168, not 149 | **Corrected** §4.1: module-level partition, totals 149 modules, 2 080 tests, 100.00%. |
| 16 | CPU time inferred from wall time for `test_pointer` | **Corrected with measurement**: parent CPU is recorded at 33.03 s against 32.99 s wall, so it is CPU-bound in this sample; the cause of the 33 s remains unresolved. |
| 17 | Git-call remainder wrong (1 704 calls, 15.27%) | **Corrected**: 503 calls, 4.51%; the eleven named rows sum to 10 657 of 11 160. |
| 18 | Missing required checks “silently” disable enforcement | **Corrected** §1 and §5.5: the contexts are unreported and the merge blocks. |
| 19 | Supervisor/rest projection uses the wrong model inputs | **Corrected** §6.2: 707 s + 227 s, critical path 707 s; aggregate equals balanced k=2. |
| 20 | A single-process pass is not proof of shard isolation | **Corrected** §6.3: serial pass stated as observed only; disjoint-shard run and cross-module-state check required. |
| 21 | Route-scoped qualification speedup has no identified work reduction | **Corrected** §7 Phase 3 and the plan: the current selection is already route-scoped, so the speedup is **unquantified** until a reduction is identified. |
| 22 | Benchmark cases not bound to revisions or paths | **Corrected** §8: five cases bound to merge commits, first parents and exact path sets. |
| 23 | 847.5 s (3.13 mean) used as the all-leg baseline | **Corrected** §5.2 and §6.2: all-leg 832 s for comparisons; 847.5 s labelled as the 3.13 leg and reconciled to the model's ±15 s. |
| 24 | `cancel-in-progress: false` does not protect a pending run | **Corrected** §5.4 and §10: PR-keyed group with cancellation, per-run group for non-PR events, same rule for `reference-qualification.yml`. |
| 25 | CI-OPT-002 scope conflicts with invariant-check consolidation | **Corrected** §10 and plan: consolidation is **CI-OPT-002b**, separately reviewed; removed from CI-OPT-002. |
| 26 | A site-only REUSE failure would not block a merge | **Corrected** §2.6 and §10: REUSE must be reported by one of the four required contexts and fail it; `reference-preview` alone cannot satisfy it. |
