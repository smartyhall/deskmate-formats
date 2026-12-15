# Graphical automation runbook — DeskMate over the 86Box socket

Actionable recipes for driving DeskMate and its applications with a real guest
pointer. Everything here travels through the emulator's authenticated loopback
socket; nothing touches the host mouse, host keyboard, desktop coordinates or
window focus.

Read first: the [qualification report](graphical-input-qualification-001.md)
explains how each rule was measured, including the review corrections of
2026-11-28 and their native requalification.

## 1. Preflight

0. Respect the mouse-ready baseline policy below, and reserve the machine,
   configuration, port, token and evidence directory first:
   `deskmate-lab reserve --campaign <c> --controller <ctl> --token-file <t>
   --purpose "<purpose>" --evidence <private-dir> --instance
   this=<clone>@<port>`, then `deskmate-lab launch ... --instance this`. Several
   campaigns may be running their own instances at the same time, so the lease —
   not the presence of an `86Box.exe` process — is what says these resources are
   yours. See the
   [resource ownership specification](emulator-resource-ownership.md). An existing
   installation that predates the registry follows the [transition
   procedure](emulator-resource-ownership.md#101-transitioning-an-existing-installation)
   first, and a configuration that declares a mouse device is not thereby
   mouse-ready: load the guest driver and confirm it with `MDIAG` before relying on
   the pointer. After a refused launch, read `deskmate-lab status` before releasing:
   only a recorded pre-spawn refusal settles `failed` and is releasable as recorded,
   while registry contention inside ticket redemption leaves the instance `uncertain`
   and its release blocked. An `uncertain` instance is kept, not resolved: retain the
   reservation and escalate to the operator with what you checked and what remains
   unproven. `--attest-stopped` records an **operator** attestation; it is not an
   agent's response to contention, to a port with no listener or to an inconclusive
   process observation, and the [resource ownership
   specification](emulator-resource-ownership.md#131---attest-stopped-is-a-mechanism-not-an-agents-authority)
   states what authorising one requires.

The [mouse-ready baseline policy](../../AGENTS.md) applies to all research
installations unless an explicit, recorded historical or experimental exception
requires otherwise. New baselines must load a compatible guest mouse driver at
boot (or supply equivalent native support), and must demonstrate actual pointer
response after a cold boot before sealing. Record the driver/version or hash,
startup configuration, emulated mouse type, and observed qualification result.
Presence of `MOUSE.COM` on disk alone is not qualification. Keep the diagnostic
`MDIAG` distinct from the mouse driver; it is required for the qualified pointer
facility, not necessarily for a historically faithful normal boot.

For an existing base, verify readiness on a private clone before launching the
application or spending time on its workflows. If readiness is missing or fails,
stop, preserve any existing evidence, and repair the campaign-owned clone. Use a
compatible driver from approved private media; arrange automatic loading via
`AUTOEXEC.BAT` or the appropriate platform startup mechanism, avoiding duplicate
resident drivers. Reboot and recheck before resuming. If a repaired derivative
should serve as a reusable base, record its parent identity, changed startup
files, driver identity, and cold-boot result; do not overwrite the sealed base.
If no compatible driver is available, report the precise blocker rather than
silently substituting keyboard-only operation. An application-specific pointer
limitation after a passing preflight is a different observation, for which a
documented keyboard route may be appropriate.

1. Start the machine clone with a visible window: `deskmate-lab launch ...` (or
   `tools/86box_launch.py --machine <clone>` for a machine you already own). The
   window is for humans; control is the socket.
2. At the DOS prompt, confirm the correct mouse driver is already resident.
   For a campaign-owned clone of an older installation that lacks startup
   loading, apply the repair procedure above before proceeding. The following
   commands illustrate a DOS installation using `MOUSE.COM`; run `MOUSE` only
   if the driver is not already loaded, and use the actual qualified driver
   path and application launch command for this installation:

   ```
   MOUSE
   MDIAG
   CD \DESKMATE
   DESK
   ```

   In the measured DOS installation, without a resident mouse driver the
   pointer was not drawn and pointer events were discarded. Check driver
   residency and actual response, rather than assuming all builds behave
   identically. `MDIAG`
   is required by the facility: it publishes the driver's own position, button
   and transition state, and there is no supported framebuffer-only position
   mode.
3. Discover the diagnostic and confirm it is live. Evaluate **one** observation,
   not two independent calls:

   ```python
   oracle = MemoryMouseOracle.discover(client)
   live = oracle.verify_live()          # reads, advances 120 ms, reads again
   assert live['ticks_delta'] > 0       # modular: the tick word may have wrapped
   print(live['sample'])                # x, y, buttons, presses, releases, ticks
   ```

## 2. Pointer setup

```python
from deskmate_formats.automation.pointer import MemoryMouseOracle, Pointer

pointer = Pointer(client, oracle=oracle, press_ms=200)
pointer.home()        # drives into the clamp corner (0, 5)
pointer.calibrate()   # measures the acceleration curve per axis
```

`Pointer(client)` without an oracle raises `PointerError`; the framebuffer is
corroboration, not a position source. Never hard-code a ratio. The curve is
strongly accelerated (64 units → 122 px), requests of 128 units or more are
dropped, and a 4-unit request may do nothing. The receipt is
`pointer.calibration.curves['x']`, `curves['y']` and
`pointer.calibration.skipped`; `calibration.screen`, `.clamp` and `.notes` state
the scope actually measured (this guest, 640×480 graphics, clamp (0, 5)).

## 3. Basic operations

| Goal | Call | Notes |
| --- | --- | --- |
| Absolute aim | `pointer.move_to(x, y)` | Closed loop; default tolerance 2 px, 20 steps |
| Click | `pointer.click_at(x, y)` | Aims, then one press and one release |
| Double-click | `pointer.double_click_at(x, y)` | Default 90 ms between release and second press |
| Drag | `pointer.drag((x0, y0), (x1, y1), step_pixels=8)` | Press, bounded moves, endpoint check, release; no menu hold |
| Menu gesture | `pointer.menu_drag(title, item, verify=...)` | Verifies the highlight before releasing |
| Release everything | `pointer.release_all()` | Recovery; idempotent; the only call allowed while unresolved |
| Wait for the driver | `pointer.sample_settled()` | Two driver ticks; use after a move |

Check `receipt.ok`, `receipt.failure` and `receipt.cleanup` every time.
`cleanup` is `released`, `not_required` or `unresolved`; an `unresolved` receipt
means the button state could not be established, and every other operation now
refuses to run until `release_all()` succeeds. A failure carries the observed
position; **do not re-send the same click**. Read the screen, decide, and act
again from a known state.

`receipt.release` is the evidence that a release happened, not the socket reply:
it carries the buttons observed (`0`), the diagnostic `ticks_delta` that makes
the sample a post-release publication, and the emulated time waited. A zero mask
read before the driver ran is not accepted, and `release_all()` follows the same
rule, so it can fail on a diagnostic that has stopped advancing even when the
device looks released. `receipt.release.cached_mask` is the mask the transport
now sends with relative motion (`0`): after a release the guest's published
state is adopted, so a release applied while its reply was lost cannot be
re-sent by the next move. `receipt.initial` records the state seen before the
gesture: a button already down belongs to no gesture of ours, so it is released
and reported there, and an initial state that cannot be observed or cleared
stops the operation before any aiming move or press. That check runs first for
`click_at`, `double_click_at`, `drag` and `menu_drag`, because every move
carries an absolute mask and would otherwise clear a stray hold silently.

Hold, gap and settling intervals must be multiples of 10 emulated milliseconds
(the emulator's quantum); a non-aligned value raises `ValueError` before
anything reaches the guest. If anything raises while the button is down —
including the `menu_drag` verification predicate — the receipt keeps the reason
in `receipt.aborted`, releases the button and records `cleanup`, so read
`aborted` even when `cleanup` is `released`. A cancellation that raises cannot
skip this: an Escape failure is recorded on `receipt.cancel` and the release
still runs.

`receipt.emulated_ms` is the measured emulated time of the whole call, including
homing/calibration when they had to run, settling, holds and cleanup. Compare it
with the emulator's clock (`status()['ms']`) when you need an independent check.
`receipt.time_uncertain` is set when a transport failure interrupted
advancement, in which case the elapsed value is a lower bound.

## 4. Framebuffer verification

```python
state = ScreenState(client)
before = state.capture()[0]
# ... act ...
changed = state.wait_change(before, timeout_ms=3000, box=Box(0, 36, 640, 60))
```

A PNG digest proves the screen changed; it does not prove the intended control
was pressed. For that, compare the region that should have changed, or read the
application's own title/status line from a fresh capture. `pointer.move_to(...,
verify_visible=True)` fills `receipt.visible` only when the sprite difference
can be attributed to one changed region at the reported position; it stays
`None` otherwise instead of guessing.

## 5. Menus (DeskMate and Lotus style)

DeskMate menus activate on **release**, and only for a gesture that began on the
menu title. A click on an already-open menu only selects.

```python
from deskmate_formats.automation.pointer import Box

OPEN_ROW = Box(40, 68, 240, 88)
highlighted_open = lambda frame: frame.digest(OPEN_ROW) == OPEN_HIGHLIGHT

# Press on the title, drag to the item, wait for the highlight, then release.
receipt = pointer.menu_drag((35, 42), (50, 79), verify=highlighted_open)
assert receipt.highlight_verified is True
```

`OPEN_HIGHLIGHT` is a digest captured once from a known-good highlight of the
intended row; the row box and the digest are application measurements, not
protocol. Rules:

* Start the gesture on the title (DeskMate desktop: `File` at about (35, 42)).
* Move in small increments (`step_pixels=8`); a single jump can leave the
  highlight behind.
* The highlight lags the pointer by up to one processing tick. `menu_drag`
  re-captures and asks `verify` every `hold_ms` until `max_hold_ms`, then checks
  it once more from a fresh frame immediately before the release
  (`receipt.highlight_stage == 'immediately_before_release'`). Settling between
  the first match and the release must not be able to invalidate the evidence
  without the receipt saying so.
* If the predicate never passes, or no longer matches just before the release,
  `menu_drag` attempts **Escape** before the button release and returns
  `UNVERIFIED`. Never release on an unverified menu entry: in Express Publisher
  that activated the previously highlighted item (`Close`).
* Read `receipt.cancel` instead of assuming the Escape worked: `attempted`,
  `acknowledged` and `screen_changed` are separate, and a tap that was not
  acknowledged is reported as such, never as a cancellation. Even an
  acknowledged Escape only records what the screen did afterwards.
* Without `verify`, the gesture still completes, but the receipt records
  `highlight_verified: None` and says activation is unconfirmed. That is not
  evidence that the right item was chosen.
* If the menu is already open, press **Escape** first; pressing the title again
  closes it, and the following release lands on nothing.

Measured item rows (DeskMate 640×480, menu opened at y=42):

| Menu | Items |
| --- | --- |
| Desktop File | Get Info 75, Run 93, Copy 111, Delete 129, Rename 148, Update screen 179, Exit 211, About 259 |
| Desktop menu bar | File x≈35, Edit, View, Options, Help |
| Text File | New 76, Open 94, Save 112, Save as 128, Merge 146, Page setup 164, Print 182, Exit 218, To ASCII 267, About 293 |
| Lotus File | New 62, Open 79, Close 96, Save 115, Save as 133, Page Setup 277, Print 313, Exit 330 |
| Express File | New 72, Open 89, Close 166, Save 182, Save as 196, Print 228, Exit 246, Run 259, About 281 |

Treat these as measurements of one build, not as protocol.

## 6. File lists (Open dialogs)

```python
pointer.menu_drag((35, 42), (50, 79), verify=highlighted_open)  # File -> Open...
pointer.click_at(243, 223)                        # list scroll/step control
pointer.click_at(250, 322)                        # the row itself
pointer.click_at(381, 304)                        # OK
```

Rules:

* The list header carries its own arrow controls; clicking the left arrow steps
  the visible window.
* Rows are 19 px apart. Measure the first visible row in a capture — dialog
  position changes between calls, and a click one row low silently selects the
  wrong file.
* Selecting a row updates the `File:` field. Read it in a capture before
  pressing OK; that field is the cheap, unambiguous confirmation.
* Typing in a list performs incremental search and moves the selection; it does
  not fill the field. Do not mix the two.

Measured dialogs:

| Dialog | Field | OK | Cancel | List rows |
| --- | --- | --- | --- | --- |
| DeskMate Open File | (350, 203) | (373, 273) | (383, 340) | 246, 265, 284, 303 |
| DeskMate Save File | (350, 203) | (283, 283) | (383, 340) | — |
| Lotus Open File | (350, 157) | (381, 297) | (383, 340) | first row 246, pitch 19 |
| Express Save As | (330, 170) | (385, 348) | (385, 383) | `[..]`, `[A:]`, `[C:]` |

## 7. Save As dialogs

```python
pointer.click_at(field_x, field_y)          # focus the name field
for _ in range(40):
    client.tap(0x0E); client.advance(100)   # Backspace to clear the proposal
client.type_ascii('SYNTH01', pace_ms=220)   # slow: the runtime redraws per key
client.advance(8000)                        # let the queue drain
pointer.click_at(ok_x, ok_y)
client.advance(12000)
```

Rules:

* Click **inside** the field, at its right side, so the caret lands at the end;
  a click past the field defocuses it and Backspace stops working.
* `0x0E` is Backspace, `0x53` is `.` — not Delete. There is no reliable
  select-all, so clear with Backspace from the end.
* Type no faster than 140 ms per key. Express Publisher needs 220–260 ms; typed
  characters otherwise arrive late and interleave with the previous attempt.
* Confirm the title bar or the filename in a capture before believing the save.
  A saved file is not proof that it contains what you typed — extract and hash
  the file afterwards.

## 8. Failure handling

| Receipt | Meaning | Action |
| --- | --- | --- |
| `BLOCKED` | Accepted requests produced no movement | Check the driver is resident; read the screen; do not replay |
| `AMBIGUOUS` | A position observation failed | Release if a button was involved, capture, resume from a fresh observation |
| `NOT_REACHED` | Closed loop or drag missed its tolerance | Do not click blind; re-measure the target from a capture |
| `OUT_OF_RANGE` | Target outside the current framebuffer | Re-read the frame size; nothing was sent |
| `REJECTED` | The emulator refused the command | The gesture stopped; `cleanup` says whether a release was needed |
| `UNCERTAIN` | Reply lost or completion unknown | Do not replay; `cleanup` says whether the button is released |
| `UNDELIVERED` | Guest driver never saw the press | Check the driver and button mask before retrying |
| `UNVERIFIED` | Menu highlight did not match before the deadline or just before release | Escape was attempted; read `cancel` and `cleanup`, re-aim, do not assume activation |
| `UNRESOLVED` | A button may still be held | Call `pointer.release_all()`; nothing else will run until it succeeds |
| `ABORTED` | An exception ended a held interval (a transport or observation error, or the verification predicate raised) | The release was attempted; read `aborted` and `cleanup` and do not replay |

When `cleanup` is `unresolved`, stop and inspect the guest. `release_all()`
verifies the guest's own button state before clearing the unresolved flag; if
the emulator's connection was closed by a transport failure, re-authenticate
with the client first.

## 9. Limits

* The resident guest diagnostic is required. Framebuffer-only position tracking
  was not qualified and is not offered.
* Absolute positioning is unavailable on this machine; every operation is
  relative and closed-loop.
* The cursor is XOR-drawn and can be corrupted by application redraws; trust the
  oracle over the pixels for position, and the pixels over the oracle for
  "was it drawn".
* Emulated time, not host time, drives the driver. Advance time explicitly;
  host sleeps do nothing.
* Express Publisher's menu highlight is press-driven and can sit a row or two
  from the pointer; its menu recipe is measured below, not driven by
  `menu_drag`.
* Text mode and other video geometries were not calibrated.

## 10. Application-specific navigation recipes

These recipes come from the [native installer and graphical navigation 002
campaign](native-installer-navigation-002.md). Each is a measurement of one
build at 640×480 with the qualified pointer; read them as starting geometry and
re-measure every frame, not as protocol.

### General rule: measure the panel, then aim

A coordinate cannot be assumed to address the same row in another state, and a
fixed `y` measured in one menu can land on a neighbour in another. In this
campaign a point that highlighted `Install` later activated `Display Menu`.
The retained frames do not show whether the panel's origin moved between those
two events, so measure the panel in each state rather than assuming an anchor.

```python
frame, png = pointer.frame()             # fresh capture after opening the menu
rows = text_bands(frame, x0, x1, y0, y1)  # local helper: contiguous red text rows
item = rows[0]                            # first item in this menu
y = (item[0] + item[1]) // 2
```

`text_bands` is a five-line scan of the panel region, not a library function;
keep it in the experiment script.

Then, before the activating event, confirm the intended row in another fresh
frame. Check the row's **label**, not only the highlight colour: a margin pixel
changes to `(129, 0, 0)` when any row in the panel is highlighted, so colour
alone says that a row is selected, not which one. The activation target is the
**highlighted** row, not the pointer position.

### DeskMate Desktop: register an application (F7) — procedure incomplete

This command registers a menu from the floppy; it does not install anything.
Run the vendor installer separately, then register only when its program exists
on the destination disk.

**No qualified recipe is offered for this command.** The registration outcome
was observed twice: the guest's `DESKTOP.CFG` moved from `456412de…` (1,070
bytes) to `92bf662e…` (1,125 bytes), gaining `Q&A WRITE` / `QWD.PDM` and no
program files, and the menu appeared in `Display Menu` with an empty panel. The
retained evidence does not show a repeatable, highlight-verified gesture that
produces it:

- The run that recorded a highlight check immediately before its release wrote
  `session-b.json`, which is not in the evidence directory.
- The surviving check samples one panel-margin pixel, `(352, y) == (129, 0, 0)`.
  That colour means "a row in this panel is highlighted"; it does not identify
  the row.
- In the retained sequence, a click at `(400, 72)` highlighted `Install` and a
  double-click at the same point opened `Display Menu`.

A candidate recipe becomes qualified only when it reads the open panel from a
fresh frame, takes the intended item's **label and band** from that frame, aims
at the band, and re-reads the same label in another fresh frame immediately
before the activating event. Two mechanisms are consistent with the retained
pair — the double-click's first press dismissing the `F7` panel and the second
press re-opening it at another origin, or a highlight carried from an earlier
press — and the campaign did not separate them.

Observed, not prescribed: with the menu opened by `F7`, the first item is
`Install`. The campaign retained no comparable frame of a pointer-opened panel,
so only the `F7` state is measured here; do not carry a row between states, and
do not read the margin colour as row identity.

Confirm the outcome with the guest's own files, not the screen:
`C:\DESKMATE\DESKTOP.CFG` grows by 55 bytes, `Q&A WRITE` and `QWD.PDM` appear in
it, and no program files are copied. The growth is one appended 55-byte record;
the floppy's `DESKTOPD.CFG` supplies the menu fields, not a copied file. An
empty panel in `Display Menu` means the menu was registered but its program is
absent.

### DeskMate dialog and Desktop buttons

Single click selects; **double-click activates**. Measured closing `Display
Menu`'s `CANCEL` and opening Form Finisher's `Open File` dialog. Do not expect
Enter or a single click to confirm a button.

### Form Finisher: menus and Open

```python
pointer.click_at(22, 45)                 # File title: opens this menu
pointer.click_at(60, 90)                 # selects Open... (highlight only)
pointer.double_click_at(60, 90)          # activates: Open File dialog
```

Measured File rows: `New` 65–74, `Open...` 84–96, and the menu stays open
after the selecting click. Receipts: 1 press/1 release for the selection,
2 presses/2 releases for the activation.

### Q&A Write: text entry

Type with the keyboard only after the editor has focus; a pointer click in the
page before typing inserted a stray glyph before the typed text in this build.
If a click is unavoidable, type a two-character probe, capture, and check that
no stray glyph precedes it before typing the real text.

### Express Publisher: menus

Open the menu with a **double-click on the title** (`File` at about (22, 45)).
A single click on a row selects it but does not activate; the release behaves
like a fresh selection, and the highlight follows presses rather than pointer
motion. A second click activates the highlighted row, which can differ from the
row aimed at. `Ctrl+S` as a two-key chord produced no dialog, with and without
unsaved text, so the keyboard is not a shortcut to `Save As` here.

Because the intended row could not be armed reliably, the Express `Save As`
dialog was not reached in this campaign: do not click `Save As` or the filename
field again without a highlight verified in a fresh frame.

### Print Magic: menu bar

`F2` opens `File`; `F3`–`F6` correspond to `Selections`, `Graphic`, `Text` and
`Border`. Use the keyboard to open a menu. In this session a pointer
double-click on the title did not open it, a pointer double-click on a menu row
did not select it, and typing after a page click left the editor unchanged.
The `F2` menu lists, in order, `About...`, `New`, `Open...`, `Save`, `Save
As...`, `Delete...`, `Setup Printer...`, `Print`, `Exit` (accelerator `Esc`) and
`Run...`, with separators between the groups. Row positions were not measured
as text bands; measure them from a fresh frame before using them. Treat Print
Magic's editor and menu pointer paths as unresolved and use keyboard
navigation.

## 11. DOS file copies and confirmation prompts

Do not send a confirmation keystroke after ``COPY`` unless the guest has
actually displayed an overwrite prompt. The laboratory base reports
``MS-DOS Version 5.00``: its ``COPY`` replaces an existing file without asking,
so a queued ``Y`` followed by Enter becomes a separate command at the DOS
prompt. Later DOS versions may prompt before overwriting, where a blind ``Y``
could answer the wrong prompt.

Use the shared helper ``tools/experimental/dos_copy.py`` instead of writing a
new ``COPY`` action list. Every copy attempt requires a unique ``tag``. The
procedure uses only built-in DOS commands plus the standard ``C:\DOS\FC.EXE``,
with no version-specific switch such as ``/Y``, and writes tagged markers to a
compact status file so command echoes cannot scroll the BEGIN marker off the
25-line text screen:

```text
ECHO DESKMATE-COPY-<TAG>-BEGIN > C:\D.TXT
IF NOT EXIST source ECHO DESKMATE-COPY-<TAG>-SOURCE-MISSING >> C:\D.TXT
IF EXIST source IF EXIST dest DEL dest
IF EXIST dest ECHO DESKMATE-COPY-<TAG>-DELETE-FAILED >> C:\D.TXT
IF EXIST source IF NOT EXIST dest COPY source dest
IF EXIST source IF NOT EXIST dest ECHO DESKMATE-COPY-<TAG>-COPY-FAILED >> C:\D.TXT
IF NOT EXIST C:\DOS\FC.EXE ECHO DESKMATE-COPY-<TAG>-COMPARE-UNAVAILABLE >> C:\D.TXT
C:\DOS\FC.EXE /B source dest > NUL
IF ERRORLEVEL 1 ECHO DESKMATE-COPY-<TAG>-COMPARE-FAILED >> C:\D.TXT
IF NOT ERRORLEVEL 1 ECHO DESKMATE-COPY-<TAG>-OK >> C:\D.TXT
ECHO DESKMATE-COPY-<TAG>-END >> C:\D.TXT
CLS
TYPE C:\D.TXT
```

The source check runs before any delete. A missing source records
``SOURCE-MISSING`` and leaves the destination in place. The conditional
``COPY`` cannot block on an overwrite prompt because it runs only after the
destination is gone. ``DELETE-FAILED`` and ``COPY-FAILED`` record unsuccessful
or incomplete copies. ``FC.EXE /B`` compares the bytes; ``IF NOT ERRORLEVEL 1``
writes ``OK`` only when the comparison succeeds. If ``FC.EXE`` is absent,
``COMPARE-UNAVAILABLE`` fails the attempt. The base provides
``C:\DOS\FC.EXE``; another base must provide it or fail closed.

``replace_commands`` returns those lines; ``replace_actions`` wraps them as
``type`` and ``step`` actions, an optional ``shot``, and a final
``('copycheck', tag, label)`` action. Always verify the copy: ``verify_copy``
requires the exact tagged BEGIN-to-END block from ``Client.text()['lines']``
and raises ``RuntimeError`` on failure, so the replay loop stops before any
later guest action. All migrated replay loops (FR-01, FR-01B, FR-01C, FR-01D
and DIALOG-INPUT) handle ``copycheck`` through this shared check. Markers
outside that block are stale and ignored; missing or duplicate blocks, every
failure marker, a missing success marker and DOS error text such as ``Bad
command or file name`` or ``File not found`` are rejected. After the check,
the harness extracts the stopped image and compares the file SHA-256 with the
candidate. An echoed command line alone is not success.

Wait after any command that touches the source floppy, not only after
``COPY``. A short gap overflowed the guest BIOS keyboard buffer in two
calibration trials: the first lost characters from the line after ``COPY``
and displayed ``IF NOT EXIST C:-COPY-MISSING`` and ``Bad command or file
name``; the second, with the new A: source check, lost characters from the
delete guard and printed ``DELETE-FAILED``. The earlier twelve echoed commands
also scrolled ``BEGIN`` off the 25-line text screen. ``replace_actions`` now
waits ``copy_step_ms`` (default 5,000 ms) after every command containing the
source path, ``COPY`` or ``FC.EXE /B``, and the status file keeps the checked
block compact. Keep those waits or use longer ones when the floppy is slow.

Writable candidate floppy images must stay inside the machine directory leased
by the registry reservation. Put candidate images in that directory before
mounting them and record their hash in the receipt; do not mount a writable
image from a private candidates directory outside the machine lease.

Historical FR-01D evidence is unchanged except the requested count
reconciliation. The FR-01 and FR-01B/C/D harnesses and the DIALOG-INPUT probes
now call the shared helper with explicit tags for future replays. The earlier
unconditional Y pattern was found only in those copy sequences; the serial
file transfer tool uses device ``COPY`` with a read-only preflight and an
explicit recovery option, not a blind confirmation.
