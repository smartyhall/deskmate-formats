"""Launching and stopping an emulator instance that already owns its resources.

The qualified launcher in ``tools/86box_launch.py`` remains the one implementation
of "start 86Box visibly, held at 0 ms, and hand control to the automation socket".
This module adds the ownership step around it:

1. prove the reservation belongs to this controller and that every resource of the
   instance is still leased to it;
2. probe the port, treating the answer as advisory;
3. invoke the launcher, which re-reads the registry itself and refuses to start
   into a machine directory it does not see leased to that reservation;
4. record the emulator's PID, creation stamp and session on the instance.

Stopping is the reverse: the instance's own token and port, its own process
identity, and a bounded wait for that identity to disappear. Nothing here signals
a PID it did not record, and nothing here can reach another campaign's instance.

Visible windows stay the default. All guest input and observation continues over
the authenticated native automation socket; no host keyboard or mouse injection,
foreground-window switching, or window-focus dependency is introduced.
"""

import json
import os
from pathlib import Path
import subprocess
import sys
import time

from deskmate_formats.observer.process_health import process_health_identity, verify_process

from ..supervisor.process_tree import OWNER_GONE, tree_claim
from . import resources

ROOT = Path(__file__).resolve().parents[3]
LAUNCHER = ROOT / "tools" / "86box_launch.py"
DEFAULT_EXECUTABLE = Path("C:/DeskMateLab/builds/86box-automation/src/86Box.exe")
DEFAULT_RUNTIME = Path("C:/msys64/ucrt64/bin")
MODES = ("visible", "headless", "background")
SHUTDOWN_TIMEOUT_SECONDS = 30.0


class LaunchError(RuntimeError):
    """The instance could not be started or stopped as requested."""


def _owned(registry, reservation, controller):
    """Every resource of the reservation is still leased to exactly this controller."""
    entry = registry.reservation(reservation)
    if entry is None:
        raise LaunchError("unknown reservation")
    if entry.controller != controller:
        raise LaunchError("only the recorded controller may launch this instance")
    held = {view.holder.resource for view in registry.lease_views()
            if view.holder.reservation == reservation
            and view.holder.controller == controller}
    missing = [name for name in entry.resources if name not in held]
    if missing:
        raise LaunchError("reservation no longer owns " + ", ".join(sorted(missing)[:4])
                          + (" and others" if len(missing) > 4 else ""))
    return entry


def verify_instance(registry_dir, reservation, instance, *, controller=None):
    """Read-only ownership check used by the launcher before it starts anything.

    Deliberately read-only and token-free: the launcher proves that the resources
    are leased to the reservation, and the controller token that authorises a
    state change never has to leave the agent's own private file.
    """
    with resources.open_registry(registry_dir) as registry:
        entry = registry.reservation(reservation)
        if entry is None:
            raise LaunchError("unknown reservation")
        if instance not in entry.instances:
            raise LaunchError("unknown instance in reservation")
        if controller is not None and entry.controller != controller:
            raise LaunchError("reservation belongs to another controller")
        item = entry.instances[instance]
        machine = item.machine
        held = {view.holder.resource for view in
                registry.lease_views(campaign=entry.campaign)}
        missing = [name for name in (f"machine:{machine}",
                                     f"config:{os.path.join(machine, '86box.cfg')}",
                                     f"token:{item.token}",
                                     f"port:{item.port}",
                                     f"evidence:{item.evidence}") if name not in held]
        if missing:
            raise LaunchError("the reservation no longer holds this instance's resources")
        return {"reservation": reservation, "instance": instance, "port": item.port,
                "state": item.state, "machine": machine, "token": item.token,
                "evidence": item.evidence}


