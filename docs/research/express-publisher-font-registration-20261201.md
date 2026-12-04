# Express Publisher FastFont registration and metrics database qualification (FR-07B)

Campaign `freebuff/express-publisher-font-registration-analysis`, 2026-12-01,
based on integrated revision `22316785f39c67aa73363ac4ab5206d8e18b14fa`.
This record executes the continuation of
[FR-07](format-readiness/campaigns/07-ff1-cross-application.md) left open by
the [FF1 cross-application report](ff1-cross-application-20261129.md): Express
Publisher accepted nothing that was merely copied into `C:\EXPRESS\FONT`, and
its Font Install path had never been reached.

The campaign ran **both phases**. Phase A read the manual pages, inventoried
the distribution media and decomposed the two databases. Phase B began once
Telecommunications 005 had released emulator custody, and drove the
application's own installation program to the font installer in a private,
disposable clone.

The native result is negative but bounded, and it changes the FR-07 conclusion
in one direction only. The documented installer **refused both synthetic marker
faces in every trial recorded here**: with both FF1 files sitting in the font
directory beside the shipped faces it reported *Unsupported fonts were found and
ignored*, and the Select Fonts dialog offered only the five vendor faces that
the master catalogue already describes. A controlled positive run on the
shipped, catalogued `DINGBAT2` face then registered, and the record it wrote is
**the 1,081-byte master catalogue record, copied byte for byte** — a record
copy, not an FF1 conversion. That is what one observed registration does. It
does not make catalogue membership the *sole* acceptance condition: two
project-built faces were refused and one catalogue-carrying vendor face was
accepted, which is consistent with the catalogue being necessary and leaves any
further condition untested. No marker face was ever registered, so
application-level typeface visibility, rendering, document persistence and
metrics consumption were never observed for one; they are recorded as not
performed, not as failures.

## Summary

| Question | Answer | Basis |
| --- | --- | --- |
| What is the documented installation procedure? | Copy the FF1 into the font directory, run the Installation Program, tick **Install Atech FastFonts**, highlight and double-click each face, then press **Install**. Twelve typefaces at a time. | Manual pages 97, 139 and 140, inspected as page images; executed natively as F41 |
| Did the documented procedure run end to end? | **Yes.** `INSTALL.BAT` from Disk 1 installed the runtime (Disk 3 was requested for `DMFONT.RES`), the DeskMate-style Installation Program then offered its five options and its Font Install step ran. | F41, emulated session 1 |
| Can a face without a catalogue record be registered? | **Not observed.** `FR07BASE.FF1` and `FR07EXT.FF1` sat in the font directory, readable and correctly sized, and were reported *Unsupported fonts were found and ignored*; neither ever appeared in Available Fonts. Two refusals bound this procedure for these faces; they do not show that a catalogue record is the only thing that would have admitted them. | F42 and F45, captured dialogs |
| What does registration write? | **Observed once: the master catalogue record, byte for byte.** Installing `DINGBAT2` grew `SLVEFONT.DAT` from 4,324 to 5,405 bytes; the new record equals `MSTRFONT.DAT` record 207 (ID 185) at every one of the 1,081 offsets, and it was inserted in name order, not appended. One registration is one observation, not a general rule. | F43, stopped-image hashes and record comparison |
| What decides "supported"? | **Not resolved to a single condition.** Both project-built faces were refused in every trial; the one accepted face was a shipped face the master catalogue already describes, and its acceptance copied that record. Catalogue membership fits every observation and is not shown to be the only condition. | F42–F45 |
| Do the distribution media contain what FR-07's continuation plan named? | **Partly.** The plan named "Disk 1 and Disk 3". Disk 1 carries `INSTALL.PDM` and `FONT.EPB`; Disk 3 carries only the runtime font module `DMFONT.EPB`; the purchased faces are on **Disk 2** as `XTRAFONT.EPB`. All three images are present and verified. | FAT12 inventory of the three built images, hashes below |
| What is in the font databases? | `MSTRFONT.DAT` is 238 fixed 1,081-byte records; `SLVEFONT.DAT` is four records of the same size. Every `SLVEFONT` record is **byte-identical** to its `MSTRFONT` counterpart. | Whole-file and record-level comparison |
| Where does a registration record come from? | The purchased-face package `XTRAFONT.EPB` ships **no database**, and `FONT.EPB` ships both databases. The only available source of a record for a purchased face is therefore the master catalogue, which is consistent with the measured byte-identity and inconsistent with the slave being computed from the FF1 file. | Package inventory plus record comparison; still a static inference |
| Is the slave a per-character metrics cache? | **Not established, and the earlier 224-entry reading is not supported.** The record's shared region is identical across 176 of 238 catalogue faces, so it is not per-face advance data. What the region holds, and whether advances come from the record or the FF1, is unestablished. | Record-level measurement corrected below |
| Was registration measured natively? | **Yes, once, for a shipped vendor face.** The documented procedure ran end to end and `DINGBAT2`'s registration is a stopped-image file change. No project-built face was registered. | F41 and F43 |
| Was installer-level listing measured? | **Yes.** The Font Install dialog's Available list offered the five vendor faces out of the seven FF1 files present, and its Installed list was exactly the `SLVEFONT.DAT` set. | F42 and F43, captured dialogs |
| Was application-level typeface visibility measured? | **No.** Express Publisher's own Choose Font / Typeface list was never reached; the installer's dialog is a different surface, and its listing is not evidence about the application's. | F46, §8 |
| Were rendering, document persistence or metrics consumption measured? | **No.** All three needed a registered marker face, which does not exist, and metrics consumption additionally needed its own controlled comparison. | F46 and F47 not performed |

