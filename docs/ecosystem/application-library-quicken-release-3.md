# Quicken 2.0 Release 3 for DeskMate

Quicken Release 3 is a distinct distribution identity from the blocked Release 4 installation recorded in [the Quicken 2.0 Release 4 page](application-library-quicken-2.md). Campaign `application-library-005` completed the Release 3 vendor installer to `C:\DESK`, launched the program, created a synthetic checking account, and wrote and saved one synthetic check.

## Identity

| Item | Value |
| --- | --- |
| Product | Quicken 2 for DeskMate |
| Publisher | Intuit |
| Observed release | 2.0 Release 3 (`Q.PDM` 304,096 bytes, dated 1989-04-11, containing `Version 2.0  Release 3`) |
| Category | Personal finance |
| Private archive | `wares/Quicken-for-DeskMate/QDM.zip` (381,170 bytes, SHA-256 `131d0e110827991a47e0eb49d45705fa238fece64ae92deb6972bb025ce73d2c`, 27 members) |
| Working media | `quicken3-disk1.img` (720 KiB FAT12, 27 members, SHA-256 `0bec513f2f6ca848734804377889c29c4e7dc7890c80a382344f01de7dc94e8c`) |
| Architecture | Vendor `INSTALL.BAT`/`DESK A:\INSTALL.PDM` installation into `C:\DESK`; the installed `Q.PDM` module runs on the host DeskMate 3.05 runtime |
| Manual reference | Private `qdmman.pdf` copy in the campaign staging area (not redistributed) |
| Destination | `C:\DESK` (three files: `Q.PDM` 304,096, `Q.HLP` 33,301, `QCHECKS.DAT` 6,117) |
| Launch | `CD \DESK`, then `DESK Q.PDM`; the installer's completion screen also directs Desktop File → Run and `Q` |
| Baselines | `applib-005-quicken3c-20261227` (private, candidate; vendor install plus created account, without the check) and `applib-005-quicken-reopen3-20261227` (follow-up clone with the check re-entered and persisted after a clean File Exit and application relaunch) |
| Stopped disk SHA-256 | `833a6c75142978bfcdfb43f02e13816a2576e5e27d1f89aa9a6aa13be076d2da` (`quicken3c`); `dbc9ea4b3472d084594787ede6ce3ca65f7887941dff9a31069265cea9145386` (`quicken-reopen3`) |
| Qualification | Vendor installer completed, native launch, partial functional testing, synthetic CHECKING account cold-reopen verified from a disposable clone, and synthetic check persisted after a clean File Exit and application relaunch in the follow-up clone; not canonical |

## Release 3 versus Release 4

