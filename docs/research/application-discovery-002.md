# Application discovery 002 — representative desktops and native visual evidence

Campaign `application-discovery-002` built three disposable reconstruction environments on
clones of the qualified application baselines, captured native framebuffer evidence from
them, and recorded where the evidence does not support the role it was meant to illustrate.
It is an evidence campaign, not another installation campaign: nothing new was installed
from vendor media, and no application was registered with the Desktop.

Status: **one of the three requested desktop roles is demonstrated well enough to replace a
site placeholder; the other two have application-level evidence and explicit blockers.**
The three environments are preserved as stopped private guests for later video work.

## Identities

| Item | Value |
| --- | --- |
| Campaign | `application-discovery-002` |
| Producer | Freebuff, native desktop agent |
| Base commit | `00884e3` (merged PR #237) |
| Campaign branch | `freebuff/application-discovery-002` |
| Worktree | `.worktrees/application-discovery-002` of the primary checkout |
| Emulator | `86Box.exe`, 86Box 7.0, automation protocol 1, unchanged production build |
| Executable SHA-256 | `e7e1244588ea721aa239564a43fa2636611ae965ea8431672fdc06d8c12c280d` |
| Machine profile | Tandy 1000 RSX, i386SX 25 MHz, 4096 KiB, internal video 640×480, DOS 5.00 |
| Operation | Socket only, headless (Qt offscreen), loopback ports 8765, 8766, 8767 |
| Host input | None. No host mouse or keyboard event, no display click, no window focus change |
| Campaign date | 2026-11-29 |

Three clones were created, one per role. Each clone's disk was hashed at creation and again
after the last session:

| Role | Campaign machine | Parent baseline | Parent disk SHA-256 | Stopped disk SHA-256 |
| --- | --- | --- | --- | --- |
| Family and home | `appd002-host-smoke` | `applib-001-host` | `cd530f8f…b32e41` | `6718863096586481a6a992068a314ff3e2ee412a337ae0f276459b19dfd33c9f` |
| Small business | `appd002-business` | `applib-001-lotus` | `fa626de1…0728c9a` | `fa626de115c9701df774b16a9cfe294ca1b8671a77ed1d94538af52a50728c9a` (unchanged) |
| Desktop publishing | `appd002-publishing` | `applib-002-express` | `a61e66ee…8c41448` | `64f36edcfc6eccb70d91bb2cc48a36b1b1b39b6a2e30074d29774816bb103120` |

The business disk is byte-identical to its baseline: the spreadsheet session ended without a
save, so that environment is the qualified baseline plus a session observation, not a
modified environment.

## Environment 1 — family and home computing (demonstrated)

| Item | Value |
| --- | --- |
| DeskMate | 03.05.00, nine-disk TVDog lineage, installed in `C:\DESKMATE` |
| Launch | `DESK` from `C:\DESKMATE` after loading the `MOUSE` driver |
| Clock | Set at the DOS prompt to 14 November 1992 |
| Documents | `LETTER.DOC`, `RECIPE.DOC`, `SCHOOL.DOC`, all fictional ASCII text |
| Document origin | Floppy image `family-docs.img`, 737,280 bytes, SHA-256 `a0b51d3f52850adf15699becbf45f19959e2aac46aac555c154423fb06038c16`, copied with `COPY A:*.*` |

Qualification of the four required actions:

| Action | Result | Capture |
| --- | --- | --- |
| Launch the desktop | Observed at 640×480 with four documents listed | `01-family-desktop` |
| Open a document in Text | `Text - LETTER.DOC`, ASCII mode, letter rendered | `03-letter` |
| Return to the desktop | Escape closes Text; the Desktop returns with the file list intact | `05-desktop-return` |
| Cold reopen after a full reboot | Desktop relaunched, `LETTER.DOC` reopened from the file list | `12-cold-boot`, `17-school-reopen` |

Two deliberate limits are recorded. First, the documents were **not** typed inside DeskMate
Text. Character keys did not reach the bundled Desktop's editors through this socket path
(see [Input delivery](#input-delivery-observations)), so the text was generated for this
campaign as ASCII at the host and copied in on a disk, the way a 1992 owner would have moved
text between machines. Second, the guest contains Tandy's bundled components only; no
third-party application is present, because a family machine that bundled DeskMate needs
none, and adding one would have required an unqualified registration.

## Environment 2 — small-business productivity (blocked at desktop level)

| Item | Value |
| --- | --- |
| DeskMate | 03.05.00 host plus Lotus Spreadsheet 1.0 in `C:\LOTUS-DM` |
| Launch | `lotus-dm` from `C:\LOTUS-DM` (the qualified path; Desktop start was never qualified) |
| Clock | 14 November 1992 |
| Captures | `business/01-lotus-launch`, `business/02-lotus-file-menu`, `business/07-ledger-labels` |

What worked: the module started at 640×480 with its own menus (File, Edit, Worksheet, Range,
Graph, Data) and accepted typed characters in cells. What did not:

- File → `Open…` could not be reached. The menu responded to neither arrow keys nor Enter,
  and the saved workbook `SYNTH001.WK1` from Application Library 001 therefore stayed closed.
- Cell navigation did not behave as the earlier campaign recorded. Consecutive entries
  accumulated in `A1` rather than advancing down the column, and the module raised
  `Invalid formula.`
- No document was saved, which the unchanged disk hash confirms.

The blocker is therefore not availability of software but **input delivery to this module's
menu and cell-navigation paths in this session**. The role's desktop-level requirement — a
Desktop with a registered business application — remains unmet because the registration
procedure is unqualified. The environment stays a qualified application session, and the
"Small business workstation" placeholder is retained.

## Environment 3 — desktop publishing and creative work (application-level evidence)

| Item | Value |
| --- | --- |
| Product | Express Publisher 1.00 with its bundled DeskMate runtime 03.05.00 |
| Launch | `EPDM` from `C:\EXPRESS` |
| Clock | 14 November 1992 |
| Capture | `publishing/03-express-workspace` |

`EPDM` started the page workspace at 640×480 with Express Publisher's own menus (File, Edit,
Text, Page, Object, Options), its tool palette, a ruler, the `Text Mode` indicator, and page
counter, with `EP - UNTITLED.EPD` in the title bar. This confirms the bundled-runtime
distinction in [the icon inventory](../ecosystem/application-library.md#native-icons-and-launcher-representations): the product
supplies its own desktop rather than appearing inside `C:\DESKMATE`.

It is not, however, a populated creative desktop. The runtime exposes a single page
workspace, not a Desktop with a document library, and the earlier campaign's saved
`SYNTH02.EPD` was not reopened in this session. The "Desktop publishing workstation"
placeholder is retained; the existing qualified Express Publisher figures continue to carry
this profile.

## Input delivery observations

These are the campaign's most reusable findings, because they explain several earlier
partial results.

| Observation | Evidence |
| --- | --- |
| DeskMate's UI needs the guest mouse driver. Without `MOUSE` loaded the Desktop draws no pointer and every click is discarded. | Pointer absent at `17-desktop-ptr` before `MOUSE`; clicks highlight and activate after it |
| Function keys, Ctrl chords, and pointer clicks reach the bundled Desktop. | F6 opened Calendar's Event menu; Ctrl+A opened Add Event; clicks opened Calendar, Text, and the Desktop menu |
| Character keys did **not** reach the bundled Desktop's text and dialog editors. | Empty `Text` document after 230 paced characters; no text in the Add Event description field at 4 ms, 8 ms, and 30 ms pacing |
| Character keys **did** reach a third-party module's cells. | `business/07-ledger-labels` shows typed labels in the grid |
| A mounted, non-bootable floppy in `A:` stopped the BIOS at the memory test on a hard reset. | Two failed boots until the image was ejected; boot resumed immediately afterwards |
| A hard reset restores the host clock. | `09-cold-desktop` reads 2026 after a reset until `DATE` is set again at the prompt |

The third row agrees with the Application Library 001 note that the Desktop's accessory
menus "did not accept socket keyboard events", and it narrows that note: the Desktop accepts
function keys and chords but not characters. The mechanism was not traced, and no
workaround was applied to the emulator or its configuration beyond loading Tandy's own
`MOUSE` driver.

## Captures

All captures are unmodified 640×480 native framebuffer PNGs except the DOS text-mode frames
noted below. Raw captures, text dumps, socket transcripts, launch receipts, and guest images
stay in the campaign's private evidence directory.

| Capture | Shows |
| --- | --- |
| `family/01-family-desktop` | Populated 1992 Desktop: four documents, shortcut tiles, programs list, month calendar |
| `family/03-letter` | `LETTER.DOC` rendered in Text, ASCII mode |
| `family/04-letter-file-menu` | Text's File menu (New, Open, Save, Save as, Page setup, Print, Exit, Run, To ASCII) |
| `family/06-desktop-menu` | Desktop menu with `Install`, `Display…`, `Move`, `Remove`, `Create…` |
| `family/12-cold-boot` | Desktop after a full reboot with the year-appropriate clock reset at the prompt |
| `family/17-school-reopen` | `LETTER.DOC` reopened after the reboot |
| `business/01-lotus-launch` | Lotus Spreadsheet 1.0 standalone at 640×480 |
| `business/02-lotus-file-menu` | Its File menu, including `Open…` |
| `business/07-ledger-labels` | The `Invalid formula.` alert after navigation failed |
| `publishing/03-express-workspace` | Express Publisher 1.00 workspace in its bundled runtime |

Two documentary figures are published from this set: the populated Desktop
(`ui.desktop.home-reconstruction-1992`) and the Desktop registration menu
(`ui.desktop.registration-menu`). Both are labelled as historically informed modern
reconstructions made with original software, not period screenshots.

## Limits and non-claims

- No application was installed, and no Desktop registration was performed or claimed.
- The reconstructions are not evidence of a historical owner's actual files. All documents,
  labels, and values are fictional and authored for this campaign.
- The family Desktop's programs list shows Tandy's bundled modules only. It is not evidence
  that any third-party product coexists with another on one Desktop.
- The clock is period-appropriate but the emulated date is not a claim about the release
  date of any component.
- Only one emulated configuration was exercised: Tandy 1000 RSX with internal video at
  640×480. Other machines, video modes, and DOS versions were not tested.
- Independent canonical qualification was not attempted, and no producing agent reviewed
  its own work.

## Remaining evidence gaps

1. A registered third-party Desktop entry with its program present, captured with its menu
   panel rendered. This needs the unqualified registration procedure plus a vendor-installed
   product on the same guest.
2. Character input into bundled DeskMate editors. Until it works, documents must be brought
   in as files, so "created in the application" cannot be demonstrated in Text or Calendar.
3. Reopening a saved workbook or page from another product's own file dialog, which needs
   reliable menu and dialog navigation.
4. A creative-role desktop that shows a document library rather than a single page workspace.
5. Quicken 2 remains blocked by missing media, and Print Magic by an unresolved editor input
   path; neither can supply desktop evidence.
