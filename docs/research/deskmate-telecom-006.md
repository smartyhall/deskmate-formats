# DeskMate Telecom 006: documented manual transfer, and a receive armed past its timeout

Campaign `telecommunications-006`, branch
`freebuff/deskmate-telecom-documentation-crosswalk`, base commit
`7fd74de96b4378dc02c9f8fe179fe34158ca8ffe` (the remote `main` at campaign
start). It follows [Telecommunications 001](deskmate-telecom-001.md) through
[005](deskmate-telecom-005.md) on the same two-station laboratory and executes
the campaign brief's Phases A–F in the order the brief sets: documentation
first, then the interactive manual workflow, then protocol, then automation.

The
[documentary crosswalk](deskmate-telecom-006-crosswalk.md) is the Phase A
deliverable and is written from the manuals alone. This report is the native
result.

A review correction on 2026-12-02 re-read the retained S5–S8 journals, captures
and stopped image. It corrects this report's earlier reading of the receive as a
stalled write: the receive was already over when the payload arrived. The manual
sending path and every native observation are unchanged.

## Result

| Objective | Result |
| --- | --- |
| Phase A — documentary crosswalk of the intended workflow | **Passed**: ten documented operations mapped to native controls and to the experiment each was expected to settle, from the 1991 reference (printed pages 113–125), the Personal DeskMate/3.0x reference (Telecom chapter), the Banks field guide, and `TELECOM.HLP` |
| The 1988 second edition (`Tandy Deskmate 3.0x Manual.7z`) | **Absent** from the laboratory; not downloaded. The Personal DeskMate/3.0x reference stands in for edition comparison, and no 1988 page range is claimed |
| Phase B — mouse-ready preflight on both clones | **Passed after repair**: neither campaign clone loaded a mouse driver at boot; both were repaired in place, cold-booted, and verified resident with the pointer responding |
| C1 — clean online session with a marker each way | **Passed** in S3: B displayed A's marker and A displayed B's, with `On Line` in the status bar |
| C2 — `Alt+C`, terminal return, connection survives | **Passed** for the documented `Alt+C` → command screen → `Terminal` route with the session intact; `Alt+C` does nothing while a row is `Processing` |
| C3 — ordinary ASCII text, receiver opened first | **Sender leg passed; receiver leg not qualified**: the sender's stream is byte-identical to the source in all five transfer sessions. In S5–S8 the receiver created its destination, showed the documented receive information window, and took all 113 bytes at its UART, but the receive had already ended: the dialog's 20-second `Timeout` elapsed while the sender was still being armed, and the information window was gone before the first payload byte. Every destination remained **0 bytes** |
| C4 — `0x1a`, CR/LF options, timeout versus EOF | **Not executed**: it is conditional on C3, and no payload has yet arrived at an active receive |
| Phase D — manual XMODEM | **Not started**: the XMODEM radio is in the same dialog and shares the receive leg that was never active for a payload byte; no framing, sequence, checksum, ACK or end-exchange evidence exists, and no protocol variant is named |
| Phase E — Autolog synchronization, `Wait for string` | **Partly qualified**: the receiver's `Command to start transfer` field accepts typed text and is visible in the dialog, but only its first character crossed the wire and no carriage return was enabled; every `Wait` row still displays `Wait For "", 30 seconds` |
| Phase F — `TELECOM.HLP`, `PROTOCOL.RES` | **Passed** offline: one `PROTOCOL.RES` serves both Telecom and PC-Link in each release, version-specific bytes, and `TELECOM.HLP` differs between 3.03 and 3.05 |
| Whole-file equality source to destination | **Not achieved** in any manual session; the four destinations this campaign created (S5–S8) are 0 bytes each, and S4's `RCV020.TXT` was already 0 bytes from an earlier interrupted run |

Negative results are the substance of this report. Nothing here is inferred from
a menu selection: every positive claim below is backed by a relay journal, a
native capture, or an extraction from a stopped image.

## Preparation

