# Archival research 005 — historical documentation recovery, OCR, and evidence indexing

This campaign recovered page-level text from ten high-value documents that sat
outside the existing Faxback catalogue, built a machine-readable index that keeps
every hit bound to a document and page, and separated what the documents
actually establish from what a reader still has to check. It used no emulator,
no VM, no external OCR or indexing service, and it re-recognised no Faxback page
that campaign 002 had already processed.

The corpus text, the recognizer output, and the rendered page images stay
private. What is published is document identity, provenance, hashes, coverage
counts, locators, and independently written findings.

## 0. Predecessor campaign and what was recoverable

The assignment succeeds an interrupted Antigravity archival research campaign.
Both Antigravity branches were inspected before any new work:

| Branch | Tip | Relationship to `origin/main` |
| --- | --- | --- |
| `antigravity/gemini-flash-document-mining-001` | `7290f5e` | ancestor, 0 commits ahead, 109 behind |
| `antigravity/gemini-pro-process-tree-001` | `7290f5e` | identical tip, same relationship |

Its worktree at `.../antigravity/worktrees/deskmate-formats/historical_documentation_mining`
was inspected read-only and reported **zero** modified or untracked paths. The
campaign left no commits, no staged work, and no uncommitted files in that
checkout, so nothing was recovered from it. It was neither modified nor pruned,
and this report claims no result on its behalf.

What this campaign did inherit is the merged documentation work of the two
Freebuff cataloguing campaigns, which is cited throughout: the
[Faxback catalogue and OCR qualification](historical-documentation-catalog-001.md)
and the [completed OCR backlog and lead index](historical-documentation-catalog-002.md).
Those campaigns covered the numbered Faxback subtree only — 8,252 documents and
10,964 page units. Everything below is material they did not catalogue.

## 1. Why this material was still uncovered

Campaign 002 closed the Faxback OCR backlog and published a lead index over it,
but its own limits section records the gap this campaign addresses: the
catalogues, newsletters, SDK material, manuals, and utility collections were
inventoried at best and never mined. The TVDog mirror's own `documents`
directory alone holds 293 files — 148 plain texts and 144 archives — of which
none is a Faxback number, and the `wares` tree holds a complete DeskMate
Development System that no campaign had opened.

Priority was therefore given to material that answers questions the format
research is actually blocked on: SDK and runtime interfaces, distribution
identity, font installation, telecommunications, and version boundaries.

## 2. Selected corpus

Ten documents, chosen as coherent units rather than as a convenience sample.
Four are document *groups*, where one archive holds a set of related files and
each member becomes a page with its own locator and digest.

| ID | Document | Pages | Text source | Container SHA-256 (short) |
| --- | --- | ---: | --- | --- |
| `sdk-technical-reference` | DeskMate Development System Technical Reference 03.05 replacement pages | 945 | PDF text layer + 2 OCR pages | `28c1fe248800e1a2` |
| `sdk-development-guide` | DeskMate Development System Development Guide (Cat. No. 25-1351) | 493 | PDF text layer | `2f573eb49e79ffb4` |
| `sdk-api-headers` | Development System 3.03 API header set (15 `.H` files) | 15 | plain text | `924a25c479b69a2c` |
| `sdk-pssj-sound-api` | PSSJ digital sound toolkit API and documentation set | 10 | plain text | `3085a225a5138f31` |
| `sdk-tandy-sound-toolkit` | Tandy Sound Toolkit with DeskMate accessory demo | 19 | plain text | `892bfc3c0922f709` |
| `sdk-runtime-notes` | Runtime disk notes (`DMVID.DOC`, `INSTALL.TEM`) | 2 | plain text | `96efe3c722658b8a` |
| `tandy1000-programmers-reference` | Tandy 1000 Programmer's Reference Manual | 251 | text layer + 10 OCR pages | `ad522caff5256888` |
| `tandy1000-technical-reference` | Tandy 1000 Technical Reference Manual | 497 | text layer + 2 OCR pages | `518dcdbe38322b36` |
| `guide-to-tandy1000` | A Guide to the Tandy 1000 (DeskMate tutorial and reference) | 337 | text layer + 26 OCR pages | `bc7dfc77312152da` |
| `express-publisher-manual` | Express Publisher for DeskMate user manual (Version 7.0) | 216 | PDF text layer | `b612fae43988e5be` |

Full container and member digests, archive-relative paths, and public source
URLs are in [`archival-research-005-corpus.json`](archival-research-005-corpus.json).
Every document was re-hashed at extraction time; `verify` reported `ok` for all
ten containers.

