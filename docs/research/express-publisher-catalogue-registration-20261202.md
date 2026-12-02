# Express Publisher catalogue membership and application-level typeface qualification (FR-07C)

Campaign `freebuff/express-publisher-font-registration-testing`, 2026-12-02,
based on integrated revision `cdca13d`. This record continues
[FR-07B](express-publisher-font-registration-20261201.md) and the continuation
it left open in
[FR-07](format-readiness/campaigns/07-ff1-cross-application.md). It keeps
FR-07B's six states apart — registration, installer visibility, application
visibility, rendering, metrics consumption and document persistence — and
reports each one separately, because the campaign observed registration,
installer visibility, application visibility and text persistence for the
shipped control face, did not establish rendering, and reached neither of the
last two for any project-built face.

The campaign reached three results and stopped at a fourth:

1. **Repair, then qualify.** The guest's mouse preflight failed exactly as
   FR-07B recorded, and the repair contradicted one FR-07B statement: `C:\DOS`
   *does* hold `MOUSE.COM` and `MOUSE.SYS`. After loading the driver and
   verifying it cold, Express Publisher's pointer-driven menus became usable.
2. **The shipped face reaches the application's list.** Reproducing the
   `DINGBAT2` registration changed `SLVEFONT.DAT` byte-identically to FR-07B,
   and the application's own Choose Font list then offered the new face. A page
   typed in the editor saved and reopened cold with its text intact. Which
   face the application applied to that line is **not established**: §2 records
   why the earlier "boxed glyphs" reading does not survive the retained
   frames.
3. **The catalogue, not the font file, decides what an entry is.** With vendor
   `DINGBAT2.FF1` bytes copied to `MEMO.FF1` in a clone where Dingbat2 was not
   registered, the installer offered a sixth face named **Memo** — the
   catalogue record for that filename, not the identity inside the file — and
   installing it wrote **Memo's** master record (ID 2749), not Dingbat2's
   (ID 185).
4. **A project-built face still does not register**, so metrics consumption and
   a rendered synthetic face remain unmeasured. Phase C and Phase D were not
   performed; §7 gives the procedure and the exact place to resume.

## Summary

| Question | Answer | Basis |
| --- | --- | --- |
| Was the guest pointer qualified after a cold boot? | **Yes, after repair.** The clone booted with no `INT 33h` handler; appending `DEVICE=C:\DOS\MOUSE.SYS` and rebooting produced the Logitech 6.00 banner, a resident segment, live motion and working button counters. | F49, cold-boot and `MDIAG` captures |
| Does the repair contradict FR-07B? | **Yes, on one point.** FR-07B recorded that no `MOUSE` file exists in `C:\DOS`; that directory holds `MOUSE.COM` (34,295 bytes) and `MOUSE.SYS` (34,499 bytes). Its other claim — `CONFIG.SYS` loaded no driver — was correct. | Directory listing of the clone, F49 |
| Does a registered face appear in the application's own Choose Font list? | **Yes.** Before registration the list held Cobb, Dixon, Marin and Springer; after it held those four plus Dingbat2. | F51 and F52, application captures |
| Does the application render with it? | **Not established.** The Choose Font selection bar stayed on Marin in both post-registration dialogs, and the two frames that read as boxed show the line white-on-black inside a selection band. The apply step's own receipt records that the application action was not observed. | F53 |
| Does the document keep the text? | **Yes.** Saved as `UNTITLED.EPD` (3,260 bytes), extracted, then cold-reopened with the line intact. | F54 and F55 |
| Does the document keep the face? | **Not observed.** The cold-reopened page drew the same line in the default face. Whether the file stored no face reference or the load fell back is not resolved; the `.EPD` face field is unidentified. | F55 |
| Does a catalogue filename with absent content behave like the catalogued face? | **Yes, for listing and for the record written.** `MEMO.FF1` (Dingbat2 bytes, identity 185) was offered as **Memo** and installing it wrote Memo's master record. | F57 and F58 |
| Is the "Unsupported fonts were found and ignored" notice a per-file verdict? | **No.** The same run that reported it offered and installed **Memo**, so the notice and the list are different judgments. | F57 |
| Was a project-built face registered? | **No.** Unchanged from FR-07B; the marker faces were not retried in this campaign. | §7 |
| Were metrics consumption and a rendered synthetic face measured? | **No.** No project-built face registered, so neither could be observed. | Phases C and D not performed |

