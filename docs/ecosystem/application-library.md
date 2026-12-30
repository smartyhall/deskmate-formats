# DeskMate application library

For the historical reader-facing index, [browse the application library](application-catalog.md). This page retains the laboratory installation campaigns and their evidence boundaries.

This is the overview for campaigns `application-library-001`,
`application-library-002`, `application-library-003`,
`application-library-004`, and `application-library-005`, operator-authorized
installation campaigns that built reusable historical DeskMate application
environments for future research. It complements the
[ecosystem catalog](README.md) and the
[DeskMate release installation guides](deskmate-installations.md): the release
guides cover DeskMate itself, while this library covers the third-party and
companion applications that ran on it.

The library is a set of reproducible private guest baselines plus published,
independently authored records of how each baseline was produced and what was
observed. Commercial media, installed program trees, protected resources, ROMs,
disk images, and raw capture sequences stay outside Git. Each application has a
machine-readable entry in the
[application library registry](application-library-registry.json); this page
explains the method and the states those entries record.

## What the campaign produced

| Application | Release observed | Architecture | Qualification |
| --- | --- | --- | --- |
| DeskMate host environment | 03.05.00, nine-disk TVDog set | Native DeskMate environment | Installed, sealed baseline |
| Sierra HomeWord II | 1.20 (1990 media) | Native module on a bundled runtime | Installed, smoke-tested, save and cold reopen |
| Lotus Spreadsheet | 1.0 (`LOTUS-DM`, 1989-1990 files) | Native module plus standalone launcher | Installed, smoke-tested, native save |
| Express Publisher | 1.00, runtime 03.05.00 | Standalone distribution with its own DeskMate runtime | Installed, launched, page edited. The save-and-reopen workflow was later completed by graphical input qualification 001 (separate evidence; see below). |
| Quicken 2.0 | Release 4 media (`quicken2.zip`, `Q.PDM` dated 1989-10-19) | Standalone `INSTALL.COM` with runtime 03.02 | Blocked: installer stopped at its splash; archive lacks the program disk 2 that `Q.PDM` requests |

Detailed procedures live on the subordinate pages:

- [DeskMate 3.05 host environment](application-library-desk305-host.md)
- [HomeWord II 1.20](application-library-homeword-ii.md)
- [Lotus Spreadsheet 1.0](application-library-lotus-spreadsheet.md)
- [Express Publisher 1.00](application-library-express-publisher.md)
- [Quicken 2.0, blocked installation](application-library-quicken-2.md)

The second campaign added four more environments, three of them with a
verified native document and one launch-only, each with its own subordinate
page:

- [Q&A Write 1.00](application-library-qawrite.md)
- [MemoryMate 1.0](application-library-memorymate.md)
- [Form Finisher 1.01](application-library-form-finisher.md)
- [Print Magic 1.1, launched only](application-library-print-magic.md)

The third campaign added five environments across games, music, publishing,
backup, and education, and revisited Print Magic with a working editor
session. Each new package has its own subordinate page:

- [Solitaire and Poker](application-library-solitaire-poker.md)
- [Music Studio 3](application-library-music-studio-3.md)
- [Instant Pages 1.0](application-library-instant-pages.md)
- [Backup Pro 1.0](application-library-backup-pro.md)
- [Alge-Blaster Plus 1.3](application-library-alge-blaster-plus.md)
- [Print Magic 1.1](application-library-print-magic.md) (follow-on session;
existing guide updated)

The fourth campaign added eight environments across databases, writing,
charting, finance, outlining, home organization, automation, and reference, and
attempted one installed-copy package that remained blocked. Each new package
has its own subordinate page:

- [filePro](application-library-filepro.md)
- [RightWriter 3.2](application-library-rightwriter.md)
- [Business Graphs 1.04](application-library-business-graphs.md)
- [Personal Financial Assistant 1.04](application-library-financial-assistant.md)
- [Outliner 1.05](application-library-outliner.md)
- [Retail Home Organizer](application-library-home-organizer.md)
- [Macro Companion](application-library-macros.md)
- [Thesaurus Companion](application-library-thesaurus.md)

### Second campaign additions

Campaign `application-library-002` used the graphical input facility qualified
in PR #229 to drive the applications' own interfaces. Its table is kept
separate so that the 001 states above stay as that campaign recorded them.

| Application | Release observed | Architecture | Qualification |
| --- | --- | --- | --- |
| Q&A Write | 1.00 (`QWD.zip`, single program disk) | Native module on the host runtime | Manual copy of verified media, native letter, verified cold reopen |
| MemoryMate | 1.0 (`MEMODM.zip`) | Native module with index and record files | Manual copy of verified media, one verified synthetic record, verified cold reopen and search |
| Form Finisher | 1.01 (`program.zip`) | Native module with `.FFD` forms | Manual copy of verified media, one-field form, verified cold reopen |
| Print Magic | 1.1 (`pm.zip`) | Native module with artwork and font resources | Manual copy of verified media, native launch, no document; input path unresolved |
| Express Publisher | 1.00, 001 installation reused | Standalone distribution with bundled runtime | Follow-on clean page, application-written `UNTITLED.EPD` renamed to `SYNTH02.EPD`, verified cold reopen |

### Third campaign additions

Campaign `application-library-003` explored breadth rather than document
completion. It installed five new packages from fresh clones of the sealed 001
host, captured working interfaces and menus, and published 16 representative
screens across six profiles (the five new packages plus Print Magic). No new
document was written in this campaign.

| Application | Release observed | Architecture | Qualification |
| --- | --- | --- | --- |
| Solitaire and Poker | No release number printed; 1991 component copyrights | Standalone distribution with bundled runtime resources | Manual copy of verified media, native Solitaire and Poker launch, partial functional testing |
| Music Studio 3 | 3.0 (`disk1.zip` and `disk2.zip`) | Standalone distribution with bundled runtime and sample songs | Manual copy of verified media, native launch, bundled `BOSSA.MSS` opened |
| Instant Pages | 1.0 (`instant.zip`) | Standalone distribution with bundled runtime and templates | Manual copy of verified media, native launch, bundled invoice template opened |
| Backup Pro | 1.0 (`bp-720k.zip`) | Standalone distribution with bundled runtime | Vendor installer completed to `C:\BP`, native launch, main window and menus |
| Alge-Blaster Plus | 1.3 (`program1.zip`, `program2.zip`, `datadisk.zip`) | Standalone education distribution with bundled runtime | Manual copy of verified media, native launch, Example 1 lesson and menus |
| Print Magic | 1.1 (`pm.zip`), existing 002 baseline reused | Native module with artwork and font resources | Follow-on editor session: text committed to card, File menu and Load Graphic picker; no saved document, disk unchanged |

In the registry the four manual-copy packages from this campaign carry
`installed: false` with `manual_copy_installation: true`; Backup Pro carries
`installed: true` because its vendor installer reported completion. Print
Magic keeps its 002 baseline identity and gains a follow-on observation for the
003 session. No package in any campaign reached independent canonical
qualification.

### Fourth campaign additions

Campaign `application-library-004` broadened coverage to eight more priorities
from the queue and tested the installed-copy Mavis Beacon package without
qualifying it. It published 20 representative screens across eight new profiles
and eight new guides, and preserved eight new candidate baselines. The Outliner
session saved one synthetic outline, later cold-reopen verified from a
disposable clone, and the Macro Companion session persisted one synthetic macro
record; both files are published as byte-exact fixtures.

