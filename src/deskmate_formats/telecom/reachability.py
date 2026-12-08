"""Refuse to advance a paired-station procedure until the expected state is seen.

Telecommunications 008 lost an entire native session because the harness applied a
sequence of gestures and then looked only for the final state: the intended dialog
never appeared, no intermediate frame existed, and the record could say neither
which step failed nor that any step had worked. This module makes that shape of
failure visible instead of silent. Every step carries an expectation and needs a
capture, and the gate refuses to advance until both are supplied and the
expectation is satisfied.

Nothing here observes an emulator, decodes a framebuffer or knows anything about a
particular application. It is procedure scaffolding: the caller applies the
gesture, captures the screen, decides from that capture whether the expectation
holds, and hands both facts to :meth:`Gate.apply`. The gate decides only whether
the procedure may continue, and records why it stopped. It therefore cannot turn a
failed reachability check into a protocol result, and it cannot confirm a step that
was never captured.

The evidence contract has four parts, and a step advances only when all four hold:

1. **Structure.** The capture is a :class:`Capture`: a non-empty reference, the
   session it belongs to, a lowercase 64-character SHA-256 digest and a positive
   byte count. A bare string is not a capture. A reference says a capture was
   named; it does not say the bytes exist.
2. **Provenance.** ``Capture.session`` equals the session the gate was opened for,
   so a frame from an earlier run cannot confirm a step in this one.
3. **Content.** Every finding the step requires is present and is the boolean
   ``True``. ``"false"``, ``1``, ``"yes"``, ``[]`` and ``None`` are malformed, not
   satisfied: a truthy substitute is a caller mistake, and accepting it would turn
   an unknown state into a confirmed one.
4. **Verification, when a verifier is supplied.** The caller's verifier receives
   the capture and must return ``True``. This is the only part that can show the
   bytes exist and match the digest. Without a verifier the gate can check
   structure only, and every receipt says so rather than implying more.

A refusal is terminal for the procedure it was raised in. Continuing after one
would be exactly the behaviour this module exists to prevent, so the gate stays
stopped and names the step it stopped at. A refused step is *attempted*: the
harness applied its gesture. It is not *observed* unless a structurally valid
capture arrived, and it is never *confirmed*. The failed capture and the findings
that were supplied are preserved in the receipt as evidence of what was seen, with
``established: false``, so a later reader can inspect the failure without inheriting
a claim that the step succeeded.
"""

from dataclasses import dataclass
from typing import Callable, Iterable, Mapping

_HEX_DIGITS = frozenset('0123456789abcdef')


class ReachabilityError(RuntimeError):
    """The procedure may not continue from the step that was being confirmed."""


@dataclass(frozen=True)
class Capture:
    """One frame, identified well enough for a receipt to be checked.

    ``reference`` names the frame inside the campaign's own evidence tree and
    ``session`` names the run it belongs to. ``sha256`` is the digest the caller
    computed over the frame bytes, and ``bytes`` its size. All four are required:
    a name without a digest cannot be checked, and a digest without a session
    cannot be attributed.

    Constructing a :class:`Capture` proves only that the caller stated these facts
    consistently. It does not prove that the frame exists. Only a verifier passed
    to :class:`Gate` can do that, and a receipt records which of the two happened.
    """

    reference: str
    session: str
    sha256: str
    bytes: int

    def __post_init__(self):
        if not isinstance(self.reference, str) or not self.reference.strip():
            raise ValueError('a capture needs a non-empty reference')
        if not isinstance(self.session, str) or not self.session.strip():
            raise ValueError('a capture needs the session it belongs to')
        digest = self.sha256
        if (not isinstance(digest, str) or len(digest) != 64
                or not _HEX_DIGITS.issuperset(digest)):
            raise ValueError('a capture needs a lowercase 64-character SHA-256 digest')
        size = self.bytes
        if isinstance(size, bool) or not isinstance(size, int) or size <= 0:
            raise ValueError('a capture needs a positive byte count')

    def as_record(self):
        """A plain mapping for the receipt, so it can be serialised as JSON."""
        return {'reference': self.reference, 'session': self.session,
                'sha256': self.sha256, 'bytes': self.bytes}


@dataclass(frozen=True)
class Step:
    """One gesture and the state it must establish before the next one is applied.

    ``gesture`` is what the operator or harness does, ``expect`` is the state that
    must be observed afterwards, and ``capture`` describes the evidence that has to
    exist for the observation to count. ``requires`` names the findings that must be
    present and exactly true in the observation; an empty ``requires`` would let a
    step be confirmed without establishing anything, so it is refused.

    ``capture`` is a description for the reader, not a validation rule. The rule a
    caller has to satisfy is the gate's evidence contract, documented above.
    """

    id: str
    gesture: str
    expect: str
    capture: str
    requires: tuple

    def __post_init__(self):
        for name in ('id', 'gesture', 'expect', 'capture'):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f'step {name} must be a non-empty string')
        if isinstance(self.requires, str) or not tuple(self.requires):
            raise ValueError(f'step {self.id!r} must require at least one finding')
        for name in self.requires:
            if not isinstance(name, str) or not name.strip():
                raise ValueError(f'step {self.id!r} requires an invalid finding name')


