# Application library 005 evidence

Sanitized receipts for campaign `application-library-005`, a queue-reduction
campaign covering two previously unqualified products. The campaign prepared
media and static findings for the remaining queue, qualified First Publisher
2.01 and Quicken 2.0 Release 3 (distinct from the blocked Release 4), verified
First Publisher's publication and Quicken's account by cold reopen from
disposable clones, verified Quicken check persistence across a clean exit and
application relaunch in the follow-up clone, attempted StudyWare Physics to its
student-population gate, published twelve representative screenshots with
provenance, and preserved four private candidate baselines.
Nothing in this directory reproduces commercial software. The receipts record
archive and media hashes, machine configuration, observed installer and menu
behaviour, stopped-disk and configuration hashes, installed counts where
observed, synthetic input provenance, selected figure identities, and measured
capture spans. Original media, installed program trees, disk images, ROMs,
manuals, and raw capture sequences remain in private laboratory storage.

## Files

- [`qualification-receipts.json`](qualification-receipts.json) — two
  qualified package session receipts, a partial StudyWare Physics attempt, cold-reopen
  follow-ups, machine identity, selected figures, timing, environmental concurrency
  findings, and baseline qualification records.

## Relationship to earlier campaigns

The two qualified packages carry registry entries with campaign
`application-library-005`: PFS: First Publisher 2.01 and Quicken 2.0 Release 3.
The earlier 001–004 baselines and receipts are unchanged. Quicken 2.0 Release 3
is recorded separately from the blocked Release 4 installation
(`quicken2.deskmate.200-release4`), which remains unqualified.

Two [ecosystem catalogue](../../ecosystem/catalog.json) entries were
reconciled: First Publisher now records its manual-copy environment, native
menus, synthetic publication, and cold reopen; Quicken records the Release 3
vendor installation, synthetic checking account cold reopen, and check
persistence across a clean application exit and relaunch while the Release 4
block remains recorded on the same entry. The remaining
queue products were not reconciled as qualified: StudyWare Physics is recorded
as installed but blocked at the student-population gate without a registry
application entry, StudyWare GRE and SAT have new catalogue entries with
rebuilt media and untested states, Workgroup Companion records rebuilt media
and static setup inspection, and Mavis Beacon retains its blocked state with
the `MAVIS*.DAT` inspection note.

## Method summary

- Every guest was cloned from the sealed Application Library 001 host
  `applib-001-host-desk305-20261128` (disk SHA-256
  `cd530f8f9cbb7fd550d5af69632bdb0480d5eca0a5426c654bcb58d40cb32e41`) or from a
  campaign baseline derived from it.
- Guest control used only 86Box's authenticated loopback automation socket in a
  non-headless window. The production emulator executable was not modified, and
  no host keyboard or mouse input was injected.
- Working media were rebuilt as FAT12 images from verified private archive
  file sets: 720 KiB images for First Publisher (three disks), Quicken Release 3
  (one disk), the two StudyWare SAT disks, and the one-member tools disk
  carrying `MDIAG.COM`; 1,440 KiB images for Workgroup Companion, StudyWare
  Physics, and StudyWare GRE. The rebuilt media are disposable inputs; the
  originals remain authoritative.
