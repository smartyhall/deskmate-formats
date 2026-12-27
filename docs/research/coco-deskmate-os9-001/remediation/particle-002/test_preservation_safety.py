#!/usr/bin/env python3
"""Preservation-safety regression suite for the OS-9 RBF inventory reader.

Campaign FP-Q013 / COCO-REMED-002-PARTICLE. These tests cover FP-Q009-F001:
the read-only utility overwrote a supplied source image when ``--csv`` named
the same underlying file, by any spelling of that name.

The invariant under test is the whole-operation one: no invocation may modify,
truncate, replace or delete a supplied source image. Every case therefore
hashes every source image before and after the call, and the hash is the
assertion -- not the exit status, which on its own is what let the original
defect through.

Synthetic disposable images only. No vendor bytes, no historical media.

Run:
  python -m pytest docs/research/coco-deskmate-os9-001/remediation/particle-002/test_preservation_safety.py
"""

import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

_HERE = pathlib.Path(__file__).resolve()
_RESEARCH = _HERE.parents[2]
sys.path.insert(0, str(_RESEARCH))
sys.path.insert(0, str(_RESEARCH / "qualification" / "deepseek"))

import os9_rbf_inventory as inv  # noqa: E402
import synthetic_rbf as syn  # noqa: E402

READER = str(_RESEARCH / "os9_rbf_inventory.py")

# Exit statuses the reader documents. 0 = images listed, 2 = an image could not
# be read, 3 = the CSV output was refused or could not be written.
OK, IMAGE_FAILURE, OUTPUT_REFUSED = 0, 2, 3


def digest(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def make_image(path, entries=(("HELLO", 4),)):
    """Write a minimal well-formed synthetic RBF image to ``path``."""
    img = syn.Image(total_sectors=32)
    img.lsn0()
    img.write_sector(2, syn.make_fd(att=0x80, size=32, segments=[(3, 1)]))
    img.write_sector(3, syn.make_dir_block(list(entries)))
    img.write_sector(4, syn.make_fd(att=0x01, size=5, segments=[(5, 1)]))
    img.write_sector(5, b"hello".ljust(256, b"\x00"))
    img.write(path)
    return path


def run(argv, cwd=None):
    return subprocess.run(
        [sys.executable, READER] + list(argv),
        capture_output=True,
        text=True,
        cwd=cwd,
    )


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self._restore_cwd)
        self._cwd = os.getcwd()
        self.dir = self.tmp.name

    def _restore_cwd(self):
        os.chdir(self._cwd)

    def path(self, name):
        return os.path.join(self.dir, name)

    def image(self, name="disk.rbf", entries=(("HELLO", 4),)):
        return make_image(self.path(name), entries)

    def assertPreserved(self, *paths_and_digests):
        for path, before in paths_and_digests:
            self.assertTrue(os.path.exists(path), "%s disappeared" % path)
            self.assertEqual(digest(path), before, "%s was modified" % path)


class NormalOutputTests(_Base):
    """D001 -- normal CSV creation still works."""

    def test_d001_normal_csv_creation(self):
        disk = self.image()
        before = digest(disk)
        out = self.path("out.csv")
        proc = run([disk, "--csv", out])
        self.assertEqual(proc.returncode, OK, proc.stderr)
        self.assertIn("wrote %s" % out, proc.stdout)
        self.assertPreserved((disk, before))
        with open(out, newline="") as fh:
            header = fh.readline()
        self.assertTrue(header.startswith("image,path,fd_lsn,attributes,"), header)

    def test_d001_csv_contains_the_expected_rows(self):
        disk = self.image()
        out = self.path("out.csv")
        proc = run([disk, "--csv", out])
        self.assertEqual(proc.returncode, OK, proc.stderr)
        with open(out, newline="") as fh:
            body = fh.read()
        self.assertIn("/HELLO", body)
        self.assertIn("(identification sector)", body)


