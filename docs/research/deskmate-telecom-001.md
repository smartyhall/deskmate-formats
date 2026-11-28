# DeskMate Telecom 001: paired virtual modems and native terminal qualification

Campaign `telecommunications-001`, branch `freebuff/telecommunications-001`, base
commit `731978a85c3979e437a36611971cfd62f84eb00f`. This report separates what two
emulated stations actually did from what only the binaries or the menus suggest.
Everything ran on one laboratory host with synthetic station identities and a
fictional extension; no public telephone number, online service or third-party
server was contacted.

## What was established

Two disposable Tandy 1000 RSX guests, each with its own machine directory,
writable disk image, NVRAM, automation token and loopback automation endpoint,
ran the nine-disk DeskMate 3.05 installation under MS-DOS 5.00
([release atlas](release-installation-atlas-001.md)). The production 86Box 7.0
build was used unchanged.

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

The build's serial character devices are `serial_passthrough`, `pipe`, `file`,
`stdio`, `loopback`, `fujinet` and `automation`. Its Hayes modem
(`net_modem`) is a SLIP/PPP-over-TCP device; it is not a raw Hayes data
pass-through, so it cannot carry a native terminal session between two guests.
That finding is why Layer B is a campaign-owned host facility rather than an
emulator feature.

The `automation` device provides what a terminal experiment needs: byte-exact
guest transmit positions, injected receive bytes paced by the guest's own baud
rate, and settable CTS, DSR, DCD and RI. It also serves exactly one client at a
time; an attempt to read a station from a second process while a relay held the
connection timed out.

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

The campaign's modem is a deliberately small Hayes subset: command and data
modes, `AT`, `ATZ`, `ATE`, `ATV`, `ATI3`, `ATS<n>=<value>`, `ATX`, `ATH`, `ATA`,
`ATD`, guard-time `+++` escape, ring cadence and auto-answer. Result codes are
`OK`, `ERROR`, `RING`, `BUSY`, `NO ANSWER`, `NO DIALTONE`, `NO CARRIER` and
`CONNECT <baud>`.

Two behaviours were added only because the native client required them, and both
are covered by portable tests:

- a leading `NUL` and stray `LF` characters are inert, because Telecom sends
  them;
- an escape run is consumed before the command is parsed, because Telecom sends
  `+++AT H` as one burst, and a run shorter than three pluses is payload that
  belongs to the peer (a bug the tests caught: it had been echoed to the local
  guest instead).

A complete recorded session ran originate, answer, connect, and typed
communication:

| Step | Observed |
| --- | --- |
| A sends setup | `AT S7=60` → `OK` |
| A dials | `AT X1 S10=20 DT5550100` |
| B rings | B receives `RING` CR LF |
| B answers | both receive `CONNECT 300` |
| Carrier | DCD raised on both ports; A's Telecom shows **On Line** |
| Typed text | A's `STATION A TO STATION B` crossed as 20 separate data events |
| Totals | `a_to_b` 20 bytes, `b_to_a` 0 in that run |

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
