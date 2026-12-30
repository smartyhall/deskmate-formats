# Filer index reconstruction, lifecycle and Find semantics

Campaign `format-fr01e-filer-index-reconstruction`, 2026-12-15. Branch
`freebuff/format-fr01e-filer-index-reconstruction`, base commit `e70f6e7`
(the merge of PR #307, including DIALOG-INPUT-001 and FR-01D). This report
continues [FR-01D](filer-index-allocation-20261214.md) and
[DIALOG-INPUT-001](dialog-input-001-20261215.md) and does not repeat their
successful interaction qualification or FR-01D native growth series.

Matrix campaign `format-fr01e-filer-index-reconstruction`; readiness row
`filer.030500`.

## Answer in one paragraph

Explicit native Sort is not a single fixed re-chunking rule: the same 42
logical records sorted from ascending input saved the same `20/22` DATA and
index pages as FR-01D's incremental sorted profile (only directory order
differed), while sorting from descending input reproduced DIALOG-INPUT-001's
`21/21` fixture byte for byte. At 101 ascending records Sort stayed on one page
as `20/20/20/41`; at 102 it saved `20/20/20/20/22` across two index pages;
85 descending records stayed on one page as `22/21/21/21`. Repeated Sort
returned byte-identical input in both layouts; clearing Sort Order restored
physical order and sentinel routes but left a native stale directory tail the
strict reader refuses. Finite routes matched the terminal-field ten-byte prefix,
no shortened all-`PRE` route appeared, and equal keys reversed input ID order.
Lifecycle mutations on the explicit-sort save stayed local: add `R057` saved
`20/23` with ID 58; edit `R020`→`Z999` moved the tuple to `19/23` without
renumbering; a CARMAINT non-key edit left the index unchanged; deleting first
or middle rows wrote one `0x44` retired-row tombstone and saved `19/22`; deleting
the 22 tail records of the 102 save removed index page 8, shrank the file to
eight pages and saved `20/20/40`. Sorting again after add or page deletion was
byte-identical. Find on 21 mixed records reported counts of 3 (`ALPHA` equal),
18 (not equal), 6 (`R020` to `R025`), 5 (`>= R024`) and 4 (`DUPL`); these counts
are consistent with case-insensitive equality, complement inequality, inclusive
endpoints, collation-wide comparison, and duplicate matching, but selected-row
membership, endpoint inclusion and the comparison routine were inferred from
the count message boxes and candidate values, not row-enumerated. Sorted and
unsorted range copies both reported 6. CARMAINT date-range Find reported 2 of 6,
consistent with inclusive endpoint dates; numeric Mileage Find reported 3 of 6,
consistent with including stored `9`, leaving numeric versus lexical/scaled
comparison unresolved. Empty-value blank equality did not execute. Find alone
and followed by reopen left bytes unchanged; after Find reported 4 selected,
Ctrl+E added one record and Ctrl+Delete removed one current record. The shared
reader was extended and tested for chained index pages, the structurally
supported one-byte ID range 16–255 (highest independently observed native ID
180), and retired rows; no sorted-order writer expansion is claimed.

## Scope and reuse

The campaign reused the already-qualified FR-01D mouse-ready base, the
DIALOG-INPUT-001 visible session runner and keyboard-only Records → Sort and
Records → Find sequences, and the shared guarded `FC.EXE` DOS copy helper.
Every trial ran non-headless on its own clone under a lab reservation, checked
the resident mouse driver and INT 33h ticks before Filer, delivered its
candidate through the guarded copy, verified the extracted file digest, and
released its reservation. No interaction qualification was repeated.

Tool-generated candidates used the qualified FR-01C bounded writer only to
avoid repeating native growth: no candidate declared a sort ordinal. Native
Filer performed every Sort, edit, add, delete and Find operation; the committed
fixtures are the extracted `DESKMATE/QRECORD.FIL` bytes, unmodified.

## 1. Native index reconstruction

### 1.1 Pre-sort order changes the saved layout

