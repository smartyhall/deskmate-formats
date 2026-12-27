# DeskMate for the Tandy Color Computer and OS-9 — preliminary research

Campaign `COCO-RECON-001` (independent agent research assignment). Prepared
2026-12-23 against base commit `0696c6794705671f950849b2609be632b4271746` of
`smartyhall/deskmate-formats`.

This is **preliminary** research: an inventory of what exists, what is
verifiable, and what would have to be measured. Nothing here claims an
installation, a launch, or an emulator run. No emulator was executed; the
observations below come from documents, from the MAME software list, and from
read-only structural analysis of three distribution disk images using a small
script authored for this campaign.

Evidence classes used throughout:

- **[V]** verified against a primary source inspected in this session.
- **[S]** supported only by a secondary source.
- **[I]** inference drawn here, not directly witnessed.
- **[?]** competing or unverified claim.

## Revision status

The original text of this report was qualified twice, independently, at
immutable commit `917ee46f5305084a6549318fb6d509b09db5c683`:

- technical qualification — `COCO-QUAL-001-DEEPSEEK`, PR #339
  (`qualification/deepseek/`);
- historical and documentary qualification — `COCO-QUAL-003-DEEPSEEK`, PR #340
  (`qualification/deepseek-historical/`).

This revision applies the corrections those qualifications identified. The
findings, their dispositions and the validation performed are recorded in
[`remediation/particle/`](remediation/particle/remediation-report.md). The
qualification artifacts themselves are unmodified and remain the independent
record; nothing in this revision alters or endorses them.

Changed in this revision: `.PIC` sample counts and their scope (§1, §7.2); the
`.FIL` marker range and its limits (§1, §7.2); the printer baud-rate wording,
now presented as three distinct source claims rather than one range (§2.3,
§4.1); the 1985 loading sequence and the 1985 manual's equipment wording,
which are now read from rendered manual pages rather than left as inference
(§3, §4.1); removal of the unsupported intensifier "strongly recommended" in
favour of the manual's own word (§3, §4.2); and the accompanying change to the
`attributes` column of `distribution-media-inventory.csv`, which follows the
correction of the OS-9 attribute-byte rendering in `os9_rbf_inventory.py`.

The reader's scope changed in the same revision: it now states and enforces a
single media profile (raw, 256-byte-sector OS-9 RBF) and reports malformed or
truncated input as a diagnostic with a nonzero exit status instead of an
uncaught traceback.

### Later records

- `COCO-REQUAL-001-DEEPSEEK`, PR #343
  ([`qualification/requalification/`](qualification/requalification/qualification-report.md))
  re-qualified this revised text independently and closed as ACCEPT FOR
  INTEGRATION WITH DOCUMENTED LIMITATIONS. Its new findings
  (`COCO-RQ-F001`, `COCO-RQ-F002`) are informational.
- `COCO-REMED-002-PARTICLE`, PR #344, campaign FP-Q013
  ([`remediation/particle-002/remediation-report.md`](remediation/particle-002/remediation-report.md))
  is the record of the preservation-safety remediation of the inventory
  reader (`FP-Q009-F001`) and of the editorial corrections listed in the
  addenda below. Where this report and an addendum disagree, the addendum is
  the later statement; the qualified text above it has not been silently
  rewritten.

**Addenda appended by FP-Q013.** They are labelled `FP-Q013` where they
appear, and they correct, rather than replace, the text they follow:

- §4.1 — the attribution of the 1985 64K and single-drive figures.
- §7.2(4) — the three `.FIL` leading values, stated without implying that
  field-marker semantics have been decoded.

## 1. Executive summary

Two DeskMate products exist for the Color Computer lineage, and both are
OS-9 programs rather than standalone environments:

| Product | Tandy number | First documented date | Host |
| --- | --- | --- | --- |
| DeskMate (Color Computer) | 26-3259 | fall 1985 [V] | OS-9 Level One, 64K |
| DeskMate 3 (Color Computer 3) | 26-3262 | December 1986 / 1987 [?,V] | OS-9 Level Two, 128K |

Findings established in this session:

1. **Both products run under OS-9.** A 1986 *Rainbow* review states that
   "DeskMate runs under OS-9 and includes enough of the OS-9 operating system
   to function completely without having to purchase that system separately"
   [V]; the DeskMate 3 manual states "OS-9 is the computer operating system
   that DeskMate uses" [V].
2. **All three distribution disk images inspected are OS-9 RBF file systems**,
   byte-identical to the images named in MAME's `coco_flop.xml` software list
   (CRC-32 match on all three) [V].
3. **DeskMate 3 is a two-disk set**: disk 1 carries `OS9Boot`, `SHELL`,
   `AUTOEX`, `DESK` and `DMLEDGER`; disk 2 carries the remaining applications
   (`DMCALN`, `DMCARDS`, `DMPAINT`, `DMTERM`, `DMTEXT`) [V].
4. **DeskMate 1.0 media** carries the OS-9 kernel string
   `OS-9 LEVEL ONE VR. 02.00.00` and a flat `/CMDS` directory of
   `DM*` modules plus `STARTUP` and `CONFIG.RES` [V].
5. **Data files are OS-9 files distinguished by extension** (`.DOC` text,
   `.PIC` paint, `.FIL` filer) [V]. Every `.PIC` file on the vendor
   sample-data disks examined — 40 files: 38 across the 1987 data disks and 2
   across the 1985 data disks — is exactly 14,224 bytes [V]. The three `.FIL`
   files examined carry a high-bit field-marker scheme of `0x80…0x8A`
   terminated by `0xFF` [V]. These are the strongest leads for format work,
   and the reason for the recommended next assignment. Both are **structural
   observations, not a decoded format**: no `.PIC` internal layout and no
   `.FIL` marker semantics have been established.
6. **Emulator candidates** are MAME (`coco`, `coco3`, `coco3h`, `coco3p`) and
   XRoar. XRoar is the more automation-friendly option on this host
   (`-type` scripted keyboard input, GDB target, traps, snapshots, scriptable
   traps and trace mode) [V from its manual]. VCC is Windows-only; Mocha is a
   browser emulator; ToolShed's `os9`/`decb` tools give offline file-system
   access. **No emulator is installed on this host** and none was run.
7. The local Mac (Mac Pro, macOS 12.7.6, x86-64, 64 GiB RAM) is adequate for
   this work but is missing a package manager, SDL2/GTK, autotools, any CoCo
   ROM set, and a Python new enough for the repository's own `tools/` checks
   (3.9.6 installed; `audit_repository.py` requires `Path.is_junction`, i.e.
   Python 3.12+).

Everything else in this report is planning, provenance, or an open question.

## 2. Historical overview

### 2.1 A product family, not a version sequence

Tandy used the DeskMate name across several unrelated technical lineages. A
contemporary review states the family plainly: "Beginning with the Tandy 1000,
Radio Shack has been introducing an integrated software package called
DeskMate for each of its computer lines — the MS-DOS machines, the Model IV
and now, the CoCo" — J. G. Kriz, *The Rainbow*, April 1986, p. 198 [V]. The
CoCo titles therefore share a name, a feature list, and a look, not a code
base; the repository's existing timeline guidance to keep the lineages apart
is consistent with the sources read here.

### 2.2 1985: DeskMate for the Color Computer (26-3259)

