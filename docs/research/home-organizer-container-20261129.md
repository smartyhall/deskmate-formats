# Home Organizer shared container qualification (2026-11-29)

Campaign `format-FR03-home-organizer-container` (opaque id `FR-03`), branch
`freebuff/format-fr03-home-organizer-container`, worktree
`.worktrees/format-fr03-home-organizer-container`, base commit
`cddb7ef39c9e6aeb86993797beaef241b095ff94` (`origin/main`, 2026-11-29).
Matrix campaign `fr03-home-organizer-container`. Readiness rows
`information-center.infocntr-db.361`, `financial-notebook.notebook-db.rsx`,
`collections.col.rsx`, `home-organizer.cookbook`, `dmdb.shared-framing`, and the
comparison rows `memorymate.database.10` and `filepro.database`.

This report extends the measured RSX evidence in
[Corkboard, Information Center, and Financial Notebook](deskmate-corkboard-20261123.md),
the [cross-application database study](cross-application-db.md), the
[Filer lifecycle campaign](filer-lifecycle-20261129.md) and
[database components](database-components.md). None of those controls were
repeated. The sanitized per-measurement record is
[the campaign evidence file](../evidence/fr03-home-organizer-container-20261129.json).

## Objective and answer in one paragraph

The question was whether the measured DeskMate Database behaviour in the three
RSX Home Organizer applications is one engine with per-application schemas or
only a shared container convention. Nineteen databases from the qualified RSX
OEM installation — eight `.DB` files and eleven `.COL` collections, covering
seven different Home Organizer programs plus Information Center, Financial
Notebook and Collections — were read with a bounded, application-agnostic
inspector. **Every one of the 44 measured table descriptors uses the same
page, directory, self-schema, index and row framing.** What differs is
everything above that layer: table names, column sets, column types, sort
ordinals, directory-tail residue, creation signature, page count from 6 to 36,
and — importantly — the record-ID and count repair policy. The framed row ID is
a two-byte big-endian field whose high bits carry the row type, so a table may
hold more than 255 live rows; the one previously published table exceeds 300.
The next-ID token is `max(indexed ID) + 1` in all 44 descriptors, which equals
`16 + live rows` only for tables that have never had a row removed. Four
descriptors keep their freed IDs as gaps with a `44` retired row left in place,
so deletion has at least two measured outcomes in this one container. This is
evidence for a **shared low-level container with application-specific schemas
and at least two record-lifecycle paths**, not for a proven common engine; the
static call evidence and the separate per-application writers remain the
competing explanations. MemoryMate's store is refuted as DMDB-compatible on its
measured bytes.

## Environment, corpus and method

| Item | Value |
| --- | --- |
| Machine profile | Tandy 1000 RSX, i386SX 25 MHz, 4,096 KiB, 86Box 7.0 automation build |
| OS | Tandy MS-DOS 5.00 |
| Installation | RSX OEM DeskMate 03.04.04 with Home Organizer (information-center 3.61) |
| Working image | `rsx-corkboard-20261123`, 54,525,952 bytes, SHA-256 `6e1977e5ac801bb97386ba8d1a85d030c84af26f9dee010e67a0a2625f7cbd6c` |
| Extraction | 7-Zip 26.05 whole-TOC extraction of `DESKMATE/*`, 414 files |
| Sessions | 8 disposable clones, one exclusive guest at a time, visible window, port 8773 |
| Emulated guest time | 331,959 ms across those 8 sessions |
| Transport | authenticated loopback socket; no host key or mouse injection |

The corpus is the shipped installation tree, not new specimens: it contains the
seven Home Organizer template databases and the eleven stock collection
templates that the installer places beside the applications, plus the two
Laboratory-written states from the November 23 campaign. That is a wider native
corpus than the campaign specification assumed, and it is legitimate to read
because the files are the application's own output format, not third-party
content. Bytes stay private; only hashes, structure and field values of our own
synthetic records are published.

The inspector is
[`tools/experimental/home_organizer_container.py`](../../tools/experimental/home_organizer_container.py).
It reads page maps, directory tokens, schemas and framed rows and refuses
anything it cannot bound. It deliberately does **not** normalise directory
tails, does not enforce one application's profile, and has no writer.

## Corpus measurements

`pages` is file length / 1,024. `data/index` is the first data page and the
index page of that table. `live+retired` counts framed rows reachable through
the packed-12 chain. Every row below shares the same page, directory, schema,
index and framing grammar.

