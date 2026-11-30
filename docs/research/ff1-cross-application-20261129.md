# FF1 cross-application font interoperability

Campaign `fr07-ff1-cross-application`, 2026-11-29. Branch
`freebuff/format-fr07-ff1-cross-application`, based on integrated revision
`099f1ae639ea7746b140f5750ea9529d71eda37c`. This report executes
[FR-07](../format-readiness/campaigns/07-ff1-cross-application.md) and covers
FF1 resource interchange between DeskMate Draw and Text 03.05.00, Express
Publisher 1.00 and PFS: First Publisher 2.01.

The question is not whether an application shows a font name. It is which of
these hold, separately, for each consumer: the resource is structurally valid,
the application loads it, it renders the outlines, it maps characters to the
slots the font means, it uses the stored advance, it honours the style and
variant metadata, and it imposes its own extra conditions.

## Summary

| Question | Answer | Basis |
| --- | --- | --- |
| Are Express Publisher's own faces the measured FF1 profile? | **Yes.** Three installed faces are byte-identical to DeskMate's Cobb, Dixon and Marin; two optional faces use the second observed profile | Offline hashes of the installed tree |
| Does Express Publisher accept a project-built FF1? | **Structurally yes; not yet natively.** The face satisfies every measured reader precondition, but Express Publisher keeps its own installed-font database and does not list a file that is merely present in the font directory | Native Choose Font list, font-installer strings |
| Are First Publisher `FNT` files the FF1 profile? | **No.** They are big-endian resource maps of bitmap `FONT` strikes; the distribution contains no FF1 resource and no `DMFONT` module | Offline parsing of all five libraries and every file on the three disks |
| Does an accepted-looking file render? | **Untested for Express Publisher.** Registration was not completed, so no publisher rendering is claimed | — |
| Is the FF1 round trip complete for these consumers? | **No.** Outlines and nominal advances survive; variant identities, auxiliary rows, pair tables and Express Publisher's own per-face metrics cache do not | Earlier interchange measurements plus the new database evidence |

## What the consumers actually read

### DeskMate Draw and Text 03.05.00

Already qualified. `DMFONT.RES` scans the DeskMate directory for `*.FF1`,
tests the signature and version, and reads the directory offset and record
stride from header +30 and +32
([typography laboratory](typography-lab-20261119.md)). A single-variant
resource built by this project was installed, rendered, saved and reopened in
Draw, and the same bank renders in a Text picture. That remains the control
(F30); it was not repeated in this campaign.

### Express Publisher 1.00 (bundled runtime 03.05.00)

The installed tree at `C:\EXPRESS\FONT` holds five FF1 resources. Three are
byte-identical to the DeskMate copies, so the application does not merely use
the same *format*; it ships the same *files*:

| File | Bytes | SHA-256 | Profile | Variants |
| --- | ---: | --- | --- | ---: |
| `COBB.FF1` | 61,503 | `891e9f07ed2d9fd5f5c8e75d0facd3d4094e891096a6e77a6a8b3db1518a265f` | `bd7a000101` | 10 |
| `DIXON.FF1` | 42,049 | `f6cd8cedd1b1a3e6180a8cfca2206f8a5d20c5866bad3629caaf4a87793ff1d7` | `bd7a000101` | 10 |
| `MARIN.FF1` | 55,782 | `6ecdba8a835ce2b37481552e9d72027c9b3481e5ee1a2a03566b5e22cd85f0a4` | `bd7a000101` | 10 |
| `DINGBAT2.FF1` | 105,653 | `0f32bc19d21d8245c6a8cb0a4c6ca077de8a66d37277437966b89857038507a9` | `bd7a010101` | 10 |
| `SPRINGER.FF1` | 68,611 | `6506188b6fa4e15e7369952f0ee2cbe5778bec1aa0a8ea478af246375b6b6039` | `bd7a010101` | 10 |

The first three hashes match the pinned DeskMate originals
([Draw fonts](draw-fonts-20261119.md)). The last two are the reason the
repository already carries a second outline profile: `bd7a010101` with inner
signature `1ef30001`. **Express Publisher itself ships and consumes both
measured profiles**, so the second profile is a real producer variant and not
a misparse. Whether Draw and Text accept it is still unmeasured; the
comparison command reports that as unknown rather than as a pass.

