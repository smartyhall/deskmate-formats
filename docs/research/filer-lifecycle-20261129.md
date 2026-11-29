# DeskMate 3.05 Filer lifecycle, allocator and bounded writer

Campaign `format-FR01-filer-lifecycle`, 2026-11-29. Branch
`freebuff/format-fr01-filer-lifecycle`, worktree
`.worktrees/format-fr01-filer-lifecycle`, base commit `00884e3`. This report
extends the completed [F00–F07 native record series](filer-native-20261117.md),
the QRECORD Form Setup pair, the five-insertion pressure series, the four HU002
specimens, the [DBrepair qualification](historical-utility-qualification-002.md)
and the shared framing work in [database components](database-components.md).
Those controls were not repeated.

Matrix campaign `fr01-filer-lifecycle`; readiness rows `filer.030500` and
`dmdb.shared-framing`. The sanitized per-trial record is
[the campaign evidence file](../evidence/fr01-filer-lifecycle-20261129.json).

## Objective and answer in one paragraph

Filer 3.05 keeps a database in memory and writes it once, at clean close. The
DATA area is a densely packed, append-only row stream whose record IDs are not
identities but the row's ordinal position plus a fixed base of 16; the
`next-ID` token is therefore `16 + live row count`. Editing a row removes it
from its position and appends it at the end, which renumbers every row after
it. A new row is written on the current chain page only if it fits entirely;
otherwise the next page in the chain is used, and a new page is allocated only
when the chain ends. The index is a key-partitioned structure with four groups
per page and at most 41 tuples per group, so one index page holds at most 164
live rows. Sorting rewrites the tuple order only, never the rows, and leaves
the DATA descriptor without its trailing sort ordinals plus a nonzero
directory tail that the shared parser refuses. On that evidence this campaign
earns a **bounded, opt-in one-record appender**: it reproduces the native
one-record QRECORD file byte-for-byte from the empty native file, and a
tool-built file it produced was opened, counted and saved by native Filer with
no byte changed.

## Environment, session and receipts

| Item | Value |
| --- | --- |
| Machine | Tandy 1000 RSX, i386SX 25 MHz, 4,096 KiB, 86Box automation build, seed 1 |
| Transport | Authenticated loopback socket, held at 0 ms, headless Qt launch |
| Base images | Stopped 2026-11-17 campaign clones (`f00`, `f02`, `f04`, `pressure`, `f-clean-one`) |
| Sessions | 33 separate disposable clones, one guest at a time, own port 8771 |
| Emulated guest time | 1,266,317 ms across those 33 sessions |
| Captures | 107 framebuffer PNGs, private |
| Extraction | 7-Zip on each stopped image; whole-tree SHA-256 manifests |

Every trial cloned a named stopped parent into a private machine directory,
launched the qualified build held at zero, replayed one recorded keystroke
sequence, stopped the guest, and extracted the whole DOS tree. Content changes
were separated from timestamp-only changes for all 242 files. The harness is
[`experiments/fr01-filer-lifecycle/run_trial.py`](../../experiments/fr01-filer-lifecycle/run_trial.py);
the sanitized evidence generator is
[`summarize.py`](../../experiments/fr01-filer-lifecycle/summarize.py).

The 2026-11-17 campaign used a visible launch. This campaign used the headless
mode the launcher documents, because the sessions were unattended batch runs
rather than demonstrations, and host window handling is not part of the
measurement. Guest control remained the authenticated socket only. No
screenshot was the measurement.

## Results matrix

