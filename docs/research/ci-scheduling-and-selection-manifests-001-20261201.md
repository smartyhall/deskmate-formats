# CI scheduling and auditable selection manifests (CI-OPT-002)

**Status:** Phase 1a of the
[CI performance improvement plan](ci-performance-improvement-plan-20261129.md)
implemented on a review branch. This document records what changed, what was
verified locally, and which event-level behaviour can only be confirmed by hosted
runs after independent integration review. Nothing was self-merged, no pull
request was created for measurement, and no push to `main` was manufactured.

**Campaign:** `ci-scheduling-and-selection-manifests-001` (Freebuff, CI-OPT-002)
**Branch:** `freebuff/ci-scheduling-and-selection-manifests`
**Base:** `origin/main` `164200047c5a09fde0385866e9ac695093f603c7`
**Assignment:** 2026-12-01.

Companion material:
[CI performance baseline 001](ci-performance-baseline-001-20261129.md) (measurement
and analysis; §2.6 and §5.3–§5.5 define the requirements implemented here),
[the improvement plan](ci-performance-improvement-plan-20261129.md) (Phase 1a),
and the [sanitized evidence summary](../evidence/ci-scheduling-and-selection-manifests-001-20261201.json).

**Visual exemplars: not applicable.** The change is workflow scheduling, a
classifier and its tests; it has no visual state.

## 1. Scope

Phase 1a only, exactly as the assignment defines it:

| Requirement | Implementation |
| --- | --- |
| Pull-request concurrency cancels superseded runs of the same PR only | `concurrency` block in `ci.yml` keyed by workflow and PR number |
| Non-PR events get a unique per-run group and are never displaced | same block, `github.run_id` group with `cancel-in-progress: false` |
| The same distinction in the reference browser qualification workflow | `reference-qualification.yml` group narrowed from `github.ref` |
| A versioned machine-readable selection manifest | `tools/ci_scope.py` writes `ci-selection/selection-manifest.json`, schema version 1 |
| Manifest validation is fail-closed | every required context runs `python tools/ci_scope.py validate` before any test, and the matrix job fails rather than being skipped when its prerequisite did not succeed |
| Four required context names preserved literally | matrix job name unchanged; `REQUIRED_CONTEXTS` repeated in the manifest and asserted by tests |
| Site-only REUSE failures propagate through a required context | REUSE lint is now unconditional in the matrix jobs; the skip message describes what `reference-preview` actually runs |
| Nightly full matrix and manual full-test override | `schedule` (`cron: 17 6 * * *`) and `workflow_dispatch` input `full` |

**Not implemented here,** per the assignment's scope boundaries: documentation-aware
tiers, Supervisor isolation, sharding, Python-version tiering, invariant-check
consolidation (CI-OPT-002b) and caching. Routine test selection is unchanged
apart from the licensing correction: a diff that requires the portable matrix still
runs the entire suite on all four legs.

## 2. Changed files

| Path | Change |
| --- | --- |
| `.github/workflows/ci.yml` | concurrency block; `schedule` and `workflow_dispatch` triggers; manifest emission, upload, download and fail-closed validation; unconditional REUSE lint; corrected site-only message |
| `.github/workflows/reference-qualification.yml` | concurrency group narrowed from `github.ref` to the event-aware group |
| `tools/ci_scope.py` | manifest emission (`build_manifest`), file loader and validator (`validate_manifest`), `validate` subcommand, portable-module inventory |
| `tests/portable/test_ci_selection_manifest.py` | 47 tests: emission per event; rejection of missing, empty, malformed, unsupported-schema, inconsistent, empty-selection, nonexistent-module and reduced-schedule selections; mandatory gating inputs; and coordinated multi-field mutations |
| `tests/portable/test_ci_workflows.py` | 16 offline contract tests over the committed workflow text, including the fail-closed prerequisite gate, the validated-scope gating and the pinned artifact actions |
| `tests/portable/test_ci_selection_manifest.py.license`, `tests/portable/test_ci_workflows.py.license` | REUSE sidecars for the two new test modules |
| `.gitignore` | ignore the locally written `ci-selection/` directory |
| `docs/evidence/…` | sanitized evidence summary and provider-neutral usage receipts |
| `docs/research/ci-performance-improvement-plan-20261129.md` | implementation-status note only |

