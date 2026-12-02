# Concurrent emulator laboratory 003: hosted-integration corrections

The first hosted run of the corrected head `d7a9a4a` (workflow `46798533286`) failed
three of its five legs. Two were defects in the correction's own test infrastructure
and are fixed here. The third is an intermittent Supervisor child-exit observation
failure whose sources are byte-identical to the reviewed base; it is documented and
scoped out rather than patched. The three unresolved review threads are dispositioned
in section 5.

The corrected ownership implementation and the native lifecycle qualification recorded
in [report 002](concurrent-emulator-laboratory-002.md) are unchanged. Report 001 and
its receipts remain the record of the original three-instance run at `0b0eb7e`; that
run is not retroactively attributed to this implementation, and the corrected build is
still qualified with one instance at a time. A residual settlement defect found by a
later independent inspection of `60b7bda` is corrected in section 9; that correction
does not revise the native evidence, the Ubuntu fixture correction, the Windows
`delayed-ack` disposition or the CodeQL analysis in sections 1-6.

## 1. Hosted evidence

| Leg | Job | Result |
| --- | --- | --- |
| `changes` | `143178663999` | pass |
| `ubuntu-latest / Python 3.13` | `143178756717` | **fail** — `test_mutation_control_a_truncating_implementation_loses_the_registry` |
| `ubuntu-latest / Python 3.14` | `143178756724` | **fail** — same test |
| `windows-latest / Python 3.13` | `143178756743` | **fail** — `test_lost_acknowledgment_never_launches_or_sends_again`, mode `delayed-ack` |
| `windows-latest / Python 3.14` | `143178756726` | pass |

## 2. The mutation control never reached its content check

The test truncates the registry in place, then copies half the bytes to a sibling file
and asserts the loader refuses it. The copy was made with `Path.write_bytes`, which
creates an ordinary file. On POSIX the private-storage guard checks the owner and the
`0o077` bits before any content is read, so the fixture was refused with
`PermissionError: expected current-user-only storage permissions` at
`_private_storage._check_permissions` — before `_load` ever parsed a byte.

The fixture is now written through `private_file(..., write=True)`, the same primitive
the registry itself uses: current-user-only mode, one link, no redirect. The strict
guard is unchanged. The test now asserts both boundaries explicitly:

- a `PermissionError` for the same truncated bytes in an ordinary file on POSIX, which
  is what proves the guard is still in front of the content path;
- `ResourceError("lab registry is unreadable")` for both the in-place truncated
  registry and the private truncated fixture, which is the malformed-content rejection
  the mutation control exists to demonstrate.

`test_lab_review_corrections.py` (30) and `test_lab_resources.py` (33) pass.

## 3. Windows `delayed-ack` reported a live child after teardown

The `delayed-ack` fixture saves durable state, sleeps six seconds, and acknowledges
after the driver's five-second RPC bound. The driver then tears the child down and
records `verify_process(pid, identity)` as `child_status`; the test requires `stopped`
or `not-found`. The hosted run recorded `alive`.

This is not attributable to the changes under review:

- `driver.py`, `protocol.py`, `synthetic_peer.py`, `observer/process_health.py` and
  `tests/portable/test_supervisor_driver.py` are byte-identical to the reviewed base
  `7b260be` (blob hashes compared, not just changed paths);
- the lab package adds no process, thread or signal to the Supervisor path;
- six local runs of the test with the branch checked out passed without contention;
- the same test passed on the Windows 3.14 leg of the same hosted run.

It is reproducible with synthetic load, and the trace is inconsistent in a way that
locates the defect in the child-exit observation rather than in ownership:

| Observation | Value |
| --- | --- |
| Condition | four synthetic CPU-burning processes, no other change |
| Runs reproducing the hosted assertion | 1 of 5 |
| `AppServer.close()` | returned normally after 0.51 s |
| `Popen.returncode` at that point | `0` — the child was reaped |
| `verify_process(pid, identity)` immediately after | `alive` |
| Driver outcome | `blocked`, `child-exit-not-verified` |

