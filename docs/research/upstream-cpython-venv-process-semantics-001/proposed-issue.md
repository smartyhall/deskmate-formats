# Proposed upstream issue (draft — not submitted)

**Title:** Docs: describe the Windows venv redirector's process consequences
(`Popen.pid`, `sys.executable`, exit status)

**Type:** Documentation. No source change is proposed.

**Draft status.** This text was drafted by an AI agent (Freebuff) from
measurements on one Windows host. It has **not** been reviewed by a human
submitter, and the work has **not** been independently reproduced by anyone
other than the campaigns credited below. A human submitter must review every
claim, re-run the reproducer, and be able to explain the result before this is
filed; until then this document asserts no review that has not happened.
Nothing here has been submitted upstream.

## Summary

On Windows, a virtual environment's `Scripts\python.exe` is not a copy of the
interpreter unless the environment was created with symbolic links. It is a
small launcher, `venvlauncher.exe`, which reads `home` from `pyvenv.cfg`,
starts that installation's interpreter as a child process, waits for it, and
exits with the child's exit status. `PC/venvlauncher.c` shows this directly: it
creates the child with `CreateProcessW`, assigns it to a job object configured
with `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE | JOB_OBJECT_LIMIT_SILENT_BREAKAWAY_OK`,
waits, and returns the child's exit code.

Three consequences of that design are not described in the library reference:

1. `subprocess.Popen(...).pid` is the launcher's process ID, not the process ID
   of the interpreter that runs the code.
2. `sys.executable` inside that interpreter names the launcher, not the image
   that is executing.
3. Terminating the launcher ends the interpreter that runs the code, while
   processes the code started are not terminated and are no longer reachable by
   walking parent process IDs from the launcher.

These are properties of the launcher CPython ships on Windows, measured with no
other supervisor involved. They are not guarantees independent of the process
arrangement: an enclosing Windows job object, or another supervisor, can keep a
descendant visible, or end it, where the description above says neither
happens. The proposed documentation text says so explicitly.

## Reproduction

### Process identity (consequences 1 and 2)

Standard library only. Run on Windows once with a system interpreter and once
with a copy-mode environment's `python.exe`:

```python
import subprocess, sys

code = "import os, sys; print(os.getpid(), sys.executable, sep='|')"
proc = subprocess.Popen([sys.executable, "-I", "-c", code])
proc.wait()
print("Popen.pid =", proc.pid)
```

System interpreter: the printed PID equals `Popen.pid`, and `sys.executable` is
the executing image.

Copy-mode virtual environment, one run (identifiers differ on every run):

```
<interpreter pid>|<venv>\Scripts\python.exe
Popen.pid = <launcher pid>
```

Two processes, two numbers, and the second value names a file that is not the
executing image; the executing image is the base installation's `python.exe`.

### Termination and descendant survival (consequence 3)

This one needs more than the snippet above, because it requires watching a
process that the launched interpreter started. The fuller reproducer,
`venv_process_probe.py`, is a single standard-library file (Windows only; it
exits with status 3 on any other platform rather than pretending to measure
POSIX behaviour). It launches a worker through a named interpreter, records the
worker's own `os.getpid()`, `sys.executable` and `sys._base_executable`, has
the worker start a child, then ends the process the caller holds — normally or
by force — and samples the real tree afterwards from
`CreateToolhelp32Snapshot`, holding process handles so the post-mortem exit
codes survive. It can also run the same cases inside an enclosing job object.

```
python venv_process_probe.py --out results.json
<venv>\Scripts\python.exe venv_process_probe.py --out results.json
python venv_process_probe.py --out results.json --job-object
```

Measured with those bytes, CPython 3.13.17 and 3.14.10 (identical results in
both), Windows 10 Pro 19045 AMD64, copy-mode environment created with
`--without-pip`:

| Case | Launcher | Interpreter (intermediate) | Child | Grandchild | Reachable from the launcher afterwards |
| --- | --- | --- | --- | --- | --- |
| Natural exit, status 7 | `exit:7` | `exit:7` | alive | alive | nothing |
| Launcher terminated | `exit:1` | **`exit:0`** | alive | alive | nothing |

Three details matter:

- the intermediate's status under forced termination is 0, not the status the
  caller passed and not an error: it is ended by the kernel when the launcher's
  job handle closes;
- the empty parent-chain walk is not caused by the forced termination — a
  normal exit produces the same empty walk, because the intermediate has exited
  either way;
- the descendants keep running. They are not orphaned in the sense of having
  ended; they are unreachable from the launcher and have to be found some other
  way.

With `--job-object`, where the launcher is assigned to an enclosing job before
it is allowed to run, all four processes are members of that job and it reports
two active processes after the launcher dies, while the parent-chain walk still
returns nothing. A job object is therefore the Windows scope that can still see
and account for the survivors. The measured rows, including the per-case
cleanup outcomes and the negative controls described below, are in the
`results.json` published with this investigation.

## Why this is worth documenting rather than changing

gh-83086 establishes that the launcher is required — the Store distribution can
only be executed from outside its container — and that a launcher cannot report
the identity of the process it starts:

> We *need* the redirector process, which means you can't launch it and get the
> actual PID directly.

The same discussion names the substitute:

