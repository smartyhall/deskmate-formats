"""Portable tests for the confirmation-free DOS file-copy procedure."""
import importlib.util
from pathlib import Path
import re
import unittest

SPEC = importlib.util.spec_from_file_location(
    'dos_copy', Path(__file__).resolve().parents[2] / 'tools' / 'experimental' / 'dos_copy.py')
dos_copy = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(dos_copy)


class ReplaceCommandsTest(unittest.TestCase):
    def test_removes_destination_before_conditional_copy(self):
        commands = dos_copy.replace_commands(
            r'A:\QRECORD.FIL', r'C:\DESKMATE\QRECORD.FIL')
        self.assertEqual(commands, [
            r'IF EXIST C:\DESKMATE\QRECORD.FIL DEL C:\DESKMATE\QRECORD.FIL',
            r'IF EXIST C:\DESKMATE\QRECORD.FIL ECHO DESKMATE-COPY-DELETE-FAILED',
            r'IF NOT EXIST C:\DESKMATE\QRECORD.FIL COPY A:\QRECORD.FIL C:\DESKMATE\QRECORD.FIL',
            r'IF NOT EXIST C:\DESKMATE\QRECORD.FIL ECHO DESKMATE-COPY-MISSING',
            r'IF EXIST C:\DESKMATE\QRECORD.FIL ECHO DESKMATE-COPY-OK',
        ])
        joined = '\n'.join(commands)
        self.assertLess(joined.index('DEL '), joined.index('COPY '))
        self.assertNotIn('\nY', joined)
        self.assertNotIn('\ny', joined)
        self.assertNotIn('/Y', joined)

    def test_does_not_use_version_specific_copy_switches(self):
        joined = '\n'.join(dos_copy.replace_commands('A:\\A.FIL', 'C:\\B.FIL'))
        self.assertNotIn('COPY /', joined)
        self.assertNotIn('XCOPY', joined)
        self.assertNotIn('MOVE', joined)

    def test_tag_changes_markers_without_changing_commands(self):
        commands = dos_copy.replace_commands('A:\\A.FIL', 'C:\\B.FIL', tag='diag-1')
        self.assertIn('ECHO DESKMATE-COPY-DIAG-1-OK', commands[-1])
        self.assertIn('ECHO DESKMATE-COPY-DIAG-1-MISSING', commands[-2])

    def test_refuses_same_file_or_unsafe_path(self):
        for source, destination in [
                (r'C:\DESKMATE\QRECORD.FIL', r'c:\deskmate\qrecord.fil'),
                (r'A:\*.FIL', r'C:\DESKMATE\QRECORD.FIL'),
                ('A:\\A.FIL\nDIR', r'C:\DESKMATE\QRECORD.FIL'),
                (r'A:\A.FIL', r'C:\DESKMATE\A.FIL&DIR')]:
            with self.subTest(source=source, destination=destination):
                with self.assertRaises(ValueError):
                    dos_copy.replace_commands(source, destination)

    def test_refuses_invalid_tag(self):
        for tag in ('', 'has space', 'too-long-tag-12345', 'bad.tag'):
            with self.subTest(tag=tag):
                with self.assertRaises(ValueError):
                    dos_copy.replace_commands('A:\\A.FIL', 'C:\\B.FIL', tag=tag)


class ActionsTest(unittest.TestCase):
    def test_actions_contain_no_blind_confirmation(self):
        actions = dos_copy.replace_actions(
            r'A:\QRECORD.FIL', r'C:\DESKMATE\QRECORD.FIL', shot='copied')
        typed = [text for kind, text in (action[:2] for action in actions) if kind == 'type']
        self.assertEqual(len(typed), 5)
        self.assertTrue(all(text.endswith('\n') for text in typed))
        self.assertNotIn('Y\n', typed)
        self.assertNotIn('N\n', typed)
        self.assertEqual(actions[-1], ('shot', 'copied'))
        self.assertTrue(any(action == ('step', 600) for action in actions))
        self.assertTrue(any(action == ('step', 5000) for action in actions))
        self.assertEqual(actions[-2], ('step', 1200))


class MarkerCheckTest(unittest.TestCase):
    def test_exact_success_marker_is_required(self):
        commands = dos_copy.replace_commands(r'A:\A.FIL', r'C:\B.FIL')
        screen = [r'C:\>' + command for command in commands] + [
            'DESKMATE-COPY-OK', r'C:\>_']
        check = dos_copy.copy_check(screen)
        self.assertTrue(check['ok'])
        self.assertEqual(check['markers'], ['DESKMATE-COPY-OK'])

    def test_echoed_command_alone_is_not_success(self):
        commands = dos_copy.replace_commands(r'A:\A.FIL', r'C:\B.FIL')
        echoed_only = [r'C:\>' + commands[-1], r'C:\>_']
        self.assertFalse(dos_copy.copy_succeeded(echoed_only))

    def test_failure_or_delete_failure_marker_rejects_copy(self):
        for extra in ('DESKMATE-COPY-MISSING', 'DESKMATE-COPY-DELETE-FAILED'):
            screen = ['DESKMATE-COPY-OK', extra]
            check = dos_copy.copy_check(screen)
            self.assertFalse(check['ok'])
            self.assertTrue(any(extra in problem for problem in check['problems']))

    def test_missing_destination_is_not_success(self):
        check = dos_copy.copy_check(['DESKMATE-COPY-MISSING'])
        self.assertFalse(check['ok'])
        self.assertIn('missing success marker DESKMATE-COPY-OK',
                      check['problems'][0])

    def test_dos_bad_command_line_rejects_copy(self):
        check = dos_copy.copy_check(['DESKMATE-COPY-OK', 'Bad command or file name'])
        self.assertFalse(check['ok'])
        self.assertIn('bad command', check['problems'][0])

    def test_tagged_copy_ignores_an_older_untagged_success(self):
        self.assertTrue(dos_copy.copy_succeeded(['DESKMATE-COPY-OK']))
        self.assertFalse(dos_copy.copy_succeeded(
            ['DESKMATE-COPY-OK'], tag='SECOND'))
        self.assertTrue(dos_copy.copy_succeeded(
            ['DESKMATE-COPY-OK', 'DESKMATE-COPY-SECOND-OK'], tag='SECOND'))


class HarnessUseTest(unittest.TestCase):
    def test_no_experiment_sends_blind_confirmation_or_direct_copy(self):
        root = Path(__file__).resolve().parents[2]
        offenders = []
        for base in (root / 'experiments', root / 'tools' / 'experimental'):
            for path in sorted(base.rglob('*.py')):
                text = path.read_text(encoding='utf-8')
                if re.search(r"['\"][YN]\\[rn]['\"]", text):
                    offenders.append(f'{path.relative_to(root)}: blind Y/N key')
                if re.search(r"['\"](?:COPY|XCOPY)\s", text):
                    offenders.append(f'{path.relative_to(root)}: direct COPY/XCOPY')
        self.assertEqual(offenders, [])


if __name__ == '__main__':
    unittest.main()
