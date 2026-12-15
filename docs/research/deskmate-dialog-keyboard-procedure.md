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

## Value controls

- A field must be selected and an operator other than `None` must be selected
  before the Value control accepts text.
- `Tab` reaches the first enabled Value control.
- The control is field-specific. Its width follows the field width, and a
  field can apply an edit mask. The CARMAINT `Date` field inserted slashes
  into typed digits; the `Next Scheduled :` `N` field accepted letters in the
  measured dialog.
- The second Value control is enabled only for `From... to...`; `Tab` reaches
  it after the first value.
- Type at a measured pace and take a screenshot of the predicate line before
  executing.

## Executing and verifying

- `Enter` executes Find or activates the focused default button.
- Results can appear after more than 800 ms. Wait at least 3,000 ms before
  concluding that nothing happened.
- Verify the result on screen and, where possible, verify the saved bytes.
  Find is read-only in the measured profile: the saved file should be
  byte-identical.
- To count selected records, open Records and use ten Downs, then Enter.
  Confirm the message text, not only the presence of a message box.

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
