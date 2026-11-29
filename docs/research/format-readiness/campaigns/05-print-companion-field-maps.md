# FR-05: Print Companion document-type field maps

Status: **executed 2026-11-29** on branch `freebuff/format-fr05-print-companion-field-maps`.
Results: [field-map report](../../print-companion-field-maps-20261129.md).

Matrix campaign: `fr05-print-companion-field-maps`. Readiness row:
`print-companion.documents.rsx-030404`.

## Objective and scope

Turn the leading-layout observations for `CRD`, `PER`, `NOT` and `NTG` into
field maps for one document type at a time, using single-variable native
changes. Deliver a bounded reader for the mapped types and a written statement
of the unresolved regions.

Out of scope: printer-stream recovery, Stationery semantics, a writer, and the
Graphics Manager FIG path (already covered by the Draw reader).

## Existing evidence

- [Print Companion observations](../../../reference/deskmate-print-companion-formats.md):
  description at 0, face name locations, length-prefixed strings, one
  illustrated Notices control with a 106-byte parseable form, and the unverified
  six bytes after it.
- [Native five-part survey](../../print-companion-20261123.md): menus,
  save/open procedures, cold reopen results and the Name Tag discrepancy.
- Committed fixtures: `tests/fixtures/application-generated/print-companion/`.
- Evidence receipt: `docs/evidence/print-companion-20261123.json`.

## Unresolved questions

1. Which bytes hold the description length and where does the description end?
2. Are the string lengths inclusive of the terminator for every type?
3. Which field precedes which for Personal Letters versus Notices?
4. Is the graphics block always preceded by a length at `0x67`, and what are
   the six trailing bytes?
5. Why did the Name Tag body read blank after explicit Open while the
   description persisted?
6. Does changing only one line count or one string length move the following
   strings predictably?

## Required environment and media

- Pinned 86Box build with the RSX OEM 03.04.04 installation.
- A disposable clone; the original Print Companion tree is read-only.
- No printer is required for the field maps; printing is a separate question.

## Private evidence locators

The preserved application directories and the original FAT16 tree are private;
public hashes are in the evidence receipt and manifest.

## Controlled specimen matrix

| ID | Branch | Changed variable |
| --- | --- | --- |
| P10 | all four | Save and cold reopen the published synthetic document unchanged |
| P11 | Greeting Card | Change only the inside text to a different length |
| P12 | Greeting Card | Change only the front text |
| P13 | Personal Letter | Change only the salutation |
| P14 | Personal Letter | Change only the closing |
| P15 | Notice | Change only the second line |
| P16 | Notice | Add one more line |
| P17 | Name Tag | Re-enter two lines and save over the same description |
| P18 | Notice | Add one graphic and stop at the same primitive |
| P19 | Notice | Add a second graphic |

Each starts from a fresh clone so length fields are independent.

## Native interaction procedures

Per branch, established:

- Desktop → Print Companion → five-icon navigator.
- Greeting Cards: front pane and inside pane; click the first inside line and
  wait for focus before typing.
- Notices: F3 editing; F4 Illustration and Stationery; F2 Save as, then Open.
- Personal Letters: salutation then first body line; F2 Save as and Open.
- Name Tags: type two lines; F2 Save as and Open.
- F2 → Save as asks for a description; the application chooses the `W…`
  basename.

Capture each dialog label before use. Do not infer a new keystroke from another
branch.

## Expected evidence artifacts

- One exact document per trial for each extension.
- Framebuffer capture of the saved and reopened state.
- A field table per type: offset, length, encoding, evidence.
- The extracted graphics block for P18/P19, compared with the Draw reader.

## Binary comparison strategy

1. Start from P10 and confirm the published bytes.
2. Diff P11–P16 to isolate the string region and its length words.
3. For P16 compare the insertion point and everything after it.
4. For P17 test whether the earlier blank body was a read-path problem or a
   write-path problem.
5. For P18/P19 compare only the graphics region and the bytes after it.

## Static analysis targets

None required. If the Name Tag reopen anomaly persists, a bounded string search
of the Name Tag module for its document-type token is the only suggested static
step.

## Native utilities

None applicable.

## Portable implementation and test goals

- A bounded reader per mapped type that exposes description, face name, fields
  and optional graphics span; unknown regions preserved.
- Tests on committed native documents and on deliberately truncated copies
  (which must be rejected, not repaired).
- No Workbench integration until at least two types are stable.

## Success criteria

- At least three of CRD, PER, NOT and NTG have complete field maps.
- The graphics-block length rule is confirmed or refuted.
- The Name Tag reopen behaviour is explained or explicitly left open.

## Negative controls

- P10 unchanged save and reopen.
- A Save as cancelled before writing.
- Reopening a document and exiting without edit, checking byte identity.
- A truncated copy of a committed file rejected by the reader.

## Failure and stopping conditions

Stop on: an unexplained body loss such as the Name Tag case; a save that writes
a different basename unexpectedly; or a document that cannot be reopened. Do
not overwrite the only copy of a trial.

## Publication and licensing

Application-created synthetic documents are eligible under the standing
synthetic grant; the four `W…` fixture files are already published. Commercial
media and installed modules remain private.

## Resource ownership and isolation

One exclusive RSX guest. Offline diffs and the reader work may proceed in a
separate worktree. Do not run another native campaign on the same guest.

## Executed trials and outcome

| ID | Executed | Result |
| --- | --- | --- |
| P11 | yes | The inside length word at `0xD8` is the inside string length including its NUL; only it and the tail changed. |
| P12 | yes | The front length word at `0x6B` is the front string length including its NUL. The caret landed inside the word, so the front text is `HELLO MOOBEAMN`; published as recorded. |
| P13–P15 | no | Not executed. |
| P16 | yes | The Notice body has no length word; a third line appends `0D` plus text and the file otherwise stays byte-identical. |
| P17 | no | Not executed; the Name Tag save path still wrote no body text in every measured specimen. |
| P18, P19 | no | Not executed; the graphics span rule remains a two-specimen consistency check. |

The bounded reader is `src/deskmate_formats/print_companion.py` with
`tests/portable/test_print_companion.py`; the three new fixtures are committed
and listed in the fixture manifest. Workbench integration is not warranted yet:
read support is bounded and there is no writer.

## Deliverables

1. Native report with per-type field tables and exact hashes.
2. Committed fixtures for new trials.
3. Bounded reader and tests.
4. A note on whether Print Companion warrants Workbench integration.
