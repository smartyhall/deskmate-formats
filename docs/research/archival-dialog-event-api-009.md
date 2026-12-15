# DeskMate dialog, component and event API reference (campaign 009)

Status: documentary reference for the concurrent DIALOG-INPUT-001 laboratory campaign. It is built from rendered Technical Reference pages and exact shipped headers. No native application or emulator was run for this document. Static file offsets are not guest addresses.

## Evidence classes

- **Page image**: rendered Technical Reference page, inspected visually. Printed page numbers are given with PDF page numbers.
- **Exact header**: shipped `CSRCMPS.H`, `CSRBASE.H`, `CSRKEYS.H`, `CSRFORM.H`, `CSRVID.H`, `CSRCFG.H` or `DMDECL.H` from Development Disk 1.
- **Provisional**: a statement that depends on one wording or needs a native test.

`CSRFORM.H` is the graphics Form Manager resource header. It is not the Dialog Box Manager. Do not use its form header, tag list or stroke grammar to describe a dialog.

## 1. Dialog Box Manager

### Structures

`DIALOG_BOX` (`CSRCMPS.H` lines 61-83):

| Field | Meaning |
| --- | --- |
| `bStatRedraw` | static-area redraw flag |
| `return_value` | action code from the component that acted |
| `focus_index` | zero-based index into `pCmps` |
| `help_level` | help level |
| `pFrame` | `FRAME` pointer |
| `nStrings`, `pStrings` | static strings |
| `nBoxes`, `pBoxes` | static boxes |
| `nIcons`, `pIcons` | static icons |
| `nCmps`, `pCmps` | components in tab order |
| `pRFlags` | one redraw flag per component |

`FRAME` is a `MAPRECT` plus a title string. `STATIC_STRING` is an enabled flag, x/y, attribute and string. `STATIC_BOX` is a type, map rectangle and colour. `STATIC_ICON` is a map rectangle and icon pointer.

### Calls

- `dlg_draw(DIALOG_BOX *)` draws the frame and components.
- `dlg_draw_frame(FRAME *)` draws only the frame.
- `dlg_run(DIALOG_BOX *)` runs the dialog until a component acts.

### Return semantics

`dlg_run` returns the **component header return code** of the component that acted. The **action code** is placed in `DIALOG_BOX.return_value`. Treat the two fields separately. Printed 8-9 (PDF 300) gives this distinction; printed 8-1 (PDF 292) is looser and says the most recent component return code is returned and also stored.

A focus change alone does not return. The dialog returns only on a component action. Tab order is the order of `pCmps`; Tab moves down and Backtab moves up. `focus_index` is zero-based and persists the next focus (printed 8-2, PDF 296).

Buttons toggle by mouse click or Space when focused. Push buttons start in `PB_UP` on entry. Standard OK and CANCEL buttons use `DLG_OK_KEY` (Return) and `DLG_CANCEL_KEY` (Esc); no other component should use those accelerators (printed 8-1; `CSRCMPS.H` lines 85-87).

A menu bar in a dialog must not be in tab order. Set `CMP_NO_TAB` (printed 8-1; `CSRCMPS.H` line 159). Printed 8-1 says set `bEnabled` to `CMP_NO_TAB`; printed 8-6 says OR it into `bEnable`. The header value is `0x02`. The safe form is `bEnabled |= CMP_NO_TAB`, but the difference is **provisional** and is a DIALOG-INPUT-001 test target.

`DLG_REDRAW` and `DLG_NO_REDRAW` are the redraw flags. `pRFlags` has one character per component. `dlg_run` resets the flags to `DLG_NO_REDRAW` after a redraw (printed 8-9). `DLG_NO_HELP` is `CSR_NULL`; `DLG_APPL_REQUEST` is `MENU_TAG+1`; `DLG_RETURN_APPLS` is `0x80` (`CSRCMPS.H` lines 88-94).

`dlg_draw` and `dlg_draw_frame` preserve a rectangle computed from `FRAME` with `CHAR_XEXT` and `CHAR_YEXT` (printed 8-7 and 8-8).

## 2. Component Manager and controls

### Header and types

`CMP_HEADER` (`CSRCMPS.H` lines 139-147): `type`, `bEnabled`, `maprect`, `accel`, `return_code`.

| Type | Value |
| --- | --- |
| `CMP_PUSHBUTTON` | `CMP_TAG+0` |
| `CMP_RADIOBUTTONS` | `CMP_TAG+1` |
| `CMP_ICONBUTTON` | `CMP_TAG+2` |
| `CMP_LISTBOX` | `CMP_TAG+3` |
| `CMP_CHECKBOX` | `CMP_TAG+4` |
| `CMP_EDIT` | `CMP_TAG+5` |
| `CMP_MENUBAR` | `CMP_TAG+6` |
| `CMP_MESSAGE` | `CMP_TAG+7` |

