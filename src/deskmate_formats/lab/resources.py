"""Provider-neutral ownership of concurrent emulator resources.

Several independent agent conversations may run 86Box on one laboratory host at
the same time. Exclusivity therefore applies to *resources*, not to the emulator
facility as a whole: a writable machine directory, one automation port and the
token that authenticates it belong to exactly one campaign, while a qualified
executable, a ROM set or a sealed baseline may be read by every campaign at once.

This module is the coordination mechanism. It is a private, filesystem-backed
registry: cooperating controllers serialise on one operating-system file lock,
read the current leases, and commit a whole reservation in a single write. There
is no daemon, database server or running Supervisor, so a campaign can acquire,
inspect and release resources from a plain CLI invocation, a PowerShell script or
an ordinary Python process.

What the mechanism guarantees
-----------------------------
atomic acquisition
    Every acquisition happens inside :func:`open_registry`'s exclusive writer lock,
    and the decision and the write that follows it are in the same critical
    section. An acquisition is never "check for a file, then create it": a
    competing process cannot interleave between the two.

all-or-nothing reservations
    A multi-resource reservation validates every identity, collects every conflict
    and checks every bound before it mutates anything. A rejected reservation
    writes nothing at all, so a failure can never leave a partial hold behind.

deadlock freedom
    There is exactly one lock and it is never nested, so no acquisition order
    exists to deadlock on. Resource identities are additionally sorted before the
    commit so the registry bytes and the audit record do not depend on argument
    order. An implementation that locks each resource separately would need a
    global order; this one needs none because it has a single serialisation point.

canonical identities
    Two spellings of one resource must collide, or two campaigns can each hold
    "the same" directory. Path identities are resolved to the real path, expanded
    from Windows 8.3 short names, case-folded and stripped of trailing separators;
    port identities ignore the loopback spelling. See :func:`canonical_path` and
    :func:`canonical_port`.

durable ownership
    Ownership lives in the registry file, not in a controller's memory, so a
    conversation that is interrupted or terminated leaves its leases behind for the
    next controller to diagnose. Nothing here expires a lease on its own.

Refusal rather than guessing
----------------------------
A lease is a coordination promise between cooperating agents, not a security
boundary and not an operating-system sandbox. Two consequences are deliberate:

* An expired lease is never reused implicitly. The previous owner may simply be
  unreachable from this process, and the machine it owns may still be running.
* Recovery requires a positively stopped previous owner, an observation that its
  descendants are not running, and an explicit operator reason, and it leaves a
  durable takeover record. ``uncertain`` ownership is never recovered
  automatically.

The residual race
-----------------
A process that does not use this registry can bind a port or open a guest image
between the last check and the emulator's own bind. Serialising cooperating
controllers removes the race between *them*; it cannot remove it against a
non-cooperating process. :func:`probe_port` is therefore advisory, a failed bind
is that launch's failure alone, and the authenticated automation handshake -- not
the open port -- is what proves a listener is the instance this campaign started.
See :mod:`deskmate_formats.lab.launch`.
"""

from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
import hmac
import os
from pathlib import Path
import re
import secrets
import socket
import time

from deskmate_formats.observer._private_storage import (LockBusy, journal_lock,
                                                        private_file,
                                                        storage_directory)
from deskmate_formats.observer.events import EventError, decode_json, encode_json
from deskmate_formats.observer.process_health import verify_process

from ..supervisor.process_tree import OWNER_GONE, tree_claim, tree_state

FILE = "lab-registry.json"
SCHEMA_VERSION = 2
MAX_BYTES = 1024 * 1024
MAX_CAMPAIGNS = 64
MAX_CONTROLLERS = 128
MAX_RESERVATIONS = 128
MAX_LEASES = 512
MAX_HOLDERS = 8
MAX_HISTORY = 256
MAX_RESOURCES = 32
MAX_INSTANCES = 8
MAX_TTL_SECONDS = 7 * 24 * 3600
DEFAULT_TTL_SECONDS = 12 * 3600
MAX_LOCK_WAIT_SECONDS = 30.0
DEFAULT_MAX_CONCURRENT_INSTANCES = 3
MAX_CONCURRENT_INSTANCES = 8

PROVIDERS = frozenset(("codex", "freebuff", "chatgpt", "antigravity", "gemini",
                       "operator", "deterministic"))
#: ``failed`` means the launcher published a positive refusal record *before* any
#: process existed, so the reservation holds nothing live and may be released. A
#: missing, truncated, foreign or unreadable receipt is not such a refusal: the
#: launcher writes its spawn record after Popen, so silence may hide a live
#: emulator. ``uncertain`` then means a launch was attempted and whether a process
#: exists could not be established: that instance keeps its resources and its
#: capacity slot until it is positively verified stopped. The distinction is
#: load-bearing -- collapsing it would let a lost write abandon a running emulator.
INSTANCE_STATES = frozenset(("reserved", "starting", "running", "uncertain", "stopped",
                             "failed"))
ACTIVE_INSTANCE_STATES = frozenset(("reserved", "starting", "running", "uncertain"))
_TRANSITIONS = {
    "reserved": frozenset(("starting", "failed")),
    "starting": frozenset(("running", "failed", "uncertain")),
    "running": frozenset(("stopped", "uncertain")),
    "uncertain": frozenset(("stopped",)),
    "failed": frozenset(("stopped",)),
    "stopped": frozenset(),
}
LAYOUTS = frozenset(("resources", "instances", "exclusive-host"))
STALE_STATES = frozenset(("stale", "abandoned", "uncertain"))

_CAMPAIGN = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
_CONTROLLER = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
_COMMIT = re.compile(r"[a-f0-9]{40}")
#: A branch name is attribution, not identity: it is printed in a sanitized
#: listing and is never resolved as a path or compared as a resource. Git branch
#: names legitimately carry uppercase (`freebuff/format-FR01B-...`), and refusing
#: them forced a campaign to misreport its branch or invent an alias, so case is
#: admitted here while every other constraint stays: no leading separator, no
#: whitespace, no other punctuation, and the same 128-character bound.
_BRANCH = re.compile(r"[A-Za-z0-9][A-Za-z0-9/_-]{0,127}")
_NAME = re.compile(r"[a-z][a-z0-9-]{0,15}:.{0,260}")
_LABEL = re.compile(r"[a-z0-9][a-z0-9.-]{0,31}")

_TOKEN_BYTES = 32


class ResourceError(ValueError):
    """The registry refused an operation. Diagnostics never echo private values."""


class RegistryBusy(ResourceError):
    """Another cooperating process held the registry writer lock for too long."""


class LeaseConflict(ResourceError):
    """Another campaign or controller currently owns the requested resource."""


class OwnershipError(ResourceError):
    """The caller could not prove it is the recorded owner."""


def utcnow():
    return datetime.now(UTC).replace(microsecond=0)


def _stamp(value):
    return value.isoformat(timespec="seconds").replace("+00:00", "Z")


