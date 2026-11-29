# DeskMate Telecom 002: bidirectional native terminal and file-transfer qualification

Campaign `telecommunications-002`, branch `freebuff/telecommunications-002`, base
commit `def3987` (the merge of
[Telecommunications 001](deskmate-telecom-001.md) into `main`). This report
continues that campaign's evidence chain: the same two-station laboratory, the
same production 86Box 7.0 automation build, the same loopback-only virtual modem
pair, and a fictional extension. No public telephone number, historical online
service or third-party host was contacted.

The [001 report](deskmate-telecom-001.md) established connection setup and
one-directional queued text delivery. This campaign set out to establish
**bidirectional native communication and independently verified file transfer**,
and to record what the applications actually do rather than what their menus
promise.

## What this campaign established

1. **Layer A (direct serial, DOS level) now runs in both directions.** Distinct
   synthetic payloads crossed a null-modem pair on COM1 in each direction, and
   both were extracted from the stopped destination images and compared with
   their sources. The comparison also exposed a reproducible artifact that the
   campaign records rather than explains away.
2. **Two native DeskMate Telecom terminals display each other's text.** Distinct
   markers typed into station A appeared in station B's terminal, and a distinct
   marker typed into station B appeared in station A's terminal, with full
   transport receipts and native framebuffer captures.
3. **The native `Transfer file…` surface is an Autolog command editor, not a
   terminal command.** Its fields, defaults and mode relationships were recorded
   from the application's own dialog.
4. **The transfer itself did not complete.** Both Telecom editions are identified
   by hash and the native transfer surface was mapped end to end, but the run
   failed below the protocol: no dial, no connection and zero bytes carried. The
   XMODEM variant, the ASCII transformations and the cross-version matrix are
   therefore reported as *not measured*, with the exact obstacle recorded, rather
   than inferred from menu names.

## Stations, isolation and transport

| Item | Station A | Station B |
| --- | --- | --- |
| Machine profile | `tandy1000rsx` | `tandy1000rsx` |
| Guest disk image | `telecom-002-a.img` | `telecom-002-b.img` |
| Automation endpoint | `127.0.0.1:8771` | `127.0.0.1:8772` |
| Native communications port | COM2 | COM2 |
| Layer A character device | COM1 | COM1 |
| Emulator | production 86Box 7.0 (unmodified) | production 86Box 7.0 (unmodified) |

Both guests are disposable copies made for this campaign. Each has its own
machine directory, NVRAM, token and endpoint; the 001 images were used as
read-only inputs. Emulators run visibly and are driven only through the
authenticated loopback automation socket — no host keyboard or mouse injection,
no emulator display clicks.

Layer A needs a raw character device at the DOS level, while DeskMate Telecom
keeps COM2 (the port the DeskMate Setup accessory configures). The campaign
therefore enabled the `automation` backend on **both** COM1 and COM2. COM2 is not
a device MS-DOS will address with `MODE`/`COPY` (`MODE COM2:` reports
`Illegal device name - COM2`), which is why the DOS-level experiment uses COM1
and the application-level experiment uses COM2.

## Layer A: bidirectional direct serial transfer

The experiment runs at the DOS prompt on both guests, not inside DeskMate. Each
direction carries a different payload, and the receiving station is stopped
before the destination file is read out of the image:

| Direction | Payload bytes (sentinel excluded) | Transmitted bytes (payload + `0x1a`) | Destination file | Destination bytes | Result |
| --- | --- | --- | --- | --- | --- |
| A → B | 78 | 79 | `RECVA.TXT` | 79 | payload crossed; one leading `0x60` byte, sentinel removed |
| B → A | 32 | 33 | `RECVB.BIN` | 33 | payload crossed; one leading `0x60` byte, sentinel removed |

Every length in this report is stated with its scope, because three different
numbers describe each direction. The **payload** is the synthetic data the
campaign authored (78 and 32 bytes). The **transmitted** stream is the payload
plus the single `0x1a` sentinel that ends the DOS `COPY` (79 and 33 bytes). The
**destination file** is not a byte-exact copy of either: it is the payload with
one leading `0x60` byte added and the sentinel removed, so it happens to be the
same length as the transmitted stream for a different composition. No byte-exact
delivery is claimed for Layer A.

