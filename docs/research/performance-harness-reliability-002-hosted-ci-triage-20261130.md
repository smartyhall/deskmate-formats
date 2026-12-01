# Hosted CI failure at PR #252 head `567af76` — cancellation lock contention triage

Status: **triage and attribution only**. One hosted matrix leg failed on a
Supervisor cancellation test. This record preserves the failure exactly as it
occurred, establishes from the repository and from a bounded local probe that the
defect is independent of this campaign and pre-existing, and specifies a narrow
follow-up investigation. It does **not** fix the defect, suppress it, weaken an
assertion, add a retry, raise a timeout, or change any production Supervisor
behaviour.

## 1. The failure, exactly

| Field | Value |
| --- | --- |
| Pull request | #252, `freebuff/performance-harness-reliability-002` |
| Head that failed | `567af76375021bb978eb35b7ef0c4bce158f2e0c` |
| Merge commit tested | `306d5c80351531f720b4a00619afe3f25e6f0b1e` (`Merge 567af76 into 5ebf9db`) |
| Workflow run | `46372136963` (portable test matrix) |
| Job | `141691255662`, `ubuntu-latest / Python 3.14` |
| Runner | `ubuntu-26.04`, image `20261122.9.1`, CPython `3.14.10` |
| Test | `tests/portable/test_supervisor_deterministic_cli.py:95`, `DeterministicCliTests.test_failure_timing_out_and_cancellation_are_distinguishable` |
| Failing assertion | `test_supervisor_deterministic_cli.py:124` |
| Job totals | `Ran 2145 tests in 108.255s`, `FAILED (failures=1, errors=1, skipped=16)` |

Sibling legs at the same head and the same source passed: `ubuntu-latest /
Python 3.13` (job `141691255614`), `windows-latest / Python 3.13` (job
`141691255637`) and `windows-latest / Python 3.14` (job `141691255655`). Both
website workflows and CodeQL passed.

The two verbatim failure records, in the order the runner emitted them:

```text
2026-11-30T07:15:12.2053051Z test_failure_timing_out_and_cancellation_are_distinguishable (test_supervisor_deterministic_cli.DeterministicCliTests.test_failure_timing_out_and_cancellation_are_distinguishable) ... event journal is busy
2026-11-30T07:15:12.2056741Z FAIL
2026-11-30T07:15:13.4739431Z test_failure_timing_out_and_cancellation_are_distinguishable (test_supervisor_deterministic_cli.DeterministicCliTests.test_failure_timing_out_and_cancellation_are_distinguishable) ... ERROR
```

```text
ERROR: test_failure_timing_out_and_cancellation_are_distinguishable (test_supervisor_deterministic_cli.DeterministicCliTests.test_failure_timing_out_and_cancellation_are_distinguishable)
Traceback (most recent call last):
  File "/opt/hostedtoolcache/Python/3.14.10/x64/lib/python3.14/tempfile.py", line 1051, in __exit__
    self.cleanup()
  File "/opt/hostedtoolcache/Python/3.14.10/x64/lib/python3.14/tempfile.py", line 1055, in cleanup
    self._rmtree(self.name, ignore_errors=self._ignore_cleanup_errors)
  File "/opt/hostedtoolcache/Python/3.14.10/x64/lib/python3.14/tempfile.py", line 1035, in _rmtree
    _shutil.rmtree(name, onexc=onexc, dir_fd=dir_fd, _onexc_kwargs=True)
  File "/opt/hostedtoolcache/Python/3.14.10/x64/lib/python3.14/shutil.py", line 859, in rmtree
    _rmtree_impl(path, dir_fd, onexc)
  File "/opt/hostedtoolcache/Python/3.14.10/x64/lib/python3.14/shutil.py", line 721, in _rmtree_safe_fd
    _rmtree_safe_fd_step(stack, onexc)
  File "/opt/hostedtoolcache/Python/3.14.10/x64/lib/python3.14/shutil.py", line 803, in _rmtree_safe_fd_step
    onexc(func, path, err, direntry=orig_entry, dir_fd=parent_fd)
  File "/opt/hostedtoolcache/Python/3.14.10/x64/lib/python3.14/shutil.py", line 754, in _rmtree_safe_fd_step
    os.rmdir(name, dir_fd=dirfd)
OSError: [Errno 39] Directory not empty: '/tmp/tmprmw7j6q8/cancelled'
```

