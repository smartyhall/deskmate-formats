"""Command-line coordination of concurrent 86Box instances.

Usable from an independent agent conversation, a PowerShell prompt or an ordinary
Python script. Every command that changes ownership needs the campaign, the
controller and the controller token file; read-only commands do not.

The token is never printed. ``controller create`` writes it once to a file the
caller owns, and every later call reads it from there, so a shell history, a
terminal transcript or a public receipt never contains a usable capability.
"""

import argparse
import json
import os
from pathlib import Path
import secrets
import sys

from ..supervisor.process_tree import tree_state
from . import capacity, launch, provenance, resources


def _json(value):
    print(json.dumps(value, indent=2, sort_keys=True, default=str))


def _token_file(path):
    if path is None:
        raise resources.ResourceError("--token-file is required")
    try:
        token = Path(path).read_text(encoding="utf-8").strip()
    except OSError:
        raise resources.ResourceError("controller token file is unreadable") from None
    if len(token) < 32:
        raise resources.ResourceError("controller token file does not contain a token")
    return token


def _instance_specs(values, disks):
    """Parse ``name=machine@port`` plus optional ``name=disk-path`` pairs."""
    specs = []
    disk_map = {}
    for item in disks or ():
        name, separator, path = item.partition("=")
        if not separator or not name or not path:
            raise resources.ResourceError("--disk expects name=path")
        disk_map[name] = path
    for item in values or ():
        head, separator, port = item.rpartition("@")
        name, equals, machine = head.partition("=")
        if not separator or not equals or not name or not machine or not port:
            raise resources.ResourceError("--instance expects name=machine-directory@port")
        specs.append({"name": name, "machine": machine, "port": port,
                      "disk": disk_map.get(name)})
    unknown = sorted(set(disk_map) - {spec["name"] for spec in specs})
    if unknown:
        raise resources.ResourceError("--disk names an instance that was not requested")
    return specs


