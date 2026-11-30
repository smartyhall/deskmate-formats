# FR-04: Text structured controls and embedded graphics envelope

Status: **executed 2026-11-29** on
`freebuff/format-fr04-text-structured-controls`. Results and byte maps are in
[the FR-04 report](../../text-structured-controls-20261129.md). Fields, indent
records, the picture envelope and the H-GFX1 comparison are measured; headers,
footers, the Address Book field and To ASCII of fields or pictures remain open.

Matrix campaign: `fr04-text-structured-controls`. Readiness rows:
`text.030500`, `graphics.form-clipboard`, and hypothesis `H-TXT1` / `H-GFX1`.

## Objective and scope

Complete the measured map of the formatted Text stream where the project
currently stops: headers and footers, paragraph margins, dynamic fields,
picture display-column metadata, and control bytes inside picture payloads.
Produce an evidence-based reader extension and the specification needed for a
future writer.

Out of scope: implementing a Text writer, changing the To ASCII behaviour, and
any conversion between Text and HomeWord II or Q&A Write (that is a later
campaign built on this one).

## Existing evidence

- [Reference: Text format](../../../reference/tandy-text-format.md): documented
  enumerations for `0x01`–`0x1A`, the picture envelope, three margin bytes,
  field subtypes and header/footer markers.
- [Native Text corpus](../../text-native-20261117.md): T00–T11,
  exact hashes, the 22-byte prefix, body start at `0x16`, bold/underline runs,
  centering control, `20 1A` empty file, and the To ASCII control.
- [Graphics evidence](../../graphics-native-20261117.md): TP06 and
  the measured picture envelope.
- Committed fixtures: `tests/fixtures/application-generated/text/`.
- Source: `src/deskmate_formats/text.py`.

## Unresolved questions

1. What bytes introduce and terminate a header or footer, and how does the
   first-page exception differ?
2. Which three margin bytes correspond to first-line, left and right indent,
   and what ranges does the UI allow?
3. What is the exact date, page-number and Address Book field payload?
4. Does the picture metadata column change only the two column bytes?
5. Does the documented trailing length mirror the leading length exactly?
6. What happens when a picture payload contains `0x1A` or `0x02`?
7. Is the embedded payload the Draw inner form, or a converted form?
8. Does "To ASCII" discard or flatten each structured feature differently?

## Required environment and media

- Pinned 86Box build, DeskMate 3.05 installation, native Text corpus.
- A disposable guest holding the published T08 and TP06 sources.
- Address Book data file for the merge-field trial, containing only synthetic
  contacts.

## Private evidence locators

Native Text captures and the original 3.05 installation are private; public
hashes are in the Text report and fixture manifest.

## Controlled specimen matrix

| ID | Operation | Changed variable |
| --- | --- | --- |
| X10 | Reopen T08 and save unchanged | repeated save |
| X11 | Add a header with one line | header presence |
| X12 | Add a footer with one line | footer presence |
| X13 | Set the header first-page exception | exception flag |
| X14 | Indent one paragraph once | first-line indent |
| X15 | Indent the same paragraph twice | one value |
| X16 | Insert the current-date field | field subtype |
| X17 | Insert the page-number field | field subtype |
| X18 | Insert an Address Book name field | field subtype |
| X19 | Paste the same Draw picture at column 0 | picture presence |
| X20 | Move that picture to a later column | display column |
| X21 | Paste a picture whose payload contains `0x1A` | opaque byte |
| X22 | Apply To ASCII to X11 and to X19 | conversion |
| X23 | Print or preview X13 to observe first-page behaviour | rendering |

Each trial uses a new save target so prior files remain immutable.

## Native interaction procedures

Established: `DESK TEXT` launches an untitled editor; File → New opens another;
File → Save as accepts a basename and appends `.DOC`; the Open picker selects
the highlighted list entry; Text menu applies Bold, Underline and centering;
F2/F5 menu labels must be captured before a new control is used. The first
direct filename entry into the Open picker selected the highlighted entry
instead, so use the verified list selection.

