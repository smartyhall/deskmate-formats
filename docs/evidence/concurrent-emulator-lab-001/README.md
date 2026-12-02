# Concurrent emulator laboratory qualification evidence

Sanitized receipts for [Concurrent Emulator Laboratory Qualification 001](../../research/concurrent-emulator-laboratory-001.md).
The private registry, machine directories, evidence destinations, token files and raw
captures stay outside Git; this directory holds what is independently checkable
without them.

- [qualification-receipts.json](qualification-receipts.json) — portable test counts,
  the two defective-implementation comparisons, the native three-instance run
  (emulated-time deltas, framebuffer digests, guest-file digests, verified shutdown and
  release), five refused ownership-isolation attempts, the interruption and recovery
  observation, capacity samples, the recommended limit and the limitations.

What a reader can check without the laboratory:

- the emulated-time deltas are the values the emulator reported, and each equals the
  delta the controller requested;
- the three framebuffer digests differ, so three distinct screens were rendered;
- each guest marker is present in its own stopped image and each image has its own
  SHA-256, so the three guests cannot be confused with one another;
- every isolation refusal names the specific contract that refused it rather than a
  generic failure.

What this evidence does **not** establish:

- that a bidirectional serial session between Controller A's two stations took place —
  it did not;
- that pointer input works under concurrency on this host — it was not exercised;
- any performance or optimization claim: the capacity numbers are one host at one
  time, and an instance count is not a load measurement because a launched instance is
  held at 0 ms until it is released.
