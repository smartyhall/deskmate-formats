# FR-03: Home Organizer shared container qualification

Status: **executed 2026-11-29** by `format-FR03-home-organizer-container`
(Freebuff). Results, the cross-application container tables and the blocked
native rows are in [the container report](../../home-organizer-container-20261129.md)
with its [sanitized evidence](../../../evidence/fr03-home-organizer-container-20261129.json).
This document remains the specification, not the result.

Matrix campaign: `fr03-home-organizer-container`. Readiness rows:
`information-center.infocntr-db.361`,
`financial-notebook.notebook-db.rsx`, `collections.col.rsx`,
`home-organizer.cookbook`, `dmdb.shared-framing`, and the third-party
comparison rows `memorymate.database.10` / `filepro.database` (comparison only).

## Objective and scope

Test whether the measured DeskMate Database Resource behaviour is one engine
with per-application schemas or merely a shared container convention, using the
three RSX Home Organizer applications already observed. Produce a generic
container statement and one application-specific profile per program.

Out of scope: installing further applications; cookbook interchange; recovering
deleted records; and any writer. MemoryMate is already installed and contributes
only an offline container comparison.

## Existing evidence

- [Corkboard and Home Organizer storage](../../deskmate-corkboard-20261123.md):
  measured 6,144-byte `INFOCNTR.DB`, `NOTEBOOK.DB` and `LABCOLL.COL` files with
  DBCOLS plus an application table; named fields; observed Type codes.
- [Cross-application database study](../../cross-application-db.md):
  H1/H2/H3 hypotheses and the current support for H2.
- [MemoryMate 1.0](../../../ecosystem/application-library-memorymate.md):
  installed, one verified synthetic card, and an extracted record file available
  for offline comparison.
- [Database components](../../database-components.md) and
  [DMDB page allocator](../../dmdb-page-allocator.md).
- Source: `src/deskmate_formats/database.py` (application-specific Information
  Center profile plus the generic reader).
- Committed fixtures: `tests/fixtures/application-generated/information-center/`,
  `.../notebook/`, `.../collections/`.

## Unresolved questions

1. Does the Information Center parser differ from the generic reader only in
   the directory tail, or in more structure?
2. Do the three applications produce identical directory and index headers for
   the same empty state?
3. Do insert and delete produce the same renumbering or retained-row policy?
4. Is the next-ID rule shared?
5. Can one generic reader accept all three schemas without application-specific
   branches, while still rejecting unknown profiles?
6. Does MemoryMate's store match the DMDB container at all? (Offline inspection
   only; it is installed and one synthetic card is verified.)

## Required environment and media

- RSX OEM DeskMate 03.04.04 installation with Information Center 3.61,
  Financial Notebook and Collections, as already qualified.
- A disposable clone; the preserved baseline is read-only.
- Home Organizer retail media, MemoryMate and filePro are not required.

## Private evidence locators

The native databases and session captures are in the campaign's private
storage; public hashes are in `docs/evidence/deskmate-corkboard-20261123.json`.

## Controlled specimen matrix

Every operation starts from a fresh clone of the same baseline, not from the
previous result, so structural effects are independent.

| ID | Application | Operation | Changed variable |
| --- | --- | --- | --- |
| H10 | Information Center | Open dashboard and exit without edit | nothing |
| H11 | Information Center | Add one message with a distinct type | one row |
| H12 | Information Center | Edit the text of that message | one field |
| H13 | Financial Notebook | Add a second loan entry | one row |
| H14 | Financial Notebook | Change one amount only | one field |
| H15 | Collections | Create a second category | category |
| H16 | Collections | Add one card to that category | one row |
| H17 | Collections | Delete one card | one row |
| H18 | all three | Exit without saving after an edit and cancel | discard |

## Native interaction procedures

Already observed for this configuration:

- RSX Desktop: Right to Home Organizer, Enter.
- Collections: New, type a description, choose a category, enter fields, exit.
- Financial Notebook: enter a loan or a no-password entry from the Home
  Organizer menu.
- Information Center: dashboard message entry and save.

Only these recorded paths may be used. Where a new control is needed, capture
the label in a qualification step first.

## Expected evidence artifacts

- Exact native database files for H10–H18.
- Full installed-tree hashes distinguishing the database, `DESKTOP.CFG` and any
  other incidental write.
- A comparison table of directory, schema, index header and row framing across
  the three applications.
- Read-only parses by `database.py` with every rejection recorded.

## Binary comparison strategy

1. Compare the first 1,024-byte pages across the three empty or near-empty
   databases at identical offsets.
2. Compare the schema table (`DBCOLS`) row by row.
3. For inserts, compare row address, index entry and counters independently.
4. For H17, look for retained-row framing, renumbering or truncation.
5. Attempt a generic read of each file; a branch that is needed for only one
   application is an explicit measured difference, not a bug.

## Static analysis targets

