"""The virtual modem pair must behave as the campaign report describes.

Every case here is a synthetic byte exchange: no emulator, no guest, no files.
The escape cases pin the two guard intervals and the rule that undecided plus
runs are payload, never local echo and never silently dropped.
"""
import unittest

from deskmate_formats.telecom.link import (
    ACCEPTED, PARTIAL, REJECTED, UNKNOWN, DeliveryError, LinkError, SendReceipt,
)
from deskmate_formats.telecom.modem import ModemConfig, ModemPair, VirtualModem

GUARD = 1000


def build(auto_answer=1, numbers=('5550100', '5550100'), a_echo=False, **config):
    out = {'a': bytearray(), 'b': bytearray()}
    config_a = ModemConfig(baud=300, echo=a_echo, guard_ms=GUARD)
    config_b = ModemConfig(baud=300, echo=False, guard_ms=GUARD, auto_answer=auto_answer)
    for key, value in config.items():
        setattr(config_b, key, value)
    a = VirtualModem(number=numbers[0], config=config_a, name='a')
    b = VirtualModem(number=numbers[1], config=config_b, name='b')
    a.sink = out['a'].extend
    b.sink = out['b'].extend
    return ModemPair(a, b), a, b, out


def connected(auto_answer=1):
    pair, a, b, out = build(auto_answer=auto_answer)
    pair.feed(a, b'AT D5550100\r\n', 0)
    b.tick(1)
    assert a.connected and b.connected
    return pair, a, b, out


class PrologueTests(unittest.TestCase):
    def test_telecom_hangup_prologue_is_accepted(self):
        pair, a, _, out = build()
        pair.feed(a, b'\x00+++AT H\r\n', 0)
        self.assertIn(b'OK\r\n', bytes(out['a']))
        self.assertEqual(a.state, 'command')

    def test_nul_padding_and_line_feeds_are_inert(self):
        pair, a, _, out = build()
        pair.feed(a, b'\x00\x00AT\r\n\n\n', 0)
        self.assertIn(b'OK\r\n', bytes(out['a']))
        self.assertEqual(a.registers, {})

    def test_setup_line_with_several_commands(self):
        pair, a, _, out = build()
        pair.feed(a, b'AT X1 S10=20\r\n', 0)
        self.assertEqual(a.selectors, {'X': 1})
        self.assertEqual(a.registers, {'S10': 20})
        self.assertEqual(bytes(out['a']).count(b'OK\r\n'), 1)

    def test_unknown_command_is_an_error_not_a_crash(self):
        pair, a, _, out = build()
        pair.feed(a, b'AT ?BOGUS\r\n', 0)
        self.assertIn(b'ERROR\r\n', bytes(out['a']))


class DialTests(unittest.TestCase):
    def test_dial_rings_and_auto_answers_into_data_mode(self):
        pair, a, b, _ = build()
        pair.feed(a, b'AT S7=60\r\n', 0)
        pair.feed(a, b'AT X1 S10=20 DT5550100\r\n', 5)
        self.assertTrue(b.ringing)
        b.tick(10)
        self.assertTrue(a.connected)
        self.assertTrue(b.connected)
        self.assertEqual(a.state, 'data')
        self.assertEqual(a.line_state(), {'dcd': 1})

    def test_dial_without_digits_reports_no_dialtone(self):
        pair, a, _, out = build()
        pair.feed(a, b'AT D\r\n', 0)
        self.assertIn(b'NO DIALTONE\r\n', bytes(out['a']))
        self.assertFalse(a.connected)

    def test_dial_to_absent_extension_reports_no_answer(self):
        pair, a, _, out = build(numbers=('5550100', '5550199'))
        pair.feed(a, b'AT D 5550100\r\n', 0)
        self.assertIn(b'NO ANSWER\r\n', bytes(out['a']))
        self.assertFalse(a.connected)

    def test_second_call_to_busy_peer_reports_busy(self):
        pair, a, b, out = build(auto_answer=0)
        pair.feed(a, b'AT D5550100\r\n', 0)
        self.assertTrue(b.ringing)
        pair.feed(b, b'ATA\r\n', 5)
        self.assertTrue(a.connected)
        # A dial is only a command after the guard-time escape returns the
        # modem to command mode; in data mode the same bytes are payload.
        pair.feed(a, b'+++', 5 + GUARD)
        a.tick(5 + 2 * GUARD)
        pair.feed(a, b'AT D5550100\r\n', 5000)
        self.assertIn(b'BUSY\r\n', bytes(out['a']))


