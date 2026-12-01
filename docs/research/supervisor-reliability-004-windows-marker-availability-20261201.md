# Supervisor reliability 004 — Windows process-readiness marker availability

Date: 2026-12-01
Campaign: `freebuff/supervisor-reliability-004-marker-availability`
Branch worktree: provider-managed directory of this campaign's branch
Base commit: `164200047c5a09fde0385866e9ac695093f603c7` (`origin/main`, PR #243)
Failure under investigation: PR #252 head `47d0a0ca101852960f7c0b33950877bd49318162`,
workflow run `46535419757`, job `142260022052`, `windows-latest / Python 3.14.10`
Scope: `tests/portable/test_supervisor_process_tree.py`; no production module changed
Predecessors: [correction 001](supervisor-process-tree-correction-001-20261129.md) (PR #249/#247),
[the observation contract](process-tree-observation-20261127.md)

## 1. Outcome

The failing read was refused by Windows, not by the marker's contents. The refusal is
a **transient sharing restriction** — the class a reader meets while the file it is
reading is open for replacement elsewhere — the marker was readable again afterwards,
and the hosted rerun passed with no source change. **Which process held that file on the
runner is unresolved (§5).** Reproducing the exception proves the mechanism, not the
holder, and this record claims nothing more than that.

The correction is nevertheless **not** "retry a Windows `PermissionError`". The
measurement that decided the design is §4.1: a sharing restriction and a permanent
access denial are **the same exception** — `PermissionError`, `errno` 13, `winerror`
`None`, `strerror` `"Permission denied"`, path appended. A filter on the exception would
have to either swallow both or distinguish neither, and `winerror == 32` would not have
caught this failure at all, because the CRT reports the sharing violation through
`errno` alone. What separates the two is only what happens next: the transient refusal
clears, the permanent one does not.

So the fixture gained a fourth marker state. `read_marker()` now answers `ABSENT`,
`PARTIAL`, `COMPLETE` or **`INACCESSIBLE`**, and `await_marker()` waits on the last one
inside the poll bound it already had and **raises the retained refusal** if the marker is
still unreadable when that bound runs out. An unreadable marker is never `COMPLETE`,
never `PARTIAL` and never absence; a permanent denial is never converted into a timeout,
a `None` or an empty publication. No production code changed, no timeout was raised, no
retry loop was added, and every existing assertion — owner/child PID premises, the
non-atomic publication regression, the cleanup identity guards — is unchanged.

## 2. The failure, exactly

| Field | Value |
| --- | --- |
| Pull request | #252, `freebuff/performance-harness-reliability-002` |
| Head that failed | `47d0a0ca101852960f7c0b33950877bd49318162` |
| Workflow run | `46535419757` |
| Job | `142260022052`, `windows-latest / Python 3.14.10` |
| Test | `test_supervisor_process_tree.ProcessTreeTests.test_enumeration_limits_are_never_reported_as_complete` |
| Job totals | `Ran 2211 tests in 552.883s`, `FAILED (errors=1, skipped=33)` |

The traceback, reproduced from the hosted log with the runner's temporary directory
replaced by `<runner-temp>` (the only alteration; the audit refuses host user paths in
repository content). Frame paths are likewise shortened to the module names:

```text
ERROR: test_enumeration_limits_are_never_reported_as_complete (...ProcessTreeTests)
Traceback (most recent call last):
  File "...\tests\portable\test_supervisor_process_tree.py", line 538, in test_...
    _, claim, _ = self.spawn()
  File "...\tests\portable\test_supervisor_process_tree.py", line 201, in spawn
    published = await_marker(marker)
  File "...\tests\portable\test_supervisor_process_tree.py", line 157, in await_marker
    status, value = read_marker(path)
  File "...\tests\portable\test_supervisor_process_tree.py", line 134, in read_marker
    text = path.read_text(encoding="ascii")
  File "...\Lib\pathlib\__init__.py", line 787, in read_text
    with self.open(mode='r', ...) as f:
PermissionError: [Errno 13] Permission denied: '<runner-temp>\spawned'
```

Three details matter more than the stack:

1. It is the **reader** that was refused. `os.replace` in the spawner succeeded (or at
   least did not raise), which is why the failure is at line 134 and not in the child.
2. There is **no `[WinError N]`** in the message. CPython's `open()` reaches the CRT's
   `_wopen`, which reports a sharing violation through `errno` only. The hosted message
   is therefore indistinguishable, byte for byte, from the message a permanent denial
   produces (measured in §4.1).
3. The failing test is `test_enumeration_limits_are_never_reported_as_complete`, but the
   refusal happened in `spawn()`, before the enumeration code ran. Nothing about
   enumeration limits, process-tree observation or the truncation verdict is implicated.

The rerun at the same head passed with no source change, which is a fact about
frequency, not about the fixture being correct.

## 3. Interpreters and host

| Role | Version | Size | SHA-256 |
| --- | --- | --- | --- |
| System CPython (`…\Python313\python.exe`) | 3.13.17 (`64e080d`, Oct 21 2026), MSC v.1944 64-bit | 105 696 | `7c2fc2b303a4ee3cc14cc17b47bc6e8bca98c78792edd123b846a560da44b203` |
| This campaign's copy-mode environment (`…\sr004-venv\Scripts\python.exe`) | same build | 255 200 | `4e67d9e9a3673aa7b6219f1280d5ec3f1b6c0d5bd98ea8688c72d0cb7582d664` |
| `…\Python313\Lib\venv\scripts\nt\venvlauncher.exe` | template for the copy above | 255 200 | `4e67d9e9a3673aa7b6219f1280d5ec3f1b6c0d5bd98ea8688c72d0cb7582d664` |

The environment was created with `python -m venv --without-pip`, which copies the
template because this account cannot create symbolic links. The two digests are the same
ones correction 001 recorded, so this is the same wrapper the earlier process-tree work
measured. `_direct_interpreter()` selects `sys._base_executable` there, so the fixture's
topology is the launcher-free one correction 001 qualified; the tests were not re-proving
#215 and this campaign changed nothing about that selection.

Host: Windows 10 Pro `10.0.19045`, AMD64, Git `2.56.0.windows.2`.

**No Python 3.14 interpreter is installed on this host**, so the failure was not
reproduced on the interpreter it was reported on (§9).

## 4. Measurements

All probes are bounded, run with privately owned synthetic files in a temporary
directory, start no processes, touch no emulator and no project code, and are kept
outside Git with their transcripts. They use `Path.read_text` and `os.replace` exactly as
the fixture does.

### 4.1 A sharing refusal and a permanent denial are the same exception

One read each, on files this campaign created:

| Read | Result |
| --- | --- |
| File free | text returned |
| File held by `CreateFileW` with `dwShareMode = 0` (a sharing violation) | `PermissionError`, `errno` 13, `winerror` **`None`**, `strerror` `'Permission denied'`, path appended |
| Path is a **directory** (a permanent denial) | `PermissionError`, `errno` 13, `winerror` **`None`**, `strerror` `'Permission denied'`, path appended |
| Path absent | `FileNotFoundError`, `errno` 2, `winerror` `None` |

The second and third rows are the same exception by every field Python exposes, and the
second is exactly what the hosted job reported. **This is why the correction is a state
and a bounded wait rather than an exception filter**: nothing in the exception says which
one it was. Releasing the holder makes the read succeed; nothing makes a directory become
readable. The two are separated by outcome and by nothing else.

### 4.2 The fixture's own read and its own replacement produce the hosted refusal

No anti-virus, ACL or third party is needed to produce it. One synthetic pair, the shape
the fixture uses — a writer that publishes `"1234 5678"` through a pending file and
`os.replace`, and readers polling the marker with `Path.read_text`:

| Reader open mode | Replacement attempts | Replacements completed | Polls | Reader refusals | Writer refusals |
| --- | --- | --- | --- | --- | --- |
| `Path.read_text` (the fixture), 2 readers | 3 000 | 185 | 30 668 | **7 118** (`errno` 13, `winerror` `None`) | 2 815 (`errno` 13, `winerror` 5) |
| `FILE_SHARE_READ\|WRITE\|DELETE`, 2 readers | 3 000 | 553 | 144 439 | **0** | 2 447 |
| no reader | 1 500 | 1 500 | — | — | **0** |
| `FILE_SHARE_READ\|WRITE\|DELETE`, 2 readers | 1 500 | 184 | 24 273 | **0** | 1 316 |
| `Path.read_text`, 2 readers | 1 500 | 68 | 18 056 | **6 551** | 1 432 |

Every reader refusal in that table is `PermissionError [Errno 13] Permission denied` with
the marker path — the hosted exception, reproduced from the fixture's own two
participants. Nothing else in the probe touched the path.

Two readings of the same table:

* A reader whose open does **not** grant `FILE_SHARE_DELETE` is refused while the
  destination is being replaced; a reader that grants it is refused **never** (0 of
  24 273 and 0 of 144 439), and 0 of 453 260 opens across 20 000 replacements. The
  fixture's `Path.read_text` is the first kind.
* The replacement is itself refused while any handle is open on the destination, in both
  reader modes. Isolated in a separate probe: with no handle the replace succeeds, with
  one handle open — sharing everything or nothing — it fails `[WinError 5] Access is
  denied`, and succeeds again once the handle is closed. So this is not a property of a
  hostile share mode; the destination being open at all is enough. The kernel-level
  reason was not established here and is not needed for the correction, but §9 records
  what it implies.

Under sustained contention those rates are high because the two participants overlap
constantly. In the fixture there is **one** replacement per `spawn()` and a 20 ms poll
interval around a read that takes tens of microseconds, so the overlap per test is rare —
which is what a single occurrence across this fixture's history, with a clean rerun at
the same head, looks like.

### 4.3 What could not have caused it

* **Not a permanent denial.** A denied path stays denied; the same head passed on rerun,
  and a fresh `TemporaryDirectory` is created per test, so no attribute or ACL survives
  from an earlier test. The directory control in §4.1 is what a permanent denial looks
  like and it never clears.
* **Not the interpreter.** The refusal arises at `io.open`, below the `pathlib` rewrite
  that appears in the stack only because `read_text` is where the open happens, and the
  same loop had been reading that path successfully. Whether a 3.14 `pathlib` change could
  alter which Windows sharing rule the underlying open meets is not something this host
  can test (§9); nothing in the stack suggests it does.
* **Not the payload or the fixture's logic.** The marker was being replaced at the time,
  so its contents were irrelevant to the failure; the refusal happens in `open`, before
  any byte is read.
* **Not this pull request.** The fixture is byte-identical between the campaign's base
  `1642000` and PR #252's head `47d0a0c`. The pull request does reach one Supervisor
  module, and it is unrelated to process observation: `repository_audit.py` loses two
  `corkboard/*` entries from the synthetic note-storage list the repository audit
  checks. Nothing it touches creates, opens or replaces a marker.

### 4.4 Negative controls

| Control | Result |
| --- | --- |
| No handle, writer alone | 1 500 / 1 500 replacements succeed |
| One handle open on the destination | replace refused `[WinError 5]`; succeeds after close |
| Reader granting `FILE_SHARE_DELETE` | 0 refusals in 453 260 opens, 0 in 168 712 polls |
| Free marker read | succeeds, not refused, not `ABSENT` |
| Absent marker | `FileNotFoundError`, still read as `ABSENT` after the correction |
| Malformed payloads (`''`, `'1234'`, `'1234 5678 9'`, `'abc def'`) | read as `PARTIAL`, never `COMPLETE`, before and after |
| Pre-correction read against a clearing refusal | raises `PermissionError` (the hosted failure) |
| Corrected read against the same refusal | returns `(1234, 5678)` once the holder releases |
| Corrected read against a permanent denial | raises `PermissionError` after the bound, same object |

## 5. Attribution: a reproduced mechanism and an unresolved holder

**Established.** A read of the marker can be refused with exactly the hosted exception,
from a transient sharing restriction, with no permanent defect and no third-party
software required; the fixture's own publication pair produces it; it clears; and the
resulting exception cannot be told apart from a permanent denial by any field Python
exposes.

**Not established.** Which holder refused that one read on the runner. The candidates are
the fixture's own `os.replace` (measured to refuse readers that do not grant
`FILE_SHARE_DELETE`, §4.2), a scanner such as Defender's real-time protection, and any
other process that happened to open the freshly created file. The hosted runner's
software inventory cannot be inspected from this host, no anti-virus was observed, and
the event was not reproduced on the runner. This is a limitation, not a result, and
reproducing the mechanism does not narrow it: §4.2 shows what *kind* of holder refuses
such a read, not which one refused this read.

**Why the correction does not depend on resolving it.** Every candidate is a transient
sharing restriction, and the fixture's correct behaviour is the same for all of them:
re-observe within the bound already in force, and keep the error if the refusal survives
the bound. If a future occurrence turns out to be permanent, the fixture says so with the
operating system's own exception instead of a timeout — which is more than it did before.

## 6. Correction

`tests/portable/test_supervisor_process_tree.py` only.

* **`read_once()`** is the one low-level read and answers `PRESENT`, `ABSENT` or
  `INACCESSIBLE`, carrying the `PermissionError` in the last case. `FileNotFoundError` is
  absence; every other `OSError`, and every non-`OSError`, propagates untouched. A
  directory at the path is not special-cased: Windows reports it as `PermissionError`, so
  it reads as `INACCESSIBLE` and stays visible as a raised refusal at the bound, while
  POSIX's `IsADirectoryError` propagates like any other non-`EACCES` error (corrected
  after review; the docstring previously claimed directories propagate everywhere).
