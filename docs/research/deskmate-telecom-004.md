# DeskMate Telecom 004: transfer-row execution and the first native exchange

Campaign `telecommunications-004`, branch `freebuff/telecommunications-004`, base
commit `3dded51` (the remote `main` at campaign start). It executes the
[Telecommunications 004 procedure](deskmate-telecom-004-procedure.md) written
after [Telecommunications 003](deskmate-telecom-003.md), on the same two-station
laboratory, and it answers the question 003 left open: whether the sending
application's transfer row executes.

It does. When the send row is reached, the application streams the file's bytes
onto the wire and the receiving row writes them to its destination. The campaign
also found where 003's silence came from: the send row was on the answering
station, behind a `Wait` row, and no transfer row behind that row was observed
to run.

| Qualification | Result |
| --- | --- |
| Connection gate — both terminals reach an application session after one `dial` and one `connection` | **Passed**, reproduced in S1 |
| Sender-row execution — does the sending application reach and run its transfer row? | **Passed** in S4 and S5: the send row transmitted exactly the 64-byte source |
| Receiver-row execution — does the receiving application open and write its destination? | **Passed** in S2, S3, and S5: 0-byte destinations in S2 and S3, the full payload in S5 |
| First genuine protocol exchange | **Captured** in S4 and S5: 64 bytes A→B and one byte B→A, with no instruction after the execute chords |
| Byte-verified transfer | **Qualified pass**: `RCV009.BIN` is the 19-byte modem result text followed by the exact 64-byte source at offset 19 |

## Stations, images and transport

| Item | Station A | Station B |
| --- | --- | --- |
| Machine profile | `tandy1000rsx` | `tandy1000rsx` |
| Guest disk image | `telecom-004-a.img` | `telecom-004-b.img` |
| Image SHA-256 at setup | `1ed04aed1127144a7642beea3110e1493315ddbaa18a03348755556c4bf70df7` | `67bbbb04ef39d95d6031147062184517c484d70fad2a19b8892114e004e07a2b` |
| Automation endpoint | `127.0.0.1:8781` | `127.0.0.1:8782` |
| Native communications port | COM2 (`automation` backend) | COM2 (`automation` backend) |
| Emulator | production 86Box 7.0 automation build, unchanged | same |

Both stations are disposable copies of the stopped Telecommunications 003
stations, which derive from the 002 and 001 stations. Setup copied each image
byte for byte and reset only the machine UUID and the disk-image path, so the
setup hashes above are identical to the 003 sources. The 003 tree was read as an
immutable input. Each image already contained `MDIAG.COM` (424 bytes,
`b79d1f13…`), and this campaign installed nothing into a guest.

Emulators ran visibly and were driven exclusively through the authenticated
loopback automation socket. No host keyboard or mouse input was injected, no
emulator display was clicked, and no public telephone number or online service
was contacted; the dialled extension `5550100` is fictional. The two endpoints
were unused at campaign start and no 86Box process was running.

One source file served every send attempt: `C:\DESKMATE\SND004.BIN`, 64 bytes,
`(i * 11 + 5) mod 256` for `i` in `0..63`, SHA-256
`35adfd924e4644ec7a1075af2a9f152434b51d3fe2b0d92ce9da41d3e9541db6`. It was
written at the DOS prompt with `DEBUG` during each boot, confirmed by `DIR` at
64 bytes before DeskMate started, and re-read from the stopped images.

## Sessions

Every session executed one transfer row per station inside one relay session,
after a connection that was reproduced and captured in S1. The transfer rows sit
in each station's Autolog list, and only one list per station is executed per
session.

