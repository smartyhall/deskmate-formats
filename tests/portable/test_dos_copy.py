"""Portable tests for the guarded DOS file-replacement procedure."""
import ast
import importlib.util
from pathlib import Path
import re
import sys
import tempfile
import unittest

from deskmate_formats import filer  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    'dos_copy', ROOT / 'tools' / 'experimental' / 'dos_copy.py')
dos_copy = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(dos_copy)

SOURCE = r'A:\QRECORD.FIL'
DESTINATION = r'C:\DESKMATE\QRECORD.FIL'


class ReplaceCommandsTest(unittest.TestCase):
    def test_guarded_sequence_has_begin_end_source_delete_copy_and_compare_guards(self):
        names = dos_copy.markers('BOOT')
        status = dos_copy.STATUS_FILE
        commands = dos_copy.replace_commands(SOURCE, DESTINATION, tag='BOOT')
        self.assertEqual(commands, [
            f'ECHO {names["begin"]} > {status}',
            f'IF NOT EXIST {SOURCE} ECHO {names["source_missing"]} >> {status}',
            f'IF EXIST {SOURCE} IF EXIST {DESTINATION} DEL {DESTINATION}',
            f'IF EXIST {DESTINATION} ECHO {names["delete_failed"]} >> {status}',
            f'IF EXIST {SOURCE} IF NOT EXIST {DESTINATION} COPY {SOURCE} {DESTINATION}',
            f'IF EXIST {SOURCE} IF NOT EXIST {DESTINATION} ECHO {names["copy_failed"]} >> {status}',
            f'IF NOT EXIST {dos_copy.FC} ECHO {names["compare_unavailable"]} >> {status}',
            f'{dos_copy.FC} /B {SOURCE} {DESTINATION} > NUL',
            f'IF ERRORLEVEL 1 ECHO {names["compare_failed"]} >> {status}',
            f'IF NOT ERRORLEVEL 1 ECHO {names["ok"]} >> {status}',
            f'ECHO {names["end"]} >> {status}',
            'CLS',
            f'TYPE {status}',
        ])
        joined = '\n'.join(commands)
        self.assertLess(joined.index('ECHO ' + names['begin']),
                        joined.index(names['source_missing']))
        self.assertLess(joined.index(names['source_missing']),
                        joined.index(f'DEL {DESTINATION}'))
        self.assertLess(joined.index(f'COPY {SOURCE}'),
                        joined.index(dos_copy.FC + ' /B'))
        self.assertLess(joined.index('COMPARE-FAILED'),
                        joined.index(names['ok']))
        self.assertLess(joined.index('IF NOT ERRORLEVEL 1 ECHO ' + names['ok']),
                        joined.index('ECHO ' + names['end']))
        self.assertLess(commands.index('CLS'), commands.index(f'TYPE {status}'))
        self.assertEqual(commands[-1], f'TYPE {status}')
        self.assertNotIn('\nY', joined)
        self.assertNotIn('\ny', joined)
        self.assertNotIn('/Y', joined)
        self.assertTrue(all(len(command) <= dos_copy.MAX_COMMAND_LENGTH
                            for command in commands))

    def test_source_check_precedes_every_destructive_step(self):
        commands = '\n'.join(dos_copy.replace_commands(
            SOURCE, DESTINATION, tag='BOOT'))
        source_check = commands.index('IF NOT EXIST ' + SOURCE)
        self.assertLess(source_check, commands.index('DEL '))
        self.assertLess(source_check, commands.index('COPY '))

    def test_does_not_use_version_specific_copy_switches(self):
        joined = '\n'.join(dos_copy.replace_commands(
            r'A:\A.FIL', r'C:\B.FIL', tag='BOOT'))
        self.assertNotIn('COPY /', joined)
        self.assertNotIn('XCOPY', joined)
        self.assertNotIn('MOVE', joined)

    def test_tag_changes_markers_without_changing_commands(self):
        names = dos_copy.markers('diag-1')
        commands = dos_copy.replace_commands(r'A:\A.FIL', r'C:\B.FIL', tag='diag-1')
        self.assertEqual(dos_copy.markers('diag-1'), names)
        self.assertIn('ECHO ' + names['ok'], commands[9])
        self.assertIn('ECHO ' + names['source_missing'], commands[1])
        self.assertIn('ECHO ' + names['end'], commands[10])
        self.assertEqual(len(commands), 13)

    def test_requires_a_valid_tag(self):
        with self.assertRaises(TypeError):
            dos_copy.replace_commands(SOURCE, DESTINATION)
        for tag in ('', 'has space', 'too-long-tag-12345', 'bad.tag', 'bad/tag'):
            with self.subTest(tag=tag):
                with self.assertRaises(ValueError):
                    dos_copy.replace_commands(SOURCE, DESTINATION, tag=tag)

    def test_tag_is_case_insensitive_but_markers_are_upper_case(self):
        self.assertEqual(dos_copy.markers('boot'), dos_copy.markers('BOOT'))
        self.assertEqual(dos_copy.markers('BOOT')['ok'], 'DESKMATE-COPY-BOOT-OK')

    def test_refuses_same_file_or_unsafe_path(self):
        for source, destination in [
                (r'C:\DESKMATE\QRECORD.FIL', r'c:\deskmate\qrecord.fil'),
                (r'A:\*.FIL', DESTINATION),
                ('A:\\A.FIL\nDIR', DESTINATION),
                (r'A:\A.FIL', r'C:\DESKMATE\A.FIL&DIR')]:
            with self.subTest(source=source, destination=destination):
                with self.assertRaises(ValueError):
                    dos_copy.replace_commands(source, destination, tag='BOOT')

    def test_refuses_overlong_dos_command_line(self):
        long_name = r'A:\\' + 'X' * 120 + '.FIL'
        with self.assertRaises(ValueError):
            dos_copy.replace_commands(long_name, DESTINATION, tag='BOOT')


