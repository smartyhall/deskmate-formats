# Interaction procedure library

These procedures complement the [graphical automation runbook](../research/graphical-automation-runbook.md).
The register supplies scoped observations; the runbook supplies qualified guest
input delivery. Neither justifies executing an unverified state transition.

The procedures below consolidate the native [DIALOG-INPUT-001 report](../research/dialog-input-001-20261215.md)
and cite the documentary [dialog, component and event API reference](../research/archival-dialog-event-api-009.md)
as context. The native results qualify one profile (`filer-dialog-305-86box`).
The operator's DOSBox-X observations remain separate operator-reported evidence;
they are not silently attributed to the 86Box profile or to DeskMate itself.
Documentary statements are not native proof.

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

## DIALOG-KEYBOARD-001 — menu, focus and activation conventions

**Status:** qualified on `filer-dialog-305-86box` for Filer 3.05 menu, Find and
Sort dialogs. Not a universal DeskMate interface specification.

**Profile:** `filer-dialog-305-86box` — Filer 3.05, DeskMate 3.05.00, MS-DOS
5.00, 86Box automation build, 86Box standard PS/2 mouse with Logitech Mouse
Driver V6.00, keyboard-only input after mouse-readiness preflight.

**Exclusions:** the operator-reported DOSBox-X profile
(`filer-dosbox-x-operator-20261215`) was not version-matched or reproduced on
macOS. Other applications, releases, dialog types and runtimes are unassessed.

**Starting state and preflight:** a disposable clone of the mouse-ready base
(`ca557599bb0b6b7ef9169d378bab65f8d52c0dcb54f9f797ca49b1f3b31aefa9`), guest
`MDIAG` and pointer readiness passed, then keyboard-only input. Use synthetic
fixtures; preserve the source fixture and extract the saved guest image for an
independent byte check.

| State or action intent | Expected state to verify | Recovery if it differs |
| --- | --- | --- |
| Open a menu with its function key (`F4` for Filer Records) | Menu opens with **no item selected** | Capture the screen; do not press Enter yet |
| Count actionable `Down` presses from the unselected menu | Highlight is on the intended item; separators are skipped. Filer Records: 1 Add, 2 Delete..., 8 Find..., 9 Sort..., 10 Count | Re-open the menu or move to the verified item; never Enter on an unverified count |
| Move focus through controls (`Tab`, `Shift+Tab`, arrows) | Focus indicator moves; a radio focus change alone does **not** change the yellow selected dot | Take a screenshot; use Space to commit radio selection |
| Activate a focused button or radio | Space selects a radio or toggles/toggles the focused button; Enter activates the default/OK action | Check that focus is on the intended control before Space or Enter |
| Reach an enabled text control | Select the required field and a non-None operator before typing into Find Value | Check field, operator and focus; typing into disabled Value is ignored |
| Execute an operation with Enter | Predicate line or resulting state is visible; wait at least 3,000 ms for Find | Confirm screen text or saved bytes, not just dialog dismissal |
| Close and save with Esc | Filer closes and saves when Esc closes the application | Extract the latest image; compare saved hash and structure |

**FR-01F shared dialog convention observations (2026-12-17):** native Filer
Find probes confirmed that Tab moves from Fields/Operators through enabled
Value controls and then OK and CLEAR; the second Value is reachable only for
`From... to...`; the predicate line commits typed Value text when focus leaves
the Value control; an empty required Value (a blank range second bound or a
blank masked numeric Value) is rejected with `You must enter a value in the
edit field.`; and Enter with operator `None` selected closes the dialog
without executing a predicate or showing a Count box. These are general
candidates for modal dialog behavior (focus order, commit-on-leave, required
Value validation, default-button activation), measured on one Filer 3.05
profile only; Filer-specific masks, operator order and field labels remain
application behavior. Register observations `OBS-018`–`OBS-020`.

**Documentary context (not native proof):** `DIALOG_BOX.pCmps` gives the Tab
order; Tab moves down and Backtab up; a focus change alone does not return from
`dlg_run`; `dlg_run` returns the component return code while
`DIALOG_BOX.return_value` carries the action code; Space toggles focused
buttons; OK and CANCEL use Return and Esc; radio columns follow the documented
left-to-right arrow order (`archival-dialog-event-api-009.md` sections 1–4;
printed pages 8-1, 8-2, 8-6, 8-9 and 4-7/4-8/4-34). The `CMP_NO_TAB` set versus
OR form remains provisional in that reference. The reference ran no native
application.

