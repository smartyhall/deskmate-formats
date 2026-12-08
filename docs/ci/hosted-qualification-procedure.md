# Hosted qualification procedure for a reduced selection

The pull request that introduces selective routing changes CI infrastructure, so
its own run executes the full suite. A green full run therefore says nothing
about the reduced path. This procedure is what an operator or reviewer follows to
qualify reduced execution on a hosted run, for each of the four required contexts
(`ubuntu-latest / Python 3.13`, `ubuntu-latest / Python 3.14`,
`windows-latest / Python 3.13`, `windows-latest / Python 3.14`).

Reduced routing stays unqualified until this procedure has been executed on a
real pull request whose diff classifies as `documentation-prose`,
`documentation-article` or `format-isolated`. Do not dispatch jobs only to obtain
a green result; the run must be the ordinary pull-request run of a real change.

## 1. Produce a reduced classification

A change confined to one qualified format group or to documentation Markdown is
enough. `calendar`, `draw`, `telecom`, `corkboard`, `text`, `addressbook`,
`worksheet`, `filer` and `print-companion` are the qualified groups; the exact
sources are in `tools/ci_test_dependencies.py`.

## 2. Inspect the classifier job

In the `changes` job, confirm:

- `Changed paths`, `category` and `portable selection` in the log;
- the summary section `### CI selection manifest`: category, tier, rule,
  executed count, omitted count, mandatory checks;
- the uploaded artifact `selection-manifest` containing
  `ci-selection/selection-manifest.json`.

A `mode` of `selected-portable-modules` is the only mode this procedure
qualifies. `full-portable-suite` and `site-only-licensing` have their own paths.

## 3. Confirm the required contexts validated the manifest

Each of the four jobs runs `python tools/ci_scope.py validate` before any
substantive step. Confirm the log line:

```
Selection manifest valid: selected-portable-modules (<rule>); N selected module(s), M omitted module(s).
```

A missing manifest, a manifest that disagrees with its own changed paths, a
module that does not exist at the revision, or a gating output that was never
produced must fail here, before tests run.

## 4. Confirm the selected scope actually executed

Confirm the step `Portable tests (validated selected scope)` ran (not the
`full inventory` step, which is gated off for this mode) and that its log lists:

- `Selected scope: N of N+M portable modules (rule ..., category ...)`;
- every `selected:` path and every `omitted:` path;
- a `Ran N tests` line with `OK`.

The number of `selected:` lines must equal `N` in the manifest, and the number of
`omitted:` lines must equal `M`. A `ModuleNotFoundError` here is a hard failure:
it is the import defect fixed on 2026-12-08 and must not be worked around.

## 5. Confirm the mandatory checks still ran

For a reduced selection, all of these must be present and green in every one of
the four contexts: REUSE lint, build wheel and source archive, install the built
wheel, import and CLI check, repository audit, static analysis (`ruff`), and the
deployment-script portability tests. The observer and MCP suites run when the
validated selection names them; they are not part of the reduction.

## 6. Confirm failed-prerequisite behaviour

On a run where the `changes` job fails (for example an invalid revision), each
required context must fail rather than report an empty success. The four context
names must still be the job names; a skipped job is not a passing required check.

## 7. Record the result

Record, in the pull request:

- the run URL and the head revision;
- the category, mode, rule and selected/omitted counts from the manifest;
- the four job names with their conclusions;
- the `Ran N tests` figure from each context;
- anything that could not be exercised (for example an observer-only module that
  the selection does not name).

Only then may reduced routing be described as qualified for that category. The
local harness (`tools/qualify_selected_execution.py`) covers the selected
execution path on one host and one interpreter; it is not a substitute for this
procedure.
