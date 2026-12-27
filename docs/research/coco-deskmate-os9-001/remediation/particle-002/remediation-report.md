# FP-Q013 / COCO-REMED-002-PARTICLE — preservation-safety remediation

Campaign `COCO-REMED-002-PARTICLE`, corrective engineering by the original
producer (Particle-1). Prepared 2026-12-27.

This record is the corrective round for the findings of the FP-Q009
independent review of PR #341 and PR #343. It supersedes nothing: the
preliminary report, the two independent qualifications, the FP-Q007
remediation and the FP-Q008 requalification are all preserved, and every one
of their commits remains an ancestor of this candidate (see §9).

## 1. Starting state and scope

| Item | Commit |
| --- | --- |
| Starting revision (complete FP-Q008 requalification) | `69d8a01a00f1a675d18937901bd67c69baa031c6` |
| Common campaign baseline | `0696c6794705671f950849b2609be632b4271746` |
| Original research | `917ee46f5305084a6549318fb6d509b09db5c683` |
| Technical qualification (`COCO-QUAL-001-DEEPSEEK`) | `5d003201527b4a9738adac4ddaa14bafed1d9cc4` |
| Historical qualification (`COCO-QUAL-003-DEEPSEEK`) | `5edf811ff97ab48b2fa9add4fc5cf6349491e483` |
| FP-Q007 remediation | `87179322dcabdc8ada6adce9966b0cd15de9d390` |
| FP-Q007 post-remediation validation | `c563cd00a8e2abdf11084e3ae81fad80c5f35d99` |
| Merges of PR #339 / PR #340 | `3fa7b54`, `20c8257` |
| FP-Q008 requalification | `073afbc15bcd2a9e7cfb6317b798c5231496df7b` |
| Current `main` merged into this branch | `5a6a7524456c38d6d36531ca8c9cfa3bd018b494` |

The branch `research/coco-remed-002-particle` starts from the FP-Q008
requalification revision, not from the earlier FP-Q007 remediation revision.
No existing campaign commit was rebased, squashed or amended.

## 2. FP-Q009-F001 — independently reproduced

**Finding (FP-Q009-F001).** The supposedly read-only inventory utility
`os9_rbf_inventory.py` overwrote its input disk image when `--csv` named the
same underlying file; all three aliasing spellings returned exit status 0.

Reproduced here *before* any correction was implemented, on synthetic
disposable images only (built in-process by
`qualification/deepseek/synthetic_rbf.py`, 8,192 bytes, dd_tot 32 sectors):

| Case | Source SHA-256 before | Size | Size after | Exit |
| --- | --- | --- | --- | --- |
| identical path | `231272a5…525d` | 8192 | 153 | **0** |
| symbolic-link alias | `231272a5…525d` | 8192 | 153 | **0** |
| hard-link alias | `231272a5…525d` | 8192 | 153 | **0** |
| relative/absolute alias | `231272a5…525d` | 8192 | 8192 | 2 (not read) |

The three aliasing cases replaced the image with 153 bytes of CSV — the
header line plus the one `INFO` row — and reported success. Device/inode
identity is unchanged across the truncation (`nlink` 1, 1 and 2 respectively),
confirming the file was written through, not replaced.

The reproduction harness and its before/after digests, sizes, `stat` identity,
exit status, stdout and stderr are retained in the private campaign workspace;
they are not committed, because they embed absolute host paths.

## 3. Correction

Invariant established and enforced:

> No invocation of the inventory utility may modify, truncate, replace or
> delete a supplied source image.

Three mechanisms together cover the whole CLI operation rather than the mode
used to open source images:

1. **Read before any write.** Every image is opened `rb` and fully consumed
   before any output is produced, so a source image is never reopened after
   output writing begins.
2. **Identity refusal.** Before an output path is used, it is compared with
   *every* supplied image, by two independent tests:
   - resolved real path (`os.path.realpath`, `os.path.normcase`) — identical
     paths, relative/absolute spellings, symbolic links including symlinked
     parent directories, and case-only differences on a case-insensitive
     filesystem;
   - `os.stat` device/inode identity — hard links and any other name for the
     same file.

   A CSV path aliasing any image is refused with a diagnostic and exit status
   **3**. `--overwrite` does not lift that refusal.
