# CI selection tiers: operator and producing-agent guide

This is the working reference for what a pull request's portable CI will run, how
to read the job summary, and when to force the whole suite. The design rationale and
qualification evidence are in the
[CI-OPT-003 report](../research/ci-opt-003-selective-testing-20261207.md).

## The four required contexts never change

Every pull request must report:

```
ubuntu-latest / Python 3.13     ubuntu-latest / Python 3.14
windows-latest / Python 3.13    windows-latest / Python 3.14
```

Each of them validates the selection manifest before running anything, and each
fails if the manifest is missing, empty, malformed, of an unsupported schema,
inconsistent with the changed paths, or names a module that does not exist. A
reduced selection is not a skipped check: the same four contexts run, on the same
two operating systems and both interpreters.

## What each kind of diff runs

| Your diff touches | Category | What runs |
| --- | --- | --- |
| only `website/`, `docs/site/` or the two reference workflows | `site-only` | no portable module; REUSE runs in all four contexts |
| only `docs/**/*.md` that the site does not publish | `documentation-prose` | 16 documentation-consumer and contract modules |
| only `docs/**/*.md` that the site publishes (`docs/site/page-map.json` `source`) | `documentation-article` | the same 16 modules; the summary records that a published page changed |
| only one qualified format group's modules, or that group's own tests | `format-isolated` | that group's reverse import closure plus contract tests (13–43 modules) |
| anything else | `mixed` / `non-site` | the whole 165-module inventory |

The qualified groups are `calendar`, `addressbook`, `telecom`, `draw`, `filer`,
`worksheet`, `text`, `corkboard` and `print-companion`, with their source prefixes in
`ISOLATED_GROUPS` in `tools/ci_test_dependencies.py`. The test set is derived, never
listed: adding an import of a format module to any test automatically adds that test
to the group's selection.

## What is never reduced

Fixtures (`tests/fixtures/**`), deleted or renamed-away modules, shared modules
(`database.py`, `interchange.py`, `graphics.py`, …), Supervisor code, packaging
(`pyproject.toml`, `MANIFEST.in`), CI infrastructure, licensing and governance files,
published structured data (`docs/evidence/**`, `format-readiness-matrix.json`), mixed
campaigns, unknown paths and every classification failure. These run the full suite
by design. Seeing "full suite" for one of them is correct, not a misclassification.

## Reading the job summary

The **changes** job and each required context print:

- category, tier and group, with a one-sentence reason;
- the mode and the rule that produced it;
- how many modules run, and how many were intentionally omitted (with examples);
- which mandatory checks run (REUSE, repository audit, packaging/install);
- whether the observer and MCP suites run;
- the fallback, if any;
- whether the run is the nightly schedule or a manual dispatch.

A reduced run also lists every selected and every omitted module in the
`Portable tests (validated selected scope)` step.

## Forcing the whole suite

- **Manual dispatch:** run *Portable tests and packaging* with `workflow_dispatch`.
  A dispatch always runs the whole inventory; the `full` input cannot reduce
  coverage.
- **Locally:** `python -m unittest discover -s tests/portable -v`.
- **On a pull request:** touch a path outside the narrow rules (any shared module,
  any workflow or tool, any fixture) or use a repository administrator's re-run after
  a labelled change. There is no per-PR override input by design: a required check
  must not be reducible by the author of the change it guards.

## For producing agents

- If your campaign changes one format group and its tests, expect a reduced run. If
  you also change documentation, a fixture or a shared module, expect the full
  suite — that is the intended outcome and not something to work around.
- Do not add a test that reaches code through a computed import or a computed path
  and assume it will be selected. `tools/ci_test_dependencies.py` marks such tests as
  required by every selection; if it cannot see the dependency, the inventory will
  over-select rather than under-select.
- To see what your diff selects before pushing:

  ```
  python tools/ci_test_dependencies.py select -- <changed paths…>
  python -c "import sys; sys.path.insert(0, 'tools'); import ci_scope; \
             print(ci_scope.classify({'<changed path>'}))"
  ```

- Never describe a reduced run as "the full suite passed". The job summary says
  which modules ran; reuse that wording.
- `docs/research/ci-opt-003-selective-testing-20261207.md` records what is qualified
  and what is not. Hosted behaviour remains the integration reviewer's check.

## Selected-runner import semantics

The reduced step runs bare module names with `tests/portable` and the repository
root on the path, because that is the import environment ordinary unittest
discovery establishes. Do not "fix" a `ModuleNotFoundError` in a selected run by
adding package prefixes or `__init__.py` files: the portable tests deliberately
import their sibling helpers by bare name, and a dotted identity would both break
those imports and let one module be imported twice.

## Changed test modules are dependency seeds

A portable test module can export helpers other portable tests import
(`test_telecom_verify_transfer` uses `build_image` from `test_telecom_fatdisk`).
A change to any test module therefore selects that module, its importers and their
importers, in the same closure a source change uses. If a reviewer sees a test
module changed without its importers in the selection, the dependency inventory is
wrong, not the expectation.
