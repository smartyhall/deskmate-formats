# Concurrent emulator laboratory 004: operational adoption evidence

Sanitized receipts for the adoption and native requalification described in
[report 004](../../research/concurrent-emulator-laboratory-004.md). Private paths,
process identities, controller tokens and registry contents stay outside Git.

- [operational-receipts.json](operational-receipts.json) — the Phase A inventory,
  the static and native Phase B results, the demonstrated defects, the Phase C
  concurrency and pointer measurements, and the deferred items.

What these receipts show:

- the corrected infrastructure can be adopted without disturbing an active
  campaign: every reservation used disposable machine copies and its own ports, and
  no other campaign's machine, token, evidence directory or port was touched;
- the static lifecycle (registry, campaign, controller, reservation, observation,
  release) and four cross-campaign refusals behave as documented, including a
  second independent campaign using the installed entry point;
- a single native instance launched through the *default* registry — the path that
  used to fail — reaches `ready`, is held at 0 ms, advances an exact 4 000 ms,
  creates a guest file that is found in the stopped image, shuts down with a
  `not-found` verdict and releases cleanly;
- three instances from two controller processes ran together with exact,
  independent clocks, distinct post-command frames and distinct stopped images, and
  one campaign released its 12 resources while the other was still running;
- pointer motion and a button transition were accepted by a mouse-ready guest and
  confirmed by that guest's own driver oracle;
- both demonstrated defects were reproduced before correction, and the readiness
  defect was observed natively with emulators that were running while their launch
  was recorded as failed;
- no release in this campaign used an operator attestation. An `uncertain` instance
  keeps its reservation, and the receipts describe the attestation mechanism without
  authorising it: authority to attest stays with the operator.

One value is recorded with its unit unresolved rather than converted: the Phase A
free-physical figure of `2609892` was first published as bytes, which would be 2.5 MiB
and contradicts the report. It is preserved unchanged, with both readings and the
reason the original measurement could not be recovered, and no capacity claim uses it
(report 004 §2.6.1 and §12.2).

What they do **not** establish: bidirectional serial between two stations, the
`Pointer` wrapper's menu and click recipes, capacity for the corrected build,
adoption of a running emulator, or any security boundary between processes sharing
one Windows account. The baseline resealing is a proposal; no sealed baseline was
modified.
