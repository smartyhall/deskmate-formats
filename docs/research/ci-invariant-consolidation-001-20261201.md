# OS-independent CI invariant consolidation (CI-OPT-002b)

**Status: investigated, measured and rejected — documentation only.** Phase 1a′ of the
[CI performance improvement plan](ci-performance-improvement-plan-20261129.md) was
implemented on a review branch, measured hosted, and withdrawn. The independent
reviewer of [PR #264](https://github.com/smartyhall/deskmate-formats/pull/264)
concurred with the negative result, so the change was **not merged**, and this record
is what survives from it.

**Nothing described here is implemented on `main`.** No shared job, no manifest
schema change, no validator rule and no test from this campaign exists in the
repository. `main` still has the workflow and selection manifest that CI-OPT-002
shipped, and §10 states exactly what that means.

This document exists to preserve the parts of the campaign that are useful
independently of the change: the platform-dependency analysis (§2–§4), the hosted
measurements and their labelling (§5), the two hard dependencies the experiment
exposed (§11.1, §11.3), and the corrected cost arithmetic (§5.4, §11). The
implementation artefacts — the workflow job, the schema-2 allocation manifest, the
validator rules and their 38 regression tests — were deliberately not carried
forward, and the only copy of them is the closed pull request.

**Campaign:** `ci-invariant-consolidation-001` (Freebuff, CI-OPT-002b)
**Assignment base:** `origin/main` `22316785f39c67aa73363ac4ab5206d8e18b14fa`
**Experimental branch:** `freebuff/consolidating-os-independent-ci-invariants`,
reviewed at `9eb8a05`, corrected at `41e2705`; not merged (PR #264)
**Preserved as documentation on `main` by:** a separate documentation-only change,
initially based on `2231678` and rebased onto `7fd74de` before handoff

Companion material:
[CI scheduling and auditable selection manifests](ci-scheduling-and-selection-manifests-001-20261201.md)
(CI-OPT-002, whose concurrency, fail-closed validation, nightly qualification, manual
override and required-context identities the experiment had to preserve and did not
need to change),
[CI performance baseline 001](ci-performance-baseline-001-20261129.md) (§2.3 step
costs, §2.4 duplicated work, §5.5 required-check identities),
[the improvement plan](ci-performance-improvement-plan-20261129.md) (Phase 1a′, now
rejected), and the
[sanitized evidence summary](../evidence/ci-invariant-consolidation-001-20261201.json).

**Visual exemplars: not applicable.** The work is workflow allocation, a manifest
schema and its tests; it has no visual state, and the withdrawn change produced no
user-visible output.

## 1. Scope and objective, and how the outcome fell short of it

The assignment was to reduce redundant execution of genuinely OS-independent checks
without reducing platform-specific qualification.

Four boundaries shaped every decision below, and they are the reason the outcome is
smaller than the roadmap predicted:

- do **not** assume the observer, MCP, deployment, installation or packaging checks
  are OS-independent merely because the roadmap lists them as candidates; verify
  their actual dependencies and behavioural contracts;
- **preserve** platform-specific wheel building, installation and import
  qualification across the supported matrix;
- make the shared invariant job a **fail-closed prerequisite** of the four literal
  required contexts;
- **preserve** required-context licensing enforcement for site-only changes.

The verification in §2–§4 is what turned the roadmap's "1.5–2 runner minutes" into
"0.01 runner minutes": the bundle it assumed is mostly platform-observable. The
experiment was abandoned because the correct subset is too small to pay for the job
that replaces it, not because the assignment was misread.

Explicitly not attempted in this campaign: documentation-aware routing, Supervisor
isolation, sharding, Python-version tiering and caching.

## 2. Inventory: every matrix step at the base revision, classified

Every step of the four-leg matrix job at the campaign base, classified by what it
actually observes. Durations are the mean of eight successful hosted pull-request
legs per matrix cell (§5.1); they are context for the classification, not its basis.
The Disposition column is a record of what the withdrawn change proposed — it is not
a description of `main`.

| Matrix step | Ubuntu (3.13 / 3.14) | Windows (3.13 / 3.14) | Class | Disposition in the rejected allocation |
| --- | --- | --- | --- | --- |
| Require successful qualification prerequisites | 0.0 / 0.0 | 0.0 / 0.0 | Gating, not a check | **Stays** in every leg, extended to both prerequisites |
| Download the selection manifest | 1.0 / 1.0 | 1.0 / 1.0 | Engine of the fail-closed contract | **Stays** |
| Validate the selection manifest (fail closed) | 0.5 / 1.0 | 1.0 / 1.5 | Engine of the fail-closed contract | **Stays** — a required context must validate what it runs |
| Record site-only / record full selection | 0.0 / 0.0 | 0.0–0.5 | Description | **Stays**, text updated for the new allocation |
| Install licence declaration tool (site-only diffs) | 0.0 / 0.0 | 0.0 / 0.0 | Install of an invariant tool | **Removed** — the shared job installs it |
| Install build and static analysis tools | 4.5 / 5.1 | 9.5 / 10.2 | Mixed | **Narrowed** to `python -m pip install build "reuse[charset-normalizer]"` — REUSE stays because the portable suite invokes it (§11.1) |
| License declarations (REUSE) | 2.1 / 2.8 | 2.4 / 2.5 | Platform-independent | **Moved** to the shared job |
| Static analysis (Ruff) | 0.1 / 0.0 | 0.8 / 0.2 | Platform-independent | **Moved** to the shared job |
| Audit repository content | 4.2 / 4.6 | 6.4 / 5.6 | Platform-independent **given a build** | **Moved**, with a build in the shared job (§3.2) |
| Build wheel and source archive | 7.4 / 7.9 | 25.1 / 23.9 | OS-sensitive | **Stays** — §4 |
| Install built wheel | 0.6 / 0.9 | 2.1 / 2.6 | OS-sensitive | **Stays** — §4 |
| Check imports and CLI entry points | 1.8 / 2.1 | 3.1 / 3.1 | OS-sensitive | **Stays** — §4 |
| Observer tests without image dependency | 4.5 / 5.0 | 8.6 / 8.4 | Insufficiently qualified | **Stays** — §4.2 |
| Install built wheel with observer image extra | 1.6 / 1.9 | 3.9 / 3.6 | Supports the portable suite | **Stays** |
| Install optional schema and outline tools | 2.1 / 2.1 | 4.9 / 4.8 | Supports the portable suite | **Stays** |
| Portable tests only (no lab fixtures) | 129.2 / 134.5 | 712.9 / 722.6 | OS-sensitive | **Stays** |
| Deployment script portability tests | 0.2 / 0.4 | 1.2 / 1.6 | OS-sensitive | **Stays** — §4.3 |
| Install the built wheel with its MCP extra | 3.8 / 3.8 | 11.8 / 11.2 | Supports the MCP suite | **Stays** — §4.4 |
| Official MCP SDK stdio integration | 3.8 / 4.6 | 6.8 / 6.8 | Insufficiently qualified | **Stays** — §4.4 |

Three checks were proposed to leave the matrix, saving 31.7 s per run. Nothing else
moved, and no check was deleted. This inventory is the reusable part of the work: it
is a per-step statement of what each matrix step observes, with the code reference
that justifies the class.

## 3. Why exactly these three are invariant

### 3.1 The three moved checks read static text

- **REUSE licence declarations** (`python -m reuse lint`) parse SPDX headers and
  sidecars out of the checkout. This repository has no `.reuse/dep5` file at this
  revision, so every declaration the lint reads is a header in a tracked file. The
  headers, `LICENSES/*.txt` and `*.license` sidecars are pinned to LF or declared
  `-text` in `.gitattributes`, so the lint sees the same bytes on both operating
  systems. The lint has no operating-system branch and its verdict is a function of
  tracked file content.
- **Ruff** (`python -m ruff check src tests/portable tools`) is a static analyser
  over source text, run against the same three paths on every platform. Its
  configured rule families (`F63`, `F7`, `F82`, `target-version = "py313"`) are
  source-order and name-resolution rules with no platform evaluation.
- **The repository audit** (`python tools/audit_repository.py`) walks the tree,
  validates manifests and fixture digests, and inspects archive members. Reading the
  file confirms no `sys.platform`, `os.name` or `platform` reference anywhere in it.

"No operating-system branch" is a lower bound on invariance, not proof of it, so
each of the three was also *observed* to pass on both operating systems in all eight
hosted legs sampled in §5.1. In the rejected design, the consolidation would have had
to guarantee the check still runs, by making a failed shared job fail each required
context rather than skipping them.

### 3.2 The audit is only invariant *with* a build

The audit is not a pure text walk. `tools/audit_repository.py` ends by iterating
`(ROOT / 'dist').glob('*')` and inspecting every member of the built wheel and sdist
for excluded file types, private spool files, JSONL traces and publication patterns.
Run without a build, that loop iterates over nothing and the check passes having
examined no packaged content at all — a quiet reduction, which is exactly what this
campaign must not introduce, and the reason the shared job in the rejected design
built the archives immediately before auditing.

That build is also the source of the one coverage loss the experiment could not
retire (§11.3): `dist/` is produced by the builder, so a Linux-only build means a
Windows-only inclusion difference stops being observed.

## 4. Why the other candidates did not move

The roadmap's Phase 1a′ row bundled wheel build, install, import check, observer
tests, MCP stdio tests and deployment tests into the "OS-independent" subset. Read
against the code, that bundle is not correct, and the assignment required the
verification rather than the assumption. Each refusal below has a concrete reason,
and each is a finding about the repository, not about this change.

### 4.1 Wheel building, installation and import qualification

Explicitly preserved by the assignment and by the plan row "Keep platform-specific
installation, packaging and import checks on both operating systems". A build is a
platform-observable act and a Windows install behaves differently:
`tools/install_wheel.py` runs `pip install --force-reinstall`, Windows uses copy-mode
virtual environments rather than symlinks, and the hosted build step costs
23.9–25.1 s against 7.4–7.9 s on Ubuntu. `tools/check_install.py` even branches on
`sys.platform == 'win32'` when it resolves CLI entry points. All four contexts keep
all three steps.

### 4.2 Observer tests without the image dependency

The step runs twelve `test_observer*.py` modules and is platform-conditional by
inspection, not by assumption:

- `test_observer_agents.py` and `test_observer_codex_http.py` skip unless
  `sys.platform in ("win32", "linux")` — they exercise a local process-identity
  probe that does not exist everywhere;
- `test_observer_codex_wrapper.py` expects a different signal outcome per platform
  (`0xC000013A` on Windows, `-signal.SIGINT` elsewhere);
- the suite binds loopback HTTP sockets and drives threads and events.

Its subject is runtime behaviour on one platform. Moving it to Linux would delete
the Windows observations, which is a coverage reduction, not a consolidation.

### 4.3 Deployment script portability tests

The suite exists to check Windows deployment scripts, and it is *more* informative
on Windows: `test_audit_labdisk.py` branches on `os.name == "nt"` (including the
`winerror 1314` privilege case), and
`test_mocked_appraiser_states_on_windows_powershell` resolves
`shutil.which("powershell.exe")` and returns early when it is absent. Running it
only on Ubuntu would silently skip the Windows branches — the opposite of
qualification.

### 4.4 MCP SDK stdio integration

The test spawns `sys.executable -m deskmate_formats.automation.mcp_server` with
`stdio_client`, captures its stderr to a file, and asserts the transport is clean.
Stdio framing, pipe buffering and child-process lifetime are operating-system
behaviour, and the step's dependency (`pip install <wheel>[mcp]`, 11.2–11.8 s on
Windows) is only needed by it. Nothing in the local evidence establishes that a
Linux-only run would catch a Windows transport regression, so the suite and its
install stay in every leg.

### 4.5 Installation and packaging dependencies generally

`Install optional schema and outline tools` (`jsonschema`, `fonttools`) and
`Install built wheel with observer image extra` exist to satisfy the portable suite
and its observer modules. They are not checks; they are prerequisites of work that
stays in the matrix.

## 5. Measurement

Every figure in this record carries one of four labels, and they are not
interchangeable:

| Label | Meaning | Examples here |
| --- | --- | --- |
| **measured (hosted)** | a duration read from the GitHub Actions REST API for a real run | job and step means in §5.1 and §5.2; the 31 s shared job in §5.3 |
| **measured (local)** | a single observation on the campaign host, in a fresh virtual environment | the two cold-cache `pip install` figures in §7 |
| **derived** | arithmetic over measured inputs, not itself observed end to end | the −0.7 s net and the +21–25 s elapsed change in §5.4 |
| **projected / not measured** | an estimate that no observation supports, or a path no run exercised | the original 1.5–2 runner-minute plan figure; the site-only path |

### 5.1 Pre-change hosted reference

Established read-only from the GitHub REST API for eight successful `pull_request`
runs of `ci.yml` at or immediately before the campaign base — 46608867780,
46605766834, 46605450580, 46604518376, 46596118002, 46595871764, 46584542674 and
46581250016. No workflow was dispatched and no pull request was created for
measurement. Every value is the arithmetic mean of the eight observations; the
sample is the whole successful population available when the campaign started.

| Job | Mean duration | Min | Max |
| --- | --- | --- | --- |
| `ubuntu-latest / Python 3.13` | 173.1 s | 142 s | 198 s |
| `ubuntu-latest / Python 3.14` | 183.1 s | 158 s | 205 s |
| `windows-latest / Python 3.13` | 815.4 s | 684 s | 932 s |
| `windows-latest / Python 3.14` | 825.2 s | 648 s | 931 s |
| **Aggregate per run** | **1 996.9 s = 33.28 runner minutes** | — | — |

The aggregate lands inside the 31.2–36.3 runner-minute band that
[the baseline](ci-performance-baseline-001-20261129.md) reported for its own sample,
which is the useful check that this sample is comparable. Per-step means are the
right-hand columns in §2; the `changes` job is 2–3 s per run and is not in the table.

All eight sampled runs selected the full portable suite, so this reference
establishes the **full-selection** cost only. The site-only path was not observed in
any of them and no site-only figure is claimed.

### 5.2 What the rejected change would have removed (measured step means)

Summed hosted step means for the three checks that would have left the matrix:

| Leg | REUSE | Ruff | Audit | Removed |
| --- | --- | --- | --- | --- |
| Ubuntu 3.13 | 2.1 | 0.1 | 4.2 | 6.4 s |
| Ubuntu 3.14 | 2.8 | 0.0 | 4.6 | 7.4 s |
| Windows 3.13 | 2.4 | 0.8 | 6.4 | 9.6 s |
| Windows 3.14 | 2.5 | 0.2 | 5.6 | 8.3 s |
| **All four legs** | | | | **31.7 s** |

Each leg would also have stopped installing Ruff, but **not REUSE**. The first
version of this section projected an install shrink from resolving 17 distributions
down to 5; the independent review (§11) found that the portable suite itself invokes
`python -m reuse lint` — the Supervisor checkpoint validation runs it as an external
procedure on the controller interpreter — so REUSE is a test dependency of all four
legs and had to be restored to every leg. What remains is dropping Ruff alone, one
wheel out of the set, which sits inside the noise of the hosted install step (means
4.5–5.1 s on Ubuntu, 9.5–10.2 s on Windows; the corrected Ubuntu step measured 5 s
with the build backend and REUSE alone). **No install saving is claimed.**

| Removal | Status |
| --- | --- |
| Three checks, four legs | 31.7 s, from the measured per-step means above |
| Tool-install shrink, four legs | **withdrawn**: REUSE is a test dependency and stays installed |
| **Total that would have left the matrix** | **31.7 s ≈ 0.53 runner min** |

### 5.3 What the rejected change added (measured)

The shared job ran hosted once, on the experimental branch, so this is a measurement
of the abandoned design rather than a projection. Run
[`46621613576`](https://github.com/smartyhall/deskmate-formats/actions/runs/46621613576),
job `invariant checks (Linux)`, `09:57:00`–`09:57:31Z`:

| Shared-job component | Measured |
| --- | --- |
| Job total | **31 s ≈ 0.52 runner min** |
| Install invariant check tools | 5 s |
| Build archives for the audit | 9 s |
| REUSE | 2 s |
| Ruff | 0 s |
| Repository audit | 5 s |
| Setup, checkout, `setup-python`, manifest download/validation, post-job steps | ≈10 s, not separately attributed in this record |

The archive build was not optional. `tools/audit_repository.py` ends with
`for path in (ROOT / 'dist').glob('*')`, so an audit without a build inspects no
packaged content at all and still reports success; the 9 s is the price of a real
archive check on a machine that did not otherwise need `dist/`.

### 5.4 Net: the negative result

**Aggregate runner minutes (derived): 31.7 s removed − 31 s added ≈ 0.7 s ≈ 0.01
runner minutes** per full-selection pull request, against the 33.28 runner-minute
baseline. That is 0.02% of aggregate runner cost, and far inside the spread of one
Windows leg in the reference sample (648–932 s). **There is no measurable aggregate
saving.** This number is arithmetic over two measurements, not a before/after pair of
the same run; §9 says so and §5.5 is what a real comparison would require.

**Elapsed time (derived): +21 to +25 s.** The shared job is a *sequential*
prerequisite. The four legs started at `09:57:33`, immediately after `invariant
checks (Linux)` finished at `09:57:31`; the previous workflow started them as soon as
`changes` succeeded, about 35 s earlier. Every leg's start moves later by the shared
job's 31 s and earlier by only the 6.4–9.6 s it no longer runs. An earlier draft of
this record claimed elapsed time would change by zero because a ~24 s shared job was
"nowhere near the critical path"; that was wrong — a prerequisite is on the critical
path by definition, however short it is (§11.2).

On a **site-only** diff the legs would skip a ~2.5 s lint but still install REUSE,
and the shared job still costs its full 31 s, so that path is a loss on both
measures. Not measured (§5.1), but bounded by the same arithmetic.

**Outcome: rejected.** Measured, the change is a wash on aggregate runner minutes and
a regression on elapsed time, in exchange for a fifth job, a schema-2 allocation
contract and roughly two hundred lines of new validation and tests — while the
Windows-built archive inventory stops being audited. The roadmap's 1.5–2
runner-minute projection assumed the checks in §4 could move too; they cannot, and
once only REUSE, Ruff and the audit move, 31.7 s cannot pay for a 31 s Ubuntu job.

### 5.5 What a hosted before/after comparison would have required

Kept because the requirement is about the protocol, not about this change, and
because any future consolidation attempt inherits it from
[the baseline](ci-performance-baseline-001-20261129.md) §8:

1. **Hold the variables.** Same pull request, same runner labels and images, same
   Python patch versions. The only difference between the two arms is the workflow
   revision; the base arm is `22316785f39c67aa73363ac4ab5206d8e18b14fa`.
2. **Sample enough legs.** Both arms need at least four full-selection runs per
   matrix cell, because the observed Windows leg spread is 648–932 s in §5.1 and the
   effect being measured is ~20–30 s. A single pair cannot resolve it.
3. **Report three quantities separately**: queue delay (run created → started, plus
   per-job start latency), execution time (run and job), and **aggregate runner
   minutes**. Never present one as another.
4. **Reconcile identity and outcomes.** On both arms record `discover -s
   tests/portable` module count, executed count, skips and failures. At this
   revision a full selection names **159** portable modules; a site-only selection
   records the same 159 as omitted. Both arms must show the same test outcomes.
5. **Confirm the moved checks ran once.** In the after arm the three checks must each
   appear once in the shared job, and the audit's JSON summary must still report
   non-zero `source_files_checked` and both archive checks — a green audit with an
   empty `dist/` is the failure mode §3.2 exists to prevent.
6. **Confirm the gate is live.** One after-arm commit that makes the shared job fail
   (for example a missing sidecar) must show all four required contexts failing
   rather than being skipped.
7. **Label every figure** `measured`, `derived` or `projected`, and do not sum this
   change's effect with the concurrency or routing phases.

None of this was executed end to end. Step 6 in particular was never attempted, so
even the abandoned design's fail-closed wiring is unobserved (§8).

## 6. The experimental implementation, preserved only at PR #264

This section is a record of what was tried, so that a future attempt can avoid
repeating it and a reviewer can check the negative result against the code. **None of
it is on `main`**, and the documentation-only change that carries this record
deliberately omits every code artefact: no workflow edit, no `tools/ci_scope.py`
change, no manifest schema bump, no test module.

The experimental branch at `41e2705` contained:

- `.github/workflows/ci.yml`: one new `invariants` job named `invariant checks
  (Linux)` on `ubuntu-latest`, with `needs: changes`, `if: always()` and a first step
  that failed the job unless `needs.changes.result == 'success'`; a
  `needs: [changes, invariants]` matrix job whose first step failed when **either**
  prerequisite was not `success`; and an install step narrowed to `build` and
  `reuse[charset-normalizer]` after the hosted failure in §11.1.
- `tools/ci_scope.py`: `SCHEMA_VERSION = 2` with a `check_allocation` block recording
  which job owned which check and which shared results each required context depends
  on, plus validator rules rejecting any manifest that moved the three invariant
  checks back into a context, made licensing selection-gated, dropped a context's
  dependency on the shared job, or declared fewer platform checks than the matrix
  runs.
- `tests/portable/test_ci_invariant_allocation.py` (38 tests) and adjustments to the
  three existing CI modules, reaching 107 CI tests.

Two design findings from that work are worth keeping even though the code is not:

1. **The coordinated-rerouting case.** A manifest that *consistently* moves the audit
   back into the four required contexts passes every pre-existing validation rule;
   only an explicit allocation contract can see it. If a future phase wants to
   declare check ownership in the manifest, that test is the one to reuse.
2. **Gate shape.** `!= 'success'` is the correct predicate for each prerequisite,
   tested as a complete `||` condition rather than as substrings, because failure,
   cancellation, skip and any future result name all satisfy it and a required
   context can never be *skipped* into looking satisfied. A mutation control (rewrite
   `||` to `&&`, show the old substring assertions still hold, require the
   full-condition assertion to fail) is what makes that assertion meaningful; §11.2
   records why it was added.

## 7. Qualification performed, and what it does and does not cover

### 7.1 On the experimental branch

All checks ran locally and offline. No workflow was dispatched, no pull request was
created for measurement and no `main` push was manufactured.

| Check | Result |
| --- | --- |
| `python -m unittest tests.portable.test_ci_scope` | 6 tests, OK |
| `python -m unittest tests.portable.test_ci_selection_manifest` | 47 tests, OK |
| `python -m unittest tests.portable.test_ci_workflows` | 16 tests, OK |
| `python -m unittest tests.portable.test_ci_invariant_allocation` | 38 tests, OK |
| All four CI modules together | 107 tests, OK |
| The four Supervisor tests that failed on all four hosted legs (§11.1) | pass locally at that head with REUSE installed |
| `python -m ruff check src tests/portable tools` | all checks passed |
| Workflow YAML parsed with `js-yaml` (installed into a temporary directory outside the project; still not a project dependency) | three jobs `changes`, `invariants`, `portable`; `invariants` = 11 steps on `ubuntu-latest` with `needs: changes`; `portable` = 18 steps with `needs: [changes, invariants]`, unchanged matrix and name; gate `if:` and the install step's `run:` read back from the parsed document |
| CLI classification and validation, full selection | schema 2; shared job active checks = all three; contexts depend on `[changes, invariants]`; exit 0 with `portable=true` |
| CLI classification and validation, site-only selection | schema 2; shared active checks = `[reuse_lint]`; context active platform checks = `[manifest_validation]`; exit 0 with `portable=false` |
| CLI, missing gating output | exit 1, `EXPECTED_PORTABLE is missing or empty` |
| CLI, gated value disagreeing with the manifest | exit 1, `disagrees with the value the workflow gated on` |
| CLI, a context that drops the shared dependency | exit 1, `must depend on the shared invariant checks` |
| CLI, no allocation at all | exit 1, `check_allocation is missing or not an object` |
| Local cold-cache `pip install` comparison (Windows, two fresh venvs) | 26.8 s / 17 distributions for `build ruff reuse[charset-normalizer]` vs 3.8 s / 5 for `build` alone; the retained install (`build`, `reuse[charset-normalizer]`) resolves **15**, so this comparison does not support an install saving (§5.2) |

That qualification belongs to the withdrawn branch. **Those 38 tests and the
schema-2 rules are not in the repository**, so none of it is evidence about `main`.

### 7.2 For this documentation-only record

The record itself was qualified proportionately, because it changes prose and nothing
else:

| Check | Result |
| --- | --- |
| `python -m unittest tests.portable.test_ci_scope tests.portable.test_ci_selection_manifest tests.portable.test_ci_workflows` on the documentation base | 69 tests, OK — confirming `main`'s CI contract is untouched by this record |
| `python -m reuse lint` | compliant |
| `python tools/audit_repository.py` after a build | passes, with the archive checks examining a real `dist/` |
| `python -m ruff check src tests/portable tools` | all checks passed |
| Link targets and file paths in this record and in the plan | resolved by hand; every companion document named above exists on `main` |

## 8. Hosted behaviour that was never observed

These are properties of GitHub Actions that the campaign deliberately did not claim,
because no disposable pull request, `main` push or dispatch was created for them. They
are recorded so that no reader mistakes the design for a demonstrated behaviour, and
so that a future attempt knows what its own review gate must include.

1. **The shared job blocking a merge.** A commit that fails REUSE, Ruff or the audit
   was expected to produce a failing `invariant checks (Linux)` and four failing
   required contexts, not four skipped ones.
2. **Artifact plumbing for a fifth consumer.** `ci-selection-manifest` would have been
   downloaded by five jobs under `permissions: contents: read`.
3. **Site-only licensing still reporting through a required context.** A site-only
   pull request with one image sidecar removed would have failed all four required
   contexts via the shared job.
4. **No collision with the four protected names.** Branch protection records four
   contexts and no more; the new job name was not one of them.
5. **Aggregate runner minutes.** Answered only as derived arithmetic (§5.4), never as
   an end-to-end comparison.

The one hosted run that did occur (`46621613576`, head `9eb8a05`) is the opposite kind
of evidence: `invariant checks (Linux)` passed, and all four matrix legs failed for
the dependency reason in §11.1. That failure is the most transferable finding in the
campaign.

## 9. Limitations of this record

- **Record only.** No claim here describes the repository. §10 is the authoritative
  statement of what `main` runs.
- **Measurements are historical.** They belong to runs of 2026-11-30 and 2026-12-01
  on the then-current runner images and Python patch versions. They are not a
  standing performance figure for the workflow.
- **§5.4's figures are derived, not paired.** The removed work and the shared job's
  31 s are measured hosted durations, but their difference is not a measured
  before/after pair of the same run, and must not be quoted as one.
- **The pre-change reference contains only full-selection runs**, so the site-only
  path is projected, not measured.
- **The reservation about the archive audit is argued, not demonstrated.** The
  content rules have no OS branch, but member-and-content equivalence across
  platforms was not demonstrated byte-for-byte; the two arms' archives were not
  retained (§11.3).
- **Python 3.14 coverage of these two checks was not regained by any other path.**
  In the abandoned design the shared job pinned 3.13 and was the only runner of Ruff
  and the audit, and the nightly `schedule` runs the same workflow, so a
  3.14-only regression would have had no detection path. The first draft of this
  record claimed the nightly matrix would catch it; the independent review found that
  unsupported (§11.2). On `main` the situation is unchanged from the base revision:
  every leg still runs both checks.
- **No emulator was launched and no local performance benchmark was run.**
- **The usage receipt records absent telemetry as absent** — no token or billing
  figure was exposed to the agent, and none is inferred.

## 10. What remains implemented on `main`

Asserted against `22316785f39c67aa73363ac4ab5206d8e18b14fa` (the campaign base) and
re-checked unchanged at `7fd74de96b4378dc02c9f8fe179fe34158ca8ffe` (the documentation
base). None of it is touched by this record:

- **One matrix job**, `portable`, with `needs: changes`, the four literal required
  contexts, and every step in the "Stays" rows of §2. Its install step is still
  `Install build and static analysis tools`, running
  `python -m pip install build ruff "reuse[charset-normalizer]"`, and it still runs
  REUSE, Ruff and the repository audit on every leg.
- **No `invariants` job.** There is no fifth job, no shared prerequisite, and no
  `invariants` entry in the required contexts.
- **Selection manifest schema 1.** `tools/ci_scope.py` has `SCHEMA_VERSION = 1`, no
  `check_allocation` block and none of the allocation validation rules.
- **The three original CI test modules only** — `test_ci_scope`,
  `test_ci_selection_manifest` and `test_ci_workflows`, 69 tests in total. There is
  no `test_ci_invariant_allocation.py`.
- **CI-OPT-002 unchanged**: event-aware concurrency, fail-closed selection
  validation, the nightly `schedule`, the manual `full` dispatch input, and
  site-only licensing reported through a required context.
- **Nothing about this campaign except documentation**: this record, its evidence
  summary and its usage receipt.

The improvement plan records the assignment as investigated and rejected
(Phase 1a′, and the sequencing table), and CI-OPT-003 was not started.

## 11. The independent-review corrections, which are the campaign's real findings

An independent review of head `9eb8a05` found a hosted failure, six advisory findings
and a modelling error. Their dispositions are recorded here, because three of them
are general facts about this repository rather than artefacts of the abandoned
change.

### 11.1 The four-leg failure: a missing test dependency, not the consolidation

The hosted portable workflow failed on all four matrix legs in
[run `46621613576`](https://github.com/smartyhall/deskmate-formats/actions/runs/46621613576)
while `invariant checks (Linux)` passed. The four failures were
`test_complete_flow_expected_commit_and_observatory`,
`test_incomplete_checkpoint_and_interrupted_owner_are_fenced`,
`test_live_profile_and_all_grants_using_only_synthetic_image` and
`test_selected_cli_deadline_is_frozen_and_used_after_sixty_seconds`.

**Cause, confirmed from the logs.** The Supervisor checkpoint validation these tests
drive runs a `reuse` step: `workspace.checkpoint` appends
`("reuse", ("tool", "-m", "reuse", "lint"))`, and `procedures._build_reuse` returns
`["-m", "reuse", "lint"]` executed by the controller interpreter. Three of the four
receipts in the job log record that step as

```
{'step': 'reuse', 'state': 'failed',
 'argv': ['/opt/hostedtoolcache/Python/3.13.18/x64/bin/python3.13', '-m', 'reuse', 'lint'],
 'exit_status': 1, ...}
{'state': 'blocked', 'reason': 'validation failed; changes and diagnostics retained'}
```

and the fourth assertion (`KeyboardInterrupt not raised`) is the same cause one step
further on: validation raised `DriverError` before the `update-ref` that test
interrupts. The experimental branch had narrowed the matrix install step to
`python -m pip install build`, and the base workflow's `Install build and static
analysis tools` was what made `python -m reuse` importable on the runner. Removing
the *check* also removed the *tool* its tests need.

**Reproduction, controlled.** In a bare virtual environment `python -m reuse lint`
exits 1 with `No module named reuse`; with REUSE installed the same command reports
the tree compliant. Re-running the four tests locally at that head with REUSE present
passed.

**Fix, and why it mattered.** The matrix step became `Install the build backend and
the test dependencies`, installing `build "reuse[charset-normalizer]"`. Restoring
REUSE removed the install saving, which is what turned the 0.34–0.55 runner-minute
projection into the ~0 measured in §5.4 — the dependency finding and the negative
result are the same finding. Ruff has no such caller and stays out of the matrix in
the rejected design, but on `main` it is still installed and run everywhere.

**Retained fact:** the portable suite depends on the REUSE CLI through the Supervisor
checkpoint validation. Any future change that stops installing REUSE in a matrix leg
breaks four Supervisor tests, and the failure appears as a validation error, not as a
missing tool.

### 11.2 The advisory findings

| Finding | Disposition |
| --- | --- |
| The evidence record claimed a 3.14-only lint regression would surface on the nightly matrix | **Corrected**: the shared job is the only Ruff and audit runner and pins 3.13, and the nightly schedule runs the same workflow, so that coverage would have been removed rather than deferred (§9) |
| The elapsed-time model ignored the sequential shared prerequisite | **Corrected and recomputed**: the legs start only after the shared job (measured `09:57:31` → `09:57:33`), so elapsed time is +21 to +25 s, not zero (§5.4) |
| The report claimed nightly qualification would restore 3.14 lint and audit coverage | **Removed**: same correction as the first row; no nightly path exists |
| Substring assertions on the prerequisite gate pass when the OR is weakened to AND | **Fixed with a mutation control**: both modules asserted the complete condition on the named step, and `test_gate_assertion_rejects_a_weakened_conjunction` rewrote the operator, showed the old substring assertions still held, and required the full-condition assertion to fail (§6) |
| `_validate_allocation` accepted checks declared unconditional but inactive | **Fixed**: every `unconditional_checks` entry had to appear in `active_checks`, with `test_an_unconditional_check_must_also_be_active` |
| The platform-check inventory could be trimmed in the declaration and the active list together | **Fixed at both levels**: the aggregate and each context's `platform_checks` had to equal `PLATFORM_CHECKS` exactly, one regression test per level. The automated prompt suggested *accepting* a reduced platform list for a full selection; that contradicts the objective, so the stricter reading was implemented |

### 11.3 Does a Linux-only audit preserve the original publication checks?

Partly — and the residue is one more reason the change was withdrawn.

The audit's archive rules are content rules with no OS branch: for each `dist/`
member it rejects excluded directories and extensions, the commercial-software
marker, draw-audit projections, native text exports, private Observatory spool files
and JSONL traces in the wheel, and it scans decoded text for the pattern set. The
build backend is `setuptools.build_meta` and the package is pure Python, so the
artifacts are `py3-none-any` and their text is LF-pinned by `.gitattributes`; on
those grounds the same member contents should produce the same verdict on either
platform.

What is lost is that the *inventory* of those archives is produced by the builder. A
platform-dependent inclusion or path-normalisation difference — case folding, a
symlink, a stray build directory — was previously caught on the Windows legs and
would no longer be observed on Windows at all. That equivalence was argued from the
configuration, not demonstrated byte-for-byte, because the two arms' archives were
not retained. The accurate claim is therefore not "the Windows publication check is
preserved" but "the content rules are platform-independent, and the Windows-built
inventory is no longer checked".

**Retained fact:** `tools/audit_repository.py` only audits archives that exist. Any
move to a shared audit must either build before auditing or accept that the archive
check becomes vacuous, and any claim that it preserves platform packaging coverage
must be demonstrated from retained artifacts.

### 11.4 Recommendation and disposition

The campaign recommended withdrawal: the measured aggregate change was ~0.01 runner
minutes (inside noise), the critical path grew by 21–25 s, a fifth job and a schema-2
allocation contract bought nothing measurable, and the Windows-built archive
inventory would stop being audited. **The independent reviewer concurred, so the
change was not merged and PR #264 remains closed without merge.** §10 records what
`main` runs; this document is the documented negative result the withdrawal was meant
to produce.

Nothing here argues for skipping the checks the change would have moved: REUSE, Ruff
and the audit all still run, on all four required contexts, in the base revision. They
simply cost as much as moving them would save.

## 12. What a later phase may take from this

- **The classification method.** §2–§4 are a per-step, code-referenced statement of
  what each matrix step observes. Reuse the method before trusting any future
  "OS-independent" label; the labels in the roadmap row were wrong in six out of nine
  candidates.
- **The two dependencies.** REUSE as a test dependency of every leg (§11.1) and the
  audit's need for a real `dist/` (§3.2, §11.3).
- **The cost shape.** A shared job is a *sequential* prerequisite. Any consolidation
  that adds a job ahead of the four required contexts must beat its own duration on
  aggregate minutes and accept its duration on elapsed time.
- **The protocol.** §5.5 is the minimum before/after discipline; a single-run
  comparison cannot resolve a 20–30 s effect against a 648–932 s spread.

**CI-OPT-003 was not started in this campaign and is not implied by this document.**
