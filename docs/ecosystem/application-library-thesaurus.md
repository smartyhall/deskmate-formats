# Thesaurus Companion

The Thesaurus Companion supplies a synonym dictionary to DeskMate Text's Edit menu. Campaign `application-library-004` copied its three resource files over the host's 1,704-byte `DMTHES.RES` stub in a disposable clone, looked up a word in Text, and substituted a synonym.

## Identity

| Item | Value |
| --- | --- |
| Product | Thesaurus Companion |
| Publisher | Not printed on the inspected files; distributed as a DeskMate Companion |
| Observed release | Release number not printed |
| Category | Writing assistance and reference |
| Catalog number | 25-1365 |
| Private archives | `deskmate/thes.zip` (299,169 bytes, SHA-256 `3577315588d816a2800ce7592df9641e27bc380f67db633f0571987a33dcefae`), `thesman.zip` (1,133,279 bytes, SHA-256 `99d1eb09d701166d105a2bda98319841f38a2add0f96a335c2ec6c68d7b6114f`, manual PDF not redistributed) |
| Working media | `thesaurus-disk1.img` (4 members, SHA-256 `49cbf1c09c983456ef9b28f0649542e8aa7342c2ade402cd0ace3cd8c638eb69`), rebuilt 720 KiB FAT12 image |
| Architecture | Three DeskMate resource and dictionary files copied into the host `C:\DESKMATE` directory; no vendor installer |
| Runtime | DeskMate 03.05.00 host; DOS 5.00; VGA; mouse; host Text application |
| Destination | `C:\DESKMATE` |
| Launcher | Desktop → Text; type a word; Edit (`F3`) → `Thesaurus...` → Enter |
| Baseline | `applib-004-thesaurus-20261217` (private, candidate) |
| Stopped disk SHA-256 | `b15c1345cec869b68ae014a735cd64725179ed14c171030aa6ea86f9a5d93a6b` |
| Qualification | Manual resource copy, native Text lookup, synonym substitution |

## Installation

The verified archive contains three files: `DMTHES.RES` (18,718 bytes), `DICT.SYN` (327,488), and `THES.RES` (6,040). The host DeskMate 03.05.00 installation already had a 1,704-byte `DMTHES.RES` stub and a separate `DICT.SPL` (127,169 bytes) spelling dictionary. The TVDog index describes the install as copying the files to the DeskMate directory.

The campaign booted the clone, set the synthetic date to November 14, 1992, loaded `MOUSE` and `MDIAG`, and backed up the host stub as `C:\DESKMATE\DMTHES.OLD`. It then copied each binary from `thesaurus-disk1.img` to `C:\DESKMATE`:

1. `COPY A:DMTHES.RES C:\DESKMATE`, replacing the stub.
2. `COPY A:DICT.SYN C:\DESKMATE`.
3. `COPY A:THES.RES C:\DESKMATE`.

The host `DICT.SPL` was left in place. No `INSTALL` program is present on the disk. The modification was made only in a disposable clone.

## Native session

After launching `DESK` and opening Text from the Desktop, the campaign typed a synthetic sentence containing `plan`. Pressing `F3` opened the Edit menu, where `Thesaurus...` appeared below `Proof...`. Selecting Thesaurus opened a Lookup dialog with `Original word: plan` and grouped synonym lists:

- Nouns: `course, determination, purpose, resolution, resolve`
- Nouns: `expression, formula, methodology, procedure, recipe, scheme, system, theorem`
- Nouns: `ambition, bent, design, goal, intent, intention, meaning, objective, purpose`

The dialog provides `Lookup`, `Prev`, `Substitute`, and `Cancel` controls. Selecting `expression` and pressing `Substitute` closed the dialog and replaced `plan` with `expression` in the Text document. The edited Text document was not saved or reopened.

## Working screens

The figures show the Thesaurus Lookup dialog over a synthetic Text sentence and the Text window after synonym substitution. The host Text interface belongs to DeskMate.

## Limitations

- No vendor installer exists; the qualified state is a manual copy of three resources that replaced a host stub.
- Only one word was looked up; one synonym was substituted and nothing was saved.
- The release number and publisher notice are not printed on the inspected files.
- `DICT.SYN`, `THES.RES`, and the host `DICT.SPL` formats were not analysed.
- Other Text paths and cross-word inflections were not tested.

## Research opportunities

- Examine `DICT.SYN` and `THES.RES` and compare their data layout with the host spelling dictionary `DICT.SPL`.
- Compare the companion's 18,718-byte `DMTHES.RES` with the host 1,704-byte stub and the alternate 03.05 Thesaurus distribution.
- Test lookup on inflected words, multiple synonyms, and the `Lookup` and `Prev` controls.
- Establish the original publisher and release from the private manual or packaging.

## Sources

- Private TVDog mirror, `deskmate/thes.zip` and `thesman.zip`.
- Native DeskMate Text Edit Thesaurus lookup and substitution, observed in the campaign session recorded in [application library 004 evidence](../evidence/application-library-004/README.md) and the [registry](application-library-registry.json).
- [Ecosystem catalog](README.md) and [catalog entry](catalog.json) for the Thesaurus Companion.
