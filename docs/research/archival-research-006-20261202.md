# Archival research 006 — runtime services and format research crosswalk

This campaign continues the [archival research 005](archival-research-005-20261201.md)
documentary programme into the runtime services the formats actually run on. It
adds nineteen findings, `F13`–`F31` — three newly established, one
corroborating, three contradictions and twelve provisional — and sixteen
crosswalk entries that put each documented fact beside the project claim it
bears on, with a discriminating test for the ones that matter. It used no emulator, no guest, no OCR service and no
external index; it reused the 005 private store so that no PDF page or OCR page
was recognised twice.

The corpus text, recogniser output and rendered page images stay private. What is
published is document identity, provenance, hashes, coverage counts, locators,
and independently written findings.

## 1. What was reused, and the one thing that was added

The 005 corpus was re-verified before any extraction: ten documents, ten `ok`
results against the mirror root. Its private store was then merged rather than
rebuilt, so the 2,785 page units of campaign 005 keep their original text and
method labels.

One gap in 005 made this campaign's central question unanswerable. That corpus's
header group held only the fifteen `.H` files, and no page anywhere in the
machine text contains the executive interrupt number. The Development System's
`Development-Disk-1.zip` was found to carry **28** members, not 15: the same
fifteen headers plus **thirteen `.INC` assembler includes**. Those includes are
the missing half of the same SDK, and one of them, `DMEXEC.INC`, opens with the
interrupt the whole module-loading question turns on. The thirteen files were
added as a new `sdk-api-includes` document group, giving:

| Corpus | Documents | Pages | With text | Without text |
| --- | --- | --- | --- | --- |
| 005 | 10 | 2,785 | 2,763 | 22 |
| 006 | 11 | 2,798 | 2,776 | 22 |

The 22 empty pages are the same 22 as before, unchanged. The merge is bound by
content identity: the manifest records the shared container digest
`924a25c4…59747` for both header groups, and the index records
`manifest_binding: content-identities`, so a rebuilt header file cannot silently
inherit 005's extraction.

The 23 topic queries in [the 006 topic set](archival-research-006-topics.json)
deliberately split "what the manual says" from "what the include defines". The
tool caps a topic's hits in corpus order, so a topic that can only be satisfied
by the include's own identifiers keeps them visible instead of losing them
behind two thousand manual pages.

## 2. DeskMate database manager

**Limits.** The replacement packet's printed page 6-21 states the constraint this
project has carried as a handwritten lead since 005: a column of type `N` is
limited to a maximum size of 39. The same page documents `CREATE_TABLE`'s
behaviour — the new table is opened for definition modification, the default
index presents records in physical order, and the per-column unique flag is
ignored, with `ALTER_TABLE`/`SET_UNIQUE_COL` the documented route to a unique
column (`F13`). Printed page 6-1 gives the file ceiling, 348,160 bytes for
DeskMate 03.02 and 675,840 for the workgroup server database, and states that
character, numeric and date data are all stored on disk in ASCII and that dates
are kept in Julian form so they sort (`F14`). 348,160 is 340 × 1,024; the page
does not name a page size, so that arithmetic is offered as an interpretation in
crosswalk `X03`, not as a documented page size.

**Table and index lifecycle.** `DEFINE_INDEX` takes a `KS_TKN`-separated sort
string, allows at most five sort fields, supports one index per table (the index
name is reserved), deletes the previous index and rebuilds by reading and sorting
every record; a unique column must be first or `DB_UNIQ_NOT_SORT` is returned.
`DROP_INDEX` returns records to physical order. A temporary sort is a snapshot
that later changes are not reflected in (`F15`). On the documented description,
that is a whole-index rewrite rather than incremental maintenance.

**Deletion and packing.** `DELETE_ROW` marks a row deleted, returns the next
matching record number, and scans skip the deleted row. `PACK_TABLE` is what
physically removes it, and only a table opened for definition modification can be
packed. `DB_NO_PACK` is the code for "deleted rows are under about a tenth of the
table, packing is not worth it", and `DB_TABLE_FULL` means the maximum record
number was reached, after which the application must delete and pack before
adding more (`F16`). `GET_RECORD_LOCATION` fills previous and next record numbers
from the permanent order only, ignoring an index handle, and every record number
in `DMDB.H` is an unsigned integer (`F17`).

