"""Prove which laboratory controller an installation will actually run.

A correction is in force only when the code that runs contains it. PRs #279 and
#281 each found the shared installed controller byte-identical to a revision
*before* the corrections merged in PR #276, on a base commit that already
contained them: the launch raised the defect the reviewed source had fixed, and
nothing in ``--help``, the version string or a passing import showed it.

This module reports an explicit identity for the installed controller: the digest
of every module that decides how a launch behaves, one installation digest over
those digests, the wheel hash the distribution recorded when it was installed, and
any other installation that could shadow the imported one. Given a source tree or
an expected digest it also says whether the installation matches.

It reads files only. It opens no registry, takes no reservation, starts no
emulator and uses no network, so a campaign can run it before it reserves
anything. Version strings are not evidence: two installations with one version can
differ in exactly the module that was corrected, which is what these digests
compare.
"""

import hashlib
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

#: Modules whose contents decide how a launch behaves. A stale one of these is the
#: difference between a correction being on disk and being in force. Modules that
#: do not affect a launch are deliberately outside the identity, so an unrelated
#: documentation change in the same package does not read as a stale controller.
MODULES = ("__init__", "capacity", "cli", "launch", "launcher", "resources")


def digest(path):
    """SHA-256 of one file's exact bytes."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def module_digests(directory):
    """Digest of each lab module present in ``directory``, keyed by module name."""
    directory = Path(directory)
    found = {}
    for name in MODULES:
        path = directory / f"{name}.py"
        if path.is_file():
            found[name] = digest(path)
    return found


def installation_digest(digests):
    """One value identifying a set of module contents, independent of input order.

    Names are part of the payload, so a package that renames or drops a module
    cannot produce the digest of one that has it.
    """
    payload = "".join(f"{name}\0{value}\n" for name, value in sorted(digests.items()))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def package_directory():
    """The package directory this interpreter actually imports."""
    spec = importlib.util.find_spec(PACKAGE)
    if spec is None or spec.origin is None:
        raise RuntimeError("the deskmate_formats package is not importable")
    return Path(spec.origin).resolve().parent


def package_position(package, path=None):
    """Where one installation sits in path order, or None when it is unreachable."""
    entries = sys.path if path is None else path
    for index, entry in enumerate(entries):
        if not entry:
            continue
        candidate = Path(entry) / PACKAGE / "__init__.py"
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
        if not entry:
            continue
        candidate = Path(entry) / PACKAGE / "__init__.py"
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


def source_lab(root):
    """The laboratory package inside a checkout, ``src`` tree or package directory."""
    root = Path(root)
    if root.name == LAB and (root / "launch.py").is_file():
        return root.resolve()
    for relative in (Path("src") / PACKAGE / LAB, Path(PACKAGE) / LAB, Path(LAB)):
        candidate = root / relative
        if candidate.is_dir():
            return candidate.resolve()
    return None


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


def distribution_identity():
    """What the installed metadata claims, and whether its console script agrees."""
    try:
        distribution = importlib.metadata.distribution(DISTRIBUTION)
    except importlib.metadata.PackageNotFoundError:
        return {"installed": False,
                "detail": "no installed distribution metadata for this interpreter"}
    entry_points = [item for item in distribution.entry_points
                    if item.name == ENTRY_POINT]
    wheel_sha256, wheel_note = _wheel_hash(distribution)
    return {
        "installed": True,
        "version": distribution.version,
        "location": str(Path(distribution.locate_file("")).resolve()),
        "entry_points": [f"{item.name} = {item.value}" for item in entry_points],
        "entry_point_matches": (len(entry_points) == 1
                                and entry_points[0].value == ENTRY_TARGET),
        "wheel_sha256": wheel_sha256,
        "wheel_note": wheel_note,
    }


def report(source=None, expect=None):
    """Report the installed controller's identity and every comparison it can make.

    ``source`` is a checkout, ``src`` tree or lab directory to compare against.
    ``expect`` is an installation digest that must match. ``ok`` is True only when
    every check passed, so an unreadable or surprising installation fails instead
    of passing quietly; ``verified_against`` says whether a caller-supplied
    reference was actually compared.
    """
    package = package_directory()
    digests = module_digests(package / LAB)
    identity = installation_digest(digests)
    distribution = distribution_identity()
    home = package_position(package)
    shadows, later = [], []
    for candidate in shadow_candidates(package):
        position = package_position(candidate)
        if home is None or position is None or position < home:
            shadows.append(str(candidate))
        else:
            later.append(str(candidate))
    missing = sorted(set(MODULES) - set(digests))
    checks = [
        {"check": "modules_present", "ok": not missing,
         "detail": ("all launch modules are installed" if not missing
                    else "missing: " + ", ".join(missing))},
        {"check": "entry_point", "ok": distribution.get("entry_point_matches") is True,
         "detail": ("deskmate-lab points at the packaged controller"
                    if distribution.get("entry_point_matches") is True
                    else "the console script does not point at " + ENTRY_TARGET)},
        {"check": "no_shadow_installation", "ok": not shadows,
         "detail": ("no other installation precedes this one on the path"
                    if not shadows
                    else "another installation precedes this one: " + "; ".join(shadows))},
    ]
    result = {
        "interpreter": sys.executable,
        "package": str(package),
        "modules": digests,
        "installation_digest": identity,
        "distribution": distribution,
        "shadows": shadows,
        "also_installed": later,
        "source": None,
        "verified_against": False,
        "checks": checks,
    }
    if source is not None:
        directory = source_lab(source)
        comparison = {"requested": str(Path(source)),
                      "lab": None if directory is None else str(directory)}
        if directory is None:
            comparison["error"] = "no laboratory package at that path; nothing compared"
            checks.append({"check": "matches_source", "ok": False,
                           "detail": comparison["error"]})
        else:
            reference = module_digests(directory)
            differences = sorted(name for name in set(reference) | set(digests)
                                 if reference.get(name) != digests.get(name))
            comparison["modules"] = reference
            comparison["installation_digest"] = installation_digest(reference)
            comparison["differences"] = differences
            comparison["matches"] = not differences
            checks.append({"check": "matches_source", "ok": not differences,
                           "detail": ("every launch module matches the source" if
                                      not differences else
                                      "differs: " + ", ".join(differences))})
            result["verified_against"] = True
        result["source"] = comparison
    if expect is not None:
        matches = str(expect).strip().lower() == identity
        checks.append({"check": "matches_expected_digest", "ok": matches,
                       "detail": ("the installation digest is the expected one" if matches
                                  else "expected a different installation digest")})
        result["verified_against"] = True
    result["ok"] = all(item["ok"] for item in checks)
    return result