**Negative controls and limits:** an unverified `F4`, Down x2, Enter selected
Delete and removed a record from a disposable synthetic fixture; retain such
failed attempts as navigation hazards. Only arrow navigation was verified in
the Fields selector. The profile and fixture scope limits apply; do not
generalize to all DeskMate dialogs.

**Evidence:** [native report](../research/dialog-input-001-20261215.md),
[register](register.json) observations `OBS-008` and `OBS-009`,
[documentary reference](../research/archival-dialog-event-api-009.md).

## FILER-FIND-001 — Find Records

**Status:** qualified on `filer-dialog-305-86box`. Supersedes the earlier
provisional investigation recipe. The earlier FR-01D blocked claim is retained
as history in [the FR-01D report](../research/filer-index-allocation-20261214.md).

**Profile and exclusions:** `filer-dialog-305-86box` only. The operator report
that Find is keyboard navigable in DOSBox-X is separate `operator-reported`
evidence in `OBS-001`; it was not reproduced on macOS.

**Starting fixtures and expected results:**

| Fixture | SHA-256 | Predicate | Expected |
| --- | --- | --- | --- |
| `qrecord-native-group-21-20261214.fil` | `cf6c6bb627353566c0df74638c4848614564cfca234260e6a264d90ff57a3942` | `FTXT_A` Equal `R020` | 1 selected of 21; saved bytes unchanged |
| same | same | `FTXT_A` From `R020` to `R025` | 6 selected of 21; saved bytes unchanged |
| `carmaint-three-row-20261129.fil` | `66f8e28b82631ba2211db27665bde0c447e73e99d63b555c854311577ff8c340` | `Car` Equal `ZULU7Q9` | 1 selected of 3; saved bytes unchanged |

**Steps:**

1. Preflight as in `DIALOG-KEYBOARD-001`; open Records with `F4`, move eight
   Downs to `Find...`, verify the highlight, and press Enter.
2. The Fields list has focus. `Down` selects the first field and each further
   `Down` selects the next; the list scrolls past the visible rows. `Tab` or
   `Right` reaches the Operators group.
3. The group starts on selected `None`. `Up`/`Down` move internal focus without
   changing the selected dot. `Space` selects the focused operator. From
   `None` upward the order is `From... to...`, `Greater or equal`,
   `Less or equal`, `Not equal`, `Equal`.
4. `Tab` reaches the first enabled Value control. Type the known value. For
   `From... to...`, `Tab` reaches the second Value control. Verify the
   predicate line before executing.
5. `Enter` executes; wait at least 3,000 ms. The predicate line reports the
   field and operator.
6. Count with `F4`, ten Downs, Enter. Verify the full message text, for example
   `1 records are selected out of the 21 in the file`.
7. Cancel or close, stop the guest, extract the saved fixture and compare its
   SHA-256 with the source. Find left the file byte-identical in all three
   verified sessions.

**Field-dependent Value controls:** width and edit mask are field-specific.
CARMAINT `Date` inserted slashes into `20261105` (`20/26/1105`); the `N` field
`Next Scheduled :` accepted `AB12`, so numeric-only rejection is **not**
claimed. The operator claim that the Value control changes with the field's
data type is confirmed for width and edit mask and narrowed for numeric
enforcement. Documentary context: `CMP_EDIT` fields in
`archival-dialog-event-api-009.md` section 2; no automatic numeric validation
is established there.

**Independent oracle and side effects:** native Count message, predicate line,
and unchanged saved SHA-256. The failed first equality attempt selected Delete
(`F4`, Down x2, Enter) and saved 20 records; that is a menu hazard, not a Find
result. `PageUp`/`PageDown` did not scroll the Fields selector in this test;
only arrows were verified.

**Evidence:** [native report](../research/dialog-input-001-20261215.md),
captures under `website/src/assets/reference/dialog-input-001/`, trials
`verify-find-equal-kbd`, `verify-find-range-kbd`, `verify-carmaint-find`,
`probe-carmaint-types`; register observations `OBS-011`–`OBS-014`.