* **`read_marker()`** keeps its four-value contract: `ABSENT` (nothing at the path),
  `PARTIAL` (a file that is not yet two integers, including the empty one), `COMPLETE`
  (both PIDs from one read) and now `INACCESSIBLE` (the read was refused).
* **`await_marker()`** keeps the fixture's original bound — 600 polls at 20 ms — and only
  changes what the last observation means. A refusal is waited on, not accepted; the
  retained refusal is dropped as soon as any other observation arrives, so an old
  transient refusal cannot outlive the condition that caused it; and if the last
  observation the bound allows is still a refusal, **that exception is raised**.
* **`await_pids()`** is the same contract for the single-PID files the Windows grandchild
  test's synthetic scripts write in place, replacing that test's duplicated
  `path.exists() and path.read_text()` (which read each file twice per poll and had the
  same unchecked exposure). It polls every outstanding file under **one** deadline and
  returns `(found, refused)` — the values that arrived plus any refusal still standing —
  so the caller can register cleanup for what it did read before it reports the failure.
  It replaced an `await_pid()` that the first version of this correction introduced as two
  sequential calls; two waits would each have been allowed the whole of what is meant to
  be a single bound, doubling the fixture's permitted wait to approximately 24 s.
* **`hold_against_readers()`** is a test helper: `CreateFileW` with `dwShareMode = 0`,
  which is the only way to create the real sharing violation deterministically. It returns
  a `HeldFile`, which owns the handle: `close()` takes a lock, closes at most once and
  records that it did, so the releasing thread and the regression's `finally` cannot
  double-close the handle however the test fails.

