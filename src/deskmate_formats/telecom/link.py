"""Serial channel and null-modem relay over the 86Box automation serial backend.

The emulator's ``automation`` character device exposes one guest COM port as a
byte stream with absolute positions, plus the modem status lines the guest sees.
A ``SerialPort`` is that endpoint; the two stations of a paired experiment are
joined by host code in this module, not by the emulator.

Receipt semantics are pinned to the automation implementation in the tested
86Box build (``src/automation.c``, protocol 1), not invented here:

``serial read <port> [<from> [<max>]]``
    ``from`` is clamped to the oldest retained byte (reporting ``lost``) and to
    ``pos`` when the request is ahead of the guest.  ``next`` is ``from`` plus
    the returned byte count, and ``from <= next <= pos`` always holds.
    ``lost`` counts bytes the transport had already dropped before ``from``, and
    is exactly ``from - requested`` when it is non-zero.  ``taken`` is the
    cumulative count of bytes the guest UART has taken from the input queue;
    ``pending`` is the input queue depth.  ``last_ms`` is the emulated time of
    the last guest-transmitted byte and ``ms`` is the emulated time of the read.

``serial write <port> <hex>``
    Either the whole string is queued (``queued`` equals its length) or the
    command fails.  A partial or unreported success is therefore a protocol
    mismatch, classified explicitly rather than treated as delivery.

Nothing here infers an application action.  ``receive`` returns what the guest
character device transmitted, byte for byte, with the emulator's own loss and
consumption counters; ``send`` returns a receipt that says whether the emulator
accepted every offered byte, and the relay refuses to continue when it cannot
establish that.  Attempted writes are never counted as delivery.

Delivery vocabulary used by the journal and the campaign report:

``observed``
    Bytes the guest's UART transmitted, as reported by the automation device.
``retained``
    Bytes still held by the transport for a reader (``pos - next``).
``offered``
    Bytes the relay asked the destination's device to accept.
``accepted``
    Bytes the destination's device reported as queued.
``consumed``
    Bytes the destination guest's UART demonstrably took, from the pinned
    ``taken`` counter.  This is port-level consumption, not proof that the
    application processed them.
``verified``
    Bytes independently confirmed in the native application or a saved artifact.
    Only an external check can set this; the transport never does.
"""
from dataclasses import dataclass, field

MAX_CHUNK = 4096
READ_FIELDS = ('ok', 'port', 'attached', 'data', 'from', 'next', 'pos', 'lost',
               'last_ms', 'pending', 'taken', 'ms')
INT_FIELDS = ('from', 'next', 'pos', 'lost', 'last_ms', 'pending', 'taken', 'ms')

#: Byte-accounting states a write receipt can carry.
ACCEPTED = 'accepted'
PARTIAL = 'partial'
REJECTED = 'rejected'
UNKNOWN = 'unknown'


class LinkError(RuntimeError):
    """The automation serial endpoint refused or lost a request."""


class DeliveryError(LinkError):
    """Byte delivery cannot be established, so continuing would corrupt data.

    ``receipt`` carries the destination's write receipt when one was observed,
    so callers can account for a partial or refused write before stopping.
    """

    def __init__(self, message, receipt=None):
        super().__init__(message)
        self.receipt = receipt


@dataclass(frozen=True)
class SendReceipt:
    """What the destination device reported for one offered byte string."""

    offered: int
    queued: int | None
    status: str
    pending: int | None = None

    @property
    def accepted(self):
        return self.queued if self.queued is not None else 0

    def as_dict(self):
        return {'offered': self.offered, 'queued': self.queued,
                'status': self.status, 'pending': self.pending}


