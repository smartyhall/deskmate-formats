# Filer index allocation and rebuild at group and page boundaries

Campaign `format-fr01c-filer-index-boundaries`, 2026-12-14. Branch
`freebuff/format-FR01C-filer-index-boundaries`, worktree
`.worktrees/freebuff-format-FR01C-filer-index-boundaries`, base commit
`fb7c5080cd4182ef989534334879134a4d660588` (the merge of
[PR #290](https://github.com/smartyhall/deskmate-formats/pull/290), which
completes FR-01B). This report continues
[the FR-01B writer expansion](filer-writer-expansion-20261207.md) and
[its native requalification](fr01b-requalification-20261213.md); it repeats
none of their measurements.

Matrix campaign `fr01c-filer-index-boundaries`; readiness row `filer.030500`.

## Answer in one paragraph

The FR-01B hypothesis was that native Filer rebuilds index groups in chunks of
20 tuples, four groups per page, so a second DATA index page would appear at the
81st record. **Both halves are wrong for the measured profile.** Native Filer
fills each group to its 41-slot capacity and opens the next group only when the
previous one is full; a second index page appears at the **165th** tuple, when
four groups of 41 are full, not at the 81st. Every routing key in this profile
stays the sentinel `FF…FF 00`, because the measured DATA descriptor declares no
sort ordinal, and a finite route is the sort-key prefix of a group's last tuple.
The 20-tuple chunking in the 175-record CARMAINT specimen is therefore a
property of *that* table's routed, sorted index, not of Filer's allocator. The
writer now reproduces the measured boundaries exactly: all fifteen native growth
saves in this campaign, from 2 to 165 records, are **byte-identical** to the
writer's output, and native Filer opened, counted and re-saved two writer-built
candidates (42 and 165 records) unchanged.

## Measured results

### Environment and readiness

| Item | Value |
| --- | --- |
| Machine | Tandy 1000 RSX, i386SX 25 MHz, 4,096 KiB, 86Box automation build, port 8793 |
| Base | `fr01c-mouse-base`, a clone of the sealed one-record parent `rsx-filer-text-20261117-f-clean-one` |
| Base image SHA-256 | `ca557599bb0b6b7ef9169d378bab65f8d52c0dcb54f9f797ca49b1f3b31aefa9` |
| Base machine SHA-256 (config + NVRAM) | `b0d05bd0ddac505d1c7d771c184d4ef7ab8e06c311d7b09e74f045438eb72145` |
| Driver | Logitech Mouse 6.00 at `C:\DOS\MOUSE.COM`, resident, `INT 33h` present |
| Diagnostic | `MDIAG.COM` `b79d1f13…bf6066`, record advancing before every Filer session |
| Pointer calibration | completed, per axis, in the readiness session |
| Controller | `ctl-0239cf90088c`; reviewed installation `a47bb6c`, verified, installed, 14-module closure, `filer_writer.py` the only campaign-permitted difference. CI-OPT-004 changed one packaged module after that installation was built (`supervisor/repository_audit.py`, outside the execution closure); the gate accepts it only at its exact reviewed digest, and the reviewed installation stays the executed controller, so no redeployment was needed. That allowance was updated after review for [application library 004](../evidence/application-library-004/README.md): the packaged audit mirror gained the campaign's path-specific Outliner `.out` and Macro Companion `.dat` fixture allowlist and is pinned at SHA-256 `1c51567c…12f5a1`, with the execution closure unchanged. |
| Schema | QRECORD: DBCOLS, LAYOUTS, DATA; one `FTXT_A` column, kind `K`, 22 bytes; no DATA sort ordinals |
| Sessions | 2 preflight launches, 21 native trial launches (16 growth controls, 4 writer candidates, 1 contract probe), 2 unsuccessful reopening attempts, 0 held reservations, `--attest-stopped` not used. That is 25 launches and releases and 2,506,486 ms of emulated guest time; the 23 sessions used as evidence account for 2,385,740 ms and the two attempts for 120,746 ms. |
| Window | Visible emulator window is the launcher default and `--headless` is an explicit caller choice. The sixteen growth trials and the two first-round candidate trials ran headless, as their receipts record; the five 2026-12-14 acceptance and probe sessions ran with a visible window. |

Every trial cloned the same mouse-ready base, re-proved the resident diagnostic
inside the guest before Filer started, and ended with a verified shutdown and a
released reservation.

### The group boundary is 41 tuples, not 20

Each trial grew the base's one-record `QRECORD.FIL` with native record inserts
and then read the saved file. Occupancy is the number of index tuples in each
subdivision, in page then group order.

| Trial | Records | Index pages | Group occupancy | DATA pages | File size |
| --- | ---: | --- | --- | --- | ---: |
| `n-t002` | 2 | [7] | 2, 0, 0, 0 | [6] | 8,192 |
| `n-t019` | 19 | [7] | 19, 0, 0, 0 | [6] | 8,192 |
| `n-t020` | 20 | [7] | 20, 0, 0, 0 | [6] | 8,192 |
| `n-t021` | 21 | [7] | 21, 0, 0, 0 | [6] | 8,192 |
| `n-t040` | 40 | [7] | 40, 0, 0, 0 | [6] | 8,192 |
| `n-t041` | 41 | [7] | 41, 0, 0, 0 | [6] | 8,192 |
| `n-t042` | 42 | [7] | 41, 1, 0, 0 | [6] | 8,192 |
| `n-t079` | 79 | [7] | 41, 38, 0, 0 | [6] | 8,192 |
| `n-t080` | 80 | [7] | 41, 39, 0, 0 | [6] | 8,192 |
| `n-t081` | 81 | [7] | 41, 40, 0, 0 | [6] | 8,192 |
| `n-t082` | 82 | [7] | 41, 41, 0, 0 | [6] | 8,192 |
| `n-t164` | 164 | [7] | 41, 41, 41, 41 | [6, 8] | 9,216 |
| `n-t165` | 165 | [7, 9] | 41, 41, 41, 41, 1, 0, 0, 0 | [6, 8] | 10,240 |

So a group at 19, 20 or 21 tuples is one open group of that size, and nothing is
redistributed at 20. The first new group appears at the **42nd** tuple, after
the first group's 41 slots are full.

### The second index page appears at the 165th tuple

At 164 tuples all four groups on index page 7 hold 41 tuples. The 165th tuple
goes to page 9, which the save appends at the end of the file:

| Byte fact | 164 records | 165 records |
| --- | --- | --- |
| Index chain | `[7]`, `page_link(7) = FF8` | `[7, 9]`, `page_link(7) = 9`, `page_link(9) = FF8` |
| DATA chain | `[6, 8]`, `page_link(6) = 8` | unchanged |
| Extent marker | header word 9 = `FFF` | header word 10 = `FFF`, word 9 = `FF8` |
| Page 9 content | absent | 40 sentinel routing bytes, then one six-byte tuple |
| Tuple | — | page 8, in-page offset 296 (`0x128`), ID `0xB4` (180) |
| Routing keys | all sentinel | all sentinel, including the new page |

The new tuple starts at in-page offset 296, not at 40: the second DATA page holds
38 eight-byte rows, and the 165th record's row is the last of them. The new
*index* page, by contrast, does start its first tuple at offset 40, after the
four ten-byte routing keys. **No record appears on two pages**, the page order
follows tuple order, and the directory's DATA index token stays `7` (the chain
head).

