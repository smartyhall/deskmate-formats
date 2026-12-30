# Supplementary agent usage receipts

The [Codex ledger](../codex-usage/README.md), existing receipt schema, collector and historical files
remain unchanged. For authorized non-Codex campaigns use the same collection
cadence (startup, meaningful checkpoints, completion or earliest safe stop)
and privacy/attribution principles. Put reviewed supplemental JSON receipts
in `docs/evidence/agent-usage/` with unique provider/campaign/checkpoint
filenames and accurate REUSE sidecars; do not feed them to the Codex collector
or pretend they conform to its schema. The directory may be created with the
first eligible receipt. Keep provider-specific collection documentation with
its implementation once one exists.

The initial supplemental receipt contract (schema version 1) includes:

- Provider/agent label, opaque campaign ID, checkpoint label, UTC observation
  timestamp, public Git revision if known, and execution mode.
- Model and reasoning setting as observed, or null; distinguish a UI-selected
  model from an independently verified runtime identity.
- Source kind (manual UI observation, documented read-only API, local
  allowlisted collector, or unavailable), source/version if known, coverage,
  attribution limitations and checkpoint status.
- Usage measurements only where actually observed: metric name, value, unit,
  scope (campaign or account), cumulative/incremental/remaining semantics,
  observation time, and reset boundary if known. A missing measurement is
  null or an empty measurement list with an explicit explanation; never zero
  unless observed. Provider allowance hours, tokens, credits and wall-clock
  duration are distinct units. Do not sum across unlike units or infer
  per-campaign consumption from a shared account meter.
- No raw transcripts, private paths, credentials, exact account identifiers,
  unrelated activities or unrestricted provider logs. Retain private source
  evidence separately; review all public receipt fields.

## Receipts

- [Web editorial cleanup completion](freebuff-web-editorial-001-20261229-completion.json)
  — completion receipt for WEB-EDITORIAL-001. The shared figure renderer and
  expanded viewer stop showing internal manifest rights notes and the generic
  fallback beneath ordinary documentary screenshots and illustrations, while
  historical advertising excerpts keep attribution, source link, provenance
  and the required concise third-party notice. The general third-party rights
  declaration is centralized in LICENSING.md and the site footer; routine
  authorization and vendor-rights boilerplate was removed from mapped public
  pages; visual-asset, contributor and website guidance now distinguish public
  editorial content from internal provenance records. Checks: 65 website
  tests, 23 qualification unit tests, Eleventy build, generated-site check
  (132 HTML pages, 10,450 references, 0 issues), 124 staged pages validated,
  repository audit (266 documentary images), REUSE lint and clean diff check.
  Browser qualification was handed to Alpenpod and hosted CI; no emulator ran.
- [Laboratory storage consolidation and reclamation completion](freebuff-laboratory-storage-consolidation-and-reclamation-20261216-completion.json)
  — completion receipt for actual lab storage housekeeping on the Windows lab
  volume. Initial free space was 86,000,676,864 bytes (80.09 GiB) and final
  free space was 141,175,828,480 bytes (131.48 GiB), a measured increase of
  55,175,151,616 bytes (51.39 GiB). One restore-test round-trip extraction disk
  was removed after archive verification; three restore-test working disks
  duplicating checkpoints were removed after bounded sampled comparisons (seven
  dispersed 2 MiB segments per 4 GiB image plus source receipts, not full-disk
  hashes); three unique Win98 continuation disks were compressed to verified 7z
  archives (full extracted-member SHA-256 matched each original before expanded
  removal); 305 disposable 54,525,952-byte machine working images were removed;
  101 merged clean worktrees were removed after moving 18 unusual ignored
  `local-results` directories (1.22 GiB) into private storage and checking
  their file counts and total bytes (not full content hashes); and 2,947
  private-evidence build/cache directories (1.87 GiB) were removed. Gross
  removed logical bytes were 55,928,381,130; after retained archive bytes and
  relocated `local-results`, the net logical total was 53,999,184,338 bytes
  (50.29 GiB), with the 1,175,967,278-byte difference from measured free space
  not isolated. Original media, sealed baselines, authoritative checkpoints,
  unmerged/ambiguous resources and the primary checkout were retained. Added
  reusable classified inventory/apply tooling, synthetic tests (14 new; 24
  focused tests passed), lifecycle guidance and campaign-closeout updates; Ruff
  and REUSE lint passed. Zero emulator launches and zero reservations occurred;
  model, token, credit and allowance figures remain unknown and absent rather
  than inferred.
- [Documentary aspect ratio viewer completion](freebuff-documentary-aspect-viewer-001-20261216-completion.json)
  — completion receipt for the reference website documentary screenshot display
  correction. The manifest audit classified all 211 entries: 21 non-square-pixel
  full-screen captures (640 × 200, 640 × 225 and 720 × 400) carry explicit 4:3
  display metadata with consistent pixel aspect ratios; eight crops, three
  historical advertising excerpts and one synthetic illustration record
  intrinsic proportions; 178 square-pixel 640 × 480 captures keep natural
  proportions. The accessible image viewer was verified for 18 figures in
  embedded and expanded states across Chromium, Firefox and WebKit at desktop
  and mobile viewports, with explicit original open and download links and
  unchanged source hashes. Website tests (60), qualification unit tests (23),
  repository audit, generated-site links, REUSE lint and 27 focused qualification
  renderings with axe all passed. No emulator or native application session ran;
  model, token, credit and allowance figures remain unknown and absent rather
  than inferred.
- [Documentary aspect ratio viewer integration and review corrections](freebuff-documentary-aspect-viewer-001-20261216-integration.json)
  — integration and correction receipt after merging `origin/main` including
  the Application Library 003 and FR-01E campaigns. All 233 manifest entries
  are audited: 21 non-square-pixel full-screen captures keep explicit 4:3
  display metadata, 12 crops/excerpts/illustrations keep intrinsic metadata and
  200 square-pixel 640 × 480 captures, including all 22 newly integrated
  figures, keep natural proportions without changing any original PNG bytes or
  hashes. The expanded viewer now preserves manifest rights notes for
  documentary and homepage figures and historical attribution, provenance,
  source links and rights notes; the README qualification directory starts
  from `website/`; the hover-contrast fix remains covered. Checks: 61 website
  tests, 23 qualification tests, build, repository audit (233 images),
  115-page generated-site check with 0 issues across 7,970 references, REUSE
  lint, 240 cross-engine figure observations across 20 figures and 45 focused
  axe renderings. No emulator or native session ran; hosted CI is handed off
  for independent review.