That combination is the campaign's most useful database result: a record number
is a position in the permanent sort order that survives deletion as a hole, and a
pack physically rewrites the file. The documents do not say whether a pack
renumbers the surviving rows, and detecting that an application issues
`PACK_TABLE` cannot show it; that step stays an open inference, kept separate in
crosswalk `X01`. If it holds, the Calendar identifiers the project measured are
application fields, and a reader must not treat a record-number gap as corruption.

**Dates.** `cnvrt_to_julian` fills an eight-character buffer with a NUL-terminated Julian
string whose printed form is `YYYYDDD` followed by an eighth character the page
does not identify; it treats a two-digit year as 19xx rather than 20xx, and the
page says nothing about a four-digit year. It needs the General User Functions
resource initialised, and `cnvrt_to_std` converts back through the DOS country
block, which `DMGUF.H` defines alongside the date and time format and separator
fields (`F18`). No value is assigned to the eighth character: NUL termination is
a property of the string, not a value in that position, and the page does not
reconcile an eight-character buffer with a terminator.

**Binding.** The 03.03 header and the 03.03 include carry the same database
constants, function numbers and binding states independently of one another
(`F31`), which is why the parameter block is not in doubt even where the manual's
prose is uneven.

## 3. FastFont and graphics services

**Face model.** A face is described by `FONT_FACE`: type byte, a 28-byte
NUL-terminated face name, style attributes, point size from 1 to 1,024, pitch,
rotation, spacing with zero meaning proportional, characters per inch for
resident faces only, a style capability mask and a 2×2 transformation matrix.
Within the documented structures, identity is the name plus the enumerated request
index in `FACE`, which `font_get_face` increments, and no numeric face identifier
is defined (`F19`). No font prototype and no `FF_` define occurs anywhere in the
fifteen headers, which matches the chapter's own statement that the enhanced form
manager with font support needs 03.05 libraries. The Express Publisher catalogue
numbering measured natively is not documented as a face ID, so it stays
application-level rather than being read as a `FONT_FACE` field (crosswalk
`X07`); that is a limit of the interfaces examined, not a claim about every SDK
file.

**Metrics and bitmaps.** `font_get_cell` returns height, leading, width,
working-cell width and width offset, ascent and working-cell height in DeskMate
world units; `font_get_width` measures a string, including embedded style
sequences introduced by `0x1B`; `font_get_bitmap` returns pixel width and height,
cell extent and origin offsets for a one-bit-per-pixel bitmap in the 640×350
two-colour form, with a minimum buffer of width/8 × height (`F21`). The chapter defines no on-disk
metrics record and does not say how the resource derives widths. Whether the face
file or some per-face record supplies them is therefore open, and crosswalk `X09`
proposes the trace or substitution that would separate the two — a width
difference between two faces alone does not.

**Runtime resources.** `DMFONT.RES` is the font resource; the `RFD` files are
resident font definitions for the video and printer drivers; `COBB.FF1`,
`DIXON.FF1` and `MARIN.FF1` are shipped faces. The enhanced form manager loads
font support only through `eform_bind_init` with fonts enabled, which needs 03.05.
All fonts must live in a single directory, a missing font is drawn as large block
letters, and under MS-DOS 2.11 the `DMFONT` variable must point at that directory
(`F22`). No face registration or installation call is documented: the resource consumes
faces that are already present and caches bitmaps and width tables. Which layer
performs registration is unresolved. Reading it as an application procedure is an
inference, and Express Publisher's `INSTALL` workflow shows only that an
application has such a step, not where the work happens.

## 4. Communications services

**Configuration.** `CPARMS` carries XON/XOFF enable, ASCII filter, line-feed
filter, port status, carrier state, baud rate, word size of 7 or 8, parity and
stop bits. `COM_BUFFER_INFO` carries buffer start and end, input and output
pointers, buffer size, a count and the XON/XOFF flag; `COM_STATE` carries the
port, line type and modem index. The header and the include agree field for
field, and printed page 3-3 agrees on the structures (`F23`).

