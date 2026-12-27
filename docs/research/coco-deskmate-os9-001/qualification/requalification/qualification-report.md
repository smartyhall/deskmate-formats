# Independent CoCo DeskMate Requalification (FP-Q008)

**Campaign:** FP-Q008 / COCO-REQUAL-001-DEEPSEEK
**Reviewer model:** DeepSeek V4.1 Flash
**Date:** 2026-12-25
**Reviewed commit (immutable subject):** `c563cd00a8e2abdf11084e3ae81fad80c5f35d99`
**Branch:** `research/coco-remed-001-particle` (PR #341)
**Main baseline:** `0696c6794705671f950849b2609be632b4271746`

## Reviewer independence

This is an independent review of the remediation produced in FP-Q007. The
reviewer is **not** the remediation producer (Particle-1). However, this reviewer
uses the **same model family** as the two original qualification reviewers
(FP-Q002 and FP-Q005 both used DeepSeek V4.1 Flash). It is therefore independent
of the producer but is **not** a third independent model family, and the two
original reviews were not cross-family relative to each other.

## Overall result

| Field | Value |
| --- | --- |
| Campaign execution | **COMPLETED** |
| Integration recommendation | **ACCEPT FOR INTEGRATION WITH DOCUMENTED LIMITATIONS** |

The remediation adequately resolved the technical findings, transparently
handled the historical finding metadata, and introduced no regression in the
reader. Remaining items are explicit, bounded limitations (no emulator/runtime
evidence, two unexamined media variants, preliminary format semantics, registry
deferral) plus minor reporting gaps. None blocks integration.

## Qualification targets

| Target | Result |
| --- | --- |
| COCO-RQ001 Repository and evidence integrity | PASS |
| COCO-RQ002 Finding-by-finding requalification | PASS WITH LIMITATIONS |
| COCO-RQ003 Technical requalification | PASS |
| COCO-RQ004 Media and inventory reproduction | PASS WITH LIMITATIONS |
| COCO-RQ005 Historical and documentary requalification | PASS WITH LIMITATIONS |
| COCO-RQ006 Preliminary PIC/FIL observations | PASS WITH LIMITATIONS |
| COCO-RQ007 Local development validation | PASS WITH LIMITATIONS |
| COCO-RQ008 Alpenpod execution requalification | PASS WITH LIMITATIONS |
| COCO-RQ009 Independent live Alpenpod validation | PASS WITH LIMITATIONS |
| COCO-RQ010 Registry and editorial readiness | PASS |

See `qualification-results.json` for the machine-readable record.

## Phase A — repository and evidence integrity (COCO-RQ001)

Verified with Git (not by trusting the report):

- All immutable commits resolve: main baseline, original research, both
  qualification commits, remediation commit, and both merge commits
  (`3fa7b54`, `20c8257`).
- The remediation history contains non-fast-forward merges that preserve the
  reviewer commit identities `5d00320` and `5edf811`.
- The change set from the main baseline is 58 files, entirely under
  `docs/research/coco-deskmate-os9-001/`, plus accurate REUSE sidecars. No
  unrelated production changes, no commercial media, no credentials.
- Sanitization of `qualification/deepseek/test_results.txt` and
  `validation_results.json` is limited to replacing the reviewer's absolute
  host user path with `<REPOSITORY>/`, with a transparent prefix note. All test
  results, assertions, and line numbers are unchanged.
- PR #339 (run `51764028271`) failed at the **Audit repository content** step
  in all four OS jobs; the committed test log's absolute host path was the
  cause. Run `51764028315` (Reference site preview) also failed. Current
  remediation commit CI runs (`51778872450`, `51778872509`, `51778872469`) pass.

The historical qualification's unsupported "same model family as the producer"
claim was preserved and transparently corrected in the producer addendum
(`remediation/particle/qualification-reconciliation.md`) without rewriting the
reviewer's original text.

## Phase B — finding-by-finding (COCO-RQ002)

31 finding records reconcile exactly: 8 technical + 23 historical. Disposition
totals: 5 RESOLVED, 21 CONFIRMED, 2 DOCUMENTED LIMITATION, 1 DISPUTED WITH
EVIDENCE, 1 DUPLICATE, 1 DEFERRED WITH JUSTIFICATION, plus 1 CI record.

Every finding was independently dispositioned (see
`original-findings-verification.json`). No finding is left unresolved;
independent totals match the producer totals.

## Phase C — technical requalification (COCO-RQ003)

- Original independent qualification suite: **16/16 passed** (was 12/16).
- Producer remediation suite: **26/26 passed**.
- New independent suite (`independent-tests/`): **18/18 passed**.
- All 256 attribute bytes verified against an independently derived FAP
  mapping (`dsewrewr`, 0x80..0x01); CMDS `0xBF` → `d-ewrewr`.
- 256-byte sector profile is explicitly enforced; non-multiple, short,
  `dd_tot`-mismatch and `dd_tot=0` images are rejected.
- Malformed images exit status 2 with no traceback.
- 32-char disk name preserved; high-bit termination correct; adjacent field not
  consumed.
- LSN 0 / out-of-range entries skipped and counted; directory cycles terminate;
  invalid directory segments counted.
- Read-only, CSV quoting, deterministic behavior confirmed.

## Phase D — media and inventory (COCO-RQ004)

- The 79-versus-80 discrepancy is a **header-inclusive line count (80) versus
  data records (79)**. Both commits contain 79 data records with identical
  identities; only the `attributes` column changed (all 79 rows).
- CRC32 values `b467a8cb`, `c24535a7`, `0af29e0d` are consistent in committed
  `media_verification.json` with stronger SHA-1/SHA-256 hashes. Vendor media was
  not reacquired in this campaign.

## Phase E — historical/documentary (COCO-RQ005)

Internal consistency of the report was verified: 1985 manual Appendix G vs
DeskMate 3 Appendix F; the three separate printer-baud claims (1986 review
600/1200; 1987 review 300–9600; manual enumerated 600–9600, no 300); the 64K /
single-drive wording remains review + MAME sourced and was not upgraded. The
rendered manual pages were not visually re-inspected in this campaign.

## Phase F — PIC/FIL observations (COCO-RQ006)

40 PIC files (38 in 1987 data, 2 in 1985), all 14,224 bytes, 27 unique content
hashes, no common suffix across all unique pictures. FIL markers are bounded to
a `0x80–0x8A` byte census and explicitly labelled hypotheses. No runtime or
emulator evidence is claimed.

## New findings

| ID | Severity | Summary |
| --- | --- | --- |
| COCO-RQ-F001 | LOW | Private FP-Q007 Alpenpod execution record left at QUEUED (committed copy accurate). |
| COCO-RQ-F002 | INFORMATIONAL | FP-Q007 did not retain per-test macOS portable log for identity-level delta reproduction. |

See `findings.json`. Neither blocks integration.

## Limitations preserved (not defects)

- No emulator/runtime verification of the CoCo DeskMate media.
- Two unexamined DeskMate 3 media variants (Hi-Res Joystick Interface; 360K OS-9).
- `.PIC` internal layout and `.FIL` marker semantics remain preliminary.
- Registry reconciliation deferred to operator (recommendation only).
