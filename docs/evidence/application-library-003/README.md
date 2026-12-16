# Application library 003 evidence

Sanitized receipts for campaign `application-library-003`, a broad but shallow
exploration of the wider DeskMate software ecosystem. The campaign installed
five previously unillustrated applications in disposable guest clones,
revisited Print Magic 1.1 from its existing baseline, published sixteen
representative screenshots with provenance, and preserved five new private
candidate baselines.

Nothing in this directory reproduces commercial software. The receipts record
archive and media hashes, machine configuration, observed installer and menu
behaviour, stopped-disk hashes, installed counts where observed, synthetic
input notes, selected figure identities, and measured capture spans. Original
media, installed program trees, disk images, ROMs, manuals, and raw capture
sequences remain in private laboratory storage.

## Files

- [`qualification-receipts.json`](qualification-receipts.json) — six package
  session receipts, machine identity, selected figures, timing, and baseline
  qualification records.

## Relationship to earlier campaigns

The five new packages carry registry entries with campaign
`application-library-003`. Print Magic was not reinstalled: the campaign cloned
`applib-002-printmagic-20261128`, reused `C:\PRINTMAG`, and stopped with disk
SHA-256 unchanged from the 2026-11-28 baseline. The campaign 002 receipt for
Print Magic stays as recorded; the registry entry now adds a follow-on working
session, the guide has been revised, and three figures are published. The
other 001 and 002 states and baselines are unchanged.

Five [ecosystem catalogue](../../ecosystem/catalog.json) entries were updated:
Solitaire and Poker, Music Studio, Instant Pages, and Backup Pro now record
their observed installation and working state, Music Studio's publisher,
version, and format fields now follow its surviving manual, and Print Magic's
notes add the 003 working-session observation. Alge-Blaster Plus is not yet a
catalogue entry. Print Magic's publisher attribution differs between its
executable notice (Epyx) and the application registry (Tandy Corporation); the
catalogue note records that unresolved question rather than hiding it.

## Method summary

- Every guest was cloned from the sealed Application Library 001 host
  `applib-001-host-desk305-20261128` (disk SHA-256
  `cd530f8f9cbb7fd550d5af69632bdb0480d5eca0a5426c654bcb58d40cb32e41`).
  Print Magic's working machine came from the preserved
  `applib-002-printmagic-20261128` baseline.
- Guest control used only 86Box's authenticated loopback automation socket in
  a non-headless window. The production emulator executable was not modified,
  and no host keyboard or mouse input was injected.
- Every clone received the resident mouse driver via `MOUSE` and the project's
  `MDIAG` diagnostic from a rebuilt tools disk. The mouse was used where
  convenient, while menu navigation relied mainly on function-key accelerators
  and mnemonic letters.
- Working media were rebuilt as 720 KiB FAT12 images from verified private
  archive file sets. The originals remain authoritative; rebuilt media are
  disposable inputs.
- Campaign-owned laboratory reservations were used for every session, then
  shut down and released. No campaign reservation remained held at handoff.
- Captures are numbered 640 × 480 PNG framebuffer images with matching text
  dumps. The retained counts below include installation, menu, and test frames;
  only the selected documentary screens are published.

## Results at a glance

| Package | Installation | Native launch | Working state captured | Saved document | Baseline |
| --- | --- | --- | --- | --- | --- |
| Print Magic 1.1 (follow-on) | 002 baseline reused | Yes | Synthetic `SYNTHETIC CARD` committed in editor; File menu; Load Graphic picker | None | `applib-002-printmagic-20261128` unchanged |
| Solitaire and Poker | Manual copy, 25 files | Yes | Klondike deal; Game menu including Run Poker; initial five-card poker hand | None | `applib-003-solitaire-20261215` |
| Music Studio 3.0 | Manual copy, two disks | Yes | Loaded bundled `BOSSA.MSS` score; File menu | None | `applib-003-musicstudio-20261215` |
| Instant Pages 1.0 | Manual copy, one disk | Yes | Bundled `BUSINESS\INVOICE1.IPD` invoice template; Draw menu | None | `applib-003-instantpages-20261215` |
| Backup Pro 1.0 | Vendor installer completed to `C:\BP` | Yes | Main backup workspace; Backup and Options menus | None | `applib-003-backuppro-20261215` |
| Alge-Blaster Plus 1.3 | Manual copy, three disks | Yes | Example 1 - Adding Integers after synthetic name `ALEX`; Activity, Subject, and Level menus | None | `applib-003-algeblaster-20261215` |

No package in this campaign reached independent canonical qualification, and
no synthetic document was written or reopened cold. The Alge-Blaster Plus
session entered the synthetic first name `ALEX`, but whether the application
stored a student record on disk was not verified. The Backup Pro baseline
documents one completed vendor installer, the campaign's only one.

## Baselines are smoke-tested session states

