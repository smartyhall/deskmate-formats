# Outliner 1.05

Outliner is a DeskMate Companion that writes and arranges hierarchical outlines. Campaign `application-library-004` completed its vendor installation to `C:\OUTLINER`, created and saved a synthetic outline, and opened the bundled `LANGUAGE.OUT` sample.

## Identity

| Item | Value |
| --- | --- |
| Product | DeskMate Companion: Outliner |
| Publisher | Star Software Systems, Inc. (installer copyright 1989; Microsoft runtime copyright 1990) |
| Observed release | 1.05 (8/21/1990), from `INSTALL.DAT` and the installer banner |
| Category | Organization and outlining |
| Catalog number | 25-1364 |
| Private archives | `deskmate/outliner.zip` (218,532 bytes, SHA-256 `08b7380db508a5e4af8627963e1357bf2c7574b6fbc5033e53b483dc4be5b707`), `outlndoc.zip` (247,146 bytes, SHA-256 `3fa23f117f8c3508aa4964696561179708843e41fa682b0ab804a6e56afc1875`, notes not redistributed) |
| Working media | `outliner-disk1.img` (12 members, SHA-256 `6eab1f851fa40f8e3e4abf35d98d2e49fc4639af222034f936d66c88b70da08a`), rebuilt 720 KiB FAT12 image |
| Architecture | Compressed `.SML` distribution with a Star vendor installer and supplied `UNCMP.EXE` decompressor |
| Runtime | DeskMate 03.05.00 host; DOS 5.00; VGA; mouse |
| Destination | `C:\OUTLINER` |
| Launcher | `DESK OUTLINER.PDM` from `C:\OUTLINER` |
| Baseline | `applib-004-outliner-20261217` (private, candidate) |
| Stopped disk SHA-256 | `a2410da4ff905b6f265d4ae3faf2aea57db6325bc7d20411cacb3af1b1b5c996` |
| Qualification | Vendor installer completed, native launch, synthetic outline saved and cold-reopen verified |

## Installation

The flat verified archive was rebuilt as a 720 KiB FAT12 image. The campaign booted the clone, set the synthetic date to November 14, 1992, loaded `MOUSE` and `MDIAG`, and ran `DESK A:\INSTALL.PDM`.

The installer identified itself as `DeskMate Companion: Outliner 1.05 (8/21/1990)`. The destination field defaulted to deskMate's directory; it was changed to `C:\OUTLINER` and accepted. The installer asked about creating the path and then copied one file per Enter after roughly 35 seconds each. Rows marked for DeskMate 88 (`DMHELP88.ACC` and `DMHLPENG.RES`) were not installed on the 3.05 host. Four files were written: `OUTLINER.PDM` (101,778 bytes), `DESKBOOK.OUT` (14,340), `LANGUAGE.OUT` (11,979), and `OUTLINER.HLP` (92,160).

## Native session

Running `DESK OUTLINER.PDM` from `C:\OUTLINER` opened the Outliner window. The menu bar carries File (`F2`), Create (`F4`), and View (`F6`), with other function-key menus between them and Help at F1.

The campaign created an outline named `Quarterly Launch Plan`, then used the Create menu to add:

- Heading: `Product Launch`
- Subheading: `Engineering`
- Topic: `Firmware freeze`
- Topic: `Beta test`

File → Save as wrote `LAUNCH.OUT` to `C:\OUTLINER`; the DOS directory showed `LAUNCH.OUT` at 882 bytes, plus an `OUTLINER.CFG` of 424 bytes. The application was then exited and relaunched. In the Open dialog, typing only `LAUNCH` selected and opened the bundled `LANGUAGE.OUT` instead, so the bundled language-family outline was displayed. Offline extraction later recovered the exact `LAUNCH.OUT` bytes (SHA-256 `9019194ce3933705799c79ed0393364210f0ad134d825d0e93fec903fbfc4b7b`), and a disposable clone of the preserved baseline reopened that document: entering the full filename `LAUNCH.OUT` opened the outline with the window title `C:\OUTLINER\LAUNCH.OUT` and the saved five-entry hierarchy. The extracted bytes are published as [`tests/fixtures/application-generated/outliner/launch-20261217.out`](../../tests/fixtures/application-generated/outliner/launch-20261217.out) with an entry in the [fixture manifest](../../tests/fixtures/application-generated/manifest.json).

## Working screens

The figures show the Create menu, the synthetic outline hierarchy, and the bundled `LANGUAGE.OUT` sample after relaunch. The `LANGUAGE.OUT` content is vendor-supplied sample data.

## Limitations

- The first relaunch with only `LAUNCH` typed opened the bundled `LANGUAGE.OUT`; reopening the saved outline worked when the full filename `LAUNCH.OUT` was entered, but the Open-dialog matching rule was not determined.
- Only one short outline and one sample were displayed. Editing, moving levels, and printing were not exercised.
- `.OUT` structure and the application's configuration format were not analysed.
- The `LANGUAGE.OUT` and `DESKBOOK.OUT` contents belong to the distribution.

## Research opportunities

- Examine `.OUT` files for level records, topic text, and formatting, and compare `LAUNCH.OUT` with `LANGUAGE.OUT`.
- Determine why the Open dialog matched `LANGUAGE.OUT` when `LAUNCH` was typed.
- Test exporting an outline to DeskMate Text or another word processor.

## Sources

- Private TVDog mirror, `deskmate/outliner.zip` and `outlndoc.zip`.
- Native Outliner installer, menus, synthetic outline, and bundled sample, observed in the campaign session recorded in [application library 004 evidence](../evidence/application-library-004/README.md) and the [registry](application-library-registry.json).
- [Ecosystem catalog](README.md) and [catalog entry](catalog.json) for the Outliner.
