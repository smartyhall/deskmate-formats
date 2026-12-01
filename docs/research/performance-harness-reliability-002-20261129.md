# Performance harness reliability 002 — host-sampling completeness qualification

Status: **instrument change plus measurement campaign, qualified by controlled
experiments**. The harness's host-sampling completeness flag was measuring
cadence and reporting it as coverage. This campaign establishes the mechanism
from the preserved measurements, replaces the rule with a versioned
coverage criterion that has no tunable tolerance, and demonstrates on controlled
clocks, delayed samplers, deliberate failures, missing intervals, long gaps and
truncated endpoints that it detects genuinely missing observations and accepts
adequately sampled runs whatever they cost to take.

It does **not** re-run the portable suite, operate an emulator, modify the
production Supervisor, optimize anything, or merge itself. It also does **not**
adopt a noise threshold from the campaign's three observed runs; §7 explains why
three observations cannot support one and what a controlled design would take.

## 1. What was done, and what was not

Done: a read-only replay of PR #251's three preserved run projections; a
derivation of the discrepancy from those records; a new criterion module, runner
and report integration, a `coverage` reassessment subcommand and 45 new portable
regressions (33 at the first head, 12 more for the independent-review correction
in §11); a reproducible evidence generator; this report; usage receipts.

Not done: no full-suite benchmark, no emulator, no Supervisor change, no
optimization, no relocation of the real work — the 22 ms per sample and the
11 160 Git calls are untouched. No gate was weakened: the CPU band, memory
ratio, workload, source, package and instrumentation dimensions are unchanged,
and the 15-point CPU tolerance is not what changed. The comparison gate stays
exactly as conservative as it was; what changed is that a run which covered its
own window is no longer reported as though it had not.

## 2. The discrepancy, measured

PR #251 recorded three instrumented full-suite runs at `cddb7ef39c9e`. Two of
three failed `host.sampling.complete` and no before/after pair was
comparison-eligible. The three projections are preserved and were read, never
edited.

| | Iteration 1 | Iteration 2 | Iteration 3 |
| --- | --- | --- | --- |
| Suite wall | 1380.055822 s | 1399.865962 s | 1421.484254 s |
| Samples | 276 | 280 | 284 |
| `expected_at_least` = `int(wall/5) + 2` | 278 | 281 | 286 |
| Recorded `complete` | **false** | true | **false** |
| First → last sample span | 1381 s | 1400 s | 1421 s |
| Span ÷ wall | 1.000684 | 1.000096 | 0.999659 |
| Gap histogram (s: count) | 5:269, 6:6 | 4:1, 5:273, 6:4, 7:1 | 3:1, 5:276, 6:5, 8:1 |
| Median gap | 5.0 s | 5.0 s | 5.0 s |
| Max gap | 6.0 s | 7.0 s | 8.0 s |
| Implied per-interval cost | 21.82 ms | 17.92 ms | 21.20 ms |

The samples bracket the suite: the first sample and the run's start share a
second, and so do the last sample and the run's finish, in all three runs. There
is no stretch of the run without a sample within 8 s of a 5 s cadence.

## 3. Which mechanism explains it

Five candidates were tested against the records rather than assumed.

| Candidate | Evidence | Verdict |
| --- | --- | --- |
| Sampling overhead | Span ÷ (samples − 1) exceeds 5 s by 17.9–21.8 ms in every run, consistent across 275–283 intervals | **Explains the count shortfall** |
| Timer granularity | The same figure contains the Windows 15.6 ms timer quantum, which is why the residual is ~20 ms and not the ~0.5 ms a counter read alone costs | **Contributes** |
| Scheduler delay | One 8 s gap under 61.9 % peak host CPU, seven gaps of 6 s, single 3–4 s gaps from timestamp quantisation | **Explains the tail of the gap distribution, not the shortfall** |
| Endpoint accounting | Both endpoints are sampled by construction (`__enter__` before the thread starts, `__exit__` after it joins), so the span brackets the run and can slightly exceed the suite wall | **No shortfall explained**; but the closing sample could race a still-running thread, which was unrecorded |
| The count criterion itself | `expected = int(wall/interval) + 2` assumes a sample costs nothing | **This is the defect** |

