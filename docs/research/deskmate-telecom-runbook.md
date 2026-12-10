# Paired DeskMate Telecom runbook

A practical procedure for bringing two emulated DeskMate stations into a native
Telecom session on one host. It assumes the laboratory, authorization and
evidence rules in [AGENTS.md](../../AGENTS.md) and the automation conventions in
the [graphical automation runbook](graphical-automation-runbook.md). Read the
[Telecom 001 report](deskmate-telecom-001.md) for how the connection was first
established, the [Telecom 002 report](deskmate-telecom-002.md) for the
bidirectional terminal result and the transfer attempt that did **not** complete,
and [Telecom 005](deskmate-telecom-005.md) for the reverse-byte, prefix and
text-EOF results that now bound this surface. [Telecom 006](deskmate-telecom-006.md)
adds the documented manual route, its `Alt+C` navigation, and the receive leg
that its own 20-second timeout ended before the payload arrived, which now limits
both protocols.

Everything here stays on loopback. Use fictional station identities and
fictional extensions, and never dial anything that is not this host's own
virtual modem.

## 1. Station preparation

Each station needs its own machine directory, disk image, NVRAM, token and
endpoint. In `86box.cfg`, the serial backend belongs in the COM/LPT section, not
in `[Machine]`:

```
[Ports (COM & LPT)]
serial1_enabled = 0
serial2_enabled = 1
serial2_device = automation
```

COM2 is the campaign's choice only because DeskMate's Setup keeps COM1 for its
serial mouse by default. Put the automation backend on whichever COM port
DeskMate's Communications page reports as free, and confirm it with
`client.info()['serial']` — the entry must read `"device": "automation"` for the
port you intend to use.

Reserve both stations in **one** reservation, so the campaign cannot obtain one
station and fail to obtain the other, and include the relay endpoint it will bind:

```
deskmate-lab reserve --campaign <c> --controller <ctl> --token-file <t> \
  --purpose "Paired Telecom session" --evidence <private-dir> \
  --resource relay:8800 \
  --instance a=<station-a>@8761 --instance b=<station-b>@8762
deskmate-lab launch ... --instance a --seed 21
deskmate-lab launch ... --instance b --seed 22
```

Both stations are now exclusively yours; another campaign may be running its own
instances beside them. See the
[resource ownership specification](emulator-resource-ownership.md). Start each
emulator visibly with its own endpoint, and remove any stale `automation.token`
first so a new one is issued.

Before reserving anything, verify **which** launcher this installation will run.
`deskmate-lab launcher` reports the resolved module file and its digest; compare
that digest, and the digest of the installed `deskmate_formats/lab/launch.py`,
with the same files at your base commit. A package version string proves nothing
— Telecommunications 008 ran a wheel that reported `0.1.0.dev0` while carrying a
`launch()` two days older than its own base, and met a defect that base had
already fixed. The digests and the reasoning are in the
[launcher identity record](deskmate-telecom-008-launcher-identity.md).

Use the registry-managed launch, and only that. The legacy
`tools/86box_launch.py` remains supported for a machine you already own outside a
reservation, but it is a different implementation with no registry enforcement:
using it as a fallback after a failed `deskmate-lab launch` leaves the registry
with no process identity, which is how 008 ended up unable to release normally.
If a launch fails, read the instance's recorded state, keep the reservation and
escalate; the
[incident record](../evidence/telecom-008-ownership-incidents.json) explains why
that is the correct outcome and why capacity pressure is not a reason to attest.

The emulator starts held at 0 ms. Release it before expecting frames.

## 2. Guest boot and diagnostics

At the DOS prompt, load the mouse driver and the pointer diagnostic before
DeskMate, then enter the desktop:

```
C:\DOS\MOUSE
C:\MDIAG
CD \DESKMATE
DESK
```

`MDIAG` must be resident for the pointer library to find its oracle; if
`MemoryMouseOracle.discover` reports "guest mouse diagnostic not found", the
diagnostic was not loaded and every pointer call will refuse.

## 3. Configure communications once

1. On the desktop press **F10** to open the accessory menu, then **Enter** on
   `Setup` (the first entry; `Down` selects it if nothing is highlighted).
