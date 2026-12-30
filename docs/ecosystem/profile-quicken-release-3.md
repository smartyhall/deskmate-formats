# Quicken 2.0 Release 3

Manage personal accounts in DeskMate. The application library registry identifies **Intuit** as publisher of the Release 3 package, separate from the blocked Release 4 media.

## What it looked like

The figures show the Quicken 2.0 Release 3 Begin Installation dialog, the synthetic CHECKING register, the File and Activities menus, the Write Checks form with the synthetic payee, numeric `25.00`, and the written-out amount line, and the register after an application relaunch showed the saved synthetic payment.

## Versions and installation

Observed runtime context: **vendor-installed module in `C:\DESK`**, launched with `DESK Q.PDM` or the Desktop Run command `Q`. The vendor `INSTALL.PDM` completed on a disposable clone and wrote `Q.PDM`, `Q.HLP`, and `QCHECKS.DAT`. Release 3 is a different `Q.PDM` build from the blocked Release 4 media, which remains unqualified. Consult the [detailed installation and native workflow guide](application-library-quicken-release-3.md) for the exact media, hashes, results, and limitations.

## Documents and preservation

A synthetic `CHECKING` account with opening balance 1,000.00 was created. Its cold reopen was verified from a disposable clone through File → Open, which showed the account but not the 25.00 check: the original session stopped while the check form was still open, so the check was not in the stopped baseline. In that clone the same check to `SYNTH PAYEE` for 25.00 was re-entered and saved through File → Exit; an application relaunch and File → Open then showed the `1/2/1992` payment and `975.00` balance. The follow-up clone's persisted state was preserved as `applib-005-quicken-reopen3-20261227`. No guest restart after the check was saved was tested. No general account-format compatibility is claimed; the [laboratory installation library](application-library.md) preserves the smoke-tested state.

## Historical sources and open questions

[Software ecosystem catalog](README.md) · [Application library registry](application-library-registry.json). Publisher and release identification follow the archive and `Q.PDM` version string; Release 3/4 account interchange, the exit-time installer warning, and report or printing workflows require further work.

## Continue

[Browse the application library](application-catalog.md) · [Discover DeskMate applications](../hubs/applications.md).
