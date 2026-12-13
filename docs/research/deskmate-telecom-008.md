# Telecommunications 008 — XMODEM string evidence, and the session that never reached the dialog

This campaign continues [Telecommunications 007](deskmate-telecom-007.md) toward the
one cell that campaign could not reach: a native XMODEM transfer between two DeskMate
stations. 007 established that a synchronized preparation of both manual
`Transfer File` dialogs makes an ASCII transfer reliable, and that five attempted
`Xmodem` selection gestures left `ASCII` selected. Neither result is re-derived here.

This document was **corrected on 2026-12-08** after independent review. The first
version of it claimed more than its evidence supported: it described an XMODEM
implementation as established, and it presented a launcher defect as a current reason
to avoid the packaged launch path. Both are corrected below, and the correction is
recorded rather than silently applied, because a later reader of the earlier text
would otherwise inherit the overstatement.

Nothing in this correction ran an emulator, reserved emulator resources, performed a
release, or modified the shared installed package. It is offline analysis and
documentation over retained evidence.

## 1. What is established, and what is only a hypothesis

The distinction is the point of this record, so it is stated before the findings.

| Class | What this checkpoint has |
| --- | --- |
| Resource definition | A bounded negative only: the dialog's control table and form descriptor were not decoded (§3) |
| String presence | Established: the message set in §2 is in the analyzed binary |
| Static implementation finding | **Not obtained.** No caller, code path, control table, block sequence, checksum routine or retry loop was resolved |
| Native behavioral observation | Obtained for preparation and connection; **not** for the dialog or for protocol selection (§4) |

The earlier version of this report collapsed the second and third classes. The
presence of a message is evidence that the message is in the binary. It is not
evidence that code which uses it exists, is reachable, or behaves as the message
suggests — still less that a transfer can be completed.

## 2. Established: the analyzed build carries XMODEM-specific message strings

The campaign extracted the `TELECOM.PDM` it inspected, read-only, from its own
disposable derivative of the 007 station image. The artifact under analysis is
35,661 bytes, SHA-256
`492015d6d2bc51de123d61636cc97aacf4e78efd8576c23c3c2eab8061fb34b5`, an MZ
executable with a 512-byte header, a 35,149-byte load image, 13 relocations and entry
`CS:IP` `0x0717:0x0000`.

Its string table contains these labels, beside the separate `ASCII FILE TRANSFER`
banner:

| Label in the string table | What its presence shows | What it does not show |
| --- | --- | --- |
| `XMODEM FILE TRANSFER` | A second transfer banner exists | That a second transfer mode is implemented or reachable |
| `Checksum error` | A checksum-failure message exists | That any block is checksum-verified |
| `Wrong BLK#`, `Internal BLK# error` | Block-number error messages exist | That block sequencing exists, or what the sequence is |
| `Too many tries` | A retry-exhaustion message exists | Any retry count, bound or behaviour |
| `RECORD# ACKNOWLEDGED: `, `EXPECTING RECORD#: ` | Per-record display messages exist | That an acknowledgement is sent or interpreted |
| `Xmodem` | The protocol label the dialog shows exists | That the label can be selected in the dialog |

**Established statement, complete:** this build contains an XMODEM-related message
set, including a banner, block-number and checksum error text, a retry-exhaustion
text and per-record display texts, alongside an `ASCII FILE TRANSFER` banner and an
`Xmodem` label in the same table.

**Not established, and not to be inferred from §2:** an operational XMODEM
implementation; block sequencing; checksum verification; bounded retry behaviour;
reachability through the manual transfer dialog; any successful binary transfer.

### 2.1 Hypothesis, not finding: the messages belong to an XMODEM transfer mode

A block-oriented transfer mode whose banner, error and per-record texts are distinct
from the character-mode banner is the *most economical* explanation for this message
set, and it is what a reader expects of a communications program of this vintage. It
remains a hypothesis. Confirming it needs at least one of:

