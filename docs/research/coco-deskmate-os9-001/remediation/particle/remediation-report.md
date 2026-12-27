# Consolidated remediation report — CoCo DeskMate research

**Campaign:** FP-Q007 / COCO-REMED-001-PARTICLE
**Producer:** Particle-1
**Prepared:** 2026-12-25
**Branch:** `research/coco-remed-001-particle`

This report records what was done in response to the two independent
qualifications of the preliminary CoCo/OS-9 DeskMate research, what was
verified rather than accepted, and what remains open. Machine-readable
dispositions are in [`findings-disposition.json`](findings-disposition.json);
the review-metadata corrections are in
[`qualification-reconciliation.md`](qualification-reconciliation.md); executed
checks are in [`validation-results.json`](validation-results.json).

## 1. What was reviewed

| Role | Campaign | Commit | Branch | Pull request |
| --- | --- | --- | --- | --- |
| Producer | COCO-RECON-001-FREEPI | `917ee46f5305084a6549318fb6d509b09db5c683` | `research/coco-recon-001-freepi` | #338 |
| Technical qualification | COCO-QUAL-001-DEEPSEEK | `5d003201527b4a9738adac4ddaa14bafed1d9cc4` | `research/coco-qual-001-deepseek` | #339 |
| Historical qualification | COCO-QUAL-003-DEEPSEEK | `5edf811ff97ab48b2fa9add4fc5cf6349491e483` | `research/coco-qual-003-deepseek` | #340 |

Both qualification commits were created independently from the producer
commit; neither is an ancestor of the other (verified with
`git merge-base --is-ancestor`). They were merged into the remediation branch
with ordinary `--no-ff` merges, so both commit identities and their authorship
are preserved in the history, and neither source branch was touched.

Neither qualification was modified. Their findings, wording and identifiers
remain the independent record.

## 2. Technical remediation

All five code findings and all three informational findings from the technical
qualification are addressed.

### 2.1 COCO-Q001-F001 — attribute-byte rendering (MEDIUM)

The pre-remediation renderer used a six-letter table `dsewpr` zipped against
seven bit masks. It mislabelled permissions and silently dropped bits `0x02`
and `0x01`, so it could not express owner write or owner read at all.

The conventional mapping was **verified here from three independent sources**
rather than accepted on the reviewer's word:

1. **NitrOS-9 `ATTR` command documentation** (CoCopedia) — lists the
   permissions as `d` directory, `s` non-sharable, `r`/`w`/`e` to owner, `pr`/`pw`/`pe`
   to public, and gives a worked example: `attr CMDS` produces `d-ewrewr`.
2. **`delharc` `Os9Attrs` bitflags** — `R_USER=0x01`, `W_USER=0x02`,
   `E_USER=0x04`, `R_OTHER=0x08`, `W_OTHER=0x10`, `E_OTHER=0x20`,
   `N_SHAREABLE=0x40`, `TYPE_DIR=0x80`, with a `Display` implementation whose
   literal template is `--ewrewr` and which sets index 0 to `d` and index 1 to
   `s`.
3. **MAME `os9 id`** — prints `Disk attributes : dsewrewr` for a
   NitrOS-9 disk whose LSN0 declares all bits.

The reader now uses an explicit `(bit, letter)` tuple over all eight bits:

```
0x80 d   0x40 s   0x20 e   0x10 w   0x08 r   0x04 e   0x02 w   0x01 r
```

**Corroboration from the vendor media itself.** After the fix, the `/CMDS`
entry on the 1985 distribution image renders as `d-ewrewr` — the same string
that the NitrOS-9 documentation's `attr CMDS` example produces, from an
entirely independent source. That agreement was not engineered.

`distribution-media-inventory.csv` was **regenerated** from the three verified
distribution images, not hand-edited. Result: 79 rows before and after, and the
`attributes` column is the only column that changed (79 of 79 rows). The
identification-sector placeholder row widened from seven to eight dashes,
which follows from the attribute string being eight characters wide and is the
one change outside real attribute bytes.

### 2.2 COCO-Q001-F002 — sector-size assumption (LOW)

The reader now states and enforces **one** media profile instead of assuming
it: a raw, 256-byte-sector OS-9 RBF image whose length is a whole number of
256-byte sectors and equals `dd_tot × 256`. Anything else is rejected with a
diagnostic that names the reason.

The module docstring explicitly disclaims support for arbitrary OS-9 RBF media,
other sector sizes, non-raw containers and OS-9/68K variants. The chosen
remediation is therefore "constrain and validate", not "generalise".

This is recorded as `DOCUMENTED LIMITATION` rather than `RESOLVED`: the check
can only reject what the identification sector declares, and no media outside
the qualified profile was available to test against.

### 2.3 COCO-Q001-F003 — malformed-image handling (MEDIUM)

