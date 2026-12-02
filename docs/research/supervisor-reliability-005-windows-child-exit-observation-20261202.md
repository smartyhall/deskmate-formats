# Supervisor reliability 005 — the Windows child-exit observation

Date: 2026-12-02
Campaign: `supervisor-reliability-005-windows-child-exit`
Branch: `freebuff/windows-child-exit-observation-reliability`
Base commit: `cdca13d77252447656504b00d0be9e48435eecae`
Failure under investigation: workflow `46798533286`, job `143178756743`,
head `d7a9a4ad1528c63356e60db8b05e5e11850f2d4c` (branch
`freebuff/concurrent-86box-resource-ownership-model`),
`windows-latest / Python 3.13`, test
`test_supervisor_driver.ExperimentalLabTests.test_lost_acknowledgment_never_launches_or_sends_again`,
sub-test `delayed-ack`
Predecessors: [Concurrent emulator laboratory 003](concurrent-emulator-laboratory-003.md) §3 and §6,
[Supervisor reliability 004](supervisor-reliability-004-windows-marker-availability-20261201.md),
[the process-tree observation contract](process-tree-observation-20261127.md)

## 1. Outcome

**The cause is established.** Windows publishes a process's **exit status** when the
process terminates, and signals the **process object** slightly later. In that interval
`WaitForSingleObject` still answers `WAIT_TIMEOUT` for an instance that has already
terminated. `verify_process` maps `WAIT_TIMEOUT` to `alive`, so the driver's child-exit
check can observe `alive` for its own child after that child has exited.

The interval is reachable by the production teardown, not only by a hypothetical race:

1. `AppServer.close()` closes the child's stdin and waits `min(timeout, 0.5)` seconds.
2. On `TimeoutExpired` it calls `Popen.kill()`, which is `TerminateProcess(handle, 1)`.
3. If the child has already published its exit status, `TerminateProcess` is refused with
   `ERROR_ACCESS_DENIED`. CPython treats that refusal as "the process already died",
   reads `GetExitCodeProcess`, and **adopts that status as `returncode`** — in the hosted
   trace, `0`.
4. `close()` then calls `wait(timeout=2)`, which now returns immediately because
   `returncode` is already set. It has *not* observed the signal. `close()` returns.
5. `driver.run` calls `verify_process(pid, identity)` immediately afterwards. The same
   instance still carries the recorded creation stamp, the fresh handle opens, and
   `WaitForSingleObject` answers `WAIT_TIMEOUT`: `alive` → `child-exit-not-verified`.

Every value in the hosted trace follows from this chain: `AppServer.close()` returned
normally, `Popen.returncode` was `0`, and the immediate fresh-handle sample said `alive`.

The measurement that decides it: a synthetic child was watched until its own exit status
was published while its process object was still unsignalled (30 of 30 attempts), and
`Popen.kill()` was then called exactly as `close()` calls it. In 2 of 45 such attempts the
refused `TerminateProcess` produced the hosted signature — `returncode` `0`, parent
`WAIT_TIMEOUT`, fresh-handle `WAIT_TIMEOUT` with the same creation stamp, verdict
`alive` — **without any CPU contention**. The other attempts had `TerminateProcess`
accepted, and their post-kill `wait()` observed the signal.

The correction is narrow (§6): the child's owner already holds the exit status for the
exact instance it created, and a published exit status outranks a `WAIT_TIMEOUT` sample of
that same instance. No deadline was raised, no retry was added, no assertion was changed,
and every fail-closed branch (`identity-mismatch`, `unknown`, no exit status) is unchanged
and covered by a negative control. The contention phase remains deferred (§8).

## 2. The hosted failure, exactly

Retrieved with `gh run view --job 143178756743 --log` from the repository; the log is kept
outside Git. The assertion is the one [laboratory 003](concurrent-emulator-laboratory-003.md)
§1 recorded for this leg, and its traceback adds nothing beyond the line:

| Field | Value |
| --- | --- |
| Workflow run | `46798533286`, `pull_request`, created 2026-12-02T02:54:08Z |
| Head | `d7a9a4ad1528c63356e60db8b05e5e11850f2d4c` |
| Job | `143178756743`, `windows-latest / Python 3.13` |
| Interpreter reported by the job | `Successfully set up CPython (3.13.17)` |
| Test | `test_supervisor_driver.ExperimentalLabTests.test_lost_acknowledgment_never_launches_or_sends_again`, sub-test `mode='delayed-ack'` |
| Failing line | `tests/portable/test_supervisor_driver.py:524` |
| Exception | `AssertionError: 'alive' not found in ('stopped', 'not-found')` |
| Job totals | `Ran 2438 tests in 603.254s`, `FAILED (failures=1, skipped=33)` |

