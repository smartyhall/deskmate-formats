# Byte-exact DeskMate native-format research fixtures

Preserve files written by DeskMate during controlled experiments, including
native schemas, indexes, padding and metadata. A separately identified
**tool-generated compatibility candidate** may also be preserved if it is
derived entirely from an approved synthetic source and its independently
verified bytes are necessary for a native acceptance test. Test records must
be synthetic or otherwise authorized for publication. Never normalize or
reconstruct a file and call it an original application-generated fixture.
Tool-generated candidates must explicitly say they are **not** application
output and describe their actual native validation status, including limits.

Record each file under a named subdirectory (e.g. `calendar/E02.cln`).
Update `manifest.json` with its relative path, size, SHA-256, target
application/version, exact source/experiment/actions (`origin`), evidence class,
plus
`"synthetic_data": true`. Give every binary an adjacent REUSE `.license`
sidecar declaring accurate contributor rights in test data under
`GPL-3.0-or-later OR CC-BY-4.0`; native structural facts are not claimed
as proprietary project expression.

Do not include installers, ROMs, executables, full installed trees, disk
images, real user data, screenshots or raw RAM. Archive non-publishable
evidence durably outside Git.

The repository audit verifies exact bytes against the manifest. Historical
fixture hashes do not supply missing fixture bytes. Data files are tracked in
Git but deliberately excluded from the Python distribution archives.