A child reaped with return code `0` must be signalled, so a fresh `OpenProcess` sample
reporting `WAIT_TIMEOUT` is either a sampling race between reaping and observation or
an identity ambiguity in `(pid, creation stamp)`. The latter is plausible on Windows
because the creation timestamp has clock-tick granularity, and the module's own
`start_stamp` documentation already notes the same tick-granularity caveat for Linux.
This report does not claim to have established which of the two it is.

No timeout was raised, no retry was added, and no assertion was relaxed. Section 6
proposes the separately scoped investigation.

## 4. The CodeQL wildcard alert

Alert 3 (`py/bind-socket-all-network-interfaces`) is anchored at
`resources.py:1596`, the probe bind. Its message names the wildcard values it found:
`""` in `test_lab_resources.py`, and `"0.0.0.0"`, `""` and `"::"` in
`test_lab_review_corrections.py`. Those are the negative fixtures that call
`probe_port(host=...)` to prove the guard refuses a wildcard; every one of them raised
`ResourceError` before a socket existed, so no production path bound a wildcard.

That established the finding was not about a reachable wildcard, but it did not close
the alert. Changing the sink to literal loopback tuples produced two new alerts (4, 5)
at those tuples at `ee8a9dd`, each reporting a wildcard `''` whose source the analysis
located in `test_lab_resources.py:516` — the probe test that passes a port string.
Splitting the bind into `_bind_loopback(number, family)`, whose arguments are only a
port number and a socket family and which no caller-supplied string reaches, produced
alerts 6 and 7 at the helper's literal binds with the same `''` attribution.

The pattern is a false positive in the query's wrapper modeling for this function. The
query's own help documents `s.bind(('84.68.10.12', 8080))` as the secure form, which is
exactly the shape used here. The only address values that can reach either bind site
are the literals `"127.0.0.1"` and `"::1"`: every other host raises `ResourceError`
before the helper is called, and the helper has no string parameter at all.

Alerts 2–5 are closed as fixed by the analyses that followed. Alerts 6 and 7 remain
open at this head and are recorded as false positives with this analysis attached. No
suppression, dismissal, query filter or `noqa` is in the code, and this campaign did
not dismiss them; the dismissal decision belongs to the repository owner.

## 5. Review thread dispositions

| Thread | Disposition |
| --- | --- |
| *Retain ownership when launcher failure leaves process state unknown* (`launch.py`) | **Corrected.** The launcher writes its spawn receipt — PID, process identity, port, executable digest — before the readiness wait and accepts `--receipt`, so identity survives a readiness failure, timeout or malformed output. `_settle` records `uncertain` with that PID and identity whenever a process may exist, and `uncertain` holds leases, counts capacity and blocks release, per-resource release, recovery and exclusive-host acquisition. `failed` is now only a launcher refusal that provably spawned nothing, and section 9 makes that proof positive and attempt-scoped. |
| *Preserve shared resource holds across a controller's reservations* (`resources.py`) | **Corrected.** Holds are keyed and pruned by `reservation_id`, never by `(campaign, controller)`. Two reservations of one campaign hold a shared identity independently; an exclusive identity conflicts with every other reservation including the same campaign's; `release --resource` refuses an identity held by more than one of the caller's reservations instead of choosing one. |
| *Binding a socket to all network interfaces* (`resources.py`) | **False positive, documented.** Every bind site takes a literal loopback address and the helper has no string parameter; the query attributes a test's port-string argument to the address. See section 4. The two open alerts are left for the owner to dismiss; nothing is suppressed in code. |

The earlier thread on this same alert, anchored at the pre-correction bind, was
already resolved as outdated.

## 6. Proposed reliability investigation (separately scoped)

Scope: the Supervisor's child-exit observation on Windows, not the laboratory
ownership model.

- Build a deterministic synthetic reproduction of the trace in section 3, with
  instrumentation around `AppServer.close`, `Popen.wait`, `OpenProcess` and
  `WaitForSingleObject`, under controllable CPU contention.
