# Proposed upstream issue

**Title:** Docs: describe the Windows venv redirector's process consequences
(`Popen.pid`, `sys.executable`, exit status)

**Type:** Documentation. No source change is proposed.

---

## Summary

On Windows, a virtual environment's `Scripts\python.exe` is a launcher
(`venvlauncher.exe`) that starts the base installation's interpreter as a child
process. Three consequences of that design are not described in the library
reference, and each one misleads code that reasons about processes:

1. `subprocess.Popen(...).pid` is the launcher's process ID, not the process ID
   of the interpreter that runs the code.
2. `sys.executable` inside that interpreter names the launcher, not the image
   that is executing.
3. Terminating the launcher terminates the interpreter that runs the code, while
   processes the code started are neither terminated nor reachable by walking
   parent process IDs from the launcher.

## Reproduction

Standard library only; run on Windows, once with a system interpreter and once
with a copy-mode virtual environment's `python.exe`:

```python
import os, subprocess, sys

code = "import os, sys; print(os.getpid(), sys.executable, sep='|')"
proc = subprocess.Popen([sys.executable, "-I", "-c", code])
proc.wait()
print("Popen.pid =", proc.pid)
```

System interpreter: the printed PID equals `Popen.pid`, and `sys.executable` is
the running image.

Copy-mode virtual environment, status quo:

```
17024|C:\venv\Scripts\python.exe
Popen.pid = 20424
```

Two processes, two numbers; the second value names a file that is not the
executing image. Both interpreters are CPython 3.13.17 and 3.14.10 on Windows 10
19045 (AMD64).

## Why this is worth documenting rather than changing

The discussion in gh-83086 establishes that the redirector is required — the
Store distribution can only be executed from outside its container — and that a
launcher cannot report the identity of the process it starts:

> We *need* the redirector process, which means you can't launch it and get the
> actual PID directly.

The supported substitute is a backchannel: the child reports `os.getpid()` to the
parent. That is what `multiprocessing` effectively does, and it works regardless
of the redirector. It is not currently mentioned anywhere a `subprocess` user
would look, and `subprocess.rst` does not mention virtual environments at all.

## Proposal

Two documentation changes, both narrow:

- a short subsection in `Doc/library/venv.rst` describing the Windows launcher
  and the three consequences above, with `sys.executable` explained rather than
  left as an apparent inconsistency; and
- a note on `Popen.pid` in `Doc/library/subprocess.rst` pointing at it.

The candidate text is prepared and can be attached or opened as a PR on request.
It does not document `sys._base_executable`, does not recommend setting
`__PYVENV_LAUNCHER__`, and proposes no change to process management.

## Related

- gh-83086 (bpo-38905), open: venv python reports wrong sys.executable in a
  subprocess on Windows — the design discussion and the maintainer position.
- gh-86207 (bpo-42041), closed; PR gh-22715 clarified path search for virtual
  environments in `subprocess.rst`. It does not cover process identity.
- gh-79978 (bpo-35797), closed: the `multiprocessing` workaround that this
  documentation would describe from the user's side.
- gh-161511, closed as not planned on 2026-11-09: a proposal to run the
  interpreter in-process. The maintainer reply agreed it was possible but would
  unavoidably change behaviour. This issue does not re-open it; it documents the
  behaviour that remains.
- gh-82273 (bpo-38092), closed: environment variables and `__PYVENV_LAUNCHER__`.

## Scope

Measured on CPython 3.13.17 and 3.14.10, Windows 10 Pro 19045, AMD64. The
redirector is present from 3.7.3 onwards, per the `venv` versionchanged notes and
gh-83086; later versions were not re-measured here. The Store distribution,
conda environments, and `pyenv-win` shims were not examined, and symlink-mode
environments could not be created on the test host (no
`SeCreateSymbolicLinkPrivilege`).

## AI assistance

This report and the reproduction were prepared with an AI coding agent
(Freebuff). The measurements were run locally and are reproducible from the
script in the appendix; the submitter has reviewed the text and can explain it,
per the developer guide's AI guidelines.