| ID | Operation | Outcome |
| --- | --- | --- |
| G10 | Reopen F04 and F07, read, exit without edit | **Measured**: both disks byte-identical, zero content changes |
| G11 | Grow a nonterminal row, copy the image before close | **Measured**: pre-close image equals the parent disk exactly; all writes appear at close |
| G12 | Sort on a key that reverses index order | **Measured**: tuple order reversed; rows and IDs unchanged; descriptor quirk recorded |
| G13 | Conditional Find with a valid predicate | **Blocked**: operator radios unreachable (see below) |
| G14 | Non-matching Find, then cancel | **Blocked**: same control, same reason |
| G15 | Grow the middle record of a three-row set | **Measured** on both middle definitions |
| G16 | Delete the middle record of a three-row set | **Measured** on both middle definitions |
| G17 | DATA page allocation threshold | **Measured**: fit-in-page rule with three full pages |
| G18 | Delete then insert an equal-length row | **Measured**: no hole reuse; append after compaction |
| G19 | Delete then insert a row 40 bytes longer | **Measured**: append; the freed span is not reused |
| G20 | Index page capacity and second page | **Measured**: 175 entries across two index pages |
| G21 | Native acceptance of a tool-built record | **Measured**: opened, counted 1 of 1, saved byte-identically |
| G22 | DESK FORMSET second schema with a numeric field | **Not executed**: step budget spent on G11–G21 and the writer; see limitations |

## The lifecycle statement

### 1. Nothing reaches the disk before clean close

Two trials grew a record and copied the 53 MB image while the form was still
open and dirty, then closed normally and extracted again.

| Trial | Edit visible on screen | Disk at copy | Disk after close |
| --- | --- | --- | --- |
| G11 redesign | `SHOP7Q9` → `SHOP7Q9X` in the first physical row | `c1623eb2…52f2a`, identical to the parent | `4afa7205…01d26` |
| G11 first attempt | `BAY3-LONG7` replaced by `PRE` | parent bytes, identical | changed |

In both cases the paused copy matched the parent image exactly. After the
close, CARMAINT.FIL changed in the row region (`0x2004–0x2035`) and in the
index page (`0x242A` onwards); no other file changed. A pause is not an
instruction-level breakpoint, but the copy was taken with the CPU held and the
guest never resumed through a write between the copy and the close, so the
observation is "no measured write before close", not an inference from a
timeout.

This retires open question 1 of the campaign specification: there is no
intermediate on-disk state for a writer to model, and a crash before close
loses the whole in-memory edit.

### 2. Record IDs are positional, not identities

Across all specimens, the first record is `16` and the directory token after
the record count is `16 + count`. The 175-record growth specimen makes the rule
explicit: row *n* of the packed stream carries ID `16 + n`, for every *n* from
0 to 174, and its `next-ID` token is `191`.

| Specimen | Count | Next-ID token | IDs in physical order |
| --- | ---: | ---: | --- |
| three-row | 3 | 19 | 16, 17, 18 |
| G16 middle delete | 2 | 18 | 16, 17 |
| G17 growth | 175 | 191 | 16 … 190 |
| QRECORD one | 1 | 17 | 16 |

Consequences:

- "ID reuse" after a delete-then-insert (HU002 churn) is not a free list. The
  counter is a high-water mark derived from the live count, so it *falls* when
  the highest-numbered row is deleted and the next insert lands on the same
  number.
- Two rows can swap IDs across one close, as F07 and G11 already showed. ID is
  therefore unusable as a stable record identity in a diff, a sync tool or an
  export key. Row content plus position is the measurable identity.
- The one-byte ID in the row marker caps this framing at 255 live rows before
  the ID would not fit in the byte; that state was not reached and is refused
  by the writer.

### 3. Edit is delete-and-append

A row whose content changes is removed from its position and appended at the
end of the packed stream, then all rows are renumbered by position.

| Trial | Edit | Rows before (id: offset, length) | Rows after |
| --- | --- | --- | --- |
| G15 middle index record | MIKE7Q9 `CCC3` → `CCC3-EXT` | 16:0x2000/24, 17:0x2018/19, 18:0x202B/21 | 16:0x2000/24, 17:0x2018/19, 18:0x202B/25 |
| G15B middle physical row | ALFA2 `BAY2` → `BAY2-EXT` | 16:0x2000/24, 17:0x2018/19, 18:0x202B/21 | 16:0x2000/24, 17:0x2018/21 (MIKE), 18:0x2037/23 (ALFA2) |
| G11 first physical row | ZULU7Q9 `SHOP7Q9` → `SHOP7Q9X` | 16:0x2000, 17:0x2018 | 16:0x2000/25 (ALFA2), 17:0x2019/25 (ZULU7Q9) |

