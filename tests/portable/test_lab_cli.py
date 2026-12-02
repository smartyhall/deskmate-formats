"""The deskmate-lab command line, exercised as a real subprocess.

No emulator is started and no 86Box executable is needed. The launch tests stop at
the refusals that a campaign actually hits first: an unowned reservation, a busy
port, and a machine directory that has not been cloned yet.
"""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest import mock

from deskmate_formats.lab import launch, resources

SRC = Path(__file__).resolve().parents[2] / "src"
TOKEN = "cli-controller-token-" + "z" * 24


def strings(value):
    """Every string in a decoded JSON document, without escaping surprises."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def leaks(payload, needle):
    return any(needle in item for item in strings(payload))


class CliCase(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.directory = self.root / "registry"
        self.evidence = self.root / "evidence"
        self.token_file = self.root / "controller.token"
        self.environment = dict(os.environ)
        self.environment["PYTHONPATH"] = os.pathsep.join(
            [str(SRC)] + ([self.environment["PYTHONPATH"]]
                          if self.environment.get("PYTHONPATH") else []))

    def cli(self, *arguments, registry=True):
        command = [sys.executable, "-m", "deskmate_formats.lab.cli"]
        if registry:
            command += ["--registry", str(self.directory)]
        completed = subprocess.run(command + list(arguments), capture_output=True,
                                   text=True, env=self.environment, timeout=120)
        return completed

    def ok(self, *arguments, registry=True):
        completed = self.cli(*arguments, registry=registry)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        return json.loads(completed.stdout)

    def refuses(self, *arguments, registry=True):
        completed = self.cli(*arguments, registry=registry)
        self.assertEqual(completed.returncode, 2, completed.stdout + completed.stderr)
        return completed.stderr

    def bootstrap(self):
        self.ok("init")
        self.ok("register", "alpha", "--owner", "Campaign A", "--provider", "freebuff",
                "--branch", "freebuff/alpha", "--worktree", str(self.root / "wt-alpha"),
                "--purpose", "Synthetic CLI test")
        created = self.ok("controller", "create", "--campaign", "alpha",
                          "--label", "conversation", "--token-out", str(self.token_file))
        return created["controller"]

    def reserve_instances(self, machine_names=("one",), ports=(8761,)):
        arguments = ["reserve", "--campaign", "alpha", "--controller", self.controller,
                     "--token-file", str(self.token_file), "--purpose", "Two stations",
                     "--evidence", str(self.evidence)]
        for name, port in zip(machine_names, ports):
            arguments += ["--instance", f"{name}={self.root / name}@{port}"]
        return self.ok(*arguments)

    # -- the documented lifecycle ---------------------------------------
    def test_full_lifecycle_without_an_emulator(self):
        self.controller = self.bootstrap()
        self.assertTrue(self.token_file.is_file())
        self.assertGreaterEqual(len(self.token_file.read_text(encoding="utf-8")), 32)
        reservation = self.reserve_instances(("one", "two"), (8761, 8762))
        self.assertEqual(reservation["kind"], "instances")
        self.assertEqual([item["name"] for item in reservation["instances"]], ["one", "two"])

        listing = self.ok("list")
        self.assertEqual(len(listing["reservations"]), 1)
        self.assertEqual(listing["active_instances"], 2)
        self.assertFalse(leaks(listing, str(self.root)),
                         "the public projection leaked a private locator")
        private = self.ok("list", "--private")
        machines = [row["machine"] for item in private["reservations"]
                    for row in item["instances"]]
        self.assertIn(str(self.root / "one"), machines)

        status = self.ok("status", "--reservation", reservation["reservation"])
        self.assertEqual([item["state"] for item in status["instances"]],
                         ["reserved", "reserved"])
        self.assertTrue(all(item["process"] is None for item in status["instances"]))

        renewed = self.ok("renew", "--campaign", "alpha", "--controller", self.controller,
                          "--token-file", str(self.token_file),
                          "--reservation", reservation["reservation"], "--ttl", "600")
        self.assertEqual(renewed["reservation"], reservation["reservation"])

        exported = self.root / "receipt.json"
        self.ok("export", "--output", str(exported))
        receipt = json.loads(exported.read_text(encoding="utf-8"))
        self.assertFalse(leaks(receipt, str(self.root)),
                         "the exported receipt leaked a private locator")
        self.assertIn("8761", "".join(strings(receipt)))

        released = self.ok("release", "--campaign", "alpha", "--controller", self.controller,
                           "--token-file", str(self.token_file),
                           "--reservation", reservation["reservation"],
                           "--reason", "exploratory reservation, never launched")
        self.assertEqual(len(released["resources"]), 11)
        self.assertEqual(self.ok("list")["reservations"], [])

    def test_the_token_is_never_printed(self):
        self.controller = self.bootstrap()
        token = self.token_file.read_text(encoding="utf-8")
        captured = [self.cli("controller", "list", "--campaign", "alpha").stdout,
                    self.cli("list").stdout,
                    self.cli("list", "--private").stdout]
        reservation = self.reserve_instances()
        captured.append(self.cli("status", "--reservation", reservation["reservation"]).stdout)
        captured.append(self.cli("diagnose").stdout)
        for output in captured:
            self.assertNotIn(token, output)

    def test_exclusive_host_reservation_is_reported_separately(self):
        self.controller = self.bootstrap()
        quiet = self.ok("reserve-host", "--campaign", "alpha", "--controller", self.controller,
                        "--token-file", str(self.token_file),
                        "--purpose", "Quiet-host timing baseline")
        self.assertEqual((quiet["kind"], quiet["host"]), ("exclusive-host", "local"))
        listing = self.ok("list")
        self.assertEqual(listing["reservations"][0]["kind"], "exclusive-host")
        self.assertIn("host:local", listing["reservations"][0]["resources"][0]["resource"])

    def test_instructions_refused_with_actionable_diagnostics(self):
        self.controller = self.bootstrap()
        self.refuses("reserve", "--campaign", "alpha", "--controller", self.controller,
                     "--token-file", str(self.root / "missing.token"),
                     "--purpose", "p", "--resource", "port:8700")
        wrong = self.root / "wrong.token"
        wrong.write_text("w" * 40, encoding="utf-8")
        message = self.refuses("reserve", "--campaign", "alpha", "--controller", self.controller,
                               "--token-file", str(wrong), "--purpose", "p",
                               "--resource", "port:8700")
        self.assertIn("OwnershipError", message)
        self.refuses("reserve", "--campaign", "alpha", "--controller", self.controller,
                     "--token-file", str(self.token_file), "--purpose", "p",
                     "--instance", "bad-specification")
        self.refuses("release", "--campaign", "alpha", "--controller", self.controller,
                     "--token-file", str(self.token_file), "--reservation", "res-nonesuch",
                     "--reason", "no such reservation")
        self.refuses("status", "--reservation", "res-nonesuch")

    def test_concurrency_limit_refusal_names_the_configuration_command(self):
        self.controller = self.bootstrap()
        self.ok("config", "set", "--max-concurrent-instances", "1")
        self.assertEqual(self.ok("config", "get")["max_concurrent_instances"], 1)
        self.reserve_instances(("one",), (8761,))
        message = self.refuses("reserve", "--campaign", "alpha", "--controller", self.controller,
                               "--token-file", str(self.token_file), "--purpose", "second",
                               "--evidence", str(self.evidence),
                               "--instance", f"two={self.root / 'two'}@8762")
        self.assertIn("lab config set", message)


class LaunchIntegrationCase(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.directory = self.root / "registry"
        self.evidence = self.root / "evidence"
        self.machine = self.root / "machine"
        self.machine.mkdir()
        self.reservation = self.alpha = self.controller = None
        with resources.open_registry(self.directory, create=True) as registry:
            registry.register_campaign("alpha", owner="A", provider="freebuff",
                                       branch="freebuff/alpha",
                                       worktree=str(self.root / "wt"),
                                       purpose="Synthetic launch test")
            self.controller = registry.register_controller("alpha", label="a", token=TOKEN).id
            self.reservation = registry.reserve(
                "alpha", self.controller, TOKEN, kind="instances", purpose="launch probe",
                instances=[{"name": "one", "machine": str(self.machine), "port": 8799,
                            "evidence": str(self.evidence)}])

    def test_verify_instance_is_read_only_and_token_free(self):
        check = launch.verify_instance(self.directory, self.reservation.id, "one")
        self.assertEqual((check["state"], check["port"]), ("reserved", 8799))
        self.assertEqual(Path(check["machine"]), self.machine)
        with resources.open_registry(self.directory) as registry:
            self.assertEqual(registry.reservations(campaign="alpha")[0].instances["one"].state,
                             "reserved")

    def test_verify_instance_refuses_another_controller(self):
        with self.assertRaises(launch.LaunchError):
            launch.verify_instance(self.directory, self.reservation.id, "one",
                                   controller="ctl-other")
        with self.assertRaises(launch.LaunchError):
            launch.verify_instance(self.directory, self.reservation.id, "two")

    def test_launch_refuses_an_uncloned_machine_before_claiming_to_start(self):
        token_file = self.root / "token"
        token_file.write_text(TOKEN, encoding="utf-8")
        missing = self.root / "not-cloned"
        with resources.open_registry(self.directory) as registry:
            registry.release(self.reservation.id, campaign="alpha", controller=self.controller,
                             token=TOKEN, reason="replace with a missing machine")
            reservation = registry.reserve(
                "alpha", self.controller, TOKEN, kind="instances", purpose="missing machine",
                instances=[{"name": "one", "machine": str(missing), "port": 8798,
                            "evidence": str(self.evidence)}])
        with self.assertRaises(launch.LaunchError) as caught:
            launch.launch(self.directory, campaign="alpha", controller=self.controller,
                          token_file=token_file, reservation=reservation.id, instance="one")
        self.assertIn("does not exist", str(caught.exception))
        with resources.open_registry(self.directory) as registry:
            # Nothing was attempted, so the instance is still reserved rather than
            # marked failed: a claim of failure would describe an attempt that did
            # not happen.
            self.assertEqual(registry.instance_status(reservation.id, "one")["state"],
                             "reserved")

    def test_launch_refuses_a_busy_port_before_starting_anything(self):
        import socket

        token_file = self.root / "token"
        token_file.write_text(TOKEN, encoding="utf-8")
        second = self.root / "machine-two"
        second.mkdir()
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 8797))
            listener.listen()
            with resources.open_registry(self.directory) as registry:
                reservation = registry.reserve(
                    "alpha", self.controller, TOKEN, kind="instances",
                    purpose="busy port",
                    instances=[{"name": "two", "machine": str(second), "port": 8797,
                                "evidence": str(self.evidence)}])
            with self.assertRaises(launch.LaunchError) as caught:
                launch.launch(self.directory, campaign="alpha", controller=self.controller,
                              token_file=token_file, reservation=reservation.id,
                              instance="two")
        self.assertIn("not available", str(caught.exception))
        with resources.open_registry(self.directory) as registry:
            # A failed probe leaves the instance reserved, not failed: nothing was
            # attempted, so no state transition is claimed.
            self.assertEqual(registry.instance_status(reservation.id, "two")["state"],
                             "reserved")

    def test_launch_resolves_the_default_registry_for_the_launcher_command(self):
        """A launch without ``--registry`` must reach the launcher with a real path.

        The default registry was resolved for authentication but not for the
        launcher argument, so the instance was marked ``starting`` and the command
        was then built from ``Path(None)``. That raised above ``Popen``, held six
        leases with no process to verify and left the reservation releasable only
        by an operator attestation. The regression asserts the resolved directory
        reaches the launcher, so the failure cannot return as a stuck instance.
        """
        token_file = self.root / "token"
        token_file.write_text(TOKEN, encoding="utf-8")
        recorded = {}

        def fake_run(command, **_options):
            recorded["command"] = command
            return SimpleNamespace(returncode=1, stdout="", stderr="synthetic")

        environment = {"DESKMATE_LAB_REGISTRY": str(self.directory)}
        fake_subprocess = SimpleNamespace(run=fake_run)
        with mock.patch.dict(os.environ, environment), \
                mock.patch.object(launch, "subprocess", fake_subprocess):
            with self.assertRaises(launch.LaunchError):
                launch.launch(None, campaign="alpha", controller=self.controller,
                              token_file=token_file, reservation=self.reservation.id,
                              instance="one")
        command = recorded["command"]
        resolved = Path(command[command.index("--lab-registry") + 1])
        self.assertEqual(resolved, self.directory)
        with resources.open_registry(self.directory) as registry:
            state = registry.instance_status(self.reservation.id, "one")["state"]
        self.assertEqual(state, "uncertain",
                         "a launch that may have spawned keeps its claims")

    def test_shutdown_refuses_an_instance_that_was_never_launched(self):
        token_file = self.root / "token"
        token_file.write_text(TOKEN, encoding="utf-8")
        with self.assertRaises(launch.LaunchError) as caught:
            launch.shutdown(self.directory, campaign="alpha", controller=self.controller,
                            token_file=token_file, reservation=self.reservation.id,
                            instance="one")
        self.assertIn("never launched", str(caught.exception))

    @unittest.skipUnless(os.name == "nt", "the launcher targets Windows")
    def test_readiness_retries_a_transient_transport_timeout(self):
        """A starting emulator's socket timeout must not abort the readiness wait.

        Under three concurrent cold launches the automation server accepted the
        connection but did not answer inside the client's three-second bound. The
        timeout escaped the narrow retry list, the launch was recorded
        ``startup_failed`` and its instance settled ``uncertain`` while the emulator
        was in fact running and held. Retrying a transient transport failure until
        the readiness deadline is what makes concurrent launches reliable; a real
        failure still ends the wait through the deadline or an exited process.
        """
        from deskmate_formats.lab import launcher

        machine = self.root / "ready-machine"
        machine.mkdir()
        (machine / "86box.cfg").write_text("[General]\nmachine = tandy1000rsx\n",
                                           encoding="utf-8")
        executable = self.root / "86Box.exe"
        executable.write_bytes(b"stub")
        runtime = self.root / "runtime"
        runtime.mkdir()
        receipt_path = self.root / "receipt.json"
        attempts = {"count": 0}

        class FakeProcess:
            pid = 4242

            def __init__(self):
                # The real emulator creates its automation token as it binds; the
                # readiness loop gates on that file before it connects.
                (machine / "automation.token").write_text("a" * 64, encoding="ascii")

            def poll(self):
                return None

        class FakeClient:
            def __init__(self, *_arguments, **_options):
                attempts["count"] += 1
                if attempts["count"] == 1:
                    raise TimeoutError("timed out")

            def __enter__(self):
                return self

            def __exit__(self, *_exception):
                return False

            def status(self):
                return {"held": True, "paused": False, "ms": 0}

            def info(self):
                return {"serial": []}

        window = {"session_id": 1, "windows": [{"hwnd": 1, "title": "c1 - 86Box 7.0",
                                                 "visible": True, "bounds": [0, 0, 720, 400],
                                                 "capture_hwnd": 0}],
                  "cursor_clip": None, "foreground_hwnd": 0}
        fake_launcher = SimpleNamespace(subprocess=SimpleNamespace(
            Popen=lambda *_a, **_k: FakeProcess(),
            STARTUPINFO=lambda: SimpleNamespace(dwFlags=0, wShowWindow=0),
            STARTF_USESHOWWINDOW=1, DEVNULL=subprocess.DEVNULL,
            STDOUT=subprocess.STDOUT),
            Client=FakeClient, windows_state=lambda _pid: window,
            ROOT=None, MODES=launcher.MODES)
        with mock.patch.object(launcher, "subprocess", fake_launcher.subprocess), \
                mock.patch.object(launcher, "Client", FakeClient), \
                mock.patch.object(launcher, "windows_state", fake_launcher.windows_state), \
                mock.patch.object(launcher, "ROOT", None):
            _path, receipt = launcher.launch(
                executable, machine, runtime, mode="visible", port=8796, seed=1,
                timeout=5, receipt_target=receipt_path)
        self.assertEqual(receipt["state"], "ready")
        self.assertEqual(attempts["count"], 2, "the transient timeout was retried once")

    def test_launcher_requires_all_three_ownership_arguments(self):
        completed = subprocess.run(
            [sys.executable, str(SRC.parent / "tools" / "86box_launch.py"),
             "--machine", str(self.machine), "--lab-reservation", "res-x"],
            capture_output=True, text=True)
        self.assertEqual(completed.returncode, 2)
        self.assertIn("must be given together", completed.stderr)


if __name__ == "__main__":
    unittest.main()