Both receivers reported DOS's own `1 file(s) copied`. The relay journal holds the
exact bytes it carried in each direction, so guest transmission, transport
observation, destination acceptance and the post-hoc image comparison are four
separate records rather than one inferred claim. The sanitized identities,
counts and hashes are published in
[`docs/evidence/telecom-002-activity.json`](../evidence/telecom-002-activity.json).

Source and destination identities:

- `RECVA.TXT`: 79 bytes, SHA-256
  `5ad7184e61688ee41e0bd91c07c72369a200814539134de2d8ad26fa7e5ef828`;
  source 78 bytes, SHA-256
  `ea8e4475fc3a3a6c9b948c024ae209a59d4ba48dfe685300c2e3e682889ca1d4`.
- `RECVB.BIN`: 33 bytes, SHA-256
  `b75f2b00817501c476a037490d2d64a8cc22f7c86817c2efe850a8af7052a4d3`;
  source 32 bytes, SHA-256
  `7430e6b502854271f97d139dc22fbd21ef7fa1ee8debba1384f4237c6523106a`.

In both cases the verifier reports `first_difference_offset: 0`,
`padding_bytes: 1`, `truncated_bytes: 0`: the destination is the source with one
byte inserted **before** the payload and the transmitted `0x1a` sentinel removed.
The inserted byte is `0x60` (backquote) for the text payload.

### The leading-byte artifact, recorded as unresolved

Four probes were run against this:

1. `PROBE.TXT` from the first trial: destination = payload exactly (clean).
2. A host injection of `ABCD` + `0x1a`: destination = `0x60` + `ABCD` in three
   of four runs and `0x60` + the 78-byte text in the fourth.
3. The transport journal for every trial contains **no** `0x60` byte, so the
   inserted byte is not something the relay carried.
4. The 79-byte text destination reproduces byte-for-byte across a repeated
   extraction (`verify-recva.json` and `verify-recva2.json` agree), so the
   artifact is stable for a given run but not explained by it.

The campaign therefore states plainly: **DOS `COPY COM1: file` on this image
inserts one byte at the start of the destination under these conditions, and one
earlier run was clean.** The most likely mechanisms are a receive-open race in
the guest's `COPY` path or a UART status/first-character interaction, but neither
is demonstrated, and this report does not present a guess as a cause. What the
artifact does *not* undermine is the bidirectional claim: the destination files
contain the complete, correct payloads, in the right direction, in the right
order, with only this one leading byte differing.

The experiment tool is
[`tools/telecom_lab/serial_files.py`](../../tools/telecom_lab/serial_files.py);
the destination reader and comparator is
[`tools/telecom_lab/verify_transfer.py`](../../tools/telecom_lab/verify_transfer.py).
Both are portable and covered by
[`tests/portable/test_telecom_serial_files.py`](../../tests/portable/test_telecom_serial_files.py).

The trial types nothing until a read-only preflight has checked **both**
stations: attached port identity, hold state, queue depth, and a real DOS prompt
on the last screen line rather than any `>` character somewhere on screen. An
unexpected prompt ends the run with a receipt and no guest command at all;
`--recover-guests` is the separate, explicit procedure that aborts it and
inspects the station again, and it still refuses if the prompt does not return.

## Native terminal communication, both directions

### Procedure

The reproducible procedure is recorded in the
[paired Telecom runbook](deskmate-telecom-runbook.md); the campaign's exact
sequence was:

1. Boot each guest to DOS, load the mouse driver and the pointer diagnostic,
   change to `\DESKMATE`, run `DESK`, and start `TELECOM.PDM` from the desktop's
   **Run** dialog.
2. On the calling station, create one Autolog command: **Commands → Call…** with
   the fictional number. On the answering station, create one Autolog command:
   **Commands → Wait…** with the string `RING`. The answering station has no
   `Answer` command in this edition; executing a `Wait` makes the application
   read the port while the call arrives, which is what lets it react to the ring
   and to `CONNECT`.
