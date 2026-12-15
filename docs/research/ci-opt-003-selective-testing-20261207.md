# Documentation-aware and format-specific CI selection (CI-OPT-003)

**Status:** implemented on a review branch, qualified locally, not merged. Phase 1b
of the [CI performance improvement plan](ci-performance-improvement-plan-20261129.md),
stage 3 of its [sequencing table](ci-performance-improvement-plan-20261129.md#sequencing-effort-and-review-gates).
Supersedes nothing: CI-OPT-002's scheduling, manifest and fail-closed aggregation
are unchanged in behaviour and extended in schema.

**Campaign:** `CI-OPT-003` (Freebuff)
**Branch:** `freebuff/ci-opt-003-selective-testing`
**Base:** `origin/main` `c4c9542c965422ce29a701adb3d3ceec0d60c8ff` (the #275 merge)
**Assignment:** 2026-12-07.

Companion material:
[CI performance baseline 001](ci-performance-baseline-001-20261129.md) (§5.1 categories,
§5.2 projections, §5.3 manifest shape),
[CI scheduling and auditable selection manifests](ci-scheduling-and-selection-manifests-001-20261201.md)
(CI-OPT-002, whose guarantees this extends),
[OS-independent CI invariant consolidation](ci-invariant-consolidation-001-20261201.md)
(CI-OPT-002b, rejected; **not revived** — this campaign adds no shared job, no
sequential prerequisite and no consolidated invariant check),
the [operator guide](../ci/selection-tiers.md), the
[replay cases](../ci/selection-replay-cases.json), the
[sanitized replay results](../evidence/ci-opt-003-selection-replay-20261207.json),
the [mutation controls](../evidence/ci-opt-003-selection-mutations-20261207.json)
and the [usage receipt](../evidence/agent-usage/freebuff-ci-opt-003-20261207-completion.json).

**Visual exemplars: not applicable.** The work is a classifier, a dependency
inventory, a manifest schema, a workflow and their tests. It has no visual state.

## 1. What changed, and what deliberately did not

| Change | Evidence |
| --- | --- |
| `tools/ci_test_dependencies.py` — a reproducible dependency inventory derived from imports, literal dynamic loads, helper/fixture module references and repository path literals | §3, and `test_ci_test_dependencies.py` |
| `tools/ci_scope.py` schema 2: three tiers, per-category selection, recomputed-selection validation | §2, §4 |
| `tools/run_ci_selection.py` — runs exactly the modules a validated manifest names | §4.3 |
| `ci.yml` — full-inventory step, validated selected-scope step, observer/MCP prerequisites that follow the validated selection | §4.3 |
| Replay harness and 15 reviewed cases | §5 |
| Semantic mutation controls for three format groups | §6 |
| Dependency information for CI-OPT-004 | §9 |

Unchanged, and asserted by tests: the four literal required contexts; scheduled and
manual full runs; the same-PR cancellation group and non-PR per-run groups;
fail-closed prerequisite gating; REUSE and the repository audit running in every
required context that runs the portable matrix; artifact-action pinning; the
supported Python matrix; the full portable inventory in the repository; the
reference preview, publication and browser qualification workflows.

Explicitly out of scope and **not implemented**: CI-OPT-004 Supervisor job
isolation, CI-OPT-005 sharding, CI-OPT-006 Python tiering, CI-OPT-007 caching and
post-merge deduplication, action-version upgrades, branch-protection changes,
merge-authority changes and publication-model changes.

## 2. Change classification

The classifier is a small, ordered decision. A path set is narrowed only when the
*whole* diff fits one rule; anything else runs the full portable suite.

| Category | Recognised when | Tier | Portable selection |
| --- | --- | --- | --- |
| `site-only` | every path is `website/`, `docs/site/` or one of the two reference workflows | site-licensing | none; REUSE still runs in each required context |
| `documentation-prose` | every path is a `docs/**/*.md` file the page map does not publish | documentation | the documentation consumers + contract tests |
| `documentation-article` | every path is a `docs/**/*.md` file that **is** a page-map source | documentation | the same set; the browser-qualification prediction records the article |
| `format-isolated` | every path is inside one qualified format group's source prefixes or is one of that group's own test modules | format | the reverse import closure of the changed modules + contract tests |
| `mixed` | site paths **and** non-site paths, and not one documentation or format rule | full-suite | whole suite |
| `non-site` | no site paths, and not one documentation or format rule | full-suite | whole suite |
| `unknown` / `unclassified` | no changed paths, or a classification failure | full-suite | whole suite, with a recorded fallback |
| `scheduled` / `manual` | nightly schedule, manual dispatch | full-suite | whole suite, always |

Decisions worth stating explicitly:

- **`docs/` is not prose by location.** Only Markdown under `docs/` qualifies.
  `docs/evidence/**/*.json`, `docs/research/format-readiness-matrix.json`,
  `docs/site/page-map.json` and every `.license` sidecar fall outside the prose rule
  and run the full suite: they are machine-consumed structured data whose readers
  join paths a static inventory cannot resolve.
- **A published article is distinguished from internal prose** by the page map, not
  by directory. 96 of the repository's Markdown pages are published sources; a
  change to one is `documentation-article`, so the manifest and job summary say a
  published page changed even though the selected test set is the same.
- **A fixture change is never reduced.** `tests/fixtures/**` runs the full suite.
  Tests load fixtures through multi-part path joins (`ROOT / "tests" / "fixtures" /
  "application-generated" / "calendar"`), so the inventory can only over-select.
  Retaining full testing here is a supported result, not a gap.
- **A deletion or rename-away is never reduced.** A changed `src/**.py` or
  `tests/portable/**.py` path that does not exist at the validated revision has no
  dependency node, so the reverse closure cannot name the tests that used it. The
  classifier refuses the reduction and records why.
- **Licensing and governance files are not prose.** `LICENSING.md`, `LICENSE*`,
  `LICENSES/**` and root-level governance Markdown run the full suite.
- **Supervisor and shared code are not format-isolated.** `src/deskmate_formats/
  database.py`, `interchange.py`, `graphics.py`, `supervisor/**` and everything else
  outside a qualified group run the full suite.

### 2.1 Qualified format groups

| Group | Source prefixes |
| --- | --- |
| `calendar` | `src/deskmate_formats/calendar/` |
| `addressbook` | `src/deskmate_formats/addressbook/` |
| `telecom` | `src/deskmate_formats/telecom/` |
| `draw` | `draw.py`, `draw_writer.py` |
| `filer` | `filer.py`, `filer_writer.py`, `filer_graphics.py` |
| `worksheet` | `worksheet.py`, `worksheet_writer.py` |
| `text` | `text.py` |
| `corkboard` | `corkboard.py` |
| `print-companion` | `print_companion.py` |

The test set is **computed**, never listed: it is the reverse import closure of the
group's modules, which is why a Calendar change selects 43 modules rather than the
twelve `test_calendar*` modules. That difference is the safety property. Calendar
format modules are imported by `preservation`, `interchange`, `campaign_env`,
`perf` and four Supervisor modules, so a Calendar change genuinely requires the
tests of all of them, including the Supervisor tests that drive Calendar CLI
templates. Excluding those is CI-OPT-004's decision, and this campaign does not
make it.

## 3. Dependency inventory

`tools/ci_test_dependencies.py` builds a graph over 165 portable test modules, the
`tests/portable` helper modules, `tools/**/*.py`, `tests/fixtures/**/*.py` and
every `src/deskmate_formats` module, then records, per node:

- **imports**, including relative and package-relative forms;
- **literal dynamic loads**: `importlib.import_module`, `spec_from_file_location`,
  `run_module`, `__import__`, `pkgutil` walkers, with every string literal inside
  the call inspected so `Path(__file__).parents[2] / "tools" / "x.py"` resolves;
- **repository path literals**, so a test that names `docs` or `src` is a consumer
  of that subtree;
- **unresolved dependency shapes**: a dynamic load whose target is computed or names
  nothing in the inventory. Six tests have one, and they are required by *every*
  selection.

`python tools/ci_test_dependencies.py inventory` prints the whole graph;
`… groups` prints each group's closure; `… select -- <paths>` prints the required
modules. The inventory is derived, not committed, so it cannot drift from the code.

Measured closure sizes at this revision (of 165 modules), including the six
unresolved tests and seven contract tests:

| Group | Modules | Group | Modules |
| --- | --- | --- | --- |
| calendar | 43 | filer | 21 |
| text | 31 | addressbook | 26 |
| draw | 22 | worksheet | 19 |
| telecom | 17 | corkboard | 13 |
| print-companion | 13 | documentation prose/article | 16 |

## 4. Manifest and workflow integration

### 4.1 Schema 2

The manifest keeps every schema-1 field and adds `classification.tier`,
`classification.group`, `selection.rule`, `selection.basis`, the third mode
`selected-portable-modules`, a real module list for reduced selections, and
`checks.observer_suite` / `checks.mcp_suite`.

### 4.2 Validation is recomputation

Schema 1 validated internal consistency. Schema 2 additionally **recomputes** the
classification from `changed_paths` and the selection from the classification, and
refuses any difference. A manifest cannot name a selection the classifier would not
produce for the paths it itself records. Covered rejections:

- unsupported schema; wrong event, revision or concurrency basis; absent or empty
  gating output; portable output that disagrees with the manifest;
- unknown category; tier/group that does not match the category; a group that is
  not qualified; a group named for a non-format category;
- path lists that do not partition, repeat an entry, or violate the site allowlist;
  a changed-path count that disagrees; illegal event/category pairs; fallback set
  without an unresolved category, or the reverse;
- a selection that names an absent module, repeats one, overlaps `omitted`, fails
  to account for every module, or selects everything while claiming a reduced mode;
- a command, discovery directory or rule that does not belong to the mode;
- a classification or selection that disagrees with the changed-path recomputation;
- reduced coverage for `mixed`, `non-site`, `unknown`, `unclassified`, any fallback,
  or any scheduled/manual run;
- `checks.reuse_lint` or `checks.repository_audit` switched off; observer/MCP flags
  that disagree with the selected modules;
- `qualification_scope` flags that disagree with the selection or the event; a
  required-context list that is not exactly the four literal names.

### 4.3 Execution

The required job's validate step republishes `portable`, `mode`, `observer` and
`mcp`. Then:

- `full-portable-suite` runs the unchanged whole-suite discovery step;
- `selected-portable-modules` runs `python tools/run_ci_selection.py`, which
  re-reads the manifest, refuses any other mode, refuses a module that does not
  exist, prints every selected and omitted module and executes exactly the recorded
  list with `unittest`;
- `site-only-licensing` runs neither, as before.

The wheel is built and installed on both operating systems and both interpreters
for **every** portable selection, and the import/CLI check, deployment script
tests, Ruff, the repository audit and REUSE run for every portable selection. Only
the observer image extra, the observer modules, the MCP extra and the MCP stdio
module follow the validated selection. A reduced selection therefore cannot skip
packaging, portability or publication checks.

The job summary states the category, tier, group, reason, mode, rule, how many
modules ran, how many were intentionally omitted (with examples), which mandatory
checks ran, whether the observer and MCP suites ran, and whether the run was
scheduled or manually dispatched.

## 5. Historical replay

`tools/ci_selection_replay.py` replays a reviewed case file. Each case records its
intent, the exact changed-path inventory and the expected category, mode and group;
the tool recomputes, compares, and reports disagreements without repairing them.

Results: **15 of 15 pass**, in
[the sanitized replay evidence](../evidence/ci-opt-003-selection-replay-20261207.json).

| Case | Intent | Classification | Outcome |
| --- | --- | --- | --- |
| `pr-208-prose-only` | prose-only correction (real PR) | `documentation-prose` | 16 of 165 modules |
| `path-set-published-article` | published research article | `documentation-article` | 16 modules |
| `path-set-reference-image-manifest` | screenshot + reference-image manifest | `site-only` | 0 modules, REUSE still runs |
| `path-set-native-fixture-addition` | native-fixture addition | `non-site` | full suite |
| `path-set-calendar-format-subtree` | isolated format implementation (PR #257 paths) | `format-isolated` / `calendar` | 43 modules |
| `path-set-pr-257-full` | the same campaign in full | `mixed` | full suite |
| `path-set-shared-database` | shared DMDB change | `non-site` | full suite |
| `path-set-supervisor` | Supervisor change | `non-site` | full suite |
| `path-set-packaging` | packaging change | `non-site` | full suite |
| `path-set-ci-infrastructure` | workflow + selection tool | `non-site` | full suite |
| `path-set-deleted-module` | deleted module inside a group | `non-site` | full suite (deletion refused) |
| `path-set-renamed-out-of-site` | rename out of the site allowlist | `mixed` | full suite |
| `path-set-unclassified` | unknown path | `non-site` | full suite |
| `pr-275-express-publisher` | recent integrated mixed campaign | `mixed` | full suite |
| `pr-276-concurrent-laboratory` | recent integrated non-site campaign | `non-site` | full suite |

Two cases initially disagreed and both were resolved by fixing the *case*, not the
classifier: the "deleted module" case named a module that still exists (correctly
classified `format-isolated`), and PR #276's first parent had been recorded as
another pull request's merge commit (the diff was empty, producing an
`empty-selection` fallback). The second is a reminder that replay evidence is only
as good as the revisions it names.

**Coverage honesty.** Of 67 recently merged pull requests, one diff is documentation
Markdown alone and none is confined to one format group; the rest are mixed or
non-site. The repository's real change stream therefore exercises the *full-suite*
branches far more than the reduced ones. The reduced cases that exist are path sets
derived from real PRs and are labelled as such in the case file. This is the
strongest statement the history supports, and it is why the mutation controls below
matter more than the replay count.

## 6. Mutation controls

`tools/ci_selection_mutation_check.py` runs, for each control: the dependency-derived
selection unmutated (must pass), the same selection with one semantic one-line
mutation of the changed module (must fail), then restores the file bytes.

| Control | Mutation | Selected modules | Result |
| --- | --- | --- | --- |
| `corkboard-row-terminator` | `TERMINATOR = b'\\x0D'` → `b'\\x0A'` | 14 | **completed**: baseline passed, mutated run failed |
| `draw-palette-size` | `PALETTE_SIZE = 64` → `65` | 22 | defined, **deferred** |
| `calendar-index-header-size` | `INDEX_HEADER_SIZE = 0x28` → `0x29` | 43 | defined, **deferred** |

The completed control is semantic (a format constant changes), not a synthetic
import error: it demonstrates that the selected set detects a defect in the changed
module. It does **not** demonstrate that the omitted modules add no value for other
defects. A first attempt mutated the fixed note size, which made the selected suite
run far past this session's budget; the control was replaced with a fast-failing
mutation and the remaining two were deferred rather than reported unverified. The
evidence file records the completed and pending controls separately, and the tool
bounds every run with a timeout.

## 7. Verification and performance

### 7.1 What ran locally

See §10 for the exact commands and outcomes, including the checks this host could
not run.

### 7.2 Cost

All figures are **local** unless labelled otherwise. The baseline's local mean for
the full portable suite is 1399.45 s and its hosted Windows projection is 832 s
(baseline §5.2); neither is a success criterion here.

| Selection | Modules | Local run | Basis |
| --- | --- | --- | --- |
| whole suite (baseline) | 165 | 1399.45 s | baseline §5.2, mean of three iterations |
| documentation prose/article | 16 | not timed | module count measured; run deferred |
| calendar format subtree | 43 | not timed | module count measured; run deferred |
| corkboard | 14 | 63.7 s, then 121 s for the control's pass+fail pair | measured on this host |

Selection overhead is one dependency-graph build per classification and one
recomputation per required context, plus one graph build inside the runner. It is a
few seconds on this host, small relative to any test step, but it is **not** free:
it is the one cost every run now pays, including the full-suite runs that previously
paid nothing. It is not measured on a hosted runner.

**Projected** hosted effects, using the baseline's 0.522 scale and 102 s of Windows
job fixed cost, are not claimed as measurements. The shape of the saving is
different from the plan's T1 projection (111 s) because the computed closure keeps
the Supervisor tests that depend on Calendar: the plan's T1 assumed the Supervisor
group could be omitted, which is CI-OPT-004's decision. A documentation-only change
should land near the plan's 107 s projection; a Calendar change will land well above
its 111 s.

**No reduction is appropriate** — and none is made — for fixtures, deletions,
shared modules, packaging, CI infrastructure, Supervisor code, licensing and
governance files, mixed campaigns and unclassified paths.

## 8. Fail-closed behaviour preserved

- The four required contexts keep their literal names; the matrix is unchanged.
- A failed, cancelled or skipped `changes` job still produces four *failing*
  contexts rather than four skipped ones.
- A missing, empty, malformed, unsupported-schema, inconsistent or
  nonexistent-module manifest still fails the required context.
- A reduced selection is only executed through the validated manifest; the runner
  refuses any other mode.
- Scheduled and manual runs always run the whole inventory; a dispatch input cannot
  reduce coverage.
- REUSE, the repository audit, packaging and installation run for every portable
  selection, including reduced ones.

## 9. Handoff to CI-OPT-004

The inventory now answers the questions Supervisor isolation needs:

- `python tools/ci_test_dependencies.py inventory` records, for every test module,
  the source modules it depends on and the unresolved shapes it has;
- the Supervisor group's tests are those whose closure contains
  `deskmate_formats.supervisor`, and the campaign records that **format groups
  already pull Supervisor tests in** through `supervisor/execution_source.py` and
  `supervisor/task_git.py` referencing Calendar modules;
- the contract tests that must stay in every selection are named in one place
  (`CONTRACT_TESTS`), so a boundary review can state exactly what it keeps.

CI-OPT-004 must re-verify the boundary at its own revision before excluding the
Supervisor group from any format change. This campaign does not exclude it.

## 10. Verification record

| Check | Result |
| --- | --- |
| `python -m unittest tests.portable.test_ci_scope tests.portable.test_ci_test_dependencies tests.portable.test_ci_selection_manifest tests.portable.test_ci_workflows` | **87 tests, OK** |
| `python -m ruff check src tests/portable tools` | **all checks passed** |
| `python -m reuse lint` | **compliant, 2623 / 2623 files** |
| `python tools/audit_repository.py` | **passed** (no `dist/` members on this host; see the limitation below) |
| `python tools/ci_selection_replay.py` | **15 / 15 pass** |
| `python tools/ci_selection_mutation_check.py` | **1 of 3 controls completed and detected; 2 deferred** (§6) |
| `python -m unittest discover -s tests/portable -v` | **not run**: the full suite is ~23 minutes on this host and the session ended first. Hosted CI runs it on the pull request. |

**Host limitation.** The local wheel build fails on this Windows host with
`[Errno 2] No such file or directory: …dist-info\\licenses\\LICENSES/…` — a
setuptools license-file path bug in this environment, unrelated to this change
(`python -m build` is not part of the change). Local runs therefore use
`PYTHONPATH=src` rather than an installed wheel, and `tools/audit_repository.py`
sees no `dist/` members here. Hosted CI builds and audits the wheel normally, and
the independent reviewer's hosted run is the authoritative packaging check.

## 11. Limitations and risks

- **Hosted behaviour is unverified**, as in CI-OPT-002: no disposable pull request,
  no artificial `main` push, no dispatch. The four failing contexts under a failed
  prerequisite, artifact plumbing and the selected-scope step's hosted execution
  remain for the integration reviewer.
- **The replay is path-set heavy.** Real history contains almost no narrowly scoped
  diffs, so most reduced-category evidence is derived path sets, not real runs.
- **The dependency inventory is static.** Literal dynamic loads, path literals and
  helper imports are covered; a computed import or a path built entirely from
  variables is not. Six modules are always selected for that reason, and any future
  test with an unresolved shape joins them automatically.
- **Mutation controls are one per group and semantic only.** They are not a
  mutation-testing score.
- **Reduced selections run contract tests that are themselves slow on Windows**
  (`test_repository_audit` inspects `dist/`), so the fixed cost of a reduced run is
  not proportional to the module count.
- **A reduced selection changes test-process composition.** The full suite runs 165
  modules in one process; a reduced run runs a subset. Modules that depend on import
  order or shared process state would behave differently. No such dependency is
  known, and the contract tests run in both shapes, but it is not proven absent.
- **`tools/ci_scope.py` imports a sibling tool module.** Both are checked out
  together, so the required job has it; a partial checkout of `tools/` alone would
  fail closed with an import error rather than select nothing.

## 12. Independent-review items

1. Confirm the four required contexts still report and that the reduced-scope step
   executes on a hosted run.
2. Confirm a reduced selection still fails when a contract test fails (e.g. remove a
   `.license` sidecar in a documentation-only PR).
3. Confirm the artifact download still succeeds for a selected-scope run.
4. Re-read ruleset 26284411 before merge (read-only).

## 13. Correction 2026-12-08 (independent review)

Two review findings were valid and are corrected on this branch. Both concerned
executed correctness rather than selection construction.

### 13.1 The selected runner did not reproduce discovery import semantics

`tools/run_ci_selection.py` executed `python -m unittest tests.portable.test_x`.
Ordinary discovery runs `python -m unittest discover -s tests/portable`, which puts
`tests/portable` on `sys.path` and imports each module by its **bare** name
(`test_calendar`). Portable tests rely on that: `test_calendar.py` imports
`synthetic`, `test_calendar_corpus.py` imports `calendar_corpus`, and
`test_telecom_verify_transfer.py` imports `test_telecom_fatdisk`. Under the dotted
name those imports raised `ModuleNotFoundError`, so a Calendar-only selection
could not have executed at all. Worse, a module imported by a sibling would have
existed under two identities, so its tests could run twice.

The runner now validates the manifest's dotted names, maps each to its bare
discovery identity, refuses duplicates of that identity, and executes
`python -m unittest -v <bare names...>` from the repository root with
`tests/portable`, the root and any inherited `PYTHONPATH` (relative entries
resolved against the root) on the path. It still executes exactly the validated
inventory, and a failure propagates the unittest status unchanged.

Regression qualification: `tests/portable/test_ci_selected_runner.py` executes the
real runner in a subprocess against a throwaway checkout, covering a bare sibling
helper, a test importing another test module, a single module identity (an
import-time record proves the provider is imported once), a project package
import, a failing selected test, accurate omitted reporting, and six fail-closed
manifest shapes.

### 13.2 Changed test modules were not reverse-dependency seeds

`DependencyGraph.required_tests` selected a changed test module but did not add it
to the closure seeds, so a test that reuses a helper **from another test module**
was omitted. The reviewed counterexample is real:
`test_telecom_verify_transfer` imports `build_image` from `test_telecom_fatdisk`;
a change to the provider selected 14 modules and left the consumer out.

Changed test modules are now seeds as well as selected modules, so their direct
and transitive importers are selected even when no production module changed.
Package-qualified spellings (`tests.portable.test_x`, `tools.archive.x`) resolve
onto the same nodes through a new alias table, and literal dynamic imports of a
test module are edges too. Where a shape still cannot be resolved the test remains
in the always-selected set, and the full suite remains the answer for anything the
classifier cannot justify.

### 13.3 Recomputed inventories and replay

Recomputed with the corrected resolver (this revision):

| Group | Selected modules (was) | Group closure (was) |
| --- | --- | --- |
| calendar | 45 (44) | 35 (35) |
| addressbook | 33 (33) | 24 (24) |
| telecom | 31 (31) | 22 (22) |
| draw | 23 (23) | 14 (14) |
| filer | 22 (22) | 14 (14) |
| worksheet | 20 (20) | 11 (11) |
| text | 24 (24) | 24 (24) |
| corkboard | 14 (14) | 5 (5) |
| print-companion | 14 (14) | 5 (5) |
| documentation | 17 (17) | — |

The only selection that changes is a changed **test** module: the telecom
counterexample grows from 14 to 15 modules and now contains
`tests.portable.test_telecom_verify_transfer`. Group closures for source changes
are unchanged, so the expected execution cost of every previously measured case is
unchanged; the replay was nonetheless re-executed, not reused.

Replay: `docs/evidence/ci-opt-003-selection-replay-20261208.json`, 15 of 15
agree. Twelve of those cases are full-suite selections and therefore gained the
new `tests.portable.test_ci_selected_runner` module (a new module in the
inventory, not a dependency change). The three reduced cases are unchanged apart
from that module appearing where the full inventory is selected. Two cases
(`pr-208-prose-only`, `pr-275-express-publisher`, `pr-276-concurrent-laboratory`)
are measured historical pull requests; the remainder are path sets derived from a
named pull request, and are labelled `kind: paths` in the evidence.

### 13.4 Qualification status

Local qualification evidence is recorded again in §14.4
(`docs/evidence/ci-opt-003-selected-execution-qualification-20261210.json` and
`docs/evidence/ci-opt-003-selection-mutations-20261210.json`).
Hosted: not exercised. The procedure is
`docs/ci/hosted-qualification-procedure.md`. Reduced routing must not be described
as qualified, nor enabled by policy change, until a real pull request has passed
that procedure in all four required contexts.

Local limitation found while qualifying: `test_supervisor_s2_live` (a
documentation consumer) blocks for more than 90 seconds on this host with no live
S2 peer, so a documentation or Calendar selection cannot complete here without a
timeout. That is an environment limit, not a selection result; it is recorded
rather than hidden, and this host exercised only CPython 3.13.

## 14. Correction 2026-12-10

This revision integrates current `main` and corrects the three remaining
independent-review findings that affected executed correctness rather than
selection construction. No reduction rule was widened, and no required context,
branch-protection rule or merge policy was changed.

### 14.1 Integration of the artifact-action migration

The branch was merged with `origin/main` `c2be275` (merge of PR #283, the
reviewed artifact-action migration) at merge commit `1d77f80`. The merge keeps
both project-status entries and both sides of the workflow test module. The
reviewed pins are unchanged and still asserted: `upload-artifact`
`cf430e030ddbb5b0abf93d22962f4752f3646cd9` (`v7.0.2`),
`download-artifact` `9000827ccba6bdab643e8b6fd33ac0654aef8333` (`v8.0.2`) and
`upload-pages-artifact` `fc324d3547104276b827a68afc52ff2a11cc49c9` (`v5.0.0`).
The artifact contract test and the mutable-tag refusal run on every workflow.

### 14.2 Package initializers are import dependencies

Import resolution recorded the leaf module an import names and stopped there.
Python executes each parent package initializer first, so a change confined to
`src/deskmate_formats/calendar/__init__.py` selected **no** Calendar test:
`test_calendar` and `test_calendar_sdk` execute that initializer through their
submodule imports, but the graph gave them no edge to it. `_package_initializers`
now adds every known dotted prefix of every resolved import, including the
importing module's own package. It applies to static absolute imports, relative
imports, package-qualified test and tool imports, and literal dynamic loads
(`importlib.import_module`, `spec_from_file_location` and the other supported
calls). A shape that still cannot be resolved keeps the existing conservative
treatment: the test runs in every selection, and any change the classifier cannot
justify narrowly runs the full suite.

Regression coverage:

- `test_package_initializer_change_requires_its_calendar_consumers` uses the real
  repository: a change to `calendar/__init__.py` classifies as `format-isolated`
  `calendar` and requires `test_calendar` and `test_calendar_sdk`;
- synthetic graphs cover an absolute leaf import, a relative import and a literal
  dynamic leaf import, each selecting its consumer from an initializer-only
  change;
- the existing unresolved-shape tests still require the six unresolved modules in
  every selection.

Recomputed at this revision: **170** portable modules; a Calendar change selects
**47** modules and a documentation change **18** (was 45 and 17 before this
correction and the main integration). The increase is not a rule change. Two new
selection-test modules and one archival test module joined the inventory; the
selection tools already record a dependency on every package initializer through
the `"__init__.py"` file-name literal they contain, so those modules follow a
Calendar change. That is conservative over-selection, not under-selection.

### 14.3 Replay availability is not success

`tools/ci_selection_replay.py` recorded an absent historical revision as
`unavailable` and then exited zero whenever no case *disagreed*. In a shallow
clone, an entirely unavailable replay therefore looked like a successful one.
The command now writes a `qualification` block (`requested`, `available` and
`unavailable` counts, `complete`, `qualified`) and exits zero only when every
requested case replayed **and** agreed with its reviewed expectation. An empty
case list fails. `--permissive` remains available for diagnostics, exits with
status **2** and labels the evidence `permissive: true`, `qualified: false` and
`complete: false`, so its output cannot be read as qualification.

Regression coverage: `tests/portable/test_ci_selection_replay.py` covers an
unavailable case in an otherwise successful replay, an entirely unavailable
dataset, a genuine success, a disagreement, the permissive mode and an empty
file.

Recomputed with all 15 reviewed cases available: **15 of 15** agree, and the
regenerated evidence is
`docs/evidence/ci-opt-003-selection-replay-20261210.json`.

### 14.4 Mutation results carry their failure mode

`TimeoutExpired.stderr` is byte-valued even under `text=True` on this
interpreter, so a timed-out mutation reached `json.dumps` as bytes and lost the
whole evidence file. Captured output is now decoded before storage, bounded to
the last 20 lines, and classified:

| Outcome | Meaning |
| --- | --- |
| `passed` | the run completed and every selected test passed |
| `assertion-failure` | unittest reported `FAILED (failures=…)` with no errors |
| `timeout` | the run exceeded its bound |
| `unavailable-environment` | the run failed to import a selected module |
| `execution-error` | any other non-zero run, including unittest errors |

A control is `detected` only when the unmutated selection passed and the mutated
selection produced an `assertion-failure`. A timeout, an execution error or an
unavailable environment is recorded as itself and fails the control; the earlier
code counted a timeout as detection. The reverse-dependency control additionally
requires the removed-selection mutation to pass unchanged; otherwise it is
`control-invalid`, not `detected`.

Regression coverage: `tests/portable/test_ci_selection_mutation_check.py` covers
the assertion/timeout/import/execution classifications, the dispositions, a
child that writes non-UTF-8 bytes to stderr, and a timed-out child that writes to
stderr and must still serialise.

A second decoding defect was found while qualifying, in the harness rather than
the classifier: `subprocess.run(text=True)` decoded test output with the host
locale (cp1252), and the selected tests emit CP437 bytes. The reader thread died,
the captured output was lost and a real assertion failure was misclassified as
an execution error. Both `tools/ci_selection_mutation_check.py` and
`tools/qualify_selected_execution.py` now decode explicitly as UTF-8 with
replacement, so hostile bytes cannot erase the result. The qualification harness
also expected validation to *pass* for a malformed manifest; that expectation was
wrong (a malformed manifest must fail validation) and is corrected.

Recomputed controls on this revision:

| Control | Selected modules | Baseline | Mutated | Disposition |
| --- | --- | --- | --- | --- |
| `corkboard-row-terminator` | 16 | passed | `assertion-failure` | **detected** |
| `draw-palette-size` | 25 | passed | `assertion-failure` | **detected** |
| `telecom-test-helper-consumer` | 15 | passed | `assertion-failure` | **detected**, and the same mutation passes when reverse-dependency selection is removed |
| `calendar-index-header-size` | 47 | — | — | **deferred**: an earlier run exceeded the 600 s per-run bound on this host, so it is recorded as not completed, not as detection |

The reverse-dependency control also confirms `test_telecom_verify_transfer` is in
the 15-module selection and that the mutated provider passes when the consumer is
removed, so the detection is caused by the behaviour under test.

### 14.5 Local selective execution actually occurs

The qualification harness executes the production runner, not a copy of it.
Each scenario builds a manifest with `tools/ci_scope.py`, validates it with the
same `validate` command the required context runs (with `EVENT_NAME`,
`EXPECTED_PORTABLE` and `GITHUB_SHA` set), then runs
`python tools/run_ci_selection.py --manifest …` in a subprocess and records what
ran. Recomputed on this revision (CPython 3.13.17, Windows):

| Scenario | Category | Mode | Selected / omitted | Tests run | Exit | Wall |
| --- | --- | --- | --- | --- | --- | --- |
| Draw source change | `format-isolated` | selected | 25 / 145 | 554 | 0 | 80.0 s |
| Changed telecom test helper | `format-isolated` | selected | 15 / 155 | 404 | 0 | 67.3 s |
| Calendar + packaging | `non-site` | full suite | 170 / 0 | 0 | 1 | 0.2 s |
| Malformed manifest | — | — | — | 0 | 1 | 0.2 s |
| Inconsistent manifest | `format-isolated` | selected (tampered) | 47 / 0 | 0 | — | 0.0 s |

The two reduced runs are the evidence this campaign previously lacked: a
classified change selected a subset, the validator approved that subset, and the
runner executed exactly those modules and passed. The telecom case also proves
the reverse-dependency fix end to end: the selection contains both
`test_telecom_fatdisk` and its consumer `test_telecom_verify_transfer`. The three
refusals show the fail-closed side: a full-suite manifest is refused by the
reduced runner, a malformed manifest is refused before any test, and a tampered
reduced manifest is refused by validation.

**Demonstrated versus proposed.** Demonstrated: the selected-scope execution
path, manifest validation, import semantics, omission accounting and refusal
paths on one host and interpreter. Proposed and unproven: the same behaviour on
the four hosted required contexts, the other Python version, hosted artifact
upload/download, and job-level gating and summaries. Those belong to the hosted
procedure and the integration reviewer.

### 14.6 Hosted status and the conservative fallback

Hosted reduced execution remains **not exercised**. This pull request changes CI
infrastructure, so its own diff classifies as `non-site` and runs the full suite;
a green full run cannot qualify the reduced path. No workflow was dispatched, no
disposable pull request was created, and branch protection, required jobs and
merge policy are unchanged.

Until a real pull request passes
[the hosted procedure](../ci/hosted-qualification-procedure.md) in all four
required contexts, reduced routing stays unqualified. The conservative
full-suite fallback therefore remains the answer for anything the classifier
cannot justify (fixtures, deletions, shared modules, Supervisor and packaging
code, CI infrastructure, licensing, mixed and unknown paths), and a change that
cannot be resolved must still select everything. Claiming otherwise would report
a scope that was never checked.

### 14.7 Verification record (2026-12-10)

CPython 3.13.17 on Windows, `PYTHONPATH=src`, campaign virtual environment:

| Check | Result |
| --- | --- |
| `test_ci_scope`, `test_ci_test_dependencies`, `test_ci_selection_replay`, `test_ci_selection_mutation_check`, `test_ci_selection_manifest`, `test_ci_workflows`, `test_ci_selected_runner` | **133 tests, OK** |
| `ruff check src tests/portable tools` | **all checks passed** |
| `tools/audit_repository.py` | **exit 0** |
| `reuse lint` | **compliant, 2642 / 2642 files** |
| replay | **15 of 15 pass; `complete` and `qualified` true** |
| mutation controls | **2 semantic controls and the reverse-dependency control detected; Calendar deferred** |
| selected-execution qualification | **5 of 5 scenarios met** |
| full portable suite | **not run locally**; hosted CI runs it on the pull request |
| hosted reduced execution | **not exercised**; the procedure and the four required contexts stay with the integration reviewer |

Only CPython 3.13 was available on this host, so the Python 3.14 matrix legs and
the Ubuntu legs were not exercised locally. That limitation is unchanged from the
earlier revision and is not a claim about those contexts.

## 15. Hosted qualification and the activation gate — 2026-12-13

Section 14.6 is superseded by this section. It described hosted qualification as
pending while the workflow already ran reduced selections, which the 2026-12-12
independent review held as activation before qualification.

### 15.1 The defect

`.github/workflows/ci.yml` gated the full-inventory step off whenever the
classifier returned `selected-portable-modules`. A green full run of the pull
request proved nothing about that path, and nine reduced categories — both
documentation tiers and eight format groups — would have activated on merge with
no hosted evidence for any of them. The review asked for either hosted
qualification first, or full required-context execution for every unqualified
category.

### 15.2 Both remedies

Both were done, because either alone leaves a gap.

**Hosted qualification.** Two disposable stacked pull requests were opened
against `freebuff/ci-opt-003-selective-testing` (not `main`), marked draft, and
never merged. Each carries one genuine change confined to one category, so the
ordinary pull-request workflow classifies a reduced selection and runs it on all
four required contexts. No workflow was dispatched, no override input was used,
and the workflow definition is the one reviewed at `e218cd0`.

| Category | Qualification PR | Head | Workflow run | Classification | Selected / omitted | Tests per context | Four contexts |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `documentation-prose` | [#286](https://github.com/smartyhall/deskmate-formats/pull/286) | `a43def5` | [49059405956](https://github.com/smartyhall/deskmate-formats/actions/runs/49059405956) | `documentation-consumers`, `selected-portable-modules` | 18 / 154 of 172 | 552 | all success |
| `format-isolated` group `draw` (withdrawn) | [#287](https://github.com/smartyhall/deskmate-formats/pull/287) | `217047b` | [49053528731](https://github.com/smartyhall/deskmate-formats/actions/runs/49053528731) | `format-import-closure`, `selected-portable-modules` | 25 / 145 of 170 | 554 | all success |

The prose row is a re-run at `a43def5`, whose base is the gate commit, so the
`HOSTED_QUALIFIED` record and the validator were in force while the reduced
scope executed. An earlier run at `0c70c59` qualified the same category before
the gate existed; both are kept in the evidence file.

In both runs, in every one of the four contexts, the log shows the manifest
validation line, the `Selected scope: N of M portable modules` line, every
`selected:` and `omitted:` path, and `OK`. The full-inventory step is `skipped`,
which is the reduction under test. REUSE, build, install, import and CLI check,
deployment-script tests (31), static analysis and the repository audit are
`success` in all eight contexts. Full detail, including the module inventories
and each step conclusion, is in
[`docs/evidence/ci-opt-003-hosted-qualification-20261213.json`](../evidence/ci-opt-003-hosted-qualification-20261213.json).

**The Draw qualification was withdrawn the same day.** Passing the procedure is
necessary but not sufficient: the reduction must also be safe at the head that
would carry it. Integrating `origin/main` `a47bb6c` (PR #284) made the 25-module
Draw closure fail one test deterministically:
`test_preservation.DetectionTest.test_plain_text_requires_explicit_selection`
finds its in-process CLI capture empty when `test_input_delivery` ran earlier in
the same process. The other 24 modules pass without that one, and the whole
inventory is green in CI, so the defect is an interaction inside the reduced
scope, not a failure of the module itself. `HOSTED_QUALIFIED` therefore has no
`format-isolated:draw` entry. `WITHDRAWN_QUALIFICATIONS` keeps the run, the head
and the reason, and the group runs the whole inventory again until the
interaction is fixed and a hosted run of the group is green at that fix.

**Activation gate.** Classification alone no longer narrows a required context.
`tools/ci_scope.py` holds a `HOSTED_QUALIFIED` record keyed by category (and by
group for a format), and `derive_selection` narrows only when that record exists.
Every other reduced category runs the whole inventory and records the closure it
withheld in `selection.qualification.candidate`. The manifest validator refuses a
`selected-portable-modules` mode whose status is not `hosted-qualified`, refuses
a hosted record that does not cite its head and run, and refuses a withheld
candidate that was dropped. A category therefore cannot be activated by
classifying a diff: it is activated by a reviewed record that cites a hosted run.

### 15.3 What the runs prove, and what they do not

Demonstrated: reduced execution on `ubuntu-latest` and `windows-latest` with
Python 3.13 and 3.14, through the real workflow, with the same four required
context names, the same artifact contract, the same mandatory checks, and the
full-suite fallback still in force for everything else. Also demonstrated, by
withdrawing Draw: the gate is not ceremonial, and a qualification that stops
holding at a later head stops reducing coverage. Not demonstrated: the article
tier and all nine format groups, which keep the full suite.

### 15.4 Categories that remain unqualified

| Category | What a diff runs now | Why |
| --- | --- | --- |
| `documentation-article` | whole inventory; the 18-module closure is recorded as a withheld candidate | no hosted run of a published-article diff; its closure is already qualified through prose, but a separate record is required |
| `format-isolated`: `calendar`, `addressbook`, `telecom`, `filer`, `worksheet`, `text`, `corkboard`, `print-companion`, `draw` | whole inventory; each closure (16–49 modules) is recorded as a withheld candidate | no hosted run for these groups, and the Draw record was withdrawn after the merged head broke its closure |
| `site-only`, `mixed`, `non-site`, `unknown`, `scheduled`, `manual` | unchanged | site-only runs licensing only; the rest run the whole suite by design |

A withheld candidate is data, never execution. It shows the closure the
classifier derived and what a future qualification would run.

### 15.5 Enforced and covered

The gate is enforced in `derive_selection` and `validate_manifest`, so it holds
for the classifier job, for each of the four required contexts, and for the local
harness. Regression coverage in
`tests/portable/test_ci_selection_manifest.py`:

- a format group with a hosted record selects its closure;
- a format group without one runs the full suite and records the candidate;
- a qualified category records the head and the workflow run it cites;
- a selected mode without a hosted record is refused;
- a hosted record without its run or head is refused;
- a withheld candidate cannot be dropped;
- the article tier keeps the full suite while recording the prose tier's closure.

### 15.6 Verification record (2026-12-13)

Integrated `origin/main` at `a47bb6c` (PR #281 and #284) before these numbers.
The hosted runs used the 170-module inventory at `e218cd0`; the merged branch now
has 172 portable modules.

| Check | Result |
| --- | --- |
| focused CI tests (`test_ci_scope`, `test_ci_test_dependencies`, `test_ci_selection_replay`, `test_ci_selection_mutation_check`, `test_ci_selection_manifest`, `test_ci_workflows`, `test_ci_selected_runner`) | **140 tests, OK** |
| `ruff check src tests/portable tools` | **all checks passed** |
| `tools/audit_repository.py` | **exit 0** |
| `reuse lint` | **compliant** |
| replay | **15 of 15 pass**, `complete` and `qualified` true |
| local selected-execution harness | every requested scenario meets its expectation; no reduced scope executes locally on this head, because the only qualified category's 18 modules include `test_supervisor_s2_live`, which blocks on this host |
| draw mutation control | re-run before the withdrawal: baseline passed, mutated run `assertion-failure` → **detected** |
| hosted reduced execution | **qualified for `documentation-prose` only**; Draw was qualified and withdrawn |
| full portable suite locally | not run; the hosted matrix runs it |

Only CPython 3.13 was available locally, so the 3.14 and Ubuntu legs remain
hosted-only. The Article tier and all nine format groups are unqualified by every
measure in this section, and the conservative fallback covers them.

Nothing is merged. Branch protection, required check configuration and merge
authority are unchanged, and the integration decision stays with the independent
reviewer.

CI-OPT-006 revalidation question: the [selection tiers](../../ci/selection-tiers.md) page records why a documentation-only pull request runs the documentation consumers and the nightly suite still covers the repository.