```text
FAIL: test_failure_timing_out_and_cancellation_are_distinguishable (test_supervisor_deterministic_cli.DeterministicCliTests.test_failure_timing_out_and_cancellation_are_distinguishable)
Traceback (most recent call last):
  File "<runner-workspace>/tests/portable/test_supervisor_deterministic_cli.py", line 124, in test_failure_timing_out_and_cancellation_are_distinguishable
    self.assertEqual(deterministic_cli.main(
        ["cancel", "--state", str(state), "--authorization", token]), 0)
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 6 != 0
```

Exactly one substring is redacted in the third block: `<runner-workspace>`
stands in for the runner's own checkout prefix, which the repository audit
refuses to see published as a host POSIX user path. Nothing else in the failure
records is altered — the test path, line number, assertion expression, error
value and every message are verbatim — and the unredacted log is reproducible
with
`gh run view 46372136963 --log-failed --job 141691255662`.

## 2. Causal chain

The chain is short and every step is in code that this pull request does not
touch.

1. `deterministic.run` takes the journal lock around validation and the durable
   attempt fence, and deliberately releases it before execution begins so an
   authorized cancellation can be written while the child runs. The comment at
   `deterministic.py:843-845` states that contract, and the fence write
   `_write_once(root / "attempt.json", ...)` at `deterministic.py:858` happens
   **inside** the `with journal_lock(root)` block that closes at line 859.
2. The test therefore observes `attempt.json` through a 20 ms file-existence poll
   loop (`for _ in range(600)`, lines 112-116) and calls
   `deterministic_cli.main(["cancel", ...])` from the main thread while `run` is
   still executing in another thread.
3. `attempt.json` becomes visible a few bytecodes before the lock descriptor is
   closed, so a cancellation that lands in that gap enters
   `deterministic.cancel` → `with journal_lock(root)` (`deterministic.py:1045`) →
   `_lock(fd)` → non-blocking acquire → `EAGAIN`/`EACCES` →
   `LockBusy("event journal is busy")` at `_private_storage.py:152`.
4. `LockBusy` derives from `OSError`, and `deterministic_cli.main` routes
   `QueueError`/`OSError` to exit `6` (`deterministic_cli.py:177`). That is the
   observed `AssertionError: 6 != 0`. The bare `event journal is busy` string —
   not the `...; no append attempted` form produced by `journal.py`'s
   `_storage_error` — identifies the raise site as `journal_lock` itself rather
   than the append path.
5. The assertion at line 124 precedes `thread.join(60)` at line 128, so the
   failure unwinds the test with the run thread and its 30-second child still
   live. `TemporaryDirectory` cleanup then deletes a directory that is still being
   written, which is the `Directory not empty` error. **That error is a
   consequence of the first, not a second defect.**

## 3. Measured lock semantics on this host

The remaining question the code alone cannot settle is whether a second
`journal_lock` in the *same process* is refused. If it were permitted, the window
in step 3 could not produce a busy error and the mechanism would be wrong. A
bounded probe, kept outside the repository, holds the fence lock and attempts the
same read-only acquire that `cancel` performs:

```text
platform: win32 python: 3.13.17
writer.lock created
outer lock: held (as deterministic.run holds it at the fence)
outer+inner: REFUSED -> LockBusy event journal is busy
sequential reacquire after release: ok
```

This establishes two things: the second in-process acquire raises exactly the
exception and message in the hosted log, and the failure mode is a property of the
locking contract rather than of one platform's `flock`. POSIX uses
`fcntl.flock(fd, LOCK_EX | LOCK_NB)` (`_private_storage.py:87-88`) and Windows
uses `msvcrt.locking(fd, LK_NBLCK, 1)` (`_private_storage.py:74-75`); both are
non-blocking, which is why the operation reports busy instead of waiting.

**Limits of this measurement.** It demonstrates exception identity and the
in-process refusal, not the timing. The race itself was not reproduced locally:
this host is Windows, and no Linux environment is available here (no WSL
distribution is installed and no container runtime is present). The probe is not
evidence about how often the window is hit, and it is not a substitute for
reproduction on the affected runner.