## Custody and sessions

Before any mutation the campaign checked custody the way the governance rules
require: no writable guest is touched while another campaign owns the emulator.
At Phase A two `86Box.exe` processes were running from
`private-evidence/telecom-005-20261201/station-a` and `station-b`, listening on
`127.0.0.1:8783` and `127.0.0.1:8784`, and the first launch attempt failed on
port binding rather than on hardware. Phase A therefore produced an explicit
checkpoint and published nothing native.

Custody was verified free immediately before Phase B: no `86Box.exe` process
remained and no listener held `8783`-`8785`. Phase B then ran in two emulated
sessions on port `8785`, both against `machines/fr07b-express`, a private copy
of the FR-07 stopped disk
(`9440921726a875b2eef9abc0409396e93d700f33c6df3cc6e53eb8b25f44260d`) that
already carried the two synthetic marker faces staged in `C:\EXPRESS\FONT` by
the previous campaign.

| Session | Emulated ms | Frames | Work | Stopped-image evidence |
| --- | --- | --- | --- | --- |
| 1 | 785,066 | 53,865 | F40-F43: boot, runtime install from Disks 1 and 3, Installation Program, `DINGBAT2` registration | `SLVEFONT.DAT` 5,405 bytes `cc2bd238…`; `MSTRFONT.DAT` unchanged `2a9bdec2…` |
| 2 | 233,120 | 15,003 | F44 and the F45 probe: duplicate-filename test, one-byte header probe, second and third installer runs | `SLVEFONT.DAT` still 5,405 bytes; every face file unchanged except the probed byte |

Both sessions were driven only through the authenticated loopback socket, with
the machine held and advanced in 1,000 ms quanta. The guest has **no mouse
driver**: `CONFIG.SYS` contains only `FILES=`, and neither `C:\DOS` nor
`C:\DESKMATE` holds a `MOUSE` file, so no `INT 33h` handler exists and pointer
motion produces no framebuffer change. Every dialog in this campaign was
therefore driven from the keyboard, which is recorded here because it shaped
the observations: the font installer's two list boxes respond to the extended
(`E0`-prefixed) arrow codes and the checkboxes respond to `Tab` plus `Space`,
but focus is not drawn, so each toggle was confirmed by comparing the checkbox
glyphs in the framebuffer before and after the key.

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
inventoried read-only. At that point `C:\EXPRESS\FONT` held five **vendor**
faces (`COBB`, `DIXON`, `MARIN`, `DINGBAT2`, `SPRINGER`), the two databases and
`FONTINST.PDM`. The application root holds `EINSTALL.EXE`, `INSTPDM.EXE`,
`EPDM.EXE`, `EPDM.PDM`, `INSTALL.PDM` and the bundled DeskMate runtime.

