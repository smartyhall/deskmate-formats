"""Bounded instrumentation of the Supervisor's Windows child-exit observation.

The production path this exercises is exactly:

1. ``AppServer`` creates one child with ``subprocess.Popen`` and records
   ``process_claim(child.pid)`` as ``(pid, identity)``.
2. ``AppServer.close`` closes stdin, waits at most half a second, and otherwise
   signals the child and waits again.
3. ``driver.run`` calls ``verify_process(pid, identity)`` and requires
   ``stopped`` or ``not-found``.

Every experiment here starts only synthetic children built from
``sys.executable``, opens read-only handles, and touches no project state, no
emulator and no other campaign's files. Nothing raises a deadline or changes an
assertion. The ``load`` phase (CPU contention) is refused unless the integrated
laboratory registry proves a live exclusive-host lease on this machine, held by
the authenticated campaign and controller that name it; a nonempty
``--reservation`` string proves nothing. It also starts its workers one at a time
and reaps every worker already started if a later spawn fails, because it must
not be run while another campaign holds laboratory resources.

Usage, from a checkout with ``PYTHONPATH=src``::

    python tools/experimental/windows_child_exit_observation.py live
    python tools/experimental/windows_child_exit_observation.py exited
    python tools/experimental/windows_child_exit_observation.py stamps --count 200
    python tools/experimental/windows_child_exit_observation.py reuse --count 500
    python tools/experimental/windows_child_exit_observation.py kill-window --repeats 30
    python tools/experimental/windows_child_exit_observation.py driver --repeats 3
    python tools/experimental/windows_child_exit_observation.py load --workers 4 \
        --repeats 5 --reservation res-0123456789ab --campaign <campaign> \
        --controller ctl-0123456789ab --token-file <controller-token-file>

Every mode prints one JSON object on stdout. The ``load`` mode is deliberately
separate so a source-only qualification cannot be mistaken for a loaded one.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep

if sys.platform != "win32":  # pragma: no cover - the harness is Windows-specific
    raise SystemExit("this harness measures the Windows child-exit observation")

import ctypes as ct
from ctypes import wintypes as wt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from child_exit_load_gate import (start_workers, stop_workers,  # noqa: E402
                                  verify_exclusive_host_lease)
from deskmate_formats.lab import resources as lab_resources  # noqa: E402
from deskmate_formats.observer import process_health  # noqa: E402

_SYNCHRONIZE = 0x00100000
_QUERY_LIMITED_INFORMATION = 0x1000
_STILL_ACTIVE = 259
_WAIT_OBJECT_0 = 0
_WAIT_TIMEOUT = 258
_ERROR_INVALID_PARAMETER = 87

_kernel = ct.WinDLL("kernel32", use_last_error=True)
_kernel.OpenProcess.argtypes = (wt.DWORD, wt.BOOL, wt.DWORD)
_kernel.OpenProcess.restype = wt.HANDLE
_kernel.CloseHandle.argtypes = (wt.HANDLE,)
_kernel.CloseHandle.restype = wt.BOOL
_kernel.GetProcessTimes.argtypes = (wt.HANDLE, *(ct.POINTER(wt.FILETIME),) * 4)
_kernel.GetProcessTimes.restype = wt.BOOL
_kernel.WaitForSingleObject.argtypes = (wt.HANDLE, wt.DWORD)
_kernel.WaitForSingleObject.restype = wt.DWORD
_kernel.GetExitCodeProcess.argtypes = (wt.HANDLE, ct.POINTER(wt.DWORD))
_kernel.GetExitCodeProcess.restype = wt.BOOL
_kernel.GetProcessId.argtypes = (wt.HANDLE,)
_kernel.GetProcessId.restype = wt.DWORD


def _filetime(value):
    return value.dwHighDateTime << 32 | value.dwLowDateTime


def sample(pid):
    """One raw ``verify_process`` sample, with every API outcome retained."""
    record = {"pid": pid}
    handle = _kernel.OpenProcess(_SYNCHRONIZE | _QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        record.update(open="failed", error=ct.get_last_error())
        return record
    try:
        creation, exit_time, kernel, user = (wt.FILETIME() for _ in range(4))
        times_ok = bool(_kernel.GetProcessTimes(
            handle, *(ct.byref(item) for item in (creation, exit_time, kernel, user))))
        wait = _kernel.WaitForSingleObject(handle, 0)
        code = wt.DWORD()
        code_ok = bool(_kernel.GetExitCodeProcess(handle, ct.byref(code)))
        record.update(
            open="ok",
            # A handle opened on a number should name that number; a different
            # value would mean the number changed between the call and the read.
            handle_pid=int(_kernel.GetProcessId(handle)),
            times_ok=times_ok,
            creation=_filetime(creation) if times_ok else None,
            exit_time=_filetime(exit_time) if times_ok else None,
            wait=int(wait),
            exit_code=int(code.value) if code_ok else None,
            identity=(f"win-{_filetime(creation):x}" if times_ok else None),
        )
    finally:
        _kernel.CloseHandle(handle)
    record["status"] = {_WAIT_OBJECT_0: "stopped", _WAIT_TIMEOUT: "alive"}.get(
        record["wait"], "unknown")
    return record


def held(process):
    """The parent's own observation of the child it created and waited for."""
    handle = getattr(process, "_handle", None)
    record = {"returncode": process.returncode, "handle": int(handle) if handle else None}
    if handle:
        try:
            record["wait"] = int(_kernel.WaitForSingleObject(handle, 0))
        except (OSError, ValueError):
            record["wait"] = None
        code = wt.DWORD()
        try:
            record["exit_code"] = (int(code.value) if _kernel.GetExitCodeProcess(
                handle, ct.byref(code)) else None)
        except (OSError, ValueError):
            record["exit_code"] = None
    return record


