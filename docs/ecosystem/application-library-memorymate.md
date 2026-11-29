# MemoryMate 1.0 for DeskMate

MemoryMate is a free-form note, address, and phone index for DeskMate. It is a
native module on the host runtime with its own data files, and it is the only
package in campaign `application-library-002` that needed a DOS configuration
change before it would start. Its vendor installer ran far enough to be
inspected and failed at its file copy, so the working installation is a manual
copy. The media identity, artifact hashes, and record counts are recorded in the
[campaign receipts](../evidence/application-library-002/qualification-receipts.json)
as `receipt.memorymate.100`.

## Identity

| Item | Value |
| --- | --- |
| Product | MemoryMate for DeskMate |
| Observed release | 1.0 |
| Private archive | `Memorymate-for-DeskMate/MEMODM.zip` |
| Archive SHA-256 | `ef1dc170a04479f60db43fc3dd89fd21b3cf160c2face5b0213544191d75228b` (349,362 bytes) |
| Working media | `memorymate-disk1.img`, one 720 KiB FAT12 image, 34 members |
| Media SHA-256 | `2ca3aa05e7e9cfc8b179797fb78dc10157e7ac61718cab6980fbea635efa3264` (volume label `MEMORYMATE`, reproducible from the archive) |
| Architecture | Native DeskMate application module with data files |
| Destination | `C:\MEMO` |
| Launcher | `MEMODM` from the program directory |
| Baseline | `applib-002-memorymate-20261128` (private) |
| Stopped disk SHA-256 | `57ef6bf72cebf6c4cd36172c98f00c6c874018fd826a2696d4ab74d1d1cdf2f8` |
| Qualification | Manual-copy installation, native launch, one verified synthetic record, verified cold reopen and search |

## Installation

The DOS installer, `MINSTALL`, was reached and driven through its prompts. It
announced the configuration it wanted and then copied no files, reporting
`Required parameter missing` and `File cannot be copied onto itself` in
succession. The prompts, the two messages, and the empty destination directory
are recorded as the installer outcome; nothing in the vendor procedure was
skipped to produce them.

The working floppy image was mounted writable for that attempt and its bytes
changed; the build-time hash above is the media identity of record, and
rebuilding the image from `MEMODM.zip` with the same label and geometry
reproduces it exactly. The mutated working copy hashes to
`b117618bee118c12ed4924be670c435860920588c44d86a492d92fadd809e2fa`, and both
values are recorded rather than one being presented as the other.

The program files were then copied from the working media into `C:\MEMO` and
launched from there. As with the other manual copies in this campaign, the copy
is recorded as a manual installation and not as a completed vendor-installer
qualification.

## Configuration requirement

MemoryMate printed `FILES=20` as its requirement and refused to start while the
campaign host's `CONFIG.SYS` still held the baseline value of `FILES=10`. With
`FILES=20` in place the application started normally. The change was made in
the disposable clone only; the sealed host and the other baselines keep their
baseline configuration. Treat `FILES=20` as an observed requirement of this
package on this profile, not as a recommendation for other applications.

## Native workflow

One synthetic record was stored and one search term was used to find it again.
An earlier draft of this page said two notes were stored; the retained evidence
does not support that, and the correction is recorded here rather than by
rewriting the history of the session.

| Observation | Value |
| --- | --- |
| Keyword file | `C:\MEMO\MEMODATA.KEY`, 3,118 bytes, SHA-256 `7d04e56492c2fe70342f0329861d06c79f5b20eaedb6a370da8e87e744d6cfd7` |
| Record data | `C:\MEMO\MEMODATA.XXT`, 25,292 bytes, SHA-256 `024ed0dea37a5029538f5b7bb103ea605c0540de7cd2e5af49b3e4ca9cf208a` |
| Extracted text | `SYNTHETIC NOTE ONE  keyword QUILLFEATHER` at offset `0x10ED`; the same text appears again at `0x622D`, which the campaign treats as a second copy of one card rather than as two records |
| Cold reopen | Application relaunched after a hard reset and read the same data files |
| Search | `F4` Search → `Ctrl+F` → `QUILLFEATHER` returned `Record 1 of 1 Found` |

The record file was extracted from the stopped image and inspected, so the
stored text is verified independently of the search screen that reports it. The
index and data files stay private; only their identities and the synthetic
search term are published. The data file also carries the vendor's packaged
tutorial and sample cards, which predate the campaign and are not counted as
synthetic records. The same synthetic text at offsets `0x10ED` and `0x622D` is
a property of this record file's layout; it does not establish how many
physical records the file holds, and the campaign did not enumerate the total.

Three counts are worth keeping apart, because a search result answers only the
second of them:

| Count | Value | Basis |
| --- | --- | --- |
| Records in the database | The vendor's own tutorial and sample cards, plus one synthetic card | The data file carries the packaged sample set; its total was not enumerated |
| Records matching `QUILLFEATHER` | 1 | `Record 1 of 1 Found` after a cold restart (capture 023) |
| Independently verified synthetic text | 1 | The extracted bytes contain one synthetic card, whose text appears twice in the file at offsets `0x10ED` and `0x622D` |

A second card was attempted, but the attempt never reached the application:
the text was typed at the DOS prompt, which answered `Bad command or file name`
(capture 017). No second synthetic record exists, and the term `MARIGOLD` from
that attempt has no stored counterpart. The campaign did not claim a second
search match, and none is recorded.

## Limitations

- No vendor installer completed; the installation is a manual file copy.
- One synthetic record is verified. A second record would say more about page
  layout and index behaviour than this single-card session can.
- Printing and label functions were not attempted.

## Research opportunities

- Compare `MEMODATA.XXT` page structure with the DeskMate Address Book and
  Home Organizer records once that package is qualified.
- Test whether the index tolerates records written by an earlier release of the
  same application.

## Sources

- Private TVDog mirror, `Memorymate-for-DeskMate/MEMODM.zip`, SHA-256 as
  recorded above.
- MemoryMate installer prompts, start-up failure at `FILES=10`, and search
  result, observed in the guest in the campaign session recorded in
  [application library 002 evidence](../evidence/application-library-002/README.md).
