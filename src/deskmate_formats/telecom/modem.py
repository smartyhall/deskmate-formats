"""A small Hayes-style virtual modem pair over the automation serial channel.

This is deliberately not a general network-service emulator, and it is not a
claim of general Hayes compatibility.  It implements the subset of AT behaviour
needed to join two native terminal programs on one host: command and data modes,
dial and answer, ring indication, carrier, guard-time escape, hangup, reset and
result codes.  :meth:`VirtualModem.capabilities` reports which commands this
implementation actually applies, which selectors it accepts and records without
implementing, and which commands it rejects.  Every claim in the campaign report
about modem behaviour comes from this implementation plus the observed guest
bytes; nothing here is asserted to match a particular physical modem.

Timing model
------------

``feed`` receives bytes and one arrival timestamp.  All bytes in a single call
share that timestamp: the automation serial receipt reports one guest timestamp
per batch, so per-byte arrival order inside a batch is known but per-byte timing
is not.  Guard decisions therefore use batch boundaries, and every event that
depends on them records ``timing='batch'``.  Callers that know better may call
``feed`` once per byte with per-byte timestamps and record ``timing='observed'``
themselves; the modem itself never invents sub-batch resolution.

Escape model
------------

A data-mode escape requires silence of ``guard_ms`` before the first ``+`` and
silence of ``guard_ms`` after the third.  Otherwise the plus run is ordinary
payload and is forwarded to the peer, in order, without local echo.  A plus run
shorter than three is held only until another byte arrives or one guard interval
passes, then forwarded as payload; :meth:`flush` forwards anything still held so
a session that ends mid-run does not silently lose bytes.  Consuming a validated
escape is the only place these bytes are intentionally not forwarded, and it is
logged with the consumed byte count.
"""
from dataclasses import dataclass, field

from .link import (ACCEPTED, PARTIAL, REJECTED, UNKNOWN, DeliveryAccounting,
                   DeliveryError, LinkError, SendReceipt)

COMMAND = 'command'
DATA = 'data'

#: Commands whose configuration effect this implementation actually applies.
APPLIED_COMMANDS = ('A', 'D', 'E', 'H', 'I', 'O', 'S0', 'V', 'Z')
#: Selectors accepted and recorded for compatibility, with no modelled effect.
RECORDED_ONLY = ('&C', '&D', '&K', 'M', 'Q', 'S7', 'S10', 'X')

RESULT_OK = (0, 'OK')
RESULT_CONNECT = (1, 'CONNECT')
RESULT_RING = (2, 'RING')
RESULT_NO_CARRIER = (3, 'NO CARRIER')
RESULT_ERROR = (4, 'ERROR')
RESULT_NO_DIALTONE = (6, 'NO DIALTONE')
RESULT_BUSY = (7, 'BUSY')
RESULT_NO_ANSWER = (8, 'NO ANSWER')


@dataclass
class ModemConfig:
    baud: int = 2400
    echo: bool = True
    verbose: bool = True
    auto_answer: int = 0
    guard_ms: int = 1000
    ring_interval_ms: int = 3000
    identity: str = 'TELECOM001 VIRTUAL MODEM'

    def copy(self):
        return ModemConfig(**self.__dict__)


