"""Bind FR-01B to the reviewed installed laboratory controller.

The FR-01B runner used to compare two modules, ``lab/launch.py`` and
``lab/launcher.py``, with its own checkout. A later correction compared a
hand-kept six-module list. That list was still an allowlist: the runner imports
``automation.pointer`` (``MemoryMouseOracle``, ``PointerError``) directly, and
neither that module nor the dependencies the route imports in turn were covered,
so a stale copy of any of them could change what a native trial executes while
the gate reported a matching controller. A list of executed modules is also
guaranteed to fall behind the next import a source change adds.

This gate therefore checks two measured things instead of a list:

1. **The installation.** ``deskmate_formats.lab.provenance`` runs in the
   installed interpreter, outside every checkout, with ``-I`` so no
   ``PYTHONPATH`` or source tree can answer for the installation. Only
   ``verdict: verified``, ``origins.kind: installed``, exit code 0 and the
   approved package identity, scheme, module count and wheel hash qualify it.
2. **The execution closure.** A second isolated subprocess, in the same owning
   interpreter, imports the modules FR-01B actually uses — launch, launcher,
   resources, process health, process tree, automation client and automation
   pointer — and reports every ``deskmate_formats`` module that then sits in
   ``sys.modules`` with its file and SHA-256. Transitive imports are included
   because they are measured, not listed. Every reported module must resolve
   inside the installation, and the closure digest and module count must be the
   approved ones.
3. **The whole package tree.** The campaign checkout's ``src/deskmate_formats``
   is compared file by file with the installation. Only
   ``PERMITTED_DIFFERENCES`` may differ: the Filer writer under test in this
   campaign. Any other difference, a module only the checkout has, and a module
   only the installation has are refused, so an unexpected checkout module
   cannot ride along under a green verdict.
4. **The modules this process imported.** Every loaded ``deskmate_formats``
   module must resolve inside the installation or this checkout, must be
   byte-identical to the installation (except the permitted writer), and must
   exist in the installation at all. This catches a module that resolves from
   somewhere else entirely, which the tree comparison cannot see.

The approved identity is the reviewed merge commit ``a47bb6c`` measured by
laboratory maintenance 002 (PR #288), not this campaign's branch and not a
development checkout. Nothing here installs, repairs or replaces the shared
controller.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

#: The reviewed merge commit the shared installation was built from.
APPROVED_SOURCE_COMMIT = 'a47bb6c0489d30bd7c6a61b6f82c6ef267f6bbae'
#: Identity scheme of the reviewed provenance interface.
APPROVED_SCHEME = 'package-tree-sha256-v1'
#: Whole-package identity recorded by laboratory maintenance 002.
APPROVED_INSTALLATION_DIGEST = (
    'd47e55d4b0a46ce612a773eff5dbf6cf185580033b891db6accb8aa02144c47b')
#: Wheel the approved installation was built from; provenance, not identity.
APPROVED_WHEEL_SHA256 = (
    'be58fdc676a08cf0eea3162c32dc2d96a4c430fde5df5307509445359aaaa9b5')
#: Module count the approved installation reports.
APPROVED_MODULES = 148
#: The only origin kind that qualifies the controller a launch would run.
APPROVED_ORIGIN_KIND = 'installed'

#: Modules FR-01B imports for laboratory operations and pointer checks. Their
#: names seed the closure; they are not the thing that is compared.
ENTRY_MODULES = (
    'deskmate_formats.automation.client',
    'deskmate_formats.automation.pointer',
    'deskmate_formats.lab.launch',
    'deskmate_formats.lab.launcher',
    'deskmate_formats.lab.resources',
    'deskmate_formats.observer.process_health',
    'deskmate_formats.supervisor.process_tree',
)
#: Identity scheme of the measured execution closure.
EXECUTION_CLOSURE_SCHEME = 'execution-closure-sha256-v1'
#: Modules the entry modules loaded in the approved installation, including the
#: transitive dependencies a hand-kept list missed.
APPROVED_CLOSURE_MODULES = 14
#: Digest of those modules and their contents, measured from the installation.
APPROVED_CLOSURE_DIGEST = (
    'eed6d01968f843cfb86025211d39f77bb7ca7dac1efd00c275ae252595b34633')

#: Paths allowed to differ between this checkout and the approved installation.
#: The Filer writer under test is the campaign's own subject; nothing else is.
PERMITTED_DIFFERENCES = ('filer_writer.py',)

#: A reviewed merge that landed after the approved installation was built.
#: CI-OPT-004 (PR #289) stopped a packaged module from inserting the checkout on
#: ``sys.path`` at import. Application library 004 (PR #332) later synchronized
#: the same packaged audit mirror with the canonical tool to carry its
#: path-specific Outliner ``.out`` and Macro Companion ``.dat`` fixture allowlist.
#: The module is not part of this route's execution closure, so it cannot change
#: what a launch runs, but its bytes differ from the installation. It may differ
#: only at exactly this reviewed digest, so a stale copy, another revision or an
#: arbitrary edit is still refused; the Filer writer remains the only campaign
#: difference.
REVIEWED_POST_INSTALLATION_MERGES = {
    'supervisor/repository_audit.py':
        '1c51567c4abd237caa94f1d90bde5657f2159ef698b951a74cc5ef71de12f5a1',
}

#: Checks the provenance report must have passed, by name.
REQUIRED_CHECKS = ('modules_present', 'entry_point', 'origins_consistent',
                   'no_shadow_installation', 'matches_expected_digest')

#: The isolated probe. It runs with ``-I`` in a temporary working directory, so
#: the only importable ``deskmate_formats`` is the installed one. It prints the
#: closure as JSON; anything else is refused as an unreadable report.
PROBE_SOURCE = r'''
import hashlib, importlib, json, pathlib, sys

names = json.loads(sys.argv[1])
failures = []
for name in names:
    try:
        importlib.import_module(name)
    except Exception as exc:
        failures.append({"module": name,
                         "error": "%s: %s" % (type(exc).__name__, exc)})
root = importlib.import_module("deskmate_formats")
package = pathlib.Path(root.__file__).resolve().parent
modules = {}
for name, module in sorted(sys.modules.items()):
    if name != "deskmate_formats" and not name.startswith("deskmate_formats."):
        continue
    origin = getattr(module, "__file__", None)
    if not origin or not origin.endswith(".py"):
        continue
    path = pathlib.Path(origin).resolve()
    modules[name] = {"file": str(path),
                     "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
print(json.dumps({"ok": not failures, "package": str(package),
                  "modules": modules, "failures": failures}))
'''


def sha256_file(path):
    """SHA-256 of one file's exact bytes."""
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def _inside(path, root):
    path, root = Path(path).resolve(), Path(root).resolve()
    return path == root or root in path.parents