class ActionsTest(unittest.TestCase):
    def typed(self, actions):
        return [text for kind, text in (action[:2] for action in actions)
                if kind == 'type']

    def test_actions_contain_no_blind_confirmation(self):
        actions = dos_copy.replace_actions(
            SOURCE, DESTINATION, tag='BOOT', shot='copied')
        typed = self.typed(actions)
        self.assertEqual(len(typed), 13)
        self.assertTrue(all(text.endswith('\n') for text in typed))
        self.assertNotIn('Y\n', typed)
        self.assertNotIn('N\n', typed)
        self.assertEqual(actions[-1], ('copycheck', 'BOOT', 'copy-verified'))
        self.assertEqual(actions[-2], ('shot', 'copied'))
        self.assertEqual(actions[-3], ('step', 1200))
        self.assertEqual(actions.count(('step', 5000)), 5)
        self.assertEqual(actions.count(('step', 600)), 8)
        self.assertEqual(sum(action[0] == 'copycheck' for action in actions), 1)

    def test_copy_check_is_last_and_follows_the_settle_without_a_shot(self):
        actions = dos_copy.replace_actions(SOURCE, DESTINATION, tag='BOOT')
        self.assertEqual(actions[-1], ('copycheck', 'BOOT', 'copy-verified'))
        self.assertEqual(actions[-2], ('step', 1200))
        self.assertFalse(any(action[0] == 'shot' for action in actions))
        labeled = dos_copy.replace_actions(
            SOURCE, DESTINATION, tag='BOOT', check_label='backup')
        self.assertEqual(labeled[-1], ('copycheck', 'BOOT', 'backup'))
        with self.assertRaises(ValueError):
            dos_copy.replace_actions(SOURCE, DESTINATION, tag='BOOT',
                                     check_label='  ')

    def test_actions_require_tag_and_valid_delays(self):
        with self.assertRaises(TypeError):
            dos_copy.replace_actions(SOURCE, DESTINATION)
        for field in ('command_step_ms', 'copy_step_ms', 'settle_ms'):
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    dos_copy.replace_actions(SOURCE, DESTINATION, tag='BOOT', **{field: -1})