- Establish whether a reaped child can be observed as `WAIT_TIMEOUT` through a fresh
  handle, and whether the parent's `Popen` handle is still open at the observation
  point.
- Test the identity model for `(pid, FILETIME creation stamp)` collisions within one
  clock tick, including whether a recycled PID could carry the same stamp.
- Decide the correction on that evidence: either fix the observation, or record an
  explicit platform limitation. Any change to the assertion must be justified by the
  investigation, not made to pass this leg.
- Acceptance: a documented reproduction, a corrected observation or a named
  limitation, and repeated loaded runs with no unexplained `alive` verdict.

Until then, this leg is an independent, load-sensitive Supervisor reliability defect.
It is not evidence about concurrent emulator ownership, and it is not repaired by
changing laboratory code.

**Follow-up.** [Supervisor reliability 005](supervisor-reliability-005-windows-child-exit-observation-20261202.md)
established the mechanism behind this trace and corrected the observation: Windows
publishes a process's exit status before it signals the process object, so a
`WaitForSingleObject` timeout is not a survivor when `Popen.returncode` already holds that
instance's status. Nothing else in this section changes, and the contention phase is
deferred there for want of an exclusive-host reservation. After the pull request's
independent review, that harness's load phase also refuses to start unless the integrated
registry proves an unexpired exclusive-host lease on this host, held by the authenticated
campaign and controller, and it reaps every worker it has already started if a later spawn
fails; the contention phase itself is still deferred.

## 7. Still unqualified

- **Pointer input** — not performed; the disposable clones boot to DOS without
  `MDIAG`.
- **Bidirectional serial between two stations** — not performed; the sealed baseline
  has no automation serial backend and its guest is not configured for COM2/Telecom.
- **Concurrent operation of the corrected build** — the corrected lifecycle is
  qualified with one instance at a time. The three-instance evidence remains report
  001 at `0b0eb7e`.
- **Capacity** — not re-measured for the corrected build.
- **Security isolation** — not claimed between processes sharing one Windows account.

## 8. Checks

Focused portable tests for the laboratory modules and the two existing regressions,
Ruff, REUSE, the repository audit, and a wheel and sdist build from this head with
installation and installed-entry-point resolution checked. No hosted CI was polled,
nothing was merged, and the Windows `delayed-ack` leg is reported here as failing
rather than as passing.

## 9. Residual correction: an unreadable receipt is not a pre-spawn refusal

`_settle` classified a nonzero launcher exit with no readable spawn receipt as a
releasable `failed`, on the reasoning that the launcher writes no receipt until it
reaches `Popen`. That reasoning is wrong in the direction that matters:
`lab/launcher.py` calls `Popen` **before** it writes the record, so a failure or
interruption during that write -- or a truncated, malformed or unreadable file --
leaves a running emulator with no receipt at all. Absence of evidence was being read
as evidence of a pre-spawn refusal, and `failed` is releasable.

The correction makes refusal evidence positive and attempt-scoped.

- **The launcher publishes its own refusals.** Only the region above `Popen` records
  `state: "refused-before-spawn"`, together with the reservation, instance, port,
  ticket digest and the refusal error. A refusal whose record cannot be written leaves
  nothing, which settles as uncertainty rather than as failure.
- **A receipt is believed only for the attempt it describes.** `_settle` requires the
  record's `lab_reservation`, `lab_instance`, `port` and `lab_ticket_sha256` to match
  the attempt the controller ordered. The ticket digest is minted by the controller and
  kept in the registry only as a digest, so a record of a sibling instance, an earlier
  attempt of this instance or another reservation cannot lend its PID here, and its
  refusal cannot release this instance.
- **`failed` needs both halves of the evidence.** The record must belong to this
  attempt, state a pre-spawn refusal, name no PID, and be accompanied by a nonzero
  launcher exit with no timeout. Everything else is `uncertain`: a missing, truncated,
  malformed, unreadable, foreign or self-contradictory record included.

