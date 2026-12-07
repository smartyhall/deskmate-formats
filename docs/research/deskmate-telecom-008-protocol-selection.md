# Protocol-selection investigation record — Telecommunications 008

This record separates three kinds of evidence that are easy to blur when asking
why a dialog will not accept a selection: what a resource defines, what the
implementation contains, and what the application was observed to do. Only the
second kind was obtained in this checkpoint. The question itself is unchanged
from [Telecommunications 007](deskmate-telecom-007.md): in five attempts across
three prepared dialogs, the manual `Transfer File` dialog's `Xmodem` radio
accepted focus but never took the selection, while `Receive`, `Send`, the
filename field, the timeout field and `OK` all responded to the same pointer
path.

## 1. The question, stated precisely

In the manual `Transfer File` dialog of this build, does a gesture exist that
changes the selected protocol from `ASCII` to `Xmodem`? Two failures are
possible and must not be conflated:

- **the selection is refused** — the control is present and interactive but the
  application declines to change its value;
- **the protocol is unavailable** — no XMODEM implementation exists for this
  dialog, so no selection could take effect.

007 explicitly left both open. This checkpoint narrows the second: an XMODEM
implementation is present in the binary. It does not narrow the first, because
no dialog gesture was executed in a dialog.

## 2. Evidence classes used here

| Class | Definition | What it can support |
| --- | --- | --- |
| Resource definition | A control's declared type, geometry and flags in the dialog's resource structure | That a control is declared, and how it is declared |
| Static implementation observation | Code or data present in the analyzed binary | That a capability or message exists in this build |
| Native behavioral observation | An application state measured on a running station | That a gesture did or did not change the application |

A resource claim cannot be inferred from a string, and a behavioral claim cannot
be inferred from a string or a resource either. Only class 3 settles whether a
gesture works.

## 3. Static implementation observation (obtained)

The analyzed artifact is the `TELECOM.PDM` extracted read-only from this
campaign's own disposable derivative of the 007 station image: 35,661 bytes,
SHA-256 `492015d6d2bc51de123d61636cc97aacf4e78efd8576c23c3c2eab8061fb34b5`,
MZ with a 512-byte header, a 35,149-byte load image, 13 relocations, entry
`CS:IP` `0x0717:0x0000`.

The string table carries a message set specific to a block-oriented protocol
with per-block verification and bounded retries: `XMODEM FILE TRANSFER`,
`Checksum error`, `Wrong BLK#`, `Internal BLK# error`, `Too many tries`,
`RECORD# ACKNOWLEDGED: ` and `EXPECTING RECORD#: `, alongside the separate
`ASCII FILE TRANSFER` banner and the `Xmodem` dialog label.

**This supports exactly one statement:** this build contains an XMODEM transfer
mode with its own banner, block numbering, checksum-failure, sequence-error and
retry-exhaustion messages. It does **not** support any statement about the
manual dialog's control, its enablement, or its reachability.

## 4. Resource definition (not obtained)

No control table or form descriptor was decoded for the `Transfer File` dialog.
The attempt made and its bound:

- The load image was searched for 16-bit little-endian references to the image
  offsets of `XMODEM FILE TRANSFER`, `ASCII FILE TRANSFER`, `Xmodem`, `ASCII`,
  `Checksum error` and `Wrong BLK#`. No reference was found for any of them, so
  the labels are not addressed by a plain 16-bit offset in the load image.
- The area preceding the ordered string block contains structures that look like
  a control table (repeated short records carrying coordinate-like words and
  trailing words), but the field layout was not established, and it is not
  reported as a control table.

**A bounded negative is not a finding about enablement.** The search failed to
find the encoding rather than finding an absent or disabled control. Reading it
as "the radio is disabled in the resource" would be exactly the inference this
record exists to prevent.

The reusable path for this step is the model already documented for Calendar
dialogs: a form descriptor plus an N-entry control table passed to a DMCSR
selector ([Calendar dialog identity](calendar-dialog-identity.md)). `TELECOM.PDM`
imports `DMCSR` by name in the same string block, so the same mechanism is
plausible here, but plausibility is not evidence and no DMCSR selector call was
resolved for this dialog.

## 5. Native behavioral observation (not obtained)

One paired session (`r1`) ran on two fresh disposable stations. It verified
cold-boot prompts, `MDIAG` residency and an advancing pointer on both, built a
`Call` row and a `Wait` row, and established a carrier (`dial`, `RING`,
`CONNECT 300`, one `connection` event, 29 `data` events of modem result text).

The `Transfer File` dialog did not open. The first capture after the intended
`Alt+C`, `F5`, `T`, `Enter` sequence shows the online terminal still displayed.
No protocol gesture was therefore executed, no prepared dialog was captured, and
nothing about the selector was measured.

The cause is a harness deviation from 007's working sequence: 007 clicks the
terminal area at (228, 118) on each station before sending `Ctrl+E`, and captures
the command screen after `Alt+C` before pressing `F5`. This harness did neither.
The individual dialog steps were not captured, so which step first failed is not
known from this run; only the absence of the dialog at the first observation is.

## 6. What each possible outcome would require

| Hypothesis | Evidence that would settle it | Status |
| --- | --- | --- |
| The control is declared disabled or fixed in the resource | A decoded control-table entry for the protocol group with its flag word, checked against a second dialog whose radios do select | not obtained |
| The application refuses the change at run time | A capture of the control taking focus and reverting, plus the code path that validates the choice | not obtained |
| The pointer hit region is elsewhere | A gesture that changes the selection, or a systematic hit map of the group | not attempted; 007 clicked the label, the circle edge and the circle centre |
| The keyboard route is required | A Tab/arrow/Space sequence that changes the selection, with the focus order captured per hop | not attempted |
| A dialog field gates the choice | The choice becoming selectable after varying direction, filename, timeout or communications parameters, one variable at a time | not attempted |
| No gesture exists on this dialog | Every justified route exhausted with captures, and the Autolog transfer form's separate dialog tested | not attempted |

## 7. Justified next gesture set

The following is bounded and derived from evidence rather than repetition of
007's five attempts. It is ordered by cost:

1. **Establish reachability first.** Focus the terminal, `Alt+C`, capture the
   command screen, `F5`, capture, `T`, capture, `Enter`, capture. A dialog that
   is never reached makes every later gesture meaningless, and this run shows
   that is a live failure mode.
2. **A radio-class control.** Before touching the protocol group, change one of
   the three text-option radios (`Add line feed`, `Strip line feed`,
   `Straight ASCII`) by pointer and capture. If those radios take a selection,
   the pointer path works on radios in this dialog and the protocol group is
   specific; if they do not, the radio class itself is the subject.
3. **Keyboard traversal.** Capture the focus position after each `Tab` from the
   dialog's first control, then use the arrow and `Space` keys only once the
   focus indicator is visibly inside the protocol group.
4. **One variable at a time.** Only after 1–3, vary a single dialog field that
   could gate the choice, capturing before and after each change.

None of these was executed in this checkpoint, so none of them may be reported
as a result.

## 8. Coordination with Archival Research 007

The findings above are recorded here as durable repository evidence rather than
relayed through a conversation. What Archival Research 007 can rely on is
limited to section 3: this build carries XMODEM-specific messages. What it
cannot rely on: any claim that the manual dialog offers, enables or dispatches
XMODEM, or that a selection is possible. Section 5 measured nothing.
