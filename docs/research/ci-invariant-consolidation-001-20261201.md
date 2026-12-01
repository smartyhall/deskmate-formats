# OS-independent CI invariant consolidation (CI-OPT-002b)

**Status:** Phase 1a′ of the
[CI performance improvement plan](ci-performance-improvement-plan-20261129.md)
implemented on a review branch, **then measured after independent review
(2026-12-01) and found to be a negative result: §11 recommends withdrawal rather
than merge.** This document records what changed, why each check was classified as
it was, the pre-change hosted reference, the measured hosted outcome, and what only
a hosted run can confirm. Nothing was self-merged, no pull request was created for
measurement, and no `main` push or workflow dispatch was manufactured.

**Campaign:** `ci-invariant-consolidation-001` (Freebuff, CI-OPT-002b)
**Branch:** `freebuff/consolidating-os-independent-ci-invariants`
**Base:** `origin/main` `22316785f39c67aa73363ac4ab5206d8e18b14fa` (verified equal to
`HEAD` after `git fetch origin main` at the start of the campaign)

Companion material:
[CI scheduling and auditable selection manifests](ci-scheduling-and-selection-manifests-001-20261201.md)
(CI-OPT-002, whose concurrency, fail-closed validation, nightly qualification,
manual override and required-context identities this change preserves),
[CI performance baseline 001](ci-performance-baseline-001-20261129.md) (§2.3 step
costs, §2.4 duplicated work, §5.5 required-check identities),
[the improvement plan](ci-performance-improvement-plan-20261129.md) (Phase 1a′), and
the [sanitized evidence summary](../evidence/ci-invariant-consolidation-001-20261201.json).

**Visual exemplars: not applicable.** The change is a workflow allocation, a
manifest schema and its tests; it has no visual state.

## 1. Scope and objective

Reduce redundant execution of genuinely OS-independent checks without reducing
platform-specific qualification.

The assignment named four boundaries that shaped every decision below, and they are
worth restating because the outcome is smaller than the roadmap predicted for
exactly these reasons:

- do **not** assume the observer, MCP, deployment, installation or packaging checks
  are OS-independent merely because the roadmap lists them as candidates; verify
  their actual dependencies and behavioural contracts;
- **preserve** platform-specific wheel building, installation and import
  qualification across the supported matrix;
- make the shared invariant job a **fail-closed prerequisite** of the four literal
  required contexts;
- **preserve** required-context licensing enforcement for site-only changes.

Explicitly not implemented: documentation-aware routing, Supervisor isolation,
sharding, Python-version tiering and caching.

## 2. Inventory: every matrix step, classified

Every step of the four-leg matrix job at the campaign base, classified by what it
actually observes. Durations are the mean of eight successful hosted pull-request
legs per matrix cell (§5.1); they are context for the classification, not its basis.

| Matrix step | Ubuntu (3.13 / 3.14) | Windows (3.13 / 3.14) | Class | Disposition |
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

Three checks left the matrix. Nothing else did, and no check was deleted: the four
required contexts keep every platform-sensitive step they had, and they now fail
when the shared job did not succeed.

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
hosted legs sampled in §5.1. What the consolidation has to guarantee is that the
check still runs; §6 makes that a failure of a required context rather than a
silence.

### 3.2 The audit is only invariant *with* a build

The audit is not a pure text walk. `tools/audit_repository.py` ends by iterating
`(ROOT / 'dist').glob('*')` and inspecting every member of the built wheel and
sdist for excluded file types, private spool files, JSONL traces and publication
patterns. Run without a build, that loop iterates over nothing and the check passes
having examined no packaged content at all — a quiet reduction, which is exactly
what this campaign must not introduce.

The shared job therefore builds the archives itself (`python -m build`) immediately
before the audit, and a regression test asserts both that the step exists and that
it precedes the audit. The archive-content check now inspects the Linux-built
`py3-none-any` wheel and sdist; every leg still builds, installs and import-checks
its own wheel (§4), so platform packaging qualification is unchanged. The archive
check is a member-and-content check, not a byte-identity check: it asserts which
files are packaged and what is inside them, which is a property of the source tree
and `MANIFEST.in` rather than of the platform that zipped them.

