# Calendar record lifecycle: retained deletion and an annual occasion — 2026-11-29

Campaign `fr08-calendar-lifecycle`, run on branch
`freebuff/format-fr08-calendar-record-lifecycle` from `origin/main` at
`3dded51`. Specimen source: the published 8192-byte, eight-page,
30-date, 61-appointment month candidate
(`tests/fixtures/application-generated/calendar/sdk-30-days-allocator-tool-generated.cln`,
SHA-256 `d35b10c8e8f0b04e41cd6d16a27b9825531353b00ab503e94b7abd3a11499106`).

This report answers the lifecycle questions the earlier E09–E19 single-calendar
trials left open: what a native deletion leaves on disk, whether the ID or the
freed span is reused, how the index and counters react, what an annual occasion
encodes, and where the production writer's boundary now sits. Two experiments
were run and both are published as fixtures.

## Scope and what was not measured

Measured: deletion of one ordinary appointment (K11), an annual occasion
creation (K17), and the first native open/save of the eight-page candidate
(K19, partially).

Not measured, and deliberately not asserted anywhere below: ordinary creation
after a deletion (K13 — the Add dialog's minute field behaved inconsistently
under socket-driven entry, see "Unmeasured" below), page-forcing creation
(K14), quarter-hour alarm times (K15), reminders (K16), alarm offsets (K18),
the second calendar (K20), reclamation or hole reuse, and a per-date visual
review of all 30 dates.

## Environment and controls

| Item | Value |
| --- | --- |
| Emulator | 86Box source `855258da966f1594f568350be59e8e1eca082ed1` |
| Executable | SHA-256 `e7e1244588ea721aa239564a43fa2636611ae965ea8431672fdc06d8c12c280d` |
| ROMs | SHA-256 `908394b690f7da28f47727d9876774fd672c4ed3` |
| BIOS | SHA-256 `17984fe7c31ab6b51c96272ba8ee89580eb139aab01399a1b865f6743f3334f2` |
| Machine profile | SHA-256 `12bb7f7699f85c1eb094bd17da5994f5fc2a0c7bc74de27117b904ce5e5d1773` |
| NVR | SHA-256 `a883930c6a8ed73bfbe238b7cdad519e63acea18b68f9d33d6f02fd4aba2` |
| Guest | DOS 5.00, DeskMate 03.05.00, Tandy 1000 profile |
| Control channel | authenticated 86Box loopback automation socket only; no host input injection |
| Guests | one disposable clone per launch, own socket on port 8911; two unrelated 86Box processes on 8781/8782 were never touched |

The clone's FAT16 boot volume matched the previously verified
`4c835a9acd5734ffac89cc1878cbb11afc8fdbf4b5d83c37ae010c711459c5e8`, and the
seed `PERSONAL.CLN` inside it matched the published candidate before any
interaction. After each trial the guest was exited to DOS and the emulator quit
cleanly, then the disk was decoded twice independently (project FAT16 walker and
7-Zip), agreeing on all 143 installed files with only `PERSONAL.CLN` differing.

The campaign expected the guest's `DATE` command to be usable as a controlled
variable. `DATE 10-23-2026` was rejected and Calendar displayed 2026-11-04, so
the displayed date was accepted as the specimen instead of rebooting into a new
guest. Every observation below is on that date.

## Stage D1 — one ordinary removal

Procedure (visible guest, socket-driven): open Calendar on the installed month,
`Event → Remove (Ctrl+R)`, confirm `This event only`, `OK`, exit to DOS, quit.

Removed: ID 53 (0x35), row at 0x1A28 on page 6,
`2026-11-04 09:30–10:15 "Plan 13 / allocator trial"`. The other 2026-11-04
event (14:15–15:15, "Review 13 / allocator trial") remained visible.

39 byte positions changed in the 8192-byte file:

| Region | Before | After | Meaning |
| --- | --- | --- | --- |
| 0x435–0x439 | `00062` | `00061` | table record count includes the internal row |
| 0x43B–0x43D | `000` | `001` | opaque descriptor token, purpose still unknown |
| 0x43F–0x444 | `00078` | `00078` | next-ID candidate unchanged by deleting a non-maximum ID |
| 0x1A28–0x1A29 | `80 35` | `44 35` | row prefix 0x80 → 0x44 (retired), ID byte kept |
| 0x1A2A–0x1A51 | payload | identical | description, date, times and `01 02` terminator retained in place |
| index page 5, group 0 | 41 entries | 40 entries | the deleted index entry removed; group tail shifted; sentinels intact |
| index page 5, groups 1–3 | 21/0/0 | 21/0/0 | no repartition on deletion |