def _parser():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--registry", type=Path, default=None,
                        help="private registry directory (default: $DESKMATE_LAB_REGISTRY)")
    parser.add_argument("--debug", action="store_true", help="show a traceback on failure")
    actions = parser.add_subparsers(dest="action", required=True)

    actions.add_parser("init", allow_abbrev=False,
                       help="create the private registry")

    config = actions.add_parser("config", allow_abbrev=False,
                                help="read or set registry configuration")
    config.add_argument("setting", choices=("get", "set"))
    config.add_argument("--max-concurrent-instances", type=int)

    register = actions.add_parser("register", allow_abbrev=False,
                                  help="register a campaign")
    register.add_argument("campaign")
    register.add_argument("--owner", required=True)
    register.add_argument("--provider", required=True)
    register.add_argument("--branch", required=True)
    register.add_argument("--worktree", required=True)
    register.add_argument("--purpose", required=True)
    register.add_argument("--base-commit")

    controller = actions.add_parser("controller", allow_abbrev=False,
                                    help="create, list or revoke a controller")
    controller.add_argument("operation", choices=("create", "list", "revoke"))
    controller.add_argument("--campaign")
    controller.add_argument("--label", default="agent conversation")
    controller.add_argument("--id")
    controller.add_argument("--token-out", type=Path)
    controller.add_argument("--token-file", type=Path)

    reserve = actions.add_parser("reserve", allow_abbrev=False,
                                 help="reserve one or more emulator instances, or named resources")
    reserve.add_argument("--campaign", required=True)
    reserve.add_argument("--controller", required=True)
    reserve.add_argument("--token-file", required=True, type=Path)
    reserve.add_argument("--purpose", required=True)
    reserve.add_argument("--instance", action="append", default=[])
    reserve.add_argument("--disk", action="append", default=[])
    reserve.add_argument("--evidence", type=Path)
    reserve.add_argument("--resource", action="append", default=[])
    reserve.add_argument("--host")
    reserve.add_argument("--ttl", type=float, default=resources.DEFAULT_TTL_SECONDS)

    exclusive = actions.add_parser("reserve-host", allow_abbrev=False,
                                   help="take an exclusive host reservation (quiet-host work)")
    exclusive.add_argument("--campaign", required=True)
    exclusive.add_argument("--controller", required=True)
    exclusive.add_argument("--token-file", required=True, type=Path)
    exclusive.add_argument("--purpose", required=True)
    exclusive.add_argument("--host")
    exclusive.add_argument("--ttl", type=float, default=resources.DEFAULT_TTL_SECONDS)

    listing = actions.add_parser("list", allow_abbrev=False,
                                 help="list campaigns, reservations and their states")
    listing.add_argument("--private", action="store_true",
                         help="include machine paths, PIDs and process identities")
    listing.add_argument("--campaign")

    status = actions.add_parser("status", allow_abbrev=False,
                                help="inspect one reservation and its instances")
    status.add_argument("--reservation", required=True)
    status.add_argument("--instance")

    renew = actions.add_parser("renew", allow_abbrev=False, help="extend a reservation")
    renew.add_argument("--campaign", required=True)
    renew.add_argument("--controller", required=True)
    renew.add_argument("--token-file", required=True, type=Path)
    renew.add_argument("--reservation", required=True)
    renew.add_argument("--ttl", type=float, default=resources.DEFAULT_TTL_SECONDS)

    start = actions.add_parser("launch", allow_abbrev=False,
                               help="launch an instance under an existing reservation")
    start.add_argument("--campaign", required=True)
    start.add_argument("--controller", required=True)
    start.add_argument("--token-file", required=True, type=Path)
    start.add_argument("--reservation", required=True)
    start.add_argument("--instance", required=True)
    start.add_argument("--exe", type=Path, default=launch.DEFAULT_EXECUTABLE)
    start.add_argument("--runtime", type=Path, default=launch.DEFAULT_RUNTIME)
    start.add_argument("--mode", choices=launch.MODES, default="visible")
    start.add_argument("--seed", type=int, default=1)
    start.add_argument("--timeout", type=float, default=40,
                       help="startup/window readiness window in seconds")

    stop = actions.add_parser("shutdown", allow_abbrev=False,
                              help="ask one instance to quit and verify it stopped")
    stop.add_argument("--campaign", required=True)
    stop.add_argument("--controller", required=True)
    stop.add_argument("--token-file", required=True, type=Path)
    stop.add_argument("--reservation", required=True)
    stop.add_argument("--instance", required=True)
    stop.add_argument("--timeout", type=float, default=launch.SHUTDOWN_TIMEOUT_SECONDS)

    release = actions.add_parser("release", allow_abbrev=False,
                                 help="release a reservation after verified shutdown")
    release.add_argument("--campaign", required=True)
    release.add_argument("--controller", required=True)
    release.add_argument("--token-file", required=True, type=Path)
    release.add_argument("--reservation")
    release.add_argument("--resource",
                         help="release one resource of that reservation instead of all of it")
    release.add_argument("--reason", required=True)
    release.add_argument("--require-descendants-stopped", action="store_true")
    release.add_argument("--attest-stopped", action="store_true",
                         help="record an operator attestation for an instance whose process "
                              "identity was never collected; refuses to guess otherwise")

    diagnose = actions.add_parser("diagnose", allow_abbrev=False,
                                  help="explain interrupted or uncertain ownership")
    diagnose.add_argument("--reservation")
    diagnose.add_argument("--resource")

    recover = actions.add_parser("recover", allow_abbrev=False,
                                 help="take over one abandoned resource after verification")
    recover.add_argument("--campaign", required=True)
    recover.add_argument("--controller", required=True)
    recover.add_argument("--token-file", required=True, type=Path)
    recover.add_argument("--resource", required=True)
    recover.add_argument("--reason", required=True)
    recover.add_argument("--confirm-descendants-stopped", action="store_true")

    measure = actions.add_parser("capacity", allow_abbrev=False,
                                 help="measure host and per-process capacity")
    measure.add_argument("--pid", action="append", type=int, default=[])
    measure.add_argument("--path", type=Path)
    measure.add_argument("--seconds", type=float, default=2.0)

    export = actions.add_parser("export", allow_abbrev=False,
                                help="write a sanitized receipt (no private paths)")
    export.add_argument("--output", required=True, type=Path)

    actions.add_parser("launcher", allow_abbrev=False,
                       help="report the launcher this installation resolves and its digest")

    preflight = actions.add_parser("preflight", allow_abbrev=False,
                                   help="report the installed package's identity, or verify "
                                        "it against a source tree or a digest; an inventory "
                                        "alone does not show a match with a revision, and a "
                                        "checkout comparison is not installation verification")
    preflight.add_argument("--source", type=Path,
                           help="checkout, src tree or laboratory package to compare against; "
                                "when the interpreter imports a checkout the verdict is "
                                "'checkout', not 'verified'")
    preflight.add_argument("--expect",
                           help="installation digest the installed controller must have")
    return parser


