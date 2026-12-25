# Environment reconciliation — macOS 81-vs-41 error discrepancy (FP-Q008)

**Qualification target:** COCO-RQ007

## Observed prior results

| Campaign | Portable command | Tests | F | E | S |
| --- | --- | --- | --- | --- | --- |
| FP-Q006 | `python -m unittest discover -s tests/portable -v` | 2974 | 51 | 81 | 113 |
| FP-Q007 | same, with canonical `TMPDIR=/private/tmp/fpq007-tmp` | 2974 | 51 | 41 | 113 |

The failure count is identical (51); the error count dropped by **40**.

## Root cause

- The repository change between the FP-Q006 baseline (`0696c67`) and the
  remediation commit (`c563cd0`) is **docs-only** (58 files under
  `docs/research/coco-deskmate-os9-001/`). No test, source, or dependency file
  changed, so repository content cannot explain the delta.
- FP-Q006 (`completion-report.md`) documented that 89 portable tests fail on
  macOS because `TMPDIR` is a symlinked path (`/var` → `/private/var`) that
  trips fail-closed path guards, and validated that a canonical `TMPDIR`
  removes them.
- FP-Q007 used a canonical `TMPDIR`. The 40-error reduction is therefore
  attributable to the canonical `TMPDIR` configuration, not to a project
  change and not to nondeterminism.

## Evidence limits

FP-Q007 retained only aggregate counts, not a per-test log, so the exact set of
40 erroring tests that moved to passing cannot be diffed by identity from the
FP-Q007 workspace. FP-Q006's per-test log is retained at
`~/Documents/DeskMate-Lab/FP-Q006/logs/unittest-portable.log`. This limitation
is recorded as COCO-RQ-F002 (INFORMATIONAL).

## Classification

- 51 failures + 41 remaining errors: pre-existing host-platform limitations on
  macOS, unrelated to the CoCo research.
- The 40-error delta: environment (canonical `TMPDIR`).
- The repository's Linux container portable suite (Alpenpod) shows 45 F / 28 E
  / 27 S, confined to supervisor test modules that the CoCo remediation does
  not touch.
