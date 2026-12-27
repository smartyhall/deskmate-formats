# Independent technical qualification — COCO-RECON-001 (FP-Q002 / COCO-QUAL-001-DEEPSEEK)

Independent technical qualification of campaign `COCO-RECON-001-FREEPI`
(Particle-1) on the DeskMate Formats repository. Prepared 2026-12-24 by the
qualification agent. Nothing in this report alters the producer's work.

## 1. Executive summary

The producer's central technical conclusions are supported by independent
evidence:

- The three distribution images are OS-9 RBF filesystems and their CRC-32
  values match the MAME `coco_flop.xml` entries (3/3); SHA-1 and SHA-256 were
  also independently computed.
- The committed inventory CSV reproduces exactly from a fresh run of the
  producer's own reader, and an independently written RBF parser agrees on
  every path, file-descriptor LSN, file size, segment count and directory
  flag (0 structural differences).
- The OS-9 RBF structural offsets the reader uses (file-descriptor size at
  offset 9, 48 segments at offset 16, LSN0 identification fields, 29+3
  directory entries, high-bit name termination) match ToolShed's
  `include/os9path.h` and `libmisc/libmisccococonv.c`.
- The fixed 14,224-byte `.PIC` observation and the `.FIL` marker/`0xFF`
  observation are real and independently confirmed (with nuance).
- The reader is genuinely read-only and terminates on cyclic directories.

Four defects were found, none of which invalidates a central conclusion:

1. **COCO-Q001-F001 (MEDIUM)** — the attribute-byte renderer uses a
   non-standard 6-character mapping (`dsewpr`) instead of ToolShed's 8-bit
   `dsewrewr`; it mislabels permissions and drops two bits. The
   `attributes` column of the committed CSV is therefore misleading.
2. **COCO-Q001-F003 (MEDIUM)** — malformed or truncated images raise an
   uncaught `ValueError` and print a traceback from the CLI.
3. **COCO-Q001-F004 (LOW)** — the disk-name field is truncated to 31 of its
   32 bytes.
4. **COCO-Q001-F005 (LOW)** — a directory entry pointing at LSN 0 is read as
   a file descriptor and produces a phantom entry.

Two informational corrections were also noted (`.PIC` count in the report;
`.FIL` marker range is broader than 0x81–0x83).

**Integration recommendation: ACCEPT WITH DOCUMENTED LIMITATIONS.** The
central findings are reproducible and correct; the listed defects should be
corrected or explicitly documented, and the per-file attribute strings should
not be relied on until fixed.

## 2. Qualification scope

In scope: correctness and robustness of `os9_rbf_inventory.py`; accuracy and
reproducibility of `distribution-media-inventory.csv`; checksum verification
against the MAME software list; preliminary `.FIL`/`.PIC` observations;
proposed experimental methodology; repository-validation and REUSE compliance.
Historical narrative and bibliographic accuracy were treated as secondary.

Not in scope: completing a `.FIL`/`.PIC` specification; live emulator runs;
hardware comparisons; modifying producer artifacts.

## 3. Producer commit and artifact inventory

| Item | Value |
| --- | --- |
| Repository | `https://github.com/smartyhall/deskmate-formats` |
| Baseline | `0696c6794705671f950849b2609be632b4271746` |
| Producer commit | `917ee46f5305084a6549318fb6d509b09db5c683` |
| Producer branch | `research/coco-recon-001-freepi` |
| Qualification branch | `research/coco-qual-001-deepseek` |

The producer commit adds exactly six files (3.2), all present and committed:

| File | SHA-256 |
| --- | --- |
| `report.md` | `f27cb42ab33e69afd7008aa11a0f55a9dc43aee0109d2be898e200be51feb4c6` |
| `os9_rbf_inventory.py` | `380d390f626257a53397da172197e7517ce93b8f032435182889d966f600cdce` |
| `distribution-media-inventory.csv` | `ccd15455cd2a0d45fc68b5bf3187da990451e5849616bcb60248c6e32370410f` |
| `report.md.license` | `d8e45c07c3b1c195b8a506cdc9c626154ad01e4a27e6f0abc136c7d0aa6d08da` |
| `os9_rbf_inventory.py.license` | `15d3b917bbbc2bb677d3ef3b9e374a1b4e0fbd8e26cc4b44793000cc5462dc20` |
| `distribution-media-inventory.csv.license` | `d8e45c07c3b1c195b8a506cdc9c626154ad01e4a27e6f0abc136c7d0aa6d08da` |

Each new file has a `.license` sidecar matching the repository convention
(`SPDX-FileCopyrightText`; `SPDX-License-Identifier: GPL-3.0-or-later OR
CC-BY-SA-4.0`). No binaries, disk images, ROMs or vendor media were committed.

## 4. Methodology

1. Verified repository identity, branch and producer commit; created the
   qualification branch from the producer commit without touching the producer
   branch.
2. Read producer artifacts in full and recorded their hashes.
3. Independently located the OS-9 RBF layout in ToolShed source
   (`include/os9path.h`, `libmisc/libmisccococonv.c`, `os9/os9dir.c`) and
   MAME's `coco_flop.xml`.
4. Re-acquired the public distribution and data-disk archives into temporary
   storage outside Git; computed CRC-32/SHA-1/SHA-256 and matched MAME.
5. Wrote an independent RBF parser (`independent_rbf.py`) and an original
   synthetic image builder (`synthetic_rbf.py`), then a test suite exercising
   the producer's reader on valid and malformed synthetic images
   (`test_os9_rbf_inventory.py`).
6. Extracted `.PIC` and `.FIL` files with the independent parser and recorded
   directly observed structure (`format_analysis.py`).
7. Ran applicable repository validation checks and recorded PASS/FAIL/
   BLOCKED/NOT RUN/NOT APPLICABLE.

## 5. Implementation audit (OS-9 RBF reader)

Authoritative reference: NitrOS-9 ToolShed `include/os9path.h` (consulted
2026-12-23). The relevant structures are:

```
fd_stats:  fd_att[0] fd_own[2] fd_dat[5] fd_lnk[8] fd_siz[9..12]
           fd_creat[13..15] fd_seg[48 × 5 bytes at 16..255]
lsn0_sect: dd_tot[0..2] dd_tks[3] dd_map[4..5] dd_bit[6..7]
           dd_dir[8..10] ... dd_nam[31..62]
os9_dir_entry: name[29] lsn[3]
```

The producer's reader uses exactly these offsets. Verified:

- **Disk identification sector** — `dd_tot`, `dd_tks`, `dd_map`, `dd_bit`,
  `dd_dir`, `dd_nam` offsets all correct. Minor: `dd_nam` read as
  `lsn0[0x1F:0x3E]` = 31 bytes instead of 32 (F004).
- **Logical sector / geometry** — 256-byte sectors fixed (correct for the
  acquired CoCo media; not general) (F002).
- **Multi-byte integers** — big-endian helpers correct.
- **Allocation maps** — not validated or used (documented as partial).
- **File descriptors** — size field and 48-segment list correct; stops at
  `seg_num == 0`.
- **Segment lists / fragmented files** — handled (verified: a two-segment
  file reports `data_segments=2`).
- **Directory entries** — 32-byte entry, 29-byte name + 3-byte LSN correct;
  entries with `chunk[0] == 0` skipped (matches OS-9 delete convention).
- **Name termination** — high-bit-of-last-character rule matches ToolShed's
  `OS9StringToCString`.
- **Attributes** — defect (F001): wrong bit-to-letter mapping.
- **File sizes** — read at offset 9..12, correct.
- **Root directory** — `dd_dir` used, correct.
- **Recursion** — `visited` set and `..`/`.` skip prevent infinite recursion;
  verified with a self-referential directory and a duplicate FD reference.
- **Truncated / invalid references** — inner out-of-range segment LSNs are
  caught; root-FD out-of-range is not (F003). Entry LSN 0 is not rejected
  (F005).
