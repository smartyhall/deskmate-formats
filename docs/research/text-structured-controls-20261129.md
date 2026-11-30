# Text structured controls and embedded picture envelope (2026-11-29)

**Status: FR-04 executed.** This report records measured native results for the
formatted DeskMate 3.05 Text stream: dynamic fields, paragraph-indent records,
the To ASCII conversion, the picture envelope, and the relationship between an
embedded Text picture and a Draw graphics form. It is the evidence base for the
reader extension in `src/deskmate_formats/text.py` and for the remaining
unknowns listed at the end.

Campaign: `fr04-text-structured-controls`. Base: `origin/main` at `cddb7ef`.
Branch: `freebuff/format-fr04-text-structured-controls`.

## Environment

| Item | Value |
| --- | --- |
| Application | DeskMate 3.05 Text (`TEXT.PDM` 3.39), DOS 5 |
| Emulator | Production 86Box, visible window, socket-only input |
| Guest | Disposable clone of `applib-001-host-desk305-20261128`, base disk SHA-256 `cd530f8f9cbb7fd550d5af69632bdb0480d5eca0a5426c654bcb58d40cb32e41` |
| Guest configuration | `time_sync = disabled`, patched UUID, `mouse_type = msserial` (pointer did not respond in any trial) |
| Input channel | 86Box loopback automation socket (`adv/cap/tap/down/up/mod/type/enter/esc`) |
| Extraction | 7-Zip read of the FAT16 image, cross-checked by hash |
| Sessions | s1 reconnaissance, s3b–s19 controlled trials; plans retained privately |

The guest clock reported `Nov 4, 2026`; the date-field trial therefore records
the literal format string the dialog writes, not a calendar value.

## Interaction qualification

Menu bar: `F1 Help`, `F2 File`, `F3 Edit`, `F4 Text`, `F5 Search`,
`F6 Layout`, `F7 Picture`, `F10 Run`.

- **File**: New, Open..., Save, Save as..., Merge..., Page setup..., Print...,
  Print form letter..., Exit (Esc), Run..., To ASCII, About...
- **Layout**: Return to Document, Header..., Footer..., Page number,
  Today's date..., Add field...
- **Indent dialog** (Ctrl+I): `First line indent:`, `Left margin indent:`,
  `Right margin indent:` with OK/CANCEL.
- **Header dialog**: radio set `No header`, `Header on all pages`,
  `Header on all pages except first page`.
- **Today's date dialog**: format radio set `MM-DD-YYYY` and `MMM DD, YYYY`.

Numbering the File menu from `New` as step 0 and counting each separator as a
step, `down:4` reaches `Save as...` and `down:11` reaches `To ASCII`. The menu
reopens at its last activated item, so a trial that reuses a menu must recount
from the observed highlight rather than from `New`.

**Blocking limitation (unresolved).** Inside the header/footer pane every
activation key tried for the menu clamped highlight but never activated an
item: Enter, keypad Enter, Space, Tab, Alt+R, Alt+Enter, Ctrl+Enter, Ctrl+End,
Esc, and a repeated F2/F6. Enter in the same state inserts a header line, and
the identical key sequence activates menus normally in document mode. No header
or footer bytes could therefore be captured. The guest pointer did not move
under either `ps2` or `msserial`, so the mouse route is unavailable. Header and
footer sections remain unmeasured; the first-page exception was not tested
(X11–X13, X23 unproduced).

## Dynamic fields (X16, X17)

Two fields were produced from the plain control document `ALPHA␍␊BETA` in a
fresh editor buffer. Insertion of a field switches the document to the
formatted (`Non-ASCII`) profile, so both specimens carry the 22-byte Page Setup
prefix.

| Trial | File | Size | SHA-256 | Body after the 22-byte prefix |
| --- | --- | --- | --- | --- |
| control | `S10.DOC` | 13 | `5b891ce9954b0fb4b859921e8670d758a25572d4e153f0609ba055f8f347d582` | `41 4c 50 48 41 0d 0a 42 45 54 41 20 1a` |
| X16 page number | `S20.DOC` | 41 | `fe895cb2912c8fc0eff1cbf7a8b1d340b940eda6f9fa1498c2f5389806471d3b` | `41 4c 50 48 41 0d 0a 42 45 54 41 05 09 23 23 23 06 20 1a` |
| X17 current date | `S21.DOC` | 48 | `e1c9b239fded5e4ed01577258c783470be8d427baf2e3d7ec93a232aaa4980d4` | `41 4c 50 48 41 0d 0a 42 45 54 41 05 07 4d 4d 2d 44 44 2d 59 59 59 59 06 20 1a` |

Measured field grammar: `05 <subtype> <payload…> 06`.

