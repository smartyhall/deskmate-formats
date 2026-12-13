# Compatibility and supported versions

## Preservation Workbench

The [workbench](preservation-workbench.md) covers the measured 3.05 profiles
for Worksheet WKS, formatted and explicitly selected headerless Text, Draw
`14 FIG`, bounded Filer DMDB, Calendar SDK and ten-page Address Book. It
validates bytes with the existing readers. The supported native profile is
reported separately from browser approximations and omissions in modern
formats. Every accepted source is copied byte-for-byte to the bundle.
The Calendar tooling below also offers the narrower `observed` profile.

For Draw, Text pictures and Filer graphics, `deskmate-preserve export
--ff1 LOCAL.FF1` can project supported unrotated outline labels using
an explicitly supplied local base face. The bundle records the family
and hash and preserves the original document. The RSX raster and
offline FIG editor have their own measured profiles. See
[Draw II evidence](research/draw-ii-20261119.md).

## Font resources across applications

`deskmate-font compare CANDIDATE --target TARGET` reports whether a resource
satisfies the measured reader conditions of a named consumer. Targets are
DeskMate Draw and Text 03.05, Express Publisher 1.00 and PFS: First Publisher
2.01. The candidate may be FF1 or another container, and need not parse as FF1:
a First Publisher `FNT` library, a damaged FF1 file and an unrelated file each
produce a report rather than an error.

Each report keeps the gates apart. `checks` are the reader's structural
preconditions, including a `glyph_outlines` check that decodes every glyph
payload, and `structural` summarises them as `pass`,
`pass-with-unmeasured-preconditions` or `fail`. `stages` then records
`registration`, `native_loading`, `glyph_rendering` and
`measured_interoperability` separately and leaves them `unmeasured` unless that
evidence exists. No report claims that the consumer renders anything.

Measured limits, from the
[FF1 cross-application report](research/ff1-cross-application-20261129.md):

- Draw and Text 03.05 scan the DeskMate directory for `*.FF1`; a
  single-variant resource built by this project installed, rendered, saved and
  reopened there.
- Express Publisher 1.00 ships DeskMate's own Cobb, Dixon and Marin files
  byte-for-byte, plus two faces in the second observed outline profile. It
  registers faces in its own `SLVEFONT.DAT` database through Font Install, so a
  valid FF1 lying in its font directory is **not** listed. Registration is
  unmeasured, so no Express Publisher rendering, save or reopen is claimed.
- First Publisher 2.01 does not consume FF1 at all: its `FNT` libraries are
  big-endian resource maps of bitmap `FONT` strikes and its distribution has no
  FF1 resource and no DeskMate font module.

Round trips through modern outlines preserve outlines and nominal advances.
They do not preserve the other nine descriptors of a ten-descriptor face, and
they do not produce the per-face metrics that Express Publisher keeps outside
the FF1 file.

## Worksheet construction

`deskmate_formats.worksheet_writer` is an experimental, opt-in builder, not a
Workbench profile. It emits the measured empty, single-line label and plain
number profiles at any coordinate from 1 to 99, with the measured counted
dummies and the rebasing rule, and it refuses formulas, inputs, text blocks,
non-default number formats and column widths, out-of-range or duplicate
coordinates, labels that are empty, oversize or not representable in code page
437, and any layout that would overflow a 16-bit field. Its numeric values,
display strings and label glyphs beyond the measured samples are extrapolations
from the record layout, not observed native display results, and the container
cannot hold a dense 99 by 99 grid. Native Worksheet 3.05 opened five tool-built files and re-saved each
one byte-identically, and three of the results were cold-reopened. That is
byte-exact acceptance on one installation, not a general writer claim: pool
ordering and dummy residue still differ from a typed native save.
`parse_bytes(..., expect_pointer_base=0x71E0)` validates both descriptor
invariants on request; default reading is unchanged. See the
[field map](reference/worksheet-structural-field-map.md) and the
[FR-06 report](research/worksheet-encoding-writer-20261129.md).

## Note Pad/Corkboard and RSX household data

