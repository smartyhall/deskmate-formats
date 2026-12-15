# Archival research 008 — documentation corpus expansion and knowledge extraction

This campaign extends the [archival research 006](archival-research-006-20261202.md)
documentary corpus from 11 documents and 2,798 pages to **60 documents and
6,141 pages**. It reuses the 006 extraction for the 11 shared documents, adds 49
new documents, attempts recovery of the 22 unresolved 006 pages, and publishes
locator-only metadata, findings, a crosswalk, a reconciliation summary and a
prioritized backlog. It ran no emulator and no native application. Its OCR work
was limited to normal extraction and the bounded recovery attempt on the 22
unresolved 006 pages.

The corpus text, full extracted text, raw OCR, page rasters and private store
stay outside Git. This report and the linked JSON files carry document identity,
provenance, hashes, coverage counts, locators and independently written
summaries only.

## 1. Corpus, reuse and recovery

The corpus is [archival-research-008-corpus.json](archival-research-008-corpus.json).
Its first 11 documents are unchanged from 006. The other 49 add SDK, DeskMate
manuals and guides, Tandy hardware and communications manuals, DMP printer
manuals, third-party application manuals and period ecosystem texts.

| Scope | Documents | Pages | Embedded text | Source text | OCR | Empty |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Reused 006 documents | 11 | 2,798 | 2,677 | 59 | 41 | 21 |
| New 008 documents | 49 | 3,343 | 3,136 | 87 | 26 | 94 |
| Whole 008 corpus | 60 | 6,141 | 5,813 | 146 | 67 | 115 |

All 60 manifest entries passed `verify` against the archive root. The 11 reused
rows were matched by container and member content identity with the 006 store,
not by document name. The 49 new rows were extracted once and validated with
the merged store. OCR pages remain unreviewed machine output unless their page
image was inspected.

**Recovery of the 22 old empty pages.** The `recover` subcommand rendered bounded
variants, including plain, contrast-stretched, binary and rotated OCR input, in
three-page worker chunks with a strict usable-text gate. The outcome is:

| State | Pages | Meaning |
| --- | ---: | --- |
| `recovered` | 1 | `guide-to-tandy1000` PDF page 30: heading "Beginning the Sample Session" |
| `blank-scan` | 9 | Nearly uniform white page; no content |
| `no-usable-text` | 12 | Image or photo page without usable text |
| **Total** | **22** | No garbage OCR is counted as recovery |

The single recovered heading was confirmed on the rendered page. The final store
has **6,026 pages with text and 115 without text**, against 2,776 with text and
22 without in 006. The remaining 94 empty pages in the new documents were not
subjected to a separate recovery pass in this campaign.

**Tooling.** [`tools/archive/document_mining.py`](../../tools/archive/document_mining.py)
is now version 1.2.1. It adds three technical-content flags (`technical:api-declaration`,
`technical:assembly-listing`, `technical:table-likely`), content-identity reuse
from a previous store (`--reuse-store`) and the bounded `recover` subcommand.
The merged store carries 65 assembly-listing flags, 12 API-declaration flags,
115 empty-text flags and 964 version-identifier flags.

**Inventory reconciliation.** [archival-research-008-reconciliation.json](archival-research-008-reconciliation.json)
records the private archive inventory summary: 686 candidate files (652 TVDog,
32 reference, 2 SDK upload files), 4 unhashed files, and **35 exact-duplicate
groups covering 70 files** (35 redundant copies). Duplicate examples include two
SDK upload PDFs identical to reference copies, TVDog/reference copies, and text
pairs such as `1400lt.txt` with `lapnews.txt`. Sixty documents select 57 unique
manifest containers; 629 candidate entries were not selected as manifest
containers in this campaign. Category counts in the reconciliation file are:
SDK 11 documents/1,566 pages; DeskMate manuals 10/1,384; hardware and
communications 9/1,400; printing 3/336; third-party applications 9/1,437;
period and ecosystem 18/18.

**Topic and evidence index.** [archival-research-008-topics.json](archival-research-008-topics.json)
has 45 topic queries: the 23 reused from 006 plus 22 for the new subjects. The
published [locator-only evidence index](archival-evidence-index-008.json) was built
from the merged store and passed `verify-index` with no problems. Its
`locators_only` field is true; no excerpt, snippet or document text is present.

## 2. Database, page setup, forms and printing

