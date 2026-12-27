# Document-analysis capabilities encountered

Campaign `FP-Q005`, 2026-12-25. This records what could be done on the host
**without installing software**, as required by the assignment. The concurrent
FP-Q006 campaign owns host development tooling; this note does not change the
host.

## Available and used

| Capability | Method | Result |
| --- | --- | --- |
| PDF text extraction | macOS JavaScript for Automation (JXA) with PDFKit (`tools/pdfinfo.js` in the private workspace) | 215-page DeskMate 3 manual produced ~231 KB of page text; confirmed 193-page 1985 manual and 2-page quick reference have no usable text layer |
| PDF page rendering | JXA PDFKit thumbnail render to PNG (`tools/pdfrender.js`) | Rendered targeted 1985 manual pages (contents, introduction, boot chapter) for direct visual reading |
| Stdlib PDF stream probe | Python standard library (`zlib`, `re`) extractor | Independently confirmed presence/absence of text streams without third-party packages |
| Visual inspection of scans | Native image inspection of rendered PNG pages | Read 1985 manual requirements and boot sequence; closed a producer `[I]` item |
| Text search of periodical OCR | `grep`/bounded `sed` on downloaded *Rainbow* OCR text | Verified quotations, prices, dates and feature statements |
| XML catalogue parsing | `grep`/bounded reads of MAME `coco_flop.xml` | Confirmed serials, years, compatibility and CRC-32 values |
| OS-9 RBF media inventory | Producer's stdlib Python script run against re-acquired public disk images | Inventory CSV reproduced identically; CRCs matched MAME |
| File extraction from RBF | Small stdlib Python using the producer's descriptor parsing in the private workspace | Verified `.PIC` sizes and `.FIL` marker bytes |
| CSV/JSON authoring and validation | Standard tools | Deliverables written and parsed |

## Not available or not used (no installation performed)

- No OCR engine (e.g. Tesseract) was installed. Image-only manuals were read by
  rendering specific pages and inspecting them, which is sufficient for
  targeted checks but not full transcription.
- No `reuse` CLI, no Ruff, no package manager, and no Python 3.12+ tooling
  needed by `tools/audit_repository.py`. Repository checks were limited to
  manual sidecar review and `git diff --check`.
- No emulator (MAME/XRoar/VCC), no ROMs, no live native experiment. Emulator
  statements in the producer report remain documentary.
- No archive manager beyond `unzip`; the two public `.zip` archives were
  extracted with the system `unzip`.

## Limits observed

- The stdlib PDF extractor reads literal text strings only; it is adequate for
  prose presence and quoting but not for layout-accurate extraction.
- PDFKit text extraction on OCR'd scans is noisy (for example `05-9` for
  `OS-9`); load-bearing quotes were checked against surrounding coherent text.
- The 1985 manual is a 193-page image-only scan; only the pages needed for
  qualification were rendered and read.
- Raw sources, page renders and re-acquired disk images are kept in the private
  campaign workspace outside Git, per the assignment.

## Suggestion for FP-Q006

A maintained host toolchain (Python 3.12+, an OCR engine, `reuse`, and an
offline RBF tool such as ToolShed) would remove the manual workarounds above.
It is not a prerequisite for the documentary findings in this qualification.
