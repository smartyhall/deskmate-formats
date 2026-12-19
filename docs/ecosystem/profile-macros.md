# Macro Companion

Record and play back keystrokes and pointer clicks in DeskMate. The application library registry attributes the DeskMate setup launcher to **Tandy Corporation**; the accessory modules carry no publisher notice and no release number is printed.

## What it looked like

The figures show a documentary capture of the Macro Companion Add Macro dialog and the resulting Macro Listing entry `ALTC OPEN CALC DESKTOP.PDM`. The macro name and key are synthetic campaign input.

## Versions and installation

Observed runtime context: **vendor-installed accessory in `C:\DESKMATE`**, reached from the Desktop `F10` menu through `More...` and `Installed Accessories` → `Macros`. The installer upgraded shared help and setup components in the disposable clone. Consult the [detailed installation and native workflow guide](application-library-macros.md) for the exact media, archive hash, label finding, results, and limitations.

## Documents and preservation

One synthetic macro was defined and listed, and the stopped baseline contained a 48-byte `C:\DESKMATE\MACROS.DAT` storage file with the synthetic `Alt+C`, `OPEN CALC`, and `DESKTOP.PDM` record text. The exact bytes are published as [`macros/open-calc-20261217.dat`](../../tests/fixtures/application-generated/macros/open-calc-20261217.dat) (SHA-256 `23b77e2306866598a4fbe131e6d6e241dc94cd1daf5afb32566952d10cb24418`). Playback was not verified and the record layout was not analysed. The [laboratory installation library](application-library.md) preserves the campaign-specific state; consult the guide for format leads.

## Historical sources and open questions

[Software ecosystem catalog](README.md) · [Application library registry](application-library-registry.json). Publisher attribution rests on the DeskMate launcher notice; macro storage format, playback, and accessory registration require further work.

## Continue

[Browse the application library](application-catalog.md) · [Discover DeskMate applications](../hubs/applications.md).
