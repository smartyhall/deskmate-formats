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
* **Constrained profile.** The reader supports exactly one media profile: a
  *raw*, *256-byte-sector*, OS-9 Random Block File image of the kind used by
  the Tandy Colour Computer distribution media this campaign examined. The
  image length must be a whole number of 256-byte sectors and must agree with
  the identification sector's total-sector count. Images that do not satisfy
  that profile are rejected with a diagnostic rather than misparsed; this is
  not a general-purpose OS-9 RBF reader and makes no claim to support
  arbitrary RBF media, other sector sizes, non-raw containers or OS-9/68K
  variants.
* Deliberately partial: it does not validate the allocation bitmap, resolve
  file-type attributes, or decode module headers. Not a substitute for
  ToolShed's ``os9`` tool.
* Written for a project research campaign. Do not run it on untrusted input.

Malformed input
---------------
Structurally unusable images (too short, wrong sector quantisation, a root
file descriptor outside the image, ...) raise :class:`ImageError`. The command
line reports the problem on stderr and exits with status 2 instead of dumping
a traceback.

Individually unusable directory slots and sectors (an entry referring to LSN 0
or outside the image, an erased slot, a sector that cannot be read) are
skipped, counted and reported. The per-image counts always appear in the
printed metadata, and the command line also warns on stderr, so a listing that
omitted slots is never presented as a complete one. The exit status for such
an image is still 0, because the image itself parsed; the diagnostic is what
signals the omission. The vendor Colour Computer media examined in this
campaign contain erased ``0xE5`` directory slots of exactly this kind -- for
example ``/CMDS`` on the 1985 distribution image declares eight directory
sectors but only four hold entries -- so a nonzero exit for them would report
ordinary media as a failure.

Attribute strings
-----------------
Attributes are rendered in the conventional eight-character OS-9 form
``dsewrewr``, most significant bit first::

    bit 0x80  d   directory
    bit 0x40  s   single-user (non-sharable) file
    bit 0x20  e   public execute
    bit 0x10  w   public write
    bit 0x08  r   public read
    bit 0x04  e   owner execute
    bit 0x02  w   owner write
    bit 0x01  r   owner read

Verified 2026-12-25 against the NitrOS-9 ``ATTR`` command documentation
(CoCopedia), the ``delharc`` ``Os9Attrs`` bitflags (whose ``Display``
implementation uses the literal template ``--ewrewr`` with index 0 = ``d`` and
index 1 = ``s``), and the ``dsewrewr`` line printed by MAME's ``os9 id``.

Usage
-----
    python3 os9_rbf_inventory.py IMAGE [IMAGE ...] [--csv out.csv]
