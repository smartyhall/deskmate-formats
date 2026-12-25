#!/usr/bin/env python3
"""Compare the producer's committed inventory with independent readings.

Qualification artifact.  Re-runs the producer's reader on the three
distribution images, diffs the result against the committed CSV, and
compares structural fields against independent_rbf.py.

Usage:
    python3 inventory_compare.py PRODUCER_PY COMMITTED_CSV IMG [IMG ...]
"""

import csv
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import independent_rbf as R  # noqa: E402


def load_producer(path):
    spec = importlib.util.spec_from_file_location("os9_rbf_inventory", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    prod_py, csv_path = sys.argv[1], sys.argv[2]
    images = sys.argv[3:]
    prod = load_producer(prod_py)

    committed = list(csv.DictReader(open(csv_path)))

    # 1. producer reader vs committed CSV
    fresh = []
    for img_path in images:
        _, rows = prod.inventory(img_path)
        for row in rows:
            entry = dict(row)
            entry["image"] = os.path.basename(img_path)
            fresh.append(entry)
    fields = ["image", "path", "fd_lsn", "attributes", "is_directory",
              "size_bytes", "data_segments"]
    def norm(rows):
        out = []
        for r in rows:
            out.append({k: str(r[k]) for k in fields})
        return out
    csv_match = norm(committed) == norm(fresh)

    # 2. structural comparison producer vs independent
    struct_diffs = []
    indep = {}
    for img_path in images:
        inv = R.inventory(img_path)
        indep[os.path.basename(img_path)] = inv["rows"]
    # index committed rows (drop identification sector)
    for img_path in images:
        base = os.path.basename(img_path)
        prow = [r for r in committed
                if os.path.basename(r["image"]) == base
                and r["path"] != "(identification sector)"]
        irow = indep[base]
        pmap = {(r["path"], int(r["fd_lsn"])): r for r in prow}
        imap = {(r["path"], r["fd_lsn"]): r for r in irow}
        for key in sorted(set(pmap) & set(imap)):
            pr, ir = pmap[key], imap[key]
            for pf, ifld in (("size_bytes", "size_bytes"),
                             ("data_segments", "data_segments"),
                             ("is_directory", "is_directory")):
                if int(pr[pf]) != ir[ifld]:
                    struct_diffs.append(
                        {"image": base, "path": key[0], "field": pf,
                         "producer": pr[pf], "independent": ir[ifld]})
        for key in sorted(set(pmap) - set(imap)):
            struct_diffs.append({"image": base, "path": key[0],
                                 "field": "missing_in_independent"})
        for key in sorted(set(imap) - set(pmap)):
            struct_diffs.append({"image": base, "path": key[0],
                                 "field": "missing_in_producer"})

    result = {
        "csv_rerun_exact_match": csv_match,
        "committed_rows": len(committed),
        "rerun_rows": len(fresh),
        "structural_diffs": struct_diffs,
        "note": "Attributes differ by design (producer uses non-standard "
                "6-char mapping); structural fields are compared here.",
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