### Group capacity, not a chunk size, decides the boundary

Four groups of 41 tuples give 164 tuples per page. The 80/81 prediction assumed
four groups of 20. Both numbers are consistent with the byte layout — a page
holds at most four groups and a group at most 41 tuples — so the page boundary
is a function of the *group-fill policy*, and that policy differed between the
two measured schemas:

| Specimen | DATA sort ordinals | Group fill | Routing keys | Tuples on the first index page |
| --- | --- | --- | --- | ---: |
| CARMAINT growth, 175 records (native, 2026-11-29) | `3, 1` | 20 | finite, last group sentinel | 80 |
| QRECORD growth, 165 records (this campaign) | none | 41 (full) | all sentinel | 164 |

**Established:** the two measured tables fill groups differently, and the
routing key needs a declared sort ordinal. **Hypothesis, not measured:** that a
table with sort ordinals is rebuilt into 20-tuple routed chunks *because* it has
a routed index, while a table without ordinals fills each group and leaves it
sentinel-routed. One specimen stands on each side of that hypothesis; this
campaign measured only the no-ordinal profile.

### Ordering does not move the boundary

`n-t042-desc` inserted the same 41 keys as `n-t042` in descending order. The
saved file has the same boundary — groups 41 then 1 — and the same physical and
index order:

