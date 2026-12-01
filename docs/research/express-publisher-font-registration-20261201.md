# Express Publisher FastFont registration and metrics database qualification (FR-07B)

Campaign `freebuff/express-publisher-font-registration-analysis`, 2026-12-01,
based on integrated revision `22316785f39c67aa73363ac4ab5206d8e18b14fa`.
This record executes the continuation of
[FR-07](format-readiness/campaigns/07-ff1-cross-application.md) left open by
the [FF1 cross-application report](ff1-cross-application-20261129.md): Express
Publisher accepted nothing that was merely copied into `C:\EXPRESS\FONT`, and
its Font Install path had never been reached.

This campaign stopped at **Phase A**. Phase B, the native qualification, was
not started because Telecommunications 005 held emulator custody throughout the
run, and both of its stations were live on loopback automation ports when the
launch was attempted. No guest was launched, no image was mutated and no
registration, rendering or interoperability claim is made here. What follows is
documentary evidence read from inspected pages, measured properties of the
installed files and media, bounded static analysis, and one executable
experiment matrix for the next exclusive session.

## Summary

| Question | Answer | Basis |
| --- | --- | --- |
| What is the documented installation procedure? | Copy the FF1 into the font directory, run the Installation Program, tick **Install Atech FastFonts**, highlight and double-click each face, then press **Install**. Twelve typefaces at a time. | Manual pages 97, 139 and 140, inspected as page images |
| Do the distribution media contain what FR-07's continuation plan named? | **Partly.** The plan named "Disk 1 and Disk 3". Disk 1 carries `INSTALL.PDM` and `FONT.EPB`; Disk 3 carries only the runtime font module `DMFONT.EPB`; the purchased faces are on **Disk 2** as `XTRAFONT.EPB`. All three images are present and verified. | FAT12 inventory of the three built images, hashes below |
| What is in the font databases? | `MSTRFONT.DAT` is 238 fixed 1,081-byte records; `SLVEFONT.DAT` is four records of the same size. Every `SLVEFONT` record is **byte-identical** to its `MSTRFONT` counterpart. | Whole-file and record-level comparison |
| Where does a registration record come from? | The purchased-face package `XTRAFONT.EPB` ships **no database**, and `FONT.EPB` ships both databases. The only available source of a record for a purchased face is therefore the master catalogue, which is consistent with the measured byte-identity and inconsistent with the slave being computed from the FF1 file. | Package inventory plus record comparison; still a static inference |
| Is the slave a per-character metrics cache? | **Not established, and the earlier 224-entry reading is not supported.** The record's shared region is identical across 176 of 238 catalogue faces, so it cannot be per-face advance data. | Record-level measurement corrected below |
| Is registration, rendering or save measured? | **No.** Phase B is blocked; nothing here is a native result. | Emulator custody |

## Why this phase stopped where it did

Before any mutation the campaign checked custody the way the governance rules
require: no writable guest is touched while another campaign owns the emulator.
Two `86Box.exe` processes were running from
`private-evidence/telecom-005-20261201/station-a` and `station-b`, listening on
`127.0.0.1:8783` and `127.0.0.1:8784`. The first launch attempt failed on port
binding rather than on hardware, which is itself the observation: the ports the
FR-07 campaign reserved (`8781`-`8782`) are now habitually occupied by another
campaign's stations, so a continuation must reserve a free port and re-check
custody immediately before launching.

The clone was therefore created and left unstarted. `machines/fr07b-express`
holds a private copy of the FR-07 stopped disk
(`9440921726a875b2eef9abc0409396e93d700f33c6df3cc6e53eb8b25f44260d`), which
already contains the two synthetic marker faces staged in `C:\EXPRESS\FONT` by
the previous campaign. Its use is the first step of the continuation below.

## 1. Documentary evidence

