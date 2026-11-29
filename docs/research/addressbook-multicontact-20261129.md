# Address Book multicontact insertion, updates and deletion — 2026-11-29

Campaign `fr02-addressbook-multicontact`, owner Freebuff (native desktop agent),
base `00884e3f8d31f749809c7d5a4056cf6c02354e15` on branch
`freebuff/addressbook-multicontact-001`, dedicated worktree. Matrix scope:
`addressbook.personal.030500` rows B10–B20 of the FR-02 plan
(`docs/research/format-readiness/campaigns/02-addressbook-multicontact.md` on the
readiness workstream, which is not merged into this base).

This report records **native observations, exact bytes and one bounded writer**.
It does not claim arbitrary multicontact support: the writer is exact for the
measured transitions and refuses everything else. Prior phases are unchanged:
[Phase I](addressbook-phase1.md) and [Phase II](addressbook-phase2.md) field
controls, the [two-contact checkpoint](addressbook-two-contact-native-20261117.md),
and the [codec/profile](addressbook-codec.md).

## Provenance boundary

The starting specimens remain what earlier campaigns said they were. The
ten-page empty book and the A01 seed are **tool reconstructions** of unavailable
archival originals; the two-contact book is the **retained native saved file**.
Every trial below began from a byte-identical disposable clone of the preserved
Address Book installation disk
(`d7f117f2521acc1aac2676126d61abf933df5c710ab8ba8446ad9bfd59342ba4`) whose
`PERSONAL.ADR` was replaced offline with the named parent. Original media,
sealed baselines, and other campaigns' guests were never mounted or modified.

## Environment

Pinned as in the two-contact campaign: 86Box source
`855258da966f1594f568350be59e8e1eca082ed1`, executable
`e7e1244588ea721aa239564a43fa2636611ae965ea8431672fdc06d8c12c280d`,
ROM checkout `908394b690f7da28f47727d9876774fd672c4ed3`, Tandy 1000 RSX,
i386SX 25 MHz, 4096 KiB, no dynarec, host RTC sync disabled, disconnected guest
network, no mounted floppy or CD. Every launch was a visible window, held at
0 ms, with `--nohook` and an authenticated loopback socket. One exclusive guest
per trial (`127.0.0.1:8911`–`8922`), one store owner per port, no input
injection, no computer use, no emulator instrumentation.

Concurrency: FR-01's Filer campaign was running its own guest
(`machines/fr01-local/g10-f04`, port 8771) throughout. It was inspected only to
confirm this campaign never bound its port or machine; it was not controlled,
read, or restarted. Address Book findings here are independent of FR-01.

## Procedure

Gestures reuse the qualified two-contact procedure: boot 12 000 ms, `ver`,
`cd deskmate`, `desk address`, then the file list. Newly qualified here:

| Gesture | Observed effect |
| --- | --- |
| `Tab` from the list | Moves the current field from **Index** into **Title**, then First Name, Last Name, Address, City, State, Zip, Company, Work Phone, Home Phone — the record is edited in place in the card |
| `Tab` inside the form | Commits the field and advances |
| `Escape` in a text field | Raises *Save changes to this record before quitting?* (YES selected) |
| `Escape` in **Work Phone** | Cancels the field edit and returns to the list **without** a save prompt; nothing is written |
| `Enter` with no edit | Exits without a prompt when nothing is dirty |
| `F5` then `Down`/`Enter` | Address menu: Add, Copy, Delete, Add to list, Delete from list (disabled), Find, Find next, Call |
| `Ctrl+D` | Delete, identical to the menu item; raises *Delete Record — Are you sure?* with OK |
| `F2` (File) | Format labels, Print labels/document/form letter/address, Exit, Run, About — **no Save item exists** |

Saving always leaves the application: YES on the record prompt saves the record
and returns to DOS. A repeated save therefore requires re-opening the book.

## Measured matrix

Every `SHA-256` is the complete 10,240-byte `PERSONAL.ADR`. "Changed" counts
byte positions against the trial's own parent. Rows are `(offset, ordinal)`;
index entries are `(in-page offset, ordinal)` in stored order. `count`/`next`
are the ASCII tokens at `0x0431` and `0x043B`; `cur` is the CONFIG digit at
`0x200B`.