| Session | Station A list | Station B list | Connect | Bytes A→B / B→A | Outcome |
| --- | --- | --- | --- | --- | --- |
| S1 attempt 1 | `Call 5550100` | `Wait For "", 30 seconds` | 1 | 24 / 0 | typed during `Processing`; 24 of 26 characters reached the wire, B's input was lost |
| S1 | `Call 5550100` | `Wait For "", 30 seconds` | 1 | 10 / 10 | passed; both terminals show the peer's marker |
| S2 | `Call 5550100`, `Transfer "RCV006.BIN",R,A,20 seconds` | `Wait For "", 30 seconds`, `Transfer "NOSUCH4.BIN",S,A,20 seconds` | 1 | 0 / 0 | A created `RCV006.BIN` empty; B created nothing |
| S3 | `Call 5550100`, `Transfer "RCV007.BIN",R,A,20 seconds` | `Wait For "", 30 seconds`, `Transfer "SND004.BIN",S,A,20 seconds` | 1 | 0 / 0 | A created `RCV007.BIN` empty; no exchange |
| S4 | `Call 5550100`, `Transfer "SND004.BIN",S,A,20 seconds` | `Wait For "", 30 seconds`, `Transfer "RCV008.BIN",R,A,20 seconds` | 1 | 64 / 1 | send row transmitted the source; B produced no destination |
| S5 | `Call 5550100`, `Transfer "SND004.BIN",S,A,20 seconds` | `Transfer "RCV009.BIN",R,A,20 seconds` | 1 | 64 / 1 | send row transmitted; receive row wrote 83 bytes, the payload byte-identical at offset 19 |

The dial and the carrier are measured, not inferred: every session's journal
carries the Hayes prologue, `AT X1 S10=20 DT5550100`, `RING`, `CONNECT 300` to
both guests, and one `dial` and one `connection` event.

## What the campaign established

1. **The connection gate reproduces.** S1 carried exactly ten bytes in each
   direction, and each terminal's framebuffer names the other station's marker:
   `FROM A 004` appears on B and `FROM B 004` on A, both with **On Line**.
2. **Typed input is gated by the executing row.** In S1 attempt 1 the markers
   were typed three seconds after `CONNECT`, while the answerer's `Wait` row was
   still running: B's terminal showed `Processing ...` and B originated no byte,
   while A's 26-character marker reached the wire as 24 bytes. In S1, with the
   markers typed after the row completed, both arrived intact. The observation is
   consistent with a small application input queue while a row is executing; the
   queue's exact size was not measured.
3. **The caller's second row executes.** S2 and S3 created `RCV006.BIN` and
   `RCV007.BIN` as 0-byte files in the same session as the dial. The creation
   instant was not recorded, but the files exist, so the list continues past the
   `Call` row that completes the dial.
4. **No transfer row behind the answerer's `Wait` was observed to execute.**
   In S2, S3, and S4, station B's list was `Wait …, Transfer …`, and B created
   no destination file in any of them. S2 and S3 put no byte on the wire in
   either direction; S4 carried one application-originated `0x06` from B, whose
   role is unresolved (see below), but still created no destination. That is an
   observed absence of sending activity from those rows, not proof that the
   interpreter terminated at `Wait`.
5. **The send row executes and transmits when it is reached.** In S4 and S5 the
   send row sat on the caller, whose second row is proven to run. Each session
   put exactly 64 bytes on the wire, the whole source file, beginning about
   2.17 s after `CONNECT` and ending about 4.47 s after it.
6. **The transfer is raw and unframed.** The 64 bytes are the file content in
   order; the first two are `0x05` and `0x10`, which are payload and not
   `ENQ`/`DLE`. No `SOH`, `STX`, block number, checksum, `EOT`, or padding was
   transmitted. The elapsed time is 2.29 s of emulated time, which is 64 bytes at
   300 baud with no protocol gaps.
7. **The receiver writes what its row reads.** In S5 the receive row was the
   only row on B, so it was already open when the modem's answer text arrived:
   the destination begins with the modem's own `RING\r\nCONNECT 300\r\n`
   (19 bytes, delivered before `CONNECT`), followed by the 64-byte payload.
   The payload is byte-identical to the source at offset 19, and the file is 83
   bytes.
