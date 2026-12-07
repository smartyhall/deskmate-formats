# Telecommunications 008 — native XMODEM selection and binary transfer qualification

This campaign continues [Telecommunications 007](deskmate-telecom-007.md) toward
the one cell that campaign could not reach: a native XMODEM transfer between two
DeskMate stations. 007 established that a synchronized preparation of both
manual `Transfer File` dialogs makes an ASCII transfer reliable, and that five
attempted `Xmodem` selection gestures left `ASCII` selected.  Neither of those
results is re-derived here.

This checkpoint answers a narrower question than the campaign intends, and the
report is written to that boundary. It establishes, from the binary under test,
that this build contains a block-oriented XMODEM implementation with its own
error and acknowledgment messages. It does **not** establish that the manual
dialog can select that implementation, and it produces no XMODEM exchange,
because the one native session run here never opened the dialog to try.

## 1. What this checkpoint tested

1. Whether the protocol selector's behaviour can be bounded by static evidence
   from the exact `TELECOM.PDM` the 007 dialogs were driven in (Phase A).
2. Whether a bounded gesture set, justified by 007's measured geometry, can move
   the protocol selection off `ASCII` (Phase B).

## 2. Established findings

### 2.1 The build carries an XMODEM implementation

The campaign extracted the `TELECOM.PDM` it inspected, read-only, from its own
disposable derivative of the 007 station image. The artifact under analysis is
35,661 bytes, SHA-256
`492015d6d2bc51de123d61636cc97aacf4e78efd8576c23c3c2eab8061fb34b5`, an MZ
executable with a 512-byte header, a 35,149-byte load image, 13 relocations and
entry `CS:IP` `0x0717:0x0000`.

Its string table contains a message set that a block protocol needs and a
character-mode transfer does not:

| Label in the string table | Why it matters |
| --- | --- |
| `XMODEM FILE TRANSFER` | A second transfer banner, distinct from `ASCII FILE TRANSFER` in the same table |
| `Checksum error` | Per-block verification failure message |
| `Wrong BLK#` | Block sequence-number mismatch message |
| `Internal BLK# error` | Block-number bookkeeping failure message |
| `Too many tries` | Bounded retry exhaustion message |
| `RECORD# ACKNOWLEDGED: ` | Per-block acknowledgment display |
| `EXPECTING RECORD#: ` | Per-block receive display |
| `Xmodem` | The protocol label shown in the dialog |

**Classification: a static implementation observation.** It shows that an
XMODEM implementation with block numbers, checksums and bounded retries is
present in this build, and that the application has a distinct XMODEM transfer
mode to display. It shows nothing about whether the manual dialog exposes it,
whether it is enabled, or whether a selection can be made. It is not a
behavioral observation and it is not a substitute for one.

### 2.2 Two transfer forms exist, with different command fields

The string table is alphabetical up to the `Xmodem` label and then becomes an
unordered second block containing `Command to start transfer:`, `Timeout
action:`, `Stop Auto Log`, `Continue`, `Transfer...`, `Transfer`, `Autolog...`
and the module names `DMCSR`, `DMSPELL`, `DMGUF`, `PRGUF`. The manual dialog's
own label, `Command to start transfer` (no colon), sits in the ordered block.

That is consistent with two separately defined forms: the manual `Transfer File`
dialog and an Autolog transfer form that carries a `Timeout action:` field the
manual dialog does not have. **This distinguishes two resource definitions; it
does not establish anything about their control flags.**

### 2.3 The pointer encoding of those labels was not resolved

A 16-bit little-endian search of the load image for the image offsets of the
XMODEM banner, the ASCII banner, both protocol labels and the two block-error
messages found no references. The labels are therefore not addressed by a plain
16-bit offset in the load image.

This is a **bounded negative**: it says the encoding I searched for is not the
one used. It does not say the controls are disabled, and it must not be read as
resource-level proof of anything. Resolving the pointer encoding is the concrete
next step in Phase A and is recorded in
[the protocol-selection record](deskmate-telecom-008-protocol-selection.md).