One cross-check is worth recording. The `EPMan.zip` container hash computed here,
`b612fae43988e5be0223689beab240396510281bb0f477c13e24cea8a4831f4e`, is identical
to the digest already recorded in the
[Express Publisher application-library page](../ecosystem/application-library-express-publisher.md).
Two campaigns hashed the file independently and agree, which means the manual
mined here is the same artifact the native Express Publisher work describes.

## 3. Processing and accounting

[`tools/archive/document_mining.py`](../../tools/archive/document_mining.py) drives
the campaign. It reads a manifest, refuses any container whose size or SHA-256
differs from the record, refuses a container path outside the archive root,
extracts text that is already present, optionally recognises pages that carry
none, and builds the topic index. It never writes to the archive, never executes
archived content, and imports PyMuPDF only for PDF documents, so the portable
tests need no PDF dependency.

The index is built from a text store that has to bind back to the manifest. Each
record must name a manifest document and carry that document's container digest,
and its member list, page count, page numbering, locators and text methods must
agree with the document's kind. A record that is stale, duplicated, foreign,
missing or inconsistent stops the run, and the index records the manifest digest,
the store digest and every source identity so a later reader can re-check it.
Index output is locator-only by default; matched text requires
`--private-excerpts`, and `verify-index` re-checks a published index.

| Measure | Result |
| --- | ---: |
| Documents | 10 |
| Page units | 2,785 |
| Pages with usable text | 2,763 (99.2%) |
| Pages from a PDF text layer | 2,677 |
| Pages from plain-text sources | 46 |
| Pages recovered by OCR | 40 |
| Pages still without text | 22 |
| OCR page attempts | 62 |
| OCR attempts that produced usable text | 40 |
| Human-reviewed pages | 0 |

Per document:

| Document | Pages | Text layer | Plain text | OCR | Empty |
| --- | ---: | ---: | ---: | ---: | ---: |
| `sdk-technical-reference` | 945 | 943 | – | 2 | 0 |
| `sdk-development-guide` | 493 | 493 | – | 0 | 0 |
| `sdk-api-headers` | 15 | – | 15 | 0 | 0 |
| `sdk-pssj-sound-api` | 10 | – | 10 | 0 | 0 |
| `sdk-tandy-sound-toolkit` | 19 | – | 19 | 0 | 0 |
| `sdk-runtime-notes` | 2 | – | 2 | 0 | 0 |
| `tandy1000-programmers-reference` | 251 | 225 | – | 10 | 16 |
| `tandy1000-technical-reference` | 497 | 495 | – | 2 | 0 |
| `guide-to-tandy1000` | 337 | 306 | – | 26 | 5 |
| `express-publisher-manual` | 216 | 215 | – | 0 | 1 |

