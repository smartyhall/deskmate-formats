# DeskMate Telecom 005: the reverse byte without `0x1b`, and a `0x1a` boundary

Campaign `telecommunications-005`, branch
`freebuff/telecom-005-native-file-transfer-characterization`, base commit
`22316785f39c67aa73363ac4ab5206d8e18b14fa` (the remote `main` at campaign
start). It executes the
[Telecommunications 005 procedure](deskmate-telecom-005-procedure.md) on the
same two-station laboratory that produced
[Telecommunications 004](deskmate-telecom-004.md).

The campaign answers P1 and P3 and records P2 as a blocked tested route rather
than a completed activation:

| Qualification | Result |
| --- | --- |
| P1 — does the reverse `0x06` persist when the source's third byte is `0x41`? | **Passed as an observation**: `0x06` still occurs, at a comparable interval after the first payload byte, one stream byte earlier. `0x1b` is not necessary for it, but the actual trigger remains unidentified |
| P2 — activate the receive row after the connection event through the native `Commands` menu | **Blocked / refused**: the tested pointer-based clicks did not open the menu bar, and no online `Commands` menu was reachable by those routes; no chord was substituted and no destination was created |
| P3 — 128-byte continuity and duration | **Measured, stream ended**: 96 bytes cross, ending at the source's first `0x1a`; the stop is consistent with text-mode EOF, but one occurrence does not establish causation; one `0x06` occurs early and does not recur |
| Whole-file equality with the source | **Not achieved** in any session; P1's destination is byte-identical only at offset 19, P3's only for the 95 bytes before its `0x1a` |
| Direction confirmation | **Passed** in every session with traffic: the journal direction agrees with the receiving station's modem delivery |

## Stations, images and transport

| Item | Station A | Station B |
| --- | --- | --- |
| Machine profile | `tandy1000rsx` | `tandy1000rsx` |
| Guest disk image | `telecom-005-a.img` | `telecom-005-b.img` |
| Image SHA-256 at setup | `09e81c9b8aaa28ff86b7fe1707ab9a49ead876c2b9d23ef73c878e178b99d9e9` | `db4daefa0e4c54d7e2e95cdf1a3db76e1abffcd9ef0e6fa1f6660f34a58789f0` |
| Automation endpoint | `127.0.0.1:8783` | `127.0.0.1:8784` |
| Native communications port | COM2 (`automation` backend) | COM2 (`automation` backend) |
| Emulator | production 86Box 7.0 automation build, unchanged | same |

Both stations are campaign-owned disposable copies of the stopped
Telecommunications 004 stations; the 004 tree was read as an immutable input.
Setup copied each image byte for byte and reset only the machine UUID, the
disk-image path and the automation port. Each image already contained
`MDIAG.COM` (424 bytes) and this campaign installed nothing into a guest.

Emulators ran visibly and were driven only through the authenticated loopback
automation socket. No host keyboard or mouse input was injected, no emulator
display was clicked, and the dialled extension `5550100` is fictional. The two
endpoints were unused at campaign start, no 86Box process was running, and each
emulator was stopped through its own socket with a quit receipt before its image
was read.

Two synthetic sources were written at the DOS prompt with `DEBUG` before
DeskMate started and confirmed with `DIR`:

| Guest path | Bytes | Content | SHA-256 |
| --- | --- | --- | --- |
| `DESKMATE/SND005.BIN` | 64 | 004's `(i * 11 + 5) mod 256` with index 2 changed from `0x1b` to `0x41` | `441942ca94433a1e5570cc80d2df7af5ddbf7b6692328070e106de1b59319992` |
| `DESKMATE/SND006.BIN` | 128 | the same generator extended to `i` in `0..127`; index 2 remains `0x1b` and index 95 is `0x1a` | `3dc23614860cc5543c5a5152ea37a590846afe6465c61e26fddd083cc7ca7f6f` |

`RCV010.BIN`, `RCV011.BIN` and `RCV012.BIN` were proven absent with `DIR` before
every session that could create them.

## Sessions

Every formal session executed one transfer row per station inside one relay
session. The single variable named by the procedure is the only intended
difference; the probes map the P2 route and are not counted as P2 success.

