"""Prove which laboratory controller an installation will actually run.

A correction is in force only when the code that runs contains it. PRs #279 and
#281 each found the shared installed controller byte-identical to a revision
*before* the corrections merged in PR #276, on a base commit that already
contained them: the launch raised the defect the reviewed source had fixed, and
nothing in ``--help``, the version string or a passing import showed it.

This module reports an explicit identity for the installed controller: the digest
of every Python module in the installed package, one installation digest over
those digests, the wheel hash the distribution recorded when it was installed, and
any other installation that could shadow the imported one.

The identity is the whole package, not a hand-kept list of launch-critical
modules. A launch also depends on internal modules outside ``lab``:
``lab.launch`` and ``lab.resources`` verify process termination with
``observer.process_health``, and both reach ``supervisor.process_tree`` for
process-tree state. A list of six laboratory modules reported a matching
controller while a stale copy of either dependency was installed. Walking the
package cannot forget a module that a later change adds.

It reads files only. It opens no registry, takes no reservation, starts no
emulator and uses no network, so a campaign can run it before it reserves
anything. Version strings are not evidence: two installations with one version can
differ in one module, which is what these digests compare.
"""

import hashlib
import importlib.machinery
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import sys

#: The distribution, console script and entry point this repository ships.
DISTRIBUTION = "deskmate-formats"
ENTRY_POINT = "deskmate-lab"
ENTRY_TARGET = "deskmate_formats.lab.cli:main"
PACKAGE = "deskmate_formats"
LAB = "lab"

#: Identifies the digest scheme. Digests are comparable only within one scheme, so
#: the value travels with every report.
SCHEME = "package-tree-sha256-v1"

#: Modules an installation cannot run a launch without, including the internal
#: dependencies a launch reaches. Presence is checked; the identity covers the whole
#: package, so this tuple never decides what is compared.
ANCHORS = (
    "__init__.py",
    "automation/client.py",
    "lab/__init__.py",
    "lab/capacity.py",
    "lab/cli.py",
    "lab/launch.py",
    "lab/launcher.py",
    "lab/resources.py",
    "observer/_private_storage.py",
    "observer/events.py",
    "observer/process_health.py",
    "supervisor/process_tree.py",
)


