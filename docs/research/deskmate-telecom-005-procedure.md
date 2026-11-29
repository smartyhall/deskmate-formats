# Telecommunications 005 — procedure (not executed)

A narrow procedure for the next campaign, written from what
[Telecommunications 004](deskmate-telecom-004.md) left unresolved. Nothing here
has been run. Every objective must be recorded as passed, failed, or not reached
against its own evidence.

Telecom 004 established that the sending row executes and that the transfer is an
unframed byte stream. Two things stand between that result and a whole-file
byte-verified transfer, and both are cheap to isolate:

1. the 19-byte modem result text (`RING\r\nCONNECT 300\r\n`) that the receiver's
   row wrote before the payload;
2. the single `0x06` the receiver originated about 55 ms after the sender's
   `0x1b`, in both sessions.

## Scope

In scope: the same DeskMate 3.05 / MS-DOS 5.00 pair, one host, virtual modem, one
caller and one answerer, and the application's own transfer surface.

Out of scope: any modern protocol peer or host-side file-transfer implementation;
cross-version interoperability; XMODEM qualification (still the one declared extra
variable, and still not spent); any change to the 001–004 results.

## The single variable per session

| Session | Station A list | Station B list | Variable |
| --- | --- | --- | --- |
| P1 | `Call 5550100`, `Transfer "SND005.BIN",S,A,20 seconds` | `Transfer "RCV010.BIN",R,A,20 seconds` | source byte 2 is not `0x1b` |
| P2 | `Call 5550100`, `Transfer "SND005.BIN",S,A,20 seconds` | `Transfer "RCV011.BIN",R,A,20 seconds` | receive row opened after `CONNECT`, not before |
| P3 | `Call 5550100`, `Transfer "SND006.BIN",S,A,20 seconds` | `Transfer "RCV012.BIN",R,A,20 seconds` | 128-byte source instead of 64 |

Everything else is held constant: same images, same dialog defaults (`ASCII`,
`Send`), same 20-second row timeout, same relay, same pointer-focus step,
`MDIAG` resident on both stations before DeskMate starts, and no control chord
after the execute chords.

## Objectives

1. **P1 — isolate `0x06`.** Send a 64-byte source whose third byte is an ordinary
   printable byte (for example `0x41`) and whose remaining bytes keep the 004
   pattern. Record whether a byte travels B→A. If none does, `0x06` is a response
   to the `0x1b` in the payload; if one does, it belongs to the receive path.
   Do not interpret a single byte as an acknowledgment without this comparison.
2. **P2 — remove the prefix.** Start the answerer's receive row after `CONNECT`
   without sending a chord. The route this campaign should try first is the
   application's own `Commands` menu opened with the oracle pointer while the
   station is `On Line`; if the menu refuses while online, record the refusal and
   do not substitute a chord. Then extract the destination and compare it as a
   whole file with the source.
3. **P3 — continuity past one block.** Send 128 bytes and record whether the
   stream is continuous, whether the transfer duration is still line rate
   (`128 × 10 / 300 = 4.27 s`), and whether any byte other than the file content
   crosses. This does not assume XMODEM; it tests whether the unframed stream has
   any length limit.
4. **Record every session's observation interval.** Emulated counter at
   `CONNECT`, emulated counter at the last observation receipt, per station, with
   the stop condition (budget expiry, carrier drop, application message, or
   unrecorded).
5. **Extract and compare every destination** from the stopped images. A payload
   at a non-zero offset is reported as a payload match, never as a file match.
6. **Keep the direction check.** Read direction from the journal's `data` record
   and confirm it against the receiving station's own modem delivery. Never infer
   direction from which station holds the sending row.

## Evidence and handoff

- Relay receipts and per-byte journals per session, with the emulated counters
  every observation receipt carries.
- Framebuffer captures at each state change, published only through the reviewed
  reference-image manifest.
- Raw guest images, captures, and journals stay outside Git; the sanitized
  activity receipt, the report, and a usage receipt are the Git deliverables.
- Terminate only this campaign's own emulators, through their own sockets, and
  record each quit receipt before reading the images.
- A command that runs a relay must fit the host tool's time limit or run under a
  background process with a log; 004 lost one session receipt to a 295-second
  command cap.

## What would count as success

- P1 gives a definite answer about `0x06` in either direction.
- P2 produces a destination whose whole content equals the source, or records
  precisely why the row cannot be opened after the carrier.
- P3 shows whether the stream is continuous at 128 bytes, with the measured
  duration.

A negative P2 is a valid result. The prefix is transport text, and a campaign that
cannot remove it should say so and keep reporting payload offsets.

## Licensing

This procedure is documentation released under the repository's
`GPL-3.0-or-later OR CC-BY-SA-4.0` terms, with the SPDX header in its sidecar.