Express Publisher also keeps two databases beside the faces:

- `MSTRFONT.DAT` (257,278 bytes) is a catalogue of about forty name and
  filename pairs, including faces that are not installed (`MICRO.FF1`,
  `GRIZZLED.FF1`, …). It is the "available" list, not the installed one.
- `SLVEFONT.DAT` (4,324 bytes) holds one fixed-size record per installed face
  — `01 00` + `Cobb` + `COBB.FF1`, then a run of 16-bit words that climb
  steadily across the record. The record is 1,076 bytes for four entries; the
  table beginning near +0x2c has 224 entries, one per character slot. This is a
  per-face metrics cache whose units are not established. Its practical
  consequence *is* established, below.

`FONTINST.PDM` is the font installer. Its strings give the measured rules
without guessing:

- it reads `EPDM.INI` for `fontDir1`, then `mstrfont.dat` and `slvefont.dat`;
- it enumerates `%s\*.FF1` in the font directory;
- it requires `COBB.FF1`, `DIXON.FF1` and `MARIN.FF1` to be present, and
  reports "Required system font information has been deleted. You must
  re-install Express Publisher." when they are not;
- it addresses a face by `ID = %04d, Name = "%s", Filename = "%s"`, that is by
  the ID word at variant +0 and the name at +12;
- it reports `Unsupported font: ID = %d, "%s", "%s"` and the summary
  "Unsupported fonts were found and ignored.";
- it sorts the accepted IDs (`sorted_font_ids[%d] = %d`).

`INSTALL.PDM` is the only measured caller: it prints "setting up font
installation call" and names `FONTINST.PDM` twice. The installer is therefore
reached through the Installation Program, not by dropping a file into the font
directory.

### PFS: First Publisher 2.01 (bundled runtime 03.02.00)

The `FNT` libraries are not FF1 and are not a compressed FF1. Each is a
big-endian Macintosh-style resource map whose first four big-endian longwords
are data offset, map offset, data length and map length; the single resource
type is `FONT`, and each 12-byte reference carries an ID, a Pascal-string name
offset, an attribute byte and a 24-bit payload offset. Names read
`.b:Elite;p:12;s:Bold;n:Elite bold;`, and payloads begin with a big-endian
length. The payloads are bitmap strikes with per-point-size records, not
outline contours.

| Library | Entries | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| `MASTER.FNT` | 36 | 166,766 | `abcfddb2274b6e77a46afe21d178add9448a384fb1791f348a8cda7e83aaf20e` |
| `EXTRA.FNT` | 26 | 102,856 | `3cff5594b1d731ff8c54413006501a44f276f07fc115ead30400d2f11a3dba1f` |
| `APLASER.FNT` | 54 | 349,901 | `79f4848e7ce347853b89a072f85ad0aee002890e9ec1004d5e29d5d244c91b15` |
| `HPLASER.FNT` | 7 | 16,034 | `7d8bce1e19367de7b0a65af6db43b80251083f4f0cac9a096a8b6034a7d1cc6a` |
| `DESKJET.FNT` | 36 | 85,928 | `ab13520c21f1238719238b4ba24f07e925b2a00ba7402f0be2795934cd09d82c` |

Three further measurements decide the cell:

1. **No FF1 signature anywhere on the distribution.** Every file on the three
   720 KiB images was searched for `bd7a000101` and `bd7a010101`: zero
   occurrences.
2. **No DeskMate font module.** The distribution ships `DMCSR.RRS` and the
   `DMVD*.RRS` display resources but no `DMFONT.RES`, so FP's runtime has no
   FF1 reader to hand a font to.
3. **FP keeps its own text metrics.** `FP.PDM` names `.WID` and `.DIC` files
   per printer (`FONTSLJ.WID`, `FONTSDJ.WID`, …) and reports
   `Font leading: %d points` and "Sending ASCII for internal fonts…", which is
   the printer-font model, not an outline interpolation model.

`FONTMOVE.EXE` converts HP LaserJet soft fonts into an `FNT` library
(`F3-Show`, `F6-Copy`, `F7-Erase`), which confirms that `FNT` is a printer-font
container. It is not an FF1 tool, as the campaign specification already said.

## The marker face