def _parse(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


# ---------------------------------------------------------------------------
# Canonical resource identities
#
# A resource is named ``kind:value``. The kind decides whether the resource is
# mutable-and-exclusive or read-only-and-shared; the value is canonicalised into
# an identity. Two spellings of one resource must produce one identity, because a
# lease keyed on a raw string would let a second campaign hold "the same"
# directory under a different spelling.
# ---------------------------------------------------------------------------

_LOOPBACK = frozenset(("127.0.0.1", "localhost", "::1", "0.0.0.0", "*", ""))
_DEVICE = re.compile(r"(con|prn|aux|nul|com[0-9]|lpt[0-9])", re.IGNORECASE)


def _windows_long_name(text):
    """Expand an 8.3 short name when the path exists.

    ``PROGRA~1`` and ``Program Files`` are one directory. The expansion needs the
    object, so a short name for a path that does not exist stays as written; that
    is still one identity for one spelling, which is all the lock needs.
    """
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetLongPathNameW.argtypes = (wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD)
    kernel.GetLongPathNameW.restype = wintypes.DWORD
    buffer = ctypes.create_unicode_buffer(32768)
    written = kernel.GetLongPathNameW(text, buffer, 32768)
    return buffer.value if 0 < written < 32768 else text


def canonical_path(value):
    """Return one canonical spelling for a filesystem resource.

    Windows aliases that name one object: relative and drive-relative spellings,
    forward versus backward separators, mixed case, trailing separators, ``.`` and
    ``..`` segments, junctions and symlinks, the ``\\\\?\\`` extended-length and
    ``\\\\.\\`` device prefixes, and 8.3 short names.

    A relative path is refused rather than resolved. Controllers run in different
    directories, so resolving one would make the same argument name different
    resources -- exactly the aliasing bug this function exists to prevent.
    """
    if type(value) is not str or not value.strip():
        raise ResourceError("invalid resource path")
    text = value.strip()
    if os.name == "nt":
        text = text.replace("/", "\\")
        if text.startswith("\\\\?\\UNC\\"):
            text = "\\\\" + text[8:]
        elif text.startswith("\\\\?\\"):
            text = text[4:]
        elif text.startswith("\\\\.\\"):
            text = text[4:]
        drive, rest = os.path.splitdrive(text)
        if not drive or not rest.startswith("\\"):
            raise ResourceError("resource paths must be absolute and fully qualified")
        body = os.path.normpath(text)
        if len(body) > len(drive) + 1 and body.endswith("\\"):
            body = body.rstrip("\\")
        if _DEVICE.fullmatch(os.path.basename(body).split(".")[0] or ""):
            raise ResourceError("resource paths must not name a device")
        text = body
    else:
        if not os.path.isabs(text):
            raise ResourceError("resource paths must be absolute")
        text = os.path.normpath(text)
    try:
        resolved = os.path.realpath(text)
    except OSError:
        resolved = text
    if os.name == "nt":
        resolved = _windows_long_name(resolved)
    canonical = os.path.normcase(os.path.normpath(resolved))
    separator = "\\" if os.name == "nt" else "/"
    if len(canonical) > 1 and canonical.endswith(separator):
        canonical = canonical.rstrip(separator) or separator
    return canonical


def canonical_port(value):
    """Return one canonical automation port number.

    Every loopback spelling of a port is the same port: ``127.0.0.1:8765``,
    ``localhost:8765``, ``[::1]:8765``, ``tcp:127.0.0.1:8765``, ``tcp://...``,
    ``:8765`` and bare ``8765`` name one resource, because a wildcard bind and a
    loopback bind on one host cannot coexist. A non-loopback host is refused: the
    automation socket is a loopback facility, and accepting a remote spelling would
    silently widen the campaign's data boundary.
    """
    if type(value) is int and not isinstance(value, bool):
        number = value
    elif type(value) is str:
        text = value.strip()
        for prefix in ("tcp://", "tcp:"):
            if text.startswith(prefix):
                text = text[len(prefix):]
                break
        text = text.rstrip("/")
        if ":" in text.lstrip(":"):
            host, _, digits = text.rpartition(":")
            if host.strip("[]").lower() not in _LOOPBACK:
                raise ResourceError("automation endpoints must be loopback")
        else:
            digits = text.lstrip(":")
        if not digits.isdigit():
            raise ResourceError("invalid automation port")
        number = int(digits)
    else:
        raise ResourceError("invalid automation port")
    if not 1 <= number <= 65535:
        raise ResourceError("invalid automation port")
    return number


_LOCAL_LABELS = []


def local_machine_labels():
    """Every spelling that names this physical machine, lower-cased.

    An exclusive host reservation exists to take the whole laboratory VM for a
    quiet-host experiment, so ``localhost``, ``127.0.0.1``, the computer name, its
    fully qualified name and the Windows machine GUID must all resolve to one
    identity. Without that, a campaign could bypass another's exclusive reservation
    simply by naming the same machine differently.

    A label the registry cannot resolve is *not* assumed to be this host: it stays a
    distinct label, and the specification records that cross-host identity is not
    independently verifiable.
    """
    if _LOCAL_LABELS:
        return _LOCAL_LABELS[0]
    labels = set()
    try:
        labels.add(socket.gethostname().strip().lower().rstrip("."))
        labels.add(socket.getfqdn().strip().lower().rstrip("."))
    except OSError:
        pass
    if os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                r"SOFTWARE\Microsoft\Cryptography") as key:
                guid, _ = winreg.QueryValueEx(key, "MachineGuid")
            if type(guid) is str and guid.strip():
                labels.add(guid.strip().lower())
        except OSError:
            pass
    labels.discard("")
    _LOCAL_LABELS.append(frozenset(labels))
    return _LOCAL_LABELS[0]


def canonical_host(value):
    if value is None:
        return "local"
    if type(value) is not str:
        raise ResourceError("invalid host label")
    text = value.strip().lower().rstrip(".")
    if text in ("", "local", "this", "localhost", "127.0.0.1", "::1", "[::1]"):
        return "local"
    if text in local_machine_labels():
        return "local"
    if not _LABEL.fullmatch(text):
        raise ResourceError("invalid host label")
    return text


def _identity_host(value):
    return f"host:{canonical_host(value)}"


def _identity_port(value):
    return f"port:{canonical_port(value)}"


def _identity_pid(value):
    if type(value) is int and not isinstance(value, bool):
        number = value
    elif type(value) is str and value.strip().isdigit():
        number = int(value.strip())
    else:
        raise ResourceError("invalid process identity resource")
    if not 1 <= number < 2 ** 31:
        raise ResourceError("invalid process identity resource")
    return f"pid:{number}"


def _identity_path(value):
    return "path:" + sha256(canonical_path(value).encode("utf-8")).hexdigest()[:32]


#: ``kind -> (mode, identity function)``. The kind fixes the mode, so a caller
#: cannot declare a writable machine directory "shared" and bypass the lock.
#:
#: ``on-host`` is the shared participation every instance reservation declares, and
#: ``host`` is the exclusive reservation a quiet-host experiment takes. They share
#: the ``host:<label>`` identity, so an exclusive reservation and any other
#: campaign's running instances collide by the ordinary exclusive-versus-shared
#: rule rather than by a special case.
KINDS = {
    "host": ("exclusive", _identity_host),
    "on-host": ("shared", _identity_host),
    "port": ("exclusive", _identity_port),
    "relay": ("exclusive", _identity_port),
    "pid": ("exclusive", _identity_pid),
    "machine": ("exclusive", _identity_path),
    "disk": ("exclusive", _identity_path),
    "config": ("exclusive", _identity_path),
    "evidence": ("exclusive", _identity_path),
    "token": ("exclusive", _identity_path),
    "exe": ("shared", _identity_path),
    "rom": ("shared", _identity_path),
    "baseline": ("shared", _identity_path),
    "media": ("shared", _identity_path),
}


def parse_resource(name):
    """Split ``kind:value`` into ``(kind, value, mode, identity)``."""
    if type(name) is not str or not _NAME.fullmatch(name):
        raise ResourceError("invalid resource name")
    kind, _, value = name.partition(":")
    if kind not in KINDS:
        raise ResourceError("unsupported resource kind")
    mode, identify = KINDS[kind]
    return kind, value, mode, identify(value)


def normalize_resources(names):
    """Validate a resource list and return ``[(name, kind, mode, identity)]``.

    The result is sorted by identity, so the committed record and its audit trail
    never depend on the order a caller happened to list resources in.
    """
    if type(names) not in (list, tuple) or len(names) > MAX_RESOURCES:
        raise ResourceError("invalid resource list")
    parsed = []
    seen = set()
    for name in names:
        kind, _, mode, identity = parse_resource(name)
        if (identity, mode) in seen:
            raise ResourceError("duplicate resource")
        seen.add((identity, mode))
        parsed.append((name, kind, mode, identity))
    return sorted(parsed, key=lambda item: (item[3], item[2]))


# ---------------------------------------------------------------------------
# Records
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Campaign:
    id: str
    owner: str
    provider: str
    branch: str
    worktree: str
    purpose: str
    base_commit: str | None
    created_at: str


@dataclass(frozen=True, slots=True)
class Controller:
    id: str
    campaign: str
    label: str
    created_at: str
    revoked: bool


@dataclass(frozen=True, slots=True)
class Holder:
    """One campaign's claim on one resource."""

    resource: str
    identity: str
    mode: str
    campaign: str
    controller: str
    reservation: str
    acquired_at: str
    expires_at: str
    ttl_seconds: float


@dataclass(frozen=True, slots=True)
class Instance:
    name: str
    machine: str
    port: int
    token: str
    evidence: str
    disk: str | None
    state: str
    pid: int | None
    process_identity: str | None
    session: int | None
    launched_at: str | None
    stopped_at: str | None
    receipt: str | None
    #: SHA-256 of the one-shot ticket the controller minted for its launcher
    #: invocation. The launcher consumes it, so a replayed launcher command -- or a
    #: second launch of an instance already ``starting`` -- finds nothing to redeem.
    launch_ticket: str | None


