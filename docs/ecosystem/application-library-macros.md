# Macro Companion

Macro Companion is a DeskMate accessory that records and plays back keyboard and pointer macros. Campaign `application-library-004` completed its vendor installation into `C:\DESKMATE`, opened it from the Desktop accessory menu, and defined one synthetic macro.

## Identity

| Item | Value |
| --- | --- |
| Product | Macro Companion |
| Publisher | Tandy Corporation (DeskMate setup launcher copyright 1984, 1989 Tandy Corporation); accessory modules carry no publisher notice |
| Observed release | Release number not printed |
| Category | Automation and accessories |
| Catalog number | 25-1361 |
| Private archive | `deskmate/macros.zip` (207,197 bytes, SHA-256 `c48145e80e8a3188d6aa1709c1c18d139de0da0c62e67ece4f24f16f6775f34b`) |
| Working media | `macros-disk1.img` (22 members, SHA-256 `787e6b56279365574550f41fd64d5f201cfffa55c2cf2b7a6284e243284c4329`); corrected-label `macros-disk1b.img` (22 members, SHA-256 `2d236ebf7e976778911003bb5b6be14da4a0099f5a0fa2bc169e645db8cab219`), rebuilt 720 KiB FAT12 images |
| Architecture | Native DeskMate accessory installed into the shared `C:\DESKMATE` directory, upgrading the host help and setup system components |
| Runtime | DeskMate 03.05.00 host; DOS 5.00; VGA; mouse; `DESK` desktop |
| Destination | `C:\DESKMATE` |
| Launcher | Desktop `F10` → `More...` → `Installed Accessories` → `Macros` → OK |
| Baseline | `applib-004-macros-20261217` (private, candidate) |
| Stopped disk SHA-256 | `46d12fb500ead31f43c196bc7c3f236ab11e00ffc8a9f2b3b5681ffda4ad5fa1` |
| Qualification | Vendor installer completed, native accessory launch, synthetic macro defined and storage file extracted |

## Installation

The verified flat archive was rebuilt as a 720 KiB FAT12 disk. The vendor installer is `INSTALL.PDM`, started with `DESK A:\INSTALL.PDM` after booting the clone, setting the synthetic date to November 14, 1992, and loading `MOUSE` and `MDIAG`.

The installer accepted the default Installation Directory `C:\DESKMATE`, then prompted for the master disk `MACRO ACCESSORY`. The first rebuilt image carried a generic label and was rejected. The distribution's `LABEL.LBL` names `MACRO ACCESSORY`; rebuilding the image with the 11-character FAT label `MACRO ACCES` passed the check.

The remaining prompts were answered as follows:

1. `Macro Companion must upgrade all of the DeskMate setup and help system programs on your system.` → OK.
2. `Do you wish to include the specified directory in the PATH command in the AUTOEXEC.BAT file?` → CANCEL; the host already had `PATH C:\DESKMATE;C:\DOS`.
3. The installer reported `The Macro Companion has been installed.`

The installation placed `DMMACRO.ACC` (8,841 bytes), `DMMACRO.RES` (19,223), `DMMACRO.HLP` (13,312), and supporting resource files into `C:\DESKMATE` and upgraded the shared `DMHLPENG.RES`, `DMHELP.ACC`, and `DMSETUP.ACC` components. The installation was made in a disposable clone; the shared host baseline was untouched.

## Native session

With DeskMate Desktop running, `F10` opened the desktop menu and `More...` opened the Installed Accessories list. Selecting `Macros` and pressing OK opened the Macro Companion window, initially showing `Macro Listing`, `NO MACROS`, and `Options_F2`.

The `F2` Options menu lists `Add... Ctrl+A`, `Delete Ctrl+D`, `Redefine... Ctrl+R`, `Disable Macros`, and `Exit Esc`. In the Add Macro dialog the campaign entered:

- Description: `OPEN CALC`
- Key definition: key `c`, `Alt` selected
- Application: `Desktop` selected

The recording prompt read `Recording all key strokes and mouse clicks. Press ALT-F1 to end macro.` The Desktop Text icon and Enter were then used to open Text; the macro was ended and the Macro Listing showed `ALTC OPEN CALC    DESKTOP.PDM`. A later replay attempt did not visibly change the screen and is not claimed as a playback qualification. Offline extraction of the stopped baseline found `C:\DESKMATE\MACROS.DAT` (48 bytes, SHA-256 `23b77e2306866598a4fbe131e6d6e241dc94cd1daf5afb32566952d10cb24418`) containing the synthetic `Alt+C`, `OPEN CALC`, and `DESKTOP.PDM` record text. The exact bytes are published as [`tests/fixtures/application-generated/macros/open-calc-20261217.dat`](../../tests/fixtures/application-generated/macros/open-calc-20261217.dat) with an entry in the [fixture manifest](../../tests/fixtures/application-generated/manifest.json); the record layout was not analysed.

## Working screens

The figures show the Add Macro dialog and the resulting Macro Listing entry. The macro name and key are synthetic campaign input.

## Limitations

- Only one macro was defined, and macro playback was not verified.
- The storage file `\MACROS.DAT` was recovered and published as a 48-byte synthetic fixture, but its binary record layout was not analysed.
- The installer upgraded shared `C:\DESKMATE` components in the clone; only that disposable baseline reflects the upgrade.
- The release number and accessory publisher notice are not printed in the inspected files.
- Help and task-switching behavior were not tested.

## Research opportunities

- Analyse the published `\MACROS.DAT` fixture and determine the binary format for key, pointer, timing, and application records.
- Verify playback of a synthetic macro on a clean relaunch.
- Compare the installed `DMMACRO.ACC` and upgraded help/setup files with the host 03.05.00 originals.
- Test how the accessory menu registration is stored and whether other accessories use the same route.

## Sources

- Private TVDog mirror, `deskmate/macros.zip`.
- Native Macro Companion installer, Desktop accessory route, Add Macro dialog, and listing, observed in the campaign session recorded in [application library 004 evidence](../evidence/application-library-004/README.md) and the [registry](application-library-registry.json).
- [Ecosystem catalog](README.md) and [catalog entry](catalog.json) for the Macro Companion.
