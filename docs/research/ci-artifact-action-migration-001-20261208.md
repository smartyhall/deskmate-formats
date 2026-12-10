# Reviewed artifact-action migration (CI maintenance 001)

**Status:** review branch. The migration is implemented and verified locally
against the workflow sources; hosted artifact production and consumption are
not yet observed. No hosted run was dispatched, nothing was self-merged and no
push to `main` was manufactured.

**Campaign:** `ci-artifact-action-migration-001` (Freebuff)
**Branch:** `freebuff/ci-artifact-action-migration-001`
**Base:** `origin/main` `552e9dc6afb0e43e36ae6652a4e41d35a34684ae`
**Assignment:** 2026-12-08. Supersedes Dependabot pull request #278 once
independently reviewed and merged.

## 1. Why this migration exists

Pull request #278 proposed moving `actions/upload-artifact` from the reviewed
`v4.6.2` commit (`ea165f8d65b6e75b540449e92b4886f43607fa02`) to the `v7.0.2`
commit (`cf430e030ddbb5b0abf93d22962f4752f3646cd9`). Its four required portable
contexts failed, because `tests/portable/test_ci_workflows.py` deliberately
asserts the reviewed commit for both artifact actions. The failure is the
contract working: the workflow named one commit, the pin test named another.

A dependency bump alone cannot resolve that. The reviewed identity has to be
re-established from the action repositories, the consequences of the major
version change have to be reviewed, and the two artifact actions have to move
together or the review has to say why not. That is what this campaign records.

## 2. Reviewed identities

Each identity below was read from the action repository itself through the
GitHub API on 2026-12-08: the tag list, the release for that tag, the
`action.yml` at the commit, and `package.json` at the commit.