@dataclass
class DeliveryAccounting:
    """Cumulative counters behind the delivery vocabulary above."""

    observed: int = 0
    observed_lost: int = 0
    offered: int = 0
    accepted: int = 0
    partial: int = 0
    rejected: int = 0
    unknown: int = 0
    consumed: int = 0
    refused_by_guest: int = 0
    verified: int = 0

    def to_dict(self):
        return {
            'observed': self.observed,
            'observed_lost': self.observed_lost,
            'offered': self.offered,
            'accepted': self.accepted,
            'partial': self.partial,
            'rejected': self.rejected,
            'unknown': self.unknown,
            'consumed': self.consumed,
            'refused_by_guest': self.refused_by_guest,
            'verified': self.verified,
            'consumed_semantics': ('port-level bytes the destination UART took, '
                                   'from the pinned taken counter; not proof of '
                                   'application processing'),
            'verified_semantics': 'only bytes confirmed outside the transport count',
        }


def _require_int(reply, name, port):
    value = reply.get(name)
    if type(value) is not int or value < 0:
        raise LinkError(f'COM{port} read returned an invalid {name!r}')
    return value


@dataclass
class SerialPort:
    """One guest COM port addressed through an authenticated automation client."""

    client: object
    port: int = 1
    name: str = ''
    _position: int | None = None
    _taken: int | None = None
    _pos: int | None = None
    _lines: dict = field(default_factory=lambda: {'cts': 1, 'dsr': 1, 'dcd': 1, 'ri': 0})

    def __post_init__(self):
        if type(self.port) is not int or not 1 <= self.port <= 4:
            raise ValueError('port must be a COM index in 1..4')

    def state(self):
        """The emulator's report for this port, or LinkError if it is absent."""
        for entry in self.client.info().get('serial', []):
            if entry.get('port') == self.port:
                return entry
        raise LinkError(f'COM{self.port} is not reported by the emulator')

    def _read(self, start):
        try:
            reply = self.client._call(f'serial read {self.port} {start} {MAX_CHUNK}')
        except Exception as exc:  # transport and command errors are both failures here
            raise LinkError(f'COM{self.port} read failed: {exc}') from exc
        if not isinstance(reply, dict):
            raise LinkError(f'COM{self.port} read returned a non-object reply')
        missing = [name for name in READ_FIELDS if name not in reply]
        if missing:
            raise LinkError(f'COM{self.port} read reply lacks {", ".join(missing)}')
        if reply.get('ok') is not True:
            raise LinkError(f'COM{self.port} read was refused by the emulator')
        if reply.get('port') != self.port:
            raise LinkError(f'COM{self.port} read answered for port {reply.get("port")!r}')
        if reply.get('attached') is not True:
            raise LinkError(f'COM{self.port} is not attached to a guest serial device')
        return reply

    def position(self):
        """Absolute count of bytes this guest has transmitted."""
        return self._read(0)['pos']

    def pending(self):
        """Input bytes the device still holds for this guest."""
        if self._position is None:
            return self._read(0)['pending']
        return self._read(self._position)['pending']

    def receive(self):
        """Bytes the guest transmitted since the previous call.

        The reply is validated against the pinned protocol: positions must be
        ordered, the byte span must equal the returned data, ``lost`` must equal
        the skipped span, and the loss, consumption, input-queue and timestamp
        counters must be non-negative integers.  ``meta['lost']`` is non-zero
        when the emulator had already dropped older bytes; that is reported,
        never hidden.  ``meta['consumed_delta']`` is how many previously queued
        bytes the guest UART took since the previous read.  The first read
        establishes the cumulative counter's baseline, so bytes taken before
        observation began are reported as ``taken_total`` but are not counted as
        consumption of relayed bytes.
        """
        start = 0 if self._position is None else self._position
        reply = self._read(start)
        values = {name: _require_int(reply, name, self.port) for name in INT_FIELDS}
        from_, next_, pos = values['from'], values['next'], values['pos']
        lost = values['lost']
        try:
            data = bytes.fromhex(reply['data'])
        except (TypeError, ValueError) as exc:
            raise LinkError(f'COM{self.port} read returned malformed hex') from exc
        if len(data) != next_ - from_:
            raise LinkError(
                f'COM{self.port} read returned {len(data)} bytes for a span of '
                f'{next_ - from_}')
        if next_ < from_ or pos < next_:
            raise LinkError(
                f'COM{self.port} read reported an impossible span '
                f'from={from_} next={next_} pos={pos}')
        if start > pos:
            # The protocol clamps a read past the end of what the guest sent.
            if from_ != pos or next_ != pos or lost:
                raise LinkError(
                    f'COM{self.port} read past pos {pos} did not clamp to {pos}')
        else:
            if from_ < start:
                raise LinkError(
                    f'COM{self.port} read started before the requested position')
            if from_ - start != lost:
                raise LinkError(
                    f'COM{self.port} read reported loss {lost} for a skipped span '
                    f'of {from_ - start}')
        if values['last_ms'] > values['ms']:
            raise LinkError(f'COM{self.port} read reported last_ms after ms')
        if self._pos is not None and pos < self._pos:
            raise LinkError(f'COM{self.port} read moved pos backwards')
        if self._taken is not None and values['taken'] < self._taken:
            raise LinkError(f'COM{self.port} read moved taken backwards')
        consumed_delta = 0 if self._taken is None else values['taken'] - self._taken
        self._pos = pos
        self._taken = values['taken']
        self._position = next_
        reply['retained'] = pos - next_
        reply['consumed_delta'] = consumed_delta
        reply['taken_total'] = values['taken']
        return data, reply

    def send(self, data):
        """Offer bytes to the guest and report exactly what the device accepted."""
        if not isinstance(data, (bytes, bytearray)) or not data:
            raise ValueError('send requires non-empty bytes')
        payload = bytes(data)
        try:
            reply = self.client._call(f'serial write {self.port} {payload.hex()}')
        except Exception as exc:
            raise LinkError(f'COM{self.port} write failed: {exc}') from exc
        return self._receipt(payload, reply)

    def _receipt(self, payload, reply):
        if not isinstance(reply, dict):
            raise LinkError(f'COM{self.port} write returned a non-object reply')
        if reply.get('ok') is not True:
            raise LinkError(f'COM{self.port} write was refused by the emulator')
        if reply.get('port') not in (None, self.port):
            raise LinkError(f'COM{self.port} write answered for port {reply.get("port")!r}')
        pending = reply.get('pending')
        if pending is not None and (type(pending) is not int or pending < 0):
            raise LinkError(f'COM{self.port} write returned an invalid pending count')
        queued = reply.get('queued')
        if queued is None:
            return SendReceipt(len(payload), None, UNKNOWN, pending)
        if type(queued) is not int or queued < 0:
            raise LinkError(f'COM{self.port} write reported an invalid queue count')
        if queued > len(payload):
            raise LinkError(
                f'COM{self.port} write reported {queued} queued for {len(payload)} offered')
        if queued == len(payload):
            return SendReceipt(len(payload), queued, ACCEPTED, pending)
        if queued == 0:
            return SendReceipt(len(payload), 0, REJECTED, pending)
        return SendReceipt(len(payload), queued, PARTIAL, pending)

    def set_lines(self, cts=None, dsr=None, dcd=None, ri=None):
        """Drive the modem status lines; omitted lines keep their last value."""
        values = dict(self._lines)
        for key, value in (('cts', cts), ('dsr', dsr), ('dcd', dcd), ('ri', ri)):
            if value is not None:
                values[key] = 1 if value else 0
        try:
            reply = self.client._call(
                f"serial lines {self.port} {values['cts']} {values['dsr']} "
                f"{values['dcd']} {values['ri']}")
        except Exception as exc:
            raise LinkError(f'COM{self.port} line control failed: {exc}') from exc
        if isinstance(reply, dict) and reply.get('ok') is not True:
            raise LinkError(f'COM{self.port} line control was refused by the emulator')
        self._lines = values
        return reply

    def check_attached(self):
        entry = self.state()
        if entry.get('device') != 'automation':
            raise LinkError(
                f"COM{self.port} uses backend {entry.get('device')!r}, not 'automation'")
        return entry