F04's terminal growth kept both IDs because the edited row was already last:
removing it and appending it produces the same position. That is why it looked
in-place. Every other growth moves the row.

### 4. Delete compacts; freed spans are never reused

Deleting a row removes its bytes and packs the following rows upward, then
renumbers. There is no retired-row marker in Filer DATA, no free list and no
reuse of the freed span for a later insert.

| Trial | Deleted | Rows after | Reinsertion |
| --- | --- | --- | --- |
| G16 (last physical) | MIKE @0x202B | 16:0x2000, 17:0x2018 | — |
| G16B (middle physical) | ALFA @0x2018 | 16:0x2000, 17:0x2018 (MIKE compacted up) | — |
| G18B | ALFA @0x2018 | 2 rows, packed | equal-length ZETA appended at 0x2037, ID 18 |
| G19B | ALFA @0x2018 | 2 rows, packed | 56-byte ZETA appended at 0x2037, ID 18 |

Open questions 5, 6 and 8 of the specification are answered: the middle row
behaves exactly like any other edited row, the delete compacts only what
follows it, and the freed bytes are never reused — a later row always lands
after the last live row.

### 5. Allocation: fill the page, then follow the chain

Rows are appended to the current page's stream while the whole row fits. When
it does not, the next page in the packed-12 chain is used, and a new page is
allocated only when the chain ends.

| Page | Rows on it | Last row ends at | Slack | First row of the next page |
| --- | ---: | ---: | ---: | --- |
| 8 | 56 | +1018 | 6 bytes | 0x3800 (page 14, ID 72) |
| 14 | 56 | +1008 | 16 bytes | 0x4000 (page 16, ID 128) |
| 16 | 56 | +1008 | 16 bytes | 0x4400 (page 17, ID 184) |
| 17 | 7 | +126 | 898 bytes | — |

The next row in every case was 18 bytes, which does not fit the remaining
slack. Data pages therefore hold `floor(1024 / row_length)` rows of one length
when the table is uniform, and the observed rows are contiguous within a page
with no gaps.

### 6. Index capacity is 164 tuples per page in four key-routed groups

The index page is a 40-byte routing header (four ten-byte keys) followed by
four 246-byte groups. Each group holds at most 41 six-byte tuples, so one page
holds at most 164 entries. The 175-record growth specimen needed a second
index page:

| Index page | Group sizes | Entries |
| --- | --- | ---: |
| 9 | 20, 20, 20, 20 | 80 |
| 15 | 20, 20, 20, 35 | 95 |

Page 9's routing keys read `P017`, `R037`, `R057`, `R077`; page 15's read
`R097`, `R117`, `R137`. Entries are distributed by key range, not by
insertion order, so a page can be well under its 164-tuple maximum while a
second page exists. The structural limit is 164; the exact live-row count at
which the second page appeared was not bracketed between 164 and 175 and is
recorded as a bound, not a measured transition.

The shared parser's common profile accepts one index page per table and
refuses this native state with `unsupported_layout: multiple index pages
unsupported`. The campaign deliberately did not widen that default.

### 7. Sort rewrites the tuple order only, and leaves a descriptor the parser refuses

G12 used a three-row clone whose Serviced by order differs from its Car order,
so a real reversal was possible.

| Specimen | Index order (ID: row offset) | Physical rows | Directory tail |
| --- | --- | --- | --- |
| sort-base | ALFA2 17:0x2018, MIKE7Q9 18:0x202B, ZULU7Q9 16:0x2000 | unchanged | zero |
| G12 sole Serviced by key | MIKE7Q9 18:0x202B, ALFA2 17:0x2018, ZULU7Q9 16:0x2000 | unchanged | **nonzero** |
| G12 empty key list | ZULU7Q9 16, ALFA2 17, MIKE7Q9 18 (physical order) | unchanged | **nonzero** |

Two independent facts follow.

- A distinct key genuinely reorders the index tuples, while record bytes, row
  offsets and IDs stay put. Ordering is an index property, not a storage one.
  This retires open question 2 and contradicts the specification's expectation
  that sorting on Car would reverse the pair: the index was already in Car
  order, so Car sorting is a no-op in that corpus.