A cross-application trial needs to show *which* slot rendered. The new
`deskmate-font marker` command builds a face whose every glyph carries eight
vertical bars spelling its own character code in binary, most significant bit
left: a tall bar is a one, a short bar a zero. A cap-height gauge, a baseline
gauge that stops 20 units short of the advance, deliberate ink past the advance
on fourteen slots and a descender on 56 slots make substitution, clipping,
advance and vertical extent separable in one capture.

| Fixture | Family | ID | Profile | Bytes | SHA-256 |
| --- | --- | ---: | --- | ---: | --- |
| `fonts/fr07-marker-base.ff1` | `FR07 Marker` | 40 | `bd7a000101` | 61,722 | `5887201122b2e9f0cb117ee3361bc27de51bcf20059e67cf446f696bf3627148` |
| `fonts/fr07-marker-extended.ff1` | `FR07 Marker X` | 41 | `bd7a010101` | 61,722 | `e17cfff64012ef98aa8135be19c9eebf741e5e7e7ae5654e072c430b413519df` |

The extended face changes only the two signature bytes, so a consumer's
acceptance of the second profile can be tested without any commercial bytes.
Both are tool-generated, not application output, and are recorded as such in
the fixture manifest.

## Native trial records

Guest `C:/DeskMateLab/machines/fr07-express`, a disposable clone of the sealed
`applib-002-express-20261128` baseline, visible 86Box 7.0 window, socket
automation only, port 8781. Starting disk
`a61e66eeadc086d7ecabe3ce8dd5fe6244870eba3d1b3799eaff5736c8e41448`; the session
ended through the socket at 364,400 emulated ms and 23,925 frames with stopped
disk `9440921726a875b2eef9abc0409396e93d700f33c6df3cc6e53eb8b25f44260d`.

| Cell | Operation | Outcome | Evidence |
| --- | --- | --- | --- |
| F30 | Draw control with a generated face | **Established earlier, not repeated** | [Typography laboratory](typography-lab-20261119.md); Labgrid ID 28 installed, rendered, saved, reopened |
| F31 | Copy both marker faces into `C:\EXPRESS\FONT` with DOS `COPY` and launch `EPDM` | **Files staged, not loaded** | `DIR` shows both files at 61,722 bytes; both are still byte-identical inside the stopped image |
| F31 (install path) | Reach Font Install from the hard disk | **Blocked** | `INSTPDM FONTINST` ignores its argument and loads `INSTALL.PDM`; a copy of the loader named `FONTINST.EXE` still loads `EPDM.PDM`, so the module name is embedded. The Installation Program reports "Express Publisher Installation is incomplete." without its media |
| F32 | Select the face in a document | **Not reached** | — |
| F33 | Cold start and reopen | **Not reached** | — |
| F34 | Identify First Publisher `FNT` offline | **Refuted** | Five libraries parsed; no FF1 signature on any disk; no `DMFONT` module |
| F35 | Install the synthetic face if the format matches | **Not applicable** | The format does not match |
| F36 | Create a publication using the face | **Not applicable** | — |
| F37 | Open a document using a face the application cannot accept | **Observed in the negative** | The unregistered but structurally valid face is *silently absent* from Choose Font, not reported as an error |

### F31 detail: presence is not registration

Two FF1 resources were copied into Express Publisher's own font directory and
verified there by `DIR` at the DOS prompt. The application then started
normally. Text → Choose Font… lists exactly:

- Typeface: **Cobb, Dixon, Marin, Springer** — the four entries in
  `SLVEFONT.DAT`;
- Size: 6 to 14 points;
- Attributes: Plain, Bold, Italic, Underline.

Neither `FR07 Marker` nor `FR07 Marker X` appears, although both files are in
the directory the installer scans. The capture is published as
`ui.express-publisher.ff1-unregistered-face`
(`website/src/assets/reference/format-fr07/`). After the session, `SLVEFONT.DAT`,
`MSTRFONT.DAT`, `DMFONT.RES` and `FONTINST.PDM` are byte-identical to the
baseline, so the application neither registered nor rewrote anything, and the
staged files themselves were not rewritten.

That is the operative cross-application distinction: **structural validity and
native loading are separate gates, and Express Publisher adds a registration
gate that the FF1 resource cannot satisfy on its own.** Its own metrics cache
`SLVEFONT.DAT` is part of that gate, which also means the advance table a face
renders with is, at least in part, an application-side copy rather than the
FF1 advance words alone.

