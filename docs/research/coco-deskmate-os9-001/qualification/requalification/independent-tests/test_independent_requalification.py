#!/usr/bin/env python3
"""Independent requalification tests for the OS-9 RBF inventory reader.

Campaign FP-Q008 / COCO-REQUAL-001-DEEPSEEK.

These tests are written independently of the producer's remediation suite. The
expected attribute mapping is derived here from the published OS-9 FAP bit
constants (ToolShed include/os9path.h and the NitrOS-9 ATTR display), not read
back out of the implementation under test. Synthetic fixtures only; no vendor
bytes are used.

Run:
  python -m pytest docs/research/coco-deskmate-os9-001/qualification/requalification/independent-tests/test_independent_requalification.py
"""

import contextlib
import io
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

_HERE = pathlib.Path(__file__).resolve()
_RESEARCH = _HERE.parents[3]
sys.path.insert(0, str(_RESEARCH))
sys.path.insert(0, str(_RESEARCH / "qualification" / "deepseek"))

import os9_rbf_inventory as inv  # noqa: E402
import synthetic_rbf as syn  # noqa: E402

READER = str(_RESEARCH / "os9_rbf_inventory.py")

# Independent expected mapping from the OS-9 FAP constants.
#   FAP_DIR 0x80 d, FAP_SINGLE 0x40 s,
#   FAP_PEXEC 0x20 e, FAP_PWRITE 0x10 w, FAP_PREAD 0x08 r,
#   FAP_EXEC 0x04 e, FAP_WRITE 0x02 w, FAP_READ 0x01 r
_FAP = (
    (0x80, "d"), (0x40, "s"),
    (0x20, "e"), (0x10, "w"), (0x08, "r"),
    (0x04, "e"), (0x02, "w"), (0x01, "r"),
)


def expected_attr(byte):
    return "".join(ch if byte & bit else "-" for bit, ch in _FAP)


def build(entries, extra=None):
    img = syn.Image(total_sectors=32)
    img.lsn0()
    img.write_sector(2, syn.make_fd(att=0x80, size=32, segments=[(3, 1)]))
    img.write_sector(3, syn.make_dir_block(entries))
    if extra:
        for lsn, data in extra.items():
            img.write_sector(lsn, data)
    return img.to_bytes()


class AttributeMappingTests(unittest.TestCase):
    def test_all_256_values_independently(self):
        for value in range(256):
            self.assertEqual(inv.attr_string(value), expected_attr(value), hex(value))

    def test_each_single_bit(self):
        cases = {
            0x80: "d-------", 0x40: "-s------", 0x20: "--e-----",
            0x10: "---w----", 0x08: "----r---", 0x04: "-----e--",
            0x02: "------w-", 0x01: "-------r",
        }
        for bit, want in cases.items():
            self.assertEqual(inv.attr_string(bit), want)
            self.assertEqual(inv.attr_string(bit), expected_attr(bit))

    def test_public_vs_owner_distinction(self):
        self.assertEqual(inv.attr_string(0x08), "----r---")  # public read
        self.assertEqual(inv.attr_string(0x01), "-------r")  # owner read
        self.assertEqual(inv.attr_string(0x20), "--e-----")  # public exec
        self.assertEqual(inv.attr_string(0x04), "-----e--")  # owner exec

    def test_cmds_directory_example(self):
        # /CMDS directory attribute in distribution-media-inventory.csv
        self.assertEqual(inv.attr_string(0xBF), "d-ewrewr")


class SectorProfileTests(unittest.TestCase):
    def test_non_multiple_rejected(self):
        bad = syn.minimal_image()[:-7]
        with self.assertRaises(inv.ImageError):
            inv.Image(bad)

    def test_short_rejected(self):
        with self.assertRaises(inv.ImageError):
            inv.Image(b"\x00" * 10)

    def test_dd_tot_mismatch_rejected(self):
        raw = bytearray(syn.minimal_image())
        raw[0:3] = (33).to_bytes(3, "big")  # declares 33, file has 32
        with self.assertRaises(inv.ImageError):
            inv.Image(bytes(raw))

    def test_dd_tot_zero_rejected(self):
        raw = bytearray(syn.minimal_image())
        raw[0:3] = (0).to_bytes(3, "big")
        with self.assertRaises(inv.ImageError):
            inv.Image(bytes(raw))


