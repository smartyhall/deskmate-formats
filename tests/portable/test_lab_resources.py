"""Concurrent emulator resource ownership: identities, atomicity and recovery.

Every test here is synthetic: temporary directories, invented machine paths, no
emulator, no 86Box executable and no guest media. Process observations are injected
where the test needs a specific verdict, and taken from the real process tree where
the test needs a real one.
"""

from datetime import timedelta
import json
import os
from pathlib import Path
import unittest

from deskmate_formats.lab import resources
from deskmate_formats.observer._private_storage import private_file


def tree(owner="stopped", descendants="stopped"):
    return lambda claim: {"owner": owner, "descendants": descendants,
                          "scope": "session", "enumeration": "complete"}


def probe(statuses=None, default="alive"):
    statuses = statuses or {}
    return lambda pid, identity: statuses.get(pid, default)


ALPHA = "alpha"
BETA = "beta"
ALPHA_TOKEN = "a" * 40
BETA_TOKEN = "b" * 40


class LabCase(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(
            __import__("tempfile").TemporaryDirectory()))
        self.directory = self.root / "registry"
        self.machine = self.root / "machine-a"
        self.machine.mkdir()
        self.evidence = self.root / "evidence"
        with resources.open_registry(self.directory, create=True) as registry:
            registry.register_campaign(ALPHA, owner="Campaign A", provider="freebuff",
                                       branch="freebuff/alpha",
                                       worktree=str(self.root / "wt-alpha"),
                                       purpose="Synthetic ownership test")
            registry.register_campaign(BETA, owner="Campaign B", provider="codex",
                                       branch="codex/beta",
                                       worktree=str(self.root / "wt-beta"),
                                       purpose="Synthetic ownership test")
            self.alpha = registry.register_controller(ALPHA, label="a", token=ALPHA_TOKEN).id
            self.beta = registry.register_controller(BETA, label="b", token=BETA_TOKEN).id

    def registry(self, create=False):
        return resources.open_registry(self.directory, create=create)

    def reserve(self, campaign=ALPHA, controller=None, token=None, **kwargs):
        controller = controller or (self.alpha if campaign == ALPHA else self.beta)
        token = token or (ALPHA_TOKEN if campaign == ALPHA else BETA_TOKEN)
        kwargs.setdefault("purpose", "Synthetic reservation")
        kwargs.setdefault("ttl_seconds", 900)
        with self.registry() as registry:
            return registry.reserve(campaign, controller, token, **kwargs)

    def instance_spec(self, name="one", machine=None, port=8761):
        return {"name": name, "machine": str(machine or self.machine), "port": port,
                "evidence": str(self.evidence)}

    # -- canonical identities -------------------------------------------
    def alias_variants(self, path):
        text = str(path)
        variants = [text, text + os.sep, text + os.sep + "."]
        if os.name == "nt":
            variants += [text.upper(), text.replace("\\", "/"), text.lower(),
                         "\\\\?\\" + text, text + "\\."]
        else:
            variants += [text.replace("/", "//")]
        return variants

    def test_path_aliases_are_one_identity(self):
        identity = resources.parse_resource(f"machine:{self.machine}")[3]
        for variant in self.alias_variants(self.machine):
            with self.subTest(variant=variant):
                self.assertEqual(resources.parse_resource(f"machine:{variant}")[3], identity)
        # Different kinds naming one object share the identity, so a read-only
        # declaration and a mutable lease cannot both be held for one directory.
        self.assertEqual(resources.parse_resource(f"baseline:{self.machine}")[3], identity)

    def test_two_spellings_collide_in_the_registry(self):
        self.reserve(resources=[f"machine:{self.machine}"])
        with self.assertRaises(resources.LeaseConflict):
            self.reserve(campaign=BETA, controller=self.beta, token=BETA_TOKEN,
                         resources=[f"machine:{str(self.machine).upper()}" if os.name == "nt"
                                    else f"machine:{self.machine}//"])

    @unittest.skipUnless(os.name == "nt", "8.3 short names are a Windows alias")
    def test_short_and_long_names_collide(self):
        short = str(self.machine)
        if "~" not in short:
            self.skipTest("this temporary directory has no 8.3 short form")
        long_form = resources.canonical_path(short)
        self.assertNotIn("~", long_form)
        self.assertEqual(resources.parse_resource(f"machine:{short}")[3],
                         resources.parse_resource(f"machine:{long_form}")[3])
        self.reserve(resources=[f"machine:{short}"])
        with self.assertRaises(resources.LeaseConflict):
            self.reserve(campaign=BETA, controller=self.beta, token=BETA_TOKEN,
                         resources=[f"machine:{long_form}"])

    def test_relative_and_device_paths_are_refused(self):
        for bad in ("relative/path", ".", "machine", ""):
            with self.subTest(bad=bad), self.assertRaises(resources.ResourceError):
                resources.canonical_path(bad)
        if os.name == "nt":
            for bad in ("C:machine", "machine\\dir"):
                with self.subTest(bad=bad), self.assertRaises(resources.ResourceError):
                    resources.canonical_path(bad)

    def test_port_spellings_are_one_identity(self):
        identity = resources.parse_resource("port:8765")[3]
        for spelling in ("8765", ":8765", "127.0.0.1:8765", "localhost:8765", "[::1]:8765",
                         "tcp:127.0.0.1:8765", "tcp://localhost:8765", "0.0.0.0:8765"):
            with self.subTest(spelling=spelling):
                self.assertEqual(resources.parse_resource(f"port:{spelling}")[3], identity)
        for bad in ("0", "65536", "127.0.0.1:0", "example.com:8765", "not-a-port"):
            with self.subTest(bad=bad), self.assertRaises(resources.ResourceError):
                resources.canonical_port(bad)

    def test_host_and_readonly_kinds_cannot_be_declared_exclusive(self):
        self.assertEqual(resources.KINDS["machine"][0], "exclusive")
        self.assertEqual(resources.KINDS["exe"][0], "shared")
        self.assertEqual(resources.KINDS["rom"][0], "shared")
        self.assertEqual(resources.KINDS["host"][0], "exclusive")
        self.assertEqual(resources.KINDS["on-host"][0], "shared")
        with self.assertRaises(resources.ResourceError):
            resources.parse_resource("writable-machine:anywhere")

    # -- acquisition semantics ------------------------------------------
    def test_two_campaigns_cannot_hold_one_machine(self):
        first = self.reserve(resources=[f"machine:{self.machine}"])
        self.assertIn(f"machine:{self.machine}", first.resources)
        with self.assertRaises(resources.LeaseConflict):
            self.reserve(campaign=BETA, controller=self.beta, token=BETA_TOKEN,
                         resources=[f"machine:{self.machine}"])

    def test_shared_read_only_resources_do_not_conflict(self):
        roms = self.root / "roms"
        a = self.reserve(resources=[f"rom:{roms}"])
        b = self.reserve(campaign=BETA, controller=self.beta, token=BETA_TOKEN,
                         resources=[f"rom:{roms}"])
        self.assertNotEqual(a.id, b.id)
        with self.registry() as registry:
            holders = registry.lease_views(campaign=BETA)
        self.assertTrue(any(view.holder.resource == f"rom:{roms}" for view in holders))

    def test_exclusive_claim_conflicts_with_a_shared_claim(self):
        roms = self.root / "roms"
        self.reserve(resources=[f"rom:{roms}"])
        with self.assertRaises(resources.LeaseConflict):
            self.reserve(campaign=BETA, controller=self.beta, token=BETA_TOKEN,
                         resources=[f"machine:{roms}"])

    def test_reservation_is_all_or_nothing(self):
        self.reserve(resources=["port:9001"])
        before = self.read_registry_bytes()
        with self.assertRaises(resources.LeaseConflict):
            self.reserve(campaign=BETA, controller=self.beta, token=BETA_TOKEN,
                         resources=[f"machine:{self.root / 'machine-b'}", "port:9001"])
        # Byte equality is the strongest statement: the refused reservation wrote
        # nothing at all, not even a lease it would have had to undo.
        self.assertEqual(self.read_registry_bytes(), before)
        with self.registry() as registry:
            self.assertEqual(registry.reservations(campaign=BETA), [])

    def read_registry_bytes(self):
        with private_file(self.directory / resources.FILE) as stream:
            return stream.read()

    def test_two_instances_share_one_host_participation(self):
        reservation = self.reserve(
            kind="instances", host="local",
            instances=[self.instance_spec("a", self.root / "m1", 8761),
                       self.instance_spec("b", self.root / "m2", 8762)])
        self.assertEqual(sorted(reservation.instances), ["a", "b"])
        self.assertEqual(sum(1 for name in reservation.resources if name.startswith("host:") or
                             name.startswith("on-host:")), 1)
        with self.registry() as registry:
            self.assertEqual(registry.allocations()["active_instances"], 2)

    def test_duplicate_instance_port_is_refused(self):
        with self.assertRaises(resources.ResourceError):
            self.reserve(kind="instances",
                         instances=[self.instance_spec("a", self.root / "m1", 8761),
                                    self.instance_spec("b", self.root / "m2", 8761)])

    def test_concurrency_limit_is_configuration(self):
        with self.registry() as registry:
            registry.set_config(max_concurrent_instances=1)
        self.reserve(kind="instances", instances=[self.instance_spec()])
        with self.assertRaises(resources.ResourceError):
            self.reserve(campaign=BETA, controller=self.beta, token=BETA_TOKEN,
                         kind="instances",
                         instances=[self.instance_spec("b", self.root / "m2", 8762)])
        with self.registry() as registry:
            registry.set_config(max_concurrent_instances=4)
            self.assertEqual(registry.config()["max_concurrent_instances"], 4)

    def test_exclusive_host_and_instances_are_mutually_exclusive(self):
        self.reserve(kind="instances", instances=[self.instance_spec()])
        with self.assertRaises(resources.LeaseConflict):
            self.reserve(campaign=BETA, controller=self.beta, token=BETA_TOKEN,
                         kind="exclusive-host", purpose="Quiet-host benchmark")
        with self.registry() as registry:
            alpha = [item for item in registry.reservations(campaign=ALPHA)][0]
            registry.release(alpha.id, campaign=ALPHA, controller=self.alpha,
                             token=ALPHA_TOKEN, reason="probe", probe=probe(default="stopped"),
                             tree=tree())
        quiet = self.reserve(campaign=BETA, controller=self.beta, token=BETA_TOKEN,
                             kind="exclusive-host", purpose="Quiet-host benchmark")
        self.assertEqual(quiet.kind, "exclusive-host")
        with self.assertRaises(resources.LeaseConflict):
            self.reserve(kind="instances", instances=[self.instance_spec()])

    def test_independent_instances_are_allowed_concurrently(self):
        self.reserve(kind="instances", instances=[self.instance_spec("a", self.root / "m1", 8761)])
        other = self.reserve(campaign=BETA, controller=self.beta, token=BETA_TOKEN,
                             kind="instances",
                             instances=[self.instance_spec("b", self.root / "m2", 8762)])
        self.assertEqual([name for name in other.instances], ["b"])

    def test_explicit_process_identity_resource_is_exclusive(self):
        self.reserve(resources=["pid:4242"])
        with self.assertRaises(resources.LeaseConflict):
            self.reserve(campaign=BETA, controller=self.beta, token=BETA_TOKEN,
                         resources=["pid:4242"])

    def test_relay_endpoint_is_exclusive(self):
        self.reserve(resources=["relay:9500"])
        with self.assertRaises(resources.LeaseConflict):
            self.reserve(campaign=BETA, controller=self.beta, token=BETA_TOKEN,
                         resources=["relay:127.0.0.1:9500"])

    # -- authority -------------------------------------------------------
    def test_release_and_renew_require_the_recorded_owner(self):
        reservation = self.reserve(resources=[f"machine:{self.machine}"])
        with self.registry() as registry:
            with self.assertRaises(resources.OwnershipError):
                registry.release(reservation.id, campaign=BETA, controller=self.beta,
                                 token=BETA_TOKEN, reason="not mine")
            with self.assertRaises(resources.OwnershipError):
                registry.release(reservation.id, campaign=ALPHA, controller=self.alpha,
                                 token="z" * 40, reason="wrong token")
            with self.assertRaises(resources.OwnershipError):
                registry.release(reservation.id, campaign=BETA, controller=self.alpha,
                                 token=ALPHA_TOKEN, reason="wrong campaign")
            with self.assertRaises(resources.OwnershipError):
                registry.renew(reservation.id, campaign=BETA, controller=self.beta,
                               token=BETA_TOKEN, ttl_seconds=60)
            registry.revoke_controller(self.beta, campaign=BETA, token=BETA_TOKEN)
            with self.assertRaises(resources.OwnershipError):
                registry.release(reservation.id, campaign=BETA, controller=self.beta,
                                 token=BETA_TOKEN, reason="revoked")

    def test_public_projection_hides_private_locators(self):
        self.reserve(kind="instances", instances=[self.instance_spec()])
        with self.registry() as registry:
            public = json.dumps(resources.public_receipt(registry), sort_keys=True)
        for secret in (str(self.machine), str(self.evidence), "automation.token",
                       ALPHA_TOKEN):
            self.assertNotIn(secret, public)
        self.assertIn("8761", public)

    # -- instance lifecycle ---------------------------------------------
    def test_instance_state_transitions_are_ordered(self):
        reservation = self.reserve(kind="instances", instances=[self.instance_spec()])
        with self.registry() as registry:
            registry.mark_instance(reservation.id, "one", "starting", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN)
            with self.assertRaises(resources.ResourceError):
                registry.mark_instance(reservation.id, "one", "reserved", campaign=ALPHA,
                                       controller=self.alpha, token=ALPHA_TOKEN)
            with self.assertRaises(resources.OwnershipError):
                registry.mark_instance(reservation.id, "one", "running", campaign=BETA,
                                       controller=self.beta, token=BETA_TOKEN)
            registry.mark_instance(reservation.id, "one", "running", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN, pid=4343,
                                   process_identity="stamp-4343")
            status = registry.instance_status(reservation.id, "one", probe=probe(default="alive"))
            self.assertEqual((status["state"], status["process"]), ("running", "alive"))
            # A launch whose disposition became unknown is recordable, and a
            # stopped instance is terminal. ``failed`` is not reachable from
            # ``running``: it means nothing was started, so claiming it while a
            # process may exist would be exactly the abandonment this guards.
            with self.assertRaises(resources.ResourceError):
                registry.mark_instance(reservation.id, "one", "failed", campaign=ALPHA,
                                       controller=self.alpha, token=ALPHA_TOKEN)
            registry.mark_instance(reservation.id, "one", "uncertain", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN)
            self.assertEqual(registry.instance_status(reservation.id, "one")["state"],
                             "uncertain")
            registry.mark_instance(reservation.id, "one", "stopped", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN)
            with self.assertRaises(resources.ResourceError):
                registry.mark_instance(reservation.id, "one", "running", campaign=ALPHA,
                                       controller=self.alpha, token=ALPHA_TOKEN)

    def test_release_refuses_a_running_instance(self):
        reservation = self.reserve(kind="instances", instances=[self.instance_spec()])
        with self.registry() as registry:
            registry.mark_instance(reservation.id, "one", "starting", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN)
            registry.mark_instance(reservation.id, "one", "running", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN, pid=4343,
                                   process_identity="stamp-4343")
            with self.assertRaises(resources.ResourceError):
                registry.release(reservation.id, campaign=ALPHA, controller=self.alpha,
                                 token=ALPHA_TOKEN, reason="done",
                                 probe=probe(default="alive"), tree=tree())
            with self.assertRaises(resources.ResourceError):
                registry.release(reservation.id, campaign=ALPHA, controller=self.alpha,
                                 token=ALPHA_TOKEN, reason="done",
                                 probe=probe(default="stopped"),
                                 tree=tree(descendants="alive"))
            released = registry.release(reservation.id, campaign=ALPHA, controller=self.alpha,
                                        token=ALPHA_TOKEN, reason="done",
                                        probe=probe(default="stopped"), tree=tree())
            self.assertEqual(released["instances"][0]["process"], "stopped")
            self.assertEqual(registry.reservations(campaign=ALPHA), [])
            self.assertEqual(registry.lease_views(), [])

    def test_reserved_only_reservation_can_be_released(self):
        reservation = self.reserve(kind="instances", instances=[self.instance_spec()])
        with self.registry() as registry:
            registry.release(reservation.id, campaign=ALPHA, controller=self.alpha,
                             token=ALPHA_TOKEN, reason="never launched")
            self.assertEqual(registry.allocations()["active_instances"], 0)

    def test_release_reports_unproven_descendants_as_a_limitation(self):
        reservation = self.reserve(kind="instances", instances=[self.instance_spec()])
        with self.registry() as registry:
            registry.mark_instance(reservation.id, "one", "starting", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN)
            registry.mark_instance(reservation.id, "one", "running", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN, pid=4343,
                                   process_identity="stamp-4343")
            with self.assertRaises(resources.ResourceError):
                registry.release(reservation.id, campaign=ALPHA, controller=self.alpha,
                                 token=ALPHA_TOKEN, reason="done", probe=probe(default="stopped"),
                                 tree=tree(descendants="unknown"),
                                 require_descendants_stopped=True)
            released = registry.release(reservation.id, campaign=ALPHA, controller=self.alpha,
                                        token=ALPHA_TOKEN, reason="done",
                                        probe=probe(default="stopped"),
                                        tree=tree(descendants="unknown"))
            self.assertEqual(released["instances"][0]["descendants"], "unknown")

    # -- lease states ----------------------------------------------------
    def test_live_lease_is_not_sampled(self):
        self.reserve(resources=[f"machine:{self.machine}"])

        def refuse(claim):
            raise AssertionError("a live lease must not be sampled")

        with self.registry() as registry:
            view, = registry.lease_views(tree=refuse)
        self.assertEqual((view.status, view.owner), ("live", "not-sampled"))

    def test_expired_lease_states(self):
        cases = {
            "owner-alive": (tree(owner="alive"), "stale"),
            "descendant-alive": (tree(descendants="alive"), "stale"),
            "owner-gone": (tree(owner="stopped"), "abandoned"),
            "owner-not-found": (tree(owner="not-found"), "abandoned"),
            "owner-reused": (tree(owner="identity-mismatch"), "abandoned"),
            "owner-unknown": (tree(owner="unknown", descendants="unknown"), "uncertain"),
        }
        names = {}
        for label in cases:
            names[label] = f"machine:{self.root / label}"
            self.reserve(resources=[names[label]], ttl_seconds=60)
        later = resources.utcnow() + timedelta(seconds=120)
        with self.registry() as registry:
            for label, (observe, expected) in cases.items():
                with self.subTest(case=label):
                    view, = [item for item in registry.lease_views(now=later, tree=observe)
                             if item.holder.resource == names[label]]
                    self.assertEqual(view.status, expected)
                    self.assertTrue(view.expired)

    def test_expired_lease_is_never_reused_implicitly(self):
        self.reserve(resources=[f"machine:{self.machine}"], ttl_seconds=1)
        with self.registry() as registry:
            later = resources.utcnow() + timedelta(seconds=600)
            with self.assertRaises(resources.LeaseConflict):
                registry.reserve(BETA, self.beta, BETA_TOKEN, resources=[f"machine:{self.machine}"],
                                 purpose="expired but unreconciled", now=later)

    # -- recovery --------------------------------------------------------
    def test_recover_refuses_ambiguous_ownership(self):
        self.reserve(resources=[f"machine:{self.machine}"], ttl_seconds=60)
        policy = dict(campaign=BETA, controller=self.beta, token=BETA_TOKEN,
                      operator_reason="Synthetic recovery")
        with self.registry() as registry:
            # Not yet expired.
            with self.assertRaises(resources.ResourceError):
                registry.recover(f"machine:{self.machine}", tree=tree(), **policy)
            later = resources.utcnow() + timedelta(seconds=120)
            # Owner still alive.
            with self.assertRaises(resources.ResourceError):
                registry.recover(f"machine:{self.machine}", tree=tree(owner="alive"),
                                 now=later, **policy)
            # Owner gone, descendants alive.
            with self.assertRaises(resources.ResourceError):
                registry.recover(f"machine:{self.machine}",
                                 tree=tree(descendants="alive"), now=later, **policy)
            # Owner gone, descendants unproven, no confirmation.
            with self.assertRaises(resources.ResourceError):
                registry.recover(f"machine:{self.machine}",
                                 tree=tree(descendants="unknown"), now=later, **policy)
            # Owner cannot be observed at all.
            with self.assertRaises(resources.ResourceError):
                registry.recover(f"machine:{self.machine}",
                                 tree=tree(owner="unknown", descendants="unknown"),
                                 now=later, **policy)
            self.assertEqual(registry.reservations(campaign=BETA), [])

    def test_recover_after_verified_abandonment_leaves_others_untouched(self):
        self.reserve(resources=[f"machine:{self.machine}", "port:9101"], ttl_seconds=60)
        self.reserve(campaign=BETA, controller=self.beta, token=BETA_TOKEN,
                     resources=[f"machine:{self.root / 'machine-b'}"], ttl_seconds=60)
        later = resources.utcnow() + timedelta(seconds=120)
        with self.registry() as registry:
            result = registry.recover(
                f"machine:{self.machine}", campaign=BETA, controller=self.beta,
                token=BETA_TOKEN, operator_reason="Previous controller was interrupted",
                confirm_descendants_stopped=True, tree=tree(), now=later)
        self.assertEqual(result["previous"][0]["campaign"], ALPHA)
        with self.registry() as registry:
            holders = {view.holder.resource: view.holder for view in
                       registry.lease_views(campaign=BETA)}
            self.assertIn(f"machine:{self.machine}", holders)
            self.assertEqual(holders[f"machine:{self.machine}"].campaign, BETA)
            # Alpha's other lease and Beta's unrelated reservation are untouched.
            self.assertEqual(len(registry.reservations(campaign=ALPHA)), 1)
            self.assertEqual(len(registry.reservations(campaign=BETA)), 2)
            takeover, = registry.takeovers()
        self.assertEqual(takeover["previous_campaign"], ALPHA)
        self.assertEqual(takeover["reason"], "Previous controller was interrupted")

    def test_recover_refuses_when_an_instance_still_runs(self):
        reservation = self.reserve(kind="instances", instances=[self.instance_spec()],
                                   ttl_seconds=60)
        with self.registry() as registry:
            registry.mark_instance(reservation.id, "one", "starting", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN)
            registry.mark_instance(reservation.id, "one", "running", campaign=ALPHA,
                                   controller=self.alpha, token=ALPHA_TOKEN, pid=7777,
                                   process_identity="stamp-7777")
            later = resources.utcnow() + timedelta(seconds=120)
            with self.assertRaises(resources.ResourceError):
                registry.recover(f"machine:{self.machine}", campaign=BETA, controller=self.beta,
                                 token=BETA_TOKEN, operator_reason="take over",
                                 confirm_descendants_stopped=True, tree=tree(),
                                 probe=probe({7777: "alive"}), now=later)

    def test_diagnose_names_the_blocking_precondition(self):
        self.reserve(resources=[f"machine:{self.machine}"], ttl_seconds=60)
        with self.registry() as registry:
            live = registry.diagnose()
            self.assertEqual(live["resources"][0]["status"], "live")
            self.assertFalse(live["resources"][0]["recoverable"])
            self.assertIn("lease has not expired", live["resources"][0]["blockers"])
            later = resources.utcnow() + timedelta(seconds=120)
            abandoned = registry.diagnose(now=later, tree=tree(descendants="unknown"))
        item, = abandoned["resources"]
        self.assertEqual(item["status"], "abandoned")
        self.assertTrue(item["recoverable"])
        self.assertIn("--confirm-descendants-stopped", item["blockers"][0])
        self.assertEqual(abandoned["stale"], [f"machine:{self.machine}"])

    # -- damaged state ---------------------------------------------------
    def test_malformed_registry_is_refused_not_repaired(self):
        for index, payload in enumerate((b"{not json", b'{"schema_version": 1}', b"[]")):
            with self.subTest(payload=payload):
                directory = self.root / f"damaged-{index}"
                with resources.open_registry(directory, create=True):
                    pass
                with private_file(directory / resources.FILE, write=True) as stream:
                    stream.seek(0)
                    stream.truncate()
                    stream.write(payload)
                with self.assertRaises(resources.ResourceError):
                    with resources.open_registry(directory):
                        pass
                with private_file(directory / resources.FILE) as stream:
                    self.assertEqual(stream.read(), payload)

    def test_registry_must_be_outside_a_working_tree(self):
        inside = self.root / "worktree"
        (inside / ".git").mkdir(parents=True)
        with self.assertRaises(PermissionError):
            with resources.open_registry(inside / "registry", create=True):
                pass


class PortProbeTests(unittest.TestCase):
    def test_probe_reports_a_bound_port_as_unavailable(self):
        import socket

        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            port = listener.getsockname()[1]
            self.assertFalse(resources.probe_port(port))
            self.assertFalse(resources.probe_port(f"localhost:{port}"))
        self.assertTrue(resources.probe_port(port))


if __name__ == "__main__":
    unittest.main()
