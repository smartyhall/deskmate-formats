"""Portable tests for the capture-bound reachability gate.

These cover the harness defect that Telecommunications 008 disclosed: a gesture
sequence was applied and only the final state was examined, so a failure anywhere in
the chain was reported as an absent dialog and no step could be shown to have worked.
They also cover the defects the 2026-12-08 housekeeping review named: truthy findings
accepted as observations, a capture *reference* treated as a capture, and a receipt
that could not tell an attempted-but-unrefused step from an unattempted one.

They need no emulator, no guest and no private fixture. The verifier used here is a
test double: it proves the gate calls it and honours its answer, not that any frame
exists. Passing these tests is not native protocol qualification.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tools' / 'telecom_lab'))

from deskmate_formats.telecom.reachability import (  # noqa: E402
    Capture, Gate, Observation, ReachabilityError, Step,
)
import reachability as telecom  # noqa: E402  (tools/telecom_lab)

DIGEST = 'a' * 64


def capture(reference='cap-1', session='r1', sha256=DIGEST, size=1024):
    return Capture(reference=reference, session=session, sha256=sha256, bytes=size)


def accepts(_capture):
    """A test double standing in for a verifier; it verifies nothing real."""
    return True


def three_steps():
    return Gate([
        Step(id='one', gesture='do the first thing', expect='the first state',
             capture='a frame', requires=('seen',)),
        Step(id='two', gesture='do the second thing', expect='the second state',
             capture='a frame', requires=('seen', 'settled')),
        Step(id='three', gesture='do the third thing', expect='the third state',
             capture='a frame', requires=('seen',)),
    ], session='r1', verify=accepts)


class EvidenceContractTests(unittest.TestCase):
    def test_advances_only_through_confirmed_captured_states(self):
        gate = three_steps()
        self.assertEqual(gate.current.id, 'one')
        gate.apply(Observation('one', capture('cap-1'), {'seen': True}))
        self.assertEqual(gate.current.id, 'two')
        gate.apply(Observation('two', capture('cap-2'), {'seen': True, 'settled': True}))
        gate.apply(Observation('three', capture('cap-3'), {'seen': True}))
        self.assertIsNone(gate.current)
        self.assertTrue(gate.complete)
        receipt = gate.receipt()
        self.assertEqual(receipt['confirmed'], ['one', 'two', 'three'])
        self.assertEqual(receipt['attempted'], ['one', 'two', 'three'])
        self.assertEqual(receipt['not_attempted'], [])
        self.assertEqual(receipt['refused'], [])
        self.assertIsNone(receipt['stopped_at'])
        self.assertEqual(receipt['verification'], 'caller-supplied verifier')
        self.assertTrue(all(record['capture_verified'] is True
                            for record in receipt['records']))

    def test_a_capture_reference_alone_is_not_a_capture(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('one', 'cap-1', {'seen': True}))
        self.assertIn('no structured capture', str(caught.exception))
        receipt = gate.receipt()
        self.assertFalse(receipt['complete'])
        self.assertEqual(receipt['stopped_at'], 'one')
        self.assertEqual(receipt['confirmed'], [])
        self.assertEqual(receipt['attempted'], ['one'])
        self.assertEqual(receipt['observed'], [])
        self.assertEqual(receipt['not_attempted'], ['two', 'three'])
        self.assertIsNone(receipt['failed_observations'][0]['capture'])
        self.assertFalse(receipt['failed_observations'][0]['established'])

    def test_an_empty_capture_reference_is_rejected_before_it_reaches_the_gate(self):
        with self.assertRaises(ValueError):
            Observation('one', capture(''), {'seen': True})

    def test_a_capture_from_another_session_is_refused_and_kept(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('one', capture('cap-9', session='r0'), {'seen': True}))
        self.assertIn("session 'r0'", str(caught.exception))
        failed = gate.receipt()['failed_observations'][0]
        self.assertEqual(failed['capture']['reference'], 'cap-9')
        self.assertFalse(failed['established'])
        self.assertEqual(gate.receipt()['observed'], [])
        self.assertEqual(gate.receipt()['attempted'], ['one'])

    def test_a_string_false_finding_is_malformed_not_satisfied(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('one', capture(), {'seen': 'false'}))
        self.assertIn('not a boolean observation', str(caught.exception))
        receipt = gate.receipt()
        self.assertEqual(receipt['confirmed'], [])
        self.assertEqual(receipt['refused'], ['one'])
        self.assertFalse(receipt['records'][0]['established'])

    def test_numeric_and_other_truthy_findings_are_refused(self):
        for value in (1, 0, None, 'yes', [], {'seen': True}):
            with self.subTest(value=value):
                gate = three_steps()
                with self.assertRaises(ReachabilityError) as caught:
                    gate.apply(Observation('one', capture(), {'seen': value}))
                self.assertIn('not a boolean observation', str(caught.exception))
                failure = gate.receipt()['failed_observations'][0]
                self.assertEqual(failure['findings'], {'seen': value})
                self.assertFalse(failure['established'])

    def test_a_missing_finding_is_refused_and_named(self):
        gate = three_steps()
        gate.apply(Observation('one', capture('cap-1'), {'seen': True}))
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('two', capture('cap-2'), {'seen': True}))
        self.assertIn('settled', str(caught.exception))
        receipt = gate.receipt()
        self.assertEqual(receipt['confirmed'], ['one'])
        self.assertIn('two', receipt['refused'])
        self.assertNotIn('two', receipt['not_attempted'])
        self.assertNotIn('three', receipt['attempted'])

    def test_a_false_finding_is_observed_refused_and_preserved(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('one', capture('cap-x'), {'seen': False}))
        receipt = gate.receipt()
        self.assertEqual(receipt['observed'], ['one'])
        self.assertEqual(receipt['confirmed'], [])
        failure = receipt['failed_observations'][0]
        self.assertEqual(failure['capture']['reference'], 'cap-x')
        self.assertEqual(failure['findings'], {'seen': False})
        self.assertFalse(failure['established'])

    def test_findings_that_are_not_a_mapping_are_refused(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('one', capture(), ['seen']))
        self.assertIn('must be a mapping', str(caught.exception))

    def test_an_observation_of_another_step_is_refused(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('two', capture(), {'seen': True}))
        self.assertIn("expected an observation of 'one'", str(caught.exception))
        self.assertEqual(gate.receipt()['refused'], ['one'])

    def test_an_unknown_step_is_refused(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('ghost', capture(), {'seen': True}))
        self.assertIn("'ghost'", str(caught.exception))

    def test_malformed_captures_cannot_even_be_constructed(self):
        with self.assertRaises(ValueError):
            capture('')
        with self.assertRaises(ValueError):
            capture(session='  ')
        with self.assertRaises(ValueError):
            capture(sha256='not-a-digest')
        with self.assertRaises(ValueError):
            capture(sha256='a' * 63)
        with self.assertRaises(ValueError):
            capture(sha256='A' * 64)
        with self.assertRaises(ValueError):
            capture(size=0)
        with self.assertRaises(ValueError):
            capture(size=-1)
        with self.assertRaises(ValueError):
            capture(size=True)
        with self.assertRaises(ValueError):
            capture(size='1024')

    def test_a_refusal_stops_the_procedure(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('one', capture(), {'seen': False}))
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('one', capture(), {'seen': True}))
        self.assertIn('is stopped at', str(caught.exception))
        self.assertIsNone(gate.current)

    def test_an_unverifiable_capture_is_refused(self):
        gate = Gate([
            Step(id='only', gesture='g', expect='e', capture='c', requires=('seen',)),
        ], session='r1', verify=lambda _capture: False)
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('only', capture(), {'seen': True}))
        self.assertIn('could not be verified', str(caught.exception))
        receipt = gate.receipt()
        self.assertEqual(receipt['observed'], ['only'])
        self.assertEqual(receipt['confirmed'], [])
        self.assertFalse(receipt['failed_observations'][0]['established'])

    def test_a_raising_verifier_fails_closed(self):
        def explodes(_capture):
            raise OSError('the evidence tree is not mounted')

        gate = Gate([
            Step(id='only', gesture='g', expect='e', capture='c', requires=('seen',)),
        ], session='r1', verify=explodes)
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('only', capture(), {'seen': True}))
        self.assertEqual(gate.receipt()['confirmed'], [])

    def test_the_verifier_receives_the_capture_itself(self):
        seen = []
        gate = Gate([
            Step(id='only', gesture='g', expect='e', capture='c', requires=('seen',)),
        ], session='r1', verify=lambda frame: seen.append(frame) or True)
        frame = capture('cap-7', sha256='b' * 64, size=99)
        gate.apply(Observation('only', frame, {'seen': True}))
        self.assertEqual(seen, [frame])

    def test_structure_only_gates_say_so_in_the_receipt(self):
        gate = Gate([
            Step(id='only', gesture='g', expect='e', capture='c', requires=('seen',)),
        ], session='r1')
        gate.apply(Observation('only', capture(), {'seen': True}))
        receipt = gate.receipt()
        self.assertEqual(receipt['verification'], 'none: structure and session checks only')
        self.assertIsNone(receipt['records'][0]['capture_verified'])
        self.assertIn('not re-read', receipt['records'][0]['verification'])

    def test_abort_names_the_reason_and_claims_nothing(self):
        gate = three_steps()
        gate.abort('the terminal never showed the command screen')
        receipt = gate.receipt()
        self.assertEqual(receipt['stopped_at'], 'one')
        self.assertEqual(receipt['confirmed'], [])
        self.assertEqual(receipt['aborted'], ['one'])
        self.assertEqual(receipt['attempted'], [])
        self.assertEqual(receipt['not_attempted'], ['two', 'three'])
        self.assertIn('command screen', receipt['reason'])

    def test_abort_needs_a_reason(self):
        with self.assertRaises(ValueError):
            three_steps().abort('  ')

    def test_nothing_to_confirm_after_the_last_step(self):
        gate = Gate([Step(id='only', gesture='g', expect='e', capture='c',
                          requires=('seen',))], session='r1')
        gate.apply(Observation('only', capture(), {'seen': True}))
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('only', capture(), {'seen': True}))

    def test_a_gate_needs_a_session_and_a_callable_verifier(self):
        step = Step(id='one', gesture='g', expect='e', capture='c', requires=('seen',))
        with self.assertRaises(ValueError):
            Gate([step], session='')
        with self.assertRaises(ValueError):
            Gate([step], session=None)
        with self.assertRaises(TypeError):
            Gate([step], session='r1', verify='accepts')

    def test_a_step_must_require_something(self):
        with self.assertRaises(ValueError):
            Step(id='x', gesture='g', expect='e', capture='c', requires=())
        with self.assertRaises(ValueError):
            Step(id='x', gesture='g', expect='e', capture='c', requires='seen')

    def test_steps_must_be_unique_and_non_empty(self):
        step = Step(id='one', gesture='g', expect='e', capture='c', requires=('seen',))
        with self.assertRaises(ValueError):
            Gate([], session='r1')
        with self.assertRaises(ValueError):
            Gate([step, step], session='r1')
        with self.assertRaises(TypeError):
            Gate([object()], session='r1')

    def test_the_receipt_states_stay_disjoint(self):
        gate = three_steps()
        gate.apply(Observation('one', capture(), {'seen': True}))
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('two', capture(), {'seen': True, 'settled': False}))
        receipt = gate.receipt()
        self.assertEqual(set(receipt['confirmed']) & set(receipt['refused']), set())
        self.assertEqual(set(receipt['confirmed']) & set(receipt['aborted']), set())
        self.assertTrue(set(receipt['confirmed']) <= set(receipt['attempted']))
        self.assertEqual(set(receipt['observed']), {'one', 'two'})
        self.assertEqual(receipt['not_attempted'], ['three'])


class ManualTransferTableTests(unittest.TestCase):
    def test_the_route_is_ordered_and_ends_at_the_open_question(self):
        ids = [step.id for step in telecom.MANUAL_TRANSFER_STEPS]
        self.assertEqual(ids, ['prompt', 'mouse', 'connection', 'terminal-focus',
                               'command-screen', 'transfer-menu', 'dialog',
                               'protocol-selection'])

    def test_every_step_needs_a_capture_and_a_finding(self):
        for step in telecom.MANUAL_TRANSFER_STEPS:
            self.assertTrue(step.capture.strip(), step.id)
            self.assertTrue(step.requires, step.id)

    def test_mouse_readiness_is_mandatory_and_comes_before_the_dialog(self):
        ids = [step.id for step in telecom.MANUAL_TRANSFER_STEPS]
        self.assertLess(ids.index('mouse'), ids.index('terminal-focus'))
        mouse = [step for step in telecom.MANUAL_TRANSFER_STEPS if step.id == 'mouse'][0]
        self.assertEqual(mouse.requires,
                         ('mdiag_resident', 'pointer_advanced', 'two_pointer_samples'))
        self.assertIn('twice', mouse.gesture)

    def test_the_focus_click_is_its_own_step_before_the_chord(self):
        ids = [step.id for step in telecom.MANUAL_TRANSFER_STEPS]
        self.assertLess(ids.index('terminal-focus'), ids.index('command-screen'))
        focus = [step for step in telecom.MANUAL_TRANSFER_STEPS
                 if step.id == 'terminal-focus'][0]
        self.assertIn(str(telecom.TERMINAL_FOCUS_POINT), focus.gesture)
        self.assertNotIn('Alt+C', focus.gesture)
        chord = [step for step in telecom.MANUAL_TRANSFER_STEPS
                 if step.id == 'command-screen'][0]
        self.assertIn('Alt+C', chord.gesture)
        self.assertIn('session_still_online', chord.requires)

    def test_the_route_gate_needs_a_session_and_a_verifier(self):
        with self.assertRaises(TypeError):
            telecom.manual_transfer_gate('r2')
        with self.assertRaises(TypeError):
            telecom.manual_transfer_gate()
        with self.assertRaises(ValueError):
            telecom.manual_transfer_gate('', accepts)
        self.assertEqual(telecom.manual_transfer_gate('r2', accepts).session, 'r2')

    def _reach_command_screen(self, gate, session='r2'):
        for step_id, findings in (
            ('prompt', {'prompt': True}),
            # mouse readiness is mandatory: no dialog step is reachable without it
            ('mouse', {'mdiag_resident': True, 'pointer_advanced': True,
                       'two_pointer_samples': True}),
            ('connection', {'ring': True, 'connect': True, 'online_terminal': True}),
            ('terminal-focus', {'click_delivered': True, 'pointer_over_terminal': True}),
        ):
            gate.apply(Observation(step_id, capture(f'cap-{step_id}', session=session),
                                   findings))
        return gate

    def test_a_session_that_never_reaches_the_dialog_establishes_reachability_only(self):
        gate = self._reach_command_screen(telecom.manual_transfer_gate('r2', accepts))
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('command-screen', capture('after-alt-c', session='r2'),
                                   {'command_screen': False, 'session_still_online': True}))
        self.assertIn('observed as false: command_screen', str(caught.exception))
        receipt = gate.receipt()
        self.assertFalse(receipt['complete'])
        self.assertEqual(receipt['confirmed'],
                         ['prompt', 'mouse', 'connection', 'terminal-focus'])
        self.assertNotIn('protocol-selection', receipt['confirmed'])
        self.assertEqual(receipt['refused'], ['command-screen'])
        self.assertEqual(receipt['not_attempted'], ['transfer-menu', 'dialog',
                                                    'protocol-selection'])
        self.assertEqual(receipt['failed_observations'][0]['capture']['reference'],
                         'after-alt-c')

    def test_the_selection_step_cannot_be_confirmed_from_the_dialog_step(self):
        gate = self._reach_command_screen(telecom.manual_transfer_gate('r2', accepts))
        for step_id, findings in (
            ('command-screen', {'command_screen': True, 'session_still_online': True}),
            ('transfer-menu', {'transfer_menu': True}),
            ('dialog', {'filename_field': True, 'receive': True, 'send': True,
                        'ascii_label': True, 'xmodem_label': True}),
        ):
            gate.apply(Observation(step_id, capture(f'cap-{step_id}', session='r2'),
                                   findings))
        self.assertEqual(gate.current.id, 'protocol-selection')
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('protocol-selection',
                                   capture('dialog-before-gesture', session='r2'),
                                   {'xmodem_selected': False}))
        self.assertNotIn('protocol-selection', gate.receipt()['confirmed'])

    def test_a_gesture_that_leaves_ascii_selected_refuses_the_selection_step(self):
        gate = self._reach_command_screen(telecom.manual_transfer_gate('r2', accepts))
        for step_id, findings in (
            ('command-screen', {'command_screen': True, 'session_still_online': True}),
            ('transfer-menu', {'transfer_menu': True}),
            ('dialog', {'filename_field': True, 'receive': True, 'send': True,
                        'ascii_label': True, 'xmodem_label': True}),
        ):
            gate.apply(Observation(step_id, capture(f'cap-{step_id}', session='r2'),
                                   findings))
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('protocol-selection',
                                   capture('after-radio-click', session='r2'),
                                   {'xmodem_selected': False}))
        receipt = gate.receipt()
        self.assertEqual(receipt['confirmed'][-1], 'dialog')
        self.assertEqual(receipt['refused'], ['protocol-selection'])
        self.assertEqual(receipt['not_attempted'], [])
        failure = receipt['failed_observations'][0]
        self.assertEqual(failure['capture']['reference'], 'after-radio-click')
        self.assertEqual(failure['findings'], {'xmodem_selected': False})
        self.assertFalse(failure['established'])


if __name__ == '__main__':
    unittest.main()