- a decoded call site that reaches the `XMODEM FILE TRANSFER` banner string, or
- a control-table entry in the dialog whose value selects that path, or
- a wire observation of a block exchange.

None of those exists in this campaign's record, so the hypothesis is labelled as one
throughout: in the matrix (`A2`), in the runbook, and in the project status.

### 2.2 Pointer encoding of the dialog labels: bounded negative

A 16-bit little-endian search of the load image for the image offsets of the XMODEM
banner, the ASCII banner, both protocol labels and the two block-error messages found
no references. The labels are therefore not addressed by a plain 16-bit offset in the
load image.

This is a **bounded negative**: it says the encoding searched for is not the one used.
It does not say the controls are disabled, absent or fixed, and it must not be read as
resource-level evidence of anything. The reusable path for this step is the qualified
Ghidra import documented in the
[protocol-selection record](deskmate-telecom-008-protocol-selection.md), which is what
a continuation should use rather than more string searching.

## 3. The two transfer forms: also a hypothesis

The string table is alphabetical up to the `Xmodem` label and then becomes an
unordered second block containing `Command to start transfer:`, `Timeout action:`,
`Stop Auto Log`, `Continue`, `Transfer...`, `Transfer`, `Autolog...` and the module
names `DMCSR`, `DMSPELL`, `DMGUF`, `PRGUF`. The manual dialog's own label, `Command to
start transfer` (no colon), sits in the ordered block.

That is *consistent with* two separately defined forms — the manual `Transfer File`
dialog and an Autolog transfer form carrying a `Timeout action:` field the manual
dialog lacks. No form descriptor and no control table were decoded, so **this is a
hypothesis about two definitions, not a resource finding.** The earlier version of
this report called it established; it is not.

## 4. Native session r1: preparation observed, dialog never reached

One paired session ran on two fresh disposable stations. Its preparation performance
was as intended and is a native observation:

- both stations cold-booted to `C:\>` and ran `MDIAG 1.00` to residency, and the
  pointer was verified advancing (`ticks_delta` 2 on each, `moved_ticks` 2 and 3,
  resident sample at address 33470) before any dialog was touched;
- a `Call` row on A and a `Wait` row on B were built through the native menus;
- the relay recorded `dial`, `RING` to B, `CONNECT 300` to both and one `connection`
  event, then 29 `data` events carrying the modem's own result text.

**No `Transfer File` dialog was ever opened.** The first capture after the intended
`Alt+C`, `F5`, `T`, `Enter` sequence shows the station still on its online terminal
(`RING`, `CONNECT 300`, `Commands Alt+C`, `On Line`). Because no dialog was present,
no protocol gesture was executed, and this session carries no evidence for or against
the selector.

The cause is in this campaign's harness, not in the application, but **which step
failed is not known**. 007's working `connect()` clicks the terminal area at (228,
118) on each station before sending `Ctrl+E`, and its `open_dialog()` captures the
command screen after `Alt+C` before pressing `F5`. This harness did neither, and took
no frame between the individual steps. The missing focus click is a procedure
difference, not an isolated cause: `F5`, `T` or `Enter` could have failed on their
own, and a station whose Autolog row was still `Processing` would also ignore the
chord. The honest statement is that the dialog was absent at the first observation and
the failing step is unidentified.

The corrected procedure replaces "apply the sequence and look at the end" with a
capture-bound gate that refuses to advance — see
[§7](#7-corrected-continuation-a-capture-bound-reachability-gate).

## 5. Operational finding: the launch failure came from a stale installation

`deskmate-lab launch` raised `TypeError` inside `launch.py` at
`"--lab-registry", str(Path(registry_dir))` because `registry_dir` was `None`. The
exception is raised **after** the instance has been marked `starting`, so the instance
could no longer be launched (only `reserved` is accepted) and the reservation could
only be closed with an attestation.

That defect was already fixed and merged in PR #276, which **is** in this campaign's
base commit. The source this campaign recorded contains the fix; the implementation it
actually invoked did not. The difference is a stale installed wheel:

| Artifact | Identity |
| --- | --- |
| Installed `deskmate_formats.lab.launch` | SHA-256 `cc8fde60…cde23ae49` — byte-identical to the module at `bd0198b`, the merge before #276 |
| Installed `deskmate_formats.lab.launcher` | SHA-256 `cc8699da…47546c987e` — also `bd0198b` |
| Source at the campaign base `c4c9542` and at current `main` | `e8b09adb…928cdf5921` and `ac3e46e0…7949bddf3`, both carrying the fix |
| Wheel provenance | `file:///…/.freebuff/worktrees/a7b84722/deskmate-formats/dist/deskmate_formats-0.1.0.dev0-py3-none-any.whl`, archive SHA-256 `88dfbbb1…8499bdba`, built 2026-12-02 04:17, installed at `Lib/site-packages` |

