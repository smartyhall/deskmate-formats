# Business Graphs 1.04

Business Graphs is a DeskMate Companion charting application. Campaign `application-library-004` qualified a manual copy after the vendor installer stalled, decompressed its payloads with the supplied `UNCMP.EXE`, and captured the demonstration, data-entry grid, and bundled sample graph.

## Identity

| Item | Value |
| --- | --- |
| Product | Business Graphs, DeskMate Companion |
| Publisher | Star Software Systems, Inc. (installer copyright 1989; Microsoft runtime copyright 1990) |
| Observed release | 1.04 (7/24/1990), from `INSTALL.DAT` |
| Category | Graphics and charting |
| Catalog number | 25-1363 |
| Private archives | `DeskMate-Business-Graphs/graphs.zip` (267,825 bytes, SHA-256 `9e80e9d7f2d0f3b8e846825c3d7bab21533b85e8be26abc051128669a909785c`), `grafnote.zip` (252,445 bytes, SHA-256 `9bfcdb3a2f2ba29d761cefb3e0d1862f282ff15177db8c3011c751b52fece192`, notes not redistributed) |
| Working media | `businessgraphs-disk1.img` (16 members, SHA-256 `758b47b04add21670149932427e80f479341cd7c033cefa66d05125e7b42dd26`), rebuilt 720 KiB FAT12 image |
| Architecture | Compressed `.SML` distribution with a Star vendor installer (`INSTALL.PDM`) and supplied `UNCMP.EXE` decompressor |
| Runtime | DeskMate 03.05.00 host; DOS 5.00; VGA; mouse |
| Destination | `C:\BGRAPH` |
| Launcher | `DESK GRAPH.PDM` from `C:\BGRAPH` |
| Baseline | `applib-004-bgraphs2-20261217` (private, candidate) |
| Stopped disk SHA-256 | `2deaf7cf47b02051d7c2307da54efd66b0669d134414a95fa91416d89e00ccc7` |
| Qualification | Manual copy with guest decompression, native launch and partial functional testing |

## Installation

The verified archive is a flat file set with compressed `.SML` members. After rebuilding the flat set as a 720 KiB FAT12 image, the campaign booted the clone, set the synthetic date to November 14, 1992, loaded `MOUSE` and `MDIAG`, created `C:\BGRAPH`, and copied the floppy contents there.

The vendor route was also tried. `DESK A:\INSTALL.PDM` opened the Star installer and accepted a destination path, then stalled at `Copying File: Graph.pdm`; Enter, Escape, and Space did not advance it after a long wait. That trial clone was retired.

The qualified installation therefore copied the whole floppy to `C:\BGRAPH`, then ran the bundled `UNCMP.EXE` in the guest. The resulting directory held 26 files and 599,911 bytes, including the decompressed `GRAPH.PDM` (155,280 bytes), `DEMOTITL.BIN` (4,324), `GRFDEMO1.GRF` through `GRFDEMO4.GRF`, `GRAPH.HLP` (82,944), and `DMPDE.RES` (27,120). The original `.SML` files and `UNCMP.EXE` remained alongside them.

## Native session

Starting `DESK GRAPH.PDM` from `C:\BGRAPH` opened a 640 × 480 window titled `Graph - (Untitled)`. The menu bar carries File (`F2`), Edit (`F3`), Options (`F4`), and Window (`F5`).

The demonstration cycled several illustrative chart types in the banner area, including bar, line, and pie shapes. Opening the data editor showed a five-series, twelve-row grid with colored legend swatches, `1st Page`, `2nd Page`, `3rd Page`, OK, and CANCEL controls. Synthetic values including 12, 80, 55, 40, and 90 were typed into the grid and legend fields. Opening the bundled `GRFDEMO1.GRF` displayed its bar chart. Nothing was saved or reopened.

## Working screens

The figures show the built-in demonstration, the new-graph data grid, and the bundled `GRFDEMO1.GRF` sample chart. The chart file belongs to the distribution; the grid contains synthetic entry values.

## Limitations

- The vendor installer stalled at its first copy step; the qualified state is a manual copy plus guest decompression, not a vendor-installer qualification.
- No graph was saved, printed, or reopened cold.
- `.GRF`, `.BIN`, and `.SML` formats were not analysed.
- The demonstration and `GRFDEMO1.GRF` are vendor-supplied samples.

## Research opportunities

- Examine the `.GRF` chart file format and `DEMOTITL.BIN` title or demo resource.
- Compare `UNCMP.EXE` and `.SML` compression with the Outliner and Personal Financial Assistant packages.
- Test saving a synthetic graph, reopening it cold on the host Desktop, and exporting or printing it.

## Sources

- Private TVDog mirror, `DeskMate-Business-Graphs/graphs.zip` and `grafnote.zip`.
- Native Business Graphs demonstration, data grid, and bundled sample chart, observed in the campaign session recorded in [application library 004 evidence](../evidence/application-library-004/README.md) and the [registry](application-library-registry.json).
- [Ecosystem catalog](README.md) and [catalog entry](catalog.json) for Business Graphs.
