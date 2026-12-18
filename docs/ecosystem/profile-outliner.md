# The Outliner

Write and arrange hierarchical outlines in DeskMate. The application library registry identifies **Star Software Systems, Inc.** as publisher and release 1.05 from the installer data file.

## What it looked like

The figures show a documentary capture of Outliner 1.05 with its Create menu, the synthetic outline Quarterly Launch Plan, and the bundled `LANGUAGE.OUT` sample opened after relaunch. The `LANGUAGE.OUT` content belongs to the distribution.

## Versions and installation

Observed runtime context: **vendor-installed native DeskMate Companion in `C:\OUTLINER`**, launched with `DESK OUTLINER.PDM`. The installer wrote four compatible files and skipped DeskMate 88 resources. Consult the [detailed installation and native workflow guide](application-library-outliner.md) for the exact media, archive hashes, results, and limitations.

## Documents and preservation

A synthetic outline was saved as `C:\OUTLINER\LAUNCH.OUT` (882 bytes). Offline extraction recovered the exact bytes, and a disposable clone of the preserved baseline reopened the outline natively, showing the saved hierarchy with window title `C:\OUTLINER\LAUNCH.OUT`. The exact file is published as [`outliner/launch-20261217.out`](../../tests/fixtures/application-generated/outliner/launch-20261217.out) (SHA-256 `9019194ce3933705799c79ed0393364210f0ad134d825d0e93fec903fbfc4b7b`); the earlier relaunch with only `LAUNCH` typed had opened the bundled `LANGUAGE.OUT`. No outline-format compatibility is claimed and `.OUT` structure was not analysed. The [laboratory installation library](application-library.md) preserves the campaign-specific state; consult the guide for format leads.

## Historical sources and open questions

[Software ecosystem catalog](README.md) · [Application library registry](application-library-registry.json). Publisher and release identification follow the installer notices and `INSTALL.DAT`; `.OUT` structure, Open-dialog matching, and export behavior require further work.

## Continue

[Browse the application library](application-catalog.md) · [Discover DeskMate applications](../hubs/applications.md).
