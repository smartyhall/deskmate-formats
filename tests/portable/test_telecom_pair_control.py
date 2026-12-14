"""Portable tests for the relay's JSON control channel.

The relay owns both automation sockets during a session, so an interactive step
is handed to it as a control instruction.  These tests cover the validation and
reporting rules that must hold without any guest: a malformed instruction is
refused before anything is sent, a failed pointer click is never reported as a
success, and an interrupted modifier chord is reported as uncertain rather than
assumed clean.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
# The package comes from the installation (or PYTHONPATH=src); only the tool
# directory is added, so the origin cannot depend on import order.
sys.path.insert(0, str(ROOT / 'tools' / 'telecom_lab'))

import pair_modems  # noqa: E402


class FakeClient:
    """Records automation calls and can fail on demand."""

    def __init__(self, fail_on=(), release_error=False, fail_codes=()):
        self.calls = []
        self.fail_on = set(fail_on)
        self.fail_codes = set(fail_codes)
        self.release_error = release_error
        self.held = False

    def key(self, direction, code):
        self.calls.append(('key', direction, code))
        if direction in self.fail_on or code in self.fail_codes:
            raise RuntimeError(f'{direction} refused')

    def tap(self, code):
        self.calls.append(('tap', code))
        if 'tap' in self.fail_on:
            raise RuntimeError('tap refused')

    def type_ascii(self, text):
        self.calls.append(('type', text))

    def framebuffer(self):
        return b'\x89PNG\r\n\x1a\n' + b'\x00' * 8, {'w': 1, 'h': 1}

    def hold(self):
        self.held = True
        self.calls.append(('hold',))

    def release(self):
        self.held = False
        self.calls.append(('release',))


class FakeReceipt:
    def __init__(self, ok, detail=None):
        self.ok = ok
        self.detail = detail


class ControlHarness(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.control = Path(self.directory.name) / 'control.json'
        self.journal = []
        self.client = FakeClient()
        self.stations = {'a': {'client': self.client, 'label': 'a'}, 'b': None}

    def send(self, command):
        self.control.write_text(json.dumps(command), encoding='utf-8')
        pair_modems.run_control(self.stations, self.control, self.journal.append)
        result = Path(str(self.control) + '.result')
        self.assertTrue(result.exists(), 'a result must always be written')
        return json.loads(result.read_text(encoding='utf-8'))

    def events(self):
        return [event['event'] for event in self.journal]


class ValidationTest(ControlHarness):
    def test_non_object_json_is_rejected_before_any_call(self):
        self.control.write_text('[1, 2, 3]', encoding='utf-8')
        pair_modems.run_control(self.stations, self.control, self.journal.append)
        result = json.loads((Path(str(self.control) + '.result')).read_text(encoding='utf-8'))
        self.assertFalse(result['ok'])
        self.assertEqual(result['phase'], 'validation')
        self.assertIn('JSON object', result['error'])
        self.assertEqual(self.client.calls, [])
        self.assertIn('control_rejected', self.events())

    def test_malformed_json_produces_a_controlled_receipt(self):
        self.control.write_text('{not json', encoding='utf-8')
        pair_modems.run_control(self.stations, self.control, self.journal.append)
        result = json.loads((Path(str(self.control) + '.result')).read_text(encoding='utf-8'))
        self.assertFalse(result['ok'])
        self.assertIn('unreadable control command', result['error'])

    def test_unknown_action_is_rejected(self):
        result = self.send({'station': 'a', 'action': 'reboot'})
        self.assertFalse(result['ok'])
        self.assertIn('unknown action', result['error'])
        self.assertEqual(self.client.calls, [])

    def test_unknown_station_is_rejected(self):
        result = self.send({'station': 'c', 'action': 'key', 'code': 28})
        self.assertFalse(result['ok'])
        self.assertIn('unknown station', result['error'])

    def test_station_without_a_connection_is_rejected(self):
        result = self.send({'station': 'b', 'action': 'key', 'code': 28})
        self.assertFalse(result['ok'])
        self.assertIn('unknown station', result['error'])

    def test_unknown_modifier_is_rejected_not_treated_as_ctrl(self):
        result = self.send({'station': 'a', 'action': 'key', 'code': 18,
                            'mods': ['shift']})
        self.assertFalse(result['ok'])
        self.assertIn('unknown modifier', result['error'])
        self.assertEqual(self.client.calls, [], 'nothing may be pressed')

    def test_out_of_range_key_code_is_rejected(self):
        for code in (0, 0x80, 'x', None, 28.5, True):
            result = self.send({'station': 'a', 'action': 'key', 'code': code})
            self.assertFalse(result['ok'], code)
            self.assertIn('code must be an integer', result['error'])

    def test_oversized_code_list_is_rejected(self):
        result = self.send({'station': 'a', 'action': 'keys',
                            'codes': [28] * (pair_modems.CONTROL_MAX_CODES + 1)})
        self.assertFalse(result['ok'])
        self.assertIn('codes must be a list', result['error'])

    def test_non_ascii_text_is_rejected(self):
        result = self.send({'station': 'a', 'action': 'text', 'text': 'caf\u00e9'})
        self.assertFalse(result['ok'])
        self.assertIn('ASCII', result['error'])

    def test_unsafe_capture_label_is_rejected(self):
        result = self.send({'station': 'a', 'action': 'capture',
                            'label': '../escape', 'directory': self.directory.name})
        self.assertFalse(result['ok'])
        self.assertIn('label must match', result['error'])

    def test_click_coordinates_are_bounded(self):
        result = self.send({'station': 'a', 'action': 'click', 'x': -1, 'y': 10})
        self.assertFalse(result['ok'])
        self.assertIn('x must be an integer', result['error'])


class ExecutionTest(ControlHarness):
    def test_key_chord_presses_and_releases_the_modifier(self):
        result = self.send({'station': 'a', 'action': 'key', 'code': 18,
                            'mods': ['ctrl']})
        self.assertTrue(result['ok'])
        self.assertEqual(result['modifier_state'], 'released')
        self.assertEqual(self.client.calls,
                         [('key', 'down', 0x1D), ('tap', 18), ('key', 'up', 0x1D)])

    def test_interrupted_chord_failure_releases_the_modifier(self):
        self.client.fail_on = {'tap'}
        result = self.send({'station': 'a', 'action': 'key', 'code': 18,
                            'mods': ['ctrl']})
        self.assertFalse(result['ok'])
        self.assertIn('tap refused', result['error'])
        self.assertEqual(result['modifier_state'], 'released')
        self.assertIn(('key', 'up', 0x1D), self.client.calls,
                      'a held modifier must be released after a failure')

    def test_unverifiable_release_is_reported_as_uncertain(self):
        self.client.fail_on = {'up'}
        result = self.send({'station': 'a', 'action': 'key', 'code': 18,
                            'mods': ['ctrl']})
        self.assertEqual(result['modifier_state'], 'uncertain')
        self.assertFalse(result['ok'])

    def test_failed_modifier_down_is_released_and_reported_uncertain(self):
        self.client.fail_on = {'down'}
        result = self.send({'station': 'a', 'action': 'key', 'code': 18,
                            'mods': ['ctrl']})
        self.assertFalse(result['ok'])
        self.assertEqual(result['modifier_state'], 'uncertain')
        self.assertIn(('key', 'up', 0x1D), self.client.calls,
                      'a key-down that failed may still have been delivered')
        self.assertNotIn(('tap', 18), self.client.calls,
                         'the chord must not run after a failed press')
        self.assertIn('press could not be verified', result['modifier_error'])

    def test_an_unverified_press_is_not_called_clean_by_a_release(self):
        self.client.fail_on = {'down'}
        result = self.send({'station': 'a', 'action': 'key', 'code': 18,
                            'mods': ['ctrl']})
        self.assertTrue(result['accepted'], 'the instruction was still attempted')
        self.assertFalse(result['ok'])
        self.assertEqual([call[2] for call in self.client.calls
                          if call[:2] == ('key', 'up')], [0x1D],
                         'the attempted modifier is released once')

    def test_partial_chord_releases_every_attempted_modifier(self):
        self.client.fail_codes = {0x38}
        result = self.send({'station': 'a', 'action': 'key', 'code': 18,
                            'mods': ['ctrl', 'alt']})
        self.assertFalse(result['ok'])
        self.assertEqual(result['modifier_state'], 'uncertain')
        ups = [call[2] for call in self.client.calls if call[:2] == ('key', 'up')]
        self.assertEqual(sorted(ups), [0x1D, 0x38])

    def test_outcome_journals_the_modifier_state(self):
        self.client.fail_on = {'down'}
        self.send({'station': 'a', 'action': 'key', 'code': 18, 'mods': ['ctrl']})
        outcome = [event for event in self.journal
                   if event['event'] == 'control_outcome'][0]
        self.assertEqual(outcome['modifier_state'], 'uncertain')
        self.assertIn('modifier press could not be verified',
                      outcome['modifier_error'])

    def test_failed_pointer_click_is_not_reported_as_success(self):
        fake_pointer = mock.Mock()
        fake_pointer.return_value.click_at.return_value = FakeReceipt(
            False, 'target not reached')
        fake_oracle = mock.Mock()
        fake_oracle.discover.return_value = object()
        with mock.patch('deskmate_formats.automation.pointer.Pointer', fake_pointer), \
                mock.patch('deskmate_formats.automation.pointer.MemoryMouseOracle', fake_oracle):
            result = self.send({'station': 'a', 'action': 'click', 'x': 300, 'y': 200})
        self.assertFalse(result['ok'], 'a failed click must never be reported as ok')
        self.assertFalse(result['pointer_ok'])
        self.assertEqual(result['detail'], 'target not reached')
        self.assertIn('release', [call[0] for call in self.client.calls])

    def test_successful_click_is_ok_but_not_a_verified_guest_action(self):
        fake_pointer = mock.Mock()
        fake_pointer.return_value.click_at.return_value = FakeReceipt(True)
        fake_oracle = mock.Mock()
        fake_oracle.discover.return_value = object()
        with mock.patch('deskmate_formats.automation.pointer.Pointer', fake_pointer), \
                mock.patch('deskmate_formats.automation.pointer.MemoryMouseOracle', fake_oracle):
            result = self.send({'station': 'a', 'action': 'click', 'x': 300, 'y': 200})
        self.assertTrue(result['ok'])
        self.assertTrue(result['accepted'])
        self.assertFalse(result['guest_action_verified'],
                         'an accepted automation call is not a completed guest action')

    def test_intent_is_journaled_before_the_outcome(self):
        self.send({'station': 'a', 'action': 'key', 'code': 28})
        self.assertEqual(self.events(), ['control_intent', 'control_outcome'])
        intent = self.journal[0]['command']
        self.assertEqual(intent, {'station': 'a', 'action': 'key',
                                  'mods': [], 'code': 28})

    def test_capture_writes_the_framebuffer(self):
        result = self.send({'station': 'a', 'action': 'capture', 'label': 'shot',
                            'directory': self.directory.name})
        self.assertTrue(result['ok'])
        self.assertTrue(Path(result['capture']).exists())

    def test_command_file_is_consumed(self):
        self.send({'station': 'a', 'action': 'key', 'code': 28})
        self.assertFalse(self.control.exists())


if __name__ == '__main__':
    unittest.main()
