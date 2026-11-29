# Portable test performance — two independently reviewable optimisation arms

Status: **plan only.** Neither arm is implemented in the correction PR that
accompanies this document, and the correction PR makes no production change.
Arm A is test-fixture work inside this campaign's area. Arm B touches
production Supervisor code and needs its own design review before any code
exists, not after.

**Execution status (2026-11-29).** A1 and A3 were executed in
`freebuff/portable-test-optimization-002`; the findings, measurements and the
decision to keep the fixture's `HEAD` resolution are recorded in
[A1 — fixture topology](portable-test-optimization-002-a1-fixture-topology-20261129.md)
and [A3 — the fixture's `HEAD` resolution](portable-test-optimization-002-a3-head-resolution-20261129.md).
A review-correction round then reconciled the branch with `origin/main` `597b59a`
(preserving PR #242), made the fixture's PID marker publication atomic with its own
regression, and corrected the reports' claims; it is recorded in the
[integration-closure receipt](../evidence/agent-usage/freebuff-portable-test-optimization-002-20261129-integration-closure.json).
A hosted Ubuntu Python 3.13 job on the pull request failed with the separately
investigated cancellation `LockBusy`; no locking or cancellation behaviour was
changed here. The A1 fixture change was then reconciled with correction 001, which
carries it as the successor at PR #249 with its atomic marker and both of its
regressions kept; A3 is unchanged there. A2, A4 and Arm B are not started. Nothing in this plan is restated by
those reports; where they differ, the reports carry the measured evidence.

Base evidence: `portable-test-performance-001-20261129.md` §5 (instrumentation
qualification) and §6 (the Git-call inventory and its reconciled arithmetic:
396 observed calls, 81 `cat-file`, ≈ 16 eligible batching pairs).

## 1. Why two arms and not one

The two pieces of work fail differently. Arm A can make a test slower or break a
test's ability to prove what it exists to prove, and the damage is visible in a
focused run. Arm B can remove a process and, in doing so, weaken a security
boundary that no test currently exercises adversarially. Sharing a branch would
mean a reviewer of the fixture work also has to audit the Supervisor change, and
a defect in either blocks both. They are therefore separate branches, separate
PRs, separate reviewers, and neither depends on the other landing first.

## 2. Arm A — test-fixture efficiency and reliability

Four tasks, each independently mergeable, in the order below (A1 first because it
is a correctness gap, not an optimisation).

### A1. Correct the #215 fixture topology without weakening the production contract

**Established evidence.** The Windows process-tree failure is a property of the
interpreter launcher, not of the Supervisor: under the campaign venv the owner
spawned a chain (owner → 8608 → 888 → 11040) with the surviving grandchild
outside the asserting process's reach, so `unknown` was the correct verdict;
under the system interpreter the owner spawned a direct child (owner → 8104)
which the assertion found, so `alive` was correct. Nothing in the production
code needs to change, and the conservative contract — refuse to claim
termination it cannot observe — must not be relaxed to make the test green.

**Task.** Make the fixture assert the topology it actually creates, per
interpreter, instead of the topology one interpreter happens to produce. Two
acceptable shapes: (a) assert on the observed shape (direct child under a system
interpreter; launcher chain under a venv) with the expectation stated as data,
or (b) spawn the surviving member in a way that inserts no launcher, if that can
be done without changing what the test proves.

**Acceptance criteria.** The test passes on both interpreters without a skip;
the assertion still fails if the owner is left live; `unknown` is still what the
production code reports when it genuinely cannot observe a child; and a note in
the test states which topology it is asserting and why it differs. A change that
accepts `unknown` as success is rejected.

### A2. Reusable immutable environment preparation

**Evidence.** `test_campaign_env` is the slowest single module measured
(88 tests, 76.6 s instrumented) and §3.1 attributes that to per-environment
construction. The environments are not all identical, and the tests exist to
prove the differences (symlink versus copy, prefixes, missing dependencies).

**Task.** Prepare the parts that do not vary once, immutably, and derive the
varying parts per test — the same approach the `TaskRepo` template already uses.
Preparation must be content-addressed or revision-pinned so a stale cache cannot
be mistaken for a fresh environment, and a cached artefact must be provably the
one the test's own assertions would have produced.

**Acceptance criteria.** No test is deleted, skipped or weakened; the module's
suite-level and per-test outcomes are unchanged; a before/after focused pair is
recorded with the harness (and is allowed to be non-qualifying, as §5.3 is,
because the arms differ in instrumentation only if that is actually true);
failure paths still fail; the cache is under the campaign's own results
directory, never a shared or system location.

### A3. Demonstrate and remove redundant fixture Git calls

**Evidence.** The fixture's `TaskRepo.commit()` re-reads `HEAD` with a second
`rev-parse`; 24 of the 28 `rev-parse` calls in the traced arm are that pattern.

**Task.** Prove redundancy from the fixture's own code path — that the second
read cannot differ from the first in a way the test can observe — and then remove
it. If the second read is a guard rather than an accident, keep it and record
that conclusion instead; a removed guard is a worse outcome than an unreduced
count.

**Acceptance criteria.** A written argument for the specific call, the fixture's
own tests still proving the same thing, and the observed call count in a fresh
trace showing the change (24 of 28 becoming 0 of 4, or a stated reason why not).

### A4. Investigate the separately reported Supervisor owner-termination failure

**Task.** Reproduce and characterise the failure as reported elsewhere. This is
an **investigation**: a written finding with observations, a reproduction recipe
and a proposed fix is the deliverable. Any production Supervisor change belongs
to the campaign that owns that area, under its own review.

**Acceptance criteria.** Either a bounded reproduction with the owner's process
state at each step, or an explicit statement that it did not reproduce locally
with what was tried. Do not start a live emulator or guest to investigate.

**Arm A verification.** Focused harness runs of the touched modules
(uninstrumented and one instrumented arm), `ruff check`, `test_repository_audit`
and `reuse lint`. No full-suite benchmark while native campaigns are active; no
suite-wide claim from a focused run.

## 3. Arm B — bounded production Git blob reads

**Evidence.** Each `_blob()` in `supervisor/task_git.py` spends three processes on
one document: `ls-tree`, `cat-file -s`, `cat-file blob`. The size query and the
content read are ≈ 16 removable pairs per 15 records (4 % of 396 observed calls)
— **candidacy, not a predicted saving.**

### B1. Mechanism under consideration

Replace the size-and-content pair with a single bounded batch read for the exact
object the `ls-tree` entry names — for example `cat-file --batch` with an explicit
object id, or `--batch-check` followed by one batched content request — never a
path-based lookup that could resolve to a different object.

### B2. Safeguards that are part of the contract, not optional

The current code rejects a wrong type, a wrong size, a changed size between two
reads, an empty or oversized blob, and a tree entry that is not one exact
non-executable regular blob at the exact path. Batching must preserve each of
these as a **refusal**, not as a best-effort parse:

- exact object identity: the id read from the tree entry is the id requested, and
  the response's id equals it;
- exact type: `blob`, checked from the response header rather than assumed;
- exact size: the declared size equals the bytes actually received, and the
  declared size is within the limit before any content is accepted;
- bounded output: a size or stream larger than the limit is refused without
  buffering it in full;
- repository and tip verification, ancestry checks, and every authorization
  check stay exactly where they are, in the same order, with the same messages;
- TOCTOU: the tip is re-verified after the read exactly as it is now, and a blob
  that changes between the tree read and the content read is still detected;
- no cross-call caching of blobs, commits or repository state; batching is a
  per-call transport change, not a new trust boundary;
- a malformed or truncated batch response refuses, never falls back silently to a
  different read.

### B3. Acceptance criteria

Semantics-preserving on every refusal path (each existing error message still
reachable, with a test that reaches it); a test that mutates a blob between the
two reads and still gets a refusal; a measured before/after pair on a Git-heavy
module with the same instrumentation on both sides, reporting a measured saving
rather than an arithmetic prediction; and **independent review of the exact head
by someone other than the author before adoption**, with the reviewer checking
the safeguard list above explicitly. If the measurement shows no saving beyond
noise, the arm is closed as unadopted and the reason recorded — a batched read
that costs the same is still a larger surface.

### B4. Explicit non-goals

Not in scope: caching across calls; removing the double tip check to save
processes; reading blobs by path instead of by id; skipping the size check when
the content length happens to match; changing `_check_repository()`'s
per-call-site verification (a separate, larger design question about binding
lifetime); and any change to instruction-document authorization.

## 4. Sequencing and review gates

1. A1 and A3 may proceed in parallel; both are small and provable.
2. A2 after A1 (both touch fixture code) and needs its own before/after pair.
3. A4 is investigation-only and can run whenever the fixture work is idle.
4. B starts with the design note above, not with code: reviewer agreement on the
   safeguard list, then an implementation branch, then a measured pair, then
   independent review of the exact head. No self-merge at any gate.

## 5. What this correction PR did not do

No production Supervisor change; no batching implementation; no fixture
restructuring; no full-suite run; no quiet-host baseline; no hosted CI polling.
The numbers in §2 and §3 are the ones established in the campaign report, and
the ≈ 16 eligible pairs figure there is arithmetic on observed calls, not a
saving anyone has measured.
