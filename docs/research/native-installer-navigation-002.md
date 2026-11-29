# Native installer and graphical navigation 002

Campaign `native-installer-navigation-002` resolved the shared installer
navigation blocker that Application Library 002 recorded, identified what
DeskMate's own Desktop → Install command actually does, and measured five
application-specific interaction behaviours with the qualified pointer
facility. It did **not** complete a vendor application installation: the one
vendor installer it exercised stopped at its own disk-identity check, and that
blocker is recorded precisely rather than worked around.

Status: Desktop → Install is a **registration** command, not a file-copying
installer; its empty-icon outcome is explained and reproduced. Q&A Write's
vendor `INSTALL.PDM` still refuses to start from rebuilt media. Form Finisher
activation, Q&A Write click insertion, Express Publisher menu activation, and
Print Magic input were measured; Express Publisher's filename field and
Print Magic's editor remain unresolved. The registration *outcome* is
established twice; a repeatable, highlight-verified registration *procedure* is
not, and this report qualifies it as incomplete.

## Identities

| Item | Value |
| --- | --- |
| Campaign | `native-installer-navigation-002` |
| Base commit | `ba39b64` (current `main` at campaign start, after Application Library 002, PR #232) |
| Reconciled `main` | `95c92376` (merged PR #234) merged into the campaign branch before this revision |
| Campaign branch | `freebuff/native-installer-navigation-002` |
| Emulator | `86Box.exe`, 86Box 7.0, automation protocol 1, unchanged production build |
| Executable SHA-256 | `e7e1244588ea721aa239564a43fa2636611ae965ea8431672fdc06d8c12c280d` |
| Sealed host parent | `applib-001-host-desk305-20261128`, disk SHA-256 `cd530f8f9cbb7fd550d5af69632bdb0480d5eca0a5426c654bcb58d40cb32e41` |
| Guest machine | Tandy 1000 RSX, 640×480, DOS 5.00, DeskMate 3.05 |
| Pointer | PS/2 mouse, Logitech Mouse 6.00, resident `MDIAG` diagnostic |
| Q&A Write media | `qwd-disk1.img`, 720 KiB FAT12, 19 members, SHA-256 `aa87d870c83e66cb470d9ea5db9bddf05049a39349e8c04660863b6609885549` |
| Q&A Write archive | `QWD.zip`, SHA-256 `aa62e0288470af13b65d32c69414176b723ba5dabb591dd8824f5d82ad98200e` |
| Campaign date | 2026-11-29 |

Every SHA-256 in this report and in the [machine-readable
receipts](../evidence/native-installer-navigation-002/receipts.json) was
recomputed from the preserved file for the revision of this report, including
the 55-byte floppy fragment, the before/after configuration pair, the archive,
the seven disk images and the emulator executable. The receipts name the
preserved file each digest belongs to.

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

On a clone of the sealed host with the Q&A Write working disk in A:, `F7`
opened the Desktop menu and a pointer gesture was aimed at its first entry,
`Install`. What the retained evidence establishes is the **outcome** in the
guest's own configuration file:

| Observation | Before | After |
| --- | --- | --- |
| `C:\DESKMATE\DESKTOP.CFG` bytes | 1,070 | 1,125 |
| SHA-256 | `456412de789cfe1680e2be9ae7ae057b10f7afa81548cc1e34f0e33cffed1899` | `92bf662eb4062e84497a09130d2c1a734f635fcbe294f70a636f32a854dda1ec` |
| Menu definitions | 17 defined records and one empty 55-byte slot | the 17 records, the filled `Q&A WRITE` slot, and one appended 55-byte record of type `FE` |
| `C:\QWD` created | — | No |
| Program files copied | — | None |

The registration reproduced on two independent clones. `nin002-install.img`
and `nin002-reg.img` were each created from the sealed host (`cd530f8f…`,
whose `DESKTOP.CFG` is `456412de…`), and the preserved images now carry
`C:\DESKMATE\DESKTOP.CFG` = `92bf662e…`, re-extracted and re-hashed from both
images for this revision.

The Desktop's `Display Menu` dialog then listed `Q&A WRITE` among the menus,
with an empty menu panel beside it. That is the "empty icon" of Application
Library 002: a registered menu whose program is not on the destination disk.
The registration succeeded; the installation never happened because no
vendor installer was run.

[Install row highlighted in the F7-opened Desktop menu](../../website/src/assets/reference/native-installer-002/ui.native-installer-002.desktop-menu-install-highlighted.png)
·
[Display Menu after registration, with Q&A WRITE and an empty panel](../../website/src/assets/reference/native-installer-002/ui.native-installer-002.display-menu-empty-panel.png)

### What the +55 bytes actually contain

The configuration is a short header, 55-byte fixed menu records, and an
18-byte zero tail. The floppy's `DESKTOPD.CFG` is 55 bytes as well, but the
file was not copied into the configuration wholesale; the preserved bytes show
a more specific change:

| Region | Before | After |
| --- | --- | --- |
| Header length word, offset 8, little-endian | `0x0424` = 1,060 | `0x045B` = 1,115 |
| Menu slot at offset 997 (`46 11 00 01 00 00`) | empty: title byte `FF`, remaining bytes zero | title field at offset 1,003 is `51 26 41 20 57 52 49 54 45 00 00` (`Q&A WRITE`); program field at offset 1,014 is `51 57 44 2E 50 44 4D 00 00 00 00 00` (`QWD.PDM`) |
| Bytes 1,052–1,106 | the file ended at 1,070 with 18 zero bytes | a new record: `46 FE 00 01 00 00 FF 00 3A 5C` then 45 zero bytes |
| Final 18 zero bytes | offsets 1,052–1,069 | offsets 1,107–1,124 |

Within the original 1,070 bytes exactly 23 bytes changed: the length word, the
filled title and program fields, and the six bytes of the appended record that
fall inside the old file length. The floppy's first 23 bytes — its 11-byte
title field and 12-byte program field — reappear **verbatim** at offset 1,003.
The floppy's own trailing block is `46 FE 03 01 00 00`; the appended record
begins `46 FE 00 01 00 00 FF 00 3A 5C`, so the appended record is not that
block byte for byte, and the floppy's remaining 32 bytes are not copied at all.

Two corrections follow for the earlier wording of this campaign record:

- The floppy's `DESKTOPD.CFG` is the **input** whose two string fields are
  written into an existing empty slot; it is not appended or copied as a file.
- The +55-byte growth is the appended type-`FE` record. Its size equals the
  floppy's because one Desktop menu record and this `DESKTOPD.CFG` are both 55
  bytes; that is a size coincidence, not a copy.

Whether the type-`FE` record is derived from the floppy's trailing block or
written independently by the Desktop was not established.

### The registration procedure is not qualified

The retained evidence does not establish a repeatable, highlight-verified
recipe for this command, so none is offered. Three specific gaps:

- **The gesture receipt is missing.** The one run that recorded a pointer
  gesture with a highlight check immediately before release wrote
  `session-b.json`; that file is absent from the evidence directory, as are
  `registration.json` and `registration2.json`. The surviving session receipts
  for this campaign (`registration3.json`, `measured-install.json`, and the
  `dd`/`dm`/`td` pointer probes) belong to later attempts on an
  already-registered clone, not to the run that produced the configuration
  change.
- **The surviving highlight check does not identify a row.** It samples a
  single panel-margin pixel, `(352, y)`, for the highlight colour
  `(129, 0, 0)`. That colour reports "a row in this panel is highlighted"; it
  carries no row label and no row index.
- **The same coordinates selected one row and activated another.** In
  `registration3.json` a click at `(400, 72)` left `(129, 0, 0)` at the
  margin, and the frame shows the `Install` row itself carrying the highlight.
  A double-click at the same point then opened `Display Menu`: the frame
  captured immediately afterwards shows the drop-down dismissed, and the next
  settle frame (500 emulated ms later) shows the dialog. Nothing else was
  delivered between the selecting click and the double-click, so the row under
  the activating press was not the row that had been highlighted.

[The selecting frame: Install highlighted at (400, 72)](../../website/src/assets/reference/native-installer-002/ui.native-installer-002.desktop-menu-install-highlighted.png)
·
[The activating frame's result: Display Menu, from the same point](../../website/src/assets/reference/native-installer-002/ui.native-installer-002.display-menu-from-same-point.png)

Two mechanisms are consistent with that pair — the double-click's first press
dismissing the `F7` panel and the pointer press re-opening it at a different
origin, or the highlight being carried from an earlier press while the press
lands on another row. This campaign did not separate them, and the earlier
"the menu activated the last item" report is not evidence for either.

What would qualify a recipe: read the open panel from a fresh frame, take the
intended item's **rendered label** and its band geometry from that frame, aim
at the band's centre in a second fresh frame, and confirm the same label is
still the highlighted row immediately before the activating event — then
confirm the outcome in the guest's files (the configuration delta) rather than
on the screen. That sequence was proposed but not demonstrated end to end with
retained receipts, so it is recorded here as the missing qualification, not as
a procedure.

### Why the vendor installer still did not run

Q&A Write's `A:\INSTALL.PDM` contains its welcome text and its own disk
handling. Run natively with the working disk mounted and A: as the current
drive, it printed, before its welcome screen:

> Install cancelled
> Cannot find the installation disk in drive A:

[The vendor installer's abort](../../website/src/assets/reference/native-installer-002/ui.native-installer-002.qawrite-installer-cancelled.png)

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

All gestures travelled through the qualified pointer facility. The receipts
separate socket acknowledgement, guest delivery, guest driver state and visible
framebuffer response. None of them observes what the application did with an
event internally; the columns below say which of those each row establishes.

### What the receipts establish

| Observation | Title | Receipt | What it establishes |
| --- | --- | --- | --- |
| Eleven Down presses while the F7 Desktop menu was open produced frames identical to the first one (0 differing pixels) | DeskMate Desktop | Frames 002 and 003–013 of the `install` session, compared pixel by pixel | The taps were sent through the client path that produced visible changes elsewhere in these sessions; no per-key delivery receipt was retained. There was **no visible response**. Zero differing pixels does not show that the menu declined the keys: keys may not have reached it, or may have been consumed without a redraw. |
| A single click on an open menu row paints its highlight but performs nothing; a double-click activates it | Form Finisher | `click_at(60, 90)`: 1 press, 1 release, menu open, `Open...` highlighted. `double_click_at(60, 90)`: 2 presses, 2 releases, 90 ms gap, `Open File` dialog | Button transitions reached the guest driver; the visible highlight and the dialog are the application's response. Single click selects, double-click activates in this title. |
| A single click on `Install` highlighted the row; the activation gesture opened the Display Menu dialog | DeskMate Desktop | `click_at(400, 72)` → margin `(129,0,0)`, capture shows `Install` highlighted; `double_click_at(400, 72)` → 2 presses, 2 releases → Display Menu | The click reached the guest driver and the application highlighted a row whose label is visible in the frame. Which row the activating press addressed is **not** established by the margin colour; the dialog that opened is the only observable outcome. |
| A pointer click in the page followed by typing leaves a stray glyph before the text | Q&A Write | Click at `(300, 210)`, capture; typing `ALPHA`; click at `(120, 140)`, capture; typing `BETA`; the second line renders a stray glyph before `BETA` | The click produced a visible application response. That the response is caret placement, and that the glyph is an application insertion artefact, is an interpretation of the rendered output, not a measured event consumption. |
| The File menu opens on a double-click of its title; a single click on a row selects but does not activate; Save As could not be armed reliably | Express Publisher | `double_click_at(22, 45)` → menu; `click_at(56, 185)` → highlight on `Close`, menu still open; `double_click_at(55, 186)` → menu closed | Visible menu open, visible highlight, visible close. The highlight following a press rather than the pointer's final position is observed in the frames; the row that a later press activates was not verified with a label. |
| `F2` opens the File menu; a pointer double-click on `New` leaves the menu open with no selection; typing after a page click leaves the editor unchanged | Print Magic | `tap F2` → File menu (About, New, Open, Save, Save As, Delete, Setup Printer, Print, Exit, Run). `double_click_at(40, 108)` → no highlight change, no dialog. Typing `TEST` after `click_at(320, 200)` → unchanged editor | The keyboard path reaches the menu bar. For the pointer and typing attempts there was **no visible response**; whether the events were consumed without a visible effect, or never reached the application's input path, was not established. |

[Form Finisher: Open... highlighted after one click](../../website/src/assets/reference/native-installer-002/ui.native-installer-002.formfinisher-open-highlighted.png)
·
[Form Finisher: Open File opened by the double-click](../../website/src/assets/reference/native-installer-002/ui.native-installer-002.formfinisher-open-dialog.png)

[Q&A Write: the stray mark before BETA](../../website/src/assets/reference/native-installer-002/ui.native-installer-002.qawrite-stray-glyph.png)
·
[Express Publisher: Save highlighted while the pointer is on Save As...](../../website/src/assets/reference/native-installer-002/ui.native-installer-002.express-highlight-off-row.png)

### The mis-activation finding, restated

The earlier campaigns reported that "the menu gesture activated the last item
rather than the aimed item". This campaign found two separable observations,
and they support different strengths of claim:

1. **A coordinate cannot be assumed to address the same row in another
   state.** The `F7`-opened panel is drawn directly below the menu bar in the
   retained frames. The campaign did not retain a comparable frame of a
   pointer-opened panel, so it cannot show that the panel's origin moves; what
   it does show is that a point which highlighted `Install` did not activate
   `Install`.
2. **The activating event targets the highlighted row, and the highlight can
   come from a press rather than from the pointer's final position.** Form
   Finisher and Express Publisher each show a row highlighted after a press and
   a later event acting on that highlighted row. On the Desktop, the selecting
   frame and the activating frame did not agree, and the retained evidence does
   not show why — whether the panel was re-opened at another origin or the
   activation followed a different highlight remains unseparated.

The corrective practice is the same for both: measure the panel and the
intended row's label from a **fresh frame**, confirm that same label is the
highlighted row in another fresh frame immediately before the activating
event, and only then activate. `Pointer.menu_drag` implements the verification
and cancellation half of that, but it assumes the menu opens on title press; it
does not hold on the title long enough for the Desktop's press-dwell menu, and
it clears a held button if a caller uses `move_to` during the gesture. Both are
recorded as recipe limits, not patched here: the campaign did not demonstrate a
general defect in shared code and did not change it.

## What is qualified, and what is not

Qualified in this campaign:

- The Desktop `Install` command registers a menu from the floppy's
  `DESKTOPD.CFG` and copies no program files; the byte-level configuration
  change above, reproduced on two clones.
- The empty-menu outcome follows from registering an application whose program
  is absent, and is visible in the `Display Menu` dialog.
- Form Finisher activation: single click selects, double-click activates, with
  press/release counts and the resulting dialog.
- Q&A Write: a pointer click in the page changes the rendered text at the
  click position.
- Print Magic: `F2` opens the File menu.
- Express Publisher: the File menu opens on a title double-click; a single
  click highlights a row and can highlight a different row from the one aimed
  at; a second click activates the menu, not necessarily an item.

Not qualified:

- A repeatable, highlight-verified **registration procedure**. The activating
  gesture's receipt is missing, the surviving margin-colour check cannot
  identify a row, and the retained sequence selected one row and activated
  another. See [The registration procedure is not qualified](#the-registration-procedure-is-not-qualified).
- Any vendor installation. Q&A Write's `INSTALL.PDM` stops at its disk check.
- Express Publisher's `Save As` dialog and its filename-field caret behaviour
  were not reached in this campaign; Application Library 002's finding stands
  unchanged and untested here.
- Print Magic's editor input path: neither pointer nor keyboard entry produced
  a visible change, and the cause is not established.
- A clean post-installation state and smoke-tested state for a new vendor
  installation: none exists, because no vendor installation completed.

## Reusable procedures

The application-specific recipes are in the [graphical automation
runbook](graphical-automation-runbook.md#10-application-specific-navigation-recipes).
The Desktop registration entry there is marked incomplete; the per-title
activation rules are measurements of one build at 640×480, not protocol.

## Blocker inventory

| Blocker | Exact evidence | Ruled out | Still open | Do not repeat |
| --- | --- | --- | --- | --- |
| Q&A Write `INSTALL.PDM` aborts before its welcome with `Cannot find the installation disk in drive A:` | Reproduced twice: A: current, 19 members visible, writable media; labels `Q&A WRITE 1` and `Q&A WRITE` | Drive letter, member set, those two labels | The disk identity the module tests (serial, directory, BIOS media) | Do not try more labels or re-run the same command without tracing the check |
| Desktop registration procedure | Activating gesture's receipt (`session-b.json`) absent; margin-pixel highlight `(129,0,0)` at `(352, y)`; select at `(400,72)` then activate at the same point opened `Display Menu` | Pointer delivery (press/release counts), the configuration outcome (two clones, `92bf662e…`) | A label-verified row check immediately before the activating event | Do not present the `(400, 72)` sequence as a registration recipe, and do not read the margin colour as row identity |
| Desktop menu row targeting | `Install` row highlighted after a click at `(400, 72)`; `Display Menu` opened by a double-click at the same point | Pointer delivery (presses/releases counted), driver state | Which mechanism moved the target (panel re-origin or carried highlight); a stable per-state origin rule | Do not reuse absolute rows across sessions or open methods |
| Desktop menu keyboard input | 11 Down presses, 0 differing pixels | Nothing about application consumption | Whether keys reach this menu, and whether it consumes them without a redraw | Do not send repeated keys to the open menu expecting a visible change |
| Express Publisher `Save As` | Highlight on `Close` for an aim at `Save As`; `Save` highlighted with the pointer on `Save As...`; second click closed the menu; `Ctrl+S` chord produced no dialog | Pointer delivery | A verified label recipe for this menu, and the filename field | Do not click `Save As` again without a label-verified highlight |
| Print Magic input | `F2` opens File; pointer double-click on `New` produces no visible selection; typing after a page click produces no visible change | Menu open path (keyboard works) | Whether the editor and menu rows consume these events at all | Do not repeat the pointer gestures in the editor |
| No vendor installation | No installer reached its copy stage | — | An identified disk-identity check or a verified complete vendor disk | Do not claim a vendor-installed tree or preserve a manual copy as one |

## Private evidence

Complete captures, guest images, extracted binaries and session drivers are
outside Git under the campaign's private evidence directory. Published here are
identities, hashes, prompt strings, measurements and the eight selected figures
linked above. The full 184-frame capture set is not published.

| Item | Value |
| --- | --- |
| Host clone used for the failed vendor attempt | `nin002-qawrite.img`, SHA-256 `3f2c5b3bc4d24643b3496e6b0bc149b3d8436de20c9ac03ec480f54688fadda6` |
| Registration-state images | `nin002-install.img`, SHA-256 `123ccff3bb0648c8baba5e16c73ba42e623847fabd0787a5c5d4f0f226404230`; `nin002-reg.img`, SHA-256 `dd47702fcb4f286b00b253c2561b87f12fc026bc7ab57e2267e03d8791a75d31`; both carry `DESKTOP.CFG` `92bf662e…` and no program files |
| Application probe clones | `nin002-qwapp` (`ca0af05d…`, unchanged), `nin002-ffapp` (`b0d0ba30…`, unchanged), `nin002-exapp` (`5afba772…`), `nin002-pmapp` (`2d96a7a4…`, unchanged) |
| Parent baselines (unchanged) | host `cd530f8f…`, Q&A Write `ca0af05d…`, Form Finisher `b0d0ba30…`, Express Publisher `a61e66ee…`, Print Magic `2d96a7a4…` |
| Capture inventory (PNG frames) | `install` 103, `qawrite` 9, `ffapp` 9, `qwapp` 5, `exapp` 27, `pmapp` 9, `reg` 22 |

The evidence directory also holds the extracted `DESKTOP.PDM` strings table,
the extracted Q&A Write `INSTALL.PDM`, `DESKTOP.CFG` before and after, and the
session receipts that were retained (`session-a.json`, `session-c.json`,
`dd1.json`, `dd2.json`, `dm1.json`, `dm2.json`, `td1.json`,
`registration3.json`, `measured-install.json`, `state-hashes.json`,
`session-q.json`). It does not hold `session-b.json`, `session-d.json`,
`registration.json` or `registration2.json`; the campaign scripts that would
have written the first two are present, and the missing receipts are the reason
the registration procedure is not qualified.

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
# from the client: F7 (0x41); read the panel's rows and labels from a fresh
# frame, aim at the row's band, and re-check that label before activating
```

The private helpers used for the sessions (`tools/probe.py`,
`tools/dwell_menu.py`, `tools/measured_install.py`) are campaign drivers, not
repository automation. They call the existing client and pointer APIs
unchanged.

## Checks run for this campaign

Results for this revision, on the branch merged with `main` at `95c92376`:

- **Identity verification.** Every SHA-256 in this report and in `receipts.json`
  recomputed from the preserved file; the before/after configuration
  re-extracted from the preserved guest images. All matched; the 55-byte
  fragment's published digest was corrected (it was one character short).
- **Registration delta.** Re-derived from the two preserved files: 23 differing
  bytes inside the original length, one 55-byte record appended, header length
  word +55, all other bytes unchanged.
- `tools/audit_repository.py`: passed, 4,413 source files, 140 documentary site
  images (the eight new figures included), 343 fixtures, 558 comparison
  artefacts.
- `tools/check_reference_pages.py`: 65 valid staged pages.
- `website` tests: 55 passed. Build: 76 files written.
  `scripts/check_generated_site.py`: 73 HTML pages, 3,828 internal references,
  0 issues.
- No site route or page body changed in this revision (the figures are
  manifest-declared report evidence, not injected page figures), so no browser
  route check was run.
- The portable pointer/client suite and `ruff` were not re-run: no Python
  automation code changed in this revision.

## Limits

- One DeskMate 3.05 build at 640×480 on a Tandy 1000 RSX; menu rows, panel
  origins and activation are measurements of that configuration.
- The registration gesture was not recorded end to end: the receiving run's
  receipt is missing, and the surviving attempts measured geometry on an
  already-registered clone.
- The vendor installer's disk test was not traced; the blocker is honest and
  narrow, not a claim that the media are wrong.
- Express Publisher's Save As dialog and Print Magic's editor were not
  qualified; the earlier findings for those two paths stand, untested here.
- No vendor installation completed, so no clean install or smoke-tested
  post-installation state is preserved.
- Guest emulated time, not host time, drives every measurement; receipts
  report the emulator's own clock.
