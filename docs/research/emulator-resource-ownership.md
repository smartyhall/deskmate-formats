# Concurrent emulator resource ownership

This specification defines how several independent agent conversations and research
campaigns share the laboratory's 86Box facility. It is normative for any agent that
starts, drives, captures from, or stops an emulator on the shared Windows host.

Status: implemented and synthetically qualified; see the
[qualification report](concurrent-emulator-laboratory-001.md) for measured evidence
and remaining limitations. The implementation is
`deskmate_formats.lab.resources`, the command line is `deskmate-lab`
(`deskmate_formats.lab.cli`), and the launcher integration is
`deskmate_formats.lab.launch` around `tools/86box_launch.py`.

## 1. The facility is shared; the resources are not

The operator authorized concurrent emulator use. Exclusivity therefore belongs to
*individual resources*, not to the emulator facility:

- multiple campaigns may operate **different** emulator instances at the same time;
- an existing `86Box.exe` process is **not** a reason to refuse an otherwise
  independent launch;
- but one writable machine directory, one automation port, one automation token and
  one emulator process belong to exactly **one** campaign;
- a quiet-host measurement that needs uncontended host timing takes a separate
  **exclusive host reservation**, and nothing else may run then.

Two corollaries follow, and both are deliberate:

- a free TCP port is **not** proof that the associated machine directory, token and
  evidence directory are unowned, and an owned port is not proof that the whole
  resource set is busy;
- an expired lease is **not** permission to take over. The previous owner may simply
  be unreachable from this process while its emulator keeps writing a disk image.

## 2. Resource kinds and modes

A resource is named `kind:value`. The kind fixes the mode, so a caller cannot declare
a writable directory "shared" to bypass the lock.

| kind | mode | identity | what it owns |
| --- | --- | --- | --- |
| `machine` | exclusive | canonical path | a writable machine directory |
| `disk` | exclusive | canonical path | a writable disk or floppy image |
| `config` | exclusive | canonical path | a per-instance `86box.cfg` |
| `token` | exclusive | canonical path | an instance's `automation.token` |
| `evidence` | exclusive | canonical path | a private evidence directory |
| `port` | exclusive | canonical port | an automation TCP port (loopback) |
| `relay` | exclusive | canonical port | a campaign-owned serial relay endpoint |
| `pid` | exclusive | process number | an explicitly assigned process identity |
| `host` | exclusive | host label | an exclusive host reservation |
| `on-host` | shared | host label | this campaign is running on the host |
| `exe` | shared | canonical path | a qualified emulator executable |
| `rom` | shared | canonical path | a ROM set or runtime library |
| `baseline` | shared | canonical path | a sealed baseline machine image |
| `media` | shared | canonical path | original installation media (read-only) |

Conflict rule: an exclusive claim conflicts with **any** other claim; a shared claim
conflicts with an exclusive one. Two campaigns that both declare a resource read-only
do not conflict, which is the point of a shared kind. A claim held by the same
controller is a re-entrant refresh, not a second owner.

`host` and `on-host` share one identity (`host:<label>`). An instance reservation
declares `on-host` once, as shared participation; a quiet-host experiment declares
`host`, as an exclusive claim. The ordinary exclusive-versus-shared rule then makes
the two mutually exclusive without a special case, while any number of ordinary
campaigns can hold `on-host` at once.

## 3. Canonical identities

Two spellings of one resource must collide, or two campaigns can each hold "the
same" directory. Identity is therefore computed, never taken from the caller's text.

Paths are resolved to the real path, expanded from Windows 8.3 short names,
case-folded and stripped of trailing separators. Accepted aliases include forward
versus backward separators, mixed case, trailing separators and `.`, `..` segments,
junctions and symlinks, the `\\?\` extended-length and `\\.\` device prefixes, and
short names such as `PROGRA~1`. A **relative path is refused**, not resolved: two
controllers run in different directories, so resolving one would make the same
argument name different resources.

Ports accept `8765`, `:8765`, `127.0.0.1:8765`, `localhost:8765`, `[::1]:8765`,
`tcp:127.0.0.1:8765` and `tcp://localhost:8765`, and all of them are one identity,
because a wildcard bind and a loopback bind on one host cannot coexist. A
non-loopback host is refused: the automation socket is a loopback facility, and
accepting a remote spelling would silently widen the campaign's data boundary.