> Simple waits against the redirector will work fine, but for anything else you
> need the child process to print out its PID for the host, or use some other
> mechanism to communicate (named pipes, shared memory, etc.).

The launcher's own design was revisited and declined: gh-161511 proposed running
the interpreter in-process, and a core developer closed it as not planned on
2026-11-09, noting that the change "does unavoidably change the behaviour in
ways that need to be carefully communicated and treated as feature changes".
This issue does not reopen that; it asks for the behaviour that remains to be
described where a `subprocess` user will find it.

## Two mechanisms that are not the same

`multiprocessing` does not use a backchannel for this. Its Windows spawn backend
detects the redirector (`WINENV = not _path_eq(sys.executable,
sys._base_executable)`) and, when it would launch `sys.executable`, launches
`sys._base_executable` instead while setting `__PYVENV_LAUNCHER__` to the
environment's launcher — see `Lib/multiprocessing/popen_spawn_win32.py` and
bpo-35797, with the comment "When running in a venv, we bypass the redirect
executor and launch our base Python". That is a redirector **bypass**: the
intermediate process disappears, so the caller's PID is truthful.

A **backchannel** is a different mechanism: the interpreter is still launched
through the launcher, and the child reports `os.getpid()` to the parent over a
pipe, a socket, a temporary file or similar. It keeps the launcher, and
therefore keeps `sys.executable` naming the launcher.

They should not be documented as one technique. The bypass is internal, changes
which executable starts, and is not available to a `subprocess` caller. The
backchannel works with the redirector, without it, and on every platform — which
is why it is what the proposed text recommends.

## Proposal

Two documentation changes, both narrow:

- a short subsection in `Doc/library/venv.rst` describing the Windows launcher,
  the three consequences, the qualification that they are observed behaviour of
  that launcher, and the backchannel recommendation; and
- a note on `Popen.pid` in `Doc/library/subprocess.rst`, restricted to
  environments whose `python.exe` is such a launcher, pointing at that
  subsection.

The candidate text is prepared and can be attached or opened as a pull request
on request. It does not document `sys._base_executable`, does not recommend
setting `__PYVENV_LAUNCHER__`, and proposes no change to process management.

## Related

- gh-83086 (bpo-38905), open: venv python reports wrong sys.executable in a
  subprocess on Windows — the design discussion and the maintainer position.
- gh-86207 (bpo-42041), closed as completed; PR gh-22715 ("Clarify how Windows
  path search affects virtual environments") merged 2020-10-20. It addresses
  path search and does not cover process identity.
- gh-79978 (bpo-35797), closed as completed: the origin of the `multiprocessing`
  bypass described above.
- gh-161511, closed as not planned on 2026-11-09: the in-process launcher
  proposal. This issue does not reopen it.
- gh-82273 (bpo-38092), closed as completed: environment variables and
  `__PYVENV_LAUNCHER__`, which is where the variable's semantics were settled.

Source and documentation statements above were verified at python/cpython
`main` commit `0423fc6ca4e689c82b038133bb8a3717306f140c` on 2026-11-29
(`PC/venvlauncher.c`, `Doc/library/venv.rst`, `Doc/library/subprocess.rst`,
`Lib/multiprocessing/popen_spawn_win32.py`).

## Scope and version applicability

The redirector appears in 3.7.2 according to the existing `versionchanged`
notes in `Doc/library/venv.rst` (3.7.2 moved Windows to redirector scripts;
3.7.3 changed where they are copied). This investigation measured 3.13.17 and
3.14.10 only. It does not assert when each consequence began, and the proposed
text makes no version claim.

Not examined: symlink-mode environments (the test host cannot create symbolic
links without a privilege change), the Store distribution, conda environments,
`pyenv-win` shims, ARM64, and any non-Windows platform. The reproducer refuses
to run off Windows and makes no POSIX claim; a POSIX venv has no launcher
process, which is why the note is Windows-specific.

## Attribution

- **DeskMate issue #215** and its follow-ups (pull requests #247 and #249)
  raised the underlying observation: a Windows copy-mode environment's
  `Scripts\python.exe` behaves as a redirector, so a caller's process identity
  and its descendants do not match what `subprocess` implies.
- **Antigravity Research 004** (campaign `antigravity/gemini-pro-process-tree-001`)
  independently investigated the same host and first recorded the Windows venv
  process topology: the launcher starting the base interpreter as an
  intermediate inside a job object with
  `KILL_ON_JOB_CLOSE | SILENT_BREAKAWAY_OK`, and the intermediate's children
  being orphaned in the parent-chain sense when the launcher ends. Its recorded
  interpreter and launcher digests match the bytes used here.
- **Freebuff investigations** re-derived the behaviour with their own probe in
  the Windows test-performance and portable-test-optimization campaigns, and
  this qualification campaign measured it again with the published reproducer
  under both interpreters, with the enclosing-job case and with negative
  controls for the ownership rule. No file from the Antigravity campaign is
  published with this investigation.

## AI assistance

The investigation, the reproducer and this draft were prepared with an AI coding
agent (Freebuff). The measurements were run locally and are reproducible from
the attached script. Per the developer guide's AI guidelines, the human
submitter is responsible for the content and must be able to explain it: that
review has not happened yet, and this draft must not be filed until it has.