- `INFOCNTR.PDM` static write sequences already noted in the storage report.
- DMDB binding sequences; `database-call-map.json`.
- Optional: `NOTEBOOK.PDM` and `COLLECT.PDM` if present in the installed tree.
- Do not claim runtime dispatch from static names alone.

## Native utilities

`DBrepair` is qualified on Filer specimens for two healthy controls and six
single-defect inputs; it advertises these Home Organizer database types but has
not been exercised on them. Offer it only a copy of a preserved candidate, as
an oracle comparison, and never the only copy. A different result on a Home
Organizer file is a measurement, not a failure of the Filer qualification.

## Portable implementation and test goals

- A documented container comparison table in the source docstring and a report.
- Regression tests that the generic reader accepts each measured schema and
  rejects a deliberate mutation.
- No unified writer.

## Success criteria

- H10–H18 yield exact files and one shared-versus-separate conclusion with
  evidence per structural layer.
- A written statement of which layers are common, which are schema-specific,
  and which remain unknown.
- At least one measured deletion policy, compared with Filer and Calendar
  observations.

## Negative controls

- H10 no-edit open/exit.
- H18 edit followed by cancel, showing either a clean discard or the exact
  rewrite.
- Parsing the untouched baseline after each session.
- A deliberate one-byte mutation of a copied database must be rejected by the
  generic reader.

## Failure and stopping conditions

Stop on: an unlabelled destructive prompt; a database whose ownership cannot be
established; more than the expected files changing; or a guest that cannot be
cleanly exited. An uncertain save is not replayed.

Do not extend the campaign into installing MemoryMate or filePro; that is an
ecosystem-queue task.

## Publication and licensing

Application-created synthetic `.DB`/`.COL` files are eligible under the
standing synthetic grant with hashes and provenance. Commercial media and
installed trees remain private. No new documentary images are required.

## Resource ownership and isolation

One exclusive RSX guest. The comparison analysis is offline and may run in
parallel in a separate worktree because it only reads committed or private
copies. Do not let the offline arm write into the guest's tree.

## Execution record (2026-11-29)

| Row | Outcome |
| --- | --- |
| H10 | Measured. Opening Home Organizer and leaving changed no database; only `DESKTOP.CFG`'s selection block moved. |
| NB0 (added control) | Measured 3/3. Opening Financial Notebook and viewing a card rewrote one byte: its `Bookmark` `A`→`N`. |
| H11–H18 | Blocked. Neither the Collections category control nor the Financial Notebook add-record control could be reached; both need their own qualification step. No insertion, edit, deletion or cancel was performed. |
| Container statement | Completed. 19 databases, 44 table descriptors, seven Home Organizer programs, one shared grammar with per-application schemas. |
| MemoryMate comparison | Completed offline and refuted for the two measured files. filePro deferred, not installed. |

The corpus was wider than this specification assumed: the installation ships 19
Home Organizer databases, not the three laboratory files. Reading them answered
the container question without new native sessions, and the native arm was used
only for controls.

### Review corrections (2026-11-29)

The first submission failed two review findings against the inspector, both
reproduced through its command line: JSON mode raised `TypeError` on the raw byte
tokens in `raw_tokens` and `sort_ordinals`, and text mode raised `KeyError`
for a table with no rows because `next_id_rule` was only computed when live rows
existed. JSON mode now writes each byte string as `{"hex": "..."}`, text mode
names the no-row case `empty` and prints tokens as hexadecimal, and
command-line tests over committed fixtures pin both. The inspector's bounds were
re-reviewed in the same round: the input size, header-page page-map slot and
numeric token fields are now refused explicitly rather than raising. The hosted
portable job's `test_packaged_audit_is_existing_project_audit` failure came from
the fixture allowlist entry reaching only `tools/audit_repository.py`; the
packaged copy was restored byte-identically. No new native sessions were run and
the H11–H18 blocked rows are unchanged.

### Integration reconciliation (2026-11-30)

`main` `128a730` was merged at `3ff64bb`. Two files conflicted and both were
additive: the usage ledger's receipt list and the application-generated fixture
manifest. Each keeps both campaigns' blocks verbatim, so the manifest carries 366
fixtures with no duplicate path. The format-readiness matrix, the campaign list,
`docs/compatibility.md`, `docs/inventory.md`, the site page map and the audit
allowlist merged cleanly; the merged matrix holds eight campaigns, 22 families
and 41 profiles, and `tools/audit_repository.py` and its packaged copy stay
byte-identical (49,822 bytes) with both sides' entries. Nothing in this
campaign's inspector changed: one supported profile, the same bounds, the same
lossless JSON byte form and the empty-table rule, and its 31 table and
command-line tests. No native session was run and no profile was added.

## Deliverables

1. Native report with H10–H18 results and the cross-application table.
2. Exact eligible fixtures and hashes.
3. A container statement that updates `dmdb.shared-framing` readiness.
4. The MemoryMate offline comparison result, and explicit deferral notes for
   filePro and retail Home Organizer.
