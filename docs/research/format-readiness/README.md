# Format research readiness 001

Campaign `format-research-readiness-001`, 2026-11-29, based on integrated
revision `ba39b6408ad01aa0157ce98dbbc1d884e0379c3c`. The campaign branched at
`801d89ce56e1164d04c3e300230a29082d203f17` and reconciled the intervening
Application Library 002 merge before handoff. This is a planning and
consolidation report. It performed no emulator operation, no installation and
no new specimen collection.

The authoritative machine-readable source is
[`format-readiness-matrix.json`](../format-readiness-matrix.json). It is
validated by `tools/verify_format_readiness.py` and
`tests/portable/test_format_readiness.py`. The
[roadmap](roadmap.md) orders the work; the eight
[campaign specifications](campaigns/) are written so another agent can execute
one without reconstructing this history.

## What this report answers

1. Which format families are ready for deeper reverse engineering now.
2. Which need narrowly scoped enabling work.
3. Which should remain deferred.
4. Which experiments would convert partial implementations into useful
   preservation capabilities.
5. How the work can be split across independent agents without sharing mutable
   resources.

## Method

The matrix records **41 release- or structure-specific profiles** across
**22 families**. Each profile carries up to nine readiness dimensions, from
`not-investigated` through `independently-reproduced`. The level definitions and
the evidence required for each dimension are in the matrix itself.

Three separations are enforced throughout:

- **Application present versus document workflow demonstrated.** An installed
  application with no native document is `evidence-acquired` or `bounded`, not
  ready.
- **Parsing versus writing.** A reader cannot raise the encoding dimension.
  Only a writer with a stated scope can, and native acceptance is a separate
  dimension again.
- **Static hypothesis versus measured storage semantics.** Named DMDB call
  thunks and resource identities are recorded as static evidence; they do not
  establish runtime dispatch, allocation policy or field meaning.
- **Observed identity versus catalog or inferred identity.** Extensions and
  signatures are recorded only where a specimen, save dialog or extracted file
  shows them; catalog-only names such as Express Publisher's `EPT` and Print
  Magic's `PMF`/`PMG` are labelled as such.

Readiness is deliberately not collapsed into a percentage. Calendar, for
example, is `repeatable` for decoding and native environment but only `bounded`
for encoding and `evidence-acquired` for cross-version work. The 2026-11-29
FR-06 campaign has since moved Worksheet to `bounded` independent encoding and
native interoperability; the Lotus relationship it was paired with is refuted
rather than deferred, because the application writes a 1-2-3 `WK1` stream.

## Where the evidence base stands

| Area | Strongest demonstrated capability | Principal gap |
| --- | --- | --- |
| Corkboard / Note Pad | Reader and writer reproduce native files byte-for-byte; accepted on two editions | Not in the Workbench; Information Center edit path unmeasured |
| Draw | Reader, conservative writer and native readback of authored geometry | Unmeasured primitives, styles and Draw II-only objects |
| Calendar | Bounded append, maintenance and multipage builder; native edit/save/reopen | Deletion, reclamation and non-ordinary event encodings |
| Address Book | Ten-page reader; bounded 3.05 writer reproducing nine byte-exact native transitions (third to fifth insertion, ties, same-length and growing updates, delete-plus-append, deletion compaction); three published captures | Shrinking, reordering renames, page growth and reuse, duplicate and non-ASCII collation; six to nine contacts are structural only |
| Filer | Native schema creation, row lifecycle, sort, deletion/churn and page pressure; bounded decoding | No writer; pre-close timing, reversing sort, conditional Find and the allocation boundary |
| Worksheet | Full decode of all five cell categories; 44 native specimens; a bounded writer whose empty and label output is byte-identical to native saves, and whose five tool-built sheets the application re-saved byte-identically | Formulas, inputs, text blocks, formats and widths unwritable; one installation only |
| Text | Plain and formatted extraction; picture envelope | Headers, footers, fields, picture column; no writer |
| Sound / Music | Decode and projection to WAV/MIDI/sampled audio | No SND or SNG container writer |
| FF1 fonts | Reader, writer and native installation | Third-party producer variants |
| Home Organizer | A container comparison over seven programs: 19 databases and 44 table descriptors share one page, directory, schema, index and row grammar, with typed field semantics for Information Center, Financial Notebook and Collections | No writer; the native insertion, edit and delete rows are blocked on unqualified controls |
| Print Companion | Four native document types created and reopened | Only one specimen per type; no parser |
| Third-party applications | HomeWord II save/reopen; Express Publisher clean `SYNTH02.EPD`; Lotus restore; Q&A Write, Form Finisher and MemoryMate native documents; Print Magic launch only | Almost no structural analysis of any third-party container; no qualified Print Magic document |

