# Q&A Write 1.00 for DeskMate

Q&A Write is Symantec's word processor for DeskMate, and the first package that
campaign `application-library-002` qualified end to end with the graphical
input facility. Its media identity, artifact extraction, and qualification
states are recorded in the
[campaign receipts](../evidence/application-library-002/qualification-receipts.json)
as `receipt.qawrite.100`. It writes its own documents, reopens them after a
full restart, and keeps its program files in a directory of its own. Its
vendor installer did not run, so the installation is a manual copy and is
recorded as such.

## Identity

| Item | Value |
| --- | --- |
| Product | Q&A Write for DeskMate |
| Observed release | 1.00 |
| Private archive | `DeskMate-Q&A-Write/QWD.zip` |
| Archive SHA-256 | `aa62e0288470af13b65d32c69414176b723ba5dabb591dd8824f5d82ad98200e` (223,748 bytes) |
| Working media | `qwd-disk1.img`, one 720 KiB FAT12 image, 19 members |
| Media SHA-256 | `aa87d870c83e66cb470d9ea5db9bddf05049a39349e8c04660863b6609885549` |
| Architecture | Native DeskMate application module with its own resource files |
| Destination | `C:\QWD` |
| Launcher | `QWD` from the program directory |
| Native document | `.W` style short names, no forced extension |
| Baseline | `applib-002-qawrite-20261128` (private) |
| Stopped disk SHA-256 | `ca0af05d030d1ae3aa44fbfdfa8fe4d50b305b3a2f244720f9ae204a841daa5e` |
| Qualification | Manual-copy installation, native launch, native document, verified cold reopen |

The archive is a single program disk. Its members are the application module,
its `.RES` resources, and the DeskMate help and desktop configuration files that
a native module expects; there is no separate runtime, so the package installs
into an existing DeskMate 03.05 environment.

## Installation

The campaign attempted the vendor procedure twice and both attempts are part of
the record:

1. DeskMate's own F7 Desktop → Install accessory opened a menu slot and then
returned to the desktop with an empty icon in this tested configuration.
Repeated attempts produced the same result: the accessory registers a slot, but
the vendor file copy never runs. A later campaign confirmed why: the Desktop's
`Install` command is an application *registration*, and it writes the floppy's
`DESKTOPD.CFG` menu fields into `C:\DESKMATE\DESKTOP.CFG` — a previously empty
menu slot plus one appended 55-byte record — while copying no program files, so
a registered menu without its program renders as an empty panel. See the [native installer and graphical navigation 002
report](../research/native-installer-navigation-002.md#installer-investigation)
for the byte-level diff. 2. Running the application's installer module
directly, `INSTALL.PDM`, printed `Cannot find the installation disk in drive
A:` although the media were mounted, writable, and the current drive was A:.
That abort was reproduced in the later campaign with a second volume label and
remains the blocking vendor-installer failure.

With no working vendor path, the program files were copied from the working
media into `C:\QWD` and the application was launched from there. That is a
manual copy, not a completed vendor-installer qualification, and the registry
records `installed: false` with `manual_copy_installation: true` for it. The
later campaign did not change this state: it preserved the manual-copy
environment, qualified the registration step separately, and left the vendor
installer blocked at its own disk-identity check.

## Native workflow

The launcher opened Q&A Write's own editing screen. The campaign typed a short
fictional letter, one line at a time, and reached the application's save path
through its Exit prompt ("Save changes?" → Yes → `Save As`), because the menu
gesture used in this session activated the last item in the menu (`Exit`)
rather than the aimed row. The earlier
[graphical input qualification](../research/graphical-input-qualification-001.md)
reported the same behaviour, and this campaign did not establish whether it
arises in the gesture's construction or in the application's own menu handling.
It is recorded as an observed gesture outcome for these titles, not as a defect
in the pointer transport: the same transport activated aimed rows on
double-click in [Form Finisher](application-library-form-finisher.md), and
keyboard accelerators reached menus where the pointer did not.

| Observation | Value |
| --- | --- |
| Document written | `C:\QWD\SYNTH01` |
| Bytes | 1,031 |
| SHA-256 | `74c5ddda23402400ea48ae0d8eef1c20c76fdf28c2cd11e017ebfa0ed0fa8a17` |
| Extracted text | Contains every typed line of the letter |
| Cold reopen | After a hard reset and a fresh launch, the title bar read `Q&A Write - C:\QWD\SYNTH01` |

The saved file was extracted from the stopped image and inspected, so the
document content is verified independently of the screenshot that shows it. The
artifact identity, the extraction, and the capture inventory are recorded in
the [campaign receipts](../evidence/application-library-002/qualification-receipts.json).

## Input notes

- `Esc` exits the editor; the exit prompt is the reliable route to `Save As`
  in this session.
- `Ctrl+O` opens a file dialog rather than a new document, which is worth
  remembering before an attempt is read as a failed command.
- Clicking the page area with the pointer inserts stray characters at the
  caret. Text entry in this application should stay on the keyboard path.
- No per-gesture pointer receipt was retained for these menu gestures, so a
  verified highlight state before release is not claimed; see the
  [graphical input observations](../evidence/application-library-002/README.md#graphical-input-observations).

## Limitations

- No vendor installer ran; the installation is a manual file copy.
- No printing was attempted.
- Import and export functions, and the `DMQNAFNT.TXT` font-import note carried
  over from the 001 queue, remain unexamined.

## Research opportunities

- Compare a Q&A Write document with DeskMate Text and
  [HomeWord II 1.20](application-library-homeword-ii.md) documents of similar
  content.
- Determine whether the application module loads against the host DeskMate
  runtime resources or carries its own copies.

## Sources

- Private TVDog mirror, `DeskMate-Q&A-Write/QWD.zip`, SHA-256 as recorded above.
- Q&A Write native editor and title bar, observed in the guest in the campaign
  session recorded in
  [application library 002 evidence](../evidence/application-library-002/README.md).