2. Double-click the **Communications Settings** panel.
3. Choose a free port (`COM2`), leave **Modem** selected, keep `HAYES`, set the
   interrupt to `IRQ3` for COM2, and keep the 60-second dial timeout.
4. Press **OK**, then leave the accessory with Options → Exit.

Do not change the pointing device in the same visit unless you intend to
re-run this procedure from the keyboard: selecting "no pointing device" makes
DeskMate stop drawing and accepting the pointer, and the accessory's radio
groups are pointer-only. The persisted state lives in
`DESKMATE\DMCSR.CFG`'s `csr_config` record (see the report for the exact bytes).

Verify the configuration by starting Telecom: it must open without its "Select
Com Port" dialog. On the desktop, File → Run… accepts only `.PDM` programs, so
run `TELECOM.PDM`.

## 4. Build the Autolog dial

Telecom opens on its Autolog command list. With the pointer:

1. Click the empty `Commands` cell.
2. `Commands` menu → `Call…`, type a fictional extension (for example
   `5550100`), and accept.
3. Leave the list selected, with **no modal dialog open**.

The list is what dials; there is no dialing directory in this edition.

## 5. Run the paired modem

Start the relay before executing the list. It owns both automation connections
for the whole session, so do not attach a second client while it runs.

```
python tools/telecom_lab/pair_modems.py \
  --a-machine <station-a> --b-machine <station-b> \
  --a-port 8761 --b-port 8762 --a-com 2 --b-com 2 \
  --a-number 5550100 --b-number 5550100 --baud 300 \
  --execute-autolog --a-text "STATION A TO STATION B" --b-ctrl-chords 14 \
  --capture-dir <captures> --capture-every 5 \
  --receipt <receipt.json> --seconds 200
```

What the run does, in order: skips bytes already on each port, sends Ctrl+E to
station A, feeds everything each guest transmits to its virtual modem, ticks
guard time and ring cadence from one monotonic host clock, writes the modem's
replies back to the guests, and drives DCD and RI from the modem's state. When
the `connection` event appears it sends Ctrl+T to B after 8 s and types on A
after 14 s.

Expect the receipt to contain, in this order: `observed` and `modem_to_guest`
`OK` for `AT S7=60`, `observed` for `AT X1 S10=20 DT<number>`, `dial`, `RING` to
B, `CONNECT 300` to both, `connection`, then per-character `data` events for the
typed line. Each `data` event is one byte offered to the destination, and its
`queued` count says what that device accepted.

### What the receipt proves

Read the counters at their own level. `observed` is what a guest transmitted,
`offered` is what the relay asked the destination to accept, and `accepted` is
what the destination device reported queued. `partial`, `rejected` and `unknown`
keep failed attempts out of `accepted`. `port_consumed` is derived from the
pinned cumulative `taken` counter and is one aggregate port-level domain: it
also includes `CONNECT`, `RING`, command echo and bytes queued before the
session baseline. Do not compare it with `observed`, `offered` or `accepted` as
if it were the peer payload; the receipt's `port_consumed_domain` says so
explicitly. `verified` stays zero unless something outside the transport
confirms the bytes.

The first read of each port is its baseline. The runner journals `baseline`
with `initial_taken`/`pending` and stops before the session if that read fails;
a failure is not treated as an empty baseline. A single read is also not assumed
to drain the port: the relay reads until no retained history remains.

The session fails closed. A read that reports dropped bytes, a partial or
rejected write, or a write whose acceptance was not reported ends the run with
`session_aborted`, `status: "incomplete"`, and the receipt preserved. Treat that
receipt as the record of an incomplete session, not as a transfer. On that path
buffered payload is never offered to the failed destination; `termination`
reports it under `undelivered` with its hex identity, and separates `accepted`,
`pending` (destination queue depth at the last write), `port_consumed` and
`verified`.

The per-station `capabilities` block lists which commands were applied, which
selectors were only recorded, and which commands were rejected, so a run cannot
silently claim a configuration it did not apply.

## 5a. Bidirectional terminal, as independently demonstrated

This is the sequence that produced two terminals showing each other's text in
Telecom 002, with a receipt of 26 bytes in each direction. It is a different
shape from the single-originate run above and is the one to reproduce first.

