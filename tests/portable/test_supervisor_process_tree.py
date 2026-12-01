"""Owner death is not descendant death: bounded, read-only tree inspection.

These tests fence the observation contract, not one code path: the owner verdict
and the descendant verdict are independent, absence is only termination inside a
durable scope, and no enumeration limit may be reported as a complete scan.

The synthetic marker has a contract of its own: absent, partial, complete and
unobservable are four different answers, and only one of them is a publication.
"""

import ctypes
import os
from pathlib import Path
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import time
from unittest import mock
import unittest

from deskmate_formats.observer import process_health
from deskmate_formats.supervisor import process_tree

#: The synthetic owner: start one long-lived child, publish both PIDs, sleep.
#:
#: The payload is published atomically -- written into a pending file, closed,
#: then moved over the marker with :func:`os.replace`.  Directly opening the
#: marker and writing into it makes its appearance and its contents two events,
#: so a reader that polls on existence can land in between and read an empty
#: file; that is an intermittent ``ValueError`` on a busy host, not a property of
#: the observation code this module fences.  ``argv[3]`` widens the window
#: between creating the pending file and filling it, and is zero everywhere
#: except the marker regression below, which uses it to show the gap is not
#: observable.
#:
#: Both PIDs travel in that one payload, and for the same reason: the owner's so
#: the test can show the process it claimed is the process that ran the spawner,
#: and the child's so the walk can be required to find exactly that process.  Two
#: values in one replaced file are still one event, so no reader can see a
#: half-written marker, and a reader must never test existence and then read the
#: fields as two separate publications.
SPAWNER = (
    "import os, subprocess, sys, time\n"
    "child = subprocess.Popen([sys.argv[2], '-c', 'import time; time.sleep(30)'])\n"
    "pending = sys.argv[1] + '.pending'\n"
    "handle = open(pending, 'w', encoding='ascii')\n"
    "time.sleep(float(sys.argv[3]))\n"
    "handle.write('%d %d' % (os.getpid(), child.pid))\n"
    "handle.close()\n"
    "os.replace(pending, sys.argv[1])\n"
    "time.sleep(30)\n"
)

def _direct_interpreter():
    """The interpreter the fixture starts, which decides the topology it builds.

    A Windows virtual environment created without symlink support copies
    ``venvlauncher.exe`` to ``Scripts\\python.exe``.  Starting that path is not
    starting the interpreter that runs the code: the launcher starts the base
    executable one level down and holds it in a job object carrying both
    ``KILL_ON_JOB_CLOSE`` and ``SILENT_BREAKAWAY_OK``, so ending the launcher ends
    that level while what the level started survives, orphaned behind it (the
    measured chains and kernel flags are in the correction 001 record).  The base
    executable names the interpreter the environment was created from, so it adds
    no such level.

    The substitution is restricted to Windows deliberately.  It corrects one
    measured wrapper, it is not a general "prefer the base interpreter" rule:
    the extra level exists because a copy-mode environment cannot copy the real
    interpreter, and that is the only configuration in which it has been
    measured.  On POSIX the environment's ``bin/python`` is a symbolic link to
    the base executable, or a copy of the real binary, so executing either one is
    executing the interpreter itself -- no second level appears and
    ``sys.executable`` already names the process that runs the code.  Selecting
    ``sys._base_executable`` there would change which interpreter the fixtures
    run under without evidence that anything needed changing, which is why it is
    not done.

    Within Windows the fallback is deliberate: ``sys._base_executable`` is
    missing on interpreters older than 3.11, a recorded path can no longer
    exist, and outside a virtual environment it already equals
    ``sys.executable``.  In each of those cases the current interpreter is the
    honest answer, and only a path that is really on disk and really different
    is preferred.
    """
    if os.name != "nt":
        return sys.executable
    base = getattr(sys, "_base_executable", None)
    if base and base != sys.executable and os.path.exists(base):
        return base
    return sys.executable


#: The interpreter the fixture starts, which decides the topology it creates.
#:
#: This host cannot create symbolic links, so a campaign virtual environment is
#: built with copies and its ``Scripts\\python.exe`` is not the process that runs
#: the Python code: starting it adds an interpreter level, so a spawner's own
#: child ends up one level deeper than it does under a system interpreter (the
#: measured chains are in the optimization 002 report).  Killing the top of that
#: chain leaves the deeper members alive but unreachable from the recorded owner,
#: which is exactly the loss ``scope-loses-orphans`` describes; the fixture then
#: reported ``unknown`` -- correct for what it had built, but a topology it never
#: meant to build.  That is #215.  Naming the base interpreter here removes the
#: extra level instead of relaxing what the test proves: ``unknown`` is still
#: what production reports when it genuinely cannot observe a child, and the
#: Windows grandchild test below still fences that.
#:
#: The fixture does not merely assume the result: the spawner reports its own PID
#: and the PID of the child it started, the test requires the PID it claimed to be
#: the process that ran the spawner, and the walk must find exactly that child.
#: An extra level reappearing fails those assertions by name instead of being read
#: as a lossy scope.
FIXTURE_INTERPRETER = _direct_interpreter()