The preceding failure in the same class, `test_live_teardown_failure_is_blocked_and_recorded`,
passed, and the whole run recorded one failure. The sub-test reaches the assertion only
after its state, method list, unacknowledged turn, and no-replay assertions have passed, so
the transport, the fixture and the ledger were behaving as intended; only the child-exit
verdict differed.

The local host is CPython `3.13.17` (`MSC v.1944 64-bit`), the same build the job set up,
on Windows 10 Pro `10.0.19045` AMD64. The runner image's own Windows version is not
observable from the log and is not claimed to be identical.

## 3. Source review

`src/deskmate_formats/supervisor/protocol.py`

* **`AppServer.__init__`** launches one child with `subprocess.Popen` and records
  `process_claim(child.pid)` as `(pid, identity)` before the `initialize` exchange. The
  identity is the Windows creation `FILETIME` (`win-<hex>`).
* **`AppServer.close`** clears approvals and events, closes stdin when no timed-out writer
  holds it, waits `min(self.timeout, 0.5)` seconds, and on `TimeoutExpired` calls
  `self._child.kill()` followed by `self._child.wait(timeout=2)`. It then joins the reader
  and writer threads with 2-second bounds and closes stdin and stdout. **It never closes
  the process handle.**
* The new `child_exit_status` property exposes exactly what the owner holds:
  `Popen.returncode`.

`Lib/subprocess.py` (CPython 3.13.17, installed on this host)

* **Handle lifetime.** The Windows `Handle` around the process handle is closed when the
  object is finalised; the module's own comment (lines 255-262) says so. `wait()` does not
  close it, and neither does `close()` in the Supervisor.
* **`Popen._wait`** (lines 1597-1612) is `WaitForSingleObject(self._handle, timeout_ms)`;
  `WAIT_TIMEOUT` raises `TimeoutExpired`, otherwise `returncode = GetExitCodeProcess(handle)`.
  It is entered only when `returncode is None`, and `wait()` returns immediately when it is
  already set.
* **`Popen.terminate`/`kill`** (lines 1703-1717) is `TerminateProcess(self._handle, 1)`. On
  `PermissionError` it reads `GetExitCodeProcess` and, if the result is not `STILL_ACTIVE`,
  assigns it to `returncode` and returns. The adjacent comment records the Windows reason:
  `ERROR_ACCESS_DENIED` "is received when the process already died". **This is a second,
  non-waiting path that publishes an exit status.**

`src/deskmate_formats/observer/process_health.py`

* **`_sample`** opens a fresh handle with `QUERY_LIMITED_INFORMATION | SYNCHRONIZE`, reads
  the creation and exit `FILETIME`s, calls `WaitForSingleObject(handle, 0)` and maps
  `0 → stopped`, `258 → alive`, anything else `unknown`.
* **`verify_process`** returns `identity-mismatch` when a sampled identity differs from the
  expected one, otherwise the sampled status. `alive` therefore means "this instance's
  process object was not signalled at the sampling instant", which is not the same fact as
  "this instance is still running".
* **`start_stamp`** documents the Linux tick-granularity caveat, which §4.3 tests on
  Windows rather than assuming either way.

`src/deskmate_formats/supervisor/driver.py`

* `run`'s `finally` block closes the client, records `verify_process(pid, identity)` as
  `child_status`, and blocks with `child-exit-not-verified` unless it is `stopped` or
  `not-found`. `reconcile_synthetic` applies the same rule to ledger sessions.

Not involved in this path: `process_tree` (no tree walk produces `child_status`),
`process_control` (no signal is sent by the observation), the laboratory ownership modules,
and `job_object`. Issue **#215** is about a Windows parent-chain scope that cannot prove
absence of descendants; this defect is about one owner's own child and its exit status, and
this campaign did not establish, presume or need any common cause. Issue **#221**'s blocked
outcomes carry `needs-reconciliation` / connection-lost evidence, which is a different
signal from this one; nothing here claims to explain it. Issue **#147** is about Windows
latency and short observation deadlines; this failure is not a deadline being reached, and
no deadline was changed.

`AppServerTelemetry.sample_process` maps the same verdicts and would publish
`process.heartbeat` inside the same interval. It is unchanged here (§7) and is recorded as a
second caller of the conflation rather than corrected silently.

## 4. Measurements