Three regressions were added, and the module went from 14 to 17 tests. Nothing was
removed, relaxed or skipped that was not already platform-skipped:

1. `test_a_refused_read_is_its_own_state_and_is_waited_for` (portable, injected refusal):
   `INACCESSIBLE` is distinct from `ABSENT`, `PARTIAL` and `COMPLETE`, the refusal is the
   error object itself, and the pair is returned once the refusal clears. **Against the
   pre-correction fixture this test errors**, which is the hosted failure.
2. `test_a_refusal_that_persists_is_raised_not_converted` (portable, injected refusal):
   a refusal that outlives the bound surfaces as **the same exception object**, so it can
   never become `None`, absence or a value.
3. `test_a_sharing_refusal_and_a_permanent_denial_differ_only_in_outcome` (Windows, both
   refusals real): requires each control to arrive as `PermissionError`, then requires the
   clearing one to publish the complete pair and the permanent one to raise. The
   field-by-field equality is recorded in §4.1 as a **measured observation of this host**
   and is deliberately not asserted: a future Windows or CPython that reports the two
   differently would not make this fixture wrong, because it never depends on telling them
   apart. Its release is coordinated rather than timed (see §11).

The descheduled-spawner regression keeps `partial == []` exactly as it was. It now
counts refused polls separately and reports the count only in the failure message,
because a refused poll observed nothing either way: counting it as absence is the
conflation that regression exists to forbid, and counting it as a partial publication
would report a writer defect that was not seen. A non-atomic writer cannot hide behind
either bucket — it produces `PARTIAL` observations, which it does not grant.

