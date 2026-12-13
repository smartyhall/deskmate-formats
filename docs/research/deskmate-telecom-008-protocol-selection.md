# Protocol-selection investigation record — Telecommunications 008

This record separates three kinds of evidence that are easy to blur when asking why a
dialog will not accept a selection: what a resource defines, what the implementation
contains, and what the application was observed to do. **Only the third can settle the
question, and this campaign obtained none of it.** The first is a bounded negative, and
the second is, so far, string presence with an unresolved code path.

The question is unchanged from [Telecommunications 007](deskmate-telecom-007.md): in
five attempts across three prepared dialogs, the manual `Transfer File` dialog's
`Xmodem` radio accepted focus but never took the selection, while `Receive`, `Send`, the
filename field, the timeout field and `OK` all responded to the same pointer path.

This record was corrected on 2026-12-08. The earlier version described an XMODEM
implementation as established from string presence; it is not, and §3 now says so.

## 1. The question, stated precisely

In the manual `Transfer File` dialog of this build, does a gesture exist that changes
the selected protocol from `ASCII` to `Xmodem`? Two failures are possible and must not
be conflated:

- **the selection is refused** — the control is present and interactive but the
  application declines to change its value;
- **the protocol is unavailable** — no XMODEM path exists for this dialog, so no
  selection could take effect.

007 explicitly left both open. This campaign narrows neither: string presence below
does not establish that the second failure is excluded, because a message set without a
resolved call site is not a reachable protocol.

## 2. Evidence classes used here

| Class | Definition | What it can support | Status here |
| --- | --- | --- | --- |
| Resource definition | A control's declared type, geometry and flags in the dialog's resource structure | That a control is declared, and how | not obtained; bounded negative in §5 |
| String presence | Text in the analyzed binary's data | That the text is in this build | established in §3 |
| Static implementation finding | A resolved caller, code path or dispatch for that text | That a capability exists in this build's code | **not obtained** |
| Native behavioral observation | An application state measured on a running station | That a gesture did or did not change the application | preparation and connection only; nothing about the selector |

A resource claim cannot be inferred from a string, an implementation claim cannot be
inferred from a string, and a behavioral claim cannot be inferred from either. Only the
last class settles whether a gesture works.

## 3. Established: the build carries XMODEM-specific message strings

The analyzed artifact is the `TELECOM.PDM` extracted read-only from this campaign's own
disposable derivative of the 007 station image: 35,661 bytes, SHA-256
`492015d6d2bc51de123d61636cc97aacf4e78efd8576c23c3c2eab8061fb34b5`, MZ with a
512-byte header, a 35,149-byte load image, 13 relocations, entry `CS:IP` `0x0717:0x0000`.

The string table carries `XMODEM FILE TRANSFER`, `Checksum error`, `Wrong BLK#`,
`Internal BLK# error`, `Too many tries`, `RECORD# ACKNOWLEDGED: ` and
`EXPECTING RECORD#: `, alongside the separate `ASCII FILE TRANSFER` banner and the
`Xmodem` dialog label.

**This supports exactly one statement:** those strings are present in this build.

It does **not** support an operational XMODEM implementation, block sequencing,
checksum verification, bounded retry behaviour, reachability through the manual dialog,
or any successful binary transfer. Each of those needs code that was not resolved here.

**Hypothesis (not finding).** The message set — a distinct banner, block-number errors,
a retry-exhaustion text and per-record display texts — is most economically explained by
a block-oriented transfer mode implemented beside the character-mode one. Confirming it
requires a resolved call site for the banner, a control-table entry that selects that
path, or a wire observation of a block exchange. None exists in this record.

## 4. What would turn the hypothesis into a finding

The qualified static path, in order of cost:

1. Import the binary with [`tools/ghidra/ghidra_dos_import.py`](../../tools/ghidra/ghidra_dos_import.py)
   and the pinned profile `ops/toolchains/ghidra-12.2.json`, then locate the data at the
   banner's image offset and follow its references. A DOS MZ program of this era may
   address data through a segment-relative encoding the plain 16-bit scan in §5 cannot
   see, which is exactly why the scan failed.
2. Walk from the `Xmodem` label to the code that consumes the dialog's selection, and
   from there to the transfer entry point. A dispatch table beside the string block is
   the likely shape; the module names `DMCSR`, `DMSPELL`, `DMGUF` and `PRGUF` in the
   same block are consistent with a resource-loading convention, not a dispatch
   mechanism in themselves.
3. Compare with the ASCII path: the two banners should be reached from the same
   selection logic if the dialog can choose between them. A one-way path — ASCII
   reachable, XMODEM unreachable — would be a concrete implementation finding.

Do not substitute more string searching for any of these: the labels were already
located, and their pointer encoding is what is unresolved.

## 5. Resource definition: not obtained, with a bounded negative

No control table or form descriptor was decoded for the `Transfer File` dialog.

- The load image was searched for 16-bit little-endian references to the image offsets
  of `XMODEM FILE TRANSFER`, `ASCII FILE TRANSFER`, `Xmodem`, `ASCII`, `Checksum error`
  and `Wrong BLK#`. No reference was found for any of them, so the labels are not
  addressed by a plain 16-bit offset in the load image.
- The area preceding the ordered string block contains structures that look like a
  control table (repeated short records carrying coordinate-like words and trailing
  words), but the field layout was not established, and it is **not** reported as a
  control table.

**A bounded negative is not a finding about enablement.** The search failed to find the
encoding rather than finding an absent or disabled control. Reading it as "the radio is
disabled in the resource" would be exactly the inference this record exists to prevent.

