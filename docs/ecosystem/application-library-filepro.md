# filePro for DeskMate

filePro for DeskMate is a database application built around files, screens, and reports. Campaign `application-library-004` completed the two-volume vendor installer into a disposable clone, supplemented the runtime files from volume 1, launched the application, and captured the sample HOMEINV workspace and the MAIN Home Inventory System screen.

## Identity

| Item | Value |
| --- | --- |
| Product | filePro for DeskMate |
| Publisher | The Small Computer Company; launcher copyright 1984, 1989 Tandy Corporation |
| Observed release | Runtime banner `Version: 03.03.01`; product version not displayed |
| Category | Database |
| Catalog number | 25-1334 |
| Private archives | `FilePro-for-DeskMate/volume1.zip` (285,090 bytes, SHA-256 `dd6800e59a684807868762a2e8137c6e3ac40878dd1b378508801e3401e35613`), `volume2.zip` (315,178 bytes, SHA-256 `cda08dbb46f447f95aac280dd424d90de514f93a731522dbf0c584bdc53edadd`) |
| Manual | `FilePro-for-DeskMate/filpman.zip` (4,564,929 bytes, SHA-256 `9f82821dc8755ae20dc4ea98a66294d9a5457ffad570e63727fb5bac45712935`); private reference, not redistributed |
| Working media | `filepro-disk1.img` (32 members, SHA-256 `9136f35f32b7bad935d81356f616e34b6b1c9ce6750a3058654508760babaa56`), `filepro-disk2.img` (20 members, SHA-256 `e2808850cc033f10656b5b5de923b87d0d41168a45145ba7ff6236bbb8ce715d`), rebuilt 720 KiB FAT12 images |
| Architecture | Two-volume native DeskMate database application with a vendor installer, database samples, and runtime interpreter files |
| Runtime | DeskMate 03.05.00 host graphics and resource files; DOS 5.00; VGA; mouse |
| Destination | `C:\FPDM` for the runtime and program files; `C:\FILEPRO` for sample databases; `C:\DESKMATE\FILEPRO.CFG` |
| Launcher | `FILEPRO` from `C:\FPDM` |
| Baseline | `applib-004-filepro-20261217` (private, candidate) |
| Stopped disk SHA-256 | `c8341ca2dfcb45ab4161f4c6e1009dd03ee2927de52211c490764f420c4fc522` |
| Qualification | Vendor installer completed (`filePro installation complete`), runtime files supplemented manually, native launch and partial functional testing |

## Installation

The working media are two rebuilt 720 KiB FAT12 images from the verified flat file sets. The campaign booted the Tandy 1000 RSX clone with Tandy MS-DOS 5.00, set the synthetic date to November 14, 1992, loaded `MOUSE`, and loaded `MDIAG` before starting the installer.

1. Mount `filepro-disk1.img` in drive A: and run `DESK A:\INSTALL.PDM`.
2. Accept the default installation root with Enter. The installer wrote `C:\FPDM`, created `C:\FILEPRO` with the HOMEINV and MAILLIST sample databases, and wrote `C:\DESKMATE\FILEPRO.CFG` (33 bytes).
3. Insert `filepro-disk2.img` when prompted and press Enter. The installer displayed `filePro installation complete` and `Creating configuration file...`.
4. The completed installation in `C:\FPDM` held `FILEPRO.OVL` (222,329 bytes), `FILEPRO.PDM` (215,011 bytes), `FPDMHELP.HLP` (51,047 bytes), `FPIMPORT.PDM` (148,948 bytes), `EDITS`, and `ERRMSG`, but not the `FILEPRO.EXE` launcher or runtime resources. Mount volume 1 again and run `COPY A:*.* C:\FPDM` to add them. `C:\FPDM` then held 39 files and 1,096,500 bytes.

The manual runtime supplement is part of this qualified procedure. `C:\DESKMATE\FILEPRO.CFG` stays 33 bytes; the 127-byte `FILEPRO.CFG` in `C:\FPDM` came from volume 1.

## Native session

Running `FILEPRO` from `C:\FPDM` opened a 640 × 480 window titled `filePro - HOMEINV`. The menu bar carries File (`F2`), Define (`F3`), and Access (`F4`). The left Files panel listed `HOMEINV` and `MAILLIST`; the Screens panel listed `MAIN`; the Reports panel was empty. The bottom File Contents row showed the bundled sample record `Television / 03/05/86 / 349.95 / LR / FGT-32344`.

The Access menu listed `Inquire,Update,Add`, `Report`, `Import...`, `Export...`, and `User menu...`. File and Define menus were also opened and captured. Opening the `MAIN` screen displayed the Home Inventory System form. Typed fictional values (`Oak Bookcase`, `SN-001`, `11/14/92`, `249.50`) landed after existing prompt text in the fields; leaving the modified screen produced `Screen has changed. Save changes before continuing?`, which was answered NO. No synthetic record was saved.

## Working screens

These native captures show the bundled HOMEINV sample database, the Access menu, and the MAIN data-entry screen. They are documentary interface views; the sample record belongs to the distribution.

## Limitations

- The vendor installer completed, but its file set omitted runtime files that had to be copied from volume 1. This is a hybrid installation, not a pure vendor-installer result.
- The sample HOMEINV and MAILLIST records are vendor-supplied data. The one edited screen was discarded and no synthetic document or database was saved.
- File, screen, report, and index formats were not analysed.
- Printing, reporting, import, and export were not exercised.

## Research opportunities

- Examine the HOMEINV and MAILLIST database, screen, and report file formats and how `FILEPRO.PDM` and `FPIMPORT.PDM` read them.
- Compare the runtime `03.03.01` banner and resources with DeskMate 03.03.01 and the bundled filePro for DeskMate programming utilities.
- Test import and export against synthetic records in a disposable clone.

## Sources

- Private TVDog mirror, `FilePro-for-DeskMate/volume1.zip`, `volume2.zip`, and `filpman.zip`.
- Native filePro installer, HOMEINV workspace, Access menu, and MAIN screen, observed in the campaign session recorded in [application library 004 evidence](../evidence/application-library-004/README.md) and the [registry](application-library-registry.json).
- [Ecosystem catalog](README.md) and [catalog entry](catalog.json) for filePro.