## 3. Phase B — the native session, and why it produced no selection result

One paired session (`r1`) ran on two fresh disposable stations. Its preparation
performance was as intended:

- both stations cold-booted to `C:\>` and ran `MDIAG 1.00` to residency, and the
  pointer was verified advancing (`ticks_delta` 2 on each, `moved_ticks` 2 and 3,
  resident sample at address 33470) before any dialog was touched;
- a `Call` row on A and a `Wait` row on B were built through the native menus;
- the relay recorded `dial`, `RING` to B, `CONNECT 300` to both and one
  `connection` event, then 29 `data` events carrying the modem's own result
  text.

**No `Transfer File` dialog was ever opened.** The first capture after the
intended `Alt+C`, `F5`, `T`, `Enter` sequence shows the station still on its
online terminal (`RING`, `CONNECT 300`, `Commands Alt+C`, `On Line`). Because no
dialog was present, none of the intended protocol gestures were executed, and
this session carries no evidence for or against the selector.

The cause is in this campaign's harness, not in the application. 007's working
`connect()` clicks the terminal area at (228, 118) on each station before
sending `Ctrl+E`, and its `open_dialog()` captures the command screen before
pressing `F5`. This harness sent `Ctrl+E` and then `Alt+C` without focusing the
terminal first, and captured nothing between the individual dialog steps. So the
honest statement is: the dialog was absent at the first observation, and I
cannot say from this run which step failed. It is a procedure deviation, and the
five 007 gestures are not re-run here as if they were a new result.

## 4. Cells

| Cell | State | Basis |
| --- | --- | --- |
| A XMODEM implementation present | **established (static)** | section 2.1 |
| B1 protocol selection by gesture | **not obtained** | dialog never opened; section 3 |
| C1 one controlled XMODEM block | **not attempted** | needs B1 |
| C2 binary transparency | **not attempted** | needs C1 |
| C3 non-block-aligned payload | **not attempted** | needs C1 |
| C4 corruption and retransmission | **not attempted** | needs C1 |
| B4a embedded `0x1a` | **not attempted** | carried over from 007 |
| B4b printable-byte control | **not attempted** | carried over from 007 |
| B4c CR/LF options | **not attempted** | carried over from 007 |
| B4d EOF versus inactivity | **not attempted** | carried over from 007 |
| D readiness command | **not attempted** | carried over from 007 |
| E S1 stream | **not attempted** | carried over from 007 |

The machine-readable matrix with its evidence locators is
[deskmate-telecom-008-matrix.json](deskmate-telecom-008-matrix.json).

## 5. Operational findings

### 5.1 The registry-managed launcher cannot start an instance

`deskmate-lab launch` raised `TypeError` inside `launch.py` at
`"--lab-registry", str(Path(registry_dir))` because `registry_dir` is `None`;
the registry directory the CLI resolved for every other subcommand is not
propagated into the launch path. The exception is raised **after** the instance
has been marked `starting`, so the instance can no longer be launched (only
`reserved` is accepted), and the reservation can only be closed with an
attestation.

This consumed two reservations in this campaign. I did not patch the installed
package: it is a site-packages installation outside this repository, the fix is
a reviewed code change in its own campaign, and the assignment's launcher
requirement is met by recording the defect rather than working around it
silently. The stations were started instead with `tools/86box_launch.py`, which
the [runbook](deskmate-telecom-runbook.md) documents for a machine the campaign
already owns; ownership stayed with the reservation throughout.

### 5.2 Two releases used an operator attestation

Both releases recorded `--attest-stopped`. The basis for each was positive, not
assumed: `tasklist` showed no `86Box.exe` on the host, `status` reported
`pid: null`, `launched_at: null` and `has_process: false`, and for the second
release both stations had quit through their sockets with `ok` receipts, removed
tokens and recorded pids 7740 and 8680 confirmed exited.

