# Hosted qualification procedure for a reduced selection

Local Linux producer qualification uses Alpenpod; see
[Alpenpod producer qualification](alpenpod-producer-qualification.md). Complete
producer qualification requires the `deskmate-formats` profile receipt with a
validated repository identity, exact candidate revision and expected profile.
This document covers hosted reduction qualification and does not replace
required hosted checks.

A reduced selection narrows a *required* context, so it may not be activated just
because the classifier can compute it. This procedure is how one category earns
the right to run less. Until it has passed, that category runs the whole portable
suite.

Activation is a reviewed code change, not a side effect of classifying a diff.
`tools/ci_scope.py` holds the record:

```python
HOSTED_QUALIFIED = {
    "documentation-prose": {...},
    "documentation-article": {...},
    "documentation-metadata": {...},
    "format-isolated:calendar": {...},
    "format-isolated:addressbook": {...},
    "format-isolated:telecom": {...},
    "format-isolated:draw": {...},
    "format-isolated:filer": {...},
    "format-isolated:worksheet": {...},
    "format-isolated:text": {...},
    "format-isolated:corkboard": {...},
    "format-isolated:print-companion": {...},
}
```

`derive_selection` narrows a category only when it has an entry there. Every
other reduced category still computes its closure, runs the whole suite, and
records the closure it withheld in `selection.qualification.candidate`. The
manifest validator refuses a `selected-portable-modules` mode whose
qualification status is not `hosted-qualified`, so a manifest cannot claim a
reduction that no hosted run has exercised.

A pull request that changes CI infrastructure classifies as `non-site` and runs
the whole suite. A green run of it says nothing about the reduced path.

## 1. Use a disposable stacked pull request

Reduction is qualified by the ordinary pull-request workflow of a real change,
not by a dispatched job:

1. Branch from the campaign head.
2. Make one genuine change confined to the category — a real documentation edit
   for `documentation-prose`, or a real edit to one qualified format group's own
   modules for `format-isolated`.
3. Open the pull request against the campaign branch (not `main`) and mark it a
   draft. Its diff is then exactly the qualification change; the workflow
   definition comes from the campaign head.
4. Never merge it. It is evidence, not a deliverable.

The categories and groups are named in `tools/ci_test_dependencies.py`
(`ISOLATED_GROUPS`) and in `tools/ci_scope.py`. As of 2026-12-15 the qualified
set is `documentation-prose`, `documentation-article`, `documentation-metadata`
and all nine format groups (`calendar`, `addressbook`, `telecom`, `draw`,
`filer`, `worksheet`, `text`, `corkboard` and `print-companion`). `draw` passed
on 2026-12-13, was withdrawn when the merged head broke its closure, and was
requalified by CI-OPT-005 after the import-origin defect behind that failure was
corrected; its withdrawn record is kept in `WITHDRAWN_QUALIFICATIONS` as history.
CI-OPT-006 qualified the article tier, the bounded inert metadata tier and the
other eight format groups, and revalidated the existing prose and Draw records.
See [the CI-OPT-006 evidence](../evidence/ci-opt-006-expanded-selective-qualification-20261215.json),
[the CI-OPT-005 evidence](../evidence/ci-opt-005-draw-requalification-20261214.json)
and [the earlier runs](../evidence/ci-opt-003-hosted-qualification-20261213.json).

**Qualifying a category that has no record yet.** The gate narrows only a
category that already carries a record, so the record must exist in the pull
request's base before the run that qualifies it can execute anything narrower
than the whole suite. How that first record is obtained depends on what the
category has already done, and the two cases must not be confused.

*Case 1 — the category has an earlier run to cite.* It was qualified before and
withdrawn, or an earlier pull request ran its closure. Add the record on the
campaign branch citing that run, open the qualification pull request, and replace
the citation with the run that requalified the group before handoff. That is what
CI-OPT-005 did for `draw`, citing the withdrawn run 49053528731 while the
disposable pull request requalified the group. Say plainly in the report which
value was intermediate; the delivered record cites the run it earned.

*Case 2 — the category has no earlier run and no withdrawn record.* No run has
ever executed that category's closure hosted, so no record can truthfully cite
one. Do not invent a citation, and do not describe the first run as a
qualification. Use the bootstrap sequence instead, on a draft pull request only:

1. Open the disposable stacked pull request as a draft, with the one genuine
   change confined to the category. Its first run classifies the diff, runs the
   whole inventory, and records the closure it withheld in
   `selection.qualification.candidate`. That run proves the classification and
   the candidate closure; it does not prove the reduction.
2. Add a **provisional** record to the campaign branch whose only claim is that
   run: set `"provisional": true`, name the draft pull request, the head that
   carries it, `qualified_at` as the date of that run, and its URL as
   `workflow_run`. Add `"provisional_basis"` with one sentence saying the
   citation is the full-suite run that derived the closure, not a reduced run.
3. Push the draft pull request again. The record is now in its base, so this run
   executes `selected-portable-modules` and becomes the run that qualifies.
4. Replace the provisional record with the earned one that cites that run, and
   remove both provisional fields. A provisional record is not a qualification
   and must never be merged: `main` carries only records whose cited run
   executed the reduced mode. If case 2 is interrupted before step 4, withdraw
   the provisional record instead of leaving it in place.
5. Name the bootstrap in the report and in the evidence document, and say which
   run was provisional.

The prohibition is on the claim, not on the sequence: a provisional record states
what the full-suite run did, a delivered record states what the reduced run did,
and neither may be described as the other. CI-OPT-006 exercised this bootstrap
sequence for ten categories and found that a reduced scope needs Pillow for
`test_test_isolation`'s origin probe; the workflow now installs Pillow with the
other optional test tools for every portable scope. See the
[CI-OPT-006 report](../research/ci-opt-006-expanded-selective-qualification-20261215.md).

Passing the procedure is necessary but not sufficient. The reduction must also be
safe at the head that carries it. Re-qualify a category when `main` is integrated
and the group's own tests change, and withdraw the record if its selected scope
stops passing. When a merged change alters only some qualified closures,
revalidate only the affected categories hosted and record the closure delta in
the evidence. CI-OPT-006 revalidated three documentation categories after PR #308
added a new archival research test reader; the nine format closures were
unchanged and were not rerun.

## 2. Inspect the classifier job

In the `changes` job, confirm:

- `Changed paths`, `category` and `portable selection` in the log;
- the summary section `### CI selection manifest`: category, tier, rule,
  executed count, omitted count, mandatory checks, and the hosted qualification
  status;
- the uploaded artifact `ci-selection-manifest`, which contains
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
module that does not exist at the revision, a gating output that was never
produced, or a selected mode without a hosted qualification record must fail
here, before tests run.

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

Write `docs/evidence/ci-opt-003-hosted-qualification-<date>.json` with, per
category:

- the workflow and the head revision;
- the classifier category, rule and mode;
- the selected and omitted module inventory;
- the `Ran N tests` figure from each of the four contexts;
- all four matrix conclusions and every mandatory step's conclusion;
- the categories and groups that remain unqualified.

Then add the `HOSTED_QUALIFIED` entry in `tools/ci_scope.py` with
`qualified_at`, `category`, `group`, `rule`, `qualification_pull_request`,
`head`, `workflow_run` and `evidence`. The record is what activates the
reduction, so it is reviewed like any other behavioural change.

A local harness run (`tools/qualify_selected_execution.py`) covers the selected
execution path on one host and one interpreter. It is not a substitute for this
procedure and cannot activate a category.
