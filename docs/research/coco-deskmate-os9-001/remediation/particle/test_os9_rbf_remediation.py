#!/usr/bin/env python3
"""Producer remediation tests for os9_rbf_inventory.py (FP-Q007).

These tests record the behaviour introduced by the consolidated remediation of
the independent technical qualification (COCO-QUAL-001-DEEPSEEK, PR #339).
Every fixture is synthetic and generated here; no vendor media is required and
none is committed.

Run:
    python3 test_os9_rbf_remediation.py
"""

import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH_DIR = os.path.abspath(os.path.join(HERE, "..", ".."))
QUAL_DIR = os.path.join(RESEARCH_DIR, "qualification", "deepseek")

sys.path.insert(0, QUAL_DIR)
import synthetic_rbf as S  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "os9_rbf_inventory", os.path.join(RESEARCH_DIR, "os9_rbf_inventory.py")
)
prod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(prod)


def build(entries, total=32, root=2, dir_lsn=3):
    """Minimal parsed image: root FD at `root`, one directory block."""
    img = S.Image(total_sectors=total)
    img.lsn0()
    img.write_sector(root, S.make_fd(att=0x80, size=32, segments=[(dir_lsn, 1)]))
    img.write_sector(dir_lsn, S.make_dir_block(entries))
    return img


class TestAttributeMapping(unittest.TestCase):
    """COCO-Q001-F001 — the conventional eight-character 'dsewrewr' string."""

    # Bit -> letter, verified against NitrOS-9 ATTR documentation (CoCopedia),
    # the delharc Os9Attrs bitflags ('--ewrewr', index 0 = d, 1 = s), and the
    # 'dsewrewr' line printed by MAME's 'os9 id'.
    CASES = [
        (0x80, "d-------"),
        (0x40, "-s------"),
        (0x20, "--e-----"),
        (0x10, "---w----"),
        (0x08, "----r---"),
        (0x04, "-----e--"),
        (0x02, "------w-"),
        (0x01, "-------r"),
    ]

    def test_each_single_bit(self):
        for att, expected in self.CASES:
            with self.subTest(att=hex(att)):
                self.assertEqual(prod.attr_string(att), expected)

    def test_no_bits_and_all_bits(self):
        self.assertEqual(prod.attr_string(0x00), "--------")
        self.assertEqual(prod.attr_string(0xFF), "dsewrewr")

    def test_no_bit_is_dropped(self):
        # The pre-remediation renderer emitted six characters and dropped the
        # two owner-permission bits; every bit pattern must now be visible.
        for att in range(256):
            self.assertEqual(len(prod.attr_string(att)), 8)

    def test_directory_with_open_permissions(self):
        # 0xBF is the attribute byte observed on /CMDS in the 1985 distribution
        # image. The NitrOS-9 ATTR documentation's own example is
        # 'attr CMDS' -> 'd-ewrewr'.
        self.assertEqual(prod.attr_string(0xBF), "d-ewrewr")