The same 42 logical records with the same 41/1 pre-sort occupancy produced
different saved structures depending on pre-sort order:

| Trial | Input before Sort | Saved index pages | Groups | Routes (populated groups) | Index IDs |
| --- | --- | --- | --- | --- | --- |
| `sort-41` | ascending `F7Q9`, `R016`–`R055`; groups 41 | `[7]` | `41/0/0/0` | sentinel | `16..56` |
| `sort-42-asc` | ascending `F7Q9`, `R016`–`R056`; groups 41/1 | `[7]` | `20/22/0/0` | `R034`, sentinel | `16..57` |
| `sort-42-desc` | descending `F7Q9`, `R056`–`R016`; groups 41/1 | `[7]` | `21/21/0/0` | `R035`, sentinel | `16, 57, 56, … 17` |
| `sort-22` | ascending `F7Q9`, `R016`–`R036`; one group | `[7]` | `22/0/0/0` | sentinel | `16..37` |

`sort-42-desc` reproduced the published DIALOG-INPUT-001 keyboard Sort fixture
byte for byte (SHA-256 `47d25e6c…e543e`). An additional zigzag input control
(`sort-42-zigzag`, keys R016, R056, R017, R055, …) also saved `20/22` with
route `R034` and ascending key order; each key retained its original ID
(`R016`=17, `R017`=19, …, then high keys in reverse even IDs) rather than
renumbering. `sort-42-asc` is **structurally**
identical to the FR-01D incremental sorted-42 save
(`qrecord-sorted-42-20261214.fil`): DATA page 6 and index page 7 are byte for
byte equal, with the same `20/22` occupancy, `R034` route, keys and IDs. It is
not a whole-file byte match because its directory page lists `LAYOUTS` before
`DATA`, while the FR-01D save lists `DATA` before `LAYOUTS`.

The earlier DIALOG-INPUT-001 result (`21/21` at 42 records) therefore does not
show a universal "explicit Sort uses 21-tuple groups" rule. Explicit Sort on
the already-ascending input produced the FR-01D incremental `20/22` state;
explicit Sort on descending input produced `21/21`. The saved outcome depends
on the pre-sort row/key order as well as on the logical records. The internal
routine branch is not traced; the measured assertion is the saved structure.

### 1.2 Boundaries at 101–102 and the descending 85 control

| Trial | Total | Saved index pages | Groups | Notes |
| --- | ---: | --- | --- | --- |
| `sort-101` | 101 | `[7]` | `20/20/20/41` | one page; last populated group sentinel |
| `sort-102` | 102 | `[7, 8]` | `20/20/20/20/22` | second index page appended; link `7 → 8`; page 7 groups are non-full with zero tails |
| `sort-85-desc` | 85 | `[7]` | `22/21/21/21` | descending input stays on **one** page; not a 21-fill universal rule |

At 101 ascending records, explicit Sort left the full 41-tuple last group on
page 7. The 102nd record created group 4 with 22 tuples and a second index
page at the end of the file. This matches the FR-01D page threshold under the
ascending layout. The page-7 groups each hold 20 tuples and have zero tails
before the next group; the strict shared reader required a small relaxation to
accept non-full earlier pages while still rejecting nonzero subdivision tails
and entries after a gap. The descending 85 control shows that the page
threshold is layout-dependent: explicit Sort saved 85 descending-input records
as four groups on one page.

### 1.3 Repeated Sort, clearing and sort ordinals

- `sort-idempotent-42`: applying Sort with the same key to the `21/21` save
  returned the exact input bytes (`equal_to_candidate = true`, SHA-256
  `47d25e6c…e543e`).
- `sort-idempotent-asc-42`: applying Sort again to the `20/22` save returned
  the exact input bytes (`equal_to_candidate = true`, SHA-256
  `e15bb51a…7072`).

Repeated Sort is byte-for-byte idempotent for both measured layouts.