**FR-01E selection-count observations (2026-12-15):** on the mixed 21-record QRECORD
database, native Find count message boxes reported 3 of 21 for `FTXT_A` equal
`ALPHA`, 18 for not equal, 6 for `From R020 to R025`, 5 for `Greater or equal
R024`, and 4 for equal `DUPL`; unsorted and sorted range copies both reported 6
and saved byte-identically. These counts are consistent with case-insensitive
equality for `Alpha`, `ALPHA`, and `alpha`, complement inequality, inclusive
`R020`–`R025` endpoints, collation-wide text comparison covering `R024`, `R025`,
`R026`, `ZOO`, and `zz`, and all four `DUPL` records; the harness recorded only
counts, so selected-row membership, endpoint inclusion and comparison routine
were inferred from counts and candidate values, not enumerated. On the six-row
CARMAINT example, Date `From 01022026 to 11052026` (mask `01/02/2026` to
`11/05/2026`) reported 2 of 6 (consistent with inclusive endpoints `CASEA` and
`CASEB`), and Mileage `Greater or equal` typed `10` reported 3 of 6 (consistent
with including stored `9`, leaving numeric versus lexical/scaled comparison
unresolved); selected rows were not enumerated and empty-value `Comments`
equality did not execute. Find alone, reopened Find and sorted-range Find saved
the candidate byte-identically. After Find equal `DUPL` reported 4 of 21, Ctrl+E
added one record (ID 37, 22 records saved) and Ctrl+Delete removed only the
current record (ID 18, 20 records saved, one `0x44` retired row), showing Find is
not a bulk filter for these mutations. See
[FR-01E report](../research/filer-index-reconstruction-20261215.md), captures
under `website/src/assets/reference/format-fr01e/`, register observation
`OBS-017`.

**FR-01F direct membership and comparison findings (2026-12-17; backward
follow-up 2026-12-18):** after Find, keyboard-only `Ctrl+First`, `Ctrl+Next`,
`Ctrl+Previous` and `Ctrl+Last` traverse only selected records, skip nonselected
rows and saturate at both ends without wrapping. On the 16-record membership
fixture, `FTXT_A` Greater or equal `T09` reported 8 of 16 and forward traversal
enumerated membership `T09`–`T16` in physical order
`T11,T14,T09,T12,T15,T13,T16,T10`; on the natively sorted save the same
membership traversed in sorted order `T09`–`T16`. Dedicated backward follow-up
trials exercised `Ctrl+First` followed by `Ctrl+Previous` and ten
`Ctrl+Previous` presses from `Ctrl+Last`. On the unsorted fixture `Ctrl+First`
showed `T11` and `Ctrl+Previous` stayed on `T11`; from `Ctrl+Last` `T10` the
previous presses traversed `T16,T13,T15,T12,T09,T14,T11` (the complete set in
reverse order) and stayed on `T11` on the eighth, ninth and tenth presses. On
the sorted save `Ctrl+First` showed `T09` and `Ctrl+Previous` stayed on `T09`;
from `Ctrl+Last` `T16` the previous presses traversed `T15,T14,T13,T12,T11,T10,T09`
and stayed on `T09` on the three extra presses. Lower-bound saturation was
directly observed on both fixtures without wrapping. Record membership, Count,
forward/backward traversal order and display order are distinct. On the 13-row
CARMAINT comparison save, directly
enumerated membership established that K-column text is case-insensitive,
inclusive and blank-below-nonblank; masked numeric-looking K columns Mileage
and Cost compare raw stored strings lexically (Greater or equal `10` selected
`R02`–`R10` including stored `2`, `5`, `9`; Less or equal `20` included `100`
and `1000`; range `10`–`20` selected `2`, `10`, `20`, `100`, `1000`, `11`);
kind N `Next Scheduled :` compares numerically and inclusively (Greater or
equal `10` selected `10`, `20`, `100`, `200`, `1000`, `11`; range `10`–`20`
selected `10`, `20`, `11`); and Date with its MM/DD/YYYY mask compares raw
stored MMDDYYYY strings lexically, not chronologically (`<= 01022026` included
`01012027` and `01012028`; `>= 01012027` included `01022026` and `12312026`;
range `01012027`–`12312027` included 2026 rows and 2028-01-01; equal endpoints
selected `R02` only). Every Find left the saved bytes unchanged. Tab order and
validation probes are recorded above. See
[FR-01F report](../research/filer-selected-comparisons-20261217.md), captures
under `website/src/assets/reference/format-fr01f/`, register observations
`OBS-018`–`OBS-022`.