The 22 pages that remain empty are enumerated, not guessed at. They are 16 pages
of the Programmer's Reference (`8, 10, 150, 152, 160, 162, 164, 174, 190, 192,
216, 218, 226, 236, 237, 238`), 5 of the Tandy 1000 guide (`30, 121, 128, 148,
247`), and page 2 of the Express Publisher manual. All were attempted; none was
silently treated as blank content.

OCR reused the engine and worker that campaign 001 qualified —
`Windows.Media.Ocr` in en-US through `faxback_winocr.ps1`, rendered by PyMuPDF
2.2 in grayscale at a 2,000-pixel long edge, one worker at a time. No new
engine, resolution, or language was introduced, so no new OCR profile needed
qualification. The worker still exposes no per-word confidence.

## 4. OCR and text-layer uncertainties

The most important uncertainty finding is about the PDF text layers, not about
the campaign's own recognition. The three large PDFs do not contain publisher
digital text: they contain a machine text layer produced when the archive
scanned them. It is uneven in ways that break naive searching.

- **Exact phrase search fails on 266 of the 945 Technical Reference pages**, which
  contain runs of single-letter tokens where the real text is a word — `f o rm`,
  `s t r u c t`, `snd . decompress . part`. A search for `Sound Manager` returns
  nothing on a document that plainly has a sound chapter. Tolerant patterns
  (`snd[_ -]?play`) find the material; exact ones do not.
- **Line-breaking and reading order shift within a page.** Dotted leader lines in
  the tables of contents are recognised as separate tokens, so a contents entry
  and its page reference can be separated by punctuation that the print does not
  contain.
- **Some identifiers are corrupted in ways that look like real values.**
  `Riplace` for `Replace`, `03;05` for `03.05`, and `AECH FastFont` for `Atech
  FastFont` all appear in the text layer. None of these is a printed form and
  none should be quoted as one.
- **No page contained U+FFFD**, so the replacement-character flag never fired on
  this corpus. The unevenness here is spacing and misrecognition, not encoding
  loss. That is also why a clean flag set is not evidence that a page read
  correctly.

The campaign's rule follows from this: a machine-text claim about an identifier,
a version, a hexadecimal value, a filename, or a procedure is recorded as
unverified unless the rendered page was inspected or a plain-text publisher file
carries the same fact. Four findings met that bar for a page image — `F01`, the
manual page in `F02`, the annotation in `F03`, and the page 21-13 locator in
`F06`, whose layer mangles the identifiers it names. Exact plain text is kept as
a separate class rather than folded into page images: the shipped headers carry
`F04`, `F05`, `F02`'s `DMDB.H` locator and `F06`'s PSSJ locator. Everything else
is `machine-text-only`.

Each locator carries its own evidence and verification class, because one
finding can rest on a rendered page and a header at the same time, and the two
are not the same kind of check.

## 5. Findings

Findings live in [`archival-findings-005.json`](archival-findings-005.json) with
their locators and a per-locator evidence and verification class. Summary:

**Newly established.**

- **Express Publisher caps loaded typefaces at twelve** and names Cobb, Marin,
  and Dixon as the DeskMate faces it works with; additional Atech FastFont faces
  are purchased by coupon and installed with its `INSTALL` program (manual page
  113, printed page 97; page image inspected). This is the first document-level
  account of the registration path the native campaigns could not reach.
- **The CSR accessory codes are published directly** in `CSRBASE.H`:
  `ACC_CALC` `0x00`, Note Pad and Corkboard both `0x02`, the calendar `0x03`,
  Clipboard `0x04`, Colors `0x05`, Comm `0x06`, Date/Time `0x07`, Mouse `0x08`,
  Printer `0x09`, Help `0x0A`, Page Setup `0x0B`, Phone `0x0C`, DeskLink `0x0D`,
  Video `0x0E`, Task Switch `0x0F`, Spell `0x10`, Alarm `0x11`, Setup `0x12`,
  Talk `0x13`, `ACC_TODO` `0x14` and `ACC_MORE` `0x15`, with `0x01` left
  undefined for MS-DOS parameter reasons. The codes are the header's own
  identifiers; the calculator (`ACC_CALC`) and the calendar (`ACC_CAL`) are
  separate.
- **The CSR holds fixed low-memory entry points**: segment `0` offsets `0x0384`
  and `0x0386` carry the task-independent and per-task data block addresses, and
  the executive must keep the second current.
- **Tandy supported DeskMate developers online through PC-Link**, and the
  Development Guide routes registered developers to the PC-Link Connect Guide
  shipped with DeskMate 3 (pages 57–58).

**Corroborating.**

- **The Database Resource constants match across two independent sources.** The
  printed page (Technical Reference page 6-4) and the shipped `DMDB.H` agree on
  `MAX_REC_SIZE 1020`, `MTABS 20`, `MCOLS 40`, `MQLINES 12`, `MSORT_FLDS 5`, and
  20-character names.
- **The Tandy Digital Sound Library and the PSSJ toolkit are the same API.**
  Printed page 21-13 declares `snd_compress_part` and states that only one
  compression type currently exists, `CTYPE_DESKMATE88` — the same identifier the
  PSSJ header defines as `0`. That page's text layer reads `snd-compressjart` and
  `CTYPE DESKMATE88`, so the claim is recorded as page-image evidence rather than
  machine text.
- **The Tandy 1000 guide corroborates the communications model** in `CSRCFG.H`
  from a different publisher document, and gives the period hardware rule: a
  300-baud modem board, or an RS-232 option board plus an external modem.

**Contradiction worth recording.**

- **The "DeskMate Technical Reference" is a 03.05 replacement-page packet, not a
  continuous manual.** Its first two pages are section-by-section lists of pages
  to replace or add, including one section replaced in full, and its body is
  numbered by section (`Page 6-4`, `Page 21-13`). Citing it as one coherent
  edition, or citing a PDF page number without the section page, would
  misrepresent it.

**Leads, explicitly not facts.**

- A **handwritten** marginal note on page 6-4 claims the maximum numeric field is
  39 characters. The handwriting is legible on the rendered page, but it is a
  previous owner's annotation, not printed text, absent from the header, and its
  region of the page resolves in the text layer only as OCR noise, so it is
  recorded as page-image evidence alone. It is a bounded testable lead, not a
  constraint to implement.

## 6. Comparison with existing project knowledge

| Existing position | This campaign |
| --- | --- |
| Copying structurally valid FF1 files into the Express Publisher font directory did not register them | Provides the documented path: a coupon-supplied face set installed through `INSTALL`, with a twelve-face ceiling |
| Note Pad and Corkboard were identified as sharing one persistent buffer | Independent API-level support: both accessories are assigned code `0x02` |
| `DMPDE.RES` and printer-family leads came from Faxback documents | Untouched here; the SDK headers add no conflicting printer statement, and `CSRCFG.H` gives the configuration record that carries a driver filename |
| FF1 outline fonts are the desk study's font model | The CSR forms resource uses stroke-defined form fonts; the Technical Reference contains no FF1 material, so the two systems must stay separate |
| Sound research rests on native captures and the listening suite | Adds a documented API and compression identifier, with no claim about on-disk SND layout |
| PC-Link compatibility with Commodore QuantumLink is a hypothesis | Adds only that Tandy attributes PC-Link to Quantum Computer Services; the protocol question is unchanged |

No existing statement was corrected or withdrawn by this campaign.

## 7. Publication boundaries

- **No document text, transcription, or recognised text is published.** The
  published index contains document IDs, titles, page locators, hit counts,
  evidence classes, flags, and the manifest and source digests it was built
  from. Locator-only output is the tool's default, and the published file
  declares `locators_only: true`. Excerpts exist only in a private index built
  with an explicit `--private-excerpts`.
- **No scanned page, manual, or manual excerpt is published.** The three pages
  rendered for verification are third-party manual pages and stay private; the
  Express Publisher manual itself is not redistributed. Visual exemplars are
  therefore **not applicable** to this campaign — not because no images exist,
  but because the only relevant images are third-party pages this project may not
  publish.
- **The PSSJ toolkit carries its own restriction.** Its header states
  "Copyright 1994 Frank Durda IV, all rights reserved. Commercial use is
  restricted." Only the existence of its API and the names of its entry points
  are reported; no toolkit text is reproduced.
- The corpus manifest publishes archive-relative paths, public source URLs, and
  measured digests only. Private local paths are supplied at run time.

## 8. Verification

| Check | Result |
| --- | --- |
| `python -m unittest tests.portable.test_document_mining` | 55 tests, pass |
| `verify` over the corpus manifest | 10 containers, all `ok` |
| Container re-hash at extraction | all ten match the manifest |
| `verify-index` against manifest and store | `verified: true`, 0 problems |
| Topic hit totals against the previous published index | identical |
| Express Publisher manual digest against the ecosystem catalogue | identical |
| Page-image inspection | 4 findings across three rendered pages |
| Committed findings locator audit | every locator resolves in the store |
| Published index content scan | 0 excerpts, 0 private paths, 0 text fields |

What was **not** done: no full transcriptions were produced, no page was
human-reviewed into the catalogue, no native or emulated confirmation was
attempted, and the full portable suite was left to hosted CI.

## 9. Reproduction

The private paths are arguments, never repository constants.

```bash
python tools/archive/document_mining.py verify docs/research/archival-research-005-corpus.json \
  --root MIRROR
