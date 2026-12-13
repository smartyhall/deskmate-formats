"""ROM-free launcher construction and working-profile preservation controls.

The launcher is imported from the installed package (or from ``PYTHONPATH=src``
in a source run). The checkout is never added to ``sys.path`` here, so the test
cannot decide by import order whether the wheel or the checkout is executed;
``tools/86box_launch.py`` is only a compatibility script over this module.
"""
import configparser
from collections import Counter
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

from deskmate_formats.lab import launcher as launch

WRAPPER = Path(__file__).resolve().parents[2] / 'tools' / '86box_launch.py'


def load_wrapper():
    """Load the documented compatibility script by file location."""
    spec = importlib.util.spec_from_file_location('86box_launch_wrapper', WRAPPER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class LaunchTests(unittest.TestCase):
    def test_command_keeps_paths_as_individual_arguments_and_secure_defaults(self):
        args = launch.command('lab build/86Box.exe', 'private machine', 'private globals', 8765, 1)
        self.assertEqual(args[0], 'lab build/86Box.exe')
        self.assertEqual(args[args.index('--vmpath') + 1], 'private machine')
        self.assertIn('tcp:127.0.0.1:8765', args)
        self.assertIn('--automation-hold', args)
        self.assertIn('--nohook', args)
        self.assertNotIn('--automation-insecure', args)
        self.assertNotIn('--automation-token-file', args)

    def test_invalid_port_and_seed_rejected(self):
        for port, seed in ((0, 1), (65536, 1), (8765, -1), (8765, 2**32)):
            with self.assertRaises(ValueError):
                launch.command('exe', 'machine', 'global', port, seed)

    def test_display_environment_is_explicit_and_does_not_mutate_parent(self):
        original = {'PATH':'original', 'QT_QPA_PLATFORM':'inherited-offscreen'}
        for mode in ('visible', 'background', 'headless'):
            env = launch.child_environment('runtime', mode, original)
            self.assertEqual(env['QT_QPA_PLATFORM'], 'offscreen' if mode == 'headless' else 'windows')
            self.assertTrue(env['PATH'].startswith('runtime'))
        self.assertEqual(original['QT_QPA_PLATFORM'], 'inherited-offscreen')
        with self.assertRaises(ValueError):
            launch.child_environment('runtime', 'unknown', original)

    def test_input_preferences_preserve_hardware_and_exact_original_backup(self):
        with tempfile.TemporaryDirectory() as temp:
            machine = Path(temp)
            run = machine / 'run'
            run.mkdir()
            original = b'\xef\xbb\xbf[General]\nkbd_req_capture = 1\n[Machine]\nmem_size = 4096\n[Input devices]\nmouse_type = ps2\n'
            (machine / '86box.cfg').write_bytes(original)
            launch.observer_preferences(machine, run)
            self.assertEqual((run/'86box.cfg.before').read_bytes(), original)
            cfg = configparser.ConfigParser()
            cfg.read(machine/'86box.cfg', encoding='utf-8')
            self.assertEqual(cfg['Machine']['mem_size'], '4096')
            self.assertEqual(cfg['Input devices']['mouse_type'], 'ps2')
            self.assertEqual(cfg['Input devices']['mouse_input_mode_initial'], '0')
            self.assertEqual(cfg['General']['kbd_req_capture'], '0')
            # Already-normalized preferences require no additional rewrite/backup.
            before = (machine/'86box.cfg').read_bytes()
            launch.observer_preferences(machine, run)
            self.assertEqual((machine/'86box.cfg').read_bytes(), before)
            self.assertEqual((run/'86box.cfg.before').read_bytes(), original)

    def test_sealed_baseline_is_rejected_without_writing_config(self):
        with tempfile.TemporaryDirectory() as temp:
            machine = Path(temp)
            (machine/'86box.cfg').write_text('[Machine]\nmem_size = 4096\n')
            (machine/'baseline-manifest.json').write_text('{}')
            before = (machine/'86box.cfg').read_bytes()
            with self.assertRaisesRegex(ValueError, 'clone'):
                launch.observer_preferences(machine, machine/'does-not-exist')
            self.assertEqual((machine/'86box.cfg').read_bytes(), before)
            self.assertFalse((machine/'does-not-exist').exists())


class CompatibilityWrapperTests(unittest.TestCase):
    """The documented script still works, and importing it changes no origin.

    These checks load ``tools/86box_launch.py`` itself, so removing one of its
    re-exports fails here even though the package tests keep passing. Loading it
    must also leave ``sys.path`` alone: a portable test loads it by path, and an
    import-time insertion would decide the origin of ``deskmate_formats``.
    """

    def test_wrapper_reexports_the_packaged_launcher(self):
        wrapper = load_wrapper()
        for name in ('command', 'child_environment', 'observer_preferences',
                     'windows_state', 'launch', 'main', 'MODES'):
            self.assertTrue(hasattr(wrapper, name),
                            f'tools/86box_launch.py no longer provides {name}')
        self.assertIs(wrapper.command, launch.command)
        self.assertIs(wrapper.child_environment, launch.child_environment)
        self.assertIs(wrapper.observer_preferences, launch.observer_preferences)
        self.assertIs(wrapper.windows_state, launch.windows_state)
        self.assertIs(wrapper.launch, launch.launch)
        self.assertIs(wrapper.main, launch.main)

    def test_loading_the_wrapper_does_not_add_the_checkout_source(self):
        def counted():
            return Counter(str(Path(entry or '.').resolve()) for entry in sys.path)

        before = counted()
        load_wrapper()
        self.assertEqual(counted() - before, Counter(),
                         'tools/86box_launch.py changed sys.path when imported')


if __name__ == '__main__':
    unittest.main()