## FILER-SORT-001 — Sort Records

**Status:** qualified on `filer-dialog-305-86box`. The earlier FR-01D empty-order
measurement remains historical evidence in
[the FR-01D report](../research/filer-index-allocation-20261214.md).

**Profile and exclusions:** `filer-dialog-305-86box` only. General collation,
multiple keys, other releases and other applications were not measured.

**Starting fixture:** `qrecord-native-group-42-desc-20261214.fil`
(SHA-256 `da5a12943edaecfd48c4cac287173a0f9eb0affa364f02d882cde0891330f6f3`),
a synthetic 42-record QRECORD database whose DATA descriptor declares sort
ordinal `1`.

**Steps:**

1. Preflight as in `DIALOG-KEYBOARD-001`. Open Records with `F4`, move nine
   Downs to `Sort...`, verify the highlight, and press Enter.
2. Initial focus is the Fields list. `Tab` moves to `Add to Sort`, then `OK`,
   then `CLEAR`.
3. To clear an existing Sort Order, Tab to `CLEAR` and press Enter. For this
   fixture the previous order was empty; the clear step was still performed and
   did not re-chunk the table.
4. `Down` selects the field (`FTXT_A`). `Tab` reaches `Add to Sort`; Enter adds
   the key. **Focus returns to the Fields list.**
5. `Tab` once reaches `Add to Sort`; a second `Tab` reaches `OK`. Verify the
   focus highlight. `Space` activates OK; the dialog closes and records sort.
6. `Escape` closes Filer and saves. Stop the guest, extract
   `DESKMATE/QRECORD.FIL`, and verify the saved bytes.
7. Independent oracle: compare with the published native fixture
   `tests/fixtures/application-generated/filer/qrecord-native-sort-42-20261215.fil`
   (8,192 bytes, SHA-256
   `47d25e6c1398053de1b732dd5acad571e61551399cbdf7fa450de7903c2e543e`), and
   reopen it through `filer.parse_bytes` and the Preservation Workbench. Verify
   42 records, DATA sort ordinals `[1]`, groups `21/21/0/0`, route `R035`
   (`52303335010000000000`), ascending keys `F7Q9`, `R016`–`R056`, and record
   IDs.

**Negative control:** a single `Tab` after Add lands on `Add to Sort`, adds no
second key and leaves the file unchanged at
`da5a12943edaecfd48c4cac287173a0f9eb0affa364f02d882cde0891330f6f3`; pressing
Enter there also did not complete the sort in the earlier attempt. Verify the
same saved hash before claiming success.

**Documentary context (not native proof):** component tab order, Space/Return
button activation and `EC_GO`/`EC_CANCEL` are documented in
`archival-dialog-event-api-009.md` sections 1, 2 and 4. The reference does not
document Filer's Sort allocation algorithm.

**Evidence:** [native report](../research/dialog-input-001-20261215.md), trial
`verify-sort-kbd2-20261215T072057Z-a4a940`, manifest entry and license sidecar
for `qrecord-native-sort-42-20261215.fil`, tests
`tests/portable/test_filer_sorted_profile.py::KeyboardSortSpecimenTest`; register
observation `OBS-015`.

**FR-01E reconstruction and lifecycle (2026-12-15):** the same 42 ascending
records sorted natively saved `20/22` with DATA and index pages equal to the
FR-01D incremental save (directory differs), while descending input reproduced
the DIALOG-INPUT-001 `21/21` fixture byte-exact; 101 stayed on one page as
`20/20/20/41`, 102 used pages `7→8` as `20/20/20/20/22`, and 85 descending saved
one page as `22/21/21/21`. Repeated Sort returned byte-identical input; clearing
Sort Order restored physical order and sentinel routes but left a native stale
directory tail refused by the strict reader. Add `R057` saved `20/23` (ID 58),
editing `R020` to `Z999` saved `19/23` (tuple moved to group 1 end), deletions
first/middle wrote one `0x44` retired row (`19/22`), deleting the last 22 tuples
of the 102 save removed index page 8 and saved 80 records as `20/20/40`, and
re-sorting after add or page deletion was byte-identical. All-`PRE` keys produced
only the full terminal prefix route; equal `DUPL`/mixed keys reversed input ID
order. See [FR-01E report](../research/filer-index-reconstruction-20261215.md),
fixtures `qrecord-explicit-sort-*`/`qrecord-sorted-*`, register observation
`OBS-016`.