def digest(path):
    """SHA-256 of one file's exact bytes."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def module_digests(directory):
    """Digest of every Python module in a package tree, keyed by relative path.

    Keys are POSIX-style and relative, so one tree can be compared with another on
    a different volume, and a module that moves reads as a change. Bytecode caches
    are build output, not source, and are skipped.
    """
    directory = Path(directory)
    found = {}
    for path in sorted(directory.rglob("*.py")):
        if "__pycache__" in path.parts or not path.is_file():
            continue
        found[path.relative_to(directory).as_posix()] = digest(path)
    return found


def installation_digest(digests):
    """One value identifying a set of module contents, independent of input order.

    Names are part of the payload, so a package that renames or drops a module
    cannot produce the digest of one that has it. The scheme is part of it too, so
    a digest from an older inventory can never read as a match.
    """
    payload = [SCHEME]
    payload.extend(f"{name}\0{value}" for name, value in sorted(digests.items()))
    return hashlib.sha256("\n".join(payload).encode("utf-8")).hexdigest()


def compare(installed, reference):
    """A tree-by-tree comparison, naming what is stale, missing and unexpected.

    A module only the reference has is missing from the installation. A module only
    the installation has is unexpected there: the source cannot produce it, so one
    of the two trees is not the revision it claims. Both are defects, named apart.
    """
    shared = set(installed) & set(reference)
    differences = sorted(name for name in shared
                         if installed[name] != reference[name])
    missing = sorted(set(reference) - set(installed))
    unexpected = sorted(set(installed) - set(reference))
    return {
        "differences": differences,
        "missing": missing,
        "unexpected": unexpected,
        "matches": not (differences or missing or unexpected),
    }


def package_directory():
    """The package directory this interpreter actually imports."""
    spec = importlib.util.find_spec(PACKAGE)
    if spec is None or spec.origin is None:
        raise RuntimeError("the deskmate_formats package is not importable")
    return Path(spec.origin).resolve().parent


def _entry(value):
    """One ``sys.path`` entry as a directory.

    An empty entry is not a missing entry: it means the current directory, which is
    what ``sys.path`` contains for a script run from its own folder. Skipping it
    would miss an installation that shadows the imported one.
    """
    return Path.cwd() if not value else Path(value)


def package_position(package, path=None):
    """Where one installation sits in path order, or None when it is unreachable."""
    entries = sys.path if path is None else path
    for index, entry in enumerate(entries):
        candidate = _entry(entry) / PACKAGE / "__init__.py"
        try:
            if candidate.is_file() and candidate.resolve().parent == Path(package).resolve():
                return index
        except OSError:
            continue
    return None


def shadow_candidates(package=None, path=None):
    """Other places this package is installed, in path order.

    A second installation *earlier* on the path is invisible to a version check and
    can still own the console script, so an ambiguous installation is reported
    rather than resolved by preference. A later one is reported separately: a
    developer running from a checkout has one, and it cannot shadow anything.
    Two entries that reach one file through different spellings are one
    installation, not two.
    """
    package = Path(package_directory() if package is None else package).resolve()
    entries = sys.path if path is None else path
    found, seen = [], set()
    for entry in entries:
        candidate = _entry(entry) / PACKAGE / "__init__.py"
        try:
            if not candidate.is_file():
                continue
            resolved = candidate.resolve()
        except OSError:
            continue
        if resolved.parent == package or resolved in seen:
            continue
        seen.add(resolved)
        found.append(resolved.parent)
    return found


def source_package(root):
    """The package directory inside a checkout, ``src`` tree, package or lab directory."""
    root = Path(root)
    if root.name == LAB and (root / "launch.py").is_file():
        parent = root.parent
        if (parent / "__init__.py").is_file():
            return parent.resolve()
    for candidate in (root, root / "src" / PACKAGE, root / PACKAGE):
        if (candidate / "__init__.py").is_file() and (candidate / LAB / "launch.py").is_file():
            return candidate.resolve()
    return None


def module_origins(package):
    """Where each anchor module resolves, without importing it."""
    package = Path(package).resolve()
    origins = {}
    for name in ANCHORS:
        relative = name[:-3].replace("/", ".")
        parent = relative.rpartition(".")[0]
        search = [str(package / Path(parent.replace(".", "/")))] if parent else [str(package)]
        spec = importlib.machinery.PathFinder.find_spec(f"{PACKAGE}.{relative}", search)
        origins[name] = (None if spec is None or spec.origin is None
                         else str(Path(spec.origin).resolve()))
    return origins


def installed_package(distribution, imported=None):
    """The package directory the distribution metadata records, when it exists.

    This is the controller a launch would run. It is reported apart from the
    imported package so a source-tree run can show that it checked nothing but
    itself, and so a stale installation beside the checkout is named.
    """
    recorded = distribution.get("package_location")
    if not recorded:
        return None
    path = Path(recorded)
    try:
        if imported is not None and path.resolve() == Path(imported).resolve():
            return None
    except OSError:
        return None
    return path if (path / "__init__.py").is_file() else None


def _describe(result):
    """One line naming what a comparison found."""
    parts = []
    if result["differences"]:
        parts.append("differs: " + ", ".join(result["differences"]))
    if result["missing"]:
        parts.append("missing: " + ", ".join(result["missing"]))
    if result["unexpected"]:
        parts.append("unexpected: " + ", ".join(result["unexpected"]))
    return "; ".join(parts)


def _inside(path, root):
    path, root = Path(path).resolve(), Path(root).resolve()
    return path == root or root in path.parents


def origin_consistency(package, distribution):
    """Whether imported modules and distribution metadata describe one installation.

    Three outcomes, named rather than folded into a boolean. ``installed``: the
    metadata records this package directory. ``checkout``: the imported package sits
    outside the metadata's installation, as a ``PYTHONPATH`` checkout does; that is
    reported, not failed, because it cannot shadow the installed controller.
    ``inconsistent``: the package is inside the installation but not where its
    metadata says, which is a mixed installation and fails.
    """
    package = Path(package).resolve()
    origins = module_origins(package)
    outside = sorted(name for name, origin in origins.items()
                     if origin is None or not _inside(Path(origin), package))
    location = distribution.get("location")
    recorded = distribution.get("package_location")
    recorded = None if recorded is None else Path(recorded).resolve()
    inside_location = location is not None and _inside(package, Path(location))
    same = recorded is not None and recorded == package
    if outside:
        kind, ok = "inconsistent", False
        detail = ("these anchor modules do not come from the imported package: "
                  + ", ".join(outside))
    elif same:
        kind, ok = "installed", True
        detail = "the imported package is the package the distribution metadata records"
    elif inside_location:
        kind, ok = "inconsistent", False
        detail = ("the imported package is inside the installation but the metadata "
                  "records a different package directory")
    else:
        kind, ok = "checkout", True
        detail = ("the imported package is outside the installation's metadata "
                  "location: running from a source tree, not from the distribution")
    return {
        "ok": ok,
        "kind": kind,
        "detail": detail,
        "origins": origins,
        "outside_package": outside,
        "distribution_package": None if recorded is None else str(recorded),
        "same_installation": same,
    }


def _wheel_hash(distribution):
    """The wheel hash the installer recorded, without the location it came from.

    ``direct_url.json`` also carries the wheel's own path, which is a private
    laboratory locator. Only the hash is returned; a report is publishable.
    """
    raw = distribution.read_text("direct_url.json")
    if not raw:
        return None, "the installer recorded no direct_url.json, so no wheel hash"
    try:
        parsed = json.loads(raw)
    except ValueError:
        return None, "direct_url.json is not readable as JSON"
    archive = parsed.get("archive_info")
    if not isinstance(archive, dict):
        return None, "no archive information was recorded"
    single = archive.get("hash")
    if isinstance(single, str) and single:
        algorithm, _, value = single.partition("=")
        return (value or algorithm), None
    hashes = archive.get("hashes")
    if isinstance(hashes, dict) and isinstance(hashes.get("sha256"), str):
        return hashes["sha256"], None
    return None, "no archive hash was recorded"


def distribution_identity(package=None):
    """What the installed metadata claims, and whether its console script agrees."""
    try:
        distribution = importlib.metadata.distribution(DISTRIBUTION)
    except importlib.metadata.PackageNotFoundError:
        return {"installed": False,
                "detail": "no installed distribution metadata for this interpreter"}
    entry_points = [item for item in distribution.entry_points
                    if item.name == ENTRY_POINT]
    wheel_sha256, wheel_note = _wheel_hash(distribution)
    result = {
        "installed": True,
        "version": distribution.version,
        "location": str(Path(distribution.locate_file("")).resolve()),
        "entry_points": [f"{item.name} = {item.value}" for item in entry_points],
        "entry_point_matches": (len(entry_points) == 1
                                and entry_points[0].value == ENTRY_TARGET),
        "wheel_sha256": wheel_sha256,
        "wheel_note": wheel_note,
    }
    if package is not None:
        try:
            recorded = Path(distribution.locate_file(PACKAGE)).resolve()
        except (OSError, TypeError):
            recorded = None
        result["package_location"] = None if recorded is None else str(recorded)
    return result


def report(source=None, expect=None):
    """Report the installed controller's identity and every comparison it can make.

    ``source`` is a checkout, ``src`` tree or package directory to compare against.
    ``expect`` is an installation digest that must match. ``ok`` is True only when
    every check passed, so an unreadable or surprising installation fails instead
    of passing quietly.

    ``verdict`` keeps the kinds of success apart. ``verified`` means the imported
    package is the installed controller and a caller-supplied source revision or
    digest was compared and matched. ``inventory-only`` means the installed
    controller was read and compared with nothing, so it shows what is installed
    and not which revision it is. ``checkout`` means the interpreter imported a
    source tree: that tree can match itself, but the result says nothing about the
    installation a launch would run, so it never reads as ``verified``.
    ``failed`` means a check failed.
    """
    package = package_directory()
    digests = module_digests(package)
    identity = installation_digest(digests)
    distribution = distribution_identity(package)
    origins = origin_consistency(package, distribution)
    home = package_position(package)
    shadows, later = [], []
    for candidate in shadow_candidates(package):
        position = package_position(candidate)
        if home is None or position is None or position < home:
            shadows.append(str(candidate))
        else:
            later.append(str(candidate))
    absent = sorted(name for name in ANCHORS if name not in digests)
    checks = [
        {"check": "modules_present", "ok": not absent,
         "detail": ("every module a launch needs is installed, including the internal "
                    "dependencies a launch reaches" if not absent
                    else "missing: " + ", ".join(absent))},
        {"check": "entry_point", "ok": distribution.get("entry_point_matches") is True,
         "detail": ("deskmate-lab points at the packaged controller"
                    if distribution.get("entry_point_matches") is True
                    else "the console script does not point at " + ENTRY_TARGET)},
        {"check": "origins_consistent", "ok": origins["ok"], "detail": origins["detail"]},
        {"check": "no_shadow_installation", "ok": not shadows,
         "detail": ("no other installation precedes this one on the path"
                    if not shadows
                    else "another installation precedes this one: " + "; ".join(shadows))},
    ]
    result = {
        "identity_scheme": SCHEME,
        "interpreter": sys.executable,
        "package": str(package),
        "modules": digests,
        "module_count": len(digests),
        "installation_digest": identity,
        "distribution": distribution,
        "origins": origins,
        "shadows": shadows,
        "also_installed": later,
        "installed": None,
        "source": None,
        "verified_against": False,
        "checks": checks,
    }
    reference = None
    directory = None
    if source is not None:
        directory = source_package(source)
        comparison = {"requested": str(Path(source)),
                      "package": None if directory is None else str(directory)}
        if directory is None:
            comparison["error"] = "no Python package at that path; nothing compared"
            checks.append({"check": "matches_source", "ok": False,
                           "detail": comparison["error"]})
        else:
            reference = module_digests(directory)
            verdict = compare(digests, reference)
            comparison["modules"] = reference
            comparison["module_count"] = len(reference)
            comparison["installation_digest"] = installation_digest(reference)
            comparison.update(verdict)
            detail = ("every module matches the source" if verdict["matches"]
                      else _describe(verdict))
            checks.append({"check": "matches_source", "ok": verdict["matches"],
                           "detail": detail})
            result["verified_against"] = True
        result["source"] = comparison
    if expect is not None:
        matches = str(expect).strip().lower() == identity
        checks.append({"check": "matches_expected_digest", "ok": matches,
                       "detail": ("the installation digest is the expected one" if matches
                                  else "expected a different installation digest")})
        result["verified_against"] = True
    recorded = (installed_package(distribution, package)
                if origins["kind"] == "checkout" else None)
    if recorded is not None:
        # A checkout is not the controller. Report the installation it stands beside
        # so a stale one is visible instead of implied by a clean checkout.
        installed_digests = module_digests(recorded)
        state = {
            "package": str(recorded),
            "module_count": len(installed_digests),
            "installation_digest": installation_digest(installed_digests),
        }
        if reference is not None:
            state.update(compare(installed_digests, reference))
        result["installed"] = state
    result["ok"] = all(item["ok"] for item in checks)
    if not result["ok"]:
        result["verdict"] = "failed"
    elif not origins["same_installation"]:
        # A source tree can match itself. That proves the checkout, not the
        # installation a launch would run, so it cannot receive `verified`.
        result["verdict"] = "checkout"
        note = ("checkout only: the imported package is a source tree, not the "
                "installed controller, so this does not show what a launch would "
                "run. Verification needs the installed interpreter outside the "
                "checkout, with PYTHONPATH unset: for example "
                "`python -I -m deskmate_formats.lab.cli preflight --source "
                "<reviewed checkout>`.")
        state = result["installed"]
        if state is not None and state.get("matches") is False:
            note += (" The installed package at " + state["package"]
                     + " does not match the source: " + _describe(state) + ".")
        result["note"] = note
    elif result["verified_against"]:
        result["verdict"] = "verified"
    else:
        result["verdict"] = "inventory-only"
        # A bare inventory shows what is installed and nothing more. Saying so here
        # keeps a green exit from reading as proof that the controller is current.
        result["note"] = ("inventory only: this reports the installed package and "
                          "compared it with nothing, so it does not show that the "
                          "installation matches a reviewed revision. Pass --source or "
                          "--expect to verify.")
    return result