## Custody and sessions

The campaign ran under the concurrent emulator facility's reservation model
([emulator resource ownership](emulator-resource-ownership.md)) with its own
campaign record, controller and reservation, on port `8786`. The running
Telecommunications campaign on ports `8801` and `8802` was never touched, and
only one instance of the three-instance allowance was held at a time.

The writable image was a private clone of the Application Library 002 stopped
disk (`9440921726a875b2eef9abc0409396e93d700f33c6df3cc6e53eb8b25f44260d`),
which already carries Express Publisher installed with four registered faces
and Dingbat2 unregistered. Every session here ran that clone; the sealed
baseline was never launched.

| Session | Emulated ms | Work | Stopped-image evidence |
| --- | --- | --- | --- |
| 1 | ~500,000 | F49-F50: preflight, `CONFIG.SYS` repair, cold-boot verification, pointer qualification | `base-repaired-1.img` `8841225d…` |
| 2 | ~390,000 | F51-F52: Choose Font before, installer reproduction, `DINGBAT2` registration, Choose Font after | `stageA-registered.img` `63a49a23…` |
| 3 | ~380,000 | F53-F54: attempt the face apply, Save as, exit | `final-express.img` `6c82f2e8…` |
| 4 | ~60,000 | F55: cold reopen of the saved document | unchanged |
| 5 | ~420,000 | F56-F58: stage `MEMO.FF1`, installer lists, install Memo | `phaseB-memo.img` |