| Subtype | Meaning | Payload observed |
| --- | --- | --- |
| `0x09` | page number | `23 23 23` (`###`), a three-character placeholder |
| `0x07` | current date | the literal selected format string, `MM-DD-YYYY` |

Both fields are inserted at the text cursor, immediately after `BETA`, at file
offset `0x21` (33) and text offset 10. The page-number payload is a rendered
placeholder width, not a number; the saved file does not contain a page value.
The date payload stores the chosen format, so the alternative `MMM DD, YYYY`
selection is expected to differ only inside this payload; that variant was not
saved and remains unmeasured.

Tandy documents an Address Book family written as `*name*`. `Add field...`
did not open its dialog in the document-mode trials — the menu highlight reached
the item, but neither Enter, a repeat Enter, nor Space activated it — so no
Address Book field payload was captured (X18 unproduced).

## Paragraph indent records (X14, X15)

Ctrl+I applies a three-value record before the first character of the
paragraph: `03 <first-line> <left> <right> 04`.

| Trial | File | Size | SHA-256 | Body |
| --- | --- | --- | --- | --- |
| X14 first-line 3 | `S23.DOC` | 40 | `461c24b7a8682c090452fc387b26af1a9d62146bb62bac9b3ddb2fb5457820fc` | `41 4c 50 48 41 0d 0a 03 03 00 00 04 42 45 54 41 20 1a` |
| X15 first-line 6 | `S26.DOC` | 40 | `9499131684b20f5998f5d085869d8fe579e67d189ad4ac8770afb2959ae39036` | `41 4c 50 48 41 0d 0a 03 06 00 00 04 42 45 54 41 20 1a` |

The first byte is the entered value in character cells (`3` → `03`, `6` →
`06`); left and right were left at zero. Applying the dialog twice on the same
paragraph overwrote the record rather than adding a second one. The record sits
at file offset 29, text offset 6, i.e. before the paragraph's first character,
matching the documented placement.

Corpus measurement `T08.DOC` carries `03 21 00 00 04` before a centred line;
`0x21` (33) is therefore consistent with the same first-line field holding a
cell count, not with a separate control. This is an interpretation of the
existing measurement, not a new centring trial.

## To ASCII (X22)

Applying `To ASCII` to the indented document (`S23` content) and saving the
result as `S27.DOC` produced a 13-byte file byte-identical to the plain control
`S10.DOC` (`5b891ce9954b0fb4b859921e8670d758a25572d4e153f0609ba055f8f347d582`):
`41 4c 50 48 41 0d 0a 42 45 54 41 20 1a`.

The conversion dropped the formatted Page Setup prefix, the paragraph record and
the trailing padding in one step, leaving the plain profile. A To ASCII trial on
a page-number or date document produced no new bytes in the earlier session
(the command had not been activated), so field and picture conversion remain
unmeasured (X22 partially produced).

## Picture envelope and display column (X19–X21)

The envelope was re-measured offline over the native corpus (`TP01`–`TP09`,
`TPASCII`, the arc-transfer and arc-replacement documents):

`01 | len:u16le | column:u16le | payload[len] | len:u16le | 02`

- The trailing length mirrors the leading length exactly in every specimen.
- `TP01` → `TP02` changes one byte at file offset 38, the low byte of the
  column word (`00` → `03`); payload bytes are unchanged, isolating display
  column from storage position.
- Payloads already contain `0x1A` (`TP03`, `TP06`, `TP07`) and `0x02` (`TP01`
  and others), so length-bounded traversal — never a scan to the first `0x1A`
  — is required and is exercised by the committed corpus.
- The closing `02` ends the envelope and the text stream resumes on the next
  byte; nothing follows `02` inside the envelope. `TP01` occupies file offsets
  `0x23`–`0x71`: payload `0x28`–`0x6E` (`71` bytes), mirrored length
  `0x6F`–`0x70`, `02` at `0x71`, and the next byte is document text (`41`,
  `A`). `TP03` has the same shape with payload `0x1B`–`0x65` and length `0x4B`.
  This is exactly the grammar `_picture` enforces: `length, column` at
  `offset + 1`, payload from `offset + 5` for `length` bytes, then the mirrored
  length and `02`.
- The final payload byte — the last byte `len` counts, immediately before the
  mirrored length — is constant for identical payloads (`TP03`, `TP04` and
  `TP07` all `0x50`; `TP01` and `TP02` both `0x11`), is unchanged by the column
  edit, and matched none of the tested checksums: `sum8`, `sum16`, 16-bit XOR,
  signed sums, CRC-8 variants, word fold, the enclosing document sum, and the
  Draw form sum. Its meaning remains unknown and it must be preserved
  verbatim. An earlier draft of this section called it a trailer after the
  closing `02`; the specimen offsets above refute that placement.

## Hypothesis H-GFX1: Text picture payload versus Draw graphics form

