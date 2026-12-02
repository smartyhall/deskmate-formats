"""Admission and startup controls for the child-exit contention phase.

Every test is synthetic: a temporary private registry, invented campaigns and
controllers, and an injected worker factory. No worker is started, no CPU is
saturated, no emulator is touched and no other campaign's lease is inspected.

The refusals are the point of the file. A gate that accepts any nonempty string
looks identical to a correct one until something that must be refused is offered,
so each rule gets its own negative control, and the positive control opens the
same call with the identifiers a holder actually has.
"""

from datetime import timedelta
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from deskmate_formats.lab import resources
from tools.experimental import child_exit_load_gate as gate

ALPHA = "alpha"
BETA = "beta"
ALPHA_TOKEN = "a" * 40
BETA_TOKEN = "b" * 40


class GateCase(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.directory = self.root / "registry"
        self.machine = self.root / "machine-a"
        self.machine.mkdir()
        self.evidence = self.root / "evidence"
        with resources.open_registry(self.directory, create=True) as registry:
            for campaign, owner, provider, branch in (
                    (ALPHA, "Campaign A", "freebuff", "freebuff/alpha"),
                    (BETA, "Campaign B", "codex", "codex/beta")):
                registry.register_campaign(campaign, owner=owner, provider=provider,
                                           branch=branch, worktree=str(self.root / campaign),
                                           purpose="load gate")
            self.alpha = registry.register_controller(ALPHA, label="a", token=ALPHA_TOKEN).id
            self.beta = registry.register_controller(BETA, label="b", token=BETA_TOKEN).id

    def registry(self):
        return resources.open_registry(self.directory)

    def quiet(self, *, campaign=ALPHA, controller=None, token=None, host=None, ttl=900):
        controller = controller or (self.alpha if campaign == ALPHA else self.beta)
        token = token or (ALPHA_TOKEN if campaign == ALPHA else BETA_TOKEN)
        with self.registry() as registry:
            return registry.reserve(campaign, controller, token, kind="exclusive-host",
                                    purpose="Quiet-host contention phase", host=host,
                                    ttl_seconds=ttl)

    def verify(self, reservation, *, campaign=ALPHA, controller=None, token=None, now=None):
        controller = controller or (self.alpha if campaign == ALPHA else self.beta)
        token = token or (ALPHA_TOKEN if campaign == ALPHA else BETA_TOKEN)
        with self.registry() as registry:
            return gate.verify_exclusive_host_lease(
                registry, reservation, campaign=campaign, controller=controller,
                token=token, now=now)

    def assert_refused(self, reservation, *, present, **credentials):
        with self.assertRaises(gate.LeaseRefused) as refused:
            self.verify(reservation, **credentials)
        self.assertIn(present, str(refused.exception))


class VerifiedLeaseTests(GateCase):
    def test_the_holders_own_live_exclusive_host_lease_is_accepted(self):
        lease = self.quiet()
        receipt = self.verify(lease.id)
        self.assertEqual(receipt["reservation"], lease.id)
        self.assertEqual((receipt["campaign"], receipt["controller"]),
                         (ALPHA, self.alpha))
        self.assertEqual((receipt["kind"], receipt["host"]), ("exclusive-host", "local"))
        self.assertEqual(receipt["resources"], ["host:local"])
        self.assertEqual(receipt["lease"], {"status": "live", "expired": False})
        self.assertEqual(receipt["expires_at"], lease.expires_at)

    def test_admission_observes_no_process_at_all(self):
        """The decision comes from lease records, so no process tree is sampled."""
        lease = self.quiet()
        with self.registry() as registry, mock.patch.object(
                resources.Registry, "lease_views",
                side_effect=AssertionError("admission sampled a process")):
            receipt = gate.verify_exclusive_host_lease(
                registry, lease.id, campaign=ALPHA, controller=self.alpha,
                token=ALPHA_TOKEN)
        self.assertEqual(receipt["lease"], {"status": "live", "expired": False})

    def test_a_reservation_naming_this_machine_by_its_own_labels_is_accepted(self):
        """``host=None``/``localhost``/the computer name are one local identity."""
        for spelling in (None, "localhost", "127.0.0.1"):
            with self.subTest(spelling=spelling):
                with self.registry() as registry:
                    registration = registry.reserve(
                        ALPHA, self.alpha, ALPHA_TOKEN, kind="exclusive-host",
                        purpose=f"Quiet host via {spelling}", host=spelling,
                        ttl_seconds=900)
                self.assertEqual(self.verify(registration.id)["host"], "local")
                with self.registry() as registry:
                    registry.release(registration.id, campaign=ALPHA,
                                     controller=self.alpha, token=ALPHA_TOKEN,
                                     reason="test cleanup")


class RefusalTests(GateCase):
    def test_an_unknown_reservation_is_refused(self):
        self.assert_refused("res-000000000000", present="unknown reservation")

    def test_a_released_reservation_is_refused(self):
        lease = self.quiet()
        with self.registry() as registry:
            registry.release(lease.id, campaign=ALPHA, controller=self.alpha,
                             token=ALPHA_TOKEN, reason="finished before the load phase")
        self.assert_refused(lease.id, present="released")

    def test_an_expired_reservation_is_refused(self):
        lease = self.quiet(ttl=60)
        self.assert_refused(lease.id, present="expired",
                            now=resources.utcnow() + timedelta(seconds=61))

    def test_a_renewed_lease_stays_active(self):
        lease = self.quiet(ttl=60)
        later = resources.utcnow() + timedelta(seconds=30)
        with self.registry() as registry:
            renew = registry.renew(lease.id, campaign=ALPHA, controller=self.alpha,
                                   token=ALPHA_TOKEN, ttl_seconds=900, now=later)
        self.assertEqual(self.verify(lease.id, now=later)["expires_at"], renew.expires_at)

    def test_another_campaigns_reservation_is_refused(self):
        lease = self.quiet()
        with self.assertRaises(gate.LeaseRefused) as refused:
            self.verify(lease.id, campaign=BETA, controller=self.beta, token=BETA_TOKEN)
        self.assertIn("another campaign", str(refused.exception))
        # The refusal does not disclose whose reservation it is.
        self.assertNotIn(ALPHA, str(refused.exception))

    def test_a_wrong_token_is_refused_before_any_lookup(self):
        lease = self.quiet()
        with self.assertRaises(resources.OwnershipError) as refused:
            self.verify(lease.id, token="c" * 40)
        self.assertNotIn("c" * 40, str(refused.exception))

    def test_a_revoked_controller_is_refused(self):
        lease = self.quiet()
        with self.registry() as registry:
            registry.revoke_controller(self.alpha, campaign=ALPHA, token=ALPHA_TOKEN)
        with self.assertRaises(resources.OwnershipError) as refused:
            self.verify(lease.id)
        self.assertIn("revoked", str(refused.exception))

    def test_an_ordinary_instance_reservation_is_refused(self):
        with self.registry() as registry:
            instances = registry.reserve(
                ALPHA, self.alpha, ALPHA_TOKEN, kind="instances",
                purpose="Two emulators, not a quiet host", ttl_seconds=900,
                instances=[{"name": "one", "machine": str(self.machine), "port": 8761,
                            "evidence": str(self.evidence)}])
        self.assert_refused(instances.id, present="not an exclusive-host reservation")

    def test_a_shared_resource_reservation_is_refused(self):
        with self.registry() as registry:
            shared = registry.reserve(
                ALPHA, self.alpha, ALPHA_TOKEN, kind="resources",
                purpose="Read-only media", ttl_seconds=900,
                resources=[f"rom:{self.root / 'roms'}"])
        self.assert_refused(shared.id, present="not an exclusive-host reservation")

    def test_a_host_reservation_for_another_machine_is_refused(self):
        lease = self.quiet(host="lab-remote-7")
        self.assert_refused(lease.id, present="not held on this host")

    def test_a_resource_reservation_that_names_a_host_cannot_substitute(self):
        """The layout, not just a `host:` string, has to be the quiet-host one."""
        with self.registry() as registry:
            named = registry.reserve(
                ALPHA, self.alpha, ALPHA_TOKEN, kind="resources",
                purpose="Explicit host resource", ttl_seconds=900,
                resources=["host:local"])
        self.assert_refused(named.id, present="not an exclusive-host reservation")

    def test_an_empty_reservation_name_is_refused_before_authentication(self):
        for value in (None, "", 17):
            with self.subTest(value=value), self.assertRaises(gate.LeaseRefused):
                self.verify(value)


class Worker:
    """A synthetic worker: records every stop attempt, starts nothing."""

    def __init__(self, *, kill_error=None, wait_error=None):
        self.kills = 0
        self.waits = 0
        self.kill_error = kill_error
        self.wait_error = wait_error

    def kill(self):
        self.kills += 1
        if self.kill_error is not None:
            raise self.kill_error

    def wait(self, timeout=None):
        self.waits += 1
        if self.wait_error is not None:
            raise self.wait_error
        return 0


class StartupTests(unittest.TestCase):
    def test_every_worker_is_returned_when_startup_succeeds(self):
        workers = gate.start_workers(3, Worker)
        self.assertEqual(len(workers), 3)
        self.assertTrue(all(worker.kills == 0 for worker in workers))

    def test_a_failure_half_way_reaps_every_worker_already_started(self):
        started = []

        def factory():
            if len(started) == 2:
                raise OSError("synthetic spawn failure")
            worker = Worker()
            started.append(worker)
            return worker

        with self.assertRaises(OSError):
            gate.start_workers(4, factory)
        self.assertEqual(len(started), 2)
        for worker in started:
            self.assertEqual((worker.kills, worker.waits), (1, 1), worker)

    def test_a_failure_on_the_first_worker_leaves_nothing_running(self):
        calls = []

        def factory():
            calls.append(1)
            raise OSError("synthetic spawn failure")

        with self.assertRaises(OSError):
            gate.start_workers(3, factory)
        self.assertEqual(len(calls), 1)

    def test_an_interrupt_during_startup_also_reaps_the_partial_set(self):
        started = []

        def factory():
            if started:
                raise KeyboardInterrupt()
            worker = Worker()
            started.append(worker)
            return worker

        with self.assertRaises(KeyboardInterrupt):
            gate.start_workers(2, factory)
        self.assertEqual((started[0].kills, started[0].waits), (1, 1))

    def test_one_workers_failed_stop_does_not_skip_the_others(self):
        first = Worker(kill_error=OSError("synthetic stop failure"),
                       wait_error=subprocess.TimeoutExpired("synthetic", 1))
        second = Worker()
        gate.stop_workers([first, second])
        self.assertEqual((first.kills, first.waits), (1, 1))
        self.assertEqual((second.kills, second.waits), (1, 1))

    def test_a_worker_count_below_one_is_refused(self):
        for count in (0, -1, True, 2.0):
            with self.subTest(count=count), self.assertRaises(ValueError):
                gate.start_workers(count, Worker)


if __name__ == "__main__":
    unittest.main()
