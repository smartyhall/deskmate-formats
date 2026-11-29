# DeskMate Telecom 003: native file transfer qualification

Campaign `telecommunications-003`, branch `freebuff/telecommunications-003`, base
commit `7290f5e` (the remote `main` at campaign start). It executes the
[Telecommunications 003 procedure](deskmate-telecom-003-procedure.md) written from
what [Telecommunications 002](deskmate-telecom-002.md) left unresolved, on the
same two-station laboratory, and it reports what the applications did rather than
what their dialog labels promise.

The campaign keeps the procedure's two qualifications apart and reports them
separately:

| Qualification | Result |
| --- | --- |
| Connection — did the two guests reach an application-level session in which each terminal sees the other? | **Passed**, reproduced from 002 |
| Transfer — did a file leave one application and arrive at the other, byte-identifiably? | **Failed**, with the boundary measured between the application's receive-open and the first protocol byte |

No transfer is claimed. The destination files exist and are empty; the sender put
no protocol bytes on the wire; and the only bytes either guest transmitted after
`CONNECT` are the ASCII codes of two control chords that a terminal view forwarded
to its peer as typed characters.

## Stations, images and transport

| Item | Station A | Station B |
| --- | --- | --- |
| Machine profile | `tandy1000rsx` | `tandy1000rsx` |
| Guest disk image | `telecom-003-a.img` | `telecom-003-b.img` |
| Image SHA-256 at setup | `21021c04dad1f20f4700442c191e4222c530a9f97e101a9af2216f0f1785a243` | `175575d565c018108800e44302cea956ecad362dd9bbfd6d6e613d3250eefb9b` |
| Automation endpoint | `127.0.0.1:8781` | `127.0.0.1:8782` |
| Native communications port | COM2 (`automation` backend) | COM2 (`automation` backend) |
| Role | caller, then receiver | answerer, then sender |
| Emulator | production 86Box 7.0 automation build, unchanged | same |

Both stations are disposable copies of the Telecommunications 002 campaign's own
stations, which derive from the 001 stations; the 001 and 002 evidence trees were
read as immutable inputs. The images are 54,525,952 bytes and their setup hashes
are byte-identical to the sources, so this campaign started from the state 002
reported and changed only its own copies.

Emulators ran visibly and were driven exclusively through the authenticated
loopback automation socket. No host keyboard or mouse input was injected, no
emulator display was clicked, and no public telephone number, online service or
third-party host was contacted; the dialled extension `5550100` is fictional.

Neither automation endpoint nor the campaign's control files collided with another
campaign: no 86Box process was running at campaign start, `127.0.0.1:8781` and
`127.0.0.1:8782` were unused and confirmed as listeners only after launch, and the
two unrelated Python processes holding `127.0.0.1:8765` were left untouched.

## What the campaign established

1. **The bidirectional native terminal connection reproduces.** One `dial` event
   and one `connection` event, 26 bytes in each direction, both applications
   showing **On Line**, and a framebuffer capture per station naming the other
   station's marker: `STATION A TO STATION B 003` appears on B, and
   `STATION B ACKNOWLEDGES 003` appears on A.
2. **Autolog list focus is now an explicit, verified step on both stations** — and
   the first attempt on B failed for a reason worth recording: B's qualified image
   contains no `MDIAG.COM` at all.
3. **The dial and the carrier are established observations**, not inferred from a
   screen: the relay's journal carries the Hayes prologue, `ATS7=60`,
   `AT X1 S10=20 DT5550100`, `RING`, `CONNECT 300` to both guests and the
   `connection` event.
4. **A transfer row with a fresh destination can be created and executed** by the
   application: the destination name was verified absent at the DOS prompt, the
   row in the list reads `Transfer "RCV005.BIN",R,A,20 seconds`, and executing the
   list created that file in the receiving guest.