@dataclass(frozen=True, slots=True)
class Reservation:
    id: str
    campaign: str
    controller: str
    kind: str
    purpose: str
    host: str
    created_at: str
    expires_at: str
    ttl_seconds: float
    resources: tuple[str, ...]
    instances: dict[str, Instance]


@dataclass(frozen=True, slots=True)
class LeaseView:
    """A holder plus its observed state. Reported, never authority."""

    holder: Holder
    status: str
    expired: bool
    owner: str
    descendants: str
    scope: str | None
    enumeration: str | None


_TOP_KEYS = frozenset(("schema_version", "config", "campaigns", "controllers",
                       "leases", "reservations", "releases", "takeovers"))
_CONFIG_KEYS = frozenset(("max_concurrent_instances",))
_CAMPAIGN_KEYS = frozenset(("id", "owner", "provider", "branch", "worktree", "purpose",
                            "base_commit", "created_at"))
_CONTROLLER_KEYS = frozenset(("id", "campaign", "label", "token_sha256", "created_at",
                              "revoked"))
_HOLDER_KEYS = frozenset(("resource", "identity", "mode", "campaign", "controller",
                          "reservation", "acquired_at", "expires_at", "ttl_seconds"))
_INSTANCE_KEYS = frozenset(("name", "machine", "port", "token", "evidence", "disk",
                            "state", "pid", "process_identity", "session",
                            "launched_at", "stopped_at", "receipt", "launch_ticket"))
_RESERVATION_KEYS = frozenset(("id", "campaign", "controller", "kind", "purpose", "host",
                               "created_at", "expires_at", "ttl_seconds", "resources",
                               "instances", "owner_pid", "owner_identity",
                               "owner_session"))


def _empty():
    return {"schema_version": SCHEMA_VERSION,
            "config": {"max_concurrent_instances": DEFAULT_MAX_CONCURRENT_INSTANCES},
            "campaigns": {}, "controllers": {}, "leases": {},
            "reservations": {}, "releases": [], "takeovers": []}


def _text(value, limit, label, *, optional=False):
    if value is None and optional:
        return None
    if type(value) is not str or not 0 < len(value) <= limit or not value.isprintable():
        raise ResourceError(f"invalid {label}")
    return value


def _identifier(value, pattern, label):
    if type(value) is not str or not pattern.fullmatch(value):
        raise ResourceError(f"invalid {label}")
    return value


def _ttl(value):
    if type(value) not in (int, float) or isinstance(value, bool):
        raise ResourceError("invalid lease duration")
    if not 0 < value <= MAX_TTL_SECONDS:
        raise ResourceError("lease duration out of range")
    return float(value)


def _valid_holder(record):
    return (type(record) is dict and set(record) == _HOLDER_KEYS
            and record["mode"] in ("exclusive", "shared")
            and type(record["ttl_seconds"]) in (int, float))


def _valid_instance(record):
    return (type(record) is dict and set(record) == _INSTANCE_KEYS
            and record["state"] in INSTANCE_STATES
            and (record["pid"] is None or type(record["pid"]) is int))


def _valid_reservation(record):
    return (type(record) is dict and set(record) == _RESERVATION_KEYS
            and record["kind"] in LAYOUTS
            and type(record["resources"]) is list
            and type(record["instances"]) is dict
            and all(_valid_instance(item) for item in record["instances"].values()))


def _load(path):
    if not path.exists():
        return _empty()
    with private_file(path) as stream:
        raw = stream.read(MAX_BYTES + 1)
    try:
        value = decode_json(raw, MAX_BYTES)
    except EventError:
        raise ResourceError("lab registry is unreadable") from None
    if type(value) is dict and value.get("schema_version") == 1:
        # Schema 2 adds the one-shot launch ticket. An older registry keeps every
        # ownership record; the added field is empty until the next launch.
        for reservation in value.get("reservations", {}).values():
            for instance in reservation.get("instances", {}).values():
                if type(instance) is dict:
                    instance.setdefault("launch_ticket", None)
        value["schema_version"] = SCHEMA_VERSION
    if (type(value) is not dict or set(value) != _TOP_KEYS
            or value["schema_version"] != SCHEMA_VERSION
            or type(value["config"]) is not dict or set(value["config"]) != _CONFIG_KEYS
            or type(value["campaigns"]) is not dict
            or type(value["controllers"]) is not dict
            or type(value["leases"]) is not dict
            or type(value["reservations"]) is not dict
            or type(value["releases"]) is not list
            or type(value["takeovers"]) is not list
            or len(value["campaigns"]) > MAX_CAMPAIGNS
            or len(value["controllers"]) > MAX_CONTROLLERS
            or len(value["reservations"]) > MAX_RESERVATIONS
            or len(value["leases"]) > MAX_LEASES
            or not all(type(holders) is list and len(holders) <= MAX_HOLDERS
                       and all(_valid_holder(item) for item in holders)
                       for holders in value["leases"].values())
            or not all(_valid_reservation(item) for item in value["reservations"].values())):
        raise ResourceError("lab registry is damaged or unsupported")
    return value


def _save(path, value):
    """Replace the registry atomically, so an interruption cannot empty it.

    The writer lock serialises cooperating controllers, but it does not survive the
    process being killed: truncating the real file and then writing it would leave
    every other campaign's ownership records in a half-written file. Instead the
    complete new state is written and flushed to a sibling temporary file, and an
    atomic rename replaces the registry. A reader therefore sees either the whole
    previous state or the whole committed state, never a prefix of one.

    Two Windows properties are relied on deliberately: the temporary file is created
    in the registry's own directory, because a rename across volumes is not atomic;
    and a reader holding the destination open without delete sharing can make the
    rename fail, so a bounded retry covers that transient contention rather than
    leaving a committed state stranded in the temporary file.
    """
    raw = encode_json(value)
    if len(raw) > MAX_BYTES:
        raise ResourceError("lab registry exceeds its size limit")
    temporary = path.with_name(f"{path.name}.{os.getpid()}.{secrets.token_hex(4)}.tmp")
    try:
        with private_file(temporary, write=True) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        last = None
        for attempt in range(20):
            try:
                os.replace(temporary, path)
                break
            except PermissionError as error:  # a reader holds it without delete share
                last = error
                time.sleep(0.01 * (attempt + 1))
        else:
            raise ResourceError("lab registry could not be replaced atomically") from last
    finally:
        if temporary.exists():
            try:
                temporary.unlink()
            except OSError:
                pass


def default_registry():
    """Operator-configurable location, deliberately outside every worktree."""
    configured = os.environ.get("DESKMATE_LAB_REGISTRY")
    if configured:
        return Path(configured)
    return Path.home() / "deskmate-lab" / "registry"


@contextmanager
def open_registry(directory=None, *, create=False, wait=5.0):
    """Open the exclusive writer lock for the lifetime of this block.

    ``storage_directory`` refuses a registry inside a Git working tree and on a
    non-fixed drive, so the registry cannot be committed or silently shared across
    hosts. The writer lock is an operating-system lock on a private file, which is
    what makes "decide, then write" a single atomic step across processes.
    """
    if not 0 <= wait <= MAX_LOCK_WAIT_SECONDS:
        raise ResourceError("invalid lock wait")
    root = storage_directory(directory or default_registry(), create=create)
    path = root / FILE
    deadline = time.monotonic() + wait
    entered = False
    while True:
        try:
            with journal_lock(root, write=True):
                if create and path.exists():
                    raise ResourceError("lab registry already exists")
                data = _load(path)
                if create:
                    _save(path, data)
                entered = True
                yield Registry(path, data)
            return
        except LockBusy:
            if entered or time.monotonic() >= deadline:
                raise RegistryBusy("lab registry is busy") from None
            time.sleep(0.02)


def current_claim():
    """Best-effort identity of the calling process, or None.

    Recorded for diagnosis, never as authority: a CLI invocation is a new process,
    so authority comes from the controller token and the recorded emulator
    instance.
    """
    try:
        claim = tree_claim()
    except OSError:
        return None
    return claim if claim is not None else None


