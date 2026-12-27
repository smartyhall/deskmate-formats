#!/usr/bin/env python3
"""Independently verify checksums of acquired CoCo DeskMate media.

Qualification artifact.  Reads a media directory (outside Git), computes
CRC-32, SHA-1 and SHA-256 for every .DSK file, and can compare the three
distribution images against the MAME coco_flop.xml hashes.

Usage:
    python3 media_verify.py MEDIA_ROOT [--mame coco_flop.xml] [--json out.json]
"""

import argparse
import hashlib
import json
import os
import sys
import zlib

# Published values from mamedev/mame hash/coco_flop.xml (consulted 2026-12-23).
MAME_EXPECTED = {
    "DESKMATE.DSK": {
        "size": 161280,
        "crc": "b467a8cb",
        "sha1": "38376b074a40158e606be7a0da7d2c2804dc0d58",
    },
    "DSKMATE1.DSK": {
        "size": 161280,
        "crc": "c24535a7",
        "sha1": "c0a294af0bb594f3af52163b70aef5d313d0b0fb",
    },
    "DSKMATE2.DSK": {
        "size": 161280,
        "crc": "0af29e0d",
        "sha1": "934d1d0a3664dbb21da3682a805a067ac07b1530",
    },
}


def checksums(path):
    data = open(path, "rb").read()
    return {
        "size": len(data),
        "crc32": "%08x" % (zlib.crc32(data) & 0xFFFFFFFF),
        "sha1": hashlib.sha1(data).hexdigest(),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("media_root")
    ap.add_argument("--json")
    args = ap.parse_args()

    result = {"files": {}, "mame_match": {}}
    for root, _, files in os.walk(args.media_root):
        for name in sorted(files):
            if name.lower().endswith(".dsk"):
                path = os.path.join(root, name)
                result["files"][name] = checksums(path)

    for name, exp in MAME_EXPECTED.items():
        got = result["files"].get(name)
        if got is None:
            result["mame_match"][name] = "NOT PRESENT"
        else:
            ok = (
                got["size"] == exp["size"]
                and got["crc32"] == exp["crc"]
                and got["sha1"] == exp["sha1"]
            )
            result["mame_match"][name] = "MATCH" if ok else "MISMATCH"

    text = json.dumps(result, indent=2, sort_keys=True)
    if args.json:
        open(args.json, "w").write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