The arithmetic is exact. The sampling loop waits `interval`, then takes a sample
that costs `c`, so the loop period is `I + c`. Over a window `T` the number of
samples is `2 + floor(T / (I + c))`, while the rule expected
`floor(T / I) + 2`. The shortfall is therefore
`floor(T/I) − floor(T/(I+c)) ≈ T·c/I²`:

- iteration 1: `1380.06/5 = 276.01 → 276` versus `1380.06/5.0218 = 274.8 → 274`;
  shortfall 2, exactly as recorded;
- iteration 2: shortfall 1, exactly as recorded;
- iteration 3: shortfall 2, exactly as recorded.

A rule whose expectation is wrong by `T·c/I²` will fail more often the longer the
run. The criterion, not the sampler, was what failed. PR #251 reported the gate
as failed and refused to adjust it inside the campaign that would benefit; that
restraint is preserved here: this is the separate, reviewed change it named.

## 4. Criterion `coverage-v1`

`src/deskmate_formats/perf/completeness.py`. A verdict is a function of a
recorded timeline, not of a count:

1. **Resolution must be usable** — the timestamp resolution must be finer than
   the interval. At a 1 s resolution against a 5 s interval a 9 s gap and a
   10 s gap are indistinguishable, so a skipped instant could not be detected at
   all, and the criterion says so instead of guessing.
2. **No attempt may fail** — `attempted`, `successful` and `failed` are separate
   numbers. A failed attempt is a moment the host was not observed; it is not
   covered by having taken other samples.
3. **The window must be bracketed** — the first and last samples must lie within
   one interval of the window's start and end. A sampler that dies mid-run fails
   here however many samples it collected first.
4. **No scheduled instant may go unobserved** — a gap reaching `2 × interval`
   means a whole cadence passed without a sample. This is a property of the
   schedule, not of a cost, so it separates "a sample is expensive" from "a
   sample is missing".

Why this is not a widened tolerance: the rules contain no constant to tune. The
interval is the configured schedule, the window is measured, the offsets are
measured, and the resolution is recorded and then **added** before the
two-interval comparison — a truncated timestamp can only make a gap look
shorter, so uncertainty is applied in the direction that makes the criterion
stricter. The only tolerance in the module is a floating-point epsilon where a
span is compared with the window it came from.

What it deliberately does not certify: cadence. A sampler running uniformly
slower than configured is reported through `effective_cadence_seconds` and
`cadence_drift_seconds`; if it is slower by a whole interval, rule 4 fires. An
observer 40 % coarser than configured still covers the window throughout, and the
report says so rather than pretending either that nothing changed or that the
window was unobserved.

Quantities kept apart, because they answer different questions:

| Quantity | Where it is recorded | What it can support |
| --- | --- | --- |
| Sample count | `host.sampling.samples` | how many observations exist |
| Attempted samples | `host.sampling.attempts` | how often the sampler ran, including failures |
| Successful samples | `coverage.successful` | observations that produced a reading |
| Temporal coverage | `coverage.complete`, `missed_observations`, endpoint gaps | whether the run was observed throughout |
| Measurement uncertainty | `coverage.resolution_seconds`, `sample_cost_*`, `max_gap_seconds` | what the verdict could and could not resolve |

The reason codes (`missed-observation`, `end-uncovered`, `start-uncovered`,
`sample-failures`, `sample-failures-unrecorded`, `stopped-late`,
`resolution-insufficient`, `clock-reversed`, `window-inconsistent`,
`window-unknown`, `endpoints-unverifiable`, `interval-inconsistent`,
`too-few-samples`) are stable strings that reports, tests and this document name,
so a future reader can tell a coverage failure from a configuration failure.

Rules 2 and 3 also require the record to state what they judge. A missing failure
count is `sample-failures-unrecorded` rather than an implied clean run, and a
window inferred from the samples themselves (a legacy record with no recorded
start or wall) is `endpoints-unverifiable`, because an endpoint rule tested
against an edge made of the samples passes by construction.

