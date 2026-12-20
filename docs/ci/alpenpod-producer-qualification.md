# Alpenpod producer qualification

Alpenpod is the primary Linux producer qualification environment for DeskMate
Formats. It lets a producer qualify an exact committed local revision before
pushing it, continue other work while the job runs, and recover the job after a
timeout or client interruption. The Windows research VM remains the native
experimentation environment, and GitHub Actions remains the authoritative
independent cross-platform verification environment.

This procedure changes where local qualification occurs. It does not reduce the
substantive coverage required by the
[local verification policy](../../CONTRIBUTING.md#local-verification-before-push).

## Division of responsibility

| Environment | Responsibility |
| --- | --- |
| **Alpenpod** | Complete portable Linux qualification using both supported Python versions (3.13 and 3.14); clean installed-wheel verification and import/CLI checks; applicable static analysis, packaging, licensing and repository audits; website checks, tests, build and browser qualification; machine-readable exact-revision receipts. |
| **Windows research VM** | Native DeskMate experiments using the established 86Box facilities; Windows-specific controller, emulator, process and deployment verification; targeted platform-specific regression testing where relevant. |
| **GitHub Actions** | Independent authoritative cross-platform qualification; existing branch protection and required checks; independent verification of the published revision. |

Do not make Windows full-inventory qualification mandatory when equivalent
complete producer qualification has succeeded on Alpenpod, unless the change
specifically requires Windows verification (for example Windows deployment
scripts, emulator or controller behavior, or a Windows-specific defect).

## Normal producer workflow

From the checkout or campaign worktree, with the Alpenpod client available:

```bash
alpenpod submit deskmate-formats --repo <checkout> --revision HEAD
alpenpod status JOB_ID
alpenpod logs JOB_ID --tail 100
alpenpod results JOB_ID --summary
alpenpod receipt JOB_ID --repo <checkout> --revision HEAD
```

1. Commit the candidate revision locally. The client resolves `--revision` to a
   full commit SHA and transfers only committed material as a Git bundle. Do
   not push first; the local revision does not need a hosted branch.
2. `submit` returns a durable job identifier immediately. The detached host
   worker continues after network disconnection or conversation timeout.
3. Record the job ID in campaign notes. A fresh client can recover it with
   `alpenpod jobs`, `status`, `logs`, `results` or `receipt` by job ID without
   relying on local client state.
4. On failure, read the failed step and logs, correct the defect locally, and
   submit the corrected revision. Do not weaken tests, skip steps or use an
   editable install or source override.
5. Before handoff, run `receipt` against the final candidate revision. Commit
   and push only after the applicable qualification succeeds.

Use `alpenpod test` only for short convenience runs. Long qualification runs must
use `submit` so they survive interruption. Keep raw logs and generated artifacts
out of Git; retrieve them through `logs` or `results --download`.

## Receipt and handoff

A compact producer handoff records:

- Repository and exact qualified commit.
- Alpenpod job ID.
- Profile and image identity.
- Overall result.
- Test totals and skipped tests.
- Applicable Windows-specific verification.
- Relevant limitations or environmental findings.

`alpenpod receipt JOB_ID --repo <checkout> --revision HEAD` prints this form and
checks the candidate revision. Exit 0 means qualification succeeded and the
commit matches; exit 1 means the job did not succeed; exit 2 means the receipt
is **stale** because the candidate revision changed; exit 3 means the job was not
found. `--json` gives the machine-readable form, and
`--windows-verification TEXT` records a Windows VM check in the handoff.

A successful receipt for an earlier revision must not silently qualify later
executable changes. Any later executable commit needs a new qualification job.
`--windows-verification` is the place to record separate Windows VM evidence; it
does not turn a Linux receipt into a Windows qualification.

## Documentation-only changes following qualification

Documentation-only changes that cannot affect executable behavior still require
appropriately scoped verification. Assess the final combined diff against the
intended base and record the assessment in the handoff:

- Run the repository audit, REUSE lint and `git diff --check`.
- Run website/reference checks (`tools/check_reference_pages.py`, and website
  tests/build) only when publication pages, links or generated content change.
- A documentation-only commit after a qualified executable commit may reuse the
  earlier receipt only when the diff contains no executable code, tooling,
  packaging, fixtures, tests, workflow, configuration or runtime-input changes
  and the scoped checks pass.
- If a documentation path is read at runtime, used as a fixture/test input or
  changes executable configuration, treat it as an executable change and run
  complete qualification again.

State in the PR handoff which exact commit was fully qualified and which later
documentation-only commits were assessed under this policy.

## Windows interpreter findings

The [campaign environment procedure](../research/campaign-environment-procedure.md#windows-host-artifacts-during-local-verification)
records host-environment findings from FR-01F. They are host artifacts, not
repository defects; do not change DeskMate production code or weaken tests for
them.

- A standard Windows `venv` creates a redirector stub at `Scripts/python.exe`.
  Checks that inspect child process images or run with a sanitized environment
  should use a copy of the base interpreter with only its runtime DLLs
  (`python313.dll`, `python3.dll`, `vcruntime140.dll`, `vcruntime140_1.dll`)
  beside it, keeping the environment's `pyvenv.cfg` and installed wheel.
- A host user-site import hook (observed as `_distutils_hack`) can change
  package-path ordering. Run verification with `PYTHONNOUSERSITE=1`.
- An isolated child (`python -I`) ignores `PYTHONPATH` and the user site. Run
  inside the environment with the real interpreter and the built wheel
  installed so parent and isolated children import the same installation.
- A sanitized supervisor child may have no `PATH`. Windows resolves runtime DLLs
  from the executable directory when the real interpreter is copied into
  `Scripts/`, so copy the runtime DLLs beside it.
- Suggested clean-run environment:
  `PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1`. Confirm that
  parent and isolated children both import the installed wheel.

## Operational notes

- Alpenpod keeps the two-job concurrency limit. A third submission queues FIFO
  and reports `State: queued` and `(queued)` elapsed time.
- If the host is unavailable, the client reports the SSH error and exits
  nonzero; no job is created.
- Ordinary producers need no host administration: the host agent runs as the
  unprivileged `lab` user and management uses SSH only. No public network
  listener or additional orchestration service is introduced.
- Use `alpenpod cleanup` to keep caches, images, job records and artifacts
  bounded. Cleanup removes only Alpenpod-owned resources and preserves unrelated
  workloads such as Commodore Lab containers.

See the Alpenpod repository documentation (`docs/producer-workflow.md`,
`docs/governance.md` and `docs/operations.md`) for host-side details and the
receipt schema.
