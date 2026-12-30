# Example-derived Filer specimens

CARMAINT is the Automotive Maintenance and Repair Records example database
shipped with DeskMate. These twelve specimens are native saves of that
document, published so the 2026-11-29 Filer lifecycle findings and the
2026-12-17 FR-01F comparison findings can be checked independently rather
than taken on the report's word.

- **Source.** `DESKMATE\CARMAINT.FIL` from the DeskMate 3.05 Tandy 1000 RSX
  installation, as copied on the disposable campaign clones.
- **Version.** DeskMate 3.05.00 Filer.
- **Method.** Each trial cloned a stopped guest, applied one edit through
  the native form or dialogs, closed cleanly, stopped the guest and
  extracted the file with 7-Zip. No byte was edited outside the
  application.
- **Purpose.** Show that unrelated sections survive a native edit byte for
  byte, and record the measured lifecycle: edit is delete-and-append,
  identifiers are positional, delete compacts, new rows never reuse freed
  space, DATA pages fill before the chain grows, and the index expands by
  key-routed groups.
- **Rights.** The example document, its form layout, its GRAPHICS card
  artwork and its records remain Tandy Corporation material. The operator's
  standing example-derived research-specimen permission of 2026-11-29
  (`AGENTS.md`; policy in `LICENSING.md`, *Bundled example-derived research
  specimens*) permits publication of these derived specimens; it does not
  relicense the originals. The narrow classification is
  `LicenseRef-Third-Party-Tandy-Example-Document`, and the publication audit
  enforces it per file rather than granting a blanket exception.
- **No stripping.** GRAPHICS and LAYOUTS are retained intact. Removing them
  would destroy the preservation evidence these files exist to carry.

`manifest.json` records each specimen's digest, size, trial, edits and
expected structure. `filer/` holds the files and their REUSE sidecars.

| Specimen | Trial | Native edit | Structural result |
| --- | --- | --- | --- |
| `carmaint-two-row-f04-20261129.fil` | G10 | none; read-only reopen | Two rows, count 2, Car-order index (17, 16); whole disk byte-identical |
| `carmaint-three-row-20261129.fil` | G15/G16 baseline | third record added | Three rows, IDs 16-18, count 3, index (17, 18, 16) |
| `carmaint-three-row-car-sorted-20261129.fil` | sort-base | third record added, sorted on Car | Sort on Car is a no-op: index and descriptor unchanged |
| `carmaint-sort-empty-key-20261129.fil` | G12 | sort with an empty key list | Index becomes physical order; descriptor shortened with a non-zero tail |
| `carmaint-sort-serviced-key-20261129.fil` | G12 | sort on Serviced by | Index reversed to (18, 17, 16); rows untouched; descriptor shortened |
| `carmaint-grow-middle-physical-20261129.fil` | G15B | middle physical row grows | Edit removes and appends the row; MIKE and ALFA swap IDs |
| `carmaint-delete-last-index-20261129.fil` | G16 | last physical record deleted | Two rows, count 2, next-ID 18; bytes compact |
| `carmaint-delete-middle-physical-20261129.fil` | G16B | middle physical record deleted | MIKE compacts from 0x202B to 0x2018 and is renumbered 18 to 17 |
| `carmaint-insert-equal-after-delete-20261129.fil` | G18B | delete, then equal-length insert | New row at 0x2037; freed span not reused |
| `carmaint-insert-longer-after-delete-20261129.fil` | G19B | delete, then 56-byte insert | New row at 0x2037; freed span still not reused |
| `carmaint-growth-175-records-20261129.fil` | G17/G20 | 172 records added | 175 rows over DATA pages 8, 14, 16, 17 and index pages 9 and 15 |
| `carmaint-fr01f-comparison-13-20261217.fil` | FR-01F build | ten synthetic comparison rows added (`R01`-`R10`) | 13 rows, IDs 16-28, Car-order index, DATA sort ordinals [3, 1]; stored values exercise text, numeric-looking K columns, kind N and Date comparisons |
| `carmaint-fr01g-dups-16-20261227.fil` | FR-01G build | three synthetic rows added with duplicate Car R01 and Dates 01032026/01042026 (`DUPONE`, `DUPTWO`, `DUPTHREE`) | 16 rows, new IDs 29-31; DATA sort ordinals [3, 1] unchanged; index groups duplicate complete keys with higher ID 31 before 29; one group of 16 with sentinel routes; next-ID 32 |

The shared Filer profile accepts every specimen, including the two G12
files with their bounded native stale directory tail and the 175-record
multi-page save; the default shared profile remains strict and refuses the
three shorter or wider shapes. Tests that need descriptor tokens or index
entries without the shared profile use a small tolerant helper for those
cases.