The Release 3 archive and the Release 4 `quicken2.zip` share the 03.02 launcher and runtime resources but differ in `Q.PDM`, `QCHECKS.DAT`, and `Q.HLP`; the exact member comparison is on the [Release 4 page](application-library-quicken-2.md#corrected-identity). Release 4 was not attempted in this campaign, and its splash stop and second-disk gap remain as recorded in campaign 001. Release 3 was installed only from its own `QDM.zip` member set.

## Installation

The manual's 3.5-inch Quicken disk is both Program Disk 1 and Disk 2, and describes two vendor routes: DeskMate Desktop `F7` → `Install`, or at the DOS `A>` prompt type `INSTALL`. On the disposable clone:

- `A:\INSTALL` ran `INSTALL.BAT` and displayed only a message.
- `DESK A:\INSTALL.PDM` ran the real vendor installer. After the runtime 03.02 splash (about 25 seconds) it opened the `Install - A:\` window with a Begin Installation dialog offering **Install on floppy** (default) and **Install on hard disk**.
- Plain `0x50` arrow and space key events did not move the radio selection in this dialog. The extended down scancode `0x150` followed by `space` selected **Install on hard disk**, as confirmed on screen.
- Enter showed the `Hard Disk Installation` welcome, the default directory `\DESK` was accepted, the copying screen ran, the Billminder dialog defaulted to **Install Billminder**, and the installer reported `INSTALLATION COMPLETE` with the instruction to run `Q` from the Desktop File menu and Enter to exit.
- On exit the installer displayed `Install Failed: MS-DOS Install must be run from a floppy disk drive`. The files in `C:\DESK` were present and complete for the tested program, and `C:\AUTOEXEC.BAT` gained the line `billmind /c=C:\DESK`; `BILLMIND.EXE` was not found in `C:\DESK`. The campaign records this warning as observed behaviour rather than claiming a clean silent finish.

`C:\DESK` contained three files after installation: `Q.PDM` (304,096 bytes), `Q.HLP` (33,301 bytes), and `QCHECKS.DAT` (6,117 bytes). The installed module ran natively with `DESK Q.PDM` from `C:\DESK` on the host 03.05 runtime; the window title was `Quicken - (No Account)`.

## Native session

The main window has `File F2`, `Edit F3`, `Search F4`, `Quick Entry F5`, `Activities F6`, and `Help F1`. The File menu showed New, Open, Copy, Delete, Rename, Page Setup, Print, Other Settings, Run, and Exit; the Activities menu listed account activities including Check Register and Write Checks.

File → New (typing the mnemonic `n` and pressing Enter) opened the Set Up Bank Account dialog. Entering the account name `CHECKING` and an opening balance of `1,000` created `C:\DESK\CHECKING` and displayed a check register with `Beginning balance 1,000.00`. The host clock reads 2026; entering that year in the date field produced an `Invalid Date` dialog, while the synthetic historical date `01/02/92` was accepted. This is recorded as an observed date-range limitation of the release, not a general date claim.

Activities → Write Checks (`F6`, `w`, Enter) opened the check form. With date `01/02/92`, payee `SYNTH PAYEE`, and amount `25.00`, advancing past the amount field displayed the written-out line `Twenty-Five and 00/100` padded with asterisks before `DOLLARS`. Accept (Enter after the date field) wrote the transaction: the register showed an opening balance of `1,000.00`, a payment of `25.00` to `SYNTH PAYEE` dated `1/2/1992`, and `Ending Balance: $975.00`. The account and transaction were created from fictional data only.

## Cold reopen and check persistence

The campaign cloned `applib-005-quicken3c-20261227` to verify the account on a cold boot and the check across an application relaunch. Two early observations:

- Cloning a stopped baseline while its `86box.cfg` still pointed at an inserted floppy image left the clone at the BIOS POST memory line until the floppy was ejected. Ejecting the floppy before the first emulated step resolved this; the boot reached the DOS prompt normally.
- The booted clone reached `DESK Q.PDM`, but the first launch showed the Welcome and no account open. File → Open listed `CHECKING`, and opening it showed the `1,000.00` beginning balance. This verified the account on a cold reopen after a full restart, but the synthetic check entered in the original session was not present. The original session had preserved the stopped image while the check form was still open and before a clean program exit, so the transaction had not been written to disk.

On that clone the campaign opened `CHECKING`, re-entered the same synthetic check (`01/02/92`, `SYNTH PAYEE`, `25.00`), and exited through File → Exit back to the DOS prompt. `DIR C:\DESK` then listed `CHECKING.QCH` (288 bytes), `CHECKING.QIX` (27 bytes), `CHECKING.QML` (260 bytes), `Q.DIR` (36 bytes), and `Q.CNF` (966 bytes) alongside the installed program files. Relaunching `DESK Q.PDM` within that same guest boot and opening `CHECKING` through File → Open showed the saved `1/2/1992` payment to `SYNTH PAYEE` for `25.00` and `Ending Balance: $975.00`. The check was therefore verified across a clean application exit and relaunch, not across a guest restart. The resulting state was preserved as the private baseline `applib-005-quicken-reopen3-20261227`. Restarting the application does not select an account automatically; the account was opened through File → Open.

## Working screens

The figures show the Begin Installation dialog with hard-disk installation selected, the created synthetic account register, the File menu, the Activities menu, the Write Checks form with the synthetic payee, numeric `25.00`, and the written-out amount line, and the register after an application relaunch showing the saved synthetic payment.

## Limitations

- `A:\INSTALL` alone displayed only a message; the completed install used `DESK A:\INSTALL.PDM`, the same module invoked through the DeskMate desktop run route.
- The exit-time `Install Failed: MS-DOS Install must be run from a floppy disk drive` warning was observed after completion; its cause was not established and `BILLMIND.EXE` was not present in `C:\DESK`.
- The application rejected the host 2026 date in the register/check forms; a synthetic 1992 date was used.
- Only one account and one check were exercised. Reports, reconciliation, printing, budget, and memorized transactions were not tested.
- The transaction persisted only after a clean File → Exit; the first stopped image did not contain the check. Check persistence was verified by an application relaunch within the follow-up clone, not by a guest restart; the campaign preserved both the original stopped image (`quicken3c`) and the follow-up image with the persisted check (`quicken-reopen3`).
- `Q.PDM` structure, account file formats, and the Billminder autoexec change were not analysed.

## Research opportunities

- Compare the Release 3 and Release 4 `Q.PDM` builds and check whether synthetic Release 3 account files are readable by Release 4.
- Determine why the installer emits the MS-DOS floppy warning on exit and whether a complete clean install includes `BILLMIND.EXE` from another disk.
- Inspect the account files written to `C:\DESK` for register, check, and configuration records.
- Test running the installed module under the bundled 03.02 runtime versus the host 03.05 runtime.

## Sources

- Private TVDog mirror, `wares/Quicken-for-DeskMate/QDM.zip`; private manual `qdmman.pdf`.
- Release 4 comparison and campaign 001 findings in [application-library-quicken-2.md](application-library-quicken-2.md).
- Native Release 3 vendor installation, synthetic account, check, register, and directory listings recorded in the [005 evidence](../evidence/application-library-005/README.md) and the [registry](application-library-registry.json).
- [Ecosystem catalog](README.md) and [catalog entry](catalog.json) for Quicken.