## 5. Reassessing the preserved measurements

The verdict is re-derivable from the records, so PR #251's runs were re-judged
without repeating them and without editing them:

```console
python tools/test_performance.py coverage \
  docs/evidence/quiet-host-001-iteration-{1,2,3}.public.json --print-markdown
python tools/sampling_coverage_evidence.py   # regenerates the evidence JSON
```

| Run | Samples | Span | Window | Cadence | Max gap | Missed | `coverage-v1` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| iter 1 | 276 | 1381 s | 1380.056 s | 5.021818 s | 6.0 s | 0 | **complete** |
| iter 2 | 280 | 1400 s | 1399.866 s | 5.017921 s | 7.0 s | 0 | **complete** |
| iter 3 | 284 | 1421 s | 1421.484 s | 5.021201 s | 8.0 s | 0 | **complete** |

Input SHA-256 before and after the read are recorded in
[`performance-harness-sampling-coverage-002-20261129.json`](../evidence/performance-harness-sampling-coverage-002-20261129.json)
and are unchanged; `git status` on `docs/evidence` shows only the new file.

Three limits of that reassessment, stated rather than smoothed over:

- the stamps are truncated to the second, so the criterion runs with a 1 s
  resolution and a gap recorded as 9 s or more would be flagged as a possible
  skipped instant. Iteration 3's 8 s gap is inside that bound;
- attempts were not recorded separately in schema 2, so the reassessment records
  `attempted: null` rather than claiming every attempt succeeded, and the
  sampler thread's stop state is unknown. The failure count *was* recorded
  (`failures: 0`), which is what lets rule 2 pass: a legacy record that omitted
  it would be `sample-failures-unrecorded`, and one whose window had to be
  inferred from its own samples would be `endpoints-unverifiable`;
- a reassessed verdict is not a comparison. It says the three runs covered their
  own windows; it does not make PR #251's before/after pair eligible, because
  the pair was never a pair — all three runs are the same revision.

## 6. Controlled qualification

Every experiment below is bounded and synthetic; none needs the suite, an
emulator or a quiet host. The real-thread cases use `HostTimeline` with an
injected monotonic clock and an injected wait, so no interval is ever slept and
the expected offsets are known to the microsecond.

| Experiment | Mechanism | Expected | Observed |
| --- | --- | --- | --- |
| Uniform cadence with cost | real thread, injected clock, 5 s interval, 22 ms samples | complete | complete, missed 0 |
| Deliberate failures | real thread, every second attempt raises | incomplete, failures named | incomplete: `missed-observation`, `sample-failures` |
| One missing interval | one scheduled sample absent | 1 missed instant | incomplete, missed 1 |
| Delayed sampler | one 8 s gap, as iteration 3 records | complete (a late sample is not a missing one) | complete, missed 0 |
| Long gap | 120 s of a 5 s cadence | 23 missed instants | incomplete, missed 23 |
| Sampler died early | two samples over 600 s | end uncovered | incomplete: `end-uncovered` |
| Lost opening sample | first sample one interval in | start uncovered | incomplete: `start-uncovered` |
| Late stop | closing sample raced a live thread | `stopped-late` | incomplete: `stopped-late` |
| Timer granularity | every gap interval + 15.6 ms | complete | complete |
| Uniformly slower sampler | every gap 1.4 intervals | complete, cadence drift reported | complete, drift 2.0 s |
| Half-rate sampler | every gap 2 intervals | every instant missed | incomplete, missed 40 |
| Coarse clock | 5 s interval, 5 s resolution | no claim possible | incomplete: `resolution-insufficient` |
| Legacy 1 s clock, full run | 5–8 s recorded gaps | complete | complete |
| Legacy 1 s clock, skipped instant | a 10.04 s gap truncated to 9 s | detected | incomplete, missed 1 |
| Merged iterations | an uncovered 6.1 s iteration followed by a complete one | incomplete: `end-uncovered` | incomplete: iteration 1 `end-uncovered`; the joined reading reports complete |