| File | Bytes | Pages | Header magic | Dir. marker | Dir. tail | Tables (data/index live+retired) |
| --- | ---: | ---: | --- | ---: | --- | --- |
| `ACCOUNTS.DB` | 10,240 | 10 | `03 46 49 4C` | 0x0493 | empty | DBCOLS 2/3 30+0; ACCOUNTS 4/5 0+0; CHECKS 6/7 0+0; CAT 8/9 24+0 |
| `HOME.DB` | 6,144 | 6 | `03 00 00 00` | 0x044F | `02 03` | DBCOLS 2/3 15+0; INVENTORY 4/5 1+0 |
| `HOMEAUTO.DB` | 8,192 | 8 | `03 00 00 00` | 0x0472 | empty | DBCOLS 2/3 32+0; FILES 4/5 0+0; AUTOMATION 6/7 14+1 |
| `INFOCNTR.DB` | 6,144 | 6 | `03 00 00 00` | 0x044A | `02 03` | DBCOLS 2/3 12+0; INFO 4/5 1+0 |
| `LISTMEAL.DB` | 21,504 | 21 | `03 46 49 4C` | 0x0477 | empty | DBCOLS 2/3 20+1; MEALS 6/7 65+0; GROCERIES 8/9 196+0 |
| `MATHCARD.DB` | 31,744 | 31 | `03 46 49 4C` | 0x0470 | empty | DBCOLS 2/3 28+2; LAYOUTS 4/5 16+0; DATA 6/7 51+0 |
| `NOTEBOOK.DB` | 6,144 | 6 | `03 00 00 00` | 0x044A | empty | DBCOLS 2/3 20+0; DATA 4/5 2+0 |
| `TRAVEL.DB` | 36,864 | 36 | `03 46 49 4C` | 0x046E | `02 03` | DBCOLS 2/3 16+0; DATA 4/5 283+1; NUMBERS 6/7 238+0 |
| `ANTIQUES.COL` … `VIDGAMES.COL` (9 files) | 6,144 | 6 | `03 00 00 00` | 0x0452 | empty | DBCOLS 2/3 15+0; COLLECTION 4/5 3+0 |
| `LABCOLL.COL`, `WINE.COL` | 6,144 | 6 | `03 00 00 00` | 0x0452 | empty | DBCOLS 2/3 15+0; COLLECTION 4/5 4+0 |

Two columns are *not* uniform, and both are recorded rather than smoothed:

- **Creation signature.** Four files — `ACCOUNTS.DB`, `LISTMEAL.DB`,
  `MATHCARD.DB`, `TRAVEL.DB` — begin `03 46 49 4C` ("FIL"); the other fifteen
  begin `03 00 00 00`. The value does not follow the filename or extension: two
  of the four are `.DB` files of Home Organizer programs. Filer's own native
  `QRECORD.FIL` and `CARMAINT.FIL` also begin `03FIL`. The measured split is
  therefore consistent with two creation paths whose product is the same
  container, but nothing in these bytes proves which program wrote which file.
- **Directory tail.** Three files carry a two-byte `02 03` after the directory
  terminator (`INFOCNTR.DB`, `HOME.DB`, `TRAVEL.DB`); the other sixteen have a
  zeroed tail. The Information Center parser requires it; the generic reader
  rejects it. Its meaning is unknown. It is preserved, never rewritten.

## The layer-by-layer statement

| Layer | Shared | Separate or unknown | Evidence |
| --- | --- | --- | --- |
| Page size and header map | 1,024-byte pages; MSB-first packed-12 map at 0x20; `FF8` chain end, `FFF` extent | Meaning of header bytes 0x04–0x1F | 19/19 files; `page_link`/`chain` agree with the published E15/E19 transitions |
| Directory | `T 01 name 01 data 01 cols 01 count 01 deleted 01 nextid 01 index [01 sort…] 01 02`, terminated by `03` | Descriptor count, marker offset, two-byte tail | 44/44 descriptors parsed with one grammar |
| Self-schema | DBCOLS exists in every file with the fixed six columns 80/80/4/4/1/1 and types C/C/N/N/C/N | Number of DBCOLS rows (12–32) | 19/19 files |
| Index | 40-byte header, four 246-byte groups, six-byte little-endian `(page, offset, id)` | Sort ordinals and routing keys | all descriptors; ordinals differ per table |
| Row framing | `80 hi lo | field 01 … 01 02`, big-endian ID with type bits | Column count, widths, field encoding | 1,264 live rows parsed |
| Record IDs | `max ID` bounds the next-ID token | Whether IDs are positional or stable | 40/44 contiguous, 4/44 with gaps |
| Deletion | `44` retired row stays framed in the chain | Whether a removal retires, compacts or truncates | 4 tables with retired rows; 2 distinct measured outcomes |
| Application schema | — | Column names, types, widths, sort keys, row type codes | 7 distinct application schemas |