No test was deleted, no assertion weakened, no timeout raised, no supported
interpreter or platform changed, and no ruleset or branch protection was touched.

## 3. Concurrency semantics

Both workflows now use one expression:

```yaml
concurrency:
  group: ${{ github.event_name == 'pull_request' && format('{0}-pr-{1}', github.workflow, github.event.pull_request.number) || format('{0}-run-{1}', github.workflow, github.run_id) }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}
```

Why the group key, not just the flag: GitHub keeps at most one *pending* run per
group and lets the newest pending run replace the older pending one.
`cancel-in-progress: false` protects a running job but does nothing for a queued
one. Only a group that is unique per run protects the queue.

Consequences:

- **Pull request.** The group is `Portable tests and packaging-pr-<number>`. A new
  push to the same PR cancels the earlier run, whether it is running or queued.
  Another PR has a different group and is unaffected; a `main` push has a different
  group again.
- **Push to `main`.** A unique group per run, no cancellation. Every merged
  revision keeps its own post-merge gate; two quick merges both report.
- **Nightly schedule.** A unique group per run, so a slow nightly run cannot be
  replaced by a later event.
- **Manual dispatch.** A unique group per run, so a dispatched qualification run is
  never displaced, including by another dispatch.
- **Reference browser qualification.** Previously every run used
  `reference-qualification-${{ github.ref }}` with `cancel-in-progress: true`.
  That workflow has no `push` trigger, so no `main` push ever started or cancelled
  a qualification. The case that mattered was two manual dispatches on the same
  ref: they shared one group, so a newer dispatch could cancel a running
  qualification and replace a queued one. It now uses the same event-aware group;
  routine pull-request qualification still cancels superseded runs of that PR, and
  each dispatch is keyed by its own run.

Offline verification of these semantics is textual and structural (the committed
group and flag are asserted line-for-line by
`tests/portable/test_ci_workflows.py`), because GitHub's queueing behaviour cannot
be reproduced locally. Section 10 lists what only a hosted run can confirm.

## 4. Selection manifest, schema version 1

`tools/ci_scope.py` classifies the diff, writes the manifest, and publishes
`portable`, `full` and `mode` as job outputs. The manifest is uploaded as the
`ci-selection-manifest` artifact and downloaded by each required context, which
then validates it before running anything; the manifest is also written to the job
summary.

The validating step republishes `portable` and `mode` from the manifest it just
accepted, and every substantive step in the job gates on that step rather than on
the classifier's raw output. The required context therefore runs exactly the scope
that was validated, and a disagreement between the two is a validation failure
rather than a silently different test run.

Shape at this revision (paths and module lists shortened):

```json
{
  "schema_version": 1,
  "generator": "tools/ci_scope.py",
  "generated_at_utc": "2026-12-01T00:00:00Z",
  "event": "pull_request",
  "source_revision": "<40 hex>",
  "concurrency_basis": "pull-request-number",
  "classification": {
    "category": "site-only | mixed | non-site | unknown | scheduled | manual | unclassified",
    "reason": "…", "changed_path_count": 1,
    "site_paths": ["website/src/base.njk"], "other_paths": []
  },
  "selection": {
    "portable_matrix": false, "full": false, "mode": "site-only-licensing",
    "discovery": null, "command": null, "modules": [], "omitted": ["tests/portable/test_alpha.py"]
  },
  "fallback": null,
  "checks": {"reuse_lint": true, "portable_matrix": false, "packaging_and_install": false,
             "static_analysis": false, "repository_audit": false},
  "qualification_scope": {
    "portable_matrix": false, "reuse_lint": true,
    "reference_site_preview": {"trigger_expected": true, "basis": "…"},
    "reference_browser_qualification": {"trigger_expected": true, "level": "routine", "basis": "…"},
    "scheduled_full_matrix": false, "manual_full_override": false
  },
  "required_contexts": ["ubuntu-latest / Python 3.13", "ubuntu-latest / Python 3.14",
                        "windows-latest / Python 3.13", "windows-latest / Python 3.14"],
  "changed_paths": ["website/src/base.njk"]
}
```