@dataclass
class VirtualModem:
    """One endpoint of the pair.  ``number`` is a fictional local extension."""

    number: str
    config: ModemConfig = field(default_factory=ModemConfig)
    sink: object = None
    name: str = ''
    state: str = COMMAND
    connected: bool = False
    dialing: bool = False
    ringing: bool = False
    carrier: bool = False
    events: list = field(default_factory=list)
    registers: dict = field(default_factory=dict)
    selectors: dict = field(default_factory=dict)
    implemented: set = field(default_factory=set)
    accepted_unimplemented: set = field(default_factory=set)
    unsupported: list = field(default_factory=list)
    _line: bytearray = field(default_factory=bytearray)
    _plus: int = 0
    _payload_plus: bytearray = field(default_factory=bytearray)
    _payload_plus_ms: int | None = None
    _escape_ms: int | None = None
    _escape_candidate: bool = False
    _last_payload_ms: int | None = None
    _expect_lf: bool = False
    _next_ring_ms: int | None = None
    _rings: int = 0
    _incoming: dict | None = None
    _last_number: str = ''
    last_pending: int | None = None
    on_answer: object = None

    def __post_init__(self):
        if not self.number:
            raise ValueError('a modem needs a fictional extension')
        if self.sink is None:
            self.sink = lambda data: None  # noqa: E731 - explicit no-op sink
        if self.config.guard_ms < 0 or self.config.baud <= 0:
            raise ValueError('invalid modem configuration')
        # ATZ restores the profile this endpoint was created with.  Echo and
        # verbosity otherwise survive connection, hangup and escape.
        self._defaults = {'echo': self.config.echo, 'verbose': self.config.verbose,
                          'auto_answer': self.config.auto_answer}

    # ---- introspection --------------------------------------------------
    def capabilities(self):
        """What this implementation applies, records only, and rejects."""
        return {
            'implementation': 'campaign Hayes subset, not general Hayes compatibility',
            'declared_commands': list(APPLIED_COMMANDS),
            'applied_in_session': sorted(self.implemented),
            'accepted_unimplemented': sorted(self.accepted_unimplemented),
            'unsupported': list(self.unsupported),
            'applied_registers': ['S0'] if 'S0' in self.registers else [],
            'recorded_registers': sorted(name for name in self.registers if name != 'S0'),
        }

    @property
    def escape_pending(self):
        return bool(self._escape_candidate)

    def pending_payload(self):
        """Payload bytes held for an undecided escape, oldest first."""
        return bytes(self._payload_plus)

    def pending_command(self):
        """Command-line bytes received but not yet terminated, oldest first."""
        return bytes(self._line)

    # ---- output helpers -------------------------------------------------
    def _write(self, data):
        """Offer bytes to the guest and refuse to continue on a failed write."""
        result = self.sink(bytes(data))
        status = getattr(result, 'status', None)
        pending = getattr(result, 'pending', None)
        if isinstance(result, dict):
            status = status if status is not None else result.get('status')
            pending = pending if pending is not None else result.get('pending')
        if pending is not None:
            # The device's input-queue depth after this offer.  Kept for the
            # session-end report; it is not a claim about application processing.
            self.last_pending = pending
        if status in (PARTIAL, REJECTED, UNKNOWN):
            self._log('guest_write_refused', bytes=len(data), status=status,
                      queued=getattr(result, 'queued', None))
            receipt = result if isinstance(result, SendReceipt) else SendReceipt(
                len(data), getattr(result, 'queued', None), status,
                getattr(result, 'pending', None))
            raise DeliveryError(
                f'{self.name or self.number}: guest write was {status} for '
                f'{len(data)} offered bytes', receipt=receipt)
        if status == ACCEPTED:
            return int(getattr(result, 'accepted', len(data)))
        return len(data)

    def _emit(self, text):
        self._write(text.encode('ascii') + b'\r\n')

    def _result(self, numeric, text):
        value = text if self.config.verbose else str(numeric)
        self._write(value.encode('ascii') + b'\r\n')

    def _code(self, result):
        self._result(*result)

    def _log(self, event, **fields):
        record = {'event': event, 'modem': self.name or self.number, **fields}
        self.events.append(record)

    # ---- lines ----------------------------------------------------------
    def line_state(self):
        """Carrier detect as the guest sees it: high only while connected."""
        return {'dcd': 1 if self.carrier else 0}

    def _carrier(self, on):
        self.carrier = bool(on)
        self._log('carrier', on=self.carrier)

    # ---- peer-facing API ------------------------------------------------
    def offer_call(self, now_ms, caller=''):
        """A peer dialled this extension; begin ringing.

        Returns a call token when the call is accepted, or ``None`` when this
        endpoint is already in a call or already ringing for another caller.
        """
        if self.connected or self._incoming is not None:
            self._log('busy', caller=caller, connected=self.connected,
                      ringing=self._incoming is not None)
            return None
        self.ringing = True
        self._rings = 0
        self._next_ring_ms = now_ms
        self._incoming = {'caller': caller, 'since_ms': now_ms}
        self._log('incoming_call', caller=caller, ms=now_ms)
        return id(self._incoming)

    def answer(self, now_ms):
        """Go off-hook; the pair marks both ends connected."""
        if self.connected or self._incoming is None:
            self._code(RESULT_ERROR)
            return False
        self._incoming = None
        self.ringing = False
        self._next_ring_ms = None
        return True

    def cancel_incoming(self, now_ms, reason='caller_hangup'):
        """The caller abandoned the call before it was answered."""
        if self._incoming is None:
            return False
        self._incoming = None
        self.ringing = False
        self._next_ring_ms = None
        self._log('incoming_cancelled', reason=reason, ms=now_ms)
        return True

    def joined(self, now_ms):
        self._incoming = None
        self.dialing = False
        self.state = DATA
        self.connected = True
        self.ringing = False
        self._escape_pending_reset()
        self._line.clear()
        # The connection itself starts a fresh guard window: an immediate +++
        # after CONNECT has no qualifying silence and is therefore payload.
        self._last_payload_ms = now_ms
        self._carrier(True)
        self._result(RESULT_CONNECT[0], f'CONNECT {self.config.baud}')
        self._log('connected', baud=self.config.baud, ms=now_ms)

    def peer_hung_up(self, now_ms, reason='remote_hangup'):
        if self.connected:
            self._code(RESULT_NO_CARRIER)
        self.connected = False
        self.dialing = False
        self.state = COMMAND
        self._incoming = None
        self.ringing = False
        self._next_ring_ms = None
        self._escape_pending_reset()
        self._carrier(False)
        self._log('remote_hangup', reason=reason, ms=now_ms)

    def deliver(self, data):
        """Bytes from the peer.  Returns how many reached the guest's sink."""
        if not data:
            return 0
        if self.state == DATA and self.connected:
            payload = bytes(data)
            return self._write(payload)
        self._log('discarded_peer_bytes', bytes=len(data), state=self.state,
                  connected=self.connected)
        return 0

    # ---- guest-facing API -----------------------------------------------
    def tick(self, now_ms):
        """Run timers; returns requests for the pair to apply."""
        requests = []
        if self._escape_candidate and self._escape_ms is not None:
            if now_ms - self._escape_ms >= self.config.guard_ms:
                self._consume_escape(now_ms, 'guard_elapsed')
        elif self._payload_plus and self._payload_plus_ms is not None:
            if now_ms - self._payload_plus_ms >= self.config.guard_ms:
                requests.append(self._flush_payload_plus(now_ms, 'no_continuation'))
        if self.ringing and self._next_ring_ms is not None and now_ms >= self._next_ring_ms:
            self._next_ring_ms = now_ms + self.config.ring_interval_ms
            self._rings += 1
            self._code(RESULT_RING)
            self._log('ring', count=self._rings, ms=now_ms)
            if self.config.auto_answer and self._rings >= self.config.auto_answer:
                self._log('auto_answer', rings=self._rings, ms=now_ms)
                if self.on_answer is not None:
                    self.on_answer(self, now_ms)
        return requests

    def feed(self, data, now_ms):
        """Consume guest bytes.  Returns a list of ``(kind, payload)`` requests."""
        requests = []
        for value in bytes(data):
            if self._expect_lf:
                # One LF may follow a CR that ended a command line, including a
                # command such as ATO that changes mode before the CRLF ends.
                self._expect_lf = False
                if value == 0x0A:
                    continue
            if self.state == DATA and self.connected:
                self._feed_data(value, now_ms, requests)
            else:
                self._feed_command(value, now_ms, requests)
        # A CRLF line ending is contiguous: an LF in a later receipt is not
        # assumed to belong to the previous command, so it cannot vanish.
        self._expect_lf = False
        return requests

    def flush(self, now_ms):
        """Resolve anything still buffered at the end of a session.

        Held payload is forwarded, never discarded; an unresolved escape is
        therefore treated as payload and reported as such.
        """
        requests = []
        if self._payload_plus:
            reason = 'escape_unresolved' if self._escape_candidate else 'run_unresolved'
            requests.append(self._flush_payload_plus(now_ms, reason))
        if self._line:
            self._log('unresolved_command', text=bytes(self._line).decode('ascii', 'replace'),
                      ms=now_ms)
        if self._plus:
            self._log('unresolved_command_plus', bytes=self._plus, ms=now_ms)
            self._plus = 0
        return requests

    # ---- data mode ------------------------------------------------------
    def _feed_data(self, value, now_ms, requests):
        if value == 0x2B:
            if not self._payload_plus:
                self._payload_plus_ms = now_ms
            self._payload_plus.append(value)
            if self._escape_candidate:
                # A fourth plus arrives before the post-guard elapsed: the run
                # cannot be an escape, so every plus in it is payload.
                if len(self._payload_plus) > 3:
                    self._abort_escape(now_ms, requests, 'plus_run_continued')
                return
            if len(self._payload_plus) == 3:
                # The pre-guard is measured at the first plus of the run, not at
                # the third: splitting a run across receipts must not manufacture
                # silence that the guest did not send.
                anchor = self._payload_plus_ms
                if (anchor is not None and self._last_payload_ms is not None
                        and anchor - self._last_payload_ms >= self.config.guard_ms):
                    self._escape_candidate = True
                    self._escape_ms = now_ms
                    self._log('escape_candidate', ms=now_ms,
                              guard_ms=self.config.guard_ms, timing='batch')
                else:
                    # Three pluses without a qualifying pre-guard can never be
                    # an escape: forward the run now instead of holding it.
                    requests.append(self._flush_payload_plus(
                        now_ms, 'pre_guard_not_satisfied'))
            return

        if self._escape_candidate:
            if now_ms - self._escape_ms >= self.config.guard_ms:
                self._consume_escape(now_ms, 'guard_elapsed')
                self._feed_command(value, now_ms, requests)
                return
            self._abort_escape(now_ms, requests, 'post_guard_not_satisfied')

        if self._payload_plus:
            requests.append(self._flush_payload_plus(now_ms, 'payload_continued'))
        requests.append(('data', bytes([value])))
        self._last_payload_ms = now_ms

    def _flush_payload_plus(self, now_ms, reason):
        payload = bytes(self._payload_plus)
        self._log('payload_plus_forwarded', bytes=len(payload), data=payload.hex(),
                  reason=reason, ms=now_ms)
        self._payload_plus.clear()
        self._payload_plus_ms = None
        self._escape_candidate = False
        self._escape_ms = None
        self._last_payload_ms = now_ms
        return ('data', payload)

    def _abort_escape(self, now_ms, requests, reason):
        payload = bytes(self._payload_plus)
        self._log('escape_aborted', bytes=len(payload), data=payload.hex(),
                  reason=reason, ms=now_ms)
        requests.append(('data', payload))
        self._payload_plus.clear()
        self._payload_plus_ms = None
        self._escape_candidate = False
        self._escape_ms = None
        self._last_payload_ms = now_ms

    def _consume_escape(self, now_ms, reason):
        count = len(self._payload_plus)
        self._log('escape', bytes=count, reason=reason, ms=now_ms,
                  timing='batch')
        self._escape_pending_reset()
        self._last_payload_ms = now_ms
        self.state = COMMAND
        self._code(RESULT_OK)

    def _escape_pending_reset(self):
        self._payload_plus.clear()
        self._payload_plus_ms = None
        self._escape_candidate = False
        self._escape_ms = None

    # ---- command mode ---------------------------------------------------
    def _feed_command(self, value, now_ms, requests):
        if value in (0x00, 0x0A):
            # Inert NUL padding and stray line feeds: DeskMate Telecom prefixes
            # its hang-up escape with a NUL and follows CR with LF.
            return
        if value == 0x2B:
            if not self._line:
                # An escape run at the start of a line is not command text.
                # Telecom sends "+++AT H" as one burst, so the run is consumed
                # and reported; a run of four or more is consumed as one run.
                self._plus += 1
                if self._plus == 3:
                    self._log('escape_in_command_mode', ms=now_ms)
                return
            self._line.append(value)
            if self.config.echo:
                self._write(bytes([value]))
            return
        if self._plus:
            if self._plus >= 3:
                self._plus = 0
            else:
                self._line.extend(b'+' * self._plus)
                if self.config.echo:
                    self._write(b'+' * self._plus)
                self._plus = 0
        if value == 0x08:
            if self._line:
                self._line.pop()
                if self.config.echo:
                    self._write(b'\x08 \x08')
            return
        if value == 0x0D:
            if self.config.echo:
                self._write(b'\r\n')
            command = bytes(self._line).decode('ascii', 'replace')
            self._line.clear()
            self._expect_lf = True
            requests.extend(self._command(command, now_ms))
            return
        self._line.append(value)
        if self.config.echo:
            self._write(bytes([value]))

    def _unsupported(self, text, token, now_ms):
        self.unsupported.append(token)
        self._log('unsupported_command', text=text, token=token, ms=now_ms)
        self._code(RESULT_ERROR)

    def _command(self, command, now_ms):
        """Parse one command line, left to right, as Hayes modems do.

        A line may carry several commands (DeskMate Telecom sends
        ``AT X1 S10=20 DT5550100``).  Registers and selectors this modem does
        not model are recorded and reported as recorded-only, because a terminal
        program must be able to finish its setup sequence before it can dial.
        They are not claimed to have any effect.
        """
        text = command.strip()
        upper = text.upper()
        if not upper.startswith('AT'):
            if text:
                self._code(RESULT_ERROR)
            return []
        body = ''.join(upper[2:].split())
        requests = []
        index = 0
        while index < len(body):
            rest = body[index:]
            char = rest[0]
            if char == 'D':
                number = rest[1:]
                while number[:1] in ('T', 'P', 'W'):
                    number = number[1:]
                number = ''.join(ch for ch in number if ch.isdigit())
                number = number or self._last_number
                if not number:
                    self._code(RESULT_NO_DIALTONE)
                    return []
                self._last_number = number
                self.dialing = True
                self.implemented.add('D')
                requests.append(('dial', number))
                return requests
            if char == 'S':
                parsed = self._parse_register(rest, now_ms)
                if parsed is None:
                    self._unsupported(text, 'S', now_ms)
                    return []
                consumed, name, value = parsed
                self.registers[name] = value
                if name == 'S0':
                    self.config.auto_answer = max(0, min(9, value))
                    self.implemented.add('S0')
                else:
                    self.accepted_unimplemented.add(name)
                    self._log('selector_recorded', selector=name, value=value, ms=now_ms)
                index += consumed
                continue
            if char in ('E', 'V'):
                digit = rest[1:2]
                if digit not in ('0', '1'):
                    self._unsupported(text, char, now_ms)
                    return []
                if char == 'E':
                    self.config.echo = digit == '1'
                else:
                    self.config.verbose = digit == '1'
                self.implemented.add(char)
                self._log('applied', command=char + digit, ms=now_ms)
                index += 2
                continue
            if char in 'XMQ':
                digit = rest[1:2]
                if not digit.isdigit():
                    self._unsupported(text, char, now_ms)
                    return []
                self.selectors[char] = int(digit)
                self.accepted_unimplemented.add(char)
                self._log('selector_recorded', selector=char, value=int(digit), ms=now_ms)
                index += 2
                continue
            if char == '&':
                name = rest[:2]
                digit = rest[2:3]
                if name not in ('&C', '&D', '&K') or not digit.isdigit():
                    self._unsupported(text, name or '&', now_ms)
                    return []
                self.selectors[name] = int(digit)
                self.accepted_unimplemented.add(name)
                self._log('selector_recorded', selector=name, value=int(digit), ms=now_ms)
                index += 3
                continue
            if char == 'H':
                index += 1
                if self.connected:
                    self._carrier(False)
                    self.connected = False
                    self.state = COMMAND
                    self._escape_pending_reset()
                    self._code(RESULT_NO_CARRIER)
                    self._log('local_hangup', ms=now_ms)
                    self.implemented.add('H')
                    return [('hangup', None)]
                if self.dialing:
                    self.dialing = False
                    self._code(RESULT_OK)
                    self._log('dial_cancelled', reason='local_hangup', ms=now_ms)
                    self.implemented.add('H')
                    return [('cancel', None)]
                continue
            if char == 'A':
                index += 1
                if not self.ringing:
                    self._code(RESULT_NO_CARRIER)
                    return []
                self.implemented.add('A')
                requests.append(('answer', None))
                continue
            if char == 'O':
                index += 1
                if not self.connected:
                    self._code(RESULT_ERROR)
                    return []
                self.state = DATA
                self._escape_pending_reset()
                # Returning online starts a fresh guard window, exactly as a new
                # connection does; no immediate escape without silence.
                self._last_payload_ms = now_ms
                self.implemented.add('O')
                self._log('online', ms=now_ms)
                continue
            if char == 'Z':
                index += 1
                was = {'connected': self.connected, 'dialing': self.dialing}
                self._reset()
                self.implemented.add('Z')
                requests.append(('reset', was))
                continue
            if char == 'I':
                index += 1
                while rest[index:index + 1].isdigit():
                    index += 1
                self.implemented.add('I')
                self._emit(self.config.identity)
                continue
            self._unsupported(text, char, now_ms)
            return []
        self._code(RESULT_OK)
        self._log('command', text=text, ms=now_ms)
        return requests

    def _parse_register(self, rest, now_ms):
        end = rest.find('=')
        if end < 0 or not rest[1:end].isdigit():
            return None
        digits = rest[end + 1:]
        stop = 0
        while stop < len(digits) and digits[stop].isdigit():
            stop += 1
        if stop == 0:
            return None
        name = 'S' + rest[1:end]
        value = int(digits[:stop])
        return end + 1 + stop, name, value

    def _reset(self):
        self.state = COMMAND
        self.connected = False
        self.dialing = False
        self.ringing = False
        self._incoming = None
        self._next_ring_ms = None
        self._line.clear()
        self._plus = 0
        self._escape_pending_reset()
        self._last_payload_ms = None
        self._expect_lf = False
        self.registers.clear()
        self.selectors.clear()
        self.config.echo = self._defaults['echo']
        self.config.verbose = self._defaults['verbose']
        self.config.auto_answer = self._defaults['auto_answer']
        self.registers['S0'] = self.config.auto_answer
        self._carrier(False)
        self._log('reset')


