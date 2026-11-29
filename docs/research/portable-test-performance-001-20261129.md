# Portable test performance and reliability 001

**Status:** bounded campaign complete. Three measurement-facility defects
corrected with regressions; the two reported stall classes investigated; the
Windows process-tree child lifetime established; a ranked bottleneck inventory
from focused measurements; no production Supervisor change; no quiet-host
full-suite baseline (not achievable without displacing concurrent campaigns).
**Date:** 2026-11-29
**Base revision:** `def3987098621330e7dfda516a4deba79a10b555` (`origin/main`)
**Branch:** `freebuff/portable-test-performance-001`
**Harness:** [`portable-test-performance-harness.md`](portable-test-performance-harness.md)
**Prior record:** [Windows portable-suite performance under concurrent load](windows-test-performance-20261126.md),
[convergence baseline 001](convergence-baseline-001-20261127.md),
[quiet-host qualification plan](quiet-baseline-qualification-plan-20261127.md)
**Private evidence:** retained outside Git (see §11)

The earlier characterisation is preserved as recorded. Nothing in this document
reinterprets it as an optimization-qualified baseline, and no absolute duration
here is a constant: every figure is an observation under the conditions stated
with it.

## 1. What this campaign asked and what it did not do

The operator elevated test-suite cost and reliability to infrastructure priority
after several campaigns reported failures, stalls or incomplete local
qualification. The work was scoped to:

1. find out which tests or setup stages actually stall, and whether the reported
   stalls were slowness or deadlock;
2. qualify the measurement facility itself against the gaps in issue #214;
3. establish the Windows child lifetime behind issue #215;
4. identify the largest avoidable contributors to the measured subprocess count;
5. make a few independently measurable, low-risk changes;
6. recommend a tiered local verification workflow.

**Not done, deliberately:** no full portable-suite comparison, no whole-suite
benchmarking while other campaigns were active, no emulator or guest work, no
production `supervisor/task_git.py` change, no test parallelisation, no timeout
increase, no removal of a fault-injection test, no hosted-CI polling. §9 lists
the consequences.

## 2. Isolation and conditions

| Item | Value |
| --- | --- |
| Worktree | `C:\DeskMateLab\sources\deskmate-formats-perf-001` (sibling checkout, not a nested worktree) |
| Branch | `freebuff/portable-test-performance-001`, created from `origin/main` `def3987…` |
| Python | campaign-owned venv provisioned from the shared read-only tools environment (`deskmate_formats.campaign_env provision`), CPython 3.13.17, source-bound editable install |
| Preflight | `qualified` at campaign start (parent interpreter, prefix, executable digest, checkout root, environment record all `pass`) |
| Private evidence | `C:\DeskMateLab\private-evidence\portable-test-performance-001` |
| Host | Windows 10 Pro 10.0.19045, 6 vCPU, 8 GiB RAM, shared laboratory VM |
| Concurrency | other campaigns active throughout; measured host CPU 39–55 % mean, maxima 67–87 % |

`package.matches_source` was `true` and — after the correction in §5.2 —
`package.source_first` was `true` with `source_index: 1` in every run of this
campaign. The one exception is the *before* arm of §5.1, which by definition ran
unmodified code.

**Child-process identity caveat.** Tests that launch `python -I -m
deskmate_formats…` still execute whatever that interpreter has installed. This
campaign used a campaign-owned venv, so those children resolve the campaign's
own source-bound installation rather than a shared wheel; issue #207 tracks
production adoption. No child's origin was asserted from a report.

**Incident, recorded rather than omitted.** The first edits of this campaign were
applied through tooling that resolves relative paths against the *primary*
checkout rather than the campaign worktree. Five files were touched there and
reverted immediately: `git status` in the primary checkout was clean before and
clean after, no other campaign's branch, index or file was altered, and the patch
was transferred to the campaign worktree before any test ran. Every later edit
used absolute paths inside the campaign worktree. Net change outside the
campaign: none.

## 3. The reported stalls

### 3.1 Application Discovery 002 — "stalled in the Windows virtual-environment cases"

PR #238 reported that the full portable suite "was started but did not complete on
this machine; it stalled in the Windows virtual-environment cases". That is a
pointer to a module, not a diagnosis, and it is the only description available:
no test name, no duration and no log survived the campaign.