8. **Which view owns the port decides what happens to the bytes.** In S4 B's
   receive row produced no destination, so the same 64 bytes arrived at a
   terminal view: the application left Telecom for the desktop, and A reported
   `NO CARRIER` about fifty-five seconds into the session. In S5 the receive row
   owned the port, the bytes were written to the file, and B stayed `On Line`;
   its terminal also displayed the stream as characters, so the same bytes
   reached both the destination file and the application's display.

## The first exchange, byte by byte

S4 and S5 each carried the following, with no control instruction of any kind
after the two execute chords:

```
A→B 05 10 1b 26 31 3c 47 52 5d 68 73 7e 89 94 9f aa
    b5 c0 cb d6 e1 ec f7 02 0d 18 23 2e 39 44 4f 5a
    65 70 7b 86 91 9c a7 b2 bd c8 d3 de e9 f4 ff 0a
    15 20 2b 36 41 4c 57 62 6d 78 83 8e 99 a4 af ba
B→A 06
```

That is exactly 64 bytes in one direction and one byte in the other, and it
reproduced across two independent sessions.

- **Direction is read from the journal and confirmed by delivery.** Each `data`
  record names its direction, and the receiving station's own modem delivery
  names where the byte landed. The 64 bytes are logged `a_to_b` and delivered
  into station B; `0x06` is logged `b_to_a` and delivered into station A.
- **`0x06` is application-originated, not a chord.** No control chord was sent
  in S4 or S5. In both sessions `0x06` appears between the sender's third byte
  (`0x1b`) and its fourth (`0x26`), 2.229 to 2.286 s after `CONNECT`, within
  about 55 ms of the `0x1b`. Both its mechanism and its protocol role are
  unresolved: it could be a response to an escape character, an acknowledgment
  of a received control byte, a once-per-transfer control, or an artifact of the
  receive path. It occurs once in a 64-byte transfer, which neither establishes
  a per-block pattern nor excludes one: a block can be longer than this payload.
  A single occurrence therefore also cannot exclude a once-per-transfer control
  role.
- **Payload bytes that look like control codes are data.** `0x05`, `0x1b`,
  `0x02`, `0x0d`, and `0x0a` all occur inside the file. In S4, where a terminal
  view consumed the stream, they acted on the interface; in S5, where the receive
  row consumed it, they were written verbatim. Neither case shows those payload
  bytes to be protocol; the separate `0x06` is discussed above and its role is
  unresolved.
- **This is not the 003 chord byte.** 003's `0x05` and `0x14` were the ASCII
  codes of the `Ctrl+E` and `Ctrl+T` chords that a terminal view forwarded as
  data. No such chord explains the S4/S5 sequence: the first `0x05` is followed
  by `0x10`, `0x1b`, and the rest of the file at line rate.

## The transfer, measured

| Session | Emulated at `CONNECT` A / B (ms) | Emulated elapsed A / B (ms) | First byte after `CONNECT` | Last byte after `CONNECT` | Bytes A→B / B→A | Stop condition |
| --- | --- | --- | --- | --- | --- | --- |
| S1 attempt 1 | 655,072 / 588,593 | 124,507 / 124,350 | 3.416 s (`0x53`) | 4.497 s (`0x30`) | 24 / 0 | relay budget (100 s) |
| S1 | 1,022,599 / 956,086 | 73,570 / 73,244 | 39.071 s (`0x46`) | 43.844–43.899 s (`0x34`) | 10 / 10 | relay budget (100 s) |
| S2 | 1,358,601 / 1,292,546 | 79,439 / 79,441 | — | — | 0 / 0 | harness terminated (shell cap); no session receipt |
| S3 | 216,819 / 147,020 | 128,973 / 128,974 | — | — | 0 / 0 | relay budget (150 s) |
| S4 | 229,855 / 148,072 | 126,954 / 127,159 | 2.176 s (`0x05`) | 4.463 s (`0xba`) | 64 / 1 | relay budget (150 s); carrier had dropped at ~55 s |
| S5 | 224,090 / 141,943 | 126,941 / 126,805 | 2.173 s (`0x05`) | 4.481 s (`0xba`) | 64 / 1 | relay budget (150 s) |

