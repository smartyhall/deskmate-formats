# Graphical input qualification 001 — native pointer automation

Campaign `graphical-input-qualification-001` establishes dependable guest-level
pointing-device automation for the DeskMate research laboratory, so that
graphical interfaces no longer require host keyboard, host mouse, desktop
coordinates or window focus.

Status: **pointer delivery, calibration, clicks, drags, menus, file lists and
Save As dialogs are qualified against the resident guest diagnostic; two of the
three blocked Application Library workflows were driven to completion with the
pointer.** All human input in this campaign travelled through the emulator's
authenticated loopback socket; no host mouse or keyboard event was injected.

A second pass corrected five review findings: held-button recovery on every
failure path, removal of the unqualified framebuffer-only position path,
modular handling of the diagnostic's 16-bit counters, endpoint- and
highlight-verified drags, and receipts built from measured emulated time. The
corrections were requalified natively (see [Review corrections](#review-corrections-2026-11-28));
the original measurements are kept separate from that new run.

## Identities

| Item | Value |
| --- | --- |
| Emulator executable | `86Box.exe`, 86Box 7.0, automation protocol 1 |
| Executable SHA-256 | `e7e1244588ea721aa239564a43fa2636611ae965ea8431672fdc06d8c12c280d` |
| Emulator source | 86Box upstream at `855258da966f1594f568350be59e8e1eca082ed1` |
| Mouse support commits | `1b3985523` (relative mouse), `0a88fbcda` (absolute tablet) |
| Guest machine | Tandy 1000 RSX, 640×480, DOS 5.00, DeskMate 3.05 |
| Mouse device | PS/2 mouse; absolute tablet unsupported (`tablet_type = none`) |
| Mouse driver | Logitech Mouse 6.00 (`C:\DOS\MOUSE.COM`, `MOUSE.SYS`), loaded as a TSR |
| Guest diagnostic | `MDIAG.COM`, 424 bytes, SHA-256 `b79d1f1379cdde704c2b00c8ca51a837e836476313d0c9969794207c6bbf6066` |
| Diagnostic source | `tools/experimental/guest_mouse_diag/mdiag.S` (GNU as, `.code16`) |
| Campaign checkout | branch `freebuff/graphical-input-qualification-001` at `5045901177b735c7f5aaaa3512e4d4741a9d7bb2` |

No production emulator change was needed: the shipped build already exposes
relative motion with an absolute button mask over the authenticated socket.
Nothing in this campaign replaced or promoted the production executable.

## What the production build already supported

Traced from the source and confirmed natively:

| Capability | State | Evidence |
| --- | --- | --- |
| Relative motion | Supported | `mouse <dx> <dy> <buttons>` delivered and consumed |
| Button press/release | Supported | Guest counter recorded 1 press + 1 release per click |
| Combined click | Supported | Press and release in one command also works; two commands are used for receipts |
| Absolute positioning | Present but unusable | `tablet` exists; machine reports `tablet_type = none` |
| Held execution | Supported | `advance` runs the guest with a request outstanding |
| Framebuffer capture | Supported | PNG at 640×480 used for visual verification |
| Guest coordinate reporting | Not in the socket API | Added locally by the resident `INT 33h` diagnostic |
| Guest driver identity | Not in the socket API | Verified by the driver's own banner and the diagnostic |
| Capability negotiation | Not needed | Protocol 1 advertises no pointer profile; behaviour is measured |
| Event acknowledgement | Socket-level only | The reply proves acceptance, not application action |

The distinction that matters operationally:

1. **Socket acceptance** — the command parses. Says nothing about the guest.
2. **Hardware delivery** — the emulated PS/2 device receives counts. Requests of
   128 units or more are silently truncated to nothing.
3. **Driver processing** — the TSR consumes accumulated counts on its 18.2 Hz
   tick and applies acceleration. Only a tick makes motion visible.
4. **Application action** — the application decides what a press/release means.
   DeskMate menus act on release, and only for gestures that began on the menu
   title.

The Application Library blockage was at levels 3 and 4, not at level 1: the
socket accepted clicks that no application ever saw, because the host had
loaded no mouse driver at all.

## Root cause of the earlier blockage

The sealed DeskMate 3.05 host image ships `C:\DOS\MOUSE.COM` and `MOUSE.SYS`
but its `CONFIG.SYS` loads neither. Without a driver, `INT 33h` is a stub, the
pointer is never drawn, and every pointer event is discarded. Loading `MOUSE`
from the DOS prompt before `DESK` enables the pointer for the whole session.
That single step — not emulator capability, not coordinates — explains why
pointer input was unavailable in the Application Library campaign.

It does **not**, on its own, explain the earlier report that keyboard events
were ignored in particular dialogs. No experiment here isolated keyboard
dispatch from dialog focus and application state, so that observation remains
unexplained; the pointer recipes below are what this campaign qualified.

## Calibration

Two independent observations are used together:

* **Oracle** — the resident diagnostic publishes `x, y, buttons, presses,
  releases, ticks` under the `MDIAG001` signature. It is authoritative for
  driver-level state and cheap to read.
* **Framebuffer** — consecutive PNG captures are differenced to confirm that
  the cursor sprite was actually drawn where the driver reports it.

Measured response of Logitech 6.00 under DeskMate at 640×480, one axis:

| Requested units | Observed pixels |
| --- | --- |
| 4 | 2 |
| 8 | 10 |
| 16 | 26 |
| 24 | 42 |
| 32 | 58 |
| 48 | 90 |
| 64 | 122 |
| 128 and above | 0 (silently dropped) |

Consequences encoded in the facility:

* Requests stay below 128; the client caps at 64 by default.
* The curve is strongly accelerated, so the inverse is interpolated rather than
  divided by a single ratio.
* Each axis is measured and inverted separately. `Calibration.curves` holds one
  measured curve per axis; nothing assumes symmetry between them.
* A 4-unit request occasionally moves nothing (driver dead zone), so a
  calibration size that produces no motion is retried once and then skipped.
  A skipped size is recorded, not interpolated away.
* The clamp corner is **(0, 5)**, not (0, 0); homing requires the reported
  position to reach the left edge, and two unchanged samples away from it are
  reported as a blocked pointer rather than a clamp.

Calibration is scoped to what was measured: this guest (Tandy 1000 RSX, PS/2
mouse, Logitech 6.00), DeskMate 3.05, 640×480 graphics mode, and the clamp
corner (0, 5). Text mode, other video geometries, other drivers, other machines
and a different clamp position were not calibrated, and the curve is not
transferred to them. The requalification run measured the same curve on both
axes with no skipped size (see [Review corrections](#review-corrections-2026-11-28)).

Closed-loop `move_to` converged within one pixel at (320, 240), (100, 100),
(600, 460), (35, 42) and everywhere used by the native trials, typically in two
to five steps.

## Facilities

`src/deskmate_formats/automation/pointer.py`, all layered so that application
knowledge stays out of the transport:

* `PointerTransport` — relative motion and an absolute button mask over
  `Client.mouse()`; tracks held buttons and never sends a request at the
  truncation limit.
* `Frame`, `Box`, `FrameCursor` — PNG decode, component merge (`gap=2`) for the
  XOR-drawn 12×16 sprite, differencing between frames.
* `Calibration` — measured curve plus `units_for(pixels)`, the inverse used by
  every aiming operation; records skipped sizes.
* `Pointer` — `home`, `calibrate`, `move_to`, `move_by`, `click`, `click_at`,
  `double_click_at`, `drag`, `menu_drag`, `release_all`, `sample_settled`.
  The constructor requires an oracle: no unqualified framebuffer-only position
  path is offered.
* `PointerReceipt` — structured evidence: target, actual position, guest
  position/buttons/transition counts, steps, measured emulated milliseconds,
  whether that time is partial, cleanup outcome, the fresh release
  observation, the pre-gesture state, cancellation evidence, highlight stage,
  the exception that ended a held interval, failure class and detail.
* `Failure` — exactly the enum in `pointer.py`: `UNSUPPORTED`, `REJECTED`,
  `UNCERTAIN`, `NOT_LOCATED`, `AMBIGUOUS`, `BLOCKED`, `NOT_REACHED`,
  `OUT_OF_RANGE`, `NO_GUEST_STATE`, `UNDELIVERED`, `UNVERIFIED`,
  `UNRESOLVED`, `ABORTED`.
* `ScreenState` — framebuffer digests and bounded `wait_change` for
  application-visible verification.
* `MemoryMouseOracle` — discovery by signature in conventional RAM, held reads,
  and `verify_live` which proves the tick counter advances. Tick and transition
  counters are 16-bit words; comparisons use modular deltas.

`Client.mouse()` and `Client.tablet()` were added to the existing automation
client; no other production interface changed.

Evidence attributes are independent and only set when the layer was actually
inspected. `acknowledged` is a socket reply; `delivered` is the guest driver
accepting the event (a position change or a button transition counted by the
diagnostic); `guest` is the driver's own state; `visible` is a framebuffer
observation and stays `None` unless a caller asks for `verify_visible`;
`observed` is only ever a caller-supplied application observation. A successful
gesture therefore never claims that an application acted on it — the receipts
from the Text, Lotus and Express trials carry `observed: null` for that reason.

## Failure modes established natively

| Symptom | Cause | Handling |
| --- | --- | --- |
| Click accepted, nothing happens | No mouse driver loaded | Load `MOUSE` before the application |
| Movement reported, cursor not drawn | Reading before the driver tick | `sample_settled` waits for two ticks |
| Move appears dropped, then overshoots | Guest busy repainting; motion accumulates and lands at once | Wait for ticks before each observation |
| Menu item highlights one entry late | DeskMate highlights after the next processing tick | `menu_drag` verifies the highlight in a capture, then releases; unverified gestures cancel with Escape |
| Release over an already-open menu selects but does not activate | Activation requires a gesture that began on the title | Close with Escape, then press title, drag to item, release |
| Clicking a page in Express Publisher shows a help dialog | Text mode expects a text frame | Drop the cursor inside the frame first |
| Typed text arrives late or duplicated | Runtime redraws per keystroke | Type at 140–260 ms per key, then wait 8–14 s |

Every uncertain completion is reported, never replayed. Held buttons dominate
recovery, so the interval in which one is down is protected as a whole:
`Pointer._held` wraps it and anything that escapes — a rejected or uncertain
reply, a position read, an advancement that is not quantum-aligned, a caller's
highlight predicate raising — reaches one place that attempts an idempotent
release and records that cleanup separately from the original failure
(`cleanup: released | not_required | unresolved`, with the original exception in
`aborted`). If the release cannot be established the pointer is marked
unresolved and every ordinary operation refuses to run with `UNRESOLVED` until
`release_all()` succeeds.

A release is never inferred from a socket reply or from a record read at the
wrong moment. The diagnostic publishes sampled state from its timer hook, so a
release is accepted only from a sample published after it, with the tick word
advanced; a driver that does not advance leaves the release unresolved, and a
late device release is polled until it appears. Drags must reach their declared
endpoint tolerance or report `NOT_REACHED`/`BLOCKED`; they are released before
returning. Menu gestures re-check the highlight immediately before releasing;
when verification times out or fails, Escape is attempted and its
details recorded, but the receipt never claims a cancellation it did not
observe.

## Native qualifications

### DeskMate Text — Save As (complete)

Desktop File menu, Text launch by double-click, File → Save as via
press-drag-release, field focus at (350, 203), name typed, SAVE at (283, 283).
The title bar changed to `Text - SYNTH001.TXT`. The document was then extracted
from the stopped image: `C:\SYNTH001.TXT`, 32 bytes, SHA-256
`8a43e5d4b11c1b2a847de66c71e95c47d909072d27564551ededf99be16186c9`,
containing the typed line. Application-visible saved output verified on disk.

### Lotus Spreadsheet — open the synthetic worksheet through the file list (complete)

`File → Open...` from the menu bar (press-drag-release), the file list scrolled
with its own control, `SYNTH001.WK1` selected by clicking its row (the field
updated to the selected name), `OK` at (381, 304). The reopened sheet shows
`A1 = 10`, `A2 = 20`, `A3 = 30`, and clicking A3 puts `+A1+A2` in the control
line: the saved values and the formula survived the reopen. No document was
written; the worksheet was opened read-only in effect.

The worksheet's source identity was reconciled against the preserved specimen:
`C:\LOTUS-DM\SYNTH001.WK1`, 1,443 bytes, SHA-256
`d05f8e1085b7995f27b8c23e2aaa02b60fc2eb28174cd34cb2ff789963ed372a`. The sealed
Application Library 001 image `applib-001-lotus` and the campaign clone contain
byte-identical copies (the extraction from each hashes to the same value), so
the file opened in this workflow is the preserved specimen, not a substitute.
The earlier draft's `fa626de1…` value was not reproduced from the artefact and
is withdrawn.

### Express Publisher — create, Save As, exit, cold reopen (complete)

Page text placed by clicking inside the text frame and typing at 260 ms per
key; `File → Save as...` reached the Save As dialog
(`C:\EXPRESS\DOCS`, File Type `Document`). The captured dialog
(`express-20-name.png`) shows the File field holding `SYNTH01o` — the `o`
trailing the name was typed into the document, not the field — and `OK` wrote
`C:\EXPRESS\DOCS\SYNTH01.EPD` (3,265 bytes, SHA-256
`9ddb9368364b8b283d080bd95f9a0bac8c30fb3146a7ed9ab6335c5b5471bec0`) — the
first native `.EPD` document from this laboratory. The file's own bytes contain
the text object `SYNTHETIC POINTNTHETIC PAGE` at offset 3028: the two typed
lines overlap at the frame origin, which is recorded as an application-side
text-entry artefact rather than a correct document. After exiting with Escape
and restarting the emulator, `EPDM DOCS\SYNTH01.EPD` reopened the document cold:
the title reads `EP - DOCS\SYNTH01.EPD` and the page shows the same stored
text. The document is synthetic and private; only its identity, hash and the
stored string are published here.

## Blocked, partial and unverified

* **Express Publisher's in-app `Save as...` menu item could not be armed
  reliably by a fixed hold.** In this runtime the menu highlight lags the
  pointer by more than 500 ms, so the release sometimes activated the
  previously highlighted entry (`Close`, then a "Document has been modified"
  prompt). The successful save above came from a session where the dialog was
  reached and captured; this campaign did not prove that a fixed hold alone can
  arm that menu. `Pointer.menu_drag()` now requires a highlight check and
  cancels with Escape when the check does not pass, but that mechanism was
  qualified portably and not re-driven through Express Publisher's own menu.
* **A second Express session did not persist its text, and its requested name
  never reached disk.** `trial_express_save.py` typed `EP PAGE ONE`, cleared the
  File field, typed `EPPAGE1` and pressed `OK`. The captured screenshots show
  the title still `EP - UNTITLED.EPD` (`ex2-04-cleared.png`, `ex2-05-named.png`)
  and no `EPPAGE1.EPD` exists on the image; `SYNTH01.EPD` is unchanged from the
  first session. That session's text was therefore not written at all. The two
  sessions are reported separately: the first saved and reopened a synthetic
  document; the second attempted a different name and produced no file.
* **DeskMate Install accessory was not exercised.** The pointer facility is
  ready for it, but this campaign did not run the accessory.
* **Draw graphical operations were not exercised.**
* **Absolute positioning remains unavailable** on this machine
  (`tablet_type = none`), so every operation is relative and closed-loop.
* **The framebuffer is evidence, not ground truth, for cursor position.** A
  software XOR cursor can be corrupted by application redraws; the oracle is
  authoritative and the frame diff only confirms drawing. Because locating an
  XOR cursor from an arbitrary screen was not qualified, the facility has no
  framebuffer-only position mode: `Pointer` refuses to run without the guest
  diagnostic rather than shipping a path that cannot track position.

## Review corrections (2026-11-28)

PR #229's automated review raised five findings. Each was substantiated in the
source and corrected; the native results above are the ones measured **before**
the corrections, and the requalification below is the new measurement.

| Finding | Correction |
| --- | --- |
| Held buttons leaked on post-press failures | Every post-press path (rejected, uncertain, unobserved, stalled, failed release) attempts an idempotent release; `cleanup` records `released`/`not_required`/`unresolved` independently of the original failure. An unresolved pointer refuses ordinary operations until `release_all()` establishes a released state. |
| Framebuffer-only position tracking could not initialize or update | The path was not qualified, so it is not advertised: `Pointer` requires the resident diagnostic and raises otherwise. Frame differencing remains corroboration only (`visible`, sprite measurement, `FrameCursor` refuses ambiguous regions). |
| 16-bit diagnostic counters | Tick, press and release counters are compared modulo 65536; `verify_live` reports a modular `ticks_delta`; settling and click verification accept a wrap. |
| Drags reported success without reaching the endpoint | Generic `drag()` has no hold or nudge, validates all parameters before input, checks the endpoint against its tolerance, and releases before returning `NOT_REACHED`/`BLOCKED`. DeskMate menu gestures moved to `menu_drag()`, which verifies the highlight (caller-supplied frame predicate) before releasing and cancels with Escape otherwise. |
| Receipts reported fixed or zero elapsed time | All advancement, including homing, calibration, settling, holds and cleanup, is summed from the emulator's `actual_delta_ms`; each receipt is charged from its own start. A transport failure during advancement sets `time_uncertain`. |

Evidence claims were also narrowed: acknowledgement, delivery, guest state,
visible cursor and application action are separate receipt fields, and the
failure list above now matches the `Failure` enum exactly.

### Requalification after the corrections

One bounded session on the disposable clone `graphical-input-001` (production
build, unchanged executable), recorded in the private evidence as
`trials/native-requalification.json` and `trials/native-requal-desktop.png`:

| Check | Result |
| --- | --- |
| Diagnostic discovery and liveness | `MDIAG` at `0x82be`, 2 ticks in 120 ms, sample `(320, 96)` |
| Homing | clamp corner `(0, 5)`, sprite 11×16 from frame differencing, 420 ms |
| Calibration | both axes reproduced the measured curve; no skipped size; 3,240 ms |
| `click_at(500, 400)` | actual `(500, 399)`, 1 press + 1 release, `cleanup: released`, 240 ms receipt = 240 ms emulator clock delta |
| `drag((480, 400), (520, 400))` | actual `(520, 401)` within tolerance, 4 steps, `cleanup: released`, 780 ms receipt = 780 ms clock delta |
| `release_all()` | idempotent, guest buttons 0 |

No document was written in that session, and the guest was returned to a
released state before the emulator quit. The Install accessory, Draw operations,
text-mode calibration and absolute positioning remain untested; they are not
claimed as qualified.

## Second review corrections (2026-11-28)

The follow-up review found that recovery still depended on which code path
failed, and that a release could be accepted from a record read at the wrong
moment. Four findings, all corrected in `pointer.py` and covered by the
fault-injection tests:

| Finding | Correction |
| --- | --- |
| `drag()` advanced directly after pressing, `_drag_motion()` read the oracle outside a protected path, and `menu_drag()` advanced and called the caller's predicate unguarded | One mechanism, `Pointer._held`: the whole interval in which a button is down is wrapped once. Anything that escapes reaches `_abort`, which keeps the original failure (also in `aborted`), attempts the release once and records the cleanup outcome through `_cleanup_release`. Nothing continues as success, and an unproven release still blocks ordinary operations. |
| A release was judged from a record read immediately after the command | `_observe_until` accepts a sample only when the tick word advanced since the previous observation, so `_cleanup_release()`, `_release_guarded()` and `release_all()` all require a post-release publication. A driver that does not advance raises `DiagnosticStale` and the release stays unresolved. `_cleanup_release()` also no longer keeps an earlier rejection after a later accepted attempt. |
| `menu_drag()` reported Escape cancellation even when Escape failed, and the highlight could be invalidated by settling | `_cancel_menu()` records `attempted`, `acknowledged`, `screen_changed` and a detail string separately; a tap that was not acknowledged is never reported as a cancellation. The highlight is re-checked from a fresh frame immediately before release (`highlight_stage: immediately_before_release`); a lost match cancels with Escape and returns `UNVERIFIED`. |
| Advancement was not validated against the emulator quantum, and an unexpected initial held button was not inspected | `QUANTUM_MS = 10` is enforced in `_advance` and in every public hold/gap parameter before any guest command, and advancement errors inside a held interval are covered by the guard. `_initial_state()` observes the guest before each gesture, releases an unexpected held button, reports it in `initial`, and refuses to start when it cannot be cleared. |

The fake guest now keeps device-level button state separate from what the
diagnostic last published, which is what makes the stale-read failure
representable at all: `sample_lag`, `release_delay_ticks`, `apply_before_fail`,
`advance_fail_held_after` and `memory_fail_held_after` model a late publish, a
late device release, a press applied before its reply was lost, and failures
that occur only while the button is down.

### Second requalification (release observation)

One bounded session on the same disposable clone with the unchanged production
build; no application workflow was repeated and no document was written. Private
record: `trials/native-requal-release.json` and `trials/native-requal-release.png`.

| Check | Result |
| --- | --- |
| Immediate read after a button command | `ticks` stayed 357 for the press and the release reads and `buttons` stayed 0: the record was the previous publication. A press and release issued inside one tick counted no transition even two ticks later |
| `click_at(500, 400)` | actual `(500, 399)`, 1 press + 1 release, `release` = buttons 0 after 1 tick / 60 ms, `cleanup: released`, 300 ms receipt = 300 ms clock |
| `drag((480, 400), (520, 400))` with `hold_ms=240` | actual `(520, 401)`, 4 steps, `release` fresh after 1 tick, `cleanup: released`, 1140 ms receipt = 1140 ms clock |
| `release_all()` twice | `released` both times, 60 ms each, guest buttons 0, `presses`/`releases` unchanged by the second call |
| Recovery state | `unresolved` cleared, emulator exited, no 86Box process left running |

The session substantiates the corrected behaviour for clicks, held drags and
recovery. It does not exercise a `menu_drag` highlight predicate against Express
Publisher, which remains unproven for that application.

## Third review corrections (2026-11-28)

The last review found that a release could be proven and yet leave the
transport about to press the button again, and that the initial-state check
still ran after aiming. Four findings, corrected in `pointer.py` and covered by
the fault-injection tests:

| Finding | Correction |
| --- | --- |
| A release confirmed from a fresh sample did not correct `PointerTransport.buttons`: a release applied while its socket reply was lost left the cache naming the held button, so the next relative move re-sent it as an absolute mask | `PointerTransport.confirm()` adopts the guest's published mask after every confirmed observation, in `_cleanup_release()`, `_release_guarded()` and `release_all()`; `move()` still caches only a mask whose reply arrived. `receipt.release.cached_mask` records what the transport now sends with relative motion. |
| An exception during menu cancellation could leave the held interval without its release | `_held` wraps the cancellation attempt itself: whatever `_cancel_menu()` raises is recorded on the `cancel` record (attempted, not acknowledged, with the exception) and `_abort()` still runs. `_abort()` also records a release path that itself raises as an unresolved cleanup instead of letting it escape, and an Escape already acknowledged is not sent twice. |
| The unexpected initial held-button state was inspected after aiming, so an aiming move's absolute mask could clear the stray hold silently | `drag()`, `menu_drag()`, `click_at()` and `double_click_at()` observe and clear the initial state before any aim and then aim from that observation; `_button_events()` accepts it as its transition baseline. |
| `origin/main` advanced to `5c33cb949d78879db1667679acc981e6b9d65e10`, incorporating Application Library PR #228 | Merged without conflict; the Application Library pages, registry, receipts, media tests and reference images are untouched, and the project-status entry keeps the Corkboard campaign first. |

Five tests were added: a lost-but-applied release whose cleanup reply is lost
too, that case followed by ordinary movement and clicking, a cancellation that
raises while the framebuffer also fails, and the stray hold being reported and
cleared before a drag's and a click's aim. The portable pointer suite is 70
tests.

No native replay was run for this round. The corrections are confined to the
cached mask, the cancellation guard and the order of the initial-state check,
all of which the fault-injection tests represent directly, and the production
emulator is unchanged.

## Private evidence

Complete captures, guest images, the diagnostic media, receipts and the
synthetic documents remain outside Git under the campaign evidence directory:
the machine clones (`graphical-input-001`, `-lotus`, `-express`), the
`trials/` PNG sequences, the `outputs/` extracts and the helper scripts used to
boot, probe and inspect. Published evidence is limited to identities, hashes,
measurements and the recipes in the
[graphical automation runbook](graphical-automation-runbook.md).

## Reproduction

```bash
# from the campaign checkout, with a machine clone and the production build
python tools/86box_launch.py --machine <campaign-clone>
# in the guest, at the DOS prompt
MOUSE
MDIAG
CD \DESKMATE
DESK
```

Then, from the client:

```python
from deskmate_formats.automation.client import Client
from deskmate_formats.automation.pointer import MemoryMouseOracle, Pointer

with Client(token_path) as client:
    pointer = Pointer(client, oracle=MemoryMouseOracle.discover(client))
    pointer.home()
    pointer.calibrate()
    pointer.menu_drag((35, 42), (50, 79), verify=highlighted_open)  # File -> Open
```
`highlighted_open` is a caller-supplied predicate over the current `Frame`; the
runbook explains it. Without one, the gesture completes but its receipt records
that activation is unverified.
