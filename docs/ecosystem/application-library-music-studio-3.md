# Music Studio 3 for DeskMate

The Music Studio is a staff-notation score editor and playback application for
DeskMate. Campaign `application-library-003` installed the two-disk 3.0
distribution, launched `MUSIC`, opened the bundled `BOSSA.MSS` song, and
captured the score editor, its File menu, the Open Song dialog, and the loaded
song.

## Identity

| Item | Value |
| --- | --- |
| Product | Music Studio 3 for DeskMate (The Music Studio 3.0) |
| Publisher | Activision; developed by Audio Light, Inc. |
| Observed release | 3.0; application title bar reads `Music Studio` |
| Category | Music composition and playback |
| Private archives | `Music-Studio-3-for-DeskMate/disk1.zip`, `Music-Studio-3-for-DeskMate/disk2.zip`, and `Music-Studio-3-for-DeskMate/manual.zip` (manual, not redistributed) |
| Archive SHA-256 | Disk 1 `cc3dbe34c105e4dfc6a45dc157f8a065404b143cc290370b6a35816cfbd1ac09` (310,196 bytes); disk 2 `653a9806c2b1b945f723cf69f412bbdb3c64a3d0dda6150d0cf4aba113df4125` (115,456 bytes); manual `7c16182f1a8bb414f9ea32d88606d88694dd6723fd5a54ff76ff0ae94a2ebe0d` (2,517,666 bytes) |
| Working media | `music-disk1.img` (720 KiB FAT12, 23 members) and `music-disk2.img` (720 KiB FAT12, 18 members) |
| Media SHA-256 | Disk 1 `521c5107327137f34b956b76861d97814660f8c05e06755ce5d3c0767b71d4`; disk 2 `39283f8124895cfa511c4226d276a72a21aa94cacc82ae2f897597d32acd7169` |
| Architecture | Standalone distribution with bundled DeskMate runtime and sample songs |
| Destination | `C:\MUSIC` |
| Launcher | `MUSIC` from the program directory |
| Baseline | `applib-003-musicstudio-20261215` (private, candidate) |
| Stopped disk SHA-256 | `54d573f45f3f0f02835b8f9985b115f39d120d97170029fbdb952b78ebc01f85` |
| Qualification | Manual-copy installation, native launch, partial functional testing, no document |

The publisher attribution and release identity follow the surviving manual,
which names Audio Light, Inc. as developer and Activision as publisher, and the
[ecosystem catalog](README.md). Earlier catalog entries marked the attribution
and version as unverified; the manual settles both for this distribution.

## Installation

No vendor installer is present in the two program archives. Both disks contain
a standalone application tree with its own bundled runtime resources, video
drivers, `MSTUDIO.PDM`, instrument and sample-song files. The campaign rebuilt
720 KiB FAT12 media from the verified file sets, copied the contents of both
disks (`MSTUDIO.PDM`, runtime resources, drivers, initialization files, and
sample songs) into `C:\MUSIC`, and ran `MUSIC` from that directory. A first copy
attempt was interrupted by a floppy swap and was completed by copying the
remaining files before the session; the final directory held the two disks'
program tree with 708,569 bytes of files. This is a manual file copy, not a
vendor-installer qualification.

## Native session

`MUSIC` reached a 640 × 480 score editor. The title bar read
`Music Studio - (Untitled)`, and the menu bar carries File, Edit, Options,
Notation, Notes & Rests, and Goodies. `F2` opened File, whose menu includes
New, Open Song, Save Song, Save Song as, Open Style, Print, Exit, and Run.

Opening `BOSSA.MSS` from the Open Song dialog listed bundled songs including
`BACHINF.MSS`, `BLUES.MSS`, `BOSSA.MSS`, `FUNKEYS.MSS`, and `GAVOTTE.MSS`.
After selection the title bar read `Music Studio - C:\MUSIC\BOSSA.MSS`. The
editor displayed a treble and bass staff with notes, key of F, 4/4 meter, tempo
135, `Allegro`, and the Piano instrument. The File menu and Open Song dialog
were captured as well.

The session stopped after opening the bundled song. It did not edit or save a
score, run playback, print, or verify the bundled runtime release banner.

## Working screens

The published figures show the loaded `BOSSA.MSS` score and the File menu over
a blank score. `BOSSA.MSS` is bundled vendor sample content from the 3.0
distribution, not a synthetic test document. The score figure is contextual UI
documentation published under the operator's documentary-image and
example-derived research specimen authorizations; original interface and
sample-song rights remain with Activision, Audio Light, Inc., and Tandy
Corporation. The Open Song dialog appears in the retained private captures but
is not published.

## Limitations

- No vendor installer is present; the installation is a manual file copy of two
  disk images.
- No score was composed, saved, reopened cold, played back, or printed.
- The exact bundled runtime version was not recorded from a banner in this
  session; the files are bundled inside `C:\MUSIC` and are not the host
  DeskMate 03.05.00 runtime.
- MIDI hardware and external instrument support were not tested.

## Research opportunities

- Run playback in the emulated Tandy sound configuration and compare its
  instrument mapping with the bundled DeskMate Music and Sound applications.
- Compare `.MSS` song files, `.STY` styles, and sound resources with DeskMate
  Music's native formats.
- Capture the runtime version banner and determine whether the bundled runtime
  is shared with other Audio Light or Activision titles.
- Verify whether the manual's Tandy 1000 SL/TL direct-launch note applies to
  this distribution.

## Sources

- Private TVDog mirror, `Music-Studio-3-for-DeskMate/disk1.zip`,
  `disk2.zip`, and `manual.zip`, hashes as recorded above.
- The Music Studio 3.0 manual (private reference copy; not redistributed),
  publisher and developer statements.
- Native Music Studio screens and menus, observed in the campaign session
  recorded in [application library 003 evidence](../evidence/application-library-003/README.md)
  and [registry](application-library-registry.json).