1. On the **answering** station (B), build one Autolog row: `Commands` → `Wait…`.
   The string field does not take keyboard text reliably in this edition; the row
   this campaign produced reads `Wait For "", 30 seconds` and still works,
   because executing the row is what makes the application read the port.
2. On the **calling** station (A), build one row: `Commands` → `Call…` with the
   fictional extension.
3. Leave both lists selected with **no modal dialog open**. This is not optional:
   a `Ctrl+E` delivered while a dialog holds focus does not start the list, and
   the receipt then shows no `dial` event at all.
4. Start the relay (section 5), then send `Ctrl+E` to B, and about one second
   later to A.
5. Expect `RING` to B and `CONNECT 300` to both, then `connection` in the receipt.
   Both applications switch to their terminal view and show **On Line**.
6. Type a distinct marker into each terminal. The caller does not echo its own
   typing; the text appears at the far end, in the other application's terminal.
7. Take a framebuffer capture of **each** terminal after both markers have been
   typed. That pair of captures is the evidence; the byte counters alone are not.

The relay's JSON control channel is how a step is delivered while the relay owns
the sockets: write `{"station": "b", "action": "key", "mods": ["ctrl"],
"code": 18}` to the control file and the relay executes it, journals the intent
and the outcome, and writes a result file. An accepted control instruction is not
proof that the application acted on it — check the guest's screen.

## 5b. Transfer steps — qualified in Telecom 004

Telecom 002 mapped this surface, Telecom 003 measured where it stopped, and
[Telecom 004](deskmate-telecom-004.md) completed it: the sender's row streamed the
whole 64-byte source unframed and the receiver wrote it. The steps below are the
sequence 004 executed. Two placement rules matter more than any dialog step:

- **The send row must be reached.** On the caller, a second row after `Call`
executes; on the answerer, a row after `Wait` does not, so put the send row on the
caller or give the answerer a single `Transfer` row with no `Wait`.
- **The receive row must own the port before the data arrives.** A single receive
row, first in its list, is already open when the modem's answer text arrives; a
receive row after `Wait` was not observed to run.

A transfer started this way is real but carries a prefix: the modem's own
`RING`/`CONNECT 300` result text is delivered after the receive row opens, so the
destination is that text followed by the payload. Report a payload match at the
measured offset, not a whole-file match, unless a later campaign removes it.
Read [the 004 report](deskmate-telecom-004.md) before quoting any byte as protocol.

[Telecom 005](deskmate-telecom-005.md) adds three bounds. The reverse `0x06` does
not depend on the third payload byte: replacing `0x1b` with `0x41` left it in
place at a comparable interval, one stream byte earlier. Its trigger is still
unknown and it is not an established acknowledgment. The tested pointer clicks
did not open the native `Commands` menu — not on the Autolog menu bar and not on
the online terminal — so a receive row could not be started after the connection
event by those routes; with no row the answerer stays in Autolog, and with a
`Wait` row it is `Processing` and then returns to Autolog. A 128-byte source's
stream ended at its first `0x1a`: 96 bytes crossed, the receiver wrote the 95
bytes before that value, and the `0x1a` itself was not written. The stop is
consistent with a text-mode end-of-file boundary, but one occurrence does not
prove causation or exclude a coincident boundary; it is not a simple fixed-length
limit.

1. `Transfer file…` is a row in the **Autolog** list, not a terminal command:
   press `F3` then `T`, and the *Transfer File* dialog opens.
2. With the pointer, click the `Filename:` field and type a name, click `Send` or
   `Receive`, click `ASCII` or `Xmodem`, and accept with `OK`. The keyboard moves
   the file list (`B` jumps to `B128.BIN`) and `Tab` reaches the filename field,
   but it does **not** change the radio buttons reliably; the pointer does.
3. The row appears as `"file",S|R,A,<timeout> seconds`. The third field stayed
   `A` in every row this campaign created, even with `Xmodem` visibly selected.
   Its meaning is unresolved; do not read it as ASCII or as XMODEM.
4. Use a **fresh destination name** so the application does not raise
   `OVERWRITE`, and keep the two roles straight: the caller dials, the answerer
   waits, and either one may be the sender.
5. Capture the first protocol exchange before interpreting it. Block size,
   checksum or CRC, acknowledgments, termination and padding come from the wire,
   never from the menu label.