def launch(registry_dir, *, campaign, controller, token_file, reservation, instance,
           executable=DEFAULT_EXECUTABLE, runtime=DEFAULT_RUNTIME, mode="visible",
           seed=1, timeout=40, python=None):
    """Launch one instance under an existing reservation and record its identity."""
    token = _read_token(token_file)
    if mode not in MODES:
        raise LaunchError("unknown display mode")
    with resources.open_registry(registry_dir) as registry:
        entry = _owned(registry, reservation, controller)
        item = entry.instances.get(instance)
        if item is None:
            raise LaunchError("unknown instance in reservation")
        if item.state != "reserved":
            raise LaunchError(f"instance is {item.state}, not reserved")
        if not resources.probe_port(item.port):
            raise LaunchError(f"automation port {item.port} is not available; "
                              "another process may hold it")
        machine = Path(item.machine)
        if not machine.is_dir():
            raise LaunchError("the instance machine directory does not exist; "
                              "clone a sealed baseline into it first")
        registry.mark_instance(reservation, instance, "starting", campaign=campaign,
                              controller=controller, token=token)
    receipt = {}
    try:
        command = [python or sys.executable, str(LAUNCHER),
                   "--machine", str(machine), "--exe", str(executable),
                   "--runtime", str(runtime), "--mode", mode, "--port", str(item.port),
                   "--seed", str(seed), "--lab-registry", str(Path(registry_dir)),
                   "--lab-reservation", reservation, "--lab-instance", instance]
        completed = subprocess.run(command, capture_output=True, text=True,
                                   timeout=timeout + 60, check=False)
        if completed.returncode != 0:
            raise LaunchError("launcher refused: "
                              + (completed.stderr.strip() or "no diagnostic").splitlines()[-1])
        receipt = json.loads(completed.stdout)
        pid = receipt["pid"]
        identity = process_health_identity(pid)
        claim = tree_claim(pid)
        if identity is None or claim is None:
            raise LaunchError("started process identity could not be recorded")
        with resources.open_registry(registry_dir) as registry:
            record = registry.mark_instance(reservation, instance, "running", campaign=campaign,
                                            controller=controller, token=token, pid=pid,
                                            process_identity=identity,
                                            session=claim.get("session"),
                                            receipt=receipt.get("private_receipt"))
        # The token path is returned because this controller must reopen the socket
        # itself; it is a private locator, never a secret value.
        return {"reservation": reservation, "instance": instance, "state": record.state,
                "port": record.port, "pid": record.pid, "token": record.token,
                "evidence": record.evidence, "launched_at": record.launched_at,
                "receipt": record.receipt}
    except Exception:
        with resources.open_registry(registry_dir) as registry:
            try:
                registry.mark_instance(reservation, instance, "failed", campaign=campaign,
                                       controller=controller, token=token)
            except resources.ResourceError:
                pass
        raise


def shutdown(registry_dir, *, campaign, controller, token_file, reservation, instance,
             timeout=SHUTDOWN_TIMEOUT_SECONDS):
    """Ask one instance to quit over its own authenticated socket, then verify it.

    The client is opened with this instance's own token file and port. A failed or
    timed-out shutdown leaves the instance ``running`` in the registry, because
    ownership must not be released on the strength of a request we could not
    confirm -- ``lab release`` would refuse it anyway.
    """
    token = _read_token(token_file)
    with resources.open_registry(registry_dir) as registry:
        entry = _owned(registry, reservation, controller)
        item = entry.instances.get(instance)
        if item is None:
            raise LaunchError("unknown instance in reservation")
        if item.pid is None or item.process_identity is None:
            raise LaunchError("instance has no recorded process; it was never launched here")
        pid, identity, port, token_path = item.pid, item.process_identity, item.port, item.token
    requested = None
    if verify_process(pid, identity) not in OWNER_GONE:
        from ..automation.client import Client, ProtocolError

        try:
            with Client(token_path, port=port, timeout=5) as client:
                requested = client.quit()
        except (OSError, ProtocolError) as error:
            requested = {"error": type(error).__name__}
    deadline = time.monotonic() + timeout
    verdict = verify_process(pid, identity)
    while verdict not in OWNER_GONE and time.monotonic() < deadline:
        time.sleep(0.2)
        verdict = verify_process(pid, identity)
    if verdict not in OWNER_GONE:
        raise LaunchError(f"instance process did not stop within {timeout:g}s ({verdict}); "
                          "ownership is retained")
    with resources.open_registry(registry_dir) as registry:
        record = registry.mark_instance(reservation, instance, "stopped", campaign=campaign,
                                        controller=controller, token=token)
    return {"instance": instance, "process": verdict, "quit": requested,
            "stopped_at": record.stopped_at}


def _read_token(path):
    if path is None:
        raise LaunchError("a controller token file is required")
    try:
        token = Path(path).read_text(encoding="utf-8").strip()
    except OSError:
        raise LaunchError("controller token file is unreadable") from None
    if len(token) < 32:
        raise LaunchError("controller token file does not contain a token")
    return token