- Introduction: "In the fall of 1985, Tandy introduced DeskMate, its new
  software package for the CoCo. The program was based in the powerful
  Unix-like operating system for the Color Computer, OS-9" — *The Rainbow*,
  December 1987, p. 129 [V]. The MAME software list also dates the image 1985
  [V].
- First full review: April 1986, pp. 198–199, concluding with "(Tandy Corp.,
  available in Radio Shack stores nationwide, requires 64K and one disk drive,
  $99.95)" [V].
- An undated Radio Shack advertisement in the same issue offers "DeskMate
  7-in-1 software … Now our popular Deskmate software is available for
  disk-based Color Computers! DeskMate (26-3259, $99.95) features seven
  popular personal-productivity programs — all on one disk!" [V].
- A Tandy catalog-number price list records `26-3259 COCO DeskMate 99` [V].

### 2.3 1986–1987: DeskMate 3 for the Color Computer 3 (26-3262)

The Color Computer 3 was introduced on 31 July 1986 [V, per the *Rainbow*
retrospective; the OCR of that page mangles the year]. The retrospective
continues: "In December of 1986, DeskMate 3 for the Color Computer 3 became
available", "the most important feature is 128K memory expandable to 512K. It
allows the CoCo 3 to run OS-9 Level II", and "it runs by simply typing DOS
into the computer. OS-9 is transparent to the user" [V]. The manual and the
MAME software list are dated 1987 [V]. Both dates are recorded because they
are not the same claim: one is an availability statement, the other a printed
date on the product.

Documented differences from DeskMate 1.0 [V]: a two-disk set with Ledger on
disk 1; 40/80-column display switching in Text, Ledger and Telecom; XMODEM in
addition to XON/XOFF; a trash can icon; the `@` key replaced by `ALT` and
`CLEAR` replaced by `CTRL`; Index Cards renamed Filer, with automatic
conversion of Index Card files.

**Printer speed requires care, because the sources do not agree.** They
answer three different questions and are recorded separately rather than
reconciled into one range:

- **DeskMate 1.0, 1986 magazine review** [V]: "the user can only select two
  printer Baud rates — 600 or 1200", given by a reviewer with an Okidata 92
  who found the restriction a complaint. This is a *ceiling on choices*, not a
  specification of supported devices.
- **DeskMate 3, 1987 magazine review** [V]: "under the printer configuration
  function you can now set the printer for between 300 and 9600 baud (with
  DeskMate 1.0 you could only choose 600 or 1200 baud)", which the same
  review attributes to "a feature of OS-9 Level II". This is a *range as a
  reviewer expressed it*.
- **DeskMate 3 manual, printer configuration page** [V]: "DeskMate can use
  600, 1200, 2400, 4800, or 9600 baud rate settings" — an *enumerated list of
  the settings the program offers*, and one that does **not** include 300.

The manual's enumeration and the review's range therefore differ at the low
end (600 versus 300), and neither is arithmetically wrong: one lists the
selectable settings, the other summarises them loosely. The manual is the
product's own specification and is the stronger authority for what the
program offers; the reviewer's figure is retained as a contemporary claim
rather than corrected away. Separately, the *Telecom* baud rate is an
explicitly open setting in the manual ("Set the Baud Rate to the transmission
speed that your service uses"), constrained by the modem or RS-232 device in
use, and is not the same setting as the printer rate.

Nothing here resolves which speeds a particular printer supported: the manual
refers the reader to "the owner's manual for your printer".

### 2.4 What a date in this report means

Several distinct facts are easy to conflate, so each is labelled separately
and none is inferred from another:

| Kind of date | DeskMate 1.0 (26-3259) | DeskMate 3 (26-3262) |
| --- | --- | --- |
| Product introduction | "In the fall of 1985, Tandy introduced DeskMate" [V, 1987 retrospective] | — |
| Announcement | a *Rainbow* review and a Radio Shack advertisement, April 1986 [V] | — |
| Commercial availability | April 1986 review lists it "available in Radio Shack stores nationwide" [V] | "In December of 1986, DeskMate 3 … became available" [V, 1987 retrospective] |
| Manual publication | 1985 manual (image-only scan, otherwise undated in the parts read) [V] | 1987 printing [V] |
| Copyright date | not read from the manual [—] | not read from the manual [—] |
| Catalogue year | MAME software list gives 1985 [V, community catalogue] | MAME software list gives 1987 [V, community catalogue] |
| Media revision | `DESKMATE.DSK`, CRC-32 `b467a8cb` [V] | `DSKMATE1.DSK` / `DSKMATE2.DSK`, CRC-32 `c24535a7` / `0af29e0d` [V] |

The December 1986 availability statement and the 1987 printing are therefore
not competing dates; they answer different questions. No primary Tandy
document stating an introduction or availability date was read here, so the
1986 date remains a contemporary magazine's claim [V as a quotation, not as a
verified Tandy statement].

### 2.5 Outer boundaries

The Color Computer line is not the only non-x86 lineage: the 1994 community
program register cited by the repository also names a Model IV DeskMate [V].
That register's only mention of the CoCo is a request for information — "I
would like information on the CoCo and Model IV Deskmates, as I don't know
much about them" — so it is a *listing*, not a source of detail, and should
not be cited as evidence about CoCo-specific features [V]. This is a small
correction of emphasis to the existing registry note.

## 3. Preliminary release and compatibility matrix

| Item | DeskMate (CoCo) | DeskMate 3 (CoCo 3) |
| --- | --- | --- |
| Tandy number | 26-3259 [V] | 26-3262 [V] |
| Documented date | 1985; "fall of 1985" [V] | Dec 1986 availability [?]; 1987 printing [V] |
| Machines | CoCo 1/2 (MAME `compatibility` = `COCO,COCO3`) [V] | CoCo 3 only (`COCO3`) [V]; a retrospective notes DeskMate 1.0 also runs on the CoCo 3 [V] |
| Minimum RAM | 64K [V, review + MAME comment] | 128K [V, manual] |
| Drives | one (second recommended) [V] | one; a second drive "recommended" [V] |
| Operating system | OS-9 Level One, bundled enough to run [V] | OS-9 Level Two, on disk 1 [V] |
| Boot sequence | `DOS` from Disk Extended Color BASIC, then OS-9 copyright message, DeskMate title screen, date and time prompt [V, 1985 manual p. 5] | Disk Extended Colour BASIC 2.1, type `DOS`, OS-9 copyright screen, DeskMate title screen [V] |
| Modules | `/CMDS/DMmenu`, `DMapps`, `DMcaln`, `DMcards`, `DMledger`, `DMpaint`, `DMterm`, `DMTEXT`, `DMalt`, `DMdrv`, `DMprn`, `DMcal`, `DMtim`, `DMdsp`, `DMopt`, `DMhelp`, `DMdskini`, `DMbackup` + `.hlp` [V] | `/cmds/{DESK,DMMENU,DMALT,DMLEDGER,DMCALN,DMCARDS,DMPAINT,DMTERM,DMTEXT,SHELL,AUTOEX,DMAPPS,ACCDATA,DMHELP,DMDSKINI,DMBACKUP,FORMAT,RENAME,DMTIM,DMload}` [V] |
| Sample data on media | `Sample.FIL` [V] | `Sample.fil` (disk 2) [V] |
| Media images verified | 1 image, CRC-32 `b467a8cb` [V] | 2 images, CRC-32 `c24535a7`, `0af29e0d` [V] |
| Further distribution variants | — | `(Hi-Res Joystick Interface)` and `(360K) (OS-9)` variants listed by the Color Computer Archive, not inspected here [V listing only] |

