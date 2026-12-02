"""Installed driver acceptance with a real, owned synthetic stdio subprocess."""

from hashlib import sha256
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep
import unittest
from unittest.mock import PropertyMock, patch

from deskmate_formats.observer._private_storage import LockBusy
from deskmate_formats.supervisor.driver import (
    DriverError, _effective_policy, implementation_hashes, load_plan, preflight, prepare, read_record, reconcile_synthetic,
    run, status, verify_native, write_record,
)
from deskmate_formats.supervisor.ledger import open_ledger
from deskmate_formats.observer.events import encode_json
from test_supervisor_protocol import AVAILABLE


def await_evidence(directory, kind, *, timeout=10.0):
    """Wait for one durable evidence record, independent of owner liveness.

    A fast owner can finish and exit before this observer's next scan. Process
    exit is therefore not a stop condition for the wait; only the deadline is,
    and a missing record still fails the caller's assertion.
    """
    deadline = monotonic() + timeout
    while True:
        for path in sorted(Path(directory).glob("[0-9]*.json")):
            try:
                if read_record(path).get("kind") == kind:
                    return True
            except (ValueError, OSError):
                pass
        if monotonic() >= deadline:
            return False
        sleep(0.02)


@unittest.skipUnless(AVAILABLE, "requires supervisor extra and supported process identity")
class DriverTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.directory = self.root / "run"

    def prepare(self, mode="success", **kw):
        return prepare(self.directory, mode=mode, timeout=5, deadline=5, **kw)

    def test_prepare_status_help_and_import_have_no_child(self):
        with patch("subprocess.Popen", side_effect=AssertionError("unexpected launch")):
            token = self.prepare()
            view = status(self.directory)
            self.assertEqual(view["plan_sha256"], token)
            self.assertFalse(view["attempted"])
            self.assertEqual(view["operations"], [])
        for module in ("driver_cli", "bridge_cli"):
            result = subprocess.run([sys.executable, "-m", "deskmate_formats.supervisor." + module, "--help"],
                                    capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.directory / "evidence" / "peer.json").exists())

    def test_success_has_exact_operations_private_evidence_and_clean_exit(self):
        token = self.prepare()
        result = run(self.directory, authorization=token)
        self.assertEqual(result["state"], "completed", result)
        self.assertIn(result["child_status"], ("stopped", "not-found"))
        self.assertFalse(result["telemetry_failed"])
        self.assertEqual([(r["method"], r["state"], r["acknowledged"]) for r in result["operations"]],
                         [("thread/start", "completed", 1), ("turn/start", "completed", 1)])
        self.assertEqual(read_record(self.directory / "outcome.json"), result)
        self.assertIn(b"S0_CANARY_OK", b"".join(p.read_bytes() for p in (self.directory / "evidence").glob("*.json")))
        public = (self.directory / "spool" / "events.jsonl").read_bytes()
        for secret in (b"S0_CANARY_OK", b"test-thread", b"private-canary", str(self.root).encode()):
            self.assertNotIn(secret, public)
        state = (self.directory / "evidence" / "peer.json").read_bytes()
        self.assertEqual(len(read_record(self.directory / "evidence" / "peer.json")["turns"]), 1)
        with self.assertRaises(DriverError):
            run(self.directory, authorization=token)
        self.assertEqual((self.directory / "evidence" / "peer.json").read_bytes(), state)

    def test_durable_record_is_observed_after_its_writer_exits(self):
        """Regression: a fast owner must not skip the observer's evidence scan."""
        run_directory = self.root / "fast-owner"
        prepare(run_directory, mode="history-only", timeout=5, deadline=60)
        record = run_directory / "evidence" / "0001.json"
        subprocess.run([sys.executable, "-I", "-c",
                        "import sys; from pathlib import Path; "
                        "from deskmate_formats.supervisor.driver import write_record; "
                        "write_record(Path(sys.argv[1]), "
                        "{'kind': 'turn-result', 'value': {}})", str(record)],
                       check=True, timeout=30)
        # The writer has exited, so no process liveness remains to observe.
        self.assertTrue(record.is_file())
        self.assertTrue(await_evidence(run_directory / "evidence", "turn-result", timeout=5))
        self.assertFalse(await_evidence(run_directory / "evidence", "absent-kind", timeout=0.2))

    def test_missing_delayed_ack_never_replayed_and_unacknowledged_restart_stays_unresolved(self):
        for mode in ("lost-ack", "delayed-ack"):
            with self.subTest(mode=mode):
                directory = self.root / mode
                token = prepare(directory, mode=mode, timeout=5, deadline=0.1)
                result = run(directory, authorization=token)
                self.assertEqual(result["state"], "blocked")
                turn = result["operations"][-1]
                self.assertEqual((turn["state"], turn["acknowledged"], turn["turn_id"]),
                                 ("needs-reconciliation", 0, None))
                state_path = directory / "evidence" / "peer.json"
                before = state_path.read_bytes()
                self.assertEqual(len(json.loads(before)["turns"]), 1)
                reconciled = reconcile_synthetic(directory, authorization=token)
                self.assertEqual(reconciled[-1]["state"], "needs-reconciliation")
                self.assertEqual(state_path.read_bytes(), before)
                with self.assertRaises(DriverError):
                    run(directory, authorization=token)

    def test_unexpected_approvals_stale_ids_exit_and_unresolved_turn_block(self):
        for mode in ("driver-approval", "approval", "unknown-request", "mismatch", "duplicate", "eof", "normal", "stale-turn"):
            with self.subTest(mode=mode):
                directory = self.root / mode
                token = prepare(directory, mode=mode, timeout=1, deadline=0.1)
                result = run(directory, authorization=token)
                self.assertEqual(result["state"], "blocked", result)
                self.assertIn(result.get("child_status"), ("stopped", "not-found"))
                self.assertTrue(all(row["state"] not in ("running", "sent-unknown", "acknowledged")
                                    for row in result["operations"]))

    def test_restart_of_acknowledged_turn_uses_only_exact_history(self):
        token = self.prepare("history-only")
        run(self.directory, authorization=token)
        before = (self.directory / "evidence" / "peer.json").read_bytes()
        result = reconcile_synthetic(self.directory, authorization=token)
        self.assertEqual(result[-1]["state"], "completed")
        self.assertEqual(result[-1]["evidence"], "server-turn-history")
        self.assertEqual((self.directory / "evidence" / "peer.json").read_bytes(), before)

    def test_plan_grant_config_scratch_and_attempt_are_fail_closed(self):
        token = self.prepare()
        with self.assertRaises(DriverError):
            run(self.directory, authorization="0" * 64)
        (self.directory / "scratch" / "unexpected").touch()
        with self.assertRaises(DriverError):
            run(self.directory, authorization=token)
        (self.directory / "scratch" / "unexpected").unlink()
        write_record(self.directory / "attempt.json", {"crash": "before-child"})
        with patch("subprocess.Popen", side_effect=AssertionError("replayed child")), self.assertRaises(DriverError):
            run(self.directory, authorization=token)
        self.assertEqual(status(self.directory)["operations"], [])

    def test_configuration_edit_and_nonempty_run_refused(self):
        token = self.prepare()
        with self.assertRaises(DriverError):
            self.prepare()
        (self.directory / "codex-home" / "config.toml").write_bytes(b"changed")
        with self.assertRaises(DriverError):
            run(self.directory, authorization=token)

    def test_unpinned_native_is_never_executed_and_environment_is_allowlisted(self):
        with patch("subprocess.run", side_effect=AssertionError("executed unpinned input")):
            with self.assertRaises(DriverError):
                verify_native(sys.executable)
        with patch.dict("os.environ", {"86BOX_TOKEN": "private", "OPENAI_API_KEY": "private", "GIT_DIR": "private"}):
            self.prepare()
        plan, _ = load_plan(self.directory)
        self.assertFalse({"86BOX_TOKEN", "OPENAI_API_KEY", "GIT_DIR", "PATH"} & plan["env"].keys())

    def test_default_live_remains_blocked_despite_old_isolation_attestation(self):
        with patch("deskmate_formats.supervisor.driver.verify_native", return_value=str(Path(sys.executable).resolve())):
            token = prepare(self.directory, executable=sys.executable, model="operator-selected-placeholder", effort="low")
        with patch("deskmate_formats.supervisor.driver.AppServer", side_effect=AssertionError("live launch")):
            with self.assertRaises(DriverError):
                run(self.directory, authorization=token)
            with self.assertRaises(DriverError):
                reconcile_synthetic(self.directory, authorization=token)
            with patch("deskmate_formats.supervisor.driver.verify_native"), self.assertRaisesRegex(DriverError, "live launch blocked"):
                run(self.directory, authorization=token, isolation_reviewed=token)
            with patch("deskmate_formats.supervisor.driver.verify_native"):
                self.assertEqual(preflight(self.directory)["state"], "blocked")
        self.assertFalse(status(self.directory)["attempted"])

    def test_scratch_and_sanitized_environment_are_not_filesystem_containment(self):
        # Synthetic negative evidence: no private lab input is opened.
        marker = self.root / "outside-scratch.txt"
        marker.write_text("synthetic-outside-scratch", encoding="ascii")
        self.prepare()
        plan, _ = load_plan(self.directory)
        child = subprocess.run(
            [sys.executable, "-I", "-c", "from pathlib import Path; import sys; print(Path(sys.argv[1]).read_text())", str(marker)],
            env=plan["env"], cwd=self.directory / "scratch", capture_output=True, timeout=5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self.assertEqual(child.returncode, 0)
        self.assertEqual(child.stdout.strip(), b"synthetic-outside-scratch")

    def test_preflight_never_launches_and_reports_requested_not_effective(self):
        self.prepare()
        with patch("subprocess.Popen", side_effect=AssertionError("unexpected child")):
            report = preflight(self.directory)
        self.assertEqual(report["state"], "synthetic-only")
        self.assertEqual(report["app_server_launches"], 0)
        self.assertIn("unverified", report["effective_codex_configuration"])
        self.assertTrue(all(report["checks"].values()))
        (self.directory / "codex-home" / "config.toml").write_bytes(b"changed")
        self.assertEqual(preflight(self.directory)["state"], "blocked")

    def test_dependency_drift_blocks_before_launch(self):
        token = self.prepare()
        hashes = implementation_hashes()
        self.assertIn("observer/_private_storage.py", hashes)
        hashes["observer/_private_storage.py"] = "0" * 64
        with patch("deskmate_formats.supervisor.driver.implementation_hashes", return_value=hashes), \
                patch("subprocess.Popen", side_effect=AssertionError("unexpected child")), self.assertRaises(DriverError):
            run(self.directory, authorization=token)

    def test_effort_and_approval_reviewer_drift_block_before_turn(self):
        for mode in ("unsafe-effort", "unsafe-reviewer"):
            with self.subTest(mode=mode):
                directory = self.root / mode
                token = prepare(directory, mode=mode, timeout=2)
                result = run(directory, authorization=token)
                self.assertEqual(result["state"], "blocked")
                self.assertEqual([r["method"] for r in result["operations"]], ["thread/start"])
                self.assertEqual(read_record(directory / "evidence" / "peer.json")["turns"], [])

    def test_thread_start_must_be_empty_and_persistent(self):
        scratch = self.root / "scratch"
        policy = {"cwd": str(scratch), "approvalPolicy": "never", "sandbox": {"type": "readOnly"},
                  "model": "synthetic", "modelProvider": "synthetic", "approvalsReviewer": "user",
                  "reasoningEffort": "low", "thread": {"ephemeral": False, "turns": []}}
        _effective_policy(policy, {"kind": "synthetic"}, scratch)
        for thread in ({"ephemeral": True, "turns": []},
                       {"ephemeral": False, "turns": [{"id": "pre-existing", "status": "completed", "items": []}]}):
            with self.subTest(thread=thread), self.assertRaises(DriverError):
                _effective_policy(policy | {"thread": thread}, {"kind": "synthetic"}, scratch)

    def test_non_canary_items_and_incomplete_history_never_pass(self):
        for mode in ("web-tool", "image-tool", "hook-item", "terminal-tool", "history-tool",
                     "history-sentinel", "history-not-loaded", "history-extra-turn", "history-cursor",
                     "malformed", "oversized", "partial", "duplicate-terminal", "restart-terminal"):
            with self.subTest(mode=mode):
                directory = self.root / mode
                # These cases test rejection, not startup timing. Keep enough
                # handshake margin for the Windows host under concurrent I/O.
                token = prepare(directory, mode=mode, timeout=5, deadline=0.3)
                result = run(directory, authorization=token)
                self.assertEqual(result["state"], "blocked", result)
                self.assertIn(result.get("child_status"), ("stopped", "not-found"), result)
                self.assertNotIn(b"private-canary", (directory / "spool" / "events.jsonl").read_bytes())

    def test_teardown_timeout_is_durable_blocked_even_after_terminal_success(self):
        from deskmate_formats.supervisor.protocol import AppServer
        close = AppServer.close
        def close_then_timeout(client):
            close(client)  # Keep the synthetic child cleaned up.
            raise subprocess.TimeoutExpired("private-command", 2)
        token = self.prepare()
        with patch.object(AppServer, "close", close_then_timeout):
            result = run(self.directory, authorization=token)
        self.assertEqual(result["state"], "blocked")
        self.assertEqual(result["reason"], "child-teardown-failed")
        self.assertEqual(status(self.directory)["outcome"], result)

    def test_stale_process_identity_cannot_report_success(self):
        token = self.prepare()
        with patch("deskmate_formats.supervisor.driver.verify_process", return_value="identity-mismatch"):
            result = run(self.directory, authorization=token)
        self.assertEqual(result["state"], "blocked")
        self.assertEqual(result["reason"], "child-exit-not-verified")

    def test_a_reaped_child_outranks_a_timeout_sample_of_the_same_instance(self):
        """Regression: verify_process can time out while the child's exit exists.

        Windows publishes a child's exit status before it signals the process
        object, so the fresh-handle sample can answer ``alive`` for the instance
        this run created and reaped. The owner's own exit status is the earlier
        and stronger fact, and the raw sample stays in the record.
        """
        token = self.prepare()
        with patch("deskmate_formats.supervisor.driver.verify_process", return_value="alive"):
            result = run(self.directory, authorization=token)
        self.assertEqual(result["state"], "completed", result)
        self.assertEqual(result["child_status"], "stopped")
        observation = result["child_observation"]
        self.assertEqual((observation["sample"], observation["rule"]),
                         ("alive", "parent-exit-status-precedes-object-signal"))
        self.assertIsInstance(observation["exit_status"], int)
        self.assertEqual(read_record(self.directory / "outcome.json"), result)

    def test_a_timeout_without_an_exit_status_still_blocks(self):
        """Negative control: the sample alone still fails closed."""
        from deskmate_formats.supervisor.protocol import AppServer
        token = self.prepare()
        with patch.object(AppServer, "child_exit_status", new_callable=PropertyMock, return_value=None), \
             patch("deskmate_formats.supervisor.driver.verify_process", return_value="alive"):
            result = run(self.directory, authorization=token)
        self.assertEqual(result["state"], "blocked", result)
        self.assertEqual((result["reason"], result["child_status"]),
                         ("child-exit-not-verified", "alive"))
        self.assertNotIn("child_observation", result)

    def test_effective_policy_drift_blocks_before_model_input(self):
        token = self.prepare("unsafe-policy")
        result = run(self.directory, authorization=token)
        self.assertEqual(result["state"], "blocked")
        self.assertEqual([row["method"] for row in result["operations"]], ["thread/start"])
        self.assertEqual(json.loads((self.directory / "evidence" / "peer.json").read_bytes())["turns"], [])

    def test_reconciliation_refuses_a_live_old_process_claim(self):
        token = self.prepare()
        run(self.directory, authorization=token)
        with patch("deskmate_formats.supervisor.driver.verify_process", return_value="alive"):
            with self.assertRaises(DriverError):
                reconcile_synthetic(self.directory, authorization=token)

    def test_offline_status_does_not_modify_operation_bytes(self):
        token = self.prepare()
        run(self.directory, authorization=token)
        path = self.directory / "receipts" / "operations.sqlite3"
        before = sha256(path.read_bytes()).digest()
        status(self.directory)
        self.assertEqual(sha256(path.read_bytes()).digest(), before)
        with open_ledger(self.directory / "receipts") as ledger:
            self.assertEqual(len(ledger.sessions()), 1)

    def test_owner_termination_leaves_permanent_fence_and_read_only_restart(self):
        token = prepare(self.directory, mode="history-only", timeout=5, deadline=60)
        owner = subprocess.Popen([sys.executable, "-I", "-m", "deskmate_formats.supervisor.driver_cli",
                                  "--run", str(self.directory), "synthetic", "--authorize-plan", token],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        observed = False
        try:
            observed = await_evidence(self.directory / "evidence", "turn-result")
            self.assertTrue(observed, "owner never durably observed acknowledgement")
        finally:
            if owner.poll() is None:
                owner.kill()  # Retained synthetic owner handle only.
            owner.wait(timeout=5)
        # Windows can signal process exit just before releasing its file locks.
        # Poll this read-only observation; never retry a dispatch or mutation.
        deadline = monotonic() + 5
        while True:
            try:
                view = status(self.directory)
                break
            except LockBusy:
                if monotonic() >= deadline:
                    raise
                sleep(0.02)
        self.assertTrue(view["attempted"])
        self.assertIsNone(view["outcome"])
        before = (self.directory / "evidence" / "peer.json").read_bytes()
        with self.assertRaises(DriverError):
            run(self.directory, authorization=token)
        from deskmate_formats.observer.process_health import verify_process
        with open_ledger(self.directory / "receipts") as ledger:
            _, pid, stamp = ledger.sessions()[0]
        deadline = monotonic() + 5
        while verify_process(pid, stamp) == "alive" and monotonic() < deadline:
            sleep(0.02)
        result = reconcile_synthetic(self.directory, authorization=token)
        self.assertEqual(result[-1]["state"], "completed")
        self.assertEqual((self.directory / "evidence" / "peer.json").read_bytes(), before)


@unittest.skipUnless(AVAILABLE, "requires supervisor extra and supported process identity")
class ExperimentalLabTests(unittest.TestCase):
    """Run the production live path; replace only native identity and child image.

    No validation or launch gate is mocked. The child is the real stdio peer,
    reporting the live model/provider from the prepared config. Never run Codex.
    """

    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.directory = self.root / "run"
        self.auth = self.root / "existing-auth.json"
        self.auth.write_bytes(b'{"auth_mode":"apikey","OPENAI_API_KEY":"synthetic-not-a-key"}\n')
        self.auth.chmod(0o600)
        self.native = self.enterContext(patch("deskmate_formats.supervisor.driver.verify_native",
                                             return_value=str(Path(sys.executable).resolve())))
        self.mode = "success"
        self.launches = []
        popen = subprocess.Popen

        def synthetic_image(argv, **kwargs):
            self.assertEqual(argv, [str(Path(sys.executable).resolve()), "app-server", "--listen", "stdio://"])
            self.launches.append(argv)
            return popen([sys.executable, "-I", "-m", "deskmate_formats.supervisor.synthetic_peer",
                          str(self.directory / "evidence" / "peer.json"), self.mode, "--live-policy"], **kwargs)

        self.enterContext(patch("subprocess.Popen", side_effect=synthetic_image))

    def prepare(self, **kwargs):
        return prepare(self.directory, executable=sys.executable, model="synthetic-live-model", effort="low",
                       timeout=5, deadline=5, auth_file=self.auth, profile="experimental-lab", **kwargs)

    def execute(self, token):
        return run(self.directory, authorization=token, lab_risk_ack=token)

    def methods(self):
        return read_record(self.directory / "evidence" / "peer.requests.json")

    def test_lab_gate_passes_full_live_path_once_with_separate_grants(self):
        token = self.prepare()
        before = self.auth.read_bytes()
        self.assertEqual(preflight(self.directory)["state"], "experimental-lab-awaiting-authorization")
        plan = status(self.directory)["plan"]
        self.assertEqual(plan["profile"], "experimental-lab")
        self.assertNotIn("synthetic-not-a-key", json.dumps(plan))
        self.assertEqual((self.directory / "codex-home" / "auth.json").read_bytes(), before)
        self.assertEqual(self.launches, [])
        result = self.execute(token)
        self.assertEqual(result["state"], "completed", result)
        self.assertEqual(result["profile"], "experimental-lab")
        self.assertIn(result["child_status"], ("stopped", "not-found"))
        self.assertEqual(self.methods(), ["initialize", "initialized", "thread/start", "turn/start",
                                          "thread/read", "thread/turns/list"])
        self.assertEqual([r["operation_id"] for r in result["operations"]],
                         [plan["run_id"] + ".thread", plan["run_id"] + ".turn"])
        self.assertEqual(read_record(self.directory / "attempt.json")["lab_risk_ack"], token)
        self.assertEqual(self.auth.read_bytes(), before)
        with self.assertRaises(DriverError):
            self.execute(token)
        with self.assertRaises(DriverError):
            reconcile_synthetic(self.directory, authorization=token)
        self.assertEqual(len(self.launches), 1)

    def test_absent_mismatched_or_stale_grants_never_launch(self):
        token = self.prepare()
        for authorization, risk in ((None, None), (None, token), ("0" * 64, token),
                                    (token, None), (token, "0" * 64)):
            with self.subTest(authorization=authorization, risk=risk), self.assertRaises(DriverError):
                run(self.directory, authorization=authorization, lab_risk_ack=risk, isolation_reviewed=token)
        # Changing an otherwise valid plan invalidates both old grants.
        plan, _ = load_plan(self.directory)
        plan["model"] = "changed-model"
        (self.directory / "plan.json").write_bytes(encode_json(plan))
        with self.assertRaises(DriverError):
            self.execute(token)
        self.assertEqual(self.launches, [])
        self.assertFalse(status(self.directory)["attempted"])

    def test_readonly_policy_representations_reach_turn_and_history(self):
        for mode, sandbox in (("success", {"type": "readOnly", "networkAccess": False}),
                              ("readonly-implicit", {"type": "readOnly"})):
            with self.subTest(mode=mode):
                self.directory = self.root / mode
                self.mode = mode
                token = self.prepare()
                count = len(self.launches)
                result = self.execute(token)
                self.assertEqual(result["state"], "completed", result)
                self.assertEqual(self.methods(), ["initialize", "initialized", "thread/start", "turn/start",
                                                  "thread/read", "thread/turns/list"])
                replies = [read_record(p)["value"] for p in (self.directory / "evidence").glob("[0-9]*.json")
                           if read_record(p)["kind"] == "thread-result"]
                self.assertEqual([reply["sandbox"] for reply in replies], [sandbox])
                self.assertIn(result["child_status"], ("stopped", "not-found"))
                with self.assertRaises(DriverError):
                    self.execute(token)
                self.assertEqual(len(self.launches), count + 1)

    def test_invalid_sandbox_and_unrelated_policy_drift_stop_before_turn(self):
        for mode in ("network-enabled", "network-string", "network-zero", "network-one", "network-null",
                     "sandbox-other", "sandbox-extra", "unsafe-model", "unsafe-provider", "unsafe-cwd",
                     "unsafe-policy", "unsafe-reviewer", "unsafe-effort", "ephemeral-thread", "nonempty-thread"):
            with self.subTest(mode=mode):
                self.directory = self.root / mode
                self.mode = mode
                token = self.prepare()
                result = self.execute(token)
                self.assertEqual(result["state"], "blocked", result)
                self.assertEqual(self.methods(), ["initialize", "initialized", "thread/start"])
                self.assertEqual([r["method"] for r in result["operations"]], ["thread/start"])
                self.assertEqual(read_record(self.directory / "evidence" / "peer.json")["turns"], [])
                # A schema-invalid response invalidates the transport session.
                expected_error = "TransportError" if mode in {
                    "network-string", "network-zero", "network-one", "network-null"} else "DriverError"
                self.assertEqual(result["error_type"], expected_error, result)
                self.assertIn(result["child_status"], ("stopped", "not-found"))
                count = len(self.launches)
                with self.assertRaises(DriverError):
                    self.execute(token)
                self.assertEqual(len(self.launches), count)

    def test_unsupported_and_default_profiles_refuse_even_matching_grants(self):
        self.prepare()
        for profile in (None, "default", "unknown", "synthetic"):
            plan, _ = load_plan(self.directory)
            plan["profile"] = profile
            (self.directory / "plan.json").write_bytes(encode_json(plan))
            token = status(self.directory)["plan_sha256"]
            with self.subTest(profile=profile), self.assertRaises(DriverError):
                self.execute(token)
        self.assertEqual(self.launches, [])
        self.assertFalse(status(self.directory)["attempted"])

    def test_profile_preparation_requires_explicit_native_and_existing_auth(self):
        for kwargs in ({"profile": "experimental-lab"}, {"profile": "unknown"},
                       {"profile": "synthetic", "executable": sys.executable},
                       {"profile": "experimental-lab", "executable": sys.executable}):
            with self.subTest(kwargs=kwargs), self.assertRaises(DriverError):
                prepare(self.directory, **kwargs)
        self.assertFalse(self.directory.exists())

    def test_authentication_drift_and_live_s2_are_refused_before_launch(self):
        with self.assertRaisesRegex(DriverError, "S2 live dispatch is disabled"):
            self.prepare(binding={"queue_id": "synthetic"})
        token = self.prepare()
        (self.directory / "codex-home" / "auth.json").write_bytes(b"changed")
        self.assertEqual(preflight(self.directory)["state"], "blocked")
        with self.assertRaisesRegex(DriverError, "authentication changed"):
            self.execute(token)
        self.assertEqual(self.launches, [])

    def test_live_cli_requires_both_grants_and_runs_same_production_path(self):
        from deskmate_formats.supervisor.driver_cli import main
        with redirect_stdout(StringIO()) as output:
            self.assertEqual(main(["--run", str(self.directory), "prepare", "--profile", "experimental-lab",
                                   "--executable", sys.executable, "--model", "synthetic-live-model", "--effort", "low",
                                   "--auth-file", str(self.auth)]), 0)
        token = json.loads(output.getvalue())["plan_sha256"]
        prefix = ["--run", str(self.directory), "live", "--authorize-live-plan", token]
        with redirect_stdout(StringIO()), self.assertRaises(SystemExit) as error:
            main(prefix)
        self.assertEqual(error.exception.code, 2)
        self.assertEqual(self.launches, [])
        with redirect_stdout(StringIO()) as output:
            self.assertEqual(main(prefix + ["--accept-lab-risk", token]), 0)
        self.assertEqual(json.loads(output.getvalue())["state"], "completed")
        self.assertEqual(len(self.launches), 1)

    def test_lost_acknowledgment_never_launches_or_sends_again(self):
        for mode, expected in (("thread-lost-ack", ["thread/start"]),
                               ("lost-ack", ["thread/start", "turn/start"]),
                               ("delayed-ack", ["thread/start", "turn/start"])):
            with self.subTest(mode=mode):
                self.directory = self.root / mode
                self.mode = mode
                token = self.prepare()
                result = self.execute(token)
                self.assertEqual(result["state"], "blocked", result)
                self.assertEqual(self.methods()[2:], expected)
                self.assertEqual(result["operations"][-1]["state"], "needs-reconciliation")
                self.assertEqual(result["operations"][-1]["acknowledged"], 0)
                count = len(self.launches)
                with self.assertRaises(DriverError):
                    self.execute(token)
                self.assertEqual(len(self.launches), count)
                self.assertIn(result["child_status"], ("stopped", "not-found"))

    def test_live_path_rejects_terminal_history_sentinel_approvals_and_policy_drift(self):
        for mode in ("bad-sentinel", "history-only", "history-sentinel", "history-tool", "history-extra-turn",
                     "history-not-loaded", "history-cursor", "stale-turn", "duplicate-terminal",
                     "driver-approval", "unsafe-effort", "unsafe-reviewer", "unsafe-policy", "web-tool"):
            with self.subTest(mode=mode):
                self.directory = self.root / mode
                self.mode = mode
                token = self.prepare()
                result = self.execute(token)
                self.assertEqual(result["state"], "blocked", result)
                self.assertIn(result["child_status"], ("stopped", "not-found"))
                self.assertLessEqual(self.methods().count("thread/start"), 1)
                self.assertLessEqual(self.methods().count("turn/start"), 1)
                self.assertNotIn(None, self.methods())  # No approval response was sent.

    def test_constructor_failure_leaves_incomplete_evidence_and_permanent_fence(self):
        self.mode = "wrong-version"
        token = self.prepare()
        result = self.execute(token)
        self.assertEqual(result["state"], "blocked")
        self.assertEqual(result["operations"], [])
        self.assertNotIn("child_status", result)  # No completed constructor/claim returned.
        self.assertTrue(status(self.directory)["attempted"])
        with self.assertRaises(DriverError):
            self.execute(token)
        self.assertEqual(len(self.launches), 1)

    def test_live_teardown_failure_is_blocked_and_recorded(self):
        from deskmate_formats.supervisor.protocol import AppServer
        close = AppServer.close

        def close_then_timeout(client):
            close(client)
            raise subprocess.TimeoutExpired("synthetic", 2)

        token = self.prepare()
        with patch.object(AppServer, "close", close_then_timeout):
            result = self.execute(token)
        self.assertEqual(result["state"], "blocked")
        self.assertEqual(result["reason"], "child-teardown-failed")
        self.assertEqual(status(self.directory)["outcome"], result)
