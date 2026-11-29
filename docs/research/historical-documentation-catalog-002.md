# Historical documentation catalog 002

This campaign continued the merged [catalog 001 work](historical-documentation-catalog-001.md)
(PR #231). It finished the ordinary Faxback OCR backlog at the already-qualified
2,000-pixel profile, retried the pages that profile could not read with the
existing 3,000-pixel profile, classified the difficult pages, published an
evidence-linked research lead index over the whole catalog, and inventoried the
catalog, newsletter and CompuServe collections that campaign 001 deferred.

It used no emulator, no VM and no external OCR, analysis or indexing service.
The private catalog, rasters, raw recognition text and the collection archives
stay outside Git. **The public five-document Faxback pilot was not expanded.**
No document text from this campaign is published; the published index carries
locators and evidence classes only.

## 1. Starting state, verified before any write

The catalog 001 checkpoint was checked against the live private catalog with
`document_catalog.py status` and `catalog_verify.py` before this campaign wrote
anything. Every reported figure matched.

| Measure | Catalog 001 checkpoint | Verified at start |
| --- | ---: | ---: |
| Documents | 8,252 | 8,252 |
| Page units | 10,964 | 10,964 |
| OCR rows, three profiles | 545 | 545 |
| Pages with usable recognized text | 485 | 485 |
| Documents with complete OCR state | 385 | 385 |
| Documents still requiring OCR | 668 | 668 |
| Candidate pages still requiring OCR | 784 | 784 |
| Pages attempted with empty output | 16 | 16 |
| Human-reviewed pages | 0 | 0 |
| Failed recognitions | 0 | 0 |

`catalog_verify.py` reported `ok`: SQLite `integrity_check` clean, no foreign-key
violations, exact page enumeration 1..page_count for all 8,252 documents, every
page and derivative row bound to its current source SHA-256, and the full-text
index covering all 10,964 pages. There were no duplicate source-byte groups and
the same five filename/body number conflicts recorded in campaign 001.

The campaign's exclusive ownership, base commit and reserved resources are
recorded in a private campaign registry. The live catalog has one writer: this
campaign. The TVDog mirror is read only.

## 2. Resumed OCR backlog

The 2,000-pixel profile was unchanged: same renderer (PyMuPDF 2.2), resolution,
language (en-US), Windows build (10.0.19045) and worker digest. Resumption
therefore continued the same profile identity
`3e33ede9d66aab134bfa02e509ec31f2e6acfb9d4f2673dc94a2103311fb1324`
instead of creating a fourth OCR profile.

The pass ran as bounded batches in document-number order. Pages commit as they
are recognized, so stopping between batches loses nothing.

| Batch | Pages attempted | Recognized | Empty output | Failures | Documents | Observed wall time |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 260 | 228 | 32 | 0 | 230 | about 6 minutes |
| 2 | 280 | 273 | 7 | 0 | 219 | about 5 minutes |
| 3 | 244 | 240 | 4 | 0 | 219 | about 5 minutes |
| **Total** | **784** | **741** | **26 new** | **0** | **668** | about 16 minutes |

Batch 1 also re-attempted the 16 legacy empty pages, because the skip rule below
was introduced after it started; all 16 were empty again. Batch 3 stopped at 244
pages rather than its 290-page budget because the queue was exhausted.

Throughput was about 1.2 seconds per page on this host, including source
verification, rendering and recognition. The three batches cover every page that
the catalog still listed as requiring OCR. After them, 1,226 of 1,269 candidate
pages carried usable text (96.6%), and 1,010 of 1,053 documents were
OCR-complete. **An exhausted queue is not complete text recovery:** 43 pages had
been attempted and produced nothing usable.

### Resumability and no repeated recognition

Two tooling changes keep a resumed pass honest:

- An empty result is a completed attempt. A later run of the same profile now
  skips a page whose empty result is already recorded, so exhausting a budget no
  longer re-renders the same blank pages on every invocation. `--retry-empty`
  overrides this deliberately.
- OCR receipts are profile-scoped (`<document>:ocr:<page>:<profile prefix>`). The
  earlier key omitted the profile, so a 3,000-pixel attempt could overwrite the
  2,000-pixel receipt for the same page. Existing receipts are preserved as
  recorded; only the lookup accepts both key forms.

After the backlog finished, a further invocation with a five-page budget
attempted **zero** pages (`pages_attempted: 0`), which is the observable evidence
that resumption does not repeat completed recognition.

## 3. Difficult documents

[`tools/archive/ocr_triage.py`](../../tools/archive/ocr_triage.py) classifies
attempted pages from measured features. It reads a catalog and, optionally, the
original PDFs; it never writes to the catalog and never recognizes anything.
Catalog-only classification needs no PDF library, so it also runs against a
read-only snapshot.

| Flag | Meaning |
| --- | --- |
| `rotated-page` | The PDF declares a non-zero page rotation |
| `content-rotation-suspected` | An embedded image is roughly the page rotated a quarter turn |
| `low-resolution-source` | The embedded image is under 150 effective dpi |
| `mixed-text-and-graphic` | The page carries both text and image content |
| `technical-diagram` | The title names a view, assembly, layout or diagram |
| `empty-ocr` | The page was attempted and produced no usable text |
| `dense-table` | At least eight lines, half or more of them numeric |
| `fragmented-recognition` | Five or more lines, mean line under 12 characters, page under 200 characters |

Triage covered all 1,269 candidate pages, with PDF geometry probed for the first
120 candidate documents.

| Flag | Pages |
| --- | ---: |
| `fragmented-recognition` | 577 |
| `technical-diagram` | 179 |
| `mixed-text-and-graphic` | 69 |
| `content-rotation-suspected` | 68 |
| `low-resolution-source` | 68 |
| `empty-ocr` | 43 |
| `dense-table` | 1 |

Recommended actions: 483 pages could be worth a higher render scale, 179 need a
human look, 68 are limited by source resolution, and 539 showed no flag.

Three findings qualify those numbers:

- **The rotation flag is mostly a false positive for text.** The 68
  rotation-suspected pages belong to 64 documents, all catalog listing pages with
  96-dpi embedded images, and **all 68 already produced usable 2,000-pixel text**.
  Faxback 2458, for example, reads as a clean contents list. The flag marks a
  landscape image region inside a portrait page, not sideways text, so no
  rotation correction was justified.
- **Those same 68 pages are bounded by their source.** At 96 effective dpi,
  rendering at 2,400 or 3,000 pixels interpolates; it does not add detail. They
  are recorded as a source-resolution limit rather than an OCR setting to change.
- **Only one page crosses the dense-table threshold** (Faxback 10193). The
  12-page material-safety form used as the stress case in campaign 001 remains
  the real dense-table example; it is measured there, not reclassified here.

### A second OCR engine

None is available. Tesseract is not on the PATH and has no installation under
`C:\Program Files`; `pytesseract` and `easyocr` are not importable; no portable
build exists under the laboratory's tool directories. Nothing was installed, as
instructed, so the Windows `Windows.Media.Ocr` engine remains the only engine
and still exposes no per-word confidence or separate engine version. No
cross-engine comparison is claimed.

## 4. Higher-resolution retry of empty pages

The existing 3,000-pixel profile was the only change: same renderer, language and
worker, therefore its own profile identity
`7b5de1cd8929006958c8950731f38b0d261e3b03914403a4f49478c6b1f00137`.
Earlier rows were kept. All 2,000-pixel results for these pages remain in the
catalog.

A six-page probe established that the approach can help: Faxback 10044 and 10065
page 1 went from zero characters to a readable title block, and Faxback 10193
gained eight characters. Faxback 2730 page 3, 10066 page 1 and 2809 page 2 stayed
empty.

The retry was then applied to every document whose required pages had no usable
text:

| Measure | Result |
| --- | ---: |
| Documents targeted | 38 |
| Pages attempted at 3,000 px | 46 |
| Pages that produced usable text | 31 |
| Pages still empty | 15 |
| Failed recognitions | 0 |
| Pages gaining text that the 2,000-pixel profile could not read | 25 |
| Retry-set rows containing the exact printed document number | 24 of 31 |

The attempt count exceeds the 43 empty pages because a document's other
required pages, already readable at 2,000 pixels, are also candidates for a
new profile. Of the 31 usable rows in this retry, 24 contain the page's own
printed Faxback number. The recovered text therefore identifies the document
even where it is only a heading. It is still not a transcription.

Across the catalog, 43 pages had no usable 2,000-pixel text; after the retry 25
of them carry text and 18 remain empty.

Recovered text is short. Across the 56 usable 3,000-pixel rows, including the
campaign 001 qualification pages, the median is 142 characters; 18 rows are 80
characters or fewer, 17 are 81–200, and 21 exceed 200. Most recovered pages hold
a title block, not body prose. The search index now prefers the newer 3,000-pixel
row for those pages while both profiles remain queryable.

## 5. Research lead index

[`tools/archive/research_leads.py`](../../tools/archive/research_leads.py) turns
the catalog into a lead index. Each topic runs a full-text query and then
requires one of the topic's own phrases to appear on the matched page, so a lead
must both match the query and contain the kind of term the topic is about.

The published index is
[`documentation-research-leads.json`](documentation-research-leads.json). It
contains document numbers, titles, page locators, public archive source URLs,
hit counts, and the text method that matched. It contains **no document text**.

Each lead records its evidence class:

| Evidence | Meaning | Verification recorded |
| --- | --- | --- |
| `reviewed-correction` | Human-corrected transcription | `human-reviewed-correction` |
| `source-text` | Original digital Faxback text | `original-digital-text` |
| `embedded-text` | PDF embedded text layer | `embedded-pdf-text` |
| `raw-ocr` | Machine recognition, unreviewed | `unreviewed-ocr` |

Only the first class is exempt from page verification. Every other lead carries
`verification_required: true`. Because reviewed pages are still zero, **every
OCR-derived lead in this index is unreviewed**, and the index says so rather than
presenting recognition as documentation.

| Topic | Documents matching | Leads returned |
| --- | ---: | ---: |
| File layouts and extensions | 87 | 87 |
| Record structures and database utilities | 36 | 36 |
| Conversion and repair procedures | 215 | 120 |
| Runtime and SDK services | 497 | 120 |
| Application installation | 740 | 120 |
| Printing, graphics, fonts and resources | 746 | 120 |
| Version-specific incompatibilities | 677 | 120 |
| Telecommunications and PC-Link | 624 | 120 |

The cap keeps the file reviewable; the document counts show how much of the
corpus each topic reaches. `research_leads.py query INDEX.json "pc-link"` searches
the built index by topic, title or document number.

### Leads worth following

These are document statements located by the index. They are not native
confirmations, and the quoted wording comes from the original digital text or the
PDF embedded text layer of the cited page.

- **One driver file serves a printer family.** Faxback 4360 page 2 gives the
  DeskMate procedure for the DMP-240: F10 Accessory Menu, then Printer Setting
  (F2), choose `OTHER`, and type `DMPDE.RES` as the driver name. Faxback 4218
  page 2 gives the same procedure for the DMP 250 (26-2886), and Faxback 4255
  page 1 names the same driver for the DMP-204. The DMPDE.RES lead therefore
  spans several printers, not only the DMP-240 recorded in campaign 001.
- **The same boilerplate marks a DeskMate version floor.** Faxbacks 4059, 4060,
  4218, 4255, 4333, 4347 and 4360 all mention a color driver available for
  DeskMate versions 3 and later. The repeated wording across the printer family
  is a version-boundary lead, not seven independent claims.
- **PC-Link is not reached through Telecom.** Faxback 4860 page 2 and 4873 page 2
  state that you do not use Telecom to access PC-Link because DeskMate comes with
  its own access. That is a concrete separation between a DeskMate application
  and the telecommunications program, useful before any PC-Link session is
  planned.
- **FaxMate still depends on a printer driver.** Faxback 5390, already staged in
  the public pilot, requires the IBM Graphics printer selection before FaxMate
  sends or receives from DeskMate. The index connects it to the wider
  printing-lead set.

Follow-on work, none of it undertaken here: locating `DMPDE.RES` in preserved
distributions; reading the DMP-204, DMP 250 and DMP-135/136/137 driver pages in
full; and checking the PC-Link statement against a native DeskMate installation.

## 6. Deferred historical collections

Campaign 001 identified these collections but processed none of them. This
campaign established their source identity and processing state without
extracting them into Git.

[`deferred-collections-manifest.json`](deferred-collections-manifest.json)
defines eight collections;
[`deferred-collections-inventory.json`](deferred-collections-inventory.json)
records the measured identity, produced by
[`tools/archive/collection_inventory.py`](../../tools/archive/collection_inventory.py).

| Collection | Kind | Files | Bytes | Container members |
| --- | --- | ---: | ---: | ---: |
| Radio Shack catalogs 1987–1992 | commercial catalog | 5 | 25,682,590 | 5 PDF |
| Tandy computer catalogs 1985–1988 | commercial catalog | 3 | 38,795,886 | 3 PDF |
| Dealer and vendor catalogs | commercial catalog | 3 | 16,311,387 | 3 PDF |
| Merchandising Newsletter and Memo of the Month | internal newsletter | 1 | 1,979,622 | 1 text |
| Tandy User Group Newsletter, July 1990 | newsletter | 1 | 8,279 | plain file |
| Tandy and Radio Shack news releases | press release | 3 | 12,689 | plain files |
| Tandy Newsletter on CompuServe | CompuServe newsletter | 1 | 267,737 | 182 text |
| Tandy forum message captures | CompuServe capture | 8 | 427,752 | 238 text |

Every file has its exact SHA-256 recorded. Member listings are suppressed for the
two large captures; counts and suffix histograms are kept. None of these
collections is DeskMate-specific throughout: the merchandising newsletter and the
user group newsletter are Radio Shack publications, the catalog PDFs are
commercial catalogs, and the CompuServe captures mix publisher articles with
user-contributed forum messages.

The bounded pilot ran
[`tools/archive/collection_pilot.py`](../../tools/archive/collection_pilot.py),
which measures text that is already present and never recognizes an image.

| Collection | Embedded-text pages | Notes |
| --- | --- | --- |
| Radio Shack catalogs | 23/23, 21/21, 21/21, 20/21, 21/22 | Text layer present; pages are largely image layouts |
| Tandy computer catalogs | 64/64, 56/56, 124/124 | Text layer present throughout |
| Dealer catalogs | 24/24, 12/12, 0/72 | The 72-page PC Enterprises catalog has no text layer at all |
| CompuServe Tandy Newsletter | 182 articles | All 182 carry a subject and capture time; the capture range is a single window, 04/30/97 17:51:25 to 20:03:28 |

Two conclusions follow. The catalog series can be searched without recognition,
so indiscriminate OCR of those PDFs would add risk without adding text. The
`pcecat.zip` catalog is the opposite case: 72 pages with no text layer would need
recognition before any page-level claim, which is why it stays deferred. The
CompuServe newsletter capture is a coherent snapshot of one 1997 evening rather
than a periodical archive.

Rights and privacy: the catalog and newsletter collections remain third-party
publisher material and are not published. The forum captures contain contributor
names and addresses, which stay private regardless of the surrounding licence
position. The July 1990 newsletter invites reproduction with a source credit;
that is a statement in the document, recorded as such, not a licence the project
has verified.

## 7. Coordination, storage and I/O

- **Snapshots for concurrent research.** `document_catalog.py snapshot` writes a
  consistent read-only copy with SQLite's backup API, then validates it and
  records per-table counts, profile identities and its own SHA-256. Three
  snapshots were taken while the live catalog was being written to: mid-pass
  (`3f14c52e…`), post-backlog (`a1af7f87…`) and final (`d5caebd7…`), each with
  `integrity_check: ok`. Concurrent work can read the final snapshot instead of
  the catalog being updated.
- **A read-only query surface.** The published lead index is itself the
  coordination interface: another campaign can search it without touching the
  private catalog at all.
- **Search lag.** The full-text index is rebuilt at the end of each OCR batch, so
  a snapshot taken mid-batch is internally consistent but its search index can
  lag one batch behind its rows. The final snapshot has no such lag.
- **Storage.** The catalog is 107,220,992 bytes. The campaign directory is about
  310 MB, dominated by three snapshots; rasters are temporary and were pruned per
  page. The host had 118 GB free (55% used) before the pass, so no raster set
  threatened capacity and none was retained.
- **I/O.** OCR used one worker at a time. No emulator was started, so nothing
  competed with an emulator campaign. Source files were read and hashed, never
  written.
- **Checkouts.** All work happened in a dedicated worktree on
  `freebuff/historical-documentation-catalog-002`. The primary checkout was
  inspected at startup and left at its committed state; its untracked files
  belonged to another campaign and were not touched. One preparatory file edit
  was made there by mistake and reverted with `git checkout` before any commit,
  and that checkout now shows no modification.

## 8. Publication boundaries

- The five-document Faxback pilot is unchanged. No new document, scan or
  transcription is published.
- The lead index publishes locators, titles, public archive URLs and evidence
  classes. It publishes no recognized text, no excerpts and no identifiers as
  established fact.
- `verification_required` is `true` for every lead except a human-reviewed
  correction, and there are none. A reader is directed to the original page
  before repeating any identifier or procedure.
- The deferred collections are inventoried, not published. Their membership,
  hashes and rights classification are recorded; their content is not.
- The private catalog, raw recognition text, rasters, snapshots and campaign
  registry stay outside Git.

## 9. Verification

Checks actually run in this campaign:

| Check | Result |
| --- | --- |
| Targeted unit tests (catalog, triage, leads, verifier, collections) | 42 tests, all pass |
| Full portable test suite | see the campaign handoff; the suite is long-running |
| `ruff check tools tests/portable` | pass |
| `reuse lint` | 2,190 files, compliant |
| `audit_repository.py` | pass; 4,383 source files checked |
| `catalog_verify.py --hashes` | ok; all 8,252 sources hashed, no missing, size or hash mismatch |
| Resume with a five-page budget | 0 pages attempted, 0 pages recognized |
| Snapshot integrity | 3 snapshots, `integrity_check: ok` for each |
| Website build and tests | see the campaign handoff |

The verifier additionally confirms exact page enumeration for every document, no
stale derivative binding, and full-text coverage equal to the page count. It does
not, and cannot, establish recognition accuracy or human review; the report keeps
those separate.

## 10. Reproduction

The private paths are arguments, not repository constants.

```bash
python tools/archive/document_catalog.py status CATALOG.sqlite
python tools/archive/catalog_verify.py CATALOG.sqlite --originals MIRROR --hashes
python tools/archive/document_catalog.py snapshot CATALOG.sqlite SNAPSHOT.sqlite \
  --note "consistent copy for concurrent research"
python tools/archive/document_catalog.py ocr CATALOG.sqlite --originals MIRROR \
  --rasters RASTERS --pixels 2000 --max-pages 280
python tools/archive/document_catalog.py ocr CATALOG.sqlite --originals MIRROR \
  --rasters RASTERS --pixels 3000 --numbers 10044 10065 --max-pages 24
python tools/archive/ocr_triage.py SNAPSHOT.sqlite --originals MIRROR \
  --probe 120 --output TRIAGE.json
python tools/archive/research_leads.py build SNAPSHOT.sqlite \
  --output documentation-research-leads.json
python tools/archive/research_leads.py query documentation-research-leads.json "DMPDE"
python tools/archive/collection_inventory.py docs/research/deferred-collections-manifest.json \
  --root MIRROR --output docs/research/deferred-collections-inventory.json
python tools/archive/collection_pilot.py docs/research/deferred-collections-manifest.json \
  --root MIRROR --output PILOT.json
```

## 11. Remaining limits

- **18 candidate pages still have no usable text** after both profiles. Of the
  43 pages empty at 2,000 pixels, 25 recovered at 3,000 pixels; the other 18 did
  not. Fourteen documents remain OCR-incomplete and four remain partial. They are
  recorded as attempted and empty, not as documents without content.
- **Recovered text is identification-grade, not transcription.** Median 142
  characters; most recovered pages carry a title block. Nothing in this campaign
  reviewed a page.
- **No second engine exists** on this host, so the single-engine result is not
  cross-checked. The Windows engine reports no confidence values.
- **Dense tables remain unsafe.** One page classifies as dense; the campaign 001
  material-safety form remains the measured worst case, and neither is safe for
  unreviewed publication.
- **The rotation heuristic needs a human.** It flagged 68 pages whose text was
  already readable. It should be read as "a landscape image is present", not
  "rotate this page".
- **The catalogs are inventoried, not indexed.** Their text layers are measurable
  and searchable in principle; only the CompuServe newsletter pilot produced an
  article index, and that index is private.