3. **Never write through an existing inode.** The CSV is created
   **exclusively** (`open(..., "x")`): an existing output file is never opened
   or truncated, and a hard link planted at the output path after the identity
   check makes the create fail rather than follow the link. With
   `--overwrite`, the replacement is written to a temporary file in the
   destination directory and moved into place with `os.replace`, which
   replaces the directory entry instead of writing through an existing inode.

Output creation and replacement failures (missing directory, destination is a
directory, unwritable directory) are reported on stderr with exit status 3
and never as a traceback.

**Exit statuses.** 0 — images listed; 2 — an image could not be read;
3 — the CSV output was refused or could not be written.

**`--overwrite` policy.** Exclusive creation is the default. Explicit
`--overwrite` is supported because it can be implemented without weakening
source-image protection: it never opens the destination for writing, and an
aliased destination stays refused either way. Case D016 exercises it.

### Residual limitations, stated rather than glossed

- The guarantee covers this utility's own process. A path swapped under it by a
  concurrent writer in the window between the identity check and the
  exclusive create is still refused by the exclusive create; with
  `--overwrite` the replacement cannot damage a source image through an
  aliased inode because it never writes through one at all.
- The utility does not lock the source images against *other* programs.
- An output directory that another process is actively deleting is not
  defended against.
- Case-insensitive alias detection depends on the filesystem honouring
  `os.stat` identity; the case-only test is skipped only where the filesystem
  is genuinely case-sensitive, and says so.

## 4. Additional safety findings (Phase E review)

A bounded review of the utility and its associated research scripts was
performed. Findings are classified, not merged together.

### Reproduced and corrected

- **F002-A — RecursionError on a deep directory chain.** A malformed image
  describing a directory chain of ~1,500 levels made the recursive `walk()`
  raise `RecursionError`, which the command line did not catch, producing a
  Python traceback instead of a controlled diagnostic. Confirmed by probe
  (depth 900 OK, 1,500 and 3,000 raised). `walk()` now uses an explicit frame
  stack. Traversal order, omitted-slot counters and returned metadata are
  byte-identical to the recursive form, verified against the pre-fix
  implementation on a nested tree containing a directory cycle.

### Reproduced, out of this campaign's scope to correct

- **F002-B — same-class writing path in two independent reviewer helper
  scripts.** `qualification/deepseek/format_analysis.py` and
  `qualification/deepseek/media_verify.py` each write their `--json` output
  with `open(args.json, "w")` after scanning a `media_root` for `*.DSK`
  files. An invocation whose `--json` names a scanned image would truncate it,
  the same class as FP-Q009-F001 but with a much narrower trigger (the output
  must itself be a `.DSK` under the scanned root). These files are
  **independent reviewer deliverables**; they are left byte-identical so the
  qualification record stays intact, and the defect is recorded here as an
  open item for the operator rather than corrected inside another agent's
  evidence. Severity: low (deliberate invocation error, not an accident of
  path spelling).

### Documented profile limitations (not defects)

- The reader supports exactly one media profile: raw, 256-byte-sector RBF
  images whose length matches `dd_tot`. Other sector sizes, non-raw containers
  and OS-9/68K variants are rejected with a diagnostic. This is a stated
  profile, not a defect.
- The reader does not validate the allocation bitmap, resolve file-type
  attributes, or decode module headers. Unusable directory slots and sectors
  are skipped, counted, reported in the metadata and announced on stderr; the
  exit status for such an image remains 0 by design, because the vendor media
  examined in this campaign contain ordinary erased `0xE5` slots.
- A directory's entry list is capped at 4,096 entries per directory. Beyond
  that the listing stops silently, which is the one omission path that is not
  counted. Not reproduced on any examined media.

### Out-of-scope enhancements

General OS-9 filesystem support, allocation-bitmap validation, module-header
decoding and file-type resolution were not attempted.

