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
| only `docs/**/*.md` that the site does not publish | `documentation-prose` | the documentation-consumer and contract modules (hosted-qualified; currently 25 modules for a prose change on the 180-module inventory) |
| only `docs/**/*.md` that the site publishes (`docs/site/page-map.json` `source`) | `documentation-article` | the documentation consumer and contract modules (hosted-qualified); the reference preview and browser-qualification workflows keep their own path-filtered scope |
| only inert documentary metadata: Markdown under `docs/`, `docs/**/*.json` that no source, tool, site-build or workflow code names, `docs/**/*.license` sidecars and the root `README.md` links | `documentation-metadata` | the documentation consumer and contract modules plus any portable test that reads a changed inert data file (hosted-qualified); JSON consumed by software or build tooling stays outside this rule |
| only one format group's modules or its own tests, and that group has a **live hosted record** | `format-isolated` | the group's closure plus contract tests — all nine groups listed below are hosted-qualified at the 2026-12-15 qualification |
| only one format group's modules or its own tests, and that group has **no live hosted record** | `format-isolated` | the whole 180-module inventory; that group's closure is recorded and withheld |
| anything else | `mixed` / `non-site` | the whole 180-module inventory |

A format group can be reduced only after it has a live hosted record. The groups
whose closure can be derived are `calendar`, `addressbook`, `telecom`, `draw`,
`filer`, `worksheet`, `text`, `corkboard` and `print-companion`, with their source
prefixes in `ISOLATED_GROUPS` in `tools/ci_test_dependencies.py`. CI-OPT-006
expanded the set so every one of the nine has its own hosted-qualified record; a
record can still be withdrawn if its selected scope stops passing, and an
unqualified group keeps the whole inventory while recording the closure it
withheld. The test set is derived, never listed: adding an import of a format
module to any test automatically adds that test to the group's selection.

For `documentation-metadata`, "inert" is measured, not assumed. A docs JSON file
whose path or file name appears in `src/`, `tools/`, the site build scripts or a
workflow — including wildcard filename patterns without an explicit `.json`
extension (such as `report-*` or `archival-*`), repository-root directory
enumeration (`os.walk`, `os.listdir`, `os.scandir`, `Path.iterdir`) even without a
filename pattern, concatenated strings, f-string filename templates, docs
directory or root-JSON scans, and computed or dynamic paths — runs the full suite
and is not reduced; for example `docs/research/format-readiness-matrix.json`,
`docs/research/campaign-inventory.json` and the CI evidence files cited by
`tools/ci_scope.py` stay full-suite, and
`docs/evidence/quiet-host-001-iteration-1.public.json` is refused because
`tools/sampling_coverage_evidence.py` constructs that family dynamically. A docs
JSON symlink or executable-bit file is also refused, and any code or executable
path in the same diff makes the diff mixed and runs the full suite. Inert evidence
receipts and structured research metadata stay bounded to their test readers, and
every documentation change still selects the repository audit, page map and
selection contract tests.

## A category runs less only after hosted qualification

Classification is not activation. `tools/ci_scope.py` narrows a category only
when `HOSTED_QUALIFIED` holds a record for it, and each record cites the
qualification pull request, the head it ran and its evidence document. A reduced
category without a record runs the whole inventory and records the closure it
would have run in `selection.qualification.candidate`. The manifest validator
refuses a reduced mode whose qualification status is not `hosted-qualified`.

