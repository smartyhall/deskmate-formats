# Laboratory maintenance 003 — storage consolidation and reclamation

Campaign: `laboratory-storage-consolidation-and-reclamation`, branch
`freebuff/laboratory-storage-consolidation-and-reclamation`, 2026-12-16.

Operator direction authorized actual laboratory housekeeping plus reusable
lifecycle guidance and tooling. This campaign inventoried the lab, removed
verified disposable derivatives, compressed unique Win98 continuation disks
only after archive integrity and full extracted-member SHA-256 verification,
preserved unusual ignored worktree evidence
in private storage, and committed sanitised findings, code, tests and
lifecycle guidance. No original media, sealed baseline, authoritative
checkpoint, active resource or primary checkout was removed.

## 1. Measured result

Measured with `df -B1` on the lab Windows `C:` volume before any cleanup and
after all housekeeping.

| Measurement | Bytes | GiB |
| --- | ---: | ---: |
| Initial free space | 86,000,676,864 | 80.09 |
| Final free space | 141,175,828,480 | 131.48 |
| Net free-space increase | 55,175,151,616 | 51.39 |

The observed net increase, 55,175,151,616 bytes, is larger than the net
logical total, 53,999,184,338 bytes (50.29 GiB). That total is gross removed
logical bytes minus retained archive bytes and relocated `local-results`
bytes (section 2). The 1,175,967,278-byte difference is not isolated. Cluster
rounding of removed small files and external lab activity may contribute.
This campaign did not measure either.

## 2. Reclaimed by category

Logical file lengths recorded in the private cleanup journal. Archive bytes
are retained; preserved `local-results` bytes moved into private storage and
were not freed.

| Category | Count | Logical bytes | GiB | Disposition |
| --- | ---: | ---: | ---: | --- |
| Restore-test round-trip extraction disk | 1 | 4,294,950,912 | 4.00 | Removed after `machine.7z` verified (`7z t`, SHA-256 `884ec9d6…3384845`); archive and checkpoint metadata remain. |
| Restore-test working disks duplicating verified checkpoints | 3 | 12,884,852,736 | 12.00 | Removed after bounded sampled comparison against checkpoints and source receipts; checkpoint source, `restore.json`, configuration, NVRAM and receipts remain. |
| Restore-test unique continuation disks | 3 | 12,884,852,736 | 12.00 | Lossless 7z archives verified by `7z t` and full extracted-member SHA-256 match; expanded disks removed. Archive total 623,453,788 bytes (0.58 GiB); net 12,261,398,948 bytes (11.42 GiB). |
| Merged-trial working machine disks | 189 | 10,305,404,928 | 9.60 | 54,525,952-byte working images of completed merged trials removed; configuration, NVRAM, launch receipts, logs and 1.44 MiB candidate floppies kept. |
| Completed-experiment working machine disks | 116 | 6,325,010,432 | 5.89 | 54,525,952-byte working clones of completed merged research campaigns removed; metadata and receipts kept. |
| Merged clean worktrees | 101 | 7,228,833,511 | 6.73 | Merged, clean, unlocked worktrees removed. 18 unusual ignored `local-results` directories (1,305,743,004 bytes, 1.22 GiB) were moved to private storage first; each move was checked by file-count and byte-total scan, not full content hashes. |
| Private-evidence disposable build/cache directories | 2,947 | 2,004,475,875 | 1.87 | Regenerable virtual environments, `build`/`dist` outputs, `node_modules`, egg-info and bytecode caches removed; source scripts, receipts and research outputs kept. |

Gross removed logical bytes: **55,928,381,130 (52.09 GiB)**. Retained archive
bytes: 623,453,788 (0.58 GiB). Relocated preserved `local-results`: 1,305,743,004
(1.22 GiB). Net logical total (gross minus retained archive bytes and relocated
`local-results`): **53,999,184,338 (50.29 GiB)**. Measured free-space increase:
**55,175,151,616 (51.39 GiB)**; the 1,175,967,278-byte difference is not isolated.

## 3. Machine, worktree and resource counts