def _run(arguments):
    registry_directory = arguments.registry
    action = arguments.action

    if action == "init":
        with resources.open_registry(registry_directory, create=True):
            pass
        return {"status": "created", "registry": "private"}

    if action == "launcher":
        # Proves that an *installed* command can find and run the launcher. Merely
        # importing the package or printing --help does not: a repository-path
        # resolution works in a checkout and fails in site-packages.
        return launch.launcher()

    if action == "preflight":
        # Reads files only: no registry is opened, so a campaign can check the
        # installation it will launch with *before* it reserves any resource.
        return provenance.report(source=arguments.source, expect=arguments.expect)

    if action == "capacity":
        before = capacity.comparable(capacity.process_usage(arguments.pid))
        first = capacity.host_snapshot(arguments.path)
        if arguments.pid:
            import time
            time.sleep(max(0.0, min(arguments.seconds, 10.0)))
            after = capacity.comparable(capacity.process_usage(arguments.pid))
        else:
            after = before
        return {"host": first, "processes_before": before, "processes_after": after,
                "cpu_seconds_delta": capacity.delta(before, after),
                "note": "one instant on one host; not a throughput benchmark and not a "
                        "concurrency limit. Held or paused instances contribute no CPU."}

    with resources.open_registry(registry_directory) as registry:
        if action == "config":
            if arguments.setting == "get":
                return registry.config()
            if arguments.max_concurrent_instances is None:
                raise resources.ResourceError("config set needs a value")
            return registry.set_config(
                max_concurrent_instances=arguments.max_concurrent_instances)

        if action == "register":
            record = registry.register_campaign(
                arguments.campaign, owner=arguments.owner, provider=arguments.provider,
                branch=arguments.branch, worktree=arguments.worktree,
                purpose=arguments.purpose, base_commit=arguments.base_commit)
            return {"campaign": record.id, "provider": record.provider,
                    "branch": record.branch, "created_at": record.created_at}

        if action == "controller":
            if arguments.operation == "list":
                return {"controllers": [
                    {"id": item.id, "campaign": item.campaign, "label": item.label,
                     "revoked": item.revoked}
                    for item in registry.controllers(arguments.campaign)]}
            if arguments.operation == "revoke":
                if not (arguments.id and arguments.campaign and arguments.token_file):
                    raise resources.ResourceError(
                        "revoke needs --id, --campaign and --token-file")
                registry.revoke_controller(arguments.id, campaign=arguments.campaign,
                                           token=_token_file(arguments.token_file))
                return {"controller": arguments.id, "revoked": True}
            if not (arguments.campaign and arguments.token_out):
                raise resources.ResourceError("create needs --campaign and --token-out")
            token = secrets.token_urlsafe(32)
            record = registry.register_controller(arguments.campaign, label=arguments.label,
                                                  token=token)
            target = Path(arguments.token_out)
            target.parent.mkdir(parents=True, exist_ok=True)
            descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                stream.write(token)
            return {"controller": record.id, "campaign": record.campaign,
                    "token_file": str(target),
                    "note": "the token is stored only in that private file; it is never "
                            "printed, logged or committed"}

        if action == "reserve":
            specs = _instance_specs(arguments.instance, arguments.disk)
            kind = "instances" if specs else "resources"
            if specs and arguments.evidence is None:
                raise resources.ResourceError("--evidence is required for instances")
            if not specs and not arguments.resource:
                raise resources.ResourceError("give --instance or --resource")
            for spec in specs:
                spec["evidence"] = str(arguments.evidence)
            reservation = registry.reserve(
                arguments.campaign, arguments.controller, _token_file(arguments.token_file),
                resources=arguments.resource, instances=specs, kind=kind,
                purpose=arguments.purpose, ttl_seconds=arguments.ttl, host=arguments.host)
            return {"reservation": reservation.id, "kind": reservation.kind,
                    "expires_at": reservation.expires_at,
                    "resources": list(reservation.resources),
                    "instances": [{"name": name, "port": item.port}
                                  for name, item in sorted(reservation.instances.items())]}

        if action == "reserve-host":
            reservation = registry.reserve(
                arguments.campaign, arguments.controller, _token_file(arguments.token_file),
                kind="exclusive-host", purpose=arguments.purpose,
                ttl_seconds=arguments.ttl, host=arguments.host)
            return {"reservation": reservation.id, "kind": reservation.kind,
                    "host": reservation.host, "expires_at": reservation.expires_at}

        if action == "list":
            return registry.allocations(include_private=arguments.private)

        if action == "status":
            entry = registry.reservation(arguments.reservation)
            if entry is None:
                raise resources.ResourceError("unknown reservation")
            names = [arguments.instance] if arguments.instance else sorted(entry.instances)
            return {"reservation": entry.id, "campaign": entry.campaign,
                    "controller": entry.controller, "kind": entry.kind,
                    "purpose": entry.purpose, "expires_at": entry.expires_at,
                    "instances": [registry.instance_status(entry.id, name) for name in names],
                    "leases": [{"resource": view.holder.resource, "mode": view.holder.mode,
                                "status": view.status, "process": view.owner,
                                "descendants": view.descendants}
                               for view in registry.lease_views()
                               if view.holder.reservation == entry.id]}

        if action == "renew":
            entry = registry.renew(arguments.reservation, campaign=arguments.campaign,
                                   controller=arguments.controller,
                                   token=_token_file(arguments.token_file),
                                   ttl_seconds=arguments.ttl)
            return {"reservation": entry.id, "expires_at": entry.expires_at}

        if action == "diagnose":
            return registry.diagnose(reservation=arguments.reservation,
                                     resource=arguments.resource)

        if action == "recover":
            return registry.recover(arguments.resource, campaign=arguments.campaign,
                                    controller=arguments.controller,
                                    token=_token_file(arguments.token_file),
                                    operator_reason=arguments.reason,
                                    confirm_descendants_stopped=(
                                        arguments.confirm_descendants_stopped))

        if action == "release":
            if arguments.resource is not None:
                if arguments.reservation is None:
                    raise resources.ResourceError("--resource needs --reservation")
                return registry.release_resource(
                    arguments.resource, campaign=arguments.campaign,
                    controller=arguments.controller,
                    token=_token_file(arguments.token_file), reason=arguments.reason,
                    reservation=arguments.reservation)
            if arguments.reservation is None:
                raise resources.ResourceError("release needs --reservation or --resource")
            return registry.release(
                arguments.reservation, campaign=arguments.campaign,
                controller=arguments.controller, token=_token_file(arguments.token_file),
                reason=arguments.reason,
                require_descendants_stopped=arguments.require_descendants_stopped,
                attest_stopped=arguments.attest_stopped)

        if action == "export":
            payload = resources.public_receipt(registry)
            target = Path(arguments.output)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n",
                              encoding="utf-8")
            return {"exported": str(target), "reservations": len(payload["reservations"])}

        raise resources.ResourceError("unsupported action")