## 4. Attribution: independent and pre-existing

The failure is **not attributable to this pull request**. Five independent lines
of evidence:

1. **The diff does not contain the code.** `git diff --name-only 5ebf9db HEAD --
   src/deskmate_formats/supervisor src/deskmate_formats/observer
   tests/portable/test_supervisor_deterministic_cli.py
   tests/portable/test_supervisor_deterministic.py` is empty. The campaign's
   changeset is `src/deskmate_formats/perf/*`, its test module, the evidence
   generator, and documentation.
2. **The code predates the branch.** The failing test module was last changed by
   `5b66328` (2026-11-26), `deterministic.py` by `abab1bf` (2026-11-27) and
   `_private_storage.py` by `2aa9bd5` (2026-11-06, PR #55).
3. **It was already seen on an unrelated head.** The same symptom was recorded
   before this campaign existed: run `46253350259`, job `141316382779`,
   `ubuntu-latest / Python 3.13`, head `6c277f3`, failing
   `test_supervisor_deterministic.DeterministicTests.test_authorized_cancellation_interrupts_a_running_attempt`
   with the same `LockBusy: event journal is busy` from
   `_private_storage.py:152` through `deterministic.cancel` at
   `deterministic.py:1045` (`Ran 2035 tests in 98.508s`,
   `FAILED (errors=1, skipped=16)`). That record is
   [§6 of the A3 head-resolution research](../research/portable-test-optimization-002-a3-head-resolution-20261129.md).
   A *different* test in the same module failed there with the same root cause,
   which is what an ordering race looks like and what a change in one campaign's
   code does not.
4. **Three of four legs passed on identical source.** The failure is
   order-and-timing dependent, not source dependent; the same bytes ran to
   completion on the sibling Ubuntu leg and both Windows legs.
5. **No production behaviour was altered here.** Nothing in the locking,
   cancellation or journal path was modified, and no gate was relaxed.

One honest qualification: this campaign adds 45 portable tests, so the matrix
runs a larger suite (2145 tests here against 2035 at the earlier occurrence).
Added load can change the *probability* of landing in a microsecond-wide window.
That is increased exposure, not causation: the window, the readiness probe and
the non-blocking lock all exist unchanged on `main`.

## 5. What was not done

- No assertion was weakened, skipped or marked expected-failure.
- No retry, re-run or backoff was added, in tests or in production.
- No timeout was raised.
- No production Supervisor, journal or locking code was modified.
- No `TemporaryDirectory` ignore-cleanup-errors flag was added to hide the
  secondary error.
- The failing test was not deleted, quarantined or moved.

## 6. Prior investigation: Antigravity Research 003

**No Antigravity Research 003 artifact is available, and the interrupted
investigation is not assumed complete.** A bounded inspection of the laboratory
private-evidence tree (`C:\DeskMateLab\private-evidence`, 144 entries) found a
single Antigravity campaign: `antigravity-gemini-pro-process-tree-001`, which is
**Research 004**. Its report (`issue215_research_report.md`) investigates the
Windows `venvlauncher.exe` Job Object topology behind
`test_supervisor_process_tree` issue #215 — a different defect with a different
mechanism and a different platform. Its `exp_process_tree.py`,
`exp_process_tree_results.json`, `job_probe.py` and `verify_fixture_fix.py` are
about process-tree observation, not journal locking.

Nothing in the repository references a Research 003; the usage ledger and the
campaign receipts cite Research 004 only. No 003 material therefore corroborates,
contradicts or bounds this triage, and no conclusion here rests on it.

## 7. Follow-up investigation specification

**Objective.** Decide whether the `run`/`cancel` fence-lock interaction is a
product defect or a test-readiness defect, and make the two deterministic
cancellation tests stable without retries or added timeouts.

**Scope — in.** `src/deskmate_formats/supervisor/deterministic.py` (`run`'s fence
block and `cancel`), the lock-failure surface in
`src/deskmate_formats/observer/_private_storage.py`, and the two tests
`test_failure_timing_out_and_cancellation_are_distinguishable` and
`test_authorized_cancellation_interrupts_a_running_attempt`.

**Scope — out.** The performance harness and its spans, any gate or band, the
portable suite as a whole, other Supervisor procedures, emulator work, and any
blanket retry or timeout increase.

**Hypotheses.**

- **H1 (primary).** The readiness probe is unsound: `attempt.json` visibility
  does not imply the fence lock has been released, so `cancel` can legitimately
  arrive while the journal is busy.
- **H2.** `cancel` has no defined answer for a busy journal, and the CLI cannot
  distinguish it: `JournalBusy` and a genuine I/O failure both exit `6`, so a
  caller cannot tell "retry shortly" from "storage is broken".
- **H3.** The `Directory not empty` error is downstream of the failed assertion,
  because teardown runs before `thread.join`. Falsify by asserting the cleanup
  error disappears once the first failure is removed.

**Experiments.**

- **E1 — deterministic interleaving.** An out-of-tree harness gates
  `deterministic._write_once` for `attempt.json`, calls `cancel` inside the gate
  and expects `LockBusy` every time; a control cancels after the gate opens and
  expects success. Run on hosted Ubuntu CPython 3.13 and 3.14. This converts the
  intermittent failure into a deterministic one without modifying the repository.
- **E2 — exposure.** Run only the two named tests, repeatedly (proposal: 50
  repetitions per leg), on the failing runner image and record the `LockBusy`
  count, the interleaving observed and wall-clock time. A single-test rate
  measurement, not a suite benchmark.
- **E3 — fix evaluation.** Compare two minimal candidates and choose one:
  (a) test-side — replace the existence probe with a bounded, lock-aware
  readiness check (a non-blocking acquire attempt, or waiting on the cancel
  acknowledgement) rather than a sleep; (b) product-side — have `cancel` report a
  structured busy result on `LockBusy` with a documented retry contract and a
  distinct exit code. Prefer the change that leaves production semantics
  explicit over the one that only narrows a window.

**Acceptance criteria.** E1 reproduces deterministically on both interpreters;
after the chosen change the two tests show zero `LockBusy` arrivals at the
assertion across E2's repetitions on both Ubuntu legs; no sleep, retry loop,
timeout increase or assertion relaxation is introduced; a regression exists that
fails against the unfixed ordering rather than passing intermittently.

**Deliverables.** A research report with the measured rates and the falsified or
confirmed hypotheses; the minimal fix as its own reviewed change with its own
receipt; a dedicated issue, because none exists today (searches for
`journal is busy`, `LockBusy cancellation` and `cancellation lock contention`
return no issues). Issue #215 is precedent only for how an independent campaign
is run and credited, not for this defect.

**Constraints.** This work must not ride on the performance-harness pull request
and must not alter its receipts. Production Supervisor behaviour changes need
their own reviewed change. No emulator, no paid provider, no hosted CI polling.

## 8. After the reconciliation: the matrix recovered at `80321b0`

The hosted matrix at `80321b082933c13610a7125b3afff5f07a50ea60` completed with
every workflow passing, including the Linux portable leg that failed at
`567af76`.

This is a bounded negative observation, not a fix and not evidence that the
defect is gone. Between the two heads no Supervisor, journal or
`test_supervisor_deterministic_cli` file changed; the only code changes in that
range arrived by merging main's PR #257. The failing test is still unmodified,
no retry, timeout or assertion adjustment was made, and the ordering race
analyzed in §2 is untouched. The appropriate reading is the one §4 already
gave: intermittent, source-independent, and still open under §7's follow-up
specification, which needs its own reviewed change and issue.

## 9. After the third reconciliation

The campaign branch merged `origin/main` again, at
`8f72ca601c1ed1e4a84726d8ed530b62d6522b37` (FR-07 cross-application FF1, PR
#256), as merge `0ad2039` while keeping its head content unchanged. Nothing in
this triage record was edited: the job identifiers, the tracebacks in §1 and the
analysis in §2 stand as recorded.

No new hosted run was inspected and CI was not polled. The reading of §8 is
unchanged and still applies — the passing matrix at `80321b0` is a bounded
negative observation, and this merge neither addresses nor worsens the race,
because it changed no Supervisor, journal or `test_supervisor_deterministic_cli`
file. §7's follow-up specification remains the route for a real fix.
