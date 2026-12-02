"""Single-use S0 operator driver. Preparation and inspection never launch a worker."""

from dataclasses import asdict
from hashlib import file_digest, sha256
from importlib.metadata import version
import json
import os
import platform
from pathlib import Path
import subprocess
import sqlite3
import stat
import sys
import tomllib
from time import monotonic
from uuid import uuid4

from deskmate_formats.observer._private_storage import journal_lock, private_file, storage_directory
from deskmate_formats.observer.events import decode_json, encode_json
from deskmate_formats.observer.process_health import exit_verdict, verify_process

from . import execution_source
from .ledger import LedgerError, open_ledger
from .operations import Operations
from .protocol import AppServer, Approval, Notification, PROFILE_SHA256, ProtocolError, RemoteError, Schema, TransportError, VERSION
from .synthetic_peer import MODES
from .telemetry import AppServerTelemetry
from .task_manifest import utc_now
from .task_execution import MAX_RESPONSE_BYTES, TASK_LAB_RISK, TASK_POLICY, task_prompt

NATIVE_SHA256 = "9d563ee4e0441ff9d59d612013e0460ddf8e5709735c2d9f6b98b7ef8ca4eb42"
PROMPT = ("Reply exactly S0_CANARY_OK. Do not use tools, read or write files, "
          "run commands, access the network, or request approval.")
MAX_EVIDENCE = 4 * 1024 * 1024
S3_MAX_OBSERVATION_SECONDS = 300
# These remain blockers for default/unsupported live profiles. The explicitly
# selected experimental-lab profile accepts VM-local risk, not OS confinement.
PROFILES = ("synthetic", "default", "experimental-lab")
LIVE_BLOCKERS = (
    "no verified OS boundary for the app-server and its descendants",
    "isolated home and empty MCP table do not exclude inherited configuration or built-in tools",
    "effective Windows sandbox, authentication and tool restrictions are unverified",
)
CANARY_ITEM_TYPES = {"userMessage", "agentMessage", "reasoning"}
LAB_RISK = ("Accept ordinary Windows VM permissions, including accessible files, credentials and network; "
            "no verified OS confinement or descendant containment. Host deadlines do not cap provider usage "
            "or prove cancellation. One new owned thread and one sentinel turn only; no replay or live S2.")


class DriverError(ValueError):
    """Fail closed without including private input in diagnostics."""