All probes are in [`tools/experimental/windows_child_exit_observation.py`](../../tools/experimental/windows_child_exit_observation.py),
start only synthetic children built from `sys.executable`, and touch no emulator, no
project state and no other campaign's files. The interpreter is CPython 3.13.17 on Windows
10 Pro 10.0.19045. No CPU contention was applied (§8).

### 4.1 Positive control: a genuinely running child

Two iterations. Every sample opened, reported `handle_pid` equal to the requested number,
`exit_code` `259` (`STILL_ACTIVE`), `WaitForSingleObject` `258`, and the verdict `alive`;
after `kill()` and `wait()` the same pid reported `wait` `0`, exit code `1`, a non-zero
exit `FILETIME`, and the verdict `stopped`. `alive` is therefore produced by a live child
and disappears when the object is signalled.

### 4.2 An exited child, with and without the parent's handle open

Two iterations. After a **signalled** `wait()` had returned status `0`, a fresh handle
reported: open `ok`, `wait` `0`, exit code `0`, creation and exit stamps unchanged, verdict
`stopped`. Closing this harness's own `Popen` handle did not change it: the number still
resolved to the same instance and still reported `stopped`. **An exited child with an open
handle is not the defect**, and on this host the number was not recycled while the object
existed.

### 4.3 Creation-stamp granularity and PID reuse

| Probe | Runs | Observation |
| --- | --- | --- |
| Sequential spawns, stamp per child | 120 | 117 distinct PIDs, **120 distinct stamps**, 0 shared between two PIDs; smallest consecutive stamp delta `32` × 100 ns ≈ **3.2 µs** |
| Sequential spawns, recycled numbers | 400 | **90 reused PIDs**; every stale `(pid, identity)` claim answered `identity-mismatch`; **0** reused numbers carried the old stamp |
| Same, with the stale verdict taken while the new holder is alive | 400 | **92 reused PIDs**, 92 `identity-mismatch`, **0** same-stamp |

So the stamp is not quantised to the 15.6 ms clock tick on this host, two distinct
processes were never observed to share one, and a recycled number always carries a later
stamp. The `(pid, creation stamp)` collision hypothesis of laboratory 003 §3 is therefore
**not** the mechanism on this host: a reused number and an equal stamp cannot coincide
here, and the anomalies in §4.5 carried the recorded stamp on the recorded instance.
Other Windows versions could quantise creation times differently; the identity check is a
within-PID comparison either way and remains correct.

### 4.4 The termination interval: exit status published before the object is signalled

Twenty-five iterations, each: spawn, record the claim, `Popen.kill()`, then sample the
parent handle and a fresh handle in a tight loop for 0.2 s.

| Observation | Value |
| --- | --- |
| Iterations entering "exit status published, object unsignalled" | **25 of 25** |
| Parent handle in that state | `WaitForSingleObject` `258`, `GetExitCodeProcess` `1` |
| Fresh handle in that state | `WaitForSingleObject` `258`, exit code `1`, creation stamp **equal** to the claim, `handle_pid` equal to the pid |
| Measured interval length | 0.09-0.65 ms (2-8 consecutive samples at ≈90 µs spacing) |
| Sample after the object signalled | `wait` `0` → `stopped` |

`GetExitCodeProcess` reports a published exit status while `WaitForSingleObject` still
times out: the two API outcomes are different facts, and `_sample` reads the second one.

### 4.5 Reproduction of the hosted trace without contention

Forty-five iterations across two invocations, each mirroring `AppServer.close`: watch a
child until its own exit status `0` is published while the object is unsignalled, then
`Popen.kill()`, then `wait(timeout=2)`, then sample — which is exactly the order the driver
uses.

| Observation | Value |
| --- | --- |
| Iterations entering the interval | **45 of 45** |
| `TerminateProcess` refused, `returncode` adopted as `0`, `wait()` returned immediately | **2 of 45** |
| Those two: parent `wait` / fresh `wait` / fresh exit code / verdict | `258` / `258` / `0` / **`alive`** |
| `TerminateProcess` accepted (exit status `1`), post-kill `wait()` observed the signal | 43 of 45; sampled verdict `stopped` |
| Verdict with the §6 rule applied | `stopped` in **45 of 45** |

The two refused-terminate iterations are the hosted trace: `close()` returns normally with
`Popen.returncode == 0`, and the child-exit observation immediately afterwards answers
`alive`. This is the reproduction laboratory 003 §3 asked for, and it needs no load — which
refines that report's "reproducible with synthetic load" into "reachable without load, and
more likely under it", because contention widens the interval a descheduled terminating
thread holds open.

### 4.6 The production driver, unloaded