- Native Sort drops the DATA descriptor's trailing sort-ordinal tokens and
  leaves the previous tail bytes after the marker (two bytes in the
  sole-key trial, four in the empty-key trial). The strict parser rejects both
  with `unsupported_layout` at the directory marker. A later ordinary insert
  rewrites the descriptor with its ordinals (`3, 1`) and restores a zero tail,
  as the 175-record specimen shows. This is the "shorter descriptor" quirk
  first seen in 2026-11-17, now reproduced on purpose and classified as an
  **explicit rejection**: the shared parser and the new writer both refuse to
  emit it, and it is not a named accepted profile.

### 8. Conditional Find is blocked on this control set

G13 and G14 did not run. The constraint is recorded rather than guessed:

- The Find dialog's operator radios are not in the keyboard focus order.
  Forward Tab from the field list reaches the Value field, then CLEAR, then
  CANCEL; reverse Tab from the field list reaches CANCEL. Pressing `E`, `N`,
  `G` or `=` does not select an operator — those letters move the *field list*
  highlight instead, and the expression line follows the field.
- The guest image does not load a mouse driver: AUTOEXEC.BAT sets only
  `PATH`, `PROMPT` and `TEMP`, and `CONFIG.SYS` has no mouse device. Loading
  the shipped `C:\DOS\MOUSE.COM` at the prompt works (a DeskMate pointer
  appears and the driver prints its banner), but the emulator-to-guest
  mapping is asymmetric: a `−3000,−3000` move clamps at the top-left corner
  while positive deltas scale to roughly 0.028 px/unit horizontally and
  0.009 px/unit vertically. Repeated attempts placed the pointer near, but not
  on, the ten-pixel radio, so the operator could not be established.
- Find itself writes nothing: the file was byte-identical after the dialog
  was opened, exercised and cancelled.

Fil2dbf was not used. DBrepair was not invoked again: its two healthy and six
single-defect results remain the reference, and no measured malformed input
needed a fresh oracle run.

### 9. Metadata scope holds

DBCOLS, LAYOUTS and GRAPHICS pages were byte-identical through insertion,
growth, deletion, reuse, sort and 172-record growth. The only metadata change
in the whole campaign was the DATA descriptor's count, next-ID and ordinal
tokens. GRAPHICS keeps the shipped artwork untouched.

## Bounded writer

`deskmate_formats.filer_writer.append_record(source, fields)` is opt-in and
implements one operation: append one record to a measured single-DATA-table
database whose index fits one page.

Evidence it rests on:

- **Exact reproduction.** Applied to `qrecord-empty.fil` with `F7Q9` it
  returns `qrecord-one.fil` byte-for-byte, including the count token, the
  next-ID token, the row framing and the index tuple at `0x1C28`.
- **Native acceptance.** Applied to the empty file with `M9K2` it produced
  `69de3946…5304`. The file was copied onto the guest from a virtual floppy,
  opened in native Filer (the form showed `M9K2`), counted (one selected of
  one in the file) and saved with Escape. The saved bytes are identical to
  the candidate. The published fixture is
  [`qrecord-tool-m9k2-20261129.fil`](../../tests/fixtures/application-generated/filer/qrecord-tool-m9k2-20261129.fil).
- **Whole-file comparison, not a parser round trip.** The 13-byte diff between
  the native empty and native one-record files is exactly the set of bytes the
  writer touches.

It refuses, with a stable code, every state it has not measured:

| Refusal | Code | Reason |
| --- | --- | --- |
| Field wider than its column | `field_too_wide` | Column widths come from the parsed schema |
| Non-ASCII or framing bytes in a value | `unsupported_field_value` | The row is `0x01`-delimited with `0x80`/`0x01 0x02` framing |
| Digits in a numeric column | `unsupported_field_value` | Only measured digit storage is accepted |
| Field count mismatch | `field_count_mismatch` | Schema is authoritative |
| Index position other than append | `unsupported_index_position` | The writer cannot reproduce application collation |
| Row that does not fit the last DATA page | `data_page_full` | Page allocation is measured but not written |
| Full index group | `index_group_full` | Second index pages are unmeasured for writing |
| Non-Filer container | `unsupported_schema` | Delegated to the strict reader |
| ID beyond one byte | `unsupported_record_id` | The measured framing carries the ID in one byte |