| Resource | Before | After | Notes |
| --- | ---: | ---: | --- |
| Lab machine directories under `machines/` | 206 | 206 | Metadata kept; 305 of 422 disk-image files removed. Remaining 117 images total about 7.37 GiB, including the 4.00 GiB original Win98 provisioning disk and unmerged/ambiguous or installed-state machines. |
| Win98 checkpoint entries | 6 | 6 | Only the derivative round-trip extraction disk was removed; sealed checkpoint disks and archive remain. |
| Restore-test workspaces | 7 | 7 | Expanded working disks removed or compressed; workspace receipts/configuration remain. |
| Registered Git worktrees | 135 | 34 | 101 merged clean worktrees removed; main checkout, current worktree, detached verification checkouts, unmerged branches, temporary CI qualification worktrees and one dirty merged worktree retained or deferred. |
| Preserved unusual ignored worktree outputs | 0 | 18 | Moved to private storage; each move checked by file count and total bytes (long-path-aware scan); individual files were not content-hash verified or content-reviewed. |

No emulator launch, reservation, release or attestation occurred. The shared
resource registry had no active lease; no `86Box.exe` process was observed.

## 4. Verification and safety

- The round-trip archive `machine.7z` passed `7z t` (18 files, 2 folders) with
  SHA-256 `884ec9d6cf295402891d05b188aa5de4c6f591e34e51216fe7782b9363384845`.
  The previous audit recorded its extracted disk hash as
  `304d2aa7…281a156`; only the expanded extraction disk was removed.
- The three duplicate restore-test disks matched their checkpoint counterparts
  on seven 2 MiB sampled segments each spanning the 4 GiB image
  (`0`, `64 MiB`, `512 MiB`, `1 GiB`, `2 GiB`, `3 GiB`, `4000 MiB`), with
  identical sizes, and their source receipts remained. Sampled comparison is a
  bounded check, not a full-disk hash; it was used only to decide removal of
  duplicate restore-test workspaces, not to discard a unique state.
- The three unique continuation disks were each compressed with 7z, the
  archive passed `7z t`, and the extracted stream SHA-256 matched the original
  full-disk SHA-256 before the expanded image was deleted:
  - semantics: `094aad9cae5e1a1d837be378b05cc2243d1c157723ec1b597a1a16aeb425a7f6`
    (also the value recorded in the earlier audit)
  - dm-music resume: `7ba4286e84b2a56f387f76327b4bfba4041e81d937a1a9428e135dbdc1baf5df`
  - MidiMapper: `109cc2c9290ecae39032e3b09e973ecd50816e9d07f71a2f9026bafcb65e4d1b`
- The duplicate restore-test checks were sampled comparisons; the archive
  round-trip checks used full extracted-member SHA-256. These checks are
  distinct and are reported separately.
- Worktree removal required merged state, clean tracked status, unlocked
  registration and preservation of unusual ignored paths. No hard links were
  created for mutable disks; no active/unmerged resource was removed.
- Cleanup plans, exact paths, journals, inventories, preserved outputs and
  archives remain in private storage outside Git. Only aggregate counts,
  hashes and dispositions are published.

## 5. Remaining significant consumers

| Consumer | Approximate size | Retention reason |
| --- | ---: | --- |
| Private evidence | ~25.4 GiB | Research outputs, journals, source captures, SQLite catalogs and snapshots, evidence trial images (`315` files at least 20 MiB totalling ~17.0 GiB), and preserved `local-results` (1.22 GiB). Detailed content/deduplication review deferred. |
| Win98 checkpoints | ~16.4 GiB | Authoritative verified installation and research checkpoints; sealed and hash-pinned. |
| Lab machines | ~7.4 GiB images | Original Win98 provisioning disk (4.00 GiB), 16 installed-application working images with qualified baselines, and machines tied to unmerged or ambiguous campaigns. |
| TVDog mirror (`references/oldskool`) | 2.28 GiB | Protected reference mirror; keep. |
| Baselines | 0.71 GiB | Sealed qualified baselines; keep. |
| Original media and archives | ~0.61 GiB | Acquired Windows 98 and Tandy DOS media; keep. |
| Tool builds | 0.45 GiB | 86Box automation and instrumented audio builds; retained pending review. |
| Restore-test WorkSpaces | ~0.58 GiB archives + metadata | Three verified 7z archives plus workspace configuration/receipts; expanded unique disks removed. |
| Remaining worktrees | 34 registrations | 1 main checkout, 1 current campaign worktree, 12 detached verification checkouts, 19 other worktrees on branches unmerged into `main` (6 standing campaign branches and 13 temporary CI qualification worktrees, ~0.83 GiB), and 1 dirty merged antigravity worktree. |

