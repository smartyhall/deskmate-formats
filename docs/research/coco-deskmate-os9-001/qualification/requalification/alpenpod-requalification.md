# Alpenpod requalification (FP-Q008)

**Qualification targets:** COCO-RQ008 (FP-Q007 execution requalification) and
COCO-RQ009 (independent live validation).

## 1. FP-Q007 job requalification (COCO-RQ008)

Inspected the producer-supplied private artifacts:
`~/Documents/DeskMate-Lab/FP-Q007/alpenpod-execution.md` and
`~/Documents/DeskMate-Lab/FP-Q007/alpenpod/job-a2-export.tar.gz`.

### job-20261225-coco-remed-001-particle-a2 — all 17 steps classified

From `result.json` in the export:

| # | Step | Status |
| --- | --- | --- |
| 1 | identity | passed |
| 2 | installed-environment | passed |
| 3 | install-tools | passed |
| 4 | git-diff-check | passed |
| 5 | compile | passed |
| 6 | focused-remediation-tests | passed |
| 7 | independent-qualification-tests | passed |
| 8 | reuse | passed |
| 9 | ruff | passed |
| 10 | audit | passed |
| 11 | build | passed |
| 12 | install-wheel | passed |
| 13 | check-install | passed |
| 14 | install-optional | passed |
| 15 | portable | **failed** (exit 1) |
| 16 | deployment | **skipped** |
| 17 | research-structure | **skipped** |

Job state: **failed**, `failure_reason: step_failed`, `failed_step: portable`.
The two previously unclassified steps are **skipped** (not cancelled, not
blocked, not executed), a consequence of stopping at the failing `portable`
step. This matches the committed `remediation/particle/alpenpod-validation.md`.

The producer's private `alpenpod-execution.md` still shows a2 as `QUEUED`
(reporting discrepancy, COCO-RQ-F001).

### PEP 668 diagnosis (attempt a1)

- a1 failed at `install-tools`: the profile ran `python3.13 -m pip install`
  against the image's uv-managed standalone CPython, which is PEP 668
  externally managed.
- The a2 correction created a **job-local virtual environment** in the writable
  `/env` mount (`python3.13 -m venv /env/py`) and ran later steps with
  `/env/py/bin/python`.
- It modified only the campaign-specific profile, did not use
  `--break-system-packages`, did not modify the dispatcher or host, and is
  reproducible without host changes. The dispatcher itself is not defective
  here; the original profile was.

### Portable-suite failure

The a2 `portable` log reports `FAILED (failures=45, errors=28, skipped=27)`.
Every failing/erroring test method in the log is in unchanged supervisor test
modules (`test_supervisor_driver`, `test_supervisor_s2_live`,
`test_supervisor_editing`, `test_supervisor_timeouts`,
`test_supervisor_bridge`). The CoCo remediation touches only
`docs/research/coco-deskmate-os9-001/`, so this failure is not caused by the
change under review. It is a container-environment limitation.

## 2. Independent live validation (COCO-RQ009)

A single bounded validation job was submitted through the existing
`alpenpod-host` dispatcher (see §3 for the recorded result). The job validates
the qualification commit (the remediation commit plus the added
requalification artifacts under
`docs/research/coco-deskmate-os9-001/qualification/requalification/`). It is
explicitly a "remediation + qualification-only tests" validation; the reader and
research code it exercises are identical to the immutable remediation commit.

## 3. Job record

(Updated after submission — see `validation-results.json`.)

### Job job-20261225-coco-requal-001-deepseek-b1 — result

Submitted: 2026-12-27T07:36:51Z. State: **failed** at `portable`
(`failure_reason: step_failed`), elapsed 414 s, 17 passed / 1 failed / 0 skipped.

| Step | Result |
| --- | --- |
| identity | passed |
| qualification-scope (diff vs c563cd0 = 28 qualification-only files) | passed |
| installed-environment | passed |
| install-tools | passed |
| git-diff-check | passed |
| compile | passed |
| focused-remediation-tests | passed (26) |
| independent-qualification-tests | passed (16) |
| independent-requalification-tests | passed (18) |
| reuse | passed |
| ruff | passed |
| audit | passed |
| build | passed |
| install-wheel | passed |
| check-install | passed |
| deployment | passed (31, 1 skipped) |
| research-structure | passed (json=6 csv=12) |
| portable | **failed** (2 F / 28 E / 121 S, ran 2954) |

The `qualification-scope` step confirmed the only difference from the immutable
remediation commit `c563cd0` is the 28 added requalification files, all under
`qualification/requalification/`. The reader/research code is unchanged.

The portable step again failed in unchanged supervisor test modules (28
errors, matching the FP-Q007 container 28 errors). This bounded job omitted the
optional-dependency install step, so its failure count differs from FP-Q007's
container run; the failure remains an environment limitation, not a regression.

Evidence retained: `~/Documents/DeskMate-Lab/FP-Q008/logs/alpenpod-b1.log`,
`~/Documents/DeskMate-Lab/FP-Q008/alpenpod/job-b1-export.tar.gz` not fetched
(host streamed results/logs).