| ID | Parent | Native action | After SHA-256 | Changed | Row geometry | Index order | count/next | cur |
| --- | --- | --- | --- | ---: | --- | --- | --- | ---: |
| B10 | two-contact | select second, select first, Escape, exit | `c37c62bf…df40` (unchanged) | 0 | `(0,16) (61,17)` | `(61,17) (0,16)` | 00002/00018 | 1 |
| B11 | two-contact | Add MIKE / BRAVO / 555-0111 | `743019344f…d75` | 64 | `(0,16) (61,17) (117,18)` | `(61,17) (117,18) (0,16)` | 00003/00019 | 2 |
| B12 | B11 | Add ANNA / BRAVO / 555-0122 | `c54294bf81…f72` | 66 | `… (173,19)` | `(61,17) (173,19) (117,18) (0,16)` | 00004/00020 | 2 |
| B13 | B12 | Add ZOE / BRAVO / 555-0133 | `f8357848e1…b82` | 63 | `… (229,20)` | `(61,17) (173,19) (117,18) (229,20) (0,16)` | 00005/00021 | 4 |
| B14 | B13 | second contact First Name `ANNA`→`ANNE` | `136435e064…628` | 2 | unchanged | unchanged | 00005/00021 | 2 |
| B15 | B14 | second contact City ``→`METRO` | `cb46ba8e76…70f` | 97 | ANNE moves to tail `(228,20)`; ZOE `(173,19)` | ANNE offset 173→228, ZOE 229→173; ordinals swap | 00005/00021 | 2 |
| B17 | B15 | second contact Work Phone `555-0122`→`555-09998` | `2abb2bc542…16c` | 29 | unchanged, last row grows by 1 | unchanged | 00005/00021 | 2 |
| B16 | B17 | Work Phone `555-09998`→`555-08888` | `82b55d6fb6…67f` | 3 | unchanged | unchanged | 00005/00021 | 2 |
| B18 | B16 | Delete BRAVO, MIKE; confirm OK; Escape | `e82d2e67f5…55a` | 158 | MIKE removed, chain compacted, zeroed tail | MIKE's entry removed; ZOE 117/18, ANNE 172/19 | 00004/00020 | 3 |
| B19 | B18 | Add KILO / DELTA / 555-0144 | `536a3c1eb8…c87` | 64 | `(0,16) (61,17) (117,18) (172,19) (234,20)` | `(61,17) (172,19) (117,18) (234,20) (0,16)` | 00005/00021 | 4 |
| B20 | B19 | open KILO, retype `KILO`, save; repeat | `536a3c1eb8…c87` (identical) | 0 twice | unchanged | unchanged | 00005/00021 | 4 |
| — | B20 | cold reopen, select two records, exit | `9bc064089f…121` | 1 (`0x200B`) | unchanged | unchanged | 00005/00021 | 5 |

Per-trial emulated time: B10 21 228 ms, B11 24 676, B12 24 676, B13 24 668,
B14 24 284, B15 24 820, B17 26 436, B16 26 336, B18 23 072, B19 24 676,
B20 38 232, cold reopen 20 528 ms — **329 156 ms total** across 13 launches.
A discarded navigation trial (25 524 ms) is described under negative controls.

## Findings

### 1. The row prefix is a positional ordinal, not an identifier

`0x80 | (n >> 8), n & 0xFF` is exactly `16 + physical row index` in every
measured state. B15 is decisive: when the edited row was deleted and re-appended
it took ordinal 20 and the row that moved up took 19, without any allocator
step. B18's deletion renumbered `19,20` to `18,19`. The descriptor "next" token
is likewise `16 + count` in all twelve states, including after deletions that
*decremented* it (`00021`→`00020`). Previous "next-identifier" language
therefore over-described the evidence: this profile has no persistent record
identity. A reader or writer must not treat these bytes as stable identifiers.

### 2. Insertion appends physically and inserts by index

B11 adds the third contact at the DATA page tail (`0x1075`) while its index
triple lands between ALPHA and USER A. B12 and B13 repeat this at five
contacts. Physical order is therefore insertion order and never the display
order.

### 3. Collation is LastName then FirstName in byte order for tested ASCII

B12 (`BRAVO,ANNA`) indexes *before* the existing `BRAVO,MIKE`; B13
(`BRAVO,ZOE`) indexes *after* it. Both live between `ALPHA,ZULU` and
`USER A,TEST`. This confirms the manufacturer's LastName/FirstName statement for
upper-case A–Z and space for these values. The DOS `INT 21h/6506` table contents
remain uncaptured, so case equivalence, punctuation, accented characters and
whole-name ties are **not** established; duplicate full names were not tested.

### 4. Field updates are in place only when the row does not have to grow past a neighbour

* Same length (B14 one character, B16 three characters in one phone number):
  only the edited bytes change. Row offset, ordinal, index entry, and both
  counters are untouched.
* Growth of the **last** physical row (B17, +1 byte): the row grows in place and
  the page marker moves; 29 bytes change, the index does not.
* Growth of any **other** row (B15, +5 bytes): the row is removed and appended at
  the tail. Every following row shifts earlier, ordinals are renumbered, and the
  index entries for the moved row and its successor change. `count` and `next`
  are unchanged, and the CONFIG digit still points at the row's *index*
  position.

