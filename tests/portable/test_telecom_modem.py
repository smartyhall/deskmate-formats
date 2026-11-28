"""The virtual modem pair must behave as the campaign report describes.

Every case here is a synthetic byte exchange: no emulator, no guest, no files.
"""
import unittest

from deskmate_formats.telecom.modem import ModemConfig, ModemPair, VirtualModem


def build(auto_answer=1, numbers=('5550100', '5550100')):
    out = {'a': bytearray(), 'b': bytearray()}
    config_a = ModemConfig(baud=300, echo=False)
    config_b = ModemConfig(baud=300, echo=False, auto_answer=auto_answer)
    a = VirtualModem(number=numbers[0], config=config_a, name='a')
    b = VirtualModem(number=numbers[1], config=config_b, name='b')
    a.sink = out['a'].extend
    b.sink = out['b'].extend
    return ModemPair(a, b), a, b, out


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
        pair.feed(a, b'+++', 20)
        a.tick(20 + a.config.guard_ms)
        pair.feed(a, b'AT D5550100\r\n', 5000)
        self.assertIn(b'BUSY\r\n', bytes(out['a']))


class DataModeTests(unittest.TestCase):
    def connected_pair(self):
        pair, a, b, out = build()
        pair.feed(a, b'AT D5550100\r\n', 0)
        b.tick(1)
        return pair, a, b, out

    def test_bytes_cross_in_both_directions_unchanged(self):
        pair, a, b, out = self.connected_pair()
        payload = bytes(range(0x20, 0x7F))
        pair.feed(a, payload, 20)
        pair.feed(b, b'REPLY\r', 30)
        # B already received its ring and result code; the payload follows it
        # unchanged, and A receives the reply with no result code before it.
        self.assertTrue(bytes(out['b']).endswith(payload))
        self.assertTrue(bytes(out['a']).endswith(b'REPLY\r'))
        self.assertEqual(pair.totals, {'a_to_b': len(payload), 'b_to_a': 6})

    def test_guard_time_escape_returns_to_command_mode(self):
        pair, a, b, out = self.connected_pair()
        pair.feed(a, b'+++', 40)
        self.assertTrue(a._escape_pending)
        a.tick(40 + a.config.guard_ms)
        self.assertEqual(a.state, 'command')
        self.assertIn(b'OK\r\n', bytes(out['a']))
        self.assertEqual(pair.totals['a_to_b'], 0)

    def test_hangup_clears_carrier_on_both_ends(self):
        pair, a, b, out = self.connected_pair()
        pair.feed(a, b'+++', 40)
        a.tick(40 + a.config.guard_ms)
        pair.feed(a, b'ATH\r\n', 2000)
        self.assertFalse(a.connected)
        self.assertFalse(b.connected)
        self.assertEqual(a.line_state(), {'dcd': 0})
        self.assertIn(b'NO CARRIER\r\n', bytes(out['b']))