class EscapePayloadTests(unittest.TestCase):
    def test_embedded_double_plus_is_forwarded_without_local_echo(self):
        pair, a, b, out = connected()
        pair.feed(a, b'A++B', 20)
        self.assertEqual(pair.totals['a_to_b'], 4)
        self.assertTrue(bytes(out['b']).endswith(b'A++B'))
        self.assertNotIn(b'A++B', bytes(out['a']))

    def test_one_trailing_plus_is_flushed_when_no_byte_follows(self):
        pair, a, b, out = connected()
        pair.feed(a, b'X+', 20)
        self.assertEqual(a.pending_payload(), b'+')
        pair.tick(20 + GUARD)
        self.assertEqual(a.pending_payload(), b'')
        self.assertEqual(pair.totals['a_to_b'], 2)
        self.assertTrue(bytes(out['b']).endswith(b'X+'))

    def test_two_trailing_pluses_are_flushed_when_no_byte_follows(self):
        pair, a, b, out = connected()
        pair.feed(a, b'X++', 20)
        self.assertEqual(a.pending_payload(), b'++')
        pair.tick(20 + GUARD)
        self.assertEqual(a.pending_payload(), b'')
        self.assertEqual(pair.totals['a_to_b'], 3)
        self.assertTrue(bytes(out['b']).endswith(b'X++'))

    def test_three_pluses_are_payload_without_the_pre_guard(self):
        pair, a, b, out = connected()
        pair.feed(a, b'X+++Y', 20)
        self.assertEqual(pair.totals['a_to_b'], 5)
        self.assertTrue(bytes(out['b']).endswith(b'X+++Y'))
        self.assertEqual(a.state, 'data')
        self.assertFalse(a.escape_pending)

    def test_four_consecutive_pluses_are_all_payload(self):
        pair, a, b, out = connected()
        pair.feed(a, b'++++', 20)
        # Three pluses without a qualifying pre-guard are forwarded at once; the
        # fourth is a fresh one-plus run, flushed when its guard window ends.
        pair.tick(20 + GUARD)
        self.assertEqual(pair.totals['a_to_b'], 4)
        self.assertTrue(bytes(out['b']).endswith(b'++++'))

    def test_guarded_fourth_plus_cancels_the_escape_candidate(self):
        pair, a, b, out = connected()
        pair.feed(a, b'PAY', 20)
        at = 20 + GUARD
        pair.feed(a, b'+++', at)
        self.assertTrue(a.escape_pending)
        pair.feed(a, b'+', at + 10)
        self.assertFalse(a.escape_pending)
        self.assertEqual(a.state, 'data')
        self.assertEqual(pair.totals['a_to_b'], 7)
        self.assertTrue(bytes(out['b']).endswith(b'PAY++++'))

    def test_plus_run_split_across_feeds_does_not_manufacture_silence(self):
        pair, a, b, out = connected()
        pair.feed(a, b'+', 20)
        pair.feed(a, b'+', 40)
        pair.feed(a, b'+', 60)
        self.assertFalse(a.escape_pending)
        self.assertEqual(a.tick(60 + GUARD), [])
        self.assertEqual(a.state, 'data')
        self.assertNotIn(b'OK\r\n', bytes(out['a']))
        self.assertEqual(pair.totals['a_to_b'], 3)
        self.assertTrue(bytes(out['b']).endswith(b'+++'))

    def test_escape_immediately_after_connect_is_payload(self):
        pair, a, b, out = connected()
        pair.feed(a, b'+++', 2)
        a.tick(2 + GUARD)
        self.assertEqual(a.state, 'data')
        self.assertEqual(pair.totals['a_to_b'], 3)
        self.assertTrue(bytes(out['b']).endswith(b'+++'))
        self.assertNotIn(b'OK\r\n', bytes(out['a']))

    def test_escape_immediately_after_ato_is_payload_until_the_guard_elapses(self):
        pair, a, b, out = connected()
        at = 1 + GUARD
        pair.feed(a, b'+++', at)
        a.tick(at + GUARD)
        self.assertEqual(a.state, 'command')
        pair.feed(a, b'ATO\r\n', 5000)
        self.assertEqual(a.state, 'data')
        pair.feed(a, b'+++', 5001)
        a.tick(5001 + GUARD)
        self.assertEqual(a.state, 'data')
        self.assertEqual(pair.totals['a_to_b'], 3)
        self.assertTrue(bytes(out['b']).endswith(b'+++'))

    def test_plus_run_split_beyond_the_guard_is_forwarded_in_order(self):
        pair, a, b, out = connected()
        pair.feed(a, b'+', 20)
        pair.tick(20 + GUARD)
        pair.feed(a, b'++', 20 + GUARD + 1)
        pair.tick(20 + 2 * GUARD + 2)
        self.assertEqual(pair.totals['a_to_b'], 3)
        self.assertTrue(bytes(out['b']).endswith(b'+++'))

    def test_interrupted_escape_forwards_plus_run_and_the_interrupting_byte(self):
        pair, a, b, out = connected()
        pair.feed(a, b'PAY', 20)
        pair.feed(a, b'+++', 30 + GUARD)
        self.assertTrue(a.escape_pending)
        pair.feed(a, b'X', 40 + GUARD)
        self.assertEqual(a.state, 'data')
        self.assertEqual(pair.totals['a_to_b'], 7)
        self.assertTrue(bytes(out['b']).endswith(b'PAY+++X'))
        self.assertEqual(a.events[-1]['event'], 'escape_aborted')

    def test_valid_guarded_escape_consumes_only_the_pluses(self):
        pair, a, b, out = connected()
        pair.feed(a, b'PAY', 20)
        at = 20 + GUARD
        pair.feed(a, b'+++', at)
        pair.tick(at + GUARD)
        self.assertEqual(a.state, 'command')
        self.assertEqual(pair.totals['a_to_b'], 3)
        pair.feed(a, b'ATH\r\n', at + GUARD + 100)
        self.assertFalse(a.connected)
        self.assertFalse(b.connected)
        self.assertIn(b'NO CARRIER\r\n', bytes(out['b']))

    def test_flush_forwards_payload_still_held_at_session_end(self):
        pair, a, b, out = connected()
        pair.feed(a, b'Z++', 20)
        self.assertEqual(a.pending_payload(), b'++')
        pair.flush(25)
        self.assertEqual(a.pending_payload(), b'')
        self.assertEqual(pair.totals['a_to_b'], 3)
        self.assertTrue(bytes(out['b']).endswith(b'Z++'))

    def test_three_pluses_after_guard_are_an_escape_even_though_previously_payload(self):
        pair, a, b, out = connected()
        pair.feed(a, b'X', 20)
        at = 20 + GUARD
        pair.feed(a, b'+++', at)
        pair.tick(at + GUARD)
        self.assertEqual(a.state, 'command')
        self.assertEqual(pair.totals['a_to_b'], 1)
        self.assertTrue(bytes(out['b']).endswith(b'X'))

    def test_return_from_command_mode_resumes_data(self):
        pair, a, b, out = connected()
        pair.feed(a, b'+++', 1 + GUARD)
        pair.tick(1 + 3 * GUARD)
        self.assertEqual(a.state, 'command')
        pair.feed(a, b'ATO\r\n', 4000)
        self.assertEqual(a.state, 'data')
        self.assertIn(b'OK\r\n', bytes(out['a']))
        pair.feed(a, b'hello', 5000)
        self.assertEqual(pair.totals['a_to_b'], 5)
        self.assertTrue(bytes(out['b']).endswith(b'hello'))


