# Upstream contribution qualification 001 — CPython Windows virtual-environment process semantics

Date: 2026-11-29
Campaign: `freebuff/upstream-cpython-venv-process-semantics-001`
Base: `cddb7ef` (`origin/main` after #247)
Branch: `freebuff/upstream-cpython-venv-process-semantics-001`
Origin: [DeskMate #215](https://github.com/smartyhall/deskmate-formats/issues/215), [PR #247](https://github.com/smartyhall/deskmate-formats/pull/247) and [PR #249](https://github.com/smartyhall/deskmate-formats/pull/249)
Upstream subject: CPython on Windows, the `venv` redirector, and `subprocess`/PID identity

**No upstream issue, PR or comment was submitted.** This document prepares a
narrow, reviewable submission for separate human review and operator
authorization. It changes no CPython source, no DeskMate production module, and
no global Python installation.

## 1. Result in one paragraph

The DeskMate #215 investigation attributed a test failure to an intermediate
launcher process created by copy-mode Windows virtual environments. That
mechanism is real, and this campaign reproduced it independently with a
standalone probe, but it is **narrower and more ordinary than a defect**: on
Windows a `venv`'s `Scripts\python.exe` is a redirector that starts the base
interpreter as a child and waits for it. Three consequences are undocumented in
the CPython library reference: `subprocess.Popen(...).pid` is the redirector's
identifier, `sys.executable` names the redirector rather than the executing
image, and the redirector's exit code is the base interpreter's, while processes
the code started are neither terminated nor reachable through a parent-chain walk
after the intermediate exits. The behaviour is deliberate, is acknowledged in
[gh-83086](https://github.com/python/cpython/issues/83086), and has no open
documentation change addressing it. The actionable defect is therefore a
documentation gap, not a process-management bug, and the proposed change is
confined to `Doc/library/venv.rst` plus one cross-reference in
`Doc/library/subprocess.rst`.

## 2. What the campaign did and did not do

| Item | State |
| --- | --- |
| Dedicated worktree and branch | Yes; branch `freebuff/upstream-cpython-venv-process-semantics-001` at `cddb7ef` |
| Standalone reproducer, standard library only | Yes: [`venv_process_probe.py`](upstream-cpython-venv-process-semantics-001/venv_process_probe.py) |
| Measured cells | 5 of 7 (§6) |
| Cells recorded unavailable | Symlink-mode environment, current CPython development revision, POSIX control (§6) |
| Upstream issue or PR submitted | No |
| Global Python installation modified | No |
| Shared interpreter used for package installation | No; environments were created with `--without-pip` and no package was installed |
| DeskMate production code changed | No |
| Emulator, guest or host input | None used |

## 3. Upstream landscape

### 3.1 Migrated identifiers and current state

| Old tracker | GitHub | Title | State on 2026-11-29 | Relevance here |
| --- | --- | --- | --- | --- |
| [bpo-38905](https://bugs.python.org/issue38905) | [#83086](https://github.com/python/cpython/issues/83086) | venv python reports wrong sys.executable in a subprocess on Windows | Open | The canonical discussion of the redirector's identity consequences |
| [bpo-42041](https://bugs.python.org/issue42041) | [#86207](https://github.com/python/cpython/issues/86207) | venv subprocess call to python resolves to wrong interpreter | Closed; addressed by docs PR [#22715](https://github.com/python/cpython/pull/22715), merged 2020-10-20 | The one existing documentation change; it addresses path search, not process identity |
| [bpo-35797](https://bugs.python.org/issue35797) | [#79978](https://github.com/python/cpython/issues/79978) | concurrent.futures.ProcessPoolExecutor does not work in venv on Windows | Closed, fixed | Origin of the `multiprocessing` workaround examined in §8 |
| [bpo-38092](https://bugs.python.org/issue38092) | [#82273](https://github.com/python/cpython/issues/82273) | environment variables not passed correctly using new virtualenv launching | Closed as completed, 2020-01-28 | Establishes that `__PYVENV_LAUNCHER__` changes interpreter semantics |
| — | [#161511](https://github.com/python/cpython/issues/161511) | Windows venv python.exe starts a second process; could the launcher run the interpreter in-process? | Closed as not planned, 2026-11-09 | Proposed removing the second process; the maintainer declined |

`#161511` is the only proposal found about the second process itself, and its
closure is the strongest argument for a documentation change. Steve Dower's
closing reply agrees the launcher "could" run the interpreter in-process but
notes that it "does unavoidably change the behaviour in ways that need to be
carefully communicated and treated as feature changes", and that Windows treats
the executable directory specially in ways the redirector change already
exposed. The source-level alternative was therefore considered and declined
three weeks before this campaign, which leaves documentation as the available
improvement. A submission should cite it so the proposal is not read as
re-opening a settled question.

No open issue, pull request, or documentation change was found that adds the
observations of §5 to the library reference. `Doc/library/subprocess.rst`
contains no mention of virtual environments at all: PR #22715 added a path-search
warning that names neither `venv` nor process identity.

### 3.2 What the maintainers have already said

These are quotations from [gh-83086](https://github.com/python/cpython/issues/83086)
and they bound what a proposal may claim:

- Steve Dower (CPython core developer), on the redirector's origin: it exists
  because the Store package "can only be *executed* from outside its container
  (we can't load the DLL directly)", and both distributions were switched over so
  they stay interchangeable.
- On PID identity: "getting the PID from the process directly rather than through
  a backchannel is simply not compatible with the other scenarios that venv has
  to support". "We *need* the redirector process, which means you can't launch it
  and get the actual PID directly."
- On the recommended substitute: "for anything else you need the child process to
  print out its PID for the host, or use some other mechanism to communicate
  (named pipes, shared memory, etc.)".
- On the `__PYVENV_LAUNCHER__` workaround: "Passing the internal environment
  variable around might help, but I don't want to fully support it because then
  that would prevent us fixing this properly!"

The last point is decisive for the shape of the proposal. Advising users to set
`__PYVENV_LAUNCHER__` in documentation would promote an interface the maintainer
declines to support. The proposal therefore documents the behaviour and points at
a backchannel, not at the private attribute.

### 3.3 Source evidence

`PC/venvlauncher.c` on `main` (read 2026-11-29) shows the mechanism directly:

- The redirector locates `pyvenv.cfg`, reads its `home` value, and resolves the
  base `python.exe` there.
- `smuggle_path()` sets `__PYVENV_LAUNCHER__` to the redirector's own path, with
  the comment that this is what the base interpreter needs in order to adopt the
  virtual environment.
- `launch()` creates a job object, sets
  `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE | JOB_OBJECT_LIMIT_SILENT_BREAKAWAY_OK`,
  starts the base interpreter with `CreateProcessW`, calls
  `AssignProcessToJobObject`, waits for it, and returns its exit code.
- A comment states explicitly: "We do not update argv[0] to point at the target
  runtime, and so we do not pass through our original argv[0] in an environment
  variable."

That combination produces every observation in §5: the base interpreter reports
the redirector's path as `sys.executable`; the caller holds the redirector's
handle; closing the redirector's job terminates the intermediate with exit code
zero; and `SILENT_BREAKAWAY_OK` lets independently created descendants survive
without joining the redirector's job.

`Doc/library/venv.rst` describes the `Scripts` directory as containing "a copy or
symlink of the Python executable (as appropriate for the platform or arguments
used at environment creation time)". Two `versionchanged` notes (3.7.2 and 3.7.3)
use the phrase "redirector scripts" without explaining that a redirector is a
separate process, and the Windows note concerns symlinks only. `sys._base_executable`
does not appear anywhere in `Doc/library/sys.rst`; it is a private attribute, and
this campaign found no public documentation of it in the library reference.

## 4. The reproducer

[`venv_process_probe.py`](upstream-cpython-venv-process-semantics-001/venv_process_probe.py)
is a single standard-library file. It imports no DeskMate module and reads no
project file, so it can be attached to an upstream issue unchanged.

It launches a worker through a named interpreter, has the worker publish its own
`os.getpid()`, `sys.executable`, `sys._base_executable`, `sys.prefix` and the PID
of a child it starts, then observes the operating system directly:

- process list and parent edges from `CreateToolhelp32Snapshot`;
- executing image path from `QueryFullProcessImageNameW`;
- creation stamp and exit status from `GetProcessTimes` and `GetExitCodeProcess`,
  held on open handles so a post-mortem exit code is not lost when the process
  object disappears;
- job membership and active count from `QueryInformationJobObject` and
  `IsProcessInJob`.

Safety properties:

- every synthetic child terminates itself after 90 seconds;
- a PID is signalled only after its creation stamp matches the stamp recorded
  while the process was ours;
- an identity mismatch, an unreadable stamp, or a vanished process leaves the
  number alone;
- the journal is written after every case, so an interrupted run still yields
  evidence;
- nothing outside the tracked set is enumerated destructively.

Command used (one per interpreter):

```
python venv_process_probe.py --out <journal>.json
<venv>\Scripts\python.exe venv_process_probe.py --out <journal>.json
python venv_process_probe.py --out <journal>.json --job-object
```

## 5. Measured behaviour

Host: Windows 10 Pro 19045, AMD64. Interpreters: CPython 3.13.17 (system
installation, `MSC v.1944 64-bit`) and CPython 3.14.10 (independently owned
standalone build unpacked into the campaign's private evidence directory; no
global installation was touched). Machine-readable results are in
[`results.json`](upstream-cpython-venv-process-semantics-001/results.json).

### 5.1 System interpreter — control

| Case | `Popen.pid` = `os.getpid()` | Chain | After the caller ends the process |
| --- | --- | --- | --- |
| Natural exit | Yes | caller → child (1 edge) | Caller `exit:7`; child `alive` and reachable |
| Forced termination | Yes | caller → child (1 edge) | Caller `exit:1`; child `alive` and reachable |

The system interpreter behaves as the `subprocess` documentation implies: one
process per `Popen`, and the parent-chain walk still finds the child after the
caller dies.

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
`Lib\venv\scripts\nt\venvlauncher.exe`, which is what a redirector copy is. Both
3.13 digests also match the values recorded independently in the Antigravity
Research 004 report for this host, so the same interpreter and the same launcher
are under test.

| Observation | 3.13.17 | 3.14.10 |
| --- | --- | --- |
| `Popen.pid` equals the executing interpreter's `os.getpid()` | No | No |
| `sys.executable` in the worker | `<venvs>\venv313-copy\Scripts\python.exe` | `<venvs>\venv314-from314\Scripts\python.exe` |
| Resolved image of the worker process | `<python313>\python.exe` | `<python314>\python.exe` |
| `sys._base_executable` | `<python313>\python.exe` | `<python314>\python.exe` |
| Chain before the caller ends anything | launcher → worker → child → grandchild (3 edges) | identical shape |

Terminal states, identical in both versions:

| Case | Launcher | Worker (intermediate) | Child | Grandchild | Reachable from the launcher afterwards |
| --- | --- | --- | --- | --- | --- |
| Natural exit, status 7 | `exit:7` | `exit:7` | `alive` | `alive` | nothing |
| Forced termination of the launcher | `exit:1` | `exit:0` | `alive` | `alive` | nothing |

Three details matter for the proposal:

1. **The intermediate's exit code is zero under forced termination**, not the
   status the caller passed and not an error. It is terminated by the kernel when
   the redirector's job handle closes, exactly as `venvlauncher.c` sets up.
2. **The loss of the parent chain is not caused by the forced termination.** A
   normal exit produces the same empty walk, because the intermediate has exited
   either way and Windows keeps only the dead process's identifier in its
   children's parent field.
3. **Exit-status transparency is preserved.** A caller that waits still sees the
   base interpreter's status (7 in this case), so a normal exit looks ordinary.

### 5.3 Enclosing Job Object

When the redirector is assigned to an outer job object with
`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` before it starts the intermediate:

| Observation | Result |
| --- | --- |
| Members still in the outer job after the launcher dies | launcher, worker, child, grandchild — all four |
| Outer job active count after the launcher dies | 2 |
| Descendants reachable by parent-chain walk | none |

The outer job retains and can count the survivors even though the parent chain
cannot reach them. That is consistent with the DeskMate
[process-tree observation record](process-tree-observation-20261127.md) §6 and
confirms, on this host, that a job is the only Windows scope that can support a
positive "the tree is over" observation.

## 6. Qualification matrix

| # | Cell | Status | Detail |
| --- | --- | --- | --- |
| 1 | Installed system CPython | Measured | 3.13.17; base `python.exe`, digest in §5.2 |
| 2 | Copy-mode Windows virtual environment | Measured | 3.13.17 and 3.14.10, both created with `--without-pip`; launchers byte-identical to `venvlauncher.exe` |
| 3 | Symlink-mode Windows virtual environment | **Unavailable** | `python -m venv --symlinks` printed `Unable to symlink …` and `Retrying with copies`; `os.symlink` raises WinError 1314 (`SeCreateSymbolicLinkPrivilege` not held). No privilege change was attempted |
| 4 | CPython 3.14 | Measured | 3.14.10 from a standalone build unpacked privately; not a host installation |
| 5 | Current CPython development revision | **Unavailable** | Would require a Visual Studio toolchain build; not attempted within this campaign's scope |
| 6 | POSIX negative control | **Unavailable** | WSL is not installed and no native POSIX interpreter is present on this host |
| 7 | Execution inside an enclosing Windows Job Object | Measured | §5.3 |

The reproducer contains a `/proc`-based POSIX branch for completeness, but it was
**never executed** on this host and is not evidence of anything.

## 7. Classification

| Observed behaviour | Classification | Basis |
| --- | --- | --- |
| A second, intermediate process executes the interpreter | Intentional, documented only obliquely | `venvlauncher.c`; `venv.rst` versionchanged notes say "redirector scripts" without describing a second process |
| `sys.executable` names the redirector, not the executing image | Intentional and undocumented as a consequence | `smuggle_path()` sets `__PYVENV_LAUNCHER__` deliberately; `venv.rst` does not state that `sys.executable` then names a launcher |
| `Popen.pid` is the redirector's PID | Intentional, acknowledged, undocumented | gh-83086 maintainer replies; `subprocess.rst` says only "The process ID of the child process" |
| The redirector's job uses `KILL_ON_JOB_CLOSE` plus `SILENT_BREAKAWAY_OK` | Implementation-specific, undocumented | Source only; no library reference mention |
| Forced termination of the redirector ends the intermediate with status 0 | Implementation-specific consequence | Measured; kernel behaviour of the job limit |
| Independently started descendants survive, and the parent chain cannot reach them | Implementation-specific consequence | Measured; consistent with DeskMate's Windows `parent-chain` finding |
| Normal exit returns the base interpreter's status | Intentional and transparent | Measured; the redirector returns the child's status |
| `sys._base_executable` exists and points at the base interpreter | Private attribute, undocumented | Absent from `Doc/library/sys.rst`; used by `multiprocessing` |

**Potentially defective:** none in process management. The separate identity of
the executing image from `sys.executable` is a designed consequence of a design
the maintainer defends, and [#161511](https://github.com/python/cpython/issues/161511)
proposed removing it, which maintainers declined in November 2026. What is
defective is the reference documentation: it says `Popen.pid` is "the process ID of the child process"
without qualification, in a module that never mentions virtual environments.

## 8. The `multiprocessing` workaround, measured

`Lib/multiprocessing/popen_spawn_win32.py` detects a Windows virtual environment
(`WINENV = not _path_eq(sys.executable, sys._base_executable)`) and, when the
executable it would use is `sys.executable`, substitutes
`sys._base_executable` and sets `env["__PYVENV_LAUNCHER__"] = sys.executable`
with the comment "When running in a venv, we bypass the redirect executor and
launch our base Python" (bpo-35797). This campaign measured the three
configurations side by side, from inside a copy-mode environment:

| Scenario | `Popen.pid` = `os.getpid()` | `sys.prefix` is the venv | venv `site-packages` importable |
| --- | --- | --- | --- |
| Launch the environment's `Scripts\python.exe` | No | Yes | Yes |
| Launch `sys._base_executable` directly | Yes | **No** | **No** |
| Launch `sys._base_executable` with `__PYVENV_LAUNCHER__` set to the launcher path | Yes | Yes | Yes |

This is the distinction that decides whether a workaround is usable. Directly
invoking the base interpreter is **not** a substitute for the environment: the
process becomes a base installation that cannot import anything installed into
the environment. Only the paired change — base executable plus
`__PYVENV_LAUNCHER__` — preserves virtual-environment semantics while giving the
caller a truthful PID.

Both facts are reason not to recommend it as a general workaround:

- `sys._base_executable` is private and undocumented, and it does not exist on
  every distribution (the Windows Store package, conda environments, and wrapper
  launchers are not covered by this campaign's measurements).
- `__PYVENV_LAUNCHER__` is an internal variable that the maintainer explicitly
  declines to support (gh-83086, quoted in §3.2).

The supported alternative is a backchannel: the child reports `os.getpid()` to
the parent over a pipe, a socket, or a temporary file. That works with the
redirector, without it, and on every platform.

## 9. Documentation proposal

The proposal is deliberately narrow. It adds one subsection to `venv.rst`
describing what a Windows `venv` executable is and what follows from it, and a
short note on the `Popen.pid` entry in `subprocess.rst`. It does not propose a
source change, does not document `sys._base_executable`, and does not recommend
`__PYVENV_LAUNCHER__`.

Deliverables:

- [Proposed upstream issue](upstream-cpython-venv-process-semantics-001/proposed-issue.md)
- [Candidate changes](upstream-cpython-venv-process-semantics-001/proposed-docs-changes.txt)
  — `venv.rst` subsection and the `subprocess.rst` cross-reference, both as
  reStructuredText ready to apply

Both avoid claims this campaign did not measure. Version applicability is stated
as "3.7.3 and later on Windows", which is where gh-83086 places the redirector
change; the measurements themselves cover 3.13.17 and 3.14.10.

## 10. Limitations

- **Two versions only.** 3.13.17 and 3.14.10 were measured. The behaviour is
  inferred, not measured, for 3.7 through 3.12, although the redirector is the
  same design and gh-83086 documents it from 3.7.3.
- **One host.** Windows 10 Pro 19045, AMD64. Windows 11, ARM64, the Store
  package, conda environments, `pyenv-win` shims, and environments created with
  `--copies` from a non-standard base were not tested.
- **No symlink cell.** The host cannot create symbolic links without a privilege
  change, which the campaign's boundaries prohibited; the symlink path is
  therefore unmeasured and the documentation proposal describes it only by a
  qualifier.
- **No POSIX control.** Nothing about POSIX process behaviour is measured here.
  The reproducer's `/proc` branch exists for completeness and was never run, so
  the proposal makes no cross-platform claim.
- **No development-revision cell.** The proposal's wording was checked against
  `main`, but no build of `main` was run.
- **Job-object assignment is not race-free.** The probe assigns the redirector to
  the outer job immediately after `Popen` returns. The redirector could in
  principle spawn its intermediate first; the membership observed here shows it
  did not, but that is a property of this run, not a guarantee.
- **PID numbers are not reproduced in the published results.** The private
  journals retain them; the published table is role-based, so a reader cannot
  re-derive the exact processes of these runs.
- **Scope of the DeskMate connection.** DeskMate #215's *test fix* is not
  re-litigated here. This campaign addresses only what the upstream project
  documents.

## 11. Evidence, reproducibility and attribution

Private evidence, outside Git, under the campaign's evidence directory:

- the run journals, including the two later re-runs of the published script
  bytes, kept so the published results can be compared against a second
  execution;
- byte-level hashes of both interpreters and both redirectors;
- the exact `python -m venv` commands and the recorded `--symlinks` failure
  message;
- the standalone build archive and its extracted tree.

Published artefacts:

| Path | Contents |
| --- | --- |
| `docs/research/upstream-cpython-venv-process-semantics-001/venv_process_probe.py` | The reproducer |
| `docs/research/upstream-cpython-venv-process-semantics-001/results.json` | Sanitized, role-based results |
| `docs/research/upstream-cpython-venv-process-semantics-001/proposed-issue.md` | Upstream issue draft |
| `docs/research/upstream-cpython-venv-process-semantics-001/proposed-docs-changes.txt` | Candidate reStructuredText |

Usage receipts for this campaign are in the
[supplementary ledger](../evidence/agent-usage/README.md): a startup checkpoint
and a completion checkpoint. Provider token, credit and allowance figures were
not observable to the agent and are recorded as null rather than inferred.

**AI assistance.** An AI coding agent (Freebuff, provider-hosted) performed the
investigation, wrote the reproducer, ran the measurements, and drafted this
document and the proposed upstream text. A human operator defined the scope and
must review the submission before anything is sent upstream, as required by the
[CPython AI guidelines](https://devguide.python.org/getting-started/ai-tools/):
the submitter is responsible for the content and must be able to explain it.
Two human-facing checks remain outstanding: every claim in the proposed text
should be re-read against §5 and §7, and the proposal should be re-tested on at
least one additional Windows host before filing.

## 12. Recommended next steps before submission

1. Human review of the exact proposed text against the measured table.
2. Re-run the probe on one further Windows host and on 3.12, to widen the
   version statement beyond two releases.
3. Cite [#161511](https://github.com/python/cpython/issues/161511) in the issue
   body. Its not-planned closure records that the source-level fix was considered
   and declined, which is the reason a documentation change is worth doing now.
4. File the documentation issue first, not a pull request. gh-83086 is open and
   long-running; a documentation PR that lands without a maintainer's agreement
   on wording is likely to be closed, and the AI-tools policy explicitly
   penalizes unproductive submissions.
