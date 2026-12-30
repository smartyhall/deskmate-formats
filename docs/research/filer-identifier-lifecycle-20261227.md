# Filer record identifier lifecycle, next-ID token and index maintenance — FR-01G (2026-12-27)

Campaign `format-fr01g-filer-identifier-lifecycle`, 2026-12-27. Branch
`freebuff/filer-record-identifier-lifecycle-research`, base commit
`5a6a7524456c38d6d36531ca8c9cfa3bd018b494`. Matrix campaign
`format-fr01g-filer-identifier-lifecycle`; readiness row `filer.030500`. Sanitized
evidence: [fr01g-identifier-lifecycle-20261227.json](../evidence/fr01g-identifier-lifecycle-20261227.json).
Harness: `experiments/fr01g-filer-identifier-lifecycle/`.

This report continues [FR-01F](filer-selected-comparisons-20261217.md) and the
earlier Filer lifecycle, index allocation and reconstruction reports. Labels:
**[native]** measured in a visible original Filer 3.05 session; **[static]**
existing executable or resource observation, not a fresh decompilation;
**[inference]** conclusion from measured data; **[implementation]** repository
code change; **[altered]** synthetic or altered candidate input.

## 1. Method and laboratory conditions

The qualified FR-01F mouse-ready baseline `fr01f-mouse-ready-20261217` was
verified against its registered identity (image SHA-256
`53ff39c492b8929c2b1b163704190a27533bf0c4a5d20f74dff7af7b33b43eb2`, config
SHA-256 `39f83906156d7aabc1cbabfaf0769788dbbc3da5fa069edfd2ee798898b35d47`) and
copied to the disposable working base `fr01g-mouse-base` with its manifest removed
for mutable use. Every trial used the FR-01F visible session runner, session
preflight, guarded `FC.EXE` DOS copy, and keyboard-only Filer routes: `Ctrl+E`
Add, `Ctrl+First/Next/Prev/Last`, `Ctrl+Delete` + Enter, `F4` Records Sort and
Find, and `F4` Records Count. No headless session or host input injection was
used.

The laboratory global concurrency limit of 3 was shared with two uncertain
reservations (including the abandoned DIALOG-INPUT-001 reservation
`res-73065ac7db79`, left untouched) and another campaign running one emulator.
Trials were submitted sequentially on loopback port 8901 and launched when a slot
freed. Prelaunch capacity refusals created no reservation, no receipt and are not
counted as launches; only unreferenced attempt clones were removed.

One middle-deletion attempt (`del-middle-add`) was **discarded from semantic
evidence**. It navigated 119 steps at 120 ms per step; the key queue outran the
Filer screen, so the target and following Add were processed while navigation was
still pending. Its extracted save showed a partly edited row and an anomalous
index tuple, and its receipt, save and captures are preserved privately under
`native/invalid-trials/` and `native/invalid-saved/`. The clean middle-deletion
trial uses slower pacing (20 steps at 450 ms) and is reported separately below.

## 2. Identifier exhaustion and native row framing

### 2.1 The 241st native record is accepted [native]

Opening `qrecord-native-id255-240-20261217.fil` (240 live records, IDs 16–255,
DATA next-ID token `00272`) and adding `X01` through `Ctrl+E` succeeded with no
refusal, capacity message or wraparound. The saved file has 241 live records:

- DATA tokens: `T DATA 6 01 00241 000 00273 7` (count 241, token5 `000`,
  next-ID `00273`).
- Identifiers: 16–255 contiguous, then **272** (`0x0110`).
- Last physical row at offset `0x237e` (9086), bytes `81 10 58 30 31 01 02`:
  the two-byte big-endian header `0x8110` = live marker `0x8000` | ID `272`,
  followed by `X01` and terminator.
- Last index tuple: page 8, ID 272 little-endian `10 01`; index pages `[7, 9]`,
  DATA pages `[6, 8]`, groups `41/41/41/41/41/36/0/0`.