**Verdict: confirmed structural correspondence with a measured transformation;
byte identity is refuted; a shared serialization grammar is supported, and
nothing in the evidence requires a converter or clipboard-only semantics.**

Matched pairs compared offline: `D01`/`TP01`, `D04`/`TP03`, `D17`/`TP06`,
`D17`/`TP07`, and the arc-transfer pair.

Confirmed common structure:

1. The payload is the Draw form re-serialized in Draw's element grammar. Every
   element record type and subtype seen in the Draw form reappears unchanged in
   the Text payload, in the same order.
2. Leaf records are byte-identical **except** the four coordinate integer pairs,
   which are uniformly translated.
3. The Text payload wraps the elements in one additional group whose bounds are
   the selection bounds — the Draw file stores that group as the form root plus
   its page setup, which Text does not carry.
4. Translation is uniform: the selection's minimum x/y maps to `(100, 110)`.
   For `D17` (minimum `1263, 730`) the header `L` command sits at `100, 110`
   with `x' = x − 1163`, `y' = y − 620`.

Measured differences that refute byte identity (and are not explained by
coincidence):

| Region | Draw file | Text payload |
| --- | --- | --- |
| Page Setup prefix and palette | present | absent |
| Reserved header words at offsets 6–9 and 14–17 | Draw values | different values |
| Stroke section | 2-byte terminator | zero-length section |
| Byte after the element stream, inside the payload | absent | final payload byte, unknown meaning |

Header words 14–17 behave like 16.16 display-scale factors (`≈0x3ED5`,
`≈0x3F05`), which is consistent with the translation above but unproven; no
experiment varied the scale.

Coincidental versus confirmed: the element tags and ordering are confirmed on
five independent pairs; the coordinate arithmetic is confirmed on four; the
scale-factor interpretation and the final payload byte are **hypotheses**,
listed as unresolved. Nothing observed supports a clipboard-only relationship: the saved
document holds the full element stream, so the paste path is a form transfer,
not a bitmap or a rendered copy.

No new paste trial was run in this campaign; the evidence is the existing
committed `TP`/`D` corpus plus this offline comparison. A fresh paste at a new
column would only re-confirm `TP01` → `TP02`.

## Reader extension

`src/deskmate_formats/text.py` now decodes, with strict validation:

- `Field(offset, text_offset, subtype, payload)` for `0x07` date and `0x09`
  page-number fields; unmeasured subtypes and unterminated fields raise
  `TextFormatError`.
- `Margin(offset, text_offset, first_line, left, right, raw)` for the measured
  `03 … 04` record, keeping all three bytes verbatim.
- `Document.fields` and `Document.margins` expose both tuples while `controls`
  and `control_count` keep file-order spans for every recorded control.

Fields and margins are removed from the text projection exactly as before, so
default extraction output is unchanged for the committed corpus. The
preservation converter renders each measured field as a static placeholder
(`[page number field: ###]`, `[date field: MM-DD-YYYY]`) with a
`text_field_placeholder` approximation diagnostic; it never evaluates a page
number or a date.

New fixtures: `t17-page-number.doc`, `t18-date-field.doc`,
`t19-indent-three.doc`, `t20-indent-six.doc`, with portable regression tests for
payloads, offsets, margin values, control spans and rejection of unmeasured
subtypes.

## Writer readiness

A Text writer is **not** warranted yet. A minimal writer for the plain profile
plus attributes is already understood; the formatted profile additionally needs
the header/footer section grammar, the Address Book field payload, the final
picture payload byte, and confirmation that the Page Setup prefix survives
round-trip on a different page setup. Writing a document with fields would
require a rule for that final payload byte, since field-bearing documents were
saved only under the default prefix.

## Remaining unknowns

1. Header and footer section markers, and the first-page exception (`H`/`h`,
   `F`/`f`, `0D 0D` separators) — blocked by header-pane modality.
2. Address Book field payload (`*name*`) — `Add field...` did not activate.
3. The alternative date format `MMM DD, YYYY`.
4. Meaning of the final payload byte (the byte `len` counts immediately before
   the mirrored length).
5. Whether header/footer documents also carry picture payloads and how To ASCII
   flattens fields and pictures (partially measured: paragraph records dropped).
6. Behaviour at non-default page setups.

## Evidence locations

Native captures, the disposable guest image, session plans (`plan-s2`–
`plan-s19`) and the remaining screenshots are private, outside Git, under
`fr04-text-structured-controls-20261129`. The published fixtures carry exact
hashes in `tests/fixtures/application-generated/manifest.json`. Three eligible
guest captures are published as reviewed site exemplars under `research.text`:
`ui.text.page-number-field` (session s10, X16),
`ui.text.date-field` (session s12, X17) and
`ui.text.indent-dialog` (session s12, X14), with provenance and digests in
`website/reference-images.json`.
