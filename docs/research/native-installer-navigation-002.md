# Native installer and graphical navigation 002

Campaign `native-installer-navigation-002` resolved the shared installer
navigation blocker that Application Library 002 recorded, qualified a
registration procedure for DeskMate's own Desktop → Install command, and
measured five application-specific interaction behaviours with the qualified
pointer facility. It did **not** complete a vendor application installation:
the one vendor installer it exercised stopped at its own disk-identity check,
and that blocker is recorded precisely rather than worked around.

Status: Desktop → Install is a **registration** command, not a file-copying
installer; its empty-icon outcome is explained and reproduced. Q&A Write's
vendor `INSTALL.PDM` still refuses to start from rebuilt media. Form Finisher
activation, Q&A Write click insertion, Express Publisher menu activation, and
Print Magic input were measured; Express Publisher's filename field and Print
Magic's editor remain unresolved.

## Identities

| Item | Value |
| --- | --- |
| Campaign | `native-installer-navigation-002` |
| Base commit | `ba39b64` (current `main`, after Application Library 002, PR #232) |
| Campaign branch | `freebuff/native-installer-navigation-002` |
| Emulator | `86Box.exe`, 86Box 7.0, automation protocol 1, unchanged production build |
| Executable SHA-256 | `e7e1244588ea721aa239564a43fa2636611ae965ea8431672fdc06d8c12c280d` |
| Sealed host parent | `applib-001-host-desk305-20261128`, disk SHA-256 `cd530f8f9cbb7fd550d5af69632bdb0480d5eca0a5426c654bcb58d40cb32e41` |
| Guest machine | Tandy 1000 RSX, 640×480, DOS 5.00, DeskMate 3.05 |
| Pointer | PS/2 mouse, Logitech Mouse 6.00, resident `MDIAG` diagnostic |
| Q&A Write media | `qwd-disk1.img`, 720 KiB FAT12, 19 members, SHA-256 `aa87d870c83e66cb470d9ea5db9bddf05049a39349e8c04660863b6609885549` |
| Q&A Write archive | `DeskMate-Q&A-Write/QWD.zip`, SHA-256 `aa62e0288470af13b65d32c69414176b723ba5dabb591dd8824f5d82ad98200e` |
| Campaign date | 2026-11-29 |

Every guest was a disposable clone created for this campaign under the
`nin002-` namespace, either from the sealed host or from a sealed Application
Library 002 application baseline. Each clone's disk was byte-identical to its
parent at creation. No baseline, manual-copy environment, or other campaign's
machine was modified; the parent hashes were re-read at the end of the
campaign and are unchanged (see [Private evidence](#private-evidence)).

Control used only 86Box's authenticated loopback socket on this campaign's own
port. The guests ran with visible windows. No host mouse or keyboard event was
injected, no production emulator file was changed, and no shared automation
code was modified.

## Installer investigation

### The five stages, separated

Application Library 002 treated "Desktop → Install" as if it should perform a
vendor file copy. The static evidence in the shipped binaries separates five
different operations that the earlier record ran together:

| Stage | Who performs it | Evidence |
| --- | --- | --- |
| Application registration | DeskMate Desktop's own `Install` menu command, `DESKTOP.PDM` | Strings `Create Menu`, `Menu title:`, `Program name:`, `Data file extension:`, `Please replace the disk containing the application you wish to install.`, `Could not find new application on floppy disk.`, `New application was not added to the Desktop. Maximum number of applications already exist.` |
| Installer invocation | The vendor's module or program, for example `A:\INSTALL.PDM` | Q&A Write's module prints its own welcome, destination and drive prompts |
| Media selection | The vendor installer, by its own disk test; DOS only supplies the drive | Q&A Write strings `A:\*.*`, `Please insert the disk labeled`, `Cannot find the installation disk in drive A:` |
| File copying | The vendor installer only | Q&A Write strings `Copying files...`, `Copying`, `Reading`, `Writing`, `Path not legal` |
| Runtime configuration | The vendor installer and, for a DeskMate module, the Desktop menu definition | The floppy's `DESKTOPD.CFG` names the menu title and program (`Q&A WRITE`, `QWD.PDM`) |

The Desktop's `Install` command is not a general installer. Its strings are
about replacing a disk, finding a new application on a floppy, and adding it
to the Desktop; it never mentions copying a program tree, a destination
directory, or a file count. A second `INSTALL.PDM`, the one at `C:\DOS`, is
**MS-DOS Install**: its strings are `This program will install
the MS-DOS utilities to the C:\DOS directory.`, `MS-DOS Install must be run
from a floppy disk drive.` and `Install Failed`. It is the DOS utilities
installer, not an application installer, and the name alone is misleading.

### Native registration

On a fresh clone with the Q&A Write working disk in A:, `F7` opened the
Desktop menu and a pointer gesture operated its first entry, `Install`. The
result is direct and checkable in the guest's own configuration file:

| Observation | Before | After |
| --- | --- | --- |
| `C:\DESKMATE\DESKTOP.CFG` bytes | 1,070 | 1,125 |
| SHA-256 | `456412de789cfe1680e2be9ae7ae057b10f7afa81548cc1e34f0e33cffed1899` | `92bf662eb4062e84497a09130d2c1a734f635fcbe294f70a636f32a854dda1ec` |
| Menu definitions | host set | host set plus `Q&A WRITE` with program `QWD.PDM` |
| Size difference | — | +55 bytes, exactly the floppy's `DESKTOPD.CFG` (55 bytes, SHA-256 `a55a4aae3e367ff7683c40c03eccd84c27acdc5c69c2f1fe199cbfe2d64d2fee`) |
| `C:\QWD` created | — | No |
| Program files copied | — | None |

The Desktop's `Display Menu` dialog then listed `Q&A WRITE` among the menus,
with an empty menu panel beside it. That is the "empty icon" of Application
Library 002: a registered menu whose program is not on the destination disk.
The registration succeeded; the installation never happened because no
vendor installer was run.

The same observation explains why the earlier campaign saw different menu
items than it aimed at. The Desktop drop-down's origin is not the same in
every state. With the menu opened by `F7` it starts below the menu bar (top
border at y=58, first text row 65–74 at 640×480). In other states the same
gesture hit `Display...` instead of `Install` at the row coordinates the
earlier campaigns reused. A row measured in one frame cannot be assumed in the
next; the recipe measures the open panel from a fresh frame before it clicks.

### Why the vendor installer still did not run

Q&A Write's `A:\INSTALL.PDM` contains its welcome text and its own disk
handling. Run natively with the working disk mounted and A: as the current
drive, it printed, before its welcome screen:

> Install cancelled
> Cannot find the installation disk in drive A:

This was reproduced twice, in separate sessions, with the media writable and
all 19 vendor members visible in `DIR`: once with the operator-chosen FAT label
`Q&A WRITE 1` and once with the label rewritten to `Q&A WRITE`. The installer
still rejected the disk. The test is therefore not satisfied by the drive
letter being current, by the member set, or by those labels.

What the test actually reads was not established. The module is a Turbo C
program whose string table is reachable only through its DGROUP relocations;
the failure path was not traced statically in this campaign. The plausible
identities that remain untested include a boot-sector serial or disk ID, a
directory name that the rebuilt image does not carry, and a BIOS-level media
test. A future attempt should trace the check (or capture the DOS calls) before
regenerating any media, rather than trying more labels.

**Consequence:** no vendor installation was qualified in this campaign, no
clean post-installation state exists, and no new baseline is claimed. The
previous manual-copy environments are preserved and unchanged.

## Graphical interaction

All gestures travelled through the qualified pointer facility. Every receipt
below separates socket acknowledgement, guest delivery, guest driver state,
and application action; none infers application action from a click's
acceptance. Captures stay private; the measurements are reproducible from the
recipes in the [graphical automation
runbook](graphical-automation-runbook.md#10-application-specific-navigation-recipes).

### What the receipts establish

| Observation | Title | Receipt | Interpretation |
| --- | --- | --- | --- |
| Eleven Down presses while the F7 Desktop menu was open produced frames identical to the first one (0 differing pixels) | DeskMate Desktop | Frames 002 and 003–013 of the `install` session, compared pixel by pixel | The open Desktop menu does not consume socket key events. The transport and driver are not at fault: the same keys worked at the DOS prompt and in other dialogs. |
| A single click on an open menu row paints its highlight but performs nothing; a double-click activates it | Form Finisher | `click_at(60, 90)`: 1 press, 1 release, screen unchanged, menu open, `Open` highlighted. `double_click_at(60, 90)`: 2 presses, 2 releases, 90 ms gap, `Open File` dialog | Application interpretation. Single click is selection, double-click is activation in this title. |
| A single click on `Install` highlighted the row; the activation gesture opened the Display Menu dialog | DeskMate Desktop | `click_at(400, 72)` → margin `(129,0,0)`; `double_click_at(400, 72)` → 2 presses, 2 releases → Display Menu | The pointer reached and selected a row; which row it was depended on the panel origin in that state. Activation is by double-click here too. |
| A pointer click in the page followed by typing inserts a stray glyph before the text | Q&A Write | Click at `(300, 210)`, capture; typing `ALPHA`; click at `(120, 140)`, capture; typing `BETA`; the second line renders a stray glyph before `BETA` | Application-side insertion on click. Keyboard-only entry avoids it. |
| The File menu opens on a double-click of its title; a single click on a row selects but does not activate; Save As could not be armed reliably | Express Publisher | `double_click_at(22, 45)` → menu; `click_at(56, 185)` → highlight on `Close`, menu still open; `double_click_at(55, 186)` → menu closed | Menu semantics are press/double-click driven, and the highlighted row can differ from the aimed row by a row or two while the pointer does not move. |
| `F2` opens the File menu; a pointer double-click on `New` leaves the menu open with no selection; typing after a page click does nothing | Print Magic | `tap F2` → File menu (About, New, Open, Save, Save As, Delete, Setup Printer, Print, Exit, Run). `double_click_at(40, 108)` → no highlight change, no dialog. Typing `TEST` after `click_at(320, 200)` → unchanged editor | The keyboard reaches the menu bar; pointer selection and page typing do not reach the application in this session. Unresolved. |

### The mis-activation finding, restated

The earlier campaigns reported that "the menu gesture activated the last item
rather than the aimed item". This campaign found two separate mechanisms, and
neither is a pointer-transport defect:

1. **Panel origin changes between states.** The drop-down is not anchored at a
   fixed screen offset. Coordinates measured with an `F7`-opened menu hit other
   rows when the menu was opened by a pointer press, and the same absolute row
   can select `Display...` where the earlier session saw `Install`.
2. **The highlight is the activation target, not the pointer.** In these menus
   the release (or the second click) acts on the row that is highlighted. A
   row highlighted before the last aiming step remains the target while the
   pointer moves, so an aimed row can activate a neighbour.

The corrective recipe is the same for both: open the menu, read the panel and
its rows from a **fresh frame**, step or aim, confirm the intended row's
highlight in a fresh frame immediately before the activating event, and only
then activate. `Pointer.menu_drag` implements the verification and cancellation
half of that, but it assumes the menu opens on title press; it does not hold on
the title long enough for the Desktop's press-dwell menu, and it clears a held
button if a caller uses `move_to` during the gesture. Both are recorded as
recipe limits, not patched here: the campaign did not demonstrate a general
defect in shared code and did not change it.

## What is qualified, and what is not

Qualified in this campaign:

- The Desktop `Install` command registers a menu from the floppy's
  `DESKTOPD.CFG`; it copies no program files. Reproduced with a byte-level
  configuration diff.
- The empty-menu outcome follows from registering an application whose program
  is absent, and is visible in the `Display Menu` dialog.
- Form Finisher activation: single click selects, double-click activates.
- Q&A Write: a pointer click in the page inserts a stray glyph at the caret.
- Print Magic: `F2` opens the File menu; pointer selection does not.
- Express Publisher: the File menu opens on a title double-click; pointer
  selection alone does not activate; the highlight can differ from the aimed
  row.

Not qualified:

- Any vendor installation. Q&A Write's `INSTALL.PDM` stops at its disk check.
- Express Publisher's `Save As` dialog and its filename-field caret behaviour
  were not reached in this campaign; Application Library 002's finding stands
  unchanged and untested here.
- Print Magic's editor input path: both keyboard and pointer entry failed in
  this session and the cause is not established.
- A clean post-installation state and smoke-tested state for a new vendor
  installation: none exists, because no vendor installation completed.

## Reusable procedures

The application-specific recipes, including the Desktop registration
procedure and the per-title activation rules, are in the [graphical automation
runbook](graphical-automation-runbook.md#10-application-specific-navigation-recipes).
They are written as measurements of one build at 640×480, not as protocol.

## Blocker inventory

| Blocker | Exact evidence | Ruled out | Still open | Do not repeat |
| --- | --- | --- | --- | --- |
| Q&A Write `INSTALL.PDM` aborts before its welcome with `Cannot find the installation disk in drive A:` | Reproduced twice: A: current, 19 members visible, writable media; labels `Q&A WRITE 1` and `Q&A WRITE` | Drive letter, member set, those two labels | The disk identity the module tests (serial, directory, BIOS media) | Do not try more labels or re-run the same command without tracing the check |
| Desktop menu row targeting | `Install` row highlighted at one panel origin; `Display Menu` opened from the same absolute row in another state | Pointer delivery (presses/releases counted), driver state | A stable per-state origin rule; the campaign used per-frame measurement instead | Do not reuse absolute rows across sessions or open methods |
| Desktop menu keyboard input | 11 Down presses, 0 pixel change | Transport, driver (keys work elsewhere) | Whether any key reaches this menu in another state | Do not send repeated keys to the open menu |
| Express Publisher `Save As` | Highlight on `Close` for an aim at `Save As`; second click closed the menu; `Ctrl+S` chord produced no dialog | Pointer delivery | A verified highlight recipe for this menu, and the filename field | Do not click `Save As` again without a measured highlight |
| Print Magic input | `F2` opens File; pointer double-click on `New` does not select; typing after a page click does nothing | Menu open path (keyboard works) | Which event the editor and menu rows consume | Do not repeat the pointer gestures in the editor |
| No vendor installation | No installer reached its copy stage | — | An identified disk-identity check or a verified complete vendor disk | Do not claim a vendor-installed tree or preserve a manual copy as one |

## Private evidence

Complete captures, guest images, extracted binaries and session drivers are
outside Git under the campaign's private evidence directory. Published here are
identities, hashes, prompt strings and measurements only.

| Item | Value |
| --- | --- |
| Host clone used for the failed vendor attempt | `nin002-qawrite.img` |
| Registration-state image | `nin002-install.img`, SHA-256 `123ccff3bb0648c8baba5e16c73ba42e623847fabd0787a5c5d4f0f226404230` (host clone with the `Q&A WRITE` menu registered, no program) |
| Application probe clones | `nin002-qwapp`, `nin002-ffapp`, `nin002-exapp`, `nin002-pmapp`, disks byte-identical to their sealed parents |
| Parent baselines (unchanged) | host `cd530f8f…`, Q&A Write `ca0af05d…`, Form Finisher `b0d0ba30…`, Express Publisher `a61e66ee…`, Print Magic `2d96a7a4…` |
| Capture inventory (PNG frames) | `install` 103, `qawrite` 9, `ffapp` 9, `qwapp` 5, `exapp` 27, `pmapp` 9, `reg` 22 |

The evidence directory also holds the extracted `DESKTOP.PDM` strings table,
the extracted Q&A Write `INSTALL.PDM`, `DESKTOP.CFG` before and after, and the
session receipts (`session-b.json`, `session-c.json`, `registration*.json`,
`measured-install.json`, `state-hashes.json`).

## Reproduction

```bash
# clone the sealed host into this campaign's namespace and boot it visibly
python tools/campaign.py            # private helper; refuses existing targets
python tools/86box_launch.py --machine <nin002 clone> --port 8781 --mode visible
# in the guest
MOUSE
MDIAG
CD \DESKMATE
DESK
# from the client: F7 (0x41), then aim by a row measured in a fresh frame
```

The private helpers used for the sessions (`tools/probe.py`,
`tools/dwell_menu.py`, `tools/measured_install.py`) are campaign drivers, not
repository automation. They call the existing client and pointer APIs
unchanged.

## Checks run for this campaign

Recorded with the pull request; see the campaign handoff for results.

- Portable tests for the automation pointer and client (unchanged by this
  campaign, run to confirm no regression).
- `tools/audit_repository.py` for the repository and licensing audit.
- `tools/check_reference_pages.py` for the changed reference pages.
- Website tests and build.
- Targeted browser qualification for the changed routes, if any route changed.

## Limits

- One DeskMate 3.05 build at 640×480 on a Tandy 1000 RSX; menu rows, panel
  origins and activation are measurements of that configuration.
- The vendor installer's disk test was not traced; the blocker is honest and
  narrow, not a claim that the media are wrong.
- Express Publisher's Save As dialog and Print Magic's editor were not
  qualified; the earlier findings for those two paths stand, untested here.
- No vendor installation completed, so no clean install or smoke-tested
  post-installation state is preserved.
- Guest emulated time, not host time, drives every measurement; receipts
  report the emulator's own clock.