The Phase B clone is a copy of that stopped disk with the two **project-built**
marker faces already staged beside them by the previous campaign, so the F40
baseline and every later listing show **seven** FF1 files, not five. Both
counts are correct descriptions of different objects, and the campaign keeps
them apart:

| Thing counted | Count | Basis |
| --- | ---: | --- |
| Vendor FF1 files in the sealed font directory | 5 | baseline inventory, F40 |
| Project-built FF1 files staged by the previous campaign | 2 | `FR07BASE.FF1` (marker, ID 40) and `FR07EXT.FF1` (extended, ID 41) |
| FF1 files present during Phase B | 7 | F40 `DIR`, unchanged by the F41 runtime install |
| Master catalogue entries (`MSTRFONT.DAT` records) | 238 | exact record decomposition |
| Catalogue entries accounting for a present vendor file | 5 | all five installed records match their masters after F43 |
| Faces offered in the installer's **Available** list | 5 | F42, after both refusals |
| Registered records in `SLVEFONT.DAT` | 4 before, 5 after | F42 and F43 |

The Available figure is the load-bearing one: seven readable FF1 files were
present and five were offered, so the list is not the plain directory scan that
the manual's wording suggests on its own. It is the subset the master catalogue
accounts for — here the five vendor faces — while the two project-built files
were reported unsupported before the dialog opened.

The modules and databases themselves measure as follows:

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

**The +42 region is not per-face data.** The earlier report described "a table
beginning near +0x2c" with "224 entries, one per character slot". At +0x2a (42)
the region is 278 bytes, and 176 of 238 catalogue faces share it byte for byte,
so it cannot be a distinct advance table for each of those faces. That much is
measured. What it is remains unestablished. Identical bytes across faces whose
FF1 files range from 42,049 to 105,653 bytes are equally consistent with a
shared class or family table, with metrics common to a set of faces, and with
data that is not metrics at all; a differing FF1 file size does not decide
between those readings, because nothing measured here establishes that the
record and the FF1 file hold the same or comparable quantities. No table
interpretation — class, family or advance — is claimed.

**The per-face region's structure is also unestablished.** It is 761 bytes,
unique for every catalogue record, and it does not decode as a monotone or
224-entry word table in either byte order. No field interpretation is claimed
for it; that is what the continuation's controlled comparison is for.

The consequence for the format question is narrower than the earlier report
implied. What was measured is the **installer's** view: its Available list
offered the catalogue-accounted faces and its Installed list was exactly the
`SLVEFONT.DAT` record set. Whether the **application's** Typeface list is built
from the same set, and whether the record is *read* to obtain per-character
advances or only to obtain face identity and let the FF1 supply them, are both
unresolved; §6 records the first as not performed and the second as not
measured. The measured fact that `SLVEFONT` records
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

The static reading left one question open: whether the installer reads a face's
identity out of the FF1 descriptor and consults the catalogue, or matches the
DOS filename against the catalogue and takes ID, name and record from there.
Both are consistent with the strings, because the unsupported-face message prints
an ID that could come from either. §6 narrows this rather than settling it: the
one registration observed wrote a **verbatim copy of a master catalogue record**
into the slave file, and both project-built faces were refused. One accepted
vendor face and two refusals do not identify which of the two matchings the
classifier performs, nor show that a catalogue record is the only condition.

## 6. Native qualification results

### F41 — the documented procedure runs, but `INSTALL.BAT` is only half of it

