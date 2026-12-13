# Laboratory maintenance 002 — reviewed controller deployment

Campaign: `lab-maintenance-002`, branch
`freebuff/lab-maintenance-002-reviewed-controller-deployment`, approved installation
source `a47bb6c`.

This record replaces the shared installed laboratory controller with the reviewed
merge commit and qualifies the replacement offline. **The shared installation was
replaced.** No emulator was launched, no reservation was taken or released, no
`--attest-stopped` was used, no sealed baseline was touched and no Filer or
Telecommunications native experiment was resumed.

## 1. Maintenance window

Read before any change: `docs/research/lab-maintenance-001.md` section 7, the
[emulator resource ownership](../../docs/research/emulator-resource-ownership.md)
rules and the [campaign protocol](../../CONTRIBUTING.md#agent-assisted-campaigns).

| Observation | Result |
| --- | --- |
| Registry reservations | 0 |
| Active emulator instances | 0 |
| Stale or uncertain resources (`lab diagnose`) | none |
| `86Box.exe` processes on the host | 0 |
| Registered campaigns | 2 before this campaign, 3 after it registered |
| Concurrent instance limit | 3 |

The registry result and the process-table result are separate observations that
agree. Nothing was starting, running, stale or uncertain, so replacement could
proceed without recovery, release or coordination with another campaign.

## 2. Installation reference

The approved source is `a47bb6c0489d30bd7c6a61b6f82c6ef267f6bbae`, the merge of PR
[#284](https://github.com/smartyhall/deskmate-formats/pull/284), which also
incorporates Telecommunications 008. The earlier branch digest is not reused: the
merge adds `telecom/reachability.py` and five tests.

- **Source export.** `git archive a47bb6c`, so the build tree is the commit and not a
  working copy with local edits.
- **Isolated environment.** A virtual environment on the system temp volume, same
  CPython 3.13.17, `build` 1.6.1, `setuptools` 84.2.1, `wheel` 0.48.0, with
  `python -m build --wheel --no-isolation`. No build tool was added to the shared
  interpreter.
- **Wheel.** `deskmate_formats-0.1.0.dev0-py3-none-any.whl`, SHA-256
  `be58fdc676a08cf0eea3162c32dc2d96a4c430fde5df5307509445359aaaa9b5`, 322 members.
- **Member comparison.** All 148 Python modules in the wheel were compared
  byte-for-byte with `git show a47bb6c:src/deskmate_formats/…` **before**
  installation: 148 compared, 0 differences, 0 missing, 0 unexpected.

The expected installation identity is
`d47e55d4b0a46ce612a773eff5dbf6cf185580033b891db6accb8aa02144c47b` under the reviewed
scheme `package-tree-sha256-v1`, measured over 148 modules.

A wheel hash is provenance, not the installation identity: the build is not
bit-reproducible. The package digest is the identity other campaigns compare against.

## 3. Before the change, and rollback

| Item | Observed |
| --- | --- |
| Console entry point | one `deskmate-lab` script, on `PATH` |
| Owning interpreter | CPython 3.13.17, per-user installation |
| Distribution | `deskmate-formats 0.1.0.dev0`, installed by `pip` |
| Entry point value | `deskmate_formats.lab.cli:main` |
| Recorded wheel hash | `697e8e78…ed0bb4e`, the Phase B wheel of maintenance 001 |
| Installation digest | `8102324a59e944f4f05a0d81b126a63566b022e2bd5562b7f6af0751c9695163` over 146 modules |

The before digest and module count are the values maintenance 001 recorded for
`552e9dc`, so the installed controller was still exactly that revision: this
campaign changed nothing between the two measurements.

Compared with `a47bb6c`, the installed tree differed in `lab/cli.py` and
`lab/resources.py`, and lacked `lab/provenance.py` and `telecom/reachability.py`.

**Rollback copy.** The previous package tree, its distribution metadata, the
`deskmate-lab` console script and the original wheel (`697e8e78…ed0bb4e`) were copied
to private storage with a SHA-256 manifest of 469 files, verified in place with
`sha256sum -c`. The manifest, the wheel and the private locators stay outside Git.

No other interpreter or unrelated installation was read or modified.

## 4. Deployment

`python -m pip install --no-deps --force-reinstall --no-index <wheel>`, run by the
interpreter that owns the console script, from a directory outside every checkout
with `PYTHONPATH` unset. No module was copied into the installed package, no editable
checkout was used, and no unreviewed branch was installed.

pip reported the uninstall of `deskmate-formats 0.1.0.dev0` and the install of the
built wheel. It also rewrote the `deskmate-lab` console script, which now records the
new wheel hash.

## 5. Qualification of the actual installation

Run from outside the checkout with `python -I -m deskmate_formats.lab.cli preflight`,
source-tree imports excluded:

| Check | Result |
| --- | --- |
| `verdict` | `verified` |
| `origins.kind` | `installed` |
| `metadata_kind` / `installed` | `wheel` / `true` |
| Installation digest | `d47e55d4…2144c47b`, the approved reference |
| Modules | 148, none missing, none unexpected |
| `matches_source` | `true`, 0 differences |
| `matches_expected_digest` | `true` |
| Recorded wheel hash | `be58fd…5aaaa9b5`, the built artifact |
| Entry point | one, `deskmate-lab = deskmate_formats.lab.cli:main`, matches |
| Shadow installations | none; no other installation precedes this one |

The console script was also exercised directly: `deskmate-lab launcher` reports the
packaged `deskmate_formats/lab/launcher.py` with SHA-256 `ac3e46e0…e7949bddf3`, the
reviewed launcher, and `deskmate-lab preflight --expect …` returns `verified` with
`origins.kind: installed` and the same digest.

Offline portable tests, run from a disposable export of `a47bb6c` on the temp volume
with `PYTHONPATH` unset. A separate process is not proof of origin on its own:
`test_86box_launch` and `test_telecom_reachability` insert `<export>/src` on
`sys.path` when they are imported. Each export was therefore made without a usable
checkout on that path, and the imported module files were printed **after** the test
modules loaded.

| Suite | Result | Imported package |
| --- | --- | --- |
| `test_lab_provenance`, `test_lab_cli`, `test_lab_resources`, `test_lab_concurrency` | 87 passed | site-packages `deskmate_formats` and `lab.provenance`; no `src` entry on `sys.path` |
| `test_86box_launch` | 5 passed | site-packages `deskmate_formats`; the inserted `src` entry does not exist on disk |
| `test_telecom_reachability` | 42 passed | site-packages `deskmate_formats`, `telecom.reachability` and `lab.provenance`; the inserted `src` entry does not exist on disk |

For the laboratory suites the export kept its `src` directory, because the provenance
tests copy fixtures from it, but no loaded module put it on `sys.path`. For the
launcher and telecommunications suites `src` was moved aside before the run, so the
path entry those modules insert leads nowhere and every import resolves from the
installation. The mixed-case branch tests ran in the same export and use a synthetic
registry.

The installation digest was measured again after these runs and is unchanged:
`d47e55d4…2144c47b` over 148 modules. Nothing was reinstalled.

The mixed-case branch-attribution correction was verified by
`test_register_records_a_mixed_case_branch_verbatim` and
`test_register_still_refuses_a_malformed_branch`: both passed against the installed
package using the tests' own synthetic registry, so no live reservation was created.

No emulator was launched and no launch, shutdown, release or attestation was performed,
so the installation is qualified offline and not by a native run.

## 6. Findings and limits

- **Discovery imports the checkout, not the installation.** In one process, two
  test modules (`test_86box_launch` and `test_telecom_reachability`) insert
  `<checkout>/src` on `sys.path` at import time. `unittest discover` imports those
  modules early enough that the suite then resolves `deskmate_formats` from the
  checkout, so a discovery run is not proof of the installed controller. The first
  qualification in this campaign ran those suites in separate processes but left a
  real checkout on the inserted path; separate processes alone did not establish
  installed-package origin. They were rerun from an export without `src`, with the
  imported module files checked, as section 5 records. The broader contamination is
  preserved as a finding for a separate CI campaign; no production test
  infrastructure was changed here.
- **The preflight is still procedural.** No reserve or launch path consults it, and a
  reservation does not record the installation digest that took it.
- **One host and one interpreter** were qualified. A second installation, if one
  appears, is reported as a shadow candidate and not reconciled.
- **Python 3.14** was not run; this deployment runs on CPython 3.13.17.
- **Rollback reverts the fix.** Restoring the preserved tree restores the stale
  controller, so a rollback is a recovery step, not a safe resting state.

## 7. Trusted reference for other campaigns

| Field | Value |
| --- | --- |
| Source commit | `a47bb6c0489d30bd7c6a61b6f82c6ef267f6bbae` |
| Distribution | `deskmate-formats 0.1.0.dev0` |
| Wheel SHA-256 | `be58fdc676a08cf0eea3162c32dc2d96a4c430fde5df5307509445359aaaa9b5` |
| Identity scheme | `package-tree-sha256-v1` |
| Modules | 148 |
| Installation digest | `d47e55d4b0a46ce612a773eff5dbf6cf185580033b891db6accb8aa02144c47b` |

A campaign that wants to know what the shared installation runs should expect
`verdict: verified` with `origins.kind: installed` from the installed interpreter,
outside any checkout, with `PYTHONPATH` unset. A `checkout` or `inventory-only`
verdict does not qualify the installation.

## 8. Evidence

Sanitized evidence: [`docs/evidence/lab-maintenance-002.json`](../evidence/lab-maintenance-002.json).
Use receipt:
[deployment](../evidence/agent-usage/freebuff-lab-maintenance-002-20261213-deployment.json).

Private and outside Git: the rollback copy with its manifest, the built wheel, the
isolated build environment, the registry contents and the campaign token file.