The legacy skipped-instant row is the one that matters for honesty: with a
truncated clock the criterion still refuses to excuse a lost sample, because the
resolution is added to each gap instead of being treated as slack. The merged row
is the independent-review correction (§11): the same record read as one
concatenated stream reports complete, and read per iteration reports the failed
iteration.

## 7. The 3 % chronological drift, and what three observations cannot say

PR #251's matched control recorded suite walls of 1380.056, 1399.866 and
1421.484 s with **no code change**: a 41.43 s range, 3.00 % of the first run,
monotonic. That is a real observation and it is correctly reported as an
observation. It is not a noise threshold, and this campaign does not adopt one:

- three sequential observations with a monotone trend cannot separate drift from
  a warm-up effect, a memory or page-cache accumulation, a thermal or power
  state, or a background process that started before iteration 1 — there is no
  replication, no randomisation and no control arm;
- a range of three points is not a distribution: the maximum is an order
  statistic of three samples, so any "3 % tolerance" derived from it has no
  stated coverage probability and would be exceeded by ordinary longer
  sequences;
- the three runs are also not independent of their own instrumentation
  (`--trace-processes --trace-git-commands`, 23 470 retained events each) and
  their total overhead is still unquantified, so a band derived from them would
  silently include an unmeasured cost.

A defensible design, proposed rather than implemented here (it needs a
pre-registered plan and a matched uninstrumented control, both separate work):

1. **Interleave the arms.** Run `A B B A` (or `A B A B …` with more blocks) so
   each arm is exposed to the same chronology, and compare *within-block*
   differences. Block order is balanced, so a linear drift cancels in the paired
   difference instead of being charged to the arm.
2. **State the decision rule before measuring.** Fix the number of blocks `k`,
   the statistic (paired mean difference or median of within-block ratios), and
   the smallest effect of interest `δ`. With `k = 4` blocks a two-sided sign test
   needs the sign of the difference to be consistent in all four blocks
   (`p = 0.125`); `k = 6` gives `p = 0.031` for perfect consistency. A
   rank-based test (Wilcoxon signed-rank) on `k ≥ 6` blocks is the smallest
   design that can report a conventional two-sided `p` without distributional
   assumptions.
3. **Publish the matched-control band beside the estimate.** Any claimed delta
   should be reported with the interleaved control's own spread on the same
   host, the same day, with the same instrumentation flags. An arm effect inside
   that band is unqualified whatever its `p` value.
4. **Keep the instrumentation identical across arms**, and measure the
   instrumented-versus-uninstrumented cost once, as its own matched control, so
   the band is known to be the suite's rather than the tracer's.
5. **Do not convert any of this into a CI gate.** Durations on a shared VM stay
   observations (harness §6); the interleaved design improves what an observation
   can support, it does not license a wall-clock threshold.

What the preserved campaign *can* already say, and all it says: with identical
code, host and flags, the suite became 41.4 s slower from the first run to the
last, so a sequential A/B on this host cannot attribute a difference of that
size to a change. That is a statement about the design, not a tolerance.

## 8. Compatibility

Schema version moves 2 → 3 because `host.samples[]` gains nothing but
`host.sampling` gains `criterion`, `attempts`, `coverage` and `observations`, and
because the *meaning* of `host.sampling.complete` changed from a count test to a
coverage verdict. Two consequences, both deliberate:

- `compare` reports a version 2 and a version 3 report as `schema: different`
  and will not qualify the pair. A future optimization campaign comparing against
  PR #251's baseline must re-baseline under schema 3 rather than reconcile two
  booleans that answer different questions;
- the integrity note keeps its original wording for version 2 records, so a
  preserved report still reads as it did, and states the criterion and the
  missing observations for version 3 records.

Merged repetitions are judged per iteration. The harness writes its report
between iterations, so those seconds were never sampled: concatenating the
offsets onto a summed window counts the join as observed time, and can turn one
iteration's uncovered tail into a short interior gap. Each iteration therefore
keeps its own window, offsets and verdict under
`host.sampling.observations.iterations`; no gap is measured across a boundary,
and the merged verdict is complete only when every constituent is. An iteration
whose window is unknown still makes the merged window unknown rather than a
partial sum, and mixed intervals in one merge are refused
(`interval-inconsistent`). Reassessment composes the same parts
(`recorded-monotonic-iterations`) instead of reading one stream or trusting the
recorded boolean.