The reader `corkboard.parse_bytes()` inspects the measured **2,864-byte** ASCII/CR/NUL file and preserves both header words and residual bytes. The separate construction API (`create_note`, `update_note`, `clear_note`) reproduces published application-created notes byte for byte; every construction policy, including residual-byte preservation and the explicit above-capacity override, is a documented choice. Neither path infers an unknown header word. The matched two-line file was byte-identical for Personal DeskMate 2 **01.00.00** (`DMNOTEPD`), RSX OEM DeskMate **03.04.04** (`DMCORKBD`), and the tested SL/2 ROM Desktop with **03.03.01** program disks. Generic **03.05.00** produced a separate longer specimen with the same fixed layout. This is bounded edition evidence, not general cross-version support. [Format reference](reference/deskmate-corkboard-format.md)

The RSX Information Center **3.61** dashboard and Corkboard share `DMCORKBD`, but its pinned messages live in a distinct `INFOCNTR.DB` DMDB-style database. The measured Information Center, Financial Notebook `NOTEBOOK.DB`, Collections `.COL`, and Filer files have common low-level indexed framing and distinct schemas. The Information Center parser uses an application-specific profile; the generic reader does not automatically accept its nonzero directory tail. Static DMDB call sites do **not** prove runtime dispatch or identical deletion, sorting, or allocation semantics. [Native experiments](research/deskmate-corkboard-20261123.md)

All seven Home Organizer programs keep their records in that same container
grammar: 1 KiB pages, a directory page of table descriptors, a DBCOLS
self-schema, indexed data pages and two-byte record IDs whose high bits carry the
row type. Nineteen databases and 44 table descriptors were measured; seven
schemas differ, three files carry a two-byte `02 03` directory tail, four carry
a `03FIL` creation signature, and two deletion outcomes appear inside the same
container. A table may hold more than 255 live rows (`TRAVEL.DB` reaches ID 314),
and the next-ID token is `max(ID) + 1`, not `16 + live rows`, once a row has been
removed. Information Center message dates are ASCII `YYYYDDD`, times are ASCII
`h:mm am/pm`, Financial Notebook loan amounts are ASCII cents, and Collections
category rows store `name 08 value 08` pairs. Opening Financial Notebook rewrites
the displayed card's `Bookmark` byte from `A` to `N` even when nothing is edited,
so a no-edit session is not byte-identical. No writer exists for any of these
files. [Shared container qualification](research/home-organizer-container-20261129.md)

Filer 3.05 keeps edits in memory until a clean close, numbers records by row position rather than identity, compacts after a delete without reusing freed space, and refuses nothing at the framing level that the shared reader now has evidence for. Its optional writer, `deskmate_formats.filer_writer`, is pinned to the measured QRECORD `K`-column profile. It appends one row physically and writes its index tuple at the position the caller asserts, shifting later tuples; any position inside the populated index group is accepted, because the writer cannot compare application collation. In five sessions that did **not** complete the mandatory mouse-readiness preflight, native Filer 3.05 opened, counted and re-saved five tool-built files with no byte changed: the empty-to-one file and four nonempty appends (second record, third record, a leading sort key and a duplicate sort key). Those saves are corroborated native observations and offline structural checks, not preflight-qualified native acceptance; their requalification is blocked. It refuses every other schema, page count, retired-row state, multi-group or routed index, field type and width. A second index page is still never emitted: the native 175-record state routes its two pages by the sort-key prefix of each group's last tuple, fills each group to 20 tuples and leaves the final group sentinel-routed, but that rule is read from one specimen and the page-split threshold is not bracketed. Eleven published CARMAINT specimens document the native lifecycle states, and the shared parser's default acceptance is unchanged. [Lifecycle and allocator report](research/filer-lifecycle-20261129.md), [writer expansion report](research/filer-writer-expansion-20261207.md)

## Multimedia profiles

The generic 03.05.00 distribution studied here lacks the audio applications.
The RSX OEM 3.04 Sound and Music modules ran on the Tandy 1000 RSX clone
using the installed 3.05 runtime and the OEM audio resources.

| Application | Reader and projection scope |
| --- | --- |
| Sound | Original 16/28-byte table and later 114/46-byte linked profiles, recording and instrument metadata, validated sample regions, mono unsigned 8-bit WAV. The music and speech streams use the measured packed-delta decoder. [Sound report](research/sound-native-20261118.md) |
| Music | `0C SNG` with three voice streams and a conductor. JSON preserves written events and opaque words. MIDI follows supported repeat and alternate-ending timelines. Approximate sampled WAV uses explicit Sound instruments and an RSX playback model. [Music playback report](research/sampled-music-playback-20261118.md) |

