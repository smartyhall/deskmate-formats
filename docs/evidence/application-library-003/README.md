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

The [ecosystem catalogue](../../ecosystem/catalog.json) was reconciled for the
six affected products: five previously untested entries now record the observed
installation and working state, and Music Studio's publisher and version fields
now follow its surviving manual. Print Magic's publisher attribution differs
between its executable notice (Epyx) and the application registry (Tandy
Corporation); the catalogue note records that unresolved question rather than
hiding it.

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

| Measure | Before | After | Change |
| --- | --- | --- | --- |
| Application library registry entries | 8 | 13 | +5 new packages; Print Magic entry updated |
| Registry remaining queue items | 17 | 15 | −2 completed and removed; reordered |
| Website reference image manifest entries | 202 | 218 | +16 published documentary figures |
| Application profiles | 15 | 20 | +5 new; Print Magic updated |
| Laboratory installation guides | 9 | 14 | +5 new; Print Magic updated |
| Profiles with a capture-pending placeholder | 3 | 2 | Print Magic now illustrated; Sound and Quicken 2 remain placeholders |
| Ecosystem catalogue entries reconciled | — | 5 | Runtime/status notes updated for the five new products and Print Magic |

Captures retained across the campaign totaled 103; 16 were selected and
published. Five new private baselines were preserved and one existing Print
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

## Checks run for this campaign

- `python tools/check_reference_pages.py`: 106 valid staged pages, including the
  five new guides; exit status 0.
- Website `npm test`: 56 of 56 tests passed after installing the declared
  dependencies in this worktree; `npm run build` wrote 117 files and copied
  515 assets, and all 16 new figures were present in the built HTML for the
  application pages.
- `python tools/audit_repository.py`: passed, 5,594 source files and 218
  documentary site images checked, with 392 fixtures, 11 example-derived
  specimens, 31 listening WAVs, 558 Draw artifacts, 10 faxback assets, and 4
  synthetic JSONL fixtures accepted.
- `reuse lint`: compliant with REUSE 3.3, 2,799 of 2,799 files carrying
  copyright and license information.
- `git diff --check`: clean.

The focused pytest modules could not be run locally because pytest is not
installed in the default Python interpreter; the repository page checker,
website tests, site build, repository audit, and REUSE lint covered the changed
publication files. Browser-driven visual review was not run in this campaign.

## Publication status

- Published: this README, the receipts JSON, five new application guides, one
  revised Print Magic guide, five new application profiles, the revised Print
  Magic profile, overview, catalogue, registry, page-map, figure placement, and
  sixteen manifest-listed PNGs with REUSE sidecars.
- Private: original ZIP archives, manuals, rebuilt media, stopped disk images,
  installed program trees, raw captures, transcripts, driver scripts, and
  baseline manifests.
