# Telecommunications 007 — synchronized manual transfer and XMODEM qualification

This campaign repeats the manual `Transfer File` receive leg of
[Telecommunications 006](deskmate-telecom-006.md) with both stations prepared
before either side is committed. The 006 send was byte-identical, but its first
payload byte reached the receiving station 26–34 receiver-emulated seconds after
arming against a 20-second inactivity timeout, so the exchange began well after
the window should have expired. 006 recorded its window present at arming and
gone before that first byte, but never carried a byte into an open window, so it
left the receive mechanism unqualified, not defective; 007's B3 control is what
shows the timeout producing an empty destination.

The synchronized procedure in
[deskmate-telecom-007-procedure.md](deskmate-telecom-007-procedure.md) delivers
the first payload byte 1.17–6.87 receiver-emulated seconds after arming, and the
whole 113-byte ASCII file arrives intact.

## 1. What this campaign tested

1. Whether preparing both dialogs before arming either side removes the 006
   timing failure (Phase A/B).
2. Whether the native inactivity timeout can be raised to a documented value
   and holds it (B1–B3).
3. Whether the receive window, not the host clock, explains 006's empty
   destination (B3 control).
4. Whether the two-station laboratory can qualify native XMODEM (C1–C3), text
   transformations (B4), and the readiness command (D).

## 2. Method

### 2.1 Stations

Both stations are disposable derivatives of the 006 campaign installations, with
new machine UUIDs, their own copies of the disk and NVRAM images, and separate
relay ports (A 8801, B 8802). The 006 originals, sealed baselines and evidence
were not touched.

| Station | Disk image SHA-256 (start of campaign) |
| --- | --- |
| A | `7d38e71c2d54ef21d8138752637f9d6d6df48361093173e067c96358bf674f3c` |
| B | `e99b3576e1322af9daa5ce0785b1fbf49c764c9080a1ae30a4a7aac63f6c7969` |

Both `AUTOEXEC.BAT` files load `C:\DOS\MOUSE`, and the first cold boot of each
derivative ran `MDIAG 1.00` to residency and advanced the emulated pointer
before any Telecom dialog was opened, following the
[mouse-ready baseline](../research/experimental-lab-operating-posture.md) and
the [graphical automation runbook](graphical-automation-runbook.md). Mouse
readiness therefore persisted across cold boots into the 007 derivatives.

### 2.2 Two gates

Every session passed two inspection gates, both in the receiver-emulated frame
of reference:

- **Preparation gate.** Alt+C is ignored while an Autolog row is still
  `Processing`, and keystrokes typed while it is `Processing` go to the terminal
  and are transmitted. A session that skipped this check in this campaign sent
  its whole dialog script to the peer as data (preserved as
  `b2-prepfail`). The gate holds until both idle screens show `On Line` with no
  `Processing` row.
- **Arming gate.** Both stations are left in their prepared, uncommitted
  `Transfer File` dialogs and captured. Neither side has started a timer, and no
  byte has been sent. Only after that inspection is the receiver's `OK` clicked.

### 2.3 Observation discipline

The relay journals every byte in each direction with the byte count and a
timestamp taken from the sending station's own emulated clock. A station's
`.time` (guest clock, seconds), its capture series and its UART `taken` counters
are reported separately. No interval in this report mixes two stations' clocks.
"Armed at" means the first receiver observation after the activating click, not
the click's intent: the relay's observation loop is paused while it performs a
pointer gesture, so the sample before the click does not bound the arming
instant.

## 3. Phase A — activation latency

006 activated the receiver and then spent host seconds preparing and committing
the sender, so the receiver's 20-second inactivity timer was already running.
007 prepares both dialogs first (procedure steps 3–5), arms the receiver, and
commits the sender within about one guest second.

| Session | Source | Activation | Receiver armed at | First payload byte | Arming to first byte |
| --- | --- | --- | --- | --- | --- |
| B1 | `ASC006.TXT`, 113 B | pointer `OK` | 243.301 s | 250.117–250.173 s | 6.816–6.872 s |
| B2 | `ASC006.TXT`, 113 B | `Enter` | 253.686 s | 254.859–254.918 s | 1.173–1.232 s |
| B3 | `ASC006.TXT`, 113 B | pointer `OK` after a 35 s delay | 248.941 s | 281.848–281.903 s | 32.907–32.962 s |