`selection.mode` is `full-portable-suite` or `site-only-licensing`; Phase 1a has no
third mode, and the validator rejects a manifest whose `full` flag disagrees with
its mode. `fallback` names the fail-closed path — `invalid-revision`,
`classifier-error`, `unsupported-event`, `empty-selection` — and is `null` for a
confident classification. Scheduled and manual runs are not fallbacks: they select
the whole suite by construction, and the classifier does not attempt a diff for
them.

> **Superseded shape.** CI-OPT-002b later bumped the schema to version 2 and added a
> `check_allocation` block recording which job owns which check and which shared
> results each required context depends on. The shape above is the version-1
> document this phase shipped; the current shape is in
> [the invariant-consolidation record](ci-invariant-consolidation-001-20261201.md)
> §6.4. A version-1 manifest now fails validation rather than being read under the
> new rules.

### 4.1 Fail-closed validation rules

`validate_manifest` returns a problem for each of:

- the manifest is missing, empty, not JSON, or its root is not an object;
- `schema_version` is not the supported version;
- `event` is not one this repository runs on, or is not this run's event;
- `source_revision` is not a 40-character revision, or is not this run's revision
  (a stale manifest from another run);
- `concurrency_basis` does not match the event;
- `classification.category` is unknown; `reason` is empty; `changed_path_count`
  disagrees with `changed_paths`; a path list repeats an entry;
- the site allowlist is applied to every classified path: `site_paths` may not name
  a non-site path and `other_paths` may not name a site path, so a manifest that
  moves a source file into both lists is refused;
- the site and other path lists do not partition `changed_paths`; a site-only
  classification names a non-site path, or a mixed/non-site classification names no
  non-site path;
- `event` and `classification.category` are not a legal pair — only `scheduled` for
  a schedule, only `manual` for a dispatch, and only a diff-derived category for a
  pull request or push;
- `fallback` is not a recognised reason, or is attached to a confident category;
- an unresolved classification (`unknown`, `unclassified`) does not record the
  fallback that produced it, or a fallback is attached to a resolved
  classification;
- `selection.mode` is unknown; `portable_matrix` is not a boolean; `full` disagrees
  with the mode;
- a full selection names no modules, omits modules, or does not match the modules
  discovered at this revision; a site-only selection names modules, or does not
  record the modules it omits;
- the inventory repeats an entry, or `modules` and `omitted` overlap;
- `selection.mode` disagrees with `selection.portable_matrix`, or the recorded
  `discovery`/`command` is not the one a full selection runs (or is present for a
  site-only selection);
- a named module does not exist at this revision;
- `portable_matrix` disagrees with the value the workflow gated on (an
  inconsistent selection);
- a classification that requires the full matrix skips it — including `unknown`
  and every fallback — or a site-only classification runs it;
- a `schedule` or `workflow_dispatch` run does not select the full matrix;
- `checks.reuse_lint` is not true, or the other check flags disagree with the scope;
- `qualification_scope` is absent, its flags disagree with the selection, or its
  scheduled/manual flags disagree with the event;
- `required_contexts` is not exactly the four required names.

A missing or unreadable manifest fails the job, so a required context cannot pass
without an auditable selection. An artifact download that finds nothing fails the
job (`if-no-files-found: error` on the upload side, a hard failure on the download
side).

The `validate` subcommand additionally *requires* its gating inputs. `EVENT_NAME`,
`EXPECTED_PORTABLE` and `GITHUB_SHA` must all be present and usable; an absent or
empty `EXPECTED_PORTABLE` is refused instead of being read as "no expectation",
because in hosted CI that means the classifier's output never reached the step.

The matrix job no longer inherits a skipped prerequisite. It declares
`if: ${{ always() }}` and fails its first step unless
`needs.changes.result == 'success'`, so a failed, cancelled or skipped `changes`
job yields four failing required contexts instead of four jobs that never ran.