| Fact | Ascending trial | Descending trial |
| --- | --- | --- |
| Physical rows | `F7Q9`, `R016` … `R056` | `F7Q9`, `R056` … `R016` |
| Index order | `F7Q9`, `R016` … `R056` | `F7Q9`, `R056` … `R016` |
| Groups | 41, 1 | 41, 1 |

Native Filer appended each new tuple at the end of the open group and did not
collate the table on close. The writer's contract — the caller asserts the tuple
position, the row is appended physically — therefore matches the measured
behaviour, and the assertion is the *stored* order, not a collation.

### Key length does not move the boundary

`n-t165-w6` grew the same table with six-character keys and reached the same
structure: index pages `[7, 9]`, groups 41, 41, 41, 41, 1, DATA pages `[6, 8]`,
10,240 bytes, all routing keys sentinel. Tuple slots are six bytes and group
capacity is 41 regardless of key width; key width only changes how many rows fit
a DATA page.

### A full DATA page continues on a new page

At 127 eight-byte rows the first DATA page is full: 127 × 8 bytes plus the
`0x03` terminator fill 1,017 of 1,024 bytes. The 128th row starts at offset 0 of
page 8, which is appended at the end of the file, page 6 keeps its own `0x03`
terminator, and the chain and extent words follow the same rule as the index
page. At 164 records the file is 9,216 bytes with DATA pages `[6, 8]`.

A separate probe grew 22-character values, but the guest form accepted only 18
characters per entry, so 40 such records still fit one DATA page. That is a
limitation of the keyboard entry path, not of the format; the writer's wider
rows follow the same measured capacity rule, which this campaign measured at
eight-byte rows only.

### The strict reader still refuses these files, by design

`filer.parse_bytes` reads record identifiers `0x10..0x7F` and one index page. A
165-record QRECORD file has identifiers 16–180 and two index pages, so the
shared reader refuses it as `unsupported_layout`. That is a bounded-profile
limit of the reader, not a defect in the saved files: native Filer reopens and
counts them, and the writer's own verification reads the same structure with the
measured grammar.

The writer's row framing carries the record identifier in **one byte**, so the
last record it can number is the 240th (identifier 255). A 241st record would
need identifier 256 and is refused as `unsupported_record_id`. The limit is the
identifier width, not a count of 255 live rows: the measured 165-record file
already numbers records above 127, which is why the shared reader refuses it. Widening the shared reader would change a module outside this
campaign's permitted writer difference and is left to a separate campaign.

## Writer change

`deskmate_formats.filer_writer.append_record` now accepts and reproduces the
measured boundaries. Measured support added:

| Behaviour | Basis |
| --- | --- |
| A populated group may hold up to 41 tuples; several groups may be populated | `n-t041`, `n-t042`, `n-t082` |
| An append into a full group opens the next group on the same page | `n-t042` |
| An append into a full page appends a second index page, chains it and moves the extent marker | `n-t164`, `n-t165` |
| A full DATA page continues on a new appended page, each page keeping its own terminator | `n-t164` |
| Every routing key stays the sentinel; the writer never writes a finite route | all trials |
| Group, page, chain and extent words are the only structural bytes written | the byte comparison below |

