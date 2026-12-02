# Concurrent emulator laboratory 002: independent review corrections

Corrections to the ownership model qualified in
[Concurrent emulator laboratory 001](concurrent-emulator-laboratory-001.md) after an
independent review of PR #269 found eight blocking defects. Report 001 and its
receipts remain the record of commit `0b0eb7e` and are not retroactively attributed
to this corrected implementation; the native results here are a separate, bounded
run against the corrected lifecycle.

Campaign `concurrent-lab-002-corrections`. Specification:
[emulator resource ownership](emulator-resource-ownership.md). Hosted-integration
corrections after the first hosted run are recorded in
[report 003](concurrent-emulator-laboratory-003.md); they do not change the
implementation or the native evidence here.

## 1. What was wrong, and what changed

### 1.1 A failed launch could abandon a live emulator

The qualified launcher deliberately leaves the emulator running after a readiness
or window failure, because killing a machine that may be mid-boot is worse than
leaving it for a human. The wrapper ignored that: any exception marked the instance
`failed` without recording a PID, `_verify_stopped()` treated a `failed` instance
with no identity as releasable, and capacity counting skipped it. A campaign could
therefore be handed the same machine directory and port as a process still writing
that image.

Corrected in three places:

- the launcher writes its spawn receipt — PID, process identity, port, executable
  digest — **before** the readiness wait, and accepts an explicit `--receipt` so the
  wrapper knows where to look even when the launch fails;
- the wrapper reads that receipt on every exit path and records `uncertain` when a
  process may exist but its disposition or identity is not established, keeping the
  PID when it has one;
- `uncertain` is an active state: it holds every lease, consumes a capacity slot,
  and blocks release, per-resource release, recovery and exclusive-host acquisition.

`failed` now means only what it says: the launcher refused before any process
existed. Readiness failure, subprocess timeout, malformed or missing launcher output,
controller interruption between spawn and record, and process-identity collection
failure all land on `uncertain`.

### 1.2 Shutdown authenticated after mutating

`shutdown()` checked the controller identifier, then opened the emulator client and
sent `quit`, and only then reached a registry write that validated the campaign and
token. A caller with the right controller identifier and a wrong campaign, a wrong
token or a revoked token had already stopped the emulator by the time it was refused.

The full `(campaign, controller, token)` tuple is now authenticated first, by one
`authenticate()` used by launch, shutdown, renew, release and recovery. Negative
controls assert that the client is never constructed: they patch the client class to
raise, and confirm it was never reached.

### 1.3 Reservations overwrote each other's holds

Acquisition pruned existing holders by `(campaign, controller)`. A campaign with two
reservations therefore had its second reservation silently replace the first one's
shared host participation, and an exclusive hold could change hands between the same
controller's reservations without any conflict being reported.

Ownership is now keyed by reservation: a shared identity may have one hold per
reservation, pruning removes only holders of the same reservation, an exclusive
identity conflicts with every other reservation including the same campaign's, and
`release --resource` refuses when a resource is held by more than one of the caller's
reservations rather than guessing which one was meant.

### 1.4 Registry commits were not interruption-safe

`_save()` truncated the registry and then wrote it. The writer lock serialises
cooperating controllers; it does nothing for a process killed between those two
operations, and what that destroys includes every other campaign's ownership record.

A commit now writes the complete new state to a sibling temporary file, flushes and
fsyncs it, and atomically replaces the registry with `os.replace`. A reader sees the
whole previous state or the whole committed state. The temporary file is created in
the registry directory because a rename across volumes is not atomic, and a bounded
retry covers a Windows reader that holds the destination without delete sharing. A
test fails the replacement and asserts the previous bytes survive, a second retries
through one transient `PermissionError`, and the mutation control truncates the file
in place and shows the loader refusing it rather than treating it as empty.

### 1.5 Launcher verification was too weak

The launcher accepted reservation and instance identifiers, gathered holds across the
whole campaign rather than the specified reservation, and accepted an instance in
`starting` — so a second invocation could start the same instance again.

The controller now mints a one-shot ticket after authenticating, stores only its
SHA-256 digest, transitions the instance to `starting`, and passes the ticket to the
launcher. The launcher proves every required resource is held by that exact
reservation, requires a matching unspent ticket, and **consumes** it before spawning.
A replayed launcher command finds nothing to redeem; a second `deskmate-lab launch`
finds the instance no longer `reserved`. The controller token itself still never
reaches the launcher process, and a `starting` instance without its ticket is not
launchable at all.

Running the launcher without the `--lab-*` arguments still works, and is documented
as **outside the enforcement boundary**: the registry does not know about it and
cannot protect it. That is a coordination boundary between cooperating campaigns, not
security isolation between processes sharing one Windows account.

### 1.6 Recovery could accept an uncertain instance

Recovery checked only instances that had a recorded identity, so an instance in
`starting`, `running` or `uncertain` without a PID was invisible to it: the controller
invocation exiting looked like proof. Release, recovery, capacity and exclusive-host
acquisition now share one lifecycle rule, implemented once.

### 1.7 Resource identity was incomplete

Four gaps, each closed or explicitly recorded as unverifiable:

- **host labels** — `localhost`, `127.0.0.1`, `[::1]`, the computer name, its fully
  qualified name and the Windows `MachineGuid` now all resolve to one `local`
  identity, so an exclusive host reservation cannot be bypassed by renaming the same
  VM;
