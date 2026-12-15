# Filer writer expansion and unresolved DMDB boundaries

Campaign `format-FR01B-filer-writer-expansion`, 2026-12-07. Branch
`freebuff/format-FR01B-filer-writer-expansion`, worktree
`.worktrees/format-fr01b-filer-writer-expansion`, base commit
`c4c9542` (`origin/main`). This report continues the integrated
[FR-01 lifecycle campaign](filer-lifecycle-20261129.md); it repeats none of its
G10–G21 measurements. The FR-01 [specification](../research/format-readiness/campaigns/01-filer-lifecycle.md)
is historical; the integrated lifecycle report is the authoritative statement
of what FR-01 completed.

Matrix campaign `fr01b-filer-writer-expansion`; readiness rows
`filer.030500` and `dmdb.shared-framing`.

**Read the [status after independent review](#status-after-independent-review-2026-12-08)
before quoting a native result from this report.** The five original trials did
not complete the mandatory mouse-readiness preflight; the fixture metadata that
described three of them was also wrong and has been corrected. The operator
authorized a corrected native run on 2026-12-13, and
[native requalification](#native-requalification-2026-12-13) then reproduced every
save byte for byte with a measured mouse-ready base and a verified controller.

## Answer in one paragraph

The FR-01 writer's append to a **nonempty** table was a structural
extrapolation. The original four append sessions observed that it is not: a
candidate that appends a second record, one that appends a third, one that
places a key which sorts **before** the existing key, and one whose key is a
**duplicate** were each opened in native Filer 3.05, counted, closed with
Escape and extracted — and every saved file was **byte-identical** to the
candidate. **None of those five sessions (A0–A4) completed the mandatory
mouse-readiness preflight, so they are observed native behavior and offline
structural corroboration, not policy-compliant native qualification. The same
five shapes were requalified on 2026-12-13 with the required preflight and
reproduced the same bytes (see
[Native requalification](#native-requalification-2026-12-13)).** The writer therefore gains one
generalisation: the caller asserts any tuple position inside the
populated index group, and tuples after it shift up by one six-byte slot. The
two-index-page specimen is now explained without new native work: an index page
holds four fixed groups, the native rebuild fills each group with 20 tuples
before opening the next, the routing key is the ten-byte sort-key prefix of the
group's **last** tuple, the last group of the last page is the sentinel-routed
open group, and no record appears on both pages. The exact live-row count at
which a second index page appears is still not bracketed. Conditional Find,
G22 and a cross-version comparison remain unperformed, recorded as such.

## Native requalification (2026-12-13)

The operator authorized live campaign registration, a resource reservation,
emulator operation and five native trials. The campaign registered its real
mixed-case branch at `9e5ae60015bbc1081a33ed1a9b9e1cd6b7f5d893` — this branch
fast-forwarded onto the merge that already contains PR #279, so the writer under
test is the reviewed one — created controller `ctl-0bf5152b256b`, and built a
campaign-owned mouse-ready base `fr01b-mouse-base` from the sealed one-record
parent `rsx-filer-text-20261117-f-clean-one`.

The mandatory readiness preflight passed before any trial: the shipped
`C:\DOS\MOUSE.COM` driver was resident, `INT 33h` was present,
`MDIAG.COM` (`b79d1f13…bf6066`) had installed and advanced its record, and
per-axis pointer calibration completed (x ratio 1.798611, y ratio 0.923611).
The version-3 receipt binds campaign, branch, controller source commit
`a47bb6c`, scheme `package-tree-sha256-v1`, installation digest
`d47e55d4…2144c47b`, 148 modules, wheel `be58fdc6…5aaaa9b5`, origin `installed`,
the measured 14-module execution closure `eed6d019…5b34633`, the base image
`ca557599…b31aefa9`, its machine digest `15c7b76d…afb86f49`, and the launcher and
diagnostic builds. Every trial revalidated it and re-proved the diagnostic was
advancing before Filer started.

The full procedure and the measured table are in
[the requalification record](fr01b-requalification-20261213.md#13-native-requalification-results-2026-12-13).
Every session ended with a verified shutdown and a released reservation; no
reservation stayed held and `--attest-stopped` was not used. The registry records
9 reservations created and 9 released: 8 launched and 1 refused before spawn. The
first attempt's patch session is the extra launch; its verify session never ran.

| Trial | Records → Count | Saved SHA-256 | Equals candidate | Index order |
| --- | --- | --- | --- | --- |
| `rq-a0-control` | 1 of 1 | `8d9ed82c…6ff1476` (unchanged disk) | none: the control has no writer candidate | F7Q9 |
| `rq-a1-second-after` | 2 of 2 | `53141732…9e5f52fb5` | yes | F7Q9, M9K2 |
| `rq-a2-third-after` | 3 of 3 | `c402122c…3bb2b5` | yes | F7Q9, M9K2, Z9Q5 |
| `rq-a3-first-before` | 2 of 2 | `9f390236…8745d6d2a` | yes | A1B2, F7Q9 (read from the saved file) |
| `rq-a4-duplicate-key` | 2 of 2 | `5d485cbc…0e908add` | yes | F7Q9, F7Q9 |

`rq-a0-control` is the unchanged control: it opened the base's own one-record
file, counted it and closed it, with no writer-generated candidate in the guest,
and the extracted disk matched the parent. Every other saved file is
byte-identical to the specimen already published from the
pre-preflight session: `qrecord-one.fil` for the control, and the append-second,
append-third, prepend-first and duplicate-key fixtures for A1–A4. The
requalification therefore changed no byte and no published digest; it supplied
the missing readiness evidence and an independent second native save of the same
output.

One campaign-local correction was needed and is recorded, not hidden. The first
preflight patch session succeeded, but 86Box persists an attached floppy path in
`86box.cfg`, so the cold-boot verify session was refused **before spawn** because
the configuration referenced a writable image outside the reserved machine. The
reservation was released after the stop was verified, the attempt is preserved
under `local-results/fr01b/requalification/attempts/preflight-01/`, and the patch
action list now ejects the floppy before it ends.

![Native Filer reports three records](../../website/src/assets/reference/format-fr01b/ui.filer.fr01b-requalified-three-record-count.png)

*Native Filer 3.05, `rq-a2-third-after`, 2026-12-13. The message reads "3 records
are selected out of the 3 in the file" for the writer's three-record candidate
after the mandatory mouse-readiness preflight. This capture is from the
preflight-qualified session; the earlier exemplar is from the pre-preflight A1
session and is captioned that way.*

![Native Filer shows the A1B2 record form](../../website/src/assets/reference/format-fr01b/ui.filer.fr01b-requalified-prepend-order.png)

*Native Filer 3.05, `rq-a3-first-before`, 2026-12-13. The screen shows one record
form, the inserted value `A1B2`, in the file Filer opened. It does **not** show the
parent value `F7Q9` or two rows at once. The two-record content and the stored
order `A1B2` then `F7Q9` come from reading the saved database after Escape: two
index tuples with identifiers `17` and `16`, and bytes identical to the
candidate. The screenshot is evidence that native Filer opened and displayed the
inserted record; the ordering is structural evidence, not a visual claim.*

## Status after independent review (2026-12-08)

Independent review of [PR #279](https://github.com/smartyhall/deskmate-formats/pull/279)
found two evidence defects in the original submission. Both are addressed here.
The original observations are preserved exactly as they were made; nothing
below relabels them as something they were not.

### The mouse-readiness preflight was not performed for A0–A4

The standing rule ([AGENTS.md](../../AGENTS.md), operator decision 2026-12-01)
requires a mouse-ready baseline and, for an existing installation, a preflight
that verifies driver residency and actual guest pointer response before
application experiments. **None of the five original trials — A0, A1, A2, A3 or
A4 — completed that preflight.** They were driven by keyboard over the
authenticated socket on a clone of a sealed image whose boot configuration
loads no mouse driver. Keyboard-only operation is not an exemption, campaign
budget is not a documented historical, compatibility or experimental
exception, and the omission was not disclosed when the results were first
reported. The results above are exactly what was observed and their receipts
are unchanged.

The campaign runner now enforces these readiness gates before an application
action list runs:

- `--preflight` must name a readiness receipt measured on the **exact base
  image** the trial clones. The receipt must show a resident driver, `INT 33h`
  present, an advancing `MDIAG` record and a completed per-axis pointer
  calibration. A missing, failed or foreign-base receipt aborts the trial.
- Every session re-proves the resident diagnostic is advancing *after* the
  application's DOS prompt is reached and *before* the application is opened.
  A stale or absent diagnostic raises rather than continues.

The launcher is also checked at startup: the imported `launch()` must contain
the default-registry resolution added by PR #276, and its module path and
SHA-256 are written into the trial receipt.

### Requalification is blocked before any emulator was requested

1. **Installed implementation identity.** At the first correction the installed
   wheel's `deskmate_formats/lab/launch.py` and `lab/launcher.py` (Python 3.13
   site-packages) hashed to
   `cc8fde600c5ac8dbbea61ce2753c0a4a21c9a4ffb9cedf5b8cdb853cde23ae49` and
   `cc8699da72bcdfd97213205fff3377f0b4301dd844d3026ac0328947546c987e`,
   byte-identical to the pre-PR #276 revisions. The separate laboratory
   maintenance campaign has since replaced that installation with the reviewed
   `552e9dc` build; the installed modules now hash to
   `e8b09adbe46f5c8378e450b488cf40050d1639cfdcb5b501746105928cdf5921` and
   `ac3e46e0dd468c2b52cdeb31df84625458c58a8c59d55649bf9617e7949bddf3`,
   identical to this checkout. That maintenance PR is still open and unmerged,
   and its `deskmate-lab preflight` provenance command is not in the installed
   `552e9dc` build. The requalification runner now refuses any installed
   controller that differs from its checkout; this campaign did not replace or
   modify the shared installation.
2. **Invoked implementation.** The campaign imports the repository source at
   the correction head. `deskmate-lab launcher` reports
   `src/deskmate_formats/lab/launcher.py` with the same
   `ac3e46e0dd468c2b52cdeb31df84625458c58a8c59d55649bf9617e7949bddf3`, and the
   imported `launch()` contains the `resources.default_registry()` resolution.
3. **Campaign registration.** The registry admits only lowercase campaign and
   branch tokens (`[a-z0-9][a-z0-9/_-]{0,127}` in `lab/resources.py`). This
   campaign's branch `freebuff/format-FR01B-filer-writer-expansion` is refused
   with `ResourceError: invalid campaign branch` by the installed, worktree and
   `origin/main` validators alike. Registering a lowercase stand-in would name a
   branch that does not exist, so none was used. The open maintenance PR would
   admit the case difference in the branch pattern only, after merge and a
   further controlled reinstall; until then this campaign cannot register.

No campaign could be registered and no reservation created: no emulator was
requested, no reservation is held and no guest was started for the correction.
The repaired-clone driver residency check, the pointer calibration and the
A0–A4 requalification are therefore **blocked, not performed**. Unblocking
needs the maintenance change merged and installed, or an operator decision on
how to record the branch, followed by separate native-execution authorization.

### Readiness gates after the second review (2026-12-08)

A second read of the runner and preflight builder found that the first gate
checked only the disk digest and was too easy to satisfy with the wrong parent
or an uncertain reservation. The offline corrections are:

- **Registration.** The runner applies the registry's own campaign-branch
  pattern to the checked-out branch, then requires the default registry to hold
  this campaign on that same branch. A refused branch, an unregistered campaign
  or a different registered branch stops the run before any reservation.
- **Controller.** The imported launcher must resolve the default registry, and
  the installed `launch.py` and `launcher.py` must be byte-identical to this
  checkout. A stale shared installation is refused, not replaced or bypassed.
- **Receipt binding.** A readiness receipt must name this campaign, this base
  trial, the sealed ancestor, the disk digest, the boot configuration and NVRAM
  digest, the same launcher build and the published `MDIAG.COM` digest. It must
  also record how `INT 33h` presence was established: `MDIAG` refuses to install
  its record unless function 0 returns `FFFFh`.
- **Post-clone recheck.** The same receipt is revalidated against the actual
  clone's disk and machine digest before a reservation is requested, so a
  parent swapped after validation cannot stand in.
- **Ownership.** A supplied reservation must match this campaign, controller,
  instance, machine path, port and `reserved` state. The launch must settle
  `running` with a PID, and its spawn receipt must name the same reservation,
  instance, port and launch ticket with a collected process identity.
- **Release order.** The reservation is released only after the process is
  verified stopped. A failed or unverified stop, a failed replay or an uncertain
  launch leaves it held and writes the receipt with that state.

These gates are portable controls, not native evidence. `preflight.py` has not
been run against a live guest because the campaign still cannot register, and no
emulator was requested to test it.

### The fixture manifest reported the appended value count as the record total

`make_manifest.py` derived the Records → Count total from `len(fields)` — the
number of values appended in the trial — so A1, A3 and A4 were published as
"1 selected of 1" while this report recorded 2 of 2. The publisher now derives
the total from the **saved database**
(`filer.parse_bytes(...).table('DATA')`), refuses generation when that total
disagrees with the retained native observation, and keeps the three quantities
separate:

| Specimen | Appended values | Records selected | Records total |
| --- | ---: | ---: | ---: |
| A1 second record | 1 | 2 | 2 |
| A2 third record | 3 | 3 | 3 |
| A3 leading sort key | 1 | 2 | 2 |
| A4 duplicate sort key | 1 | 2 | 2 |

Fixture bytes and SHA-256 are unchanged; only metadata was regenerated.
`make_manifest.py --check` repeats the reconciliation from the committed files
without the private lab, and `tests/portable/test_filer_writer_expansion.py`
covers the derivation, the original defect and the multi-record specimens.

### Published exemplar

[`ui.filer.fr01b-two-record-count.png`](../../website/src/assets/reference/format-fr01b/ui.filer.fr01b-two-record-count.png)
shows native Filer's own message — "2 records are selected out of the 2 in the
file" — for the A1 save, and is registered in
[`website/reference-images.json`](../../website/reference-images.json). It is a
documentary capture from the **original, pre-preflight** A1 session and is
captioned that way: it corroborates the record count, not the missing
preflight. No corrected-session capture exists because the requalification was
blocked.

## Environment, sessions and receipts

| Item | Value |
| --- | --- |
| Machine | Tandy 1000 RSX, i386SX 25 MHz, 4,096 KiB, 86Box automation build, seed 1 |
| Transport | Authenticated loopback socket, port 8791, headless launch, held at 0 ms |
| Parent images | Stopped FR-01 (`rsx-filer-text-20261117-f-clean-one`) clones |
| Sessions | 6 launches; 5 preserved receipts, 206,368 ms of emulated guest time; **no mouse preflight** |
| Captures | 31 framebuffer PNGs, private |
| Extraction | 7-Zip on each stopped image; whole-tree SHA-256 manifests |

One `a2-third-after` launch stayed at the BIOS screen for the whole replay: the
12 s boot step of the FR-01 action list was too short on that clone, nothing was
typed into DOS, and the disk was unchanged. The trial was discarded as a
harness-timing artefact, the boot step was raised to 22 s with a DOS screenshot
before any copy, and the trial was rerun from a fresh clone. Its first receipt
was overwritten by the rerun and is not counted.

The runner is
[`experiments/fr01b-filer-writer-expansion/run_trial.py`](../../experiments/fr01b-filer-writer-expansion/run_trial.py).
It imports the qualified FR-01 campaign automation for clone, launch, replay,
stop, extraction and whole-tree comparison, and adds only this campaign's
private roots, port and candidate actions. Guest control is the authenticated
socket only; no host input was injected.

## Phase A — native observation of a nonempty-table append (preflight not completed)

Every trial cloned a stopped parent, copied one candidate over
`C:\DESKMATE\QRECORD.FIL` from a virtual floppy, opened `QRECORD.FIL` through
Filer's file list, ran Records → Count, dismissed the count, and closed the
form with Escape. The disk was then extracted and the saved database compared
with the candidate byte for byte.

| ID | Candidate | Parent | Fields, asserted position | Native Count | Saved = candidate |
| --- | --- | --- | --- | --- | --- |
| A0 | none (negative control) | one-record | — | 1 of 1 | disk unchanged |
| A1 | second record, key sorts after | one-record | `M9K2`, position 1 | 2 of 2 | **yes** |
| A2 | third record | empty, two appends | `F7Q9`, `M9K2` @1, `Z9Q5` @2 | 3 of 3 | **yes** |
| A3 | key sorts before existing | one-record | `A1B2`, position 0 | 2 of 2 | **yes** |
| A4 | duplicate sort key | one-record | `F7Q9`, position 1 | 2 of 2 | **yes** |

Exact results:

| ID | Size | SHA-256 of the application-saved file | Published fixture |
| --- | ---: | --- | --- |
| A1 | 8,192 | `53141732b04fdfe7ef5b9a1f8684ce0c97d6b8441b58a0dc3d731dc9e5f52fb5` | `filer/qrecord-native-append-second-20261207.fil` |
| A2 | 8,192 | `c402122c9207d4897a4fd5c520497f501b7ec6a0e51c10c6c289fb3a303bb2b5` | `filer/qrecord-native-append-third-20261207.fil` |
| A3 | 8,192 | `9f390236c06bf7fb5b3f803aade7212371481ff46d18d45f61a65ac8745d6d2a` | `filer/qrecord-native-prepend-first-20261207.fil` |
| A4 | 8,192 | `5d485cbc97d8d12718c1c0d5d585f31ef0906215ea321fe23df258ed0e908add` | `filer/qrecord-native-duplicate-key-20261207.fil` |

What the four results establish:

- **A nonempty-table append was observed as native-accepted, not extrapolated.**
  The application re-saved the writer's bytes unchanged, which is stronger than
  "opened": a silent rewrite would have produced a different digest. The
  original sessions lacked the preflight, so this is observed native behavior
  plus offline structural verification, not policy-compliant qualification.
- **Physical order is independent of index order.** A3 puts `A1B2` (ID 17) in
  the index ahead of `F7Q9` (ID 16) while the rows stay in append order. Native
  Filer preserved both the physical and the index arrangement exactly, so the
  writer's "assert the tuple position, append the row physically" contract
  matches the measured behaviour for both a leading and a trailing key.
- **Equal keys are representable.** A4 shows two tuples with the same `K`
  value, IDs 16 and 17 in that order. The writer does not need a uniqueness
  rule for this profile; the caller still owns the position assertion, because
  the writer cannot compare application collation and does not claim to.
- **A2 shows a third record on one DATA page and one index page**, so the
  measured profile's page assumptions still hold at three rows.

The A0 control reopened the native one-record file, counted it and closed with
the whole extracted tree byte-identical to its parent, so the session harness
itself writes nothing on a read-only pass.

Not attempted in this phase: a record whose **field value** fills the declared
22-byte width natively, and a row that forces the DATA page boundary. The
portable tests cover the width boundary; no native session delivered a
twenty-two-character value.

## Phase B — conditional Find

**Not performed.** The FR-01 blocker was that the Find dialog's operator radios
are outside the keyboard focus order and the shipped 3.05 image never loads
`MOUSE.COM`. A dedicated pointer facility was qualified on 2026-11-28
([graphical input qualification 001](graphical-input-qualification-001.md)):
`deskmate_formats.automation.pointer` delivers relative motion and button
state, calibrates per axis against the guest's own `INT 33h` diagnostic and
requires a fresh diagnostic sample before a click counts. Using it requires
loading the shipped driver, calibrating both axes for this dialog, and a
verified completed-move check before each click.

That work was not started in this campaign's budget. No predicate was
fabricated, no dialog was opened, and no result is inferred from a closed
dialog. G13 and G14 stay **blocked**, with a concrete route: drive the Find
operator radios with `pointer.py` on a two-record clone, record selected and
total counts plus before-and-after hashes, and treat a byte change from Find as
a separate finding.

## Phase C — index routing and page boundaries

Read-only analysis of the two committed multi-page specimens
([`analyse_boundaries.py`](../../experiments/fr01b-filer-writer-expansion/analyse_boundaries.py)).
No new native session was needed.

The 175-record CARMAINT specimen has DATA pages `[8, 14, 16, 17]` and index
pages `[9, 15]`. Its DATA descriptor carries the sort ordinals `3, 1`
(Car, then Date), and the index groups read:

| Page | Group | Routing key | Tuples | First key | Last key |
| ---: | ---: | --- | ---: | --- | --- |
| 9 | 0 | `R017 01 01 00…` | 20 | `ALFA2` | `R017` |
| 9 | 1 | `R037 01 01 00…` | 20 | `R018` | `R037` |
| 9 | 2 | `R057 01 01 00…` | 20 | `R038` | `R057` |
| 9 | 3 | `R077 01 01 00…` | 20 | `R058` | `R077` |
| 15 | 0 | `R097 01 01 00…` | 20 | `R078` | `R097` |
| 15 | 1 | `R117 01 01 00…` | 20 | `R098` | `R117` |
| 15 | 2 | `R137 01 01 00…` | 20 | `R118` | `R137` |
| 15 | 3 | `FF…FF 00` (sentinel) | 35 | `R138` | `ZULU7Q9` |

Established from these bytes:

1. **The routing key is the sort-key prefix of the group's last tuple.** It is
   `database.index_prefix(fields, ordinals)` — each sort field up to the
   ten-byte budget, each followed by `0x01`, zero-filled — which is exactly the
   check the shared parser's `_routing` performs. The key is an upper bound for
   its group: the next group starts strictly after it.
2. **No record or key is duplicated across the boundary.** The two pages' ID
   sets are disjoint (17–96 and 16–190); page 9 ends at `R077` and page 15
   starts at `R078`. The only non-`R` keys (`ALFA2` on page 9, `ZULU7Q9` on
   page 15) fall on the side their collation requires.
3. **The last group of the last page is the open, sentinel-routed group.** Its
   ten routing bytes are `FF…FF 00`, and it absorbs the remaining 35 tuples,
   including keys on both sides of the chunk boundaries of the earlier groups.
   Each earlier group is closed by writing its last key as the route.
4. **Groups are filled to 20 tuples, not to the 41-slot capacity.** Every
   closed group on both pages holds exactly 20; only the open group holds more.
   With four fixed 246-byte groups per page this means a rebuilt page carries at
   most 4 × 20 = 80 tuples before a new group would be needed on the next page.
5. **The chain entries change, the page layout does not.** The directory keeps
   `DATA` index ordinal `9`; page 9's third header link word moves from `FF8`
   (end of chain) to `F` (page 15), and page 15 ends the chain. DBCOLS, LAYOUTS
   and GRAPHICS pages are byte-identical to the three-row control.

What remains bounded: the exact live-row count at which the second index page
appears. The corpus brackets it only at 3 and 175 rows; the 20-per-group
rebuild rule predicts 81, and 80/81 native controls would settle it. The writer
still refuses any multi-page index and any second populated group, so no
unsupported profile is emitted.

## Phase D — identifier and schema boundaries

**Record identifiers above 255.** The FR-01 inference that "the row marker's
second byte caps framing at 255 live rows" was already corrected by
[FR-03](home-organizer-container-20261129.md): the framed ID is a two-byte
big-endian field whose high bits carry the row type, and one Home Organizer
table holds more than 300 indexed IDs. For Filer specifically the live corpus
tops at ID 190 (175 rows), so no Filer specimen reaches the 256 boundary and
none is claimed. The writer keeps its `0 <= record_id <= 0xFF` guard because
its own profile is a one-byte-derived construction over a single index page;
that guard is a property of this writer, not of the container.

**G22 — independent numeric schema.** Not executed in this budget. `DESK
FORMSET` with a numeric field, its empty database, its one-record database and
the schema delta against the QRECORD `K` profile remain unmeasured, so the
writer still refuses every `N` column (`unsupported_column_type`). No numeric
encoding is inferred.

**Cross-version comparison.** Not executed. No earlier Filer release was
launched and no 3.0/3.03 specimen was compared.

## Phase E — shared DMDB implications

| Observation (this campaign) | Bearing on H-DB1 |
| --- | --- |
| Two index pages use the same 40-byte header, four 246-byte groups and six-byte tuples as every one-page table | Structural support for a shared index format |
| The routing key is the sort-key prefix of a group's last tuple, computed from directory ordinals | Shared grammar, not Filer policy: the shared reader already validates it |
| Native rebuild fills each group to 20 tuples and leaves the last group sentinel-routed | **Allocator behaviour**, measured once for Filer; not transferable |
| Nonempty append and leading-key insertion are accepted byte-identically | Confirms the writer's "append row, place tuple" model for this application only |
| Equal keys coexist as separate tuples | Index policy is application-specific; Calendar and Address Book must not inherit it |

Separation:

- **Application-specific policy:** when the index is rebuilt (close), the
  20-tuple chunking, the choice of sort ordinals (`3, 1` for CARMAINT), and the
  decision that equal keys keep insertion order.
- **Shared structural grammar:** page size, directory page, DBCOLS self-schema,
  four index groups of 246 bytes with 41 six-byte slots, packed-12 chains,
  two-byte typed record ID, row framing. The routing-prefix rule is part of
  this layer.
- **Static resource observations:** `FILER.PDM`, DMMDSERI/DMMDB remain the only
  evidence for implementation identity; nothing here adds a runtime trace.
- **Unresolved hypotheses:** whether other applications rebuild their indexes
  at 20 tuples per group; whether the second index page appears at 81 rows
  everywhere; how a multi-page index is updated in place rather than rebuilt.

DBrepair was not invoked: no measured malformed input needed a fresh oracle,
and its qualification remains bounded to the Filer corpus.

### Recommendations for FR-03 (Home Organizer) and FR-08 (Calendar)

- **FR-03:** its 44 descriptors already carry two-byte IDs above 255. The
  discriminating experiment for H-DB1 is now sharper: create, insert and delete
  in one Home Organizer table and record (a) whether the index is rebuilt at
  20 tuples per group, (b) whether the routing prefix uses its own directory
  ordinals, and (c) whether equal keys keep insertion order. If any differ from
  Filer, the 20-tuple chunking is application policy, not engine behaviour.
- **FR-08:** Calendar's measured index repartition (`41 → 20 + 21`) is a
  *different* shape from Filer's 20-tuple chunking, so the two must not be
  treated as one operation. FR-08 should record its routing prefixes and group
  sizes at the same points it already records page occupancy, and should test
  whether a second index page is ever produced.
- Neither campaign should inherit this writer's single-page and one-byte-ID
  guards as if they were container rules.

## Writer change

`deskmate_formats.filer_writer.append_record(source, fields, *, index_position=None)`
now accepts **any** position from `0` to the live tuple count when the table is
nonempty, instead of only the final position. The row is still appended
physically; the tuple at the asserted position is written and every tuple after
it shifts up one six-byte slot inside the same group. New refusals:

| Check | Refusal code |
| --- | --- |
| A position that is not an integer, is negative, or exceeds the live tuple count | `unsupported_index_position` |
| A shift that would overflow the populated group's 41 slots | `index_group_full` (unchanged) |
| A non-clear slot immediately after the shifted run | `unsupported_index_state` |

The post-write verification was extended to expect exactly that shift: every
pre-existing tuple must still carry its own page, in-page offset and identifier,
with `index_offset` advanced by six bytes when it follows the insertion, and the
owned-byte comparison now covers the whole shifted run. No other behaviour,
profile check or refusal changed, and `deskmate_formats.database` and
`filer.parse_bytes` are untouched.

## Experiment matrix

| Cell | Status |
| --- | --- |
| A0 no-edit control on the native one-record file | **measured**: disk byte-identical |
| A1 append second record, key after | **measured**: native save byte-identical |
| A2 append third record | **measured**: native save byte-identical |
| A3 append key sorting before existing | **measured**: native save byte-identical |
| A4 duplicate sort key | **measured**: native save byte-identical |
| A5 22-byte field value natively | **unperformed** (portable boundary only) |
| B1 Find, one match | **blocked**: operator control needs the pointer facility |
| B2 Find, no match, cancel | **blocked**: same |
| B3 Find cancellation control | **blocked**: same |
| C1 routing-key construction | **measured** from native specimens |
| C2 duplicate/overlap across index pages | **measured**: none |
| C3 root and secondary page references | **measured**: chain word and directory ordinal |
| C4 exact split threshold | **bounded**: 3 rows one page, 175 rows two; 20-tuple rule predicts 81 |
| C5 ordering or length effect on the split | **unperformed** |
| D1 Filer record identifiers beyond the one-byte row framing (the 241st record would need identifier 256) | **unperformed**; container-level answer cited from FR-03 |
| D2 G22 numeric schema | **unperformed** |
| D3 cross-version | **unperformed** |

## Publication and licensing

The four native-saved databases are **synthetic-data** fixtures created by
native Filer from a tool-generated QRECORD schema. They are published under the
standing synthetic-research grant with exact size and SHA-256, the candidate
digest, the parent fixture digest, the generation command and the trial that
produced them, in
[`tests/fixtures/application-generated/manifest.json`](../../tests/fixtures/application-generated/manifest.json),
each with a GPL-3.0-or-later OR CC-BY-4.0 REUSE sidecar. They contain no
CARMAINT artwork, no commercial binary and no personal data. Guest disks and
private receipts stay outside Git. One documentary capture is published after
review — the A1 Records → Count message that corroborates the corrected record
total, registered as `ui.filer.fr01b-two-record-count` with a provenance caption
and a `LicenseRef-DeskMate-Documentary-Capture` sidecar. The remaining captures
stay private because they add no result beyond the hashes and the one published
message.

## Limitations

- One installation (DeskMate 3.05.00 on the Tandy 1000 RSX profile), one
  one-column `K` schema.
- Native acceptance covers four append shapes; no native test delivered a
  maximum-width value, a page boundary or `DATA` growth.
- The 20-tuple chunking and the 81-row split are **inferred** from two
  specimens, not bracketed by a control.
- Conditional Find, G22, cross-version and the routing-prefix behaviour of other
  applications are unmeasured.
- The Phase C analysis reads committed native specimens only; it is not a new
  native observation.
- One discarded launch is recorded rather than silently retried: the boot step
  was too short, the disk was unchanged, and the trial was rerun from a fresh
  clone.
- **The five trials ran without the mandatory mouse-readiness preflight.** The
  native evidence therefore stands with that deficiency; it is not requalified.
  The corrected runner and the version-2 receipt are in place, and the installed
  controller now admits the campaign's mixed-case branch, but no requalification
  has been authorized or performed.

## Reproduction

```sh
PYTHONPATH=src python -m unittest discover -s tests/portable -p test_filer_writer.py
PYTHONPATH=src python -m unittest discover -s tests/portable -p test_filer_example_specimens.py
PYTHONPATH=src python experiments/fr01b-filer-writer-expansion/analyse_boundaries.py
PYTHONPATH=src python experiments/fr01b-filer-writer-expansion/make_manifest.py --check
PYTHONPATH=src python experiments/fr01b-filer-writer-expansion/run_trial.py --list
# Native trials additionally need a readiness receipt and a lab reservation:
#   python experiments/fr01b-filer-writer-expansion/preflight.py --controller <id> --token-file <path>
#   python experiments/fr01b-filer-writer-expansion/run_trial.py <trial> \
#       --preflight local-results/fr01b/preflight/mouse-readiness.json \
#       --controller <id> --token-file <path>
python tools/verify_format_readiness.py
python tools/audit_repository.py
```

The trial runner needs the private lab: the stopped FR-01 parent images, the
86Box automation build and its own socket on port 8791.

## Requalification preparation — 2026-12-13

The laboratory maintenance campaigns merged (PR #284) and deployed (PR #288) the
reviewed controller `a47bb6c`. Measured on this host from outside the checkout
with the owning
interpreter, `-I` and `PYTHONPATH` unset, the installation reports `verdict:
verified`, `origins.kind: installed`, 148 modules and installation digest
`d47e55d4b0a46ce612a773eff5dbf6cf185580033b891db6accb8aa02144c47b` under
`package-tree-sha256-v1`, with wheel `be58fdc676a08cf0eea3162c32dc2d96a4c430fde5df5307509445359aaaa9b5`
and no shadow installation. That is the reviewed reference, not this branch: the
campaign checkout differs from it only in `filer_writer.py`.

Four corrections replace the earlier two-module controller check and the
version-1 receipt. The fourth answers independent review of the six-module
execution allowlist: a list of executed modules cannot cover a dependency nobody
listed, and the runner imports `automation.pointer` directly.

- **Whole-package controller gate.** `controller_gate.py` asks the installed
  controller's own provenance interface for the installation identity and refuses
  anything but the approved digest, scheme, module count, wheel hash, `verified`
  verdict, `installed` origin and exit code 0. It then verifies the executed
  code: an isolated subprocess imports the modules FR-01B uses and reports the
  whole import closure (14 modules, digest `eed6d019…5b34633`), the campaign
  package tree is compared with the installation with only `filer_writer.py`
  permitted to differ, and every module this process imported must be the
  installation's bytes. A stale `automation.pointer` module, a stale transitive
  dependency, an unexpected module origin, an unexpected checkout module, a
  matching checkout beside a stale installation, an editable or ambiguous
  installation, an incorrect expected digest, an inventory-only run, a shadow
  installation, an unreadable provenance report and a non-zero exit are each
  refused, and `tests/portable/test_filer_writer_expansion.py` covers each case
  against disposable synthetic trees.
- **Version-3 readiness receipt.** `preflight.py` binds the campaign, the
  checked-out mixed-case branch, the controller source commit, scheme,
  installation digest, module count, wheel hash and verified origin, the
  verified execution route, the base disk and machine identity, the sealed
  ancestor, the launcher and diagnostic builds, the driver residency and
  `INT 33h` evidence and the per-axis pointer calibration. It marks the receipt
  `evidence_kind: measured` and re-runs the contract on its own output.
  `run_trial.py` recomputes the route and revalidates every binding when it
  consumes the receipt, so a receipt cannot move between campaigns, branches,
  controller revisions, execution routes or machines, and a synthetic
  observation cannot qualify a trial.
- **Separate requalification evidence.** The runnable trials are now
  `rq-a0-control` and `rq-a1` to `rq-a4`; their receipts, captures, candidates
  and extracts go to `local-results/fr01b/requalification/`. The original
  identifiers are preserved as historical evidence and are refused by the
  runner, so a requalification cannot overwrite or silently supersede the
  preflight-deficient observations.

**No native work was performed.** The 2026-12-13 session registered nothing,
took no reservation, launched no emulator and used no `--attest-stopped`. The
executable procedure for a separate approved run — installed-controller
verification, registration on the real branch, ownership and disposable-machine
preparation, mandatory preflight, A0 then A1–A4, count and save verification,
evidence capture, verified shutdown and authorized release — is
[`fr01b-requalification-20261213.md`](fr01b-requalification-20261213.md).
A successful run would establish policy-compliant native acceptance for the four
append shapes; it would not establish the 81-row second-page threshold,
conditional Find, G22, Filer record identifiers beyond the one-byte row framing or
cross-version behaviour.