`sort-clear-order-42` cleared the Sort Order and confirmed with no key. The
saved DATA descriptor has no sort ordinals (`[]`), the index returns to
physical order `F7Q9`, `R056`…`R016` in groups `41/1`, and every route is
sentinel. The native save leaves a stale nonzero directory tail after the
shortened descriptor, so the strict shared directory reader refuses it as
`unsupported_layout` at `0x046A` (the same native shorter-descriptor class
already documented for CARMAINT). The bytes are preserved as a fixture and the
structural reading is from the tolerant campaign reader.

### 1.4 Routing keys, shared prefixes and equal keys

- `sort-prefix-all` (all 42 keys `PRE00`–`PRE41` share the prefix `PRE`):
  saved `20/22`; group 0 (`PRE00`–`PRE19`) route is the full ten-byte terminal
  prefix `PRE19` + `01` + zero padding. No reduced shared-prefix route was
  observed for these five-byte keys. Group 1 is sentinel.
- `sort-duplicates-all` (42 identical `DUPL` keys): saved `21/21`; group 0
  route is `DUPL` + `01` + padding; IDs are `57..16`, reversing the ascending
  input order. Explicit Sort is not stable for equal keys in this measured
  case.
- `sort-mixed` (21 mixed keys): one group of 21 with sentinel routes. The
  saved key order is `aardvark, Alpha, ALPHA, alpha, beta, BETA, Beta,
  DUPL×4, R019…R026, ZOO, zz`; equal-collation case variants and `DUPL` are in
  reverse input-ID order. This is a DOS collation observation for this key set,
  not a claim about non-ASCII weights.
- In every explicit-sort save, every populated group except the last populated
  group has a finite route equal to the ten-byte native prefix of its terminal
  tuple key; the last populated group is sentinel. The 101/102/85-desc saves
  confirm the same rule across pages.

## 2. Record lifecycle under a native sort order

All mutations below used native Filer keyboard commands on a saved explicit-sort
specimen (except the CARMAINT non-key edit, which used the saved six-row
`build-carmaint-values` file). Saved structures are observed; internal rewrite
steps are not traced.

- **Add (`life-add-42`).** Adding `R057` to the explicit ascending 42-record
  save produced 43 records, physical rows still in ID order `16..58`, and index
  groups `20/23` with routes `R034` and sentinel. The new ID 58 was appended to
  group 1; group 0 stayed at 20 tuples and no split or rebalance happened at 23.
  The strict reader accepted the result.
- **Sort again after add (`life-add-42-resort`).** Explicit Sort with the same
  key returned bytes identical to the post-add save (`equal_to_candidate =
  true`, SHA-256 `bb3434a3…343e`).
- **Edit a sort key (`life-edit-key-42`).** Starting from the ascending 42 save,
  index position 6 (`R020`, ID 21) was edited to `Z999`. The physical row stayed
  at row offset index 5 (the sixth row), ID 21 was not renumbered, and the DATA
  row changed in place. The index tuple moved from group 0 to the end of group
  1: groups became `19/23`, routes stayed `R034` and sentinel, and the index ID
  order became `16..20, 22..57, 21`. No rebalance or split occurred after the
  key moved across the group boundary.
- **Edit a non-key value (`life-edit-nonkey-carmaint`).** The six-row CARMAINT
  save declares sort ordinals `[3, 1]` (`Car`, `Date`). Changing `CASEA` row
  ID 19's `Serviced by` value from `SVC1` to `NEW1` changed the DATA row in
  place; sort ordinals `[3, 1]`, group `6`, routes, index key/ID order and all
  other fields stayed unchanged.

- **Delete the first record (`life-del-first-42`).** Deleting index position 1
  (`F7Q9`, ID 16) reduced the count to 41 and group occupancy to `19/22`, kept
  route `R034` and sentinel, left IDs `17..57` without renumbering, and wrote a
  native `0x44` retired-row tombstone at the original row offset while keeping
  its bytes. The `next_id` token stayed at 58. The strict shared Filer reader
  accepted the save with one retired row; the older FR-01D tolerant helper
  refused the `0x44` marker, so FR-01E added a shared-reader fallback for
  summaries.