Disk 1 was mounted in drive A: and `A:\EINSTALL` was run, which is what
`INSTALL.BAT` calls first. The program is the runtime installer described in
§2: it accepted the default program directory `C:\EXPRESS\`, confirmed "OK to
proceed with installation for Runtime Install?", extracted `INSTALL.PDM`,
`DMPD1.RES`, `COBB.FF1` and `MARIN.FF1`, then asked for **Disk 3**, which it
used to place `DMFONT.RES`. It finished with "Transferring to Runtime
Install..." and returned to the DOS prompt.

`DIR C:\EXPRESS\FONT` after that run is identical to the F40 baseline: twelve
entries, same sizes, same timestamps, and both synthetic faces still in place.
The runtime installer had therefore changed nothing in the font directory, and
no font was registered by it.

The DeskMate-style Installation Program is reached by running `INSTPDM`, which
`INSTALL.BAT` only chains on an error return. It opens in graphics mode, first
shows an information dialog, and then the **Express Publisher Installation**
dialog with five directory fields (`C:\EXPRESS\`, `\DOCS`, `\TEXT`, `\FONT`,
`\ART`) and five options. Pressing OK with nothing ticked answers **Nothing to
install!**; ticking only **Install Atech FastFont** leads to
**Install Fonts?** (YES/NO/CANCEL), then the manual's own instruction page
("Copy the font(s) … Double-click on the typeface … Press the install button"),
then Select Fonts.

That sequence is the documented procedure running end to end. It also corrects
the continuation plan in §8 of the Phase A checkpoint, which supposed that
`INSTALL.BAT` alone would present the font options.

![Installation Program with only Install Atech FastFont ticked](../../website/src/assets/reference/express-publisher-font-registration-001/ui.express-publisher-fastfont.installer-options.png)

### F42 — Available is the directory, Installed is the database

With the font directory in its F40 state, Select Fonts lists:

| List | Contents | Count |
| --- | --- | --- |
| Available Fonts | Cobb, Dingbat2, Dixon, Marin, Springer | 5 |
| Installed Fonts | Cobb, Dixon, Marin, Springer | 4 |

The two counts are the measurement: **seven FF1 files are present in
`C:\EXPRESS\FONT` — five vendor faces and the two project-built marker faces —
five of them are offered, and `SLVEFONT.DAT` holds exactly four records**. The
Available list is therefore not a directory scan: it is the vendor faces the
master catalogue accounts for, and both staged faces are absent from it.
Installed agrees face for face with the database. The font installer had
already reported the staged faces before the dialog opened:

![Unsupported fonts were found and ignored](../../website/src/assets/reference/express-publisher-font-registration-001/ui.express-publisher-fastfont.unsupported-notice.png)

That notice is the F45 result arriving early, and it is the first native
evidence that the installer does not accept every `.FF1` file in its directory:
`FR07BASE.FF1` and `FR07EXT.FF1` are present, readable, correct in size, and
still rejected. It is a classification report, not an explanation; the campaign's
later cells test which condition could account for it and none of them settles
it.

### F43 — positive control: the shipped Dingbat2 registers cleanly

`DINGBAT2` was added to the selection (Enter on the list item moves it into the
Installed list, INSTALL commits) and the run completed. From the stopped image:

| File | Before | After |
| --- | --- | --- |
| `SLVEFONT.DAT` | 4,324 bytes `ad56f4d6287e1bf0` | 5,405 bytes `cc2bd238767b5378` |
| `MSTRFONT.DAT` | 257,278 bytes `2a9bdec2a61cc310` | unchanged |
| `COBB`, `DIXON`, `MARIN`, `DINGBAT2`, `SPRINGER`, `FR07BASE`, `FR07EXT` | baselines | all unchanged |

The growth is exactly one 1,081-byte record. The record appears at **position
2, between Cobb and Dixon**, not at the end, and all five records are
byte-identical to their master counterparts:

| Slave position | Typeface | ID | Master record | Identical |
| --- | --- | --- | --- | --- |
| 0 | Cobb | 1 | 0 | yes |
| 1 | Dingbat2 | 185 | 207 | yes |
| 2 | Dixon | 2 | 2 | yes |
| 3 | Marin | 14 | 3 | yes |
| 4 | Springer | 144 | 45 | yes |

Two things follow from the measurement, both bounded by it. First, the record the
installer **wrote** was not computed from the FF1 file: it is the descriptor the
master already held, copied verbatim, so the "per-character metrics cache"
reading is not supported for this path. The run does not show what else the
installer checked before copying — content, header, or the presence of the
face's file — so it does not identify the acceptance condition. Second, the
slave is kept **sorted by typeface name**, not by ID and not in master order,
which any independent reader of the file must reproduce.

### F44 — the duplicate-filename test

`DINGBAT2.FF1` was copied to `MYFACE.FF1` inside the same directory and the
installer was run again. Available Fonts still listed five faces: **the copy was
not listed**, while Dingbat2 was already listed once from its own record.

The observation is preserved as measured, and it does **not** resolve the
filename-versus-identity question §5 left open. The copy carries Dingbat2's
embedded identity *and* Dingbat2 had already been registered by F43 in the same
image, so at least three readings fit the same pixels: the classifier keys on
embedded identity and suppressed a duplicate, it keys on filename but suppresses
a face whose identity is already installed, or it requires the two to agree with
a catalogue entry. What F44 shows is only that placing a `.FF1` file with valid
content under a new filename does not by itself add a list entry. §8 writes up
the cheaper continuation and why even that remains a single-factor probe rather
than a decision between the readings.

### F45 — the marker face is refused, and one header byte was not enough

The synthetic `FR07 Marker` face (`FR07BASE.FF1`, ID 40, profile `bd7a000101`)
never became available, at any point in either session. Its header differs from
the shipped faces at `+0x0A` (`0001` where Cobb, Dixon, Marin and Dingbat2 all
carry `000A`) and at the two offset words that follow, so a single-byte probe was
run inside the guest with `DEBUG`: offset `0x0A` was changed from `0x01` to
`0x0A`, the file was rewritten by DOS, and the installer was run again.

| Probe | Change | Result |
| --- | --- | --- |
| none | baseline `FR07BASE.FF1`, 61,722 bytes `5887201122b2e9f0` | unsupported, absent from Available |
| `DEBUG` edit | offset `0x0A` `0x01` → `0x0A`, file `7f81dbb81b00cf67`, one byte different | unsupported, absent from Available |

What this establishes is narrow: **this one-byte change was insufficient** to
obtain acceptance, and no header cosmetic tried here moved the face into
Available. It does not establish that the `+0x0A` field plays no part in
acceptance. A single byte changed in isolation, on a face that still had no
catalogue record, cannot separate "irrelevant" from "necessary but not
sufficient", and the probe varied the header only.

The measured position after F42–F45 is cumulative rather than decisive: two
project-built faces were refused in every trial, the one accepted face was a
catalogued vendor face whose record was copied verbatim, and no trial varied
only the presence of a catalogue record. `FR07 Marker` carries ID 40 and no
master record carries that ID, which is consistent with the refusals and is not
proof that the missing record was the only reason.

Manufacturing a master record to test that reading was explicitly out of scope.
It would have tested a hand-built database, not the application's registration,
and the campaign therefore stops at the refusals rather than editing a catalogue
it does not own.

### What this leaves unperformed

- **F46, F47 (application Typeface list, marker text, save, cold reopen)**:
  cannot run, because no synthetic face was registered. They are recorded as not
  performed. Claiming a marker glyph from the structural acceptance of the FF1
  would be exactly the error this campaign was asked to avoid.
- **F48 (the extended profile `FR07EXT.FF1`)**: **classification only, not an
  attempted registration.** `FR07EXT.FF1` sat in the font directory throughout
  both sessions and the installer's directory pass reported it unsupported, the
  same way it reported `FR07BASE.FF1`. No run selected the extended profile for
  installation, so there is no independent F48 trial and no profile-specific
  result: the matrix row says "classification only" rather than "done".
- **The application's own Typeface list** was not reached in this session. The
  menus of Express Publisher 1.00 are pointer-driven, the guest has no mouse
  driver (§ Custody and sessions), and running `FONTINST.PDM` under another name
  boots Express Publisher itself rather than the font dialog — an incidental
  observation worth recording, since it identifies the module as part of the
  application's own runtime family. The Choose Font evidence for the
  pre-registration state therefore remains the FR-07 capture published earlier,
  which listed the four registered faces. Loading and verifying a mouse driver
  is the prerequisite for retrying this, not an optional convenience (§8).

### The six states kept apart

The campaign was told not to claim registration, rendering or interoperability
from structural acceptance. The same discipline applies upwards, so the states
are listed separately with what is actually known about each:

| State | Measured here? | What would show it |
| --- | --- | --- |
| Registration — a face's record entering `SLVEFONT.DAT` | **Yes, once**, for the vendor face `DINGBAT2` (F43) | stopped-image record comparison |
| Installer-level listing — the face in the Font Install dialog's Available or Installed list | **Yes** (F42, F43) | captured dialog |
| Application-level typeface visibility — the face in Express Publisher's own Choose Font / Typeface list | **No** | a capture of that list, which needs pointer input (§8) |
| Rendering — a glyph drawn on a page from that face | **No** | text placed with the face and captured |
| Document persistence — the face reference surviving save and cold reopen | **No** | a saved `.EPD` and a reopened page |
| Metrics consumption — the application taking advances from the record or from the FF1 | **No** | a controlled advance comparison, not attempted here |

None of the first two states implies any of the last four. In particular a
registered face is not evidence of a rendering path: a structurally valid FF1
has already been shown, elsewhere in this research, to be no guarantee that an
application can draw with it.

## 7. Experiment matrix

Cells F40–F48 continue FR-07's F31–F33 rather than replacing them. Every cell
runs in the private clone `fr07b-express`, on a port that is free at the time,
with the three media images mounted read-only from the private evidence
directory. No commercial face is overwritten, no file outside the clone is
written, and the sealed baseline is never launched.

| ID | Operation | Outcome |
| --- | --- | --- |
| F40 | Boot the clone, `DIR C:\EXPRESS\FONT` | **done**: seven FF1 files (five vendor, two project-built), two databases, `FONTINST.PDM`; `SLVEFONT` `ad56f4d6…` as recorded |
| F41 | Run the documented install, tick **Install Atech FastFont** | **done**: runtime installed from Disks 1 and 3, `INSTPDM` reached the font options, Font Install ran |
| F42 | Read both list boxes unchanged | **done**: Available 5 of the 7 FF1 files present, Installed 4 (the `SLVEFONT` records), both project-built faces absent, "Unsupported fonts" reported |
| F43 | Install the shipped `DINGBAT2` | **done**: `SLVEFONT` +1,081 bytes, record byte-identical to master 207, inserted at slave position 1, nothing else changed |
| F44 | Duplicate `DINGBAT2.FF1` under a second filename | **done, confounded**: the copy is not listed, but it repeats an installed identity under a second name, so the cell does not separate filename from identity matching |
| F45 | Attempt `FR07 Marker` (`FR07BASE.FF1`, ID 40) | **done, refused**: unsupported both before and after a one-byte `+0x0A` header probe; the probe shows that change was insufficient, not that the field is irrelevant |
| F46 | Typeface list after registration | **not performed**: no synthetic face registered, and the application's pointer-driven menus need a guest mouse driver the clone lacks |
| F47 | Marker text, save, cold reopen | **not performed**, same reason |
| F48 | Extended profile `FR07EXT.FF1` (ID 41) | **classification only**: reported unsupported by the directory pass; no independent registration was attempted, so no profile-specific result exists |

What keeps these claims honest:

- F40 fixed the before-state of `SLVEFONT.DAT`, `MSTRFONT.DAT` and each face, so
  every later change is attributable.
- F43 is the positive control and it passed: the same procedure, on vendor bytes
  with an existing catalogue record, registered cleanly. The refusals are
  therefore not the product of a procedure that never worked — but the control
  does not show *why* the synthetic faces were refused, only that they were.
- F44 and the F45 probe touch the two candidate gates — filename, embedded
  identity, header version — and neither moves the outcome. Both are
  single-factor trials on faces that also lacked a catalogue record, so neither
  shows that a factor is irrelevant; they add constraints.
- Manufacturing a `MSTRFONT`/`SLVEFONT` entry to get the marker past the gate
  stayed out of scope: that would test a hand-built database, not the
  application's registration. The campaign stops at the refusals and says so.

## 8. Remaining work and continuation

Three things are unfinished, and each has a concrete next step that needs only
exclusive emulator custody.

1. **A single-factor probe of the acceptance condition, not a decisive one
   (F44 continued).** Copy `DINGBAT2.FF1` to the filename of a catalogue record
   that has no file present, for example `MEMO.FF1` (master record 5, "Memo", ID
   2749), in a clone where Dingbat2 has **not** been registered. That tests one
   thing only: whether the classifier keys on the filename it sees or on the
   identity embedded in the file, without F44's duplicate identity in the
   picture. Even a clean result stays one factor among several. A listing would
   not show that any filename in the catalogue is accepted: the copied content
   is still validated, an identity already installed may still be suppressed,
   the required three faces must still be present, and whatever the installer
   checks in the header is still checked. Continued silence would not show that
   identity is the key either, because the copy may fail a content check that
   its own face passes. Read the run as adding one constraint, not closing the
   question, and record it that way.
2. **Qualify the guest pointer, then reach the application's own Typeface list —
   a prerequisite, not an alternative.** Express Publisher's menus are
   pointer-driven and this clone has no mouse driver: `CONFIG.SYS` carries only
   `FILES=`, and no `MOUSE` file exists in `C:\DOS` or `C:\DESKMATE`, so no
   `INT 33h` handler is resident and pointer motion changes no pixels. Under the
   mouse-ready baseline policy this project adopted for research installations
   (operator decision 2026-12-01, with the repair procedure in the [graphical
   automation runbook](graphical-automation-runbook.md)), a missing driver is a
   preflight failure to repair, not a reason to carry on with keyboard
   workarounds: load a compatible driver from approved private media in a
   campaign-owned clone of `fr07b-express`, arrange automatic loading at boot,
   reboot, and verify driver residency and actual pointer response before
   running the application again. Record the driver identity, the startup
   change and the cold-boot result, and keep the repaired derivative and its
   parent identity — the sealed baseline is never altered in place. A passing
   pointer preflight does not promise that every Express Publisher control
   accepts the pointer, and a documented keyboard route found after a passing
   preflight is still a valid observation. Until then the app-level list can
   only be cited from the FR-07 capture. The later [FR-07C
   campaign](express-publisher-catalogue-registration-20261202.md) performed
   that prerequisite and reached the list; its record carries the
   application-level result, which this record does not claim.
3. **A genuinely new face.** The refusals suggest, without proving, that a face
   outside the catalogue needs a catalogue record that this project does not own
   and will not fabricate. The legitimate variants are a purchased face the
   media already installs (Disk 2 ships `DINGBAT2` and `SPRINGER`, and `SPRINGER`
   is already registered) or a future independent reader that consumes the
   measured record layout without claiming vendor interoperability.

Operational notes for the next session, all confirmed here:

- **Qualify the guest pointer first.** This clone fails mouse readiness
  (`CONFIG.SYS` carries only `FILES=`; no driver file in `C:\DOS` or
  `C:\DESKMATE`), so the next campaign repairs a campaign-owned clone, reboots
  it and verifies actual pointer response before any application experiment.
  Do not spend the session forcing keyboard-only workarounds.
- Re-check custody before launching: no `86Box.exe`, no listener on the chosen
  port, no `automation.token` in another campaign's machine directory. Port
  `8785` was free and is the port these sessions used.
- Launch with `tools/86box_launch.py --machine <clone> --port <free> --mode
  visible` and drive it only through the authenticated socket, holding the
  machine and advancing in 1,000 ms quanta.
- **Eject drive A: before a reset.** A non-bootable floppy left mounted stalls
  the cold boot at the BIOS banner; the guest then needs the floppy removed and
  a hard reset.
- Run `A:\EINSTALL` from Disk 1, accept `C:\EXPRESS\`, and expect a **Disk 3**
  prompt for `DMFONT.RES`. The DeskMate-style Installation Program is a second
  program: run `INSTPDM` from `C:\EXPRESS`.
- In the options dialog, `Tab` reaches the five directory fields then the
  options; focus is not drawn, so confirm each toggle by comparing the checkbox
  glyph cells in the framebuffer. Only **Install Atech FastFont** is needed; OK
  with nothing ticked answers "Nothing to install!".
- In Select Fonts, the list boxes take the **extended** arrow codes (`0x150`
  down, `0x148` up); a plain `0x50` is ignored. `Enter` on an Available item
  moves it to Installed, and the INSTALL button commits.
- Hash `SLVEFONT.DAT`, `MSTRFONT.DAT` and every face file from the **stopped**
  image, not from the running guest, then quit through the socket and record
  emulated milliseconds and frames.

## 9. Publication boundaries

- No commercial font bytes, no application executable, no installation media
  and no manual page is published here. Commercial resources appear only as
  sizes and SHA-256 identities, which is the convention the application library
  page already uses.
- No database record, record content or face-name list beyond the names already
  printed in the manual's public appendix is reproduced.
- The private evidence for this campaign — extracted files, database dumps,
  Ghidra project, rendered manual pages, supplementary scripts — stays in
  `private-evidence/fr07b-font-registration-20261201` and is not committed.
- Three native captures are published under the documentary-image
  authorization: the Installation Program with only its font option ticked, the
  "Unsupported fonts" notice, and the Select Fonts dialog after the control
  registration. They show application chrome and the typeface names that the
  manual's public appendix already lists; no glyph bitmap, no font byte and no
  database record is reproduced. Manual pages remain unpublished.
- The independent-review correction round changed wording only. It ran no
  emulator, added no capture, and left every hash, record comparison and image
  in this record as measured. Its edits are the qualification of the
  catalogue-gate, duplicate-filename, header-probe and extended-profile
  conclusions, the reconciliation of the five vendor faces with the two staged
  synthetic ones, and the mouse-readiness prerequisite now required before
  further application experiments.

## 10. Verification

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
| Emulator | two sessions, port `8785`, 1,018,186 emulated ms and 68,868 frames total; custody verified free first |
| F40 before-state | `SLVEFONT.DAT` `ad56f4d6…`, `MSTRFONT.DAT` `2a9bdec2…`, faces unchanged |
| F41 install | runtime files installed; `DIR C:\EXPRESS\FONT` unchanged after it |
| F42 lists | Available 5, Installed 4, matching the directory and `SLVEFONT` exactly |
| F43 registration | `SLVEFONT.DAT` 5,405 bytes `cc2bd238…`; all five records byte-identical to their master records, zero differing offsets |
| F43 no side effects | `MSTRFONT.DAT` and all seven face files unchanged |
| F45 refusal | unsupported before and after the `+0x0A` probe; probe changed exactly one byte |
| F48 scope | directory classification only; no independent extended-profile registration attempted |
| Face accounting | 5 vendor + 2 project-built = 7 FF1 files; 5 catalogue-accounted; 4 then 5 installed records |
| Review correction round | wording only: no emulator, no new capture, no hash or record change; mouse preflight added as a prerequisite |
| Repository checks | `python tools/audit_repository.py` and `reuse lint` run on the committed tree |

What was **not** done: no synthetic face was registered and no independent
extended-profile registration was attempted, so no marker rendering, document
save, cold reopen, extended-profile behaviour or metrics-consumption measurement
exists to report; the application's own Typeface list was not reached (§8). The
Ghidra import analysed
only the loader's declared image, so the string table past that point has no
cross-references in the project; the reference list above comes from the
independent decoder sweep instead, and the import receipt is kept private as
evidence rather than published as an analysis.