class LifecycleTests(unittest.TestCase):
    def dial_pending(self):
        pair, a, b, out = build(auto_answer=0)
        pair.feed(a, b'AT D5550100\r\n', 0)
        self.assertTrue(a.dialing)
        self.assertTrue(b.ringing)
        return pair, a, b, out

    def test_caller_cancel_before_answer_prevents_connection(self):
        pair, a, b, out = self.dial_pending()
        pair.feed(a, b'ATH\r\n', 100)
        self.assertIn(b'OK\r\n', bytes(out['a']))
        self.assertFalse(a.dialing)
        self.assertFalse(b.ringing)
        b.tick(5000)
        self.assertFalse(a.connected)
        self.assertFalse(b.connected)
        self.assertIsNone(pair.pending_call)
        pair.feed(b, b'ATA\r\n', 6000)
        self.assertFalse(b.connected)
        self.assertIn(b'NO CARRIER\r\n', bytes(out['b']))

    def test_auto_answer_after_caller_cancel_does_not_connect(self):
        pair, a, b, out = build(auto_answer=1)
        pair.feed(a, b'AT D5550100\r\n', 0)
        pair.feed(a, b'ATH\r\n', 10)
        for moment in range(20, 5000, 100):
            b.tick(moment)
        self.assertFalse(a.connected)
        self.assertFalse(b.connected)
        self.assertFalse(b.ringing)

    def test_reset_during_pending_call_cancels_the_ring(self):
        pair, a, b, _ = self.dial_pending()
        pair.feed(a, b'ATZ\r\n', 100)
        self.assertFalse(a.dialing)
        self.assertFalse(b.ringing)
        self.assertIsNone(pair.pending_call)
        b.tick(5000)
        self.assertFalse(b.connected)

    def test_reset_on_the_callee_aborts_the_callers_dial(self):
        pair, a, b, out = self.dial_pending()
        pair.feed(b, b'ATZ\r\n', 100)
        self.assertIsNone(pair.pending_call)
        self.assertFalse(a.dialing)
        self.assertFalse(b.ringing)
        self.assertIn(b'NO CARRIER\r\n', bytes(out['a']))

    def test_reset_during_established_call_drops_carrier_on_both_ends(self):
        pair, a, b, out = connected()
        pair.feed(a, b'+++', 1 + GUARD)
        pair.tick(1 + 3 * GUARD)
        pair.feed(a, b'ATZ\r\n', 4000)
        self.assertFalse(a.connected)
        self.assertFalse(b.connected)
        self.assertEqual(a.line_state(), {'dcd': 0})
        self.assertEqual(b.line_state(), {'dcd': 0})
        self.assertIn(b'NO CARRIER\r\n', bytes(out['b']))

    def test_hangup_after_connection_clears_both_ends(self):
        pair, a, b, out = connected()
        pair.feed(a, b'+++', 1 + GUARD)
        pair.tick(1 + 3 * GUARD)
        pair.feed(a, b'ATH\r\n', 4000)
        self.assertFalse(a.connected)
        self.assertFalse(b.connected)
        self.assertEqual(a.line_state(), {'dcd': 0})
        self.assertIn(b'NO CARRIER\r\n', bytes(out['b']))

    def test_manual_answer_connects_and_auto_answer_is_off(self):
        pair, a, b, out = self.dial_pending()
        b.tick(3000)
        self.assertFalse(b.connected)
        self.assertIn(b'RING\r\n', bytes(out['b']))
        pair.feed(b, b'ATA\r\n', 4000)
        self.assertTrue(a.connected)
        self.assertTrue(b.connected)
        self.assertIn(b'CONNECT 300\r\n', bytes(out['a']))

    def test_subsequent_redial_succeeds_after_a_cancelled_call(self):
        pair, a, b, _ = build(auto_answer=1)
        pair.feed(a, b'AT D5550100\r\n', 0)
        pair.feed(a, b'ATH\r\n', 50)
        self.assertFalse(a.dialing)
        pair.feed(a, b'AT D5550100\r\n', 2000)
        b.tick(2001)
        self.assertTrue(a.connected)
        self.assertTrue(b.connected)

    def test_offer_call_is_refused_while_ringing(self):
        pair, a, b, _ = self.dial_pending()
        self.assertIsNone(b.offer_call(50, caller='5550199'))

    def test_delivery_to_a_disconnected_guest_is_reported(self):
        pair, a, b, _ = connected()
        b.peer_hung_up(30)
        accepted = b.deliver(b'LATE')
        self.assertEqual(accepted, 0)
        self.assertEqual(b.events[-1]['event'], 'discarded_peer_bytes')


