# Concurrent emulator laboratory 004: operational adoption and native requalification

Operational adoption of the corrected ownership infrastructure integrated as PR
#269, native requalification of concurrent operation against it, and the two
operational defects that adoption exposed. The normative policy is
[emulator resource ownership](emulator-resource-ownership.md); this report records
what was measured on this host, what was corrected, and what remains deferred.

Campaign `concurrent-lab-004`. Branch `freebuff/concurrent-emulator-004`. Base
commit `cdca13d` (the merge of PR #269). Worktree
`.worktrees/concurrent-emulator-laboratory-004`.

## 1. Result

| Area | State |
| --- | --- |
| Specification, reports 001–003 and agent instructions read | complete |
| Phase A read-only adoption inventory | complete |
| Transition procedure for existing installations | written (§3) |
| Registry initialization, campaign, controller, reservation, observation, release | qualified, static and native |
| Independent agent without another campaign's credentials or worktree | qualified |
| Cross-reservation refusal controls | four static, one live |
| Phase B single-instance native lifecycle | complete |
| Phase C three instances, two controllers | complete |
| Phase C independent clocks and framebuffers | complete |
| Phase C guest file creation, verified from stopped images | complete |
| Phase C actual pointer input on a mouse-ready installation | raw motion and button verified by the guest driver's oracle; the higher-level `Pointer` wrapper was not exercised (caller defect, §6.5) |
| Phase C bidirectional serial between two stations | **deferred**, no qualified station pair outside another campaign's stations (§7.1) |
| Demonstrated operational defects corrected | two code defects (§5); two independent-review correction rounds of documentation, evidence and publication hygiene (§11, §12) |
| Baseline resealing | proposal only, not performed (§7.3) |
| Phase D desktop arrangement utility | requirements note only, not implemented |
| Hosted CI polled or anything merged | none |

Two defects were demonstrated by using the infrastructure as documented, and both
are corrected with regressions. They are independent: the first stops a launch
outright when the operator relies on the documented default registry, and the
second degrades concurrent launches by aborting a readiness wait that should have
been retried.

## 2. Phase A: adoption inventory

Read-only. No emulator process was running, and the registry held no live lease, at
inventory time.

### 2.1 Registry deployments

| Deployment | Schema | Contents | Role |
| --- | --- | --- | --- |
| The default registry (`<home>\deskmate-lab\registry`) | 2 | one campaign (`fr07c-express-catalogue`), one controller, 0 reservations, 0 leases, 11 release records, 0 takeovers, `max_concurrent_instances = 3` | the default and the only registry an agent reaches without `--registry` |
| An explicitly named legacy registry (`<lab root>\lab-registry`) | 1 | `concurrent-lab-001-a`, `concurrent-lab-001-b`, 0 reservations, 0 leases, 3 releases | a legacy registry from report 001, not the default |

Host-specific locators in this section are role placeholders: the concrete registry,
build, runtime, asset and baseline paths belong to the private inventory and stay
outside Git (§12.3). The counts, schema versions and contents above are as observed.

The legacy document is not a second live registry: nothing reaches it without an
explicit `--registry`, and its schema is one revision behind. It is recorded here
and left untouched; consolidating or retiring it is an operator decision, because
retiring it would discard the only record of the 001 run that still exists on this
host.

The default registry's release history is itself the first defect report: its
earliest release reason reads *"launch raised TypeError building the launcher
command (default registry is None) before any subprocess started; no launch receipt
was written, no process references this machine directory and port 8786 has no
listener; attested stopped"*. An Express Publisher campaign hit the defect before
this campaign began and worked around it with an operator attestation.

### 2.2 Installations and launcher resolution

| Item | Observed |
| --- | --- |
| Emulator executable | `<lab root>\builds\86box-automation\src\86Box.exe` (launcher default) |
| Second build | `<lab root>\builds\86box-automation-idq` (input-delivery research build) |
| Runtime | `<MSYS2 root>\ucrt64\bin` |
| Asset path | `<program data>\86Box\assets` |
| Installed wheel | `deskmate-formats 0.1.0.dev0` in the Python 3.13 site-packages |
| Installed launcher | `deskmate_formats.lab.launcher`, SHA-256 `cc8699da72bcdfd9…`, **byte-identical** to the campaign head |
| Entry point | `deskmate-lab` resolves, and `deskmate-lab launcher` reports module, file and digest |

Installed-wheel and checkout operation were both exercised: the entry point from
site-packages, and `python -m deskmate_formats.lab.cli` with `PYTHONPATH` pointing
at the campaign worktree. All six lab modules are byte-identical between the two,
so the qualification is not silently measuring a stale install.

### 2.3 Machines and baselines

189 machine directories carry an `86box.cfg`. Nine entries sit under
`<lab root>\baselines`, of which two are the sealed RSX DOS 5 images
(`rsx-dos5-as-installed-20261104`, `rsx-dos5-pristine-20261104`), six are
application-library baselines, and one is a `.partial-incomplete` directory.

The two sealed baselines differ in a way that matters to adoption:

- `rsx-dos5-pristine-20261104/86box.cfg` is single-BOM UTF-8 and **is** launcher-
  readable;
- `rsx-dos5-as-installed-20261104/86box.cfg` carries a doubly encoded BOM and is
  refused by the launcher with `MissingSectionHeaderError`, as report 001 recorded.
  It stays unreadable until the baseline is resealed in a separately reviewed
  change (§7.3).

All qualification work used disposable copies of the *pristine* baseline and left
both sealed baselines untouched.

### 2.4 Mouse readiness

Every sampled machine configuration declares a mouse device (`mouse_type = ps2`, or
`msserial` on the Express Publisher machine), so the emulated hardware side is
present. Guest readiness is the deficient half:

- the sealed DOS 5 baseline boots to `C:\>` with no driver loaded;
- the documented mouse-ready machine `graphical-input-001` also boots to `C:\>`
  with `MOUSE.COM` on disk but not loaded — `MDIAG` refused with
  `MDIAG: no mouse driver installed (INT 33h absent)`;
- this is the same deficiency Telecom 006 recorded for its campaign clones, and its
  repair (load the driver, then run `MDIAG`) works: on a disposable copy the driver
  loaded from `C:\DOS\MOUSE` and `MDIAG` published a live sample at `0x82be`.

A configuration that declares a mouse is therefore **not** a mouse-ready
installation. Readiness has to be established per clone, at boot, by observation.

### 2.5 Serial capability

Only three machine directories declare an automation serial backend
(`rsx-corkboard-messages-20261123`, `rsx-oem-apps-20261122`,
`rsx-oem-verify-20261122`), and none of them is a DeskMate Telecom-configured
station. The Telecom campaigns' stations are campaign-owned directories and images
that this campaign must not displace. That is the concrete reason the
bidirectional-serial leg is deferred rather than attempted (§7.1).

### 2.6 Writable media, configuration normalization, capacity

- Machine directories hold their own disk image through a **relative**
  `hdd_01_fn`, so a copied directory is self-contained. An absolute path in a
  configuration is refused by the launcher unless the reservation declares it.
- The launcher normalises two host-input preferences (`kbd_req_capture = 0`,
  `mouse_input_mode_initial = 0`) and writes `86box.cfg.before` beside the run
  directory. A machine must therefore be writable and outside the repository.
- A clone must lose `baseline-manifest.json` (the launcher refuses a sealed
  directory) and must not carry a stale `automation.token` (the launcher refuses to
  start beside one rather than guessing about the previous process).
- Configuration carries a host-specific `host_cpu` and a per-instance `uuid`.
  Neither needs rewriting for a clone to boot, but neither is a portable identity;
  a resealed or distributed baseline should normalise both.
- Host: 6 logical CPUs, 8 GB physical, 104 GB free on the fixed drive, registry limit
  of 3 concurrent instances, and one free-physical figure whose unit is unresolved
  (§2.6.1). Report 001's per-instance working set (~217 MB) remains the only measured
  figure; this campaign did not re-measure capacity.

#### 2.6.1 The free-physical figure does not reconcile with its recorded unit

The inventory recorded one free-physical figure, published here as "~2.6 GB" and in the
sanitized receipt under a key that asserted bytes: `2609892`. The two cannot both be
right, and 2 609 892 bytes is 2.5 MiB. The original measurement was **not retained** —
Phase A's inventory commands were run ad hoc, were not written to a preserved log, and
this campaign's private evidence directory was created afterwards — so the unit is
inferred from consistency and is recorded as unresolved rather than converted:

| Reading | Value | Consistent with the rest of the evidence |
| --- | --- | --- |
| bytes, as the key asserted | 2 609 892 B = 2.49 MiB | no: the host has 8 GB and report 001 measured ~1 946 MiB free before a three-instance run |
| kilobytes, the unit Windows' `FreePhysicalMemory` reports | 2 548.7 MiB = 2.67 GB decimal | yes: the same order as the "~2.6 GB" written here, and plausible for an idle host shortly after that run |

The raw number is preserved unchanged, the report no longer asserts a unit it cannot
support, and no capacity claim uses the value. §7.4 already records that this campaign
did not re-measure capacity, so nothing else here depends on it.

### 2.7 Active campaigns

No emulator process was running and the registry held no lease, so three instances
were available. Two campaigns had written private evidence within the preceding
hour (Telecom 007 and the Express Publisher catalogue campaign); both were treated
as potentially resumable, and neither was displaced: every reservation in this
campaign used its own disposable machine copies and its own ports, and no shared
machine directory, token, evidence directory or port was touched.

## 3. Transition procedure

How to move an existing installation onto registry-managed operation without
disturbing an active campaign. This is the procedure this campaign followed.

1. **Read the registry you are about to join.** `deskmate-lab list --private` with
   the explicit `--registry` you intend to use. If it reports a reservation or a
   lease, stop and coordinate; an expired lease is not permission.
2. **Transition at a launch boundary, not mid-run.** A machine may only be adopted
   while it is stopped. The specification describes adopting a *running* emulator
   by reserving its resources and recording its identity, but the CLI exposes no
   adoption command, so in practice a running instance is left alone until its owner
   stops it. That is a procedure limitation, recorded rather than worked around by
   guessing at another campaign's process.
3. **Take a disposable copy.** Copy the machine directory (and its relative image)
   into campaign-owned private storage, make it writable, remove
   `baseline-manifest.json`, and remove a stale `automation.token`. Never edit a
   sealed baseline and never launch inside a checkout.
4. **Register the campaign once**, with the provider, branch, worktree, purpose and
   the **full 40-character** base commit. A short SHA is refused with
   `expected a full base commit`.
5. **Create one controller per conversation** and keep its token file outside Git.
   The token is written once and never printed; every mutating command names the
   campaign, controller and token file.
6. **Reserve the whole session at once** — every station plus any relay endpoint —
   so a campaign cannot obtain one station and fail to obtain the other.
7. **Launch, observe, shut down, verify, release.** Release only after the recorded
   process is positively gone, and read the recorded state first: `failed` is
   releasable as recorded, `uncertain` is not. An `uncertain` instance keeps every
   lease and is **retained and escalated to the operator**, not resolved by the agent:
   when positive process evidence cannot be established, holding the reservation is
   the correct outcome. `--attest-stopped` exists in the command surface and records an
   **operator** attestation; only the operator may authorise using it, and §12.1 gives
   what that requires. It is not a response to contention, to a port with no listener
   or to an inconclusive observation.
8. **Leave the legacy path as a legacy path.** `tools/86box_launch.py` without
   `--lab-*` is documented as outside the enforcement boundary; an installation
   moved to the registry should stop using it for campaign work.

Two practical notes for a shared host: staggering two cold launches by a second or
two avoids a transient `lab registry is busy` refusal (§5.2), and a launch refusal
recorded as `failed` is releasable as recorded, while `uncertain` is not. That
distinction matters more than the refusal's name: registry contention that expires
inside ticket redemption publishes no receipt and leaves the instance `uncertain`,
so the same `lab registry is busy` message can settle either way. §5.2 and §11 give
the two paths, and an `uncertain` instance is retained and escalated — contention is
never itself a reason to attest (§12.1).

## 4. Phase B: operational verification

### 4.1 Static lifecycle

Disposable registry under the campaign's private evidence directory, disposable
clones of the pristine baseline, campaign `concurrent-lab-004` and an independent
second campaign `concurrent-lab-004-indep` with its own controller and token.

| Step | Result |
| --- | --- |
| `init` | created a private registry (current-user-only, outside Git) |
| `register` | campaign recorded with the full base commit |
| `controller create` | token written only to the caller's private file |
| `reserve` (two instances + `relay:8810`) | 12 resources leased as one unit |
| `list` | sanitised projection: hashed resource identities, no paths or tokens |
| `list --private`, `status`, `diagnose` | private locators and per-instance state |
| release by the other campaign | `OwnershipError: only the recorded controller may release this reservation` |
| renew by the other campaign | `OwnershipError: only the recorded controller may renew this reservation` |
| reserve the same machine as the other campaign | `LeaseConflict`, naming machine, config and token |
| recover a live port as the other campaign | `ResourceError: lease has not expired` |
| owner still holding after all four | two instances still `reserved` |
| verified release | 12 resources returned, 0 reservations, 0 leases |

The independent campaign used the installed entry point and its own token file, and
never read this campaign's worktree or credentials. It could observe the sanitised
listing and was refused every mutation against the live reservation, which is the
documented boundary.

### 4.2 Native lifecycle, one instance

Run through the CLI **without** `--registry`, so the operator default supplied by
`DESKMATE_LAB_REGISTRY` is the path exercised.

| Observation | Result |
| --- | --- |
| Launch | `ready`, port 8781, PID recorded from the spawn receipt |
| Start state | held at 0 ms, not paused, quantum 1 ms |
| Emulated clock | advanced to 45 000 ms to boot, then a requested 4 000 ms delta applied exactly |
| Framebuffer | 720×400 PNG, digest differs before and after the guest command |
| Guest file | `ECHO PROBE-004-B > PROBE.TXT` then `DIR PROBE.TXT` at `C:\>` |
| Stopped-image verification | marker present in the stopped image bytes; image SHA-256 changed |
| Shutdown | instance's own `quit` over its own socket, verdict `not-found` |
| Release | 6 resources, process `not-found`, descendants `unknown` |
| Final | 0 reservations, 0 leases, 0 emulator processes |

## 5. Demonstrated operational defects

### 5.1 The default registry was not resolved for the launcher command

`launch.launch()` authenticated against the resolved default registry and then built
the launcher command from `Path(registry_dir)`. With no `--registry` and no explicit
argument, `registry_dir` was `None`, so the command construction raised `TypeError`
**after** the instance had been marked `starting` and its launch ticket stored.

Reproduced in an isolated registry: exit 1 with a traceback rather than the CLI's
exit-2 diagnostic, the instance left `starting` with no process, six leases held,
and `release` refused with *"starting without a recorded process identity; verify
the process before releasing"*. The only way out is an operator attestation — which
is exactly what the Express Publisher campaign had recorded.

Corrected by resolving the default once, at the top of `launch()`. Regression:
`test_launch_resolves_the_default_registry_for_the_launcher_command` asserts the
resolved directory reaches the launcher argument and that the instance is not left
`starting`.

### 5.2 A transient transport timeout aborted the readiness wait

Three instances were launched concurrently from three controller processes. Two
emulators spawned, bound their ports and were running and held, yet their launcher
receipts read `startup_failed` with `error: timed out`, and their instances settled
`uncertain`. The window title was present and the automation socket answered
immediately afterwards.

The cause is the readiness loop's retry list: a `socket.timeout` from the
three-second client bound is a `TimeoutError`, which was not retried, so one slow
reply ended the whole wait even though the emulator was healthy. Under a single
launch the bound is not reached; under three concurrent cold starts on this host it
is.

Corrected by retrying transient transport failures (`ConnectionError`,
`FileNotFoundError`, `ProtocolError`, `TimeoutError`) until the readiness deadline.
The deadline, the process-exit check and every other failure still end the wait, so
a genuinely broken launch is unchanged. Regression:
`test_readiness_retries_a_transient_transport_timeout` drives one transient timeout
and asserts the launch reaches `ready`.

The same experiment exposed a third, unfixed condition: with three launches started
in the same instant, one was refused with `lab registry is busy` because the
launcher's registry acquisition wait (5 s) expired. In that observation the wait
expired **after** the attempt had redeemed its ticket, so the launcher published a
positive pre-spawn refusal and the instance settled `failed`, releasable as recorded.
That is one of two paths, not the general rule: contention that expires **inside**
`redeem()` leaves no receipt at all, because the launcher cannot know whether
another invocation spent the ticket, and the instance then settles `uncertain` with
its release blocked. The refusal is safe in both forms; it is documented as an
operational characteristic (stagger cold launches) rather than changed here, and
§11 records the review correction to the earlier over-generalized wording.

## 6. Phase C: native requalification

### 6.1 Stations and controllers

| Station | Campaign | Controller | Port | Base |
| --- | --- | --- | --- | --- |
| `a1` | `concurrent-lab-004` | `ctl-bf8f4e56a59e` | 8791 | pristine clone c1 |
| `a2` | `concurrent-lab-004` | `ctl-bf8f4e56a59e` | 8792 | pristine clone c2 |
| `b1` | `concurrent-lab-004-indep` | `ctl-ec83899be7ea` | 8793 | pristine clone c3 |

Campaign A's two stations and a `relay:8820` endpoint were reserved as one unit of
12 resources; campaign B's third guest as 6.

### 6.2 Concurrent operation

| Observation | Result |
| --- | --- |
| Simultaneous cold launches | 3 processes; 2 readiness timeouts before §5.2's correction, 1 `lab registry is busy` refusal; **after** the correction the same pattern did not recur for the two live stations, which launched and held normally |
| Recovery of `uncertain` stations | authenticated `shutdown` over each station's own socket, verdict `not-found`, then ordinary release; no kill, no attestation |
| Recovery of the `failed` station | released as recorded, without attestation; this contention expired after ticket redemption, which is why a refusal receipt existed (§11) |
| Independent clocks | requested 3 000 / 6 000 / 9 000 ms applied exactly; totals 54 052 / 57 052 / 60 052 ms |
| Independent framebuffers | first-frame digests coincide (all three at the same DOS boot screen); post-command digests differ across all three |
| Guest files | `PROBE-C-A1`, `PROBE-C-A2`, `PROBE-C-B1` created in-guest |
| Stopped-image verification | all three markers present; three distinct image SHA-256 values |
| Cross-reservation control while live | B's release of A's reservation refused with `OwnershipError`; both A stations still `running` |
| A releases while B runs | 12 resources returned, both stations `not-found`; B still `running` |
| B shutdown and release | 6 resources returned, station `not-found` |
| Final reconciliation | 0 reservations, 0 active instances, 0 emulator processes |

The first-frame digests agreeing is expected and is reported as it is: three clones
of one baseline at the same emulated time show one boot screen. It is the
post-command digests and the distinct stopped images that show the three guests are
independent.

### 6.3 Pointer input

On a disposable copy of `graphical-input-001`, after loading `C:\DOS\MOUSE` and
running `MDIAG` in-guest, the guest driver's own oracle published a live sample at
`0x82be`, then:

| Input | Oracle observation |
| --- | --- |
| start | `x 320, y 96`, buttons 0, ticks 41 |
| `mouse(48, 0)` | `x 408, y 96`, ticks 48 |
| `mouse(0, 32)` | `x 408, y 128`, ticks 56 |
| `mouse(0, 0, buttons=1)` | buttons 1, presses 1, ticks 64 |
| `mouse(0, 0, buttons=0)` | buttons 0, releases 1, ticks 71 |

That is actual pointer input accepted by a mouse-ready guest and confirmed by the
guest, not by host input or window focus. The higher-level `Pointer` wrapper was not
exercised: the driver script read `home()`'s dictionary return as a receipt object,
so the attempt ended in an `AttributeError` before any gesture. That is recorded as
a caller defect in the receipt, not as a facility finding, and it leaves the
wrapper's menu/click recipes unqualified by this campaign.

## 7. Deferred and unqualified

1. **Bidirectional serial between two stations: deferred.** No DeskMate
   Telecom-configured station pair exists outside campaign-owned directories, and
   the three machine directories that declare an automation serial backend are not
   Telecom setups. Completing this needs either its own qualified pair built from
   the [Telecom runbook](deskmate-telecom-runbook.md) or coordination with the
   Telecom campaign for a read-only copy of its stations. Neither was done here,
   because both would displace or depend on another campaign.
2. **`Pointer` wrapper recipes** (menu drag, save-as, click verification) are not
   requalified by this campaign (§6.3).
3. **Baseline resealing: proposal only.** `rsx-dos5-as-installed-20261104` remains
   refused by the launcher because of its doubly encoded configuration BOM. The
   proposed repair is a separately reviewed change that re-encodes the
   configuration, normalises `host_cpu` and `uuid`, records the original file's
   SHA-256, and re-qualifies the baseline's cold boot — not a normalisation applied
   during a campaign.
4. **Capacity was not re-measured**; the corrected build was only observed with up
   to three held instances, and the report 001 figures stand.
5. **Security isolation is not claimed** between processes sharing one Windows
   account, as the specification states.
6. **No adoption command exists** for a running emulator (§3 step 2).

## 8. Phase D: desktop arrangement utility

Recorded as a separate future work item in the [preliminary requirements
note](desktop-arrangement-utility-requirements.md). It is not implemented, and this
campaign makes no claim about it beyond the requirements it lists.

## 9. Checks

Focused portable tests for the laboratory modules, Ruff on the changed files, REUSE
compliance, and the repository audit, all passing except one pre-existing flake. The
suite has two checkpoints and they are not interchangeable: **113** at this campaign's
own checkpoint (111 before its two launch regressions), which is the figure in the
completion receipt, and **115** at the corrected checkpoint after the two synthetic
contention controls of §11, which is the one a reviewer reproduces.

That flake is `test_non_atomic_check_then_create_lets_several_controllers_win`, the
mutation control that asserts a deliberately racy check-then-create produces more
than one winner. It failed once in a full loaded run with exactly one winner and
passed three times in isolation immediately afterwards; the same suite passed fully
earlier in this campaign. It exercises the synthetic defective implementation, not
the lab package, and no assertion was relaxed. It is recorded here as a load-
sensitive control rather than repaired under this campaign's scope.

No hosted CI was polled and nothing was merged.

## 10. Files

| Path | Purpose |
| --- | --- |
| `src/deskmate_formats/lab/launch.py` | default-registry resolution (§5.1) |
| `src/deskmate_formats/lab/launcher.py` | readiness retry list (§5.2) |
| `tests/portable/test_lab_cli.py` | two regressions and two review controls (§11) |
| [emulator-resource-ownership.md](emulator-resource-ownership.md) | transition procedure and correction record |
| [graphical-automation-runbook.md](graphical-automation-runbook.md) | preflight: read the recorded state, retain and escalate |
| [desktop-arrangement-utility-requirements.md](desktop-arrangement-utility-requirements.md) | Phase D note |
| [evidence/…/operational-receipts.json](../evidence/concurrent-emulator-lab-004/operational-receipts.json) | sanitized receipts |

## 11. Review correction (2026-12-02)

An independent review of this report's pull request found one substantive
documentation defect: §5.2 and the resource ownership specification generalized the
campaign's single `lab registry is busy` observation into "a refused registry
acquisition is a positive pre-spawn refusal, recorded as `failed`, releasable without
an attestation". That holds only for the path this campaign happened to take.

The launcher redeems its one-shot ticket before it validates the machine
configuration, and every registry access it performs waits for the registry's writer
lock. Contention can therefore expire on either side of redemption:

| Contention point | Evidence published | Instance | Release |
| --- | --- | --- | --- |
| inside `redeem()` — `verify_instance` or `consume_launch_ticket` | none: `redeemed` is still false, so the launcher's refusal region is never entered, and it must not publish a refusal it cannot attribute | `uncertain` | blocked; `shutdown` refuses because no process identity was recorded. The reservation is retained and escalated to the operator, who may authorise an exceptional attestation — never the agent on its own (§12.1) |
| after redemption — `declared_media` and the remaining pre-spawn checks | `refused-before-spawn` carrying the attempt's ticket digest | `failed` | ordinary release as recorded, no attestation |

The campaign's observation is the second row: its receipt for station `b1` carries
`"error": "RegistryBusy: lab registry is busy"`, and only a redeemed attempt may
write that record. The first row is unreceipted by design, not by omission —
publishing a refusal for a launch whose ticket another invocation may have spent
would assert that no emulator exists while one might.

No production behaviour was changed: the guidance was wrong, not the safeguard. Two
synthetic controls drive both paths through the real controller and launcher code
with only `subprocess.run` replaced, and assert the receipt, the settlement and the
release outcome of each:

- `test_registry_contention_before_redemption_leaves_no_refusal_receipt`;
- `test_registry_contention_after_redemption_publishes_a_refusal`.

Neither control launches an emulator, and neither weakens an ownership, release or
recovery check: the first asserts that release is refused without attestation, that
`shutdown` refuses for want of a recorded process, and that the attestation is
recorded as an attestation rather than as verification. That last assertion is about
the recording path: it demonstrates the mechanism and confers no authority to use it
(§12.1).

## 12. Second review correction (2026-12-04)

A second independent review of PR #276 at head `094c5f5` held the change for three
corrections and one label. All four are documentation, evidence and publication
hygiene: no production behaviour, ownership check, release check or recovery check was
changed, no control was removed, and the Phase B and Phase C measurements stand as
recorded.

### 12.1 Attestation is a mechanism, not an agent's authority

§3 previously sent an agent whose instance could not be established "either way" to
`--attest-stopped` after checking the machine directory and port. That reads as
permission, and it is not what [AGENTS.md](../../AGENTS.md) grants. The standing
requirements are that an uncertain launch **keeps its resources** until its process is
positively verified gone, that uncertain ownership requires investigation rather than
reclamation, and that an `uncertain` diagnostic means stop because the observations are
insufficient.

The flag itself is unchanged and stays: `resources.Registry.release` accepts
`attest_stopped`, records `attested-stopped` instead of a process verdict and sets
`attested: true`, and its own command help calls it *an operator attestation*. Test
coverage of that recording path is not authority to use it. A producing agent that
meets an `uncertain` instance therefore:

1. **retains** the reservation — every lease, its capacity slot, and its block on
   release, per-resource release, recovery and exclusive-host acquisition;
2. **records** what it observed and what each observation does *not* prove, in the
   campaign's own evidence;
3. **escalates** to the operator with the instance, the interval and what would settle
   the question, and leaves the decision there.

An attestation is an exception the operator grants for a named instance, and it needs
all of: explicit operator authorisation for that instance and that release; the
observations written down; disclosure of the remaining uncertainty, so the release
record and this report say the process was attested rather than verified and no later
reader takes it as proof that no emulator existed; and no reuse of the released
machine directory or port until the operator accepts that risk.

None of the following is sufficient on its own, and none of them is a reason to attest:
that the registry reported contention, that the port has no listener, that the machine
directory shows no recent write, that the controller exited, or that a timeout elapsed.
A dead listener is not a dead process.

This round changed only the corpus: §3, §5.2, §11 and §12.1 here,
[emulator-resource-ownership.md](emulator-resource-ownership.md) §10.1, §13 and §13.1,
the runbook preflight, the sanitized receipts and the PR description. This campaign used
no attestation: its `uncertain` stations were recovered by an authenticated `shutdown`
over each station's own socket (§6.2), which is positive evidence, and its refusal was
the receipted path. The mechanism is exercised only by the synthetic controls, which
assert that a release is *recorded* as an attestation.

### 12.2 The free-physical figure does not reconcile with its recorded unit

§2.6 said "~2.6 GB free physical at inventory"; the sanitized receipt published
`free_physical_bytes_at_inventory: 2609892`, which is 2.5 MiB — three orders of
magnitude apart. §2.6.1 records the attempt to recover the original measurement, the
two readings, and why the unit is recorded as unresolved rather than assumed: the
inventory commands were not logged and the campaign's private evidence directory was
created afterwards. The raw number is preserved unchanged, the receipt now carries the
raw value with its ambiguity instead of a unit it cannot support, and no capacity
conclusion rests on it.

### 12.3 Host locators are no longer published

§2 listed the host's private registry directories, emulator build paths, runtime path,
asset path and baseline root in full. The standing publication rules keep private
locators outside Git, so they are replaced by role placeholders (`<home>`,
`<lab root>`, `<MSYS2 root>`, `<program data>`) and the concrete paths remain in the
private inventory. Every count, schema version and content statement in those rows is
unchanged, and no other document in this repository published those paths.

### 12.4 The two test checkpoints are labelled

113 portable laboratory tests is this campaign's own checkpoint — 111 before its two
launch regressions — and stays the figure in the completion receipt. 115 is the
corrected checkpoint after the two contention controls of §11. §9, the sanitized
receipt and the PR description now name both instead of letting one number stand for
both.

### 12.5 What this round did not do

No native experiment was repeated, no laboratory resource was released, no sealed
baseline was modified and no infrastructure scope was added. The concurrency
qualification, the two launcher corrections and both review rounds' synthetic controls
are unchanged. The branch is reconciled with `origin/main` at `bd0198b`, with no
further main commits pending at this correction head; hosted CI remains the reviewer's
to run and nothing was merged.