The matrix is deliberately sparse in the DeskMate 1.0 row: its printed manual
is held as an image-only scan with no text layer (see §13), so its own
requirement statements were not read directly. Individual pages of that scan
were later rendered and read (see §4.1); the RAM and drive figures in the
DeskMate 1.0 row still rest on the 1986 review and the MAME software-list
comment, because no page consulted states them.

## 4. Operating system and hardware requirements

### 4.1 DeskMate (CoCo), 1985 [V unless noted]

- OS-9, with the OS-9 kernel supplied on the product disk. The media contains
  the kernel string `OS-9 LEVEL ONE VR. 02.00.00` and an `OS9Boot` file
  (13,835 bytes) — the OS-9 bootstrap. The product therefore functions as its
  own OS-9 distribution.
- 64K RAM, one 5.25in disk drive; the review recommends a second drive for
  data (the manual "encourages the user to use a second disk for file
  storage", and the review gives the undocumented `folder` utility as the way
  to redirect storage, changing the folder's device allocation, stored on the
  system disk). **Provenance of the 64K and single-drive figures:** both come
  from the 1986 review's summary line and from the MAME software-list comment,
  not from the product manual. The rendered manual pages read for this
  campaign state neither a RAM figure nor a required drive count (see §4.1
  below). They are therefore reported here as *review* claims, and are not
  upgraded to manual or primary-source verification.
- Display: 40-column text; Paint works in PMODE 4 (256×192, two colours plus
  artifact colours) and PMODE 3 (four colours).
- Input: joystick or mouse; cursor keys also work.
- Telecom needs an RS-232 Program Pak (not the built-in RS-232 port), hence a
  Multi-Pak Interface, hence a modem.
- Printer: 600 or 1200 baud only [V, 1986 review]; Radio Shack graphics
  printers named for Paint; no non-Tandy printer configuration.
- DeskMate 1.0 is not copy-protected [V].

**What the 1985 printed manual itself establishes.** The 1985 manual is an
image-only scan, but individual pages were rendered and read during the
qualification and again during this remediation (2026-12-25). Those pages
[V, 1985 manual p. 5] establish the loading sequence
and the equipment wording below, and nothing more:

- "Connect any 'optional' equipment you're using, such as a mouse, joystick,
  or printer, to the computer." The manual therefore treats mouse, joystick
  and printer as optional, and points to Chapter 18, "Telecom", for
  "information on setting up necessary communications equipment".
- Loading: "Place the DeskMate diskette in Drive 0, and close the drive door.
  Type `DOS` [ENTER]. If you have Disk Extended Basic, see Appendix G. In a
  few seconds, you'll see the OS-9 copyright message, followed by DeskMate's
  title screen, and then a date and time prompt." The manual's Appendix G is
  headed "Starting OS-9 from BASIC" (p. 174) — the same bootstrap role as
  Appendix F in the DeskMate 3 manual.
- The same page assumes a machine that displays `Disk Extended Color BASIC
  v.r. / Copyright (C) 19xx by Tandy / Under License from Microsoft`, and
  offers a reset-button retry rather than a hardware checklist.
- **Not established from the manual:** no page consulted states a RAM figure,
  a required number of disk drives, or a monitor requirement. The 64K and
  single-drive figures for DeskMate 1.0 therefore remain sourced to the 1986
  review and the MAME software-list comment, and are *not* upgraded to direct
  manual verification.

### 4.2 DeskMate 3, 1987 [V]

From the manual's "To use DeskMate, you need":

- "A 128K Tandy Color Computer 3 (second disk drive recommended)";
- "Color Monitor or Standard TV set (color recommended)"; the 80-column
  option is unavailable on a TV set and requires a color monitor.

The manual's own wording is "recommended", not "strongly recommended"; the
second drive appears both in that requirement sentence and again under "To
add to DeskMate's versatility, you can add"; the manual goes on to describe the
single-drive swap procedure, so the second drive is an option rather than a
requirement. (An earlier draft of this report wrote "strongly recommended";
the qualifier was editorial and has been removed.)