class MarkerCheckTest(unittest.TestCase):
    def block(self, tag, *body):
        names = dos_copy.markers(tag)
        return [names['begin'], *body, names['end']]

    def test_exact_tagged_block_is_required_for_success(self):
        names = dos_copy.markers('BOOT')
        screen = [r'C:\>CLS', r'C:\>ECHO ' + names['begin'], names['begin'],
                  names['ok'], r'C:\>ECHO ' + names['end'], names['end'], r'C:\>_']
        check = dos_copy.copy_check(screen, tag='BOOT')
        self.assertTrue(check['ok'], check['problems'])
        self.assertEqual(check['markers'], [names['ok']])

    def test_echoed_commands_alone_are_not_success(self):
        commands = dos_copy.replace_commands(SOURCE, DESTINATION, tag='BOOT')
        echoed_only = [r'C:\>' + command for command in commands] + [r'C:\>_']
        check = dos_copy.copy_check(echoed_only, tag='BOOT')
        self.assertFalse(check['ok'])
        self.assertTrue(any('begin' in problem for problem in check['problems']))
        self.assertTrue(any('success' in problem for problem in check['problems']))

    def test_missing_begin_or_end_rejects_success_marker(self):
        names = dos_copy.markers('BOOT')
        for screen in ([names['ok']],
                       [names['begin'], names['ok']],
                       [names['ok'], names['end']]):
            with self.subTest(screen=screen):
                self.assertFalse(dos_copy.copy_succeeded(screen, tag='BOOT'))

    def test_each_failure_marker_rejects_even_with_success_line(self):
        names = dos_copy.markers('BOOT')
        for key in ('source_missing', 'delete_failed', 'copy_failed',
                    'compare_failed', 'compare_unavailable'):
            with self.subTest(key=key):
                screen = self.block('BOOT', names['ok'], names[key])
                check = dos_copy.copy_check(screen, tag='BOOT')
                self.assertFalse(check['ok'])
                self.assertTrue(any(names[key] in problem
                                    for problem in check['problems']))

    def test_source_missing_without_ok_is_not_success(self):
        names = dos_copy.markers('BOOT')
        check = dos_copy.copy_check(
            self.block('BOOT', names['source_missing']), tag='BOOT')
        self.assertFalse(check['ok'])
        self.assertTrue(any('missing success marker ' + names['ok'] in problem
                            or names['source_missing'] in problem
                            for problem in check['problems']))

    def test_stale_success_outside_current_block_is_ignored(self):
        names = dos_copy.markers('BOOT')
        old_ok = names['ok']
        stale_without_current = [old_ok,
                                 *self.block('BOOT', names['source_missing'])]
        self.assertFalse(dos_copy.copy_succeeded(stale_without_current, tag='BOOT'))
        stale_before_success = [old_ok,
                                *self.block('BOOT', names['ok'])]
        self.assertTrue(dos_copy.copy_succeeded(stale_before_success, tag='BOOT'))
        other_tag = [*self.block('PREVIOUS', names['ok'])]
        self.assertFalse(dos_copy.copy_succeeded(other_tag, tag='BOOT'))

    def test_reused_tag_with_two_blocks_is_rejected(self):
        names = dos_copy.markers('BOOT')
        screen = [*self.block('BOOT', names['ok']),
                  *self.block('BOOT', names['source_missing'])]
        check = dos_copy.copy_check(screen, tag='BOOT')
        self.assertFalse(check['ok'])
        self.assertTrue(any('duplicate attempt begin marker' in problem
                            for problem in check['problems']))
        self.assertTrue(any('duplicate attempt end marker' in problem
                            for problem in check['problems']))

    def test_reversed_or_duplicate_markers_are_rejected(self):
        names = dos_copy.markers('BOOT')
        reversed_screen = [names['end'], names['ok'], names['begin']]
        check = dos_copy.copy_check(reversed_screen, tag='BOOT')
        self.assertFalse(check['ok'])
        self.assertTrue(any('precedes' in problem for problem in check['problems']))
        duplicate_ok = self.block('BOOT', names['ok'], names['ok'])
        check = dos_copy.copy_check(duplicate_ok, tag='BOOT')
        self.assertFalse(check['ok'])
        self.assertTrue(any('duplicate success marker' in problem
                            for problem in check['problems']))

    def test_dos_error_text_in_block_rejects_copy(self):
        names = dos_copy.markers('BOOT')
        for line in ('Bad command or file name', 'File not found',
                     '0 File(s) copied', 'Access denied'):
            with self.subTest(line=line):
                screen = self.block('BOOT', names['ok'], line)
                check = dos_copy.copy_check(screen, tag='BOOT')
                self.assertFalse(check['ok'])
                self.assertTrue(any('DOS reported' in problem
                                    for problem in check['problems']))

    def test_tag_is_required_for_marker_check(self):
        with self.assertRaises(TypeError):
            dos_copy.copy_check([])


