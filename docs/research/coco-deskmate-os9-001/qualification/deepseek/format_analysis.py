#!/usr/bin/env python3
"""Preliminary independent analysis of CoCo DeskMate .PIC and .FIL files.

Qualification artifact.  Extracts candidate files from the synthetic/public
data disks using the independent RBF reader and records directly observed
structure (sizes, common suffix, marker-byte positions).  It does NOT claim
a file-format specification.

Usage:
    python3 format_analysis.py MEDIA_ROOT [--json out.json]
"""

import argparse
import glob
import json
import os
import sys
import itertools

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import independent_rbf as R  # noqa: E402


def extract(img, lsn):
    att, size, segs = img.fd(lsn)
    out = bytearray()
    for seg_lsn, num in segs:
        for off in range(num):
            out += img.sector(seg_lsn + off)
    return bytes(out[:size])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("media_root")
    ap.add_argument("--json")
    args = ap.parse_args()

    disks = sorted(glob.glob(os.path.join(args.media_root, "**", "*.DSK"),
                             recursive=True))
    pics = []
    fils = []
    for p in disks:
        data = open(p, "rb").read()
        img = R.Image(data)
        inv = R.inventory(p)
        for r in inv["rows"]:
            low = r["path"].lower()
            if low.endswith(".pic"):
                pics.append((os.path.basename(p), r["path"], extract(img, r["fd_lsn"])))
            elif low.endswith(".fil"):
                fils.append((os.path.basename(p), r["path"], extract(img, r["fd_lsn"])))

    sizes = sorted(set(len(b) for _, _, b in pics))
    # unique picture contents
    seen = {}
    uniq = []
    for name, path, b in pics:
        if b not in seen:
            seen[b] = (name, path)
            uniq.append((name, path, b))

    L = sizes[0] if sizes else 0
    common_all = 0
    if L:
        while common_all < L and all(
            u[2][L - 1 - common_all] == uniq[0][2][L - 1 - common_all]
            for u in uniq[1:]
        ):
            common_all += 1

    pairs = []
    for a, b in itertools.combinations(range(len(uniq)), 2):
        k = 0
        while k < L and uniq[a][2][L - 1 - k] == uniq[b][2][L - 1 - k]:
            k += 1
        if k >= 64:
            pairs.append((k, uniq[a][0] + ":" + uniq[a][1],
                          uniq[b][0] + ":" + uniq[b][1]))
    pairs.sort(reverse=True)

    fil_summary = []
    for name, path, b in fils:
        hdr = int.from_bytes(b[:3], "big")
        marks = {}
        for i, c in enumerate(b):
            if c == 0xFF or 0x80 <= c <= 0x8F:
                marks.setdefault("%02x" % c, 0)
                marks["%02x" % c] += 1
        fil_summary.append(
            {
                "disk": name,
                "path": path,
                "size": len(b),
                "header3_be": hdr,
                "size_minus_header": len(b) - hdr,
                "marker_counts": marks,
            }
        )

    result = {
        "pic_count": len(pics),
        "pic_unique_contents": len(uniq),
        "pic_sizes": sizes,
        "pic_common_suffix_across_all_unique": common_all,
        "pic_pairs_common_suffix_ge_64": pairs[:20],
        "fil_files": fil_summary,
    }
    text = json.dumps(result, indent=2, sort_keys=True)
    if args.json:
        open(args.json, "w").write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