So a length-changing edit is **not** universally in place, and it is not a
uniform memmove either: the observable is delete-plus-append.

### 5. Deletion is immediate, compacting, and counter-decrementing

Confirming *Delete Record* removes the row, shifts the remaining rows earlier,
zeroes the vacated tail, rewrites the index, and decrements both ASCII counters
in the same action. Escape then returns to DOS **without** a save prompt, and the
extracted bytes prove the deletion was already written. No tombstone, free-list
entry or retained hole was observed. B19 inserts after the deletion and appends
at the tail with ordinal 20 — there is no hole to reuse because none exists.

### 6. The CONFIG digit is the current record, and it is the only selection artifact

`0x200B` holds one decimal digit inside the CONFIG comma list and always equals
the 1-based **index** position of the record left current: B11 2, B12 2, B13 4,
B14 2, B18 3, B19 4. It is written on exit when the value differs. This is why
B10's selection-only control is byte-identical (it ends on the record it started
on) while the cold reopen changed exactly one byte (it ended on `USER A,TEST`,
position 5). **"Selection-only exit is byte-identical" is therefore conditional,
not universal**; the two-contact report's control happened to satisfy the
condition.

### 7. Repeated identical saves are byte-neutral

Two consecutive KILO saves with unchanged content produced the same hash and no
installed-file change. Nothing was rewritten, relocated or renumbered.

### 8. Nothing else moved

In every trial only `PERSONAL.ADR` changed among 143 installed files. Page deltas
stay inside the DATA page (4), the index page (5), and — when the current record
changes — byte `0x200B` on the CONFIG page (8). The DBCOLS, NAMES, and all other
CONFIG bytes, the header words, and pages 1–3, 6, 7, 9 never changed.

## Confirmed, likely, and unknown

**Confirmed (native, exact bytes):** append-plus-sorted-index for third, fourth
and fifth contacts; LastName then FirstName ordering with first-name ties on
both sides; positional row ordinals; `next = 16 + count`; in-place same-length
edits; in-place last-row growth; delete-plus-append for other growth; immediate
compaction on delete; counter decrement; the current-record digit; byte-neutral
repeated saves; single-file footprint.

**Likely:** the same rules extend to nine contacts (the current digit is one
digit) and to any upper-case ASCII name whose byte order fits the plain
comparison. Not measured.

**Unknown:** multi-page growth when the DATA page fills; free-space reuse after
any non-compacting deletion (none observed); case-insensitive or
`INT 21h/6506`-table equivalence; punctuation, accented or lower-case ordering;
duplicate full names; the `Birthday`/`Anniversary`/`n` defaults for records
created by other routes; list membership columns; the print path; and any
behaviour of DeskMate 3.02/3.03 files with these operations.

## Bounded writer

`deskmate_formats.addressbook.multicontact` implements three operations behind
an explicit `experimental=True` opt-in:

| API | Measured rule it reproduces |
| --- | --- |
| `append_contact(source, Contact)` | tail append, sorted index insert, ordinal and counter update, current-record digit |
| `update_field(source, position, field, value)` | in-place rewrite, in-place last-row growth, or delete-plus-append with renumbering |
| `delete_contact(source, position)` | compaction, zeroed tail, index rewrite, counter decrement |

`Book` validates the profile before any operation: ten pages, exact DBCOLS/NAMES/
CONFIG schema, contiguous 0x80-prefixed row chain, one-to-nine rows, ordinals
`16+n`, counters exactly `count` and `16+count`, a single-digit current record,
index entries that locate the rows they sort, and plain byte order with no
duplicate full names. Anything else raises `DatabaseError` with a specific code
(`unsupported_layout`, `unsupported_schema`, `unsupported_collation`,
`unsupported_encoding`, `unsupported_capacity`, `unsupported_value`,
`postcondition`). Only FirstName, LastName, City and Work Phone are writable —
the four fields with controlled UI evidence. Names must be upper-case printable
ASCII.

Each operation re-validates its own output and rejects any change outside an
explicit allowlist of spans: the DATA page, the index entry array, the two
counters, and the current-record digit. Unknown bytes elsewhere are preserved by
construction and proven preserved by comparison.

Reproduction status: from the retained native two-contact fixture and the pinned
chain, the module reproduces **all nine** published specimens byte for byte —
B11, B12, B13, B14, B15, B17, B16, B18, and B19 — without loading them. B10 and
B20 are controls (no operation), and the cold reopen differs only by the
selection digit, which the module does not model.

## Comparative database research (FR-01 Filer, concurrently)

Address Book findings stand alone; this section compares them with what is
*already published* about Filer and Calendar, and preserves the disagreements.
FR-01's live Filer results were not available to this campaign and are not
described here.

