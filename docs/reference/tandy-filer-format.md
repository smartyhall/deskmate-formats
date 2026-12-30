# Tandy Appendix A: Filer / Form Setup file-format reference

**Source:** *DeskMate Development System 03.05.00 Development Guide*, Appendix A Filer/Form Setup (printed A-11 onward; PDF pp. 483–485) and shared header (p. 476). **Status: manufacturer-documented, with selected native Filer corroboration in [PR #110](https://github.com/smartyhall/deskmate-formats/pull/110).** See [crosswalk](tandy-format-crosswalk.md).

## Table families and the counting caveat

Tandy describes **two or three application tables**, depending on graphics:

- `LAYOUTS`: record/report layout descriptions; static schema.
- `DATA`: user-defined data-field schema, up to 22 fields.
- `GRAPHICS`: optional binary picture information encoded for an ASCII-constrained database; static schema.

The native 3.05 database files additionally contain the common self-schema table **`DBCOLS`**. Therefore the documented “two or three” appears to refer to application-owned tables **excluding** `DBCOLS`. Do not report it as an actual physical table-count mismatch without clarifying that distinction. Native PR #110 includes a QRECORD file with DBCOLS/LAYOUTS/DATA and no GRAPHICS; shipped CARMAINT and INVNTORY also have GRAPHICS.

Appendix A says the layout and graphics definitions are fixed, but the DATA columns and sort are user-defined. `DATAINDEX` is the manufacturer's name for the DATA index. The guide says Filer can use a Database Manager `GET COLUMN NAMES` call to retrieve the dynamic schema; this does not establish an exact selector or API signature in our installed modules.

## LAYOUTS: documented 13-column semantics

Tandy says records describe both data-entry forms and report layouts, sorted by **START-ROW / START-COL**. The thirteen logical columns are:

| Column | Documented meaning |
| --- | --- |
| `ITEM#` | Item creation-order identifier, range 0–999 |
| `FIELD ID` | Field creation-order identifier, range 0–999; also references a source field for summaries or a report-section marker |
| `TYPE` | Item kind, numerical codes below |
| `FORMAT1` | Type-dependent presentation field: text attributes, field label/outline choices, or report-section leading blank lines |
| `FORMAT2` | Type-dependent field/summary subtype or report-section/trailing-blank-lines metadata |
| `FMT-CHARS` | Field or summary edit format string; literal content for static text |
| `DESCRIP` | User-supplied field or summary description |
| `START-COL` | Horizontal start position, documented 0–131, except report markers |
| `START-ROW` | Vertical start, documented 0–22; for report items, relative to the associated section; marker rows describe marker placement |
| `NUM-COLS` | Width in columns, documented 1–131 |
| `NUM-ROWS` | Height in rows, documented 1–22; for report markers, number of lines in section |
| `COL-OFFSET` | Marked unused by Tandy |
| `ROW-OFFSET` | For fields/report fields, decimal places to the right of the decimal point; otherwise unused |

**Important:** These are the logical field labels and semantics, *not* asserted byte offsets in the packed database rows. Physical row decoding depends on the DMDB schema, the DATA/LAYOUTS column declarations and the actual application-generated specimen. The guide's scanned field names include punctuation/spacing variations. Check native `DBCOLS` field spellings before using exact matches in code.

The guide describes report marker IDs/sections as **header 0, body 1, summary 2, footer 3**.

### Item type codes (`TYPE`)

| Code | Kind |
| ---: | --- |
| 101 | Static text |
| 102 | Data-entry field |
| 103 | Reserved/not used |
| 104 | Summary field |
| 105 | Date template |
| 106 | Page-number template |
| 107 | Report marker |
| 108 | Report static text |
| 109 | Report field |

### Context-sensitive formatting

`FORMAT1` supplies a text attribute for static text/report static text; label position and outline style for field/summary/report-field items; or leading blank lines for a report marker. `FORMAT2` supplies a field/summary subtype, report body/section identifier, or trailing blank lines, as appropriate. The guide names three text-attribute choices: normal, bold and underline, without giving their serialized numeric values here.

**Label and outline choices:**

| Code | Placement |
| ---: | --- |
| 100 | Label left of field, no outline |
| 101 | Label centered above field, no outline |
| 102 | No label, no outline |
| 103 | Label left, outlined field |
| 104 | Label centered above, outlined field |
| 105 | No label, outlined field |

**Field subtypes:** 201 single-line left aligned; 202 single-line right aligned; 203 numeric; 204 multiline; 205 internal use; 206 fixed-decimal numeric.

**Summary subtypes:** 401 sum; 402 average; 403 count.

These code sets are **documented values**, but their placement in actual DATA or LAYOUTS column bytes has not been uniformly verified. Create one native form variant per code or property before implementing a general writer.

## DATA and sorting

The guide describes a maximum of 22 user-defined DATA columns, each linked to a field item in LAYOUTS. Sort order is user-defined. In PR #110, native CARMAINT insertion showed index order independent of insertion order; deletion/length-changing edits sometimes compacted and reassigned record identifiers. That observation applies to the measured profile and does not establish a universal Filer maintenance policy. See the native Filer report on PR #110.

A controlled *new* form with one field, then two fields (including different field types), provides a better schema baseline than extrapolation from the shipped car/inventory examples.

### Index allocation, as measured

The DATA index is a chain of 1,024-byte pages. Each page starts with a **separate 40-byte
routing header** that holds four ten-byte routing keys, one for each of the page's four
subdivisions. The four **246-byte tuple regions** follow that header: region *n* begins at
byte offset `40 + 246 × n` from the start of the page and holds up to 41 six-byte tuples,
each a page number, an in-page row offset and a record identifier, all three two bytes
little-endian. A routing key is therefore **not** the first ten bytes of a tuple region.
Region 0 starts at offset 40, and a reader that takes those ten bytes as a route would
misreport every route and shift every tuple offset after it. A table whose DATA descriptor
declares no sort ordinal keeps all four routing keys at the sentinel — nine `FF` bytes
followed by `00`, sixteen bytes of the page in total — and fills each tuple region to its
41-slot capacity before opening the next one.

On the one-column QRECORD profile, native Filer 3.05 measured in December 2026 fills the
first subdivision to 41 tuples, opens the second at the 42nd tuple and allocates a
**second index page at the 165th tuple**, appending that page at the end of the file and
chaining it from the first index page. Record counts of 80, 81 and 82 remain on one index
page. A full DATA page continues on a newly appended page, and each page keeps its own
`0x03` row-stream terminator. The published boundary specimens and their digests are in
[the FR-01C report](../research/filer-index-boundaries-20261214.md).

A tuple names its row with a two-byte little-endian record identifier, and the live row
header is **two big-endian bytes**: a first byte `0x80 | (id >> 8)` followed by
`id & 0xFF`. The measured profile numbers its first record 16 and fills the first
240-slot block with identifiers 16–255; the next 240 slots use 272–511 (the low sixteen
identifiers of each 256-ID block are skipped), then 528–767. FR-01G natively accepted a
241st record at ID 272 (header `81 10`) and a 481st record at ID 528 (header `82 10`).
The 15-bit live row header supports IDs 16–32767, 32,752 distinct values. This is the
live framing limit, not a measured practical database capacity; no table/page
exhaustion trial was run. The measured allocator skips the low 16 identifiers of each
256-ID block, so its blocks cover 30,720 live slots before the next block would exceed
`0x7fff`. Native FR-01G trials observed live identifiers 16–255, 272–511 and 528, and
independently established 481 live records in one save. Do not read the 15-bit framing
range as native support for 32,752 live records or as native qualification above 528.

Retired rows use a different, measured header: the single marker byte `0x44` followed
by one identifier byte, which supports only IDs 16–255. FR-01G deletions of IDs 16, 17,
36 and 255 produced `0x44 10`, `0x44 11`, `0x44 24` and `0x44 ff` tombstones. The Filer
profile accepts this `0x44` retired form with `allow_retired=True`; its `id_limit` widens
the live row and index range but cannot widen the retired range beyond 255. Extended
retired-row (tombstone) framing for identifiers above 255 is unresolved: no trial
deleted a record with an extended identifier, no extended encoding is established, and
the reader rejects candidates outside the measured `0x44` header. The opt-in writer
refuses sources that contain retired rows and never writes tombstones.

The 175-record CARMAINT specimen, whose DATA descriptor declares sort ordinals, instead
shows 20 tuples per subdivision with a finite routing key on every closed subdivision.
Both shapes fit the same page layout, so a page holds at most four subdivisions and the
number of tuples per page follows the subdivision-fill policy. **Do not assume one fill
policy for every Filer table.**

The shared Filer reader profile (FR-01E/FR-01F/FR-01G) accepts chained index pages and
the 15-bit live record identifier range 16–32767 (`id_limit=0x8000`) while still
rejecting nonzero subdivision tails and entries after zero slots. It also accepts the
measured `0x44` retired-row header only for identifiers 16–255, as described above.
The opt-in writer is narrower: its `append_record` validates and emits only the measured
live allocator sequence within 16–32767 and refuses identifiers above `0x7fff` as
`unsupported_record_id`; its `encode_row` frames any structurally valid live ID in
16–32767, but emitting a structurally representable ID is not a native qualification
claim. The writer refuses source rows outside the allocator sequence and sources with
retired rows. FR-01F opened a 230-record candidate in native Filer and added ten
records, saving 240 live records with identifiers 16–255 all present and no gaps.
FR-01G then opened that 240-record save and natively added a 241st record at ID 272,
and opened a writer-built 480-record candidate (IDs 16–255 and 272–511) and added a
481st record at ID 528. For zero-based live ordinal *n*, the measured allocator is
`0x100 * (n // 0xF0) + 0x10 + (n % 0xF0)`; the covered range is 30,720 live slots and
higher allocator values are computed from the rule, not natively qualified.

The DATA descriptor's numeric tokens on this profile are live count, retired-row count
and next-identifier cursor. The next-ID token is the next fresh identifier to assign,
not a live count: it was `00272` for 240 live records, became `00273` after adding ID
272, stayed `00272` across one or two deletions, and advanced to `00529` after adding ID
528 to 481 records. Token5 counted the retained `0x44` retired rows (001/002) on the
measured saves. The earlier FR-01F transition `00246 -> 00272` after ten additions is
explained by those additions reaching live ordinal 240 and advancing the cursor past
ID 255 to the next block start 272, not by an operation-count formula. Deleting first,
middle or last records on the 240/241 profile wrote a one-byte-ID `0x44` retired-row
tombstone at the original row offset, removed only its index tuple, did not renumber
live IDs and did not reuse the retired IDs for the next addition; the new row used the
next cursor ID.
The Filer profile also accepts the bounded native shorter-descriptor residue left when
Sort Order is cleared: either `02 03` or more ASCII decimal ordinal tokens separated by
`01` and ending `01 02 03`. The default shared directory profile remains strict and
refuses every nonzero tail and wide ID; arbitrary or malformed residues are still
refused by both.

### Explicit Sort and maintained indexes

FR-01E explicit Sort measurements (2026-12-15) show that the saved fill policy also
depends on the pre-sort input order. Sorting the ascending 42-record QRECORD input
saved `20/22` with route `R034`; DATA page 6 and index page 7 are byte-identical to the
FR-01D incrementally maintained sorted-42 save (only the directory table order differs).
Sorting the descending 42-record input reproduced the published DIALOG-INPUT-001
fixture byte for byte (`21/21`, route `R035`). Sort on 41 records stayed `41`; 101
ascending records stayed on one page as `20/20/20/41`; 102 records added a second index
page as `20/20/20/20/22`. Descending 85 records stayed on one page as `22/21/21/21`.
Repeated Sort with the same key returned the input bytes unchanged in both measured
layouts. Clearing the Sort Order restored physical order and sentinel routes, but natively
left a stale nonzero directory tail. FR-01F accepts that bounded native residue in the
Filer profile while the default shared directory profile still refuses it; see
[the FR-01F report](../research/filer-selected-comparisons-20261217.md).
Finite routes equal the ten-byte prefix of the group's terminal tuple key in all measured
explicit-sort saves; the last populated group is sentinel. For all-`DUPL` keys and the
mixed key set, explicit Sort reversed equal-key input ID order. No reduced shared-prefix
route appeared for the measured all-`PRE` five-byte keys. See
[the FR-01E report](../research/filer-index-reconstruction-20261215.md).

FR-01E lifecycle edits on those explicit-sort saves stayed local in the measured
cases: adding `R057` appended ID 58 to make groups `20/23`; editing `R020` to
`Z999` moved the tuple to the end of group 1 and saved `19/23` without
renumbering; a CARMAINT non-key edit left index order and groups unchanged.
Deleting a first, middle or last record wrote a native `0x44` retired-row tombstone at
the original row offset, removed only its tuple and left IDs untouched; FR-01G later
confirmed on 239–241-record saves that token5 counts retired rows, additions after
deletion allocate the next cursor ID (272) rather than reusing a retired ID, and the
next-ID token does not roll back; deleting
the 22 tail records of the 102-record save removed index page 8, shrank the file
to eight pages and saved 80 records on page 7 as `20/20/40`. Sorting again after
the add or the page deletion returned byte-identical input bytes.

## GRAPHICS encoding reference

The [native graphics study](../research/graphics-native-20261117.md)
identifies the transform on measured files and correlates its `F`, `R`
and `&` records with complete card and report forms. The historical
predictions and validation questions below describe the manufacturer source.

The guide says GRAPHICS stores **binary graphics data encoded in an “encrypted” format** because the database permits only ASCII data. It gives no transformation algorithm, graphics primitive grammar, or coordinate representation. **“Encrypted” is the manufacturer's word; this is not evidence of a cryptographic cipher.** The scanned section labels possible fields `RECORD` and `BITS` but gives no recoverable sizes or full semantics; treat their meaning and schema as unresolved until verified against native DBCOLS.

For graphics research:

1. Create an empty Form Setup database and confirm whether GRAPHICS is absent.
2. Add exactly one graphical element; track GRAPHICS table introduction, record bytes, index changes and LAYOUTS changes.
3. Move/resize/recolor the same graphic on independent clones; use controlled differentials.
4. Inspect allowed byte alphabet, per-record framing, encoded-length relationships, and candidate reversible transforms. Never assume raw binary Form Manager bytes occur verbatim inside a .FIL row.
5. Produce an equivalent graphic using Draw and paste it into Text; compare **normalized inner graphic payloads** when the Filer encoding becomes understood.
6. Repeat with disposable CARMAINT/INVNTORY copies. Their GRAPHICS row counts do not prove a one-to-one relationship to visual objects.

**Native context:** PR #110's CARMAINT sequence preserved unchanged metadata/graphics table pages through DATA mutations, but that is not direct evidence about their graphics payload encoding. The native QRECORD file lacks GRAPHICS, confirming optionality.