3. Execute the answering station's list first, then the calling station's list
   (`Ctrl+E` in the Autolog view). The virtual modem pair answers the prologue,
   accepts the dial, rings the far station, answers, and hands `CONNECT 300` to
   both applications. Both then report **On Line** and enter their terminal
   views.
4. Type a distinct marker into each terminal; the relay journals every byte in
   both directions, and native framebuffer captures are taken before, during and
   after.

### Observed result

With both terminal views on screen:

- Station A's terminal displayed `STATION B ACKNOWLEDGES 002`, the marker typed
  into station B's terminal.
- Station B's terminal displayed `STATION A TO STATION B 002`, the marker typed
  into station A's terminal, immediately below the `RING` and `CONNECT 300`
  lines the application itself printed.
- The relay receipt for the session records `a_to_b: 26` and `b_to_a: 26` bytes,
  matching the two 26-character markers exactly, with no retransmission.

That is the distinction the campaign brief asks for: the modem printed `RING`
and `CONNECT 300` itself, and UART consumption alone would not prove display;
the markers appear in the *other* application's terminal, in framebuffer
captures, in the direction they were typed.

Two behaviours are worth recording because they affect any later automation:

- **The calling station does not echo its own typing.** While transmitting, its
  terminal stays blank in the area it types into; the text appears at the far
  end. The answering station's terminal does show the same line locally once the
  session has been cleared and retyped, so local echo is not symmetric between
  the two ends of one session.
- **Menu accelerators are available in the Autolog view and not in the terminal
  view.** With a live session the terminal consumes keystrokes as data, and
  `Alt+O`/`Alt+C` do not open menus there. Transfer setup therefore has to be
  done from the Autolog list, which is the application's own scripting surface.

## The native transfer surface

`Transfer file…` is not a terminal command. It is a row in the **Autolog**
command list, created through **Commands → Transfer…**, and it opens the
application's own *Transfer File* dialog. Recorded directly from the dialog:

| Field | Observed content | Default |
| --- | --- | --- |
| `FILES` list | scrollable list of the current directory | first entry |
| `Filename:` | editable name, filled from the list selection | — |
| Directory line | `C:\DESKMATE` | current directory |
| Direction | `Send` / `Receive` | `Send` |
| Protocol | `ASCII` / `Xmodem` | `ASCII` |
| `Add line feed after carriage return` | checkbox | off |
| `Strip line feed after carriage return` | checkbox | off |
| `Straight ASCII transfer` | checkbox | off |
| `Command to start transfer:` | text field, disabled until a mode needs it | empty |
| `Add carriage return` | checkbox beside that field | off |
| `Timeout:` | seconds | `20` |
| Buttons | `OK`, `CANCEL` | — |

Two facts follow from the dialog and matter for the protocol section. First, the
defaults are **Send** and **ASCII** — the `Xmodem` radio is present and
unselected when the dialog opens, and the campaign's own capture shows the
`ASCII` radio marked while `Xmodem` is empty. An earlier draft of this report
stated the reverse; the capture is authoritative and the correction is recorded
here. Second, the same dialog carries the **Straight ASCII** options, including
the start string and CR/LF filters, so ASCII mode is a distinct path in the same
surface rather than a synonym for XMODEM.

Neither the dialog text nor the menu name establishes block size, checksum form
or termination. The Autolog row the dialog produces reads
`"file",S|R,A,<timeout> seconds`, and the third field stayed `A` in **every row
this campaign created**, including rows made with the `Xmodem` radio visibly
selected. Its meaning is therefore unresolved: it is not evidence that `A`
means ASCII, and not evidence that the radio is ignored. Only a completed
transfer with a wire capture can settle it.

## The transfer experiment as run

The campaign built the two scripts the application itself consumes, one row at a
time, through the dialogs:

| Station | Autolog row 1 | Autolog row 2 |
| --- | --- | --- |
| A (caller) | `Call 5550100` | `Transfer "RECV9.BIN",R,A,20 seconds` |
| B (answerer) | `Wait For "", 30 seconds` | `Transfer "SEND.BIN",S,A,20 seconds` |