@dataclass(frozen=True)
class Observation:
    """What the caller saw after applying one step's gesture.

    ``capture`` must be a :class:`Capture`; anything else is refused, including a
    non-empty string, because a reference on its own is a claim that a frame
    exists rather than evidence that it does. ``findings`` is the caller's reading
    of that frame, keyed by the names the step requires, with boolean values.
    """

    step: str
    capture: object
    findings: Mapping


def _steps(values: Iterable) -> tuple:
    steps = tuple(values)
    if not steps:
        raise ValueError('a reachability gate needs at least one step')
    seen = set()
    for step in steps:
        if not isinstance(step, Step):
            raise TypeError('every step must be a Step')
        if step.id in seen:
            raise ValueError(f'duplicate step id {step.id!r}')
        seen.add(step.id)
    return steps


def _finding_problems(requires, findings):
    """Why the supplied findings do not satisfy ``requires``, if they do not.

    Three separate failures are reported, because they mean different things:
    absent findings (the caller looked for something else), malformed findings
    (the caller supplied a truthy substitute for an observation), and false
    findings (the caller looked and did not see the state).
    """
    missing = [name for name in requires if name not in findings]
    malformed = [name for name in requires
                 if name in findings and not isinstance(findings[name], bool)]
    unmet = [name for name in requires if findings.get(name) is False]
    return missing, malformed, unmet