All control went through the authenticated loopback socket with the machine
held and advanced in 1,000 ms quanta. Two sessions in visible mode ended
unexplained: the emulator exited with no Windows Application Error event and no
error in `startup.log`, and the first exit truncated `SLVEFONT.DAT` to zero
bytes mid-write. That truncated image and its exit receipt are preserved
privately. Every later session ran `--mode headless` and stayed up. **A
truncated database from an unexplained exit is a hazard for any campaign that
writes measured evidence through this emulator**; keep an image copy before
every write step (as session 2's clone did) rather than trusting the process to
survive.

## 1. Mouse preflight and repair (F49)

The clone failed mouse readiness exactly as FR-07B left it: `MDIAG` reported
`no mouse driver installed (INT 33h absent)`, `CONFIG.SYS` carried only the two
`FILES=` lines, and pointer motion changed no pixels.

One FR-07B statement did not survive inspection. FR-07B recorded that "neither
`C:\DOS` nor `C:\DESKMATE` holds a `MOUSE` file". `C:\DOS` holds both:

| File | Bytes |
| --- | --- |
| `C:\DOS\MOUSE.COM` | 34,295 |
| `C:\DOS\MOUSE.SYS` | 34,499 |

The repair therefore used media already in the installation, not a new
acquisition: `DEVICE=C:\DOS\MOUSE.SYS` appended to `CONFIG.SYS`, keeping both
`FILES=` lines, giving a 45-byte file. The driver is Logitech Mouse 6.00, the
same driver the pointer facility was qualified on, so no new driver identity
entered the experiment.

Cold-boot verification, after a hard reset rather than the typed load:

| Observation | Value |
| --- | --- |
| Boot banner | `Mouse Driver - Release 6.00  Device Version` |
| Resident size | 15,264 bytes |
| Largest program | 562.0 K |
| `MDIAG` resident segment | `133E` |
| Motion | x 320 → 408 (48 units), y 96 → 128 (32 units) for a 48/32-unit request |
| Button counters | press and release each incremented once |
| Express Publisher | still starts after the change |

Pointer qualification then reproduced the published response curve exactly —
requested/observed 4→2, 8→10, 16→26, 24→42, 32→58, 48→90, 64→122 — on both
axes, so the accelerated, accelerated-clamped curve FR-07B's runbook records
is what this clone produces, and absolute coordinates are usable.

The repaired derivative is kept as `base-repaired-1.img`
(`8841225d71e60b98bb1dd8dc2cd361fb6c78cbdbf206eda0679f21e369a2e4a6`) with
its parent recorded above. The sealed baseline was not modified.

## 2. Phase A — the shipped control face in the application (F50-F55)

### Installer-level reproduction (F51)

The same procedure FR-07B measured was reproduced unchanged on the repaired
clone: Available Fonts listed five faces, Installed Fonts listed the four
`SLVEFONT.DAT` records, and the run reported *Unsupported fonts were found and
ignored*. Registering `DINGBAT2` grew `SLVEFONT.DAT` from 4,324 to 5,405 bytes,
SHA-256 `cc2bd238767b5378170d761892d9318892c58079216ff44b75e2be7fa5418ad7` —
**byte-identical to FR-07B's result** — and `MSTRFONT.DAT` stayed at 257,278
bytes, `2a9bdec2…`. The replication is what makes the rest of this campaign
comparable to FR-07B's.

### Application-level visibility (F52)

Express Publisher's own Choose Font list, opened from the Text menu with the
pointer:

| State | Faces offered | Count |
| --- | --- | --- |
| Before registration | Cobb, Dixon, Marin, Springer | 4 |
| After registration | Cobb, **Dingbat2**, Dixon, Marin, Springer | 5 |

This is the state FR-07B could not measure. The application's list is not the
installer's list: the installer's Installed set is the `SLVEFONT` records, and
the application's list matched it here, but the two surfaces are read by
different code paths and this campaign treats them as separate observations
that happened to agree.

### Rendering (F53) — withdrawn

This section originally read that choosing Dingbat2 from the fifth row of the
list re-rendered the line in the face's boxed and bordered glyph shapes.
Neither half of that survives the retained evidence.

**The row was not the fifth.** The list is name-sorted, so after registration
it holds Cobb, Dingbat2, Dixon, Marin and Springer: Dingbat2 is the second row
and Springer the fifth. Both apply steps clicked y≈197, and the framebuffer
taken straight after that click shows the pointer resting on the Dingbat2 row.
The procedure therefore named the right entry; "fifth row" was a description
error and not a different face.

**The applied face is not established.** In that same frame the dialog's
selection bar is still on Marin, exactly where it sat in the unregistered
control, so the click reached the row but the list's own selection did not
visibly move. The step's receipt records the click and then
`"detail": "endpoint reached; application action is not observed"`: the
campaign's own instrument never witnessed what the application did with it.

**What followed OK is not a glyph substitution.** Three runs of this step
produced two different text letterforms, and in the two frames that look boxed
the line is drawn white on black inside a band spanning the selected text.
Those two frames' ink bitmaps occupy the same 234×20 extent with the same
3,226 pixels — that is the text-selection highlight this record originally
read as "boxed and bordered glyph shapes", not dingbat glyphs. Face identity
is not inferred from glyph appearance here.

Rendering is therefore **not established**, and no claim is made that the
application drew Dingbat2 on the page. F52 stands on its own: the application's
list gained the registered face. A face can be listed and not draw, and this
campaign did not establish the second.

### Document persistence (F54-F55)

The Save path needed one correction. The File menu's rows sit lower than the
coordinates inherited from earlier campaigns: `Save` is the row at y≈199 and
`Save as...` at y≈218, so a click aimed between them activates `Save`, which on
an untitled page produced no visible result and no file. Using `Save as...` and
then the dialog's OK at (380,353) wrote the page:

| Observation | Value |
| --- | --- |
| File | `C:\EXPRESS\DOCS\UNTITLED.EPD` |
| Bytes | 3,260 |
| SHA-256 | `f01a9c684e9d06a0fa9ea19e861df5299b7a6ea2171a8851e77c876ad1719533` |
| Stored text | `FR07C DINGBAT` at offset 3038, followed by a `TEXT FRAM…` object tag |
| Cold reopen | `EPDM DOCS\UNTITLED.EPD`; title `EP - DOCS\UNTITLED.EPD`; frame and line present |

The reopen shows the text but **not** the face: the same line is drawn in the
default face. Three readings fit and this campaign did not separate them: the
save path did not store a face reference for a selection-applied change; the
document stores one that the load path failed to resolve; or the file stores
the face and the reopened editor drew a fallback for a reason this campaign did
not vary. The `.EPD` face field is unidentified, so no claim beyond the
observation is made. Persistence of the **text** is established; persistence of
the **face assignment** is not.

## 3. Phase B — catalogue membership (F56-F58)

The FR-07B continuation proposed one single-factor probe: copy `DINGBAT2.FF1`
to `MEMO.FF1`, the filename of a master catalogue record whose file is absent
(Memo, record 5, ID 2749), in a clone where Dingbat2 is **not** registered.
That holds the FF1 bytes and their embedded identity constant and varies only
the filename.

Both sides of this probe were measured.

| Control | Files in `C:\EXPRESS\FONT` | Available Fonts | Installed Fonts |
| --- | --- | --- | --- |
| FR-07B baseline (F42) | five vendor faces plus two project-built faces | Cobb, Dingbat2, Dixon, Marin, Springer | Cobb, Dixon, Marin, Springer |
| This campaign (F57) | the five vendor faces plus `MEMO.FF1` (105,653 bytes, a copy of `DINGBAT2.FF1`) | Cobb, Dingbat2, Dixon, Marin, **Memo**, Springer | Cobb, Dixon, Marin, Springer |

Adding one file added exactly one entry, and the entry is named **Memo** — the
catalogue record that the *filename* addresses — not **Dingbat2**, which is the
identity inside the file. The classifier therefore does not take an entry's
name from the FF1.

This does **not** settle F44. FR-07B's duplicate test copied `DINGBAT2.FF1` to
`MYFACE.FF1`, a filename no master record addresses; this campaign copied the
same bytes to `MEMO.FF1`, a filename record 5 does address. The two probes
differ in catalogue membership, and the two campaigns also differ in previous
registration state — Dingbat2 was installed in FR-07B and absent here — so this
result does not isolate which of those factors kept F44's copy off the list.
F44's rejection cause stays unresolved.

### The notice is not a per-file verdict (F57)

The run reported *Unsupported fonts were found and ignored* **and** offered
and installed Memo. FR-07B treated that notice as the installer's refusal of
the project-built faces. This campaign shows the notice can appear while an
entry is accepted, so it cannot be read as a per-file judgment. What was
unsupported in this run is unidentified: the only file that differed from the
vendor set was `MEMO.FF1`, and the five vendor faces were byte-unchanged. The
notice may refer to a file that is also offered, to a structural complaint
about the copy, or to something else in the directory. FR-07B's negative
finding stands — its marker faces were never listed, which is the direct
observation — but the notice that accompanied it is weaker evidence than it
appeared to be.

### What registration writes when the filename and the file disagree (F58)

Installing the offered **Memo** entry grew `SLVEFONT.DAT` from 4,324 to 5,405
bytes (`2e88e0b1…`), the same 1,081-byte growth as the Dingbat2 control, and
the new record is a byte-identical copy of a master record:

| Slave record | Name | Equals master record | Master identity |
| --- | --- | --- | --- |
| 0 | Cobb | 0 | — |
| 1 | Dixon | 2 | — |
| 2 | Marin | 3 | — |
| 3 | **Memo** | **5** | **ID 2749** |
| 4 | Springer | 45 | — |

The record written is the one the *selected name* addresses — Memo, ID 2749 —
not the record whose identity the FF1 carries, Dingbat2, ID 185. Combined with
F57, the registration path is name-addressed end to end for this probe: the
filename decides which catalogue record is offered, that record decides the
name shown, and the same record is what installation copies into the slave
database.

This is the answer FR-07B's continuation asked for, and it is bounded the same
way. One factor was varied — the filename — while the FF1 bytes stayed
vendor-identical and structurally valid. It does **not** show that a
project-built FF1 would be accepted under a catalogue filename: content
validity was never varied in this direction, and FR-07B's markers were refused
under their own names with their own bytes. It does show that the identity
inside an FF1 neither names an entry nor selects the record it installs.

## 4. Phases C and D — not performed

Phase C required a project-generated marker face to register through the
native procedure. FR-07B refused both marker faces in every trial, this
campaign did not retry them, and no catalogue change was attempted: fabricating
a `MSTRFONT.DAT` record for a project face remains out of scope because it
would test a hand-built database rather than the application's registration.

Because no synthetic face became available, Phase D's two measurements were not
attempted: there is no marker to render and no face whose metrics field could
be varied to separate catalogue-supplied from FF1-supplied advances. They are
recorded as **not performed**, not as failures, and §7 states where they
resume.

## 5. The six states, kept apart

| State | Dingbat2 (shipped control) | Project-built marker face |
| --- | --- | --- |
| Registration | **observed** (F51), byte-identical to FR-07B | **not observed** |
| Installer visibility | **observed** (F51): Available and Installed | **not observed** |
| Application visibility | **observed** (F52): Choose Font 4 → 5 | **not observed** |
| Rendering | **not established** (F53): applied face unresolved | **not observed** |
| Document persistence | **text yes, face not observed** (F54-F55) | **not observed** |
| Metrics consumption | **not measured** | **not measured** |

The catalogue result of Phase B belongs to none of these six: it is a statement
about how a name addresses a record, measured on vendor bytes.

## 6. Experiment matrix

Cells continue FR-07B's F40-F48.

| ID | Operation | Outcome |
| --- | --- | --- |
| F49 | Mouse preflight, repair, cold-boot verification, pointer qualification | **done**: driver absent, `C:\DOS` holds the driver files, `CONFIG.SYS` repaired, banner and motion verified cold, curve reproduced |
| F50 | Reproduce the installer on the repaired clone | **done**: Available 5, Installed 4, notice as FR-07B recorded |
| F51 | Register the shipped `DINGBAT2` | **done**: `SLVEFONT` 4,324 → 5,405, `cc2bd238…`, identical to FR-07B; `MSTRFONT` unchanged |
| F52 | Read Express Publisher's own Choose Font list | **done**: 4 faces before, 5 after, Dingbat2 added in alphabetical position |
| F53 | Apply the face at the Dingbat2 row to a typed line | **not established**: the click reached the row, the list selection stayed on Marin, no frame shows a glyph substitution |
| F54 | Save the page through `Save as...` | **done**: `UNTITLED.EPD`, 3,260 bytes, `f01a9c68…` |
| F55 | Cold reopen the saved page | **done**: text present, face drawn as default |
| F56 | Copy `DINGBAT2.FF1` to `MEMO.FF1` in an unregistered clone | **done**: 105,653 bytes staged, `DIR` confirms |
| F57 | Read the installer lists with `MEMO.FF1` present | **done**: sixth entry **Memo**; notice also appeared |
| F58 | Install the **Memo** entry | **done**: `SLVEFONT` 5 records, new record equals master 5 (ID 2749) |
| C59 | Register a project-generated marker face | **not performed**; no catalogue change attempted |
| D60 | Render marker text and compare outlines | **not performed**: no synthetic face available |
| D61 | Vary one metrics field to attribute advances | **not performed**, same reason |

## 7. Procedure to resume at Phase C

Everything needed is pinned: the clone lineage, the installer geometry, the
list coordinates and the record comparison.

1. **Start from a clean clone** of `base-repaired-1.img`
   (`8841225d…`) — path repair already verified cold — and confirm `SLVEFONT.DAT`
   is 4,324 bytes before staging anything.
2. **Build the marker candidate** with the project tool:
   `python -m deskmate_formats.font_cli marker --face-id <id>` from the
   repository checkout, and record size and SHA-256.
3. **Stage it as a catalogue filename** — `MEMO.FF1` for record 5 (ID 2749) —
   because F57 and F58 show that the filename, not the file, decides the entry
   name and the record written. Copy it into the guest with
   `COPY FONT\<source> FONT\MEMO.FF1` so no host image writer is involved.
4. **Run the installer**: `CD \EXPRESS`, `INSTPDM`, dismiss the information
   popup with `Enter`, click **Install Atech FastFont** once at (335,241) —
   twice cancels itself — press OK at (208,375), answer YES with `Enter`,
   acknowledge the instruction page with `Enter`, dismiss the unsupported-fonts
   notice at (320,297), then read Select Fonts. Available rows sit at y≈159,
   178, 197, 215, 234, 253; INSTALL is at (240,421) and CANCEL at (432,383).
5. **Distinguish listing from registration from rendering**, in that order:
   the list is F57's surface, the `SLVEFONT` growth is F58's, and only the
   application's Choose Font and the page show the other two.
6. **Read the record written before drawing conclusions.** Compare each slave
   record against the 1,081-byte master records byte for byte; a growth of
   1,081 bytes with a master match is a record copy, and a growth of any other
   size would be something this project has not seen.
7. **For Phase D**, hold everything else constant and vary one metrics field
   between two otherwise identical marker candidates, install each in its own
   clone, and compare advances in the rendered text. Do not treat a listing as
   evidence that a face draws.

Operational notes for the next session, all observed here:

- **Always release after a shutdown.** A stopped instance still owns its
  leases, so the next `reserve` fails with `LeaseConflict` naming the machine,
  token, config, port and evidence paths until `release` runs.
- **`launch` needs `--registry`.** Without it the CLI raises
  `TypeError: ... not 'NoneType'` at `Path(registry_dir)` *after* marking the
  instance `starting`, which strands it until an attested release. This is a
  defect in the laboratory launcher, reported as a separately scoped
  infrastructure issue; no laboratory infrastructure is changed by this
  campaign.
- **Remove a stale `automation.token`** from the machine directory after the
  previous process is proven gone, or the launcher refuses with "token already
  exists".
- **Prefer `--mode headless`** for long sessions: two visible sessions ended
  unexplained here, and one truncated a database mid-write.
- **Leave a copy of the image before any step that writes measured state**, so
  a crash cannot take the evidence with it.
- Save-path coordinates: `Save` is the File menu row at y≈199, `Save as...` at
  y≈218; the dialog's OK is at (380,353).

## 8. Publication boundaries

Everything published from this campaign is derived from synthetic page content
or is an ordinary application screenshot. The saved document
`fr07c-saved-page.epd` contains the text `FR07C DINGBAT` and Express
Publisher's own object framing; the committed bytes contain no face name, no
`FF1`, `MSTRFONT` or `SLVEFONT` reference and no embedded outline, so it
carries **no** font data, no licensed artwork and no personal information, and
it is a native save of a document this campaign typed. Because which face the
application applied to that line is not established, it is published as a
synthetic specimen of the stored text with its hash, not as a rendering
specimen.

The three site captures are ordinary framebuffer captures of Express Publisher
1.00 and its Font Install dialog, showing this campaign's own synthetic page
text and the vendor faces' names. They carry the historical-UI rights note and
do not redistribute software, fonts or manuals.

Not published, and staying private: the guest images and their hashes as files,
the `MSTRFONT.DAT`/`SLVEFONT.DAT` copies, the FF1 files, the emulator exit
receipts, the session scripts and the raw captures beyond the three selected
exemplars.

## 9. Verification

- `SLVEFONT.DAT` and `MSTRFONT.DAT` were read from stopped images, never from a
  running guest; every record comparison is byte-for-byte over 1,081-byte
  records, not a field interpretation.
- The saved document was extracted from the stopped image, hashed, and its
  stored text located at a fixed offset before the cold reopen.
- The published `.EPD` fixture is the exact extracted bytes and is checked
  against the manifest hash by the repository audit.
- The three published captures are unretouched PNGs from the campaign's frame
  store, each with its own SHA-256 in the site manifest.
- The packaged audit (`src/deskmate_formats/supervisor/repository_audit.py`)
  and `tools/audit_repository.py` are byte-identical, checked in the checkout
  and after a fresh wheel install rather than from the source tree.
- `python tools/audit_repository.py` and `reuse lint` were run before handoff;
  results are recorded in the pull request.
