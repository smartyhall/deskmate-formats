"""The manual `Transfer File` route as an ordered, capture-bound sequence.

Telecommunications 008 intended to reach the dialog with `Alt+C`, `F5`, `T`,
`Enter` and captured only afterwards, so one missing state anywhere in the chain
looked like "the dialog is not there". This module states the chain explicitly, in
the order [Telecommunications 006](../docs/research/deskmate-telecom-006.md) and
[007](../docs/research/deskmate-telecom-007.md) established it, and hands it to
:class:`deskmate_formats.telecom.reachability.Gate` so a harness cannot advance past
a state it did not capture.

The expectations are the ones this laboratory has actually observed. Steps 1-3 are
007's proven preparation, step 4 is 007's terminal-focus click followed by the chord
006 documented, and steps 5-7 are the dialog route. Step 8 is the open question the
campaign exists to answer: whether a captured dialog ever shows `Xmodem` selected.
Nothing here asserts that it does, and a session that stops at step 7 has established
reachability only.
"""

from deskmate_formats.telecom.reachability import Gate, Step

#: Terminal-focus click 007 applies before the `Ctrl+E` chord, in guest pixels.
TERMINAL_FOCUS_POINT = (228, 118)

MANUAL_TRANSFER_STEPS = (
    Step(
        id='prompt',
        gesture='cold boot each station and leave it at the DOS prompt',
        expect='a DOS prompt on both stations',
        capture='one framebuffer per station',
        requires=('prompt',),
    ),
    Step(
        id='mouse',
        gesture='run MOUSE, then MDIAG, and sample the pointer twice',
        expect='the pointer advances and MDIAG is resident',
        capture='two successive pointer samples per station',
        requires=('mdiag_resident', 'pointer_advanced'),
    ),
    Step(
        id='connection',
        gesture='execute the Autolog rows, then Ctrl+E on B and about a second later on A',
        expect='RING to B, CONNECT 300 to both, and the online terminal showing On Line',
        capture='both framebuffers after the connection event',
        requires=('ring', 'connect', 'online_terminal'),
    ),
    Step(
        id='command-screen',
        gesture=f'click the terminal area at {TERMINAL_FOCUS_POINT} on each station, '
                'then apply Alt+C',
        expect='the command screen, with the session still up',
        capture='the command screen on both stations',
        requires=('command_screen',),
    ),
    Step(
        id='transfer-menu',
        gesture='press F5 on the station that will drive the dialog',
        expect='the Open/menu list with Transfer file highlighted',
        capture='the menu before any further key',
        requires=('transfer_menu',),
    ),
    Step(
        id='dialog',
        gesture='press T then Enter',
        expect='the manual Transfer File dialog',
        capture='the dialog',
        requires=('filename_field', 'receive', 'send', 'ascii_label', 'xmodem_label'),
    ),
    Step(
        id='protocol-selection',
        gesture='apply exactly one protocol-group gesture and capture the result',
        expect='Xmodem shown selected in the captured dialog',
        capture='the dialog after the gesture',
        requires=('xmodem_selected',),
    ),
)


def manual_transfer_gate():
    """A fresh gate over the manual transfer route."""
    return Gate(MANUAL_TRANSFER_STEPS)
