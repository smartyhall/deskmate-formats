# FR-06: Worksheet cell-record encoding and writer foundation

Status: **proposed, not authorized**. Planning document only.

Matrix campaign: `fr06-worksheet-encoding`. Readiness rows:
`worksheet.030500`, `lotus.spreadsheet.100`, hypothesis `H-SS1`.

## Objective and scope

Establish enough of the WKS write path to produce a minimal native-accepted
worksheet, and settle offline whether Lotus Spreadsheet's document shares the
WKS container. Deliver a one-cell writer candidate and a precise statement of
what a general writer still lacks.

Out of scope: formula evaluation, charts, multi-sheet behaviour, row and column
insertion, and any Lotus conversion.

## Existing evidence

- [Native Worksheet study](../../worksheet-native-20261117.md):
  44 native files, all five cell categories, packed TOPLIST, counted dummies,
  rebased memory pointers, one-based grid, NUL string pool, binary64 values,
  formula copies and stale caches, W01–W29 single-field trials.
- Evidence receipt: `docs/evidence/worksheet-native-20261117.json`.
- Committed fixtures: `tests/fixtures/application-generated/worksheet/`
  (including WMIX with all five categories and WSPARSE to R99C99).
- Source: `src/deskmate_formats/worksheet.py`.
- Lotus: [application library record](../../../ecosystem/application-library-lotus-spreadsheet.md)
  and the reopened worksheet in
  [graphical input qualification](../../graphical-input-qualification-001.md).

## Unresolved questions

1. How are stored in-memory pointers rebased on save, and can an independent
   writer reproduce the rule?
2. What is the minimal valid file: one cell, an empty sheet, or a fixed header
   plus empty TOPLIST?
3. Which fields in a cell record vary with cell value versus position?
4. Does the application normalize a tool-written file on open and rewrite it on
   close?
5. Which TOPLIST member changes when a cell is cleared?
6. Is the Lotus file signature `0E WKS` or something else?

## Required environment and media

- Pinned 86Box build with the DeskMate 3.05 installation.
- A disposable guest seeded with the published WMIX and an empty-save control.
- Offline access to the preserved Lotus worksheet artifact (private).
- Lotus installation is not required for the identification step.

## Private evidence locators

The 44 native Worksheet specimens and the Lotus artifact are private; committed
hashes and the manifest identify the public subset.

## Controlled specimen matrix

| ID | Operation | Changed variable |
| --- | --- | --- |
| W40 | Open WMIX, save as a new name unchanged | no change |
| W41 | Clear every cell and save | emptiness |
| W42 | Enter one numeric cell at R1C1 | one value |
| W43 | Enter one label at R1C1 | one value type |
| W44 | Enter one formula at R1C1 | one value type |
| W45 | Enter the same numeric value at R1C2 | one cell position |
| W46 | Enter the same numeric value at R99C99 | boundary |
| W47 | Clear the single cell and save | removal |
| W48 | Save a sheet with one multi-line block | block span |
| W49 | Reopen a tool-built one-cell candidate and close | native readback |
| W50 | Offline: identify the Lotus worksheet header | none (no guest) |

## Native interaction procedures

Established: File menu includes Save, Save As, Merge, Page Setup, Print, Exit
and Run; Shift+arrows extend a selection; F5 Search finds a cell by row and
column; F3 Edit offers Cut, Copy, Paste, Clear and Select All; the block editor
uses Enter for a hard break when the selection has room. A keyboard-only
attempt once left All selected, so verify the highlight before typing.

## Expected evidence artifacts

- Exact native `.WKS` files for W40–W49.
- The Lotus file's first 64 bytes and identifying metadata (no commercial
  content published).
- A field table distinguishing fixed header, TOPLIST, cell records and string
  pool.
- A tool-built candidate with its offline expected semantics.

## Binary comparison strategy

1. W40 establishes the no-op save baseline and any normalization.
2. W41 gives the smallest written file and its TOPLIST.
3. W42–W44 compare cell records of each category at the same address.
4. W45 isolates address bytes from value bytes.
5. W46 tests the stored boundary encodings 122–124 documented for used rows.
6. W47 compares removal with the W42 addition.
7. W49 checks native acceptance of a tool candidate.
8. W50 compares the Lotus header with `0E WKS`.

## Static analysis targets

Optional: `WORKSHEET` module strings for the pointer normalisation call. A
static trace is not a substitute for W41's measured bytes.

## Native utilities

None applicable. Lotus's own graph and translation modules are not conversion
utilities for WKS.

## Portable implementation and test goals

- A minimal `worksheet.write_new` for the measured one-cell profile, opt-in and
  hash-pinned to the measured source.
- Rejection tests for out-of-scope cell types, addresses and formula shapes.
- A regression that all 44 native specimens still parse unchanged.
- No change to the Workbench's read-only contract.

## Success criteria

- W41 produces a reproducible empty-save profile.
- W42–W47 map the cell record fields that change.
- W49 shows the native application accepting a tool-built one-cell document, or
  the exact reason it does not.
- W50 refutes or supports a shared WKS container for Lotus.

## Negative controls

- W40 unchanged save.
- An edit abandoned before save.
- A deliberately corrupted copy rejected by the reader.
- An offline check that the guest did not modify the source corpus.

## Failure and stopping conditions

Stop on: an unexplained pointer rebase; a save that does not reopen correctly;
a corrupted input; or a tool candidate that the application rewrites silently
on open. Do not proceed to multi-cell generation before one cell is stable.

Do not install Lotus in this campaign; the identification is offline.

## Publication and licensing

Native synthetic `.WKS` files are eligible under the standing synthetic grant.
No Lotus commercial file bytes are published; only the minimal identification
result and, if eligible, an independently authored synthetic equivalent.

## Resource ownership and isolation

One exclusive guest. The Lotus identification is offline and may run in
parallel. A static-analysis arm, if used, owns its own Ghidra project.

## Deliverables

1. Native report with W40–W49 byte tables and the W50 identification result.
2. Committed fixtures and the tool candidate.
3. Opt-in minimal writer with tests, or a documented blocker.
4. A short statement of the remaining requirements for a general writer.