class CommandSemanticsTests(unittest.TestCase):
    def test_ate0_disables_echo_and_ate1_restores_it(self):
        pair, a, _, out = build()
        pair.feed(a, b'ATE0\r\n', 0)
        self.assertFalse(a.config.echo)
        mark = len(out['a'])
        pair.feed(a, b'AT\r\n', 1)
        self.assertEqual(bytes(out['a'][mark:]), b'OK\r\n')
        pair.feed(a, b'ATE1\r\n', 2)
        self.assertTrue(a.config.echo)
        mark = len(out['a'])
        pair.feed(a, b'AT\r\n', 3)
        self.assertEqual(bytes(out['a'][mark:]), b'AT\r\nOK\r\n')

    def test_atv0_switches_to_numeric_result_codes(self):
        pair, a, _, out = build()
        pair.feed(a, b'ATV0\r\n', 0)
        self.assertFalse(a.config.verbose)
        mark = len(out['a'])
        pair.feed(a, b'AT\r\n', 1)
        self.assertEqual(bytes(out['a'][mark:]), b'0\r\n')

    def test_numeric_result_codes_cover_connect_and_ring(self):
        pair, a, b, out = build(auto_answer=0)
        pair.feed(a, b'ATV0\r\n', 0)
        pair.feed(b, b'ATV0\r\n', 0)
        mark_a, mark_b = len(out['a']), len(out['b'])
        pair.feed(a, b'ATD5550100\r\n', 10)
        b.tick(11)
        self.assertIn(b'2\r\n', bytes(out['b'][mark_b:]))
        pair.feed(b, b'ATA\r\n', 20)
        self.assertEqual(bytes(out['a'][mark_a:]), b'1\r\n')
        self.assertIn(b'1\r\n', bytes(out['b'][mark_b:]))

    def test_echo_and_verbose_survive_connection_escape_and_hangup(self):
        pair, a, b, out = build()
        pair.feed(a, b'ATE0V0\r\n', 0)
        self.assertFalse(a.config.echo)
        self.assertFalse(a.config.verbose)
        pair.feed(a, b'ATD5550100\r\n', 10)
        b.tick(11)
        self.assertIn(b'1\r\n', bytes(out['a']))
        pair.feed(a, b'+++', 20)
        pair.tick(20 + 2 * GUARD)
        self.assertFalse(a.config.echo)
        self.assertFalse(a.config.verbose)
        pair.feed(a, b'ATH\r\n', 4000)
        self.assertFalse(a.config.echo)
        self.assertFalse(a.config.verbose)

    def test_atz_restores_the_profile_defaults(self):
        pair, a, _, _ = build(a_echo=True)
        pair.feed(a, b'ATE0V0\r\n', 0)
        self.assertFalse(a.config.echo)
        pair.feed(a, b'ATZ\r\n', 1)
        self.assertTrue(a.config.echo)
        self.assertTrue(a.config.verbose)

    def test_invalid_echo_selector_is_an_error_and_changes_nothing(self):
        pair, a, _, out = build(a_echo=True)
        pair.feed(a, b'ATE2\r\n', 0)
        self.assertIn(b'ERROR\r\n', bytes(out['a']))
        self.assertTrue(a.config.echo)

    def test_recorded_only_selectors_are_reported_and_have_no_effect(self):
        pair, a, _, out = build()
        pair.feed(a, b'ATX1M0Q1S7=60\r\n', 0)
        self.assertEqual(a.selectors, {'X': 1, 'M': 0, 'Q': 1})
        self.assertEqual(a.registers, {'S7': 60})
        self.assertTrue(a.config.verbose)
        self.assertIn(b'OK\r\n', bytes(out['a']))
        self.assertEqual(a.accepted_unimplemented, {'X', 'M', 'Q', 'S7'})
        self.assertNotIn('Q', a.capabilities()['declared_commands'])
        self.assertNotIn('Q', a.capabilities()['applied_in_session'])

    def test_unsupported_ampersand_command_is_refused(self):
        pair, a, _, out = build()
        pair.feed(a, b'AT&F\r\n', 0)
        self.assertIn(b'ERROR\r\n', bytes(out['a']))
        self.assertIn('&F', a.unsupported)

    def test_atd_without_digits_after_a_previous_number_redials_it(self):
        pair, a, _, _ = build(auto_answer=0)
        pair.feed(a, b'ATD5550100\r\n', 0)
        pair.feed(a, b'ATH\r\n', 10)
        pair.feed(a, b'ATD\r\n', 20)
        self.assertTrue(a.dialing)

    def test_identity_is_emitted_for_ati(self):
        pair, a, _, out = build()
        pair.feed(a, b'ATI3\r\n', 0)
        self.assertIn(b'TELECOM001 VIRTUAL MODEM\r\n', bytes(out['a']))

    def test_capabilities_distinguishes_the_three_classes(self):
        pair, a, _, _ = build()
        pair.feed(a, b'ATE0X1Q1&F\r\n', 0)
        report = a.capabilities()
        self.assertIn('E', report['applied_in_session'])
        self.assertIn('E', report['declared_commands'])
        self.assertIn('X', report['accepted_unimplemented'])
        self.assertIn('Q', report['accepted_unimplemented'])
        self.assertIn('&F', report['unsupported'])
        self.assertIn('not general Hayes compatibility', report['implementation'])


