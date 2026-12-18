"""Inventory laboratory storage and apply explicit, verified cleanup plans.

Inventory mode is read-only. Apply mode is a dry run unless ``--apply`` is
given, refuses paths outside the allowed roots, verifies archive integrity and
optional hashes before deleting expanded files, and checks merged/clean
worktrees before removal. Private inventories and journals belong outside Git.
"""

import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import tempfile
import zipfile
from datetime import UTC, datetime
from pathlib import Path

try:
    from tools import lab_storage as storage
except ModuleNotFoundError:  # direct script execution from tools/
    import lab_storage as storage

SCHEMA = 1
REGENERABLE_PARTS = {"__pycache__", ".ruff_cache", ".pytest_cache", ".mypy_cache", "node_modules"}
REGENERABLE_PREFIXES = (
    "build/", "dist/", "website/_site/", "website/node_modules/", "qualification/node_modules/",
    "website/src/assets/vendor/", "src/deskmate_formats.egg-info/", ".review/",
)
GIT_REPOSITORY_ENV = {
    "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE",
    "GIT_PREFIX", "GIT_SUPER_PREFIX", "GIT_CEILING_DIRECTORIES", "GIT_GRAFT_FILE",
    "GIT_SHALLOW_FILE",
}


def classify(path):
    """Classify a path into one lifecycle category using its path components."""
    text = str(path).replace("\\", "/").lower()
    parts = [part for part in text.split("/") if part]
    names = set(parts)
    if "restore-tests" in names:
        return "restore-test"
    if "checkpoints" in names:
        return "checkpoint"
    if "baselines" in names:
        return "sealed-baseline"
    if "machines" in names:
        return "machine-workspace"
    if names & {"media", "archives", "downloads"}:
        return "original-media"
    if "references" in names:
        return "reference-mirror"
    if names & REGENERABLE_PARTS or any(part.startswith(".venv") or part in {"venv", "env"}
                                        for part in parts) or any(
            "/" + prefix.rstrip("/") in text or text.endswith("/" + prefix.rstrip("/"))
            for prefix in REGENERABLE_PREFIXES
        ):
        return "disposable-build-cache"
    if names & {"worktrees", ".worktrees"}:
        return "research-working-output" if "local-results" in names else "worktree-checkout"
    if "local-results" in names:
        return "research-working-output"
    if "private-evidence" in names:
        return "research-evidence"
    if "builds" in names:
        return "tool-build"
    if "sources" in names:
        return "source-checkout"
    return "other"


def _norm(path):
    return os.path.normcase(os.path.abspath(str(path)))


def _is_within(path, roots):
    text = _norm(path)
    for root in roots:
        base = _norm(root)
        if text == base or text.startswith(base.rstrip("\\/") + os.sep):
            return True
    return False


def _allocated_summary(files):
    known = [row["allocated_bytes"] for row in files if row.get("allocated_bytes") is not None]
    return {"allocated_bytes_known": sum(known), "allocated_bytes_unknown_files": len(files) - len(known)}


