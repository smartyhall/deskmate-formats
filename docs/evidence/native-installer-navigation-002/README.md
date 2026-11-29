# Native installer and graphical navigation 002 — evidence index

This directory indexes the evidence behind the [campaign
report](../../research/native-installer-navigation-002.md). It publishes
measurements, identities and hashes only. Complete framebuffer captures, guest
disk images, extracted vendor binaries and session drivers stay in the private
laboratory evidence directory.

## Published receipts

| File | Contents |
| --- | --- |
| `receipts.json` | Machine identities and parent hashes, media identity, the registration diff, per-gesture receipt summaries, capture counts, and the blocker list |

## What the receipts show

- **Registration is not installation.** `Desktop → Install` added exactly the
  floppy's 55-byte `DESKTOPD.CFG` to `C:\DESKMATE\DESKTOP.CFG`
  (1,070 → 1,125 bytes) and copied no program files. The resulting menu
  (`Q&A WRITE`, program `QWD.PDM`) appeared in `Display Menu` with an empty
  panel.
- **The vendor installer did not run.** Q&A Write's `A:\INSTALL.PDM` stopped
  at `Cannot find the installation disk in drive A:` in two separate sessions,
  with the member set intact and two different volume labels.
- **Wrong-row activation is geometry, not transport.** The Desktop drop-down's
  origin differs between the `F7` and pointer-open states, so a fixed row from
  one frame selects another item in the next. Receipts record the delivered
  presses and releases and the highlight colour before activation.
- **Per-title activation differs.** Form Finisher selects on one click and
  activates on a double-click (1/1 and 2/2 events, `Open File` dialog opened);
  Express Publisher's menu opens on a title double-click and its highlight is
  press-driven; Print Magic's `F2` menu opens by keyboard while pointer
  selection and page typing did not respond.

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
`123ccff3bb0648c8baba5e16c73ba42e623847fabd0787a5c5d4f0f226404230`, is the
host clone after the Desktop `Install` command registered the `Q&A WRITE`
menu. It is **not** a vendor installation and must not be described as one. No
clean post-installation state exists for this campaign.

## Limits

- One DeskMate 3.05 build on a Tandy 1000 RSX at 640×480.
- The vendor installer's disk-identity check was not traced; no conclusion is
  drawn about whether the rebuilt media are otherwise faithful.
- Express Publisher's `Save As` dialog and Print Magic's editor were not
  reached; their earlier findings stand untested here.