## 6. Unresolved ownership and evidence questions

- **Private-evidence large files (~17.0 GiB).** Per-trial `.img` snapshots,
  duplicate-looking SQLite catalog snapshots, installer ISO/zip copies, browser
  binaries and other files at least 20 MiB were deliberately retained. Their
  provenance, duplication and evidence value need per-file review before
  deletion or compression.
- **Merged dirty worktree.** The antigravity
  `supervisor_locking_investigation` worktree is merged but has 3,669 status
  entries; it was not removed and needs owner reconciliation.
- **Unmerged and ambiguous resources.** Nineteen registered worktrees on
  branches unmerged into `main` remain: six standing campaign worktrees
  (CI qualification documentation and draw, reference navigation, input
  instrumentation, illustrated reference and print companion) and thirteen
  temporary `ci-opt-006` qualification worktrees. Twelve detached verification
  checkouts also remain. Their working machines were deferred. Other unmerged
  branch references without a registered worktree also remain, including
  atlas/evolution, DeskMate 303 native, RSX AOL 13, corkboard native and
  lab-storage-audit work.
- **Machine families deferred.** Atlas, DeskMate 302/303/305, RSX OEM/AOL 13,
  SDK dialog, print companion, help profile, graphical-input, installer-navigation
  and application-library machine images were kept as installed-state or
  unresolved resources.
- **Preserved `local-results`.** Eighteen directories were moved to private
  storage and checked by file-count and byte-total scan; individual files were
  not content-hash verified or content-reviewed. Future compression or
  archival is optional.
- **Zero-byte staging directory.** `restore-tests/00-win98se-stock` contains
  only 17 zero-byte files; it occupies no measurable space and was left.

## 7. Tooling, guidance and checks

- Added [`tools/lab_housekeeping.py`](../../tools/lab_housekeeping.py): bounded
  classified inventory with overlapping-root deduplication and optional
  content-hash duplicate confirmation under a byte budget, and apply mode that
  is a dry run by default, enforces allowed roots, refuses reparse points,
  checks expected bytes/SHA-256, verifies `.zip`/`.7z` archive integrity and
  member-content correspondence before expanded deletion, rejects plans that
  remove a required recovery archive, validates and journals intent and
  completion, measures target-filesystem free space, strips inherited Git
  repository-location variables, requires an explicit base when no default
  integration branch exists, and guards merged clean worktrees.
- Added synthetic tests `tests/portable/test_lab_housekeeping.py` (13 tests).
  Focused run: `test_lab_housekeeping` + `test_lab_storage` = **23 passed**.
  Ruff passed on the new tool and tests; REUSE lint passed.
- Review correction 2026-12-17: tightened the tool guards and regression tests
  listed above; no laboratory cleanup was repeated and private evidence was
  preserved.
- Added [laboratory lifecycle management](../lab-lifecycle-management.md) and
  updated [CONTRIBUTING.md](../../CONTRIBUTING.md) campaign closeout plus the
  storage housekeeping and inventory guides.
- The apply mode exercised the machine-working-disk plan (305 files) and the
  private-evidence cache plan (2,947 directories) on this lab. Worktree
  removal used an equivalent guard script that preserved `local-results` first;
  the tool's worktree guard is covered by synthetic tests.

Sanitized evidence: [`docs/evidence/lab-maintenance-003.json`](../evidence/lab-maintenance-003.json).
Completion receipt:
[Freebuff laboratory storage consolidation and reclamation](../evidence/agent-usage/freebuff-laboratory-storage-consolidation-and-reclamation-20261216-completion.json).
Prefix paths are omitted here; exact private locators remain outside Git.
