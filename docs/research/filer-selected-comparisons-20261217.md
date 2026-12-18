# Filer selected-record membership, typed comparisons and index boundaries

Campaign `format-fr01f-filer-selected-records`, 2026-12-17. Branch
`freebuff/format-fr01f-filer-selected-records`, base commit
`2326e1c4dda4b4a53e35357f8ba13fd50501479d` (the merge of PR #329 and PR #330).
This report continues [FR-01E](filer-index-reconstruction-20261215.md) and
[DIALOG-INPUT-001](dialog-input-001-20261215.md), directly enumerates the
selected records that earlier campaigns inferred only from Count message
boxes, resolves the masked text and date comparison question, and measures
the remaining routing, identifier and stale-tail index boundaries.

A 2026-12-18 follow-up correction for independent review merged current main
at `692de8d` (PR #331 laboratory lifecycle guidance) and added two focused
backward-navigation trials on the existing branch. It exercised
Ctrl+First followed by Ctrl+Previous and a complete backward traversal from
Ctrl+Last with extra Previous steps beyond the first selected record on both
the unsorted and natively sorted 16-record membership fixtures. The original
35 trials were not repeated.

Matrix campaign `format-fr01f-filer-selected-records`; readiness row
`filer.030500`.

## 1. Scope, baseline and method

The campaign built a fresh mouse-ready base from the sealed DeskMate 3.05
host baseline `applib-001-host-desk305-20261128` (disk SHA-256
`cd530f8f9cbb7fd550d5af69632bdb0480d5eca0a5426c654bcb58d40cb32e41`).
`preflight.py` cloned that baseline, installed the digest-checked diagnostic,
appended the shipped `C:\DOS\MOUSE.COM` startup line, sealed the patched clone
as image SHA-256
`53ff39c492b8929c2b1b163704190a27533bf0c4a5d20f74dff7af7b33b43eb2` and
cold-boot verified resident driver and advancing INT 33h ticks. Every trial ran
non-headless on its own disposable clone under a lab reservation, delivered its
candidate through the shared guarded `FC.EXE` DOS copy helper, ran the
keyboard-only Records → Find, Sort or Ctrl+E actions, stopped the guest,
extracted `DESKMATE/QRECORD.FIL` and compared SHA-256.

The campaign ran 37 measured visible sessions sequentially on loopback port
8899: 26 Find trials (4 membership and backward-navigation trials, 22 CARMAINT
comparison), 6 interaction probes, 3 native Sort trials and 2 Ctrl+E Add
trials. The original 35 trials ran on 2026-12-17; the 2026-12-18 follow-up
added only `membership-backward-unsorted` and `membership-backward-sorted`.
For the follow-up, the retained reusable baseline
`fr01f-mouse-ready-20261217` was copied to the campaign working base
location, its image and configuration SHA-256 values were verified, and
`baseline-manifest.json` was removed before use; no preflight was rebuilt. The
earlier batch port or concurrency conflicts failed before launch and are not
counted as launches; one orphaned emulator attempt is recorded separately in
section 7. Full accounting and trial hashes are in
`docs/evidence/fr01f-selected-comparisons-20261217.json`.

Direct membership was collected with keyboard-only Ctrl+First, Ctrl+Next,
Ctrl+Previous and Ctrl+Last after each Find and read from the stopped-session
screenshots; the unique synthetic identifier in the record view (the Car value
`R01`–`R10` on CARMAINT, or the unique `Txx` key on the 16-record QRECORD
fixture) records which record is selected. Count message boxes and save digests
are separate observed facts. The internal comparison, routing and counter
routines were not traced.

## 2. Direct selected-record membership and traversal

The synthetic 16-record `QRECORD` fixture holds unique keys `T07, T02, T11,
T05, T14, T01, T09, T12, T04, T15, T06, T03, T13, T08, T16, T10` in physical
order (IDs 16–31).

| Trial | Candidate | Find predicate | Count | Direct selected membership | Traversal order |
| --- | --- | --- | ---: | --- | --- |
| `membership-pilot` | unsorted 16-record fixture | `FTXT_A` Greater or equal `T09` | 8 of 16 | `T09`–`T16` (8) | forward `T11, T14, T09, T12, T15, T13, T16, T10` |
| `membership-sort` | native Sort on `FTXT_A` | none | — | saved candidate | sorted index `T01`–`T16` |
| `membership-sorted-find` | `membership-sort` native save | `FTXT_A` Greater or equal `T09` | 8 of 16 | `T09`–`T16` (8) | forward `T09, T10, T11, T12, T13, T14, T15, T16` |
| `membership-backward-unsorted` | unsorted 16-record fixture | `FTXT_A` Greater or equal `T09` | 8 of 16 | `T09`–`T16` (8) | backward from `T10`: `T16, T13, T15, T12, T09, T14, T11` |
| `membership-backward-sorted` | `membership-sort` native save | `FTXT_A` Greater or equal `T09` | 8 of 16 | `T09`–`T16` (8) | backward from `T16`: `T15, T14, T13, T12, T11, T10, T09` |

On the unsorted pilot, Ctrl+First and Ctrl+Next traverse only selected records,
skip the eight nonselected rows, and repeated Ctrl+Next at `T10` stays on
`T10`; there is no wrap. Selection membership (8 unique records), the Count
message (8 of 16), and the candidate display order are distinct facts.

Two dedicated 2026-12-18 trials observed the backward direction and lower
bound directly instead of assuming symmetry with forward navigation:

- **`membership-backward-unsorted`:** Count message 8 of 16. Ctrl+First showed
  `T11`; a following Ctrl+Previous stayed on `T11`. Ctrl+Last showed `T10`;
  ten Ctrl+Previous presses returned `T16, T13, T15, T12, T09, T14, T11` (all
  eight selected records in reverse of the forward order) and then stayed on
  `T11` for the eighth, ninth and tenth presses. The first selected record was
  reached on the seventh Previous press; three further presses beyond it all
  stayed on `T11`. There was no wrap to the last selected record.
- **`membership-backward-sorted`:** Count message 8 of 16 on the natively sorted
  save. Ctrl+First showed `T09`; a following Ctrl+Previous stayed on `T09`.
  Ctrl+Last showed `T16`; ten Ctrl+Previous presses returned `T15, T14, T13,
  T12, T11, T10, T09` (all eight selected records in reverse sorted order) and
  then stayed on `T09` for the eighth, ninth and tenth presses. The first
  selected record was reached on the seventh Previous press; three further
  presses beyond it all stayed on `T09`. There was no wrap.

On both fixtures the observed backward traversal was the exact reverse of the
observed forward traversal, and lower-bound saturation was directly observed.
Membership (the same eight keys), Count message (8 of 16), forward and backward
traversal order, and candidate or sorted display order remain separate facts.

Native Sort on the 16 unique keys saved 16 records with DATA sort ordinal
`[1]`, keys `T01`–`T16`, index record IDs `21, 17, 27, 24, 19, 26, 16, 29, 22,
31, 18, 23, 28, 20, 25, 30`, one group of 16 and sentinel routes (SHA-256
`fc46515e9c3d73fd93308487f47f730ec12dc2754ca9143d92d2973ed93c1dab`). The
same Find on this sorted save selected the same eight-key membership, but
Ctrl+First showed `T09` and Ctrl+Next followed sorted index/display order; the
2026-12-18 backward follow-up traversed that order in reverse and saturated at
`T09`. The sorted Find and backward follow-up saved byte-identically to their
candidates. Record identity, display order and selection membership therefore
stay distinct under Sort.

![Find count on the unsorted membership fixture](../../website/src/assets/reference/format-fr01f/ui.filer.fr01f-membership-count.png)

![Ctrl+First selected T11 on the unsorted fixture](../../website/src/assets/reference/format-fr01f/ui.filer.fr01f-membership-first.png)

![Ctrl+Last selected T10 on the unsorted fixture](../../website/src/assets/reference/format-fr01f/ui.filer.fr01f-membership-last.png)

![Ctrl+First selected T09 on the sorted fixture](../../website/src/assets/reference/format-fr01f/ui.filer.fr01f-membership-sorted-first.png)

![Eight Ctrl+Previous presses from Ctrl+Last stayed at T11 on the unsorted fixture](../../website/src/assets/reference/format-fr01f/ui.filer.fr01f-membership-backward-lower-bound.png)

![Eight Ctrl+Previous presses from Ctrl+Last stayed at T09 on the sorted fixture](../../website/src/assets/reference/format-fr01f/ui.filer.fr01f-membership-sorted-backward-lower-bound.png)

### 2.1 CARMAINT comparison fixture

`build-carmaint-fr01f` added ten synthetic rows through Ctrl+E to the shipped
three-row CARMAINT save, producing 13 records (IDs 16–28) in physical order
`ZULU7Q9, ALFA2, MIKE7Q9, R01`–`R10`. The shipped rows keep blanks in Date,
Next Scheduled, Mileage, Cost and Comments and values `SHOP7Q9`, `BAY2`,
`CCC3` in Serviced by. Stored column order in the DATA descriptor is `Date,
Cost, Car, Serviced by:, Comments, Mileage, Next Scheduled :`; field kinds are
`K, K, K, K, K, K, N`. The synthetic rows hold:

| Car | Date | Serviced by | Next Scheduled | Mileage | Cost | Comments |
| --- | --- | --- | --- | --- | --- | --- |
| `R01` | `01012026` | `alpha` | `0` | `0` | `0` | `ONE` |
| `R02` | `01022026` | `ALPHA` | `2` | `2` | `2` | `TWO` |
| `R03` | `11052026` | `Alpha` | `9` | `9` | `9` | `THREE` |
| `R04` | `12312026` | `aLPHA` | `10` | `10` | `10` | `FOUR` |
| `R05` | `01012027` | `beta` | `20` | `20` | `20` | `FIVE` |
| `R06` | `02032027` | `BETA` | `100` | `100` | `100` | `SIX` |
| `R07` | `12312027` | `Beta` | `200` | `200` | `200` | `SEVEN` |
| `R08` | `01022027` | `aardvark` | `1000` | `1000` | `1000` | `EIGHT` |
| `R09` | `05062027` | `ZOO` | `5` | `5` | `5` | `NINE` |
| `R10` | `01012028` | `zz` | `11` | `11` | `11` | `TEN` |

The published example-derived save is
`tests/fixtures/example-derived/filer/carmaint-fr01f-comparison-13-20261217.fil`
(SHA-256 `87bcaa18da3f49ef24536f7f9030e51ee894b559cee9aadda2c29d1916e2c9ea`).
The published unsorted membership fixtures are
`qrecord-sorted-membership-16-20261217.fil`,
`qrecord-sorted-prefix-long-42-20261217.fil`,
`qrecord-sorted-prefix-split-42-20261217.fil` and
`qrecord-native-id255-240-20261217.fil`.

## 3. Typed comparison semantics on CARMAINT

Every comparison trial enumerated its selected records directly. All 22
comparison saves were byte-identical to their candidate: Find is read-only in
this measured profile.

| Trial | Field and predicate | Count | Direct selected membership |
| --- | --- | ---: | --- |
| `cmp-text-eq` | Serviced by: Equal `ALPHA` | 4 of 13 | `R01`–`R04` |
| `cmp-text-ne` | Serviced by: Not equal `ALPHA` | 9 of 13 | `ALFA2, MIKE7Q9, R05`–`R10, ZULU7Q9` |
| `cmp-text-le` | Serviced by: Less or equal `beta` | 9 of 13 | `ALFA2, R01`–`R08` |
| `cmp-text-ge` | Serviced by: Greater or equal `beta` | 7 of 13 | `MIKE7Q9, R05`–`R07, R09, R10, ZULU7Q9` |
| `cmp-text-range` | Serviced by: From `alpha` to `beta` | 8 of 13 | `ALFA2, R01`–`R07` |
| `cmp-comments-ne` | Comments Not equal `ONE` | 12 of 13 | all except `R01`, including three blanks |
| `cmp-comments-ge` | Comments Greater or equal `A` | 10 of 13 | `R01`–`R10`, excluding three blanks |
| `cmp-mileage-eq` | Mileage Equal `10` | 1 of 13 | `R04` |
| `cmp-mileage-ne` | Mileage Not equal `10` | 12 of 13 | all except `R04` |
| `cmp-mileage-le` | Mileage Less or equal `20` | 10 of 13 | blanks + `R01, R02, R04, R05, R06, R08, R10` |
| `cmp-mileage-ge` | Mileage Greater or equal `10` | 9 of 13 | `R02`–`R10` |
| `cmp-mileage-range` | Mileage From `10` to `20` | 6 of 13 | `R02, R04, R05, R06, R08, R10` |
| `cmp-cost-ge` | Cost Greater or equal `10` | 9 of 13 | `R02`–`R10` |
| `cmp-cost-range` | Cost From `10` to `20` | 6 of 13 | `R02, R04, R05, R06, R08, R10` |
| `cmp-next-ge` | Next Scheduled : Greater or equal `10` | 6 of 13 | `R04, R05, R06, R07, R08, R10` |
| `cmp-next-range` | Next Scheduled : From `10` to `20` | 3 of 13 | `R04, R05, R10` |
| `cmp-date-eq` | Date Equal `01022026` | 1 of 13 | `R02` |
| `cmp-date-ne` | Date Not equal `01022026` | 12 of 13 | all except `R02`, including three blanks |
| `cmp-date-le` | Date Less or equal `01022026` | 7 of 13 | blanks + `R01, R02, R05, R10` |
| `cmp-date-ge` | Date Greater or equal `01012027` | 9 of 13 | `R02`–`R10` |
| `cmp-date-range` | Date From `01012027` to `12312027` | 9 of 13 | `R02`–`R10` |
| `cmp-date-equal-range` | Date From `01022026` to `01022026` | 1 of 13 | `R02` |

**Text (kind K).** Equality and inequality are case-insensitive: `Equal ALPHA`
selects `R01` (`alpha`), `R02` (`ALPHA`), `R03` (`Alpha`) and `R04` (`aLPHA`);
`Not equal` is the exact complement. Ordering is case-insensitive lexical and
both range bounds are inclusive: `Less or equal beta` includes Car `ALFA2`
(stored Serviced by `BAY2`), the four alpha variants, the three beta variants
and Car `R08` (`aardvark`); it excludes `MIKE7Q9` (`CCC3`), `ZULU7Q9`
(`SHOP7Q9`), `ZOO` and `zz`. `Greater or equal beta` includes the beta variants
and `CCC3` (`MIKE7Q9`), `SHOP7Q9` (`ZULU7Q9`), `ZOO` and `zz`, excluding the
values below `beta`. `From alpha to beta` includes Car `ALFA2` (`BAY2`) and
all four alpha variants plus the three beta variants. A blank text value
sorts below nonblank text: `Comments Greater or equal A` excludes all three
blank rows, while `Not equal ONE` includes them.

**Numeric-looking masked K columns (Mileage, Cost).** Typing digits applies a
display mask: Mileage `10` displays as `,  1.0`, `20` as `,  2.0`; Cost `10`
displays as `$    .10`. The mask does not change the comparison: both fields
compare the raw stored character strings lexically. `Greater or equal 10`
therefore selects `R02` (`2`), `R03` (`9`) and `R04`–`R10` because `"2"`,
`"5"` and `"9"` sort above `"10"` at the first character, and excludes blanks
and `R01` (`0`). `Less or equal 20` selects blanks plus `0`, `2`, `10`, `20`,
`100`, `1000` and `11`, excluding `5`, `9` and `200`; the range `10`–`20`
selects `2`, `10`, `20`, `100`, `1000` and `11`. Cost reproduces the same
membership. A K-column `From ... to ...` range is inclusive at the string
level.

**Kind N numeric field (Next Scheduled :).** This control compares numerically.
`Greater or equal 10` selects the stored values `10, 20, 100, 200, 1000, 11`
(`R04, R05, R06, R07, R08, R10`) and excludes `0, 2, 5, 9` and blanks. The
range `From 10 to 20` selects only `10, 20, 11` (`R04, R05, R10`), so both
numeric bounds are inclusive.

**Date (kind K with MM/DD/YYYY display mask).** Typed digits display under the
date mask (`01022026` shows `01/02/2026`), but comparison is lexical on the raw
stored `MMDDYYYY` strings, not chronological. `Less or equal 01022026` selects
blanks plus `01012026` (`R01`), `01022026` (`R02`), `01012027` (`R05`) and
`01012028` (`R10`); `R05` and `R10` are chronologically later than the bound.
`Greater or equal 01012027` selects `R02`–`R10`, including `01022026` and
`12312026` which are chronologically earlier. The range `01012027`–`12312027`
selects `R02`–`R10`, including 2026 dates with months 02, 11 and 12 and the
2028-01-01 row, because their raw strings fall between the bounds; an equal
range `01022026`–`01022026` selects `R02` only, confirming inclusive bounds.
Blank dates sort below nonblank dates and satisfy `Not equal`.

![Text range count 8 of 13](../../website/src/assets/reference/format-fr01f/ui.filer.fr01f-compare-text-range.png)

![Masked Mileage greater-or-equal count 9 of 13](../../website/src/assets/reference/format-fr01f/ui.filer.fr01f-compare-mileage-ge.png)

![Kind N Next Scheduled greater-or-equal count 6 of 13](../../website/src/assets/reference/format-fr01f/ui.filer.fr01f-compare-next-ge.png)

![Masked Date range dialog](../../website/src/assets/reference/format-fr01f/ui.filer.fr01f-compare-date-range.png)

## 4. Interaction conventions and validation

Six measured probes complete the keyboard-only Find conventions:

- **Tab order:** Fields list → Operators → Value1 → Value2 (enabled only for
  `From... to...`) → OK → CLEAR. With `Greater or equal`, Tab from Value1 went
  directly to OK and then CLEAR; no second Value was reachable.
- **Predicate commit:** the predicate line updates when focus leaves a Value
  control. While Value1 had focus the typed text was absent; moving to Value2
  showed `from R01 to`; after typing `R10` the line still showed `from R01 to`;
  Tab to OK showed `from R01 to R10`.
- **None and Enter:** with a field selected and operator `None`, Enter in the
  Operators group dismissed the dialog and returned to the record view directly
  without a validation message or Count message box; no predicate executed.
- **Blank second range value:** with `From... to...`, Value1 `R01` and Value2
  blank, Enter was rejected with the Filer Message `You must enter a value in
  the edit field.` A Find requires both bounds for a range.
- **Letters in Mileage:** typing `AB` into the numeric-looking Mileage Value
  entered neither letter and left the value blank; Enter then showed `You must
  enter a value in the edit field.`
- **Letters in Next Scheduled :** typing `AB12` into the kind N Value discarded
  the letters, kept digits `1` and `2`, displayed them as ` 1.2` under the
  mask and accepted Enter without a validation message.

These findings separate generally applicable dialog conventions (focus follows
documented control order, Space selects a radio, Enter activates the default
button, required Value controls reject blank submission with a message,
predicate text commits on focus leave) from Filer-specific behavior (the
Records menu positions, operator labels and order, field-dependent masks,
`None` closing without execution and Ctrl+First/Next/Previous/Last traversal,
including the directly observed backward order and lower-bound saturation in
section 2).
The shared interaction register records the general conventions as
environment/control observations and the Filer results under
`APP-FILER-FIND`; the procedure and recipe documents mark the same boundary.

![Tab out of second range Value reaches OK](../../website/src/assets/reference/format-fr01f/ui.filer.fr01f-probe-range-tab.png)

![Blank second range value validation message](../../website/src/assets/reference/format-fr01f/ui.filer.fr01f-probe-blank-second.png)

![Next Scheduled mask keeps digits from AB12](../../website/src/assets/reference/format-fr01f/ui.filer.fr01f-probe-letter-mask.png)

## 5. Index boundaries

### 5.1 Long shared-prefix routing

Two native Sort trials used keys longer than the ten-byte routing construction:

| Trial | Keys | Saved groups | Native finite route (group 0) | Reading |
| --- | --- | --- | --- | --- |
| `sort-prefix-long` | `ABCDEFGHIJKL00`–`ABCDEFGHIJKL41` (14 bytes, shared 12-byte prefix) | 20/22/0/0 | `41424344454647484901` | first nine key bytes `ABCDEFGHI` + `01`; bytes beyond byte 9 do not enter the route |
| `sort-prefix-long-split` | `SHAREDPREA00`–`SHAREDPREE41` (12 bytes, shared nine-byte prefix, differing tenth byte A–E) | 20/22/0/0 | `53484152454450524501` | `SHAREDPRE` + `01`; the tenth key byte is ignored |

Both routes equal the shared reader's `index_prefix` result (first nine key
bytes plus `01`, zero padded) and both saves are accepted by the Filer profile.
The earlier FR-01E result for `PRExx` keys is consistent: the route is built
from the first nine terminal-key bytes followed by `01`, not from literal ten
key bytes or a reduced shared-prefix length.

### 5.2 Native identifiers through 255

Native Filer opened the tool-built 230-record candidate with IDs 16–245, added
ten records `N01`–`N10` through Ctrl+E and saved 240 live records using every
one-byte identifier from 16 through 255 contiguously (`N01`–`N10` = IDs
246–255), with groups 41/41/41/41/41/35/0/0, DATA pages `[6, 8]`, index pages
`[7, 9]` and next-ID token `00272`. The token was `00246` in the candidate; the
rule that produced `00272` after the adds is not traced. The saved fixture
SHA-256 is
`06483c57830372d1afe08fb79bb188d8fbe8c9ee732d9b214586ea7d90fca9b3`; the Filer
profile accepts it. The highest independently observed native identifier is
now 255, matching the structural one-byte row framing and the Filer profile's
16–255 bound. The writer is unchanged; no sorted-order writer rewrite is
claimed.

### 5.3 Bounded stale directory tail

Clearing Sort Order in FR-01E and the native CARMAINT sorted saves leave a
shortened DATA descriptor with stale directory residue beyond the new `0x03`
marker. FR-01F added an opt-in `allow_stale_directory_tail` parameter to the
shared reader. The Filer profile enables it; the default shared profile remains
strict and still refuses every nonzero directory tail. The accepted residue is
limited to the observed native forms: either `02 03`, or one or more ASCII
decimal ordinal tokens separated by `01` and ending `01 02 03`. Arbitrary,
malformed, partial or unframed tails remain refused with `unsupported_layout`
at the descriptor marker. The bounded rule is covered by focused tests for the
FR-01E cleared-order fixture, the CARMAINT sorted fixtures and synthetic
rejection controls.

## 6. Reader, writer and specification changes

- `database.py`: added `_stale_directory_tail` and the opt-in
  `allow_stale_directory_tail` argument; the default stays strict.
- `filer.py`: the bounded Filer profile enables `allow_stale_directory_tail`;
  the docstring records native IDs through 255.
- `docs/reference/tandy-filer-format.md`: records the bounded stale-tail rule,
  observed native IDs 16–255, the next-ID token and the FR-01F report.
- Writer: no change. The FR-01C/FR-01B opt-in writer remains pinned to the
  unsorted single-`K`-column QRECORD profile and still refuses declared sort
  ordinals and sorted routes.
- Tests: focused updates cover the bounded stale-tail acceptance and rejection
  and the new fixtures, evidence, captures and reader boundaries.

## 7. Reusable laboratory baseline and lab tooling observations

The qualified mouse-ready base built for this campaign is retained as a
reusable laboratory resource, not as a disposable campaign derivative:
`C:/DeskMateLab/baselines/fr01f-mouse-ready-20261217` (private laboratory
storage) carries `rsx-dos5-working.img` SHA-256
`53ff39c492b8929c2b1b163704190a27533bf0c4a5d20f74dff7af7b33b43eb2`,
`86box.cfg` SHA-256
`39f83906156d7aabc1cbabfaf0769788dbbc3da5fa069edfd2ee798898b35d47`, the NVRAM
directory and a `baseline-manifest.json` recording the sealed parent
`applib-001-host-desk305-20261128`, the digest-checked `MDIAG.COM`, the mouse
driver identity, the cold-boot verification result and the reconstruction
procedure. Future storage cleanup must retain it across campaign completion;
a mutable trial clone can be made from it after removing
`baseline-manifest.json`. Rebuild from the sealed parent with
`experiments/fr01f-filer-selected-comparisons/preflight.py`. The 2026-12-18
follow-up copied the registered baseline to a disposable working base,
verified the image and configuration hashes above, ran the two focused trials
and removed the disposable copies under
[the laboratory lifecycle guide](../lab-lifecycle-management.md); the
baseline itself was not modified.

Tooling observations for a later bounded improvement:

- **Port-allocation and concurrency contention:** the laboratory global limit
  of three concurrent instances was occupied by another active campaign and a
  stale uncertain reservation from DIALOG-INPUT-001. An early 14-trial batch
  exited in 3–5 seconds per trial before launch, and a second worker had four
  prelaunch refusals. The campaign moved to loopback port 8899 and ran trials
  sequentially. Those prelaunch refusals produced no receipts and are not
  counted as launches.
- **Orphaned emulator recovery:** one early `cmp-next-ge` attempt left its
  86Box child process alive after the host shell stopped. The process was
  identified, shut down through the verified ownership path, and its
  reservation was released; the guest time for that attempt is unknown, not
  zero. The stale DIALOG-INPUT-001 reservation `res-73065ac7db79` was left
  untouched.
- A future laboratory tooling change should give clearer prelaunch
  port-allocation and refusal diagnostics and a bounded orphaned-emulator
  check. No controller redesign was attempted in this campaign.

## 8. Limitations and remaining questions

- One host, one 86Box automation build, one Filer 3.05 installation and one
  fresh mouse-ready base; this is not independent reproduction by another
  party.
- Selected-set membership was enumerated with keyboard navigation on
  synthetic records; multi-selection by pointer, mouse selection and bulk
  mutation of a filtered set were not measured.
- Comparison membership is directly observed, but the internal comparison
  routine is not traced. The measured fields cover one K text column, blank
  text values, two masked numeric-looking K columns, one kind N column and one
  masked K date column on one CARMAINT form.
- The next-ID token rule (candidate `00246` to saved `00272` after ten adds)
  and record counts above 255 live rows remain unresolved.
- Long-prefix routing was measured for 12- and 14-byte keys with shared
  nine-byte and longer prefixes; other key lengths and multi-key sort routes
  were not exhausted.
- The bounded stale-tail rule accepts only the observed native residue forms;
  other native residue shapes were not observed.
- Forward and backward selected-set traversal and lower-bound saturation were
  measured only on the two 16-record membership fixtures; other selected-set
  sizes and other keyboards or applications were not measured.
- PRINT/report enablement (#54) remains out of scope.

## 9. Evidence, publication and accounting

The sanitized record is
`docs/evidence/fr01f-selected-comparisons-20261217.json`: 37 completed native
trial entries with hashes, structures, direct Find memberships, backward
navigation observations, probe observations, index observations, reusable
baseline metadata and tooling observations. The campaign recorded 37 measured
visible sessions totaling 6,268,220 ms of emulated guest time and one failed
launched attempt (`cmp-next-ge` orphaned first attempt, guest time unknown,
not zero), for 38 recorded launches. The original 35 sessions totaled
5,929,578 ms; the two 2026-12-18 follow-up sessions added 338,642 ms
(169,321 ms each). There are 39 receipts: 37 trial receipts and 2 preflight
receipts. Prelaunch port/concurrency refusals did not launch and are not
counted as launches. No FR-01F reservation remains held.

Published fixtures (all with manifest entries and REUSE sidecars):

- `tests/fixtures/application-generated/filer/qrecord-sorted-membership-16-20261217.fil`
- `tests/fixtures/application-generated/filer/qrecord-sorted-prefix-long-42-20261217.fil`
- `tests/fixtures/application-generated/filer/qrecord-sorted-prefix-split-42-20261217.fil`
- `tests/fixtures/application-generated/filer/qrecord-native-id255-240-20261217.fil`
- `tests/fixtures/example-derived/filer/carmaint-fr01f-comparison-13-20261217.fil`

Thirteen representative captures are published under
`website/src/assets/reference/format-fr01f/` and registered in
`website/reference-images.json`:

- `ui.filer.fr01f-membership-count.png`
- `ui.filer.fr01f-membership-first.png`
- `ui.filer.fr01f-membership-last.png`
- `ui.filer.fr01f-membership-sorted-first.png`
- `ui.filer.fr01f-membership-backward-lower-bound.png`
- `ui.filer.fr01f-membership-sorted-backward-lower-bound.png`
- `ui.filer.fr01f-compare-text-range.png`
- `ui.filer.fr01f-compare-mileage-ge.png`
- `ui.filer.fr01f-compare-next-ge.png`
- `ui.filer.fr01f-compare-date-range.png`
- `ui.filer.fr01f-probe-range-tab.png`
- `ui.filer.fr01f-probe-blank-second.png`
- `ui.filer.fr01f-probe-letter-mask.png`

The reproducible harness and helpers are in
`experiments/fr01f-filer-selected-comparisons/`. Raw captures, machine images,
tokens and receipts remain in private evidence outside Git. The 2026-12-18
follow-up usage receipt
`docs/evidence/agent-usage/freebuff-format-fr01f-filer-selected-records-20261218-correction.json`
records the two added trials; the 2026-12-17 startup, reconciliation checkpoint
and completion receipts remain as their historical checkpoints.
