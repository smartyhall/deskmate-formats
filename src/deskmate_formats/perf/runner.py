"""Instrumented ``unittest`` execution with per-test timing and spawn tracing.

The runner observes a suite; it does not alter what the suite asserts.  Every
number it records is labelled with the host conditions observed while it ran,
because a shared laboratory VM does not produce repeatable wall-clock times.

Three rules keep a report honest about its own provenance:

* the checkout identity is read **before and after** the run, so a tree that
  changed underneath the measurement is reported as unidentified instead of
  being attributed to whatever ``HEAD`` happened to say afterwards;
* which package the parent interpreter actually imported is recorded, because
  on this VM an installed wheel can differ from the checkout being measured;
* an outcome that cannot be attributed to a running test (a module or class
  fixture failure) is kept as a suite-level issue rather than dropped, so a run
  is never "unsuccessful" without saying why.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import importlib.machinery
import importlib.metadata
import json
import math
import os
from pathlib import Path
import platform
from stat import S_ISDIR, S_ISREG
import subprocess
import sys
import threading
import time
import unittest
import zipimport
from typing import Any, Iterable, NamedTuple

from .hostload import HostSample, HostTimeline, describe_environment, process_memory
from .sanitize import redact_text

# Bumped when the recorded shape changes enough that an older report cannot be
# compared like for like.  Version 1 reports carry no package or before/after
# source identity, so they remain readable but cannot be qualified.  Version 3
# records the host-sampling coverage criterion, its observations and its
# uncertainties; a version 2 ``host.sampling.complete`` was an arithmetic count
# test and must not be read as the version 3 coverage verdict.
SCHEMA_VERSION = 3

_GIT_EXECUTABLES = ("git", "git.exe")


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _basename(command: object) -> str:
    """Best-effort executable name for a ``Popen``-style argument."""
    if isinstance(command, (bytes, bytearray)):
        command = command.decode("utf-8", "replace")
    if isinstance(command, str):
        return Path(command).name.lower()
    if isinstance(command, os.PathLike):
        return Path(os.fspath(command)).name.lower()
    if isinstance(command, (list, tuple)) and command:
        return _basename(command[0])
    return ""


def _fixture_owner(target: object) -> str:
    """The module and class a suite-level fixture belongs to, for diagnostics.

    Accepts the test instance (whose class fixture the suite is dispatching) or
    the class itself, which is what unittest passes to the teardown dispatch for
    a class the suite has already left.
    """
    case = target if isinstance(target, type) else type(target)
    module = getattr(case, "__module__", "") or ""
    name = getattr(case, "__qualname__", None) or getattr(case, "__name__", "")
    return f"{module}.{name}" if module else str(name)


class _ProgressWriter:
    """Rewrite one small file with the suite's diagnostic state.

    A blocked suite otherwise leaves nothing behind but a row of dots: the
    process is alive, nothing has failed, and the log cannot say where it
    stopped.  The writer therefore records an explicit state, not only a test
    id:

    ``running``
        a test body is executing; ``test_id`` names it.
    ``module-fixture-dispatch`` / ``class-fixture-dispatch``
        unittest has dispatched the suite to the module or class *fixture
        handler* for the named owner.  This is a dispatch state, not proof that
        a fixture body is running: the handler returns immediately when the
        fixture already ran for that owner, when the class is skipped, or when
        the module's setup failed.  ``fixture_dispatch_index`` is 0 on the
        dispatch that can run ``setUpModule``/``setUpClass`` and counts repeats
        after it, so "the fixture is being entered" and "the suite is still
        dispatching for an owner that already ran one" stay distinguishable.  A
        blocked ``setUpClass`` is otherwise indistinguishable from a blocked
        first test.
    ``class-teardown-dispatch`` / ``module-teardown-dispatch``
        the same dispatch states for ``tearDownClass``/``tearDownModule``,
        including the final teardown unittest runs after the last test at the
        top level of the suite.  Without them a block inside a final
        ``tearDownClass`` left the file naming the last test that had started.
    ``finished``
        the suite returned; ``tests_run`` and ``successful`` say what happened.
        Keeping the last started test here would make a clean run look like a
        suite that never came back.

    The file is truncated and rewritten per state change, so it stays small
    rather than growing with the suite, and it carries no private path.  Writing
    it costs time inside the suite's wall clock; the writer times the whole write
    path (payload preparation, redaction, encoding, the temporary file and the
    atomic replace) so the report can state that boundary instead of leaving it
    implicit.  A write that fails never fails the run, and the file is not part
    of any measurement.
    """

    def __init__(self, path: Path) -> None:
        self._path = path
        self._started = time.monotonic()
        self._overhead_seconds = 0.0
        self._states: list[str] = []
        #: How many times each (state, owner) pair has been dispatched, so a
        #: repeat dispatch is not mistaken for a fixture body starting.
        self._dispatches: dict[tuple[str, str], int] = {}
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass

    @property
    def overhead_seconds(self) -> float:
        """Time this writer spent inside the suite wall clock."""
        return self._overhead_seconds

    @property
    def states(self) -> list[str]:
        """Every distinct state this run entered, in first-seen order."""
        return list(dict.fromkeys(self._states))

    def __call__(self, identifier: str, iteration: int, started: float) -> None:
        # The per-test clock starts immediately after this call, so the write is
        # outside the test's own time and inside the suite's.
        self._record("running", identifier, iteration)

    def phase(self, state: str, identifier: str | None = None,
              iteration: int | None = None) -> None:
        self._record(state, identifier, iteration)

    def fixture_dispatch(self, state: str, owner: str) -> None:
        """Record a fixture-dispatch state, numbering repeats for one owner."""
        key = (state, owner)
        index = self._dispatches.get(key, 0)
        self._dispatches[key] = index + 1
        self._record(state, owner, None, {"fixture_dispatch_index": index})

    def finish(self, *, tests_run: int | None = None,
               successful: bool | None = None) -> None:
        extra: dict[str, Any] = {}
        if tests_run is not None:
            extra["tests_run"] = int(tests_run)
        if successful is not None:
            extra["successful"] = bool(successful)
        self._record("finished", None, None, extra)

    def _record(self, state: str, identifier: str | None,
                iteration: int | None, extra: dict[str, Any] | None = None) -> None:
        """Prepare and write one state, timing the whole payload path.

        The timed region covers everything this method does on behalf of the
        diagnostic: the elapsed clock, redaction of the identifier (including
        resolving the private roots), its truncation, JSON encoding, the write of
        the temporary file and the atomic replace.  It excludes only the two
        ``perf_counter`` reads and the in-memory state append, neither of which
        touches the filesystem.
        """
        self._states.append(state)
        started = time.perf_counter()
        try:
            payload: dict[str, Any] = {
                "state": state,
                "elapsed_seconds": round(time.monotonic() - self._started, 3),
            }
            if identifier is not None:
                payload["test_id"] = redact_text(identifier, roots=_private_roots())[:400]
            if iteration is not None:
                payload["iteration"] = iteration
            if extra:
                payload.update(extra)
            temporary = self._path.with_name(self._path.name + ".partial")
            temporary.write_text(json.dumps(payload) + "\n", encoding="utf-8")
            os.replace(temporary, self._path)
        except OSError:
            pass
        finally:
            self._overhead_seconds += time.perf_counter() - started


def _describe(err: object) -> str:
    """Render an exception triple without keeping more of it than is useful."""
    try:
        name = err[0].__name__  # type: ignore[index]
        text = str(err[1]) if len(err) > 1 else ""  # type: ignore[index]
    except (TypeError, IndexError):
        name, text = "Exception", ""
    return redact_text(f"{name}: {text}", roots=_private_roots())[:400]


def _private_roots() -> tuple[str, ...]:
    """Directories that must never appear in a recorded message.

    The working directory is always included: it usually *is* the checkout a
    test names in an assertion, and it contains the account name on every
    platform.
    """
    try:
        return (os.getcwd(),)
    except OSError:  # pragma: no cover - defensive
        return ()


@dataclass
class TestRecord:
    test_id: str
    module: str
    case: str
    name: str
    outcome: str = "unknown"
    message: str = ""
    wall_seconds: float = 0.0
    cpu_seconds: float = 0.0
    setup_seconds: float = 0.0
    teardown_seconds: float = 0.0
    subprocess_calls: int = 0
    subprocess_seconds: float = 0.0
    spawn_count: int = 0
    spawn_seconds: float = 0.0
    spawn_max_seconds: float = 0.0
    git_calls: int = 0
    git_spawn_seconds: float = 0.0
    git_run_seconds: float = 0.0
    python_spawns: int = 0
    git_commands: dict[str, int] = field(default_factory=dict)
    working_set_before: int | None = None
    working_set_after: int | None = None
    working_set_peak_before: int | None = None
    working_set_peak_after: int | None = None
    peak_working_set_delta: int | None = None
    host: dict[str, Any] | None = None
    iteration: int = 0

    def as_dict(self) -> dict[str, Any]:
        return {
            "test_id": self.test_id,
            "module": self.module,
            "case": self.case,
            "name": self.name,
            "outcome": self.outcome,
            "message": self.message,
            "wall_seconds": round(self.wall_seconds, 6),
            "cpu_seconds": round(self.cpu_seconds, 6),
            "setup_seconds": round(self.setup_seconds, 6),
            "teardown_seconds": round(self.teardown_seconds, 6),
            "subprocess_calls": self.subprocess_calls,
            "subprocess_seconds": round(self.subprocess_seconds, 6),
            "spawn_count": self.spawn_count,
            "spawn_seconds": round(self.spawn_seconds, 6),
            "spawn_max_seconds": round(self.spawn_max_seconds, 6),
            "git_calls": self.git_calls,
            # Creation latency and whole-call duration are different numbers:
            # the first is paid even by a ``Popen`` the test manages itself, the
            # second only exists for ``subprocess.run`` calls.
            "git_spawn_seconds": round(self.git_spawn_seconds, 6),
            "git_run_seconds": round(self.git_run_seconds, 6),
            "python_spawns": self.python_spawns,
            "git_commands": dict(sorted(self.git_commands.items(), key=lambda item: (-item[1], item[0]))),
            "working_set_before": self.working_set_before,
            "working_set_after": self.working_set_after,
            "working_set_peak_before": self.working_set_peak_before,
            "working_set_peak_after": self.working_set_peak_after,
            "peak_working_set_delta": self.peak_working_set_delta,
            "host": self.host,
            "iteration": self.iteration,
        }


def _git_subcommand(command: object) -> str:
    """Return the Git subcommand of an argument vector, best effort.

    Global options are skipped so that ``git -c a=b rev-parse`` and
    ``git rev-parse`` are reported together.  An argument vector this cannot
    interpret is reported as ``unknown`` rather than guessed at.
    """
    if isinstance(command, (str, bytes)):
        parts = (command.decode("utf-8", "replace") if isinstance(command, bytes)
                 else command).split()
    else:
        try:
            parts = [part.decode("utf-8", "replace") if isinstance(part, bytes) else str(part)
                     for part in command]  # type: ignore[union-attr]
        except TypeError:
            return "unknown"
    index = 1  # element 0 is the program itself
    while index < len(parts):
        token = parts[index]
        if token in ("-c", "-C", "--git-dir", "--work-tree", "--exec-path"):
            index += 2
            continue
        if token.startswith("-"):
            index += 1
            continue
        return token
    return "unknown"


class SubprocessTracer:
    """Record spawn latency and total subprocess wall time, per test.

    Both ``Popen.__init__`` and ``subprocess.run`` are wrapped, so ``run``
    contributes one *call* and one *spawn*.  The wrapper is observation only:
    arguments, environment, pipes and exit status pass through untouched.

    With ``sample_commands`` the Git subcommand of each spawn is counted as
    well.  It is off by default because it keeps a string per spawn; it changes
    no argument, pipe or environment either way.

    The hooks are process-wide, so only one traced run can exist at a time.
    Installing a second tracer raises instead of silently interleaving two
    runs' events or restoring hooks the other tracer replaced.
    """

    def __init__(self, *, sample_commands: bool = False) -> None:
        self._lock = threading.Lock()
        self._events: list[dict[str, Any]] = []
        self._installed = False
        self._originals: list[tuple[object, str, object]] = []
        self._sample_commands = sample_commands
        # ``time.perf_counter`` reads taken inside the hooks are the *only*
        # part of the tracing cost this class can observe about itself.  It is
        # a lower bound on the overhead, not the overhead: the wrapper call,
        # the interpreter's dispatch through it and the retained events all
        # cost more than the two clock reads that measure the bookkeeping.
        self._bookkeeping_seconds = 0.0
        # Events are counted by kind.  ``subprocess.run`` produces one call and
        # one spawn, so a total is not a process count; a name that says
        # "spawns" has to count spawns.
        self._spawn_events = 0
        self._run_events = 0

    def install(self) -> None:
        if self._installed:
            return
        _claim_instrumentation(self)
        tracer = self
        original_init = subprocess.Popen.__init__
        original_run = subprocess.run

        def timed_init(instance, args, *rest, **kwargs):
            start = time.perf_counter()
            original_init(instance, args, *rest, **kwargs)
            tracer._record("spawn", args, time.perf_counter() - start)

        def timed_run(*popenargs, **kwargs):
            start = time.perf_counter()
            try:
                return original_run(*popenargs, **kwargs)
            finally:
                command = popenargs[0] if popenargs else kwargs.get("args")
                tracer._record("run", command, time.perf_counter() - start)

        self._originals = [(subprocess.Popen, "__init__", original_init),
                           (subprocess, "run", original_run)]
        subprocess.Popen.__init__ = timed_init
        subprocess.run = timed_run
        self._installed = True

    def uninstall(self) -> None:
        if not self._installed:
            return
        for owner, name, original in self._originals:
            setattr(owner, name, original)
        self._installed = False
        _release_instrumentation(self)

    def _record(self, kind: str, command: object, seconds: float) -> None:
        started = time.perf_counter()
        executable = _basename(command)
        event: dict[str, Any] = {"kind": kind, "exe": executable, "seconds": seconds}
        if kind == "spawn" and self._sample_commands and executable in _GIT_EXECUTABLES:
            event["git_subcommand"] = _git_subcommand(command)
        with self._lock:
            self._events.append(event)
            if kind == "spawn":
                self._spawn_events += 1
            else:
                self._run_events += 1
            self._bookkeeping_seconds += time.perf_counter() - started

    @property
    def spawn_events(self) -> int:
        """Process-creation events recorded so far."""
        return self._spawn_events

    @property
    def run_events(self) -> int:
        """``subprocess.run`` completion events recorded so far."""
        return self._run_events

    @property
    def recorded(self) -> int:
        """Every event recorded so far, of either kind."""
        return self._spawn_events + self._run_events

    @property
    def bookkeeping_seconds(self) -> float:
        """Lower bound on the cost of recording events in this tracer."""
        return self._bookkeeping_seconds

    def drain(self) -> list[dict[str, Any]]:
        with self._lock:
            events, self._events = self._events, []
        return events


# Instrumentation patches process-wide objects (``subprocess`` and
# ``unittest.TestCase``), so two overlapping runs would attribute each other's
# events.  Overlap is a programming error, not something to absorb silently.
_INSTRUMENTATION_OWNER: object | None = None
_INSTRUMENTATION_LOCK = threading.Lock()


def _claim_instrumentation(owner: object) -> None:
    global _INSTRUMENTATION_OWNER
    with _INSTRUMENTATION_LOCK:
        if _INSTRUMENTATION_OWNER is not None and _INSTRUMENTATION_OWNER is not owner:
            raise RuntimeError(
                "an instrumented run is already active in this process; the "
                "subprocess and fixture hooks are process-wide and cannot be "
                "nested or overlapped"
            )
        _INSTRUMENTATION_OWNER = owner


def _release_instrumentation(owner: object) -> None:
    global _INSTRUMENTATION_OWNER
    with _INSTRUMENTATION_LOCK:
        if _INSTRUMENTATION_OWNER is owner:
            _INSTRUMENTATION_OWNER = None


def instrumentation_active() -> bool:
    """Is a run currently holding this process's instrumentation hooks?

    Read-only, and the only supported way to ask: the hooks are process-wide,
    so a test that itself calls :func:`run_suite` cannot be measured from
    inside an instrumented run (``_claim_instrumentation`` raises rather than
    interleaving two runs' events).  Such a test has to notice the condition
    and skip with a stated reason, instead of failing on a guard that is doing
    its job.
    """
    return _INSTRUMENTATION_OWNER is not None


@dataclass
class _Active:
    record: TestRecord
    started: float
    cpu_started: float


class _TimedResult(unittest.TextTestResult):
    """Text result that additionally records per-test cost."""

    def __init__(self, stream, descriptions, verbosity, *, records, issues, tracer,
                 sample_tests, iteration=0, progress=None):
        super().__init__(stream, descriptions, verbosity)
        self._records: list[TestRecord] = records
        self._issues: list[dict[str, Any]] = issues
        self._tracer = tracer
        self._sample_tests = sample_tests
        self._iteration = iteration
        self._progress = progress
        self._active: _Active | None = None
        self._setup_seconds = 0.0
        self._teardown_seconds = 0.0

    # -- lifecycle ---------------------------------------------------------
    def startTest(self, test):
        super().startTest(test)
        identifier = test.id()
        parts = identifier.split(".")
        record = TestRecord(
            test_id=identifier,
            # Keep dotted package prefixes: ``pkg.test_alpha.Case.test_one`` is
            # in module ``pkg.test_alpha``, not ``pkg``.
            module=".".join(parts[:-2]) if len(parts) > 2 else "",
            case=parts[-2] if len(parts) > 1 else "",
            name=parts[-1],
            host=None,
            iteration=self._iteration,
        )
        if self._sample_tests:
            from .hostload import default_sampler

            record.host = default_sampler().sample().as_dict()
        memory = process_memory()
        if memory is not None:
            record.working_set_before = memory.working_set_bytes
            record.working_set_peak_before = memory.peak_working_set_bytes
        if self._tracer is not None:
            self._tracer.drain()  # discard anything outside a test
        self._setup_seconds = 0.0
        self._teardown_seconds = 0.0
        if self._progress is not None:
            # Before the clock starts: the file names the test that is about to
            # run, so a reader that finds it still there knows which one blocked.
            self._progress(identifier, self._iteration, time.monotonic())
        self._active = _Active(record=record, started=time.perf_counter(),
                               cpu_started=time.process_time())

    def stopTest(self, test):
        super().stopTest(test)
        active = self._active
        self._active = None
        if active is None:
            return
        record = active.record
        record.wall_seconds = time.perf_counter() - active.started
        record.cpu_seconds = time.process_time() - active.cpu_started
        record.setup_seconds = self._setup_seconds
        record.teardown_seconds = self._teardown_seconds
        memory = process_memory()
        if memory is not None:
            record.working_set_after = memory.working_set_bytes
            record.working_set_peak_after = memory.peak_working_set_bytes
            # The high-water mark is process-wide and only ever grows, so the
            # honest per-test figure is how much it grew *during* the test:
            # peak at stop minus peak at start.  Subtracting the current working
            # set instead would charge a test for every earlier test's peak.
            if (record.working_set_peak_before is not None
                    and memory.peak_working_set_bytes is not None):
                record.peak_working_set_delta = max(
                    0, memory.peak_working_set_bytes - record.working_set_peak_before
                )
        if self._tracer is not None:
            for event in self._tracer.drain():
                if event["kind"] == "spawn":
                    record.spawn_count += 1
                    record.spawn_seconds += event["seconds"]
                    record.spawn_max_seconds = max(record.spawn_max_seconds, event["seconds"])
                    if event["exe"] in _GIT_EXECUTABLES:
                        record.git_calls += 1
                        record.git_spawn_seconds += event["seconds"]
                        subcommand = event.get("git_subcommand")
                        if subcommand:
                            record.git_commands[subcommand] = record.git_commands.get(subcommand, 0) + 1
                    elif event["exe"].startswith("python"):
                        record.python_spawns += 1
                else:
                    record.subprocess_calls += 1
                    record.subprocess_seconds += event["seconds"]
                    if event["exe"] in _GIT_EXECUTABLES:
                        record.git_run_seconds += event["seconds"]
        self._records.append(record)

    # -- outcomes ----------------------------------------------------------
    def addSuccess(self, test):
        super().addSuccess(test)
        self._set_outcome("success", test=test)

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._set_outcome("failure", err, test=test)

    def addError(self, test, err):
        super().addError(test, err)
        self._set_outcome("error", err, test=test)

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._set_outcome("skipped", message=str(reason), test=test)

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self._set_outcome("expected-failure", err, test=test)

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self._set_outcome("unexpected-success", test=test)

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is None:
            return
        # unittest distinguishes a failed subtest by the test's own
        # ``failureException``, not by ``AssertionError`` specifically.
        failure_type = getattr(test, "failureException", AssertionError)
        try:
            is_failure = issubclass(err[0], failure_type)
        except TypeError:
            is_failure = False
        self._set_outcome("failure" if is_failure else "error", err, test=test)

    def _set_outcome(self, outcome: str, err: object | None = None, message: str = "",
                     test: object | None = None) -> None:
        if self._active is None:
            self._note_suite_issue(test, outcome, err, message)
            return
        record = self._active.record
        # Failures take precedence over success; skips never mask a failure.
        rank = {"unknown": 0, "success": 1, "skipped": 1, "expected-failure": 1,
                "unexpected-success": 2, "failure": 3, "error": 4}
        if rank.get(outcome, 0) < rank.get(record.outcome, 0):
            # A lower-ranked callback must not replace the message either: the
            # outcome and its explanation always describe the same event.
            return
        record.outcome = outcome
        if err is not None:
            record.message = _describe(err)
        elif message:
            record.message = redact_text(message, roots=_private_roots())[:400]

    def _note_suite_issue(self, test: object | None, outcome: str, err: object | None,
                          message: str) -> None:
        """Keep an outcome that happened outside any active test.

        A module import error or a failing ``setUpClass`` reaches
        ``addError`` with no test running.  The run is unsuccessful, so
        dropping the reason would leave a report that contradicts itself.
        """
        try:
            identifier = test.id() if hasattr(test, "id") else str(test)
        except Exception:  # pragma: no cover - defensive
            identifier = str(test)
        self._issues.append({
            "test_id": redact_text(identifier, roots=_private_roots())[:400],
            "outcome": outcome,
            "message": (_describe(err) if err is not None
                        else redact_text(message, roots=_private_roots()))[:400],
        })

    # -- fixture timing ----------------------------------------------------
    def note_setup(self, seconds: float) -> None:
        self._setup_seconds += seconds

    def note_teardown(self, seconds: float) -> None:
        self._teardown_seconds += seconds


class _FixtureTimer:
    """Time ``setUp``/``tearDown`` and report fixture-dispatch phases.

    The progress writer needs to know when unittest has reached a module or
    class fixture, because that work has no test of its own: without it a blocked
    ``setUpClass`` leaves the previous test's name in the file and reads as a
    blocked test.  Four dispatch points are hooked: class and module setup, and
    class and module teardown, the last of which is also how the *final* teardown
    after the last test becomes visible.  Each is reported as a dispatch, with a
    repeat count per owner, rather than as proof that a fixture body ran.

    The hooks are the same private methods unittest itself uses and are restored
    in ``uninstall``.
    """

    def __init__(self) -> None:
        self._originals: list[tuple[str, object]] = []
        self._suite_originals: list[tuple[str, object]] = []
        self._result: _TimedResult | None = None
        self._progress: _ProgressWriter | None = None

    def install(self) -> None:
        timer = self

        for name, note in (("_callSetUp", "note_setup"), ("_callTearDown", "note_teardown")):
            original = getattr(unittest.TestCase, name, None)
            if original is None:
                continue
            self._originals.append((name, original))

            def wrapper(instance, _original=original, _note=note):
                start = time.perf_counter()
                try:
                    return _original(instance)
                finally:
                    result = timer._result
                    if result is not None:
                        getattr(result, _note)(time.perf_counter() - start)

            setattr(unittest.TestCase, name, wrapper)

        for name, state in (("_handleModuleFixture", "module-fixture-dispatch"),
                            ("_handleClassSetUp", "class-fixture-dispatch")):
            original = getattr(unittest.TestSuite, name, None)
            if original is None:
                continue
            self._suite_originals.append((name, original))

            def setup_wrapper(suite, test, result, _original=original, _state=state):
                progress = timer._progress
                if progress is not None:
                    owner = (getattr(type(test), "__module__", None)
                             if _state == "module-fixture-dispatch"
                             else _fixture_owner(test))
                    if owner:
                        progress.fixture_dispatch(_state, owner)
                return _original(suite, test, result)

            setattr(unittest.TestSuite, name, setup_wrapper)

        # ``TestSuite.run`` dispatches class teardown before every test and once
        # more with ``test=None`` after the last one, and module teardown on a
        # module change and at the end of the run.  Hooking both is what makes a
        # block inside a final ``tearDownClass``/``tearDownModule`` visible.
        original = getattr(unittest.TestSuite, "_tearDownPreviousClass", None)
        if original is not None:
            self._suite_originals.append(("_tearDownPreviousClass", original))

            def class_teardown_wrapper(suite, test, result, _original=original):
                progress = timer._progress
                if progress is not None:
                    previous = getattr(result, "_previousTestClass", None)
                    if previous is not None:
                        progress.fixture_dispatch("class-teardown-dispatch",
                                                  _fixture_owner(previous))
                return _original(suite, test, result)

            unittest.TestSuite._tearDownPreviousClass = class_teardown_wrapper

        original = getattr(unittest.TestSuite, "_handleModuleTearDown", None)
        if original is not None:
            self._suite_originals.append(("_handleModuleTearDown", original))

            def module_teardown_wrapper(suite, result, _original=original):
                progress = timer._progress
                if progress is not None:
                    owner = suite._get_previous_module(result)
                    if owner:
                        progress.fixture_dispatch("module-teardown-dispatch", owner)
                return _original(suite, result)

            unittest.TestSuite._handleModuleTearDown = module_teardown_wrapper

    def uninstall(self) -> None:
        for name, original in self._originals:
            setattr(unittest.TestCase, name, original)
        self._originals.clear()
        for name, original in self._suite_originals:
            setattr(unittest.TestSuite, name, original)
        self._suite_originals.clear()


@dataclass
class RunResult:
    records: list[TestRecord] = field(default_factory=list)
    samples: list[HostSample] = field(default_factory=list)
    suite_errors: list[dict[str, Any]] = field(default_factory=list)
    started_utc: str = ""
    finished_utc: str = ""
    wall_seconds: float = 0.0
    successful: bool = False
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def outcomes(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for record in self.records:
            counts[record.outcome] = counts.get(record.outcome, 0) + 1
        return dict(sorted(counts.items()))

    @property
    def suite_outcomes(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for issue in self.suite_errors:
            counts[issue["outcome"]] = counts.get(issue["outcome"], 0) + 1
        return dict(sorted(counts.items()))

    def as_dict(self) -> dict[str, Any]:
        from . import completeness
        from .hostload import summarize_samples

        sampling_meta = self.meta.get("host_sampling") or {}
        interval = float(sampling_meta.get("interval") or 0.0)
        coverage = _coverage_of(sampling_meta, interval)
        return {
            "schema_version": SCHEMA_VERSION,
            "meta": {
                **self.meta,
                "started_utc": self.started_utc,
                "finished_utc": self.finished_utc,
                "wall_seconds": round(self.wall_seconds, 6),
                "tests": len(self.records),
                "outcomes": self.outcomes,
                "suite_errors": len(self.suite_errors),
                "suite_outcomes": self.suite_outcomes,
                "successful": self.successful,
            },
            "environment": describe_environment(),
            "host": {
                "summary": summarize_samples(self.samples),
                "sampling": {
                    "interval": interval or None,
                    "criterion": completeness.CRITERION,
                    # Attempts, successes and failures are separate on purpose:
                    # a sample count alone cannot say whether an interval was
                    # skipped between two successful ones.
                    "attempts": sampling_meta.get("attempts"),
                    "samples": len(self.samples),
                    "failures": sampling_meta.get("failed", 0),
                    "complete": bool(coverage.complete) if coverage else False,
                    "error": sampling_meta.get("error"),
                    "coverage": coverage.as_dict() if coverage else None,
                    # The verdict is reproducible from these fields alone, so a
                    # preserved report can be re-judged without repeating the run.
                    "observations": {
                        "window_seconds": sampling_meta.get("window_seconds"),
                        "resolution_seconds": sampling_meta.get("resolution_seconds"),
                        "window_source": sampling_meta.get("window_source"),
                        "attempts": sampling_meta.get("attempts"),
                        "failed": sampling_meta.get("failed"),
                        "stopped_late": bool(sampling_meta.get("stopped_late")),
                        "error": sampling_meta.get("error"),
                        "offsets_seconds": list(sampling_meta.get("offsets_seconds") or ()),
                        "sample_costs_seconds": list(
                            sampling_meta.get("sample_costs_seconds") or ()
                        ),
                        # A merged run keeps one timeline per iteration: the
                        # report-writing gaps between them were never observed,
                        # so there is no single offset axis to concatenate.
                        "iterations": [dict(part)
                                       for part in sampling_meta.get("iterations") or ()],
                    },
                },
                "samples": [sample.as_dict() for sample in self.samples],
            },
            "tests": [record.as_dict() for record in self.records],
            "suite_errors": list(self.suite_errors),
        }


_IDENTITY_FIELDS = ("revision", "branch", "dirty", "worktree_digest", "untracked_digest")

#: Budget for binding untracked file contents.  A tree that exceeds it is
#: reported as unqualified rather than partly hashed: a digest over some of the
#: bytes cannot say the source stayed the same.
_UNTRACKED_MAX_FILES = 400
_UNTRACKED_MAX_FILE_BYTES = 1_048_576
_UNTRACKED_MAX_TOTAL_BYTES = 8_388_608

#: Read size for one unbuffered chunk.  The bound is enforced per chunk, so a
#: file that grows or redirects during the read cannot run past it.
_UNTRACKED_CHUNK_BYTES = 65_536


class _UntrackedUnqualified(Exception):
    """An untracked file's bytes could not be measured as a stable file.

    The message is a fixed category, never a pathname: it is recorded in a
    report that may be published, and the file's name is private.
    """


def _read_untracked_file(path: Path, limit: int) -> bytes:
    """Read one regular file, refusing redirects and enforcing ``limit``.

    ``stat().st_size`` followed by ``read_bytes()`` is not a bound: the file can
    grow between the two calls, and a symbolic link, junction or device can
    redirect the read elsewhere or block it forever.  The path is therefore
    checked with ``lstat`` first, opened without following a link where the
    platform supports it, re-checked with ``fstat`` to confirm the descriptor is
    the same regular file that was listed, and read in bounded chunks.  A file
    that is larger, shorter or newer than it was when listed is refused,
    because a digest over only some of its bytes cannot prove the source stayed
    the same.
    """
    try:
        listed = path.lstat()
    except OSError as error:
        raise _UntrackedUnqualified("unreadable") from error
    if not S_ISREG(listed.st_mode):
        raise _UntrackedUnqualified("nonregular")
    if listed.st_size > limit:
        raise _UntrackedUnqualified("over_budget")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    # A FIFO opened without this can block until a writer appears; on Windows
    # the flag does not exist and a non-regular file is rejected by ``S_ISREG``.
    flags |= getattr(os, "O_NONBLOCK", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as error:
        raise _UntrackedUnqualified("unreadable") from error
    try:
        opened = os.fstat(descriptor)
        if not S_ISREG(opened.st_mode):
            raise _UntrackedUnqualified("nonregular")
        if (opened.st_dev, opened.st_ino) != (listed.st_dev, listed.st_ino):
            raise _UntrackedUnqualified("redirected")
        if (opened.st_size, opened.st_mtime_ns) != (listed.st_size, listed.st_mtime_ns):
            raise _UntrackedUnqualified("changed")
        content = bytearray()
        while len(content) <= limit:
            chunk = os.read(descriptor, min(_UNTRACKED_CHUNK_BYTES, limit + 1 - len(content)))
            if not chunk:
                break
            content += chunk
        after = os.fstat(descriptor)
    except OSError as error:
        raise _UntrackedUnqualified("unreadable") from error
    finally:
        os.close(descriptor)
    if len(content) > limit:
        raise _UntrackedUnqualified("over_budget")
    if len(content) != opened.st_size:
        raise _UntrackedUnqualified("changed")
    if (after.st_size, after.st_mtime_ns) != (opened.st_size, opened.st_mtime_ns):
        raise _UntrackedUnqualified("changed")
    return bytes(content)


def _untracked_identity(directory: Path, listing: bytes) -> dict[str, Any]:
    """Bind the contents of untracked files, within a fixed budget.

    ``git status --porcelain`` only says that untracked files exist, and
    ``git diff`` cannot describe them, so a digest built from those two alone
    does not change when the bytes of an already-untracked file change.  A run
    qualified from such a digest would claim an identity it does not have.

    ``git ls-files --others --exclude-standard`` names the files; their sizes
    and SHA-256 digests are folded into one digest.  Files Git is told to ignore
    are deliberately excluded, because they are not part of the measured source.

    The per-file limit for each read is the smaller of the per-file budget and
    what is left of the total, so the aggregate bound holds *before* a file is
    read and while it is read, not after it.  Any refusal yields
    ``untracked_truncated`` with no digest and a category in
    ``untracked_reason``; the file's name is never reported.
    """
    names = sorted(name for name in listing.split(b"\0") if name)
    if len(names) > _UNTRACKED_MAX_FILES:
        names = names[:_UNTRACKED_MAX_FILES]
        reason: str | None = "file_count"
    else:
        reason = None
    digest = hashlib.sha256()
    hashed = 0
    total = 0
    for name in names:
        remaining = _UNTRACKED_MAX_TOTAL_BYTES - total
        limit = min(_UNTRACKED_MAX_FILE_BYTES, remaining)
        try:
            path = directory / name.decode("utf-8", "surrogateescape")
            content = _read_untracked_file(path, limit)
        except UnicodeError:
            reason = "unreadable"
            break
        except OSError:
            reason = "unreadable"
            break
        except _UntrackedUnqualified as refusal:
            reason = str(refusal)
            break
        digest.update(name)
        digest.update(b"\0")
        digest.update(str(len(content)).encode("ascii"))
        digest.update(b"\0")
        digest.update(hashlib.sha256(content).digest())
        hashed += 1
        total += len(content)
    truncated = reason is not None
    return {
        "untracked_files": hashed,
        "untracked_bytes": total,
        "untracked_digest": None if truncated else digest.hexdigest(),
        "untracked_truncated": truncated,
        "untracked_reason": reason,
    }


def _source_revision(directory: Path) -> dict[str, Any]:
    """Describe the checkout a run claims to measure, without assuming success.

    Every Git call is checked.  A failed ``rev-parse`` or ``status`` yields an
    unknown value rather than an empty one, because "clean" and "no repository"
    look identical when only stdout is read.

    A digest of the status output and of ``git diff --binary HEAD`` pins the
    working tree's uncommitted difference from ``HEAD``.  Without it, two runs
    that both say "dirty at revision X" cannot be told apart from two different
    trees.  ``git diff`` does not cover untracked files, so their contents are
    bound separately by ``_untracked_identity``.

    Only argument names and a failure class are retained.  Git's stderr quotes
    paths, and a measurement report is not the place for them.
    """
    directory = Path(directory)
    info: dict[str, Any] = {
        "revision": None,
        "branch": None,
        "dirty": None,
        "worktree_digest": None,
        "untracked_files": None,
        "untracked_bytes": None,
        "untracked_digest": None,
        "untracked_truncated": None,
        "untracked_reason": None,
        "observed_utc": _utc_now(),
        "complete": False,
        "failed_commands": [],
    }

    def git(*arguments: str) -> bytes | None:
        try:
            completed = subprocess.run(
                ["git", *arguments], cwd=directory, capture_output=True,
                timeout=20, stdin=subprocess.DEVNULL,
            )
        except (OSError, subprocess.SubprocessError) as error:
            info["failed_commands"].append(
                {"arguments": list(arguments), "failure": type(error).__name__}
            )
            return None
        if completed.returncode != 0:
            info["failed_commands"].append(
                {"arguments": list(arguments), "returncode": completed.returncode}
            )
            return None
        return completed.stdout

    revision = git("rev-parse", "HEAD")
    if revision is not None:
        info["revision"] = revision.decode("ascii", "replace").strip() or None
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    if branch is not None:
        info["branch"] = branch.decode("utf-8", "replace").strip() or None
    status = git("status", "--porcelain")
    if status is not None:
        info["dirty"] = bool(status.strip())
    diff = git("diff", "--binary", "HEAD") if info["revision"] else None
    if status is not None and diff is not None:
        digest = hashlib.sha256()
        digest.update(status)
        digest.update(b"\0")
        digest.update(diff)
        info["worktree_digest"] = digest.hexdigest()
    if status is not None:
        untracked = git("ls-files", "--others", "--exclude-standard", "-z")
        if untracked is not None:
            info.update(_untracked_identity(directory, untracked))
    info["complete"] = (
        all(info[field] is not None for field in _IDENTITY_FIELDS)
        and not info["untracked_truncated"]
    )
    return info


_PACKAGE_NAME = "deskmate_formats"

#: The loader details ``FileFinder.path_hook`` installs, in the same order.
#: Constructing a ``FileFinder`` with them resolves an entry exactly as the
#: standard path hook would, without calling the hook or reading the importer
#: cache.
_STANDARD_FILE_LOADERS = (
    (importlib.machinery.ExtensionFileLoader, importlib.machinery.EXTENSION_SUFFIXES),
    (importlib.machinery.SourceFileLoader, importlib.machinery.SOURCE_SUFFIXES),
    (importlib.machinery.SourcelessFileLoader, importlib.machinery.BYTECODE_SUFFIXES),
)


def _extension_suffix(name: str) -> bool:
    """Is ``name`` an extension module's file name, including its ABI tag?

    ``.pyd`` on Windows, ``.cpython-313-x86_64-linux-gnu.so`` or ``.abi3.so``
    elsewhere.  The list comes from the interpreter, so a tag or a platform that
    did not exist when this was written is still recognised.
    """
    return any(name.endswith(suffix) for suffix in importlib.machinery.EXTENSION_SUFFIXES)


def _entry_names(directory: str) -> list[str]:
    """Names directly inside a path entry; raises ``OSError`` if unreadable.

    Used as a readability probe, because the standard path finder treats an
    unreadable directory as an empty one and would report the entry as harmless:
    "we could not look" must never be recorded as "nothing there".  A separate
    function so a test can make one entry uninspectable without changing
    filesystem permissions.
    """
    return os.listdir(directory)


def _path_entry_shadow(entry: str) -> str | None:
    """Could this ``sys.path`` entry supply the top-level package?

    ``None`` means the standard path finder resolves nothing importable here.
    Anything else is a category and means it might:

    ``package-directory``
        a directory holding ``__init__.py`` or its bytecode.  A directory
        without one is a namespace portion, and a regular package later on the
        path still wins, so it is not a candidate here.
    ``module-file``
        ``deskmate_formats.py`` or its bytecode.
    ``extension-module`` / ``extension-package``
        an extension module with any ABI tag, or a package whose initialiser is
        one.  The names come from the interpreter's own suffix list, so
        ``.cp313-win_amd64.pyd`` and ``.abi3.so`` are recognised without this
        code naming them.
    ``archive-member``
        a zip/egg entry — including a subpath such as ``packages.zip/vendor`` —
        that holds the package or module.
    ``uninspectable``
        the finder or the filesystem raised.  "We could not tell" must never be
        reported as "it cannot".

    Resolution uses the standard finders directly — an ``importlib.machinery
    .FileFinder`` built with the standard loader details for a directory, and
    ``zipimport.zipimporter`` for an archive or an archive subpath — so a spec
    is resolved and nothing is imported.  ``PathFinder``, ``sys.path_hooks`` and
    ``sys.path_importer_cache`` are deliberately not consulted: going through
    them would execute a third-party hook, which is exactly the work these
    reports must not perform to describe an import.  Only the top level of an
    entry can shadow the top-level package.
    """
    try:
        return _inspect_path_entry(entry)
    except Exception:  # any failure here means "could not tell", never "cannot"
        return "uninspectable"


def _inspect_path_entry(entry: str) -> str | None:
    try:
        mode = os.stat(entry).st_mode
    except (FileNotFoundError, NotADirectoryError):
        # No stat of its own.  A path that does not exist raises ENOENT; a zip
        # archive subpath (``packages.zip/vendor``) raises ENOENT on Windows and
        # ENOTDIR on POSIX, because the archive's directory bit makes the kernel
        # refuse the traversal.  Both still name an entry zipimport may serve, so
        # the archive finder decides.  Every other failure — a permission
        # error, a bad path — stays outside this and is reported as
        # uninspectable rather than as "cannot".
        mode = None
    if mode is not None and S_ISDIR(mode):
        # Readability probe first: ``FileFinder`` treats an unreadable directory
        # as an empty one and would report it as harmless.
        _entry_names(entry)
        finder = importlib.machinery.FileFinder(entry, *_STANDARD_FILE_LOADERS)
        return _spec_category(finder.find_spec(_PACKAGE_NAME))
    try:
        archive = zipimport.zipimporter(entry)
    except zipimport.ZipImportError:
        # The standard archive hook refuses this entry, and the import system
        # caches that refusal as "no finder for this path": it cannot supply the
        # package.  An absent path, a plain file and an archive subpath holding
        # nothing all land here.
        return None
    return _spec_category(archive.find_spec(_PACKAGE_NAME))


def _spec_category(spec: Any) -> str | None:
    """Classify a resolved spec; ``None`` when it cannot shadow a package."""
    if spec is None or spec.loader is None:
        # Nothing importable, or a namespace portion: a regular package later on
        # the path still wins, so neither can shadow the source.
        return None
    if isinstance(spec.loader, zipimport.zipimporter):
        return "archive-member"
    name = os.path.basename(str(spec.origin or ""))
    if spec.submodule_search_locations is not None:
        return "extension-package" if _extension_suffix(name) else "package-directory"
    return "extension-module" if _extension_suffix(name) else "module-file"


class _ShadowVerdict(NamedTuple):
    """What inspecting the entries ahead of the source established."""

    wins: bool
    certain: bool
    shadowing: list[dict[str, Any]]
    gaps: list[dict[str, Any]]


def _is_standard_path_hook(hook: object) -> bool:
    """Is this one of the two path hooks the standard import system installs?"""
    if hook is zipimport.zipimporter:
        return True
    # ``FileFinder.path_hook`` returns this closure; its qualified name is the
    # same on CPython 3.11-3.13.  A name that does not match is treated as
    # custom, which costs certainty instead of granting it.
    return str(getattr(hook, "__qualname__", "")).startswith(
        "FileFinder.path_hook.<locals>.")


def _import_certainty_gaps(entries: list[str]) -> list[dict[str, Any]]:
    """Mechanisms a real import could use that this inspection did not.

    The verdict is produced by standard finders this code constructs itself, so
    no hook and no cached finder is executed to reach it.  Three mechanisms can
    still change what a *real* import would resolve, and their presence withholds
    certainty instead of being assumed harmless:

    ``meta-path-finder``
        a ``sys.meta_path`` entry ahead of ``PathFinder``.
    ``path-hook``
        a ``sys.path_hooks`` entry other than ``zipimporter`` or the
        ``FileFinder`` factory, which a real import would try on every entry.
    ``cached-finder``
        a ``sys.path_importer_cache`` entry for one of the inspected paths that
        is neither absent nor a standard finder, which a real import would use
        in place of the entry's contents.

    None of the three is invoked here: executing third-party import code to
    answer a question about identity would perform the import these reports
    exist to avoid.
    """
    gaps: list[dict[str, Any]] = []
    for position, finder in enumerate(sys.meta_path):
        if finder is importlib.machinery.PathFinder or isinstance(
                finder, importlib.machinery.PathFinder):
            # Everything from here on is path resolution.
            break
        if (finder is importlib.machinery.BuiltinImporter
                or finder is importlib.machinery.FrozenImporter):
            continue          # cannot supply a third-party top-level package
        gaps.append({"position": position, "category": "meta-path-finder"})
    for position, hook in enumerate(sys.path_hooks):
        if not _is_standard_path_hook(hook):
            gaps.append({"position": position, "category": "path-hook"})
    positions = {os.path.normcase(entry): position
                 for position, entry in enumerate(entries)}
    if positions:
        for key, finder in list(sys.path_importer_cache.items()):
            if finder is None or isinstance(
                    finder, (importlib.machinery.FileFinder, zipimport.zipimporter)):
                continue
            position = positions.get(os.path.normcase(str(key)))
            if position is not None:
                gaps.append({"position": position, "category": "cached-finder"})
    return gaps


def _import_shadowing(entries: list[str], source_root: str) -> _ShadowVerdict:
    """Do the entries ahead of the source leave its import resolution certain?

    Position zero is the wrong test.  Discovery inserts the start directory
    (``tests/portable``) at ``sys.path[0]`` so the suite can import its
    fixtures, and that directory holds no package: a gate that demanded index
    zero was unsatisfiable for a run whose import origin was correct.

    ``shadowing`` and ``gaps`` name only a position and a category — never a
    pathname — so the verdict can be recorded in a report that is later shared.

    ``certain`` means no uninspected mechanism can change the verdict: a found
    candidate already settles "not first", while a clean scan is only certain
    when every entry and every import mechanism was inspected.
    """
    if source_root not in entries:
        return _ShadowVerdict(False, True,
                              [{"position": None, "category": "source-not-on-path"}],
                              _import_certainty_gaps([]))
    index = entries.index(source_root)
    earlier = entries[:index]
    gaps = _import_certainty_gaps(earlier)
    shadowing = []
    for position, entry in enumerate(earlier):
        category = _path_entry_shadow(entry)
        if category is not None:
            shadowing.append({"position": position, "category": category})
    found = any(entry["category"] != "uninspectable" for entry in shadowing)
    certain = found or (not shadowing and not gaps)
    return _ShadowVerdict(not shadowing, certain, shadowing, gaps)


def _source_wins_import(entries: list[str], source_root: str) -> bool:
    """True when nothing earlier on ``sys.path`` could shadow the named source."""
    return _import_shadowing(entries, source_root).wins


def _provides_package(entry: str) -> bool:
    """Could this entry supply ``deskmate_formats`` by any inspected mechanism?"""
    return _path_entry_shadow(entry) is not None


def _package_identity(source_directory: Path) -> dict[str, Any]:
    """Which package the parent interpreter actually imported.

    ``--source`` names a checkout; it does not prove that the code under
    measurement came from it.  On this VM another campaign's wheel sits in
    site-packages, so the two can differ without any visible symptom.
    """
    import deskmate_formats

    identity: dict[str, Any] = {
        "name": "deskmate_formats",
        "version": getattr(deskmate_formats, "__version__", None),
        "distribution_version": None,
        "origin": None,
        "expected_origin": None,
        "matches_source": None,
        "source_on_path": None,
        "source_index": None,
        "source_first": None,
        "source_first_semantics": "standard-path-inspection",
        "source_first_certain": None,
        "source_shadowing": [],
        "source_scope_gaps": [],
        "modules": {},
    }
    module_file = getattr(deskmate_formats, "__file__", None)
    if module_file:
        identity["origin"] = str(Path(module_file).resolve().parent)
    try:
        identity["distribution_version"] = importlib.metadata.version("deskmate-formats")
    except importlib.metadata.PackageNotFoundError:
        identity["distribution_version"] = None
    expected = (Path(source_directory) / "src" / "deskmate_formats").resolve()
    identity["expected_origin"] = str(expected)
    if identity["origin"] is not None:
        origin_path = Path(identity["origin"])
        try:
            identity["matches_source"] = origin_path.samefile(expected)
        except OSError:
            identity["matches_source"] = (
                os.path.normcase(str(origin_path)) == os.path.normcase(str(expected))
            )
    source_root = str(expected.parent)
    try:
        entries = [os.path.normcase(str(Path(entry or os.curdir).resolve())) for entry in sys.path]
    except (OSError, ValueError):  # pragma: no cover - defensive
        entries = []
    normalised_source = os.path.normcase(source_root)
    identity["source_on_path"] = normalised_source in entries
    # The index is recorded for transparency; ``source_first`` is the gate and
    # means "no earlier entry could supply the package" (see
    # :func:`_import_shadowing`).
    identity["source_index"] = (entries.index(normalised_source)
                               if normalised_source in entries else None)
    verdict = _import_shadowing(entries, normalised_source)
    identity["source_first"] = verdict.wins
    # Reports written before this field existed used a *positional* reading
    # (index zero).  The field states which meaning a report used, so the
    # earlier reports are distinguishable rather than silently reinterpreted.
    # The value names the mechanism the verdict actually used - the standard
    # path-entry finder - because that is the claim this code can support;
    # ``source_first_certain`` then says whether every mechanism was inspected.
    identity["source_first_semantics"] = "standard-path-inspection"
    identity["source_first_certain"] = verdict.certain
    identity["source_shadowing"] = verdict.shadowing
    identity["source_scope_gaps"] = verdict.gaps
    for name in ("runner", "report", "hostload", "cli", "sanitize"):
        module = sys.modules.get(f"deskmate_formats.perf.{name}")
        identity["modules"][name] = getattr(module, "__file__", None)
    return identity


def _invocation() -> dict[str, Any]:
    """The command shape, with path-like arguments redacted."""
    argv = list(sys.argv)
    return {
        "program": Path(argv[0]).name if argv else "",
        "argument_count": max(0, len(argv) - 1),
        "arguments": redact_text(" ".join(argv)),
    }


def run_suite(
    suite: unittest.TestSuite,
    *,
    label: str = "",
    profile: str = "",
    trace_processes: bool = False,
    trace_git_commands: bool = False,
    sample_interval: float = 5.0,
    sample_tests: bool = False,
    verbosity: int = 1,
    stream=None,
    source_directory: Path | None = None,
    iteration: int = 0,
    progress: Path | None = None,
) -> RunResult:
    """Run ``suite`` under instrumentation and return a serializable result."""
    if not (isinstance(sample_interval, (int, float))
            and math.isfinite(float(sample_interval))
            and float(sample_interval) > 0):
        raise ValueError(
            f"sample_interval must be a positive finite number of seconds, not {sample_interval!r}"
        )
    if isinstance(iteration, int) and iteration < 0:
        raise ValueError(f"iteration must not be negative, not {iteration!r}")

    directory = Path(source_directory) if source_directory is not None else Path.cwd()
    discovered = suite.countTestCases()
    records: list[TestRecord] = []
    issues: list[dict[str, Any]] = []
    tracer = (SubprocessTracer(sample_commands=trace_git_commands)
              if (trace_processes or trace_git_commands) else None)
    timer = _FixtureTimer()
    stream = stream if stream is not None else sys.stderr

    progress_writer = _ProgressWriter(Path(progress)) if progress is not None else None

    class Result(_TimedResult):
        def __init__(self, result_stream, descriptions, result_verbosity):
            super().__init__(result_stream, descriptions, result_verbosity,
                             records=records, issues=issues, tracer=tracer,
                             sample_tests=sample_tests, iteration=iteration,
                             progress=progress_writer)
            # Fixture hooks reach the live result through the timer.
            timer._result = self

    runner = unittest.TextTestRunner(stream=stream, verbosity=verbosity, resultclass=Result)
    # Identity first: a checkout that is already unreadable must not be
    # attributed to whatever it says after the run.
    harness_start = time.perf_counter()
    harness_started = _utc_now()
    source_before = _source_revision(directory)
    pre_source_seconds = time.perf_counter() - harness_start
    package_start = time.perf_counter()
    package = _package_identity(directory)
    pre_package_seconds = time.perf_counter() - package_start
    started = _utc_now()
    clock = time.perf_counter()
    samples: list[HostSample] = []
    timeline: HostTimeline | None = None
    if tracer is not None:
        tracer.install()
    timer._progress = progress_writer
    timer.install()
    try:
        with HostTimeline(interval=sample_interval) as timeline:
            result = runner.run(suite)
            # The closing state is written inside the suite clock as well, so
            # the reported overhead covers every write this run made.
            if progress_writer is not None:
                progress_writer.finish(tests_run=result.testsRun,
                                       successful=result.wasSuccessful())
        # After ``__exit__``, which appends the closing sample; copying inside
        # the block loses the last interval, and on a short run that is the only
        # sample carrying a CPU delta.
        samples = list(timeline.samples)
    finally:
        timer.uninstall()
        if tracer is not None:
            tracer.uninstall()

    # The suite is over at this point.  Everything below describes provenance,
    # and a slow Git command there must not be reported as time the tests took.
    execution_seconds = time.perf_counter() - clock
    finished = _utc_now()
    post_start = time.perf_counter()
    source_after = _source_revision(directory)
    post_source_seconds = time.perf_counter() - post_start
    stable = bool(
        source_before["complete"]
        and source_after["complete"]
        and all(source_before[field] == source_after[field] for field in _IDENTITY_FIELDS)
    )
    if stable:
        source = dict(source_after, state="stable")
    else:
        # A half-known or moving identity must not be presented as a revision.
        source = {
            "revision": None,
            "branch": None,
            "dirty": None,
            "worktree_digest": None,
            "observed_utc": source_after["observed_utc"],
            "complete": False,
            "state": "changed" if source_before["complete"] and source_after["complete"] else "unknown",
            "failed_commands": list(source_before["failed_commands"])
            + list(source_after["failed_commands"]),
        }

    run = RunResult(
        records=records,
        samples=samples,
        suite_errors=issues,
        started_utc=started,
        finished_utc=finished,
        wall_seconds=execution_seconds,
        successful=result.wasSuccessful(),
        meta={
            "label": label,
            "profile": profile,
            "trace_processes": trace_processes,
            "trace_git_commands": trace_git_commands,
            "sample_interval": float(sample_interval),
            "sample_tests": sample_tests,
            "diagnostics": {
                "progress_file": progress is not None,
                "progress_file_iterations": 1 if progress_writer is not None else 0,
                # A run that was asked for no progress file wrote none, so its
                # progress cost is a measured zero rather than an unknown; the
                # counter exists for merges that include reports which cannot
                # say whether a progress file was written at all.
                "progress_overhead_seconds": (
                    round(progress_writer.overhead_seconds, 6)
                    if progress_writer is not None else 0.0
                ),
                "progress_states": (progress_writer.states
                                    if progress_writer is not None else []),
                "progress_overhead_unknown_iterations": 0,
                "boundary": "progress writes happen inside the suite wall clock "
                            "and before each test's own clock; the timed region "
                            "covers payload preparation (elapsed clock, redaction "
                            "of the identifier with its private roots, "
                            "truncation), JSON encoding, the temporary write and "
                            "the atomic replace, and its cost is summed into "
                            "progress_overhead_seconds",
            },
            "iteration": iteration,
            "iterations": 1,
            "discovered_tests": discovered,
            "executed_tests": len(records),
            "invocation": _invocation(),
            "timing": {
                "harness_started_utc": harness_started,
                "pre_source_seconds": round(pre_source_seconds, 6),
                "pre_package_seconds": round(pre_package_seconds, 6),
                "execution_seconds": round(execution_seconds, 6),
                "post_source_seconds": round(post_source_seconds, 6),
                "harness_seconds": round(time.perf_counter() - harness_start, 6),
                "execution_boundary": "instrumented test execution; source"
                                       " qualification before and after is excluded",
            },
            "source_before": source_before,
            "source_after": source_after,
            "source": source,
            "source_changed": not stable,
            "package": package,
            "host_sampling": (
                timeline.sampling_state() if timeline is not None else {
                    "interval": float(sample_interval),
                    "attempts": 0,
                    "failed": 0,
                    "error": "timeline not started",
                    "stopped_late": False,
                    "window_seconds": None,
                    "offsets_seconds": [],
                    "sample_costs_seconds": [],
                    "resolution_seconds": 0.0,
                    "window_source": "unknown",
                }
            ),
            "instrumentation": {
                "process_tracing": tracer is not None,
                "git_commands": bool(trace_git_commands),
                "per_test_host_sample": bool(sample_tests),
                # A ``subprocess.run`` produces one call event *and* one spawn
                # event, so these are separated rather than summed under a name
                # that would then overstate process launches.
                "spawn_events_observed": tracer.spawn_events if tracer is not None else 0,
                "run_events_observed": tracer.run_events if tracer is not None else 0,
                "events_observed": tracer.recorded if tracer is not None else 0,
                "hook_bookkeeping_seconds": (
                    round(tracer.bookkeeping_seconds, 6) if tracer is not None else None
                ),
                # Untraced iterations are unknown, not free; a merge adds these
                # up rather than inventing zeros.
                "hook_bookkeeping_unknown_iterations": (
                    0 if tracer is not None else 1
                ),
                "overhead_boundary": "a lower bound: the tracer's own recording cost, "
                                     "not the wrapper call or the retained events; "
                                     "total tracing overhead requires a matched "
                                     "uninstrumented control",
            },
        },
    )
    return run


def _coverage_of(sampling_meta: dict[str, Any], interval: float):
    """Judge one recorded sampling state, or ``None`` when it cannot be judged.

    A merged run records one timeline per iteration and no offset axis across
    them, so it is judged by composing the iterations rather than by reading a
    concatenated stream.  A timeline with no window was never closed, so no
    coverage claim is made rather than a zero-cost one being invented from a
    count.
    """
    from . import completeness

    parts = sampling_meta.get("iterations") or ()
    if parts:
        return completeness.assess_iterations(parts, interval_seconds=interval or None)
    if interval <= 0 or sampling_meta.get("window_seconds") is None:
        return None
    resolution = sampling_meta.get("resolution_seconds")
    return completeness.assess_coverage(
        interval_seconds=interval,
        offsets=sampling_meta.get("offsets_seconds") or (),
        window_seconds=sampling_meta.get("window_seconds"),
        resolution_seconds=(completeness.MONOTONIC_RESOLUTION_SECONDS
                            if resolution is None else float(resolution)),
        attempted=sampling_meta.get("attempts"),
        failed=sampling_meta.get("failed"),
        error=sampling_meta.get("error"),
        stop_timeout=bool(sampling_meta.get("stopped_late")),
        sample_costs=sampling_meta.get("sample_costs_seconds"),
        window_source=str(sampling_meta.get("window_source") or "measured-monotonic"),
    )


def iter_records(result: RunResult) -> Iterable[TestRecord]:
    return iter(result.records)


def python_identity() -> str:
    return f"{platform.python_implementation()} {platform.python_version()}"