## 4. Why the other candidates did not move

The roadmap's Phase 1a′ row bundled wheel build, install, import check, observer
tests, MCP stdio tests and deployment tests into the "OS-independent" subset. Read
against the code, that bundle is not correct, and the assignment requires the
verification rather than the assumption. Each refusal below has a concrete reason.

### 4.1 Wheel building, installation and import qualification

Explicitly preserved by the assignment (objective item 4) and by the plan row
"Keep platform-specific installation, packaging and import checks on both operating
systems". A build is a platform-observable act and a Windows install behaves
differently: `tools/install_wheel.py` runs `pip install --force-reinstall`, Windows
uses copy-mode virtual environments rather than symlinks, and the hosted build step
costs 23.9–25.1 s against 7.4–7.9 s on Ubuntu. `tools/check_install.py` even
branches on `sys.platform == 'win32'` when it resolves CLI entry points. All four
contexts keep all three steps.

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
right-hand columns in §2; the `changes` job is 2–3 s per run and is not in the
table.

All eight sampled runs selected the full portable suite, so this reference
establishes the **full-selection** cost only. The site-only path was not observed in
any of them and no site-only figure is claimed.

### 5.2 What the change removes (measured step means)

Summed hosted step means for the three checks that leave the matrix:

| Leg | REUSE | Ruff | Audit | Removed |
| --- | --- | --- | --- | --- |
| Ubuntu 3.13 | 2.1 | 0.1 | 4.2 | 6.4 s |
| Ubuntu 3.14 | 2.8 | 0.0 | 4.6 | 7.4 s |
| Windows 3.13 | 2.4 | 0.8 | 6.4 | 9.6 s |
| Windows 3.14 | 2.5 | 0.2 | 5.6 | 8.3 s |
| **All four legs** | | | | **31.7 s** |

Each leg also stops installing Ruff, but **not REUSE**. The first version of this
section projected an install shrink from resolving 17 distributions down to 5; the
independent review (§11) found that the portable suite itself invokes `python -m
reuse lint` — the Supervisor checkpoint validation runs it as an external procedure
on the controller interpreter — so REUSE is a test dependency of all four legs and
has been restored to every leg. What remains is dropping Ruff alone, one wheel out
of the set, which sits inside the noise of the hosted install step (means 4.5–5.1 s
on Ubuntu, 9.5–10.2 s on Windows; the post-change Ubuntu step measured 5 s with the
build backend alone). **No install saving is claimed.**

| Removal | Status |
| --- | --- |
| Three checks, four legs | 31.7 s, from the measured per-step means above |
| Tool-install shrink, four legs | **withdrawn**: REUSE is a test dependency and stays installed |
| **Total removed from the matrix** | **31.7 s ≈ 0.53 runner min** |

### 5.3 What the change adds (measured)

