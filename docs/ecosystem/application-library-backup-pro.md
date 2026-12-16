# Backup Pro 1.0 for DeskMate

Backup Pro is a file backup and restore utility for DeskMate. Campaign
`application-library-003` completed the vendor installation program to
`C:\BP`, launched `BP`, and captured its main window, Backup menu, and Options
menu. No backup or restore job was run.

## Identity

| Item | Value |
| --- | --- |
| Product | Backup Pro 1.0 for DeskMate |
| Publisher | The Software Toolworks, Inc.; Tandy Corporation wrapper copyrights |
| Observed release | 1.0 (`BP.PDM`); program files carry 1989 copyrights |
| Category | Backup and utilities |
| Private archive | `Backup-Pro-for-DeskMate/bp-720k.zip` |
| Archive SHA-256 | `b5825e438c41dc0b97f98385da34879f0efb360f574b01253b0b72620716429e` (467,142 bytes) |
| Working media | `backuppro-disk1.img`, one 720 KiB FAT12 image, 36 members |
| Media SHA-256 | `c271f6f7444843414f113b78059947d92257af36b11c5726aa3755b487d12b5b` |
| Architecture | Standalone distribution with bundled DeskMate runtime; vendor installer renames `.RQS` resources to `.RRS` |
| Destination | `C:\BP` |
| Launcher | `BP` from the program directory |
| Baseline | `applib-003-backuppro-20261215` (private, candidate) |
| Stopped disk SHA-256 | `62b446dca016c6ed0b1e57a61852c27628417e84d49f2cf7328c1700e2e4e90b` |
| Qualification | Vendor-installer completion, native launch, partial functional testing, no document |

The original manual is archived separately in the private TVDog mirror
(`bpman.zip`, not redistributed). The publisher attribution follows the
copyright notice in the installed modules and the
[ecosystem catalog](README.md).

## Installation

The working media is a one-disk 720 KiB FAT12 rebuild with 36 members. The
archive has no factory disk layout, so the campaign rebuilt the disk from the
verified file set and booted it in drive A:. Running `A:\INSTALL` started the
`DS Backup Installation Program Version 1.02T`. The sequence used:

1. Declined DeskMate registration when asked whether to add Backup Pro to
   DeskMate.
2. Selected 3.5-inch source media and the hard-disk destination.
3. Confirmed the destination and selected drive A: as the 1.44 MB 3.5-inch
   source and drive C: as the hard disk.
4. Declined a second source drive and confirmed the copy.

The installer copied the tree into `C:\BP` and renamed source `.RQS` runtime
resources to `.RRS`; it reported completion on its final screen. The installer
is a text-mode DOS program driven through the guest keyboard. Its list controls
responded to the extended arrow scancodes `0x150` and `0x148`, not to the plain
`0x50` and `0x48` codes, and required a short delay between taps. That
navigation finding is recorded here as an observed exception.

Before running the vendor installer, a raw file copy attempt had left an
unused `C:\BACKUP` staging directory because the raw `.RQS` runtime files did
not load as `.RRS`. The installed tree used by this guide is `C:\BP`; the
private stopped baseline still carries the unused `C:\BACKUP` copy and should
not be mistaken for a clean installation.

## Native session

`BP` from `C:\BP` reached a 640 × 480 main window titled
`BACKUP PRO 1.0 - BACKPRO.CFG`. The menu bar carries File (`F2`), Options
(`F3`), Backup (`F4`), Restore (`F5`), and Utilities (`F6`). The main window
shows a directory tree of `C:\` with `DOS`, `DESKMATE`, `BACKUP`, and `BP`,
a file list for the selected directory, `Backup From C:\`, `Backup To Drive
A: 1.44 MB` (with drive B shown as none), and a footer summary reporting 5
directories, 389 files, 5,930 Kbytes, 4 disks, and a backup time of 0:03:06.

The Backup menu lists backup-type, backup-from, backup-to, start backup,
include and exclude file, date range, and locate-file operations. The Options
menu lists Define drive types, Data protection, Compress data, and an
`Overwrite warning` option shown checked. Both menus were opened from the
keyboard and captured.

## Working screens

The published figures show the main window with the prepared `C:\` source,
the Backup menu, and the Options menu. They document the configured backup
workspace, not a completed backup.

## Limitations

- No backup, restore, format, or verify job was run, so no `.RRS` runtime file
  was exercised under a floppy write workflow.
- The private stopped baseline contains an unused `C:\BACKUP` staging copy left
  by the earlier raw-copy attempt; `C:\BP` holds the vendor-installed tree.
- The DeskMate registration option was declined; Desktop menu registration was
  not tested.
- The program's own configuration and backup-file formats were not examined.

## Research opportunities

- Run a small backup and restore to a disposable floppy image and compare the
  resulting catalog and data files with the configured summary.
- Test the Data protection and Compress data options and document their stored
  settings in `BACKPRO.CFG`.
- Complete the DeskMate registration option and compare the Desktop menu
  record with other standalone distributions.
- Compare Backup Pro's bundled runtime resources with host DeskMate 03.05.00
  and with the timer module's copyright notice.

## Sources

- Private TVDog mirror, `Backup-Pro-for-DeskMate/bp-720k.zip` and the separate
  `bpman.zip` manual (not redistributed), hashes as recorded above.
- Native Backup Pro installer, main window, and menus, observed in the campaign
  session recorded in [application library 003 evidence](../evidence/application-library-003/README.md)
  and [registry](application-library-registry.json).
- Publisher attribution from the program files and the
  [ecosystem catalog](README.md).
