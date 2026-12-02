"""Concurrency and recovery against independently executing controller processes.

Every acquisition here runs in its own operating-system process, not as another
object in one interpreter, because the guarantee under test is a cross-process one:
one exclusive resource, one owner.

The suite also runs the same scenarios against deliberately defective
implementations, and asserts that they fail. A concurrency test that only shows
the real implementation passing proves the test runs, not that it can detect the
bug it is supposed to detect.
"""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest

from deskmate_formats.lab import resources

SRC = Path(__file__).resolve().parents[2] / "src"
CAMPAIGN = "alpha"
TOKEN_PREFIX = "synthetic-controller-token-padding-"
CONTROLLERS = 6

CHILD = r'''
import json, os, sys, time

mode, registry, out, index, payload_path = sys.argv[1:6]
index = int(index)
with open(payload_path, encoding="utf-8") as stream:
    payload = json.load(stream)
result = {"ok": False, "error": "not-run"}

if mode in ("acquire", "hold"):
    from deskmate_formats.lab import resources
    who = payload["controllers"][index]
    deadline = time.monotonic() + payload.get("seconds", 1.5)
    while time.monotonic() < deadline:
        try:
            with resources.open_registry(registry, wait=10.0) as reg:
                entry = reg.reserve(who["campaign"], who["controller"], who["token"],
                                    resources=payload["names"], purpose="concurrent probe",
                                    ttl_seconds=payload.get("ttl", 900))
            result = {"ok": True, "reservation": entry.id, "controller": who["controller"]}
            break
        except resources.LeaseConflict:
            time.sleep(0.005)
        except resources.ResourceError as error:
            result = {"ok": False, "error": type(error).__name__}
            break
    if result.get("ok") and mode == "hold":
        with open(out + ".ready", "w", encoding="utf-8") as stream:
            stream.write("ready")
        time.sleep(payload.get("linger", 0.0))
elif mode == "defective":
    # Deliberately defective: check for the marker, then create it. The pause is
    # not the bug -- it only widens the window that every check-then-create has.
    path = os.path.join(payload["directory"], payload["name"])
    if os.path.exists(path):
        result = {"ok": False, "error": "conflict"}
    else:
        time.sleep(payload.get("window", 0.08))
        with open(path, "w", encoding="utf-8") as stream:
            stream.write(str(os.getpid()))
        result = {"ok": True, "winner": os.getpid()}

with open(out, "w", encoding="utf-8") as stream:
    json.dump(result, stream)
'''


