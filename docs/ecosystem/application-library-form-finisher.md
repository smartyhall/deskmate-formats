# Form Finisher 1.01 for DeskMate

Form Finisher builds blank forms and fills them in. It is a native DeskMate
module that keeps its forms in `.FFD` files, and it is the second package in
campaign `application-library-002` to write a document and reopen it cold. Its
installed file set was copied from the working media rather than produced by a
vendor installer. The form and its four field-name states are recorded in the
[campaign receipts](../evidence/application-library-002/qualification-receipts.json)
as `receipt.formfinisher.101`.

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
without copying files in this tested configuration, and the working files were
copied from the media into
`C:\FORMFIN`. That copy is recorded as a manual installation.

## Native workflow

A form was created with one field:

1. `Ctrl+A` opened the Add Field prompt.
2. The prompt's `Field name:` box received `SYNTH_NAME`, ten characters, and the
   prompt displayed only `SYNTH_NA` while typing (capture 004).
3. `OK` closed the prompt and the form displayed the field again as `SYNTH_NA`
   (capture 005).
4. The form was written through the application's exit-save path, the same
   route used in [Q&A Write](application-library-qawrite.md), because a pointer
   gesture on a menu row activates the menu's last item.

The field name is recorded in four separate states, since they do not agree:

| State | Value |
| --- | --- |
| Attempted input | `SYNTH_NAME`, ten characters typed into the Add Field prompt |
| Accepted field name | `SYNTH_NAME`; the prompt took all ten characters and closed |
| Persisted bytes | `SYNTH_NAME` at offset `0x4B` of the 128-byte form, with the ten characters followed by zero padding |
| Displayed after reopen | `SYNTH_NA`; the prompt, the form, and the cold-reopened view all render eight characters (captures 004, 005, and 019) |

An earlier draft of this page called eight characters an application-side
field-name limit. The preserved bytes disprove that reading: the application
accepted and stored all ten characters, and the eight-character field is a
display width. The artifact was not regenerated, and its identity is unchanged.

| Observation | Value |
| --- | --- |
| Form written | `C:\FORMFIN\SYNTHFRM.FFD` |
| Bytes | 128 |
| SHA-256 | `d00531d916dbacfcdffc9ea5486066c793a7a17460ddb7f034a742ca3791e904` |
| Extracted text | `SYNTH_NAME` at offset `0x4B` |
| Cold reopen | `File` → `Open` selected the form from the file list; the title bar read `Form Finisher - C:\FORMFIN\SYNTHFRM.FFD` and the form displayed `SYNTH_NA` |

The 128-byte form is small because it holds one field definition and no layout
data beyond the default page. The file was extracted from the stopped image
and inspected byte by byte, so the stored name is verified independently of the
screens that show it. The extraction and the capture inventory are recorded in
the [campaign receipts](../evidence/application-library-002/qualification-receipts.json).

## Input notes

In this application a double-click on a menu row activates that row, which is
how `Open` was reached for the cold reopen. Single clicks highlight a row and
keyboard `Enter` does not activate it. That is an observation about this title
in this configuration, not a claim about the pointer transport: the same
transport activated menu rows on double-click in the Form Finisher session, and
keyboard accelerators worked in [Express Publisher](application-library-express-publisher.md).
A later campaign confirmed the behaviour with retained receipts: a click at
`(60, 90)` delivered one press and one release, left the menu open and
highlighted `Open`; a double-click at the same point delivered two presses and
two releases and opened the `Open File` dialog. The selecting click is
*selection only*; activation is the double-click, not the release of a single
click. See the [native installer and graphical navigation 002
report](../research/native-installer-navigation-002.md#what-the-receipts-establish).
For the earlier session, whether the application received a highlight state
before the release is not established, because that campaign did not retain a
per-gesture pointer receipt for its click; the
[graphical input record](../evidence/application-library-002/README.md#graphical-input-observations)
states that limitation explicitly.

## Limitations

- No vendor installer completed; the installation is a manual file copy.
- The preserved form contains one field. Sizing, borders, multiple pages, and
  filling a form as an end user remain untested.
- The eight-character display of a longer field name is observed only in this
  one `.FFD`; whether the limit is a display width for all field names, or a
  property of this form, is not established.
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