- **nested writable directories** — a machine directory containing another writable
  resource, in the same reservation or under another campaign's live hold, is refused
  rather than assumed disjoint;
- **aliases to one file** — resources that resolve to the same `(st_dev, st_ino)` are
  refused, catching hardlinks that `realpath` cannot see;
- **media referenced by configuration** — the launcher parses the machine's
  configuration and refuses any absolute path it references that lies outside the
  reserved machine directory and was not declared in the reservation.

Still unverifiable, and recorded as such: hardlinks created after reservation, files a
guest writes that the configuration never names, remote or share paths resolved
differently by different sessions, and any cross-host identity claim. The registry
fails conservatively where a false negative would let two campaigns share a writable
image, and does not claim to prove the negative.

### 1.8 Loopback binding and installed-wheel launcher resolution

- `probe_port` binds `127.0.0.1` explicitly and refuses a wildcard or non-loopback
  host, so probing cannot occupy or expose an interface the campaign does not own. A
  wildcard listener is still detected because it occupies loopback too; a listener on
  another interface only is not detected, and 86Box binds loopback.
- The launcher moved from `tools/86box_launch.py` into
  `deskmate_formats.lab.launcher`. The repository-path resolution
  (`parents[3] / "tools"`) cannot work from site-packages, which is why an installed
  `deskmate-lab` could print help and still fail to start anything. `tools/86box_launch.py`
  is now a compatibility entry point, and `deskmate-lab launcher` reports the resolved
  module file and its SHA-256 so packaging checks can prove resolution rather than
  infer it.

## 2. Portable qualification

`python -m unittest` over the lab modules: **91 tests**.

| Module | Tests |
| --- | --- |
| `test_lab_resources.py` | 33 |
| `test_lab_concurrency.py` | 10 |
| `test_lab_cli.py` | 11 |
| `test_lab_capacity.py` | 7 |
| `test_lab_review_corrections.py` | 30 |

`test_lab_review_corrections.py` adds a regression and a mutation control per finding:
a live synthetic process surviving a readiness failure and keeping its capacity slot
and leases; subprocess timeout; malformed and missing receipts; identity-collection
failure; controller interruption mid-launch; wrong campaign, wrong token and revoked
token all refused with the client never constructed; two reservations of one campaign
holding shared participation independently and one release leaving the other intact;
exclusive host blocked while any instance reservation is active; atomic replacement
failing and retrying; a truncating implementation shown to destroy the registry; a
ticketed launch spent once; recovery refusing an uncertain instance; capacity counting
uncertain instances; host-alias bypass refused; nesting and hardlink aliases refused;
wildcard probes refused; and the launcher resolving to a real module file.

Existing regressions still pass: `test_86box_launch.py` (5) proves the
`tools/86box_launch.py` compatibility shim keeps the qualified launch construction
unchanged, and `test_lab_storage.py` (10) is untouched.

## 3. Native confirmation of the corrected lifecycle

Bounded, one disposable clone, one instance at a time, no other campaign displaced.
The run produced its most important evidence by accident: the first launch's window
readiness exceeded the 20-second window, and the launcher left the emulator running.

| Observation | Result |
| --- | --- |
| Launcher outcome | `startup_failed`, `error: timed out`, process **left running** (PID 7800) |
| Registry state | `uncertain`, with the PID and process identity recorded from the receipt |
| Leases retained | 6 (machine, config, token, port, evidence, host participation) |
| Capacity | counted the uncertain instance |
| Release attempt | refused — the process could not be shown stopped |
| Wrong-campaign shutdown | exit 2, `OwnershipError`; the emulator was still reachable over its own authenticated socket afterwards |
| Recovery after verified quit | process verdict `not-found`, released 6 resources, `attested: false` |
| Clean launch, second attempt | receipt `ready`, held at 0 ms, PID 9136, advanced 4000 ms and captured a frame |
| Clean shutdown | verdict `not-found` |
| Clean release | 6 resources, `attested: false` |
| Final state | 0 reservations, 0 leases, 0 emulator processes |

Under the 001 implementation the first of those would have been recorded `failed`
with no PID, released on request, and left a live emulator holding the machine
directory while the next campaign was told the resources were free. Here the
emulator was still found, still named, and only let go once it was positively gone —
and the release record says it was verified, not attested.

The `--timeout` flag added during this run is what let the second launch boot: the
20-second readiness window is sometimes too short for a cold clone, which is exactly
the condition that used to abandon processes.

## 4. Still unqualified

- **Pointer input** — not performed. The clones boot to DOS without `MDIAG`.
- **Bidirectional serial between two stations** — not performed. The sealed baseline
  has no automation serial backend and its guest is not configured for COM2/Telecom.
- **Concurrent multi-instance operation of the corrected build** — the corrected
  lifecycle was confirmed with one instance at a time. The three-instance concurrency
  evidence remains that of report 001 at `0b0eb7e`; the corrections do not invalidate
  it, but they are not themselves re-proven concurrently here.
- **Capacity** — unchanged from report 001; this run did not re-measure it.
- **Security isolation** — not claimed, and cannot be: cooperating campaigns share one
  Windows account.

## 5. Checks

Focused portable tests, Ruff, REUSE, repository audit, wheel build, wheel installation,
installed-entry-point resolution, the existing launcher regression and the existing
laboratory-storage regression. No hosted CI was polled and nothing was merged.