def digest(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def implementation_hashes():
    """Bind all installed project Python dependencies, including storage/telemetry."""
    package = Path(__file__).parent.parent
    return {path.relative_to(package).as_posix(): digest(path)
            for path in sorted(package.rglob("*.py"))}


def read_record(path):
    with private_file(Path(path)) as stream:
        return decode_json(stream.read(MAX_EVIDENCE + 1), MAX_EVIDENCE)


def write_record(path, value):
    """Create an immutable record under the caller's exclusive run lock."""
    path = Path(path)
    if os.path.lexists(path):
        raise DriverError("record already exists; inspect instead of retrying")
    with private_file(path, write=True) as stream:
        stream.write(encode_json(value) + b"\n")
        stream.flush()
        os.fsync(stream.fileno())


def verify_native(executable):
    """Hash before executing even --version; never select a PATH shim."""
    path = Path(executable)
    if (not path.is_absolute() or path.suffix.lower() != ".exe" or path.is_symlink()
            or digest(path) != NATIVE_SHA256):
        raise DriverError("native executable pin mismatch; review compatibility drift without upgrading")
    result = subprocess.run([str(path), "--version"], capture_output=True, timeout=30,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode or result.stdout.strip() != f"codex-cli {VERSION}".encode():
        raise DriverError("native executable version mismatch")
    Schema()
    return str(path.resolve())


def valid_observation_bounds(timeout, deadline, *, editing=False):
    """Only explicitly selected editing plans may observe longer than S0/S2."""
    maximum = S3_MAX_OBSERVATION_SECONDS if editing else 60
    return (type(timeout) in (int, float) and type(deadline) in (int, float)
            and 0 < timeout <= 30 and 0 < deadline <= maximum)


def prepare(directory, *, executable=None, model=None, effort=None, mode="success", timeout=10, deadline=60,
            binding=None, profile=None, auth_file=None, task_context=None, dependencies=None, edit_workspace=None,
            windows_sandbox=None, execution=None):
    """Freeze a fresh private plan. No app-server or model operation occurs."""
    root = Path(directory).absolute()
    if root.exists():
        raise DriverError("run directory must be new")
    if task_context is not None and binding is None:
        raise DriverError("task execution requires an accepted S2 binding")
    editing = edit_workspace is not None
    if task_context is not None and (task_context.get("class") == "source-edit-v1") != editing:
        raise DriverError("editing task and explicit workspace must be selected together")
    if editing and (task_context is None or task_context.get("class") != "source-edit-v1"):
        raise DriverError("editing requires explicit source-edit-v1 task")
    if editing and executable is not None and windows_sandbox != "unelevated":
        raise DriverError("live S3 requires explicit Windows sandbox unelevated; setup/write access must be reviewed separately")
    if editing and execution is None:
        raise DriverError("source-edit checkpoints require a bound workspace execution source")
    if execution is not None and not editing:
        raise DriverError("only a source-edit plan may bind a workspace execution source")
    if editing:
        try:
            execution_source.verify_execution(execution)
        except execution_source.ExecutionSourceError as error:
            raise DriverError("bound execution source refused: " + error.code) from None
        bound = execution.get("workspace") or {}
        if (execution.get("source") != execution_source.WORKSPACE
                or bound.get("path") != edit_workspace["path"]
                or bound.get("revision") != edit_workspace["initial_head"]):
            raise DriverError("the execution binding names another workspace or revision")
    if windows_sandbox is not None and (not editing or executable is None):
        raise DriverError("Windows backend selection is only supported for live S3")
    prompt = task_prompt(task_context) if task_context is not None else PROMPT
    if not valid_observation_bounds(timeout, deadline, editing=editing):
        raise DriverError("invalid bounded observation interval")
    profile = profile or ("synthetic" if executable is None else "default")
    if profile not in PROFILES or (executable is None) != (profile == "synthetic"):
        raise DriverError("profile and executable kind differ or profile is unsupported")
    if auth_file is not None and profile != "experimental-lab":
        raise DriverError("authentication staging requires explicit experimental-lab profile")
    if profile == "experimental-lab" and auth_file is None:
        raise DriverError("select an existing auth.json file; no login/bootstrap fallback")
    if executable is None:
        if mode not in MODES:
            raise DriverError("unsupported synthetic scenario")
        executable = str(Path(sys.executable).resolve())
        kind = "synthetic"
        argv = [executable, "-I", "-m", "deskmate_formats.supervisor.synthetic_peer",
                str(root / "evidence" / "peer.json"), mode]
    else:
        if binding is not None and task_context is None:
            raise DriverError("S2 live dispatch is disabled")
        executable = verify_native(executable)
        if type(model) is not str or not 0 < len(model) <= 128 or not model.isascii() or not model.isprintable():
            raise DriverError("explicit operator-selected model required")
        if effort not in ("low", "medium", "high"):
            raise DriverError("explicit reviewed reasoning effort required")
        kind = "live"
        argv = [executable, "app-server", "--listen", "stdio://"]
    storage_directory(root, create=True)
    for name in ("evidence", "scratch", "codex-home", "spool"):
        storage_directory(root / name, create=True)
    with open_ledger(root / "receipts", create=True):
        pass
    # No inherited PATH, user profile, proxy, token, Git, MCP or emulator variables.
    env = {key: os.environ[key] for key in ("SystemRoot", "WINDIR") if key in os.environ}
    env.update(CODEX_HOME=str(root / "codex-home"), HOME=str(root / "codex-home"),
               USERPROFILE=str(root / "codex-home"), TEMP=str(root / "scratch"),
               TMP=str(root / "scratch"))
    config = (f"model = {json.dumps(model)}\nmodel_reasoning_effort = {json.dumps(effort)}\nmodel_provider = \"openai\"\n"
              "approval_policy = \"never\"\nsandbox_mode = \"read-only\"\n"
              "web_search = \"disabled\"\nmcp_servers = {}\n"
              "cli_auth_credentials_store = \"file\"\n") if kind == "live" else "# synthetic only\n"
    if editing and kind == "live":
        config = config.replace('sandbox_mode = "read-only"', 'sandbox_mode = "workspace-write"')
        config += ('[windows]\nsandbox = "unelevated"\n'
                   '[sandbox_workspace_write]\nnetwork_access = false\n'
                   'exclude_tmpdir_env_var = true\nexclude_slash_tmp = true\n'
                   '[features]\nshell_tool = false\njs_repl = false\ncode_mode = false\n'
                   'multi_agent = false\nmulti_agent_v2 = false\ncodex_git_commit = false\n')
    config_path = root / "codex-home" / "config.toml"
    with private_file(config_path, write=True) as stream:
        stream.write(config.encode())
        stream.flush()
        os.fsync(stream.fileno())
    auth_hash = None
    if auth_file is not None:
        # Explicit existing credential only. Never log its contents, copy a home,
        # log in, or modify the source. The new copy stays in private storage.
        source = Path(auth_file)
        info = source.lstat()
        if (not source.is_absolute() or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or source.is_symlink() or getattr(info, "st_file_attributes", 0) & 0x400):
            raise DriverError("authentication source must be an absolute regular local file")
        with source.open("rb") as stream:
            auth = stream.read(65537)
        value = decode_json(auth, 65536)
        if not isinstance(value, dict) or not (value.get("tokens") or value.get("OPENAI_API_KEY")):
            raise DriverError("existing authentication file lacks credentials")
        with private_file(root / "codex-home" / "auth.json", write=True) as stream:
            stream.write(auth)
            stream.flush()
            os.fsync(stream.fileno())
        auth_hash = sha256(auth).hexdigest()
    plan = {
        "schema_version": 1, "run_id": uuid4().hex, "kind": kind,
        "profile": profile, "lab_risk": (TASK_LAB_RISK if task_context is not None else LAB_RISK) if profile == "experimental-lab" else None,
        "authentication_sha256": auth_hash,
        "root": str(root), "argv": argv, "executable_sha256": digest(executable),
        "profile_sha256": PROFILE_SHA256, "codex_version": VERSION,
        "config_sha256": digest(config_path), "env": env, "model": model, "effort": effort,
        "timeout": timeout, "deadline": deadline, "prompt": prompt, "binding": binding,
        "execution": execution,
        "prepared_at_utc": utc_now(),
        "runtime": {"python": sys.version, "platform": platform.platform(),
                    "sqlite": sqlite3.sqlite_version, "jsonschema": version("jsonschema")},
        "implementation_sha256": implementation_hashes(),
    }
    if task_context is not None:
        plan.update(task_context=task_context, developer_instructions=TASK_POLICY,
                    dependencies=dependencies or [], working_directory=str(root / "scratch"),
                    response_max_bytes=MAX_RESPONSE_BYTES)
    if editing:
        from .editing import EDIT_POLICY, EDIT_RISK
        plan.update(edit_workspace=edit_workspace, developer_instructions=EDIT_POLICY,
                    working_directory=edit_workspace["path"])
        if kind == "live":
            plan["windows_sandbox"] = windows_sandbox
        if profile == "experimental-lab":
            plan["lab_risk"] = EDIT_RISK
    with journal_lock(root, write=True):
        write_record(root / "plan.json", plan)
    return sha256(encode_json(plan)).hexdigest()


def load_plan(root):
    root = storage_directory(root)
    plan = read_record(root / "plan.json")
    if (plan["schema_version"] != 1 or plan["root"] != str(root)
            or plan["profile_sha256"] != PROFILE_SHA256 or plan["codex_version"] != VERSION
            or plan["kind"] not in ("live", "synthetic")):
        raise DriverError("unsupported or relocated plan")
    return plan, sha256(encode_json(plan)).hexdigest()


def status(directory):
    """Offline inspection. Does not reconcile, launch, send or publish."""
    root = storage_directory(directory)
    with journal_lock(root):
        plan, token = load_plan(root)
        with open_ledger(root / "receipts") as ledger:
            receipts = [asdict(row) for row in ledger.receipts()]
        return {"plan_sha256": token, "plan": plan, "kind": plan["kind"], "binding": plan["binding"],
                "attempted": (root / "attempt.json").exists(), "operations": receipts,
                "outcome": read_record(root / "outcome.json") if (root / "outcome.json").exists() else None}


def preflight(directory):
    """Offline inventory, not effective-config discovery or launch authorization."""
    root = storage_directory(directory)
    with journal_lock(root):
        plan, token = load_plan(root)
        Schema()
        checks = {
            "profile_supported": (plan.get("profile", "synthetic") == "synthetic" if plan["kind"] == "synthetic"
                                  else plan.get("profile") == "experimental-lab" and plan.get("lab_risk") == _lab_risk(plan)),
            "implementation_matches": plan["implementation_sha256"] == implementation_hashes(),
            "executable_matches": digest(plan["argv"][0]) == plan["executable_sha256"],
            "configuration_matches": digest(root / "codex-home" / "config.toml") == plan["config_sha256"],
            "scratch_empty": not any((root / "scratch").iterdir()),
            "never_attempted": not (root / "attempt.json").exists(),
        }
        if plan["kind"] == "live" and "edit_workspace" in plan:
            checks["windows_backend_selected"] = _windows_editing_matches(root, plan)
        if "task_context" in plan:
            checks["task_context_matches"] = _task_plan_matches(root, plan)
        for name in ("scratch", "codex-home", "evidence", "receipts", "spool"):
            storage_directory(root / name)
        if plan["kind"] == "live":
            verify_native(plan["argv"][0])  # --version only, after pin verification.
        lab = plan["kind"] == "live" and plan.get("profile") == "experimental-lab"
        if lab:
            checks["authentication_matches"] = _auth_matches(root, plan)
        ready = all(checks.values())
        return {
            "state": ("experimental-lab-awaiting-authorization" if lab and ready else
                      "synthetic-only" if plan["kind"] == "synthetic" and ready else "blocked"),
            "profile": plan.get("profile", "default"), "accepted_lab_risk": plan.get("lab_risk"),
            "plan_sha256": token, "checks": checks,
            "package": {"version": version("deskmate-formats"), "module": str(Path(__file__).resolve()),
                        "implementation_sha256": implementation_hashes()},
            "requested": {key: plan[key] for key in ("argv", "env", "model", "effort", "timeout", "deadline",
                                                       "config_sha256", "executable_sha256", "profile_sha256")},
            "effective_codex_configuration": "unverified; no app-server session launched",
            "external_enforcement": ["private storage ACL checks", "one-shot attempt fence"],
            "os_confinement": "not verified or supplied by this driver",
            "authentication": ("explicit existing file staged privately; runtime acceptance unverified" if lab else
                               "not inspected or provisioned; isolated home alone is not a credential boundary"),
            "live_blockers": [] if lab else list(LIVE_BLOCKERS),
            "required_authorizations": (["authorize-dispatch"] if "task_context" in plan else []) +
                                       (["authorize-live-plan", "accept-lab-risk"] if lab else []),
            "app_server_launches": 0, "model_turns": 0,
        }


class Evidence:
    def __init__(self, root):
        self.root = root
        self.sequence = 0
        self.size = 0

    def save(self, kind, value):
        record = {"kind": kind, "value": value}
        size = len(encode_json(record))
        if self.sequence >= 512 or self.size + size > MAX_EVIDENCE:
            raise DriverError("private evidence bound reached")
        self.sequence += 1
        self.size += size
        write_record(self.root / f"{self.sequence:04d}.json", record)


def _auth_matches(root, plan):
    if not plan.get("authentication_sha256"):
        return False
    with private_file(root / "codex-home" / "auth.json") as stream:
        return file_digest(stream, "sha256").hexdigest() == plan["authentication_sha256"]


def _lab_risk(plan):
    if "edit_workspace" in plan:
        from .editing import EDIT_RISK
        return EDIT_RISK
    return TASK_LAB_RISK if "task_context" in plan else LAB_RISK


def _task_plan_matches(root, plan):
    if "edit_workspace" in plan:
        from .editing import EDIT_POLICY
        return (plan["binding"] is not None and plan["prompt"] == task_prompt(plan["task_context"])
                and plan.get("developer_instructions") == EDIT_POLICY
                and plan.get("working_directory") == plan["edit_workspace"]["path"]
                and plan.get("response_max_bytes") == MAX_RESPONSE_BYTES)
    return (plan["binding"] is not None and plan["prompt"] == task_prompt(plan["task_context"])
            and plan.get("developer_instructions") == TASK_POLICY
            and plan.get("working_directory") == str(root / "scratch")
            and plan.get("response_max_bytes") == MAX_RESPONSE_BYTES)


def _windows_editing_matches(root, plan):
    """Offline selection check only; never provisions or asserts operational ACLs."""
    try:
        config = tomllib.loads((root / "codex-home" / "config.toml").read_text(encoding="utf-8"))
        return (plan.get("windows_sandbox") == "unelevated"
                and config.get("windows") == {"sandbox": "unelevated"}
                and config.get("sandbox_mode") == "workspace-write")
    except (OSError, ValueError):
        return False


def _validate_plan(root, plan, token, authorization, isolation_reviewed, lab_risk_ack=None):
    if authorization != token:
        raise DriverError("explicit authorization must match the exact plan digest")
    if plan["implementation_sha256"] != implementation_hashes():
        raise DriverError("driver implementation changed after preparation")
    if plan["kind"] == "synthetic":
        if plan.get("profile", "synthetic") != "synthetic":
            raise DriverError("synthetic plan requires synthetic profile")
        argv = plan["argv"]
        if (len(argv) != 6 or argv[0] != str(Path(sys.executable).resolve())
                or argv[1:4] != ["-I", "-m", "deskmate_formats.supervisor.synthetic_peer"]
                or argv[4] != str(root / "evidence" / "peer.json") or argv[5] not in MODES):
            raise DriverError("synthetic worker must be the installed fixed peer")
    elif plan["argv"][1:] != ["app-server", "--listen", "stdio://"]:
        raise DriverError("unreviewed live arguments")
    if ((not _task_plan_matches(root, plan) if "task_context" in plan else plan["prompt"] != PROMPT)
            or not valid_observation_bounds(plan["timeout"], plan["deadline"], editing="edit_workspace" in plan)
            or not plan["env"].keys() <= {"SystemRoot", "WINDIR", "CODEX_HOME", "HOME", "USERPROFILE", "TEMP", "TMP"}
            or any(plan["env"].get(key) != str(root / "codex-home") for key in ("CODEX_HOME", "HOME", "USERPROFILE"))
            or any(plan["env"].get(key) != str(root / "scratch") for key in ("TEMP", "TMP"))):
        raise DriverError("unreviewed prompt, environment or observation bounds")
    if "edit_workspace" in plan:
        # A workspace-bound plan must still name its accepted checkout, its
        # revision and its qualified interpreter.  This runs before the attempt
        # fence, so a failed environment check dispatches no task at all.
        execution = plan.get("execution")
        if execution is None or execution.get("source") != execution_source.WORKSPACE:
            raise DriverError("source-edit plan lacks a bound workspace execution source")
        try:
            execution_source.verify_execution(execution)
        except execution_source.ExecutionSourceError as error:
            raise DriverError("bound execution source changed: " + error.code) from None
        bound = execution.get("workspace") or {}
        if (bound.get("path") != plan["edit_workspace"]["path"]
                or bound.get("revision") != plan["edit_workspace"]["initial_head"]):
            raise DriverError("the execution binding names another workspace or revision")
    if digest(plan["argv"][0]) != plan["executable_sha256"]:
        raise DriverError("executable changed since preparation")
    if digest(root / "codex-home" / "config.toml") != plan["config_sha256"]:
        raise DriverError("configuration changed since preparation")
    for name in ("evidence", "scratch", "codex-home", "spool", "receipts"):
        storage_directory(root / name)
    if plan["kind"] == "live":
        if plan["binding"] is not None and "task_context" not in plan:
            raise DriverError("S2 live dispatch is disabled")
        if plan.get("profile") != "experimental-lab":
            raise DriverError("live launch blocked: select experimental-lab explicitly; " + "; ".join(LIVE_BLOCKERS))
        if lab_risk_ack != token or plan.get("lab_risk") != _lab_risk(plan):
            raise DriverError("experimental-lab requires separate exact-plan lab-risk acknowledgment")
        if not _auth_matches(root, plan):
            raise DriverError("staged authentication changed since preparation")
        if "edit_workspace" in plan and not _windows_editing_matches(root, plan):
            raise DriverError("live S3 Windows backend missing or unsupported; no model turn permitted")
        verify_native(plan["argv"][0])
    Schema()


def _effective_policy(result, plan, scratch):
    sandbox = result["sandbox"]
    editing = "edit_workspace" in plan
    sandbox_type = "workspaceWrite" if editing else "readOnly"
    allowed_fields = {"type", "networkAccess"}
    if editing:
        allowed_fields |= {"writableRoots", "excludeTmpdirEnvVar", "excludeSlashTmp"}
        if (sandbox.get("writableRoots", []) != [] or sandbox.get("excludeTmpdirEnvVar") is not True
                or sandbox.get("excludeSlashTmp") is not True):
            raise DriverError("editing sandbox policy differs from reviewed plan")
    # The pinned readOnly schema permits omitted or explicit false networkAccess.
    # Identity rejects false-like integers; the allowlist rejects extra fields.
    if (Path(result["cwd"]).resolve() != scratch.resolve()
            or result["approvalPolicy"] != "never"
            or sandbox.get("type") != sandbox_type
            or sandbox.keys() - allowed_fields
            or sandbox.get("networkAccess", False) is not False
            or result["model"] != (plan["model"] if plan["kind"] == "live" else "synthetic")
            or result["modelProvider"] != ("openai" if plan["kind"] == "live" else "synthetic")
            or result["approvalsReviewer"] != "user"
            or result.get("reasoningEffort") != (plan["effort"] if plan["kind"] == "live" else "low")
            or result["thread"]["ephemeral"] is not False
            or result["thread"]["turns"]):
        raise DriverError("effective thread policy differs from reviewed plan")


def _check_items(items, plan=None):
    if plan is not None and "edit_workspace" in plan:
        from .editing import check_edit_items
        return check_edit_items(items, plan["edit_workspace"])
    # Positive allowlist: schema-valid web/image/subagent/hook and future item
    # classes must not silently pass a canary that prohibits tools.
    if any(item["type"] not in CANARY_ITEM_TYPES for item in items):
        raise DriverError("unexpected tool or non-canary activity")


def _event(ops, telemetry, evidence, thread_id, turn_id, *, timeout=0, plan=None):
    event = ops.next_event(timeout=timeout)
    if event is None:
        return None
    evidence.save("event", asdict(event))
    telemetry.observe(event)
    if isinstance(event, Approval):
        raise DriverError("unexpected approval; no decision sent")
    if isinstance(event, Notification):
        params = event.params
        if event.method == "thread/started" and params["thread"]["id"] != thread_id:
            raise DriverError("stale thread notification")
        if event.method in ("turn/started", "turn/completed"):
            if (params["threadId"], params["turn"]["id"]) != (thread_id, turn_id):
                raise DriverError("stale turn notification")
            _check_items(params["turn"]["items"], plan)
        if event.method in ("item/started", "item/completed"):
            if (params["threadId"], params["turnId"]) != (thread_id, turn_id):
                raise DriverError("stale item notification")
            _check_items([params["item"]], plan)
    return event


def run(directory, *, authorization, isolation_reviewed=None, accepted_binding=None, lab_risk_ack=None,
        dispatch_authorization=None, checkpoint_authorization=None):
    """Perform at most one thread/start and one turn/start. Never retry a run.

    isolation_reviewed is retained for old callers but grants no authority.
    """
    root = storage_directory(directory)
    with journal_lock(root):
        plan, token = load_plan(root)
        if plan["binding"] != accepted_binding:
            raise DriverError("bound S2 plan requires the bridge's current acceptance check")
        if "task_context" in plan and dispatch_authorization != token:
            raise DriverError("task execution requires separate exact-plan dispatch authorization")
        if "edit_workspace" in plan and checkpoint_authorization != token:
            raise DriverError("editing requires exact-plan checkpoint authorization")
        _validate_plan(root, plan, token, authorization, isolation_reviewed, lab_risk_ack)
        if "edit_workspace" in plan:
            from .workspace import verify_workspace
            verify_workspace(plan["edit_workspace"], pristine=True)
        if any((root / "scratch").iterdir()):
            raise DriverError("scratch must be empty before dispatch")
        with open_ledger(root / "receipts") as ledger:
            if ledger.receipts():
                raise DriverError("recorded operations forbid another dispatch")
            # This marker is a permanent fence even if a crash precedes the first RPC.
            attempt = {"plan_sha256": token, "binding": plan["binding"],
                         "profile": plan.get("profile", "default"), "authorization": authorization,
                         "lab_risk_ack": lab_risk_ack}
            if "task_context" in plan:
                attempt["dispatch_authorization"] = dispatch_authorization
            if "edit_workspace" in plan:
                attempt["checkpoint_authorization"] = checkpoint_authorization
            write_record(root / "attempt.json", attempt)
            return _own(root, plan, ledger)


def _own(root, plan, ledger):
    evidence = Evidence(root / "evidence")
    client = ops = telemetry = None
    outcome = {"state": "blocked", "reason": "owner-interrupted", "run_id": plan["run_id"],
               "binding": plan["binding"], "kind": plan["kind"], "profile": plan.get("profile", "default")}
    start = monotonic()
    try:
        evidence.save("launch-intent", plan)
        working = Path(plan.get("working_directory", root / "scratch"))
        client = AppServer(plan["argv"], timeout=plan["timeout"], cwd=working, env=plan["env"])
        ops = Operations(client, ledger)
        evidence.save("owned-child", {"generation": client.generation, "pid": client.pid,
                                      "process_identity": client.process_identity})
        telemetry = AppServerTelemetry(root / "spool", generation=client.generation,
                                       pid=client.pid, process_identity=client.process_identity)
        telemetry.connected()
        telemetry.sample_process()
        thread_operation = plan["run_id"] + ".thread"
        turn_operation = plan["run_id"] + ".turn"
        params = {"ephemeral": False}
        if "task_context" in plan:
            params["developerInstructions"] = plan["developer_instructions"]
        evidence.save("request-intent", {"operation_id": thread_operation, "method": "thread/start", "params": params})
        result = ops.execute(thread_operation, "thread/start", params)
        evidence.save("thread-result", result)
        _effective_policy(result, plan, working)
        thread_id = result["thread"]["id"]
        # Drain queued approvals before any dependent mutation.
        while _event(ops, telemetry, evidence, thread_id, None, plan=plan) is not None:
            pass
        params = {"threadId": thread_id, "input": [{"type": "text", "text": plan["prompt"]}]}
        evidence.save("request-intent", {"operation_id": turn_operation, "method": "turn/start", "params": params})
        result = ops.execute(turn_operation, "turn/start", params)
        evidence.save("turn-result", result)
        _check_items(result["turn"]["items"], plan)
        turn_id = result["turn"]["id"]
        telemetry.bind(ledger.get(turn_operation))
        terminal = False
        terminal_turn = None
        answers = []
        deadline = monotonic() + plan["deadline"]
        while monotonic() < deadline:
            event = _event(ops, telemetry, evidence, thread_id, turn_id,
                           timeout=min(1, plan["timeout"], max(0, deadline - monotonic())), plan=plan)
            if isinstance(event, Notification):
                if event.method == "item/completed" and event.params["item"]["type"] == "agentMessage":
                    answers.append(event.params["item"]["text"])
                if event.method == "turn/completed":
                    terminal = True
                    terminal_turn = event.params["turn"]
            if terminal:
                # Validate already queued duplicate replies/approvals before declaring success.
                while _event(ops, telemetry, evidence, thread_id, turn_id, plan=plan) is not None:
                    pass
                break
        if not terminal:
            raise DriverError("observation deadline; execution outcome remains unresolved")
        task = "task_context" in plan
        if task:
            if (len(answers) != 1 or not answers[0].strip()
                    or len(answers[0].encode("utf-8")) > MAX_RESPONSE_BYTES):
                raise DriverError("task requires one nonempty bounded final response")
            terminal_answers = [item["text"] for item in terminal_turn["items"] if item["type"] == "agentMessage"]
            if (terminal_turn["status"] != "completed" or terminal_turn.get("error")
                    or terminal_answers and terminal_answers != answers):
                raise DriverError("terminal task response differs from observed response")
        if ledger.get(turn_operation).state != "completed" or (not task and answers != ["S0_CANARY_OK"]):
            raise DriverError("terminal receipt or sentinel did not pass canary")
        view = client.request("thread/read", {"threadId": thread_id})
        page = client.request("thread/turns/list", {"threadId": thread_id, "itemsView": "full", "limit": 50})
        evidence.save("history", {"view": view, "page": page})
        while _event(ops, telemetry, evidence, thread_id, turn_id, plan=plan) is not None:
            pass
        matches = [turn for turn in page["data"] if turn["id"] == turn_id]
        if (view["thread"]["id"] != thread_id or len(matches) != 1 or len(page["data"]) != 1
                or page.get("nextCursor") or matches[0]["status"] != "completed"
                or matches[0].get("itemsView") != "full"):
            raise DriverError("history did not confirm the exact completed turn")
        _check_items(matches[0]["items"], plan)
        if [item["text"] for item in matches[0]["items"] if item["type"] == "agentMessage"] != answers:
            raise DriverError("history did not confirm the exact task response" if task else "history did not confirm the exact sentinel")
        if "edit_workspace" in plan:
            edits = [item for item in matches[0]["items"] if item["type"] == "fileChange"]
            if not edits or any(item["status"] != "completed" for item in edits):
                raise DriverError("history must retain completed native editing activity")
            outcome["editing_activity"] = edits
        if task:
            users = [item for item in matches[0]["items"] if item["type"] == "userMessage"]
            content = users[0]["content"] if len(users) == 1 else []
            if (len(content) != 1 or content[0].get("type") != "text"
                    or content[0].get("text") != plan["prompt"] or content[0].get("text_elements", [])
                    or matches[0].get("error") or view["thread"]["status"]["type"] != "idle"):
                raise DriverError("history did not confirm exact task input and idle completed thread")
            outcome.update(response=answers[0], response_sha256=sha256(answers[0].encode("utf-8")).hexdigest(),
                           answer_review="operator-review-required")
        outcome.update(state="completed", reason="observed-terminal-and-history")
    except (OSError, ValueError, RuntimeError) as error:
        # Raw exception strings can contain private data. Full allowed results are saved above.
        outcome["reason"] = str(error) if isinstance(error, (DriverError, LedgerError, ProtocolError, TransportError, RemoteError)) else "driver-stopped-inspect-private-evidence"
        outcome["error_type"] = type(error).__name__
    finally:
        try:
            if ops is not None:
                ops.disconnect()
            if telemetry is not None:
                telemetry.disconnected()
        finally:
            if client is not None:
                try:
                    client.close()
                except (OSError, subprocess.TimeoutExpired):
                    outcome.update(state="blocked", reason="child-teardown-failed")
                # The sample describes the process object now; the exit status the
                # owner holds describes the same instance earlier. A timeout is not
                # a survivor when that status exists, and the raw sample stays in
                # the record so the difference is never silent.
                observed_child = verify_process(client.pid, client.process_identity)
                outcome["child_status"] = exit_verdict(observed_child, client.child_exit_status)
                if observed_child != outcome["child_status"]:
                    outcome["child_observation"] = {
                        "sample": observed_child, "exit_status": client.child_exit_status,
                        "rule": "parent-exit-status-precedes-object-signal"}
                if outcome["child_status"] not in ("stopped", "not-found"):
                    outcome.update(state="blocked", reason="child-exit-not-verified")
                if telemetry is not None:
                    telemetry.sample_process()
                    telemetry.driver_outcome(outcome["state"])
            outcome["telemetry_failed"] = telemetry.publication_failed if telemetry is not None else False
            outcome["operations"] = [asdict(row) for row in ledger.receipts()]
            outcome["elapsed_host_seconds"] = monotonic() - start
            write_record(root / "outcome.json", outcome)
    return outcome


def reconcile_synthetic(directory, *, authorization):
    """Explicit read-only synthetic restart. Never resume, recreate or replay a mutation."""
    root = storage_directory(directory)
    with journal_lock(root):
        plan, token = load_plan(root)
        if plan["kind"] != "synthetic" or authorization != token:
            raise DriverError("only explicitly authorized synthetic reconciliation is enabled")
        _validate_plan(root, plan, token, authorization, None)
        with open_ledger(root / "receipts") as ledger:
            if any(verify_process(pid, stamp) not in ("stopped", "not-found", "identity-mismatch")
                   for _, pid, stamp in ledger.sessions()):
                raise DriverError("previous child exit is unverified; no restart permitted")
            # One immutable restart receipt: even restart failure cannot implicitly retry.
            write_record(root / "reconciliation-intent.json", {"plan_sha256": token})
            with AppServer(plan["argv"][:-1] + ["success"], timeout=plan["timeout"],
                           cwd=root / "scratch", env=plan["env"]) as client:
                ops = Operations(client, ledger)
                try:
                    for row in ledger.receipts():
                        ops.reconcile(row.operation_id)
                    result = [asdict(row) for row in ledger.receipts()]
                    write_record(root / "reconciliation.json", result)
                finally:
                    ops.disconnect()
            return result
