# Interaction procedure library

These procedures complement the [graphical automation runbook](../research/graphical-automation-runbook.md).
The register supplies scoped observations; the runbook supplies qualified guest
input delivery. Neither justifies executing an unverified state transition.

## Recipe template

- ID, status (provisional, qualified on named profile, or superseded)
- Applicable profile IDs and explicit exclusions
- Starting state, synthetic fixture identity, expected results, and preflight
- Steps: action intent, supported input method, precondition, expected state,
  observation used to verify the transition, and recovery if it differs
- Successful end state and independent result oracle
- Cancellation/negative control, preservation of originals, and side effects
- Evidence locator, exact edition/configuration, repetitions, limitations

Record exact scan codes/key names or pointer coordinates only after qualification.
Portable automation should assert observed states, not substitute fixed delays
or a blind click sequence for evidence. Prefer semantic checks, verified
visual states, or other existing qualified observations. Do not treat a
successful click or accepted keystroke as proof of a successful application
operation. Keep application-specific logic out of generic input transport.

## FILER-FIND-001 — Find Records (provisional)

Basis: operator report, 2026-12-15, Filer under DOSBox-X on macOS; exact versions
and mouse driver are unknown. The earlier
[FR-01D experiment](../research/filer-index-allocation-20261214.md) did not
establish successful Find or Sort results. This is an investigation recipe,
not a validated key sequence or lab test result.

| State or action intent | Expected state to verify |
| --- | --- |
| Open Find Records on a controlled synthetic database | Dialog is present; initial field, operator, and focus recorded |
| Navigate Fields using the keyboard | Intended field is selected; actual navigation keys and highlight recorded |
| Select an applicable operator other than None | Value control becomes available for that field (compare None control) |
| Enter a known test value | Value editor accepts the appropriate field type; displayed value agrees with intended input |
| Select From… to… | Second value control becomes available; both bounds can be independently entered |
| Return to a non-range operator | Second input is unavailable; document whether previous value is retained or cleared |
| Accept an equality or range search | Verify record identities and count against an independent synthetic-data oracle |
| Cancel an independent control trial | Verify cancellation behavior and any file/state changes; do not assume no write |

Compare at least two distinct available field types, a positive and negative
match, and both range boundaries. Record inclusivity rather than assuming it.
Record actual navigation, focus, selection, edit, accept, and cancel keys.
If a field does not accept text, check field type, operator, enablement,
focus, and input delivery before classifying it as an automation defect.
Verify behavior independently in the designated 86Box campaign; a Mac
DOSBox-X report is not a qualification of the 86Box socket.

## SELECTOR-SCROLL-001 — wheel navigation (provisional)

The operator reported wheel navigation in the Fields selector and similar
DeskMate selectors with the DOSBox-X guest mouse setup. Test keyboard
navigation as the comparison, record whether focus/pointer position matters,
whether scrolling moves the viewport or selection, and whether behavior
changes with mouse driver, emulator, or runtime. Establish the event path
before attributing it to DeskMate itself. Absence of wheel support in another
environment does not invalidate the reported observation.

## SORT-001 — Sort dialog (unassessed)

Retain the FR-01D blocker as a separate unsolved workflow. Establish actual
selection and activation prerequisites, using the qualified Find/selector
patterns only when observed to apply. Verify persistent ordering and index
structure in an eligible synthetic saved file, including reopening, rather
than inferring success from dialog dismissal.

For generalization, choose a representative second application with the same
suspected control and an identified runtime. Record both matches and departures;
do not claim general conformance from the appearance of its dialog.