Three separate storage behaviours, previously only hypothesised:

1. **The row is retained, not erased.** Only the first byte changes; the whole
   payload stays readable at its original address, terminated by the same
   `01 02` pair. This confirms the `0x44` retired-row framing measured on the
   Address Book and on page 6 of the E16/E19 lineage, now for a *fresh*
   application deletion in a multipage PERSONAL table.
2. **The index drops the entry immediately.** Group 0's live count falls by one
   and the group's remaining entries shift down; the group stays
   sentinel-routed instead of being repartitioned.
3. **The following row is not moved.** The next row still begins at 0x1A52 with
   prefix `80 36`. Deletion did not compact the page, unlike the interior
   deletion in E12 (a smaller, different layout). Which condition decides
   compaction remains unresolved; two observations are not a rule.

The next-ID candidate did not advance, and the retired ID 53 was not reused for
this or the later insertion. A cold reopen in a second launch displayed only
"Review 13" for 2026-11-04, confirming persistence rather than a display-only
change.

## Stage D1b — one annual occasion

Procedure: second launch on the retained-deletion clone,
`Event → Annual occasion...`, date field default `11-4`, description
`FR08 ANNIV`, `OK`. The day view then listed a distinct
`Annual Occasion   FR08 ANNIV` row above the surviving timed event.

308 byte positions changed. The new row occupies 0x1E52 on page 7, 27 bytes,
followed by page terminator `03`:

```
80 4E 61 6C 65 01 69 01 01 80 01 BC 01 31 01 46 52 30 38 20 41 4E 4E 49 56 01 02
|  |  |        |  |     |  |     |  |  +-- protected 0x31
|  |  |        |  |     |  |     |  +----- end  0xBC = 15:00 default
|  |  |        |  |     |  |     +-------- start 0x80 (undecoded sentinel)
|  |  |        |  |     +--+-------------- empty duration
|  |  |        |  +------------------------ day-of-week 0x69 (outside 1..7)
|  |  +--+-----+--------------------------- date 61 6C 65: 1980 placeholder, month 11, day 4
|  +--------------------------------------- record ID 0x4E = 78
+------------------------------------------ active prefix 0x80
```

| Field | Bytes | Reading |
| --- | --- | --- |
| prefix / ID | `80 4E` | ordinary active framing, new ID 78 |
| Date | `61 6C 65` | year byte 0x61 = the 1980 zero-year placeholder; month `0x6C-0x61` = 11; day `0x65-0x61` = 4 |
| DayOfWeek | `69` | 0x69 is not a weekday index in 1..7; it is the annual marker in this specimen |
| Duration | empty | no length stored |
| StartTime / EndTime | `80` / `BC` | native defaults 00:00 / 15:00, not user-entered values |
| Protected | `31` | same "protected" byte as ordinary events |
| Description | `FR08 ANNIV` | plain upper-case ASCII |

Counters and index:

- Count `00061 → 00062`; next-ID candidate `00078 → 00079`; the opaque token
  stayed `001`.
- All 61 previously live rows kept their addresses, IDs and bytes. The retired
  ID-53 row at 0x1A28 was untouched: neither its span nor its ID was reused.
- The index repartitioned `[40,21,0,0] → [20,21,21,0]` with routing key
  `8f 6b 80 01 68 01 a8 01 ab 01`, i.e. the close-time split now happens on
  insertion as well as on the measured pure-reopen path.

So an annual occasion is an ordinary-framed row with a placeholder date year,
a distinct day-of-week marker, default times and a description — not a separate
row type. The reader's assumption that every non-internal row is an appointment
was therefore wrong, and the CLI reported
`1980-11-04 <undecoded> - 15:00` and a 61-appointment count.

## Reader correction

`src/deskmate_formats/calendar/personal.py` now recognises the exact measured
signature on the SDK profile — Date year byte `0x61`, DayOfWeek `0x69`, empty
Duration, StartTime `0x80`, EndTime `0xBC`, Protected `0x31` — as
`kind='annual-occasion'` with `occasion_month`/`occasion_day`, excluded from
`appointments` and exposed as `annual_occasions`. The raw field bytes are kept
in `undecoded_fields` and the record carries a warning naming the placeholder
year and default times. Any other byte combination keeps the previous
appointment decoding, so an unrecognised variant is not silently reinterpreted.
The CLI prints annual occasions with their own line.