Path identities do not include the kind. `baseline:C:\x` and `machine:C:\x` resolve to
the same identity, so a read-only declaration and a mutable lease cannot both be held
for one directory.

## 4. The registry

The registry is one private JSON document in an operator-configurable directory
(`--registry`, or `DESKMATE_LAB_REGISTRY`; default `<home>/deskmate-lab/registry`).
It contains local paths and process identities and **must never be committed**.
`storage_directory` refuses a registry inside a Git working tree or on a non-fixed
drive, and creates it with a current-user-only DACL.

There is **no daemon, database server or running Supervisor**. Acquisition is:

1. take the registry's exclusive operating-system file lock (`writer.lock`);
2. read the document;
3. validate every identity, collect every conflict, check every bound;
4. write the whole reservation and its leases in one atomic replace;
5. release the lock.

This is why acquisition is atomic rather than check-then-create: the decision and the
write are in one critical section. There is exactly one lock and it is never nested,
so there is no acquisition order and therefore no deadlock; identities are still
sorted before the commit so a record never depends on argument order. A rejected
reservation writes nothing at all, so a failure cannot leave a partial hold behind.

A damaged or unsupported registry is **refused, not repaired**. It is never
overwritten, truncated or silently recreated.

## 5. Campaigns, controllers and capabilities

A **campaign** is the unit the governance rules already use: identifier, owner,
provider, branch, worktree and purpose.

A **controller** is one conversation or process lineage acting for a campaign. A CLI
invocation is a new process, so process identity cannot be the authority for a
multi-invocation workflow. `lab controller create` therefore issues a capability
token, stores only its SHA-256 digest, and writes the token once to a private file the
agent owns. Every mutating command presents `--campaign`, `--controller` and
`--token-file`. The token is never printed, logged, exported or committed, and a
stolen registry file does not yield a usable capability.

Authority is the token plus the recorded instance. The calling process's PID, creation
stamp and session are recorded for diagnosis only.

## 6. Reservations

A reservation is acquired as one unit and owns a set of leases. An instance
reservation derives, per instance: `machine`, `config`, `token`, `port` and
`evidence`, plus `on-host` once and `disk` when a writable image is named. A
telecommunications campaign reserves both stations in **one** reservation, so it can
never hold one station and fail to obtain the other.

An exclusive host reservation owns `host:<label>` and no instances.

Deployment limits, all enforced under the lock: 32 resources and 8 instances per
reservation, 128 reservations, 512 lease identities, 8 holders per identity, and a
configurable global limit on simultaneously active (reserved, starting or running)
instances. The global limit exists because the number of virtual CPUs does not
determine how many guests the host can carry; see the capacity section of the
[qualification report](concurrent-emulator-laboratory-001.md).

## 7. Lease states

| status | meaning | may be recovered? |
| --- | --- | --- |
| `live` | the lease has not expired | no |
| `stale` | expired, but the owner or one of its descendants is observed alive | no |
| `abandoned` | expired, the owner is positively gone, no descendant observed alive | yes, after the checks below |
| `uncertain` | expired, and whether the owner is alive cannot be determined | no |

`released` is recorded as a tombstone in the registry's release history rather than as
a temporary state.

A contract that has not expired is reported `live` **without** a process scan: the
observation changes nothing, and the scan is bounded but not free. Expired leases are
always sampled, and the observation, its scope and its enumeration completeness are
reported with the status.

Absence is only conclusive under a complete enumeration of a non-lossy scope. On
Windows the parent-chain scope never proves that a descendant has stopped, so
`descendants` is reported as `unknown` rather than as `stopped`, and recovery needs an
explicit confirmation instead of inheriting an inference the platform cannot make.

## 8. Recovery

Recovery is explicit, audited and never automatic. `lab recover --resource … --reason …`
refuses unless:

1. the caller is an authenticated, unrevoked controller and does not already own the
   resource;
2. the lease has expired;
3. the previous owner's process is **positively stopped** — `stopped`, `not-found` or
   `identity-mismatch`, never `unknown`;