The error boundary was reviewed across the whole reader, not only the
reviewer's reproduction case:

- a new `ImageError(ValueError)` covers structural failures (image shorter than
  one sector, length not a whole number of sectors, `dd_tot` of zero,
  `dd_tot` disagreeing with the image length, root file descriptor at LSN 0 or
  outside the image, unreadable file open);
- `main()` catches it, prints `error: …` to stderr, continues to the remaining
  images, and returns **2**;
- individually unusable directory slots and sectors are skipped, **counted**
  (`skipped_invalid_entry_references`, `skipped_unreadable_sectors`) and
  reported both in the printed metadata and as a stderr note, so an incomplete
  listing is not passed off as complete.

The exit status for a parsed image that omitted slots is **0**, and the reason
is documented in the module: the genuine vendor media contain erased `0xE5`
directory slots of exactly this kind. `/CMDS` on the 1985 image declares eight
directory sectors but only four hold entries, giving 32 unusable slots; the
1987 pair gives 44 and 43. Treating those as a hard failure would report
ordinary vendor media as broken. The omission is announced, not hidden.

### 2.4 COCO-Q001-F004 — disk-name field (LOW)

Verified against ToolShed's `lsn0_sect`, where `dd_nam` is declared
`u_char dd_nam[32]` immediately after `dd_dat[5]`, i.e. bytes 31–62. The reader
now slices `0x1F:0x3F` (32 bytes) instead of `0x1F:0x3E` (31). High-bit
termination is unchanged, so shorter names still terminate correctly, and the
three distribution images' names (`DeskMate`, `DeskMate Disk`) are unaffected.

### 2.5 COCO-Q001-F005 — invalid descriptor references (LOW)

A directory entry is now refused when its LSN is 0 (the identification sector
is never a file descriptor), or is not strictly inside the image, or when its
sector cannot be read. Each refusal is counted. A *root* file descriptor of
LSN 0 or out of range is now a hard error instead of being followed. The
existing cycle protection — the `visited` set over directory file
descriptors — is unchanged and still tested.

### 2.6 COCO-Q001-F006 – F008 — informational corrections

| Finding | Correction |
| --- | --- |
| F006 `.PIC` count | Corrected to **40 files: 38 on the 1987 data disks, 2 on the 1985 data disks**, with a per-disk breakdown and an explicit sample scope. Recounted here. |
| F007 `.FIL` marker range | Widened to `0x80`–`0x8A` (CCclub.FIL carries 0x80–0x86, 0x88, 0x8A), and explicitly bounded: the range is a byte-value census, not a proven marker structure. |
| F008 `.PIC` size and suffix | The 14,224-byte size is retained with an explicit sample scope. The shared-trailer claim is now limited to *subsets*: no common suffix exists across all pictures, but many pairs share long tails. |

## 3. Historical and documentary remediation

`report.md` was revised in place. The changes are summarised in its own
"Revision status" section so a reader of the report sees the provenance of the
revision without needing this directory.

- **`.PIC` sample counts** corrected, with the per-disk breakdown and an
  explicit statement that the scope is the eleven sample-data images.
- **`.PIC` 14,224-byte observation** kept, with that sample scope stated.
- **1985 boot sequence** moved from inference to a quoted, page-referenced
  observation, read from rendered pages of the image-only 1985 manual. One
  detail corrected against the reviewer's paraphrase: the manual cites
  **Appendix G**, "Starting OS-9 from BASIC" (p. 174), not Appendix F —
  Appendix F in the *DeskMate 3* manual is the analogue.
- **Newly verified 1985 requirements** added: mouse, joystick and printer are
  described by the manual as optional, and Telecom equipment is deferred to the
  manual's Chapter 18. The 64K and single-drive figures are explicitly **not**
  upgraded, because no page consulted states them.
- **"Strongly recommended"** removed. The DeskMate 3 manual says "second disk
  drive recommended", lists a second drive again under "To add to DeskMate's
  versatility, you can add", and describes single-drive swapping. The report
  now quotes the manual and records that the intensifier was removed.
- **Printer baud rate** — investigated and deliberately *not* collapsed to one
  range. See §3.1.
- **Date distinctions** — a new §2.4 tabulates introduction, announcement,
  commercial availability, manual publication, copyright date, catalogue year
  and media revision separately, and states that the December 1986
  availability claim and the 1987 printing answer different questions.
- **Overlapping findings** counted once; see the reconciliation addendum §6.
- **Unresolved items preserved**: the two uninspected DeskMate 3 media
  variants and native emulator qualification remain listed as outstanding.
  Nothing in this campaign claims an emulator run.
- **Registry recommendation preserved, not executed.** The
  `coco-deskmate` / `os9-deskmate` reconciliation is a recommendation. This
  campaign did not modify `docs/ecosystem/deskmate-installation-registry.json`,
  the application library or the website classification.