| Session | Station A list | Station B list | Connect | A→B / B→A | Outcome |
| --- | --- | --- | --- | --- | --- |
| P1 | `Call 5550100`, `Transfer "SND005.BIN",S,A,20 seconds` | `Transfer "RCV010.BIN",R,A,20 seconds` | 1 | 64 / 1 | destination 83 bytes, payload identical at offset 19; one `0x06` |
| P2 probe 1 | `Call 5550100`, `Transfer "SND005.BIN",S,A,20 seconds` | none | 1 | 64 / 0 | 64 A→B bytes were accepted into B's UART queue, but B remained in its Autolog editor; no terminal view and no destination |
| P2 probe 2 | same as P1 | `Wait For "", 30 seconds` | 1 | 64 / 1 | B entered its terminal but stayed `Processing`; one tested pointer click on `Commands` produced no menu |
| P2 probe 3 | same as P1 | `Wait For "", 30 seconds` | 1 | 64 / 1 | at 35 s B had returned to Autolog; tested pointer clicks produced no menu |
| P3 | `Call 5550100`, `Transfer "SND006.BIN",S,A,20 seconds` | `Transfer "RCV012.BIN",R,A,20 seconds` | 1 | 96 / 1 | destination 114 bytes: 19-byte prefix plus 95 payload bytes; stream ended at `0x1a` (consistent with text-mode EOF) |

The dial and carrier are measured, not inferred: every journal carries the Hayes
prologue, `AT X1 S10=20 DT5550100`, `RING`, `CONNECT 300` to both guests, and one
`dial` and one `connection` event.

## P1 - the reverse byte without `0x1b`

P1 replaced the source's third byte (`0x1b`) with `0x41` and left every other
byte of the 64-byte source at its 004 value. The receive row was the only row on
B, so it was open when the modem's answer text arrived.

The wire carried exactly 64 payload bytes and one reverse byte:

```
A→B 05 10 41 26 31 3c 47 52 5d 68 73 7e 89 94 9f aa
    b5 c0 cb d6 e1 ec f7 02 0d 18 23 2e 39 44 4f 5a
    65 70 7b 86 91 9c a7 b2 bd c8 d3 de e9 f4 ff 0a
    15 20 2b 36 41 4c 57 62 6d 78 83 8e 99 a4 af ba
B→A 06
```

The journal orders the reverse byte after the second payload byte and before
the third: `05`, `10`, `06`, `41`. In 004 the same byte appeared after the
third payload byte (`05`, `10`, `1b`, … `06`, `26`). Its interval after the
first payload byte is comparable: 55–214 ms here, against about 56 ms in 004.

This is the procedure's second P1 case. `0x06` persists without the `0x1b`,
which weakens the first P1 case's escape-specific explanation. It excludes
`0x1b` as a necessary trigger, not as a sufficient one, and it does not identify
the actual trigger: a response to the first payload bytes, a once-per-transfer
control, and a receive-path artifact all remain consistent with one occurrence
in one 64-byte session. The single occurrence cannot exclude per-block behavior
with a block longer than this payload, and it is not interpreted here as an
acknowledgment protocol.

The destination is `RCV010.BIN`, 83 bytes,
`7aee8bde775d9c2d1bc9ca3bf42daba9356cdace6a27bfc3f7f8ab9507f56cbe`. Its
first 19 bytes are `RING\r\nCONNECT 300\r\n` and the 64-byte payload begins at
offset 19, byte-identical to `SND005.BIN`. The file as a whole is **not** equal
to the source; the result is a payload match at a measured offset, not a
whole-file match.

## P2 - the receive row after the connection event

The prescribed route was attempted and did not reach a receive row. Four
distinct observations bound the refusal:

1. **The tested pointer click did not open the menu bar.** A qualified pointer
   click at the `Commands` label of the Autolog menu bar moved the guest pointer
   to the requested pixel and delivered a press and release, but produced no
   menu (framebuffer unchanged). Repeating with the button held down also
   produced no menu. The same pointer facility had just opened the `Transfer
   File` dialog's filename field and changed its direction radio, so the pointer
   transport worked; the menu bar did not respond to these tested clicks. The
   result is limited to the tested pointer routes and application states.
2. **With no row, B never leaves the Autolog editor.** In probe 1 B accepted the
   carrier but stayed in the grid, so there was no online terminal and no
   bottom-bar `Commands` label to click. The relay receipt records 64 A→B
   payload bytes accepted into station B's UART input queue, but no view owned
   them and no destination appeared.