- **Delete a middle record (`life-del-middle-42`).** Deleting index position 6
  (`R020`, ID 21) likewise saved 41 records, `19/22` groups, routes `R034` and
  sentinel, IDs `16..20, 22..57`, and a single `0x44` retired row for ID 21 at
  its original row offset. No compaction or identifier renumbering occurred.

- **Delete a full group and second index page (`life-del-page-102`).** Starting
  from the explicit-sort 102-record save (groups `20/20/20/20/22` on index pages
  `7 → 8`), deleting the last 22 index records removed IDs 96–117. The saved
  file shrank from 9,216 to 8,192 bytes: index page 8 was removed from the
  chain and the next-ID token became 96. The 80 remaining records saved on one
  index page as groups `20/20/40/0` with routes `R034`, `R054`, sentinel,
  sentinel; no `0x44` retired rows remained because the deleted rows were the
  tail of the row stream. The shared reader accepted the result.

- **Sort again after group/page elimination (`life-del-page-102-resort`).**
  Explicit Sort with the same key returned bytes identical to the post-delete
  save (`equal_to_candidate = true`, SHA-256 `2c25d0ad…9a59`): 80 records,
  one index page, groups `20/20/40/0`, routes `R034`, `R054`, sentinel. Sort
  did not redistribute the 40-tuple last group.

Across the lifecycle trials, the observed saved behavior is local index-tuple
movement/removal and native row tombstones for deleted non-tail rows, with
no automatic rebalance of `Z999` at 23 tuples or of the 40-tuple group on
re-sort. Internal buffer rewrites are not traced; these are saved-structure
observations.

## 3. Selection semantics and count observations

All Find trials used the qualified keyboard-only Records → Find sequence on the
mixed 21-record QRECORD database (unless noted CARMAINT). The native count message
box and the saved file digest are observed directly. The harness did not
enumerate which rows were selected. Candidate-key listings below are inferred
consistency checks from the observed count and the known candidate values; they
do not establish exact membership, endpoint inclusion, collation behavior, or the
internal comparison routine. The 21 mixed keys are `R023, alpha, DUPL, ZOO, ALPHA,
R020, zz, Beta, DUPL, R025, aardvark, R022, BETA, R026, Alpha, DUPL, R019, beta,
R021, DUPL, R024`.

| Trial | Candidate / field | Predicate | Observed native count | Inferred reading (membership not enumerated) |
| --- | --- | --- | ---: | --- |
| `find-case-equal` | unsorted mixed, `FTXT_A` | Equal `ALPHA` | 3 of 21 | count 3 only; consistent with case-insensitive equality for `Alpha`, `ALPHA`, and `alpha` |
| `find-not-equal` | unsorted mixed, `FTXT_A` | Not equal `ALPHA` | 18 of 21 | count 18 only; consistent with the complement of the case-insensitive equality count |
| `find-range` | unsorted mixed, `FTXT_A` | From `R020` to `R025` | 6 of 21 | count 6 only; consistent with inclusive endpoints and the six present values `R020`–`R025` |
| `find-ge` | unsorted mixed, `FTXT_A` | Greater or equal `R024` | 5 of 21 | count 5 only; consistent with collation-wide text comparison covering `R024`, `R025`, `R026`, `ZOO`, and `zz`; comparison routine not directly observed |
| `find-duplicates` | unsorted mixed, `FTXT_A` | Equal `DUPL` | 4 of 21 | count 4 only; consistent with all four duplicate keys; saved bytes unchanged |
| `find-sorted-range` | sorted mixed, `FTXT_A` | From `R020` to `R025` | 6 of 21 | count 6 only, same as the unsorted copy; byte-identical saved bytes; selected rows not enumerated |

Empty-value equality (`Comments` Equal with an empty Value) remained in the Find
dialog and produced no Count message in `find-carmaint-blank-comments`; the saved
file was byte-identical to the candidate. Blank-value equality is therefore not
established by an empty Value, while nonblank predicates do execute.

