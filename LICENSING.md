# Licensing policy

Approved 2026-10-31. Default independently authored project attribution:
**Copyright (c) 2026 Michael A. Hall**, confirmed by the project owner.
Retain accurate notices for other contributors. This policy assigns no copyright
to OpenAI, Codex or any other party.

## Per-file categories

| Category | SPDX expression | Files |
|---|---|---|
| Software and executable/build tooling | `GPL-3.0-or-later` | All Python libraries, CLIs, tests, synthetic generators and tools; pyproject.toml, MANIFEST.in, CI workflow, .gitignore and .gitattributes |
| Formal technical specifications | `GPL-3.0-or-later OR CC-BY-4.0` | docs/formats/calendar/CALENDAR_FORMAT.md, docs/containers/README.md, docs/compatibility.md |
| General documentation and explanatory metadata | `GPL-3.0-or-later OR CC-BY-SA-4.0` | Other authored Markdown, evidence/provenance JSON and GitHub issue templates/configuration |
| Application-generated synthetic-data fixtures | `GPL-3.0-or-later OR CC-BY-4.0`, to the extent rights exist in contributed test content | tests/fixtures/application-generated/; no ownership claim over native structural facts |
| Example-document research specimens | `LicenseRef-Third-Party-Tandy-Example-Document`; no project license in the retained document, layout, artwork or records | tests/fixtures/example-derived/ under the 2026-11-29 publication authorization |
| Manifest-verified musical comparisons | `GPL-3.0-or-later OR CC-BY-4.0` for the project's original composition and performance contributions | examples/music-listening/v1/ WAVs; underlying Tandy instrument material retains its separate rights |
| Manifest-verified Draw comparisons | `GPL-3.0-or-later OR CC-BY-4.0` for the original synthetic drawings and derived comparisons | Manifest-listed drawing-area PNGs and independent SVGs in examples/draw-comparison/v1/ |
| Curated reference-site illustrations | Project-authored image/caption/edit contributions are licensed as indicated by each REUSE sidecar; no grant of rights in underlying vendor UI or third-party art | Manifest-listed PNGs in website/src/assets/reference/ |
| Standard license texts | Original notices/permissions, unmodified | LICENSE and LICENSES/*.txt |

Each independently authored file has an adjacent REUSE-compatible `.license`
sidecar with its copyright and exact SPDX expression. It applies to that file
alone, not dependencies or private evidence. Retain the sidecar when redistributing
the source. No project copyright notice is applied to standard license texts.

Classification follows primary purpose. The Calendar reference is a formal
specification despite historical experiment narratives: it primarily describes
binary structures/encodings. The container reference and compatibility requirements
are formal references too. Phase III-A's report, usage guides, inventory,
architecture, methodology and verification records are general documentation even
where they contain technical tables. No experiment or result was changed to force
these classifications. See [licensing review](docs/licensing-review.md).

## OR means a choice

For a dual-licensed file, each recipient may choose **either** offered license;
they need not comply with both simultaneously. Software has only the GPL offer.
Contributors to a dual-licensed destination must authorize offering **both
alternatives**, preserving the recipient's choice. A GPL-only or CC-only grant
does not automatically authorize that dual offer.

`GPL-3.0-or-later` means GNU GPL version 3 or, at the recipient's option, a later
version published by the Free Software Foundation. LICENSE and its LICENSES copy
contain the complete unmodified standard GPLv3 text. Project declarations and
sidecars supply the **or later** designation.

Under the CC-BY-4.0 option, licensed specification expression may be quoted,
reproduced, translated, incorporated or adapted in academic, archival, commercial
and independent implementation works, subject to that license's conditions. This
option imposes no ShareAlike requirement. The CC-BY-SA-4.0 option for general
documentation has its own ShareAlike conditions for adaptations. Choosing the GPL
alternative means following its applicable conditions. No extra restriction is
added by this explanation.

## Attribution, changes and factual discoveries

Preserve supplied author/copyright, license and applicable disclaimer notices.
When sharing under a CC option, identify the author and supplied source information
where reasonably practicable, identify the chosen license with its text/link, and
indicate changes while retaining prior modification notices, as required by that
license. A citation can identify Michael A. Hall, document title, repository
revision/file, chosen license and modifications. No particular citation format or
endorsement is imposed. Under the GPL option, follow the GPL's notice/source/other
requirements rather than adding CC conditions.

These grants cover copyrightable explanatory expression and rights the licensor
can grant. They do not claim ownership of facts, file layouts, encodings,
mathematical relationships, discoveries or independently developed implementations
as such. Copyrightability and exceptions depend on applicable law. Where legal
permission is unnecessary, this policy creates no new permission or attribution
requirement; scholarly citation remains good practice, not ownership of facts.

## Third-party material and dependencies

### Historical excerpts, fair use, and rights-holder contact

**Third-party content notice.** This is an independent historical preservation,
research, and educational reference. Selected archival material—such as
period advertisements, catalog excerpts, packaging, disk-label photographs,
manual illustrations, software-interface screenshots, and brief quotations—may
appear to identify, document, compare, or comment on historical products.
These materials remain the property of their respective rights holders; their
appearance here does not imply affiliation, endorsement, sponsorship, or
transfer of copyright or trademark rights.

We aim to use such material with appropriate attribution, source links, and
context, relying on permission, applicable licenses, public-domain status,
or, **where warranted for a particular use**, fair use under
[17 U.S.C. § 107](https://www.copyright.gov/fair-use/). Fair use is
fact-specific; the educational or noncommercial character of this project
does **not** automatically establish that every reproduction qualifies.
Where practicable, prefer limited, relevant excerpts and links to original
sources over unnecessary full-document reproductions, especially for
independently photographed artifacts or complete commercial publications.
Our GPL and Creative Commons licenses cover only original project
contributions and rights we can grant. They do **not** relicense
third-party source material or grant downstream reuse rights in it.

**Rights holders and attribution corrections are welcome.** If you own or
represent rights in a work reproduced here and believe we have made a
mistake, would like a credit or link corrected, or would prefer that your
material be removed, please [open a repository issue](https://github.com/smartyhall/deskmate-formats/issues/new)
so we can review it. Identify the relevant page or file, the material
in question, and the requested correction, replacement, or removal.
Please do not post private contact information or sensitive documents in
a public issue. We will consider requests in good faith and, where
appropriate, correct the attribution, replace the reproduction with a
source link, or remove the material. This informal review path is not a
precondition for exercising legal rights; formal copyright claims may
also be submitted through [GitHub's copyright contact process](https://github.com/contact/dmca).

This notice explains the project's editorial practice; it is **not** a
blanket assertion of fair use for everything in the archive, a copyright
license from the original owners, or a substitute for case-specific review.


### Original musical performances using supplied Tandy instruments

Operator decision, 2026-11-18: the fixed listening suite may include WAV
recordings of newly authored musical passages performed in DeskMate and
by the independent renderer using the original Tandy-supplied musical
instruments. The documented rationale is the intended use of the supplied
instruments in users' own compositions. This is not a grant of rights in
the instrument recordings themselves, nor a representation that an
express historical output license has been located. Record provenance and
available terms; refer concrete contrary terms to operator review. Label
the project license as applying solely to the original contributions and
rights actually held, and retain applicable third-party notices. Do not
publish the original SND bank, extracted PCM, isolated sample dumps, OEM
demo compositions, or unrelated historical music pursuant to this
decision. See [the listening suite](examples/music-listening/README.md)
for the narrow manifest and publication controls.

The Draw comparison library contains original synthetic drawings and
drawing-only crops from the native application. Original labels rendered by
the installed Cobb resource are part of the synthetic documents. The project
license covers the original drawings and derived comparison contributions.
It conveys no rights to the font resource, application, or UI. The original
font files and full captures remain private. See the
[Draw comparison library](examples/draw-comparison/README.md).

### Documentary DeskMate screenshots and reference illustrations

Operator decision, 2026-11-21: representative captures of DeskMate and
associated applications running with synthetic/public sample data are authorized
for the reference site's illustrative, historical and technical commentary.
The same applies to independently authored synthetic art and suitable small
figures originally prepared for public distribution. Ordinary UI screenshots
do not require a new per-file operator permission; they do require inspection,
provenance, factual caption/alt text, appropriate publisher attribution and a
reviewable PR.

An image's original authored portions and editorial processing may be offered
under the license stated in its REUSE sidecar, **only to the extent of rights the
project actually owns**. Displaying Tandy or another publisher's software
interface does not make its underlying copyrighted expression, branding,
commercial assets or screenshots automatically GPL/CC-licensed. Clearly mark
third-party origin and do not use the screenshot exception to distribute
software packages, extracted assets, complete manuals, bulk scan libraries,
private records, credentials or unrelated third-party art.

The published collection is explicitly enumerated in
[`website/reference-images.json`](website/reference-images.json).
Only eligible PNGs under `website/src/assets/reference/` with the matching
manifest, exact hashes, limited dimensions, clear source identity, rights note
and accurate REUSE sidecar are accepted by the publication audit. Raw capture
archives remain private. Where an image is substantially a third-party work
rather than a small documentary UI excerpt, review its permission or other
rights basis separately before posting.

### Native saves of bundled example documents

Operator decision, 2026-11-29: research specimens derived from example
documents distributed with DeskMate and related applications, including
CARMAINT, may be published. The presence of original embedded artwork, form
layouts, graphical resources or example content does not by itself disqualify a
derived specimen. This covers native saves and modified versions of bundled
example documents; record insertion, editing, deletion, sorting, allocation and
compaction states; specimens that retain their original GRAPHICS and LAYOUTS
sections; documentary screenshots of those documents; and the before-and-after
pairs needed to reproduce a structural finding.

This is a project publication authorization, not a declaration that the
original materials are in the public domain and not an express license from a
rightsholder. Retained third-party artwork, layouts and example records remain
their owners' property, are not project-authored and are not relicensed. Each
published specimen carries its source, native edits, application version,
research purpose and digest in
`tests/fixtures/example-derived/manifest.json`, with the classification
`LicenseRef-Third-Party-Tandy-Example-Document` defined in
`LICENSES/LicenseRef-Third-Party-Tandy-Example-Document.txt`.

Do not strip embedded artwork to make a specimen eligible: doing so destroys
the section-preservation evidence. The standing prohibition on publishing
commercial executables, ROMs, complete original distribution media, installed
proprietary software trees and guest disk images is unchanged.

### Historical advertising and sales material

Operator decision, 2026-11-27: publicly available period advertising and sales
material may be reproduced for the project's historical, technical, educational
and documentary commentary without a separate operator approval for each
ordinary illustration. Eligible material covers advertisements, product catalogs
and sales brochures, promotional flyers and product announcements, dealer sales
sheets, commercial product listings and comparable promotional material.

This is an editorial publication authorization, not a license from the original
rights holders, not a public-domain determination and not an unconditional
fair-use ruling. Apply the case-specific historical-excerpt assessment: prefer
reproductions proportionate to their documentary purpose; a complete individual
advertisement or sales illustration may be appropriate when its composition or
complete content is historically relevant; do not publish complete magazines,
catalogs, commercial scan collections or archival libraries. Each reproduction
needs publisher attribution, publication title and date, page reference, source
link, verified provenance and a notice that the third-party material remains its
rights holders' property and is not offered under this project's licenses.
Honor documented correction or removal requests.

Manifest-listed historical excerpts use origin
`historical-advertising-excerpt` and the REUSE classification
`LicenseRef-Third-Party-Historical-Advertising`, defined in
`LICENSES/LicenseRef-Third-Party-Historical-Advertising.txt`. That
classification covers the reproduced historical material only. The project's
crop selection, captions, alternative text, provenance metadata and preparation
tooling remain under their stated GPL/CC licenses. This decision does not cover
modern third-party photography, commercial software distributions, extracted
proprietary assets, complete manuals or unrelated copyrighted works.

The [typography comparison](examples/typography-comparison/v1/README.md)
covers independently authored specimens rendered with project and
separately licensed outlines. The project licenses its own specimens and
comparison assets. TeX Gyre Bonum and Liberation Mono retain their own
notices and license terms. Source and converted modern font binaries are
private. The manifest permits the independently drawn Labgrid FF1 and
the specified typography comparison crops. Distribution packages exclude
the research fonts, figures and images.

No project license grants rights to Tandy DeskMate executables, installation
media, original user databases, manuals, assets, trademarks, external images or
other third-party works. Application-generated synthetic test documents can be
preserved with their native structure; this does not claim copyright in format
facts. Require a documented rights basis for actual third-party content. Preserve their original
notices/terms rather than substituting the project attribution. Flag uncertainty
for human review before incorporation or redistribution.

### Bundled example-derived research specimens

The operator's 2026-11-29 editorial authorization permits selected native
example-derived research documents (including CARMAINT) to be considered for
publication in independently reviewed PRs. Intact embedded sample artwork,
form layouts, and original example content may be necessary to demonstrate
byte preservation, record lifecycle, format structure, or interoperability.
Their presence alone is not a reason to discard a specimen or strip evidence.
Choose only the relevant before/after files and documentary captures; record
originating product and edition, lineage, exact hashes, modifications, research
purpose, attribution, and a case-specific rights basis. Preserve existing
notices and distinguish third-party rights from project-created test data;
project licenses cover only rights the project can grant. This authorization
is not a copyright license, blanket fair-use determination, or permission to
redistribute extracted proprietary artwork separately, software, ROMs, media,
installed trees, private data, or guest images. Escalate contrary terms and
uncertain rights before publication. Use truthful mixed-rights REUSE metadata
and a narrowly reviewed fixture classification where necessary; do not apply
the synthetic-only grant to original vendor content. Research fixtures remain
excluded from software packages. Existing rights-holder correction/removal
procedures apply.

Standard license texts retain their Free Software Foundation / Creative Commons
notices. Exact sources and hashes are in docs/evidence/license-texts.json. DOSLAB
is external, unchanged and not relicensed. Independently assembled synthetic fixture-generator code is software.
Application-generated synthetic databases may be committed as research fixtures
with provenance and accurate REUSE sidecars. Originals and private records are
not bundled.

The base installation uses Python's standard library. The optional `mcp`
extra installs the MCP SDK and AnyIO; the optional `observer` extra installs
Pillow for approved image conversion. These dependencies retain their own
license terms and notices; their source is not bundled in project distributions.
Development, build and check tools and referenced GitHub Actions also retain
their own terms. The licensing review and observer guide record these distinctions.

The optional `supervisor` extra installs the jsonschema validator. The packaged
Codex app-server schema profile is derived from OpenAI's generated protocol
schemas under Apache-2.0, with upstream attribution and NOTICE retained.
See [S0 protocol provenance](docs/research/codex-supervisor-s0.md).

## Contributions and checks

See CONTRIBUTING.md. Authors retain copyright and attribution; there is no CLA or
copyright assignment. Add accurate notices for contributions without removing
existing contributor notices. New files need a reviewed category and sidecar:
there is no blanket rule assigning future or third-party material to the default holder.

Run `python -m reuse lint` and the checks in the licensing review. Package metadata
identifies its software as GPL-3.0-or-later; documentation's per-file alternatives
remain intact. Earlier pending-license records are historical repository-preparation
evidence, superseded by this approved policy.
