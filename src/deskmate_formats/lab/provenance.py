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

Metadata is part of the identity, and metadata is easy to get wrong. ``python -m
build`` writes ``src/deskmate_formats.egg-info`` beside the source, and that unit
names the checkout, so comparing it with the imported checkout agrees with itself
while proving nothing about the installation a launch would run. Every reachable
metadata unit is therefore enumerated and classified: only a wheel installation
can qualify the controller; build-tree and editable metadata are named and kept
non-qualifying, and two units that claim the imported package and disagree fail
closed.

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


def _same(left, right):
    """Whether two recorded locations name one directory."""
    if left is None or right is None:
        return False
    try:
        return Path(left).resolve() == Path(right).resolve()
    except OSError:
        return False


def metadata_kind(distribution):
    """What one metadata unit describes: a wheel, an editable install or a build tree.

    A wheel installation is the only kind that proves what a launch runs. An editable
    installation runs the source tree through a path hook, and ``python -m build``
    writes a ``.egg-info`` directory beside the source; both name the checkout the
    interpreter imported, so either would let a checkout agree with itself. The
    kind is read from the metadata itself: an editable marker in ``direct_url.json``,
    then the metadata directory suffix, with a ``RECORD`` member as a last signal.
    """
    raw = distribution.read_text("direct_url.json")
    if raw:
        try:
            parsed = json.loads(raw)
        except ValueError:
            parsed = {}
        info = parsed.get("dir_info") if isinstance(parsed, dict) else None
        if isinstance(info, dict) and info.get("editable") is True:
            return "editable"
    path = getattr(distribution, "_path", None)
    name = "" if path is None else Path(path).name
    if name.endswith(".egg-info"):
        return "source-tree"
    try:
        files = distribution.files or ()
    except (OSError, ValueError):
        files = ()
    if name.endswith(".dist-info") or any(item.name == "RECORD" for item in files):
        return "wheel"
    # Unrecognised metadata cannot prove an installation, so it fails closed by
    # being treated as a build tree.
    return "source-tree"


def _metadata(distribution):
    """The directories one metadata unit names, without reading the package."""
    try:
        location = Path(distribution.locate_file("")).resolve()
    except (OSError, TypeError):
        location = None
    try:
        recorded = Path(distribution.locate_file(PACKAGE)).resolve()
    except (OSError, TypeError):
        recorded = None
    return {
        "version": distribution.version,
        "metadata_kind": metadata_kind(distribution),
        "location": None if location is None else str(location),
        "package_location": None if recorded is None else str(recorded),
    }


def _units(name=DISTRIBUTION):
    """Every metadata unit this interpreter can reach, once, in path order."""
    found, seen = [], set()
    for distribution in importlib.metadata.distributions(name=name):
        try:
            item = _metadata(distribution)
        except (OSError, ValueError):
            continue
        key = (item["version"], item["metadata_kind"], item["location"],
               item["package_location"])
        if key in seen:
            continue
        seen.add(key)
        found.append((distribution, item))
    return found


def distribution_candidates(name=DISTRIBUTION):
    """Every reachable metadata unit, as reportable dictionaries.

    ``importlib.metadata.distribution`` returns only the first unit on the path. A
    built checkout puts its own metadata first, so the installation would be hidden
    by the source tree it is supposed to be compared with.
    """
    return [item for _, item in _units(name)]


def _select(units, package):
    """The metadata unit that best describes the imported package.

    A unit that records the imported package describes what was imported, whatever
    its kind, so it is reported first. Otherwise an editable installation names the
    source tree, then a wheel installation names the controller a launch would run.
    """
    for distribution, item in units:
        if _same(item["package_location"], package):
            return distribution, item
    for kind in ("editable", "wheel"):
        for distribution, item in units:
            if item["metadata_kind"] == kind:
                return distribution, item
    return units[0]


def _claims(distribution, package):
    """Metadata units that record the imported package directory."""
    items = distribution.get("candidates") or []
    if not items and distribution.get("metadata_kind"):
        items = [distribution]
    return [item for item in items
            if _same(item.get("package_location"), package)]