| Trial | Candidate / field | Predicate | Observed native count | Inferred reading (membership not enumerated) |
| --- | --- | --- | ---: | --- |
| `find-carmaint-numeric-ge` | CARMAINT six-row, `Mileage` | Greater or equal `10` | 3 of 6 | count 3 only; consistent with including stored `9`; typed `10` rendered under a numeric-looking mask (`1.0` glyphs), and lexical ordering of stored strings `9`, `10`, `100` (or a scaled threshold of 1.0) versus numeric >= 10 in stored units remains unresolved |
| `find-carmaint-date-range` | CARMAINT six-row, `Date` | From `01022026` to `11052026` | 2 of 6 | count 2 only; date mask displayed `01/02/2026` and `11/05/2026`; consistent with both endpoint dates `CASEA` and `CASEB` included and blank and `12/31/2026` values excluded |

Find executed on both unsorted and explicitly sorted copies of the mixed database
gave the same observed range count of 6; the selected rows were not enumerated,
so equal membership is not established. No multi-predicate combination control
was found in this Find dialog; each trial tested one predicate. The numeric-field
result does not establish numeric comparison: the value control's masked
rendering and the stored character strings leave lexical comparison versus
scaled display value unresolved.

`find-reopen` executed `FTXT_A` equal `DUPL` (observed count 4 of 21), then
reopened Records → Find. The Fields and Operators controls reset to no field and
`None`, the Value boxes were blank, and the predicate line still showed the
last predicate (`FTXT_A is equal to`); the saved bytes were identical to the
candidate. Find state is transient in this measured path.

After Find equal `DUPL` reported 4 of 21:

- `find-then-add` pressed Ctrl+E and typed `ZZZZ`. The saved file held 22
  records in one unsorted group; the new ID 37 was appended at the physical and
  index end after `R024`, showing that the add was not filtered by Find;
  selected-row membership before the add was not enumerated.
- `find-then-delete` pressed Ctrl+Delete and confirmed. Only the current record
  (ID 18, one of the four `DUPL` records) was removed; the save held 20 records
  with one `0x44` retired row, not 17 records. Find selection was not a bulk
  delete set in this path.

Find itself therefore changes transient selection/display state and can be
followed by normal mutations, but did not persist a filter across add or delete
in these measured actions.

## 4. Reader and writer implications

### 4.1 Bounded reader extension

The shared `database.py` reader gained optional `allow_chained_indexes` and
`id_limit` parameters on `parse_bytes`/`parse_file`, following the existing
Help profile. The bounded Filer profile in `filer.py` now opts into:

