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

## Answer in one paragraph

Declaring a DATA sort ordinal does **not**, by itself, cause the 20-tuple
grouping. A one-record QRECORD whose DATA descriptor declares sort ordinal `1`
and which differs from the FR-01C control in no other byte fills one group to
19, 20, 21, 40 and 41 tuples exactly as the control does. The 20-tuple figure
appears only when a **full 41-slot group must spill**: native Filer then splits
the filled group at 20 tuples, leaves 21 in it, moves the remaining 21 to the
next group and adds the new tuple there, so 42 records save as groups of 20 and
22. Every further spill repeats that split (62 records: 20, 20, 22; 82: 20, 20,
20, 22). A finite routing key is the exact ten-byte native prefix of the group's
terminal tuple key; the last populated group keeps the sentinel. Because four
routed groups now fill a page at 101 tuples, the sorted profile allocates its
second index page at the **102nd** tuple, not the control's 165th. The 20-tuple
chunking in CARMAINT is therefore a split-on-spill policy of routed groups, not
a 20-tuple chunk size and not a consequence of the descriptor token alone.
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
| Sessions | 1 readiness session, 30 measured trial sessions, 2 harness-failure sessions (one of them the superseded first Find session); 33 launches, 33 releases, 0 held reservations |

Every trial cloned the same base, re-proved the resident diagnostic inside the
guest before Filer started, and ended with a verified shutdown and a released
reservation.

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

The 19/20/21 and 40/41 brackets are identical to FR-01C: one open group holds
all of them and nothing is redistributed at 20. The first difference appears at
42, where the full 41-slot group splits.

![Native Filer reports 42 records](/assets/reference/format-fr01d/ui.filer.fr01d-42-record-count.png)

*Native Filer 3.05, trial `s-t042`, 2026-12-14. The message reads "42 records
are selected out of the 42 in the file". The saved file holds 20 tuples in group
0 and 22 in group 1, and group 0 carries the finite route `R034`.*

![Native Filer reports 82 records](/assets/reference/format-fr01d/ui.filer.fr01d-82-record-count.png)

*Native Filer 3.05, trial `s-t082`, 2026-12-14. The message reads "82 records are
selected out of the 82 in the file". Three splits have produced groups of 20,
20, 20 and 22 on one index page, with routes `R034`, `R054` and `R074`.*

### The split, not a chunk size, produces 20

At 41 records group 0 holds 41 tuples and its route is still the sentinel. The
42nd insert finds the group full and rebuilds it:

| Fact | Value |
| --- | --- |
| Group 0 after the split | 20 tuples, route `R034` |
| Group 1 after the split | 22 tuples, route sentinel |
| The 41 tuples before the insert | 20 stay in group 0, 21 move to group 1 |
| The 42nd tuple | appended to group 1, making 22 |
| Next split | at 62 records: group 1 is full at 41, so 20 stay and 21 move to group 2 |

The split point is the tuple count, not a key value: with 42 identical keys the
groups were 21 and 21 (`s-t042-dup`), because the new tuple belongs inside the
equal run and the median falls between 21 and 21. With 42 distinct keys the
groups are 20 and 22, because the new key belongs after the run and the 41
existing tuples split at 20.

**Measured:** a full 41-slot routed group splits at 20 tuples when it spills.
**Not measured:** whether any other Filer release, schema or insertion pattern
moves that split point.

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

The route is not a shorter common prefix. In `s-t042-prefix` the 42 keys are
`F7Q9` and `PRE00`–`PRE39`, so all 20 tuples of group 0 share `PRE`; the route
still carries the whole terminal key `PRE18`, not `PRE`. The last populated
group always keeps the sentinel, including when it holds 41 tuples
(`s-t061`, `s-t081`, `s-t101`).

### Duplicate keys and equal-key ordering

| Trial | Keys | Records | Groups | Route | Index identifier order |
| --- | --- | ---: | --- | --- | --- |
| `s-t021-dup` | `F7Q9` + 20 × `DUPL` | 21 | 21 | sentinel | descending inside the equal run, `F7Q9` last |
| `s-t042-dup` | `F7Q9` + 41 × `DUPL` | 42 | 21, 21 | `DUPL`, sentinel | descending inside the equal run, `F7Q9` last |
| `s-t021-prefix` | `F7Q9` + `PRE00`–`PRE19` | 21 | 21 | sentinel | ascending by key |
| `s-t042-prefix` | `F7Q9` + `PRE00`–`PRE39` | 42 | 20, 22 | `PRE18`, sentinel | ascending by key |

With a declared ordinal the index is collated, unlike the FR-01C control: the
newest of several equal keys is placed before the older ones, so the index
identifier order runs downward inside an equal run while the physical rows stay
in append order. Equal keys are kept as separate tuples; none is merged or
dropped.