The manual container is `EPMan.zip`
(`b612fae43988e5be0223689beab240396510281bb0f477c13e24cea8a4831f4e`), whose
extracted `epman.pdf` is 7,585,927 bytes,
`801db45f517f20662e39e6bb65dea7f58eea8dc565c41aacabee224e93d035db`. The
container digest is the same one the [application library
page](../ecosystem/application-library-express-publisher.md) records, so this
is the manual for the installed application.

Three pages were rendered and read directly as images. They are page-image
evidence, not machine text; the archive's text layer mangles identifiers, and
one of these pages is the only place the procedure is written down.

**Page 97 (PDF page 113), "Text → Fonts".** As many as twelve typefaces
(Atech FastFonts) can be loaded at one time; Express Publisher works with the
DeskMate fonts Cobb, Marin and Dixon; additional Atech FastFonts are obtained
with the coupon in the manual and "can be installed using the INSTALL program",
with the appendix carrying the full supported list. This is the same page the
[archival campaign](archival-research-005-20261201.md) found, re-inspected
here rather than taken on trust.

**Page 139 (PDF page 155), "Trouble shooting → Install problems →
Installing Fonts".** This is the measured procedure the FR-07 report was
missing:

1. copy the Atech FastFont(s) into the font directory, default
   `C:\EXPRESS\FONT`;
2. run Install and click the **Install Atech FastFonts** checkbox;
3. the left list box lists all fonts available in that directory and the right
   list box lists the fonts already installed;
4. highlight each typeface and double-click it, then press **Install** — with
   "a limit of 12 typefaces that can be installed at one time".

Two things in that page matter for the format work. The availability list is
built from the *font directory*, not from a purchased list, so a face that is
present but unregistered is expected to be visible as available. And the
twelve-face limit is a limit on a single installation action, not on how many
faces a system may hold — a distinction the earlier report's summary did not
make.

**Page 140 (PDF page 156), "Remove Fonts".** The same dialog removes a face by
highlighting and double-clicking, and "Marin, Cobb, and Dixon cannot be
removed. The are required by DeskMate" (the typo is the manual's). This
independently corroborates the required-three check that `FONTINST.PDM`
implements, and it confirms that Font Install is a two-direction registry
editor rather than an installer-only utility.

The appendix list on printed pages 181–182 was read as machine text only, not
as a rendered page, and is used here only to confirm that the printed
"additional fonts" catalogue and the database's own names describe the same
set. Names such as `MiamiEngraved`, `CaslonicAntiqu`, `SandstoneSans`,
`AugustusInline`, `SandstoneSerif` and `International` appear in both, which is
what makes the name-fragment field in §4 legible as a name rather than as
flags.

## 2. Installation media

Three 720 KiB images exist in the private evidence of the earlier native
session. They were built from the distribution archives, not taken from a
vendor disk, so they are campaign-built media with their own identities:

| Image | Bytes | SHA-256 |
| --- | ---: | --- |
| `epdisk1.img` | 737,280 | `986dec1a7b9ee534…` |
| `epdisk2.img` | 737,280 | `537bfad21856e891…` |
| `epdisk3.img` | 737,280 | `4e0d5e8f1d8d4959…` |

Each is a FAT12 volume with 1,024-byte clusters and 713 clusters. Their
contents decide the continuation plan's accuracy:

| Disk | Files | Bytes |
| --- | --- | --- |
| 1 | `DISK.1`, `DISKMAP.350`, `INSTALL.BAT`, `INSTALL.PDM`, `EINSTALL.EXE`, `INSTALL.EPB`, `EPDM.EPB`, `FONT.EPB`, `PRDS.EPB`, `ART_DEMO.EPB`, `DOCS.EPB`, `TEXT.EPB` | `FONT.EPB` 201,427 |
| 2 | `DISK.2`, `INSTALL.BAT`, `ART150.EPB`, `ART300.EPB`, `EPDMHELP.EPB`, `XTRAFONT.EPB` | `XTRAFONT.EPB` 115,000 |
| 3 | `DISK.3`, `INSTALL.BAT`, `DMFONT.EPB`, `RUNTIME1.EPB`, `RUNTIME2.EPB` | `DMFONT.EPB` 23,472 |