**F43 — Page setup and database storage.** `PGSetup`, `PGOpt` and `PGMode` define
orientation, margins, double spacing, page pause, control sequences and
graphic/text mode. The notebook margin option is printed as not supported.
`PageSetupDialog` is the standard dialog and returns 0, `000Dh` or `001Bh` for
failure, OK and cancel; it is an alternative to `fil_menu_page`. The 1989
03.03.0x Update Resource adds `GET_PAGE_SETUP` and `SAVE_PAGE_SETUP`, and the
examples file page setup with each database file.

**F44 — Form Manager.** The Form Manager resource uses a header, tag list,
element definitions and a stroke list in a 32K by 32K coordinate space. Near
form calls sit beside the far-pointer Enhanced Form Manager calls.
`eform_bind_init` controls font support and is limited to 03.02+ libraries in the
03.03.0x Update Resource, with font support requiring 03.05+ in the later notes.
A handwritten warning about pre-03.02 lockups on printed 7-43 is recorded as an
annotation, not publisher text.

**F45 — Printer configuration and Print Manager bug.** `PRINTER_CFG` carries the
printer driver filename, auto-LF mode, LPT port number, internal ID, pitch
(10/12/16 cpi) and page pause. `cfg_get_prt_data` returns that configuration and
its printed example tests the first driver byte for empty. The printed Bugs note
says `ptd_preload` with a NULL selection crashes CSR on 03.00-03.02 and shows a
misleading version message on 03.03-03.05; the workaround is to check
`cfg_get_prt_data` first. Printed `prt_get_printer` text says it returns
`CSR_ERROR` when no printer is selected; the rendered page also carries a
handwritten note advising the reader to ignore that return. The annotation is
not treated as specification.

**F46 — Runtime database and driver files.** The rendered runtime file list
pairs `DMDB.R89` with the database control resource required by Help,
`DMDBBLD.RES` with build, `DMDBRD.RES` with read and `DMDBUPD.RES` with update.
This resolves 007 finding F31. The list also gives printer drivers `DMPD1`,
`DMPD2`, `DMPDASCI`, `DMPDIBMM`, `DMPDLASR`, `DMPDS` and the `DMPE` series, video
drivers, resident `.RFD` files, and `COBB.FF1`, `DIXON.FF1` and `MARIN.FF1` face
files. Earlier overview pages use `DBBUILD.RES`/`DBREAD.RES`/`DBUPDATE.RES`
(page 10) and `DMDBBLD.RES`/`DMDBRD.RES`/`DMDBUPD.RES` (page 50). An archive
driver note adds names but is not publisher text.

**F47 — 03.05 addendum.** Install copies fonts to one directory, missing fonts
draw as large block letters, and MS-DOS 2.11 requires `DMFONT` to point to that
directory. Text Options Menu "Printer" fonts are built into the printer and
cannot change point size, width or color; "Outline" fonts allow changes. The
mouse COM-port setting supersedes the Communications COM-port setting, so a COM
port assigned to the mouse is unavailable to Communications.

**F53 — File type and error constants.** File I/O Manager type IDs cover default
(0), ASCII (1), binary (2), spreadsheet (3-8), database (9-12), personal text
(13), personal spreadsheet (14), personal database (15), other product formats
(16-19) and product-specific types (100-109). Error values include out of disk
space 28, file locked 32, destructive/nondestructive abort 101/102, invalid file
type 103, no EEPROM 105 and `DM_ERROR` -1. `DMGUF.H` carries matching constants.

**F54 — Locator corrections and confirmations for 006.** Rendered pages confirm
`DB_NO_PACK` on printed 6-61 (PDF 225) and `DB_TABLE_FULL` on printed 6-62 (PDF
226). PDF page 176 shows the `db_index` definition, not `db_location`.
`cnvrt_to_julian` is printed on 16-5 (PDF 552), not 22-7, and its printed buffer
form is `YYYYDDD0`, identifying the eighth character as ASCII 0. The five-field
`DEFINE_INDEX` cap was not re-read from the rendered page and stays header- and
text-layer-supported; the `db_location` definition remains unfound.

## 3. PSSJ sound toolkit, runtime notes and linker map

**F48 — Toolkit chronology and scope.** The Tandy PSSJ Sound Toolkit ships PDST
release 0.9, dated 18 October 1994 and posted 9 November 1994. It is a descendant
of TDSL (1988-1990), which was made public domain in early 1993 and is
incompatible with PDST. The supported list covers 1000SL/TL/SL2/TL2/TL3, RL/RL2/RLX,
2500/2500SX, Sensation I playback-only and a rare PSSJ card. The notes describe
earlier three-voice Tandy board sound and the later PSSJ digital audio hardware.