The audio companions in bundles are independent projections. Native
sample selection, playback fidelity and historical control dialects
have separate evidence limits. [Private corpus scope](research/audio-historical-corpus-20261118.md)

## Default Calendar profile

The table below describes the unchanged default Calendar `observed` profile.
The explicit experimental `sdk` profile is described after it.

| Component | Current supported scope |
|---|---|
| Python | Portable CI on Windows/Ubuntu with Python 3.13/3.14; selected historical local validation on Windows |
| DeskMate | Only the documented Tandy DeskMate 3.05 Calendar observed subset |
| Files | Exactly 6,144 bytes, single observed data/index page per table, validated schema, low IDs |
| Dates | 2026-10-23,2026-10-24,2026-11-01,2027-11-01 |
| Time values | 09:00,09:15,10:00,10:15,11:00,12:00; writer requires start<end |
| Text | Reader decodes printable ASCII; writer accepts 1..120 printable ASCII characters; 7/10-character historical descriptions and E15 60-character generated descriptions application-verified |
| Alarm and raw fields | Reader reports `alarm_enabled` for ordinary timed appointments with empty Duration and exact Protected byte `31` (off) or `71` (on). Other cases return null. Duration and Protected stay raw in output. Writer accepts the empty/`31` profile. |
| Index ordering | Writer uses chronological date/start ordering, rejects ties; compatible with checked five-event sample |

Read-only parsing can preserve unsupported values as raw/null with warnings, but
rejects unknown structural layouts. Bounded append preserves existing physical row
bytes/IDs/addresses, may move index entries, and rejects extra pages. There is no
editing/deletion/compaction allocator, general text escaping or stable logical ID
promise. E11/E12 demonstrate IDs can change after application edits/deletions.

The private original 72 tests remain in DOSLAB. Their migrated counterparts use
the installed package and external fixtures; additional direct E07→E08/E09→E10
regressions are private as well. Synthetic success does not substitute for the
archival byte-perfect or application tests. The repository is publicly hosted. CI runs portable tests on Windows/Ubuntu
with Python 3.13/3.14, without original commercial media, private archives or
live DeskMate. Historical local results remain in [verification.md](verification.md).

E15 observed a seven-page application-produced file after one allocation. The
default parser and both writer profiles reject it; the explicit `sdk` reader can
read bounded additional data pages with validated packed-12 chain ownership.
The accepted six-page near-capacity preflight remains supported. See
[the E15 report](experiments/e15-page-boundary.md).

E16 observed deletion without truncation: the seven-page file retains a 44-prefixed
unindexed row and descriptor token001. The default profile rejects it. The shared
reader recognizes observed retired-row framing on validated data-chain pages;
unreferenced pages remain opaque. No reclamation is implemented. See
[E16](experiments/e16-page-reclamation.md).

## Experimental SDK Calendar profile

The [2026-11-17 controlled native trial](research/calendar-native-save-20261117.md)
opened the exact 61-appointment month candidate, saved one selected same-length
description edit in DeskMate 03.05.00 and verified it on read-only reopen. All
61 appointments and alarms match offline with the declared substitution; the
saved Calendar is byte-exact after reopen. Visual coverage was the selected
October 23 event and schedule, not an all-date review or alarm-firing test. The
exact application-saved synthetic fixture and independent whole-file oracle are
published. General allocator and multicalendar writer limits remain unchanged.

Opt in with `parse_bytes(data, profile='sdk')`, `parse_file(path, profile='sdk')`,
`append_appointment(data, event, profile='sdk')`, `capacity`/`write_new` with the
same keyword, or CLI `--profile sdk`. Existing calls retain their measured limits.

- Gregorian-valid dates in the byte-representable years 1980–2138, seven weekdays
  checked against the date, ordinary quarter hours 00:15–23:45 with start < end.
  Those year bounds are arithmetic bounds, not native UI qualification.