class ReplayGuardTest(unittest.TestCase):
    """Failed tagged copies must stop every migrated replay loop at once."""

    LOOPS = (
        ('fr01', 'experiments/fr01-filer-lifecycle/run_trial.py'),
        ('fr01b-run', 'experiments/fr01b-filer-writer-expansion/run_trial.py'),
        ('fr01b-pre', 'experiments/fr01b-filer-writer-expansion/preflight.py'),
        ('fr01c-run', 'experiments/fr01c-filer-index-boundaries/run_trial.py'),
        ('fr01c-pre', 'experiments/fr01c-filer-index-boundaries/preflight.py'),
        ('fr01d-run', 'experiments/fr01d-filer-index-allocation/run_trial.py'),
        ('fr01d-find', 'experiments/fr01d-filer-index-allocation/find_trial.py'),
    )

    def load(self, relative):
        original = list(sys.path)
        name = 'copy_guard_' + relative.replace('/', '_').replace('.', '_')
        try:
            spec = importlib.util.spec_from_file_location(name, ROOT / relative)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
        finally:
            sys.path[:] = original

    def fake_client(self, screens, calls):
        class FakeClient:
            def __init__(self, token, *, port=None, timeout=None):
                self.screens = list(screens)

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def hold(self):
                calls.append(('hold',))

            def step(self, ms):
                calls.append(('step', ms))

            def type_ascii(self, text, pace_ms=None):
                calls.append(('type', text))

            def tap(self, value):
                calls.append(('tap', value))

            def floppy(self, *values):
                calls.append(('floppy', values))

            def mouse(self, *values):
                calls.append(('mouse', values))

            def key(self, *values):
                calls.append(('key', values))

            def observe(self, framebuffer=False):
                calls.append(('observe', framebuffer))
                return {'status': {'ms': 100}}, b'PNG'

            def text(self):
                calls.append(('text',))
                if not self.screens:
                    raise AssertionError('unexpected copy status check')
                return {'lines': self.screens.pop(0)}

            def status(self):
                return {'ms': 100}

            def quit(self):
                calls.append(('quit',))

        return FakeClient

    def invoke(self, name, module, machine, actions, shots):
        if name in ('fr01', 'fr01b-run', 'fr01b-pre'):
            return module.replay(machine, actions, shots)
        return module.replay(machine, actions, shots, 8791)

    def replay_with(self, name, relative, screens, actions):
        module = self.load(relative)
        calls = []
        original = module.Client
        module.Client = self.fake_client(screens, calls)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                machine = root / 'machine'
                shots = root / 'shots'
                machine.mkdir()
                shots.mkdir()
                result = self.invoke(name, module, machine, actions, shots)
            return result, calls
        finally:
            module.Client = original

    def test_each_migrated_replay_loop_stops_on_failed_copy_check(self):
        names = dos_copy.markers('BOOT')
        failed = [names['begin'], names['copy_failed'], names['end']]
        actions = [
            ('type', 'BEFORE\n'), ('step', 1),
            ('copycheck', 'BOOT', 'copy-verified'),
            ('type', 'AFTER\n'), ('step', 1),
        ]
        for name, relative in self.LOOPS:
            with self.subTest(loop=name):
                module = self.load(relative)
                calls = []
                original = module.Client
                module.Client = self.fake_client([failed], calls)
                try:
                    with tempfile.TemporaryDirectory() as tmp:
                        root = Path(tmp)
                        machine = root / 'machine'
                        shots = root / 'shots'
                        machine.mkdir()
                        shots.mkdir()
                        with self.assertRaisesRegex(
                                RuntimeError,
                                'copy marker check copy-verified failed'):
                            self.invoke(name, module, machine, actions, shots)
                finally:
                    module.Client = original
                typed = [call[1] for call in calls if call[0] == 'type']
                self.assertEqual(typed, ['BEFORE\n'])

    def test_each_migrated_replay_loop_continues_after_successful_copy_check(self):
        names = dos_copy.markers('BOOT')
        success = [names['begin'], names['ok'], names['end']]
        actions = [
            ('type', 'BEFORE\n'), ('step', 1),
            ('copycheck', 'BOOT', 'copy-verified'),
            ('type', 'AFTER\n'), ('step', 1),
        ]
        for name, relative in self.LOOPS:
            with self.subTest(loop=name):
                result, calls = self.replay_with(
                    name, relative, [success], actions)
                typed = [call[1] for call in calls if call[0] == 'type']
                self.assertEqual(typed, ['BEFORE\n', 'AFTER\n'])
                records = [record for record in result['shots']
                           if 'copy_check' in record]
                self.assertEqual(len(records), 1)
                self.assertTrue(records[0]['copy_check']['ok'])

    def test_fr01b_preflight_failed_backup_prevents_autoexec_modification(self):
        module = self.load(
            'experiments/fr01b-filer-writer-expansion/preflight.py')
        actions = module.patch_actions('mdiag.img')
        checks = [action for action in actions if action[0] == 'copycheck']
        self.assertEqual(checks, [
            ('copycheck', 'MDIAG', 'copy-verified'),
            ('copycheck', 'AUTOEXEC', 'copy-verified'),
        ])
        check_at = actions.index(('copycheck', 'AUTOEXEC', 'copy-verified'))
        edit_at = actions.index(
            ('type', 'ECHO MOUSE>>C:\\AUTOEXEC.BAT\n'))
        self.assertLess(check_at, edit_at)
        self.assertFalse(any(action[0] == 'copycheck'
                             for action in actions[check_at + 1:]))

        names = dos_copy.markers('MDIAG')
        mdiag_screen = [names['begin'], names['ok'], names['end']]
        autoexec = dos_copy.markers('AUTOEXEC')
        autoexec_failed = [autoexec['begin'], autoexec['compare_failed'],
                           autoexec['end']]
        calls = []
        original = module.Client
        module.Client = self.fake_client(
            [mdiag_screen, autoexec_failed], calls)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                machine = root / 'machine'
                shots = root / 'shots'
                machine.mkdir()
                shots.mkdir()
                with self.assertRaisesRegex(
                        RuntimeError, 'copy marker check copy-verified failed'):
                    module.replay(machine, actions, shots)
        finally:
            module.Client = original
        typed = [call[1] for call in calls if call[0] == 'type']
        self.assertTrue(any(text.endswith(
            'COPY C:\\AUTOEXEC.BAT C:\\AUTOEXEC.ORI\n') for text in typed))
        self.assertNotIn('ECHO MOUSE>>C:\\AUTOEXEC.BAT\n', typed)
        self.assertFalse(any('TYPE C:\\AUTOEXEC.BAT' in text for text in typed))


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

    def test_dialog_probe_relies_on_shared_copy_check_actions(self):
        probe = (ROOT / 'experiments' / 'dialog-input-001' / 'probe.py').read_text(
            encoding='utf-8')
        self.assertNotIn("('copycheck'", probe)

    def test_every_replace_actions_call_supplies_a_tag(self):
        root = Path(__file__).resolve().parents[2]
        offenders = []
        for path in sorted((root / 'experiments').rglob('*.py')):
            tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
            for node in ast.walk(tree):
                if (isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Attribute)
                        and node.func.attr == 'replace_actions'
                        and not any(keyword.arg == 'tag'
                                    for keyword in node.keywords)):
                    offenders.append(f'{path.relative_to(root)}:{node.lineno}')
        self.assertEqual(offenders, [])


if __name__ == '__main__':
    unittest.main()