**F49 — PSSJ `.SND` layout and compression.** `DISKFMT.N` documents a 1989 `.SND`
format before WAV and VOC: a header with a 44-byte name, format byte `0x80`,
sound count, compression type, rate, bias and reserved fields, then sound blocks
with option, pitch, loop, offsets, lengths and sustain data. It says 1988-1989
DeskMate Sound/Music files are incompatible and the 1990 Sound editor can convert
them. `COMPRESS.N` documents DESKMATE88 as the only compression type, with MUSIC,
SPEECH and ADJUSTABLE modes, precision 0-3, defaults of 12 for speech threshold
and 60 for length, delta-table/run-length/silence methods and a 51-sample
threshold multiplier. The shipped `SOUND.H` defines matching `DISK_HEADER`,
`DISK_SOUND` and `CTYPE_DESKMATE88`.

**F50 — Prototype contradiction.** `SOUND.H` v3(39) and the `.N` manuals disagree:
`snd_compress_part` has five header parameters versus nine in `COMPRESS.N`,
`snd_file_play` has two versus five in `FILEPLAY.N`, and `snd_record` has eight
versus seven in `RECORD.N`. `COMPRESS.N` prose uses header parameter names while
its syntax block has the longer list. The conflict is recorded, not resolved;
which interface matches the shipped library is open.

**F51 — BIOS and hardware portability.** `BIOS.N` documents Int 1Ah sound
services `AH=81h` get port, `82h` input, `83h` output, `84h` stop and `85h`
reinitialize the joystick. `DX` is the rate divisor (larger is slower). Input and
output divisors differ: on 1000SL output `DX` is about 11.5 times input `DX`,
while double-buffered TL2/SL2 use 1:10. Buffers must not exceed 64 KiB or cross
a 64 KiB DMA boundary; DMA completion raises Int 15h `AH=91h`, `AL=FBh`. The
notes claim audio accurate to about 40 kHz (rate value 8).

**F52 — Buffer and timing guidance.** `FILEPLAY.N` says background playback
needs caller buffers added through `snd_addbuf`: about 25 buffers (~56 KiB) at
22 kHz on an 8 MHz 286 1000TL, and about 15 at 5.5 kHz; slower or fragmented
systems need more. The top 128 KiB on enhanced-CGA 1000SL/SL2/TL/TL2 is
dual-ported video memory and is not to be used for code or sound buffers.
Blocking DOS keyboard calls stop playback. `RECORD.N` gives bytes per
millisecond of 22, 11 and 5.5, rounds odd `maxTime` up to even milliseconds and
requires record buffers of at least 100 bytes.

**F55 — Runtime release notes.** The 2 February 1989 notes list retail/runtime
differences from 03.03.01: help-button fix, help queue fix, updated video
drivers and new 40-column drivers, `DMGUF` link order, menu/dialog return-code
collisions, unsigned `EVENT`, a menu builder bug, MERGE broken on 03.03.00 and
missing prototypes. They also list Technical Reference errata pages and a
push-button hotspot correction. These are publisher statements; the errata pages
were not re-inspected in this campaign.

**F56 — Linker map.** The supplied DESK link map shows segment grouping, stack
and free-space lengths, and public symbols including `EXEC_LOADER`,
`EXEC_RESOURCE`, `EXEC_RELOC`, `RES_LOADRES`, `LOADRESOURCE`, `RES_GETBIND`,
`RES_STOREBIND`, `RES_ISLOADED`, `FREERESOURCE`, `AUTOTABLE` and accessory
symbols. These are linked addresses, not executed guest addresses; they support
the named loader/resource entry points without proving calling behavior.

## 4. Historical and ecosystem documents

**F57 — DeskMate 3.0 and PC-Link.** The 27 July 1988 Tandy announcement introduces
DeskMate 3.0 at $99.95 standalone (25-1250) and states that DeskMate was first
introduced in 1984. The PC-Link announcement gives $9.95 per month for evening,
weekend and holiday access, 24-hour access, a free first month and a $29.95
standalone package (25-1255) that includes DeskMate 3.0. PC-Link was provided by
Quantum Computer Services and bundled with 1000SL/TL; PC-Link Plus was 10 cents
per minute. A 9 May 1988 developer bulletin lists supporting publishers and
7,000 Radio Shack stores. Prices and claims are period publisher statements.