No change was made to `deskmate_formats.database` or to `filer.parse_bytes`.
Portable tests live in
[`tests/portable/test_filer_writer.py`](../../tests/portable/test_filer_writer.py):
exact native reproduction, append framing, empty-table index placement,
non-mutation of the input, seven refusal classes, a bounded-capacity loop, a
classification pass over all 23 committed Filer fixtures (one named refusal,
`qrecord-index-defect-20261127.fil`), and a synthetic regression for the
sorted-descriptor tail.

## Shared database findings and the FR-02 comparison surface

Against H-DB1 (a shared DMDB engine versus a shared convention), this campaign
is **supporting but not decisive**:

| Observation | Bearing |
| --- | --- |
| Directory, 1,024-byte pages, packed-12 chains, 6-byte tuples and the `16 + ordinal` ID rule hold unchanged in a Form Setup-created schema with no shipped artwork | Supports the shared low-level structure rather than a Filer-specific codec |
| Filer writes nothing until close; deletion compacts and leaves no retired row | **Contradicts** copying Filer's deletion policy to Calendar, which retains a retired row (E16) |
| Filer renumbers IDs by position, so two rows can swap IDs across one close | Neutral for whether Calendar shares the engine, but a warning: Address Book and Calendar ID stability must be measured separately, not assumed |
| Sort rewrites tuple order only and can drop descriptor ordinals | Neutral; Calendar's index repartition was measured separately and must not be treated as the same operation |
| One index page holds at most 164 tuples in four key-routed groups | Structural evidence for a shared index format; Filer's second-page allocation is measured, the other applications' are not |

For FR-02 (Address Book), the reusable surface is: the page/tuple/chain
geometry, the ordinal-ID hypothesis to test independently, the "write at close
only" expectation to re-measure, the fit-in-page allocation rule, and the
explicit rejection of the sorted-descriptor tail. FR-02 must not inherit
Filer's compaction policy or its ID renumbering as if they were engine
behaviour; those are measured Filer behaviours on a two- and three-row
corpus.

## Remaining blockers

- **Find operator.** Needs a qualified pointer path (a calibrated,
  direction-symmetric pointer facility with a completed-move check) or a
  documented keyboard accelerator. Both are tooling work, not format work.
- **Second index page for writing.** The writer refuses it. Emitting one
  requires the routing-key rule, which was only observed through native
  output.
- **IDs above 255.** The row marker's second byte holds the ID; no specimen
  reaches the boundary.
- **G22 second schema.** DESK FORMSET with a numeric field was not executed in
  the remaining budget; the 2026-11-17 K-column creation remains the only
  measured schema-creation path.
- **Cross-version.** No 3.0 or 3.03 Filer specimen was compared.

## Publication and licensing

- Application-created synthetic databases are published under the standing
  synthetic-research grant. The one published fixture is the tool-generated,
  natively accepted QRECORD-schema candidate; its provenance, size and hash
  are in `tests/fixtures/application-generated/manifest.json`.
- CARMAINT-derived specimens are **not** published: they embed the shipped
  GRAPHICS artwork and form. Their hashes, byte ranges and structural facts
  are published in the evidence file; the files themselves stay private.
- One screenshot is published: `ui.filer.count-tool-file` records the native
  Count result for the tool-built file, under
  `website/src/assets/reference/format-fr01/`. Remaining captures stay private,
  including every CARMAINT screen that shows the shipped card artwork.
- No commercial media, installed program tree or private path is included.

## Reproducing the portable checks

```sh
PYTHONPATH=src python -m unittest discover -s tests/portable -p test_filer_writer.py
PYTHONPATH=src python -m unittest discover -s tests/portable -p test_filer_native.py
python tools/verify_format_readiness.py
python tools/audit_repository.py
```

The trial harness needs the private lab: the stopped parent images, the 86Box
automation build and an exclusive socket. It refuses to clone a sealed
baseline and never writes outside its own machine directory.
