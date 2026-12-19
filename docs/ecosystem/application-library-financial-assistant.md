# Personal Financial Assistant 1.04

Personal Financial Assistant is a DeskMate Companion calculator for yields, interest, loans, cash flow, and related financial arithmetic. Campaign `application-library-004` qualified a manual copy after the vendor installer stalled, then opened its menus and computed a loan payment.

## Identity

| Item | Value |
| --- | --- |
| Product | Personal Financial Assistant (DeskMate Companion) |
| Publisher | Star Software Systems, Inc. (installer copyright 1991) |
| Observed release | 1.04 (9/12/1991), from `INSTALL.DAT` |
| Category | Finance |
| Catalog number | 25-1366 |
| Private archive | `deskmate/pfa.zip` (152,172 bytes, SHA-256 `75d1c5f8520a89f05981c4f1a20cb8b223f7e6da3ea5f256718252b84c8328ee`) |
| Working media | `pfa-disk1.img` (9 members, SHA-256 `db845706d22db39d8eee2a2c64df9e1631339670cd05e2109a5d2d5753520dfd`), rebuilt 720 KiB FAT12 image |
| Architecture | Compressed `.SML` distribution with a Star vendor installer and supplied `UNCMP.EXE` decompressor |
| Runtime | DeskMate 03.05.00 host; DOS 5.00; VGA; mouse |
| Destination | `C:\PFA` |
| Launcher | `DESK PFA.PDM` from `C:\PFA` (window title `Fin Asst`) |
| Baseline | `applib-004-pfa2-20261217` (private, candidate) |
| Stopped disk SHA-256 | `ec5ad15fcdfbe0cb26e9547eb74d6b10a2fe273ca7b5f68a228809b32137b7e3` |
| Qualification | Manual copy with guest decompression, native launch and partial functional testing |

## Installation

The working image is a rebuilt 720 KiB FAT12 disk from the verified flat archive. The campaign booted the Tandy 1000 RSX clone, set the synthetic date to November 14, 1992, loaded `MOUSE` and `MDIAG`, created `C:\PFA`, and copied the disk contents.

`DESK A:\INSTALL.PDM` was attempted first. It accepted the destination dialog but stalled at `Copying File: Pfa.pdm`; keyboard and pointer attempts did not advance it. That trial clone was retired.

For the qualified copy, the floppy contents were copied to `C:\PFA` and `UNCMP.EXE` was run in the guest. `C:\PFA` then held 14 files and 389,037 bytes, including `PFA.PDM` (123,804 bytes), `PFA.DAT` (2,386), and `PFA.HLP` (63,488), with the original `.SML` files and installer left in place.

## Native session

Running `DESK PFA.PDM` from `C:\PFA` opened a 640 × 480 blue window titled `Fin Asst`. The menu bar carries File (`F2`), Yield (`F3`), Interest (`F4`), Loans (`F5`), Cash Flow (`F6`), and Misc (`F7`). File, Yield, Interest, Loans, Cash Flow, Misc, and Options menus were opened.

The Loans menu lists `Amortization Table`, `Loan Payment`, `Loan Principal`, `Term of Loan`, `Last Payment`, and `Remaining Balance`. Opening `Loan Payment` displayed a calculator dialog. With a synthetic 150,000 loan, 10.30% interest, 30-year term, and 12 payments per year, the dialog reported a payment of `$1,349.73`. The dialog was cancelled; no data file was saved.

## Working screens

The figures show the Loans menu and the Loan Payment result over synthetic numeric inputs. No stored financial record is displayed.

## Limitations

- The vendor installer stalled; the qualified state is a manual copy with guest decompression.
- Only one calculation was run and no data was saved or reopened cold.
- `PFA.DAT` and other native data formats were not analysed.
- Yield, Interest, Cash Flow, Misc, amortization, and printing were not computed.

## Research opportunities

- Examine `PFA.DAT` and determine whether the application stores user calculations or only settings.
- Compare the financial calculators with Quicken 2 and Lotus Spreadsheet functions.
- Test whether the same calculator results match the bundled manual's examples.

## Sources

- Private TVDog mirror, `deskmate/pfa.zip`.
- Native Personal Financial Assistant menus and Loan Payment calculator, observed in the campaign session recorded in [application library 004 evidence](../evidence/application-library-004/README.md) and the [registry](application-library-registry.json).
- [Ecosystem catalog](README.md) and [catalog entry](catalog.json) for the Financial Assistant.