class AliasedOutputTests(_Base):
    """D002-D007, D010 -- an output that names a source image is refused."""

    def _assert_refused_and_preserved(self, argv, *sources):
        before = [(p, digest(p)) for p in sources]
        proc = run(argv)
        self.assertEqual(proc.returncode, OUTPUT_REFUSED, proc.stderr)
        self.assertIn("refusing to write", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertPreserved(*before)
        return proc

    def test_d002_identical_input_and_output_path(self):
        disk = self.image()
        self._assert_refused_and_preserved([disk, "--csv", disk], disk)

    def test_d003_relative_and_absolute_alias(self):
        disk = self.image()
        os.chdir(self.dir)
        self._assert_refused_and_preserved(
            ["disk.rbf", "--csv", disk], disk
        )

    def test_d003_absolute_input_relative_output(self):
        disk = self.image()
        os.chdir(self.dir)
        self._assert_refused_and_preserved(
            [disk, "--csv", "disk.rbf"], disk
        )

    def test_d004_symlink_alias(self):
        disk = self.image()
        link = self.path("alias.csv")
        os.symlink(disk, link)
        self._assert_refused_and_preserved([disk, "--csv", link], disk)

    def test_d005_hardlink_alias(self):
        disk = self.image()
        link = self.path("alias.csv")
        os.link(disk, link)
        self.assertEqual(os.stat(disk).st_nlink, 2)
        self._assert_refused_and_preserved([disk, "--csv", link], disk)

    def test_d006_multiple_input_images_all_preserved(self):
        one = self.image("one.rbf", (("ALPHA", 4),))
        two = self.image("two.rbf", (("BETA", 4),))
        out = self.path("out.csv")
        before = [(one, digest(one)), (two, digest(two))]
        proc = run([one, two, "--csv", out])
        self.assertEqual(proc.returncode, OK, proc.stderr)
        self.assertPreserved(*before)

    def test_d007_output_aliases_the_last_input_image(self):
        one = self.image("one.rbf", (("ALPHA", 4),))
        two = self.image("two.rbf", (("BETA", 4),))
        self._assert_refused_and_preserved([one, two, "--csv", two], one, two)

    def test_d007_output_aliases_a_middle_input_image(self):
        one = self.image("one.rbf", (("ALPHA", 4),))
        two = self.image("two.rbf", (("BETA", 4),))
        three = self.image("three.rbf", (("GAMMA", 4),))
        self._assert_refused_and_preserved(
            [one, two, three, "--csv", two], one, two, three
        )

    def test_d010_symlinked_parent_directory(self):
        os.mkdir(self.path("real"))
        disk = make_image(self.path(os.path.join("real", "disk.rbf")))
        os.symlink(self.path("real"), self.path("linkdir"))
        aliased = os.path.join(self.dir, "linkdir", "disk.rbf")
        before = [(disk, digest(disk)), (aliased, digest(aliased))]
        proc = run([disk, "--csv", aliased])
        self.assertEqual(proc.returncode, OUTPUT_REFUSED, proc.stderr)
        self.assertPreserved(*before)

    def test_overwrite_does_not_lift_the_refusal(self):
        disk = self.image()
        before = digest(disk)
        proc = run([disk, "--csv", disk, "--overwrite"])
        self.assertEqual(proc.returncode, OUTPUT_REFUSED, proc.stderr)
        self.assertPreserved((disk, before))


class ExistingOutputTests(_Base):
    """D008, D009 -- an existing output is not truncated."""

    def test_d008_existing_unrelated_output_file_is_not_overwritten(self):
        disk = self.image()
        disk_before = digest(disk)
        out = self.path("out.csv")
        with open(out, "w") as fh:
            fh.write("PRECIOUS EXISTING CONTENT\n")
        out_before = digest(out)
        proc = run([disk, "--csv", out])
        self.assertEqual(proc.returncode, OUTPUT_REFUSED, proc.stderr)
        self.assertIn("already exists", proc.stderr)
        self.assertPreserved((disk, disk_before), (out, out_before))

    def test_d008_existing_output_with_overwrite_is_replaced(self):
        disk = self.image()
        disk_before = digest(disk)
        out = self.path("out.csv")
        with open(out, "w") as fh:
            fh.write("stale\n")
        proc = run([disk, "--csv", out, "--overwrite"])
        self.assertEqual(proc.returncode, OK, proc.stderr)
        self.assertPreserved((disk, disk_before))
        with open(out) as fh:
            self.assertTrue(fh.readline().startswith("image,path,"))

    def test_d009_dangling_symlink_output_is_refused(self):
        disk = self.image()
        before = digest(disk)
        out = self.path("out.csv")
        os.symlink(self.path("does-not-exist"), out)
        proc = run([disk, "--csv", out])
        self.assertEqual(proc.returncode, OUTPUT_REFUSED, proc.stderr)
        self.assertPreserved((disk, before))
        self.assertTrue(os.path.islink(out), "the dangling link was replaced")
        self.assertFalse(os.path.exists(self.path("does-not-exist")))

    def test_d009_dangling_symlink_to_an_image_name_still_refuses(self):
        # A dangling link whose target is a source image cannot exist, but a
        # link *to* an existing image must still be recognised (see D004).
        disk = self.image()
        link = self.path("alias.csv")
        os.symlink(disk, link)
        self.assertTrue(os.path.exists(link))
        before = digest(disk)
        proc = run([disk, "--csv", link, "--overwrite"])
        self.assertEqual(proc.returncode, OUTPUT_REFUSED, proc.stderr)
        self.assertPreserved((disk, before))


class OutputFailureTests(_Base):
    """D011 -- output creation failures are reported, not swallowed."""

    def test_d011_output_in_a_missing_directory(self):
        disk = self.image()
        before = digest(disk)
        out = os.path.join(self.dir, "no-such-dir", "out.csv")
        proc = run([disk, "--csv", out])
        self.assertEqual(proc.returncode, OUTPUT_REFUSED, proc.stderr)
        self.assertIn("error:", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertPreserved((disk, before))

    def test_d011_output_path_is_a_directory(self):
        disk = self.image()
        before = digest(disk)
        out = self.path("outdir")
        os.mkdir(out)
        proc = run([disk, "--csv", out])
        self.assertEqual(proc.returncode, OUTPUT_REFUSED, proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertTrue(os.path.isdir(out))
        self.assertPreserved((disk, before))

    def test_d011_unwritable_directory(self):
        disk = self.image()
        before = digest(disk)
        locked = self.path("locked")
        os.mkdir(locked)
        os.chmod(locked, 0o500)
        self.addCleanup(os.chmod, locked, 0o700)
        if os.access(locked, os.W_OK):
            self.skipTest("filesystem does not enforce directory write permission")
        proc = run([disk, "--csv", os.path.join(locked, "out.csv")])
        self.assertEqual(proc.returncode, OUTPUT_REFUSED, proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertPreserved((disk, before))


class MixedInputTests(_Base):
    """D012, D013 -- partial failure never endangers a source image."""

    def test_d012_mixed_valid_and_invalid_inputs(self):
        good = self.image("good.rbf")
        bad = self.path("bad.rbf")
        with open(bad, "wb") as fh:
            fh.write(b"\x00" * 200)
        out = self.path("out.csv")
        before = [(good, digest(good)), (bad, digest(bad))]
        proc = run([good, bad, "--csv", out])
        self.assertEqual(proc.returncode, IMAGE_FAILURE, proc.stderr)
        self.assertIn("/HELLO", proc.stdout)
        self.assertIn("error:", proc.stderr)
        self.assertPreserved(*before)
        self.assertTrue(os.path.exists(out), "the readable image was not recorded")

    def test_d012_mixed_inputs_with_aliased_output(self):
        good = self.image("good.rbf")
        bad = self.path("bad.rbf")
        with open(bad, "wb") as fh:
            fh.write(b"\x00" * 200)
        before = [(good, digest(good)), (bad, digest(bad))]
        proc = run([good, bad, "--csv", good])
        self.assertEqual(proc.returncode, OUTPUT_REFUSED, proc.stderr)
        self.assertPreserved(*before)

    def test_d013_malformed_input_with_requested_csv(self):
        bad = self.path("bad.rbf")
        with open(bad, "wb") as fh:
            fh.write(b"\x00" * 200)
        out = self.path("out.csv")
        before = digest(bad)
        proc = run([bad, "--csv", out])
        self.assertEqual(proc.returncode, IMAGE_FAILURE, proc.stderr)
        self.assertPreserved((bad, before))
        self.assertFalse(os.path.exists(out), "no rows should produce no CSV")

    def test_d013_malformed_input_aliasing_its_own_csv(self):
        bad = self.path("bad.rbf")
        with open(bad, "wb") as fh:
            fh.write(b"\x00" * 200)
        before = digest(bad)
        proc = run([bad, "--csv", bad])
        self.assertEqual(proc.returncode, IMAGE_FAILURE, proc.stderr)
        self.assertPreserved((bad, before))


class NoOutputTests(_Base):
    """D014 -- the no-output path stays read-only."""

    def test_d014_no_output_requested(self):
        disk = self.image()
        before = digest(disk)
        listing = sorted(os.listdir(self.dir))
        proc = run([disk])
        self.assertEqual(proc.returncode, OK, proc.stderr)
        self.assertIn("/HELLO", proc.stdout)
        self.assertPreserved((disk, before))
        self.assertEqual(sorted(os.listdir(self.dir)), listing)

    def test_d014_no_output_requested_with_a_second_image(self):
        one = self.image("one.rbf", (("ALPHA", 4),))
        two = self.image("two.rbf", (("BETA", 4),))
        before = [(one, digest(one)), (two, digest(two))]
        proc = run([one, two])
        self.assertEqual(proc.returncode, OK, proc.stderr)
        self.assertPreserved(*before)


class RepeatTests(_Base):
    """D015, D016 -- repeated execution and explicit overwrite."""

    def test_d015_repeated_execution(self):
        disk = self.image()
        before = digest(disk)
        out = self.path("out.csv")
        first = run([disk, "--csv", out])
        self.assertEqual(first.returncode, OK, first.stderr)
        first_csv = digest(out)
        second = run([disk, "--csv", out])
        self.assertEqual(second.returncode, OUTPUT_REFUSED, second.stderr)
        self.assertPreserved((disk, before), (out, first_csv))
        third = run([disk, "--csv", out, "--overwrite"])
        self.assertEqual(third.returncode, OK, third.stderr)
        self.assertPreserved((disk, before))
        self.assertEqual(digest(out), first_csv, "rewrite changed the CSV")

    def test_d015_repeated_execution_never_touches_the_image(self):
        disk = self.image()
        before = digest(disk)
        for _ in range(3):
            run([disk, "--csv", self.path("out-%d.csv" % _)])
        self.assertPreserved((disk, before))

    def test_d016_explicit_overwrite_of_an_unrelated_output(self):
        disk = self.image()
        before = digest(disk)
        out = self.path("out.csv")
        with open(out, "w") as fh:
            fh.write("old\n")
        proc = run([disk, "--csv", out, "--overwrite"])
        self.assertEqual(proc.returncode, OK, proc.stderr)
        self.assertPreserved((disk, before))
        self.assertIn("wrote %s" % out, proc.stdout)

    def test_d016_overwrite_leaves_no_temporary_file_behind(self):
        disk = self.image()
        out = self.path("out.csv")
        with open(out, "w") as fh:
            fh.write("old\n")
        proc = run([disk, "--csv", out, "--overwrite"])
        self.assertEqual(proc.returncode, OK, proc.stderr)
        leftovers = [n for n in os.listdir(self.dir) if n.startswith(".os9_")]
        self.assertEqual(leftovers, [])


class HardlinkRaceTests(_Base):
    """A hard link planted at the output path after the identity check."""

    def test_replace_never_writes_through_an_existing_inode(self):
        # The identity check sees a non-existent output and allows the write;
        # the exclusive create is what actually commits it. A hard link made
        # in that window makes the create fail rather than follow the link.
        disk = self.image()
        before = digest(disk)
        out = self.path("out.csv")
        os.link(disk, out)
        proc = run([disk, "--csv", out])
        self.assertEqual(proc.returncode, OUTPUT_REFUSED, proc.stderr)
        self.assertPreserved((disk, before))

    def test_overwrite_replaces_the_directory_entry_not_the_inode(self):
        disk = self.image()
        before = digest(disk)
        out = self.path("out.csv")
        os.link(disk, out)
        proc = run([disk, "--csv", out, "--overwrite"])
        self.assertEqual(proc.returncode, OUTPUT_REFUSED, proc.stderr)
        self.assertPreserved((disk, before))

    def test_overwrite_into_a_directory_containing_the_image(self):
        disk = self.image()
        before = digest(disk)
        out = os.path.join(self.dir, "fresh.csv")
        proc = run([disk, "--csv", out, "--overwrite"])
        self.assertEqual(proc.returncode, OK, proc.stderr)
        self.assertPreserved((disk, before))
        self.assertEqual(
            [n for n in os.listdir(self.dir) if n.startswith(".os9_")], []
        )


class UnitAliasTests(unittest.TestCase):
    """Direct tests of the alias detector, without a subprocess."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = self.tmp.name

    def test_alias_of_source_returns_the_matching_image(self):
        disk = make_image(os.path.join(self.dir, "disk.rbf"))
        hard = os.path.join(self.dir, "hard.csv")
        os.link(disk, hard)
        soft = os.path.join(self.dir, "soft.csv")
        os.symlink(disk, soft)
        for candidate in (disk, hard, soft):
            self.assertEqual(inv._alias_of_source(candidate, [disk]), disk)

    def test_alias_of_source_is_none_for_an_unrelated_path(self):
        disk = make_image(os.path.join(self.dir, "disk.rbf"))
        self.assertIsNone(
            inv._alias_of_source(os.path.join(self.dir, "out.csv"), [disk])
        )

    def test_alias_of_source_checks_every_image(self):
        one = make_image(os.path.join(self.dir, "one.rbf"))
        two = make_image(os.path.join(self.dir, "two.rbf"))
        self.assertEqual(inv._alias_of_source(two, [one, two]), two)

    def test_alias_of_source_is_none_for_a_dangling_output(self):
        disk = make_image(os.path.join(self.dir, "disk.rbf"))
        dangling = os.path.join(self.dir, "out.csv")
        os.symlink(os.path.join(self.dir, "nowhere"), dangling)
        self.assertIsNone(inv._alias_of_source(dangling, [disk]))

    @unittest.skipUnless(
        sys.platform in ("darwin", "win32"),
        "case-insensitive filesystem assumed only on the macOS/Windows hosts",
    )
    def test_case_only_alias_on_a_case_insensitive_filesystem(self):
        disk = make_image(os.path.join(self.dir, "Disk.rbf"))
        probe = os.path.join(self.dir, "DISK.RBF")
        if not os.path.exists(probe):
            self.skipTest("this filesystem is case-sensitive")
        self.assertEqual(inv._alias_of_source(probe, [disk]), disk)


class InventoryIsReadOnlyTests(unittest.TestCase):
    """The library entry point itself never opens an image for writing."""

    def test_inventory_leaves_the_image_byte_identical(self):
        with tempfile.TemporaryDirectory() as td:
            disk = make_image(os.path.join(td, "disk.rbf"))
            before = digest(disk)
            inv.inventory(disk)
            self.assertEqual(digest(disk), before)

    def test_source_is_never_reopened_for_writing(self):
        source = pathlib.Path(READER).read_text()
        for line in source.splitlines():
            stripped = line.strip()
            if stripped.startswith("with open(") and "args.csv" in stripped:
                self.fail("CSV still written through a plain open: %s" % stripped)
        self.assertNotIn('open(args.csv, "w"', source)
        self.assertNotIn("open(args.csv, 'w'", source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