class Registry:
    """Mutating view. Every mutation is written through to the private file."""

    def __init__(self, path, data):
        self._path = path
        self._data = data

    def _commit(self):
        _save(self._path, self._data)

    # ---- configuration -------------------------------------------------
    def config(self):
        return dict(self._data["config"])

    def set_config(self, *, max_concurrent_instances=None):
        if max_concurrent_instances is not None:
            if type(max_concurrent_instances) is not int:
                raise ResourceError("invalid concurrency limit")
            if not 1 <= max_concurrent_instances <= MAX_CONCURRENT_INSTANCES:
                raise ResourceError("concurrency limit out of range")
            self._data["config"]["max_concurrent_instances"] = max_concurrent_instances
        self._commit()
        return self.config()

    # ---- campaigns and controllers -------------------------------------
    def register_campaign(self, identifier, *, owner, provider, branch, worktree,
                          purpose, base_commit=None):
        identifier = _identifier(identifier, _CAMPAIGN, "campaign identity")
        if identifier in self._data["campaigns"]:
            raise ResourceError("campaign is already registered")
        if provider not in PROVIDERS:
            raise ResourceError("unsupported provider")
        if base_commit is not None and (type(base_commit) is not str
                                        or not _COMMIT.fullmatch(base_commit)):
            raise ResourceError("expected a full base commit")
        _identifier(branch, _BRANCH, "campaign branch")
        if type(worktree) is not str or not os.path.isabs(worktree):
            raise ResourceError("worktree locator must be absolute")
        if len(self._data["campaigns"]) + 1 > MAX_CAMPAIGNS:
            raise ResourceError("campaign limit reached")
        record = asdict(Campaign(identifier, _text(owner, 120, "owner"), provider, branch,
                                 worktree, _text(purpose, 240, "purpose"), base_commit,
                                 _stamp(utcnow())))
        self._data["campaigns"][identifier] = record
        self._commit()
        return Campaign(**record)

    def campaign(self, identifier):
        record = self._data["campaigns"].get(
            _identifier(identifier, _CAMPAIGN, "campaign identity"))
        return None if record is None else Campaign(**record)

    def campaigns(self):
        return [Campaign(**record) for record in
                sorted(self._data["campaigns"].values(), key=lambda item: item["created_at"])]

    def register_controller(self, campaign, *, label, token):
        """Record a controller and the digest of its capability token.

        Only the digest is stored, so the registry file does not yield a usable
        capability and a public receipt cannot leak one. The token is written once
        to a private file by the caller and never echoed.
        """
        identifier = _identifier(campaign, _CAMPAIGN, "campaign identity")
        if identifier not in self._data["campaigns"]:
            raise ResourceError("unknown campaign")
        if type(token) is not str or len(token) < 32:
            raise ResourceError("invalid controller token")
        if len(self._data["controllers"]) + 1 > MAX_CONTROLLERS:
            raise ResourceError("controller limit reached")
        digest = sha256(token.encode("utf-8")).hexdigest()
        if any(item["token_sha256"] == digest for item in self._data["controllers"].values()):
            raise ResourceError("controller token already registered")
        candidate = "ctl-" + secrets.token_hex(6)
        while candidate in self._data["controllers"]:
            candidate = "ctl-" + secrets.token_hex(6)
        record = {"id": candidate, "campaign": identifier,
                  "label": _text(label, 120, "controller label"),
                  "token_sha256": digest, "created_at": _stamp(utcnow()), "revoked": False}
        self._data["controllers"][candidate] = record
        self._commit()
        return Controller(candidate, identifier, record["label"], record["created_at"], False)

    def controller(self, identifier):
        record = self._data["controllers"].get(
            _identifier(identifier, _CONTROLLER, "controller identity"))
        if record is None:
            return None
        return Controller(record["id"], record["campaign"], record["label"],
                          record["created_at"], record["revoked"])

    def controllers(self, campaign=None):
        return [Controller(record["id"], record["campaign"], record["label"],
                           record["created_at"], record["revoked"])
                for record in sorted(self._data["controllers"].values(),
                                     key=lambda item: item["created_at"])
                if campaign is None or record["campaign"] == campaign]

    def revoke_controller(self, identifier, *, campaign, token):
        record = self._authenticate(campaign, identifier, token)
        record["revoked"] = True
        self._commit()

    def authenticate(self, campaign, controller, token):
        """Public spelling of :meth:`_authenticate`, for the launch path."""
        return self._authenticate(campaign, controller, token)

    def _authenticate(self, campaign, controller, token):
        """Prove ``(campaign, controller, token)`` before any mutation."""
        if type(token) is not str or not token:
            raise OwnershipError("a controller token is required")
        identifier = _identifier(controller, _CONTROLLER, "controller identity")
        record = self._data["controllers"].get(identifier)
        if record is None:
            raise OwnershipError("unknown controller")
        if record["campaign"] != _identifier(campaign, _CAMPAIGN, "campaign identity"):
            raise OwnershipError("controller does not belong to this campaign")
        if record["revoked"]:
            raise OwnershipError("controller token has been revoked")
        digest = sha256(token.encode("utf-8")).hexdigest()
        if not hmac.compare_digest(digest, record["token_sha256"]):
            raise OwnershipError("controller token does not match the registry")
        return record

    # ---- reservations --------------------------------------------------
    def _holders(self, identity):
        return self._data["leases"].get(identity, [])

    def _conflicts(self, identity, mode, reservation=None):
        """Return the first conflicting holder, or None.

        An exclusive claim conflicts with any other claim, including another
        reservation of the same campaign: a controller that holds two reservations
        must not silently lose one of them to the other. A shared claim conflicts
        only with an exclusive one, so several reservations may legitimately share
        host participation, read-only media and qualified executables. Two
        reservations that both declare a resource read-only therefore do not
        conflict: that is the point of a shared kind.
        """
        for holder in self._holders(identity):
            if reservation is not None and holder["reservation"] == reservation:
                continue
            if mode == "exclusive" or holder["mode"] == "exclusive":
                return holder
        return None

    def _instance_resources(self, spec, host):
        """Derive the exclusive resources one emulator instance needs."""
        name = _identifier(spec.get("name"), _CAMPAIGN, "instance name")
        machine = spec.get("machine")
        if type(machine) is not str or not os.path.isabs(machine):
            raise ResourceError("instance machine directory must be absolute")
        canonical_path(machine)
        port = canonical_port(spec.get("port"))
        evidence = spec.get("evidence")
        if type(evidence) is not str or not os.path.isabs(evidence):
            raise ResourceError("instance evidence directory must be absolute")
        canonical_path(evidence)
        disk = spec.get("disk")
        if disk is not None and (type(disk) is not str or not os.path.isabs(disk)):
            raise ResourceError("instance disk must be an absolute path")
        token = os.path.join(machine, "automation.token")
        instance = Instance(name, machine, port, token, os.path.join(evidence, name), disk,
                            "reserved", None, None, None, None, None, None, None)
        resources = [f"machine:{machine}",
                     f"config:{os.path.join(machine, '86box.cfg')}",
                     f"token:{token}",
                     f"port:{port}",
                     f"evidence:{instance.evidence}"]
        if disk is not None:
            resources.append(f"disk:{disk}")
        return instance, resources

    def _active_instances(self):
        return sum(1 for reservation in self._data["reservations"].values()
                   for instance in reservation["instances"].values()
                   if instance["state"] in ACTIVE_INSTANCE_STATES)

    def reserve(self, campaign, controller, token, *, resources=(), instances=(),
                kind="resources", purpose, ttl_seconds=DEFAULT_TTL_SECONDS,
                host=None, now=None):
        """Acquire every resource of one reservation atomically.

        Every identity is validated, every conflict is collected and every bound is
        checked before anything is mutated, so a rejected reservation leaves the
        registry byte-identical and cannot leave a partial hold behind.
        """
        record = self._authenticate(campaign, controller, token)
        campaign = record["campaign"]
        controller = record["id"]
        purpose = _text(purpose, 240, "reservation purpose")
        if kind not in LAYOUTS:
            raise ResourceError("unsupported reservation layout")
        ttl = _ttl(ttl_seconds)
        host_label = canonical_host(host)
        now = now or utcnow()

        virtual = {}
        derived = list(resources)
        if kind == "instances":
            if type(instances) not in (list, tuple) or not instances:
                raise ResourceError("an instance reservation requires at least one instance")
            if len(instances) > MAX_INSTANCES:
                raise ResourceError("too many instances in one reservation")
            for spec in instances:
                if type(spec) is not dict:
                    raise ResourceError("invalid instance specification")
                instance, needed = self._instance_resources(spec, host_label)
                if instance.name in virtual:
                    raise ResourceError("duplicate instance name")
                virtual[instance.name] = instance
                derived.extend(needed)
            # One shared host participation per reservation, not per instance: the
            # two instances of a telecommunications campaign are still one campaign
            # on one host, and a duplicate identity would be refused.
            derived.append(f"on-host:{host_label}")
            limit = self._data["config"]["max_concurrent_instances"]
            if self._active_instances() + len(virtual) > limit:
                raise ResourceError(
                    f"the concurrent emulator limit of {limit} would be exceeded; "
                    "raise it deliberately with 'lab config set'")
        elif instances:
            raise ResourceError(f"a {kind} reservation owns no emulator instances")
        if kind == "exclusive-host" and not derived:
            derived.append(f"host:{host_label}")

        names = normalize_resources(derived)
        if len(names) > MAX_RESOURCES:
            raise ResourceError("too many resources in one reservation")
        # Overlap and aliasing are checked against this reservation *and* every
        # existing holder: two campaigns reserving a directory and its subdirectory
        # would otherwise both look exclusive while one can clobber the other.
        existing = []
        for holders in self._data["leases"].values():
            for holder in holders:
                holder_kind, _, holder_mode, holder_identity = parse_resource(
                    holder["resource"])
                existing.append((holder["resource"], holder_kind, holder_mode,
                                 holder_identity))
        _refuse_overlapping_paths(list(names), external=existing)
        conflicts = [(name, holder) for name, _, mode, identity in names
                     for holder in [self._conflicts(identity, mode)]
                     if holder is not None]
        if conflicts:
            raise LeaseConflict("resource is already owned: " + ", ".join(
                f"{name} by {holder['campaign']} ({holder['mode']})"
                for name, holder in conflicts))
        if len(self._data["reservations"]) + 1 > MAX_RESERVATIONS:
            raise ResourceError("reservation limit reached")
        prospective = {identity for _, _, _, identity in names}
        if len(prospective | set(self._data["leases"])) > MAX_LEASES:
            raise ResourceError("lease limit reached")
        for _, _, _, identity in names:
            if len(self._holders(identity)) + 1 > MAX_HOLDERS:
                raise ResourceError("lease holder limit reached")

        reservation_id = "res-" + secrets.token_hex(6)
        while reservation_id in self._data["reservations"]:
            reservation_id = "res-" + secrets.token_hex(6)
        acquired = _stamp(now)
        expires = _stamp(now + timedelta(seconds=ttl))
        for name, _, mode, identity in names:
            holders = self._data["leases"].setdefault(identity, [])
            # Ownership is per reservation, never per controller. Pruning by
            # campaign/controller would let a campaign's second reservation replace
            # the first one's hold on a shared identity, and would let an exclusive
            # hold change hands silently between the same controller's reservations.
            holders[:] = [item for item in holders
                          if item["reservation"] != reservation_id]
            holders.append({"resource": name, "identity": identity, "mode": mode,
                            "campaign": campaign, "controller": controller,
                            "reservation": reservation_id, "acquired_at": acquired,
                            "expires_at": expires, "ttl_seconds": ttl})
        claim = current_claim() or {}
        self._data["reservations"][reservation_id] = {
            "id": reservation_id, "campaign": campaign, "controller": controller,
            "kind": kind, "purpose": purpose, "host": host_label, "created_at": acquired,
            "expires_at": expires, "ttl_seconds": ttl,
            "resources": [name for name, _, _, _ in names],
            "instances": {name: asdict(item) for name, item in virtual.items()},
            "owner_pid": claim.get("pid"), "owner_identity": claim.get("identity"),
            "owner_session": claim.get("session"),
        }
        self._commit()
        return self.reservation(reservation_id, now=now)

    def reservation(self, identifier, *, now=None):
        record = self._data["reservations"].get(identifier)
        if record is None:
            return None
        return Reservation(record["id"], record["campaign"], record["controller"],
                           record["kind"], record["purpose"], record["host"],
                           record["created_at"], record["expires_at"], record["ttl_seconds"],
                           tuple(record["resources"]),
                           {name: Instance(**item) for name, item in record["instances"].items()})

    def reservations(self, *, campaign=None, now=None):
        return [item for item in
                (self.reservation(key, now=now) for key in sorted(self._data["reservations"]))
                if item is not None and (campaign is None or item.campaign == campaign)]

    def renew(self, identifier, *, campaign, controller, token, ttl_seconds, now=None):
        record = self._authenticate(campaign, controller, token)
        entry = self._data["reservations"].get(identifier)
        if entry is None:
            raise ResourceError("unknown reservation")
        if (entry["campaign"], entry["controller"]) != (record["campaign"], record["id"]):
            raise OwnershipError("only the recorded controller may renew this reservation")
        ttl = _ttl(ttl_seconds)
        now = now or utcnow()
        expires = _stamp(now + timedelta(seconds=ttl))
        entry["expires_at"] = expires
        entry["ttl_seconds"] = ttl
        for name in entry["resources"]:
            _, _, _, identity = parse_resource(name)
            for holder in self._holders(identity):
                if holder["reservation"] == identifier:
                    holder["expires_at"] = expires
                    holder["ttl_seconds"] = ttl
        self._commit()
        return self.reservation(identifier, now=now)

    # ---- observation ---------------------------------------------------
    def _claim_of(self, reservation):
        """The claim that best represents who is using a reservation.

        A live emulator instance is a better witness than the controller process
        that reserved it, which for a CLI invocation has already exited.
        """
        entry = self._data["reservations"].get(reservation)
        if entry is None:
            return {"pid": None, "identity": None}
        for item in sorted(entry["instances"].values(), key=lambda row: row["name"]):
            if item["pid"] is not None and item["process_identity"] is not None \
                    and item["state"] in ACTIVE_INSTANCE_STATES:
                claim = {"pid": item["pid"], "identity": item["process_identity"]}
                if item["session"] is not None:
                    claim["session"] = item["session"]
                return claim
        if entry["owner_pid"] is not None and entry["owner_identity"] is not None:
            claim = {"pid": entry["owner_pid"], "identity": entry["owner_identity"]}
            if entry["owner_session"] is not None:
                claim["session"] = entry["owner_session"]
            return claim
        return {"pid": None, "identity": None}

    def holds(self, reservation):
        """The lease records of one reservation, with no process observation.

        A caller that only needs to know what a reservation currently holds -- an
        admission gate, for instance -- must not make the registry sample any
        process tree. :meth:`lease_views` may scan an expired lease's owner to
        classify it, which is the right thing for diagnosis and the wrong thing for
        a decision this one can make from the records alone.
        """
        return tuple(Holder(**item) for item in self._holders_of(reservation))

    def lease_views(self, *, now=None, tree=tree_state, campaign=None):
        """Report every holder with an observed state, never authority.

        ``live``
            Not expired, whatever the process observation says. A holder that has
            not expired may still be working from an unreachable session.
        ``stale``
            Expired, but the owner or one of its descendants is observed alive, so
            the resource is probably still in use past its lease.
        ``abandoned``
            Expired and positively stopped, with no descendant observed alive. The
            owner is gone; descendants that cannot be observed are reported in
            ``descendants`` and still need an explicit confirmation to recover.
            The only state recovery may act on.
        ``uncertain``
            Expired, but whether the owner is alive could not be determined. Never
            reclaimed automatically.

        A lease that has not expired is not sampled: its status is ``live`` because
        nothing else would be true, and the expensive process scan is reserved for
        the case where it decides something.
        """
        now = now or utcnow()
        views = []
        for identity, holders in sorted(self._data["leases"].items()):
            for holder in holders:
                if campaign is not None and holder["campaign"] != campaign:
                    continue
                expired = now >= _parse(holder["expires_at"])
                # A process scan is bounded but not free, so it is only taken when
                # it changes the decision. A live lease is reported live whatever
                # the observation would say, and its owner is marked not-sampled
                # rather than guessed.
                if expired:
                    observed = tree(self._claim_of(holder["reservation"]))
                    if observed.get("owner") == "alive":
                        status = "stale"
                    elif observed.get("descendants") == "alive":
                        status = "stale"
                    elif observed.get("owner") in OWNER_GONE:
                        status = "abandoned"
                    else:
                        status = "uncertain"
                else:
                    observed = {"owner": "not-sampled", "descendants": "not-sampled",
                                "scope": None, "enumeration": None}
                    status = "live"
                views.append(LeaseView(
                    Holder(holder["resource"], holder["identity"], holder["mode"],
                           holder["campaign"], holder["controller"], holder["reservation"],
                           holder["acquired_at"], holder["expires_at"], holder["ttl_seconds"]),
                    status, expired, str(observed.get("owner")),
                    str(observed.get("descendants")), observed.get("scope"),
                    observed.get("enumeration")))
        return views

    def instance_status(self, reservation, name, *, probe=verify_process):
        entry = self._data["reservations"].get(reservation)
        if entry is None:
            raise ResourceError("unknown reservation")
        item = entry["instances"].get(name)
        if item is None:
            raise ResourceError("unknown instance")
        process = None
        if item["pid"] is not None and item["process_identity"] is not None:
            process = probe(item["pid"], item["process_identity"])
        return {"name": name, "state": item["state"], "port": item["port"],
                "process": process, "launched_at": item["launched_at"],
                "stopped_at": item["stopped_at"], "receipt": item["receipt"],
                "pid": item["pid"], "process_identity": item["process_identity"],
                "machine": item["machine"], "token": item["token"],
                "evidence": item["evidence"]}

    # ---- instance lifecycle -------------------------------------------
    def mark_instance(self, reservation, name, state, *, campaign, controller, token,
                      pid=None, process_identity=None, session=None, receipt=None,
                      launch_ticket=None, now=None):
        record = self._authenticate(campaign, controller, token)
        entry = self._data["reservations"].get(reservation)
        if entry is None:
            raise ResourceError("unknown reservation")
        if (entry["campaign"], entry["controller"]) != (record["campaign"], record["id"]):
            raise OwnershipError("only the recorded controller may change this instance")
        item = entry["instances"].get(name)
        if item is None:
            raise ResourceError("unknown instance")
        if state not in _TRANSITIONS[item["state"]]:
            raise ResourceError(f"instance cannot move from {item['state']} to {state}")
        if pid is not None:
            if type(pid) is not int or not 1 <= pid < 2 ** 31:
                raise ResourceError("invalid instance PID")
        if session is not None and (type(session) is not int or session < 0):
            raise ResourceError("invalid session identifier")
        if process_identity is not None:
            _text(process_identity, 128, "process identity")
        now = now or utcnow()
        item["state"] = state
        if pid is not None:
            item["pid"] = pid
        if process_identity is not None:
            item["process_identity"] = process_identity
        if session is not None:
            item["session"] = session
        if receipt is not None:
            item["receipt"] = _text(receipt, 260, "receipt locator")
        if launch_ticket is not None:
            item["launch_ticket"] = _text(launch_ticket, 64, "launch ticket")
        if state == "running":
            item["launched_at"] = _stamp(now)
        if state in ("stopped", "failed"):
            item["stopped_at"] = _stamp(now)
        self._commit()
        return Instance(**item)

    def consume_launch_ticket(self, reservation, name, ticket):
        """Redeem the one-shot ticket that authorises one launcher invocation.

        The launcher must not carry a controller token: that capability stays in the
        controller's private file. Instead the authenticated controller mints a
        ticket, the registry stores only its digest, and the launcher spends it
        before spawning. A replayed launcher command finds it spent, and an instance
        that is not ``starting`` cannot be launched at all, so two launchers cannot
        start one instance twice.
        """
        if type(ticket) is not str or len(ticket) < 24:
            raise OwnershipError("a launch ticket is required")
        entry = self._data["reservations"].get(reservation)
        if entry is None:
            raise ResourceError("unknown reservation")
        item = entry["instances"].get(name)
        if item is None:
            raise ResourceError("unknown instance in reservation")
        if item["state"] != "starting":
            raise ResourceError(f"instance is {item['state']}, not launching")
        stored = item["launch_ticket"]
        if not stored:
            raise ResourceError("launch ticket was already spent or never minted")
        if not hmac.compare_digest(sha256(ticket.encode("utf-8")).hexdigest(), stored):
            raise OwnershipError("launch ticket does not match this instance")
        item["launch_ticket"] = None
        self._commit()
        return {"reservation": reservation, "instance": name}

    # ---- release -------------------------------------------------------
    def _holders_of(self, reservation):
        return [holder for holders in self._data["leases"].values()
                for holder in holders if holder["reservation"] == reservation]

    def _verify_stopped(self, entry, *, probe, tree, require_descendants_stopped,
                        attest_stopped=False):
        verdicts = []
        blocked = []
        for name, item in sorted(entry["instances"].items()):
            if item["pid"] is None or item["process_identity"] is None:
                # A reserved instance was never started, and ``failed`` means the
                # launcher recorded a refusal before a process existed, so neither
                # needs a process verdict. ``starting``, ``running`` and ``uncertain`` may
                # all have a live process the registry cannot see: they keep their
                # resources until something positively proves that process gone.
                if item["state"] in ("starting", "running", "uncertain"):
                    if attest_stopped:
                        # An explicit operator attestation, recorded as such. The
                        # registry is not guessing: it is preserving the decision,
                        # the reason and the absence of proof in the release record.
                        verdicts.append({"name": name, "process": "attested-stopped",
                                         "descendants": "unknown", "scope": None,
                                         "identity": None, "attested": True})
                        continue
                    blocked.append(f"{name}: {item['state']} without a recorded process "
                                    "identity; verify the process before releasing")
                continue
            claim = {"pid": item["pid"], "identity": item["process_identity"]}
            if item["session"] is not None:
                claim["session"] = item["session"]
            verdict = probe(item["pid"], item["process_identity"])
            observed = tree(claim)
            if verdict not in OWNER_GONE:
                blocked.append(f"{name}: instance process is {verdict}")
            elif observed.get("descendants") == "alive":
                blocked.append(f"{name}: a descendant of the instance is still alive")
            elif require_descendants_stopped and observed.get("descendants") != "stopped":
                blocked.append(f"{name}: descendants cannot be proven stopped")
            else:
                verdicts.append({"name": name, "process": verdict,
                                 "descendants": observed.get("descendants"),
                                 "scope": observed.get("scope"),
                                 "identity": item["process_identity"]})
        return verdicts, blocked

    def release(self, reservation, *, campaign, controller, token, reason,
                require_descendants_stopped=False, attest_stopped=False,
                probe=verify_process, tree=tree_state, now=None):
        """Release a reservation after verifying every instance has stopped.

        Ownership mismatch is refused: the caller must present the campaign, the
        controller and the token that prove it is the recorded owner. A live or
        unverified instance blocks the release, so a resource is never handed to
        another campaign while an emulator may still be writing its image.

        The recorded instance process must be positively gone, and an *observed*
        live descendant blocks the release. A descendant that cannot be observed is
        recorded as a limitation rather than as success: on Windows the parent chain
        cannot prove absence, and the emulator is a leaf process, so demanding
        descendant proof unconditionally would refuse every legitimate release on
        this host. ``require_descendants_stopped`` asks for the stricter guarantee
        where the platform can give it.
        """
        record = self._authenticate(campaign, controller, token)
        entry = self._data["reservations"].get(reservation)
        if entry is None:
            raise ResourceError("unknown reservation")
        if (entry["campaign"], entry["controller"]) != (record["campaign"], record["id"]):
            raise OwnershipError("only the recorded controller may release this reservation")
        reason = _text(reason, 240, "release reason")
        now = now or utcnow()
        verdicts, blocked = self._verify_stopped(
            entry, probe=probe, tree=tree,
            require_descendants_stopped=require_descendants_stopped,
            attest_stopped=attest_stopped)
        if blocked:
            raise ResourceError("refusing to release: " + "; ".join(blocked))
        for holder in self._holders_of(reservation):
            holders = self._data["leases"].get(holder["identity"], [])
            holders[:] = [item for item in holders if item["reservation"] != reservation]
            if not holders:
                del self._data["leases"][holder["identity"]]
        resources = tuple(entry["resources"])
        del self._data["reservations"][reservation]
        self._data["releases"].append({
            "reservation": reservation, "campaign": entry["campaign"],
            "controller": entry["controller"], "kind": entry["kind"], "reason": reason,
            "released_at": _stamp(now), "resources": list(resources),
            "instances": verdicts,
            "attested": bool(attest_stopped),
        })
        self._data["releases"] = self._data["releases"][-MAX_HISTORY:]
        self._commit()
        return {"reservation": reservation, "released_at": _stamp(now),
                "resources": list(resources), "instances": verdicts}

    def release_resource(self, resource, *, campaign, controller, token, reason,
                         reservation=None, now=None):
        """Release one resource that no active instance of its reservation needs.

        The hold is selected by reservation, not by campaign: a controller with two
        reservations must name which one it is giving up rather than have the
        registry guess. An instance that is starting, running or of uncertain
        disposition blocks it, exactly as it blocks a whole-reservation release.
        """
        record = self._authenticate(campaign, controller, token)
        _, _, mode, identity = parse_resource(resource)
        holders = self._data["leases"].get(identity, [])
        mine = [item for item in holders if item["mode"] == mode
                and (item["campaign"], item["controller"]) == (record["campaign"], record["id"])
                and (reservation is None or item["reservation"] == reservation)]
        if not mine:
            raise OwnershipError("this controller does not own that resource")
        if len(mine) > 1:
            raise ResourceError("this resource is held by more than one of your reservations; "
                                "name one with --reservation")
        holder = mine[0]
        entry = self._data["reservations"].get(holder["reservation"])
        if entry is not None:
            for item in entry["instances"].values():
                if item["state"] in ACTIVE_INSTANCE_STATES:
                    raise ResourceError("an active instance in this reservation depends "
                                        "on that resource")
        holders[:] = [item for item in holders if item is not holder]
        if not holders:
            del self._data["leases"][identity]
        if entry is not None:
            entry["resources"] = [name for name in entry["resources"]
                                  if name != holder["resource"]]
            if not entry["resources"] and not entry["instances"]:
                del self._data["reservations"][holder["reservation"]]
        released_at = _stamp(now or utcnow())
        self._data["releases"].append({
            "reservation": holder["reservation"], "campaign": record["campaign"],
            "controller": record["id"], "kind": "resource", "resource": resource,
            "mode": mode, "reason": _text(reason, 240, "release reason"),
            "released_at": released_at, "resources": [resource], "instances": [],
        })
        self._data["releases"] = self._data["releases"][-MAX_HISTORY:]
        self._commit()
        return {"resource": resource, "released_at": released_at}

    # ---- diagnosis and ordered recovery --------------------------------
    def diagnose(self, *, reservation=None, resource=None, now=None, tree=tree_state):
        """Explain what a controller may and may not do next.

        This is the command an interrupted campaign runs. It never mutates, and it
        names the exact precondition that blocks recovery instead of guessing.
        """
        now = now or utcnow()
        views = self.lease_views(now=now, tree=tree)
        if reservation is not None:
            if reservation not in self._data["reservations"]:
                raise ResourceError("unknown reservation")
            views = [view for view in views if view.holder.reservation == reservation]
        if resource is not None:
            _, _, _, identity = parse_resource(resource)
            views = [view for view in views if view.holder.identity == identity]
        report = []
        for view in views:
            entry = self._data["reservations"].get(view.holder.reservation)
            blockers = []
            if not view.expired:
                blockers.append("lease has not expired")
            if view.status == "stale":
                blockers.append("owner or a descendant is still observed alive")
            elif view.status == "uncertain":
                blockers.append("ownership cannot be determined from this process")
            elif view.descendants != "stopped":
                blockers.append("descendants cannot be proven stopped; recovery needs "
                                "--confirm-descendants-stopped")
            report.append({
                "resource": view.holder.resource,
                "mode": view.holder.mode,
                "owner": view.holder.campaign,
                "controller": view.holder.controller,
                "reservation": view.holder.reservation,
                "acquired_at": view.holder.acquired_at,
                "expires_at": view.holder.expires_at,
                "status": view.status,
                "expired": view.expired,
                "process": view.owner,
                "descendants": view.descendants,
                "scope": view.scope,
                "enumeration": view.enumeration,
                "recoverable": view.status == "abandoned",
                "blockers": blockers,
                "instances": ([] if entry is None else [
                    {"name": name, "state": item["state"], "port": item["port"],
                     "has_process": item["pid"] is not None}
                    for name, item in sorted(entry["instances"].items())]),
            })
        return {"generated_at_utc": _stamp(now), "resources": report,
                "stale": sorted({item["resource"] for item in report
                                 if item["status"] in STALE_STATES}),
                "concurrent_emulator_limit": self._data["config"]["max_concurrent_instances"]}

    def recover(self, resource, *, campaign, controller, token, operator_reason,
                confirm_descendants_stopped=False, ttl_seconds=DEFAULT_TTL_SECONDS,
                probe=verify_process, tree=tree_state, now=None):
        """Take over one abandoned resource after independent verification.

        Refusals, in order: the caller is not an authenticated controller; the
        caller already owns the resource; there is no lease; the lease has not
        expired; the previous owner is not positively stopped; a descendant is alive
        or cannot be proven stopped without an explicit confirmation; an emulator
        instance of the previous reservation is still running. Nothing is taken over
        on an ambiguous observation, and unrelated leases are never touched.
        """
        record = self._authenticate(campaign, controller, token)
        reason = _text(operator_reason, 240, "operator reason")
        if not reason.strip():
            raise ResourceError("operator reason must not be blank")
        _, _, mode, identity = parse_resource(resource)
        name = resource
        holders = self._data["leases"].get(identity, [])
        if any(item["mode"] == mode and (item["campaign"], item["controller"])
               == (record["campaign"], record["id"]) for item in holders):
            raise ResourceError("this controller already owns that resource")
        others = [item for item in holders if item["mode"] == mode]
        if not others:
            raise ResourceError("no lease to recover")
        now = now or utcnow()
        recovered = []
        for holder in others:
            if now < _parse(holder["expires_at"]):
                raise ResourceError("lease has not expired; wait or coordinate with the owner")
            entry = self._data["reservations"].get(holder["reservation"])
            instances = [] if entry is None else sorted(entry["instances"].values(),
                                                        key=lambda item: item["name"])
            observed = tree(self._claim_of(holder["reservation"]))
            if observed.get("owner") not in OWNER_GONE:
                raise ResourceError("previous owner process is not positively stopped")
            descendants = observed.get("descendants")
            if descendants == "alive":
                raise ResourceError("a descendant of the previous owner is still running")
            if descendants != "stopped" and not confirm_descendants_stopped:
                raise ResourceError("descendants cannot be proven stopped; confirm explicitly")
            unresolved = [f"{item['name']}: {item['state']} without a recorded process "
                          "identity" for item in instances
                          if item["pid"] is None and item["state"]
                          in ("starting", "running", "uncertain")]
            if unresolved:
                # The controller exiting is not evidence that its emulator stopped.
                # Recovery must not take a directory a possibly live process is
                # still writing.
                raise ResourceError("an instance of the previous reservation may still be "
                                    "running: " + "; ".join(unresolved))
            running = [f"{item['name']}: {probe(item['pid'], item['process_identity'])}"
                       for item in instances
                       if item["pid"] is not None and item["process_identity"] is not None
                       and probe(item["pid"], item["process_identity"]) not in OWNER_GONE]
            if running:
                raise ResourceError("an emulator instance is still running: "
                                    + "; ".join(running))
            recovered.append(holder)
        if len(self._data["takeovers"]) + len(recovered) > MAX_HISTORY:
            raise ResourceError("takeover record limit reached")
        ttl = _ttl(ttl_seconds)
        if len(self._data["reservations"]) + 1 > MAX_RESERVATIONS:
            raise ResourceError("reservation limit reached")
        reservation_id = "res-" + secrets.token_hex(6)
        while reservation_id in self._data["reservations"]:
            reservation_id = "res-" + secrets.token_hex(6)
        for holder in recovered:
            self._data["takeovers"].append({
                "resource": holder["resource"], "identity": holder["identity"],
                "mode": holder["mode"], "previous_campaign": holder["campaign"],
                "previous_controller": holder["controller"],
                "previous_reservation": holder["reservation"],
                "previous_expires_at": holder["expires_at"],
                "new_campaign": record["campaign"], "new_controller": record["id"],
                "new_reservation": reservation_id, "reason": reason,
                "descendants_confirmed": bool(confirm_descendants_stopped),
                "taken_at": _stamp(now),
            })
            holders.remove(holder)
        # The recovered resource must end up owned, or the takeover would only
        # have made it free for anyone -- including the interrupted campaign's
        # next accidental launch.
        holders.append({"resource": name, "identity": identity, "mode": mode,
                        "campaign": record["campaign"], "controller": record["id"],
                        "reservation": reservation_id, "acquired_at": _stamp(now),
                        "expires_at": _stamp(now + timedelta(seconds=ttl)),
                        "ttl_seconds": ttl})
        claim = current_claim() or {}
        self._data["reservations"][reservation_id] = {
            "id": reservation_id, "campaign": record["campaign"],
            "controller": record["id"], "kind": "resources",
            "purpose": ("recovered: " + reason)[:240], "host": canonical_host(None),
            "created_at": _stamp(now),
            "expires_at": _stamp(now + timedelta(seconds=ttl)), "ttl_seconds": ttl,
            "resources": [name], "instances": {},
            "owner_pid": claim.get("pid"), "owner_identity": claim.get("identity"),
            "owner_session": claim.get("session"),
        }
        self._data["takeovers"] = self._data["takeovers"][-MAX_HISTORY:]
        self._commit()
        return {"resource": name, "reservation": reservation_id,
                "recovered_at": _stamp(now),
                "previous": [{"campaign": item["campaign"], "controller": item["controller"]}
                             for item in recovered]}

    def takeovers(self):
        return list(self._data["takeovers"])

    def releases(self):
        return list(self._data["releases"])

    # ---- projections ---------------------------------------------------
    def allocations(self, *, include_private=False, now=None, tree=tree_state):
        """Report every allocation. Private locators only with ``include_private``.

        The default projection is safe for a public receipt or a log: it carries
        campaign identities, purposes, ports and states, but no machine paths, no
        evidence directories and no tokens.
        """
        now = now or utcnow()
        by_reservation = {}
        for view in self.lease_views(now=now, tree=tree):
            by_reservation.setdefault(view.holder.reservation, []).append(view)
        reservations = []
        for entry in self.reservations(now=now):
            instances = []
            for name, item in sorted(entry.instances.items()):
                row = {"name": name, "state": item.state, "port": item.port,
                       "has_process": item.pid is not None,
                       "launched_at": item.launched_at, "stopped_at": item.stopped_at}
                if include_private:
                    row.update({"machine": item.machine, "token": item.token,
                                "evidence": item.evidence, "pid": item.pid,
                                "process_identity": item.process_identity,
                                "receipt": item.receipt})
                instances.append(row)
            resources = []
            for view in by_reservation.get(entry.id, []):
                row = {"resource": public_resource_name(view.holder.resource,
                                                        view.holder.identity),
                       "mode": view.holder.mode,
                       "status": view.status, "expires_at": view.holder.expires_at}
                if include_private:
                    row.update({"resource": view.holder.resource,
                                "identity": view.holder.identity,
                                "process": view.owner, "descendants": view.descendants})
                resources.append(row)
            item = {"reservation": entry.id, "campaign": entry.campaign,
                    "controller": entry.controller, "kind": entry.kind,
                    "purpose": entry.purpose, "host": entry.host,
                    "created_at": entry.created_at, "expires_at": entry.expires_at,
                    "expired": now >= _parse(entry.expires_at),
                    "instances": instances, "resources": resources}
            if include_private:
                item["resource_names"] = list(entry.resources)
            reservations.append(item)
        return {
            "schema_version": SCHEMA_VERSION,
            "generated_at_utc": _stamp(now),
            "config": self.config(),
            "campaigns": [{"id": item.id, "owner": item.owner, "provider": item.provider,
                           "branch": item.branch, "purpose": item.purpose,
                           "created_at": item.created_at}
                          for item in self.campaigns()],
            "controllers": [{"id": item.id, "campaign": item.campaign,
                             "label": item.label, "revoked": item.revoked}
                            for item in self.controllers()],
            "reservations": reservations,
            "active_instances": self._active_instances(),
            "stale": sorted({public_resource_name(view.holder.resource, view.holder.identity)
                             for view in self.lease_views(now=now, tree=tree)
                             if view.status in STALE_STATES}),
            "takeover_count": len(self._data["takeovers"]),
            "release_count": len(self._data["releases"]),
        }


