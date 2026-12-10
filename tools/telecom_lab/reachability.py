"""The manual `Transfer File` route as an ordered, capture-bound sequence.

Telecommunications 008 intended to reach the dialog with `Alt+C`, `F5`, `T`,
`Enter` and captured only afterwards, so one missing state anywhere in the chain
looked like "the dialog is not there". This module states the chain explicitly, in
the order [Telecommunications 006](../docs/research/deskmate-telecom-006.md) and
[007](../docs/research/deskmate-telecom-007.md) established it, and hands it to
:class:`deskmate_formats.telecom.reachability.Gate` so a harness cannot advance past
a state it did not capture.

The route separates three things the failed session ran together:

- **Mouse readiness is mandatory and comes before any dialog work.** `MOUSE` and
  `MDIAG` must be resident, and the pointer must be sampled twice and shown to move,
  because a pointer that never moves cannot be shown to have delivered a click.
- **The terminal-focus click is its own step.** 007 clicks (228, 118) before its
  `Ctrl+E`, and the chord only works on a focused terminal. How far the click
  reaches is not visible on its own, so the step claims only what a frame can show:
  the click was delivered and the pointer sits over the terminal. The following
  chord is where a focus failure would appear.
- **The chord, and each menu key after it, needs its own capture.** The command
  screen must be seen before `F5`, the menu before `T`, and the dialog before any
  protocol gesture.

Step 8 is the open question the campaign exists to answer: whether a captured dialog
ever shows `Xmodem` selected. Nothing here asserts that it does, and a session that
stops before step 8 has established reachability only.

Two factories make the difference between a structural harness check and a
qualified route explicit. :func:`manual_transfer_gate` requires a session and a
verifier; :func:`structural_transfer_gate` supplies no verifier and therefore can
never report evidence-qualified completion. Offline gate tests over this table are
not native qualification. They check that the harness refuses; they do not show
that any gesture works on a station.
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
        expect='MDIAG is resident and the pointer moved between the two samples',
        capture='two successive pointer samples per station',
        requires=('mdiag_resident', 'pointer_advanced', 'two_pointer_samples'),
    ),
    Step(
        id='connection',
        gesture='execute the Autolog rows, then Ctrl+E on B and about a second later on A',
        expect='RING to B, CONNECT 300 to both, and the online terminal showing On Line',
        capture='both framebuffers after the connection event',
        requires=('ring', 'connect', 'online_terminal'),
    ),
    Step(
        id='terminal-focus',
        gesture=f'click the terminal area at {TERMINAL_FOCUS_POINT} on each station and '
                'confirm the pointer is drawn over the terminal',
        expect='the click is delivered with the pointer over the terminal and the session '
               'still online',
        capture='the terminal after the focus click on each station',
        requires=('click_delivered', 'pointer_over_terminal'),
    ),
    Step(
        id='command-screen',
        gesture='apply Alt+C on each station, without any other key first',
        expect='the command screen, with the session still up',
        capture='the command screen on both stations',
        requires=('command_screen', 'session_still_online'),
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


def manual_transfer_gate(session, verify):
    """A fresh gate over the manual transfer route, bound to a real verifier.

    ``session`` names the run its captures must belong to, and ``verify`` is the
    caller's verifier: it receives a capture and must return ``True`` only if the
    frame exists and matches the recorded digest and size. Both are required,
    because a route that accepted an unverified capture would confirm steps from a
    filename rather than from evidence. No default means a native caller cannot
    accidentally open this route on structural checks alone.
    """
    if not callable(verify):
        raise TypeError('the native transfer route needs a callable verifier that '
                        're-reads each capture')
    return Gate(MANUAL_TRANSFER_STEPS, session=session, verify=verify)


def structural_transfer_gate(session):
    """A structural-only gate over the same route, for offline harness testing.

    It checks sequence, capture shape, provenance and findings, but it reads no
    frame bytes. Its records therefore carry ``established: false`` and its receipt
    reports ``completion: structural_only``; it must never be used to report a
    native result.
    """
    return Gate(MANUAL_TRANSFER_STEPS, session=session)
