"""Exercise the Supervisor fence and both historical tests from a selected checkout.

Run with Python and Git installed: python cancellation_interleavings.py CHECKOUT
The unittest exit status includes failures in the selected checkout's tests.
"""

import argparse
from contextlib import redirect_stderr, redirect_stdout
import errno
import io
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event, current_thread, main_thread
import unittest
from unittest.mock import patch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    root = parser.parse_args().checkout.resolve()
    for required in ("src/deskmate_formats/supervisor/deterministic.py",
                     "tests/portable/test_supervisor_deterministic.py",
                     "tests/portable/test_supervisor_deterministic_cli.py"):
        if not (root / required).is_file():
            parser.error(f"checkout lacks {required}")
    sys.path[:0] = [str(root / "src"), str(root / "tests" / "portable")]

    from deskmate_formats.observer._private_storage import LockBusy, journal_lock
    from deskmate_formats.supervisor import deterministic as api, deterministic_cli as cli
    from test_supervisor_deterministic import DeterministicTests, SLEEP_SCRIPT
    from test_supervisor_deterministic_cli import DeterministicCliTests

    class Boundaries(DeterministicTests):
        def test_publication_and_child_control(self):
            token = self.prepare(SLEEP_SCRIPT, timeout=60).plan_sha256
            write = api._write_once
            observed = []

            def publish(path, value):
                write(path, value)
                if path == self.state / "attempt.json":
                    self.assertTrue(path.is_file())
                    with self.assertRaises(LockBusy):
                        api.cancel(self.state, authorization=token)
                    error = io.StringIO()
                    with redirect_stderr(error):
                        self.assertEqual(cli.main(["cancel", "--state", str(self.state),
                                                   "--authorization", token]), 6)
                    self.assertEqual(error.getvalue().strip(), "event journal is busy")
                    self.assertFalse((self.state / "cancel.json").exists())
                    observed.append("held")
                elif path == self.state / "child.json":
                    # Same state and authorization, different point in run().
                    self.assertTrue(api.cancel(self.state, authorization=token))
                    observed.append("released")

            with patch.object(api, "_write_once", publish):
                outcome = api.run(self.state, authorization=token)
            self.assertEqual(observed, ["held", "released"])
            self.assertEqual(outcome["state"], "cancelled")

        def test_lock_sample_before_dispatch(self):
            token = self.prepare(SLEEP_SCRIPT).plan_sha256

            def reserve(plan):
                with journal_lock(self.state):
                    pass
                self.assertTrue(api.cancel(self.state, authorization=token))
                return lambda: None

            with self.assertRaisesRegex(api.DeterministicError, "before start"):
                api.run(self.state, authorization=token, reservation=reserve)
            self.assertTrue((self.state / "cancel.json").exists())
            for name in ("child.json", "outcome.json"):
                self.assertFalse((self.state / name).exists())

        def test_storage_failure_after_lock_sample(self):
            token = self.prepare(SLEEP_SCRIPT).plan_sha256
            with journal_lock(self.state):
                pass
            # A distinct descriptor can acquire the journal in the gap.
            with journal_lock(self.state), self.assertRaises(LockBusy):
                api.cancel(self.state, authorization=token)
            (self.state / "writer.lock").unlink()
            with self.assertRaises(FileNotFoundError):
                api.cancel(self.state, authorization=token)
            with redirect_stderr(io.StringIO()):
                self.assertEqual(cli.main(["cancel", "--state", str(self.state),
                                           "--authorization", token]), 6)
            self.assertFalse((self.state / "cancel.json").exists())

    class Cleanup(unittest.TestCase):
        def test_publication_between_scan_and_rmdir(self):
            # Schedule one actual Supervisor write exactly where a late worker
            # could run after rmtree has finished removing the directory entries.
            with TemporaryDirectory() as directory:
                temp = TemporaryDirectory(dir=directory)
                state = api.storage_directory(Path(temp.name) / "cancelled", create=True)
                rmdir = os.rmdir

                def late_write(path, *args, **kwargs):
                    if Path(path).name == state.name:
                        api._progress(state, "started")
                    return rmdir(path, *args, **kwargs)

                with patch.object(os, "rmdir", late_write), self.assertRaises(OSError) as error:
                    temp.cleanup()
                self.assertEqual(error.exception.errno, errno.ENOTEMPTY)
                self.assertTrue((state / "progress.jsonl").is_file())
                # With the writer finished, ordinary recursive cleanup succeeds.
                temp.cleanup()
                self.assertFalse(state.exists())

    def scheduled_case(case, state_name):
        # In the original tests a second thread publishes while the test polls.
        # Hold that worker inside the real fence through the test assertion.
        # The corrected tests own run() on the calling stack.
        release = Event()
        worker = None
        write = api._write_once
        original_setup = case.setUp

        def setup():
            original_setup()

            def finish():
                if worker is not None:
                    print(f"{state_name}: worker alive at test exit = {worker.is_alive()}",
                          file=sys.stderr)
                    release.set()
                    worker.join(60)
                    case.assertFalse(worker.is_alive())

            def publish(path, value):
                nonlocal worker
                write(path, value)
                if (path == case.root / state_name / "attempt.json"
                        and current_thread() is not main_thread()):
                    worker = current_thread()
                    if not release.wait(15):
                        raise AssertionError("test did not leave the publication gate in time")

            case.enterContext(patch.object(api, "_write_once", publish))
            # LIFO: finish before removing instrumentation or deleting the root.
            case.addCleanup(finish)

        case.setUp = setup
        return case

    suite = unittest.TestSuite(Boundaries(name) for name in (
        "test_publication_and_child_control", "test_lock_sample_before_dispatch",
        "test_storage_failure_after_lock_sample"))
    suite.addTest(Cleanup("test_publication_between_scan_and_rmdir"))
    suite.addTest(scheduled_case(DeterministicTests(
        "test_authorized_cancellation_interrupts_a_running_attempt"), "attempt"))
    suite.addTest(scheduled_case(DeterministicCliTests(
        "test_failure_timing_out_and_cancellation_are_distinguishable"), "cancelled"))
    with redirect_stdout(io.StringIO()):
        result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