python tools/archive/document_mining.py extract docs/research/archival-research-005-corpus.json \
  --root MIRROR --output STORE.jsonl --ocr --rasters RASTERS
python tools/archive/document_mining.py status STORE.jsonl
python tools/archive/document_mining.py index docs/research/archival-research-005-corpus.json \
  --store STORE.jsonl --topics docs/research/archival-research-005-topics.json \
  --output INDEX.json --max-per-topic 60 --private-excerpts
python tools/archive/document_mining.py index docs/research/archival-research-005-corpus.json \
  --store STORE.jsonl --topics docs/research/archival-research-005-topics.json \
  --output docs/research/archival-evidence-index-005.json --max-per-topic 5
python tools/archive/document_mining.py verify-index docs/research/archival-evidence-index-005.json \
  --manifest docs/research/archival-research-005-corpus.json --store STORE.jsonl
```

Index output is locator-only unless `--private-excerpts` is given, which is what
makes the published index safe to commit; `--public` still parses as a
deprecated no-op. `verify-index` refuses an index that carries matched text or
whose documents, container digests or page counts disagree with the manifest.

## 10. Independent-review corrections

Independent inspection of pull request 262 found that the index builder accepted
a store without proving it belonged to the manifest, that matched text was
emitted unless a flag suppressed it, and that two findings attributed to the
text layer wording the layer does not contain. The corrections below are
confined to the tool, the index, the findings and the tests. The corpus, the
extraction results and the page counts are unchanged, and no page was recognised
again.

**Store binding.** `build_index` validates the store before collecting a hit and
refuses a record that is stale, duplicated, foreign, missing, inconsistent with
its kind, or whose container digest, container path, member list, member digests,
page count, page numbering, locators or text method disagree with the manifest.
Records are returned in manifest order, so nothing downstream depends on how the
store happened to be written. `manifest_identity()` digests the sorted document
identities, so reordering the manifest does not change the corpus; a record that
carries the digest it was extracted under must match it.

**Index provenance.** Every index now carries a `provenance` block: tool and
schema versions, the manifest digest and document count, the store digest and
record count, whether the store was bound by digest or by verified content
identities, and, per document, the archive-relative container path, container
size and SHA-256, member or member list, and page count. `verify-index`
recomputes all of it and re-validates the store when one is supplied. The
retained store predates the `manifest_sha256` field, so the regenerated index
records `manifest_binding: content-identities` — every record was checked
against the manifest, but the store itself does not carry the digest it was
extracted under. New extractions record it and report `manifest-digest`.

**Locator-only default.** `build_index` and the `index` subcommand emit matched
text only with an explicit `--private-excerpts`; `--public` is retained as a
deprecated no-op. `verify-index` refuses an index that carries matched text or
does not declare `locators_only`, unless `--allow-excerpts` is given.

**Findings.** Each locator now states its own evidence and verification class,
so a manual page read from a rendered image is no longer described in the same
terms as a header read as plain text. Four corrections follow:

- `F03` and the page 21-13 locator of `F06` are now **page-image** evidence. The
  handwriting on page 6-4 resolves in the text layer only as OCR noise, and page
  21-13's layer reads `snd-compressjart` and `CTYPE DESKMATE88`, so neither claim
  can honestly be attributed to the machine text.
- `F02`'s page 168 locator is page-image evidence for the milder reason that the
  layer renders `MAX_REC_SIZE` as `MAX REC S I Z E`; its `DMDB.H` locator is
  exact source text, and the finding now records both classes.
- `F04` quotes the complete accessory block. The first revision stopped at
  `0x13` and thereby dropped `ACC_CALC 0x00`, `ACC_TODO 0x14` and `ACC_MORE
  0x15`, and its "Calendar `0x03`" gloss hid the separate calculator code. The
  claim now uses the header's own identifiers and records the deliberate `0x01`
  gap.
- `F09` describes the replacement lists as pages to replace or add, which is what
  page 2 says, instead of paraphrasing them as pages to remove and insert.

`F10` and `F12`, the two negative claims, were recomputed over the retained store
for this revision: zero of 945 Technical Reference pages match `FF1` or `outline
font`, and the Programmer's Reference still has zero `DeskMate` pages across its
16 enumerated empty pages. No other finding's claim, class or locator changed.

The portable suite now reads the committed findings file and fails if a
locator's evidence class is paired with a verification class it cannot support,
so that conflation cannot return unnoticed.

## 11. Remaining limits and follow-ups

Limits:

- **Almost all of the machine text is unreviewed.** Only four findings were
  checked against a rendered page, and no page was transcribed. The rest of the
  index is a set of places to look, not a body of quotation.
- **22 pages carry no text** after both the text layer and OCR; they are
  enumerated above and are not blank in the original.
- **The text layers are OCR-derived.** Tolerant patterns are required, and exact
  identifiers from them are unverified by construction.
- **One OCR engine only.** No second engine exists on this host, so recognition
  is not cross-checked and no confidence is available.
- **No native confirmation.** Nothing here was reproduced in DeskMate, so every
  statement is documentary.

Follow-ups, in the order the evidence supports them:

1. Reach the Express Publisher font installer with purchased media, register one
   additional Atech FastFont face, and test the twelve-face ceiling and the
   `SLVEFONT.DAT` record.
2. Test the claimed 39-character numeric field limit against a native record.
3. Locate the Phone (`0x0C`) and DeskLink (`0x0D`) accessories in a preserved
   distribution and establish whether DeskLink is the PC-Link access path the
   Development Guide describes.
4. Read the forms stroke-font structures against a preserved `.RES` forms
   resource to separate runtime structure from on-disk representation.
5. Compare `CTYPE_DESKMATE88` against a native `SND` specimen before claiming any
   on-disk sound layout.
