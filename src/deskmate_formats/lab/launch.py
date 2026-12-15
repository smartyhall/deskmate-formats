"""Launching and stopping an emulator instance that already owns its resources.

The qualified launcher in :mod:`deskmate_formats.lab.launcher` remains the one
implementation of "start 86Box visibly, held at 0 ms, and hand control to the
automation socket". This module adds the ownership step around it:

1. authenticate the full campaign/controller/token tuple *before* anything else;
2. prove every resource of this instance is still leased to exactly this
   reservation;
3. probe the port, treating the answer as advisory;
4. mint a one-shot launch ticket, transition the instance to ``starting`` and
   invoke the launcher, which redeems the ticket and refuses a second launch;
5. record the emulator's PID and process identity from the launcher's spawn
   receipt, which is written as soon as the process exists, and only for the attempt
   that receipt describes; an instance becomes ``failed`` only when the launcher
   publishes a positive pre-spawn refusal, never because a receipt is absent.

If any of that goes wrong the instance is not simply marked failed. A launch whose
process disposition is unknown is recorded ``uncertain``, which keeps its
resources and its capacity slot until something positively proves the process
gone. The launcher deliberately leaves an emulator running after some readiness
failures, so "the wrapper raised" is not evidence that nothing is running.

Stopping is the reverse: the tuple is authenticated first, then the instance's own
token and port are used, then its own process identity must disappear. Nothing
here signals a PID it did not record, and nothing here can reach another
campaign's instance.

Visible windows stay the default. All guest input and observation continues over
the authenticated native automation socket; no host keyboard or mouse injection,
foreground-window switching, or window-focus dependency is introduced.
"""

import hashlib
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
LAUNCHER_MODULE = "deskmate_formats.lab.launcher"
DEFAULT_EXECUTABLE = Path("C:/DeskMateLab/builds/86box-automation/src/86Box.exe")
DEFAULT_RUNTIME = Path("C:/msys64/ucrt64/bin")
MODES = ("visible", "headless", "background")
SHUTDOWN_TIMEOUT_SECONDS = 30.0
RECEIPT_WAIT_SECONDS = 5.0


class LaunchError(RuntimeError):
    """The instance could not be started or stopped as requested."""


def launcher():
    """Describe the launcher this installation will actually run.

    Resolving the module rather than a repository path is what makes an installed
    wheel able to launch anything: ``tools/86box_launch.py`` does not exist in
    site-packages, so a path-based resolution fails there while the entry point and
    ``--help`` still look healthy. A packaging check calls this and requires a real
    file and digest.
    """
    from . import launcher as module
    path = Path(module.__file__).resolve()
    return {"module": LAUNCHER_MODULE, "file": str(path),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "executable": str(DEFAULT_EXECUTABLE), "runtime": str(DEFAULT_RUNTIME)}


def _environment():
    environment = dict(os.environ)
    source = ROOT / "src"
    if source.is_dir():
        existing = environment.get("PYTHONPATH")
        environment["PYTHONPATH"] = (str(source) + os.pathsep + existing
                                     if existing else str(source))
    return environment


def authenticate(registry, reservation, campaign, controller, token):
    """Prove the whole tuple and that this reservation is its reservation.

    Checking only the controller identifier is not authentication: a caller with
    the right identifier and the wrong campaign, or a revoked token, would pass.
    Every mutating path in this module calls this first, so no socket is opened and
    no launch is attempted on credentials that would be refused a moment later.
    """
    record = registry.authenticate(campaign, controller, token)
    entry = registry.reservation(reservation)
    if entry is None:
        raise LaunchError("unknown reservation")
    if (entry.campaign, entry.controller) != (record["campaign"], record["id"]):
        raise LaunchError("only the recorded controller may operate this reservation")
    return entry


def _required(entry, item):
    names = [f"machine:{item.machine}",
             f"config:{os.path.join(item.machine, '86box.cfg')}",
             f"token:{item.token}",
             f"port:{item.port}",
             f"evidence:{item.evidence}"]
    if item.disk is not None:
        names.append(f"disk:{item.disk}")
    return names


