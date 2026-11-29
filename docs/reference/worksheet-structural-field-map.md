# DeskMate Worksheet WKS structural field map

Consolidated physical-storage map for the DeskMate 3.05 Worksheet `0E WKS`
container, derived from the 44 committed native specimens, the W01–W29
controls, and the 2026-11-29 FR-06 experiments. It separates what is
**measured** from what is **inferred** and from what remains **unknown**.

Evidence: [native Worksheet study](../research/worksheet-native-20261117.md),
[encoding and writer report](../research/worksheet-encoding-writer-20261129.md),
[evidence receipt](../evidence/fr06-worksheet-encoding-20261129.json), and the
[manufacturer's account](tandy-worksheet-format.md).

This map describes a **physical container**, not worksheet semantics. A cell's
spreadsheet meaning (label, number, formula, input, text block) is carried by
which of the five lists holds it; the arithmetic and display behaviour of the
application is outside this document.

## Outer layout

| Zero-based range | Measured content |
| --- | --- |
| 0–3 | File identity `0E 57 4B 53` (`0x0E`, `W`, `K`, `S`). Constant in all 44 specimens. |
| 4–21 | Constant in all 44 specimens: `00 05 1E 28 1E 05 64 28 1E 05 46 42 38 00 00 00 00 01`. The manufacturer calls this range the common Page Setup header; no specimen in the corpus varies it, so its individual fields are **not established** here. |
| 22–121 | 100 one-byte column widths. Array index 1 is user column 1. Default is `0x0A` (10) in every specimen; W11 raised column 1 to `0x10` (16) and changed no other byte. The reader bounds usable widths to 4–77 per the manufacturer. |
| 122 | Extreme used row, one based. `0` in a fully empty sheet; `99` in WSPARSE and in the FR-06 boundary candidate. A text block extends it to the block's last row. |
| 123 | Extreme used column, same rules. |
| 124–125 | Little-endian pad size. Equal to file length minus 22 in all 44 specimens and in both shipped comparators. |
| 126–175 | Five 10-byte TOPLIST descriptors, in label, number, formula, input, text-block order. |
| 176 onward | The five cell arrays, concatenated in that same order. |
| After the last cell array | Packed NUL-terminated string pool. A stored string offset is relative to file offset 126, **not** to the pool start. |

There is no separate index, page table, checksum, or trailer. The file is a
single serialized pad, which matches the manufacturer's description and the
manual's statement that Worksheet uses GUF high-level file I/O rather than the
database engine.

## TOPLIST descriptors

Each descriptor is five little-endian 16-bit words.

| Descriptor offset | Field | Measured behaviour |
| --- | --- | --- |
| 0 | start pointer | Absolute in-memory address of the list's first record. |
| 2 | end pointer | Start plus the list's byte span. |
| 4 | cell size | 6, 14, 14, 14, 8 for the five lists. Constant in every specimen and equal to the record sizes below. |
| 6 | status | `0x000A`, `0x0002`, `0x0002`, `0x0002`, `0x0000` in all 44 specimens. Meaning of the individual bits is not established. |
| 8 | count | Number of records **including** one dummy terminator. Always at least 1. |

Two invariants hold in every one of the 44 specimens and every list:

1. `end − start = count × size`.
2. `start = 0x71E0 + (cells_start − 176)`, where `0x71E0` is 29,152 decimal.

The span is not interpreted modulo 64 KiB. No measured list ends below its own
start pointer, and the final end pointer never exceeds `0xFFFF`; a wrapped pair
is refused rather than reinterpreted.

The second is the **pointer rebasing rule**. All five lists share one base per
file, so the five stored addresses are a total function of the layout. The
2026-11-17 campaign showed that the base is a property of the saving session,
not of the document: the shipped `LOAN.WKS` and `TVM.WKS` carry `0x6CE0`, and a
deliberate −1280 shift of all ten pointer words in a copy of W15 still opened
natively, after which Save As regenerated `0x71E0` (WFIX). The rule is
therefore *predictable for this installation profile* and *not load-bearing for
correctness*.

`parse_bytes(..., expect_pointer_base=...)` validates both invariants on
request. Without that argument the reader treats the words as opaque, which
preserves its earlier behaviour and its tolerance of other save sessions.

## Cell records

Every record begins with the same four fields. The row and column are one
based and must lie inside the extent bytes above.

| Offset | Field |
| --- | --- |
| 0 | Row. |
| 1 | Column. |
| 2–3 | Status word. |
| 4–5 | String offset, relative to file offset 126. |

| List | Size | Additional fields | Observed status words |
| --- | --- | --- | --- |
| label | 6 | none; the string is the label text | `0x000A` only |
| number | 14 | IEEE-754 binary64 at 6 | `0x0002`; `0x0040`, `0x0042`, `0x0044`, `0x004A`, `0x004C` after Cells → Format choices |
| formula | 14 | binary64 cached result at 6 | `0x0002`, `0x0092`, `0x0192`, `0x00A2`, `0x00B2`, `0x0012` |
| input | 14 | binary64 stored value at 6 | `0x0002`, `0x0092` |
| text-block | 8 | extent minus one at 6 (rows) and 7 (columns) | `0x0001` only |

Measured status-bit readings:

- `0x0010` appears in every measured formula record.
- `0x0080` accompanies a displayed result or error state. It does **not**
  indicate freshness: W06 stores a stale `5` with the bit set.
- `0x0100` marks the arithmetic error observed for division by zero.
- `0x0020` marks the out-of-bounds reference error observed in WREF/WREFC.
- `0x0008` tracks explicit decimal precision digits, and `0x0008`/`0x0040`
  together track the observed Left alignment; Currency and explicit Decimal
  with two places were byte-identical (WDP2/WCU).

Number records carry both a binary64 value and a display string. For the
default format the string is fixed two-decimal text (`0.00`, `1.00`, `12.50`,
`-7.00`, `123456789.00`); it does not shrink to fit the column. Formula
records store the editable expression verbatim, for example `R1C1+R1C2` or
`R1C1/0`; there is no compiled expression or reference index in the record.
Input records store the field name in the pool and the value in the binary64
field.

Text-block records store extent minus one. The stored string holds hard line
breaks as `CR`, uses `LF` for the application's automatic word wrap, pads with
`0x01` to the block's capacity, and terminates with `0x02`. The pad length is
extent dependent, which is why a 63 × 7 block reaches 4,853 stored bytes.

## Counted dummies

Each list ends with one dummy at row 100, column 100 — outside the user grid.
It is a real record of the list's size and is counted by the descriptor. Its
coordinate identifies the terminator independently of the other bytes, and the
bytes after the coordinate are **allocator residue**, not document content.
Examples: the number dummy in W02 retains `64 64` at offsets 10–11, and the
formula dummy in most specimens does the same.

Zero-filled dummies are equally native: W00, W01, W09, W10, WCTX, WFIX, WGRW
and WEMPTY all store `64 64` followed by zeros. A writer may therefore emit
zeroed dummies and remain native-compatible. Byte-exact reproduction of a
*specifically typed* native file requires its residue, which is a save-history
artifact and not part of the format.

## String pool

The pool is a sequence of NUL-terminated strings in code page 437. Every real
cell references exactly one entry by its offset, measured from file offset 126.
Each cell owns its own entry: W09 and W10 store separate copies of an identical
label rather than sharing one. Pool order is edit-history dependent — W05
stores the newest expression first, and WBACK holds the same cells and formula
as W06C in a different order.

The reader rejects an unreferenced tail, duplicate cell coordinates, dummies
off (100,100), and misaligned offsets. Clearing cells compacts the pool:
W14 is byte-identical to W01, and clearing the only label in W15 returns a
byte-identical W00.

## Physical storage versus logical semantics

- Physical: five homogeneous typed arrays plus one string pool. Records are
  ordered by column, then row, within each array.
- Logical: a sparse 99 × 99 grid. A coordinate identifies at most one real cell
  across all five lists, and unused coordinates cost nothing.
- The two extent bytes are the only used-range information; a single R99C99 cell
  makes the extent 99,99 without materializing intermediate rows.
- The number of physical cells is the sum of `count − 1` over the five lists, so
  a "sparse" sheet and a "dense" sheet are not distinguishable from the header
  alone.

## Capacity bounds

Every length-bearing field is 16 bit: the pad-size word, both pointers, the
string offsets, the list counts and the spans. A serialized worksheet therefore
cannot exceed 65,557 bytes, and no cell region can start beyond the addressable
pointer window. The end pointer is the hardest bound: a list whose last record
would end at 65,536 cannot be encoded, even when the whole file is still under
the pad-size limit. A dense 99 by 99 grid of numbers would need 137,214 bytes of
cell region alone, so the container is a **sparse** format by construction. No
native specimen came near the cap; the largest measured case is 5,094 bytes with
three clusters.

## Unknown and reserved

- Bytes 4–21: constant here, documented as Page Setup, not varied by any
  corpus experiment. Page Setup differences are unmeasured.
- TOPLIST status bits: constant per list in the corpus; their meaning is not
  established.
- Dummy trailing bytes: residue, deliberately not interpreted.
- Whether `0x0010` on formulas is a type marker or a display flag.
- Formula cache freshness: the application reopens a stale cache without
  complaint, so freshness is not encoded in a measured bit.
- Behaviour above 99 rows or columns, and multi-cluster allocation beyond the
  5,094-byte WGRW case.
