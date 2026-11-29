# Paired DeskMate Telecom runbook

A practical procedure for bringing two emulated DeskMate stations into a native
Telecom session on one host. It assumes the laboratory, authorization and
evidence rules in [AGENTS.md](../../AGENTS.md) and the automation conventions in
the [graphical automation runbook](graphical-automation-runbook.md). Read the
[Telecom 001 report](deskmate-telecom-001.md) for what the procedure established.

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

Start each emulator visibly, with its own endpoint, and remove any stale
`automation.token` first so a new one is issued:

```
python tools/86box_launch.py --machine <station-a> --port 8761 --seed 21
python tools/86box_launch.py --machine <station-b> --port 8762 --seed 22
```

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
| `setup_failed` with no station state | A station could not be built (automation token, client or attached backend); the runner still writes an incomplete receipt. |
| `initial_action_failed` | Sending the initial Autolog or Ctrl-chord input raised; the run stops before the relay loop and the receipt is marked incomplete. |
| `payload_withheld` in the receipt | The session was aborted, so buffered payload was recorded as undelivered instead of being offered to the failed destination. |
| Payload arrives late, or a plus run reaches the peer | A `+++` run held for the guard interval is payload unless the escape is validated; a healthy `close` forwards anything still held, an aborted one withholds it. |
| A selector has no effect | It was accepted and recorded only (`X`, `M`, `Q`, `S7`, `S10`, ampersand selectors); read the station's `capabilities` block. |
| Pointer calls refuse | `MDIAG` is not resident, or the pointing device was set to none in Setup. |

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