- **Unsupported variants** — the reader has no sector-size or container
  detection; only raw 256-byte-sector RBF images are supported.
- **Read-only** — opens the image with `"rb"`; never writes to the image.
  Verified.

**Variants actually supported:** raw, 256-byte-sector, OS-9 RBF images whose
root FD LSN is valid. **Not supported:** other sector sizes, non-raw
containers/wrappers (e.g. `.dsk` headers), OS-9/68K variants, and allocation
map validation. These are largely acknowledged in the module docstring.

## 6. Independent test results

`test_os9_rbf_inventory.py` (16 tests, Python `unittest`) — **12 passed, 4
failed**. Full output in `test_results.txt`.

Passing (spec-conforming): minimal valid filesystem; multiple files; nested
directories; `.`/`..` entries; cyclic and duplicate directory references;
fragmented file; empty file; filename decoding; out-of-range FD LSN skipped;
out-of-range segment LSN; truncated image inside `inventory()`.

Failing (defects): `test_attribute_byte_mapping`,
`test_cli_malformed_image_no_traceback`, `test_disk_name_32_chars`,
`test_lsn0_entry_not_treated_as_fd`.

Each test's expected behaviour was derived from the ToolShed layout and the
requirement that a read-only inventory tool not crash on malformed input, not
from the producer's implementation.

## 7. Media and checksum verification

Independently re-acquired from `colorcomputerarchive.com` (temporary storage
outside Git) and hashed. The three distribution images match the MAME
`hash/coco_flop.xml` entries exactly:

| Image | Size | CRC-32 | SHA-1 | SHA-256 |
| --- | --- | --- | --- | --- |
| `DESKMATE.DSK` (1985, 26-3259) | 161280 | `b467a8cb` | `38376b074a40158e606be7a0da7d2c2804dc0d58` | `a584f55a58f0e9e26dcc7927bb4deb2bdc77f04cb46151afdb3afe3febbf3b7d` |
| `DSKMATE1.DSK` (1987, disk 1, 26-3262) | 161280 | `c24535a7` | `c0a294af0bb594f3af52163b70aef5d313d0b0fb` | `ccb68d4166d58115d2034d600994534ec2b41fa036fb2f8f08d85372674031dd` |
| `DSKMATE2.DSK` (1987, disk 2, 26-3262) | 161280 | `0af29e0d` | `934d1d0a3664dbb21da3682a805a067ac07b1530` | `ba2a566e1f64300dd167f252fbe148aeff6c492342f742afab4adbec24d305bf` |

These values agree with the producer's reported CRC-32 and first-16 SHA-256.
The data disks (`DMDATA1..4`, `DM3DATA1..9`) were also hashed (see
`media_verification.json`).

Interpretation boundaries: a checksum match establishes that the acquired
bytes equal the image named in the MAME list. It does **not** by itself
establish historical authenticity or that the image is an unmodified original
distribution medium.

## 8. Inventory reconciliation

`inventory_compare.py`: a fresh run of the producer's reader on the three
acquired images matches the committed CSV exactly (79 rows).
`independent_rbf.py` agrees on all structural fields (paths, FD LSNs, sizes,
segment counts, directory flags) with **0 differences**. The only divergence
is the attribute string (F001). Inventory rows for the data disks were also
generated for the format analysis.

## 9. Preliminary file-format findings

**`.PIC` (independently extracted, 40 files, 27 unique).** Every `.PIC` is
exactly 14,224 bytes — the producer's fixed-size observation is confirmed on a
larger sample than reported. Pairwise long trailing sequences exist (e.g.
`DMDATA1/colors.PIC` and `DMDATA2/recogniz.PIC` share a 480-byte suffix; most
pairs share ≥64 bytes), but there is **no** common suffix across all unique
pictures. The producer's "~90 bytes" statement is consistent with subsets.
No internal layout (bit packing, palette, trailer semantics) was established;
the producer's cautious framing ("possible", "unresolved") is appropriate.

