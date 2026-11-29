# FR-01: Filer and Form Setup record lifecycle

Status: **proposed, not authorized**. Planning document only. It describes the
experiment another agent may execute after the ordinary laboratory and
campaign authorization; it does not grant guest operation.

Matrix campaign: `fr01-filer-lifecycle`. Readiness rows:
`filer.030500`, `dmdb.shared-framing`.

## Objective and scope

Establish, with the smallest interpretable experiment set, how Filer and Form
Setup create a schema, persist a record, update a field, delete a record and
allocate or reuse space. The deliverable is a measured record-lifecycle model
and a bounded write path for one explicit schema — not a general Filer writer.

Out of scope: rebuilding the CARMAINT sample, enabling or printing reports
([#54](https://github.com/smartyhall/deskmate-formats/issues/54)), recovering
data from damaged databases, and any change to the shared parser's accepted
profiles.

## Existing evidence

- [Native Filer records and forms](../../filer-native-20261117.md):
  a fresh native form, CARMAINT, a packed DATA chain extended from page 8 to
  page 14, and two measured deletions that produced dense, renumbered or
  truncated DATA at close.
- [F00–F02 plan](../../filer-f00-f02.md) and
  [operator runbook](../../filer-native-runbook.md): the F00 baseline
  is preserved; **F01 and F02 have never been performed**, and Filer's entry
  point and schema workflow have not been observed.
- [Shared graphics evidence](../../graphics-native-20261117.md):
  Filer card and report GRAPHICS chunks decode as graphics forms; G18 has 36
  lines from a multi-chunk stream.
- [Cross-application database study](../../cross-application-db.md)
  and [DMDB allocator](../../dmdb-page-allocator.md): common
  directory, schema, index and row framing; no general allocator.
- Committed fixtures: `tests/fixtures/application-generated/filer/` and
  `tests/fixtures/application-generated/manifest.json`.
- Source: `src/deskmate_formats/filer.py`,
  `src/deskmate_formats/filer_graphics.py`, `src/deskmate_formats/database.py`.

## Unresolved questions

1. Where is Filer's entry point in the 3.05 desktop, and does File → Open or a
   command-line argument select the database?
2. Does Form Setup create the Filer schema, or does Filer create its own?
3. What is the smallest accepted empty schema, and what does the application
   write for an empty table?
4. Which LAYOUTS columns encode the documented TYPE codes and formatting?
5. On insertion, is a new row appended physically regardless of index order,
   as in Address Book?
6. On deletion, does Filer compact, renumber, truncate, or retain a retired
   row?
7. Is the GRAPHICS payload a reversible ASCII encoding of the graphics form?
8. Does the application bind DMDB for the write, or is it application-local?

## Required environment and media

- 86Box automation build with the pinned Tandy 1000 RSX profile and DOS 5.00,
  as recorded in `docs/ecosystem/application-library-registry.json`.
- A disposable clone carrying the existing F00 baseline and the shipped
  CARMAINT sample. Do not mount original media writable.
- Commercial media and installed trees stay private.

## Private evidence locators

The F00 baseline, run copy, manifests and the preserved CARMAINT tree are in
the campaign's private laboratory storage. Record their identities in the
campaign receipt; do not publish paths.

## Controlled specimen matrix

Each row starts from the verified F00 lineage, not from the previous output
unless a row explicitly says "cumulative".

| ID | Operation | Changed variable | Held constant |
| --- | --- | --- | --- |
| F10 | Open the shipped sample, open one form, exit without saving | nothing | environment, sample, no edit |
| F11 | Create a new database with one text field only | schema | filename, otherwise empty |
| F12 | Create the same schema with one date field added | one field type | filename pattern, other fields |
| F13 | Enter one record with one value | one record | schema, filename |
| F14 | Re-save the same record unchanged | save operation | record, value |
| F15 | Change only the first character of the value | one byte of user text | record, length |
| F16 | Change the value length by one character | value length | field, record |
| F17 | Delete that record and exit | deletion | schema, other rows |
| F18 | Insert a second record after the deletion | reuse | schema |
| F19 | Add one card graphic to a form | graphics presence | schema, record |
| F20 | Add a second graphic chunk to the same form | chunk count | first graphic |

## Native interaction procedures

Filer's entry point and schema workflow are **not established**. F10 is a
qualification step, not a format probe: record the actual launch control, the
menu labels, whether a file picker appears, and whether exit requests a save.
Only then design F11 onward from what was observed. Do not invent a menu path.

Guest control uses only the authenticated loopback socket. Screenshots are
documentary evidence, not the measurement.

## Expected evidence artifacts

- Before and after hashes for every file in the disposable tree, with
  timestamp-only changes separated from content changes.
- Exact application-written databases for F11–F20, byte-for-byte.
- Screen captures of the observed entry point, schema dialog, record form and
  save prompt.
- A launch receipt and an emulated-time receipt per session.
- An offline byte-difference table naming every changed region.

## Binary comparison strategy

1. Dump each 1,024-byte page and label directory, schema, index and data pages.
2. Compare F11 against the known empty Database Resource baseline to separate
   schema bytes from allocation padding.
3. For F13–F16 compare record bytes, row address, index entry and counters
   separately.
4. For F17–F18 look specifically for `44` retired-row framing, index removal,
   count decrement and free-space tokens.
5. For F19–F20 attempt to decode the GRAPHICS field and compare it with a
   native Draw form of the same primitive.

## Static analysis targets

- `FILER.PDM` (3.05, SHA-256 `5c62bfcf9676...` per
  `docs/research/sdk-source-identities.md`) for the schema creation and record
  operation call sites.
- DMDB binding sequence recorded in
  [database-call-review](../../database-call-review.md).
- `DMMDSERI`/DMMDB resource identities.
- Use `tools/inspect_dosimage.py` coordinate conversions; do not treat a
  synthetic analysis address as a guest address.

## Native utilities

`Fil2dbf` (PDM and DOS forms) and `DBrepair` are retained. Neither is
qualified. They may be offered the same synthetic databases **as an oracle
comparison only after** the primary native result is preserved, and never as a
substitute for a Filer save. Qualification of DBrepair belongs to a separate
bounded task.

## Portable implementation and test goals

- A read-only `filer` schema summary that names LAYOUTS columns confirmed by
  F11–F12, retaining every unknown column as raw bytes.
- Regression tests using the committed native fixtures plus new committed
  synthetic databases written by the application.
- A writer only if the allocator behaviour is unambiguous across F17–F18.
- No change to the accepted DMDB profiles without evidence.

## Success criteria

- F10 identifies the real entry point and whether no-edit exit changes bytes.
- F11 produces the smallest accepted empty schema, with the exact bytes and
  the Form Setup/Filer ownership recorded.
- F13–F16 isolate record bytes from index and counter bytes.
- F17–F18 classify deletion as compaction, renumbering, truncation or retained
  row, with the next-ID rule stated.
- F19–F20 state whether the GRAPHICS payload is a graphics form under an
  encoding.

## Negative controls

- F10 no-edit launch and exit; any content change must be explained.
- A launch that stops before the file is opened, to separate startup writes.
- An offline re-read of the unchanged baseline after each session.
- A record entry abandoned before save, with the application's discard prompt
  captured.

## Failure and stopping conditions

Stop and preserve state on: an unexpected overwrite or destructive prompt; an
unidentified open database; a save whose result cannot be established; more
than one file changed beyond the database and configuration; or any sign that
the original F00 tree was mounted writable. An ambiguous save is never
replayed with a new ID.

Do not proceed from F11 to F13 if the schema bytes are not reproducible in a
second creation trial.

## Publication and licensing

Application-created synthetic databases are eligible for publication under
the standing synthetic-research grant: run the repository audit, record
SHA-256 and provenance, and add REUSE sidecars. Do not publish commercial
media, installed program trees, raw captures or private paths. Documentary
screenshots follow the standing documentary-image rules.

## Resource ownership and isolation

One exclusive 86Box instance and one automation socket. A separate worktree and
branch (`<provider>/format-FR01-filer-lifecycle`). Ghidra work uses its own
project directory and must not hold the guest's files open. Do not take over
another campaign's emulator; release the guest and record disposition at
handoff.

## Deliverables

1. A dated research report with the matrix results and byte tables.
2. Exact native databases for each accepted row, committed where eligible.
3. A one-page Filer lifecycle statement: schema creation owner, insertion
   policy, deletion policy, allocator evidence and remaining unknowns.
4. Bounded reader tests and, only if earned, a writer with explicit rejection
   rules.
5. A sanitized usage receipt and a handoff record naming the exact head.