The pointer activation costs about 5.6 s more than the keyboard activation
because the gesture includes a pointer homing and calibration pass; B1's single
arming-to-delivery interval is 6.8 s, B2's is 1.2 s. Both are inside the
five-second target for the keyboard path and just outside it for the pointer
path, and both are far inside the 60-second timeout selected for the transfer.

`Enter` activates `OK` in the sender's dialog on this build. The relay recorded
the keystroke (`a key 28`) and no `OK` click followed, so the fast path was used
for B2 and B3's sender activation.

## 4. Phase B — clean ASCII transfer

### 4.1 B1 — positive transfer

- Destination `RCV040.TXT`, fresh, 113 bytes after shutdown.
- Receiver `Timeout:` field cleared and set to `60`; the prepared capture shows
  `60`, and the receive ran past 60 s only after the last byte, as an inactivity
  timeout should.
- Carrier was established before either dialog was prepared (relay `connection`
  event; both status lines `On Line`).
- `Command to start transfer` was left empty.
- The `INFORMATION` window held the incoming text at +2.5 s, was still open in
  the capture 60.45 s after the last byte, and was gone in the capture at
  +64.87 s, when the command screen was back. That bracket is the 60-second
  inactivity timeout expiring on the receiver's own clock.
- The sender stayed `On Line` and was observed for 196.7 s after its last byte.
- Reverse channel: 0 bytes.
- Wire: 113 bytes, SHA-256 `18513c2b058fcd69c89986a2f743d842eea0e12cc667d5c4615421590ebd24aa`.
- Destination: 113 bytes, same SHA-256 as the source, `equals_reference: true`,
  first difference null.

### 4.2 B2 — repetition

- Fresh destination `RCV041.TXT`, 113 bytes after shutdown, byte-identical to the
  source and to `RCV040.TXT`.
- `Enter` activation, arming-to-first-byte 1.173–1.232 s.
- Reverse channel: 0 bytes.

The repetition reproduces B1's result with a different activation mechanism, so
the successful receive is not an artifact of one fortunate pointer gesture.

### 4.3 B3 — timeout control

- Same source, same `Straight ASCII` options, `Timeout:` set to `20`, and the
  sender deliberately activated 35 s after the receiver.
- The prepared capture shows `20`; the delay capture (`b-before-send`) shows the
  receiver back on its command screen, so the window had already closed.
- The wire still carried all 113 bytes (`taken` 132 on the receiver, including
  the modem result text), and the sender completed normally; the receiver was
  observed 28.0 s past its last byte and did not reopen a window.
- Destination `RCV042.TXT` was present and **0 bytes** after a verified stop of
  both emulators, re-read once more after the process stop to be certain the
  image on disk was final.

B3 therefore reproduces an empty destination with a *deliberate* over-delay in
007's own stations, and B1/B2 show a full file with a timely activation. That
makes the timeout explanation a supported control result rather than an
inference from timing arithmetic. It stays a separate observation: 006 recorded
its window present at arming and gone before its own first payload byte, with
the default `Timeout: 20` visible in its captures, but never carried a byte into
an open window. Nothing here re-describes those 006 captures or adds to them.

## 5. Text-mode transformations (B4)

Not reached. The session that would have carried the `0x1a` control was spent on
the XMODEM selection attempt, and no transformation cell was run. See section 8.

## 6. Native manual XMODEM (C)

XMODEM could not be *selected* in the manual `Transfer File` dialog in any of
five attempts across three prepared dialogs, so no XMODEM exchange was
configured and cells C1–C3 remain unqualified. The attempts and their exact
outcomes are recorded because the negative result is a measured behaviour of
this build. Five failures to select one radio button do not establish that the
dialog, or the protocol implementation behind it, is unavailable or defective;
only the selection gestures themselves are measured here.