5. **The first protocol exchange was not captured, because none occurred.** After
   `CONNECT` the receiving application opens its destination file and waits, and no
   protocol byte crosses in either direction for at least 96.6 s of emulated time.
   Why the sender stays silent — a row that never ran, or a row waiting for the
   receiver — is unresolved. The only two bytes that crossed after `CONNECT` in the
   whole campaign, `0x05` from B to A in phase 3 and `0x14` from A to B in phase 5,
   are control-chord codes, not protocol.
6. **Framing, checksum or CRC, block size, acknowledgments, termination and padding
   are therefore unresolved**, each with the capture that failed to settle it.
7. **The destination bytes were extracted read-only from the stopped image** and
   compared: `RCV003.BIN`, `RCV004.BIN` and `RCV005.BIN` are 0 bytes each, so
   `verified_transfer` is false.

## Method

Every phase used the same shape: restart or verify the guest, prove the pointer
diagnostic is live through the guest's own memory oracle, build rows through the
application's dialogs with the pointer, then hand control to the relay that owns
both automation sockets for a whole session and journals every byte it carries.

Instructions delivered during a session go through the relay's JSON control
channel. A control instruction is reported as `accepted`; it is never reported as
a guest action, and `guest_action_verified` stays false, so each interactive step
is corroborated by a framebuffer capture or by the application's own file system.

| Phase | Purpose | Dial | Connect | Application bytes A→B / B→A | Outcome |
| --- | --- | --- | --- | --- | --- |
| p1 | connection + markers, one row per station | 1 | 1 | 26 / 26 | passed; both terminals captured |
| p2 | Call + Transfer rows executed from row 1 | 1 | 1 | 0 / 0 | receiver created a 0-byte target; sender state unresolved |
| p3 | connection, then `Ctrl+T` chords, row-2 clicks, `Ctrl+E` | 1 | 1 | 0 / 1 (`05`) | receiver raised `OVERWRITE`; sender single byte |
| p4 | fresh destination, no input after the execute chords | 1 | 1 | 0 / 0 | receiver created a 0-byte target and waited |
| p5 | fresh destination, transfer started with the `Ctrl+T` chord | 1 | 1 | 1 / 0 (`14`) | `Ctrl+T` forwarded from A to B as terminal data |

## What the zero-byte sessions do and do not show

Phase 4 is the cleanest measurement: with a Call row and a Transfer row in the same
list, and no input of any kind after the two execute chords, the session reached
`CONNECT` and carried **zero** application bytes in either direction for 182.9 s of
emulated time. What that establishes is an absence of transmission, and no more.

- **The receiving application did execute its transfer row.** It created
  `RCV004.BIN` as a 0-byte file, which only the receive path does, and in phase 3
  it showed `Processing` before raising `OVERWRITE`. A row that opens its
  destination and then waits for data is the receiver's established state.
- **The sending application's state is unresolved.** A sender that never entered
  its row and a sender that entered it and is waiting for the receiver to speak
  first produce exactly the same zero bytes, and nothing retained here separates
  them.

The hypothesis that the Autolog list stops at the row that ends the call remains
consistent with the evidence — the terminal view took over the screen, and chords
aimed at the list arrived at the peer as data — but it is a hypothesis. An earlier
version of this report presented phase 4 as having established it. That claim is
withdrawn: **the empty destination shows that the receive row ran, and says nothing
about whether the next row did.**

## The observation window after each connect

A zero-byte result is only interpretable against the interval it was observed over,
and the rows themselves carry a `20 seconds` transfer timeout, so the window has to
be measured rather than assumed. It can be: the relay timestamps every receipt on
the host clock, and each observation receipt also carries the station's own
emulated millisecond counter. Because the `connection` receipt and an observation
receipt are written in the same tick, the emulated instant of `CONNECT` is a
recorded value in all five phases (interpolation bracket 0 ms), not an estimate.