## Typed field semantics

Column types are `K`, `N`, `D` and `C` in the DBCOLS `type` byte. `D` appears
only on date columns; `C` only in the DBCOLS self-schema. The Information
Center, Financial Notebook and Collections rows below are the application's own
records, written through their editors; the values are ours.

| Application | Table | Row type | Measured payload semantics |
| --- | --- | --- | --- |
| Information Center | `INFO` | `P` | Control row: `Name` = `Police, Fire`, `Date` = `1`, all other fields empty |
| Information Center | `INFO` | `M` | Message: `Date` = ASCII `YYYYDDD` (`2026308` = 2026 day 308, 2026-11-04); `Time` = ASCII ` h:mm pm`, 8 characters, 12-hour clock with leading space; `Text`, `Phone`, `Name` free ASCII |
| Financial Notebook | `DATA` | `P` | No-password control: `Bookmark` `N`, all fields empty |
| Financial Notebook | `DATA` | `A` | Loan/asset card: `Amount1` = ASCII cents without a decimal point (`12500` = 125.00, `5000` = 50.00); `Amount2` = `000` and `Amount4` = `00` defaults; `Choice` = `0`; `Note` holds the note |
| Financial Notebook | `DATA` | any | `Bookmark` is `A` or `N`, and opening the application rewrites it to `N` on the displayed record (see the native section) |
| Collections | `COLLECTION` | `P` | No-password control, all fields empty |
| Collections | `COLLECTION` | `D` | Field-label row: `Field1`–`Field4` hold four labels, `Field6` holds the amount label |
| Collections | `COLLECTION` | `B` | Category table: `Field5` = category count; `Field6` = repeated `name 08 value 08`; `ANTIQUES.COL` has 13 categories with single-digit values, the laboratory collection has one category with the value `00` |
| Collections | `COLLECTION` | `C` | User card: `Bookmark` `N`/`A`, `CategoryID` decimal text, `Field1`–`Field4` item fields, `Field5` = amount in cents (`4200` = 42.00), `Field6` note |

The `08` separator inside the Collections category table is the only non-`01`
field-internal separator measured in this container. It is a real encoding
decision, not a parsing convenience: the stock templates store their category
tables that way, and the two laboratory collections preserve it.

## Record IDs, counters and deletion

The row ID is not a one-byte field. The writer stores `(id >> 8) | 0x80` and
`id & 0xFF`, so the first byte is the row type and the pair is the ID. In
`TRAVEL.DB` the DATA table holds **283 live rows with IDs 16–314**, encoded as
`80 10` … `80 FF` and then `81 00` … `81 3A`. A one-byte reading of the same
table yields duplicate IDs and cannot address the rows at all.

Counters over all 44 table descriptors:

| Property | Result |
| --- | --- |
| `count` token equals the number of live framed rows | 42/44 |
| `deleted` token equals the number of `44` retired rows in the chain | 4/4 non-zero cases |
| `next-ID` token equals `max(ID) + 1` | 44/44 |
| IDs contiguous from 16 | 40/44 |
| `next-ID` equals `16 + live + retired` | 42/44 |

The two stale counts are `LISTMEAL.DB` DBCOLS (token 19, index 20, 20 live
rows, one retired) and `MATHCARD.DB` DBCOLS (token 27, index 28, 28 live rows,
two retired). Both are schema tables that carry retired rows and whose count
token lags one behind their index. They are the only two table descriptors in
the corpus where the token and the index disagree, and they are also two of the
four tables with retired rows, so a stale count after a schema-row deletion is
the parsimonious reading. The generic reader already rejects `MATHCARD.DB` on
exactly this count mismatch; the inspector reports it instead of refusing the
file.

The four non-contiguous tables are the informative ones:

| Table | Live | Retired IDs | ID range | Next-ID | Missing IDs |
| --- | ---: | --- | --- | ---: | ---: |
| `HOMEAUTO.DB` AUTOMATION | 14 | 29 | 16–30 | 31 | 0 |
| `LISTMEAL.DB` DBCOLS | 20 | 34 | 16–36 | 37 | 0 |
| `MATHCARD.DB` DBCOLS | 28 | 35, 40 | 16–44 | 45 | 1 |
| `TRAVEL.DB` DATA | 283 | 53 | 16–314 | 315 | 15 |

Two lifecycle outcomes are therefore measured in this one container. A removed
row can be **retired in place** (a `44` row stays in the chain, the `deleted`
token rises, the ID is not reused, and the next ID continues from the
high-water mark), or its ID space can be **dropped entirely** (no framed row
remains, yet the next ID still does not fall). The Filer and Information Center
observations from the earlier campaigns are a third outcome: rows are compacted
and renumbered, and the counter falls. Which outcome occurs depends on the
application and the path, not on the container.

This corrects a generalisation worth recording. The Filer campaign concluded
that record IDs are positional (`16 + position`) and that the next-ID token is
`16 + live count`. That holds for the 40 contiguous tables here, including
Filer's own files, but it is a property of Filer's compacting close, not of the
container: `TRAVEL.DB` keeps stable IDs across removals and reaches ID 314, and
three DBCOLS tables keep retired rows beside live ones. Any reader that treats
`16 + count` as a law will misparse a table with holes or retired rows.

## Testing the competing explanations

| Hypothesis | Prediction | Measurement | Verdict |
| --- | --- | --- | --- |
| H1: one engine | Every application's file is produced and repaired identically | Same framing everywhere, but two creation signatures, three tail variants, two deletion outcomes, seven schemas | Not supported as a behavioural statement |
| H2: shared low-level structure, application-specific storage | Identical containers, different schemas and policies | 44/44 descriptors share page, directory, schema, index and row grammar while schemas and policies differ | **Best supported** |
| H3: copied conventions only | Independent implementations that merely look alike | The packed-12 chain, the retired-row encoding, the 40-byte index header and the `next = max+1` arithmetic agree across seven programs and 36-page files; the static DMDB binding sequences exist in all three Home Organizer modules | Unlikely, but not excluded — see below |

H2 remains an architectural description, not proof of one implementation. The
competing explanations that survive this campaign are (a) one DMDB service
called through the measured thunks, and (b) a shared builder plus separately
compiled application code that writes the same structures. Discriminating them
still needs the instruction-synchronised stop at the binding that the matrix
records as the H-DB1 discriminator. Nothing in this campaign traces runtime
dispatch.

## MemoryMate: a measured refutation

The MemoryMate 1.0 store was compared offline, as the specification required.

| File | Bytes | Page multiple | `DBCOLS` | `01 02` row terminator |
| --- | ---: | --- | --- | --- |
| `MEMODATA.KEY` | 3,118 | no (3,118 mod 1,024 = 46) | absent | absent |
| `MEMODATA.XXT` | 25,292 | no (25,292 mod 1,024 = 716) | absent | absent |

Neither file is a whole number of 1,024-byte pages, neither contains a DBCOLS
self-schema or a framed row terminator, and neither begins with the `03`
header. **The measured MemoryMate files do not use the DMDB container.** The
alternative explanations the matrix listed — DMDB-compatible container, bundled
third-party engine — are refuted for these two files; "independent storage" is
what remains. This says nothing about any other MemoryMate release.

`filePro` was not examined: its media is retained but not installed, and the
specification forbids installing it in this campaign. It stays deferred.

## Native trials

All native work used one exclusive RSX guest at a time, cloned from the same
stopped parent, launched visibly, and driven only over the authenticated
socket. Whole-tree comparison separated content changes from timestamp changes
for all 414 files.

| ID | Operation | Outcome |
| --- | --- | --- |
| H10 | Open Home Organizer from the Desktop and leave without an edit | **Measured**: only `DESKTOP.CFG` changed; all eight databases byte-identical |
| NB0 | Open Financial Notebook, view the loan, exit without editing a field | **Measured 3/3**: one byte changed, `NOTEBOOK.DB` 0x1015 `41`→`4E`, the `Bookmark` of the displayed record `A`→`N` |
| H11 | Information Center message with a distinct type | **Blocked**: dashboard message entry control not reached |
| H12–H14 | Financial Notebook edit, amount change | **Blocked**: add-record control not reached; see below |
| H15–H17 | Collections category, card and deletion | **Blocked**: category control not reached |
| H18 | Edit then cancel | **Not executed**: no blocking edit was reached |