All controls beyond those observed need a short qualification step: capture the
menu label, then perform one action, then inspect before continuing.

Measured during execution (2026-11-29), so the next campaign does not repeat it:

- Number the File menu from `New` as step 0 and count each separator as a step:
  `down:4` = `Save as...`, `down:11` = `To ASCII`. In the Layout menu
  `down:4` = `Page number`, `down:5` = `Today's date...`, `down:6` =
  `Add field...`. A menu reopens at its last activated item, so recount from the
  observed highlight instead of assuming `New`.
- Reliable save recipe: `F2`, wait, `down:4`, `enter`, type the basename,
  `enter`. One control per fresh editor session is more reliable than `File >
  New` chaining.
- Inside the header/footer pane the menu clamps its highlight but never
  activates an item; no header or footer bytes can be captured this way, and
  the guest pointer did not respond under `ps2` or `msserial`.
- `Add field...` reached its highlight but did not open; no Address Book field
  payload is measurable through keyboard input yet.

## Expected evidence artifacts

- One exact `.DOC` per trial with its hash and action log.
- A structured diff table naming the offset and span of every changed byte.
- For pictures, the extracted envelope and the inner payload as separate files.
- For fields, the exact payload bytes and the saved file's substitutability.

## Binary comparison strategy

1. X10 establishes the no-op baseline.
2. X11–X13 compare only the section-prefix region; separate `H`/`h` and
   `F`/`f` markers from the `0D 0D` separators.
3. X14–X15 compare only the three margin bytes and the envelope.
4. X16–X18 compare only the `05…06` span.
5. X19–X20 compare the picture envelope before and after the column change.
6. X21 walks the envelope with a length-bounded state machine; never split at
   the first `0x1A`.
7. Then compare the embedded payload byte-wise with the Draw inner form.

## Static analysis targets

Not required. If a controlled control cannot be produced through the UI, note
it rather than reverse-engineering the module. A bounded `TEXT` module string
search is optional and must not replace the native trial.

## Native utilities

`UnDesk` documents early Text conversion only and is excluded. No qualified
Text converter exists.

## Portable implementation and test goals

- Extend `text.py` only with controls supported by a committed trial.
- Add a reader diagnostic for each newly understood structure; preserve unknown
  spans.
- Tests for length-bounded picture traversal with embedded `0x1A`/`0x02`.
- No writer and no change to default extraction output unless a trial requires
  it.

## Success criteria

- A header, a footer and the first-page exception are byte-mapped.
- Margin bytes and their observed ranges are stated.
- All three field types have exact payloads.
- The picture column change is isolated and the trailing length rule is
  established.
- The embedded payload relationship to the Draw inner form is either confirmed
  or refuted with a byte comparison.

## Negative controls

- X10 unchanged save.
- A paragraph edit with no formatting change, to separate edit writes from
  formatting writes.
- X22 conversion of a plain file with no structure.
- An offline re-parse of every source before and after.

## Failure and stopping conditions

Stop on: a file dialog that activates the wrong entry; a corrupted paste; a
save whose visible content differs from the intended trial; or an unexplained
change outside the Text file. Do not retry a corrupted input; preserve and
report it.

Do not attempt a writer in this campaign even if the maps are complete.

## Publication and licensing

Native synthetic `.DOC` files are eligible under the standing synthetic grant.
Draw pictures pasted into them remain project-created synthetic content.
Private corpus and commercial media stay private.

## Resource ownership and isolation

One exclusive guest and one socket. The offline diff and reader work can run in
parallel in a separate worktree. Do not share the guest with FR-01 or FR-02.

## Deliverables

1. Native report with X10–X22 byte maps and the picture payload comparison.
2. Exact fixtures for each accepted trial.
3. Reader extension and tests with explicit unknowns retained.
4. A short statement of what a future Text writer requires, and what remains
   unsafe to generate.