The package naming is unambiguous about what each one carries:

- `FONT.EPB` names `COBB.FF1`, `DIXON.FF1`, `MARIN.FF1`, `FONTINST.PDM`,
  `MSTRFONT.DAT` and `SLVEFONT.DAT`. This is the base font bundle: three faces
  *and* both databases *and* the Font Install program.
- `XTRAFONT.EPB` names `DINGBAT2.FF1` and `SPRINGER.FF1` only. The purchased
  faces ship **without a database**.
- `DMFONT.EPB` names `DMFONT.RES` only — the runtime font module, which is
  what the Install program's `DMFONT.RES` upgrade prompt copies.

So the FR-07 continuation plan's "Disk 1 and Disk 3" is incomplete rather than
wrong: Disk 1 is genuinely required, but the media that supplies additional
Atech FastFonts is **Disk 2**, and Disk 3 supplies no face at all. A session
that mounted only Disks 1 and 3 would find no purchased face to install. The
Installation Program itself lives on Disk 1 (`INSTALL.PDM`, `EINSTALL.EXE`),
and the `FONT.EPB`/`XTRAFONT.EPB` package names are referenced by
`INSTALL.PDM`'s own strings together with the `Install Atech FastFont`
checkbox and the `%s\FONT` default path.

## 3. The installed tree and the installer modules

The sealed application-library baseline (`applib-002-express-20261128`) was
inventoried read-only. `C:\EXPRESS\FONT` holds five faces
(`COBB`, `DIXON`, `MARIN`, `DINGBAT2`, `SPRINGER`), the two databases, and
`FONTINST.PDM`. The application root holds `EINSTALL.EXE`, `INSTPDM.EXE`,
`EPDM.EXE`, `EPDM.PDM`, `INSTALL.PDM` and the bundled DeskMate runtime.

| File | Bytes | SHA-256 (short) | Character |
| --- | ---: | --- | --- |
| `FONT/FONTINST.PDM` | 19,623 | `7f65f06ae57db8a0` | MZ executable, Font Install |
| `INSTALL.PDM` | 39,983 | `cb27efc639468752` | MZ executable, Installation Program |
| `FONT/MSTRFONT.DAT` | 257,278 | `2a9bdec2a61cc310` | master face catalogue |
| `FONT/SLVEFONT.DAT` | 4,324 | `ad56f4d6287e1bf0` | installed face set |
| `DMFONT.RES` | 39,949 | `a69f2e8138b0e100` | runtime font module |

`FONTINST.PDM` is not a DeskMate resource module, which is why the earlier
campaign's attempts to reach it through the DeskMate loader were misdirected.
Its header is an ordinary 16-bit MZ image with 64 header paragraphs and 225
relocations, its code carries Microsoft C run-time strings ("MS Run-Time
Library - Copyright (c) 1988, Microsoft Corp", the `R6000`-series run-time error
banners), and it addresses DOS files directly. `INSTPDM.EXE` loads DeskMate
`.PDM` modules; `FONTINST.PDM` is a DOS program with a `.PDM` extension, which
is why `INSTPDM FONTINST` ignored its argument and loaded `INSTALL.PDM`
instead, and why a renamed copy of the *loader* did not become the installer.
Whether a renamed copy of `FONTINST.PDM` itself runs under DOS is untested and
is not assumed: the documented route through the Installation Program is the
one the matrix uses.

`FONTINST.PDM`'s strings state the whole interface and its file contract:

