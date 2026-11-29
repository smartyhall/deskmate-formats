# Native installer and graphical navigation 002 — evidence index

This directory indexes the evidence behind the [campaign
report](../../research/native-installer-navigation-002.md). It publishes
measurements, identities and hashes only. Complete framebuffer captures, guest
disk images, extracted vendor binaries and session drivers stay in the private
laboratory evidence directory.

## Published receipts

| File | Contents |
| --- | --- |
| `receipts.json` | Machine identities and parent hashes, media identity, the registration diff at byte level, identity-verification results, per-gesture receipt summaries, retained/missing receipts, published figures, capture counts, and the blocker list |

## What the receipts show

- **Registration is not installation.** `Desktop → Install` wrote the floppy's
  `Q&A WRITE` / `QWD.PDM` fields into an existing empty menu slot of
  `C:\DESKMATE\DESKTOP.CFG` and appended one 55-byte record (1,070 → 1,125
  bytes); it copied no program files. The floppy's `DESKTOPD.CFG` is the input,
  not a copied file: only its first 23 bytes reappear verbatim, and the +55
  growth is the appended type-`FE` record. The resulting menu appeared in
  `Display Menu` with an empty panel.
- **The registration outcome is not a qualified procedure.** It reproduced on
  two clones (both configurations are `92bf662e…`), but the gesture receipt
  that recorded a highlight check (`session-b.json`) is absent, the surviving
  check samples one margin pixel and cannot identify a row, and the retained
  sequence selected `Install` and then activated `Display Menu` from the same
  coordinates.
- **The vendor installer did not run.** Q&A Write's `A:\INSTALL.PDM` stopped
  at `Cannot find the installation disk in drive A:` in two separate sessions,
  with the member set intact and two different volume labels.
- **Wrong-row activation is geometry, not transport.** A point that
  highlighted `Install` in the `F7` panel later activated `Display Menu`.
  Receipts record the delivered presses and releases and the highlight colour
  before activation; they do not establish which row the activating press
  addressed, and the retained frames do not show whether the panel moved.
- **Per-title activation differs.** Form Finisher selects on one click and
  activates on a double-click (1/1 and 2/2 events, `Open File` dialog opened);
  Express Publisher's menu opens on a title double-click and its highlight is
  press-driven; Print Magic's `F2` menu opens by keyboard, while pointer
  selection and page typing produced no visible response (whether the events
  reached the application was not established).

## Private evidence

Root: the campaign's private evidence directory outside Git.

- `sessions/{install,qawrite,qwapp,ffapp,exapp,pmapp,reg}/captures/` — 184 PNG
  frames with paired text dumps.
- `sessions/*/*.json` — session receipts, including the pointer receipts quoted
  in the report.
- `outputs/` — extracted `DESKTOP.PDM`, `DOS-INSTALL.PDM`, Q&A Write
  `INSTALL.PDM`, `DESKTOPD.CFG`, `DESKTOP-host.CFG`,
  `DESKTOP-after-install.CFG`, and `state-hashes.json`.
- Guest machines `nin002-*`: seven clones, one launch receipt each. Parents and
  final hashes are in `receipts.json`; the sealed parents are unchanged.

## Identity of the preserved registration state

`nin002-install.img`, SHA-256
`123ccff3bb0648c8baba5e16c73ba42e623847fabd0787a5c5d4f0f226404230`, and
`nin002-reg.img`, SHA-256
`dd47702fcb4f286b00b253c2561b87f12fc026bc7ab57e2267e03d8791a75d31`, are host
clones whose `C:\DESKMATE\DESKTOP.CFG` is the after-file `92bf662e…`
(1,125 bytes). They are **not** vendor installations and must not be described
as one; neither contains `QWD.PDM` or `C:\QWD`. No clean post-installation
state exists for this campaign.

## Published figures

Eight unmodified framebuffer captures are published under
`website/src/assets/reference/native-installer-002/`, declared in
[`website/reference-images.json`](../../../website/reference-images.json) with
digests, captions, alternative text and REUSE sidecars, and linked from the
[campaign report](../../research/native-installer-navigation-002.md):

| Figure | Shows |
| --- | --- |
| `ui.native-installer-002.desktop-menu-install-highlighted` | The `F7` Desktop menu with `Install` highlighted |
| `ui.native-installer-002.display-menu-empty-panel` | `Display Menu` listing `Q&A WRITE` with an empty panel |
| `ui.native-installer-002.display-menu-from-same-point` | The dialog a double-click at the same coordinates opened |
| `ui.native-installer-002.formfinisher-open-highlighted` | Form Finisher `Open...` highlighted after one click |
| `ui.native-installer-002.formfinisher-open-dialog` | The `Open File` dialog the double-click opened |
| `ui.native-installer-002.qawrite-installer-cancelled` | The vendor installer's disk-check abort |
| `ui.native-installer-002.qawrite-stray-glyph` | The stray mark before `BETA` |
| `ui.native-installer-002.express-highlight-off-row` | `Save` highlighted while the pointer is on `Save As...` |

The other 176 frames remain private; the publication selection is not a
capture inventory.

## Limits

- One DeskMate 3.05 build on a Tandy 1000 RSX at 640×480.
- The registration gesture was not recorded end to end: `session-b.json`,
  `session-d.json`, `registration.json` and `registration2.json` were not
  retained, so the receipt that verified the highlight before the activating
  release is unavailable and the procedure is recorded as incomplete.
- The vendor installer's disk-identity check was not traced; no conclusion is
  drawn about whether the rebuilt media are otherwise faithful.
- Express Publisher's `Save As` dialog and Print Magic's editor were not
  reached; their earlier findings stand untested here.
