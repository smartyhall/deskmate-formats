"""Portable tests for the capture-bound reachability gate.

These cover the harness defect that Telecommunications 008 disclosed: a gesture
sequence was applied and only the final state was examined, so a failure anywhere in
the chain was reported as an absent dialog and no step could be shown to have worked.
They also cover the defects the 2026-12-08 housekeeping review named — truthy findings
accepted as observations, a capture *reference* treated as a capture, and a receipt
that could not tell an attempted-but-unrefused step from an unattempted one — and the
2026-12-10 integration review: verification reported as rejected when it never ran,
out-of-order submissions discarded, and structural progress reported as completion.

They need no emulator, no guest and no private fixture. The verifier used here is a
test double: it proves the gate calls it and honours its answer, not that any frame
exists. Passing these tests is not native protocol qualification.
"""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Load the checkout harness by path. Neither ``<checkout>/src`` nor the
# ``tools/telecom_lab`` directory is added to ``sys.path``: the first would let
# this test decide by import order whether the installed package or the checkout
# is executed, and the second would give ``reachability`` a bare identity that
# is not the packaged module under test.
REACHABILITY_SPEC = importlib.util.spec_from_file_location(
    'telecom_lab_reachability', ROOT / 'tools' / 'telecom_lab' / 'reachability.py')
telecom = importlib.util.module_from_spec(REACHABILITY_SPEC)
REACHABILITY_SPEC.loader.exec_module(telecom)

from deskmate_formats.telecom.reachability import (  # noqa: E402
    Capture, Gate, Observation, ReachabilityError, Step,
)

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


