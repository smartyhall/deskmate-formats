# RightWriter 3.2 for DeskMate

RightWriter is a grammar, style, usage, and punctuation checker for word-processed documents. Campaign `application-library-004` completed the three-disk vendor installation to `C:\RWRITER`, launched the application, and ran its Analyze command on the bundled `TEST.DOC` sample.

## Identity

| Item | Value |
| --- | --- |
| Product | RightWriter for DeskMate |
| Publisher | RightSoft, Inc. |
| Observed release | 3.2, April 1989 |
| Category | Writing assistance |
| Catalog number | 25-1300 |
| Private archive | `RightWriter 3.2 for DeskMate (5.25).7z` (396,792 bytes, SHA-256 `2f64ffa86cc9798677f3965968be115c40e2c3c4fcee871a1426a55dfe443a1d`) |
| Working media | `rightwriter-disk1.img` (10 members, SHA-256 `91aca05de561de5b797e5563d55907a6ee6f447aacff084ce732873f62f92fa9`), `rightwriter-disk2.img` (13 members, SHA-256 `6879f195b2c4baccc09e748779eee5253ddb43aa67dacdfef7df2f063a7faf5f`), `rightwriter-disk3.img` (1 member, SHA-256 `bc51e5ec97758c29be5c6cd9e20b219ad3d7658b232dd1392c88cffe567a437f`); rebuilt 720 KiB FAT12 images from the extracted five-quarter-inch disk images |
| Architecture | Native DeskMate application with bundled runtime resources and a batch vendor installer |
| Runtime | DeskMate 03.05.00 host; DOS 5.00; VGA; mouse; `DMVSTC16.RES`, `DMCSR.R89`, `DMGUF.R89`, and `PRGUF.RES` in `C:\RWRITER` |
| Destination | `C:\RWRITER` |
| Launcher | `RIGHT` from `C:\RWRITER` |
| Baseline | `applib-004-rightwriter-20261217` (private, candidate) |
| Stopped disk SHA-256 | `b42704dd03d12d9c2a8ea8cd0819012c0a57641f60e88791391a37b007b43175` |
| Qualification | Vendor installer completed, native launch, bundled sample analysis |

## Installation

The archive contained three five-quarter-inch disk images. The campaign extracted them and rebuilt three disposable 720 KiB FAT12 images for the 1.44 MB drive. The installer is `INSTALL.BAT` on disk 1 and uses the bundled `FILETEST.EXE` from the current directory.

1. Boot the clone, set the synthetic date to November 14, 1992, load `MOUSE` and `MDIAG`, and create the target with `MD C:\RWRITER`.
2. Mount `rightwriter-disk1.img` in A:, switch to A: with `A:`, and run `INSTALL C:\RWRITER`. Running `A:INSTALL` from C: failed because `FILETEST.EXE` was not on the current directory and PATH.
3. Insert `rightwriter-disk2.img` when prompted for the Dictionary/Install Disk. The batch file copied `RWWORDS.DCT`, seven `.RES` files, and `DMCSR.R89`.
4. Reinsert `rightwriter-disk1.img` for the Program Disk. The batch file copied `RWCONFIG.DCT`, `RWRULES.DCT`, `RIGHT.PDM`, `TEST.DOC`, `RIGHT.EXE`, `DMGUF.R89`, and `DMVSTC16.RES`, then reported `RightWriter is now installed on your hard disk.`

The installed directory held 18 files and 690,821 bytes. Disk 3 contains only `DMSETUP.ACC` (26,651 bytes); the qualified install left it unmounted and used the host setup accessory.

## Native session

Running `RIGHT` from `C:\RWRITER` opened a 640 × 480 window titled `RightWriter - C:\RWRITER`. The overview screen identifies RightWriter as `The Intelligent Grammar, Style, Usage and Punctuation Checker for your word processor`, copyright 1989 RightSoft, Inc. Its current settings were Education Level `General public`, Type of Writing `General business`, and Selected Word Processor `Automatic ID`.

The menu bar carries File (`F2`), Rules (`F3`), and Settings (`F4`). File offers `Analyze document... Ctrl+A`, `Remove comments... Ctrl+R`, `Modify dictionary... Ctrl+M`, `Exit Esc`, `Run...`, and `About...`. Rules offers grammar, style, usage, and punctuation rule groups. Settings offers writing style, indexes, document statistics, sentence structure, words to review, word processor, and system defaults.

Opening Analyze document with Ctrl+A showed input `TEST.DOC` and output `C:\RWRITER\TEST.out`. Accepting the dialog reported: `Analyzing Document C:\RWRITER\TEST.DOC`, `Marked-Up Copy C:\RWRITER\TEST.out`, 54 words in document, 45 unique words, 54 words analyzed, Readability Index 5.23, Strength Index 0.00, Descriptive Index 0.50, and Jargon Index 0.00, followed by the message that the word processor may now view, edit, or print the document. The reported `TEST.out` file was not independently listed or reopened, and its bytes were not inspected.

## Working screens

The figures show the launch overview and the completed analysis result screen. The input is the bundled `TEST.DOC` sample; no user-composed document was supplied.

## Limitations

- No user document was checked, saved, or reopened cold. The reported `TEST.out` marked-up copy was not independently verified.
- `DMSETUP.ACC` on disk 3 was not installed.
- Rule, dictionary, configuration, and marked-up output formats were not analysed.
- Printing and word-processor launching were not exercised.

## Research opportunities

- Inspect a generated `.OUT` marked-up document and compare its comment markup with `TEST.DOC`.
- Examine `RWCONFIG.DCT`, `RWRULES.DCT`, and `RWWORDS.DCT` and how `Modify dictionary` changes them.
- Compare RightWriter input with DeskMate Text, HomeWord II, and Q&A Write document formats.

## Sources

- Private TVDog mirror, `RightWriter 3.2 for DeskMate (5.25).7z`.
- Native RightWriter installer, overview, menus, and analysis result, observed in the campaign session recorded in [application library 004 evidence](../evidence/application-library-004/README.md) and the [registry](application-library-registry.json).
- [Ecosystem catalog](README.md) and [catalog entry](catalog.json) for RightWriter.