## 5. Preservation-safety regression suite

New suite: `test_preservation_safety.py` (39 tests). Every applicable case
hashes **every** supplied source image before and after the invocation and
asserts the digest, not just the exit status — asserting the exit status alone
is what let the original defect through.

| Case | Test | Result |
| --- | --- | --- |
| D001 | normal CSV creation | pass |
| D002 | identical input/output path | pass |
| D003 | relative/absolute alias (both directions) | pass |
| D004 | symbolic-link alias | pass |
| D005 | hard-link alias | pass |
| D006 | multiple input images, all preserved | pass |
| D007 | output aliases the last input / a middle input | pass |
| D008 | existing unrelated output file refused; replaced only with `--overwrite` | pass |
| D009 | dangling output symbolic link refused and left in place | pass |
| D010 | symlinked parent directory | pass |
| D011 | output in a missing directory / destination is a directory / unwritable directory | pass |
| D012 | mixed valid and invalid inputs, with and without an aliased output | pass |
| D013 | malformed input with requested CSV; malformed input aliasing its own CSV | pass |
| D014 | no output requested | pass |
| D015 | repeated execution (refusal, then `--overwrite`, then digest stability) | pass |
| D016 | explicit overwrite of an unrelated output; no temporary file left behind | pass |
| — | hard-link race: replace never writes through an existing inode | pass |
| — | case-only alias on a case-insensitive filesystem (skipped only where the filesystem is case-sensitive) | pass (ran) |
| — | unit tests of the alias detector | pass |

**Suite validity check.** The suite was run against the *pre-fix*
`os9_rbf_inventory.py` at `69d8a01`: **29 failed, 10 passed**. It therefore
discriminates; it was not written to pass against the broken reader.

Skipped tests: none on the macOS qualification host (the case-insensitive
filesystem is case-insensitive there, so the probe ran rather than skipped).

## 6. Original focused suites

Run unmodified, in addition to the new suite:

| Suite | Tests | Result |
| --- | --- | --- |
| DeepSeek technical qualification (`qualification/deepseek/`) | 16 | 16 passed |
| FP-Q007 remediation (`remediation/particle/`) | 26 (+8 subtests) | 26 passed |
| DeepSeek requalification (`qualification/requalification/independent-tests/`) | 18 | 18 passed |
| **Total original** | **60** | **60 passed** |

The four suites together: **99 passed**, 0 skipped.

## 7. Editorial reconciliation

All seven nonblocking FP-Q009 editorial items are addressed as **labelled
addenda**, so the qualified text and the independent reviewers' conclusions
stand as written.

| # | Item | Where |
| --- | --- | --- |
| 1 | Explicit links from the preliminary report to the FP-Q008 requalification and FP-Q013 remediation records | `report.md`, "Later records" |
| 2 | "Documentation-only" mischaracterisation of executable Python research tools | `remediation/particle/alpenpod-validation.md`, addendum A1 |
| 3 | macOS `TMPDIR` observation vs inferred attribution of the 81-to-41 error reduction | same, addendum A2 |
| 4 | Observed container failures vs the inference that they are pre-existing environmental limitations | same, addendum A3 |
| 5 | Evidence for the 1985 64K and single-drive requirements | `report.md` §3 provenance note |
| 6 | Three-value `.FIL` prose discrepancy | `report.md` §7.2(4) |
| 7 | Existing unresolved historical, media and emulator limitations preserved | unchanged throughout |

Item 6 in full: the qualified prose named three examined `.FIL` files but
listed two leading values. The third is `CCclub.FIL`'s `00 07 e2` (2018),
recorded in the FP-Q008 requalification observations. The addendum records the
missing value and states explicitly that three leading values remain three
observations — field-marker semantics are still undecoded.

## 8. Main branch reconciliation

Current `main` (`5a6a752`) was merged into this branch with an
ancestry-preserving ordinary merge. The only conflicts were none: `main`'s
new material (`docs/ci/alpenpod-producer-qualification.md`, governance text
and a workflow pin) is disjoint from this campaign's paths. No campaign commit
was rebased, squashed or amended, and `main` itself was not modified.