## 9. Limits and non-goals

- One operating system: the Windows timer quantum (15.6 ms) is part of the
  measured cost. POSIX behaviour is expected to follow the same model but is
  unmeasured here.
- The criterion bounds what was observed; it does not prove the host was quiet.
  The CPU band and memory ratio remain the load dimensions and are unchanged.
- `coverage-v1` cannot resolve a skipped instant when the timestamp resolution is
  as coarse as the interval, and says so instead of passing the run.
- The legacy reassessment cannot check failed attempts or the sampler's stop
  state, because schema 2 did not record them.
- The criterion bounds unobserved instants, not observer latency: a sample costs
  time, so no coverage verdict can certify an observation rate finer than
  `interval + cost`. That latency is reported as cadence drift and sample cost,
  not thresholded.
- For a record rebuilt from second-resolution stamps the end check is
  conservative: truncation can lengthen the recorded closing gap, so a tail
  within one second of the interval may be rejected. The start check is bounding
  in the other direction, which is why the resolution is added rather than
  subtracted.
- No speedup, slowdown or optimization claim is made anywhere in this campaign,
  and no full-suite measurement was taken.
- Tracing overhead relative to an uninstrumented suite remains unquantified
  (PR #251 §8); §7 proposes how to measure it, and does not claim it.

## 10. Published evidence and reproduction

- [`performance-harness-sampling-coverage-002-20261129.json`](../evidence/performance-harness-sampling-coverage-002-20261129.json)
  — input hashes before and after, the three reassessments, the real-thread
  experiments, the stated-geometry experiments, and both readings of the
  merged-iteration example (joined versus per iteration), generated by
  `tools/sampling_coverage_evidence.py`.
- `tests/portable/test_perf_sampling_coverage.py` — 45 regressions covering the
  geometry rules, cadence-versus-coverage, timestamp resolution, the preserved
  gap histograms, report integration, the `coverage` subcommand, iteration
  composition and the legacy-metadata refusals.
- Focused checks run: `test_perf_sampling_coverage` (45 tests) and
  `test_perf_harness` (116 tests, 1 skip) under `PYTHONPATH=src`, plus
  `ruff check src/deskmate_formats/perf tests/portable/test_perf_sampling_coverage.py`
  and `tools/sampling_coverage_evidence.py`.
- Not run: the full portable suite (not authorized and not needed), any emulator,
  any production Supervisor path, hosted CI (handed off, not polled).

Visual exemplars: not applicable — this is an accounting and measurement
campaign with no visual state. No image was fabricated or republished.

The [campaign inventory](campaign-inventory.json) is maintained by its own
campaign and was deliberately not edited here; the follow-up it names for this
work is §7's interleaved design, not a new tolerance.

## 11. Independent review correction — merged iterations

Codex's review of PR #252 at `401d2e5` raised a P2: an iteration with an uncovered
tail could become complete once the next iteration's timestamps were
concatenated with it.

The reported example is exact. With a 5 s interval, an iteration whose recorded
offsets are `[0, 0.1]` and whose window is 6.1 s (its closing sample took six
seconds) fails rule 3: the last sample is 6.0 s before the window ends. The
merge shifted the next iteration's offsets onto a summed window, so the joined
stream was `[0, 0.1, 6.1, 6.2, 7.2]` over 7.3 s. The 6 s tail had become a 6 s
*interior* gap, below the two-interval threshold, and the merged verdict was
**complete**. A repeated run could therefore pass host qualification that one of
its iterations failed.

The correction is structural, not numeric:

- a merged record is a set of timelines, not one timeline. The report-writing
  seconds between iterations were never sampled, so no offset axis across them
  exists; `cli._merge_sampling` keeps each iteration whole under
  `observations.iterations` and writes no concatenated offsets;
- `completeness.assess_iterations` judges every iteration against its own
  window, endpoints and attempt counts, and the merged verdict is complete only
  when every constituent is. Rule 3 is therefore evaluated independently of any
  aggregate, which is what the finding asked for;
- reassessment composes those recorded parts (`recorded-monotonic-iterations`)
  rather than re-reading a concatenation or trusting a recorded `complete`;
- a merge that mixes sampling intervals is refused (`interval-inconsistent`),
  because an aggregate cadence across two intervals would describe neither.

The regressions added for it cover an uncovered tail, an uncovered start, failed
attempts, a one-sample iteration, a missing window, mixed intervals, the valid
complete combination, a merged report whose recorded boolean is deliberately
wrong, and the merge function itself. The evidence file records both readings of
the reported example: joined `complete: true`, composed `complete: false` with
`end-uncovered`.

### Assumptions reviewed

- **Timestamp uncertainty.** Only the clock's resolution is treated as one. The
  moment the host was observed lies inside the sample body and is uncertain by up
  to that sample's own cost; the cost is reported as `sample_cost_seconds` and
  never used as a threshold. The criterion certifies that no scheduled instant
  passed unobserved, not an observation rate finer than `interval + cost`; a
  sampler spending most of its interval sampling appears as cadence drift.
- **Endpoint measurement.** For a live timeline the endpoint gaps and the window
  come from one monotonic clock, so rule 3 is exact to that clock. For a legacy
  record rebuilt from second-resolution stamps the window comes from the suite
  clock while the offsets do not: truncation can shorten an opening gap (so the
  resolution is added) and can lengthen a closing gap (so the end test is
  conservative and may reject a tail within one second of the interval). Neither
  direction is used as slack.
- **Legacy records with missing metadata.** A window inferred from the samples
  can no longer certify its endpoints (`endpoints-unverifiable`), and a record
  that does not state its failure count cannot certify rule 2
  (`sample-failures-unrecorded`). PR #251's records state `failures: 0` and a
  recorded wall, so their reassessed verdicts are unchanged; they record no
  attempt count, which stays `attempted: null`.

### Reconciliation and remaining dependency

`main` has moved on twice since this branch was cut: `origin/main` at `099f1ae`
carried the Telecommunications 003 campaign, whose files this branch does not
touch, and PR #251 has since merged as `c629057` with main advancing again
through PR #255 to `5ebf9db`. The branch was stacked on #251's head (`d21e17f`)
because #251 is the evidence-producing predecessor: it supplies the three
preserved projections and the schema-2 output this criterion is judged against.
While #251 was open, PR #252's diff against `main` therefore included that
commit.

That dependency is now closed. The reconciliation merge of `5ebf9db` into this
branch needed no conflict resolution, and every #251 measurement record —
`quiet-host-001-iteration-{1,2,3}.public.json`, the conditions and comparison
files, and the qualification report — is byte-identical to `main`'s copy
(reproduce at the merge head with `git diff origin/main --
docs/evidence/quiet-host-001-iteration-1.public.json
docs/evidence/quiet-host-001-iteration-2.public.json
docs/evidence/quiet-host-001-iteration-3.public.json
docs/evidence/quiet-host-001-conditions-20261129.json
docs/evidence/quiet-host-001-comparison-20261129.json
docs/research/quiet-host-performance-qualification-001-20261129.md`;
it prints nothing). The remaining diff against `main` is this campaign alone. No code here depends on #251 beyond the schema-2 record shape it reads;
the criterion itself needs only the timeline fields that schema 3 writes.

Verification for the correction: 45 coverage regressions and 116 harness tests
(1 documented skip), `ruff`, `reuse lint`, and a regeneration of the evidence
file whose three inputs' SHA-256 values are unchanged before and after. No
full-suite run, emulator, production Supervisor path or hosted CI poll was part
of it, and the PR was not self-merged.

Verification for the reconciliation merge, re-run on the merged tree and not
inherited from the pre-merge runs: the same 45 coverage and 116 harness tests
(1 documented skip), `ruff check` over the changed perf modules and the new test
module, `python -m build` followed by `python tools/audit_repository.py`
(`status: passed`, 363 application-generated fixtures checked, no binary fixture
in the wheel), `reuse lint` over every file, and an evidence regeneration that
reproduced the committed file byte for byte. The `coverage` subcommand still
exits 0 on the three preserved projections, which were not edited. No new
measurement was taken, no research was repeated, and no full-suite benchmark was
run.

## 12. Hosted CI failure at head `567af76`, and the second reconciliation

The hosted matrix at this campaign's head `567af76375021bb978eb35b7ef0c4bce158f2e0c`
(workflow run `46372136963`, job `141691255662`, `ubuntu-latest / Python 3.14`)
failed one test:
`test_supervisor_deterministic_cli.DeterministicCliTests.test_failure_timing_out_and_cancellation_are_distinguishable`.
Its `cancel` invocation exited `6` with `event journal is busy` instead of `0`,
and the failure then surfaced a secondary `Directory not empty` error when the
temporary attempt directory was cleaned up while the attempt thread was still
running.

**The failure is independent of this campaign and pre-existing.** The campaign's
changeset contains no Supervisor, observer or journal code and does not touch
the failing test module; the involved code was last changed on 2026-11-06,
2026-11-26 and 2026-11-27, before this branch existed. The same `LockBusy` from
the same raise site had already been recorded at an unrelated head (`6c277f3`,
run `46253350259`) on a *different* test in the same module. Three of the four
matrix legs passed at this head on identical source, which is the signature of an
ordering race rather than a source-dependent defect. The mechanism is a test
readiness probe that treats the visibility of `attempt.json` as proof that the
fence lock has been released, when the fence write happens inside the lock.

Nothing was suppressed, retried, relaxed or repaired: no assertion changed, no
timeout raised, no retry added, no production behaviour modified, and no cleanup
flag used to hide the secondary error. The evidence, the attribution argument and
the narrowly scoped follow-up specification are in
[the hosted CI triage record](performance-harness-reliability-002-hosted-ci-triage-20261130.md).
No Antigravity Research 003 artifact was found anywhere in the laboratory
private-evidence tree, so that interrupted investigation is treated as
incomplete and no conclusion here rests on it; the only Antigravity campaign
present is Research 004, which concerns the unrelated Windows process-topology
defect in #215.

Separately, `origin/main` advanced again to `08dafa2` (PR #257) after the first
reconciliation. That was merged into the campaign branch with no conflict
resolution, and PR #251's three measurement projections, its conditions and
comparison records and its qualification report were re-checked and remain
byte-identical to main.

Verification for this triage round, run on the merged tree: the 45 coverage
regressions and the 116 harness tests (1 documented skip), `ruff check` over
`src`, `tests` and `tools`, `reuse lint` compliant across 2414 files, an evidence
regeneration that reproduced the committed file byte for byte (SHA-256
`179f5959f032f0f8bd966b5ba99d38e0c56333b69d358b6294cc4956fa887c0f`), the
`coverage` subcommand exiting 0 on the three preserved projections, and
`python -m build` followed by `tools/audit_repository.py` (`status: passed`, 4832
source files, 365 application-generated fixtures, no application-generated
fixture in the wheel, and no host user path in either archive). No full-suite
benchmark, no emulator, no production Supervisor change and no self-merge was
part of it.

## 13. Final integration reconciliation, and the hosted matrix recovering

`origin/main` advanced to `9dd5bdbe5eef13a57348b9c1f41fff0f776a9b6c` after §12,
carrying Telecommunications 004 (PR #258), the CI performance baseline (PR #259)
and FR-03 Home Organizer (PR #253). It was merged into the campaign branch at
`80321b0` as merge `f37724e`.

One conflict occurred, in the usage ledger `docs/evidence/agent-usage/README.md`,
because both sides had appended entries at the same place. It was resolved by
keeping both sides' entries where they were: no ledger entry was removed,
reordered or reworded, and this campaign's four receipt entries and the three
merged campaigns' entries are all present.

Preserved unchanged, and re-checked against main rather than assumed: PR #251's
three measurement projections, its conditions and comparison records and its
qualification report are byte-identical (`git diff` against `origin/main` is
empty), the `coverage-v1` criterion, per-iteration composition, the twelve
composition regressions, the legacy-metadata refusals and the 45 coverage
regressions are untouched, the hosted-CI triage record and its verbatim
tracebacks are untouched, and the separate Supervisor cancellation-race
investigation specification is untouched. No Supervisor, journal or
failing-test file differs from main.

The hosted matrix at `80321b0` completed with every workflow passing, including
the Linux portable leg that failed at `567af76`. That is a bounded negative
observation, not a fix: between the two heads the only code changes arrived with
main's PR #257 (calendar record lifecycle), and no Supervisor, journal or
`test_supervisor_deterministic_cli` file changed at all, so the readiness race
described in §12 was not addressed. The intermittent failure therefore remains
open under its own investigation and the failing test remains unmodified and
unweakened.

Verification for this round, run on the merged tree `f37724e`: the 45 coverage
regressions and the 116 harness tests (1 documented skip), `ruff check` over
`src`, `tests` and `tools`, `reuse lint` compliant across 2438 files, an evidence
regeneration that reproduced the committed file byte for byte (SHA-256
`179f5959f032f0f8bd966b5ba99d38e0c56333b69d358b6294cc4956fa887c0f`), the
`coverage` subcommand exiting 0 on the three preserved projections, and
`python -m build` followed by `tools/audit_repository.py` (`status: passed`, 4880
source files, 366 application-generated fixtures, no application-generated
fixture in the wheel, and no host user path in either archive). The larger REUSE
and audit counts than in §12 are the three merged campaigns' files. No
full-suite benchmark, no emulator, no measurement repeated, no production
Supervisor change and no self-merge was part of it.

## 14. Third integration reconciliation

`origin/main` advanced again, to `8f72ca601c1ed1e4a84726d8ed530b62d6522b37`,
carrying FR-07 cross-application FF1 (PR #256). It was merged into the campaign
branch at `80321b0` as merge `0ad2039`.

One conflict occurred, in the same usage ledger, for the same reason: both sides
had appended entries at the same place. It was resolved the same way, by keeping
both sides' entries where they were. The resolution adds twelve lines and removes
none, so no ledger entry was removed, reordered or reworded.

Preserved unchanged, and re-checked against main rather than assumed: PR #251's
three measurement projections, its conditions and comparison records and its
qualification report are byte-identical (`git diff` against `origin/main` is
empty for all of them), the `coverage-v1` criterion, per-iteration composition,
the twelve composition regressions, the legacy-metadata refusals and the 45
coverage regressions are untouched, the hosted-CI triage record and its verbatim
tracebacks are untouched, and the separate Supervisor cancellation-race
investigation specification is untouched. The only file the new main touched
under `src/deskmate_formats/supervisor/` is `repository_audit.py`, and that
change arrives from main; `deterministic.py`, `_private_storage.py`,
`deterministic_cli.py` and `test_supervisor_deterministic_cli.py` are byte-for-byte
main's. The coverage evidence file differs from main only because this branch
adds it.

The hosted matrix at `80321b0` passed every workflow, including the Linux
portable leg that failed at `567af76`. That remains a bounded negative
observation, not a fix, for the reason §13 gives: no Supervisor, journal or
failing-test file changed between the failing and passing heads. §8 of the
triage record carries this, and the race stays open under its own follow-up.

Verification for this round, run on the merged tree `0ad2039`: the 45 coverage
regressions, the 116 harness tests (1 documented skip) and FR-07's 20 font
profile tests, `ruff check` over `src`, `tests` and `tools`, `reuse lint`
compliant across 2448 files, an evidence regeneration round trip that reproduced
the committed bytes exactly (SHA-256
`179f5959f032f0f8bd966b5ba99d38e0c56333b69d358b6294cc4956fa887c0f`) leaving the
tree clean, the `coverage` subcommand exiting 0 on the three preserved
projections, and `python -m build` followed by `tools/audit_repository.py`
(`status: passed`, 4900 source files, 368 application-generated fixtures). The
larger REUSE and audit counts than in §13 are FR-07's files. No full-suite
benchmark, no emulator, no measurement repeated, no production Supervisor change
and no self-merge was part of it.