## Discrepancies found and corrected

The inventory and status documents were not uniformly current. These were
verified against integrated source and merged evidence, then corrected within
this campaign's scope:

1. **Calendar multipage writer.** `docs/inventory.md` said "no multipage
   writer". `calendar.experimental_new.build_new` is integrated and appends
   pages 6 and 7 from a hash-pinned E02 source. Correct statement: no
   *native-accepted general* multipage writer; the opt-in builder is
   tool-generated with native acceptance still pending.
2. **Address Book multicontact insertion.** The inventory said no multicontact
   insertion, and README said it remained unsupported.
   `addressbook.experimental_second` is integrated and reproduces the native
   second-contact pair. Correct statement: second-contact append is supported
   for one exact source and collation case; general multicontact insertion is
   not.
3. **Corkboard writer.** `docs/compatibility.md` described only the read-only
   `corkboard.parse_bytes()` and stated that it does not write. The integrated
   module exposes `create_note`, `update_note` and `clear_note`, with two-edition
   native acceptance and a documented policy for residual bytes. The
   compatibility paragraph now describes both.
4. **Draw writer.** The inventory listed only a bounded reader and SVG preview.
   `draw_writer.py`, `graphics_edit.py` and the Workbench FIG editor are
   integrated, and native Draw opened, moved, saved and reopened authored
   geometry. The inventory now names the writer and its limits.
5. **Express Publisher save.** The application-library table still said "save
   blocked by dialog input". The same page records a later campaign that saved
   and cold-reopened a native `.EPD` through the pointer facility. The table now
   points to that separate follow-on evidence without claiming it for campaign
   001.
6. **Calendar parser scope in README.** "validated six-page layout" described
   the default profile only; the `sdk` profile reads 6–64 complete pages. The
   README sentence now states both.
7. **Filer entry point and schema creation.** The matrix and FR-01 said Filer's
   entry point and new-schema workflow were unobserved.
   `docs/research/filer-native-20261117.md` records `DESK FILER` opening
   CARMAINT, `DESK FORMSET` creating `QRECORD.FIL`, Filer inserting a record,
   and the completed F00–F07 row series plus the pressure, sort, Find-dialog and
   HU002 experiments. The matrix now records native specimen generation as
   `repeatable`, and FR-01 targets only pre-close growth, distinct-key ordering,
   a valid conditional Find, middle-row update and deletion, allocation
   thresholds and the bounded writer.
8. **Historical utilities.** FR-01, FR-03, FR-08 and two repair lists described
   DBrepair and Fil2dbf as unqualified.
   `historical-utility-qualification-002.md` qualified DBrepair on two healthy
   controls and six single-defect Filer inputs, with every output cold-opened
   and counted. Fil2dbf remains unqualified because its export stopped at
   Select Table. The documents now state that split, and the campaigns use
   DBrepair as a bounded oracle with a named corpus rather than as a general
   repair service.
9. **Application-library statuses.** The Express Publisher profile still asked
   for a clean native page after `SYNTH02.EPD` had been saved and reopened;
   MemoryMate's extension field said none was recorded although
   `MEMODATA.KEY` and `MEMODATA.XXT` are observed; Print Magic's blocker still
   said "unmerged evidence" and its qualified launch was not credited. The
   matrix now records clean EPD creation, MemoryMate's installed state and one
   verified card, and Print Magic's launch with no qualified native document.