class PumpIntegrationTests(unittest.TestCase):
    class FakePort:
        def __init__(self, data=b'', lost=0, ms=7, taken=0, pending=0):
            self.data = data
            self.lost = lost
            self.ms = ms
            self.taken = taken
            self.pending = pending
            self.lines = None
            self._first = True
            self._initial_taken = None
            self._initial_pending = None
            self._last_taken = None

        def receive_all(self):
            baseline = self._first
            delta = 0 if baseline else self.taken - self._last_taken
            if baseline:
                self._first = False
                self._initial_taken = self.taken
                self._initial_pending = self.pending
            self._last_taken = self.taken
            return self.data, {'lost': self.lost, 'ms': self.ms,
                               'from': 0, 'next': len(self.data),
                               'pos': len(self.data), 'taken': self.taken,
                               'taken_total': self.taken,
                               'consumed_delta': delta, 'retained': 0,
                               'pending': self.pending, 'reads': 1,
                               'drained': True, 'baseline': baseline,
                               'initial_taken': self._initial_taken,
                               'initial_pending': self._initial_pending}

        def set_lines(self, **values):
            self.lines = values

    def test_pump_drives_status_lines_from_modem_state(self):
        pair, a, b, _ = build()
        port_a, port_b = self.FakePort(), self.FakePort()
        pair.pump([port_a, port_b], 100)
        self.assertEqual(port_a.lines, {'dcd': 0, 'ri': 0})
        self.assertEqual(port_b.lines, {'dcd': 0, 'ri': 0})
        self.assertEqual(pair.events[-1]['event'], 'observed')

    def test_pump_refuses_a_receipt_that_reports_loss(self):
        pair, a, b, _ = build()
        with self.assertRaises(DeliveryError):
            pair.pump([self.FakePort(b'A', lost=4), self.FakePort()], 100)
        self.assertEqual(pair.events[-1]['event'], 'observed_loss')

    def test_pump_marks_a_command_mode_reply_as_offered_to_the_guest(self):
        pair, a, b, out = build()
        pair.pump([self.FakePort(b'AT\r\n'), self.FakePort()], 100)
        self.assertIn(b'OK\r\n', bytes(out['a']))

    def test_guest_write_rejection_fails_closed(self):
        pair, a, b, _ = connected()
        b.sink = lambda data: SendReceipt(len(data), 0, REJECTED)
        with self.assertRaises(DeliveryError):
            pair.feed(a, b'X', 10)

    def test_connection_result_rejection_fails_closed(self):
        pair, a, b, _ = build()
        b.sink = lambda data: SendReceipt(len(data), 0, REJECTED)
        pair.feed(a, b'AT D5550100\r\n', 0)
        with self.assertRaises(DeliveryError):
            pair.tick(1)

    def test_guest_write_acceptance_is_counted(self):
        pair, a, b, _ = build()
        delivered = []
        b.sink = lambda data: (delivered.append(bytes(data)),
                               SendReceipt(len(data), len(data), ACCEPTED))[1]
        pair.feed(a, b'AT D5550100\r\n', 0)
        b.tick(1)
        pair.feed(a, b'X', 10)
        self.assertEqual(delivered[-1], b'X')
        self.assertEqual(pair.totals['a_to_b'], 1)

    def test_pump_reports_the_baseline_queue_and_taken_counter(self):
        pair, a, b, _ = build()
        pair.pump([self.FakePort(taken=12, pending=3), self.FakePort()], 100)
        baseline = pair.accounting_summary()['port_baseline']
        self.assertEqual(baseline['a'], {'taken': 12, 'pending': 3})
        self.assertEqual(baseline['b'], {'taken': 0, 'pending': 0})

    def test_port_consumption_includes_modem_generated_bytes(self):
        pair, a, b, _ = connected()
        port = self.FakePort(taken=4)
        pair.pump([port, self.FakePort()], 100)
        port.taken = 37
        pair.pump([port, self.FakePort()], 110)
        # CONNECT and RING were already taken by the UARTs; that aggregate port
        # population is not the peer-payload total and must not be compared
        # with it as if the bytes were the same population.
        summary = pair.accounting_summary()
        self.assertEqual(summary['port_consumed'], 33)
        self.assertEqual(summary['totals'], {'a_to_b': 0, 'b_to_a': 0})
        self.assertIn('not the relayed peer-payload', summary['port_consumed_domain'])

    def test_failed_baseline_read_fails_closed(self):
        pair, a, b, _ = build()

        class Broken(self.FakePort):
            def receive_all(self):
                raise LinkError('endpoint busy')

        with self.assertRaises(LinkError):
            pair.pump([Broken(), self.FakePort()], 100)
        self.assertTrue(pair.failed)
        self.assertEqual(pair.close(110, aborted=True)['status'], 'incomplete')

    def test_pump_refuses_more_delivery_after_a_failure(self):
        pair, a, b, _ = build()
        with self.assertRaises(DeliveryError):
            pair.pump([self.FakePort(b'A', lost=4), self.FakePort()], 100)
        with self.assertRaises(DeliveryError):
            pair.pump([self.FakePort(), self.FakePort()], 110)


