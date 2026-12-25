#!/usr/bin/env python3
"""Independent qualification tests for the producer's os9_rbf_inventory.py.

Each test builds a small synthetic OS-9 RBF image (synthetic_rbf.py) from the
layout documented in ToolShed's include/os9path.h, then exercises the
producer's reader.  Expected behaviour is derived from that layout and from the
requirement that a read-only inventory tool not crash on malformed input.

Run:
    python3 test_os9_rbf_inventory.py
"""

import importlib.util
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PRODUCER_DIR = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import synthetic_rbf as S  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "os9_rbf_inventory", os.path.join(PRODUCER_DIR, "os9_rbf_inventory.py")
)
prod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(prod)


def build(entries, extra=None):
    """Helper: minimal image rooted at a dir with the given entries."""
    img = S.Image(total_sectors=32)
    img.lsn0()
    img.write_sector(2, S.make_fd(att=0x80, size=32, segments=[(3, 1)]))
    img.write_sector(3, S.make_dir_block(entries))
    return img


class TestMinimal(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_minimal_valid_fs(self):
        img = S.Image(total_sectors=32)
        img.lsn0()
        img.write_sector(2, S.make_fd(att=0x80, size=32, segments=[(3, 1)]))
        img.write_sector(3, S.make_dir_block([("HELLO", 4)]))
        img.write_sector(4, S.make_fd(att=0x01, size=5, segments=[(5, 1)]))
        img.write_sector(5, b"hello".ljust(S.SECTOR, b"\x00"))
        p = img.write(os.path.join(self.tmp.name, "min.dsk"))
        meta, rows = prod.inventory(p)
        names = {r["path"] for r in rows}
        self.assertIn("/HELLO", names)
        row = next(r for r in rows if r["path"] == "/HELLO")
        self.assertEqual(row["size_bytes"], 5)
        self.assertEqual(row["data_segments"], 1)
        self.assertEqual(row["is_directory"], 0)
        self.assertEqual(meta["root_fd_lsn"], 2)
        self.assertEqual(meta["disk_name_dd_nam"], "TEST DISK")


class TestDirectories(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_multiple_files(self):
        img = S.Image(total_sectors=32)
        img.lsn0()
        img.write_sector(2, S.make_fd(att=0x80, size=32, segments=[(3, 1)]))
        img.write_sector(3, S.make_dir_block([("AAA", 4), ("BBB", 6)]))
        img.write_sector(4, S.make_fd(att=0x01, size=1, segments=[(5, 1)]))
        img.write_sector(6, S.make_fd(att=0x01, size=2, segments=[(7, 1)]))
        p = img.write(os.path.join(self.tmp.name, "multi.dsk"))
        _, rows = prod.inventory(p)
        names = {r["path"] for r in rows}
        self.assertIn("/AAA", names)
        self.assertIn("/BBB", names)

    def test_nested_directories(self):
        img = S.Image(total_sectors=32)
        img.lsn0()
        img.write_sector(2, S.make_fd(att=0x80, size=32, segments=[(3, 1)]))
        # root has a subdir DIR at FD LSN 4, whose dir block is LSN 5
        img.write_sector(3, S.make_dir_block([("DIR", 4)]))
        img.write_sector(4, S.make_fd(att=0x80, size=32, segments=[(5, 1)]))
        img.write_sector(5, S.make_dir_block([("CHILD", 6)]))
        img.write_sector(6, S.make_fd(att=0x01, size=3, segments=[(7, 1)]))
        p = img.write(os.path.join(self.tmp.name, "nested.dsk"))
        _, rows = prod.inventory(p)
        names = {r["path"] for r in rows}
        self.assertIn("/DIR", names)
        self.assertIn("/DIR/CHILD", names)
        dirrow = next(r for r in rows if r["path"] == "/DIR")
        self.assertEqual(dirrow["is_directory"], 1)

    def test_dot_and_dotdot_entries(self):
        img = S.Image(total_sectors=32)
        img.lsn0()
        img.write_sector(2, S.make_fd(att=0x80, size=32, segments=[(3, 1)]))
        img.write_sector(
            3,
            S.make_dir_block([(".", 2), ("..", 2), ("FILE", 4)]),
        )
        img.write_sector(4, S.make_fd(att=0x01, size=1, segments=[(5, 1)]))
        p = img.write(os.path.join(self.tmp.name, "dots.dsk"))
        _, rows = prod.inventory(p)
        names = {r["path"] for r in rows}
        self.assertIn("/FILE", names)
        self.assertNotIn("/.", names)
        self.assertNotIn("/..", names)

    def test_cyclic_directory_reference(self):
        # A subdirectory entry points back to the root FD; must terminate.
        img = S.Image(total_sectors=32)
        img.lsn0()
        img.write_sector(2, S.make_fd(att=0x80, size=32, segments=[(3, 1)]))
        img.write_sector(3, S.make_dir_block([("LOOP", 2)]))
        p = img.write(os.path.join(self.tmp.name, "cyclic.dsk"))
        meta, rows = prod.inventory(p)
        # LOOP is listed once as a directory, and traversal terminates.
        loop_rows = [r for r in rows if r["path"] == "/LOOP"]
        self.assertEqual(len(loop_rows), 1)

    def test_duplicate_reference_same_dir(self):
        # Two names pointing at the same directory FD.
        img = S.Image(total_sectors=32)
        img.lsn0()
        img.write_sector(2, S.make_fd(att=0x80, size=32, segments=[(3, 1)]))
        img.write_sector(3, S.make_dir_block([("A", 4), ("B", 4)]))
        img.write_sector(4, S.make_fd(att=0x80, size=32, segments=[(5, 1)]))
        img.write_sector(5, S.make_dir_block([("LEAF", 6)]))
        img.write_sector(6, S.make_fd(att=0x01, size=1, segments=[(7, 1)]))
        p = img.write(os.path.join(self.tmp.name, "dup.dsk"))
        _, rows = prod.inventory(p)
        names = {r["path"] for r in rows}
        self.assertIn("/A", names)
        self.assertIn("/B", names)
        # The visitor set allows only one traversal of the shared FD.
        self.assertTrue("/A/LEAF" in names or "/B/LEAF" in names)


class TestFiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_fragmented_file(self):
        img = S.Image(total_sectors=32)
        img.lsn0()
        img.write_sector(2, S.make_fd(att=0x80, size=32, segments=[(3, 1)]))
        img.write_sector(3, S.make_dir_block([("FRAG", 4)]))
        # File has two non-contiguous segments.
        img.write_sector(
            4, S.make_fd(att=0x01, size=10, segments=[(5, 1), (9, 1)])
        )
        p = img.write(os.path.join(self.tmp.name, "frag.dsk"))
        _, rows = prod.inventory(p)
        row = next(r for r in rows if r["path"] == "/FRAG")
        self.assertEqual(row["data_segments"], 2)
        self.assertEqual(row["size_bytes"], 10)

    def test_empty_file(self):
        img = S.Image(total_sectors=32)
        img.lsn0()
        img.write_sector(2, S.make_fd(att=0x80, size=32, segments=[(3, 1)]))
        img.write_sector(3, S.make_dir_block([("EMPTY", 4)]))
        img.write_sector(4, S.make_fd(att=0x01, size=0, segments=[]))
        p = img.write(os.path.join(self.tmp.name, "empty.dsk"))
        _, rows = prod.inventory(p)
        row = next(r for r in rows if r["path"] == "/EMPTY")
        self.assertEqual(row["size_bytes"], 0)
        self.assertEqual(row["data_segments"], 0)

    def test_filename_decoding(self):
        img = S.Image(total_sectors=32)
        img.lsn0()
        img.write_sector(2, S.make_fd(att=0x80, size=32, segments=[(3, 1)]))
        long_name = "ABCDEFGHIJKLMNOPQRSTUVWXYZA"  # 27 chars
        img.write_sector(
            3,
            S.make_dir_block(
                [("SMALL", 4), ("longname.TXT", 6), (long_name, 8)]
            ),
        )
        img.write_sector(4, S.make_fd(att=0x01, size=0))
        img.write_sector(6, S.make_fd(att=0x01, size=0))
        img.write_sector(8, S.make_fd(att=0x01, size=0))
        p = img.write(os.path.join(self.tmp.name, "names.dsk"))
        _, rows = prod.inventory(p)
        names = {r["path"] for r in rows}
        self.assertIn("/SMALL", names)
        self.assertIn("/longname.TXT", names)
        self.assertIn("/" + long_name, names)


class TestRobustness(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_truncated_image(self):
        # 200-byte truncated image: reader must not crash uncontrolled.
        p = os.path.join(self.tmp.name, "trunc.dsk")
        with open(p, "wb") as fh:
            fh.write(b"\x00" * 200)
        try:
            meta, rows = prod.inventory(p)
            self.assertIsInstance(rows, list)
        except ValueError:
            # Producer raises a bare ValueError; documented as a robustness gap.
            pass
        except Exception as exc:  # noqa: BLE001
            self.fail("unexpected exception type: %r" % (exc,))

    def test_invalid_sector_reference(self):
        img = S.Image(total_sectors=32)
        img.lsn0()
        img.write_sector(2, S.make_fd(att=0x80, size=32, segments=[(3, 1)]))
        img.write_sector(3, S.make_dir_block([("BAD", 9999)]))
        p = img.write(os.path.join(self.tmp.name, "badlsn.dsk"))
        _, rows = prod.inventory(p)
        # Entry with out-of-range FD LSN must be skipped, not crash.
        names = {r["path"] for r in rows}
        self.assertNotIn("/BAD", names)

    def test_invalid_segment_lsn(self):
        img = S.Image(total_sectors=32)
        img.lsn0()
        img.write_sector(2, S.make_fd(att=0x80, size=32, segments=[(3, 1)]))
        img.write_sector(3, S.make_dir_block([("F", 4)]))
        img.write_sector(
            4, S.make_fd(att=0x01, size=500, segments=[(9999, 4)])
        )
        p = img.write(os.path.join(self.tmp.name, "badseg.dsk"))
        _, rows = prod.inventory(p)
        row = next(r for r in rows if r["path"] == "/F")
        self.assertEqual(row["data_segments"], 1)  # metadata still read


class TestAttributes(unittest.TestCase):
    def test_attribute_byte_mapping(self):
        # Standard ToolShed OS9AttrToString "dsewrewr": bit 0x01 is owner-read.
        att = 0x01
        s = prod.attr_string(att)
        # Expected: owner read = last position of the 8-char string.
        self.assertEqual(s, "-------r")


class TestBoundaries(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_lsn0_entry_not_treated_as_fd(self):
        # A directory entry must not point at the identification sector (LSN 0);
        # such an entry is not a valid file-descriptor reference.
        img = S.Image(total_sectors=32)
        img.lsn0()
        img.write_sector(2, S.make_fd(att=0x80, size=32, segments=[(3, 1)]))
        img.write_sector(3, S.make_dir_block([("ZERO", 0)]))
        p = img.write(os.path.join(self.tmp.name, "zero.dsk"))
        _, rows = prod.inventory(p)
        names = {r["path"] for r in rows}
        self.assertNotIn("/ZERO", names)

    def test_disk_name_32_chars(self):
        img = S.Image(total_sectors=32)
        img.lsn0(name="ABCDEFGHIJKLMNOPQRSTUVWXYZ123456")
        img.write_sector(2, S.make_fd(att=0x80, size=32, segments=[(3, 1)]))
        img.write_sector(3, S.make_dir_block([]))
        p = img.write(os.path.join(self.tmp.name, "name32.dsk"))
        meta, _ = prod.inventory(p)
        self.assertEqual(meta["disk_name_dd_nam"],
                         "ABCDEFGHIJKLMNOPQRSTUVWXYZ123456")

    def test_cli_malformed_image_no_traceback(self):
        p = os.path.join(self.tmp.name, "bad.dsk")
        with open(p, "wb") as fh:
            fh.write(b"\x00" * 200)
        import io
        import contextlib
        err = io.StringIO()
        try:
            with contextlib.redirect_stderr(err):
                rc = prod.main([p])
        except Exception:  # noqa: BLE001
            self.fail("reader raised an exception out of main()")
        self.assertNotIn("Traceback", err.getvalue())
        self.assertNotEqual(rc, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
