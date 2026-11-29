# Application library 002 evidence

Sanitized receipts for campaign `application-library-002`, which extended the
[application library](../../ecosystem/application-library.md) with graphical
input automation. The campaign installed and qualified a second group of
historical DeskMate applications in disposable guest machines cloned from the
same sealed host that Application Library 001 produced.

Nothing in this directory reproduces commercial software. The receipts record
archive and media hashes, machine configuration, observed installer behaviour,
stopped-disk hashes, installed file counts, synthetic artifact identities and
smoke-test outcomes. Original media, installed program trees, disk images, ROMs,
synthetic documents and raw capture sequences remain in private laboratory
storage.

## Files

- [`qualification-receipts.json`](qualification-receipts.json) — one receipt per
  package attempt, the campaign's machine identities, and the measured
  throughput figures that could be read from the retained evidence.

## Relationship to Application Library 001

Application Library 001's states and baselines are unchanged. This campaign
added new baselines and new observations; it overwrote nothing. Where the two
campaigns describe the same product, the 001 record stays authoritative for the
001 installation and this record covers only what was observed here:

- Express Publisher 1.00 was not reinstalled. The 002 work cloned the 001
  working machine and qualified the composed-page workflow that 001 left
  unfinished, so its 001 states are unchanged.
- MemoryMate's `FILES=20` change was made in a disposable clone. The sealed 001
  host keeps `FILES=10` and the campaign's other baselines keep theirs.

## Method summary

- Every guest was cloned from the sealed Application Library 001 host
  `applib-001-host-desk305-20261128` (disk SHA-256
  `cd530f8f9cbb7fd550d5af69632bdb0480d5eca0a5426c654bcb58d40cb32e41`); the
  Express Publisher machine was cloned from the 001 working machine
  `applib-001-express`, which is itself a clone of that host.
- Guest control used only 86Box's authenticated loopback automation socket. The
  production emulator executable was not modified, and no host keyboard or
  mouse input was injected.
- Every clone received the resident mouse driver and the project's `MDIAG`
  diagnostic. `MDIAG` reported `MDIAG 1.00 resident, segment` and its segment
  address in every session; a clone without it cannot use the pointer API.
- Pointer calibration was re-measured on the first clone and reproduced the
  qualified curve exactly: 4→2, 8→10, 16→26, 24→42, 32→58, 48→90, 64→122 on
  both axes, with no skipped size and a clamp at (0,5). The RSX 640×480
  calibration is treated as qualified for that configuration only.
- One emulator ran at a time. Each emulator was closed through the client's
  `quit()` before a baseline was copied, and the automation token file was
  checked absent afterwards.
- Captures are numbered framebuffer PNGs with matching text dumps. The counts
  below are the retained capture inventory, not a publication list.

## Results at a glance

| Package | Installation | Native launch | Document | Cold reopen | Baseline |
| --- | --- | --- | --- | --- | --- |
| Q&A Write 1.00 | Manual copy (installer blocked) | Yes | `SYNTH01`, 1,031 bytes | Yes | `applib-002-qawrite-20261128` |
| MemoryMate 1.0 | Manual copy (installer failed its copy) | Yes | `MEMODATA.KEY`/`.XXT`, one synthetic record | Yes, with search | `applib-002-memorymate-20261128` |
| Form Finisher 1.01 | Manual copy | Yes | `SYNTHFRM.FFD`, 128 bytes, field stored as `SYNTH_NAME` | Yes | `applib-002-formfinisher-20261128` |
| Print Magic 1.1 | Manual copy | Yes | None | Not verified | `applib-002-printmagic-20261128` |
| Express Publisher 1.00 | 001 installation reused | Yes | `SYNTH02.EPD`, 3,572 bytes | Yes | `applib-002-express-20261128` |

No package in this campaign reached independent canonical qualification, and
none of the four new installations claims a completed vendor-installer
qualification. Application Library 001 is a different case: that campaign
completed the original installer for the host, HomeWord II 1.20, Lotus
Spreadsheet 1.0, and Express Publisher 1.00, and its states are preserved
unchanged.

## Baselines are smoke-tested states