The 1991 reference archive `dmman.zip` was hashed before use,
`1661f8e6248b8dbba9926543de0009cede01acdd1849afa7742e87464d677142`, and its
PDF extraction, `2df87b2cbdb0f09a98624ec3a6a8a490d8f6a21ecf7c586548166cbda252641a`,
is the text every 1991 page citation in this report was read from. The 1991
copyright page and the chapter's own page numbers agree, so "printed page" here
means the number printed on the page, not a PDF index.

`dmport.zip` (`79601f96…`) and `pdmman.zip` (`05c6e81d…`) were already in the
laboratory; the Banks text was extracted as `DMPORT.TXT`, 6016 bytes,
`580d7d06b5f789acd2b0192d20531e7975a283e82575ef51cf475f5c9c70131d`. The 1988
archive named in the brief is missing: a depth-six search of `C:/DeskMateLab`
excluding the TVDog mirror and `sources/`, and a recursive listing of `sources/`,
found no DeskMate `.7z`, and nothing was acquired to fill the gap. That is the
campaign's one unmet documentary input, and the crosswalk says so where it cites
the second text.

## Phase B — laboratory preflight

Both stations are disposable copies of the stopped 005 images: station A's source
`0ff767b34a36162e2d81366069ddd2a42cce58d662a2cb149bb1b133d7e7997e` and station
B's `7bcfe197c16d4063c0ca73f830faf617876e9ed8f2dd4ddeb5c7558e19fd5dc2`, copied
byte for byte, with only the machine UUID, image path and automation port
changed. Ports 8791 and 8792, the two machine directories, the relay and the
campaign's evidence directory were reserved for this campaign; no other emulator
was running at setup and every session ended with a quit receipt.

The mouse preflight failed on both clones. `C:\DOS\MOUSE.COM` is present on the
image (34295 bytes) but `AUTOEXEC.BAT` never loaded it, so `MDIAG` refused with
`MDIAG: no mouse driver installed`. Each campaign clone's `AUTOEXEC.BAT` was
rewritten to load `C:\DOS\MOUSE` (the original kept as `AUTOEXEC.OLD`), both
stations were cold-booted, and `MDIAG 1.00` reported itself resident with the
pointer responding on both. Only the campaign clones were touched; the 005 images
and every sealed baseline are unchanged.

Serial delivery was confirmed before any transfer: S1 and S3 crossed 82 and 35
payload bytes in the two directions with the expected `On Line` states.

## Phase C — interactive ASCII transfer

### C1 — the clean session

S1 connected and left B's `Wait` row `Processing`; when its 30 seconds elapsed,
`Stop Auto Log` put B in the terminal `On Line`, and the session stayed up. A
then typed a marker, and B's port received 82 bytes. Part of that run is not
explained: after the marker the caller's stream continued with a 71-byte
control-framed run beginning `03 46 49 4c 30 34 00 00 …`, while A's screen
finished on the Autolog command list. S1 is reported here as an anomaly, not as a
transfer and not as a protocol observation.

S2 established the navigation baseline: `Alt+C` from an idle online terminal
opens the command screen with the session up, and the row list is visible with
`Wait For "", 30 seconds` in it. In S2 a bare `Enter` moved the highlight instead
of activating the first `Options` item, so that session carried no payload. S3
sent the marker pair that C1 needed: `MARK-B-006` appeared on A, `Ctrl+T` returned
B to its terminal without dropping the carrier, and B's `AFTER-CTRL-T` reached A
with A still `On Line`.

### C2 — the documented navigation

`Alt+C` and the Options menu's `Terminal` item both behave as the 1991 reference
describes (p. 125), and the connection survives the transition. `Alt+C` sent
while a row was `Processing` had no effect: the whole documented route presumes
an idle application, which is why C1 required the row to finish first.

The manual transfer dialog is reached with `Options` (F5), then the `T` mnemonic,
then `Enter`. A bare `Enter` on the highlighted first item is not enough and once
opened a Save File dialog instead, so this laboratory's rule is `F5`, `T`,
`Enter`. The dialog is the same `Transfer File` dialog the autolog `Transfer` row
opens, which matches the crosswalk's rows 3 and 4.

### C3 - the transfer that only one end completed

