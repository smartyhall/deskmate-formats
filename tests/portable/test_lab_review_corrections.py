"""Regression tests for the independent review of qualification 001.

Each test here corresponds to a blocking finding in the review of PR #269. The
mutation controls matter as much as the assertions: a launch that *should* be
refused is only meaningful if the test can tell a refusal from a silent success,
so the negative controls open the same code path with the correct identifiers and
assert that no socket mutation or process signal happened.
"""

import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from deskmate_formats.lab import launch, resources
from deskmate_formats.observer._private_storage import private_file

ALPHA = "alpha"
BETA = "beta"
ALPHA_TOKEN = "a" * 40
BETA_TOKEN = "b" * 40


def tree(owner="stopped", descendants="stopped"):
    return lambda claim: {"owner": owner, "descendants": descendants,
                          "scope": "session", "enumeration": "complete"}


def probe(statuses=None, default="alive"):
    statuses = statuses or {}
    return lambda pid, identity: statuses.get(pid, default)


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


class Base(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.directory = self.root / "registry"
        self.machine = self.root / "machine-a"
        self.machine.mkdir()
        (self.machine / "86box.cfg").write_text("[Machine]\nmem_size = 4096\n")
        self.evidence = self.root / "evidence"
        self.token_file = self.root / "token"
        self.token_file.write_text(ALPHA_TOKEN, encoding="utf-8")
        self._evidence_serial = 0
        with resources.open_registry(self.directory, create=True) as registry:
            for campaign, owner, provider, branch in (
                    (ALPHA, "Campaign A", "freebuff", "freebuff/alpha"),
                    (BETA, "Campaign B", "codex", "codex/beta")):
                registry.register_campaign(campaign, owner=owner, provider=provider,
                                           branch=branch, worktree=str(self.root / campaign),
                                           purpose="review correction")
            self.alpha = registry.register_controller(ALPHA, label="a", token=ALPHA_TOKEN).id
            self.beta = registry.register_controller(BETA, label="b", token=BETA_TOKEN).id

    def registry(self):
        return resources.open_registry(self.directory)

    def reserve_instances(self, *, campaign=ALPHA, controller=None, token=None,
                          machines=None, ports=None, evidence=None):
        controller = controller or (self.alpha if campaign == ALPHA else self.beta)
        token = token or (ALPHA_TOKEN if campaign == ALPHA else BETA_TOKEN)
        machines = machines or [self.machine]
        ports = ports or [8761]
        self._evidence_serial += 1
        # A distinct evidence destination per reservation: two reservations may not
        # write one campaign's evidence directory at the same time.
        target = Path(evidence) if evidence is not None else (
            self.evidence / f"r{self._evidence_serial}")
        specs = []
        for index, machine in enumerate(machines):
            specs.append({"name": f"i{index}", "machine": str(machine),
                          "port": ports[index], "evidence": str(target)})
        with self.registry() as registry:
            return registry.reserve(campaign, controller, token, kind="instances",
                                    instances=specs, purpose="review correction")

    def state(self, reservation, name="i0"):
        with self.registry() as registry:
            return registry.instance_status(reservation.id, name)

    def start_sleeping_process(self):
        process = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        self.addCleanup(process.kill)
        for _ in range(100):
            if process.poll() is None:
                return process
            time.sleep(0.01)
        self.skipTest("could not start a synthetic process")


class AbandonedProcessTests(Base):
    """Finding 1: a failed launch must not abandon a live emulator."""

    def attempt(self, command):
        """The attempt identity the controller minted and the launcher records."""
        def argument(name):
            # The controller passes the ticket as one --name=value argument so a
            # token beginning with '-' cannot be parsed as an option.
            prefix = name + "="
            for item in command:
                if item.startswith(prefix):
                    return item[len(prefix):]
            return command[command.index(name) + 1]
        return {"lab_reservation": argument("--lab-reservation"),
                "lab_instance": argument("--lab-instance"),
                "lab_ticket_sha256": hashlib.sha256(
                    argument("--lab-ticket").encode("utf-8")).hexdigest(),
                "port": int(argument("--port"))}

    def stub_launcher(self, *, pid=None, identity="stamp", returncode=0, publish="receipt",
                      overrides=None):
        """Answer like the real launcher.

        ``publish`` is what the launcher leaves at ``--receipt``: ``receipt`` (a spawn
        record naming a PID), ``refusal`` (positive evidence that it refused before
        Popen), ``none`` (nothing, as when the write was interrupted) or ``corrupt``
        (a truncated write). ``overrides`` rewrites receipt fields, so a test can
        present a record that belongs to another attempt.
        """
        def run(command, **unused):
            record = self.attempt(command)
            if publish == "receipt":
                record.update(pid=os.getpid() if pid is None else pid, state="ready")
                if identity is not None:
                    record["process_identity"] = identity
            elif publish == "refusal":
                record.update(state="refused-before-spawn",
                              error="ValueError: clone the sealed baseline")
            target = Path(command[command.index("--receipt") + 1])
            if publish == "corrupt":
                target.write_text('{"state": "refused-before-spawn"', encoding="utf-8")
            elif publish != "none":
                target.write_text(json.dumps({**record, **(overrides or {})}), encoding="utf-8")
            return subprocess.CompletedProcess(command, returncode, "", "86Box launch: boom")
        return run

    def test_readiness_failure_keeps_a_live_process_and_its_resources(self):
        reservation = self.reserve_instances()
        process = self.start_sleeping_process()
        from deskmate_formats.observer.process_health import process_health_identity
        identity = process_health_identity(process.pid)
        self.assertIsNotNone(identity)
        with mock.patch.object(launch.subprocess, "run",
                               self.stub_launcher(pid=process.pid, identity=identity,
                                                  returncode=2)):
            with self.assertRaises(launch.LaunchError):
                launch.launch(self.directory, campaign=ALPHA, controller=self.alpha,
                              token_file=self.token_file, reservation=reservation.id,
                              instance="i0")
        status = self.state(reservation)
        # Not ``failed``: an emulator is running, and the registry knows which one.
        self.assertEqual(status["state"], "uncertain")
        self.assertEqual(status["pid"], process.pid)
        self.assertEqual(status["process_identity"], identity)
        with self.registry() as registry:
            self.assertEqual(registry.allocations()["active_instances"], 1)
            with self.assertRaises(resources.ResourceError):
                registry.release(reservation.id, campaign=ALPHA, controller=self.alpha,
                                 token=ALPHA_TOKEN, reason="must refuse")
        process.kill()
        process.wait(timeout=10)
        with self.registry() as registry:
            released = registry.release(reservation.id, campaign=ALPHA,
                                        controller=self.alpha, token=ALPHA_TOKEN,
                                        reason="verified stopped")
        # machine, config, token, port, evidence and the shared host participation.
        self.assertEqual(len(released["resources"]), 6)

    def test_subprocess_timeout_records_uncertainty_not_failure(self):
        reservation = self.reserve_instances()
        def timeout(command, **unused):
            raise subprocess.TimeoutExpired(command, 1)
        with mock.patch.object(launch.subprocess, "run", timeout):
            with self.assertRaises(launch.LaunchError):
                launch.launch(self.directory, campaign=ALPHA, controller=self.alpha,
                              token_file=self.token_file, reservation=reservation.id,
                              instance="i0")
        self.assertEqual(self.state(reservation)["state"], "uncertain")
        with self.registry() as registry:
            with self.assertRaises(resources.ResourceError):
                registry.release(reservation.id, campaign=ALPHA, controller=self.alpha,
                                 token=ALPHA_TOKEN, reason="cannot verify")

    def test_malformed_or_missing_launcher_output_is_never_failure(self):
        reservation = self.reserve_instances()
        with mock.patch.object(launch.subprocess, "run",
                               self.stub_launcher(returncode=0, publish="none")):
            with self.assertRaises(launch.LaunchError):
                launch.launch(self.directory, campaign=ALPHA, controller=self.alpha,
                              token_file=self.token_file, reservation=reservation.id,
                              instance="i0")
        self.assertEqual(self.state(reservation)["state"], "uncertain")

    def test_ticket_starting_with_a_dash_is_one_argument(self):
        """A random ticket beginning with '-' must not be parsed as an option."""
        reservation = self.reserve_instances()
        seen = {}
        stub = self.stub_launcher(returncode=2, publish="refusal")

        def run(command, **unused):
            seen["command"] = list(command)
            return stub(command, **unused)

        with mock.patch.object(launch.resources.secrets, "token_urlsafe",
                               return_value="-ticket"), \
                mock.patch.object(launch.subprocess, "run", run):
            with self.assertRaisesRegex(launch.LaunchError, "launcher refused"):
                launch.launch(self.directory, campaign=ALPHA, controller=self.alpha,
                              token_file=self.token_file, reservation=reservation.id,
                              instance="i0")
        self.assertIn("--lab-ticket=-ticket", seen["command"])
        self.assertNotIn("-ticket", seen["command"])

    def test_identity_collection_failure_is_uncertain_with_the_pid_kept(self):
        reservation = self.reserve_instances()
        process = self.start_sleeping_process()
        with mock.patch.object(launch.subprocess, "run",
                               self.stub_launcher(pid=process.pid, identity=None,
                                                  returncode=0)), \
                mock.patch.object(launch, "process_health_identity", return_value=None):
            with self.assertRaises(launch.LaunchError):
                launch.launch(self.directory, campaign=ALPHA, controller=self.alpha,
                              token_file=self.token_file, reservation=reservation.id,
                              instance="i0")
        status = self.state(reservation)
        self.assertEqual((status["state"], status["pid"]), ("uncertain", process.pid))
        with self.registry() as registry:
            with self.assertRaises(resources.ResourceError):
                registry.release(reservation.id, campaign=ALPHA, controller=self.alpha,
                                 token=ALPHA_TOKEN, reason="identity unknown")

    def test_refused_before_spawn_is_failed_and_releasable(self):
        """``failed`` follows the launcher's own refusal record, not its silence."""
        reservation = self.reserve_instances()
        with mock.patch.object(launch.subprocess, "run",
                               self.stub_launcher(returncode=2, publish="refusal")):
            with self.assertRaisesRegex(launch.LaunchError, "launcher refused"):
                launch.launch(self.directory, campaign=ALPHA, controller=self.alpha,
                              token_file=self.token_file, reservation=reservation.id,
                              instance="i0")
        self.assertEqual(self.state(reservation)["state"], "failed")
        with self.registry() as registry:
            self.assertEqual(registry.allocations()["active_instances"], 0)
            registry.release(reservation.id, campaign=ALPHA, controller=self.alpha,
                             token=ALPHA_TOKEN, reason="the launcher refused before spawning")
            # The capacity slot and host participation really were given back: a
            # refusal that spawned nothing may not keep the host to itself.
            registry.reserve(ALPHA, self.alpha, ALPHA_TOKEN, kind="exclusive-host",
                             purpose="quiet host")

    def test_a_nonzero_exit_without_a_refusal_record_is_uncertain(self):
        """Absence of a receipt is not evidence of a pre-spawn refusal.

        The launcher writes its spawn record after Popen. A synthetic emulator is
        already running while the launcher exits nonzero and publishes nothing, which
        is exactly the state a lost write leaves behind.
        """
        reservation = self.reserve_instances()
        process = self.start_sleeping_process()
        with mock.patch.object(launch.subprocess, "run",
                               self.stub_launcher(returncode=2, publish="none")):
            with self.assertRaisesRegex(launch.LaunchError, "verified process record"):
                launch.launch(self.directory, campaign=ALPHA, controller=self.alpha,
                              token_file=self.token_file, reservation=reservation.id,
                              instance="i0")
        status = self.state(reservation)
        self.assertEqual((status["state"], status["pid"]), ("uncertain", None))
        self.assertIsNone(process.poll(), "the synthetic emulator must still be running")
        with self.registry() as registry:
            self.assertEqual(registry.allocations()["active_instances"], 1)
            with self.assertRaisesRegex(resources.ResourceError, "verify the process"):
                registry.release(reservation.id, campaign=ALPHA, controller=self.alpha,
                                 token=ALPHA_TOKEN, reason="no receipt to trust")
            with self.assertRaisesRegex(resources.ResourceError, "active instance"):
                registry.release_resource("machine:" + str(self.machine), campaign=ALPHA,
                                          controller=self.alpha, token=ALPHA_TOKEN,
                                          reason="no receipt to trust",
                                          reservation=reservation.id)
            with self.assertRaisesRegex(resources.ResourceError, "may still be running"):
                registry.recover("port:8761", campaign=BETA, controller=self.beta,
                                 token=BETA_TOKEN, operator_reason="lease expired",
                                 confirm_descendants_stopped=True, tree=tree(),
                                 probe=probe(default="not-found"),
                                 now=resources.utcnow() + resources.timedelta(days=1))
            with self.assertRaises(resources.LeaseConflict):
                registry.reserve(ALPHA, self.alpha, ALPHA_TOKEN, kind="exclusive-host",
                                 purpose="quiet host")

    def test_a_truncated_receipt_is_not_a_refusal(self):
        reservation = self.reserve_instances()
        with mock.patch.object(launch.subprocess, "run",
                               self.stub_launcher(returncode=2, publish="corrupt")):
            with self.assertRaisesRegex(launch.LaunchError, "verified process record"):
                launch.launch(self.directory, campaign=ALPHA, controller=self.alpha,
                              token_file=self.token_file, reservation=reservation.id,
                              instance="i0")
        self.assertEqual(self.state(reservation)["state"], "uncertain")
        with self.registry() as registry:
            with self.assertRaises(resources.ResourceError):
                registry.release(reservation.id, campaign=ALPHA, controller=self.alpha,
                                 token=ALPHA_TOKEN, reason="truncated receipt")

    def test_a_receipt_for_another_attempt_is_not_authoritative(self):
        """A record of another attempt must not lend its PID to this one."""
        cases = {
            "another ticket": {"lab_ticket_sha256": "0" * 64},
            "another instance": {"lab_instance": "i1"},
            "another reservation": {"lab_reservation": "res-unrelated"},
            "another port": {"port": 8899},
        }
        with self.registry() as registry:
            registry.set_config(max_concurrent_instances=len(cases))
        for index, (label, overrides) in enumerate(cases.items(), start=1):
            with self.subTest(label=label):
                machine = self.root / f"m{index}"
                machine.mkdir()
                (machine / "86box.cfg").write_text("[Machine]\nmem_size = 4096\n")
                reservation = self.reserve_instances(machines=[machine], ports=[8810 + index])
                process = self.start_sleeping_process()
                with mock.patch.object(launch.subprocess, "run",
                                       self.stub_launcher(pid=process.pid, returncode=0,
                                                          overrides=overrides)):
                    with self.assertRaisesRegex(launch.LaunchError,
                                                "verified process record"):
                        launch.launch(self.directory, campaign=ALPHA,
                                      controller=self.alpha, token_file=self.token_file,
                                      reservation=reservation.id, instance="i0")
                status = self.state(reservation)
                self.assertEqual((status["state"], status["pid"]), ("uncertain", None))

    def test_a_refusal_record_for_another_attempt_is_not_releasable(self):
        reservation = self.reserve_instances()
        with mock.patch.object(launch.subprocess, "run",
                               self.stub_launcher(
                                   returncode=2, publish="refusal",
                                   overrides={"lab_ticket_sha256": "0" * 64})):
            with self.assertRaisesRegex(launch.LaunchError, "verified process record"):
                launch.launch(self.directory, campaign=ALPHA, controller=self.alpha,
                              token_file=self.token_file, reservation=reservation.id,
                              instance="i0")
        self.assertEqual(self.state(reservation)["state"], "uncertain")
        with self.registry() as registry:
            with self.assertRaises(resources.ResourceError):
                registry.release(reservation.id, campaign=ALPHA, controller=self.alpha,
                                 token=ALPHA_TOKEN, reason="foreign refusal record")

    def test_a_refusal_record_with_an_invalid_pid_is_not_an_absence(self):
        """A refused attempt never mentions a process; a broken PID is not silence."""
        cases = {"a string": "not-a-pid", "null": None, "zero": 0, "negative": -1,
                 "boolean": True, "out of range": 2 ** 31}
        with self.registry() as registry:
            registry.set_config(max_concurrent_instances=len(cases))
        for index, (label, pid) in enumerate(cases.items(), start=1):
            with self.subTest(label=label):
                machine = self.root / f"pid{index}"
                machine.mkdir()
                (machine / "86box.cfg").write_text("[Machine]\nmem_size = 4096\n")
                reservation = self.reserve_instances(machines=[machine],
                                                     ports=[8830 + index])
                with mock.patch.object(launch.subprocess, "run",
                                       self.stub_launcher(returncode=2, publish="refusal",
                                                          overrides={"pid": pid})):
                    with self.assertRaisesRegex(launch.LaunchError,
                                                "verified process record"):
                        launch.launch(self.directory, campaign=ALPHA,
                                      controller=self.alpha, token_file=self.token_file,
                                      reservation=reservation.id, instance="i0")
                # The record claims something about a process it cannot identify, so
                # the instance keeps its fences instead of becoming releasable.
                self.assertEqual(self.state(reservation)["state"], "uncertain")
                with self.registry() as registry:
                    with self.assertRaises(resources.ResourceError):
                        registry.release(reservation.id, campaign=ALPHA,
                                         controller=self.alpha, token=ALPHA_TOKEN,
                                         reason="the record names an unverifiable PID")

    def test_a_refusal_record_with_a_successful_exit_is_uncertain(self):
        """Contradictory evidence is not promoted to a releasable failure."""
        reservation = self.reserve_instances()
        with mock.patch.object(launch.subprocess, "run",
                               self.stub_launcher(returncode=0, publish="refusal")):
            with self.assertRaisesRegex(launch.LaunchError, "verified process record"):
                launch.launch(self.directory, campaign=ALPHA, controller=self.alpha,
                              token_file=self.token_file, reservation=reservation.id,
                              instance="i0")
        self.assertEqual(self.state(reservation)["state"], "uncertain")

    def test_controller_interruption_mid_launch_retains_the_reservation(self):
        reservation = self.reserve_instances()
        with self.registry() as registry:
            registry.mark_instance(reservation.id, "i0", "starting", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN,
                                   launch_ticket="0" * 64)
        # The controller is gone; nobody ever recorded a process.
        with self.registry() as registry:
            with self.assertRaises(resources.ResourceError):
                registry.release(reservation.id, campaign=ALPHA, controller=self.alpha,
                                 token=ALPHA_TOKEN, reason="interrupted")
            with self.assertRaises(resources.ResourceError):
                registry.recover("port:8761", campaign=BETA, controller=self.beta,
                                 token=BETA_TOKEN, operator_reason="interrupted",
                                 confirm_descendants_stopped=True,
                                 tree=tree(), probe=probe(default="not-found"))


class ShutdownAuthenticationTests(Base):
    """Finding 2: no socket mutation before the full tuple is authenticated."""

    def running_reservation(self):
        reservation = self.reserve_instances()
        process = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        self.addCleanup(process.kill)
        from deskmate_formats.observer.process_health import process_health_identity
        identity = process_health_identity(process.pid)
        with self.registry() as registry:
            registry.mark_instance(reservation.id, "i0", "starting", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN)
            registry.mark_instance(reservation.id, "i0", "running", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN,
                                   pid=process.pid, process_identity=identity)
        return reservation, process

    def assert_refused_without_a_socket(self, **overrides):
        reservation, _ = self.running_reservation()
        arguments = {"campaign": ALPHA, "controller": self.alpha,
                     "token_file": self.token_file, "reservation": reservation.id,
                     "instance": "i0"}
        arguments.update(overrides)
        constructed = []
        def forbid(*args, **kwargs):
            constructed.append(args)
            raise AssertionError("the emulator client must not be opened")
        with mock.patch("deskmate_formats.automation.client.Client", forbid):
            with self.assertRaises((launch.LaunchError, resources.OwnershipError)):
                launch.shutdown(self.directory, **arguments)
        self.assertEqual(constructed, [])

    def test_wrong_campaign_is_refused_before_the_client_exists(self):
        self.assert_refused_without_a_socket(campaign=BETA)

    def test_wrong_token_is_refused_before_the_client_exists(self):
        wrong = self.root / "wrong-token"
        wrong.write_text("z" * 40, encoding="utf-8")
        self.assert_refused_without_a_socket(token_file=wrong)

    def test_revoked_token_is_refused_before_the_client_exists(self):
        reservation, _ = self.running_reservation()
        with self.registry() as registry:
            registry.revoke_controller(self.alpha, campaign=ALPHA, token=ALPHA_TOKEN)
        constructed = []
        def forbid(*args, **kwargs):
            constructed.append(args)
            raise AssertionError("the emulator client must not be opened")
        with mock.patch("deskmate_formats.automation.client.Client", forbid):
            with self.assertRaises((launch.LaunchError, resources.OwnershipError)):
                launch.shutdown(self.directory, campaign=ALPHA, controller=self.alpha,
                                token_file=self.token_file, reservation=reservation.id,
                                instance="i0")
        self.assertEqual(constructed, [])


class ReservationScopedHoldTests(Base):
    """Finding 3: ownership belongs to a reservation, never to a controller."""

    def test_two_reservations_of_one_campaign_hold_shared_host_independently(self):
        first = self.reserve_instances(machines=[self.root / "m1"], ports=[8771])
        second = self.reserve_instances(machines=[self.root / "m2"], ports=[8772])
        with self.registry() as registry:
            holders = [view for view in registry.lease_views()
                       if view.holder.resource == "on-host:local"]
            # Nothing has started, so the participation itself can be given up.
            for reservation, name in ((first, "i0"), (second, "i0")):
                registry.mark_instance(reservation.id, name, "failed", campaign=ALPHA,
                                       controller=self.alpha, token=ALPHA_TOKEN)
        self.assertEqual({view.holder.reservation for view in holders},
                         {first.id, second.id})
        with self.registry() as registry:
            released = registry.release_resource(
                "on-host:local", campaign=ALPHA, controller=self.alpha, token=ALPHA_TOKEN,
                reason="drop host participation", reservation=first.id)
        self.assertEqual(released["resource"], "on-host:local")
        with self.registry() as registry:
            remaining = [view.holder.reservation for view in registry.lease_views()
                         if view.holder.resource == "on-host:local"]
        self.assertEqual(remaining, [second.id])

    def test_exclusive_host_is_blocked_while_any_instance_reservation_is_active(self):
        self.reserve_instances()
        with self.registry() as registry:
            with self.assertRaises(resources.LeaseConflict):
                registry.reserve(ALPHA, self.alpha, ALPHA_TOKEN, kind="exclusive-host",
                                 purpose="quiet host")

    def test_exclusive_resource_is_never_transferred_between_reservations(self):
        first = self.reserve_instances(ports=[8791])
        with self.registry() as registry:
            with self.assertRaises(resources.LeaseConflict):
                registry.reserve(ALPHA, self.alpha, ALPHA_TOKEN, kind="resources",
                                 resources=["port:8791"], purpose="same port, new reservation")
            # The first reservation still owns it after the refusal.
            self.assertEqual([view.holder.reservation for view in registry.lease_views()
                              if view.holder.resource == "port:8791"], [first.id])


class AtomicPersistenceTests(Base):
    """Finding 4: a registry commit must not be able to truncate ownership."""

    def populated(self):
        first = self.reserve_instances(ports=[8781])
        with self.registry() as registry:
            registry.reserve(BETA, self.beta, BETA_TOKEN, resources=["port:8782"],
                             purpose="unrelated campaign")
        before = (self.directory / resources.FILE).read_bytes()
        return first, before

    def test_a_failed_replace_leaves_the_complete_previous_state(self):
        _, before = self.populated()
        with mock.patch.object(resources.os, "replace",
                               side_effect=PermissionError("locked")):
            with self.registry() as registry:
                with self.assertRaises(resources.ResourceError):
                    registry.set_config(max_concurrent_instances=4)
        after = (self.directory / resources.FILE).read_bytes()
        self.assertEqual(after, before)
        with self.registry() as registry:
            self.assertEqual(registry.config()["max_concurrent_instances"], 3)
            self.assertEqual(len(registry.allocations()["reservations"]), 2)

    def test_a_transient_lock_is_retried_rather_than_losing_the_commit(self):
        _, before = self.populated()
        real = os.replace
        calls = []
        def flaky(source, target):
            calls.append(target)
            if len(calls) == 1:
                raise PermissionError("a reader held it")
            return real(source, target)
        with mock.patch.object(resources.os, "replace", side_effect=flaky):
            with self.registry() as registry:
                registry.set_config(max_concurrent_instances=5)
        with self.registry() as registry:
            self.assertEqual(registry.config()["max_concurrent_instances"], 5)
        self.assertGreaterEqual(len(calls), 2)

    def test_no_temporary_file_is_left_behind(self):
        self.populated()
        self.assertEqual([path.name for path in self.directory.iterdir()
                          if path.name.endswith(".tmp")], [])

    def test_mutation_control_a_truncating_implementation_loses_the_registry(self):
        # The defect the fix exists for: truncate in place, then crash before the
        # write lands. This shows what the registry would look like, and that the
        # real loader refuses it instead of treating it as an empty registry and
        # handing the same resources to a second campaign.
        path = self.directory / resources.FILE
        _, before = self.populated()
        self.assertIn(b'"reservations"', before)
        with open(path, "r+b") as stream:
            stream.truncate()
        with self.assertRaisesRegex(resources.ResourceError, "unreadable"):
            resources._load(path)
        # The fixture is written through the same private-storage primitive the
        # registry uses, so it reaches content validation instead of being refused
        # for its permissions. The strict permission guard stays intact: on POSIX
        # the identical bytes in an ordinary file are still refused first.
        half = before[:len(before) // 2]
        bulk = path.with_name("partial.json")
        with private_file(bulk, write=True) as stream:
            stream.write(half)
        if os.name != "nt":
            loose = path.with_name("partial-loose.json")
            loose.write_bytes(half)
            with self.assertRaises(PermissionError):
                resources._load(loose)
        with self.assertRaisesRegex(resources.ResourceError, "unreadable"):
            resources._load(bulk)


class LauncherOwnershipTests(Base):
    """Finding 5: the launcher proves one reservation, once."""

    def test_resources_of_another_reservation_do_not_authorise_a_launch(self):
        first = self.reserve_instances(machines=[self.root / "m1"], ports=[8771])
        second = self.reserve_instances(machines=[self.root / "m2"], ports=[8772])
        import hashlib
        ticket = "0" * 32
        digest = hashlib.sha256(ticket.encode("utf-8")).hexdigest()
        with self.registry() as registry:
            # Borrow the second reservation's identifier against the first's machine.
            registry.mark_instance(second.id, "i0", "starting", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN,
                                   launch_ticket=digest)
        with self.assertRaisesRegex(launch.LaunchError, "not the reserved one"):
            launch.verify_instance(self.directory, second.id, "i0", ticket=ticket,
                                   machine=self.root / "m1", port=8771)
        self.assertNotEqual(first.id, second.id)

    def test_a_launch_ticket_is_spent_once_and_required(self):
        import hashlib
        reservation = self.reserve_instances()
        ticket = "t" * 32
        digest = hashlib.sha256(ticket.encode("utf-8")).hexdigest()
        with self.registry() as registry:
            registry.mark_instance(reservation.id, "i0", "starting", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN,
                                   launch_ticket=digest)
        # A starting instance without its ticket is not launchable, and a wrong
        # ticket is refused before anything is spent.
        with self.assertRaisesRegex(launch.LaunchError, "needs its launch ticket"):
            launch.verify_instance(self.directory, reservation.id, "i0")
        with self.assertRaisesRegex(launch.LaunchError, "does not match"):
            launch.verify_instance(self.directory, reservation.id, "i0", ticket="x" * 32)
        launch.verify_instance(self.directory, reservation.id, "i0", ticket=ticket)
        launch.consume_launch_ticket(self.directory, reservation.id, "i0", ticket)
        # Spent once, and only once: a replay finds nothing to redeem.
        with self.assertRaisesRegex(resources.ResourceError, "already spent"):
            launch.consume_launch_ticket(self.directory, reservation.id, "i0", ticket)

    def test_an_already_starting_instance_cannot_be_launched_again(self):
        reservation = self.reserve_instances()
        with self.registry() as registry:
            registry.mark_instance(reservation.id, "i0", "starting", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN,
                                   launch_ticket="0" * 64)
        with mock.patch.object(launch.subprocess, "run",
                               side_effect=AssertionError("must not spawn")):
            with self.assertRaises(launch.LaunchError):
                launch.launch(self.directory, campaign=ALPHA, controller=self.alpha,
                              token_file=self.token_file, reservation=reservation.id,
                              instance="i0")


class UncertainRecoveryTests(Base):
    """Finding 6: release, recover, capacity and host exclusivity agree."""

    def test_recovery_refuses_an_uncertain_instance_without_a_pid(self):
        with self.registry() as registry:
            reservation = registry.reserve(
                ALPHA, self.alpha, ALPHA_TOKEN, kind="instances", purpose="expired",
                ttl_seconds=60, now=resources.utcnow() - resources.timedelta(hours=2),
                instances=[{"name": "i0", "machine": str(self.root / "m5"),
                            "port": 8785, "evidence": str(self.evidence)}])
            registry.mark_instance(reservation.id, "i0", "starting", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN)
            registry.mark_instance(reservation.id, "i0", "uncertain", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN)
            # The lease is long expired and the owner is positively gone, which was
            # enough to recover before the correction. The instance may still be
            # running, so recovery must refuse instead.
            with self.assertRaisesRegex(resources.ResourceError, "may still be running"):
                registry.recover("port:8785", campaign=BETA, controller=self.beta,
                                 token=BETA_TOKEN, operator_reason="take it",
                                 confirm_descendants_stopped=True, tree=tree(),
                                 probe=probe(default="not-found"))

    def test_uncertain_instances_count_toward_the_capacity_limit(self):
        reservation = self.reserve_instances(machines=[self.root / "m1"], ports=[8786])
        with self.registry() as registry:
            registry.mark_instance(reservation.id, "i0", "starting", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN)
            registry.mark_instance(reservation.id, "i0", "uncertain", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN)
            self.assertEqual(registry.allocations()["active_instances"], 1)
            with self.assertRaisesRegex(resources.ResourceError, "limit"):
                registry.reserve(BETA, self.beta, BETA_TOKEN, kind="instances",
                                 purpose="over the limit",
                                 instances=[{"name": "b1", "machine": str(self.root / "m2"),
                                             "port": 8787, "evidence": str(self.evidence)},
                                            {"name": "b2", "machine": str(self.root / "m3"),
                                             "port": 8788, "evidence": str(self.evidence)},
                                            {"name": "b3", "machine": str(self.root / "m4"),
                                             "port": 8789, "evidence": str(self.evidence)}])

    def test_release_needs_an_explicit_attestation_and_records_it(self):
        reservation = self.reserve_instances()
        with self.registry() as registry:
            registry.mark_instance(reservation.id, "i0", "starting", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN)
        with self.registry() as registry:
            with self.assertRaises(resources.ResourceError):
                registry.release(reservation.id, campaign=ALPHA, controller=self.alpha,
                                 token=ALPHA_TOKEN, reason="unproven")
            result = registry.release(reservation.id, campaign=ALPHA, controller=self.alpha,
                                      token=ALPHA_TOKEN, reason="operator inspected the window",
                                      attest_stopped=True)
        self.assertTrue(result["instances"][0]["attested"])
        with self.registry() as registry:
            self.assertTrue(registry.releases()[-1]["attested"])


class IdentityCompletenessTests(Base):
    """Finding 7: aliases and nesting must not bypass exclusivity."""

    def test_local_host_spellings_are_one_identity(self):
        labels = {"local", "LOCAL", "localhost", "127.0.0.1", socket.gethostname(),
                  socket.getfqdn()}
        self.assertEqual({resources.canonical_host(item) for item in labels}, {"local"})

    def test_exclusive_host_is_not_bypassable_by_another_local_spelling(self):
        self.reserve_instances(machines=[self.root / "m1"], ports=[8773])
        with self.registry() as registry:
            for label in ("localhost", "127.0.0.1", socket.gethostname(), "LOCAL"):
                with self.subTest(label=label):
                    with self.assertRaises(resources.LeaseConflict):
                        registry.reserve(BETA, self.beta, BETA_TOKEN, kind="exclusive-host",
                                         purpose="quiet host", host=label)

    def test_nested_writable_directories_are_refused(self):
        outer = self.root / "outer"
        inner = outer / "inner"
        inner.mkdir(parents=True)
        with self.registry() as registry:
            with self.assertRaisesRegex(resources.ResourceError, "overlaps"):
                registry.reserve(ALPHA, self.alpha, ALPHA_TOKEN, kind="resources",
                                 resources=[f"machine:{outer}", f"disk:{inner}"],
                                 purpose="nested")

    def test_nesting_across_reservations_is_refused(self):
        outer = self.root / "outer"
        (outer / "inner").mkdir(parents=True)
        self.reserve_instances(machines=[outer], ports=[8774])
        with self.registry() as registry:
            with self.assertRaisesRegex(resources.ResourceError, "overlaps"):
                registry.reserve(BETA, self.beta, BETA_TOKEN, kind="resources",
                                 resources=[f"machine:{outer / 'inner'}"],
                                 purpose="nested under another campaign")

    def test_two_names_for_one_existing_file_are_refused(self):
        target = self.root / "image.img"
        target.write_bytes(b"x")
        alias = self.root / "alias.img"
        try:
            os.link(target, alias)
        except OSError:
            self.skipTest("hardlinks are unavailable on this filesystem")
        with self.registry() as registry:
            with self.assertRaisesRegex(resources.ResourceError, "same file"):
                registry.reserve(ALPHA, self.alpha, ALPHA_TOKEN, kind="resources",
                                 resources=[f"disk:{target}", f"disk:{alias}"],
                                 purpose="hardlink alias")


class LauncherRefusalEvidenceTests(Base):
    """Only the invocation that spent the attempt's ticket may record its refusal."""

    def redeemable(self):
        """A reservation whose instance is mid-launch and holds this ticket."""
        port = free_port()
        reservation = self.reserve_instances(ports=[port])
        ticket = resources.secrets.token_urlsafe(24)
        with self.registry() as registry:
            registry.mark_instance(reservation.id, "i0", "starting", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN,
                                   launch_ticket=hashlib.sha256(
                                       ticket.encode("utf-8")).hexdigest())
        return reservation, ticket, port

    def test_a_pre_spawn_refusal_is_recorded_for_the_attempt_that_spent_the_ticket(self):
        from deskmate_formats.lab import launcher as module
        reservation, ticket, port = self.redeemable()
        target = self.root / "launch-receipt.json"
        # The launcher redeems, then refuses this invalid invocation before Popen.
        with self.assertRaises(OSError):
            module.launch(self.root / "missing.exe", self.machine, self.root, port=port,
                          lab=(str(self.directory), reservation.id, "i0", ticket),
                          receipt_target=target)
        record = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(record["state"], "refused-before-spawn")
        self.assertNotIn("pid", record)
        self.assertEqual((record["lab_reservation"], record["lab_instance"]),
                         (reservation.id, "i0"))
        self.assertEqual(record["port"], port)
        self.assertEqual(record["lab_ticket_sha256"],
                         hashlib.sha256(ticket.encode("utf-8")).hexdigest())
        self.assertIn(record["error"].split(":", 1)[0], ("OSError", "FileNotFoundError"))
        # The authority to refuse was the redemption, and it is now spent: the same
        # ticket cannot authorise another launch of this instance.
        with self.assertRaisesRegex(launch.LaunchError, "already spent"):
            launch.verify_instance(self.directory, reservation.id, "i0", ticket=ticket)

    def test_a_rejected_replay_creates_no_refusal_record(self):
        from deskmate_formats.lab import launcher as module
        reservation, ticket, port = self.redeemable()
        # The legitimate invocation has already spent the ticket, so this command can
        # only be a replay; it may not publish the claim that no emulator exists.
        launch.consume_launch_ticket(self.directory, reservation.id, "i0", ticket)
        target = self.root / "not-created.json"
        with mock.patch.object(module.subprocess, "Popen",
                               side_effect=AssertionError("a replay must not spawn")):
            with self.assertRaisesRegex(launch.LaunchError, "already spent"):
                module.launch(sys.executable, self.machine, self.root, port=port,
                              lab=(str(self.directory), reservation.id, "i0", ticket),
                              receipt_target=target)
        self.assertFalse(target.exists())

    def test_a_refusal_never_replaces_an_existing_receipt(self):
        from deskmate_formats.lab import launcher as module
        reservation, ticket, port = self.redeemable()
        target = self.root / "launch-receipt.json"
        existing = {"pid": 4321, "state": "ready"}
        target.write_text(json.dumps(existing), encoding="utf-8")
        before = target.read_bytes()
        with self.assertRaises(OSError):
            module.launch(self.root / "missing.exe", self.machine, self.root, port=port,
                          lab=(str(self.directory), reservation.id, "i0", ticket),
                          receipt_target=target)
        self.assertEqual(target.read_bytes(), before)
        self.assertEqual(json.loads(target.read_text(encoding="utf-8")), existing)

    @unittest.skipUnless(os.name == "nt", "the qualified launcher targets Windows")
    def test_a_replayed_invocation_cannot_overwrite_the_attempts_receipt(self):
        """The record of a launch that happened survives a rejected replay."""
        from deskmate_formats.lab import launcher as module
        reservation, ticket, port = self.redeemable()
        digest = hashlib.sha256(ticket.encode("utf-8")).hexdigest()
        target = self.root / "launch-receipt.json"
        child = self.start_sleeping_process()
        window = {"session_id": 1, "windows": [], "cursor_clip": None,
                  "foreground_hwnd": 0}
        with mock.patch.object(module, "windows_state", return_value=window), \
                mock.patch.object(module.subprocess, "Popen", return_value=child):
            # The legitimate invocation spawns, then times out waiting for readiness;
            # its receipt is the record of a process that may still be running.
            with self.assertRaises(OSError):
                module.launch(sys.executable, self.machine, self.root, port=port,
                              timeout=0.2,
                              lab=(str(self.directory), reservation.id, "i0", ticket),
                              receipt_target=target)
        spawned = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual((spawned["state"], spawned["pid"]),
                         ("startup_failed", child.pid))
        before = target.read_bytes()
        with mock.patch.object(module.subprocess, "Popen",
                               side_effect=AssertionError("a replay must not spawn")):
            with self.assertRaisesRegex(launch.LaunchError, "already spent"):
                module.launch(sys.executable, self.machine, self.root, port=port,
                              timeout=0.2,
                              lab=(str(self.directory), reservation.id, "i0", ticket),
                              receipt_target=target)
        self.assertEqual(target.read_bytes(), before)
        self.assertEqual(self.state(reservation)["state"], "starting")
        # Settling that surviving record with a nonzero launcher exit must not say
        # that no emulator exists.
        settled = launch._settle(self.directory, reservation.id, "i0", ALPHA,
                                 self.alpha, ALPHA_TOKEN, target,
                                 subprocess.CompletedProcess([], 2, "",
                                                             "86Box launch: boom"),
                                 None, attempt=digest, port=port)
        self.assertEqual((settled.state, settled.pid), ("uncertain", child.pid))
        with self.registry() as registry:
            with self.assertRaises(resources.ResourceError):
                registry.release(reservation.id, campaign=ALPHA, controller=self.alpha,
                                 token=ALPHA_TOKEN, reason="a record of a live process")


class LoopbackTests(unittest.TestCase):
    """Finding 8: probing must never bind a wildcard address."""

    def test_a_wildcard_probe_is_refused(self):
        for host in ("0.0.0.0", "", "*", "::"):
            with self.subTest(host=host):
                with self.assertRaises(resources.ResourceError):
                    resources.probe_port(8765, host=host)

    def test_the_probe_reports_a_listener_and_then_a_free_port(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            port = listener.getsockname()[1]
            self.assertFalse(resources.probe_port(port))
        # A closed listener can leave the port in TIME_WAIT, so a fresh bind may be
        # refused for a moment. Wait for the operating system to release it rather
        # than making the test depend on that timing.
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not resources.probe_port(port):
            time.sleep(0.05)
        self.assertTrue(resources.probe_port(port))

    def test_the_installed_launcher_resolves_to_a_real_module(self):
        import importlib
        described = launch.launcher()
        self.assertEqual(described["module"], "deskmate_formats.lab.launcher")
        self.assertTrue(Path(described["file"]).is_file())
        self.assertEqual(len(described["sha256"]), 64)
        self.assertIsNotNone(importlib.import_module(described["module"]))


if __name__ == "__main__":
    unittest.main()
