# Archival Research 009 — targeted documentary research and evidence reconciliation

Date: 2026-12-15
Base: current main after PR #294 (`9cb2366`)
Branch: `freebuff/archival-research-009-documentary-campaign`

## Purpose

Campaign 009 converts the expanded documentary corpus into verified technical findings. It works the P0 backlog B01-B04, the higher-value P1 items, the dialog and event API, the 629 unselected candidates and the 94 newly empty pages. It does not run an emulator or a native application, so it does not compete with DIALOG-INPUT-001.

## Corpus

The campaign reuses the content-addressed store and the corrected document-mining tools. The 008 corpus of 60 documents is unchanged. Six new documents were selected from the unselected inventory:

| Document | Container | Pages | Why selected |
| --- | --- | --- | --- |
| `deskmate-reference-manual` | `dmref.zip` | 97 | older UI and format reference |
| `deskmate-users-reference` | `dmuser.zip` | 291 | user workflows and ecosystem detail |
| `deskmate-quick-reference-guide` | `dmquick.zip` | 28 | command and key reference |
| `deskmate-1k-introduction-tutorial` | `1kintro.zip` | 152 | tutorial workflows |
| `deskmate-driver-documentation` | `drivers.zip` | 1 | `RESOURCE.DOC` driver notes |
| `filer-conversion-repair-docs` | `f2d01.zip` | 2 | `FIL2DBF.TXT` and `DBREPAIR.TXT` |

The 009 manifest has **66 documents** and **6,712 pages**. The store has **6,557 pages with text** and **155 empty pages**. Content methods are 6,341 embedded text, 149 source text, 67 OCR and 155 empty. All 66 manifest entries pass `verify`; the evidence index passes `verify-index` with no problems.

The 629 unselected candidates break down as 448 `.zip`, 167 `.txt`, 7 `.exe`, 4 `.pdf`, 2 `.7z` and 1 `.xls`. The 35 exact-duplicate groups and 70 files were used to avoid redundant extraction. The next ranked candidates are the 3.69 bundle, `f2ddos.zip`, `deskhe.zip`, the video-driver documentation and the third-party manuals.

## Findings

Twelve new findings F61-F72 and eleven prior updates were published in `archival-findings-009.json`.

### F61 — PSSJ `.SND` is the existing later-linked profile

`DISKFMT.N` documents a 44-byte `hd_name`, `hd_format` 0x80, `hd_count`, `hd_inst`, `hd_compress`, `hd_compinfo`, `hd_rate`, `hd_rate_msw` and `hd_bias`, followed by `DISK_SOUND` descriptors and payloads. Both shipped `SOUND.H` files carry the same structures and `CTYPE_DESKMATE88`.

Two retained toolkit samples match the layout and parse as `sound-later-linked`: `SAMPLE.SND` (50,748 bytes, SHA-256 `c2562d46...c0963`) and `SAMPLE2.SND` (41,371 bytes, SHA-256 `02734add...aadf`). Both are uncompressed, 11,000 Hz, one descriptor, payload at 2048. The parser's later-profile name slice is ten bytes instead of 44; this is a parser defect, not a new format. The compressed encoding is not established because both samples are uncompressed.

### F62 — the PSSJ prototypes follow `SOUND.H` v3(39)

`snd_compress_part` takes five parameters, `snd_file_play` two and `snd_record` eight including `limit`. The `.N` manuals are stale: `COMPRESS.N` prints nine, `FILEPLAY.N` five with three reserved arguments, and `RECORD.N` seven without `limit`. The `LIBSRC` assembly and the compiled `LIBBIN` modules agree with the header counts. A seven-argument `snd_record` caller would shift threshold and silence length into `limit` and threshold.

### F63 — page setup is a 22-byte prefix

A Filer or database file begins with `03 46 49 4c` followed by the 18-byte `PGSETUP` at file offset 4. `SAVE_PAGE_SETUP` is function 26 and `GET_PAGE_SETUP` is 25. The save handler writes the signature and exactly 18 bytes from `handle_buf.buffer`. `PGMODE` and `PGOPT` are not written by this handler; `PGMODE` is a printer-runtime structure. The retained `qrecord-one.fil` has mode 0, margins `(5,40,45,40)`, `(5,80,45,40)`, `(5,70,66,60)` and flags `0,0,0,0,1`. No Database-app saved file was inspected, so applying the prefix to Database-app files is an inference.

