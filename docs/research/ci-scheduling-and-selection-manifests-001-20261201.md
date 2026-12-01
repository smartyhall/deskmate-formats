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
| Manifest validation is fail-closed | every required context runs `python tools/ci_scope.py validate` before any test |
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
| `tests/portable/test_ci_selection_manifest.py` | 28 tests: emission per event, and rejection of missing, empty, malformed, unsupported-schema, inconsistent, empty-selection, nonexistent-module and reduced-schedule selections |
| `tests/portable/test_ci_workflows.py` | 9 offline contract tests over the committed workflow text |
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
- **Reference browser qualification.** Previously
  `reference-qualification-${{ github.ref }}` with `cancel-in-progress: true` for
  every event, which let a newer `main` push cancel a running qualification and
  replace a queued one. It now uses the same event-aware group; routine
  pull-request qualification still cancels superseded runs of that PR.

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

### 4.1 Fail-closed validation rules

`validate_manifest` returns a problem for each of:

- the manifest is missing, empty, not JSON, or its root is not an object;
- `schema_version` is not the supported version;
- `event` is not one this repository runs on, or is not this run's event;
- `source_revision` is not a 40-character revision, or is not this run's revision
  (a stale manifest from another run);
- `concurrency_basis` does not match the event;
- `classification.category` is unknown; `reason` is empty; the site and other path
  lists do not partition `changed_paths`; a site-only classification names a
  non-site path, or a mixed/non-site classification names no non-site path;
- `fallback` is not a recognised reason, or is attached to a confident category;
- `selection.mode` is unknown; `portable_matrix` is not a boolean; `full` disagrees
  with the mode;
- a full selection names no modules, omits modules, or does not match the modules
  discovered at this revision; a site-only selection names modules, or does not
  record the modules it omits;
- a named module does not exist at this revision;
- `portable_matrix` disagrees with the value the workflow gated on (an
  inconsistent selection);
- a classification that requires the full matrix skips it, or a site-only
  classification runs it;
- a `schedule` or `workflow_dispatch` run does not select the full matrix;
- `checks.reuse_lint` is not true, or the other check flags disagree with the scope;
- `qualification_scope` is absent, its flags disagree with the selection, or its
  scheduled/manual flags disagree with the event;
- `required_contexts` is not exactly the four required names.

A missing or unreadable manifest fails the job, so a required context cannot pass
without an auditable selection. An artifact download that finds nothing fails the
job (`if-no-files-found: error` on the upload side, a hard failure on the download
side).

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
| `python -m unittest tests.portable.test_ci_selection_manifest` | 28 tests, OK |
| `python -m unittest tests.portable.test_ci_workflows` | 9 tests, OK |
| `python -m ruff check tools tests/portable` | all checks passed |
| Workflow YAML structure (js-yaml, read-only, from a sibling worktree's `node_modules`; not a project dependency) | `ci.yml`, `reference-qualification.yml` and `reference-preview.yml` parse; the parsed `concurrency`, matrix, trigger, output and REUSE-step objects are the intended ones |
| CLI site-only classification in a scratch repository | `portable matrix required: False`, `selection: site-only-licensing`, 2 modules omitted |
| CLI site-only validation | exit 0 with the gated value `false`; exit 1 with the gated value `true` |
| CLI missing manifest | exit 1, `selection manifest is missing` |
| CLI empty manifest | exit 1, `selection manifest is empty` |
| CLI malformed manifest | exit 1, `selection manifest is not valid JSON` |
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
