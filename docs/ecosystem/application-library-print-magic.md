# Print Magic 1.1 for DeskMate

Print Magic produces cards, banners, and decorated pages on a DeskMate host.
Campaign `application-library-002` installed a copy and launched the editor,
but recorded an unresolved input path and no document. Campaign
`application-library-003` revisited the same baseline with the shared menu
conventions qualified during that campaign, resolved the input path, committed
a synthetic line of text to a card, opened the Load Graphic picker, and
published three working screenshots. The disk image from 2026-11-28 stayed
byte-identical; no document was saved in either campaign.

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
| Baseline | `applib-002-printmagic-20261128` (private; reused without change) |
| Stopped disk SHA-256 | `2d96a7a40b3151b473c4150dd6b8eb8b13a923af1cce2ce5d1e022e49fb9f5e5` |
| Qualification | Manual-copy installation, native launch, partial functional testing (editor text and graphic picker), no document |

The archive is a single program disk with the application's artwork and font
resources. It installs into an existing DeskMate environment rather than
carrying a runtime.

## Installation

Campaign 002 found that the vendor accessory registered no file copy in its
tested configuration. The program files were copied from the working media
into `C:\PRINTMAG`, and `PM` was launched from there. That copy is a manual
installation.

Campaign 003 did not reinstall the title. It cloned the preserved
`applib-002-printmagic-20261128` candidate disk, loaded the mouse driver and
`MDIAG`, and reused `C:\PRINTMAG`. After the session the stopped disk hash was
still `2d96a7a40b3151b473c4150dd6b8eb8b13a923af1cce2ce5d1e022e49fb9f5e5`,
identical to the 002 baseline.

## Campaign 002 boundary

`PM` reached Print Magic's own editing screen and its title bar read
`Print Magic - (Untitled)`. In that session, typing left the editor unchanged,
and pointer gestures on the menu bar opened menus that then ignored the aimed
row. The application's card and banner templates were never reached. A later
receipted `F2` test confirmed that the File menu opened from the keyboard while
a pointer double-click on `New` left the menu open and typing after a page
click produced no visible change. The cause and the full boundary are recorded
in the [native installer and graphical navigation 002
report](../research/native-installer-navigation-002.md#what-the-receipts-establish)
and in the [campaign 002 receipts](../evidence/application-library-002/qualification-receipts.json)
as `receipt.printmagic.110`.

## Campaign 003 working session

The shared menu convention observed in this campaign is a function-key menu
accelerator, followed by the menu item's mnemonic letter, then `Enter`. That
route resolved Print Magic's editor in one pass:

- **`F5`** opened the Text menu. Pressing `s` highlighted `Start Typing` and
  `Enter` entered the typing mode. After clicking the card area, typing
  `SYNTHETIC CARD` appeared in the entry line and `Enter` committed the line to
  the card.
- **`F4`** opened the Graphic menu. Pressing `l` highlighted `Load...` and
  `Enter` opened a `Load Graphic` dialog. The scrolling list showed bundled
  artwork names including `BABY`, `BALLOONS`, `BOOKS`, `BUNNIES`, `BUS`,
  `CAKE`, `CHIC`, and `COMPUTER`, with OK and Cancel buttons. Selecting `BABY`
  was attempted; the card showed a dotted placeholder box, so that result is
  retained privately and not published as a representative artwork figure.

The editor title remained `Print Magic - (Untitled)`. The session created no
document file and did not test printing, saving, or cold reopen. The published
figures are the card with `SYNTHETIC CARD` committed, the open File menu, and
the Load Graphic picker.

## Working screens

The published figures show the edited card with synthetic text, the File menu,
and the Load Graphic dialog. They document the editor's working state and its
artwork picker, not printed output.

## Limitations

- No vendor installer completed; the installation is a manual file copy.
- No document was saved; native document creation, save, and cold reopen remain
  unverified for this package.
- Only one graphic selection was attempted and it rendered as a dotted
  placeholder; other artwork and templates were not tested.
- Printing and page or banner output were not attempted.

## Research opportunities

- Save a small synthetic card document, reopen it cold, and identify the native
  file format and its relationship to page or banner output.
- Test a second artwork selection and determine why the first selection showed
  a placeholder box in this configuration.
- Compare the artwork and font resources with the `.FF1` fonts used by Express
  Publisher and First Publisher 2.01.
- Determine whether printed output, rather than a saved document, is the
  natural persistent artifact for this title.

## Sources

- Private TVDog mirror, `DeskMate-Print-Magic/pm.zip`, SHA-256 as recorded
  above, with the mirror's `readme.txt` (97 bytes, SHA-256
  `b413d334bdef12e9f45c61ce45c44ab13ff215d54914fad6d028c7b04c8b2980`).
- Print Magic editor, menus, and Load Graphic dialog, observed in the campaign
  sessions recorded in [application library 002 evidence](../evidence/application-library-002/README.md)
  and [application library 003 evidence](../evidence/application-library-003/README.md);
  see also the [registry](application-library-registry.json).