### 5c. Manual transfer, as documented and as it behaves

[Telecom 006](deskmate-telecom-006.md) executed the manual route the manuals
describe, with a written [crosswalk](deskmate-telecom-006-crosswalk.md) of the
wording and pages behind each step. The route itself is real and reachable:

1. Connect and let any autolog row finish; `Alt+C` does nothing while a row is
   `Processing`.
2. Press `Alt+C` on the online terminal to reach the command screen. The session
   stays up. `Options` → `Terminal` (the `Ctrl+T` route is what this laboratory's
   sessions used) returns to the terminal with the session intact.
3. Press `F5`, then `T`, then `Enter`. A bare `Enter` on the highlighted `Transfer
   file` item does not activate it and can open a Save File dialog instead.
4. Fill the dialog: `Filename:`, `Send` or `Receive`, `ASCII` or `Xmodem`, the
   command-field options, and `OK`.

   Capture the command screen after `Alt+C` and again after `F5`, before
   pressing `T`. `Alt+C` is delivered to the terminal, so it is likely to be
   ignored when the terminal is not focused or a row is `Processing`.
   [Telecommunications 008](deskmate-telecom-008.md) reached a station that still
   showed `RING` and `CONNECT 300` where the dialog was expected, and could not
   say which step had failed because no intermediate frame existed — it clicked
   nothing first, and also captured nothing between `Alt+C`, `F5`, `T` and
   `Enter`. The missing click is a procedure difference, not an established
   cause: a later menu step could have failed on its own. Click the terminal area
   before the chord, capture after **each** gesture, and treat a missing dialog at
   the first capture as an unreached state rather than as a protocol observation.
   The capture-bound gate in
   [`tools/telecom_lab/reachability.py`](../../tools/telecom_lab/reachability.py)
   enforces that order and refuses to advance. Hand it a `Capture` (reference,
   session, SHA-256 and size) and a verifier that re-reads the frame; a bare file
   name is refused, and every required finding must be the boolean `True`. Read the
   receipt's `attempted`, `observed`, `confirmed` and `verified` lists as nested
   evidence: `verified` ⊆ `confirmed` ⊆ `observed` ⊆ `attempted`. A step that was
   applied and failed is attempted and refused, never not-attempted, and its capture
   is kept under `failed_observations`. Verification is reported as `not_performed`,
   `rejected`, `failed` or `accepted`; a false finding is refused before the verifier
   runs, so its record does not claim a rejection. `complete` needs verifier
   acceptance; a gate without one reports `completion: structural_only`. An
   observation submitted for another step is kept under its own `submitted_step` in
   `out_of_sequence` and does not credit the expected step with an attempt.
5. On the receiving side, `OK` creates the destination file immediately and then
   opens an `INFORMATION` window — the window the 1991 reference describes at
   p. 120 as the receive display where error messages can be verified. The same
   dialog carries `Timeout:`, default `20` seconds, which the reference defines
   as the interval Telecom waits without sending or receiving a character before
   it closes the file and ends the transfer. Set it longer than the time the
   sender still needs, or arm the receiver last.

The sender's half is qualified. With `Send` + `ASCII` + `Straight ASCII`, the
application shows `ASCII FILE TRANSFER`, the file name, `SENDING RECORDS: <n>`
and `CANCEL`, and the wire carries the source unframed, CR LF intact, with no
modem-result prefix and no terminating `0x1a` — measured byte for byte in five
sessions. A 113-byte file is one record, so a record count is not a byte count.

The receiver's half is now qualified, but only with both dialogs prepared first.
In 006 the destination was created and left at 0 bytes while the receiving UART
accepted every byte: B's `OK` armed the receive 26–34 of its own emulated seconds
before the sender's first byte arrived, against the dialog's default
`Timeout: 20`, and the `INFORMATION` window was gone before that byte. The
receive had ended on the timeout the manual describes. 007 prepared both dialogs,
armed the receiver, and committed the sender within about one guest second: three
sessions delivered the file byte for byte, and a deliberate 35-second delay with
`Timeout: 20` reproduced the empty destination exactly. The repeatable procedure
is [the synchronized activation procedure](deskmate-telecom-007-procedure.md).

Two further limits are measured, not assumed:

