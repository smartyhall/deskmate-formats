# DeskMate interaction conventions

Status: research scaffold, 2026-12-15. Not an established interface specification.

DeskMate is a coherent application environment, not just a collection of file
formats. This workstream identifies conventions shared by its applications,
preserves variations, and translates verified workflows into reusable laboratory
procedures. It also studies programs distributed with, launched from, or marketed
for DeskMate that implement a different interaction model.

The objective is to avoid repeatedly rediscovering the same control behavior
while keeping genuine application, release, and runtime differences visible.

## Research products

- [Convention and conformance register](register.json): machine-readable
  questions, scoped observations, runtime candidates, and per-application
  coverage. It is a descriptive research register, not executable automation.
- [Interaction procedure library](recipes.md): qualified native procedures for
  DeskMate dialog keyboard conventions, Filer Find Records and Filer Sort
  Records, plus the operator-reported and native selector-scroll comparison.
- Future human-readable interface reference: independently authored descriptions,
  keyboard/mouse equivalents, representative verified visual evidence, and
  application-specific exceptions. Publish to the reference site after evidence
  review and editorial integration; this scaffold does not change site routing.

Reuse the existing [graphical automation runbook](../research/graphical-automation-runbook.md)
and its [qualification evidence](../research/graphical-input-qualification-001.md)
rather than copying controller commands here. Cross-reference the
[ecosystem catalog](../ecosystem/README.md) for exact product editions and
the [archival research 009 report](../research/archival-research-009-20261215.md)
for documentary leads. The native [DIALOG-INPUT-001 report](../research/dialog-input-001-20261215.md)
establishes the keyboard Find and Sort sequences and their evidence limits;
the [archival dialog, component and event API reference](../research/archival-dialog-event-api-009.md)
supplies documentary context for tab order, component actions and the Mouse
Manager. The [FR-01D report](../research/filer-index-allocation-20261214.md)
retains the earlier blocked attempts as history. The operator-reported
DOSBox-X wheel behavior and the probable DOSBox-X wheel-to-key mechanism are
kept distinct from verified native keyboard behavior.

The FR-01F report records directly enumerated Filer Find membership, typed
comparison semantics and dialog interaction probes as
[observations](register.json) `OBS-018`–`OBS-023`; it distinguishes general
dialog and selection conventions from Filer-specific masks, operators and
traversal keys.

## Taxonomy and evidence

| Layer | Questions to record |
| --- | --- |
| Environment | Desktop, menu activation, accelerators, navigation, focus order, modal state, selection, acceptance/cancellation, and pointer conventions |
| Reusable control | Selectors, lists, single/multiple selection, entry fields, type-specific editors, disabled states, scrolling, buttons, and range inputs |
| Application | Workflows and domain-specific controls; compare against a named reusable convention instead of assuming conformity |
| Runtime | Actual underlying framework, integration with DeskMate, alternative runtime, DOS launcher-only, or unknown; identify each edition independently |

A familiar appearance or a DeskMate desktop icon does not establish the runtime.
Likewise, a different UI is not a defect or an automatic indication of an
alternative runtime. Record where a variant departs, what works instead, and
why, if evidence permits.

Record positive and negative observations with the application edition,
DeskMate/runtime version, machine and display mode, emulator/build, mouse
driver/version/protocol where relevant, preconditions, exact input sequence,
before/after control states, expected and observed results, source kind,
durable locator, and limitations. Use null for unknown values; never infer
configuration or a keyboard shortcut from a similar dialog.

Evidence labels in the register:

- `operator-reported`: firsthand operator report, not independently reproduced
  or a controlled result of this campaign.
- `native-observed`: reproducible native experiment with identified scope and
  durable evidence.
- `documented`: page-verified documentation or exact header evidence; not proof
  of native behavior.
- `static-supported`: identified program or runtime artifact and bounded static
  analysis; do not promote to observed behavior.
- `hypothesis`: proposition or unresolved lead, not evidence.

Store contradictions and failed attempts alongside successful tests. Where a
result is version-, driver-, or application-specific, do not extrapolate it
to a universal DeskMate convention.

## Register contract (provisional version 1)

`conventions` entries have stable IDs, a layer, description, and observations.
Each observation names a profile and evidence kind; a source locator and
limitations are required. A candidate convention with no observations is
unassessed, not known absent. A single application observation does not establish
an environment invariant.

`profiles` identify a specific app/runtime/configuration or a named candidate
whose version and runtime may be unknown. Reuse profile IDs for further
observations only when the configuration is actually matched; create another
profile rather than silently overwriting differences.

`assessments` join a profile and convention. Allowed dispositions:
`unassessed`, `reported-match`, `reported-variation`, `observed-match`,
`observed-variation`, `not-applicable`, `inconclusive`. A match means the
specific proposed behavior, not conformance to all of DeskMate. Native
dispositions must cite matching observations. Absence of an assessment means
unassessed. A deviation is descriptive, not a compatibility score. No numeric
conformance percentages until a defensible sampling method exists.

`runtime_assessment` distinguishes a runtime identification from behavioral
conformance. Treat an operator-reported identity as a lead until verified
against the exact edition's artifacts. Cross-reference ecosystem IDs and
source locators when available; do not duplicate package inventories here.

## Initial research priorities

1. DIALOG-INPUT-001: validated Find/Sort prerequisites and focus; its native
   observations and qualified recipes are incorporated here (`OBS-008` to
   `OBS-015`), and no second dialog campaign is needed for those results.
2. Archival Research 009: its dialog, component and event API reference is
   linked as documentary context beside the native evidence; its two
   provisional items still need a targeted native test if they matter.
3. Interaction Conventions 001 (future campaign): establish a comparison
   baseline across identified DeskMate releases and a small representative
   set of first- and third-party applications; characterize meaningful
   exceptions, including the operator-reported AOL/GEOS edition when identified.
4. Expand coverage incrementally using results of already authorized native
   campaigns, and only then publish a consolidated public interface reference.

This scaffold is an integration target for the two active campaigns, not a
request to rerun either. Campaigns can submit independently owned evidence
reports first; consolidate into the register after review. Do not edit other
campaigns' live branches, reserve their resources, or launch emulators from
this documentation task. The normal [contribution protocol](../../CONTRIBUTING.md),
[evidence policy](../evidence/README.md), [licensing](../../LICENSING.md), and
[emulator ownership rules](../research/emulator-resource-ownership.md) apply.

Publication boundary: independent descriptions, approved evidence locators,
and appropriately reviewed representative screenshots may be published;
original binaries, manuals, private captures, raw memory, and installed
media remain private under existing project rules.

Scaffold campaign receipts:
[startup](../evidence/agent-usage/chatgpt-interaction-conventions-skeleton-001-20261215-startup.json)
and [completion](../evidence/agent-usage/chatgpt-interaction-conventions-skeleton-001-20261215-completion.json).