- Empty Duration and exact Protected `31`/`71` for writing ordinary events.
  Midnight, blank-time sentinels, overnight, reminders and annual events remain
  unsupported for generation. No timezone, recurrence or arbitrary text encoding.
- Reader: 6–64 complete pages, one directory page, DBCOLS then PERSONAL and
  additional named calendars with the known schema, one index page per table,
  low IDs, validated packed-12 data chains, four index subdivisions with checked
  finite endpoint prefixes, and observed retired-row framing. Each calendar has
  its own configuration. IDs are scoped by calendar. Full bytes are retained in
  `CalendarDatabase.data`; unknown metadata and unreferenced pages remain opaque.
- Writer: six pages, no retired rows, original known schema and append policy;
  no allocation, editing, deletion or general index growth. Tied starts rejected.

The [2026-11-29 record-lifecycle trials](research/calendar-record-lifecycle-20261129.md)
added one native deletion and one annual occasion to the published eight-page
month. Deletion retains the row as `0x44` at its original address, drops the
index entry and leaves the following row in place; the next-ID candidate does
not move and the retired ID is not reused. An annual occasion is an
ordinary-framed row with the 1980 placeholder year, the marker `0x69`, default
times and a description. The reader now classifies exactly that signature as
`annual-occasion` (`occasion_month`, `occasion_day`, excluded from
`appointments`), and the CLI lists it separately; every other byte combination
keeps the ordinary decoding. `calendar.maintenance` still refuses both files, and
now reports a file containing a normal retained row as outside its measured
profile instead of as a layout error. Acceptance, the six-page append policy and
the measured multipage normalization are unchanged: no writer deletes, reuses an
ID or reclaims a retired span.

Record categories stay distinct in every consumer instead of collapsing into
`appointments`. Reader JSON now carries `annual_occasions` and
`annual_occasion_count` at database and named-calendar level, with decoded
fields, raw bytes, locators and warnings; the CLI counts and lists occasions
separately; the preservation bundle previews each one in a labelled month-and-day
table and marks it omitted from iCalendar; strict version-1 interchange refuses
it (`unsupported_record`) and `lossy=True` reports one `omitted_annual_occasion`
issue per occasion; and the six-page append writer, `capacity`, month maintenance
and the three experimental creation paths refuse a snapshot containing one,
because no insertion, sort or relocation rule for that row is measured. Month and
day are storable field values, not a demonstrated recurrence rule: a pair that
matches no date in any year (for example 30 February) parses with a warning, and
29 February is reported as an undemonstrated leap-day rule.

The [multicalendar campaign](research/calendar-multicalendar-reader-writer.md)
reads both published native two-calendar specimens: 61 PERSONAL appointments,
zero/one SECOND appointment, and two separate configurations. Separate opt-in
APIs reproduce the exact native A/B bytes: `experimental_second.append_first_second`
accepts only hash-pinned native A and one first SECOND event;
`experimental_create.create_second` accepts only the exact month source, exact
SECOND name and measured repartition profile. Neither enables a general
allocator/balancer or establishes native reopen/selection acceptance. Both
complete generated binaries are published with explicit tool-generated provenance.
Version-1 interchange export explicitly rejects multiple calendars, because its
schema has no calendar-ownership field; lossy mode cannot silently flatten them.

[SDK/source findings](research/sdk-calendar-database.md) support the codec formulas;
the [campaign report](research/database-campaign.md) records generated artifacts
and evidence levels. A 29-appointment, 14-day output passes offline independent
structural checks. On 2026-11-07 the operator reported reviewing all 29
appointments across the 14 dates in DeskMate 3.05: all appeared as expected,
including their displayed alarm states. This is successful **operator-reported
native display/read inspection**, beyond a parser self-round-trip. It remains
tool-generated. [Exact candidate and evidence limits](research/calendar-14-days-operator-report.md).
No independently rehashed guest-loaded file, installed-tree capture, native
edit/rewrite specimen or alarm-firing test was supplied. Other encodings,
arbitrary times, 30-day capacity and record lifecycle operations remain unqualified.

## Address Book profile and interchange