| Application | Release observed | Architecture | Qualification |
| --- | --- | --- | --- |
| filePro | Runtime banner 03.03.01; product version not displayed | Native module on host runtime; two-volume vendor installer plus manual runtime supplement | Vendor installer completed to `C:\FPDM`; runtime files copied manually; native launch and bundled `HOMEINV` workspace |
| RightWriter | 3.2 (April 1989) | Native module with bundled runtime resources and batch installer | Vendor installer completed to `C:\RWRITER`; native launch; bundled `TEST.DOC` analyzed, reported `TEST.out` not verified |
| Business Graphs | 1.04 (7/24/1990) | Compressed `.SML` distribution with Star installer and `UNCMP.EXE` | Manual copy and decompression in `C:\BGRAPH`; demo, synthetic data grid, bundled `GRFDEMO1.GRF` sample |
| Personal Financial Assistant | 1.04 (9/12/1991) | Compressed `.SML` distribution with Star installer and `UNCMP.EXE` | Manual copy and decompression in `C:\PFA`; Loan Payment calculator |
| Outliner | 1.05 (8/21/1990) | Compressed `.SML` distribution with Star installer and `UNCMP.EXE` | Vendor installer completed to `C:\OUTLINER`; synthetic `LAUNCH.OUT` saved and cold-reopen verified; bundled `LANGUAGE.OUT` opened after partial-name entry |
| Retail Home Organizer | Retail; release not printed | Native modules with shared runtime and `TOOLSLCT.PDM` selector | Manual union copy of three retail disks in `C:\HOME`; selector, CookBook recipe card, Expense Itemizer |
| Macro Companion | Release not printed | Native accessory installed into shared `C:\DESKMATE` | Vendor installer completed; Desktop accessory route; synthetic Alt+C macro listed and `\MACROS.DAT` extracted as fixture; playback not verified |
| Thesaurus Companion | Release not printed | Resource and dictionary files copied into host `C:\DESKMATE` | Manual copy replacing host `DMTHES.RES` stub; Text Thesaurus lookup and substitution |
| Mavis Beacon Teaches Typing | 1.31T installed copy | Installed-copy ZIP; copy-protected distribution unavailable | Blocked: code 5037 hardware-configuration error on RSX VGA; no baseline |

In the registry the four manual-copy packages (Business Graphs, Personal
Financial Assistant, Retail Home Organizer, Thesaurus Companion) carry
`installed: false` with `manual_copy_installation: true`. filePro carries
`installed: true` for its completed vendor installer, with a recorded manual
runtime supplement; RightWriter, Outliner, and Macro Companion carry
`installed: true`. Mavis Beacon has no registry application entry because no
installation was qualified; its two attempts are recorded in the
[004 receipts](../evidence/application-library-004/README.md).

### Fifth campaign additions

Campaign `application-library-005` qualified two queued products, First
Publisher 2.01 and Quicken 2.0 Release 3, verified First Publisher's publication
and Quicken's CHECKING account by cold reopen from disposable clones, verified
Quicken check persistence across a clean exit and application relaunch in the
follow-up clone, and attempted the installed StudyWare Physics package. It published 12
representative screens across two updated or new profiles and guides, and
preserved four candidate baselines (the two packages, the Quicken persistence
follow-up, and the StudyWare Physics gate state).

| Application | Release observed | Architecture | Qualification |
| --- | --- | --- | --- |
| PFS: First Publisher | 2.01 (1987-1988 bundled files; `C:\FP201`) | Standalone application directory with bundled 03.02-era runtime resources; no vendor installer on the examined disks | Manual copy of three verified disks to `C:\FP201`; native launch; Font, Style, Baselines, Art, and File menus; synthetic `SYNTHETIC FLYER` line; `SYNTH01.PUB` saved and cold-reopen verified |
| Quicken 2.0 Release 3 | 2.0 Release 3 (`QDM.zip`, `Q.PDM` dated 1989-04-11) | Vendor `INSTALL.PDM` installation into `C:\DESK`; module on host 03.05 runtime | Vendor installer completed with an observed exit-time floppy warning; synthetic `CHECKING` account cold-reopen verified; Write Checks form; `25.00` check re-entered in the follow-up clone, persisted after a clean File Exit, and shown after an application relaunch |
| StudyWare Physics (attempted) | 4.5 revision B (11/15/93) | Cliffs StudyWare text installer and decompressor; `GO.PDM` module under DeskMate | Vendor installer completed to `C:\PHYSICS` (45 files, 693,170 bytes); `DESK GO.PDM` stopped at the student-population gate for Eastern Montana Col requiring User's Manual page 19, which was not in the campaign archive (its correct edition and printed page were later located privately); no working state, no application entry |

First Publisher has no vendor installer on the examined disks; its environment is
a manual copy of the three verified disks (21, 32, and 16 files), and the
registry entry carries `installed: false` with `manual_copy_installation: true`.
Quicken Release 3 completed its vendor installer and carries `installed: true`;
the installer displayed `Install Failed: MS-DOS Install must be run from a
floppy disk drive` on exit after `INSTALLATION COMPLETE`, so the start of that
install is qualified with the warning recorded rather than a claim of a silent
finish. Quicken Release 3 is a separate registry entry from the blocked
Release 4 installation (`quicken2.deskmate.200-release4`), which remains
unqualified. StudyWare Physics has no registry application entry because no
working screen was reached; its installation and gate are recorded in the
[005 receipts](../evidence/application-library-005/README.md).

The workgroup, GRE, SAT, and Mavis queue items were prepared statically but no
emulator session was started for them: the shared concurrent-emulator limit of
3 stayed occupied, including by this campaign's earlier uncertain `quicken3`
reservation and another campaign's uncertain reservation. Their states below
remain untested or blocked.