## 7. What was deliberately not changed

| Temptation | Why not |
| --- | --- |
| Catch `PermissionError` and keep polling | Swallows permanent denials: a denied marker would be reported as "never published", which is a false statement about the fixture |
| Retry only when `winerror == 32` | Would not have caught this failure: the CRT reports sharing violations through `errno`, with `winerror` `None` (§4.1) |
| Distinguish by `errno`/`winerror`/message | They are identical on this host; the probe in §4.1 compares them field by field |
| Make identical fields part of what the fixture requires | Would fail a future Windows or CPython for a difference the fixture does not depend on; the equality is a recorded observation, and the contract is behavioural (§6, §11) |
| Keep the two waits sequential | Each would be allowed the whole bound, doubling a permitted wait the fixture's own history set at approximately 12 s (§11) |
| Raise the poll rate or the timeout | Not needed: the refusal clears within milliseconds, and the existing bound already covers it. Raising it would change what the fixture waits for to hide a race |
| Add an unconditional retry around `os.replace` | Forbidden by the task, and it would hide the writer-side refusal in §9 rather than answer it |
| Open the marker with `FILE_SHARE_DELETE` via `ctypes` in the fixture | Measured to remove the reader refusal, but it puts a Windows-specific open in a portable fixture and leaves the writer side untouched; the state machine covers both platforms and both holders without one |
| Accept `INACCESSIBLE` as absent | It is the same conflation that `PARTIAL` was introduced to stop |
| Change production `process_tree` or the Supervisor | Nothing in the observation contract is at fault; `git diff --name-only origin/main...HEAD -- src` is empty |