- The bounded writer with the new allocator reproduces this native save **byte
  for byte** (SHA-256
  `82781c6b528338b39c625d23f0bc6769a4bf1eee7d638360c44f560172bde606`).

### 2.2 The token 272 transition is an identifier-block rule [inference]

A writer-built 239-record candidate (keys `F7Q9`, `R016`–`R253`, IDs 16–254,
token `00255`) was opened natively; `Ctrl+E` added `X01`. The saved file has 240
live records with IDs 16–255 contiguous and DATA tokens
`00240 / 000 / 00272` (SHA-256
`465ce9e046c18b227890109a901499dbe321c9fdc480f7f8fb5bb4ae8a0631cf`). This
shows the jump from a cursor of 246/255 to 272 is determined by reaching the
240th live slot, not by a count of operations or history.

The measured allocation sequence is:

    record_id(n) = 0x100 * (n // 0xF0) + 0x10 + (n % 0xF0),  n = zero-based live ordinal

IDs 16–255 occupy the first 240 slots; the next 240 slots use 272–511
(second 256-ID block, low sixteen IDs skipped); the next uses 528–767. Native
Filer opened a writer-built 480-record candidate (IDs 16–255 and 272–511, token
`00528`), added `W01` with `Ctrl+E`, and saved 481 live records with the new
identifier **528**, header `82 10`, tokens
`T DATA 6 01 00481 000 00529 7`, pages DATA `[6, 8, 10, 12]` / index
`[7, 9, 11]`, and groups `41 × 11, 30`. The native save equals the writer's
481-record output byte for byte (SHA-256
`1954ce8bee1f3015e1db427e653cae756dcd8519445d8b7ab2e38c88420f69fe`). This
establishes the second block boundary natively; no refusal or capacity limit was
observed at 241 or 481 records. A cold reopen of that 481-record save and F4
Records Count reported "481 records are selected out of the 481 in the file."
(`writer-total481-count`); closing and saving reproduced the input bytes exactly
(SHA-256 `1954ce8b…f69fe`), with no identifier, token or index rewrite.

The live row header is two big-endian bytes carrying the live marker `0x8000`
and a 15-bit identifier, and the index tuple carries a two-byte little-endian
identifier. The measured retired-row header is different: one marker byte
`0x44` followed by one identifier byte. These levels are distinct:

| Level | Scope |
| --- | --- |
| Structurally representable live identifiers | IDs 16–32767: 32,752 values in the 15-bit live row header and the 16-bit index tuple. The opt-in Filer reader accepts this live range (`id_limit=0x8000`), but no native trial observed a live ID above 528. |
| Natively observed live identifiers | IDs 16–255, 272–511 and 528 in the 240-, 241-, and 481-record saves; the highest natively observed identifier is 528. No native trial observed an ID above 528. |
| Measured allocator behavior | `record_id_for_ordinal(n) = 0x100 * (n // 0xF0) + 0x10 + (n % 0xF0)`, observed natively at block starts 16, 272 and 528 (240, 241 and 481 live records). The 128 covered blocks provide 30,720 live slots: `record_id_for_ordinal(30719)` is `0x7fff`, and ordinal 30,720 would be `0x8010` and is refused. Values beyond the native trials are computed from the measured rule, not natively qualified. |
| Supported retired-row identifiers | Only the measured `0x44` header with one ID byte: IDs 16–255, observed natively for retired IDs 16, 17, 36 and 255. The Filer reader accepts this range with `allow_retired=True`; `id_limit` does not widen it beyond 255. The opt-in writer writes no retired rows and refuses sources that contain them. |
| Unresolved extended tombstone framing | How native Filer marks a retired row whose identifier is above 255 (for example after deleting a 272+ record) is unresolved. No extended retired-row encoding is established; candidates whose first byte is not `0x44`, or whose `0x44` ID byte is below 16, are rejected. FR-01G did not delete a record with an extended identifier. |
| Practical application capacity | 481 live records in one save after cold reopen, Count, and byte-identical re-save. No table or page exhaustion or refusal was observed, so Filer's practical capacity is not established. The 15-bit live identifier representation does not demonstrate support for 32,752 live records. |
| Reader versus writer capability | The opt-in Filer reader accepts structurally framed 15-bit live IDs 16–32767 and the measured `0x44` retired IDs 16–255; the shared default database profile keeps its strict bound. The opt-in writer validates and emits only the measured live allocator sequence (30,720 slots, last ID `0x7fff`), refuses identifiers above `0x7fff` as `unsupported_record_id`, refuses source rows outside the allocator sequence or with retired rows, and remains restricted to unsorted single-`K` QRECORD. Byte-identical native reproductions cover the 241st and 481st records; they do not qualify the whole structural range. |

## 3. DATA next-ID token semantics

For the measured 240/241/480/481 profile, the DATA descriptor carries three
numeric tokens after its fixed fields: live count, retired-row count, and next
identifier cursor.

| Trial | Live | Retired | Token5 | Next-ID | Allocation |
| --- | ---: | ---: | ---: | ---: | --- |
| FR-01F 240 IDs 16–255 | 240 | 0 | 000 | 00272 | next = 272 |
| add241 (+X01) | 241 | 0 | 000 | 00273 | allocated 272 |
| total239-add1 (+X01) | 240 | 0 | 000 | 00272 | allocated 255 |
| del-first | 239 | 1 | 001 | 00272 | none |
| del-id255 | 239 | 1 | 001 | 00272 | none |
| del-first-two | 238 | 2 | 002 | 00272 | none |
| del-first-add (+NEWX) | 240 | 1 | 001 | 00273 | allocated 272 |
| del-id255-add (+NEWX) | 240 | 1 | 001 | 00273 | allocated 272 |
| writer-total480-add1 (+W01) | 481 | 0 | 000 | 00529 | allocated 528 |
| carmaint-add-dups (3 rows) | 16 | 0 | 000 | 00032 | allocated 29,30,31 |

The token is **not** a live count, highest live ID, highest retired ID, physical
offset or maintenance-counter value. It is the next fresh identifier to assign
(**[inference]**): deletions do not decrement it, additions allocate from it and
advance it to the next block-allocated ordinal, and the two deleted ID ranges
(16 and 255) were not reused. Token5 is the number of retained `0x44` retired
rows on this profile (confirmed by one, two and zero tombstones). The earlier
`00246 -> 00272` transition is explained by the ten FR-01F additions reaching
live ordinal 240: cursor 246 for ordinal 230 advanced through 246–255 and then
skipped to the next block start 272.

**[static]** Existing selector analysis records FILER.PDM 3.05
(SHA-256 `5c62bfcf9676153003753046b223467136659a23ad0883ba56fb312e55b96005`)
carrying immediate selector forms 18 (`DELETE_ROW`) at file offset `0x1365` and
17 (`GET_RECORD`) at `0x139a`, and no immediate form of selector 23
(`PACK_TABLE`) ([archival implementation findings](../research/archival-implementation-findings-007.json)).
No consumer of those immediates was traced in this campaign. That existing static
observation is consistent with tombstone deletion and no pack/renumber path in
the measured native saves; it is not presented as a routine trace of the
allocator.

## 4. Deletion, retired rows and additions after deletion

Deleting the first record (`F7Q9`, ID 16), the last record (`N10`, ID 255), or
two successive first records (IDs 16, 17) in separate native sessions always
wrote a measured `0x44` one-byte-ID retired-row header at the original row
offset and preserved the row's fields and terminator. Live IDs were never renumbered or
compacted. Only the affected index tuple was removed; the group occupancy
shrank by one per deletion (first: group 0 `41 -> 40`; last: final group
`35 -> 34`; two first: `41 -> 39`). The index remained sorted by physical
fall-through order in these unsorted QRECORD saves, and the removed IDs no
longer appeared in the index. Every measured retired row uses the one-byte
`0x44` header and retired IDs in 16–255; deleting a row with an extended
identifier was not trialled, so extended tombstone framing remains unresolved
(Section 2.2).

The clean middle-deletion trial (`del-middle-add-2`) navigated 20 `Ctrl+Next`
steps from `Ctrl+First` to `R035` (ID 36, physical offset 6304 / `0x18a0`),
deleted it, and added `NEWM` in the same session. The save has 240 live records
(IDs 16–35, 37–255 and 272), one retired row `44 24` at offset 6304 retaining
`R035`, DATA tokens `00240 / 001 / 00273`, groups `40/41/41/41/41/36/0/0`, and
`NEWM` with header `81 10` at offset 9086 (`0x237e`). The middle hole was not
reused and no later ID was renumbered; this matches the first- and last-record
deletions.

Adding after an early deletion (`del-first-add`) or a late deletion
(`del-id255-add`) appended a new physical row after the previous row end at
offset `0x237e` with fresh ID 272 and header `81 10`; neither retired ID 16 nor
255 was reused, token5 stayed `001`, and the next-ID cursor advanced `272 -> 273`.
The retired row remained at its original offset. Reopening the `del-first` save
and applying explicit Sort (`sort-after-del-first`) preserved the retired ID 16
tombstone, token5 `001` and next-ID `00272`; live IDs 17–255 were not renumbered
and the sorted index began at `N01` (ID 246). Thus explicit Sort did **not**
reuse or remove a retired row on this profile. An addition performed after a
save/reopen or after Sort was not run separately: the two post-deletion
additions above were in the same session as their deletions, and the Sort trial
contained no addition. Clearing Sort Order and other maintenance operations were
not exercised on a retired-row save in FR-01G.

## 5. Sorted index maintenance

### 5.1 Duplicate composite keys on the multi-key CARMAINT save [native]

`carmaint-fr01f-comparison-13-20261217.fil` (13 rows, DATA sort ordinals `[3, 1]`
— Car then Date — one index page, one group) was opened natively. Three rows
were added through `Ctrl+E` in one session (physical append IDs 29, 30, 31):

| ID | Car | Date | Serviced by | Comments |
| ---: | --- | --- | --- | --- |
| 29 | R01 | 01032026 | alpha | DUPONE |
| 30 | R01 | 01042026 | ALPHA | DUPTWO |
| 31 | R01 | 01032026 | beta | DUPTHREE |

The saved file has 16 records, DATA tokens `T DATA 8 07 00016 000 00032 9 3 1`
(live count 16, retired 0, next-ID 32, sort ordinals `[3, 1]` unchanged), DATA
page `[8]`, index page `[9]`, group occupancy `[16, 0, 0, 0]`, and all routing
keys at the sentinel. The index order is:

`17 ALFA2, 18 MIKE7Q9, 19 (R01,01012026), 31 (R01,01032026), 29
(R01,01032026), 30 (R01,01042026), 20 (R02,01022026), …, 28 (R10,01012028),
16 ZULU7Q9`.

This confirms multi-field sort order on a second CARMAINT save: primary Car
ascending, secondary Date ascending; distinct secondary Dates inside the
duplicate primary Car R01 group stay ordered by Date; and the two rows with the
**same complete composite key** `(R01, 01032026)` appear adjacent with the
**higher record ID first** (31 before 29), reversing their insertion order.
Physical row order remained append order 29, 30, 31 at offsets 8610, 8648 and
8686, distinct from index order. The 16 tuples stayed in the single group and
no index page was added.

### 5.2 Explicit Sort on the 240-record full-ID save [native]

`qrecord-native-id255-240-20261217.fil` (240 records, IDs 16–255, next-ID
`00272`, unsorted groups `41/41/41/41/41/35`) was sorted natively on `FTXT_A`
through Records Sort (clear Sort Order, add field 1, OK). The saved file has
240 records still with IDs 16–255 and next-ID `00272`, DATA tokens
`T DATA 6 01 00240 000 00272 7 1` (sort ordinal `[1]`), DATA pages `[6, 8]`,
and **three index pages `[7, 9, 10]`** (file 11,264 bytes). Twelve group slots
are `[30, 20, 20, 20, 20, 20, 20, 20, 20, 20, 30, 0]`: the first populated group
holds 30 tuples (`F7Q9`–`R034`), the nine middle populated groups hold 20 each,
and the last populated group holds 30 (`R215`–`R244`). Groups 0–9 have finite
routes equal to the first nine bytes of the group's terminal key followed by
`01` and zero padding; group 10 (last populated) and the empty group 11 are
sentinel. Index keys are ascending `F7Q9, N01`–`N10, R016`–`R244`, with record
IDs unchanged (for example `F7Q9` ID 16, `N01` ID 246, `N02` ID 247). This
extends the explicit-Sort measurements to a three-index-page layout with
first/last populated groups of 30, distinct from the FR-01E 102-record
ascending layout `20/20/20/20/22`.

Sorting the `del-first` save (239 live records, retired ID 16) on `FTXT_A`
saved the same three-index-page shape with groups `[30, 20, 20, 20, 20, 20, 20,
20, 20, 20, 29, 0]`, first key `N01` (ID 246) and last key `R244`, with finite
terminal-key routes and the last populated group sentinel. The retired row,
retired count `001` and next-ID `00272` were preserved.

### 5.3 Remaining sorted-writer gap [inference]

The existing writer remains restricted to the unsorted single-`K`-column QRECORD
profile. This campaign measured duplicate-primary and duplicate-complete-key
insertion inside one sorted group, but did not cross the sorted-profile split
threshold with multiple declared sort fields: the multi-key CARMAINT save has
sort ordinals `[3, 1]` yet only 16 tuples in one group, so finite multi-field
routing, subdivision splitting, group reclamation after deletion and the
explicit-Sort pre-order branch (20/22 versus 21/21 measured on single-key saves)
still lack a bounded implementation rule. A sorted writer should therefore not
be advertised yet. The smallest next evidence gap is a multi-key sorted table
above its group/page split thresholds (at least 21 and 102 records), with
recorded key bytes, routing bytes, group occupancy and delete/edit moves; the
concrete plan is to use the FR-01G CARMAINT duplicate fixture and extend it with
synthetic rows to 22, 42 and 103 records, record native Sort and repeated-Sort
saves, then define a bounded collation and split policy before any writer code
is enabled.

## 6. Selected-set mutation

The FR-01F sorted 16-record membership fixture (IDs 16–31, keys `T01`–`T16`,
DATA tokens `00016/000/00032`, sort ordinal `[1]`) was opened natively. Find on
`FTXT_A` with `Greater or equal` value `T09` selected the eight records
`T09`–`T16` (FR-01F measured 8 of 16 on this fixture), and Ctrl+First showed
`T09` (record ID 22). The trial edited the displayed key from `T09` to `T01`
using `END`, three Backspaces and typing `T01`, then returned to the record
view (`sel-edit-nomatch`).

- Count reported **"7 records are selected out of the 16 in the file."** The
  edited record no longer satisfies `>= T09`, leaving `T10`–`T16` (7) as the
  measured membership; membership is recomputed after the edit rather than
  retained at the pre-edit count of 8.
- The saved file has 16 live records with the same IDs 16–31, zero retired
  rows, DATA tokens `00016 / 000 / 00032` and sort ordinal `[1]`, one index page
  and one group of 16 sentinel-routed tuples. The edited row remains ID 22 at
  its original physical offset `0x182a` (6186) with header `80 16` and value
  `T01`; no new identifier was allocated, no row was appended or retired, and
  the next-ID token stayed `00032`.
- The edit changed the sorted placement: the index is now `(22,T01), (21,T01),
  (17,T02), (27,T03), …, (30,T16)`, with no `T09` entry. The edited ID 22 moved
  to the front as `T01` and precedes existing `T01` ID 21, extending the
  duplicate-key rule observed on CARMAINT (higher ID first when the complete
  sort key is equal) to a single-key sorted QRECORD save.
- **Navigation limit:** after the edit, Ctrl+First showed the edited record
  `T01`; nine subsequent Ctrl+Next presses left the display on `T01` (all nine
  post-edit-next screenshots are byte-identical). The trial therefore did not
  directly traverse the seven selected `T10`–`T16` records after the edit. It
  shows the Count membership update and the saved index/identity result, but
  the post-edit traversal order and the reason Ctrl+Next stayed on the
  now-unselected current record remain unmeasured.

![Filer Count after editing selected T09 to T01](../../website/src/assets/reference/format-fr01g/ui.filer.fr01g-selected-edit-count.png)

## 7. Implementation

- **[implementation]** `src/deskmate_formats/filer.py`: the bounded Filer
  reader now accepts structurally framed 15-bit live identifiers
  (`id_limit=0x8000`), including ID 272 and second-block records, while the
  shared default database profile stays strict. Retired rows remain limited to
  the measured `0x44` one-byte header (IDs 16–255): `id_limit` does not widen
  them, and non-`0x44` or low-ID retired candidates are rejected.
- **[implementation]** `src/deskmate_formats/filer_writer.py`: row framing is the
  two-byte big-endian live header `0x8000 | id`; the allocator implements
  `0x100 * (n // 0xF0) + 0x10 + (n % 0xF0)`; the profile check validates the
  block sequence and cursor; IDs above `0x7fff` are refused with
  `unsupported_record_id`. `encode_row` frames structurally valid live IDs
  16–32767, while `append_record` accepts and emits only the measured allocator
  sequence (30,720 slots). The writer refuses sources with retired rows and
  writes no tombstones, so no extended retired-row encoding is invented or
  emitted. The writer reproduced the native 241st-record save and the native
  addition to its 480-record candidate byte for byte. It remains opt-in and
  unsorted-QRECORD-only; declared sort ordinals, finite routed groups,
  multi-column schemas, deletes and edits are still refused.
- **[implementation]** New fixtures and tests:
  `tests/portable/test_filer_identifier_lifecycle.py` and
  `tests/portable/test_filer_writer.py`; published native saves under
  `tests/fixtures/application-generated/filer/` and the example-derived
  CARMAINT save when present. Framing regressions cover the single-byte to
  extended-header transition at IDs 255/272, the structurally representable
  maximum `0x7fff` versus the natively observed maximum 528, truncated extended
  row encodings (refused by both reader and writer), index-to-row identifier
  disagreement, out-of-range index identifiers, and writer parse/allocator
  boundary mismatches. Retired-row regressions cover the accepted `0x44`
  one-byte retired IDs 16–255 and refusal of unsupported extended retired-row
  candidates (non-`0x44` headers and low `0x44` IDs) even at `id_limit=0x8000`.

## 8. Evidence and accounting

The sanitized record is
`docs/evidence/fr01g-identifier-lifecycle-20261227.json`. It records each trial's
candidate digest, saved digest and size, DATA tokens, next-ID token, retired
rows, page chains, group occupancy and guest time. Representative native saves
are published with manifest provenance and REUSE sidecars through
`experiments/fr01g-filer-identifier-lifecycle/make_manifest.py`; documentary
captures are registered through `register_images.py`. Published captures:
`ui.filer.fr01g-delete-first-confirm`, `ui.filer.fr01g-add-after-delete` and
`ui.filer.fr01g-delete-middle-confirm` (first- and middle-delete sequences),
`ui.filer.fr01g-count-481` (cold Count on the 481-record save),
`ui.filer.fr01g-selected-edit-count` (Count after the selected-record edit),
`ui.filer.fr01g-carmaint-duplicate-key` (CARMAINT duplicate-key entry),
`ui.filer.fr01g-sort-240` and `ui.filer.fr01g-sort-after-delete` (Sort Records
dialogs on the 240-record and post-delete saves). The reusable baseline
`fr01f-mouse-ready-20261217` is retained; disposable trial clones and the
working base are reclaimed under `docs/lab-lifecycle-management.md` after
evidence extraction.

## 9. Trial table and remaining questions

Fourteen native trials completed, each a successful visible session launched on
loopback port 8901 and stopped after extracting the saved file. One additional
trial (`del-middle-add`) was discarded as contaminated and is excluded from the
accounting below (Section 1). The evidence record lists total measured guest time
`2,187,908 ms` (about 36.5 minutes) for the 14 trials; no reservation was left
held, and no unrelated uncertain reservation or other campaign's emulator was
touched.

| Trial | Kind | Live | Retired | Next-ID | Saved bytes | Saved SHA-256 (prefix) |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| add241 | add X01 to 240 fixture | 241 | 0 | 273 | 10240 | `82781c6b5283` |
| total239-add1 | add X01 to writer 239 | 240 | 0 | 272 | 10240 | `465ce9e046c1` |
| writer-total480-add1 | add W01 to writer 480 | 481 | 0 | 529 | 13312 | `1954ce8bee1f` |
| writer-total481-count | reopen/count/save 481 | 481 | 0 | 529 | 13312 | `1954ce8bee1f` |
| del-first | delete first | 239 | 1 | 272 | 10240 | `4453842ee77c` |
| del-id255 | delete last | 239 | 1 | 272 | 10240 | `a33f7881e18a` |
| del-first-two | delete first twice | 238 | 2 | 272 | 10240 | `31497cd014fd` |
| del-middle-add-2 | delete 20th-next, add | 240 | 1 | 273 | 10240 | `a618a8652e91` |
| del-first-add | delete first, add NEWX | 240 | 1 | 273 | 10240 | `e61c295d1de7` |
| del-id255-add | delete last, add NEWX | 240 | 1 | 273 | 10240 | `51d6ad4df3b3` |
| sort-id255 | explicit Sort FTXT_A | 240 | 0 | 272 | 11264 | `fd8ae4317e03` |
| sort-after-del-first | reopen + Sort FTXT_A | 239 | 1 | 272 | 11264 | `f59a2ca93679` |
| carmaint-add-dups | add 3 CARMAINT rows | 16 | 0 | 32 | 14336 | `cc8ebb61337b` |
| sel-edit-nomatch | Find, edit T09→T01, Count | 16 | 0 | 32 | 8192 | `ac38c6029f57` |

Remaining questions:

- Practical table/page capacity above 481 live records and behavior at page
  exhaustion or allocation failure.
- Extended retired-row tombstone framing above ID 255 and native delete behavior
  for extended-identifier rows; no encoding or trial exists in FR-01G.
- Retired-ID reuse after clearing Sort Order or other maintenance operations,
  and behavior of a fresh add after save/reopen or after explicit Sort (not run
  separately in FR-01G).
- Multi-field sorted-index collation, duplicate composite keys, shared prefixes
  and delete/edit moves between subdivisions (see Section 5 for the bounded
  sorted-writer gap).
- Post-edit selected-set traversal order when the edited current record becomes
  unselected, and membership mutation after adds or deletes while the predicate
  is active (Section 6 measured Count membership and saved bytes only).
- A consumer-level trace of FILER.PDM allocator, deletion and split routines;
  this campaign used existing static selector observations and native saves.
- PRINT/report enablement under issue #54 remains out of scope.