S4 sent `ASC006.TXT` (113 bytes) from A with the manual `Options` →
`Transfer file` dialog and reproduced the sender's documented progress window:
`ASCII FILE TRANSFER`, `FILE: ASC006.TXT`, `SENDING RECORDS: 1`, `CANCEL`. "1"
is a record count, not a byte count; the whole file crossed in one record.

B could not receive in S4: its destination `RCV020.TXT` already existed, empty,
from a run that the host's 295-second command cap killed mid-session, so the
application raised `OVERWRITE`.

S5 to S8 therefore armed B first, with a fresh destination name each time, and
only then started A's send. The wire result is the same in all four, and the
destination is empty in all four:

| Session | Destination created | Wire A→B | Wire B→A | Destination after stop |
| --- | --- | --- | --- | --- |
| S5 | `RCV022.TXT` | 113 bytes, identical to the source | none | 0 bytes |
| S6 | `RCV023.TXT` | 113 bytes, identical | `0x0d` | 0 bytes |
| S7 | `RCV024.TXT` | 113 bytes, identical | `0x20` | 0 bytes |
| S8 | `RCV025.TXT` | 113 bytes, identical | `0x47` (`G`) | 0 bytes |

"Identical" is checked, not assumed: the relay journals' `a_to_b` data events
concatenate to `ASC006.TXT` byte for byte in S4, S5, S6, S7 and S8, SHA-256
`18513c2b058fcd69c89986a2f743d842eea0e12cc667d5c4615421590ebd24aa`. The stream
is unframed, keeps its CR LF pairs, carries no modem-result prefix and no
terminating `0x1a`. The 004 and 005 prefix is absent because these sessions
opened the receive after the connection event, which is what the manual route
makes possible.

The receiver side is where the campaign stops, and the retained journals explain
it. On `OK` the application creates the destination file (proved by the file's
presence and 0-byte size in the stopped image) and opens the receive information
window that the 1991 reference describes: "The ASCII file transfer (in receiving
mode) includes an information window that displays the incoming file. This
window lets you visually verify error messages" (p. 120). The window is present
and empty in the capture taken immediately after arming. It is gone in a later
capture, and in S5, S7 and S8 that first window-absent capture precedes the first
a→b payload byte in the relay's own event order, so the window had closed before
B saw any payload. No input the sessions tried dismissed it: `Enter` (S6), a
left-button click (S7) and `Space` (S7) all left it open in the following
capture.

The reason is in the dialog, not in the receive routine. The session never edited
`Timeout:`, so every receiver ran with the application default of `20 seconds`,
visible in the S5 and S8 dialog captures. The 1991 reference defines that field at
p. 120 as "the number of seconds that you want Telecom to wait without sending or
receiving any characters before it closes the file and ends a transfer", and its
glossary repeats the meaning: the inactivity interval after which "the computer
closes the file automatically". B was armed 26.0–34.0 B-guest-seconds before the
sender's first byte reached it, in every session. A receive that has waited more
than 20 seconds without a character has already ended by its own contract, so the
payload arrived at a port with no receive open. B's UART took all 113 bytes
(`taken` 132 at the last observation, `pending` 0), but no application consumed
them: delivery and consumption are separate results, and only delivery is
established here.

| Session | B armed at `OK` (B emulated ms) | First a→b delivery (B emulated ms) | Arming to first byte (B emulated s) | Last a→b delivery (B emulated ms) | Observed after the last byte (B emulated s) |
| --- | --- | --- | --- | --- | --- |
| S5 | 149,873–154,153 | 180,116–180,178 | 26.0 | 184,257–184,432 | 22.8 |
| S6 | 141,005–145,296 | 173,872–173,929 | 28.6 | 178,072–178,127 | 45.1 |
| S7 | 134,444–138,663 | 172,592–172,648 | 34.0 | 176,672–176,727 | 38.6 |
| S8 | 157,166–161,390 | 188,272–188,328 | 26.9 | 192,346–192,402 | 50.3 |

