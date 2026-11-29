# DeskMate Telecom 001: paired virtual modems and native terminal qualification

Campaign `telecommunications-001`, branch `freebuff/telecommunications-001`, base
commit `731978a85c3979e437a36611971cfd62f84eb00f`. This report separates what two
emulated stations actually did from what only the binaries or the menus suggest.
Everything ran on one laboratory host with synthetic station identities and a
fictional extension; no public telephone number, online service or third-party
server was contacted.

The follow-on campaign is recorded in the
[Telecom 002 report](deskmate-telecom-002.md): it demonstrates bidirectional
native terminal display and records its native file transfer as not completed.

## What was established

Two disposable Tandy 1000 RSX guests, each with its own machine directory,
writable disk image, NVRAM, automation token and loopback automation endpoint,
ran the nine-disk DeskMate 3.05 installation under MS-DOS 5.00
([release atlas](release-installation-atlas-001.md)). The production 86Box 7.0
build was used unchanged.

The campaign's native observations are preserved as recorded. A later,
portable-only pass hardened the reusable transport and the FAT verifier; it did
not run a new native session, and its results are reported separately below.

The campaign proved, in the guests themselves:

1. DeskMate's Setup accessory is reachable from the **F10 accessory menu**, and
   its **Communications** page is what DeskMate Telecom requires before it will
   open a port. Without it, Telecom refuses to start and says so in its own
   dialog ("Run the Communications option from the Setup accessory…").
2. A station configured for COM2, connection type **Modem**, modem name
   **HAYES**, interrupt **IRQ3** and the default 60-second dial timeout starts
   Telecom with no error.
3. On startup Telecom sends a Hayes disconnect prologue, and it dials only
   through its **Autolog** command list, not through anything that looks like a
   dialing directory. Its exact bytes are recorded below.
4. A host-side virtual modem pair answers that prologue, accepts the dial,
   rings the far station, answers it, and hands `CONNECT 300` to both
   applications, after which Telecom reports **On Line** and transmits typed
   characters.
5. Telecom's command surface at this edition includes **XMODEM FILE TRANSFER**
   and **Straight ASCII transfer** in `Transfer file…`, but no transfer was
   completed, so no protocol claim is made here.

## Stations, transport and endpoints

| Item | Station A | Station B |
| --- | --- | --- |
| Machine profile | `tandy1000rsx` | `tandy1000rsx` |
| Guest disk image | `telecom-a.img` | `telecom-b.img` |
| Automation endpoint | `127.0.0.1:8761` | `127.0.0.1:8762` |
| Native communications port | COM2 | COM2 |
| Emulator serial backend | `automation` | `automation` |
| Guest DeskMate release | 3.05 (nine-disk install) | 3.05 (nine-disk install) |
| Fictional extension | 5550100 | 5550100 |

Both machine configuration files carry, in `[Ports (COM & LPT)]`,
`serial1_enabled = 0`, `serial2_enabled = 1` and `serial2_device = automation`.
An earlier attempt placed the automation backend on COM1 and failed at the
guest level, because DeskMate's Setup had already claimed COM1 as its serial
mouse port; the emulator reported `COM1 has no automation backend` once the
backend moved away, which is the intended, explicit failure.

The two emulators were never connected to each other by the emulator. The
`automation` character device exposes one guest COM port to host code as a byte
stream with absolute positions and the guest-visible modem status lines, and the
campaign's host programs — not 86Box — joined the two stations.

## 86Box communications facilities, as inspected

In the tested 86Box 7.0 build, the serial character devices are
`serial_passthrough`, `pipe`, `file`, `stdio`, `loopback`, `fujinet` and
`automation`. Its Hayes modem entry (`net_modem`) is implemented as SLIP/PPP over
TCP: it is not a raw Hayes data pass-through, so in this build and the
`tandy1000rsx` configuration used here it cannot carry a native terminal session
between two guests. That finding is scoped to the inspected implementation and
configuration, not to every 86Box build or to the device's future revisions, and
it is why Layer B is a campaign-owned host facility rather than an emulator
feature.