The combined diff against current `main` was inspected as a whole, not just
the FP-Q013 correction commit: 88 files under
`docs/research/coco-deskmate-os9-001/` (the complete CoCo research line plus
this remediation), plus `docs/ci/` and governance files inherited from `main`.
Nothing outside `docs/` is touched.

## 9. Ancestry verification

Every commit below is an ancestor of the final candidate
(`git merge-base --is-ancestor`): `917ee46`, `5d00320`, `5edf811`, `8717932`,
`c563cd0`, `3fa7b54`, `20c8257`, `073afbc`, `69d8a01`, `5a6a752`.

## 10. Qualification

See §12 for the Alpenpod producer qualification result and receipt. The
independent FP-Q009 disposition (HOLD) is not self-reviewed, self-approved or
self-merged by this campaign; the integrated candidate awaits independent
review.

## 11. Campaign metadata

| Field | Value |
| --- | --- |
| Campaign | FP-Q013 / `COCO-REMED-002-PARTICLE` |
| Producer | Particle-1 (original producer, corrective engineering) |
| Provider / model | Freepi coding agent (Particle) |
| Branch | `research/coco-remed-002-particle` |
| Worktree | private campaign worktree (outside Git) |
| Scope | `docs/research/coco-deskmate-os9-001/` only |
| Media | synthetic fixtures only; no commercial media, ROMs or manuals transferred |

## 12. Alpenpod qualification and the FP-Q009-F002 investigation

Run on the accepted Alpenpod host with a `deskmate-formats` qualification
profile that mirrors the repository CI job: REUSE lint, ruff, the repository
content audit, wheel build, installed-wheel checks, deployment tests, the
reference-page check, all four focused CoCo suites, the JSON/CSV structural
check, and the complete portable inventory on Python 3.13 and 3.14.

### 12.1 FP-Q009-F002 — the three historical Alpenpod attempts

The three failures separate into three different causes, only two of which
were environmental:

| Attempt | Failure | Cause |
| --- | --- | --- |
| FP-Q007 a1 | `install-tools` | **Own-profile defect.** The profile ran `pip install` against the image's PEP 668 externally-managed CPython. |
| FP-Q007 a2 | `portable` | Container-environment failure (below), not a repository defect. |
| FP-Q008 b1 | `portable` | The same container-environment failure, plus an incomplete dependency set: 121 skipped against 27 in the FP-Q013 profile, because `jsonschema`, `Pillow` and `fonttools` were absent. |

The PEP 668 failure was corrected in the campaign's own profile and is not a
repository or infrastructure defect. No infrastructure failure is present in
any of the three attempts.

### 12.2 Controlled comparison — main against the candidate

Two jobs, one profile, one image, one host, the only variable the revision:

| | Baseline (`main`) | Candidate |
| --- | --- | --- |
| Revision | `5a6a752` | `a5d3c5c` |
| Profile | `deskmate-formats-fpq013-baseline` (the candidate profile minus the steps that name this campaign's new files, which do not exist on `main`) | `deskmate-formats` |
| Python | 3.13.18 | 3.13.18 |
| Container | 2 CPU / 1536 MB | 2 CPU / 1536 MB |
| Portable tests | 2974 | 2974 |
| Failures | 46 | 46 |
| Errors | 28 | 28 |
| Skipped | 27 | 27 |
| **Failing test identities** | **74** | **74** |

The two sets of failing test identities are **identical**
(`diff` of the sorted `FAIL:`/`ERROR:` identities is empty). The portable
failures are therefore not caused by, and not affected by, this campaign's
changes.

Composition of the 74, identical in both runs: `test_supervisor_driver` 36,
`test_supervisor_s2_live` 24, `test_supervisor_editing` 7,
`test_supervisor_timeouts` 4, `test_supervisor_bridge` 2, and
`test_ci_workflows` 1. The first five spawn synthetic app-server peer
processes and answer `'blocked'` / `TransportError: app-server stdout closed`;
that is the signature of the restricted container, and 28 of the 74 are
`ERROR: test_faults_are_durable_and_never_replay`-shaped timeouts.

**A pre-existing repository defect in `main`, not in this campaign.** One of
the 74 is `test_ci_workflows.ActionPinningTests`:
`reference-publish.yml` pins `actions/upload-pages-artifact` to `v5.0.1`
(`184611a9`), which is not in the reviewed-commit list in
`tests/portable/test_ci_workflows.py`, where `v5.0.0` (`fc324d35`) is. The
same failure occurs on unmodified `main` in this comparison, so it was
introduced by the dependabot bump and not by this campaign. It is out of this
campaign's scope (the change would touch `tests/portable/` and a workflow
pin) and is reported to the operator in the handoff.