The shared job has run hosted, so this is a measurement rather than a projection.
Run [`46621613576`](https://github.com/smartyhall/deskmate-formats/actions/runs/46621613576),
job `invariant checks (Linux)`, `09:57:00`–`09:57:31Z`:

| Shared-job step | Measured |
| --- | --- |
| Set up job, checkout, setup-python, post-job steps | 2 + 3 + 0 + 2 |
| Download and validate the manifest, record the allocation | 0 + 1 + 0 |
| Install invariant check tools | 5 |
| Build archives for the audit | 9 |
| REUSE, Ruff, audit | 2 + 0 + 5 |
| **Total** | **31 s ≈ 0.52 runner min** |

The archive build is not optional. `tools/audit_repository.py` ends with
`for path in (ROOT / 'dist').glob('*')`, so an audit without a build inspects no
packaged content at all and still reports success; the 9 s is the price of a real
archive check on a machine that did not otherwise need `dist/`.

### 5.4 Net: a negative result

**Aggregate runner minutes: 31.7 s removed − 31 s added ≈ 0.7 s ≈ 0.01 runner
minutes** per full-selection pull request, against the 33.28 runner-minute baseline.
That is 0.02% of aggregate runner cost, and far inside the spread of one Windows leg
in the reference sample (648–932 s). **There is no measurable aggregate saving.**

**Elapsed time: +21 to +25 s.** The shared job is a *sequential* prerequisite. The
four legs started at `09:57:33`, immediately after `invariant checks (Linux)`
finished at `09:57:31`; the previous workflow started them as soon as `changes`
succeeded, about 35 s earlier. Every leg's start moves later by the shared job's
31 s and earlier by only the 6.4–9.6 s it no longer runs. An earlier draft of this
report claimed elapsed time would change by zero because a ~24 s shared job was
"nowhere near the critical path"; that was wrong — a prerequisite is on the
critical path by definition, however short it is (§11).

On a **site-only** diff the legs skip a ~2.5 s lint but still install REUSE, and the
shared job still costs its full 31 s, so that path is a loss on both measures.
Unmeasured (§5.1), but bounded by the same arithmetic.

**Recommendation: do not merge.** Measured, the change is a wash on aggregate runner
minutes and a regression on elapsed time, in exchange for a fifth job, a schema-2
allocation contract and roughly two hundred lines of new validation and tests. The
roadmap's 1.5–2 runner-minute projection assumed wheel build, installation, import
checks, the observer suite, the MCP suite and the deployment suite could move as
well; §4 shows they cannot, and once only REUSE, Ruff and the audit move, the
remaining 31.7 s cannot pay for a 31 s Ubuntu job. This is a negative result; §11
records the corrections that produced it and recommends withdrawal of the change
rather than forcing it through.

### 5.5 Reproducible before/after procedure for independent hosted qualification

Any hosted comparison must satisfy the baseline's protocol (§8 of
`ci-performance-baseline-001-20261129.md`). Concretely, for this change:

1. **Hold the variables.** Same pull request, same runner labels and images, same
   Python patch versions. The only difference between the two arms is this
   workflow revision; the base arm is `22316785f39c67aa73363ac4ab5206d8e18b14fa`.
2. **Sample enough legs.** Both arms need at least four full-selection runs per
   matrix cell, because the observed Windows leg spread is 648–932 s in §5.1 and the
   effect being measured is ~20–30 s. A single pair cannot resolve it.
3. **Report three quantities separately**: queue delay (run created → started, plus
   per-job start latency), execution time (run and job), and **aggregate runner
   minutes**. Never present one as another. The measured result (§5.4) is a change
   in neither quantity, so a re-run should reproduce a wash inside its own spread
   rather than a saving.
4. **Reconcile identity and outcomes.** On both arms record `discover -s
   tests/portable` module count, executed count, skips and failures. At this
   revision a full selection names **159** portable modules; a site-only selection
   records the same 159 as omitted. Both arms must show the same test outcomes.
5. **Confirm the moved checks ran once.** In the after arm, `License declarations
   (REUSE)`, `Static analysis` and `Audit repository content` must each appear once,
   in `invariant checks (Linux)`, and the audit's JSON summary must still report
   non-zero `source_files_checked` and both archive checks — a green audit with an
   empty `dist/` is the failure mode §3.2 exists to prevent.
6. **Confirm the gate is live.** Before quoting any saving, run one after-arm
   commit that makes the shared job fail (for example a missing sidecar) and confirm
   all four required contexts report failure rather than being skipped.
7. **Label every figure** `measured`, `projected` or `hypothesis`, and do not sum
   this change's effect with the concurrency or routing phases.

## 6. Implementation

### 6.1 The shared job

`.github/workflows/ci.yml` gains one job, `invariants`, named `invariant checks
(Linux)` on `ubuntu-latest`. Three properties are deliberate:

- **It is not a required context.** The name is deliberately unlike
  `{os} / Python {version}` so it cannot be confused with one of the four, and a
  regression test asserts it is not in `REQUIRED_CONTEXTS`.