class TestSectorProfile(unittest.TestCase):
    """COCO-Q001-F002 — explicit 256-byte-sector media profile."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def _write(self, name, data):
        p = os.path.join(self.tmp.name, name)
        with open(p, "wb") as fh:
            fh.write(data)
        return p

    def test_profile_constant(self):
        self.assertEqual(prod.SECTOR, 256)

    def test_image_shorter_than_one_sector(self):
        p = self._write("short.dsk", b"\x00" * 200)
        with self.assertRaises(prod.ImageError):
            prod.inventory(p)

    def test_length_not_a_whole_number_of_sectors(self):
        p = self._write("ragged.dsk", b"\x00" * 1000)
        with self.assertRaises(prod.ImageError) as ctx:
            prod.inventory(p)
        self.assertIn("256-byte sectors", str(ctx.exception))

    def test_dd_tot_disagrees_with_image_length(self):
        # A 512-byte-sector image of the same length: dd_tot counts 16 sectors
        # only if the reader wrongly assumes 256-byte sectors.
        img = S.Image(total_sectors=32)
        img.lsn0()
        img.write_sector(2, S.make_fd(att=0x80, size=32, segments=[(3, 1)]))
        img.write_sector(3, S.make_dir_block([]))
        data = bytearray(img.to_bytes())
        # Declare half as many sectors as the image actually holds at 256 B.
        data[0:3] = (16).to_bytes(3, "big")
        p = self._write("half.dsk", bytes(data))
        with self.assertRaises(prod.ImageError) as ctx:
            prod.inventory(p)
        self.assertIn("dd_tot", str(ctx.exception))

    def test_zero_dd_tot_is_rejected(self):
        p = self._write("notrbf.dsk", b"\x00" * 256)
        with self.assertRaises(prod.ImageError) as ctx:
            prod.inventory(p)
        self.assertIn("dd_tot", str(ctx.exception))

    def test_valid_image_is_accepted(self):
        img = build([("OK", 4)])
        img.write_sector(4, S.make_fd(att=0x01, size=1, segments=[(5, 1)]))
        p = img.write(os.path.join(self.tmp.name, "ok.dsk"))
        meta, rows = prod.inventory(p)
        self.assertEqual(meta["dd_tot_sectors"], 32)
        self.assertIn("/OK", {r["path"] for r in rows})

    def test_missing_file_is_reported_not_raised_raw(self):
        with self.assertRaises(prod.ImageError):
            prod.inventory(os.path.join(self.tmp.name, "absent.dsk"))


class TestRootDescriptor(unittest.TestCase):
    """COCO-Q001-F005 — an unusable root file descriptor is rejected."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_root_fd_lsn_zero(self):
        img = S.Image(total_sectors=32)
        img.lsn0(root_lsn=0)
        img.write_sector(3, S.make_dir_block([]))
        p = img.write(os.path.join(self.tmp.name, "root0.dsk"))
        with self.assertRaises(prod.ImageError):
            prod.inventory(p)

    def test_root_fd_lsn_out_of_range(self):
        img = S.Image(total_sectors=32)
        img.lsn0(root_lsn=9999)
        p = img.write(os.path.join(self.tmp.name, "rootbig.dsk"))
        with self.assertRaises(prod.ImageError):
            prod.inventory(p)


class TestInvalidDescriptorReferences(unittest.TestCase):
    """COCO-Q001-F005 — entry references to LSN 0 or beyond the image."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def _inv(self, entries, name):
        img = build(entries)
        img.write_sector(4, S.make_fd(att=0x01, size=1, segments=[(5, 1)]))
        p = img.write(os.path.join(self.tmp.name, name))
        return prod.inventory(p)

    def test_lsn_zero_entry_is_skipped_and_counted(self):
        meta, rows = self._inv([("ZERO", 0), ("REAL", 4)], "zero.dsk")
        names = {r["path"] for r in rows}
        self.assertNotIn("/ZERO", names)
        self.assertIn("/REAL", names)
        self.assertEqual(meta["skipped_invalid_entry_references"], 1)

    def test_out_of_range_entry_is_skipped_and_counted(self):
        meta, rows = self._inv([("BAD", 9999), ("REAL", 4)], "bad.dsk")
        names = {r["path"] for r in rows}
        self.assertNotIn("/BAD", names)
        self.assertIn("/REAL", names)
        self.assertEqual(meta["skipped_invalid_entry_references"], 1)

    def test_erased_slots_are_counted_not_hidden(self):
        # A directory sector of 0xE5 filler, as observed on the vendor media.
        img = S.Image(total_sectors=32)
        img.lsn0()
        # Root directory spans sectors 3 and 4; sector 4 is 0xE5 filler, exactly
        # the shape of /CMDS on the 1985 distribution image.
        img.write_sector(2, S.make_fd(att=0x80, size=64, segments=[(3, 2)]))
        img.write_sector(3, S.make_dir_block([("REAL", 6)]))
        img.write_sector(4, bytes([0xE5]) * 256)
        img.write_sector(6, S.make_fd(att=0x01, size=1, segments=[(7, 1)]))
        p = img.write(os.path.join(self.tmp.name, "erased.dsk"))
        meta, rows = prod.inventory(p)
        self.assertIn("/REAL", {r["path"] for r in rows})
        self.assertEqual(meta["skipped_invalid_entry_references"], 8)

    def test_cycle_protection_is_preserved(self):
        img = build([("LOOP", 2)])
        p = img.write(os.path.join(self.tmp.name, "cyclic.dsk"))
        _, rows = prod.inventory(p)
        self.assertEqual(len([r for r in rows if r["path"] == "/LOOP"]), 1)

    def test_unreadable_directory_sector_is_counted(self):
        img = S.Image(total_sectors=32)
        img.lsn0()
        # segment LSN past the end of a 32-sector image
        img.write_sector(2, S.make_fd(att=0x80, size=32, segments=[(9999, 1)]))
        p = img.write(os.path.join(self.tmp.name, "badseg.dsk"))
        meta, rows = prod.inventory(p)
        self.assertEqual(meta["skipped_unreadable_sectors"], 1)
        self.assertEqual(len(rows), 1)  # only the identification-sector row


class TestDiskName(unittest.TestCase):
    """COCO-Q001-F004 — 32-byte dd_nam with high-bit termination."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_full_32_character_name(self):
        name = "ABCDEFGHIJKLMNOPQRSTUVWXYZ123456"
        self.assertEqual(len(name), 32)
        img = S.Image(total_sectors=32)
        img.lsn0(name=name)
        img.write_sector(2, S.make_fd(att=0x80, size=32, segments=[(3, 1)]))
        img.write_sector(3, S.make_dir_block([]))
        p = img.write(os.path.join(self.tmp.name, "name32.dsk"))
        meta, _ = prod.inventory(p)
        self.assertEqual(meta["disk_name_dd_nam"], name)

    def test_short_name_still_terminates(self):
        img = S.Image(total_sectors=32)
        img.lsn0(name="DeskMate Disk")
        img.write_sector(2, S.make_fd(att=0x80, size=32, segments=[(3, 1)]))
        img.write_sector(3, S.make_dir_block([]))
        p = img.write(os.path.join(self.tmp.name, "nameshort.dsk"))
        meta, _ = prod.inventory(p)
        self.assertEqual(meta["disk_name_dd_nam"], "DeskMate Disk")

    def test_dd_nam_slice_is_32_bytes(self):
        self.assertEqual(prod.DD_NAM.stop - prod.DD_NAM.start, 32)
        self.assertEqual(prod.DD_NAM.start, 0x1F)