3. **With a `Wait` row, B is online but `Processing`.** In probe 2 B reached the
   terminal with `RING` and `CONNECT 300`; its status line read `Processing ...`.
   A tested pointer click on the bottom-left `Commands` label produced no menu.
4. **After the row completes, the terminal is gone.** In probe 3, 35 s after the
   journal's connection event, B had returned to the Autolog editor; the
   bottom-bar `Commands` label no longer existed, and a tested pointer click
   there produced no menu.

No chord was substituted at any point. Every instruction after the two execute
chords in the probes was either a framebuffer read or the single tested pointer
click described above.

P2 therefore records a blocked tested route, not a completed activation: the
receive row could not be started after the connection event through the tested
pointer routes to the application's `Commands` menu, and no destination was
created. Whether a destination opened strictly after the modem text and before
the first payload byte would equal the source as a whole file remains untested.
What the journals do show is the prefix's origin: the 19 bytes are the virtual
modem's `RING`/`CONNECT 300` call-establishment text, queued to station B before
the first payload byte. The `CONNECT 300` line is emitted at carrier
establishment; the intervals in this report are measured from the journal's
connection event, not from the guest's receipt or display of that line. Any row
already open when the text is queued writes it. A negative P2 is a valid result
under the procedure.

## P3 - 128 bytes, continuity and the `0x1a` boundary

P3 sent the 128-byte `SND006.BIN`. The receiver's single row was open before the
call, so the destination again begins with the 19-byte modem text.

Only 96 A→B bytes crossed. The 96th is `0x1a`, which is the first occurrence of
that value in the source (index 95). The sender stopped there; it did not
continue to the remaining 32 bytes. The receiver wrote 95 payload bytes, so its
destination is `RCV012.BIN`, 114 bytes,
`221c78691aefc3ff00bb4a0cfafb82812b51576a8fa58421bc36b5e0c7b55c5a`:
19 bytes of modem text followed by source bytes 0–94. The `0x1a` was delivered
on the wire but was not written into the destination file. The written payload
matches the source byte for byte up to that boundary; the file as a whole is not
equal to the 128-byte source.

The observed behavior is consistent with a text-mode end-of-file boundary at
`0x1a`. It is consistent with the dialog's `ASCII` default, but the unresolved
row field `A` is still not shown to select the mode, so the mode label is not
used as the explanation. A single occurrence does not establish causation, and
another coincident boundary — for example a buffer or row-state limit at that
point — is not excluded. The stop coincided with a byte value rather than with
64, 96, or 128 bytes, which argues against a simple fixed-length limit but does
not exclude a length-related boundary that happens to coincide.

The first payload byte was observed 2.461 s after the journal's connection
event and the last wire byte arrived at 6.408 s, a wire interval of 3.947 s for
96 bytes. That is 24.3 bytes/s against the 30 bytes/s of 8N1 at 300 baud; the
procedure's expected 4.27 s for 128 bytes was not reached because the stream
ended at the `0x1a`.

One `0x06` crossed B→A, bracketed at 2.520–2.576 s after the connection event,
59–115 ms after the first payload byte. It did not recur anywhere in the 96
bytes. A single early occurrence in 96 bytes neither establishes a block
pattern nor excludes one with a longer block.

## Timing receipts

| Session | Emulated at connection event A / B (ms) | Observation elapsed A / B (ms) | First A→B byte after event | Last A→B byte after event | `0x06` bracket after event |
| --- | --- | --- | --- | --- | --- |
| P1 | 187,838 / 185,646 | 126,465 / 126,363 | 2.148 s (`0x05`) | 4.523 s (`0xba`) | 2.203–2.362 s |
| P3 | 163,726 / 157,949 | 115,106 / 114,967 | 2.461 s (`0x05`) | 6.408 s (`0x1a`, wire byte 96) | 2.520–2.576 s |

The journal's `connection` event records carrier establishment. `RING` and
`CONNECT 300` are modem text queued to the guests at call establishment; a row
already open then writes that text. The table's intervals are measured from the
connection event, not from the guest's receipt or display of the `CONNECT` line.
The two guests are independently clocked, so every interval is per station and
the counters are not compared across stations. Data records carry no host clock;
each byte is bracketed by the observation receipts either side of it, and the
bracket is reported rather than replaced with host elapsed time. The stop
condition for every session was the relay's own `--seconds` budget expiring with
the application still running; P3's stream had already ended at `0x1a` long
before that budget. No timeout message or dialog was observed.

