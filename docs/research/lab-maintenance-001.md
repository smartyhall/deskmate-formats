# Laboratory maintenance 001 — installed controller reconciliation and qualification

Campaign: `lab-maintenance-001`, branch
`freebuff/lab-maintenance-001-controller-reconciliation`, base commit `552e9dc`.

This record reconciles the shared installed DeskMate laboratory controller with the
reviewed repository source, qualifies the replacement offline, and proposes the two
narrow changes that keep the discrepancy from recurring. **The shared installation
was replaced.** No emulator was launched, no reservation was taken or released, and
no sealed baseline was touched.

## 1. What was wrong

PRs [#279](https://github.com/smartyhall/deskmate-formats/pull/279) and
[#281](https://github.com/smartyhall/deskmate-formats/pull/281) independently found
the installed `lab/launch.py` and `lab/launcher.py` byte-identical to the revision
**before** the corrections merged in PR
[#276](https://github.com/smartyhall/deskmate-formats/pull/276), on a base commit
that already contained them. A campaign therefore met the `registry_dir` defect that
#276 had fixed, in code that was supposed to contain the fix.

This campaign confirms it and adds one detail neither PR recorded: the stale
installation matched **no** single commit on `main`.

## 2. Phase A — inventory, before any change

| Item | Observed |
| --- | --- |
| Console entry point | `…\Python313\Scripts\deskmate-lab.exe`, one copy on `PATH` |
| Owning interpreter | `…\Python313\python.exe`, CPython 3.13.17 |
| Package | `…\Python313\Lib\site-packages\deskmate_formats`, version `0.1.0.dev0` |
| Installer | `pip`; one entry point, `deskmate-lab = deskmate_formats.lab.cli:main` |
| Recorded wheel hash | `88dfbbb1…99bdba`, from a `dist/` directory of a provider worktree, built 2026-12-02 04:17 |
| Other installations | none: no copy in the per-user roaming `site-packages`, none in `WindowsApps` |

The recorded wheel is still present in that worktree and hashes to `88dfbbb1…99bdba`,
so the installed bytes are that wheel's bytes — the provenance chain is closed.

### Module identity before the change

| Module | Installed digest | Matches |
| --- | --- | --- |
| `__init__.py` | `eb935f34…4435fe9d` | `main` |
| `capacity.py` | `5017e07c…4651d49` | `main` |
| `cli.py` | `8bd8722b…b0f3607` | `main` |
| `launch.py` | `cc8fde60…cde23ae49` | `bd0198b` — **before** #276 |
| `launcher.py` | `cc8699da…546c987e` | `bd0198b` — **before** #276 |
| `resources.py` | `ff5cc2ae…03df4cec` | neither `bd0198b` nor `main` |

The installation digest over those six modules was
`fef76a16d846dd07d95b91f9fbea571821b27d577ac776e149e604ee3ece2092`.

So two modules were one merge behind, and a third was a third revision again: the
wheel was built from a campaign worktree, not from a `main` commit. Two conclusions
follow for recurrence prevention. A version string cannot detect this. Neither can a
single file comparison: the identity has to cover every module that decides how a
launch behaves.

### Coordination state

`deskmate-lab list` and `deskmate-lab diagnose` on the default registry reported two
registered campaigns (`fr07c-express-catalogue`, `telecom-008`), one unrevoked
controller each, **zero** reservations, **zero** instances, **zero** live leases,
zero stale resources, and a concurrency limit of 3. The registry is a claim, not a
process table, so it was checked separately: a process query found **no** `86Box.exe`
process. The two observations agree, and each is recorded as what it is.

Replacement was therefore safe: nothing was starting, running or uncertain, and no
campaign held a resource. Had either observation been inconclusive, the campaign
would have stopped before replacing anything.

## 3. Phase B — reproducible replacement

- **Commit.** `552e9dc`, the reviewed `main` head, fetched at the start of the
  campaign.
- **Source export.** `git archive 552e9dc`, so the build tree is the commit and not a
  working copy with local edits.
- **Isolated environment.** A virtual environment on the system temp volume, same
  CPython 3.13.17, with `python -m build --wheel --no-isolation`. No build tool was
  added to the shared interpreter.
- **Wheel.** `deskmate_formats-0.1.0.dev0-py3-none-any.whl`, SHA-256
  `697e8e7833cd82f98f0169a916190f5e0105757d2985f96d77a2c1f02ed0bb4e`, 318 members.
  Every `lab` member was compared with `git show 552e9dc:src/…` before installing;
  all six matched.
- **Rollback copy.** The previous package tree, distribution metadata, console script
  and the original wheel (`88dfbbb1…99bdba`) were copied to a private evidence
  directory with a SHA-256 manifest of 323 files, outside Git.
- **Install.** `python -m pip install --no-deps --force-reinstall --no-index <wheel>`
  with the interpreter that owns the console script. No module was copied by hand.

### Module identity after the change

All six now match `552e9dc`: `launch.py` `e8b09adb…cdf5921`, `launcher.py`
`ac3e46e0…949bddf3`, `resources.py` `bae98720…22b1784`, and the unchanged three as
above. The installation digest is
`a38bacf538e6da485a6a9f21452d16ea5d93f44c6c7f47b4d9a8ba660e9895ce`, identical to
the digest of the reviewed source.

The installer recorded the new wheel hash `697e8e78…d0bb4e`, and
`deskmate-lab launcher` resolves `deskmate_formats/lab/launcher.py` inside
`site-packages` with digest `ac3e46e0…949bddf3`. No stale alternate installation
shadows the entry point.

## 4. Phase C — offline qualification

Run with the installed package, not the checkout: a full export of `552e9dc` with
`src/` removed, `PYTHONPATH` unset, so every import and every subprocess resolved the
installed controller.

| Dimension | Result |
| --- | --- |
| Portable laboratory suite | **15/15 passed**, including both #276 regressions |
| Default registry-directory resolution | passed — `test_launch_resolves_the_default_registry_for_the_launcher_command` |
| Transient transport retry | passed — `test_readiness_retries_a_transient_transport_timeout` |
| Launcher identification | `deskmate-lab launcher` reports the packaged file and `ac3e46e0…`, matching the reviewed source |
| Registry and controller CLI integration | passed — reservations, cross-controller refusals, both registry-contention paths, shutdown refusal |
| Entry-point consistency | one `deskmate-lab` entry point, `…lab.cli:main`; one script on `PATH`; `direct_url.json` records the new wheel |
| Rollback viability | the preserved wheel installs into a clean virtual environment and reproduces `fef76a16…` exactly |
| Live emulator | **not run** — the installation is qualified offline, as instructed |

One first attempt failed a single test and the cause is recorded rather than hidden:
it ran from a synthetic directory that lacked `tools/86box_launch.py`, so the test
that invokes the checkout compatibility entry point could not find it. That is a
layout artifact of the measurement, not a controller defect; the export-based run
above is the qualification.

The rollback check has a consequence worth stating plainly: restoring the preserved
wheel restores the stale controller too, `cc8699da…` launcher included. A rollback
reverts the fix, so it is a recovery step and not a safe resting state.

## 5. Phase D — branch identity

### Why the registry refused `freebuff/format-FR01B-filer-writer-expansion`

The registry validates a campaign branch against a lowercase pattern
(`[a-z0-9][a-z0-9/_-]{0,127}`). The branch carries `F`, `R` and `B`, so registration
was refused with `invalid campaign branch`, PR #279 could not register a campaign at
all, and no reservation could be taken.

The pattern's caution is reasonable for identifiers that become paths or are compared
as identities. A branch is neither: it is stored as attribution text and printed by
the sanitized listing. Git branch names legitimately carry uppercase, and the real
branch does.

### The proposal

Case is admitted in the branch pattern only. Every other constraint is unchanged: no
leading separator, no whitespace, no other punctuation, the same 128-character bound.
The campaign, controller, instance-name and label patterns still refuse uppercase,
because two spellings of one identifier are a collision risk and a branch is not an
identifier.

Regression coverage in `tests/portable/test_lab_cli.py`:

- `test_register_records_a_mixed_case_branch_verbatim` — the real branch registers,
  is stored verbatim and appears unchanged in the sanitized listing;
- `test_register_still_refuses_a_malformed_branch` — a leading separator, an embedded
  space, an over-length name and dots are still refused, and a mixed-case **campaign
  identity** is still refused.

Alternatives were considered and rejected. Registering a lowercase spelling would
record a branch that does not exist. Creating a Git alias branch would give one head
two names, and the registry record would then point at the alias rather than the
reviewed branch. No historical or active branch was renamed.

## 6. Phase D — installation provenance preflight

`deskmate-lab preflight` reports the installed controller's identity and compares it
with a source tree or an expected digest. It is implemented as
`deskmate_formats.lab.provenance`.

```console
deskmate-lab preflight                               # inventory only
deskmate-lab preflight --source <checkout>            # verify against a revision
deskmate-lab preflight --expect <installation-digest> # verify against a digest
```

The identity is the **whole installed package**: one SHA-256 for every `.py` module
in it, keyed by relative path, and one installation digest over those
(`package-tree-sha256-v1`).

Six laboratory modules were not enough, and section 11 records the review that found
it. A launch also runs `observer.process_health` (to establish that a process
stopped) and `supervisor.process_tree` (process-tree state), reached from
`lab.launch` and `lab.resources`, and a mixed installation with a current `lab` and
a stale copy of either reported a match. Walking the package cannot forget a module
that a later change adds.

`ok` is True only when every check passed. `verdict` says which kind of success it
is:

| `verdict` | Meaning |
| --- | --- |
| `verified` | the imported package is the installed controller, and a source tree or expected digest was compared and matched |
| `checkout` | the interpreter imported a source tree; that tree was compared, but it cannot qualify the installation a launch would run |
| `inventory-only` | the installed controller was read and compared with nothing |
| `failed` | a check failed, and the exit code is `3` |

An inventory-only success carries a `note` that says it compared nothing and does
not show a match with a reviewed revision. A green inventory is not proof of
currency, so the report says it rather than leaving the reader to infer it.

A checkout comparison carries the same warning in its own verdict. A source tree
always matches itself, so a green `--source` run proves the tree and not the
controller that a launch would run. The report names the installation the
distribution metadata records beside the checkout, and with `--source` it also says
which modules that installation differs in. Section 12 records why this distinction
was added and how to invoke the installed controller for verification.

The other checks:

- `modules_present` — every anchor module is installed, including the internal
dependencies a launch reaches.
- `entry_point` — `deskmate-lab` points at `deskmate_formats.lab.cli:main`.
- `origins_consistent` — each anchor module resolves inside the imported package,
and genuine wheel metadata records that same package directory. Four outcomes:
`installed` (they agree), `checkout` (the imported package is a source tree, either
outside the installation or described by build-tree or editable metadata; reported,
not failed, because it cannot shadow the installed controller), `ambiguous` (more
than one kind of metadata claims the imported package, so no single identity can be
named; fails) and `inconsistent` (the package is inside the installation but not
where its metadata says; fails). Section 13 records why metadata is classified
rather than trusted by first match.
- `no_shadow_installation` — no other installation precedes this one on the path,
including through an empty `sys.path` entry, which means the current directory.

`--source` names a stale module, a `missing` module (the reference has it, the
installation does not) and an `unexpected` module (the installation has it, the
reference cannot produce it) apart, and all three fail.

Exit codes: `0` every check passed, `3` the command worked and the installation is
the problem, `2` an ordinary CLI refusal. Folded into an ordinary failure, a
discrepancy would read as a bad argument.

Three choices are deliberate.

- **The package, not a version.** The stale installation had the same version as the
  reviewed one; only the contents differed. A version string cannot show that and
  neither can one file.
- **Precedence, not presence.** A copy *later* on the path cannot shadow the imported
  package. Failing on it would fail every developer run from a checkout and teach the
  reader to ignore the check.
- **Names and the scheme, not just contents.** A package that renames a module cannot
  produce the digest of one that has it, and the scheme name is in the payload, so a
  digest from an older inventory can never read as a match.

A wheel hash is recorded for provenance, but it is not the installation identity: the
build is not bit-reproducible, so the same source produces a different wheel hash.

### Limitation, stated rather than worked around

The controller installed in this campaign is `552e9dc`, which predates this command.
`deskmate-lab preflight` therefore becomes available on the shared installation only
after this change merges and the next controlled reinstall runs. Editing the install
to add the command now would have installed unreviewed code into the shared
controller, which is the defect this campaign exists to correct.

The same is true of this change's own three module edits: merging it makes the
installed `cli.py` and `resources.py` differ from `main` and adds `provenance.py`,
until the next controlled reinstall runs. That is expected and stated rather than
hidden — it is also the first case the preflight is meant to make visible.

## 7. Recurrence prevention, and its limit

Procedure for every controlled reinstall:

1. read `deskmate-lab list` and `deskmate-lab diagnose`; stop if a reservation,
   instance or stale resource exists, or if ownership is uncertain;
2. confirm independently that no `86Box.exe` process exists;
3. export the reviewed commit, build a wheel in an isolated environment, and compare
   every `lab` member with `git show <commit>:src/…` **before** installing;
4. copy the installed tree, metadata, console script and wheel to private storage with
   a SHA-256 manifest;
5. reinstall with the owning interpreter and `--no-deps --force-reinstall`; never copy
   modules into the installed package;
6. record the before and after installation digests, and qualify offline with the
   portable suite from a tree that has no `src/`.

The preflight now makes step 6 checkable before any launch. It is not enforced: no
reserve or launch path consults it. Making a launch refuse a mismatched digest would
change launch behaviour and its authority, which is a governance decision and not this
campaign's to take. Until then, the preflight is a procedure that a reviewer can
check, and recommendations are recorded in section 9.

## 8. Unresolved issues

- The preflight command is absent from the controller installed today; it ships with
  this change.
- Nothing forces a campaign to run the preflight. Adoption is procedural.
- The registry does not record which controller installation a reservation was taken
  with, so a receipt cannot yet show the installation digest that took it.
- The mixed-case branch rule does not help PR #279 until this change merges **and**
  the shared installation is replaced again. Until then that campaign must not
  register.
- Only one host and one interpreter were qualified. A second Python installation with
  its own `deskmate-lab` would be reported as a shadow candidate, not reconciled.
- The preserved rollback copy is private and is not a qualified research input; it is
  preservation, not evidence.

## 9. Recommendations for a separate decision

- Have `lab reserve` record the installed controller's installation digest in the
  reservation, so a receipt identifies the code that took it.
- Consider refusing `lab launch` when the running installation digest differs from the
  one recorded at reservation. This is a behaviour and authority change and needs its
  own review.

## 10. Evidence

Sanitized evidence: [`docs/evidence/lab-maintenance-001.json`](../evidence/lab-maintenance-001.json).
Use receipts: [completion](../evidence/agent-usage/freebuff-lab-maintenance-001-20261208-completion.json),
[checkout-verdict correction](../evidence/agent-usage/freebuff-lab-maintenance-001-20261210-review.json) and
[build-tree correction](../evidence/agent-usage/freebuff-lab-maintenance-001-20261212-review.json).

Private and outside Git: the rollback copy with its manifest, the built wheel, the
qualification trees, the controller token file and the registry contents.

## 11. Review revision — the identity covers the whole package

Independent review at head `0f74b48` held this change on its prevention tooling, and
Codex reported the same defect at `provenance.py:40` (P2): the installation digest
covered six laboratory modules, so a current `lab` package with a stale
`observer/process_health.py` or `supervisor/process_tree.py` matched both `--source`
and `--expect`. `lab.launch.shutdown` and `lab.resources` use
`observer.process_health.verify_process()` to establish that a process stopped, and
both reach `supervisor.process_tree`; a stale copy of either changes what a launch
does while the report says the installation matches.

What changed:

- **Whole-package identity.** Every `.py` module in the installed package, keyed by
  relative path, under scheme `package-tree-sha256-v1`: 146 modules for the
  installation made in Phase B. Walking the package replaces the hand-kept list, so a
  module added later cannot be left out of the identity.
- **Inventory and verification are distinct.** `verdict` is `verified`,
  `inventory-only` or `failed` (section 12 adds the non-qualifying `checkout`
  verdict). A bare inventory exits `0` and states in `note` that it compared
  nothing and does not show a match with a reviewed revision.
- **Missing and unexpected modules are named apart** from stale ones, in the report
  and in the exit code.
- **Origins and metadata are checked against one another.** `installed`, `checkout`
  and `inconsistent` are separate outcomes; only `inconsistent` fails.
- **An empty `sys.path` entry is the current directory** in position and shadow
  detection. Skipping it missed an installation that really does precede the imported
  one.

Measured by reading the installed tree with the new code, without installing anything:

| Tree | Modules | Installation digest |
| --- | --- | --- |
| Installed `552e9dc` (Phase B) | 146 | `8102324a59e944f4f05a0d81b126a63566b022e2bd5562b7f6af0751c9695163` |
| Branch at `d788a5f` | 147 | `9f872fbdcca827a5680c2c439977a0344896e3df04151219e1f4f58064a6a664` |

Compared with the installed tree, the branch differs in `lab/cli.py` and
`lab/resources.py` and adds `lab/provenance.py` — the three files this change ships.
Nothing was installed to produce that comparison. The divergence is the expected one,
and it is the first thing the next controlled reinstall reconciles.

The six-module digests in sections 2 and 3 stay exactly as measured: they are the
historical record of the replacement, and they are not comparable with a
`package-tree-sha256-v1` digest.

Regression coverage is `tests/portable/test_lab_provenance.py`, 21 tests: a stale
laboratory module, a stale internal dependency, a missing module, an unexpected
module, an inconsistent installation identity, an empty `sys.path` entry,
inventory-only versus verified, and the command-line exit codes. The branch-name rule
is unchanged: case is admitted in the branch pattern only, and
`test_register_still_refuses_a_malformed_branch` still refuses a mixed-case campaign
identity and a malformed branch.

This revision is not installed. The shared controller stays at `552e9dc`, and the
preflight reaches it only after this change merges and a second controlled reinstall
runs.

## 12. Final review revision — a checkout is not verification

Integration review of `d788a5f` on 2026-12-08 accepted the whole-package identity and
raised two defects. Both are corrected here, and the branch is reconciled with
`origin/main` at `c2be275`, which preserves the reviewed artifact-action migration from
PR #283.

### 12.1 The hosted test asserted more than the privacy contract

Both Ubuntu matrix contexts failed
`test_preflight_cli_reports_an_inventory_and_says_so`. The test asserted that the
temporary directory root does not appear in the report. The synthetic installation
lives beneath that directory on purpose, so the report's `package`, `interpreter` and
module-origin paths legitimately contain it. The assertion was wrong, not the report.

The test now asserts the absence of the actual private locator: the registry directory
that `DESKMATE_LAB_REGISTRY` names. A separate test writes a `direct_url.json` whose
`url` is a private wheel location, then checks that the preflight reports the recorded
wheel hash and never the location. The privacy contract is unchanged: only the wheel
hash is read from that file, and it never enters the report.

### 12.2 A matching checkout could qualify a stale installation

At `d788a5f`, a `PYTHONPATH=src` run that imported the checkout and compared it with
that same checkout received `verified`. The origin check called that outcome
`checkout` and treated it as acceptable, so a developer tree could qualify the
controller while the installed distribution was stale.

There are now four verdicts, and only one qualifies the installation:

| `verdict` | Qualifies the installed controller | Meaning |
| --- | --- | --- |
| `verified` | yes | the imported package is the installed controller, and the source or expected digest matched |
| `checkout` | no | the interpreter imported a source tree, which can only prove itself |
| `inventory-only` | no | the installed controller was read and compared with nothing |
| `failed` | no | a check failed |

When the origin is a checkout, the report now also digests the package directory that
the distribution metadata records, and with `--source` it compares that installation
with the source. A regression test builds a synthetic installation, makes one
installed dependency stale, and runs the matching checkout beside it: the verdict is
`checkout`, `installed.matches` is false, and the note names
`observer/process_health.py` as the difference. The result cannot qualify the
installation.

### 12.3 Invoking it against the installed controller

A campaign that verifies the installed controller must not import the checkout. Run the
installed interpreter from a directory that is not a checkout, with `PYTHONPATH`
cleared; `-I` also ignores `PYTHONPATH` and the user site directory:

```console
cd <a directory that is not a checkout>
python -I -m deskmate_formats.lab.cli preflight --source <reviewed checkout>
```

Expect `verdict: verified` and `origins.kind: installed`. If the run imports a
checkout, the verdict is `checkout` and the command says so, whatever the comparison
found. `python -m deskmate_formats.lab.cli` without `-I` is only reliable when no
`PYTHONPATH` entry reaches a source tree.

### 12.4 The next controlled reinstall

Nothing in this revision is installed. The shared controller stays at `552e9dc`, and this
revision must not be installed into it before merge and independent review. After merge,
the Phase B procedure in section 7 repeats unchanged: inspect the registry and process
table, export the reviewed `main` commit, build a wheel in isolation, compare every
installed member with `git show`, preserve a rollback copy, reinstall with
`--no-deps --force-reinstall`, and qualify offline.

Two digests must be kept apart in the receipt:

- the **reviewed installation digest** measured by the new controller after reinstall,
  with `--source <reviewed checkout>`; this is the identity a campaign records;
- its **own working checkout digest**, which the same command reports when it imports a
  checkout, with verdict `checkout`; this is not an installation identity and must not
  be recorded as one.

The reinstall receipt records the reviewed commit, wheel hash, installation digest,
`origins.kind: installed`, and the preflight's full check list. Until that receipt
exists, every campaign records the installed controller as `552e9dc`, which is the
preflight-less control.

### 12.5 Verification of this revision

`PYTHONPATH=src python -m unittest tests.portable.test_lab_cli
tests.portable.test_lab_provenance tests.portable.test_86box_launch` — 45 passed.
`test_lab_provenance` has 23 tests, including the two new controls above. Ruff,
`reuse lint` (2,627 files) and `tools/audit_repository.py` also pass. No emulator ran,
no reservation was taken or released, and no module was installed into the shared
controller.

Measured by reading both trees with this revision's code, without installing anything:

| Tree | Modules | Installation digest |
| --- | --- | --- |
| Installed `552e9dc` | 146 | `8102324a59e944f4f05a0d81b126a63566b022e2bd5562b7f6af0751c9695163` |
| This branch, including the verdict correction | 147 | `63e3cb9f3713433b66e88426210ea7551cdc2549f70f65e2ca9013d2277a735a` |

The installed tree differs in `lab/cli.py` and `lab/resources.py` and lacks
`lab/provenance.py`; nothing else differs. The branch digest changed from `9f872fbd…`
because `lab/provenance.py` changed again; the scheme value is unchanged, so the two
are comparable and the difference is the correction itself.

## 13. Second review revision — build-tree metadata is not an installation

Independent review of `b12add2` on 2026-12-12 reported that all four required hosted
matrix contexts fail the same four checkout-verdict tests, and named the mechanism:
`python -m build` creates `src/deskmate_formats.egg-info` before the portable suite
runs, so checkout-generated metadata can answer for the installation. Both the hosted
layout and that metadata defect were reproduced locally, and both are corrected here.

### 13.1 The hosted layout imports the installed wheel, not the checkout

The hosted job builds the wheel, installs it with `tools/install_wheel.py`, and runs
`python -m unittest discover -s tests/portable` from the repository root with no
`PYTHONPATH`. The suite therefore imports the installed wheel, and the four tests
still asserted `verdict: checkout`. Rebuilt here as `git archive` → `python -m build`
→ `pip install --target` → the same unittest command, they fail identically: three
report `verified` and one `inventory-only`. The tests were written for a checkout
they did not control.

### 13.2 A built checkout could answer for the installation

With `PYTHONPATH=src` in that built tree, `src/deskmate_formats.egg-info` comes first
on the path. On the pre-correction code, `importlib.metadata.distribution` returned
it, `locate_file("deskmate_formats")` was the imported package, and the report said
`verified` with `origins.kind: installed` — measured, not inferred. A local build
could therefore qualify the controller while the installed wheel was stale, which is
the defect the review predicted. The same built tree now reports `checkout`, with
`distribution.metadata_kind: source-tree`, `distribution.installed: false` and both
units listed: `source-tree` for the checkout and `wheel` for the installation behind
it.

### 13.3 Correction

Metadata is no longer a single first match:

- **Every reachable unit is enumerated** (`distribution.candidates`), because
  `importlib.metadata.distribution` returns only the first one on the path.
- **Each unit is classified**: `wheel` (a `.dist-info`, or a `RECORD` member),
  `editable` (`dir_info.editable` in `direct_url.json`) or `source-tree` (a
  `.egg-info`, or anything unclassified, which fails closed).
- **Only a wheel unit that records the imported package yields `installed`.** A
  build-tree or editable unit that names the imported package yields `checkout` and
  says which kind it read. `distribution.installed` is true only for a wheel unit.
- **Competing claims fail closed.** If more than one kind of unit claims the imported
  package, the origin is `ambiguous`, `origins_consistent` is false and the exit code
  is `3`, rather than one identity being preferred.
- **The stale-installation comparison uses a wheel unit only**, so a build tree can
  never be compared with itself and a stale installed wheel stays visible beside a
  matching checkout.

Origin kinds are now `installed`, `checkout`, `ambiguous` and `inconsistent`. The
whole-package identity, the stale/missing/unexpected module detection, the empty
`sys.path` handling, the mixed-case branch rule and the private-location protections
are unchanged.

### 13.4 Regressions

`tests/portable/test_lab_provenance.py` has 27 tests. New controls: metadata units
are classified apart; a build-tree claim cannot make a checkout installed; an
editable installation cannot qualify the controller; competing wheel and build-tree
claims for one package fail closed; and a genuine installed wheel still verifies.
The checkout tests no longer inherit whatever the test runner imported. Each runs the
command in a subprocess over a disposable built tree that contains `egg-info`, so the
same suite passes when the package comes from a checkout and when it comes from the
installed wheel.

### 13.5 Verification

The provenance module passes 27 tests in three layouts: an unbuilt checkout on
`PYTHONPATH`, a built checkout with `src/deskmate_formats.egg-info`, and the built
wheel installed with no `src` on the path. The focused three-module suite passes 49
tests. Ruff passes, `reuse lint` passes, and `tools/audit_repository.py` passes. No
emulator ran, no reservation was taken or released, and no module was installed into
the shared controller.

Measured by reading both trees with this revision's code, without installing anything:

| Tree | Modules | Installation digest |
| --- | --- | --- |
| Installed `552e9dc` | 146 | `8102324a59e944f4f05a0d81b126a63566b022e2bd5562b7f6af0751c9695163` |
| This branch | 147 | `e39042c59f71c5ae1f9a865f07414666cc79720f9c8072b88cc2c0a840d032c5` |

The installed tree differs in `lab/cli.py` and `lab/resources.py` and lacks
`lab/provenance.py`; nothing else differs. The branch digest changed from `63e3cb9f…`
because `lab/provenance.py` and the tests changed again; the scheme value is
unchanged, so the two are comparable.

The next controlled reinstall is unchanged from section 12.4, and the reviewed
installation digest is the one measured *after* that reinstall, from the installed
interpreter, with verdict `verified`.