### 3.1 The printer baud-rate discrepancy

The historical finding F10 gives **600–9600** in its claim and **300–9600** in
its evidence. Re-examining the sources shows they answer three different
questions, and the report now records all three instead of choosing one:

| Source | Statement | What it answers |
| --- | --- | --- |
| *The Rainbow*, April 1986 (DeskMate 1.0 review) | the user "can only select two printer Baud rates — 600 or 1200" | the choices available in DeskMate 1.0 |
| *The Rainbow*, December 1987 (DeskMate 3 review) | "you can now set the printer for between 300 and 9600 baud", attributed by the same review to "a feature of OS-9 Level II" | a reviewer's summary of the new range |
| DeskMate 3 manual, printer configuration page | "DeskMate can use 600, 1200, 2400, 4800, or 9600 baud rate settings" | the **enumerated list of settings the program offers** |

The manual's enumeration omits 300; the review's range includes it. Neither
is arithmetically wrong — one lists selectable settings, the other summarises
loosely — and the manual is the product's own specification, so it is the
stronger authority for what the program offers. The reviewer's figure is kept
as a contemporary claim, not corrected away.

The *Telecom* baud rate is a different setting: the manual describes it as
open ("Set the Baud Rate to the transmission speed that your service uses"),
constrained by the modem or RS-232 device in use. It is not the printer rate
and is no longer conflated with it.

This finding is recorded as `DISPUTED WITH EVIDENCE` — the disagreement is in
the source record, not resolved by choosing a number.

## 4. Qualification metadata reconciliation

See [`qualification-reconciliation.md`](qualification-reconciliation.md). In
summary:

- the original producer was **Particle-1**;
- **both** completed qualifications used **DeepSeek V4.1 Flash**, so the real
  model-diversity limitation is shared reviewer model, not shared producer and
  reviewer family;
- the historical review's claim that reviewer and producer were of the same
  family is unsupported and is corrected by addendum, with the original wording
  preserved;
- the interrupted GLM historical qualification produced no deliverable and is
  not cited as a third opinion;
- `F01`–`F23` are mapped to `COCO-Q003-F001`–`COCO-Q003-F023`;
- positive verification records are separated from defects, recommendations
  and outstanding limitations, and a severity scale is supplied;
- the historical verdict `qualified-with-minor-corrections` is mapped to the
  standardised vocabulary.

The addendum is labelled a producer reconciliation and is not an independent
reviewer endorsement.

## 5. Media handling and provenance

The three distribution images and eleven sample-data images from the earlier
campaign workspace were reused; nothing was re-downloaded.

| Item | Value |
| --- | --- |
| Source | TRS-80 Color Computer Archive (`colorcomputerarchive.com/repo/Disks/Applications/`) |
| Acquisition date | 2026-12-23 (private campaign workspace) |
| Catalogue identity | MAME `hash/coco_flop.xml` entries `deskmate` and `dskmate3` |
| Verification date | 2026-12-25 |
| Verification result | **3 of 3 CRC-32 match** |

| Image | Size | CRC-32 | MAME |
| --- | --- | --- | --- |
| `DESKMATE.DSK` (1985, 26-3259) | 161,280 | `b467a8cb` | match |
| `DSKMATE1.DSK` (1987, disk 1, 26-3262) | 161,280 | `c24535a7` | match |
| `DSKMATE2.DSK` (1987, disk 2, 26-3262) | 161,280 | `0af29e0d` | match |

A catalogue checksum match establishes identity with the *catalogued image*. It
does not establish original commercial authenticity or that the archive copy is
unmodified. That distinction is maintained throughout.

No disk image, ROM, manual PDF, page render, or extracted commercial file was
committed. The private media directory and the rendered manual pages stay
outside Git. No private media was transferred to any remote validation job; the
remote job used synthetic fixtures only.

## 6. CI failure investigation

### 6.1 What the two failures actually were

| Workflow | Run | Failing step | Jobs affected |
| --- | --- | --- | --- |
| Portable tests and packaging | 51764028271 | **Audit repository content** | all four: ubuntu 3.13, ubuntu 3.14, windows 3.13, windows 3.14 |
| Reference site preview | 51764028315 | **Audit repository publication boundaries** | build |

Both runs are for the technical qualification commit `5d00320` on branch
`research/coco-qual-001-deepseek`. Every failing job stopped at the *same*
single step — the repository content audit (`python tools/audit_repository.py`)
— in both workflows. No test job failed, no packaging job failed, and the
TypeScript build in the reference preview did not fail.

### 6.2 Root cause

One cause, and it is **not** the four deliberately reproduced parser defects.
Those defects are in the producer's research script and would only surface in
test output; they do not make the repository audit fail.