class BatchedTimingTests(unittest.TestCase):
    def test_one_batch_shares_arrival_and_does_not_invent_a_guard(self):
        pair, a, b, _ = connected()
        pair.feed(a, b'TEXT+++MORE', 100)
        # Payload and plus run arrived in one batch, so no pre-guard exists and
        # every byte is payload.  The campaign report must not read a per-byte
        # timestamp out of a batched receipt.
        self.assertEqual(pair.totals['a_to_b'], 11)
        self.assertEqual(a.state, 'data')
        self.assertFalse(a.escape_pending)


class AtoLineEndingTests(unittest.TestCase):
    def escaped(self):
        pair, a, b, out = connected()
        at = 1 + GUARD
        pair.feed(a, b'+++', at)
        a.tick(at + GUARD)
        self.assertEqual(a.state, 'command')
        return pair, a, b, out

    def test_ato_with_crlf_in_one_batch_consumes_the_optional_lf(self):
        pair, a, b, out = self.escaped()
        pair.feed(a, b'ATO\r\n', 5000)
        self.assertEqual(a.state, 'data')
        self.assertEqual(pair.totals['a_to_b'], 0)

    def test_lf_in_a_later_batch_is_payload_and_cannot_disappear(self):
        pair, a, b, out = self.escaped()
        pair.feed(a, b'ATO\r', 5000)
        pair.feed(a, b'\n', 5001)
        self.assertEqual(a.state, 'data')
        self.assertEqual(pair.totals['a_to_b'], 1)
        self.assertTrue(bytes(out['b']).endswith(b'\n'))