### The controls that did run

`H10` is the negative control the campaign asked for: opening Home Organizer
and leaving changed **no database**, only the Desktop configuration's selection
block (offsets 77–88, 89–120, 123–124, 1283–1284 of a 1,672-byte file). That is
consistent with the November 23 observation that menu navigation is persisted
in `DESKTOP.CFG`.

`NB0` is a second, unplanned control that produced a real finding. Simply
opening Financial Notebook and looking at the ZETA loan rewrote exactly one
byte — the `Bookmark` field of the displayed record, from `A` to `N`. No other
byte changed, no field was edited, and no save prompt appeared. Three
independent clones (`probe-apps`, `probe-notebook`, `h13-add`) produced the
same 6,144-byte result, SHA-256
`7bd4496db57ce749e52263bae117590904a32e4bb0f680b5112af374670b9f1e`, so this is
repeatable rather than a one-off. Two
explanations fit: the application clears a "current record" bookmark at load,
or it rewrites that field when the form is first displayed. The first is
better supported because nothing else in the 6,144-byte file moved, but the
campaign did not isolate the moment of the write, so both stay open.

### Why the remaining trials were blocked

Two controls could not be reached within the step budget, and both are recorded
as blocked rather than approximated:

- **Financial Notebook add.** The Item menu (F3) exposes Cut, Copy, Paste,
  Clear, Undo and Copy card, with no Add entry, and `F1` is context Help rather
  than the File menu. Tab cycles the data-entry fields only. The recorded
  November 23 wording ("Item → Add begins or commits a card as you move to the
  next card") is not reproducible from the menu labels measured here, so the
  path needs its own qualification step before a controlled insertion.
- **Collections category.** The "Open A Collection" dialog and the editor are
  both pointer-driven. Relative mouse motion from an unknown start position did
  not reach the intended target reliably: two attempted clicks landed on the
  list and on the Help hotspot instead of the `NEW` and `Add Categories`
  controls. Absolute pointing was not established for this profile, so the
  category and card trials were stopped rather than guessed.

Recording these as blocked is the honest result. A guessed keystroke that
happened to change a database would have produced a specimen of unknown
provenance.

## What this campaign changes in the record

1. `dmdb.shared-framing` gains a measured cross-application table over seven
   Home Organizer programs, the two-byte ID field with IDs above 255, the
   `next = max+1` counter rule, and the retired-row token correspondence.
2. The "one-byte ID caps framing at 255 rows" inference in the Filer campaign
   is corrected: the cap does not exist in the container.
3. The "next-ID = 16 + live count" rule is narrowed to tables that have never
   lost a row; the general rule is `max(indexed ID) + 1`.
4. MemoryMate's H-DB2 hypothesis is refuted on its measured files.
5. Collections category, label and card record types gain measured payload
   semantics, including the `08` category separator and cent amounts.
6. Information Center date and time fields are decoded: `YYYYDDD` and
   `h:mm am/pm`.
7. A new committed specimen records the Financial Notebook bookmark rewrite.

## What remains unknown

- Whether one DMDB service implementation is called at run time. Static thunks
  exist; no live dispatch was traced.
- The meaning of header bytes 0x04–0x1F, the two-byte `02 03` directory tail,
  and the four `03FIL` creation signatures.
- Whether the `deleted` token is a count of retired rows or a repair state that
  happens to equal it in the four measured cases.
- Which of the two lifecycle outcomes applies to a fresh insertion, and whether
  a card insert in Collections ever retires rather than compacts.
- Cookbook (`KITCHEN.DB` / `RCP`) storage: the RSX installation has
  `COOKBOOK.PDM` and `COOKBOOK.HLP` but no CookBook database was created, and
  recipe interchange is out of scope.
- Every field semantic not listed above: Notebook `Amount2`/`Amount3`/`Amount4`
  defaults for other card types, Collection `CategoryID` relationships, and
  Information Center reminder and voice record types.

## Reproduction

```bash
# Structural table over a private extraction of the installation tree
python tools/experimental/home_organizer_container.py DESKMATE/*.DB DESKMATE/*.COL

# The same measurement as JSON, with byte tokens as {"hex": "..."} objects
python tools/experimental/home_organizer_container.py DESKMATE/*.DB --json

# Portable regression over the committed synthetic fixtures
python -m unittest discover -s tests/portable -p test_home_organizer_container.py -v

# Matrix and readiness validation
python tools/verify_format_readiness.py
python -m unittest discover -s tests/portable -p test_format_readiness.py -v
```

Native trials are
[`experiments/fr03-home-organizer-container/run_trial.py`](../../experiments/fr03-home-organizer-container/run_trial.py);
each run clones its parent, launches the visible build on port 8773, replays one
recorded sequence, stops the guest, extracts the tree and writes a private
receipt under `local-results/fr03/`.

## Inspector output, bounds and review corrections

Two review findings against the inspector as first submitted are corrected here.
Both were reproduced through the module's own command line before the fix and
are pinned by command-line tests over committed fixtures.

- **JSON mode** raised `TypeError: Object of type bytes is not JSON
  serializable`, because `raw_tokens` and `sort_ordinals` hold raw byte tokens.
  JSON mode now writes every byte string as `{"hex": "<lowercase hex>"}`,
  recursively, so `bytes.fromhex(value["hex"])` returns the original token,
  with the empty byte string as `{"hex": ""}`. Nothing is decoded, normalised
  or dropped, and token boundaries stay those of the file.
- **Text mode** raised `KeyError: 'next_id_rule'` for a table with no rows,
  because the rule was computed only when live rows existed. The directory token
  is still reported, and the rule now names the no-row case as `empty` —
  `DATA: 0+0 rows, next-ID 16 empty` in `filer/qrecord-empty.fil`. Tables holding
  rows keep the measured `16+live+retired` or `differs` names, and every table
  also reports `next_id_matches_rule`.

Text mode writes byte tokens as lowercase hexadecimal (`sort 31 32 33`) and an
empty token list as `<none>`, so both modes show the same tokens.

Bounds were re-reviewed in the same change. The inspector refuses, through
`ContainerError` and the per-file `rejected:` report rather than a traceback:
input above 16 MiB, a page-map entry whose header-page slot would fall past
`0x400` (page 661 and above on this fixed header layout), and a directory or
schema number that is not plain decimal digits. Page references outside the
file, cyclic chains, missing terminators, a missing DBCOLS descriptor, unknown
row prefixes and unterminated rows were already refused and stay refused. An
unreadable path is reported as `unreadable:` for that file and does not stop the
remaining arguments.

The packaged supervisor copy of the repository audit
(`src/deskmate_formats/supervisor/repository_audit.py`) is required to be
byte-identical to `tools/audit_repository.py`. The new fixture allowlist entry
had reached only the `tools/` copy, so `test_packaged_audit_is_existing_project_audit`
failed on the hosted portable job. The copy was restored from the `tools/` file
and the byte-identity test passes again.

## Publication and licensing

No commercial media, installed program module or stock database was published.
The stock databases are described by name, size, hash-free structural facts and
field names only; their bytes stay private. The one new fixture,
`tests/fixtures/application-generated/notebook/rsx-open-bookmark-cleared.db`,
is application-generated synthetic content under the standing synthetic grant,
with SHA-256, provenance and a REUSE sidecar. No new documentary image was
published: the campaign specification did not require one, and the 70 private
captures are ordinary menu and form chrome rather than new evidence about a
document format. The Home Organizer application map (Collections, Diary, Home
Inventory, Information Center, Itemized List, Travel Planner, Cookbook, Grocery
List, Meal Planner, Recipe Sharer, Account Information, Checkbook Register,
Checkbook Balancer, Expense Itemizer, Financial Notebook, MathCard) is eligible
under the documentary-image grant if a reference page is later added for it.

## Limits

- One installation and one edition (RSX OEM 03.04.04). Retail Home Organizer
  and the 1000 RL 3.04 disk set were not exercised, so no cross-version claim is
  made.
- The corpus is a shipped template set plus laboratory states. Template
  databases may have been produced by the installer rather than by the running
  application; that is precisely why the creation signature split is reported
  as unresolved.
- The native arm completed two controls and blocked the rest. H11–H18 are not
  measurements, and no insertion, edit, deletion or cancel was performed in a
  fresh session.
- Counters were read from files closed by the application. Pre-close state,
  page-allocation thresholds and index splitting in these applications remain
  unmeasured; the Filer campaign's thresholds must not be transferred.