Three prepared dialogs were driven with the same steps used for ASCII:
`Alt+C`, `F5`, `T`, `Enter`, filename typed, `Receive` or `Send` clicked, then a
click on the `Xmodem` radio. In every prepared capture the `Xmodem` radio is
still unselected and `ASCII` remains selected:

| Attempt | Station | Pointer click | Keyboard follow-up | Node selected |
| --- | --- | --- | --- | --- |
| C1 (c1) | B receive | label (412, 239) | none | ASCII |
| C1 (c1) | A send | label (412, 239) | none | ASCII |
| C1 (c1) | B receive | circle edge (388, 239) | none | ASCII |
| C1 (c1) | B receive | circle centre (396, 238) | `Space` after focus | ASCII |
| C1b (c1b) | B receive | circle centre (396, 238) | `Down` after focusing ASCII | ASCII |

In these five attempts the radio accepts focus (the label highlights, and the
ASCII option labels change shade with focus) but never takes the selection. The
pointer path is not generally broken in the same dialogs: `Receive`, `Send`, the
filename field, the timeout field and `OK` all respond to it.

Consequences observed on the wire and on disk:

- **c1 (first attempt).** Receiver armed after a `Receive` + `Xmodem` preparation;
the reverse channel carried a single `0x15`; the sender emitted 27 raw source
bytes (`00`–`1a`) and stopped at the embedded `0x1a`; the destination
`RCV050.BIN` was present and 0 bytes after shutdown. Because the prepared
captures show `ASCII` selected on both sides, the `0x15` is recorded but not
interpreted as an XMODEM initiation.
- **c1 (repeat).** No bytes in either direction; `RCV050.BIN` 0 bytes. The
sender's dialog was still open after the `Enter` activation and the fallback
`OK` click, so the send never started.
- **c1b.** Both dialogs prepared and captured, receiver armed, sender activated
by `OK` click; no bytes in either direction and `RCV053.BIN` 0 bytes. The
receiver's 60-second ASCII timeout expired with an open, empty destination.

Because the protocol was never XMODEM, C2 (binary transparency), C3
(non-block-aligned padding) and C4 (controlled corruption) have no prerequisite
and were not attempted. No XMODEM framing, sequence number, complement,
checksum, ACK, NAK or EOT observation exists for this campaign.

The prerequisite for a future XMODEM cell is a working way to select the
protocol in this dialog, or a positive demonstration that no gesture on this
dialog selects it. Five failed attempts do not settle which of those holds. The
003–005 campaigns also found the Autolog row's protocol field fixed at `A`, so
the row route is not an alternative without new evidence.

## 7. Readiness synchronization (D)

Not reached: it depends on the manual path being qualified first, and the
campaign's remaining time went to the XMODEM selection attempts. 006's
observation stands unchanged: `GO6` in `Command to start transfer` produced only
`0x47` on the reverse channel, with `Add carriage return` clear.

## 8. Unqualified cells and remaining questions

| Cell | State | Why |
| --- | --- | --- |
| B4a embedded `0x1a` | unqualified | session spent on XMODEM selection |
| B4b printable-byte control | unqualified | not run |
| B4c CR/LF options | unqualified | not run |
| B4d EOF vs inactivity | unqualified | not run |
| C1 one block | unqualified | XMODEM not selected in five attempts |
| C2 binary transparency | unqualified | depends on C1 |
| C3 padding / length | unqualified | depends on C1 |
| C4 controlled corruption | unqualified | depends on C1 |
| D readiness command | unqualified | not reached |
| E S1 stream | unqualified | not reached |

Open questions this campaign leaves:

1. Why the protocol radio does not take a selection while every other control in
the same dialog does. Candidates are an application-level quirk of the manual
dialog, a gesture the relay does not reproduce, or a redraw ordering effect; the
campaign did not distinguish them and did not modify the shared resource to find
out.
2. Whether a receive window that has closed with 0 bytes always leaves an empty
destination rather than no file: B3 and the three C attempts all left the file
present and empty, but only the ASCII path was exercised with a completed send.
3. Whether the `0x15` seen once on the reverse channel is an initiation byte or
an artifact of the ASCII receiver; it cannot be classified from one observation.