All five preserved environments are smoke-tested stopped images, not clean
installation bases. Four contain the synthetic document their workflow
produced; Print Magic produced none, so its image holds the installation and no
document. The Express Publisher image also contains the fonts installed at
first launch. No separate clean install state was preserved for any package.
The installed-tree counts, the parent identities, and the stopped-image hashes
are in `baseline_qualification` in the [receipts](qualification-receipts.json);
the overview's [baseline
section](../../ecosystem/application-library.md#what-the-002-baselines-represent)
summarises them. Each baseline directory in private laboratory storage, for
example `baselines/applib-002-qawrite-20261128/`, holds the read-only image and
a `baseline-manifest.json`; those paths are recorded here as identities and are
not published.

## Installation blocker shared by the four new packages

In the tested configuration, DeskMate's F7 Desktop → Install accessory opened a
menu slot and returned to the desktop with an empty icon instead of running a
vendor file copy. The accessory's intended behaviour beyond that observation is
not inferred, and no claim is made about how its own dialogs would respond to a
complete interaction. Running the application's installer module directly, as
with Q&A Write's `INSTALL.PDM`, printed `Cannot find the installation disk in
drive A:` while the media were mounted, writable, and the current drive was
A:. Both observations were repeated and captured. Every installation in this
campaign is therefore a manual copy of the verified working media, recorded as
such and not as a vendor installed tree. MemoryMate's DOS installer is a
separate case: it reached its prompts and then copied nothing.

## Graphical input observations

- In the Q&A Write and Form Finisher sessions, the menu gesture activated the
  last item in the menu (`Exit`) rather than the aimed row. The campaign used
  that outcome deliberately: the exit prompt's `Save changes?` → `Yes` route
  reaches `Save As` in both. Whether the cause is the gesture construction or
  each application's menu handling is not established, and it is not recorded
  as a defect in the pointer transport, because the same transport activated
  aimed rows in Form Finisher and keyboard accelerators reached menus in
  Express Publisher.
- No per-gesture pointer receipt was retained. The API can record whether a
  highlight was verified before release, but the campaign called it without a
  verification predicate and did not archive the printed receipts, so a
  verified highlight state is not claimed for any gesture here.
- Form Finisher activates a menu row on a double-click. Express Publisher
  exposes keyboard accelerators in its menus, and `Ctrl+O` is the reliable
  route to its `Open` dialog when the pointer lands on the wrong row.
- Express Publisher's `Save As` filename field keeps the caret in a fixed
  position that the pointer cannot move; typed text lands at the start of the
  existing name. The application wrote the offered default `UNTITLED.EPD`, the
  campaign renamed that file to `SYNTH02.EPD` in DOS, and the application then
  reopened it cold. The application did not accept the requested filename, and
  no such acceptance is claimed.
- Q&A Write inserts stray characters when the page area is clicked; text entry
  in that application stays on the keyboard.
- Print Magic did not respond to socket typing or to pointer menu selection at
  all in this session, and the campaign stopped rather than repeat unresolved
  gestures.

## Measured throughput

Counts are read from the retained private evidence. Host elapsed time is the
interval between the first and last retained capture for that session, which
includes reboots and emulator start-up; emulated guest time is reported only
where the automation socket returned it.

| Session | Captures retained | First→last capture | Emulated time reported at exit |
| --- | --- | --- | --- |
| Q&A Write | 76 | 15.9 min | not recorded |
| MemoryMate | 24 | 6.0 min | not recorded |
| Print Magic | 14 | 3.1 min | not recorded |
| Form Finisher | 19 | 4.2 min | 237,661 ms, 15,466 frames |
| Express Publisher | 28 | 11.4 min | 206,860 ms, 13,402 frames |

Applications attempted: 5 (four new packages and the Express Publisher
follow-on). Manual-copy installations completed: 4. Native launches: 5.
Documents created: 4. Cold reopens verified: 4. Candidate baselines preserved:
5. Pointer operations were not counted per gesture in this campaign, so no
pointer operation total is claimed; the failures that mattered are the named
ones above. Host elapsed time per installation is dominated by reboot and
emulator start-up waits rather than by application interaction.

Application Library 001 did not record comparable per-application timings, so
no improvement percentage is claimed between the campaigns.

## Corrections after automated review

The first push of this campaign contained five claims that the retained evidence
did not support. Each was corrected against the preserved bytes and captures,
and none of the artifacts was regenerated:

1. **Form Finisher field name.** The guide called eight characters an
   application-side limit while the typed name was ten characters. The 128-byte
   form stores `SYNTH_NAME` in full at offset `0x4B`, and the prompt and form
   render `SYNTH_NA`. The accepted name, the persisted bytes, and the displayed
   eight characters are now recorded separately, and the limit claim is
   withdrawn.
2. **MemoryMate record count.** The guide said two notes were stored. Only one
   synthetic card exists in the data file; the second attempt was typed at the
   DOS prompt and rejected there (`Bad command or file name`, capture 017). The
   page now separates total records, matching records (one), and independently
   verified synthetic text (one).
3. **Baseline qualification.** The five environments are smoke-tested states
   containing their artifacts, not clean installations, and no clean install
   state was preserved. This is now recorded in the receipts, the registry, and
   the overview.
4. **Vendor-installer scope.** The overview said no package in either campaign
   reached vendor-installer qualification, which is wrong for Application
   Library 001. The statement is now restricted to the four new manual copies,
   and the 001 installer completions are preserved.
5. **Express Publisher filename.** The application wrote the offered
   `UNTITLED.EPD`; the campaign renamed it to `SYNTH02.EPD` in DOS and reopened
   that file. The page no longer implies the application accepted the requested
   name.

Two further statements were narrowed without a factual error being found: the
F7 Install accessory observation is limited to the tested configuration instead
of describing the accessory's general function, and the menu-activation finding
is recorded per application and per session rather than as a pointer-transport
defect.

## Checks run for this campaign

- `tools/check_reference_pages.py`: 65 valid staged pages, including the four
  new guides.
- Website tests: 50 of 50 passed. Site build: 70 pages written, and the four
  new figures appear in the built HTML for their pages.
- Focused portable tests: `test_reference_pages.py` (28 tests) and
  `test_visual_evidence.py` (5 tests) passed. The full portable suite was not
  run to completion: the discovery run exceeded the local command time limit.
- `tools/audit_repository.py`: passed, 4,317 source files and 132 documentary
  site images checked.
- Browser qualification, built output served locally: 24 of 24 renderings
  passed with axe enabled, across chromium and webkit at desktop and mobile
  profiles, for the overview route and the five application guides. Firefox was
  not run; this laboratory has no working Firefox launch.

## Publication status

- Published: this README, the receipts JSON, four application guides, the
  overview and registry updates, and four documentary screenshots listed in
  `website/reference-images.json`.
- Private: original ZIP archives, rebuilt media images, transient and sealed
  disk images, installed trees, synthetic native documents, raw capture
  sequences, transcripts, campaign driver scripts and baseline manifests.
