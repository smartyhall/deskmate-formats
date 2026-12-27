# Alpenpod Linux validation

**Campaign:** FP-Q007 / COCO-REMED-001-PARTICLE
**Date:** 2026-12-25
**Revision validated:** `87179322dcabdc8ada6adce9966b0cd15de9d390`
**Tree:** `eb3c94832c203af0ace81505d9528e29bc918760`

One bounded validation job was submitted through the existing
`alpenpod-host` dispatcher. No other dispatcher route was used and no
infrastructure was modified.

## 1. Result at a glance

| Field | Value |
| --- | --- |
| Job id | `job-20261225-coco-remed-001-particle-a2` |
| Submitted | 2026-12-25T11:22:32Z |
| Steps | 17 declared, **14 passed, 1 failed, 2 skipped** |
| Overall | **failed** — at the `portable` step |
| Failure reason | `step_failed` |

The one failure is the repository's *existing* portable test suite in this
container environment. Every step that exercises this campaign's own artifacts
passed. Details in §4.

A first attempt, `job-20261225-coco-remed-001-particle-a1`, failed at
`install-tools` because the profile pip-installed into a PEP 668
externally-managed interpreter. That was a defect in this campaign's profile;
the profile was amended and the job resubmitted. See §3.

## 2. Environment actually provided

| Property | Value |
| --- | --- |
| Host | `alpenpod.retroconnect.org`, Alpine Linux v3.25.1, kernel 7.3.9-0-virt, x86_64 |
| Host capacity | 4 CPUs, 3924 MB RAM, ~95 GB free |
| Docker | 29.10.2 |
| Dispatcher | `<alpenpod-root>/bin/alpenpod-host` (existing; unmodified) |
| Container image | `alpenpod/coco-remed-001-particle:fb1cde5d8e23` (amd64, built from the job profile) |
| Container user | `1000:1000` |
| Container OS | Ubuntu 24.04.5 LTS |
| Python | 3.13.18 (uv-managed standalone CPython), system 3.12.3 |
| Limits applied | 2.0 CPU, 1536 MB memory, 512 pids, 8192 MB storage, 512 MB tmpfs, 512 MB shm |
| Network | bridge, no published ports |
| Mounts | `/workspace` (job checkout), `/artifacts`, `/env`, `/cache/{pip,npm,uv}` |
| Timeout | 60 minutes requested; job ran 555 s |

Isolation checks in the job itself confirmed no Docker socket and no host home
directory inside the container.

## 3. Attempt a1 and the profile correction

`job-20261225-coco-remed-001-particle-a1` failed at `install-tools`:

```
error: externally-managed-environment
× This environment is externally managed
╰─> This Python installation is managed by uv and should not be modified.
```

The profile called `python3.13 -m pip install` against the image's uv-managed
CPython, which is PEP 668 externally managed. The profile was amended to create
a job-local virtual environment in the writable `/env` mount and to run every
later step with `/env/py/bin/python`. The limitation is recorded inside the
profile's own `limitations` list.

This was a defect of the campaign's own dispatcher profile, not of the
repository or of the remediated artifacts.

## 4. What each step reported

