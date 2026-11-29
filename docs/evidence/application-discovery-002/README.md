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

Three disposable clones were made from qualified baselines and booted headless under 86Box
7.0 for the reconstruction sessions. A fourth, `appd002-visible`, was then cloned from the
stopped family disk and run in a visible window at port 8768 for the qualification repeat
required by review. Every session was driven only through the authenticated loopback socket,
no host mouse or keyboard event was injected, and no baseline was modified.

| Role | Machine | Parent baseline | Disk changed |
| --- | --- | --- | --- |
| Family and home | `appd002-host-smoke` | `applib-001-host` | Yes — three synthetic documents added |
| Small business | `appd002-business` | `applib-001-lotus` | No — byte-identical to the parent |
| Desktop publishing | `appd002-publishing` | `applib-002-express` | Yes — clock and session state only |
| Visible qualification | `appd002-visible` | `appd002-host-smoke` | Yes — `C:\DESKMATE\VISIT.DOC` written in Text; stopped disk `a623ec52…48cf111` |

The family guest, and its visible re-run, supply the one role that reached a desktop-level
result: a 03.05.00 Desktop at 640×480 with four documents in its file list, a document opened
in Text, a return to the Desktop, and a reopen after a full reboot. The visible repeat went
further: it typed a document in Text, saved it through Text's own Save File dialog, and
reopened it cold after the emulator was quit and relaunched. The other two roles reached
application-level results and are recorded as blocked at desktop level.

## Media

`family-docs.img` is a 720 KiB FAT12 image, SHA-256
`a0b51d3f52850adf15699becbf45f19959e2aac46aac555c154423fb06038c16`, labelled `FAMILYDOCS`.
It carries three fictional ASCII documents of 350, 155, and 165 bytes, written for this
campaign and built with the repository's own `floppy()` helper. The image stays private
because the three document texts are reproduced verbatim in [receipts.json](receipts.json),
so the image adds no evidence that is not already checkable.

## Captures

Eighty-four native framebuffer PNGs were taken; twenty-one carry a description in
[receipts.json](receipts.json) and the rest are intermediate states kept for audit. The
visible session's captures are distinguished by their `visible/` keys. Two are published, both
as historically informed modern reconstructions:

| Published figure | Source capture | Shows |
| --- | --- | --- |
| `ui.desktop.home-reconstruction-1992` | `family/01-family-desktop` | A 1992 DeskMate 3.05 Desktop with three synthetic family documents |
| `ui.desktop.registration-menu` | `family/06-desktop-menu` | The F7 Desktop menu that carries `Install` and its shortcut commands, not the Create Menu dialog |

Both are unmodified 640×480 native captures, so the published bytes are the captured bytes
and the manifest's source digest equals its published digest.

## Attempts that failed

The failures are part of the evidence and are listed with their outcome in
[receipts.json](receipts.json). The Desktop's pointer required Tandy's own `MOUSE` driver to
be loaded first, and nothing was worked around by patching the emulator or its configuration.

The character-input finding was corrected by the visible repeat and is no longer a claim about
delivery. In the headless sessions no text appeared in Text at 4, 8 or 30 ms pacing. In the
visible session the same editor rendered text at both 30 and 200 ms, a document was saved from
it, and it reopened cold. That is an observed visible response; it is not evidence of a delivery
path, and it does not identify why the headless session produced nothing. The two sessions
differed in display mode, guest history, document state and command order, and none was varied
singly. The headless result is recorded as an unexplained null result, and this campaign used no
BIOS-ring or `INT 09h` instrumentation that could have separated arrival from consumption.

## Reproducing the family result

1. Clone the sealed `applib-001-host` machine and rewrite only the disk file name and the
   machine UUID.
2. Launch with the repository's `tools/86box_launch.py`; `--mode visible` adds the visible
   window and a distinct port (8768 in this campaign), and both modes use the socket only.
3. Boot DOS, run `DATE` and enter a period date, run `MOUSE`, then `CD \DESKMATE` and `DESK`.
4. Insert the document image, `COPY A:*.*`, and relaunch the Desktop.
5. Eject the floppy before any reset; a mounted non-bootable image stops the BIOS at the
   memory test.

Steps and results are described in the [campaign report](../../research/application-discovery-002.md);
the exact digests are in [receipts.json](receipts.json).