class ConcurrencyCase(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.directory = self.root / "registry"
        with resources.open_registry(self.directory, create=True) as registry:
            registry.register_campaign(CAMPAIGN, owner="Campaign A", provider="freebuff",
                                       branch="freebuff/alpha",
                                       worktree=str(self.root / "wt-alpha"),
                                       purpose="Synthetic concurrency test")
            self.controllers = [
                {"campaign": CAMPAIGN,
                 "controller": registry.register_controller(
                     CAMPAIGN, label=f"conversation-{index}",
                     token=f"{TOKEN_PREFIX}{index:02d}").id,
                 "token": f"{TOKEN_PREFIX}{index:02d}"}
                for index in range(CONTROLLERS)]
        self.environment = dict(os.environ)
        self.environment["PYTHONPATH"] = os.pathsep.join(
            [str(SRC)] + ([self.environment["PYTHONPATH"]]
                          if self.environment.get("PYTHONPATH") else []))
        self.children = []

    def tearDown(self):
        for process in self.children:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=30)

    def machine(self, name):
        return f"machine:{self.root / name}"

    def spawn(self, index, mode, payload, *, timeout=60):
        payload_path = self.root / f"payload-{index}.json"
        payload_path.write_text(json.dumps(payload), encoding="utf-8")
        out = self.root / f"result-{index}.json"
        process = subprocess.Popen(
            [sys.executable, "-c", CHILD, mode, str(self.directory), str(out), str(index),
             str(payload_path)],
            env=self.environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.children.append(process)
        return process, out

    def collect(self, launched, timeout=90):
        results = []
        for process, out in launched:
            _, error = process.communicate(timeout=timeout)
            self.assertEqual(process.returncode, 0,
                             error.decode("utf-8", "replace")[-2000:])
            results.append(json.loads(out.read_text(encoding="utf-8")))
        return results

    def run_all(self, mode, payload, count=CONTROLLERS):
        return self.collect([self.spawn(index, mode, payload) for index in range(count)])

    # -- the real implementation ----------------------------------------
    def test_simultaneous_acquisition_of_one_resource_has_one_winner(self):
        results = self.run_all("acquire", {"controllers": self.controllers,
                                          "names": [self.machine("shared")],
                                          "seconds": 2.0})
        winners = [item for item in results if item["ok"]]
        self.assertEqual(len(winners), 1, results)
        self.assertEqual(len({item["reservation"] for item in winners}), 1)
        losers = [item for item in results if not item["ok"]]
        self.assertEqual(len(losers), CONTROLLERS - 1)
        self.assertTrue(all("error" in item for item in losers))
        with resources.open_registry(self.directory) as registry:
            holders = [view for view in registry.lease_views(campaign=CAMPAIGN)
                       if view.holder.resource == self.machine("shared")]
        self.assertEqual(len(holders), 1)
        self.assertEqual(holders[0].holder.controller, winners[0]["controller"])

    def test_concurrent_acquisition_of_disjoint_resources_all_succeed(self):
        names = [self.machine(f"disjoint-{index}") for index in range(CONTROLLERS)]
        results = self.collect([self.spawn(index, "acquire",
                                          {"controllers": self.controllers,
                                           "names": [names[index]], "seconds": 5.0})
                                for index in range(CONTROLLERS)])
        self.assertTrue(all(item["ok"] for item in results), results)
        self.assertEqual(len({item["reservation"] for item in results}), CONTROLLERS)

    def test_conflicting_multi_resource_reservations_choose_one_owner(self):
        payload_a = {"controllers": self.controllers,
                     "names": [self.machine("contended-a"), "port:8801"], "seconds": 2.0}
        payload_b = {"controllers": self.controllers,
                     "names": [self.machine("contended-b"), "port:8801"], "seconds": 2.0}
        launched = [self.spawn(0, "acquire", payload_a), self.spawn(1, "acquire", payload_b)]
        results = self.collect(launched)
        self.assertEqual(sum(1 for item in results if item["ok"]), 1, results)
        with resources.open_registry(self.directory) as registry:
            holders = [view.holder for view in registry.lease_views()
                       if view.holder.identity == "port:8801"]
        self.assertEqual(len(holders), 1)

    def test_overlapping_reservations_in_opposite_order_never_deadlock(self):
        forwards = {"controllers": self.controllers,
                    "names": [self.machine("order-a"), self.machine("order-b")],
                    "seconds": 4.0}
        backwards = {"controllers": self.controllers,
                     "names": [self.machine("order-b"), self.machine("order-a")],
                     "seconds": 4.0}
        launched = [self.spawn(0, "acquire", forwards), self.spawn(1, "acquire", backwards)]
        results = self.collect(launched, timeout=120)
        self.assertEqual(sum(1 for item in results if item["ok"]), 1, results)
        self.assertTrue(all(process.poll() is not None for process, _ in launched))

    def test_interrupted_controller_leaves_durable_ownership(self):
        process, out = self.spawn(0, "hold", {"controllers": self.controllers,
                                              "names": [self.machine("held")],
                                              "linger": 30.0})
        ready = self.root / "result-0.json.ready"
        deadline = time.monotonic() + 60
        while not ready.exists() and time.monotonic() < deadline:
            if process.poll() is not None:
                break
            time.sleep(0.02)
        self.assertTrue(ready.exists(), "the child never acquired the resource")
        process.kill()
        process.communicate(timeout=30)
        # Ownership survives the controller's death, and the registry is intact.
        with resources.open_registry(self.directory) as registry:
            diagnostic = registry.diagnose(resource=self.machine("held"))
        item, = diagnostic["resources"]
        self.assertEqual(item["owner"], CAMPAIGN)
        self.assertEqual(item["status"], "live")
        # A live lease is deliberately not sampled, so the observation is absent
        # rather than guessed. The next test advances past expiry and shows the
        # dead owner being detected.
        self.assertEqual(item["process"], "not-sampled")
        with resources.open_registry(self.directory) as registry:
            self.assertEqual(len(registry.reservations(campaign=CAMPAIGN)), 1)

    def test_abandoned_lease_from_a_dead_child_can_be_recovered(self):
        process, _ = self.spawn(0, "hold", {"controllers": self.controllers,
                                            "names": [self.machine("abandoned")],
                                            "ttl": 1, "linger": 30.0})
        ready = self.root / "result-0.json.ready"
        deadline = time.monotonic() + 60
        while not ready.exists() and time.monotonic() < deadline:
            time.sleep(0.02)
        process.kill()
        process.communicate(timeout=30)
        later = resources.utcnow() + resources.timedelta(seconds=5)
        with resources.open_registry(self.directory) as registry:
            diagnostic = registry.diagnose(resource=self.machine("abandoned"), now=later)
        item, = diagnostic["resources"]
        self.assertEqual(item["status"], "abandoned")
        self.assertTrue(item["recoverable"])
        # Recovery still needs the explicit confirmation on this platform: the
        # parent chain cannot prove an absent descendant.
        self.assertTrue(item["blockers"])
        with resources.open_registry(self.directory) as registry:
            recovered = registry.recover(
                self.machine("abandoned"), campaign=CAMPAIGN,
                controller=self.controllers[1]["controller"],
                token=self.controllers[1]["token"],
                operator_reason="Interrupted conversation; verified stopped",
                confirm_descendants_stopped=True, now=later)
        self.assertEqual(recovered["previous"][0]["campaign"], CAMPAIGN)
        with resources.open_registry(self.directory) as registry:
            holder, = [view.holder for view in registry.lease_views()
                       if view.holder.resource == self.machine("abandoned")]
        self.assertEqual(holder.controller, self.controllers[1]["controller"])

    def test_another_controller_cannot_release_a_dead_controllers_lease(self):
        process, _ = self.spawn(0, "hold", {"controllers": self.controllers,
                                            "names": [self.machine("killed")],
                                            "linger": 30.0})
        ready = self.root / "result-0.json.ready"
        deadline = time.monotonic() + 60
        while not ready.exists() and time.monotonic() < deadline:
            time.sleep(0.02)
        process.kill()
        process.communicate(timeout=30)
        with resources.open_registry(self.directory) as registry:
            self.assertEqual(len(registry.releases()), 0)
            with self.assertRaises(resources.OwnershipError):
                # The token still authenticates the campaign, but the reservation
                # belongs to a controller whose identity no longer matches any
                # live process; releasing it is a diagnostic, not an accident.
                entry = [item for item in registry.reservations(campaign=CAMPAIGN)][0]
                registry.release(entry.id, campaign=CAMPAIGN,
                                 controller=self.controllers[1]["controller"],
                                 token=self.controllers[1]["token"],
                                 reason="stolen release")

    # -- deliberately defective implementations --------------------------
    def test_non_atomic_check_then_create_lets_several_controllers_win(self):
        payload = {"directory": str(self.root), "name": "defective.marker",
                   "window": 0.08}
        results = self.run_all("defective", payload)
        winners = [item for item in results if item["ok"]]
        self.assertGreater(len(winners), 1,
                           "the defective check-then-create did not exhibit its race")
        marker = self.root / "defective.marker"
        self.assertTrue(marker.exists())

    def test_per_resource_commit_leaves_a_partial_hold(self):
        def acquire_separately(names, fail_on):
            """Deliberately defective: commit each resource in its own transaction."""
            for name in names:
                with resources.open_registry(self.directory) as registry:
                    registry.reserve(CAMPAIGN, self.controllers[0]["controller"],
                                     self.controllers[0]["token"], resources=[name],
                                     purpose="defective per-resource commit")
                if name == fail_on:
                    raise RuntimeError("aborted part way through the reservation")

        names = [self.machine("partial"), "port:8811"]
        with self.assertRaises(RuntimeError):
            acquire_separately(names, names[0])
        with resources.open_registry(self.directory) as registry:
            left = [view.holder.resource for view in registry.lease_views()
                    if view.holder.resource == names[0]]
        self.assertEqual(len(left), 1, "the defective implementation held a partial set")

    def test_the_real_reservation_leaves_nothing_after_the_same_failure(self):
        with resources.open_registry(self.directory) as registry:
            registry.reserve(CAMPAIGN, self.controllers[1]["controller"],
                             self.controllers[1]["token"], resources=["port:8811"],
                             purpose="blocks the second resource")
        before = (self.directory / resources.FILE).read_bytes()
        with resources.open_registry(self.directory) as registry:
            with self.assertRaises(resources.LeaseConflict):
                registry.reserve(CAMPAIGN, self.controllers[0]["controller"],
                                 self.controllers[0]["token"],
                                 resources=[self.machine("partial-2"), "port:8811"],
                                 purpose="all or nothing")
            self.assertEqual([view.holder.resource for view in registry.lease_views()
                              if view.holder.resource == self.machine("partial-2")], [])
        self.assertEqual((self.directory / resources.FILE).read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
