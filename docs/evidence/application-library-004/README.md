# Application library 004 evidence

Sanitized receipts for campaign `application-library-004`, a broad but shallow
survey of the wider DeskMate software ecosystem. The campaign installed or
copied eight previously unillustrated applications in disposable guest clones,
published twenty representative screenshots with provenance, preserved eight
new private candidate baselines, and attempted one installed-copy typing
package that remained blocked. Nothing in this directory reproduces commercial
software. The receipts record archive and media hashes, machine configuration,
observed installer and menu behaviour, stopped-disk and configuration hashes,
installed counts where observed, synthetic input and bundled-content provenance
notes, selected figure identities, and measured capture spans. Original media,
installed program trees, disk images, ROMs, manuals, and raw capture sequences
remain in private laboratory storage.

## Files

- [`qualification-receipts.json`](qualification-receipts.json) — eight package
  session receipts, two blocked Mavis Beacon attempts, machine identity,
  selected figures, timing, and baseline qualification records.

## Relationship to earlier campaigns

The eight qualified packages carry registry entries with campaign
`application-library-004`: filePro, RightWriter 3.2, Business Graphs 1.04,
Personal Financial Assistant 1.04, Outliner 1.05, Retail Home Organizer, Macro
Companion, and Thesaurus Companion. The earlier 001–003 baselines and receipts
are unchanged.

Nine [ecosystem catalogue](../../ecosystem/catalog.json) entries were
reconciled: filePro, RightWriter, Business Graphs, Personal Financial Assistant,
Outliner, Home Organizer, Macro Companion, and Thesaurus Companion now record
their observed installation and working state, and Mavis Beacon records the
blocked installed-copy attempt. Mavis Beacon has no registry application entry
because no installation was qualified; it remains in the queue with blocked
status. The Thesaurus Companion's publisher and release number are not printed
on inspected files and are recorded as unknown rather than inferred.

## Method summary

- Every guest was cloned from the sealed Application Library 001 host
  `applib-001-host-desk305-20261128` (disk SHA-256
  `cd530f8f9cbb7fd550d5af69632bdb0480d5eca0a5426c654bcb58d40cb32e41`).
- Guest control used only 86Box's authenticated loopback automation socket in a
  non-headless window. The production emulator executable was not modified, and
  no host keyboard or mouse input was injected.
- Each clone received the resident mouse driver via `MOUSE` and the project's
  `MDIAG` diagnostic from a rebuilt tools disk. The mouse was used where
  convenient, while navigation relied mainly on function-key accelerators,
  mnemonic letters, and dialog controls.
- Working media were rebuilt as 720 KiB FAT12 images from verified private
  archive file sets. The originals remain authoritative; rebuilt media are
  disposable inputs. filePro used two volumes; RightWriter used three rebuilt
  images; Home Organizer used three retail disks; Macro Companion used a
  corrected-label rebuild.
- Campaign-owned laboratory reservations were used for every session, then shut
  down and released. No campaign reservation remained held at handoff.
- Captures are numbered 640 × 480 PNG framebuffer images with matching text
  dumps. All twenty retained published captures use square pixels and natural
  4:3 display; no `display_aspect_ratio` metadata override was applied. The
  retained counts below include installation, menu, and test frames; only the
  selected documentary screens are published.

## Results at a glance