Reading the table:

- **The two guests are independently clocked.** Within a session the two
  emulated counters differ by 66 to 82 s because the machines booted at
  different times; the counters are not comparable across stations, and the
  per-session elapsed figures are. Every interpolation bracket is 0 ms because
  the `connection` receipt and an observation receipt are written in the same
  tick.
- **Byte instants are interpolated between observation receipts.** Data records
  carry no host clock, so each byte is bracketed by the observation receipts
  either side of it in the event stream, and the bracket is reported rather than
  replaced with host elapsed time. The transfer brackets are under 55 ms wide.
- **The transfer takes line time.** 2.29 s of emulated time for 64 bytes is
  2.13 s of pure 300-baud transmission; the extra fraction is the row start and
  the final byte's delivery.
- **Stop conditions belong to the harness.** S1, S3, S4, and S5 ended when the
  relay's own `--seconds` budget expired with the application still running. S2
  was terminated by the shell's 295 s command cap while its relay was still
  sampling, so its journal is preserved and it has no session receipt. In S4 the
  carrier had already dropped on A because B's application had left Telecom.

## What became of 003's three explanations

003 listed three explanations for a silent sender. This campaign tests them
directly.

| 003 explanation | Status after 004 | Evidence |
| --- | --- | --- |
| The sending row never executed, because the list that dials may not continue past the row that completes the call | **Excluded as a general rule; refined by role.** The caller's second row executes. No transfer row behind the answerer's `Wait` was observed to execute | S2/S3 created destinations from the caller's row 2; S2–S4's answerer created no destination |
| The sending row executed and both endpoints wait for the other to speak first | **Not supported.** When the send row is reached, bytes flow immediately, with no handshake | S4/S5: first byte 2.17 s after `CONNECT` |
| The sending row executed and the transfer stopped on a condition 003 never observed | **Not supported for the dialled-default path.** The 64 bytes complete in 2.29 s | S4/S5 timing and byte-complete payload |

The residual question is different from any of the three: why no transfer row
behind the answering station's completed `Wait` row was observed to run, and
what the single `0x06` is. Neither is inferred here from an absence of traffic.

## Answers to the questions 003 left open

- **Does the dialling list continue past the row that completes the call?** It
  depends on the station. On the caller it does: S2 and S3 created empty
  destinations from row 2 in the same session as the dial, though the creation
  instants were not recorded. On the answerer, no transfer row behind `Wait`
  produced a destination in S2, S3, or S4, and S2/S3 recorded no sending
  activity. The caller half is established; the answerer half is an observed
  absence of execution, not a demonstrated interpreter stop.
- **Does a transfer row execute when it is the only row in the list?** Yes. S5's
  answerer had one `Transfer` row and no `Call` or `Wait` row; it opened
  `RCV009.BIN` and wrote 83 bytes.
- **What does the row's `20 seconds` govern?** Still unresolved. No timeout
  message, dialog, or progress indicator appeared in any session, but every
  completed transfer finished in 2.3 s and no attempt sat in a waiting receive
  path with a proven running row. The absence of a message is recorded as what it
  is: no timeout was signalled.
- **Which view does a station enter after `Ctrl+T`?** Not exercised. No chord was
  sent in S4 or S5, deliberately, so the byte record contains no forwarded
  control character and the question stays open.
- **Does `A` select ASCII, or is it a default the dialog writes?** Still
  unresolved. Every row was created with the dialog default, and every row
  carries `A`. The observed transport is unwrapped and unframed, which is
  consistent with an ASCII mode, but the field is not shown to select it.

## Deviations from the procedure, recorded

1. **The procedure's S2 assumes a connection that outlives a session.** It lists
   S1 as the connection and S2 as two transfer rows on stations that are
   "already `On Line`". The transport cannot do that: the relay owns both serial
   sockets for a session, and carrier is driven by the virtual modem, so a
   connection does not survive the relay's exit. The campaign therefore executed
   one transfer row per station inside a single relay session per attempt, and
   states this rather than pretending the sessions were separate.