| Phase | Relay budget | Emulated at `CONNECT` A / B | Observation end A / B | Emulated elapsed A / B | Bytes after `CONNECT` | Stop condition |
| --- | --- | --- | --- | --- | --- | --- |
| p1 | 150 s | 194,252 / 131,633 ms | 326,266 / 263,449 ms | 132,014 / 131,816 ms | 26 / 26 | budget expired |
| p2 | 165 s | 911,552 / 850,200 ms | 1,047,886 / 986,497 ms | 136,334 / 136,297 ms | 0 / 0 | budget expired |
| p3 | 215 s | 1,264,716 / 1,204,230 ms | 1,361,319 / 1,301,608 ms | 96,603 / 97,378 ms | 0 / 1 | unrecorded |
| p4 | 205 s | 1,588,015 / 1,529,460 ms | 1,770,941 / 1,712,405 ms | 182,926 / 182,945 ms | 0 / 0 | budget expired |
| p5 | 205 s | 2,004,579 / 1,947,362 ms | 2,185,217 / 2,128,032 ms | 180,638 / 180,670 ms | 1 / 0 | budget expired |

Reading the table:

- **The two guests are independently clocked**, so there is no single emulated
  clock and the two columns differ by a fraction of a second. The host elapsed time
  for the same intervals is 133,536 ms (p1), 143,795 ms (p2), 105,093 ms (p3),
  183,681 ms (p4) and 182,881 ms (p5); it is reported for cross-checking only and is
  never substituted for the emulated interval.
- **No timeout message was observed, which is a narrower statement than "no
  timeout fired".** Every window is between 4.8 and 9.1 times the row's `20 seconds`
  timeout, and the final framebuffers of p4 and p5 — the two attempts that received
  no instruction after the execute chords — show an idle terminal with `On Line`, no
  timeout message, no error dialog and no progress indicator. An internal timeout
  that expires without writing anything to the screen cannot be excluded by a
  framebuffer, and neither can a timer that never started counting because the
  sending row never executed. Since the sender's row state is precisely what this
  campaign failed to establish, the observation bounds what was displayed, not what
  the application did internally.
- **The stop conditions belong to the harness, not to the application.** Four
  sessions ended when the relay's own `--seconds` budget expired with both
  endpoints untouched. p3's journal simply ends 105.1 s after `CONNECT`, inside its
  215 s budget, and that session retained no termination record, so its stop
  condition is recorded as unrecorded rather than guessed.
- **Transfer initiation is measured where it was attempted.** In p3 `Ctrl+T` went
  to both stations 24.4 s after `CONNECT`, the row-2 clicks at 27.0 s (A) and
  32.4 s (B), and `Ctrl+E` at 37.3 s (B) and 38.4 s (A); in p5 `Ctrl+T` went to B at
  25.1 s and to A at 25.3 s. Each instant is bracketed by the observation receipts
  either side to within 55 ms of host time.

## List focus: the pointer, and a missing diagnostic

The procedure asks for focus to be placed on the list itself with the relay's
pointer control. On station A that worked on the first attempt. On station B it
was refused with `guest mouse diagnostic not found in conventional RAM`, and the
cause is a property of the image, not of the pointer code: B's root directory
holds `MSGB.TXT` where A's holds `MSGA.TXT` and `MDIAG.COM`. Station B never had
the diagnostic.

That is also the honest explanation for 002's inability to distinguish "list had
focus" from "list did not": on B, no pointer focus step could have succeeded as
that image stood.

The 424-byte diagnostic (`b79d1f13…`) was copied into B's guest from the pinned
001 station A image with DOS `DEBUG`, then proven live before DeskMate started:
the guest printed `MDIAG 1.00 resident, segment 0803`, and the memory oracle
advanced two ticks over 120 ms at address 33470. With the diagnostic resident the
pointer focus click on B was accepted in every later phase. An accepted click is
still not proof that the application moved its selection, so the captures taken
immediately after the click are the evidence for focus.

## The native transfer surface, as executed

The Transfer File dialog behaved as 002 recorded: `ASCII` and `Send` are the
defaults, the direction radio is pointer-only, the `Filename:` field takes typed
text once clicked, and the directory line reads `C:\DESKMATE`.

Row text produced by the dialog this campaign:

