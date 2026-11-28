# Form Finisher 1.01 for DeskMate

Form Finisher builds blank forms and fills them in. It is a native DeskMate
module that keeps its forms in `.FFD` files, and it is the second package in
campaign `application-library-002` to write a document and reopen it cold. Its
installed file set was copied from the working media rather than produced by a
vendor installer.

## Identity

| Item | Value |
| --- | --- |
| Product | Form Finisher for DeskMate |
| Observed release | 1.01 |
| Private archive | `DeskMate-Form-Finisher/program.zip` |
| Archive SHA-256 | `c5c6cef10a5f07fe536378f7024cf8d5b37d699e7fbd51954e02f7946d8996a7` (397,744 bytes) |
| Manual | `DeskMate-Form-Finisher/ffman.zip`, SHA-256 `2416fab3326643f85947093a81465f8ca77838147a45cc192599d904e4b20373` (not redistributed) |
| Working media | `formfinisher-disk1.img`, one 720 KiB FAT12 image, 38 members |
| Media SHA-256 | `3235ee2b4b0a0ed18c42b7495a225ce0fbb62384d9e7e62ad4fb2828dd7a742b` |
| Architecture | Native DeskMate application module with form resources |
| Destination | `C:\FORMFIN` |
| Launcher | `FF` from the program directory |
| Native format | `.FFD` |
| Baseline | `applib-002-formfinisher-20261128` (private) |
| Stopped disk SHA-256 | `b0d0ba3076059c273cbe3e43fd707de663083a333913cd9df06219a18fad082c` |
| Qualification | Manual-copy installation, native launch, native form, verified cold reopen |

The archived package also ships a sample form, `AIRBORNE.FFD` (2,546 bytes),
which is useful as a reference for the shape of a form a reader can expect from
this application.

## Installation

The vendor installation accessory produced the same outcome as the other
packages in this campaign: the DeskMate Install accessory registered a menu slot
without copying files, and the working files were copied from the media into
`C:\FORMFIN`. That copy is recorded as a manual installation.

## Native workflow

A form was created with one field:

1. `Ctrl+A` opened the Add Field prompt.
2. The field was named `SYNTH_NAME`, which is the application-side limit of
   eight characters for a field name.
3. The form was written through the application's exit-save path, the same
   route used in [Q&A Write](application-library-qawrite.md) because a pointer
   gesture on a menu row activates the menu's last item.

| Observation | Value |
| --- | --- |
| Form written | `C:\FORMFIN\SYNTHFRM.FFD` |
| Bytes | 128 |
| SHA-256 | `d00531d916dbacfcdffc9ea5486066c793a7a17460ddb7f034a742ca3791e904` |
| Extracted text | Contains `SYNTH_NAME` |
| Cold reopen | `File` → `Open` selected the form from the file list; the title bar read `Form Finisher - C:\FORMFIN\SYNTHFRM.FFD` and the form displayed its field |

The 128-byte form is small because it holds one field definition and no
layout data beyond the default page. The file was extracted from the stopped
image, so its stored field name is verified independently of the screen.

## Input notes

In this application a double-click on a menu row activates that row, which is
how `Open` was reached for the cold reopen. Single clicks highlight a row and
keyboard `Enter` does not activate it. The behaviour differs from the earlier
applications in the campaign and is worth re-checking per title rather than
assumed.

## Limitations

- No vendor installer completed; the installation is a manual file copy.
- One field is a minimal form. Sizing, borders, multiple pages, and filling a
  form as an end user remain untested.
- Printing was not attempted.

## Research opportunities

- Compare `.FFD` with the `.RES` form resources used by the DeskMate Desktop
  accessories.
- Determine whether a filled form is stored in the same file or in a companion
  record file.

## Sources

- Private TVDog mirror, `DeskMate-Form-Finisher/program.zip` and `ffman.zip`,
  SHA-256 as recorded above.
- Form Finisher editor, Add Field prompt, and reopened form, observed in the
  guest in the campaign session recorded in
  [application library 002 evidence](../evidence/application-library-002/README.md).