- In five attempts across three prepared dialogs, the dialog's `Xmodem` radio
  did not take a selection. Pointer clicks on the label and on the circle,
  `Space` after focus, and `Down` after focusing `ASCII` all left `ASCII`
  selected, while `Receive`, `Send`, the filename and timeout fields and `OK`
  all respond to the same pointer path. Do not record an XMODEM transfer from
  this dialog until the selection is shown to change in a capture, and do not
  conclude from those attempts that the build's manual dialog or its protocol
  support is unavailable or defective.
- The `TELECOM.PDM` this laboratory drives contains XMODEM-specific **message
  strings**: `XMODEM FILE TRANSFER`, `Checksum error`, `Wrong BLK#`,
  `Internal BLK# error`, `Too many tries` and `RECORD# ACKNOWLEDGED: ` beside the
  `ASCII FILE TRANSFER` banner ([Telecommunications 008](deskmate-telecom-008.md)).
  That is all it establishes. It does not establish an operational XMODEM
  implementation, block sequencing, checksum verification, bounded retries,
  reachability through this dialog, or a transfer of any kind; no call site,
  control table or dispatch was decoded for those strings, and the plain 16-bit
  offset search for their labels found nothing. Treat a block-mode reading of
  them as a hypothesis. Static string presence, an implementation finding and a
  working selection are three separate claims and must be reported separately.
- A relay `quit` receipt and a removed `automation.token` are not proof that the
  emulator process exited. 007 recorded one pair that reported `quit` and kept
  running with its ports bound; the shutdown step now waits for the launch
  receipt's pid and records a forced stop if it has to make one, and destinations
  are read only after that. A fresh destination name is still required, because a
  pre-existing file raises `OVERWRITE` before anything is armed.

The manual `Options` → `Transfer file` dialog and the autolog `Commands` →
`Transfer` row are the same dialog, as the 1991 reference's two task entries
imply. Neither route has produced a written destination manually; the autolog
receive row of [Telecom 004](deskmate-telecom-004.md) is still the only path that
wrote payload, and it wrote the modem's result text in front of it.

## 6. Failure signatures