**FR-01F long-prefix, ID and stale-tail boundaries (2026-12-17):** explicit
Sort of 42 keys sharing a 12-byte prefix (`ABCDEFGHIJKL00`–`41`) saved groups
`20/22` with group 0 route `41424344454647484901` (first nine key bytes
`ABCDEFGHI` + `01`); 42 keys with shared nine-byte prefix `SHAREDPRE` and
differing tenth byte A–E saved `20/22` with route `53484152454450524501`
(`SHAREDPRE` + `01`), so later key bytes do not enter the route and the shared
reader's ten-byte `index_prefix` matches. Native Filer opened a 230-record
candidate with IDs 16–245, added ten records `N01`–`N10` through Ctrl+E and
saved 240 live records with every one-byte ID 16–255 contiguous (groups
`41/41/41/41/41/35/0/0`, DATA pages `[6, 8]`, index pages `[7, 9]`, next-ID
token `00272` from candidate `00246`; counter rule not traced). The shared
Filer profile now accepts the bounded native stale directory residue left
when Sort Order is cleared (`02 03` or decimal ordinal tokens separated by
`01` ending `01 02 03`); the default shared profile remains strict and refuses
arbitrary or malformed tails. The writer is unchanged. See
[FR-01F report](../research/filer-selected-comparisons-20261217.md), register
observation `OBS-023`.

## SELECTOR-SCROLL-001 — wheel and keyboard navigation

**Status:** operator-reported wheel navigation; native comparison partial.
Preserve the reported observation and the verified native keyboard behavior as
different evidence.

**Operator report (`filer-dosbox-x-operator-20261215`):** the Fields selector
responds to mouse-wheel navigation in DOSBox-X on macOS with the installed DOS
mouse driver, and similar selectors elsewhere also respond; those other
applications are not identified. Exact DOSBox-X, DeskMate, driver and mouse
versions were not supplied or reproduced.

**Native 86Box observation (`filer-dialog-305-86box`, `OBS-010`):** the Fields
selector scrolls when Down moves the selection past visible rows; `PageUp` and
`PageDown` did not scroll it in this test. The base uses 86Box standard PS/2
and Logitech Mouse Driver V6.00 (1991-07-18), which has no wheel support. The
86Box automation protocol exposes mouse `dx`, `dy` and buttons only; it cannot
inject a host wheel event. The documentary reference records no wheel axis or
button identity in Mouse Manager (`ms_get_status` returns coordinates and
up/down `button_state`; `archival-dialog-event-api-009.md` section 5), but the
reference ran no application.

**Probable mechanism, not verified native wheel behavior:** DOSBox-X documents
`mouse_wheel_key`, which converts host wheel movement into arrow, PgUp/PgDn or
Ctrl-key presses; true IntelliMouse wheel support is disabled by default. The
most likely origin of the operator's scrolling is therefore DOSBox-X
wheel-to-key conversion plus ordinary DeskMate arrow handling, **not** a wheel
API in DeskMate and **not** the 1991 driver. This remains probable because a
direct wheel comparison is unavailable through the supported 86Box socket. The
configuration difference is recorded rather than erased, and absence of wheel
support in the laboratory does not invalidate the operator's report.

**Comparison procedure for a future qualified environment:** record exact
emulator, driver and mouse configuration; test arrow keys first; establish
whether the wheel produces key events before attributing the behavior to
DeskMate; keep focus/pointer position and viewport-versus-selection effects
separate; and retain both positive and negative observations.

**Evidence:** [native report](../research/dialog-input-001-20261215.md),
`probe-wheel-mechanism` trial, register observations `OBS-002` and `OBS-010`,
[documentary reference](../research/archival-dialog-event-api-009.md).