### F64 — `.FFD` is not the Form Manager resource grammar

The Form Finisher `.FFD` format starts with ASCII page geometry to `0x3e`. From `0x3f` it holds fixed 62-byte field records with a big-endian field number, `0x54` at +3 and a 30-byte NUL-padded name at +12. The documented Form Manager resource uses a form header, tag list, element definitions and stroke list in a 32K by 32K space. No such header, tag list or stroke list is present in the retained `.FFD` files. This is a bounded negative for the four inspected fixtures.

### F65 — the third-party leads are page-confirmed except one clause

FilePro pages 201-202 confirm ASCII, dBase, Lotus Spreadsheet and DeskMate Filer import, and ASCII, dBase III/IV and Lotus 1-2-3 export. Form Finisher pages 68 and 77 confirm the 30-character field name, 255-field, 254-character width and 25-calculation limits. Music Studio 3 page 20 confirms `MSTUDIO.PDM`, `.CFG`, `.SND` and `.MSS`. QuickLink II page 16 confirms eight transfer protocols. The Music Studio MIDI and digitized-sound clause is not on page 20; pages 38, 88 and 89 are the next locators.

### F66 — the five-field cap and AX doubling are page-confirmed

Technical Reference PDF 168 (printed 6-4) lists `MSORT_FLDS 5` and `DB_UNIQ_NOT_SORT`, with a handwritten note on record and numeric limits. PDF 190 (printed 6-26) confirms the one-index, unique-first and rebuild rules. Development Guide PDF 282 (printed 2-83) prints the resource-binding code that doubles AX and near-calls `CS:[BX]`; the same page carries a handwritten note disputing `shl ax,1`. The Technical Reference PDF 282 is `guf_bind_init`, not the AX-doubling text. Handwritten notes are recorded as annotations, not publisher text.

### F67 — the R89 attribution is contradictory

The Development Guide attributes R89 to DeskMate 3.3 on page 10 and to 3.05 on page 50. Retained 03.03.01 media already contains `DMDB.R89`, `DMGUF.R89` and `DMCSR.R89`, so page 50 cannot be a first-introduction claim for the retained corpus. No preserved release notice dates the first R89 use. Archive member timestamps are metadata, not release proof. The exact introduction date remains open.

### F68 — `DESK.MAP` is the 03.03.01 build

The map entry `02E7:0010`, stack `04A3:0800` and `_DATA` end `0x3DFF` match the 03.03.01 executable. The symbol module offset is `(segment << 4) + offset`; the 03.03.01 file offset is `0x200` plus that offset; the 007 synthetic address is `0x10000` plus that offset. Key symbols map to retained bytes: `EXEC_LOADER` 0x1149, `RES_LOADRES` 0x26C3, `LOADRESOURCE` 0x272C, `FREERESOURCE` 0x2958, `RES_GETBIND` 0x2684 and `RES_STOREBIND` 0x2642. In 03.05, `LOADRESOURCE` has a 16-byte prefix at 0x2DCE inside the 007 loader window 0x2D65-0x2DF0. No constant rebase applies. Linked addresses are not guest addresses.

### F69 — `ptd_preload` no-driver path corroborated; `prt_get_printer` handler missing

The 3.03 SDK `ptd_preload` allocates an 18-byte `PRINTER_CFG`, calls `cfg_get_prt_data`, tests the first driver byte and returns -1 without calling `prt_open` when no driver is selected. Otherwise it calls `prt_open` and closes on failure. The same small-model sequence occurs in twelve retained 3.03/3.05 application modules. `prt_get_printer` is a thunk to CSR service 0x1105; the handler was not located, so the handwritten note to ignore `CSR_ERROR` remains unsupported.

### F70 — F53 is corrected

Technical Reference PDF 335 is printed page 11-4 and lists concrete types that match `DMGUF.H`: 1 personal text, 2 old worksheet, 3 Filer, 10 personal text ASCII, 11 mail, 12 music, 13 office text, 14 worksheet, 15 office text ASCII, 16 Draw, 17 Calendar, 18 Telecom, 19 Paint, 20 Draw88 and 50 vendor tag. The F53 generic ranges are not on the page or in the header and must not be used as a scan basis. The error list on the same page matches `DMGUF.H`. `DMGUF.R89` checks `DATAFILE.FileType` and sets `dmerrno` 103 on mismatch; `ADDRESS.PDM` handles 101 and 103.

