# Telecommunications 003 — procedure (not executed)

A narrow procedure for the next campaign, written from what Telecommunications 002
left unresolved. Nothing here has been run: this document is the plan the next
campaign is authorized to attempt, and every objective must be recorded as passed,
failed or not reached against its own evidence.

Read the [Telecom 002 report](deskmate-telecom-002.md) first. Its result stands as
it is: two native terminals demonstrably displayed each other's text, Layer A
carried payloads both ways, and the native file transfer did **not** complete.

## Scope

In scope: one DeskMate 3.05 / MS-DOS 5.00 pair on one host, virtual modem, one
caller and one answerer, and the application's own transfer surface.

Out of scope for this campaign:

- any modern protocol peer, host-side XMODEM/ASCII implementation, or synthetic
  "modem" that speaks a file-transfer protocol;
- any claim of cross-version or cross-edition interoperability (Telecom 002
  executed no cell of that matrix);
- any change to the Layer A result or to the leading-byte question, which are
  separate from the native transfer path.

## The two qualifications, kept apart

**Connection qualification** answers: did the two guests reach an application-level
session in which each terminal sees the other? Telecommunications 002 already
demonstrated this, so 003 objective 1 is a reproduction gate, not new ground.

**Transfer qualification** answers: did a file leave one application and arrive at
the other, byte-identifiably, over that connection? This has never been
demonstrated. A transfer cannot be called qualified because a dial or a carrier
appeared, and a connection cannot be called qualified by bytes that a transfer
moved.

Each qualification has its own receipt and its own gate. Failure of the second
does not invalidate the first; success of the first does not imply the second.

## Station preparation

Follow the [runbook](deskmate-telecom-runbook.md) sections 1–3 unchanged: the
pinned images, the 86Box machine directories, `MDIAG` resident, `--seed` values
recorded, one campaign receipt directory, and evidence kept outside Git. Start
each run from a copied image so a failed attempt leaves the previous state intact.

## Objectives

1. **Reproduce the bidirectional native terminal connection.** Both lists
   selected with no modal dialog open, `Ctrl+E` to B then to A, `RING` and
   `CONNECT 300`, both applications showing **On Line**, one distinct marker typed
   at each end, and a framebuffer capture of each terminal after both markers.
   Gate: the 002 result reproduces. If it does not, stop and report the
   difference; do not proceed to a transfer on an unverified session.

2. **Establish and positively verify Autolog list focus on both stations.** Before
   any `Ctrl+E`, capture each list with its selection visible, and use the relay's
   pointer control (`{"action": "click"}`) to put focus on the list itself rather
   than on a dialog. Gate: the receipt records the focus step per station and the
   capture shows the list selected. This objective exists because 002 could not
   distinguish "list had focus" from "list did not".

3. **Observe a completed dial and carrier connection.** Journal the dial string,
   `RING`, `CONNECT 300` and the `connection` event, with the byte counts on each
   side of the modem. Gate: `dial_events >= 1` and `connection_events >= 1` in the
   receipt, plus both screens showing **On Line**.

4. **Initiate a transfer with a fresh destination filename.** Choose a name that
   does not exist in the destination directory so the application cannot raise
   `OVERWRITE`, and create the row through the dialog with the pointer. Gate: the
   row is visible in the list, the destination name is new, and the source file's
   length and SHA-256 are recorded before the attempt.

5. **Capture the first actual protocol exchange.** Start the wire capture before
   the transfer row executes and keep the first N bytes of both directions. Gate:
   a capture exists that begins before the first application byte and contains at
   least one complete exchange in each direction.

6. **Identify framing, checksum or CRC, block size, acknowledgments, termination
   and padding from that wire evidence.** Derive each property from bytes, not
   from the dialog's radio labels. In particular, settle whether the `A` field in
   `\"file\",S|R,A,<timeout> seconds` selects a protocol at all: it stayed `A` in
   every 002 row, including rows created with `Xmodem` visibly selected, so it is
   currently unresolved and must not be assumed to mean ASCII. Gate: each property
   either has a byte-level derivation or is recorded as unresolved with the
   capture that failed to settle it.

7. **Independently extract and compare the resulting destination bytes.** Stop
   the receiving station, extract the destination file read-only from its image,
   and compare it with the source. Gate: `verified_transfer: true` only when the
   comparison is exact; otherwise record lengths, the first difference offset and
   the padding or truncation counts, and report the transfer as incomplete.

8. **Record the campaign either way.** A failed transfer is a result when its
   receipt shows where it failed. Publish the same evidence shape as
   [`telecom-002-activity.json`](../evidence/telecom-002-activity.json), including
   dial and connection counts, wire counts, payload and transmitted lengths, and
   the destination identity.

## Sequencing that reduces variables

Do not combine every variable in one Autolog script. Prefer:

1. Establish and verify the connection (objectives 1–3) with the shortest possible
   rows, then *keep that connected session* and initiate the transfer from it,
   rather than re-dialing inside the same script.
2. Confirm list focus and row execution with a row whose effect is visible on
   screen before adding the transfer row.
3. Change one property at a time: a first attempt with the application's default
   direction and protocol, a second only if the first is understood well enough to
   justify a specific change.

If a connected session cannot be retained and the transfer must run inside the
dial script, say so in the report and treat the combined script as the variable it
is.

## Evidence to keep

Per attempt: the relay receipt (with `dial`, `connection` and byte counts), the
control-channel journal including any rejected or unverified instruction, the wire
capture, both terminal framebuffers, the destination extraction receipt, and the
stopped images. Keep raw captures and images outside Git; publish sanitized
identities and hashes.

## What this procedure does not authorize

It authorizes no modern peer, no cross-version claim, no reuse of the 002 result
as transfer evidence, and no new conclusion about the Layer A leading byte. It is
a plan, and this campaign ran neither an objective nor an experiment.

## Licensing

This procedure is documentation; it is released under the repository's
`GPL-3.0-or-later OR CC-BY-SA-4.0` terms like the other research notes, with the
SPDX header in its sidecar.
