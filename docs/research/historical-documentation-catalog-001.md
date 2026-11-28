# Historical documentation catalog 001

This campaign reconciled the privately preserved TVDog Faxback collection,
recovered native and embedded text at page level, qualified the laboratory's
OCR facilities, and prepared a small review set of ordinary Tandy Faxback
documents tied to existing DeskMate research. It did not use an emulator or
send any document to an external OCR, analysis or indexing service.

The private catalog and its derivatives remain outside Git. The public set is
limited to five documents, their byte-exact originals, four normalized UTF-8
source-text derivatives (not OCR), and one rendered scan page. The set is staged
in the current draft pull request; it is not publicly deployed until that change
is merged and the site publication workflow runs. The operator's
[2026-11-21 publication decision](https://github.com/smartyhall/deskmate-formats/issues/154)
governs that set; the documents remain third-party material.

## 1. Corpus inventory and reconciliation

The verified mirror contains 9,973 originals. The Faxback subtree has 8,252
numbered records in the settled index, two other verified entries outside the
numbered naming pattern, and five later PDFs folded into the same numbering.
This campaign cataloged the numbered records only.

| Measure | Result |
| --- | ---: |
| Numbered documents | 8,252 |
| Original digital text (TXT) | 5,774 |
| PDF documents | 2,478 |
| Enumerated page units | 10,964 |
| Distinct source SHA-256 groups | 8,252 |
| Duplicate source groups | 0 |
| Filename/body number conflicts | 5 |
| Distinct catalog-number strings | 3,201 |

A TXT page unit is one form-feed-delimited segment; most TXT records have one.
PDF page counts come from the PDF itself. Every record retains its exact
archive-relative path, source URL, byte size, SHA-256, archive title, catalog
number strings and document type. Printed values and archive metadata live in
separate fields and, where read, in `field_evidence` rows that name the
evidence source.

The five retained filename/body conflicts are 2620/2621, 3138/9996, 5082/5072,
5533/5531 and 5780/5777. Both values remain queryable; reconciliation does not
choose a winner. Zero duplicate source groups means no two numbered records in
this set share exact bytes, not that their prose or editions are identical.

Two catalog-number discrepancies are instructive:

- Faxback 10000 prints **12-104** in its scanned header. The archive title
  index records **12-0104**. The extra zero is archive metadata, not a printed
  fact. OCR read the printed form correctly.
- Faxback 10469 prints **260-2839** in its scanned header. The archive title
  index records **26-2839**. The staged record uses the printed value and
  records the index form as a note. The same index pattern affects the other
  DMP-240 service views.

These are not OCR defects. They show why a catalog number recovered from a
document should not be silently normalized to the title index, and why a
mismatch is a review lead rather than proof of misrecognition.

## 2. Text recovery

Precedence is explicit: reviewed correction, then original digital source
text, then usable embedded PDF text, then raw OCR. A PDF is examined page by
page. The catalog classifies every page as text-only, mixed, incomplete,
image-only, blank or failed; it never infers a whole PDF's status from page
one.

| Page state | Pages |
| --- | ---: |
| Text-only | 9,664 |
| Mixed text and image | 69 |
| Incomplete embedded text | 38 |
| Image-only | 1,162 |
| Blank | 31 |
| Failed extraction | 0 |

Embedded or native text is present on 9,771 pages, or 89.12% of enumerated
page units. At document level, 7,264 records have complete native/embedded
coverage, 42 are partial and 946 have none. Complete now requires the exact
expected page identity set 1..page_count and no failed page; a missing page or a
failed PDF page is partial, so an imported page-one text result cannot certify a
whole multi-page PDF. It does not mean every page contains useful prose, and it
says nothing about OCR review.

Every page, OCR row, transcription and receipt also records the source SHA-256
it was derived from. Reconciliation refuses to rebind an existing document to
changed bytes or a changed format, and completed receipts are reused only when
their source SHA-256 still matches. This prevents a stale extraction, OCR row or
review from qualifying a changed source. The migration is additive: it does not
delete or rebuild existing private evidence.

TXT bodies are decoded as CP437 with replacement only for undecodable bytes.
The original bytes are never rewritten. Normalization collapses layout
whitespace for search while preserving identifiers, punctuation and line
boundaries in the stored raw text. PDF extraction uses PyMuPDF 2.2 on Python
3.13.17; no Poppler dependency is required.

The legacy library supplied 3,988 PDF page-text rows. They were imported with
their original method label and source hash. Native re-extraction then replaced
or supplemented them page by page, so the catalog distinguishes
`pypdf-6.21.4/general-archive-index` rows from `pymupdf-embedded-text` rows.

## 3. OCR qualification

The laboratory has the Windows 10 `Windows.Media.Ocr` engine in en-US, driven
through the existing PowerShell worker. Tesseract is not installed and no
portable build was obtained, so no second engine was compared. The Windows API
exposes neither per-word confidence nor a separate engine version here. The
campaign used PyMuPDF 2.2 for rendering instead of the earlier pilot's Poppler
26.07.0.

The qualification corpus was eight documents and 22 pages:

- Faxback 10000–10002: radio and clock-radio parts views.
- Faxback 10391: DMP-130 printer views.
- Faxback 10469 and 10470: DMP-240 printer views.
- Faxback 10550: LP 950 laser-printer frame views.
- Faxback 3144: a 12-page material-safety form, used as the dense-table and
  small-type stress case.

Each page was rendered as 8-bit grayscale at 2,000, 2,400 and 3,000 pixels on
the long edge. The runs took 36, 25 and 29 seconds of wall time respectively,
including worker startup; all 66 page-profile rows were recognized and there
were zero failures.

Fourteen short passages were transcribed after visual inspection of the
rendered pages, then compared with normalized OCR using a fixed-length
sliding-window Levenshtein character error rate (CER). The passages cover the
three headers and representative form labels and sentences.

| Profile | Mean CER, 14 passages | Header CER | Worst passage |
| --- | ---: | ---: | ---: |
| 2,000 px | 0.1289 | 0.000 | 0.476 |
| 2,400 px | 0.1266 | 0.000 | 0.577 |
| 3,000 px | 0.1183 | 0.000 | 0.619 |

All three profiles read the parts-view headers exactly, including model names,
catalog numbers and document numbers. On the dense safety form, recognition
ranged from exact for isolated short labels to more than half the characters
wrong on cramped multi-column text. Whole-page similarity between profiles was
only 0.506–0.553, largely because line segmentation and reading order changed.

Identifiers were checked separately from prose. Of 66 page-profile rows, 29
contained the exact printed document number. Catalog matching against the
archive index succeeded on 18 rows, but that measure is confounded by the
printed/index discrepancies above; it is not an OCR accuracy score.

**Qualification result:** 2,000 px remains the default. It already read the
identifiers and headings exactly, while 3,000 px improved mean CER by about one
percentage point at higher cost. Dense form text is not safe for unreviewed
publication at any tested resolution, and OCR confidence alone would not
establish correctness even if the engine exposed it.

The measurement receipt, including profile hashes and limitations, is kept
privately as `ocr-quality.json` beside the catalog.

### Sustained private pass

After qualification, the same 2,000 px profile was run across the remaining OCR
candidates in document-number order. The pass was stopped at a coherent cutoff
after 501 distinct page identities from 401 documents. Together with the two
comparison profiles on the 22-page qualification corpus, the catalog holds 545
OCR rows. Sixteen of those identities contain only whitespace after
normalization; their raw worker output is retained but they are classified as
empty output, leaving 485 usable pages and 385 documents with complete OCR
state. There were zero failed recognitions. Pages are committed as they are
recognized, so stopping the worker did not lose completed work. Recognition
coverage is not transcription accuracy, and neither is a human review: the
corrected-page count is zero.

At the cutoff, 385 of the 1,053 documents that needed OCR were complete, 668
still needed OCR and 784 candidate pages remained. That is 485 of 1,269
candidate pages (38.2%) with usable recognized text. The remaining queue is
recorded and resumable; it is not reported as complete text recovery. OCR
completion is determined from the exact required page identities, not from a
count of arbitrary rows; whitespace-only output and failed attempts do not
count as recognized text.

## 4. Resumable catalog and search

[`tools/archive/document_catalog.py`](../../tools/archive/document_catalog.py)
provides the campaign pipeline. Its subcommands are `reconcile`, `extract`,
`ocr`, `status`, `search`, `export`, `publication` and `transcribe`.

- Work is keyed by source SHA-256, page number and a configuration hash that
  includes renderer, resolution, language, Windows build and worker digest.
- Receipts are idempotent only for the same source identity. Re-running skips
  completed extraction and OCR units when their source SHA-256 matches; a
  changed profile creates a separate OCR identity, and changed source bytes are
  refused pending explicit reconciliation.
- Every OCR row binds the raster SHA-256, source document, page, profile,
  language and engine. Rasters are temporary; the raw text and hashes persist.
- Raw OCR lives in `ocr_page`. Reviewed corrections live in `transcription`
  with edition `corrected`; source text uses edition `source`. `page_text` is
  the query surface and records which method supplied each page.
- SQLite FTS5 indexes page text with document number and page locator. The
  `search` command prints ranked page hits; `export` emits one document's
  metadata, pages and evidence as JSON.
- Reconciliation recomputes document text state from page records, so resuming
  cannot silently replace derived coverage with a stale legacy count.
- OCR usability means non-whitespace normalized text. Rows containing only
  newlines, tabs or spaces remain as raw evidence but do not count as recognized
  pages, completed work or indexable text; full-text indexing selects the newest
  usable OCR profile instead of a newer empty result. Re-extraction and
  reconciliation recompute OCR state from retained same-source page identities;
  incomplete page enumeration or a failed extraction page is recorded as
  unknown, not as no OCR required.
- A corrected transcription counts toward human-reviewed coverage only with a
  current page and source identity, a non-empty reviewer and review timestamp.
  An empty correction is accepted only as an explicitly documented reviewed
  blank-page disposition. Search indexing applies the same predicate: only a
  reviewed page may override source or OCR text as `reviewed-correction`, while
  an unreviewed draft remains non-indexed and a reviewed blank page remains a
  review disposition without fabricated text.

The private schema keeps stable IDs (`faxback:04347`), archive path and URL,
source identity, printed and catalog titles, publisher, page count, document
type, format, catalog numbers, hardware and software candidates, text and OCR
states, uncertainty notes, relations, research links and publication
disposition. Absence of a printed date is recorded as unknown; candidate date
lines from the legacy index remain labelled as candidates.

Example private queries:

```bash
python tools/archive/document_catalog.py status CATALOG.sqlite
python tools/archive/document_catalog.py search CATALOG.sqlite "DMP-240 driver"
python tools/archive/document_catalog.py export CATALOG.sqlite 4347
python tools/archive/document_catalog.py publication CATALOG.sqlite --mark 4347 \
  --state eligible --reason "DeskMate color driver"
```

## 5. Publication set prepared for review

Five ordinary technical-support documents are staged under
`historical-documents/` in this draft. Four are original digital text, with a
normalized UTF-8 derivative and no OCR. One is a scanned parts view, with the
original PDF and a page PNG and no transcription. The originals stay byte-exact;
the UTF-8 derivatives are normalized text and are not byte-exact encodings.

| Document | Route (draft) | Historical identity | Text status | Research connection |
| --- | --- | --- | --- | --- |
| Faxback 4347 | `/historical-documents/faxback-4347/` | DMP-240 DeskMate color driver, catalog 260-2839 | Original digital text | Printing and DeskMate 3 compatibility |
| Faxback 5390 | `/historical-documents/faxback-5390/` | FaxMate DeskMate usage, catalog 250-3063 | Original digital text | FaxMate and printing requirements |
| Faxback 1209 | `/historical-documents/faxback-1209/` | Music instrument creation, Tandy 1000 TL, catalog 250-1601 | Original digital text | Native Music and Sound research |
| Faxback 1229 | `/historical-documents/faxback-1229/` | Music instrument creation, Tandy 1000 TL/2, catalog 250-1602 | Original digital text | Separate TL/2 edition |
| Faxback 10469 | `/historical-documents/faxback-10469/` | DMP-240 printer parts view 1 | No transcription | DMP-240 hardware family |

The manifest records source URL, exact size and SHA-256, catalog title, printed
identity where read, text quality, review note, provenance, rights note and
research links. The audit requires exactly one original whose format, digest and
size match the declared source, exactly one text derivative when text is
published, and exact page coverage for page images. It rejects missing or
duplicate originals, inconsistent identities, malformed coverage and the
unreviewed `raw-ocr` state. Each document page shows the original, its text
status and links to the relevant research page; those research pages link back
to the documents. The site index groups the documents under one compact
navigation entry instead of expanding the primary sidebar, and the sitemap lists
the hub and all five routes.

Original Tandy documents and any faithful transcription remain third-party
material. They are classified `LicenseRef-Third-Party-Tandy-Faxback`, not
GPL, Creative Commons or Apache. The site footer and each document page repeat
that distinction. The project claims no endorsement by Tandy or Radio Shack.

Faxback 10469 is deliberately staged without text. Its OCR is legible for
the header but the page is a pictorial parts view; presenting callout OCR as a
transcription would add no reliable prose and would invite misreading. The
original scan is available for inspection, and the page states that no
transcription is offered.

## 6. Research findings and leads

These findings are document statements or catalog observations; they are not
native runtime confirmations.

- **DeskMate color printing.** Faxback 4347 identifies `DMPDE.RES` as the
  DeskMate color driver for the DMP-240 and requires DeskMate 3 or later. It
  gives a diskette-based installation path. This is a concrete file-level lead
  for the printing compatibility record and for checking preserved DeskMate
  distributions for the named resource.
- **FaxMate needs a printer driver.** Faxback 5390 requires the IBM Graphics
  printer selection before sending or receiving from DeskMate. This couples a
  telecommunications workflow to a specific emulated printer configuration and
  is a useful acceptance condition for any future FaxMate reconstruction.
- **Music instrument capture is edition-specific.** Faxbacks 1209 and 1229
  describe the same sampling workflow for the 1000 TL and TL/2, with separate
  catalog numbers 250-1601 and 250-1602. The texts are otherwise substantially
  the same procedure. The edition split should be retained in any Music
  comparison; it is not evidence that the two machines share an audio path.
- **DMP-240 documentation is a family, not one leaflet.** The catalog contains
  control codes, errors, features, macros, menu settings, pinouts, Print Shop
  instructions, RAM upgrade, ribbon, self-test, specifications, drivers and
  four service views (10469–10472). Faxback 4347 is the DeskMate-specific edge
  into that family. Only view 1 is staged here; the other views remain
  private leads.
- **Leading zeros are metadata hazards.** The archive index supplies 12-0104
  for a document that prints 12-104, and 26-2839 for a scan that prints
  260-2839. Any future identifier matching must compare both forms and record
  which one is printed. Automatic zero-padding would create false matches and
  hide real catalog discrepancies.
- **Title index and contents differ.** The five retained number conflicts and
  the two zero-padding cases show that archive titles are discovery metadata,
  not authoritative transcriptions. Product and version claims should cite the
  printed page, not the filename or index title alone.

Follow-on work that this campaign did not undertake: locating `DMPDE.RES` in
preserved distributions; verifying FaxMate's printer requirement in a native
session; comparing the TL and TL/2 Music procedures against hardware manuals;
and reading the remaining DMP-240 service views for part numbers. Each needs
separate evidence and, for native work, separate authorization.

## 7. Historical catalogs and period literature

The preserved acquisition candidates include `mm.zip`, `cistanne.zip`,
`expsoft.zip`, the 1987–1992 Radio Shack catalogs, `rssoft86.zip`,
`rssoft87.zip`, and the Color Computer catalogs. This campaign did not claim
membership or index those archives: no catalog or newsletter page was processed
in the sustained pass. They remain a clearly identified backlog for a later
campaign, and their contents must be confirmed from the actual archive members
before any product, price or release claim is made.

## 8. Verification, storage and limits

The site's document unit tests cover manifest identity, source URL policy,
asset existence and hashes, slug rules, text-status rendering, navigation and
the third-party rights label. The audit's synthetic negative tests reject
missing or duplicate originals, source-identity mismatches, malformed text
coverage and the unreviewed `raw-ocr` status. The site builds with 72 files, the
generated link/fragment check reports 69 HTML pages, 3,506 internal references
and zero issues, and the sitemap and search index include the hub and all five
routes. The repository audit counts 4,341 source files, 343 application-
generated fixtures, 31 listening WAVs, 558 Draw comparison artifacts, 128
documentary site images and 10 Faxback assets; it passes. REUSE lint passes
over 2,169 files and recognizes the new third-party classification.

The targeted browser qualification explicitly requested the hub and all five
routes with the desktop, mobile, reflow and no-JavaScript profiles, plus axe
checks. Chromium and WebKit produced 48 successful renderings with 0 failures,
0 inconclusive results and 0 axe violations. Firefox could not launch because
the host lacks its system libraries; that engine is reported as skipped, not as
a pass.

The private working store is about 353 MB: the SQLite catalog is about 100 MB,
the campaign virtual environment accounts for most of the remainder, and page
rasters are transient. OCR text adds only megabytes. No database, raster, raw
OCR dump or complete transcription is in Git.

Observed host timing: campaign storage was created at 16:03 local, the baseline
receipt was written at 16:16, the three qualification profiles ran at
16:21–16:23, and the sustained OCR pass ran from 16:27 to 16:36. Reconciliation
takes about 20 seconds on a warm catalog. The bulk extraction pass was not
instrumented end to end, so no exact total is claimed; the timestamp interval
is the honest elapsed evidence.

Remaining limits:

- 668 documents and 784 pages still require OCR after the sustained pass.
  Pages that remain unprocessed are reported by `status`, not silently treated
  as empty.
- No manual full-document transcription exists. Reviewed transcription count
  is zero; no OCR is published as corrected text.
- Tesseract and any independent engine comparison are unavailable. The
  PowerShell worker reports no confidence values.
- Dense tables, rotated pages and mixed text/scan pages were sampled, not
  exhaustively solved. Page-level classification identifies them for review.
- The five staged documents are a bounded pilot, not an expansion of public
  coverage to the whole corpus. Broader publication still requires OCR
  qualification and operator approval under issue #154.

## 9. Reproduction

```bash
python tools/archive/document_catalog.py reconcile CATALOG.sqlite \
  --index FAXBACK.sqlite --library LIBRARY.sqlite --originals MIRROR
python tools/archive/document_catalog.py extract CATALOG.sqlite \
  --originals MIRROR
python tools/archive/document_catalog.py ocr CATALOG.sqlite \
  --originals MIRROR --rasters RASTERS --pixels 2000
python tools/archive/document_catalog.py status CATALOG.sqlite
python tools/archive/ocr_qualify.py CATALOG.sqlite --numbers 10000 10469 3144 \
  --profiles PROFILE_A PROFILE_B PROFILE_C
python tools/archive/publish_faxback.py CATALOG.sqlite \
  --originals MIRROR --manifest website/faxback-documents.json \
  --numbers 4347 5390 1209 1229 10469
```

The private paths are deliberately arguments, not hard-coded repository
locations. The public site consumes only the reviewed manifest and the staged
assets.
