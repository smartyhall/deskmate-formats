# Alge-Blaster Plus 1.3 for DeskMate

Alge-Blaster Plus is an algebra tutorial and activity application for
DeskMate. Campaign `application-library-003` installed the three-disk 1.3
distribution, launched `ALGEBRA`, entered the synthetic first name `ALEX`, and
captured the Example 1 lesson, the Activity menu, the Subject menu, and the
Level menu.

## Identity

| Item | Value |
| --- | --- |
| Product | Alge-Blaster Plus for DeskMate |
| Publisher | Davidson & Associates, Inc. |
| Observed release | 1.3 (per `ALGEBRA.PDM` and manual references); program files carry 1989 copyrights and manual references carry 1993 dates |
| Category | Education |
| Private archives | `Alge-Blaster-for-DeskMate/program1.zip`, `program2.zip`, `datadisk.zip`, and `manual.zip` (manual, not redistributed) |
| Archive SHA-256 | Program 1 `fd357d8aa9e752d2ed4c2087dbc958b42e3d64fa3b11d7f298d4da8ce0b748ea` (130,671 bytes); program 2 `06c5adbe7bc54e060b70cba2bf68565831ecfbb6039591e774b0584440874922` (194,801 bytes); data disk `34e10df008f08368e4cdac2cdad79cd9006aaff2df0de9b94176939445bc1e5c` (50,620 bytes); manual `72b54713477676a9331a11461562352a80d24d9d814b8a417bf01431053df8a0` (1,297,617 bytes) |
| Working media | `alge-disk1.img` (720 KiB FAT12, 13 members), `alge-disk2.img` (720 KiB FAT12, 19 members), and `alge-disk3.img` (720 KiB FAT12, 94 members) |
| Media SHA-256 | Disk 1 `921a51f6684a7071d62cfc5c08f7310204f998e48c590c2418e3a8521a2dbe76`; disk 2 `87b8f04f465acfdfbd0df2df0ed86516c4469e3401ddf4504ce9b1947035d8a0`; disk 3 `617f262c6dfa8f9c9a8bfb2a8dde535d75db877a59c9c1809d55d31e13494c84` |
| Architecture | Standalone education distribution with bundled DeskMate runtime, lesson data, and graphics resources |
| Destination | `C:\ALGE` |
| Launcher | `ALGEBRA` from the program directory |
| Baseline | `applib-003-algeblaster-20261215` (private, candidate) |
| Stopped disk SHA-256 | `426c8d2feb45f80b3bfd370fb5d5b97e4e0c45efa4d0a8e0248a5ce85e6f8c3a` |
| Qualification | Manual-copy installation, native launch, partial functional testing, no document |

## Installation

The archive holds three program and data disks with a standalone application
tree (`ALGEBRA.EXE`, `ALGEBRA.PDM`, `EDITABP.PDM`), bundled runtime resources
(`DMCSR.RRS`, `DMGUF.RRS`, video drivers), lesson data (`ABP*.ABD`), prompt and
answer text, and graphics resources. The source includes `INSTALL.BAT`,
`HDINSTAL.BAT`, and `HD.EXE` for hard-disk installation. The campaign rebuilt
three 720 KiB FAT12 media from the verified file sets, copied them into
`C:\ALGE` with `XCOPY /S /E`, and ran `ALGEBRA` from there. The vendor batch
installer was not run; this is a manual file copy, not a vendor-installer
qualification. The 126 media members collapse to 123 installed files because
three shared support files repeat across disks and were overwritten during
copying.

## Native session

After launch, the application presented an `Enter first name?` prompt. The
campaign typed the synthetic name `ALEX`. The lesson screen then displayed
`Example 1 - Adding Integers` with the problem `-2 + (-9)` and a yellow
instructional panel with `Previous` and `Next` controls. The menu bar carries
File (`F2`), Activity (`F3`), Subject (`F4`), Level (`F5`), Student Aid
(`F6`), and Help. The Activity, Subject, and Level menus were opened and
captured, with algebra topics listed under Subject.

The session stopped at the lesson screen. It did not submit an answer, complete
an exercise, check progression or stored student data, or verify sound and
animation resources.

## Working screens

The published figures show the Example 1 lesson after entering the synthetic
name, the open Subject menu, and the open Activity menu. The Example 1 lesson
is bundled lesson content, not a synthetic test document; `ALEX` is synthetic
prompt input. The lesson figure is contextual UI documentation published under
the operator's documentary-image and example-derived research specimen
authorizations; original interface and lesson rights remain with Davidson &
Associates, Inc., and Tandy Corporation. The Level menu is retained privately.

## Limitations

- The vendor hard-disk installer scripts were present but not run; the
  installation is a manual file copy.
- No exercise was answered or completed, and no score or progression was
  verified. The baseline may contain a synthetic student record for `ALEX`
  written by the session.
- Sound, animation, Student Aid, Help, printing, and Teacher or record
  management features were not exercised.
- The release is recorded as 1.3 from the program module and manual references;
  the running screen itself did not display a release number during capture.

## Research opportunities

- Examine the `ABP*.ABD` lesson-data files and the relationship between prompt,
  answer, and graphics resources.
- Answer a small set of synthetic exercises and verify what student progress
  records are written and where they live.
- Compare the bundled runtime and lesson content with other Davidson &
  Associates DeskMate titles.
- Document the Activity and Subject progression and how difficulty levels
  change the exercises.

## Sources

- Private TVDog mirror, `Alge-Blaster-for-DeskMate/program1.zip`,
  `program2.zip`, `datadisk.zip`, and `manual.zip`, hashes as recorded above.
- Native Alge-Blaster Plus screens and menus, observed in the campaign session
  recorded in [application library 003 evidence](../evidence/application-library-003/README.md)
  and [registry](application-library-registry.json).
- Publisher and release attribution from the installed program module, manual
  references, and the [ecosystem catalog](README.md).