Three `prepare`/`run` passes of the same `delayed-ack` mode the hosted test used
(`timeout=5`, `deadline=5`), with every `_sample` call recorded. All three ended
`blocked / app-server response timed out` with `child_status` `stopped`; the instrumented
sequence is claim `alive`, `alive`, then `stopped`, `stopped`. So the unloaded local rate is
0 of 3, consistent with the hosted leg failing once and its Python 3.14 sibling passing; the
loaded rate is what §8 would qualify.

## 5. What the evidence excludes

| Candidate from laboratory 003 §6 | Verdict |
| --- | --- |
| A genuinely running child | **Excluded** for the anomaly: the owner held an exit status for that exact instance, and the same sample reported it unsignalled. A live child is separately shown to produce `alive` and to stop producing it once signalled. |
| An exited child with an open process handle | **Excluded**: after a signalled wait, both an open and a closed parent handle report `stopped` (§4.2). Handles are not the variable; the signal state is. |
| An exited child observed through a fresh handle | **Excluded as such**: a fresh handle reports `stopped` once the object is signalled, and `alive` only inside the interval in §4.4, which the parent handle reports identically. |
| PID reuse | **Excluded**: 182 reuse events, all `identity-mismatch`, none with the old stamp (§4.3). |
| Creation-stamp ambiguity | **Excluded on this host** by §4.3's stamp distribution; not excluded in principle for a differently quantised Windows. |
| Observation or handle-selection error | **Excluded**: `GetProcessId(handle)` equalled the requested pid in every sample, and the creation stamp equalled the claim in every anomaly. The observation reads the right object and reports the wrong fact about it. |

## 6. Correction

Three source edits, no test weakening.

* `observer/process_health.py` gains `exit_verdict(status, exit_status)`: `alive` plus a
  published exit status for the same instance is `stopped`; everything else is returned
  unchanged. Its docstring states why the status is the earlier and stronger fact.
* `supervisor/protocol.py` gains `AppServer.child_exit_status`, returning
  `Popen.returncode` — the kernel's status for the exact instance this owner created.
* `supervisor/driver.py` computes `child_status` through that rule and, when the rule
  changed the verdict, records `child_observation` with the raw sample, the exit status and
  the rule name. A silent correction is therefore impossible: the anomaly that used to fail
  the run is now durable evidence in `outcome.json`.

What deliberately did not change: the assertion (`stopped`/`not-found`), the 0.5-second wait,
the 2-second post-kill wait, `verify_process`, `_sample`, telemetry, deadlines, and the
fail-closed branches. No retry was introduced; the correction does not wait for anything.

Deterministic regressions and negative controls (all in the focused modules of §9):

| Check | Result |
| --- | --- |
| `test_a_reaped_child_outranks_a_timeout_sample_of_the_same_instance` — driver-level, patches the sample to `alive` while the real child has a reaped status; requires `completed`, `child_status` `stopped` and the recorded `child_observation` | passes; **fails against the pre-correction rule** (`blocked`, `child_status` `alive`) |
| `test_an_exit_status_outranks_a_timeout_sample_of_the_same_instance` — the rule over `alive`/`stopped`/`not-found`/`identity-mismatch`/`unknown` with and without a status | passes; **fails against the pre-correction rule** |
| `test_a_timeout_without_an_exit_status_still_blocks` — same `alive` sample with no exit status | passes before and after: the sample alone still fails closed |
| `test_stale_process_identity_cannot_report_success` (existing) — `identity-mismatch` on a reaped child | unchanged: still blocks |

The two "fails against the pre-correction rule" results are the old-versus-new control: the
rule was reverted in the working tree, the three focused tests were run (2 failures, the
negative control still passing), and the files were restored.

## 7. Alternatives considered and rejected

| Alternative | Why not |
| --- | --- |
| Wait for the signal in `verify_process` or retry the sample | A speculative retry, forbidden by the task; the exit status already decides the question without waiting |
| Raise the 0.5-second wait or the post-kill wait | Would not have helped: the signal can lag the published status by an unbounded amount under contention, and the task forbids raising deadlines |
| Accept `alive` for a reaped child by relaxing the assertion | Would make a genuinely unexplained survivor pass, and would change the contract rather than strengthen the evidence |
| Use `Popen.returncode` unconditionally as `child_status` | Would break the deliberate stale-identity contract: `identity-mismatch` on a reaped child must still block. The rule applies only to `alive` |
| Sample the parent's own handle instead of a fresh one | Measured to report exactly the same `WAIT_TIMEOUT` in the interval (§4.4); it changes the handle, not the fact |
| Correct `AppServerTelemetry.sample_process` as well | It publishes an annotation, not a gate; changing it here would widen the campaign. Recorded in §3 as a second caller of the same conflation and left for a separately scoped change |
| Close the process handle in `close()` | The interval is about the signal, not the handle; and closing the owner's handle would remove the only durable identity reference |

