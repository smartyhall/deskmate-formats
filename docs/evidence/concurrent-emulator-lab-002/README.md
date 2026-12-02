# Concurrent emulator laboratory 002: corrections evidence

Sanitized receipts for the review corrections to
[qualification 001](../../research/concurrent-emulator-laboratory-001.md), described
in [report 002](../../research/concurrent-emulator-laboratory-002.md). Private
registry contents, machine directories, tokens and raw captures stay outside Git.

- [qualification-receipts.json](qualification-receipts.json) — the eight findings with
  their correction, the portable test counts, the negative controls, and the native
  confirmation of the corrected lifecycle.

What the native receipts show, and what they do not:

- the first launch in the bounded run **timed out during readiness and left the
  emulator running**, exactly the case the review identified. The registry recorded it
  `uncertain` with its process identity, retained all six leases, counted it toward
  capacity, and refused release. A wrong-campaign shutdown was refused and the
  emulator was still reachable afterwards. It was released only after its process
  verdict was `not-found`, and the release record says `attested: false` — verified,
  not asserted.
- the second launch used the ticketed path and succeeded, was held at 0 ms, advanced
  4000 ms, produced a frame, was shut down and released.

What this evidence does **not** establish:

- concurrency of the corrected build. It was one instance at a time; the
  three-instance evidence remains report 001 at `0b0eb7e`, and 001 is not
  retroactively attributed to the corrected implementation.
- pointer input or bidirectional serial. Both cells remain unqualified.
- capacity. Not re-measured here.
- any security boundary between processes sharing one Windows account.