**Receive path.** `com_open` allocates 4K, or as much as is available, for an RS232 serial
interrupt buffer and publishes it; `com_get_buffer_info` calls that same
structure the serial interrupt structure; `com_close`, on printed page 3-5 of the
text layer, resets the device status and drops DTR and RTS (`F23`). The published surface is twelve calls — `com_call`, `com_close`,
`com_disc`, `com_get_buffer_info`, `com_get_line_states`, `com_get_parms`,
`com_open`, `com_put_char`, `com_put_string`, `com_send_break`, `com_set_parms`
and `com_test_carrier` — with no receive call and no protocol call, and at most
two ports reported active (`F25`). Received bytes are therefore the buffer's, and
a transfer protocol must be application code (crosswalk `X11`).

**Modem control and timeouts.** The dial delay is settable from one to 127
seconds, zero is documented as immediate termination, and the setting needs 03.05;
`com_call` reports reaching the timeout as an error and a no-carrier result when
no carrier is present (`F26`). No page documents a *transfer inactivity* timer.
That gap is recorded as a gap, not filled by analogy with the dial timeout.

**Telecom, Host, PC-Link, DeskLink.** Four things, documented separately. Telecom
moves DeskMate files between machines over a telephone or direct connection and
has an autolog file (Guide to the Tandy 1000 pages 210 and 215); Host mode
exposes a machine to a remote terminal with a modem answer sequence (page 212);
PC-Link is an application that reaches an information service and is attributed
to Quantum Computer Services; DeskLink is a product bit reported when Workgroup
is installed, with an accessory code of its own, distinct from Phone (`F27`). The proposal
recorded as `L03` in 005 — that DeskLink is the PC-Link access path — is not
supported, and crosswalk `X12` records that judgement as refuting that specific
hypothesis rather than the existence of a DeskLink accessory.

## 5. Module loading and the executive

This is the campaign's headline documentary result.

`DMEXEC.INC`, the assembler include in the same distribution as the C headers,
opens with the executive interrupt as a definition rather than prose:

```
DM_EXEC_INT  equ 0E0h
```

`AH` selects a major class — `MISC 000h`, `RLOAD 100h`, `ALOAD 200h`,
`FIXUP 300h`, `CLIP 400h`, `TASK 500h`, `INFO 600h`, `RUNACC 700h` — and `AL`
selects the function within it. The include composes the resource services from
those bases, giving exact values for load, free, bind, temporary load, no-shed,
clear and no-load, resource registration and the accession run (`F28`, `F29`).
The Development Guide's own samples issue the same requests symbolically through
`int DM_EXEC_INT`, which is why the prose never spells the number out and why a
page-text search for it fails.

The two selectors the project found in the Calendar binding, `0206` and `020C`,
are `DM_EXEC_LOAD_RES` and `DM_EXEC_NLOAD_RES`. The neighbouring values are
`DM_EXEC_BIND_RES 0208`, `DM_EXEC_TEMP_RES 0209`, `DM_EXEC_DONT_SHED 020A` and
`DM_EXEC_CLEAR_RES 020B`, with `DM_EXEC_RES_START 01FF` and
`DM_EXEC_RES_REGISTER 01F0` below them and the accessory run at `0700`. The
Calendar call is therefore an executive resource load with the name in `DX`, and
not a database-specific selector. The branch direction is recorded: a positive
signed helper result selects `020C`, `DM_EXEC_NLOAD_RES`, and otherwise `0206`,
`DM_EXEC_LOAD_RES` ([Calendar binding](calendar-binding-25.md)); the helper's own
semantics are unresolved. This also explains the project's provisional "`AH = 02`
dispatch" reading of `DESK`, since `02` is the `ALOAD` class. Crosswalk `X13` records this as resolving the selector identity while leaving
two things genuinely open: the runtime value of the vector, and what
distinguishes `LOAD_RES` from `NLOAD_RES`, whose include comments are identical
(lead `L06`).