| Package | Installation | Native launch | Working state captured | Saved document | Baseline |
| --- | --- | --- | --- | --- | --- |
| filePro | Two-volume vendor installer completed to `C:\FPDM`, plus manual runtime-file supplement | Yes | Bundled `HOMEINV` workspace, Access menu, MAIN Home Inventory System screen | None; one screen edit discarded | `applib-004-filepro-20261217` |
| RightWriter 3.2 | Vendor `INSTALL.BAT` completed from `A:` to `C:\RWRITER` | Yes | Launch screen; analysis of bundled `TEST.DOC` with reported indices and marked-up copy name | Reported `TEST.out`; not independently verified | `applib-004-rightwriter-20261217` |
| Business Graphs 1.04 | Manual copy + `UNCMP.EXE` decompression in `C:\BGRAPH` | Yes | Built-in demonstration; synthetic data grid; bundled `GRFDEMO1.GRF` sample chart | None | `applib-004-bgraphs2-20261217` |
| Personal Financial Assistant 1.04 | Manual copy + `UNCMP.EXE` decompression in `C:\PFA` | Yes | Finance menus; Loan Payment calculator showing synthetic payment `$1,349.73` | None | `applib-004-pfa2-20261217` |
| Outliner 1.05 | Vendor `INSTALL.PDM` completed to `C:\OUTLINER` | Yes | Create menu; synthetic outline; bundled `LANGUAGE.OUT` sample | `LAUNCH.OUT`, 882 bytes; cold reopen verified | `applib-004-outliner-20261217` |
| Retail Home Organizer | Manual union copy of three retail disks into `C:\HOME` | Yes | Selector; CookBook; bundled Summer Fruit Bowl recipe card; Expense Itemizer | None | `applib-004-homeorg-20261217` |
| Macro Companion | Vendor `INSTALL.PDM` completed to `C:\DESKMATE` | Yes | Desktop accessory route; Add Macro dialog; synthetic macro listing | `MACROS.DAT`, 48 bytes; playback not verified | `applib-004-macros-20261217` |
| Thesaurus Companion | Manual copy of three resources into `C:\DESKMATE` | Yes (host Text) | Thesaurus lookup for `plan`; substitution of `expression` | None; Text document unsaved | `applib-004-thesaurus-20261217` |
| Mavis Beacon 1.31T | Attempted installed-copy copy to `C:\MAVIS`; blocked | No | Error code 5037 on launch | None | None |

The Outliner session wrote a synthetic outline (`LAUNCH.OUT`, 882 bytes), and
the Macro Companion session wrote a synthetic macro record
(`C:\DESKMATE\MACROS.DAT`, 48 bytes). Both files were extracted offline from the
preserved stopped images and published byte-for-byte as fixtures under
`tests/fixtures/application-generated/`; a disposable clone of the Outliner
baseline reopened `LAUNCH.OUT` natively. The RightWriter result screen reported
writing `C:\RWRITER\TEST.out`; that file was not independently listed or
inspected. No package reached independent canonical qualification. Four vendor
installers completed (filePro, RightWriter, Outliner, Macro Companion), with
filePro requiring a manual runtime supplement; four packages were manual copies
(Business Graphs, Personal Financial Assistant, Home Organizer, Thesaurus
Companion).

## Published synthetic native fixtures

Offline FAT16 extraction from the preserved stopped images recovered two files
created by synthetic campaign input:

- `tests/fixtures/application-generated/outliner/launch-20261217.out` — 882
  bytes, SHA-256
  `9019194ce3933705799c79ed0393364210f0ad134d825d0e93fec903fbfc4b7b`, extracted
  from `C:\OUTLINER\LAUNCH.OUT` in `applib-004-outliner-20261217`. Its bytes
  contain the synthetic outline `Quarterly Launch Plan` → `Product Launch` →
  `Engineering` → `Firmware freeze` and `Beta test`, plus the application's
  fixed `Outline`, `Heading`, `Subheading`, `Topic`, and `Subtopic` labels. A
  disposable clone of the preserved baseline reopened the same bytes natively:
  entering the full filename `LAUNCH.OUT` in the Open dialog opened
  `C:\OUTLINER\LAUNCH.OUT`, the window title showed that path, and the
  five-entry hierarchy displayed as saved. The clone image was stopped and its
  extracted `LAUNCH.OUT` matched the fixture hash.
- `tests/fixtures/application-generated/macros/open-calc-20261217.dat` — 48
  bytes, SHA-256
  `23b77e2306866598a4fbe131e6d6e241dc94cd1daf5afb32566952d10cb24418`, extracted
  from `C:\DESKMATE\MACROS.DAT` in `applib-004-macros-20261217`. It contains the
  synthetic macro record for `Alt+C`, `OPEN CALC`, and `DESKTOP.PDM`, plus
  fixed application record bytes. Playback remains unverified and the record
  layout was not analysed.

Both files contain only synthetic campaign input and fixed application record
metadata. They are published byte-for-byte with manifest entries and REUSE
sidecars; the preserved baselines were not modified. Bundled Outliner samples
(`LANGUAGE.OUT`, `DESKBOOK.OUT`) and other Macro Companion installed resources
were not published.

## Baselines are smoke-tested session states