As of 2026-12-15 that set is `documentation-prose`, `documentation-article`,
`documentation-metadata` and all nine `format-isolated` groups (`calendar`,
`addressbook`, `telecom`, `draw`, `filer`, `worksheet`, `text`, `corkboard` and
`print-companion`). The `draw` group passed the procedure on 2026-12-13 and then
failed its closure at the merged head, so its record moved to
`WITHDRAWN_QUALIFICATIONS` with the reason and the run that once qualified it.
CI-OPT-004 corrected the import-origin defect behind that failure, and CI-OPT-005
requalified the group hosted on 2026-12-14; the withdrawn record stays as the
history of the decision rather than a live state. CI-OPT-006 qualified the article
tier, the bounded metadata tier and the other eight format groups, and revalidated
the existing prose and Draw records against the initial expanded 178-module
inventory; after PR #308 added one archival research test reader to the
documentation closures on 179 modules, only the three documentation categories
were revalidated hosted (PRs #311–#313) while the nine format closures stayed
unchanged. After PR #307 added `tests.portable.test_dos_copy`, the inventory grew
to 180 modules and every qualified closure gained that module (always selected
because its computed `spec_from_file_location` load is unresolved); all twelve
categories, including all nine format groups, were revalidated hosted in PRs
#316–#327. The
[procedure](hosted-qualification-procedure.md) says how a record is added;
[the CI-OPT-006 evidence](../evidence/ci-opt-006-expanded-selective-qualification-20261215.json)
records the new qualifications and revalidations, while
[the CI-OPT-005 evidence](../evidence/ci-opt-005-draw-requalification-20261214.json)
and [the 2026-12-13 evidence](../evidence/ci-opt-003-hosted-qualification-20261213.json)
hold the earlier runs.

## What is never reduced

Fixtures (`tests/fixtures/**`), deleted or renamed-away modules, shared modules
(`database.py`, `interchange.py`, `graphics.py`, …), Supervisor code, packaging
(`pyproject.toml`, `MANIFEST.in`), CI infrastructure, licensing and governance files,
JSON or other resources consumed by software or build tooling (for example
`docs/research/format-readiness-matrix.json`, `docs/research/campaign-inventory.json`,
the page map and the CI evidence cited by `tools/ci_scope.py`), mixed campaigns,
unknown paths, every classification failure and every category without a hosted
qualification record. These run the full suite by design. Seeing "full suite" for one
of them is correct, not a misclassification.

## Reading the job summary

The **changes** job and each required context print:

- category, tier and group, with a one-sentence reason;
- the mode and the rule that produced it;
- the hosted qualification status, and the withheld candidate when a reduction
  was not activated;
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

- If your campaign changes documentation prose, a published documentation article,
inert documentary metadata or sidecars, expect a reduced run. A change confined to
any of the nine isolated format groups expects one too, because each has a live hosted
record. A fixture, a shared module, a tooling-consumed docs JSON, a mixed campaign or
any CI infrastructure file runs the full suite — that is the intended outcome and not
something to work around.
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
  and what is not, and
  [`docs/evidence/ci-opt-003-hosted-qualification-20261213.json`](../evidence/ci-opt-003-hosted-qualification-20261213.json)
  holds the hosted runs. A category without a record runs the whole suite.

## Test origins: installed package versus checkout

Every portable run has an origin: the copy of `deskmate_formats` the modules
actually execute. The required contexts build and install a wheel and then run the
suite from the checkout, so the intended origin is the **installation**. A test
module that puts `<checkout>/src` on `sys.path` while it is loaded defeats that,
and because `unittest` imports every module before it runs anything, the copy that
wins then depends on import order. CI-OPT-004 removed every such insertion and
added `tools/check_test_origins.py`:

```
python tools/check_test_origins.py                  # full inventory, one order
python tools/check_test_origins.py --orders inventory,reversed --json-out /tmp/o.json
```

It imports the modules by their discovery identity in a fresh interpreter and
fails on a checkout path entry (repeats counted, so re-inserting a directory the
run already has is reported), a checkout-root or portable-directory package
shadow, an external copy that is not the installed distribution, an origin
change, an undeclared checkout origin or an import failure. Output a module prints
while it is imported goes to stderr, so the JSON report stays readable.

It reports the origin kind, which evidence must repeat: `installed` (qualified),
`checkout` (a source run through an inherited `PYTHONPATH`), `checkout-shadow` or
`external` (both failed) or `absent`. `installed_origin_verified` is true only
when every order is qualified with an `installed` origin, so a failed run cannot
claim one. A `checkout` run is useful and is what a source-only host uses, but it
is not installed-package qualification.

Do not add `<checkout>/src` to `sys.path` from a test module or from a tool that a
test imports. Load a tool by file location, gate an insertion on
`__name__ == '__main__'` so only a direct script run does it, and rely on the
installed package or the declared `PYTHONPATH` for the package itself.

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
