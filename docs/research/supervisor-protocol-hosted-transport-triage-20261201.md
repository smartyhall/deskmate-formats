# Hosted Supervisor protocol transport failure — triage

Date: 2026-12-01
Observed from: `freebuff/supervisor-reliability-004-marker-availability`, PR #263
Relationship to that campaign: **none established**. This is a separate failure seen in the
same hosted job matrix; it is preserved and scoped here, not corrected there.
Status: reliability investigation **candidate**; no code, test, timeout or retry changed

## 1. The failure, exactly

| Field | Value |
| --- | --- |
| Workflow run | `46598554008` (Portable tests and packaging) |
| Job | `142473778167`, `windows-latest / Python 3.13` |
| Step | Portable tests only (no lab fixtures): `python -m unittest discover -s tests/portable -v` |
| Head | `109e8fae073f76a526bd8a7fabc56b43a5354c97` |
| Test | `test_supervisor_protocol.AppServerTests.test_approval_requires_exact_session_association_and_identity` |
| Sub-tests | `mode='string-approval'` and `mode='file-approval'` (both errored) |
| Totals | `Ran 2226 tests in 655.525s`, `FAILED (errors=2, skipped=33)` |
| Log timestamp | `2026-12-01T07:40:12Z` |
| Exception | `deskmate_formats.supervisor.protocol.TransportError: app-server stdout closed` |

The two sub-test tracebacks are identical apart from the mode label. Reproduced verbatim
from the hosted log with the runner checkout root replaced by `<runner-root>` (the only
alteration; the repository audit refuses host paths in repository content):

```text
ERROR: test_approval_requires_exact_session_association_and_identity (test_supervisor_protocol.AppServerTests.test_approval_requires_exact_session_association_and_identity) (mode='string-approval')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "<runner-root>\tests\portable\test_supervisor_protocol.py", line 66, in test_approval_requires_exact_session_association_and_identity
    client.request("thread/start", {})
  File "<runner-root>\src\deskmate_formats\supervisor\protocol.py", line 286, in request
    return self._request(method, params, before_send)
  File "<runner-root>\src\deskmate_formats\supervisor\protocol.py", line 294, in _request
    return self._exchange(method, params, before_send)
  File "<runner-root>\src\deskmate_formats\supervisor\protocol.py", line 310, in _exchange
    message = self._receive(deadline)
  File "<runner-root>\src\deskmate_formats\supervisor\protocol.py", line 270, in _receive
    raise self._fail("app-server stdout closed")
deskmate_formats.supervisor.protocol.TransportError: app-server stdout closed
```

## 2. The affected code is unchanged by this campaign

Identical blob hashes at the campaign base `164200047c5a09fde0385866e9ac695093f603c7`
and at head `f8ef156dad3bf79b14c3e4de7e6949bc9a23f6a9`:

| Path | Blob at base and at head |
| --- | --- |
| `tests/portable/test_supervisor_protocol.py` | `161218dcdd95350e0d911c3158865ce11c796662` |
| `src/deskmate_formats/supervisor/protocol.py` | `9a6ae017d263704f97d8597c93e59380ed0c5095` |
| `src/deskmate_formats/supervisor/process_control.py` | `20de4d303e83dfadf82018cb746f0b58e79ea9cf` |
| `src/deskmate_formats/supervisor/job_object.py` | `544224820d004543b90d5ad6d2ee33161011ca1b` |
| `src/deskmate_formats/observer/codex_cli.py` | `e9acc60a623cd2f836919c7c583762a859a944be` |

Two stronger statements:

* `git diff --name-only 1642000...HEAD -- src` is empty. The campaign changes no production
  module at all, so no dependency of the transport can have moved either.
* At every head of this campaign, including the one that failed, the complete diff consists
  only of the campaign record, its usage-receipt and sidecar files, the usage ledger and
  `tests/portable/test_supervisor_process_tree.py`. The protocol test and the transport are
  not among them, and the later review-correction and observation rounds add documentation
  only.

