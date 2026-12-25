#!/usr/bin/env python3
"""Supporting tool (FP-Q008): reproduce the 79-vs-80 inventory question.

Compares the original producer CSV (commit 917ee46) with the remediated CSV by
stable record identity (image, path), and independently checks the attribute
column against the standard OS-9 FAP bit mapping.

Usage (from repository root):
  python docs/research/coco-deskmate-os9-001/qualification/requalification/supporting-tools/verify_inventory_identity.py
"""

import csv
import pathlib
import subprocess

FAP = ((0x80, "d"), (0x40, "s"), (0x20, "e"), (0x10, "w"),
       (0x08, "r"), (0x04, "e"), (0x02, "w"), (0x01, "r"))
ORIG = "917ee46f5305084a6549318fb6d509b09db5c683"
CSV = "docs/research/coco-deskmate-os9-001/distribution-media-inventory.csv"


def attr_of(byte):
    return "".join(ch if byte & bit else "-" for bit, ch in FAP)


def main():
    repo = pathlib.Path(__file__).resolve().parents[6]
    orig_text = subprocess.check_output(
        ["git", "-C", str(repo), "show", f"{ORIG}:{CSV}"], text=True)
    rem_text = (repo / CSV).read_text()

    orig = {(r["image"], r["path"]): r for r in csv.DictReader(orig_text.splitlines())}
    rem = {(r["image"], r["path"]): r for r in csv.DictReader(rem_text.splitlines())}
    phys = len(rem_text.splitlines())
    print("original data records:", len(orig))
    print("remediated data records:", len(rem))
    print("remediated physical lines (incl. header):", phys)
    print("identity sets identical:", set(orig) == set(rem))
    non_attr = sum(
        1 for k in orig for c in orig[k]
        if c != "attributes" and orig[k][c] != rem[k][c]
    )
    print("non-attribute cell differences:", non_attr)
    changed = sum(1 for k in rem if orig[k]["attributes"] != rem[k]["attributes"])
    print("rows whose attributes changed:", changed)

    # Independent attribute re-derivation for the CMDS directory value.
    cmds = next(r for r in rem.values() if r["path"] == "/CMDS")
    print("/CMDS attributes:", cmds["attributes"], "(standard 0xBF:", attr_of(0xBF) + ")")


if __name__ == "__main__":
    main()
