# Quiet-host portable performance qualification 001

Status: **measurement campaign, characterization baseline**. Three recorded
instrumented full-suite runs at `cddb7ef39c9e` on a host that passed the quiet
gate. Four of the plan's six acceptance conditions hold for every recorded
iteration; `host.sampling.complete` holds for iteration 2 only, so the sixth —
the comparison gate — fails, and the campaign does **not** produce a
comparison-eligible pair. That failure is
recorded here by name, with its cause measured, and no gate was changed to
obtain a different reading. No production or harness code was modified.

This campaign implements
[the quiet baseline qualification plan](quiet-baseline-qualification-plan-20261127.md)
(the gates are that document's §4, unchanged) using
[the integrated harness](portable-test-performance-harness.md) reported in
[portable test performance 001](portable-test-performance-001-20261129.md).

## 1. What was done, and what was not

Done: a quiet-gate observation; a campaign-owned interpreter environment; a
freshly built wheel from the measured checkout; an explicit parent/child import
origin qualification; one discarded warm-up full-suite run; three recorded
instrumented full-suite runs; the plan's before/after comparison; and this
report with sanitized evidence and usage receipts.

Not done: no optimization was implemented, no qualification gate or harness
tolerance was changed, no production file was touched, no test was skipped or
re-labelled, and no hosted CI job was polled. The campaign does not merge
itself.

## 2. Measured identity

Every value below is read from the run reports' own `meta` blocks or from the
campaign's identity probe, not from a branch name.

| Item | Value |
| --- | --- |
| Revision | `cddb7ef39c9e6aeb86993797beaef241b095ff94` (branch `freebuff/quiet-host-performance-qualification-001`) |
| Working tree | clean, `dirty: false`, 0 untracked files, 0 untracked bytes, `source.complete: true`, `state: stable` |
| Worktree digest | `6e340b9cffb37a989ca544e6bb780a2c78901d3fb33738768511a30617afa01d` (identical before and after every run) |
| `source_changed` | `false` in all three recorded runs |
| Interpreter | CPython 3.13.17, `AMD64`, campaign venv created with `--copies` |
| Wheel | `deskmate_formats-0.1.0.dev0-py3-none-any.whl`, 628 681 bytes, sha256 `cec70d8fdcfecdd055974f057b706b3803d14eb0ffb89156923e859cbf7ed931` |

### 2.1 Content equality of the three copies on this host

sha256 over every regular file's relative path and bytes, excluding
`__pycache__`:

| Copy | Digest | Files |
| --- | --- | --- |
| Checkout `src/deskmate_formats` | `730600dc951f09b66e06c8f5374491725da9581e2537918ee12696e3179f091e` | 280 |
| Campaign venv `Lib/site-packages/deskmate_formats` (the wheel) | `730600dc951f09b66e06c8f5374491725da9581e2537918ee12696e3179f091e` | 280 |
| Machine-wide `…\Programs\Python\Python313\Lib\site-packages\deskmate_formats` | `f33c65233c46b2d8301c276411ebc5d127d8853d9e57b37f9117bc70b9dd0f30` | 220 |

The campaign copy is byte-identical to the measured checkout. The machine-wide
copy is **not**: it holds 220 files and is missing 60 that the checkout has
(including `addressbook/multicontact.py`, `automation/`, and `campaign_env/`).
That is the hazard behind PR #249, and it is live on this host: any child that
resolved the machine-wide installation would have executed a different, older
revision while the parent ran the checkout.

### 2.2 What the runner and its children actually import

| Process | Interpreter | Origin | Verdict |
| --- | --- | --- | --- |
| Harness runner under `tools/test_performance.py` | campaign venv `python.exe` | checkout `src/deskmate_formats`; `source_index: 1`, `source_first: true`, `source_first_certain: true`, `source_scope_gaps: []`, `matches_source: true` | measured revision |
| Same interpreter without the wrapper's `sys.path` insert | campaign venv `python.exe` | venv `site-packages` = digest above | measured revision by content |
| Isolated child, `python -I -c "import deskmate_formats"` | campaign venv `python.exe` (`sys.flags.isolated: true`, `path0` = the stdlib zip) | venv `site-packages` = digest above | measured revision by content |
| Suite children | `sys.executable`, i.e. the campaign venv | as above | measured revision by content |

Three facts make this a qualification rather than an assumption:

1. The harness itself reports `matches_source: true` and `source_first: true`
   with no scope gaps in every recorded run, so the **parent** ran the checkout.
2. `-I` cannot be steered by `PYTHONPATH` or activation, so the child's origin
   was verified by executing the child and reading `deskmate_formats.__file__`.
   It resolves the campaign venv, whose package content is byte-identical to
   the checkout — the child's revision is provable by content equality rather
   than by path adoption (#207).
3. The suite spawns interpreters as `sys.executable`, never as a bare `python`
   from `PATH`. That was verified in the tests' source and is consistent with
   the run reports (11 836 recorded spawns, 618 of them Python, in each run).
   This matters because the venv was invoked by absolute path with **no**
   activation: `PATH` did not contain the venv, so a bare `python` would have
   resolved the machine-wide interpreter and its 220-file copy.

One fixture deliberately uses a different interpreter:
`tests/portable/test_supervisor_process_tree.py` names
`sys._base_executable` (here the machine-wide `…\Python313\python.exe`) so the
synthetic owner has one child rather than an extra interpreter level (#215).
Its children run an inline script that imports only `os`, `subprocess`, `sys`
and `time` and then sleeps; they never import `deskmate_formats`, so that
fixture cannot expose the older copy. The exemption is stated rather than
generalized: a future test that imports the package from that interpreter would
break this qualification.

## 3. Host and the quiet gate

Shared laboratory VM: Windows 10 Pro 10.0.19045, 6 logical CPUs (Intel64
Family 6 Model 44 Stepping 2), 8 588 865 536 B RAM.

The gate was taken **before** any environment work or measurement, with no
other campaign running:

| Observed (300 s, 56 samples, 12:38:38–12:43:36Z) | Value | Provisional gate | Result |
| --- | --- | --- | --- |
| CPU total mean | 3.96 % | ≤ 20 % | pass |
| CPU total max | 10.1 % | ≤ 50 % | pass |
| CPU total min | 2.17 % | — | — |
| Background activity | ≈ 0.24 of 6 CPUs | ≤ 2 CPUs | pass |
| Processes resident | 227–236 | — | recorded |
| Available RAM, minimum | 2 392 559 616 B of 8 588 865 536 B | — | recorded |
| Endpoint scan | Defender quick scan finished 11:32:59Z, none in progress; `MsMpEng.exe` resident | none pending | pass |

Resident long-lived Python processes from earlier sessions were present
throughout; their aggregate contribution is inside the measured idle mean. The
gate is a measurement of the host, not a claim that the host was empty.

During the runs the same host carried the suite itself: mean 22.25 / 23.00 /
22.76 %, i.e. a spread of 0.75 points against the plan's 15-point tolerance.

## 4. Environment provisioning

- Campaign environment: `local-results/campaign-envs/quiet-host-001/venv`,
  created with `py -3.13 -m venv --copies` (copies, because this unprivileged
  account cannot create symbolic links — the same constraint recorded for
  #215).
- Wheel built offline inside that venv from the measured checkout, then
  installed into it. The suite's runtime dependencies were copied from an
  existing campaign environment on this host (read-only; no tools environment
  exists here and no index is reachable).
- Build-only tooling (`setuptools`, `wheel`, `_distutils_hack`,
  `distutils-precedence.pth`) was **removed** after the build. It is not a test
  dependency, and its `.pth` installs a `sys.meta_path` finder that made
  `package.source_scope_gaps` report `meta-path-finder` and failed two
  `PackagePathOrderingTests`. Removing it restored the harness's own view of
  path ordering instead of suppressing the check.

Four environment defects were found by running the suite and each was fixed in
the environment, never in the tests (the affected runs are preserved privately
as excluded arms):

| Defect | Symptom | Runs affected |
| --- | --- | --- |
| `jsonschema` absent | 18 `PackageNotFoundError` errors | warm-up |
| `Pillow` absent | one test module failed to import; 20 tests undiscovered (2060 of 2080) | warm-up |
| `_distutils_hack` finder | 2 `PackagePathOrderingTests` failures | warm-up |
| `attr` absent | 59 `ModuleNotFoundError` errors | excluded `partial-env` arm |
| `reuse`, `ruff`, `click` absent | 4 editing/timeout failures (`'blocked' != 'completed'`, one `KeyboardInterrupt not raised`) | excluded `missing-dev-tools` arm |

After the fixes, the four previously failing editing/timeout tests and 39
targeted harness/Pillow tests passed before the recorded sequence started.

## 5. Protocol, and its documented deviations

Warm-up: one discarded full-suite run (846.4 s, 2060 tests) so import and
template construction do not land in iteration 1.

Each recorded iteration, from the checkout root with `PYTHONPATH` unset:

```console
local-results/campaign-envs/quiet-host-001/venv/Scripts/python.exe \
  tools/test_performance.py run --profile portable --source . \
  --label quiet-baseline-iter<N> --repeat 1 \
  --trace-processes --trace-git-commands --sample-interval 5 \
  --json-out <private>/baseline-<N>.json \
  --public-out <private>/baseline-<N>.public.json \
  --summary-out <private>/baseline-<N>.summary.json \
  --md-out <private>/baseline-<N>.md
```

Deviations from the plan's §3 command line, all deliberate:

1. **Three separate `--repeat 1` invocations instead of one `--repeat 3`.**
   The plan's comparison gate reads the first and last *iteration reports*, and
   the harness writes one report per invocation; separate invocations give each
   iteration its own report, host summary and identity block. Cost: the plan's
   in-process cross-iteration cache carryover is lost, so later iterations do
   not benefit from earlier ones. This is stated rather than hidden, and the
   matched control in §8 is measured under exactly this protocol.
2. **No shell activation.** The venv interpreter was called by absolute path.
   Consequence analysed in §2.2 and mitigated by the suite's use of
   `sys.executable`.
3. **Dependencies copied from a donor campaign environment** rather than
   installed from an index.
4. **Build-only tooling removed** after the wheel build (§4).

One incident: the shell wrapper that sequenced the runs was restarted at
14:16:21Z while run 1 was executing. The running harness is a separate process;
run 1 continued, finished at 14:22:43Z, and its own pre/post source identity is
identical. No measurement was interrupted or resumed.

## 6. The three recorded runs

| | Iteration 1 | Iteration 2 | Iteration 3 |
| --- | --- | --- | --- |
| Start (UTC) | 13:59:42 | 14:22:46 | 14:46:10 |
| Finish (UTC) | 14:22:43 | 14:46:06 | 15:09:51 |
| Suite wall | 1380.056 s | 1399.866 s | 1421.484 s |
| Harness total | 1381.398 s | 1401.264 s | 1423.074 s |
| Discovered / executed | 2080 / 2080 | 2080 / 2080 | 2080 / 2080 |
| Success / skipped | 2017 / 63 | 2017 / 63 | 2017 / 63 |
| Failures / errors | 0 / 0 | 0 / 0 | 0 / 0 |
| `suite_errors` | 0 | 0 | 0 |
| `successful` | true | true | true |
| Host CPU mean / max / min | 22.25 / 50.87 / 5.02 % | 23.00 / 80.26 / 3.63 % | 22.76 / 61.92 / 0.62 % |
| Host samples / expected | 276 / 278 | 280 / 281 | 284 / 286 |
| `host.sampling.complete` | **false** | true | **false** |
| Tracer bookkeeping | 1.279 s | — | 1.336 s |
| Traced events | 23 470 | 23 470 | 23 470 |
| Git calls / spawns | 11 160 / 11 836 | 11 160 / 11 836 | 11 160 / 11 836 |

Outcomes are identical test-for-test across the three runs: 2080 common
identities, no identity only in one run, no new failure or error, and the same
63 skips. Traced Git calls and process spawns are *exactly* equal, which is a
stronger statement than matching outcomes: the workload's shape is
deterministic; only its duration is not.

## 7. Acceptance gates (plan §4, unchanged)

| Gate | Iter 1 | Iter 2 | Iter 3 | Reading |
| --- | --- | --- | --- | --- |
| `meta.source.complete`, `untracked_digest` present, `untracked_truncated` false, no refusal | pass | pass | pass | satisfied |
| `meta.source_changed` false; identical before/after identity | pass | pass | pass | satisfied |
| `package.matches_source` and `package.source_first` true | pass | pass | pass | satisfied |
| Host sampling complete and CPU mean inside the quiet band (spread ≤ 15 points) | **fail** | pass | **fail** | **failing dimension: `host.sampling.complete`** |
| Identical workload identity set, no new failure or error | pass | pass | pass | satisfied |
| `compare` first vs last: every qualification dimension matched | **fail** | — | **fail** | fails only through the `host` dimension |

### 7.1 The failing dimension, named

`host.sampling.complete` is `false` for iterations 1 and 3 and `true` for
iteration 2. The cause is arithmetic, not missing coverage:

| | Iter 1 | Iter 2 | Iter 3 |
| --- | --- | --- | --- |
| Samples | 276 | 280 | 284 |
| `expected_at_least` = `int(wall/5)+2` | 278 | 281 | 286 |
| Shortfall | 2 | 1 | 2 |
| First→last sample span | 1381.0 s | 1399.99 s | 1421.0 s |
| Span ÷ wall | 1.0007 | 1.0001 | 0.9997 |
| Median / max gap between samples | 5.0 / 6.0 s | 5.0 / 7.0 s | 5.0 / 8.0 s |
| Mean excess per sample over 5 s | 21.8 ms | 17.9 ms | 21.2 ms |
| CPU samples with no value | 1 | 1 | 1 |

The samples cover the whole run — start to finish, no gap beyond 8 s — but the
expectation assumes a sample costs nothing, while each costs ~20 ms plus the
Windows timer's granularity. Over ~280 samples that is the 1–2 sample shortfall
that flips the flag. The rule is what failed, and the gate is reported as failed
per the plan's instruction rather than re-read as a pass. Correcting the
expectation is proposed as separate, reviewed work in §11; it is not done here,
because doing it in the campaign that it would unblock is exactly the
gate-weakening this campaign was told to avoid.

## 8. Matched control: what three identical-revision runs can and cannot resolve

Same revision, same interpreter, same host, same instrumentation flags, no code
change between arms. This is the campaign's matched control, and it is the only
sound basis for reading the run-to-run delta:

| | Value |
| --- | --- |
| Suite wall | 1380.056 → 1399.866 → 1421.484 s |
| Range | 41.43 s = **3.00 %** |
| Shape | monotonic increase, ≈ +1.4 % then +1.5 % |
| Per-test │Δ│, 1→2 | median 0.185 ms, p95 119.6 ms, max 10.35 s, 12 tests > 1 s |
| Per-test │Δ│, 2→3 | median 0.219 ms, p95 148.0 ms, max 7.68 s, 19 tests > 1 s |
| Tests faster / slower / unchanged, 1→3 | 873 / 1144 / 63 |
| Sum of increases / decreases, 1→3 | +66.8 s / −25.3 s |

With no code change at all, the suite became 41.4 s slower from first to last
run. So on this host a sequential A/B cannot resolve anything smaller than
about 3 %, and a 41 s "improvement" between two sequential arms would be
indistinguishable from chronology. This is why the campaign makes no speedup
claim and why §11 ranks interleaving above any single optimization.

**Instrumentation versus genuine change.** The three runs used identical flags,
so a difference *between* them cannot be instrumentation. The tracer's own
recording cost is 1.279 / — / 1.336 s, i.e. 0.09 % of wall, over 23 470 events;
the harness labels this a lower bound (it excludes the wrapper call and the
retained events). The total cost of tracing relative to an uninstrumented run
was **not** measured in this campaign and remains unknown; establishing it needs
a matched uninstrumented control, which is a separate campaign.

## 9. Preserved reliability findings

**Supervisor cancellation `LockBusy`.** Searched for in all four full-suite
passes (warm-up and the three recorded runs), in both the logs and the raw
reports: **no occurrence**. The primary-keyword search covered `LockBusy` and
`event journal is busy`; the count is zero everywhere. This is a bounded
negative observation for this host, this revision and these four passes. It is
not a fix, and the hosted Ubuntu `LockBusy` failure recorded in the Portable
Test Optimization 002 ledger remains open evidence under its own investigation.
Nothing in this campaign changed locking or cancellation behaviour.

**No intermittent failure appeared in a recorded run.** Every failure and error
anywhere in the campaign belonged to an environment defect listed in §4, was
diagnosed from its own message, was fixed in the environment, and was re-verified
before the recorded sequence. No failure was edited out of a report, skipped by
selector, or retried until it passed. The excluded arms are preserved privately
with their full reports so the before/after of each fix is checkable.

## 10. Comparison eligibility

| Pair | Comparable | Dimensions matched | Blocking dimension |
| --- | --- | --- | --- |
| iteration 1 → 3 (the plan's first/last pair) | **false** | 9 of 10 | `host: unknown` |
| iteration 2 → 3 | **false** | 9 of 10 | `host: unknown` |
| iteration 1 → 2 | **false** | 9 of 10 | `host: unknown` |

Schema, workload, repetitions, outcomes, interpreter, platform, source,
package and instrumentation are *matched* in every pair. Only `host` is
`unknown`, because at least one run in each pair under-covered its own expected
sample count per §7.1.

Consequently: the three runs qualify **individually** as characterized
full-suite measurements — revision, imported package, interpreter, host band,
workload identity and outcomes are all bound and reproducible — and the suite
they describe is the measured revision's portable suite. The campaign does
**not** produce a comparison-eligible before/after pair under §4's final gate,
so it cannot serve as the "before" of an optimization claim as it stands. The
41.4 s spread is a matched-control observation, not a performance result.

## 11. Recommended next priorities

Ranked by what unblocks the most measurement for the least risk.

1. **Fix the host-sampling completeness accounting (harness, small).** Record
   attempted samples, or derive the expectation from observed coverage instead
   of `int(wall/interval)+2`, so a run whose samples span the entire wall is not
   flagged for ~20 ms of per-sample cost. Evidence: 2 of 3 fully covering runs
   were flagged; coverage 99.97–100.07 %; shortfall 1–2 samples against ~280.
   This is the only thing standing between this campaign and a comparison-
   eligible pair, which is precisely why it must be a separate, reviewed change
   and not a campaign-local adjustment.
2. **Interleave the arms of any A/B instead of running them back to back.**
   The matched control shows 3.00 % monotonic drift with zero code change; an
   A/B/A/B sequence on the same host separates an arm effect from chronology,
   and sequential arms need a delta far above 41 s to mean anything. A cheaper
   substitute, if interleaving is impractical: require the A/B delta to exceed
   the matched-control band and publish the pair's spread beside it.
3. **Batch the Git read path — still the largest single lever.** Suite-wide this
   revision makes 11 160 Git calls whose call duration sums to 925 s across a
   1421 s suite (about 83 ms per call), concentrated in `cat-file` 3 251
   (29.1 %), `ls-tree` 1 253 (11.2 %), `symbolic-ref` 1 151 (10.3 %),
   `rev-parse` 923, `show-ref` 887 and `config` 824. That is the plan §5
   candidate list, now with a whole-suite baseline and a deterministic call
   count (exactly 11 160) to measure against: the call count is the primary
   evidence, and wall time must be read against §8's band.
4. **Target the Supervisor live-bridge tests first.** `test_supervisor_editing`
   (348.4 s over 13 tests) and `test_supervisor_s2_live` (299.5 s over 13) are
   the two heaviest modules; their longest tests (`…installed_source_pin…`
   132.5 s with 1 682 Git calls, `…live_profile_and_all_grants…` 111.5 s with
   1 301) combine the Git read path with the most spawns, so a batching change
   has its largest and most attributable effect there.
5. **Do not chase `test_supervisor_timeouts` or the smaller modules yet.**
   They are heavy (114.0 s over 8 tests) but their cost is dominated by real
   timeouts rather than by removable calls; optimizing them risks changing what
   the tests prove.

## 12. Published evidence

Sanitized, from the harness's own `--public-out` projection and the campaign's
analysis (no host paths, no private directories):

- [`quiet-host-001-iteration-1.public.json`](../evidence/quiet-host-001-iteration-1.public.json),
  [`…-2`](../evidence/quiet-host-001-iteration-2.public.json),
  [`…-3`](../evidence/quiet-host-001-iteration-3.public.json) — the three run
  projections: per-test wall, CPU, spawns and Git commands, host samples,
  identity and environment.
- [`quiet-host-001-conditions-20261129.json`](../evidence/quiet-host-001-conditions-20261129.json)
  — quiet gate, host facts, identity digests, wheel hash, environment, protocol
  and the per-run gate readings.
- [`quiet-host-001-comparison-20261129.json`](../evidence/quiet-host-001-comparison-20261129.json)
  — the three pairwise comparisons with every qualification dimension, totals,
  deltas and warnings.

Private originals, outside Git: the raw run JSON, logs and markdown per run;
the discarded warm-up and the two excluded arms with their reports; the quiet
gate samples and Defender probe; `run_baseline.sh`, `host_probe.py`,
`verify_identity.py`, `extract_gates.py` and `analyze_campaign.py`. The
campaign registry entry, worktree path and donor-environment path stay private.

## 13. Limits and non-goals

- One host, one operating system, one interpreter: Windows 10, CPython 3.13.17,
  6 vCPUs. POSIX behaviour is unmeasured here.
- The child-identity qualification is by **content equality** (a wheel whose
  bytes match the checkout), not by #207's path adoption. It is valid because
  every suite child is `sys.executable` inside a campaign-owned environment;
  the machine-wide copy on this host still differs (220 files) and any future
  bare-interpreter spawn would reintroduce PR #249's hazard.
- Tracing overhead relative to an uninstrumented suite is unknown (§8).
- The comparison is not eligible (§7, §10). Nothing here is a speedup or
  slowdown claim for any test, module or the suite.
- No optimization, no gate change, no harness change, no production change.