| Action | Commit | Release | Published | `package.json` | `@actions/artifact` |
| --- | --- | --- | --- | --- | --- |
| `actions/upload-artifact` | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` | `v7.0.2` | 2026-10-07 | `7.0.2` | `^6.3.1` |
| `actions/download-artifact` | `9000827ccba6bdab643e8b6fd33ac0654aef8333` | `v8.0.2` | 2026-10-07 | `8.0.2` | `^6.3.1` |
| `actions/upload-pages-artifact` | `fc324d3547104276b827a68afc52ff2a11cc49c9` | `v5.0.0` | unchanged | — | — |

The two migrated commits are the commits the named release tags point at, and
the tag list shows no separate `v7.0.2`/`v8.0.2`-bearing commit. The `v7` and
`v8` moving tags resolve to the same commits as `v7.0.2` and `v8.0.2` today;
that is one reason a moving tag is not an identity to review.

`actions/upload-pages-artifact` was already pinned to a full commit before this
campaign. It is now part of the reviewed table so that the pin test covers every
artifact action in the repository instead of only the two that moved.

## 3. Compatibility review

### 3.1 Runtime and runner requirement

`upload-artifact` v5 first supported Node 24, v6 made Node 24 the default, and
v7 keeps `runs.using: node24` (confirmed in `action.yml` at the pinned commit).
`download-artifact` v8 is also `node24`. Node 24 requires Actions Runner
2.327.1 or newer. All jobs in this repository run on GitHub-hosted
`ubuntu-latest`, `windows-latest` or `macos-latest` runners, which satisfy that
requirement; no self-hosted runner is in use, so no runner upgrade is part of
this change.

### 3.2 Inputs the repository actually uses

The repository passes only `name`, `path`, `if-no-files-found` and
`retention-days` to `upload-artifact`, and `name` and `path` to
`download-artifact`. All of those input names exist with the same meaning in
the pinned releases. `if-no-files-found` still defaults to `warn`, so the
reference-qualification uploads that run under `if: always()` behave as before.
`retention-days` is unchanged. No job uses `compression-level`, `overwrite`,
`include-hidden-files`, `merge-multiple`, `pattern`, `run-id`, `repository` or
`github-token`, so the migration does not have to reason about them.

New in v7 is the `archive` input, which defaults to `true`; every upload here
keeps that default, so artifacts stay zipped directories with their existing
names. New in v8 is `skip-decompress`, which defaults to `false`.

### 3.3 Artifact format and cross-version pairing

The artifact service introduced with the v4 action family is still the backend
in both releases, and both pinned actions depend on `@actions/artifact`
`^6.3.1`. An artifact uploaded by `upload-artifact` v7 is readable by
`download-artifact` v8. The migration still moves both together, because that
is the only pairing whose compatibility is stated by the releases themselves,
and because a stable pairing removes one variable from the first hosted run.

### 3.4 Behaviour changes that matter here

- **Download no longer unzips blindly.** It checks the `Content-Type` header and
  unzips only zipped content. The selection manifest is uploaded as a directory
  archive, so it is still unzipped into `ci-selection/`.
- **Digest mismatch now fails the run.** v8 defaults `digest-mismatch` to
  `error`; v4 only warned. This is a tightening, and the workflow keeps the
  default. A test asserts that no workflow weakens it.
- **ESM.** Both actions were converted to ESM modules. That is internal to the
  actions and does not change an input, an output or a checkout in this
  repository.
- **v7.0.2 and v8.0.2 content.** The release notes describe improved download
  retries on HTTP 429 and the `@actions/artifact` 6.3.1 update. No input,
  output or artifact-format change is claimed.

No compatibility requirement in this repository needs a change to an artifact
name, a path, a retention period, a missing-file policy or a publication
boundary. None was made.

## 4. Inventory

Eight artifact-action references exist in five workflows. Six are
`upload-artifact` and one is `download-artifact`; the eighth is the Pages upload.

| Workflow | Step | Action | Artifact | Retention | Missing files |
| --- | --- | --- | --- | --- | --- |
| `ci.yml` | Upload the selection manifest | upload | `ci-selection-manifest` | 14 | `error` |
| `ci.yml` | Download the selection manifest | download | `ci-selection-manifest` | — | — |
| `reference-preview.yml` | Upload preview without public deployment | upload | `deskmate-reference-preview` | 7 | `error` |
| `reference-publish.yml` | Upload static site | upload-pages | Pages artifact | — | — |
| `reference-qualification.yml` | Upload qualification artifacts (routine) | upload | `qualification-routine` | 14 | default |
| `reference-qualification.yml` | Upload qualification artifacts (comprehensive) | upload | `qualification-${{ matrix.os }}` | 14 | default |
| `reference-qualification.yml` | Upload qualification artifacts (focused) | upload | `qualification-focused` | 14 | default |
| `reference-review-capture.yml` | Upload review captures | upload | `reference-review-captures` | 14 | `error` |

Before this campaign, one `upload-artifact` reference in `ci.yml` and one
`download-artifact` reference in `ci.yml` carried full commits, while four
side-workflow `upload-artifact` references still carried the mutable `@v4` tag.
Leaving those mutable would have kept a reviewed-looking contract around
unreviewed call sites. All six now carry the reviewed commit and its release
comment.

## 5. Implementation

- `.github/workflows/ci.yml`: `upload-artifact` → `cf430e0…` (`v7.0.2`),
  `download-artifact` → `9000827…` (`v8.0.2`), both with the release comment.
- `.github/workflows/reference-preview.yml`,
  `.github/workflows/reference-qualification.yml` (three steps) and
  `.github/workflows/reference-review-capture.yml`: `upload-artifact` moved from
  the mutable `@v4` tag to the same reviewed commit and comment.
- `tests/portable/test_ci_workflows.py`: the reviewed table now holds all three
  artifact actions; the pin test scans every workflow file rather than `ci.yml`
  alone; three tests were added for the mutable-tag check, the artifact
  contract (names, paths, retention and missing-file behaviour, in step order)
  and the digest-check default. The four required contexts, the concurrency expression, the
  prerequisite gate, the validated-selection gating and the full scheduled run
  are untouched.

The CI selection-manifest round trip is unchanged: `ci-selection-manifest` is
still uploaded from `ci-selection/selection-manifest.json` with
`if-no-files-found: error` and still downloaded into `ci-selection`, and
`python tools/ci_scope.py validate` still runs before any substantive step.

## 6. Verification performed

- `python -m unittest discover -s tests/portable -p "test_ci*.py"`: 72 tests,
  OK, including the new pin and artifact-contract tests.
- All five workflow files parse as YAML with the parsed job names unchanged.
- `python -m ruff check src tests/portable tools`: passed.
- `python tools/audit_repository.py`: exit 0.
- `python -m reuse lint`: compliant; counts in the evidence summary.

Not performed: any hosted workflow run, any artifact upload or download on
GitHub infrastructure, and any emulator or lab work. Only one local interpreter
(CPython 3.13 on Windows) was available.

## 7. Hosted qualification still required

The migration changes an action identity, not the workflow logic, so the
cheapest sufficient hosted evidence is the pull request itself.

1. **Required contexts (automatic).** The four portable jobs must start, upload
   nothing, download `ci-selection-manifest`, pass `ci_scope.py validate`, and
   run the selected or full inventory. This exercises the upload → download →
   validate round trip on both operating systems and both interpreters, and it
   is the check that #278 failed.
2. **Reference preview (automatic on this diff).** `deskmate-reference-preview`
   must be produced from `website/_site/`; a missing or empty site must still
   fail the step through `if-no-files-found: error`.
3. **Routine browser qualification (manual, not dispatched).** The
   `qualification-routine` artifact needs one `workflow_dispatch` run to confirm
   the `if: always()` upload path. This campaign did not dispatch it and does not
   authorize a dispatch.
4. **Review captures (manual, not dispatched).** `reference-review-captures`
   has the same `if: always()`-free shape but also a missing-file policy; one
   dispatch confirms it.
5. **Artifact inspection.** Download the manifest, preview and qualification
   artifacts once from the run summary and confirm the archive extracts to the
   expected top level: `selection-manifest.json` directly under `ci-selection/`,
   the built site directly under the preview artifact, and one results directory
   per qualification artifact.

Until steps 1–5 are observed, the compatibility claims in §3 are release-note
and `action.yml` findings, not behaviour witnessed on GitHub infrastructure.

## 8. Interaction with CI-OPT-003 (pull request #282)

Both campaigns touch two files: `.github/workflows/ci.yml` and
`tests/portable/test_ci_workflows.py`.

- `ci.yml`: #282 adds comments and steps around the selection mode and changes
  `if:` gates on the portable steps. It does not touch either `uses:` line. A
  merge in either order should apply cleanly; if a conflict appears, keep this
  campaign's two `uses:` lines and #282's step changes.
- `test_ci_workflows.py`: #282 inserts a new test class immediately before
  `ActionPinningTests` and does not edit the reviewed action table or the pin
  test. This campaign edits only the reviewed table and `ActionPinningTests`.
  The conflict surface is the adjacency of the two regions, not overlapping
  content.

No part of #282's selective-testing work, classifier, inventory or runner is
changed here, and no part of this migration changes the selection manifest
schema, its validation or its execution.

## 9. Limitations

- Hosted artifact production and consumption are unobserved (§7).
- The `upload-pages-artifact` and `deploy-pages` identities were reviewed but
  not moved: Pages deployment is already pinned, and a Pages-action migration is
  a separate decision with its own deployment risk.
- `actions/configure-pages@v5`, `actions/checkout@v4` and `actions/setup-node@v7`
  remain mutable tags in some workflows. They are not artifact actions and are
  outside this campaign's scope; changing them here would widen the review
  beyond the dependency that failed.
- Dependabot pull request #278 is left open. Its final disposition belongs to
  the integration reviewer after this migration merges.