The file `calendar/sdk-14-days-tool-generated.cln` is a **newly recreated
compatibility candidate**, not a DeskMate-produced original: 29 appointments
across October 23–November 5, 2026. Its hash matches the prior privately
archived generated output. The E02 source fixture is unchanged. See
[issue #69](https://github.com/smartyhall/deskmate-formats/issues/69) for the
remaining hash-pinned controlled-save acceptance procedure. The operator reports
all 29 appointments and displayed alarm states appear as expected in DeskMate
3.05; [the dated report](../../../docs/research/calendar-14-days-operator-report.md)
records the successful display milestone and untested persistence/alarm firing.

The complete `calendar/sdk-30-days-allocator-tool-generated.cln` is a
**tool-generated, not application-generated or native-accepted** 8,192-byte
candidate: 61 appointments over October 23–November 21, 2026, with data chain
4→6→7. It independently reproduces the archived allocator candidate byte for
byte. Its [expected listing](calendar/sdk-30-days-allocator-tool-generated.expected.json)
includes every appointment and its record/page/index locations. Use the
[download and native inspection guide](../../../docs/research/calendar-30-day-native-acceptance.md)
for exact identity, all 30 dates, displayed times/alarms and the separate optional
edit/save trial. Directory placement does not change evidence classification.

The exact `native-second-empty-calendar-operator.cln` file is a **user-supplied, native application-produced change to a synthetic source**. The operator reports adding an empty named calendar `Second` to the 61-event Calendar through DeskMate 3.05. The resulting 10,240-byte file contains the original `PERSONAL` events and a new `SECOND` table with its internal configuration row but **zero SECOND appointments**. SHA-256 is `338487558d9992452db15858de1ba9cf790c26abf990ba70b47bbc9dc8d011f5`. The three original appointment data pages are byte-identical, while an existing index page has been physically rebalanced. See [the analysis](../../../docs/research/calendar-multitable-second.md) and [issue #81](https://github.com/smartyhall/deskmate-formats/issues/81). This specimen has only operator-reported guest provenance; it is not a separately instrumented native save/persistence trial.

The exact `calendar/native-second-first-event-operator.cln` fixture is the
**operator-supplied native application result**, not a synthetic writer's output,
after adding `SECOND ONLY 001` (2026-10-24, 11:00–12:00, alarm off) to
the previously empty `SECOND` calendar. It is 10,240 bytes, SHA-256
`b9c9a4cae3cffac1bc337f7b378ea25df74efd3b6771e117c6e0fc3f81b77084`.
The operation changes exactly 38 byte positions from the original
`native-second-empty-calendar-operator.cln` source: two descriptor counters,
one 32-byte record and row-list terminator on page 8, and one six-byte index
locator on page 9. Every `PERSONAL` data and index page remains unchanged.
[Research note](../../../docs/research/calendar-second-first-event-native.md) ·
[issue #81](https://github.com/smartyhall/deskmate-formats/issues/81).
The operator's action/save history is reported, not an independently captured
emulator operation; neither fixture is evidence of general native write support.

The separate `calendar/second-empty-calendar-tool-generated.cln` and
`calendar/second-first-event-tool-generated.cln` files are **tool-generated,
not application-produced or native-accepted**. Both are 10,240 bytes. Their
SHA-256 values are respectively
`338487558d9992452db15858de1ba9cf790c26abf990ba70b47bbc9dc8d011f5` and
`b9c9a4cae3cffac1bc337f7b378ea25df74efd3b6771e117c6e0fc3f81b77084`:
complete independently checked bytes equal the distinct native A/B oracles.
The filenames retain their generated provenance despite byte equality. See
[bounded reader/writer campaign](../../../docs/research/calendar-multicalendar-reader-writer.md)
and the manifest for exact source hashes, commands, contents and limits.

The exact `calendar/native-delete-save-20261129.cln` file is an **application-saved
deletion of one synthetic event** from the published eight-page month. Calendar
03.05.00 removed ID 53 through `Event → Remove → This event only` in a disposable
guest driven only over the authenticated 86Box socket, then exited to DOS. The
row stays at `0x1A28` with its payload intact and prefix `44 35`; the index group
drops to 40 live entries and the count falls to `00061`, while the next-ID
candidate stays `00078`. SHA-256 is
`27e3fa3d128f85d73e62a423f5845e58eda758c0332a8c03fbbf02700581ebd9`. See
[the lifecycle report](../../../docs/research/calendar-record-lifecycle-20261129.md).

The exact `calendar/native-annual-occasion-save-20261129.cln` file is the
**application-saved annual occasion** added on top of that deletion in a second
sequential launch. It adds a 27-byte row at `0x1E52`, ID 78, with the 1980
placeholder year, marker `0x69`, default times and description `FR08 ANNIV`;
the count rises to `00062` and the index repartitions to `[20,21,21,0]`. SHA-256
is `b6b8434ea8d05384152e1131fd1526e381ab6c0488126da411da7c7d583d840d`. Both
files contain only the existing synthetic test contents.

## Filer

The exact `filer/qrecord-native-sort-42-20261215.fil` file is the **native Filer
3.05 application output** of the keyboard-only `Records → Sort...` sequence from
DIALOG-INPUT-001. The synthetic input was the published descending 42-record
`filer/qrecord-native-group-42-desc-20261214.fil` fixture
(SHA-256 `da5a12943edaecfd48c4cac287173a0f9eb0affa364f02d882cde0891330f6f3`).
Filer saved DATA sort ordinal 1, two index groups of 21 tuples with route `R035`
in the first group, and ascending keys `F7Q9`, `R016`–`R056`. The file is
8,192 bytes and SHA-256
`47d25e6c1398053de1b732dd5acad571e61551399cbdf7fa450de7903c2e543e`. It is the
same result reported by trial `verify-sort-kbd2-20261215T072057Z-a4a940` in
[the dialog-input report](../../../docs/research/dialog-input-001-20261215.md);
see the manifest for the exact action sequence and limits.

## Telecommunications 005

The `telecom-005/` files preserve one controlled native transfer experiment.
`snd005-source.bin` and `snd006-source.bin` are **tool-generated** with DOS
DEBUG in the campaign guest, not application output. `rcv010-destination.bin`
and `rcv012-destination.bin` are native Telecom receive-row outputs from those
synthetic sources. Both destinations begin with the virtual modem's 19-byte
`RING\r\nCONNECT 300\r\n` result text; only the payload after it is file data.
`rcv010-destination.bin` is 83 bytes and its 64-byte payload is identical at
offset 19. `rcv012-destination.bin` is 114 bytes: the 128-byte source's first
`0x1a` (index 95) coincided with the end of the text stream in this session, so
only 95 payload bytes were written. The stop is consistent with a text-mode EOF
boundary, but one occurrence does not establish causation or exclude another
coincident boundary. Neither destination is whole-file identical to its source. See
[the Telecommunications 005 report](../../../docs/research/deskmate-telecom-005.md).