The binding model the guide describes fits that reading: the executive resolves
the service request vector and keeps a use count, the application passes a
function id in `AX` and jumps through the vector, and the resource side doubles
`AX` and near-calls `CS:[BX]` in its own function table (`F28`). An accessory
header declares up to five resources, and autoload entries carry a caller id, a
nine-byte resource name, a function id, a load priority from 0 to 3 and up to five
function parameters (`F28`).

## 6. Contradictions and declaration differences

Three discrepancies are recorded rather than smoothed over.

| Finding | Nature | Consequence |
| --- | --- | --- |
| `F20` | Printed 27-2 says rasterize `0x01`, resident `0x02`; printed 27-11 says resident `0x01`, rasterize `0x02`. Both pages were read as images, so neither is a text-layer artefact. | A face-type byte cannot be decoded from this chapter alone. `X08` proposes taking the bit test from the implementation. |
| `F30` | The same guide attributes the `R89` extension to DeskMate 3.3 on one page and 3.05 on another, in otherwise identical text. | Neither sentence dates `R89`; the release must come from measured media. `X14` proposes exactly that inventory check. |
| `F24` | The 3.03 header declares two ports with two line-type and modem pairs; the 03.05 replacement page 3-3 declares four. | A declaration difference, not established runtime behaviour. Neither installed runtime's port support is measured, so an edition boundary is an explanation to test; the 03.05 chapter's four-bit port mask and its "no more than two bits on" rule fit either declaration. |

## 7. Crosswalk summary

[The crosswalk](archival-runtime-services-crosswalk-006.json) binds each
documented result to the project claims it touches. It is deliberately explicit
about which column is evidence and which is ours.

| Entry | Area | Project claim | Relation |
| --- | --- | --- | --- |
| `X01` | database | record numbers as identifiers versus positions | refines |
| `X02` | database | 005 lead `L02`, the 39-character numeric limit | resolves |
| `X03` | database | 1 KiB page model and the page-chain ceiling | supports |
| `X04` | database | Calendar index pages as the `DMDB` index | refines |
| `X05` | database | Filer retained-row deletion (`E16`–`E19`) | supports |
| `X06` | database | Calendar date fields versus Julian storage | supports |
| `X07` | fonts | Express Publisher typeface IDs versus SDK faces | refines |
| `X08` | fonts | resident/rasterize face flags | unresolved |
| `X09` | fonts | source of per-face advance widths | unresolved |
| `X10` | communications | the 4K interrupt buffer as the only receive path | supports |
| `X11` | communications | Telecom's transfer protocol as application code | supports |
| `X12` | communications | 005 lead `L03`, DeskLink as the PC-Link path | contradicts |
| `X16` | communications | how many serial ports each edition supports | unresolved |
| `X13` | loading | Calendar `0206`/`020C` binding identity | resolves |
| `X14` | loading | release that introduced `R89` | unresolved |
| `X15` | loading | documented database resource identities | supports |

Two entries close documentary leads carried since 005 (`X02`, `X13`), one refutes
a carried hypothesis (`X12`), and four remain unresolved: `X08`, `X09`, `X14`
and `X16`. A fifth implementation question, the difference between `LOAD_RES` and
`NLOAD_RES`, is tracked as lead `L06` rather than as an unresolved relation,
because `X13` resolves the selector identity itself.

## 8. Most promising next investigations

Ordered by how much they settle per unit of work. None needs an emulator, and all
but the native options work from images the project already holds.

1. **`LOAD_RES` versus `NLOAD_RES` (`L06`, `X13`).** Statically follow the `ALOAD`
   dispatcher in `DESK` from the `0206` and `020C` entries. This is the last
   unknown in the Calendar binding chain; the request's meaning is already
   documented, only the distinction between its two variants is not. Supporting
   check in the same pass: confirm that the nine-byte signature the DESK
   installation path tests is the executive's own, so a retained vector is a real
   exec vector rather than a foreign handler.