class Gate:
    """An ordered set of steps that advances only on a captured, satisfied state."""

    def __init__(self, steps: Iterable, session: str, verify: Callable = None):
        self._steps = _steps(steps)
        if not isinstance(session, str) or not session.strip():
            raise ValueError('a gate needs the session its captures must belong to')
        if verify is not None and not callable(verify):
            raise TypeError('verify must be callable, or omitted for structural checks only')
        self._session = session
        self._verify = verify
        self._records = []
        self._failed = []
        self._index = 0
        self._stopped_at = None
        self._reason = None

    @property
    def steps(self):
        return self._steps

    @property
    def session(self):
        return self._session

    @property
    def current(self):
        """The step awaiting confirmation, or ``None`` once every step is met."""
        if self._stopped_at is not None or self._index >= len(self._steps):
            return None
        return self._steps[self._index]

    @property
    def complete(self):
        return (self._stopped_at is None
                and self._index == len(self._steps)
                and bool(self._records))

    @property
    def stopped(self):
        return self._stopped_at is not None

    def _stop(self, step, reason, capture=None, findings=None, observed=False):
        """Refuse: keep what was supplied, mark it unestablished, and raise.

        The record separates three facts a single ``failed`` flag used to blur: the
        gesture was attempted, a capture may have been observed, and the state was
        not established. The capture and findings stay readable so the failure can
        be diagnosed, and ``established`` is false so they cannot be cited as a
        confirmed state.

        ``observed`` means a capture that satisfies the structural and provenance
        parts of the contract was recorded, so it is passed for a false or malformed
        finding and for a rejected verifier. A capture from another session fails
        provenance: its reference is still preserved here, but it is not an
        observation of this session's state.
        """
        self._stopped_at = step.id
        self._reason = reason
        record = {
            'step': step.id,
            'gesture': step.gesture,
            'outcome': 'refused',
            'attempted': True,
            'observed': observed,
            'capture': capture.as_record() if isinstance(capture, Capture) else None,
            'findings': dict(findings) if isinstance(findings, Mapping) else None,
            'established': False,
            'capture_verified': False if observed else None,
            'verification': ('the verifier rejected this capture' if observed
                             else 'not performed: this capture was not checked'),
            'reason': reason,
        }
        self._records.append(record)
        self._failed.append({'step': step.id, 'capture': record['capture'],
                             'findings': record['findings'], 'reason': reason,
                             'established': False})
        raise ReachabilityError(reason)

    def apply(self, observation: Observation):
        """Confirm the current step from one captured observation.

        Refuses, and stops the procedure, when the observation belongs to another
        step, is malformed, belongs to another session, carries no structured
        capture, omits or mis-types a required finding, does not show every required
        finding as ``True``, or fails the supplied verifier. A refusal is never a
        step that happened: the receipt keeps it out of ``confirmed`` and out of
        ``observed`` unless a valid capture arrived.
        """
        if self.stopped:
            raise ReachabilityError(f'the procedure is stopped at {self._stopped_at!r}; '
                                    'start a new session rather than continuing this one')
        step = self.current
        if step is None:
            raise ReachabilityError('every step was already confirmed; there is nothing to do')
        if not isinstance(observation, Observation):
            raise TypeError('confirm an Observation')
        if observation.step != step.id:
            self._stop(step, f'expected an observation of {step.id!r}, '
                             f'got {observation.step!r}')
        capture = observation.capture
        if not isinstance(capture, Capture):
            self._stop(step, f'step {step.id!r} carries no structured capture; a '
                             f'{type(capture).__name__} reference is not evidence that a '
                             'capture exists', findings=observation.findings)
        if capture.session != self._session:
            self._stop(step, f'step {step.id!r} capture {capture.reference!r} belongs to '
                             f'session {capture.session!r}, not {self._session!r}',
                       capture=capture, findings=observation.findings)
        findings = observation.findings
        if not isinstance(findings, Mapping):
            self._stop(step, f'step {step.id!r} findings must be a mapping, got '
                             f'{type(findings).__name__}', capture=capture)
        missing, malformed, unmet = _finding_problems(step.requires, findings)
        if missing or malformed or unmet:
            detail = []
            if missing:
                detail.append('not observed at all: ' + ', '.join(missing))
            if malformed:
                detail.append('not a boolean observation: '
                              + ', '.join(f'{name}={findings[name]!r}' for name in malformed))
            if unmet:
                detail.append('observed as false: ' + ', '.join(unmet))
            self._stop(step, f'step {step.id!r} expects {step.expect!r}, but in '
                             f'{capture.reference!r} ' + '; '.join(detail),
                       capture=capture, findings=findings, observed=True)
        verified = None
        if self._verify is not None:
            try:
                verified = self._verify(capture) is True
            except Exception as error:  # fail closed on a broken verifier
                verified = False
                self._known_verifier_error = error
            if verified is not True:
                self._stop(step, f'step {step.id!r} capture {capture.reference!r} could not '
                                 'be verified; an unverified capture is not an established '
                                 'state', capture=capture, findings=findings, observed=True)
        record = {
            'step': step.id,
            'gesture': step.gesture,
            'outcome': 'confirmed',
            'attempted': True,
            'observed': True,
            'capture': capture.as_record(),
            'findings': {name: findings[name] for name in step.requires},
            'established': True,
            'capture_verified': True if verified else None,
            'verification': ('the caller-supplied verifier accepted this capture' if verified
                             else 'structure and session only: the capture bytes were not '
                                  're-read'),
            'reason': None,
        }
        self._records.append(record)
        self._index += 1
        return record

    def abort(self, reason):
        """Stop without claiming the current step, naming what was missing.

        A deliberate stop is not a refused advance, so it returns the receipt rather
        than raising: the caller has already decided not to continue, and the record
        is the thing it needs. The current step is recorded as aborted and is neither
        confirmed nor attempted. The procedure stays stopped either way.
        """
        if self.stopped:
            raise ReachabilityError(f'the procedure is already stopped at {self._stopped_at!r}')
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError('an abort needs a reason')
        step = self.current
        self._stopped_at = step.id
        self._reason = reason
        self._records.append({
            'step': step.id, 'gesture': step.gesture, 'outcome': 'aborted',
            'attempted': False, 'observed': False, 'capture': None, 'findings': None,
            'established': False, 'capture_verified': None,
            'verification': 'not attempted', 'reason': reason,
        })
        return self.receipt()

    def receipt(self):
        """What this gate established, what it refused, and what it never attempted.

        The state lists are disjoint per step and mean exactly:

        - ``attempted``: the harness applied that step's gesture and handed over an
          observation, whether or not it was accepted.
        - ``observed``: a structurally valid capture from this session was recorded
          for the step. A false finding is observed and refused, never confirmed.
        - ``confirmed``: the full evidence contract held.
        - ``refused``: the gate stopped there. At most one step is refused.
        - ``aborted``: the caller stopped deliberately.
        - ``not_attempted``: the step has no record at all, so nothing was done for
          it and nothing may be said about it.

        ``failed_observations`` preserves the capture and findings that were
        supplied for a refusal, each with ``established: false``.
        """
        confirmed = [record['step'] for record in self._records
                     if record['outcome'] == 'confirmed']
        attempted = [record['step'] for record in self._records if record['attempted']]
        observed = [record['step'] for record in self._records if record['observed']]
        refused = [record['step'] for record in self._records
                   if record['outcome'] == 'refused']
        aborted = [record['step'] for record in self._records
                   if record['outcome'] == 'aborted']
        recorded = {record['step'] for record in self._records}
        return {
            'complete': self.complete,
            'session': self._session,
            'verification': ('caller-supplied verifier' if self._verify is not None
                             else 'none: structure and session checks only'),
            'steps_expected': [step.id for step in self._steps],
            'attempted': attempted,
            'observed': observed,
            'confirmed': confirmed,
            'refused': refused,
            'aborted': aborted,
            'not_attempted': [step.id for step in self._steps if step.id not in recorded],
            'failed_observations': list(self._failed),
            'stopped_at': self._stopped_at,
            'reason': self._reason,
            'records': list(self._records),
        }
