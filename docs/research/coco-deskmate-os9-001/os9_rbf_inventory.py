#!/usr/bin/env python3
"""Read-only OS-9 RBF image inventory for preliminary CoCo DeskMate research.

Purpose
-------
List the directory tree of an OS-9 (RBF) floppy image without an emulator or
third-party tooling, so that the structure of surviving Colour Computer
DeskMate distribution media can be recorded reproducibly.

Scope and limits
----------------
* Reads only. The image is opened ``rb`` and never modified.
* Understands the RBF identification sector, file-descriptor segments and
  32-byte directory entries, as laid out by the ToolShed/NitrOS-9 headers
  (``include/os9path.h`` at nitros9project/toolshed, consulted 2026-12-23).
* Deliberately partial: it does not validate the allocation bitmap, resolve
  file-type attributes, or decode module headers. Not a substitute for
  ToolShed's ``os9`` tool.
* Written for a project research campaign. Do not run it on untrusted input.

Usage
-----
    python3 os9_rbf_inventory.py IMAGE [IMAGE ...] [--csv out.csv]
"""

import argparse
import csv
import sys

SECTOR = 256
ATTR_BITS = "dsewpr"


def be(b):
    v = 0
    for byte in b:
        v = (v << 8) | byte
    return v


def os9_name(raw):
    """OS-9 directory entry name: high bit of the final character is set."""
    chars = []
    for i, byte in enumerate(raw):
        if byte == 0:
            break
        if byte & 0x80:
            chars.append(chr(byte & 0x7F))
            break
        chars.append(chr(byte))
    return "".join(chars)


def attr_string(att):
    out = []
    for bit, letter in zip((0x80, 0x40, 0x20, 0x10, 0x08, 0x04, 0x02), ATTR_BITS):
        out.append(letter if att & bit else "-")
    return "".join(out)


class Image:
    def __init__(self, data):
        self.data = data
        self.lsn0 = data[:SECTOR]
        self.total = be(self.lsn0[0:3])
        self.track_sectors = self.lsn0[3]
        self.bitmap_bytes = be(self.lsn0[4:6])
        self.sectors_per_bit = be(self.lsn0[6:8])
        self.root_fd_lsn = be(self.lsn0[8:11])
        self.disk_name = os9_name(self.lsn0[0x1F:0x3E])

    def sector(self, lsn):
        start = lsn * SECTOR
        if start + SECTOR > len(self.data):
            raise ValueError("LSN %d outside image" % lsn)
        return self.data[start : start + SECTOR]


def file_descriptor(img, lsn):
    """Return (attributes, size, segment list) for an FD at ``lsn``."""
    fd = img.sector(lsn)
    att = fd[0]
    size = be(fd[9:13])
    segments = []
    for i in range(48):
        base = 16 + i * 5
        if base + 5 > len(fd):
            break
        seg_lsn = be(fd[base : base + 3])
        seg_num = be(fd[base + 3 : base + 5])
        if seg_num == 0:
            break
        segments.append((seg_lsn, seg_num))
    return att, size, segments


def walk(img, dir_fd_lsn, prefix, rows, limit_entries=4096, visited=None):
    if visited is None:
        visited = set()
    if dir_fd_lsn in visited:
        return
    visited.add(dir_fd_lsn)
    att, size, segments = file_descriptor(img, dir_fd_lsn)
    entries = []
    for seg_lsn, seg_num in segments:
        for offset in range(seg_num):
            try:
                block = img.sector(seg_lsn + offset)
            except ValueError:
                continue
            for i in range(0, SECTOR, 32):
                chunk = block[i : i + 32]
                if len(chunk) < 32 or chunk[0] == 0:
                    continue
                name = os9_name(chunk[0:29])
                lsn = be(chunk[29:32])
                # '.' and '..' are real entries that would recurse forever.
                if name and name not in (".", ".."):
                    entries.append((name, lsn))
                if len(entries) >= limit_entries:
                    break
    for name, lsn in entries:
        try:
            child_att, child_size, child_segs = file_descriptor(img, lsn)
        except ValueError:
            continue
        is_dir = bool(child_att & 0x80)
        path = prefix + "/" + name
        rows.append(
            {
                "path": path,
                "fd_lsn": lsn,
                "attributes": attr_string(child_att),
                "is_directory": int(is_dir),
                "size_bytes": child_size,
                "data_segments": len(child_segs),
            }
        )
        if is_dir:
            walk(img, lsn, path, rows, limit_entries, visited)


def inventory(path):
    with open(path, "rb") as fh:
        data = fh.read()
    img = Image(data)
    rows = [
        {
            "path": "(identification sector)",
            "fd_lsn": 0,
            "attributes": "-" * 7,
            "is_directory": 1,
            "size_bytes": len(data),
            "data_segments": 0,
        }
    ]
    walk(img, img.root_fd_lsn, "", rows)
    meta = {
        "image_bytes": len(data),
        "dd_tot_sectors": img.total,
        "sectors_per_track": img.track_sectors,
        "bitmap_bytes": img.bitmap_bytes,
        "sectors_per_allocation_bit": img.sectors_per_bit,
        "root_fd_lsn": img.root_fd_lsn,
        "disk_name_dd_nam": img.disk_name,
    }
    return meta, rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("images", nargs="+")
    parser.add_argument("--csv", help="write all rows to this CSV file")
    args = parser.parse_args(argv)

    all_rows = []
    for path in args.images:
        meta, rows = inventory(path)
        print("==== %s" % path)
        for key, value in meta.items():
            print("     %-32s %s" % (key, value))
        print("     %-32s %d" % ("entries listed", len(rows) - 1))
        for row in rows:
            kind = "DIR " if row["is_directory"] and row["fd_lsn"] else "FILE"
            if row["path"] == "(identification sector)":
                kind = "INFO"
            print("     %s %-7s %8d  %s" % (kind, row["attributes"], row["size_bytes"], row["path"]))
            entry = dict(row)
            entry["image"] = path.rsplit("/", 1)[-1]
            all_rows.append(entry)
        print()

    if args.csv:
        fields = ["image", "path", "fd_lsn", "attributes", "is_directory", "size_bytes", "data_segments"]
        with open(args.csv, "w", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            for row in all_rows:
                writer.writerow(row)
        print("wrote %s" % args.csv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
