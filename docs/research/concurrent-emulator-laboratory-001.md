# Concurrent emulator laboratory qualification 001

Bounded qualification of concurrent 86Box operation on the shared Windows
laboratory host: an ownership model, a filesystem-backed coordination
implementation, launcher and shutdown integration, portable contention tests, a
native three-instance run driven by two independent controller processes, and
measured capacity. The normative policy is
[emulator resource ownership](emulator-resource-ownership.md); this report records
what was implemented, what was measured, and what remains open.

Campaign: `concurrent-lab-001`. Branch
`freebuff/concurrent-86box-resource-ownership-model`. Base commit `2231678`.

> **Superseded for ownership semantics.** An independent review found eight defects in
> this implementation. [Report 002](concurrent-emulator-laboratory-002.md) records the
> corrections. The native results below remain the historical record of commit
> `0b0eb7e` and are deliberately not attributed to the corrected build.

## 1. Result

| Area | State |
| --- | --- |
| Ownership specification | written and normative |
| Coordination implementation and CLI | implemented |
| Launcher and shutdown integration | implemented, exercised natively |
| Portable contention and recovery tests | 61 tests, passing on this host |
| Defective-implementation comparison | 2 defects caught by the suite |
| Native concurrent qualification | three instances, two controller processes, complete |
| Bidirectional serial session between two stations | **not performed** (blocked, see §8) |
| Pointer input natively | **not exercised** (see §8) |
| Capacity characterization | 0 and 3 active instances measured; 1 and 2 inferred, not measured |
| Recommended initial concurrency limit | 3 active emulators, configurable |

## 2. What was built

`src/deskmate_formats/lab/` adds a coordination package that reuses existing
qualified primitives instead of duplicating them:

- the private-storage lock and descriptor hygiene from
  `observer._private_storage` (`journal_lock`, `private_file`, `storage_directory`);
- process identity and bounded tree observation from
  `observer.process_health` and `supervisor.process_tree` (`verify_process`,
  `tree_claim`, `tree_state`, `OWNER_GONE`).

Nothing in the Supervisor's ownership or execution-integrity contracts was modified;
`supervisor/campaigns.py` is untouched, so the existing campaign registry keeps its
schema and semantics.

| Module | Role |
| --- | --- |
| `lab/resources.py` | canonical identities, reservations, leases, states, recovery, projections |
| `lab/launch.py` | launch and shutdown around the qualified launcher, ownership verification |
| `lab/capacity.py` | bounded host and per-process measurement, no new dependencies |
| `lab/cli.py` | `deskmate-lab` command surface |

`tools/86box_launch.py` gained optional `--lab-registry`, `--lab-reservation` and
`--lab-instance` arguments. With them the launcher reads the registry and refuses a
machine directory or port that is not leased to that reservation, **without a token**
— the capability that authorises a state change never leaves the agent's private
file. Without them the launcher behaves exactly as before, so existing campaign
procedures remain valid.

Two deliberate design decisions are worth calling out because they are easy to get
wrong:

- **Recovery transfers ownership.** A takeover that merely deleted the old lease
  would make the resource free for the interrupted campaign's next accidental launch.
  `recover` creates a reservation for the recovering controller and moves the lease
  into it.
- **`hold`/`advance` semantics.** Deterministic guest input needs a held machine, so
  the qualification uses hold → paced keys → `advance(n)` → release rather than typing
  into a freely running guest.

## 3. Portable qualification

`python -m unittest discover -s tests/portable -p "test_lab*.py"` — 61 tests, 4
modules, no emulator, no guest media, no 86Box executable.

| Module | Tests | Covers |
| --- | --- | --- |
| `test_lab_resources.py` | 33 | canonical identities, aliasing, atomicity, rollback, authority, states, recovery, damaged registry |
| `test_lab_concurrency.py` | 10 | independent controller processes, races, deadlock freedom, interruption, defective implementations |
| `test_lab_cli.py` | 10 | documented lifecycle, token hygiene, launch refusals, isolation |
| `test_lab_capacity.py` | 8 | host snapshot, per-process sampling, delta semantics |

Required scenarios and where they are exercised:

| Requirement | Test |
| --- | --- |
| Simultaneous acquisition of one resource | `test_simultaneous_acquisition_of_one_resource_has_one_winner` (6 processes) |
| Concurrent acquisition of disjoint resources | `test_concurrent_acquisition_of_disjoint_resources_all_succeed` |
| Conflicting multi-resource reservations | `test_conflicting_multi_resource_reservations_choose_one_owner` |
| Partial acquisition failure and rollback | `test_reservation_is_all_or_nothing`, `test_the_real_reservation_leaves_nothing_after_the_same_failure` |
| Windows path aliases and case | `test_path_aliases_are_one_identity`, `test_two_spellings_collide_in_the_registry`, `test_short_and_long_names_collide` |
| Port collisions and failed launches | `PortProbeTests`, `test_launch_refuses_a_busy_port_before_starting_anything` |
| Ownership mismatch during release | `test_release_and_renew_require_the_recorded_owner`, `test_another_controller_cannot_release_a_dead_controllers_lease` |
| Controller interruption during acquisition and release | `test_interrupted_controller_leaves_durable_ownership`, `test_another_controller_cannot_release_a_dead_controllers_lease` |
| Abandoned leases with terminated children | `test_abandoned_lease_from_a_dead_child_can_be_recovered` (real killed process) |
| PID reuse and uncertain identity | injected `identity-mismatch` / `unknown` observations in `test_expired_lease_states`, `test_recover_refuses_ambiguous_ownership` |
| Stale or malformed registry records | `test_malformed_registry_is_refused_not_repaired` |
| Exclusive host versus instance reservations | `test_exclusive_host_and_instances_are_mutually_exclusive` |
| Recovery leaving other campaigns untouched | `test_recover_after_verified_abandonment_leaves_others_untouched` |