def inventory(roots, allocation, min_duplicate_bytes=1 << 20, hash_duplicates=False, hash_budget=0):
    """Scan explicit roots, classify files, and optionally confirm duplicates by SHA-256."""
    explicit = []
    seen_roots = set()
    for root in roots:
        candidate = Path(os.path.abspath(str(root)))
        key = _norm(candidate)
        if key not in seen_roots:
            seen_roots.add(key)
            explicit.append(candidate)
    if not explicit:
        raise ValueError("At least one explicit root is required")
    # Skip nested roots already covered by an explicit ancestor root.
    roots = [
        root for root in explicit
        if not any(_norm(root) != _norm(other) and _is_within(root, [other]) for other in explicit)
    ]
    files, gaps, directories, seen_files = [], [], 0, set()
    for root in roots:
        report = storage.scan(root, allocation)
        directories += report["directories"]
        for gap in report["gaps"]:
            gaps.append({"root": str(root), "path": gap["path"], "reason": gap["reason"]})
        for row in report["files"]:
            key = _norm(row["path"])
            if key in seen_files:
                continue
            seen_files.add(key)
            files.append({**row, "category": classify(row["path"])})
    groups = {}
    for row in files:
        if row["logical_bytes"] >= min_duplicate_bytes:
            groups.setdefault(row["logical_bytes"], []).append(row)
    candidates = [rows for rows in groups.values() if len(rows) > 1]
    confirmed, unhashed_groups, budget = [], 0, hash_budget
    for rows in candidates:
        if not hash_duplicates:
            unhashed_groups += 1
            continue
        complete = True
        by_hash = {}
        for row in rows:
            if hash_budget and row["logical_bytes"] > budget:
                complete = False
                continue
            if hash_budget:
                budget -= row["logical_bytes"]
            try:
                digest = storage.bounded_hash(Path(row["path"]), row["logical_bytes"])["sha256"]
            except (OSError, ValueError):
                complete = False
                continue
            by_hash.setdefault(digest, []).append(row["path"])
        if not complete:
            unhashed_groups += 1
        for digest, paths in by_hash.items():
            if len(paths) > 1:
                confirmed.append({"sha256": digest, "logical_bytes": rows[0]["logical_bytes"],
                                  "paths": paths})
    categories = {}
    for row in files:
        item = categories.setdefault(row["category"], {"files": 0, "logical_bytes": 0, "allocated_bytes": 0})
        item["files"] += 1
        item["logical_bytes"] += row["logical_bytes"]
        if row.get("allocated_bytes") is not None:
            item["allocated_bytes"] += row["allocated_bytes"]
    catalog = {
        "schema": SCHEMA, "generated_at": datetime.now(UTC).isoformat(),
        "roots": [str(root) for root in roots], "files": files, "directories": directories,
        "gaps": gaps, "candidates_by_size": candidates,
        "confirmed_duplicates_by_content": confirmed,
        "unhashed_candidate_groups": unhashed_groups,
    }
    summary = {
        "schema": SCHEMA, "generated_at": catalog["generated_at"], "roots": len(roots),
        "files": len(files), "directories": directories,
        "logical_bytes": sum(row["logical_bytes"] for row in files),
        **_allocated_summary(files), "categories": dict(sorted(categories.items())),
        "gaps": len(gaps), "duplicate_candidate_groups_by_size": len(candidates),
        "confirmed_duplicate_groups_by_sha256": len(confirmed),
        "unhashed_candidate_groups": unhashed_groups,
        "hash_budget_bytes": hash_budget,
    }
    return catalog, summary


def _file_sha256(path):
    size = os.stat(storage.native_path(path)).st_size
    return storage.bounded_hash(Path(path), size)["sha256"]


def _seven_zip_path(seven_zip):
    executable = seven_zip or os.environ.get("SEVEN_ZIP")
    if not executable:
        raise ValueError("7z archive verification requires --seven-zip or SEVEN_ZIP")
    return executable


def _zip_members(archive):
    members = []
    with zipfile.ZipFile(archive) as bundle:
        bad = bundle.testzip()
        if bad is not None:
            raise ValueError(f"ZIP member failed integrity check: {bad}")
        for info in bundle.infolist():
            if info.is_dir():
                continue
            digest = hashlib.sha256()
            with bundle.open(info) as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            members.append((info.filename, info.file_size, digest.hexdigest()))
    return members