The [concurrent laboratory 004 review](concurrent-emulator-laboratory-004.md#12-second-review-correction-2026-12-04)
records that an attestation is an operator-authorized exception and not an
agent's standing power. **This checkpoint asks the operator to review both
attestations.** Holding the reservation instead would have kept two of the
host's three instance slots idle with no process behind them.

## 6. Evidence

Campaign evidence is private and outside Git, in the laboratory's private
evidence tree for this campaign. Paths are given by role, not as host locators:

- `station-a/`, `station-b/`: the two disposable derivatives, their images,
  NVRAM, per-station configuration, launch receipts and automation tokens.
- `setup8.py`, `launch8.py`: the scripts that built and started them, with the
  image and configuration digests recorded in `setup.json`.
- `receipts/boot-r1.json`: prompts, `AUTOEXEC.BAT`, `MDIAG` residency and the
  pointer qualification for both stations.
- `receipts/session-r1.log`: the relay's JSONL journal for the session, with
  every `observed`, `data`, `connection` and control event.
- `receipts/steps-r1.json`: each control command with the relay's result.
- `receipts/quit-r1.json`: the shutdown dispositions, including the pid checks.
- `captures/r1/`: the periodic and named captures, including both idle screens
  and the frames that show the terminal still open where a dialog was expected.
- `work/TELECOM.PDM`: the extracted binary analysed in section 2, read-only from
  the campaign's own station image.

**Visual exemplars: not applicable for the intended subject.** The campaign's
principal intended finding would be a prepared dialog with a changed protocol
selection. That state does not exist in this checkpoint: the frames show a
terminal where the dialog was expected. Publishing a frame of the terminal would
illustrate the harness defect, not the protocol surface, so no image is
published. The 007 exemplars remain the authoritative visual record of the
dialog.

**Eligible specimens: none.** No synthetic input was transferred and no native
output was produced, so this checkpoint adds no fixture. `TELECOM.PDM` is a
commercial binary and stays outside Git; only short UI labels are quoted above
as evidence.

## 7. Reproduction

1. Build two disposable stations from the 007 stations as in the private
   `setup8.py`, with new machine UUIDs and their own relay ports.
2. Start them. **Do not** rely on `deskmate-lab launch` until the
   `registry_dir` defect is fixed; use the documented direct launcher.
3. Cold boot both, run `MDIAG`, and confirm the pointer advances before touching
   a dialog.
4. Connect with the paired relay, then **click the terminal area on each station
   before sending `Ctrl+E`**, as 007's `connect()` does.
5. Capture the command screen after `Alt+C` before pressing `F5`, so a failure
   is attributed to the step that caused it rather than to the sequence.
6. Shut both stations down through their sockets and confirm each recorded pid
   exited before reading any destination from a stopped image.

## 8. Next unresolved questions

1. What pointer encoding addresses the dialog's control labels, and does the
   protocol control's definition carry a disabled or fixed-value flag? This is
   the Phase A continuation and needs the qualified Ghidra path, not more
   string searching.
2. Does a focused-terminal `Alt+C` reach the command screen on these stations,
   and does the dialog then accept a protocol click? This is the Phase B
   continuation and is the only prerequisite standing between this campaign and
   cells C1–C4.
3. Can the Autolog transfer form's `Timeout action:` dialog select a protocol
   when the manual dialog cannot, given that they are separately defined?
4. Whether the observable `0x15` in 007 remains an ASCII receiver artifact.

## 9. Relationship to 007

Nothing in 007 is re-described or superseded. Its established boundaries stand:
synchronized dialog preparation made ASCII reliable, the completed transfer
reproduced the 113-byte source byte-for-byte, five gestures left `ASCII`
selected, the observed `0x15` is unclassified, no XMODEM exchange was qualified,
and a failed radio selection is not evidence that the implementation is absent
or defective. Section 2.1 adds to the last point: the implementation is present
in the binary, which strengthens rather than resolves the question of why the
dialog would not take the selection.
