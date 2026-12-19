# DeskMate dialog keyboard procedure

A reusable laboratory procedure for keyboard-only interaction with DeskMate
3.05 dialogs. It was measured on Filer 3.05 Find Records and Sort Records,
with a cross-check on Calendar Find Date. It describes observed behavior, not
a universal DeskMate API. The scoped register observations and qualified
recipes are in [the interaction register](../interaction/register.json) and
[recipe library](../interaction/recipes.md); the
[archival dialog and event API reference](archival-dialog-event-api-009.md)
supplies documentary context only, not native proof.

## Before the dialog

1. Start from a mouse-ready clone and run the guest diagnostic and pointer
   readiness check. Keyboard-only work still uses the same ownership and
   shutdown rules.
2. Record the base image hash, the installed controller identity and the
   emulated guest time.
3. Take a screenshot of the dialog before sending input. Confirm the title,
   the focused control and whether any control is disabled.

## Opening a menu item

DeskMate menus open with **no item selected**. `Down` moves through
actionable items and skips separators. Do not assume the menu remembers the
last item.

1. Press the menu key (`F4` for Records).
2. Count the Downs for the target item from the unselected menu.
3. Take a screenshot and confirm the highlighted item.
4. Press Enter only after the highlight is confirmed.

Measured Records positions: 1 Add, 2 Delete..., 8 Find..., 9 Sort..., 10
Count. A wrong count can delete a record; the menu is not a safe place to
guess.

## Fields list

- The Fields list normally has focus when the dialog opens.
- `Down` selects the first field and each further `Down` selects the next.
- The list scrolls when the selection passes the visible rows. In the
  measured Find dialog, arrows scrolled the list; `PageUp` and `PageDown`
  did not.
- `Tab` or `Right` leaves the list for the next control group.

## Radio group

- The group starts on the currently selected radio, often `None`.
- `Up` and `Down` move an internal focus among the radios. They do **not**
  change the selected yellow dot.
- `Space` selects the focused radio.
- If the selected operator is `None`, the Value control stays disabled and
  typing is ignored even when the control has focus.

Measured Find order from `None` upward: `From... to...`, `Greater or equal`,
`Less or equal`, `Not equal`, `Equal`.

Filer observation (FR-01F): pressing Enter in the Operators group while
operator `None` is selected dismissed the dialog back to the record view
without a predicate or Count message. Check the selected radio before Enter;
focus alone does not select it.

## Value controls

- A field must be selected and an operator other than `None` must be selected
  before the Value control accepts text.
- `Tab` reaches the first enabled Value control, then the second Value only
  when `From... to...` is selected, then the OK button, then CLEAR. With
  `Greater or equal`, Tab went from the first Value to OK and then CLEAR.
- The control is field-specific. Its width follows the field width, and a
  field can apply an edit mask. In the FR-01F probes the CARMAINT `Date` field
  inserted slashes into typed digits (`01022026` displayed `01/02/2026`),
  Cost displayed a currency mask, Mileage displayed `,  1.0` for typed `10`
  and rejected letters `AB` leaving the field blank, and `Next Scheduled :`
  (kind `N`) rejected letters `A` and `B` from typed `AB12` while keeping
  digits `1` and `2` displayed as ` 1.2`.
- The predicate line updates when focus leaves a Value control, not on every
  keystroke. Check the line after leaving the last Value and before executing.
- Required Values are validated on Enter: a blank second Value for
  `From... to...` or a blank masked numeric Value after rejected letters
  produced `You must enter a value in the edit field.` A valid nonblank mask
  value, such as Next Scheduled : ` 1.2`, executed the Find.
- Type at a measured pace and take a screenshot of the predicate line before
  executing.

These focus, commit-on-leave and required-value rules are candidate shared
modal-dialog conventions measured on one Filer 3.05 profile; the masks and
field-specific filtering remain application behavior. The register records
them as `OBS-018`–`OBS-020`.

## Executing and verifying

- `Enter` executes Find or activates the focused default button.
- Results can appear after more than 800 ms. Wait at least 3,000 ms before
  concluding that nothing happened.
- Verify the result on screen and, where possible, verify the saved bytes.
  Find is read-only in the measured profile: the saved file should be
  byte-identical.
- To count selected records, open Records and use ten Downs, then Enter.
  Confirm the message text, not only the presence of a message box.
- Filer observation (FR-01F, with 2026-12-18 backward follow-up): after Find,
  keyboard `Ctrl+First`, `Ctrl+Next`, `Ctrl+Previous` and `Ctrl+Last` traverse
  only selected records, skipping nonselected rows and saturating at both ends
  without wrapping. Forward traversal followed physical selected order
  `T11,T14,T09,T12,T15,T13,T16,T10` on the unsorted fixture and `T09`–`T16` on
  the natively sorted save. The follow-up directly exercised `Ctrl+First`
  followed by `Ctrl+Previous` (stayed on the first selected record `T11` or
  `T09`) and ten `Ctrl+Previous` presses from `Ctrl+Last`, which traversed the
  complete set in reverse order and stayed on the first selected record on the
  eighth, ninth and tenth presses. Selected membership, Count and
  forward/backward navigation and display order must be recorded separately.
  The traversal keys are Filer-specific; the general convention is recorded as
  `ENV-SELECTED-SET-NAVIGATION` in the interaction register.

## Sort Records

1. Open Sort with `F4`, nine Downs, Enter.
2. Initial focus is the Fields list. `Tab` reaches `Add to Sort`, then `OK`,
   then `CLEAR`.
3. To clear an existing order, Tab to `CLEAR` and press Enter.
4. `Down` selects a field.
5. `Tab` reaches `Add to Sort`; Enter adds the key. Focus returns to the
   Fields list.
6. `Tab` reaches `Add to Sort`; a second `Tab` reaches `OK`.
7. `Space` activates OK. The dialog closes.
8. `Escape` closes Filer and saves. Extract the image and verify the saved
   hash, sort ordinals, group occupancy and key order.

A single Tab after Add is not enough to reach OK. Pressing Space there adds
no second key and leaves the file unchanged.

## Calendar Find Date

The same focus and typing path works in Calendar. Clicking the date field
placed the caret; `End` plus eight Backspaces cleared the mask; typing
`11052026` displayed `11-05-2026`; a single OK click showed the schedule for
Thursday, November 5, 2026. This cross-check shows that the keyboard and
pointer paths share the same guest input delivery.

## Failure classification

Before calling a failure an input-delivery failure, check:

1. Is the control disabled because a prerequisite is missing?
2. Is the menu highlight on the intended item?
3. Is focus on the intended control, and does the control show a focus
   indicator?
4. Did the operator radio change its yellow dot, or only its focus?
5. Did the action need a longer wait?
6. Did the saved bytes change in the expected way?

Only after those checks should the session be classified as a delivery or
application failure.