**`.FIL` (independently extracted — `Sample.FIL` 1985, `Sample.fil` 1987,
`CCclub.FIL`).** The marker scheme is real: high-bit-set field markers
(`0x81…`) and a `0xFF` record terminator, matching the producer's observation.
In addition, all three files begin with a 3-byte big-endian value and each
contains a 359-byte structured region starting at that offset (similar in
structure, not byte-identical); `CCclub.FIL` uses markers up to `0x8A`
(`0x80,0x81,0x82,0x83,0x84,0x85,0x86,0x88,0x8A`), so the producer's stated
range (0x81–0x83) is incomplete as a general rule (F007). The semantics of the
markers remain a hypothesis, not experimentally demonstrated.

**Other confirmed observations:** OS-9 module sync `0x87 0xCD` present on
22/14/10 files in the three distribution images; kernel strings `OS-9 LEVEL
ONE VR. 02.00.00` (1985) and `OS-9 LEVEL TWO VR. 02.00.00` (1987) located;
`CONFIG.RES`=279 and `CONFIG.DESK`=275 bytes and `OS9Boot`=13,835/22,076 bytes
match the CSV.

## 10. Experimental methodology review

The proposed environment (§9) and staged procedure (§10 of the producer
report) are sound in direction:

- Fixed, hashed inputs and read-only copies; explicit `-no-disk-write-back`;
  warm a checked-in/production environment with provenance.
- XRoar as the driven instrument (scripted input, traps, GDB, snapshots) and
  MAME as the reference catalogue are reasonable, documented choices.
- The Q0–Q8 progression (provenance → offline inventory → smoke test →
  differential saves → geometry → module headers → cross-lineage →
  automation) is cheap-first and falsifiable, and correctly notes that Q6
  (module headers) needs no emulator.
- The producer did not run an emulator and said so; the emulator comparison is
  documentary.

Gaps and dependencies: (a) the procedure depends on obtaining CoCo ROMs,
which must not be committed; (b) the repository's own audit tooling needs a
Python ≥3.12 interpreter this host lacks; (c) the procedure does not yet name
a precise, scripted bootstrap command (the launch shapes are explicitly
"untested placeholders"); (d) reproducibility of the `.PIC` trailing region
should compare multiple files, not one pair. None of these blocks the
qualification.

## 11. Repository validation results

| Operation | Result | Reason |
| --- | --- | --- |
| Repository/commit verification | PASS | origin and producer commit confirmed |
| `git diff --check` (baseline..producer) | PASS | no whitespace errors |
| `py_compile os9_rbf_inventory.py` | PASS | Python 3.9.6 |
| `tools/audit_repository.py` | BLOCKED | `PosixPath.is_junction` (Python 3.12 API); host is 3.9.6 |
| `reuse lint` | BLOCKED | `reuse` module not installed |
| repository `pytest` suite | NOT RUN | pytest not installed |
| emulator qualification | NOT RUN | no emulator/ROM available |
| media checksum verification | PASS | 3/3 MAME match |
| inventory reproduction | PASS | exact match (79 rows) |
| independent structural reconcile | PASS | 0 diffs |
| qualification tests | FAIL | 12/16 (4 defects) |

The Python/`reuse`/emulator limitations are environment/tooling failures, not
failures of the producer's material. Only `/usr/bin/python3` (3.9.6) is
available; no alternative interpreter was found and none was installed.

## 12. Findings register

Detailed machine-readable register: `findings.json`.

