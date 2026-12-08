"""Portable tests for the capture-bound reachability gate.

These cover the harness defect that Telecommunications 008 disclosed: a gesture
sequence was applied and only the final state was examined, so a failure anywhere in
the chain was reported as an absent dialog and no step could be shown to have worked.
They need no emulator, no guest and no private fixture.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tools' / 'telecom_lab'))

from deskmate_formats.telecom.reachability import (  # noqa: E402
    Gate, Observation, ReachabilityError, Step,
)
import reachability as telecom  # noqa: E402  (tools/telecom_lab)


def three_steps():
    return Gate([
        Step(id='one', gesture='do the first thing', expect='the first state',
             capture='a frame', requires=('seen',)),
        Step(id='two', gesture='do the second thing', expect='the second state',
             capture='a frame', requires=('seen', 'settled')),
        Step(id='three', gesture='do the third thing', expect='the third state',
             capture='a frame', requires=('seen',)),
    ])


class GateTests(unittest.TestCase):
    def test_advances_only_through_confirmed_captured_states(self):
        gate = three_steps()
        self.assertEqual(gate.current.id, 'one')
        gate.apply(Observation('one', 'cap-1', {'seen': True}))
        self.assertEqual(gate.current.id, 'two')
        gate.apply(Observation('two', 'cap-2', {'seen': True, 'settled': True}))
        gate.apply(Observation('three', 'cap-3', {'seen': True}))
        self.assertIsNone(gate.current)
        self.assertTrue(gate.complete)
        receipt = gate.receipt()
        self.assertEqual(receipt['confirmed'], ['one', 'two', 'three'])
        self.assertEqual(receipt['not_attempted'], [])
        self.assertIsNone(receipt['stopped_at'])

    def test_an_uncaptured_step_is_refused_and_never_confirmed(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('one', '', {'seen': True}))
        self.assertIn('not captured', str(caught.exception))
        receipt = gate.receipt()
        self.assertFalse(receipt['complete'])
        self.assertEqual(receipt['stopped_at'], 'one')
        self.assertEqual(receipt['confirmed'], [])
        self.assertEqual(receipt['not_attempted'], ['one', 'two', 'three'])

    def test_a_missing_finding_is_refused_and_named(self):
        gate = three_steps()
        gate.apply(Observation('one', 'cap-1', {'seen': True}))
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('two', 'cap-2', {'seen': True}))
        self.assertIn('settled', str(caught.exception))
        self.assertEqual(gate.receipt()['confirmed'], ['one'])
        self.assertIn('two', gate.receipt()['not_attempted'])

    def test_a_false_finding_is_not_an_observation(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('one', 'cap-1', {'seen': False}))

    def test_an_observation_of_another_step_is_refused(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('two', 'cap-2', {'seen': True}))
        self.assertIn("expected an observation of 'one'", str(caught.exception))

    def test_a_refusal_stops_the_procedure(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('one', '', {'seen': True}))
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('one', 'cap-1', {'seen': True}))
        self.assertIn('is stopped at', str(caught.exception))
        self.assertIsNone(gate.current)

    def test_abort_names_the_reason_and_claims_nothing(self):
        gate = three_steps()
        gate.abort('the terminal never showed the command screen')
        receipt = gate.receipt()
        self.assertEqual(receipt['stopped_at'], 'one')
        self.assertEqual(receipt['confirmed'], [])
        self.assertIn('command screen', receipt['reason'])

    def test_abort_needs_a_reason(self):
        with self.assertRaises(ValueError):
            three_steps().abort('  ')

    def test_nothing_to_confirm_after_the_last_step(self):
        gate = Gate([Step(id='only', gesture='g', expect='e', capture='c',
                          requires=('seen',))])
        gate.apply(Observation('only', 'cap', {'seen': True}))
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('only', 'cap', {'seen': True}))

    def test_a_step_must_require_something(self):
        with self.assertRaises(ValueError):
            Step(id='x', gesture='g', expect='e', capture='c', requires=())
        with self.assertRaises(ValueError):
            Step(id='x', gesture='g', expect='e', capture='c', requires='seen')

    def test_steps_must_be_unique_and_non_empty(self):
        step = Step(id='one', gesture='g', expect='e', capture='c', requires=('seen',))
        with self.assertRaises(ValueError):
            Gate([])
        with self.assertRaises(ValueError):
            Gate([step, step])
        with self.assertRaises(TypeError):
            Gate([object()])


class ManualTransferTableTests(unittest.TestCase):
    def test_the_route_is_ordered_and_ends_at_the_open_question(self):
        ids = [step.id for step in telecom.MANUAL_TRANSFER_STEPS]
        self.assertEqual(ids, ['prompt', 'mouse', 'connection', 'command-screen',
                               'transfer-menu', 'dialog', 'protocol-selection'])

    def test_every_step_needs_a_capture_and_a_finding(self):
        for step in telecom.MANUAL_TRANSFER_STEPS:
            self.assertTrue(step.capture.strip(), step.id)
            self.assertTrue(step.requires, step.id)

    def test_the_focus_click_precedes_the_chord_that_needs_it(self):
        focus = [step for step in telecom.MANUAL_TRANSFER_STEPS
                 if step.id == 'command-screen'][0]
        self.assertIn(str(telecom.TERMINAL_FOCUS_POINT), focus.gesture)
        self.assertIn('Alt+C', focus.gesture)

    def test_a_session_that_never_reaches_the_dialog_establishes_reachability_only(self):
        gate = telecom.manual_transfer_gate()
        gate.apply(Observation('prompt', 'boot-a,b', {'prompt': True}))
        gate.apply(Observation('mouse', 'mdiag-a,b',
                               {'mdiag_resident': True, 'pointer_advanced': True}))
        gate.apply(Observation('connection', 'online-a,b',
                               {'ring': True, 'connect': True, 'online_terminal': True}))
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('command-screen', 'after-alt-c',
                                   {'command_screen': False}))
        self.assertIn('command_screen', str(caught.exception))
        receipt = gate.receipt()
        self.assertFalse(receipt['complete'])
        self.assertEqual(receipt['confirmed'],
                         ['prompt', 'mouse', 'connection'])
        self.assertNotIn('protocol-selection', receipt['confirmed'])

    def test_the_selection_step_cannot_be_confirmed_from_the_dialog_step(self):
        gate = telecom.manual_transfer_gate()
        for step_id, findings in (
            ('prompt', {'prompt': True}),
            ('mouse', {'mdiag_resident': True, 'pointer_advanced': True}),
            ('connection', {'ring': True, 'connect': True, 'online_terminal': True}),
            ('command-screen', {'command_screen': True}),
            ('transfer-menu', {'transfer_menu': True}),
            ('dialog', {'filename_field': True, 'receive': True, 'send': True,
                        'ascii_label': True, 'xmodem_label': True}),
        ):
            gate.apply(Observation(step_id, f'cap-{step_id}', findings))
        self.assertEqual(gate.current.id, 'protocol-selection')
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('protocol-selection', 'dialog-before-gesture',
                                   {'xmodem_selected': False}))


if __name__ == '__main__':
    unittest.main()