## 9. Evidence inventory

Campaign evidence is private and outside Git, in the laboratory's private
evidence tree for this campaign (`telecom-007-20261202`). The absolute host path
is kept only in the private campaign record, not in this repository:

- `station-a/`, `station-b/`: the two disposable derivatives (image, NVRAM,
  per-station configuration) and their launch receipts with pids.
- `receipts/session-<tag>.log`: the relay's JSONL event journal per session,
  including every data event with direction, bytes and the sending station's
  emulated timestamp; `receipts/paired-<tag>.json` is the relay's own receipt.
- `receipts/boot-<tag>.json`: prompts, `AUTOEXEC.BAT`, `MDIAG` residency and the
  pointer qualification for both stations.
- `receipts/steps-<tag>.json`: each control command with the relay's result.
- `result-<tag>.json` and `analysis-<tag>.json`: per-session summary and the
  arming/first/last brackets.
- `captures/<tag>/`: the periodic and named captures, including the prepared
dialogs, the armed receiver, the information window during delivery, the
command screen after completion, and the empty destinations.
- `fixtures/`: the campaign's copies of the source and the extracted
  destinations.

The publishable fixtures are the three `.bin` files in
`tests/fixtures/application-generated/telecom-007/`,
listed with provenance in the fixture manifest: the 113-byte synthetic source and
the two byte-identical native destinations (SHA-256
`18513c2b058fcd69c89986a2f743d842eea0e12cc667d5c4615421590ebd24aa`).
Stored bytes are the measured bytes: `.gitattributes` marks those `.bin` paths
`-text`, so a checkout on any host resolves to 113 bytes with that digest instead
of a line-ending-converted variant.

### Published captures

Three native frames are published through the site's reference-image workflow
(`website/reference-images.json` and `website/src/assets/reference/telecom-007/`).
Each published PNG is an unaltered copy of the frame in the private capture set,
so the manifest's `sha256` and `source_sha256` are equal, and each carries the
`LicenseRef-DeskMate-Documentary-Capture` sidecar naming the Tandy interface.

| Asset | Frame and timing | PNG SHA-256 |
| --- | --- | --- |
| `ui.telecom-007.prepared-transfer-dialog` | B1, station B held before arming: `RCV040.TXT`, `Receive`, `ASCII`, `Timeout 60` | `47cf0228b07eca38dfc72efee7b9f0fcddc27ee3ecff39e25c7b715f08141870` |
| `ui.telecom-007.receiver-information-window` | B1, `INFORMATION` window 60.45 s after the last payload byte, still holding the file | `e178b90970cb52aae61193cf0247137d72e42029bed1b67449e7d3dbf1243396` |
| `ui.telecom-007.xmodem-not-selected` | C1b, station B after the fifth selection attempt (centre click on `Xmodem`), `ASCII` still selected | `b9ed0aaf2ea248a052a94e114074add0f1a55d8733d13ea9db0728b06771e5e0` |

The captions in the manifest are bounded to what each frame shows: an unarmed
dialog, payload held at a measured receipt time (not protocol completion), and
one failed selection gesture rather than an absent protocol implementation.

## 10. Reproduction

1. Prepare the two stations as in section 2.1 and confirm the mouse driver
   after a cold boot.
2. Follow [the synchronized procedure](deskmate-telecom-007-procedure.md).
3. For a session, hold at the preparation gate until both status lines read
   `On Line`, prepare and capture both dialogs, then release the arming gate.
4. Shut both stations down through their sockets, wait for the recorded pids to
   exit, and only then extract the destination.

Two operational lessons from this campaign are now part of the procedure. A
quit receipt and a removed automation token are not proof that the emulator
process exited; the shutdown step waits for the recorded pid and records a
forced stop when it has to make one, and B3's destination was re-read after that
stop with an unchanged image hash. And a keystroke typed while an Autolog row is
`Processing` is transmitted as data; the preparation gate exists because one
session in this campaign sent its whole dialog script to the peer that way and
was preserved as `b2-prepfail` rather than discarded.