Brackets are B's own emulated clock, sampled about every 55 ms by the relay's
observation reads; the two guests are independently clocked and no timestamp
from one is compared with a timestamp from the other. "Observed after the last
byte" runs to B's final observation before the relay ended (S5 207,230 ms; S6
223,207 ms; S7 215,281 ms; S8 242,677 ms). The observation continued to each
station's quit: S5 208,273 ms, S6 224,267 ms, S7 215,936 ms, S8 243,555 ms.

The post-delivery interval answers one question only: whether the receiver was
watched past its own timeout. It was, by a wide margin — 22.8 to 50.3 of B's own
emulated seconds after the final payload byte, against a 20-second timeout — and
the application still had not written a byte; by then it had long since returned
to the command screen. What that interval does **not** establish is a persistent
receive stall. The receive was over before the payload arrived, so the correct
statement is an unwritten destination within the observed interval, with timeout
expiry as the consistent explanation for a window that closed before delivery.
The manual receive path has not been qualified at all.

Neither end terminated the transfer, because no transfer was running. The relay
stopped on its own budget — 150 host seconds in S5, 170 in S6, 180 in S7 and S8 —
with Telecom idle on the command screen. Each station was then quit through its
authenticated automation socket: both quit receipts report `ok`, `held: false`
and the token removed, and the emulated clocks at quit were S5 208,080 / 208,273 ms,
S6 226,166 / 224,267 ms, S7 218,407 / 215,936 ms and S8 246,293 / 243,555 ms
(A / B). The destination was read only after both processes had stopped, which is
why it records what the application left on disk rather than an in-flight cache.

| Session | Relay end (host s) | Quit A / B (emulated ms) | Quit result | Destination read |
| --- | --- | --- | --- | --- |
| S5 | 150.0 | 208,080 / 208,273 | `ok`, `held: false`, token removed | 0 bytes (2026-12-02 re-read) |
| S6 | 170.1 | 226,166 / 224,267 | `ok`, `held: false`, token removed | 0 bytes (2026-12-02 re-read) |
| S7 | 180.1 | 218,407 / 215,936 | `ok`, `held: false`, token removed | 0 bytes (2026-12-02 re-read) |
| S8 | 180.0 | 246,293 / 243,555 | `ok`, `held: false`, token removed | 0 bytes (2026-12-01) |

The reverse channel is smaller than it first looked. S5 carried nothing, and S6–S8
carried one byte each: `0x0d`, `0x20` and `0x47`. None was a response to the
payload. They crossed 1–14 B-guest-seconds after the arming bracket and
24.4–25.8 seconds before the first payload byte, and each matches what the
session itself sent while the information window was up: S6 pressed `Enter` to
test whether the window would dismiss (the following capture shows it did not),
S7 pressed `Space`, and S8 typed `GO6` into `Command to start transfer`. The
receiving station never answered the sender.

S8 tested the documented readiness signal directly. The `Command to start
transfer` field is inactive until `Receive` and `ASCII` are chosen, and it
accepts keyboard text: the capture shows `GO6` in the field with `Receive` and
`ASCII` set, next to the default `Timeout: 20` that ended the receive. `Add
carriage return` was clicked but the checkbox stayed clear, so the documented
optional CR was **not** part of S8 — a defect in the session, not in the
application. Of `GO6` only `G` crossed, so the readiness command was neither
fully transmitted nor terminated. It crossed 25.8 seconds before the first
payload byte, with less than 20 seconds of receive time left, so it was not a
signal the sender could have waited on.

### C4 — not executed

C4 is conditional on C3 in the brief's own words ("Once C3 succeeds"), and C3
never had a payload arrive at an active receive. The prepared pair sources exist and are
described here for a later campaign: `EOF6A.TXT` and `EOF6B.TXT`, both 113
bytes, differ only at offset 65 where one holds `0x1a` and the other a printable
byte, and `CR006.TXT` is 109 bytes for the CR/LF options. No option was varied
against a receiver that never wrote, because such a run cannot distinguish text
normalization from a receive that had already ended.

## Phase D — XMODEM