**F58 — Tandy 1000 RL.** A July 25 announcement lists the 1000 RL at $599.95
(25-1450) and RLX at $999.95 (25-1451), 15 Home Organizer applications plus nine
others, an 8086 at 9.54 MHz, 512 KiB base memory expandable to 768 KiB, a 720 KiB
3.5-inch drive, a 20 MB SmartDrive option, a $49.95 PS/2 mouse, a $59.95 memory
expansion and a $39.95 SmartWatch. It states MS-DOS and DeskMate are in ROM and
compares three-voice plus 8-bit DAC sound with the PS/1. The inspected dateline
does not print a year and this campaign does not assign one.

**F59 — Book release and advertisement.** The second edition of *Getting the Most
Out of DeskMate 3* by Michael A. Banks is described as covering DeskMate 3.02,
3.03 and 3.5, over 400 pages, Brady Books/Simon & Schuster, catalog 25-1254 at
$21.95. The earlier-edition advertisement lists coverage of versions 3.2 and 3.3.
The two texts refer to different editions and are recorded separately.

**F60 — Third-party leads (provisional).** FilePro import/export formats, Form
Finisher field limits, Music Studio 3 file types and QuickLink II Fax transfer
protocols rest only on embedded PDF text in this campaign. They are recorded as
provisional leads; no third-party page image was inspected.

## 5. Prior-finding updates, crosswalk and backlog

[archival-findings-008.json](archival-findings-008.json) contains 18 findings,
`F43`–`F60`: **15 newly established, 1 corroborating, 1 contradiction and 1
provisional**. It also records `prior_finding_updates` for F15, F16, F17, F18,
F22, F23, F25, F26, F27, F28, F30 and F31. In summary:

- F15/F16/F17/F18: core database and date conversion rules are page-confirmed;
  F16's `DB_NO_PACK`/`DB_TABLE_FULL` page locators are corrected, F17's
  `db_location` locator is withdrawn and F18's printed page and eighth-character
  detail are corrected.
- F22/F23/F26: provisional clauses are now page-confirmed by rendered SDK pages.
- F25/F27/F28: partially page-confirmed; remaining clauses stay provisional.
- F30: the guide's page 10 (3.3) versus page 50 (3.05) R89 contradiction is
  confirmed on the rendered pages and remains unresolved.
- F31: resolved by the rendered runtime file list on page 324.

[archival-runtime-services-crosswalk-008.json](archival-runtime-services-crosswalk-008.json)
has 13 entries, `X17`–`X29`: 1 `resolves`, 5 `supports`, 3 `refines` and 4
`unresolved` (X18, X20, X21, X29). Each entry binds documented findings to an
existing project question, states the interpretation limit and gives a
discriminating experiment with both outcomes. None was executed here.

[archival-research-008-backlog.json](archival-research-008-backlog.json) ranks 13
questions: `P0` covers page-checking the third-party leads and remaining
provisional technical pages, reconciling `.SND` with the existing Sound parser,
checking the PSSJ prototype mismatch and inspecting page setup/`.FFD` storage.
`P1` covers release-tree checks, linker-map mapping, Print Manager error paths,
File I/O type IDs and driver/font pairing. `P2` covers emulator/hardware timing
(separate authorization required), ecosystem packaging cross-checks, PSSJ
redistribution status and triage of the 629 unselected candidate entries.

## 6. Limits and evidence ledger

- **No emulator, no guest and no native application** were used. The producing
  campaign ran no hosted CI; the review-correction round read existing hosted
  failure logs to diagnose the intermittent test and pushed fresh hosted checks
  for the integration reviewer. Every runtime statement is documentary.
  Existing project measurements cited in the crosswalk belong to earlier
  campaigns.
- **Evidence classes are separate.** `page-image-inspected` means the rendered
  page was read; `exact-source-text` means a shipped plain-text header or manual
  source was read exactly; `machine-text-only` means not page-checked. Claims
  that rely on machine-derived text are labelled `machine-text-only` or
  provisional and do not support a `newly-established` finding.
- **Unresolved items stay open.** F50's prototype conflict, F30's R89 date
  conflict, F45's handwritten `prt_get_printer` annotation, the `db_location`
  definition, the five-field `DEFINE_INDEX` cap on a page image and all F60
  clauses are recorded as open leads rather than resolved facts.
