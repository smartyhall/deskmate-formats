# FR-08: Calendar deletion, reuse and non-ordinary event encodings

Status: **proposed, not authorized**. Planning document only.

Matrix campaign: `fr08-calendar-lifecycle`. Readiness rows:
`calendar.personal.030500`, `dmdb.shared-framing`.

## Objective and scope

Close the largest remaining gaps in the project's most mature database
writer: deletion and space reclamation, index growth, and the encodings for
alarms beyond the measured on/off pair, reminders and annual occasions. Also
complete native acceptance of the existing 61-appointment, 30-date multipage
candidate.

Out of scope: arbitrary time codecs, third and later calendars, and editing
the production writer's default profile.

## Existing evidence

- [Native save/reopen](../../calendar-native-save-20261117.md):
  61-appointment month, one same-length edit, exact saved file, read-only
  reopen.
- [Writer maintenance](../../calendar-writer-maintenance-20261117.md):
  same-length replacement and 59/61-event first-group normalization.
- [Index trigger](../../calendar-index-trigger-20261117.md): clean
  close rewrites the PERSONAL index page; `41→20+21` and `[41,19]→[20,21,19]`.
- E15–E19 experiments in `docs/experiments/`; [DMDB allocator](../../dmdb-page-allocator.md).
- [30-day candidate and guide](../../calendar-30-day-native-acceptance.md).
- Committed fixtures: `tests/fixtures/application-generated/calendar/`.
- Source: `src/deskmate_formats/calendar/`.
- Open issues [#71](https://github.com/smartyhall/deskmate-formats/issues/71),
  [#81](https://github.com/smartyhall/deskmate-formats/issues/81),
  [#69](https://github.com/smartyhall/deskmate-formats/issues/69).

## Unresolved questions

1. On deletion, does the index drop the row and leave a retired record? Which
   byte prefix marks it?
2. Is the next ID reused after deletion?
3. When does a new page get allocated instead of reusing a retired hole?
4. Does the index split again beyond the measured `[20,21,21]` state?
5. What bytes encode an alarm time or offset, a reminder, and an annual
   occasion?
6. Does the 30-day multipage candidate open correctly on all listed dates and
   survive one native save?
7. Does a second calendar's index behave identically?

## Required environment and media

- Pinned 86Box build with the 3.05 installation and the private E02 source.
- A disposable clone per trial; the published month file is the seed for the
  deletion series.
- The 30-day candidate is already committed; do not regenerate it during a
  native session.

## Private evidence locators

E15–E19 journals, the E02 source and the original session captures are private;
public hashes are in the reports and fixtures.

## Controlled specimen matrix

| ID | Operation | Changed variable |
| --- | --- | --- |
| K10 | Open the month file and exit without save | nothing |
| K11 | Delete one selected appointment and exit | deletion |
| K12 | Delete a second, different appointment | one row |
| K13 | Delete then add one appointment | reuse |
| K14 | Add an appointment that forces a new page | capacity |
| K15 | Add a quarter-hour alarm (23:45) | one time |
| K16 | Add an appointment with a reminder | one feature |
| K17 | Add an annual occasion | one record type |
| K18 | Add two alarms with different offsets | one field |
| K19 | Open the committed 30-day candidate, review, save once | multipage |
| K20 | Add an event to SECOND and save | second calendar |

Each row starts from a fresh clone of K10's verified source unless the row
explicitly says otherwise.

## Native interaction procedures

Established: the month file opens through the Calendar file selection; Add and
Change dialogs accept quarter-hour times; save is explicit; a separate read-only
reopen verifies display; a no-edit open/close rewrites only the PERSONAL index
page. Capture the dialog labels for reminder and annual types before entering
data; those controls have not been exercised.

## Expected evidence artifacts

- Exact native `.CLN` per trial with full installed-tree hashes.
- A row-level table: record address, ID, index entry, count, prefix byte.
- For K15–K18, the raw field bytes with the unsupported-value report.
- For K19, a per-date screenshot inventory as required by the acceptance guide.

## Binary comparison strategy

1. K10 establishes the no-edit rewrite baseline.
2. K11–K12 diff only the index page, the deleted row and counters.
3. K13–K14 compare free-space use and page allocation with E16–E19.
4. K15–K18 compare raw field bytes only; do not infer semantics from the
   visible dialog alone.
5. K19 compares the saved multipage candidate with the published candidate and
   records every byte the application changes.
6. K20 compares the SECOND index with PERSONAL at the same event count.

## Static analysis targets

- The DMDB binding and `UPDATE_ROW` on table close described in the index-trigger
  report; issue #25 remains the unresolved dispatch edge.
- Allocator analysis in the DMDB report.
- Static work is supporting evidence; the native trials decide.

## Native utilities

`DBrepair` is qualified on Filer specimens for two healthy controls and six
single-defect inputs, not on Calendar. It may be offered a copied, deliberately
damaged Calendar file **after** the primary results are preserved, as an oracle
comparison; never let it touch the only copy, and do not assume its Filer
recovery behaviour transfers.

## Portable implementation and test goals

- Extend `calendar.maintenance` only to the deletion and alarm profiles that
  K11–K18 measure.
- Add exact tests for the new fixtures and rejection tests for unmeasured
  layouts.
- Keep the default profile unchanged.
- No general allocator claim from a single page allocation.

## Success criteria

- The deletion policy and next-ID rule are stated with evidence.
- Page allocation versus reuse has at least one matched control.
- At least one non-ordinary event type has a raw field map.
- The 30-day candidate either passes native review and save or has a specific,
  reproducible failure.

## Negative controls

- K10 no-edit open/close.
- A deletion cancelled before OK.
- A save abandoned at the prompt.
- An offline re-read of the seed.
- K19 without an edit, to separate open from save effects.

## Failure and stopping conditions

Stop on: an ambiguous save; an unexpected prompt; a file change outside
`PERSONAL.CLN` and the desktop configuration; or a date whose displayed values
do not match the candidate. Do not retry a failed deletion with a new file
lineage without preserving the first result.

## Publication and licensing

Native synthetic `.CLN` files are eligible under the standing synthetic grant.
Private journal material, E02 and raw captures stay private. The 30-day
candidate's publication status is unchanged by this campaign.

## Resource ownership and isolation

One exclusive guest and socket. The allocator and static arms may run in
parallel offline with their own Ghidra project and must not open the guest's
files.

## Deliverables

1. Native report with K10–K20 results and byte tables.
2. Committed fixtures for accepted new profiles.
3. Bounded maintenance extensions and tests.
4. An updated `calendar.personal.030500` readiness statement and a decision on
   the general allocator question.
