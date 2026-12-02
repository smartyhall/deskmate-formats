# Concurrent emulator laboratory 003: hosted-integration evidence

Sanitized receipts for the hosted-integration corrections described in
[report 003](../../research/concurrent-emulator-laboratory-003.md). Private paths,
process identities, tokens and registry contents stay outside Git.

- [qualification-receipts.json](qualification-receipts.json) — the failing legs, the
  three dispositions, the focused reproduction counts and the preserved unqualified
  cells.

What these receipts show:

- both Ubuntu mutation-control failures were fixture-permission defects, and the
  corrected fixture reaches the malformed-content rejection while the strict guard is
  still demonstrated on POSIX;
- the Windows `delayed-ack` failure is in Supervisor child-exit observation: the
  affected sources are byte-identical to the reviewed base, and the local trace shows a
  reaped child (`returncode 0`) observed as `alive`;
- the CodeQL wildcard values were the negative test fixtures, and the production sink
  now binds literal loopback addresses only;
- a nonzero launcher exit without a readable spawn receipt is no longer a releasable
  `failed`: the launcher publishes its own pre-spawn refusal for the attempt, and only
  that positive, attempt-matched record can release a reservation;
- that refusal is published only by the invocation that spent the attempt's one-shot
  ticket and only when the record names no process at all, so a replayed command cannot
  replace the record of a launch that happened and an invalid PID is not an absence.

What they do **not** establish: host concurrency of the corrected build, capacity,
pointer input, bidirectional serial, or any security boundary between processes sharing
one Windows account.
