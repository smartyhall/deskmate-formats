# Portable test optimization 002 — A1 fixture topology

**Status:** complete. The #215 fixture topology is corrected, the contract it
fences is unchanged, and a regression now proves the fixture still detects a live
owner. No production module changed; no skip, broadened verdict or timeout
increase was introduced.
**Date:** 2026-11-29
**Campaign:** `freebuff/portable-test-optimization-002`, base
`97d23df42bc2bd6b9ee35d76a011eca4a5280a3d` (`origin/main`)
**Plan:** [optimisation arms](portable-test-performance-optimization-arms-20261129.md) §2 A1
**Companion:** [A3 — the fixture's `HEAD` resolution](portable-test-optimization-002-a3-head-resolution-20261129.md)
**Prior evidence:** [portable test performance 001](portable-test-performance-001-20261129.md) §4,
[process-tree observation semantics](process-tree-observation-20261127.md)
**Harness:** [`portable-test-performance-harness.md`](portable-test-performance-harness.md)

## 1. Campaign context and conditions

| Item | Value |
| --- | --- |
| Worktree | this campaign's isolated worktree (own index, branch and tree); branch renamed to `freebuff/portable-test-optimization-002` before any edit |
| Base | `origin/main` `97d23df…`, fetched at campaign start; the worktree was already at that revision and clean |
| Interpreter | CPython 3.13.17, system installation `…\Programs\Python\Python313\python.exe` |
| Second interpreter | a disposable `python -m venv --copies` environment in the system temporary directory, matching the campaign procedure's copied environment on this host (the account cannot create symbolic links) |
| Harness | `tools/test_performance.py`, which puts this checkout's `src` first on `sys.path`; the bare `python -m deskmate_formats.perf` form resolves whichever wheel is installed, and this host has another campaign's wheel in site-packages |
| Host | Windows 10 Pro 10.0.19045, 8,588,865,536 bytes of RAM, shared laboratory VM; other campaigns active throughout |
| Full-suite benchmark | not run, per the operator's boundary while other campaigns are active |

No campaign `local-results` environment exists in this checkout. A disposable
copied environment reproduces the launcher topology the campaign interpreter
produces without provisioning a second campaign environment on a shared host.

## 2. What the two interpreters actually create

Both rows use the fixture's own spawner: a process that starts one long-lived
child, records that child's PID, then sleeps. Both were launched from the copied
environment, so the only variable is which interpreter starts the owner.

| Launch | Members found before the kill (depth from the owner) | After the owner is force-terminated | Descendant verdict |
| --- | --- | --- | --- |
| `Scripts\python.exe` of a copied environment | 3 — `2116` (1), `7236` (2, the PID the owner recorded), `5100` (3) | `2116` not-found; `7236` **alive**; `5100` **alive**; a fresh walk from the owner's identifier finds **0** members | `unknown`, reason `scope-loses-orphans`, `stopped()` false |
| base interpreter `…\Python313\python.exe` | 1 — `1408` (1, the PID the owner recorded) | `1408` **alive**; a fresh walk finds **1** member | `alive`, `stopped()` false |

Reading the first row: starting the copied environment's `Scripts\python.exe`
adds an interpreter level, so the process the test called the owner sits one level
above the process that runs the spawner and the recorded child sits one level
below it. When the top of the chain is force-terminated, the level that ran the
spawner disappears while its own descendants keep running. The survivors are
genuinely alive — `process_status` reports `alive` for both 0.8 s after the kill —
but nothing in the process table carries the owner's identifier as their parent
any more, so the walk cannot reach them and `unknown` is the correct verdict.

That is the whole of #215. The fixture asserted the direct-child topology a system
interpreter produces while the campaign interpreter produced a chain, and
`unknown` was then correct **for what the fixture had built**. The defect was in
the fixture, not in the conservative contract.

## 3. The correction

`tests/portable/test_supervisor_process_tree.py` now names the interpreter the
fixture starts:

```python
FIXTURE_INTERPRETER = getattr(sys, "_base_executable", None) or sys.executable
```

It passes that interpreter as both the owner's and the child's, and the owner
records the child's PID instead of the word `spawned`. The test therefore asserts
the topology before it asserts the contract:

```python
self.assertEqual(process_tree.live_pids(claim).pids, (child,),
                 "the owner must have exactly one reachable direct child")
```

The note beside the constant records which topology is asserted and why it differs
by interpreter, as the plan required.

The three properties the plan required:

1. **No skip, both interpreters.** 13 tests pass under the system interpreter and
   under the copied environment's interpreter (10.551 s and 12.016 s), with the
   same two POSIX-only skips a Windows host has always produced.
2. **The assertion still fails if the owner is left live.** A new test,
   `test_a_living_owner_is_never_read_as_stopped`, spawns the same fixture and does
   **not** kill the owner: it requires the owner verdict to be `alive`, the
   descendant verdict `alive`, the single reachable child to be the recorded one,
   and `stopped()` false. That is exactly the outcome the kill in the neighbouring
   test changes, so the fixture demonstrably notices a running owner.
3. **`unknown` is untouched.** No production line changed.
   `test_a_grandchild_behind_a_dead_parent_is_not_proof_of_absence` still requires
   `descendants != "stopped"` and `stopped()` false for a member the walk cannot
   reach, so unobservable termination remains unknown rather than successful.

## 4. Controls that show the assertions still bite

Both controls ran against the same production code; only the fixture differed. The
transcripts are private evidence; the outcomes are reproduced here.

| Control | Setup | Result |
| --- | --- | --- |
| Pre-change fixture, copied-environment interpreter | the file at `97d23df`, unchanged | `AssertionError: 'unknown' != 'alive'` — #215 reproduced |
| Revised fixture, extra level forced back in | same file with `FIXTURE_INTERPRETER = sys.executable` | fails on the topology assertion, not on the contract: walk `(3512, 5824, 6600)` versus the single recorded child `(5824,)` |

The second control is the one that matters for review: an interpreter level
reappearing would now fail by name and shape, rather than being silently accepted
as a lossy scope.

## 5. Measured before/after

| Arm | Workload | Tests | Suite wall | Host CPU mean | Comparable |
| --- | --- | --- | --- | --- | --- |
| Before, module | `test_supervisor_process_tree` | 12 | 7.497 s | not sampled per run | no — different workloads |
| After, module | same module | 13 | 10.419 s | not sampled per run | no — one added test |
| Before, shared test | `test_an_owner_that_exited_still_reports_a_living_descendant` | 1 | 889 ms | 66.2 % | **no** |
| After, shared test | same test | 1 | 800 ms | 38.5 % | **no** |

`compare` refuses both pairs and says why: the module arms differ in workload, and
the single-test arms differ by 27.7 points of mean host CPU. The −89 ms delta is an
**observation**, not a speedup, and no conclusion here rests on it. A1 is a
correctness change: under a campaign interpreter the fixture now creates one fewer
interpreter level, which is a process-count observation rather than a duration
claim.

Instrumentation for these runs: `--profile focused`, `--sample-interval 2`, no
`--trace-processes` and no per-test host sampling. The counts are module-scoped;
nothing here is a suite-wide result.

## 6. Verification

| Check | Outcome |
| --- | --- |
| `test_supervisor_process_tree`, system interpreter | 13 tests, OK, 2 POSIX skips |
| `test_supervisor_process_tree`, copied-environment interpreter | 13 tests, OK, the same 2 skips |
| Pre-change control | 1 failure, `'unknown' != 'alive'` (#215) |
| Forced-extra-level control | 1 failure on the topology assertion |
| `test_task_fixture_isolation` | 4 tests, OK |
| `test_repository_audit` | 38 tests, OK |
| `ruff check src tests tools` | all checks passed |
| `reuse lint` | 2 319 / 2 319 files compliant |

## 7. Limits

- **Host was busy.** Every duration is an observation under the stated conditions;
  the A1 pairs are explicitly not comparable.
- **Private evidence.** Harness JSON reports and control transcripts contain process
  identifiers, temporary paths and interpreter paths, so they stay outside Git.
- **Nothing here is a suite-wide claim.** One module was measured; the full portable
  suite was not run while other campaigns were active.
- **Arm A2 is not started.** It was sequenced after A1 and remains open.

## 8. Remaining work

1. **A2** — reusable immutable environment preparation for `test_campaign_env`, now
   unblocked, with its own before/after pair and a content-addressed cache.
2. **A4** — the separately reported owner-termination failure, which is a different
   defect from #215 and was not reproduced by any measurement in this campaign.
