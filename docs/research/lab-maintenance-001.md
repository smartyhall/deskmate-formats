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
deskmate-lab preflight --source <checkout>
deskmate-lab preflight --expect <installation-digest>
```

It reports the digest of each module that decides how a launch behaves, one
installation digest over them, the distribution's version, entry-point target and
recorded wheel hash, any installation that **precedes** this one on the path, and any
other installation that does not. It opens no registry, takes no reservation, starts
no emulator and uses no network, so it can run before a campaign reserves anything.

Exit codes: `0` every check passed, `3` the command worked and the installation is
the problem, `2` an ordinary CLI refusal. Folded into an ordinary failure, a
discrepancy would read as a bad argument.

Three choices are deliberate.

- **Module digests, not a version.** The stale installation had the same version as
  the reviewed one; only the contents differed.
- **Precedence, not presence.** A copy *later* on the path cannot shadow the imported
  package. Failing on it would fail every developer run from a checkout and teach the
  reader to ignore the check.
- **Only launch-relevant modules, plus names.** Documentation changes in the same
  package should not read as a stale controller, and a package that renames a module
  cannot produce the digest of one that has it.

A wheel hash is recorded for provenance, but it is not the installation identity: the
build is not bit-reproducible, so the same source produces a different wheel hash.

### Limitation, stated rather than worked around

The controller installed in this campaign is `552e9dc`, which predates this command.
`deskmate-lab preflight` therefore becomes available on the shared installation only
after this change merges and the next controlled reinstall runs. Editing the install
to add the command now would have installed unreviewed code into the shared
controller, which is the defect this campaign exists to correct.

The same is true of this change's own two module edits: merging it makes the installed
`cli.py` and `resources.py` differ from `main` again until the next controlled
reinstall. That is expected and stated rather than hidden — it is also the first case
the preflight is meant to make visible.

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
Use receipts: [completion](../evidence/agent-usage/freebuff-lab-maintenance-001-20261208-completion.json).

Private and outside Git: the rollback copy with its manifest, the built wheel, the
qualification trees, the controller token file and the registry contents.