## 8. Deferred contention phase

The task restricts this campaign to source analysis and lightweight synthetic qualification
while other native campaigns are active, and requires an exclusive-host reservation for
controlled load. Both conditions were checked read-only:

* `deskmate-lab diagnose` refuses with `FileNotFoundError` for the default private registry
  (`<home>\deskmate-lab\registry`); no registry is present here, so no lease
  could be listed, let alone acquired, and no reservation was fabricated.
* Two `86Box.exe` instances were running (started 04:55 local). An exclusive `host:` lease
  conflicts with running instances by construction, so CPU saturation was **not** run. Their
  owner was not investigated, signalled or touched.

The harness therefore carries the phase as a separate, explicitly gated mode:

```sh
python tools/experimental/windows_child_exit_observation.py load \
    --workers 4 --repeats 5 --reservation host:<lease>
```

It refuses without `--reservation`, starts the burners itself, runs the same production
`delayed-ack` path as §4.6 with every sample recorded, stops only the burners it started,
and reports the runs whose `child_status` is `alive`. Acceptance for a future holder is
laboratory 003 §6's: repeated loaded runs with no unexplained `alive` verdict, using the
same assertion and the same bounds. **Status: prepared, not executed.** No `alive` rate
under contention is claimed here; §4.5's unloaded 2 of 45 is the only frequency measured.

## 9. Checks

| Check | Result |
| --- | --- |
| `test_supervisor_driver`, `test_supervisor_protocol`, `test_observer_agents` | `Ran 52 tests in 176.331s`, **OK**; the same three modules also passed in 212.856 s before the final review of the diff, which restored two `close()` lines an intermediate edit had dropped |
| Old-versus-new control (rule reverted) | 3 focused tests: 2 failures, negative control passing |
| `ruff check src tests/portable tools` | all checks passed |
| Repository audit, REUSE | see the pull request checks at the submitted head |
| Synthetic children spawned by the probes | 1009 (live 2, exited 2, stamps 120, reuse 800, boundary 12, termination interval 25, natural exit 45, driver 3); no residual probe process after any invocation |

The 52-test run was made with a campaign-private virtual environment whose `sitecustomize`
path entry puts this working tree first, because the host's shared interpreter has an older
*installed* distribution and the tests that re-launch `driver_cli` under `-I` cannot import
the tree any other way. The same three modules ran in the shared interpreter with 51 tests
passing and `test_owner_termination_leaves_permanent_fence_and_read_only_restart` failing on
plan-digest mismatch — an environment property, not a source difference; it passes in the
private environment and did so before this campaign's edits as well. Nothing was installed
into the shared interpreter.

## 10. What remains unestablished

* **The hosted run's internal timeline is inferred**, not observed. The log carries the
  assertion only; the reproduction in §4.5 matches every recorded value but the runner was
  not instrumented. Its `close()` duration, sample time and window width are unknown.
* **The runner's Windows version** is not visible in the log. The mechanism (exit status
  before object signal) is a Windows process-model property, but the exact window and the
  `TerminateProcess` refusal behaviour were measured on Windows 10 `10.0.19045`.
* **The loaded window width is unmeasured** (§8). Contention is what would make a
  sub-millisecond interval survive `close()`'s remaining work, and that remains an
  inference from the laboratory 003 trace (0.51 s teardown, `alive` immediately after).
* **Not attributed to this cause**: issues #147, #215 and #221. No blob of evidence here
  shows they share it, and this campaign did not inspect the runs those issues record
  beyond what their own text states.
* **Telemetry's heartbeat** in the same interval is unchanged (§7) and would still need its
  own decision.

## 11. Handoff and receipts

Usage accounting is in the [startup](../evidence/agent-usage/freebuff-supervisor-reliability-005-20261202-startup.json)
and [completion](../evidence/agent-usage/freebuff-supervisor-reliability-005-20261202-completion.json)
receipts. Model identity, tokens, quota and paid spend are not observable from the agent's
tools and are recorded as unknown. The hosted job was read once, through the GitHub CLI,
and was not polled.

The pull request carries this record, the correction, its regressions and negative controls,
and the deferred harness. It is not self-merged, and no hosted CI was polled: pending checks
are a valid producing-campaign handoff, and the independent reviewer owns the run after it.

Visual exemplars: not applicable. The evidence is API return values, stamp distributions and
test output; there is no visual state to publish.