Internal types are `CMP_QUEUE_HELP` 251, `CMP_MESSAGE_BOX` 252, `CMP_DLG_BOX` 253 and `CMP_MMBAR` 254.

### Return codes

`CMP_NO_ACTION` 0, `CMP_ACTION` 1, `CMP_SCROLLED` 2, `CMP_TRUNCATED` 3, `CMP_CANCEL` 5, `CMP_DISABLED` 6, `CMP_GO` 7, `CMP_SELECT_CHANGE` 8, `CMP_ACTION_IN_EVENT` 9, `CMP_APPL` 10. `CMP_NULL_HANDLE` is -1, `NO_ACCEL` is -1 and `NO_SELECTED` is -1.

### Component calls

- `cmp_add(CMP_ROUTINES *)` registers an application component. Maximum eight. Returns the type. Routines must preserve ES, DX and AX (printed 4-17 and 4-18, PDF 98).
- `cmp_open(pCmp)` creates the hot spot or window, calls open and does not draw.
- `cmp_draw(handle, pCmp)` draws.
- `cmp_close(handle, pCmp)` closes the hot spot.
- `cmp_run(handle, pCmp)` creates a working window and returns an action code.

`cmp_run` returns `CMP_NO_ACTION` for Tab, Backtab or an unused arrow; `CMP_ACTION` on a status change; `CMP_SCROLLED` for an edit field only; `CMP_CANCEL` for Esc; `CMP_DISABLED`; `CMP_GO` for Return or double-click; `CMP_ACTION_IN_EVENT` for a menu bar only; `CMP_SELECT_CHANGE` for an edit selection, radio selection or list selection; and `CMP_APPL` for a task switch or accessory (printed 4-23, PDF 104).

`CMP_NULL_HANDLE` may be passed to `cmp_run` and `cmp_draw` for an unopened component. It must not be passed to `cmp_close`.

### Control notes

- **Push button**: type flat, raised or invert; `bState` up or down; `pattern`; `pString`. `PB_DEFAULT_ACCEL` lets CSR assign Alt+letter. `PB_BASE_XEXT` and `PB_YEXT` give geometry (printed 4-5 and 4-6, PDF 79-80).
- **Radio group**: `nAcross`, `nDown`, `selected` zero-based, `pattern`, `nButtons`, `pButtons`, `cursor`. Columns must be completed left-to-right for arrow movement (printed 4-7, 4-8 and 4-34, PDF 81-82 and 108).
- **Checkbox**: `bState`; `CB_CHECKED` or `CB_UNCHECKED`; any combination (printed 4-9 and 4-33, PDF 83 and 106).
- **List box**: `bTitle`, `bScroll`, `bAlphabetize`, `bMulti`, `border`, colours, `top_string`, `selected`, `pString`, `nItems`, `pSelected`, `pItems`. Maximum 255 items. Horizontal lists use two columns; vertical lists use one. Alphabetize loses the original order. Enter selects and pushes OK; double-click selects and terminates the dialog (printed 4-9, 4-10 and 4-34, PDF 83-84 and 107).
- **Edit field**: `type`, `bHighlight`, `dec_places`, `edit_maprect`, `attr`, `cursor_offset`, `end_offset`, `select_offset`, `select_length`, `terminator`, `pBuffer`, `pFormat`, `scroll_type`, `scroll_length`, `scroll_height`, `bNoEdit`, `border`. Single-line maximum 255 characters. Multi-line up to 18K but not supported in dialogs. `EF_SELECT_ALL` is -1. Reset cursor and select offsets. `EF_NO_FRAME` and `EF_MOD_MASK` 0x40 (printed 4-10 to 4-12 and 4-33, PDF 84-87 and 106).
- **Menu bar**: `MENUBAR` flags, pattern and status; `MENU` xext, string, `nItems`, `pItems`; `MENUITEM` type, enabled, checked, accel, return code, group, pattern and string. Groups are sequential from `MB_GROUP1`. `MB_ACCEL` pulls down the F10 menu (printed 4-15 to 4-17, PDF 88-91).
- **Scroll bar**: a separate `DMSCROLL.H` and `DMSCROLL.INC` are not in the retained `CSRCMPS.H`. `add_scroll_bar_cmp` returns a type stored in the header. Not analysed because the include is absent (printed 4-1, PDF 76).

## 3. Event Manager