class BatchedLifecycleTests(unittest.TestCase):
    def test_dial_and_hangup_in_one_batch_are_applied_in_order(self):
        pair, a, b, _ = build(auto_answer=0)
        pair.feed(a, b'AT D5550100\r\nATH\r\n', 0)
        self.assertIsNone(pair.pending_call)
        self.assertFalse(a.dialing)
        self.assertFalse(a.connected)
        self.assertFalse(b.ringing)
        b.tick(5000)
        self.assertFalse(b.connected)

    def test_dial_and_reset_in_one_batch_leave_no_stale_call(self):
        pair, a, b, _ = build(auto_answer=0)
        pair.feed(a, b'AT D5550100\r\nATZ\r\n', 0)
        self.assertIsNone(pair.pending_call)
        self.assertFalse(a.dialing)
        self.assertFalse(b.ringing)

    def test_failed_dial_clears_the_dialing_flag(self):
        pair, a, _, out = build(numbers=('5550100', '5550199'))
        pair.feed(a, b'AT D5550100\r\n', 0)
        self.assertIn(b'NO ANSWER\r\n', bytes(out['a']))
        self.assertFalse(a.dialing)
        self.assertIsNone(pair.pending_call)

    def test_busy_dial_clears_the_dialing_flag(self):
        pair, a, b, out = connected()
        at = 1 + GUARD
        pair.feed(a, b'+++', at)
        a.tick(at + GUARD)
        pair.feed(a, b'AT D5550100\r\n', 5000)
        self.assertIn(b'BUSY\r\n', bytes(out['a']))
        self.assertFalse(a.dialing)
        self.assertTrue(a.connected)

    def test_reset_clears_recorded_registers_and_selectors(self):
        pair, a, _, out = build()
        pair.feed(a, b'AT S10=20 X1\r\n', 0)
        self.assertEqual(a.registers, {'S10': 20})
        self.assertEqual(a.selectors, {'X': 1})
        pair.feed(a, b'ATZ\r\n', 10)
        self.assertEqual(a.registers, {'S0': 0})
        self.assertEqual(a.selectors, {})