- **No private material is in Git.** The private campaign directory holds the
  store, raw OCR, rasters, verification images and helper scripts. Only archive-
  relative locators, public source links, hashes, counts and independent prose
  are published.

## 7. Published deliverables

- Corpus manifest: [archival-research-008-corpus.json](archival-research-008-corpus.json)
- Topic set: [archival-research-008-topics.json](archival-research-008-topics.json)
- Locator-only evidence index: [archival-evidence-index-008.json](archival-evidence-index-008.json)
- Reconciliation and coverage summary: [archival-research-008-reconciliation.json](archival-research-008-reconciliation.json)
- Findings and prior updates: [archival-findings-008.json](archival-findings-008.json)
- Crosswalk: [archival-runtime-services-crosswalk-008.json](archival-runtime-services-crosswalk-008.json)
- Backlog: [archival-research-008-backlog.json](archival-research-008-backlog.json)
- Tool change: [`tools/archive/document_mining.py`](../../tools/archive/document_mining.py)
- Portable tests: [`tests/portable/test_archival_research_008.py`](../../tests/portable/test_archival_research_008.py)
- Usage receipts: [startup](../evidence/agent-usage/freebuff-archival-research-008-20261215-startup.json),
  [completion](../evidence/agent-usage/freebuff-archival-research-008-20261215-completion.json)
  and [review corrections](../evidence/agent-usage/freebuff-archival-research-008-20261215-review-corrections.json)

## 8. Review corrections — 2026-12-15

**Integration.** `origin/main` was merged at `0fe1aad`, including the merged
CI-OPT-005 campaign (#293). The 008 and Draw requalification status sections and
both campaigns' usage receipt entries remain side by side.

**Otsu binarization.** `binarize_grayscale` now maps pixels at or below the
threshold to the dark class (`value <= threshold`), so the threshold returned by
`otsu_threshold` is never discarded into the light class. Two two-tone controls
cover black/white (`0`/`255`) and intermediate grayscale (`40`/`220`) pairs in
`tests/portable/test_document_mining.py`. The tool version is 1.2.1.

**Recovery rerun.** The bounded recovery was repeated on the same 22 unresolved
006 pages at the same 2,400-pixel render setting as the first pass, without
reprocessing the other pages or documents. It again considered 22 pages, tried
78 variants, recorded 0 failures and classified **1 recovered, 9 blank-scan and
12 no-usable-text**. Only four binary-OCR attempt strings changed; none became
usable. The recovered page (`guide-to-tandy1000` PDF page 30) and its heading
are unchanged. Corpus counts therefore remain **6,026 pages with text and 115
without**, with methods 5,813 embedded-text, 146 source-text, 67 OCR and 115
empty. The 11 reused rows in the private store were replaced with the rerun
rows and the 49 new-document rows were left untouched. The reconciliation
summary is unchanged; the evidence index was rebuilt from the updated store
with tool 1.2.1 (the store digest changed because of the four attempt strings),
and `verify-index` reports no problems. All documentary findings are unchanged.

**Intermittent Windows S2 test (issue #221).** The hosted Windows Python 3.13
run on `ff5304f` failed
`test_supervisor_s2_live.TextDispatchTests.test_dependency_requires_completed_outcome_then_freezes_that_outcome`
at the dependency-state assertion with `'blocked' != 'completed'`. The assertion
then did not include the outcome record, so that run's exact reason is not in
the log. The prior hosted failure of the sibling test in
[run 46127649517, job 140925733702](https://github.com/smartyhall/deskmate-formats/actions/runs/46127649517)
(issue #221) prints the same signature and records `reason: 'observation
deadline; execution outcome remains unresolved'` with `turn/start` at
`needs-reconciliation` / `connection-lost`. A local diagnostic that slows only
the durable event-evidence writes reproduces that exact outcome at the test's
old 0.3 s observation budget, and completes when the budget is 5 s. The test
fixture now gives happy-path grants a 5 s observation budget (matching the
sibling driver suite, per issue #147), passes 0.3 s explicitly only to the
fault-injection loop, includes the outcome dict in the failing assertion, and
has the regression `test_happy_path_survives_slow_durable_event_writes`. The
production driver limits and fail-closed branches are unchanged; no assertion
was relaxed. Forty-eight local dependency-dispatch runs (light and 10-way
concurrent load) all completed, and all 14 tests in the supervisor S2 live
module pass.

This campaign is ready for independent review. It does not merge itself. The
updated head triggers fresh hosted checks, which are handed off to the
integration reviewer and were not polled.
