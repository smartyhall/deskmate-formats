# FR-07: FF1 font acceptance across publishing applications

Status: **proposed, not authorized**. Planning document only.

Matrix campaign: `fr07-ff1-cross-application`. Readiness rows:
`fonts.ff1`, `express-publisher.epd.100`, `first-publisher.pub.201`.

## Objective and scope

Determine whether a font resource built by the project's qualified FF1 writer
is accepted by Express Publisher and First Publisher, and whether their font
files are the same profile. Deliver a cross-application acceptance statement
and, where accepted, one verified installation procedure.

Out of scope: drawing new typefaces, publishing commercial font bytes, and
changing the FF1 writer's core profile.

## Existing evidence

- [Typography laboratory](../../typography-lab-20261119.md): lossless
  native resource model, 672 glyph records, portable commands, modern outline
  interchange, native installation and byte map.
- [Draw II checkpoint](../../draw-ii-20261119.md): FF1 outlines and
  shared rendering.
- [Draw font references](../../draw-fonts-20261119.md).
- First Publisher: five FONT resource maps with 159 references
  ([catalog](../../../ecosystem/catalog.json)).
- Express Publisher: extra faces installed; a shared-mode installer offers a
  `DMFONT.RES` upgrade
  ([application record](../../../ecosystem/application-library-express-publisher.md)).
- Source: `src/deskmate_formats/ff1.py`, `ff1_interchange.py`,
  `font_resources.py`, `deskmate-font`.
- Native acceptance already qualified in Draw/Text.

## Unresolved questions

1. Does Express Publisher accept a project-built FF1 through the same install
   path the original uses?
2. Are its existing faces the measured FF1 profile or a variant?
3. Are First Publisher `FNT` files the same profile, a compressed container, or
   a different resource?
4. Does a generated face survive a cold start and render in a native document?
5. Does the application rewrite or reject unsupported glyphs?

## Required environment and media

- Guest with Express Publisher 1.00 (installed, launched, clean `SYNTH02.EPD`
  saved and cold-reopened) and with First Publisher 2.01 media available.
- A disposable clone per application; the sealed baselines are read-only.
- The project's own synthetic face, not a copied commercial face.

## Private evidence locators

Express Publisher and First Publisher media, installed trees and baselines are
private; public descriptions are in the ecosystem pages.

## Controlled specimen matrix

| ID | Application | Operation | Changed variable |
| --- | --- | --- | --- |
| F30 | Draw (control) | Install the published synthetic face and render one line | none (known-good) |
| F31 | Express Publisher | Copy the same face into the application font area and launch | install path |
| F32 | Express Publisher | Select the face in a document and save | selection |
| F33 | Express Publisher | Cold start and reopen the document | persistence |
| F34 | First Publisher | Identify the installed `FNT` files offline | none (offline) |
| F35 | First Publisher | Install the synthetic face if the format matches | install path |
| F36 | First Publisher | Create one publication using the face | rendering |
| F37 | both | Open a document using a face that the application cannot accept | rejection |

## Native interaction procedures

- Draw installation is already qualified in the typography report; reproduce
  it as the control.
- Express Publisher requires `FILES=20` as the first `CONFIG.SYS` statement and
  a pointer facility for some dialogs; the `.EPD` save path is qualified.
- First Publisher has only been launched; its font-install path is **not
  established**. F34 is offline; F35 begins with a label-capture qualification
  step.

Do not infer a font-install menu from Express Publisher or from the manual.
Record the observed path.

## Expected evidence artifacts

- The exact generated FF1 file and hash.
- A framebuffer capture of the rendered face in each accepting application.
- A cold-start receipt and reopened document hash.
- An offline comparison table of Express/First Publisher font headers against
  the FF1 directory.

## Binary comparison strategy

1. Compare the generated face with the native reference face that Draw already
   accepts.
2. Compare Express Publisher's installed faces with the FF1 header layout
   before attempting an install.
3. For First Publisher, compare `FNT` members with FF1 before installation; a
   structural mismatch ends F35 early.
4. After F32/F36, re-hash the application's font files to detect rewriting.

## Static analysis targets

None required. A bounded string search for font-install dialogs in the
First Publisher module is allowed if the UI path cannot be found.

## Native utilities

`FONTMOVE` (First Publisher) describes HP soft-font conversion; it is not an
FF1 tool and is out of scope.

## Portable implementation and test goals

- A `deskmate-font` subcommand that compares a candidate face with a stated
  target application profile, without modifying the source.
- Tests on synthetic faces only.
- No new font format support without a measured acceptance.

## Success criteria

- F30 confirms the control.
- F31–F33 establish Express Publisher acceptance and persistence, or the exact
  rejection.
- F34 establishes whether First Publisher `FNT` is the FF1 profile.
- If it is, F35–F36 establish acceptance and rendering.

## Negative controls

- F30 control run.
- F37 rejection case with an unsupported glyph or face.
- Cold start without the face installed, to separate cache effects.
- A byte-identical copy of the generated face, to detect application rewriting.

## Failure and stopping conditions

Stop on: an unlabelled install utility; a prompt to overwrite a commercial font
face; a launch failure caused by `CONFIG.SYS`; or any rewriting that destroys
the generated file. Do not replace an original application font file.

## Publication and licensing

Publish only the project's synthetic face and documentary screenshots with
fictional text. Do not publish Express Publisher or First Publisher font bytes,
installed trees or media. The Tandy instrument/font grants do not cover
third-party publishing fonts.

## Resource ownership and isolation

One exclusive guest at a time; the two applications may use separate disposable
clones but must not share an installed tree. Offline header comparison can run
in parallel. Releasing the guest requires recording its stopped state.

## Deliverables

1. Native report with F30–F37 outcomes.
2. The generated synthetic face and hashes.
3. A cross-application acceptance table.
4. An updated `fonts.ff1` cross-version readiness statement.

## Continuation status

FR-07B measured the installer and stopped there; its continuation named three
open items. [FR-07C](../../express-publisher-catalogue-registration-20261202.md)
(2026-12-02) closed the second and made progress on the first:

- **Pointer prerequisite — closed.** The clone's missing mouse driver was
  repaired from `C:\DOS\MOUSE.SYS`, verified after a cold boot, and qualified
  against the documented response curve. Express Publisher's own menus became
  reachable, which is what unblocked the application-level measurements.
- **Catalogue probe — measured, with a sharper answer than expected.** With
  vendor `DINGBAT2.FF1` bytes under the `MEMO.FF1` filename, the installer
  offered the catalogue's name for that filename (**Memo**) rather than the
  file's embedded identity, and installing it wrote Memo's master record. The
  filename addresses the record end to end; the FF1's identity does neither.
  Content validity was not varied, so a project-built face is still untested in
  this direction.
- **A genuinely new face — still open.** No project-built face registered, so
  metrics consumption and a rendered synthetic face remain unmeasured. Phase C
  and Phase D of FR-07C state the exact resume point.

F30-F33's acceptance and persistence results are therefore unchanged for
project-built faces; what changed is that application visibility and text
persistence are now observed for a shipped face, that the face applied to the
saved line is not established rather than observed, and that the
`Unsupported fonts were found and ignored` notice is shown not to be a per-file
verdict.