### Page chaining and allocation

The sorted profile reaches four routed groups at 101 tuples on page 7. The
102nd tuple opens a fifth group, and the save appends a new index page:

| Byte fact | 101 records | 102 records |
| --- | --- | --- |
| Index chain | `[7]`, `page_link(7) = FF8` | `[7, 8]`, `page_link(7) = 8`, `page_link(8) = FF8` |
| DATA chain | `[6]` | `[6]` |
| Extent marker | header word 8 = `FFF` | header word 9 = `FFF`, word 8 = `FF8` |
| New page content | absent | four ten-byte routes, then tuples from in-page offset 40 |
| Directory index token | `7` | `7` (chain head unchanged) |

The control's page boundary is 165 tuples because its groups fill to 41; the
sorted profile's is 102 because every non-last group holds 20 after a split.
Both boundaries follow from the group-fill rule; the page layout bytes are the
same shape.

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
| Declaring DATA sort ordinal `1` alone does not change group fill at 19, 20, 21, 40 or 41 | measured (`s-t019`…`s-t041`) |
| A full routed group splits at 20 when it spills; the new tuple joins the moved 21 | measured (`s-t041`, `s-t042`, `s-t061`, `s-t062`) |
| Equal keys split at the median of the run (21/21 at 42 records) | measured (`s-t042-dup`) |
| A finite route is the ten-byte prefix of the group's terminal tuple key | measured in every finite group |
| A shared key prefix does not shorten the route | measured (`s-t042-prefix`) |
| The last populated group keeps the sentinel, even at 41 tuples | measured (`s-t061`, `s-t081`, `s-t101`) |
| A declared ordinal collates inserts; equal keys are ordered newest first | measured (`s-t042-dup`) |
| The sorted profile allocates its second index page at the 102nd tuple | measured (`s-t101`, `s-t102`) |
| A completed Sort on a key does not itself re-chunk the index | **unmeasured**: the key could not be added |
| The 20-tuple CARMAINT grouping is the same split-on-spill policy | inferred from CARMAINT's declared `3, 1` ordinals and its 20-tuple groups; not re-measured |
| Other schemas, releases or insertion patterns use the same split point | unmeasured |
| Conditional Find selection and counts | **blocked** at predicate text entry |

## Writer and reader

The evidence supports **no writer extension**. The measured sorted file needs a
routed index whose split depends on collation and on which tuple the caller
asserts; the current writer cannot compare application collation, and it
already refuses a declared sort ordinal with `unsupported_layout` and a
key-routed group with `unsupported_index_state`. Both refusals now match the
measured behaviour instead of resting on an untested hypothesis.

The shared reader still refuses this profile for the reasons FR-01C recorded
(identifiers above 127, chained indexes); the campaign's bounded reader
describes it.

The one code change is the requested FR-01C follow-up: `filer_writer._columns`
now refuses a DBCOLS descriptor that declares fewer than the five schema fields
it indexes, with the named code `unsupported_schema`, before it reads them. A
malformed-input regression test shortens the descriptor token to `04` and
asserts the named refusal.

## Cumulative accounting

The FR-01C receipts recorded 25 launches and 25 releases but their evidence
totals counted only the 23 sessions used as evidence. The campaign evidence and
the FR-01C report now reconcile the two figures: 23 measured sessions at
2,385,740 ms plus the two unsuccessful reopening attempts at 60,373 ms each
(120,746 ms) total 2,506,486 ms of emulated guest time. The attempts remain
private and support no claim.

FR-01D itself ran 1 readiness session (31,759 ms), 30 measured trial sessions
and 2 harness-failure sessions. The measured sessions total 2,962,024 ms, so 31
sessions with recorded time account for 2,993,783 ms. The two failures stopped
at their harness errors and their guest time is not recorded. All 33 launches
were released; no reservation is held.

## Limitations

- One installation (DeskMate 3.05.00 on the Tandy 1000 RSX profile), one
  one-column `K` schema, one declared ordinal.
- Growth trials insert through the form; the split is measured on a rebuild at
  close after each insert, not on an in-place update.
- The sorted profile was produced by declaring the ordinal in the descriptor;
  it is a synthetic specimen, not a Form Setup-created schema.
- Wide rows, numeric schemas, deletion and multi-level sort ordinals were not
  exercised.
- The split rule is measured at 42, 62, 82 and 102 tuples only; the values
  between brackets are inferred from the saved result at each bracket.
- Conditional Find is blocked at value entry; no match count was observed.
- Sort could not be completed; the campaign measures only the empty-order
  confirmation.
- Two harness failures stopped before their action lists ran: one unknown
action name (`pointer-double`), whose process did not exit on the graceful
request and was terminated, and one action list that never ran. The registry
records both releases and holds nothing.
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