def probe_port(port, *, host="127.0.0.1"):
    """Advisory availability check for an automation port. Never authority.

    The probe binds **loopback explicitly**; it never binds a wildcard address, so
    probing cannot itself occupy or expose an interface the campaign does not own.
    A wildcard listener is still detected, because a wildcard bind occupies loopback
    too. The residual is the opposite case: a listener bound only to another
    interface would not be seen here, and 86Box binds loopback, so that residual is
    recorded rather than specialised for.

    A successful probe says only that nothing was listening at that instant. The
    emulator binds later, so a non-cooperating process can still win the race; the
    launch path treats this as a hint and proves its own listener with the
    authenticated automation handshake in :mod:`deskmate_formats.lab.launch`.
    """
    number = canonical_port(port)
    if host == "::1":
        family = socket.AF_INET6
    elif host == "127.0.0.1":
        family = socket.AF_INET
    else:
        raise ResourceError("an automation probe must bind loopback")
    try:
        _bind_loopback(number, family)
    except OSError:
        return False
    return True


def _bind_loopback(number, family):
    """Bind one probe socket to a literal loopback address.

    The bind sites take no caller-supplied host at all: the refusal guard runs
    before this helper is reached, and the helper's arguments are a port number and
    a socket family. Keeping the computed host out of the bind site's scope is what
    makes the static path unambiguous -- the address is always a literal, never a
    value that could have come from a caller.
    """
    with socket.socket(family, socket.SOCK_STREAM) as probe:
        if family == socket.AF_INET6:
            probe.bind(("::1", number))
        else:
            probe.bind(("127.0.0.1", number))