Refusals that changed or appeared:

| Check | Refusal code |
| --- | --- |
| A position in an earlier populated group, or any position but the append when a group or page must be opened | `unsupported_index_position` (was `index_group_full` for a full group) |
| A DATA row that no longer needs a separate refusal: it continues on a new page | `data_page_full` removed |
| A key-routed group, or a short group that is not the last populated one | `unsupported_index_state` |
| A DATA descriptor that declares sort ordinals | `unsupported_layout` (finite routes are unmeasured for writing) |
| A record identifier beyond the one-byte framing (241st record) | `unsupported_record_id` (unchanged) |

The writer keeps its own bounded reader for the measured grammar, because the
shared parser refuses a chained index and identifiers above 127. Where the
shared parser can read the result — one index page, one DATA page, identifiers
below 128 — the writer additionally requires it to agree.

## Byte-for-byte reproduction and native acceptance

Each native save was compared with a candidate the writer builds from the same
one-record fixture, with the same values in the same insertion order:

| Trial | Records | Size | SHA-256 (native save = writer candidate) |
| --- | ---: | ---: | --- |
| `n-t002` | 2 | 8,192 | `9c9f27e5a9ae76ce6a651e7bcf6778d6e78f5f760f44acc25350d7c83d1b8edc` |
| `n-t019` | 19 | 8,192 | `2090faf2c72679c354cfdf0cc66a30d9f2166de84726865af131c3faf4caff64` |
| `n-t020` | 20 | 8,192 | `28ce515e9c2249f6b2296a07db1b79c0c57b63fc6437ae46a871958a238b070f` |
| `n-t021` | 21 | 8,192 | `cf6c6bb627353566c0df74638c4848614564cfca234260e6a264d90ff57a3942` |
| `n-t040` | 40 | 8,192 | `c6db6ae7898e1782d1bf163c22efcbf17a4398c674634e43782c443e9177101d` |
| `n-t041` | 41 | 8,192 | `38363d67613eafb97f48beafac6e0bb5258d8fc2e5b5a7feefd728722e1db5fc` |
| `n-t042` | 42 | 8,192 | `3e4f75afec6933f806da9b8e04e4ee5a416b2cea76546d8d86f546412d4441d3` |
| `n-t042-desc` | 42 | 8,192 | `da5a12943edaecfd48c4cac287173a0f9eb0affa364f02d882cde0891330f6f3` |
| `n-t079` | 79 | 8,192 | `6954abf49abfe8a5367391a936fc38c324e03841f716c5caa69372722ba4663a` |
| `n-t080` | 80 | 8,192 | `aa77ade9998d7b19db18548648bfc5381e0fcf24cd7a7bcb9e6b96aa563cbf9b` |
| `n-t081` | 81 | 8,192 | `8c76d55c2572ea90f01a3891585e8d614951721fd01688ee9919f84132cc564c` |
| `n-t082` | 82 | 8,192 | `7aeb2c13483d56e43f0ce3e449754c72d864b55e4d642732e0e4df3fca8434d7` |
| `n-t164` | 164 | 9,216 | `7d61c823d006a443697e0e693fe0a60e990369af22e8204e5be5146713e4393d` |
| `n-t165` | 165 | 10,240 | `d82da16991cfbb22f23921f3e7168a48e68104d456e99f2df525d9a10ad21a30` |
| `n-t165-w6` | 165 | 10,240 | `f7b055a80246e9e3b98e612c42584764267504229b78ca3b18f44b7d00a1720d` |

All fifteen are equal. Two writer candidates were then delivered to native
Filer on a virtual floppy, opened from the file list, counted and closed:

| Trial | Candidate | Native Count | Saved bytes equal candidate | Groups |
| --- | --- | --- | --- | --- |
| `w-t042` | 42 records, two groups | 42 of 42 | **yes** | 41, 1 |
| `w-t165` | 165 records, two DATA pages and two index pages | 165 of 165 | **yes** | 41, 41, 41, 41, 1 |