- **It validates the same manifest from the same gating output** as the matrix
  job, so it cannot qualify a selection the matrix will not run.
- **It is fail-closed on its own prerequisite**: `needs: changes`, `if: always()`,
  and a first step that fails unless `needs.changes.result == 'success'`.

It runs `python -m pip install build ruff "reuse[charset-normalizer]"`, builds the
archives, then REUSE (unconditional), Ruff and the repository audit (both gated on
the validated portable selection).

### 6.2 The required contexts

The matrix job keeps its literal name, its matrix, and every platform step, and
changes in three ways:

```yaml
  portable:
    needs: [changes, invariants]
    if: ${{ always() }}
```

with a first step that fails the job when **either** prerequisite is not
`success`:

```yaml
      - name: Require successful qualification prerequisites
        if: ${{ needs.changes.result != 'success' || needs.invariants.result != 'success' }}
        run: |
          echo "::error title=Unqualified prerequisite::..."
          exit 1
```

`!= 'success'` rather than an equality test against each failure name is
intentional: failure, cancellation, skip and any future result name all satisfy it,
and a required context can never be *skipped* into looking satisfied. The gate step
has no `continue-on-error`, asserted by test, and the test pins the complete
condition rather than its two halves: weakening `||` to `&&` would skip the gate when
only one prerequisite failed, and a mutation control requires the assertion to catch
that (§11.2).

The install step is the other change: `Install the build backend and the test
dependencies` installs `build "reuse[charset-normalizer]"`. REUSE stays because the
portable suite drives the Supervisor checkpoint validation, which runs the REUSE CLI
on the controller interpreter, so removing the check did not make the tool optional
(§11.1).

### 6.3 Required-context licensing for site-only changes

Licensing enforcement is preserved, through the dependency rather than through four
copies of the lint:

- REUSE remains **unconditional** in the shared job — it is not gated on the
  portable selection, so it runs for a site-only diff exactly as before;
- the shared job is a prerequisite of all four required contexts, and a shared
  failure fails each of them explicitly;
- the validator refuses any manifest whose `unconditional_checks` does not contain
  `reuse_lint`, or that moves licensing into the selection-gated set, so the
  exemption cannot be created by editing the manifest either.

On a site-only diff the required context now does checkout, Python setup, artifact
download, validation and then nothing. The printed message says so, and still names
what `reference-preview` does and does not run.

### 6.4 Manifest schema version 2

`tools/ci_scope.py` bumps `SCHEMA_VERSION` to `2` and adds `check_allocation`:

```json
"check_allocation": {
  "shared_invariant_job": {
    "id": "invariants", "name": "invariant checks (Linux)", "runner": "ubuntu-latest",
    "depends_on": ["changes"],
    "allocated_checks": ["reuse_lint", "static_analysis", "repository_audit"],
    "unconditional_checks": ["reuse_lint"],
    "selection_gated_checks": ["static_analysis", "repository_audit"],
    "active_checks": ["reuse_lint", "static_analysis", "repository_audit"]
  },
  "required_contexts": {
    "depends_on": ["changes", "invariants"],
    "inherited_checks": ["reuse_lint", "static_analysis", "repository_audit"],
    "platform_checks": ["manifest_validation", "wheel_build", "wheel_install",
                       "import_and_entry_points", "portable_suite",
                       "observer_tests_without_image", "deployment_portability_tests",
                       "mcp_stdio_integration"],
    "active_platform_checks": ["... same, or \"manifest_validation\" alone when site-only ..."],
    "contexts": {
      "ubuntu-latest / Python 3.13": {
        "runner": "ubuntu-latest", "python": "3.13",
        "depends_on": ["changes", "invariants"],
        "inherits_shared_checks": ["reuse_lint", "static_analysis", "repository_audit"],
        "platform_checks": ["..."], "active_platform_checks": ["..."]
      }
    }
  }
}
```

That is the machine-readable answer to "which shared results does each required
context depend on". The schema bump is itself fail-closed: a stale version-1 manifest now
fails validation instead of being read under the new rules.