The [Address Book codec](research/addressbook-codec.md) reads the observed
10,240-byte four-table schema, preserving all sixteen contact fields and the full
source. Four populated field meanings are exposed; other schema names remain raw.
The experimental writer accepts an empty DATA table and creates exactly one
contact. It reproduces all four independently published A01–A04 whole-file hashes.
It refuses second insertion, extra pages, retired rows and unknown schemas.
Twenty-five synthetic contacts exist as 25 separate files, not one populated book.

The separate exact-A01, ALPHA-only second-contact API in
`addressbook.experimental_second` reproduces a newly controlled native
ZULU/ALPHA/555-0100 save and byte-invariant read-only reopen. Physical append,
ALPHA-before-USER-A index ordering and the two counters are native-observed for
that pair. See [native evidence, exact fixtures and API limits](research/addressbook-two-contact-native-20261117.md).

The 2026-11-29 multicontact matrix extended that to three, four and five
contacts, surname ties on both sides of an existing first name, same-length
edits, in-place final-row growth, delete-plus-append for other growth, deletion
compaction and insertion after deletion. `addressbook.multicontact` implements
`append_contact`, `update_field` and `delete_contact` behind `experimental=True`
for one to nine upper-case ASCII contacts using First Name, Last Name, City and
Work Phone only, and reproduces all nine published specimens byte for byte. The
measured prefix bytes are positional ordinals, not identifiers: deletions and
non-final growth renumber them. Unknown: page growth past the DATA page,
non-ASCII and duplicate-name collation, a tenth contact, and any other edition.
See [the multicontact report](research/addressbook-multicontact-20261129.md).

[Version 1 interchange](interoperability.md) provides strict Python/JSON semantic
values and explicit loss reporting. It does not provide byte-preserving native
reconstruction or network synchronization. The operator-reported Calendar
display inspection does not establish native save persistence or Address Book
multicontact compatibility.

## Separate experimental new-file Calendar builder

The separate opt-in `calendar.maintenance` API supports same-length ASCII
description replacement and native-measured first-group normalization for the
eight-page, single-PERSONAL 59/61-appointment structural profiles. It preserves
rows/IDs/addresses and unrelated bytes, rejects tied starts and unmeasured
layouts, and never overwrites a source. A newly generated normalized candidate
survived controlled native open/detail/cancel unchanged, followed by a separate
native edit/save/reopen that preserved its index. This qualifies that exact
selected-event trial; other accepted variants remain offline-tested. See
[API, fixture hashes and native acceptance](research/calendar-writer-maintenance-20261117.md).
The six-page append APIs retain their original limits.

The explicitly opt-in `calendar.experimental_new.build_new(..., experimental=True)`
starts only from exact hash-pinned E02, can append fresh data pages 6 and 7, and
rejects a ninth page, existing multipage inputs, ties, unsupported fields and more
than 100 additions. It is separate from the six-page `observed`/`sdk` append APIs,
which are unchanged. Static DMDB 3.05 paths decode MSB-first packed-12 page chains
and reproduce both published E15/E19 header transitions. Reuse, deletion, packing,
index growth and general allocator support are not enabled.

A deterministic 61-appointment / 30-date / eight-page candidate passes a separate
raw-byte checker. It is **tool-generated; native open/save acceptance pending**.
See [source locations, commands, exact hash and limits](research/dmdb-page-allocator.md).
The complete [30-day binary](../tests/fixtures/application-generated/calendar/sdk-30-days-allocator-tool-generated.cln)
and [expected appointments](../tests/fixtures/application-generated/calendar/sdk-30-days-allocator-tool-generated.expected.json)
are now included in Git for review; they remain excluded from wheel/sdist.
The [operator guide](research/calendar-30-day-native-acceptance.md) covers all
30 dates and data pages 4, 6 and 7, with a separate optional persistence trial.
Publication and independent offline validation do not establish native acceptance.

## Manual UI time-normalization evidence (not a native codec claim)

In a separately observed DOSBox-X Add Event experiment, full-minute input
5:08 PM–5:31 PM was displayed after save as **5:00 PM–5:45 PM**. This is
consistent with outward quarter-hour rounding for that example; it does **not**
prove universal UI behavior or constrain all possible stored time bytes.
[Research note](research/calendar-ui-time-normalization.md). Native writer
profiles still accept only their documented quarter-hour values; the proposed
CalDAV precision-preservation behavior is a [future sync policy](interoperability.md),
not an implemented converter.
