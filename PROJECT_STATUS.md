# Project status — DeskMate formats

## Expanded selective CI qualified — 2026-12-15

The [CI-OPT-006 campaign](docs/research/ci-opt-006-expanded-selective-qualification-20261215.md)
qualified the remaining reduced CI categories and integrated current `main`
including PR #308 (Archival Research 009). Ten new live records in
`tools/ci_scope.py` cover `documentation-article`, the bounded inert
`documentation-metadata` tier and the eight isolated format groups that had no
hosted record (`calendar`, `addressbook`, `telecom`, `filer`, `worksheet`, `text`,
`corkboard` and `print-companion`); the existing `documentation-prose` and `draw`
records were revalidated with separate disposable draft pull requests (#309 and
#310) rather than changed.

Disposable stacked draft pull requests #297–#306 ran the documented provisional
bootstrap on the initial 178-module inventory: wave 1 ran the full inventory
(2,871 portable tests per context, all four contexts) and withheld each candidate
closure; after provisional records activated the gate, wave 2 ran the reduced
closures with the provisional records in force; earned records cite those wave-2
runs and wave 3 revalidated the delivered records in force. Calendar and Address
Book initially failed because a reduced scope did not install Pillow, which
`test_test_isolation`'s origin probe needs when it imports every portable test
module; commit `ad1ad0f` installs Pillow with the optional test tools and the
retries passed. Every reduced run kept the same four required contexts, manifest
validation, REUSE, wheel build/install, import/CLI check, deployment tests, Ruff
and repository audit green, while skipping the full-inventory step.

Measured on the ten newly qualified categories from wave 1 to wave 3: runner
minutes (sum of job durations) fell from 396.8 to 100.9 (−74.6%), matrix runner
minutes from 394.9 to 99.0 (−74.9%), portable test executions from 114,840 to
28,688 (−75.0%), and selected closures ran 19–54 of 178 modules with 506–1,094
tests per context instead of 2,871. `documentation-metadata` classifies inert docs
JSON only fail-closed: direct and indirect references (folded concatenation,
f-string filename templates, docs directory scans, repository-root JSON scans,
computed filenames and dynamic paths) stay full-suite, as do executable or code
paths mixed with metadata; symlink and executable-bit docs JSON files are refused.

After PR #308 merged (`da2ff39`), the portable inventory grew to 179 modules with
`test_archival_research_009`. Recomputing all twelve qualified closures showed
only the three documentation closures changed: article 22→23, metadata 22→23 and
prose 23→24 selected modules, each adding that test reader; all nine format
closures kept the same selected modules. Only the three affected categories were
revalidated hosted on frozen base `freebuff/ci-opt-006-qual-base-main308` at
`ddd5084` (PRs #311–#313, runs 49629733716, 49629741145 and 49629750220): 691,
691 and 698 portable tests per context, 31 deployment-script tests, all four
contexts green, manifests valid and the full-inventory step skipped. A final
scanner hardening addressed wildcard filename patterns without an explicit
`.json` extension (`report-*`, `archival-*`) and repository-root directory
enumeration through `os.walk`, `os.listdir`, `os.scandir` and `Path.iterdir`;
focused regression cases cover both. The metadata-only revalidation PR #315 on
frozen base `freebuff/ci-opt-006-qual-base-metadata-edges` at `c5649c2` (run
49637344484) was green in all four contexts with 23 selected and 156 omitted
modules, 692 tests per context, 31 deployment-script tests, valid manifests and
the full-inventory step skipped (11.6 runner minutes, 5.3 elapsed minutes); the
nine format closures stayed unchanged and were not repeated. Final local checks
passed: installed-wheel origin verification for 179 modules in inventory and
reversed order, 55 selection-manifest tests, 81 manifest and workflow tests,
121 focused CI tests, and 19 of 19 replay cases. The integration reviewer closed disposable qualification and revalidation pull
requests #297–#306, #309–#310, #311–#313 and #315; their evidence remains
available and they were not reopened. After PR #307 merged into main at
`e70f6e7` (head `74f2eb8`), the campaign branch integrated it at `ad1dfb1`,
resolving conflicts in `PROJECT_STATUS.md` and
`docs/evidence/agent-usage/README.md` while preserving both CI-OPT-006 and
DIALOG-INPUT-001. The integrated portable inventory is 180 modules:
`tests.portable.test_dos_copy` was added and no module was removed. Recomputing
all twelve qualified closures showed every closure gained only
`tests.portable.test_dos_copy` (always selected because its computed
`spec_from_file_location` load is unresolved), so all twelve categories were
revalidated hosted on frozen base `freebuff/ci-opt-006-qual-base-main307` at
`ad1dfb1` using disposable draft PRs #316–#327; all four contexts were green,
manifests valid, 31 deployment-script tests per context and the full-inventory
step skipped, with 537–1,127 portable tests per context and 119.2 runner
minutes total. The new Filer fixture and `tools/experimental/dos_copy.py` remain
non-site/full-suite; `test_filer_sorted_profile.py` remains non-site;
interaction Markdown remains documentation-prose; `docs/interaction/register.json`
remains inert documentation-metadata; `docs/research/format-readiness-matrix.json`
remains non-site. Historical 178-module wave measurements and 179-module main
#308/metadata-edge measurements remain labeled as historical in the evidence
JSON. Final local checks on the integrated tree passed: 156 focused tests, 19
of 19 replay cases, Ruff, repository audit and REUSE lint; the installed-wheel
origin check remains the historical 179-module result. The twelve new draft PRs
#316–#327 stay open for the integration reviewer and are not merged; the
activation, reconciliation and evidence are on
`freebuff/expanded-selective-ci-qualification-campaign` for independent review.
The four required context names, branch protection, required checks, action pins,
nightly full schedule and manual full dispatch are unchanged.

## Native dialog input — DIALOG-INPUT-001 — 2026-12-15

The [DIALOG-INPUT-001 campaign](docs/research/dialog-input-001-20261215.md)
established keyboard-only Filer Find and Sort sequences and showed that the
FR-01D blocked claims were disabled controls, missing field/operator
prerequisites, and menu or focus navigation errors, not input-delivery
failures. Equality (`FTXT_A` Equal `R020`) reported 1 of 21; range (`FTXT_A`
From `R020` to `R025`) reported 6 of 21; `Car` Equal `ZULU7Q9` on the
three-record CARMAINT specimen reported 1 of 3. A keyboard-only Sort produced
the expected 42-record saved file with sort ordinal `[1]` and two groups of 21
tuples. Its actual native bytes are published unchanged as
`tests/fixtures/application-generated/filer/qrecord-native-sort-42-20261215.fil`
(SHA-256 `47d25e6c1398053de1b732dd5acad571e61551399cbdf7fa450de7903c2e543e`)
with manifest provenance, a license sidecar and structural regression tests.
The Value control is field-specific in width and edit mask; the CARMAINT `N`
field accepted letters in this dialog, so no numeric-only rule is claimed. The
operator's mouse-wheel observation remains operator-reported; the probable
mechanism is DOSBox-X host wheel-to-key conversion, not a verified native wheel
event, the 1991 Logitech driver or a DeskMate wheel API. The 86Box base uses a
standard PS/2 mouse and the automation protocol has no wheel command. The
launcher ticket argument bug is fixed in source with a regression test, but the
installed controller was not redeployed. The uncertain reservation
`res-73065ac7db79` was diagnosed (no observed process or listener, missing
launch receipt, descendants not provably stopped) and is retained without
attestation, recovery or release. A follow-up correction replaced the
unconditional `Y` after `COPY` in all floppy-copy harnesses with a shared
guarded helper that requires unique tags, checks missing sources, delete and
copy failures, `FC.EXE /B` byte comparison and stale markers through a compact
status file, and retains independent SHA-256 verification. On MS-DOS 5.00 the
guarded sequence produced its tagged status block and left the candidate SHA-256
unchanged; older FR-01D evidence is unchanged. The shared action builder now
appends an immediate tagged `copycheck` action, and every migrated replay loop
verifies it through `verify_copy` before later guest actions, so failed copies
or comparisons stop the session (including FR-01B preflight before modifying
`AUTOEXEC.BAT`). Writable candidate floppy images
are now written inside the leased machine directory before mounting. FR-01D
release counts reconcile by unique reservation identity to 35 release IDs (33
recorded launches/releases plus two earlier overwritten launches without
surviving timing receipts); recorded guest time remains 2,993,783 ms and
unknown timings are not invented. The
[interaction register](docs/interaction/register.json) and
[recipes](docs/interaction/recipes.md) now record the native Find/Sort
conventions and cite the [archival dialog and event API reference](docs/research/archival-dialog-event-api-009.md)
while preserving the operator wheel distinction. See the
[reusable keyboard procedure](docs/research/deskmate-dialog-keyboard-procedure.md)
and the [copy procedure](docs/research/graphical-automation-runbook.md#11-dos-file-copies-and-confirmation-prompts).

## Archival research 009 — 2026-12-15

The [archival research 009 campaign](docs/research/archival-research-009-20261215.md)
converts the expanded corpus into verified technical findings. The corpus is now
**66 documents and 6,712 pages**: the 60 campaign 008 documents are reused by
content identity and six new documents are added (`dmref.zip`, `dmuser.zip`,
`dmquick.zip`, `1kintro.zip`, `drivers.zip` and `f2d01.zip`). The store has 6,557
pages with text and 155 without. All 94 newly empty pages were rendered and
reviewed: 93 are blank, divider or scan artifact and one is a section divider
with the word "Reference"; none is a failed extraction.

The campaign publishes 12 findings `F61`–`F72` and 11 prior-finding updates. It
confirms the PSSJ `.SND` later-linked profile and resolves the three prototype
mismatches in favour of `SOUND.H` v3(39); locates the 18-byte `PGSETUP` at file
offset 4 after the `03 FIL` signature; separates the Form Finisher `.FFD` format
from the Form Manager resource grammar; page-confirms the five-field sort cap and
the resource-binding AX doubling; contradicts the page-50 R89 first-use claim;
maps `DESK.MAP` to the 03.03.01 executable; corroborates the `ptd_preload`
no-driver path; corrects the F53 File I/O type ranges; locates `db_location` in
`DMDB.H`; and publishes an actionable dialog, component and event reference for
DIALOG-INPUT-001. Ten crosswalk entries `X30`–`X39` and nine backlog items
`B14`–`B22` record the remaining work. No emulator or native application was
used. Focused portable tests (22 new), ruff, REUSE and the repository audit
passed before handoff.

## Archival research 008 — 2026-12-15

The [archival research 008 campaign](docs/research/archival-research-008-20261215.md)
expands the documentary corpus to **60 documents and 6,141 pages**: 11 documents
from campaign 006 are reused by content identity, and 49 new SDK, DeskMate,
Tandy hardware, printer, third-party and period documents are added. The merged
store has 6,026 pages with text and 115 without. A bounded recovery pass on the
22 unresolved 006 pages classifies 9 as blank scans and 12 as having no usable
text, and recovers one visually confirmed heading. `tools/archive/document_mining.py`
is now 1.2.1 with technical-content flags, content-identity reuse and the
bounded `recover` subcommand.

The campaign publishes 18 findings, `F43`–`F60` (15 newly established, 1
corroborating, 1 contradiction and 1 provisional), plus verification updates for
12 prior 006 findings. It resolves F31's database filename-to-role pairing, page-
confirms the core F16/F17/F18/F22/F23/F26 clauses, corrects the F16/F17/F18
locators, and confirms the F30 R89 page-10/page-50 contradiction on rendered
pages. New documentary work covers page setup storage, the Form Manager model,
printer configuration and the printed `ptd_preload` bug, runtime driver and font
files, the 03.05 addendum, PSSJ toolkit history, `.SND` compression format,
prototype mismatches, BIOS timing rules, runtime release notes, the DESK linker
map, DeskMate 3.0/PC-Link/1000 RL announcements and book releases. The new
evidence index is locator-only and verified; third-party claims remain
provisional. Thirteen crosswalk entries `X17`–`X29` and a 13-item prioritized
backlog record the remaining work. No emulator or native application was used.
Focused portable tests (24 new plus 156 predecessor tests), ruff, REUSE and the
repository audit passed before handoff.

The independent and Codex review corrections are recorded in the
[review-correction round](docs/research/archival-research-008-20261215.md#8-review-corrections--2026-12-15):
`origin/main` including CI-OPT-005 (#293) is integrated while both campaigns'
status and usage records are kept; `binarize_grayscale` keeps pixels equal to
the Otsu threshold in the dark class with two-tone controls; the bounded
recovery of the 22 unresolved 006 pages was repeated with the corrected tool at
the same render setting and kept the same 1 recovered / 9 blank-scan / 12
no-usable-text outcome (only four binary-OCR attempt strings changed, none
usable), with the store, reconciliation and verified evidence index rebuilt for
tool 1.2.1. The intermittent Windows S2 dependency test (issue #221) now gives
happy-path grants a five-second observation budget while keeping the 0.3 s
fault-injection cases, includes the outcome in the failing assertion and adds a
slow durable-event-write regression; production limits and fail-closed branches
are unchanged. The updated head triggers fresh hosted checks for the
integration reviewer.

## Draw CI selection requalified — 2026-12-14

The [CI-OPT-005 campaign](docs/research/ci-opt-005-draw-requalification-20261214.md)
requalified the `draw` format group's reduced CI selection on hosted runners after
the 2026-12-13 withdrawal. A disposable stacked draft pull request
([#292](https://github.com/smartyhall/deskmate-formats/pull/292)) carries one
comment-only change to `src/deskmate_formats/draw.py` against the campaign branch,
so the ordinary pull-request workflow classified a `format-isolated` `draw` diff:
27 of 174 portable modules selected, 147 omitted, `629` tests in each of the four
required contexts (Ubuntu and Windows, Python 3.13 and 3.14), 31 deployment-script
tests, and REUSE, build, wheel install, import/CLI, Ruff and the repository audit
green in all four. The full-inventory step was skipped in every context, which is
the reduction under test.

FR-01C merged at `8b49fae` and changed the inventory the closure is computed
against: it adds `test_filer_index_boundaries` and `test_filer_writer_bounds` and
changes `test_preservation`, a Draw-closure member. `origin/main` was integrated,
the closure recomputed from the integrated graph rather than reused, and the same
disposable pull request revalidated against the new base: **28 of 176 portable
modules selected, 148 omitted, `645` tests and 31 deployment-script tests in each of
the four contexts**, all green ([run
49424993034](https://github.com/smartyhall/deskmate-formats/actions/runs/49424993034))
and green again with the delivered record in force ([run
49427160696](https://github.com/smartyhall/deskmate-formats/actions/runs/49427160696)).
`test_filer_index_boundaries` enters the selection; `test_filer_writer_bounds` does
not. The origin was re-measured on the integrated tree: `installed` and qualified
for all 176 modules in inventory and reversed order, and the 28-module closure ran
against that installation with 645 tests, `OK (skipped=1)`.

The failed 2026-12-13 qualification was withdrawn because the closure broke at the
merged head, not because a Draw test was wrong. CI-OPT-004 removed the import-time
insertion of `<checkout>/src`, which had made the copy of `deskmate_formats` a test
imports depend on which module was imported first. This campaign measured the origin
instead of assuming it: `tools/check_test_origins.py` reports `installed` for the
174-module inventory and for the reported `test_input_delivery` then
`test_preservation` order against a wheel built from the campaign head, and the
27-module closure ran against that installation with 629 tests. The exact empty
in-process CLI capture named by the withdrawal was not reproduced on this host, and
the report does not claim it was.

The activation change is the reviewed `HOSTED_QUALIFIED` record for
`format-isolated:draw` in `tools/ci_scope.py`, citing pull request #292 at
`cad925b` and [run
49424993034](https://github.com/smartyhall/deskmate-formats/actions/runs/49424993034),
the requalification at the integrated base. The record's first value cited the
withdrawn run so that the qualification pull request could execute a reduced scope
at all, because the gate narrows only a category that already has a record; the
delivered record cites the run it earned, and the procedure document now states
that step. Both earlier runs (49225094455 and 49225997911) stay in the evidence,
and the withdrawn record stays in `WITHDRAWN_QUALIFICATIONS` with its reason, its
run and a restored marker, so the 2026-12-13 decision remains auditable. The
operator guide now says that only a format group with a live record runs less, and
the procedure documents a draft-only bootstrap for a category with no earlier
citation: a provisional record that claims only the full-suite run which derived
the closure, replaced before handoff and never merged.

Everything else is unchanged: the article tier and the other eight format groups
still run the whole 176-module inventory and record their closures as withheld
candidates, `documentation-prose` keeps its record, and the nightly schedule, the
manual full dispatch, the four required context names, the action pins,
fail-closed manifest validation and merge governance are untouched. The
qualification pull request is not merged and this campaign does not merge its own
work.

## Portable test origin isolation — 2026-12-13

The [CI-OPT-004 campaign](docs/research/ci-opt-004-test-isolation-20261213.md)
removes every import-time insertion of `<checkout>/src` from the portable suite
and from the tools it loads, so a CI run can no longer exercise checkout code
instead of the installed wheel. The defect was wider than the two modules the
laboratory maintenance finding named: ten portable test modules, seven tool
modules and one packaged module added that path, and `test_input_delivery` did it
indirectly through `tools/86box_client.py`, which is why the withdrawn Draw
selection resolved its CLI copy from whatever had been imported first. Tool
insertions now happen only for a direct script run, and the packaged audit module
no longer resolves a checkout at import.

A new `tools/check_test_origins.py` measures the property instead of assuming it:
it imports the inventory by discovery identity in a fresh interpreter, records
every added path entry and the origin of `deskmate_formats`, and reports whether
the run was an `installed`, `checkout`, `checkout-shadow` or `external` origin.
The full 174-module inventory
is qualified in inventory and reversed order against a wheel built from this
branch in an isolated virtual environment, and it was **not** qualified before the
fixes. The 25-module Draw closure passed 561 tests in all four orders tried, but
Draw and every other format group still keep the full CI inventory:
`HOSTED_QUALIFIED` is unchanged and contains `documentation-prose` alone. The
four required contexts, action pins, manifest validation, nightly schedule, manual
dispatch and merge governance are untouched.

**Review corrections, 2026-12-13.** Independent review found eight defects, all
confirmed and corrected. The standalone scripts that load `tools/86box_client.py`
(`86box_award_setup`, `86box_frame_sequence`, `experimental/input_delivery_qualification`
and `experimental/run_guest_canary`) now bootstrap the checkout themselves, so a
checkout command still runs without an installed package or `PYTHONPATH=src`, while
an imported wrapper stays free of insertion side effects. `test_86box_launch` again
covers the legacy `tools/86box_launch.py` wrapper by loading it by path. The origin
tool now counts repeated path entries, rejects checkout-root and portable-directory
shadows and an arbitrary external copy as an installation, sets
`installed_origin_verified` only for a qualified installed run, and keeps module
output off its JSON report. Seven synthetic controls cover those cases; the
installed-wheel qualification was re-run on the corrected head (174 modules, both
orders, origin `installed`), as were the four required contexts. Hosted CI then
found one further defect of the same class in a test from PR #279:
`test_filer_writer_expansion` loaded the FR-01B runner by path and kept the
checkout `src` entry it inserts, which made `test_lab_provenance` report a shadow
installation. The test's loader now restores `sys.path`, with a control. A second
review round added three corrections: a genuine installation inside a
checkout-local `.venv` now counts as installed while a checkout-root copy stays a
shadow, `input_delivery_qualification.py` inserts the checkout source only for a
direct run, and its callers `input_accounting_trial.py` and `draw_oracle.py`
bootstrap the checkout themselves. The installed-wheel full suite at the final
head passed the provenance identity test; all four required contexts pass.

The branch is reconciled with `origin/main` `fb7c508`, the merge of PR #290: the
FR-01B native requalification records and both campaign sections are kept, and
the only conflict was the usage ledger, resolved by listing both receipts. On
the merged tree `ruff check`, `reuse lint` (2696 of 2696 files) and the repository
audit pass. One focused test fails on this host and failed identically before the
merge: the FR-01B controller gate compares the checkout with the laboratory
installation at `a47bb6c`, and this branch's import-time correction to
`supervisor/repository_audit.py` makes that comparison report a modified
dependency until the controller is reinstalled. No assertion was weakened.

## Filer writer expansion — 2026-12-07

The [FR-01B campaign](docs/research/filer-writer-expansion-20261207.md) recorded
four native Filer 3.05 saves of tool-built QRECORD databases — a second record,
a third record, a leading sort key and a duplicate sort key. The files were
copied into disposable guests, opened in native Filer 3.05, counted, closed and
extracted; every application-saved file is **byte-identical** to the candidate.
**Those five sessions (A0–A4) did not complete the mandatory mouse-readiness
preflight. Their observations and receipts are preserved unchanged, but they are
observed native behavior, not policy-compliant native qualification.**
`filer_writer.append_record` now accepts any tuple position inside the populated
index group and shifts the later tuples, so `index_position` is a caller-owned
collation assertion rather than a fixed append-at-end rule; that structural
behaviour is verified offline, and the native saves corroborate it without the
preflight.

Offline analysis of the committed 175-record specimen explains the two-index-page
state: a page holds four fixed groups, the native rebuild fills each to 20
tuples, the routing key is the ten-byte sort-key prefix of the group's last
tuple, the final group is sentinel-routed, and no record appears on both pages.
The exact row count that opens a second page is still only bounded (3 and 175
rows are measured; the 20-tuple rule predicts 81). Conditional Find, the G22
numeric schema, Filer record identifiers beyond the one-byte row framing (the
241st record would need identifier 256) and a cross-version comparison remain
unperformed and are recorded as such. Four synthetic native-saved fixtures are
published with exact hashes and provenance.

**Review corrections, 2026-12-08.** Independent review found two evidence
defects. The five trials did **not** complete the mandatory mouse-readiness
preflight and that omission was not disclosed: the results stand as observed,
are not relabelled as preflighted, and the runner now refuses any trial without
a validated readiness receipt and a per-session driver-liveness check. The
runner also refuses a stale installed controller, a branch the registry cannot
admit, a receipt bound to another campaign, image, launcher or diagnostic, a
foreign reservation, an uncertain process identity, and any release before a
verified stop. Their requalification is **blocked, not performed**: the shared
laboratory installation has been reconciled with the reviewed `main` build, but
[the maintenance change](https://github.com/smartyhall/deskmate-formats/pull/284)
is unmerged and not installed, so the registry still refuses this campaign's
branch token. No campaign could be registered, no emulator was requested and no
reservation is held. Separately, the manifest derived the record total from the
appended value count, so A1, A3 and A4 were published as "1 selected of 1"; the
publisher now derives the total from the saved database and reconciles it with
the retained native observation (2 of 2). Fixture bytes and hashes are
unchanged. See the [correction section](docs/research/filer-writer-expansion-20261207.md#status-after-independent-review-2026-12-08).

**Requalification preparation, 2026-12-13.** The reviewed controller is now
installed: measured from the owning interpreter outside the checkout, the
installation reports `verified` and `installed`, 148 modules, installation
digest `d47e55d4…2144c47b` under `package-tree-sha256-v1`, wheel
`be58fdc6…5aaaa9b5`, and no shadow installation. FR-01B replaces its two-module
check with that whole-package provenance interface plus a byte-identical check
of the six modules it executes, and its readiness receipt is version 2: it binds
the campaign, the mixed-case branch, the controller source commit, scheme,
installation digest and verified origin, the base disk and machine identity, the
sealed ancestor, the launcher and diagnostic builds and the measured driver and
pointer calibration, and it is marked as measured evidence. The runnable trials
are `rq-a0-control` and `rq-a1` to `rq-a4` under
`local-results/fr01b/requalification/`; the original identifiers are preserved
and refused. **No native work was performed:** nothing was registered, no
reservation was taken, no emulator was launched, and requalification still needs
a separate operator authorization. The executable procedure is
[`docs/research/fr01b-requalification-20261213.md`](docs/research/fr01b-requalification-20261213.md).

**Execution-closure correction, 2026-12-13.** Independent review of that
six-module execution allowlist found it did not establish the identity of every
controller dependency actually executed: the runner imports `automation.pointer`
for `MemoryMouseOracle` and `PointerError`, and the route's transitive imports
were unchecked. The gate now measures the executed code instead of listing it. An
isolated subprocess imports the entry modules and reports the whole 14-module
import closure with per-module hashes, digest `eed6d019…5b34633`, which includes
`observer/events.py` and `observer/_private_storage.py` that no list named; the
campaign package tree is compared file by file with the approved installation
with only `filer_writer.py` permitted to differ, one of 304 files; and every
module this process loaded must resolve inside the installation and match its
bytes. The readiness receipt is version 3 and binds that route, and
`run_trial.py` recomputes and revalidates it when it consumes the receipt. The
branch is reconciled with `origin/main` at `fd7387f`, preserving the laboratory
maintenance 002 and selective-CI campaigns. **Still no native work at that
checkpoint:** nothing was registered, no reservation was taken, no emulator was
launched and no resource was released.

**Native requalification, 2026-12-13.** The operator authorized live registration,
reservation, emulator operation and the five trials. The campaign registered its
real mixed-case branch at `9e5ae60` (the merge that contains PR #279) under
controller `ctl-0bf5152b256b`, built a campaign-owned mouse-ready base from
`rsx-filer-text-20261117-f-clean-one`, and passed the mandatory preflight: resident
`C:\DOS\MOUSE.COM` driver, `INT 33h` present, advancing `MDIAG.COM` record and a
completed per-axis pointer calibration, bound into a version-3 receipt that also
names the verified `a47bb6c` installation and its 14-module execution closure. All
five trials then ran. Native Filer reported 1 of 1, 2 of 2, 3 of 3, 2 of 2 and 2 of
2 records; every saved file was **byte-identical** to its candidate and to the
specimen already published from the earlier, pre-preflight session, and the A0
control left the disk unchanged. So the correction supplied the missing readiness
evidence and a second native save of the same output, and changed no published
byte or digest. One campaign-local correction was needed: 86Box persists an
attached floppy path in `86box.cfg`, so the first cold-boot preflight session was
refused before spawn; the patch action list now ejects the drive and the refused
attempt is preserved. Every reservation was released after a verified stop and
`--attest-stopped` was not used: the registry records 9 created and 9 released —
five trial launches, three preflight launches (the first attempt's patch session and
the second attempt's patch and verify sessions) and one refused preflight attempt —
with none held. Results are in
[`docs/research/fr01b-requalification-20261213.md`](docs/research/fr01b-requalification-20261213.md#13-native-requalification-results-2026-12-13)
and `docs/evidence/fr01b-native-requalification-20261213.json`. Conditional Find,
the second index page, record identifiers beyond the one-byte row framing (the
241st record) and cross-version behaviour remain unmeasured.

## Filer index allocation and rebuild — FR-01C — 2026-12-14

The [FR-01C campaign](docs/research/filer-index-boundaries-20261214.md) replaced an
inferred rule with a bracketed one. The prior hypothesis — 20 tuples per index
group, four groups per page and therefore a second index page at the 81st record —
was **refuted** for the measured profile. Twenty-one native trial launches —
sixteen growth controls, four writer candidates and one contract probe — on a
mouse-ready base built from the sealed parent show that a group fills to its **41-slot**
capacity, that 19, 20 and 21 tuples all stay in one group, and that the second
index page is allocated at the **165th** record, when four groups of 41 are full;
79, 80, 81 and 82 records all remain on one index page. The new page is appended
at the end of the file with a chain word on the first index page, four sentinel
routing keys and the extent marker moved with it. A descending-insertion control
keeps insertion order and a six-character-key control moves no boundary, so the
measured rule needs neither collation nor a fixed key width; every routing key
stays at the sentinel because this profile declares no sort ordinal.

The [writer](src/deskmate_formats/filer_writer.py) now appends across groups and
pages as far as that evidence supports, with a bounded internal reader for the
chained index and identifiers above 127 the shared parser still refuses. It
reproduces **fifteen of sixteen** native control saves byte for byte (the wide-row
control is excluded because the guest form truncated its values), and four of its
candidates were accepted in native Filer 3.05. The 42- and 165-record candidates
were also navigated across the group and index-page boundaries, saved, reopened
and counted as 42 of 42 and 165 of 165, with no byte changed. Six specimens,
sixteen boundary tests and sixteen writer-bound tests, the report, sanitized
evidence and two count captures are published. Still open: native
wide-row growth, a table that declares sort ordinals into its DATA index, and
whether a table beyond 240 live records behaves differently — the row framing
carries the identifier in one byte, so the 240th record holds identifier 255 and
a 241st record would need identifier 256. The launcher now shows a visible
emulator window by default (`--headless` is an explicit choice), and both replay
implementations connect to the selected automation port rather than a constant.

## Documentation-aware and format-specific CI selection — 2026-12-10

The [CI-OPT-003 campaign](docs/research/ci-opt-003-selective-testing-20261207.md)
implements Phase 1b of the CI performance plan on a review branch. A new
dependency inventory (`tools/ci_test_dependencies.py`) derives every portable
test's source, helper, fixture and path-literal dependencies and marks the six
shapes it cannot resolve as required by every selection; the classifier
(`tools/ci_scope.py`, selection-manifest schema 2) can therefore narrow a diff to
the documentation consumers (18 of 170 modules) or to one qualified format
group's reverse import closure (15–47 modules) and recomputes that selection from
the recorded changed paths before a required context runs anything. Fifteen
replayed cases, including PR #275 and #276, agree with their reviewed
expectations. Fixtures, deletions, shared modules, Supervisor code, packaging, CI
infrastructure, licensing and governance files, mixed campaigns and unknown
paths still run the whole inventory, and scheduled and manual runs never reduce
it. The four required contexts, the nightly schedule, the manual full dispatch,
REUSE and the repository audit are unchanged.

The 2026-12-10 correction integrated `origin/main`, including the reviewed
artifact-action migration from PR #283, without moving the upload/download pins,
and fixed three executed-correctness findings from independent review. Import
resolution now records the parent package initializers a leaf import executes, so
a change confined to a package `__init__.py` reaches its consumers; the replay
exits successfully only when every requested case replayed and agreed, and its
`--permissive` mode is labelled diagnostic and exits 2; and mutation evidence
decodes timed-out output and separates an assertion failure from a timeout, an
execution error and an unavailable environment. Local selective execution is
demonstrated through the validated runner: a Draw change selected 25 of 170
modules (552 tests) and a changed telecom helper selected 15 (404 tests), while
full-suite, malformed and inconsistent manifests were refused.

Hosted qualification was performed on 2026-12-13 with disposable stacked pull
requests that targeted this branch and were never merged. A documentation-prose
change ([#286](https://github.com/smartyhall/deskmate-formats/pull/286)) ran 18 of
172 modules and 552 tests in all four required contexts with every mandatory
check green ([run 49059405956](https://github.com/smartyhall/deskmate-formats/actions/runs/49059405956)),
with the activation record in force because the run's base is the gate commit; a
Draw change ([#287](https://github.com/smartyhall/deskmate-formats/pull/287))
ran 25 of 170 modules and 554 tests the same way. Classification alone no longer
reduces coverage: `tools/ci_scope.py` narrows a category only when a
`HOSTED_QUALIFIED` record cites such a run, and the manifest validator refuses a
reduced mode without one. The Draw record was then **withdrawn**, because
the merged head makes its 25-module closure fail `test_preservation` after
`test_input_delivery` in one process; it is kept in `WITHDRAWN_QUALIFICATIONS`
with the reason and its run, and the group runs the whole inventory again. Every
other reduced category — the article tier and all nine format groups — likewise
runs the whole inventory while recording the closure it withheld as a candidate.
Only CPython 3.13 on Windows was available locally. The conservative fallback,
the four required contexts, the reviewed action pins, the nightly and manual full
runs and [the hosted procedure](docs/ci/hosted-qualification-procedure.md) are
unchanged, and nothing is merged.

## CI artifact actions — reviewed migration — 2026-12-08

The [artifact-action migration](docs/research/ci-artifact-action-migration-001-20261208.md)
moved `actions/upload-artifact` from the reviewed `v4.6.2` commit to the
`v7.0.2` commit `cf430e0` and `actions/download-artifact` from `v4.3.0` to the
`v8.0.2` commit `9000827`. Both identities were read from the action repositories'

release tags and `package.json`, and both releases depend on `@actions/artifact`
6.3.1. The inputs this repository uses are unchanged, the artifacts keep their
names, paths, retention and missing-file policy, and no workflow weakens the new
digest-check default. The reviewed pin regression now covers every workflow, and
four side-workflow `upload-artifact@v4` tags became reviewed commits. All 72
focused CI tests, Ruff, the repository audit and REUSE pass locally; hosted
artifact upload, download and manifest validation are not yet observed, so
[Dependabot PR #278](https://github.com/smartyhall/deskmate-formats/pull/278)
stays open for the integration reviewer.

## Archival research 006 — runtime services and format crosswalk — 2026-12-02

The [archival research 006 campaign](docs/research/archival-research-006-20261202.md)
continued 005 into the runtime services behind the formats. It reused that
campaign's private text store rather than re-recognising anything, and added the
thirteen assembler includes that share the Development System archive with its
fifteen C headers. The corpus is now **eleven documents and 2,798 page units**,
with the same 22 pages still lacking text.

[Nineteen findings](docs/research/archival-findings-006.json), `F13`–`F31`, cover
the database manager, FastFont and graphics, communications, and module loading.
Three are newly established, one corroborates earlier work, three record
contradictions and twelve are provisional because part of each claim rests on
machine-derived text that was not page-checked. The headline is documentary: the
shipped `DMEXEC.INC` defines the executive interrupt as `0E0h`, so the Calendar
binding's `AX` values `0206` and `020C` are identified as `DM_EXEC_LOAD_RES` and
`DM_EXEC_NLOAD_RES` — executive resource loads of a named resource, not
database-specific selectors. A positive signed helper result selects `020C` and
otherwise `0206`. Printed page 6-21 also confirms the 39-character numeric column
limit that 005 recorded only as a handwritten lead.

[Sixteen crosswalk entries](docs/research/archival-runtime-services-crosswalk-006.json)
place each finding beside the project claim it bears on, with a discriminating
test and both outcomes. Two close carried leads, one refutes a carried hypothesis
(DeskLink as the PC-Link path), and four stay unresolved (`X08`, `X09`, `X14`,
`X16`), with one further implementation question tracked as lead `L06`. Three
documented contradictions are recorded rather than smoothed over, including two
incompatible
assignments of the font resident/rasterize flags on different printed pages of the
same chapter. No emulator, guest or OCR service was used; no native observation is
claimed.

## Archival research 005 — SDK documentation and evidence indexing — 2026-12-01

The [archival research 005 campaign](docs/research/archival-research-005-20261201.md)
mined ten documents that sat outside the Faxback catalogue, including the DeskMate
Development System 3.03 technical reference and development guide, its API header
set, the PSSJ and Tandy sound toolkits, two Tandy 1000 technical manuals, the guide
that ships a DeskMate tutorial, and the Express Publisher manual. It produced
**2,785 page units**, of which 2,763 carry text: 2,677 from PDF text layers, 46
from plain-text publisher files and 40 recovered by OCR. Twenty-two pages remain
without text and are enumerated rather than treated as blank.

[Twelve findings](docs/research/archival-findings-005.json) are bound to document
and page locators, and [the published index](docs/research/archival-evidence-index-005.json)
carries locators and evidence classes only — no document text. The corpus manifest
records archive-relative paths, public source URLs and measured hashes.

Four findings were verified against rendered page images. Express Publisher caps
loaded Atech FastFont typefaces at twelve and installs additional faces through
its `INSTALL` program; the Database Resource constants match the shipped `DMDB.H`
exactly; and printed page 21-13 names `CTYPE_DESKMATE88` as the only sound
compression type, tying the Tandy Digital Sound Library to the PSSJ header. The
`CSRBASE.H` accessory codes independently support the Note Pad/Corkboard `0x02`
identity and separate Phone (`0x0C`) from DeskLink (`0x0D`); the full block runs
from `ACC_CALC 0x00` to `ACC_MORE 0x15`. A **handwritten** marginal note claiming
a 39-character numeric field limit is recorded as a lead, not a fact.

Two limits shape how this should be used. The Technical Reference PDF is a 03.05
**replacement-page packet**, not a continuous manual, and its text layer is itself
OCR-derived — 266 of its 945 pages need tolerant search patterns. Nothing was
reproduced in DeskMate, so every statement is documentary. The predecessor
Antigravity campaign left no commits and no uncommitted work, so no artifact was
recovered from it. No emulator was launched and no Faxback page was re-recognised.

Independent review of the pull request tightened the tool and corrected several
classifications. The index builder now refuses a text store that does not bind to
the corpus manifest — stale, duplicated, foreign, missing or inconsistent records
stop the run — and the published index carries the manifest digest, the store
digest and every container identity so it can be re-checked with `verify-index`.
Locator-only output is the default, with matched text behind an explicit private
flag. `F03` and the page 21-13 locator of `F06` are recorded as page-image
evidence rather than text-layer evidence, `F04` quotes the complete accessory
block, and `F09` describes the replacement lists as printed. The corpus, the
extraction results and the 2,785 page units are unchanged.

## Worksheet encoding and a native-accepted writer — 2026-11-29

The [FR-06 campaign](docs/research/worksheet-encoding-writer-20261129.md) turned
the decoded Worksheet container into a bounded writer. Five tool-generated
worksheets — empty, one label, one number, a mixed four-cell sheet and a single
value at the R99C99 boundary — were opened by native Worksheet 3.05 and re-saved
under its own control as **byte-identical files**. The number, mixed and
boundary results were then cold-reopened in fresh guest processes. Nothing was
normalized, so the result is byte-exact reproduction rather than bare
acceptance.

The pointer question resolved to a layout rule rather than a remembered
address: in all 44 specimens and all 220 list descriptors,
`start = 0x71E0 + (cells_start - 176)` and `end - start = count * size`. A
no-op Save As of a native document loaded from disk changed zero bytes.

Lotus Spreadsheet for DeskMate was identified offline as a Lotus 1-2-3 `WK1`
producer: its preserved 1,443-byte specimen opens with a BOF record declaring
version `0x0406`, not `0E WKS`. The shared-container hypothesis is refuted, and
no Lotus conversion was attempted.

Formulas, inputs, text blocks, number formats, column widths and Page Setup
remain read-only profiles, and the writer is deliberately outside the Workbench
contract. Its measured evidence is narrow — six numeric samples, single-line
ASCII labels and one to four cells per sheet — so accepting arbitrary finite
values, other code-page-437 text or larger sparse sheets is an extrapolation
from the record layout, and native display of those is unverified. The container
is 16-bit throughout, so a dense 99 by 99 grid cannot be represented at all. `tests/portable/test_worksheet_writer.py` covers the writer, its
refusals and all 44 native specimens; three tool-generated fixtures are
committed under `tests/fixtures/application-generated/worksheet/tool-generated/`
with their native-acceptance provenance.

## Format research readiness 001 — consolidation and roadmap — 2026-11-29

The [format readiness campaign](docs/research/format-readiness/README.md) consolidated
the accumulated format evidence into a [machine-readable matrix](docs/research/format-readiness-matrix.json)
covering **41 release- or structure-specific profiles** in **22 families**, each scored on
nine separate readiness dimensions. The matrix is validated by
`tools/verify_format_readiness.py` and portable tests; it is planning data, not a support claim.

No emulator, installation, Ghidra project or new native specimen was used. The campaign
separates parsing from native-compatible writing, an installed application from a demonstrated
document workflow, and static hypotheses from measured storage semantics. Eight executable
[campaign specifications](docs/research/format-readiness/campaigns/) are published, led by
Filer lifecycle boundaries, Address Book multicontact insertion, Home Organizer shared-container
qualification and Text structured controls. One intentionally blinded allocator model is
proposed with its exclusions and unblinding criteria.

Nine stale capability descriptions were corrected against integrated source: Calendar
multipage writing, Address Book second-contact support, the Corkboard writer in the
compatibility profile, the Draw writer in the inventory, Express Publisher's later save
workflow, the Calendar parser's SDK page scope, Filer's entry point and schema creation,
the historical utilities' qualification, and the residual application-library statuses
(MemoryMate's observed extensions, Print Magic's qualified launch, and the already-saved
clean Express Publisher page). DBrepair is recorded as a bounded oracle on two healthy
and six single-defect Filer inputs; Fil2dbf's export remains unverified. These are
documentation corrections; no reader or writer changed. Application Library 002 (PR #232) merged during the campaign and its four
application records are reconciled as integrated evidence at bounded
native-specimen generation; Telecommunications 001 (PR #233) remains open and
is excluded from the format counts.

## Corkboard interoperability and a native-qualified writer — 2026-11-28

The [cross-edition Corkboard campaign](docs/research/corkboard-interoperability-002-20261128.md)
transferred published note specimens between the RSX OEM **03.04.04** accessory
and the alternate generic **03.05.00** installation by injecting exact bytes into
campaign-owned media, then reopened, edited, closed and extracted every result.
Reopening a foreign note and closing it without an edit changed **no byte** in
every trial, including a cleared note with residual content and the 2,794-byte
composition; editing across editions rewrote the first header word as the new
caret position and preserved CP437 bytes. 03.05.00 loaded all 65 rows of the
maximum note and refused further input at the same size, silently.

Caret trials separated storage from drawing: a seeded word of 20 reopened with
the caret inside the first row, a word of 43 - past a 41-byte text - degraded to
end-of-text instead of being rejected, and words on and after a CR both reopened
byte-identical. Home and End are **row-scoped**: End on a 65-row wrapped logical
line stored 42. A cold open plus close wrote nothing even with an active
selection, so a selection alone does not always mark the note dirty; what caused
campaign 001's T5 write stays unestablished, and the caret's exact convention at
a CR boundary remains unresolved.

A seeded control-range note showed `0x01`–`0x1F` acted as row breaks and were
preserved, `0x7F` was drawn as a glyph rather than a row break, and `0x0A` was
dropped when the note loaded - the save then persisted the 159-byte visible text.
Two edits near a soft-wrap boundary left bytes after the terminator with the
visible text unchanged; both are published and their mechanism is not claimed.
Wrapped-line loading, input refusal and residual writes stay separate
observations, and no complete capacity model is claimed.

`deskmate_formats.corkboard` now builds notes as well as reading them:
`create_note`, `update_note` and `clear_note` reproduce **five published
application-created files byte for byte** plus the published cleared file, and
every construction policy - caret default, preserved second word, preserved
residual bytes, the 2,794-byte refusal with an explicit override - is documented
as a choice. A tool-built four-line CP437 note was opened in **both** original
accessories (03.04.04 and 03.05.00), displayed correctly, edited and saved; the
application's saved file differed from the writer's bytes only by the header word
and the typed character. Information Center 3.61 drew the same note on its
dashboard and left the file byte-identical. Qualification covers one text shape
on two editions; the Personal DeskMate 2 and SL/2 03.03.01 legs and an
Information Center edit were not completed, and are recorded as limitations.

## Graphical input qualification 001 — 2026-11-28

The [graphical input campaign](docs/research/graphical-input-qualification-001.md)
qualified a guest-level pointer facility for the laboratory and cleared two of
the three Application Library input blockers. The production 86Box automation
build already carried relative mouse motion and button state, so no emulator
change was needed: the earlier blockage was a host configuration defect, since
the DeskMate 3.05 image ships `MOUSE.COM` but never loads it. That defect
explains the missing pointer, not the earlier keyboard observation, which was
not isolated and is left unexplained. The pointer is delivered and calibrated
against the guest's own `INT 33h` diagnostic, per axis, with framebuffer
differencing as corroboration only; the facility refuses to run without the
diagnostic because framebuffer-only position tracking was not qualified.
Clicks, drags, highlight-verified menu gestures, file lists and Save As dialogs
are implemented in
[`pointer.py`](src/deskmate_formats/automation/pointer.py) with measured
emulated-time receipts, independent evidence attributes and explicit failure
classes. The interval in which a button is down is protected as a whole, so a
transport error, an observation failure, a non-quantum advancement or a raising
verification predicate all attempt one recorded release, and a release counts
only from a diagnostic sample published after it. A verified release also adopts the guest's published mask as the transport's next one, so a release applied while its reply was lost is not re-sent by later movement; the initial button state is resolved before any aiming move, and a raising cancellation cannot skip the release. Two bounded native
requalifications reproduced the clamp corner and the measured curve, and their
240 ms click, 780 ms drag, 300 ms click with a fresh release observation and
1140 ms held drag all matched the emulator clock exactly.
DeskMate Text saved a synthetic `SYNTH001.TXT` (verified on disk), Lotus
Spreadsheet reopened the preserved App Library 001 worksheet through its
original file list with values and formula intact, and Express Publisher
produced the laboratory's first native `.EPD` document and reopened it after a
cold start. The Install accessory, Draw operation, absolute positioning and
the in-app Express Publisher menu arming remain unqualified; a second Express
session that requested `EPPAGE1` wrote no file and its text was not persisted.
The sanitized record is
[structured evidence](docs/evidence/graphical-input-qualification-001.json) and
the recipes are in the
[graphical automation runbook](docs/research/graphical-automation-runbook.md).

## Convergence baseline 001 — characterization — 2026-11-27

The [convergence checkpoint](docs/research/convergence-baseline-001-20261127.md)
qualified one quiet Windows host and recorded the initial laboratory
characterization baseline at `2b3113c15b333f8a0718e353698e427404b2c31b`. Three
iterations of the portable suite took 1354.4 s, 1317.6 s and 1315.6 s
(3987.6 s in total) over 4782 records and 1594 test identities, under a
campaign-owned CPython 3.13.17 environment with two passing five-minute quiet
gates and complete host sampling. The harness `compare` reports the first and
last iterations comparable on every qualification dimension.

This is a **characterization baseline, not an optimization-qualified one**.
`package.source_first` is structurally false under the CLI's discovery path,
per-iteration CPU means were not sampled, instrumentation overhead is
unquantified and no matched uninstrumented control exists; those requirements
stay open under [#147](https://github.com/smartyhall/deskmate-formats/issues/147).
The suite is also not green: five harness self-instrumentation errors, one
blocked report class and one deterministic process-tree expectation failure are
classified in the record and tracked separately, not repaired here.

The sanitized harness projection is published as
[structured evidence](docs/evidence/convergence-baseline-001-20261127.public.json);
the raw report, console log and gate captures remain private. Optimization is
unstarted, PR [#193](https://github.com/smartyhall/deskmate-formats/pull/193)
stays parked. The annotated tag `research-baseline-001` remains proposed for
this measured revision; it is distinct from the final shared research origin.

## Deterministic canary — bounded controller qualification — 2026-11-27

The [#204](https://github.com/smartyhall/deskmate-formats/issues/204) canary
completed one separately authorized `hash-files` execution against the frozen
trusted revision `e72c97ca47720fe38e32a2b8a37dff6202cda4a3`. The README.md
result (22,079 bytes, SHA-256
`779b499e3760045f336151fa3910ce3abcba4836f2632e22b88a441583e86773`)
matched the independent expectation. The [qualification record](docs/research/convergence-checkpoint-05-canary-qualification-20261127.md)
and [public projection](docs/evidence/convergence-checkpoint-05-canary-20261127.public.json)
were independently reviewed and merged in #220 at
`a5ea5a99e9e901a4b7b51bb3861077ebe17d9004` after the exact-head portable matrix
passed (run 46085912168). The operator accepted the bounded controller-only
result. Lease acquisition/release is inferred from reviewed control flow and
reported registry disposition, not directly sampled; post-exit process-tree
emptiness remains unknown (#215). No workspace execution, unattended dispatch,
provider invocation or general resource-custody qualification is implied.
The attempt is consumed; no replay is authorized.

Deferred: #147/#214 performance qualification and optimization, #215 Windows
process-tree observation, #219 deterministic CLI environment selection, and
#221 prior-head Windows S2 dependency dispatch failure. #193 remains parked.
The final shared research origin remains pending #213's exact-revision checks,
reference-site publication verification and annotated tag decision. The canary
source, measured performance source and final research origin are distinct.

## Source-bound Supervisor execution — 2026-11-27

The [source-binding campaign](docs/research/source-bound-execution-20261127.md)
closed the publication-audit defect #206 measured: the workspace checkpoint set
`PYTHONPATH` and then launched `-I`, so the audit imported the shared
installation while the receipt named the accepted checkout. Production launches
are now inventoried and classified, workspace-bound procedures require a
qualified campaign environment from #206, and an isolated bootstrap inserts and
verifies the bound checkout before the reviewed target runs. A child that cannot
prove its import makes the attempt fail rather than producing a measurement of
unknown provenance. The
[procedure guide](docs/research/source-bound-execution-procedure.md) covers
migration and the bounded #204 handoff; that campaign dispatched no live task.
The later controller-only #204 run is documented above.

## Historical chronology and advertising publication — 2026-11-27

The [DeskMate historical chronology](docs/history/timeline.md) is now a mapped
reference page at `history/chronology`, with three published historical
excerpts: the 1988 Tandy 1000 HX catalog offer, the 1988 catalog's overlapping
DeskMate software listings, and the October 1988 Tandy 1000 SL advertisement.
The operator's standing authorization for publicly available historical
advertising and sales material is recorded in [AGENTS.md](AGENTS.md) and
[LICENSING.md](LICENSING.md); it is an editorial publication decision, not a
copyright license or public-domain finding. Each image is manifest-listed with
origin `historical-advertising-excerpt`, verified source and derivative hashes,
publisher/page/source metadata and the
`LicenseRef-Third-Party-Historical-Advertising` classification. The modern
VintageComputer.net photograph of Personal DeskMate 2 manuals remains an
attributed external link. Source scans and full pages are not published.

## Heterogeneous worker infrastructure — 2026-11-26

The [Supervisor and Observatory campaign](docs/research/heterogeneous-worker-infrastructure-20261126.md)
added a no-model execution backend with a reviewed procedure registry, a
capability-based worker interface, a private campaign registry with exclusive
leases, an allowance-aware selector that keeps token, context and hour
measurements separate, and a read-only campaign projection for the Observatory.
The proven Codex protocol, ledger and live gates are unchanged and remain
unexercised. The [state audit](docs/research/supervisor-observatory-state-audit-20261126.md)
replaces contradictory statements in earlier planning prose; the
[Freebuff discovery](docs/research/freebuff-integration-discovery-20261126.md)
records that no programmatic interface is available without separate
authorization. Two Windows test failures were traced to fixed test-local
budgets under host contention, not to product defects.

An independent review of that work found nineteen integrity defects, all
confirmed and corrected: the execution plan now binds the working-tree content
it will read, the implementation and interpreter it will import, and the
acceptance it was approved under; leases are keyed by canonical resource
identity and carry the owner's process identity; recovery distinguishes an
owner from its descendants; and exit states separate completed, failed,
refused, cancelled, timed-out and uncertain. The
[integrity report](docs/research/execution-integrity-20261126.md) records the
evidence for each correction, and the
[upstream research](docs/research/freebuff-upstream-integration-20261126.md)
withdraws the earlier authenticated-endpoint probe in favour of the paid SDK or
in-binary ACP, because Freebuff refuses third-party clients with a ban warning.

## Print Companion and native printing — 2026-11-23

The [RSX Print Companion campaign](docs/research/print-companion-20261123.md)
opened all five branches and captured IBM Graphic and HP LaserJet jobs
for the same native greeting card through isolated LPT1. The IBM raster
reconstruction exposes the original two-panel print layout on Letter.

## Tandy OEM America Online 1.3 — 2026-11-23

The [RSX AOL campaign](docs/research/rsx-aol13-20261123.md) ran the
original installer under Tandy MS-DOS 5.00 and reproduced launch from
both DOS and the stock DeskMate 03.04.04 shortcut. A one-line GEOS
configuration change bypassed unfinished hardware setup for offline
testing. A synthetic note saved from the DOS launch reopened after
launch from DeskMate. The original `TANDYAOL` media and commercial
installation remain in the lab.

## Corkboard and Home Organizer storage — 2026-11-23

[Native Corkboard trials](docs/research/deskmate-corkboard-20261123.md)
on the RSX, SL/2, and generic 3.05 identify `DMNOTEPD.ACC` as the F10
accessory and `DMCORKBD` as its persistent text buffer. RSX Information
Center 3.61 reads and writes the same buffer from its dashboard. Clear
can leave the prior text recoverable. The separate Financial Notebook
and Collections applications use the common 1 KiB database framing also
seen in Information Center's message database and Filer. The campaign
adds measured read-only inspection, native synthetic fixtures, and
release-by-release evidence.

## Post-merge handoff and current investigation order — 2026-11-22

[PR #164](https://github.com/smartyhall/deskmate-formats/pull/164)
merged after its pull-request test matrix passed. The alternate DeskMate 03.05.00,
SL/2 ROM startup, and related RL/RLX controls are now documented in
[the experiment report](docs/research/deskmate-305-variants-sl2-20261122.md)
with release identities, native captures, and preserved private checkpoints.
The SL/2 needed factory EEPROM initialization before its ROM DOS and ROM
DeskMate startup could be reproduced; exact-machine RL/RLX follow-ups remain open.

**Next bounded native campaign:** [Corkboard #165](https://github.com/smartyhall/deskmate-formats/issues/165)
should locate any genuine Corkboard module and saved specimen in the preserved
DOS releases, then compare its storage with the now-observed Information
Center 3.61 and Filer databases. Do not treat `NOTEBOOK.PDM` as Corkboard
without independent identity evidence, and do not assume format compatibility.

**Communications status:** [Telecommunications 008](docs/research/deskmate-telecom-008.md)
has established one thing from the binary under test: `TELECOM.PDM` carries
XMODEM-specific message strings, including `XMODEM FILE TRANSFER`, `Checksum
error`, `Wrong BLK#` and `Too many tries`. It has **not** established an XMODEM
implementation, block sequencing, checksum verification, bounded retries or a
reachable selection — no call site or control table was decoded, and a block-mode
reading of those strings is recorded as a hypothesis. The manual dialog's protocol
selection remains unqualified: the checkpoint's one native session never reached
the dialog, and cells C1–C4 still depend on a positive selection. The same
checkpoint's launcher failure was caused by a stale installed wheel rather than by
the packaged launcher — a historical finding, since on 2026-12-08 the installed `lab`
modules digest identically to `main` after a separate maintenance campaign replaced
them, which this campaign neither performed nor qualifies. Its two releases were
attested without operator authorization; both are recorded in the
[launcher identity investigation](docs/research/deskmate-telecom-008-launcher-identity.md)
and the [ownership incidents](docs/evidence/telecom-008-ownership-incidents.json).
The next bounded step is the capture-bound reachability route in
[the protocol-selection record](docs/research/deskmate-telecom-008-protocol-selection.md),
which refuses to advance past a state it did not capture. That gate was corrected on
2026-12-08 after its housekeeping review and again on 2026-12-10 after its integration
review: required findings must be exactly the boolean `True`, a capture must carry a
reference, session, digest and size rather than a bare name, and verification is
reported as not performed, rejected, failed or accepted, so a refused finding is not
blamed on the verifier. `established` and `complete` now require verifier acceptance,
and a verifier-less gate reports `structural_only` completion. A refused step keeps
its capture, and evidence submitted for another step is kept under its own
`submitted_step` without crediting the expected gesture. Its 42 offline tests qualify
the harness only; no emulator was launched, no resource was reserved or released, and
the shared package was not modified in this correction. Native work stays suspended until the shared
controller is corrected by its own maintenance campaign, the operator dispositions the
two ownership incidents, resource ownership is re-established and a separate
resumption is authorized.

**Queued communications investigations:** [DOS Telecom #167](https://github.com/smartyhall/deskmate-formats/issues/167)
is a controlled two-86Box, virtual-modem and native transfer-protocol study.
[PC-Link #166](https://github.com/smartyhall/deskmate-formats/issues/166)
is a separate, later service-protocol/revival study; compatibility with
Commodore QuantumLink is a hypothesis, not an established feature.
Keep experiments local, synthetic, and version-specific.

**CI efficiency:** [Windows profiling #147](https://github.com/smartyhall/deskmate-formats/issues/147)
now has per-test evidence from the recent PR #164 runs. The same 731-test
portable suite took approximately 78–84 seconds on Ubuntu and 395–531 seconds
on Windows, principally in supervisor/process tests. Instrument this
separately from application archaeology; preserve all safety and
fail-closed assertions.

**Research sequence:** Prioritize the DOS DeskMate family, its release
lineage, runtime, and native formats. Cross-system investigation of
Color Computer DeskMate and comparisons with OS-9 or GEOS are deferred until
the DOS evidence is better established. The historical
[chronology PR #155](https://github.com/smartyhall/deskmate-formats/pull/155)
remains intentionally **draft/unpublished**, with period-image preparation and
source reconciliation still required. The last
[Codex usage completion receipt](docs/evidence/codex-usage/20261122-305-sl2-completion.json)
is a historical checkpoint, not a live account quota reading.

## Alternate 3.05 and SL/2 ROM recovery — 2026-11-22

The [follow-up campaign](docs/research/deskmate-305-variants-sl2-20261122.md)
reproduced the alternate DeskMate 03.05.00 install on the RSX. Its
Desktop 3.69 replaces the raw-media Desktop 3.68's PC-Link shortcut
with Hangman, and the separate Thesaurus works in Text. A controlled
EEPROM comparison recovered both ROM DOS and the SL/2 ROM DeskMate
desktop. Address Book, Calendar, Music, and Sound opened under that
runtime. Related-machine trials opened the RL CookBook on the SL/2
and booted RLX B DOS media on the RSX.

Exact TL, TL/2, 1100 FD, RL/RL-HD, and RLX-HD B profiles remain open
in the pinned lab build. See the [updated release matrix](docs/ecosystem/deskmate-evolution-releases.json)
for qualified media and acquisition leads.

## Historical release survey and RSX home automation — 2026-11-22

The reviewed [DeskMate Evolution Atlas](docs/ecosystem/deskmate-evolution-atlas.md)
(PR [#161](https://github.com/smartyhall/deskmate-formats/pull/161))
catalogs 23 distributions, archive variants, and documentary leads,
11 backed by native desktop or application observations. It separates
original DeskMate and DeskMate II, Personal DeskMate, generic DeskMate 3.x,
and machine-specific OEM distributions; the [release matrix](docs/ecosystem/deskmate-evolution-releases.json)
distinguishes documentary evidence from verified media and successful launches.

The RSX OEM 03.04.04 campaign (merged PR [#162](https://github.com/smartyhall/deskmate-formats/pull/162))
completed the six-disk native hard-disk installation and tested the
distinctive household applications. [Automatic House 01.08](docs/research/deskmate-automatic-house-x10.md)
created a synthetic floor plan, two-device routine, and daily schedule,
then reopened them after a cold boot. DeskMate sent measured **CP290**
serial frames at 600 baud, 8N1 to an **offline simulated controller**:
direct lamp action, timer transfer, and schedule readback were observed.
This is *not* evidence of physical X10 signaling or general CP290
compatibility. [Information Center 3.61](docs/research/deskmate-rsx-oem-recovery-20261122.md#information-center)
saved and reopened synthetic messages; a byte-verified 6,144-byte native
database specimen and representative framebuffer captures are published.

**Current site:** The BOOTSTRA.386-inspired Eleventy reference is built
from [docs/site/page-map.json](docs/site/page-map.json) and deployed
at [deskmate.retroconnect.org](https://deskmate.retroconnect.org/).
The RSX application research and atlas are now linked from the site.
The prior generic 3.02, 3.03.01, and 3.05 comparisons remain available.

**Open historical work:** [installation roadmap #153](https://github.com/smartyhall/deskmate-formats/issues/153)
continues beyond the completed releases. The CP290 model covers
only observed commands; multi-event scheduling, dimming, time progression,
and physical-hardware validation remain separate future work.
[Chronology PR #155](https://github.com/smartyhall/deskmate-formats/pull/155)
is still an **editorial draft** pending verified period-image preparation,
source checking, and reconciliation with the now-completed release atlas.
The [Faxback publication project #154](https://github.com/smartyhall/deskmate-formats/issues/154)
remains staged and requires the prescribed per-document review; do not
confuse archive-mirror completeness with publication completion.

## TVDog archive intelligence — 2026-11-19

The first [mirror verification](docs/ecosystem/tvdog-mirror-verification.md)
rehashes 958 originals and 62 directory listings. The manifest records
9,015 remaining transfers at that checkpoint. The downloader now persists
and honors bounded retry cooldowns. The private
[offline index](tools/archive/intelligence.md) follows committed verified
receipts and reuses extraction and text by content identity.

The [annotated reference catalog](docs/ecosystem/tvdog-reference.md) records
Express Publisher 1.00, Q&A Write 1.00, DM_Music 1.04, SDK materials, and
period community collections. Express Publisher adds the Dingbat2 and
Springer FF1 profiles. Historical files drove bounded Text margin recovery
and opt-in Music sector-padding recovery. The
[demonstrator purchase facts](docs/ecosystem/demonstrator-purchase-facts.md)
pin period prices and source-specific compatibility evidence. See the
[campaign handoff](docs/research/tvdog-intelligence-20261119.md) for
measurements, private locations and remaining native trials.

## Ecosystem preservation and living demonstrator — 2026-11-19

The operator expanded the long-term preservation scope to dedicated
third-party DeskMate applications, companion modules and their native
file formats. The initial [ecosystem catalog](docs/ecosystem/README.md)
and [demonstrator plan](docs/ecosystem/demonstrator.md) distinguish
historical documentation, media acquisition, installation and format
qualification. No new installation or third-party parser is claimed.
The [acquisition handoff](docs/ecosystem/acquisitions.md) pins two
operator-supplied archives for the next Draw/font campaign.

## Draw II typography, raster and browser authoring — 2026-11-19

The shared graphics engine reads the outline command streams in all
672 glyph records of the pinned Cobb, Dixon and Marin resources. It
accepts local FF1s for SVG and experimental RSX raster output. The two
new frozen comparison milestones raise typography foreground overlap
to 43.76% and retain Cedar Lake at 99.91%. Nine isolated oblique grids
match the native RSX pixels. The offline browser can author native FIGs
from a blank canvas, including a grouped four-object control that Draw
opened, moved, saved and reopened. Native Draw flattens the group
during that move. [Draw II evidence](docs/research/draw-ii-20261119.md).

## Draw preservation and native graphics — 2026-11-19

The Draw campaign freezes four original native-resaved figures and
19 diagnostic inputs. Four immutable comparison milestones pair those
exact inputs with genuine RSX framebuffer crops, the PR #120 baseline,
shared quadratic SVGs and two independent raster profiles. A local
browser gallery and offline FIG Workbench provide visual comparison,
inspection, and the first native-validated edits. The 206-figure
historical inventory, explicit arc recovery, Python writing operations
and native Text/Filer transfers are documented in the
[campaign report](docs/research/draw-campaign-20261119.md).

## Independent sampled Music playback — 2026-11-18

The [v1 listening suite](examples/music-listening/README.md) contains
ten native RSX DAC and PR #118 renderer pairs. Five original passages
use three synthetic Sound instruments and five use the original Tandy
Clarinet, Piano, Bells and Cello bank. The frozen score and instrument
specification, capture provenance, and quantitative comparisons accompany
the audio.

The experimental interleaved RSX DAC mode improves aligned waveform
correlation in all ten listening cases. The default Music CLI can
stream longer scores with an explicit frame budget. The historical
comparison now covers 40 of 62 scores at 48 kHz using the established
bank. [Trace and compatibility report](docs/research/music-playback-trace-20261118.md)

The Music CLI and Preservation Workbench render sampled PCM/WAV using an
explicit SND collection. The RSX model uses measured numeric binding,
sample ranges, sustain boundaries, block-quantized tempo and bounded
repeat execution. Native DAC comparisons cover synthetic instruments,
ties, slurs, dynamics, multiple voices and historical scores. Gate and
mixing approximations remain visible in exported metadata.

All 62 historical scores now pass written-word interpretation. MIDI
coverage grew from 15 to 51. The retained instrument bank rendered 37
complete scores at 48 kHz and three additional long scores at 24 kHz.
Remaining execution failures center on repeat cuts and missing instruments.
[Campaign and reproducibility report](docs/research/sampled-music-playback-20261118.md)

## Sound and Music preservation campaign — 2026-11-18

The standalone 3.05.00 distribution lacks the audio modules. The RSX OEM
Sound and Music applications ran on a disposable Tandy 1000 RSX using
the 3.05 runtime and measured OEM resources. Exact native synthetic saves
establish later Sound PCM, native compression and three-voice notation.

The bounded Sound reader recovers unsigned mono PCM from both generations
and both compression modes. The Music reader preserves three voice streams,
conductor instructions and opaque words. The Workbench adds local WAV playback
and MIDI for supported linear scores, including tempo changes and ties. An
emulated DAC capture verifies external SND playback, octave transposition,
and a repeat control in Music. The private collection provides
16 distinct Sound files, 62 distinct Music scores, and 206 Draw comparators.
See the [Sound research](docs/research/sound-native-20261118.md),
[Music research](docs/research/music-native-20261118.md) and
[historical archive report](docs/research/audio-historical-corpus-20261118.md).

## Preservation Workbench Phase I — 2026-11-18

The read-only `deskmate-preserve` command recognizes the measured profiles of
all six principal DeskMate 3.05 families and exports individually verifiable
bundles. Worksheet provides a grid and two CSV views, Text interleaves literal
text with local SVG illustrations, Draw exports SVG with the stored palette,
and Filer combines ordered DATA records with recovered card/report geometry.
Calendar and Address Book provide strict interchange where representable,
with additional iCalendar and vCard projections for the measured fields.
Batch exports include an offline collection index and per-file outcomes.

Portable regression coverage includes all 44 native Worksheet specimens,
native Text picture order and formatting, synthetic Form Setup specimens,
two named Calendars and a native two-contact Address Book. The end-to-end
demo verifies a six-family collection. The manifest documents the profile,
opaque fields, approximations and omissions while preserving the original
bytes. [Workbench guide](docs/preservation-workbench.md)

## Worksheet research checkpoint — 2026-11-17

The dedicated Worksheet branch preserves 44 exact native synthetic WKS
files and a bounded reader for all five cell categories. Controls establish
the packed TOPLIST layout, counted dummies, rebased memory pointers,
one-based grid, NUL string pool and binary64 values. Native formula
copies distinguish relative references from `#` absolute references.
Stored formula results can remain stale across a save and reopen.
See the [native Worksheet report](docs/research/worksheet-native-20261117.md)
and [evidence receipt](docs/evidence/worksheet-native-20261117.json).

The preceding native graphics campaign is integrated by
[PR #112](https://github.com/smartyhall/deskmate-formats/pull/112) at
`a5d3a713e808fd0e73fbc6ae6c09104a90020260`. Its
[native report](docs/research/graphics-native-20261117.md) supersedes the
historical graphics proposal below.

## Manufacturer-derived Appendix A reference layer — 2026-11-17

The [Tandy format crosswalk](docs/reference/tandy-format-crosswalk.md) now indexes [common Page Setup headers](docs/reference/tandy-common-headers.md), [Address Book](docs/reference/tandy-addressbook-format.md), [Calendar](docs/reference/tandy-calendar-format.md), [Draw](docs/reference/tandy-draw-format.md), [Filer/Form Setup](docs/reference/tandy-filer-format.md), [Text](docs/reference/tandy-text-format.md), and [Worksheet](docs/reference/tandy-worksheet-format.md). These are original technical paraphrases from the operator-provided DeskMate Development System 03.05.00 Development Guide, Appendix A, with page references, uncertainties and specific native-test targets. They **do not add new experimental evidence** or expand measured reader/writer support. The proprietary manual is not redistributed.

## Proposed next research — Draw, Filer graphics and Text embedding (2026-11-17)

The next cross-application campaign is documented in [the graphical-format research plan](docs/research/graphics-cross-application-plan-20261117.md). The operator-provided DeskMate Development System 03.05.00 Development Guide, Appendix A, explicitly describes Draw graphics forms, Filer's ASCII-constrained GRAPHICS storage and Draw pictures pasted into Text (length-delimited picture paragraphs). The plan prioritizes a native Draw corpus, early Draw-to-Text embedding controls and separately created Form Setup graphics for three-way comparison. **This is a proposal, not completed native evidence.** [PR #110](https://github.com/smartyhall/deskmate-formats/pull/110) contains the preceding Filer/Text campaign and is now merged into `main` at `eccdf2c85c3c1382096d140c0bec8e9892016c32`; use the integrated Filer/Text reports as the native baseline.

## Latest integrated checkpoint — 2026-11-17, PRs #107 and #108 merged

**Native Calendar index-maintenance trigger and bounded writer:** [PR #107](https://github.com/smartyhall/deskmate-formats/pull/107) merged as `f24fa9bfd91e79af1fee5ebeee177efd7af03ca7`, after all four Windows/Ubuntu Python 3.13/3.14 CI jobs passed. A DOS-only boot and two stop-while-open controls left the disk unchanged, while two independent clean Calendar open/close trials rewrote only the PERSONAL index page on 61-event and 59-event inputs, splitting the first full group `41→20+21` and shifting the existing second group. The observations link the durable write to clean close, **not uniquely to the instant of in-memory restructuring**; the native table-close configuration UPDATE_ROW is the strongest static explanation, not an instrumented runtime trace. Published application-written outputs and independently constructed byte oracles agree. The opt-in `calendar.maintenance` API supports only measured single-PERSONAL 59/61-event eight-page index normalization and same-length printable ASCII description edits. A normalized tool candidate survived native read/detail/cancel unchanged; native edit/save/reopen changed only the intended five description bytes. General balancing, arbitrary counts and multi-calendar mutation are not qualified. See [trigger report](docs/research/calendar-index-trigger-20261117.md) and [writer report](docs/research/calendar-writer-maintenance-20261117.md).

**Address Book two-contact native checkpoint:** [PR #108](https://github.com/smartyhall/deskmate-formats/pull/108) merged as `00c69b6224c47f8d6309dc025e9056a127d34c8b`, after all four CI jobs passed. From the published **tool-reconstructed**, historical-hash A01 starting file (the original A01 archive was unavailable), original DeskMate inserted ZULU ALPHA / 555-0100 and saved an exact 10,240-byte result (SHA-256 `c37c62bf2fb16963f910c4d4c80e395d3a42305b55e954435d30ca0f9d3cdf40`). The new row is physically appended at `0x103D` (ID 17) but sorted ahead of USER A by index; a separate read-only reopen verified both contacts. An initial UI repaint inconsistency cleared on selection, without another edit. The exact native file and independent generated replica match byte-for-byte. New `addressbook.experimental_second` is strictly opt-in and exact-A01 / ALPHA-only; other first names/phones have offline-only tests. Secondary/tied FirstName sorting and general third-contact growth remain unresolved. See [native report](docs/research/addressbook-two-contact-native-20261117.md).

**Release status:** Both PRs were independently reviewed, their published fixture bytes/hashes checked, and their PR-head CI passed before merge. The dated *“Successor campaign proposed — PR #107”* paragraph below records its pre-merge state and is superseded by this checkpoint. Neither campaign used an S3 supervisor model-edit dispatch; native Windows sandbox compatibility remains a separate unverified investigation.

## Successor campaign proposed — 2026-11-17, PR #107

[PR #107](https://github.com/smartyhall/deskmate-formats/pull/107) preserves new
controlled native evidence and proposes a bounded maintenance API; these source
changes await independent review and are not yet merged. DOS-only boot preserves
the whole disk. No-edit Calendar open/close rewrites only index page 5: 61 events
split `[41,21,0,0]` to `[20,21,21,0]`; a 59-event forward-insertion control splits
`[41,19,0,0]` to `[20,21,19,0]`. Two stop-while-open controls preserve the whole
disk, including one matched to the clean-exit trial's elapsed time. The durable
rewrite is associated with clean close; earlier in-memory rebuilding versus
close-time writeback remains unobserved. The source-pinned config-row UPDATE_ROW
on table close supplies the strongest explanation. See
[trigger/timing evidence](docs/research/calendar-index-trigger-20261117.md).

The proposed opt-in API normalizes only the measured single-PERSONAL 59/61-event
structural profiles and performs same-length ASCII description replacements
while preserving row addresses/IDs and unrelated bytes. A new normalized writer
candidate survives native open/detail/cancel unchanged; a separate native
five-byte description save preserves its index and survives read-only reopen.
Exact tool/native files and independent raw-byte oracles are published on the PR.
This is selected-event evidence, not general rebalance or multicontact support.
[API, native acceptance and local validation](docs/research/calendar-writer-maintenance-20261117.md).
The earlier merged checkpoint below remains accurate for its dated scope.

## Current checkpoint — 2026-11-17 (post-merge Calendar campaign)

**Direct interactive development — three PRs merged:** [#103](https://github.com/smartyhall/deskmate-formats/pull/103) adds `Alarm: on/off/<undecoded>` to user-appointment text listings with synthetic regressions, without changing the parser, JSON or internal/control records. [#104](https://github.com/smartyhall/deskmate-formats/pull/104) adds per-index-group routing kind and physical endpoint diagnostics, independently tested against native PERSONAL/SECOND fixtures and synthetic repartitions. The former common-parser rejection at `0x1400` was **already resolved** in [#84](https://github.com/smartyhall/deskmate-formats/pull/84); #104 improves visibility and boundary checks rather than introducing general multicalendar writing. [#105](https://github.com/smartyhall/deskmate-formats/pull/105) preserves the native saved result and reproducible verification of one controlled edit/save/reopen. All four Linux/Windows Python 3.13/3.14 CI jobs passed on the reviewed heads of each PR; all three were independently reviewed and merged.

**Native Calendar save/reopen verified within a narrow scope:** Original DeskMate 03.05.00, in a verified disposable 86Box installation, opened the exact published 8,192-byte 61-appointment/30-date month candidate (SHA-256 `d35b10c8e8f0b04e41cd6d16a27b9825531353b00ab503e94b7abd3a11499106`). One declared same-length description edit for PERSONAL ID 77, `Plan 01 / allocator trial` → `Plan 01 / allocator saved`, was saved; a separate read-only reopen showed the changed detail, unchanged times and alarm off. The exact application-saved 8,192-byte file, SHA-256 `4b59c4f30ba21260df8159ac8758077858f1f516efbfc95365c7a5096ccab970`, is committed as [a native saved synthetic fixture](tests/fixtures/application-generated/calendar/native-30-day-edit-save-20261117.cln). Offline checks establish all 61 appointment semantics with only that substitution; all logical locators and row addresses remain, and only `PERSONAL.CLN` changed among 143 installed files after save. This is **selected-event native edit/save/reopen evidence**, not all-date visual inspection, alarm firing, general writer acceptance or arbitrary multicalendar operations. See [trial report](docs/research/calendar-native-save-20261117.md) and [receipt](docs/evidence/calendar-native-save-20261117.json).

**A new index-repartition clue, not yet a trigger proof:** The native save changed exactly 242 Calendar byte positions: 237 on PERSONAL index page 5 and five description bytes on data page 7. Physical index-group occupancy moved from `[41,21,0,0]` to `[20,21,21,0]`, with the index page matching the earlier native empty-SECOND specimen byte-for-byte. Because no second calendar was created during this trial, multicalendar creation is **not necessary** for that rearrangement. The experiment did not sample the unopened/merely-opened database separately, so **open versus edit/save remains unresolved**. The highest-value next control is a *newly authorized* untouched month-file open/close-without-edit trial, with exact before/after Calendar, installed-tree, configuration and NVRAM evidence. See [issue #71](https://github.com/smartyhall/deskmate-formats/issues/71) and [issue #81](https://github.com/smartyhall/deskmate-formats/issues/81).

**Separate supervisor status:** This campaign used directly authorized interactive Codex development, **not** S1 acceptance or S3 native source editing. The S3 revision-2 alarm-listing task remained unaccepted and undispatched; its earlier revision-1 claim remains permanently consumed. Four separate no-model Windows sandbox compatibility attempts were incomplete before native positive/negative write assertions, and do not verify S3 confined writing or native model `apply_patch`. Resume that investigation only by a separate task and grant. The dated 2026-11-16/earlier snapshots below are retained as historical statements and may describe milestones now superseded.

**S3 implementation proposed (2026-11-16):** the [bounded editing workflow](docs/research/codex-supervisor-s3.md) adds explicit version-2 source-editing tasks, disposable Git clones, actual portable validation and a provenance-bound local checkpoint. All execution validation uses synthetic peers; native editing remains unexecuted and separately gated. The first live S2 text analysis completed in [merged PR #98](docs/research/codex-supervisor-s2-first-live-result-20261116.md). The proposed Calendar alarm-listing task is neither accepted nor dispatched.

**Manual S2 implementation — 2026-11-16:** the
[Git-to-Codex text-analysis path](docs/research/codex-supervisor-s2-live-dispatch.md)
adds frozen task-specific prompts, offline inspection and separate dispatch,
model-use and experimental-lab grants using the proven S0 owner. Validation uses
synthetic peers only. The proposed first task is published for review, not accepted
or dispatched. Real S2 remains unverified; issue #86 stays open pending a separately
authorized real Git-delivered model turn and independent answer review.

**S0 LIVE CANARY PASSED — 2026-11-16 UTC:** the separately authorized second
native experiment used reviewed implementation `fe168c86d650f6e8aa4f3187fc4121cf7910783c`
and the exact prepared plan. One owned Codex 0.166.0 app-server created one
persistent thread and submitted one gpt-6-luna/Low turn. The corrected policy
validator accepted the native reply; `S0_CANARY_OK`, terminal notifications,
full history and the on-disk rollout agreed. Owned-child exit was verified;
CLI exit 0, supervisor completed. [Observed report](docs/research/codex-supervisor-s0-second-live-result-20261116.md)
and [sanitized evidence](docs/evidence/supervisor-s0-second-live-20261116.json).
Raw evidence remains private. No retry, restart, S2 dispatch or emulator use
occurred. Issue #58 remains open for broader native restart/resume scope and
independent review; #86 remains open pending separate real-dispatch authority.
Earlier dated records below retain their historical scope.

**Revised lab operating policy — 2026-11-11:**
[Experimental laboratory posture](docs/research/experimental-lab-operating-posture.md)
accepts ordinary risk inside the existing recoverable Windows 10 VM for one
separately authorized S0 protocol canary. No new VM, restricted principal,
or comprehensive OS filesystem/network/descendant confinement is required
*solely* to remove hypothetical VM-local risk. Historic DeskMate software is
a normal **local** lab input; public Git publication is a different boundary.
Retain snapshots, a brief actual host/share/credential exposure review,
durable receipts, no uncertain-op replay and a precise model-use grant.

**Experimental profile implemented — 2026-11-12:** the explicit
`experimental-lab` profile permits one exact-plan authorized S0 sentinel turn
with a separate lab-risk acknowledgment. Default live remains blocked and S2
remains synthetic-only. The [current runbook](docs/research/codex-supervisor-s0-live-canary.md)
and [validation report](docs/research/codex-supervisor-experimental-lab-validation.md)
distinguish accepted VM permissions from unverified OS confinement.
At that checkpoint no real model invocation had occurred; the authorized
second invocation above now passed. The earlier
`BLOCKED` research record below reflects the **former acceptance gate**;
issue #90's second-VM/restricted-user comparison is no longer the selected
first-canary prerequisite.

**S0 live-readiness completed — 2026-11-11 (America/New_York):**
[PR #89](https://github.com/smartyhall/deskmate-formats/pull/89)
(merged `06b29bd620f0ebe61576083fdc42f1781dccb81e`) completed the
credit-interrupted audit of the S0 operator driver with a real Windows 10
**offline** preflight and stricter synthetic checks. Pinned native Codex
0.166.0 and two 321-file schema inventories match recorded hashes; Codex
reported 387 passed portable tests, and all four final-head GitHub Windows/
Ubuntu CI jobs passed. No actual app-server/model session, guest operation
or auth provisioning was performed.

**Decision: BLOCKED — SPECIFIC REMEDIATION REQUIRED.** The S0 driver now
refuses live execution *before child launch*, irrespective of an operator
plan-digest attestation. Synthetic evidence confirms that environment/cwd
sanitization alone does not contain filesystem or loopback access. Real
OS-enforced file/network/descendant isolation, effective Codex tool/config
restrictions and secure auth provisioning remain unresolved. Do not treat
late event/history checks as containment. [Research report](docs/research/codex-supervisor-s0-readiness.md)
and [structured receipt](docs/evidence/supervisor-readiness-20261111.json).
Next scoped decision [issue #90](https://github.com/smartyhall/deskmate-formats/issues/90)
compares disposable Windows execution environments with low-privilege host
containment and synthetic denial tests; [issue #58](https://github.com/smartyhall/deskmate-formats/issues/58)
retains the real S0 authorization gate and [issue #86](https://github.com/smartyhall/deskmate-formats/issues/86)
retains the subsequent real S2 dispatch gate.

**Earlier merged milestone below — 2026-11-08:** preserved for its dated scope.

**Supervisor merged checkpoint — 2026-11-08 (America/New_York):**
[PR #87](https://github.com/smartyhall/deskmate-formats/pull/87)
(merged `825f9bde92aec087f20fa2a7dcbc82229d532a88`)
added an installable single-use S0 operator driver and **synthetic-only**
S1-accepted-task-to-S2 dispatch bridge. The task's exact Git/queue acceptance
and a separate dispatch grant are checked, with private operation receipts
and read-only Observatory results. The published synthetic demonstration
performed one supervised synthetic thread/turn; no original Codex model,
86Box guest, VM media, paid call, daemon or control listener was used.
Codex reported 375 passing portable tests, including 58 focused supervisor
tests; all four final-head GitHub Windows/Ubuntu CI jobs passed.
[Runbook](docs/research/codex-supervisor-operator-driver.md) and
[evidence receipt](docs/evidence/supervisor-offline-driver-20261108.json).
**Issue #86 remains open:** the first real S0 canary and live S2 task execution
still require separate explicit authorization and effective-isolation review.

**Current merged checkpoint — 2026-11-08 (America/New_York):**
[PR #83](https://github.com/smartyhall/deskmate-formats/pull/83) published
the exact operator-produced, synthetic-data FIRST SECOND appointment fixture
(merged `30e5db48de104c844e935049364174d13ce5050a`).
[PR #84](https://github.com/smartyhall/deskmate-formats/pull/84) implemented
bounded SDK-profile reading of named PERSONAL and SECOND calendars and two
explicitly experimental exact-source writers (merged
`43a6a5734408ef81c010a004c2e4a44ac34f4def`). The reader reports
61 PERSONAL and zero/one SECOND appointments in the two original native
specimens. Both generated whole files reproduce their corresponding original
native file SHA-256 **exactly**, with separately retained native/operator versus
tool-generated provenance. This is released offline-validated source code,
**not** broad writer support, an independently instrumented native save/reopen
or a proven general index balancer. All four GitHub CI jobs passed for #83/#84.
[Campaign and limitations](docs/research/calendar-multicalendar-reader-writer.md).

[PR #80](https://github.com/smartyhall/deskmate-formats/pull/80)
(merged `8b47ab08698ea601308707703e14fe98d342dd8c`) adds the
source-pinned Address Book LastName/FirstName insertion trace and conservative
two-contact byte predictions, **not** a new native two-contact file or writer.
Its four CI jobs passed; issue #70 remains open for actual native verification.

The operator granted standing authority on 2026-11-08 for ChatGPT to merge
ready, passing Codex PRs after independent review. This does not authorize
Codex workers to self-merge or to execute paid Codex turns or native guest actions.
S0 now has an installable operator driver; the S1-to-S0 bridge has a separately
gated synthetic-only demonstration. The authorized real S0 canary above now
passed; real S2 dispatch remains unproven and separately gated.
[Operator driver and next-canary gates](docs/research/codex-supervisor-operator-driver.md).
[Supervisor design and rollout](docs/research/codex-supervisor-design.md).

**Historical snapshot below — 2026-11-07:** preserved for its dated context,
including now-superseded statements about native Calendar display and current
implementation scope.

**Snapshot:** 2026-11-07 (America/New_York), after publication of the
30-day Calendar in [PR #78](https://github.com/smartyhall/deskmate-formats/pull/78),
merged as `0cba552411d96376cce5db3c6d4907cc8e9b4ace` on `main`.
The allocator implementation remains from merged PR #75, and the synthetic-fixture
publication policy from merged PR #77.

**30-day publication on `codex/publish-calendar-30-days` ([merged #78](https://github.com/smartyhall/deskmate-formats/pull/78)):**
the complete [8,192-byte Calendar](tests/fixtures/application-generated/calendar/sdk-30-days-allocator-tool-generated.cln)
has been regenerated and matched byte for byte against the preserved allocator
candidate, SHA-256 `d35b10c8e8f0b04e41cd6d16a27b9825531353b00ab503e94b7abd3a11499106`.
The [61-appointment listing](tests/fixtures/application-generated/calendar/sdk-30-days-allocator-tool-generated.expected.json),
[operator download/inspection guide](docs/research/calendar-30-day-native-acceptance.md)
and [publication receipt](docs/evidence/calendar-30-day-publication.json) prepare
native acceptance across all 30 dates and pages 4, 6 and 7. This is **tool-generated,
independently checked offline, not application-produced or native-accepted**.
No emulator/guest operation or native save occurred. Source E02 and the prior
14-day fixture are unchanged. The exact binary and expected listing are now
published on `main`; **native read/display and persistence acceptance remain open**.

This is a concise, public **capability and handoff snapshot**, not a reconstruction
of an older missing `PROJECT_STATUS.md`, a substitute for private experiment
receipts or a live work monitor. Update after verified merges. A result reported
from a draft PR or current experiment is not a released capability.

The immediate objective is **useful Calendar and Address Book files**, validated
independently in DeskMate. Tests in which our reader accepts our writer's output
do not by themselves establish native compatibility.

**Allocator continuation on `codex/dmdb-page-allocator`
([merged #75](https://github.com/smartyhall/deskmate-formats/pull/75)):** campaign base
`8c1e7aa6f6aac04c3167d141f981e10f1d3b860e`.
[Static DMDB investigation](docs/research/dmdb-page-allocator.md) decoded packed
12-bit page chains and reproduced both published E15/E19 header transitions;
original E15/E19 bytes remain unavailable. A separate E02-only, opt-in new-file
builder now produces an independently checked **61-appointment / 30-date /
eight-page candidate**. Existing six-page append profiles stay unchanged.
This is tool-generated and **native open/save acceptance is pending**. No emulator
or Address Book trial was run. The separate experimental builder is now merged,
while the established six-page writer and native-accepted scope are unchanged.
See the successor report/receipt for exact source, candidate and validation identities.

## Evidence vocabulary

- **Implemented:** checked-in source; only the documented test scopes are claimed.
- **Native observed:** tested through an original DeskMate application in a
  controlled emulator experiment.
- **Operator-reported native display:** human inspection in original DeskMate;
  retain the report's scope separately from hash-pinned controlled experiments.
- **Offline tested:** verified by byte comparisons, fixtures or synthetic tests
  without new application interaction.
- **Proposed / unresolved:** an engineering target or hypothesis, not an observed
  storage rule or completed operation.

Dated experiment reports retain what was known *at their respective checkpoints*.
Use [compatibility](docs/compatibility.md) for current supported profiles and
the [README](README.md) for commands.

## Current capabilities

| Area | Implemented or observed | Remaining limits |
| --- | --- | --- |
| Calendar `PERSONAL.CLN` | [Reader and writer](docs/compatibility.md) retain the measured default and SDK profiles; the operator reports **29 appointments / 14 dates** displayed correctly with alarm states in DeskMate. A **separate opt-in E02-only experimental builder** generates an offline-checked **61-appointment / 30-date** candidate ([allocator report](docs/research/dmdb-page-allocator.md)). | Six-page append profiles are unchanged. The 30-day candidate has **not** been opened or saved in DeskMate; native page traversal, persistence and alarm firing remain unverified. Experimental growth is limited to eight pages and rejects unsupported operations. |
| Calendar page behavior | Static 3.05 reader/writer routines identify **packed 12-bit page chains** and reproduce E15/E19 header deltas; a bounded new-file builder now links pages 4→6→7. E16–E18 remain evidence of retained deletions and append behavior. [Source report](docs/research/dmdb-page-allocator.md). | The original E15/E19 files were unavailable in this run; there is no native test of the new 8-page file, no general allocator, and no deletion/reclamation or index-growth writer. |
| Address Book `PERSONAL.ADR` | [Reader](docs/research/addressbook-codec.md) preserves the ten-page/four-table layout, 16 raw contact fields and opaque tables. Empty-to-one writer reproduces **all four** A01–A04 application-produced whole-file SHA-256 hashes using a pinned source template. | 25 fictional contacts were generated in **25 separate one-contact files**, not one populated book. A second insertion, sort/collation rules, additional pages and broad optional field semantics are unverified. |
| Shared DMDB database structures | [Common structural reader](src/deskmate_formats/database.py) and [cross-application evidence](docs/research/cross-application-db.md) cover page framing, schemas, records and indexes. [Call study](docs/research/database-call-review.md) finds code-backed DMDB binding/call thunks in Calendar, Address Book and Filer. | No universal allocation writer or proven runtime DMDB export binding. Shared call interfaces do not establish identical application policies. |
| Interchange | [Version-1 semantic Python/JSON contract](docs/interoperability.md), explicit loss reports, source-snapshot IDs and example files are implemented. | No general native edit/delete, lossless reconstruction, stable external UID mapping or CalDAV/CardDAV network synchronization. |
| Filer | [Native campaign](docs/research/filer-native-20261117.md) covers empty-to-two records, menu changes, editing, deletion, sort configuration and page growth. A new Form Setup schema and its populated version exercise the [bounded inspector](src/deskmate_formats/filer.py). [DIALOG-INPUT-001](docs/research/dialog-input-001-20261215.md) adds keyboard-only Find equality/range and a completed Sort. [FR-01F](docs/research/filer-selected-comparisons-20261217.md) directly enumerates selected-record membership, qualifies Find tab order and validation probes, directly observed forward and backward selected-set traversal with lower-bound saturation in a 2026-12-18 follow-up (Ctrl+First then Ctrl+Previous and full reverse traversal from Ctrl+Last with three additional Previous presses beyond the first selected record on unsorted and sorted fixtures), measures case-insensitive text, lexical masked K-column numeric-looking and Date comparison, numeric kind `N` comparison, long shared-prefix routes, native IDs 16–255 and bounded stale-tail acceptance. | Legacy five-field DBCOLS rows remain outside the reader's profile. Arbitrary or malformed directory tails stay refused; the Filer profile accepts only the bounded observed residue (`02 03` or decimal ordinal tokens ending `01 02 03`). Internal comparison, routing and next-ID counter routines are not traced, and record counts above 255 remain unmeasured. |
| Text | [Native corpus and extractor](docs/research/text-native-20261117.md) cover plain and default-header formatted streams, mixed bold/underline, centering, soft wrap and a multi-cluster document. | Pictures, other layout controls and alternate headers remain open. |
| 86Box and Observatory | Native authenticated loopback client, held DOS guest evidence, and [Observatory M0/M1](docs/research/observatory-v2-m0-m1.md) read-only publication with [M2](docs/research/observatory-v2-m2.md) opt-in Codex telemetry. Scoped held-canary verification recorded 0 ms guest advance. | No proven unattended service/old-browser acceptance; launcher startup timeout still warrants safe reconciliation [#35](https://github.com/smartyhall/deskmate-formats/issues/35). |
| Supervisor | [S0](docs/research/codex-supervisor-s0.md) owned protocol/receipts and [installable driver](docs/research/codex-supervisor-operator-driver.md); [real single-turn S0 canary passed](docs/research/codex-supervisor-s0-second-live-result-20261116.md); [S1](docs/research/codex-supervisor-s1.md) trusted Git intake; synthetic-only S2 bridge. Deterministic procedures now bind plan, source, interpreter, modules, resources and recovery, with [process-tree observation semantics](docs/research/process-tree-observation-20261127.md), an [observation/termination-authority boundary](docs/research/termination-authority-20261127.md) (identity-bound members, `pidfd`/process-handle signalling, no tree-wide walks) and a qualified Windows [Job Object experiment](src/deskmate_formats/supervisor/job_object.py). | Native restart/resume and real S2 dispatch remain unverified. A queued task is not execution authority; further live operations require separate authorization. Custody is cooperating-owner only: no OS sandbox, no job-object execution path yet, and a descendant that leaves the recorded session or breaks away is outside the observation. Only an identity-bound member of a kernel-held scope may be signalled, so Windows descendant custody stays `unknown` and its recovery/reclamation require explicit confirmation. A session counts only while its leader record still carries the recorded identity, so a recycled session number grants nothing; a group signal additionally requires custody of the unreaped direct child, and live processes that cannot be bound to the attempt are recorded as `custody: "uncertain"` rather than as cleanup. A candidate's membership is revalidated after its own record is read and against the recorded boot, and the numeric group signal takes the live unreaped child rather than any stored custody value. |
| Windows lab | Existing Windows 10 Pro research VM and [source-only provisioning work](deployment/windows10/INTEGRATION-STATUS.md). | Fresh full ISO/OOBE and recovery validation incomplete; system modifications need explicit review [#32](https://github.com/smartyhall/deskmate-formats/issues/32). |

Worksheet and Draw remain outside implemented application codecs. See
[format inventory](docs/inventory.md).

## Database campaign checkpoints

The [database implementation report](docs/research/database-campaign.md)
contains details, limitations, private-evidence boundaries and reproducibility
instructions. Milestones were checkpointed on a dedicated Codex branch:

| Milestone | Result | Original checkpoint |
| --- | --- | --- |
| M0 | Windows/Python preflight; offline work avoided the uncertain 86Box startup path. | [Campaign report](docs/research/database-campaign.md) |
| M1 | Bounded common directory/column/index/record reader. | `0158cf8e9086d0292ae43c5aab30470163418a71` |
| M2 | SDK Calendar codec; 29 events over 14 days; page-reader extensions. | `5067da55c5ec3ac97f4d855cddec297e0e022376` |
| M3 | Address Book reader and one-contact writer; four independent native hash matches. | `ca06dd9a5ec5c648940c0981760c6e4bfd5e4fb3` |
| M4–M5 | Independent fixed-profile output checker, strict JSON interchange and loss accounting. | `4f761f9a43163dd90e89f03d910925772a43ecdf` |

The 30-day attempt stopped safely after **39 additions / 40 total events**
with **12 free record bytes**. Its incomplete prefix was archived privately; a
full-month deliverable is not claimed. The 14-day result is 6,144 bytes with
SHA-256 `85ad05d6bf58540e32349bbb559301d36aced164741b03b09b30d63f22d636ac`.
See the [public hashes and provenance](docs/evidence/database-campaign.json).

Phase II from `codex/database-phase-ii`, [merged PR #73](https://github.com/smartyhall/deskmate-formats/pull/73):
[source findings, independent diagnostic and operator runbooks](docs/research/database-phase-ii.md)
are prepared for #70/#71. SDK source documents LastName/FirstName ordering;
native second-contact insertion remains unmeasured. The diagnostic checks E15/E19
published hash/delta predictions without treating synthetic controls as originals.
No multicontact writer or page allocator was enabled; no new Calendar generated.
Current validation: **321 portable tests passed (135.970 s)** and **2 focused
private oracle tests passed (0.059 s)**. Seven diagnostic tests were rerun after
making their synthetic header vectors independent of the diagnostic's constants;
all passed (0.100 s). Ruff, REUSE, repository audit and wheel/sdist build passed.
See the [Phase II receipt](docs/evidence/database-phase-ii.json). This run requested
**0 ms** of emulated execution; actual guest-clock delta was **not measured**.

Reported campaign validation: **313 portable tests passed**, **two private
pinned-baseline hash-oracle tests passed**, plus independent output checks, Ruff,
REUSE, repository audit and isolated wheel smoke tests. The original E15–E19
private specimen archives were not available for that run. No new native
database acceptance test occurred during that earlier campaign; no real
guest-clock delta was measured. The later operator-reported native display
milestone is recorded separately below; it does not establish save persistence.

## Next practical gates

1. **Calendar display milestone achieved; controlled persistence remains open:**
   the operator reviewed all 29 appointments and displayed alarm states in native
   DeskMate. [Issue #69](https://github.com/smartyhall/deskmate-formats/issues/69)
   remains open for hash-pinned installed-file identity, manifests and a separately
   authorized controlled save. No-op OK does not establish an actual rewrite.
2. **Second Address Book contact:** a controlled, freshly cloned A01 scenario
   must establish index ordering/counters/physical append before a multi-contact
   writer is generalized. [Discriminating trial](docs/research/addressbook-codec.md).
3. **Calendar native multipage acceptance:** verify the hash-pinned 61-appointment,
   30-date candidate on a separately authorized disposable DeskMate installation,
   including records on pages 4, 6 and 7. Distinguish display/read traversal from
   an independently approved one-edit/save persistence test. [Download and checklist](docs/research/calendar-30-day-native-acceptance.md).
   A tool-generated full month exists; **native compatibility is not yet established**.
4. **Future sync semantics:** preserve high-precision original CalDAV times when
   the native projected representation is unchanged; interpret confirmed changes
   at the supported quarter-hour granularity, with conflict and tied-start
   handling. This is a **design requirement, not implemented sync**. See
   [operator UI evidence](docs/research/calendar-ui-time-normalization.md)
   and [interop policy](docs/interoperability.md).
5. **Infrastructure only when blocking:** unresolved DMDB binding [#25](https://github.com/smartyhall/deskmate-formats/issues/25),
   launcher safety [#35](https://github.com/smartyhall/deskmate-formats/issues/35),
   Filer enablement [#54](https://github.com/smartyhall/deskmate-formats/issues/54)
   and real supervisor canary [#58](https://github.com/smartyhall/deskmate-formats/issues/58)
   remain separate tracks.

Earlier [readiness research](docs/research/next-codex-campaign-readiness.md)
is a dated pre-campaign audit; [S0 live-canary documentation](docs/research/codex-supervisor-s0-live-canary.md)
is a runbook, not evidence of a paid live test.

## Research and publication safeguards

Follow [AGENTS.md](AGENTS.md) and [LICENSING.md](LICENSING.md). Original
commercial media, ROMs, installed trees, raw memory/screenshots, real user data
and credentials remain outside public Git; controlled synthetic records may
be retained with byte-exact provenance and licensing. Never replay an uncertain
guest-changing operation or mutating Codex request. Identify the owned process,
instance, operation, source/fixture hash and evidence scope; record unknowns
explicitly. The browser is read-only and cannot authorize native operations.

**Maintenance:** Update this dated status only after verifying new source and
experimental receipts. Preserve historical reports as written; amend a current
index or add a dated successor note instead of changing what an earlier
experiment claimed to know.