- `MOUSE` 6.00 was already resident from the host startup. `MDIAG.COM` was
  copied from the tools disk and run from the `C:\` prompt when pointer input
  was needed.
- Campaign-owned laboratory reservations were used for every session, then shut
  down and released, except the previously left `quicken3` uncertain reservation
  (`res-e2a6e96a47dd`), which was left untouched for operator review. Disposable
  machine directories were removed after verification. No campaign reservation
  from this campaign remained running at handoff.
- Captures are 640 × 480 PNG framebuffer images with matching text dumps for
  text-mode frames. All retained captures use square pixels and natural 4:3
  display; no `display_aspect_ratio` metadata override was applied. Only the
  selected documentary screens are published.

## Results at a glance

| Package | Installation | Native launch | Working state captured | Saved document | Baseline |
| --- | --- | --- | --- | --- | --- |
| First Publisher 2.01 | Manual copy of three verified disks to `C:\FP201` | Yes | Blank publication; Font, Style, Art, File, Page, Text, and Baselines menus; synthetic `SYNTHETIC FLYER` line; Save dialog | `C:\FP201\SYNTH01.PUB` (3,041 bytes) and `DMCSR.CFG` (93 bytes); cold reopen verified | `applib-005-firstpub-20261227` |
| Quicken 2.0 Release 3 | Vendor `DESK A:\INSTALL.PDM` completed to `C:\DESK` (with exit-time warning) | Yes | Installer dialog; main window; File and Activities menus; synthetic CHECKING account; Write Checks form; register | `CHECKING` register files and `Q.CNF`; CHECKING account cold-reopen verified; synthetic 25.00 check re-entered in the follow-up clone, persisted after clean File Exit, and shown after an application relaunch | `applib-005-quicken3c-20261227`; follow-up `applib-005-quicken-reopen3-20261227` |
| StudyWare Physics (attempted) | Cliffs StudyWare vendor `A:INSTALL` completed to `C:\PHYSICS` (45 files, 693,170 bytes) | Gate screen only | Text installer steps; `DESK GO.PDM` showed the Enter Student Population gate for Eastern Montana Col requiring User's Manual page 19 (not in the campaign archive; edition and page later located privately) | None; no working state reached | `applib-005-physics-20261227` (installed tree at gate) |

First Publisher's publication and Quicken's CHECKING account were verified by
cold reopen from disposable clones. StudyWare Physics installed completely but
did not reach a working state. The Quicken follow-up baseline exists because
the original stopped image retained the account but not the check: the session
stopped while the check form was still open and before a clean program exit. In
the cold-reopen clone the check was re-entered and saved through File → Exit,
which persisted `CHECKING.QCH`, `CHECKING.QIX`, `CHECKING.QML`, `Q.DIR`, and
`Q.CNF`; an application relaunch and File → Open in the same guest boot showed
the saved `1/2/1992` payment to `SYNTH PAYEE` for `25.00` and ending balance
`975.00`. No full guest restart after the check was saved was tested. First Publisher's cold reopen was verified on the disposable clone
`firstpub-reopen`: the File → Open dialog accepted the filename `SYNTH01.PUB`
entered in its Path field, and the application displayed the title
`First Pub - C:\FP201\SYNTH01.PUB` with `SYNTHETIC FLYER`.

## Baselines are smoke-tested session states

All four baselines are stopped session images, not clean post-installation
copies. Their private manifests record the parent identity, stopped-image
SHA-256, machine profile, configuration hash, and NVR file. Their stopped-image
hashes are:

| Baseline | Parent | Stopped image SHA-256 |
| --- | --- | --- |
| `applib-005-firstpub-20261227` | `applib-001-host-desk305-20261128` | `c15458310f916b5556bad949fa5d82cbb1fa642a04c8aa8165525edcb323e676` |
| `applib-005-quicken3c-20261227` | `applib-001-host-desk305-20261128` | `833a6c75142978bfcdfb43f02e13816a2576e5e27d1f89aa9a6aa13be076d2da` |
| `applib-005-quicken-reopen3-20261227` | `applib-005-quicken3c-20261227` | `dbc9ea4b3472d084594787ede6ce3ca65f7887941dff9a31069265cea9145386` |
| `applib-005-physics-20261227` | `applib-001-host-desk305-20261128` | `6bd1b6f825c9833a53963dfa238cfc4de581e11f813329819a9a364075b43514` |

The disposable `firstpub-reopen` and `quicken-reopen3` clones were stopped,
released, and removed after their captures, transcripts, and machine metadata
were preserved in private evidence. The earlier `quicken-reopen` and
`quicken-reopen2` clones stalled at BIOS POST because their copied configuration
still inserted the floppy image at boot; `quicken-reopen` retained four frames
and was removed, and `quicken-reopen2` was removed before capture. The
[baseline section](../../ecosystem/application-library.md#what-the-005-baselines-represent)
summarises directories and session artifacts; the chain-of-custody hashes are in
`qualification-receipts.json`.

## Publication eligibility

First Publisher figures show a blank publication, its menus, the Save dialog
over the synthetic line `SYNTHETIC FLYER`, and the cold-reopened synthetic
publication. The bundled sample publications and vendor fonts/artwork were not
published; the first save attempt's replace prompt for the bundled `FLYER.PUB`
was not confirmed and the file was not overwritten. Quicken figures show the
Begin Installation dialog, the created synthetic `CHECKING` account, the File
and Activities menus, the Write Checks form with synthetic `SYNTH PAYEE`,
numeric `25.00`, and the written-out amount line, and the register after an
application relaunch showed the persisted synthetic payment. All synthetic
account and check data is fictional. These captures are contextual documentary
UI screenshots, not standalone redistributions of bundled documents.

## Input and installer findings

- **First Publisher menu and save convention.** Function-key menus opened with
  `F1`–`F8`. Font `F5` listed Elite, Geneva, Helvetica, New York, and Pica;
  Style `F6` listed Bold, Italic, Normal, and point sizes 9–36; Art `F8` listed
  Get art, Save art, clipboard commands, and transforms; Baselines `F7` listed
  leading and justification commands. The Save dialog offered Pub, Mac, and
  Txt formats and the path `C:\FP201`. The first save attempt named `FLYER`
  reached the bundled `FLYER.PUB` replace prompt. The save from File → Exit
  named `SYNTH01` wrote `C:\FP201\SYNTH01.PUB` (3,041 bytes) and
  `DMCSR.CFG` (93 bytes); the directory held 73 files and 1,967,015 bytes.
- **First Publisher cold reopen and dialog input.** The File → Open dialog
  displayed a Files list and an editable Path field initially showing
  `C:\FP201\*.pub`. Keyboard arrows and typed letters did not move the visible
  list in the clone; clicking the Path field, replacing its contents with
  `SYNTH01.PUB`, and pressing Enter opened the saved publication. The window
  title changed to `First Pub - C:\FP201\SYNTH01.PUB` and the synthetic line
  displayed.
- **Quicken Release 3 installer and input.** `A:\INSTALL` displayed only a
  message; `DESK A:\INSTALL.PDM` ran the real installer. Plain `0x50` arrow and
  space did not move the radio selection in the Begin Installation dialog; the
  extended down scancode `0x150` followed by `space` selected Install on hard
  disk. After the default `\DESK` and Billminder choices, the installer reported
  `INSTALLATION COMPLETE`, then displayed `Install Failed: MS-DOS Install must
  be run from a floppy disk drive` on exit. `C:\DESK` contained `Q.PDM`
  (304,096), `Q.HLP` (33,301), and `QCHECKS.DAT` (6,117); `C:\AUTOEXEC.BAT`
  gained `billmind /c=C:\DESK` with no `BILLMIND.EXE` in `C:\DESK`.
- **Quicken account, date, and persistence behaviour.** File → New created the
  synthetic `CHECKING` account with opening balance `1,000` and a register
  showing `Beginning balance 1,000.00`. The host 2026 year was rejected with
  `Invalid Date`; synthetic `01/02/92` was accepted. Write Checks showed the
  numeric amount `25.00` and, after the amount field, the written-out line
  `Twenty-Five and 00/100` padded with asterisks before `DOLLARS`; Enter
  accepted the form. A stopped image captured while the check form was still
  open and before a clean File → Exit kept the account but not the transaction.
  The cold-reopen clone verified the account; the check was re-entered there,
  saved through File → Exit, and `DIR C:\DESK` listed `CHECKING.QCH` 288,
  `CHECKING.QIX` 27, `CHECKING.QML` 260, `Q.DIR` 36, and `Q.CNF` 966 bytes. An
  application relaunch in that clone and File → Open showed the 1/2/1992
  payment and `$975.00` ending balance. The application does not select an
  account automatically at launch.
- **Floppy-at-boot clone stall.** A cloned machine whose preserved configuration
  still inserted a floppy image stalled at the BIOS POST memory line until the
  floppy was ejected. Issuing `floppy:0:` at emulated ms 0 before advancing the
  clock resolved it. The preserved First Publisher baseline had no floppy image
  in its configuration and booted normally.
- **Pointer requirement.** Pointer input failed with `guest mouse diagnostic
  not found in conventional RAM` until `MDIAG.COM` was run from the root path
  where it had been copied; running `MDIAG` from `C:\FP201` returned
  `Bad command or file name`. `MOUSE` 6.00 reported `Driver already installed`.

## Queue preparation and environmental limits

Static inspection and media rebuilds were completed for the remaining queue
items, but no emulator slot was obtained for their sessions because the shared
concurrent-emulator limit of 3 was occupied throughout the campaign's later
hours. Two slots were held by uncertain reservations from earlier
investigations, one of them this campaign's earlier `quicken3`
(`res-e2a6e96a47dd`, port 8822; no live process was found, left untouched
without operator attestation) and one from another campaign; the third slot was
continuously used by another campaign's cycling machine. The campaign did not
alter the shared limit, force-release uncertain reservations, or touch other
campaigns' machines.

Prepared but not session-tested:

- **Workgroup Companion** (media and strings only; no session) — `deskwork.zip` (530,589 bytes, SHA-256
  `75e2f599a22f01922e51f94e37fbe2c03decf9d768ba9a39b6e872a4118c835d`)
  extracted and rebuilt as 1,440 KiB `workgroup-disk1.img` (38 members,
  SHA-256 `176e5c9592e0d58a91412daaeba4c56a83d79f7908f19fce5e6be9558238da75`).
  `WGSETUP.PDM` strings describe Install Network, Connection (TandyLink,
  RS-232, 3Com), Options, Servers, `X:\DRVR8530.MOD`, `X:\LANDRVR.MOD`,
  `X:\NETBIOS.MOD`, creation of `\WRKGROUP` and `\DMLINK`, and prompts for the
  diskette containing `DMLINK.CFG`. `NETSW.EXE` carries `/login`, `/logout`, and
  `tandylink` command strings. No network hardware configuration or driver was
  qualified.
- **StudyWare Physics** — `instdisk.zip` (849,824 bytes, SHA-256
  `20e77cfbda05d84fb4ffc7fef0abf200e616a7f27966c7d375f4297af343239f`)
  extracted; rebuilt 1,440 KiB `physics-disk1.img` (11 members, SHA-256
  `4209387b60089a0dfe45c3ebe38400c7bf9fee42d82b3c0ca4a16d772d8fd761`).
  Installer identifies Cliffs StudyWare 4.5 revision B (11/15/93) and default
  directory `\PHYSICS`. This was the one queue item with a session: see the
  StudyWare Physics attempt section below.
- **StudyWare GRE** — `instdisk.zip` (855,716 bytes, SHA-256
  `ae44f73ab085835af615040b1ab147dcc25ffa6b4180853c5f253ef27d3f5a21`)
  extracted; rebuilt 1,440 KiB `gre-disk1.img` (18 members, SHA-256
  `022bedb75691caa3d83a9e82bed8851386ec6a4ad0bc72bd25f2943179c161c0`).
  Installer identifies Cliffs StudyWare 4.5 revision B (2/10/93) and default
  directory `\GRE`.
- **StudyWare SAT** — `720kdsk1.zip` (661,119 bytes, SHA-256
  `aad2eb697bf5a9bf4031b1ae230743b674deaf86b04ec8f74140210a43dd362d1`) and
  `720kdsk2.zip` (337,605 bytes, SHA-256
  `d66779db0aeaa146d72116d19cb9e02429f2cbb37c0ae82e574e7c2245b1591d`)
  extracted; rebuilt `sat-disk1.img` (15 members, SHA-256
  `01807ca093ef6a0d62793d68e89d73e06bcdff291a67f2057fdc41979c00b6b8`) and
  `sat-disk2.img` (11 members, SHA-256
  `19d75f68053622b8902279b9ef181c051b394a75a6191a0bb851b27d357cbee1`), both
  720 KiB FAT12. The 360 KiB set repartitions the same payloads across three
  disks; `PARMS.TXT` describes program on A:, data on B:, graphics on B:, and
  symbols/definitions on A:. The shared Cliffs StudyWare 4.5 revision B engine
  and distinct data payloads were identified statically but not exercised.
- **StudyWare ACT, Chemistry, and Economics** and **SAT-Trainer for DeskMate**
  remain unqueued catalogue survey items; only their archive presence and
  listing-level relationship were inspected in this campaign.
- **Mavis Beacon Teaches Typing 1.31T** — `MAVIS.PDM` strings confirm the
  installed-copy 1.31T release and hardware-specific `MAVIS*.DAT` selection
  (`MAVISM.DAT`, `MAVISH.DAT`, `MAVISE.DAT`, `MAVIST.DAT`, `MAVISC.DAT`) with a
  missing/damaged `.DAT` or different-configuration message. The staging tree
  contains only `MAVISE.DAT` plus `DMVSE.RES`, `DMVST256.RES`, `DMVSTC40.RES`,
  and `MAVIS/DMCSR.R89` containing `DMVS1000` and `DMVSVGA`. Copy-protected
  distribution disks remain unavailable. The bounded alternate-display-config
  test was not started; campaign 004's code 5037 blockade is unchanged and no
  baseline was preserved.

## StudyWare Physics attempt and student-population gate

Campaign 005 installed StudyWare Physics with the vendor text-mode installer
(`A:INSTALL`): Welcome to Cliffs StudyWare, Press Enter, Hard Disk Install,
Drive C:, default subdirectory `\PHYSICS`, Continue Install. The installer
decompressed and verified 45 files totaling 693,170 bytes (`GO.PDM`,
`PHYSICS.RED`, `DRILL1`, `DRILL2`, `FPS`, `EGASTUFF`, `DMVID.EXE`, `DMVS*.RES`,
`PARMS.TXT`, `SYSTEM.DAT`, and supporting files). A premature floppy eject
produced a Verify Disk Error retry/abort prompt; reinserting the disk and
pressing `R` resumed to the completion screens, and the README view prompt was
declined. `DESK GO.PDM` then displayed:

> Enter Student Population ... you must correctly enter the student population
> of the school noted below ... three (3) attempts ... SCHOOL NAME: Eastern
> Montana Col ... SEE USER'S MANUAL: Page #19

The User's Manual needed for that population was not present in the campaign
archive, and the campaign did not guess. A later private lookup identified the
required manual as the Cliffs StudyWare User's Manual (IBM Version, Course
Reviews Version 4.3+) and the required entry on its printed page 19; the
population value remains in private evidence and was not entered in a guest. No
working screen, document, cold reopen, or registry application entry was
created. The installed tree stopped at the gate was preserved as
`applib-005-physics-20261227`; the session retained 18 captures (17 text-mode
installer frames and one 640 × 480 gate frame), none published. The queue item
remains open with this gate documented as the blocker and the located manual
edition and page recorded for a future session.

## Coverage before and after

| Measure | Base before 005 | Campaign 005 only | Change |
| --- | --- | --- | --- |
| Application library registry entries | 21 | 23 | +2 campaign packages |
| Registry remaining queue items | 7 | 5 | −2 completions; Mavis and three StudyWare/Workgroup items retained |
| Website reference image manifest entries | 266 | 278 | +12 campaign figures |
| Application profiles | 32 | 34 | +2 campaign profiles |
| Laboratory installation guides | 22 | 24 | +2 campaign guides |
| Profiles with a capture-pending placeholder | 2 | 2 | Sound and Quicken 2 (Release 4) remain placeholders |
| Ecosystem catalogue entries reconciled | — | 5 | First Publisher, Quicken, Workgroup Companion and Mavis notes updated; StudyWare Physics, GRE, and SAT entries added (63 entries total) |
| Staged reference pages in page map | 124 | 128 | +4 campaign pages |

Captures retained across the two qualified package sessions totaled 89; the
two follow-up clone sessions (First Publisher cold reopen; Quicken account cold
reopen and check-relaunch follow-up) retained 48 more, the partial StudyWare
Physics attempt retained 18, and the two aborted reopen clones retained 4 and 0
respectively (excluded from retained totals). Twelve captures were selected and
published. The shared website
manifest now holds 278 entries. New figures are listed with hashes, dimensions,
rights notes, captions, and alt text in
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
| First Publisher qualified (`firstpub`) | 34 | 8.1 min | not recorded |
| Quicken Release 3 qualified (`quicken3c`) | 55 | 13.1 min | not recorded |
| First Publisher cold reopen (`firstpub-reopen`) | 21 | 5.1 min | not recorded |
| Quicken account cold reopen and check-relaunch follow-up (`quicken-reopen3`) | 27 | 5.6 min | not recorded |
| Aborted Quick clone (`quicken-reopen`) | 4 | 1.1 min | not recorded |
| StudyWare Physics partial attempt (`physics`) | 18 | 5.2 min | not recorded |

Package sessions: 2 qualified. New installations completed: 2 (one vendor
installer with an observed exit warning, one manual copy). Native launches: 2.
Documents created: 2 (First Publisher `SYNTH01.PUB`; Quicken `CHECKING` register
with a synthetic check). Cold reopens verified: 2 (First Publisher publication
and Quicken account); the Quicken check was verified by an application relaunch
after a clean exit, not a full guest restart. Candidate baselines preserved: 4.
Published figures: 12. No improvement percentage is claimed
against earlier campaigns because their capture cadences, scope, and waits
differed.

## Prioritized remaining queue

The [registry](../../ecosystem/application-library-registry.json) is the
authority for the current queue. The remaining candidates at handoff are:

1. Workgroup Companion (media rebuilt and setup strings inspected; session not
   started).
2. StudyWare Physics (vendor install completed to `C:\PHYSICS`; launch stopped
   at the student-population gate requiring User's Manual page 19, whose correct
   Cliffs StudyWare User's Manual (IBM Version) edition and printed page 19 were
   located privately after the campaign; population value kept private; baseline
   `applib-005-physics-20261227` preserved; no working state or application
   entry).
3. StudyWare GRE (media rebuilt; session not started).
4. StudyWare SAT variants (720 KiB media rebuilt; session not started).
5. Mavis Beacon Teaches Typing 1.31T (blocked on installed-copy error 5037 and
   unavailable copy-protected distribution media; bounded alternate-config test
   not started).

## Checks run for this campaign

Local checks passed on 2026-12-27 before the campaign commit:

| Check | Result |
| --- | --- |
| `python tools/check_reference_pages.py` | Passed: 128 valid staged pages |
| `cd website && npm test` | Passed: 61 tests, 0 failures |
| `cd website && npm run build` | Passed: 139 pages written, 637 files copied |
| `python tools/audit_repository.py` | Passed: 5,926 source files and 278 documentary site images checked |
| `reuse lint` | Passed: 2,967 / 2,967 files with copyright and license information |
| `git diff --check` | Passed: no whitespace errors |

Alpenpod producer qualification for the committed revision was run after the
commit; the job identifier and receipt state are recorded in the PR body.

## Publication status

- Published: this README, the receipts JSON, two new application guides, two
  new application profiles, the updated application library overview,
  catalogue, registry, page-map, figure placement, twelve manifest-listed PNGs
  with REUSE sidecars, and startup and completion usage receipts.
- Private: original ZIP archives, manuals, rebuilt media, stopped disk images,
  installed program trees, other native documents and installed resources, raw
  captures, transcripts, driver scripts, and baseline manifests.