### 6.5 New validator rules

`validate_manifest` extends to reject a manifest that:

- has no `check_allocation`, or a `shared_invariant_job` whose id, name, runner or
  prerequisite is not the committed one — including a shared name that collides
  with a required context;
- gives the shared job anything other than exactly the three invariant checks, or
  moves `wheel_build`/`wheel_install`/`import_and_entry_points` into it;
- fails to partition `allocated_checks` between the unconditional and
  selection-gated sets, or makes `reuse_lint` selection-gated;
- records `active_checks` that disagree with the selection (§6.4 shows the two
  legal values);
-   omits a required context, or lists a context whose runner/interpreter disagree
  with the matrix, or whose `depends_on` drops the shared job, or whose
  `inherits_shared_checks` drops one of the three;
- duplicates an invariant check inside a required context, or gives a context fewer
  than the guarded platform checks;
- claims platform checks in a required context for a site-only selection, or fewer
  than all of them for a full selection.

The coordinated case matters most: a manifest that *consistently* moves the audit
back into the four contexts passes every pre-existing rule, and only the allocation
contract can see it. That case is a test.

### 6.6 Preserved from CI-OPT-002

Verified unchanged by the existing tests, which all still pass: the event-aware
concurrency expression in both workflows, the fail-closed selection validation and
republished outputs, the nightly `schedule` and the manual `full` dispatch input,
the four literal required-context names, the matrix, the pinned artifact actions
and `if-no-files-found: error`.

## 7. Verification performed

All checks ran locally and offline. No workflow was dispatched, no pull request was
created for measurement and no `main` push was manufactured.

| Check | Result |
| --- | --- |
| `python -m unittest tests.portable.test_ci_scope` | 6 tests, OK |
| `python -m unittest tests.portable.test_ci_selection_manifest` | 47 tests, OK |
| `python -m unittest tests.portable.test_ci_workflows` | 16 tests, OK |
| `python -m unittest tests.portable.test_ci_invariant_allocation` | 38 tests, OK |
| All four CI modules together | 107 tests, OK |
| The four Supervisor tests that failed on all four hosted legs (§11.1) | pass locally at this head with REUSE installed |
| `python -m ruff check src tests/portable tools` | all checks passed |
| Workflow YAML parsed with `js-yaml` (installed into a temporary directory outside the project; still not a project dependency) | three jobs `changes`, `invariants`, `portable`; `invariants` = 11 steps on `ubuntu-latest` with `needs: changes`; `portable` = 18 steps with `needs: [changes, invariants]`, unchanged matrix and name; gate `if:` and the install step's `run:` read back from the parsed document |
| CLI classification and validation, full selection | schema 2; shared job active checks = all three; contexts depend on `[changes, invariants]`; exit 0 with `portable=true` |
| CLI classification and validation, site-only selection | schema 2; shared active checks = `[reuse_lint]`; context active platform checks = `[manifest_validation]`; exit 0 with `portable=false` |
| CLI, missing gating output | exit 1, `EXPECTED_PORTABLE is missing or empty` |
| CLI, gated value disagreeing with the manifest | exit 1, `disagrees with the value the workflow gated on` |
| CLI, a context that drops the shared dependency | exit 1, `must depend on the shared invariant checks` |
| CLI, no allocation at all | exit 1, `check_allocation is missing or not an object` |
| Local cold-cache `pip install` comparison (Windows, two fresh venvs) | 26.8 s / 17 distributions for `build ruff reuse[charset-normalizer]` vs 3.8 s / 5 for `build` alone; the retained install (`build`, `reuse[charset-normalizer]`) resolves **15**, so this comparison no longer supports an install saving (§5.2) |

Test coverage of the new contract, all deterministic and offline:

| Area | Cases |
| --- | --- |
| Structure (valid qualification) | shared job runner, name, prerequisite; only the shared job runs the three checks; the four contexts keep all eight platform steps and specifically build, install and import-check; the shared job builds before auditing |
| Failed prerequisites | `always()`, both `!= 'success'` terms, no success-equality gate for either, `exit 1`, no `continue-on-error` |
| Missing results | allocation absent; required context absent; context `depends_on` without the shared job; the aggregate `depends_on` narrowed to `changes`; context with a different runner/interpreter |
| Inconsistent selections | platform check moved into the shared job; invariant check moved back into a context; shared check dropped from a context's inheritance; licensing made selection-gated; check lists not partitioning; context giving up a guarded platform check; full selection with a reduced platform set; and the fully self-consistent rerouting case of §6.5 |

## 8. Event-level behaviour that must await hosted qualification

These are properties of GitHub Actions and are deliberately **not** claimed as
observed. No disposable pull request, `main` push or dispatch was created.

1. **The shared job blocks a merge.** A commit that fails REUSE, Ruff or the audit
   produces a failing `invariant checks (Linux)` and four failing required contexts,
   not four skipped ones.
2. **Artifact plumbing for a fifth consumer.** `ci-selection-manifest` is now
downloaded by five jobs under `permissions: contents: read`.
3. **Site-only licensing still reports through a required context.** A site-only
   pull request with one image sidecar removed fails all four required contexts via
   the shared job.
4. **No collision with the four protected names.** Branch protection records four
   contexts and no more; the new job name is not one of them.
5. **Aggregate runner minutes.** Answered for the flow itself, not for a merge
   decision: §5.4 is measured from the shared job's hosted duration and the
   pre-change step means, and it is a wash. The procedure in §5.5 remains the way
   to confirm it end to end.

## 9. Limitations

- Hosted behaviour of the new wiring is unverified by construction (§8).
- §5.4's figures are composed rather than end-to-end: the removed work and the
  shared job's 31 s are measured hosted durations, but their difference is not a
  measured before/after pair of the same run. It must not be quoted as one.
- The pre-change reference contains only full-selection runs, so the site-only path
  is projected, not measured.
- The workflow contract tests read YAML as text with a small structural parser, not
  a parser library; the project has no YAML dependency. The structure was
  additionally confirmed once with an external parser (§7), which is not part of the
  suite.
- The archive-content audit now inspects Linux-built archives. Member-and-content
  equivalence is argued in §3.2 from the source tree and `MANIFEST.in`, not
  demonstrated byte-for-byte across platforms.
- The shared job pins Python 3.13 and is the only job that runs Ruff or the
  repository audit. **That coverage is removed, not deferred:** the nightly
  `schedule` runs this same workflow, whose 3.14 legs no longer run either check, so
  a regression visible only on 3.14 has no detection path here. The first version of
  this report claimed the nightly matrix would catch it; the independent review
  found that unsupported (§11.2).
- REUSE is now both a shared check and a per-leg test dependency, so the shared job
  does not remove the REUSE installation from the matrix — only its execution.
  §5.2 states the consequence: no install saving.
- No emulator was launched and no local performance benchmark was run.

## 10. Handoff

- **Base:** `22316785f39c67aa73363ac4ab5206d8e18b14fa` (verified equal to `origin/main`
  at campaign start).
- **Branch:** `freebuff/consolidating-os-independent-ci-invariants`, no worktree
  shared with another campaign.
- **Scope:** `.github/workflows/ci.yml`, `tools/ci_scope.py`, three CI test modules,
  one new test module, its sidecar, this report, the evidence summary and the usage
  receipt. No ruleset, timeout, supported interpreter, platform or publication file
  changed.
- **Checks:** §7, all passing locally. Hosted results belong to the integration
  reviewer (§8).
- **Advisory review:** to be requested per the CodeRabbit procedure; nothing here is
  evidence of a completed review.
- **Merge authority:** not claimed. This producing campaign does not approve or merge
  its own pull request.
- **Recommendation:** withdrawal (§11.4). The PR carries the negative result; it is
  not proposed for merge.

## 11. Independent-review corrections and the measured outcome