def verify_instance(registry_dir, reservation, instance, *, ticket=None, machine=None,
                    port=None, controller=None):
    """Read-only ownership check used by the launcher before it starts anything.

    Strictly per reservation, never per campaign: an instance's resources must be
    held by *this* reservation, so a campaign's other reservation cannot authorise
    a launch into this one's machine directory. Token-free; the launcher presents a
    one-shot ticket instead of the controller capability.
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
        if item.state == "starting":
            # A starting instance is already mid-launch: only the ticket that the
            # authenticated controller minted for it may proceed, and only once.
            if ticket is None:
                raise LaunchError("a starting instance needs its launch ticket")
            stored = item.launch_ticket
            if not stored:
                raise LaunchError("launch ticket was already spent or never minted")
            if not resources.hmac.compare_digest(
                    hashlib.sha256(ticket.encode("utf-8")).hexdigest(), stored):
                raise LaunchError("launch ticket does not match this instance")
        elif item.state != "reserved":
            raise LaunchError(f"reserved instance is {item.state}, not awaiting launch")
        held = {view.holder.resource for view in registry.lease_views()
                if view.holder.reservation == reservation}
        missing = [name for name in _required(entry, item) if name not in held]
        if missing:
            raise LaunchError("the reservation no longer holds this instance's resources")
        if machine is not None and Path(item.machine).resolve() != Path(machine).resolve():
            raise LaunchError("the requested machine directory is not the reserved one")
        if port is not None and item.port != int(port):
            raise LaunchError("the requested automation port is not the reserved one")
        return {"reservation": reservation, "instance": instance, "port": item.port,
                "state": item.state, "machine": item.machine, "token": item.token,
                "evidence": item.evidence, "has_ticket": item.launch_ticket is not None}


def declared_media(registry_dir, reservation):
    """Canonical absolute paths this reservation declares as writable media.

    The registry cannot inspect a machine configuration for itself, so the launcher
    compares what the configuration references against this set. A path the
    configuration names but the reservation never declared is refused rather than
    assumed harmless: it could be another campaign's writable image.
    """
    with resources.open_registry(registry_dir) as registry:
        paths = set()
        for view in registry.lease_views():
            if view.holder.reservation != reservation:
                continue
            kind, _, value = view.holder.resource.partition(":")
            if kind in ("machine", "disk", "media"):
                paths.add(resources.canonical_path(value))
        return paths


def consume_launch_ticket(registry_dir, reservation, instance, ticket):
    """Spend the one-shot ticket, so a replayed launcher command cannot start twice."""
    with resources.open_registry(registry_dir) as registry:
        return registry.consume_launch_ticket(reservation, instance, ticket)


def launch(registry_dir, *, campaign, controller, token_file, reservation, instance,
           executable=DEFAULT_EXECUTABLE, runtime=DEFAULT_RUNTIME, mode="visible",
           seed=1, timeout=40, python=None):
    """Launch one instance under an existing reservation and record its identity."""
    token = _read_token(token_file)
    if mode not in MODES:
        raise LaunchError("unknown display mode")
    # Resolve the operator default here, not only inside ``open_registry``: the
    # launcher command needs a concrete directory, and ``Path(None)`` raised above
    # ``Popen`` after the instance had already been marked ``starting``. That left
    # six leases held with no process to verify and made the reservation releasable
    # only by an operator attestation, which is what an Express Publisher campaign
    # hit before this was fixed.
    if registry_dir is None:
        registry_dir = resources.default_registry()
    ticket = resources.secrets.token_urlsafe(24)
    digest = hashlib.sha256(ticket.encode("utf-8")).hexdigest()
    with resources.open_registry(registry_dir) as registry:
        entry = authenticate(registry, reservation, campaign, controller, token)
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
        port = item.port
        receipt_path = machine / f"launch-receipt-{ticket[:8]}.json"
        registry.mark_instance(reservation, instance, "starting", campaign=campaign,
                              controller=controller, token=token, launch_ticket=digest,
                              receipt=str(receipt_path))
    command = [python or sys.executable, "-m", LAUNCHER_MODULE,
               "--machine", str(machine), "--exe", str(executable),
               "--runtime", str(runtime), "--mode", mode, "--port", str(port),
               "--seed", str(seed), "--timeout", str(timeout),
               "--lab-registry", str(Path(registry_dir)),
               "--lab-reservation", reservation, "--lab-instance", instance,
               "--lab-ticket=" + ticket, "--receipt", str(receipt_path)]
    completed = None
    failure = None
    try:
        completed = subprocess.run(command, capture_output=True, text=True,
                                   timeout=timeout + 60, check=False, env=_environment())
    except subprocess.TimeoutExpired as error:
        failure = error
    except OSError as error:
        failure = error
    settled = _settle(registry_dir, reservation, instance, campaign, controller, token,
                      receipt_path, completed, failure, attempt=digest, port=port)
    if failure is not None:
        raise LaunchError(f"{type(failure).__name__}; an emulator may be running. "
                          "The instance keeps its resources until verified stopped")
    if settled is not None and settled.state == "failed":
        diagnostic = (completed.stderr.strip() or "no diagnostic").splitlines()[-1]
        raise LaunchError(f"launcher refused: {diagnostic}")
    if settled is None or settled.state != "running":
        # The process record is not trustworthy: identity uncollected, the receipt
        # unusable or foreign, or a nonzero exit that is not a recorded refusal. The
        # instance keeps its resources until that process is positively verified gone.
        raise LaunchError("launcher did not yield a verified process record; "
                          "the instance keeps its resources until verified stopped")
    return {"reservation": reservation, "instance": instance, "state": settled.state,
            "port": settled.port, "pid": settled.pid, "token": settled.token,
            "evidence": settled.evidence, "launched_at": settled.launched_at,
            "receipt": settled.receipt}


#: The record the launcher publishes only when it is certain it refused before
#: ``Popen``. Anything else -- no file, a truncated write, a receipt for another
#: attempt -- is absence of evidence, not evidence of a pre-spawn refusal.
REFUSAL_STATE = "refused-before-spawn"


def _record(path):
    """The receipt the launcher wrote, if it is readable as a JSON object."""
    try:
        raw = Path(path).read_text(encoding="utf-8")
    except OSError:
        return None
    try:
        value = json.loads(raw)
    except ValueError:
        return None
    return value if type(value) is dict else None


def _pid(record):
    pid = record.get("pid")
    if type(pid) is not int or isinstance(pid, bool) or not 1 <= pid < 2 ** 31:
        return None
    return pid


def _absent_pid(record):
    """Whether a record never mentions a process at all.

    A refusal is believable only when the launcher never got as far as a process, so
    the record carries no ``pid`` key. An explicit ``pid`` -- null, a string, a
    boolean, a fraction, zero or out of range -- is a claim about a process that
    cannot be verified, not the absence of one. What cannot be verified keeps the
    instance ``uncertain``; it never releases resources.
    """
    return "pid" not in record


def _describes(record, *, reservation, instance, attempt, port):
    """Whether a receipt belongs to exactly the launch attempt that was ordered.

    The controller minted the ticket, and the registry kept only its digest, so no
    other attempt can produce a receipt carrying that digest. Reservation, instance
    and port keep a receipt of a sibling instance or an older attempt of this
    instance out as well. A record that fails any check is not evidence about this
    process: its PID is never adopted and its refusal is never believed.
    """
    return (record.get("lab_reservation") == reservation
            and record.get("lab_instance") == instance
            and record.get("lab_ticket_sha256") == attempt
            and record.get("port") == port)


def _mark(registry_dir, reservation, instance, state, campaign, controller, token, **fields):
    with resources.open_registry(registry_dir) as registry:
        try:
            return registry.mark_instance(reservation, instance, state, campaign=campaign,
                                          controller=controller, token=token, **fields)
        except resources.ResourceError:
            return None


def _settle(registry_dir, reservation, instance, campaign, controller, token, receipt_path,
            completed, failure, *, attempt, port):
    """Record what is actually known about the launched process.

    ``running`` only when the launcher succeeded and the receipt of *this* attempt
    names a process whose identity could be collected. ``uncertain`` whenever a
    process may exist but its disposition or identity is not established: a timeout,
    a missing, truncated, foreign or unreadable receipt, or an identity that could
    not be collected. ``failed`` requires positive evidence: the receipt of this
    attempt states that the launcher refused before spawning, names no process at all
    (an invalid PID value is not an absent one) and the launcher then exited nonzero.

    The launcher writes the spawn receipt *after* ``Popen``, so a missing receipt
    proves nothing -- an interrupted write leaves a live emulator behind. Treating
    that absence as a refusal would release a machine directory and port another
    campaign could then be handed while the emulator still writes its image.
    ``uncertain`` keeps the reservation's leases and its capacity slot for exactly
    that reason.
    """
    record = _record(receipt_path) if receipt_path is not None else None
    trusted = record is not None and _describes(
        record, reservation=reservation, instance=instance, attempt=attempt, port=port)
    if trusted and record.get("state") != REFUSAL_STATE:
        pid = _pid(record)
        if pid is None:
            # A receipt for this attempt that names no process: the launcher may have
            # spawned one and lost the write, so this is not a refusal either.
            return _mark(registry_dir, reservation, instance, "uncertain", campaign,
                         controller, token)
        identity = record.get("process_identity") or process_health_identity(pid)
        claim = tree_claim(pid) if identity is not None else None
        succeeded = completed is not None and completed.returncode == 0
        state = "running" if succeeded and identity is not None else "uncertain"
        return _mark(registry_dir, reservation, instance, state, campaign, controller, token,
                     pid=pid, process_identity=identity,
                     session=None if claim is None else claim.get("session"),
                     receipt=str(receipt_path))
    refused = (trusted and record.get("state") == REFUSAL_STATE and _absent_pid(record)
               and completed is not None and completed.returncode != 0 and failure is None)
    return _mark(registry_dir, reservation, instance, "failed" if refused else "uncertain",
                 campaign, controller, token)


def shutdown(registry_dir, *, campaign, controller, token_file, reservation, instance,
             timeout=SHUTDOWN_TIMEOUT_SECONDS):
    """Ask one instance to quit over its own authenticated socket, then verify it.

    The full campaign/controller/token tuple is authenticated **before** the client
    is constructed. Checking only the controller identifier and discovering the
    credential problem at the next registry write would mean a caller with a wrong
    campaign or a revoked token had already sent ``quit`` to the emulator.
    """
    token = _read_token(token_file)
    with resources.open_registry(registry_dir) as registry:
        entry = authenticate(registry, reservation, campaign, controller, token)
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