"""

import argparse
import csv
import sys

SECTOR = 256
ATTR_BITS = (
    (0x80, "d"),  # directory
    (0x40, "s"),  # single-user (non-sharable)
    (0x20, "e"),  # public execute
    (0x10, "w"),  # public write
    (0x08, "r"),  # public read
    (0x04, "e"),  # owner execute
    (0x02, "w"),  # owner write
    (0x01, "r"),  # owner read
)

# Offsets inside the LSN0 identification sector (include/os9path.h, lsn0_sect).
DD_TOT = slice(0, 3)
DD_TKS = slice(3, 4)
DD_MAP = slice(4, 6)
DD_BIT = slice(6, 8)
DD_DIR = slice(8, 11)
DD_NAM = slice(0x1F, 0x3F)  # 32 bytes


class ImageError(ValueError):
    """The image cannot be parsed as a raw 256-byte-sector OS-9 RBF image."""


def be(b):
    v = 0
    for byte in b:
        v = (v << 8) | byte
    return v


def os9_name(raw):
    """OS-9 directory entry name: high bit of the final character is set."""
    chars = []
    for byte in raw:
        if byte == 0:
            break
        if byte & 0x80:
            chars.append(chr(byte & 0x7F))
            break
        chars.append(chr(byte))
    return "".join(chars)


def attr_string(att):
    """Render an OS-9 attribute byte as the conventional 8-character string."""
    return "".join(letter if att & bit else "-" for bit, letter in ATTR_BITS)


class Image:
    """A raw 256-byte-sector OS-9 RBF image, validated on load."""

    def __init__(self, data, label="<image>"):
        self.data = data
        self.label = label
        if len(data) < SECTOR:
            raise ImageError(
                "%s: %d bytes is shorter than one 256-byte RBF sector"
                % (label, len(data))
            )
        if len(data) % SECTOR:
            raise ImageError(
                "%s: %d bytes is not a whole number of 256-byte sectors "
                "(only raw 256-byte-sector RBF images are supported)"
                % (label, len(data))
            )
        self.lsn0 = data[:SECTOR]
        self.total = be(self.lsn0[DD_TOT])
        self.track_sectors = self.lsn0[DD_TKS][0]
        self.bitmap_bytes = be(self.lsn0[DD_MAP])
        self.sectors_per_bit = be(self.lsn0[DD_BIT])
        self.root_fd_lsn = be(self.lsn0[DD_DIR])
        self.disk_name = os9_name(self.lsn0[DD_NAM])

        if self.total == 0:
            raise ImageError(
                "%s: identification sector is not an OS-9 RBF LSN0 "
                "(dd_tot is zero)" % label
            )
        if len(data) != self.total * SECTOR:
            raise ImageError(
                "%s: image is %d bytes but dd_tot declares %d sectors; "
                "at 256 bytes per sector that is %d bytes. Only raw, "
                "256-byte-sector RBF images whose length matches dd_tot "
                "are supported."
                % (label, len(data), self.total, self.total * SECTOR)
            )
        if self.root_fd_lsn == 0:
            raise ImageError(
                "%s: root file descriptor LSN is 0, which is the "
                "identification sector and not a file descriptor" % label
            )
        if not 0 < self.root_fd_lsn < self.total:
            raise ImageError(
                "%s: root file descriptor LSN %d is outside the image "
                "(%d sectors)" % (label, self.root_fd_lsn, self.total)
            )

    def sector(self, lsn):
        if not 0 <= lsn < self.total:
            raise ImageError(
                "%s: sector reference LSN %d is outside the image (%d sectors)"
                % (self.label, lsn, self.total)
            )
        start = lsn * SECTOR
        if start + SECTOR > len(self.data):
            raise ImageError(
                "%s: sector reference LSN %d is outside the image" % (self.label, lsn)
            )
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


class _Counters:
    """Counts of things the reader refused to interpret."""

    def __init__(self):
        self.invalid_entry_references = 0
        self.unreadable_sectors = 0

    def as_dict(self):
        return {
            "skipped_invalid_entry_references": self.invalid_entry_references,
            "skipped_unreadable_sectors": self.unreadable_sectors,
        }


def walk(img, dir_fd_lsn, prefix, rows, counters, limit_entries=4096, visited=None):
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
            except ImageError:
                counters.unreadable_sectors += 1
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
        # LSN 0 is the identification sector, never a file descriptor, and any
        # reference outside the image is unusable. Count and skip both rather
        # than emitting a phantom entry.
        if lsn == 0 or not 0 < lsn < img.total:
            counters.invalid_entry_references += 1
            continue
        try:
            child_att, child_size, child_segs = file_descriptor(img, lsn)
        except ImageError:
            counters.invalid_entry_references += 1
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
            walk(img, lsn, path, rows, counters, limit_entries, visited)


def inventory(path):
    """Inventory one image. Raises ImageError for structurally unusable input."""
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError as exc:
        raise ImageError("%s: %s" % (path, exc.strerror or exc)) from exc
    img = Image(data, label=path)
    counters = _Counters()
    rows = [
        {
            "path": "(identification sector)",
            "fd_lsn": 0,
            "attributes": "-" * len(ATTR_BITS),
            "is_directory": 1,
            "size_bytes": len(data),
            "data_segments": 0,
        }
    ]
    walk(img, img.root_fd_lsn, "", rows, counters)
    meta = {
        "image_bytes": len(data),
        "dd_tot_sectors": img.total,
        "sectors_per_track": img.track_sectors,
        "bitmap_bytes": img.bitmap_bytes,
        "sectors_per_allocation_bit": img.sectors_per_bit,
        "root_fd_lsn": img.root_fd_lsn,
        "disk_name_dd_nam": img.disk_name,
    }
    meta.update(counters.as_dict())
    return meta, rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("images", nargs="+")
    parser.add_argument("--csv", help="write all rows to this CSV file")
    args = parser.parse_args(argv)

    all_rows = []
    failures = 0
    incomplete = 0
    for path in args.images:
        try:
            meta, rows = inventory(path)
        except ImageError as exc:
            failures += 1
            print("error: %s" % exc, file=sys.stderr)
            continue
        print("==== %s" % path)
        for key, value in meta.items():
            print("     %-32s %s" % (key, value))
        print("     %-32s %d" % ("entries listed", len(rows) - 1))
        for row in rows:
            kind = "DIR " if row["is_directory"] and row["fd_lsn"] else "FILE"
            if row["path"] == "(identification sector)":
                kind = "INFO"
            print(
                "     %s %-8s %8d  %s"
                % (kind, row["attributes"], row["size_bytes"], row["path"])
            )
            entry = dict(row)
            entry["image"] = path.rsplit("/", 1)[-1]
            all_rows.append(entry)
        skipped = meta["skipped_invalid_entry_references"] + meta[
            "skipped_unreadable_sectors"
        ]
        if skipped:
            incomplete += 1
            print(
                "     note: %s: %d directory slots or sectors were unusable and "
                "are omitted from this listing" % (path, skipped),
                file=sys.stderr,
            )
        print()

    if args.csv and all_rows:
        fields = [
            "image",
            "path",
            "fd_lsn",
            "attributes",
            "is_directory",
            "size_bytes",
            "data_segments",
        ]
        with open(args.csv, "w", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            for row in all_rows:
                writer.writerow(row)
        print("wrote %s" % args.csv)

    if failures:
        print(
            "error: %d of %d image(s) could not be read as supported OS-9 RBF "
            "images" % (failures, len(args.images)),
            file=sys.stderr,
        )
        return 2
    if incomplete:
        print(
            "note: %d image(s) listed with omitted slots; see the per-image "
            "counts above" % incomplete,
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