def spawn(code, *, delay=0.0):
    return subprocess.Popen(
        [sys.executable, "-I", "-c", f"import time; time.sleep({delay}); {code}"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def claim(process):
    """The production claim, exactly as AppServer records it at spawn."""
    value = process_health.process_claim(process.pid)
    return value or {"pid": process.pid, "identity": None}


def verdict(pid, identity):
    return process_health.verify_process(pid, identity)


def stop(process):
    if process.poll() is None:
        process.kill()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass


def case_live(repeats):
    """A genuinely running child is the positive control for ``alive``."""
    rows = []
    for _ in range(repeats):
        process = spawn("pass", delay=30)
        try:
            observed = claim(process)
            rows.append({"claim": observed, "sample": sample(process.pid),
                         "held": held(process),
                         "verdict": verdict(observed["pid"], observed["identity"])})
        finally:
            stop(process)
        rows[-1]["sample_after_stop"] = sample(rows[-1]["claim"]["pid"])
        rows[-1]["verdict_after_stop"] = verdict(rows[-1]["claim"]["pid"],
                                                 rows[-1]["claim"]["identity"])
    return {"repeats": repeats, "rows": rows}


def case_exited(repeats):
    """An exited child, observed with the parent's handle open and closed."""
    rows = []
    for _ in range(repeats):
        process = spawn("pass")
        observed = claim(process)
        process.wait(timeout=10)
        with_handle = sample(observed["pid"])
        open_verdict = verdict(observed["pid"], observed["identity"])
        parent = held(process)
        handle = getattr(process, "_handle", None)
        closed = None
        if handle:
            handle.Close()  # Only this harness's own handle; the child is reaped.
            closed = sample(observed["pid"])
        rows.append({"claim": observed, "held": parent,
                     "fresh_handle_parent_open": with_handle, "verdict_parent_open": open_verdict,
                     "fresh_handle_parent_closed": closed,
                     "verdict_parent_closed": (verdict(observed["pid"], observed["identity"])
                                               if closed is not None else None)})
    return {"repeats": repeats, "rows": rows}


def case_stamps(count):
    """Creation-stamp granularity: do distinct processes ever share a stamp?"""
    rows = []
    for _ in range(count):
        process = spawn("pass")
        observed = claim(process)
        process.wait(timeout=10)
        rows.append(observed)
    stamps = {}
    for row in rows:
        stamps.setdefault(row["identity"], []).append(row["pid"])
    shared = {key: value for key, value in stamps.items() if len({*value}) > 1}
    return {"count": count, "distinct_pids": len({row["pid"] for row in rows}),
            "distinct_stamps": len(stamps), "shared_stamps": shared,
            "claims": rows}


def case_reuse(count):
    """Observe PID reuse and the verdict a stale claim receives."""
    seen = {}
    rows = []
    for _ in range(count):
        process = spawn("pass")
        observed = claim(process)
        previous = seen.get(observed["pid"])
        stale = None
        if previous is not None and previous != observed["identity"]:
            # The recycled number is held by a live process, so this is the
            # verdict the old claim receives against a running stranger.
            stale = verdict(observed["pid"], previous)
        process.wait(timeout=10)
        if previous is not None and previous != observed["identity"]:
            rows.append({"pid": observed["pid"], "old_identity": previous,
                         "new_identity": observed["identity"],
                         "stale_verdict_while_new_holder_alive": stale,
                         "same_stamp": previous == observed["identity"]})
        seen[observed["pid"]] = observed["identity"]
    return {"count": count, "reused_pids": len(rows), "rows": rows}


def case_kill_window(repeats):
    """Force the termination path and sample the child while it terminates.

    ``Popen`` sets ``returncode`` from ``GetExitCodeProcess`` after either a
    signalled wait or a refused ``TerminateProcess``. If an exit status can be
    published before the process object is signalled, a fresh-handle
    ``WaitForSingleObject`` would still time out and ``verify_process`` would
    answer ``alive`` for a process that has already exited. This measures
    whether that state exists on this host and how long it lasts.
    """
    rows = []
    for index in range(repeats):
        process = spawn("pass", delay=30)
        observed = claim(process)
        started = monotonic()
        process.kill()  # TerminateProcess; the object may not be signalled yet.
        tail = []
        deadline = monotonic() + 0.2
        while monotonic() < deadline:
            parent = held(process)
            fresh = sample(observed["pid"])
            tail.append({"t_ms": round((monotonic() - started) * 1000, 3),
                         "parent_wait": parent["wait"], "parent_exit_code": parent["exit_code"],
                         "returncode": parent["returncode"],
                         "fresh_wait": fresh.get("wait"), "fresh_exit_code": fresh.get("exit_code"),
                         "fresh_creation": fresh.get("creation"),
                         "claim_creation": observed["identity"] and int(observed["identity"][4:], 16)})
            if fresh.get("open") == "failed" or len(tail) >= 400:
                break
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        final = sample(observed["pid"])
        # The production question: does any sample say alive while an exit
        # status already exists for this same creation stamp? ``returncode`` is
        # not used here because this harness never waits during the loop; the
        # parent handle's own exit code is the same value Popen would publish.
        anomalies = [row for row in tail
                     if row["fresh_wait"] == _WAIT_TIMEOUT
                     and row["fresh_exit_code"] not in (None, _STILL_ACTIVE)
                     and row["fresh_creation"] == row["claim_creation"]]
        rows.append({"iteration": index, "claim": observed, "samples": len(tail),
                     "anomalies": anomalies,
                     "anomaly_span_ms": (round(anomalies[-1]["t_ms"] - anomalies[0]["t_ms"], 3)
                                         if anomalies else None),
                     "final": final, "verdict": verdict(observed["pid"], observed["identity"])})
    return {"repeats": repeats, "rows": rows,
            "iterations_with_anomaly": sum(1 for row in rows if row["anomalies"])}


def case_natural_exit(repeats):
    """Reproduce the hosted trace: a child's own exit status, then ``kill()``.

    The child exits with status 0. The loop watches for the state Windows
    publishes first: an exit status that is no longer ``STILL_ACTIVE`` while the
    process object is still not signalled. ``Popen.kill`` is then called exactly
    as ``AppServer.close`` calls it. If ``TerminateProcess`` is refused for an
    instance that has already published its status, CPython adopts that status
    (``0`` here) and returns without waiting, which is the hosted sequence.
    """
    rows = []
    for index in range(repeats):
        process = spawn("pass", delay=random.uniform(0.005, 0.05))
        observed = claim(process)
        entered = None
        deadline = monotonic() + 5
        while monotonic() < deadline:
            fresh = sample(observed["pid"])
            if (fresh.get("wait") == _WAIT_TIMEOUT
                    and fresh.get("exit_code") not in (None, _STILL_ACTIVE)):
                entered = fresh
                break
            if fresh.get("open") == "failed":
                break
        killed_from = None
        if entered is not None:
            process.kill()
            try:
                # ``AppServer.close`` waits again after the kill. That call is
                # what returns immediately when the refused ``TerminateProcess``
                # already adopted the child's own exit status, so it belongs in
                # the reproduction rather than in the driver only.
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
            killed_from = held(process)
        after = sample(observed["pid"])
        sampled = verdict(observed["pid"], observed["identity"])
        rows.append({"iteration": index,
                     "window_state": entered,
                     "held_after_kill": killed_from,
                     "sample_after_kill": after,
                     "verdict": sampled,
                     "verdict_after_rule": process_health.exit_verdict(
                         sampled, (killed_from or {}).get("returncode")),
                     "hosted_signature": bool(killed_from
                                              and killed_from.get("returncode") == 0
                                              and after.get("wait") == _WAIT_TIMEOUT)})
        stop(process)
    return {"repeats": repeats, "rows": rows,
            "entered_window": sum(1 for row in rows if row["window_state"]),
            "hosted_signature": sum(1 for row in rows if row["hosted_signature"])}


def case_boundary(repeats):
    """Land ``wait(0.5)``/``kill()`` on a child's own exit, as close() does.

    The exit delay is drawn around the driver's half-second wait so that
    ``kill()`` meets a child that has just published its own status. That is
    the exact sequence the hosted ``delayed-ack`` failure recorded:
    ``close()`` returns, ``Popen.returncode`` is ``0``, and the fresh-handle
    observation is asked immediately afterwards.
    """
    rows = []
    random.seed(20261202)
    for index in range(repeats):
        delay = 0.5 + random.uniform(-0.02, 0.02)
        process = spawn("pass", delay=max(0.0, delay))
        observed = claim(process)
        try:
            process.wait(timeout=0.5)
        except subprocess.TimeoutExpired:
            process.kill()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
        parent = held(process)
        fresh = sample(observed["pid"])
        rows.append({"iteration": index, "requested_delay": delay, "held": parent,
                     "fresh": fresh,
                     "verdict": verdict(observed["pid"], observed["identity"])})
        stop(process)
    return {"repeats": repeats, "rows": rows,
            "anomalies": [row for row in rows
                          if row["held"]["returncode"] is not None
                          and row["fresh"].get("wait") == _WAIT_TIMEOUT]}


def case_driver(repeats, mode):
    """The real ``prepare``/``run`` path with every sample retained."""
    from deskmate_formats.supervisor import driver

    samples = []
    original = process_health._sample

    def instrumented(pid):
        identity, status = original(pid)
        samples.append({"pid": pid, "identity": identity, "status": status})
        return identity, status

    rows = []
    try:
        process_health._sample = instrumented
        for _ in range(repeats):
            with TemporaryDirectory() as directory:
                samples.clear()
                token = driver.prepare(Path(directory) / "run", mode=mode, timeout=5, deadline=5)
                started = monotonic()
                result = driver.run(Path(directory) / "run", authorization=token)
                rows.append({"mode": mode, "elapsed": monotonic() - started,
                             "state": result.get("state"), "reason": result.get("reason"),
                             "child_status": result.get("child_status"),
                             "error_type": result.get("error_type"),
                             "samples": list(samples)})
    finally:
        process_health._sample = original
    return {"repeats": repeats, "mode": mode, "rows": rows,
            "alive_rows": sum(1 for row in rows if row["child_status"] == "alive")}


def _burner():
    """One CPU-burning child, created only after the lease has been proved."""
    return subprocess.Popen(
        [sys.executable, "-I", "-c", "while True: pass"],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def _controller_token(path):
    """The token from the controller's private file; never printed or returned raw."""
    if path is None:
        raise SystemExit("load mode requires --token-file naming the controller token file")
    try:
        token = Path(path).read_text(encoding="utf-8").strip()
    except OSError:
        raise SystemExit("load mode: the controller token file is unreadable") from None
    if len(token) < 32:
        raise SystemExit("load mode: the controller token file does not contain a token")
    return token


def case_load(workers, repeats, reservation, *, registry=None, campaign=None,
              controller=None, token_file=None):
    """The deferred contention phase, gated on a proved exclusive-host lease.

    The registry is opened read-only for the admission decision only, so the
    writer lock is not held while workers run. Admission precedes the first
    spawn: a refusal leaves the host exactly as it was found.
    """
    if not reservation:
        raise SystemExit("load mode requires --reservation naming the registry's "
                         "exclusive-host reservation")
    if not (campaign and controller):
        raise SystemExit("load mode requires --campaign and --controller")
    token = _controller_token(token_file)
    try:
        with lab_resources.open_registry(registry) as opened:
            lease = verify_exclusive_host_lease(
                opened, reservation, campaign=campaign, controller=controller, token=token)
    except FileNotFoundError:
        # Never echo the registry's private locator in a refusal.
        raise SystemExit("load mode refused: the laboratory registry is not present") from None
    except (lab_resources.ResourceError, OSError) as error:
        raise SystemExit(f"load mode refused: {error}") from None
    burners = start_workers(workers, _burner)
    try:
        observed = case_driver(repeats, "delayed-ack")
        observed["workers"] = workers
        observed["lease"] = lease
        return observed
    finally:
        stop_workers(burners)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mode", choices=("live", "exited", "stamps", "reuse", "kill-window",
                                         "natural-exit", "boundary", "driver", "load"))
    parser.add_argument("--count", type=int, default=200)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--reservation", default=None)
    parser.add_argument("--registry", type=Path, default=None,
                        help="private registry directory (default: $DESKMATE_LAB_REGISTRY)")
    parser.add_argument("--campaign", default=None)
    parser.add_argument("--controller", default=None)
    parser.add_argument("--token-file", type=Path, default=None)
    parser.add_argument("--output", default=None)
    args = parser.parse_args(argv)
    if args.mode == "live":
        result = case_live(max(1, args.repeats))
    elif args.mode == "exited":
        result = case_exited(max(1, args.repeats))
    elif args.mode == "stamps":
        result = case_stamps(max(1, args.count))
    elif args.mode == "reuse":
        result = case_reuse(max(1, args.count))
    elif args.mode == "kill-window":
        result = case_kill_window(max(1, args.repeats))
    elif args.mode == "natural-exit":
        result = case_natural_exit(max(1, args.repeats))
    elif args.mode == "boundary":
        result = case_boundary(max(1, args.repeats))
    elif args.mode == "driver":
        result = case_driver(max(1, args.repeats), "delayed-ack")
    else:
        result = case_load(max(1, args.workers), max(1, args.repeats), args.reservation,
                           registry=args.registry, campaign=args.campaign,
                           controller=args.controller, token_file=args.token_file)
    text = json.dumps({"python": sys.version, "mode": args.mode, "result": result},
                      indent=2, sort_keys=True, default=str)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
