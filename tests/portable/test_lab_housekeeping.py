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
from types import SimpleNamespace
from unittest.mock import patch

from tools import lab_housekeeping, lab_storage

GIT_REPOSITORY_ENV = {
    "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE",
    "GIT_PREFIX", "GIT_SUPER_PREFIX", "GIT_CEILING_DIRECTORIES", "GIT_GRAFT_FILE",
    "GIT_SHALLOW_FILE",
}


def git_env(extra=None):
    env = {key: value for key, value in os.environ.items() if key.upper() not in GIT_REPOSITORY_ENV}
    env.update(extra or {})
    return env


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

    def make_repo(self, branch="main"):
        repo = self.root / "repo"
        repo.mkdir()
        env = git_env({
            "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "t@example.invalid",
            "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "t@example.invalid",
        })

        def git(path, *args, check=True):
            result = subprocess.run(["git", "-C", str(path), *args],
                                    capture_output=True, text=True, env=env)
            if check and result.returncode != 0:
                raise AssertionError(result.stderr)
            return result

        git(repo, "init", "-b", branch)
        (repo / ".gitignore").write_text("local-results/\n", encoding="utf-8")
        git(repo, "add", ".gitignore")
        git(repo, "commit", "-m", "init")
        return repo, git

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
        self.assertEqual(catalog["unhashed_candidate_groups"], 1)
        self.assertEqual(summary["duplicate_candidate_groups_by_size"], 1)
        self.assertEqual(summary["unhashed_candidate_groups"], 1)

    def test_inventory_overlapping_roots_counted_once(self):
        first = self.write("lab/one.bin", b"same")
        second = self.write("lab/sub/two.bin", b"same")
        catalog, summary = lab_housekeeping.inventory(
            [self.root / "lab", self.root / "lab" / "sub"],
            lab_storage.posix_allocation,
            min_duplicate_bytes=1, hash_duplicates=True, hash_budget=1000,
        )
        self.assertEqual(summary["files"], 2)
        self.assertEqual(summary["logical_bytes"], 8)
        self.assertEqual(summary["directories"], 2)
        self.assertEqual(summary["confirmed_duplicate_groups_by_sha256"], 1)
        group, = catalog["confirmed_duplicates_by_content"]
        self.assertEqual({Path(p) for p in group["paths"]}, {first, second})

    def test_inventory_hash_budget_charged_for_failed_attempts(self):
        self.write("a/one.bin", b"12345")
        self.write("b/two.bin", b"12345")
        self.write("c/three.bin", b"12345")
        real_hash = lab_storage.bounded_hash
        attempts = []

        def flaky(path, budget):
            attempts.append(Path(path).name)
            if len(attempts) == 2:
                raise ValueError("changed during hashing")
            return real_hash(path, budget)

        with patch.object(lab_storage, "bounded_hash", side_effect=flaky):
            catalog, summary = lab_housekeeping.inventory(
                [self.root], lab_storage.posix_allocation,
                min_duplicate_bytes=1, hash_duplicates=True, hash_budget=10,
            )
        self.assertEqual(len(attempts), 2)
        self.assertEqual(catalog["unhashed_candidate_groups"], 1)
        self.assertEqual(summary["unhashed_candidate_groups"], 1)
        self.assertEqual(catalog["confirmed_duplicates_by_content"], [])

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
        rows = [json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([row["status"] for row in rows], ["intent", "removed"])
        self.assertEqual(rows[-1]["category"], "test")

    def test_archive_must_correspond_to_expanded_content(self):
        allowed = self.root / "allowed"
        original = b"original expanded bytes"
        expanded = self.write("allowed/disk.img", original)
        mismatched = allowed / "disk.zip"
        with zipfile.ZipFile(mismatched, "w") as bundle:
            bundle.writestr("disk.img", b"z" * len(original))
        action = {
            "action": "remove_file", "path": str(expanded),
            "expected_bytes": len(original),
            "expected_sha256": hashlib.sha256(original).hexdigest(),
            "archive": {"path": str(mismatched)},
        }
        with self.assertRaisesRegex(ValueError, "does not match expanded file"):
            lab_housekeeping.run_plan({"actions": [action]}, [allowed], apply=True)
        self.assertTrue(expanded.exists())

        tree = allowed / "restore"
        self.write("allowed/restore/disk.img", original)
        bad_tree_zip = allowed / "restore-bad.zip"
        with zipfile.ZipFile(bad_tree_zip, "w") as bundle:
            bundle.writestr("restore/disk.img", b"q" * len(original))
        tree_action = {
            "action": "remove_tree", "path": str(tree),
            "archive": {"path": str(bad_tree_zip)},
        }
        with self.assertRaisesRegex(ValueError, "does not match expanded file"):
            lab_housekeeping.run_plan({"actions": [tree_action]}, [allowed], apply=True)
        self.assertTrue(tree.exists())

        good_tree_zip = allowed / "restore-good.zip"
        with zipfile.ZipFile(good_tree_zip, "w") as bundle:
            bundle.writestr("restore/disk.img", original)
        result = lab_housekeeping.run_plan(
            {"actions": [{**tree_action, "archive": {"path": str(good_tree_zip)}}]},
            [allowed], apply=True,
        )
        self.assertEqual(result[0]["status"], "removed")
        self.assertFalse(tree.exists())
        self.assertTrue(good_tree_zip.exists())

    def test_plan_rejects_archive_removed_directly_or_by_containing_target(self):
        allowed = self.root / "allowed"
        self.write("allowed/expanded.bin", b"expanded bytes")
        tree = allowed / "restore"
        self.write("allowed/restore/disk.img", b"expanded bytes")
        inside = tree / "disk.zip"
        with zipfile.ZipFile(inside, "w") as bundle:
            bundle.writestr("disk.img", b"expanded bytes")
        same_action = {
            "action": "remove_tree", "path": str(tree),
            "archive": {"path": str(inside)},
        }
        with self.assertRaisesRegex(ValueError, "Required recovery archive"):
            lab_housekeeping.run_plan({"actions": [same_action]}, [allowed], apply=True)
        self.assertTrue(inside.exists())
        self.assertTrue((tree / "disk.img").exists())

        separate = allowed / "backup.zip"
        with zipfile.ZipFile(separate, "w") as bundle:
            bundle.writestr("expanded.bin", b"expanded bytes")
        expanded = allowed / "expanded.bin"
        plan = {"actions": [
            {"action": "remove_file", "path": str(expanded),
             "archive": {"path": str(separate)}},
            {"action": "remove_file", "path": str(separate)},
        ]}
        with self.assertRaisesRegex(ValueError, "Required recovery archive"):
            lab_housekeeping.run_plan(plan, [allowed], apply=True)
        self.assertTrue(expanded.exists())
        self.assertTrue(separate.exists())

        other_tree = allowed / "other-tree"
        self.write("allowed/other-tree/note.txt", b"note")
        nested_archive = other_tree / "separate.zip"
        with zipfile.ZipFile(nested_archive, "w") as bundle:
            bundle.writestr("expanded.bin", b"expanded bytes")
        cross_plan = {"actions": [
            {"action": "remove_file", "path": str(expanded),
             "archive": {"path": str(nested_archive)}},
            {"action": "remove_tree", "path": str(other_tree)},
        ]}
        with self.assertRaisesRegex(ValueError, "Required recovery archive"):
            lab_housekeeping.run_plan(cross_plan, [allowed], apply=True)
        self.assertTrue(expanded.exists())
        self.assertTrue(nested_archive.exists())

    def test_plan_rejects_journal_removed_by_action_or_containing_target(self):
        allowed = self.root / "allowed"
        disposable = self.write("allowed/other.bin", b"keep")
        journal = self.write("allowed/journal.jsonl", b"existing\n")
        direct_plan = {"actions": [
            {"action": "remove_file", "path": str(disposable)},
            {"action": "remove_file", "path": str(journal)},
        ]}
        with self.assertRaisesRegex(ValueError, "Journal destination"):
            lab_housekeeping.run_plan(direct_plan, [allowed], apply=True, journal=journal)
        self.assertTrue(disposable.exists())
        self.assertEqual(journal.read_bytes(), b"existing\n")

        tree = allowed / "tree"
        tree_journal = tree / "journal.jsonl"
        self.write("allowed/tree/data.bin", b"data")
        tree_plan = {"actions": [
            {"action": "remove_file", "path": str(disposable)},
            {"action": "remove_tree", "path": str(tree)},
        ]}
        with self.assertRaisesRegex(ValueError, "Journal destination"):
            lab_housekeeping.run_plan(tree_plan, [allowed], apply=True, journal=tree_journal)
        self.assertTrue(disposable.exists())
        self.assertTrue((tree / "data.bin").exists())
        self.assertFalse(tree_journal.exists())

        repo, git = self.make_repo()
        worktree = self.root / "feature-wt"
        git(repo, "worktree", "add", "-b", "feature", str(worktree), "main")
        (worktree / "feature.txt").write_text("feature\n", encoding="utf-8")
        git(worktree, "add", "feature.txt")
        git(worktree, "commit", "-m", "feature")
        git(repo, "merge", "--ff-only", "feature")
        worktree_journal = worktree / "journal.jsonl"
        worktree_plan = {"actions": [
            {"action": "remove_worktree", "path": str(worktree), "base": "main"},
        ]}
        with self.assertRaisesRegex(ValueError, "Journal destination"):
            lab_housekeeping.run_plan(worktree_plan, [self.root], apply=True,
                                      journal=worktree_journal)
        self.assertTrue(worktree.exists())
        self.assertFalse(worktree_journal.exists())

        survivor = self.root / "surviving-journal.jsonl"
        result = lab_housekeeping.run_plan(
            {"actions": [{"action": "remove_tree", "path": str(tree)}]},
            [allowed], apply=True, journal=survivor,
        )
        self.assertEqual(result[0]["status"], "removed")
        self.assertFalse(tree.exists())
        rows = [json.loads(line) for line in survivor.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([row["status"] for row in rows], ["intent", "removed"])

    def test_journal_validated_before_deletion_and_records_intent_and_completion(self):
        allowed = self.root / "allowed"
        target = self.write("allowed/disposable.bin", b"data")
        journal_dir = self.root / "journal-is-directory"
        journal_dir.mkdir()
        action = {"action": "remove_file", "path": str(target),
                  "category": "cache", "reason": "synthetic"}
        with self.assertRaises(OSError):
            lab_housekeeping.run_plan(
                {"actions": [action]}, [allowed], apply=True, journal=journal_dir
            )
        self.assertTrue(target.exists())
        journal = self.root / "journal.jsonl"
        with patch.object(lab_housekeeping, "_unlink", side_effect=OSError("simulated failure")):
            with self.assertRaisesRegex(OSError, "simulated failure"):
                lab_housekeeping.run_plan(
                    {"actions": [action]}, [allowed], apply=True, journal=journal
                )
        rows = [json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([row["status"] for row in rows], ["intent", "failed"])
        self.assertTrue(all(row["path"] == str(target) for row in rows))
        self.assertTrue(target.exists())
        result = lab_housekeeping.run_plan(
            {"actions": [action]}, [allowed], apply=True, journal=journal
        )
        self.assertEqual(result[0]["status"], "removed")
        rows = [json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([row["status"] for row in rows], ["intent", "failed", "intent", "removed"])
        self.assertEqual(rows[-1]["category"], "cache")
        self.assertEqual(rows[-1]["reason"], "synthetic")
        self.assertIn("free_before", rows[-1])
        self.assertIn("free_after", rows[-1])
        self.assertFalse(target.exists())

    def test_apply_measures_free_space_on_target_filesystem(self):
        allowed = self.root / "allowed"
        target = self.write("allowed/cache.bin", b"data")
        calls = []

        def fake_usage(path):
            calls.append(str(path))
            return SimpleNamespace(free=1000 - len(calls))

        with patch.object(lab_housekeeping.shutil, "disk_usage", side_effect=fake_usage):
            result = lab_housekeeping.run_plan(
                {"actions": [{"action": "remove_file", "path": str(target)}]},
                [allowed], apply=True,
            )
        self.assertEqual(calls, [str(allowed), str(allowed)])
        self.assertEqual(result[0]["free_before"], 999)
        self.assertEqual(result[0]["free_after"], 998)

    def test_worktree_guard_requires_merged_clean_and_handles_ignored_evidence(self):
        repo, git = self.make_repo()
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

    def test_worktree_requires_explicit_base_without_default_branch(self):
        repo, git = self.make_repo("trunk")
        worktree = self.root / "feature-wt"
        git(repo, "worktree", "add", "-b", "feature", str(worktree), "trunk")
        (worktree / "pending.txt").write_text("pending\n", encoding="utf-8")
        git(worktree, "add", "pending.txt")
        git(worktree, "commit", "-m", "pending")
        action = {"action": "remove_worktree", "path": str(worktree)}
        with self.assertRaisesRegex(ValueError, "explicit base"):
            lab_housekeeping.run_plan({"actions": [action]}, [self.root], apply=True)
        self.assertTrue(worktree.exists())
        with self.assertRaisesRegex(ValueError, "not merged into trunk"):
            lab_housekeeping.run_plan(
                {"actions": [{**action, "base": "trunk"}]}, [self.root], apply=True
            )
        self.assertTrue(worktree.exists())
        git(repo, "merge", "--ff-only", "feature")
        result = lab_housekeeping.run_plan(
            {"actions": [{**action, "base": "trunk"}]}, [self.root], apply=True
        )
        self.assertEqual(result[0]["status"], "removed")
        self.assertFalse(worktree.exists())

    def test_git_helpers_strip_repository_location_environment(self):
        repo, git = self.make_repo()
        worktree = self.root / "dirty-wt"
        git(repo, "worktree", "add", "-b", "dirty", str(worktree), "main")
        git(repo, "merge", "--ff-only", "dirty")
        dirty = worktree / "uncommitted.txt"
        dirty.write_text("keep\n", encoding="utf-8")
        with patch.dict(os.environ, {"GIT_DIR": str(repo / ".git"), "GIT_WORK_TREE": str(repo)}):
            top = lab_housekeeping._git(worktree, "rev-parse", "--show-toplevel").stdout.strip()
            self.assertEqual(Path(top).resolve(), worktree.resolve())
            with self.assertRaisesRegex(ValueError, "tracked or untracked changes"):
                lab_housekeeping.run_plan(
                    {"actions": [{
                        "action": "remove_worktree", "path": str(worktree), "base": "main",
                    }]},
                    [self.root], apply=True,
                )
        self.assertTrue(dirty.exists())


if __name__ == "__main__":
    unittest.main()
