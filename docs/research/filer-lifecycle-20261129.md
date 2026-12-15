# DeskMate 3.05 Filer lifecycle, allocator and bounded writer

Campaign `format-FR01-filer-lifecycle`, 2026-11-29. Branch
`freebuff/format-fr01-filer-lifecycle`, worktree
`.worktrees/format-fr01-filer-lifecycle`, base commit `00884e3`. This report
extends the completed [F00–F07 native record series](filer-native-20261117.md),
the QRECORD Form Setup pair, the five-insertion pressure series, the four HU002
specimens, the [DBrepair qualification](historical-utility-qualification-002.md)
and the shared framing work in [database components](database-components.md).
Those controls were not repeated.

The branch was cut from `00884e3` and, for this review round, rebased onto the
then-current main `5ed1659` (PR #240). The rebase changed no measured result: it
carries the upstream Address Book campaign and its manifest entries, and the
only conflict was a textual one in a fixture manifest.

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
| G11 | Grow a nonterminal row, copy the image before close | **Measured** in two sessions: the pre-close copy equals the parent disk; the change appears at close |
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

In both cases the paused copy matched the parent image exactly: no persisted
change was observed in either experiment while the form was dirty. After the
close, CARMAINT.FIL changed in the row region (`0x2004–0x2035`) and in the
index page (`0x242A` onwards); no other file changed. A pause is not an
instruction-level breakpoint, so this is "no observed write before close in
these two sessions", not a universal durability guarantee: another Filer
operation or a different state could write earlier, and none was measured.

This retires open question 1 of the campaign specification for the measured
edits: there was no intermediate on-disk state for a writer to model in these
sessions, and a crash before close loses the whole in-memory edit.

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
| G15B middle physical row | ALFA2 `BAY2` → `BAY2-EXT` | 16:0x2000/24, 17:0x2018/19, 18:0x202B/21 | 16:0x2000/24, 17:0x2018/21 (MIKE), 18:0x202D/23 (ALFA2) |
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
| G18B | ALFA @0x2018 | 2 rows, packed | equal-length ZETA appended at 0x202D, ID 18 |
| G19B | ALFA @0x2018 | 2 rows, packed | 56-byte ZETA appended at 0x202D, ID 18 |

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

> **Correction (2026-12-15).** DIALOG-INPUT-001 reached the operator radios
> and executed equality and range Finds. The earlier statement that the
> radios are not in the keyboard focus order was incomplete: Tab or Right
> reaches the group, Up and Down move an internal focus without changing the
> selected dot, and Space selects the focused operator. The blocked record
> below is retained as the FR-01 measurement; see
> [the dialog-input report](dialog-input-001-20261215.md).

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

`deskmate_formats.filer_writer.append_record(source, fields, *, index_position=None)`
is opt-in and implements one operation: append one record to a database whose
DATA table has the measured single `FTXT_A` `K` column, whose DATA area is one
page and whose index fits on one page. The profile is pinned, not inferred.

### Native acceptance of a generated record

- **Exact reproduction.** Applied to `qrecord-empty.fil` with `F7Q9` it returns
  `qrecord-one.fil` byte-for-byte, including the count token, the next-ID
  token, the row framing and the index tuple at `0x1C28`.
- **Native acceptance.** Applied to the empty file with `M9K2` it produced
  `69de3946…5304`. The file was copied onto the guest from a virtual floppy,
  opened in native Filer (the form showed `M9K2`), counted (one selected of
  one in the file) and saved with Escape. The saved bytes are identical to the
  candidate. The published fixture is
  [`qrecord-tool-m9k2-20261129.fil`](../../tests/fixtures/application-generated/filer/qrecord-tool-m9k2-20261129.fil).
- **Whole-file comparison, not a parser round trip.** The 13-byte diff between
  the native empty and native one-record files is exactly the set of bytes the
  writer touches.

These facts cover the empty-to-one QRECORD operation. No native session opened
a file this writer appended to a nonempty table, so every nonempty result is a
**structural extrapolation** from the measured append rule, not a
native-accepted state. A nonempty call therefore requires the caller to assert
the final index position (`index_position`); the writer cannot compare
application collation and refuses to guess where a new key belongs.

### What the writer enforces

Before constructing a byte it re-derives the physical rows from the DATA page
and refuses any state outside the profile:

| Check | Refusal code |
| --- | --- |
| Non-Filer container, or a table set other than DBCOLS/LAYOUTS/DATA | `unsupported_schema` |
| DATA is not the measured single 22-byte `FTXT_A` `K` column | `unsupported_schema` |
| Descriptor is not the measured eight-token DATA form | `unsupported_layout` |
| DATA chain is not one page | `unsupported_data_pages` |
| Retained `0x44` rows are present | `unsupported_retired_rows` |
| Directory count, physical rows and index tuples disagree, or next-ID is not 16 + live count | `unsupported_counters` |
| Record IDs are not 16 + physical ordinal | `unsupported_record_ordinals` |
| Rows are not contiguous, or the stream has no terminator | `unsupported_data_stream` |
| Key-routed or multiply populated index groups, holes, or a non-clear target slot | `unsupported_index_state` |
| A nonempty table without an explicit index assertion | `index_position_required` |
| An index position other than the final tuple | `unsupported_index_position` |
| A field argument or element that is not `str`/`bytes` — mapping, set, generator, number, `bytearray`, `memoryview` or `None` | `unsupported_field_type` |
| A column that is not the measured `K` kind, including every numeric schema | `unsupported_column_type` |
| A value containing NUL, a control byte, non-ASCII text or a framing byte | `unsupported_field_value` |
| A value wider than its column | `field_too_wide` |
| A field count that disagrees with the schema | `field_count_mismatch` |
| A row that does not fit the measured page | `data_page_full` |
| A full first index group | `index_group_full` |
| A record ID beyond one byte | `unsupported_record_id` |

`fields` is the single column's value: the `str` or `bytes` value itself, or a
one-element list/tuple of it. The profile pins the declared `FTXT_A` width as
well as its kind: a source whose DBCOLS declaration is anything other than the
measured 22 bytes is refused with `unsupported_schema`, so the writer accepts
one measured width rather than a range. Within it the boundary is exact: a value
of exactly `column.width` bytes is accepted and one byte more is
`field_too_wide`. Twenty-two bytes is the declared column capacity exercised by
portable testing, not a demonstrated native value length — the values in the G21
and native one-record files contain four characters. A value is never truncated,
padded or NUL-filled to reach the boundary.

After writing, it re-reads the result with the strict parser and checks that the
new row, both counters, the asserted tuple position and every unrelated row and
tuple are as intended. It also compares the output with the input outside the
four byte ranges the operation owns, so any change to DBCOLS, LAYOUTS, GRAPHICS
or an unrelated row fails with `writer_verification_failed` rather than being
returned.

No change was made to `deskmate_formats.database` or to `filer.parse_bytes`.
Portable tests live in
[`tests/portable/test_filer_writer.py`](../../tests/portable/test_filer_writer.py)
(25 tests: exact native reproduction including the G21 file, append framing,
empty-table index placement, non-mutation, the owned-bytes boundary, every
refusal class above, the exact width boundary, a mutated DBCOLS declaration
refused as `unsupported_schema`, the accepted argument forms and their stable
refusals, two bounded-capacity loops, a classification pass over all 24
committed Filer fixtures with one named refusal, and a synthetic regression for
the sorted-descriptor tail) and
[`tests/portable/test_filer_example_specimens.py`](../../tests/portable/test_filer_example_specimens.py)
(9 tests over the published specimens described below).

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

FR-02 (Address Book, now integrated on main) independently demonstrates
the same compaction and positional-ordinal behaviour: both applications append
at the DATA tail, sort a separate index by a directory key, renumber ids when a
row moves or a deletion compacts, and leave a zero-filled DATA tail after
compaction. Those agreements support a shared framing hypothesis but do not
make either policy universal: Filer appended a page under pressure while
Address Book never needed to; Address Book commits a deletion immediately with
no save prompt while Filer's compaction was only observed at close; and the
retained Calendar row and static INVNTORY `0x44` rows show that "no retired row"
is not a shared rule either. FR-02 must not inherit Filer's page-growth
behaviour or its close-time trigger, and Filer must not inherit Address Book's
immediate deletion, as if either were engine behaviour.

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
- **Test-environment note, not a format finding.** One Linux portable-test run
  separately hit the deterministic cancellation `LockBusy` failure in the
  supervisor lock tests. It is a known harness-ordering observation, is not
  caused by this campaign's writer or fixtures, and neither the test nor the
  Supervisor locking code was changed here.

## Published example-document specimens

The operator's standing permission for bundled example-derived research
specimens (2026-11-29, `AGENTS.md`; recorded in `LICENSING.md` under *Bundled
example-derived research specimens*) allows the withheld CARMAINT files to be
published rather than described only by hash. Eleven specimens were recovered
from the campaign's stopped guests instead of repeating native work. They are in
[`tests/fixtures/example-derived/`](../../tests/fixtures/example-derived/), with
a manifest that records each trial, the native edit, the expected structure and
the digest, and with REUSE sidecars under
`LicenseRef-Third-Party-Tandy-Example-Document`.

The collection covers the significant findings: the two- and three-row
baselines, the Car sort control, both G12 sorts, middle-row growth with its ID
swap, both middle deletions with compaction and renumbering, both
delete-then-insert trials, and the 175-record growth that needs four DATA pages
and two index pages.

GRAPHICS, LAYOUTS and DBCOLS pages are byte-identical across all eleven files
and are asserted so by the test suite. The two G12 files and the 175-record file
are refused by the strict parser, as measured; the tests read them with a small
tolerant reader and leave the default profile unchanged.

The publication audit carries eight negative regressions over a temporary
checkout (`tests/portable/test_repository_audit.py`): an unlisted specimen, an
unsafe manifest path, a non-Filer magic, a wrong digest and a wrong size, a
missing and a wrongly classified REUSE sidecar, a missing third-party
declaration or publication authorization, a declared-but-absent file, and a
`.fil` inside a built wheel. They narrow this classification to the manifested,
hash-matched, sidecar-classified files; there is no blanket exception.

## Publication and licensing

- Application-created synthetic databases stay under the standing
  synthetic-research grant. The only published tool-generated fixture is the
  natively accepted QRECORD candidate, with provenance, size and hash in
  `tests/fixtures/application-generated/manifest.json`.
- Eleven CARMAINT-derived specimens are newly published under the operator's
  standing example-derived permission, with the repository-wide policy in
  `LICENSING.md` and the narrow `LicenseRef-Third-Party-Tandy-Example-Document`
  classification enforced by the publication audit. They retain the original
  GRAPHICS artwork and LAYOUTS form. Tandy Corporation retains all rights in
  that material; the project licenses only its own selection, metadata and
  tests, and the manifest states each file's source, edits, version and
  research purpose.
- Four CARMAINT documentary captures are newly published on this report's
  website page: the baseline form, the middle-row growth, the middle-row
  deletion and the 175-record state. They show the shipped card artwork
  unchanged.
- The campaign's earlier exemplar `ui.filer.count-tool-file` remains the
  native Count result for the tool-built QRECORD file and is published on the
  same page.
- Before this correction the campaign had published one synthetic fixture and
  one screenshot; the totals are now twelve fixtures and five images, of which
  eleven fixtures and four images are example-derived material published for
  the first time.
- No commercial media, installed program tree or private path is included.
  Guest disk images, journals and unreviewed captures remain private.

## Reproducing the portable checks

```sh
PYTHONPATH=src python -m unittest discover -s tests/portable -p test_filer_writer.py
PYTHONPATH=src python -m unittest discover -s tests/portable -p test_filer_native.py
PYTHONPATH=src python -m unittest discover -s tests/portable -p test_filer_example_specimens.py
PYTHONPATH=src python -m unittest discover -s tests/portable -p test_repository_audit.py
python tools/verify_format_readiness.py
python tools/audit_repository.py
```

The reference-site browser qualification covering this report's page is run
from `qualification/` against the built site, for example
`node cli.cjs --serve-dir ../website/_site --engines chromium,webkit
--profiles desktop,mobile,no-js --pages /research/filer-lifecycle/`.

The image check keeps its bounded per-image wait — at most two seconds for each
unsettled image it scrolls into view as a reader would — and only the total
settling budget rises, from two seconds to eight, so a page with several
deferred images can settle them in turn. The gates themselves are unchanged: an
image still pending after that budget is inconclusive, and a broken image or a
missing `alt` attribute is a finding. The runner never alters a page's loading
policy to obtain a pass.

The trial harness needs the private lab: the stopped parent images, the 86Box
automation build and an exclusive socket. It refuses to clone a sealed
baseline and never writes outside its own machine directory.