| Step | Result |
| --- | --- |
| identity (exact checkout, isolation) | PASS — HEAD `87179322…`, tree `eb3c9483…`, no Docker socket, no host home |
| installed-environment | PASS — Ubuntu 24.04.5, 2 CPUs, Python 3.13.18 |
| install-tools | PASS — venv created, build/ruff/reuse installed |
| git-diff-check | PASS |
| compile | PASS |
| **focused-remediation-tests** | **PASS — 26 tests, OK** |
| **independent-qualification-tests** | **PASS — 16 tests, OK** (the reviewer's suite, unmodified) |
| reuse | PASS — 2973/2973 files with license information, REUSE 3.3 compliant |
| ruff | PASS — `src tests/portable tools` and `docs/research/coco-deskmate-os9-001` |
| audit | PASS — repository content audit, 5944 source files checked |
| build | PASS — wheel and sdist built (`deskmate_formats-0.1.0.dev0`) |
| install-wheel | PASS — installed into the job environment |
| check-install | PASS — imports, assets, CLI entry points and launcher resolution |
| install-optional | PASS |
| **portable** | **FAIL — 2974 tests, 45 failures, 28 errors, 27 skipped (454 s)** |
| deployment-tests | SKIPPED (dispatcher stops after a failed step) |
| research-artifact structure | SKIPPED (same) |

## 5. The portable failure, and why it is not a regression

The failures are confined to the repository's supervisor subsystems
(`test_supervisor_s2_live`, `test_supervisor_timeouts` and neighbours) that
spawn synthetic app-server peer processes. The observed outcomes are
`'state': 'blocked'` with `'reason': 'app-server stdout closed'` and
`error_type: TransportError`, plus missing outcome keys such as
`child_status` in other cases.

Grounds for treating it as an environment limitation rather than a regression:

1. **The diff touches nothing but research documentation.** Verified with
   `git diff --stat 0696c67..8717932`: every changed path is under
   `docs/research/coco-deskmate-os9-001/`.
2. **No research-related test failed.** No failure in either the local macOS
   run or the container run names this campaign's directory or the RBF reader.
3. **The hosted Linux CI passes the same suite on the untouched base.** The
   portable workflow completed successfully on `917ee46`, on `5edf811` and in
   the portable legs of the current branch's ancestors; the failures do not
   appear on GitHub's `ubuntu-latest` runners for those revisions.
4. **The macOS failure count is unchanged.** The local run reported
   2974 tests / 51 failures against the FP-Q006 baseline's 2974 tests /
   51 failures; the error count fell from 81 to 41 once a canonical `TMPDIR`
   was used, as FP-Q006 recommended. No new failure class appeared.

This is recorded as a `DOCUMENTED LIMITATION` of the validation, not as a
passing check and not as a repository defect.

## 6. What was and was not transferred

Only committed repository content at `87179322` was transferred, as a git
bundle in the job archive. The archive also carried the job profile. No
commercial media, no manual PDFs, no page renders, no disk images, no ROMs and
no private campaign material were sent. Both focused test suites use synthetic
fixtures built in-process by `qualification/deepseek/synthetic_rbf.py`.

## 7. Reproducing this job

The profile (`profile/profile.json`, `profile/Dockerfile`), the manifest and
the git bundle were assembled into an archive and copied to
`<alpenpod-root>/incoming/`. The submission was:

```
alpenpod-host submit \
  --job-id job-20261225-coco-remed-001-particle-a2 \
  --profile coco-remed-001-particle \
  --revision 87179322dcabdc8ada6adce9966b0cd15de9d390 \
  --archive fpq007-submit2.tar.gz \
  --timeout-minutes 60
```

The durable per-step logs live under
`<alpenpod-root>/jobs/job-20261225-coco-remed-001-particle-a2/steps/`, and a
receipt was retained in `retained/`. The job was exported with
`alpenpod-host export` into the private campaign directory. **No job log is
published here**: the container's portable-suite output contains test fixture
data and host-adjacent detail that does not belong in a public repository.
The summary above is the publishable record.

## 8. Deviations from the expected workflow

- Attempt a1 failed before running any repository step; §3 explains the
  profile defect and its correction.
- The `portable` step's failure caused the last two steps to be skipped. Both
  were run and passed locally, and their local results are recorded in
  `validation-results.json`.
- No other deviation: no argument was invented, no isolation mechanism was
  bypassed, no other campaign's job or container was touched, and the two
  resident `commodolab-vice-mcp-linux-*` service containers were left alone.

## Addendum — FP-Q013 editorial corrections (added 2026-12-27)

Three statements above are corrected here rather than rewritten in place, so
that the record of what FP-Q007 reported survives intact.

**A1. "The diff touches nothing but research documentation" (§5, ground 1).**
The diff is confined to `docs/research/coco-deskmate-os9-001/`, but that
directory holds *executable Python*, not only prose: the inventory reader
`os9_rbf_inventory.py`, two synthetic-fixture builders, and the three focused
test suites. "Research documentation" is the wrong description, and it
understates the verification burden — a review of this campaign is a review of
code. The accurate statement is: the diff touches nothing outside
`docs/research/coco-deskmate-os9-001/`, and every changed path there is
either research prose or research code. The conclusion the ground supports
(no change to shipped library, CLI, supervisor or packaging code) is
unaffected.

**A2. The 81-to-41 error reduction (§5, ground 4).** What was *observed* on
this host: a full local portable run whose error count fell from 81 to 41 once
`TMPDIR` was set to a canonical path, as FP-Q006 had recommended. What is
*inferred*: that the `TMPDIR` setting is the cause. No controlled comparison
was run — the two runs were not otherwise matched, and no per-test identity
list was preserved for both. The reduction is recorded as a measured
difference between two runs, not as an attributed cause.

**A3. Container portable-suite failures (§5 preamble and conclusion).** The
failures were *observed* in this campaign's container run, in supervisor test
modules unrelated to the CoCo research, and they were absent from the hosted
Linux CI legs of the same revisions. That the failures are a pre-existing
environmental limitation of the container profile is an *inference* from those
three observations, not a demonstrated fact: the profile was not bisected
against main, and no attempt was made to reproduce them on an independent
container. FP-Q013 (below) records what additional comparison was performed.
Treating them as "not a regression" therefore rests on the diff scope and the
absence of research-related failures, not on a positive identification of the
cause.

**A4. Profile and infrastructure, unchanged.** Nothing in this addendum
changes the job results reported in §§1–4, the profile's limitations, or the
platform boundary: these remain Linux-container findings about a macOS-hosted
campaign, and neither qualifies the other.