`SEND.BIN` is 64 bytes, `01 04 07 …` (`(i * 3) + 1`, mod 256), created at the DOS
prompt with the campaign's DEBUG recipe: shorter than one XMODEM block precisely
so that padding behaviour would be measurable if the transfer ran.

Rows were created with the pointer where the keyboard could not reach a control.
That is itself a finding, recorded under [driving the transfer surface](#driving-the-transfer-surface).

### What the run produced

Station A's list demonstrably started: its own screen raised
**`OVERWRITE — File already exists, overwrite?`** for `RECV9.BIN` and then sat in
**`Processing…`**, which is the receiving side of a `Transfer` row. Station B's
list left no guest-visible evidence of its `Transfer` row — it showed
**`Off Line`** — so this report does **not** claim both scripts ran in order.
The transport receipt for that session records **zero bytes in both directions**:

```
totals {'a_to_b': 0, 'b_to_a': 0} status complete
```

That absence is the **measured** part: no dial string and no `CONNECT` reached
the relay, and zero bytes crossed. The failure is therefore *below* the transfer:
the calling station never put a dial string on the wire, the virtual modem pair
never connected, and the receiving side waited for a carrier that did not exist.
The attempt says nothing about XMODEM, ASCII framing or padding, and this report
does not claim otherwise.

A **hypothesis** — not a finding — is that the executing station's Autolog list
did not hold focus, because the earlier paired sessions that did connect ran
`Ctrl+E` from a list that had focus and this attempt ran it after dialog work.
Nothing in this campaign isolated that variable, so it is recorded for the next
procedure to test rather than presented as the cause. The relay's pointer control
path (`{"action": "click"}`) exists to make list focus an explicit, verified step
before `Ctrl+E`.

## Driving the transfer surface

Three input paths were qualified against this edition, and the differences are
worth recording because they determine what a later campaign can automate:

- **Keyboard, Autolog list:** letters are single-key jump-to-name in the file
  list (`B` → `B128.BIN`, `P` → `PAYA.TXT`), not a type-ahead buffer; `Tab` moves
  focus to the `Filename:` field, which does accept typing once focused; `F3`
  then a letter works for the Commands menu, and `Enter` accepts the common
  dialogs. Digging deeper, however, the same keys do **not** activate menu items
  once a menu is open by function key, which is how the campaign lost several
  attempts to menu items that highlighted but never fired.
- **Pointer:** clicking a menu title, a menu item, a radio button, a text field
  and a dialog button all work and are the only reliable way to change `Send` to
  `Receive` or to answer `OK`/`CANCEL`. The pointer needs the guest's `INT 33h`
  diagnostic record (`MDIAG`) resident and the emulated machine **held**, so
  clicks are made between `hold` and `release` — the same qualification the
  graphical automation runbook records for the pointer library.
- **Relay control channel:** the relay that owns both automation sockets now
  accepts JSON instructions (`key`, `keys`, `text`, `click`, `capture`) on a
  control file, journals each one, and writes a result file. This is what makes
  an interactive step possible while the relay owns the connection.

Two coordinates and one state cost the campaign most of its time and belong in
the next procedure: the `Transfer File` dialog's `Receive` radio is at
`(293, 243)` and `Xmodem` at `(415, 243)` in the 640×480 framebuffer; its
`Filename:` field is at `(415, 128)`; and the dialog's row encoding is
`"file",S|R,A,<timeout> seconds`, in which the third field stayed `A` in every
row this campaign created, including rows made with the `Xmodem` radio visibly
selected. That last observation is recorded as an **unresolved ambiguity**: it is
not evidence that the application ignores the radio, and it is not evidence that
`A` means ASCII. Only a completed transfer with a wire capture can settle it.

## Straight ASCII

The surface is qualified; the mode is not. The same `Transfer File` dialog
carries `Straight ASCII transfer`, `Add line feed after carriage return`,
`Strip line feed after carriage return`, `ASCII filter`, `Self echo`, and — for
the receiving side — `Command to start transfer:`, `Add carriage return`,
`Timeout action:` and `Timeout:`. The application's own string table contains
`Send string:`, `Wait for string:` and `Wait for time period:` as further Autolog
commands. What those options *do* to bytes was **not** measured in this campaign:
no straight-ASCII transfer completed, so no claim is made about CR/LF
transformation, control characters, DOS `0x1a` handling, high-bit bytes,
trailing newlines or destination truncation.

## Cross-version interoperability

Two Telecom editions are pinned by identity in this campaign's inputs:

| Edition | `TELECOM.PDM` size | Evidence |
| --- | --- | --- |
| DeskMate 3.03 clean install | 35,695 bytes | `docs/evidence/deskmate-303-305-20261121.json`, key `/clean_303_installed_files`, SHA-256 `55c20aac9a286ae5f61c22b0f89dd998e6fbbae941467ec8d8688ce6a21848f` |
| Edition used on both stations | 35,661 bytes | station images of this campaign |

The 35,695-byte edition was not located as a runnable image during this campaign,
and the same-version procedure did not reach a completed transfer, so the
cross-version matrix has **no executed cell**. It is recorded here as the pinned
inputs a later campaign needs, not as a result.

## Modern endpoint

Not begun, and deliberately so: the brief makes a portable XMODEM peer contingent
on measured native protocol behaviour, and this campaign produced no wire capture
of a DeskMate transfer. Writing a peer now would encode assumptions the
application has not been shown to satisfy.

The portable tooling that *is* published is limited to what the campaign
verified: the DOS-level serial trial and the read-only destination verifier, both
covered by portable tests.

## Limitations

1. **No completed native file transfer.** Layer A (DOS `COPY` over COM1) and the
   native terminal are verified; the native XMODEM and ASCII modes are not.
2. **The transfer run failed below the protocol.** Zero bytes were carried, and
   the receipt shows no dial and no connection; the receiving application waited
   for a carrier.
3. **The row's protocol field stayed `A`.** Whether that encodes ASCII, a default
   that ignores the radio, or something else is unresolved.
4. **The `Wait` string did not persist.** Both attempts produced
   `Wait For "", 30 seconds`; the answering station still reads the port while the
   command runs, which is what makes the connection possible, but the string
   comparison itself was not exercised.
5. **The Layer A leading byte is unexplained.** One run was clean; four were not.
6. **No cross-version cell was executed**, and the 35,695-byte edition was not
   located as a runnable image.
7. Early attempts typed into BIOS POST and left the emulated keyboard controller
   reporting a stuck key. The verified boot procedure (`boot.py`) now waits for
   the DOS prompt through the guest's own text screen before typing, which fixed
   it; the interrupted runs are preserved as evidence of the failure mode.

## Recommendations for PC-Link and follow-on research

- Keep the relay's control channel: an interactive step inside a single-client
  session is otherwise impossible, and the journaled control record is what makes
  such a step auditable.
- Drive menus and radio buttons with the pointer, and use the keyboard only for
  the file list and text fields. The two input paths fail in different, silent
  ways; the campaign's failures came from mixing them.
- Verify list focus before `Ctrl+E`, and read the receipt's missing `dial` event
  as the signal that the script never started.
- Create the receive target as a *new* name so the application does not raise
  `OVERWRITE`, or answer that prompt with a pointer click.
- Use a 64-byte source for the first block: it makes padding policy visible in a
  single block at 300 baud.
- Do not assume the menu's `Xmodem` name implies a variant. The first completed
  transfer's wire capture (`SOH`/`STX`, block numbers, checksum or CRC, `EOT`,
  `ACK`/`NAK`) is what settles it.
- PC-Link work should wait for that capture, and should reuse the same relay,
  verifier and pointer qualification rather than a new transport.

## Next: Telecommunications 003

The next campaign's procedure is written, and deliberately not executed:
[Telecommunications 003 — procedure](deskmate-telecom-003-procedure.md). It keeps
connection qualification and transfer qualification separate, reproduces the
connected session before it attempts a transfer, and treats this report's
incomplete result as the state to build on.
