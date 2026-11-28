# Application library 001 evidence

Sanitized receipts for campaign `application-library-001`. The campaign
installed and qualified historical DeskMate applications in disposable guest
machines; see the [application library overview](../../ecosystem/application-library.md)
for the narrative and the
[registry](../../ecosystem/application-library-registry.json) for the
machine-readable selection guide.

Nothing in this directory reproduces commercial software. The receipts record
archive and media hashes, machine configuration, observed installer behavior,
stopped-disk hashes, installed file counts, and smoke-test outcomes. Original
media, installed program trees, disk images, ROMs, and raw capture sequences
remain in private laboratory storage.

## Files

- [`qualification-receipts.json`](qualification-receipts.json) — one receipt per
  host environment or application attempt, with hashes, observations, and
  capture inventory counts.

## Method summary

- Every guest was created by cloning the sealed DOS baseline
  `rsx-dos5-pristine-20261104`; application machines clone the sealed DeskMate
  03.05.00 host `applib-001-host-desk305-20261128`.
- Emulator control used only 86Box's authenticated loopback automation socket;
  no host keyboard or mouse input was injected.
- One emulator ran at a time.
- Captures are numbered framebuffer PNGs with matching text dumps; only
  selected frames were reviewed for publication.
- Within one session the host elapsed time and emulated guest time are reported
  separately; no usage telemetry source was available for this campaign.

## Integration corrections (review round)

- Removed the absolute host-side storage path from the published host guide.
  Opaque baseline identifiers and hashes are the public locators.
- Corrected the Quicken package identity from Release 3 to Release 4 using the
  preserved `Q.PDM` members: Release 4's member is 304,192 bytes dated
  1989-10-19 and contains "Version 2.0  Release 4"; Release 3's is 304,096
  bytes dated 1989-04-11 and contains "Version 2.0  Release 3". The observed
  splash stop and the missing second disk are now recorded separately.
- Added the relationship between this campaign's nine-disk host installation
  and the Installation Atlas run (PR #225): identical working-media hashes,
  different stopped-disk hashes, and a recorded 140-plus-two versus 142 count
  difference.
- Withdrew the duplicated installer-banner capture and published a distinct
  installation-complete frame instead.
- Added public routes for the overview and five guides, and retargeted the
  captures to those pages.

## Browser qualification and follow-on evidence

- Reference browser qualification run `46128415163` (job `140928063630`,
  artifact `15256282901`) reported 18 findings and one inconclusive rendering
  across the overview route and the five application guides. Every finding was
  the same axe rule, `scrollable-region-focusable`, on the article's `<table>`
  and `<pre>` elements: the site layout makes both scroll containers, and
  neither could take keyboard focus. The inconclusive rendering was a Firefox
  desktop capture of the Express Publisher guide whose figure had not loaded.
- That scroll-container pattern is site-wide, not specific to these pages, and
  PR #225 replaces it with a `table-scroll` wrapper and a `pre` that carry
  `tabindex="0"` plus a visible focus outline. The change merged to `main` as
  `09f5319`, followed by pull request #226 as `44912f9`; this campaign merges
  `main` and carries no competing renderer implementation. With that merged
  renderer, the overview route and the five guides pass 24 of 24 renderings
  (chromium and webkit, desktop and mobile), with no axe violations, no
  horizontal overflow, and every figure reported loaded. Before the change the
  same routes reported only `scrollable-region-focusable`.
- Firefox still cannot run in this laboratory: Playwright's launch fails on the
  missing `msvcp140_1.dll`. The three-engine result therefore remains a hosted
  qualification at this combined revision, not a local claim. The Firefox
  desktop Express Publisher capture that produced the one inconclusive
  rendering is expected to load its figure through the eager marking below, but
  that is an expectation rather than a measurement.
- The four documentary captures are marked `eager` in
  `website/reference-images.json` so that a deferred load cannot leave a figure
  blank in a browser that starts lazy loading late, which is what the Firefox
  capture above showed.
- The Lotus reopen and the Express Publisher `.EPD` create-and-reopen reported
  by graphical input qualification 001 (pull request #229) are follow-on
  observations from a separate campaign. They are recorded as such on those
  pages and in the registry, and they do not change this campaign's states.
- That campaign's corrected evidence leaves the Express result a workflow
  completion only: the saved `SYNTH01.EPD` (3,265 bytes, SHA-256
  `9ddb9368364b8b283d080bd95f9a0bac8c30fb3146a7ed9ab6335c5b5471bec0`) stores the
  text `SYNTHETIC POINTNTHETIC PAGE` at offset 3028, a duplicated fragment where
  two typed lines overlapped at the frame origin. Its Lotus worksheet identity
  (`SYNTH001.WK1`, 1,443 bytes, SHA-256 `d05f8e10…`) does match the sealed
  specimen this campaign preserved. Only identities, hashes and the stored
  string are published; the documents and images stay private.

## Publication status

- Published: authored documentation, registry, receipts, the media builder
  helper and its test, and a small set of documentary screenshots listed in
  `website/reference-images.json`.
- Private: original ZIP/7z archives, rebuilt media images, transient and sealed
  disk images, installed trees, synthetic native documents, raw capture
  sequences, transcripts, driver scripts, and the baseline manifests.