### 3a. The suite against deliberately defective implementations

The suite runs the same scenario against a defective implementation and asserts that
it fails, so a pass means the test can detect the bug it exists for:

- **non-atomic check-then-create** (`test_non_atomic_check_then_create_lets_several_controllers_win`):
  six independent processes check for a marker, pause, then create it. More than one
  wins. The real registry produces exactly one winner for the same resource. The pause
  is not the bug; it widens a window that every check-then-create has.
- **per-resource commit** (`test_per_resource_commit_leaves_a_partial_hold`): an
  implementation that commits each resource in its own transaction leaves the first
  one held when the second fails. The real reservation, given the same names, leaves
  the registry byte-identical.

## 4. Native concurrent qualification

Two independent controller processes, each using the documented CLI, on disposable
clones of the sealed baseline `rsx-dos5-as-installed-20261104` (52 MiB images). The
baseline itself was never launched and never modified.

- Controller A (`concurrent-lab-001-a`, Freebuff): two instances, ports 8771 and 8772,
  plus a campaign-owned relay endpoint `relay:8800`, reserved as one unit.
- Controller B (`concurrent-lab-001-b`, Codex): one instance, port 8773.

Both controllers booted all three guests (28.1 s from the first launch), released a
file barrier simultaneously, then drove their own guests over their own authenticated
sockets.

| Observation | Result |
| --- | --- |
| Concurrent launch | 3 instances, 3 automation ports, 3 tokens, 3 evidence directories |
| Independent emulated time | A1 +4000 ms, A2 +6000 ms, B1 +9000 ms — each requested delta applied exactly, from different baselines |
| Keyboard input | paced scancode typing on a held machine, then emulated advancement |
| Framebuffer capture | 720×400 PNG per instance, distinct SHA-256 per instance |
| Guest file creation | `PROBE-A1.TXT`, `PROBE-A2.TXT`, `PROBE-B1.TXT`, 27 bytes each, `DIR` reporting `1 file(s)` in-guest |
| Verified from stopped images | each marker found in the stopped image bytes; distinct image SHA-256 per clone |
| Verified shutdown | each instance's own `quit` over its own socket, then positive process-absence |
| Release | A released 12 leases, B released 6; final registry: 0 leases, 0 reservations |
| One campaign releases while another runs | A completed and released while B was still `running` on port 8773 |
| Left-over emulators | 0 |

The stopped-image evidence is the authoritative record, not the guest's own screen
text: the marker string is present in the image bytes and each image has its own
SHA-256, so the three guests cannot be confused with one another.

### 4a. Ownership isolation, measured through the coordination interface

Five attempts by Controller B against a **live** reservation owned by Controller A,
none of which touched the instance destructively:

| Attempt | Result |
| --- | --- |
| Release A's reservation as B | `OwnershipError: only the recorded controller may release this reservation` |
| Present B's token against A's controller | `OwnershipError: controller token does not match the registry` |
| Recover A's live port as B | `ResourceError: lease has not expired; wait or coordinate with the owner` |
| Launch into A's instance as B | `LaunchError: only the recorded controller may launch this instance` |
| Renew A's reservation as B | `OwnershipError: only the recorded controller may renew this reservation` |

After all five, A still owned the reservation and the instance was still `reserved`.

### 4b. Interruption, observed rather than simulated

The qualification driver was interrupted twice by the harness while its emulators
were live (a tool wait limit, and a script defect). Both times:

- the registry stayed readable and classified the surviving leases;
- a separate cleanup process quit each instance through its own socket
  (`verdict: not-found` after the quit) and released both reservations
  (`returncode 0`), leaving 0 leases and 0 reservations;
- no emulator process survived.

That is the recovery path in practice: ownership outlived the controller, nobody
guessed, and the resources were returned deliberately.

## 5. Capacity

Host: 6 logical CPUs, 8 GB physical memory, ~105 GB free on the fixed drive. A guest
is an 8 MHz-class 386SX with a 52 MiB IDE image.

| Instances | Emulator processes | Combined working set | Free physical | Memory load |
| --- | --- | --- | --- | --- |
| 0 | 0 | 0 | ~1946 MB | 76% |
| 3 | 3 | 651–662 MB (≈217 MB each) | ~1356 MB | 83% |
| 0 (after release) | 0 | 0 | ~1937 MB | 76% |