POSIX = unittest.skipIf(os.name == "nt", "POSIX session semantics")


ABSENT = "absent"
INACCESSIBLE = "inaccessible"
PARTIAL = "partial"
COMPLETE = "complete"

PRESENT = "present"


def read_once(path):
    """One read of the path, as ``(status, payload)``.

    ``PRESENT`` carries the text.  ``ABSENT`` carries nothing.  ``INACCESSIBLE``
    carries the ``PermissionError`` that refused the read.

    The third state is not a convenience.  On Windows an open for reading is
    refused with ``EACCES`` both when a file is briefly held against readers --
    by a scanner, or by the replacement this fixture publishes with, which needs
    delete access to the file being read -- and when it is denied permanently,
    by the file's own attributes or ACL or by a **directory** occupying the path.
    On the tested host those refusals reach the reader identically: each is
    ``PermissionError`` with ``errno`` 13, ``winerror`` ``None``, ``strerror``
    ``"Permission denied"`` and the path appended, because the CRT reports the
    sharing violation through ``errno`` alone (measured, see the campaign
    record).  That equality is an observation of this platform and is recorded
    as one; it is not a contract, because nothing here reads the refusals as
    different.  What separates them is whether the refusal survives the wait,
    which is :func:`await_marker`'s decision rather than this function's.

    A directory at the path is therefore not special-cased: Windows reports it
    as ``PermissionError``, so it reads as ``INACCESSIBLE`` here and stays
    visible as a raised refusal when the bound runs out instead of being
    silently classified.  On POSIX the same read raises ``IsADirectoryError``,
    which propagates like any other non-``EACCES`` error.

    Every other failure propagates untouched: a non-``EACCES`` ``OSError`` and
    every non-``OSError`` are the caller's problem and are never folded into a
    quieter state.  A missing file is absence.
    """
    try:
        return PRESENT, path.read_text(encoding="ascii")
    except FileNotFoundError:
        return ABSENT, ()
    except PermissionError as exc:
        return INACCESSIBLE, exc


def read_marker(path):
    """One read of the marker path, as ``(status, value)``.

    ``ABSENT`` means nothing is at the path.  ``PARTIAL`` means a file is there
    and does not yet hold two integers -- and that includes the empty file,
    which is the case worth naming: creation and completion are separate events,
    so an existing file with no payload is a publication that has started and
    not finished.  Reading it as absence is how a non-atomic writer can pass a
    check that believes it counts partial publications.  ``COMPLETE`` carries
    the ``(owner, child)`` pair, both values derived from this one read so a
    pair can never be assembled from two different publications.
    """
    status, payload = read_once(path)
    if status != PRESENT:
        return status, payload
    fields = tuple(payload.split())
    if len(fields) == 2 and all(field.isdigit() for field in fields):
        return COMPLETE, (int(fields[0]), int(fields[1]))
    return PARTIAL, fields


def await_marker(path, timeout=12.0):
    """Return the ``(owner, child)`` PIDs the spawner published, or ``None``.

    Existence is not completeness: a marker whose payload is not yet two integers
    is treated as not yet published rather than converted, so a writer that is
    descheduled mid-publication produces a wait instead of a ``ValueError``.
    The spawner's atomic replacement means a real marker is already complete;
    this loop is the second guard, and the bound is the fixture's original one
    (600 polls at 20 ms).  A partial publication is waited on -- not accepted,
    and not folded back into absence: the regression below is where the
    difference between those two is counted.

    A refused read is waited on for the same reason and under the same bound,
    and the wait is not allowed to convert it into anything: an unreadable
    marker is never ``COMPLETE``, never ``PARTIAL`` and never absence.  If the
    read that is still being refused is the last one the bound allows, the
    refusal is raised rather than returned, so a permanent denial stays exactly
    the error the operating system reported instead of becoming a timeout, an
    empty publication or a ``None``.  That is the whole discrimination between a
    transient sharing restriction and a permanent one -- absence of a second
    observation, not a second exception -- and it costs no extra time: the poll
    interval and the deadline are the fixture's original ones.
    """
    deadline = time.monotonic() + timeout
    refused = None
    while time.monotonic() < deadline:
        status, value = read_marker(path)
        if status == COMPLETE:
            return value
        # Only the most recent observation matters: a refusal that cleared and
        # a refusal that has not started are both nothing to report at the end.
        refused = value if status == INACCESSIBLE else None
        time.sleep(0.02)
    if refused is not None:
        raise refused
    return None