Optional: joystick or mouse, second disk drive, any printer with a serial
port ("You cannot use a Daisy Wheel printer for printing pictures you create
with the Paint application"). Telecom additionally requires a standard modem,
an RS-232 Program Pak, and a Multi-Pak Interface.

Disk Extended Colour BASIC 2.1 is required to type `DOS`; Appendix F of the
manual supplies a BASIC bootstrap for machines without it, and Appendix B is
an OS-9 primer. The manual states that folder pathnames "identif[y] a specific
folder created by the OS-9 operating system" and start with a drive number,
and warns that a directory cannot be deleted without an OS-9 system diskette.

Related requirement statements from the retrospective [V]: seven OS-9 Level II
windows are available, DeskMate 3 can be started from within OS-9, and "the
files are all in standard OS-9 Level II format", so its individual modules can
be run under a plain OS-9 session.

## 5. Emulator comparison

Considered, not assumed. No emulator was installed or executed during this
campaign; the columns record documented capability.

| Emulator | Host platforms | CoCo 1/2 | CoCo 3 | OS-9 L1/L2 | Automation | Debug/instrumentation | Media write | Licence / source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **MAME** (`coco`, `coco2b`, `coco3`, `coco3h`, `coco3p`, …) | macOS, Windows, Linux | yes | yes (NTSC/PAL, 6309 variants) | yes (L2 needs 128K+; MAME Testers #6639 was an L2 multi-drive FDC bug fixed in 0.189) | scripted keyboard injection (`natkeyboard`), Lua engine, `-autoboot_script` | built-in debugger, Lua memory access, video/audio recording | floppy images writable | BSD-3-Clause; ROMs required |
| **XRoar** 1.13.x | macOS (x86-64 binary), Windows, Linux, WebAssembly | yes | yes (`coco3`, PAL, GIME 1986/1987 option) | disk auto-detection of headerless OS-9 JVC images | `-type` scripted key input; `-trap`/`-trap-timeout`/`-trap-snap`; `-ui` module selection | GDB target (`-gdb`, default port 65520), `-trace`, per-subsystem debug flags, RAM dumps, snapshots | write-back **on by default**; `-no-disk-write-back` protects originals | open source (see the project's Redistribution notes); ROMs required |
| **VCC** (VCCE) | Windows only | no (CoCo 3 focused) | yes | yes | limited (not documented for scripting) | its own debugger? not verified | yes | GPL-3.0; ROMs required |
| **Mocha / JS Mocha** | browser, Java | yes | no (CoCo 2) | no | none meaningful | none | via snapshots | not intended for research |
| **DriveWire 4 + Becker port** (with XRoar/VCC) | Java | via emulator | via emulator | serves OS-9/NitrOS-9 disks over a serial channel | scriptable server side | wire-level disk access | yes | pairs with `hdbdw3bck.rom` in XRoar |
| **ToolShed** (`os9`, `decb`, `rma`, …) | macOS, Linux, Windows | not an emulator | not an emulator | offline RBF and Disk BASIC image access | CLI, fully automatable | `os9 ident/fstat/attr/dir/dcheck/dump` | yes, mutating unless prevented | open source; build from source (autotools) |

Assessment for this campaign:

- **XRoar** is the first choice for *driven* experiments: one documented
  command-line surface, scripted keyboard input, traps that can snapshot or
  quit on a condition, a GDB stub for breakpoints, and a documented option to
  suppress write-back so the original media is not mutated. It has no
  repository-supplied macOS install path, but an official x86-64 macOS binary
  is published.
- **MAME** is the first choice for *reference* provenance: its `coco_flop.xml`
  software list names the DeskMate images, their Tandy numbers and their
  CRCs, which is what made the hash check in §7.1 possible. MAME also has the
  widest machine matrix (CD-6809, Deluxe CoCo, CoCo 2B, 6309 variants), which
  matters when asking "which machine did Tandy test against".
- **VCC** is the closest to a stock 128K CoCo 3 with Multi-Pak, FD-502 and
  Becker port, but it is Windows-only and the repository's existing emulator
  laboratory is already Windows-based; it is therefore a cross-check, not the
  primary instrument for a POSIX host.
- **Offline tools** should come first for format questions: with the images in
  hand, directory listings and file extraction need no emulator at all, and
  this campaign's file inventory (§7) was produced that way.

## 6. Annotated inventory of historical resources

Annotations state what each source actually supports, and what it does not.
Access date for all online items: 2026-12-23 (local; 2026-12-24 UTC).

### 6.1 Primary documents

1. **DeskMate 3 manual** (Tandy, 26-3262).
   `https://colorcomputerarchive.com/repo/Documents/Manuals/Applications/Deskmate%203%20(Tandy).pdf`
   — 22,220,625 bytes, SHA-256 `1103f3da4eb96a4c74e7504b6c8e0aebc36751d78cd36eede82b31a9d01ae06e`.
   Text layer present (OCR); read in full by stream extraction. Supplies the
   requirements in §4.2, the application list, the OS-9 statements, and
   Appendices B and F. **Caveat:** OCR is noisy (e.g. "Desk.Mate", "CALIJG",
   "05-9"); quoted fragments were taken from passages whose context is
   internally consistent. Screenshot-only pages were not interpreted.
2. **DeskMate manual** (Tandy, 1985, 26-3259).
   `https://colorcomputerarchive.com/repo/Documents/Manuals/Applications/Deskmate%20(Tandy).pdf`
   — 12,414,569 bytes, SHA-256 `7440130eaaa9a3869e79f6b4c56cdcf2c95c0b1ac5d12b735e2f8482956c692d`.
   **Image-only scan: 386 embedded images, zero text streams.** Its content
   was therefore *not* read, and no claim in this report rests on it.
3. **DeskMate Quick Reference Guide** (Tandy).
   `https://colorcomputerarchive.com/repo/Documents/Manuals/Applications/DeskMate%20Quick%20Reference%20Quide%20(Tandy).pdf`
   — image-only (6 images, no text). A ManualsLib transcription exists for the
   CoCo 3 quick reference, but it is a third-party OCR of a copyrighted
   document and is treated as [S] only.
4. **The Rainbow, April 1986**, "DeskMate — An All-Purpose Package for CoCo",
   James G. Kriz, pp. 198–199.
   `https://archive.org/download/rainbowmagazine-1986-04/The_Rainbow_Magazine_04_1986_djvu.txt`
   The single most useful primary source for DeskMate 1.0: requirements,
   price, OS-9 bundling, application behaviour, and the observation that the
   product is unprotected. Same issue carries the Radio Shack "DeskMate
   7-in-1" advertisement (26-3259, $99.95).
5. **The Rainbow, May 1986**, pp. 219ff, "DeskMate's Attributes Define…"
   `https://archive.org/download/rainbowmagazine-1986-05/The_Rainbow_Magazine_05_1986_djvu.txt`
   — a comparison of the CoCo DeskMate with the Tandy 1000 product. Contains
   the clearest file-format statement found: Telegram/text mode "gives options
   to open (load) a text file with a .DOC extension"; "The .DOC extension is
   automatically added when the buffer contents are saved"; and "If an
   extension is supplied ('Send' requires an extension), any DeskMate or OS-9
   file can be transferred". Also documents the 13K terminal buffer.
6. **The Rainbow, December 1987**, "DeskMate 3 — Some Important Extras for
   CoCo 3", pp. 129ff.
   `https://archive.org/download/rainbowmagazine-1987-12/The_Rainbow_Magazine_12_1987_djvu.txt`
   — the only close reading of DeskMate 3 found: dates, OS-9 Level II, the
   two-disk layout, 40/80 column switching, XMODEM, printer baud range, the
   Index Cards → Filer rename, and cross-version file compatibility.
7. **Tandy catalog-number price list.**
   `https://colorcomputerarchive.com/repo/Documents/Catalogs/Radio%20Shack/Tandy%20Catalog%20Numbers.txt`
   — line 821: `26-3259 COCO DeskMate 99`; adjacent lines show `26-3260`
   Personafile, `26-3261` Cash Budget Management, `26-3263` TRSCOPY. The list
   contains no 26-3262 entry, so it cannot corroborate the DeskMate 3 number;
   that number rests on the MAME software list and the repository's existing
   citation of the 1988 Tandy catalog.
8. **TOSEC-PIX Tandy CoCo applications manual DAT** (v2022-12-21).
   `https://minerva-archive.org/assets/dats/TOSEC-PIX/Tandy%20Radio%20Shack/TRS-80%20Color%20Computer/Manuals/Applications/...`
   — independently lists "DeskMate (1987-03)(Tandy)[quick reference]" and
   "DeskMate Quick Reference Quide (1987)(-)", i.e. a 1987-03 date for the
   quick reference. A provenance aid, not a technical source.

### 6.2 Media catalogues and machine-readable inventories

9. **MAME `hash/coco_flop.xml`** (mamedev/mame, master).
   `https://raw.githubusercontent.com/mamedev/mame/master/hash/coco_flop.xml`
   — authoritative-for-emulation entries (`deskmate`, `dskmate3`) with dates,
   Tandy numbers, per-disk filenames, sizes (161,280), CRC-32 and SHA-1, plus
   a machine-generated comment `<!-- 64K required -->` on `deskmate`. This is
   a community-maintained catalogue, so its "year" fields are secondary
   evidence about Tandy, but its hashes are checkable, and were checked.
10. **TRS-80 Color Computer Archive disk index.**
    `https://colorcomputerarchive.com/repo/Disks/Applications/`
    Lists `Deskmate (Tandy).zip`, `Deskmate 3 (Tandy) (Coco 3).zip`,
    `Deskmate 3 (Tandy) (Hi-Res Joystick Interface) (Coco 3).zip` and
    `Deskmate 3 (Tandy) (360K) (OS-9) (Coco 3).zip`. The last two are
    *uninspected* variants and are a plausible source of additional versions.
11. **1994 community register**, "The Giant List of Deskmate 3 Programs v1.00",
    Kenneth Udut, 20-SEP-1994.
    `http://ftp.oldskool.org/pub/tvdog/tandy1000/deskmate/dm_progs.txt`
    Covers only the x86/Model 4 lineage. Its CoCo relevance is the admission
    quoted in §2.5.
12. **NitrOS-9 ToolShed** (`os9`, `decb`, `rma`, `rlink`, `rdump`).
    `https://github.com/nitros9project/toolshed`, manual at
    `https://toolshed.sourceforge.net/ToolShed.html`. `os9` reads OS-9 RBF
    images; `decb` reads Disk BASIC images. Used here only as a *layout
    reference* (`include/os9path.h`) because it could not be built on this
    host (§8).

### 6.3 Secondary sources consulted

13. Benj Edwards, "Remembering Radio Shack's Windows Competitor: Tandy
    DeskMate", How-To Geek, 2021-08-02 [S]. Useful orientation to the family;
    states that on the Model 4 DeskMate ran over TRSDOS and on the Color
    Computer 3 "it served as a shell for OS-9" — consistent with §4, but a
    secondary statement.
14. Nerdly Pleasures, "Tandy Deskmate — Tandy's Ace in the Hole", 2024-07-18
    [S]. Lists the family (Tandy 1000, 2000, IBM PC, TRS-80 Model 4, Color
    Computers) and states the 1984 origin of the PC product.
15. *The Rainbow* Ten Year Index, `rainbow_reviews.txt` [V as a finding aid].
    Indexes "DESKMATE APR 1986 198", "DESKMATE MAY 1986 219", "DESKMATE 3
    DEC 1987 129" — the three reviews located and read.

## 7. Preliminary file-format research questions

### 7.1 What was measured, and with what

Three distribution images were downloaded into temporary storage outside the
repository (not committed), and inspected read-only with
[`os9_rbf_inventory.py`](os9_rbf_inventory.py), a 200-line stdlib-only reader
written for this campaign. It parses the RBF identification sector, walks
file-descriptor segment lists and decodes 32-byte directory entries. Its
attribute and size fields are read from the file descriptor, not inferred.

The three images hash-match the MAME software list exactly:

| Image | bytes | CRC-32 | MAME list | SHA-256 (first 16) |
| --- | --- | --- | --- | --- |
| `DESKMATE.DSK` (1985) | 161,280 | `b467a8cb` | match | `a584f55a58f0e9e2` |
| `DSKMATE1.DSK` (1987, disk 1) | 161,280 | `c24535a7` | match | `ccb68d4166d58115` |
| `DSKMATE2.DSK` (1987, disk 2) | 161,280 | `0af29e0d` | match | `ba2a566e1f64300d` |

All three identification sectors agree: `dd_tot` = 630 sectors,
18 sectors/track, 79-byte allocation bitmap, one sector per allocation bit,
root file descriptor at LSN 2, 256-byte sectors. This is a 35-track,
single-sided, single-density 5.25in disk. The disk name (`dd_nam`) is
`DeskMate` on the 1985 image and `DeskMate Disk` on both 1987 images. The
extracted inventory is committed as
[`distribution-media-inventory.csv`](distribution-media-inventory.csv).

### 7.2 Observations that raise format questions

1. **A common OS-9 file system, not a proprietary container. [V]** Both
   products keep their data as ordinary OS-9 files in a root directory, with
   applications in a single `cmds` directory. Any CoCo DeskMate extractor
   therefore needs an RBF reader, not a bespoke parser — and any *descriptor*
   of the formats must describe the *file contents* only.
2. **Extension-bearing names carry the type. [V]** Observed extensions:
   `.DOC` (text), `.PIC` (Paint), `.FIL`/`.fil` (Filer card files), `.HLP`
   (help), `.RES` and `.DESK` (configuration). The May 1986 review's
   statement that `.DOC` "is automatically added when the buffer contents are
   saved" agrees. **Open question:** the April 1986 review says each file "is
   linked to the application that created it" and is opened by selecting it
   on the main menu, but the mechanism (extension, OS-9 user attributes, or
   in-file header) is not established. OS-9 offers per-file attribute bits
   and a data-permission byte, which the observed
   `-sewpr`/`---wp-` differences hint at but do not prove.
3. **All `.PIC` files are the same size. [V]** Every Paint file on the
   vendor sample-data disks is exactly 14,224 bytes: **40 files in total, 38
   across the 1987 data disks and 2 across the 1985 data disks**. Per-disk
   counts are `DM3DATA1`–`DM3DATA3` 10 each, `DM3DATA4` 6, `DM3DATA5` 2, and
   `DMDATA1`/`DMDATA2` 1 each; the remaining data disks carry none.
   **Sample scope:** this is a count over those eleven sample-data images,
   not over the distribution images (which contain no `.PIC` files) and not
   over any `.PIC` file that may exist elsewhere; it is also not a claim
   about all `.PIC` files that DeskMate could ever have written. A fixed-size
   record implies no per-file header of variable length; a fixed 14,224 =
   0x3790 does not equal any obvious CoCo 3 screen size (256×192 at 2bpp is
   12,288; 320×200 at 4bpp is 32,000). **[I]** 14,224 may be an image area
   plus a fixed trailer: the final ~90 bytes of two different pictures are
   byte-identical, while the preceding data differs. Across the wider sample
   there is *no* common suffix shared by all pictures — long shared suffixes
   occur in subsets (for example `DMDATA1/colors.PIC` and
   `DMDATA2/recogniz.PIC` share a 480-byte tail, and most pairs share at
   least 64 bytes), so the "~90 bytes" figure describes a subset, not a
   constant. Whether that trailer is palette data, a pattern set, or a defect
   in my reading is unresolved. This is the single most tractable next
   experiment (see §12).
4. **`.FIL` files show an explicit field-marker scheme. [V]** In the 1987
   `Sample.fil` the bytes read
   `00 01 7b | 81 "Cunningham" 82 "Andrea" 83 "May 17" ff | 81 "Davis" … ff`.
   The 1985 `Sample.FIL` shows the same markers with the *format template*
   in the field positions (`81 "LAST NAME...:  "`, `82 "FIRST NAME..:  "`,
   `83 "BIRTHDAY....:  "`). **[I]** `0x81`, `0x82`, `0x83` are field indices
   with the high bit set and `0xFF` terminates a record. If confirmed, the
   same delimiter-per-field scheme should be comparable with the x86
   DeskMate Filer/address-book work already in this repository — a concrete
   cross-lineage comparison, and a candidate answer to the "Index Card files
   are converted automatically" claim in the 1987 retrospective.

   **Bound the claim in two directions.** First, `0x81`–`0x83` is not the
   whole marker range: `CCclub.FIL` on the 1985 data disks contains the
   high-bit field markers `0x80`, `0x81`, `0x82`, `0x83`, `0x84`, `0x85`,
   `0x86`, `0x88` and `0x8A`, so any general rule must allow markers beyond
   the three birthday-card fields of the Sample files [V]. Second, that
   wider range is a *byte-value census*, not a proven marker structure: the
   same files also contain high bytes well outside it (`0x98`, `0xA4`,
   `0xBC`, …), and nothing in this campaign distinguishes a marker byte from
   a data byte with the same value. The three `.FIL` files examined all open
   with a three-byte big-endian value: `00 01 7b` (379) in the 1987
   `Sample.fil`, `00 01 66` (358) in the 1985 `Sample.FIL`, and `00 07 e2`
   (2018) in `CCclub.FIL` — which is plausibly a data-area length and is
   **not** a confirmed field. The marker semantics therefore remain a
   hypothesis. **FP-Q013: the earlier prose named three examined files but
   listed only two values; the third is `CCclub.FIL`'s `00 07 e2`. Recording
   the missing value does not advance the claim: three leading values are
   still three observations, the field-marker semantics are still undecoded,
   and nothing here identifies a marker byte as distinct from a data byte of
   the same value.**
5. **Programs are OS-9 modules. [I]** The `DM*` files are 0.4–23 KB with OS-9
   attributes and are invoked by name; they are almost certainly OS-9
   executable modules with a module header and (for the larger ones) a
   `sync`/CRC field. This was **not** verified: no module header was parsed in
   this session, and the module files' contents were not committed.
6. **Configurations differ by version. [V]** 1985 media holds
   `CONFIG.RES` (279 bytes); 1987 media holds `CONFIG.DESK` (275 bytes) on
   disk 1. Whether either relates to the x86 `DESKMATE.INI`-style files is an
   open question.
7. **Sample data disks ship with the product. [V]** The 1985 archive includes
   `DMDATA1..4.DSK` and the 1987 archive `DM3DATA1..9.DSK`, all OS-9 RBF,
   named `Desk Data` (1985) and `DeskMate` (1987). Their `.DOC` files are
   plain text of varying size; `.PIC` files are the fixed size above. These
   disks are the cheapest source of known-good fixture data for any future
   codec work, and they came from the vendor.

### 7.3 Questions to answer before any codec work

- Q1. Is the Filer record delimiter really index-with-high-bit (`0x81…`)? Does
  the count of markers equal the number of fields in the format record?
- Q2. Does the 1985 `.FIL` (format template stored in-file) plus the 1987
  `.fil` (no template seen) reflect a real format change, or two different
  fixtures? The 1987 file may rely on a format record stored elsewhere.
- Q3. What is in the 14,224-byte `.PIC`? Is the tail deterministic for a
  given save, or constant across all files? Is the image 2bpp or 4bpp, and in
  what bit/interleave order?
- Q4. Does the CoCo `.DOC` file have any framing at all, or is it raw text
  with OS-9 end-of-line bytes alone?
- Q5. Does anything in the CoCo files resemble the x86 DeskMate structures
  this repository already documents, or is the resemblance limited to shared
  product vocabulary (Calendar, Text, Filer, Ledger, Paint, Telecom)?

## 8. Assessment of the local Mac as a research workstation

Measured on this host during the campaign:

| Item | Value |
| --- | --- |
| macOS | 12.7.6 (21H1320) |
| Hardware model | MacPro6,1 |
| CPU | Intel Xeon E5-2697 v2 @ 2.70 GHz, x86-64 |
| Cores | 12 physical, 24 logical |
| Memory | 68,719,476,736 bytes (64 GiB) |
| Free disk | ~373 GiB |
| Compiler | Apple clang 14.0.0 (CommandLineTools), `make` 3.81 |
| Python | 3.9.6 (system), stdlib only |
| Node | 22.24.0 via nvm, npm present |
| Package managers | **none installed** (no Homebrew, no MacPorts, no `pkg-config`) |
| Emulator installations | **none found** (no `/Applications` entry, nothing on `PATH` for `mame`, `xroar`, `vcc`, `mess`, `os9`, `decb`, `drivewire`) |
| ROM images | none present |
| PDF/archive tooling | no `pdftotext`, `qpdf`, `mutool`, `gs`, `7z`; `unzip` and `tar` present |

Suitability: **sufficient, with preparation**. The CPU, memory and disk are far
beyond what 6809 emulation needs; an emulator could run at full speed with
large snapshot/dump budgets. The gaps are all software-layer:

- **No emulator, no ROMs.** Both XRoar and MAME require CoCo ROM images
  (`coco3.rom`, `bas13.rom`, `extbas11.rom`, `disk11.rom` for XRoar;
  ROM sets for MAME) which the project must obtain from an archive under its
  normal provenance rules, and which must not be committed.
- **XRoar's macOS binary is x86-64**, which this Intel host can run directly.
  Building from source is worse-supported here: no `pkg-config`, no autotools
  for ToolShed, no SDL2/GTK headers.
- **`tools/audit_repository.py` cannot run on Python 3.9.6.** It fails with
  `AttributeError: 'PosixPath' object has no attribute 'is_junction'`
  (`src/deskmate_formats/supervisor/draw_comparison_audit.py:39`), a Python
  3.12 API. The repository's local verification path therefore needs a newer
  interpreter than this host has. `python -m reuse lint` also could not be run
  — the `reuse` module is not installed. Both are recorded as environment
  limits, not as passing checks (§14).
- No elevated privileges were used or requested during this campaign, and no
  software was installed.

## 9. Proposed reproducible research environment

Recorded as a procedure; **not executed** in this campaign.

### 9.1 Fixed inputs (provenance first)

1. Create a workspace outside Git, e.g. `~/coco-recon/{media,roms,images,out}`.
2. Fetch the DeskMate distributions and record hashes before use. Verification
   receipt used here:
   - `DESKMATE.DSK` CRC-32 `b467a8cb`
   - `DSKMATE1.DSK` CRC-32 `c24535a7`
   - `DSKMATE2.DSK` CRC-32 `0af29e0d`
3. Copy images to a working directory and set them read-only
   (`chmod a-w`) so no accidental write-back can alter the originals; XRoar
   additionally supports `-no-disk-write-back`.
4. Never commit images, ROMs or extracted vendor binaries. Commit only
   derived inventories and hashes, as this campaign does.

### 9.2 Emulator installation (documented, not performed)

Preferred (no system-wide change): download the published XRoar macOS x86-64
binary into the workspace, unzip it, and run it from there. If a package
manager is later approved for the host, `brew install xroar` is the shortest
path; otherwise add `/opt/homebrew`-style tooling only with operator consent.

MAME would be installed as a user-level binary likewise. A Python newer than
3.12 should be installed in an isolated environment (the repository has its own
campaign environment isolation guidance) so `tools/audit_repository.py` and
`reuse` can run.

### 9.3 Offline tools

ToolShed (`os9`, `decb`) needs autotools; `./autogen.sh && ./configure && make`.
Until that is possible, `os9_rbf_inventory.py` from this campaign covers
listing; `os9 copy`/`os9 dump` would be needed for bulk extraction.

### 9.4 Launch shapes to standardise on

XRoar, illustrative and untested here:

```sh
xroar -machine coco3 -ram 128 -no-disk-write-back \
      -load-fd 0 work-disk1.dsk -load-fd 1 work-disk2.dsk \
      -type 'DOS\r' -trap-timeout 30
```

MAME, illustrative and untested here:

```sh
mame coco3 -rompath roms -flop1 work-disk1.dsk -flop2 work-disk2.dsk \
     -window -snapsize 640x480
```

Both are placeholders for a qualified command; the qualification itself is
§10.

## 10. Proposed experimental qualification procedure

A staged procedure, ordered so that each step is cheap and falsifiable. Steps
marked (done here) were completed in this campaign; the rest are proposed.

- **Q0 — provenance (done here).** Hash the three images; match against the
  MAME software list. Result: 3/3 match. Record the match in the campaign log.
- **Q1 — offline inventory (done here).** List the images with
  `os9_rbf_inventory.py`; write the CSV; confirm directory structure against
  the manual's description of program folders. Result: consistent.
- **Q2 — emulator smoke test.** Install XRoar at user level; boot the 1985 image
  on `-machine coco2` (or `coco` with `-ram 64`) with `-no-disk-write-back`.
  Success criterion: the DeskMate main menu appears on screen and a screenshot
  is captured. This is the first step that cannot be done without ROM images.
- **Q3 — reachability of the data path.** Create one file in each of Text,
  Filer, Paint and Ledger on a scratch copy of a data disk; save; quit.
  Success criterion: the new names appear in the offline inventory of the
  scratch image (no emulator introspection needed).
- **Q4 — byte-level differentials.** Compare an empty disk, a one-record
  Filer file, a two-record Filer file and a modified one, produced through the
  emulator. This is the experiment that would settle §7.2(4) rather than
  leaving it as an inference.
- **Q5 — Paint geometry.** Save a picture drawn as a known test pattern (for
  example a single colour in a known rectangle) and derive the bit packing, byte
  order and the trailing region from the difference against a blank save.
- **Q6 — module headers.** Parse the OS-9 module header of `DMmenu`, `DMapps`
  and one application module offline: `sync` two bytes `0x87 0xCD`, length,
  CRC, type, language, owner, name, revision. Success criterion: the CRC over
  the module matches a computed one. No emulator needed.
- **Q7 — cross-lineage comparison.** Reuse the repository's existing x86
  Filer/address-book findings and ask whether the `.FIL` marker scheme is
  shared, analogous, or unrelated. Write up as a separate note.
- **Q8 — automation hardening.** Only after Q2–Q5 succeed: wrap XRoar with
  `-type`/`-trap-snap` sequences into a scripted, re-runnable run that
  reproduces a byte-identical fixture, and record the exact version, options
  and ROM hashes.

## 11. Unresolved questions and conflicting evidence

1. **DeskMate 3 availability date.** The *Rainbow* retrospective says December
   1986; the manual carries a 1987 printing; MAME's software list says 1987;
   the CoCo 3 itself shipped 31 July 1986. A December 1986 introduction cannot
   be dismissed, but no primary Tandy document stating a date was read here.
2. **Is there a separate "DeskMate for OS-9" product?** The repository's
   installation registry has a separate `os9-deskmate` entry, sourced to the
   1994 register. That register names only "CoCo and Model IV Deskmates" and
   says the author has no details. Both CoCo products are OS-9 applications,
   and the repository's own `coco-deskmate` entry already exists. **The two
   registry rows may be the same product described twice**; reconciling them
   is a documentation task, not a research one, and was deliberately left
   unedited here.
3. **OS-9 bundled or required?** The 1986 review says DeskMate 1.0 "includes
   enough of the OS-9 operating system to function completely". The 1985 media
   contains `OS9Boot` and a kernel string, which agrees. But the DeskMate 3
   manual's Appendix F gives a BASIC bootstrap for users who "do not have the
   OS-9 System", which reads as a user who has the *system* on some other
   diskette. Both statements can be true; the exact OS-9 component inventory
   on the 1985 disk was not measured.
4. **RAM figures.** Three sources give 64K for DeskMate 1.0 (review text,
   MAME software-list comment, and the requirement "64K CoCo with at least one
   disk"). No Tandy-stated figure was read directly, because the 1985 manual
   has no text layer.
5. **Price.** $99.95 in the advertisement and the review; "99" in the price
   list. Not a conflict so much as a rounding/first-digit drop in the listing.
6. **Media variants.** `Deskmate 3 (Tandy) (Hi-Res Joystick Interface) (Coco 3)`
   and `(360K) (OS-9)` are listed by the archive and not inspected. Whether
   they are revisions, repackagings, or patched images is unknown; the 360K OS-9
   variant in particular could represent a third-party hard-disk adaptation
   rather than a Tandy release.
7. **A CoCo DeskMate continuation after 1987.** Nothing was found. The family
   later continued on x86 as DeskMate 3.x/WinMate, but no evidence of a
   Color Computer successor was located. Absence of evidence only.
8. **The `.PIC` trailing region** (§7.2(3)) and the **`.FIL` marker scheme**
   (§7.2(4)) are the two concrete unresolved technical questions this campaign
   leaves open.
9. **Manual OCR quality.** All quotations from the DeskMate 3 manual pass
   through OCR. Where a quoted phrase is load-bearing (the 128K requirement,
   the OS-9 statements) the surrounding paragraph is coherent, but an operator
   should confirm against page images before publication.

## 12. Recommended next steps

1. **A dedicated format campaign for the CoCo `.FIL` and `.PIC` files**, using
   the vendor-supplied sample data disks that are already available:
   differential saves through an emulator (§10, Q4/Q5), plus a module-header
   parse (Q6) that needs no emulator. This is the highest-value follow-up and
   does not depend on the Mac having an emulator yet.
2. **Qualify XRoar on the host** with the published x86-64 macOS binary away
   from system paths, and record the ROM provenance. Until then no claim of a
   launch should be made for this lineage.
3. **Reconcile the registry rows** `coco-deskmate` and `os9-deskmate` in
   `docs/ecosystem/deskmate-installation-registry.json`, and add the DeskMate 3
   entry (26-3262), whose media identity is now hash-verified.
4. **Acquire the two uninspected DeskMate 3 variants** and compare against the
   verified pair; a hash-level comparison alone would classify them.
5. **Obtain a text-layer or human transcription of the 1985 manual** (or
   transcribe only the requirements and file-format pages) so that the 1985
   requirement column stops resting on a 1986 magazine review.
6. **Register campaign `COCO-RECON-001`** in
   `docs/research/campaign-inventory.json` if the operator wants this work
   tracked; the inventory was deliberately not edited by this campaign.

## 13. Complete source inventory

All URLs accessed 2026-12-23 local (2026-12-24 UTC) unless noted.

| # | Source | URL | Type | Used for |
| --- | --- | --- | --- | --- |
| 1 | DeskMate 3 manual (Tandy) | https://colorcomputerarchive.com/repo/Documents/Manuals/Applications/Deskmate%203%20(Tandy).pdf | primary, OCR text | requirements, apps, OS-9, appendices |
| 2 | DeskMate manual (Tandy, 1985) | https://colorcomputerarchive.com/repo/Documents/Manuals/Applications/Deskmate%20(Tandy).pdf | primary, image-only | held but unreadable |
| 3 | DeskMate Quick Reference (Tandy) | https://colorcomputerarchive.com/repo/Documents/Manuals/Applications/DeskMate%20Quick%20Reference%20Quide%20(Tandy).pdf | primary, image-only | none |
| 4 | The Rainbow, April 1986 | https://archive.org/download/rainbowmagazine-1986-04/The_Rainbow_Magazine_04_1986_djvu.txt | contemporary periodical | pp. 198–199 review; 26-3259 advert |
| 5 | The Rainbow, May 1986 | https://archive.org/download/rainbowmagazine-1986-05/The_Rainbow_Magazine_05_1986_djvu.txt | contemporary periodical | `.DOC` extension statement |
| 6 | The Rainbow, December 1987 | https://archive.org/download/rainbowmagazine-1987-12/The_Rainbow_Magazine_12_1987_djvu.txt | contemporary periodical | DeskMate 3 review, pp. 129ff |
| 7 | Rainbow ten-year review index | https://colorcomputerarchive.com/repo/Documents/Magazines/Rainbow,%20The/rainbow_reviews.txt | finding aid | located the three reviews |
| 8 | Tandy catalog numbers | https://colorcomputerarchive.com/repo/Documents/Catalogs/Radio%20Shack/Tandy%20Catalog%20Numbers.txt | contemporary price list | 26-3259 price |
| 9 | MAME software list | https://raw.githubusercontent.com/mamedev/mame/master/hash/coco_flop.xml | emulator catalogue | hashes, numbers, 64K comment |
| 10 | CoCo Archive disk index | https://colorcomputerarchive.com/repo/Disks/Applications/ | archive index | located images and variants |
| 11 | DeskMate media archive | https://colorcomputerarchive.com/repo/Disks/Applications/Deskmate%20(Tandy).zip | media (temp only) | inventory, hashes |
| 12 | DeskMate 3 media archive | https://colorcomputerarchive.com/repo/Disks/Applications/Deskmate%203%20(Tandy)%20(Coco%203).zip | media (temp only) | inventory, hashes |
| 13 | 1994 DeskMate program register | http://ftp.oldskool.org/pub/tvdog/tandy1000/deskmate/dm_progs.txt | contemporary listing | family scope, CoCo gap |
| 14 | XRoar manual (1.13) | https://www.6809.org.uk/xroar/doc/xroar.shtml | emulator documentation | automation, debugging, OS-9 image handling |
| 15 | XRoar project page | https://www.6809.org.uk/xroar/ | emulator documentation | macOS binary, version 1.13.1 (2026-11-15) |
| 16 | MAME coco3 driver source | https://github.com/mamedev/mame/blob/master/src/mame/trs/coco3.cpp | emulator source | machine variants |
| 17 | MAME Testers #6639 | https://mametesters.org/view.php?id=6639 | defect record | OS-9 L2 multi-drive FDC history |
| 18 | VCC (VCCE) repository | https://github.com/VCCE/VCC/ | emulator source | Windows-only, features |
| 19 | JS Mocha | https://www.haplessgenius.com/mocha/ | emulator page | browser emulator scope |
| 20 | ToolShed manual | https://toolshed.sourceforge.net/ToolShed.html | tool documentation | `os9`/`decb` capabilities |
| 21 | ToolShed headers | https://raw.githubusercontent.com/nitros9project/toolshed/main/include/os9path.h | tool source | RBF structure used by the reader |
| 22 | How-To Geek DeskMate article | https://www.howtogeek.com/743142/remembering-radio-shacks-windows-competitor-tandy-deskmate/ | secondary | family orientation |
| 23 | Nerdly Pleasures DeskMate article | http://nerdlypleasures.blogspot.com/2024/07/tandy-deskmate-tandys-ace-in-hole.html | secondary | family orientation |
| 24 | TOSEC-PIX applications DAT | https://minerva-archive.org/assets/dats/TOSEC-PIX/Tandy%20Radio%20Shack/TRS-80%20Color%20Computer/Manuals/Applications/... | catalogue | 1987-03 quick reference date |

Local artefacts created for this campaign (all inside the repository):

| File | Purpose |
| --- | --- |
| `docs/research/coco-deskmate-os9-001/report.md` | this report |
| `docs/research/coco-deskmate-os9-001/os9_rbf_inventory.py` | read-only OS-9 RBF inventory reader |
| `docs/research/coco-deskmate-os9-001/distribution-media-inventory.csv` | directory inventory of the three verified images |

Temporary material held outside the repository and **not** committed: the three
manual PDFs, three Rainbow issue text files, the MAME software list, the XRoar
manual, four disk archives (16 images) and a PDF text extractor.

## 14. Agent capabilities and limitations encountered

### Capabilities demonstrated

- Identified the repository from the public GitHub API and confirmed it
  against the project website's own source link; cloned anonymously over HTTPS
  into an empty working directory; created the assigned branch.
- Located and read repository policy (`AGENTS.md`, `CONTRIBUTING.md`) and the
  existing non-x86 registry entries, and avoided duplicating the completed
  work.
- Conducted targeted web and archive research, distinguished the primary
  from secondary material in the write-up, and did not treat any instruction
  found in an external document as an instruction to the agent.
- Because no PDF text tooling was installed, wrote a stdlib-only PDF stream
  text extractor and used it to read the 22 MB DeskMate 3 manual, detecting
  correctly that a second manual had no text layer.
- Because ToolShed could not be built, wrote a read-only OS-9 RBF reader from
  the RBF structures in the ToolShed headers, and used it to produce a
  reproducible inventory of the distribution media; found and fixed a
  recursion fault on the `.`/`..` entries during development.
- Cross-validated the downloaded media against the MAME software list by
  CRC-32 (three of three match) rather than assuming the archives were the
  same release.

### Limitations encountered, and how they were handled

- **No emulator and no ROM images on the host.** No launch, screenshot or
  emulator-mediated experiment was attempted. The emulator comparison in §5 is
  documentary. This is the largest gap between this report and a qualified
  experimental result.
- **No package manager, no `pkg-config`, no autotools, no SDL2/GTK** on the
  host, so no tool could be built from source. A user-level download procedure
  is documented instead of an installation.
- **`tools/audit_repository.py` fails on Python 3.9.6**
  (`PosixPath.is_junction` requires Python 3.12), and `reuse` is not
  installed, so the repository's required local checks could not be executed.
  `git diff --check` and a manual sidecar review were performed instead (§15).
- **No PDF, 7-Zip or archive tooling** beyond `unzip`; worked around as above.
- **The 1985 manual is an image-only scan**, so its own requirement statements
  could not be verified from the primary document.
- **Time-boxed search depth**: two DeskMate 3 media variants and the archived
  `(360K) (OS-9)` variant were not downloaded, and the MAME `coco_coco3`
  cartridge list was not examined for DeskMate entries.
- No credentials, personal data, elevated privileges, remote repository
  writes or prohibited binaries were used or stored.

## 15. Verification performed for this report

- `git status` clean for all pre-existing files; the branch contains only the
  additions listed in §13.
- `git diff --check` against the base commit: no whitespace errors.
- `os9_rbf_inventory.py` executed successfully against three distribution
  images and two sample-data images; output cross-checked against the
  DeskMate 3 manual's statement that disk 1 holds the OS and Ledger.
- CRC-32 of the three distribution images compared with MAME `coco_flop.xml`:
  three matches.
- REUSE sidecar files added for every new file, following the repository's
  existing `.license` convention.
- Confirmed that no disk image, ROM, PDF or vendor binary was added to Git:
  only text, CSV and one original script.
- **Not verified:** any emulator run; the repository's `audit_repository.py`
  and `reuse lint` checks; the two uninspected DeskMate 3 variants.

### 15.1 Verification of the revision described above

Re-checked while applying the qualifications (2026-12-25), against the local
copies of the same public media:

- the three distribution images were re-hashed and again match the MAME
  `coco_flop.xml` CRC-32 values (`b467a8cb`, `c24535a7`, `0af29e0d`);
- the `.PIC` census in §7.2(3) was re-derived from the eleven sample-data
  images with the corrected reader: 38 files on the 1987 disks, 2 on the 1985
  disks, all 14,224 bytes;
- the `.FIL` contents in §7.2(4) were extracted again and compared byte for
  byte with the quoted records;
- the 1985 manual pages quoted in §4.1 were re-rendered and read directly;
- `distribution-media-inventory.csv` was regenerated from the three images
  and differs from the committed version in the `attributes` column only.
- The independent qualification test suite in
  `qualification/deepseek/test_os9_rbf_inventory.py` now passes in full, as do
  the remediation tests in `remediation/particle/`.

Still not verified: any emulator run, and the two uninspected DeskMate 3 media
variants.