4. no descendant is observed alive;
5. descendants are proven stopped, or `--confirm-descendants-stopped` states explicitly
   that the operator accepts an unobservable tree;
6. no emulator instance of the previous reservation is still running.

A successful recovery writes a durable takeover record (previous campaign, controller,
reservation, expiry, observed owner and descendant verdict, reason, whether descendants
were confirmed, and the new reservation) and transfers the lease to the recovering
campaign. **Recovery that leaves the resource unowned would only make it free for the
interrupted campaign's next accidental launch**, so the new owner always holds a
reservation of its own. Unrelated leases are never touched.

`lab diagnose` performs the same classification without mutating anything and names
the exact precondition that blocks recovery, so an interrupted campaign can be
resolved by a different agent without reading its conversation.

## 9. The residual race, and processes that do not participate

Cooperating controllers are serialised by the lease, which removes the race between
them. It cannot remove the race against a process that does not use the registry:

- a port probe is **advisory**; the emulator binds later, so a non-cooperating process
  can still win;
- a failed bind is that launch's failure alone and must never disturb another
  campaign's ownership;
- what proves a listener is *this* instance is the authenticated automation handshake
  with this instance's own token, not the fact that the port is open.

An emulator started outside the registry is not "unowned" in any proven sense. It can
be **adopted** without restarting it: reserve the resources it actually uses (machine,
config, token, port, evidence) and record its PID and creation stamp on the instance.
Adoption is allowed only when the operator has confirmed that the emulator belongs to
the adopting campaign; otherwise it is simply an unknown owner, and
`lab diagnose` will report the resources as leased by whichever campaign does hold
them, or as free if nothing does.

## 10. Using it

```console
# once per campaign
lab init
lab register my-campaign --owner "Freebuff" --provider freebuff \
    --branch freebuff/my-campaign --worktree C:/.../my-worktree --purpose "..."
lab controller create --campaign my-campaign --label "conversation" \
    --token-out C:/private/my-campaign.token

# per experiment: both stations, together
lab reserve --campaign my-campaign --controller ctl-… \
    --token-file C:/private/my-campaign.token --purpose "Paired test" \
    --evidence C:/private/evidence \
    --instance a=C:/lab/machine-a@8761 --instance b=C:/lab/machine-b@8762 \
    --resource relay:8800

lab launch --campaign my-campaign --controller ctl-… \
    --token-file C:/private/my-campaign.token --reservation res-… --instance a
lab status --reservation res-…
lab shutdown --campaign my-campaign --controller ctl-… \
    --token-file C:/private/my-campaign.token --reservation res-… --instance a
lab release --campaign my-campaign --controller ctl-… \
    --token-file C:/private/my-campaign.token --reservation res-… --reason "done"
```

`lab list` is a sanitized projection: campaign identities, purposes, ports and states,
with no machine paths, evidence directories or tokens. `lab list --private` and
`lab status` show the private locators, and `lab export` writes a sanitized receipt for
publication.

### 10.1 Transitioning an existing installation

An installation that predates the registry is moved onto it at a launch boundary,
not mid-run, and without touching anyone else's resources:

1. read the registry you intend to join (`lab list --private` with the explicit
   `--registry`); a reservation or a lease means coordinate, and an expired lease is
   not permission;
2. transition only a stopped machine — the CLI has **no adoption command**, so a
   running emulator stays its owner's until that owner stops it (the model in §9 is
   unchanged, only its command surface is limited);
3. copy the machine directory into campaign-owned private storage, make it
   writable, remove `baseline-manifest.json` and any stale `automation.token`;
4. register the campaign with the **full 40-character** base commit, provider,
   branch, worktree and purpose;
5. create one controller per conversation and keep its token file outside Git;
6. reserve every station of the session, plus any relay endpoint, in one
   reservation;
7. launch, observe, shut down, verify and release — read the instance's recorded
   state first, because the refusal that stopped it decides what may be released:
   `failed` is releasable as recorded, `uncertain` is not. An `uncertain` instance
   keeps every lease and is **retained and escalated to the operator**: holding the
   reservation is the correct outcome when its process cannot be positively verified
   gone, and no agent releases it on its own judgement. `--attest-stopped` exists in
   the command surface but records an **operator** attestation; §13.1 states what
   authorising one requires, and it is never the answer to contention, to a port with
   no listener or to an inconclusive observation;
