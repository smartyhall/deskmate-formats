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

1. **P1 — test whether `0x06` depends on the `0x1b` byte.** Send a 64-byte
   source whose third byte is an ordinary printable byte (for example `0x41`)
   and whose remaining bytes keep the 004 pattern. Record every byte that
   travels B→A, with its emulated bracket relative to `CONNECT` and to the
   sender's bytes. The interpretation is asymmetric:

   - If no reverse byte occurs, that is consistent with a response to the
     `0x1b`, and supports an escape-dependent trigger, but does not prove it:
     one session on one payload cannot separate an escape dependency from any
     other difference between the sessions.
   - If `0x06` still occurs at a comparable position and within a comparable
     interval, the `0x1b` is not necessary for it, which argues against an
     escape-specific trigger.
   - A different reverse byte value, a different count, or a materially
     different timing is neither of the above: record it exactly and leave the
     explanation unresolved.

   Do not interpret any single reverse byte as an acknowledgment in any
   outcome, and do not treat one occurrence as excluding per-block
   acknowledgment behavior: this payload is only 64 bytes, so a per-block
   pattern with a longer block would not yet appear.
2. **P2 — remove the prefix.** Start the answerer's receive row after `CONNECT`
   without sending a chord. The route this campaign should try first is the
   application's own `Commands` menu opened with the oracle pointer while the
   station is `On Line`; if the menu refuses while online, record the refusal and
   do not substitute a chord. Record the emulated instant at which the receive
   row opens, relative to `CONNECT` and to the first payload byte, and state
   whether the row was open before that byte. If the row opens after the first
   payload byte, leading bytes can reach the terminal view instead of the
   destination; a destination that begins inside the payload is a lost-prefix
   result, not prefix removal. Count P2 as successful prefix removal only when the
   destination begins with the payload's first byte at offset 0 and continues
   without a gap; then extract and compare the whole file with the source.
   Report activation and buffering separately: a timely activation is shown by
   the recorded open instant, while buffering would require evidence that bytes
   delivered before the row opened still reached the destination. A row opened
   before the first payload byte does not test buffering; a row opened during the
   payload can, but a lost prefix in that case is not prefix removal.
3. **P3 — continuity past one block.** Send 128 bytes and record whether the
   stream is continuous, whether the transfer duration is still line rate
   (`128 × 10 / 300 = 4.27 s`), and every byte that crosses outside the file
   content, including any repeat of `0x06`. This does not assume XMODEM; it tests
   whether the unframed stream has any length limit and whether the reverse byte
   recurs within one transfer.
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

- P1 records whether any reverse byte occurs and, if so, whether `0x06` itself
  persists at a comparable position and interval, with every reverse byte and
  its timing. Absence is reported as support for, not proof of, an
  escape-dependent response; persistence is reported as arguing against an
  escape-specific trigger; a changed byte value, count, or timing is recorded as
  unresolved.
- P2 records when the receive row opened relative to `CONNECT` and the first
  payload byte, and reports activation and buffering as separate results:
  timely activation is demonstrated by that instant, while buffering is not
  demonstrated by a whole-file match when the row was already open before the
  first payload byte. It produces a destination that begins with the payload at
  offset 0 and equals the source as a whole file, or records precisely why the
  row cannot be opened after the carrier and whether leading bytes were lost.
- P3 shows whether the stream is continuous at 128 bytes, with the measured
  duration and any recurrence of the reverse byte.

A negative P2 is a valid result. The prefix is transport text, and a campaign that
cannot remove it should say so and keep reporting payload offsets.

## Licensing

This procedure is documentation released under the repository's
`GPL-3.0-or-later OR CC-BY-SA-4.0` terms, with the SPDX header in its sidecar.