## 5. Site-only licensing correction

Before this change, `tools/ci_scope.py` classified a site-only diff, every portable
step was gated off — including the REUSE lint — and one step printed *"Site-only
changes; required portable matrix status completed; full tests covered by reference
preview."* `reference-preview.yml` runs the source-map check, the classifier's own
tests, the publication audit, `npm test`, the build, the generated-link audit and
the theme check. It does not run the portable suite and does not run REUSE, so the
message was wrong and no required context checked licence declarations for such a
diff.

Now:

- the REUSE lint and its tool installation run unconditionally in all four required
  contexts, so a site-only diff that breaks a licence declaration fails a required
  check;
- checkout and Python setup are unconditional for the same reason (the manifest
  must still be validated, and REUSE must still run);
- the skip message states what actually happens: licence declarations and manifest
  validation run in that context; the portable suite, packaging, installation,
  static analysis, repository audit and MCP steps do not; and the reference preview
  workflow's checks are named without implying it runs the portable suite or REUSE.

The `tests/portable/test_ci_workflows.py` contract tests assert both that the lint
step has no `if:` and that the message does not claim preview coverage.

## 6. Nightly full qualification and manual override

- `schedule: cron: '17 6 * * *'` runs the full matrix once a day on the default
  branch. The manifest records `scheduled_full_matrix: true` and the validator
  rejects any scheduled manifest that selects less than the whole suite.
- `workflow_dispatch` exposes a boolean input `full` (default `true`). A dispatch
  run always selects the full matrix because it has no diff base; an input of
  `false` cannot reduce coverage, and the manifest records that reasoning in
  `classification.reason` rather than silently honouring it. The validator enforces
  the same rule.

Neither adds a job name; the four required contexts remain the only names the matrix
produces.

## 7. Required-check configuration, re-read

Read from the repository API on 2026-12-01 (read-only; nothing was changed):

| Field | Value |
| --- | --- |
| Ruleset | `Protect main — tested pull requests`, id `26284411` |
| Enforcement | `active` |
| Required contexts | `ubuntu-latest / Python 3.13`, `windows-latest / Python 3.13`, `ubuntu-latest / Python 3.14`, `windows-latest / Python 3.14` |
| Classic branch protection | absent (`404 Branch not protected`) |

The four contexts are exactly the names the matrix job still produces
(`name: ${{ matrix.os }} / Python ${{ matrix.python }}` over
`os: [ubuntu-latest, windows-latest]` and `python: ['3.13', '3.14']`), and the same
four strings are embedded in the manifest and asserted by tests. No job was renamed,
added to, or removed from the required set, and nothing about the ruleset was
modified.

## 8. Verification performed

All checks ran locally and offline. No pull request was created for measurement, no
push to `main` was manufactured, and no hosted workflow was dispatched.