Not started. The `Xmodem` radio sits in the same dialog, uses the same receive
path, and the manual step order requires the receiver to open first. With the
receive leg producing a 0-byte file and a single transmitted byte, an XMODEM run
would have measured the same closed receive and produced no block boundaries,
sequence numbers, checksums or end exchange to report. No `XMODEM` session was launched,
no variant is named, and the 256-byte all-values source (`X256B.BIN`, 256 bytes,
`40aff2e9…`) and the 300-byte non-aligned source (`X300C.BIN`, `04773f87…`)
remain unexercised. The campaign does not claim binary transparency, whole-file
equality, or the reverse byte as an acknowledgment of anything.

## Phase E — Autolog synchronization, as far as it got

The manual path was the campaign's priority and it never completed, so the
autolog synchronization experiment was not run end to end. Three findings from
the manual sessions bear on it directly.

The `Command to start transfer` field does accept keyboard text — S8's capture
shows `GO6` in the field — so the earlier campaigns' suspicion that dialog text
fields refuse input is not general. What fails is the transmission: one byte
crossed, with no continuation and no CR. Whether that is a queue limit, an
interaction with a receive that had already ended, or a serialization defect in
the command handling is unresolved.

`Wait for string` is still unqualified on its string parameter. Every row this
campaign created, by scripted dialog visit and by direct editing, displays
`Wait For "", 30 seconds`; the empty string is what the application stores and
renders, and no non-empty value was observed to persist. The row remains useful
only as a port owner, which is exactly the role 002–005 used it for.

Because the manual route is documented, lawful to operate and still unqualified
at the receive leg, the campaign stopped here rather than turning into an Autolog
debugging session — which is what the brief asked for.

## Phase F — shared communications resources

An offline scan of the release media in the laboratory compared the installed
3.05 with 3.03:

| File | DeskMate 3.05 (`dm305dk3.zip`) | DeskMate 3.03 (`dm303dk4.zip`) |
| --- | --- | --- |
| `PROTOCOL.RES` | 11522 bytes `87c5b648f7d49eff79ebbfe73e38e903ffb853c2761b0b456de03d747f706cc6` | 11590 bytes `80d520d2ea57aee7a50cf29c43b8178e9e47d5d9f9691dca919bd11792a17f57` |
| `TELECOM.HLP` | 27648 bytes `d78ef6d6863cf2188aabb304f0f9c190c01c1dde4e8f3d6ecd6264751b7209a2` | 27648 bytes `425af4f7b16637cf22c5d034cf85ababfd1ba35c45f331cdd5acf21471392f9a` |
| `TELECOM.PDM` | 35661 bytes `492015d6d2bc51de123d61636cc97aacf4e78efd8576c23c3c2eab8061fb34b5` | 35695 bytes |
| `PC_LINK.PDM` | 72087 bytes `3334347668812343e5deef2b6058b4e75f9dd6fe257868f994fee9215f49adbf` | 71429 bytes `4a9df9b3b265a416d5353cb07b6c8241b9d2ab8f5fa73f5dc943cc3ca69020d9` |
| `PC_LINK.HLP` | 12288 bytes `fe1d85ca310e8d7f79fc59673b880238abbf01d3cecc1b876792dc47aa892f8b` | 11264 bytes `6a77fe516b7a8b9e676d0a0a7825274c2fe794c53e59fffa1a4840d4b6e54375` |

One `PROTOCOL.RES` ships with both applications in each release, and it is not
the same bytes across releases: the resource is shared by filename and by
installation, and it is version-specific in content. `TELECOM.HLP` keeps its
size between releases but not its bytes. Nothing here establishes which module
implements a protocol; the filenames are not evidence of ownership, and the
manual's XMODEM description lives in the application's help and the reference
text, not in the resolution file.

`TELECOM.HLP`'s extracted text is a topic index rather than prose: 518 printable
runs, with `TRANSFER`, `information` and `Transfer File.db` among the hits. It
names topics and a data file but carries no step text this campaign could use, so
the crosswalk's procedural claims come from the printed manuals.

## Evidence

