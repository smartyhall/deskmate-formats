# DeskMate format inventory

## Desktop and launcher

DeskMate integrates a desktop for launching applications, navigating files,
and organizing quick-load entries. The following native framebuffer captures
illustrate the desktop and the commands available from its Desktop menu;
they document one DeskMate 3.05 installation, not every product version.

## Common controls and alerts

The environment uses modal alerts, focus outlines, keyboard shortcuts and
context-sensitive Help across applications. The examples below show a missing
file alert and Text's built-in Help interface; they are documentary snapshots,
not a claim that every dialog behaves identically.

## Application and format coverage

The [Tandy Appendix A format crosswalk](reference/tandy-format-crosswalk.md) contains manufacturer-documented common headers and application-specific technical references for Address Book, Calendar, Draw, Filer, Text and Worksheet. These are **documentation-derived leads**, not new native-verified capabilities; the inventory table below continues to distinguish research already integrated into the repository from open PR work.

| Application/family | Evidence status | Implemented capabilities |
|---|---|---|
| Calendar 3.05 PERSONAL.CLN | E00–E19, Phase III-A and SDK-derived ordinary time/date profile | Measured read/index/append, bounded additional-page reading, 29-event/14-day offline sample. An opt-in eight-page builder exists but is tool-generated with native acceptance pending; there is no native-accepted general multipage writer. |
| Address Book 3.05 PERSONAL.ADR | [Phase I](research/addressbook-phase1.md) and [Phase II](research/addressbook-phase2.md) native field differentials; [codec report](research/addressbook-codec.md) | Ten-page reader and one-contact writer (four exact native whole-file SHA matches); an exact-source second-contact append reproduces one native pair. General multicontact insertion, arbitrary collation and deletion remain unsupported. |
| Filer 3.05 | [Native records](research/filer-native-20261117.md), [controlled forms](research/graphics-native-20261117.md) and [lifecycle and allocator](research/filer-lifecycle-20261129.md) | Bounded schema, index and DATA inspection. Decodes card and report GRAPHICS chunks. Positional record identifiers, write-at-close lifecycle and page allocation measured natively; an opt-in record appender reproduces five native files byte-for-byte, including four nonempty-table appends that native Filer re-saved unchanged. Eleven native CARMAINT specimens, including the frozen sort and 175-record states, are published for independent reproduction. The four append sessions lacked the mandatory mouse-readiness preflight (disclosed in the report); requalification is currently blocked. |
| Print Companion (RSX OEM 03.04.04) | [Native five-part survey](research/print-companion-20261123.md) | Greeting Cards, Personal Letters, Notices, Name Tags, and Graphics Manager. Observed CRD, PER, NOT, NTG, and FIG files. Verified IBM Graphic and HP LaserJet printer streams. |
| Corkboard | [Native writes on the RSX, SL/2, and generic 3.05](research/deskmate-corkboard-20261123.md#corkboard-storage); [header, capacity and cross-edition campaigns](research/corkboard-interoperability-002-20261128.md) | Reader and construction API for the ASCII-and-CR `DMCORKBD` buffer, including residual bytes after Clear. Tool-built notes opened, edited and saved in two original editions; not yet a Workbench profile. |
| Information Center 3.61, Financial Notebook, and Collections | [RSX Home Organizer records and storage comparisons](research/deskmate-corkboard-20261123.md#shared-database-framing); [shared container qualification](research/home-organizer-container-20261129.md) | Shared page, schema, row, and index inspection across 19 Home Organizer databases and seven programs. Typed field semantics for the three measured applications: message date and time, loan amounts in cents, collection category, label and card rows. Record IDs are two-byte and exceed 255; the next-ID token is `max(ID)+1`. The Information Center database has a separate directory profile. No writer. |
| Text 3.05 | [Native text corpus](research/text-native-20261117.md) and [clipboard-pasted pictures](research/graphics-native-20261117.md) | Plain and default-header formatted text extraction. Bounded picture envelope inspection preserves binary payloads. |
| Worksheet 3.05 installation | [Native WKS controls and all five categories](research/worksheet-native-20261117.md); [encoding and writer](research/worksheet-encoding-writer-20261129.md) | Bounded read-only TOPLIST, cell, string-pool and cached-value inspection; an opt-in writer for empty sheets, single-line labels and plain numbers whose output native Worksheet re-saved byte-identically. Formulas, inputs, text blocks, number formats, column widths and any 16-bit overflow are refused; numeric extremes and non-ASCII labels are extrapolated rather than measured. Not a Workbench profile, and not a dense-grid writer. |
| Draw 3.05 installation | [Native FIG files and comparative controls](research/graphics-native-20261117.md); [Draw campaign](research/draw-campaign-20261119.md) | Bounded `14 FIG` reader and SVG geometry preview for supported primitives, plus a conservative FIG writer whose authored geometry native Draw opened, moved, saved and reopened. Unmeasured objects are omitted rather than rewritten. |
| Sound, RSX OEM 3.04 module | [Native synthetic tone and historical SND profiles](research/sound-native-20261118.md) | Original table and later linked readers, bounded music and speech decompression, one WAV per sample. |
| Music, RSX OEM 3.04 module | [Native SNG score controls](research/music-native-20261118.md) | Three voice streams and conductor, ordered event JSON and MIDI for supported linear scores. |
| Supporting DeskMate database structures | DMDB components, common DBCOLS/index framing and code-backed service thunks studied | Bounded read-only [shared parser](../src/deskmate_formats/database.py); no universal allocator or runtime loader binding proved |

The [format research readiness report](research/format-readiness/README.md) and its
[authoritative machine-readable matrix](research/format-readiness-matrix.json) record
which families can support deeper investigation now, which need narrowly scoped
enabling work, and which remain deferred. That planning source is not a support claim.

The [DeskMate Preservation Workbench](preservation-workbench.md) uses these
readers to produce verifiable bundles and modern previews. Practical exports
include Worksheet and Filer CSV, Text and Draw SVG, Calendar iCalendar,
Address Book vCard, Sound WAV and MIDI for the measured Music subset. The
compatibility profile for each source governs inspection and conversion.

Names are scope categories, not claims about extensions or encodings. File signatures,
application versions and each application's storage model need independent evidence.
Related `.FIL` metadata, records and index structures have been observed in
Calendar, Address Book and Filer samples, but their complete storage semantics
and allocation policies are not interchangeable by assumption. See the
[dated project status](../PROJECT_STATUS.md).

## Historical documentation

Reviewed Tandy Faxback reproductions staged in this draft support several of
the application and
hardware observations above. [Faxback 4347](https://deskmate.retroconnect.org/historical-documents/faxback-4347/)
records the DMP-240 color printer driver for DeskMate 3 or later, including the
`DMPDE.RES` installation procedure; [Faxback 10469](https://deskmate.retroconnect.org/historical-documents/faxback-10469/)
is a scanned parts view of the same printer, printed catalog 260-2839 (recorded
as 26-2839 in the archive title index).
[Faxback 1209](https://deskmate.retroconnect.org/historical-documents/faxback-1209/)
and [Faxback 1229](https://deskmate.retroconnect.org/historical-documents/faxback-1229/)
record the DeskMate Sound instrument workflow for the Tandy 1000 TL and TL/2,
respectively. These are third-party historical documents, not project-licensed
technical references.

The [historical documentation catalog 002
report](research/historical-documentation-catalog-002.md) extends the private
catalog's OCR coverage and publishes an evidence-linked
[research lead index](research/documentation-research-leads.json) over all 8,252
Faxback documents. The index records locators and evidence class only, so an
unreviewed recognition result is never presented as a technical fact.

## Corkboard and Home Organizer

[Illustrated Note Pad → Corkboard → Information Center comparison](history/note-pad-corkboard.md) · [Maintained format reference](reference/deskmate-corkboard-format.md).

The RSX Desktop lists Corkboard in its F10 Accessories menu. Its
`DMCORKBD` file also backs Information Center's yellow notepad.
Information Center's message records are stored in `INFOCNTR.DB`.
Home Organizer's Financial Notebook tracks stocks, loans, and
investments in `NOTEBOOK.DB`. Collections creates a separate `.COL`
database for each collection. [Native workflows and byte comparisons](research/deskmate-corkboard-20261123.md)