## 8. Verification

All runs from this campaign's worktree with `PYTHONPATH=src`.

| Check | Result |
| --- | --- |
| `test_supervisor_process_tree`, system CPython 3.13.17 | 17 tests, `OK (skipped=2)`, 7.888 s |
| `test_supervisor_process_tree`, copy-mode environment 3.13.17 | 17 tests, `OK (skipped=2)`, 8.685 s |
| Residual processes after both runs (`python*.exe` command lines enumerated) | 0 |
| Control: pre-correction read vs corrected read, same refusals | 5 cases, as tabulated in §4.4 |
| `ruff check src tests/portable tools` | all checks passed |
| `python -m reuse lint` | 2 486 / 2 486 files compliant |
| `python tools/audit_repository.py` | passed; 558 draw-comparison artifacts and 176 documentary site images checked |
| `python -m build --no-isolation` | sdist and a 664 785-byte `0.1.0.dev0` wheel built |
| `git diff --name-only origin/main...HEAD -- src` | empty |

One qualification, recorded rather than retried until green. CPython 3.13 does not
ship `setuptools` or `wheel`, so the default isolated build was started once and did
not complete inside the command's time bound; it is not claimed as a passing check.
The wheel above was built with `--no-isolation` after installing those two build
tools into the interpreter's user site — the same packages the isolated environment
would have fetched. Nothing in the built distribution differs because of the method:
the wheel carries no test or fixture member.