The module it names is `tests/portable/test_campaign_env.py` (88 tests). Measured
here with the harness under a 53.2 % mean / 87.5 % max host CPU window:

| Quantity | Value |
| --- | --- |
| Discovered / recorded | 88 / 88, no suite-level errors |
| Outcome | 81 success, 7 skipped, 0 failures |
| Suite wall | **76.6 s** |
| Parent-process CPU | 11.3 s (ratio 0.148) |
| Records holding 80 % of wall | 37 of 88 (42 %) |
| Slowest record | 3.6 s |

So the stage exists and is expensive, but it is not a deadlock: it completed every
test. Each `venv.EnvBuilder(...).create()` emits

```
Unable to symlink '…\Python313\python.exe' to '…\Scripts\python.exe'
Retrying with copies
```

once per environment, because this account cannot create symbolic links; the
retry copies the interpreter instead. That copy is the per-environment fixed
cost that dominates the module, and it is a property of the host's privilege
set, not of the code under test. The measured run logged **eleven** such
fallbacks, matching the eleven `make_environment` call sites in the module; the
symlinked-environment tests skip or take the copy path when the privilege is
absent.

**Verdict:** not reproduced as a stall. The most likely explanation consistent
with this measurement is a *long* run under heavier load that looked stalled, but
that is a hypothesis, not a finding: no observation of the original run exists.
What can be said is that the module is the most likely candidate for a suite that
"hangs in the virtual-environment cases", and that its cost is fixed per
environment rather than per test.

Two consequences follow, and both are implemented or recommended rather than
assumed:

- a blocked suite could not previously name the test it was in. `--progress-file`
  (§7) now writes the currently running test, so a future stall is a test name
  rather than a row of dots;
- the module's cost is in environment *construction*, so it is the obvious
  candidate for a prepared-template fixture — the same change that already
  removed six Git spawns per `TaskRepo`. It was not implemented here because the
  module's tests deliberately vary interpreter, symlink mode and prefix, and a
  template copy would have to preserve those distinctions exactly (see §10).

### 3.2 FR-06 Worksheet — 1776 tests, one failure

PR #239 reported 1776 portable tests with one failure,
`test_supervisor_driver` owner-termination, which also failed on a clean
`git archive` snapshot of its base commit. That is consistent with the
observation already recorded in the 2026-11-26 study: the failure was a test
synchronisation race in the observation loop (process exit treated as a stop
condition), corrected on PR #191 and merged. Nothing here re-litigates it.

### 3.3 The Windows observation-deadline failures (#147, #221)

Issues #147 and #221 record Windows-only `'blocked' != 'completed'` outcomes at
short observation deadlines (`0.3 s`, `1 s`). This campaign did **not** reproduce
them: they require the hosted Windows legs or a live provider path, and neither
was authorized for this campaign. What it can contribute is the cost the budget
must cover — a child interpreter importing the supervisor protocol costs
259 ms at 56 % host CPU and up to 500 ms under heavier load, before process
creation, identity query and the JSON round trips — which is unchanged from the
earlier study. A hang guard remains the right remedy, not a hidden deadline
increase, and the diagnosis still needs a hosted or live observation.

## 4. Issue #215 — the child lifetime behind the process-tree failure

`test_supervisor_process_tree.ProcessTreeTests.test_an_owner_that_exited_still_reports_a_living_descendant`
asserts that after the owner is terminated the tree still reports
`descendants == "alive"`. On this host it reports `unknown` with
`scope-loses-orphans`, which the documented contract makes correct for a Windows
parent chain.

#215 asked four questions and forbade deciding any of them from the assertion
alone. Three bounded passes answer them; the raw records are private evidence
(`child-lifetime-observations*.jsonl`).

### 4.1 The fixture's topology depends on the interpreter

Same fixture code, two interpreters, one run each:

| Case | Chain found before the owner exits | After owner termination |
| --- | --- | --- |
| campaign venv (`…\venv\Scripts\python.exe`) | owner `9132` → `8608` → `888` → `11040` (3 members) | `8608` `not-found`; `888` and `11040` **alive** for ≥ 1.0 s; chain walk from the owner finds **0** members |
| system Python (`…\Python313\python.exe`) | owner `9652` → `8104` (1 member) | `8104` **alive** for ≥ 1.0 s; chain walk finds **1** member; `descendants: alive` |

