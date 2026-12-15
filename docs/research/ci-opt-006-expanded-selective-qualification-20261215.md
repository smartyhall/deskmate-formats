# Expanded selective CI qualification (CI-OPT-006)

**Status:** qualified hosted; activation, bounded metadata category and evidence on a review branch, not merged.
**Campaign:** `CI-OPT-006` (Freebuff)
**Branch:** `freebuff/expanded-selective-ci-qualification-campaign`
**Base:** `origin/main` `b1e8934` (PR #296), integrated into the campaign branch before qualification.
**Assignment:** 2026-12-15.
**Visual exemplars: not applicable.** The work is CI selection, hosted evidence and the documents that describe them. It has no visual state.

Companion material: the [operator guide](../ci/selection-tiers.md), the [hosted procedure](../ci/hosted-qualification-procedure.md), the [evidence](../evidence/ci-opt-006-expanded-selective-qualification-20261215.json), the [usage receipt](../evidence/agent-usage/freebuff-ci-opt-006-20261215-completion.json), and the earlier [CI-OPT-003 report](ci-opt-003-selective-testing-20261207.md) and [CI-OPT-005 report](ci-opt-005-draw-requalification-20261214.md).

## 1. What this campaign establishes

The 178-module portable inventory now has live hosted qualification records for every category that can reduce a required context: `documentation-prose`, `documentation-article`, the bounded inert `documentation-metadata` tier, and all nine isolated format groups (`calendar`, `addressbook`, `telecom`, `draw`, `filer`, `worksheet`, `text`, `corkboard` and `print-companion`). The four required context names, branch protection, required checks, nightly full schedule, manual full dispatch and fail-closed manifest validation are unchanged.

| Category / group | Qualification PR | Selected / omitted | Portable tests per context | Wave-2 reduced run | Wave-3 delivered-record run |
| --- | --- | --- | --- | --- | --- |
| `documentation-article` | [#297](https://github.com/smartyhall/deskmate-formats/pull/297) | 22 / 156 | 667 | [49494587016](https://github.com/smartyhall/deskmate-formats/actions/runs/49494587016) | [49500917657](https://github.com/smartyhall/deskmate-formats/actions/runs/49500917657) |
| `documentation-metadata` | [#298](https://github.com/smartyhall/deskmate-formats/pull/298) | 22 / 156 | 667 | [49494598335](https://github.com/smartyhall/deskmate-formats/actions/runs/49494598335) | [49500924844](https://github.com/smartyhall/deskmate-formats/actions/runs/49500924844) |
| `format-isolated:calendar` | [#299](https://github.com/smartyhall/deskmate-formats/pull/299) | 54 / 124 | 1,094 | [49498591243](https://github.com/smartyhall/deskmate-formats/actions/runs/49498591243) | [49500936461](https://github.com/smartyhall/deskmate-formats/actions/runs/49500936461) |
| `format-isolated:addressbook` | [#300](https://github.com/smartyhall/deskmate-formats/pull/300) | 43 / 135 | 998 | [49498599106](https://github.com/smartyhall/deskmate-formats/actions/runs/49498599106) | [49500943731](https://github.com/smartyhall/deskmate-formats/actions/runs/49500943731) |
| `format-isolated:telecom` | [#301](https://github.com/smartyhall/deskmate-formats/pull/301) | 21 / 157 | 632 | [49494625059](https://github.com/smartyhall/deskmate-formats/actions/runs/49494625059) | [49500953364](https://github.com/smartyhall/deskmate-formats/actions/runs/49500953364) |
| `format-isolated:filer` | [#302](https://github.com/smartyhall/deskmate-formats/pull/302) | 29 / 149 | 671 | [49494628596](https://github.com/smartyhall/deskmate-formats/actions/runs/49494628596) | [49500957540](https://github.com/smartyhall/deskmate-formats/actions/runs/49500957540) |
| `format-isolated:worksheet` | [#303](https://github.com/smartyhall/deskmate-formats/pull/303) | 26 / 152 | 627 | [49494636322](https://github.com/smartyhall/deskmate-formats/actions/runs/49494636322) | [49500968713](https://github.com/smartyhall/deskmate-formats/actions/runs/49500968713) |
| `format-isolated:text` | [#304](https://github.com/smartyhall/deskmate-formats/pull/304) | 38 / 140 | 798 | [49494643017](https://github.com/smartyhall/deskmate-formats/actions/runs/49494643017) | [49500975151](https://github.com/smartyhall/deskmate-formats/actions/runs/49500975151) |
| `format-isolated:corkboard` | [#305](https://github.com/smartyhall/deskmate-formats/pull/305) | 19 / 159 | 512 | [49494653189](https://github.com/smartyhall/deskmate-formats/actions/runs/49494653189) | [49500984914](https://github.com/smartyhall/deskmate-formats/actions/runs/49500984914) |
| `format-isolated:print-companion` | [#306](https://github.com/smartyhall/deskmate-formats/pull/306) | 19 / 159 | 506 | [49494660653](https://github.com/smartyhall/deskmate-formats/actions/runs/49494660653) | [49500992672](https://github.com/smartyhall/deskmate-formats/actions/runs/49500992672) |
| `documentation-prose` (existing) | [#309](https://github.com/smartyhall/deskmate-formats/pull/309) | 23 / 155 | 674 | — | [49500898711](https://github.com/smartyhall/deskmate-formats/actions/runs/49500898711) |
| `format-isolated:draw` (existing) | [#310](https://github.com/smartyhall/deskmate-formats/pull/310) | 29 / 149 | 655 | — | [49500905395](https://github.com/smartyhall/deskmate-formats/actions/runs/49500905395) |

Every listed run was the ordinary `pull_request` workflow `Portable tests and packaging` in all four required contexts (`ubuntu-latest` and `windows-latest`, Python 3.13 and 3.14), green, with the manifest valid and the selected scope actually executed. Every reduced run skipped the full-inventory step, ran **31** deployment-script tests in each context, and kept REUSE, wheel build, wheel install, import/CLI check, Ruff and repository audit green.

## 2. The waves and the bootstrap

No category except `documentation-prose` and `draw` had a live hosted record at campaign start. The gate narrows only a category whose record is in the pull request's base, so the campaign used the documented provisional bootstrap for a category with no earlier citation:

1. **Wave 1 — bootstrap full-suite runs.** Ten disposable stacked draft pull requests (#297–#306), each with one genuine change confined to one category, ran against campaign commit `3b4f4d8`. The manifest classified each category, withheld the candidate closure, and ran the full 178-module inventory: 2,871 portable tests plus 31 deployment-script tests per context, all ten runs green. Wave-1 run IDs are 49487580594, 49487583802, 49487590387, 49487596183, 49487603361, 49487608158, 49487613704, 49487620659, 49487627276 and 49487633095.
2. **Provisional activation.** Commit `6a6a61d` added provisional records citing those wave-1 runs (`"provisional": true`), and updated the operator guide, replay cases and local harness. An initial wave-2 push raced the base update and produced mixed diffs; those ten runs were cancelled and excluded. A frozen base branch, `freebuff/ci-opt-006-qual-base`, kept each diff to one qualification file.
3. **Wave 2 — reduced runs with the provisional record in force.** Eight categories passed on that frozen base. Calendar and Address Book failed `test_test_isolation` because a selected scope did not install Pillow: the origin probe imports every portable test module and `test_prepare_history_figures` imports `PIL` at module level while the probe reported `origin installed, NOT qualified`. Those two runs are excluded as qualification evidence. Commit `ad1ad0f` installed Pillow with the other optional test tools for every portable scope, without changing the observer/MCP flags, and frozen base `freebuff/ci-opt-006-qual-base-fix` re-ran Calendar (#299) and Address Book (#300) successfully. Commit `b388a39` replaced all provisional records with earned records citing the successful wave-2 runs.
4. **Wave 3 — delivered-record revalidation.** A final frozen base, `freebuff/ci-opt-006-qual-base-final` at `b388a39`, ran all ten categories again with the delivered records in force. Two additional disposable draft pull requests, #309 and #310, revalidated the existing prose and Draw records on the same 178-module inventory: prose selected 23 modules (674 tests per context; the extra module is `test_ci_selection_replay` because the changed prose document is named by the replay harness), and Draw selected 29 modules (655 tests per context).

The qualification pull requests #297–#310 are draft evidence and are not merged. The provisional records are gone; no provisional field remains in `tools/ci_scope.py`.

## 3. Implementation changes

- **`documentation-metadata` category.** `tools/ci_scope.py` classifies a documentation-only diff of Markdown, inert docs JSON, docs `*.license` sidecars, and `README.md`/`README.md.license` under a new `documentation-metadata` tier and rule `documentation-consumers`. Its closure is the documentation consumers and contract tests, plus any portable test that reads a changed inert data file.
- **Fail-closed JSON consumption.** Before a docs JSON file is treated as inert, the classifier checks whether its path or file name appears in `src/`, `tools/`, `website/scripts/`, `website/lib/`, `.github/workflows/` or the root `website/*.cjs/.js/.mjs` files. If tooling names it, the file stays full-suite (`documentation_json_consumed`); the check is deliberately conservative. `README.md` and its sidecar are bounded because the wheel packages the README and no tool reads the file at build or test time.
- **Activation records.** Ten `HOSTED_QUALIFIED` records were added (article, metadata and eight format groups). Existing prose and Draw records were left in place and revalidated by separate disposable PRs rather than changed.
- **Workflow fix.** `.github/workflows/ci.yml` installs `Pillow>=13.0.0,<14` alongside jsonschema and fonttools in the optional test-tools step for every portable scope, so the reduced-scope origin inventory can import every test module. The required context names, action pins, observer/MCP gates, fail-closed validation and scheduling are unchanged.
- **Tests and docs.** `tests/portable/test_ci_selection_manifest.py` covers metadata classification, inert JSON readers, tooling-consumed JSON staying full-suite, and non-absorption of code/governance paths; record-state assertions were made explicit. The operator guide, hosted procedure, replay cases and local `tools/qualify_selected_execution.py` scenario list now describe the expanded qualified set.

## 4. Measured improvements

Runner minutes below are the sum of the five job durations in a run (change classification plus four matrix jobs) from GitHub Actions timestamps, not GitHub billing rounding. Wall elapsed includes queued wait and is shown separately.

| Measurement | Wave 1 (ten full-suite runs) | Wave 3 (ten delivered-record runs) | Change |
| --- | --- | --- | --- |
| Runner minutes total | 396.8 | 100.9 | **−74.6%** |
| Matrix runner minutes total | 394.9 | 99.0 | **−74.9%** |
| Portable test executions (all contexts) | 114,840 | 28,688 | **−75.0%** |
| Wall elapsed minutes total | 213.6 | 66.4 | −68.9% |
| Portable tests per context | 2,871 | 506–1,094 | 61.9%–82.4% fewer |
| Runner minutes per run | 36.2–43.6 | 5.7–20.9 | median much lower |
| Selected modules | 178 of 178 | 19–54 of 178 | 10.7%–30.3% of inventory |

Wave 2 total runner minutes were 107.5 for the ten categories (including the two Pillow-fix retries). Wave 3 with the two existing-record revalidations adds 11.4 runner minutes for prose and 6.2 for Draw (118.5 runner minutes and 74.0 wall-elapsed minutes for all twelve runs).

The full-suite wave also ran the observer (81 tests per context) and MCP (4 tests per context) steps because a full selection sets those checks; reduced scopes skip them when their manifest flags are false. The runner-minute comparison therefore includes some work beyond the portable suite in wave 1, which is a real part of the full-selection cost on the required contexts.

## 5. Local verification

- Isolated-wheel origin check: `tools/check_test_origins.py --orders inventory,reversed` against a wheel built from the campaign tree in an isolated venv with Pillow, jsonschema and fonttools reported **178 modules, origin installed, qualified** in both orders, with no contaminating paths, origin changes or import failures. The package source was unchanged after the later CI-only commits.
- `tests/portable/test_ci_selection_manifest.py`: 52 tests OK; with `test_ci_workflows`: 78 tests OK.
- `tools/ci_selection_replay.py --cases docs/ci/selection-replay-cases.json`: 17 of 17 cases pass, including the new article, metadata and tooling-consumed metadata cases.
- No native emulator session, native application, host input injection, workflow dispatch or paid review was used.

## 6. Limitations and remaining opportunities

- **Reduced scopes change process composition.** A selected closure runs in one test process instead of the full inventory; interactions with omitted modules are not exercised. The reverse dependency closure and contract tests limit this risk but cannot eliminate it.
- **The selected-scope Pillow dependency was a real defect.** Calendar and Address Book could not qualify until Pillow was installed for the origin inventory probe; the failed runs are kept in the evidence as diagnostics and the workflow fix is part of the review branch. Any future optional import added at test-module import time could recreate this class of failure.
- **Consumption detection is lexical and conservative.** A docs JSON file stays full-suite if tooling merely mentions its name, including citations such as the evidence files named in `tools/ci_scope.py`. That proves safety at the cost of missing some safe reductions.
- **Metrics include runner queue effects.** Wall elapsed is affected by GitHub concurrency; runner minutes are timestamp sums and differ from any billed minutes. Windows jobs dominate the remaining reduced-run duration.
- **Local scope is one host.** The installed-wheel origin check ran locally on Windows CPython 3.13; Ubuntu and Python 3.14 were hosted only. The full selected closures were executed hosted in all four contexts, not repeated locally for all categories.
- **Remaining opportunities.** All existing reduced categories now have live records. Further work could reduce repeated per-context setup (build, wheel install, optional pip installs) and shorten the expensive contract/origin probes, but no category was left intentionally unqualified and no further reduction is proposed here.

## 7. Handoff

The activation and evidence are on `freebuff/expanded-selective-ci-qualification-campaign` for independent review. A reviewer should confirm the record citations against the wave-2 runs, the delivered-record wave-3 runs, the four context conclusions, the 178-module inventories and the unchanged guarantees in §1 and §3. The disposable qualification and revalidation draft PRs (#297–#310) stay open and unmerged, and the campaign does not merge its own review PR. No branch protection, required check, action pin or merge authority was changed.