class DiskNameBoundaryTests(unittest.TestCase):
    def test_32_char_name_preserved(self):
        img = syn.Image(total_sectors=32)
        # 32-byte name field with high bit on final (32nd) character
        img.lsn0(name="ABCDEFGHIJKLMNOPQRSTUVWXYZ123456")
        img.write_sector(2, syn.make_fd(att=0x80, size=32, segments=[(3, 1)]))
        img.write_sector(3, syn.make_dir_block([]))
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "i.dsk")
            img.write(p)
            meta = inv.Image(img.to_bytes()).disk_name
        self.assertEqual(meta, "ABCDEFGHIJKLMNOPQRSTUVWXYZ123456")
        self.assertEqual(len(meta), 32)

    def test_name_does_not_consume_next_field(self):
        # The dd_nam field ends at offset 0x3F; a guaranteed sentinel follows.
        raw = bytearray(syn.minimal_image())
        raw[0x1F:0x3F] = b"A" * 31 + bytes([0x80 | ord("Z")])
        raw[0x3F] = 0xFF
        self.assertEqual(inv.Image(bytes(raw)).disk_name, "A" * 31 + "Z")

    def test_high_bit_terminates(self):
        raw = bytearray(syn.minimal_image())
        namefield = bytearray(32)
        namefield[0:4] = b"DISK"
        namefield[3] |= 0x80
        raw[0x1F:0x3F] = namefield
        self.assertEqual(inv.Image(bytes(raw)).disk_name, "DISK")


class EntryReferenceTests(unittest.TestCase):
    def _inventory(self, data):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "i.dsk")
            with open(p, "wb") as fh:
                fh.write(data)
            return inv.inventory(p)

    def test_zero_lsn_entry_skipped_and_counted(self):
        data = build([("ZERO", 0), ("HELLO", 4)],
                     extra={4: syn.make_fd(att=0x01, size=5, segments=[(5, 1)]),
                            5: b"hello".ljust(256, b"\x00")})
        meta, rows = self._inventory(data)
        paths = [r["path"] for r in rows]
        self.assertNotIn("/ZERO", paths)
        self.assertIn("/HELLO", paths)
        self.assertGreaterEqual(meta["skipped_invalid_entry_references"], 1)

    def test_out_of_range_lsn_skipped_and_counted(self):
        data = build([("BAD", 9999), ("HELLO", 4)],
                     extra={4: syn.make_fd(att=0x01, size=1, segments=[(5, 1)]),
                            5: b"x".ljust(256, b"\x00")})
        meta, rows = self._inventory(data)
        paths = [r["path"] for r in rows]
        self.assertNotIn("/BAD", paths)
        self.assertIn("/HELLO", paths)
        self.assertGreaterEqual(meta["skipped_invalid_entry_references"], 1)

    def test_directory_cycle_terminates(self):
        # root FD (lsn 2) -> dir block (lsn 3) -> entry pointing back to lsn 2
        data = build([("LOOP", 2), ("HELLO", 4)],
                     extra={4: syn.make_fd(att=0x01, size=1, segments=[(5, 1)]),
                            5: b"x".ljust(256, b"\x00")})
        meta, rows = self._inventory(data)
        # Terminates and still lists the file; visited set prevents recursion.
        self.assertIn("/HELLO", [r["path"] for r in rows])
        self.assertLess(len(rows), 50)

    def test_invalid_fd_segment_does_not_crash(self):
        # An FD whose segment points outside the image.
        data = build([("BROKEN", 4)],
                     extra={4: syn.make_fd(att=0x80, size=32, segments=[(900, 1)])})
        meta, rows = self._inventory(data)
        self.assertIn("/BROKEN", [r["path"] for r in rows])
        self.assertGreaterEqual(meta["skipped_unreadable_sectors"], 1)


class CliBehaviourTests(unittest.TestCase):
    def test_malformed_image_exit2_no_traceback(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "bad.dsk")
            with open(p, "wb") as fh:
                fh.write(b"\x00" * 100)
            proc = subprocess.run([sys.executable, READER, p],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2)
            self.assertNotIn("Traceback", proc.stderr)

    def test_read_only(self):
        data = build([("HELLO", 4)],
                     extra={4: syn.make_fd(att=0x01, size=3, segments=[(5, 1)]),
                            5: b"abc".ljust(256, b"\x00")})
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "i.dsk")
            with open(p, "wb") as fh:
                fh.write(data)
            inv.inventory(p)
            with open(p, "rb") as fh:
                self.assertEqual(fh.read(), data)

    def test_csv_quoting(self):
        data = build([('A,B"Q', 4)],
                     extra={4: syn.make_fd(att=0x01, size=1, segments=[(5, 1)]),
                            5: b"x".ljust(256, b"\x00")})
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "i.dsk")
            out = os.path.join(td, "o.csv")
            with open(p, "wb") as fh:
                fh.write(data)
            proc = subprocess.run([sys.executable, READER, p, "--csv", out],
                                  capture_output=True, text=True, cwd=td)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            import csv
            with open(out, newline="") as fh:
                rows = list(csv.DictReader(fh))
            self.assertTrue(any(r["path"] == '/A,B"Q' for r in rows))


if __name__ == "__main__":
    unittest.main()
