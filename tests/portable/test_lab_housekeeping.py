"""Synthetic tests for classified inventory and guarded cleanup plans."""

import hashlib
import json
import os
import stat
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from tools import lab_housekeeping, lab_storage


class HousekeepingTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def write(self, relative, content=b"x"):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def test_inventory_classifies_and_confirms_duplicates_by_content(self):
        first = self.write("media/source.bin", b"same")
        second = self.write("private-evidence/run/copy.bin", b"same")
        self.write("private-evidence/run/other.bin", b"diff")
        self.write("baselines/base.bin", b"base")
        self.write("worktrees/w/node_modules/pkg/index.js", b"js")
        with patch.object(lab_storage, "posix_allocation", side_effect=PermissionError):
            catalog, summary = lab_housekeeping.inventory(
                [self.root], lab_storage.posix_allocation,
                min_duplicate_bytes=1, hash_duplicates=True, hash_budget=1000,
            )
        self.assertEqual(summary["categories"]["original-media"]["files"], 1)
        self.assertEqual(summary["categories"]["research-evidence"]["files"], 2)
        self.assertEqual(summary["categories"]["sealed-baseline"]["files"], 1)
        self.assertEqual(summary["categories"]["disposable-build-cache"]["files"], 1)
        self.assertEqual(summary["allocated_bytes_unknown_files"], 5)
        self.assertEqual(summary["confirmed_duplicate_groups_by_sha256"], 1)
        group, = catalog["confirmed_duplicates_by_content"]
        self.assertEqual(group["sha256"], hashlib.sha256(b"same").hexdigest())
        self.assertEqual({Path(p) for p in group["paths"]}, {first, second})
        self.assertNotIn(str(self.root), json.dumps(summary))

    def test_inventory_hash_budget_leaves_candidates_unhashed(self):
        self.write("a/one.bin", b"12345")
        self.write("b/two.bin", b"12345")
        catalog, summary = lab_housekeeping.inventory(
            [self.root], lab_storage.posix_allocation,
            min_duplicate_bytes=1, hash_duplicates=True, hash_budget=3,
        )
        self.assertEqual(catalog["confirmed_duplicates_by_content"], [])
        self.assertEqual(catalog["unhashed_candidate_groups"], 2)
        self.assertEqual(summary["duplicate_candidate_groups_by_size"], 1)

    def test_apply_refuses_outside_roots_roots_and_reparse_points(self):
        outside = self.root / "outside.txt"
        outside.write_bytes(b"keep")
        allowed = self.root / "allowed"
        allowed.mkdir()
        plan = {"actions": [{"action": "remove_file", "path": str(outside)}]}
        with self.assertRaisesRegex(ValueError, "outside allowed roots"):
            lab_housekeeping.run_plan(plan, [allowed], apply=True)
        self.assertTrue(outside.exists())
        with self.assertRaisesRegex(ValueError, "allowed root itself"):
            lab_housekeeping.run_plan(
                {"actions": [{"action": "remove_tree", "path": str(allowed)}]}, [allowed]
            )
        target = allowed / "disk.img"
        target.write_bytes(b"data")
        link = allowed / "link"
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(allowed)],
                           check=True, capture_output=True)
            self.addCleanup(link.rmdir)
        else:
            link.symlink_to(allowed, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "Reparse point or symlink"):
            lab_housekeeping.run_plan(
                {"actions": [{"action": "remove_file", "path": str(link / "disk.img")}]},
                [allowed], apply=True,
            )
        self.assertTrue(target.exists())

    def test_dry_run_and_verified_archive_before_removal(self):
        allowed = self.root / "allowed"
        expanded = self.write("allowed/expanded.bin", b"expanded bytes")
        expanded.chmod(stat.S_IREAD)
        archive = self.root / "allowed/expanded.zip"
        with zipfile.ZipFile(archive, "w") as bundle:
            bundle.writestr("expanded.bin", b"expanded bytes")
        archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
        action = {
            "action": "remove_file", "path": str(expanded),
            "expected_bytes": len(b"expanded bytes"),
            "expected_sha256": hashlib.sha256(b"expanded bytes").hexdigest(),
            "archive": {"path": str(archive), "sha256": archive_sha},
            "category": "test", "reason": "synthetic",
        }
        dry = lab_housekeeping.run_plan({"actions": [action]}, [allowed], apply=False)
        self.assertEqual(dry[0]["status"], "would-remove")
        self.assertTrue(expanded.exists())
        wrong = {**action, "expected_sha256": "0" * 64}
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            lab_housekeeping.run_plan({"actions": [wrong]}, [allowed], apply=True)
        broken = self.root / "allowed/broken.zip"
        broken.write_bytes(b"not a zip")
        bad_archive = {**action, "archive": {"path": str(broken)}}
        with self.assertRaises(Exception):
            lab_housekeeping.run_plan({"actions": [bad_archive]}, [allowed], apply=True)
        self.assertTrue(expanded.exists())
        journal = self.root / "journal.jsonl"
        result = lab_housekeeping.run_plan({"actions": [action]}, [allowed], apply=True, journal=journal)
        self.assertEqual(result[0]["status"], "removed")
        self.assertFalse(expanded.exists())
        row = json.loads(journal.read_text(encoding="utf-8"))
        self.assertEqual(row["category"], "test")
        self.assertEqual(row["status"], "removed")

    def test_worktree_guard_requires_merged_clean_and_handles_ignored_evidence(self):
        repo = self.root / "repo"
        repo.mkdir()
        env = {**os.environ, "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "t@example.invalid",
               "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "t@example.invalid"}

        def git(path, *args, check=True):
            result = subprocess.run(["git", "-C", str(path), *args],
                                    capture_output=True, text=True, env=env)
            if check and result.returncode != 0:
                raise AssertionError(result.stderr)
            return result

        git(repo, "init", "-b", "main")
        (repo / ".gitignore").write_text("local-results/\n", encoding="utf-8")
        git(repo, "add", ".gitignore")
        git(repo, "commit", "-m", "init")
        worktree = self.root / "feature-wt"
        git(repo, "worktree", "add", "-b", "feature", str(worktree), "main")
        (worktree / "feature.txt").write_text("feature\n", encoding="utf-8")
        git(worktree, "add", "feature.txt")
        git(worktree, "commit", "-m", "feature")
        git(repo, "merge", "--ff-only", "feature")
        evidence = worktree / "local-results" / "evidence.txt"
        evidence.parent.mkdir()
        evidence.write_text("native output\n", encoding="utf-8")
        blocked = {"actions": [{"action": "remove_worktree", "path": str(worktree), "base": "main"}]}
        with self.assertRaisesRegex(ValueError, "unusual ignored files"):
            lab_housekeeping.run_plan(blocked, [self.root], apply=True)
        self.assertTrue(worktree.exists())
        allowed = {"actions": [{
            "action": "remove_worktree", "path": str(worktree), "base": "main",
            "allow_unusual_ignored": True,
        }]}
        result = lab_housekeeping.run_plan(allowed, [self.root], apply=True)
        self.assertEqual(result[0]["status"], "removed")
        self.assertFalse(worktree.exists())
        unmerged = self.root / "unmerged-wt"
        git(repo, "worktree", "add", "-b", "pending", str(unmerged), "main")
        (unmerged / "pending.txt").write_text("pending\n", encoding="utf-8")
        git(unmerged, "add", "pending.txt")
        git(unmerged, "commit", "-m", "pending")
        with self.assertRaisesRegex(ValueError, "not merged"):
            lab_housekeeping.run_plan(
                {"actions": [{"action": "remove_worktree", "path": str(unmerged), "base": "main"}]},
                [self.root], apply=True,
            )
        self.assertTrue(unmerged.exists())


if __name__ == "__main__":
    unittest.main()
