#!/usr/bin/env python3
"""Standalone probe: Windows virtual-environment process semantics.

No third-party packages, no project imports, standard library only.  The file
is deliberately self-contained so it can be attached to an upstream issue and
run against any CPython installation.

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
* Every child self-expires after ``CHILD_LIFETIME`` seconds.
* A PID is only signalled after its creation stamp matches the stamp observed
  while the process was known to be ours; a mismatch leaves it alone.
* Nothing outside the tracked set is enumerated destructively or signalled.
* The whole run is bounded and writes its journal incrementally.

Usage
-----
    python venv_process_probe.py --out results.json
    python venv_process_probe.py --out results.json --interpreter C:\\venv\\Scripts\\python.exe
    python venv_process_probe.py --out results.json --job-object

Exit status is 0 when every case completed, 2 when an environment is unusable.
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
    if not path or not prefix:
        return False
    try:
        return os.path.normcase(os.path.abspath(path)).startswith(
            os.path.normcase(os.path.abspath(prefix))
        )
    except (OSError, ValueError):
        return False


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
    _kernel32.Process32FirstW.argtypes = (_wt.HANDLE, _ct.POINTER(_PROCESSENTRY32W))
    _kernel32.Process32FirstW.restype = _wt.BOOL
    _kernel32.Process32NextW.argtypes = (_wt.HANDLE, _ct.POINTER(_PROCESSENTRY32W))
    _kernel32.Process32NextW.restype = _wt.BOOL
    _kernel32.OpenProcess.argtypes = (_wt.DWORD, _wt.BOOL, _wt.DWORD)
    _kernel32.OpenProcess.restype = _wt.HANDLE
    _kernel32.CloseHandle.argtypes = (_wt.HANDLE,)
    _kernel32.CloseHandle.restype = _wt.BOOL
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


def _open(pid: int, access: int = _PROCESS_QUERY_LIMITED_INFORMATION | _SYNCHRONIZE):
    return _kernel32.OpenProcess(access, False, pid)


def _creation_stamp(handle) -> int | None:
    created, exited, kernel, user = (_wt.FILETIME() for _ in range(4))
    if not _kernel32.GetProcessTimes(
        handle, _ct.byref(created), _ct.byref(exited), _ct.byref(kernel),
        _ct.byref(user),
    ):
        return None
    return (created.dwHighDateTime << 32) | created.dwLowDateTime


def _status(handle) -> str:
    code = _wt.DWORD(0)
    if not _kernel32.GetExitCodeProcess(handle, _ct.byref(code)):
        return "unreadable"
    return "alive" if code.value == STILL_ACTIVE else "exit:%d" % code.value


def _image(handle) -> str | None:
    buffer = _ct.create_unicode_buffer(32768)
    size = _wt.DWORD(len(buffer))
    if not _kernel32.QueryFullProcessImageNameW(handle, 0, buffer,
                                                _ct.byref(size)):
        return None
    return buffer.value



def snapshot():
    """Return ``pid -> {ppid, image}`` from the operating system."""
    if IS_WINDOWS:
        return _snapshot_windows()
    return _snapshot_posix()


def _snapshot_windows() -> dict[int, dict]:
    snap = _kernel32.CreateToolhelp32Snapshot(_TH32CS_SNAPPROCESS, 0)
    if not snap or snap == _INVALID_HANDLE_VALUE:
        raise OSError(_ct.get_last_error(), "CreateToolhelp32Snapshot failed")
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


def _snapshot_posix() -> dict[int, dict]:
    entries: dict[int, dict] = {}
    proc = Path("/proc")
    if not proc.is_dir():
        return entries
    for path in proc.iterdir():
        if not path.name.isdigit():
            continue
        try:
            fields = (path / "stat").read_text().rsplit(") ", 1)[1].split()
            name = (path / "comm").read_text().strip()
        except (OSError, IndexError):
            continue
        entries[int(path.name)] = {"ppid": int(fields[1]), "image": name}
    return entries


def identity(pid: int) -> dict:
    """Return liveness plus a creation stamp for ``pid``, or an error string."""
    if IS_WINDOWS:
        handle = _open(pid)
        if not handle:
            return {"pid": pid, "status": "not-found",
                    "error": _ct.get_last_error()}
        try:
            return {
                "pid": pid,
                "status": _status(handle),
                "creation": _creation_stamp(handle),
                "image": _image(handle),
            }
        finally:
            _kernel32.CloseHandle(handle)
    try:
        fields = Path("/proc/%d/stat" % pid).read_text().rsplit(") ", 1)[1].split()
        return {"pid": pid, "status": "alive", "creation": int(fields[19])}
    except OSError:
        return {"pid": pid, "status": "not-found", "creation": None}


def terminate_verified(pid: int, creation: int | None) -> str:
    """Terminate ``pid`` only if it is still the same process we observed."""
    if IS_WINDOWS:
        handle = _open(pid, _PROCESS_QUERY_LIMITED_INFORMATION
                       | _PROCESS_TERMINATE | _SYNCHRONIZE)
        if not handle:
            return "already-gone"
        try:
            if creation is not None and _creation_stamp(handle) != creation:
                return "identity-mismatch"
            if _kernel32.WaitForSingleObject(handle, 0) == 0:
                return "already-gone"
            if not _kernel32.TerminateProcess(handle, 1):
                return "terminate-failed:%d" % _ct.get_last_error()
            _kernel32.WaitForSingleObject(handle, 5000)
            return "terminated"
        finally:
            _kernel32.CloseHandle(handle)
    try:
        fields = Path("/proc/%d/stat" % pid).read_text().rsplit(") ", 1)[1].split()
        if creation is not None and int(fields[19]) != creation:
            return "identity-mismatch"
        os.kill(pid, 9)
        return "terminated"
    except OSError:
        return "already-gone"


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


# --------------------------------------------------------------------------
# Job object support
# --------------------------------------------------------------------------


def create_job():
    job = _kernel32.CreateJobObjectW(None, None)
    if not job:
        raise OSError(_ct.get_last_error(), "CreateJobObjectW failed")
    info = _JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
    info.BasicLimitInformation.LimitFlags = 0x2000  # KILL_ON_JOB_CLOSE
    if not _kernel32.SetInformationJobObject(job, 9, _ct.byref(info),
                                             _ct.sizeof(info)):
        raise OSError(_ct.get_last_error(), "SetInformationJobObject failed")
    return job


def assign_job(job, pid: int) -> str:
    handle = _open(pid, _PROCESS_SET_QUOTA | _PROCESS_TERMINATE)
    if not handle:
        return "open-failed:%d" % _ct.get_last_error()
    try:
        if not _kernel32.AssignProcessToJobObject(job, handle):
            return "assign-failed:%d" % _ct.get_last_error()
        return "assigned"
    finally:
        _kernel32.CloseHandle(handle)


def job_active(job) -> int | None:
    info = _JOBOBJECT_BASIC_ACCOUNTING_INFORMATION()
    written = _wt.DWORD(0)
    if not _kernel32.QueryInformationJobObject(job, 1, _ct.byref(info),
                                               _ct.sizeof(info),
                                               _ct.byref(written)):
        return None
    return int(info.ActiveProcesses)


def in_job(job, pid: int) -> bool | None:
    handle = _open(pid)
    if not handle:
        return None
    try:
        flag = _wt.BOOL(0)
        if not _kernel32.IsProcessInJob(handle, job, _ct.byref(flag)):
            return None
        return bool(flag.value)
    finally:
        _kernel32.CloseHandle(handle)


# --------------------------------------------------------------------------
# Cases
# --------------------------------------------------------------------------


def _case(interpreter, spawn, lifetime, exit_code, kill, job, label):
    """Launch one worker, observe it, end it, and observe what is left."""
    with tempfile.TemporaryDirectory(prefix="venvprobe_") as tmp:
        marker = Path(tmp) / "marker.json"
        env = {k: v for k, v in os.environ.items()
               if k != "__PYVENV_LAUNCHER__"}
        process = subprocess.Popen(
            [interpreter, "-I", os.path.abspath(__file__), "worker",
             str(marker), spawn, lifetime, str(exit_code), ""],
            env=env, stdin=subprocess.DEVNULL,
        )
        tracked: dict[int, int | None] = {}
        initial: dict[int, dict] = {}
        held: dict[int, object] = {}
        first = identity(process.pid)
        tracked[process.pid] = first.get("creation")
        initial[process.pid] = first
        if job is not None:
            assignment = assign_job(job, process.pid)
        else:
            assignment = None
        try:
            payload = _read_marker(marker)
            if payload is None:
                return {"case": label, "error": "marker never published",
                        "interpreter": interpreter}
            before = snapshot()
            chain = walk(before, process.pid)
            child = payload.get("child")
            discovered = ([payload["self"]["pid"]] + ([child["pid"]] if child else [])
                          + [p for _, p in chain])
            for pid in discovered:
                info = identity(pid)
                initial.setdefault(pid, info)
                tracked.setdefault(pid, info.get("creation"))

            # Hold a handle on every tracked member so that its exit code
            # survives the exit.  A PID that has exited and lost its last
            # handle can no longer be opened, which would reduce the record to
            # "not-found" exactly where the post-mortem detail matters.
            if IS_WINDOWS:
                for pid, creation in tracked.items():
                    handle = _open(pid)
                    if handle and (creation is None
                                   or _creation_stamp(handle) == creation):
                        held[pid] = handle

            record = {
                "case": label,
                "interpreter": interpreter,
                "spawn": spawn,
                "lifetime": lifetime,
                "job_object": assignment,
                "launched_pid": process.pid,
                "worker_self": payload["self"],
                "worker_child": child,
                "tracked_initial": {str(pid): info
                                    for pid, info in initial.items()},
                "pid_matches_worker": process.pid == payload["self"]["pid"],
                "chain_before": [
                    {"parent": a, "child": b,
                     "child_image": before.get(b, {}).get("image")}
                    for a, b in chain
                ],
                "in_job_before": (
                    {str(pid): in_job(job, pid) for pid in tracked}
                    if job is not None else None
                ),
                "samples": [],
            }

            # End it: kill only the process the caller holds, or let it exit.
            if kill:
                killed = terminate_verified(process.pid, tracked[process.pid])
                record["kill"] = killed
            else:
                record["kill"] = "none (natural exit)"
            try:
                record["launcher_returncode"] = process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                record["launcher_returncode"] = "timeout"
                terminate_verified(process.pid, tracked[process.pid])

            for delay in SAMPLE_DELAYS:
                if delay:
                    time.sleep(delay)
                after = snapshot()
                reached = walk(after, process.pid)
                record["samples"].append({
                    "delay_s": delay,
                    "tracked": {str(pid): identity(pid) for pid in tracked},
                    "held_status": {str(pid): _status(handle)
                                    for pid, handle in held.items()},
                    "reachable_from_launcher": [
                        {"parent": a, "child": b,
                         "child_image": after.get(b, {}).get("image")}
                        for a, b in reached
                    ],
                    "in_job": (
                        {str(pid): in_job(job, pid) for pid in tracked}
                        if job is not None else None
                    ),
                    "job_active": job_active(job) if job is not None else None,
                })
            return record
        finally:
            for pid, creation in reversed(list(tracked.items())):
                terminate_verified(pid, creation)
            for handle in held.values():
                _kernel32.CloseHandle(handle)


def workaround_cases(venv_interpreter, base_interpreter):
    """Compare direct base invocation with venv semantics preserved."""
    results = []
    venv_prefix = os.path.dirname(os.path.dirname(venv_interpreter))
    scenarios = [
        ("venv_launcher", venv_interpreter, None),
        ("base_direct", base_interpreter, None),
        ("base_with_launcher_env", base_interpreter, venv_interpreter),
    ]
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
            process = subprocess.Popen(
                [interpreter, os.path.abspath(__file__), "worker",
                 str(marker), "none", "exit", "0", venv_prefix],
                env=env, stdin=subprocess.DEVNULL,
            )
            payload = _read_marker(marker)
            try:
                code = process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                terminate_verified(process.pid, identity(process.pid).get("creation"))
                code = "timeout"
            results.append({
                "scenario": label,
                "available": payload is not None,
                "launched_pid": process.pid,
                "returncode": code,
                "self": payload["self"] if payload else None,
                "pid_matches_worker": bool(
                    payload and process.pid == payload["self"]["pid"]
                ),
            })
    return results


def host_record() -> dict:
    return {
        "platform": sys.platform,
        "os_name": os.name,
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

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    journal = {"host": host_record(), "cases": [], "workarounds": []}

    def flush():
        out.write_text(json.dumps(journal, indent=2), encoding="utf-8")

    flush()

    interpreters = []
    if not args.skip_default:
        interpreters.append(sys.executable)
    interpreters.extend(args.interpreter)

    job = create_job() if args.job_object else None
    try:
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
                journal["cases"].append(
                    _case(interpreter, spawn, lifetime, exit_code, kill,
                          job, label)
                )
                flush()

        venv_candidate = getattr(sys, "_base_executable", None)
        if venv_candidate and os.path.isfile(venv_candidate) and \
                os.path.normcase(venv_candidate) != os.path.normcase(sys.executable):
            journal["workarounds"] = workaround_cases(
                sys.executable, venv_candidate
            )
            flush()
    finally:
        if job is not None and IS_WINDOWS:
            _kernel32.CloseHandle(job)

    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "worker":
        marker, spawn, lifetime, code = sys.argv[2:6]
        venv_prefix = sys.argv[6] if len(sys.argv) > 6 else ""
        raise SystemExit(_worker(marker, spawn, lifetime, int(code), venv_prefix))
    raise SystemExit(main())
