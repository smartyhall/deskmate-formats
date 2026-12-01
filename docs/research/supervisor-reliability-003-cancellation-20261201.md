# Supervisor Reliability 003 — cancellation during attempt publication

**Recommendation.** Change the two running-child tests to request cancellation immediately after the real `child.json` write returns. At that point the attempt fence has been released, the final pre-start cancellation check has passed, and the runner owns a child to terminate. Complete the runner on the test's calling stack so that a failed assertion also finishes child cleanup before the temporary directory is removed. The controlled regression reproduced both original failures on Windows 10 and passed with this test-only change. Linux evidence comes from the two historical Ubuntu jobs. [Dedicated issue #260](https://github.com/smartyhall/deskmate-formats/issues/260)

## What failed on Ubuntu

Both original job logs were independently retrieved from the Actions job logs endpoint. Job metadata supplies the PR head. The checkout step supplies the synthetic merge commit that actually ran. Both jobs used Ubuntu 26.04 image `20261122.9.1`.

| Job and interpreter | Exact unittest identity | Observed failure |
| --- | --- | --- |
| [46253350259 / 141316382779](https://github.com/smartyhall/deskmate-formats/actions/runs/46253350259/job/141316382779), CPython 3.13.18 | `test_supervisor_deterministic.DeterministicTests.test_authorized_cancellation_interrupts_a_running_attempt` | The API call raised `_private_storage.LockBusy` at journal entry. The suite recorded one error. |
| [46372136963 / 141691255662](https://github.com/smartyhall/deskmate-formats/actions/runs/46372136963/job/141691255662), CPython 3.14.10 | `test_supervisor_deterministic_cli.DeterministicCliTests.test_failure_timing_out_and_cancellation_are_distinguishable` | CLI stderr reported `event journal is busy`. The cancellation command returned 6 where the test required 0. The same case also errored in temporary-directory cleanup. |

A3 §6 names A correctly. The hosted triage names A correctly in its table discussion, then describes it as another test in B's module. The tracebacks put A in the API module and B in the CLI module. The two test files, both deterministic production modules and the private storage module have identical Git content at the two PR heads and at the campaign base. Raw job hashes, revisions and selected log line numbers are in the [evidence record](../evidence/supervisor-reliability-003.json). [A3 §6](portable-test-optimization-002-a3-head-resolution-20261129.md#6-reliability-observation--cancellation-lock-contention) · [Hosted triage §4](performance-harness-reliability-002-hosted-ci-triage-20261130.md)

## Publication and cancellation

1. `run` opens a separate descriptor for the state's `writer.lock`. Under exclusive lock it checks the digest, frozen inputs, acceptance and one-shot state. It calls `_write_once` on `attempt.json`. The writer flushes and fsyncs a sibling temporary file, replaces the destination and attempts directory fsync on POSIX. A reader can see the destination from the rename onward. Only exit from the enclosing lock context closes the locking descriptor.
2. `cancel` opens the same lock file independently. POSIX uses nonblocking exclusive `flock`. Windows uses a nonblocking byte-range lock. Contention at acquisition produces `LockBusy` before digest or state checks and before a cancellation record is written. After successful acquisition, cancellation validates the digest, refuses a terminal or missing attempt, and publishes the one-shot `cancel.json`. A successful command acknowledges publication. The child has its own termination and outcome path.
3. After releasing the fence, `run` optionally obtains a reservation and checks `cancel.json` again. A successful cancellation in this interval can leave an attempt fence and an acknowledged request while `run` raises “cancellation was requested before start”. Our reservation control observed this state with no child or terminal outcome. Even a perfectly accurate observation of fence release is too early for these tests.
4. `_execute` writes started progress, starts an owned subprocess, obtains its process-tree claim and writes `child.json`. The loop checks child exit, cancellation and deadline. On cancellation it invokes `_stop_tree`, which uses available authority, falls back to the owned child when necessary and waits for termination. Finalization records custody, drains or closes streams, writes output receipts and progress, and takes the journal lock to publish `outcome.json`. API state `cancelled` maps to run exit 3. CLI cancellation acknowledgement maps to 0. An assertion raised after child publication also runs the existing finalizer.

[Runner, cancellation and finalization](../../src/deskmate_formats/supervisor/deterministic.py) · [Lock and error translation](../../src/deskmate_formats/observer/_private_storage.py) · [CLI mapping](../../src/deskmate_formats/supervisor/deterministic_cli.py)

**Causal conclusion.** Both original tests polled only for the attempt filename, then issued a single cancellation. The controlled schedule produces both hosted signatures with that runner as the only possible competing writer. The historical logs establish the contention and call sites. They lack a lock-owner trace at the instant of failure, so the historical owner remains an inference. No cross-job shared directory or platform-specific lock failure is needed to explain the observations.

## Controlled regression and negative controls

Run the [investigation harness](../../tools/experimental/cancellation_interleavings.py) with Python 3.13+ and Git. From the campaign checkout the first invocation tests the correction. For the second invocation, point the same script at a separate checkout of `164200047c5a09fde0385866e9ac695093f603c7`. The script reads and imports the selected tree and creates its own temporary states. An archive containing `src` and `tests/portable` from that commit suffices.

```sh
python tools/experimental/cancellation_interleavings.py .
python tools/experimental/cancellation_interleavings.py /path/to/original
```

| Controlled schedule | Observation on Windows 10, CPython 3.13.17 |
| --- | --- |
| Finish the real attempt write while still inside the fence. Issue API and CLI requests through independent descriptors. | File visible, API raises `LockBusy`, CLI returns 6 and the busy diagnostic. Neither request publishes `cancel.json`. |
| Same run, state and digest. Issue one API request immediately after the child record write. | Request succeeds. The real child takes the cancellation path and the outcome is `cancelled`. |
| Sample an available lock, release it and let a second acquisition intervene before cancellation. | The real cancellation raises `LockBusy`. A lock probe cannot reserve the next acquisition. |
| Sample and release the lock inside the reservation callback. Accept cancellation before dispatch. | The command succeeds and the runner refuses pre-start execution. |
| Remove only the disposable state's lock file. | API raises `FileNotFoundError`. CLI returns the same 6 as contention. |
| Schedule an actual progress write between recursive cleanup's entry removal and its final `rmdir`. | `ENOTEMPTY`. With the writer finished, ordinary cleanup removes the directory. |
| Hold each original background test runner at publication until its test exits. Run the two actual test methods. | A raises `LockBusy`, B asserts 6 versus 0. Both workers are still alive at test exit. The harness releases and joins each before deleting its state. |
| Run those same two methods with the corrected fixture. | Both pass. The API test asserts acknowledgement and a cancelled outcome. The CLI test retains exits 1, 4, 0 and 3 for a failed run, timed-out run, cancellation request and cancelled run respectively. |

The final harness ran six cases per revision, once each. Four mechanism/control cases passed on both. The two original tests failed as predicted (harness exit 1). All six passed on the correction (exit 0). These counts measure forced schedules. They do not estimate natural failure frequency. Only CPython 3.13 was installed locally, with no usable WSL distribution or local container runtime. Controlled Linux 3.13/3.14 replication remains open. The reviewer can check the PR selection manifest and Ubuntu job results for coverage of the corrected test methods. Controlled qualification still requires the two commands above on each Linux interpreter.

The broader local two-module run recorded 30 tests, one failure and two skips. The separate trusted-task preparation test expected 0 and got 2 with a Git inspection error. Its unchanged test passed in one isolated diagnostic run. The injected-assertion regression was added and passed separately. The broader run remains recorded as failed.

## Why cleanup failed separately

In B the failed assertion precedes `thread.join(60)`. Unittest proceeds to its registered `TemporaryDirectory` cleanup while `run` can still publish files. At 07:15:13 UTC cleanup reported Linux errno 39 for the cancelled state directory. At 07:15:42 UTC stderr reported a missing `writer.lock` under that very same temporary root. A likewise contains a later traceback from its own runner lambda through `_execute` to a missing `stdout.bin`. Interleaving with output from later unittest names explains where these messages appear in the logs. Neither job identifies the particular directory entry that defeated B's `rmdir`.

The independent late-write control above isolates directory repopulation without a busy lock. A separate [portable fault-injection test](../../tests/portable/test_supervisor_deterministic.py) raises an assertion at child publication on the corrected path. It checks that the real stop routine reaped the child and the terminal receipt already exists before fixture cleanup. This tests the failure path even when ordinary cancellation passes.

## Implementation and contract recommendation

The [shared test fixture](../../tests/portable/deterministic_fixture.py) wraps the original writer, calls it first, and invokes the test action for the exact state's child record. The runner cannot advance to finalization while the action executes on its stack. The child, authorization, locking, one-shot publication, stop and exit mapping are real. This arrangement removes the auxiliary runner thread and its success-only join. Waiting for `child.json` by polling would still allow the runner to finish between observation and cancellation. Retrying exit 6 would also retry genuine storage failures.

For product callers the API exposes a typed `LockBusy(OSError)` on recognized acquisition conflicts. Catch it before a general `OSError`. The translation applies to EAGAIN/EACCES **from the lock primitive**. Permission or I/O errors while opening or validating the file propagate separately. CLI consumers get diagnostic prose on stderr and one shared exit code for queue/storage errors and lock contention. The text helps a human diagnose the failure. A script lacks a stable machine-readable busy discriminator. No busy response authorizes replay of a run or proves a later cancellation will still be valid.

**Separate contract review.** Consider a stable, cancellation-specific busy reason (for example a structured error with `reason=journal-busy`) while preserving exit 6 for existing callers. Evaluate a distinct exit code only after auditing consumers. Specify the pre-dispatch acknowledged-request case and terminal-outcome race separately before promising that acknowledgement implies a cancelled outcome. Proposed contract tests should force a held lock, missing lock, invalid authorization with an available lock, duplicate request, terminal attempt and cancellation in the reservation interval. Assert the exact reason, whether a record was created, and compatibility for existing clients in every case. This PR changes test scheduling and records the proposal for separate review.

## Provenance and handoff

Campaign `5f41a39e`, branch `codex/supervisor-reliability-003`, started at fetched and remotely verified main `164200047c5a09fde0385866e9ac695093f603c7`. Freebuff authored the two earlier research reports. Interrupted Antigravity Research 003 recovered formatted copies of both job logs and a scratch copy of the earlier triage. Its recorded planner responses carry `claude-opus-4-6-thinking` and `gemini-4-hydrogen-high` identifiers. Recovered files and session evidence are preserved privately. No completed predecessor report, qualified harness or fix was recovered.

OpenAI Codex Desktop produced this independent source trace, experiment, test correction and recommendation. The local turn context recorded `gpt-6.2-astra`, effort `high`. The Codex ledger retains the allowlisted, cumulative [startup](../evidence/codex-usage/20261201-supervisor-reliability-003-startup.json), [experiment](../evidence/codex-usage/20261201-supervisor-reliability-003-interleavings.json) and [handoff](../evidence/codex-usage/20261201-supervisor-reliability-003-handoff.json) snapshots. The startup snapshot was collected during initial source recovery. The PR supplies the exact review head and hosted verification handoff.

### Interruption and recovery

The operator reported allowance exhaustion during handoff preparation, then authorized resumption after reset. The last pre-interruption commit was `a1716a69e0e879138aecea4982ab7a0801a73422`. The report and evidence were staged locally. Issue #260 was open and the campaign had no PR. Codex preserved that staged checkpoint, verified the saved evidence hashes, and merged fetched main `3d5e3671af7eb9ffd1736c9c3ef2e4c22036f5c3`. The intervening PRs covered CI selection (#261), archival indexing (#262), Windows marker availability (#263) and Telecom (#266). The Telecom change updated a module included in the Supervisor implementation digest. The historical tests, cancellation code, lock implementation and harness retained their contents. The integrated candidate therefore received fresh focused qualification. The original red run remains attributable to the original source.

The last available pre-interruption token observation and the resumed turn have separate [interruption](../evidence/codex-usage/20261201-supervisor-reliability-003-interruption.json) and [recovery](../evidence/codex-usage/20261201-supervisor-reliability-003-recovery.json) receipts. Both turn contexts recorded the same model and effort. The earlier handoff receipt describes work in progress before publication. Quota windows are account observations, and the operator supplied the reason for the interruption.

At integrated source `1b32159e6828eb65b72a3ffd9b3af312de9f2b58`, the harness passed all four controls and the API test. The CLI case errored in fixture setup during `git show-ref`, before the cancellation code ran. The error handler combines process launch errors and a five-second Git timeout, so this log cannot distinguish the two. The exact CLI case passed in one isolated invocation on the same source. The injected-assertion regression also passed. Ruff, REUSE and the repository content audit passed locally. The [publication receipt](../evidence/codex-usage/20261201-supervisor-reliability-003-publication.json) records the resumed review handoff.