The two skips are the module's existing POSIX-only tests, which skip on this host for the
same reason correction 001 recorded: no POSIX interpreter is available in the laboratory.

Cleanup: every probe used a `TemporaryDirectory` and closed its handles. After review the
release path is stronger than a `finally` that closes a handle it may no longer own: the
handle is a `HeldFile` with one owner, the releasing thread is joined on every path and
asserted finished, and each PID the process-tree fixture reads is registered for cleanup
before any assertion can fail, including the case where its sibling marker stays
unreadable. No probe or test process was left behind, and no emulator was launched. The residual-process check enumerated `python.exe`
command lines and matched this campaign's own markers (§9).

## 9. Limitations and residual exposure

* **Not reproduced on the failing interpreter.** The failure was reported on
  `windows-latest / Python 3.14.10`; this host has CPython 3.13.17 only. Nothing measured
  here is version-specific — the mechanism is a Windows sharing rule reached through the
  CRT, not a `pathlib` or 3.14 behaviour — but the reproduction is on 3.13.
* **The specific holder on the runner is unknown** (§5). The mechanism class is measured;
  the particular opener is not.
* **A second exposure of the same class is measured and not fixed.** §4.2 shows the
  spawner's own `os.replace` is refused while the fixture's reader holds the destination
  — in a sustained-overlap probe, most of the time. In the fixture that would kill the
  spawner and surface as `"the synthetic spawner never published both PIDs"`, a different
  failure from the reported one, so it is out of this campaign's scope and no retry,
  backoff or share-mode change was added for it. It is a real hazard for this fixture and
  deserves its own bounded investigation, with the same rule: no unconditional retry, no
  timeout increase.
* **`await_marker()` waits the full bound before raising** a permanent denial, which costs
  up to 12 s in a genuine failure. That is the fixture's original bound, not a new one,
  and it is paid only when something is actually wrong.
* The two POSIX-only tests skip here, as before; the portable refusal tests run on both
  platforms because they inject the refusal rather than provoking it.
* **No residual processes.** The check enumerated `python.exe` command lines and matched
  this campaign's own markers — the probe and control script names, the fixture module
  name and the spawner's own source string — and found none. Two `python.exe` processes
  belonging to an unrelated project appeared in that listing; they were left untouched,
  and no other campaign's files, worktrees or processes were inspected.

## 10. Handoff and receipts

Usage accounting is in the [startup](../evidence/agent-usage/freebuff-supervisor-reliability-004-20261201-startup.json)
and [completion](../evidence/agent-usage/freebuff-supervisor-reliability-004-20261201-completion.json)
receipts. Model identity, tokens, quota and paid spend are not observable from the agent's
tools and are recorded as unknown.

The pull request carries this record, the fixture change and its three regressions. CI is
not polled: pending checks are a valid producing-campaign handoff, and the independent
reviewer owns the run after it.

Visual exemplars: not applicable. The evidence is exception fields, poll counts and test
output; there is no visual state to publish.

## 11. Independent-review corrections

The independent review of head `109e8fae073f76a526bd8a7fabc56b43a5354c97` raised eight
findings. A targeted review of head `e4fa9385138052cccbc1ab5edeb58dd054508615` then
raised a ninth, about how the shared wait keeps a refusal; it is the last row below. The
measured results in §4 are unchanged, the four marker states are unchanged, and nothing
in the observation contract moved; the corrections are to the fixture's waiting,
ownership and documentation.

