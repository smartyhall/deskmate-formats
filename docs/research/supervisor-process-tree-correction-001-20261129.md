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

* `_direct_interpreter()` returns `sys._base_executable` when it exists on disk and
  differs from `sys.executable`, and `sys.executable` otherwise. The base
  executable is the interpreter the environment was created from, so starting it
  adds no level; the existence check keeps a stale or absent value from becoming a
  launch error, the equality check leaves a system interpreter untouched, and the
  fallback is therefore the honest answer off Windows and outside a virtual
  environment.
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
the read it guards, and both values always come from the same publication. A
control writing a single value, a non-numeric value or an empty file shows all
three reading as “not yet published” rather than being converted or half-accepted.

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

* The selection is not Windows-specific: `sys._base_executable` is set for a virtual
  environment on every platform, and the helper falls back to `sys.executable` when
  it is absent, missing on disk or identical. On a system interpreter the fixture
  behaves exactly as before.
* In a POSIX environment `Scripts\python.exe` is a symbolic link rather than a
  launcher, so the extra level does not exist and either path would work. The base
  executable is still selected, which is the interpreter the environment was
  created from; both scripts the fixture starts import only `os`, `subprocess`,
  `sys` and `time`, and `-I` keeps the environment's site-packages out of the
  picture, so no dependency on environment-provided packages is introduced.
* The two POSIX-only tests skip on this host. No POSIX interpreter is available in
  the laboratory, so the POSIX behaviour above rests on source inspection and on
  the hosted CI matrix, not on a local run; this is a limitation, not a result.
* Not examined: Windows Store (Appx) Python, pyenv-win shims, conda environments
  and other distributions whose `sys.executable` is an indirection. For those the
  new PID assertion would fail loudly rather than silently measuring the wrong
  topology, which is the intended failure mode.

## 9. Verification

All runs used `PYTHONPATH=src` from the campaign worktree.

Reconciled tree: 14 tests and the same two POSIX skips. Runs from the repository
used `PYTHONPATH=src`; wheel runs resolved the package from an installed wheel, as
CI does.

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
histories and both campaigns' records.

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

Usage accounting for this campaign is in the
[startup](../evidence/agent-usage/freebuff-supervisor-process-tree-correction-001-20261129-startup.json),
[completion](../evidence/agent-usage/freebuff-supervisor-process-tree-correction-001-20261129-completion.json)
and [reconciliation](../evidence/agent-usage/freebuff-supervisor-process-tree-correction-001-20261129-reconciliation.json)
receipts. Model identity, tokens, quota and paid spend are not observable from the
agent's tools and are recorded as unknown.

Visual exemplars: not applicable. The evidence is process identifiers, job flags
and test output; there is no visual state to publish.
