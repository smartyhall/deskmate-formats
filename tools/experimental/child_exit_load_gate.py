"""Admission to the child-exit harness's contention phase, and bounded startup.

The Windows harness may saturate this host's CPU only while it holds the
laboratory's exclusive-host reservation. A nonempty ``--reservation`` string is
not evidence of one: it can name nothing, a released or expired lease, another
campaign's lease, or an ordinary instance reservation that excludes nobody. This
module resolves the name in the integrated deskmate-lab registry, authenticates
the campaign and controller that claim it, and requires an unexpired exclusive
``host:`` lease for *this* machine before one worker is started.

It also starts those workers one at a time inside a protected cleanup region, so a
spawn that fails part-way cannot leave earlier workers burning CPU with no owner.

The module is platform-independent on purpose. The admission rules and the
partial-start cleanup are ordinary Python, so their synthetic negative controls
run on every host and in every CI leg, not only where the Windows probe can run.
"""

from datetime import datetime
import subprocess

from deskmate_formats.lab import resources

#: Grace given to each worker's reaping wait during cleanup. A worker that will
#: not exit is a limitation of that worker, not a reason to abandon its siblings.
REAP_TIMEOUT_SECONDS = 5


class LeaseRefused(resources.ResourceError):
    """The named reservation does not authorise a quiet-host experiment."""


def _instant(value):
    """Parse a registry timestamp, which is always UTC with a ``Z`` suffix."""
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def verify_exclusive_host_lease(registry, reservation, *, campaign, controller, token,
                                now=None):
    """Return a receipt for one verified quiet-host lease, or refuse.

    Checks, in order:

    1. the caller proves ownership with its campaign, controller and token;
    2. the named reservation exists and has not been released;
    3. the reservation belongs to that campaign and controller;
    4. it is held on this machine, not on a label that names another host;
    5. its layout is ``exclusive-host``, so an instance or shared-resource
       reservation cannot stand in for one;
    6. it carries an exclusive ``host:`` lease for this machine;
    7. that lease, and every other hold of the reservation, is unexpired and
       still attributed to the reservation's own controller.

    Ownership is authenticated first so a controller that cannot prove itself
    learns nothing about which reservation identities exist. Refusals never echo
    a token, a private path or another campaign's purpose.
    """
    if type(reservation) is not str or not reservation:
        raise LeaseRefused("a reservation identity is required")
    record = registry.authenticate(campaign, controller, token)
    entry = registry.reservation(reservation)
    if entry is None:
        released = any(item.get("reservation") == reservation
                       for item in registry.releases())
        raise LeaseRefused("reservation has been released" if released
                           else "unknown reservation")
    if (entry.campaign, entry.controller) != (record["campaign"], record["id"]):
        raise LeaseRefused("reservation belongs to another campaign or controller")
    local = resources.canonical_host(None)
    if entry.host != local:
        raise LeaseRefused("reservation is not held on this host")
    if entry.kind != "exclusive-host":
        raise LeaseRefused("reservation is not an exclusive-host reservation")
    host_claims = []
    for name in entry.resources:
        kind, _, mode, identity = resources.parse_resource(name)
        if kind == "host" and mode == "exclusive" and identity == f"host:{local}":
            host_claims.append(name)
    if not host_claims:
        raise LeaseRefused("reservation holds no exclusive host lease")
    now = now or resources.utcnow()
    if now >= _instant(entry.expires_at):
        raise LeaseRefused("reservation has expired")
    # The lease records are read directly, never through ``lease_views``: those
    # views may scan an expired lease's owner to classify it, and admission must
    # not sample any process -- least of all another campaign's.
    holds = registry.holds(entry.id)
    if not holds:
        raise LeaseRefused("reservation holds no lease")
    if any(now >= _instant(holder.expires_at) for holder in holds):
        raise LeaseRefused("the reservation's lease has expired")
    if any((holder.campaign, holder.controller)
           != (entry.campaign, entry.controller) for holder in holds):
        raise LeaseRefused("a lease of this reservation is held by another controller")
    hosts = [holder for holder in holds if holder.identity == f"host:{local}"]
    if not hosts:
        raise LeaseRefused("reservation holds no lease on this host")
    return {
        "reservation": entry.id,
        "campaign": entry.campaign,
        "controller": entry.controller,
        "kind": entry.kind,
        "host": entry.host,
        "purpose": entry.purpose,
        "expires_at": entry.expires_at,
        "resources": [resources.public_resource_name(holder.resource, holder.identity)
                      for holder in hosts],
        # Unexpired is what the registry reports as ``live``; that is decided here
        # from the records, without observing the owner process.
        "lease": {"status": "live", "expired": False},
    }


def start_workers(count, factory):
    """Start ``count`` workers one at a time, or leave none of them running.

    Each successful spawn is recorded before the next attempt, so a failure on a
    later worker stops and reaps the earlier ones instead of abandoning them with
    no owner. Cleanup also runs for an interrupt during startup: an interrupted
    partial set is the same abandoned-worker hazard as a spawn error.
    """
    if type(count) is not int or isinstance(count, bool) or count < 1:
        raise ValueError("worker count must be a positive integer")
    started = []
    try:
        for _ in range(count):
            started.append(factory())
    except BaseException:
        stop_workers(started)
        raise
    return started


def stop_workers(workers):
    """Stop and reap every worker, attempting each even if an earlier one fails.

    A worker that refuses to die must not prevent the rest from being reaped, so
    the two passes are separate: signal every worker, then wait on every worker.
    """
    for worker in workers:
        try:
            worker.kill()
        except OSError:
            pass
    for worker in workers:
        try:
            worker.wait(timeout=REAP_TIMEOUT_SECONDS)
        except (subprocess.TimeoutExpired, OSError):
            pass
