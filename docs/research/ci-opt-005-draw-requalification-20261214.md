# Draw CI selection requalification (CI-OPT-005)

**Status:** requalified hosted; activation change on a review branch, not merged.
**Campaign:** `CI-OPT-005` (Freebuff)
**Branch:** `freebuff/draw-ci-requalification-campaign`
**Base:** `origin/main` `8b49fae` (the merge of PR #291, FR-01C), integrated into
the campaign branch over its first base `02637a7` (the merge of PR #289, CI-OPT-004)
**Assignment:** 2026-12-14.
**Visual exemplars: not applicable.** The work is a CI selection record, its
hosted evidence and the documents that describe them. It has no visual state.

Companion material: the
[CI-OPT-003 report](ci-opt-003-selective-testing-20261207.md) (§15 holds the
2026-12-13 qualification and the Draw withdrawal), the
[CI-OPT-004 report](ci-opt-004-test-isolation-20261213.md) (the import-origin
defect that the withdrawal depended on),
[the operator guide](../ci/selection-tiers.md), the
[hosted procedure](../ci/hosted-qualification-procedure.md),
[the evidence](../evidence/ci-opt-005-draw-requalification-20261214.json) and the
[usage receipt](../evidence/agent-usage/freebuff-ci-opt-005-20261214-requalification.json).

## 1. What this campaign establishes

The `format-isolated` `draw` selection may narrow the four required CI contexts.
It was qualified hosted on 2026-12-13, withdrawn the same day when the merged head
broke its 25-module closure, and is requalified here on the fixed head:

| Fact | Value |
| --- | --- |
| Qualification pull request | [#292](https://github.com/smartyhall/deskmate-formats/pull/292), draft, never merged |
| Qualification head / base | `87087de` / `9a93213` (campaign branch, not `main`) |
| Workflow | `.github/workflows/ci.yml` (`Portable tests and packaging`), ordinary `pull_request` event |
| Run | [49225094455](https://github.com/smartyhall/deskmate-formats/actions/runs/49225094455) |
| Classification | `format-isolated` / group `draw`, rule `format-import-closure` |
| Mode | `selected-portable-modules` |
| Selected / omitted | 27 / 147 of 174 portable modules |
| Portable tests | 629 in each of the four required contexts |
| Deployment-script tests | 31 in each context |
| Full-inventory step | `skipped` in all four contexts |
| Result | all four contexts `success`; every mandatory step `success` |

The selected inventory is recorded in full in the evidence file, with the 147
omitted modules, because a reduction is only reviewable as a named list.

Revalidated after the record was finalised: head `89257d6` on base `62d7db5`
([run 49225997911](https://github.com/smartyhall/deskmate-formats/actions/runs/49225997911))
produced the same 27 / 147 inventory and 629 tests in each context, all green.

After `origin/main` moved, the same disposable pull request was revalidated twice
on the integrated tree (§6):

| Fact | Value |
| --- | --- |
| Revalidation head / base | `cad925b` / `0050ecb` (campaign branch carrying FR-01C) |
| Run | [49424993034](https://github.com/smartyhall/deskmate-formats/actions/runs/49424993034) |
| Selected / omitted | 28 / 148 of 176 portable modules |
| Portable tests | 645 in each of the four required contexts |
| Deployment-script tests | 31 in each context |
| Full-inventory step | `skipped` in all four contexts |
| Result | all four contexts `success`; every mandatory step `success` |
| Final head / base | `3389b0f` / `c0670cb`, [run 49427160696](https://github.com/smartyhall/deskmate-formats/actions/runs/49427160696), the delivered record in force |

## 2. Why Draw was withdrawn, and what actually failed

`test_preservation.DetectionTest.test_plain_text_requires_explicit_selection`
reported an empty in-process CLI capture when `test_input_delivery` had been
imported earlier in the same process. CI-OPT-004 established the mechanism rather
than the symptom: `test_input_delivery` loaded `tools/86box_client.py` by file
location, that module inserted `<checkout>/src` into `sys.path` at import time, and
`unittest` imports every module before running any test. In a 25-module reduced
scope the order was therefore fixed and adverse, while the whole inventory imported
the modules in an order that happened to be safe.

CI-OPT-004 removed the insertion from ten test modules, seven tool modules and the
packaged audit module, and added `tools/check_test_origins.py` to measure the
origin. That is the correction this requalification relies on. It did **not**
reproduce the exact empty capture on its host, and this campaign does not claim to
have reproduced it either (§7).

## 3. The ordering problem the procedure had

Activation is gated: `tools/ci_scope.py` narrows a category only when
`HOSTED_QUALIFIED` holds a record for it, and the manifest validator refuses a
`selected-portable-modules` mode without one. A record must therefore exist in the
qualification pull request's base before that pull request can run anything
narrower than the whole suite — but the record is supposed to cite the run the
pull request produces. From a clean withdrawal the two requirements are circular.

The 2026-12-13 prose qualification escaped this because an earlier run had executed
the reduced path before the gate existed. Draw had no such run available: its only
reduced hosted run was the withdrawn one. This campaign resolves it in the open:

1. commit `9a93213` added the record citing the withdrawn run, with a comment that
   said so and said it would be replaced;
2. the qualification pull request ran and produced the reduced evidence above;
3. commit `62d7db5` replaced the citation with that run and the new evidence
   document, and kept the withdrawn record with a `restored_at` marker;
4. the same tree was pushed again on top of `62d7db5`, so the delivered record was
   itself in force while a reduced scope executed.

The delivered record therefore cites the run that requalified the group, and the
[procedure](../ci/hosted-qualification-procedure.md) now states this step for the
next category that has no record.

## 4. What the four contexts did

The following is the first qualification run, 49225094455 at `87087de`. The
integrated-base rerun produced the same structure with 28 / 148 and 645 tests (§6).
In every context the log contains, in this order:

1. `Selection manifest valid: selected-portable-modules (format-import-closure); 27
   selected module(s), 147 omitted module(s).`
2. 27 `selected:` lines and 147 `omitted:` lines from
   `Portable tests (validated selected scope)`.
3. `Selected scope: 27 of 174 portable modules (rule format-import-closure;
   category format-isolated)`.
4. `Ran 629 tests in …s` with no failure, and `Ran 31 tests` for the deployment
   scripts.

The classifier job reported `Changed paths: 1; category: format-isolated; portable
selection: selected-portable-modules`, with the single path
`src/deskmate_formats/draw.py`, and uploaded the `ci-selection-manifest` artifact
(schema 2). Every mandatory step — download and validate the manifest, REUSE, build
wheel and source archive, install the built wheel, import and CLI check, the
selected-scope step, the deployment-script tests, Ruff and the repository audit —
is `success` in all four contexts. The observer and MCP steps are skipped because
the validated selection names neither, which is the existing rule and not part of
this reduction.

## 5. The installed wheel is the executed package

Two independent observations:

- **Hosted.** Each required context runs `Build wheel and source archive`, then
  `Install built wheel` (`python tools/install_wheel.py`), and only then the
  selected-scope step. The workflow sets no `PYTHONPATH`, and the runner does not
  add `src`, so the package a selected module imports is the installation.
- **Local.** A wheel was built from the campaign head and installed
  (`--no-deps`) into an isolated virtual environment on the system temp volume
  together with `Pillow`, `jsonschema` and `fonttools`. `python
  tools/check_test_origins.py` then reported `inventory: 174 modules, origin
  installed, qualified` and the reported pair `explicit: 2 modules, origin
  installed, qualified` for `test_input_delivery` then `test_preservation`. The 27
  selected modules ran against that installation: **629 tests in 99.753 s, OK
  (skipped=1)**.

Measured again on the integrated tree, where the inventory is larger: a wheel was
built from `cad925b` and installed into a fresh isolated environment with the same
three dependencies, and `python tools/check_test_origins.py --orders
inventory,reversed` reported `176 modules, origin installed, qualified` in both
orders, with `installed_origin_verified: true`. The 28 selected modules ran against
that installation: **645 tests in 87.817 s, OK (skipped=1)**. The first attempt at
that check failed on a missing `PIL` in the new environment, which is a setup gap
of this host and not a repository defect; the tool reported the import failure
instead of a qualified origin, which is why its verdict is worth reading.

The local run is a single host and CPython 3.13.17. It supports the hosted claim;
it does not replace the hosted run, which is the qualification.

## 6. Main reconciliation at FR-01C, and what it changed

At the first handoff `origin/main` had not moved from `02637a7`, so no closure
changed after the qualification. Independent review then found PR #291 (FR-01C)
merged at `8b49fae`, which changes the inventory the Draw closure is computed
against:

- two portable modules are new, `test_filer_index_boundaries` and
  `test_filer_writer_bounds`;
- `test_preservation` changed, and that module is both a Draw-closure member and
the module the 2026-12-13 withdrawal was about;
- the portable inventory grew from 174 to 176 modules.

`origin/main` was integrated into the campaign branch, which recomputes the closure
from the integrated graph rather than carrying the earlier list: `test_filer_index_boundaries`
enters the selection, `test_filer_writer_bounds` does not. The closure is 28 of 176
modules and 645 tests per context, against 27 of 174 and 629 before.

The disposable qualification pull request was then revalidated against the updated
campaign base, in the same two step pattern as before:

1. `cad925b` merged the integrated campaign branch into the qualification branch,
   keeping its single comment-only change to `draw.py`. Its base carried the
   record earned on 2026-12-14, so the gate could narrow: run 49424993034 executed
   28 of 176 modules with 645 tests in all four contexts.
2. `c0670cb` replaced the record's citation with that run, and `3389b0f` pushed the
   same tree again so the delivered record was itself in force while a reduced scope
   executed (run 49427160696).

No intermediate or withdrawn citation was needed for the revalidation: the record
that opens the gate is the one earned earlier on the same pull request, and the
report says which run each citation points at. The qualification pull request stays
open and unmerged. If `main` moves again before integration, rerun the 28-module
closure against an installed wheel, or reopen the qualification pull request
against the updated base; the procedure's re-qualification rule applies.

## 7. Verification record

CPython 3.13.17 on Windows; campaign worktree; isolated virtual environment for the
installed-wheel checks.

| Check | Result |
| --- | --- |
| `python -m unittest tests.portable.test_ci_selection_manifest tests.portable.test_ci_scope` | **54 tests, OK** |
| `python -m ruff check tools` | **all checks passed** |
| `python -m ruff check src tests/portable tools` | **all checks passed** |
| `python -m reuse lint` | **compliant** |
| Draw selection at the first campaign head | `selected-portable-modules`, 27 selected, 147 omitted of 174 |
| Installed-wheel closure, 27 modules (campaign head `9a93213`) | **629 tests in 99.753 s, OK (skipped=1)** |
| Installed-wheel closure repeated at the first handoff head `b1f9298` | **629 tests in 81.313 s, OK (skipped=1)**; origin still `installed` for all 174 modules and for the reported pair |
| `tools/check_test_origins.py` against that installation | **174 modules, origin `installed`, qualified**; reported pair `installed` |
| Hosted qualification run 49225094455 | **four required contexts green**, 629 tests each |
| Hosted revalidation run 49225997911 | **four required contexts green**, 629 tests each |
| Draw selection at the integrated head `0050ecb` | `selected-portable-modules`, 28 selected, 148 omitted of 176 |
| Installed-wheel closure, 28 modules, at `cad925b` | **645 tests in 87.817 s, OK (skipped=1)** |
| `tools/check_test_origins.py --orders inventory,reversed` at `cad925b` | **176 modules, origin `installed`, qualified** in both orders |
| Hosted revalidation run 49424993034 (integrated base) | **four required contexts green**, 645 tests each, 31 deployment-script tests each |
| Hosted revalidation run 49427160696 (delivered record in force) | **four required contexts green**, 645 tests each |
| Full portable suite locally | not run; the hosted matrix owns it, and this diff would run it at `main` |

## 8. What changed in the repository

| Path | Change |
| --- | --- |
| `tools/ci_scope.py` | `HOSTED_QUALIFIED["format-isolated:draw"]` cites pull request #292, head `cad925b` and run 49424993034 (the requalification at the integrated base; the earlier head `87087de` and run 49225094455 are in the evidence); `WITHDRAWN_QUALIFICATIONS` keeps the 2026-12-13 record with `restored_at`, `restored_by` and a note |
| `tests/portable/test_ci_selection_manifest.py` | the governance test asserts that the record, not a comment, decides the mode, and the withdrawal stays auditable in either state |
| `docs/ci/selection-tiers.md` | the qualified set is `documentation-prose` and `format-isolated:draw`; the table and the producing-agent rules say that only a group with a live record runs less, so the eight unqualified groups are not mistaken for reduced ones, and the inventory is the 176-module one |
| `docs/ci/hosted-qualification-procedure.md` | the qualified set, the earlier-run citation path, and a draft-only bootstrap for a category with no earlier citation: a provisional record marked `"provisional": true` that claims only the full-suite run which derived the closure, replaced by the earned record before handoff and never merged |
| `docs/evidence/ci-opt-005-draw-requalification-20261214.json` | new hosted evidence: inventories, per-context counts, step conclusions, origin verification, revalidation, declined categories |
| `docs/evidence/agent-usage/freebuff-ci-opt-005-20261214-requalification.json` | usage receipt for this campaign |
| `PROJECT_STATUS.md` | this campaign's status entry |

Nothing else moved: the four required context names, the action pins, fail-closed
manifest validation, the nightly schedule, the manual full dispatch, branch
protection and merge authority are unchanged, and no unqualified category was
touched.

## 9. Limitations

- **The exact 2026-12-13 assertion was not reproduced here.** The mechanism it
  depended on is gone and the closure passes hosted at the fixed head; the campaign
  records the difference between "the defect is fixed" and "the symptom was seen
  again" rather than merging them.
- **One local host and interpreter.** Python 3.14 and the Ubuntu legs are hosted
  only. Both were green in both runs.
- **An intermediate citation existed.** Commit `9a93213` cited the withdrawn run so
  that the qualification pull request could execute at all. It is replaced in
  `62d7db5`, and the report and the procedure state it; a reviewer should not read
  the campaign history as two qualifications.
- **A reduced selection changes test-process composition.** 28 modules in one
  process instead of 176. The Draw closure covers the Draw modules, their importers
  and the contract tests, but an interaction between an omitted module and a
  selected one would not be seen. This is inherited from the CI-OPT-003 design and
  is unchanged by this campaign.
- **Equal test counts are not a parity check.** 645 in all four contexts is
  consistent with the same selection running everywhere; it is not a per-test
  comparison across operating systems.
- **The bootstrap path is documented, not exercised.** No category was qualified
  through the provisional route, so its wording rests on the gate's behaviour, not
  on a hosted run that took it.
- **The qualification pull request stays open.** It is evidence, not a deliverable,
  and is not merged.

## 10. Handoff

The activation change is ready for independent review on
`freebuff/draw-ci-requalification-campaign`. The reviewer should confirm the
record's citation against run 49424993034, the delivered-record run 49427160696,
the four context conclusions, the 28 / 148 inventory of 176 and the unchanged
guarantees in §8. The two earlier runs (49225094455, 49225997911) and the withdrawn
2026-12-13 record stay in the evidence as history, not as live state. This campaign
does not merge its own work, does not merge the qualification draft, and does not
change branch protection, required checks or merge authority.