The cause is that `qualification/deepseek/test_results.txt` — the reviewer's
committed raw test log — contains the reviewer's absolute host user path in
five traceback lines. `tools/audit_repository.py` enforces a rule against
published host POSIX user paths (`host POSIX user path: …`), and it reported:

```
host POSIX user path: docs/research/coco-deskmate-os9-001/qualification/deepseek/test_results.txt
```

Reproduced locally on a clean checkout of `5d00320` with the same tool and the
same message, and confirmed by elimination: `PR #340`'s commit `5edf811` adds
no log file of this kind and passed every check, including the same audit.

A second host path was present in the same qualification set,
`qualification/deepseek/validation_results.json`, in a `toplevel=` detail. It
was masked in the CI output by the first error and was found here by running
the audit to completion after fixing the first.

### 6.3 Classification

| Failure | Classification |
| --- | --- |
| Audit repository content (4 jobs) | **Qualification artifact defect** — a raw execution log published with a private host path |
| Audit repository publication boundaries (1 job) | same single cause |

It is also a repository policy violation in the sense that the audit exists to
prevent exactly this publication. It is not an infrastructure failure, not an
unrelated pre-existing repository defect (the same audit passes on `main` at
`0696c67` and on the producer commit `917ee46`), and not a packaging or test
integration problem.

### 6.4 Correction

Both files were sanitised in the remediation branch only. The reviewer's
source branch and PR were not touched.

- `test_results.txt`: the absolute host prefix was replaced with the
  placeholder `<REPOSITORY>/` in five lines. A clearly labelled producer
  sanitization note is prepended to the file, so a reader sees that the log was
  edited and by whom. No test result, assertion text or line number changed.
- `validation_results.json`: `toplevel=<REPOSITORY>;` replaces the host path in
  one detail string; the file still parses as JSON.

Nothing was weakened. No test was removed, no exclusion was added, and no CI
policy or workflow was changed. `tools/audit_repository.py` passes unmodified
on the remediation branch (exit 0, 5938 source files checked).

### 6.5 Why the log was preserved rather than deleted

Deleting the reviewer's log would have been the easy way to clear the audit. It
was kept, with the note, because it is the independent reviewer's evidence for
the four failing tests and this campaign's own policy is to publish concise,
reproducible validation summaries rather than to discard evidence. Sanitising
five path prefixes preserves the evidence and satisfies the boundary rule.

### 6.6 Status of the three original pull requests

Checked 2026-12-25. All three are still open drafts, none merged, and none of
their branch tips has moved:

| PR | Branch | Head | Portable | Reference preview |
| --- | --- | --- | --- | --- |
| #338 | `research/coco-recon-001-freepi` | `917ee46` | pass | pass |
| #339 | `research/coco-qual-001-deepseek` | `5d00320` | **fail (4 jobs)** | **fail (build)** |
| #340 | `research/coco-qual-003-deepseek` | `5edf811` | pass | pass |

The previously incomplete portable workflow on PR #340 has since completed and
passed on all four jobs.

## 7. Validation

Executed locally on the qualified user-local environment (CPython 3.13.18,
ruff 0.17.8, reuse 6.3.0, pytest 9.2.0). Full results, including commands and
outcomes, are in [`validation-results.json`](validation-results.json).

The most significant number: the independent qualification test suite in
`qualification/deepseek/test_os9_rbf_inventory.py` — **16 tests, previously 12
passed and 4 failed — now passes in full.** The four that used to fail were
`test_attribute_byte_mapping`, `test_cli_malformed_image_no_traceback`,
`test_disk_name_32_chars` and `test_lsn0_entry_not_treated_as_fd`.

A producer-authored suite in `remediation/particle/test_os9_rbf_remediation.py`
adds 26 tests covering the new behaviour, including every attribute bit, each
rejected geometry, the counting of unusable slots, and the CLI contract.

## 8. Outstanding work

1. Native emulator qualification of the CoCo DeskMate media. Not attempted.
2. The two uninspected DeskMate 3 media variants (Hi-Res Joystick Interface;
   360K OS-9).
3. The internal layout of the 14,224-byte `.PIC` file and the role of its
   trailing region.
4. The semantics of the `.FIL` marker bytes, the three-byte leading value and
   the 359-byte tail region.
5. Registry reconciliation of `coco-deskmate` and `os9-deskmate`.
6. A qualification by a reviewer model family that has not yet reviewed this
   material, to close the shared-reviewer-model limitation.

## 9. Limits of this remediation

- This is a **producer self-remediation**. It is not an independent
  qualification, and it cannot be cited as one. Independent requalification of
  the remediated material remains necessary.
- The reader's scope was narrowed rather than widened. It remains a single-profile
  listing tool, not a general OS-9 RBF implementation.
- The `.PIC` and `.FIL` observations are still observations. No decoded format
  is claimed for either, and the report says so in both places where they
  appear.
- Severity and disposition are the producer's own classifications.
