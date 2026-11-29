# FR-02: Address Book multicontact insertion and field updates

Status: **proposed, not authorized**. Planning document only.

Matrix campaign: `fr02-addressbook-multicontact`. Readiness row:
`addressbook.personal.030500`.

## Objective and scope

Convert the existing exact-source, one-pair writer into a general, bounded
Address Book writer by measuring insertion order, index maintenance, in-place
field updates and deletion for ordinary ASCII contacts. Deliver a writer that
reproduces a controlled native sequence exactly, or a documented reason why it
cannot.

Out of scope: non-ASCII and international collation, desktop configuration
changes, the print path, and the Filer/Calendar databases.

## Existing evidence

- [Address Book codec](../../addressbook-codec.md): ten-page
  10,240-byte profile, sixteen preserved fields, four exposed meanings.
- [Two-contact native checkpoint](../../addressbook-two-contact-native-20261117.md):
  ZULU ALPHA / 555-0100 appended at `0x103D` (ID 17) but sorted ahead of
  USER A; the exact native file and the independent replica match byte for
  byte; the repository also holds the read-only reopen receipt.
- [Phase I](../../addressbook-phase1.md) and
  [Phase II](../../addressbook-phase2.md): individual field
  differentials A00–A04.
- Committed fixture:
  `tests/fixtures/application-generated/addressbook/native-two-contact-20261117.adr`.
- Source: `src/deskmate_formats/addressbook/` including
  `experimental_second.py`; open issue
  [#70](https://github.com/smartyhall/deskmate-formats/issues/70).

## Unresolved questions

1. Is a third contact appended physically and inserted by index like the
   second?
2. How are tie-breaks ordered (same last name, then first name)?
3. Does the index split, grow or rebalance as contacts accumulate?
4. Which counters change and by how much per inserted row?
5. Do in-place edits of one field preserve row address, ID and index entry?
6. What does deletion write, and is the next ID reused?
7. Are all sixteen fields fixed-length and byte-aligned for ordinary ASCII?
8. Does the application normalize case, spaces or phone punctuation on save?

## Required environment and media

- Pinned 86Box automation build and Tandy 1000 RSX DOS 5.00 profile.
- A disposable clone holding the published **tool-reconstructed** A01 seed
  (the original A01 archive is unavailable) and the native two-contact file.
- The owner's private native pair is the comparison oracle.

## Private evidence locators

The original A01 and the native saved pair are in the campaign's private
storage. Their public hashes are in the reports and fixtures; paths are not
published.

## Controlled specimen matrix

| ID | Operation | Changed variable | Held constant |
| --- | --- | --- | --- |
| B10 | Open the native two-contact file, select each contact, exit without save | selection only | file, no edit |
| B11 | Insert a third contact with a distinct surname | one row | file lineage, field values |
| B12 | Insert a contact whose surname ties B11 but first name sorts earlier | collation | field layout |
| B13 | Insert a contact whose surname ties B11 but first name sorts later | collation | field layout |
| B14 | Change only the first name of the second contact | one field | row, other contacts |
| B15 | Change only the city | one field | row, other contacts |
| B16 | Change only the work phone, same length | one field | row |
| B17 | Change the phone length by one character | field length | row |
| B18 | Delete one of three contacts and exit | deletion | schema |
| B19 | Insert after B18 | reuse | schema |
| B20 | Save the same unchanged book twice | repeated save | all content |

## Native interaction procedures

Already established for this title and build in the two-contact report:

- F5 opens the menu; an unselected menu item does not respond to Enter, so
  extend Down before Enter.
- Add opens the contact dialog; after the single save, Escape raises
  "Save changes to this record before quitting?" with YES selected.
- Reopen uses the file list: extended Up/Down selects; exact field display is
  read from the framebuffer.
- Closing with Escape from the list returns to DOS without a save prompt when
  nothing is dirty.

Preserve those gestures. For dialogs not yet observed, capture the label first
and record a qualification step rather than guessing a keystroke.

## Expected evidence artifacts

- One exact application-written `.ADR` per accepted row.
- A selected-contact framebuffer for every read, used only as corroboration.
- Before/after file hashes for both the data file and `DESKTOP.CFG`.
- Per-action emulated-time and launch receipts.

## Binary comparison strategy

1. Diff whole files against the native pair and against each other.
2. Separate: row bytes at the appended address, index entry insertion point,
   count words, and any header byte.
3. For B12–B13 compare index order alone, with identical payload lengths.
4. For B14–B17 confirm that only the intended field span and its terminator
   change.
5. For B18–B19 look for retained rows, renumbering or compaction, matching the
   Filer and Calendar observations rather than assuming a common policy.

## Static analysis targets

`ADDRESS.PDM` 3.05 (SHA-256 `ef685b20e259...`) for the insert, update and
delete call sites; DMDB binding sequences in
[database-call-review](../../database-call-review.md). Static work is
optional and must not displace the native trials.

## Native utilities

`Fil2dbf` advertises Address Book support, but its only native run stopped at
Select Table and no export is verified; use it as an independent reading oracle
only, after the native result is preserved. `DBrepair` is qualified on Filer
specimens, not on Address Book; do not extend that qualification by assumption.

## Portable implementation and test goals

- Generalize `experimental_second` to an explicit, hash-pinned source lineage
  for each measured step; preserve the "refuse unknown source" rule.
- Offline tests asserting exact whole-file reproduction for B10–B20 fixtures.
- A rejection test for out-of-scope names, lengths, non-ASCII and unknown
  source profiles.
- No change to the default Workbench profile.

## Success criteria

- B11 reproduces natively and the independent writer matches every byte.
- B12 and B13 determine the collation rule for one tie case.
- B14–B17 establish that a field update is in-place.
- B18–B19 classify deletion and next-ID behaviour.
- The resulting writer has a written scope covering arbitrary ASCII names and
  numbers, or an explicit refusal with the blocking measurement named.

## Negative controls

- B10 selection-only exit must leave the file byte-identical.
- B20 repeated unchanged save must not rewrite rows.
- A cancelled Add must leave no row and no counter change.
- An offline re-read of the seed to prove the guest did not touch it.

## Failure and stopping conditions

Stop on: a save prompt whose meaning is not understood; more than the data file
and desktop configuration changing; a contact list that cannot be reliably
selected; or an ambiguous save response. Do not replay an uncertain save. Do
not continue to deletion if insertion order is not established twice.

## Publication and licensing

Native synthetic `.ADR` files are eligible under the standing synthetic grant;
record hashes, provenance and REUSE sidecars. Private originals and raw
captures stay outside Git.

## Resource ownership and isolation

One exclusive guest and socket, a dedicated worktree and branch. No concurrent
campaign may use the same guest image. The read-only reopen should use a
separate stopped copy with no input beyond selection.

## Deliverables

1. Native report with the insertion, collation, update and deletion results.
2. Committed exact fixtures for each accepted trial.
3. A generalized writer API with its rejection rules and tests.
4. A handoff naming the exact head and unresolved cases.