- [FR-01F selected comparisons startup](freebuff-format-fr01f-filer-selected-records-20261217-startup.json),
  [reconciliation checkpoint](freebuff-format-fr01f-filer-selected-records-20261217-checkpoint.json),
  [completion](freebuff-format-fr01f-filer-selected-records-20261217-completion.json)
  [independent-review correction](freebuff-format-fr01f-filer-selected-records-20261218-correction.json)
  and [CI import-isolation correction](freebuff-format-fr01f-filer-selected-records-20261218-ci-correction.json)
  — receipts for the [Filer 3.05 selected-record membership and typed comparison campaign](../../research/filer-selected-comparisons-20261217.md).
  The CI correction restricted the FR-01F runner and preflight checkout bootstrap to
  direct script execution, restored the full import path in the portable harness
  test loader on every exit, and added three import-isolation regression tests
  without changing the provenance preflight; the complete portable inventory ran
  2,970 tests, with only two host-plugin-dependent perf-harness failures that pass
  when the host user-site hook is disabled.
  The campaign recorded 37 native trials across 38 launches: 35 original trials
  and 2 focused 2026-12-18 backward-navigation follow-up trials. The follow-up
  merged current main (PR #331 laboratory lifecycle guidance), reused the
  registered baseline, and directly observed Ctrl+First followed by
  Ctrl+Previous and full reverse traversal from Ctrl+Last with three additional
  Previous presses beyond the first selected record on the unsorted and
  natively sorted 16-record fixtures: lower-bound saturation stayed on T11 and
  T09 respectively without wrapping. The campaign enumerated selected-record
  membership with keyboard-only Ctrl+First/Next/Previous/Last and separated
  membership, count, traversal order and display order for text, K-column
  numeric-looking, kind-N numeric and Date comparisons; six probes qualified
  field-dependent Value controls, the second From...to... value, predicate
  commit, Tab traversal, None+Enter, required-value validation and masked letter
  rejection. It published five native fixtures (including native IDs 16-255 and
  12- and 14-byte shared-prefix routes), 13 documentary captures (246 images
  total), and bounded stale-directory-tail acceptance in the Filer reader while
  the default reader stays strict; no sorted writer expansion is claimed.
  General selection/navigation and Value-control conventions are promoted to the
  shared interaction register, with Filer-specific masks, operators and dialog
  findings kept distinct. Measurements are 37 measured native trials totaling
  6,268,220 ms (the original 5,929,578 ms plus 338,642 ms for the two 2026-12-18
  trials), 38 recorded launches including one failed orphaned launch with unknown
  guest time (not zero; excluded from the total), 5 native fixtures, 13 captures,
  164 focused portable tests, 61 website tests, a 116-page generated site with
  8,091 references and zero issues, repository audit, REUSE lint and readiness
  validation. Reusable baseline fr01f-mouse-ready-20261217 is registered with
  provenance and reconstruction; 58 disposable machine directories were reclaimed
  after the original campaign and 3 follow-up working copies (166,546,568 bytes)
  were reclaimed with the laboratory housekeeping tool after the correction while
  the baseline was retained. Port-allocation contention and orphaned-emulator
  recovery are preserved for a later tooling improvement. Token, credit and
  allowance figures remain unknown and absent rather than inferred.
- [FR-01E index reconstruction startup](freebuff-format-fr01e-filer-index-reconstruction-20261215-startup.json)
  and [completion](freebuff-format-fr01e-filer-index-reconstruction-20261215-completion.json)
  — receipts for the [native index reconstruction, lifecycle and Find campaign](../../research/filer-index-reconstruction-20261215.md).
  Explicit Sort on ascending 42 records saved DATA and index pages equal to the
  FR-01D incremental save (`20/22`, route `R034`; directory differed), while
  descending input reproduced the DIALOG-INPUT-001 `21/21` fixture byte-exact;
  101 and 102 records bracket the explicit-Sort second page, repeated Sort is
  byte-idempotent, and clearing Sort Order leaves a native stale tail refused by
  the strict reader. Lifecycle add/edit/non-key edit/deletes and re-sort,
  single-predicate Find count message boxes were measured and are consistent
  with case-insensitive equality, inclusive range, collation-wide `>=`,
  duplicates, CARMAINT date, and numeric observations; selected-row membership,
  endpoint inclusion and comparison routines were inferred from counts and
  candidate values, not enumerated. Find-plus-add/delete effects are also
  measured. The shared Filer reader accepts chained index pages, the
  structurally supported one-byte ID range 16-255 (highest independently
  observed native identifier 180) and retired rows; no sorted writer expansion
  is claimed. FR-01E measurements are 35 successful measured native trials plus
  2 failed launched attempts with unknown guest time, not zero (37 recorded
  launches), 5,566,660 ms recorded guest time, 15 published native fixtures, six
  published captures, 101 focused laboratory tests at initial completion, and
  zero FR-01E reservations held. The sanitized evidence distinguishes cited
  DIALOG-INPUT-001 and FR-01D launch records (42 combined; 79 with FR-01E) from
  comprehensive campaign totals. Token, credit and allowance figures remain
  unknown and absent rather than inferred.
- [FR-01E review corrections](freebuff-format-fr01e-filer-index-reconstruction-20261216-review-corrections.json)
  — checkpoint receipt for the correction round on
  [the same report](../../research/filer-index-reconstruction-20261215.md).
  `origin/main` including CI-OPT-006 is integrated; Find count observations are
  separated from inferred membership and comparison semantics, PRE keys are
  described as five bytes, cited launch accounting is reconciled, the capture
  inventory and alt text match the six registered assets, the report is mapped
  to the reference site with manifest-injected figures, licence expressions and
  timestamp privacy findings are corrected, retired rows use the configured ID
  limit, the subdivision-tail regression reaches its target guard, and the
  reader distinguishes the structural one-byte ID range 16-255 from the highest
  observed native identifier 180. Checks: 131 portable tests, 56 website tests,
  97 valid reference pages, 105-page site build with 6,627 internal references and zero
  issues, 15 manifest specimens, repository audit, and REUSE lint. Zero emulator
  or native sessions this round.
- [FR-01E integration with main including PR #328](freebuff-format-fr01e-filer-index-reconstruction-20261216-integration.json)
  — checkpoint receipt for merging current main into the same branch. It keeps
  all 227 main reference-image entries and the six FR-01E figures (233 total),
  both campaigns' reference-site pages and navigation, and both evidence and
  attribution record groups. Checks: 131 portable tests, 15 native manifest
  specimens, 107 valid reference pages, 56 website tests, 115-page site build
  with 7,855 internal references and zero issues, repository audit with 233
  documentary images, and REUSE lint. No emulator session was launched and
  hosted CI is handed to the integration reviewer.

- [Application library 003 startup](freebuff-application-library-003-20261215-startup.json)
  and [completion](freebuff-application-library-003-20261215-completion.json)
  — receipts for the [application library 003 campaign](../../evidence/application-library-003/README.md).
  Measurements are six package sessions (five new installations plus the Print
  Magic 1.1 follow-on), five new candidate baselines and one reused unchanged
  baseline, 103 retained captures and 16 published documentary figures across
  six profiles and six guides, a registry growing from 8 to 13 application
  entries, and a website manifest growing from 202 to 218 entries. No synthetic
  document was created or reopened cold; emulated guest milliseconds and token,
  credit and allowance figures remain unknown rather than inferred.
- [Application library 004 startup](freebuff-application-library-004-20261217-startup.json),
  [completion](freebuff-application-library-004-20261217-completion.json),
  [review corrections](freebuff-application-library-004-20261218-review-corrections.json)
  and [controller CI correction](freebuff-application-library-004-20261218-controller-ci-correction.json)
  — receipts for the [application library 004 campaign](../../evidence/application-library-004/README.md).
  Measurements are eight qualified package sessions (four completed vendor
  installers including filePro's manual runtime supplement, and four manual
  copies), eight new candidate baselines, 173 retained captures and 20 published
  documentary figures across eight profiles and eight guides, a registry growing
  from 13 to 21 application entries, a website manifest growing from 233 to 253
  entries, and staged pages growing from 107 to 123. The Outliner session saved
  one synthetic outline and the Macro Companion session one synthetic macro
  record; the review-correction pass extracted both byte-for-byte into published
  fixtures, verified a native Outliner cold reopen from a disposable clone,
  merged main's laboratory lifecycle guidance, and removed the disposable clone
  after preserving its evidence. Two Mavis Beacon installed-copy attempts were
  blocked by error code 5037 and produced no baseline. The controller CI correction
  reviewed the synchronized packaged audit mirror and updated the FR-01B controller
  gate's single reviewed post-installation digest to `1c51567c…`; the complete
  2,959-test portable inventory ran locally with 40 skips and the four recorded
  host-specific failures. Emulated guest milliseconds
  and token, credit and allowance figures remain unknown rather than inferred.
- [Application library 003 integration checkpoint](freebuff-application-library-003-20261216-integration.json)
  — receipt for the integration with main including PRs #307 and #314. It keeps
  main's nine concurrent dialog-input-001 figures and the campaign's sixteen
  figures (227 total), reconciles the integrated coverage counts, corrects
  bundled-example provenance for BOSSA.MSS and the Instant Pages invoice
  template, and records repository, website, REUSE and focused browser
  qualification results. No new emulator session; hosted CI not polled; nothing
  merged.
- [Expanded selective CI qualification startup](freebuff-ci-opt-006-20261215-startup.json)
  and [completion](freebuff-ci-opt-006-20261215-completion.json) — receipts for the
  [CI-OPT-006 campaign](../../research/ci-opt-006-expanded-selective-qualification-20261215.md).
  Ten new hosted records cover `documentation-article`, bounded inert
  `documentation-metadata` and eight format groups; existing `documentation-prose`
  and Draw records were revalidated on the initial 178-module inventory. Wave 1
  full-suite bootstrap runs (2,871 tests per context) and wave 2 reduced runs
  (19–54 selected modules, 506–1,094 tests per context) led to earned records and
  wave 3 delivered-record revalidation; a missing Pillow dependency in reduced
  scopes was fixed and verified, and the 16 earlier qualification/revalidation
  draft PRs (#297–#306, #309–#310, #311–#313 and #315) were closed by the
  integration reviewer and not reopened. Runner minutes fell 74.6% and portable test executions 75.0% across the ten
  new categories in the measured waves. Main including PR #308 was then integrated,
  growing the inventory to 179 modules; only the three documentation closures
  changed (adding `test_archival_research_009`) and those three were revalidated
  hosted (PRs #311–#313: 23/156 article, 23/156 metadata, 24/155 prose; 691, 691
  and 698 tests per context; all four contexts green). The metadata consumer scan
  was hardened for concatenated paths, dynamic templates, wildcard patterns
  without an explicit JSON extension, repository-root directory enumeration,
  directory scans, computed filenames and executable/ambiguous fallbacks. A
  disposable metadata-only revalidation PR #315 on frozen base at `c5649c2` (run
  49637344484) was green in all four contexts with 23 selected and 156 omitted
  modules, 692 tests per context and the full-inventory step skipped. Local
  installed-wheel origin check qualified 179 modules in both orders; 121 focused
  CI tests and 19 replay cases passed. Main including PR #307 was then merged
  into the campaign branch at `ad1dfb1` (PR #307 merge `e70f6e7`); conflicts in
  `PROJECT_STATUS.md` and this README kept both CI-OPT-006 and DIALOG-INPUT-001.
  The integrated portable inventory is 180 modules: `tests.portable.test_dos_copy`
  was added and no module was removed. Every qualified closure gained only that
  module (always selected because its computed `spec_from_file_location` load is
  unresolved), so all twelve categories were revalidated hosted on frozen base
  `freebuff/ci-opt-006-qual-base-main307` in draft PRs #316–#327 (20–55 selected
  modules, 537–1,127 tests per context; all four contexts green, manifests valid,
  full-inventory step skipped; 119.2 runner minutes, 72.0 elapsed minutes). The
  new Filer fixture and `tools/experimental/dos_copy.py` remain non-site;
  `test_filer_sorted_profile.py` remains non-site; interaction Markdown remains
  documentation-prose; `docs/interaction/register.json` remains inert
  documentation-metadata; `docs/research/format-readiness-matrix.json` stays
  non-site. Local 180-module tree checks passed: 156 focused tests, 19 of 19
  replay cases, Ruff, repository audit and REUSE lint; the installed-wheel origin
  check remains the historical 179-module result. Historical 178/179-module
  measurements remain distinct. 48 successful hosted evidence runs are recorded.
  Zero emulator or native sessions; no paid review.

- [DIALOG-INPUT-001 completion](freebuff-dialog-input-001-20261215-completion.json)
  — receipt for the [native dialog input campaign](../../research/dialog-input-001-20261215.md).
  Keyboard-only Filer Find equality and range and a completed Sort are verified;
  the earlier blocked claims were disabled controls, missing field/operator
  prerequisites, and menu or focus navigation errors. Measurements are nine
  cited native sessions (six successful verification/observation sessions and
  three retained failed attempts) totaling 531,984 ms of recorded guest time,
  eight published captures, and 58 focused laboratory tests. The launcher ticket
  argument bug is fixed in source with a regression test; the installed
  controller was not redeployed. One reservation remains uncertain and is
  retained without attestation or recovery. Token, credit and allowance figures
  remain unknown and absent rather than inferred.
- [DIALOG-INPUT-001 copy procedure correction](freebuff-dialog-input-001-20261215-copy-procedure.json)
  — follow-up receipt for the [same campaign](../../research/dialog-input-001-20261215.md#dos-copy-procedure).
  MS-DOS 5.00 `COPY` overwrites without prompting, so the old unconditional
  `Y` after `COPY` became an extra DOS command. A shared delete-then-copy
  helper now uses only built-in DOS commands, requires an exact success marker,
  rejects failure and bad-command lines, and compares the extracted bytes.
  Measurements are two cited native sessions (one successful clean check and
  one retained calibration failure) totaling 127,762 ms of recorded guest
  time, 13 focused copy tests, and one additional published capture; all
  floppy-copy experiment harnesses use the shared helper. The older FR-01D
  receipts, screenshots and reports are unchanged. The procedure was tested on
  MS-DOS 5.00 only. Token, credit and allowance figures remain unknown and
  absent rather than inferred.
- [DIALOG-INPUT-001 PR #307 integration and review corrections](freebuff-dialog-input-001-20261215-review-corrections.json)
  — correction receipt for the [same campaign](../../research/dialog-input-001-20261215.md).
  Integrates main including PR #308, publishes the native keyboard Sort fixture
  (SHA-256 `47d25e6c…e543e`) with manifest provenance, license and structural
  tests, puts writable candidate floppy images inside the leased machine
  directory, replaces the copy helper with a tagged guarded `FC.EXE`/status-file
  procedure, diagnoses the uncertain reservation without reclaiming it,
  reconciles FR-01D's 35 unique release IDs, and links the native and archival
  dialog API evidence in the interaction register and recipes. Measurements are
  two cited new native sessions (one successful guarded copy and one retained
  calibration failure; the failed session's guest time is unknown, not zero),
  134,643 ms of timed guest time, 30 focused tests, and one published native
  fixture. Ruff, the repository audit, reference-page check and REUSE lint
  passed. FR-01D recorded guest time remains 2,993,783 ms. Token, credit and
  allowance figures remain unknown and absent rather than inferred.
- [Archival research 009 startup](freebuff-archival-research-009-20261215-startup.json)
  and [completion](freebuff-archival-research-009-20261215-completion.json)
  — receipts for the [targeted documentary campaign](../../research/archival-research-009-20261215.md).
  Measurements are 66 corpus documents and 6,712 pages (60 documents reused by
  content identity and six added), 6,557 pages with text and 155 without, 94
  empty pages reviewed with none a failed extraction, twelve findings F61–F72
  and eleven prior-finding updates, ten crosswalk entries X30–X39, nine backlog
  items, 60 topic queries, a verified locator-only evidence index, a dialog and
  event reference, and 22 new campaign tests. The campaign ran zero emulator and
  zero native application sessions. Token, credit and allowance figures remain
  unknown and absent rather than inferred.
- [Archival research 008 startup](freebuff-archival-research-008-20261215-startup.json)
  and [completion](freebuff-archival-research-008-20261215-completion.json)
  — receipts for the [documentation corpus expansion campaign](../../research/archival-research-008-20261215.md).
  Measurements are 60 corpus documents and 6,141 pages (11 documents reused by
  content identity and 49 added), 6,026 pages with text and 115 without, 22
  unresolved 006 pages reattempted with one heading recovered, eighteen findings
  F43–F60 and twelve prior-finding verification updates, thirteen crosswalk
  entries X17–X29, thirteen backlog items, 45 topic queries, a verified
  locator-only evidence index, 24 new campaign tests and 154 predecessor portable
  tests passing. The campaign ran zero emulator and zero native application
  sessions; OCR was limited to document extraction and the bounded recovery
  attempt. Token, credit and allowance figures remain unknown and absent rather than inferred.
- [Archival research 008 review corrections](freebuff-archival-research-008-20261215-review-corrections.json)
  — receipt for the [review-correction round](../../research/archival-research-008-20261215.md#8-review-corrections--2026-12-15).
  `origin/main` including CI-OPT-005 is integrated with both campaigns' status
  and usage entries preserved; the Otsu binarization threshold is inclusive and
  covered by two-tone controls; the bounded 22-page recovery rerun kept 1
  recovered, 9 blank-scan and 12 no-usable-text, with four binary attempt
  strings changed and no usable change; the evidence index was rebuilt for tool
  1.2.1 and verified; and the intermittent Windows S2 test (issue #221) uses a
  five-second happy-path observation budget, keeps 0.3 s fault cases, records
  the outcome in the failing assertion and adds a slow durable-event-write
  regression. Focused portable tests: 180 (24 new + 156 predecessor) plus 14
  supervisor module tests. Zero emulator or native sessions; no paid review.
- [Draw CI selection requalification](freebuff-ci-opt-005-20261214-requalification.json)
  — receipt for the [CI-OPT-005 campaign](../../research/ci-opt-005-draw-requalification-20261214.md).
  A disposable stacked draft pull request carries one comment-only Draw change
  against the campaign branch, and its ordinary pull-request workflow classifies
  a `format-isolated` `draw` diff and runs the validated 27 of 174 module closure
  in all four required contexts: 629 tests each, 31 deployment-script tests, and
  REUSE, build, wheel install, import/CLI, Ruff and the repository audit green.
  `tools/check_test_origins.py` reports an `installed` origin for the 174-module
  inventory and for the reported `test_input_delivery` then `test_preservation`
  order against a wheel built from the campaign head. The activation record cites
  pull request #292 and run 49225094455; the withdrawn 2026-12-13 record is kept
  with a restored marker. Limitation recorded: the exact empty in-process CLI
  capture named by the withdrawal was not reproduced on this host. No laboratory
  work, no emulator, no workflow dispatch and no paid review.
- [FR-01C index boundaries startup](freebuff-format-fr01c-filer-index-boundaries-20261214-startup.json)
  and [completion](freebuff-format-fr01c-filer-index-boundaries-20261214-completion.json)
  — receipts for the [measured Filer index boundaries](../../research/filer-index-boundaries-20261214.md).
  The campaign refuted the inferred 20-tuple/81-record rule with twenty-one native
  trial launches on a mouse-ready base: a group fills to 41 tuples and the second
  index page appears at the 165th record. Measurements are sixteen growth
  controls, four writer candidates and one Records-menu contract probe, two
  preflight sessions, twenty-five launches and twenty-five released reservations
  with none held: 23 measured sessions with 2,385,740 ms plus two unsuccessful
  reopening attempts with 120,746 ms, totaling 2,506,486 ms of emulated guest time, fifteen byte-identical
  reproductions of sixteen native control saves, four natively accepted writer
  candidates (two of them navigated across the boundaries, saved, reopened and
  counted unchanged), six fixtures, two captures, 33 writer tests, 16 writer-bound
  tests and 16 boundary tests. The five December 2026 acceptance and probe sessions
  ran with a visible emulator window; the earlier trials ran headless and say so. The startup timestamp is null
  because no clock reading was taken then. Recorded limits: one host, one harness
  and one installation; no independent reproduction by another party; native
  wide-row growth not measured because the guest form truncated its values;
  navigation limited to the Records menu's First, Next, Previous and Last. Token,
  credit and allowance figures remain unknown and absent rather than inferred.
- [FR-01C review corrections](freebuff-format-fr01c-filer-index-boundaries-20261214-review-corrections.json)
  — receipt for the correction round on [the measured index boundaries](../../research/filer-index-boundaries-20261214.md)
  after independent review of PR #291. `origin/main` is integrated (CI-OPT-004), the
  Codex findings are corrected (visible window default with explicit `--headless`,
  the selected automation port in both replay implementations, and the reference's
  separate 40-byte routing header), experiment helpers no longer put the checkout on
  `sys.path` at import, the writer validates group occupancy, page and offset
  references, extent markers, descriptor uniqueness and token widths before writing
  and verifies independently derived page, chain and extent bytes, and executable
  sidecars are GPL-3.0-or-later. Measurements are five visible-window native sessions
  (one Records-menu contract probe and four acceptance attempts, of which two were
  corrected reruns), five launches and five released reservations with none held,
  304,060 ms of emulated guest time, and four natively accepted candidates, the 42-
  and 165-record ones now navigated across their boundaries, saved, reopened and
  counted unchanged. Recorded limits: the reviewed `a47bb6c` installation stays the
  executed controller, its one post-installation reviewed module is accepted only at
  its exact digest, navigation used the Records menu only, and the first pair of
  acceptance receipts is retained privately. Token, credit and allowance figures
  remain unknown and absent rather than inferred.
- [FR-01D sorted routed-index allocation startup](freebuff-format-fr01d-filer-index-allocation-20261214-startup.json),
  [completion](freebuff-format-fr01d-filer-index-allocation-20261214-completion.json)
  and [review corrections](freebuff-format-fr01d-filer-index-allocation-20261215-review-corrections.json)
  — receipts for the [measured sorted index allocation](../../research/filer-index-allocation-20261214.md).
  The campaign refuted the claim that a declared DATA sort ordinal alone causes
  20-tuple grouping: saved layouts at 2–41 tuples remain one group, 42 saves as
  20/22, 62 as 20/20/22, 82 as 20/20/20/22 and 102 adds a second index page. The
  saved split states are distinguished from the inferred allocation account, and
  the prefix control is recorded as containing F7Q9 plus PRE00–PRE18 in group 0.
  Measurements are 33 recorded launches and 33 released reservations with none
  held: 30 measured sessions at 2,962,024 ms plus the 31,759 ms readiness session,
  totaling 2,993,783 ms of recorded guest time; two harness failures have guest
  time unknown, not zero. FR-01C and FR-01D together recorded 25 + 33 = 58 launches
  and 2,506,486 + 2,993,783 = 5,500,269 ms of recorded guest time. Four native
  saves, two captures, six sorted-profile tests and the writer DBCOLS guard are
  published. The review correction integrated `origin/main` (CI-OPT-005) and added
  the missing evidence, report and test sidecars. Recorded limits: one host, one
  schema and one declared ordinal; Sort and conditional Find remain blocked at
  input; the 102-record Count message box rendered empty. Token, credit and
  allowance figures remain unknown and absent rather than inferred.
- [Portable test origin isolation](freebuff-ci-opt-004-20261213-completion.json)
  — receipt for the [CI-OPT-004 campaign](../../research/ci-opt-004-test-isolation-20261213.md).
  Two demonstrated portable-test infrastructure deficiencies are corrected: ten test
  modules, seven tool modules and one packaged module put `<checkout>/src` on
  `sys.path` at import, and `test_input_delivery` did it indirectly through
  `tools/86box_client.py`, which made the origin of `deskmate_formats` depend on
  import order. A new `tools/check_test_origins.py` imports the inventory by
  discovery identity and reports the origin: the 173-module inventory is qualified
  in inventory and reversed order against an installed wheel built from the branch
  in an isolated virtual environment, and it was not qualified before the fixes. The
  25-module Draw closure passed 561 tests in four orders, Draw and every other
  format group still keep the full CI inventory, and `HOSTED_QUALIFIED` is
  unchanged. Limitation recorded: the empty in-process CLI capture named by the
  withdrawn Draw record did not reproduce on this host. No hosted run, no laboratory
  controller change, no emulator and no native experiment.
- [FR-01B native requalification](freebuff-format-fr01b-filer-writer-expansion-native-requalification.json)
  — receipt for the authorized native run of the
  [Filer writer campaign](../../research/fr01b-requalification-20261213.md#13-native-requalification-results-2026-12-13).
  The campaign registered its real mixed-case branch at `9e5ae60`, built a
  campaign-owned mouse-ready base from the sealed one-record parent, and passed the
  mandatory preflight — resident `C:\DOS\MOUSE.COM` driver, `INT 33h`, advancing
  `MDIAG.COM` record and per-axis pointer calibration — under a version-3 measured
  receipt bound to the verified `a47bb6c` installation and its 14-module execution
  closure. The preflight needed two attempts: three sessions launched, and the first
  attempt's cold-boot session was refused before spawn. Five trials then ran under
  registry reservations: native Records → Count
  reported 1 of 1, 2 of 2, 3 of 3, 2 of 2 and 2 of 2, every saved file was
  byte-identical to its candidate and to the specimen published from the earlier
  session, and A0 left the disk unchanged as a control with no writer candidate.
  Measurements are 8 launches and 9 released reservations with none held (nine
  created: five trial launches, three preflight launches and one refused preflight
  attempt), 234,438 ms of emulated
  guest time, 0
  published digests changed, 60 focused tests, 102 Filer portable tests and 87
  laboratory and provenance tests. Recorded limits: one host, one harness and one
  installation; the second native round is not an independent reproduction by
  another party, and the Filer steps used a keyboard action list. Token, credit and
  allowance figures remain unknown and absent rather than inferred.
- [FR-01B execution-closure correction](freebuff-format-fr01b-filer-writer-expansion-execution-closure.json)
  — receipt for the correction of the
  [Filer writer campaign's](../../research/filer-writer-expansion-20261207.md#requalification-preparation--2026-12-13)
  controller gate. Independent review found that a six-module execution allowlist
  did not establish the identity of every controller dependency actually executed:
  the runner imports `automation.pointer` directly, and the route's transitive
  imports were unchecked. The gate now measures the executed code instead: an
  isolated subprocess imports the entry modules and reports the whole 14-module
  closure with per-module hashes, the campaign package tree is compared file by
  file with the approved installation with only `filer_writer.py` permitted to
  differ, and every module the process imported must be the installation's bytes.
  The readiness receipt is version 3 and binds that route, and consuming it
  recomputes the route. Measurements are the 60 focused tests, 102 Filer portable
  tests, 87 laboratory and provenance tests, 304 package files compared with one
  permitted difference, and zero installations, emulator launches or
  reservations. Recorded limits: the closure depends on CPython 3.13 on Windows,
  and no native run exercised it. Token, credit and allowance figures remain
  unknown and absent rather than inferred.
- [Laboratory maintenance 002 deployment](freebuff-lab-maintenance-002-20261213-deployment.json)
  — receipt for the [reviewed controller deployment](../../research/lab-maintenance-002.md).
  The shared installation was replaced from approved merge commit `a47bb6c`, the
  merge of PR #284 that also incorporates Telecommunications 008. Before the change
  the controller was still `552e9dc` (146 modules, digest `8102324a…`); after it the
  installation is `a47bb6c` (148 modules, digest `d47e55d4…`) and the preflight
  returns `verdict: verified` with `origins.kind: installed`, one matching entry
  point, the built wheel hash and no shadow installation. Measurements are the 148
  modules compared with `git show` before installation, a 469-file rollback manifest,
  87 laboratory tests plus 5 launcher-tool and 42 telecommunications tests passing
  against the installed package, and two mixed-case branch tests through a synthetic
  registry. Recorded limit: two test modules put the checkout on `sys.path` at
  import, so a discovery run is not proof of the installed controller. No emulator
  was launched, no reservation was taken or released, no attestation was used and
  nothing was merged. Token, credit and allowance figures remain unknown and absent
  rather than inferred.
- [Laboratory maintenance 001 completion](freebuff-lab-maintenance-001-20261208-completion.json)
  — receipt for the
  [installed controller reconciliation](../../research/lab-maintenance-001.md). The
  shared installation was replaced from reviewed `main` commit `552e9dc`: three of six
  launch modules were stale before (two at the revision before PR #276, one at a third
  revision) and none is stale after, with installation digests `fef76a16…` and
  `a38bacf5…`. Measurements are the same 15 portable laboratory tests passing against
  the installed package, 13 new provenance tests, two new branch-identity regressions
  and one verified rollback artifact. No emulator was launched, no reservation was
  taken or released, no sealed baseline was modified and no other campaign was
  displaced. Token, credit and allowance figures remain unknown and absent rather than
  inferred; the preflight command this campaign added is absent from the controller
  installed today and becomes available on the next controlled reinstall.
- [Laboratory maintenance 001 review correction](freebuff-lab-maintenance-001-20261210-review.json)
  — receipt for the review-correction checkpoint on
  [installed controller reconciliation](../../research/lab-maintenance-001.md#12-final-review-revision--a-checkout-is-not-verification).
  The branch is reconciled with `origin/main` `c2be275`, which preserves the reviewed
  artifact-action migration from PR #283. A hosted test that asserted the absence of
  the temporary installation root now asserts the absence of the private registry
  locator, and a `direct_url.json` regression keeps a private wheel location out of
  the report. A checkout comparison now receives the non-qualifying `checkout`
  verdict, and a regression shows a matching checkout beside a stale synthetic
  installation cannot qualify it. Measurements are the 45 passing focused tests (23
  provenance), ruff, `reuse lint` over 2,627 files and the repository audit; zero
  installations, emulator launches or reservations. Token, credit and allowance
  figures remain unknown and absent rather than inferred.
- [Laboratory maintenance 001 build-tree correction](freebuff-lab-maintenance-001-20261212-review.json)
  — receipt for the second review-correction checkpoint on
  [installed controller reconciliation](../../research/lab-maintenance-001.md#13-second-review-revision--build-tree-metadata-is-not-an-installation).
  The four hosted failures were reproduced with the repository's own build-and-install
  procedure: the required suite imports the installed wheel, not the checkout, and a
  built checkout selected its own `src/deskmate_formats.egg-info`, which reported
  `verified` while naming only the source tree. Metadata units are now enumerated and
  classified as wheel, editable or source-tree; only a wheel unit that records the
  imported package can qualify the controller, competing claims fail closed, and the
  stale-installation comparison uses a wheel unit only. Measurements are the 49
  focused tests (27 provenance) in three import layouts, ruff, `reuse lint` and the
  repository audit; zero installations, emulator launches or reservations. Python
  3.14 was not available locally and was not run. Token, credit and allowance figures
  remain unknown and absent rather than inferred.
- [Concurrent emulator laboratory 004 second review corrections](freebuff-concurrent-lab-004-20261204-review-corrections.json)
  — receipt for the second independent-review round on the
  [report 004](../../research/concurrent-emulator-laboratory-004.md#12-second-review-correction-2026-12-04)
  campaign. Four findings dispositioned: the transition guidance no longer reads as an
  agent's authority to attest an uncertain instance (retain the reservation, record the
  observations, escalate; an attestation is an operator-authorized exception), the
  Phase A free-physical figure is preserved unchanged with its unit recorded as
  unresolved rather than converted, host-specific private locators are replaced by role
  placeholders, and the 113-test campaign checkpoint is distinguished from the 115-test
  corrected one. Measurements are this round's four documents, two receipts, two
  retained synthetic controls and the 115 passing portable tests; no emulator was
  launched, no resource released, no attestation used and no safeguard weakened. Token,
  credit and allowance figures remain unknown and absent rather than inferred.
- [Concurrent emulator laboratory 004 review corrections](freebuff-concurrent-lab-004-20261202-review-corrections.json)
  — receipt for the [independent-review correction](../../research/concurrent-emulator-laboratory-004.md#11-review-correction-2026-12-02)
  of that campaign. One substantive documentation finding: registry contention was
  described as always a receipted pre-spawn refusal, when only contention after
  ticket redemption is receipted, settles `failed` and is releasable as recorded;
  contention inside redemption is unreceipted, settles `uncertain` and keeps release
  blocked. Two synthetic controls drive both paths and a reconciliation with
  `origin/main` at `bd0198b` preserves both sides' ledger entries. Measurements are
  the two controls and the 115 portable laboratory tests; no emulator was launched,
  no attestation was used in the campaign and no safeguard was weakened. Token,
  credit and allowance figures remain unknown and absent rather than inferred.
- [Concurrent emulator laboratory 004 completion](freebuff-concurrent-lab-004-20261202-completion.json)
  — receipt for the
  [operational adoption and native requalification](../../research/concurrent-emulator-laboratory-004.md).
  Measurements are the campaign's own inventory counts, two registered campaigns,
  four cross-campaign refusals, six emulator launches and one pre-spawn refusal,
  three concurrent instances, the instances' recorded emulated milliseconds, 113
  portable tests with two new regressions, and two corrected defects. Token, credit
  and allowance figures remain unknown and absent rather than inferred; no release
  used an operator attestation and no other campaign was displaced. Bidirectional
  serial, the `Pointer` wrapper recipes and capacity re-measurement stay unqualified
  and are recorded as deferred rather than as results.

- [Archival research 006 startup](freebuff-archival-research-006-20261202-startup.json)
  and [completion](freebuff-archival-research-006-20261202-completion.json)
  — receipts for the [runtime services crosswalk campaign](../../research/archival-research-006-20261202.md).
  Measurements are eleven corpus documents and 2,798 pages (thirteen pages added),
  nineteen findings, sixteen crosswalk entries, six inspected page images, twenty-three
  topics, three recorded contradictions and eighty-five passing portable tests, with
  zero OCR pages and zero emulator sessions as the reuse claim. Token, credit and
  allowance figures remain unknown and absent rather than inferred; no native
  observation is claimed.
- [Archival research 006 review corrections](freebuff-archival-research-006-20261202-review-corrections.json)
  — receipt for the [independent-review correction](../../research/archival-research-006-20261202.md)
  of that campaign. All fifteen advisory findings were dispositioned. Twelve findings
  are reclassified provisional, the Calendar branch direction is corrected to
  `020C` on a positive signed result, and four crosswalk questions remain unresolved
  with one lead open. Corpus identity, page counts and topic hit totals are unchanged;
  no page was rendered again.
- [Concurrent emulator laboratory 002 review corrections](freebuff-concurrent-lab-002-20261202-completion.json)
  — receipt for the [corrections to qualification 001](../../research/concurrent-emulator-laboratory-002.md).
  Measurements are eight corrected review findings, ninety-one portable tests with
  thirty new regressions, three negative controls, two native launches of one
  disposable clone and zero left-over leases, processes or displaced campaigns. The
  concurrency evidence remains that of report 001 at the reviewed head and is not
  re-attributed here. Pointer input and bidirectional serial stay unqualified.
- [Concurrent emulator laboratory qualification 001 startup](freebuff-concurrent-lab-001-20261201-startup.json)
  and [completion](freebuff-concurrent-lab-001-20261201-completion.json)
  — receipts for the [concurrent emulator campaign](../../research/concurrent-emulator-laboratory-001.md).
  Measurements are the campaign's own portable test counts, the two defective
  implementations the suite catches, eleven emulator instance launches across three
  runs, five refused ownership-isolation attempts and the verified zero left-over
  processes and leases. Capacity figures are one host at one instant and are labelled
  as observations rather than a benchmark. Two native items are recorded as blocked
  rather than claimed: the bidirectional serial session and pointer input. Token,
  credit and allowance figures remain unknown and absent rather than inferred.
- [Upstream CPython venv process semantics startup](freebuff-upstream-cpython-venv-process-semantics-001-20261129-startup.json),
  [completion](freebuff-upstream-cpython-venv-process-semantics-001-20261129-completion.json)
  [review corrections](freebuff-upstream-cpython-venv-process-semantics-001-20261129-review-corrections.json)
  [final integration](freebuff-upstream-cpython-venv-process-semantics-001-20261130-final-integration.json)
  and [integration reconciliation](freebuff-upstream-cpython-venv-process-semantics-001-20261201-integration-reconciliation.json)
  — receipts for the
  [upstream contribution qualification](../../research/upstream-cpython-venv-process-semantics-001.md).
  Measurements are the campaign's own probe runs, case observations, measured interpreters,
  identity-guard checks and the verified zero left-over processes; token, credit and allowance
  figures remain unknown and absent rather than inferred. The startup receipt is explicitly
  reconstructed with a null timestamp, because no clock reading was taken at startup. The
  review-corrections receipt covers the round prompted by independent review of PR #250:
  eleven findings dispositioned, the probe re-run in six configurations, and the published
  results regenerated, with the Antigravity Research 004 and Freebuff attributions recorded.
  The final-integration receipt records the merge of `origin/main` at `128a730`, the one
  additive ledger conflict kept on both sides, the single documentation claim removed after
  re-reading the candidate text against the measured scope, and the probe's invocation and
  unsupported-platform checks. It counts one run for that invocation check and does not
  restate the six-configuration matrix. The 2026-12-01 integration reconciliation records
  the merge of `origin/main` at `855cd6d` (27 commits across the FR-03 Home Organizer
  container, FR-07 FF1 and Performance Harness Reliability 002), the one additive ledger
  conflict kept on both sides, the byte-identical comparison of the reviewed artefacts
  against `3e62a0b`, and the repository checks; it counts no experiment run and does not
  re-establish the earlier documentation review.
- [CI invariant consolidation completion](freebuff-ci-invariant-consolidation-001-20261201-completion.json)
  — receipt for CI-OPT-002b, the invariant consolidation that was investigated,
  measured as a negative result and withdrawn (PR #264, unmerged). Measurements are
  the hosted runs read read-only for the pre-change reference, one hosted run of the
  experimental branch and one bounded local cold-cache `pip` comparison; billed CI
  minutes and provider metering are absent rather than inferred, and every figure is
  labelled measured, derived or projected. No workflow was dispatched.
- [CI invariant consolidation documentation preservation](freebuff-ci-invariant-consolidation-docs-001-20261201-completion.json)
  — receipt for the documentation-only change that preserved the negative result and
  dropped the experimental implementation from the tree. No hosted run and no code
  change; only the CI contract tests that already exist on `main` were executed.
- [Format FR-03 Home Organizer container completion](freebuff-format-fr03-home-organizer-container-20261129.json)
  — receipt for the shared-container campaign. Measurements are the campaign's
  own eight native sessions, the measured corpus size and the focused suite;
  token, credit and allowance figures remain unknown and absent rather than
  inferred. No startup receipt was written separately: the campaign ran inside
  one agent turn, so this completion receipt is the only checkpoint.
- [Format FR-03 review corrections](freebuff-format-fr03-home-organizer-container-20261129-review-corrections.json)
  — receipt for the correction round: the JSON byte-token defect, the
  empty-table next-ID rule, the bounds review and the restored packaged
  repository-audit copy. Measurements are this round's focused runs and the
  wheel-content comparison; token, credit and allowance figures remain unknown
  and absent rather than inferred. No native session was run.
- [Format FR-03 integration reconciliation](freebuff-format-fr03-home-organizer-container-20261129-integration-reconciliation.json)
  — receipt for the final reconciliation: the merge of `main` `128a730`, the two
  additive conflicts resolved by keeping both campaigns' blocks, and the focused
  checks on the merged tree. Measurements are this round's own runs; token,
  credit and allowance figures remain unknown and absent rather than inferred.
  No native session was run.
- [Supervisor process-tree correction 001 startup](freebuff-supervisor-process-tree-correction-001-20261129-startup.json),
  [completion](freebuff-supervisor-process-tree-correction-001-20261129-completion.json),
  [reconciliation](freebuff-supervisor-process-tree-correction-001-20261129-reconciliation.json),
  [final integration](freebuff-supervisor-process-tree-correction-001-20261129-final-integration.json)
  and [base reconciliation](freebuff-supervisor-process-tree-correction-001-20261129-base-reconciliation.json)
  — receipts for the
  [correction record](../../research/supervisor-process-tree-correction-001-20261129.md),
  which reconciles the A1 fixture change of the portable test optimization 002
  campaign, merged to `main` as `cddb7ef`, and keeps that campaign's own records.
  The final-integration checkpoint records the merge with that main, the marker
  correction that counts an existing empty marker as a partial publication with
  its non-atomic control, the Windows-only interpreter selection, and the cleanup
  PID-reuse review. The base-reconciliation checkpoint records the merge of the tree
  #248 merged to `main` as `099f1ae`, which was clean because the two sides add
  disjoint files, and re-verifies the fixture, its non-atomic controls, the rebuilt
  wheel and the repository checks against it without changing any fixture logic.
  Runs are counted from the campaign's own command history, and the three topology
  probe cases are the campaign's own measurements; model identity, tokens and quota
  remain unknown and are recorded as null.
- [Portable test optimization 002 startup](freebuff-portable-test-optimization-002-20261129-startup.json)
  and [completion](freebuff-portable-test-optimization-002-20261129-completion.json)
  — receipts for the
  [A1 fixture topology report](../../research/portable-test-optimization-002-a1-fixture-topology-20261129.md)
  and its [A3 companion](../../research/portable-test-optimization-002-a3-head-resolution-20261129.md).
  Measurements are the campaign's own focused harness runs, the traced Git call
  counts and the repository checks; token, credit and allowance figures remain
  unknown and absent rather than inferred. The bounded negative lock-contention
  observation is recorded in the [A3 report's reliability
  section](../../research/portable-test-optimization-002-a3-head-resolution-20261129.md#6-reliability-observation--cancellation-lock-contention),
  which is where it belongs and where its scope is stated: it covers this
  campaign's local focused runs only. The hosted Ubuntu Python 3.13 job for this
  pull request's head did fail with `LockBusy` (job `141316382779`); the
  integration-closure receipt below records that failure as preserved evidence
  under separate investigation, and this campaign changed no locking or
  cancellation behaviour.
- [Portable test optimization 002 integration closure](freebuff-portable-test-optimization-002-20261129-integration-closure.json)
  — receipt for the review-correction round on the same campaign ID: base
  reconciliation with `597b59a` (preserving PR #242), atomic PID-marker
  publication with its regression, dispositions for the Codex and CodeRabbit
  findings, the hosted `LockBusy` failure preserved as evidence, and the
  independent Antigravity Research 004 cross-reference. Measurements are the
  correction round's focused runs and the repository checks; token, credit and
  allowance figures remain unknown and absent rather than inferred.
- [Portable test performance and reliability 001](freebuff-portable-test-performance-001-20261129-completion.json)
- [Portable test performance 001 review corrections](freebuff-portable-test-performance-001-20261129-review-corrections.json)
  — completion receipt for the
  [performance and reliability report](../../research/portable-test-performance-001-20261129.md).
  Measurements are the campaign's own focused-run and traced-process counts;
  token, credit and allowance figures are unknown and absent rather than inferred.
- [Portable test performance 001 final boundary](freebuff-portable-test-performance-001-20261129-final-boundary.json)
  — checkpoint receipt for the same report's final correction round (import scope
  and progress boundary). Measurements are the focused harness pair and the
  repository checks run for it; token, credit and allowance figures remain
  unknown and absent rather than inferred.
- [Portable test performance 001 import-hook boundary](freebuff-portable-test-performance-001-20261129-import-hook-boundary.json)
  — checkpoint receipt for the review finding that path-entry resolution could
  invoke `sys.path_hooks` and cached finders. Measurements are the focused
  harness pair and the repository checks run for it; token, credit and allowance
  figures remain unknown and absent rather than inferred.
- [Portable test performance 001 POSIX archive subpaths](freebuff-portable-test-performance-001-20261129-linux-compat.json)
  — checkpoint receipt for the Ubuntu failure on the ZIP subpath regression. The
  POSIX exception path is covered by an injected exception because no Linux
  interpreter was available locally; the focused pair and repository checks are
  the measurements, and token, credit and allowance figures remain unknown.
- [Format research readiness 001](freebuff-format-research-readiness-001-completion.json)
  — completion receipt for the
  [readiness report](../../research/format-readiness/README.md). No emulator was
  operated; usage measurements beyond the documented repository counts are
  unknown and recorded as an empty or zero-guest scope, not inferred.
- [Convergence checkpoint 05 canary execution](freebuff-convergence-checkpoint-05-20261127.json)
  — completion receipt for the
  [canary qualification report](../../research/convergence-checkpoint-05-canary-qualification-20261127.md).
  Usage measurements are unknown and recorded as an empty list; the commit is
  recorded in the pull request rather than guessed.
- [Source-bound Supervisor execution](freebuff-source-bound-execution-20261127.json)
  and its [completion receipt](freebuff-source-bound-execution-20261127-completion.json)
  — checkpoint receipt for the
  [source-binding report](../../research/source-bound-execution-20261127.md).
  Usage measurements are unknown and recorded as an empty list; the commit is
  recorded in the pull request rather than guessed.
- [Campaign Python environment review corrections](freebuff-campaign-python-environment-20261127-review-corrections.json)
  — checkpoint receipt for the
  [campaign report](../../research/campaign-python-environment-isolation-20261127.md).
  Usage measurements are unknown and recorded as an empty list.
- [Native emulator startup](freebuff-native-emulator-20261126-startup.json),
  [checkpoint](freebuff-native-emulator-20261126-checkpoint-native.json) and
  [completion](freebuff-native-emulator-20261126-completion.json) — the earlier
  Freebuff campaign.
- [Application discovery 002 completion](freebuff-application-discovery-002-completion.json)
  and [review correction](freebuff-application-discovery-002-correction-20261129.json)
  — receipts for the [application discovery 002 report](../../research/application-discovery-002.md).
  Native launches, clones, captures and documents written by the application are
  counted from the campaign's own receipts; model identity, quota and paid spend
  remain unknown and are recorded as null.
- [Paired DeskMate Telecom completion](freebuff-telecommunications-001-completion.json)
  — completion receipt for the
  [Telecom 001 campaign](../../research/deskmate-telecom-001.md).
  Emulated guest time is measured from the two emulators' quit receipts and
  the delivered byte count from the relay journal; model identity and quota
  remain unknown and are recorded as null.
- [Native installer and graphical navigation 002 completion](freebuff-native-installer-navigation-002-completion.json)
  — completion receipt for the
  [campaign report](../../research/native-installer-navigation-002.md). Session,
  capture and clone counts are measured; emulated time and quota are unknown and
  recorded as such.
- [Address Book multicontact startup](freebuff-addressbook-multicontact-001-startup.json),
  [native checkpoint](freebuff-addressbook-multicontact-001-checkpoint-native.json),
  [completion](freebuff-addressbook-multicontact-001-completion.json) and
  [review corrections](freebuff-addressbook-multicontact-001-review-corrections.json) —
  the [FR-02 multicontact campaign](../../research/addressbook-multicontact-20261129.md).
  Emulated guest time, session count and published fixture count are measured from the
  socket journals and the repository; model identity and quota remain unknown and are
  recorded as null.
- [Corkboard storage startup](freebuff-corkboard-storage-001-startup.json),
  [checkpoint](freebuff-corkboard-storage-001-checkpoint-native.json) and
  [completion](freebuff-corkboard-storage-001-completion.json) — the
  [Corkboard storage campaign](../../research/corkboard-storage-001-20261128.md).
  Emulated guest time and session counts are measured from the socket journals;
  model identity and quota remain unknown and are recorded as null.
- [Telecommunications 002 completion](freebuff-telecommunications-002-completion.json)
  — completion receipt for the
  [Telecom 002 campaign](../../research/deskmate-telecom-002.md). Payload bytes
  and the zero-byte native transfer attempt come from the relay journals and the
  FAT extraction receipts; emulated guest time is null because the stations were
  left running at handoff, and model identity and quota remain unknown.
- [Filer lifecycle startup](freebuff-format-fr01-filer-lifecycle-001-startup.json),
  [completion](freebuff-format-fr01-filer-lifecycle-001-completion.json) and
  [review corrections](freebuff-format-fr01-filer-lifecycle-001-review-corrections.json)
  and [integration closure](freebuff-format-fr01-filer-lifecycle-001-integration-closure.json)
  and [final closure](freebuff-format-fr01-filer-lifecycle-001-final-closure.json) —
  the [FR-01 Filer lifecycle campaign](../../research/filer-lifecycle-20261129.md).
  Emulated guest time, native sessions, captures and published fixtures are
  measured; model identity and provider quota remain unknown and are recorded
  as null. The correction round launched no guest and recovered its specimens
  from the campaign's own stopped extracts. The closure round launched no guest
  and records the Linux `LockBusy` observation without changing the lock code.
  The final round launched no guest and re-ran the focused portable, website and
  generated-site checks after pinning the declared column width, correcting the
  diagnostic row terminator and the same-date chronology, and reconciling with
  main.

- [Worksheet encoding and writer startup](freebuff-fr06-worksheet-encoding-startup.json),
  [native checkpoint](freebuff-fr06-worksheet-encoding-checkpoint-native.json) and
  [completion](freebuff-fr06-worksheet-encoding-completion.json) — the
  [FR-06 campaign](../../research/worksheet-encoding-writer-20261129.md).
  Emulated guest time, socket sessions and captures are measured from the socket
  journals and the private capture set; model identity and quota remain unknown
  and are recorded as null.
- [Quiet-host portable performance qualification startup](freebuff-quiet-host-performance-qualification-001-20261129-startup.json)
  and [completion](freebuff-quiet-host-performance-qualification-001-20261129-completion.json)
  — receipts for the
  [quiet-host qualification report](../../research/quiet-host-performance-qualification-001-20261129.md).
  Measurements are the campaign's own idle-gate samples, six full-suite passes,
  the recorded suite walls and the deterministic traced Git call count; token,
  credit and allowance figures remain unknown and absent rather than inferred.
  The campaign records a **failing qualification dimension** rather than a
  qualified comparison: `host.sampling.complete` is false for two of the three
  recorded iterations because the harness's expected sample count assumes a
  sample costs nothing, so no before/after pair is eligible and no duration in
  the campaign supports a speedup or slowdown claim. The Supervisor
  cancellation `LockBusy` failure did not recur in any of the four full-suite
  passes, which is a bounded negative observation for this host and revision,
  not a fix; the hosted failure recorded above for job `141316382779` remains
  open evidence under its own investigation. No production or harness code was
  changed and no gate was weakened.
- [Host-sampling completeness startup](freebuff-performance-harness-reliability-002-20261129-startup.json)
  and [completion](freebuff-performance-harness-reliability-002-20261129-completion.json)
  — receipts for the
  [host-sampling completeness qualification](../../research/performance-harness-reliability-002-20261129.md).
  Measurements are the campaign's own read-only reassessment of the three
  preserved PR #251 projections, the focused portable test modules it ran and
  the repository checks over the changed files; token, credit and allowance
  figures remain unknown and absent rather than inferred. The campaign records a
  **corrected accounting rule**, not a relaxed gate: the coverage criterion has
  no tunable tolerance, the CPU and memory bands are unchanged, and no full-suite
  run, emulator, production Supervisor path or hosted CI check was taken.
- [Independent-review correction](freebuff-performance-harness-reliability-002-20261129-corrections.json)
  — receipt for the merged-iteration correction to the same campaign. It records
  one review finding addressed (an uncovered iteration absorbed by concatenating
  the next iteration's timestamps), the 12 composition regressions added, the
  per-iteration reassessment path, and the legacy-metadata refusals; the
  measurements are the campaign's own focused runs and read-only replay, and no
  full-suite run, emulator, production Supervisor path or hosted CI poll was
  taken.
- [Integration reconciliation](freebuff-performance-harness-reliability-002-20261129-reconciliation.json)
  — receipt for the final reconciliation of the same campaign with `origin/main`
  after PR #251 merged. It records the merge of `5ebf9db` with no conflict
  resolution, the byte-identical comparison of PR #251's measurement records
  against main, and the focused tests, evidence regeneration, packaging build,
  repository audit, Ruff and REUSE checks on the merged tree. No new
  measurement, full-suite run, emulator, production Supervisor path or hosted CI
  poll was taken.
- [Hosted CI triage](freebuff-performance-harness-reliability-002-20261129-hosted-ci-triage.json)
  — receipt for the one hosted matrix leg that failed at head `567af76`. It
  preserves the exact job, test and tracebacks, records that the failure is an
  independent pre-existing cancellation lock-contention defect in the Supervisor
  rather than this campaign, and points at the
  [triage record](../../research/performance-harness-reliability-002-hosted-ci-triage-20261130.md)
  carrying the attribution argument and the narrowly scoped follow-up
  specification. Measurements are the hosted run's own totals, a bounded
  in-process lock probe and the campaign's focused checks; no assertion was
  weakened, no retry or timeout added, no production Supervisor behaviour
  changed, and no full-suite run, emulator or hosted CI poll was taken.
- [FF1 cross-application completion](freebuff-ff1-cross-application-001-completion.json)
  and [review corrections](freebuff-ff1-cross-application-001-review-corrections.json)
  — receipts for the
  [cross-application font report](../../research/ff1-cross-application-20261129.md).
  The completion round measures one exclusive emulator session, its emulated
  time, its captures and the installed faces and First Publisher files it read.
  The correction round launched no emulator and adds no native evidence; it
  records the two upheld comparison-tool findings, their fixes, the
  reconciliation with `origin/main` `3dded51` and the final integration
  reconciliation with `128a730`, together with the status of both review
  threads. Model identity, tokens and quota remain unknown and are recorded as
  null.
- [CI performance baseline startup](freebuff-ci-performance-baseline-001-20261129-startup.json)
  and [completion](freebuff-ci-performance-baseline-001-20261129-completion.json)
  — receipts for the [CI performance baseline campaign](../../research/ci-performance-baseline-001-20261129.md).
  Hosted durations are GitHub Actions observations and local durations are
  re-analyses of another campaign's preserved run projections. Provider usage is
  unobservable, so the startup receipt records no measurement and the completion
  receipt records campaign workload only, never quota or credits.
- [CI scheduling and selection manifests startup](freebuff-ci-scheduling-and-selection-manifests-001-20261201-startup.json)
  and [completion](freebuff-ci-scheduling-and-selection-manifests-001-20261201-completion.json)
  — receipts for
  [CI-OPT-002](../../research/ci-scheduling-and-selection-manifests-001-20261201.md).
  Measurements are the campaign's own 43 focused tests, the 157 discovered module
  inventory, three REUSE lint passes and seven classifier CLI runs; token, credit
  and allowance figures remain unknown and absent rather than inferred. Hosted
  concurrency, artifact plumbing, cron firing and hosted failure propagation are
  unverified by construction and are recorded as such; no hosted workflow was
  dispatched, no disposable pull request was created and no main-branch push was
  manufactured.
- [CI scheduling and selection manifests correction](freebuff-ci-scheduling-and-selection-manifests-001-20261201-correction.json)
  — receipt for the independent-review corrections to
  [CI-OPT-002](../../research/ci-scheduling-and-selection-manifests-001-20261201.md)
  at reviewed head `14d24f5`. Records 69 focused tests (6, 47 and 16 per module),
  eight gating-input CLI cases, two pinned artifact actions, one repository audit
  and one REUSE lint pass; token, credit and allowance figures remain unknown and
  absent rather than inferred. Hosted event-level behaviour, including the
  fail-closed prerequisite and the mandatory gating inputs, is still unverified
  and stays with the integration reviewer; no hosted workflow was dispatched.
- [CI artifact-action migration](freebuff-ci-artifact-action-migration-001-20261208.json)
  — receipt for the reviewed artifact-action migration that supersedes
  Dependabot PR 278. Records 72 focused tests, eight artifact-action references
  across five workflows, three reviewed action identities and the removal of
  four mutable `@v4` artifact tags, plus one repository audit and one REUSE lint
  pass; token, credit and allowance figures remain unknown and absent rather
  than inferred. Hosted artifact upload, download and manifest validation are
  unverified by construction and stay with the integration reviewer; no hosted
  workflow was dispatched.
- [CI-OPT-003 hosted qualification and activation gate](freebuff-ci-opt-003-20261213-hosted-qualification.json)
  — receipt for the round that resolved the activation-before-qualification
  finding on [CI-OPT-003](../../research/ci-opt-003-selective-testing-20261207.md#15-hosted-qualification-and-the-activation-gate--2026-12-13).
  Records two disposable stacked qualification pull requests (#286 documentation
  prose, #287 Draw) whose ordinary pull-request workflows ran 18 of 170 modules
  (545 tests) and 25 of 170 (554 tests) in all four required contexts, the
  classifier gate that activates a reduction only when such a run is recorded,
  138 focused tests, a 15/15 complete replay and seven local scenarios; token,
  credit and allowance figures remain unknown and absent rather than inferred.
- [CI-OPT-003 review correction and selective-execution qualification](freebuff-ci-opt-003-20261210-correction.json)
  — receipt for the round that integrated `main` `c2be275` and closed the
  parent-initializer, replay-availability and mutation-timeout findings on
  [CI-OPT-003](../../research/ci-opt-003-selective-testing-20261207.md). Records
  133 focused tests, a 15/15 complete replay, two semantic and one
  reverse-dependency mutation control detected (the Calendar control exceeded the
  host bound and is deferred), and five selected-execution scenarios (Draw 25 of
  170 modules and 554 tests; changed telecom helper 15 and 404 tests); token,
  credit and allowance figures remain unknown and absent rather than inferred.
  Hosted reduced execution, the other Python versions and the Ubuntu legs remain
  unverified and stay with the integration reviewer; no hosted workflow was
  dispatched and no branch-protection or merge-policy change was made.
- [Final integration reconciliation](freebuff-performance-harness-reliability-002-20261130-integration-reconciliation.json)
  — receipt for the second integration-only reconciliation of the same campaign,
  this time with `origin/main` at `9dd5bdb` after Telecommunications 004, the CI
  performance baseline and FR-03 Home Organizer. It records the one usage-ledger
  conflict and the resolution that kept both sides' entries, the byte-identical
  re-check of PR #251's measurement records, and the focused tests, evidence
  regeneration, packaging build, repository audit, Ruff and REUSE checks on the
  merged tree. The hosted matrix passing at `80321b0` is recorded as a bounded
  negative observation, not a fix: no Supervisor, journal or failing-test file
  changed. No measurement was repeated, no full-suite run, emulator, production
  Supervisor path or hosted CI poll was taken.
- [Third integration reconciliation](freebuff-performance-harness-reliability-002-20261130-integration-reconciliation-002.json)
  — receipt for the integration-only reconciliation with `origin/main`
  `8f72ca6` after FR-07 cross-application FF1 (PR #256). It records the one
  usage-ledger conflict, resolved by keeping both sides' entries, the
  byte-identical re-check of PR #251's measurement records, the regeneration
  round trip that reproduced the committed evidence bytes, and the focused
  tests, packaging build, repository audit, Ruff and REUSE checks on the merged
  tree. The hosted matrix passing at `80321b0` is recorded as a bounded   negative observation, not a fix. No measurement was repeated, no research reopened, no
  full-suite run, emulator, production Supervisor path or hosted CI poll was
  taken.
- [Supervisor reliability 004 startup](freebuff-supervisor-reliability-004-20261201-startup.json)
  and [completion](freebuff-supervisor-reliability-004-20261201-completion.json)
  — receipts for the
  [Windows marker availability record](../../research/supervisor-reliability-004-windows-marker-availability-20261201.md),
  which attributes the `PermissionError` that PR #252's Windows leg reported on
  the process-tree fixture's synthetic marker. Measurements are the campaign's
  own five bounded probes, its old-versus-new control and the focused fixture
  module under the system and copy-mode interpreters; token, credit and
  allowance figures remain unknown and absent rather than inferred. The
  campaign reproduces the hosted exception from the fixture's own read and
  replacement, records that a sharing refusal and a permanent denial are the
  same exception by every field Python exposes, and therefore corrects the
  fixture with a fourth marker state and a bounded wait that raises the
  retained refusal instead of converting it. No production Supervisor module,
  assertion, timeout or retry was changed, and no hosted CI was polled. Its
  [review corrections](freebuff-supervisor-reliability-004-20261201-review-corrections.json)
  receipt covers the round prompted by independent review of PR #263: eight
  findings dispositioned (one shared deadline instead of two sequential waits,
  cleanup registered as each verified PID arrives, a single-owner handle that
  cannot be double-closed, a coordinated rather than timed release, a corrected
  `read_once` note on directories, exception-field equality demoted from
  assertion to recorded observation, the original holder kept explicitly
  unresolved, and visibility and identity assertions re-checked). Measurements
  are this round's two focused runs and its zero leftover processes; token,
  credit and allowance figures remain unknown and absent rather than inferred.
  A [hosted-CI observation](freebuff-supervisor-reliability-004-20261201-hosted-ci-observation.json)
  receipt preserves a second failure seen on the same Windows leg, in
  `test_supervisor_protocol` rather than the marker fixture: it records the exact
  run, job and head, the blob hashes proving the affected test and transport are
  unchanged by the campaign, the traceback, what the log cannot show because the
  transport discards the peer's stderr, and a local negative control. It is
  scoped as a separate reliability investigation candidate in the
  [triage record](../../research/supervisor-protocol-hosted-transport-triage-20261201.md)
  and no protocol correction was attempted; token, credit and allowance figures
  remain unknown and absent rather than inferred.
- [Per-path refusal correction](freebuff-supervisor-reliability-004-20261201-per-path-refusal-correction.json)
  — the receipt for the ninth review finding on PR #263. The grandchild
  fixture's shared wait kept one `refused` value for every pending path, so a
  sibling's absence could clear a persistent denial in the same polling cycle and
  whether a denial was reported depended on argument order. Refusals are now
  tracked per path and cleared only by that path's own next non-refusal read,
  with the shared deadline, cleanup registration, single-owner handle and
  coordinated release unchanged, and a portable regression exercises both
  argument orders. Measurements are this round's focused module run and its
  negative control against the single-slot helper, where exactly one order
  fails; token, credit and allowance figures remain unknown and absent rather
  than inferred.

- [Archival research 005 completion](freebuff-archival-research-005-20261201-completion.json)
  — completion receipt for the
  [historical documentation recovery campaign](../../research/archival-research-005-20261201.md).
  Measurements are the campaign's own document, page, OCR-attempt and finding
  counts from its private text store, and its 20 portable tests; token, credit and
  allowance figures remain unknown and absent rather than inferred. No emulator,
  VM or socket was used, so no emulated time is reported. The receipt records the
  predecessor Antigravity campaign's zero-commit state rather than attributing
  any result to it.
- [Archival research 005 review correction](freebuff-archival-research-005-20261201-correction.json)
  — correction receipt for the same campaign's independent-review pass: store
  binding, index provenance, locator-only default and four findings
  classification fixes. The corpus, extraction results and page counts are
  unchanged and no OCR page was repeated; token, credit and allowance figures
  remain unknown and absent rather than inferred.
- [Express Publisher font registration completion](freebuff-express-publisher-font-registration-001-20261201-completion.json)
  — completion receipt for the
  [FR-07B registration qualification](../../research/express-publisher-font-registration-20261201.md).
  Two emulated sessions on loopback port 8785, totalling 1,018,186 emulated
  milliseconds and 68,868 frames, ran the application's documented installation
  procedure, registered the shipped Dingbat2 control face and recorded both
  synthetic marker faces as refused. Measurements are the campaign's own file
  and media hashes, its 243 database records, three manual pages read as
  images, one Ghidra import, 24 decoder string-reference hits and three
  published reference images; token, credit and allowance figures remain
  unknown and absent rather than inferred. The receipt names the cells that
  could not run and the single-factor catalogue probe that would add one
  constraint rather than settle the remaining discriminator. Its
  [review corrections](freebuff-express-publisher-font-registration-001-20261201-review-corrections.json)
  receipt covers the round prompted by independent review: ten findings
  dispositioned across the record, the application-library summary, the
  completion receipt and the three published captions, with no emulator
  launched and no hash, record comparison or capture changed.

- [Supervisor reliability 005 startup](freebuff-supervisor-reliability-005-20261202-startup.json)
  and [completion](freebuff-supervisor-reliability-005-20261202-completion.json)
  — receipts for the
  [Windows child-exit observation record](../../research/supervisor-reliability-005-windows-child-exit-observation-20261202.md),
  which establishes why the hosted `delayed-ack` leg reported `alive` for a child whose
  `Popen.returncode` was already `0`. Measurements are the campaign's own nine probe
  invocations, 1009 synthetic children, 25 termination-interval iterations, 45
  natural-exit iterations, 182 observed PID reuses, the 52 focused tests and the
  three-test old-rule control; token, credit and allowance figures remain unknown and
  absent rather than inferred. The record corrects the observation with a rule that lets
  the owner's own exit status outrank a `WAIT_TIMEOUT` sample of the same instance, adds
  three regressions with negative controls, and **defers** the contention phase because no
  exclusive-host reservation was available while two emulator instances were running; the
  loaded frequency is therefore not claimed. Its
  [review corrections](freebuff-supervisor-reliability-005-20261202-review-corrections.json)
  receipt covers the round prompted by independent review of PR #274: the deferred harness's
  load phase now admits only a lease proved in the integrated registry by the authenticated
  campaign and controller (this host, exclusive-host layout, unexpired live exclusive
  `host:` lease), and starts its workers incrementally so a later spawn failure reaps the
  ones already started. Measurements are the 21 new portable controls, three end-to-end
  refusals that started no worker, and zero workers or emulators started; the contention
  phase remains deferred and no loaded `alive` rate is claimed. Token, credit and allowance
  figures remain unknown and absent rather than inferred.

Freebuff's initial read-only evaluation reported that its agent tools did not
expose model identity, context size or quota. The desktop model selector and
usage UI are possible manual observation sources, but API/collector support,
quota semantics and attribution still require verification. A manual receipt
with explicit gaps is sufficient until a reviewed read-only collector exists.
Do not launch extra turns, connect paid providers, redeem resets, buy credits,
or scrape private logs merely to collect telemetry.

## Follow-up implementation

The initial contract is usable for manually reviewed receipts. A versioned
machine-readable schema, synthetic examples, deterministic validator and
portable tests are planned follow-up work, not prerequisites for an
authorized manual Freebuff campaign. Keep receipt validation independent
of AI services and do not expose private account telemetry. The private
operational campaign registry is distinct from this public usage ledger.
