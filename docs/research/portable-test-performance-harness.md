# Portable test performance qualification harness

**Status:** Implemented and qualified on Windows 10 (19045), 2026-11-26;
measurement-integrity corrected 2026-11-27
**Module:** `deskmate_formats.perf`
**Command:** `python -m deskmate_formats.perf …`, `deskmate-test-perf …` or
`python tools/test_performance.py …`
**Tests:** `tests/portable/test_perf_harness.py`

## 1. Why a dedicated harness

The portable suite runs on a shared research VM where several campaigns execute
concurrently. Under that load, a single wall-clock number for "the suite" is not
evidence: it cannot say which test was slow, whether the delay was computation
or waiting, or whether the host was saturated while it ran. The harness exists
to answer those questions reproducibly and to keep the answers comparable later.

Its second job is provenance. A measurement report is only usable if it says
*which* code, *which* interpreter and *what* conditions produced it, and if it
refuses a comparison when it cannot establish them. Sections 3, 6 and 9 exist
for that reason.

## 2. Tool selection

| Need | Chosen approach | Why the alternatives were not used |
| --- | --- | --- |
| Per-test wall and CPU | `unittest.TestResult` subclass plus `time.perf_counter` / `time.process_time` | `cProfile` records Python call time (a performance-counter timer in 3.13) and so is accurate for pure-Python work, but a test blocked in `subprocess.run` shows almost no call cost, and it offers no per-test attribution, spawn counting or host telemetry. |
| Setup/teardown split | Wrappers around `unittest.TestCase._callSetUp` / `_callTearDown` | Rewriting tests to time themselves would change them. |
| Host CPU, memory, process count | `ctypes` calls to `GetSystemTimes`, `GlobalMemoryStatusEx`, `GetPerformanceInfo` | WMI and PowerShell take hundreds of milliseconds to seconds on a loaded host and would dominate the measurement. `psutil` is not a project dependency. |
| Subprocess cost | Opt-in wrappers around `subprocess.Popen.__init__` and `subprocess.run` | Kernel-level ETW/WPR tracing is far more intrusive and needs administrator setup; it is reserved for a targeted investigation. |
| Disk latency, queue depth | Not sampled by default; use `typeperf`/PerfMon for a targeted session | `PhysicalDisk` counters require a perf-counter query that is slow and noisy at test granularity. |

Instrumentation is observation only: no test is rewritten, skipped or given a
different deadline, and `--trace-processes` changes no argument, pipe or
environment. The hooks are process-wide, so a second concurrent instrumented
run raises instead of silently attributing events to whichever run drains last.

## 3. What a run records

**Identity, before and after.** The checkout's revision, branch, dirty flag and
a SHA-256 digest of its uncommitted difference from `HEAD` are read both before
the suite starts and after it finishes. Each Git call's exit status is checked:
a failed `rev-parse` or `status` yields `null` (unknown), never an empty string
that would read as "clean at no revision". If the two observations differ, the
report records **no** revision and sets `source.changed`, because a tree that
moved during the run cannot be attributed to what `HEAD` said afterwards.

Untracked files are the part of that digest `git diff` cannot describe: rewriting
the bytes of an already-untracked file changes neither its pathname nor its `??`
status, so the digest stayed the same while the code under measurement changed.
The harness therefore hashes the contents of every file
`git ls-files --others --exclude-standard` names, under a fixed budget (400
files, 1 MiB per file, 8 MiB in total). A tree that exceeds the budget is
recorded as an **incomplete** identity rather than a partly hashed one, and an
incomplete identity cannot qualify a comparison. Files Git is told to ignore are
excluded: they are not part of the measured source.

The bound has to hold against the file, not only against the listing. Each path
is `lstat`ed and must be a regular file: a symbolic link, junction, device or
other non-regular file is refused rather than followed or blocked on, and the
descriptor is opened without following a link where the platform supports it and
re-checked with `fstat` for the same device/inode, size and modification time.
The read limit is the smaller of the per-file budget and what is left of the
total, and it is enforced *before* the file is opened and while it is read (at
most one byte past the limit), so the aggregate bound cannot be exceeded by the
final file, by a file that grows during the read, or by a path that redirects.
A changing, unreadable, redirected or oversized file makes the identity
incomplete; `source.untracked_reason` records the fixed category (`file_count`,
`over_budget`, `nonregular`, `redirected`, `changed`, `unreadable`) so an
operator can tell why without the report naming a private pathname.