## Direction confirmation

Every payload byte is logged `a_to_b` and confirmed by station B's own modem
delivery. The reverse byte is logged `b_to_a` and delivered into station A. In
probe 1, where B had no row, the 64 A→B bytes were still delivered into B but
elicited no reverse byte; that observation is recorded, not explained. Direction
is never inferred from which station holds the sending row.

## What this changes in the 004 picture

- The single `0x06` does not require `0x1b`. Its trigger remains unknown; the
  reverse channel is reproducible and occurs early in the stream.
- The 19-byte prefix is attributed to the modem's call-establishment text,
  queued before the first payload byte; it is written only because the receive
  row is already open when that text arrives. The `CONNECT 300` line itself is
  emitted at carrier establishment.
- The unframed stream ended at a byte value in this session: the stop coincided
  with `0x1a`, consistent with text-mode EOF. A single occurrence does not prove
  causation or exclude a coincident boundary, but any later length or block
  experiment must account for it.
- The tested pointer-based routes to the native `Commands` menu did not provide
  a post-connection activation surface in this edition: the tested clicks did
  not open the menu bar, and the only online terminal state observed was
  `Processing`, which also did not respond to the click.

## Deviations from the procedure, recorded

1. **P2 was reached through probes, not one formal session.** The procedure's
   single-variable P2 design presumes an online station from which the menu can
   be opened. The application did not provide that state, so the campaign ran
   three short probes to establish the refusal and the state transitions. They
   are reported above and in the private journals; none is counted as P2
   success.
2. **A `Wait` row was used only to put station B into its terminal view.** It is
   not part of the prescribed P2 list. It did not produce a receive row and did
   not create a destination.
3. **No source or destination name was reused across sessions.** `RCV010.BIN`
   belongs to P1, `RCV011.BIN` was reserved for the unattained P2, and
   `RCV012.BIN` belongs to P3. `RCV011.BIN` was never created.
4. **The P2 menu click was also attempted with the button held.** This was a
   diagnostic of the pointer's menu-bar behavior, not a second activation
   method.
5. **No XMODEM row was created and no chord was sent after the execute
   chords.** The `A` field and XMODEM remain unresolved.

## Limitations

1. **P2 is negative, not positive.** The destination cannot be shown to equal
   the source without the prefix by the tested pointer route. The campaign
   records why that route was unavailable and does not claim the application
   cannot receive without a prefix by some other native sequence.
2. **The reverse byte's trigger is unresolved.** P1 excludes `0x1b` as a
   necessary trigger, not as a sufficient one; it does not identify what does
   trigger `0x06`.
3. **The `0x1a` boundary is observed in one 128-byte session.** It is consistent
   with a text-mode EOF and with the dialog's `ASCII` default, but a single
   occurrence cannot establish causation or exclude another coincident boundary,
   and the mode label is not proven by this campaign.
4. **No timeout was signalled, and none is claimed to have fired.** The
   configured `20 seconds` was not observed to bound anything.
5. **The `Wait` string still does not persist.** Every Wait row created by the
   native dialog reads `Wait For "", 30 seconds`; the string comparison remains
   unexercised.
6. **The guests are independently clocked**, so byte instants are per station
   and data bytes are bracketed, not stamped.
7. **The P2 probes' reverse-channel brackets are wide** where a held pointer
   click blocked the relay's observation loop; P1 and P3 were measured without
   that interference.

## Evidence and licensing

Raw guest images, framebuffer captures, relay journals, the campaign driver
scripts and the private campaign registry stay outside Git under
`private-evidence/telecom-005-20261201`. The Git deliverables are this report,
the [sanitized activity receipt](../evidence/telecom-005-activity.json), the
[completion](../evidence/agent-usage/freebuff-telecommunications-005-completion.json)
and [startup](../evidence/agent-usage/freebuff-telecommunications-005-startup.json)
usage receipts, four binary fixtures under
`tests/fixtures/application-generated/telecom-005/`, and the reviewed
documentary exemplars listed in
[the reference-image manifest](../../website/reference-images.json).

This report is documentation released under the repository's
`GPL-3.0-or-later OR CC-BY-SA-4.0` terms, with the SPDX header in its sidecar.
The exemplars are native guest framebuffers published under the operator's
2026-11-21 documentary-image authorization; the underlying DeskMate interface
remains Tandy Corporation's, and the project's licences cover only what the
project itself authored.