### Interaction limits measured on the way

Recorded because they constrain what a future session can claim:

- Express Publisher's menu bar responds to the function keys, but **menu items
  do not activate from the keyboard**; Enter either does nothing or dismisses
  the menu. Activation needs a pointer gesture that begins on the menu title.
- The clone has no resident mouse diagnostic, and no assembler is available on
  this host to build one, so `Pointer`'s oracle-based path could not be used.
  Gestures were driven open loop from the measured Logitech 6.00 response
  curve, homing against the clamp corner at (0,5) and verifying each stage from
  the framebuffer. Absolute accuracy is about ±6 px per axis per gesture, which
  is enough for a menu title and an item row but is not the qualified facility.
- A non-bootable floppy left in drive A: stops the cold boot at the BIOS
  banner. Ejecting media before a hard reset resolved it. The two earlier
  resets in this session were affected; the final state was reached after
  ejecting.
- The installation screens are pointer-driven with `OK`/`CANCEL` buttons, and
  an `Esc` help dialog precedes the directory form.

## Compatibility matrix

States: **pass** means measured in this campaign or already qualified;
**reject** means measured refusal; **blocked** means the consumer or its path
could not be exercised; **untested** means not attempted.

| Dimension | Draw 3.05 | Text 3.05 | Express Publisher 1.00 | First Publisher 2.01 |
| --- | --- | --- | --- | --- |
| Structural validity (directory, descriptors, glyph index, 32–255, 1000 em) | pass | pass | pass | reject — different container |
| Native loading (face becomes available to the application) | pass | pass | **blocked** — needs registration | reject — no FF1 reader |
| Glyph rendering | pass | pass | **untested** | reject |
| Character mapping (byte to slot) | pass — measured slot table | pass | **untested** | not applicable |
| Advance widths | pass — nominal advances honoured | pass | **untested**; the installed database also stores a per-face table | not applicable |
| Style and variant metadata | bounded — the second profile is unverified; variant transforms unmeasured | untested | **bounded** — its own faces carry ten variants, and it selects by ID and name | not applicable |
| Application-specific restrictions | unused ID and distinct DOS filename | none measured beyond residency | registration in `SLVEFONT.DAT` through Font Install; COBB, DIXON and MARIN must remain | `FNT`/`WID`/`DIC` printer-font model only |

The two profile cells that changed state are Express Publisher's own faces
(now measured as both profiles) and First Publisher (now refuted rather than
deferred).

## Round-trip conversion between modern outlines and these profiles

The existing interchange already reports its own scope: outlines and nominal
advances survive FF1 → CFF → FF1, and the OEM probes matched all 191 mapped
nominal advances with merged-contour equality. This campaign adds two limits
that a "demonstrated application profile" round trip must state:

1. **Variant identity is not carried.** Every consumer here ships ten-descriptor
   fonts. The interchange emits one face; the other nine descriptors, their
   IDs, the percentage-like width words and the name suffixes are native
   metadata.
2. **Express Publisher's metrics cache is outside the format.** A face can be
   structurally perfect and still not be selectable, and the database it needs
   holds its own per-character table. A converter that produces only an FF1
   file does not produce an installable Express Publisher font.

The `deskmate-font compare` command makes the first gate explicit and refuses
to imply the rest:

```powershell
deskmate-font marker --family "FR07 Marker" --face-id 40 --output FR07BASE.FF1
deskmate-font compare FR07BASE.FF1 --target express-publisher-1.00
deskmate-font compare MASTER.FNT --target first-publisher-2.01
```

The candidate need not be a valid FF1 resource. `compare` reads a bounded
candidate of any container, so a First Publisher `FNT` library, a damaged FF1
file or an unrelated file produces a report instead of a parse error. The other
commands still require a strictly parsed FF1 resource. Each report keeps four
statements apart:

- `checks` are the measured reader's structural preconditions, each `pass`,
  `fail` or `unknown`. `glyph_outlines` decodes every glyph payload through the
  outline parser, so a malformed contour stream fails the comparison instead of
  passing on directory evidence alone.