An independent review of head `9eb8a05` (PR #264) found a hosted failure, six
advisory findings and a modelling error. All are addressed here; this section records
the dispositions so the next reviewer can check them rather than re-derive them.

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
interrupts. This change had narrowed the matrix install step to `python -m pip
install build`, and the base workflow's `Install build and static analysis tools` was
what made `python -m reuse` importable on the runner. Removing the *check* also
removed the *tool* its tests need.

**Reproduction, controlled.** In a bare virtual environment `python -m reuse lint`
exits 1 with `No module named reuse`; with REUSE installed the same command reports
the tree compliant. Re-running the four tests locally at this head with REUSE present
passes (§7). The hosted receipts are the end-to-end evidence; the local run qualifies
the fixed state.

**Fix.** The matrix step is now `Install the build backend and the test dependencies`
and installs `build "reuse[charset-normalizer]"`, with a comment saying why and two
regression tests: `test_each_leg_installs_the_reuse_cli_its_tests_invoke` fails if the
dependency is dropped again, and
`test_the_portable_suite_still_depends_on_the_reuse_cli` pins the Supervisor call
sites that justify it. Ruff has no such caller and stays out of the matrix. **No test
assertion and no validation contract was weakened or removed**; the four failing
tests are unchanged.

**The consequence is the negative result.** Restoring REUSE removes the projected
install saving (§5.2), which is what turns the 0.34–0.55 runner-minute projection
into the ~0 measured in §5.4.

### 11.2 The advisory findings

| Finding | Disposition |
| --- | --- |
| The evidence record claimed a 3.14-only lint regression would surface on the nightly matrix | **Corrected**: the shared job is the only Ruff and audit runner and pins 3.13, and the nightly schedule runs the same workflow, so that coverage is removed rather than deferred (evidence `limitations`, §9) |
| The elapsed-time model ignored the sequential shared prerequisite | **Corrected and recomputed**: the legs start only after the shared job (measured `09:57:31` → `09:57:33`), so elapsed time is +21 to +25 s, not zero (§5.4) |
| The report claimed nightly qualification would restore 3.14 lint and audit coverage | **Removed**: same correction as the first row; no nightly path exists |
| Substring assertions on the prerequisite gate pass when the OR is weakened to AND | **Fixed with a mutation control**: both modules assert the complete condition on the named step, and `test_gate_assertion_rejects_a_weakened_conjunction` rewrites the operator, shows the old substring assertions still hold, and requires the full-condition assertion to fail |
| `_validate_allocation` accepted checks declared unconditional but inactive | **Fixed**: every `unconditional_checks` entry must appear in `active_checks`, with `test_an_unconditional_check_must_also_be_active` |
| The platform-check inventory could be trimmed in the declaration and the active list together | **Fixed at both levels**: the aggregate and each context's `platform_checks` must equal `PLATFORM_CHECKS` exactly, one regression test per level. The automated prompt suggested *accepting* a reduced platform list for a full selection; that contradicts the objective, so the stricter reading was implemented |

### 11.3 Does a Linux-only audit preserve the original publication checks?

Partly, and the residue is one more reason not to merge.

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
symlink, a stray build directory — was previously caught on the Windows legs and is
now not observed on Windows at all. That equivalence is argued from the
configuration, not demonstrated byte-for-byte, because the two arms' archives were
not retained. The accurate claim is therefore not "the Windows publication check is
preserved" but "the content rules are platform-independent, and the Windows-built
inventory is no longer checked".

### 11.4 Recommendation

Withdraw. The measured aggregate change is ~0.01 runner minutes (inside noise), the
critical path grows by 21–25 s, and a fifth job, a schema-2 allocation contract, its
validation and 38 regression tests do not buy anything measurable while the
Windows-built archive inventory stops being audited. The correct outcome is a
documented negative result — this section — and closure of PR #264 without merge.

Nothing here argues for skipping the checks it moved: REUSE, Ruff and the audit all
still run, exactly once, in `invariant checks (Linux)`. They simply cost as much as
they save, and §5.4 says so.

CI-OPT-003 is not started in this pull request and is not implied by this document.
