# FR-01B native requalification — executable procedure

Campaign: `format-fr01b-filer-writer-expansion`, branch
`freebuff/format-FR01B-filer-writer-expansion`.

**Status: prepared, not authorized, not executed.** This document is the procedure
for a separate native run. The 2026-12-13 session that wrote it performed no live
campaign registration, took no reservation, launched no emulator and ran no native
experiment. Nothing in this document is a record of a native result.

The original A0–A4 sessions did not complete the mandatory mouse-readiness
preflight. Their specimen bytes, receipts, screenshots and limitations are
preserved unchanged in [the campaign report](filer-writer-expansion-20261207.md)
and `local-results/fr01b/`. They are observed native behavior and offline
structural verification, not policy-compliant native qualification.

## 1. Approved controller

The shared installation was replaced by laboratory maintenance 002 (PR #288) with
the reviewed merge commit. This campaign records that identity, not its own
checkout.

| Field | Value |
| --- | --- |
| Source commit | `a47bb6c0489d30bd7c6a61b6f82c6ef267f6bbae` |
| Identity scheme | `package-tree-sha256-v1` |
| Modules | 148 |
| Installation digest | `d47e55d4b0a46ce612a773eff5dbf6cf185580033b891db6accb8aa02144c47b` |
| Wheel SHA-256 | `be58fdc676a08cf0eea3162c32dc2d96a4c430fde5df5307509445359aaaa9b5` |
| Required verdict | `verified` |
| Required origin kind | `installed` |

The gate is `experiments/fr01b-filer-writer-expansion/controller_gate.py`. It calls
the installed controller's own provenance preflight in the owning interpreter,
outside every checkout, with `-I` and `PYTHONPATH` removed, and then requires the
modules FR-01B executes — `lab/launch.py`, `lab/launcher.py`, `lab/resources.py`,
`automation/client.py`, `observer/process_health.py` and
`supervisor/process_tree.py` — to be byte-identical to that installation. A
checkout copy of the route is accepted only because its bytes are the installed
bytes; the branch's own `filer_writer.py` is not part of the controller.

An `inventory-only`, `checkout` or `failed` verdict is refused. So is a stale
internal dependency, a matching checkout beside a stale installation, an editable
or ambiguous installation, a wrong expected digest and a shadow installation.

## 2. Preconditions

All of these must hold before step 1 of the run. If any is false, stop and
checkpoint.

1. Laboratory maintenance 002 is merged and its report is in `main`.
2. The installation preflight below reports `verified` and `installed`.
3. The registry reports zero reservations, zero active instances, zero stale or
   uncertain resources, and the host process table shows no `86Box.exe`.
4. The campaign is registered on the real mixed-case branch, after the registry
   admits it.
5. The operator gives separate explicit authorization for a native run.
6. This campaign holds an unrevoked controller and its token file.

## 3. Step 1 — verify the installed controller

Run from a directory that is not a checkout, with the owning interpreter:

```sh
cd <directory outside every checkout>
PYTHONPATH= python -I -m deskmate_formats.lab.cli preflight \
    --source <export of a47bb6c> \
    --expect d47e55d4b0a46ce612a773eff5dbf6cf185580033b891db6accb8aa02144c47b
```

Accept only `verdict: verified`, `origins.kind: installed`, 148 modules, the
approved digest, the approved wheel hash, one `deskmate-lab` entry point and no
shadow installation. `python -m deskmate_formats.lab.cli` without `-I` is not
proof when a `PYTHONPATH` entry reaches a source tree. A discovery test run that
imports `tests/portable/test_86box_launch.py` or
`tests/portable/test_telecom_reachability.py` also imports the checkout; run each
group in its own process.

If the report differs from the reference, stop and document the discrepancy. Do
not repair or reinstall the shared controller from this campaign.

## 4. Step 2 — register the campaign on the real branch

From the campaign worktree:

```sh
deskmate-lab register format-fr01b-filer-writer-expansion \
    --owner "Freebuff native desktop agent" --provider freebuff \
    --branch freebuff/format-FR01B-filer-writer-expansion \
    --worktree <absolute worktree path> \
    --base-commit <pushed head> \
    --purpose "FR-01B native acceptance requalification of A0-A4"
```

The branch is stored verbatim. Do not rename it, do not register a lowercase
alias, and do not create a Git alias branch. Registration before native
authorization is not permitted for this campaign; the 2026-12-13 offline session
tested the mixed-case rule only against synthetic registries, where
`test_register_records_a_mixed_case_branch_verbatim` and
`test_register_still_refuses_a_malformed_branch` pass.

The runner checks the branch with the registry's own `_BRANCH` pattern and refuses
a campaign registered on any other branch.

## 5. Step 3 — ownership and disposable machine

1. `deskmate-lab list` and `deskmate-lab diagnose`: require 0 reservations, 0
   active instances, no stale or uncertain resource.
2. Confirm independently that no `86Box.exe` process exists. The registry is a
   claim; the process table is the second observation. If they disagree, stop.
3. The base is a campaign-owned clone, `fr01b-mouse-base`, of the sealed
   one-record parent `rsx-filer-text-20261117-f-clean-one`. The sealed baseline is
   never modified. `preflight.py` creates the clone if it is absent.
4. Each session takes its own reservation for its own machine directory and port
   (default 8791). No two sessions share a machine.

## 6. Step 4 — mandatory mouse-readiness preflight

```sh
PYTHONPATH=src python experiments/fr01b-filer-writer-expansion/preflight.py \
    --controller <controller-id> --token-file <token-file>
```

Two sessions, each with its own reservation:

- **patch** — copy `MDIAG.COM` (rebuilt and digest-checked against
  `b79d1f13…bf6066`), back up `AUTOEXEC.BAT`, append the shipped
  `C:\DOS\MOUSE.COM`, and show the appended line.
- **verify** — cold boot, prove `INT 33h` present and the `MDIAG001` record
  advancing, then measure the pointer per axis with the qualified facility.

Output: `local-results/fr01b/requalification/preflight/mouse-readiness.json`, plus
a sanitized copy that omits private locators. The receipt is version 2 and binds:

| Binding | Recorded from |
| --- | --- |
| campaign, branch | this campaign and the checked-out mixed-case branch |
| controller source commit, scheme, installation digest, module count, wheel hash | the verified installed controller |
| controller origin kind and verdict | `installed`, `verified` |
| base trial, disk digest, `86box.cfg` and `nvram` digest | the actual clone |
| sealed ancestor | `rsx-filer-text-20261117-f-clean-one` |
| launcher build | the imported launch and launcher modules |
| diagnostic build | the published `MDIAG.COM` digest |
| driver residency and `INT 33h` evidence | the measured verify session |
| pointer calibration, per axis | the measured verify session |
| `evidence_kind` | `measured` |

The script re-runs the contract on its own receipt before writing it. A synthetic
observation cannot pass: `evidence_kind` must be `measured`.

## 7. Steps 5 and 6 — requalify A0, then A1–A4

```sh
PYTHONPATH=src python experiments/fr01b-filer-writer-expansion/run_trial.py rq-a0-control \
    --preflight local-results/fr01b/requalification/preflight/mouse-readiness.json \
    --controller <controller-id> --token-file <token-file>
PYTHONPATH=src python experiments/fr01b-filer-writer-expansion/run_trial.py rq-a1-second-after \
    --preflight local-results/fr01b/requalification/preflight/mouse-readiness.json \
    --controller <controller-id> --token-file <token-file>
PYTHONPATH=src python experiments/fr01b-filer-writer-expansion/run_trial.py rq-a2-third-after \
    --preflight local-results/fr01b/requalification/preflight/mouse-readiness.json \
    --controller <controller-id> --token-file <token-file>
PYTHONPATH=src python experiments/fr01b-filer-writer-expansion/run_trial.py rq-a3-first-before \
    --preflight local-results/fr01b/requalification/preflight/mouse-readiness.json \
    --controller <controller-id> --token-file <token-file>
PYTHONPATH=src python experiments/fr01b-filer-writer-expansion/run_trial.py rq-a4-duplicate-key \
    --preflight local-results/fr01b/requalification/preflight/mouse-readiness.json \
    --controller <controller-id> --token-file <token-file>
```

`rq-a0-control` is the negative control: open the base's own one-record file,
Records → Count, close, and confirm the disk is unchanged. The other four copy the
writer-built candidate from a virtual floppy, open it in native Filer, count,
close with Escape, and extract the whole DOS tree.

Each trial refuses, before any reservation:

- a branch the registry cannot admit, or a campaign registered elsewhere;
- a launcher without the default-registry resolution;
- anything but the approved installed controller on the executed route;
- a receipt for another campaign, branch, controller revision, base image, base
  trial, boot configuration or NVRAM, launcher or diagnostic;
- a receipt that is not measured evidence.

The original identifiers `a0-control` … `a4-duplicate-key` are preserved as
historical evidence and cannot be re-run. The runner refuses them and names the
`rq-` identifier.

## 8. Step 7 — counts, comparisons and save verification

Read from each trial receipt:

| Field | Meaning |
| --- | --- |
| `saved.sha256`, `saved.size` | the file Filer saved |
| `saved.equals_candidate` | the saved bytes equal the writer's candidate |
| `saved.records`, `saved.ids`, `saved.fields` | structural read of the saved file |
| `replay.shots[label=count]` | the native Records → Count capture |
| `database.changed` | which files changed against the parent |

Acceptance for this campaign: the native Count observation, the retained
observation and the structural `record_count` agree — 2 of 2 for A1, A3 and A4,
3 of 3 for A2, and an unchanged one-record file for A0. `equals_candidate` must
be true for A1–A4. A disagreement stops the run; do not edit a receipt or
relabel a count.

## 9. Steps 8 and 9 — evidence capture, verified shutdown and authorized release

Each receipt names its trial, the preflight it consumed, the controller binding,
the launcher identity, the candidate hashes, the captures with their SHA-256, the
reservation and the spawn receipt's process identity. Captures and receipts stay
private until a reviewed publication step.

`run_trial.py` and `preflight.py` do the shutdown and release themselves, in this
order:

1. `lab_launch.shutdown(...)` through the default registry.
2. `wait_stopped` — the automation token must disappear.
3. Release only after the stop is verified.

If the launch receipt, the process identity or the spawn receipt is uncertain, or
the process does not stop, the reservation stays held, the receipt records
`release: held`, the disk is not copied and the run stops. That is an escalation
to the operator, not a retry. Never use `--attest-stopped`, never release a
reservation you cannot prove stopped, and never reclaim another campaign's
resource.

## 10. Evidence layout

Requalification never shares a path with the original trials.

| Item | Location |
| --- | --- |
| preflight sessions and receipt | `local-results/fr01b/requalification/preflight/` |
| trial receipts | `local-results/fr01b/requalification/receipts/rq-*.json` |
| captures | `local-results/fr01b/requalification/shots/<trial>/` |
| candidates | `local-results/fr01b/requalification/candidates/<trial>/` |
| extracted DOS tree | `local-results/fr01b/requalification/extracts/<trial>/` |
| original trials | `local-results/fr01b/` — unchanged |

Published evidence is added separately, after review. A new native-saved fixture
needs its own path, size, hash, provenance and REUSE sidecar under the standing
synthetic-data grant; requalification does not overwrite
`tests/fixtures/application-generated/filer/qrecord-native-*-20261207.fil`.

## 11. What a completed run would establish

It would establish policy-compliant native acceptance for the four append shapes,
with a measured mouse-ready base and a verified controller, if every gate above
passes. It would not establish the 81-row second-page threshold, conditional
Find, the G22 numeric schema, identifiers above 255 or cross-version behaviour;
those remain unmeasured, as recorded in
[the readiness matrix](format-readiness-matrix.json).

## 12. Offline verification performed on 2026-12-13

- Installation preflight from outside the checkout, `-I`, `PYTHONPATH` unset:
  `verified`, `installed`, 148 modules,
  `d47e55d4b0a46ce612a773eff5dbf6cf185580033b891db6accb8aa02144c47b`, wheel
  `be58fdc6…aaaa9b5`, no shadows.
- The six executed route modules are byte-identical to that installation, while
  the campaign checkout differs from it only in `filer_writer.py`.
- `tests/portable/test_filer_writer_expansion.py` passes the whole-package,
  execution-route and receipt-binding controls against disposable synthetic
  trees. After test-module loading the controls import `deskmate_formats` from
  this checkout, while the gate itself reads
  `…\site-packages\deskmate_formats` through the installed interpreter with
  `-I`. The checkout copy is accepted only because its six executed modules
  match the installation byte for byte; `filer_writer.py` is the only module
  that differs.
- No emulator was launched, no reservation was taken or released, and no native
  experiment ran.