| String | Meaning measured from the binary |
| --- | --- |
| `Unable to read EPDM.INI`, `fontDir1 = "%s"`, `fontDir2 = "%s"` | reads the runtime ini for one or two font directories |
| `mstrfont.dat`, `slvefont.dat` via `%s\%s` | opens both databases from the configured directory |
| `%s\COBB.FF1`, `%s\DIXON.FF1`, `%s\MARIN.FF1`, "Required system font information has been deleted. You must re-install Express Publisher." | refuses to run when the three DeskMate faces are absent |
| `%s\*.FF1` | enumerates faces in the font directory |
| `%03d: ID = %04d, Name = "%s", Filename = "%s"`, `Installed font: ID = %d`, `Unsupported font: ID = %d`, "Unsupported fonts were found and ignored." | classifies each enumerated file by an ID, a name and a filename |
| `sorted_font_ids[%d] = %d`, `Available font: "%s", font_index = %d` | builds a sorted installed-ID list and an available-font index |
| "Copy the font(s) that you want to install from your floppy drive to your font directory. Double-click on the typeface … Press the install button …" | the dialog's own instructions, matching manual page 139 |
| `Available Fonts`, `Installed Fonts`, `Selection adds:`, `Selection removes:`, `INSTALL`, `CANCEL`, `Font Install` | the dialog controls named on pages 139 and 140 |
| `Insufficient disk space … %ld bytes are required.`, `copy_font returned %u, %s`, `"%s" copied to "%s".`, `"%s" backed-up to "%s".`, `Deleting "%s".` | the file operations: space check, copy with backup, delete on remove |
| `Unable to read master font information file.`, `Unable to install "%s" font.`, `Installing: ID = %d`, `Unable to create font datafile.`, `Unable to write to font information file.` | the write path, with the master file read and a data file created and written |

