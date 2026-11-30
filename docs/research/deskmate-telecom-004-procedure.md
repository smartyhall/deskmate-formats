# Telecommunications 004 — procedure (executed)

A narrow procedure written from what Telecommunications 003 left unresolved after
its integration correction. Every objective is recorded as passed, failed, or not
reached against its own evidence in
[the Telecom 004 report](deskmate-telecom-004.md). The procedure's session table
was superseded where it assumed a connection that outlives a relay session; the
report records that deviation and the role-swap sessions the primary question
required.

Read the [Telecom 003 report](deskmate-telecom-003.md) first. Its result stands as
corrected: the bidirectional native terminal reproduced, list focus was verified per
station, and the native file transfer carried no protocol byte. The receiver's
transfer row demonstrably executed — it created a 0-byte destination — while the
sender's state was never established.

## Why 003 could not settle the question

003 put the dial and the transfer in one Autolog list, then measured a zero-byte
window of 96.6 to 182.9 s of emulated time after `CONNECT` with no instruction to
either station. Three explanations fit that measurement equally well:

1. the sending row never executed, because the list that dials may not continue
   past the row that completes the call;
2. the sending row executed and both endpoints wait for the other to speak first;
3. the sending row executed and the transfer stopped on a condition 003 never
   observed.

Zero wire bytes cannot distinguish them, and neither can an empty destination: a
receiver that opens its file and waits looks identical in all three cases. 003 did
not record when the sending row would have started, so it also could not show that
the sender had a reason to be silent at any particular instant.

## Scope

In scope: one DeskMate 3.05 / MS-DOS 5.00 pair on one host, virtual modem, one
caller and one answerer, and the application's own transfer surface.

Out of scope, unchanged from 003:

- any modern protocol peer, host-side XMODEM/ASCII implementation, or synthetic
  "modem" that speaks a file-transfer protocol;
- cross-version or cross-edition interoperability;
- any change to the Layer A result or to the leading-byte question.

## The single variable this campaign changes

**One transfer row per session.** The Dial list and the Transfer list are separate
lists on each station, and only one of them is executed per session:

| Session | Station A executes | Station B executes | Preconditions |
| --- | --- | --- | --- |
| S1 | `Call 5550100` | `Wait For "", 30 seconds` | connection gate from 003 objective 1 |
| S2 | `Transfer "RCV006.BIN",R,A,20 seconds` | `Transfer "SND004.BIN",S,A,20 seconds` | destination `RCV006.BIN` verified absent immediately before; both stations already `On Line` |

Nothing else varies: same images, same dialog defaults (`ASCII`, `Send`), same
20-second row timeout, same relay, same pointer-focus step, `MDIAG` resident on both
stations before DeskMate starts.

## Objectives

Every objective is recorded against its own evidence, and the connection gate and
the transfer gate are never merged into one verdict.

1. **Reproduce the connection gate in session S1.** One `dial`, one `connection`,
   both terminals displaying the peer's distinct marker, both framebuffers captured.
2. **Leave the session with both stations still connected and no transfer row
   executed.** Confirm from the relay journal that S1 carried only the markers, and
   that the terminal view is the state each station is in at the end of S1.
3. **Establish, before the transfer session starts, which list will be executed.**
   Per station, take a framebuffer capture of the list with its rows, and record the
   pointer focus click that selects the row. A click is `accepted`, never verified;
   the framebuffer is the evidence.
4. **Start the transfer session with the destination absent**, proving absence at the
   DOS prompt (`File not found`) no more than one session before the attempt.
5. **Record the per-attempt observation interval for each of S3 and S4** (the two
   one-row sessions), using the same method 003's correction round established:
   emulated counter at the `connection` receipt, emulated counter at the last
   retained observation receipt, both stations reported separately, host elapsed
   time reported only for cross-checking.
6. **Capture the first actual protocol exchange, or the absence of one, with a
   measured window at least four times the row's configured timeout.** State the
   stop condition of every session: budget expiry, relay termination, application
   message, or unrecorded.
7. **Independently extract both destinations** from the stopped images and compare
   them byte for byte with `SND004.BIN`; `verified_transfer` stays false unless the
   payloads agree.
8. **Record the campaign either way**, including which of 003's three explanations
   the evidence now excludes, if any.

## Questions 003 leaves explicitly open

Record the answer or record that it stayed open; do not infer it.

- **Does the dialling list continue past the row that completes the call?** With one
  row per list this is not exercised, so the campaign must state that the question
  is out of scope here rather than answer it by implication.
- **Does a transfer row execute when it is the only row in the list?** This is the
  measurement that separates explanation 1 from explanations 2 and 3.
- **What does the row's `20 seconds` govern?** 003 observed no timeout message in a
  window up to 9.1 times that value, but a blank screen is not an unrun timer and
  its sending row's state was never established, so 003 could not say the value
  goes unenforced. If an attempt shows a message, record when and on which station.
  If none appears, record only that no timeout was signalled, together with whether
  the row's execution was established; do not report the absence of a message as the
  value not bounding a waiting receive path.
- **Which view does a station enter after `Ctrl+T`?** 003 saw the same chord become a
  wire byte in one phase and nothing in another. Any chord that lands in a session
  must be followed by a framebuffer capture, and its effect recorded as observed.
- **Does `A` select ASCII, or is it a default the dialog writes?** Only a row created
  with `Xmodem` selected can settle it, and only if the campaign declares that as its
  one extra variable — otherwise leave it unresolved again.

## Evidence and handoff

- Relay receipts and per-byte journals per session, with the emulated counters that
  every observation receipt carries.
- Every wire byte with its direction taken from the journal's `data` record and
  confirmed against the receiving station's own modem delivery. 003's correction
  round found a receipt that disagreed with its journal on the direction of the
  phase-5 byte, so direction is read from the journal and cross-checked, never
  inferred from which station holds the sending row.
- Framebuffer captures at each state change, published only through the reviewed
  reference-image manifest if the operator authorizes documentary exemplars.
- Raw guest images, captures and journals stay outside Git; the sanitized activity
  receipt, the report and a usage receipt are the Git deliverables.
- Terminate only this campaign's own emulators, through their own sockets, and
  record each quit receipt before reading the images.

## Licensing

This procedure is documentation released under the repository's
`GPL-3.0-or-later OR CC-BY-SA-4.0` terms, with the SPDX header in its sidecar.