### 4.2 What that establishes

1. **Lifetime.** Members outlive the owner: two descendants were still `alive`
   0.0, 0.1, 0.5 and 1.0 s after the owner was terminated, and in the venv case a
   live grandchild persisted until the experiment killed it.
2. **Identity.** Every member carries its own creation stamp
   (`win-1dd7fba0…`); the claim's stamp is the owner's, so the members are
   distinguishable instances and not reused numbers.
3. **Parent relationship.** In the venv case there **is** an intermediate: `888`'s
   recorded parent is `8608`, and `8608` exits when the owner does. That
   intermediate is exactly what the contract describes as the loss case, and it
   contradicts #215's earlier reading that the fixture creates only a direct
   child.
4. **Enumeration visibility.** Toolhelp32 enumeration is `complete` in every
   phase; the loss is not an enumeration failure but a *scope* failure. The live
   processes are enumerable; they are no longer reachable from the owner's
   chain.

The three-member chain is the campaign venv's interpreter launcher: a venv
created with copies (this account cannot symlink) runs `python.exe` as a
launcher that starts the base interpreter as its own child, so each python spawn
becomes two processes.

### 4.3 Decision recorded, implementation untouched

The library's `unknown` is correct for the topology the fixture actually produces
on a campaign-owned interpreter, and `alive` is correct for the topology the
system interpreter produces. The test therefore depends on interpreter topology
it does not control, and the defect is in the fixture, not in the conservative
contract. **No assertion, implementation or documentation was changed here**:
#215 asks for the evidence on which that decision rests, and a fixture correction
that makes the topology explicit is a separate, reviewable change (recommended in
§10). Weakening the assertion to accept `unknown` would erase the only test that
distinguishes a durable scope from a lossy one.

## 5. Qualifying the measurement facility (#214)

### 5.1 Nested instrumentation — before and after

The harness patches `subprocess` and `unittest` process-wide and refuses a second
claim. Its own tests start instrumented runs, so an instrumented suite reported
them as failures. Measured on unmodified code and on this branch, same module,
same window:

| Quantity | Before (`32410d7`, perf/test files identical to `def3987`) | After |
| --- | --- | --- |
| Discovered / recorded | 84 / 76 | **91 / 91** |
| Test errors | 5 (`RuntimeError: an instrumented run is already active…`) | **0** |
| Suite-level errors | 1 (`setUpClass (test_perf_harness.ReportTests)`) | **0** |
| Tests with no record | 7 | **0** |
| Outcome | exit 1, `FAILED (errors=6, skipped=1)` | exit 0, `OK (skipped=16)` |
| `successful` | false | **true** |

The correction does not weaken the guard. The guard still refuses a nested claim;
the tests that cannot run inside an instrumented suite now say so with
`unittest.skipIf`/`SkipTest` semantics through a new read-only predicate,
`runner.instrumentation_active()`. Skips produce records, so discovery and
execution reconcile, and the ordinary hosted checks — which run uninstrumented —
execute every one of them. The reason string is carried in each record's message.

`ReportTests` was restructured so its shared fixture is built lazily on first use
rather than in `setUpClass`: a class-level skip would have lost eight tests
without records, which reads as "discovered but never executed" and raises an
integrity finding for an otherwise clean instrumented run.

### 5.2 `source_first` — a gate that could not be satisfied

Issue #214 finding 2: `package.source_first` was `false` in every run of the
convergence baseline, because `perf/cli.py` inserts the discovery directory
(`tests/portable`) at `sys.path[0]` before package identity is read. That
directory contains no package, so the named checkout *was* the imported one; the
gate measured position rather than resolution.

The correction keeps the index as evidence and changes the verdict to the
question the gate meant to ask: nothing earlier on `sys.path` could supply an
importable `deskmate_formats`.

