# Instant Pages 1.0 for DeskMate

Instant Pages is a page and form layout application for DeskMate with a
bundled template library. Campaign `application-library-003` installed the
standalone distribution, launched `IP`, opened the bundled
`BUSINESS\INVOICE1.IPD` invoice template, and captured the invoice and the
Draw menu.

## Identity

| Item | Value |
| --- | --- |
| Product | Instant Pages for DeskMate |
| Publisher | Robert P. Plummer |
| Observed release | 1.0 (`IP.PDM`); program files carry 1987 and 1988 copyrights |
| Category | Publishing and forms |
| Private archive | `Instant-Pages-for-DeskMate/instant.zip` |
| Archive SHA-256 | `504d2de4176166e66bb2fa747139ccdb59ff634cad8543c8477d19ab12f9163a` (317,348 bytes) |
| Working media | `instant-disk1.img`, one 720 KiB FAT12 image, 147 members |
| Media SHA-256 | `11b0c85f735b147dd2f9099bd87b4eb748a014fbafdf9a4d052347fae7297d50` |
| Architecture | Standalone distribution with bundled DeskMate runtime, templates, and install scripts |
| Destination | `C:\IPAGES` |
| Launcher | `IP` from the program directory |
| Baseline | `applib-003-instantpages-20261215` (private, candidate) |
| Stopped disk SHA-256 | `78067c0fb084f8a75f2d0bf2e3ac95d47199fad66c0109b02b8b5b1005b0297d` |
| Qualification | Manual-copy installation, native launch, partial functional testing, no document |

## Installation

The archive contains a standalone application with its own runtime resources,
install scripts (`INSTALL.BAT`, `INSTALL2.BAT`, and `INSTALL.PDM`), and 125
`.IPD` template and lesson files in the root and in `ACCOUNT`, `BUSINESS`,
`MISC`, `MSG_MEMO`, and `SAMPLES` subdirectories. The campaign rebuilt a single
720 KiB FAT12 image from the verified file set, copied the tree with
`XCOPY A:\*.* C:\IPAGES /S /E`, and ran `IP` from `C:\IPAGES`. The archived
install scripts were not run; this is a manual file copy, not a
vendor-installer qualification.

## Native session

`IP` reached a 640 × 480 dark-blue page editor titled `Instant Pages -
(Untitled)`. The menu bar carries File (`F2`), Edit (`F3`), Draw (`F4`), Style
(`F5`), Text (`F6`), and Other (`F7`). The File menu lists New, Open, Save,
Save As, Import, Fetch, Print, and Exit. The Draw menu lists Draw, Resize box,
Char border, and Grid.

Opening `BUSINESS\INVOICE1.IPD` through the File menu displayed an invoice
template titled `Instant Pages - C:\...\INVOICE1.IPD` (the path is truncated by
the application). The form contains labeled fields for From, Ship To, Invoice
Date, Salesperson, Bill to, Your Order No., Date Shipped, Shipped Via, F.O.B.
Point, and Terms. The template was displayed only; the session did not fill,
edit, print, or save it.

## Working screens

The published figures show the open invoice template and the Draw menu over
the untitled editor. The invoice template is bundled vendor content from the
1.0 distribution, not a synthetic test document. The template figure is
contextual UI documentation published under the operator's documentary-image
and example-derived research specimen authorizations; original interface and
template rights remain with Robert P. Plummer and Tandy Corporation. The file
manager's path display uses an ellipsis for the directory portion, so the
figure caption names the opened template without claiming an untruncated title
bar.

## Limitations

- The archived vendor installation scripts were present but not run; the
  installation is a manual file copy.
- The invoice was opened as a template but no field was filled, no page was
  created, and nothing was saved, reopened cold, or printed.
- The Style, Text, and Other menus, Import, Fetch, and the lesson files were not
  exercised.
- No native file-format support beyond loading the bundled `.IPD` template is
  claimed.

## Research opportunities

- Compare `.IPD` templates with Form Finisher `.FFD` forms and DeskMate
  Print Companion layouts.
- Exercise the Style and Text menus to see how character borders and page
  grids are stored in a saved `.IPD` file.
- Run the archived installation scripts and compare the installed tree with
  the manual-copy tree.
- Document the Import, Fetch, and Print features and the role of the bundled
  lesson files.

## Sources

- Private TVDog mirror, `Instant-Pages-for-DeskMate/instant.zip`, SHA-256 as
  recorded above.
- Native Instant Pages editor, invoice template, and menus, observed in the
  campaign session recorded in [application library 003 evidence](../evidence/application-library-003/README.md)
  and [registry](application-library-registry.json).
- Publisher attribution from the program files and the
  [ecosystem catalog](README.md).