In the same build and configuration, the `automation` device provides what a
terminal experiment needs: byte-exact guest transmit positions, injected receive
bytes paced by the guest's own baud rate, and settable CTS, DSR, DCD and RI. It
also serves exactly one client at a time; an attempt to read a station from a
second process while a relay held the connection timed out. Its read receipt
carries a loss counter and its write receipt carries a queue count, and both are
now accounted for by the relay rather than ignored (see
[Serial delivery accounting](#serial-delivery-accounting)).

## Application inventory on the preserved media

Read directly from the station image with the campaign's FAT reader:

| File | Bytes | SHA-256 (abbreviated) | Notes |
| --- | --- | --- | --- |
| `DESKMATE/TELECOM.PDM` | 35,661 | `492015d6d2bc51de…` | native Telecom; differs from the 35,695-byte edition |
| `DESKMATE/TELECOM.HLP` | 27,648 | `d78ef6d6863cf218…` | Telecom help |
| `DESKMATE/PC_LINK.PDM` | 72,087 | `3334347668812343…` | DeskMate PC-Link client, not a terminal |
| `DESKMATE/DB05.PCL` | 2,076 | — | PC-Link resource: menus, prompts, service text |
| `DESKMATE/DB09.PCL` | 11,754 | — | PC-Link registration walkthrough text |
| `DESKMATE/PC_DEMO.PDM` | — | — | **absent** from this installation |

`PC_LINK.PDM` and its resources describe software version 22.08 with a
"Copyright 1988-1990 Quantum Computer Services, Inc." notice. That is a
different program from Telecom: it presents sign-on and registration flows
rather than a terminal, and the campaign did not run it.

## Native configuration and what it persisted

The Setup accessory wrote exactly one file during this work. Comparing the two
station images byte for byte, `DESKMATE/DMCSR.CFG` (108 bytes) is the only
changed file, and only inside its `csr_config` record:

```
offset 0x27..0x28  pointing device record  28 01   (serial mouse, COM1)
offset 0x2a..0x2b  communications record   05 f0 → 00 70 after COM2/Modem/HAYES/IRQ3
```

Selecting "no pointing device" in the same accessory rewrote the pointing-device
bytes to `08 00`, and DeskMate then stopped drawing or accepting a pointer at
all. Restoring the two bytes with an in-place, FAT-addressed patch
(`patch_dmcsr.py`, verified against a backup) brought the pointer back without
touching anything else, which is why the campaign can state that these bytes are
the persisted Setup state rather than a guess.

Station B was configured by replicating those two record bytes from A's
verified native configuration, then verified by launching Telecom there; B's own
Setup accessory was never opened. That is a shortcut, and it is recorded as one.

## Telecom's Hayes traffic, byte for byte

Immediately on start, at the port's configured 300 baud, Telecom sent the same
prologue twice:

```
00 2b 2b 2b 41 54 20 48 0d 0a   NUL + "+++AT H" CR LF
00 2b 2b 2b 41 54 20 48 0d 0a   repeated
```

Executing the Autolog list produced, in order:

```
41 54 53 37 3d 36 30 0d 0a          "ATS7=60"  CR LF
41 54 20 58 31 20 53 31 30 3d 32 30 20 44 54 35 35 35 30 31 30 30 0d
                                    "AT X1 S10=20 DT5550100"  CR
```

So Telecom uses S7 for the dial timeout it exposes in Setup, sends `X1` dial
configuration, `S10` for carrier loss, and dials with `DT` plus the number. The
number is the fictional extension entered in the `Call` command.

While the dial was outstanding, Telecom displayed its own **Call Progress**
window reading "Dialing...5550100" and "Processing…". After the timeout with no
answering modem it returned to the terminal with the status **Off Line**.

## Layer B: the virtual modem pair

The campaign's modem is a deliberately small Hayes subset, not a claim of general
Hayes compatibility. Its capability report separates three classes, and the
session receipt records which one each command fell into:

| Class | Commands | Behaviour |
| --- | --- | --- |
| Applied | `A`, `D`, `E`, `H`, `I`, `O`, `S0`, `V`, `Z` | Change the modem's actual state or profile |
| Accepted, recorded only | `X`, `M`, `Q`, `&C`, `&D`, `&K`, `S7`, `S10` | Stored and journaled as recorded-only; no modelled effect |
| Unsupported | anything else, including `&F` | `ERROR`, with the token recorded |

`ATE0`/`ATE1` really disable and enable command echo, and `ATV0`/`ATV1` really
switch between numeric and verbose result codes. Both settings survive a
connection, a guard-time escape and a hangup; `ATZ` restores the profile the
endpoint was created with, which is what a Hayes reset does. `S0` really drives
auto-answer; other S-registers and the `X`, `M`, `Q` and ampersand selectors are
accepted so a terminal program can finish its setup sequence, but they are not
implemented and are never reported as if they were.

Result codes are `OK`, `ERROR`, `RING`, `BUSY`, `NO ANSWER`, `NO DIALTONE`,
`NO CARRIER` and `CONNECT <baud>`, or their numeric equivalents under `ATV0`.

Two behaviours were added only because the native client required them, and both
are covered by portable tests:

- a leading `NUL` is inert, and an `LF` immediately following a command `CR`
  in the same serial receipt is consumed, because Telecom sends `CR LF` even
  when the command (`ATO`) changes mode before the ending arrives. An `LF` that
  arrives in a later receipt is payload: it is never assumed to belong to the
  previous command. Within one receipt the optional line ending and a binary
  payload byte `LF` are indistinguishable; that is a stated transport-granularity
  limitation, not a silent drop;
- an escape run at the start of a command line is consumed before the command is
  parsed, because Telecom sends `+++AT H` as one burst. In command mode this is
  reported as `escape_in_command_mode`; a shorter run is restored to the command
  line when the next byte arrives, and any run still held at the end of a
  session is reported rather than dropped.

A complete recorded session ran originate, answer, connect, and typed
communication:

| Step | Observed |
| --- | --- |
| A sends setup | `AT S7=60` → `OK` |
| A dials | `AT X1 S10=20 DT5550100` |
| B rings | B receives `RING` CR LF |
| B answers | both receive `CONNECT 300` |
| Carrier | DCD raised on both ports; A's Telecom shows **On Line** |
| Typed text | A's `STATION A TO STATION B` crossed as 22 one-byte data events |
| Totals | `a_to_b` 22 bytes, `b_to_a` 0 in that run |

### Reconciling the recorded text

The campaign receipt `layer-c-text-06` records the typed string
`STATION A TO STATION B`, which is 22 ASCII characters, and the retained log
contains exactly 22 bytes:

```
53 54 41 54 49 4f 4e 20 41 20 54 4f 20 53 54 41 54 49 4f 4e 20 42
S  T  A  T  I  O  N     A     T  O     S  T  A  T  I  O  N     B
```

The log shows 22 separate `data` events, each one byte, each with `queued: 1`.
An earlier summary reported 20 bytes; that figure was a counting error in the
report, not a transport loss, and it is corrected here. The retained history
also contains the same 22 bytes, so two independent readings of the log agree.

What the evidence supports, stated at its own level:

| Claim | Status |
| --- | --- |
| Native Telecom on A originated the text | Observed; typed through the native window and echoed in A's guest transmit log |
| The virtual modem auto-answered on B's first ring | Observed in the telemetry; not a native B-side action |
| Carrier was established | Observed; `CONNECT 300` to both guests and DCD raised |
| The serial port delivered 22 bytes to B's device | Observed; 22 one-byte writes each reported `queued: 1` |
| B's guest consumed those bytes | Not captured in the retained receipt. The pinned automation device exposes a cumulative `taken` counter, which current tooling records, but that log predates it |
| B's receiving terminal displayed the text | **Not verified**; B's screen still showed its Autolog editor when the last captures were taken |

That historical claim therefore stops at queued bytes. Current tooling can now
report port-level consumption from `taken`, but even that is not proof that the
application processed or displayed the bytes, so `verified` remains absent and
the explicit limitation below keeps B's display unconfirmed.

## Transport integrity in the reviewed implementation

This pass did **not** run a new native session. It hardened the reusable
facility and the verifier that the Telecommunications 002 experiments will rely
on, and it qualified both with portable tests and the preserved images. The
native observations above are unchanged.

### Guarded escape

A data-mode escape now requires silence of `guard_ms` before the first `+` and
silence of `guard_ms` after the third. The pre-guard is judged at the first plus
of the run, not at the third, so splitting a run across receipts cannot invent
silence it did not have. A new connection and the `ATO` transition both anchor
the last-payload time at the transition, so an immediate `+++` has no qualifying
silence and stays payload. If either guard is unsatisfied, the plus run is
ordinary payload and is forwarded to the peer, in order, with no local echo. The only bytes intentionally not forwarded are those of a validated
escape, and that decision is journaled with the consumed count.

| Case | Result |
| --- | --- |
| `A++B` inside payload | Forwarded as four bytes; nothing echoed locally |
| One or two trailing pluses, no next byte | Held for at most one guard interval, then forwarded as payload |
| Three pluses immediately after payload | Payload, because the pre-guard is unsatisfied |
| Four or more consecutive pluses | All payload: either the pre-guard is unsatisfied, or the fourth plus arrives before the post-guard elapses |
| `+++` split across feed calls | Payload if the first plus had no qualifying silence; splitting a run cannot manufacture a guard |
| Plus run split by more than the guard | First part forwarded, later part only an escape if its own first plus has a qualifying guard |
| `+++` interrupted before the post-guard | Run and interrupting byte both forwarded as payload |
| `+++` immediately after `CONNECT` or `ATO` | Payload until a full guard interval follows the transition |
| Valid guarded escape | Three pluses consumed, `OK` emitted, command mode entered |
| Payload still held at session end | Forwarded by `flush`, reported as unresolved |
| `ATO` after an escape | Returns to data mode and payload resumes |

### Connection lifecycle

A call is now a tracked object, not a side effect of a `RING`. Hanging up while
the call is pending cancels the ring at the far end, and a later automatic or
manual answer cannot connect a call the caller abandoned. `ATZ` during a pending
call cancels it at both ends; `ATZ` during an established call drops carrier on
the peer and reports it. Hanging up after connection clears connection, carrier
and escape state on both endpoints, and a redial after a cancelled call
succeeds. The busy path rejects a second call while either endpoint is connected
or already ringing, and both a failed dial and a busy dial clear the stale
`dialing` flag; only an existing call of that station's own keeps it set.

A single receipt may contain several complete command lines. The modem parses
them in order and the pair applies each resulting request in that same order, so
`ATD<number>` followed by `ATH` or `ATZ` in one receipt settles as a dial
followed by a cancellation, never as a permanently pending call. `ATZ` now also
clears recorded selectors and S-registers and restores `S0` from the profile, so
a reset endpoint does not keep advertising a configuration it no longer has.

Portable cases cover pending outgoing calls, incoming ring, manual and automatic
answer, cancellation before answer, hangup after connection, reset in both
states, busy, and subsequent redial, asserting that connection, carrier, ring and
escape state stay coherent at both ends.

### Serial delivery accounting

The transport now distinguishes, in its journal and receipt:

| Term | Meaning | Observable |
| --- | --- | --- |
| `observed` | Guest bytes read from the automation device | Yes |
| `retained` | Bytes the transport still holds for a reader | Yes |
| `offered` | Bytes the relay asked the destination to accept | Yes |
| `accepted` | Bytes the destination's device reported queued | Yes |
| `partial` | Offered bytes in a write the device only partly queued | Yes, from the receipt |
| `rejected` | Offered bytes a write refused outright | Yes, from the receipt |
| `unknown` | Offered bytes whose acceptance the device did not report | Yes, as unknown |
| `port_consumed` | Aggregate bytes the destination UART took from its input queue, from the cumulative `taken` counter | Yes, at port level; includes modem responses and pre-baseline queue; application processing not proven |
| `verified` | Bytes confirmed in the native application or a saved artifact | Only by an external check |

`port_consumed` is deliberately a separate accounting domain. It counts one
port's input queue, whatever put bytes there: in a paired modem session the same
`taken` counter includes `CONNECT`, `RING`, command echo and any bytes already
queued when observation began. It is therefore not a peer-payload total and is
not compared with `observed`, `offered` or `accepted` as if the populations were
identical. The receipt states this in `port_consumed_domain` and
`port_consumed_not_comparable_to`; per-station `port_baseline` records the
cumulative `taken` and `pending` depth at the first read. That first read is the
baseline, so bytes taken before it are excluded, while bytes already queued then
are not.

Reads are validated against the pinned protocol, not merely decoded: `from <= next
<= pos`, `next - from` equals the returned byte count, a nonzero `lost` equals the
skipped span, counters are non-negative integers, `last_ms` does not follow `ms`,
and `taken` and `pos` never move backwards. A bounded read can stop at the chunk
limit while `pos` is still ahead, so the relays use `receive_all`, which reads
until no retained history remains and fails explicitly if it cannot. A read that
reports loss, a write the destination only partly queued, a rejected write, and a
write whose acceptance the device did not report all abort the session with the
receipt preserved. The pinned write command either queues every offered byte or
fails; a partial or unreported success therefore indicates a protocol mismatch
and is classified as such rather than treated as delivery. Attempted writes are
never counted as delivery. `verified` stays zero unless an external check sets it.

Session termination keeps the populations apart. `close()` flushes held payload
on a healthy session, but an aborted session never writes buffered bytes to the
destination that failed: `termination.undelivered` records each withheld buffer
with its station, kind, length and hex identity, and the status is `incomplete`.
`termination` also reports `accepted` (queued to the destination), `pending` (the
destination device's queue depth at its last write receipt), `port_consumed`
(aggregate UART taken) and `verified` (zero). Both runners now treat a failed
initial baseline read as fatal; neither substitutes an empty baseline.

Timing is also stated at its real resolution. Each serial receipt is one batch
with one guest timestamp, so bytes inside a batch are treated as arriving
together; the modem does not invent sub-batch timing. The two guests boot
independently, so their `ms` counters are not comparable: the paired runner now
timers guard and ring from one monotonic host clock and records guest timestamps
only as provenance. The earlier `max(guest_a_ms, guest_b_ms)` figure was not a
shared timeline and is no longer used.

### FAT verification

The read-only FAT12/FAT16 reader that will verify transferred files now fails
closed. It checks MBR partition selection and bounds, BPB geometry and volume
ends, sector-rounded root-directory allocation, FAT and cluster bounds, reserved,
bad and free entries, cyclic and truncated chains, and the exact length in the
directory entry. Empty files read as empty and have no cluster offset; FAT32 and
VFAT are refused. A malformed image raises instead of yielding apparently valid
bytes. The preserved `telecom-a.img` still reads `DESKMATE/TELECOM.PDM` as 35,661
bytes with SHA-256 `492015d6d2bc51de123d61636cc97aacf4e78efd8576c23c3c2eab8061fb34b5`
at partition offset 13,312, so the hardening did not change the recorded
inventory.

## Native interface, as exercised

| Function | Result |
| --- | --- |
| Startup without a configured port | Refused, with Telecom's own "Select Com Port" dialog |
| Serial port selection | Setup accessory, Communications page: COM2 |
| Connection type | Modem or Direct offered; Modem used |
| Modem name list | HAYES, PLUS 1200, INTERNAL 1200, PLUS 300-HAYES, DCM 212-HAYES, DCM 7-HAYES, DCM 5, DC-2212, DC-1200, INTERNAL 300, MODEM II, FAST HAYES |
| Interrupt | IRQ2-IRQ5 offered; IRQ3 used with COM2 |
| Dial timeout | Editable, default 60 s; sent as `S7` |
| Baud | 300-9600 steps; the session ran at 300 |
| Autolog commands | Set, Call, Wait, Send, Transfer, Execute (Ctrl+E) |
| Terminal | Options → Terminal (Ctrl+T); disabled until a connection exists |
| Connection status | **Off Line** / **On Line** in the status bar |
| Call progress | "Dialing...<number>", "Processing…", CANCEL |
| Transfer | `Transfer file…` offers XMODEM and straight ASCII |
| Exit | File → Exit (Esc), with a buffer-change prompt |

Menus also expose a Wait-for-string command, a send-break command, an autolog
buffer with on/off, load, save-as, display, clear and print, and Help F1.

## Limitations and open items

- **No completed file transfer.** Both transfer methods are present in the
  interface and named in the binary, but no transfer was run to completion, so
  no block size, checksum, acknowledgement or byte-exactness claim is made.
- **No cross-version trial.** Only the 35,661-byte Telecom edition was run. The
  35,695-byte edition remains the obvious second member for a version matrix.
- **Station B's terminal was not brought on screen during the recorded session.**
  B processed the ring and the CONNECT and its Telecom received the text bytes,
  but its own terminal view still showed the Autolog editor when the last
  captures were taken, because its Terminal command only becomes available once
  the application has processed the connection and the campaign's timed Ctrl+T
  landed late. A's view, its byte log and B's byte log carry the session.
- **Autolog execution is timing-sensitive.** Ctrl+E only runs the list when the
  command grid has focus and no modal dialog is open; a Disconnect prompt left
  open silently swallowed it during two attempts. The runbook records the state
  to check before executing.
- **Layer A direct serial is only partly recorded.** Station A's transmit path
  was captured byte-exactly in the earlier pass; a single clean bidirectional
  null-modem receipt through the host relay was not re-taken before this report.
- **The hardened transport was qualified portably, not natively.** Escape,
  lifecycle, command and accounting behaviour is covered by the 138 portable
  `test_telecom_*` tests and by the preserved image; this pass did not run a new
  native session, so it adds no new guest observation.
- **Port-level consumption is observable; application consumption is not.** The
  pinned automation device exposes a cumulative `taken` counter, so current
  tooling reports how many bytes the destination UART took from its input queue.
  That counter is one aggregate population: it also includes modem responses and
  anything queued before the baseline, so it is reported as `port_consumed`, not
  as a peer-payload total. It does not show that the native application read,
  processed or displayed them, and the retained 2026-11-28 receipt predates
  `taken` capture. The report therefore keeps queued and consumed distinct from
  verified.
- **Timing resolution is a batch.** One guest timestamp covers a whole serial
  receipt, and the two guests are independently clocked, so guard and ring timing
  comes from the host clock and guest timestamps are provenance only.
- **One host client per station.** Relays must own the automation connection for
  the whole session, so observation has to happen inside the relay (the tools
  capture frames and journal every transfer for this reason).

## Next experiments, in order

1. Re-take Layer A as one receipt: `COPY <file> COM2:` on each side through the
   host bridge, with source and destination hashes recorded.
2. Drive `Transfer file…` for `XMODEM` on a one-block synthetic file, then a
   block-aligned file, and compare the received file byte for byte with the
   corpus manifest.
3. Bring B's terminal up during a session (select the Call row, confirm no modal
   dialog, execute, then switch B after the CONNECT is displayed) and capture
   both terminals in one frame pair.
4. Repeat the session with the 35,695-byte Telecom edition to start the
   cross-version matrix.
5. Only after those, take PC-Link offline: its resources show a sign-on and
   registration flow, which is the right next subject for the separate PC-Link
   campaign, not a backend in this one.
