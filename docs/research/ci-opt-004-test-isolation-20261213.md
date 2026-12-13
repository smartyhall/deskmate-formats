# Portable test origin isolation (CI-OPT-004)

**Status:** implemented on a review branch, qualified locally and against an
installed wheel. Not merged.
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
| `tools/check_test_origins.py` | Measures the origin instead of assuming it: imports portable modules by their discovery identity in a fresh interpreter, records every added path entry and the origin of `deskmate_formats` after each import, and fails on a checkout path entry, an origin change, an undeclared checkout origin or an import failure |
| `tests/portable/test_test_isolation.py` | Six regression tests: full-inventory origin, the two Draw orders, the reported `test_input_delivery` → `test_preservation` pair, a static scan for source insertions, and two synthetic controls that prove the check fails on a shadow module |
| Ten portable modules | The checkout is no longer put on `sys.path`; tools are loaded by file location where a bare import would have needed a path entry |
| Seven tool modules | The insertion now happens only on a direct script run (`__name__ == '__main__'`), so importing a tool cannot change the origin |
| `repository_audit.py` | The checkout is resolved only for a direct script run; the packaged mirror stays byte-identical to the tool |
| `test_86box_launch` | Imports `deskmate_formats.lab.launcher`, the qualified implementation, instead of the `tools/` compatibility script |

Nothing was weakened: no assertion was removed, no test was skipped and no
module was dropped from the inventory. The static scan and the behavioural probe
both assert the same property from different directions, and the synthetic
controls keep the probe itself under test.

## 3. Installed-origin versus checkout origin

`tools/check_test_origins.py` reports which origin it measured, and the evidence
must say so:

| Origin kind | Meaning | Qualifies an installation? |
| --- | --- | --- |
| `installed` | `deskmate_formats` resolved from outside the checkout (site-packages) | yes |
| `checkout` | it resolved from `<checkout>/src`, which was already on the inherited `PYTHONPATH` | no: this is a source run |
| `absent` | it did not resolve | no |

The tool's `installed_origin_verified` flag is true only for the first kind. A
`PYTHONPATH=src` run is useful and is what this host uses for the portable suite,
but it is not installed-package qualification, and the record says so.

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
the export with `PYTHONPATH=tests/portable` and no checkout source entry:

| Run | Modules | Origin kind | Result |
| --- | --- | --- | --- |
| inventory order | 173 | `installed` | qualified |
| reversed order | 173 | `installed` | qualified |

Before the fixes the same installed run was **not** qualified: it named
`test_dosimage`, then `test_draw_comparison_audit` (through
`repository_audit`), then `test_telecom_serial_files` as modules that added
`<checkout>/src`. Each fix moved the check to the next offender; the final run
names none.

### 4.2 Source origin, on this host

`PYTHONPATH=src;tests/portable`, the configuration this host uses because the
wheel build is not part of a source run: 173 modules, origin `checkout`,
qualified in inventory order.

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
| `tools/check_test_origins.py --orders inventory,reversed` against an installed wheel | **173 modules, both orders qualified, origin `installed`** |
| `tools/check_test_origins.py --orders inventory` from source | **173 modules, qualified, origin `checkout`** |
| `test_test_isolation` | **6 tests, OK** |
| Draw selection, four orders | **561 tests each, all passed** (§4.3) |
| `test_ci_scope`, `test_ci_test_dependencies`, `test_ci_selection_manifest`, `test_ci_workflows`, `test_ci_selected_runner`, `test_ci_selection_replay` | **128 tests, OK** |
| `ruff check src tests/portable tools` | **all checks passed** |
| `reuse lint` | **compliant, 2672 / 2672 files** |
| `tools/audit_repository.py` | **exit 0** |
| `python tools/86box_launch.py --help`, `tools/86box_client.py --help`, `tools/telecom_lab/verify_transfer.py --help`, `tools/audit_repository.py` | **still run as scripts after the gating change** |
| full portable suite, `python -m unittest discover -s tests/portable -v` | **run on the changed tree; result in the pull request checklist and §5.1** |
| hosted CI | **not run by the producing agent**; the integration reviewer owns it |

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