These are documentation corrections, not capability changes. No parser or
writer was altered.

## Evidence integrated during the campaign

Application Library 002 (PR #232) merged into `main` as
`ba39b6408ad01aa0157ce98dbbc1d884e0379c3c` while this campaign was in
progress. Its Q&A Write 1.00, Form Finisher 1.01, Print Magic 1.1 and
MemoryMate 1.0 records are now integrated evidence: native launch, native
document and cold reopen are recorded per application except Print Magic, which
launched but produced no document; Express Publisher gained a clean
application-written page, and MemoryMate's one synthetic card is verified in its
extracted record file. The matrix therefore records those
profiles at `bounded` native-specimen generation, not `preliminary`, and
points at the merged application pages. They are still **not** structural
format capabilities: no third-party container has a parser.

### Historical utilities as behavioural oracles

`DBrepair` is qualified on the Filer corpus, not generally: two healthy controls
and six single-defect inputs, every repaired output cold-opened in Filer and
checked with Records → Count, with four defects restored byte-exactly and two
losing records. Its recovery accounting is not a record count — the
damaged-terminator case reported zero unrecovered bytes and still lost FOXTROT.
`Fil2dbf` 0.1 is not qualified: its run reached Select Table and no export is
verified. The campaign specifications use DBrepair only as an oracle after a
primary result is preserved, and never as a substitute for a native save.

Telecommunications 001 (PR #233) remains open. It is a communications
capability, not a document format, and is excluded from the readiness counts.
PR #193 (instrumented emulator counters) remains parked and contributes no
capability.

## Highest-priority research campaigns

Ranked by expected information, existing native evidence, differential
feasibility, static tractability, shared payoff and preservation value:

1. [FR-01 Filer and Form Setup lifecycle boundaries](campaigns/01-filer-lifecycle.md)
   — the largest built-in application without a writer; its lifecycle is
   already measured, so the campaign targets the allocator, ordering and query
   boundaries instead of repeating the controls.
2. [FR-02 Address Book multicontact insertion and field updates](campaigns/02-addressbook-multicontact.md)
   — a small experiment that converts a one-pair writer into a general contact
   writer.
3. [FR-03 Home Organizer shared container](campaigns/03-home-organizer-container.md)
   — one container study can advance four databases and the DMDB question.
4. [FR-04 Text structured controls and picture envelope](campaigns/04-text-structured-controls.md)
   — completes the map a Text exporter or writer needs and tests two graphics
   hypotheses.
5. [FR-05 Print Companion field maps](campaigns/05-print-companion-field-maps.md)
   — small files, high certainty, four document types.
6. [FR-06 Worksheet encoding and writer foundation](campaigns/06-worksheet-encoding.md)
   — decoding is complete while encoding is absent; boundary trials are
   tractable.
7. [FR-07 FF1 cross-application acceptance](campaigns/07-ff1-cross-application.md)
   — the cheapest route to a cross-application preservation capability.
8. [FR-08 Calendar lifecycle](campaigns/08-calendar-lifecycle.md)
   — closes the biggest gap in the most mature writer, but needs the most
   caretaking around ambiguous saves.

## Formats closest to materially improved interoperability

These are the cases where a modest additional experiment changes practical
outcomes rather than adding another observation:

| Format | Current state | Change with one campaign |
| --- | --- | --- |
| Address Book `ADR` | Bounded writer reproduces nine native transitions from the two-contact pair | Qualified shrinking and reordering renames, then page growth and a sixth contact |
| Corkboard | Writer accepted on two editions | Workbench bundle plus Information Center round trip |
| Print Companion `CRD`/`PER`/`NOT`/`NTG` | One specimen each | Real field maps and a parser |
| FF1 | Writer accepted in Draw/Text | Acceptance in publishing applications |
| Worksheet `WKS` | Writer accepted byte-identically for labels and numbers | Formula, input and text-block serialization, plus format and width profiles |
| Filer `FIL` | Native lifecycle measured, decode only | Allocator and ordering model and, if earned, a bounded writer |
| Home Organizer DBs | Typed schemas for three applications and a measured container statement over seven | Native insertion, edit and deletion controls, then a bounded writer |

## Shared-structure hypotheses with the greatest expected payoff

The matrix records seven hypotheses with evidence, competing explanations and
a discriminating experiment. The highest-payoff ones:

- **H-DB1 (DMDB engine versus convention).** Current evidence best supports a
  shared low-level structure with application-specific schemas, not a proven
  common engine. The discriminator is a matched create/insert/delete sequence
  across Filer, Calendar and one Home Organizer database, combined with one
  instruction-synchronised stop at the binding.
- **H-DB2 (MemoryMate/filePro).** No evidence supports shared storage. The
  experiment is an offline header and schema comparison, and must be able to
  refute the hypothesis.
- **H-GFX1 (Text picture payload versus the Draw form).** Tested by FR-04
  (2026-11-29): the payload is the Draw form re-serialized with a
  selection-bounds group and a uniform translation to `(100, 110)`; byte
  identity is refuted, the element grammar is shared. The open discriminator is
  now a Draw round-trip plus variation of the reserved header words and the
  final payload byte. See
  [the FR-04 report](../text-structured-controls-20261129.md).
- **H-TXT1 (Text/HomeWord II/Q&A Write interchange).** A clipboard test would
  establish whether the relationship is shared stream, converter or
  clipboard-only. It is worth doing only after FR-04 completes the Text map.
- **H-SS1 (Worksheet/Lotus).** A one-file identification can refute a shared
  container immediately; it should not be assumed from the shared product
  category.

## Recommended parallel agent assignments

| Agent lane | Work | Resource |
| --- | --- | --- |
| Native agent A | FR-01 Filer, then FR-08 Calendar | Exclusive guest A |
| Native agent B | FR-02 Address Book, then FR-04 Text | Exclusive guest B |
| Native agent C | FR-03 Home Organizer, then FR-05 Print Companion | Exclusive guest C (RSX) |
| Native agent D | FR-06 Worksheet, then FR-07 FF1 | Exclusive guest D |
| Static agent | DMDB dispatch and allocator trace; H-DB1 static arm | No guest; private copies and its own Ghidra project |
| Portable agent | Filer, Calendar and Worksheet corpus analysis; Workbench tests; matrix validation | No guest |
| Documentation agent | Catalog and atlas reconciliation; ready-reference corrections | No guest |

Native and static work on the same format may run in parallel if they do not
share a guest, a Ghidra project or a writable corpus. The matrix also proposes
one intentionally blinded allocator model, with its exclusions and unblinding
criteria recorded there.

## Dependencies and limitations

- The empty 3.05 distribution lacks the audio and Home Organizer applications;
  those rows depend on the RSX OEM installation.
- Filer's entry point and schema creation are observed. FR-01 starts from the
  completed F00–F07, QRECORD and HU002 evidence and targets only the unmeasured
  boundaries.
- Application Library 002 is integrated. Its third-party records are
  environment evidence, not structural parsers; Telecommunications 001
  (PR #233) remains open and is excluded from the counts.
- DBrepair is qualified only on the Filer corpus and Fil2dbf's export is
  unverified; neither is a general repair or conversion capability.
- No format has reached `independently-reproduced`; the project has no second
  party reproduction yet.
- Ghidra findings are static. They are not treated as runtime behaviour, and
  the installed 12.2 segment-MOV display anomaly still requires original-byte
  checks.
- Private specimen counts are drawn from existing reports and may include
  non-document captures. They are planning quantities, not publication
  inventory.

## What this campaign did not do

No emulator was launched, no installer was run, no guest was modified, no new
native specimen was collected, no Ghidra project was created, no OCR backlog
was processed, no historical document was published, no other campaign branch
or resource was touched, and no agent was dispatched. Only repository files
were read and planning documents were written.