### Targeted acceptance: navigate, save and reopen

Independent review asked for more than open/count/close at the two boundaries.
Two further candidates were delivered the same way, then navigated, saved,
reopened, counted again and saved again. Navigation uses the Records menu's own
accelerators, which the contract probe trial `w-probe-menu` captured from the
open menu: `Ctrl+F` First, `Ctrl+N` Next, `Ctrl+P` Previous and `Ctrl+L` Last.
A bare Down key did not move the record in this form and is not used.

| Trial | Candidate | Navigated to | Reopen count | Saved bytes | Groups |
| --- | --- | --- | --- | --- | --- |
| `w-t042-nav` | 42 records | `Ctrl+L` reached `R056` (record 42, the only tuple in group 1); `Ctrl+P` reached `R055` (record 41, the last tuple in group 0) | 42 of 42 | equal to the candidate, 8,192 bytes | 41, 1 |
| `w-t165-nav` | 165 records | `Ctrl+L` reached `R179` (record 165, on index page 9); `Ctrl+P` reached `R178` (record 164, the last tuple on index page 7) | 165 of 165 | equal to the candidate, 10,240 bytes | 41, 41, 41, 41, 1 |

The reopened `w-t165-nav` save is SHA-256
`d82da16991cfbb22f23921f3e7168a48e68104d456e99f2df525d9a10ad21a30`, the same
bytes as the native `n-t165` growth save and the candidate. Both acceptance
sessions ran with a visible emulator window, recorded a verified shutdown and
released their reservation.

**Correction during the campaign.** The first pair of acceptance sessions could
not reopen the file: Escape saves and exits Filer to the DOS prompt, so the
reopen action list typed a file name at DOS. Those two receipts are retained privately as `local-results/fr01c/native/attempt1/` and are not used as evidence.
The reopen step now starts Filer again before opening the database, and the two
sessions reported above are the corrected runs. No other step changed.

**Cumulative accounting.** The campaign's receipts record 25 launches and 25
releases: 2 preflight sessions, 21 native trial launches and the 2 unsuccessful
reopening attempts, at 60,373 ms each. Readding the receipts gives 2,385,740 ms
for the 23 sessions used as evidence plus 120,746 ms for the attempts, which is
2,506,486 ms of emulated guest time in total. The attempts contribute to
resource usage only; no claim in this report depends on them and their receipts
stay private.

![Native Filer reports 165 records](/assets/reference/format-fr01c/ui.filer.fr01c-165-record-count.png)

*Native Filer 3.05, trial `n-t165`, 2026-12-14. The message reads "165 records
are selected out of the 165 in the file" after a session that grew the database
one record at a time. The file it counted holds four full 41-tuple index groups
on page 7 and one tuple on page 9, so the second index page exists at 165
records and not at 81.*

![Native Filer reports 42 records](/assets/reference/format-fr01c/ui.filer.fr01c-42-record-count.png)

*Native Filer 3.05, trial `n-t042`, 2026-12-14. The message reads "42 records are
selected out of the 42 in the file". The saved file holds 41 tuples in group 0
and one in group 1, which is where the measured group boundary falls.*

## Established, inferred and unmeasured

| Claim | Status |
| --- | --- |
| A QRECORD-profile index group fills to 41 tuples; a new group opens at the 42nd | measured (`n-t041`, `n-t042`) |
| A second index page appears at the 165th tuple, appended at the end of the file | measured (`n-t164`, `n-t165`) |
| Every routing key stays the sentinel in a table with no sort ordinals | measured (all trials) |
| Key length does not move either boundary | measured at 4 and 6 characters |
| Insertion order survives a save; Filer does not collate on close | measured (`n-t042`, `n-t042-desc`) |
| A full DATA page continues on an appended page | measured at eight-byte rows |
| The writer reproduces native saves at every measured boundary | measured (fifteen of sixteen controls byte-identical; the wide-row control is excluded) |
| Native Filer accepts a writer-built multi-group and multi-page index | measured (`w-t042`, `w-t165`) |
| A table with sort ordinals is rebuilt into 20-tuple routed chunks because it is routed | hypothesis from two specimens |
| Other schemas or Filer releases use the same 41-slot groups | unmeasured |
| Wide-row DATA growth in native Filer at 22-byte values | unmeasured; the form truncated entry to 18 characters |
| Conditional Find, G22 numeric schema, cross-version behaviour | unmeasured, unchanged from FR-01B |

