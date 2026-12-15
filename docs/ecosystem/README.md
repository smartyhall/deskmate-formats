# DeskMate ecosystem catalog and recovery roadmap

This is the secondary research track authorized by the operator on
2026-11-19. The long-term objective is recovery and interoperability for
files actually left on a DeskMate system, not only those created by the
bundled applications. The core formats and current Draw/font research
remain the immediate priorities.

[Machine-readable catalog](catalog.json) records 60 products and toolkits.
The [TVDog reference library](tvdog-reference.md) links recovered media and
documents to exact source identities, a release coverage matrix and
research leads. A catalog listing, a downloadable archive, an acquired
disk, a verified installation and a decoded native format are distinct
facts.

The [TVDog descriptive index review](tvdog-directory-index-review.md) maps
archive filenames to 18 newly cataloged products and utilities and updates
the media evidence for five existing companions. The
[acquisition gaps](acquisition-gaps.md) distinguish verified private
packages, preserved candidates, external sources, and historically
documented titles still missing verified media.

The [DeskMate installation index](deskmate-installations.md) compares
preserved system distributions by version. The [illustrated 3.05 guide](deskmate-installation-305.md)
documents the clean installation on the RSX laboratory profile. The
[Automatic House and X10 CP290 research lead](../research/deskmate-automatic-house-x10.md)
preserves the contemporary controller/software evidence and an explicit
future native-serial experiment without claiming compatibility in advance.

The recovered 1988 Express Order Software Buyer's Guide identifies eleven
additional products. The catalog records the interface as advertised where
the guide displays the DeskMate logo, with exact runtime and native file
support still open. The accompanying purchase evidence links named products
to exact guide pages. [Period purchase evidence](demonstrator-purchase-facts.md)

## Scope and evidence

Separate dedicated DeskMate applications, applications with a bundled
DeskMate runtime, Tandy/partner companion modules, freeware/shareware,
development utilities, services, and ordinary DOS programs launched from
the desktop. Do not infer that a product uses DeskMate merely because it
was advertised by Radio Shack or supports Tandy hardware. Identify
platform and DeskMate generation; maintain other TRS-80 and Windows
products as separate branches. Preserve exact edition suffixes, publisher,
release dates, international variants, Radio Shack catalog numbers and
source citations. Record missing information as null. Do not collapse
different releases with incompatible formats.

For every product, progress independently through:
1. Historical identification and source verification (prefer box/manual,
   catalog, contemporary review or actual program).
2. Private media acquisition and hash inventory, including original
   disk labels, image format, lineage, acquisition source and rights.
3. Disposable installation and repeatable launch, with runtime and
   resource dependency inventory, platform/profile, install choices
   and observed collisions.
4. Native file inventory: extension, magic/structure, role (document,
   settings, resource, cache, executable), native writer and shared API.
5. Controlled original examples: empty/minimal, feature variants, edits,
   save/reopen, exact provenance, malformed probes where useful.
6. Independent identification, extraction, rendering and, when qualified,
   writing; document coverage and limitations.
7. Recovery integration and cross-application tests.

A release should eventually have a stable catalog identity plus its
own versioned record for media hashes, program/module fingerprints,
file signatures, sample provenance, supported versions, native workflow,
portable tests and preservation output. When extensions collide (e.g.
DOC or FNT), identify by structural evidence instead of extension alone.
Use unknown/ambiguous classifications rather than forcing a parser.
Never mutate a recovered original. Preserve opaque files and manifest
their status in the recovery workbench even before decoding is possible.

## Initial sources and priorities

The 1990 and 1992 Radio Shack catalogs (printed pp. 180 and 188/190)
and contemporary November 1989 review supply initial product evidence.
The 1993 catalog provides later continuity and machine context.
Catalog PDF text was accessible but page-image requests failed; confirm
original scans and exact editions during the expanded inventory.
Archive indexes are acquisition leads, not proof of intact disks.