For the second campaign, the registry lists four new packages with
`installed: false` and `manual_copy_installation: true`, which is what
separates them from the 001 entries where the vendor installer reported
completion. Each of the five new
evironments is a smoke-tested stopped image, not a clean installation;
[the baseline section](#what-the-002-baselines-represent) records what each one
contains.

No package in any of these campaigns reached independent canonical
qualification. The vendor-installer state differs between the campaigns: Application Library 001
completed the original installation procedures for the DeskMate 03.05.00 host,
HomeWord II 1.20, Lotus Spreadsheet 1.0, and Express Publisher 1.00, while the
four newly installed packages in Application Library 002 are manual copies of
verified media and do not claim a completed vendor installer.

## Qualification states

The campaign uses the same evidence discipline as the release guides, with
distinctions that matter when a future agent picks an environment. These are
the states the registry records per application:

1. **Verified media** — an archive in the private TVDog mirror matches its
   transfer receipt by size and SHA-256.
2. **Inspected installer** — the installer was listed or run far enough to
   identify its model, choices, and media order.
3. **Installed** — the installer reported completion and the destination
   directory holds the program tree.
4. **Native launch** — the application reached its own interface in a
   disposable guest.
5. **Partial functional testing** — a representative native workflow was
   exercised, but not to a completed artifact.
6. **Native document creation** — the application itself wrote a document from
   fictional data.
7. **Cold reopen** — the application reopened that document after a full
   restart, or the campaign records that this was not verified.
8. **Candidate baseline preserved** — a stopped image, manifest, hashes, and
   installation record exist for review in private storage.
9. **Independent canonical qualification** — a second party reproduced and
   reviewed the environment. **No application in this campaign has reached
   this state.**

A package can stop at any step without invalidating the earlier ones, and the
registry records each state separately rather than as one label. Express
Publisher is installed, launched, and partially tested, but this campaign
produced no native document (campaign 002 later saved a clean EPD, below);
Lotus has a document but no verified cold reopen from this campaign; HomeWord II reaches
native document creation and cold reopen. None is canonical.

### Follow-on observations from other campaigns

The states above describe what this campaign verified. Two workflows that
Application Library 001 recorded as unachieved were later completed in a
separate campaign, graphical input qualification 001 (pull request #229): it
reopened the Lotus worksheet through the application's own File → Open file
list, and it wrote and cold-reopened a native Express Publisher `.EPD`
document. The Express document itself is not clean — its stored text is a
duplicated fragment, `SYNTHETIC POINTNTHETIC PAGE`, an application-side
entry artefact from that session — so it confirms the save-and-reopen workflow,
not a correctly composed page. Those results are recorded on the two
application pages as follow-on observations. They belong to that campaign, they
were not produced here, and the states recorded for this campaign are
unchanged.

Campaign `application-library-002` then completed the Express Publisher
workflow: it composed a single text frame on an otherwise clean page, let the
application write the page under the filename that its Save As dialog offered
(`UNTITLED.EPD`, 3,572 bytes), renamed that file to `SYNTH02.EPD` in DOS
because the dialog's name field holds a fixed caret position, and reopened it
cold through the application's own Open dialog. The saved bytes have SHA-256
`f19d88cd521b0bbf57f28801a4caa810cd9c4409f5768da83e8ec526d4c79d9e` and store
the intended line at offset 3345, so the duplicated-fragment defect recorded
above is an artefact of the earlier session and not a property of the
application's save path. The campaign does not claim that the application
accepted the requested filename. The 002 baseline is
`applib-002-express-20261128`; the 001 states stay unchanged.

Campaign `native-installer-navigation-002` then separated registration from
installation for the Q&A Write package: the Desktop `Install` command only
registers the floppy's menu, the vendor `INSTALL.PDM` still aborts at its disk
check, and the vendor-installed state remains `installed: false`. That campaign
also measured menu activation in four titles and the F7 Desktop menu's
keyboard and row geometry; see its
[report](../research/native-installer-navigation-002.md) and the runbook's
[application-specific
recipes](../research/graphical-automation-runbook.md#10-application-specific-navigation-recipes).
No installation state recorded here changed.

Campaign `application-discovery-002` then built three representative desktop environments on
clones of these baselines and qualified one of them in a visible window. Its
[report](../research/application-discovery-002.md) and
[evidence index](../evidence/application-discovery-002/README.md) cover the populated 1992
Desktop, the visible repeat that typed and saved a document inside bundled Text, the blocked
small-business and publishing roles, and the images this guide's section below draws on. No
installation state recorded here changed.

## Host environment and baselines

All installations started from the same verified DOS 5.00 baseline and one
machine profile, so results are comparable:

- Emulator: 86Box 7.0 automation build, SHA-256
  `e7e1244588ea721aa239564a43fa2636611ae965ea8431672fdc06d8c12c280d`,
  controlled only through its authenticated loopback socket.
- Machine: `tandy1000rsx`, i386SX at 25 MHz, 4,096 KiB RAM, internal video and
  sound, `fdd_01_type = 35_2hd`, 54,525,952-byte IDE disk.
- Parent baseline: `rsx-dos5-pristine-20261104` (Tandy MS-DOS 5.00).
- Campaign host: DeskMate 03.05.00 installed from the nine-disk TVDog set and
  sealed as `applib-001-host-desk305-20261128`, disk SHA-256
  `cd530f8f9cbb7fd550d5af69632bdb0480d5eca0a5426c654bcb58d40cb32e41`.

Each application machine is a clone of the sealed host, so the DeskMate 3.05
research environment is never overwritten with a bundled 3.02 or 3.03 runtime.
Where a distribution carries its own runtime, that runtime is installed into
the application directory and preserved there; see
[Express Publisher](application-library-express-publisher.md).

Stable baseline identifiers follow
`applib-<campaign>-<product>-<date>`; the registry records the matching private
directory name. Private baselines live under the campaign's private laboratory
storage, not in this repository.

### What the 002 baselines represent

The five Application Library 002 environments are **smoke-tested states, not
untouched installations**. Each one stopped after its representative workflow,
so four of them contain the synthetic document their workflow produced; Print
Magic produced none, so its image holds the installation and no document. The
Express Publisher image also carries the font files installed at its first
launch. None of them is a clean post-installation copy, and the campaign did not
preserve a separate clean install state for any package. A future agent that
needs a pristine application tree should re-run the documented procedure rather
than present these images as untouched.

Enumerated from the stopped images, the installed directories hold:

| Baseline | Parent | Directory | Files | Bytes | Synthetic artifact inside |
| --- | --- | --- | --- | --- | --- |
| `applib-002-qawrite-20261128` | `applib-001-host-desk305-20261128` | `C:\QWD` | 20 | 519,410 | `SYNTH01`, 1,031 bytes |
| `applib-002-memorymate-20261128` | `applib-001-host-desk305-20261128` | `C:\MEMO` | 34 | 682,966 | `MEMODATA.KEY`, `MEMODATA.XXT` |
| `applib-002-formfinisher-20261128` | `applib-001-host-desk305-20261128` | `C:\FORMFIN` | 39 | 694,393 | `SYNTHFRM.FFD`, 128 bytes |
| `applib-002-printmagic-20261128` | `applib-001-host-desk305-20261128` | `C:\PRINTMAG` | 66 | 673,089 | none |
| `applib-002-express-20261128` | `applib-001-express` working machine | `C:\EXPRESS` | 168 | 2,870,558 | `DOCS\SYNTH02.EPD`, 3,572 bytes |

Excluding those artifacts, the program-file subtotals are 19 files and
518,379 bytes in `C:\QWD`, 32 files and 654,556 bytes in `C:\MEMO` with two
data files, and 38 files and 694,265 bytes in `C:\FORMFIN`.

Each stopped image is accompanied by a private manifest recording the parent
identity and disk hash, the machine profile, the image size and SHA-256, the
configuration hash, and the NVR files. Application Library 001 reported 162
files and 2,798,696 bytes for the Express Publisher installation; the 002
figure is higher, and the difference is partly accounted for by the three
first-launch font files and the synthetic document, with the remainder not
itemised. All five stopped-image identities are listed in the
[002 receipts](../evidence/application-library-002/qualification-receipts.json).

### What the 003 baselines represent

The five Application Library 003 environments are also **smoke-tested session
states, not untouched installations**. Each was cloned from the sealed 001
host, installed from verified rebuilt media, driven through its working
screens, and stopped before copying the baseline. None contains a synthetic
document written by this campaign. The Alge-Blaster Plus image records the
synthetic first name `ALEX` in its session, though whether the application
wrote a student record to disk was not verified. The Backup Pro image retains
the unused `C:\BACKUP` staging copy left by the earlier raw-copy attempt;
the installed tree is `C:\BP`. The Music Studio image includes the bundled
sample songs and the full two-disk program tree. Print Magic was not
reinstalled: campaign 003 cloned the 002 baseline and stopped with disk
SHA-256 `2d96a7a40b3151b473c4150dd6b8eb8b13a923af1cce2ce5d1e022e49fb9f5e5`,
identical to the 2026-11-28 baseline, so no new Print Magic baseline was
created. The stopped images or observed directories hold:

| Baseline | Parent | Directory | Files | Bytes | Session artifacts inside |
| --- | --- | --- | --- | --- | --- |
| `applib-003-solitaire-20261215` | `applib-001-host-desk305-20261128` | `C:\SOL` | 25 | 540,699 | none |
| `applib-003-musicstudio-20261215` | `applib-001-host-desk305-20261128` | `C:\MUSIC` | 43 | 708,569 | none; bundled `BOSSA.MSS` opened without editing |
| `applib-003-instantpages-20261215` | `applib-001-host-desk305-20261128` | `C:\IPAGES` | 43 root files plus template subdirectories | 446,882 root bytes | none |
| `applib-003-backuppro-20261215` | `applib-001-host-desk305-20261128` | `C:\BP` | not enumerated in public receipts | not enumerated | unused `C:\BACKUP` staging copy from the earlier raw-copy attempt |
| `applib-003-algeblaster-20261215` | `applib-001-host-desk305-20261128` | `C:\ALGE` | 123 | 795,169 | synthetic first name `ALEX` entered; student-file persistence not verified |

The 003 stopped-image hashes, parents, and media identities are in the
[003 receipts](../evidence/application-library-003/qualification-receipts.json).

### What the 004 baselines represent

The eight Application Library 004 environments are also **smoke-tested session
states, not untouched installations**. Each was cloned from the sealed 001 host,
installed or copied from verified rebuilt media, driven through its working
screens, and stopped before preserving the baseline. The Outliner image
contains the synthetic document `LAUNCH.OUT` (882 bytes), extracted offline and
cold-reopen verified from a disposable clone; the Macro Companion image also
contains the synthetic macro record `C:\DESKMATE\MACROS.DAT` (48 bytes),
extracted offline. Both files are published under
`tests/fixtures/application-generated/`. The RightWriter image may contain a
reported `TEST.out` that was not independently verified. Mavis Beacon produced no baseline. The early trial
clones for Business Graphs and Personal Financial Assistant were replaced by
the qualified sessions and were not preserved. The stopped images hold:

| Baseline | Parent | Directory | Files | Bytes | Session artifacts inside |
| --- | --- | --- | --- | --- | --- |
| `applib-004-filepro-20261217` | `applib-001-host-desk305-20261128` | `C:\FPDM` | 39 | 1,096,500 | vendor core plus manual runtime supplement; `C:\DESKMATE\FILEPRO.CFG` 33 bytes |
| `applib-004-rightwriter-20261217` | `applib-001-host-desk305-20261128` | `C:\RWRITER` | 18 | 690,821 | vendor-installed; reported `TEST.out` not independently verified |
| `applib-004-bgraphs2-20261217` | `applib-001-host-desk305-20261128` | `C:\BGRAPH` | 26 | 599,911 | manual copy decompressed with `UNCMP.EXE`; no graph saved |
| `applib-004-pfa2-20261217` | `applib-001-host-desk305-20261128` | `C:\PFA` | 14 | 389,037 | manual copy decompressed with `UNCMP.EXE`; no data saved |
| `applib-004-outliner-20261217` | `applib-001-host-desk305-20261128` | `C:\OUTLINER` | 8 | 221,563 | synthetic `LAUNCH.OUT` 882 bytes (published fixture, cold-reopen verified) and `OUTLINER.CFG` 424 bytes |
| `applib-004-homeorg-20261217` | `applib-001-host-desk305-20261128` | `C:\HOME` | 58 | 1,307,483 | union manual copy of three retail disks; no record saved |
| `applib-004-macros-20261217` | `applib-001-host-desk305-20261128` | `C:\DESKMATE` | shared tree; not enumerated | shared tree; not enumerated | shared help and setup components upgraded; synthetic macro listed; `MACROS.DAT` 48 bytes (published fixture); playback not verified |
| `applib-004-thesaurus-20261217` | `applib-001-host-desk305-20261128` | `C:\DESKMATE` | shared tree; not enumerated | shared tree; not enumerated | host `DMTHES.RES` stub replaced and backed up as `DMTHES.OLD`; unsaved Text substitution |

The 004 stopped-image and configuration hashes, parents, and media identities are
in the [004 receipts](../evidence/application-library-004/qualification-receipts.json).

### What the 005 baselines represent

The four Application Library 005 environments are **smoke-tested session states,
not untouched installations**. Three were built on clones of the sealed 001 host
(First Publisher, Quicken Release 3) or of a campaign-005 baseline (the Quicken
follow-up); the fourth is the installed StudyWare Physics tree stopped at its
entrance gate. The First Publisher image contains `C:\FP201\SYNTH01.PUB` (3,041
bytes) and `DMCSR.CFG` (93 bytes), and a disposable clone cold-booted and
reopened the publication natively. The Quicken base image contains the installed
module and the created `CHECKING` account but not the check because the session
stopped while the check form was open before a clean File Exit; the follow-up
image cold-booted with that account, and contains the register files with the
re-entered synthetic check persisted after a clean File Exit and shown after an
application relaunch. No guest restart after the check was saved was tested.
The StudyWare Physics image contains the complete `C:\PHYSICS` install but no
working state was reached. Mavis Beacon produced no new baseline. The stopped
images hold:

| Baseline | Parent | Directory | Files | Bytes | Session artifacts inside |
| --- | --- | --- | --- | --- | --- |
| `applib-005-firstpub-20261227` | `applib-001-host-desk305-20261128` | `C:\FP201` | 73 | 1,967,015 | manual copy of three verified disks; synthetic `SYNTH01.PUB` 3,041 bytes and `DMCSR.CFG` 93 bytes; bundled samples untouched |
| `applib-005-quicken3c-20261227` | `applib-001-host-desk305-20261128` | `C:\DESK` | 10 | 345,091 | vendor-installed `Q.PDM`, `Q.HLP`, `QCHECKS.DAT`; created account; transaction not present at stop |
| `applib-005-quicken-reopen3-20261227` | `applib-005-quicken3c-20261227` | `C:\DESK` | 10 | 345,091 | follow-up clone cold-booted with the `CHECKING` account; check re-entered, saved on clean File Exit, and verified after application relaunch |
| `applib-005-physics-20261227` | `applib-001-host-desk305-20261128` | `C:\PHYSICS` | 45 | 693,170 | Cliffs StudyWare Physics 4.5 revision B vendor install; launch stopped at the student-population gate; no working state |

The 005 stopped-image and configuration hashes, parents, and media identities are
in the [005 receipts](../evidence/application-library-005/qualification-receipts.json).

## Installation architectures observed

The queue is not homogeneous, and the differences decide which procedure a
future agent needs:

- **Native module on an existing DeskMate runtime.** Lotus Spreadsheet installs
  a `.PDM` module and resources that the DeskMate runtime loads.
- **Distribution with a bundled runtime.** Express Publisher installs a
  complete DeskMate 03.05.00 runtime plus its own `.PDM`, launcher, and fonts
  into `C:\EXPRESS`, and runs without an existing DeskMate installation.
- **Standalone installer expecting application-specific media.** Quicken 2.0
  ships `INSTALL.COM` for runtime 03.02 and expects a program disk that the
  preserved archive does not contain.
- **File-set distribution without a factory disk layout.** HomeWord II arrived
  as a 7-Zip set of extracted 5.25-inch 360 KiB disks; the working media were
  rebuilt from the same file contents.
- **Compressed `.SML` distribution with Star installer and `UNCMP.EXE`.**
  Business Graphs, Personal Financial Assistant, and Outliner arrive as `.SML`
  files with a Star installer and a bundled decompressor. The installer
  completed for Outliner; it stalled at the first copy step for Business Graphs
  and Personal Financial Assistant, where copying the rebuilt floppy and running
  `UNCMP.EXE` qualified the package.
- **Native accessory installed into the shared host tree.** Macro Companion
  installs into `C:\DESKMATE` through the DeskMate installer and upgrades shared
  help and setup components.
- **Resource-copy companion into the host.** Thesaurus Companion has no vendor
  installer; three files overwrite a host stub in `C:\DESKMATE`.

The DeskMate Desktop's own `Install` command is not one of these architectures,
because it installs nothing. It reads the floppy's `DESKTOPD.CFG`, adds that
menu definition to `DESKTOP.CFG`, and copies no program files; a menu whose
program is absent therefore appears with an empty panel. Campaign
`native-installer-navigation-002` measured the registration (1,070 → 1,125
bytes: the floppy's menu fields written into an empty slot and one 55-byte
record appended) and separated it from vendor installer
invocation, media selection, file copying and runtime configuration in its
[report](../research/native-installer-navigation-002.md#the-five-stages-separated).

## Media reconstruction

Two packages needed new media before an original installer could run:

- The nine-disk DeskMate 03.05 set was distributed as flat file sets. The
  campaign built nine labelled 720 KiB FAT12 images with
  [`tools/experimental/application_library_media.py`](../../tools/experimental/application_library_media.py),
  which shares its FAT12 writer with the release media tool and adds directory
  sources, explicit geometry, and a hash receipt.
- HomeWord II's original 360 KiB images could not be mounted after the drive
  geometry changed: the BIOS reported invalid configuration information and the
  machine looped on floppy boot. The original images remain the media identity
  of record, and the working 720 KiB images were rebuilt from their exact file
  contents, not from a different distribution.

Campaign 003 rebuilt 720 KiB FAT12 images from flat file sets for its five new
packages: Solitaire and Poker (one disk), Music Studio 3 (two disks), Instant
Pages 1.0 (one disk, retaining its template subdirectories), Backup Pro 1.0
(one disk), and Alge-Blaster Plus 1.3 (three disks). The same rule applies:
those working media are disposable inputs, and the private archive bytes
remain authoritative.

Campaign 004 rebuilt 720 KiB FAT12 images from its private archive file sets.
filePro used two volumes, RightWriter rebuilt three 360 KiB originals as 720 KiB
images, and Home Organizer used three retail disks. The Macro Companion's first
rebuild was rejected by the vendor installer for a master disk-label mismatch;
rebuilding with the FAT label `MACRO ACCES` from `LABEL.LBL`'s master name
`MACRO ACCESSORY` passed the check.

Rebuilt media are disposable inputs, not preservation copies. The original
archive bytes and their hashes stay authoritative.

## Runtime configuration findings

Express Publisher's runtime refuses to load unless `CONFIG.SYS` contains a
`FILES=20` statement. A larger value such as `FILES=30` still failed, and the
runtime did not accept the same statement when it followed device drivers. The
working configuration placed `FILES=20` first. The exact test is recorded on
the [Express Publisher page](application-library-express-publisher.md); treat
it as an observed runtime requirement rather than documented behavior.

Backup Pro 1.0 supplied the campaign's one completed vendor installer:
`A:\INSTALL` (`DS Backup Installation Program Version 1.02T`) copied the
standalone tree to `C:\BP` and renamed the source `.RQS` runtime resources to
`.RRS`. An earlier manual copy left the `.RQS` names and could not start the
bundled runtime; the vendor installer's rename step is therefore part of the
qualified procedure. Its text-mode list controls accepted only the extended
arrow scancodes `0x150` and `0x148`, not the plain `0x50` and `0x48` codes, and
needed a short delay between taps. The [Backup Pro guide](application-library-backup-pro.md)
records the full prompt sequence.

### Campaign 004 installer and runtime conventions

- **Four vendor installers completed, four packages were manual copies.**
  filePro, RightWriter, Outliner, and Macro Companion completed their vendor
  installers; Business Graphs, Personal Financial Assistant, Home Organizer,
  and Thesaurus Companion were manually copied. filePro is a hybrid: its vendor
  installer wrote the core tree and `FILEPRO.CFG` but omitted runtime interpreter
  files, which were copied from volume 1 into `C:\FPDM`.
- **RightWriter's batch installer depends on the current drive.** Running
  `INSTALL` from `C:` produced `Bad command or file name` because the installer
  looks for `FILETEST.EXE` outside the batch directory. Changing to `A:` and
  running `INSTALL C:\RWRITER` completed across disks 1, 2, and 1.
- **Star `.SML` installers.** Business Graphs and Personal Financial Assistant
  stalled at `Copying File: Graph.pdm` and `Copying File: Pfa.pdm`, respectively.
  Outliner's installer completed when each file was accepted with Enter and the
  destination changed to `C:\OUTLINER`; it skipped DeskMate 88 resources.
- **Disk-label check.** Macro Companion's `INSTALL.PDM` rejected a rebuilt disk
  whose label did not match `LABEL.LBL`'s master name `MACRO ACCESSORY`; the
  corrected FAT label `MACRO ACCES` passed. The installed message was
  `The Macro Companion has been installed.`
- **Shared host tree updates.** Macro Companion upgraded shared help and setup
  components in `C:\DESKMATE`. Thesaurus Companion replaced the host's
  1,704-byte `DMTHES.RES` stub with an 18,718-byte resource, keeping the host
  `DICT.SPL` and a backup of the stub as `DMTHES.OLD`; both remain in separate
  disposable baselines.
- **Retail Home Organizer has no product installer on the examined disks.** The
  kitchen/install disk's `INSTALL.PDM` is the general DeskMate system installer
  and was not used. Each of the three retail disks carries the same
  `TOOLSLCT.PDM` and shared runtime files; copying their union into `C:\HOME`
  qualified the selector, CookBook, recipe card, and Expense Itemizer.
- **Mavis Beacon installed copy was blocked.** `MAVIS.PDM` is version 1.31T. On
  the RSX VGA clone `MAVIS` terminated with code 5037 reporting that it was
  installed for a different hardware configuration; retrying with the host
  `DESK.EXE` and copied `DMVS*.RES` produced the same error. Copy-protected
  distribution media were not available.
- **Menu and dialog conventions.** Function-key accelerators and mnemonic
  letters reached the principal menus across all eight qualified titles. Typing
  `LAUNCH` in Outliner's Save dialog wrote `LAUNCH.OUT` at 882 bytes; typing
  only `LAUNCH` in the later Open dialog opened the bundled `LANGUAGE.OUT`,
  while a disposable-clone reopen entering the full filename `LAUNCH.OUT`
  displayed the saved outline. No per-gesture pointer receipt was retained.

### Campaign 005 installer and runtime conventions

- **First Publisher is a manual copy with bundled runtime resources.** The
  three verified disks carried 21, 32, and 16 files. Setting `DMCONFIG` to
  `C:\FP201` and running `FP` opened `First Pub - C:\FP201\NEW.PUB`. The Save
  dialog reached from the File menu and from File → Exit offered Pub, Mac, and
  Txt formats; a first attempt named `FLYER` reached the replace prompt for the
  bundled `FLYER.PUB` (`FLYER PUB 7597`, 1988) and was not confirmed. Saving as
  `SYNTH01` from File → Exit wrote `C:\FP201\SYNTH01.PUB` (3,041 bytes) and
  `DMCSR.CFG` (93 bytes). In the cold-reopen clone the File → Open arrow keys
  did not move the visible file list; clicking the Path field, replacing
  `C:\FP201\*.pub` with `SYNTH01.PUB`, and pressing Enter opened the saved
  publication with the title `First Pub - C:\FP201\SYNTH01.PUB`.
- **Quicken Release 3 install and input.** `A:\INSTALL` displayed only a
  message; `DESK A:\INSTALL.PDM` opened the real installer. The Begin
  Installation radio selection did not move on plain `0x50` arrow and space;
  the extended down scancode `0x150` then `space` selected Install on hard disk.
  After the default `\DESK` and Billminder choices, `INSTALLATION COMPLETE` was
  shown, followed on exit by `Install Failed: MS-DOS Install must be run from a
  floppy disk drive`. `Q.PDM` (304,096), `Q.HLP` (33,301), and `QCHECKS.DAT`
  (6,117) were present; `AUTOEXEC.BAT` gained `billmind /c=C:\DESK` with no
  `BILLMIND.EXE` in `C:\DESK`. The release rejected the host 2026 date with
  `Invalid Date` and accepted synthetic `01/02/92`.
- **Quicken persistence requires a clean exit.** The original stopped image
  kept the `CHECKING` account but not the 25.00 check because the check form was
  still open at stop. The cold-reopen clone verified the account; the check was
  re-entered there, exiting through File → Exit persisted it, and an application
  relaunch (not a guest restart) showed the 1/2/1992 payment and `$975.00`
  ending balance. The application does not select an account at launch; the
  account was opened through File → Open.
- **Floppy-at-boot clone stall.** A cloned machine whose preserved
  configuration still inserted a floppy image at boot stalled at the BIOS POST
  memory line until the floppy was ejected. Issuing `floppy:0:` at emulated
  ms 0 before advancing the clock avoided it.
- **StudyWare Physics text installer gate.** `A:INSTALL` ran a text-mode Cliffs
  StudyWare installer with Hard Disk Install, drive C:, and default `\PHYSICS`
  choices; it decompressed 45 files and 693,170 bytes. `DESK GO.PDM` then showed
  the `Enter Student Population` gate for `Eastern Montana Col`, requiring the
  population from User's Manual page 19 (not present in the archive) with three
  attempts allowed; the campaign did not attempt a guess.
- **Pointer diagnostic path.** Pointer control failed with `guest mouse
  diagnostic not found in conventional RAM` until `MDIAG.COM` was run from the
  `C:\` prompt where it had been copied; invoking `MDIAG` from `C:\FP201`
  returned `Bad command or file name`. `MOUSE` 6.00 reported `Driver already
  installed`.

## Input limits in the native dialogs

Guest control uses only the emulator's automation socket. The following limits
apply to Application Library 001's sessions and are recorded honestly rather
than worked around:

- DeskMate file dialogs ignored socket key events that reached the
  application's document area in those sessions. HomeWord II's Save As and
  Open dialogs accepted typed filenames after the list received focus;
  Lotus's Open dialog selected the highlighted list entry instead of a typed
  name; Express Publisher's Save As dialog ignored all socket keys.
- Consequently the 001 Lotus and Express Publisher smoke tests stopped short
  of a native reopen of the newly saved document. HomeWord II completed the
  full cycle in that campaign.

These limits are about the input path in those sessions, not about the
applications. Later campaigns reached both workflows: graphical input
qualification 001 reopened the Lotus worksheet, and
[Application Library 002](application-library-express-publisher.md#second-follow-on-a-correctly-composed-page)
reached Express Publisher's Save As dialog, wrote a page, and reopened it cold.

The second campaign used the graphical facility and found a further set of
input-path behaviours, recorded per application:

- In the Q&A Write and Form Finisher sessions, the menu gesture activated the
  menu's last item (`Exit`) instead of the aimed row, matching the behaviour
  the earlier graphical input qualification reported. The campaign used that
  outcome deliberately: the exit prompt's `Save changes?` → `Yes` route
  reaches `Save As` in both titles. Whether the cause lies in the gesture's
  construction or in each application's menu handling is not established.
- Activation differs by title in this configuration. Form Finisher activates a
  menu row on a double-click, while a single click only highlights and
  keyboard `Enter` does nothing. Express Publisher exposes accelerators in its
  menus, and `Ctrl+O` reaches its `Open` dialog reliably.
- Express Publisher's `Save As` filename field keeps a fixed caret position
  that the pointer could not move, so typed text landed at the start of the
  existing name. The application wrote the offered default `UNTITLED.EPD`,
  and the campaign renamed the file to `SYNTH02.EPD` in DOS before reopening
  it. The rename is part of the procedure, not a hidden correction.
- Q&A Write inserted stray characters when the page area was clicked; text
  entry there stays on the keyboard.
- Print Magic did not respond to socket typing or to pointer menu selection in
  the 002 session, so it had a launch and no document. Campaign 003 later
  resolved the editor input path through the menu route described below.
- No per-gesture pointer receipt was retained for these sessions. The pointer
  API can record whether a menu highlight was verified before release, but
  this campaign did not call it with a verification predicate and did not
  archive the printed receipts, so a verified highlight before release is not
  claimed for any gesture here.

Those findings are recorded per application rather than as one verdict on the
graphical facility. The shared obstacle in all four new packages is installer
navigation: the F7 Desktop → Install accessory opened a menu slot and returned
to the desktop without copying files in this tested configuration, and no
interaction with its own dialogs is claimed beyond that observation. The
remaining graphical follow-on work is to retain per-gesture receipts, to
re-measure calibration in each application's own video mode, and to test
whether an installer can be driven to completion through the accessory once
its menu slot exists.

Campaign 003 added a lighter, keyboard-first path and recorded several
conventions that also apply to future titles:

- Function-key menu accelerators (`F2` through `F7`) opened application menus
  in Print Magic, Solitaire and Poker, Music Studio, Instant Pages, Backup Pro,
  and Alge-Blaster Plus. A mnemonic letter then highlighted the matching menu
  item, and `Enter` ran it. Print Magic's previously unresolved editor path was
  resolved this way: `F5` → `s` → `Enter` entered `Start Typing`, and `F4` → `l`
  → `Enter` opened `Load Graphic`; typing `SYNTHETIC CARD` after clicking the
  card area and pressing `Enter` committed the synthetic line to the card.
- The vendor installer in Backup Pro is a separate DOS text-mode interface
  rather than a DeskMate dialog. Its list controls ignored plain arrow
  scancodes (`0x50` down, `0x48` up) and responded to the extended scancodes
  (`0x150` down, `0x148` up), with spacing between taps. It also renamed the
  installed runtime resources from `.RQS` to `.RRS` as part of the copy.
- The mouse-ready preflight used `MOUSE` followed by `MDIAG` on each clone.
  Pointer input selected menu rows and dialog entries in Music Studio, Instant
  Pages, and Print Magic, while the keyboard route covered the other menus.
  As in campaign 002, no per-gesture pointer verification receipts were
  retained, so a verified pre-release highlight is not claimed.
- The guest system date was set to November 14, 1992, for the displayed
  Solitaire date line. It is a synthetic presentation setting and is not a
  document date created by any application.

## Relationship to the Installation Atlas

The nine-disk DeskMate host here is a separate installation identity from the
one in the Release Installation Atlas 001 (PR #225, merged). The two runs
reconstructed nine byte-identical working images from the same TVDog sets and
followed the same installer sequence, but their stopped disk hashes differ. The
[host guide](application-library-desk305-host.md#comparison-with-the-installation-atlas)
records what was independently reproduced and what was not, including the
140-directory-file versus 142-aggregate-file reporting difference.

Both campaigns also produced the same installer-banner frame. This PR withdrew
its duplicate and publishes a distinct installation-complete frame instead.

## Registry

[`application-library-registry.json`](application-library-registry.json)
records, for each application and release: a stable identifier, product and
publisher, observed release, category, source archive identities, installation
architecture, runtime dependencies, compatible machine profiles, qualification
state, guide link, private baseline identifier, smoke-test result, native file
types, existing research, remaining opportunities, and blockers.

The registry is separate from the Desktop release registry published by the
Installation Atlas in PR #225 and does not modify it. A future agent should read the registry first,
then open only the guide for the environment it needs.

## Evidence

Sanitized qualification receipts are in
[`docs/evidence/application-library-001/`](../evidence/application-library-001/README.md),
[`docs/evidence/application-library-002/`](../evidence/application-library-002/README.md),
 [`docs/evidence/application-library-003/`](../evidence/application-library-003/README.md),
[`docs/evidence/application-library-004/`](../evidence/application-library-004/README.md),
and [`docs/evidence/application-library-005/`](../evidence/application-library-005/README.md).
They record media hashes, stopped-disk hashes, installed file counts, smoke-test
observations, and capture inventories without publishing any commercial bytes.
The second, third, fourth, and fifth campaigns' receipts also record their
measured throughput, including where emulated time was not captured.

Documentary screenshots from these sessions show the applications running
with fictional data only.

## Remaining queue

Verified media awaiting qualification in the private archive, in the order left
after the fifth campaign:

1. Workgroup Companion: media rebuilt as `workgroup-disk1.img` (1,440 KiB, 38
   members) and `WGSETUP.PDM` network setup strings inspected in campaign 005;
   no session was started because no emulator slot became available.
2. StudyWare Physics: campaign 005 completed the vendor install to `C:\PHYSICS`
   (45 files, 693,170 bytes) and preserved baseline
   `applib-005-physics-20261227`, but launch stopped at the `Enter Student
   Population` gate for Eastern Montana Col requiring User's Manual page 19,
   which was not in the campaign archive. The required Cliffs StudyWare User's
   Manual (IBM Version, Course Reviews Version 4.3+), printed page 19, was later
   located privately; the population value remains private and no new launch was
   attempted; no working state, no application entry, no cold reopen. The queue
   item remains for a future session using the located manual page.
3. StudyWare GRE: `gre-disk1.img` (1,440 KiB, 18 members) rebuilt and installer
   identification (4.5 revision B) recorded; session not started.
4. StudyWare SAT variants: `sat-disk1.img` and `sat-disk2.img` (720 KiB) rebuilt
   and the 360 KiB payload split mapped; session not started.
5. Mavis Beacon Teaches Typing 1.31T: blocked in campaign 004. The installed-copy
   attempt terminated with code 5037 on the RSX VGA clone, and copy-protected
   distribution media were unavailable. Campaign 005 inspected the `MAVIS*.DAT`
   hardware-selection strings and confirmed only `MAVISE.DAT` plus `DMVS*.RES`
   in staging; the bounded alternate-config test was not started.

First Publisher 2.01 and Quicken 2.0 Release 3 left this queue during the fifth
campaign and now have registry entries and baselines. Business Graphs, filePro,
RightWriter, Home Organizer, Outliner, Thesaurus Companion, Macro Companion,
and Personal Financial Assistant left during the fourth campaign. Nothing was
dropped: every package queued after Application Library 001 is either an
application entry or one of the items above. Mavis Beacon remains queued as
blocked rather than qualified, and StudyWare Physics remains queued because its
working screen was not reached.

Historically documented titles without acquired media stay in the
[ecosystem catalog](README.md) and are deliberately not part of this
installation queue.

## Research opportunities

The campaigns that follow should use these environments rather than rebuild
them. The most promising comparisons are listed per application; the common
threads are:

- Native document interchange between DeskMate Text, HomeWord II, Q&A Write,
  and RightWriter.
- Shared runtime and resource use: which `.RES`, `.R89`, `.FF1`, and `.PDM`
  files are application-specific, and which come from the bundled runtime.
- Standalone-versus-integrated behavior for Lotus Spreadsheet, Express
  Publisher, and Quicken, including whether files written in one mode reopen
  in the other.
- Printer driver and font resources shared between Print Magic, Print
  Companion, First Publisher, and Express Publisher.
- Backup Pro's bundled runtime, `.RQS` to `.RRS` installation rename, and
  backup/restore file format on disposable floppy media.
- Music Studio's bundled sample songs, instrument resources, and playback
  behavior on the emulated Tandy sound hardware.
- Alge-Blaster Plus lesson-data files and the student-record behaviour behind
  a synthetic name entry.
- Game state and option persistence in Solitaire and Poker, and the role of the
  small `.ACC` files bundled with its two launchers.
- filePro's `HOMEINV` and `MAILLIST` database, screen, report, and index files,
  and how the 03.03.01 runtime reads them.
- RightWriter's reported `.OUT` markup, `.DCT` rule and dictionary files, and
  document interchange with DeskMate Text, HomeWord II, and Q&A Write.
- `.GRF` chart files and `.SML` compression across Business Graphs, Personal
  Financial Assistant, and Outliner.
- Outliner `.OUT` structure and why its Open dialog opened `LANGUAGE.OUT` when
  only `LAUNCH` was typed.
- Retail Home Organizer `.DB` and `.COL` storage and its relation to the RSX OEM
  Home Organizer edition.
- Macro Companion `\MACROS.DAT` record layout and playback, and shared
  `C:\DESKMATE` component upgrades.
- Thesaurus Companion `DICT.SYN` and `THES.RES` resources compared with the host
  `DICT.SPL` and the alternate 03.05 Thesaurus.
- Mavis Beacon's hardware-configuration check and copy protection, if original
  distribution media become available.

## Native icons and launcher representations

This section inventories how each acquired product appears on a DeskMate desktop of the
releases the laboratory has installed, what starts it, and what graphical representation it
has in native evidence. Where the laboratory has no evidence, the field says unknown instead
of a plausible value.

### What the Desktop actually displays

On DeskMate 03.05.00 the Desktop does not draw a grid of per-application icons. It draws
four regions: a file list of the current directory in the top left; shortcut tiles for
`ADDRESS`, `QUICK LINK`, `CALENDAR`, `PC-LINK`, and `Teach Me` on the right; a programs list
of registered modules by file name in the bottom left; and the current month at the bottom
right. The only per-destination glyphs are the shortcut tiles, and those destinations are
Tandy's own modules.

For this release, then, a third-party product appears either as a text entry in the programs
list, as a document type in the file list, or not at all. A populated reconstruction of that
desktop, dated November 1992 and made with original software, is published as the
documentary figure `ui.desktop.home-reconstruction-1992`.

### Launch and runtime per product

| Product | Release observed | Runtime context | Launch | Native formats | Qualified state |
| --- | --- | --- | --- | --- | --- |
| DeskMate host | 03.05.00 | The host itself | `DESK` | `.PDM` modules, `.DOC`, `.CAL`, `.ADR` | Installed, sealed baseline |
| Sierra HomeWord II | 1.20 | Native module on the host runtime | Own launcher inside the module | `.HMW` | Installed, save and cold reopen |
| Lotus Spreadsheet | 1.0 | Native module plus standalone launcher | `lotus-dm` | `.WK1` | Installed, native save |
| Express Publisher | 1.00, runtime 03.05.00 | Standalone distribution with its own DeskMate runtime | `EPDM` | `.EPD`, `.EPB`, `.FF1` | Installed, page edited, save and reopen |
| Q&A Write | 1.00 | Native module on the host runtime | `QWD` | `.W` short names without a forced extension | Manual copy, letter and cold reopen |
| MemoryMate | 1.0 | Native module with index and record files | `MEMODM` | `.KEY` index, `.XXT` records | Manual copy, one record, search and reopen |
| Form Finisher | 1.01 | Native module with form files | `FF` | `.FFD` | Manual copy, one-field form, reopen |
| Print Magic | 1.1 | Native module with artwork and font resources | `PM` | Not established | Manual copy, editor text and graphic picker, no saved document |
| Solitaire and Poker | Release number not printed | Standalone distribution with bundled runtime resources | `SOL`; Game → Run Poker or `POKER` | Not established | Manual copy, Solitaire and Poker initial deals |
| Music Studio 3 | 3.0 | Standalone distribution with bundled runtime and sample songs | `MUSIC` | `.MSS` songs observed | Manual copy, bundled song opened |
| Instant Pages | 1.0 | Standalone distribution with bundled runtime and templates | `IP` | `.IPD` templates observed | Manual copy, bundled invoice template opened |
| Backup Pro | 1.0 | Standalone distribution with bundled runtime | `BP` | Not established | Vendor installer completed (`C:\BP`), main window and menus |
| Alge-Blaster Plus | 1.3 | Standalone education distribution with bundled runtime | `ALGEBRA` | Lesson data `.ABD` present; format not analysed | Manual copy, Example 1 lesson and menus |
| filePro | Runtime 03.03.01; product version not displayed | Native module on host runtime; vendor core plus manual runtime files | `FILEPRO` | `HOMEINV` and `MAILLIST` sample databases (format not analysed) | Vendor installer completed with manual runtime supplement; HOMEINV and MAIN screen viewed |
| RightWriter | 3.2 | Native module with bundled runtime resources | `RIGHT` | `.DOC` input, reported `.OUT` output, `.DCT` resources | Vendor installer completed; bundled TEST.DOC analyzed; reported TEST.out not verified |
| Business Graphs | 1.04 | Compressed distribution with Star installer and UNCMP.EXE | `DESK GRAPH.PDM` | `.GRF` charts observed | Manual copy and decompression; demo, synthetic data grid, bundled GRFDEMO1.GRF opened |
| Personal Financial Assistant | 1.04 | Compressed distribution with Star installer and UNCMP.EXE | `DESK PFA.PDM` | `.PDM` module; `PFA.DAT` present | Manual copy and decompression; one synthetic loan calculation |
| Outliner | 1.05 | Compressed distribution with Star installer and UNCMP.EXE | `DESK OUTLINER.PDM` | `.OUT` outlines observed | Vendor installer completed; synthetic LAUNCH.OUT saved and cold-reopen verified |
| Home Organizer (retail) | Release not printed | Native modules with shared runtime and TOOLSLCT.PDM selector | `DESK TOOLSLCT.PDM` | `.DB`, `.COL`, `.PDM` present | Manual union copy; selector, CookBook recipe card, Expense Itemizer opened |
| Macro Companion | Release not printed | Native accessory installed into host C:\DESKMATE | Desktop F10 → More... → Installed Accessories → Macros | `\MACROS.DAT` recovered (48 bytes, synthetic fixture) | Vendor installer completed; one synthetic macro listed and stored; playback not verified |
| Thesaurus Companion | Release not printed | Resources copied into host C:\DESKMATE | Text → Edit → Thesaurus | `.SYN`, `.RES` present | Manual copy replacing host stub; lookup and substitution in unsaved Text |
| Mavis Beacon Teaches Typing | 1.31T | Installed-copy ZIP; copy-protected distribution unavailable | `MAVIS` (attempted) | Not established | Blocked: error code 5037 on RSX VGA; no baseline |
| Quicken 2 | 2.0 Release 4 | Standalone `INSTALL.COM` with runtime 03.02 | Not installed | `.PDM` | Blocked; program disk 2 missing |

Two distinctions in that table matter for any desktop description.

**Shared runtime versus bundled runtime.** HomeWord II, Lotus Spreadsheet, Q&A Write,
MemoryMate, Form Finisher, and Print Magic run on the installed `C:\DESKMATE` runtime.
Express Publisher installs its own copy of the runtime inside `C:\EXPRESS` and starts from
`EPDM` without a host DeskMate. Solitaire and Poker, Music Studio 3, Instant Pages,
Backup Pro, and Alge-Blaster Plus likewise carry bundled runtime resources in their own
program directories (`C:\SOL`, `C:\MUSIC`, `C:\IPAGES`, `C:\BP`, and `C:\ALGE`).
Quicken 2 would have installed runtime 03.02 of its own; it never completed.

**Registration versus file installation.** DeskMate's Desktop → `Install` command writes a
menu record; it copies no program files.

**Launch configuration versus runtime dependency.** The states in the table above record how
each product was started and what the laboratory could reproduce from that start. They are not
dependency proofs. No shared runtime file was removed, renamed or downgraded to see whether a
product still starts, and no product was started both with and without the host DeskMate
present. Express Publisher's bundled runtime is the one case where the product demonstrably
starts without the host desktop, because `EPDM` runs from `C:\EXPRESS` with its own copy.

### The Desktop Install command

| Stage | Who performs it | What this laboratory actually observed |
| --- | --- | --- |
| Application registration | `DESKTOP.PDM`, Desktop → `Install` | The F7 Desktop menu opened with `Install` as its first row; the `Create Menu` dialog was not captured. Its prompts are known from strings in `DESKTOP.PDM` (`Create Menu`, `Menu title:`, `Program name:`, `Data file extension:`, and the maximum-applications message), not from a screen |
| Installer invocation | The vendor module, for example `A:\INSTALL.PDM` | Q&A Write's installer aborted at its disk check with `Cannot find the installation disk in drive A:` although the media were mounted and A: was current. It never reached its welcome or destination prompts; those are described in the vendor installer's own strings, not reproduced here |
| Media selection and file copy | The vendor installer only | Not observed in this campaign or in the earlier Q&A Write attempts: that installer aborts at its disk check, so no copy progress display, disk-swap prompt or completion message was seen. The HomeWord II, Lotus Spreadsheet and Express Publisher installations recorded elsewhere in this library were qualified by other campaigns, and each of those pages describes what its own installer did |
| Runtime configuration | The vendor installer plus the Desktop menu definition | The floppy's `DESKTOPD.CFG` names `Q&A WRITE` and `QWD.PDM`; the Desktop's registration wrote those two string fields into an existing empty slot. The file was not copied in wholesale: only its title and program fields reappear, and the 55-byte growth equals the floppy file's size only because one Desktop menu record and one `DESKTOPD.CFG` are both 55 bytes |

The registered record is 55 bytes inside `C:\DESKMATE\DESKTOP.CFG`. In the qualified trial
the file grew from 1,070 to 1,125 bytes: seventeen defined menu records and one empty slot
became the same seventeen, the filled `Q&A WRITE` slot, and one appended record of type
`FE`. No directory was created and no program file was copied, which is why the Display Menu
dialog afterwards showed `Q&A WRITE` beside an empty panel. The F7 Desktop menu itself, with
`Install` as its first row, is reproduced as the documentary figure
`ui.desktop.registration-menu`. That figure is the menu, not the `Create Menu` dialog: the
dialog was not captured in that campaign, no application was registered from it, and the exact
graphical procedure remains unqualified.

### What is not established

- **Per-application icon resources.** No third-party module in this library has an extracted,
  identified icon resource. Reading them would require tracing each module's resource
  records, which has been done for Draw and font resources elsewhere but not for these
  products.
- **A registered third-party entry rendered with its own glyph.** The only registered
  third-party menu observed had no program on the destination disk and therefore drew
  nothing in its panel.
- **Registration of the installed titles.** HomeWord II, Lotus Spreadsheet, MemoryMate,
  Form Finisher, and Print Magic were qualified through their own launchers. Whether their
  vendors' installers register a Desktop menu was not measured.
- **Quicken 2 and Print Magic document flows.** Quicken never installed. Print Magic's
  editor input path was resolved in campaign 003, but it still produced no saved
  document, and printing and cold reopen remain unverified.

### Representative captures

The profiles and research pages carry the interface figures: `ui.qawrite.reopened-letter`,
`ui.memorymate.find-result`, `ui.form-finisher.reopened-form`, `ui.homeword2.saved-memo`,
`ui.lotus-spreadsheet.formula-sheet`, `ui.express-publisher.workspace`,
`ui.print-companion.card-reopened`, and `ui.evolution.rsx-oem-automatic-house-entry`, plus
campaign 003's sixteen figures for Print Magic, Solitaire and Poker, Music Studio 3,
Instant Pages, Backup Pro, and Alge-Blaster Plus, and campaign 004's twenty figures
for filePro, RightWriter, Business Graphs, Personal Financial Assistant, Outliner,
Home Organizer, Macro Companion, and Thesaurus Companion. Two of the 003 figures show
bundled vendor sample documents (Music Studio's `BOSSA.MSS` and Instant Pages'
`BUSINESS\INVOICE1.IPD`), not synthetic test documents; they are contextual
documentary screenshots with original vendor rights retained. Each is listed with its provenance in
the site image manifest. The
[machine-readable registry](application-library-registry.json) remains the authority for
media hashes, destinations, and qualification states; this section adds only the launch and
representation view.

## Sources

- TVDog DeskMate archive index and file-set listings:
  <http://ftp.oldskool.org/pub/tvdog/tandy1000/deskmate/00_index.txt> and
  <http://ftp.oldskool.org/pub/tvdog/tandy1000/deskmate/dm305dsk.txt>. The
  nine-disk DeskMate 03.05.00 set is `dm305dk1.zip`–`dm305dk9.zip`.
- DeskMate 03.05.00 installer banner, observed in the guest: "DeskMate /
  Version: 03.05.00 / Copyright 1984,1990 Tandy Corporation".
- Express Publisher 1.00 installer and runtime, observed in the guest:
  "(c) 1991, Power Up! Software Corporation" and "DeskMate Runtime /
  Version: 03.05.00".
- HomeWord II 1.20 media identity: `HomeWord II 1.20 (1990) (5.25-360k).7z`
  in the private TVDog mirror, archive SHA-256
  `8de88e3d08f355b7b0e09e77452b714e0132afba56c6b70f40582c01f2a8c2cf`.
- Lotus Spreadsheet program files dated 1989-09-28 and 1990-09-26 in
  `Lotus-Spreadsheet-for-DeskMate/123disk1.zip`.
- Campaign 003 private TVDog archives: `DeskMate-Solitaire-Poker/SOL.zip`,
  `Music-Studio-3-for-DeskMate/disk1.zip`, `disk2.zip`, and `manual.zip`,
  `Instant-Pages-for-DeskMate/instant.zip`, `Backup-Pro-for-DeskMate/bp-720k.zip`,
  and `Alge-Blaster-for-DeskMate/program1.zip`, `program2.zip`,
  `datadisk.zip`, and `manual.zip`. The manuals are private reference copies and
  are not redistributed.
- Campaign 004 private TVDog archives: `wares/FilePro-for-DeskMate/volume1.zip`,
  `volume2.zip`, and `filpman.zip`; `wares/RightWriter 3.2 for DeskMate (5.25).7z`;
  `wares/DeskMate-Business-Graphs/graphs.zip` and `grafnote.zip`; `deskmate/pfa.zip`;
  `deskmate/outliner.zip` and `outlndoc.zip`; `deskmate/macros.zip`;
  `deskmate/thes.zip` and `thesman.zip`; `wares/DeskMate-Home-Organizer/finance_disk.zip`,
  `kitchen_install_disk.zip`, and `personal_disk.zip`; and
  `wares/Mavis-Beacon-for-DeskMate/installed_version.zip`. Manuals and notes are
  private reference copies and are not redistributed.
- TVDog reference library and acquisition records:
  [tvdog-reference.md](tvdog-reference.md), [acquisitions.md](acquisitions.md).