| ID | Severity | Title | Artifact |
| --- | --- | --- | --- |
| COCO-Q001-F001 | MEDIUM | Non-standard attribute-bit rendering | `os9_rbf_inventory.py`, CSV |
| COCO-Q001-F002 | LOW | Hardcoded 256-byte sector size | `os9_rbf_inventory.py` |
| COCO-Q001-F003 | MEDIUM | Uncontrolled exception on malformed image | `os9_rbf_inventory.py` |
| COCO-Q001-F004 | LOW | Disk-name field truncated to 31/32 bytes | `os9_rbf_inventory.py` |
| COCO-Q001-F005 | LOW | Directory entry LSN 0 read as FD | `os9_rbf_inventory.py` |
| COCO-Q001-F006 | INFORMATIONAL | `.PIC` sample count inaccurate | `report.md` |
| COCO-Q001-F007 | INFORMATIONAL | `.FIL` marker range broader than reported | `report.md` |
| COCO-Q001-F008 | INFORMATIONAL | `.PIC` fixed size and trailing suffix confirmed | `report.md` |

Counts: MEDIUM 2, LOW 3, INFORMATIONAL 3, HIGH 0, CRITICAL 0.

## 13. Confirmed positive results

- RBF layout and name-termination semantics match ToolShed source.
- Reader is read-only; cyclic/duplicate directory references terminate.
- Committed CSV reproduces exactly; independent parser agrees structurally.
- Distribution checksums match MAME (3/3) and were independently re-derived.
- `.PIC` fixed size confirmed across 40 files; `.FIL` markers/terminator
  confirmed; module sync, kernel strings and config sizes confirmed.
- Producer's reporting of its own tooling limitations (audit blocked on 3.9.6)
  is accurate.

## 14. Unresolved questions

- Exact `.PIC` internal layout and the role of the variable trailing region.
- Exact `.FIL` semantics of the marker bytes, the 3-byte header and the
  359-byte tail region.
- Identity/authenticity of the distribution media beyond checksum matching.
- Whether the two uninspected DeskMate 3 variants are revisions, repackagings
  or patched images.
- Attributes in the committed CSV are not directly usable until F001 is fixed.

## 15. Recommended remediation (for the producer)

1. Fix `attr_string` to the standard 8-bit `dsewrewr` mapping (F001) and
   regenerate the `attributes` column.
2. Catch `ValueError` in `main()`/`inventory()` and report malformed images
   cleanly (F003).
3. Reject FD LSN 0 and out-of-range FD LSNs (F005).
4. Correct the `dd_nam` slice to 32 bytes (F004).
5. Document the 256-byte-sector limitation explicitly (F002).
6. Correct the `.PIC` sample count and widen the `.FIL` marker range (F006,
   F007).

## 16. Integration recommendation

**ACCEPT WITH DOCUMENTED LIMITATIONS.**

The central research conclusions (OS-9 RBF media, MAME checksum identity,
reproducible inventory, fixed-size `.PIC`, `.FIL` marker scheme) are
independently confirmed. The defects found are localized correctness and
robustness issues (two MEDIUM, three LOW) that do not overturn those
conclusions but should be corrected before the utility is reused for further
media, and the CSV `attributes` column should not be relied on until F001 is
fixed.

## 17. Source inventory

- ToolShed `include/os9path.h`, `libmisc/libmisccococonv.c`, `os9/os9dir.c`,
  `libcoco/libcocoopen.c` — https://github.com/nitros9project/toolshed
- MAME `hash/coco_flop.xml` —
  https://raw.githubusercontent.com/mamedev/mame/master/hash/coco_flop.xml
- TRS-80 Color Computer Archive (temporary media) —
  https://colorcomputerarchive.com/repo/Disks/Applications/
- OS-9 RBF layout as documented in the ToolShed structures above.

Acquisition date: 2026-12-23 local (2026-12-24 UTC). Media, archives and
extracted vendor files stay outside Git.

## 18. Agent capabilities and limitations

Demonstrated: repository/branch verification; independent implementation of
an RBF reader and synthetic fixture builder; media re-acquisition and hashing;
checksum reconciliation; test authoring and execution; repository validation;
structured findings and REUSE-compliant artifacts.

Limitations: no emulator or ROMs (no live runs); Python 3.9.6 only (no
`audit_repository.py`/`reuse`/`pytest`); no alternative interpreter; media
re-acquisition relied on an external public archive; `.PIC`/`.FIL` semantics
were not experimentally established.
