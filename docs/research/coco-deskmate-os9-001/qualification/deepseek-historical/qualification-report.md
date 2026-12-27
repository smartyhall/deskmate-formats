# Independent historical and documentary qualification — CoCo DeskMate research

Campaign `FP-Q005` / `COCO-QUAL-003-DEEPSEEK`. Prepared 2026-12-25.

This report qualifies the preliminary research report
[`../../report.md`](../../report.md) produced by campaign `COCO-RECON-001` at
immutable commit `917ee46f5305084a6549318fb6d509b09db5c683`
(`research/coco-recon-001-freepi`).

The reviewer is an independent agent (DeepSeek family). The producer's original
artifacts were not modified. This qualification is historical and documentary:
no emulator was configured or run, no software was installed, and no
restricted historical material was published. Raw sources, page renders and
re-acquired disk images were kept in the private campaign workspace outside Git.

## 1. Scope and independence

- Subject: the preliminary CoCo / OS-9 DeskMate report and its two supporting
  artifacts (`os9_rbf_inventory.py`, `distribution-media-inventory.csv`).
- Method: inspect the repository governance and registry entries; read the
  producer report in full; independently re-open every primary source the
  report relies on (three *Rainbow* issues, the Tandy price list, the MAME
  software list, the DeskMate 3 manual, the image-only 1985 manual and quick
  reference); re-acquire the two public disk archives and re-run the
  producer's inventory tool against them.
- Independence limits observed: PR #339, the earlier technical qualification
  branch, the interrupted GLM qualification and FP-Q004 private archives were
  not inspected. Automated producer reviews were not inspected.
- Model-diversity limitation: this reviewer is from the same model family as
  the producer, so the qualification cannot be treated as cross-family
  validation.

## 2. Overall assessment

**Verdict: qualified, with minor corrections.**

The producer report is accurate in its central claims, careful about evidence
classes, and unusually disciplined about what it did not measure. The core
historical findings hold under independent re-check:

1. Two distinct Color Computer DeskMate products existed — DeskMate 1.0
   (Tandy 26-3259, introduced fall 1985, 64K, OS-9 Level One) and DeskMate 3
   (Tandy 26-3262, available December 1986, 1987 printing, 128K, OS-9 Level
   Two) — and both are OS-9 packages rather than standalone environments.
2. The three distribution images match MAME's `coco_flop.xml` CRC-32 values
   exactly (`b467a8cb`, `c24535a7`, `0af29e0d`).
3. The producer's file inventory reproduces byte-for-byte from the public
   archives with the committed script.
4. The manual-derived statements (128K, 40/80-column switching, printer baud
   rates 600–9600, file extensions, Index Cards→Filer conversion) are present
   in the primary manual text.
5. The producer's caution about the date conflict (December 1986 availability
   vs. 1987 printing) is supported: both claims literally appear in the cited
   sources.

### 2.1 Corrections and qualifications

| # | Location | Issue | Disposition |
| --- | --- | --- | --- |
| C1 | `report.md` §7.2(3) | States "Seven Paint files on a 1987 sample data disk and one on a 1985 sample disk". The public media actually contain 38 `.PIC` files across the 1987 data disks (10+10+10+6+2) and 2 across the 1985 data disks (one each on DMDATA1 and DMDATA2), all still exactly 14,224 bytes. | Minor quantitative error; the load-bearing size claim is confirmed. Qualify the count, keep the conclusion. |
| C2 | `report.md` §3 / §2.2 | DeskMate 1.0 boot sequence was marked `[I]` ("not directly verified"). The 1985 manual (image-only) was independently rendered and read: manual p. 5 states type `DOS` `ENTER`, see the OS-9 copyright message, then the DeskMate title screen and date/time prompt. | Upgrade to directly witnessed from the 1985 manual. The producer's caution was honest, not wrong; new evidence closes the gap. |
| C3 | `report.md` §3 / §4.1 | Producer could not read the 1985 manual's own requirement statements because it is image-only. Rendering pages 2–5 confirms: optional mouse/joystick, optional second drive, serial printer; Telecom requires modem, RS-232 Pak and Multipak Interface; `DOS` loads from Disk Extended Color BASIC. | Supports existing review-derived requirements; does not contradict them. |
| C4 | `report.md` §6.1(7) | The Tandy catalog list has no `26-3262` entry (confirmed). The report already says so; no change. | Confirmed limitation. |
| C5 | `report.md` §3 matrix | DeskMate 3 drive line says "one; two strongly recommended". Manual says a second drive is "recommended" and explains single-drive swapping. "Strongly" is editorial emphasis, not a manual quotation. | Soften wording if revised. |
| C6 | `report.md` §7.2(3) | Producer states values as `[V]` from measured media but did not retain the images in the qualification workspace. This reviewer re-acquired them and confirmed the `.PIC` size and `.FIL` marker observations. | Reproducibility limitation for future readers; recommend archiving hashes/provenance outside Git. |

### 2.2 Limitations of this qualification

- No emulator, ROM, or live native experiment was performed. Capability claims
  in `report.md` §5 and Appendix-like sections remain documentary only.
- The 1985 manual was inspected by rendering individual pages, not by full
  OCR transcription; only the pages needed to check requirements and boot
  sequence were read.
- The two uninspected DeskMate 3 media variants (`Hi-Res Joystick Interface`,
  `360K OS-9`) were not acquired here.
- `.PIC` contents and the `.FIL` marker semantics were checked only for the
  stated size/marker observations, not fully decoded.
- Repository-wide checks (`reuse lint`, `audit_repository.py`) were not run in
  this campaign; manual sidecars and `git diff --check` were used instead.

## 3. Recovered campaign state

The interrupted session had completed: repository and branch verification,
producer-artifact inventory, the 723-line producer report read, and manual
source acquisition/extraction (three manuals, three *Rainbow* issues, Tandy
price list, MAME software list, archive listings, 1985-manual page renders).
It had not written any qualification deliverable.

On resumption this session verified the branch was at the immutable producer
commit `917ee46f…` with only ignored/untracked temporary artifacts present,
preserved the private research tree, verified every cited primary source,
re-acquired the public disk archives into the private workspace, reproduced
the producer inventory and re-checked the media-level claims, then wrote these
deliverables.

## 4. Deliverables

- `qualification-report.md` — this report.
- `findings.json` — structured findings, verdicts and corrections.
- `citation-verification.csv` — claim-by-claim verification.
- `release-reconciliation.csv` — reconciled release matrix with independent
  evidence status.
- `registry-reconciliation.md` — review of the `coco-deskmate` /
  `os9-deskmate` registry rows.
- `source-inventory.csv` — sources consulted and independently re-checked.
- `document-analysis-capabilities.md` — tools and methods available without
  installing software.

## 5. Recommendation

Publish the completed qualification branch and open a draft PR stacked on
`research/coco-recon-001-freepi`. The producer's preliminary report may stand
as written for its central findings; the minor corrections in §2.1 should be
recorded now and, if convenient, applied when the preliminary report is next
revised. No emulator work should be represented as completed until a separate
qualified campaign performs it.