| Station | Row 1 | Row 2 | Row 2 third field |
| --- | --- | --- | --- |
| A | `Call 5550100` | `Transfer "RCV003.BIN",R,A,20 seconds` | `A` |
| B | `Wait For "", 30 seconds` | `Transfer "SND003.BIN",S,A,20 seconds` | `A` |

The third field is `A` for both a send row and a receive row, and it was `A` with
the `ASCII` radio selected. It is still **unresolved**: this campaign did not
create a row with `Xmodem` selected, and nothing in the rows, the dialog or the
wire distinguishes "A" as ASCII from "A" as an unrepresented default. The `Wait`
string also still does not persist; `Wait For ""` remains what the dialog writes.

The source file is synthetic and its identity is pinned: `C:\DESKMATE\SND003.BIN`,
64 bytes (`(i * 7 + 3) mod 256`, one byte short of an XMODEM 128-byte block),
written at the DOS prompt with `DEBUG`, confirmed by `DIR` at 64 bytes before
DeskMate started, and confirmed after the stop by reading the image: 64 bytes,
SHA-256 `39e3d7b6b5d075d37d053ad89b24b41bef4f3c29760c84447cab3f3be1882241`,
which matches the intended payload byte for byte.

The three destination names were checked to be absent at the DOS prompt before
each attempt (`File not found`), and all three exist afterwards as 0-byte files:
the receive path opens its target as soon as the row executes, and the application
then waits for data that never arrives. A second execution of the same row raises
`OVERWRITE — File already exists, overwrite?` before any protocol byte, which is
what phase 3 measured.

## What the wire carried, and what it did not

The relay journals every byte a guest transmits, with direction, so the protocol
record is independent of what the applications display. After each `CONNECT`:

| Phase | A→B | B→A | Bytes |
| --- | --- | --- | --- |
| p1 | 26 | 26 | the two typed markers, one byte per `data` event |
| p2 | 0 | 0 | none |
| p3 | 0 | 1 | `0x05` |
| p4 | 0 | 0 | none |
| p5 | 1 | 0 | `0x14` |

Those two single bytes are attributed to control chords rather than to a protocol.
The relay addresses chords by DOS scan code (`0x12` = E, `0x14` = T), and the byte
that reaches the peer is the ASCII control code of the resulting chord: `Ctrl+E` is
`0x05` (`ENQ`) and `Ctrl+T` is `0x14` (`DC4`). The timing matches the attribution:
the `0x05` followed the `Ctrl+E` sent to B by 0.16 to 0.22 s, and the `0x14`
followed the `Ctrl+T` sent to A by 0.12 s. A terminal view consumes keystrokes as
data — the behaviour 002 recorded for menu accelerators — so a chord aimed at the
application reaches the peer as a character. "The sender sent ENQ" would therefore
be wrong here: nothing in this campaign shows the application originating a
protocol byte.

Direction is read from the journal rather than assumed from the roles, and each
byte is confirmed twice: the `data` record names the direction, and the receiving
station's own modem delivery names where the byte landed. The `0x05` is logged
`b_to_a` and delivered into station A's guest; the `0x14` is logged `a_to_b` and
delivered into station B's guest. The second byte therefore leaves the station that
was receiving the file, not the one that was sending it, so neither byte shows the
sender acting.

One loose end stays open: the same `Ctrl+T` produced no byte in phase 3 and a byte
in phase 5, so which view a station had entered is not settled.

| Property | Status | Basis |
| --- | --- | --- |
| Framing (`SOH`/`STX` or none) | unresolved | no frame byte was ever transmitted |
| Checksum or CRC | unresolved | no block was transmitted |
| Block size | unresolved | no block was transmitted |
| Acknowledgments | unresolved | neither direction carried a control byte from the application |
| Termination | unresolved | no transfer reached an end condition |
| Padding | unresolved | no block was transmitted, so padding was not exercised |
| `A` field in the row | unresolved | `A` for send and receive rows, with `ASCII` selected |

The captures that failed to settle these are `paired-p3`, `paired-p4` and
`paired-p5`: their journals contain no application byte after `CONNECT` beyond the
chord codes above.

