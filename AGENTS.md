# Standing research instructions

## Multi-agent campaign governance

Operator direction: 2026-11-25.

These standing instructions apply to every producing agent, including Codex,
Freebuff, delegated subagents and future providers, regardless of client or
execution mode. Read [the contribution and campaign protocol](CONTRIBUTING.md#agent-assisted-campaigns)
before starting. Historical provider-specific decisions remain in effect;
the general rules below supplement them, not expand their grants.

- Assign each writing campaign an owner, opaque campaign ID, base commit,
  dedicated provider-namespaced branch and a separate worktree or checkout.
  Operator naming convention (2026-11-29): use `chatgpt/<campaign>`,
  `codex/<campaign>`, `freebuff/<campaign>`, or `antigravity/<campaign>`;
  other providers use an explicitly identified, consistent provider prefix.
  Name agent-created worktree/checkout directories `chatgpt-<campaign>`,
  `codex-<campaign>`, `freebuff-<campaign>`, `antigravity-<campaign>`, or
  the corresponding other provider prefix. Prefer short, descriptive,
  lowercase hyphenated campaign slugs. When a provider offers multiple model
  families, an optional model slug may aid attribution (e.g.,
  `antigravity/opus46-instrumentation-review-001`); record actual observed
  model and effort separately in the usage receipt, not by inference from
  the name. Provider-managed directories or branches that cannot safely be
  named at creation may retain their generated names; use the convention for
  subsequent agent-created campaign branches and record actual branch/path
  privately with provider and campaign identity. Do not rename, move, or
  reset active or historical worktrees/branches solely to retrofit this policy.
  Inspect ownership and provider associations before any naming operation. Read-only audits may use an existing
  checkout with the operator's knowledge; record HEAD/status before and
  after and flag concurrent changes. Never switch another campaign's branch,
  stage its files, reset its work or assume ignored files are unchanged.
- Read access to project research resources is generally unrestricted,
  including sibling worktrees, private project evidence, original media,
  archives and lab documentation. No per-resource permission is necessary
  for ordinary project research. Only an explicitly defined blinded
  experimental sequence restricts access to relevant prior evidence; record
  its rationale, exclusions and unblinding criteria. This does not authorize
  reading unrelated personal data, authentication secrets or unrelated
  accounts, sending private inputs outside the approved data boundary,
  modifying resources, or publishing restricted material.
- Changes to governance/authority require explicit operator approval and
  independent review; no standing housekeeping grant authorizes their merge.
- Before mutation, inspect worktree ownership, active campaigns and shared
  resources. Coordinate through the operator or a reviewed ownership/lease
  mechanism. Maintain a private machine-readable campaign registry with
  campaign ID, owner, base SHA, branch, local path, reserved resources,
  status and handoff/release; publish only sanitized summaries. A simple
  operator-maintained record suffices until tooling is qualified. Isolate mutable builds, virtual environments, temporary files,
  logs and experimental outputs; Git worktrees are not OS sandboxes and
  still share refs/object storage. Never remove another worker's worktree
  or break an uncertain lock. Resolve conflicts by coordination, not force.
- Only an explicitly assigned campaign may operate a particular emulator,
  socket, writable guest image or host-input channel. Preserve exclusive
  ownership and evidence provenance; use the existing native 86Box control
  protocol and its authorization gates. Coordinate shared downloaders,
  archives, indexes, disk capacity and expensive I/O; prefer immutable
  inputs and separate derived outputs.
- All producers must honor the same evidence, licensing, privacy, CI,
  editorial, visual-exemplar and publication rules. The existing eligible
  synthetic-data and documentary-image grants may be used within authorized
  research campaigns under the same checks, not as general permission to
  redistribute third-party material or publish private data. A producer
  cannot approve or merge its own PR, including work produced by its
  delegated agents. Cross-agent reviews are useful but do not themselves
  confer merge authority. The operator or an explicitly authorized
  independent reviewer must review scope, provenance and passing checks.
  The operator extended ChatGPT's standing housekeeping merge authority on
  2026-11-26 to completed PRs from any other producing agent, including Codex
  and Freebuff, after independent review of the exact head, scope, provenance,
  licensing, publication eligibility, and passing required checks. Escalate
  matters requiring additional operator oversight, including changes to
  governance or authority, material unresolved regressions, or disputed
  publication boundaries. This does not authorize ChatGPT to merge its own
  work, including delegated work, or enlarge any other agent's authority.
- Before a PR push (including corrections), follow the
  [local verification requirements](CONTRIBUTING.md#local-verification-before-push).
  Run full portable discovery for code, tooling, packaging, fixture or test
  changes; run full website tests and build for publication changes. Apply
  both when scopes overlap. Run audit, REUSE and applicable static checks.
  Fix failures locally; checkpoint unfinished verification for resumption
  rather than handing it to hosted CI.
- Local qualification platform and Alpenpod (operator decision 2026-12-20;
  receipt validation strengthened 2026-12-24):
  Alpenpod is the primary Linux producer qualification environment and the
  Windows research VM remains the native experimentation environment. Alpenpod
  runs complete portable Linux qualification on both supported Python versions,
  clean installed-artifact verification, static analysis, packaging, licensing
  and repository audits, website build/tests/browser qualification, and emits
  machine-readable exact-revision receipts with normalized repository identity
  and expected-profile validation. The Windows research VM covers native 86Box
  experiments, Windows-specific controller/emulator/process and deployment
  verification, and targeted platform-specific regressions. GitHub Actions
  remains independent authoritative cross-platform verification with existing
  branch protection and required checks. Alpenpod changes where qualification
  occurs; it must not reduce coverage. Documentation-only changes use
  appropriately scoped verification after a successful qualification. Do not
  require Windows full-inventory qualification when equivalent complete producer
  qualification succeeded on Alpenpod unless the change specifically requires
  Windows verification; record applicable Windows-specific verification
  separately. Qualify the exact committed revision. Validate the final candidate
  against the repository identity, exact revision and expected qualification
  profile; a smoke or synthetic job cannot satisfy full qualification even for
  the same commit, and a successful receipt for an earlier revision must not
  silently qualify later executable changes. Historical receipts remain readable,
  but short-name-only historical identity is insufficient for a validated
  repository match. The procedure depends on the accepted Alpenpod client with
  these validation options; do not require commands or validation behavior
  unavailable in the accepted client. Follow the
  [Alpenpod producer qualification procedure](docs/ci/alpenpod-producer-qualification.md)
  and record the compact receipt handoff.
- Windows interpreter findings: host artifacts documented in
  [campaign environment procedure](docs/research/campaign-environment-procedure.md#windows-host-artifacts-during-local-verification)
  (venv redirector processes, user-site import hooks, isolated interpreter
  `PYTHONPATH` behavior and runtime DLL lookup) are environmental, not
  repository defects. Use `PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
  PYTHONUTF8=1` for Windows verification. Do not modify production code or
  weaken tests to accommodate them.
- Producer handoff rather than CI polling (operator decision 2026-11-27):
  after local verification, push the exact checkpoint, open/update the PR,
  confirm expected CI was triggered when observable, and provide the
  [CI handoff](CONTRIBUTING.md#producer-handoff-and-ci-ownership). Pending CI
  or advisory review is a valid producing-campaign handoff. End the turn;
  do not keep a model session alive with repeated sleep/poll loops solely
  for checks or external jobs. The assigned integration reviewer owns
  subsequent CI inspection, review, correction routing and merge decisions.
  Wait only when the result is materially necessary to the assigned work
  (e.g. CI diagnosis, integration or publication recovery); checkpoint and
  hand off lengthy waits rather than consume a turn solely observing them.
  This changes scheduling, not verification requirements or authority.
- Record provider, model/effort if known, execution mode, campaign and
  checkpoint identity, evidence origin, tests, limitations and usage receipts
  at startup, meaningful checkpoints and completion/safe stop. Keep existing
  Codex receipts and tooling intact; use the provider-neutral receipt contract
  in [the usage ledger](docs/evidence/agent-usage/README.md)
  for other agents. Use null/unknown where telemetry is unavailable;
  never make extra paid calls or invent usage. Preserve sanitized receipts
  and independently checkable evidence before reporting completion.
- Native Freebuff research is supplementary and experimental. Its initial
  read-only assessment reported automatic AGENTS.md loading, a primary
  checkout, local shell tools and no loaded MCP servers. These are reported
  observations, not a security or compatibility guarantee. Recheck per
  session. Do not presume Codex configuration/credentials, MCP registrations,
  usage telemetry or conversation history transfer. Do not connect a model
  provider, send private lab inputs to an external service, install an MCP
  server, start another agent or use cloud execution merely because a client
  exposes the capability. Check the service's data handling and the actual
  data boundary; obtain separate authorization for new provider credentials,
  paid use, unattended dispatch, live emulator work or consequential
  external actions as required by existing policy.
- Prefer versioned provider-neutral procedure documents and, where supported,
  reusable skills and reviewed MCP configuration examples with placeholders
  only. Never commit real authentication values or import another agent's
  private logs or account settings. The Observatory's current Codex-specific
  journal and Supervisor's pinned Codex protocol are not Freebuff adapters;
  do not imply coverage, bypass live gates, or initiate an integration
  implementation merely because of this policy.

### CodeRabbit advisory review — operator decision 2026-11-26

For review-ready PRs, follow the [CodeRabbit review procedure](CONTRIBUTING.md#coderabbit-advisory-review)
and [qualification record](docs/research/coderabbit-review-qualification-20261126.md).
This is a standard, nonblocking review step for all producing agents, not a
required CI check or delegation of approval/merge authority. Request an ordinary
manual review when automatic review is unavailable (currently the repository
is below the ten-star threshold); avoid duplicate requests and paid calls.
Verify the reviewed revision and effective configuration, independently
adjudicate findings, and record status, dispositions and limitations at handoff.
If a review is unavailable or pending at safe stop, preserve and submit work
normally and identify the outstanding review for the independent reviewer.

CodeRabbit may review eligible public repository changes and public PR context.
Do not send it private laboratory inputs, restricted materials or credentials,
invoke Autofix/Autopilot, finishing touches, code or test generation, CI or
conflict repairs, issue planning, or other autonomous actions without separate
operator authorization. Do not alter reviewer policy, dashboard settings,
integration access or review gates to obtain a preferred review outcome.
Existing campaign, publication and merge authority remains unchanged.
V3 administrative restrictions are not all technically enforceable at present;
observe these procedural boundaries regardless of the options the UI exposes.
## Historical advertising and sales material — operator decision 2026-11-27

The operator authorizes reproducing publicly available historical advertising
and sales material for relevant historical, technical, educational and
documentary purposes, without separate approval for each ordinary illustration.
Eligible period material includes advertisements, product catalogs and sales
brochures, promotional flyers and product announcements, dealer sales sheets,
commercial product listings and comparable promotional material.

This is an editorial publication authorization by the project operator. It is
not a copyright license from any rights holder, not a declaration that the
material is in the public domain, and not an unconditional fair-use
determination. Apply the case-specific historical-excerpt assessment in
[LICENSING.md](LICENSING.md) and the [visual-asset workflow](docs/site/visual-assets.md)
to every reproduction. Keep reproductions proportionate: a complete individual
advertisement or sales illustration may be appropriate when its composition or
complete content is historically relevant, but this does not authorize
publishing complete magazines, catalogs, commercial scan collections or
archival libraries.

Every published excerpt must retain publisher attribution, publication title and
date, the page reference, the original source link, verified provenance and an
explicit notice that the underlying third-party material remains the property of
its rights holders and is not covered by the project's GPL or Creative Commons
offers. Do not imply endorsement by Tandy, Radio Shack, COMPUTE!, a scan archive
or any other publisher. Honor a documented rights-holder correction or removal
request.

Publish historical excerpts as manifest-listed PNGs under
`website/src/assets/reference/` with origin `historical-advertising-excerpt`, the
`LicenseRef-Third-Party-Historical-Advertising` classification, exact source and
derivative hashes, and accurate REUSE sidecars. Source PDFs, complete scans and
private review crops stay outside Git.

This authorization does not extend to modern third-party photography,
commercial software distributions, extracted proprietary assets, complete
manuals or unrelated copyrighted works. The VintageComputer.net photograph of
surviving Personal DeskMate 2 manuals remains an attributed external link.

## Accepted experimental laboratory risk — operator decision 2026-11-11

**Read [experimental laboratory posture](docs/research/experimental-lab-operating-posture.md)
when planning supervisor/86Box/Codex tasks.** The current Windows 10 VM is
a recoverable research lab, not a production vault. DeskMate binaries,
historical commercial media and other *local* lab resources are normal
research inputs, not inherently secret. Do not invent additional-VM,
restricted-user, blanket filesystem/network or exhaustive tool-isolation
prerequisites for the **separately authorized single-turn S0 canary** just
to avoid speculative, recoverable VM-local risks.

Prefer a snapshot/rollback, bounded check for actual host/external exposure,
one owned process, durable receipts, exact operator approval and measured
progress. Differentiate local software use from **public redistribution**
(existing commercial-binary Git exclusions remain), and risk acceptance
from **proved isolation**. Historical negative findings remain valid.
Existing production `LIVE_BLOCKERS` require a reviewed code change before
any live launch. This policy is not model-use or emulator authorization.
Challenge scope drift: evidence, consequence, rollback, minimum control.

- Preserve reproducibility: pin source/ROM/build revisions, machine configuration,
  commands, controlled variables, actual results and SHA-256 hashes. Distinguish
  runtime observations, source findings, synthetic tests and hypotheses.
- Preserve original commercial inputs and private evidence unchanged in the lab.
  Preserve application-generated synthetic-data research files byte-for-byte as
  eligible Git fixtures under `tests/fixtures/application-generated/`, with
  SHA-256 and experimental provenance. Back up config/NVRAM before changes; use
  disposable media. Format only a newly created, explicitly identified disk.
- Standing publication permission (granted by the operator 2026-11-08):
  eligible nonproprietary synthetic research files generated during this project,
  including newly supplied operator-produced native-format files containing
  synthetic test records, may be published to this repository without asking
  separately for each file. Check every candidate's actual bytes and provenance
  first. This grant does NOT cover real personal data, commercial software or
  media, credentials, unreviewed/private screenshot evidence or memory,
  unreviewed third-party content, or restricted/confidential inputs. Use a review PR.
  On 2026-11-08, the operator separately authorized ChatGPT as an independent
  reviewer to merge completed Codex PRs after scope review and passing checks
  during routine post-run housekeeping. On 2026-11-26 the operator extended
  this grant to completed PRs from any other producing agent, subject to the
  multi-agent governance rules above. This does NOT authorize producing agents
  to merge their own PRs, bypass tests, operate a VM, spend model quota or
  publish private/commercial inputs.
- Standing example-derived research specimen permission (operator, 2026-11-29):
  Bundled example documents (e.g. CARMAINT) and controlled native saves or
  modified descendants may be selected for publication in a review PR where
  necessary to substantiate format, preservation or interoperability findings.
  Embedded original artwork, layouts and sample data are not by themselves
  exclusions. Preserve intact sections when alteration would invalidate evidence.
  Inspect actual bytes and pixels, select only relevant exemplars, document the
  originating edition, lineage, modifications, hashes, research necessity and
  case-specific rights basis; retain third-party notices and distinguish original
  material from project contributions in REUSE metadata. This operator grant is
  editorial authorization, not a license from the rights holder. Escalate disputed
  terms or uncertain rights; do not publish standalone extracted proprietary assets,
  unrelated works, personal data, commercial executables, ROMs, original distribution
  media, installed software trees or guest disks. See LICENSING.md. Independent
  review and passing gates remain mandatory; if fixture-audit support is needed,
  use a narrow reviewed classification and regression, not a blanket exemption.
- Standing documentary-image publication permission (operator, 2026-11-21):
  The operator authorizes **ordinary representative screenshots of DeskMate
  and its ecosystem running with synthetic/public sample data**, the project's
  own synthetic illustrations, and appropriately attributed, limited images
  prepared for public documentation to be curated and published in the
  reference site. Authorized producing agents may select, review and commit eligible examples in a
  review PR without separate operator authorization for every screenshot.
  A contextual screenshot is not a license to redistribute commercial software,
  installed media, extracted proprietary assets, complete manuals or archives.
  Inspect actual pixels for personal data, serials/credentials, unrelated
  third-party art and accidental private host content. Distinguish native
  captures, independent renders and editorial composites; maintain provenance
  and meaningful captions/alt text. Publish eligible derivatives under
  `website/src/assets/reference/` with manifest entries in
  `website/reference-images.json`, hashes and accurate REUSE sidecars;
  preserve immutable raw evidence and private locators outside Git.
  Attribution and project licenses cover only rights the project holds, not
  Tandy, Radio Shack or third-party interface artwork. Unusual third-party
  works or unverified redistribution terms still deserve a focused review,
  but do not presume routine UI screenshots are categorically forbidden.
  ChatGPT can independently review and merge eligible, passing PRs from other
  producing agents under the expanded 2026-11-26 housekeeping grant; no
  producing agent may merge its own PR.
- Representative visual evidence in research pull requests (operator, 2026-11-21):
  Every research PR should include a small, **representative set of exemplar
  images whenever the work has meaningful visual states or outputs**. Choose
  images proportional to the work: cover the principal applications, workflows,
  before/after states, or findings, rather than dumping every capture or
  selecting only the most attractive screen. Prefer direct evidence over
  decorative images, and use existing verified captures before considering
  any new experiment. In the PR description, embed eligible images or link
  to stable committed exemplars, each with a concise caption identifying
  the application, version, experiment/state, and what it demonstrates.
  A contact sheet is useful for broad coverage, but should not replace
  full-resolution exemplars when detail matters. Keep source provenance,
  integrity references, and native-versus-synthetic status traceable.
  Publish eligible samples under the standing documentary-image rules;
  do not upload private raw evidence, credentials, commercial binaries,
  or unsuitable third-party content simply to satisfy this guideline.
  If the research is entirely nonvisual or has no suitable publishable
  image, say **"visual exemplars: not applicable"** in the PR and explain
  briefly; do not fabricate images, launch an unapproved emulator, or
  make unrelated visual changes. For public-site publication, also follow
  [visual asset guidance](docs/site/visual-assets.md).

- When a user requests publication of an eligible synthetic-data sample or
  native-acceptance candidate, commit and push the **actual independently checked
  binary bytes**, not just a private archive, SHA-256 digest or semantic JSON.
  Put an approved tool-generated candidate under
  `tests/fixtures/application-generated/<application>/`, clearly marked
  **tool-generated, not application-produced or native-accepted** until tested.
  Add the exact size/hash, source hash, generator command, evidence limits,
  expected semantic contents and accurate REUSE sidecar to the manifest/docs;
  test the committed bytes and ensure binary fixtures remain excluded from
  wheel/sdist. For authorized publication, push a dedicated branch and open a
  PR for independent review; the standing housekeeping grant, expanded on
  2026-11-26, allows ChatGPT to merge a reviewed, passing PR from another
  producing agent, but no producing agent may merge its own PR. If publication is not authorized or is unsafe, keep
  the artifact private and report the precise blocker rather than silently
  substituting hashes for a usable file.
- Never commit commercial installers, ROMs, executables, complete installed
  trees, real user databases, private RAM, credentials, or personal information.
  Embedded native schema, indexes, and metadata in application-created test
  documents are not reasons to reject those files. Archive private screenshots
  and guest images outside Git.
- Interact with 86Box through its authenticated loopback automation socket.
  Avoid emulator-display clicks and host keyboard/mouse injection. Keep tokens
  out of logs; use bounded requests and never replay uncertain mutations.
- For interactive demonstrations, launch 86Box with a visible window by
  default, but continue guest control exclusively over the native socket.
  Never invoke Computer Use or inject host mouse/keyboard input to inspect
  the emulator over RDP without the user's explicit approval. Previous use
  disrupted the Windows remote session. Prefer subprocess/Win32 inspection;
  keep background/headless execution an explicit option.
- **Mouse-ready baseline and preflight — operator decision 2026-12-01.**
  Configure every newly constructed or revised research base installation for a
  working guest mouse by default, using compatible emulated hardware and a
  release-appropriate driver loaded automatically at boot (or the platform's
  native/integrated mouse support). Verify driver residency and actual guest
  pointer response after a cold boot, before sealing or relying on the base.
  Record the driver identity, startup configuration, and qualification result.
  Omit or disable mouse support only for a specific documented historical,
  compatibility, or experimental requirement; record the reason and scope.
  For existing installations, preflight mouse readiness before application
  experiments. If the driver is missing, not resident, or not working, stop at
  the earliest safe checkpoint, correct a campaign-owned clone using appropriate
  private media, reboot and verify it, then resume from a known clean state.
  Do not spend the campaign forcing keyboard-only workarounds for a missing
  driver. Do not alter sealed baselines, original media, or another campaign's
  installation in place; preserve and identify any repaired derivative. A
  qualified driver does not guarantee that every application control supports
  pointer input; documented keyboard operation and deliberate keyboard tests
  remain valid. Follow the [graphical automation runbook](docs/research/graphical-automation-runbook.md)
  for socket-only preflight and pointer qualification.
- Keep reusable automation separate from experiment scripts. Portable tests may
  use committed application-generated synthetic-data fixtures but must not need
  ROMs, DeskMate executables, or a live emulator. Preserve experiment outputs
  in Git or a durable private archive before marking research complete.
  Report exact elapsed emulated time and observation limits.
- Put persistent conventions here and experiment details in research documents.
  Follow LICENSING.md and add accurate per-file REUSE sidecars.
- Inspect status/diffs, preserve local changes, fetch without resetting, and work
  on a dedicated branch. Run applicable portable checks before local commits.
  Push and open eligible synthetic research PRs only under the standing
  publication grant or other explicit authorization. No producing agent may merge
  its own PRs; ChatGPT may independently merge ready PRs from other producing
  agents under the operator's expanded 2026-11-26 post-run housekeeping grant. Do not infer approval for unrelated
  repository mutations, unattended dispatch, emulator control or paid calls.

## Concurrent emulator laboratory ownership — operator decision 2026-12-01

The operator authorized concurrent emulator use. The normative specification is
[emulator resource ownership](docs/research/emulator-resource-ownership.md); read it
before starting, driving, capturing from or stopping an emulator.

- **Exclusivity applies to resources, not to the facility.** Several campaigns may
  operate different 86Box instances at the same time. An existing `86Box.exe` process
  does **not** automatically block an otherwise independent launch, and an open port is
  **not** proof that the associated machine directory, token and evidence directory are
  unowned.
- **Every campaign reserves and verifies its own resources** before use: the writable
  machine directory, the per-instance configuration, the automation port, the
  `automation.token`, the evidence directory and any writable media. A campaign that
  has not reserved them is not entitled to use them.
- **Multi-instance campaigns reserve their resources together.** A two-station
  telecommunications experiment takes one reservation holding both instances, so it
  cannot obtain one station and fail to obtain the other.
- **Do not disturb existing campaigns.** Never stop, signal, reconfigure, retarget or
  release another campaign's instance, and never write into its machine or evidence
  directories. Investigate rather than interfere.
- **Quiet-host experiments take a separate exclusive host reservation.** Work that
  needs uncontended host timing must hold `host:<label>` exclusively, which by
  construction conflicts with other campaigns' running instances.
- **Uncertain ownership requires investigation, not reclamation.** An expired lease is
  not permission to take over: the previous owner may be unreachable while its
  emulator keeps running. `lab diagnose` explains the block; `lab recover` needs a
  positively stopped owner, a descendant verdict, an explicit operator reason and a
  durable takeover record. Never reclaim automatically and never guess.
- **Visible windows remain the default, and guest control remains the authenticated
  native automation socket.** Reservation does not authorize host-input injection,
  foreground-window switching or window-focus dependencies.
- **An uncertain launch keeps its resources.** The launcher deliberately leaves an
  emulator running after some readiness and window failures. If a launch's process
  disposition is not established, the instance is `uncertain`, not failed: it holds
  every lease, counts toward the concurrency limit, and blocks release, per-resource
  release, recovery and exclusive-host acquisition until its process is positively
  verified gone. `failed` means the launcher refused before any process existed.
  Never release on the strength of a controller exiting.
- **Ownership is per reservation, and a launch is authorised once.** Two reservations
  of one campaign do not replace each other's holds, and an exclusive resource never
  changes hands between them. `lab launch` mints a one-shot ticket that the launcher
  redeems before spawning; a second launch of a starting instance is refused. Running
  `tools/86box_launch.py` without the `--lab-*` arguments still works for a machine
  you already own, and is outside the registry's enforcement boundary — it is not
  protected, and this facility is coordination between cooperating campaigns, not
  security isolation between processes sharing one Windows account.
- **Use the packaged launcher.** `deskmate-lab` resolves
  `deskmate_formats.lab.launcher`; `tools/86box_launch.py` is a compatibility entry
  point from a checkout. `deskmate-lab launcher` reports the resolved file and digest
  when you need to prove which implementation a given installation runs.

Use `deskmate-lab` (`deskmate_formats.lab.cli`) from a Freebuff, Codex or Antigravity
conversation, a PowerShell prompt or a Python script. The private registry is shared
and lives outside every worktree (`--registry`, or `DESKMATE_LAB_REGISTRY`); never
commit it, and never pass another campaign's registry, token file, conversation
history or worktree paths to your own commands.

Concise cycle for any producing agent, with `$C`, `$CTL` and `$TOKEN` being your own
campaign, controller and private token file:

```console
lab register <campaign> --owner <you> --provider <provider> --branch <branch> \
    --worktree <absolute> --purpose "<purpose>"
lab controller create --campaign <campaign> --label "conversation" --token-out $TOKEN
lab reserve --campaign $C --controller $CTL --token-file $TOKEN --purpose "<purpose>" \
    --evidence <private-dir> --instance a=<machine-a>@<port> [--instance b=...]
lab launch   --campaign $C --controller $CTL --token-file $TOKEN \
    --reservation <res> --instance a
#   ... research over the authenticated socket ...
lab shutdown --campaign $C --controller $CTL --token-file $TOKEN \
    --reservation <res> --instance a
lab release  --campaign $C --controller $CTL --token-file $TOKEN \
    --reservation <res> --reason "<reason>"
```

The launcher accepts `--lab-registry`, `--lab-reservation` and `--lab-instance` to
prove, read-only and without a token, that the instance it is about to start is leased
to that reservation. Without those arguments it behaves exactly as before, so older
campaign procedures remain valid.

**Manual recovery after an interrupted campaign.** Do not restart the conversation and
do not delete the registry. Run `lab diagnose` (optionally `--reservation` or
`--resource`). If a resource shows `stale`, a campaign is still using it: coordinate
through the operator. If it shows `abandoned`, confirm the listed instances are gone,
then `lab recover --resource <name> --reason <why>`, adding
`--confirm-descendants-stopped` only when the diagnostic says descendants cannot be
proven stopped and the operator accepts that limit. If it shows `uncertain`, stop: the
observations are insufficient and nothing may be reclaimed.

**Independently launched instances.** An emulator started before this policy existed
is not adopted silently. Confirm with the operator who owns it, then reserve the
resources it actually uses and record its PID and creation stamp on your instance
without restarting it. Until that is done, treat it as another campaign's.

Do not treat this facility as remote-host orchestration, distributed scheduling,
automated dispatch or dynamic performance tuning; it is none of those.

## Editorial evidence and style — operator decision 2026-11-21

For historical and technical reference prose, cite sourceable facts close to
their first mention rather than relying only on an end bibliography. Clearly
distinguish vendor claims, contemporary independent accounts, and this
project's native observations. Cite our own experiment reports, receipts, or
fixtures as primary evidence when applicable, and limit each claim to the
versions and behaviors actually documented.

Use the **Oxford (serial) comma** in public-facing reference-site prose:
articles, historical introductions, editorial explanations, navigation text,
captions, and alternative text. This is a reader-facing house style, not a
requirement for agents' internal research reports, experiment logs, source
notes, or technical developer documentation; those may use the style most
appropriate to their content. Do not rewrite original research evidence or
verbatim historical quotations merely to enforce house style.

## Codex usage receipts — operator decision 2026-11-18

For every Codex research campaign, record available usage telemetry at startup,
each meaningful Git checkpoint, and completion/earliest safe stop in the
[central usage ledger](docs/evidence/codex-usage/README.md). Use a deterministic,
read-only collector rather than repeated model-driven monitoring. Capture what
the installed version actually exposes: model/effort, token counters, and
account quota windows identified by duration and reset epoch. If a source is
unavailable, record the gap; do not invent values. Import recoverable
project-attributable historical telemetry incrementally and deduplicate it.

Only allowlisted, sanitized project usage receipts belong in Git. Raw rollout
logs, prompts, responses, account/session identifiers, authentication material,
unrelated projects and exact banked-reset inventory stay private. Preserve
the receipt with each publishable checkpoint, especially near exhaustion.
When little quota remains, checkpoint earlier and stop at a coherent boundary;
do not wait for an additional model turn to preserve existing work. Never
redeem a usage reset, purchase credits, or launch extra model turns merely to
measure quota without separate operator authorization. This policy does not
authorize unattended dispatch or expand existing live-launch gates.

## Sampled Music listening references — operator decision 2026-11-18

Maintain the [fixed synthetic listening suite](examples/music-listening/README.md).
At each major sampled-renderer fidelity milestone, regenerate the same
musical controls in native DeskMate and with the independent renderer;
publish the actual matched, eligible WAV files, provenance and quantitative
comparisons in a review PR. Preserve earlier milestones and immutable native
score/instrument identities. Label capture path and remaining approximations.
Use original test music with both independently synthesized instruments
and the actual Tandy-provided musical instrument bank. On 2026-11-18 the
operator explicitly authorized publishing rendered performances of original
test compositions using Tandy's supplied musical instruments, based on
their intended use in user compositions. Record that basis and source
provenance; do not claim a verified express vendor license or ownership of
underlying samples. Review any applicable contrary terms before publication.
Do not publish OEM SND files, extracted PCM, isolated sample dumps, historical
compositions or other third-party material under this grant. See LICENSING.md
and the listening suite for the distinction. Implement a manifest-verified,
path-specific WAV exception
to the publication audit with regression coverage; do not relax the general
audio embargo or package research binaries in wheel/sdist. Record a blocked
native re-capture honestly rather than substituting renderer output or
mislabeling a prior reference as fresh.

## Draw visual references and Classic UI — operator decision 2026-11-19

Maintain the [Draw comparison library](examples/draw-comparison/README.md).
Use its four original featured drawings (primitive/style chart, technical
plan, compound illustration and typography) and existing pinned native
diagnostics. Establish an immutable baseline before major renderer changes;
at each major shared-graphics interpreter or rendering milestone regenerate
the same genuine native and independent visual comparisons, publish actual
eligible images and provenance/metrics, and retain earlier outputs.
Extend the existing audit narrowly for manifest-listed comparison imagery;
keep raw framebuffer captures, original historical art and proprietary
resources private. Distinguish exact native pixels from scalable vector
approximations. Do not claim a missing native comparison was captured.

The [Draw Workbench](examples/draw-workbench/README.md) must reproduce the
actual original Draw UI and workflows as closely as practical, using
independently authored assets and native behavioral evidence. Integrate
modern QoL in the same visual language. The offline browser viewer/editor
must treat native forms as authoritative and enable only validated edits;
verify browser-written FIGs in original DeskMate. Preserve unsupported
records or reject affected operations. The illustrative AROS concept is
not a compatibility claim or authoritative UI specification.

## DeskMate ecosystem preservation — operator decision 2026-11-19

Maintain the [ecosystem catalog](docs/ecosystem/README.md) as a secondary
research track: identify commercial and community DeskMate software,
acquire media privately, inventory native file formats and eventually
extend the independent recovery suite to those formats. Distinguish
documented products from acquired and installed copies and distinguish
native/runtime applications from DOS launcher entries. Preserve exact
editions and provenance. Use the [enthusiast demonstrator](docs/ecosystem/demonstrator.md)
as a separate, richly populated living-system target and native fixture
laboratory; do not modify verified core research baselines to build it.
Do not publish commercial media or a preinstalled commercial disk
image. The [acquisition handoff](docs/ecosystem/acquisitions.md) pins
the two operator-provided archives for the next campaign. In the near
term prioritize core Draw/font reconstruction and independent font
conversion, with bounded adjacent acquisitions and inventory.

## TVDog archive preservation — operator decision 2026-11-19

Create a complete private, resumable mirror of the publicly accessible,
permitted subtree at http://ftp.oldskool.org/pub/tvdog/ using the
[archive mirror protocol](docs/ecosystem/archive-mirror.md). This
supersedes the earlier selective-only acquisition limit for this
subtree, not other sites. Respect operator policies of the source,
robots directives, service health, and rate limits; a full mirror
is a goal, not authorization to bypass restrictions. Prioritize
Express Publisher and other immediate DeskMate leads, but preserve
the entire allowed tree over successive runs if necessary. Keep
original bytes, listings, private searchable text and processing
state outside Git. Publish only reviewed, independently authored
metadata, source links and cross-references under existing project
publication rules. After transfer, index offline, cross-link the
ecosystem catalog and technical research, and report exact missing
or blocked items rather than claiming completeness prematurely.

## Long-term project separation — operator roadmap 2026-11-19

Follow the [preservation ecosystem roadmap](docs/preservation-roadmap.md) when
designing component boundaries. Keep the current repository as an incubator;
prepare independently usable generic automation/dispatch/observer and archive
tooling, a standalone DeskMate/Tandy reference knowledge base, a cohesive core
native-format library and workbench, and separate adjacent-format or mature
application projects where justified. The reference site's initial theme must
be based on BOOTSTRA.386, with an eventual DeskMate-derived visual identity for
DeskMate/Tandy documentation. Generator, hosting, repository names and actual
migration remain future decisions. Preserve history, evidence and compatible
interfaces; do not undertake a physical split, publish a site, create an
organization or interrupt active research solely because of this roadmap.

## Archival format coverage — operator decision 2026-11-20

Use the [standing secondary workstream](docs/archive-format-coverage.md)
and [format backlog](docs/archive-format-backlog.json) for spare capacity
within already authorized research campaigns after primary work is complete.
Proactively qualify additional archives, compression, sector/track/flux
images, recording encodings, filesystems and other media; preserve original
bytes and uncertainty, use modular bounded processing and checkpoint
independently reviewable work. Do not interfere with the live downloader
or index writer. Existing usage, authorization, licensing and publication
rules remain in force; the backlog is not a capability claim.

## Visual evidence curation — operator direction 2026-11-20

Follow the [visual evidence curation workstream](docs/visual-evidence-curation.md)
periodically after screenshot-heavy campaigns and during spare authorized
capacity. Incrementally inventory project captures, preserve provenance and
distinct UI states, select documentation exemplars and identify coverage gaps
for future native sessions and the DeskMate design system. Keep raw captures
and private locators private; publish actual exemplars only under applicable
reviewed publication grants. Do not start new native sessions or expand
authorization merely to fill gaps.

## Laboratory storage inventory and hygiene — operator direction 2026-11-23

Follow the [standing laboratory storage inventory workstream](docs/lab-storage-housekeeping.md)
for bounded spare-capacity work after primary authorized research tasks are
complete. The first dedicated Windows 10 storage/Win 98 VM lineage audit,
[issue #169](https://github.com/smartyhall/deskmate-formats/issues/169),
completed its read-only investigation in [PR #172](https://github.com/smartyhall/deskmate-formats/pull/172).
Retain it as a first-pass baseline and refresh relevant observations only as
part of already-authorized campaigns; defer reclamation unless disk capacity
again becomes a practical constraint or the operator requests it. The Windows
10 guest runs under VMware ESXi on the Dell server. Measure guest volume
headroom separately from ESXi datastore headroom when access is available;
never interpret guest free space as host-side datastore capacity.
Inventory project-owned images, archives, snapshots and evidence; distinguish
originals, sealed baselines, research checkpoints, active or dependent media,
rebuildable derivatives and unknowns. Measure *allocated* versus logical space,
map image-parent and experiment dependencies, and maintain a resumable private
catalog with exact provenance. Start with lightweight read-only metadata,
using targeted, throttled hashing only where useful. Protect the TVDog mirror
and live experiments from I/O contention.

**Inventory and cleanup proposals are authorized; destructive cleanup is not.**
Do not delete, move, compact, merge, unlink, deduplicate writable images,
change snapshots or resize disks/partitions without a separate exact-path
operator-approved plan and rollback. Matching bytes, old timestamps and
apparently redundant Win 98 VMs are not proof of disposability. Preserve
commercial inputs and private paths outside Git; publish only reviewed,
sanitized summaries, eligible tooling and synthetic tests. Filler work must
not dispatch extra turns, launch emulators or displace higher-priority research.
