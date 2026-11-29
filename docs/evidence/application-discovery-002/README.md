# Application discovery 002 — evidence index

This directory carries the checkable identities for campaign `application-discovery-002`:
the guests that were cloned, the floppy that carried the synthetic documents, the captures
that were taken, and the attempts that failed. The narrative is in
[the campaign report](../../research/application-discovery-002.md); the machine-readable
detail is in [receipts.json](receipts.json).

Everything proprietary stays private. The repository holds SHA-256 digests, opaque machine
names, counts, and the two published documentary figures, never guest images, vendor media,
tool executables, or raw capture sequences.

## What was done

Three disposable clones were made from qualified baselines, booted headless under 86Box 7.0,
driven only through the authenticated loopback socket, and stopped again. No host mouse or
keyboard event was injected, and no baseline was modified.

| Role | Machine | Parent baseline | Disk changed |
| --- | --- | --- | --- |
| Family and home | `appd002-host-smoke` | `applib-001-host` | Yes — three synthetic documents added |
| Small business | `appd002-business` | `applib-001-lotus` | No — byte-identical to the parent |
| Desktop publishing | `appd002-publishing` | `applib-002-express` | Yes — clock and session state only |

The family guest supplies the one role that reached a desktop-level result: a
03.05.00 Desktop at 640×480 with four documents in its file list, a document opened in Text,
a return to the Desktop, and a reopen after a full reboot. The other two reached
application-level results and are recorded as blocked at desktop level.

## Media

`family-docs.img` is a 720 KiB FAT12 image, SHA-256
`a0b51d3f52850adf15699becbf45f19959e2aac46aac555c154423fb06038c16`, labelled `FAMILYDOCS`.
It carries three fictional ASCII documents of 350, 155, and 165 bytes, written for this
campaign and built with the repository's own `floppy()` helper. The image stays private
because the three document texts are reproduced verbatim in [receipts.json](receipts.json),
so the image adds no evidence that is not already checkable.

## Captures

Sixty-one native framebuffer PNGs were taken; ten are indexed as the campaign's
representative evidence and the rest are intermediate states kept for audit. Two are
published, both as historically informed modern reconstructions:

| Published figure | Source capture | Shows |
| --- | --- | --- |
| `ui.desktop.home-reconstruction-1992` | `family/01-family-desktop` | A 1992 DeskMate 3.05 Desktop with three synthetic family documents |
| `ui.desktop.registration-menu` | `family/06-desktop-menu` | The Desktop menu that carries `Install` and its shortcut commands |

Both are unmodified 640×480 native captures, so the published bytes are the captured bytes
and the manifest's source digest equals its published digest.

## Attempts that failed

The failures are part of the evidence and are listed with their outcome in
[receipts.json](receipts.json). The most reusable are the input-delivery findings: character
keys reached a third-party module's cells but never the bundled Desktop's text and dialog
editors, and the Desktop's pointer required Tandy's own `MOUSE` driver to be loaded first.
Neither behaviour was worked around by patching the emulator or its configuration.

## Reproducing the family result

1. Clone the sealed `applib-001-host` machine and rewrite only the disk file name and the
   machine UUID.
2. Launch headless with the repository's `tools/86box_launch.py`, and confirm held startup.
3. Boot DOS, run `DATE` and enter a period date, run `MOUSE`, then `CD \DESKMATE` and `DESK`.
4. Insert the document image, `COPY A:*.*`, and relaunch the Desktop.
5. Eject the floppy before any reset; a mounted non-bootable image stops the BIOS at the
   memory test.

Steps and results are described in the [campaign report](../../research/application-discovery-002.md);
the exact digests are in [receipts.json](receipts.json).
