"""Bind FR-01B to the reviewed installed laboratory controller.

The FR-01B runner used to compare two modules, ``lab/launch.py`` and
``lab/launcher.py``, with its own checkout. That could not see a stale internal
dependency, could not tell an installed wheel from a build tree, and would have
compared the unmerged writer branch with the shared installation. Its own
checkout also differs from the approved controller in ``filer_writer.py``, so a
whole-package comparison against the checkout would fail for no good reason.

This gate uses the reviewed whole-package identity that the laboratory
maintenance campaign installed, in the form it is meant to be consumed:

1. **The installation.** ``deskmate_formats.lab.provenance`` runs in the
   installed interpreter, outside every checkout, with ``-I`` so no
   ``PYTHONPATH`` or source tree can answer for the installation. Only
   ``verdict: verified`` and ``origins.kind: installed`` qualify it.
2. **The execution route.** The modules FR-01B will actually run — the launch,
   launcher, resource, process-health, process-tree and transport modules —
   must be byte-identical to the approved installation and must resolve inside
   the installation or this checkout. A checkout copy is acceptable only
   because it is the same code the approved installation has; the writer
   branch's own extra module is not part of the route.

The approved identity is the reviewed merge commit ``a47bb6c`` measured by
laboratory maintenance 002, not this campaign's branch and not a development
checkout. Nothing here installs, repairs or replaces the shared controller.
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

#: Modules FR-01B executes for laboratory operations. A launch, a shutdown and
#: a reservation all reach these; a stale copy of any changes what a launch does.
EXECUTION_ROUTE = (
    'automation/client.py',
    'lab/launch.py',
    'lab/launcher.py',
    'lab/resources.py',
    'observer/process_health.py',
    'supervisor/process_tree.py',
)

#: Checks the provenance report must have passed, by name.
REQUIRED_CHECKS = ('modules_present', 'entry_point', 'origins_consistent',
                   'no_shadow_installation', 'matches_expected_digest')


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


def installed_report(interpreter=None, *, timeout=180):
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
    environment = {name: value for name, value in os.environ.items()
                   if name.upper() != 'PYTHONPATH'}
    result = subprocess.run(command, cwd=tempfile.gettempdir(), env=environment,
                            capture_output=True, text=True, timeout=timeout,
                            check=False)
    try:
        report = json.loads(result.stdout)
    except ValueError:
        detail = (result.stderr or result.stdout or '').strip()
        return {'ok': False, 'verdict': 'failed',
                'error': 'the installed controller preflight returned no readable '
                         f'report ({detail[-400:]})'}
    report['exit_code'] = result.returncode
    return report


def report_problems(report):
    """Refuse any installation that is not the approved reviewed controller."""
    if not isinstance(report, dict):
        return ['the installed controller report is not a JSON object']
    if report.get('error'):
        return [report['error']]
    problems = []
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


def binding(report):
    """The identity a readiness receipt records for the controller it used."""
    distribution = report.get('distribution') or {}
    origins = report.get('origins') or {}
    return {
        'source_commit': APPROVED_SOURCE_COMMIT,
        'identity_scheme': report.get('identity_scheme'),
        'installation_digest': report.get('installation_digest'),
        'module_count': report.get('module_count'),
        'wheel_sha256': distribution.get('wheel_sha256'),
        'origin_kind': origins.get('kind'),
        'verdict': report.get('verdict'),
        'package': report.get('package'),
    }


def binding_problems(item):
    """Refuse a receipt bound to a controller revision this gate cannot approve."""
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
    return problems


def route_problems(route, *, installation, checkout):
    """The modules FR-01B will run must be the approved installation's bytes.

    A checkout copy is allowed because this campaign imports its own ``src``
    tree for the writer, but only when the executed modules are identical to
    the installed ones. Anything else is a stale internal dependency or a
    controller execution origin that the approval does not cover.
    """
    installation = Path(installation)
    checkout = Path(checkout)
    problems = []
    for relative in EXECUTION_ROUTE:
        imported = route.get(relative)
        if not imported:
            problems.append(f'the imported {relative} has no file; the execution '
                            'route cannot be verified')
            continue
        path = Path(imported)
        if not path.is_file():
            problems.append(f'the imported {relative} is not a readable file')
            continue
        if not (_inside(path, installation) or _inside(path, checkout)):
            problems.append(f'the imported {relative} resolves to {path}, outside '
                            'the approved installation and this checkout: incorrect '
                            'controller execution origin')
            continue
        installed = installation / relative
        if not installed.is_file():
            problems.append(f'the approved installation has no {relative}')
        elif sha256_file(path) != sha256_file(installed):
            problems.append(f'the imported {relative} differs from the approved '
                            'installation: stale internal controller dependency')
    return problems
