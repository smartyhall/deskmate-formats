# Upstream contribution qualification 001 — CPython Windows virtual-environment process semantics

Date: 2026-11-29
Campaign: `freebuff/upstream-cpython-venv-process-semantics-001`
Base: `cddb7ef` (`origin/main` after #247), reconciled with `origin/main` at
`128a730` (#259) on 2026-11-30 and again at `855cd6d` (#252) on 2026-12-01
Branch: `freebuff/upstream-cpython-venv-process-semantics-001`
Pull request: [#250](https://github.com/smartyhall/deskmate-formats/pull/250)
Origin: [DeskMate #215](https://github.com/smartyhall/deskmate-formats/issues/215), [PR #247](https://github.com/smartyhall/deskmate-formats/pull/247) and [PR #249](https://github.com/smartyhall/deskmate-formats/pull/249)
Upstream subject: CPython on Windows, the `venv` redirector, and `subprocess`/PID identity

**No upstream issue, PR or comment was submitted.** This document prepares a
narrow, reviewable submission for separate human review and operator
authorization. It changes no CPython source, no DeskMate production module, and
no global Python installation.

**Revision.** This is the review-correction revision of an earlier report. An
independent review of the first revision raised eleven findings; §12 records each
one and its disposition. The substantive changes are: the reproducer is now
Windows-only and refuses to run elsewhere, process ownership is handle-based and
fails closed, the enclosing-job experiment no longer has an assignment race, the
ownership rule has negative controls, the documentation text uses the correct
`:gh:` role and qualifies its claims as observed behaviour of the shipped
launcher, and the `multiprocessing` bypass is no longer conflated with a
backchannel.

**Integration reconciliation (2026-11-30).** This revision was merged with
`origin/main` at `128a730` (#259). The merge was clean except in the usage
ledger, where both sides appended a receipt entry at the same point; both are
kept. Re-reading the candidate documentation against the measured scope removed
one residual categorical claim: the launcher paragraph had explained an in-place
base upgrade, which this campaign did not perform, and now states the mechanism
`PC/venvlauncher.c` implements instead. No measurement, result table or proposed
change was altered, so the published `results.json` and the journals behind it
apply unchanged.

**Integration reconciliation (2026-12-01).** Merged again with `origin/main` at
`855cd6d` (#252): 27 commits and 81 files, bringing in the FR-03 Home Organizer
container (PR #253), the FR-07 FF1 cross-application interchange (PR #256) and
Performance Harness Reliability 002 (PR #252). The merge was clean except in the
usage ledger, where all three campaigns append receipt entries at the same
anchor; this campaign's entry and the three FR-03 entries are both kept, each in
the order its side already had, so no entry was dropped, duplicated or moved.
The reproducer, `results.json`, the proposed issue text, the proposed
documentation changes and every REUSE sidecar are byte-identical to the reviewed
head `3e62a0b`; the reproducer is still SHA-256
`6ba86f230be345da8158cc2ae4e63d1e91d75f759f8e6ecf19e26c03ba08d362`, so the
published journals apply unchanged. No measurement was repeated and the
six-configuration matrix was not re-run; the only edits in this round are the base
rows above, this note and §11.2.

## 1. Result in one paragraph

The DeskMate #215 investigation attributed a test failure to an intermediate
launcher process created by copy-mode Windows virtual environments. That
mechanism is real, and this campaign reproduced it independently with a
standalone probe, but it is **narrower and more ordinary than a defect**: on
Windows a `venv`'s `Scripts\python.exe` is a launcher that starts the base
interpreter as a child and waits for it. Three consequences are undocumented in
the CPython library reference: `subprocess.Popen(...).pid` is the launcher's
identifier, `sys.executable` names the launcher rather than the executing image,
and ending the launcher ends the interpreter that runs the code while processes
the code started are neither terminated nor reachable by a parent-chain walk.
Those consequences were measured here as behaviour of the launcher CPython
ships, with no other supervisor present; an enclosing job object changes what
survives and what is visible, which is why the proposal states them as observed
behaviour and not as guarantees. The behaviour is deliberate and is
acknowledged in [gh-83086](https://github.com/python/cpython/issues/83086), and
the source-level alternative was considered and declined in
[gh-161511](https://github.com/python/cpython/issues/161511). The actionable
defect is therefore a documentation gap, and the proposed change is confined to
`Doc/library/venv.rst` plus one cross-reference in `Doc/library/subprocess.rst`.

## 2. What the campaign did and did not do

| Item | State |
| --- | --- |
| Dedicated worktree and branch | Yes; branch `freebuff/upstream-cpython-venv-process-semantics-001`, based on `cddb7ef` and reconciled with `origin/main` at `855cd6d` |
| Standalone reproducer, standard library only | Yes: [`venv_process_probe.py`](upstream-cpython-venv-process-semantics-001/venv_process_probe.py) |
| Reproducer platform scope | Windows only; exits with status 3 on any other platform and measures nothing |
| Measured cells | 4 of 7 (§6) |
| Cells recorded unavailable | Symlink-mode environment, current CPython development revision, POSIX control (§6) |
| Identity-verification negative controls | Yes; three refusal cases and one valid termination per run, in `results.json` `guards` |
| Upstream issue or PR submitted | No |
| Global Python installation modified | No |
| Shared interpreter used for package installation | No; environments were created with `--without-pip` and no package was installed |
| DeskMate production code changed | No |
| Emulator, guest or host input | None used |

## 3. Upstream landscape

### 3.1 Migrated identifiers and current state

State was re-checked against the GitHub API on 2026-11-29, not taken from the
earlier revision of this report.

| Old tracker | GitHub | Title | State on 2026-11-29 | Relevance here |
| --- | --- | --- | --- | --- |
| [bpo-38905](https://bugs.python.org/issue38905) | [#83086](https://github.com/python/cpython/issues/83086) | venv python reports wrong sys.executable in a subprocess on Windows | Open | The canonical discussion of the launcher's identity consequences |
| [bpo-42041](https://bugs.python.org/issue42041) | [#86207](https://github.com/python/cpython/issues/86207) | venv subprocess call to python resolves to wrong interpreter | Closed as completed; docs PR [#22715](https://github.com/python/cpython/pull/22715) merged 2020-10-20 | The one existing documentation change; it addresses path search, not process identity |
| [bpo-35797](https://bugs.python.org/issue35797) | [#79978](https://github.com/python/cpython/issues/79978) | concurrent.futures.ProcessPoolExecutor does not work in venv on Windows | Closed as completed | Origin of the `multiprocessing` bypass examined in §8 |
| [bpo-38092](https://bugs.python.org/issue38092) | [#82273](https://github.com/python/cpython/issues/82273) | environment variables not passed correctly using new virtualenv launching in windows and python3.7+ | Closed as completed, 2020-01-28 | Where `__PYVENV_LAUNCHER__` semantics were settled |
| — | [#161511](https://github.com/python/cpython/issues/161511) | Windows venv python.exe starts a second process; could the launcher run the interpreter in-process? | Closed as not planned, 2026-11-09 | Proposed removing the second process; declined |

`#161511` is the only proposal found about the second process itself, and its
closure is the strongest argument for a documentation change. The closing reply
agrees the launcher "could" run the interpreter in-process but notes that it
"does unavoidably change the behaviour in ways that need to be carefully
communicated and treated as feature changes", and that Windows treats the
executable directory specially in ways the launcher change already exposed. The
source-level alternative was therefore considered and declined twenty days
before this campaign, which leaves documentation as the available improvement. A
submission should cite it so the proposal is not read as re-opening a settled
question.

No open issue, pull request, or documentation change was found that adds the
observations of §5 to the library reference. `Doc/library/subprocess.rst`
contains no mention of virtual environments: PR #22715 added a path-search
warning that names neither `venv` nor process identity.

### 3.2 What the maintainers have already said

These quotations were re-read from [gh-83086](https://github.com/python/cpython/issues/83086)
during the review-correction round and bound what a proposal may claim:

- On the launcher's origin: it exists because the Store package "can only be
  *executed* from outside its container (we can't load the DLL directly)", and
  both distributions were switched over so they stay interchangeable.
- On PID identity: "getting the PID from the process directly rather than
  through a backchannel is simply not compatible with the other scenarios that
  venv has to support"; "We *need* the redirector process, which means you can't
  launch it and get the actual PID directly."
- On the substitute: "Simple waits against the redirector will work fine, but
  for anything else you need the child process to print out its PID for the
  host, or use some other mechanism to communicate (named pipes, shared memory,
  etc.)."
- On `__PYVENV_LAUNCHER__`: "Passing the internal environment variable around
  might help, but I don't want to fully support it because then that would
  prevent us fixing this properly!"

The last point is decisive for the shape of the proposal. Advising users to set
`__PYVENV_LAUNCHER__` in documentation would promote an interface the maintainer
declines to support. The proposal therefore documents the behaviour and points at
a backchannel, not at the private attribute.

### 3.3 Source evidence

Sources were read at python/cpython `main` commit
`0423fc6ca4e689c82b038133bb8a3717306f140c` (2026-11-29). Earlier revisions of
this report cited `main` without a revision, which is not reproducible; the
commit is now pinned and the files are retained privately.

`PC/venvlauncher.c` shows the mechanism directly:

- the launcher locates `pyvenv.cfg`, reads its `home` value, and resolves the
  base `python.exe` there;
- `smuggle_path()` (line 325) sets `__PYVENV_LAUNCHER__` to the launcher's own
  path, which is what the base interpreter needs in order to adopt the virtual
  environment;
- the child job is created and `info.BasicLimitInformation.LimitFlags |=`
  `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE | JOB_OBJECT_LIMIT_SILENT_BREAKAWAY_OK`
  (lines 415-416);
- the child is started with `CreateProcessW` (line 445) and assigned to that job
  (line 451), the launcher waits, reads the child's status (line 454) and
  returns it;
- a comment at lines 485-486 states: "We do not update argv[0] to point at the
  target runtime, and so we do not pass through our original argv[0] in an
  environment variable."

That combination produces every observation in §5: the base interpreter reports
the launcher's path as `sys.executable`; the caller holds the launcher's
handle; closing the launcher's job ends the intermediate with status zero; and
`SILENT_BREAKAWAY_OK` lets independently created descendants survive without
joining the launcher's job.

`Doc/library/venv.rst` describes the `Scripts` directory as containing "a copy or
symlink of the Python executable (as appropriate for the platform or arguments
used at environment creation time)" (line 75). Two `versionchanged` notes in the
`EnvBuilder` documentation (lines 521-529) use the phrase "redirector scripts"
without explaining that a redirector is a separate process: 3.7.2 introduced
redirector scripts for `python[w].exe` instead of copying the binaries, and
3.7.3 changed where they are copied. The Windows note in that file concerns
symlinks only. `sys._base_executable` does not appear anywhere in
`Doc/library/sys.rst`.

Documentation roles were verified rather than assumed. `Doc/tools/extensions/issue_role.py`
registers `:issue:` for bugs.python.org identifiers and `:gh:` for GitHub ones,
and its `:issue:` role raises for an identifier above 47261. The candidate text
therefore uses ``:gh:`83086` ``; the earlier revision used `:issue:`, which
would fail the documentation build instead of producing a link.

## 4. The reproducer

[`venv_process_probe.py`](upstream-cpython-venv-process-semantics-001/venv_process_probe.py)
is a single standard-library file. It imports no DeskMate module and reads no
project file, so it can be attached to an upstream issue unchanged.

It is **Windows only**. On any other platform it writes one line to standard
error and exits with status 3 before measuring anything. The earlier revision
carried a `/proc`-based POSIX branch that could not even be imported, because
`_open()` had default arguments referring to constants only defined inside the
Windows branch; rather than claim untested portability, the branch is gone.

The bytes measured in this revision are the published file, SHA-256
`6ba86f230be345da8158cc2ae4e63d1e91d75f759f8e6ecf19e26c03ba08d362`.

It launches a worker through a named interpreter, has the worker publish its own
`os.getpid()`, `sys.executable`, `sys._base_executable`, `sys.prefix` and the PID
of a child it starts, then observes the operating system directly:

- process list and parent edges from `CreateToolhelp32Snapshot`;
- executing image path from `QueryFullProcessImageNameW`;
- creation stamp and exit status from `GetProcessTimes` and `GetExitCodeProcess`,
  held on the process handle the probe keeps open, so a post-mortem exit code is
  not lost and a recycled PID cannot be mistaken for the original;
- job membership and active count from `QueryInformationJobObject` and
  `IsProcessInJob`.

Ownership and cleanup rules, as enforced:

- The launcher is started with `CreateProcessW` **suspended**, assigned to the
  optional enclosing job while it cannot run, and only then resumed. Job
  membership is therefore decided before the launcher can create anything, which
  removes the assignment race the earlier revision only documented.
- The launcher is acted on through the handle `CreateProcessW` returned. No
  re-opened PID is ever signalled for it.
- A descendant is claimed only if it appears in the probe's own descendant tree
  from the same snapshot, still has the image recorded there, and a retained
  handle can read its creation stamp. The stamp is re-checked on that same
  handle immediately before any signal.
- Termination fails closed: no handle, no creation stamp, an unreadable stamp or
  a mismatched stamp all refuse, and report `refused:*` in the journal. A
  process the probe could not claim is left to its own 90-second self-expiry.
- Cleanup runs deepest-first, so a parent's job object cannot invalidate a
  descendant handle mid-cleanup.
- `--job-object` closes the job at the end, which ends whatever is still in it;
  only this probe's own launches are ever assigned to it.
- Every child self-expires after `CHILD_LIFETIME` seconds regardless.
- Nothing outside the tracked set is enumerated destructively or signalled.
- The journal is written after every case, so an interrupted run still yields
  evidence, and a run that exceeds `MAX_RUN_SECONDS` records the remaining cases
  as skipped instead of continuing unbounded.

### 4.1 Negative controls for the ownership rule

Each run first executes `identity_guards()`, which exercises the refusal paths
against a live process the probe started and holds:

| Guard | Expected | Measured |
| --- | --- | --- |
| No handle | `refused:no-handle`, process untouched | refused, still `alive` |
| No creation stamp | `refused:no-creation-stamp`, process untouched | refused, still `alive` |
| Mismatched creation stamp | `refused:identity-mismatch`, process untouched | refused, still `alive` |
| Correct creation stamp | signalled | `terminated`, then `exit:1` |

It also checks path containment, where the earlier revision's `startswith`
accepted a sibling prefix: `…\venvprobe-containment2` is now correctly reported
as *not* under `…\venvprobe-containment`, while a child path and the prefix
itself are. All six runs produced these same results.

Command used (one per interpreter):

```
python venv_process_probe.py --out <journal>.json
<venv>\Scripts\python.exe venv_process_probe.py --out <journal>.json
<venv>\Scripts\python.exe venv_process_probe.py --out <journal>.json --job-object
```

## 5. Measured behaviour

Host: Windows 10 Pro 19045, AMD64. Interpreters: CPython 3.13.17 (system
installation, `MSC v.1944 64-bit`) and CPython 3.14.10 (independently owned
standalone build unpacked into the campaign's private evidence directory; no
global installation was touched). Machine-readable results are in
[`results.json`](upstream-cpython-venv-process-semantics-001/results.json),
regenerated from six runs of the published bytes: system and copy-mode
environment for each version, and a job-object run for each environment. Twelve
case rows and six workaround rows.

### 5.1 System interpreter — control

| Case | `Popen.pid` = `os.getpid()` | Chain | After the caller ends the process |
| --- | --- | --- | --- |
| Natural exit | Yes | caller → child (1 edge) | Caller `exit:7`; child `alive` and reachable |
| Forced termination | Yes | caller → child (1 edge) | Caller `exit:1`; child `alive` and reachable |

The system interpreter behaves as the `subprocess` documentation implies: one
process per launch, and the parent-chain walk still finds the child after the
caller dies. Identical in 3.13.17 and 3.14.10.

### 5.2 Copy-mode virtual environment

Both virtual environments were created with `--without-pip`. Identities measured
before the runs:

| Artefact | Bytes | SHA-256 |
| --- | --- | --- |
| `<python313>\python.exe` | 105 696 | `7C2FC2B303A4EE3CC14CC17B47BC6E8BCA98C78792EDD123B846A560DA44B203` |
| `<venv313>\Scripts\python.exe` | 255 200 | `4E67D9E9A3673AA7B6219F1280D5EC3F1B6C0D5BD98EA8688C72D0CB7582D664` |
| `<python314>\python.exe` | 91 648 | `C00043A67EE8F154D5D10CEAA6BFBABCDB7680D6042E2A71C9C583C8AF8F9F02` |
| `<venv314>\Scripts\python.exe` | 241 152 | `7357698919A35363157D2847B5C58C28C79C3CDA845FA8FB315614264A960C51` |

In each environment `Scripts\python.exe` is byte-identical to that installation's
`Lib\venv\scripts\nt\venvlauncher.exe`, which is what a launcher copy is. Both
3.13 digests also match the values recorded independently in the Antigravity
Research 004 report for this host, so the same interpreter and the same launcher
are under test in both investigations.

| Observation | 3.13.17 | 3.14.10 |
| --- | --- | --- |
| `Popen.pid` equals the executing interpreter's `os.getpid()` | No | No |
| `sys.executable` in the worker | `<venv313>\Scripts\python.exe` | `<venv314>\Scripts\python.exe` |
| Resolved image of the worker process | `<python313>\python.exe` | `<python314>\python.exe` |
| `sys._base_executable` | `<python313>\python.exe` | `<python314>\python.exe` |
| Chain before the caller ends anything | launcher → worker → child → grandchild (3 edges) | identical shape |

Terminal states, identical in both versions and in both the plain and job-object
runs:

| Case | Launcher | Worker (intermediate) | Child | Grandchild | Reachable from the launcher afterwards |
| --- | --- | --- | --- | --- | --- |
| Natural exit, status 7 | `exit:7` | `exit:7` | `alive` | `alive` | nothing |
| Forced termination of the launcher | `exit:1` | `exit:0` | `alive` | `alive` | nothing |

Three details matter for the proposal:

1. **The intermediate's exit code is zero under forced termination**, not the
   status the caller passed and not an error. It is ended by the kernel when the
   launcher's job handle closes, exactly as `venvlauncher.c` sets up.
2. **The loss of the parent chain is not caused by the forced termination.** A
   normal exit produces the same empty walk, because the intermediate has exited
   either way and Windows keeps only the dead process's identifier in its
   children's parent field.
3. **Exit-status transparency is preserved.** A caller that waits still sees the
   base interpreter's status (7 in this case), so a normal exit looks ordinary.

### 5.3 Enclosing Job Object

The launcher is started suspended and assigned to an outer job object with
`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` before it is resumed, so the assignment
cannot race the launcher's own `CreateProcessW`:

| Observation | Result (3.13.17 and 3.14.10) |
| --- | --- |
| Members of the outer job before the launcher is ended | launcher, worker, child, grandchild — all four |
| Members still in the outer job after the launcher dies | all four |
| Outer job active count after the launcher dies | 2 |
| Descendants reachable by parent-chain walk | none |

The earlier revision assigned the job immediately after `Popen` returned and
could only note that the race had apparently not occurred. Starting the
launcher suspended removes that uncertainty: membership is established while the
process cannot create anything, and the measured "before" row above is taken
from the launcher's own pre-termination state. The outer job retains and can
count the survivors even though the parent chain cannot reach them. That is
consistent with the DeskMate
[process-tree observation record](process-tree-observation-20261127.md) §6 and
confirms, on this host, that a job is the only Windows scope that can support a
positive "the tree is over" observation.

This is also why the proposed documentation text does not present descendant
survival as a universal property: a job object changes it, and the text says so.

## 6. Qualification matrix

| # | Cell | Status | Detail |
| --- | --- | --- | --- |
| 1 | Installed system CPython | Measured | 3.13.17; base `python.exe`, digest in §5.2 |
| 2 | Copy-mode Windows virtual environment | Measured | 3.13.17 and 3.14.10, both created with `--without-pip`; launchers byte-identical to `venvlauncher.exe` |
| 3 | Symlink-mode Windows virtual environment | **Unavailable** | `python -m venv --symlinks` printed `Unable to symlink …` and `Retrying with copies`; `os.symlink` raises WinError 1314 (`SeCreateSymbolicLinkPrivilege` not held). No privilege change was attempted |
| 4 | CPython 3.14 | Measured | 3.14.10 from a standalone build unpacked privately; not a host installation |
| 5 | Current CPython development revision | **Unavailable** | Would require a Visual Studio toolchain build; not attempted within this campaign's scope. The documentation text was checked against `main` at `0423fc6`, but no build of `main` was run |
| 6 | POSIX negative control | **Unavailable** | WSL is not installed and no native POSIX interpreter is present on this host. The reproducer now refuses to run off Windows (status 3) instead of carrying an untested `/proc` branch |
| 7 | Execution inside an enclosing Windows Job Object | Measured | §5.3, both versions |

## 7. Classification

| Observed behaviour | Classification | Basis |
| --- | --- | --- |
| A second, intermediate process executes the interpreter | Intentional, documented only obliquely | `venvlauncher.c`; `venv.rst` versionchanged notes say "redirector scripts" without describing a second process |
| `sys.executable` names the launcher, not the executing image | Intentional and undocumented as a consequence | `smuggle_path()` sets `__PYVENV_LAUNCHER__` deliberately; `venv.rst` does not state that `sys.executable` then names a launcher |
| `Popen.pid` is the launcher's PID | Intentional, acknowledged, undocumented | gh-83086 maintainer replies; `subprocess.rst` says only "The process ID of the child process" |
| The launcher's job uses `KILL_ON_JOB_CLOSE` plus `SILENT_BREAKAWAY_OK` | Implementation-specific, undocumented | Source only; no library reference mention |
| Ending the launcher ends the intermediate with status 0 | Implementation-specific consequence of that job limit | Measured; kernel behaviour of the job limit |
| Independently started descendants survive, and the parent chain cannot reach them | Implementation-specific consequence, changed by an enclosing job object | Measured; §5.3; consistent with DeskMate's Windows parent-chain finding |
| Normal exit returns the base interpreter's status | Intentional and transparent | Measured; the launcher returns the child's status |
| `sys._base_executable` exists and points at the base interpreter | Private attribute, undocumented | Absent from `Doc/library/sys.rst`; used by `multiprocessing` |

**Potentially defective:** none in process management. The separate identity of
the executing image from `sys.executable` is a designed consequence of a design
the maintainer defends, and gh-161511 proposed removing it, which maintainers
declined. What is defective is the reference documentation: it says `Popen.pid`
is "the process ID of the child process" without qualification, in a module that
never mentions virtual environments.

## 8. The `multiprocessing` bypass, and why it is not a backchannel

`Lib/multiprocessing/popen_spawn_win32.py` (read at `0423fc6`) detects a Windows
virtual environment (`WINENV = not _path_eq(sys.executable, sys._base_executable)`)
and, when the executable it would use is `sys.executable`, substitutes
`sys._base_executable` and sets `env["__PYVENV_LAUNCHER__"] = sys.executable`,
with the comment: "bpo-35797: When running in a venv, we bypass the redirect
executor and launch our base Python".

That is a **bypass**, not a backchannel. The intermediate launcher process never
exists in that path, which is why the caller's PID is truthful. A backchannel
leaves the launcher in place and has the child report `os.getpid()` to the parent
over a pipe, socket or file. The two are different mechanisms with different
properties:

| | Redirector bypass | Backchannel |
| --- | --- | --- |
| Launcher process | Removed | Kept |
| Caller's `Popen.pid` | Truthful | The launcher's |
| `sys.executable` | Base interpreter path, unless `__PYVENV_LAUNCHER__` is set | The environment's launcher |
| Uses private interfaces | Yes (`sys._base_executable`, `__PYVENV_LAUNCHER__`) | No public-process-API use beyond a pipe |
| Available to a `subprocess` caller | Not without reimplementing the bypass | Yes, on every platform |
| Platform coverage | Windows venv only | Any platform, launcher or not |

An earlier revision of this report described the bypass as what "multiprocessing
effectively does" for identity, implying the two were the same answer. They are
not, and the proposed documentation recommends only the backchannel.

This campaign measured the three configurations side by side, from inside a
copy-mode environment, in both versions:

| Scenario | `Popen.pid` = `os.getpid()` | `sys.prefix` is the venv | venv `site-packages` importable |
| --- | --- | --- | --- |
| Launch the environment's `Scripts\python.exe` | No | Yes | Yes |
| Launch `sys._base_executable` directly | Yes | **No** | **No** |
| Launch `sys._base_executable` with `__PYVENV_LAUNCHER__` set to the launcher path | Yes | Yes | Yes |

This is the distinction that decides whether a workaround is usable. Directly
invoking the base interpreter is **not** a substitute for the environment: the
process becomes a base installation that cannot import anything installed into
the environment. Only the paired change — base executable plus
`__PYVENV_LAUNCHER__` — reproduces the bypass while preserving virtual-
environment semantics.

Both facts are reason not to recommend it as a general workaround:

- `sys._base_executable` is private and undocumented, and it does not exist on
  every distribution (the Store package, conda environments, and wrapper
  launchers are not covered by this campaign's measurements).
- `__PYVENV_LAUNCHER__` is an internal variable that the maintainer explicitly
  declines to support (gh-83086, quoted in §3.2).

The supported alternative is a backchannel: the child reports `os.getpid()` to
the parent over a pipe, a socket, or a temporary file. That works with the
launcher, without it, and on every platform.

## 9. Documentation proposal

The proposal is deliberately narrow. It adds one subsection to `venv.rst`
describing what a Windows `venv` executable is and what follows from it, and a
short note on the `Popen.pid` entry in `subprocess.rst` restricted to
environments that use the launcher. It does not propose a source change, does not
document `sys._base_executable`, and does not recommend `__PYVENV_LAUNCHER__`.

Deliverables:

- [Proposed upstream issue](upstream-cpython-venv-process-semantics-001/proposed-issue.md)
- [Candidate changes](upstream-cpython-venv-process-semantics-001/proposed-docs-changes.txt)
  — the `venv.rst` subsection and the `subprocess.rst` note, with insertion
  points and reviewer notes

Both were re-checked in this revision against `main` at `0423fc6`:

- the `:gh:` role is used for gh-83086, because `:issue:` is the bpo
  identifier role and rejects an identifier that high;
- every claim is phrased as observed behaviour of the launcher CPython ships,
  with an explicit sentence that an enclosing job object or another supervisor
  can change what survives or is visible;
- the `subprocess.rst` note applies only when the launched `python.exe` is a
  launcher, and the `venv.rst` text excludes symlink-mode environments rather
  than describing them by inference;
- no version range is claimed in the documentation text: the launcher is
  recorded as appearing in 3.7.2 by the file's own versionchanged notes, and the
  measurements cover 3.13.17 and 3.14.10;
- the launcher paragraph states the mechanism `PC/venvlauncher.c` implements —
  `read_home()` at launch — rather than explaining why an in-place base upgrade
  keeps working, which was not measured here.

## 10. Limitations

- **Two versions only.** 3.13.17 and 3.14.10 were measured. The behaviour is not
  measured for 3.7 through 3.12, and each consequence may have appeared at a
  different point than the launcher itself.
- **One host.** Windows 10 Pro 19045, AMD64. Windows 11, ARM64, the Store
  package, conda environments, `pyenv-win` shims, and environments created with
  `--copies` from a non-standard base were not tested.
- **No symlink cell.** The host cannot create symbolic links without a privilege
  change, which the campaign's boundaries prohibited; the symlink path is
  therefore unmeasured and the documentation excludes it rather than guessing.
- **No POSIX control.** Nothing about POSIX process behaviour is measured here.
  The reproducer refuses to run off Windows, so this is a stated scope rather
  than an untested branch.
- **No development-revision cell.** The proposal's wording was checked against
  `main` at `0423fc6`, but no build of `main` was run.
- **Ownership is best-effort for descendants the probe did not start.** Their
  claim rests on the probe's own descendant snapshot, the recorded image, and a
  creation stamp read from the retained handle. That is stronger than a PID
  re-open, but it is not a kernel-issued parent-child proof; a descendant that
  cannot be claimed is left to self-expire rather than signalled.
- **The negative controls cover the refusal paths, not every failure mode.**
  They exercise a missing handle, a missing stamp, a mismatched stamp and a
  correct stamp. They do not simulate a handle reused across a process
  lifetime, which the handle-based design is meant to make impossible.
- **PID numbers are not reproduced in the published results.** The private
  journals retain them; the published table is role-based, so a reader cannot
  re-derive the exact processes of these runs.
- **Scope of the DeskMate connection.** DeskMate #215's *test fix* is not
  re-litigated here. This campaign addresses only what the upstream project
  documents.

## 11. Evidence, reproducibility and attribution

Private evidence, outside Git, under the campaign's evidence directory:

- the six review-correction journals under `runs-review/`, alongside the five
  earlier journals, so the published results can be compared against a second
  execution of the same bytes;
- the upstream sources fetched at `0423fc6` for the files cited in §3.3;
- byte-level hashes of both interpreters and both launchers;
- the exact `python -m venv` commands and the recorded `--symlinks` failure
  message;
- the standalone build archive and its extracted tree;
- the private sanitizer that turns the journals into the published role-based
  results.

Published artefacts:

| Path | Contents |
| --- | --- |
| `docs/research/upstream-cpython-venv-process-semantics-001/venv_process_probe.py` | The reproducer |
| `docs/research/upstream-cpython-venv-process-semantics-001/results.json` | Sanitized, role-based results, including the guards |
| `docs/research/upstream-cpython-venv-process-semantics-001/proposed-issue.md` | Upstream issue draft |
| `docs/research/upstream-cpython-venv-process-semantics-001/proposed-docs-changes.txt` | Candidate reStructuredText |

### 11.1 Attribution

- **Antigravity Research 004** (campaign `antigravity/gemini-pro-process-tree-001`)
  independently investigated this host and first recorded the Windows venv
  process topology described in §5: the launcher starting the base interpreter
  as an intermediate inside a job object with
  `KILL_ON_JOB_CLOSE | SILENT_BREAKAWAY_OK`, and the intermediate's children
  becoming unreachable in the parent-chain sense when the launcher ends. Its
  interpreter and launcher digests match the bytes measured here. This campaign
  re-derived the behaviour with its own probe and publishes no file from that
  campaign; the cross-reference is recorded in the receipt and in the proposed
  issue's attribution section.
- **Freebuff investigations** carried the same observation forward: the Windows
  test-performance and portable-test-optimization campaigns, then this
  qualification campaign, which measured it under both interpreters, with the
  enclosing-job case and with the ownership controls.

### 11.2 Receipts

Usage receipts for this campaign are in the
[supplementary ledger](../evidence/agent-usage/README.md): a startup checkpoint,
a completion checkpoint, a review-corrections receipt for the reviewed revision,
and two final-integration receipts for the reconciliations with `origin/main` at
`128a730` and `855cd6d`.
Provider token, credit and allowance figures were not observable to the agent
and are recorded as null rather than inferred.

**AI assistance.** An AI coding agent (Freebuff, provider-hosted) performed the
investigation, wrote the reproducer, ran the measurements, and drafted this
document and the proposed upstream text. A human operator defined the scope and
must review the submission before anything is sent upstream, as required by the
[CPython AI guidelines](https://devguide.python.org/getting-started/ai-tools/):
the submitter is responsible for the content and must be able to explain it.
That human review has **not** happened: the proposed issue says so explicitly
and must not be filed until a person has reviewed it and independently re-run
the reproducer, on at least one additional Windows host and ideally on 3.12.

## 12. Review findings and disposition

An independent review of the first revision raised the following. Every item was
addressed in this revision; none was waived.

| # | Finding | Disposition |
| --- | --- | --- |
| 1 | The probe's POSIX branch could not initialise: `_open()` default arguments referenced constants defined only in the Windows branch | POSIX branch removed. The probe is Windows-only and exits 3 with a clear message elsewhere; the report no longer implies portability |
| 2 | `terminate_verified()` allowed termination when the creation stamp was `None`, and cleanup paths were not uniformly verified | Termination now fails closed on a missing handle, missing stamp, unreadable stamp or mismatch, and reports `refused:*`. The launcher is acted on through its `CreateProcessW` handle; descendants are claimed through retained handles with the image and stamp recorded at open time, then re-checked before signalling. Cleanup runs deepest-first |
| 3 | The enclosing-job experiment had an assignment race | The launcher is now started suspended, assigned to the job, and only then resumed, so membership precedes any process creation. §5.3 records a pre-termination membership row instead of a caveat |
| 4 | Remaining probe logic needed review: liveness semantics, path containment, handle cleanup, bounded failure paths | `STILL_ACTIVE` is disambiguated with the object's signalled state; containment uses a separator-aware comparison with a sibling-prefix control; handles are closed on every path; per-case failures are caught and journalled; a run deadline records skipped cases instead of continuing; the ERROR_ACCESS_DENIED race after a process exits is reported as `already-gone` |
| 5 | Descendant survival and launcher termination were stated as universal guarantees | Both the report and the candidate text now state them as observed behaviour of the shipped launcher, explicitly changeable by an enclosing job object or another supervisor |
| 6 | The `subprocess` note was not restricted to redirector environments | The note now applies only when the launched `python.exe` is such a launcher, and says symlink-mode environments do not have one |
| 7 | Upstream references, statements, version applicability, roles and source locations needed independent verification | Re-checked through the GitHub API and at pinned commit `0423fc6`: issue states, PR #22715's title and merge date, the maintainer quotations, the `:gh:`/`:issue:` role split, and file/line locations. Version applicability corrected from 3.7.3 to 3.7.2, where the redirector actually appears |
| 8 | The `multiprocessing` bypass was conflated with a child PID backchannel | §8 now distinguishes them in a table and states that the proposed documentation recommends only the backchannel |
| 9 | The proposed issue claimed the human submitter had reviewed the work | That claim is removed. The draft states that human review and independent reproduction are pending and must precede filing |
| 10 | Attribution to Antigravity Research 004 and the Freebuff investigations was missing or thin | Added to the proposed issue, to §11.1, and to the review-corrections receipt |
| 11 | The issue's minimal reproducer did not support its termination and descendant-survival claims | The issue now separates the identity snippet from the termination case, references the full probe and how to run it, and reproduces the measured outcome table |

The probe was then re-run under both available Windows CPython versions in both
configurations, plus an enclosing-job run for each environment, and the
published results were regenerated from those journals.