`uncertain` keeps every fence `failed` does not: the leases, the capacity slot, whole
reservation release, per-resource release, recovery of the resource and acquisition of
an exclusive host reservation. The regressions exercise that with a live synthetic
child whose receipt publication failed: the child keeps running, the instance records
no PID, all five operations are refused and the capacity slot is retained. Running the
same three receipt tests against the old rule (any nonzero exit is a refusal) fails
three of them, which is what makes them regressions rather than restatements.

`test_refused_before_spawn_is_failed_and_releasable` no longer infers a refusal from
missing output: the stub publishes the launcher's refusal record for the exact attempt,
and the test then proves the reservation is releasable, the capacity slot is returned
and an exclusive-host reservation can be acquired. A further control runs the real
launcher on an invalid invocation and checks the refusal record it writes for the
attempt that ordered it.

All of this is additive. The observed ownership semantics, the native lifecycle
evidence, the Ubuntu fixture correction, the Windows `delayed-ack` disposition and the
CodeQL analysis in sections 1-6 are unchanged, and no additional live emulator
experiment was performed for this correction.

## 10. Residual correction: only the ticket holder may record a refusal

Section 9 made refusal evidence positive, but not yet attributable to a unique
invocation. The launcher published a refusal from its pre-`Popen` handler without
first spending the launch ticket, so a rejected invocation -- one whose ticket was
already spent, or that carried another attempt's ticket -- entered that handler and
wrote the same attempt identity to the same `--receipt` destination as the legitimate
invocation. It could replace the record of a launch that had already happened with a
claim that no process existed, and `failed` is releasable. The controller would then
hand the machine directory and port to another campaign while the emulator was still
writing its image.

The correction puts the ticket in front of the evidence:

- **Redemption precedes every ticketed step.** `launcher.redeem` performs the
  read-only proof and then the registry's atomic `consume_launch_ticket` before
  anything else a ticketed launch does. Only the invocation for which that call
  returned may publish `refused-before-spawn`; the publisher now checks that flag. A
  replayed command fails in the proof (spent ticket, foreign reservation, wrong port)
  or in the redemption itself, where nothing is written. Two simultaneous invocations
  of one command can both pass the proof, and the redemption is what leaves exactly
  one of them holding the attempt.
- **A refusal never replaces a record.** The refusal write is exclusive, so even an
  invocation that legitimately holds the attempt cannot replace an existing receipt
  for it. The claimed-media refusal now comes after redemption, so it is attributable
  to the attempt rather than to a replay.
- **A legacy launch publishes no settlement evidence.** Without `--lab-*` arguments
  there is no ticket and no attempt the controller can verify, so nothing is claimed
  about a process; that path remains outside the enforcement boundary.
- **An invalid PID is not an absent one.** `_settle` requires the refusal record to
  contain no `pid` key at all. A record carrying a null, string, boolean, zero,
  negative or out-of-range PID names a process the controller cannot verify, which is
  contradiction rather than absence, and the instance stays `uncertain`.

The controls are synthetic and use the real launcher against a real temporary
registry. One proves that a pre-spawn refusal is recorded for the attempt that spent
the ticket, and that the ticket is then spent. One proves that a rejected replay
creates no record where none existed. One proves that a refusal cannot replace an
existing receipt. The end-to-end control lets the legitimate invocation spawn a
surviving synthetic child, time out waiting for readiness and leave a receipt naming
that child's PID; the replay is refused, the receipt is byte-identical afterwards,
and settling that surviving record with a nonzero exit records `uncertain` with the
PID and refuses release. A further control covers six invalid-PID shapes.

Running these against the reviewed rule is what makes them regressions: publishing a
refusal without redemption fails the no-record replay control, allowing the write to
replace a file fails the surviving-receipt control, both together fail both replay
controls, and restoring `pid is None` as the absence test fails all six invalid-PID
subtests. No new emulator experiment, architectural change or unrelated cleanup is
included; the native lifecycle evidence, the Ubuntu fixture correction, the Windows
`delayed-ack` disposition and the CodeQL analysis are unchanged.