**Imported package identity.** `--source` names a checkout; it does not prove
that the interpreter imported code from it. The report records the resolved
`deskmate_formats` package directory, whether it is the `src/` directory of the
named source, whether that directory is on `sys.path`, its index there
(`source_index`), and whether anything earlier on the path could supply the
package at all (`source_first`), plus the installed distribution version.

`source_first` is a question about the path, not about position. Discovery
inserts the start directory (`tests/portable`) at `sys.path[0]` so the suite can
import its fixtures, and that directory holds no package; a gate that demanded
index zero was therefore unsatisfiable for a run whose import origin was correct.
It is `true` exactly when the named `src/` directory is on the path and no
earlier entry, resolved by the standard path finder, can supply an importable
`deskmate_formats`. The index stays in the report so a reader can see both
numbers. On this VM another campaign's wheel sits in site-packages, so the two
can differ without any visible symptom.

**The gate has two recorded meanings, and they are not interchangeable.**
`package.source_first_semantics` is `standard-path-inspection` for reports this
code writes. Reports that lack the field were written by the earlier code, where
`source_first` meant "the source is at `sys.path[0]`"; a `false` in one of them
is a positional statement and must not be read as an import failure. Reports
carrying the earlier value `import-resolution` (one revision of this correction)
selected by the same rule but inspected fewer mechanisms; they are not
reinterpreted, and they do not record `source_first_certain`. Nothing here
rewrites an existing report — the field is what lets a reader tell the eras
apart.

