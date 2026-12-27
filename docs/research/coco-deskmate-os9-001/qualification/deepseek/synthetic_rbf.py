#!/usr/bin/env python3
"""Synthetic OS-9 RBF image builder for qualification tests.

Original qualification artifact. It builds small, entirely synthetic OS-9
Random Block File images (no vendor bytes) from the layout in ToolShed's
include/os9path.h, so the producer's reader can be exercised independently.

Reference (consulted 2026-12-23):
  nitros9project/toolshed  include/os9path.h  (fd_stats, lsn0_sect,
      os9_dir_entry), libmisc/libmisccococonv.c (OS9AttrToString).
"""

import struct

SECTOR = 256


def put_lsn0(
    total,
    tks=18,
    mapbytes=79,
    bit=1,
    root_lsn=2,
    name="TEST DISK",
):
    b = bytearray(SECTOR)
    b[0:3] = total.to_bytes(3, "big")
    b[3] = tks & 0xFF
    b[4:6] = mapbytes.to_bytes(2, "big")
    b[6:8] = bit.to_bytes(2, "big")
    b[8:11] = root_lsn.to_bytes(3, "big")
    raw = bytearray(32)
    nb = name.encode("latin-1")
    raw[: len(nb)] = nb
    if nb:
        raw[len(nb) - 1] |= 0x80
    b[0x1F:0x3F] = raw
    return bytes(b)


def make_fd(att=0, size=0, segments=()):
    """Create a 256-byte OS-9 file descriptor sector.

    segments: iterable of (lsn, count) pairs.
    """
    b = bytearray(SECTOR)
    b[0] = att & 0xFF
    b[9:13] = struct.pack(">I", size)
    for i, (lsn, count) in enumerate(segments):
        if i >= 48:
            raise ValueError("too many segments")
        base = 0x10 + i * 5
        b[base : base + 3] = lsn.to_bytes(3, "big")
        b[base + 3 : base + 5] = count.to_bytes(2, "big")
    return bytes(b)


def make_dir_block(entries):
    """Create a 256-byte directory block from [(name, lsn), ...].

    Names are converted to OS-9 form: last character gets bit 7 set.
    A name of None or zero-length marks an empty (unused) slot.
    """
    block = bytearray(SECTOR)
    for slot, item in enumerate(entries):
        if item is None:
            continue
        name, lsn = item
        if slot * 32 >= SECTOR:
            raise ValueError("too many entries for one block")
        raw = bytearray(29)
        if name:
            nb = name.encode("latin-1")
            if len(nb) > 29:
                raise ValueError("name too long")
            raw[: len(nb)] = nb
            raw[len(nb) - 1] |= 0x80
        off = slot * 32
        block[off : off + 29] = raw
        block[off + 29 : off + 32] = lsn.to_bytes(3, "big")
    return bytes(block)


class Image:
    def __init__(self, total_sectors=64):
        self.total = total_sectors
        self.sectors = [bytearray(SECTOR) for _ in range(total_sectors)]

    def write_sector(self, lsn, data):
        if len(data) != SECTOR:
            raise ValueError("sector data must be 256 bytes")
        self.sectors[lsn] = bytearray(data)

    def lsn0(self, **kw):
        self.sectors[0] = bytearray(put_lsn0(self.total, **kw))

    def to_bytes(self):
        return b"".join(bytes(s) for s in self.sectors)

    def write(self, path):
        with open(path, "wb") as fh:
            fh.write(self.to_bytes())
        return path


def minimal_image(path=None):
    """Smallest well-formed RBF image: root dir with one file."""
    img = Image(total_sectors=32)
    img.lsn0()
    # root FD at LSN 2, one directory block at LSN 3
    img.write_sector(2, make_fd(att=0x80, size=32, segments=[(3, 1)]))
    img.write_sector(3, make_dir_block([("HELLO", 4)]))
    # file FD at LSN 4, data at LSN 5
    img.write_sector(4, make_fd(att=0x01, size=5, segments=[(5, 1)]))
    img.write_sector(5, b"hello".ljust(SECTOR, b"\x00"))
    return img.write(path) if path else img.to_bytes()


if __name__ == "__main__":
    import sys

    out = sys.argv[1] if len(sys.argv) > 1 else "synthetic_min.dsk"
    minimal_image(out)
    print("wrote", out)