## Why the transfer did not qualify

The boundary is precise and it sits above the transport: the modem pair carried
every byte offered to it, the applications were connected and both showed
**On Line**, the receiving station opened its destination file, and then neither
application transmitted anything the other could answer.

Three mechanisms are consistent with the retained evidence, and this campaign did
not separate them:

- the sending row never executed, because the list that dials may not continue
  after `CONNECT` and the terminal view could not be left with the chords
  available here;
- the sending row executed and waits for the receiver to speak first, while the
  receiver waits for data — two endpoints each waiting on the other; or
- the sending row executed, offered its data, and the transfer stopped on a
  condition this campaign did not observe.

The empty destination is evidence that the *receive* row executed; nothing retained
here shows whether the send row did. What is established is narrower than an
explanation: across 96.6 to 182.9 s of emulated observation after `CONNECT`, with
the connection verified and both stations **On Line**, the wire carried no
application byte and the receiver's destination stayed empty. No framing was
therefore observable.

## Deviations from the procedure, recorded

1. The stations are copies of 002's stations rather than fresh copies of the 001
   images. The 002 images are themselves disposable 001 copies with the same
   hashes and 002's tree stays read-only, but the lineage is one step longer than
   the procedure assumes.
2. `MDIAG` had to be installed on station B before the pointer focus gate could be
   attempted there. The image, not the procedure, was deficient.
3. Between phases the stations were hard-reset rather than left as the previous
   phase ended, because A's application kept displaying **On Line** after its relay
   closed and `Ctrl+T` did not leave the terminal view.
4. The transfer rows sit in the same script as the call, which is the combined
   variable the procedure asks to declare. Phase 4 shows that the combination does
   not produce a transfer inside its observation window; it does not show why.
5. No attempt used a protocol other than the dialog default and no second property
   was varied, so there is no controlled comparison of ASCII against XMODEM.

## Limitations

1. **No completed native transfer**, and no protocol byte from either application.
2. **The transfer start is not attributable** to one mechanism; all three
   candidates above remain open, and the absence of any timeout message inside a
   window several times the configured 20 s is not enough to choose among them — an
   unobserved message is not an unrun timer, and the sender's row state is the very
   thing left unresolved.
3. **The `A` field is still unresolved**; this campaign adds only that it is
   written identically for send and receive rows with `ASCII` selected.
4. **The `Wait` string still does not persist**, so the string comparison remains
   unexercised.
5. **Only the dialog defaults were used**, so ASCII/XMODEM differences are not
   measured.
6. **The guests are independently clocked**, so there is no single emulated clock:
   the per-attempt intervals above are reported per station and differ by a few
   hundred milliseconds, and one receipt covers a batch of bytes.
7. **The destination files prove opening, not writing**: a 0-byte file records that
   the row executed and says nothing about how a receipt would have been framed.
8. Station B's image was modified in-guest to add `MDIAG.COM`; that modification is
   recorded in the campaign receipts and is unrelated to Telecom itself.

## Next work this enables

The experiment this campaign argues for is specified as
[Telecommunications 004: separate transfer sessions](deskmate-telecom-004-procedure.md).
It runs one transfer row per session, after the connection is verified and with the
destination cleared immediately beforehand, and it records the same per-attempt
observation interval this report now recovers, so that a zero-byte result can be
attributed to a running row rather than to an unknown state.

- Only after that read framing, checksum, block numbering, `ACK`/`NAK`, `EOT` and
  padding from a wire capture, and only then decide whether the `A` field selects
  anything.
- Keep the pointer-focus step and the `MDIAG` precondition: a guest without the
  diagnostic cannot satisfy the focus gate at all.

## Licensing

This report is documentation and is released under the repository's
`GPL-3.0-or-later OR CC-BY-SA-4.0` terms, with the SPDX header in its sidecar. The
attached captures are native guest framebuffers published under the operator's
2026-11-21 documentary-image authorization; the underlying DeskMate interface
remains Tandy Corporation's, and the project's licences cover only what the project
itself authored.
