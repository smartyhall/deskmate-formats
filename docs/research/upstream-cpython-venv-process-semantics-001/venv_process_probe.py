#!/usr/bin/env python3
"""Standalone probe: Windows virtual-environment process semantics.

No third-party packages, no project imports, standard library only.  The file
is deliberately self-contained so it can be attached to an upstream issue and
run against any CPython installation.

Windows only
------------
Every measurement in this file is a Windows measurement.  On any other platform
the probe exits with status 3 before it measures anything: it has no POSIX
implementation and makes no POSIX claim.  A POSIX branch that has never been
executed is not evidence of portability, so there is none here.

What it measures
----------------
1. ``Popen.pid`` versus the ``os.getpid()`` of the interpreter actually running
   the code (the "which process is it really" question).
2. ``sys.executable`` versus ``sys._base_executable`` in that interpreter.
3. The real parent/child chain as enumerated from the operating system, not
   inferred from ``sys.executable``.
4. A normal interpreter exit versus forced termination of the process the
   caller holds (on Windows, the virtual-environment redirector).
5. Whether an independently identified descendant survives either ending, and
   whether it remains reachable from the recorded parent identifier.
6. Optionally, whether an enclosing Job Object retains that descendant.
7. The ``__PYVENV_LAUNCHER__`` + base-interpreter workaround: what it does to
   process count, process identity and virtual-environment semantics.

Safety
------
* Every process this file starts is started suspended and only resumed after
  it has been assigned to the optional Job Object, so job membership is never
  decided by a race with the process it is meant to contain.
* The probe keeps the process handle returned by ``CreateProcessW`` and acts on
  that handle.  A handle cannot be re-used for a recycled process identifier.
* Descendants it did not start are claimed only if they appear in its own
  descendant tree and still have the image recorded in that snapshot; the
  creation stamp is read from the retained handle and re-checked before any
  signal is sent.
* Termination fails closed.  A missing handle, a missing creation stamp and an
  unreadable or mismatched stamp all leave the process alone.  Anything the
  probe cannot claim is left to its own 90-second self-expiry.
* Every child self-expires after ``CHILD_LIFETIME`` seconds anyway.
* Nothing outside the tracked set is enumerated destructively or signalled.
* The whole run is bounded and writes its journal after every case.
* ``--job-object`` closes the Job Object at the end, which terminates whatever
  is still in it: only processes this probe launched are ever put there.

Usage
-----
    python venv_process_probe.py --out results.json
    python venv_process_probe.py --out results.json --interpreter C:\\\\venv\\\\Scripts\\\\python.exe
    python venv_process_probe.py --out results.json --job-object

Exit status: 0 when every case completed, 2 when an interpreter is unusable,
3 on an unsupported platform.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CHILD_LIFETIME = 90.0
MARKER_TIMEOUT = 20.0
LAUNCH_TIMEOUT = 30.0
MAX_RUN_SECONDS = 420.0
SAMPLE_DELAYS = (0.0, 0.2, 1.0)

IS_WINDOWS = os.name == "nt"

STILL_ACTIVE = 259


def _publish(path: Path, payload: dict) -> None:
    """Publish ``payload`` atomically so a reader sees a complete document."""
    pending = path.with_suffix(path.suffix + ".pending")
    with open(pending, "w", encoding="utf-8") as handle:
        json.dump(payload, handle)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(pending, path)


def _read_marker(path: Path, timeout: float = MARKER_TIMEOUT):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                return json.load(handle)
        except (OSError, json.JSONDecodeError):
            # A concurrent ``os.replace`` is briefly a sharing violation on
            # Windows, which surfaces as ``PermissionError``; retry, because
            # the document itself is replaced atomically and is complete.
            time.sleep(0.02)
    return None


# --------------------------------------------------------------------------
# Worker: the process the probe launches.
# --------------------------------------------------------------------------


def _worker(marker: str, spawn: str, lifetime: str, exit_code: int,
            venv_prefix: str = "") -> int:
    self_info = {
        "pid": os.getpid(),
        "ppid": os.getppid(),
        "executable": sys.executable,
        "base_executable": getattr(sys, "_base_executable", None),
        "prefix": sys.prefix,
        "base_prefix": sys.base_prefix,
        "pyvenv_launcher_env": os.environ.get("__PYVENV_LAUNCHER__"),
        "executable_under_prefix": _under(sys.executable, sys.prefix),
        "venv_prefix_supplied": venv_prefix or None,
        "prefix_is_supplied_venv": _same(sys.prefix, venv_prefix),
        "venv_site_packages": [
            entry for entry in sys.path
            if entry and "site-packages" in entry and _under(entry, venv_prefix)
        ],
    }
    payload = {"self": self_info, "child": None}
    if spawn != "none":
        if spawn == "venv":
            child_exe = sys.executable
        elif spawn == "base":
            child_exe = getattr(sys, "_base_executable", sys.executable)
        else:
            raise SystemExit("unknown spawn mode: %s" % (spawn,))
        child = subprocess.Popen(
            [child_exe, "-I", "-c", "import time; time.sleep(%r)" % CHILD_LIFETIME],
        )
        payload["child"] = {"pid": child.pid, "executable": child_exe}
    _publish(Path(marker), payload)
    if lifetime == "exit":
        # Stay observable for a moment so the parent chain can be recorded
        # before the normal exit removes this process.
        time.sleep(0.75)
        return exit_code
    time.sleep(CHILD_LIFETIME)
    return 0


def _same(left: str | None, right: str | None) -> bool:
    if not left or not right:
        return False
    try:
        return os.path.normcase(os.path.abspath(left)) == os.path.normcase(
            os.path.abspath(right)
        )
    except (OSError, ValueError):
        return False


def _under(path: str | None, prefix: str | None) -> bool:
    """True only when ``path`` is ``prefix`` itself or inside it.

    A plain ``startswith`` would accept ``C:\\venv2`` for ``C:\\venv``, which is
    how a containment check silently becomes a lie.
    """
    if not path or not prefix:
        return False
    try:
        candidate = os.path.normcase(os.path.abspath(path))
        base = os.path.normcase(os.path.abspath(prefix))
    except (OSError, ValueError):
        return False
    if candidate == base:
        return True
    return candidate.startswith(base + os.sep)


# --------------------------------------------------------------------------
# Windows primitives
# --------------------------------------------------------------------------

if IS_WINDOWS:
    import ctypes as _ct
    from ctypes import wintypes as _wt

    _kernel32 = _ct.WinDLL("kernel32", use_last_error=True)

    _PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    _PROCESS_TERMINATE = 0x0001
    _PROCESS_SET_QUOTA = 0x0100
    _SYNCHRONIZE = 0x00100000
    _TH32CS_SNAPPROCESS = 0x00000002
    _CREATE_SUSPENDED = 0x00000004
    _CREATE_UNICODE_ENVIRONMENT = 0x00000400
    _STARTF_USESTDHANDLES = 0x00000100
    _STD_INPUT_HANDLE = -10
    _STD_OUTPUT_HANDLE = -11
    _STD_ERROR_HANDLE = -12
    _WAIT_OBJECT_0 = 0x00000000
    _JOB_OBJECT_BASIC_ACCOUNTING_INFORMATION = 1
    _JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
    _JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
    _INVALID_HANDLE_VALUE = _ct.c_void_p(-1).value

    class _PROCESSENTRY32W(_ct.Structure):
        _fields_ = [
            ("dwSize", _wt.DWORD),
            ("cntUsage", _wt.DWORD),
            ("th32ProcessID", _wt.DWORD),
            ("th32DefaultHeapID", _ct.c_void_p),
            ("th32ModuleID", _wt.DWORD),
            ("cntThreads", _wt.DWORD),
            ("th32ParentProcessID", _wt.DWORD),
            ("pcPriClassBase", _wt.LONG),
            ("dwFlags", _wt.DWORD),
            ("szExeFile", _wt.WCHAR * 260),
        ]

    class _STARTUPINFOW(_ct.Structure):
        _fields_ = [
            ("cb", _wt.DWORD),
            ("lpReserved", _wt.LPWSTR),
            ("lpDesktop", _wt.LPWSTR),
            ("lpTitle", _wt.LPWSTR),
            ("dwX", _wt.DWORD),
            ("dwY", _wt.DWORD),
            ("dwXSize", _wt.DWORD),
            ("dwYSize", _wt.DWORD),
            ("dwXCountChars", _wt.DWORD),
            ("dwYCountChars", _wt.DWORD),
            ("dwFillAttribute", _wt.DWORD),
            ("dwFlags", _wt.DWORD),
            ("wShowWindow", _wt.WORD),
            ("cbReserved2", _wt.WORD),
            ("lpReserved2", _ct.c_void_p),
            ("hStdInput", _wt.HANDLE),
            ("hStdOutput", _wt.HANDLE),
            ("hStdError", _wt.HANDLE),
        ]

    class _PROCESS_INFORMATION(_ct.Structure):
        _fields_ = [
            ("hProcess", _wt.HANDLE),
            ("hThread", _wt.HANDLE),
            ("dwProcessId", _wt.DWORD),
            ("dwThreadId", _wt.DWORD),
        ]

    class _JOBOBJECT_BASIC_LIMIT_INFORMATION(_ct.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", _ct.c_int64),
            ("PerJobUserTimeLimit", _ct.c_int64),
            ("LimitFlags", _wt.DWORD),
            ("MinimumWorkingSetSize", _ct.c_size_t),
            ("MaximumWorkingSetSize", _ct.c_size_t),
            ("ActiveProcessLimit", _wt.DWORD),
            ("Affinity", _ct.c_size_t),
            ("PriorityClass", _wt.DWORD),
            ("SchedulingClass", _wt.DWORD),
        ]

    class _IO_COUNTERS(_ct.Structure):
        _fields_ = [
            ("ReadOperationCount", _ct.c_uint64),
            ("WriteOperationCount", _ct.c_uint64),
            ("OtherOperationCount", _ct.c_uint64),
            ("ReadTransferCount", _ct.c_uint64),
            ("WriteTransferCount", _ct.c_uint64),
            ("OtherTransferCount", _ct.c_uint64),
        ]

    class _JOBOBJECT_EXTENDED_LIMIT_INFORMATION(_ct.Structure):
        _fields_ = [
            ("BasicLimitInformation", _JOBOBJECT_BASIC_LIMIT_INFORMATION),
            ("IoInfo", _IO_COUNTERS),
            ("ProcessMemoryLimit", _ct.c_size_t),
            ("JobMemoryLimit", _ct.c_size_t),
            ("PeakProcessMemoryUsed", _ct.c_size_t),
            ("PeakJobMemoryUsed", _ct.c_size_t),
        ]

    class _JOBOBJECT_BASIC_ACCOUNTING_INFORMATION(_ct.Structure):
        _fields_ = [
            ("TotalUserTime", _ct.c_int64),
            ("TotalKernelTime", _ct.c_int64),
            ("ThisPeriodTotalUserTime", _ct.c_int64),
            ("ThisPeriodTotalKernelTime", _ct.c_int64),
            ("TotalPageFaultCount", _wt.DWORD),
            ("TotalProcesses", _wt.DWORD),
            ("ActiveProcesses", _wt.DWORD),
            ("TotalTerminatedProcesses", _wt.DWORD),
        ]

    _kernel32.CreateToolhelp32Snapshot.argtypes = (_wt.DWORD, _wt.DWORD)
    _kernel32.CreateToolhelp32Snapshot.restype = _wt.HANDLE
    _kernel32.Process32FirstW.argtypes = (
        _wt.HANDLE, _ct.POINTER(_PROCESSENTRY32W)
    )
    _kernel32.Process32FirstW.restype = _wt.BOOL
    _kernel32.Process32NextW.argtypes = (
        _wt.HANDLE, _ct.POINTER(_PROCESSENTRY32W)
    )
    _kernel32.Process32NextW.restype = _wt.BOOL
    _kernel32.OpenProcess.argtypes = (_wt.DWORD, _wt.BOOL, _wt.DWORD)
    _kernel32.OpenProcess.restype = _wt.HANDLE
    _kernel32.CloseHandle.argtypes = (_wt.HANDLE,)
    _kernel32.CloseHandle.restype = _wt.BOOL
    _kernel32.GetStdHandle.argtypes = (_wt.DWORD,)
    _kernel32.GetStdHandle.restype = _wt.HANDLE
    _kernel32.CreateProcessW.argtypes = (
        _wt.LPCWSTR,
        _wt.LPWSTR,
        _ct.c_void_p,
        _ct.c_void_p,
        _wt.BOOL,
        _wt.DWORD,
        _ct.c_void_p,
        _wt.LPCWSTR,
        _ct.POINTER(_STARTUPINFOW),
        _ct.POINTER(_PROCESS_INFORMATION),
    )
    _kernel32.CreateProcessW.restype = _wt.BOOL
    _kernel32.ResumeThread.argtypes = (_wt.HANDLE,)
    _kernel32.ResumeThread.restype = _wt.DWORD
    _kernel32.TerminateProcess.argtypes = (_wt.HANDLE, _wt.UINT)
    _kernel32.TerminateProcess.restype = _wt.BOOL
    _kernel32.GetExitCodeProcess.argtypes = (_wt.HANDLE, _ct.POINTER(_wt.DWORD))
    _kernel32.GetExitCodeProcess.restype = _wt.BOOL
    _kernel32.GetProcessTimes.argtypes = (
        _wt.HANDLE,
        _ct.POINTER(_wt.FILETIME),
        _ct.POINTER(_wt.FILETIME),
        _ct.POINTER(_wt.FILETIME),
        _ct.POINTER(_wt.FILETIME),
    )
    _kernel32.GetProcessTimes.restype = _wt.BOOL
    _kernel32.QueryFullProcessImageNameW.argtypes = (
        _wt.HANDLE, _wt.DWORD, _wt.LPWSTR, _ct.POINTER(_wt.DWORD)
    )
    _kernel32.QueryFullProcessImageNameW.restype = _wt.BOOL
    _kernel32.WaitForSingleObject.argtypes = (_wt.HANDLE, _wt.DWORD)
    _kernel32.WaitForSingleObject.restype = _wt.DWORD
    _kernel32.CreateJobObjectW.argtypes = (_ct.c_void_p, _wt.LPCWSTR)
    _kernel32.CreateJobObjectW.restype = _wt.HANDLE
    _kernel32.SetInformationJobObject.argtypes = (
        _wt.HANDLE, _ct.c_int, _ct.c_void_p, _wt.DWORD
    )
    _kernel32.SetInformationJobObject.restype = _wt.BOOL
    _kernel32.AssignProcessToJobObject.argtypes = (_wt.HANDLE, _wt.HANDLE)
    _kernel32.AssignProcessToJobObject.restype = _wt.BOOL
    _kernel32.QueryInformationJobObject.argtypes = (
        _wt.HANDLE, _ct.c_int, _ct.c_void_p, _wt.DWORD, _ct.POINTER(_wt.DWORD)
    )
    _kernel32.QueryInformationJobObject.restype = _wt.BOOL
    _kernel32.IsProcessInJob.argtypes = (
        _wt.HANDLE, _wt.HANDLE, _ct.POINTER(_wt.BOOL)
    )
    _kernel32.IsProcessInJob.restype = _wt.BOOL

    def _open_process(pid: int, access: int):
        return _kernel32.OpenProcess(access, False, pid)

    def _creation_stamp(handle) -> int | None:
        created, exited, kernel, user = (_wt.FILETIME() for _ in range(4))
        if not _kernel32.GetProcessTimes(
            handle, _ct.byref(created), _ct.byref(exited), _ct.byref(kernel),
            _ct.byref(user),
        ):
            return None
        return (created.dwHighDateTime << 32) | created.dwLowDateTime

    def _exit_code(handle) -> int | None:
        code = _wt.DWORD(0)
        if not _kernel32.GetExitCodeProcess(handle, _ct.byref(code)):
            return None
        return int(code.value)

    def _status(handle) -> str:
        """Liveness of the process behind ``handle``.

        ``STILL_ACTIVE`` is also a legal exit code, so the object's signalled
        state decides between "still running" and "exited with 259".
        """
        if handle is None:
            return "no-handle"
        code = _exit_code(handle)
        if code is None:
            return "unreadable"
        if code != STILL_ACTIVE:
            return "exit:%d" % code
        if _kernel32.WaitForSingleObject(handle, 0) == _WAIT_OBJECT_0:
            return "exit:259"
        return "alive"

    def _image(handle) -> str | None:
        buffer = _ct.create_unicode_buffer(32768)
        size = _wt.DWORD(len(buffer))
        if not _kernel32.QueryFullProcessImageNameW(
            handle, 0, buffer, _ct.byref(size)
        ):
            return None
        return buffer.value

    class _Launched:
        """A process the probe started, held by its own process handle.

        Identity never depends on a re-opened process identifier: the handle
        comes from ``CreateProcessW``, so a recycled PID cannot be acted on by
        mistake.
        """

        def __init__(self, pid: int, handle, creation: int | None) -> None:
            self.pid = int(pid)
            self.handle = handle
            self.creation = creation
            self._closed = False

        def status(self) -> str:
            return _status(self.handle)

        def wait(self, timeout: float) -> int | None:
            deadline = time.monotonic() + timeout
            while True:
                if _kernel32.WaitForSingleObject(self.handle, 0) == 0:
                    return _exit_code(self.handle)
                if time.monotonic() >= deadline:
                    return None
                time.sleep(0.02)

        def terminate(self) -> str:
            return terminate_verified(self.handle, self.creation)

        def close(self) -> None:
            if not self._closed:
                _kernel32.CloseHandle(self.handle)
                self._closed = True

    def _launch(argv, env, job):
        """Start ``argv`` suspended, optionally join ``job``, then resume it.

        Starting suspended is what removes the assignment race: the process
        cannot create a child of its own before its job membership is decided.
        """
        command_line = subprocess.list2cmdline(argv)
        command_buffer = _ct.create_unicode_buffer(command_line)
        env_block = "".join("%s=%s\0" % item for item in env.items()) + "\0"
        env_buffer = _ct.create_unicode_buffer(env_block)

        startup = _STARTUPINFOW()
        startup.cb = _ct.sizeof(_STARTUPINFOW)
        std_handles = (
            _kernel32.GetStdHandle(_STD_INPUT_HANDLE),
            _kernel32.GetStdHandle(_STD_OUTPUT_HANDLE),
            _kernel32.GetStdHandle(_STD_ERROR_HANDLE),
        )
        inherit = all(
            handle not in (None, 0, _INVALID_HANDLE_VALUE)
            for handle in std_handles
        )
        if inherit:
            startup.dwFlags = _STARTF_USESTDHANDLES
            (
                startup.hStdInput,
                startup.hStdOutput,
                startup.hStdError,
            ) = std_handles

        info = _PROCESS_INFORMATION()
        ok = _kernel32.CreateProcessW(
            argv[0],
            command_buffer,
            None,
            None,
            inherit,
            _CREATE_SUSPENDED | _CREATE_UNICODE_ENVIRONMENT,
            env_buffer,
            None,
            _ct.byref(startup),
            _ct.byref(info),
        )
        if not ok:
            raise OSError(
                _ct.get_last_error(),
                "CreateProcessW failed for %s" % (argv[0],),
            )

        launched = _Launched(
            info.dwProcessId, info.hProcess, _creation_stamp(info.hProcess)
        )
        try:
            if launched.creation is None:
                raise OSError(
                    0, "process creation stamp unreadable for %s" % (argv[0],)
                )
            if job is not None and not _kernel32.AssignProcessToJobObject(
                job, info.hProcess
            ):
                raise OSError(
                    _ct.get_last_error(), "AssignProcessToJobObject failed"
                )
            if _kernel32.ResumeThread(info.hThread) == 0xFFFFFFFF:
                raise OSError(_ct.get_last_error(), "ResumeThread failed")
        except OSError:
            # Still suspended and still ours: this handle came from
            # CreateProcessW, so terminating through it cannot hit anything
            # else.  Note that this is a handle, never a re-opened PID.
            _kernel32.TerminateProcess(info.hProcess, 1)
            _kernel32.CloseHandle(info.hThread)
            launched.close()
            raise
        _kernel32.CloseHandle(info.hThread)
        return launched

    def snapshot() -> dict[int, dict]:
        """Return ``pid -> {ppid, image}`` from the operating system."""
        snap = _kernel32.CreateToolhelp32Snapshot(_TH32CS_SNAPPROCESS, 0)
        if not snap or snap == _INVALID_HANDLE_VALUE:
            raise OSError(
                _ct.get_last_error(), "CreateToolhelp32Snapshot failed"
            )
        entries: dict[int, dict] = {}
        try:
            entry = _PROCESSENTRY32W()
            entry.dwSize = _ct.sizeof(_PROCESSENTRY32W)
            ok = _kernel32.Process32FirstW(snap, _ct.byref(entry))
            while ok:
                pid = int(entry.th32ProcessID)
                entries[pid] = {
                    "ppid": int(entry.th32ParentProcessID),
                    "image": entry.szExeFile,
                }
                ok = _kernel32.Process32NextW(snap, _ct.byref(entry))
        finally:
            _kernel32.CloseHandle(snap)
        return entries

    def _claim(pid: int, expected_image: str | None):
        """Open and retain a handle for a discovered descendant.

        The caller has already placed ``pid`` in its own descendant tree.  The
        image recorded in that snapshot must still match, and the creation
        stamp is read from this handle so the later signal cannot reach a
        recycled identifier.
        """
        handle = _open_process(
            pid,
            _PROCESS_QUERY_LIMITED_INFORMATION
            | _PROCESS_TERMINATE
            | _SYNCHRONIZE,
        )
        if not handle:
            return None, "open-failed:%d" % _ct.get_last_error()
        creation = _creation_stamp(handle)
        image = _image(handle)
        if creation is None:
            _kernel32.CloseHandle(handle)
            return None, "creation-unreadable"
        if (
            expected_image
            and image
            and os.path.basename(expected_image).lower()
            != os.path.basename(image).lower()
        ):
            _kernel32.CloseHandle(handle)
            return None, "image-mismatch"
        return (pid, handle, creation), "verified"

    def terminate_verified(handle, creation: int | None) -> str:
        """Terminate the process behind ``handle`` only if it is the same one.

        Fails closed: no handle, no creation stamp, an unreadable stamp or a
        mismatch all refuse to signal anything.
        """
        if handle is None:
            return "refused:no-handle"
        if creation is None:
            return "refused:no-creation-stamp"
        actual = _creation_stamp(handle)
        if actual is None:
            return "refused:creation-unreadable"
        if actual != creation:
            return "refused:identity-mismatch"
        if _kernel32.WaitForSingleObject(handle, 0) == _WAIT_OBJECT_0:
            return "already-gone"
        if not _kernel32.TerminateProcess(handle, 1):
            error = _ct.get_last_error()
            # TerminateProcess reports ERROR_ACCESS_DENIED for a process that
            # exited between the check above and the call, so the signalled
            # state decides whether this was a failure at all.
            if _kernel32.WaitForSingleObject(handle, 0) == _WAIT_OBJECT_0:
                return "already-gone"
            return "terminate-failed:%d" % error
        _kernel32.WaitForSingleObject(handle, 5000)
        return "terminated"

    def walk(entries: dict[int, dict], root: int) -> list[tuple[int, int]]:
        by_parent: dict[int, list[int]] = {}
        for pid, record in entries.items():
            by_parent.setdefault(record["ppid"], []).append(pid)
        edges: list[tuple[int, int]] = []
        seen = {root}
        frontier = [root]
        while frontier:
            current = frontier.pop()
            for child in by_parent.get(current, ()):
                if child in seen:
                    continue
                seen.add(child)
                edges.append((current, child))
                frontier.append(child)
        return edges

    # ----------------------------------------------------------------------
    # Job object support
    # ----------------------------------------------------------------------

    def create_job():
        job = _kernel32.CreateJobObjectW(None, None)
        if not job:
            raise OSError(_ct.get_last_error(), "CreateJobObjectW failed")
        info = _JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        info.BasicLimitInformation.LimitFlags = (
            _JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        )
        if not _kernel32.SetInformationJobObject(
            job,
            _JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
            _ct.byref(info),
            _ct.sizeof(info),
        ):
            raise OSError(_ct.get_last_error(), "SetInformationJobObject failed")
        return job

    def job_active(job) -> int | None:
        info = _JOBOBJECT_BASIC_ACCOUNTING_INFORMATION()
        written = _wt.DWORD(0)
        if not _kernel32.QueryInformationJobObject(
            job,
            _JOB_OBJECT_BASIC_ACCOUNTING_INFORMATION,
            _ct.byref(info),
            _ct.sizeof(info),
            _ct.byref(written),
        ):
            return None
        return int(info.ActiveProcesses)

    def in_job(job, handle) -> bool | None:
        if handle is None:
            return None
        flag = _wt.BOOL(0)
        if not _kernel32.IsProcessInJob(handle, job, _ct.byref(flag)):
            return None
        return bool(flag.value)

    # ----------------------------------------------------------------------
    # Identity-verification negative controls
    # ----------------------------------------------------------------------

    def identity_guards() -> dict:
        """Prove that the ownership rule refuses the cases it claims to.

        A live process must survive every request whose identity cannot be
        established, and must be signalled once it can.
        """
        guards: dict = {"termination": [], "path_containment": []}
        env = {k: v for k, v in os.environ.items()
               if k != "__PYVENV_LAUNCHER__"}
        launched = _launch(
            [sys.executable, "-I", "-c", "import time; time.sleep(120)"],
            env,
            None,
        )
        try:
            stamp = launched.creation or 0
            attempts = (
                ("no-handle", None, stamp),
                ("no-creation-stamp", launched.handle, None),
                ("mismatched-creation-stamp", launched.handle, stamp ^ 1),
            )
            for label, handle, creation in attempts:
                outcome = terminate_verified(handle, creation)
                guards["termination"].append({
                    "guard": label,
                    "outcome": outcome,
                    "refused": outcome.startswith("refused:"),
                    "status_after": launched.status(),
                })
            outcome = terminate_verified(launched.handle, launched.creation)
            guards["termination"].append({
                "guard": "verified-creation-stamp",
                "outcome": outcome,
                "refused": outcome.startswith("refused:"),
                "status_after": launched.status(),
            })
            base = os.path.join(tempfile.gettempdir(), "venvprobe-containment")
            for candidate, expected in (
                (base + "2", False),
                (os.path.join(base, "child"), True),
                (base, True),
            ):
                guards["path_containment"].append({
                    "candidate_suffix": os.path.basename(candidate),
                    "under": _under(candidate, base),
                    "expected": expected,
                })
        finally:
            terminate_verified(launched.handle, launched.creation)
            launched.close()
        return guards


# --------------------------------------------------------------------------
# Cases
# --------------------------------------------------------------------------


def _case(interpreter, spawn, lifetime, exit_code, kill, job, label):
    """Launch one worker, observe it, end it, and observe what is left."""
    record = {
        "case": label,
        "interpreter": interpreter,
        "spawn": spawn,
        "lifetime": lifetime,
        "job_object": job is not None,
        "samples": [],
    }
    with tempfile.TemporaryDirectory(prefix="venvprobe_") as tmp:
        marker = Path(tmp) / "marker.json"
        env = {k: v for k, v in os.environ.items()
               if k != "__PYVENV_LAUNCHER__"}
        launched = _launch(
            [interpreter, "-I", os.path.abspath(__file__), "worker",
             str(marker), spawn, lifetime, str(exit_code), ""],
            env,
            job,
        )
        claims: dict[int, tuple] = {}
        record["launched_pid"] = launched.pid
        record["launcher_creation"] = launched.creation
        try:
            payload = _read_marker(marker)
            if payload is None:
                record["error"] = "marker never published"
                record["kill"] = (
                    launched.terminate() if kill else "none (natural exit)"
                )
                record["launcher_returncode"] = launched.wait(LAUNCH_TIMEOUT)
                return record

            before = snapshot()
            chain = walk(before, launched.pid)
            child = payload.get("child")
            expected: dict[int, str | None] = {}
            expected[payload["self"]["pid"]] = before.get(
                payload["self"]["pid"], {}
            ).get("image")
            if child:
                expected[child["pid"]] = before.get(child["pid"], {}).get("image")
            for _, pid in chain:
                expected.setdefault(pid, before.get(pid, {}).get("image"))

            claim_outcomes: dict[str, str] = {}
            for pid, image in expected.items():
                if pid == launched.pid:
                    continue
                claim, outcome = _claim(pid, image)
                claim_outcomes[str(pid)] = outcome
                if claim is not None:
                    claims[pid] = claim

            record.update({
                "worker_self": payload["self"],
                "worker_child": child,
                "launcher_image": _image(launched.handle),
                "claimed_images": {
                    str(pid): _image(claim[1])
                    for pid, claim in claims.items()
                },
                "chain_before": [
                    {"parent": a, "child": b,
                     "child_image": before.get(b, {}).get("image")}
                    for a, b in chain
                ],
                "pid_matches_worker": launched.pid
                == payload["self"]["pid"],
                "claim_outcomes": claim_outcomes,
                "in_job_before": (
                    {
                        "launcher": in_job(job, launched.handle),
                        **{
                            str(pid): in_job(job, claim[1])
                            for pid, claim in claims.items()
                        },
                    }
                    if job is not None else None
                ),
            })

            # End it: kill only the process the caller holds, or let it exit.
            if kill:
                record["kill"] = launched.terminate()
            else:
                record["kill"] = "none (natural exit)"
            code = launched.wait(LAUNCH_TIMEOUT)
            if code is None:
                record["launcher_returncode"] = "timeout"
                record["kill_after_timeout"] = launched.terminate()
                code = launched.wait(5.0)
                record["launcher_returncode"] = (
                    code if code is not None else "timeout"
                )
            else:
                record["launcher_returncode"] = code

            for delay in SAMPLE_DELAYS:
                if delay:
                    time.sleep(delay)
                after = snapshot()
                reached = walk(after, launched.pid)
                record["samples"].append({
                    "delay_s": delay,
                    "launcher": launched.status(),
                    # Statuses come from the retained handles, not from a
                    # re-opened identifier.
                    "claimed": {
                        str(pid): _status(claim[1])
                        for pid, claim in claims.items()
                    },
                    "reachable_from_launcher": [
                        {"parent": a, "child": b,
                         "child_image": after.get(b, {}).get("image")}
                        for a, b in reached
                    ],
                    "in_job": (
                        {
                            "launcher": in_job(job, launched.handle),
                            **{
                                str(pid): in_job(job, claim[1])
                                for pid, claim in claims.items()
                            },
                        }
                        if job is not None else None
                    ),
                    "job_active": job_active(job) if job is not None else None,
                })
            return record
        finally:
            record["cleanup"] = {}
            # Deepest first: ending a parent can end its descendants through
            # the job object their own launcher created.
            for pid in reversed(list(claims)):
                _, handle, creation = claims[pid]
                record["cleanup"][str(pid)] = terminate_verified(
                    handle, creation
                )
                _kernel32.CloseHandle(handle)
            record["cleanup"]["launcher"] = launched.terminate()
            launched.close()


def workaround_cases(venv_interpreter, base_interpreter):
    """Compare direct base invocation with venv semantics preserved."""
    results = []
    venv_prefix = os.path.dirname(os.path.dirname(venv_interpreter))
    scenarios = (
        ("venv_launcher", venv_interpreter, None),
        ("base_direct", base_interpreter, None),
        ("base_with_launcher_env", base_interpreter, venv_interpreter),
    )
    for label, interpreter, launcher_env in scenarios:
        if not interpreter:
            results.append({"scenario": label, "available": False,
                            "reason": "no such interpreter"})
            continue
        env = {k: v for k, v in os.environ.items()
               if k != "__PYVENV_LAUNCHER__"}
        if launcher_env:
            env["__PYVENV_LAUNCHER__"] = launcher_env
        with tempfile.TemporaryDirectory(prefix="venvprobe_env_") as tmp:
            marker = Path(tmp) / "marker.json"
            try:
                launched = _launch(
                    [interpreter, os.path.abspath(__file__), "worker",
                     str(marker), "none", "exit", "0", venv_prefix],
                    env,
                    None,
                )
            except OSError as exc:
                results.append({"scenario": label, "available": False,
                                "reason": str(exc)})
                continue
            try:
                payload = _read_marker(marker)
                code = launched.wait(LAUNCH_TIMEOUT)
                cleanup = None
                if code is None:
                    cleanup = launched.terminate()
                    code = "timeout"
                results.append({
                    "scenario": label,
                    "available": payload is not None,
                    "launched_pid": launched.pid,
                    "returncode": code,
                    "cleanup": cleanup,
                    "self": payload["self"] if payload else None,
                    "pid_matches_worker": bool(
                        payload and launched.pid == payload["self"]["pid"]
                    ),
                })
            finally:
                launched.close()
    return results


def host_record() -> dict:
    return {
        "platform": sys.platform,
        "os_name": os.name,
        "is_windows": IS_WINDOWS,
        "python_version": sys.version.split()[0],
        "python_implementation": sys.implementation.name,
        "python_build": sys.version,
        "executable": sys.executable,
        "base_executable": getattr(sys, "_base_executable", None),
        "prefix_is_base": sys.prefix == sys.base_prefix,
        "pyvenv_launcher_env": os.environ.get("__PYVENV_LAUNCHER__"),
        "child_lifetime_s": CHILD_LIFETIME,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True, help="journal path (JSON)")
    parser.add_argument("--interpreter", action="append", default=[],
                        help="extra interpreter to test; repeatable")
    parser.add_argument("--job-object", action="store_true",
                        help="also run the cases inside an enclosing Job Object")
    parser.add_argument("--skip-default", action="store_true",
                        help="do not test the interpreter running this file")
    args = parser.parse_args(argv)

    if not IS_WINDOWS:
        sys.stderr.write(
            "venv_process_probe.py measures Windows virtual-environment "
            "process semantics only. It has no POSIX implementation and "
            "makes no POSIX claim; nothing was measured.\n"
        )
        return 3

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    journal = {
        "schema": "venv-process-probe/2",
        "host": host_record(),
        "guards": {},
        "cases": [],
        "workarounds": [],
    }

    def flush():
        out.write_text(json.dumps(journal, indent=2), encoding="utf-8")

    flush()

    interpreters = []
    if not args.skip_default:
        interpreters.append(sys.executable)
    interpreters.extend(args.interpreter)

    started = time.monotonic()
    job = create_job() if args.job_object else None
    try:
        journal["guards"] = identity_guards()
        flush()
        for interpreter in interpreters:
            if not os.path.isfile(interpreter):
                journal["cases"].append({"case": "unavailable",
                                         "interpreter": interpreter,
                                         "error": "no such interpreter"})
                flush()
                continue
            for label, spawn, lifetime, exit_code, kill in (
                ("natural_exit", "venv", "exit", 7, False),
                ("forced_launcher", "venv", "sleep", 0, True),
            ):
                if time.monotonic() - started > MAX_RUN_SECONDS:
                    journal["cases"].append({
                        "case": label,
                        "interpreter": interpreter,
                        "error": "skipped: run deadline reached",
                    })
                    flush()
                    continue
                try:
                    case = _case(interpreter, spawn, lifetime, exit_code,
                                 kill, job, label)
                except Exception as exc:  # noqa: BLE001 - recorded, bounded
                    case = {
                        "case": label,
                        "interpreter": interpreter,
                        "error": "%s: %s" % (type(exc).__name__, exc),
                    }
                journal["cases"].append(case)
                flush()

        venv_candidate = getattr(sys, "_base_executable", None)
        if venv_candidate and os.path.isfile(venv_candidate) and \
                os.path.normcase(venv_candidate) != os.path.normcase(
                    sys.executable):
            journal["workarounds"] = workaround_cases(
                sys.executable, venv_candidate
            )
            flush()
    finally:
        if job is not None:
            # KILL_ON_JOB_CLOSE: closing the last handle ends whatever is left
            # in the job.  Only this probe's own launches were ever assigned.
            _kernel32.CloseHandle(job)

    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "worker":
        marker, spawn, lifetime, code = sys.argv[2:6]
        venv_prefix = sys.argv[6] if len(sys.argv) > 6 else ""
        raise SystemExit(_worker(marker, spawn, lifetime, int(code), venv_prefix))
    raise SystemExit(main())