### Event structure

`EVENT` (`CSRBASE.H` lines 176-182): `char msg`, `unsigned int param`, `int x`, `int y`.

| Event | Value |
| --- | --- |
| `EVENT_NULL` | 0 |
| `EVENT_CHAR` | 1 |
| `EVENT_MOUSE` | 2 |
| `EVENT_COMMAND` | 3 |
| `EVENT_OUTSIDE` | 4 |
| `EVENT_REEVALUATE` | 5 |
| `EVENT_APPL` | 6 |
| `EVENT_MENU` | 7 |

Mouse params: `MS_CLICK` `MOUSE_TAG+1`, `MS_DBL_CLICK` +2, `MS_BUTTON_DOWN` +3, `MS_HOLD` +4, `MS_BUTTON_UP` +5, `MS_SHFT_CLICK` +6.

Application params: `APPL_REDRAW_VID` 1, `APPL_REDRAW_VGM` 2, `APPL_ACCESS` 3, `APPL_TASK_SWITCH` 4, `APPL_STAT` 5, `APPL_ALARM` 6.

### Calls

- `event_read(EVENT *)` blocks and removes the event unless it is an outside event.
- `event_scan(EVENT *)` polls and does not remove.
- `event_purge()` removes the current event and stops mouse hold.
- `event_write(EVENT *)` puts an event ahead of pending events.
- `event_get_uninterp(EVENT *)` returns the raw event in device coordinates; convert with `vid_dcx_to_wcx` and `vid_dcy_to_wcy`.
- `event_add_edriver`, `event_add_interp`, `event_delete_edriver`, `event_delete_interp` manage drivers and interpreters (printed 10-1 to 10-14, PDF 315-328; `DMDECL.H` lines 188-200).

### Semantics

Maximum two events are stored. The hot-spot and window buffer is 2K. Each window is 52 bytes, a hot spot is 16 bytes and a push-button default accelerator is 32 bytes (printed 10-1, PDF 315).

`EVENT_COMMAND` is a hot-spot action. A click on a component returns a command, not a mouse event. `EVENT_MOUSE` is a click outside components. `EVENT_OUTSIDE` is non-destructive; if ignored, purge before the next read. Mouse hold is limited to the window that read button-down; only that window gets hold events (printed 10-2, PDF 316; printed 4-2, PDF 77).

`EVENT_APPL` covers accessory, redraw, task switch and alarm. `EVENT_NULL` comes only from `event_scan`. `EVENT_REEVALUATE` is for `event_write`, not returned by the manager.

Printed 10-2 says "six types" but the header defines eight, including NULL, REEVALUATE and MENU. Treat the printed count as older prose and the header as exact. The count is a **provisional** test target.

`event_write` of a non-REEVALUATE event gives the written event priority. Mouse x/y are reevaluated for the next caller but outside events are not. REEVALUATE forces full reevaluation including outside (printed 10-14, PDF 328).

Raw mouse coordinates from `event_get_uninterp` are device coordinates. Convert them to world coordinates (printed 10-10, PDF 324).

## 4. Keyboard Manager

- `kbd_flush()` clears the keyboard buffer only, not the event queue.
- `kbd_read()` reads and removes one CSR extended key.
- `kbd_scan()` returns a key without removing it, or `CSR_ERROR` if none (printed PDF 541-543; `DMDECL.H` lines 433-438).

Key tags (`CSRBASE.H` lines 30-43): `ASCII_TAG` 0x0000, `SYS_TAG` 0xFF00, `ALT_TAG` 0xFE00, `CTRL_TAG` 0xFD00, `BIG_TAG` 0xFC00, `MOUSE_TAG` 0xFB00, `MENU_TAG` 0xFA00, `ARROW_TAG` 0xF900, `CMP_TAG` 0xF800, `MSG_TAG` 0xF700, `FILE_TAG` 0xF600, `APP_TAG` 0xF500, `F11_TAG` 0xF400, `WDG_TAG` 0x8400.

`CSRKEYS.H` defines Ctrl and Alt A-Z, arrows, function keys, Home, End, PgUp, PgDn and shift/ctrl variants, plus `EC_*` extended commands such as `EC_MOVE_FOCUS_FWRD` (`TAB_KEY`), `EC_MOVE_FOCUS_BKWD` (`SHFT_TAB_KEY`), `EC_GO` (`RETURN_KEY`) and `EC_CANCEL` (`ESC_KEY`).

Header quirk: `PGUP_KEY` is `WDG_TAG+0x13` and `CTRL_UP_ARROW` is `SYS_TAG+0x49`. Read the printed conversion table with the header macros; do not assume BIOS codes. F11 and Shift-F1 cannot be returned as events (printed PDF 535).