The reusable path for this step is the model documented for Calendar dialogs: a form
descriptor plus an N-entry control table passed to a DMCSR selector
([Calendar dialog identity](calendar-dialog-identity.md)). `TELECOM.PDM` imports
`DMCSR` by name in the same string block, so the same mechanism is plausible here, but
plausibility is not evidence and no DMCSR selector call was resolved for this dialog.

## 6. Native behavioral observation: connection only

One paired session (`r1`) ran on two fresh disposable stations. It verified cold-boot
prompts, `MDIAG` residency and an advancing pointer on both, built a `Call` row and a
`Wait` row, and established a carrier (`dial`, `RING`, `CONNECT 300`, one `connection`
event, 29 `data` events of modem result text).

The `Transfer File` dialog did not open. The first capture after the intended `Alt+C`,
`F5`, `T`, `Enter` sequence shows the online terminal still displayed. No protocol
gesture was executed, no prepared dialog was captured, and nothing about the selector
was measured.

The cause is a harness deviation from 007's working sequence: 007 clicks the terminal
area at (228, 118) on each station before sending `Ctrl+E`, and captures the command
screen after `Alt+C` before pressing `F5`. This harness did neither, and took no frame
between the individual steps. **Which step first failed is not known from this run**;
a later menu step could have failed on its own, and only the absence of the dialog at
the first observation is established.

## 7. Reachability first: the design this record now requires

The route is expressed as data in
[`tools/telecom_lab/reachability.py`](../../tools/telecom_lab/reachability.py) and
enforced by the generic gate in
[`deskmate_formats.telecom.reachability`](../../src/deskmate_formats/telecom/reachability.py).
Requirements, and how each is met:

| Requirement | Mechanism |
| --- | --- |
| Verify initial state and mouse readiness | `prompt` requires `prompt`; `mouse` requires `mdiag_resident`, `pointer_advanced` and `two_pointer_samples` from a capture, before any dialog work |
| Use the previously qualified terminal-focus sequence | the focus click at (228, 118) is its own step, before the chord, and the chord step requires the session still online |
| Capture the state after each significant gesture | every step declares the capture it needs; a bare reference is refused, and verification is reported as `not_performed`, `rejected`, `failed` or `accepted` |
| Require real observations | every required finding must be exactly the boolean `True`; `"false"`, `1` and other truthy substitutes are refused |
| Verify the command screen before proceeding | the next step cannot be confirmed until `command_screen` is true in a capture |
| Verify the actual dialog before protocol selection | the `dialog` step requires the filename field, both directions and both protocol labels to be visible |
| Refuse to advance when a state is not established | a refusal is terminal, its capture is kept with `established: false`, and the gate names what was missing |
| Distinguish structural progress from qualified evidence | `complete` requires verifier acceptance; a verifier-less gate reports `completion: structural_only` and `established: false` on every record |
| Preserve evidence submitted for the wrong step | it is kept under its own `submitted_step`, `submitted_capture` and `submitted_findings` in `out_of_sequence`, and it does not count as an attempt at the expected step |

These are offline checks of the harness. None of them is native qualification of a
protocol, a dialog or a gesture.

The ordering matters more than any single click: the earlier harness applied a
sequence and inspected only the end, which is why one missing state became an
unattributable failure. A session that stops at the `dialog` step establishes
reachability and nothing more; one that reaches `protocol-selection` and cannot confirm
`xmodem_selected` establishes that this gesture set left the selection on `ASCII`,
which is still not a finding about the application's implementation.

## 8. Justified gesture set, unchanged in content and now ordered

The gestures below remain the bounded set derived from evidence rather than a
repetition of 007's five attempts. None was executed in this checkpoint.

1. **Reachability**, through the gate above, with a capture per step.
2. **A radio-class control.** Before the protocol group, change one of the three
   text-option radios (`Add line feed`, `Strip line feed`, `Straight ASCII`) by pointer
   and capture. If those radios take a selection, the pointer path works on radios in
   this dialog and the protocol group is specific; if they do not, the radio class is
   the subject.
3. **Keyboard traversal.** Capture the focus position after each `Tab` from the dialog's
   first control, then use arrow and `Space` only once the focus indicator is visibly
   inside the protocol group.
4. **One variable at a time.** Only after 1–3, vary a single dialog field that could gate
   the choice, capturing before and after each change.

## 9. What each possible outcome would require

| Hypothesis | Evidence that would settle it | Status |
| --- | --- | --- |
| The control is declared disabled or fixed in the resource | A decoded control-table entry for the protocol group with its flag word, checked against a second dialog whose radios do select | not obtained |
| The application refuses the change at run time | A capture of the control taking focus and reverting, plus the code path that validates the choice | not obtained |
| The pointer hit region is elsewhere | A gesture that changes the selection, or a systematic hit map of the group | not attempted; 007 clicked the label, the circle edge and the circle centre |
| The keyboard route is required | A Tab/arrow/Space sequence that changes the selection, with the focus order captured per hop | not attempted |
| A dialog field gates the choice | The choice becoming selectable after varying direction, filename, timeout or communications parameters, one variable at a time | not attempted |
| The protocol is not reachable from this dialog | A resolved call site proving the dialog cannot select it, or every justified route exhausted in captures plus the Autolog form tested | not attempted |

Note the last row: string presence (§3) is not evidence for or against any of these
rows. It says what text exists in the build, not what the dialog can do.

## 10. Coordination with Archival Research 007

The findings above are recorded here as durable repository evidence rather than relayed
through a conversation. What Archival Research 007 can rely on is limited to §3: this
build's `TELECOM.PDM` contains XMODEM-specific message strings, with the digest and
offsets given there. What it cannot rely on: any claim that an XMODEM mode is
implemented, that the manual dialog offers, enables or dispatches XMODEM, or that a
selection is possible. §6 measured nothing about the selector.