Express Publisher, First Publisher, Q&A Write, HomeWord II, Lotus
Spreadsheet, filePro, and two Quicken 2.0 builds already have verified
private media. The next identification priorities are the preserved Home
Organizer disk sets, Business Graphs, and the Q&A Write demo. Quicken 2.1
has an external source lead. For additional titles, use Kenneth Udut's
recovered DM_PROGS.TXT list, Tandy's DESKMOR.TXT developer announcement,
and other period catalogs. [Prioritized acquisition gaps](acquisition-gaps.md)
Search beyond Radio Shack: original publishers, trade publications,
shareware archives, user groups and preservation collections. Track
negative findings and missing media, without inventing download links
or discarding leads.

The [acquisition handoff](acquisitions.md) records acquired archives
and prioritized leads. The [TVDog archive mirror protocol](archive-mirror.md)
sets out the operator-approved complete private mirror and derived public
reference index. See the [demonstrator plan](demonstrator.md)
for the companion living-system project.

### Express Publisher 1.00 native interface

Express Publisher is one of the separately acquired and investigated
third-party DeskMate applications. These native frames show the program's
page-editing workspace and Save As dialog using synthetic demonstration
content. They document the observed interface, not independent confirmation
of every save/reopen behavior or underlying file-format capability.

### Application library environments

The [application library](application-library.md) records a separate
installation campaign that built reusable private guest environments for
larger DeskMate applications. Its
[machine-readable registry](application-library-registry.json) lists the
qualified environments, and each application has its own guide:
[DeskMate 3.05 host](application-library-desk305-host.md),
[HomeWord II 1.20](application-library-homeword-ii.md),
[Lotus Spreadsheet 1.0](application-library-lotus-spreadsheet.md),
[Express Publisher 1.00](application-library-express-publisher.md), and the
[blocked Quicken 2.0 attempt](application-library-quicken-2.md). The second
campaign added [Q&A Write 1.00](application-library-qawrite.md),
[MemoryMate 1.0](application-library-memorymate.md),
[Form Finisher 1.01](application-library-form-finisher.md), and
[Print Magic 1.1](application-library-print-magic.md). The third campaign
added [Solitaire and Poker](application-library-solitaire-poker.md),
[Music Studio 3](application-library-music-studio-3.md),
[Instant Pages 1.0](application-library-instant-pages.md),
[Backup Pro 1.0](application-library-backup-pro.md), and
[Alge-Blaster Plus 1.3](application-library-alge-blaster-plus.md), and
revisited Print Magic with a working editor session.

Reviewed third-party Faxback reproductions are staged separately from the
project-licensed documentation. [Faxback 5390](https://deskmate.retroconnect.org/historical-documents/faxback-5390/)
documents the FaxMate workflow from DeskMate, catalog 250-3063, including the
required IBM Graphics printer selection. Historical document pages state their
own rights and text-quality status. The
[historical documentation catalog 001 report](../research/historical-documentation-catalog-001.md)
records the corpus reconciliation, OCR qualification and publication limits. The
[002 report](../research/historical-documentation-catalog-002.md) records the
continued OCR backlog pass, difficult-page triage, the deferred catalog,
newsletter and CompuServe collections, and the
[research lead index](../research/documentation-research-leads.json) over the
whole Faxback catalog.

The [deferred collection
inventory](../research/deferred-collections-inventory.json) records exact file
identity for the Radio Shack and Tandy catalogs, the merchandising and user
group newsletters, and the CompuServe captures. It is an inventory, not a
publication: none of that material is reproduced by this project.

Each guide carries a reviewed documentary capture where one is available;
the captures show the environments running with fictional data. They document
the observed interface and are not a redistribution of the applications.

## Publication

The project publishes independently authored specifications, tools,
derived facts, source links and eligible synthetic native documents
under existing licensing and repository audit rules. Commercial
executables, original disks, proprietary resources, user records,
passwords, licenses/serials and unapproved screenshots remain private.
Do not create a publicly distributed preinstalled commercial software
image. Publish only independently authored reconstruction recipes,
configuration, provenance, eligible synthetic documents and test
results. An operator's possession of an archive is not proof of
redistribution rights. Preserve original notices and rights information.