2. **Face-type flag arbitration (`L07`, `X08`).** Find the bit test in
   `DMFONT.RES`. A single implementation observation turns a documented
   contradiction into a confirmed rule and corrects one printed page.
3. **Application selector audit (`X01`, `X05`, `X11`).** One static pass over
   `CALENDAR.PDM`, `FILER.PDM` and `TELECOM.PDM` for `DELETE_ROW 18`,
   `PACK_TABLE 23` and the twelve `com_*` entries settles three crosswalk
   questions at once: whether Calendar packs, whether Filer compacts, and
   whether Telecom carries its own protocol. It cannot show whether a pack
   renumbers surviving records; that needs the pack implementation or a
   before-and-after comparison. The selectors are exact values from two
   independent 3.03 files, so the check is cheap and hard to fumble.
4. **Release boundary for `R89` (`X14`).** A filename inventory across
   preserved release media. Documentary only, and it removes an ambiguity that
   currently forces every reader to hedge.
5. **Database ceiling and record maximum (`L09`).** The only item here that needs
   a guest: create a database through a resource client near 340 KiB and at
   65,535 records, and observe which limit is hit first. Worth doing only when a
   native campaign is authorized for another reason; it is not worth a session on
   its own.

## 9. What is and is not published

Nothing in this campaign republishes manual text, header contents or include
contents. Findings paraphrase, quotation is limited to identifiers and a single
four-token definition line whose value is the finding, and the published index
carries locators and evidence classes with no excerpts. The corpus manifest
records archive-relative paths, public source URLs and measured hashes; the
documents themselves, the merged store and the rendered pages remain in the
private evidence tree.

Verification classes follow the 005 rule and are enforced by test: a plain-text
header or include is `exact-source-text` and never described as an inspected
page; a rendered page is `page-image-inspected`; machine-derived text without a
page check remains `machine-text-only`, however plausible its reading.

Finding classes are enforced the same way. A `newly-established` finding cites
only inspected pages and exact source text. A `provisional` finding draws some
part of its claim on machine-derived text that was not page-checked, so the
position it states is a lead rather than a fact; every such finding — twelve are
provisional — carries a `support` split that says which clauses are established
and which are not. `F21`, `F22` and `F26` rest on machine text entirely.

## 10. Verification

- `document_mining.py verify` on the extended manifest: 11/11 documents `ok`.
- `document_mining.py verify-index` on the published index against the manifest
  and the merged store: `verified: true`, no problems, `manifest_binding:
  content-identities`.
- Six pages rendered and read directly for the claims that could not rest on the
  text layer: Technical Reference printed 6-1, 6-21, 3-3 and 27-2/27-11, and
  Development Guide printed 2-85.
- Portable tests validate the manifest, index, findings and crosswalk against one
  another: unique identifiers, locators bound to real documents and page counts,
  evidence and verification classes restricted to the allowed map, finding
  classes tied to the locators behind them, no excerpt or document-text field
  anywhere in the published files, crosswalk references resolving to existing
  findings and repository paths, and the calendar branch direction, the date
  buffer form and the open-question set checked directly.
- `python tools/audit_repository.py`, `python -m reuse lint` and `ruff check` were
  run over the changed tree.

No native execution, emulator session or OCR run took place in this campaign.
Every statement about a runtime behaviour is documentary, and the observations
attributed to the project are the earlier campaigns' measurements, cited as such.

## 11. Reproduction

```console
python tools/archive/document_mining.py verify \
    docs/research/archival-research-006-corpus.json --root <mirror-root>
python tools/archive/document_mining.py index \
    docs/research/archival-research-006-corpus.json --store <private-store> \
    --topics docs/research/archival-research-006-topics.json \
    --output docs/research/archival-evidence-index-006.json --max-per-topic 12
python tools/archive/document_mining.py verify-index \
    docs/research/archival-evidence-index-006.json \
    --manifest docs/research/archival-research-006-corpus.json --store <private-store>
python -m unittest tests.portable.test_document_mining tests.portable.test_archival_crosswalk
```

The mirror root and private store are host paths and are not committed.
