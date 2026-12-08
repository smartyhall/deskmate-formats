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
holds, and hands both facts to :meth:`Gate.confirm`. The gate decides only whether
the procedure may continue, and records why it stopped. It therefore cannot turn a
failed reachability check into a protocol result, and it cannot confirm a step that
was never captured.

A refusal is terminal for the procedure it was raised in. Continuing after one
would be exactly the behaviour this module exists to prevent, so the gate stays
stopped and names the step it stopped at.
"""

from dataclasses import dataclass
from typing import Iterable, Mapping


class ReachabilityError(RuntimeError):
    """The procedure may not continue from the step that was being confirmed."""


@dataclass(frozen=True)
class Step:
    """One gesture and the state it must establish before the next one is applied.

    ``gesture`` is what the operator or harness does, ``expect`` is the state that
    must be observed afterwards, and ``capture`` is the evidence that has to exist
    for the observation to count. ``requires`` names the findings that must be
    present and true in the observation; an empty ``requires`` would let a step be
    confirmed without establishing anything, so it is refused.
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

    ``captured`` is a reference to the frame the caller inspected: a private file
    name, a digest, an offset into a capture sequence. It is recorded, not read.
    ``findings`` is the caller's reading of that frame, keyed by the names the step
    requires.
    """

    step: str
    captured: str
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


class Gate:
    """An ordered set of steps that advances only on a captured, satisfied state."""

    def __init__(self, steps: Iterable):
        self._steps = _steps(steps)
        self._records = []
        self._index = 0
        self._stopped_at = None
        self._reason = None

    @property
    def steps(self):
        return self._steps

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

    def _record_stop(self, step, reason, outcome='refused'):
        self._stopped_at = step.id if step is not None else 'before the first step'
        self._reason = reason
        self._records.append({'step': self._stopped_at, 'gesture': None if step is None
                              else step.gesture, 'captured': None, 'findings': None,
                              'outcome': outcome})

    def _stop(self, step, reason):
        """A refusal: record it and raise, because the caller tried to advance."""
        self._record_stop(step, reason)
        raise ReachabilityError(reason)

    def apply(self, observation: Observation):
        """Confirm the current step from one captured observation.

        Refuses, and stops the procedure, when the observation belongs to another
        step, carries no capture, or does not contain every required finding as a
        true value. A refusal is never a step that happened: the receipt keeps the
        step in the not-attempted set, so a later reader cannot mistake a refused
        check for an observed state.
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
        captured = observation.captured
        if not isinstance(captured, str) or not captured.strip():
            self._stop(step, f'step {step.id!r} was not captured; an uncaptured step is '
                             'not an established state')
        findings = observation.findings if isinstance(observation.findings, Mapping) else {}
        missing = [name for name in step.requires if not findings.get(name)]
        if missing:
            self._stop(step, f'step {step.id!r} expects {step.expect!r}, but '
                             f'{", ".join(missing)} was not observed in {captured!r}')
        self._records.append({'step': step.id, 'gesture': step.gesture,
                              'captured': captured,
                              'findings': {name: findings[name] for name in step.requires},
                              'outcome': 'confirmed'})
        self._index += 1
        return self._records[-1]

    def abort(self, reason):
        """Stop without claiming the current step, naming what was missing.

        A deliberate stop is not a refused advance, so it returns the receipt rather
        than raising: the caller has already decided not to continue, and the record
        is the thing it needs. The procedure stays stopped either way.
        """
        if self.stopped:
            raise ReachabilityError(f'the procedure is already stopped at {self._stopped_at!r}')
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError('an abort needs a reason')
        self._record_stop(self.current, reason, outcome='aborted')
        return self.receipt()

    def receipt(self):
        """What this gate established, and what it did not attempt.

        ``complete`` is true only when every step was confirmed; ``stopped_at`` and
        ``reason`` say where a failure was detected; ``not_attempted`` lists every
        step that was never confirmed, which includes the step a refusal named.
        """
        confirmed = {record['step'] for record in self._records
                     if record['outcome'] == 'confirmed'}
        return {
            'complete': self.complete,
            'steps_expected': [step.id for step in self._steps],
            'confirmed': [step.id for step in self._steps if step.id in confirmed],
            'not_attempted': [step.id for step in self._steps if step.id not in confirmed],
            'stopped_at': self._stopped_at,
            'reason': self._reason,
            'records': list(self._records),
        }