def encode_text(text, newline=b'\r\n'):
    """CP437-free ASCII encoding helper for synthetic experiment strings."""
    if not isinstance(text, str):
        raise TypeError('text must be str')
    try:
        raw = text.encode('ascii')
    except UnicodeEncodeError as exc:
        raise ValueError('only ASCII is used for synthetic station text') from exc
    return raw + newline


class NullModem:
    """Bidirectional byte relay between two stations; the Layer A transport.

    Each ``pump`` call moves whatever either guest transmitted to the other
    guest's receiver, records the transfer and returns the events.  It performs
    no framing, interpretation or repair: what one station sent is what the
    other station was offered.

    ``strict`` (the default) fails closed: a read that reports dropped bytes, a
    write the destination only partly queued, or a write whose acceptance the
    device did not report raises :class:`DeliveryError` after journaling the
    condition.  Continuing past that point would silently corrupt a transfer, so
    callers that cannot recover must stop the session and keep the receipt.

    In this two-station topology each guest has exactly one counterpart, so the
    pinned ``taken`` counter gives consumed bytes per direction: what station B
    took came from A, and what A took came from B.  Application processing is
    still not observable.
    """

    def __init__(self, station_a, station_b, journal=None, strict=True):
        self.a = station_a
        self.b = station_b
        self.journal = journal
        self.strict = strict
        self.totals = {'a_to_b': 0, 'b_to_a': 0}
        self.offered = {'a_to_b': 0, 'b_to_a': 0}
        self.consumed = {'a': 0, 'b': 0}
        self.accounting = DeliveryAccounting()
        self.events = []

    def _record(self, event):
        self.events.append(event)
        if self.journal is not None:
            self.journal(event)

    def _fail(self, station, direction, reason, **fields):
        self._record({'event': 'delivery_failure', 'station': station.name,
                      'direction': direction, 'reason': reason, **fields})
        if self.strict:
            raise DeliveryError(f'{station.name}: {reason}')

    def pump(self):
        delivered = []
        for source, target, label in ((self.a, self.b, 'a_to_b'), (self.b, self.a, 'b_to_a')):
            try:
                data, meta = source.receive()
            except LinkError as exc:
                self._record({'event': 'receive_error', 'station': source.name,
                              'direction': label, 'error': str(exc)})
                if self.strict:
                    raise
                continue
            self.accounting.observed += len(data)
            delta = meta.get('consumed_delta') or 0
            self.accounting.consumed += delta
            self.consumed[source.name] += delta
            lost = meta.get('lost') or 0
            if lost:
                self.accounting.observed_lost += lost
                self._fail(source, label, 'transmitted bytes were dropped before the relay read them',
                           lost=lost, last_ms=meta.get('last_ms'))
            if not data:
                continue
            self.accounting.offered += len(data)
            self.offered[label] += len(data)
            try:
                receipt = target.send(data)
            except LinkError as exc:
                self._record({'event': 'send_error', 'station': target.name,
                              'direction': label, 'error': str(exc), 'data': data.hex()})
                if self.strict:
                    raise
                continue
            if receipt.status == ACCEPTED:
                self.accounting.accepted += receipt.accepted
            elif receipt.status == PARTIAL:
                self.accounting.accepted += receipt.accepted
                self.accounting.partial += receipt.offered
            elif receipt.status == REJECTED:
                self.accounting.rejected += receipt.offered
            else:
                self.accounting.unknown += receipt.offered
            if receipt.status != ACCEPTED:
                self._fail(target, label, f'destination reported {receipt.status} acceptance',
                           offered=receipt.offered, queued=receipt.queued, data=data.hex())
                if receipt.accepted:
                    self.totals[label] += receipt.accepted
                continue
            self.totals[label] += receipt.accepted
            event = {'event': 'relay', 'direction': label, 'bytes': len(data),
                     'data': data.hex(), 'from_position': meta['from'],
                     'to_position': meta['next'], 'last_ms': meta['last_ms'],
                     'read_ms': meta['ms'], 'consumed_delta': delta,
                     'queued': receipt.queued, 'status': receipt.status,
                     'retained': meta.get('retained')}
            delivered.append(event)
            self._record(event)
        return delivered

    def accounting_summary(self):
        summary = self.accounting.to_dict()
        summary['consumed_by_direction'] = {'a_to_b': self.consumed['b'],
                                            'b_to_a': self.consumed['a']}
        return summary