class TestCommandLine(unittest.TestCase):
    """COCO-Q001-F003 — controlled diagnostics and nonzero exit."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def _run(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = prod.main(argv)
        return rc, out.getvalue(), err.getvalue()

    def test_malformed_image_diagnostic_and_exit(self):
        p = os.path.join(self.tmp.name, "bad.dsk")
        with open(p, "wb") as fh:
            fh.write(b"\x00" * 200)
        rc, _, err = self._run([p])
        self.assertNotEqual(rc, 0)
        self.assertNotIn("Traceback", err)
        self.assertIn("error:", err)

    def test_ragged_image_diagnostic_and_exit(self):
        p = os.path.join(self.tmp.name, "ragged.dsk")
        with open(p, "wb") as fh:
            fh.write(b"\x00" * 1000)
        rc, _, err = self._run([p])
        self.assertEqual(rc, 2)
        self.assertNotIn("Traceback", err)

    def test_mixed_inputs_report_failure_but_keep_going(self):
        good = build([("OK", 4)])
        good.write_sector(4, S.make_fd(att=0x01, size=1, segments=[(5, 1)]))
        gp = good.write(os.path.join(self.tmp.name, "good.dsk"))
        bp = os.path.join(self.tmp.name, "bad.dsk")
        with open(bp, "wb") as fh:
            fh.write(b"\x00" * 200)
        rc, out, err = self._run([gp, bp])
        self.assertEqual(rc, 2)
        self.assertIn("/OK", out)
        self.assertIn("error:", err)

    def test_omitted_slots_are_announced_not_silent(self):
        img = build([("REAL", 4), ("ZERO", 0)])
        img.write_sector(4, S.make_fd(att=0x01, size=1, segments=[(5, 1)]))
        p = img.write(os.path.join(self.tmp.name, "note.dsk"))
        rc, out, err = self._run([p])
        self.assertEqual(rc, 0)
        self.assertIn("skipped_invalid_entry_references", out)
        self.assertIn("unusable", err)

    def test_csv_attributes_column_is_eight_characters(self):
        img = build([("REAL", 4)])
        img.write_sector(4, S.make_fd(att=0x01, size=1, segments=[(5, 1)]))
        p = img.write(os.path.join(self.tmp.name, "csv.dsk"))
        csv_path = os.path.join(self.tmp.name, "out.csv")
        rc, _, _ = self._run([p, "--csv", csv_path])
        self.assertEqual(rc, 0)
        with open(csv_path) as fh:
            lines = fh.read().splitlines()
        for line in lines[1:]:
            self.assertEqual(len(line.split(",")[3]), 8, line)


if __name__ == "__main__":
    unittest.main(verbosity=2)
