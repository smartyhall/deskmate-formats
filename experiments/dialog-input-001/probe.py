"""DIALOG-INPUT-001 controlled interaction probes on native Filer 3.05.

Each probe is a fresh clone of the mouse-ready one-record base, with the named
candidate database copied to C:\\DESKMATE\\QRECORD.FIL through a virtual floppy.
The probe records screenshots and pointer receipts; it does not assume what a
click did.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import session  # noqa: E402
import dos_copy  # noqa: E402

FIX = session.FIXTURES
F7 = session  # concise alias for constants

#: Dialog geometry measured from the FR-01D captures and the current base.
FIND_FIELD = (62, 151)       # FTXT_A row inside the Fields list
FIND_FIELD_HEADER = (110, 119)
FIND_EQUAL = (239, 165)      # radio button "Equal"
#: Measured from the frame: the value boxes are x 415..475, y 142..166 and
#: y 192..216. The FR-01D coordinate (500, 155) was outside the box.
FIND_VALUE1 = (445, 154)     # top value field
FIND_VALUE2 = (445, 204)     # second value field (from/to)
FIND_OK = (434, 274)
FIND_CLEAR = (511, 274)
FIND_CANCEL = (586, 274)
SORT_FIELD = (190, 151)      # FTXT_A row inside the Fields list (x inside list)
SORT_FIELD_HEADER = (220, 119)
SORT_ADD = (210, 300)
SORT_OK = (351, 300)
SORT_CLEAR = (425, 300)
SORT_CANCEL = (498, 300)


def boot_and_open(candidate):
    return [
        ('step', 22000), ('type', 'VER\n'), ('step', 600), ('shot', 'dos'),
        ('floppy', 0, None), ('step', 600),
    ] + dos_copy.replace_actions(
        r'A:\QRECORD.FIL', r'C:\DESKMATE\QRECORD.FIL', tag='BOOT', shot='copied') + [
        ('copycheck', 'BOOT', 'copy-verified'),
        ('type', 'CD \\DESKMATE\n'), ('step', 300),
        ('type', 'MDIAG\n'), ('step', 900), ('mousecheck', 'session-preflight'),
        ('type', 'DESK FILER\n'), ('step', 6000),
        ('type', 'QRECORD.FIL'), ('step', 300), ('tap', session.DOWN),
        ('step', 200), ('tap', session.ENTER), ('step', 2200),
        ('shot', 'opened'),
    ]


def open_find():
    return [('tap', session.F4), ('step', 300)] + [
        ('tap', session.DOWN)] * 8 + [
        ('step', 250), ('tap', session.ENTER), ('step', 1500),
        ('shot', 'find-dialog')]


def open_sort():
    return [('tap', session.F4), ('step', 300)] + [
        ('tap', session.DOWN)] * 9 + [
        ('step', 250), ('tap', session.ENTER), ('step', 1500),
        ('shot', 'sort-dialog')]


def boot_existing(name):
    """Boot the base, copy a shipped database over QRECORD, and open it."""
    return [
        ('step', 22000), ('type', 'VER\n'), ('step', 600), ('shot', 'dos'),
        ('type', 'CD \\DESKMATE\n'), ('step', 300),
    ] + dos_copy.replace_actions(name, 'QRECORD.FIL', tag='BOOT', shot='copied') + [
        ('copycheck', 'BOOT', 'copy-verified'),
        ('type', 'MDIAG\n'), ('step', 900), ('mousecheck', 'session-preflight'),
        ('type', 'DESK FILER\n'), ('step', 6000),
        ('tap', session.DOWN), ('step', 200), ('tap', session.ENTER),
        ('step', 2500), ('shot', 'opened'),
    ]


def find_after_field(downs, prefix, sample=None, *, letters=None):
    cues = [('tap', session.DOWN), ('step', 180)] * downs + [
        ('step', 350), ('shot', f'{prefix}-0-field'),
        ('tap', session.TAB), ('step', 450), ('shot', f'{prefix}-1-tab'),
    ]
    cues += [('tap', session.UP), ('step', 180)] * 5 + [
        ('step', 350), ('tap', session.SPACE), ('step', 450),
        ('shot', f'{prefix}-2-equal'),
        ('tap', session.TAB), ('step', 450), ('shot', f'{prefix}-3-value'),
    ]
    if letters:
        cues += [('type', letters), ('step', 600), ('shot', f'{prefix}-4-letters')]
    if sample:
        cues += [('type', sample), ('step', 600), ('shot', f'{prefix}-5-typed')]
    return cues


def reopen_find():
    return [('tap', session.F4), ('step', 300)] + [
        ('tap', session.DOWN)] * 8 + [
        ('step', 250), ('tap', session.ENTER), ('step', 1300)]


TRIALS = {
    # Verify the confirmation-free DOS copy replaces an existing base file,
    # prints its marker, and leaves the copied bytes intact.
    'probe-copy-procedure': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'extract': True,
        'actions': lambda: [
            ('step', 22000), ('type', 'VER\n'), ('step', 600), ('shot', 'dos'),
            ('floppy', 0, None), ('step', 600),
        ] + dos_copy.replace_actions(
            r'A:\QRECORD.FIL', r'C:\DESKMATE\QRECORD.FIL', tag='COPY', shot='copied') + [
            ('copycheck', 'COPY', 'copy-verified'),
            ('type', 'DIR C:\\DESKMATE\\QRECORD.FIL\n'), ('step', 900),
            ('shot', 'dir'),
        ],
    },
    # Add one record to the empty shipped CARMAINT so Find becomes available.
    'probe-carmaint-add': {
        'extract': True,
        'actions': lambda: boot_existing('CARMAINT.FIL') + [
            ('mod', session.CTRL, 0x1e), ('step', 700),
            ('type', 'TESTCAR'), ('step', 400),
            ('tap', session.TAB), ('step', 180), ('tap', session.TAB), ('step', 250),
            ('type', 'TESTSERV'), ('step', 500), ('shot', 'entry'),
            ('tap', session.ESC), ('step', 2200), ('shot', 'after'),
        ],
    },
    # Measure the Value control in shipped CARMAINT fields of type K and N.
    'probe-carmaint-types': {
        'candidate_file': 'tests/fixtures/example-derived/filer/carmaint-three-row-20261129.fil',
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('shot', 'carmaint-find'),
        ] + find_after_field(1, 'car-k22', 'R020') + [
            ('tap', session.ESC), ('step', 1000),
        ] + reopen_find() + find_after_field(2, 'date-k10', '20261105') + [
            ('tap', session.ESC), ('step', 1000),
        ] + reopen_find() + find_after_field(4, 'next-n10', '12', letters='AB') + [
            ('tap', session.ESC), ('step', 1000),
        ] + reopen_find() + find_after_field(7, 'comments-k229', 'note') + [
            ('tap', session.ESC), ('step', 1000), ('shot', 'final-main'),
        ],
    },
    # Map the keyboard-only route through the Find Records dialog.
    'probe-keyboard-map1': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('shot', '0-initial'),
            ('tap', session.DOWN), ('step', 500), ('shot', '1-down'),
            ('tap', session.SPACE), ('step', 500), ('shot', '2-space'),
            ('tap', session.TAB), ('step', 500), ('shot', '3-tab'),
            ('tap', session.DOWN), ('step', 500), ('shot', '4-down'),
            ('tap', session.TAB), ('step', 500), ('shot', '5-tab'),
            ('type', 'R020'), ('step', 700), ('shot', '6-typed'),
            ('tap', session.TAB), ('step', 500), ('shot', '7-tab'),
            ('tap', session.TAB), ('step', 500), ('shot', '8-tab'),
            ('tap', session.TAB), ('step', 500), ('shot', '9-tab'),
        ],
    },
    # Operator selection from the keyboard: Tab leaves the Fields selector,
    # then arrows, Space and a mnemonic letter are tried one at a time.
    'probe-keyboard-map2': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('tap', session.DOWN), ('step', 500), ('shot', '0-field'),
            ('tap', session.TAB), ('step', 500), ('shot', '1-tab'),
            ('tap', session.RIGHT), ('step', 500), ('shot', '2-right'),
            ('tap', session.LEFT), ('step', 500), ('shot', '3-left'),
            ('tap', session.SPACE), ('step', 500), ('shot', '4-space'),
            ('tap', session.TAB), ('step', 500), ('shot', '5-tab'),
            ('tap', session.DOWN), ('step', 500), ('shot', '6-down'),
            ('tap', session.RIGHT), ('step', 500), ('shot', '7-right'),
            ('tap', session.TAB), ('step', 500), ('shot', '8-tab'),
            ('tap', session.TAB), ('step', 500), ('shot', '9-tab'),
            ('tap', session.TAB), ('step', 500), ('shot', '10-tab'),
        ],
    },
    # Keyboard-only equality: Down selects the field, Tab reaches Operators,
    # Up moves selection from None to Equal, then Tab + typing + Enter.
    'probe-keyboard-equality': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'extract': True,
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('tap', session.DOWN), ('step', 500), ('shot', '0-field'),
            ('tap', session.TAB), ('step', 500), ('shot', '1-tab'),
            ('tap', session.UP), ('step', 400), ('shot', '2-up1'),
            ('tap', session.UP), ('step', 400), ('shot', '3-up2'),
            ('tap', session.UP), ('step', 400), ('shot', '4-up3'),
            ('tap', session.UP), ('step', 400), ('shot', '5-up4'),
            ('tap', session.UP), ('step', 500), ('shot', '6-up5'),
            ('tap', session.TAB), ('step', 500), ('shot', '7-tab'),
            ('type', 'R020'), ('step', 700), ('shot', '8-typed'),
            ('tap', session.ENTER), ('step', 3000), ('shot', '9-result'),
            ('tap', session.ESC), ('step', 2500), ('shot', '10-saved'),
        ],
    },
    # Try keyboard accelerators and arrow keys at the control reached by Tab.
    'probe-keyboard-map3': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('tap', session.DOWN), ('step', 500), ('shot', '0-field'),
            ('tap', session.TAB), ('step', 500), ('shot', '1-tab'),
            ('tap', 0x12), ('step', 500), ('shot', '2-e'),
            ('mod', 0x38, 0x12), ('step', 500), ('shot', '3-alt-e'),
            ('tap', session.SPACE), ('step', 500), ('shot', '4-space'),
            ('tap', session.UP), ('step', 500), ('shot', '5-up'),
            ('tap', session.DOWN), ('step', 500), ('shot', '6-down'),
            ('tap', session.LEFT), ('step', 500), ('shot', '7-left'),
            ('tap', session.RIGHT), ('step', 500), ('shot', '8-right'),
            ('tap', session.TAB), ('step', 500), ('shot', '9-tab'),
            ('type', 'R020'), ('step', 700), ('shot', '10-typed'),
        ],
    },
    # F1 help in the Find dialog, then plain (non-E0) arrow scancodes at the
    # control reached by Tab after field selection.
    'probe-keyboard-map4': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('tap', session.F1), ('step', 1500), ('shot', '0-help'),
            ('tap', session.ESC), ('step', 700), ('shot', '1-help-esc'),
            ('tap', session.DOWN), ('step', 500), ('shot', '2-field'),
            ('tap', session.TAB), ('step', 500), ('shot', '3-tab'),
            ('tap', 0x48), ('step', 500), ('shot', '4-plain-up'),
            ('tap', 0x50), ('step', 500), ('shot', '5-plain-down'),
            ('tap', 0x4b), ('step', 500), ('shot', '6-plain-left'),
            ('tap', 0x4d), ('step', 500), ('shot', '7-plain-right'),
        ],
    },
    # Context help at each Tab stop identifies which control has focus.
    'probe-keyboard-help': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('tap', session.F1), ('step', 1200), ('shot', 'help-0-initial'),
            ('tap', session.ESC), ('step', 500),
            ('tap', session.DOWN), ('step', 500), ('shot', 'field'),
            ('tap', session.TAB), ('step', 500), ('shot', 'tab1'),
            ('tap', session.F1), ('step', 1200), ('shot', 'help-1-tab1'),
            ('tap', session.ESC), ('step', 500),
            ('tap', session.TAB), ('step', 500), ('shot', 'tab2'),
            ('tap', session.F1), ('step', 1200), ('shot', 'help-2-tab2'),
            ('tap', session.ESC), ('step', 500),
            ('tap', session.TAB), ('step', 500), ('shot', 'tab3'),
            ('tap', session.F1), ('step', 1200), ('shot', 'help-3-tab3'),
            ('tap', session.ESC), ('step', 500),
            ('tap', session.TAB), ('step', 500), ('shot', 'tab4'),
            ('tap', session.F1), ('step', 1200), ('shot', 'help-4-tab4'),
            ('tap', session.ESC), ('step', 500),
        ],
    },
    # Move right from the Fields selector into the Operators area, then try
    # arrow keys and Space.
    'probe-keyboard-right': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('tap', session.DOWN), ('step', 500), ('shot', '0-field'),
            ('tap', session.RIGHT), ('step', 500), ('shot', '1-right'),
            ('tap', session.UP), ('step', 500), ('shot', '2-up'),
            ('tap', session.UP), ('step', 500), ('shot', '3-up'),
            ('tap', session.DOWN), ('step', 500), ('shot', '4-down'),
            ('tap', session.SPACE), ('step', 500), ('shot', '5-space'),
            ('tap', session.TAB), ('step', 500), ('shot', '6-tab'),
            ('type', 'R020'), ('step', 700), ('shot', '7-typed'),
        ],
    },
    # Keyboard-only Find equality with Records -> Count verification.
    'verify-find-equal-kbd': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'extract': True,
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('shot', '00-dialog'),
            ('tap', session.DOWN), ('step', 500), ('shot', '01-field-selected'),
            ('tap', session.TAB), ('step', 500), ('shot', '02-operator-focus'),
            ('tap', session.UP), ('step', 300),
            ('tap', session.UP), ('step', 300),
            ('tap', session.UP), ('step', 300),
            ('tap', session.UP), ('step', 300),
            ('tap', session.UP), ('step', 500), ('shot', '03-equal-focus'),
            ('tap', session.SPACE), ('step', 500), ('shot', '04-equal-selected'),
            ('tap', session.TAB), ('step', 500), ('shot', '05-value-focus'),
            ('type', 'R020'), ('step', 700), ('shot', '06-predicate'),
            ('tap', session.ENTER), ('step', 3000), ('shot', '07-result'),
            ('tap', session.F4), ('step', 400), ('shot', '08-menu'),
        ] + [('tap', session.DOWN), ('step', 180)] * 10 + [
            ('step', 350), ('shot', '09-count-selected'),
            ('tap', session.ENTER), ('step', 1500), ('shot', '10-count'),
            ('tap', session.ENTER), ('step', 800),
            ('tap', session.ESC), ('step', 2500), ('shot', '11-saved'),
        ],
    },
    # Keyboard-only Find range (From...to...) with Records -> Count verification.
    'verify-find-range-kbd': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'extract': True,
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('shot', '00-dialog'),
            ('tap', session.DOWN), ('step', 500), ('shot', '01-field-selected'),
            ('tap', session.TAB), ('step', 500), ('shot', '02-operator-focus'),
            ('tap', session.UP), ('step', 500), ('shot', '03-from-focus'),
            ('tap', session.SPACE), ('step', 500), ('shot', '04-from-selected'),
            ('tap', session.TAB), ('step', 500), ('shot', '05-value1-focus'),
            ('type', 'R020'), ('step', 600), ('shot', '06-value1-typed'),
            ('tap', session.TAB), ('step', 500), ('shot', '07-value2-focus'),
            ('type', 'R025'), ('step', 700), ('shot', '08-predicate'),
            ('tap', session.ENTER), ('step', 3000), ('shot', '09-result'),
            ('tap', session.F4), ('step', 400),
        ] + [('tap', session.DOWN), ('step', 180)] * 10 + [
            ('step', 350), ('shot', '10-count-selected'),
            ('tap', session.ENTER), ('step', 1500), ('shot', '11-count'),
            ('tap', session.ENTER), ('step', 800),
            ('tap', session.ESC), ('step', 2500), ('shot', '12-saved'),
        ],
    },
    # Hypothesis 1: the Fields list must be selected before value entry works.
    'probe-find-field': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('click', *FIND_FIELD, 'field-once'), ('step', 500),
            ('shot', 'field-once'),
            ('click', *FIND_FIELD, 'field-twice'), ('step', 700),
            ('shot', 'field-twice'),
            ('click', *FIND_EQUAL, 'equal-once'), ('step', 400),
            ('click', *FIND_EQUAL, 'equal-twice'), ('step', 700),
            ('shot', 'equal-selected'),
            ('click', *FIND_VALUE1, 'value-once'), ('step', 400),
            ('shot', 'value-focused'),
            ('type', 'R020'), ('step', 700), ('shot', 'value-typed'),
        ],
    },
    # Hypothesis 2: the value field activates only on a second click or
    # double click after the field is selected.
    'probe-find-value2': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('double', *FIND_FIELD, 'field-double'), ('step', 700),
            ('shot', 'field-double'),
            ('click', *FIND_EQUAL, 'equal-once'), ('step', 400),
            ('click', *FIND_EQUAL, 'equal-twice'), ('step', 700),
            ('shot', 'equal-selected'),
            ('click', *FIND_VALUE1, 'value-once'), ('step', 400),
            ('click', *FIND_VALUE1, 'value-twice'), ('step', 500),
            ('shot', 'value-twice'),
            ('type', 'R020'), ('step', 700), ('shot', 'value-typed'),
        ],
    },
    # Hypothesis 3: keyboard focus from the selected field list reaches the
    # value field, then typing enters the predicate.
    'probe-find-keyboard': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('click', *FIND_FIELD, 'field-once'), ('step', 400),
            ('click', *FIND_FIELD, 'field-twice'), ('step', 700),
            ('shot', 'field-selected'),
            ('click', *FIND_EQUAL, 'equal-once'), ('step', 400),
            ('click', *FIND_EQUAL, 'equal-twice'), ('step', 700),
            ('shot', 'equal-selected'),
            ('tap', session.TAB), ('step', 500), ('shot', 'tab1'),
            ('type', 'R020'), ('step', 700), ('shot', 'typed-tab1'),
            ('tap', session.TAB), ('step', 500), ('shot', 'tab2'),
            ('type', 'XYZ'), ('step', 500), ('shot', 'typed-tab2'),
        ],
    },
    # Sort: select FTXT_A inside the real list box, then activate Add to Sort
    # and OK with the pointer. Verify the saved file.
    'probe-sort-pointer': {
        'candidate': 'qrecord-native-group-42-desc-20261214.fil',
        'extract': True,
        'actions': lambda: boot_and_open(None) + open_sort() + [
            ('click', *SORT_FIELD, 'field-once'), ('step', 500),
            ('shot', 'field-once'),
            ('click', *SORT_FIELD, 'field-twice'), ('step', 700),
            ('shot', 'field-selected'),
            ('click', *SORT_ADD, 'add-once'), ('step', 700),
            ('shot', 'added-once'),
            ('click', *SORT_ADD, 'add-twice'), ('step', 900),
            ('shot', 'sort-order'),
            ('click', *SORT_OK, 'ok-once'), ('step', 800),
            ('shot', 'after-ok-once'),
            ('click', *SORT_OK, 'ok-twice'), ('step', 2500),
            ('shot', 'sorted'),
            ('tap', session.ESC), ('step', 2500), ('shot', 'saved'),
        ],
    },
    # Find with the corrected value-field coordinate, confirming with Enter.
    'probe-find-correct': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'extract': True,
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('click', *FIND_FIELD, 'field-once'), ('step', 600),
            ('shot', 'field-selected'),
            ('click', *FIND_EQUAL, 'equal-once'), ('step', 700),
            ('shot', 'equal-after-one-click'),
            ('click', *FIND_EQUAL, 'equal-twice'), ('step', 700),
            ('shot', 'equal-after-two-clicks'),
            ('click', *FIND_VALUE1, 'value-click'), ('step', 500),
            ('shot', 'value-clicked'),
            ('type', 'R020'), ('step', 700), ('shot', 'value-typed'),
            ('tap', session.ENTER), ('step', 1800), ('shot', 'result'),
        ],
    },
    # Sort with one click on each control, then Enter to confirm.
    'probe-sort-single': {
        'candidate': 'qrecord-native-group-42-desc-20261214.fil',
        'extract': True,
        'actions': lambda: boot_and_open(None) + open_sort() + [
            ('click', *SORT_FIELD, 'field-once'), ('step', 700),
            ('shot', 'field-selected'),
            ('click', *SORT_ADD, 'add-once'), ('step', 900),
            ('shot', 'key-added'),
            ('tap', session.ENTER), ('step', 2000), ('shot', 'after-enter'),
            ('tap', session.ESC), ('step', 2500), ('shot', 'saved'),
        ],
    },
    # Does a single click on OK execute the Find, or only focus the button?
    'probe-find-ok': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'extract': True,
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('click', *FIND_FIELD, 'field-once'), ('step', 600),
            ('click', *FIND_EQUAL, 'equal-once'), ('step', 600),
            ('click', *FIND_VALUE1, 'value-click'), ('step', 500),
            ('type', 'R020'), ('step', 700), ('shot', 'value-typed'),
            ('click', *FIND_OK, 'ok-once'), ('step', 800),
            ('shot', 'after-ok-once'),
            ('step', 2000), ('shot', 'after-ok-once-later'),
        ],
    },
    # Does value entry work before a field is selected in the Fields list?
    'probe-find-nofield': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('click', *FIND_EQUAL, 'equal-once'), ('step', 600),
            ('shot', 'equal-no-field'),
            ('click', *FIND_VALUE1, 'value-click'), ('step', 500),
            ('shot', 'value-clicked'),
            ('type', 'R020'), ('step', 700), ('shot', 'value-typed'),
        ],
    },
    # Tab traversal from the selected Fields list.
    'probe-find-tab': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('click', *FIND_FIELD, 'field-once'), ('step', 600),
            ('shot', 'field-selected'),
            ('tap', session.TAB), ('step', 500), ('shot', 'tab1'),
            ('type', 'R020'), ('step', 700), ('shot', 'typed-tab1'),
            ('tap', session.TAB), ('step', 500), ('shot', 'tab2'),
        ],
    },
    # Sort: activate CLEAR with one click after adding a key.
    'probe-sort-clear': {
        'candidate': 'qrecord-native-group-42-desc-20261214.fil',
        'actions': lambda: boot_and_open(None) + open_sort() + [
            ('click', *SORT_FIELD, 'field-once'), ('step', 600),
            ('click', *SORT_ADD, 'add-once'), ('step', 700),
            ('shot', 'key-added'),
            ('click', *SORT_CLEAR, 'clear-once'), ('step', 700),
            ('shot', 'after-clear-once'),
            ('step', 1500), ('shot', 'after-clear-later'),
        ],
    },
    # Repeat the no-field case with two clicks on the radio and two on the
    # value field, the FR-01D pattern.
    'probe-find-nofield2': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('click', *FIND_EQUAL, 'equal-once'), ('step', 500),
            ('click', *FIND_EQUAL, 'equal-twice'), ('step', 700),
            ('shot', 'equal-two-clicks'),
            ('click', *FIND_VALUE1, 'value-once'), ('step', 500),
            ('click', *FIND_VALUE1, 'value-twice'), ('step', 500),
            ('type', 'R020'), ('step', 700), ('shot', 'value-typed'),
        ],
    },
    # Sort: one click each on field, Add to Sort and OK, then wait for the
    # result before looking. Verifies the saved sorted file.
    'probe-sort-ok-click': {
        'candidate': 'qrecord-native-group-42-desc-20261214.fil',
        'extract': True,
        'actions': lambda: boot_and_open(None) + open_sort() + [
            ('click', *SORT_FIELD, 'field-once'), ('step', 700),
            ('click', *SORT_ADD, 'add-once'), ('step', 900),
            ('shot', 'key-added'),
            ('click', *SORT_OK, 'ok-once'), ('step', 3000),
            ('shot', 'after-ok'),
            ('tap', session.ESC), ('step', 2500), ('shot', 'saved'),
        ],
    },
    # Working text-entry control in the same application: the Add Record form
    # receives text typed through the same client path.
    'probe-working-field': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'actions': lambda: boot_and_open(None) + [
            ('mod', session.CTRL, session.CTRL_E), ('step', 800),
            ('shot', 'add-form'),
            ('type', 'CTRL01'), ('step', 700), ('shot', 'typed-form'),
            ('tap', session.ESC), ('step', 1200), ('shot', 'after-escape'),
            ('tap', session.ESC), ('step', 500),
        ],
    },
    # Another DeskMate application: pointer field focus, keyboard edit and a
    # single OK click in Calendar's Find Date dialog.
    'verify-calendar-pointer': {
        'candidate': None,
        'actions': lambda: [
            ('step', 22000), ('type', 'VER\n'), ('step', 600), ('shot', 'dos'),
            ('type', 'CD \\DESKMATE\n'), ('step', 300),
            ('type', 'MDIAG\n'), ('step', 900),
            ('mousecheck', 'session-preflight'),
            ('type', 'DESK CALENDAR\n'), ('step', 7000), ('shot', 'calendar'),
            ('tap', session.F5), ('step', 700),
            ('tap', session.DOWN), ('step', 250),
            ('tap', session.DOWN), ('step', 250),
            ('tap', session.DOWN), ('step', 250),
            ('tap', session.ENTER), ('step', 1500), ('shot', 'find-date'),
            ('click', 340, 218, 'date-field'), ('step', 500),
            ('shot', 'date-clicked'),
            ('tap', 0x14f), ('step', 200),
            ('tap', 0x0e), ('step', 80), ('tap', 0x0e), ('step', 80),
            ('tap', 0x0e), ('step', 80), ('tap', 0x0e), ('step', 80),
            ('tap', 0x0e), ('step', 80), ('tap', 0x0e), ('step', 80),
            ('tap', 0x0e), ('step', 80), ('tap', 0x0e), ('step', 500),
            ('shot', 'date-cleared'),
            ('type', '11052026'), ('step', 600), ('shot', 'date-typed'),
            ('click', 280, 267, 'ok-once'), ('step', 3000),
            ('shot', 'after-ok'),
        ],
    },
    # After a Find, inspect the Records menu without choosing an item.
    'probe-find-result-menu': {
        'candidate': 'qrecord-native-group-21-20261214.fil',
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('click', *FIND_FIELD, 'field-once'), ('step', 600),
            ('click', *FIND_EQUAL, 'equal-once'), ('step', 600),
            ('click', *FIND_VALUE1, 'value-click'), ('step', 500),
            ('type', 'R020'), ('step', 600),
            ('click', *FIND_OK, 'ok-once'), ('step', 3500),
            ('shot', 'find-result'),
            ('tap', session.F4), ('step', 500), ('shot', 'records-menu'),
            ('tap', session.ESC), ('step', 500), ('shot', 'menu-closed'),
        ],
    },
    # Another DeskMate application: open Calendar and its Find Date dialog.
    'probe-calendar': {
        'candidate': None,
        'actions': lambda: [
            ('step', 22000), ('type', 'VER\n'), ('step', 600), ('shot', 'dos'),
            ('type', 'CD \\DESKMATE\n'), ('step', 300),
            ('type', 'MDIAG\n'), ('step', 900),
            ('mousecheck', 'session-preflight'),
            ('type', 'DESK CALENDAR\n'), ('step', 7000), ('shot', 'calendar'),
            ('tap', session.F5), ('step', 700), ('shot', 'f5'),
            ('tap', session.DOWN), ('step', 250),
            ('tap', session.DOWN), ('step', 250),
            ('tap', session.DOWN), ('step', 250), ('shot', 'down3'),
            ('tap', session.ENTER), ('step', 1500), ('shot', 'dialog'),
        ],
    },
    # Keyboard-only Sort: clear, select field, add key, activate OK with Space.
    'verify-sort-kbd': {
        'candidate': 'qrecord-native-group-42-desc-20261214.fil',
        'extract': True,
        'actions': lambda: boot_and_open(None) + open_sort() + [
            ('shot', '00-dialog'),
            ('tap', session.TAB), ('step', 250), ('shot', '01-add-focus'),
            ('tap', session.TAB), ('step', 250), ('shot', '02-ok-focus'),
            ('tap', session.TAB), ('step', 250), ('shot', '03-clear-focus'),
            ('tap', session.ENTER), ('step', 700), ('shot', '04-cleared'),
            ('tap', session.DOWN), ('step', 300), ('shot', '05-field-selected'),
            ('tap', session.TAB), ('step', 250), ('shot', '06-add-focus'),
            ('tap', session.ENTER), ('step', 700), ('shot', '07-key-added'),
            ('tap', session.TAB), ('step', 250), ('shot', '08-ok-focus'),
            ('tap', session.SPACE), ('step', 2500), ('shot', '09-sorted'),
            ('tap', session.ESC), ('step', 2500), ('shot', '10-saved'),
        ],
    },
    # Keyboard-only equality on the multi-field CARMAINT schema.
    'verify-carmaint-find': {
        'candidate_file': 'tests/fixtures/example-derived/filer/carmaint-three-row-20261129.fil',
        'extract': True,
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('shot', '00-dialog'),
            ('tap', session.DOWN), ('step', 400), ('shot', '01-car-selected'),
            ('tap', session.TAB), ('step', 400),
        ] + [('tap', session.UP), ('step', 180)] * 5 + [
            ('tap', session.SPACE), ('step', 400), ('shot', '02-equal'),
            ('tap', session.TAB), ('step', 400), ('shot', '03-value'),
            ('type', 'ZULU7Q9'), ('step', 600), ('shot', '04-predicate'),
            ('tap', session.ENTER), ('step', 3000), ('shot', '05-result'),
            ('tap', session.F4), ('step', 400),
        ] + [('tap', session.DOWN), ('step', 180)] * 10 + [
            ('step', 350), ('shot', '06-count-selected'),
            ('tap', session.ENTER), ('step', 1500), ('shot', '07-count'),
            ('tap', session.ENTER), ('step', 800),
            ('tap', session.ESC), ('step', 2500), ('shot', '08-saved'),
        ],
    },
    # Show that the Fields selector scrolls with keyboard navigation.
    'probe-wheel-mechanism': {
        'candidate_file': 'tests/fixtures/example-derived/filer/carmaint-three-row-20261129.fil',
        'actions': lambda: boot_and_open(None) + open_find() + [
            ('shot', '00-initial'),
        ] + [('tap', session.DOWN), ('step', 220)] * 4 + [
            ('step', 350), ('shot', '01-four-down'),
        ] + [('tap', session.DOWN), ('step', 220)] * 3 + [
            ('step', 350), ('shot', '02-seven-down'),
            ('tap', 0x151), ('step', 500), ('shot', '03-pagedown'),
            ('tap', 0x149), ('step', 500), ('shot', '04-pageup'),
        ],
    },
    # Keyboard-only Sort, second attempt: after Add, focus returns to Fields,
    # so Tab twice reaches OK before Space activates it.
    'verify-sort-kbd2': {
        'candidate': 'qrecord-native-group-42-desc-20261214.fil',
        'extract': True,
        'actions': lambda: boot_and_open(None) + open_sort() + [
            ('shot', '00-dialog'),
            ('tap', session.TAB), ('step', 250), ('tap', session.TAB), ('step', 250),
            ('tap', session.TAB), ('step', 250), ('tap', session.ENTER), ('step', 700),
            ('shot', '01-cleared'),
            ('tap', session.DOWN), ('step', 300), ('shot', '02-field-selected'),
            ('tap', session.TAB), ('step', 250), ('tap', session.ENTER), ('step', 700),
            ('shot', '03-key-added'),
            ('tap', session.TAB), ('step', 250), ('tap', session.TAB), ('step', 250),
            ('shot', '04-ok-focus'),
            ('tap', session.SPACE), ('step', 2500), ('shot', '05-sorted'),
            ('tap', session.ESC), ('step', 2500), ('shot', '06-saved'),
        ],
    },
    # Sort through the keyboard route FR-01 already proved on CARMAINT.
    'probe-sort-keyboard': {
        'candidate': 'qrecord-native-group-42-desc-20261214.fil',
        'extract': True,
        'actions': lambda: boot_and_open(None) + open_sort() + [
            ('tap', session.TAB), ('step', 250), ('shot', 'tab1'),
            ('tap', session.TAB), ('step', 250), ('shot', 'tab2'),
            ('tap', session.TAB), ('step', 250), ('shot', 'tab3'),
            ('tap', session.ENTER), ('step', 700), ('shot', 'cleared'),
            ('tap', session.DOWN), ('step', 250), ('shot', 'down1'),
            ('tap', session.TAB), ('step', 250), ('shot', 'tab-after-down'),
            ('tap', session.ENTER), ('step', 700), ('shot', 'key-added'),
            ('tap', session.TAB), ('step', 250), ('shot', 'tab-before-ok'),
            ('tap', session.ENTER), ('step', 1900), ('shot', 'sorted'),
            ('tap', session.ESC), ('step', 2500), ('shot', 'saved'),
        ],
    },
}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial', nargs='?')
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--headless', action='store_true')
    args = parser.parse_args(argv)
    if args.list:
        for name, spec in TRIALS.items():
            print(name, spec.get('candidate'), 'extract' in spec)
        return 0
    if not args.trial:
        parser.error('trial name required')
    if args.trial not in TRIALS:
        parser.error(f'unknown trial {args.trial!r}')
    spec = TRIALS[args.trial]
    candidates = None
    if spec.get('candidate'):
        data = (FIX / spec['candidate']).read_bytes()
        candidates = {'QRECORD.FIL': data}
    elif spec.get('candidate_file'):
        data = (session.ROOT / spec['candidate_file']).read_bytes()
        candidates = {'QRECORD.FIL': data}
    actions = spec['actions']()
    # Replace the local ('floppy', 0, None) placeholder with the image path by
    # letting session.run inject it: session replaces every floppy action.
    receipt = session.run(
        args.trial, actions, candidates=candidates,
        extract_saved=bool(spec.get('extract')),
        headless=args.headless)
    summary = {key: receipt.get(key) for key in
               ('attempt', 'trial', 'reservation', 'ownership',
                'emulated_guest_ms', 'saved', 'structure', 'receipt_path')}
    if receipt.get('structure'):
        stats = receipt['structure']
        summary['order'] = {
            'records': stats['data_table']['count'],
            'sort_ordinals': stats['data_table']['sort_ordinals'],
            'groups': {key: value['tuples']
                       for key, value in stats['group_ranges'].items()},
            'keys': [item[0] for item in stats['index_order_keys']],
            'sorted_ids': stats['index_ids_sorted'],
        }
    print(json.dumps(summary, indent=1, default=str))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