### 12.3 What this does and does not establish

The prior claim that these failures were a "pre-existing environmental
limitation" was an inference. It is now a demonstrated observation for these
two revisions on this one host and image: the failure identities on
unchanged `main` are the same 74. It remains an observation about *this*
container profile, not a root-cause diagnosis of the supervisor tests in a
normal Linux environment, and it does not claim that the tests pass elsewhere.

### 12.4 Candidate job result

Alpenpod jobs `job-20261227-coco-remed-002-particle-a2` (revision
`a5d3c5c`) and `job-20261227-coco-remed-002-particle-c1` (revision
`5299b4f`), profile `deskmate-formats`, profile hash
`3a15c6cdc304c5d82c206412e56a8c6d9065a69fb56fe5a31564a475c8cb30b9`:

| Field | Value |
| --- | --- |
| Steps passed | identity, install-tools on 3.13 and 3.14, `git diff --check`, REUSE lint, ruff (repository and research), repository audit, wheel build, installed-wheel checks, all four CoCo suites, JSON/CSV structure, deployment tests, reference-page check |
| Focused CoCo suites in the container | 16 + 26 + 18 passed; the preservation-safety suite reports 38 passed and **1 skipped** — the case-only filesystem probe is genuinely unavailable on a case-sensitive Linux filesystem, and the test says so |
| Failed step | `portable-313` — the pre-existing identities of §12.2 |
| Portable totals (a2, revision `a5d3c5c`) | 2974 tests, 46 failures, 28 errors, 27 skipped |
| Portable totals (c1, revision `5299b4f`) | 2974 tests, **47** failures, 28 errors, 27 skipped |

The one-identity difference between a2 and c1 is a **timing flake in an
unrelated repository test**, not a campaign failure:

    FAIL: test_lab_concurrency.ConcurrencyCase
      .test_non_atomic_check_then_create_lets_several_controllers_win
    AssertionError: 1 not greater than 1 :
      the defective check-then-create did not exhibit its race

That test deliberately exercises a 0.08 s check-then-create window and
asserts that more than one process wins; under the container's 2-CPU
contention it does not always reproduce. The same fixture lies outside the
CoCo research and its result varies between two runs of the same revision
content, so it is recorded as a flake rather than as a defect.

**Receipt validation.** The job's `revision_tested` equals the
`revision_requested` equals the candidate commit exactly, and the profile
hash above is the `deskmate-formats` profile that ran. The receipt itself
(per-test identities, full step logs) is retained in the private campaign
workspace and summarised in the pull-request handoff; it is not committed,
because the logs contain absolute container paths and fixture detail.

The accepted `alpenpod` client's `receipt` sub-command is not installed on
this host; the equivalent fields were read from the host's
`alpenpod-host status`/`jobs` records for the same job ids. The host also
reported `source_repository_identity: null` for both jobs, so the normalized
repository-identity check was not available and is **not** claimed here.

### 12.5 Overall producer qualification disposition

**PASS WITH LIMITATIONS.** Every applicable qualification step that can pass
in this container passes. The complete portable inventory fails with the same
74 test identities on unmodified `main` (§12.2) plus, in one run, one
timing flake in an unrelated concurrency test (§12.4). Neither is attributable
to this campaign, and neither was concealed, excluded or weakened to obtain a
green result.