- `structural` summarises `checks` only: `pass`,
  `pass-with-unmeasured-preconditions` or `fail`.
- `stages` names `registration`, `native_loading`, `glyph_rendering` and
  `measured_interoperability` separately and leaves each `unmeasured`, or
  `not-applicable` where the consumer has no such gate.
- `restrictions` lists what the consumer requires beyond the file itself.

On the base marker face the Express Publisher report passes every structural
check and returns `pass-with-unmeasured-preconditions`, naming the required
companion fonts, the registration step and the profile-evidence gap. Against
First Publisher the same file returns `fail` and names the container mismatch,
while a real `FNT` resource map returns a structural `pass` with every other
stage left unmeasured. No command in this set claims registration, loading or
rendering.

## Negative controls

- The Express Publisher list was captured with the same dialog, same session
  and same pointer before and after the files were staged: the installed four
  are unchanged.
- The staged files were re-hashed from the stopped image after the session and
  are byte-identical to the committed fixtures, so a difference in behaviour
  cannot be attributed to the application rewriting them.
- The font database files were re-hashed and are unchanged, so an absent entry
  is a real absence rather than a silent rewrite.
- First Publisher's refutation does not rest on one library: all five were
  parsed, and the whole distribution was searched for FF1 signatures.

## Correction after independent review

Pull request #256's first head (`378cb52`) passed the hosted workflows, but two
review findings were upheld against it. Both were in the comparison tool, not in
the native evidence:

1. `deskmate-font compare` parsed the candidate as FF1 before dispatching, so a
   First Publisher `FNT` file or a malformed FF1 file exited with a parser error
   instead of producing a compatibility report. `compare` now reads a bounded
   candidate (32 MiB) and passes the raw bytes to `compare_face`, while
   `inspect`, `validate`, `roundtrip`, `export` and `specimen` still parse
   strictly.
2. `compare_face` never validated glyph payloads, so mutating the first contour
   opcode of `fonts/fr07-marker-base.ff1` to `0xff` still produced a structurally
   compatible report. The new `glyph_outlines` check decodes every glyph through
   `parse_glyph_outline` and reports the first failure.

The former `verdict` key became `structural`, with
`pass-with-unmeasured-preconditions` as its strongest non-failing value, and a
separate `stages` map carries registration, native loading, glyph rendering and
measured interoperability. No single value now reads as an interoperability
claim. Regression coverage was added at both the API and CLI levels for a valid
FF1 fixture, the mutated fixture, a First Publisher resource map (including one
larger than the FF1 snapshot limit) and an unrelated container. The correction
reconciled with `origin/main` at `3dded51`, preserving the integrated fixtures,
manifests, research records and audit allowlists. A final integration
reconciliation against `origin/main` `128a730` resolved three append collisions
the same way and changed no comparison behaviour. No emulator was launched for
either round and no native result changed.

## What this campaign did not do

- No Express Publisher registration, so no publisher rendering, save or cold
  reopen is claimed (F31 loading through F33).
- No First Publisher launch this campaign; F35 and F36 are not applicable
  because the format does not match, not because they failed.
- The DeskMate Draw control was cited from its qualified campaign rather than
  repeated.
- No commercial font bytes, application files or installed trees are published.
  The report carries hashes of installed commercial resources as identities;
  the files stay private.
- Ten-descriptor marker faces were not generated; the style-metadata cell stays
  bounded.
- The `SLVEFONT.DAT` record layout is described only to the extent needed to
  show that it is a per-face database; field semantics and units remain open.

## Continuation

1. Re-run the Installation Program with Disk 1 and Disk 3 mounted so it reaches
   the font-installation call, then repeat F31 to F33 with the base marker
   face. The installer's own "Install Atech FastFont" option is the lever.
2. Add a second marker face in the extended profile and repeat, to settle the
   profile cell for Express Publisher.
3. Generate a ten-descriptor marker replacement to test whether Express
   Publisher's Typeface list shows style variants and whether it reads the
   descriptor IDs rather than the names.
4. Establish the `SLVEFONT.DAT` record fields, especially whether the +0x2c
   table overrides or mirrors the FF1 advance words, by installing one face
   whose advances differ from its cache entry.
5. Only after a registration is measured, decide whether a converter should
   emit an Express Publisher installation bundle rather than a bare FF1.