def _dispatch(arguments):
    """Run an action, opening the registry at the right moment for each command.

    ``launch`` and ``shutdown`` hold their own short registry transactions, and a
    launch waits on a subprocess for tens of seconds. Opening the writer lock for
    that long would block every other controller, so they are dispatched outside.
    """
    action = arguments.action
    if action in ("init", "capacity", "launcher", "preflight"):
        return _run(arguments)
    if action == "launch":
        return launch.launch(arguments.registry, campaign=arguments.campaign,
                             controller=arguments.controller,
                             token_file=arguments.token_file,
                             reservation=arguments.reservation,
                             instance=arguments.instance, executable=arguments.exe,
                             runtime=arguments.runtime, mode=arguments.mode,
                             seed=arguments.seed, timeout=arguments.timeout)
    if action == "shutdown":
        return launch.shutdown(arguments.registry, campaign=arguments.campaign,
                               controller=arguments.controller,
                               token_file=arguments.token_file,
                               reservation=arguments.reservation,
                               instance=arguments.instance, timeout=arguments.timeout)
    return _run(arguments)


def main():
    arguments = _parser().parse_args()
    try:
        result = _dispatch(arguments)
    except (resources.ResourceError, launch.LaunchError, OSError) as error:
        if arguments.debug:
            raise
        print(f"deskmate-lab: {type(error).__name__}: {error}", file=sys.stderr)
        raise SystemExit(2) from None
    _json(result)
    if arguments.action == "preflight" and result.get("ok") is not True:
        # Exit 3 is distinct from the exit-2 refusals: the command itself worked
        # and the installation is the problem. A preflight that failed a check
        # must not be mistaken for a bad argument.
        raise SystemExit(3)


if __name__ == "__main__":
    main()