**What the verdict inspected, and what it did not.**
`package.source_first_certain` says whether the recorded verdict covers every
mechanism that could supply the package. `true` means every entry ahead of the
source was inspected and nothing else can answer for it; `false` means an
uninspected mechanism remains, so no shadowing was observed but its absence is
not proven. `package.source_scope_gaps` lists those mechanisms by position and
category: `meta-path-finder` (a `sys.meta_path` entry ahead of `PathFinder`),
`path-hook` (a `sys.path_hooks` entry other than `zipimporter` or the
`FileFinder` factory, which a real import would try on every entry), and
`cached-finder` (a `sys.path_importer_cache` entry for an inspected path that is
neither absent nor a standard finder, which a real import would use in place of
the entry's contents). None of the three is executed: `PathFinder`,
`sys.path_hooks` and `sys.path_importer_cache` are not consulted at all, because
running third-party import code to answer a question about identity would perform
the import the report exists to avoid. A report without `source_first_certain`
recorded no coverage and must be read as unknown.

**Earlier entries are resolved, not name-matched.** Each entry ahead of the
source is resolved by a standard finder this code constructs itself: an
`importlib.machinery.FileFinder` built with the loader details the standard path
hook installs (extension, source and bytecode), or `zipimport.zipimporter` for an
archive or an archive subpath. Each resolves a spec and stops; nothing is
imported, and no hook or cached finder runs. An entry with no stat of its own —
`ENOENT`, or `ENOTDIR` on POSIX for an archive member path — is passed to
`zipimport`, which is what makes the subpath case work on both platforms; any
other stat failure stays `uninspectable`. `package.source_shadowing`
records, for each entry that could interfere, its position and a category:
`package-directory` (`__init__.py` or its bytecode), `module-file`
(`deskmate_formats.py`), `extension-module` and `extension-package` (an extension
module with any ABI tag, or a package whose initialiser is one — the names come
from the interpreter's own suffix list, so `.cp313-win_amd64.pyd` and `.abi3.so`
are recognised without a hand-written list), `archive-member` (a zip/egg whose
root holds the package or module, including a subpath such as
`packages.zip/vendor`), and `uninspectable` (the finder or the filesystem raised,
so the entry cannot be called harmless). A directory holding `deskmate_formats/`
*without* an initialiser is a namespace portion and does not shadow a regular
package later on the path, and a plain file or an absent path resolves to
nothing; both are recorded as no interference. Categories and positions are
reported, never pathnames, so the reason survives the public projection.

**Invocation.** The program name, the argument count and the argument string
with path-like tokens redacted. The raw working directory is not recorded.

**Measurement boundary.** The suite duration is instrumented execution only.
Source qualification before the run and provenance queries after it are timed
separately in `meta.timing`: `pre_source_seconds`, `pre_package_seconds`,
`execution_seconds` (the value `wall_seconds` carries), `post_source_seconds`,
and `harness_seconds` for the whole call. The finish timestamp is taken when the
last test returns and the host timeline closes, before the post-run Git queries,
so a slow `git status` cannot be reported as test time. Repeated runs sum each
phase across their iterations.

**Per test:** identity (`test_id` and the `iteration` it belongs to), module,
case, name, outcome, message, wall seconds, parent-process CPU seconds, setup
and teardown seconds, subprocess call count and duration, process-creation
count and latency (total and maximum), Git call count, Git creation latency and
Git call duration separately, Python spawn count, working-set before/after and
peak, and the peak working-set growth during the test.

**Per run:** the above identity, profile, label, repetition count, discovered
versus executed test counts, suite-level errors (see below), and a host timeline
sampled off the test thread (default every 5 s) with CPU, available and total
memory, commit charge, process and thread counts, plus a coverage verdict with
the observations and uncertainties it was derived from (see **Host timeline
coverage** below).

**Host timeline coverage.** A sample costs time to take, so a correctly running
sampler of interval `I` over a window `W` produces about `2 + W / (I + c)`
samples for a per-sample cost `c`, not `W / I`. Counting samples against
`int(W / I) + 2` therefore measured cadence, not coverage: at `W = 1380 s` and
`c = 22 ms` a run whose samples spanned the whole window was still reported as
under-covered by one or two samples. Schema version 3 replaces that arithmetic
with criterion `coverage-v1` (module `deskmate_formats.perf.completeness`),
which judges the recorded timeline directly:

1. the timestamp resolution must be finer than the sampling interval, because a
   coarse clock cannot resolve a skipped instant;
2. no sampling attempt may fail -- attempts and successes are counted
   separately, so a failed sample is a moment the host was not observed rather
   than a shortfall some other sample could fill;
3. the first and last samples must lie within one interval of the window's
   start and end, which catches a sampler that died mid-run;
4. no gap may reach two intervals, which is the width between two consecutive
   *scheduled* instants and therefore the point at which an instant produced no
   sample.

The configured interval is used as the schedule model rather than as a
threshold, so sampling overhead, sub-interval scheduler delay and the 15.6 ms
Windows timer quantum are reported as cadence effects (`effective_cadence_seconds`,
`cadence_drift_seconds`, `max_gap_seconds`) instead of being charged as missing
coverage. There is no adjustable tolerance: the only inputs are the interval,
the window, the sample offsets, their resolution and the attempt counts, and the
recorded resolution is **added** before the two-interval comparison because a
truncated timestamp can only make a gap look shorter than it was.

The report keeps the five quantities apart rather than collapsing them into one
boolean: `attempts` (samples asked for), `samples` (successful samples),
`missed_observations` (scheduled instants with no sample), `coverage` (the
geometry and its uncertainty) and `failed` (attempts that raised). Every verdict
can be re-derived from `host.sampling.observations`, which is why a preserved
report can be re-judged without repeating its run. A record that does not state
what a rule judges is not certified: a missing failure count is
`sample-failures-unrecorded`, and a window rebuilt from the samples themselves is
`endpoints-unverifiable`, because an endpoint rule tested against an edge made of
the samples passes by construction. Merged reports are re-judged by composing
their recorded iterations (`recorded-monotonic-iterations`).

Merged repetitions are not judged as one joined stream. The harness writes its
report between iterations, so those seconds were never sampled; concatenating the
offsets onto a summed window would count that join as observed time and could
turn one iteration's uncovered tail into a short interior gap. Each iteration
keeps its own window, offsets and verdict under
`host.sampling.observations.iterations`, no gap is measured across a boundary,
and the merged verdict is complete only when every iteration is. Mixed intervals
in one merge are refused (`interval-inconsistent`).

An offset is a clock reading, while the *moment the host was observed* lies
inside the sample body and is uncertain by up to that sample's cost. The cost is
reported (`sample_cost_seconds`, `sample_cost_max_seconds`) and never used as a
threshold, so the criterion certifies that no scheduled instant passed
unobserved -- not an observation rate finer than `interval + cost`. A sampler
that spends most of its interval sampling is visible as cadence drift, which is a
cadence statement rather than a coverage one.

```console
python tools/test_performance.py coverage RUN.json --print-markdown
```

**Suite-level errors.** A module import failure or a failing `setUpClass`
reaches `unittest` with no test running. Those outcomes are kept as
`suite_errors` with their identity and message rather than dropped, so a report
cannot be "unsuccessful" without saying why. A class fixture failure also makes
the discovered-versus-executed counts disagree, which is reported as an
integrity finding rather than hidden.

With `--trace-git-commands` the harness also counts the Git *subcommand* of
every spawn, so a report can say whether time goes into `cat-file`, `ls-tree`,
`config` or plumbing writes instead of merely how many processes ran. It is off
by default because it retains a short string per spawn; it changes no argument,
pipe or environment either way.

**Instrumentation metadata.** `meta.instrumentation` states the measurement
conditions so a reader does not infer them: whether process tracing and Git
subcommand counting were on, whether a host sample was taken per test
(`--sample-tests`), how many events the hooks recorded — split into
`spawn_events_observed`, `run_events_observed` and their sum `events_observed`,
because one `subprocess.run` produces both kinds and a single total would
overstate process launches — and `hook_bookkeeping_seconds`, the wall time the
tracer's own recording cost. That last figure is a **lower bound**: the two clock
reads that measure it do not include the wrapper call or the retained events, and
`overhead_boundary` says so in the report. Total tracing overhead is established
by a matched uninstrumented control, not by this field.

**Unmeasured stays unknown.** Merging repeated iterations sums the bookkeeping
that was measured and reports `hook_bookkeeping_seconds: null` when none was, with
`hook_bookkeeping_unknown_iterations` counting the iterations that contributed
nothing measurable. An untraced iteration is not a zero-cost one. The same rule
applies to `meta.diagnostics.progress_overhead_seconds`.

**Progress diagnostics are metadata too.** `meta.diagnostics` records whether a
progress file was written, which lifecycle states appeared, how many iterations
wrote one, and the wall time those writes cost. That cost is paid inside the
suite clock but before each test's own clock, so it is stated separately rather
than attributed to a test or silently included in the suite total.

**Self-measurement.** The hooks are process-wide and a second concurrent claim
is refused, so the harness's own tests cannot start an instrumented run from
inside one. They skip with a stated reason when `runner.instrumentation_active()`
is true, which produces a record rather than an error, keeps discovery reconciled
with execution, and leaves `successful` meaningful. The ordinary hosted checks
run them uninstrumented, so nothing is skipped there.

**Counting rules that are easy to get wrong:**

- a `subprocess.run` call produces one *call* event and one *spawn* event, so
  `spawn_events_observed` and `run_events_observed` are different totals and
  `events_observed` is their sum, not a process count;
- `spawn_seconds` is process creation only, `subprocess_seconds` is the whole
  call (creation plus child execution);
- the summed call duration adds overlapping calls together, so it is not a wall
  clock interval and not exclusive blocked time;
- the peak working-set delta is growth of a process-wide high-water mark during
  the test, measured against the high-water mark when the test started.

Aggregates: module totals and shares, a ranked list of records with cumulative
share, a Pareto view, subprocess totals, the Git command mix, every failure and
suite-level error, and an `integrity` list naming every reason the report cannot
support a qualified claim.

## 4. Profiles

| Profile | Selection | Intended use |
| --- | --- | --- |
| `portable` | `test_*.py` in `tests/portable` | Full portable verification |
| `supervisor` | `test_supervisor*.py` | Process ownership, protocol, Git fixtures |
| `observer` | `test_observer*.py` | Observer HTTP, journal, Codex child fixtures |
| `stress` | Synchronization-heavy modules, repeated 3× | Process-synchronization stress |
| `focused` | `--module` or `--test` | Single-test development loop |

`microbench` is the Windows characterisation profile; `compare` is the
before/after profile.

Repetition re-runs the same suite in one process. Cached module state, and any
process-wide fixture such as the task-repository template, therefore persists
between iterations; iteration identity is recorded so the difference is visible
instead of being averaged away.

## 5. Commands

```
# Full portable baseline with spawn tracing
python tools/test_performance.py run --profile portable --trace-processes \
    --label "baseline" --json-out perf/base.json --md-out perf/base.md

# One module while iterating, repeated twice, with a publishable copy
python tools/test_performance.py run --profile focused --module test_supervisor_task_git \
    --trace-processes --repeat 2 --json-out perf/a.json --public-out perf/a-public.json

# Which Git subcommands dominate a slow test
python tools/test_performance.py run --profile focused --test \
    test_supervisor_s2_live.LiveBridgeTests.test_live_cli_gates_and_installed_source_pin_with_synthetic_image \
    --trace-git-commands --print-markdown

# Bounded host microbenchmarks
python tools/test_performance.py microbench --iterations 8 \
    --json-out perf/micro.json --md-out perf/micro.md

# Before/after
python tools/test_performance.py compare --before perf/base.json \
    --after perf/after.json --print-markdown

# Name the test that is running, as a stall diagnostic (opt-in, not a measurement)
python tools/test_performance.py run --profile portable \
    --progress-file perf/running.json
```

`--progress-file` rewrites one small JSON document per test with the test id, its
lifecycle state, its iteration and the elapsed seconds since the run started,
atomically, so a suite that blocks leaves behind the name of the test that has not
returned instead of a row of dots. It carries no path, stays under 512 bytes,
never fails a run it cannot write to, and is excluded from every per-test
measurement — though its writes do sit inside the suite wall clock, which is why
their accumulated cost is reported in `meta.diagnostics` and why `compare` treats
a run with progress diagnostics and one without as differently instrumented.

States are `running` for a test body; `module-fixture-dispatch` and
`class-fixture-dispatch` when unittest has dispatched the suite to its module or
class fixture handler (a blocked `setUpClass` would otherwise leave the file
naming the previous test); `class-teardown-dispatch` and
`module-teardown-dispatch` for the same handlers on teardown, including the final
teardown unittest runs after the last test; and `finished` once the suite
returns, carrying the success flag and test count. A crash or a kill leaves the
last state visible, which is the question the file exists to answer.

The fixture states are dispatch states on purpose: unittest calls the handler for
every test that reaches it, and the handler returns immediately when the fixture
already ran for that owner, when the class is skipped, or when the module's setup
failed. The file therefore cannot say "a fixture body is running"; it says which
fixture path the suite is in, and `fixture_dispatch_index` separates the dispatch
that can run `setUpClass`/`setUpModule` (index 0) from the repeats after it.

`python -m deskmate_formats.perf …` and the `deskmate-test-perf` script reach the
same entry point as the wrapper.

`tools/test_performance.py` puts this checkout's `src` first on `sys.path`, so
a measurement describes the working tree rather than whichever wheel is
installed. Use it rather than `python -m deskmate_formats.perf` unless the
package is installed, because module invocation resolves `deskmate_formats`
from wherever Python finds it.

Invalid configuration is refused rather than defaulted: a non-positive
`--repeat`, a zero or non-finite sample interval, a non-positive microbenchmark
iteration count, an unknown benchmark name, and a discovery run that finds no
tests all exit with an error. An empty report that exits successfully looks
exactly like a measurement and is the most dangerous outcome of a typo.

## 6. Comparison rules

`compare` qualifies each dimension separately and reports its status as
`matched`, `different` or `unknown`:

| Dimension | Comparable when |
| --- | --- |
| `schema` | both reports use the same report schema version |
| `workload` | the same set of `(test_id, iteration)` identities appears in both runs |
| `repetitions` | each test recorded the same number of iterations in both runs |
| `outcomes` | every common identity has the same outcome, and the suite-level error counts agree |
| `interpreter` | same implementation and version |
| `platform` | same platform string and CPU count |
| `source` | both runs established their revision and the checkout did not change during either run |
| `package` | both runs imported `deskmate_formats` from the checkout named by `--source` |
| `instrumentation` | same tracing flags, per-test sampling, host sample interval and progress-diagnostics state |
| `host` | mean host CPU within 15 points, available memory within a 0.75–1.33 ratio, and a `coverage-v1` verdict of complete on both sides |

Two different but *identified* revisions are allowed: measuring a change is the
point of a comparison. An unidentified revision, or a package imported from
outside the named checkout, is not.

Progress diagnostics follow the same rule with one wrinkle: a report with no
`diagnostics` block predates the field, so a pair of such reports is comparable
(the earlier code wrote no progress file at all) and the dimension states that
inference. A pair in which only one side records the field is `unknown`, because
neither "the same" nor "different" can be established from the record.

`comparable` is true only when every dimension is `matched`. Otherwise every
per-identity delta is still reported, but `delta_label` is `observation` and the
Markdown headings say "not a speedup claim". The output also names the workload
differences, repetition changes and outcome changes explicitly, so a reader does
not have to infer them from totals.

Absolute durations are never a CI gate. A shared VM produces a distribution, not
a constant; a gate derived from one sample would fail for reasons unrelated to
the change. Compare distributions, and compare under stated conditions.

Reports written before schema version 2 carry no package identity and no
before/after source identity, so `compare` can only treat them as observations.
That is deliberate: the fields needed to qualify them were not recorded.

Schema version 3 records the coverage criterion and its observations. A version
2 `host.sampling.complete` was a count test against `int(wall / interval) + 2`,
not a coverage verdict, so a version 2 and a version 3 report are different for
the `schema` dimension and `compare` will not mix them. That is the conservative
reading: the boolean changed meaning, and two statements that look alike but
answer different questions must not be reconciled silently. Preserved version 2
records remain fully usable through the `coverage` subcommand, which re-derives
a verdict from each report's own stamps under the named criterion.

## 7. Reading a report honestly

| Quantity | What it is | What it is not |
| --- | --- | --- |
| `cpu_seconds` (parent) | user+system time of the harness process | the suite's total CPU demand; child processes (`git`, child interpreters) are excluded |
| `subprocess_seconds` | sum of `subprocess.run` call durations, creation plus child execution | exclusive blocked wall time; overlapping calls are added together and untimed waits are absent |
| `spawn_seconds` | process-creation latency | command execution time |
| `git_spawn_seconds` / `git_run_seconds` | creation latency / whole call duration for Git | one shared "Git time" number |
| `peak_working_set_delta` | growth of a process-wide high-water mark during the test | the memory the test itself allocated |
| `share_percent` | fraction of attributed test wall time | fraction of the process's wall time or of host CPU |
| `wall_seconds` (suite) | instrumented test execution, from the first test to the last | the whole command; source qualification before and after is excluded |
| `post_source_seconds` | provenance queries run after the suite finished | test time, or time any test spent |
| `harness_seconds` | the whole harness call, provenance included | what the tests took |

Low parent CPU therefore does not show an idle host, and a large summed call
duration does not show that the same wall time is reclaimable.

## 8. Limitations

- Wall time on a shared VM is only comparable when the recorded host conditions
  are comparable.
- CPU seconds are the parent process's user+system deltas, so child work is
  excluded.
- Subprocess durations are summed per call; concurrency inside a run makes the
  sum larger than any wall-clock interval.
- Peak working-set delta is a process high-water mark, not a per-test maximum.
- Module import happens during discovery, before the suite clock starts, so it
  is excluded from reported time. `setUpClass` time happens inside the clock but
  outside any test, and appears as unattributed time.
- Subprocess tracing adds a Python-level wrapper around process creation. It is
  small but not zero; use the same flag on both sides of a comparison. On a
  focused 36 s workload it was below the resolution of a three-iteration matched
  pair (the traced arm read 0.6 s faster overall), so treat any claim about it as
  needing a control pair of its own, not an assumption either way.
- `hook_bookkeeping_seconds` is the tracer's own recording cost, a lower bound on
  tracing overhead, and absent (`null`) when nothing was traced — including after
  a merge whose untraced iterations are counted in
  `hook_bookkeeping_unknown_iterations` rather than costed at zero.
- Progress-file writes are inside the suite wall clock but before each test's
  clock; `diagnostics.progress_overhead_seconds` states their cost, and a
  comparison across a change in progress diagnostics is not like-for-like. The
  timed region is the whole write path: payload preparation (the elapsed clock,
  `redact_text` of the identifier including resolving the private roots, and its
  truncation), JSON encoding, the temporary write and the atomic replace. Only
  the two `perf_counter` reads and the in-memory state append are excluded. A run
  that requests no progress file wrote none and reports `0.0` beside
  `progress_file: false`; `progress_overhead_unknown_iterations` counts only
  iterations whose report cannot say whether a file was written, which is what a
  report predating `diagnostics` looks like after a merge.
- Instrumented runs skip the harness's own self-measurement tests (§3), which is
  visible in the report as skipped records with a reason; an uninstrumented run
  executes them.
- Host CPU comes from `GetSystemTimes`, whose kernel counter includes idle
  time; the sampler separates them before taking a delta. Getting this wrong
  overstates the busy share while still looking plausible, so the regression
  test pins the arithmetic rather than a live reading. An interval in which any
  counter moves backwards is reported as unknown instead of guessed.
- Host process and thread counts, and commit charge, come from
  `GetPerformanceInfo`, which reports host-wide values. The process-scoped
  page-file fields of `MEMORYSTATUSEX` are not used for commit headroom.
- Process memory fields the platform cannot observe are `null`; on POSIX only
  the peak is available (`ru_maxrss`, converted from KiB except on Darwin).
- Disk latency and queue depth are not sampled by default.
- Endpoint-security scanning is reported only where the host exposes it; a
  missing value is `null`, never zero.
- The suite duration excludes source qualification. A command's real cost is
  `harness_seconds`, which is larger by `pre_source_seconds`,
  `pre_package_seconds` and `post_source_seconds`.
- Untracked-file binding stops at a fixed budget. More than 400 untracked files,
  a single file above 1 MiB, or more than 8 MiB in total is recorded as an
  incomplete identity rather than a partial digest, so the bound is visible and
  such a run cannot qualify a comparison. The bound is enforced per read chunk
  as well as before the file is opened, and only regular files are accepted:
  symbolic links, junctions, devices, files that grow between listing and
  reading, and files whose size or modification time changes during the read
  are refused. The refusal is categorized, not described: no untracked
  pathname enters a report, public or private.
- Reports written before this correction included the post-run Git queries in
  `wall_seconds`. They are preserved as recorded; their suite durations are
  upper bounds by a few tenths of a second, and they are not restated as if they
  had been collected with the corrected boundary.
- Child processes started with `python -I` ignore `PYTHONPATH` and resolve the
  package from site-packages. The report records the *parent's* import origin,
  not each child's, so a measurement involving an unqualified child source
  identity is a characterization, not a fully qualified optimization result.
  [PR #206](https://github.com/smartyhall/deskmate-formats/pull/206) qualifies
  campaign-owned environments and issue #207 tracks their adoption.

## 9. Private evidence and the publication projection

A report quotes test messages, skip reasons and interpreter paths. On a shared
VM those contain account names, checkout locations, temporary directories and
exception strings. Two mechanisms keep them out of published material:

- `redact_text` replaces known private roots (the working directory, the
  checkout, the temporary root) along with anything following them, then any
  remaining drive-qualified, UNC or home-directory path. Free-text messages are
  redacted when they are recorded, so a stored report does not accumulate them.
- `public_projection` reduces a whole report to an allowlist of fields: it keeps
  every measurement, identity verdict and host sample, drops unknown metadata
  keys, replaces the interpreter path with its file name, and reduces the
  package origin to "recorded" plus the match verdict.

`run --public-out` writes that projection; `--json-out` writes the full report,
which is private evidence and is not published. Neither layer is a secret
filter: a report still needs reading before publication, but routine paths and
messages do not travel with it.

## 10. Integration points

- **Supervisor deterministic procedures.** The harness is a pure local command
  with a deterministic JSON artifact, so it fits the reviewed-procedure model:
  a `portable-test-perf` procedure could run a named profile and hash its
  report as an artifact. It must not be admitted as a model task, and its report
  is evidence, not an approval. A procedure should refuse a report whose
  `integrity` list is non-empty or whose revision is unknown.
- **Observatory.** The report's `host.summary`, `host.sampling` and per-module
  totals are the fields a read-only console could project: current CPU and
  memory, running test suite and progress, historical durations and expensive
  tests. Measured values must stay distinct from inferred resource pressure.
- **Scheduling.** Admission decisions should use the measured host conditions
  and the profile's expected cost class, not a fixed maximum number of
  concurrent suites. The measured spawn count is the load-independent quantity
  to budget with; wall time is not.