def one_step(verify):
    return Gate([Step(id='only', gesture='g', expect='e', capture='c',
                      requires=('seen',))], session='r1', verify=verify)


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
        self.assertTrue(gate.qualified)
        receipt = gate.receipt()
        self.assertEqual(receipt['completion'], 'evidence_qualified')
        self.assertEqual(receipt['confirmed'], ['one', 'two', 'three'])
        self.assertEqual(receipt['verified'], ['one', 'two', 'three'])
        self.assertEqual(receipt['attempted'], ['one', 'two', 'three'])
        self.assertEqual(receipt['not_attempted'], [])
        self.assertEqual(receipt['refused'], [])
        self.assertEqual(receipt['out_of_sequence'], [])
        self.assertIsNone(receipt['stopped_at'])
        self.assertEqual(receipt['verification'], 'caller-supplied verifier')
        self.assertTrue(all(record['capture_verified'] is True
                            for record in receipt['records']))
        self.assertTrue(all(record['verification_state'] == 'accepted'
                            for record in receipt['records']))

    def test_a_capture_reference_alone_is_not_a_capture(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('one', 'cap-1', {'seen': True}))
        self.assertIn('no structured capture', str(caught.exception))
        receipt = gate.receipt()
        self.assertFalse(receipt['complete'])
        self.assertFalse(receipt['structurally_complete'])
        self.assertEqual(receipt['completion'], 'incomplete')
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
        self.assertEqual(receipt['records'][0]['verification_state'], 'not_performed')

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
                self.assertEqual(failure['verification_state'], 'not_performed')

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

    def test_a_refusal_stops_the_procedure(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('one', capture(), {'seen': False}))
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('one', capture(), {'seen': True}))
        self.assertIn('is stopped at', str(caught.exception))
        self.assertIsNone(gate.current)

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

    # -- verification reporting: four distinct states -----------------------

    def test_a_false_finding_does_not_claim_the_verifier_rejected_the_capture(self):
        calls = []

        def verifier(frame):
            calls.append(frame)
            return True

        gate = one_step(verifier)
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('only', capture(), {'seen': False}))
        self.assertEqual(calls, [], 'the verifier must not be called after a refused finding')
        record = gate.receipt()['records'][0]
        self.assertEqual(record['verification_state'], 'not_performed')
        self.assertIsNone(record['capture_verified'])
        self.assertIn('not performed', record['verification'])
        self.assertNotIn('rejected', record['verification'])
        self.assertFalse(record['established'])

    def test_a_malformed_finding_does_not_claim_the_verifier_was_invoked(self):
        calls = []
        gate = one_step(lambda frame: calls.append(frame) or True)
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('only', capture(), {'seen': 'yes'}))
        self.assertEqual(calls, [])
        failure = gate.receipt()['failed_observations'][0]
        self.assertEqual(failure['verification_state'], 'not_performed')
        self.assertIn('not performed', failure['verification'])

    def test_a_rejected_capture_is_reported_as_attempted_and_rejected(self):
        gate = one_step(lambda _capture: False)
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('only', capture(), {'seen': True}))
        receipt = gate.receipt()
        record = receipt['records'][0]
        self.assertEqual(record['verification_state'], 'rejected')
        self.assertIs(record['capture_verified'], False)
        self.assertIn('attempted and rejected', record['verification'])
        self.assertFalse(record['established'])
        self.assertEqual(receipt['verified'], [])
        self.assertEqual(receipt['failed_observations'][0]['verification_state'], 'rejected')

    def test_a_raising_verifier_is_reported_as_attempted_and_failed(self):
        def explodes(_capture):
            raise OSError('the evidence tree is not mounted')

        gate = one_step(explodes)
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('only', capture(), {'seen': True}))
        receipt = gate.receipt()
        record = receipt['records'][0]
        self.assertEqual(record['verification_state'], 'failed')
        self.assertIs(record['capture_verified'], False)
        self.assertIn('attempted and failed', record['verification'])
        self.assertIn('OSError', record['verification'])
        self.assertIn('not mounted', record['verification'])
        self.assertEqual(receipt['confirmed'], [])
        self.assertEqual(receipt['verified'], [])

    def test_an_accepted_capture_is_reported_as_attempted_and_accepted(self):
        gate = one_step(accepts)
        record = gate.apply(Observation('only', capture(), {'seen': True}))
        self.assertEqual(record['verification_state'], 'accepted')
        self.assertIs(record['capture_verified'], True)
        self.assertIn('attempted and accepted', record['verification'])
        self.assertTrue(record['established'])

    def test_a_structural_gate_reports_verification_not_performed(self):
        gate = one_step(None)
        gate.apply(Observation('only', capture(), {'seen': True}))
        receipt = gate.receipt()
        self.assertEqual(receipt['verification'],
                         'none: structure, provenance and content checks only')
        self.assertFalse(receipt['verification_available'])
        record = receipt['records'][0]
        self.assertEqual(record['verification_state'], 'not_performed')
        self.assertIsNone(record['capture_verified'])
        self.assertIn('opened without a verifier', record['verification'])

    def test_a_bare_reference_does_not_claim_verification_was_attempted(self):
        calls = []
        gate = one_step(lambda frame: calls.append(frame) or True)
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('only', 'cap-1', {'seen': True}))
        self.assertEqual(calls, [])
        record = gate.receipt()['records'][0]
        self.assertEqual(record['verification_state'], 'not_performed')
        self.assertIsNone(record['capture_verified'])

    def test_a_capture_from_another_session_does_not_claim_verification(self):
        calls = []
        gate = Gate([Step(id='only', gesture='g', expect='e', capture='c',
                          requires=('seen',))], session='r1',
                    verify=lambda frame: calls.append(frame) or True)
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('only', capture(session='r0'), {'seen': True}))
        self.assertEqual(calls, [])
        record = gate.receipt()['records'][0]
        self.assertEqual(record['verification_state'], 'not_performed')
        self.assertIn('another session', record['verification'])

    def test_the_verifier_receives_the_capture_itself(self):
        seen = []
        gate = one_step(lambda frame: seen.append(frame) or True)
        frame = capture('cap-7', sha256='b' * 64, size=99)
        gate.apply(Observation('only', frame, {'seen': True}))
        self.assertEqual(seen, [frame])

    # -- out-of-order evidence is preserved, not discarded ------------------

    def test_an_out_of_order_submission_keeps_its_own_step_and_evidence(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('two', capture('cap-two'),
                                   {'seen': True, 'settled': True}))
        self.assertIn("expected an observation of 'one'", str(caught.exception))
        receipt = gate.receipt()
        self.assertEqual(receipt['refused'], ['one'])
        self.assertEqual(receipt['confirmed'], [])
        self.assertEqual(receipt['attempted'], [])
        self.assertEqual(receipt['observed'], [])
        self.assertEqual(receipt['not_attempted'], ['two', 'three'])
        self.assertEqual(receipt['out_of_sequence'],
                         [{'expected_step': 'one', 'submitted_step': 'two'}])
        record = receipt['records'][0]
        self.assertEqual(record['step'], 'one')
        self.assertEqual(record['submitted_step'], 'two')
        self.assertIsNone(record['capture'])
        self.assertIsNone(record['findings'])
        self.assertEqual(record['submitted_capture']['reference'], 'cap-two')
        self.assertEqual(record['submitted_findings'],
                         {'seen': True, 'settled': True})
        self.assertFalse(record['attempted'])
        self.assertFalse(record['structure_established'])
        self.assertFalse(record['established'])
        self.assertEqual(record['verification_state'], 'not_performed')
        self.assertEqual(record['rejection_reason'], record['reason'])
        failure = receipt['failed_observations'][0]
        self.assertEqual(failure['submitted_step'], 'two')
        self.assertEqual(failure['submitted_capture']['reference'], 'cap-two')
        self.assertEqual(failure['submitted_findings'],
                         {'seen': True, 'settled': True})
        self.assertFalse(failure['established'])

    def test_an_out_of_order_submission_is_not_an_attempt_at_the_expected_step(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('three', capture(), {'seen': True}))
        self.assertEqual(gate.receipt()['attempted'], [])
        self.assertEqual(gate.receipt()['stopped_at'], 'one')

    def test_an_out_of_order_refusal_remains_terminal(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('two', capture(), {'seen': True, 'settled': True}))
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('one', capture(), {'seen': True}))
        self.assertIn('is stopped at', str(caught.exception))
        self.assertEqual(gate.receipt()['confirmed'], [])

    def test_an_out_of_order_bare_reference_is_kept_without_a_capture(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('two', 'cap-two', {'seen': True}))
        record = gate.receipt()['records'][0]
        self.assertEqual(record['submitted_step'], 'two')
        self.assertIsNone(record['submitted_capture'])
        self.assertEqual(record['submitted_findings'], {'seen': True})
        self.assertIsNone(record['capture'])

    def test_an_unknown_step_is_refused(self):
        gate = three_steps()
        with self.assertRaises(ReachabilityError) as caught:
            gate.apply(Observation('ghost', capture(), {'seen': True}))
        self.assertIn("'ghost'", str(caught.exception))
        self.assertEqual(gate.receipt()['out_of_sequence'],
                         [{'expected_step': 'one', 'submitted_step': 'ghost'}])

    # -- structural progress is not evidence-qualified completion ----------

    def test_structural_completion_is_labelled_and_not_qualified(self):
        gate = Gate([
            Step(id='one', gesture='g', expect='e', capture='c', requires=('seen',)),
        ], session='r1')
        gate.apply(Observation('one', capture(), {'seen': True}))
        self.assertTrue(gate.structurally_complete)
        self.assertFalse(gate.qualified)
        self.assertFalse(gate.complete)
        receipt = gate.receipt()
        self.assertEqual(receipt['completion'], 'structural_only')
        self.assertFalse(receipt['complete'])
        self.assertTrue(receipt['structurally_complete'])
        self.assertEqual(receipt['confirmed'], ['one'])
        self.assertEqual(receipt['verified'], [])
        record = receipt['records'][0]
        self.assertTrue(record['structure_established'])
        self.assertFalse(record['established'])
        self.assertEqual(record['verification_state'], 'not_performed')

    def test_confirmed_observed_attempted_and_verified_are_nested(self):
        gate = three_steps()
        gate.apply(Observation('one', capture(), {'seen': True}))
        with self.assertRaises(ReachabilityError):
            gate.apply(Observation('two', capture(), {'seen': True, 'settled': False}))
        receipt = gate.receipt()
        self.assertEqual(receipt['attempted'], ['one', 'two'])
        self.assertEqual(receipt['observed'], ['one', 'two'])
        self.assertEqual(receipt['confirmed'], ['one'])
        self.assertEqual(receipt['verified'], ['one'])
        self.assertTrue(set(receipt['verified']) <= set(receipt['confirmed']))
        self.assertTrue(set(receipt['confirmed']) <= set(receipt['observed']))
        self.assertTrue(set(receipt['observed']) <= set(receipt['attempted']))
        self.assertEqual(set(receipt['confirmed']) & set(receipt['refused']), set())
        self.assertEqual(set(receipt['confirmed']) & set(receipt['aborted']), set())

    def test_abort_names_the_reason_and_claims_nothing(self):
        gate = three_steps()
        gate.abort('the terminal never showed the command screen')
        receipt = gate.receipt()
        self.assertEqual(receipt['stopped_at'], 'one')
        self.assertFalse(receipt['complete'])
        self.assertEqual(receipt['confirmed'], [])
        self.assertEqual(receipt['aborted'], ['one'])
        self.assertEqual(receipt['attempted'], [])
        self.assertEqual(receipt['not_attempted'], ['two', 'three'])
        self.assertIn('command screen', receipt['reason'])
        self.assertEqual(receipt['records'][0]['verification_state'], 'not_performed')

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

    def test_the_native_route_factory_needs_a_session_and_a_verifier(self):
        with self.assertRaises(TypeError):
            telecom.manual_transfer_gate('r2')
        with self.assertRaises(TypeError):
            telecom.manual_transfer_gate()
        with self.assertRaises(ValueError):
            telecom.manual_transfer_gate('', accepts)
        with self.assertRaises(TypeError):
            telecom.manual_transfer_gate('r2', None)
        with self.assertRaises(TypeError):
            telecom.manual_transfer_gate('r2', 'accepts')
        gate = telecom.manual_transfer_gate('r2', accepts)
        self.assertEqual(gate.session, 'r2')
        self.assertEqual(gate.receipt()['verification'], 'caller-supplied verifier')

    def test_the_structural_route_factory_is_labelled_for_offline_use(self):
        gate = telecom.structural_transfer_gate('r2')
        self.assertEqual(gate.receipt()['verification'],
                         'none: structure, provenance and content checks only')
        for step in gate.steps:
            gate.apply(Observation(step.id, capture(f'cap-{step.id}', session='r2'),
                                   {name: True for name in step.requires}))
        receipt = gate.receipt()
        self.assertTrue(receipt['structurally_complete'])
        self.assertFalse(receipt['qualified'])
        self.assertFalse(receipt['complete'])
        self.assertEqual(receipt['completion'], 'structural_only')
        self.assertEqual(receipt['verified'], [])
        self.assertTrue(all(record['established'] is False
                            for record in receipt['records']))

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