| Finding | Disposition |
| --- | --- |
| The grandchild fixture's two waits could consume two separate bounds | `await_pid()` became `await_pids()`, which polls every outstanding file under **one** deadline. The permitted wait is again approximately 12 s, not twice that, and a chain that never appears reports in one bound |
| Cleanup was registered only after both markers had been read | The shared wait returns whatever arrived, the test registers `clean_member` for each PID it got **before** any assertion, and only then raises a refusal that is still standing — so a member that was read is ended even when its sibling stayed unreadable |
| The regression's thread and its `finally` could both close the same handle | `hold_against_readers()` returns a `HeldFile` that owns the handle. `close()` takes a lock, closes at most once and records it, so the two parties cannot double-close it and neither depends on the other's bookkeeping |
| The release was timed (`time.sleep(0.25)`) | The releasing thread waits on an event that the wait itself sets on its first refused poll, so the release lands inside the wait deterministically instead of at a guessed instant. The thread is joined on every path and asserted finished, and is never started if the test fails before it |
| `read_once` said a directory propagates immediately | Corrected: Windows reports a directory as `PermissionError`, so it is `INACCESSIBLE` and raised at the bound; POSIX's `IsADirectoryError` propagates. The docstring now says which platform does which instead of generalising one |
| The regression required identical exception fields | The equality is kept as a **measured observation of this host** (§4.1) and is no longer asserted. The test requires that both refusals arrive as `PermissionError` and that behaviour separates them — the contract the fixture actually depends on |
| The original holder could be read as established | §1, §5 and the test class's docstring now state that the holder is unresolved and that reproducing the mechanism is not identifying it |
| One `refused` variable was shared by every path in `await_pids` | A sibling's `ABSENT` or `PARTIAL` observation overwrote a persistent denial in the same polling cycle, so a denial was reported only when the denied path happened to be read last. Each path now has its own slot, cleared only by **that path's** own next non-refusal read, and the report is the first refusal still standing in argument order. The regression denies one path and leaves another absent in both orders: against the single-slot helper the `denied`-first order fails, which is the order the chain fixture does not use |
| Visibility, partial publication and assertion strength | Re-checked: a persistent refusal still raises the same exception object, `PARTIAL` is still a distinct state counted by the descheduled-spawner regression, and every PID premise and identity guard is intact. The diff removes no assertion except the field-equality comparison above, which was demoted deliberately |

The ninth correction leaves the rest of this section intact: one shared deadline for both
PID files, cleanup registered as each verified PID arrives (including when a sibling stays
unreadable and its refusal is raised), the single-owner `HeldFile`, the coordinated
release, and every visibility, partial-publication and identity assertion are unchanged.
Only the bookkeeping that decides *which* refusal is reported moved.

Nothing else changed: no broad retry, no timeout increase, no production Supervisor
module, no emulator and no hosted CI poll. The writer-side replacement hazard of §9 is
still a separate investigation and was not addressed here.

## 12. An additional hosted observation, in a different module

The Windows leg of this campaign's first head reported a second failure, and it is not this
fixture's. It is preserved with its provenance and scoped as a separate candidate rather
than corrected here: [hosted Supervisor protocol transport
triage](supervisor-protocol-hosted-transport-triage-20261201.md).

| Field | Value |
| --- | --- |
| Workflow run / job | `46598554008` / `142473778167`, `windows-latest / Python 3.13` |
| Head | `109e8fae073f76a526bd8a7fabc56b43a5354c97` |
| Test | `test_supervisor_protocol.AppServerTests.test_approval_requires_exact_session_association_and_identity` |
| Sub-tests | `string-approval` and `file-approval` |
| Totals | `Ran 2226 tests in 655.525s`, `FAILED (errors=2, skipped=33)` |
| Exception | `TransportError: app-server stdout closed`, at the peer's stdout EOF |

Both the failing test and the transport it exercises are byte-identical at this campaign's
base and head, and `git diff --name-only 1642000...HEAD -- src` is empty, so this campaign
cannot have changed the code that failed; the triage record lists the blob hashes. No
protocol correction was attempted here, and none of the measured results in §4 depend on
that failure.

One bounded observation from the same log is worth stating plainly: the marker fixture
contributed no error to that run. That is consistent with the correction working, and it is
not proof that a refusal cannot recur — a single pass says nothing about a rare sharing
event, and the limitation in §5 (which holder refused the original read) is unchanged.