def await_pids(*paths, timeout=12.0):
    """Wait for several PID files written in place under one shared deadline.

    Returns ``(found, refused)``: one value per path in the order given, with
    ``None`` where the file was still not a PID when the shared bound ran out,
    and the first refusal still standing at that point, or ``None``.  These
    files are written in place rather than replaced, so a short or empty one is
    a publication that has started; it is waited on and never converted.  A
    refused read is waited on as :func:`await_marker` waits on it.

    A refusal belongs to the path that produced it.  Each path has its own
    slot, and it is cleared only by that path's own next non-refusal read, so a
    denial that outlasts the wait is reported whichever order the paths are
    given in.  One shared slot would let a sibling's absence overwrite it in the
    same polling cycle, which is a report that depends on argument order rather
    than on what the filesystem did.

    The shared deadline is the point.  Two sequential waits would each be
    allowed the whole bound, so a chain that never appeared would take twice as
    long to report, and the second wait would start with a budget the first had
    already spent.

    The refusal is returned rather than raised so the caller can register
    cleanup for whatever *did* arrive before it reports the failure: a member
    that was read is this fixture's process whether or not its sibling ever
    became readable, and it must not be left to expire behind a raise.
    """
    deadline = time.monotonic() + timeout
    found = [None] * len(paths)
    refused = [None] * len(paths)
    while time.monotonic() < deadline:
        pending = [index for index, value in enumerate(found) if value is None]
        if not pending:
            break
        for index in pending:
            status, payload = read_once(paths[index])
            if status == PRESENT and payload.strip().isdigit():
                found[index] = int(payload)
                refused[index] = None
            else:
                refused[index] = payload if status == INACCESSIBLE else None
        if any(value is None for value in found):
            time.sleep(0.02)
    # A path that never published keeps its slot; the first one still standing
    # in argument order is reported, so the choice does not depend on the
    # order the filesystem happened to answer in.
    return tuple(found), next((value for value in refused if value is not None), None)


class HeldFile:
    """One exclusive handle with a single owner, closed at most once.

    The regression that needs a real refusal has two parties that can end the
    hold: the releasing thread and the ``finally`` that must not leak a handle
    when an assertion fails first.  Both call :meth:`close`; the lock makes
    exactly one of them perform the close, so there is no double close and no
    window in which both believe the handle is theirs.  The event records that
    it happened, so the other party can wait for it instead of sleeping past it.
    """

    def __init__(self, kernel32, handle):
        self._kernel32 = kernel32
        self._handle = handle
        self._lock = threading.Lock()
        self.closed = threading.Event()

    def close(self):
        with self._lock:
            if self.closed.is_set():
                return
            self._kernel32.CloseHandle(self._handle)
            self.closed.set()


def hold_against_readers(path):
    """Hold ``path`` with no sharing, as a scanner or a replacement can.

    ``CreateFileW`` with ``dwShareMode = 0`` makes every other open fail with
    ``ERROR_SHARING_VIOLATION``, which the CRT reports as ``EACCES``: the exact
    ``PermissionError`` the fixture has to survive.  Nothing portable can create
    that state, so only the Windows tests use this.

    Returns a :class:`HeldFile`, which owns the handle: ``close()`` may be
    called by the releasing thread and by the test's ``finally`` alike, and
    exactly one of them closes it.
    """
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32,
                                     ctypes.c_uint32, ctypes.c_void_p,
                                     ctypes.c_uint32, ctypes.c_uint32,
                                     ctypes.c_void_p]
    kernel32.CreateFileW.restype = ctypes.c_void_p
    kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
    kernel32.CloseHandle.restype = ctypes.c_int
    handle = kernel32.CreateFileW(str(path), 0x80000000, 0, None, 3, 0x80, None)
    if handle is None or handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    return HeldFile(kernel32, handle)


def kill(pid):
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/PID", str(pid)],
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=30)
        return
    try:
        os.kill(pid, signal.SIGKILL)
    except OSError:
        pass


class ProcessTreeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))

    def spawn(self, published_after=0.0):
        """Start the synthetic owner and wait, within a bound, for both PIDs.

        ``published_after`` delays the spawner's write into the pending file; it
        is zero for every test except the marker regression.  The owner's PID is
        published alongside the child's so the process this test claimed can be
        shown to be the process that ran the spawner; without that, a launcher in
        between would leave the claim describing something else (#215) while the
        fixture still looked healthy.
        """
        marker = self.root / "spawned"
        kwargs = {} if os.name == "nt" else {"start_new_session": True}
        process = subprocess.Popen([FIXTURE_INTERPRETER, "-I", "-c", SPAWNER,
                                    str(marker), FIXTURE_INTERPRETER,
                                    str(published_after)], **kwargs)
        # The spawner is ours and sleeps 30 s, so its number is worth ending only
        # while the creation stamp still names the process just started.  That
        # stamp is taken here, the only point at which that is known; the read
        # and a later kill are not one atomic step (see clean_member).
        self.addCleanup(self.clean_member, process.pid,
                        process_health.process_health_identity(process.pid))
        published = await_marker(marker)
        self.assertIsNotNone(published,
                             "the synthetic spawner never published both PIDs")
        running, child = published
        identity = process_health.process_health_identity(child)
        self.addCleanup(self.clean_member, child, identity)
        self.assertEqual(running, process.pid,
                         "the spawned process must be the one running the spawner")
        claim = process_tree.tree_claim(process.pid)
        self.assertIsNotNone(claim)
        self.addCleanup(self.clean_tree, claim)
        return process, claim, child

    def clean_tree(self, claim):
        """Fixture cleanup only, not the production path.

        This test created the tree and has not reaped the member below, so it may
        end what it made. Production termination goes through
        ``process_control``, which grants no authority over a Windows parent
        chain precisely because that chain can name an unrelated process.
        """
        for _ in range(5):
            scan = process_tree.live_pids(claim)
            for pid in scan.pids:
                kill(pid)
            if not scan.pids:
                return
            time.sleep(0.1)

    def clean_member(self, pid, identity):
        """End one member this fixture started, and only while it is still that one.

        The recorded number may carry a different instance by the time cleanup
        runs, so the creation stamp taken while the process was known to be ours
        decides.  A mismatched or unreadable stamp is left alone: every synthetic
        member sleeps only long enough to expire by itself, which is not worth a
        stranger's process.

        This is identity *checking*, not race-free termination.  Nothing in the
        portable interface kills a number only if it still names a given
        instance, so the instance can in principle be replaced between
        ``verify_process`` and ``kill``.  Closing that window needs a handle
        retained from creation -- ``OpenProcess`` and then ``TerminateProcess``
        on Windows, ``pidfd_send_signal`` on Linux -- and this fixture starts its
        members with ``Popen`` and does not take a platform dependency to hold
        one.  What the stamp changes is the size of the exposure: instead of
        killing whatever wears the number for as long as the test ran, the
        fixture kills only a process that still matches, within two adjacent
        calls.
        """
        if identity is not None and process_health.verify_process(pid, identity) == "alive":
            kill(pid)

    def test_an_owner_that_exited_still_reports_a_living_descendant(self):
        """Topology: the owner has one direct child, and it outlives the owner.

        The child is started with :data:`FIXTURE_INTERPRETER`, so no extra interpreter level
        sits between the owner and it (see that constant's note).  Both premises
        are asserted first: the PID this test claimed is the process that ran the
        spawner, and exactly the child that spawner recorded is reachable from
        it.  Everything after the kill then rests on the same topology, so a
        survivor that the walk cannot reach can only come from the observation
        code, not from a fixture that built a chain it never meant to build.
        """
        process, claim, child = self.spawn()
        self.assertEqual(process_tree.live_pids(claim).pids, (child,),
                         "the owner must have exactly one reachable direct child")
        self.assertEqual(process_tree.tree_state(claim)["descendants"], "alive")
        self.assertEqual(process_tree.tree_state(claim)["owner"], "alive")
        self.assertFalse(process_tree.stopped(claim))
        kill(process.pid)
        process.wait(timeout=30)
        for _ in range(100):
            state = process_tree.tree_state(claim)
            if state["owner"] in process_tree.OWNER_GONE:
                break
            time.sleep(0.02)
        state = process_tree.tree_state(claim)
        self.assertIn(state["owner"], process_tree.OWNER_GONE)
        # The whole point: a dead owner says nothing about what it started.
        self.assertEqual(state["descendants"], "alive")
        self.assertEqual(process_tree.live_pids(claim).pids, (child,))
        self.assertFalse(process_tree.stopped(claim))
        self.clean_tree(claim)
        if claim["scope"] in process_tree.DURABLE_SCOPES:
            self.assertTrue(process_tree.stopped(claim))
        else:
            self.assertEqual(process_tree.live_pids(claim).pids, ())

    def test_a_living_owner_is_never_read_as_stopped(self):
        """The fixture still notices an owner left running.

        The previous test kills the owner, so its ``alive`` descendants could in
        principle come from a fixture that never observed a live owner at all.
        This one leaves the owner running and requires the owner verdict to be
        ``alive`` with ``stopped()`` false, which is the outcome the kill in the
        other test changes.
        """
        process, claim, child = self.spawn()
        self.assertEqual(process_health.process_status(process.pid), "alive")
        state = process_tree.tree_state(claim)
        self.assertEqual(state["owner"], "alive")
        self.assertEqual(state["descendants"], "alive")
        self.assertEqual(process_tree.live_pids(claim).pids, (child,))
        self.assertFalse(process_tree.stopped(claim))

    def test_a_descheduled_spawner_publishes_no_partial_marker(self):
        """Existence must not be read as completeness.

        The spawner holds an empty pending file for ``published_after`` seconds
        before writing both PIDs and replacing the marker -- the window a reader
        polling on the marker's existence used to fall into.  The marker path
        must be absent for that whole window and hold both complete values
        afterwards, and the owner value it carries must be the process this test
        started while the child it carries is the live process the walk finds,
        rather than a half-written file.

        An existing empty marker is a partial publication, not absence, and the
        poll below counts it: the two were once conflated here, so a non-atomic
        writer that created the marker before filling it satisfied the
        "no partial marker" assertion while producing exactly one.  The two-PID
        payload widens the same window -- a writer that emits the owner before
        the child leaves a readable single value -- and both shapes are counted
        against the same assertion, so the regression bites on either.
        """
        marker = self.root / "spawned"
        pending = self.root / "spawned.pending"
        kwargs = {} if os.name == "nt" else {"start_new_session": True}
        process = subprocess.Popen([FIXTURE_INTERPRETER, "-I", "-c", SPAWNER,
                                    str(marker), FIXTURE_INTERPRETER, "0.4"], **kwargs)
        self.addCleanup(self.clean_member, process.pid,
                        process_health.process_health_identity(process.pid))
        partial, refused, published = [], 0, None
        deadline = time.monotonic() + 12.0
        while time.monotonic() < deadline:
            status, value = read_marker(marker)
            if status == COMPLETE:
                published = value
                break
            if status == PARTIAL:
                partial.append(value)
            elif status == INACCESSIBLE:
                # A refused read observed nothing either way, so it belongs in
                # neither bucket: counting it as absence is the conflation this
                # regression exists to forbid, and counting it as a partial
                # publication would report a writer defect that was not seen.
                refused += 1
            time.sleep(0.02)
        self.assertEqual(partial, [],
                         "a partial marker was visible to a reader "
                         f"({refused} of its polls were refused outright)")
        self.assertIsNotNone(published,
                             "the descheduled spawner never published both PIDs")
        owner, child = published
        self.assertEqual(owner, process.pid,
                         "the spawned process must be the one running the spawner")
        self.assertFalse(pending.exists(), "the pending file is replaced, not left behind")
        identity = process_health.process_health_identity(child)
        self.addCleanup(self.clean_member, child, identity)
        self.assertEqual(process_health.process_status(child), "alive")
        claim = process_tree.tree_claim(process.pid)
        self.assertIsNotNone(claim)
        self.addCleanup(self.clean_tree, claim)
        self.assertEqual(process_tree.live_pids(claim).pids, (child,))

    def test_a_stopped_tree_reports_no_descendants(self):
        """The owner's absence and the tree's emptiness are separate questions.

        A complete scan of the recorded session that finds no live member is
        positive evidence of termination, so the descendant verdict is
        ``stopped`` even though the owner itself is ``not-found``. Deriving the
        descendant verdict from the owner verdict would report ``not-found``
        here and refuse every honest reclamation after a clean exit.
        """
        process = subprocess.Popen([sys.executable, "-I", "-c", "import time; time.sleep(0.2)"],
                                   **({} if os.name == "nt" else {"start_new_session": True}))
        claim = process_tree.tree_claim(process.pid)
        self.assertIsNotNone(claim)
        process.wait(timeout=30)
        for _ in range(100):
            if process_tree.stopped(claim):
                break
            time.sleep(0.02)
        state = process_tree.tree_state(claim)
        self.assertIn(state["owner"], process_tree.OWNER_GONE)
        if state["scope"] in process_tree.DURABLE_SCOPES:
            # A session cannot lose a member to reparenting, so no member found
            # after a complete walk is positive evidence of termination.
            self.assertEqual(state["descendants"], "stopped")
            self.assertEqual(state["live"], 0)
            self.assertEqual(state["enumeration"], "complete")
            self.assertTrue(process_tree.stopped(claim))
        else:
            # A Windows parent chain loses a grandchild as soon as the parent
            # between them exits, so it never proves absence.
            self.assertEqual(state["descendants"], "unknown")
            self.assertIsNone(state["live"])
            self.assertIn(state["reason"], ("scope-loses-orphans",
                                             "unverified-child-identities"))
            self.assertFalse(process_tree.stopped(claim))

    def test_owner_absence_is_not_propagated_to_the_tree(self):
        """The reported conflation, pinned independently of the host scope."""
        clean = process_tree.Scan((), True, "complete", "session", "session-scan-complete")
        claim = {"pid": 1, "identity": "linux-x-1", "session": 1, "scope": "session"}
        with mock.patch.object(process_tree, "verify_process", return_value="not-found"), \
                mock.patch.object(process_tree, "_scan", return_value=clean):
            state = process_tree.tree_state(claim)
            self.assertEqual((state["owner"], state["descendants"], state["live"]),
                             ("not-found", "stopped", 0))
            self.assertTrue(process_tree.stopped(claim))
        # The same clean tree with a live owner is still not a stopped tree.
        with mock.patch.object(process_tree, "verify_process", return_value="alive"), \
                mock.patch.object(process_tree, "_scan", return_value=clean):
            state = process_tree.tree_state(claim)
        self.assertEqual(state["descendants"], "stopped")
        self.assertFalse(process_tree.stopped(claim))

    @unittest.skipIf(os.name != "nt", "only a parent chain can lose an intermediate")
    def test_a_grandchild_behind_a_dead_parent_is_not_proof_of_absence(self):
        """Windows: one exit between the owner and a grandchild hides it.

        The chain is walked from the owner's identifier, so a descendant whose
        own parent has exited is simply not in the map. The verdict must be
        ``unknown``: reporting ``stopped`` here would authorise reclamation over
        a live process.
        """
        owner_script = (
            "import subprocess, sys, time\n"
            "subprocess.Popen([sys.executable, '-I', sys.argv[1], sys.argv[2], "
            "sys.argv[3], sys.argv[4]])\n"
            "time.sleep(60)\n")
        middle_script = (
            "import os, subprocess, sys, time\n"
            "subprocess.Popen([sys.executable, '-I', sys.argv[1], sys.argv[2]])\n"
            "open(sys.argv[3], 'w').write(str(os.getpid()))\n"
            "time.sleep(60)\n")
        leaf_script = ("import os, sys, time\n"
                       "open(sys.argv[1], 'w').write(str(os.getpid()))\n"
                       "time.sleep(60)\n")
        paths = {}
        for name, source in (("owner", owner_script), ("middle", middle_script),
                             ("leaf", leaf_script)):
            paths[name] = self.root / f"{name}.py"
            paths[name].write_text(source, encoding="utf-8")
        leaf_pid, middle_pid = self.root / "leaf.pid", self.root / "middle.pid"
        owner = subprocess.Popen(
            [sys.executable, "-I", "-c", owner_script, str(paths["middle"]),
             str(paths["leaf"]), str(leaf_pid), str(middle_pid)],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.addCleanup(self.clean_member, owner.pid,
                        process_health.process_health_identity(owner.pid))
        claim = process_tree.tree_claim(owner.pid)
        self.assertIsNotNone(claim)
        # One shared bound for both files.  Two sequential waits would each be
        # allowed the whole of it, so a chain that never appeared would take
        # twice as long to report, and the second wait would start with a budget
        # the first had already spent.
        pids, refused = await_pids(leaf_pid, middle_pid)
        # Register each member the moment its identity is known -- before any
        # assertion can fail and before a standing refusal is reported.  The
        # shared wait can return one PID and run out on the other; the one that
        # arrived is still this fixture's process and must not be left to expire
        # because its sibling stayed unreadable.
        for pid in pids:
            if pid is not None:
                self.addCleanup(self.clean_member, pid,
                                process_health.process_health_identity(pid))
        if refused is not None:
            raise refused
        leaf, middle = pids
        self.assertIsNotNone(leaf, "the synthetic chain never reported its leaf")
        self.assertIsNotNone(middle, "the synthetic chain never reported its middle")
        self.assertEqual(process_tree.tree_state(claim)["descendants"], "alive")
        # This kill is the test's own act, not cleanup: it removes the level
        # that hides the leaf.  Checking that the number is still alive narrows
        # the reuse window; it cannot close it (see clean_member).
        self.assertEqual(process_health.process_status(middle), "alive",
                         "the intermediate parent is the process just waited for")
        kill(middle)
        for _ in range(250):
            if process_health.process_status(middle) in ("stopped", "not-found"):
                break
            time.sleep(0.02)
        self.assertIn(process_health.process_status(middle), ("stopped", "not-found"),
                      "the intermediate parent never exited")
        # The grandchild is still running, and the walk cannot reach it: its own
        # parent is gone, so nothing in the snapshot carries the owner as parent.
        self.assertEqual(process_health.process_status(leaf), "alive")
        scan = process_tree.live_pids(claim)
        self.assertNotIn(leaf, scan.pids,
                         "a grandchild behind a dead parent must stay out of reach")
        state = process_tree.tree_state(claim)
        self.assertNotEqual(state["descendants"], "stopped")
        self.assertFalse(process_tree.stopped(claim))

    def test_an_unknown_claim_is_never_read_as_stopped(self):
        for value in (None, {}, {"pid": 0}, {"pid": "1"}, {"pid": 4, "scope": "unclaimed"}):
            with self.subTest(value=value):
                state = process_tree.tree_state(value)
                self.assertEqual(state["descendants"], "unknown")
                self.assertIsNone(state["live"])
                self.assertFalse(process_tree.stopped(value))
                scan = process_tree.live_pids(value)
                self.assertEqual(scan.pids, ())
                self.assertFalse(scan.complete)

    def test_claim_scope_says_whether_descendants_can_be_proven(self):
        claim = process_tree.tree_claim(os.getpid())
        self.assertIsNotNone(claim)
        if os.name == "nt":
            self.assertEqual(claim["scope"], "parent-chain")
            self.assertNotIn("session", claim)
        else:
            self.assertEqual(claim["scope"],
                             "session" if os.getsid(0) == os.getpid() else "process")
            if claim["scope"] == "session":
                self.assertEqual(claim["session"], os.getpid())
                self.assertTrue(claim["boot"])

    @POSIX
    def test_a_scope_that_cannot_be_proven_never_reports_stopped(self):
        """A non-leader's parent chain loses orphans, so it can only assert life."""
        process = subprocess.Popen([sys.executable, "-I", "-c", "import time; time.sleep(2)"])
        self.addCleanup(kill, process.pid)
        claim = process_tree.tree_claim(process.pid)
        self.assertIsNotNone(claim)
        self.assertEqual(claim["scope"], "process")
        process.wait(timeout=30)
        state = process_tree.tree_state(claim)
        self.assertEqual(state["owner"], "not-found")
        self.assertEqual(state["descendants"], "unknown")
        self.assertEqual(state["enumeration"], "incomplete")
        self.assertIsNone(state["live"])
        self.assertFalse(process_tree.stopped(claim))

    @POSIX
    def test_an_observation_bound_to_another_boot_is_not_evidence(self):
        """Start times are boot-relative; comparing across a reboot is unsound."""
        _, claim, _ = self.spawn()
        self.assertEqual(claim["scope"], "session")
        stale = dict(claim, boot="00000000-0000-0000-0000-000000000000")
        state = process_tree.tree_state(stale)
        self.assertEqual(state["enumeration"], "unavailable")
        self.assertEqual(state["reason"], "boot-changed")
        self.assertEqual(state["descendants"], "unknown")
        self.assertIsNone(state["live"])
        self.assertFalse(process_tree.stopped(stale))
        # The identity itself carries the same binding, so a recorded lease
        # inherits the guard without an extra field.
        self.assertEqual(process_health.identity_boot(claim["identity"]), claim["boot"])

    def test_enumeration_limits_are_never_reported_as_complete(self):
        _, claim, _ = self.spawn()
        with mock.patch.object(process_tree, "MAX_PROCESSES", 1):
            state = process_tree.tree_state(claim)
        self.assertEqual(state["enumeration"], "truncated")
        # A cut-short walk may still have seen a member; what it may never do is
        # conclude that the tree is empty.
        self.assertNotEqual(state["descendants"], "stopped")
        self.assertFalse(process_tree.stopped(claim))

    def test_live_pids_separates_findings_from_the_absence_of_findings(self):
        process, claim, _ = self.spawn()
        scan = process_tree.live_pids(claim)
        self.assertTrue(scan.pids)
        self.assertNotIn(process.pid, scan.pids)
        # Findings are reported for any scope; only a durable scope may also
        # claim that their absence means the tree is empty.
        self.assertEqual(scan.complete, claim["scope"] in process_tree.DURABLE_SCOPES)
        self.clean_tree(claim)
        scan = process_tree.live_pids(claim)
        self.assertEqual(scan.pids, ())
        self.assertEqual(scan.complete, claim["scope"] in process_tree.DURABLE_SCOPES)


class MarkerAvailabilityTests(unittest.TestCase):
    """What a poll may answer: absent, partial, complete, or unobservable.

    A refusal has to be its own answer rather than an error escaping the reader.
    The hosted Windows failure was a ``PermissionError`` from a read of this
    marker; the fixture's own read and its own replacement reproduce that
    exception, and **what held the file on that runner remains unresolved** --
    reproducing the mechanism is not identifying the holder (the campaign record
    says so in as many words).  A permanent denial reaches the reader the same
    way on the tested host, so the answers differ only in what happens next: the
    refusal that clears publishes the pair within the existing bound, and the
    refusal that does not is raised instead of being converted into ``None``,
    absence or a value.
    """

    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))

    def test_a_refused_read_is_its_own_state_and_is_waited_for(self):
        """Portable: a refusal that clears yields the pair, and nothing earlier.

        The refusal is injected rather than provoked so this half of the contract
        runs on every platform; the Windows test below provokes the real one.
        Against the pre-correction fixture this test errors instead of passing:
        ``PermissionError`` escaped the poll, which is exactly what the hosted
        Windows job reported.
        """
        marker = self.root / "spawned"
        marker.write_text("1234 5678", encoding="ascii")
        original = Path.read_text
        refusals = 2

        def refuse_twice(path, *args, **kwargs):
            nonlocal refusals
            if path == marker and refusals:
                refusals -= 1
                raise PermissionError(13, "Permission denied", str(path))
            return original(path, *args, **kwargs)

        with mock.patch.object(Path, "read_text", refuse_twice):
            status, value = read_marker(marker)
            self.assertEqual(status, INACCESSIBLE)
            self.assertIsInstance(value, PermissionError)
            self.assertNotIn(status, (ABSENT, PARTIAL, COMPLETE))
            self.assertEqual(await_marker(marker, timeout=5.0), (1234, 5678))

    def test_a_refusal_that_persists_is_raised_not_converted(self):
        """Portable: a denial that outlives the wait stays the error it was.

        The short bound is deliberate: this test is about what happens when the
        refusal outlives the wait, not about how long the wait is.
        """
        marker = self.root / "spawned"
        marker.write_text("1234 5678", encoding="ascii")
        denied = PermissionError(13, "Permission denied", str(marker))
        with mock.patch.object(Path, "read_text", side_effect=denied):
            with self.assertRaises(PermissionError) as raised:
                await_marker(marker, timeout=0.4)
        self.assertIs(raised.exception, denied,
                      "a refusal must surface as itself, not as a substitute")

    @unittest.skipIf(os.name != "nt", "only Windows refuses an open that shares nothing")
    def test_a_sharing_refusal_and_a_permanent_denial_differ_only_in_outcome(self):
        """Windows: the two real refusals, separated by outcome and not by fields.

        Both controls are operating-system refusals on files this test created:
        ``hold_against_readers`` provokes the sharing violation the hosted
        failure was, and a directory at the marker path provokes a permanent
        denial.  On this host the two arrive with identical fields -- same type,
        ``errno`` 13, no ``winerror`` -- and that equality is recorded in the
        campaign record as a measured observation of the tested environment.  It
        is deliberately **not** asserted here: a future Windows or CPython that
        reports the two differently would not make this fixture wrong, because
        the fixture never depends on telling them apart.  What it depends on is
        that each arrives as ``PermissionError`` and that behaviour separates
        them, which is what the assertions below fence: the refusal that clears
        publishes a complete pair, and the one that does not stays an error.

        The release is coordinated, not timed.  The releasing thread closes the
        handle only after the wait has itself observed a refusal, so the release
        lands inside the wait rather than at a guessed moment, and the handle has
        one owner that closes it at most once, so no failure path can close it
        twice or leave the thread running.
        """
        published = self.root / "spawned"
        published.write_text("1234 5678", encoding="ascii")

        # The permanent denial needs no coordination: nothing makes a directory
        # become readable, so the refusal is observed directly and then required
        # to survive its own short wait.
        denied = self.root / "denied"
        denied.mkdir()
        permanent = read_marker(denied)
        self.assertEqual(permanent[0], INACCESSIBLE)
        self.assertIsInstance(permanent[1], PermissionError)
        with self.assertRaises(PermissionError):
            await_marker(denied, timeout=0.4)

        observed = threading.Event()
        original = read_marker
        held = hold_against_readers(published)

        def note_refusal(path):
            """The real reader, plus the signal that a refusal was seen."""
            status, value = original(path)
            if status == INACCESSIBLE:
                observed.set()
            return status, value

        def release_once_refused():
            observed.wait(12.0)
            held.close()

        releaser = threading.Thread(target=release_once_refused,
                                    name="marker-releaser")
        try:
            with mock.patch.object(sys.modules[__name__], "read_marker", note_refusal):
                transient = read_marker(published)
                self.assertEqual(transient[0], INACCESSIBLE)
                self.assertIsInstance(transient[1], PermissionError)
                # The signal recorded above is this test's own observation; it
                # must come from the wait, so it is cleared before the thread is
                # allowed to look for it.
                observed.clear()
                releaser.start()
                self.assertEqual(await_marker(published, timeout=12.0), (1234, 5678))
        finally:
            # Idempotent by construction: whichever party gets the lock first
            # performs the one close, and the other returns without touching it.
            held.close()
            observed.set()
            if releaser.ident is not None:
                releaser.join(timeout=15.0)
                self.assertFalse(releaser.is_alive(),
                                 "the releasing thread never finished")
        self.assertTrue(held.closed.is_set(), "the handle was never released")
        self.assertEqual(read_marker(published), (COMPLETE, (1234, 5678)))


    def test_a_denial_on_one_path_is_not_cleared_by_absence_on_another(self):
        """Portable: refusals are tracked per path, not per polling cycle.

        One shared slot for "the refusal" let a sibling's `ABSENT` observation
        overwrite this path's denial in the same cycle, so whether a persistent
        denial was reported at all depended on the order the paths were given
        in.  Both orders are exercised because only one of them overwrote it:
        with the denied path read last the shared slot still held the refusal,
        which is why a single-order test would have passed against the defect.

        The injected refusal is the real exception the reader produces, and it
        is the same object on every poll, so a report of it can be told apart
        from a substitute by identity.
        """
        denied = self.root / "denied"
        absent = self.root / "absent"          # never created
        refusal = PermissionError(13, "Permission denied", str(denied))
        original = Path.read_text

        def deny(path, *args, **kwargs):
            if path == denied:
                raise refusal
            return original(path, *args, **kwargs)

        with mock.patch.object(Path, "read_text", deny):
            for order in ((denied, absent), (absent, denied)):
                with self.subTest(order=[path.name for path in order]):
                    found, standing = await_pids(*order, timeout=0.4)
                    self.assertEqual(found, (None, None),
                                     "neither path published a PID")
                    self.assertIs(standing, refusal,
                                  "a denial that outlasted the wait must be "
                                  "reported, not cleared by a sibling")


class IdentityStampTests(unittest.TestCase):
    """The identity encodes a creation stamp; reuse checks depend on it."""

    def test_only_recorded_forms_parse(self):
        self.assertEqual(process_health.start_stamp("linux-abc-4096"), 4096)
        self.assertEqual(process_health.start_stamp("win-1f4"), 0x1F4)
        for value in (None, 4, "", "linux-abc", "win-", "linux-abc-xyz", "other-1"):
            with self.subTest(value=value):
                self.assertIsNone(process_health.start_stamp(value))

    def test_the_boot_binding_survives_in_a_linux_identity(self):
        self.assertEqual(process_health.identity_boot("linux-abc-4096"), "abc")
        self.assertIsNone(process_health.identity_boot("win-1f4"))
        self.assertIsNone(process_health.identity_boot(None))