All five new baselines are stopped session images, not clean post-installation
copies. Their private manifests record the parent identity, stopped-image
SHA-256, machine profile, configuration hash, and NVR file. Print Magic
produced no new baseline; its reused 002 disk hash remained identical before and
after the session. The [baseline section](../../ecosystem/application-library.md#what-the-003-baselines-represent)
summarises installed counts, and the chain-of-custody hashes are in
`baseline_qualification` in the [receipts](qualification-receipts.json).

## Bundled-example screens and publication eligibility

Two published screens show vendor-bundled application documents rather than
synthetic test documents: `ui.music-studio-3.bossa-score` shows the bundled
`BOSSA.MSS` sample song from the Music Studio 3.0 distribution, and
`ui.instant-pages.invoice-template` shows the bundled
`BUSINESS\INVOICE1.IPD` invoice template from the Instant Pages 1.0
distribution. The Alge-Blaster Plus lesson screens show the bundled Example 1
lesson after a synthetic prompt name. Only the Print Magic card editor contains
synthetic test text (`SYNTHETIC CARD`); no synthetic document was written or
saved in this campaign.

These captures are contextual documentary UI screenshots, not standalone
redistributions of bundled documents. They are published under the operator's
2026-11-21 documentary-image authorization, with embedded vendor-bundled
example content selected under the operator's 2026-11-29 example-derived
research specimen authorization. Original interface and bundled-content rights
remain with Activision and Audio Light, Inc. (Music Studio, with Tandy
Corporation runtime components), Robert P. Plummer and Tandy Corporation
(Instant Pages), Davidson & Associates, Inc. and Tandy Corporation
(Alge-Blaster Plus), and the publishers named in each figure record; they are
not covered by the project's GPL or Creative Commons offers. The figure
captions, rights notes, guide prose, receipts, and REUSE sidecars record that
attribution.

## Input and installer findings

- **Shared menu convention.** Function-key accelerators (`F2` through `F7`)
  opened menus in all six package sessions. A mnemonic letter then highlighted
  the matching item, and `Enter` ran it. Print Magic's previously unresolved
  editor path yielded to this route: `F5` → `s` → `Enter` entered
  `Start Typing`, and `F4` → `l` → `Enter` opened `Load Graphic`. Typing
  `SYNTHETIC CARD` after a card-area click and pressing `Enter` committed the
  line to the card.
- **Extended arrows in a DOS installer.** Backup Pro's text-mode installer
  (`DS Backup Installation Program Version 1.02T`) ignored plain arrow
  scancodes (`0x50` down, `0x48` up) and accepted extended scancodes (`0x150`
  down, `0x148` up) with spacing between taps. The installer also renamed
  `.RQS` runtime resources to `.RRS` during the copy; a raw copy that kept the
  `.RQS` names could not start the bundled runtime.
- **Bundled runtimes are common.** Solitaire and Poker, Music Studio 3,
  Instant Pages 1.0, Backup Pro 1.0, and Alge-Blaster Plus 1.3 each carried
  their own runtime resources in the program directory, like Express
  Publisher. The host `C:\DESKMATE` installation was not their runtime.
- **Graphic selection outlier.** In Print Magic, selecting `BABY` from the Load
  Graphic list produced a dotted placeholder box rather than recognizable
  artwork. The attempt is retained privately and not published; the cause is
  not established.
- **No per-gesture pointer receipts.** As in campaign 002, pointer operations
  were not recorded with a verification predicate, so no pre-release highlight
  verification is claimed. Menu observations are recorded as visible outcomes.

## Coverage before and after

| Measure | Base before 003 | Campaign 003 only | Integrated with main (#307, #314) | Change |
| --- | --- | --- | --- | --- |
| Application library registry entries | 8 | 13 | 13 | +5 campaign packages; Print Magic entry updated; concurrent main unchanged |
| Registry remaining queue items | 17 | 15 | 15 | −2 campaign completions removed; reordered; concurrent main unchanged |
| Website reference image manifest entries | 202 | 218 | 227 | +16 campaign figures; +9 concurrent DIALOG-INPUT-001 figures from PR #307 |
| Application profiles | 19 | 24 | 24 | +5 campaign profiles; Print Magic updated; concurrent main unchanged |
| Laboratory installation guides | 9 | 14 | 14 | +5 campaign guides; Print Magic updated; concurrent main unchanged |
| Profiles with a capture-pending placeholder | 3 | 2 | 2 | Print Magic now illustrated; Sound and Quicken 2 remain placeholders; concurrent main unchanged |
| Ecosystem catalogue entries reconciled | — | 5 | 5 | Four campaign products plus Print Magic updated; Alge-Blaster Plus is not in the catalogue |
| Staged reference pages in page map | 96 | 106 | 106 | +10 campaign pages; concurrent main unchanged |

Captures retained across the campaign totaled 103; 16 were selected and
published. The shared website manifest now holds 227 entries: 202 from the 003
base, nine concurrent DIALOG-INPUT-001 captures from main, and this campaign's
sixteen. Five new private baselines were preserved and one existing Print
Magic baseline was reused unchanged. New figures are listed with hashes,
dimensions, rights notes, captions, and alt text in
[`website/reference-images.json`](../../../website/reference-images.json) and
have individual REUSE sidecars. Each profile places its figures under a
"What it looked like" heading, and each guide carries them under "Working
screens".

## Measured throughput

Host elapsed time is the interval between the first and last retained capture
of a session, including start-up and in-session waits. Emulated guest time was
not collected at exit and is recorded as null.

| Session | Captures retained | Host first→last capture | Emulated time reported at exit |
| --- | --- | --- | --- |
| Print Magic follow-on | 24 | 3.2 min | not recorded |
| Solitaire and Poker | 9 | 1.7 min | not recorded |
| Music Studio 3 | 10 | 2.0 min | not recorded |
| Instant Pages 1.0 | 14 | 1.8 min | not recorded |
| Backup Pro 1.0 | 39 | 12.8 min | not recorded |
| Alge-Blaster Plus 1.3 | 7 | 0.8 min | not recorded |

Package sessions: 6 (five new packages and the Print Magic follow-on). New
installations completed: 5 (four manual copies and one vendor installer).
Native launches: 6. Documents created: 0. Cold reopens verified: 0. Candidate
baselines preserved: 5. Published figures: 16. No improvement percentage is
claimed against earlier campaigns because their capture cadences and waits
differed.

## Prioritized remaining queue

The [registry](../../ecosystem/application-library-registry.json) is the
authority for the current queue. The top remaining candidates at handoff are:

1. First Publisher 2.01 for DeskMate (publishing; font-resource comparison).
2. Outliner (organization; distinct outline interaction model).
3. Personal Financial Assistant (finance; compare with Quicken 2).
4. Thesaurus Companion (language reference and content data).
5. Macro Companion (macro automation and menu conventions).
6. Business Graphs, filePro for DeskMate, RightWriter 3.2, retail Home
   Organizer components, Workgroup Companion, Mavis Beacon Teaches Typing
   1.31T, the StudyWare titles, and Quicken 2.0 Release 3.

The most promising follow-on research opportunities are Backup Pro backup and
restore file formats, Music Studio sample-song and playback behavior,
Alge-Blaster Plus lesson-data structure, Solitaire and Poker state and option
persistence, Print Magic save and print output, and the relationship between
Instant Pages templates and Form Finisher or Print Companion layouts.

## Integration with main (PRs #307 and #314)

The PR #328 branch was merged with current main (`3ad76e9`, including PR #307
DIALOG-INPUT-001 and PR #314 CI-OPT-006) on 2026-12-16. Only
`docs/evidence/agent-usage/README.md` and `website/reference-images.json`
conflicted; both sides were kept. The shared reference manifest retains main's
nine dialog-input-001 figures alongside this campaign's sixteen (227 total),
and the shared usage ledger keeps both campaigns' receipts. The 003 receipts
and completed qualifications remain historical; this integration adds no
emulator session and preserves the Print Magic publisher uncertainty, candidate
baseline qualifications, and documented limitations.

## Checks run for this campaign

The campaign-only checkpoint on 2026-12-15 reported 106 valid staged pages, 56
of 56 website tests, a build writing 117 files and copying 515 assets, the
repository audit passing with 5,594 source files and 218 site images, and REUSE
compliant with 2,799 of 2,799 files. Those numbers remain the campaign-only
record; the integrated revision was validated again on 2026-12-16 with main
including PRs #307 and #314:

- `python tools/check_reference_pages.py`: 106 valid staged pages, exit status
  0 (concurrent main did not change the staged page map).
- Website `npm test`: 56 of 56 tests passed; `npm run build` wrote 117 files and
  copied 533 assets, and all 16 campaign figures were present in the built HTML.
- `python tools/audit_repository.py`: passed, 5,644 source files and 227
  documentary site images checked, with 393 application-generated fixtures, 11
  example-derived specimens, 31 listening WAVs, 558 Draw artifacts, 10 faxback
  assets, and 4 synthetic JSONL fixtures accepted.
- `reuse lint`: compliant with REUSE 3.3, 2,824 of 2,824 files carrying
  copyright and license information.
- Browser qualification: 56 of 56 renderings passed across Chromium and WebKit
  at desktop and mobile profiles with axe enabled, covering the application
  library overview, the application catalogue, and the six changed profiles and
  six changed guides (14 routes); no serious or critical axe violation was
  reported. The qualification harness tests passed 23 of 23. Firefox was not
  included in this local run.
- `git diff --check`: clean.

The focused pytest modules could not be run locally because pytest is not
installed in the default Python interpreter; the repository page checker,
website tests, site build, repository audit, REUSE lint, and browser
qualification covered the changed publication files.

## Publication status

- Published: this README, the receipts JSON, five new application guides, one
  revised Print Magic guide, five new application profiles, the revised Print
  Magic profile, overview, catalogue, registry, page-map, figure placement, and
  sixteen manifest-listed PNGs with REUSE sidecars.
- Private: original ZIP archives, manuals, rebuilt media, stopped disk images,
  installed program trees, raw captures, transcripts, driver scripts, and
  baseline manifests.