8. stop using the token-free launcher path for campaign work: it remains supported
   and outside the enforcement boundary.

Two behaviours worth expecting on a shared host. Simultaneous cold launches can be
refused transiently with `lab registry is busy`; stagger them. That refusal is safe
in both of its forms, but what it records depends on where the registry acquisition
wait expired, so read `lab status` rather than assume: contention **inside
redemption** leaves no refusal receipt and the instance settles `uncertain` (release
blocked), while contention **after** a successful redemption is published as
`refused-before-spawn` and settles `failed` (releasable as recorded). An `uncertain`
instance is retained and escalated, never attested because contention occurred. §13
gives the distinction in full and §13.1 the authority to attest. Separately, a clone
that declares a mouse device is not thereby mouse-ready — load the guest driver and confirm it with `MDIAG` before relying on the
pointer.

## 11. What this is not

The lease is a coordination promise between cooperating agents, not a security
boundary, not an operating-system sandbox and not an authorization to use an emulator.
It does not schedule work, dispatch agents, discover capacity, choose a host, or
replace the campaign, publication or merge rules in [AGENTS.md](../../AGENTS.md). It
does not modify 86Box, and it does not weaken any Supervisor ownership or
execution-integrity contract; those remain separate and unchanged.

## 12. Review corrections (2026-12-02)

An independent review of the first qualification found eight defects. These are now
normative; the sections above describe the model, this section records what changed.

**Uncertainty is an ownership state, not an error.** An instance is `uncertain` when
a launch may have produced a process whose disposition or identity is not
established. `failed` means only that the launcher **recorded** a refusal before any
process existed, and only for the attempt that ordered it. A missing, truncated,
malformed, unreadable or foreign spawn receipt is never a refusal: the launcher writes
its receipt *after* `Popen`, so silence can hide a live emulator. The launcher
publishes `refused-before-spawn` from the region above `Popen`, and the controller
believes a receipt only when its reservation, instance, port and one-shot ticket
digest match the attempt it ordered; otherwise the instance is `uncertain`. That
record is authoritative only from the invocation that spent the attempt's ticket: the
launcher redeems before it does anything else ticketed, so a replayed command is
refused during redemption and writes nothing, and the record itself is written
exclusively so an existing receipt for the attempt is never replaced. `failed` also
requires the record to contain no `pid` key at all: a null, string, boolean, zero,
negative or out-of-range PID is an unverifiable claim about a process, not an absence
of one, and settles as `uncertain`.
`uncertain` retains every lease, consumes a capacity slot, and blocks release,
per-resource release, recovery and exclusive-host acquisition. Identity is recovered
from the launcher's spawn receipt, which is written immediately after `Popen` and
before the readiness wait; "the controller exited" is never evidence that an emulator
stopped.

**Authenticate before acting.** One `authenticate()` proves
`(campaign, controller, token)` and that the reservation belongs to them. It runs
before any emulator socket is opened and before any state change. A wrong campaign, a
wrong token or a revoked token must be refused without touching the instance.

**Holds belong to reservations.** A shared identity may hold once per reservation; an
exclusive identity conflicts with every other reservation, including another
reservation of the same campaign. Releasing one reservation never removes another's
hold, and `release --resource` refuses when the caller's own reservations are
ambiguous rather than choosing one.

**Commits are crash-atomic.** The registry is replaced, never truncated in place: the
complete new state is written to a sibling temporary file, flushed, fsynced, and
atomically renamed over the registry. A reader sees the whole previous state or the
whole committed state. The temporary file lives in the registry directory because a
rename across volumes is not atomic.

**The launcher is bound to one reservation, once.** The authenticated controller mints
a one-shot ticket, stores only its digest, and passes the ticket rather than the token.
The launcher proves every required resource is held by that exact reservation, requires
a matching unspent ticket, and spends it before spawning. A replayed command or a
second launch of an already-starting instance finds nothing to redeem. The launcher
without `--lab-*` arguments remains supported and is **outside the enforcement
boundary**; this coordinates cooperating campaigns and is not security isolation
between processes sharing one Windows account.

