# Express Publisher 1.00 for DeskMate

Express Publisher is Power Up!'s desktop publisher for DeskMate and the one
distribution in this campaign that installs its own complete DeskMate runtime.
It is the clearest case of the
[bundled-runtime architecture](application-library.md#installation-architectures-observed):
the application runs whether or not DeskMate is present, and its runtime must
be preserved separately from the host environment.

## Identity

| Item | Value |
| --- | --- |
| Product | Express Publisher for DeskMate |
| Release | 1.00 (1991 media); bundled runtime reports 03.05.00 |
| Private archive | `Express-Publisher-for-DeskMate/EPDisk1.zip`, `EPDisk2.zip`, `EPDisk3.zip` |
| Disk 1 SHA-256 | `9427a2f71d12c2bbb8a6c7b7fc2dfe8655d4bc14241fd1362d78992334c4bed2` |
| Disk 2 SHA-256 | `741a1e9b68df704562ef8df2780acf7776be97736da8fb680765e9e370ed9556` |
| Disk 3 SHA-256 | `9138249ce155c82507c9fa17a9db503f3f34ae18bae136a99bcaa3f9088e79b6` |
| Manual | `EPMan.zip`, SHA-256 `b612fae43988e5be0223689beab240396510281bb0f477c13e24cea8a4831f4e` (not redistributed) |
| Architecture | Standalone distribution with bundled DeskMate runtime |
| Destination | `C:\EXPRESS` |
| Launcher | `EPDM` (`EPDM.EXE`) |
| Baseline | `applib-001-express` (private) |
| Stopped disk SHA-256 | `b9147b1d987a5ba43195610589c9d3cc22a049f1f4cd3dd6b52aebca67f26444` |

The installer banner and runtime both identify the vendor: "(c) 1991, Power Up!
Software Corporation" and "DeskMate Runtime / Version: 03.05.00", with
"Copyright 1984,1990 Tandy Corporation" for the runtime.

## Media

Three file sets were built as labelled 720 KiB images:

| Image | SHA-256 |
| --- | --- |
| `epdk1.img` | `8e4c7a75d27bbab9136a651bd336b8817981ba113dc8c3b75535979fb1e9c0ad` |
| `epdk2.img` | `5452fbdd6871372b7511779c0dbd7495c56593b0fa243a6cd63ab8dc6dd92f20` |
| `epdk3.img` | `108025dbb11f18eb80d171230dc2c06f8089b5fcd38044098904d03692ed2c0b` |

Disk 3 carries the runtime installer; Disks 1 and 2 carry the application,
fonts, art, and documentation sets.

## Procedure

1. Clone the sealed DeskMate 03.05 host.
2. Boot DOS 5.00, insert Disk 1, and run `INSTALL` (`EINSTALL.EXE`).
3. Accept the licence screen, confirm the runtime installation, and insert
   Disk 3 when requested. The installer extracts `DMPDIBMM.RES` and the rest of
   the runtime resources, then starts the DeskMate-style installer.
4. In "Express Publisher Installation", keep the proposed program directory
   `C:\EXPRESS` and the default options: install Express Publisher, install
   printer drivers, install Atech FastFont, and do not copy the art images to
   the hard disk.
5. Supply Disk 1 (fonts and resources) and Disk 2 (program files) at the
   prompts. Installation takes several minutes of emulated time.
6. At completion, note the "To use DeskMate Express Publisher Runtime, enter
   EPDM at the prompt." message and return to DOS.
7. From `C:\EXPRESS`, run `EPDM`. On first launch the font installer lists
   available and installed fonts; choose Install to finish the font
   registration, then acknowledge the completion dialog.

## Result

- Installation completed; `C:\EXPRESS` holds 162 files, 2,798,696 bytes.
- The distribution's own runtime (`DM*.RES`, `.R89`, `.ACC`, `.PDM` files) is
  installed inside `C:\EXPRESS` and is independent of `C:\DESKMATE`.
- `EPDM` starts the Express Publisher page workspace at 640×480 with the
  application's own menus (File, Edit, Text, Page, Object, Options) and
  tool palette.

## The `FILES=20` requirement

On the first launch attempts the runtime displayed:

> Express Publisher requires a FILES=20 statement in your CONFIG.SYS.

The host's `CONFIG.SYS` then contained `FILES=10`. Raising it to `FILES=20` and
then `FILES=30` did not satisfy the check while the statement followed device
driver lines; the runtime started only after `CONFIG.SYS` contained `FILES=20`
as an ordinary statement, along with the existing driver lines. The check is
therefore stricter than a simple minimum count, and the working configuration
is recorded here as observed behavior rather than documented intent.

The resource files also carry useful operational messages, including the
runtime's 570K conventional-memory requirement and its expectation of
`COBB.FF1`, `DIXON.FF1`, and `MARIN.FF1` in the font directory.

## Font resources

Measured in campaign `fr07-ff1-cross-application`
([report](../research/ff1-cross-application-20261129.md)). `C:\EXPRESS\FONT`
holds the five FF1 resources the distribution ships; the FR-07B working clone
later carried two campaign-owned synthetic files beside them, so listings taken
there show seven:

- `COBB.FF1`, `DIXON.FF1` and `MARIN.FF1` are **byte-identical** to the
  DeskMate 03.05 copies (SHA-256 `891e9f07…`, `f6cd8ced…`, `6ecdba8a…`), in
  the base outline profile `bd7a000101` / `1ef30101`.
- `DINGBAT2.FF1` and `SPRINGER.FF1` use the second observed profile
  `bd7a010101` / `1ef30001`, so this application ships and consumes both
  measured FF1 profiles.

Two databases sit beside the faces. `MSTRFONT.DAT` (257,278 bytes) decomposes
exactly into 238 fixed 1,081-byte records, a catalogue of name and filename
pairs that includes faces which are not installed; `SLVEFONT.DAT` (4,324 bytes)
holds four records of the same size, one per **installed** face, and the
registration of `DINGBAT2` recorded in the
[FR-07B record](../research/express-publisher-font-registration-20261201.md)
made it five. Each installed record is byte-identical to its master
counterpart, and 176 of the 238 catalogue records share one 278-byte region, so
neither file is a simple per-face per-character table; the record's units and
the region's meaning are not established, and no table interpretation is
claimed. What the campaign did establish is the installer's own view: its
Installed list is exactly the `SLVEFONT` record set, and its Available list is
the faces the master catalogue accounts for — five of the seven FF1 files
present, because two structurally valid project-built files were refused. After
the earlier campaign copied those two files into `C:\EXPRESS\FONT` and
restarted, Choose Font… still offered only Cobb, Dixon, Marin, and Springer, and
both databases were unchanged afterwards.

Registration therefore runs through `FONTINST.PDM`, which `INSTALL.PDM` calls
with "setting up font installation call". Its strings require
`COBB.FF1`, `DIXON.FF1` and `MARIN.FF1` to be present, enumerate `%s\*.FF1`
in the configured font directory, address faces by `ID = %04d, Name = "%s",
Filename = "%s"`, and report "Unsupported fonts were found and ignored."

Reaching it without media is not yet solved: `INSTPDM FONTINST` ignores its
argument and loads `INSTALL.PDM`, and a copy of the loader renamed
`FONTINST.EXE` still loads `EPDM.PDM`, so the module name is embedded in the
executable rather than derived from its name. Without its disks the installer
reports "Express Publisher Installation is incomplete."

## Smoke test

Qualification states: verified media, inspected installer, installed, native launch,
partial functional testing, candidate baseline preserved. Native document
creation and cold reopen in this campaign: **not achieved**. Independent
canonical qualification: not achieved.

1. Typed "SYNTHETIC PAGE" into the page area; the text appeared as a placed text
   object in Text Mode.
2. Opened File → Save As, which proposed `UNTITLED.EPD` in `C:\EXPRESS\DOCS`
   with File Type "Document".
3. The dialog did not accept socket key events, so the filename could not be
   entered and no document was written.

The workflow is therefore qualified through page editing and the Save As
dialog, but not through a native save. This is a guest-input limitation, not an
application defect: the same dialog path accepted a pointer device in the
original environment.

### Follow-on observation (separate campaign)

A later campaign, graphical input qualification 001 (pull request #229), used
guest pointer automation to complete the path this session could not. It placed
page text, reached File → Save As with File Type "Document" in
`C:\EXPRESS\DOCS`, entered the name `SYNTH01`, and the application wrote
`SYNTH01.EPD` (3,265 bytes, SHA-256
`9ddb9368364b8b283d080bd95f9a0bac8c30fb3146a7ed9ab6335c5b5471bec0`). After
exiting to DOS and restarting the emulator, `EPDM DOCS\SYNTH01.EPD` reopened
the document cold.

The saved document is not a clean one. Its own bytes hold the text object
`SYNTHETIC POINTNTHETIC PAGE` at offset 3028: the two typed lines overlap at the
frame origin, so the stored text is a duplicated fragment rather than the
intended line. That campaign records the overlap as an application-side
text-entry artefact, not a correct document. Its save-dialog capture also shows
the name field as `SYNTH01o`, because the trailing `o` was typed into the
document instead of the field.

What the follow-on establishes is the workflow: a native save dialog accepted a
name and a pointer device, the file reached disk, and the application reopened
it after a cold restart. It does not supply a well-formed `.EPD` sample. The
document and the reopened image stay private with that campaign. This page
records the observation as a follow-on result; native document creation and
cold reopen for Application Library 001 remain unachieved.

### Second follow-on: a correctly composed page

Campaign `application-library-002` then produced the clean document that the
first follow-on was missing; the [campaign
receipts](../evidence/application-library-002/qualification-receipts.json)
record it under `receipt.express-publisher.100-follow-on`. Working from a clone
of the 001 working machine it chose the text tool, dragged a single text frame
onto an otherwise empty page, placed the caret inside it, and typed `SYNTHETIC
PAGE TWO` at a paced rate. The application wrote the page under the filename
its Save As dialog offered, `C:\EXPRESS\DOCS\UNTITLED.EPD` (3,572 bytes). The
dialog's name field holds a fixed caret position that the pointer could not
move, so the campaign did not obtain the requested name from the application;
it renamed the application's own file to `SYNTH02.EPD` in DOS, then reopened it
through `Ctrl+O` and the application's file list. The save therefore proves
that the application wrote and reopened a page, not that it accepted a typed
filename.

| Observation | Value |
| --- | --- |
| Document | `C:\EXPRESS\DOCS\SYNTH02.EPD` |
| Bytes | 3,572 |
| SHA-256 | `f19d88cd521b0bbf57f28801a4caa810cd9c4409f5768da83e8ec526d4c79d9e` |
| Stored text | `SYNTHETIC PAGE TWO` at offset 3345 |
| Cold reopen | Title bar `EP - C:\EXPRESS\DOCS\SYNTH02.EPD`, page showing the frame and its single line |
| Baseline | `applib-002-express-20261128`, disk SHA-256 `a61e66eeadc086d7ecabe3ce8dd5fe6244870eba3d1b3799eaff5736c8e41448` |
| Receipt | [application library 002 receipts](../evidence/application-library-002/qualification-receipts.json), receipt `receipt.express-publisher.100-follow-on` |

The stored text is the intended line, so the duplicated fragment in `SYNTH01`
was a property of that earlier session's text entry and not of the save path.
The 002 baseline is a smoke-tested image containing this document, not a clean
installation. This page records the observation for campaign
`application-library-002`; the 001 states above stay unchanged.

### Third follow-on: the registered face in the application itself

Campaign `fr07c-express-catalogue` (2026-12-02) added the piece both earlier
follow-ons lacked: a guest pointer, and therefore the application's own menus.
The clone it used failed the mouse preflight exactly as FR-07B recorded, and the
repair used media already on the disk — `C:\DOS` holds `MOUSE.COM` (34,295
bytes) and `MOUSE.SYS` (34,499 bytes), which contradicts FR-07B's statement
that no `MOUSE` file exists there. After appending
`DEVICE=C:\DOS\MOUSE.SYS` to `CONFIG.SYS` and rebooting cold, the Logitech
6.00 driver reported itself resident and `MDIAG` confirmed live motion and
working buttons; the pointer then reproduced the documented response curve
exactly.

With the pointer qualified, the campaign reproduced the shipped `DINGBAT2`
registration byte for byte (`SLVEFONT.DAT` 4,324 → 5,405 bytes,
`cc2bd238…`) and then read the surfaces FR-07B could not reach:

| Surface | Before registration | After registration |
| --- | --- | --- |
| Installer Available Fonts | Cobb, Dingbat2, Dixon, Marin, Springer | unchanged |
| Installer Installed Fonts | Cobb, Dixon, Marin, Springer | unchanged |
| Application Choose Font | Cobb, Dixon, Marin, Springer | Cobb, **Dingbat2**, Dixon, Marin, Springer |
| Page rendering | — | not established; no frame shows a glyph substitution |

The application's list grew by exactly the registered face, so a registration
that the installer records is visible to the application itself. Registration
and listing are kept as separate observations because they fail
independently. Rendering is a third and was attempted, not observed: after the
apply click the Choose Font selection bar still sat on Marin, the step's own
receipt records that the application action was not observed, and no retained
frame shows the face's glyphs. The campaign therefore makes no claim that the
application drew the registered face.

A page typed in the editor, saved through `Save as...` and cold-reopened,
separates persistence into two: the **text** survived (`UNTITLED.EPD`, 3,260
bytes, `f01a9c68…`, stored line at offset 3038) and the **persistence of a
face assignment** was not established: the reopened page drew the same line in
the default face. Whether the save stored no face reference, stored one the load
path could not resolve, or stored one the editor failed to draw was not
resolved. The exact bytes are published as
`tests/fixtures/application-generated/express-publisher/fr07c-saved-page.epd`
so the reopen result can be checked against them.

The same campaign also settled how a name addresses a catalogue record. With
vendor `DINGBAT2.FF1` bytes copied to `MEMO.FF1` in a clone where Dingbat2 was
not registered, the installer offered a sixth face named **Memo** — the
catalogue record for that filename, not the Dingbat2 identity inside the file
— and installing it wrote **Memo's** master record (record 5, ID 2749) into the
slave database, not Dingbat2's (record 207, ID 185). It also showed that the
*Unsupported fonts were found and ignored* notice can appear while an entry is
offered and installed, so that notice is not a per-file verdict.

## Native files

- `.EPD` — Express Publisher document, the Save As default type.
- `.EPB` — the distribution's packaged resource archives on the install media.
- `.FF1` — outline font resources (`COBB`, `DIXON`, `MARIN`, `DINGBAT2`,
  `SPRINGER`), installed by the font installer. They are DeskMate FF1 faces,
  not bitmap files; see [Font resources](#font-resources).
- `.PDM` — application modules (`EPDM.PDM`, `EPMDM.PDM`, `EPDMACLN.PDM`).
- `.PCX` and `.TIF` — art images supplied on Disk 1 for import.
- `EPDM.INI` — runtime paths for fonts, documents, art, and text.

## Limitations

- Application Library 001 saved no native document, so that campaign captured
  no `.EPD` sample. The first graphical-input follow-on created its own private
  one, but its stored text is the duplicated fragment described above, so it is
  not a reference sample either. The qualified specimen is campaign
  `application-library-002`'s `SYNTH02.EPD`, recorded in the table above; its
  bytes stay private. - The installer's options were accepted at their
  defaults; the art-copy option and the alternate printer drivers were not
  exercised. - The distribution bundles a 03.05.00 runtime, so this baseline
  must not be used to test behavior that depends on the host's own runtime
  files. - The document specimen published from campaign
  `fr07c-express-catalogue` is a native save of a synthetic line; it is not a
  layout exemplar, and the reopen established no face assignment: the saved
  page drew its line in the default face.

## Research opportunities

- **Registration and application visibility are now observed for a shipped
  face; rendering is not.** The [FR-07C
  record](../research/express-publisher-catalogue-registration-20261202.md)
  carries the native evidence: the repaired clone's pointer reached Express
  Publisher's own Choose Font list, which grew from four faces to five when the
  shipped Dingbat2 was registered. Whether the application then drew that face
  is unresolved — the list's selection stayed on Marin and no frame shows a
  glyph substitution. The saved page kept its text across a cold reopen;
  whether it kept a face assignment is not established, because the reopened
  page drew its line in the default face.
  A matched probe then showed the catalogue, not the font file, naming an
  entry: `MEMO.FF1` holding Dingbat2 bytes was offered as **Memo** and
  installed Memo's master record. No project-built face registered, so metrics
  consumption and a rendered synthetic face stay unmeasured.
- **Answered for First Publisher**: its `FNT` files are bitmap resource maps,
  not FF1, and its distribution carries no FF1 resource and no DeskMate font
  module. Print Magic is still uncompared. See the
  [FF1 cross-application report](../research/ff1-cross-application-20261129.md).
- Registration in Express Publisher copies a **catalogue record, not an FF1
  conversion**, for the one registration measured. The [FR-07B
  record](../research/express-publisher-font-registration-20261201.md) now
  contains the native result: the documented procedure (copy the face into the
  font directory, run the Installation Program, tick **Install Atech
  FastFonts**, highlight and double-click, then press **Install**, twelve faces
  at a time) ran end to end, the shipped `DINGBAT2.FF1` control registered a
  byte-identical copy of its master catalogue record, and both project-built
  marker faces were refused in every trial. Installed Fonts was the
  `SLVEFONT.DAT` record set and Available Fonts offered the five vendor faces
  out of the seven FF1 files present, so the listing follows the master
  catalogue rather than the directory scan the manual's wording suggests. That
  is consistent with a project-built face needing a `MSTRFONT.DAT` entry the
  project does not own and will not fabricate, but it does not make catalogue
  membership the only acceptance condition: the duplicate-filename and one-byte
  header probes were single-factor trials that neither confirm nor rule out the
  remaining candidates. At FR-07B's close a registered record also said
  nothing yet about application-level typeface visibility, rendering, document
  persistence or metrics consumption, and none of those was measured then. The
  work that record wrote up was an independent reader of the measured record
  layout plus one cheap single-factor probe; the later FR-07C campaign carried
  out the probe and observed application-level visibility, so FR-07B's boundary
  stands for FR-07B's own campaign and is not a current statement: rendering,
  persistence of a face assignment and metrics consumption stay unmeasured.
- Analyse the existing qualified `SYNTH02.EPD` container against the `.EPB`
  package format, and compare it with additional controlled specimens written
  through the same save path, varying frame count, fonts, and page size rather
  than acquiring the document campaign `application-library-002` already
  produced.
- Determine whether the bundled runtime differs from the generic 03.05.00
  installation, and whether the application's `.PDM` loads in the host runtime.
