"""Bounded host and per-process measurement for concurrency characterization.

The numbers here describe *this* host at one instant. They are observations, not
a scheduler: nothing in this module decides how many emulators may run, and
nothing derives a permanent limit from one sample. The conservative starting
concurrency limit is configuration (:data:`~deskmate_formats.lab.resources.
DEFAULT_MAX_CONCURRENT_INSTANCES`), and it is raised deliberately after a
campaign has measured what this laboratory actually does.

Two distinctions the report must keep:

paused, held and executing
    An 86Box started with ``--automation-hold`` is parked at 0 ms emulated. It has
    consumed almost no CPU and proves nothing about throughput, so a "running"
    instance count is not a capacity measurement. Only an instance that has been
    released from hold and is advancing emulated time contributes.
allocated versus available
    Total physical memory is not headroom, and committed page-file bytes are not
    residency. Both are reported separately so a report cannot read one as the
    other.
"""

import ctypes
import os
from pathlib import Path
import shutil
import sys
import time

GIB = 1024 ** 3


def _windows_memory():
    from ctypes import wintypes

    class MemoryStatus(ctypes.Structure):
        _fields_ = [("length", wintypes.DWORD), ("load", wintypes.DWORD),
                    ("total_physical", ctypes.c_ulonglong),
                    ("available_physical", ctypes.c_ulonglong),
                    ("total_commit", ctypes.c_ulonglong),
                    ("available_commit", ctypes.c_ulonglong),
                    ("total_virtual", ctypes.c_ulonglong),
                    ("available_virtual", ctypes.c_ulonglong),
                    ("available_extended", ctypes.c_ulonglong)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GlobalMemoryStatusEx.argtypes = (ctypes.POINTER(MemoryStatus),)
    kernel.GlobalMemoryStatusEx.restype = ctypes.c_bool
    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    if not kernel.GlobalMemoryStatusEx(ctypes.byref(status)):
        return {}
    return {"total_physical_bytes": status.total_physical,
            "available_physical_bytes": status.available_physical,
            "total_commit_bytes": status.total_commit,
            "available_commit_bytes": status.available_commit,
            "memory_load_percent": status.load}


def _posix_memory():
    try:
        fields = {}
        for line in Path("/proc/meminfo").read_text(encoding="ascii").splitlines():
            name, _, rest = line.partition(":")
            fields[name] = int(rest.split()[0]) * 1024
    except (OSError, ValueError, IndexError):
        return {}
    total = fields.get("MemTotal")
    available = fields.get("MemAvailable")
    if total is None:
        return {}
    return {"total_physical_bytes": total,
            "available_physical_bytes": available if available is not None else 0,
            "total_commit_bytes": fields.get("CommitLimit"),
            "available_commit_bytes": None,
            "memory_load_percent": (round(100 * (total - (available or 0)) / total, 1)
                                    if total else None)}


def host_snapshot(path=None):
    """CPU, memory and storage for this host at this instant."""
    memory = _windows_memory() if os.name == "nt" else _posix_memory()
    storage = {}
    target = Path(path) if path is not None else Path.cwd()
    try:
        usage = shutil.disk_usage(target)
        storage = {"path_role": "requested",
                   "total_bytes": usage.total, "free_bytes": usage.free,
                   "used_bytes": usage.used}
    except OSError:
        storage = {}
    return {
        "platform": sys.platform,
        "logical_cpus": os.cpu_count(),
        "sampled_at_monotonic": round(time.monotonic(), 3),
        "memory": memory,
        "storage": storage,
    }


def _windows_process(pid):
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("page_faults", wintypes.DWORD),
                    ("peak_working_set", ctypes.c_size_t), ("working_set", ctypes.c_size_t),
                    ("quota_peak_paged", ctypes.c_size_t), ("quota_paged", ctypes.c_size_t),
                    ("quota_peak_nonpaged", ctypes.c_size_t),
                    ("quota_nonpaged", ctypes.c_size_t),
                    ("pagefile", ctypes.c_size_t), ("pagefile_peak", ctypes.c_size_t)]

    class FileTime(ctypes.Structure):
        _fields_ = [("low", wintypes.DWORD), ("high", wintypes.DWORD)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    psapi.GetProcessMemoryInfo.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters),
                                           wintypes.DWORD)
    kernel.GetProcessTimes.argtypes = (wintypes.HANDLE, ctypes.POINTER(FileTime),
                                       ctypes.POINTER(FileTime), ctypes.POINTER(FileTime),
                                       ctypes.POINTER(FileTime))
    # PROCESS_QUERY_LIMITED_INFORMATION: enough for counters, and less than a
    # diagnosis needs to signal anything -- this module never signals.
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return None
    try:
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        working = pagefile = None
        if psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            working, pagefile = counters.working_set, counters.pagefile
        creation, exited, kernel_time, user_time = (FileTime() for _ in range(4))
        cpu = None
        if kernel.GetProcessTimes(handle, ctypes.byref(creation), ctypes.byref(exited),
                                  ctypes.byref(kernel_time), ctypes.byref(user_time)):
            ticks = ((kernel_time.high << 32) | kernel_time.low) + \
                    ((user_time.high << 32) | user_time.low)
            cpu = round(ticks / 1e7, 3)
        return {"pid": pid, "working_set_bytes": working, "pagefile_bytes": pagefile,
                "cpu_seconds": cpu}
    finally:
        kernel.CloseHandle(handle)


def _posix_process(pid):
    try:
        stat = Path(f"/proc/{pid}/stat").read_text(encoding="ascii")
    except OSError:
        return None
    fields = stat.rsplit(")", 1)[1].split()
    try:
        ticks = (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")
    except (IndexError, ValueError, OSError):
        ticks = None
    resident = None
    try:
        pages = int(Path(f"/proc/{pid}/statm").read_text(encoding="ascii").split()[1])
        resident = pages * os.sysconf("SC_PAGE_SIZE")
    except (OSError, ValueError, IndexError):
        pass
    return {"pid": pid, "working_set_bytes": resident, "pagefile_bytes": None,
            "cpu_seconds": None if ticks is None else round(ticks, 3)}


def process_usage(pids):
    """Read-only per-process counters. A PID that cannot be read is omitted."""
    sample = _windows_process if os.name == "nt" else _posix_process
    rows = []
    for pid in pids:
        if type(pid) is not int or not 0 < pid < 2 ** 31:
            continue
        try:
            row = sample(pid)
        except OSError:
            row = None
        if row is not None:
            rows.append(row)
    return rows


def comparable(rows):
    """Totals over the counter rows that are actually present."""
    working = [row["working_set_bytes"] for row in rows
               if row.get("working_set_bytes") is not None]
    cpu = [row["cpu_seconds"] for row in rows if row.get("cpu_seconds") is not None]
    return {"processes": len(rows),
            "working_set_bytes": sum(working) if working else None,
            "cpu_seconds": round(sum(cpu), 3) if cpu else None}


def delta(before, after):
    """Incremental CPU between two totals, or None if either is incomplete."""
    if before["cpu_seconds"] is None or after["cpu_seconds"] is None:
        return None
    if before["processes"] != after["processes"]:
        return None
    return round(after["cpu_seconds"] - before["cpu_seconds"], 3)