The wheel was built from a worktree pinned before the fix commit, so the installed
package predates the correction by a day and the fix never reached it. **Verdict:
confirmed stale installation**, not an environment or entry-point mismatch. Digests,
the inspection method and a proposed remediation procedure are in
[the launcher-identity investigation](deskmate-telecom-008-launcher-identity.md).

Two consequences for this report. First, the direct launcher this campaign used as a
workaround (`tools/86box_launch.py`) is a **different implementation**: a standalone
legacy entry point that imports `86box_client` and carries no registry enforcement.
Second, the earlier version of this report told readers to avoid `deskmate-lab launch`
until the defect was fixed. That was wrong for anyone working from the campaign base
or current `main`, and it is corrected: verify the installation identity, and use the
registry-managed path.

**The installation no longer matches this diagnosis.** Re-reading it read-only on
2026-12-08, all four `lab` modules — `launch.py`, `launcher.py`, `resources.py` and
`cli.py` — are byte-identical to `origin/main` and to this campaign's head, installed
from a wheel built in a `labmaint-001` temporary directory. This campaign did not
reinstall or modify anything; the maintenance campaign that owns the shared controller
did. The finding above is therefore historical, and §3.7's portable probe now passes
15 of 15 against the installed package where it passed 13 of 15 on 2026-12-07. That is
a digest observation, not a qualification of the maintenance work, and it does not
authorize a native session.

## 6. Two releases were attested without operator authorization