2. **The procedure numbers S3 and S4 in its timing objective but defines only S1
   and S2.** The campaign numbers its own sessions S1–S5 and maps them in the
   table above.
3. **Two role-swap sessions were added (S4 and S5).** They vary the station that
   holds the send row, which is the single variable that separates "the row never
   ran" from "the row ran and waited". Without them the procedure's stated design
   cannot answer its primary question, because 003 had already shown that no
   transfer row behind the answerer's `Wait` was observed to run.
4. **S1 attempt 1 is retained.** It typed before the row completed and is the
   evidence for the keyboard-queue finding; it is not a failed connection.
5. **No `Xmodem` row was created,** so the `A` field remains unresolved and no
   second protocol was compared.

## Limitations

1. **The transferred file carries a 19-byte prefix.** `RCV009.BIN` is the modem
   result text `RING\r\nCONNECT 300\r\n` followed by the exact payload. The
   payload is byte-identical at offset 19; the file as a whole is not identical
   to the source.
2. **`0x06` is unexplained.** It is measured, reproducible, and application
   originated, but its trigger, its meaning, and whether it carries any protocol
   role are not established.
3. **No timeout was signalled, and none is claimed to have fired.** The
   configured `20 seconds` was never observed to bound anything.
4. **The `A` field is still unresolved**, and no XMODEM transfer was attempted.
5. **The `Wait` string still does not persist**, so the string comparison remains
   unexercised.
6. **The answerer's missing execution is observed, not explained.** Whether the
   interpreter stops at a completed `Wait` row, or the transfer surface refuses
   to start after the terminal view appears, is not distinguished; the campaign
   does not claim that interpreter termination was proven.
7. **The guests are independently clocked**, so all intervals are reported per
   station; data bytes carry no host timestamp and are bracketed, not stamped.
8. **S2 has no session receipt** because the harness was terminated by the
   command cap; its measurement rests on the per-byte journal.

## Next work this enables

The next experiment is specified as
[Telecommunications 005: the receive-row window](deskmate-telecom-005-procedure.md).
It targets the two things this campaign could not settle: the 19-byte prefix that
sits in front of the payload, and the single `0x06`. Both can be isolated by
changing only the source and the moment the receive row opens.

- Probe `0x06` by sending a source whose third byte is not `0x1b`. If `0x06`
  disappears, that supports, but does not prove, an escape-dependent response.
  If it persists at a comparable position, the `0x1b` is not necessary for it,
  which argues against an escape-specific trigger. A different reverse byte
  value, count, or timing is neither result and remains unresolved.
- Probe the prefix by opening the receive row after the modem's result text has
  been delivered, or by configuring the virtual modem to answer without verbose
  text, and then compare the destination with the source as a whole file. Record
  the emulated instant the row opens relative to `CONNECT` and the first payload
  byte: a timely activation is what the session tests, and it does not by itself
  demonstrate that the application buffers bytes delivered before the row opens.
- Only after those two are settled should framing, `ACK`/`NAK`, `EOT`, and the
  `A`/XMODEM question be read from a captured block.

## Evidence and licensing

Raw guest images, framebuffer captures, relay journals, and the campaign driver
scripts stay outside Git under the campaign's private evidence directory. The
Git deliverables are this report, the
[sanitized activity receipt](../evidence/telecom-004-activity.json), the
[usage receipt](../evidence/agent-usage/freebuff-telecommunications-004-completion.json),
and the reviewed documentary exemplars listed in
[the reference-image manifest](../../website/reference-images.json).

This report is documentation released under the repository's
`GPL-3.0-or-later OR CC-BY-SA-4.0` terms, with the SPDX header in its sidecar.
The exemplars are native guest framebuffers published under the operator's
2026-11-21 documentary-image authorization; the underlying DeskMate interface
remains Tandy Corporation's, and the project's licences cover only what the
project itself authored.
