# Portable test optimization 002 — A3 the fixture's `HEAD` resolution

**Status:** investigation complete. The `rev-parse HEAD` in `TaskRepo.commit()` is
required work, not a redundant read, so nothing was removed. The conclusion is
recorded with the code-path argument, the traced call counts and a measured call
cost. No production module changed.
**Date:** 2026-11-29
**Campaign:** `freebuff/portable-test-optimization-002`, base
`97d23df42bc2bd6b9ee35d76a011eca4a5280a3d` (`origin/main`)
**Plan:** [optimisation arms](portable-test-performance-optimization-arms-20261129.md) §2 A3
**Companion:** [A1 — fixture topology](portable-test-optimization-002-a1-fixture-topology-20261129.md)
**Prior evidence:** [portable test performance 001](portable-test-performance-001-20261129.md) §6
(the Git-call inventory this item came from)
**Harness:** [`portable-test-performance-harness.md`](portable-test-performance-harness.md)

## 1. Conditions

| Item | Value |
| --- | --- |
| Branch and base | `freebuff/portable-test-optimization-002` from `origin/main` `97d23df…` |
| Interpreter | CPython 3.13.17, system installation; no campaign environment was provisioned |
| Harness | `tools/test_performance.py` (this checkout's `src` first on `sys.path`) |
| Host | Windows 10 Pro 10.0.19045, 8,588,865,536 bytes of RAM, shared laboratory VM |
| Concurrency | other campaigns active; host CPU mean 42.58 % (range 40.05–44.53) during the traced pair, 247–251 host processes |
| Full-suite benchmark | not run, per the operator's boundary while other campaigns are active |

## 2. What the fixture actually does

`TaskRepo.commit()` stages an optional value and then:

```python
self.git("commit", "-q", "--allow-empty", "-m", "Synthetic task revision")
return self.head()          # git rev-parse HEAD
```

There is exactly one `rev-parse` per commit and no other `rev-parse` anywhere in
the fixture: `_build_template` issues one to establish the trust anchor, `head()`
issues one, and production `supervisor/task_git.py` issues none.

The traced counts confirm the arithmetic rather than the earlier characterisation.
Over two instrumented iterations of `test_supervisor_task_git` (10 records, 266 Git
calls), `rev-parse` and `commit` appear in equal number in **every** record:

| Record | `commit` | `rev-parse` |
| --- | --- | --- |
| `test_pinned_bytes_and_instruction_digest`, iteration 0 | 3 | 3 (2 commits + the per-process template anchor) |
| `test_reject_force_moved_branch_and_abbreviated_hash`, iteration 0 | 2 | 2 |
| `test_reject_untrusted_branch_and_origin`, iteration 0 | 1 | 1 |
| `test_unsafe_paths_blob_modes_and_oversize`, iteration 0 | 4 | 4 |
| iteration 1, the same four tests | 9 | 9 |
| **total** | **19** | **19** |

The plan's figure — "24 of the 28 `rev-parse` calls are that pattern" — reconciles
as *one necessary resolution per committed revision*, not as a duplicated read: 28
commits produce 28 `rev-parse` calls. There is no earlier `HEAD` read for a second
one to duplicate. The fixture never caches or re-derives the tip, so the read is
neither a stale-cache guard nor an identity check; it is the only observation that
reports the identifier the commit just created.

## 3. Why it cannot be removed without weakening the fixture

**The value is consumed.** Every call site takes `commit()`'s return value and
passes it on as the pinned commit: `discover(commit, …)`, queue decisions, bridge
requests, editing candidates, timeout fixtures and the isolation tests all pin the
exact object the commit created (`test_supervisor_task_git`,
`test_supervisor_task_queue`, `test_supervisor_bridge`, `test_supervisor_editing`,
`test_supervisor_task_http`, `test_supervisor_task_cli`,
`test_supervisor_task_deterministic`, `test_supervisor_deterministic_cli`,
`test_supervisor_timeouts`, `test_supervisor_s2_live`). Returning anything else —
the pre-commit tip, a tree, a branch name — would break the contract those callers
rely on.

**No in-band alternative exists.** Each was checked rather than assumed:

| Alternative | Finding |
| --- | --- |
| Read the identifier from `git commit`'s own output | `git commit` has no machine-readable result. `-q` prints nothing at all (stdout empty, verified in a throwaway repository), and `--porcelain` selects the format of the *status* it displays before committing, not of the result: a `--porcelain` commit also printed nothing |
| Parse the default summary line | with `-q` dropped, `[main (root-commit) 1a2b3c4] …` carries an abbreviated id whose length is configuration-dependent and whose text is localized; it would still need a second call to expand to a full object id |
| Read the loose ref file directly | a second, unchecked notion of `HEAD` that assumes Git's file ref backend, in a fixture whose entire purpose is to produce real Git objects for the Supervisor to verify |
| Create the commit with `commit-tree` and `update-ref` | three processes (`write-tree`, `commit-tree`, `update-ref`) where the fixture spends two, and the fixture would stop exercising `git commit` |

## 4. Measured cost of the call

Bounded direct timing of the fixture's own methods in its own clone, on the same
host window:

| Call | Count | Median | Mean | Min–max |
| --- | --- | --- | --- | --- |
| `rev-parse HEAD` | 20 | 78.4 ms | 81.2 ms | 76.0–121.3 ms |
| `rev-parse HEAD`, second pass | 20 | 79.2 ms | 78.7 ms | 75.7–82.0 ms |
| empty `commit()` (commit + resolution) | 5 | 287.8 ms | 406.4 ms | 254.7–703.7 ms |
| `hash-object` of 48 bytes | 10 | 163.4 ms | 178.6 ms | 155.7–258.1 ms |

In situ, the same module recorded 266 Git calls and 23.796 s of summed call
duration (mean 89.5 ms per call) across a 24.564 s suite wall, so the 19
resolutions in that run are ≈ 1.5 s of summed call duration. That is a **ceiling**
for this item, not a saving: it is the cost of work every caller needs, measured
under the stated contention, and it is not available by removing the read.

### Matched A/A control

Two identical traced runs of the same revision, same instrumentation
(`--trace-processes --trace-git-commands`, two iterations, `--sample-interval 2`,
no per-test host sampling), run back to back:

| Quantity | Arm 1 | Arm 2 | Delta |
| --- | --- | --- | --- |
| Suite wall | 24.564 s | 24.300 s | −0.264 s (−1.1 %) |
| Records | 10 | 10 | — |
| Git calls | 266 | 266 | 0 |
| `rev-parse` | 19 | 19 | 0 |
| `commit` | 19 | 19 | 0 |
| Summed Git call duration | 23.796 s | 23.541 s | −0.255 s |
| Hook bookkeeping | 0.0350 s | 0.0360 s | +0.001 s |
| Events recorded | 532 | 532 | 0 |
| Host CPU mean (min–max) | 42.58 % (40.05–44.53) | 42.58 % (34.31–48.84) | 0.00 points |
| Available memory mean | 1,235,903,829 B | 1,243,348,173 B | +7.4 MB |

The workload-independent quantities are identical, which is what a control should
show; the 1.1 % wall difference bounds this module's resolution on this host. That
bound is also the honest limit on any claim about a one-process-per-commit change
in this fixture: it would sit inside the noise of a module whose cost is dominated
by `cat-file`, `config` and `symbolic-ref` traffic.

## 5. Conclusion

**Kept, with the reason recorded.** `TaskRepo.commit()`'s `HEAD` resolution is the
read that produces the value every caller pins. It is not a duplicate of an earlier
read and not a guard that could be dropped: removing it would either return a wrong
identifier or replace one Git-guaranteed observation with a fragile parse or a
direct ref-file read. The plan's own acceptance rule applies — "a removed guard is a
worse outcome than an unreduced count" — and §6 of the 001 report already recorded
this item as measured but not implemented.

Every call site's returned value, the equal `commit`/`rev-parse` counts per record
and the absent machine-readable commit result together establish that the call is
load-bearing. Nothing was changed, so no before/after pair can exist for it; the
matched A/A control above is the measurement this item supports.

## 6. Reliability observation — cancellation lock contention

The integration campaigns reported intermittent deterministic-cancellation
`LockBusy` failures. **None occurred during this campaign's focused work**: every
execution listed in the completion receipt completed with its recorded outcome, and
no `LockBusy`, lock acquisition failure or cancellation error appeared in any run,
including the three instrumented runs and the six process-tree module runs.

This is a negative observation over a small window, not evidence that the defect is
absent. Nothing in the locking or cancellation path was changed, and no production
behaviour was altered to work around it.

## 7. Limits

- **Per-subcommand timing is not recorded.** The harness attributes call counts per
  Git subcommand but durations only per record, so the split between `rev-parse` and
  `cat-file` time rests on the direct microbenchmark, not on the traced run.
- **Host was busy.** Every duration is an observation under the stated conditions;
  the microbenchmark and the traced runs were taken in different minutes.
- **The earlier figures came from a different workload shape** (three iterations,
  one interpreter, a campaign-owned environment); the counts here are from two
  iterations and are not merged with them.
- **The theoretical saving is not a plausible change.** §4 prices the call only to
  show that the ceiling is small relative to the alternatives' fragility.
- **Scope.** One module was measured; nothing here is a suite-wide result, and Arm B
  (production blob batching) was not started.