| Run | `matches_source` | `source_on_path` | `source_index` | `source_first` |
| --- | --- | --- | --- | --- |
| Baseline (recorded in #214) | true | true | not recorded | **false** |
| Before arm (§5.1) | true | true | not recorded (field absent) | **false** |
| After arm (§5.1) | true | true | **1** | **true** |

`source_index` is recorded explicitly so this is auditable rather than a silently
redefined gate; a competing package directory earlier on the path still makes it
`false`, and there is a regression test for that.

**Two meanings, both recorded.** The historical gate asked whether the source was
at `sys.path[0]`; this one asks whether anything ahead of it could supply the
package. Reports therefore carry `package.source_first_semantics`, whose value is
`import-resolution` for reports written by this code. **Reports written before the
field existed keep their positional meaning and are not reinterpreted**: a `false`
in the convergence baseline still means "not at index zero", and nothing in this
document reads it as an import failure. The field is what makes the two eras
distinguishable.

**The resolution is conservative in both directions.** A verifying earlier entry
is only "provably harmless" when its contents were actually inspected:

| Earlier entry holds | `source_shadowing` category | Verdict |
| --- | --- | --- |
| `deskmate_formats/__init__.py` (or `.pyc`) | `package-directory` | not first |
| `deskmate_formats.py` | `module-file` | not first |
| `deskmate_formats.pyd`/`.so`/`.dylib`/`.pyc` | `extension-module` | not first |
| a zip/egg containing the package or module at its root | `archive-member` | not first |
| anything the harness could not read | `uninspectable` | not first |
| `deskmate_formats/` with no `__init__` (a namespace portion) | — | harmless: a regular package later on the path still wins |
| a plain file, or a path that does not exist | — | harmless: the import system skips it |
| the source is not on the path at all | `source-not-on-path` | not first |

Each verdict is recorded as a position and a category, never a pathname, so the
reason survives the public projection. Six regressions cover the module file, the
extension module, a populated and an empty archive, an uninspectable entry, a
namespace portion and a plain file. The earlier implementation checked only
`deskmate_formats/__init__.py`, which would have called a shadowing `deskmate_formats.py`
or an importable zip harmless — the review's first finding.

### 5.3 Instrumentation overhead — measured, not assumed

Two additions make the overhead statable instead of argued:

- **Hook bookkeeping.** The tracer now accumulates the wall time its own recording
  costs (two clock reads plus the event append, per event). It is a *lower bound*:
  the wrapper call and event retention cost more than the clock reads that measure
  them, and the report says so in `meta.instrumentation.overhead_boundary`.
  Measured: 792 events → **0.049 s** total, ≈ 62 µs per event, 0.14 % of a 36 s
  focused run.
- **A matched uninstrumented control.** Same revision, same module, same
  interpreter, same window, three iterations per arm:

| Arm | Iteration wall (s) | Total (s) | Events recorded | Git calls | Setup (s) | Host CPU mean / max |
| --- | --- | --- | --- | --- | --- | --- |
| Traced (`--trace-processes --trace-git-commands`) | 12.344 / 11.360 / 12.377 | 36.081 | 792 | 396 | 1.318 | 45.3 % / 67.2 % |
| Untraced control | 12.643 / 12.007 / 12.007 | 36.657 | 0 (not observed) | 0 | 1.195 | 46.8 % / 67.7 % |

The traced arm is 0.6 s *faster* overall and 0.34 s slower per iteration; the sign
flips between aggregates and the two arms differ by 1.4 points of mean host CPU.
The honest reading is that **tracing overhead is below this measurement's
resolution on this workload** (roughly ≤ 3 % of wall, unquantified in sign), and
that the load-independent quantities — 396 Git calls in 15 records, and the
0.049 s bookkeeping — are the ones to compare across arms. `compare` correctly
refuses to qualify the pair as comparable because the instrumentation dimension
differs; that is the intended verdict, and the numbers above are reported as an
observation of overhead, not as a speedup.

**The event counts are now separated.** 792 was the total of two different
event kinds: `subprocess.run` produces one *call* event **and** one *spawn*
event, so a field named `spawns_observed` overstated process launches by the
number of `run` calls. The report now carries `spawn_events_observed`,
`run_events_observed` and `events_observed` (their sum), and the review's point
holds unchanged: the 0.049 s is bookkeeping over both kinds, not over 792
process launches.

**Unmeasured stays unknown.** Merging iterations previously turned an untraced
iteration's absent bookkeeping into `0.0`. A merge now reports `null` when no
iteration measured it, and otherwise the sum of what was measured beside
`hook_bookkeeping_unknown_iterations`. The same rule applies to
`diagnostics.progress_overhead_seconds`.

### 5.4 Per-iteration host sampling

Unchanged in mechanism: `--sample-tests` records a host sample per record, and
without it `meta.instrumentation.per_test_host_sample` is `false`. That field now
states the condition explicitly, so #214 finding 3 can be decided by reading a
report instead of inferring from `host: null`. All runs here used
`--sample-interval 2` and no `--sample-tests`; per-record host bands remain
unrecorded, and nothing in this document depends on them.

## 6. The Git subprocess bottleneck

396 Git calls were traced across 15 records of `test_supervisor_task_git`
(5 tests × 3 iterations) at `def3987…`. Ranked:

| Subcommand | Calls | Share | Side |
| --- | --- | --- | --- |
| `cat-file` | 81 | 20.5 % | production read path |
| `config` | 74 | 18.7 % | production read path (`_check_repository`) |
| `symbolic-ref` | 36 | 9.1 % | production tip check |
| `show-ref` | 30 | 7.6 % | production tip check |
| `hash-object` | 30 | 7.6 % | test fixture write |
| `update-index` | 30 | 7.6 % | test fixture write |
| `rev-parse` | 28 | 7.1 % | test fixture (`TaskRepo.commit()` re-reads `HEAD`) |
| `commit` | 28 | 7.1 % | test fixture write |
| `ls-tree` | 24 | 6.1 % | production blob read |
| `merge-base` | 24 | 6.1 % | production ancestry check |
| `update-ref` | 6 | 1.5 % | test fixture |
| `branch` | 3 | 0.8 % | harness identity |
| `init`, `remote` | 1 each | 0.5 % | template build, once per process |

Split by ownership: **production read path 269 calls (67.9 %)**; **test-fixture
writes and identity 118 (29.8 %)**; harness identity 9 (2.3 %).

Normalised per record: ≈ 5.4 `cat-file`, ≈ 4.9 `config`, ≈ 2.4 `symbolic-ref`,
≈ 2.0 `show-ref`, ≈ 1.6 `merge-base`. Reading `supervisor/task_git.py`
against those counts identifies the shape without a change:

- `_check_repository()` issues two `config` queries and is called from
  `verify()`, `discover()` and `verify_implementation()` — and therefore also
  before each instruction-document read in tests that call both;
- `_require_tip()` issues `symbolic-ref` **and** `show-ref`, and `discover()`
  deliberately calls it twice (before and after reading bytes) plus once in
  `instruction_documents()`; that repetition is the TOCTOU guard, not waste;
- each `_blob()` is `ls-tree` + `cat-file -s` + `cat-file blob`: three processes
  for one document, two of which (`-s` and the content read) can be a single
  `cat-file --batch` there is no reason to keep apart.

**Reconciling 81 with "approximately 105".** The earlier draft claimed ≈ 105
candidate `cat-file` calls while the same table measured 81, and the two cannot
both be right. **The ≈ 105 figure is withdrawn.** It appears to have multiplied
the 24 `ls-tree` calls by a per-record factor without checking the trace, and it
is replaced by the derivation below, which starts from the observed counts and
separates what was measured from what is only arithmetic.

| Quantity | Value | Status |
| --- | --- | --- |
| Git calls in the traced arm (3 iterations, 15 records) | 396 | **observed** |
| `cat-file` calls there | 81 | **observed** |
| `merge-base` calls (one per ancestry check) | 24 | **observed** |
| `ls-tree` calls (one per blob attempt) | 24 | **observed** |
| `cat-file` accounted for by ancestry (2 `-t` per check) | 48 | derived |
| blob attempts that reach `cat-file` | ≈ 16 | derived |
| `cat-file` accounted for by blob reads (2 per read) | ≈ 32 | derived |
| eligible batching pairs (one per blob read) | ≈ 16 | derived |
| candidate process eliminations | ≈ 16 (≈ 4 % of 396) | predicted |
| saving actually measured for batching | none — not implemented | **observed** |

*How ≈ 16 is derived.* `require_descendant` issues two `cat-file -t` calls and
one `merge-base`; its 24 `merge-base` calls therefore account for 48 of the 81.
Each `_blob` issues one `ls-tree`, then `cat-file -s` and `cat-file blob`; 24
`ls-tree` calls mean 24 blob attempts, of which ≈ 16 reach the two `cat-file`
calls (the remainder are refusal cases that stop at the tree-entry check before
any `cat-file`, and one `cat-file` call comes from test code invoking Git
directly). That leaves ≈ 32 calls from blob reads, and each blob read contributes
exactly one removable pair — the size query and the content read can be answered
by a single bounded `cat-file --batch`. Hence ≈ 16 eligible pairs, not 105 and not
27: the *observed* count is 81, the *eligible* count is ≈ 16, and only the latter
bounds any predicted elimination.

**Ranked inventory of avoidable cost**, ordered by eligible eliminations rather
than by raw call count. 1. `_check_repository()` re-verified per call site instead
of once per source binding where the binding has not changed (≈ 74 `config`
calls, the largest eligible group). 2. Bounded blob-read batching in `task_git.py`
(≈ 16 pairs). 3. Fixture `TaskRepo.commit()` re-reading `HEAD` with a second
`rev-parse` (24 of the 28). 4. Per-environment construction in `test_campaign_env`
(§3.1). 5. Repeated `git config` in harness identity queries (9 of 396 here,
negligible in the suite). Items 1 and 2 are **production** Supervisor changes;
this campaign did not make them, because the file belongs to another campaign's
area, the semantics of the tip and repository checks are safety-critical, and the
operator's priority list puts test-fixture efficiency first. Item 2 is scoped as
arm B of the separate optimisation-arms plan
(`portable-test-performance-optimization-arms-20261129.md`). Items 3–5 are
measured but not implemented for
the same reason: the fixture is already template-backed, and the remaining fixture
cost is the commit sequence each test genuinely performs.

**What the measurement does not say.** A `cat-file` batch is one process doing
more work, not a free call; ≈ 16 pairs is an arithmetic count of *candidacy*, not
a predicted saving. Only a measured pair can price it, and the earlier study's
~99 ms per call is a per-call observation on a contended host, not a constant
that transfers to a batch. No batching was implemented or measured in this PR.

## 7. Implemented changes

All in test/measurement infrastructure; no production module changed.

| File | Change | Why |
| --- | --- | --- |
| `src/deskmate_formats/perf/runner.py` | `instrumentation_active()` predicate; `_ProgressWriter` with lifecycle states; `_import_shadowing()`/`_path_entry_shadow()` and `source_index`, `source_first_semantics`, `source_shadowing`; split event counters; `diagnostics` block; `run_suite(progress=…)` | #214 findings 1, 2, 4; stall diagnosis; review corrections 1–3 |
| `src/deskmate_formats/perf/cli.py` | `--progress-file`; merged iterations preserve unknown bookkeeping and progress overhead, sum split counters, merge `diagnostics` | same |
| `src/deskmate_formats/perf/report.py` | summary carries `instrumentation` and `diagnostics`; progress diagnostics enter the comparison fingerprint and the instrumentation dimension (unknown when one side is unrecorded); Markdown states the overhead boundary, the event split and the progress cost | readable, not hidden; review corrections 2 and 3 |
| `src/deskmate_formats/perf/sanitize.py` | publish `source_index`, `source_first_semantics`, `source_shadowing`, `instrumentation` and `diagnostics` in the projection | the new evidence survives projection |
| `tests/portable/test_perf_harness.py` | `self_measurement` / `self_measurement_class` skips; lazy report fixture; regressions for path-entry shadowing (module file, extension module, archive member, uninspectable entry, namespace portion), progress lifecycle states, progress overhead, split event counters, unknown-preserving merge and progress-aware comparison | #214 findings 1 and 2 plus the review's first three findings, with coverage |

The progress file is opt-in and diagnostic only: it is rewritten atomically per
test, contains a dotted test id and no path, stays under 512 bytes, never fails a
run when it cannot be written, and is not part of any per-test measurement.

**Where its cost lands.** The writes happen between tests, inside the suite's
wall clock (which includes fixture setup and teardown) but *before* each test's
own clock starts, so no individual test's duration absorbs them. That asymmetry is
why the harness now sums them into `diagnostics.progress_overhead_seconds` and
puts the number in the report: a comparison between a run that wrote a progress
file and one that did not is not a like-for-like comparison, and `compare` treats
the two as different instrumentation.

**Lifecycle.** The file states `running` while a test body executes,
`class-fixture` while `setUpClass` runs and `module-fixture` while module-level
fixtures run — a blocked class fixture would otherwise leave the file naming the
previous test. On a clean finish it is rewritten once more as `finished` with the
run's success flag and test count; an omission or a crash leaves the last started
state visible, which is the diagnostic question the file exists to answer.

## 8. Verification performed

| Check | Result |
| --- | --- |
| `test_perf_harness` uninstrumented (campaign venv) | 104 tests, `OK (skipped=1)`, exit 0, 60.5 s |
| `test_perf_harness` instrumented `--trace-processes` | 104 tests, `OK (skipped=18)`, **0 errors**, 104/104 records, exit 0, 39.1 s |
| Same module on unmodified code (§5.1 before arm) | 84 discovered, 76 recorded, 6 errors, exit 1 |
| `test_campaign_env` instrumented through the harness | 88/88 records, 81 success, 7 skipped, 0 errors, 76.6 s |
| Process-tree lifetime probes | 3 passes, two interpreters, records preserved privately |
| Matched traced/untraced control | 3 iterations per arm, both `OK`, `compare` → not comparable (instrumentation differs) |

Repository checks on the working tree that produced these numbers: `ruff check
src/deskmate_formats/perf tests/portable/test_perf_harness.py` — all checks
passed; `test_repository_audit` — 38 tests, `OK`; `reuse lint` — compliant, every
file carries copyright and licence information (count in the receipt).

The focused pair above was re-run after the last correction (the unknown-iteration
counters); wall time on this host moves by tens of percent between attempts
because other campaigns share it, so the durations are context, not comparisons.

Not run: the full portable suite, a quiet-host baseline, hosted CI,
`test_draw_writer` (Node parity) and the live-provider modules.

## 9. Recommended tiered local verification

The cost problem is not one number; it is that every iteration currently risks
paying full-suite cost. The tiers below use what exists, and each states what it
leaves unverified.

| Tier | Command | Cost class | What it proves | What it does **not** prove |
| --- | --- | --- | --- | --- |
| 0 — edit loop | `ruff check src tests/portable tools` + `python -m unittest <module>` | seconds | the touched module imports and its assertions hold | nothing about other modules or cross-module fixtures |
| 1 — focused measurement | `deskmate-test-perf run --profile focused --module <module> --trace-processes` | tens of seconds | per-test wall, CPU, spawns, Git mix for that module | other modules; no suite-wide claim |
| 2 — component handoff | `--profile supervisor`, `--profile observer`, or `python -m unittest discover -s tests/portable` | minutes | every module in the component, discovery reconciled | modules outside the component |
| 3 — integration | `--profile portable` (instrumented, recorded) | tens of minutes on this host | the whole portable suite with provenance | production code paths requiring a live provider or emulator |
| 4 — qualification | quiet-host, `--repeat 3`, per the quiet plan | tens of minutes, gate-bound | a baseline that can support an optimization claim | nothing more than it measures; the gate can refuse |

Rules that keep the tiers honest:

- a lower tier never stands in for a higher one in a handoff or a PR claim;
- the harness already reports discovered/executed/not-executed and every
  suite-level error, so a tier-2 report says what it did not run;
- **slow infrastructure tests should be named, not hidden**: `test_campaign_env`
  (per-environment construction), `test_supervisor_s2_live`,
  `test_supervisor_editing`, `test_supervisor_driver` (Git-heavy), and
  `test_draw_writer` (Node subprocess). They stay in the suite and in CI; a local
  loop may target them deliberately.
- hosted coverage is unchanged; nothing here selects tests for CI.

**Sharding assessment (not implemented).** Hosted CI already runs four legs (two
operating systems × two Pythons). Splitting each leg into two module shards would
roughly halve elapsed per-shard time but duplicate checkout, dependency install
and cache warm-up four times, and the Windows legs — which dominate wall time —
are dominated by process creation rather than by CPU. Recommendation: reduce the
Git call count first (§6); re-measure before adding shards, and do not
parallelise locally, where test isolation across modules has not been
demonstrated and process creation is the scarce resource.

## 10. Remaining issues and suggested next arms

1. **Process-tree fixture topology (#215).** Arm A1 of
   `portable-test-performance-optimization-arms-20261129.md`: assert on the
   topology the fixture actually creates per interpreter, or spawn the surviving
   member without a launcher. Do not relax the assertion to accept `unknown`.
2. **Batched `cat-file` in `task_git.py`.** Arm B of the same plan: one bounded
   process for size-and-content instead of two, with every identity, type, size,
   tip, ancestry and TOCTOU safeguard preserved and independent review required
   before adoption. The eligible candidacy is ≈ 16 pairs (§6), not the withdrawn
   ≈ 105 figure, and no saving has been measured.
3. **`_check_repository()` per binding.** Two `config` processes per call, ~4.9
   per record. A cached-but-revalidated binding is a design question for the
   Supervisor campaign, not a mechanical edit.
4. **Prepared template for `test_campaign_env`.** Mirror the `TaskRepo` template
   approach for environments that do not vary, keeping the symlink/copy and
   prefix distinctions the tests exist to prove.
5. **A quiet-host full-suite pair.** Still required before any suite-wide claim;
   this campaign deliberately did not run one.
6. **The Windows `'blocked' != 'completed'` outcomes (#147, #221).** Need a hosted
   or live observation with the actual outcome reason; the progress file and the
   instrumentation metadata now make the local report name the test and its
   bookkeeping cost.

## 11. Measurement-integrity closure (review corrections)

An independent review accepted the process-tree investigation, the focused
measurements, the stall diagnostics and the instrumentation improvements, and
raised six findings. Each is addressed below; the raw numbers in §5 and §6 are
unchanged, and where a figure was wrong it is retracted here rather than quietly
replaced.

| Finding | Disposition |
| --- | --- |
| 1. Source identity checked only `__init__.py` | `_provides_package` now resolves path entries by category (`package-directory`, `module-file`, `extension-module`, `archive-member`, `uninspectable`, `source-not-on-path`); a namespace portion and a plain file are correctly harmless; verdicts record position and category, never pathnames. `package.source_first_semantics: "import-resolution"` separates the new meaning from the historical positional one, and prior reports are left as they are. Six regressions. |
| 2. Progress writes inside the suite clock, no lifecycle, no comparison guard | Cost accumulated into `diagnostics.progress_overhead_seconds` and stated in the report and in Markdown; `compare` treats a change in progress diagnostics as different instrumentation and one-sided records as unknown while keeping two pre-diagnostics reports comparable (stated inference). States `running`, `module-fixture`, `class-fixture`, `finished` — the last with success flag and test count. Three regressions, including a fixture that reads the file from inside `setUpClass`. |
| 3. Unmeasured bookkeeping became zero; `spawns_observed` mixed event kinds | Merges preserve `null` plus `*_unknown_iterations`; counters are now `spawn_events_observed`, `run_events_observed` and `events_observed` (their sum). Two regressions. |
| 4. 81 observed versus ≈ 105 candidate `cat-file` calls | **≈ 105 withdrawn.** §6 now derives the figure from the observed counts: 81 observed, 48 from 24 ancestry checks, ≈ 16 blob reads, ≈ 16 eligible pairs (4 % of 396), predicted elimination only, measured saving none. Config re-verification (≈ 74 calls) is ranked first by eligible eliminations. |
| 5. Subsequent optimisation plan | Separate plan document with two independently reviewable arms: A (fixture topology, reusable environment preparation, redundant fixture Git calls, the owner-termination investigation) and B (bounded production blob reads with the full safeguard list and independent review). |
| 6. Verification | Focused harness module green in both arms (104 tests; `OK (skipped=1)` uninstrumented, `OK (skipped=18)` instrumented, 0 errors), plus `test_repository_audit`, `ruff` and `reuse lint`. No full-suite benchmark while native campaigns are active. |

**One regression the corrections introduced and fixed.** The first version of
the `_ProgressWriter` rewrite dropped `test_id` from the finished state, which
`test_progress_file_option_records_the_running_test` caught at exactly the point
it should — after the suite returns. The finished document keeps the outcome and
count; the test now asserts that boundary instead of reading the last started
test, which was the review's point.

## 12. Private evidence and publication

Retained outside Git under the private campaign directory: raw run JSON
(`harness-before`, `harness-after*`, `overhead-traced`, `overhead-untraced`,
`overhead-compare`, `campaign-env-probe`), the three child-lifetime observation
records and their stderr, the provisioning and preflight receipts, and the
investigation scripts. They contain checkout paths, interpreter paths and
temporary directories and are not published; `--public-out` projections are the
publishable form of a run report. Nothing here reproduces commercial software,
third-party material or personal data.