The code that failed was last changed long before this campaign: the protocol test in
`1a428df` (2026-11-06, the offline app-server foundation, PR #59) and `protocol.py` in
`77f1dca` (2026-11-16, manually authorized Git task dispatch).

## 3. What the log shows, and what it cannot

**Shown.** `_receive()` raises this exact message at one place: the frame queue yields the
end-of-file sentinel, i.e. the child's stdout reached EOF. The request was `thread/start`,
the first request of the sub-test, so the peer produced no frame for that sub-test at all.
The failure is not a wrong answer, a schema rejection or a timeout: it is the peer's stream
ending.

**Shown, and worth noting.** The three modes run in order `approval`, `string-approval`,
`file-approval`. Only the second and third produced errors, so a peer did start and answer
inside this test method; the two failures are the second and third peers it created.

**Not shown.** Why the peer's stdout closed. `AppServer` starts the child with
`stderr=subprocess.DEVNULL`, and the failure message carries no exit status, so the hosted
log retains nothing about whether the peer raised, was terminated, or lost its stdio some
other way. Any cause asserted from this log alone would be a guess.

**A caution about the message text.** The same reason string appears in the
[laboratory evidence of 2026-11-12](../evidence/supervisor-experimental-lab-20261112.json)
for the deliberate `lost-ack` scenario, where the peer *intentionally* closes stdout to
simulate an acknowledgement that never arrives. The string is therefore not by itself
evidence of earlier flakiness, and this record does not treat it as such.

## 4. Local negative control

Run on this laboratory host, Windows 10 `10.0.19045`, CPython 3.13.17 — the same operating
system family and Python minor as the failing leg.

| Check | Result |
| --- | --- |
| `AppServerTests` (all 8 tests, includes the failing one) | `OK`, 8 tests, 9.659 s |
| The failing test alone, three consecutive runs | `OK` in 3 of 3 |
| `deskmate_formats` importable without `PYTHONPATH` | yes, from `site-packages` |

The last row matters because the CI job installs the built wheel (`tools/install_wheel.py`)
before running the suite, and the fixture peer is started as `sys.executable -I <fixture>`,
which ignores `PYTHONPATH`. The local condition therefore matches the hosted one on the
point that decides whether the peer can import the package at all, and the peer still
started and answered here.

**Not established:** that the failure is a flake. Four local passes on one host say the
path works in this environment; they do not say why two of three peers failed on the runner,
and no claim about frequency is made from them.

## 5. Candidate investigation

Scope, if the operator assigns it: determine why the synthetic peer's stdout closed on the
runner, Windows-first, without weakening any assertion. The evidence needed before any
correction is even proposed:

* the child's exit status and stderr at the moment of EOF — today both are discarded, so the
  first step is to retain them for a failing run rather than to change behaviour;
* whether failures cluster on the second and later peers created inside one test method, as
  this occurrence did, which would point at per-test state or resource exhaustion rather
  than at the transport;
* whether a leftover state file, handle or pipe from a prior sub-test is involved, given the
  peer reads `sys.argv[1]` on startup when it exists;
* whether the leg differs by Python minor (`3.13` here) or by runner load, since the same
  class passed on the `Python 3.14` leg of PR #252's run.

Constraints carried from standing policy: no blanket retry, no timeout increase, no
suppression of a transport error, no production Supervisor change without a reviewed
correction, and no self-merge. A producing agent hands the corrected head off; it does not
merge.

## 6. Explicit non-claims

* This campaign did not cause the failure, and did not change any code involved in it (§2).
* The failure is **not** established to be a fixture defect, a transport defect, a Windows
  defect or an environment flake. Only the symptom is established.
* No correction was attempted here, and none is implied by this record.
* The marker-availability conclusion (`supervisor-reliability-004`) is unaffected: the two
  errors are in a different module, and the marker fixture contributed no error to this run.
  That is a bounded observation from one log, not evidence that a marker refusal cannot
  recur.

Visual exemplars: not applicable. The evidence is a traceback, blob hashes and test output;
there is no visual state to publish.