**Identity is as complete as it can be, and no more.** `localhost`, `127.0.0.1`,
`[::1]`, the computer name, its fully qualified name and the Windows `MachineGuid` are
one host identity. Writable paths that contain one another are refused, in the same
reservation and against other campaigns' live holds. Two names for one existing file
are refused by file index. The launcher refuses a configuration that references a
writable path outside the reserved machine directory unless the reservation declared
it. Explicitly **not** verifiable: hardlinks created after reservation, files a guest
writes that the configuration never names, and any cross-host identity claim. Fail
conservatively where a false negative would let two campaigns share a writable image.

**Probing binds loopback only.** A non-loopback or wildcard probe host is refused. A
wildcard listener is still detected; a listener bound only to another interface is
not, and 86Box binds loopback.

**The launcher ships in the package.** `deskmate_formats.lab.launcher` is the
implementation; `tools/86box_launch.py` is a compatibility entry point.
`deskmate-lab launcher` reports the resolved module file and digest, so an installed
wheel's ability to invoke the launcher is demonstrated rather than assumed.

## 13. Operational adoption corrections (2026-12-02)

Adoption by a real campaign found two further defects. Both are corrected, and the
sealed baselines were not modified; the measurements are in
[report 004](concurrent-emulator-laboratory-004.md).

**The default registry is resolved for every step of a launch.** Authentication
always used the resolved default, but the launcher command was built from the
raw argument, so a launch without `--registry` raised `TypeError` **after** the
instance was marked `starting`. The reservation then held six leases with no
process to verify and could be released only by an operator attestation. The
default is now resolved once, at the top of `launch()`, for the command and for
every later step.

**A transient transport failure does not end a readiness wait.** A readiness probe
under three concurrent cold launches can time out on its three-second bound while
the emulator is healthy and has simply not answered yet. That `TimeoutError` was
not retried, so the launch was recorded `startup_failed` and its instance
`uncertain` while the emulator was running and held. Transient transport failures
(`ConnectionError`, `FileNotFoundError`, `ProtocolError`, `TimeoutError`) are now
retried until the readiness deadline; the deadline, the process-exit check and
every other failure still end the wait.

**A refused registry acquisition is safe, but only one of its two paths is
receipted.** Three launches started in the same instant can exhaust the registry's
bounded acquisition wait (`lab registry is busy`). Both paths precede any process,
and neither loses a resource; they differ in what the controller can record:

| Registry contention | Refusal receipt | Instance | Release |
| --- | --- | --- | --- |
| inside `redeem()` — `verify_instance` or `consume_launch_ticket` — before the ticket is spent | none. The launcher cannot tell whether another invocation spent the ticket and is launching, so it publishes nothing | `uncertain` | blocked: no process identity exists, so `shutdown` refuses too. Retained and escalated to the operator, who may authorise an exceptional attestation (§13.1); never released on the agent's own judgement |
| after redemption — the media check and the rest of the pre-spawn region | `refused-before-spawn` carrying the attempt's ticket digest | `failed` | ordinary release as recorded, no attestation |