class ModemPair:
    """Two virtual modems joined by a private, in-process line."""

    def __init__(self, a, b, journal=None):
        self.a = a
        self.b = b
        self.journal = journal
        self.totals = {'a_to_b': 0, 'b_to_a': 0}
        self.offered = {'a_to_b': 0, 'b_to_a': 0}
        self.accounting = DeliveryAccounting()
        self.events = []
        self.pending_call = None
        self.port_baseline = {}
        self.undelivered = []
        self.termination = None
        self.failed = False
        self.aborted = False
        self._withheld = set()
        a.on_answer = self._auto_answered
        b.on_answer = self._auto_answered

    def _auto_answered(self, modem, now_ms):
        self.answer(modem, now_ms)

    def _record(self, event):
        self.events.append(event)
        if self.journal is not None:
            self.journal(event)

    def _peer(self, modem):
        return self.b if modem is self.a else self.a

    def _direction(self, modem):
        return 'a_to_b' if modem is self.a else 'b_to_a'

    def _transfer(self, direction, data):
        """Record a write the destination's device accepted in full."""
        self.totals[direction] += len(data)
        self._record({'event': 'data', 'direction': direction, 'bytes': len(data),
                      'data': data.hex()})

    def _account_write(self, receipt):
        """Account for a destination write receipt without counting attempts."""
        if receipt.status == ACCEPTED:
            self.accounting.accepted += receipt.accepted
        elif receipt.status == PARTIAL:
            self.accounting.accepted += receipt.accepted
            self.accounting.partial += receipt.offered
        elif receipt.status == REJECTED:
            self.accounting.rejected += receipt.offered
        else:
            self.accounting.unknown += receipt.offered

    def accounting_summary(self):
        summary = self.accounting.to_dict()
        summary['totals'] = dict(self.totals)
        summary['offered_by_direction'] = dict(self.offered)
        summary['port_baseline'] = {key: dict(value)
                                    for key, value in self.port_baseline.items()}
        summary['port_baseline_note'] = (
            'cumulative taken and input-queue depth at each port\'s first read; '
            'bytes taken before that baseline are not in port_consumed, but bytes '
            'already queued then are, so port_consumed is not a peer-payload count')
        return summary

    def abort(self, now_ms, reason):
        """End a failed session without offering anything still buffered."""
        self._record({'event': 'session_aborted', 'reason': str(reason), 'ms': now_ms})
        return self.close(now_ms, aborted=True)

    def close(self, now_ms, aborted=False):
        """Terminate the session and return its four-population accounting.

        A healthy session flushes held payload so an interrupted plus run is not
        lost.  An aborted session never writes that payload to the destination
        that already failed: it is recorded byte for byte as undelivered.  The
        distinction between accepted, pending, consumed and verified bytes is
        kept in the termination report; none of them implies application processing.
        """
        if self.termination is not None:
            return self.termination
        self.aborted = bool(aborted or self.failed)
        if self.aborted:
            self.failed = True
            for modem in (self.a, self.b):
                self._withhold(modem, 'session_aborted', now_ms)
        else:
            for modem in (self.a, self.b):
                try:
                    for payload in modem.flush(now_ms):
                        self._handle(modem, payload, now_ms)
                except (DeliveryError, LinkError) as exc:
                    self.failed = True
                    self.aborted = True
                    self._record({'event': 'flush_failed',
                                  'station': self._key(modem),
                                  'error': str(exc), 'ms': now_ms})
                    for other in (self.a, self.b):
                        self._withhold(other, 'flush_failed', now_ms)
                    break
        self.termination = self._termination()
        return self.termination

    def _termination(self):
        return {
            'status': 'incomplete' if self.aborted else 'complete',
            'accepted': self.accounting.accepted,
            'pending': {'a': self.a.last_pending, 'b': self.b.last_pending},
            'pending_semantics': ('destination device input-queue depth at its last '
                                  'write receipt; not application processing'),
            'port_consumed': self.accounting.port_consumed,
            'port_consumed_semantics': (
                'aggregate destination UART taken; includes modem-generated '
                'responses and pre-baseline queue, so it is not a peer-payload sum'),
            'verified': self.accounting.verified,
            'undelivered': list(self.undelivered),
            'undelivered_bytes': sum(item['bytes'] for item in self.undelivered),
            'undelivered_semantics': ('buffered bytes never offered to the peer; '
                                      'identities are preserved in the receipt'),
        }

    def _key(self, modem):
        return 'a' if modem is self.a else 'b'

    def _withhold(self, modem, reason, now_ms):
        """Record buffered bytes without delivering them to the failed peer."""
        key = self._key(modem)
        payload = modem.pending_payload()
        command = modem.pending_command()
        if payload and (key, 'payload') not in self._withheld:
            self._withheld.add((key, 'payload'))
            self.undelivered.append({'station': key, 'kind': 'payload',
                                     'bytes': len(payload), 'data': payload.hex(),
                                     'reason': reason})
            self._record({'event': 'payload_withheld', 'station': key,
                          'bytes': len(payload), 'data': payload.hex(),
                          'reason': reason, 'ms': now_ms})
        if command and (key, 'command') not in self._withheld:
            self._withheld.add((key, 'command'))
            self.undelivered.append({'station': key, 'kind': 'unterminated_command',
                                     'bytes': len(command), 'data': command.hex(),
                                     'reason': reason})
            self._record({'event': 'command_withheld', 'station': key,
                          'bytes': len(command), 'data': command.hex(),
                          'reason': reason, 'ms': now_ms})

    def dial(self, modem, number, now_ms):
        number = ''.join(ch for ch in number if ch.isdigit())
        if not number:
            modem.dialing = False
            modem._code(RESULT_NO_DIALTONE)
            return
        peer = self._peer(modem)
        if modem.connected or self.pending_call is not None:
            # The command parser already set dialing for this attempt; a busy
            # outcome must not leave the station permanently "dialling".  An
            # existing call of this station's own stays pending, so its flag
            # remains set; any other busy result clears it.
            pending = self.pending_call
            modem.dialing = pending is not None and pending['caller'] is modem
            modem._code(RESULT_BUSY)
            self._record({'event': 'busy', 'from': modem.number, 'number': number,
                          'reason': 'originating station is already in a call'})
            return
        if not number.lstrip('0') == peer.number.lstrip('0'):
            modem.dialing = False
            modem._code(RESULT_NO_ANSWER)
            self._record({'event': 'dial_failed', 'from': modem.number, 'number': number})
            return
        token = peer.offer_call(now_ms, caller=modem.number)
        if token is None:
            modem.dialing = False
            modem._code(RESULT_BUSY)
            self._record({'event': 'busy', 'from': modem.number, 'number': number})
            return
        self.pending_call = {'caller': modem, 'callee': peer, 'token': token,
                             'number': number, 'since_ms': now_ms}
        self._record({'event': 'dial', 'from': modem.number, 'number': number, 'ms': now_ms})

    def answer(self, modem, now_ms):
        pending = self.pending_call
        if pending is None or pending['callee'] is not modem:
            # No live call to answer; do not let a stale RING become a link.
            # Clear any stale ring state and answer with NO CARRIER rather than
            # silently doing nothing, which would leave the caller pending.
            modem.cancel_incoming(now_ms, reason='no_pending_call')
            modem._code(RESULT_NO_CARRIER)
            return
        if not modem.answer(now_ms):
            return
        caller = pending['caller']
        self.pending_call = None
        caller.dialing = False
        modem.joined(now_ms)
        caller.joined(now_ms)
        self._record({'event': 'connection', 'a': self.a.number, 'b': self.b.number,
                      'ms': now_ms, 'baud': modem.config.baud})

    def cancel(self, modem, now_ms, reason='caller_hangup'):
        pending = self.pending_call
        if pending is None or pending['caller'] is not modem:
            return
        pending['callee'].cancel_incoming(now_ms, reason=reason)
        modem.dialing = False
        self.pending_call = None
        self._record({'event': 'call_cancelled', 'from': modem.number,
                      'number': pending['number'], 'reason': reason, 'ms': now_ms})

    def hangup(self, modem, now_ms):
        self._peer(modem).peer_hung_up(now_ms)
        self._record({'event': 'hangup', 'by': modem.number, 'ms': now_ms})

    def reset(self, modem, was, now_ms):
        pending = self.pending_call
        if pending is not None and pending['callee'] is modem:
            # The answering side reset while ringing: the caller must not be
            # left dialling or later become connected to a reset endpoint.
            caller = pending['caller']
            caller.dialing = False
            caller._code(RESULT_NO_CARRIER)
            self.pending_call = None
            self._record({'event': 'call_aborted', 'from': caller.number,
                          'reason': 'callee_reset', 'ms': now_ms})
        if was.get('dialing'):
            self.cancel(modem, now_ms, reason='local_reset')
        if was.get('connected'):
            self._peer(modem).peer_hung_up(now_ms, reason='local_reset')
            self._record({'event': 'reset_disconnected', 'by': modem.number, 'ms': now_ms})

    def _handle(self, modem, payload, now_ms):
        kind, value = payload
        if kind == 'data':
            direction = self._direction(modem)
            peer = self._peer(modem)
            offered = len(value)
            self.offered[direction] += offered
            self.accounting.offered += offered
            try:
                accepted = peer.deliver(value)
            except DeliveryError as exc:
                self.failed = True
                if exc.receipt is not None:
                    self._account_write(exc.receipt)
                    peer.last_pending = exc.receipt.pending
                else:
                    self.accounting.refused_by_guest += offered
                self._record({'event': 'delivery_failed', 'direction': direction,
                              'offered': offered,
                              'receipt': exc.receipt.as_dict() if exc.receipt else None,
                              'error': str(exc)})
                raise
            if accepted != offered:
                self.failed = True
                self.accounting.refused_by_guest += offered
                self._record({'event': 'delivery_refused', 'direction': direction,
                              'offered': offered, 'accepted': accepted})
                raise DeliveryError(
                    f'{direction}: destination accepted {accepted} of {offered} bytes')
            self.accounting.accepted += accepted
            self._transfer(direction, value)
        elif kind == 'dial':
            self.dial(modem, value, now_ms)
        elif kind == 'answer':
            self.answer(modem, now_ms)
        elif kind == 'hangup':
            self.hangup(modem, now_ms)
        elif kind == 'cancel':
            self.cancel(modem, now_ms)
        elif kind == 'reset':
            self.reset(modem, value, now_ms)

    def feed(self, modem, data, now_ms):
        for payload in modem.feed(data, now_ms):
            self._handle(modem, payload, now_ms)

    def tick(self, now_ms):
        """Run both modems' timers and apply the requests they return."""
        for modem in (self.a, self.b):
            for payload in modem.tick(now_ms):
                self._handle(modem, payload, now_ms)

    def flush(self, now_ms):
        """Resolve bytes still held by either modem at the end of a session.

        After a failure there is no healthy destination to receive them, so held
        bytes are recorded as undelivered instead of being offered.
        """
        if self.termination is not None:
            return
        if self.failed:
            for modem in (self.a, self.b):
                self._withhold(modem, 'session_aborted', now_ms)
            return
        for modem in (self.a, self.b):
            for payload in modem.flush(now_ms):
                self._handle(modem, payload, now_ms)

    def pump(self, ports, now_ms):
        """Read both ports, feed both modems, run timers, apply status lines.

        ``now_ms`` is the caller's monotonic host clock.  Guest timestamps are
        recorded as provenance only: the two guests boot independently and their
        clocks are not comparable, so they are never used for modem timing.
        """
        if self.failed:
            raise DeliveryError('session already failed; refusing further delivery')
        for modem, port in ((self.a, ports[0]), (self.b, ports[1])):
            key = self._key(modem)
            try:
                data, meta = port.receive_all()
            except LinkError:
                self.failed = True
                raise
            lost = meta.get('lost') or 0
            delta = meta.get('consumed_delta') or 0
            if meta.get('baseline'):
                self.port_baseline[key] = {'taken': meta.get('initial_taken'),
                                           'pending': meta.get('initial_pending')}
            self.accounting.observed += len(data)
            self.accounting.port_consumed += delta
            self._record({'event': 'observed', 'station': modem.name or modem.number,
                          'bytes': len(data), 'data': data.hex(),
                          'guest_ms': meta.get('ms'), 'host_ms': now_ms,
                          'last_ms': meta.get('last_ms'), 'from': meta.get('from'),
                          'next': meta.get('next'), 'lost': lost,
                          'taken': meta.get('taken'), 'consumed_delta': delta,
                          'pending': meta.get('pending'),
                          'reads': meta.get('reads'),
                          'drained': meta.get('drained'),
                          'baseline': meta.get('baseline'),
                          'initial_taken': meta.get('initial_taken'),
                          'initial_pending': meta.get('initial_pending')})
            if lost:
                self.failed = True
                self._record({'event': 'observed_loss', 'station': modem.name or modem.number,
                              'lost': lost, 'guest_ms': meta.get('ms'), 'host_ms': now_ms})
                raise DeliveryError(
                    f'{modem.name or modem.number}: {lost} transmitted bytes were dropped '
                    'before the relay read them; the session cannot be verified')
            if data:
                self.feed(modem, data, now_ms)
        self.tick(now_ms)
        for modem, port in ((self.a, ports[0]), (self.b, ports[1])):
            port.set_lines(dcd=modem.line_state()['dcd'], ri=1 if modem.ringing else 0)
        return list(self.events)
