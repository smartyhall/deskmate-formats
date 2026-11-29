# Format research roadmap

Companion to the [readiness report](README.md) and the machine-readable
[`format-readiness-matrix.json`](../format-readiness-matrix.json). Priorities
here are planning recommendations, not authorization. Each campaign needs the
ordinary operator grant for its guest and evidence.

## Sequence

Work is ordered so that later campaigns inherit measured structure rather than
re-deriving it. The sequence is a recommendation; independent lanes may start
in parallel where the matrix marks no hard dependency.

| Phase | Campaigns | Rationale |
| --- | --- | --- |
| 1 | FR-01 Filer, FR-02 Address Book | Both are database-family campaigns with retained controls. FR-01 measures the allocator; FR-02 is nearly complete and cheap. |
| 2 | FR-03 Home Organizer, FR-04 Text | FR-03 generalises the database findings; FR-04 completes the text/graphics map. |
| 3 | FR-05 Print Companion, FR-06 Worksheet | Small, high-certainty document work; FR-06 tests the last major built-in writer gap. |
| 4 | FR-07 FF1, FR-08 Calendar | FF1 is a cheap cross-application win; Calendar is high value but has the most ambiguous-save risk, so it follows the allocator evidence from FR-01/FR-03. |

## Dependency graph

```
FR-01 Filer ──┬─> FR-03 Home Organizer ──> (database family statement)
              └─> FR-08 Calendar (allocator evidence)
FR-02 Address Book ── independent
FR-04 Text ──> (later: text-family interchange with HomeWord II / Q&A Write)
FR-05 Print Companion ── independent (uses graphics reader)
FR-06 Worksheet ──> H-SS1 Lotus identification
FR-07 FF1 ── independent (uses font writer)
```

Hard dependencies in the matrix are limited to shared-structure prerequisites.
Calendar and Filer do not require each other, but both benefit from a common
allocator finding; do not schedule both allocator experiments against the same
guest.

## What "done" looks like

A campaign closes with a dated report, exact fixtures or hashes, a stated scope
limit, tests for any code change, and an updated readiness row. A row moves
only when its dimension's required evidence exists. In particular:

- `independent_encoding` does not move on writer existence alone; the writer
  needs a documented scope.
- `native_interoperability` moves only on a native open, save or reopen with
  exact before/after evidence.
- `cross_version_interoperability` needs at least two releases, not two
  filenames.
- `workbench_integration` needs a dispatcher entry and a portable regression.

## Re-evaluation triggers

Revisit this roadmap when any of these occurs:

- Application Library 002 is integrated (PR #232, main `ba39b64`), adding
  native documents for Q&A Write, Form Finisher, MemoryMate and Print Magic.
  The matrix is already reconciled to it; re-check only if those pages gain
  structural analysis rather than environment records.
- A general DMDB allocator statement is accepted; that changes FR-01, FR-03 and
  FR-08 scope together.
- A native Text writer becomes feasible; start the text-family interchange
  experiment rather than adding more documentation controls.
- The 30-day Calendar candidate is accepted natively; the Calendar writer moves
  from `bounded` to `repeatable` and the next question becomes editing, not
  multipage creation.
- A second party reproduces any profile; record `independently-reproduced` and
  review whether the remaining levels are calibrated.

## Deferred work

These are recorded, not scheduled:

- **Quicken 2.0** — installation blocked by incomplete preserved media. Media
  acquisition is an ecosystem task, not a format experiment.
- **filePro, MemoryMate, Outliner, Business Graphs, RightWriter,
  Financial Assistant, Thesaurus** — media retained but not installed. Defer
  until an ecosystem installation campaign supplies native environments; the
  shared-database question for MemoryMate and filePro should be answered by an
  offline header comparison only after a specimen exists.
- **Print Magic** — no native document. Qualify document creation before format
  work.
- **First Publisher, Instant Pages, ClipArt Editor** — resource inventories
  without native documents. Only the FF1 font relationship justifies early
  work.
- **Music Studio, StudyWare** — edition or DeskMate relationship unverified.
- **Printer streams** — a print output, not a preservation container. Decode
  only when a document field map cannot answer a rendering question.
- **Application module/resource containers** — static only until a document
  format needs a resource from a module.

## Resource allocation

| Lane | Campaigns | Guest | Notes |
| --- | --- | --- | --- |
| Native A | FR-01, FR-08 | 1 exclusive | Database allocator and lifecycle |
| Native B | FR-02, FR-04 | 1 exclusive | Address Book then Text |
| Native C | FR-03, FR-05 | 1 exclusive RSX | Home Organizer then Print Companion |
| Native D | FR-06, FR-07 | 1 exclusive | Worksheet then fonts |
| Static | DMDB trace, allocator model | none | Separate Ghidra project |
| Portable | corpus analysis, Workbench, matrix | none | No guest access |
| Documentation | catalog, atlas, references | none | No guest access |

At most four native guests are proposed because each campaign needs exclusive
custody of its image and socket. Running fewer concurrently is safe; running
two campaigns against one guest is not.

## Blinded option

One blinded allocator model is proposed in the matrix: derive the allocation
rule from committed fixtures alone, hash the predictions, then compare with the
private E15–E19 journals and Ghidra trace. It is optional. Ordinary research
should not be blinded; this is a calibration experiment for the shared
database question, not a general policy.

## Maintenance

The matrix is the single source of truth for readiness. Update it when:

- a campaign records new evidence or a completed row;
- an outstanding PR is integrated or abandoned;
- a profile is added for a newly installed application;
- a readiness level definition or required evidence changes.

Keep this roadmap and the report consistent with the matrix, but do not create
a second readiness inventory. The existing
[campaign inventory](../../research/campaign-inventory.md),
[compatibility profile](../../compatibility.md), [format inventory](../../inventory.md)
and [project status](../../../PROJECT_STATUS.md) remain authoritative in their
own scopes.