def _environment():
    """The current environment without ``PYTHONPATH``."""
    return {name: value for name, value in os.environ.items()
            if name.upper() != 'PYTHONPATH'}


def _failed(message):
    """A refusal in the shape every consumer of these reports expects."""
    return {'ok': False, 'verdict': 'failed', 'error': message}


def installed_report(interpreter=None, *, timeout=180, run=None):
    """Run the installed controller's own provenance preflight and read it.

    The interpreter is the one that owns the console script, the working
    directory is outside every checkout, ``-I`` ignores ``PYTHONPATH`` and the
    user site directory, and ``PYTHONPATH`` is removed from the environment as
    well. The command compares the installation with the approved digest, so an
    inventory-only run cannot be mistaken for verification.
    """
    interpreter = Path(interpreter or sys.executable)
    command = [str(interpreter), '-I', '-m', 'deskmate_formats.lab.cli',
               'preflight', '--expect', APPROVED_INSTALLATION_DIGEST]
    runner = subprocess.run if run is None else run
    try:
        result = runner(command, cwd=tempfile.gettempdir(), env=_environment(),
                        capture_output=True, text=True, timeout=timeout,
                        check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        return _failed('the installed controller preflight could not run '
                       f'({type(exc).__name__}: {exc})')
    try:
        report = json.loads(result.stdout)
    except (TypeError, ValueError):
        detail = (result.stderr or result.stdout or '').strip()
        return _failed('the installed controller preflight returned no readable '
                       f'report ({detail[-400:]})')
    if not isinstance(report, dict):
        return _failed('the installed controller preflight did not return a JSON '
                       'object; an unreadable report cannot qualify the controller')
    report['exit_code'] = result.returncode
    return report


def report_problems(report):
    """Refuse any installation that is not the approved reviewed controller."""
    if not isinstance(report, dict):
        return ['the installed controller report is not a JSON object']
    if report.get('error'):
        return [report['error']]
    problems = []
    exit_code = report.get('exit_code')
    if exit_code is not None and exit_code != 0:
        problems.append('the installed controller preflight exited '
                        f'{exit_code}: a failed or contradictory subprocess run '
                        'cannot qualify the controller')
    if report.get('ok') is not True:
        problems.append('the installed controller preflight did not pass')
    verdict = report.get('verdict')
    if verdict != 'verified':
        problems.append(f'installed controller verdict is {verdict!r}, not '
                        "'verified': an inventory-only, checkout or failed run "
                        'does not qualify the controller a launch would run')
    if report.get('identity_scheme') != APPROVED_SCHEME:
        problems.append('the installed controller reports identity scheme '
                        f"{report.get('identity_scheme')!r}, not {APPROVED_SCHEME!r}")
    if report.get('installation_digest') != APPROVED_INSTALLATION_DIGEST:
        problems.append('the installed controller digest '
                        f"{report.get('installation_digest')!r} is not the reviewed "
                        f'{APPROVED_INSTALLATION_DIGEST}; the shared installation is '
                        'stale or a different revision')
    if report.get('module_count') != APPROVED_MODULES:
        problems.append('the installed controller has '
                        f"{report.get('module_count')!r} modules, not the reviewed "
                        f'{APPROVED_MODULES}')
    origins = report.get('origins') or {}
    if origins.get('kind') != APPROVED_ORIGIN_KIND:
        problems.append('the controller the interpreter would run has origin kind '
                        f"{origins.get('kind')!r}, not {APPROVED_ORIGIN_KIND!r}: a "
                        'checkout, editable or ambiguous installation does not '
                        'qualify the installed controller')
    checks = {item.get('check'): item.get('ok')
              for item in report.get('checks') or [] if isinstance(item, dict)}
    failed = [name for name in REQUIRED_CHECKS if checks.get(name) is not True]
    if failed:
        problems.append('the installed controller preflight did not pass: '
                        + ', '.join(failed))
    distribution = report.get('distribution') or {}
    if distribution.get('metadata_kind') != 'wheel' or distribution.get('installed') is not True:
        problems.append('the distribution metadata is not an installed wheel; a '
                        'build tree or editable installation cannot qualify the '
                        'controller')
    if distribution.get('wheel_sha256') != APPROVED_WHEEL_SHA256:
        problems.append('the recorded wheel hash is not the reviewed artifact')
    if distribution.get('entry_point_matches') is not True:
        problems.append('the deskmate-lab entry point does not name the packaged '
                        'controller')
    for key in ('shadows', 'also_installed'):
        if report.get(key):
            problems.append(f'the installed controller is shadowed by {report[key]!r}')
    return problems


def closure_digest(modules):
    """One value identifying a set of executed modules and their contents.

    The scheme and each module name are part of the payload, so a closure that
    gains, loses, renames or changes a module cannot reproduce it.
    """
    payload = [EXECUTION_CLOSURE_SCHEME]
    payload.extend(f'{name}\0{item["sha256"]}' for name, item in sorted(modules.items()))
    return hashlib.sha256('\n'.join(payload).encode('utf-8')).hexdigest()


def closure_probe(interpreter=None, *, timeout=120, run=None):
    """Measure the installed controller's execution closure in its own process.

    The probe imports the entry modules in the owning interpreter with ``-I``
    from a temporary directory and reports every ``deskmate_formats`` module
    that ends up in ``sys.modules``. Importing is what makes the answer complete:
    a transitive dependency nobody listed is measured anyway.
    """
    interpreter = Path(interpreter or sys.executable)
    command = [str(interpreter), '-I', '-c', PROBE_SOURCE,
               json.dumps(list(ENTRY_MODULES))]
    runner = subprocess.run if run is None else run
    try:
        result = runner(command, cwd=tempfile.gettempdir(), env=_environment(),
                        capture_output=True, text=True, timeout=timeout,
                        check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        return _failed('the controller import probe could not run '
                       f'({type(exc).__name__}: {exc})')
    try:
        payload = json.loads(result.stdout)
    except (TypeError, ValueError):
        detail = (result.stderr or result.stdout or '').strip()
        return _failed('the controller import probe returned no readable report '
                       f'({detail[-400:]})')
    if not isinstance(payload, dict):
        return _failed('the controller import probe did not return a JSON object')
    payload['exit_code'] = result.returncode
    return payload


def closure_problems(probe, *, installation, expected_modules=None,
                     expected_digest=None):
    """Refuse a closure that is not the approved installation's executed code.

    A module that resolves outside the installation is an unexpected execution
    origin. A missing entry module, a failed import and an unreadable probe are
    each refused by name rather than folded into a boolean.
    """
    if not isinstance(probe, dict):
        return ['the controller import probe returned no report; the execution '
                'closure cannot be verified']
    if probe.get('error'):
        return [probe['error']]
    problems = []
    exit_code = probe.get('exit_code')
    if exit_code is not None and exit_code != 0:
        problems.append(f'the controller import probe exited {exit_code}: a failed '
                        'or partial import cannot qualify the execution closure')
    if probe.get('ok') is not True:
        problems.append('the controller import probe did not import every entry module')
    for item in probe.get('failures') or []:
        if isinstance(item, dict):
            problems.append('the controller import probe could not import '
                            f"{item.get('module')!r}: {item.get('error')}")
    package = probe.get('package')
    installation = Path(installation)
    if not package or not _inside(package, installation) or Path(package).resolve() != installation.resolve():
        problems.append(f'the import probe resolved deskmate_formats from {package!r}, '
                        f'not the approved installation {str(installation)!r}: a shadow '
                        'or checkout answered for the installation')
    modules = probe.get('modules')
    if not isinstance(modules, dict) or not modules:
        problems.append('the controller import probe reported no executed modules')
        return problems
    for name in ENTRY_MODULES:
        if name not in modules:
            problems.append(f'the controller import probe did not execute {name}; the '
                            'execution closure is incomplete')
    for name, item in sorted(modules.items()):
        origin = (item or {}).get('file') if isinstance(item, dict) else None
        if not origin:
            problems.append(f'the executed module {name} has no file')
        elif not _inside(origin, installation):
            problems.append(f'the executed module {name} resolves to {origin}, outside '
                            'the approved installation: unexpected controller execution '
                            'origin')
    measured = {name: item for name, item in modules.items()
                if isinstance(item, dict) and item.get('sha256')}
    if expected_modules is not None and len(measured) != expected_modules:
        problems.append('the executed closure has '
                        f'{len(measured)} modules, not the approved {expected_modules}')
    if expected_digest is not None and closure_digest(measured) != expected_digest:
        problems.append('the executed closure digest '
                        f'{closure_digest(measured)!r} is not the approved '
                        f'{expected_digest}: the modules a launch would run are not the '
                        'reviewed controller')
    return problems


def package_digests(directory):
    """SHA-256 of every file in a package tree, keyed by relative POSIX path.

    Bytecode caches are build output, not source. Everything else counts,
    including package initializers and the licence sidecars, so a tree that gains
    or loses any file is visible.
    """
    directory = Path(directory)
    found = {}
    for path in sorted(directory.rglob('*')):
        if not path.is_file():
            continue
        relative = path.relative_to(directory).as_posix()
        if '__pycache__' in path.parts or relative.endswith('.pyc'):
            continue
        found[relative] = sha256_file(path)
    return found


def reviewed_merge_problems(checkout_digests):
    """Refuse a reviewed post-installation module whose bytes are not its own.

    The allowance is one exact digest per path: a stale copy, a different
    revision or any other module that happens to sit at that path is refused by
    name rather than accepted because the path is listed.
    """
    problems = []
    for relative, expected in sorted(REVIEWED_POST_INSTALLATION_MERGES.items()):
        actual = checkout_digests.get(relative)
        if actual is not None and actual != expected:
            problems.append(f'the checkout {relative} has digest {actual}, not the '
                            f'reviewed post-installation {expected}')
    return problems


def package_tree_problems(checkout, installation, *, permitted=PERMITTED_DIFFERENCES):
    """Compare the whole campaign package tree with the approved installation.

    The writer under test is this campaign's subject, so it is permitted to
    differ. Every other path must be identical: a difference is a stale or
    modified controller module, a module only the checkout has is an unexpected
    executed path, and a module only the installation has means the checkout is
    not the reviewed revision.
    """
    installation = Path(installation)
    checkout = Path(checkout)
    if not checkout.is_dir():
        return [f'the campaign package tree {str(checkout)!r} is not a directory']
    ours, theirs = package_digests(checkout), package_digests(installation)
    permitted = set(permitted)
    problems = []
    problems.extend(reviewed_merge_problems(ours))
    for relative in sorted(set(ours) | set(theirs)):
        if relative in permitted:
            continue
        if (relative in REVIEWED_POST_INSTALLATION_MERGES
                and ours.get(relative) == REVIEWED_POST_INSTALLATION_MERGES[relative]):
            continue
        if relative not in ours:
            problems.append(f'the approved installation has {relative}, which this '
                            'checkout does not: the checkout is stale or incomplete')
        elif relative not in theirs:
            problems.append(f'the checkout has {relative}, which the approved '
                            'installation does not: an unexpected checkout module '
                            'would be executed')
        elif ours[relative] != theirs[relative]:
            problems.append(f'the checkout {relative} differs from the approved '
                            'installation: stale or modified controller dependency')
    return problems


def loaded_modules():
    """The ``deskmate_formats`` modules this process has imported, with digests."""
    found = {}
    for name, module in list(sys.modules.items()):
        if name != 'deskmate_formats' and not name.startswith('deskmate_formats.'):
            continue
        origin = getattr(module, '__file__', None)
        if not origin or not str(origin).endswith('.py'):
            continue
        path = Path(origin).resolve()
        found[name] = {'file': str(path), 'sha256': sha256_file(path)}
    return found


def imported_problems(loaded, *, installation, checkout, permitted=PERMITTED_DIFFERENCES):
    """Check where every already-imported controller module actually came from.

    A module loading from outside the installation and this checkout is an
    unexpected execution origin. One that loads from the checkout must be the
    installation's bytes, except the permitted writer, and one the installation
    does not have at all is refused. This is the check the tree comparison cannot
    make: it sees the interpreter's real answer, not the directory contents.
    """
    installation = Path(installation)
    checkout = Path(checkout)
    permitted = set(permitted)
    problems = []
    for name, item in sorted((loaded or {}).items()):
        origin = (item or {}).get('file') if isinstance(item, dict) else None
        if not origin:
            problems.append(f'the imported controller module {name} has no file')
            continue
        path = Path(origin)
        if _inside(path, installation):
            relative = path.resolve().relative_to(installation.resolve()).as_posix()
        elif _inside(path, checkout):
            relative = path.resolve().relative_to(checkout.resolve()).as_posix()
        else:
            problems.append(f'the imported controller module {name} resolves to {origin}, '
                            'outside the approved installation and this checkout: '
                            'unexpected controller execution origin')
            continue
        if relative in permitted:
            continue
        if (relative in REVIEWED_POST_INSTALLATION_MERGES
                and sha256_file(path) == REVIEWED_POST_INSTALLATION_MERGES[relative]):
            continue
        installed = installation / relative
        if not installed.is_file():
            problems.append(f'the imported controller module {name} ({relative}) is not '
                            'part of the approved installation')
        elif sha256_file(path) != sha256_file(installed):
            problems.append(f'the imported controller module {name} ({relative}) differs '
                            'from the approved installation: stale controller dependency')
    return problems


def route_identity(probe, installation):
    """The execution route a readiness receipt records, as one comparable value."""
    modules = {name: item for name, item in (probe.get('modules') or {}).items()
               if isinstance(item, dict) and item.get('sha256')}
    return {
        'scheme': EXECUTION_CLOSURE_SCHEME,
        'entry_modules': list(ENTRY_MODULES),
        'closure_modules': len(modules),
        'closure_digest': closure_digest(modules),
        'package_files': len(package_digests(installation)),
        'permitted_differences': list(PERMITTED_DIFFERENCES),
    }


def route_check(report, *, installation, checkout, probe=None, loaded=None,
                permitted=PERMITTED_DIFFERENCES,
                expected_closure_digest=None, expected_closure_modules=None):
    """Verify the closure, the whole package tree and the modules this process runs.

    Returns the route identity a readiness receipt binds and the problems found.
    Leaving ``probe`` or ``loaded`` unset measures them here, in subprocesses and
    from ``sys.modules``, so a caller cannot pass a pre-baked answer by default.
    """
    if expected_closure_digest is None:
        expected_closure_digest = APPROVED_CLOSURE_DIGEST
    if expected_closure_modules is None:
        expected_closure_modules = APPROVED_CLOSURE_MODULES
    probe = closure_probe() if probe is None else probe
    problems = closure_problems(probe, installation=installation,
                               expected_modules=expected_closure_modules,
                               expected_digest=expected_closure_digest)
    if problems:
        return None, problems
    problems.extend(package_tree_problems(checkout, installation, permitted=permitted))
    loaded = loaded_modules() if loaded is None else loaded
    problems.extend(imported_problems(loaded, installation=installation,
                                      checkout=checkout, permitted=permitted))
    return route_identity(probe, installation), problems


def binding(report, route=None):
    """The identity a readiness receipt records for the controller it used."""
    distribution = report.get('distribution') or {}
    origins = report.get('origins') or {}
    item = {
        'source_commit': APPROVED_SOURCE_COMMIT,
        'identity_scheme': report.get('identity_scheme'),
        'installation_digest': report.get('installation_digest'),
        'module_count': report.get('module_count'),
        'wheel_sha256': distribution.get('wheel_sha256'),
        'origin_kind': origins.get('kind'),
        'verdict': report.get('verdict'),
        'package': report.get('package'),
    }
    if route is not None:
        item['execution_route'] = route
    return item


def binding_problems(item, *, expected_route=None):
    """Refuse a receipt bound to a controller revision or route this gate cannot approve."""
    if not isinstance(item, dict):
        return ['the readiness receipt records no controller identity']
    problems = []
    expected = {
        'source_commit': APPROVED_SOURCE_COMMIT,
        'identity_scheme': APPROVED_SCHEME,
        'installation_digest': APPROVED_INSTALLATION_DIGEST,
        'module_count': APPROVED_MODULES,
        'wheel_sha256': APPROVED_WHEEL_SHA256,
        'origin_kind': APPROVED_ORIGIN_KIND,
        'verdict': 'verified',
    }
    for key, value in expected.items():
        if item.get(key) != value:
            problems.append(f'the readiness receipt controller {key} is '
                            f'{item.get(key)!r}, not the reviewed {value!r}')
    route = item.get('execution_route')
    if not isinstance(route, dict):
        problems.append('the readiness receipt records no controller execution '
                        'route: it cannot show which controller modules were executed')
        return problems
    if route.get('scheme') != EXECUTION_CLOSURE_SCHEME:
        problems.append('the readiness receipt execution route scheme is '
                        f"{route.get('scheme')!r}, not {EXECUTION_CLOSURE_SCHEME!r}")
    if list(route.get('entry_modules') or []) != list(ENTRY_MODULES):
        problems.append('the readiness receipt execution route was seeded from '
                        f"{route.get('entry_modules')!r}, not the FR-01B entry "
                        'modules')
    if route.get('closure_digest') != APPROVED_CLOSURE_DIGEST:
        problems.append('the readiness receipt execution closure digest is not the '
                        'approved one; the controller modules a launch would run are '
                        'not the reviewed controller')
    if route.get('closure_modules') != APPROVED_CLOSURE_MODULES:
        problems.append('the readiness receipt execution closure has '
                        f"{route.get('closure_modules')!r} modules, not the approved "
                        f'{APPROVED_CLOSURE_MODULES}')
    if list(route.get('permitted_differences') or []) != list(PERMITTED_DIFFERENCES):
        problems.append('the readiness receipt execution route permits '
                        f"{route.get('permitted_differences')!r}, not only "
                        f'{list(PERMITTED_DIFFERENCES)!r}')
    if expected_route is not None:
        for key in ('scheme', 'closure_digest', 'closure_modules', 'entry_modules',
                    'permitted_differences'):
            if route.get(key) != expected_route.get(key):
                problems.append('the readiness receipt was measured on a different '
                                f'controller execution route ({key}: '
                                f'{route.get(key)!r} != {expected_route.get(key)!r})')
                break
    return problems
