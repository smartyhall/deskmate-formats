# First Publisher 2.01 for DeskMate

First Publisher is a page-layout and publishing program distributed as a DeskMate application set. Campaign `application-library-005` copied the three verified disks into `C:\FP201`, launched the program natively, typed a synthetic line, and saved a native publication.

## Identity

| Item | Value |
| --- | --- |
| Product | PFS: First Publisher 2.01 for DeskMate |
| Publisher | Software Publishing Corporation |
| Observed release | 2.01 (bundled files carry 1987-1988 dates and the directory name `FP201`) |
| Category | Publishing and page layout |
| Private archives | `wares/First-Publisher-for-DeskMate/FPdisk1.zip` (306,871 bytes, SHA-256 `6e7843ce7d9e8b77d28464ec521de0c566563b825f64d101ad5ce7a339a52c4c`), `FPdisk2.zip` (342,519 bytes, SHA-256 `1a440ffdc86c10f22cb2f3c5fc308eca55b5c67a6805f1b21a65591eb78b04d3`), `FPdisk3.zip` (301,310 bytes, SHA-256 `0553e93af3ca0923819555aec694b376ee02ae9fed4c1985d900ae66c8f2e461`) |
| Working media | `fpdisk1.img` label `FPDISK1` (SHA-256 `e762608bc736a6786b99b4062fdf462081398e19578e89a7b5dff10eb140c339`), `fpdisk2.img` label `FPDISK2` (SHA-256 `5c3604401d224446b9a6f6a081c29a8b657b01838d9cf35226ca23bc8526d45f`), `fpdisk3.img` label `FPDISK3` (SHA-256 `8901b0779a0cb61e03ff5332d0baf4a3050eb42ca145352a4741555101e22af5`), each 720 KiB FAT12 |
| Architecture | Standalone application directory with bundled DeskMate runtime resources (runtime banner 03.02 resources present in `C:\FP201`) |
| Runtime | Tandy 1000 RSX, Tandy MS-DOS 5.00, VGA, 4,096 KiB |
| Destination | `C:\FP201` |
| Launch | `SET DMCONFIG=C:\FP201`, then `FP` from `C:\FP201` |
| Baseline | `applib-005-firstpub-20261227` (private, candidate) |
| Stopped disk SHA-256 | `c15458310f916b5556bad949fa5d82cbb1fa642a04c8aa8165525edcb323e676` |
| Qualification | Manual-copy environment established, native launch verified, partial functional testing, synthetic publication saved, cold reopen verified from a disposable clone; no canonical qualification |

## Installation

The three disks were already available as verified FAT12 images whose hashes matched the acquisitions record. On a disposable clone of the sealed 001 host the campaign copied all three disks into `C:\FP201` by DOS `COPY` commands: 21 files from disk 1, 32 from disk 2, and 16 from disk 3, 69 files in total. No vendor installer was present or claimed; this is a manual-copy environment.

Launch required setting `DMCONFIG` to the application directory and running `FP` there. The program opened a window titled `First Pub - C:\FP201\NEW.PUB` with rulers, a right-hand drawing palette, and the menu bar `File F2`, `Page F3`, `Text F4`, `Font F5`, `Style F6`, `Baselines F7`, `Art F8`, and `Help F1`.

## Native session

The campaign opened each principal menu and recorded its entries:

- **File (F2):** New, Open, Get graphics, Save, Save as, Delete file, Print, Exit, Run, Status.
- **Font (F5):** Elite, Geneva (checked), Helvetica, New York, Pica.
- **Style (F6):** Bold, Italic, Normal (checked), 9, 10, 12 (checked), 14, 24, and 36 points.
- **Baselines (F7):** Adjust single, Adjust column, Adjust above, Adjust below, Center, Left justify, Right justify, Full justify, Change leading, Realign text.
- **Art (F8):** Get art, Save art, Cut, Copy, Paste, Duplicate, Flip horizontal, Flip vertical, Rotate, Invert, Resize, Magnify, with shortcut keys shown beside several commands.

Typing into the page produced the synthetic line `SYNTHETIC FLYER`. The Save dialog offered the formats Pub, Mac, and Txt, a path field showing `C:\FP201`, a filename field, and OK, NO, and CANCEL buttons. A first save attempt named `FLYER` reached the replace prompt for the bundled `C:\FP201\FLYER.PUB` (`FLYER PUB 7597`, dated 1988); the campaign did not overwrite it. The campaign then used the Save prompt reached from File → Exit and named the file `SYNTH01`. The application wrote `C:\FP201\SYNTH01.PUB` at 3,041 bytes and created `C:\FP201\DMCSR.CFG` at 93 bytes; the directory then held 73 files and 1,967,015 bytes. The bundled sample publications and working media remain untouched and are not redistributed.

## Cold reopen

The campaign cloned the stopped baseline `applib-005-firstpub-20261227` into the disposable `firstpub-reopen` machine and launched `SET DMCONFIG=C:\FP201`, then `FP`. The program again opened `C:\FP201\NEW.PUB`. In the File → Open dialog the keyboard arrows did not move the visible file list; clicking in the Path field and replacing `C:\FP201\*.pub` with the full filename `SYNTH01.PUB`, then Enter, opened the saved publication. The window title changed to `First Pub - C:\FP201\SYNTH01.PUB` and the page displayed the synthetic line `SYNTHETIC FLYER`. The clone also recorded a pointer session: the tools-disk `MDIAG.COM` was copied to `C:\` and run from the DOS prompt; the clone was stopped, released, and removed after the verification, and the preserved baseline was not modified.

## Working screens

The figures show the blank publication with its tool palette, the Font, Art, and Style menus, the Save dialog over the synthetic line, and the cold-reopened `SYNTH01.PUB` with `SYNTHETIC FLYER`. The application interface artwork remains Software Publishing Corporation's and Tandy Corporation's.

## Limitations

- The environment is a manual copy of the three disks, not a completed vendor installation; no First Publisher installer was present on the examined disks.
- The campaign typed one synthetic line and saved one publication. It did not exercise drawing tools, imported graphics, multiple pages, or printing.
- The filename field and the save-from-exit route were the reliable path found in this session; the first save attempt used an existing bundled name and was not confirmed.
- In the Open dialog, keyboard arrow keys did not move the visible file list in this clone; opening `SYNTH01.PUB` succeeded by entering the filename in the Path field. The dialog's list-matching rule was not determined.
- The native `.PUB` file structure, the `DMCSR.CFG` settings, and the bundled `.FNT`/`.ART` resources were not analysed.

## Research opportunities

- Compare First Publisher's bundled `.FNT` resources and 03.02 runtime files with the host 03.05 runtime and with Express Publisher and Print Magic font resources.
- Inspect `SYNTH01.PUB` for page records, text formatting, and whether the `.Mac` and `.Txt` export formats preserve the same content.
- Exercise drawing objects, text frames, leading, and printing on disposable media.

## Sources

- Private TVDog mirror, `wares/First-Publisher-for-DeskMate/FPdisk1.zip`, `FPdisk2.zip`, and `FPdisk3.zip`; manual reference `pfsbk.zip` in the same archive group.
- Prior identification in [typography lab 20261119](../research/typography-lab-20261119.md) and [acquisitions](acquisitions.md).
- Native First Publisher 2.01 session, menus, synthetic publication, and directory listings recorded in the [005 evidence](../evidence/application-library-005/README.md) and the [registry](application-library-registry.json).
- [Ecosystem catalog](README.md) and [catalog entry](catalog.json) for First Publisher.
