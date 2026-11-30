# Print Companion field maps on RSX OEM DeskMate 03.04.04

November 29, 2026. Campaign `fr05-print-companion-field-maps` extended the
[2026-11-23 Print Companion survey](print-companion-20261123.md) with three
controlled single-variable native trials and a bounded reader. The trials
settled the text representation of Greeting Cards and Notices and the
structure of the Personal Letters string table. Name Tag body storage remains
undemonstrated. [Format notes](../reference/deskmate-print-companion-formats.md)
[Evidence receipt](../evidence/print-companion-field-maps-20261129.json)

## Method

Each trial used a fresh copy of the sealed 2026-11-23 machine directory, a
visible 86Box 7.0 automation build, and the authenticated loopback socket
only. No host input, host printer or second campaign guest was involved. The
editors reload the last document on entry, so each trial started from the
committed synthetic document and changed one text field before saving under
the same description. The stopped disk image was read with the private FAT16
extractor; every file below was extracted once, after the emulator exited.

| ID | Document | Single changed variable | Result |
| --- | --- | --- | --- |
| P11 | Greeting Card **LAB MOON** | inside text `FROM THE LAB` → `FROM THE LAB PLUS` | File 242 → 247 bytes. Only the little-endian word at `0x6B` and the tail moved: the inside length at `0xD8` became 18 and the inside string grew. |
| P12 | Greeting Card **LAB MOON** | front text `HELLO MOON` → `HELLO MOOBEAMN` (the caret landed inside the word) | File 242 → 246 bytes. Only `0x6B` (front length 11 → 15) and the front string changed; the inside length stayed 13. |
| P16 | Notice **MOON LAB NOTICE** | added a third line `BRING HELMETS` | File 127 → 141 bytes. Everything before the old terminator is byte-identical; the body simply extends with `0D` and the new text plus `00`. No length word exists. |

P12's content is not the planned `HELLO MOONBEAM`: the click placed the caret
after `HELLO MOO`, and `End` did not move it to the line end. The trial is
still single-variable — only the front string and its length word changed —
and it is published with its actual bytes rather than relabelled.

### Operational observations

- Entering a branch reloads the last document for that branch, so the trial
  document was already displayed and no Open-picker selection was needed.
- A single click selects a menu item but does not always activate it; two
  further sessions stalled after a menu click, with emulated time advancing
  while the framebuffer stopped changing. Those sessions were discarded and
  the machine image restored from the sealed copy. The published trials used
  keyboard menu selection (`F2`, four cursor-downs, Enter) that reached
  **Save as** reliably.
- **Save as** with the existing description writes the edited document and
  also creates a second `W…` file with identical bytes (observed once, as
  `W0415031.CRD`). Only the edited original is published.
- The emulated session reached 9:58 pm wall time in the guest clock; no
  printer job was started and the LPT sink remained untouched.

## Greeting Cards

The two panes are separate 84-byte style blocks with the same shape; the
second block begins exactly where the first one plus the front length word and
a 23-byte zero gap ends. Each pane's string length, including its terminator,
is stored as a little-endian word far from the string itself: the front length
at `0x6B`, the inside length immediately before the pooled strings at `0xD8`.
The two strings are stored front first, then inside, each NUL-terminated.

P11 and P12 confirm the rule in both directions: changing either string moves
only its own length word, leaves the other word untouched, and appends or
removes exactly the difference at the end of the file. The 23-byte gap stayed
zero at 15-character front text, so it is not an inline text buffer within the
measured range.

## Notices

The body is one NUL-terminated string with `0D` between visual lines and no
length field. P16 appends a line without touching any other byte, which also
means a reader cannot recover the line count except by counting separators.

The illustrated control already showed a 112-byte span inserted before the
text with its little-endian length at `0x67`. The plain and illustrated
documents together satisfy `text offset = 0x6B + value at 0x67`, but the
campaign did not perform the planned second-graphic P19 trial, so this remains
a two-specimen consistency check rather than a controlled confirmation. The
six bytes previously described as trailing are inside the declared 112-byte
span: 106 bytes parsed by the shared graphics reader plus six unparsed bytes.

## Personal Letters

The letter stores four counted strings in the order date, salutation, body and
closing, with four little-endian length words at `0x6A`, `0x6C`, `0x6E` and
`0x70`. The values 17, 15, 25 and 11 equal each string's length including its
terminator, and the four strings then consume the rest of the file except two
zero bytes. The words at `0x72` and `0x74` are 1 and 1 in the only measured
specimen. No letter trial was run, so the four-word table is supported by
arithmetic agreement with the strings rather than by a controlled change.

## Name Tags

The saved tag contains the description and the face name at `0x31`, and no
typed text at all. The 2026-11-23 cold control already showed the same blank
body after explicit Open, so this campaign treats the body as unwritten by the
save path for this profile. The reader exposes the description, the face name
and an explicit unsupported marker; it does not guess a body encoding. P17 was
not run.

## What is shared

- The 23-byte description prefix is common to all four types.
- Every recovered string is single-byte `cp437` and NUL-terminated.
- Cards and Notices share one 84-byte leading block: the two committed
  documents are byte-identical from `0x17` to `0x6A` despite different
  description lengths. The Notices body begins where that block ends.
- A face name and a point-size/width pair appear in the style region of Cards,
  Notices and Personal Letters; the Name Tag region holds the face name but a
  different layout.
- Length-counted strings occur only in Cards (two words) and Personal Letters
  (four-word table). Notices have none.
- The embedded graphics form documented for Notices is not shared with Cards,
  Personal Letters or Name Tags in any measured specimen.

## Reader rejection review

Mutation probes against the committed specimens found two cases where the
first reader silently reinterpreted a document instead of refusing it. Both are
now rejected and covered by regressions in
`tests/portable/test_print_companion.py`.

| Input | Previous behaviour | Correction |
| --- | --- | --- |
| Notice with a nonzero graphics length below the 106-byte measured form | Accepted; the declared span was skipped and the body lost leading characters (span 1 turned `MOON LAB…` into `OON LAB…`) | A nonzero span shorter than the measured form is refused as unsupported |
| `0D` inside a Card pane string, Letter date or Name Tag face name | Accepted and rendered as a line break, although only the Notice body uses that separator | Only the Notice body permits `0D`; every other measured string refuses it |

Everything else probed was already refused: a Card read as a Notice and the
reverse, a Letter read as a Notice, an illustrated Notice read as a Card,
trailing bytes after a Notice body, `0A` in a Notice body, empty input and a
description-only file.

## Limits

- One controlled change per document type, except Notices' two specimens and
  Cards' two panes; the rest of the planned matrix (P13–P15, P17–P19) was not
  executed.
- Page geometry, point sizes and the four leading words at `0x17` were not
  varied, so their meanings remain names for observed constants.
- The reader accepts only the measured shapes and rejects everything else; it
  is an inspector, not a general container parser, and it has no writer.
- No physical printing, Stationery semantics or cross-version comparison.