def _seven_zip_members(archive, seven_zip=None):
    executable = _seven_zip_path(seven_zip)
    test = subprocess.run([executable, "t", "-bd", str(archive)], capture_output=True, text=True)
    if test.returncode != 0:
        raise ValueError(f"7z integrity test failed for {archive}: {test.stdout[-200:]}")
    listing = subprocess.run([executable, "l", "-slt", "-ba", str(archive)], capture_output=True, text=True)
    if listing.returncode != 0:
        raise ValueError(f"7z listing failed for {archive}: {listing.stderr[-200:]}")
    names, current = [], {}
    for line in [*listing.stdout.splitlines(), ""]:
        if not line.strip():
            if current.get("Path") and current.get("Folder") != "+":
                names.append(current["Path"])
            current = {}
        elif " = " in line:
            key, value = line.split(" = ", 1)
            current[key.strip()] = value.strip()
    members = []
    for name in names:
        process = subprocess.Popen(
            [executable, "x", "-so", "-bd", str(archive), name],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        digest, size = hashlib.sha256(), 0
        for chunk in iter(lambda: process.stdout.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
        error = process.stderr.read()
        if process.wait() != 0:
            raise ValueError(f"7z extraction failed for {archive} member {name}: {error[-200:]!r}")
        members.append((name, size, digest.hexdigest()))
    return members


def _verify_archive(archive, expected_sha256=None, seven_zip=None):
    archive = Path(os.path.abspath(str(archive)))
    storage.validate_path(archive)
    if not stat.S_ISREG(os.lstat(storage.native_path(archive)).st_mode):
        raise ValueError(f"Archive is not a regular file: {archive}")
    digest = _file_sha256(archive)
    if expected_sha256 and digest.lower() != expected_sha256.lower():
        raise ValueError(f"Archive SHA-256 mismatch: {archive}")
    suffix = archive.suffix.lower()
    if suffix == ".zip":
        members = _zip_members(archive)
    elif suffix == ".7z":
        members = _seven_zip_members(archive, seven_zip)
    else:
        raise ValueError(f"Unsupported archive type for verification: {archive}")
    return digest, members


def verify_archive(archive, expected_sha256=None, seven_zip=None):
    """Verify archive checksum and member integrity before deleting an expanded copy."""
    return _verify_archive(archive, expected_sha256, seven_zip)[0]


def _normal_member_name(name):
    return name.replace("\\", "/").lstrip("/").removeprefix("./")


def _verify_file_correspondence(file_path, members, archive_spec):
    path = Path(file_path)
    digest = _file_sha256(path)
    size = os.stat(storage.native_path(path)).st_size
    expected_member = archive_spec.get("member_sha256")
    if expected_member and digest.lower() != expected_member.lower():
        raise ValueError(f"Archive member SHA-256 does not match expanded file: {path}")
    requested = archive_spec.get("member")
    normalized = [_normal_member_name(name) for name, _, _ in members]
    if requested:
        wanted = _normal_member_name(str(requested))
        matches = [member for member, name in zip(members, normalized) if name == wanted]
        if len(matches) != 1:
            raise ValueError(f"Archive member not found: {requested}")
        chosen = matches[0]
    else:
        basename = path.name
        matches = [member for member, name in zip(members, normalized) if name.rsplit("/", 1)[-1] == basename]
        if len(matches) == 1:
            chosen = matches[0]
        elif len(members) == 1:
            chosen = members[0]
        else:
            raise ValueError(f"Archive has multiple members; set archive member for {path}")
    name, member_size, member_digest = chosen
    if member_size != size or member_digest.lower() != digest.lower():
        raise ValueError(f"Archive member does not match expanded file: {path} ({name})")


def _verify_tree_correspondence(tree_files, members):
    normalized = [(_normal_member_name(name), size, digest) for name, size, digest in members]
    for relative, file_path in tree_files.items():
        candidates = [
            item for item in normalized
            if item[0] == relative or item[0].endswith("/" + relative)
        ]
        if len(candidates) != 1:
            raise ValueError(f"Archive member missing or ambiguous for expanded file: {relative}")
        name, member_size, member_digest = candidates[0]
        digest = _file_sha256(file_path)
        size = os.stat(storage.native_path(file_path)).st_size
        if member_size != size or member_digest.lower() != digest.lower():
            raise ValueError(f"Archive member does not match expanded file: {file_path} ({name})")


def _boundary(path):
    return storage.is_boundary(os.lstat(storage.native_path(path)))


def _tree_files(path):
    total, files = 0, {}
    root = str(path)
    pending = [root]
    while pending:
        current = pending.pop()
        if _boundary(current):
            raise ValueError(f"Reparse point or symlink inside tree: {current}")
        with os.scandir(storage.native_path(current)) as entries:
            for entry in entries:
                child = os.path.join(current, entry.name)
                if _boundary(child):
                    raise ValueError(f"Reparse point or symlink inside tree: {child}")
                if entry.is_dir(follow_symlinks=False):
                    pending.append(child)
                elif entry.is_file(follow_symlinks=False):
                    total += entry.stat(follow_symlinks=False).st_size
                    relative = os.path.relpath(child, root).replace("\\", "/")
                    files[relative] = Path(child)
    return total, files


def _measure_tree(path):
    total, files = _tree_files(path)
    return total, len(files)


def _unlink(path):
    target = storage.native_path(path)
    mode = os.lstat(target).st_mode
    if not mode & stat.S_IWRITE:
        os.chmod(target, stat.S_IWRITE | stat.S_IREAD)
    os.remove(target)


def _rmtree(path):
    def retry(function, name, error):
        os.chmod(name, stat.S_IWRITE | stat.S_IREAD)
        function(name)
    shutil.rmtree(storage.native_path(path), onexc=retry)


def _git_environment():
    env = os.environ.copy()
    for key in list(env):
        if key.upper() in GIT_REPOSITORY_ENV:
            env.pop(key, None)
    return env


def _git(path, *args, check=True):
    result = subprocess.run(
        ["git", "-C", str(path), *args], capture_output=True, text=True, env=_git_environment()
    )
    if check and result.returncode != 0:
        raise ValueError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result


def _main_root(path):
    common = _git(path, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip()
    common_path = Path(common)
    if common_path.name != ".git":
        raise ValueError("Worktree does not share a normal .git directory")
    return common_path.parent


def _default_base(main_root):
    for ref in ("origin/main", "main"):
        if _git(main_root, "rev-parse", "--verify", "--quiet", ref, check=False).returncode == 0:
            return ref
    raise ValueError("No default integration branch (origin/main or main); provide an explicit base")


def _unusual_ignored(path):
    output = _git(path, "ls-files", "--others", "--ignored", "--exclude-standard", "-z").stdout
    unusual = []
    for name in output.split("\0"):
        if not name:
            continue
        norm = name.replace("\\", "/")
        parts = norm.split("/")
        if parts[0].startswith(".venv") or any(part in REGENERABLE_PARTS for part in parts):
            continue
        if norm.startswith(REGENERABLE_PREFIXES) or norm.endswith((".pyc", ".pyo")):
            continue
        unusual.append(norm)
    return unusual


def check_worktree(path, base=None, allow_unusual_ignored=False):
    """Require a linked, unlocked, clean worktree whose branch is merged into base."""
    path = Path(os.path.abspath(str(path)))
    storage.validate_path(path)
    if not path.is_dir():
        raise ValueError(f"Worktree path is not a directory: {path}")
    marker = path / ".git"
    if not marker.is_file() or marker.is_symlink() or storage.is_boundary(os.lstat(storage.native_path(marker))):
        raise ValueError(f"Not a linked worktree (expected .git file): {path}")
    status = _git(path, "status", "--porcelain").stdout
    if status.strip():
        raise ValueError(f"Worktree has tracked or untracked changes: {path}")
    main_root = _main_root(path)
    target = path.resolve()
    registered = False
    locked = False
    current = None
    for line in _git(main_root, "worktree", "list", "--porcelain").stdout.splitlines():
        if line.startswith("worktree "):
            try:
                current = Path(line[len("worktree "):].strip()).resolve()
            except OSError:
                current = None
            registered = registered or current == target
        elif line.startswith("locked") and current == target:
            locked = True
    if not registered:
        raise ValueError(f"Worktree is not registered: {path}")
    if locked:
        raise ValueError(f"Worktree is locked: {path}")
    base = base or _default_base(main_root)
    head = _git(path, "rev-parse", "HEAD").stdout.strip()
    resolved = _git(main_root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}", check=False)
    if resolved.returncode != 0 or not resolved.stdout.strip():
        raise ValueError(f"Integration base cannot be resolved in repository: {base}")
    if _git(main_root, "merge-base", "--is-ancestor", head, resolved.stdout.strip(), check=False).returncode != 0:
        raise ValueError(f"Worktree branch is not merged into {base}: {path}")
    unusual = _unusual_ignored(path)
    if unusual and not allow_unusual_ignored:
        raise ValueError(
            f"Worktree has {len(unusual)} unusual ignored files (preserve or set "
            f"allow_unusual_ignored): {unusual[:5]}"
        )
    return main_root, base, unusual


def _prepare(action, allowed_roots, seven_zip):
    if not isinstance(action, dict) or "action" not in action or "path" not in action:
        raise ValueError("Each action needs action and path")
    kind = action["action"]
    path = Path(os.path.abspath(str(action["path"])))
    if not any(_norm(path) == _norm(root) for root in allowed_roots) and not _is_within(path, allowed_roots):
        raise ValueError(f"Path outside allowed roots: {path}")
    if any(_norm(path) == _norm(root) for root in allowed_roots):
        raise ValueError(f"Refusing to remove an allowed root itself: {path}")
    storage.validate_path(path)
    meta = os.lstat(storage.native_path(path))
    if kind == "remove_file":
        if not stat.S_ISREG(meta.st_mode):
            raise ValueError(f"Expected regular file: {path}")
        expected = action.get("expected_bytes")
        if expected is not None and meta.st_size != int(expected):
            raise ValueError(f"Size mismatch for {path}: {meta.st_size} != {expected}")
        expected_hash = action.get("expected_sha256")
        if expected_hash:
            actual = _file_sha256(path)
            if actual.lower() != expected_hash.lower():
                raise ValueError(f"SHA-256 mismatch for {path}")
        archive = action.get("archive")
        archive_sha = None
        if archive:
            archive_path = Path(os.path.abspath(str(archive["path"])))
            if not _is_within(archive_path, allowed_roots):
                raise ValueError(f"Archive outside allowed roots: {archive_path}")
            archive_sha, members = _verify_archive(archive_path, archive.get("sha256"), seven_zip)
            _verify_file_correspondence(path, members, archive)
        return {"action": kind, "path": str(path), "bytes": meta.st_size, "archive": archive,
                "archive_sha256": archive_sha}
    if kind == "remove_tree":
        if not stat.S_ISDIR(meta.st_mode):
            raise ValueError(f"Expected directory: {path}")
        total, files = _tree_files(path)
        expected = action.get("expected_bytes")
        if expected is not None and total != int(expected):
            raise ValueError(f"Tree size mismatch for {path}: {total} != {expected}")
        archive = action.get("archive")
        archive_sha = None
        if archive:
            archive_path = Path(os.path.abspath(str(archive["path"])))
            if not _is_within(archive_path, allowed_roots):
                raise ValueError(f"Archive outside allowed roots: {archive_path}")
            archive_sha, members = _verify_archive(archive_path, archive.get("sha256"), seven_zip)
            _verify_tree_correspondence(files, members)
        return {"action": kind, "path": str(path), "bytes": total, "files": len(files),
                "archive": archive, "archive_sha256": archive_sha}
    if kind == "remove_worktree":
        main_root, base, unusual = check_worktree(
            path, action.get("base"), bool(action.get("allow_unusual_ignored", False))
        )
        total, _ = _measure_tree(path)
        return {"action": kind, "path": str(path), "bytes": total, "main_root": str(main_root),
                "base": base, "unusual_ignored_allowed": len(unusual)}
    raise ValueError(f"Unknown action: {kind}")


def _free_bytes(path):
    return shutil.disk_usage(str(path)).free


def _validate_archive_survival(actions, journal=None):
    targets, archives = [], []
    for action in actions:
        if not isinstance(action, dict):
            continue
        kind = action.get("action")
        if kind in {"remove_file", "remove_tree", "remove_worktree"} and action.get("path"):
            targets.append(Path(os.path.abspath(str(action["path"]))))
        archive = action.get("archive")
        if archive:
            if not isinstance(archive, dict) or not archive.get("path"):
                raise ValueError(f"Archive needs a path: {action.get('path')}")
            archives.append(Path(os.path.abspath(str(archive["path"]))))
    for archive_path in archives:
        for target in targets:
            if _is_within(archive_path, [target]):
                raise ValueError(f"Required recovery archive would be removed by the plan: {archive_path}")
    if journal is not None:
        journal_path = Path(os.path.abspath(str(journal)))
        for target in targets:
            if _is_within(journal_path, [target]):
                raise ValueError(f"Journal destination would be removed by the plan: {journal_path}")


def _journal_write(stream, row):
    stream.write(json.dumps(row) + "\n")
    stream.flush()
    os.fsync(stream.fileno())


def run_plan(plan, allowed_roots, apply=False, journal=None, seven_zip=None):
    """Validate all actions, then remove them only when apply is true."""
    allowed = [os.path.abspath(str(root)) for root in allowed_roots]
    if not allowed:
        raise ValueError("At least one --allow-root is required")
    actions = plan.get("actions") if isinstance(plan, dict) else plan
    if not isinstance(actions, list) or not actions:
        raise ValueError("Plan needs a non-empty actions list")
    _validate_archive_survival(actions, journal)
    prepared = [_prepare(action, allowed, seven_zip) for action in actions]
    results = []
    journal_stream = None
    try:
        if apply and journal:
            journal_path = Path(os.path.abspath(str(journal)))
            journal_path.parent.mkdir(parents=True, exist_ok=True)
            journal_stream = journal_path.open("a", encoding="utf-8")
        for action, item in zip(actions, prepared):
            row = {"action": item["action"], "path": item["path"], "bytes": item["bytes"],
                   "status": "validated"}
            base = {"action": item["action"], "path": item["path"], "bytes": item["bytes"],
                    "category": action.get("category"), "reason": action.get("reason")}
            if "files" in item:
                base["files"] = item["files"]
            if apply:
                if journal_stream:
                    _journal_write(journal_stream, {
                        **base, "status": "intent", "time": datetime.now(UTC).isoformat(),
                    })
                target_parent = Path(item["path"]).parent
                before = _free_bytes(target_parent)
                try:
                    if item["action"] == "remove_file":
                        _unlink(item["path"])
                    elif item["action"] == "remove_tree":
                        storage.validate_path(Path(item["path"]))
                        _rmtree(item["path"])
                    elif item["action"] == "remove_worktree":
                        main_root = item["main_root"]
                        _git(main_root, "worktree", "remove", "--force", item["path"])
                        _git(main_root, "worktree", "prune")
                        if os.path.exists(item["path"]):
                            raise ValueError(f"Worktree still exists after removal: {item['path']}")
                except Exception as exc:
                    if journal_stream:
                        _journal_write(journal_stream, {
                            **base, "status": "failed", "error": str(exc),
                            "time": datetime.now(UTC).isoformat(),
                        })
                    raise
                row["status"] = "removed"
                row["free_before"] = before
                row["free_after"] = _free_bytes(target_parent)
                row["time"] = datetime.now(UTC).isoformat()
                if journal_stream:
                    _journal_write(journal_stream, {
                        **base, "status": "removed", "free_before": row["free_before"],
                        "free_after": row["free_after"], "time": row["time"],
                    })
            else:
                row["status"] = "would-remove"
            results.append(row)
    finally:
        if journal_stream:
            journal_stream.close()
    return results


def _write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        staging = Path(stream.name)
        try:
            json.dump(data, stream, indent=1)
            stream.write("\n")
            stream.close()
            staging.replace(path)
        finally:
            staging.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    scan_parser = commands.add_parser("inventory", help="read-only classified inventory")
    scan_parser.add_argument("--root", action="append", required=True, help="explicit root directory")
    scan_parser.add_argument("--output", required=True, help="private catalog JSON (outside Git)")
    scan_parser.add_argument("--summary", help="optional sanitized aggregate summary JSON")
    scan_parser.add_argument("--min-duplicate-bytes", type=int, default=1 << 20)
    scan_parser.add_argument("--hash-duplicates", action="store_true")
    scan_parser.add_argument("--hash-budget", type=int, default=0)
    apply_parser = commands.add_parser("apply", help="validate or apply an explicit cleanup plan")
    apply_parser.add_argument("plan")
    apply_parser.add_argument("--allow-root", action="append", required=True)
    apply_parser.add_argument("--apply", action="store_true", help="perform removals (default: dry run)")
    apply_parser.add_argument("--journal", help="append-only removed-item journal")
    apply_parser.add_argument("--seven-zip", help="7z executable for .7z verification")
    args = parser.parse_args(argv)
    if args.command == "inventory":
        if args.hash_duplicates and args.hash_budget <= 0:
            parser.error("--hash-duplicates requires a positive --hash-budget")
        allocation = storage.WindowsAllocation() if os.name == "nt" else storage.posix_allocation
        catalog, summary = inventory(
            args.root, allocation, args.min_duplicate_bytes, args.hash_duplicates, args.hash_budget
        )
        _write_json(args.output, catalog)
        if args.summary:
            _write_json(args.summary, summary)
        print(json.dumps(summary, indent=1))
    else:
        plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
        results = run_plan(plan, args.allow_root, args.apply, args.journal, args.seven_zip)
        print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