| Aspect | Address Book 3.05 (measured here) | Filer (published static only) | Calendar (published) |
| --- | --- | --- | --- |
| Physical placement | tail append; delete-plus-append for non-tail growth | no native record created; placement unmeasured | chronological pages, append within page, new pages appended |
| Index ordering | separate six-byte `(page, in-page offset, ordinal)` array sorted LastName/FirstName; physical order unrelated | no index observed natively; literals only | chronological unique LE16 triples |
| Allocation and capacity | no allocation observed: the chain only grows inside page 4; no page addition in any trial | page semantics untested | MSB-first packed 12-bit page chain, new page on shortage |
| Identifier assignment | **no identifier**: the two prefix bytes are `16 + row index` and are renumbered by edits and deletions | unmeasured | record numbers appear in index triples |
| Deletion | immediate compaction, zeroed tail, counters decremented, no tombstone | unmeasured | an earlier deletion did not change the page chain |
| Compaction | every deletion compacts | unmeasured | not observed |
| Space reuse | none needed; the chain is compact after every operation | unmeasured | allocator can reuse free slots in the map |

The important disagreement to preserve is the **identifier model**. Calendar's
triples carry record numbers, and Address Book's triples carry a position that
looks like one until an edit or deletion renumbers it. Treating Address Book
rows as having stable IDs — the reading implied by earlier "next-ID" wording —
would be wrong. Filer's model is still unmeasured, and this campaign deliberately
does not force it into either shape.

No shared database infrastructure was modified: this change is confined to
`addressbook/` and its tests, so it cannot conflict with FR-01's Filer work.

## Negative controls and discarded trials

* **B10** — selection-only exit left all 143 installed files identical and the
  ADR hash unchanged.
* **B20** — two identical saves left every byte identical.
* **Cancelled field edit** — Escape on an edited Work Phone produced no prompt
  and no write; the extracted file was byte-identical (`b16-cancel`, retained
  privately as a gesture finding, not published as a fixture).
* **Wrong-target navigation** — an early B15 attempt opened the book on the
  last-edited record rather than the list head, typed `METRO` into `ALPHA,ZULU`,
  and was abandoned **without saving** by quitting the emulator; the disk was
  discarded and the trial repeated with deterministic navigation (Down to the
  end, then Up). This is how the "book reopens on the last current record"
  behaviour was noticed; it is corroborated by the CONFIG digit in Finding 6.
* Each trial used a fresh clone, so no trial replayed an uncertain save. No save
  prompt whose meaning was unclear was ever confirmed: every prompt was captured
  and read before Enter.

## Validation

Portable regression: `tests/portable/test_addressbook_multicontact.py`, 15 tests
covering the nine exact transitions, the geometry invariants of each rule, and
15 refusal paths (opt-in, encoding, case, width, field, position, counters,
index, ordinals, current digit, duplicate name, capacity, schema, truncated
file, immutability, no-overwrite) — all pass. `ruff check` is clean on the
three touched Python files, `python -m reuse lint` is compliant, and
`python tools/audit_repository.py` passes with 352 application-generated
fixtures.

The full portable suite ran 1 775 tests in 1 746 s with one failure and 40
skips. The failure,
`test_supervisor_driver.DriverTests.test_owner_termination_leaves_permanent_fence_and_read_only_restart`,
reproduces identically in a clean detached worktree at base
`00884e3f8d31`, so it predates this campaign and lies outside Address Book
scope. Website and browser checks do not apply: no site content, route or build
input changed. Full results are in the completion receipt.

## Publication

Nine native specimens are published under
`tests/fixtures/application-generated/addressbook/` as `m1`–`m9` with manifest
provenance, sizes, SHA-256 digests, parent source hashes and REUSE sidecars. They
contain only fictional names and phone numbers. No commercial binary, private
original, raw framebuffer, socket journal, or guest disk is published.
Private evidence (13 trial directories, per-trial journals, screenshots,
prepared/collected receipts) is retained outside Git with a private index.

**Visual exemplars:** verbatim framebuffer captures of the Add form, the delete
confirmation, and the Address menu exist in the private evidence set; they were
not republished because they were not curated into the site image manifest in
this campaign. The committed `.ADR` specimens are the primary evidence.

## Remaining experiments

1. Fill the DATA page (≈17 contacts) to observe page addition, then delete to
   observe whether freed pages or slots are reused.
2. A duplicate-full-name pair, to establish whether the application rejects or
   orders duplicates.
3. Lower-case and mixed-case names, then punctuation, to capture the DOS
   collation table's actual equivalence classes.
4. A tenth contact, to establish whether the current-record field widens or
   wraps.
5. `Fil2dbf` export of a multicontact book as an independent reading oracle.
6. The same matrix on a 3.03 installation, since its README documents different
   field widths.