Every claim above has a private artifact under
`private-evidence/telecom-006-20261201`: `receipts/paired-s1.json` …
`paired-s8.json` with per-byte journals, `receipts/session-s1-steps.json` …
`session-s8-steps.json` with each control instruction and its outcome,
`captures/s1` … `captures/s8` framebuffer sequences, the extraction receipts from
the stopped images, `setup.json` for the station copies and hashes, and
`receipts/resource-scan.json` for Phase F. The activity receipt is
`docs/evidence/telecom-006-activity.json`; usage receipts are in
`docs/evidence/agent-usage/`.

The S5–S7 extraction receipts are not valid as they stand. They were written by an
extractor revision that passed the guest path with backslashes, so `FatVolume.read`
raised and each receipt recorded `absent`; only S8's receipt used the corrected
forward-slash path. The 2026-12-02 correction re-read the retained stopped
station-B image with the corrected path, read-only, and wrote a new receipt rather
than overwriting the originals: `receipts/reread-b-destinations.json` (image
SHA-256 `e99b3576e1322af9daa5ce0785b1fbf49c764c9080a1ae30a4a7aac63f6c7969`).
`RCV022.TXT`, `RCV023.TXT`, `RCV024.TXT` and `RCV025.TXT` are all present and all
0 bytes, so the destinations were created as the report says; only the extraction
receipts were wrong. The re-read also lists the three earlier `RCV0*.BIN` files
and the pre-existing `RCV020.TXT`.

The synthetic sources stay out of Git: the transfer sources are reproducible
from this report's hashes and the campaigns' own scripts, the destinations are
all 0 bytes, and no destination was ever written. Publishing a 0-byte file would
record the failure without carrying any bytes to compare, so this campaign adds
no fixture.

## Limitations and open questions

- The receive leg is unqualified, not shown to be broken. The destination is
  created, the information window opens, and the UART takes every byte, but the
  receive had already ended before delivery: the selected 20-second `Timeout`
  elapses during the 26–34 B-guest-seconds the sender takes to arm. The exact
  instant the window closes is not bracketed — it is present at arming and gone
  at the next capture — so "the timeout closed it" is the consistent explanation,
  not a measured one. Whether the manual route writes when the payload arrives
  inside the timeout is the next experiment, not a conclusion of this one.
- Delivery and consumption are separate. `taken` (132 at the last observation)
  counts bytes the destination UART removed from its input queue; it does not
  show that the application read or wrote them. No capture shows the information
  window containing a byte, because the window was already closed when bytes
  arrived.
- The single reverse byte in S6–S8 (`0x0d`, `0x20`, `0x47`) is reported only as
  what crossed. It is not an acknowledgment and not evidence of a protocol: each
  byte matches a key the session itself pressed at the information window, and
  crossed 24–26 seconds before any payload. Why a dialog keystroke reaches the
  serial port at all is unresolved, and S8's `G` is the first character of a
  three-character command only because that is where typing starts.
- `Add carriage return` was left clear in S8 because the click did not toggle it;
  the documented optional CR is untested.
- `Wait for string` persisted empty in every row; whether the string can be
  stored at all is open, and the row was usable only as a port owner.
- No XMODEM run was made, no variant is named, and no byte value above `0x7f`
  was transferred in this campaign.
- The 1988 second edition was not available; the Personal DeskMate/3.0x
  reference was used for the edition comparison and no 1988 page is cited.
- The S1 71-byte control-framed run remains unexplained and is not interpreted.
- The guests are independently clocked; data bytes are bracketed between
  observation receipts, not individually stamped.

## Next experiment

One controlled session should put the payload inside the receive's own contract:
arm the manual receive on B, then start A's send immediately, without touching a
key on B, so the first byte arrives well inside the 20-second `Timeout`. Record
B's `taken` counter and the first and last delivery brackets as above, and take
one capture between the first byte and the timeout so the information window's
state is observed while a payload is outstanding rather than after it.

If the destination is still 0 bytes, vary one thing at a time: first the `Timeout`
value in the same documented field, so the window cannot close mid-delivery; then
the arming point, repeating with the receive started from the terminal screen
rather than the autolog list. Only after a written destination should C4's paired
option experiments and Phase D's XMODEM run follow. No hypothesis about the
emulated UART's status registers is needed until a receive has actually been
active when bytes arrived.