CPU for the three active instances measured 25.7 s → 33.8 s of process CPU across a
~1.4 s sampling window, i.e. the three guests together used roughly 1.9 CPU-seconds
per wall second on six logical CPUs.

Two distinctions the numbers do **not** make:

- **paused, held and executing.** A launched instance is held at 0 ms and has consumed
  essentially no CPU. Only an instance released from hold advances emulated time, so
  an instance count is not a load measurement. The three-instance figures above were
  taken while all three were running.
- **allocated versus available.** Total physical memory is 8 GB and free physical was
  ~1.9 GB before the run; committed page-file bytes were not sampled, and residency is
  reported separately from the working set.

### 5a. Recommended initial limit

**3 simultaneously active instances**, configurable per registry
(`deskmate-lab config set --max-concurrent-instances N`, range 1–8) and enforced under
the lock. This is what was measured on this host with ~1.9 GB free and no
optimization claim: three guests cost ~0.6 GB and left ~1.35 GB free. It is a
conservative starting point, not a derived maximum — four or more were not attempted,
and a host with less free memory, or a campaign doing timing-sensitive work, should
choose less.

Quiet-host work must take an exclusive host reservation; the configurable count does
not substitute for it.

## 6. Specification highlights

The full model is in [the specification](emulator-resource-ownership.md). Three points
worth restating because they were the hardest to get right:

- **Identity is computed, never trusted.** 8.3 short names, junctions, case and
  trailing separators all fold to one identity; a relative path is refused rather than
  resolved, because two controllers resolve it differently. Every loopback spelling of
  a port is one identity, because a wildcard bind and a loopback bind cannot coexist.
- **One lock, one commit.** There is exactly one writer lock and it is never nested,
  so no acquisition order exists to deadlock on; identities are still sorted so a
  record never depends on argument order. All-or-nothing is a consequence of deciding
  and writing in one critical section, not of compensating rollback.
- **Expiry is not permission.** `live`, `stale`, `abandoned` and `uncertain` are
  distinguished, only `abandoned` is recoverable, and recovery additionally needs a
  positively stopped owner, a descendant verdict and an explicit reason.

## 7. Residual race and non-cooperating processes

Serialising cooperating controllers removes the race between them; it cannot remove it
against a process that does not use the registry. A port probe is therefore advisory,
a failed bind is that launch's failure alone, and what proves a listener is *this*
instance is the authenticated handshake with this instance's own token. An emulator
started outside the registry is adopted by reserving the resources it actually uses
and recording its identity — never by restarting it and never by assuming ownership.

## 8. Unresolved limitations and blocked items

1. **Bidirectional serial between Controller A's two stations was not performed.**
   Both stations and `relay:8800` were reserved together, but the sealed baseline has
   no automation serial backend in its configuration and its guest DeskMate is not
   configured for COM2/Telecom. Completing it needs a clone from a Telecom-configured
   machine (for example the stations used by the Telecom campaigns) or the
   [Telecom runbook](deskmate-telecom-runbook.md) Setup procedure, then
   `tools/telecom_lab/pair_modems.py` inside A's reservation. The coordination side
   — one reservation owning two instances and a relay endpoint — is already
   demonstrated; the native serial session is the open half.
2. **Pointer input was not exercised natively.** `pointer` requires DeskMate plus the
   `MDIAG` diagnostic and a mouse driver; the qualification clones boot to DOS, where
   only keyboard input and framebuffers apply. Keyboard input, framebuffer capture and
   guest file creation were exercised.
3. **1- and 2-instance capacity was not measured separately**; only 0 and 3 were
   sampled. The per-instance figures are therefore an average, not a scaling curve.
4. **Windows descendant absence cannot be proven.** The parent-chain scope is not
   durable, so `descendants` is reported `unknown` and recovery needs
   `--confirm-descendants-stopped`. This is a platform limit, recorded rather than
   papered over.
5. **The sealed baseline's `86box.cfg` is not launcher-readable.** It carries a doubly
   encoded BOM and global keys before any section header, so the qualified launcher's
   `configparser` step fails safely (`MissingSectionHeaderError`) instead of launching.
   The qualification normalised this in each disposable clone and left the baseline
   untouched; the baseline itself should be re-sealed in a separate reviewed change.
6. **Not attempted by design:** remote-host orchestration, distributed scheduling,
   automated agent dispatch, dynamic performance tuning, emulator source changes.

No hosted CI was polled and nothing was merged.

## 9. Files

| Path | Purpose |
| --- | --- |
| `src/deskmate_formats/lab/` | coordination package |
| `tools/86box_launch.py` | optional ownership arguments |
| `tests/portable/test_lab_*.py` | portable contention, CLI, capacity tests |
| [emulator-resource-ownership.md](emulator-resource-ownership.md) | normative specification |
| [evidence/…/qualification-receipts.json](../evidence/concurrent-emulator-lab-001/qualification-receipts.json) | sanitized receipts |
| `AGENTS.md`, `CONTRIBUTING.md`, runbooks | agent instructions and procedures |