`EPDM.INI` is a fixed-size record of NUL-padded path fields; the observed
values are an empty first field followed by `C:\EXPRESS\FONT`, `C:\EXPRESS\`,
`C:\EXPRESS\DOCS`, `C:\EXPRESS\ART` and `C:\EXPRESS\TEXT`, so the font
directory is the first populated path field and matches the manual's default.

## 4. The two databases

Both files decompose exactly into fixed 1,081-byte records with no remainder:
`MSTRFONT.DAT` is 238 records and `SLVEFONT.DAT` is 4. The four `SLVEFONT`
records are byte-identical to their `MSTRFONT` counterparts, so the slave is a
projection of the master rather than an independently derived file.

A record's measured fields:

| Offset | Size | Content | Evidence |
| --- | ---: | --- | --- |
| +0 | 2 | face ID, little-endian | Cobb 1, Dixon 2, Marin 14, Springer 144, Dingbat2 185; catalogue IDs span 1–2,819 and are not a dense sequence |
| +2 | 12 | display name, NUL padded | "Cobb", "Dixon", "Marin", "Springer", "Dingbat2" |
| +14 | 16 | name continuation, NUL padded | zero in 232 of 238 records; six carry a short fragment that completes a truncated name, e.g. `MiamiEngrave`+`d`, `AugustusInli`+`ne`, `Internationa`+`l` |
| +30 | 12 | DOS filename, NUL padded | `COBB.FF1`, `DINGBAT2.FF1`, … |
| +42 | 278 | shared region | identical in 176 of 238 catalogue records and in all four installed records |
| +320 | 761 | per-face region | distinct in all 238 catalogue records |

Two corrections follow from that measurement.

**The +42 region is not a per-character advance table.** The earlier report
described "a table beginning near +0x2c" with "224 entries, one per character
slot". At +0x2a (42) the region is 278 bytes, and 176 of 238 catalogue faces
share it byte for byte. Faces with file sizes from 42,049 to 105,653 bytes
cannot share a per-character advance table, so this region is a class table
that the catalogue assigns, not face metrics. Its unit and purpose are
unestablished.

**The per-face region's structure is also unestablished.** It is 761 bytes,
unique for every catalogue record, and it does not decode as a monotone or
224-entry word table in either byte order. No field interpretation is claimed
for it; that is what the continuation's controlled comparison is for.

The consequence for the format question is narrower than the earlier report
implied but firmer: a face cannot be listed by the application without a
database record, because the Typeface list is built from the installed set, and
the installed set is `SLVEFONT.DAT`. Whether that record is *read* to obtain
per-character advances, or only to obtain the face identity and let the FF1
supply the advances, is unresolved. The measured fact that `SLVEFONT` records
are byte-identical copies of `MSTRFONT` records, and that `XTRAFONT.EPB` ships
no database, is consistent with the master catalogue being the only origin of
the record; it is still an inference about the installer's code, not an
observed write.

### A natural unregistered control face

`DINGBAT2.FF1` is present in `C:\EXPRESS\FONT` at 105,653 bytes
(`0f32bc19d21d8245`), has a master catalogue record at index 207 with ID 185,
and is **absent from `SLVEFONT.DAT`**. `SPRINGER.FF1` is present, catalogued at
index 45, and registered. So the preserved installation already contains one
vendor face in exactly the "available but not installed" state the manual
describes, and one in the installed state.

That converts the experiment design. A registration trial does not need to
begin with the synthetic face at all: installing `DINGBAT2` exercises the
documented procedure on a face whose expected record is in the master
catalogue, in a disposable clone, with no synthetic bytes and no invented
database entry. Only after that control succeeds does a synthetic face test
whether a face **without** a catalogue record can be registered.

## 5. The likely registration sequence

Two independent lines of evidence give the same order.

`FONTINST.PDM`'s string references, located by an independent Capstone decode
of the whole program (immediate operands equal to the data-segment offsets of
the strings; 24 hits over 21 strings), appear in the code in this order:

| File offset | Instruction | String |
| --- | --- | --- |
| `0x444` | `mov ax, 0x50` | `EPDM.INI` |
| `0x46f` | `mov ax, 0x72` | `mstrfont.dat` |
| `0x487` | `mov ax, 0x85` | `slvefont.dat` |
| `0x523` | `mov ax, 0xdb` | `fontDir1 = "%s"` |
| `0x598` | `mov ax, 0x111` | `%s\COBB.FF1` |
| `0x75f` | `mov ax, 0x56f` | `%s\*.FF1` |
| `0x793` | `mov ax, 0x578` | `Unsupported fonts were found` |
| `0x81e` | `mov ax, 0x5a5` | `Installed font: ID = %d` |
| `0x849` | `mov ax, 0x5ca` | `Unsupported font: ID = %d` |
| `0xa98` | `mov ax, 0x631` | `%s\*.FF1` (second enumeration) |
| `0xb1f` | `mov ax, 0x63a` | `sorted_font_ids[%d] = %d` |
| `0xb81` | `mov ax, 0x654` | `Insufficient disk space …` |
| `0xbd7` | `mov ax, 0x6cf` | `Unable to create font datafile` |
| `0xc3f` | `mov ax, 0x6ef` | `copy_font returned` |
| `0xc69` | `mov ax, 0x70a` | `Unable to install "%s" font.` |
| `0xcee` | `mov ax, 0x727` | `Unable to read master font` |
| `0xd2a` | `mov ax, 0x754` | `Installing: ID = %d` |
| `0xd5a` | `mov ax, 0x775` | `Unable to write to font information file` |
| `0xeda` | `mov ax, 0x7b1` | `Available font: "%s", font_index = %d` |
| `0xfb3` | `mov ax, 0x7fb` | `Deleting "%s".` |

Reading order, not execution order, separates the two phases: configuration and
database open, then the required-three check, then an enumeration and
classification pass with per-face accept/reject reporting, then a second
enumeration that feeds the dialog, then the install path's space check, file
creation, copy, and database write.

The documentary line agrees. Manual page 139 says the left list is the fonts
*in the directory* and the right list the installed ones, and that pressing
Install performs the change; page 140 says removal works the same way in the
opposite direction.

So the likely sequence is:

1. read `EPDM.INI`, take the font directory;
2. open `MSTRFONT.DAT` and `SLVEFONT.DAT`;
3. refuse to run unless `COBB.FF1`, `DIXON.FF1` and `MARIN.FF1` are present;
4. enumerate `*.FF1` in the font directory and classify each one, reporting it
   as installed or unsupported;
5. on Install, check free space, create the font data file, copy the face
   (backing up an existing file), and write the face's registry record;
6. on Remove, delete the face and its record, refusing for the three required
   faces.

**The relationship among the FF1 resource, the typeface descriptors and the
metrics record is the open question, and it has exactly two shapes.** Either
the installer reads the face's identity out of the FF1 variant descriptor and
uses the master catalogue only to decide whether the face is supported, or it
matches the DOS filename against the catalogue and takes ID, name and the
record itself from there. Both are consistent with the strings, because the
unsupported-face message prints an ID that could come from either. The
discriminator is a single cheap experiment on vendor bytes (§6, cell F41).

## 6. Experiment matrix

Cells F40–F48 continue FR-07's F31–F33 rather than replacing them. Every cell
runs in the private clone `fr07b-express`, on a port that is free at the time,
with the three media images mounted read-only from the private evidence
directory. No commercial face is overwritten, no file outside the clone is
written, and the sealed baseline is never launched.

| ID | Operation | Changed variable | Expected observation | Stop condition |
| --- | --- | --- | --- | --- |
| F40 | Boot the clone to DOS, `DIR C:\EXPRESS\FONT` | none (control) | five faces, two databases, `FONTINST.PDM` present; `SLVEFONT` hash equals `ad56f4d6…` | any hash differs from the recorded baseline |
| F41 | Mount Disk 1, run `INSTALL.BAT`, untick "Install Express Publisher", tick "Install Atech FastFont", confirm | installer path | the Font Install dialog appears with the left list populated from the font directory | the installer demands a full reinstall, or offers to place the runtime in `C:\DESKMATE` |
| F42 | Read the two list boxes without changing anything | classification key | left list shows `DINGBAT2` as available and the installed four on the right; note whether `FR07 Marker` (`FR07BASE.FF1`) appears at all | any prompt to overwrite `COBB`, `DIXON` or `MARIN` |
| F43 | Install `DINGBAT2` (vendor face, present but unregistered) | one vendor face | `SLVEFONT.DAT` grows by exactly 1,081 bytes; the new record is byte-identical to the master record at catalogue index 207 | the write fails, or a face file other than `DINGBAT2.FF1` changes |
| F44 | Identify the classification key: copy `DINGBAT2.FF1` to a second name in the same directory, restart Font Install | filename versus embedded identity | if the copy is reported unsupported, the key is the filename; if both copies are installable, the key is the embedded ID/name | the copy is mistaken for the original and deletes it |
| F45 | Attempt `FR07 Marker` (`FR07BASE.FF1`, ID 40, profile `bd7a000101`) | synthetic face without a catalogue record | either available-and-installable, or reported unsupported; record the exact wording | a "required system font" failure |
| F46 | If F45 registers: Choose Font | Typeface list | the list contains the marker family; twelve-face ceiling not reached | a list shorter than expected for another reason |
| F47 | If F45 registers: place marker text, save, cold restart, reopen | persistence | glyph bars decode the character codes; document reopens | corruption of the application tree |
| F48 | Repeat F45–F47 for `FR07EXT.FF1` (ID 41, profile `bd7a010101`) | second outline profile | as F45, separately reported | as F45 |

Controls and expectations that keep the claims honest:

- F40 is a hash control, not a formality: it fixes the before-state of
  `SLVEFONT.DAT`, `MSTRFONT.DAT`, `DMFONT.RES` and each face so that any later
  change is attributable.
- F43 is the positive control for the whole mechanism, using vendor bytes and a
  catalogue record that already exists. It answers "does the documented
  procedure work here" before any synthetic face is involved.
- F44 is the discriminator described in §5 and needs only a duplicate of a
  vendor face; it does not create a database record.
- F45 is the negative-branch test. If the marker face is refused, the refusal
  is the result, and manufacturing a `MSTRFONT`/`SLVEFONT` entry to get past it
  is explicitly out of scope: that would test a hand-built database, not the
  application's registration.
- A before/after `SLVEFONT` comparison answers which field interpretations the
  observations support. If F43's new record is a byte copy of the master
  record, the record is confirmed as catalogue data; if the installer writes
  different bytes, the per-face region is at least partly derived at install
  time, and the two-region reading in §4 becomes testable against the FF1
  file's own advance words.

## 7. Continuation procedure

The next session needs exclusive emulator custody and nothing else this
campaign did not already prepare.

1. Re-check custody: no `86Box.exe` process, no listener on the intended port,
   no `automation.token` in another campaign's machine directory. Choose a
   port outside `8781`-`8784`.
2. `C:\DeskMateLab\machines\fr07b-express` already holds the clone with both
   marker faces staged in `C:\EXPRESS\FONT`. Copy the machine directory to a
   fresh clone for each attempt so a failed trial leaves a clean start.
3. Launch with `tools/86box_launch.py --machine <clone> --port <free> --mode
   visible`, then drive it only through the authenticated socket.
4. Mount `epdisk1.img` in drive A: and run `INSTALL.BAT` from it. Untick
   "Install Express Publisher" and tick "Install Atech FastFont". If Disk 2 is
   requested, mount `epdisk2.img`; Disk 3 is only needed for the runtime
   `DMFONT.RES` upgrade, which this campaign does not need.
5. Run F42 through F48 in order. Record each dialog as a framebuffer capture,
   and hash `SLVEFONT.DAT`, `MSTRFONT.DAT` and every face file after each cell
   from the stopped image, not from the running guest.
6. Quit through the socket, record emulated milliseconds and frames, hash the
   stopped disk, and release the port and the machine directory.

If the Font Install dialog cannot be reached, the checkpoint to record is the
exact installer screen and the exact wording it reports, not an inference that
registration is impossible.

## 8. Publication boundaries

- No commercial font bytes, no application executable, no installation media
  and no manual page is published here. Commercial resources appear only as
  sizes and SHA-256 identities, which is the convention the application library
  page already uses.
- No database record, record content or face-name list beyond the names already
  printed in the manual's public appendix is reproduced.
- The private evidence for this campaign — extracted files, database dumps,
  Ghidra project, rendered manual pages, supplementary scripts — stays in
  `private-evidence/fr07b-font-registration-20261201` and is not committed.
- Visual exemplars are **not applicable** to this phase: the only images
  produced are third-party manual pages, which this project does not
  redistribute.

## 9. Verification

| Check | Result |
| --- | --- |
| Manual container digest against the application library page | identical (`b612fae4…`) |
| Manual pages read as images | 97, 139 and 140 |
| Media images parsed as FAT12 | 3 of 3, no remainder |
| Database record decomposition | exact, 238 and 4 records, zero remainder |
| Record identity comparison | 4 of 4 `SLVEFONT` records byte-identical to `MSTRFONT` |
| Installed face hashes against the FF1 cross-application report | identical |
| Ghidra import of `FONTINST.PDM` | imported and analysed: 130 functions, 6,000 instructions, 6 blocks |
| String-reference scan | Capstone 5.0.7, 24 hits over 21 strings, reproducible from the stored bytes |
| Emulator | none launched; no guest mutated; custody recorded as held by Telecommunications 005 |

What was **not** done: no native session, no registration, no rendering, no
document save or reopen, no cold start, no before/after database comparison. The
Ghidra import analysed only the loader's declared image, so the string table
past that point has no cross-references in the project; the reference list above
comes from the independent decoder sweep instead, and the import receipt is kept
private as evidence rather than published as an analysis.
