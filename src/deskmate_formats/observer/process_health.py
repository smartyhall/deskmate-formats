"""Read-only local process identity checks. No subprocesses or control handles."""

from functools import cache
import os
from pathlib import Path
import sys

if sys.platform == "win32":
    import ctypes as ct
    from ctypes import wintypes as wt

    _kernel = ct.WinDLL("kernel32", use_last_error=True)
    _kernel.OpenProcess.argtypes = (wt.DWORD, wt.BOOL, wt.DWORD)
    _kernel.OpenProcess.restype = wt.HANDLE
    _kernel.CloseHandle.argtypes = (wt.HANDLE,)
    _kernel.GetProcessTimes.argtypes = (wt.HANDLE, *(ct.POINTER(wt.FILETIME),) * 4)
    _kernel.WaitForSingleObject.argtypes = (wt.HANDLE, wt.DWORD)
    _kernel.WaitForSingleObject.restype = wt.DWORD

    def _sample(pid):
        handle = _kernel.OpenProcess(0x1000 | 0x100000, False, pid)  # QUERY_LIMITED_INFORMATION | SYNCHRONIZE
        if not handle:
            return None, "not-found" if ct.get_last_error() == 87 else "unknown"
        try:
            creation, exit_time, kernel, user = (wt.FILETIME() for _ in range(4))
            if not _kernel.GetProcessTimes(handle, *(ct.byref(item) for item in (creation, exit_time, kernel, user))):
                return None, "unknown"
            wait = _kernel.WaitForSingleObject(handle, 0)
            status = {0: "stopped", 258: "alive"}.get(wait, "unknown")
            stamp = creation.dwHighDateTime << 32 | creation.dwLowDateTime
            return f"win-{stamp:x}", status
        finally:
            _kernel.CloseHandle(handle)

elif sys.platform == "linux":
    @cache
    def _boot_id():
        return Path("/proc/sys/kernel/random/boot_id").read_text(encoding="ascii").strip().replace("-", "")

    def _sample(pid):
        try:
            boot = _boot_id()
        except (OSError, ValueError):
            return None, "unknown"
        try:
            with Path(f"/proc/{pid}/stat").open("rb") as stream:
                data = stream.read(8192)
        except FileNotFoundError:
            return None, "not-found"
        except OSError:
            return None, "unknown"
        # The parenthesized command may contain spaces and parentheses.
        fields = data.rpartition(b") ")[2].split()
        if len(fields) < 20 or not fields[19].isdigit():
            return None, "unknown"
        return f"linux-{boot}-{fields[19].decode('ascii')}", "stopped" if fields[0] in (b"Z", b"X", b"x") else "alive"

else:
    def _sample(pid):
        return None, "unknown"


def process_claim(pid=None):
    """Return a claim for a live local PID, or None if it cannot be sampled."""
    pid = os.getpid() if pid is None else pid
    if type(pid) is not int or not 1 <= pid < 2**31:
        raise ValueError("invalid PID")
    identity, status = _sample(pid)
    return {"pid": pid, "identity": identity} if status == "alive" else None


def process_status(pid):
    """Public liveness probe: ``alive``, ``stopped``, ``not-found`` or ``unknown``."""
    return _sample(pid)[1]


def start_stamp(identity):
    """The creation stamp encoded in an identity, for PID-reuse checks.

    The units are platform-local (Linux clock ticks since boot, Windows
    ``FILETIME``), so stamps are comparable only within one platform, which is
    the only place they are used. ``None`` means the instance is unknown.

    The Linux stamp is a **creation tick**, not a global instance identifier:
    two processes created within the same clock tick carry the same stamp, so a
    stamp identifies an instance only together with the PID. That is sufficient
    for the reuse check, which always compares one PID against itself: a later
    holder of a recycled number is necessarily created later and so carries a
    strictly greater stamp.
    """
    if type(identity) is not str:
        return None
    prefix, _, value = identity.partition("-")
    if prefix == "win":
        try:
            return int(value, 16)
        except ValueError:
            return None
    if prefix == "linux":
        _, _, start = identity.rpartition("-")
        try:
            return int(start)
        except ValueError:
            return None
    return None


def identity_boot(identity):
    """The boot identity embedded in a Linux process identity, if any.

    Start times are relative to a boot, so an observation bound to one boot is
    meaningless on another. The identity string already carries that binding,
    which lets a recorded lease inherit the guard without a new field.
    """
    if type(identity) is not str:
        return None
    prefix, _, value = identity.partition("-")
    if prefix != "linux":
        return None
    boot, _, _ = value.rpartition("-")
    return boot or None


def process_health_identity(pid):
    """The identity of whatever currently holds ``pid``, or ``None``."""
    return _sample(pid)[0]


def verify_process(pid, expected_identity):
    identity, status = _sample(pid)
    if identity is not None and identity != expected_identity:
        return "identity-mismatch"
    return status


def exit_verdict(status, exit_status):
    """The exit verdict for a child whose own exit status this owner holds.

    :func:`verify_process` reports the state of the process *object at the
    sampling instant*: ``alive`` is ``WaitForSingleObject`` timing out, which is
    not the same fact as the process still running. Windows publishes a
    process's exit status when it terminates and signals the process object
    slightly later, so a fresh handle can time out for an instance that has
    already terminated. The child's owner holds the earlier and stronger fact:
    ``exit_status`` is ``Popen.returncode``, ``None`` until the child has
    terminated and then the status the kernel published for that exact
    instance.

    A published exit status therefore outranks an ``alive`` sample of the same
    instance. Nothing else is overridden: ``identity-mismatch``, ``unknown``,
    ``stopped`` and ``not-found`` still decide on their own, and ``None``
    leaves the sample as the only evidence.

    ``stopped`` from this rule means this exact child instance has terminated. It
    does not report the process object's signal state, prove that any descendant
    stopped, or release any lock, port or directory. It is available only through
    the owner's ``Popen`` handle (``AppServer.child_exit_status``), never as a
    verdict about an arbitrary process observed by ``(pid, identity)``.
    """
    if status == "alive" and exit_status is not None:
        return "stopped"
    return status