def _path_value(name):
    """The canonical path behind a path-kind resource name, or None."""
    kind, _, value = name.partition(":")
    if KINDS.get(kind, (None, None))[1] is not _identity_path:
        return None
    return canonical_path(value)


def _file_key(path):
    """A stable identity for an existing file, to catch hardlink aliases.

    ``realpath`` folds junctions, 8.3 names and case but not hardlinks, so two
    spellings of one file can otherwise look like two resources. NTFS reports a
    file index through ``st_ino``, which is what this compares.
    """
    try:
        information = os.stat(path, follow_symlinks=True)
    except OSError:
        return None
    # A file index of zero means the platform did not report one; comparing those
    # would make two unrelated paths look like one file.
    if not information.st_ino:
        return None
    return (information.st_dev, information.st_ino)


def _refuse_overlapping_paths(entries, external=()):
    """Refuse exclusive paths that contain one another or alias one file.

    The registry cannot know which files a guest will write, so it fails
    conservatively: a writable directory nested inside another writable directory is
    refused, because the outer holder can clobber the inner one's image. Two
    spellings of one existing file are refused for the same reason. Read-only kinds
    are exempt -- sharing a ROM set or an executable is the point of a shared kind.

    ``external`` holds resources other reservations already lease. Only strict
    containment is checked against them: an equal identity is a lease conflict and
    is reported as one, by the conflict check that runs first.
    """
    paths = []
    seen = {}
    # Only independent writable units are compared. ``config`` and ``token`` live
    # inside their machine directory by construction, so including them would refuse
    # every ordinary instance reservation; they are covered by the machine's lease.
    units = frozenset(("machine", "disk", "media", "evidence"))
    for name, kind, mode, identity in entries:
        if mode != "exclusive" or not identity.startswith("path:") or kind not in units:
            continue
        path = _path_value(name)
        if path is None:
            continue
        file_key = _file_key(path)
        if file_key is not None:
            if file_key in seen:
                raise ResourceError(f"{kind} names the same file as another resource "
                                    "in this reservation")
            seen[file_key] = name
        separator = "\\" if os.name == "nt" else "/"
        for other_name, other_path in paths:
            if (path == other_path
                    or path.startswith(other_path.rstrip(separator) + separator)
                    or other_path.startswith(path.rstrip(separator) + separator)):
                raise ResourceError(
                    f"{kind} overlaps another writable resource in this reservation; "
                    "the registry cannot verify which files each holder writes")
        paths.append((name, path))
    separator = "\\" if os.name == "nt" else "/"
    for name, kind, mode, identity in entries:
        path = _path_value(name)
        if path is None or mode != "exclusive" or kind not in units:
            continue
        for other_name, other_kind, other_mode, other_identity in external:
            if other_mode != "exclusive" or other_kind not in units:
                continue
            other_path = _path_value(other_name)
            if other_path is None or other_path == path:
                continue
            if (path.startswith(other_path.rstrip(separator) + separator)
                    or other_path.startswith(path.rstrip(separator) + separator)):
                raise ResourceError(
                    f"{kind} overlaps a writable resource another reservation owns; "
                    "the registry cannot verify which files each holder writes")


def public_resource_name(name, identity):
    """A resource name that is safe to publish.

    A path resource's name *is* a private locator, so the public projection keeps
    the kind and a short prefix of the hashed identity instead. Ports, relays, host
    labels and PIDs are not private locators and stay readable, which is what a
    reader of a receipt needs in order to tell two instances apart.
    """
    kind = name.partition(":")[0]
    if identity.startswith("path:"):
        return f"{kind}#{identity.partition(':')[2][:8]}"
    return name


def public_receipt(registry, *, now=None):
    """A sanitized projection for publication: no private paths or tokens."""
    return registry.allocations(include_private=False, now=now)