class DeliveryAccountingTests(unittest.TestCase):
    def test_full_write_is_accepted_but_not_independently_verified(self):
        pair, a, b, _ = connected()
        b.sink = lambda data: SendReceipt(len(data), len(data), ACCEPTED)
        pair._handle(a, ('data', b'ABCD'), 20)
        self.assertEqual(pair.totals['a_to_b'], 4)
        self.assertEqual(pair.accounting.accepted, 4)
        self.assertEqual(pair.accounting.verified, 0)

    def test_partial_write_counts_only_the_queued_bytes(self):
        pair, a, b, _ = connected()
        b.sink = lambda data: SendReceipt(len(data), 2, PARTIAL)
        with self.assertRaises(DeliveryError) as caught:
            pair._handle(a, ('data', b'ABCD'), 20)
        self.assertEqual(caught.exception.receipt.status, PARTIAL)
        self.assertEqual(pair.accounting.offered, 4)
        self.assertEqual(pair.accounting.accepted, 2)
        self.assertEqual(pair.accounting.partial, 4)
        self.assertEqual(pair.totals['a_to_b'], 0)

    def test_rejected_write_is_not_delivery(self):
        pair, a, b, _ = connected()
        b.sink = lambda data: SendReceipt(len(data), 0, REJECTED)
        with self.assertRaises(DeliveryError):
            pair._handle(a, ('data', b'ABCD'), 20)
        self.assertEqual(pair.accounting.rejected, 4)
        self.assertEqual(pair.accounting.accepted, 0)
        self.assertEqual(pair.totals['a_to_b'], 0)

    def test_unknown_acceptance_is_not_delivery(self):
        pair, a, b, _ = connected()
        b.sink = lambda data: SendReceipt(len(data), None, UNKNOWN)
        with self.assertRaises(DeliveryError):
            pair._handle(a, ('data', b'ABCD'), 20)
        self.assertEqual(pair.accounting.unknown, 4)
        self.assertEqual(pair.accounting.accepted, 0)
        self.assertEqual(pair.totals['a_to_b'], 0)

    def test_discarded_peer_bytes_are_offered_but_not_accepted(self):
        pair, a, b, _ = connected()
        b.connected = False
        b.state = 'command'
        with self.assertRaises(DeliveryError):
            pair._handle(a, ('data', b'ABCD'), 20)
        self.assertEqual(pair.accounting.offered, 4)
        self.assertEqual(pair.accounting.refused_by_guest, 4)
        self.assertEqual(pair.accounting.accepted, 0)
        self.assertEqual(pair.totals['a_to_b'], 0)

    def test_aborted_close_withholds_payload_instead_of_delivering_it(self):
        pair, a, b, _ = connected()
        delivered = []
        b.sink = lambda data: (delivered.append(bytes(data)), len(data))[1]
        pair.feed(a, b'+', 20)
        self.assertEqual(a.pending_payload(), b'+')
        termination = pair.close(25, aborted=True)
        self.assertEqual(delivered, [])
        self.assertEqual(pair.totals['a_to_b'], 0)
        self.assertEqual(termination['status'], 'incomplete')
        self.assertEqual(termination['undelivered'], [
            {'station': 'a', 'kind': 'payload', 'bytes': 1,
             'data': '2b', 'reason': 'session_aborted'}])
        self.assertEqual(termination['undelivered_bytes'], 1)
        # The identity stays inspectable; withholding is not a silent discard.
        self.assertEqual(a.pending_payload(), b'+')

    def test_aborted_close_records_an_unterminated_command(self):
        pair, a, b, _ = build()
        pair.feed(a, b'AT', 0)
        termination = pair.close(10, aborted=True)
        kinds = [item['kind'] for item in termination['undelivered']]
        self.assertIn('unterminated_command', kinds)
        command = [item for item in termination['undelivered']
                   if item['kind'] == 'unterminated_command'][0]
        self.assertEqual(command['data'], b'AT'.hex())

    def test_healthy_close_flushes_held_payload(self):
        pair, a, b, out = connected()
        pair.feed(a, b'Z+', 20)
        termination = pair.close(25)
        self.assertEqual(termination['status'], 'complete')
        self.assertEqual(termination['undelivered_bytes'], 0)
        self.assertEqual(pair.totals['a_to_b'], 2)
        self.assertTrue(bytes(out['b']).endswith(b'Z+'))

    def test_termination_separates_accepted_pending_consumed_and_verified(self):
        pair, a, b, _ = connected()
        b.sink = lambda data: SendReceipt(len(data), len(data), ACCEPTED, 4)
        pair._handle(a, ('data', b'ABCD'), 20)
        termination = pair.close(30)
        self.assertEqual(termination['accepted'], 4)
        self.assertEqual(termination['pending'], {'a': None, 'b': 4})
        self.assertEqual(termination['port_consumed'], 0)
        self.assertEqual(termination['verified'], 0)


if __name__ == '__main__':
    unittest.main()
