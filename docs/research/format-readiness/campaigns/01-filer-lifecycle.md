# FR-01: Filer and Form Setup unresolved lifecycle boundaries and bounded writer

Status: **executed 2026-11-29** by `format-FR01-filer-lifecycle` (Freebuff).
Results, byte tables, the shared-database comparison surface and the remaining
blockers are in [the lifecycle report](../../filer-lifecycle-20261129.md) with
its [sanitized evidence](../../../evidence/fr01-filer-lifecycle-20261129.json).
Two controls were blocked and one was not executed; both are recorded rather
than inferred. This document remains the specification, not the result. The
2026-11-29 review correction pinned the writer to its measured profile and
published eleven example-derived specimens; both are recorded in the report.

Matrix campaign: `fr01-filer-lifecycle`. Readiness rows:
`filer.030500`, `dmdb.shared-framing`.

## Objective and scope

Extend the already measured Filer lifecycle to the boundaries that block a
writer: whether a nonterminal record growth reaches disk before close, how a
distinct sort key orders the index, whether a conditional Find executes, how a
middle-row update and deletion behave, when DATA or the index grows a page, how
a freed hole is reused, and whether a bounded tool-built record is accepted
natively. The deliverable is a measured allocator and ordering statement plus,
only if the boundaries are unambiguous, a bounded writer for one explicit
schema with published rejection rules.