| Symptom | Cause seen in this campaign |
| --- | --- |
| `COM1 has no automation backend` | The configured native port and the emulator's automation port disagree. |
| Telecom opens with "Select Com Port" | The Setup accessory never stored a communications port. |
| Ctrl+E does nothing | The Autolog grid lacks focus, or a modal dialog (Disconnect, Call Progress) is open. |
| A station stays on its Autolog editor | Its Terminal command is disabled until the application has processed a connection; switch it after `CONNECT` appears. |
| A second client times out | The automation endpoint serves one client at a time; keep observation inside the relay. |
| `session_aborted` with lost bytes | The guest's UART dropped bytes before the relay read them; the transfer is unverifiable, so start a new session. |
| `session_aborted` at a write | The destination device only partly queued or rejected the bytes, or did not report acceptance; do not treat the run as a transfer. |
| `baseline_failed` before any traffic | The first read could not establish the taken-counter baseline or queue depth; the runner refuses to start rather than observe from an unknown state, and sends no Autolog or Ctrl-chord input. |
| `preflight refused` with no guest command | A station is not at a verified DOS prompt, is on an unexpected port, is held, or still has queued bytes, so the DOS trial typed nothing. Inspect the screen before considering `--recover-guests`, which aborts a prompt and re-checks but still refuses if it does not return. |
| `setup_failed` with no station state | A station could not be built (automation token, client or attached backend); the runner still writes an incomplete receipt. |
| `initial_action_failed` | Sending the initial Autolog or Ctrl-chord input raised; the run stops before the relay loop and the receipt is marked incomplete. |
| `payload_withheld` in the receipt | The session was aborted, so buffered payload was recorded as undelivered instead of being offered to the failed destination. |
| Payload arrives late, or a plus run reaches the peer | A `+++` run held for the guard interval is payload unless the escape is validated; a healthy `close` forwards anything still held, an aborted one withholds it. |
| A selector has no effect | It was accepted and recorded only (`X`, `M`, `Q`, `S7`, `S10`, ampersand selectors); read the station's `capabilities` block. |
| Pointer calls refuse | `MDIAG` is not resident, or the pointing device was set to none in Setup. |
| No sending activity from a send row behind `Wait` | Observed in 004: when the answerer's `Wait` row completes, no transfer row behind it was seen to run, though interpreter termination is not proven. Move the send row to the caller or remove the `Wait`. |
| A destination is longer than the source and starts with `RING` | The receive row was open when the modem's answer text arrived and wrote that text; the payload starts after it. |
| A single `0x06` arrives from the receiver | Measured after the sender's `0x1b` in both 004 sessions. It is not a chord (none was sent), but its protocol role is unresolved: one occurrence in a 64-byte transfer neither establishes nor excludes per-block behavior, and a once-per-transfer control is not excluded either. Telecom 005 replaced the `0x1b` with `0x41` and the `0x06` persisted at a comparable interval, so an escape-specific trigger is not supported. |
| A transfer stops partway through the source | Telecom 005: the stream ended at the source's first `0x1a` (index 95 of a 128-byte file); 96 bytes crossed and the receiver wrote 95. The stop is consistent with a text-mode end-of-file boundary, but one occurrence does not establish causation or exclude a coincident boundary; it is not a simple fixed-length limit. |
| Tested pointer clicks on `Commands` do nothing | Telecom 005: the pointer opened the Transfer File dialog's fields and radios, but the tested clicks did not open the menu bar, at the Autolog top bar or on the online bottom bar. Do not substitute a chord for a failed menu activation in a P2-style experiment. |
| Typed text is truncated while a row is `Processing` | Observed input loss while a row is executing. A limited application input queue is one unmeasured explanation, not an established cause. Type after the row completes, in small chunks. |
| A manual receive creates its destination and leaves it at 0 bytes | Telecom 006, four sessions: the `INFORMATION` window opens, the receiving UART takes every arriving byte, and nothing is written. The journals put the first payload byte 26–34 receiver-emulated seconds after arming, past the dialog's default `Timeout: 20`; the window had closed before delivery, so the receive was over when the bytes arrived. Look at the `Timeout:` value and the arming order before blaming the receive routine; check the destination in the stopped image before claiming anything. |
| The `INFORMATION` window disappears before any payload arrives | Telecom 006: the selected `Timeout` (dialog default 20 seconds) elapsed while the operator was still naming the sender's file. The manual defines the field as the no-character interval after which Telecom closes the file and ends the transfer. Arm the receiver last, or raise the field, then confirm the window is still open when the first byte crosses. |
| Exactly one byte leaves the receiving station | Telecom 006: `0x0d`, `0x20`, and `0x47` (the first character of a typed `GO6`) were the whole reverse channel in three armed sessions. Each matches a key the session itself pressed at the `INFORMATION` window and crossed 24–26 seconds before any payload, so none answers the sender. The field is not at fault — the text is visibly accepted — and why a dialog keystroke reaches the serial port is unresolved. |
| `Alt+C` does nothing on an online terminal | Telecom 006: it works from an idle online terminal and has no effect while a row is `Processing`, which is the state the earlier campaigns' receive probes ended in. Telecommunications 008 also reached a station that never left the terminal, but it neither focused the terminal first nor captured the intermediate steps, so which step failed there is unidentified. |
| `deskmate-lab launch` raises `TypeError` on `str(Path(registry_dir))` | The installed package predates the default-registry correction merged in PR #276. Verify the installed `lab/launch.py` digest against your base commit and reinstall from reviewed source; see the [launcher identity record](deskmate-telecom-008-launcher-identity.md). Do not fall back to another launcher, and do not attest the release. |

## 7. Shut down

Leave Telecom with File → Exit (Esc) and accept or decline the buffer prompt
deliberately, leave DeskMate the same way, then quit each emulator through its
automation client so NVRAM and configuration are written, and stop any relay
process the session started. Confirm the endpoints are closed before reporting.

## 8. Evidence to keep

Keep the relay receipt (every byte, direction, host timestamp and guest
timestamp as provenance), the frame captures for both stations, the images as
read-only evidence, and the hashes of any file that crossed the link. A guest
timestamp covers one batch and the two guests boot independently, so never
compare timestamps across stations or read sub-batch timing out of them. Publish
only reviewed, eligible screenshots and never the guest images, captured traffic
or commercial program files.
