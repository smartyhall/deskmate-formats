# Print Magic 1.1 for DeskMate

Print Magic produces cards, banners, and decorated pages on a DeskMate host.
Campaign `application-library-002` installed a copy, launched the application,
and stopped there: the editor ignored the input paths available to the
campaign, so no document was written. The
[campaign receipts](../evidence/application-library-002/qualification-receipts.json)
record that boundary as `receipt.printmagic.110`, together with the retained
observations. The record below is honest about it.

## Identity

| Item | Value |
| --- | --- |
| Product | Print Magic for DeskMate |
| Observed release | 1.1 |
| Private archive | `DeskMate-Print-Magic/pm.zip` |
| Archive SHA-256 | `3dc544dbd6d6c7ecaa61cfb64717d1895a4c38e983a3fd309132153b2b05c90b` (368,836 bytes) |
| Working media | `printmagic-disk1.img`, one 720 KiB FAT12 image, 66 members |
| Media SHA-256 | `63ba3b1f7c194cf477694455d34e7bbb6b9c68eb8163ca3e6044cb210162c132` |
| Architecture | Native DeskMate application module with artwork and font resources |
| Destination | `C:\PRINTMAG` |
| Launcher | `PM` from the program directory |
| Baseline | `applib-002-printmagic-20261128` (private) |
| Stopped disk SHA-256 | `2d96a7a40b3151b473c4150dd6b8eb8b13a923af1cce2ce5d1e022e49fb9f5e5` |
| Qualification | Manual-copy installation, native launch, no document |

The archive is a single program disk with the application's artwork and font
resources. It installs into an existing DeskMate environment rather than
carrying a runtime.

## Installation

The vendor accessory was attempted and captured, and produced no file copy, as
with the other manual copies in this campaign in this tested configuration. The
program files were copied from the working media into `C:\PRINTMAG`, and `PM`
was launched from there. The copy is a manual installation.

## Native launch

`PM` reached Print Magic's own editing screen and its title bar read
`Print Magic - (Untitled)`. That is the full extent of what this campaign
verified. In this session, typing left the editor unchanged, and pointer
gestures on the menu bar opened menus that then ignored the aimed row. The
application's card and banner templates were never reached, so nothing is
recorded about them either way.

The failure is recorded as an unresolved input path for this title. It is not
presented as a defect in the pointer transport: the same transport aimed and
activated items in the other four applications in the same configuration, and
this session retained no per-gesture receipt that would separate a wrong
target from an ignored event. A later campaign added a receipted `F2` test:
the File menu opened from the keyboard, a pointer double-click on `New` left
the menu open with no selection, and typing after a page click left the editor
unchanged. That separates the keyboard path, which opened the menu, from the
pointer and typing paths, which produced no visible response; it does not show
whether those events reached the application and were consumed without a
visible effect, or never reached it. The failure stays an absence of visible
response for those paths, not a proven application decision, and it remains
unresolved. See the [native installer and graphical navigation 002
report](../research/native-installer-navigation-002.md#what-the-receipts-establish). The session left no partially written document
and no prompt that could have produced one, and the campaign did not repeat
the gestures, because repeating an unresolved pointer state is exactly the
failure the
graphical input runbook warns about. A later attempt should start from a fresh
clone, re-measure pointer calibration in Print Magic's own video mode, and
check the input receipt after the first keystroke before building a workflow
on it. The retained observations are listed in the
[campaign receipts](../evidence/application-library-002/qualification-receipts.json).

## Limitations

- No vendor installer completed; the installation is a manual file copy.
- No document was created; native document creation and cold reopen are not
  verified for this package.
- The input failure is the only blocker recorded; its cause is not
  established, and no input receipt was retained for it.

## Research opportunities

- Share a qualified input recipe with the other publishing packages:
  [Express Publisher 1.00](application-library-express-publisher.md), and
  First Publisher 2.01 once its entry in the
  [registry](application-library-registry.json) moves past `media only`.
- Compare the artwork and font resources with the `.FF1` fonts used by Express
  Publisher.
- Determine the page-description output path, since a printed page rather than
  a saved document may be the natural persistent artifact for this title.

## Sources

- Private TVDog mirror, `DeskMate-Print-Magic/pm.zip`, SHA-256 as recorded
  above, with the mirror's `readme.txt` (97 bytes, SHA-256
  `b413d334bdef12e9f45c61ce45c44ab13ff215d54914fad6d028c7b04c8b2980`).
- Print Magic editor and title bar, observed in the guest in the campaign
  session recorded in
  [application library 002 evidence](../evidence/application-library-002/README.md).
