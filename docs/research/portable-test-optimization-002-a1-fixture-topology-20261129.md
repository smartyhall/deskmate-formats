# Portable test optimization 002 — A1 fixture topology

**Status:** complete, with the review-correction round applied. The #215 fixture
topology is corrected, the contract it fences is unchanged, a regression proves
the fixture still detects a live owner, and a second regression proves its PID
marker is published atomically. No production module changed; no skip, broadened
verdict or timeout increase was introduced.
**Date:** 2026-11-29
**Campaign:** `freebuff/portable-test-optimization-002-20261129`, branch
`freebuff/portable-test-optimization-002`. Base `97d23df42bc2bd6b9ee35d76a011eca4a5280a3d`
(`origin/main`) at campaign start; the correction round is reconciled with
`597b59a` (`origin/main`, the PR #242 FR-01 Filer merge).
**Plan:** [optimisation arms](portable-test-performance-optimization-arms-20261129.md) §2 A1
**Companion:** [A3 — the fixture's `HEAD` resolution](portable-test-optimization-002-a3-head-resolution-20261129.md)
**Independent corroboration:** Antigravity Research 004, below §7
**Prior evidence:** [portable test performance 001](portable-test-performance-001-20261129.md) §4,
[process-tree observation semantics](process-tree-observation-20261127.md)
**Harness:** [`portable-test-performance-harness.md`](portable-test-performance-harness.md)

## 1. Campaign context and conditions

| Item | Value |
| --- | --- |
| Worktree | this campaign's isolated worktree (own index, branch and tree); branch renamed to `freebuff/portable-test-optimization-002` before any edit |
| Base | `origin/main` `97d23df…` at campaign start; correction round merged `origin/main` `597b59a` (PR #242) with no conflict in the files this campaign touches |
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

### 3.1 One interpreter level, not two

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

### 3.2 The PID marker is published atomically

Reading the recorded child's PID is new: the earlier fixture only wrote the word
`spawned`, so it never had to parse the marker. Opening the marker and writing
into it makes the file's *appearance* and its *contents* two events, and a reader
polling on existence can land in between and convert an empty string to `int`.
Independent review (Codex and CodeRabbit) identified that window, and it is older
than the merge this report describes: the previous fixture had the same write, just
without a parse that would fail on it.

The spawner now writes the PID into a pending file, closes it, and moves it over
the marker with `os.replace`, so a readable marker is a complete marker:

```python
SPAWNER = (
    "import os, subprocess, sys, time\n"
    "child = subprocess.Popen([sys.argv[2], '-c', 'import time; time.sleep(30)'])\n"
    "pending = sys.argv[1] + '.pending'\n"
    "handle = open(pending, 'w', encoding='ascii')\n"
    "time.sleep(float(sys.argv[3]))\n"
    "handle.write(str(child.pid))\n"
    "handle.close()\n"
    "os.replace(pending, sys.argv[1])\n"
    "time.sleep(30)\n"
)
```

The reader is `await_marker()`, which keeps the fixture's original bound (600 polls
at 20 ms) and treats an empty or non-numeric marker as *not yet published* rather
than parsing it. That is a deliberate second guard, not a substitute for the
atomic write: a future direct write would then produce a bounded wait rather than
an intermittent `ValueError`. `argv[3]` is the descheduling pause and is `0.0` for
every test except the regression below, which uses it to hold the window open for
0.4 s.

### 3.3 The regression

`test_a_descheduled_spawner_publishes_no_partial_marker` runs the real spawner with
a 0.4 s pause between creating the pending file and filling it — the exact window
the old write exposed. It requires that:

1. no observation of the marker path ever finds it empty (`partial == []`);
2. the published value parses as one PID;
3. the pending file is gone, i.e. it was replaced rather than left behind;
4. that PID is `alive`, and the walk from the owner finds exactly it.

Property 1 is what fails if the publication is ever reverted to a direct write.
Control (b) in §4 demonstrates that the poll does catch such a writer.

The three properties the plan required remain true:

1. **No skip, both interpreters.** 14 tests pass under the system interpreter and
   under the copied environment's interpreter (9.061 s and 8.026 s in the final
   run), with the same two POSIX-only skips a Windows host has always produced.
2. **The assertion still fails if the owner is left live.** A test,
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

All controls ran against the same production code; only the fixture differed. The
transcripts are private evidence; the outcomes are reproduced here.

| Control | Setup | Result |
| --- | --- | --- |
| (a) Pre-change fixture, copied-environment interpreter | the file at `97d23df`, unchanged | `AssertionError: 'unknown' != 'alive'` — #215 reproduced |
| (b) Non-atomic marker writer | a publisher that creates the marker, pauses 0.4 s, then writes the PID, polled exactly as the regression polls | **19** empty-marker observations, so the regression's `partial == []` assertion would fail — the window is real and the test detects it |
| (c) Revised fixture, extra level forced back in | `FIXTURE_INTERPRETER = sys.executable`, launched from the copied environment | fails on the topology assertion, not on the contract: walk `(3952, 11724, 8420)` versus the single recorded child `(11724,)` |

Control (c) is the one that matters for the topology claim: an interpreter level
reappearing fails by name and shape, rather than being silently accepted as a lossy
scope. Control (b) is the same evidence for the marker claim.

## 5. Measured before/after

| Arm | Workload | Tests | Suite wall | Host CPU mean | Comparable |
| --- | --- | --- | --- | --- | --- |
| Before, module | `test_supervisor_process_tree` | 12 | 7.497 s | not sampled per run | no — different workloads |
| After, module (correction round) | same module | 14 | 7.923 s | 33.83 % (32.62–35.05), 238 processes, 3 samples | no — two added tests |

The correction-round run is a harness record, not a performance claim: the module
gained two tests (the live-owner regression and the marker regression) and its
wall time is an observation under the 33.8 % mean host CPU stated above. The
earlier single-test pair (−89 ms, 66.2 % versus 38.5 % mean host CPU) was already
**not comparable** and no conclusion rests on it. A1 is a correctness change: under
a campaign interpreter the fixture now creates one fewer interpreter level, which
is a process-count observation rather than a duration claim.

Instrumentation for the correction round: `--profile focused`, `--sample-interval
5.0`, no `--trace-processes`, no per-test host sampling, label
`corrections-post-merge`, 2026-11-29T11:20:46Z–11:20:54Z. The counts are
module-scoped; nothing here is a suite-wide result.

## 6. Verification

Correction round (after the merge with `597b59a`):

| Check | Outcome |
| --- | --- |
| `test_supervisor_process_tree`, system interpreter | 14 tests, OK, 2 POSIX skips, 9.061 s |
| `test_supervisor_process_tree`, copied-environment interpreter | 14 tests, OK, the same 2 skips, 8.026 s |
| `test_a_descheduled_spawner_publishes_no_partial_marker`, 3 repetitions | OK, 0.929 s / 0.912 s / 0.959 s |
| Control (b), non-atomic writer | 19 partial observations (caught) |
| Control (c), forced extra level | 1 failure on the topology assertion |
| `test_task_fixture_isolation` | 4 tests, OK |
| `test_supervisor_task_git` | 5 tests, OK |
| `test_supervisor_job_object` | 4 tests, OK |
| `test_repository_audit` | 46 tests, OK |
| `ruff check src tests tools` | all checks passed |
| `reuse lint` | 2 355 / 2 355 files compliant |

Original round (base `97d23df`): the module passed 13/13 on both interpreters, the
pre-change control reproduced #215, and the forced-extra-level control failed on
the topology assertion; those outcomes are unchanged in kind by the merge.

## 7. Independent corroboration — Antigravity Research 004

The Windows mechanism above was reached independently, and in more detail, by
**Antigravity Research 004**, campaign `antigravity/gemini-pro-process-tree-001`,
performed by **Gemini 4 Hydrogen (High)** in Antigravity on 2026-11-29. Its report
is preserved with this campaign's private evidence and is not published in Git; it
was investigated at `origin/main` `7290f5e` without knowledge of this campaign's
worktree.

It agrees with this report's diagnosis and supplies the kernel-level account that
this campaign only inferred from process counts:

- the copied environment's `Scripts\python.exe` is `venvlauncher.exe`; it starts the
  real base interpreter as an intermediate and puts it in a private Job Object with
  `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE | JOB_OBJECT_LIMIT_SILENT_BREAKAWAY_OK`
  (`LimitFlags = 0x3000`);
- terminating the launcher closes its handle to that job, so the kernel ends the
  intermediate (the process running `SPAWNER`) within about 0.5 ms while
  `SILENT_BREAKAWAY_OK` lets that intermediate's own child survive, orphaned;
- the child survives as `STILL_ACTIVE` with a `ParentProcessId` naming the exited
  intermediate, which is why the walk from the launcher finds nothing.

Two of its results are worth recording because they bound the fix:

1. **Fixing only the child is insufficient.** Its case `4a` launched the owner from
   the copied environment and only the child from the base interpreter; that still
   reported `unknown`, because the launcher level remained. This campaign's
   `FIXTURE_INTERPRETER` is used for *both* the owner and the child, which is why it
   passes — the same conclusion, arrived at from the other direction.
2. **The observation code is not at fault.** It compared
   `CreateToolhelp32Snapshot` against `NtQuerySystemInformation` and found the PID
   and parent edges identical in every phase, so no enumeration discrepancy is
   involved.

Credit for the Job Object mechanism and for the both-ends requirement belongs to
that campaign. This report's contribution is the fixture correction, the topology
and marker regressions, and the measurements above; the two investigations are
consistent and neither depends on the other.

## 8. Limits

- **Host was busy.** Every duration is an observation under the stated conditions;
  no pair here is offered as a speedup.
- **Private evidence.** Harness JSON reports, control transcripts and the Antigravity
  report contain process identifiers, temporary paths and interpreter paths, so they
  stay outside Git.
- **Nothing here is a suite-wide claim.** One module was measured; the full portable
  suite was not run while other campaigns were active.
- **Scope of the fix.** It corrects the fixture, not production observation. It does
  not establish the `venvlauncher.exe` mechanism by itself; §7 attributes that to the
  Antigravity campaign, which tested it directly.
- **Arm A2 is not started.** It was sequenced after A1 and remains open.

## 9. Remaining work

1. **A2** — reusable immutable environment preparation for `test_campaign_env`, now
   unblocked, with its own before/after pair and a content-addressed cache.
2. **A4** — the separately reported owner-termination failure, which is a different
   defect from #215 and was not reproduced by any measurement in this campaign.

## 10. Reconciliation with correction 001 (2026-11-29)

A1's fixture change has been reconciled with the independent correction 001 campaign,
which verified the `venvlauncher.exe` and job-object mechanism directly, and the
combined form is carried by PR #249 as the successor to this pull request. This
branch's commits are preserved unchanged in that history: the atomic PID-marker
publication, the descheduled-spawner regression and its control, the living-owner
regression, the exact surviving-child assertions and the A3 research are all kept.
Two things changed in the fixture: the payload now carries the spawner's own PID
alongside the child's — still one atomic replacement — and the interpreter selection
uses a helper with an existence and equality fallback. The marker read is a single
read per poll rather than an existence test followed by a read, and the fixture's
recorded child is cleaned up only while its creation stamp still matches.

The measurements, controls and limits above remain this campaign's own and are not
restated. The directly measured mechanism, the interpreter identities and the
reconciliation record are in the
[correction 001 record](supervisor-process-tree-correction-001-20261129.md).

PR #247 has since merged to `main` as `cddb7ef`. The final round on the reconciled
fixture is recorded in that record's §12: an existing empty marker is now counted
as a partial publication rather than folded into absence, the base-interpreter
substitution is restricted to Windows, and the remaining fixture cleanup paths are
identity-checked with the residual window stated. The history, measurements and
controls above are unchanged.
