# Portable test origin isolation (CI-OPT-004)

**Status:** implemented on a review branch, corrected after review, qualified
locally and against an installed wheel. Not merged.
**Campaign:** `CI-OPT-004` (Freebuff)
**Branch:** `freebuff/ci-opt-004-test-isolation`
**Base:** `origin/main` `fd7387f` (merges of PR #282 and #288)
**Assignment:** 2026-12-13.
**Visual exemplars: not applicable.** The work is test infrastructure, a
classifier-adjacent tool and their tests. It has no visual state.

Companion material: the [CI-OPT-003 report](ci-opt-003-selective-testing-20261207.md)
(selection tiers, the withdrawn Draw qualification),
[the operator guide](../ci/selection-tiers.md),
[the laboratory maintenance 002 record](lab-maintenance-002.md#6-findings-and-limits)
(which preserved the discovery-contamination finding for this campaign),
[sanitized origin evidence](../evidence/ci-opt-004-test-origins-20261213.json) and
[the usage receipt](../evidence/agent-usage/freebuff-ci-opt-004-20261213-completion.json).

## 1. What was wrong

CI builds a wheel, installs it, and then runs the portable suite from the
repository checkout. The intended *test origin* is therefore the installation.
Two defects broke that, and a third was found while measuring the first two.

### 1.1 Test modules put the checkout source on `sys.path`

`test_86box_launch` and `test_telecom_reachability` inserted `<checkout>/src`
while they were loaded. Because `unittest` imports every module before it runs
anything, a discovery run then resolved `deskmate_formats` from whichever copy
came first on the path, not necessarily from the installed wheel. Measuring the
whole inventory showed the same pattern in eight more portable modules and in
four tool modules they load:

| Layer | Files that added `<checkout>/src` at import |
| --- | --- |
| Portable tests | `test_86box_launch`, `test_telecom_reachability`, `test_dosimage`, `test_ghidra_driver`, `test_ghidra_report`, `test_ghidra_toolchain`, `test_home_organizer_container`, `test_telecom_pair_control`, `test_telecom_serial_files`, `test_telecom_verify_transfer` |
| Tools loaded by tests | `tools/86box_client.py`, `tools/86box_launch.py`, `tools/audit_repository.py`, `tools/telecom_lab/{bridge,pair_modems,serial_files,verify_transfer}.py` |
| Packaged module | `src/deskmate_formats/supervisor/repository_audit.py` |

### 1.2 The order dependence

`test_input_delivery` loads `tools/86box_client.py` by file location. That file
inserted `<checkout>/src` at import time, so importing `test_input_delivery`
reordered `sys.path` for the rest of the process. In the 25-module Draw
selection, `test_input_delivery` is imported before `test_preservation`, so
`test_preservation` imported its CLI through a path entry that the earlier module
had added. Run alone, it did not.

Measured, with an installed package present:

```
PYTHONPATH=tests/portable python -c "import test_input_delivery, deskmate_formats; print(deskmate_formats.__file__)"
```

Before the fix this printed `<checkout>/src/deskmate_formats/__init__.py` while a
wheel was installed; after the fix the installation wins and the checkout path is
not added.

The withdrawn Draw qualification recorded the symptom as
`test_preservation.DetectionTest.test_plain_text_requires_explicit_selection`
returning an empty in-process CLI capture after `test_input_delivery`.
**That exact assertion was not reproduced at `origin/main` on this host**
(CPython 3.13.17, Windows), in any of the orders in §4. What is reproduced and
fixed is the mechanism that permits it: the origin of the package, and therefore
which `preservation/cli.py` runs, depended on import order. §6 records this
limitation rather than claiming a symptom we did not see.

### 1.3 The packaged audit module

`src/deskmate_formats/supervisor/repository_audit.py` resolved a checkout from
the working directory and inserted its `src` on `sys.path` when imported. From an
installed wheel that cannot find a checkout, it therefore fell back to
`Path.cwd()`. A full inventory import in an installed-only virtual environment
added `<cwd>/src` onto the path — the defect the whole campaign is about, in
production code.

That file is a byte-identical mirror of `tools/audit_repository.py`, and
`test_supervisor_editing` asserts the equality. Both copies therefore carry the
same gated insertion, so the mirror stays exact and neither changes the path on
import.

## 2. What changed

| Change | Purpose |
| --- | --- |
| `tools/check_test_origins.py` | Measures the origin instead of assuming it: imports portable modules by their discovery identity in a fresh interpreter, records every added path entry with repeats counted and the origin of `deskmate_formats` after each import, and fails on a checkout path entry, a checkout or external package shadow, an origin change, an undeclared checkout origin or an import failure |
| `tests/portable/test_test_isolation.py` | Eleven regression tests: full-inventory origin, the two Draw orders, the reported `test_input_delivery` → `test_preservation` pair, a static scan for source insertions, and seven synthetic controls. They prove the check rejects a shadow insertion, a repeated insertion of a path already present, a checkout-root package shadow and an external copy, and that a module printing during import cannot corrupt the report |
| Standalone scripts | `tools/86box_award_setup.py`, `tools/86box_frame_sequence.py`, `tools/experimental/input_delivery_qualification.py` and `tools/experimental/run_guest_canary.py` bootstrap the checkout themselves before they load the client wrapper, so each still runs from a checkout without an installed package or `PYTHONPATH=src` |
| Ten portable modules | The checkout is no longer put on `sys.path`; tools are loaded by file location where a bare import would have needed a path entry |
| Seven tool modules | The insertion now happens only on a direct script run (`__name__ == '__main__'`), so importing a tool cannot change the origin |
| `repository_audit.py` | The checkout is resolved only for a direct script run; the packaged mirror stays byte-identical to the tool |
| `test_86box_launch` | Imports `deskmate_formats.lab.launcher`, the qualified implementation, and loads `tools/86box_launch.py` by path in two further tests, so removing one of the wrapper's re-exports fails |

Nothing was weakened: no assertion was removed, no test was skipped and no
module was dropped from the inventory. The static scan and the behavioural probe
both assert the same property from different directions, and the synthetic
controls keep the probe itself under test.

## 3. Installed-origin versus checkout origin

`tools/check_test_origins.py` reports which origin it measured, and the evidence
must say so:

| Origin kind | Meaning | Qualifies an installation? |
| --- | --- | --- |
| `installed` | it resolved to the `deskmate_formats/__init__.py` that `importlib.metadata` reports for this interpreter, in a `site-packages` directory | yes |
| `checkout` | it resolved from `<checkout>/src`, which was already on the inherited `PYTHONPATH` | no: this is a source run |
| `checkout-shadow` | it resolved inside the checkout but outside `<checkout>/src`, and it is not the installed file: a checkout-root or portable-directory copy won the import | no: the order is not qualified |
| `external` | it resolved outside the checkout to a file that is not the installed distribution | no: the order is not qualified |
| `absent` | it did not resolve | no |

An arbitrary copy outside `<checkout>/src` is therefore never read as a verified
installation: the `installed` kind additionally requires the file the
distribution itself reports and a `site-packages` location. That test runs
before the checkout-shadow test, because the documented setup creates `.venv`
inside the checkout (README): that installation is genuine, while a
checkout-root or portable-directory copy is still a shadow. The tool's
`installed_origin_verified` flag is true only when every order is qualified with
that kind, so a failed qualification cannot set it. A `PYTHONPATH=src` run is
useful and is what this host uses for the portable suite, but it is not
installed-package qualification, and the record says so.

Usage:

```
python tools/check_test_origins.py
python tools/check_test_origins.py --orders inventory,reversed --json-out /tmp/origins.json
python tools/check_test_origins.py --module test_input_delivery --module test_preservation
```

## 4. Qualification

### 4.1 Installed origin

An isolated virtual environment on the system temp volume (CPython 3.13.17), a
wheel built from an export of this branch, installed with `--no-deps`, run from
the export with `PYTHONPATH=tests/portable` and no checkout source entry. The
wheel built from the review head has SHA-256
`2431733ea86110db48afafabb85a555349a01bc4735d3ba9e7d6ae346f99f71c`:

Before the fixes the same installed run was **not** qualified: it named
`test_dosimage`, then `test_draw_comparison_audit` (through
`repository_audit`), then `test_telecom_serial_files` as modules that added
`<checkout>/src`. Each fix moved the check to the next offender; the final run
names none.

### 4.2 Source origin, on this host

`PYTHONPATH=src;tests/portable`, the configuration this host uses because the
wheel build is not part of a source run: 174 modules, origin `checkout`,
qualified in inventory and reversed order.

### 4.3 The Draw selection in several orders

The Draw closure at this revision is 25 modules. It was run four ways, all
offline and synthetic:

| Order | Tests | Result |
| --- | --- | --- |
| inventory order | 561 | passed |
| reversed order | 561 | passed |
| `test_input_delivery` first, everything else after | 561 | passed |
| `test_preservation` first, everything else after | 561 | passed |

The full portable suite is recorded separately in §5 so the reduced Draw result
can be compared with the whole-suite baseline rather than with itself.

## 5. Verification record

CPython 3.13.17 on Windows, `PYTHONPATH=src;tests/portable` unless stated:

| Check | Result |
| --- | --- |
| `tools/check_test_origins.py --orders inventory,reversed` against an installed wheel | **174 modules, both orders qualified, origin `installed`, `installed_origin_verified` true** |
| `tools/check_test_origins.py --orders inventory,reversed` from source | **174 modules, both orders qualified, origin `checkout`** |
| `test_test_isolation` | **13 tests, OK** |
| `test_86box_launch` | **7 tests, OK**, including the two compatibility-wrapper controls |
| Draw selection, four orders | **561 tests each, all passed** (§4.3) |
| `test_test_isolation`, `test_86box_launch`, `test_input_delivery`, `test_ci_scope` in one run | **112 tests, OK** |
| `ruff check src tests/portable tools` | **all checks passed** |
| `reuse lint` | **compliant, 2672 / 2672 files** |
| `tools/audit_repository.py` | **exit 0** |
| six standalone scripts in a clean export, in a virtual environment with no `deskmate_formats` installed and no `PYTHONPATH` | **`tools/86box_client.py`, `tools/86box_launch.py`, `tools/86box_award_setup.py`, `tools/86box_frame_sequence.py`, `tools/experimental/input_delivery_qualification.py` and `tools/experimental/run_guest_canary.py` all exit 0 for `--help`** (§5.2) |
| full portable suite, `python -m unittest discover -s tests/portable -v` | **run on the changed tree; result in the pull request checklist and §5.1** |
| hosted CI at `a2bc360`, before the review corrections | **all four required contexts passed** |
| hosted CI at `35a654a`, the review-correction head | Ubuntu 3.13 and 3.14 failed one test, `test_lab_provenance…test_identity_covers_the_whole_package_including_dependencies`; the cause and fix are in §8 |
| hosted CI at `869ea51`, the final head | **all four required contexts pass** (Ubuntu and Windows, Python 3.13 and 3.14) |
| full portable suite in the installed-wheel environment, `869ea51` | **2801 tests in 1261.8 s; 27 errors, every one `No package metadata was found for jsonschema`** because that environment lacks the `supervisor` extra; no assertion failure, and `test_lab_provenance…test_identity_covers_the_whole_package_including_dependencies` **passed** |
| re-run of the three affected modules with that extra present | 25 tests in 485.8 s, four failures in `test_supervisor_editing` validation outcome (`blocked`, reason `validation failed`). They pass on all four hosted contexts at `869ea51`; the re-run environment is a minimal synthetic campaign venv, so this is recorded as an environment limitation of the re-run, not a campaign result |

### 5.1 Full-suite baseline

`python -m unittest discover -s tests/portable -v` in one process: **2723 tests
in 1718.8 s (28.6 min)** on the tree at `66981eb`, with five failures:

| Failure | Status |
| --- | --- |
| `test_supervisor_editing.EditingTests.test_packaged_audit_is_existing_project_audit` | **A real regression from this campaign**, corrected at `81b1364`: the packaged audit module must stay byte-identical to `tools/audit_repository.py`, so both copies now carry the same gated insertion. The hosted full-inventory run at `66981eb` reported this failure and no other. |
| `test_perf_harness.PackagePathOrderingTests.test_a_cached_nonstandard_finder_withholds_certainty` and `…test_a_custom_meta_path_finder_removes_certainty_without_being_called` | **Host-specific and pre-existing**: both fail identically in an `origin/main` export on this host, because this interpreter registers a non-standard finder on `sys.meta_path` that the assertions do not expect. Hosted CI at `66981eb` passed them. |
| `test_supervisor_driver.DriverTests.test_owner_termination_leaves_permanent_fence_and_read_only_restart` | Host-specific timing failure while two suites shared the host. It passed in a quiet rerun at `origin/main` on the same host, and hosted CI at `66981eb` passed it. |
| `test_supervisor_s2_live.LiveBridgeTests.test_live_cli_gates_and_installed_source_pin_with_synthetic_image` | Host-specific: the shared laboratory installation is older than this checkout, so the test reports "installed worker differs from reviewed Git implementation". Hosted CI builds the wheel from the head and passed it. |

The Draw closure is a subset of this inventory and passed 561 tests in all four
orders (§4.3), so the reduced scope hid no failure that this suite reports. The
one regression the suite did find was found here first and is corrected before
handoff.

## 6. Limitations

- **The reported empty capture was not reproduced.** The origin order dependence
  is measured and fixed; the exact assertion the withdrawn Draw record described
  passed in every order tried here. A reviewer with the hosted log can check
  whether the same head behaves differently there.
- **One host and one interpreter.** CPython 3.13.17 on Windows. Python 3.14 and
  the Ubuntu legs are hosted only.
- **The installed-origin run used an isolated virtual environment, not the shared
  laboratory controller.** That is deliberate: this campaign does not touch the
  shared installation, so the `d47e55d4…` identity of laboratory maintenance 002
  is unchanged and unverified here.
- **The dependency inventory is unchanged.** The new test module and tool join the
  graph automatically; the report does not claim a new selection tier.
- **The installed-origin environment carries the optional extras that portable
  modules import.** A first attempt in a bare environment failed only
  `test_prepare_history_figures` on `No module named 'PIL'`, which is the
  `observer` extra, not an origin defect; the qualified run used an environment
  with it present, as the CI leg does.
- **Draw stays unqualified.** No hosted qualification was attempted, so
  `HOSTED_QUALIFIED` is untouched and every format group, including Draw, keeps
  the full CI inventory.

## 7. Selection and governance

Unchanged and asserted by the existing tests:

- the four required contexts `ubuntu-latest / Python 3.13`,
  `ubuntu-latest / Python 3.14`, `windows-latest / Python 3.13`,
  `windows-latest / Python 3.14`;
- the artifact-action pins, manifest validation and fail-closed gating;
- the nightly schedule and the manual full dispatch;
- `HOSTED_QUALIFIED` containing `documentation-prose` only, with
  `format-isolated:draw` still withdrawn and every other format group recording
  its closure as a withheld candidate while running the full suite.

This campaign does not request, perform or imply a hosted qualification, and it
does not self-merge.

### 5.2 Clean-checkout script checks

`git archive HEAD` exported to the system temp volume, a virtual environment with
no `deskmate_formats` installed (`import deskmate_formats` raises
`ModuleNotFoundError`), `PYTHONPATH` removed, each script run as
`python <script> --help`:

| Script | Result |
| --- | --- |
| `tools/86box_client.py` | exit 0 |
| `tools/86box_launch.py` | exit 0 |
| `tools/86box_award_setup.py` | exit 0 |
| `tools/86box_frame_sequence.py` | exit 0, after an empty synthetic `PIL` stub was placed in that environment: Pillow is the optional `observer` extra and this host is offline |
| `tools/experimental/input_delivery_qualification.py` | exit 0 |
| `tools/experimental/input_accounting_trial.py` | exit 0 |
| `tools/experimental/run_guest_canary.py` | exit 0 |
| `tools/experimental/draw_oracle.py` | exit 0 |

This is the check the review asked for. Before the correction the scripts that
import the client wrapper failed with
`ModuleNotFoundError: No module named 'deskmate_formats'`.

## 8. Review corrections

Independent review (Codex and CodeRabbit) reported eight findings. All were
checked against the code, all were valid, and all are corrected here. No
assertion was removed or weakened, and every correction has a regression control.

| Finding | Correction |
| --- | --- |
| Standalone callers of `tools/86box_client.py` lost their checkout bootstrap | `86box_award_setup.py`, `86box_frame_sequence.py`, `experimental/input_delivery_qualification.py` and `experimental/run_guest_canary.py` insert `<checkout>/src` for a direct script run, before they load the wrapper. The wrapper keeps its `__main__` gate, so an imported wrapper has no insertion side effect (§5.2) |
| The legacy `tools/86box_launch.py` wrapper lost regression coverage | Two controls load it by path and require its re-exports to be the package objects, and require that loading it does not change `sys.path` |
| A repeated insertion of a path the run already had was invisible | `added_entries` compares entry counts, so a second copy is reported; a control inserts `src` again while `PYTHONPATH=src`, and a second control shows an inherited path with no insertion stays qualified |
| A checkout-root or portable-directory shadow was labelled `installed` | Origins are classified before any fallback: `checkout`, `checkout-shadow` (inside the checkout, outside `src`), `installed`, `external`, `absent`. A shadow control fails the run |
| `installed_origin_verified` could be true for an unverified origin | It now requires every order to be qualified **and** to report an `installed` kind, which itself requires the file `importlib.metadata` reports in a `site-packages` directory. An external-copy control asserts the flag is false |
| A module that printed during import corrupted the JSON report | The probe redirects import-time `stdout` to `stderr`; a control parses the probe's `stdout` as JSON and finds the module's text on `stderr` |
| Three campaign licence sidecars were GPL-only | The report, the origin evidence and the usage receipt declare `GPL-3.0-or-later OR CC-BY-SA-4.0` as LICENSING.md requires for general documentation and evidence metadata |
| The branch conflicted with `origin/main` after PRs #279 and #285 merged | The branch is reconciled with `origin/main` `9e5ae60`; the documentation conflicts keep both entries. The four required contexts passed at the pre-correction head `a2bc360` and were re-run on the corrected head |

One further defect surfaced after those corrections, from hosted CI on the
corrected head, and it is the same class as the campaign's subject:

| Finding | Correction |
| --- | --- |
| `test_filer_writer_expansion` loaded `experiments/fr01b-filer-writer-expansion/run_trial.py` by file location. That runner inserts `<checkout>/src` when it executes, so the checkout then preceded the installed controller for the rest of the process and `test_lab_provenance` reported a shadow installation. The runner is correct for a script; the test leaked its path setup. | `load()` in `test_filer_writer_expansion` restores `sys.path` after executing a script, and a control asserts the restore. Reproduced in an installed-wheel environment (`test_filer_writer_expansion` then `test_lab_provenance`: 87 tests, one failure) and fixed (88 tests, OK). The installed-wheel **full suite** at `869ea51` then passed that provenance test, which is the check the module-order run could not give. |

A second review round added three findings, all confirmed and corrected:

| Finding | Correction |
| --- | --- |
| A genuine installation inside a checkout-local `.venv` was classified `checkout-shadow`, so the documented setup failed the check | The verified installed-file identity is tested before any checkout path is rejected. Two controls cover it: an installation under `<checkout>/.venv/Lib/site-packages` is accepted, and a checkout-root copy is still rejected when an installation is declared elsewhere |
| `input_delivery_qualification.py` inserted the checkout source when it was imported | The insertion is gated on `__main__`. Its caller `input_accounting_trial.py` bootstraps the checkout itself, and `draw_oracle.py` does the same before it imports `run_guest_canary` |
| `draw_oracle.py` lost its standalone bootstrap after the canary change | `draw_oracle.py` inserts `<checkout>/src` for a direct run; it exits 0 for `--help` in a clean export with no installed package and no `PYTHONPATH` (§5.2) |

A separate metadata-only commit corrects the three Laboratory Maintenance 002
sidecars merged in PR #288, which also omitted the CC-BY-SA-4.0 alternative. It
changes no code and no result.

## 9. Integration reconciliation

The branch is reconciled with `origin/main` `fb7c508`, the merge of PR #290 (the
FR-01B native requalification). The merge changes no code and no result of this
campaign. One addendum conflict was resolved by keeping both sides: the
supplementary usage ledger lists this campaign's receipt and the FR-01B native
requalification receipt, and `PROJECT_STATUS.md` keeps both campaign sections.
The FR-01B research records, readiness and native evidence, published
reference images and manifest changes arrive unmodified from `origin/main`.

Checks on the merged tree: `ruff check` over `src`, `tests/portable` and `tools`
passes, `reuse lint` reports 2696 of 2696 files compliant, and
`tools/audit_repository.py` reports `status: passed`. The focused suite of eight
portable modules ran 232 tests with one failure,
`test_filer_writer_expansion.ControllerGateTest.test_an_unapproved_installation_is_never_reported_as_verified`.
That failure is a recorded local condition, not a merge defect: the FR-01B
gate compares the checkout package with the laboratory installation at
`a47bb6c`, and this branch changes the packaged
`supervisor/repository_audit.py` so its import no longer inserts the checkout
source. The gate therefore reports the checkout as a modified controller
dependency, which is its intended answer for an unmerged branch. The same test
fails at the pre-merge head `2dcd440` on this host and passes in the four hosted
contexts, which have no installation. No assertion was weakened to accommodate
it.