| Check | Result |
| --- | --- |
| `python -m unittest tests.portable.test_ci_scope` | 6 tests, OK |
| `python -m unittest tests.portable.test_ci_selection_manifest` | 47 tests, OK |
| `python -m unittest tests.portable.test_ci_workflows` | 16 tests, OK |
| `python -m ruff check src tests/portable tools` | all checks passed |
| `python tools/audit_repository.py` | passed |
| `python -m reuse lint` | compliant, 2489 / 2489 files |
| Workflow YAML structure (js-yaml, read-only, from a sibling worktree's `node_modules`; not a project dependency) | `ci.yml`, `reference-qualification.yml` and `reference-preview.yml` parse; the parsed `concurrency`, matrix, trigger, output and REUSE-step objects are the intended ones |
| CLI site-only classification in a scratch repository | `portable matrix required: False`, `selection: site-only-licensing`, 2 modules omitted |
| CLI site-only validation | exit 0 with the gated value `false`; exit 1 with the gated value `true` |
| CLI missing manifest | exit 1, `selection manifest is missing` |
| CLI empty manifest | exit 1, `selection manifest is empty` |
| CLI malformed manifest | exit 1, `selection manifest is not valid JSON` |
| CLI hosted gating input absent | exit 1, `EXPECTED_PORTABLE is missing or empty` |
| CLI hosted gating input empty | exit 1, `EXPECTED_PORTABLE is missing or empty` |
| CLI hosted gating input whitespace-only or non-boolean | exit 1, `unusable expected portable selection` |
| CLI `EVENT_NAME` or `GITHUB_SHA` absent | exit 1, `EXPECTED_EVENT`/`EXPECTED_REVISION` missing |
| CLI validation of a site-only manifest with agreeing inputs | exit 0; `portable=false` and `mode=site-only-licensing` written to `GITHUB_OUTPUT` |
| CLI scheduled run | `full-portable-suite`, `full: true`, category `scheduled`, validates |
| CLI manual dispatch with `full=false` | `full-portable-suite`, `full: true`, reason records that the override cannot reduce coverage |
| REUSE with a site-image sidecar removed | `reuse lint` exit 1, `MISSING COPYRIGHT AND LICENSING INFORMATION` naming `website\src\assets\reference\collection-01\ui.desktop.launcher.png`; restored, exit 0 |

The repository holds 157 portable test modules at this revision (155 before the two
new test modules), so a full selection names 157 modules and a site-only selection
records all 157 as omitted.

Unit coverage of the validator includes the valid case for every event, and each
rejection above with its exact message, so a later edit that loosens a rule fails a
test rather than a review.

## 9. Non-goals preserved

- Routine selection is unchanged. No documentation-aware tiers, no Supervisor
  isolation, no sharding, no Python-version tiering, no invariant-check
  consolidation, no caching.
- No assertion, timeout, supported interpreter, supported platform or publication
  behaviour changed. `reference-preview.yml` and `reference-publish.yml` are
  untouched.
- No ruleset or branch-protection change; the four required names are identical
  before and after.
- Theoretical cost: a site-only diff now pays checkout, Python setup, a manifest
  download and a REUSE install and lint on four legs instead of skipping outright.
  That is the price of reporting licensing through a required context; no timing
  claim is made for it, and it was not measured.

## 10. Event-level qualification that must await independent integration review

The following are properties of GitHub Actions, not of local code, and were
deliberately **not** exercised by creating disposable pull requests or extra
`main` pushes:

1. **Superseded pull-request cancellation.** Two pushes to one PR: the earlier run
   reports `cancelled`, the later one completes; a second PR is unaffected.
2. **Non-displacement of non-PR runs.** Two quick pushes to `main`: neither run is
   cancelled and neither is replaced while pending. One confirmation that a queued
   non-PR run with a distinct group still executes is sufficient.
3. **Manual dispatch isolation.** Two dispatches of `ci.yml`: both report, and the
   second does not replace a queued first.
4. **Routine qualification cancellation.** Two pushes to one PR: the earlier
   `reference-qualification` run reports `cancelled`.
5. **Cross-job artifact plumbing.** The `ci-selection-manifest` artifact is uploaded
   by `changes` and downloaded by each matrix leg under the workflow's restricted
   `permissions: contents: read`. The design relies on the job's own runtime
   artifact service, not on an extra token scope; the first hosted run is the
   confirmation.
6. **Nightly firing.** The `cron: '17 6 * * *'` entry produces one scheduled run per
   day on the default branch, selecting the full matrix, visibly.
7. **Failure propagation.** A required context really fails when the manifest is
   absent or inconsistent on a hosted run, and a site-only diff with a removed
   licence sidecar really fails a required context there.

8. **Fail-closed prerequisite.** A `changes` job that fails, is cancelled or is
   skipped produces four *failing* required contexts rather than four jobs that
   never ran. The workflow structure that should cause this is asserted offline;
   the reported context states are not.
9. **Mandatory gating inputs.** A hosted run whose `needs.changes.outputs.portable`
   is empty fails validation rather than being read as an unspecified expectation.

None of these can be established in this environment, and none should be reported
as observed until a hosted run shows it. Section 8 covers everything that could be
checked offline.

## 11. Limitations

- Hosted behaviour is unverified by construction: no disposable public PR, no
  artificial `main` push and no hosted dispatch.
- The workflow contract tests read the YAML as text. They are precise about the
  strings that matter (group, flag, matrix, job name, triggers, REUSE gating) but
  they are not a YAML parser, and the project has no YAML dependency by design.
  Structure was additionally checked once with an external parser as recorded in
  §8; that check is not part of the test suite.
- The manifest's `qualification_scope` predicts the two reference workflows'
  path-filter triggers from the changed-path set. It is a prediction recorded for
  audit, not a measurement of what those workflows did.
- The site-only demonstration used a scratch repository because no commit in this
  repository's recent history has an entirely site-only diff; the classifier's real
  selection for this branch is the full matrix, as the baseline also observed.
- Timings: no before/after timing is claimed for this phase. Its measured effect in
  the baseline is cancelled superseded PR runs and a closed licensing gap, neither
  of which is a duration this campaign can observe offline.

## 12. Independent-review corrections

Requested at head `14d24f5007d4ae74f1b866f54cc5b44fed97397b`. The six outstanding
advisory review threads were adjudicated, together with the further correctness
gaps reported alongside them.

| Finding | Disposition |
| --- | --- |
| Artifact actions used mutable `@v4` tags | Fixed: `upload-artifact` pinned to `ea165f8d65b6e75b540449e92b4886f43607fa02` (`v4.6.2`) and `download-artifact` to `d3f86a106a0bac45b974a628896c90dbdf5c8093` (`v4.3.0`), version comments retained; asserted by `test_ci_workflows` |
| Completion receipt counted seven CLI demonstrations against eight recorded | Fixed: the count is eight and the ledger entry matches. A counting correction to the same command set, not a new measurement |
| The two new test modules had no REUSE sidecar | Fixed: `test_ci_selection_manifest.py.license` and `test_ci_workflows.py.license`, declarations matching the inline SPDX headers |
| §3 described a `main` push cancelling a reference qualification run, but that workflow has no `push` trigger | Fixed: the example is two manual dispatches sharing the old `github.ref` group |
| Classified paths were checked only against each other, not against the site allowlist | Fixed in the validator, with the coordinated mutation the reviewer named as a regression test |
| An `unknown` classification, or any fallback, could select reduced coverage | Fixed: unresolved classifications and every fallback require the full matrix |
| The required jobs could be skipped, and a skipped context is not a failing one | Fixed: `if: ${{ always() }}` plus an explicit failing step unless `needs.changes.result == 'success'` |
| An absent or empty `EXPECTED_PORTABLE` read as "unspecified" | Fixed: `validate` requires all three gating inputs and refuses empty or unusable values |
| Event, category, fallback, mode and full-matrix status were unrelated to each other | Fixed: a legal-pairs table, unresolved⇔fallback equivalence, mode⇔`portable_matrix`, and recorded command⇔executed command |
| Duplicate or overlapping inventory entries were hidden by set comparison | Fixed: duplicates and `modules`/`omitted` overlap are rejected, and `changed_path_count` must match |
| The job gated on the classifier's raw output rather than on what was validated | Fixed: the validate step republishes `portable` and `mode`, and all fourteen substantive steps gate on it |
| Regression tests mutated only isolated fields | Fixed: twelve coordinated multi-field cases, including a fully self-consistent site-only manifest that only the allowlist can reject |

Preserved: the four literal required check names, routine routing, site-only
licensing enforcement, the nightly full matrix and the manual override. No later
optimisation phase was implemented.

### 12.1 Locally verified here, versus hosted qualification

Verified locally: the validator rules and their messages, the CLI's mandatory
gating inputs and republished outputs, the parsed workflow structure (`if`,
prerequisite gate, fourteen validated gates, pinned commits, unconditional REUSE,
unchanged matrix and context names), the 69 focused tests, Ruff, the repository
audit and REUSE.

Not verified, and not claimed: that a hosted run with a failed or skipped `changes`
prerequisite reports four failing contexts, that a hosted empty gating output fails
validation, and the remainder of §10. Those stay with the integration reviewer.