All eight new baselines are stopped session images, not clean post-installation
copies. Their private manifests record the parent identity, stopped-image
SHA-256, machine profile, configuration hash, and NVR file. Mavis Beacon
produced no baseline. Trial clones for Business Graphs, Personal Financial
Assistant, and the Mavis attempts were replaced or abandoned and are not
preserved baselines. Their released trial machine directories (`bgraphs`,
`pfa`, `mavis`, and `mavis2`) were removed on 2026-12-18 after their captures,
transcripts, and machine metadata were preserved in private evidence; the eight
qualified baseline directories were not touched. The disposable
`outliner-reopen` clone used to verify the native cold reopen was also stopped
and removed on 2026-12-18 after its captures, transcript, launch receipt, and
machine metadata were preserved; the preserved Outliner baseline image hash
remained `a2410da4ff905b6f265d4ae3faf2aea57db6325bc7d20411cacb3af1b1b5c996`.
The [baseline section](../../ecosystem/application-library.md#what-the-004-baselines-represent)
summarises installed counts and directories; the chain-of-custody hashes are in
`baseline_qualification` in the [receipts](qualification-receipts.json).

## Bundled-example screens and publication eligibility

Several published screens show vendor-bundled sample content rather than
synthetic test documents:

- `ui.filepro.homeinventory`, `ui.filepro.access-menu`, and
  `ui.filepro.home-inventory-screen` show the bundled `HOMEINV` sample database
  and its MAIN Home Inventory System screen (sample record Television 03/05/86
  349.95 LR FGT-32344).
- `ui.rightwriter.overview` and `ui.rightwriter.analysis-result` show RightWriter
  3.2 at launch and its analysis of the bundled `TEST.DOC` sample.
- `ui.business-graphs.demo` and `ui.business-graphs.sample-chart` show the
  built-in demonstration and bundled `GRFDEMO1.GRF` sample chart.
- `ui.outliner.language-sample` shows the bundled `LANGUAGE.OUT` sample opened
  after relaunch.
- `ui.home-organizer.cookbook` and `ui.home-organizer.recipe-card` show the
  CookBook list and the bundled Summer Fruit Bowl recipe card (Serves 20).

Synthetic campaign input appears in the Business Graphs data grid, the Personal
Financial Assistant loan-payment inputs, the Outliner `LAUNCH.OUT` outline, the
Macro Companion dialog and listing, and the Thesaurus Text sentence. These
captures are contextual documentary UI screenshots, not standalone
redistributions of bundled documents. They are published under the operator's
2026-11-21 documentary-image authorization, with embedded vendor-bundled
example content selected under the operator's 2026-11-29 example-derived
research specimen authorization. Original interface and bundled-content rights
remain with the publishers named in each figure record and the project's
figure rights notes; they are not covered by the project's GPL or Creative
Commons offers. The figure captions, rights notes, guide prose, receipts, and
REUSE sidecars record that attribution. The two extracted synthetic files are
published as byte-exact application-generated fixtures under the snapshot
publication policy, not under the bundled-example grant.

## Input and installer findings

- **Shared menu convention.** Function-key accelerators and mnemonic letters
  opened menus across the eight qualified sessions: filePro's Access menu,
  RightWriter analysis, Business Graphs data entry, Personal Financial
  Assistant's Finance menus, Outliner `Create` (`F4`), Home Organizer selector,
  Macro Companion `Options` (`F2`), and Thesaurus `Edit` (`F3`). Pointer input
  selected rows and controls where convenient; no per-gesture pointer receipt
  was retained, so a verified pre-release highlight is not claimed.
- **Vendor installer outcome split.** Vendor installers completed for filePro,
  RightWriter, Outliner, and Macro Companion. Business Graphs and Personal
  Financial Assistant installers stalled at `Copying File: Graph.pdm` and
  `Copying File: Pfa.pdm`; copying the rebuilt floppy and running the supplied
  `UNCMP.EXE` produced qualified working trees (26 files and 599,911 bytes in
  `C:\BGRAPH`; 14 files and 389,037 bytes in `C:\PFA`).
- **filePro runtime supplement.** The two-volume installer reported
  `filePro installation complete` and created `C:\DESKMATE\FILEPRO.CFG`
  (33 bytes), but omitted runtime interpreter files from `C:\FPDM`. Copying
  volume 1 with `COPY A:*.* C:\FPDM` produced 39 files and 1,096,500 bytes and
  `FILEPRO` launched with title `filePro - HOMEINV`.
- **RightWriter installer working directory.** Running `INSTALL` from `C:`
  failed with `Bad command or file name` because the batch file expects
  `FILETEST.EXE` from `A:`. Changing to `A:` and running `INSTALL C:\RWRITER`
  completed across disks 1, 2, and 1, producing 18 files and 690,821 bytes.
- **Outliner installer, save, and reopen behaviour.** Outliner's Star installer
  completed to `C:\OUTLINER` when each file was accepted with Enter and the
  destination changed; it skipped DeskMate 88 resources. Four files were
  installed (`OUTLINER.PDM` 101,778; `DESKBOOK.OUT` 14,340; `LANGUAGE.OUT`
  11,979; `OUTLINER.HLP` 92,160). The synthetic outline saved as
  `C:\OUTLINER\LAUNCH.OUT` (882 bytes) and `OUTLINER.CFG` (424 bytes), and the
  directory then held 8 files and 221,563 bytes. After relaunch, typing only
  `LAUNCH` in the Open dialog opened bundled `LANGUAGE.OUT`. Offline extraction
  recovered the exact 882-byte `LAUNCH.OUT` (SHA-256
  `9019194ce3933705799c79ed0393364210f0ad134d825d0e93fec903fbfc4b7b`), and a
  disposable clone reopened the file natively when the full filename
  `LAUNCH.OUT` was entered; the window title showed `C:\OUTLINER\LAUNCH.OUT`
  and the five-entry hierarchy displayed as saved.
- **Outliner, Business Graphs, and Personal Financial Assistant share a
  compressed Star package.** Their disk images carry `.SML` files, `INSTALL.DAT`
  identifying Product/version, and `UNCMP.EXE`. Business Graphs identifies
  `The DeskMate Companion: Business Graphs 1.04` (7/24/1990), Personal Financial
  Assistant identifies `DeskMate Companion: Personal Financial Assistant 1.04`
  (9/12/1991), and Outliner identifies `DeskMate Companion: Outliner 1.05`
  (8/21/1990).
- **Macro Companion label check and shared tree.** The first rebuilt disk was
  rejected by the installer for a master disk-label mismatch. The corrected FAT
  label `MACRO ACCES` matched `LABEL.LBL`'s master name `MACRO ACCESSORY` and
  passed. The installer accepted `C:\DESKMATE`, accepted the shared setup/help
  upgrade, declined the PATH `AUTOEXEC` change, and reported
  `The Macro Companion has been installed.` The macro `OPEN CALC` assigned
  `Alt+C` was recorded and shown as `ALTC OPEN CALC DESKTOP.PDM` in the Macro
  Listing. Offline extraction found `C:\DESKMATE\MACROS.DAT` (48 bytes,
  SHA-256 `23b77e2306866598a4fbe131e6d6e241dc94cd1daf5afb32566952d10cb24418`)
  containing the synthetic `Alt+C`, `OPEN CALC`, and `DESKTOP.PDM` record text;
  playback and the record layout were not verified or analysed.
- **Retail Home Organizer is a three-disk union copy.** All three retail disks
  carry an identical `TOOLSLCT.PDM` and shared runtime files. Their `INSTALL.PDM`
  is the general DeskMate system installer and was not used. Copying the union
  of the three disks produced 58 unique files and 1,307,483 bytes (13 PDM files,
  459,620 bytes). `DESK TOOLSLCT.PDM` opened the selector with Personal, Kitchen,
  and Financial columns; CookBook opened the bundled Summer Fruit Bowl recipe
  card; Expense Itemizer opened after `NO PASSWORD` and showed a November 1992
  workbook with categories and Recipe Card, Bar Chart, and Pie Chart options. No
  record was saved.
- **Thesaurus Companion overwrites a host stub.** The host `C:\DESKMATE` had a
  1,704-byte `DMTHES.RES` stub and a 127,169-byte `DICT.SPL`. Host `DMTHES.RES`
  was backed up as `DMTHES.OLD`, and the floppy's `DMTHES.RES` (18,718 bytes),
  `DICT.SYN` (327,488 bytes), and `THES.RES` (6,040 bytes) were copied. In
  DeskMate Text, `Edit F3` → `Thesaurus...` looked up the synthetic word `plan`
  and substituted `expression`, yielding `quick report expression` in an unsaved
  document. No publisher notice or release number is printed on the inspected
  files.

## Mavis Beacon 1.31T blocked

The private archive `wares/Mavis-Beacon-for-DeskMate/installed_version.zip`
(445,716 bytes, SHA-256
`f6cf1312b2d46ce18e4442369cd53f3080766b26fd74cc907499912889668a4c`)
contains an installed copy with `MAVIS.PDM` (143,849 bytes, `Version 1.31T`,
Toolworks copyright) and a launcher displaying runtime banner 03.03.01. TVDog
describes copy protection and TransCopy hardware for the distribution disks;
those protected originals were not available.

Two disposable attempts copied the installed tree and launched Mavis Beacon on
the Tandy 1000 RSX VGA clone:

1. Copy to `C:\MAVIS` and launch `MAVIS` (17 retained frames, 4.5-minute host
   span).
2. Retry using host `DESK.EXE` with copied `DMVS*.RES` resources (8 retained
   frames, 4.9-minute host span).

Both terminated with:

> Program terminated: code 5037. The program was installed for a different
> hardware configuration. Please reinstall from your original distribution
> disks. [CONTINUE]

No working screen was reached, no installation was qualified, no baseline was
preserved, and no Mavis figure was published. The error and archive identity are
recorded in the [receipts](qualification-receipts.json) and the ecosystem
catalogue; Mavis Beacon remains a blocked queue item.

## Coverage before and after

| Measure | Base before 004 | Campaign 004 only | Change |
| --- | --- | --- | --- |
| Application library registry entries | 13 | 21 | +8 campaign packages |
| Registry remaining queue items | 15 | 7 | −8 campaign completions removed; Mavis retained as blocked |
| Website reference image manifest entries | 233 | 253 | +20 campaign figures |
| Application profiles | 24 | 32 | +8 campaign profiles |
| Laboratory installation guides | 14 | 22 | +8 campaign guides |
| Profiles with a capture-pending placeholder | 2 | 2 | Sound and Quicken 2 remain placeholders |
| Ecosystem catalogue entries reconciled | — | 9 | Eight campaign products updated; Mavis Beacon records the blocked attempt |
| Staged reference pages in page map | 107 | 123 | +16 campaign pages |

Captures retained across the eight qualified sessions totaled 173; 20 were
selected and published. The two Mavis attempts retained 25 further frames; early
retired trial clones for bgraphs (16 frames) and pfa (6 frames) are not counted.
The shared website manifest now holds 253 entries. New figures are listed with
hashes, dimensions, rights notes, captions, and alt text in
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
| Outliner | 43 | 18.1 min | not recorded |
| Business Graphs qualified (`bgraphs2`) | 31 | 7.4 min | not recorded |
| Personal Financial Assistant qualified (`pfa2`) | 15 | 2.2 min | not recorded |
| filePro | 20 | 6.8 min | not recorded |
| RightWriter | 15 | 3.6 min | not recorded |
| Macro Companion | 30 | 8.3 min | not recorded |
| Thesaurus Companion | 8 | 4.1 min | not recorded |
| Home Organizer | 11 | 3.5 min | not recorded |
| Mavis Beacon attempt 1 | 17 | 4.5 min | not recorded |
| Mavis Beacon attempt 2 | 8 | 4.9 min | not recorded |

Package sessions: 8 qualified. New installations completed: 8 (four vendor
installers, one of them with a manual runtime supplement, and four manual
copies). Native launches: 8. Documents created: 1 (Outliner `LAUNCH.OUT`).
Persistent macro records created: 1 (Macro Companion `C:\DESKMATE\MACROS.DAT`,
48 bytes). Cold reopens verified: 1 (Outliner `LAUNCH.OUT`, from a disposable
clone). Candidate baselines preserved: 8. Published figures: 20. Blocked package attempts: 1 package across 2 sessions. No improvement
percentage is claimed against earlier campaigns because their capture cadences,
scope, and waits differed.

## Prioritized remaining queue

The [registry](../../ecosystem/application-library-registry.json) is the
authority for the current queue. The remaining candidates at handoff are:

1. First Publisher 2.01 for DeskMate (publishing; font-resource comparison).
2. Workgroup Companion.
3. StudyWare Physics.
4. StudyWare GRE.
5. StudyWare SAT variants.
6. Quicken 2.0 Release 3 (`QDM.zip`), distinct from the blocked Release 4 line.
7. Mavis Beacon Teaches Typing 1.31T, blocked on installed-copy error code 5037
   and unavailable copy-protected distribution media.

The most promising follow-on research opportunities are filePro's `HOMEINV`
and `MAILLIST` database formats, RightWriter `.OUT` markup and `.DCT` rule
files, `.GRF` charts and `.SML` compression shared by three Star packages,
Outliner `.OUT` structure and its Open-dialog matching, Home Organizer `.DB`
and `.COL` storage compared with the RSX OEM edition, Macro Companion
`\MACROS.DAT` record layout and playback, Thesaurus `DICT.SYN`/`THES.RES` compared
with host `DICT.SPL`, and Mavis Beacon's hardware-configuration requirement if
original media become available.

## Checks run for this campaign

Validation ran on 2026-12-18 in the campaign worktree after the review
correction and origin/main integration against the final file set, and again
after the controller CI correction:

- `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 python -m unittest discover -s tests/portable -v` — complete portable inventory: 2,959 tests in 2262.9 s, 40 skipped, 4 failures. All four are recorded local host conditions, not regressions from this correction: two `test_perf_harness.PackagePathOrderingTests` cases, `test_supervisor_driver.DriverTests.test_owner_termination_leaves_permanent_fence_and_read_only_restart`, and `test_filer_writer_expansion.ControllerGateTest.test_an_unapproved_installation_is_never_reported_as_verified`, which on this host compares the checkout with the older approved `a47bb6c` installation and sees main's newer `database.py`, `filer.py` and `lab/launch.py`; hosted CI installs a wheel from the head.
- `PYTHONPATH=src python -m unittest discover -s tests/portable -p test_filer_index_boundaries.py -v` — 16 tests passed, including the reviewed post-installation digest pin.
- Controller allowance — the packaged audit mirror `src/deskmate_formats/supervisor/repository_audit.py` was synchronized byte-for-byte with `tools/audit_repository.py` for the path-specific Outliner `.out` and Macro Companion `.dat` fixture allowlist (SHA-256 `1c51567c4abd237caa94f1d90bde5657f2159ef698b951a74cc5ef71de12f5a1`; previously accepted digest `827b2ed3c7d282db999a257a2ba005748d6a10f5d85fbfc226dd382304d6ea77`). After review of that diff, `REVIEWED_POST_INSTALLATION_MERGES` in `experiments/fr01b-filer-writer-expansion/controller_gate.py` pins the new exact digest; the module remains outside the execution closure and any other digest is refused.
- `cmp tools/audit_repository.py src/deskmate_formats/supervisor/repository_audit.py` — byte-identical.
- `python -m unittest tests.portable.test_application_library_004_fixtures tests.portable.test_repository_audit` — 51 tests passed, including the new portable fixture-integrity and path-specific audit tests, exit 0.
- `python tools/check_reference_pages.py` — 123 valid staged pages, exit 0.
- `cd website && npm test` — 61 tests passed, exit 0.
- `cd website && npm run build` — 134 files written and 587 assets copied,
  exit 0.
- `python tools/audit_repository.py` — passed with 5822 source files after the
  controller CI correction receipt was added (5820 before it), 410
  application-generated fixtures checked, and 253 documentary site images,
  exit 0.
- `reuse lint` — 2913 of 2913 files compliant after the controller CI correction
  receipt was added (2912 before it), exit 0.
- `git diff --check` — clean, exit 0.
- Built-page figure check — all 20 campaign figures appear on both their
  profile page and their guide page with 640 × 480 dimensions, 4:3 aspect
  metadata (`data-aspect-w="4"` and `data-aspect-h="3"`), no
  `display_aspect_ratio` manifest override, non-empty captions, and figure
  credits.
- Fixture extraction and reopen — both synthetic files matched their manifest
  sizes and SHA-256 hashes, the Outliner fixture reopened natively from a
  disposable clone with a matching extracted hash, and the Macro Companion
  storage record was recovered from the preserved stopped image.
- Main integration — merged origin/main commit `692de8d`, including the
  laboratory lifecycle management guidance, without losing campaign material.
- Laboratory closeout — the four released trial machine directories were
  removed after captures, transcripts, and machine metadata were preserved in
  private evidence; the disposable `outliner-reopen` clone was stopped,
  released, and removed after preserving 17 frames, its transcript, launch
  receipt, and machine metadata. The eight qualified baseline directories
  remained intact, and no campaign reservation remained held.

## Publication status

- Published: this README, the receipts JSON, eight new application guides, eight
  new application profiles, the updated application library overview, catalogue,
  registry, page-map, figure placement, twenty manifest-listed PNGs with REUSE
  sidecars, two synthetic native-format fixtures with manifest entries and REUSE
  sidecars (`outliner/launch-20261217.out` and
  `macros/open-calc-20261217.dat`), and startup, completion, and review-correction
  usage receipts, including the controller CI correction receipt.
- Private: original ZIP archives, manuals, rebuilt media, stopped disk images,
  installed program trees, other native documents and installed resources, raw
  captures, transcripts, driver scripts, and baseline manifests.