### F71 — `db_location` and index semantics

`DMDB.H` lines 412-422 define `table_handle`, `num_query_lines`, `query_line_array`, `rec_num`, `prev_num`, `next_num` and `index_handle`. `GET_RECORD_LOCATION` fills permanent-order neighbours and ignores `index_handle`, with zero sentinels at the ends. `DEFINE_INDEX` supports one index per table, deletes the previous index, rebuilds by reading and sorting all records, and requires a unique column first or returns `DB_UNIQ_NOT_SORT`. `MSORT_FLDS 5` is the five-field cap. The `db_index.pSortOrder` comment says 0x0E, but `KS_TKN` and printed page 176 say 0x04; use 0x04.

### F72 — dialog and event input model

`dlg_run` returns the component header return code and places the action code in `DIALOG_BOX.return_value`. A focus change alone does not return. Tab order is `pCmps` and `focus_index` is zero-based. `CMP_GO` is Return or double-click; `CMP_SELECT_CHANGE` reports selection changes without an event. `EVENT` is `msg`, `param`, `x`, `y`; `event_read` removes, `event_scan` polls, `event_purge` stops hold and `event_write` gives priority. Mouse regions are relative to the base window and later regions win overlap; the mouse manager does not distinguish buttons. Printed 10-2 says six event types; `CSRBASE.H` defines eight. The full reference is `archival-dialog-event-api-009.md`.

## Contradictions and bounded negatives

- **F53 type ranges**: contradicted by the page image and `DMGUF.H`; corrected by F70.
- **R89 first use**: page 10 and page 50 conflict; no dated source. The exact date is open.
- **`CMP_NO_TAB`**: printed 8-1 says set, printed 8-6 says OR; header is 0x02. Provisional.
- **Event type count**: printed 10-2 says six, header has eight. Header is exact; count needs a native check.
- **`prt_get_printer` annotation**: unsupported until the CSR 0x1105 handler or a native test is found.
- **`db_index.pSortOrder` comment**: 0x0E is stale; use 0x04.
- **`.FFD`**: bounded negative for the Form Manager grammar in four fixtures.
- **`PGMODE`/`PGOPT`**: bounded negative for the file header; `PGMODE` is a printer-runtime structure.
- **Compressed PSSJ `.SND`**: not established; both retained samples are uncompressed.
- **Database-app page setup**: inferred from Filer files, not inspected.

## Empty pages

All 94 newly empty pages were rendered and inspected. Ninety-three are intentionally blank, blank verso, rule-only or scan background. `personal-deskmate-2-program-manual` page 35 has the word "Reference" as a section divider. No page needs OCR. They are not failed extraction.

## Deliverables

- `archival-research-009-corpus.json` — 66-document manifest, all verified.
- `archival-research-009-topics.json` — 60 topics.
- `archival-evidence-index-009.json` — locator-only index, verified.
- `archival-findings-009.json` — F61-F72 and eleven prior updates.
- `archival-runtime-services-crosswalk-009.json` — X30-X39.
- `archival-research-009-backlog.json` — B14-B22 and the closed 008 items.
- `archival-research-009-reconciliation.json` — inventory, corpus, verification and empty-page records.
- `archival-dialog-event-api-009.md` — actionable dialog and event reference.
- `tests/portable/test_archival_research_009.py` — consistency tests.
- Agent-usage receipts and validation results.

## Validation

The manifest `verify` returned 66 of 66 ok. The evidence index `verify-index` returned `{"verified": true, "problems": []}`. The new JSON files are checked for the forbidden keys `text`, `excerpt`, `snippet`, `match`, `content` and `ocr_text`. Focused tests, ruff and REUSE are run before the pull request.

## Limits

No emulator or native application was run. All static offsets are file offsets, not guest addresses. The campaign publishes locators, hashes, summaries and independent findings only; it does not publish document text, OCR, page images or commercial binaries. The two provisional dialog items and the Print Manager return path need DIALOG-INPUT-001 or a separately authorized native test.
