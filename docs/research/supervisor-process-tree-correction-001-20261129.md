# Supervisor process-tree correction 001: the fixture owned a launcher chain

Date: 2026-11-29
Campaign: `freebuff/supervisor-process-tree-correction-001`
Base commit: `7290f5e25d092a84590a772c1c80d1d745b08638` (`origin/main`, PR #246)
Issue: [#215](https://github.com/smartyhall/deskmate-formats/issues/215)
Upstream investigation: Antigravity Research 004 on branch
`antigravity/gemini-pro-process-tree-001`, observed model Gemini 4 Hydrogen (High)
Scope: `tests/portable/test_supervisor_process_tree.py`; no production module changed

## 1. Outcome

`ProcessTreeTests.test_an_owner_that_exited_still_reports_a_living_descendant` was
correct and its assertion was right. The fixture, run from a Windows virtual
environment built with copies, started a process that was not the interpreter
executing its code: `Scripts\python.exe` is `venvlauncher.exe`, which starts the
base interpreter one level down inside a job object that also kills that level
when the launcher ends. The test therefore claimed the launcher's number, and the
sleeping child it created sat two levels below it, behind two intermediate
processes whose identifiers were gone by the time the observation ran. The walk
found nothing, and `unknown` with reason `scope-loses-orphans` was the accurate
answer for that topology ([the observation contract](process-tree-observation-20261127.md) §4).

The correction is confined to the fixture: it starts the interpreter the
environment was created from, asserts that the PID it claimed is the process
running the spawner, and asserts that exactly the child that spawner reported is
reachable. `src/deskmate_formats/supervisor/process_tree.py` and every other
production module are unchanged, so a broken parent chain and an uncertain
process identity still report `unknown` and still refuse termination.

After the integration review the fixture is the reconciled form in §5: the same
direct-interpreter selection and PID premise, with A1's atomic publication and
bounded readiness replacing this campaign's first, racy marker read. The
conservative verdicts, the assertions and every production module are unchanged.

## 2. Handoff identity

Every artifact of the upstream investigation was hashed before it was read.
The four digests the report records in its §9 match exactly:

| Artifact | SHA-256 | Report digest |
| --- | --- | --- |
| `exp_process_tree.py` | `dc3ac9c60a90a723e086994ab1d20be890a038f333a9d0c556ce58c4413b1f44` | match |
| `exp_process_tree_results.json` | `924bf2113b80f2acbdda0ff9f061bcdf46bfaac29d67c906896996a66b81f486` | match |
| `job_probe.py` | `d158595171a0fa5b432869c87dc52dba5110d0fbd7748e0743de4e8f826d9a9f` | match |
| `verify_fixture_fix.py` | `fad4f7f2396fd2548efddd287b591ca3f69344c4920ecb2173426af27bd0538e` | match |
| `issue215_research_report.md` | `d7b04835dd9824f30c7f97d40a2908be34bce4156b3bb273ed754f794dfd576f` | none recorded |

The report records no digest of itself, so the last row is an identity to check
against the preserved copy, not a verified match. The report, its scripts and
their transcripts stay outside Git.

## 3. Interpreters

| Role | Version | Size | SHA-256 |
| --- | --- | --- | --- |
| System CPython (`…\Python313\python.exe`) | 3.13.17 (`64e080d`, Oct 21 2026), MSC v.1944 64-bit | 105 696 | `7c2fc2b303a4ee3cc14cc17b47bc6e8bca98c78792edd123b846a560da44b203` |
| This campaign's copy-mode environment (`…\venv\Scripts\python.exe`) | same build | 255 200 | `4e67d9e9a3673aa7b6219f1280d5ec3f1b6c0d5bd98ea8688c72d0cb7582d664` |
| `…\Python313\Lib\venv\scripts\nt\venvlauncher.exe` | template for the copy above | 255 200 | `4e67d9e9a3673aa7b6219f1280d5ec3f1b6c0d5bd98ea8688c72d0cb7582d664` |

The environment was created with `python -m venv --without-pip`, which copies the
template because this account cannot create symbolic links. The copied
`Scripts\python.exe` is byte-identical to `venvlauncher.exe` and differs from the
interpreter it starts, which is the whole mechanism: the two paths named in the
fixture were never the same program. The same template digest is the one recorded
in the convergence baseline 001, portable test performance 001 and canary #204
receipts, so these are the same interpreters the earlier campaigns used.

Host: Windows 10 Pro `10.0.19045`, AMD64. Git `2.56.0.windows.2`.

## 4. Independent reproduction

### 4.1 The reported failure

On the unmodified fixture, with `PYTHONPATH=src`:

| Run | Result |
| --- | --- |
| System interpreter, whole module | 12 tests, `OK (skipped=2)`, 6.670 s |
| Environment interpreter, the reported test alone | `FAIL` in 0.500 s: `AssertionError: 'unknown' != 'alive'` at the descendant assertion |
| Environment interpreter, whole module | 12 tests, `FAILED (failures=1, skipped=2)`, 6.846 s — only the reported test |
| Environment interpreter, `test_supervisor_job_object` | 4 tests, `OK`, 1.291 s |

This matches the upstream investigation and the convergence baseline 001
observation exactly, including the 0.373–0.515 s failure window. CI was green
because it runs on a system interpreter that has no launcher.

### 4.2 The topology the fixture built

A separate probe started the same shape as the fixture — one owner that starts one
long-lived child and sleeps — under three interpreter pairings, claimed the
spawned PID, terminated only it with `taskkill /F /PID`, and repeated the
observation. Job facts came from `QueryInformationJobObject` on each process; the
probe used no project code to decide them.

| Case | Chain (spawned → … → sleeping child) | After the owner is force-terminated | Verdict |
| --- | --- | --- | --- |
| environment owner, environment child (the fixture) | `11208` launcher → `7752` spawner → `6424` launcher → `14920` child | `7752` not-found, `14920` **alive** with parent `6424`; walk finds nothing | `unknown` / `scope-loses-orphans` |
| environment owner, base child (upstream §5 case 4a) | `14308` launcher → `14936` spawner → `8760` child | `14936` not-found, `8760` **alive** with parent `14936` (exited); walk finds nothing | `unknown` / `scope-loses-orphans` |
| base owner, base child (upstream §5 case 4b) | `12320` spawner → `14572` child | `14572` **alive** with parent `12320`; walk finds `14572` | `alive` / `live-descendants` |

Two details go beyond the upstream description. The fixture's own "direct child"
is itself a launcher: the process that sleeps is two levels below the owner, so
the claimed child PID was never the process the test believed it had started. And
changing only the child is not enough — case 4a reproduces here, because the
owner's launcher still ends the spawner it holds in its job.

### 4.3 The mechanism

Applying both `KILL_ON_JOB_CLOSE` (`0x2000`) and `SILENT_BREAKAWAY_OK` (`0x1000`)
is what joins the two halves of the failure:

1. `venvlauncher.exe` starts the base interpreter and assigns it to a job whose
   `LimitFlags` are `0x3000`, the two flags above.
2. Because `SILENT_BREAKAWAY_OK` is set, a process that level starts leaves the
   job at creation, so the survivor is never a member of the job that is about to
   be killed.
3. Terminating the launcher closes the last handle to that job, and
   `KILL_ON_JOB_CLOSE` ends the interpreter level inside it — with exit code `0`,
   within about half a millisecond, and with no signal to what it started.
4. The survivor keeps a static `ParentProcessId` naming the interpreter level that
   just exited. Windows never reparents, so nothing in the snapshot names the
   owner as its parent, and a walk that starts from the owner's number reaches
   nothing.

Measured flags for every process in the three cases: both levels started by a
launcher reported `0x3000` with exactly themselves in their job
(`job_pids_count = 1`, parent not a member), and both levels started by the base
interpreter reported no job at all. That is why the same code answers `alive` in
one pairing and `unknown` in the other without any change of behaviour.

## 5. Correction

`tests/portable/test_supervisor_process_tree.py` only. The fixture is a
reconciliation of this campaign's correction with the independent A1 change in
`freebuff/portable-test-optimization-002` (§11), and each half is kept for the
reason it was introduced.

* `_direct_interpreter()` returns `sys.executable` on every non-Windows platform,
  and on Windows `sys._base_executable` when it exists on disk and differs from
  `sys.executable`, falling back to `sys.executable` otherwise. The base executable
  is the interpreter the environment was created from, so starting it adds no
  level; the existence check keeps a stale or absent value from becoming a launch
  error, and the equality check leaves a system interpreter untouched. The
  substitution is Windows-only because that is the only place the extra level has
  been measured (§8), not because the value is unavailable elsewhere.
* `FIXTURE_INTERPRETER` is that value, used for the owner **and** passed to the
  spawner for the child.
* The spawner publishes `"%d %d" % (os.getpid(), child.pid)` into a pending file,
  closes it, and moves it over the marker with `os.replace`. Two values in one
  replaced file are one event, so no reader can observe a half-written pair.
* `await_marker()` performs one bounded wait and reads the payload once per poll,
  returning the pair only when both fields are integers. Absence, an empty file, a
  single value and a non-numeric value all read as “not yet published”; the bound
  is the fixture's original 600 polls at 20 ms.
* `spawn()` asserts that the owner value it read **is** the PID it launched, so an
  interpreter level cannot reappear unnoticed, and the test asserts that exactly
  the child value is reachable before the kill and again after it.

### 5.1 Marker publication and the read that made this an integration issue

The first version of this correction published the pair by opening the marker and
writing into it, then tested `marker.exists()` before reading two values. Those are
two events with a gap: a reader polling on existence can observe the file between
its creation and its contents, and a two-value payload makes the gap wider and the
failure worse than the single value it replaced. Neither the assertion nor the
production code was at fault, but the fixture had itself become a race.

The reconciled form keeps A1's atomic publication and widens the payload, and the
read is a single `read_text()` per poll: existence is never tested separately from
the read it guards, and both values always come from the same publication.

The first form of that read still conflated two different facts. It caught
`FileNotFoundError` and an empty file with the same `fields = []`, so the
descheduled-spawner regression could not count an existing empty marker as a
partial publication: a writer that created the marker and then filled it in place
satisfied “no partial marker was visible to a reader” while producing exactly one.
An existing file with no payload is now `PARTIAL`, distinct from `ABSENT`, and the
regression counts it. A control runs the same deliberately non-atomic writer
against both versions of the regression: the pre-correction form **passes** it (and
19 of its polls during the 0.4 s pause saw an existing empty marker, which it did
not count), while the corrected form **fails** it with
`[()] != [] : a partial marker was visible to a reader`. A writer that emits the
two-value payload in two writes fails both versions — that is the wider window this
section opened — so both shapes are fenced.

### 5.2 Cleanup ownership

The child PID in the marker is only valid while that number still names the child.
`clean_member()` therefore compares the creation stamp captured while the child was
known to be ours and kills only on `verify_process(...) == "alive"`; an
`identity-mismatch`, an unreadable stamp or a vanished process leaves the number
alone. The synthetic child sleeps 30 seconds and expires by itself, which is a
small price for never signalling a stranger. The fixture's existing `clean_tree()`
keeps its own documented authority — it created the tree and has not reaped the
member below it — and no unconditional `kill()` of a recorded PID remains.

The assertion that a genuinely surviving direct child must be reported `alive` is
unchanged, and so is the rest of the test: the owner-gone assertion, the
`stopped()` refusal, and the trailing clean-up and durable-scope check.

Review of the remaining paths found four unconditional `kill()` calls on recorded
numbers: the synthetic owner in `spawn()`, the owner in the descheduled-spawner
regression, and the owner and leaf in the Windows grandchild test. All four are now
identity-checked through the same `clean_member()`. The grandchild test's kill of
the intermediate parent is the test's own act rather than cleanup — it creates the
condition under test — and it now asserts that the number is still `alive`
immediately before it: a narrowing, not a guarantee. `clean_tree()` keeps its
documented authority over the tree it created and kills numbers returned by
`live_pids()`, which verifies each member's identity first, so it too signals only
what it recognises.

This is identity checking, not race-free termination, and the record should not
claim more. There is no portable “kill this number only if it still names instance
X” operation, so an instance can in principle be replaced between
`verify_process()` and `kill()`. Truly race-free termination needs a handle
retained from creation — `OpenProcess` and then `TerminateProcess` on Windows,
`pidfd_send_signal` on Linux — which `Popen` does not hand back and which the
fixture deliberately does not take a platform dependency to obtain. What the
creation stamp buys is that the exposure is two adjacent calls at cleanup instead
of the whole test, and that a mismatch is left to expire instead of being
signalled.

The identity check is a PID comparison rather than a path comparison on purpose.
A negative control that forces the launcher back was first written as a
`samefile()` check on the interpreter's self-report, and it **passed** in exactly
the broken case: `venvlauncher.exe` publishes its own path in
`__PYVENV_LAUNCHER__`, which survives `-I`, so the interpreter it starts reports
the launcher's path as `sys.executable`. Paths agree precisely when the topology
is wrong. The operating-system PID does not.

## 6. What was deliberately not changed

| Temptation | Why not |
| --- | --- |
| Accept `unknown` in the test | Removes the only fence for a real reclamation hazard: a live descendant would become indistinguishable from an empty tree |
| Change `scope-loses-orphans` | The verdict is accurate; a static parent chain genuinely cannot prove absence ([contract](process-tree-observation-20261127.md) §4) |
| Delay before observing | Hides a race instead of measuring a topology, and would fail intermittently elsewhere |
| Use a Windows job object in the fixture | Would test `venvlauncher`'s job policy rather than this project's contract; job containment is already qualified separately by `test_supervisor_job_object` |
| Make production pick a launcher-free interpreter | Changes the execution contract to satisfy a test; what a consumer starts is a production decision, not a fixture one |

## 7. Should the launcher distinction have its own regression test?

No new launcher-specific test was added, because the distinction is fenced twice
at the level where it can actually be lost, and a third test would duplicate the
first two:

* **Observation side, already covered.** `test_a_grandchild_behind_a_dead_parent_is_not_proof_of_absence`
  builds `owner → middle → leaf`, kills the middle, and requires the walk not to
  reach the leaf and the verdict not to be `stopped`. That is the contract the
  launcher exploited, pinned without any launcher.
* **Fixture side, new and proportional.** `spawn()` asserts the claimed PID is the
  process running the spawner, and the test asserts the walk reaches exactly the
  reported child. Together these fail if a launcher, an `exec` wrapper, or any
  other indirection reappears — on Windows or anywhere else — which is what #215
  actually exposed.
* **Preserved from A1, unchanged.** `test_a_living_owner_is_never_read_as_stopped`
  stops the fixture from satisfying a stopped-tree assertion by construction, and
  `test_a_descheduled_spawner_publishes_no_partial_marker` is the writer-side
  regression for §5.1: a spawner that holds an empty pending file for 0.4 s must
  leave the marker absent throughout and publish a complete pair at the end. A1's
  documented control observed 19 empty markers against a non-atomic writer, so the
  assertion fails when the mechanism is removed.
* **A job-object reproduction was not added.** Building a job with
  `SILENT_BREAKAWAY_OK` in the test suite would assert a property of a Python
  distribution's launcher, and the project's own job object does not set that
  flag. The mechanism is recorded in §4.3 instead.

The negative control is the evidence that the new fence bites: with
`INTERPRETER = sys.executable` in the campaign environment, the test fails before
the kill with `AssertionError: 12408 != 11060 : the spawned process must be the one
running the spawner`.

## 8. Portability and interpreter selection

The substitution is restricted to Windows:

```python
if os.name != "nt":
    return sys.executable
```

An earlier form of this record claimed the helper “changes nothing off Windows and
nothing outside a virtual environment”. That was wrong, and the correction is worth
keeping visible: a POSIX virtual environment also sets `sys._base_executable`, so a
POSIX run inside one would have started the base interpreter in place of the
environment's own. Nothing measured said that was needed. Swapping interpreters
where the defect has never been observed is not a change the evidence supports, and
it would have made the fixture's behaviour differ from its pre-correction behaviour
on the platform where CI actually exercises both of the POSIX-only tests.

* **Windows.** The launcher level is the measured configuration: a copy-mode
  environment's `Scripts\python.exe` is `venvlauncher.exe`, which starts the base
  interpreter one level down inside its job object (§4). Selecting the base
  executable there removes exactly that level. The fallback still applies when
  `sys._base_executable` is missing (older than 3.11), names a path no longer on
  disk, or equals `sys.executable` (a system interpreter).
* **POSIX.** The environment's `bin/python` is a symbolic link to the base
  executable, or a copy of the real binary, so executing either is executing the
  interpreter itself: no second level appears, and `sys.executable` already names
  the process that runs the code. If some POSIX configuration ever did insert an
  exec layer, selecting `sys._base_executable` would not be evidence that it had;
  the PID premise in `spawn()` is what would fail, and it would fail by name.
* **Not locally measured.** The two POSIX-only tests skip on this host and no POSIX
  interpreter is available in the laboratory, so the POSIX paragraph rests on
  source inspection and on the hosted CI matrix, not on a local run. This is a
  limitation, not a result. What can be said precisely: the fixture now starts
  `sys.executable` there, which is what it started before this campaign, so the
  change cannot alter POSIX topology by construction rather than merely by
  argument.
* Not examined: Windows Store (Appx) Python, pyenv-win shims, conda environments
  and other distributions whose `sys.executable` is an indirection. For those the
  PID assertion would fail loudly rather than silently measuring the wrong
  topology, which is the intended failure mode.

## 9. Verification

All runs used `PYTHONPATH=src` from the campaign worktree.

Reconciled tree at `09ed678`, 14 tests and the same two POSIX skips. Runs from the
repository used `PYTHONPATH=src`; wheel runs resolved the package from an installed
wheel, as CI does. The final integration round's numbers are in §12.

| Check | Result |
| --- | --- |
| `test_supervisor_process_tree`, environment interpreter | 14 tests, `OK (skipped=2)`, 8.129 s |
| `test_supervisor_process_tree`, system interpreter | 14 tests, `OK (skipped=2)`, 7.466 s |
| `test_supervisor_process_tree`, freshly built wheel | 14 tests, `OK (skipped=2)`, 7.692 s |
| `test_supervisor_job_object`, environment interpreter | 4 tests, `OK`, 0.879 s |
| `test_supervisor_job_object`, system interpreter | 4 tests, `OK`, 0.817 s |
| `test_supervisor_job_object`, freshly built wheel | 4 tests, `OK`, 0.914 s |
| `test_supervisor_driver`, freshly built wheel | 34 tests, `OK`, 86.112 s |
| Negative control, launcher forced, environment interpreter | 1 intended failure: `3484 != 3144` on the owner-identity premise |
| Negative control, marker payloads | absent, empty, single value and non-numeric all waited; `1234 5678` returned as a pair |
| `ruff check src tests/portable tools` | all checks passed |
| `python -m reuse lint` | 2 358 / 2 358 files compliant |
| `python tools/audit_repository.py` | passed |
| `python -m build` | wheel and sdist built |

The module gained two tests and lost none: A1's living-owner and
descheduled-spawner regressions are part of the 14, and no assertion was relaxed,
skipped or removed. The `test_supervisor_driver` run is included because an earlier
round found that a machine-wide stale install makes it fail locally while CI is
green; with a wheel built from this tree it passes. Run times are observations of
this host, not a performance result.

## 10. Limitations

* One Windows 10 host, one CPython build, two interpreter pairings. The mechanism
  is established for `venvlauncher.exe` and not for every Windows Python wrapper.
* The probe terminated synthetic processes only. It says nothing about production
  `deterministic._execute()`, which records the PID it starts: when that PID is a
  launcher, the same job behaviour applies to it, and this correction deliberately
  does not change that. It is the open production question, separate from #215.
* No canary or native work was redone, and the convergence baseline observation
  that first surfaced the failure is used as recorded, not re-measured.
* Zero remaining probe processes were confirmed on this host after the runs by a
  command-line match for the campaign's own markers; no other campaign's processes
  were inspected or touched.

## 11. Reconciliation with the independent A1 change

A1 of `freebuff/portable-test-optimization-002` (PR #247) reached the same causal
conclusion independently, by measurement rather than by kernel-level probe, and had
already been through its own review round. Its verified head, `c1b2db3`, was merged
into this branch, so the fixture is a reconciliation of two implementations rather
than a competing one; PR #249 is its identifiable successor and carries both
histories and both campaigns' records. #247 has since merged to `main` as
`cddb7ef`; §12 records the final reconciliation against that main and the
corrections made after review.

Kept from A1, because each closes a gap this campaign did not:

* atomic PID-marker publication through a pending file and `os.replace`, with the
descheduled-spawner regression and its documented control (19 empty-marker
observations against a non-atomic writer);
* the bounded marker readiness loop, which treats existence and completeness as one
question;
* `test_a_living_owner_is_never_read_as_stopped`, which stops the fixture from
passing a stopped-tree assertion by construction;
* the exact surviving-child assertions on both sides of the kill;
* the A3 `HEAD`-resolution research with its reports and receipts, unchanged.

Kept from this campaign, because each is what the independent investigation
established:

* the direct-interpreter selection with its existence and equality fallback;
* the spawner's own PID in the payload, and the assertion that it is the PID the
fixture launched — the check that catches an interpreter level by identity rather
than by a path that agrees precisely when the topology is wrong;
* the Job Object investigation, the three interpreter-pairing experiments, and the
Antigravity artifact verification and attribution (§2–§4);
* the freshly built wheel qualification;
* the production observation question in §10.

The reconciliation also corrected a race this campaign introduced. Its first form
wrote the marker directly and tested `marker.exists()` before reading two values,
so appearance and contents were separate events and the wider payload made the gap
worse. A1's atomic publication now carries both values, and each poll is a single
`read_text()`, so existence is never tested apart from the read it guards. A1's
first form also terminated its recorded child unconditionally; cleanup is now
identity-checked (§5.2).

The upstream investigation — its experimental design, the refutation of the
child-only workaround, and the identification of `venvlauncher.exe` and the
`0x3000` job flags — is Antigravity Research 004, produced by Gemini 4 Hydrogen
(High). This campaign verified it rather than relying on it: every measurement in
§4 was taken independently, on a virtual environment and interpreters created for
this campaign. A1's measurements are cited as A1's and are not restated here.

## 12. Final integration: #247 merged, and the corrections made after review

#247 is merged to `main` as `cddb7ef` (parents `597b59a` and `c1b2db3`). This branch
merged that `main` with an ordinary merge commit, so `origin/main` is an ancestor of
the branch head and the pull request is no longer a successor to an open one: it
carries the history that has merged and adds the corrections below.

**No textual conflict was left to resolve.** This branch had already merged #247's
exact head `c1b2db3`, so `main`'s only new content relative to the merge base was
the merge commit itself; `git merge-tree --write-tree origin/main HEAD` reported no
conflicted path and the merge produced a clean tree. What did need resolving was
the record's own framing, which described #247 as open and this branch as its
successor. Both the record and the receipt index now say the A1 change has merged
and that this PR adds to it.

Three fixture corrections followed review:

1. **An existing empty marker is a partial publication (§5.1).** The read caught
   `FileNotFoundError` and an empty file with the same empty field list, so the
   descheduled-spawner regression could not see the one shape a non-atomic writer
   produces first. `read_marker()` now returns `ABSENT`, `PARTIAL` or `COMPLETE`,
   an existing file with no payload is `PARTIAL`, and the regression counts it.
2. **The interpreter substitution is Windows-only (§8).** The earlier statement
   that it “changes nothing off Windows” was wrong — a POSIX venv also sets
   `sys._base_executable` — so the helper now returns `sys.executable` on every
   non-Windows platform, and §8 states what that does and does not establish.
3. **The remaining cleanup paths were re-reviewed for PID reuse (§5.2).** Four
   unconditional kills on recorded numbers became identity-checked through
   `clean_member()`, and the deliberate intermediate-parent kill now checks that
   the number is alive first. The record distinguishes identity checking from
   race-free termination instead of implying the latter.

Control, using the reconciled two-value payload. Each writer ran the same
regression — the pre-correction module (`09ed678`) and the current one — with the
only difference being the poll's treatment of an existing empty marker:

| Writer | Pre-correction regression | This regression |
| --- | --- | --- |
| Creates the marker, holds it empty 0.4 s, then writes both fields in place | **pass**, while 19 of its polls saw the existing empty marker and counted it as absence | **fail**: `[()] != [] : a partial marker was visible to a reader` |
| Writes the owner, pauses, then the child (two values, two writes) | fail: `['13508']` | fail: `('13236',)` |
| Atomic pending file and `os.replace` (this fixture) | pass | pass |

The observation counts alongside the rows above come from polling the empty-hold
writer exactly as the regression does: 6 absent, **19 existing-empty**, 1 complete.
That is the window the earlier read could not see, reproduced with the payload this
fixture actually uses.

Verification at that round's head (`ff3dacb`), which §13 re-ran after the later
base reconciliation:

| Check | Result |
| --- | --- |
| `test_supervisor_process_tree`, system interpreter | 14 tests, `OK (skipped=2)`, 7.706 s |
| `test_supervisor_process_tree`, copied environment | 14 tests, `OK (skipped=2)`, 7.482 s |
| `test_supervisor_process_tree`, wheel installed in an environment | 14 tests, `OK (skipped=2)`, 8.156 s |
| `test_supervisor_job_object`, system / copied / wheel environment | 4 tests `OK` each, 0.881 / 0.917 / 0.960 s |
| `test_supervisor_driver`, wheel environment | 34 tests, `OK`, 98.838 s |
| Control: non-atomic writers, both regression versions | 6 cases, as tabulated |
| Control: launcher forced back, copied environment | 1 intended failure, `10624 != 14452`, owner-identity premise |
| `ruff check src tests/portable tools` | all checks passed |
| `python -m reuse lint` | 2 360 / 2 360 files compliant |
| `python tools/audit_repository.py` | passed |
| `python -m build` | wheel built and installed for qualification |
| `git diff --name-only origin/main...HEAD -- src` | empty |

One qualification detail is worth recording because it is the same hazard §9 names.
A wheel placed only on `PYTHONPATH` (`pip install --target`) qualifies the test
process, but not the processes the driver starts with `-I`: those ignore
`PYTHONPATH` and loaded a machine-wide stale install, and
`test_owner_termination_leaves_permanent_fence_and_read_only_restart` failed three
times with “owner never durably observed acknowledgement”. Installed into the
interpreter's own site-packages — a virtual environment with system site packages,
so `jsonschema` is present — the same test passes and the whole module is 34/34.
The failure is an artefact of the qualification method, not a result about this
change, and it is recorded rather than retried until green.

Limits of this round: one Windows host; the two POSIX-only tests skip, so the
Windows-only restriction is verified by source inspection and by the hosted matrix,
and its POSIX consequence is that the fixture starts `sys.executable` there — what
it started before this campaign. Identity checks narrow the cleanup window; they do
not close it.

## 13. Base reconciliation with merged #248

#248 is merged to `main` as `099f1ae` (parents `cddb7ef` and `edd5382`). This branch
merged that `main` in an ordinary merge commit `ca9abcf`, so `origin/main` is again
an ancestor of the head and the pull request is not built on a superseded base.

**This reconciliation found no textual conflict to resolve, and the record says so
rather than describing one.** Before the merge, `git merge-tree --write-tree
origin/main HEAD` reported no conflicted path, and the hosted pull request reported
the pre-merge head `ff3dacb` as `MERGEABLE` with merge state `CLEAN`. The two sides
add disjoint files: `git diff 099f1ae..HEAD` lists only this branch's own files —
17 at the head that carries this section, which are `ff3dacb`'s 15 plus this round's
receipt and its sidecar — and none of #248's 16 additions appear in that diff at all. What was actually stale was
the base, the verification counts measured against the pre-#248 tree, and the
receipt index, all of which §13 and the accompanying receipt bring forward.

Everything #248 merged is present and byte-unchanged at this head:

- `docs/research/deskmate-telecom-003.md` and `deskmate-telecom-004-procedure.md`
  with their REUSE sidecars, and its chronology line in `docs/hubs/research.md`;
- `docs/evidence/telecom-003-activity.json` with its sidecar;
- the usage-ledger entry
  `docs/evidence/agent-usage/freebuff-telecommunications-003-completion.json` with
  its sidecar;
- the `research.telecom-003` entry in `docs/site/page-map.json`;
- its four reference images under `website/src/assets/reference/telecom-003/`, their
  sidecars and their `website/reference-images.json` manifest entries.

The repository-wide counts move with that tree, and the arithmetic is checkable:
`python -m reuse lint` reports 2 368 compliant files on the merged tree where the
clean `ff3dacb` tree reported 2 360, and #248 adds exactly eight files that REUSE
counts — four documents/records and four images, whose `.license` sidecars are not
counted separately. This round's own receipt makes the submitted tree 2 369, because
its sidecar is not counted either. `python tools/audit_repository.py` passes with
4 742 source files and 162 documentary site images checked.

No production behaviour changed: `git diff --name-only origin/main...HEAD -- src` is
empty, so the Supervisor package itself is identical to `main`.

Verification at the merged tree (`ca9abcf`, the merge of `ff3dacb` and `099f1ae`;
the record and receipt changes follow in one commit on top of it, which changes no
source file and no test):

| Check | Result |
| --- | --- |
| `test_supervisor_process_tree`, system interpreter | 14 tests, `OK (skipped=2)`, 10.621 s |
| `test_supervisor_process_tree`, wheel installed in an environment | 14 tests, `OK (skipped=2)`, 8.086 s |
| `test_supervisor_job_object`, system interpreter | 4 tests, `OK`, 1.018 s |
| `test_supervisor_driver`, wheel environment | 34 tests, `OK`, 82.754 s |
| `test_reference_pages` + `test_ci_scope`, merged page map and CI scope | 34 tests, `OK`, 0.535 s |
| Control: non-atomic writers, both regression versions | 6 cases, as tabulated in §12 |
| `ruff check src tests/portable tools` | all checks passed |
| `python -m reuse lint` | 2 369 / 2 369 files compliant (2 368 on the merged tree before this receipt) |
| `python tools/audit_repository.py` | passed; 4 742 source files, 162 documentary images |
| `python -m build --wheel` | 628 681-byte `0.1.0.dev0` wheel; 136 `.py` members byte-identical to `src`, 280 package members, no test or fixture entries |
| Wheel installed into a fresh environment | imported from that environment's `site-packages` |
| `git diff --name-only origin/main...HEAD -- src` | empty |

The non-atomic control was re-run against the merged fixture, not re-described:
the empty-hold writer still **passes** the pre-correction regression and **fails**
this one with `[()] != []`, the split-pair writer fails both (`['14948']` here,
`('12136',)` there), and the atomic writer passes both. Its poll counts are
unchanged: empty-hold 6 absent, 19 existing-empty, 1 complete; split-pair 6 absent,
0 existing-empty, 1 complete.

Limits: the same single Windows host and CPython build as §12, and the two
POSIX-only tests still skip here. The merge changes no fixture logic, so it re-opens
no finding — §5.1, §5.2 and §8 stand as recorded. These records are not staged site
pages and were not in the page map before this campaign, so #248's page-map and
research-hub additions need no counterpart entry from this branch; the page map and
CI-scope validators pass on the merged files as #248 left them.

Usage accounting for this campaign is in the
[startup](../evidence/agent-usage/freebuff-supervisor-process-tree-correction-001-20261129-startup.json),
[completion](../evidence/agent-usage/freebuff-supervisor-process-tree-correction-001-20261129-completion.json)
and [reconciliation](../evidence/agent-usage/freebuff-supervisor-process-tree-correction-001-20261129-reconciliation.json)
receipts; the [final integration](../evidence/agent-usage/freebuff-supervisor-process-tree-correction-001-20261129-final-integration.json)
receipt covers §12, and the [base
reconciliation](../evidence/agent-usage/freebuff-supervisor-process-tree-correction-001-20261129-base-reconciliation.json)
receipt covers §13 and pins this head. Model identity, tokens, quota and paid spend
are not observable from the agent's tools and are recorded as unknown.

Visual exemplars: not applicable. The evidence is process identifiers, job flags
and test output; there is no visual state to publish.