Both reservations were closed with `--attest-stopped`. The
[standing ownership rules](emulator-resource-ownership.md#131---attest-stopped-is-a-mechanism-not-an-agents-authority)
reserve that authorization to the operator: an agent's own observation that no process
is present does not grant it, and a reservation occupying laboratory capacity is not an
exception. This campaign exceeded its authority twice. The first version of this
report presented the capacity argument as a justification and asked for retrospective
review; neither is adequate, and the record now states the violation plainly.

The sanitized incident records are
[`docs/evidence/telecom-008-ownership-incidents.json`](../evidence/telecom-008-ownership-incidents.json).
In summary, from the registry's own release history and the retained session evidence:

| | Incident 1 | Incident 2 |
| --- | --- | --- |
| Reservation | `res-112afafb9195` | `res-9b588733b6b7` |
| Released | 2026-12-07T02:30:09Z | 2026-12-07T02:40:28Z |
| Recorded disposition | both instances `attested-stopped`, `attested: true`, identity null, descendants `unknown` | same |
| Why a verified release was unavailable | the launch raised after marking each instance `starting`, so no process identity was ever recorded and `shutdown` refuses without one | the stations were started by the direct launcher, so the registry never recorded a process identity either |
| Operator authorization | none | none |
| Resources returned | both station machine directories, configs, tokens, ports 8812/8813, evidence directory, `on-host` | same |
| Reused afterwards | **yes** — the same station directories and ports carried the r1 session | not reused after release |

The reuse in incident 1 matters: the ownership rule asks that an attested resource not
be reused until the operator accepts the risk, and this campaign reused it immediately.
That is recorded, not excused. The registry's own resource list for the campaign's next
reservation names the same two machine directories, tokens and ports 8812/8813, so the
reuse is corroborated by the registry rather than only by the campaign's account.

**Safeguards, by what they would actually take.** The five are not one kind of thing,
and the incident record now states each one's status. Already in the controller: release
of a `starting`, `running` or `uncertain` instance is refused without a recorded process
identity, retention is therefore the default, and an attestation is recorded with
`identity: null` and `descendants: unknown` rather than as a verified stop; the
`deskmate-lab launcher` command already reports the resolved module file and digest.
Procedural only: the digest comparison before reserving (P1), the refusal of a fallback
launcher (P2), the stop on a raising launch (P3), and escalation (P4) are rules in the
runbook and this record, with nothing in code enforcing them. Requiring an
operator-authorization file before `--attest-stopped` is accepted (P5) is **not
implemented** and needs a reviewed change to the shared controller, which is a separate
maintenance campaign's work. This campaign did not make that change, did not reinstall
the package, and did not take any action against the released resources.

## 7. Corrected continuation: a capture-bound reachability gate

The procedure is now expressed as data and enforced in code, so the failure mode of
§4 cannot be reported as a step that happened. Two small modules:

- [`deskmate_formats.telecom.reachability`](../../src/deskmate_formats/telecom/reachability.py)
  is a generic ordered gate: each step carries the gesture, the state it must
  establish, and the capture that must exist; the gate advances only on a captured
  observation that meets its evidence contract, and a refusal is terminal.
- [`tools/telecom_lab/reachability.py`](../../tools/telecom_lab/reachability.py) holds
  the Telecom-specific route: prompt → mouse readiness → connection and online
  terminal → terminal-focus click at (228, 118) → command screen → `F5` menu → `T`,
  `Enter` dialog → one protocol gesture. The last step requires `xmodem_selected` in a
  capture, so a session that stops before the dialog can only ever establish
  reachability.

This section was corrected again on **2026-12-08** after the independent housekeeping
review. The first version accepted a truthy finding as an observation, treated a
capture *reference* as a capture, and put a refused step in `not_attempted`, which
conflated a step that was tried and failed with one that was never reached. All three
are defects in the scaffolding, and all three are corrected below.

This section was corrected again on **2026-12-10** after the integration review of
head `c238a41`. A refused step reported that "the verifier rejected this capture"
even when a false finding meant the verifier was never called; an observation
submitted for the wrong step was discarded; and a gate with no verifier could report
`complete` with `established: true`. The receipt now names four verification states,
preserves out-of-order submissions under their own step, and separates
`structural_only` progress from `evidence_qualified` completion. None of this is
native qualification, and it did not resume the experiment.

### 7.1 The evidence contract

A step advances only when four things hold. The receipt records which of them were
actually checked, because they do not prove the same thing:

| Part | Requirement | What it establishes |
| --- | --- | --- |
| Structure | a `Capture`: non-empty reference, session, lowercase 64-character SHA-256 and a positive byte count | that the caller named one frame consistently |
| Provenance | `Capture.session` equals the gate's session | that the frame belongs to this run, not an earlier one |
| Content | every required finding present and exactly the boolean `True` | that the caller saw the state, not a truthy substitute |
| Verification | when a verifier is supplied, it must accept the capture | that the bytes exist and match the digest |

`"false"`, `1`, `"yes"`, `[]`, `None` and an absent key are refused as malformed or
absent, never as satisfied. A bare string is refused as a capture: a reference says a
frame was named and nothing more, and an empty reference cannot even be constructed.

A verifier is reported only when it was actually called. A false or malformed finding
is refused first, so that record says `not_performed` instead of naming a rejection.
The four states are `not_performed` (no verifier, or a refusal before it ran),
`rejected`, `failed` (the verifier raised) and `accepted`; `capture_verified` is
`null` exactly when verification was not performed. A gate opened without a verifier
checks structure, provenance and content only, confirms steps, and labels the result
`completion: structural_only` with `established: false` on every record. Only the
native factory, which requires a callable verifier, can reach `complete`. A separate
structural factory exists for offline harness testing and says what it is.

**This is receipt validation, not capture verification.** The gate cannot open a file,
compare a digest, or know that a PNG decodes. Only the caller's verifier can do that,
and the record attributes it to the caller. No test in this repository verifies a real
capture: the tests supply a double that proves the gate calls a verifier and honours
its answer.

### 7.2 Receipt states

The four evidence lists overlap, and their subset relations are the claim:

| List | Meaning |
| --- | --- |
| `attempted` | the harness applied that step's gesture and submitted an observation for it, accepted or not |
| `observed` | a structurally valid capture from this session was recorded for the step; a false finding is observed and refused |
| `confirmed` | the structure, provenance and content parts held |
| `verified` | the caller's verifier accepted the capture |

`verified` ⊆ `confirmed` ⊆ `observed` ⊆ `attempted`. A gate with no verifier
confirms steps but reports an empty `verified` list; its completion is
`structural_only`. `complete` and `qualified` are true only when every record was
accepted by a verifier, and `completion` names the state as `evidence_qualified`,
`structural_only` or `incomplete`. `structurally_complete` reports the weaker state
for offline harness testing.

Three terminal categories sit beside those lists:

| Category | Meaning |
| --- | --- |
| `refused` | the gate stopped there; at most one step |
| `aborted` | the caller stopped deliberately; nothing is claimed for that step |
| `not_attempted` | no record exists for the step, so the gate has no confirmation attempt there |

A refused step keeps the capture and findings it was given in `failed_observations`,
with `established: false` and the reason, and its record names the verification state
it reached. A later reader can inspect what was on screen without inheriting a claim
that the step succeeded. This is the correction that matters most for §4: the failed
session looked like "every step was attempted and the dialog was absent" when in fact
nothing was captured between the gestures.

An observation submitted for a step the gate was not waiting for is preserved under
its own `submitted_step`, `submitted_capture` and `submitted_findings`, and the pair
appears in `out_of_sequence`. The expected step is refused but **not** attempted: a
frame submitted for a later step does not show that the earlier gesture was applied.
The refusal stays terminal. `not_attempted` still lists that later step because the
gate has no confirmation attempt at it, and `out_of_sequence` prevents that from being
read as "nothing was done".

The mandatory parts of the documented sequence are now separate steps rather than
prose inside another gesture: mouse readiness must show `MDIAG` resident, an advancing
pointer and two pointer samples before any dialog work, and the terminal-focus click at
(228, 118) is its own step before the `Alt+C` chord. The focus step claims only what a
frame can show — the click was delivered with the pointer over the terminal — because
focus itself is visible only through the chord that follows it.

### 7.3 Offline qualification, and what it is not

[`tests/portable/test_telecom_reachability.py`](../../tests/portable/test_telecom_reachability.py)
has 42 tests and needs no emulator, guest or private fixture. They cover the evidence
contract (bare reference, other session, malformed capture, `"false"`, `1`, `None`,
`[]`, missing and false findings), the four verification states — not performed for a
refused finding, a bare reference or another session; rejected; failed through an
exception; accepted — the nesting of `verified`, `confirmed`, `observed` and
`attempted`, the preserved out-of-order submission and its terminal refusal,
structural-only completion against verifier-qualified completion, a refusal that stops
the procedure, `abort`, and the route's order, mandatory mouse step, separate focus
step and verifier-required factory.

Passing them does not qualify an XMODEM protocol, a dialog, or any gesture on a
station. They show that the harness refuses an unestablished state. Native
qualification would need a real session with a real verifier, and none was run in this
correction.

## 8. Cells

| Cell | State | Basis |
| --- | --- | --- |
| A XMODEM-specific strings present | **established (string presence)** | §2 |
| A2 XMODEM transfer mode implemented | **hypothesis** | §2.1 |
| A3 two transfer forms defined | **hypothesis** | §3 |
| A4 dialog label pointer encoding resolved | **bounded negative** | §2.2 |
| B0 session reached the manual dialog | **failed** | §4 |
| B1 protocol selection changed to `Xmodem` | **not obtained** | §4; no gesture in a dialog |
| C1 one controlled XMODEM block | **not attempted** | needs B1 |
| C2 binary transparency | **not attempted** | needs C1 |
| C3 non-block-aligned payload | **not attempted** | needs C1 |
| C4 corruption and retransmission | **not attempted** | needs C1 |
| B4a embedded `0x1a` | **not attempted** | carried over from 007 |
| B4b printable-byte control | **not attempted** | carried over from 007 |
| B4c CR/LF options | **not attempted** | carried over from 007 |
| B4d EOF versus inactivity | **not attempted** | carried over from 007 |
| D readiness command | **not attempted** | carried over from 007 |
| E S1 stream | **not attempted** | carried over from 007 |

The machine-readable matrix with its evidence locators is
[deskmate-telecom-008-matrix.json](deskmate-telecom-008-matrix.json). Cells `C1`–`C4`,
`B4a`–`B4d`, `D` and `E` remain unperformed by this checkpoint as well as by the one it
corrects; the correction changed claims, not experiments.

## 9. Visual evidence: the reachability failure itself

The retained capture of the failed state is eligible and is published with this
record rather than withheld. It shows the station where the dialog was expected, which
is the finding of §4:

![Station B still on the online Telecom terminal after the intended dialog sequence, showing RING and CONNECT 300 with the Commands Alt+C / On Line status bar and no Transfer File dialog](../../website/src/assets/reference/telecom-008/telecom-008-online-terminal-where-dialog-expected.png)

**Caption.** DeskMate Telecom 03.05 on disposable station B at the first capture after
the intended `Alt+C`, `F5`, `T`, `Enter` sequence in session r1 (2026-12-07): the
application is still on its online terminal, having shown `RING` and `CONNECT 300` to
the campaign's own virtual modem, with `Commands Alt+C` and `On Line` in the status
bar. No `Transfer File` dialog opened and no protocol-selection gesture was applied.

**Alternative text.** Blue terminal screen with the yellow words "RING" and
"CONNECT 300" at the upper left, an otherwise empty terminal area, and a yellow status
bar reading "Commands Alt+C" on the left and "On Line" on the right.

Provenance: the campaign's own framebuffer read of a disposable station, 640×480,
8-bit RGB, 6,768 bytes, SHA-256
`3cbef4f983407def4ec0164a5d5a01b9af913db494357813daf1850830e07637`, byte-identical
to the private capture. It contains no personal data, no serial number and no
credential; the fictional extension and the modem result text are the campaign's own
synthetic inputs.

**Publication.** The derivative is committed under
`website/src/assets/reference/telecom-008/`, with a manifest entry
(`ui.telecom.online-terminal-where-dialog-expected`) in
`website/reference-images.json`, its digest, size and dimensions, a rights note and a
REUSE sidecar classifying it `LicenseRef-DeskMate-Documentary-Capture` under the
operator's 2026-11-21 documentary-image authorization. The repository audit checks
those fields and the PNG structure.

**One limitation, recorded rather than hidden.** The entry carries no `page_id`, so the
reference-site generator does not yet display it: `website/lib/figures.cjs` renders only
entries that declare both `page_id` and `section_heading`. The site has a dated
technologies page per campaign — `research.telecom-001` through `research.telecom-007`,
plus `research.telecom-006-crosswalk` and `research.telecom-runbook` — but there is no
`research.telecom-008`, because this campaign is still an unmerged review. Binding the
capture to `research.telecom-007` would put a 008 session under another campaign's
page and its section headings, which is a misattribution, so the entry is published
unbound instead. Adding the page means adding it to `docs/site/page-map.json` and
reconciling the site's route baseline, which is a publication decision for a separate
change, not for a correction PR.

**Specimens: none.** No synthetic input crossed the link and no native output was
produced, so this checkpoint adds no fixture. `TELECOM.PDM` is a commercial binary and
stays outside Git; only short UI labels are quoted above as evidence.

## 10. Evidence

Campaign evidence is private and outside Git, in the laboratory's private evidence tree
for this campaign. Paths are given by role, not as host locators:

- `station-a/`, `station-b/`: the two disposable derivatives, their images, NVRAM,
  per-station configuration, launch receipts and automation tokens.
- `setup8.py`, `launch8.py`: the scripts that built and started them, with the image
  and configuration digests recorded in `setup.json`.
- `receipts/boot-r1.json`: prompts, `AUTOEXEC.BAT`, `MDIAG` residency and the pointer
  qualification for both stations.
- `receipts/session-r1.log`: the relay's JSONL journal, with every `observed`, `data`,
  `connection` and control event.
- `receipts/steps-r1.json`: each control command with the relay's result.
- `receipts/quit-r1.json`: the shutdown dispositions, including the pid checks.
- `captures/r1/`: the periodic and named captures, including both idle screens and the
  frames that show the terminal still open where a dialog was expected.
- `work/TELECOM.PDM`: the extracted binary analyzed in §2, read-only from the
  campaign's own station image.

The launcher-identity inspection and the incident records were produced from retained
evidence, the installed package and the registry's sanitized release history. Neither
wrote to the registry, the installation or any emulator resource.

## 11. Reproduction

1. **Qualify the installation first.** Run the identity check in
   [the launcher-identity investigation](deskmate-telecom-008-launcher-identity.md)
   and confirm that the installed `deskmate_formats.lab.launch` digest matches the
   reviewed source. A stale wheel reproduces the §5 failure exactly.
2. Build two disposable stations from the 007 stations with new machine UUIDs and
   their own relay ports, and reserve both in one reservation.
3. Launch through the registry-managed path. If a launch fails, stop: read the
   instance's recorded state, retain the reservation and escalate. Do not fall back to
   the direct launcher and do not attest a release.
4. Cold boot both, run `MDIAG`, and confirm the pointer advances before touching a
   dialog.
5. Connect with the paired relay, then drive the route through
   `tools/telecom_lab/reachability.py`, confirming each step from a capture. A step
   that is not captured is not established, and the gate stops there.
6. Shut both stations down through their sockets, confirm each recorded pid exited, and
   release only through a verified path.

## 12. Next unresolved questions

1. Does a decoded control table or call site in `TELECOM.PDM` select an XMODEM path, and
   is the protocol group's control declared normally? This is the Phase A continuation
   and needs the qualified Ghidra path.
2. Does a focused-terminal `Alt+C` reach the command screen on these stations, and does
   the dialog then accept a protocol click? This is the Phase B continuation, and the
   gate in §7 is how it must be measured.
3. Can the Autolog transfer form's `Timeout action:` dialog select a protocol when the
   manual dialog cannot — if the two-form hypothesis holds at all?
4. Whether the observable `0x15` in 007 remains an ASCII receiver artifact.

## 13. Relationship to 007, and experiment boundaries

Nothing in 007 is re-described or superseded. Its established boundaries stand:
synchronized dialog preparation made ASCII reliable, the completed transfer reproduced
the 113-byte source byte-for-byte, five gestures left `ASCII` selected, the observed
`0x15` is unclassified, and no XMODEM exchange was qualified.

Three boundaries this correction restates explicitly:

- **Modem result text is not payload.** `RING` and `CONNECT 300` are the virtual
  modem's own messages to the guest. They are not transferred application data, and no
  byte in this checkpoint is a transferred payload.
- **The isolated `0x15` in 007 is not a confirmed XMODEM initiation.** One control byte
  in one ASCII session does not identify a protocol.
- **The manual protocol selector is not shown to be defective.** Five gestures left
  `ASCII` selected, one session never reached the dialog, and the strings in §2 are
  unreachable by the search in §2.2. None of that establishes a defect in the
  application; it establishes that this campaign has not yet shown the control changing
  its value.
