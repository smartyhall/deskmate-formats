# Synchronized manual transfer procedure

A bounded, repeatable way to run one manual DeskMate Telecom file transfer
between two emulated stations without letting the receiver's inactivity timeout
expire before the sender is activated. It is the procedure
[Telecommunications 007](deskmate-telecom-007.md) used, and it replaces the
one-dialog-at-a-time arming that made the receive leg of
[Telecommunications 006](deskmate-telecom-006.md) close before any payload
arrived.

The method is: prepare both stations' `Transfer File` dialogs, hold them, arm the
receiver, and only then commit the sender.

## 1. Preconditions

- Two campaign-owned stations, each with its own image, NVRAM, automation token
  and loopback port; a paired virtual-modem relay
  ([runbook](deskmate-telecom-runbook.md) sections 1–2 and 5).
- A verified mouse-ready cold boot on both: `MDIAG` resident and the pointer
  actually advancing before any dialog is touched.
- A fresh destination name. A pre-existing file raises `OVERWRITE` before
  anything is armed.
- One `Call` row on the caller and one `Wait` row on the answerer, both lists
  visible and unfocused by any modal dialog.

## 2. Connect and confirm idle

1. Start the relay, focus each Autolog list, execute the answerer's `Wait` row,
   then the caller's `Call` row (Ctrl+E on each).
2. Wait for the relay's `connection` event and for the answerer's row to finish.
3. Capture both stations and **read the status line**. `Alt+C` does nothing
   while a row is `Processing`; typing while it is `Processing` goes to the
   terminal, and in a terminal every keystroke is transmitted. In
   Telecommunications 007 a session that prepared 35 receiver-emulated seconds
   after the connection event found the answerer still `Processing`, and the
   whole dialog script was transmitted to the peer as data. Treat an idle
   capture (`On Line`, no `Processing ...`) as the gate for step 3.

## 3. Prepare the receiver (do not press OK)

1. `Alt+C` to the command screen, then `F5`, `T`, `Enter` to open
   `Transfer File`. The reliable keyboard route established in 006 is the
   mnemonic `T`, not a bare `Enter` on the highlighted item.
2. Click the `Filename:` field, `End`, clear it with Backspace, and type the
   fresh destination name.
3. Click `Receive`, then the protocol (`ASCII` or `Xmodem`).
4. For ASCII, leave `Straight ASCII transfer` set unless the experiment varies
   a text option.
5. Click the `Timeout:` field, clear it, and type the selected value (60 was
   used for ordinary transfers, 20 for the timeout control). Confirm the field
   shows the requested value in the capture; the field is small and a missed
   click leaves the default 20.
6. Optionally type the documented `Command to start transfer` and set
   `Add carriage return`.
7. **Capture and stop.** The receive has not started: its inactivity timer runs
   from `OK`.

Measured dialog geometry at 640×480 on this build (not protocol):

| Control | Point |
| --- | --- |
| Filename field | (410, 128) |
| Send / Receive | (300, 220) / (300, 239) |
| ASCII / Xmodem | (412, 220) / (412, 239) |
| Add line feed / Strip line feed / Straight ASCII | (160, 274) / (160, 294) / (160, 314) |
| Command to start transfer / Add carriage return | (430, 351) / (296, 367) |
| Timeout field | (312, 400) |
| OK / Cancel | (265, 437) / (355, 437) |

## 4. Prepare the sender (do not press OK)

Repeat step 3 on the sending station with its source file, `Send`, and the same
protocol. For ASCII the sender's `Timeout:` box is inactive. Capture and stop.

## 5. Hold and verify

Capture both prepared dialogs before committing either side. Both stations stay
in their modal dialogs; nothing is armed, no timer is running, and no byte has
been sent. This is the point at which the operator, or a reviewing script, can
confirm names, direction, protocol, text options and timeout from the pixels
rather than from the script's intentions.

## 6. Arm the receiver

Click `OK` on the receiver. It creates the destination immediately and opens the
`INFORMATION` window. Capture it. For `Xmodem` this is also when the receiver
begins its initiation bytes, so the arm-to-send interval is bounded by the
protocol's retry window, not by the ASCII timeout.

The capture taken immediately after the click can still show the dialog: the
emulated screen lags the accepted input by a frame. Do not treat that single
frame as a failed activation; the next capture, or the first wire byte, decides.

## 7. Activate the sender immediately

Press `Enter` in the prepared sender dialog, or click `OK` if the application
does not accept `Enter`. On this build `Enter` activates `OK` and is much
faster: a pointer activation costs about 5.6 receiver-emulated seconds when the
pointer has to travel to the button, while a keyboard activation cost about
1.1 s in the measured repetition.

Measured, in the receiver's own emulated clock:

| Session | Activation | Receiver armed at | First payload byte | Arming to first byte |
| --- | --- | --- | --- | --- |
| B1 | pointer `OK` | 243.301 s | 250.117–250.173 s | 6.82 s |
| B2 | `Enter` | 253.779 s | 254.859–254.918 s | 1.17–1.23 s |

"Armed at" is the first receiver observation after the activating click, not the
click's intent: the relay's observation loop is paused for the duration of a
pointer gesture, so the sample before the click does not bound the arming
instant.

## 8. Confirm delivery and completion

- Capture during delivery and check that the `INFORMATION` window holds the
  incoming text. A window that is already gone means the receive ended first.
- Watch the receiver past the selected timeout. With `Straight ASCII` and no
  in-band `0x1a`, the transfer ends when the no-character interval expires: in
  Telecommunications 007 the window was still present 55.6 s after the last byte
  and gone by 64.9 s, against `Timeout: 60`.
- Then shut both emulators down through their sockets, confirm each process has
  actually exited, and only then read the destination from the stopped image.
  A quit receipt and a removed token are not proof of process exit; in 007 one
  pair reported `quit` and kept running, so the shutdown step now waits for the
  recorded pid and records a forced stop if it has to make one.

## 9. What the procedure does not establish

UART `taken` counts bytes removed from the destination's input queue; it does
not show which routine consumed them. Wire bytes, window contents, persisted
destination bytes and protocol completion are separate observations and must be
reported separately. The two guests are independently clocked: every interval
here is per station, and no timestamp from one guest is compared with one from
the other.
