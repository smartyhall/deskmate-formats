# Sorted routed-index allocation and the conditional Find attempt

Campaign `format-fr01d-filer-index-allocation`, 2026-12-14. Branch
`freebuff/format-FR01D-filer-index-allocation`, worktree
`.worktrees/format-fr01d-filer-index-allocation`, base commit
`8b49faeca62042e351156cc8c3181b7d96f394b9` (the merge of
[PR #291](https://github.com/smartyhall/deskmate-formats/pull/291), which
completes FR-01C). This report continues
[the FR-01C index boundary campaign](filer-index-boundaries-20261214.md) and
does not repeat its measurements.

Matrix campaign `fr01d-filer-index-allocation`; readiness row `filer.030500`.

> **Superseding note (2026-12-15).** DIALOG-INPUT-001 established the
> keyboard-only Find and Sort sequences and executed the predicates this
> campaign recorded as blocked. The blocked claims below are retained as the
> FR-01D record; see [the dialog-input report](dialog-input-001-20261215.md)
> for the corrected interaction model. In short: a field and a non-`None`
> operator are prerequisites, arrow keys move operator focus but Space selects,
> and the Records menu opens with no item selected (Find is eight Downs, Sort
> nine, Count ten).

## Answer in one paragraph

Declaring a DATA sort ordinal does **not**, by itself, cause the 20-tuple
grouping. A one-record QRECORD whose DATA descriptor declares sort ordinal `1`
and which differs from the FR-01C control in no other byte saves one group of
19, 20, 21, 40 and 41 tuples exactly as the control does. At 42 records the
saved layout has 20 tuples in group 0 and 22 in group 1. That state is consistent
with 20 of the 41 stored tuples remaining in group 0, 21 moving to group 1 and
the new tuple joining group 1, but the internal allocation step is inferred from
the saved bytes, not observed directly. Further saved states are 20, 20, 22 at
62 records and 20, 20, 20, 22 at 82 records. A finite routing key is the exact
ten-byte native prefix of the group's terminal tuple key; the last populated
group keeps the sentinel. Because four routed groups fill a page at 101 tuples,
the sorted profile allocates its second index page at the **102nd** tuple, not
the control's 165th. The CARMAINT 20-tuple grouping is consistent with this saved
split-on-spill pattern, but the internal allocator and the equivalence with
CARMAINT remain inferred; the descriptor token alone does not explain it.
Conditional Find could be opened and its operator selected with the qualified
pointer, but no tested input path entered text into the predicate fields, so no
conditional predicate was executed and no selected count is claimed.

## Measured results

### Environment and readiness

| Item | Value |
| --- | --- |
| Machine | Tandy 1000 RSX, i386SX 25 MHz, 4,096 KiB, 86Box automation build, port 8794 |
| Base | `fr01d-mouse-base`, a clone of the FR-01C mouse-ready parent `fr01c-mouse-base`, itself cloned from the sealed one-record parent `rsx-filer-text-20261117-f-clean-one` |
| Base image SHA-256 | `ca557599bb0b6b7ef9169d378bab65f8d52c0dcb54f9f797ca49b1f3b31aefa9` (identical to the FR-01C base) |
| Base machine SHA-256 (config + NVRAM) | `9fedc830ce2c2e819f36533a92d5bcc729fee15d864c096efad1a0b43c550a54` |
| Driver | Logitech Mouse 6.00 at `C:\DOS\MOUSE.COM`, resident, `INT 33h` present |
| Diagnostic | `MDIAG.COM` `b79d1f13…bf6066`, record advancing before every Filer session |
| Pointer | calibrated inside each session that used it, in the same 640x480 mode as the dialogs |
| Controller | `ctl-c755bca72229`; reviewed installation `a47bb6c`, verified, installed, 14-module closure, `filer_writer.py` the only campaign-permitted difference; not redeployed |
| Schema | QRECORD: DBCOLS, LAYOUTS, DATA; one `FTXT_A` column, kind `K`, 22 bytes; DATA sort ordinals `1` in the measured profile, none in the control |
| Sessions | 1 readiness session, 30 measured trial sessions, 2 harness-failure sessions (one of them the superseded first Find session); 33 recorded launches, 33 recorded releases, 0 held reservations; recorded guest time 2,993,783 ms = 2,962,024 ms (30 measured sessions) + 31,759 ms (readiness); failed-session guest time unknown, not zero |

Every trial cloned the same base and re-proved the resident diagnostic inside
the guest before Filer started. All 33 recorded reservations were released; 32
sessions ended with a verified shutdown, and the `p-sort-field` harness failure
was force-terminated after a late exit and verified gone. By unique reservation
identity, the registry release log has 35 FR-01D release IDs: the 33 recorded
releases (32 receipt-backed IDs plus the no-timing failed first Find attempt
`res-4808fb980be9`) and two earlier overwritten launches outside the recorded
33 (`res-b71394722bc5`, `f-equal`, and `res-fe19af772e2f`,
`u-t042-sorted2`). The overlap with the three IDs without a surviving timing
receipt is one (`res-4808fb980be9`), so the union is 33 + 2 = 35.

### The controlled sorted profile

The sorted profile is derived from the committed one-record fixture by one
edit: the DATA descriptor gains the token `1` before its `0x01 0x02`
terminator, and two zero bytes leave the end of the directory page so the file
stays 8,192 bytes and every later page keeps its offset. Nothing else changes.

| Fact | Control (`qrecord-one.fil`) | Sorted profile |
| --- | --- | --- |
| DATA descriptor tokens | `T DATA 6 01 00001 000 00017 7` | `T DATA 6 01 00001 000 00017 7 1` |
| DATA sort ordinals | none | `1` |
| Size | 8,192 | 8,192 |
| SHA-256 | (fixture) | `1cd917d9d416defb1e814cac178d9ea51625c2b326cb25985a421ace85001640` |
| Bytes outside page 1 | unchanged | unchanged |

Native Filer accepted the file, kept the declared ordinal through every save,
and inserted the generated keys in collation order rather than in physical
append order where the two differ. The control for the allocation bracket is
the FR-01C no-ordinal measurement, not a new one: the campaign repeats no
FR-01C experiment.

### Group occupancy at the requested brackets

Occupancy is the tuple count of each subdivision, in page then group order.

| Trial | Records | Index pages | Group occupancy | Routes (group 0..) | File size |
| --- | ---: | --- | --- | --- | ---: |
| `s-t002` | 2 | [7] | 2, 0, 0, 0 | sentinel | 8,192 |
| `s-t019` | 19 | [7] | 19, 0, 0, 0 | sentinel | 8,192 |
| `s-t020` | 20 | [7] | 20, 0, 0, 0 | sentinel | 8,192 |
| `s-t021` | 21 | [7] | 21, 0, 0, 0 | sentinel | 8,192 |
| `s-t040` | 40 | [7] | 40, 0, 0, 0 | sentinel | 8,192 |
| `s-t041` | 41 | [7] | 41, 0, 0, 0 | sentinel | 8,192 |
| `s-t042` | 42 | [7] | 20, 22, 0, 0 | `R034`, sentinel | 8,192 |
| `s-t061` | 61 | [7] | 20, 41, 0, 0 | `R034`, sentinel | 8,192 |
| `s-t062` | 62 | [7] | 20, 20, 22, 0 | `R034`, `R054`, sentinel | 8,192 |
| `s-t079` | 79 | [7] | 20, 20, 39, 0 | `R034`, `R054`, sentinel | 8,192 |
| `s-t080` | 80 | [7] | 20, 20, 40, 0 | `R034`, `R054`, sentinel | 8,192 |
| `s-t081` | 81 | [7] | 20, 20, 41, 0 | `R034`, `R054`, sentinel | 8,192 |
| `s-t082` | 82 | [7] | 20, 20, 20, 22 | `R034`, `R054`, `R074`, sentinel | 8,192 |
| `s-t101` | 101 | [7] | 20, 20, 20, 41 | `R034`, `R054`, `R074`, sentinel | 8,192 |
| `s-t102` | 102 | [7, 8] | 20, 20, 20, 20, 22, 0, 0, 0 | `R034`, `R054`, `R074`, `R094`, sentinel | 8,192 |

The 19/20/21 and 40/41 saved brackets are identical to FR-01C: one group holds
all of them and nothing is redistributed at 20. The first difference appears at
42, where the saved file holds 20 tuples in group 0 and 22 in group 1.

![Native Filer reports 42 records](/assets/reference/format-fr01d/ui.filer.fr01d-42-record-count.png)

*Native Filer 3.05, trial `s-t042`, 2026-12-14. The message reads "42 records
are selected out of the 42 in the file". The saved file holds 20 tuples in group
0 and 22 in group 1, and group 0 carries the finite route `R034`.*

![Native Filer reports 82 records](/assets/reference/format-fr01d/ui.filer.fr01d-82-record-count.png)

*Native Filer 3.05, trial `s-t082`, 2026-12-14. The message reads "82 records are
selected out of the 82 in the file". The saved file has groups of 20, 20, 20 and
22 on one index page, with routes `R034`, `R054` and `R074`.*

### The split, not a chunk size, produces 20

At 41 records group 0 holds 41 tuples and its route is still the sentinel. The
42-record save holds 20 tuples in group 0, with route `R034`, and 22 in group 1,
with the sentinel. The saved state is consistent with 20 of the 41 previously
stored tuples remaining in group 0, 21 moving to group 1 and the new tuple
joining group 1. That allocation step is inferred from the saved files; it was
not observed in memory. At 62 records the saved layout is 20, 20, 22.

| Fact | Value |
| --- | --- |
| Saved layout at 41 | Group 0: 41 tuples, route sentinel |
| Saved layout at 42 | Group 0: 20 tuples, route `R034`; group 1: 22 tuples, route sentinel |
| Inferred account of the 42-record save | 20 of the 41 stored tuples stay in group 0, 21 move to group 1, and the 42nd tuple joins group 1; not directly observed |
| Saved layout at 62 | 20, 20, 22 |

In `s-t042-dup` the keys are `F7Q9` plus 41 copies of `DUPL`; the saved occupancy
is 21 and 21, with group 0 carrying route `DUPL`. This single key-content case
does not establish a general median rule for equal keys. The distinct-key trial
`s-t042` saves 20 and 22. The campaign records the saved states and offers the
20-retained/21-moved split as an inferred account, not as an observed algorithm.

**Measured:** the saved group occupancies at each bracket.
**Inferred:** a full 41-slot group splits with 20 retained, 21 moved and the new
tuple added to the next group.
**Not measured:** the internal allocator or whether other releases, schemas or
insertion patterns move the split point.

### A finite route is the terminal tuple's key prefix

Every finite route in every sorted trial equals the ten-byte prefix that
`database.index_prefix` derives from the **last tuple of that group**, including
the `0x01` field separator and zero padding:

| Group | Terminal tuple | Route bytes | Route |
| --- | --- | --- | --- |
| `s-t042` group 0 | `R034` | `52 30 33 34 01 00 00 00 00 00` | `R034` + separator + zero padding |
| `s-t062` group 1 | `R054` | `52 30 35 34 01 00 00 00 00 00` | `R054` + separator + zero padding |
| `s-t082` group 2 | `R074` | `52 30 37 34 01 00 00 00 00 00` | `R074` + separator + zero padding |
| `s-t102` group 3 | `R094` | `52 30 39 34 01 00 00 00 00 00` | `R094` + separator + zero padding |
| `s-t042-dup` group 0 | `DUPL` | `44 55 50 4c 01 00 00 00 00 00` | `DUPL` + separator + zero padding |
| `s-t042-prefix` group 0 | `PRE18` | `50 52 45 31 38 01 00 00 00 00` | `PRE18` + separator + zero padding |

No measured finite route is shorter than the terminal tuple key prefix. In
`s-t042-prefix` the 42 keys are `F7Q9` and `PRE00`–`PRE40` (41 `PRE` inserts).
Group 0 holds `F7Q9` and `PRE00`–`PRE18`, so its keys do not all share `PRE`;
group 1 holds `PRE19`–`PRE40`. Group 0's route is the full terminal key `PRE18`.
This control therefore does not test whether a finite group whose keys all share
a prefix would use a shortened route; that behavior is **unmeasured**. The last
populated group keeps the sentinel, including when it holds 41 tuples
(`s-t061`, `s-t081`, `s-t101`).

### Duplicate keys and equal-key ordering

| Trial | Keys | Records | Groups | Route | Index identifier order |
| --- | --- | ---: | --- | --- | --- |
| `s-t021-dup` | `F7Q9` + 20 × `DUPL` | 21 | 21 | sentinel | descending inside the equal run, `F7Q9` last |
| `s-t042-dup` | `F7Q9` + 41 × `DUPL` | 42 | 21, 21 | `DUPL`, sentinel | descending inside the equal run, `F7Q9` last |
| `s-t021-prefix` | `F7Q9` + `PRE00`–`PRE19` | 21 | 21 | sentinel | ascending by key |
| `s-t042-prefix` | `F7Q9` + `PRE00`–`PRE40` | 42 | 20, 22 | `PRE18`, sentinel | ascending by key |

In the duplicate controls, with a declared ordinal the saved index is collated,
unlike the FR-01C control: the newest of several equal keys is placed before the
older ones, so the index identifier order runs downward inside an equal run
while the physical rows stay in append order. In these measured controls equal
keys are kept as separate tuples; none is merged or dropped.

### Page chaining and allocation

The sorted profile has four routed groups at 101 tuples on page 7. The
102-record save has a fifth group and an appended new index page:

| Byte fact | 101 records | 102 records |
| --- | --- | --- |
| Index chain | `[7]`, `page_link(7) = FF8` | `[7, 8]`, `page_link(7) = 8`, `page_link(8) = FF8` |
| DATA chain | `[6]` | `[6]` |
| Extent marker | header word 8 = `FFF` | header word 9 = `FFF`, word 8 = `FF8` |
| New page content | absent | four ten-byte routes, then tuples from in-page offset 40 |
| Directory index token | `7` | `7` (chain head unchanged) |

The control's second index page appears at 165 tuples and the sorted profile's at
102, consistent with four groups per page and the saved group occupancies. The
page layout bytes are the same shape.

The DATA page is unaffected in this bracket: 102 eight-byte rows still fit one
DATA page, so the new page is page 8, immediately after the last existing page.

### Explicitly invoking Sort

The campaign tried to invoke Records → Sort on the unsorted profile so that the
command's effect would be separate from the declaration's effect. The dialog
opened natively, but no tested input path added a key to its Sort Order box:

| Trial | Attempt | Sort Order | Saved file |
| --- | --- | --- | --- |
| `p-sort-dialog` | open, then Escape | empty | unchanged, 21 records, no ordinal |
| `u-t021-sorted`, `u-t042-sorted` | click `Add to Sort` once | empty | unchanged, no ordinal |
| `u-t042-sorted2` | click field, click `Add to Sort` twice | empty | unchanged, no ordinal |
| `u-t042-sorted3` | focus `Add to Sort`, press Space | empty | unchanged, no ordinal |
| `p-sort-field` | Enter on the field, then the button | empty | unchanged, no ordinal |
| `p-sort-right` | Right arrow on the highlighted field | empty | unchanged, no ordinal |

The pattern is consistent: a first pointer click focuses a control and a second
click activates a **radio** (the Find operator responded that way), but the
dialog buttons did not activate from pointer or keyboard in this session. Enter
activates the default `OK`, which closes the dialog with an empty sort order.

**Measured:** opening Sort and confirming with an empty Sort Order changes
nothing; it adds no ordinal and does not re-chunk a 42-record table.
**Not measured:** the effect of a completed Sort on a key, because the campaign
could not add one. This is an input-path limitation, not a statement that Sort
does nothing. The earlier Corpus already records native Sort rewriting tuple
order in the CARMAINT form (`filer-lifecycle-20261129.md`); this campaign could
not repeat that path on QRECORD.

Two sessions aimed at Sort with eight Down presses opened **Find** instead
(`u-t021-sort`, `u-t042-sort`); their receipts therefore also serve as Find
cancellation controls: cancelling Find leaves the 21- and 42-record files
unchanged.

### Conditional Find

The Find Records dialog opens natively from Records → Find. With the qualified
pointer, two clicks on the `Equal` radio selected it (one click only focuses).
No tested path entered text into the predicate fields:

| Trial | Action | Observed |
| --- | --- | --- |
| `f-equal` | pointer selected `Equal`, clicked the value field, typed `R020` | operator selected; value box empty; `OK` closed the dialog; no match message |
| `p-find-tab` | Tab after selecting `Equal` | focus moved through buttons (`CLEAR` highlighted); value box received no text |
| `p-find-edit` | double-click the value field, type `R020` | value box empty; operator reverted to `None` |

No predicate was executed. The expected match for `Equal R020` on the 21-record
specimen is 1 of 21; that expectation is recorded, but the **actual selected
count is not reported** because the predicate could not be entered. The total
21 is the database count measured by Filer's own Count action in the same
sessions, not a Find result.

**Established:** the dialog and its operator list can be opened and selected
with the qualified pointer on this guest.
**Blocked:** text entry into the dialog's value fields. Conditional Find remains
unqualified, as the readiness matrix has recorded since 2026-11-29.

## Established, inferred and unmeasured

| Claim | Status |
| --- | --- |
| Declaring DATA sort ordinal `1` alone does not change saved group occupancy at 19, 20, 21, 40 or 41 | measured (`s-t019`…`s-t041`) |
| Saved layouts after 41 and 42 records are one group of 41, then groups of 20 and 22 | measured (`s-t041`, `s-t042`) |
| 20 retained, 21 moved and the new tuple added is the inferred account of the saved 42-record split | inferred; not directly observed |
| In `s-t042-dup` (`F7Q9` plus 41 `DUPL`), the saved layout is 21 and 21 | measured for that single case; no general equal-key split rule inferred |
| A finite route is the ten-byte prefix of the group's terminal tuple key | measured in every measured finite group |
| A finite group whose keys all share a prefix shortens the route | **unmeasured**: `s-t042-prefix` group 0 also contains `F7Q9` |
| The last populated group keeps the sentinel, even at 41 tuples | measured (`s-t061`, `s-t081`, `s-t101`) |
| A declared ordinal collates inserts; equal keys are ordered newest first | measured in the duplicate controls (`s-t042-dup`) |
| The sorted profile allocates its second index page at the 102nd tuple | measured (`s-t101`, `s-t102`) |
| A completed Sort on a key does not itself re-chunk the index | **unmeasured**: the key could not be added |
| The 20-tuple CARMAINT grouping is consistent with the same saved split-on-spill pattern | inferred from CARMAINT's declared `3, 1` ordinals and its 20-tuple groups; not re-measured |
| Other schemas, releases or insertion patterns use the same split point | unmeasured |
| Conditional Find selection and counts | **blocked** at predicate text entry |

## Writer and reader

The evidence supports **no writer extension**. The measured sorted file needs a
routed index whose split depends on collation and on which tuple the caller
asserts; the current writer cannot compare application collation, and it
already refuses a declared sort ordinal with `unsupported_layout` and a
key-routed group with `unsupported_index_state`. Both refusals now match the
measured behaviour instead of resting on an untested hypothesis.

The shared reader (`filer.parse_bytes`) accepts the four committed sorted
specimens: each has one index page, record IDs 16–97 and finite routes that
match the terminal tuple key prefix. The Preservation Workbench
(`deskmate-preserve`) also accepts all four as `filer-3.05-bounded-dmdb`; it
emits records in index order, with `filer_layout_opaque`, `filer_fields_untyped`
and `csv_text_safety_prefix` diagnostics rather than a refusal. The 102-record
trial is not committed because its two-page index is outside the shared reader's
one-page profile and its Count box was empty; the FR-01C 165-record specimen
also exceeds the reader's identifier bound. The campaign's bounded reader
describes those larger states.

The one code change is the requested FR-01C follow-up: `filer_writer._columns`
now refuses a DBCOLS descriptor that declares fewer than the five schema fields
it indexes, with the named code `unsupported_schema`, before it reads them. A
malformed-input regression test shortens the descriptor token to `04` and
asserts the named refusal.

## Cumulative accounting

The FR-01C receipts record 25 launches and 25 releases. Their 23 measured
sessions account for 2,385,740 ms and the two unsuccessful reopening attempts
for 60,373 ms each (120,746 ms), totaling 2,506,486 ms of recorded emulated
guest time. The attempts remain private and support no claim.

FR-01D recorded 1 readiness session (31,759 ms), 30 measured trial sessions
(2,962,024 ms) and 2 harness-failure sessions: 33 recorded launches and 33
releases in the campaign record, with 2,993,783 ms of recorded guest time (the
31 timed sessions including readiness). The two failed sessions' guest time is
unknown, not zero. All 33 recorded reservations were released; no reservation is
held.

Reconciled by unique reservation identity, the registry release log has **35
unique FR-01D release IDs**. The 33 recorded releases are:

- **32 receipt-backed IDs**: 30 measured session receipts with timing, the
  readiness receipt `res-9323b3426a9c` (31,759 ms), and the unmeasured
  `p-sort-field` harness-failure receipt `res-9e8167f67197` (guest time
  unknown, not zero).
- **1 recorded ID without a surviving timing receipt**:
  `res-4808fb980be9`, the failed first Find attempt; the registry release
  reason is `f-equal: harness IndexError after launch; verified shutdown`, and
  its guest time is unknown, not zero.

The remaining **two** registry release IDs are earlier overwritten launches
outside the recorded 33: `res-b71394722bc5` (`f-equal`) and
`res-fe19af772e2f` (`u-t042-sorted2`). Their timing receipts did not survive and
their guest time is unknown, not zero. The three IDs without a surviving timing
receipt are `res-4808fb980be9`, `res-b71394722bc5` and `res-fe19af772e2f`; the
overlap with the recorded 33 is only `res-4808fb980be9`, so **33 + 2 = 35 unique
IDs**. All 35 are recorded as released; none is held. The preserved receipts
verify the combined FR-01C + FR-01D figures: 25 + 33 = 58 recorded launches and
2,506,486 + 2,993,783 = 5,500,269 ms of recorded emulated guest time. The two
extra registry releases are not part of the 58 launches or the guest-time sum.

## Limitations

- One installation (DeskMate 3.05.00 on the Tandy 1000 RSX profile), one
  one-column `K` schema, one declared ordinal.
- Growth trials insert through the form; the saved split is observed after
  clean close, not an in-place update. The internal split algorithm is inferred.
- The sorted profile was produced by declaring the ordinal in the descriptor;
  it is a synthetic specimen, not a Form Setup-created schema.
- Wide rows, numeric schemas, deletion and multi-level sort ordinals were not
  exercised.
- Saved split states are observed at 42, 62, 82 and 102 tuples only; values
  between brackets are inferred from the saved result at each bracket.
- The `s-t042-prefix` finite group contains `F7Q9` as well as `PRE00`–`PRE18`,
  so route shortening for a group whose keys all share a prefix is unmeasured.
- Conditional Find is blocked at value entry; no match count was observed.
- Sort could not be completed; the campaign measures only the empty-order
  confirmation.
- Two harness failures stopped before their action lists ran: one unknown
  action name (`pointer-double`), whose process did not exit on the graceful
  request and was force-terminated after a late exit and verified gone, and one
  action list that never ran. Both guest times are unknown, not zero. The
  registry records both releases and holds nothing. Three registry release IDs
  have no surviving timing receipt (`res-4808fb980be9`, `res-b71394722bc5`,
  `res-fe19af772e2f`); their guest time is unknown, not zero.
- The 102-record trial's `Records → Count` message box rendered empty, so 102 is
  a structural count only; the 42-, 82-, 21- and 42-key control counts were read
  from the native message and agree with the saved bytes.

## Evidence and publication

| Item | Location |
| --- | --- |
| Sanitized campaign evidence | [`docs/evidence/fr01d-index-allocation-20261214.json`](../evidence/fr01d-index-allocation-20261214.json) |
| Published native saves | `tests/fixtures/application-generated/filer/qrecord-sorted-*20261214.fil` |
| Manifest entries | [`tests/fixtures/application-generated/manifest.json`](../../tests/fixtures/application-generated/manifest.json) |
| Published captures | `website/src/assets/reference/format-fr01d/` |
| Private receipts, captures, candidates and extracts | `local-results/fr01d/` — outside Git |
| Readiness receipt | `local-results/fr01d/native/preflight/mouse-readiness.json` (private), sanitized copy beside it |

The published saves are synthetic-data fixtures that native Filer produced from
a tool-generated QRECORD schema. They are published under the standing
synthetic-research grant with size, SHA-256, parent digest, generation command,
native count observation and structural summary. Guest disks and private
receipts stay outside Git. The captures are ordinary documentary screenshots of
Filer's own dialogs with synthetic test data, published under the 2026-11-21
documentary-image authorization.

## Reproduction

```sh
PYTHONPATH=src python -m unittest discover -s tests/portable -p test_filer_writer.py
PYTHONPATH=src python -m unittest discover -s tests/portable -p test_filer_sorted_profile.py
PYTHONPATH=src python experiments/fr01d-filer-index-allocation/profiles.py /tmp/sorted.fil
PYTHONPATH=src python experiments/fr01c-filer-index-boundaries/structure.py <file.fil>
python tools/verify_format_readiness.py
python tools/audit_repository.py
# With the private lab, a readiness receipt and a reservation:
#   python experiments/fr01d-filer-index-allocation/preflight.py --controller <id> --token-file <path>
#   python experiments/fr01d-filer-index-allocation/run_trial.py s-t042 \
#       --preflight local-results/fr01d/native/preflight/mouse-readiness.json \
#       --controller <id> --token-file <path>
#   # The launcher shows a visible window by default; add --headless to hide it.
```
