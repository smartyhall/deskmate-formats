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

The evidence contract has four parts:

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
   bytes exist and match the digest. The gate records which of four verification
   states happened for every record: ``not_performed``, ``rejected``, ``failed``
   (the verifier raised) and ``accepted``. Without a verifier the gate checks
   structure, provenance and content only, and its receipt says so rather than
   implying more.

Structure and verification are reported separately because they are not the same
claim. A gate with no verifier can still advance through every step, but its
receipt is labelled ``structural_only`` and its records carry
``established: false``: no capture byte was re-read, so nothing there is
evidence-qualified. ``complete`` is reserved for evidence-qualified completion;
``structurally_complete`` names the weaker state, which stays available for
offline harness testing.

A refusal is terminal for the procedure it was raised in. Continuing after one
would be exactly the behaviour this module exists to prevent, so the gate stays
stopped and names the step it stopped at. A refused step is *attempted*: the
harness applied its gesture. It is not *observed* unless a structurally valid
capture arrived, and it is never *confirmed*. The failed capture and the findings
that were supplied are preserved in the receipt as evidence of what was seen, with
``established: false``, so a later reader can inspect the failure without
inheriting a claim that the step succeeded.

An observation submitted for a step the gate was not waiting for is preserved
under its own submitted step, separate from the expected step. The expected
gesture is *not* recorded as attempted: a submission for another step says
nothing about this one. The refusal stays terminal, and the receipt names both
steps and keeps the submitted capture and findings.
"""

from dataclasses import dataclass
from typing import Callable, Iterable, Mapping

_HEX_DIGITS = frozenset('0123456789abcdef')

#: The four ways a capture's verification can be reported. ``not_performed``
#: therefore covers both a gate opened without a verifier and a step refused
#: before the verifier could be invoked; the record's detail says which.
NOT_PERFORMED = 'not_performed'
REJECTED = 'rejected'
FAILED = 'failed'
ACCEPTED = 'accepted'


def _verification(state, detail):
    """One verification report, so a record cannot invent an outcome.

    ``capture_verified`` is ``None`` when verification was not performed, because
    that is neither an acceptance nor a rejection. A verifier that raised is a
    failed attempt, not a rejection: the capture was never judged.
    """
    if state not in (NOT_PERFORMED, REJECTED, FAILED, ACCEPTED):
        raise ValueError(f'unknown verification state {state!r}')
    return {
        'state': state,
        'attempted': state != NOT_PERFORMED,
        'capture_verified': {NOT_PERFORMED: None, REJECTED: False,
                             FAILED: False, ACCEPTED: True}[state],
        'detail': detail,
    }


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

    An observation whose ``step`` is not the gate's current step is preserved as
    an out-of-order submission, with its capture and findings, instead of being
    reported as an attempt at the expected step.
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


def _plain_findings(findings):
    return dict(findings) if isinstance(findings, Mapping) else None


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
    def structurally_complete(self):
        """Every step was confirmed against structure, provenance and content.

        This says nothing about capture bytes: a gate with no verifier can reach
        this state without reading a single frame. It is useful for offline harness
        testing and must not be reported as qualified completion.
        """
        return (self._stopped_at is None
                and self._index == len(self._steps)
                and bool(self._records))

    @property
    def qualified(self):
        """Every record was accepted by a caller-supplied verifier."""
        return self.structurally_complete and all(
            record['established'] for record in self._records)

    @property
    def complete(self):
        """Evidence-qualified completion.

        Kept as the primary name so no caller can mistake structural progress for
        a qualified result. Use :attr:`structurally_complete` when only the
        content contract matters.
        """
        return self.qualified

    @property
    def completion(self):
        """One of ``evidence_qualified``, ``structural_only`` or ``incomplete``."""
        if self.qualified:
            return 'evidence_qualified'
        if self.structurally_complete:
            return 'structural_only'
        return 'incomplete'

    @property
    def stopped(self):
        return self._stopped_at is not None

    def _stop(self, step, reason, capture=None, findings=None, observed=False,
              verification=None, attempted=True, submitted_step=None):
        """Refuse: keep what was supplied, mark it unestablished, and raise.

        The record separates facts a single ``failed`` flag used to blur: whether
        the expected gesture was attempted, whether a capture satisfying structure
        and provenance arrived, what a verifier did, and whether any of that
        established a state. ``established`` stays false, so nothing kept here can
        be cited as a confirmed state.

        ``submitted_step`` is set when the observation named a different step than
        the one expected. In that case the expected gesture is not recorded as
        attempted: a submission for another step is not evidence for this one. The
        submitted capture and findings are preserved separately.
        """
        if verification is None:
            verification = _verification(
                NOT_PERFORMED,
                'not performed: the step was refused before the verifier was invoked')
        out_of_order = submitted_step is not None
        # An out-of-order submission says nothing about the expected step, so it
        # must not fill that step's capture or findings. It is kept separately.
        expected_capture = (None if out_of_order
                            else capture.as_record() if isinstance(capture, Capture)
                            else None)
        expected_findings = None if out_of_order else _plain_findings(findings)
        submitted_capture = (capture.as_record()
                             if out_of_order and isinstance(capture, Capture) else None)
        submitted_findings = _plain_findings(findings) if out_of_order else None
        self._stopped_at = step.id
        self._reason = reason
        record = {
            'step': step.id,
            'gesture': step.gesture,
            'outcome': 'refused',
            'attempted': attempted,
            'observed': observed,
            'capture': expected_capture,
            'findings': expected_findings,
            'structure_established': expected_capture is not None,
            'provenance_established': (expected_capture is not None
                                       and capture.session == self._session),
            'established': False,
            'capture_verified': verification['capture_verified'],
            'verification_state': verification['state'],
            'verification': verification['detail'],
            'submitted_step': submitted_step,
            'submitted_capture': submitted_capture,
            'submitted_findings': submitted_findings,
            'reason': reason,
            'rejection_reason': reason,
        }
        self._records.append(record)
        self._failed.append({
            'step': step.id,
            'submitted_step': submitted_step,
            'capture': expected_capture,
            'findings': expected_findings,
            'submitted_capture': submitted_capture,
            'submitted_findings': submitted_findings,
            'verification_state': verification['state'],
            'verification': verification['detail'],
            'established': False,
            'rejection_reason': reason,
        })
        raise ReachabilityError(reason)

    def apply(self, observation: Observation):
        """Confirm the current step from one captured observation.

        Refuses, and stops the procedure, when the observation belongs to another
        step, is malformed, belongs to another session, carries no structured
        capture, omits or mis-types a required finding, does not show every required
        finding as ``True``, or fails the supplied verifier. A refusal is never a
        step that happened: the receipt keeps it out of ``confirmed`` and out of
        ``observed`` unless a valid capture arrived.

        Verification is reported as performed only when the verifier was actually
        called. A false or malformed finding is refused before verification, and
        its record says ``not_performed`` rather than blaming the verifier.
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
                             f'got {observation.step!r}',
                       capture=observation.capture, findings=observation.findings,
                       attempted=False, submitted_step=observation.step,
                       verification=_verification(
                           NOT_PERFORMED,
                           'not performed: the observation was submitted for another '
                           'step, so nothing for this step was verified'))
        capture = observation.capture
        if not isinstance(capture, Capture):
            self._stop(step, f'step {step.id!r} carries no structured capture; a '
                             f'{type(capture).__name__} reference is not evidence that a '
                             'capture exists', findings=observation.findings,
                       verification=_verification(
                           NOT_PERFORMED,
                           'not performed: no structured capture was submitted, so the '
                           'verifier was not invoked'))
        if capture.session != self._session:
            self._stop(step, f'step {step.id!r} capture {capture.reference!r} belongs to '
                             f'session {capture.session!r}, not {self._session!r}',
                       capture=capture, findings=observation.findings,
                       verification=_verification(
                           NOT_PERFORMED,
                           'not performed: the capture belongs to another session, so the '
                           'verifier was not invoked'))
        findings = observation.findings
        if not isinstance(findings, Mapping):
            self._stop(step, f'step {step.id!r} findings must be a mapping, got '
                             f'{type(findings).__name__}', capture=capture,
                       verification=_verification(
                           NOT_PERFORMED,
                           'not performed: no findings mapping was submitted, so the '
                           'verifier was not invoked'))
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
                       capture=capture, findings=findings, observed=True,
                       verification=_verification(
                           NOT_PERFORMED,
                           'not performed: the findings were refused before the verifier '
                           'was invoked'))
        verification = _verification(
            NOT_PERFORMED,
            'not performed: the gate was opened without a verifier, so only structure, '
            'provenance and content were checked')
        if self._verify is not None:
            try:
                accepted = self._verify(capture) is True
            except Exception as error:  # fail closed on a broken verifier
                verification = _verification(
                    FAILED,
                    'attempted and failed: the caller-supplied verifier raised '
                    f'{type(error).__name__}: {error}')
            else:
                if accepted:
                    verification = _verification(
                        ACCEPTED,
                        'attempted and accepted: the caller-supplied verifier accepted '
                        'this capture')
                else:
                    verification = _verification(
                        REJECTED,
                        'attempted and rejected: the caller-supplied verifier did not '
                        'accept this capture')
            if verification['state'] != ACCEPTED:
                self._stop(step, f'step {step.id!r} capture {capture.reference!r} could not '
                                 'be verified; an unverified capture is not an established '
                                 'state', capture=capture, findings=findings, observed=True,
                           verification=verification)
        record = {
            'step': step.id,
            'gesture': step.gesture,
            'outcome': 'confirmed',
            'attempted': True,
            'observed': True,
            'capture': capture.as_record(),
            'findings': {name: findings[name] for name in step.requires},
            'structure_established': True,
            'provenance_established': True,
            'established': verification['state'] == ACCEPTED,
            'capture_verified': verification['capture_verified'],
            'verification_state': verification['state'],
            'verification': verification['detail'],
            'submitted_step': step.id,
            'submitted_capture': None,
            'submitted_findings': None,
            'reason': None,
            'rejection_reason': None,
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
            'structure_established': False, 'provenance_established': False,
            'established': False, 'capture_verified': None,
            'verification_state': NOT_PERFORMED,
            'verification': 'not performed: the step was aborted before any capture '
                            'was verified',
            'submitted_step': None, 'submitted_capture': None,
            'submitted_findings': None, 'reason': reason, 'rejection_reason': None,
        })
        return self.receipt()

    def receipt(self):
        """What this gate established, what it refused, and what it never attempted.

        The evidence lists overlap, and their subset relations are the point:

        - ``attempted``: the harness applied that step's gesture and submitted an
          observation for that step, whether or not the gate accepted it.
        - ``observed``: a structurally valid capture from this session was recorded
          for the step, so ``confirmed`` is a subset of ``observed``.
        - ``confirmed``: the structure, provenance and content parts held. With a
          verifier, every confirmed step is also in ``verified``.
        - ``verified``: the caller's verifier accepted the capture. ``verified`` is
          a subset of ``confirmed``. A gate with no verifier has an empty
          ``verified`` list even when every step was confirmed.

        The terminal lists are separate from those four:

        - ``refused``: the gate stopped there; at most one step.
        - ``aborted``: the caller stopped deliberately.
        - ``not_attempted``: no record exists for the step. This says only that the
          gate has no confirmation attempt at that step; an out-of-order submission
          is listed in ``out_of_sequence`` so it cannot be read as "nothing was done".

        ``failed_observations`` preserves the capture, findings and verification
        report supplied for a refusal, each with ``established: false``. For an
        out-of-order submission it also keeps ``submitted_step``,
        ``submitted_capture`` and ``submitted_findings`` separately, so the
        expected step is not credited with the other step's gesture.

        ``complete`` means evidence-qualified completion. ``structurally_complete``
        means every step passed the non-verification parts, and ``completion``
        labels both cases.
        """
        confirmed = [record['step'] for record in self._records
                     if record['outcome'] == 'confirmed']
        attempted = [record['step'] for record in self._records if record['attempted']]
        observed = [record['step'] for record in self._records if record['observed']]
        verified = [record['step'] for record in self._records if record['established']]
        refused = [record['step'] for record in self._records
                   if record['outcome'] == 'refused']
        aborted = [record['step'] for record in self._records
                   if record['outcome'] == 'aborted']
        recorded = {record['step'] for record in self._records}
        out_of_sequence = [
            {'expected_step': record['step'], 'submitted_step': record['submitted_step']}
            for record in self._records
            if record['submitted_step'] is not None
            and record['submitted_step'] != record['step']
        ]
        return {
            'complete': self.complete,
            'qualified': self.qualified,
            'structurally_complete': self.structurally_complete,
            'completion': self.completion,
            'session': self._session,
            'verification': ('caller-supplied verifier' if self._verify is not None
                             else 'none: structure, provenance and content checks only'),
            'verification_available': self._verify is not None,
            'steps_expected': [step.id for step in self._steps],
            'attempted': attempted,
            'observed': observed,
            'confirmed': confirmed,
            'verified': verified,
            'refused': refused,
            'aborted': aborted,
            'not_attempted': [step.id for step in self._steps if step.id not in recorded],
            'out_of_sequence': out_of_sequence,
            'failed_observations': list(self._failed),
            'stopped_at': self._stopped_at,
            'reason': self._reason,
            'records': list(self._records),
        }