CLI after the change, on the published annual fixture: 60 appointments and one
`PERSONAL ID 0x4E | annual occasion 11-04 | FR08 ANNIV`.

## Writer boundary

`calendar.maintenance` still supports only its measured profile and still
refuses both new files. The refusal path changed: `_profile` now parses with
`allow_retired=True` so a file containing a normal `0x44` retained row is
reported as "outside measured month maintenance profile" rather than as an
unindexed-row layout error. Acceptance is unchanged — a retained row, a count
of 61, or any other unmeasured attribute still fails the same gate, and the
measured 60/62 append profiles are untouched. No deletion, reclamation or
ID-reuse behaviour was added to any writer.

## Unmeasured and open

- **Ordinary creation after deletion (K13).** The Add dialog's minute entry is
  unreliable under socket-driven keystrokes here: the hour fills but the minute
  digit is dropped when focus advances, and Tab loses it again after `Left`
  restores it. Rather than record an ambiguous save, the annual occasion was
  used for the insertion arm. Whether a new ordinary event reuses ID 53 or the
  0x1A28 span is therefore still unknown; this trial demonstrates only that an
  annual occasion did not.
- **Time encoding of an annual occasion.** Only the default 00:00/15:00 pair is
  measured. Whether those fields can hold a real time, and what start `0x80`
  means, remain unresolved.
- **Recurrence.** The occasion displayed on 2026-11-04. No year boundary was
  crossed, so re-appearance in 2027 is unverified, as is any UI for editing or
  deleting one.
- **Reclamation.** No trial forced reuse of a retired span or a page boundary
  after deletion; no second page allocation was requested.
- **Compaction rule.** E12 compacted, this trial did not. The deciding condition
  is open.
- **Per-date review.** The eight-page candidate's open, edit and save are now
  native-verified, but only 2026-11-04 was examined on screen; the other 29
  dates were not reviewed visually.
- **Second calendar (K20), alarms and reminders (K15/K16/K18)** were not run.

## Integration review follow-up (2026-11-30)

Independent review of PR #257 found the new classification was not carried
through the downstream consumers. No emulator operation was performed for this
follow-up; it is source, documentation and regression work only.

- `CalendarDatabase.to_dict()` serializes `annual_occasions` and
  `annual_occasion_count` at database and named-calendar level, so reader JSON no
  longer drops the row.
- The preservation converter previews each occasion in a labelled month-and-day
  table and records `calendar_annual_occasion_omitted` per row for iCalendar; the
  strict-interchange refusal stays an explicit diagnostic.
- `interchange.export_calendar()` refuses an annual occasion in strict mode at
  `$.native.annual_occasions[n]` and reports one `omitted_annual_occasion` per
  occasion under `lossy=True`.
- The six-page append writer and `capacity`, month maintenance and the three
  experimental creation paths refuse a snapshot containing an annual occasion. A
  tombstone-free derivation of the published fixture shows the refusal does not
  depend on the retained deletion row.
- Month and day bounds (`1..12`, `1..31`) are field bounds. Impossible pairs and
  29 February obtain warnings; no recurrence semantics are invented.

`tests/portable/test_calendar_record_lifecycle.py` holds 15 cases, seven of them
consumer-level, and still asserts the original literal row positions.

## Fixtures

| File | Size | SHA-256 | Source |
| --- | --- | --- | --- |
| `calendar/native-delete-save-20261129.cln` | 8192 | `27e3fa3d128f85d73e62a423f5845e58eda758c0332a8c03fbbf02700581ebd9` | published month candidate |
| `calendar/native-annual-occasion-save-20261129.cln` | 8192 | `b6b8434ea8d05384152e1131fd1526e381ab6c0488126da411da7c7d583d840d` | the deletion fixture |

Both are application-saved files carrying only the existing synthetic test
contents, published under the standing synthetic-data grant with REUSE sidecars
and manifest entries. Regression coverage:
`tests/portable/test_calendar_record_lifecycle.py`.

## Private evidence

Prepared clone, per-stage socket journals, framebuffer captures, quit receipts
and the decoded guest image stay outside Git in the private
`fr08-calendar-record-lifecycle` evidence directory; the quit receipts record
37982 ms and 42012 ms of emulated time for the two launches. The retired copy of
the guest disk (`disk.img`, SHA-256
`17255aee809139fe039fa5b7c221201f842c795e36d259b4e0a19ea1380d75a1`) is
retained there.

## Published captures

Two representative states from the trials, both 640×480 native frames:
the day view after the removal, and the same day view after the annual
occasion was saved (`website/src/assets/reference/format-fr08/`).