`EVENT.param` is `unsigned int`; the 03.03.01 runtime notes record the change from signed.

## 5. Mouse Manager

`MOUSE_STAT` holds driver, pointer and region enables, button state and pointer x/y. `MS_BUTTON_OPEN` is 0 and `MS_BUTTON_CLOSED` is 1.

`PTR_REGION` holds an id, map rectangle, focal x/y and pointer image. Regions are relative to the base window. Later regions win overlap. `dlg_run` and `msg_run` disable pointer-region switching while running; delete regions before exit (printed 19-1 to 19-3, PDF 588-590).

Calls: `ms_add_region`, `ms_default_pointer`, `ms_define_pointer`, `ms_delete_region`, `ms_disable_driver`, `ms_disable_regions`, `ms_draw_pointer`, `ms_enable_driver`, `ms_enable_regions`, `ms_erase_pointer`, `ms_get_status` (`DMDECL.H` lines 486-502).

The mouse manager does not distinguish left, right or middle buttons; it responds to outside buttons on multi-button devices (printed 19-1, PDF 588). `ms_get_status` returns device coordinates. `MOUSE_STAT.button_state` is up or down, not a button identity.

## 6. Actionable sequence for DIALOG-INPUT-001

1. Call `csr_init()`. Include `CSRBASE.H`, `CSRCMPS.H`, `CSRKEYS.H` and `CSRFORM.H` only as needed.
2. Build `FRAME`, static strings, boxes and icons, and the component structures. Set each `CMP_HEADER.type`, `bEnabled`, `maprect`, `accel` and `return_code`. Use unique `APP_TAG+n` return codes and keep dialog and menu ranges separate.
3. Put component pointers in `pCmps` in the desired Tab order. Set `focus_index` to the initial focus (zero-based). Set `pRFlags` length to `nCmps`.
4. Use `DLG_OK_KEY` and `DLG_CANCEL_KEY` on the OK and CANCEL push buttons. Set `PB_DEFAULT_ACCEL` for automatic Alt+letter. Keep a menu bar out of tab order with `CMP_NO_TAB`; test both the set and OR forms.
5. Call `dlg_draw(&box)` once, then loop on `dlg_run(&box)`. Inspect the return value (component header return code) and `box.return_value` (action code). Handle `CMP_SELECT_CHANGE` without expecting an event. Handle `CMP_ACTION`, `CMP_GO`, `CMP_CANCEL`, `CMP_DISABLED` and `CMP_APPL`.
6. For a main event loop, use `event_read(&ev)`; for polling, use `event_scan(&ev)`. On `EVENT_OUTSIDE`, either activate the parent and read again or call `event_purge()`. On `EVENT_COMMAND`, dispatch by `ev.param` (component or menu return code). On `EVENT_MOUSE`, use `ev.param` (`MS_*`) and `ev.x`/`ev.y`. On `EVENT_CHAR`, use `ev.param` as a CSR key code.
7. For mouse hold, keep the window that read button-down alive until button-up. `event_purge()` stops hold. Do not expect hold events in another window.
8. For direct keyboard access, `kbd_read()` removes and `kbd_scan()` does not. `kbd_flush()` does not clear the event queue.
9. For pointer regions, add after `ms_enable_driver` and delete before exit. Expect `dlg_run` and `msg_run` to disable region switching.
10. For standalone controls, use `cmp_open`, `cmp_draw`, `cmp_run` and `cmp_close`. `cmp_run` returns the action codes above. `cmp_add` accepts at most eight application components.

## 7. Open questions and contradictions

| Question | Evidence | Status |
| --- | --- | --- |
| `dlg_run` return versus `DIALOG_BOX.return_value` | printed 8-9 is specific; 8-1 is loose | use 8-9; test in DIALOG-INPUT-001 |
| `CMP_NO_TAB` set versus OR | printed 8-1 versus 8-6; header 0x02 | provisional; test both |
| Event type count | printed 10-2 says six; header has eight | header is exact; count needs a native check |
| `PGUP_KEY` and `CTRL_UP_ARROW` | header macros differ from naive BIOS codes | use the macros |
| Scroll-bar include | `DMSCROLL.H` is absent from the retained headers | not analysed |
| Form Manager versus Dialog Box Manager | `CSRFORM.H` is the graphics resource header | do not conflate |

## 8. Limits

No native application or emulator was run. The reference is documentary and header-based. The two provisional items need DIALOG-INPUT-001 measurements. The scroll-bar component is not covered because its include is missing from the retained set.