- chained index pages (`allow_chained_indexes=True`);
- the structurally supported one-byte live ID range 16–255 (`id_limit=0x100`,
  matching the one-byte row framing and the writer's 16–255 ID range);
- `Table.index_pages`, exposing the complete index page chain;
- the same configured ID bound for retained `0x44` retired rows within their
  measured one-byte range 16–255, so retired rows are not restricted to the
  default below-128 bound (extended retired-ID framing above 255 is unresolved
  and not supported).

The ID bound describes the one-byte structure, not the highest native identifier
observed. The highest independently observed native identifier is 180 in the
FR-01C 165-record page-growth saves; FR-01E's 102-record explicit-sort save
reaches 117. No native save observed here uses identifiers 181–255, and the
writer's existing profile and restrictions are unchanged.

The index validator now permits zero tails in non-full groups on earlier index
pages, because native `sort-102` saves that shape; it still rejects nonzero
subdivision tails, nonempty groups after a gap, duplicate IDs/targets and
count mismatches.

The extension was verified directly on committed native saves:
`qrecord-native-page-164-20261214.fil` (164 records, IDs 16–179, index page 7,
DATA pages 6 and 8), `qrecord-native-page-165-20261214.fil` and
`qrecord-native-page-165-w6-20261214.fil` (165 records, IDs 16–180, index pages
7→9, groups 41/41/41/41/1), and FR-01E explicit-sort saves 101 (one page) and
102 (two pages). The Preservation Workbench now prepares the page-growth
specimens and the explicit 102-record save through the same bounded Filer
profile; `test_filer_index_boundaries.py` and `test_preservation.py` were
updated from "strict reader refuses" to the accepted measurements. The bounded
reader tests also cover a synthetic retired-row ID 200 accepted only by the
opt-in Filer bound and a corrupted zero tail in the 102-record save that must be
rejected by the subdivision-tail guard.

The strict directory reader still refuses the native shorter/stale descriptor
tail produced by clearing Sort Order and by FR-01's CARMAINT sort. That is a
separate, recorded profile boundary.

### 4.2 Writer

No new writer capability is claimed. The opt-in FR-01C/FR-01B writer remains
pinned to the unsorted single-`K`-column QRECORD profile and still refuses a
declared sort ordinal, sorted routes, a position in an earlier group and other
unmeasured shapes (`unsupported_layout`). FR-01E did not natively verify a
sorted-index writer rewrite; it used the writer only for unsorted input
candidates, as already qualified. The writer's own bounded reader/cross-check
is unchanged; the shared reader now independently reads the same multi-page
and wider-ID native saves.

## 5. Evidence and accounting

The sanitized record is `docs/evidence/fr01e-index-reconstruction-20261215.json`
(35 completed trial entries with hashes, structures, counts, timings and Find
readings). The campaign completed 35 measured visible trials totaling 5,566,660
ms of recorded emulated guest time. Two launched attempts failed without a
measured guest time: the timed-out first `sort-41-desc` launch (guest shutdown
and reservation release verified; guest time unknown, not zero) and the first
`life-edit-key-42` attempt (harness nested action-list bug; guest shutdown and
reservation released; guest time unknown, not zero). The subsequent rerun of
`life-edit-key-42` succeeded and is in the 35 entries. An initial port-8806
conflict failed before launch and is not counted as a launch. Recorded launches
are therefore 37 (35 completed plus 2 failed); no FR-01E reservation remains
held, and the older uncertain reservation from DIALOG-INPUT-001 was left
untouched.

The cited earlier records distinguish outcomes: DIALOG-INPUT-001 counts 9 cited
native sessions (6 successful verification/observation sessions and 3 retained
failed attempts; 531,984 ms recorded guest time) and excludes earlier
exploratory probes; FR-01D counts 33 recorded launches/releases (30 measured
sessions plus 1 readiness preflight, with 31 timed sessions and 2 failed attempts
whose guest time is unknown, not zero; 2,993,783 ms recorded guest time) and
excludes earlier overwritten launches outside its recorded 33. Summing only the
launches represented in those cited records gives DIALOG-INPUT-001 + FR-01D = 42
recorded launches in cited records and 3,525,767 ms; adding FR-01E's 37 recorded
launches (35 successful/measured sessions plus 2 failed attempts) gives 79
recorded launches in the three cited records and 9,092,427 ms of timed guest
execution. These are not comprehensive totals of all launches across the
campaigns, and failed attempts whose guest time is unknown are excluded from the
millisecond sums.

## 6. Limitations and remaining questions

- One host, one 86Box automation build, one Filer 3.05 installation and one
  reused mouse-ready base; this is not independent reproduction by another
  party.
- The explicit-Sort layout difference is observed on saved bytes. Why
  ascending/descending pre-sort order produces `20/22` versus `21/21`, and the
  exact internal branch or in-place rebalancing algorithm, remains inferred
  rather than traced in executable code.
- Routing was measured for five-byte `PRE` keys and duplicate keys; the mixed
  key set includes different lengths (`aardvark` has eight characters). A shared
  prefix longer than the ten-byte routing-prefix construction (for example a
  field longer than nine bytes with all keys sharing its first nine bytes)
  remains a separate boundary.
- Find is a single-predicate dialog in this profile; no Boolean AND/OR
  combination control was observed. Selected-row membership, endpoint
  inclusion, collation behavior and comparison routines are inferred from count
  message boxes and candidate values; the harness did not enumerate selected
  rows.
- Empty-value equality for a blank field did not execute, and the masked
  CARMAINT Mileage Value control rendered typed `10` as `1.0` glyphs while the
  count of 3 included stored `9`; lexical versus scaled numeric comparison is
  unresolved.
- Numeric and date comparisons were measured only with the CARMAINT example
  fields and the small values recorded in section 3; the `N` field's
  numeric-only validation remains unqualified.
- The shared strict directory reader still refuses the native stale tail after
  Sort Order is cleared.
- The Filer reader's opt-in bound covers the structurally supported one-byte live
  ID range 16–255; the highest independently observed native identifier is 180,
  and native identifiers 181–255 remain unobserved.
- The interrupted first launch attempt of `sort-41-desc` ended after launch
  with guest time unknown, not zero; it was shut down and released. The
  initial port-8806 contention failed before launch and is not counted as a
  launch.
- PRINT/report enablement (#54) remains out of scope.

## 7. Publication

The campaign published 15 native saves under
`tests/fixtures/application-generated/filer/` with `qrecord-explicit-sort-*` or
`qrecord-sorted-*` names and manifest provenance:

- reconstruction: `qrecord-explicit-sort-42-asc-20261215.fil`,
  `qrecord-explicit-sort-101-20261215.fil`,
  `qrecord-explicit-sort-102-20261215.fil`,
  `qrecord-explicit-sort-85-desc-20261215.fil`,
  `qrecord-explicit-sort-prefix-42-20261215.fil`,
  `qrecord-explicit-sort-duplicates-42-20261215.fil`,
  `qrecord-explicit-sort-mixed-21-20261215.fil`,
  `qrecord-explicit-sort-clear-42-20261215.fil`;
- lifecycle: `qrecord-sorted-add-43-20261215.fil`,
  `qrecord-sorted-re-sort-after-add-43-20261215.fil`,
  `qrecord-sorted-edit-key-42-20261215.fil`,
  `qrecord-sorted-delete-first-41-20261215.fil`,
  `qrecord-sorted-delete-middle-41-20261215.fil`,
  `qrecord-sorted-delete-page-80-20261215.fil`,
  `qrecord-sorted-re-sort-after-page-delete-80-20261215.fil`.

All carry manifest entries in
`tests/fixtures/application-generated/manifest.json`, REUSE sidecars and
`test_filer_index_reconstruction.py` digest/structure checks. Six representative
captures are published under
`website/src/assets/reference/format-fr01e/` and registered in
`website/reference-images.json`:

- `ui.filer.fr01e-carmaint-nonkey-edit.png` (CARMAINT form during the non-key
  `Serviced by` edit);
- `ui.filer.fr01e-find-case-equal.png` (3 of 21);
- `ui.filer.fr01e-find-range.png` (6 of 21);
- `ui.filer.fr01e-find-ge.png` (5 of 21);
- `ui.filer.fr01e-find-carmaint-numeric.png` (3 of 6);
- `ui.filer.fr01e-find-carmaint-date.png` (2 of 6).

The sanitized evidence record is
`docs/evidence/fr01e-index-reconstruction-20261215.json`; the reproducible
harness and helpers are in `experiments/fr01e-filer-index-reconstruction/`.
Raw captures, machine images, tokens and receipts remain in private evidence
outside Git.

![CARMAINT non-key edit](../../website/src/assets/reference/format-fr01e/ui.filer.fr01e-carmaint-nonkey-edit.png)

![Find case-insensitive equality count](../../website/src/assets/reference/format-fr01e/ui.filer.fr01e-find-case-equal.png)

![Find range count](../../website/src/assets/reference/format-fr01e/ui.filer.fr01e-find-range.png)

![Find greater-or-equal count](../../website/src/assets/reference/format-fr01e/ui.filer.fr01e-find-ge.png)

![CARMAINT numeric Find count](../../website/src/assets/reference/format-fr01e/ui.filer.fr01e-find-carmaint-numeric.png)

![CARMAINT date range Find count](../../website/src/assets/reference/format-fr01e/ui.filer.fr01e-find-carmaint-date.png)
