# Laboratory lifecycle management

Operator direction 2026-12-16 authorizes routine storage consolidation and
reclamation alongside research campaigns. The [storage inventory workstream](lab-storage-housekeeping.md)
established classification and provenance rules. This guide defines disposition
and closeout practice so completed work does not leave a full expanded machine,
worktree or cache behind indefinitely.

## Retention rules

| Asset family | Default disposition | Conditions and retained evidence |
| --- | --- | --- |
| Original and acquired media | Keep | Preserve source bytes, provenance and licences. |
| Sealed baseline | Keep | Preserve the full bootable unit and hash-pinned metadata. |
| Verified installation or research checkpoint | Keep | Keep the authoritative copy and verification receipt. |
| Active campaign resource | No cleanup | Respect the resource registry, leases and active process ownership. |
| Unmerged or ambiguous branch resource | Defer | Retain when ownership, merge state or dependency is unresolved. |
| Completed restore-test machine | Remove expanded disk | Keep the working workspace metadata, receipts, screenshots and logs; keep the authoritative checkpoint or verified archive. |
| Unique completed machine state worth retaining | Compress | Treat the image as read-only while compressing. Verify the archive with `7z t` and compare the SHA-256 of the extracted member with the original before deleting the expanded image. |
| Disposable working disk of a completed, merged trial | Remove image | Extract unique native outputs first; keep configuration, NVRAM, launch receipts and logs. |
| Worktree of a merged campaign | Remove | The worktree must be clean, unlocked and merged; preserve unusual ignored evidence such as `local-results/` in private storage first. |
| Regenerable cache, venv, build tree, `node_modules` or generated site | Remove | Applies when no active campaign uses it and generated output is reproducible. |
| Research evidence and private records | Keep | Keep private; publish only sanitized counts, hashes and findings. |

Never hard-link mutable disk images. Never delete an expanded image merely
because a compressed file exists: verify archive integrity and the represented
bytes first. Never delete a checkpoint, baseline, original media or the primary
checkout as a cleanup side effect. When ownership or value is uncertain, defer
and record the question in private notes and the sanitized handoff.

A successfully completed restore test should not ordinarily leave behind a
full expanded machine indefinitely. Keep the restore-test workspace metadata
and the authoritative source checkpoint, or compress a unique continuation
state and verify the archive before removing the expanded disk.

## Tooling

Use `tools/lab_housekeeping.py` for repeatable inventories and explicit cleanup
plans. Keep detailed inventories, plans, journals and preserved files in private
lab storage outside Git.

```sh
python tools/lab_housekeeping.py inventory \
  --root <private-lab-root> --root <second-root> \
  --output <private-inventory.json> --summary <sanitized-summary.json> \
  --min-duplicate-bytes 1048576

# Dry run first. The plan is JSON with an "actions" list.
python tools/lab_housekeeping.py apply <private-plan.json> \
  --allow-root <private-lab-root> --seven-zip <path-to-7z>

# Apply only after reviewing the dry-run output.
python tools/lab_housekeeping.py apply <private-plan.json> \
  --allow-root <private-lab-root> --journal <private-journal.jsonl> \
  --seven-zip <path-to-7z> --apply
```

Inventory mode is read-only. It accepts explicit roots only, deduplicates
overlapping roots, skips reparse points and symlinks as boundaries, classifies
files into lifecycle categories and can confirm duplicate candidates by file
content hash within a byte budget; failed attempts still consume budget.
Apply mode refuses paths outside `--allow-root`, refuses root deletion and
reparse points, checks `expected_bytes` and `expected_sha256`, verifies ZIP or
7z archive integrity and confirms archive member content matches the expanded
file or tree before removal, and rejects plans whose removal targets would
delete a required recovery archive. For a multi-member archive removing one
file, set `archive.member` to the relevant member name. It checks that a
worktree is registered, unlocked, clean and merged into an integration base
before removal; if no default integration branch exists, the plan must provide
`base`. Git subprocesses ignore inherited repository-location environment
variables. Apply mode measures free space on the target filesystem, rejects a journal
destination that any removal action would delete directly or through a
containing directory or worktree, validates the journal before deleting
anything, and records intent and completion (or failure) rows. A worktree with unusual ignored files is refused unless the plan
sets `allow_unusual_ignored` after those files were preserved.

## Routine campaign closeout

At completion, or at the earliest safe stop, record resource disposition in the
handoff and perform bounded cleanup:

1. Measure free space before and after with the filesystem tool and record the
   method.
2. Confirm no active emulator or job owns the resources and the registry has no
   conflicting lease.
3. Inventory only the specific resources created or consumed by the campaign.
4. Verify the surviving authoritative checkpoint, archive or evidence copy.
5. Remove completed restore-test expanded disks, disposable working images of
   merged trials, disposable caches/venvs/build trees, and merged clean
   worktrees after preserving unusual ignored evidence.
6. Keep original media, baselines, checkpoints, active or unmerged resources
   and the primary checkout.
7. Record exact private paths, hashes, sizes and reasons in the private journal.
   Commit only sanitized findings, tooling, tests and lifecycle guidance.

## Evidence limits

Huge expanded disks may be checked with documented bounded or sampled
comparisons when full hashing is too costly. State the method and its limit in
the report; a matching sample does not prove complete byte identity. Prefer a
full hash or verified lossless archive comparison whenever an expanded unique
image is removed. Report unresolved ownership, provenance and evidence
questions rather than guessing.