The earlier wording of this section generalized the second case to every busy
registry, which is wrong for the first. An independent review of PR #276 found the
over-generalization; it is corrected here and in the [report](concurrent-emulator-laboratory-004.md#11-review-correction-2026-12-02),
and both paths are now covered without an emulator by
`test_registry_contention_before_redemption_leaves_no_refusal_receipt` and
`test_registry_contention_after_redemption_publishes_a_refusal`. Operational guidance
depends on the recorded instance state and on positive process evidence, never on
the fact that contention occurred. Attestation is neither the response to a busy
registry nor an agent's response to an instance whose process cannot be verified: it
is an operator-authorised exception for one, and §13.1 is the rule.

### 13.1 `--attest-stopped` is a mechanism, not an agent's authority

The flag is implemented, and a portable control keeps its recording path from
regressing. Neither of those confers the authority to use it. The
[standing ownership requirements](../../AGENTS.md) are unchanged: an uncertain launch
keeps its resources until its process is positively verified gone, uncertain ownership
requires investigation rather than reclamation, and an `uncertain` diagnostic means
stop because the observations are insufficient.

The command help already calls the flag *an operator attestation*; this section makes
the consequence explicit. An agent that meets an `uncertain` instance retains the
reservation, records what it observed and what each observation does *not* prove, and
escalates to the operator. An attestation is an exception the operator grants for a
named instance, and it needs all four of:

- **explicit operator authorisation** for that instance and that release — not a general
  instruction to keep the laboratory tidy, and not an inference from the agent's own
  checks;
- **documented observations** of what was checked, and when;
- **disclosure of the remaining uncertainty**, so the release record and the campaign
  report say the process was attested rather than verified, and a later reader cannot
  take the release as proof that no emulator existed;
- **no reuse** of the released machine directory or port until the operator accepts
  that risk, because an attested release returns resources whose previous process was
  never observed to stop.

What is never sufficient: that the registry reported contention, that the port has no
listener, that the machine directory looks untouched, that the controller exited, or
that a timeout elapsed. A dead listener is not a dead process, and the synthetic
control is not an example to follow — it exists so the recording path cannot regress,
not so an agent can use it.

### 13.2 Installation provenance is checked before a launch

A correction is in force only when the code that runs contains it. PRs #279 and #281
each met the `registry_dir` defect that #276 fixed on a base commit that already
contained the fix, because the **installed** controller was byte-identical to the
revision before it. `lab-maintenance-001` confirmed that and found the installation
matched no single commit at all: two modules one merge behind, a third at a different
revision. A version string cannot show this and neither can one file.

`deskmate-lab preflight` reports one digest for every Python module in the installed
package, one installation digest over them (`package-tree-sha256-v1`), the
distribution's version, entry-point target and recorded wheel hash, and any
installation that precedes this one on the path. The whole package is the identity:
a launch also runs `observer.process_health` and `supervisor.process_tree`, and a
hand-kept list of laboratory modules reported a match while either was stale. With
`--source` it compares against a checkout; with `--expect` it compares against a named
digest. It also checks that the imported modules and the distribution metadata are one
installation, and treats an empty `sys.path` entry as the current directory when it
looks for a shadow.

An inventory alone is not a verification, and the report says so. `verdict` is
`verified` only when the imported package is the installed controller and a source tree
or expected digest was compared and matched. A run that imports a source tree gets
`checkout`: the tree can match itself while the installed controller beside it is
stale, so that verdict never qualifies the installation, and the report names the
installation the distribution metadata records alongside. `inventory-only` means the
installed controller was read and compared with nothing; `failed` means a check failed.
Exit `0` means every check passed, `3` that the installation is the problem, `2` an
ordinary refusal. Run the verification with the installed interpreter, from outside
the checkout and with `PYTHONPATH` unset (`python -I` ignores it), then require
`verdict: verified` and `origins.kind: installed`. It reads files only: no registry, no
reservation, no emulator, no network, so it can run before a campaign reserves
anything.

It is a check, not a gate. No reserve or launch path consults it, and making one refuse
a mismatched installation is a behaviour and authority change that needs its own
review. Run it before reserving, and record its `installation_digest` in the campaign
notes so a later reader can tell which controller took a reservation. The wheel hash is
recorded for provenance but is not the identity: the build is not bit-reproducible.

### 13.3 A campaign branch is attribution, so its case is not an identity

The registry refuses a branch that is not lowercase. That is right for an identifier
that becomes a path or is compared as an identity, and wrong for a branch: it is
stored as attribution text and printed by the sanitized listing. The real branch
`freebuff/format-FR01B-filer-writer-expansion` was refused as `invalid campaign
branch`, so PR #279 could not register a campaign, and the campaign's options were to
misreport its branch or invent an alias.

Mixed case is now admitted in the branch pattern only. Every other constraint is
unchanged, and the campaign, controller, instance-name and label patterns still refuse
uppercase, because two spellings of one identifier are a collision risk and a branch is
not an identifier. No historical or active branch is renamed to satisfy the rule.