## Limitations

- One installation (DeskMate 3.05.00 on the Tandy 1000 RSX profile), one
  one-column `K` schema without sort ordinals.
- Growth trials insert through the form; they do not exercise Sort, delete, or
  an in-place index update. Every measurement is of a rebuild on close after
  inserts.
- Twenty-five launches ran: two preflight sessions, twenty-one native trial
  launches (sixteen growth controls, four writer candidates and one contract
  probe) and two unsuccessful reopening attempts. The attempts produced no
  evidence and are excluded from every measured result; they are counted only
  in the 2,506,486 ms total resource figure. All four candidates were accepted
  natively, and the last two were also navigated, saved and reopened. The
  fifteen matching controls were verified by byte comparison against the
  writer's output, not by opening the writer's file in the guest; the sixteenth
  control (wide rows) is excluded because the guest form truncated its values.
- Navigation was exercised through the Records menu only, at the first, next,
  previous and last record. Scrolling, Find and Sort were not exercised.
- The 20-tuple CARMAINT chunking is cited from the earlier committed specimen,
  not re-measured here.
- The guest form accepted 18 of 22 characters for a typed value, so wide rows
  were not exercised natively.

## Evidence and publication

| Item | Location |
| --- | --- |
| Sanitized campaign evidence | [`docs/evidence/fr01c-index-boundaries-20261214.json`](../evidence/fr01c-index-boundaries-20261214.json) |
| Published native saves | `tests/fixtures/application-generated/filer/qrecord-native-*20261214.fil` |
| Manifest entries | [`tests/fixtures/application-generated/manifest.json`](../../tests/fixtures/application-generated/manifest.json) |
| Published captures | `website/src/assets/reference/format-fr01c/` |
| Private receipts, captures, candidates and extracts | `local-results/fr01c/` — outside Git |
| Readiness receipt | `local-results/fr01c/native/preflight/mouse-readiness.json` (private), sanitized copy beside it |

The six published saves are synthetic-data fixtures that native Filer produced
from a tool-generated QRECORD schema. They are published under the standing
synthetic-research grant with size, SHA-256, parent digest, generation command,
native count observation and structural summary. Guest disks, candidates and
private receipts stay outside Git. The two captures are ordinary documentary
screenshots of Filer's own message box with synthetic test data, published under
the 2026-11-21 documentary-image authorization.

## Reproduction

```sh
PYTHONPATH=src python -m unittest discover -s tests/portable -p test_filer_index_boundaries.py
PYTHONPATH=src python -m unittest discover -s tests/portable -p test_filer_writer.py
PYTHONPATH=src python experiments/fr01c-filer-index-boundaries/make_manifest.py --check
PYTHONPATH=src python experiments/fr01c-filer-index-boundaries/structure.py <file.fil>
python tools/verify_format_readiness.py
python tools/audit_repository.py
# With the private lab, a readiness receipt and a reservation:
#   python experiments/fr01c-filer-index-boundaries/preflight.py --controller <id> --token-file <path>
#   python experiments/fr01c-filer-index-boundaries/run_trial.py n-t165 \
#       --preflight local-results/fr01c/native/preflight/mouse-readiness.json \
#       --controller <id> --token-file <path>
#   # The launcher shows a visible window by default; add --headless to hide it.
```

`candidates.py` rebuilds any measured trial's file from the committed
one-record fixture and reports whether it equals the native save; it needs no
emulator.