Out of scope: repeating the F00–F07, CARMAINT, pressure, QRECORD or HU002
experiments; enabling or printing reports
([#54](https://github.com/smartyhall/deskmate-formats/issues/54)); repairing
damaged databases; widening the shared parser's default profile; reinstalling
the application or the guest.

## Completed evidence — start here, do not repeat

- [Native Filer records and forms](../../filer-native-20261117.md) records the
  work this campaign extends:
  - **F00** no-edit open/menu/exit with the whole extracted disk matching its
    input.
  - **F01–F07** on independent clones: insertion (29 byte positions, DATA count
    1, next-ID-like token 17, index tuple `(8,0,16)`, row at `0x2000`), a
    second record appended at `0x2018` while ID 16 stayed exact, a same-length
    replacement changing only `0x2025`, terminal growth preserving both IDs and
    locators, a nonterminal growth moving the first row and reassigning both
    IDs, deletion of the last physical row (byte-identical to F01), deletion of
    the first (ALFA2 moved `0x2018`/17 → `0x2000`/16, zero-filled tail, no `44`
    retired row), and a first-row growth with a five-byte size increase.
  - **Pressure**: P01–P05, rows 210 bytes apart, fifth at `0x3800` on appended
    page 14 with ID 22; DATA chain `8 → 14`; the original index on page 9
    resolves all seven live rows.
  - **Sort**: Records → Sort, Clear, Serviced by as sole key. The directory key
    changed to `4` at `0x48C`, `0x48E` and `0x48F`; the index order did not
    change because BAY2 already sorted before SHOP7Q9. The shorter descriptor
    left stale `02 03` and the strict shared parser rejects that native variant.
  - **Find**: the dialog opened, the operator could not be set by the recorded
    keyboard sequence, and the trial established availability and cancellation
    only.
  - **Metadata scope**: DBCOLS, LAYOUTS and GRAPHICS pages stayed byte-identical
    through every recorded edit, deletion, order change and growth.
- [Independent native schema](../../filer-native-20261117.md#independent-native-schema-and-reader):
  `DESK FORMSET` created `QRECORD.FIL`; Field → Add plus two Down and five
  Right presses opened a six-column by three-row rectangle; the field FTXT_A
  became a width-22 K column with default text, no outline and top labels.
  Filer then opened the form, accepted F7Q9, and saved it. The empty and
  one-record files are committed at
  `tests/fixtures/application-generated/filer/qrecord-empty.fil` and
  `qrecord-one.fil`; the reader accepts both.
- [Historical Utility Qualification 002](../../historical-utility-qualification-002.md)
  adds four committed native Filer specimens — `hu002-form`, `hu002-unsorted`
  (eight records), `hu002-sorted` (ITEM_CODE as sole key, all row addresses and
  identifiers preserved), and `hu002-churn` (ALPHA deleted, GOLF inserted;
  MIKE moved `0x183C`/18 → `0x1825`/17 and reused ALPHA's ID; GOLF took 23,
  formerly FOXTROT's). Its DATA chain grew 6 → 8 with the index on page 7.
- The same campaign qualified **DBrepair** as a behavioural oracle on two
  healthy controls and six separate single-defect inputs, and preserved three
  output fixtures plus the sorted control. See *Native utilities* below.
- [F00–F02 reconnaissance](../../filer-f00-f02.md) is the unfinished 2026-11-01
  plan written before Filer had been launched. It is retained as history. Its
  F01/F02 labels were reused by the completed series; it is **not** a current
  description of missing work and must not be executed again.
- [Shared graphics evidence](../../graphics-native-20261117.md): Filer card and
  report GRAPHICS chunks decode as graphics forms; G18 has 36 lines from a
  multi-chunk stream.
- Committed fixtures: `tests/fixtures/application-generated/filer/` (including
  `qrecord-dbrepair-20261127.fil` and `qrecord-index-defect-20261127.fil`) and
  `tests/fixtures/application-generated/manifest.json`.

What remains genuinely open is therefore narrow: pre-close write timing,
reversing order, a valid Find predicate, middle-row update and deletion,
page/index allocation thresholds, hole reuse, and the writer acceptance test.
Encoded GRAPHICS and LAYOUTS TYPE semantics are separate open questions and are
not prerequisites for the allocator statement.

## Unresolved questions

1. After a nonterminal growth, is the rewritten row already on disk before the
   form closes, or only at clean exit? F04 and F07 are closed results only.
2. Sorting on Car instead of Serviced by should reverse ZULU7Q9 and ALFA2. Does
   the index tuple order reverse while the physical rows stay appended?
3. Which sort descriptor is canonical? The measured shorter descriptor leaves
   old bytes after the new directory marker and the strict parser rejects it.
4. With a valid operator (for example Car equals ZULU7Q9), does Find select the
   matching index entry and row, and does it write anything?
5. Does growing a middle row preserve its locator and ID, unlike F07's
   first-row growth?
6. Does deleting a middle row compact only rows after it, and which IDs are
   reassigned?
7. At what live-row or byte boundary does DATA append a page, and at what point
   does the index need a second page? CARMAINT, QRECORD, HU002 and the pressure
   series used one index page each.
8. After a deletion, does an insertion reuse the freed span for a same-length
   row, a shorter row, or a longer row, and what next ID is assigned?
9. Can a tool-built one-record file pass native open, Records → Count and a
   clean save, and which profiles must it refuse?
10. What do the LAYOUTS TYPE codes and the GRAPHICS payload actually encode?

## Required environment and media

- 86Box automation build with the pinned Tandy 1000 RSX profile and DOS 5.00,
  as recorded in `docs/ecosystem/application-library-registry.json`.
- A disposable clone carrying the existing F00 baseline and the committed
  QRECORD and HU002 fixtures. Do not mount original media writable.
- A notarized DBrepair input set regenerated from `hu002-sorted.fil` with
  `tools/experimental/historical_utility_002_defects.py` if a fresh oracle run
  is needed. The committed outputs are sufficient for comparison otherwise.
- Commercial media and installed trees stay private.

## Private evidence locators

The F00 baseline, run copies, manifests and the preserved CARMAINT tree are in
the campaign's private laboratory storage. Record their identities in the
campaign receipt; do not publish paths.

## Controlled specimen matrix

Every row starts from a named committed parent on a fresh clone. No row depends
on the previous output except where stated.

| ID | Operation | Changed variable | Parent |
| --- | --- | --- | --- |
| G10 | Reopen F04 and F07, read rows, counters and index, exit without edit | nothing | committed F04/F07 |
| G11 | Grow a nonterminal field, stop the disk before closing, extract | write timing | F04 clone |
| G12 | Sort by Car as sole key, confirm, close | sort key | F02 clone |
| G13 | Find with Car equals ZULU7Q9 on two records | predicate present | F02 clone |
| G14 | Find with a predicate that matches nothing, then cancel | result set | F02 clone |
| G15 | Extend the middle record of a three-row set by three characters | row position | new three-row clone |
| G16 | Delete the middle record of a three-row set | row position | new three-row clone |
| G17 | Add records until DATA appends a page; record the threshold | capacity | F04 family |
| G18 | Delete a middle row, then insert a same-length row | hole reuse | new clone |
| G19 | Delete the same row, then insert a row 40 bytes longer | size boundary | new clone |
| G20 | Add records until the index needs a second page, or record the stop | index capacity | F04 family |
| G21 | Reopen a tool-built one-record candidate, Count, save, reopen | acceptance | G13/QREGORD profile |
| G22 | DESK FORMSET creates a second schema with one numeric field | schema repeatability | empty clone |

For G11, the pre-close snapshot is the experiment: stop the emulator or detach
the disk while the form is still open, before any Escape or close, extract a
copy, and then let the same session close normally and extract again. If the
stop facility cannot be shown not to change the guest's state, record G11 as
blocked rather than inferring write timing from closed files.

## Native interaction procedures

Established and to be reused verbatim:

- `DESK FORMSET` from the desktop offers to create a file; accepting and typing
  a basename creates `<name>.FIL`. Field → Add, two Down and five Right presses,
  then Enter opens Data Field Definition. Escape to DOS persists the empty file.
- Filer opens a form through its file list. Ctrl+A adds, Tab moves between
  fields, Escape returns to DOS and persists a dirty record, Ctrl+D deletes
  after one confirmed OK.
- Records → Sort opens the sort dialog; Clear removes keys, a key is added from
  the field list, and confirm closes. Records → Count reports selected and
  total.
- Records → Find opens the Find Records dialog. The recorded keyboard sequence
  reached the dialog but could not set the operator; the operator control must
  be captured before use. If it cannot be set through a qualified input path,
  record that and stop G13/G14 rather than fabricating a predicate.
- Records → Print and Copy were observed in menus but are out of scope.

Guest control uses only the authenticated loopback socket. Screenshots are
documentary evidence, not the measurement.

## Expected evidence artifacts

- Before and after hashes for every file in the disposable tree, with
  timestamp-only changes separated from content changes.
- Pre-close and post-close extracts for G11, with the session receipt.
- Exact application-written databases for G15–G20 and G22, byte-for-byte.
- Index tuple dumps and directory-ordinal tables for G12.
- Screen captures of the Find dialog, the sort dialog and the Count result.
- Offline byte-difference tables naming every changed region.
- A launch receipt and an emulated-time receipt per session.

## Binary comparison strategy

1. Dump each 1,024-byte page and label directory, schema, index and data pages.
2. G11: compare the pre-close extract with the post-close extract and with F04;
   separate header counters from row bytes and page-chain bytes.
3. G12: compare index tuple order, directory key and ordinals; physical row
   addresses and IDs must be unchanged.
4. G13/G14: hash the file before and after Find. A selection should not write;
   any write is a separate finding.
5. G15/G16: compare locator, ID, index entry, rows after the edited row and the
   counters.
6. G17/G20: locate the appended page, its chain entry, the ID of the first row
   on it, and whether the index page changed.
7. G18/G19: compare the inserted row address with the deleted span and the
   next-ID token.
8. G21: compare the candidate with `qrecord-one.fil`, run the independent
   reader, then native open, Count and save.

## Static analysis targets

- `FILER.PDM` (3.05, SHA-256 `5c62bfcf9676...` per
  `docs/research/sdk-source-identities.md`) for the schema creation and record
  operation call sites.
- DMDB binding sequence recorded in
  [database-call-review](../../database-call-review.md).
- `DMMDSERI`/DMMDB resource identities.
- Use `tools/inspect_dosimage.py` coordinate conversions; do not treat a
  synthetic analysis address as a guest address.

## Native utilities — qualified oracles, with limits

`DBrepair` is **qualified** for the Filer corpus, not merely retained. Two
healthy controls and six separate single-defect inputs passed through the same
native module; every OLD backup matched its input, all eight outputs were
cold-opened and checked with Records → Count, and a second extraction matched
all sixteen files byte-for-byte. Wrong locator, wrong index ID, missing index
entry and wrong directory count were restored byte-exactly; the disconnected
DATA page lost DELTA, ECHO and FOXTROT (count 5); the damaged row terminator
lost FOXTROT but reported 9,216 recovered and 0 unrecovered bytes, so its byte
accounting is not a record count.

Use DBrepair only as an oracle **after** the primary native result is preserved:
feed it a copy of a measured malformed input, compare its repair with the
native reopen, and never give it the only copy. The committed
`hu002-dbrepair-*.fil` outputs and `qrecord-dbrepair-20261127.fil` are the
reference set.

`Fil2dbf` 0.1 is **not qualified**: its native run reached Select Table for
MIXED.FIL with DATA visible and unselected, and no completed export or
standalone comparison exists. Do not present it as a converter or a write
oracle; its remaining qualification is separate work.

## Portable implementation and test goals

- A read-only `filer` schema summary that names the LAYOUTS columns confirmed
  by QRECORD and HU002, retaining every unknown column as raw bytes.
- Regression tests over every committed Filer fixture, including the DBrepair
  outputs and the shorter sort descriptor, which must be classified as either a
  named narrow profile or an explicit rejection.
- A writer only if G11–G20 give one unambiguous allocator rule. It must be
  opt-in, hash-pinned to a measured source, and reject multi-index-page,
  multi-DATA-page, GRAPHICS-bearing and sort-descriptor variants it has not
  measured.
- No change to the accepted DMDB profiles without evidence.

## Success criteria

- G11 states whether a nonterminal growth is on disk before close.
- G12 establishes distinct-key ordering and whether it reverses the index.
- G13/G14 establish the conditional Find result and whether Find writes.
- G15/G16 classify middle-row update and deletion, naming locators and IDs.
- G17/G20 give at least one measured page-allocation threshold and state
  whether the index stayed on one page.
- G18/G19 classify hole reuse for equal, shorter and longer rows.
- G21 either passes native open, Count and save, or gives the exact rejection.
- G22 confirms that a second schema is created by DESK FORMSET, not by Filer.

## Negative controls

- G10 no-edit reopen and exit; any content change must be explained.
- A sort dialog opened and cancelled without confirm.
- A Find dialog opened and cancelled without selecting a record.
- A DBrepair healthy control on an undamaged copy, which must equal its input.
- An edit abandoned before save, with the discard prompt captured.
- An offline re-read of the unchanged parent after each session.

## Failure and stopping conditions

Stop and preserve state on: an unexpected overwrite or destructive prompt; an
unidentified open database; a save whose result cannot be established; a
pre-close extract whose provenance is uncertain; more than one file changed
beyond the database and configuration; or any sign that the original F00 tree
was mounted writable. An ambiguous save is never replayed with a new ID.

Do not proceed to G21 until G12–G20 are internally consistent on two
independent clones.

## Publication and licensing

Application-created synthetic databases are eligible for publication under the
standing synthetic-research grant: run the repository audit, record SHA-256 and
provenance, and add REUSE sidecars. Do not publish commercial media, installed
program trees, raw captures or private paths. Documentary screenshots follow
the standing documentary-image rules.

## Resource ownership and isolation

One exclusive 86Box instance and one automation socket. A separate worktree and
branch (`<provider>/format-FR01-filer-lifecycle`). Ghidra work uses its own
project directory and must not hold the guest's files open. Do not take over
another campaign's emulator; release the guest and record disposition at
handoff.

## Deliverables

1. A dated research report with the matrix results and byte tables, explicitly
   referencing the completed F00–F07, QRECORD and HU002 evidence it extends.
2. Exact native databases for each accepted row, committed where eligible.
3. A one-page Filer lifecycle statement: pre-close timing, ordering, query
   behaviour, update and deletion policy, allocation thresholds, hole reuse and
   remaining unknowns.
4. Bounded reader tests and, only if earned, a writer with explicit rejection
   rules.
5. A sanitized usage receipt and a handoff record naming the exact head.
