#!/usr/bin/env python3
"""Independent read-only OS-9 RBF directory lister (qualification artifact).

This is an **independent qualification artifact** written to cross-check the
producer's ``os9_rbf_inventory.py``. It is NOT a replacement for the producer's
work and is not intended for general use.

Layout reference (independently consulted 2026-12-23):
  NitrOS-9 ToolShed, include/os9path.h  (fd_stats, lsn0_sect, os9_dir_entry)
  NitrOS-9 ToolShed, libmisc/libmisccococonv.c  (OS9AttrToString, name rule)
  NitrOS-9 ToolShed, libcoco/libcocoopen.c / os9/os9dir.c

Structure used (big-endian, 256-byte sector, 32-byte directory entry):

  LSN 0 identification sector
    $00 dd_tot[3]   total sectors
    $03 dd_tks[1]   sectors per track
    $04 dd_map[2]   bytes in allocation bitmap
    $06 dd_bit[2]   sectors per allocation bit
    $08 dd_dir[3]   LSN of the root directory's file descriptor
    $1F dd_nam[32]  disk name (last char high-bit terminated)

  Directory entry (32 bytes)
    name[29] : OS-9 name, last character has bit 7 set
    lsn[3]   : LSN of the file descriptor sector

  File descriptor (one 256-byte sector)
    $00 fd_att      attribute byte
    $01 fd_own[2]   owner
    $03 fd_dat[5]
    $08 fd_lnk      link count
    $09 fd_siz[4]   file size bytes (big-endian)
    $0D fd_creat[3]
    $10 fd_seg[48]  segment list, each {lsn[3], num[2]}

Attribute byte (ToolShed OS9AttrToString, string "dsewrewr"):
  0x80 d  directory
  0x40 s  single user
  0x20 e  public execute
  0x10 w  public write
  0x08 r  public read
  0x04 e  owner execute
  0x02 w  owner write
  0x01 r  owner read
"""

import hashlib
import json
import struct
import sys
import zlib

SECTOR = 256
ATTR_TEMPLATE = "dsewrewr"


def u24(b, off):
    return (b[off] << 16) | (b[off + 1] << 8) | b[off + 2]


def u16(b, off):
    return (b[off] << 8) | b[off + 1]


def u32(b, off):
    return struct.unpack(">I", b[off : off + 4])[0]


def os9_name(raw):
    """Decode a name field. Last char carries the high bit; stop there."""
    out = []
    for byte in raw:
        if byte == 0:
            break
        if byte & 0x80:
            out.append(chr(byte & 0x7F))
            break
        out.append(chr(byte))
    return "".join(out)


def attr_string(att):
    return "".join(
        (ATTR_TEMPLATE[i] if att & (1 << (7 - i)) else "-") for i in range(8)
    )


class Image:
    def __init__(self, data):
        self.data = data
        self.size = len(data)
        lsn0 = data[:SECTOR]
        self.dd_tot = u24(lsn0, 0x00)
        self.dd_tks = lsn0[0x03]
        self.dd_map = u16(lsn0, 0x04)
        self.dd_bit = u16(lsn0, 0x06)
        self.dd_dir = u24(lsn0, 0x08)
        self.dd_nam = os9_name(lsn0[0x1F:0x3F])  # full 32-byte field

    def sector(self, lsn):
        start = lsn * SECTOR
        if start < 0 or start + SECTOR > self.size:
            raise ValueError("LSN %d outside image" % lsn)
        return self.data[start : start + SECTOR]

    def fd(self, lsn):
        fd = self.sector(lsn)
        att = fd[0]
        size = u32(fd, 0x09)
        segs = []
        for i in range(48):
            base = 0x10 + i * 5
            seg_lsn = u24(fd, base)
            seg_num = u16(fd, base + 3)
            if seg_num == 0:
                break
            segs.append((seg_lsn, seg_num))
        return att, size, segs


def walk(img, dir_lsn, prefix, rows, visited, depth=0):
    if dir_lsn in visited or depth > 64:
        return
    visited.add(dir_lsn)
    try:
        att, size, segs = img.fd(dir_lsn)
    except ValueError:
        return
    entries = []
    for seg_lsn, seg_num in segs:
        for off in range(seg_num):
            try:
                block = img.sector(seg_lsn + off)
            except ValueError:
                continue
            for i in range(0, SECTOR, 32):
                chunk = block[i : i + 32]
                if chunk[0] == 0:
                    continue
                name = os9_name(chunk[0:29])
                lsn = u24(chunk, 29)
                if name and name not in (".", ".."):
                    entries.append((name, lsn))
    for name, lsn in entries:
        if lsn == 0:
            continue
        try:
            catt, csize, csegs = img.fd(lsn)
        except ValueError:
            continue
        is_dir = bool(catt & 0x80)
        path = prefix + "/" + name
        rows.append(
            {
                "path": path,
                "fd_lsn": lsn,
                "attr_byte": catt,
                "attributes": attr_string(catt),
                "is_directory": int(is_dir),
                "size_bytes": csize,
                "data_segments": len(csegs),
            }
        )
        if is_dir:
            walk(img, lsn, path, rows, visited, depth + 1)


def inventory(path):
    data = open(path, "rb").read()
    img = Image(data)
    rows = []
    walk(img, img.dd_dir, "", rows, set())
    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "crc32": "%08x" % (zlib.crc32(data) & 0xFFFFFFFF),
        "image_bytes": len(data),
        "dd_tot": img.dd_tot,
        "dd_tks": img.dd_tks,
        "dd_map": img.dd_map,
        "dd_bit": img.dd_bit,
        "dd_dir": img.dd_dir,
        "dd_nam": img.dd_nam,
        "rows": rows,
    }


def main(argv):
    if len(argv) < 2:
        print("usage: independent_rbf.py IMAGE [IMAGE ...]", file=sys.stderr)
        return 2
    out = {}
    for p in argv[1:]:
        out[p] = inventory(p)
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