def installed_package(distribution, imported=None):
    """The package directory of the wheel installation beside the imported tree.

    Only wheel metadata is considered. Build-tree and editable metadata name the
    source tree, so using them would compare a checkout with itself. The first wheel
    on the path is the controller a launch would run, and it is reported apart from
    the imported package so a stale installation stays visible.
    """
    items = distribution.get("candidates") or []
    if not items and distribution.get("metadata_kind"):
        items = [distribution]
    for item in items:
        recorded = item.get("package_location")
        if item.get("metadata_kind") != "wheel" or not recorded:
            continue
        if _same(recorded, imported):
            continue
        path = Path(recorded)
        if (path / "__init__.py").is_file():
            return path
    return None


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

    Four outcomes, named rather than folded into a boolean. ``installed``: genuine
    wheel metadata records this package directory, and it is the only outcome that
    can qualify the controller. ``checkout``: the imported package is a source tree,
    either outside the installation or described by build-tree or editable metadata;
    reported, not failed, because it cannot shadow the installed controller.
    ``ambiguous``: more than one metadata unit claims the imported package and they
    do not agree on its kind, so no single identity can be named; fails.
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
    claims = _claims(distribution, package)
    kinds = sorted({item.get("metadata_kind") or "unclassified" for item in claims})
    claimed = kinds[0] if len(kinds) == 1 else None
    same = recorded is not None and recorded == package
    if outside:
        kind, ok = "inconsistent", False
        detail = ("these anchor modules do not come from the imported package: "
                  + ", ".join(outside))
    elif len(kinds) > 1:
        kind, ok = "ambiguous", False
        detail = ("more than one kind of distribution metadata claims the imported "
                  "package (" + ", ".join(kinds) + "), so no single installation "
                  "identity can be named")
    elif claimed == "wheel":
        kind, ok = "installed", True
        detail = "the imported package is the package the wheel metadata records"
    elif claimed is not None:
        kind, ok = "checkout", True
        detail = ("the metadata that describes the imported package is " + claimed
                  + ", not an installed wheel: it describes a source tree, not the "
                  "controller a launch would run")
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
        "claims": [{"metadata_kind": item.get("metadata_kind"),
                    "package_location": item.get("package_location")}
                   for item in claims],
        "distribution_package": None if recorded is None else str(recorded),
        "same_installation": kind == "installed",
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
    """What the reachable metadata claims, and whether its console script agrees.

    ``installed`` is True only for genuine wheel metadata. ``metadata_found`` says
    that some metadata was read, which a built checkout also provides. Every unit is
    listed in ``candidates`` so a build tree and an installation are both visible.
    """
    units = _units()
    if not units:
        return {"metadata_found": False, "installed": False, "candidates": [],
                "detail": "no installed distribution metadata for this interpreter"}
    distribution, selected = _select(units, package)
    entry_points = [item for item in distribution.entry_points
                    if item.name == ENTRY_POINT]
    wheel_sha256, wheel_note = _wheel_hash(distribution)
    result = {
        "metadata_found": True,
        "installed": selected["metadata_kind"] == "wheel",
        "version": selected["version"],
        "metadata_kind": selected["metadata_kind"],
        "location": selected["location"],
        "entry_points": [f"{item.name} = {item.value}" for item in entry_points],
        "entry_point_matches": (len(entry_points) == 1
                                and entry_points[0].value == ENTRY_TARGET),
        "wheel_sha256": wheel_sha256,
        "wheel_note": wheel_note,
        "candidates": [item for _, item in units],
    }
    if package is not None:
        result["package_location"] = selected["package_location"]
    return result


def report(source=None, expect=None):
    """Report the installed controller's identity and every comparison it can make.

    ``source`` is a checkout, ``src`` tree or package directory to compare against.
    ``expect`` is an installation digest that must match. ``ok`` is True only when
    every check passed, so an unreadable or surprising installation fails instead
    of passing quietly.

    ``verdict`` keeps the kinds of success apart. ``verified`` means genuine wheel
    metadata records the imported package — the installed controller — and a
    caller-supplied source revision or digest was compared and matched.
    ``inventory-only`` means the installed controller was read and compared with
    nothing, so it shows what is installed and not which revision it is.
    ``checkout`` means the interpreter imported a source tree: that tree can match
    itself, but the result says nothing about the installation a launch would run.
    Build-tree and editable metadata name the source tree too, so neither can
    receive ``verified``. ``failed`` means a check failed.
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
