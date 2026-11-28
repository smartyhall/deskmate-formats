"""Serial channel and null-modem relay over the 86Box automation serial backend.

The emulator's ``automation`` character device exposes one guest COM port as a
byte stream with positions, plus the modem status lines the guest sees.  A
``SerialPort`` is that endpoint; the two stations of a paired experiment are
joined by host code in this module, not by the emulator.

Nothing here infers an application action.  ``SerialPort.receive`` returns what
the guest character device transmitted, byte for byte, and
``SerialPort.send`` queues bytes the guest will take at its own configured
baud rate.
"""
from dataclasses import dataclass, field

MAX_CHUNK = 4096


class LinkError(RuntimeError):
    """The automation serial endpoint refused or lost a request."""


@dataclass
class SerialPort:
    """One guest COM port addressed through an authenticated automation client."""

    client: object
    port: int = 1
    name: str = ''
    _position: int | None = None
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
        return reply

    def position(self):
        """Absolute count of bytes this guest has transmitted."""
        return self._read(0)['pos']

    def receive(self):
        """Bytes the guest transmitted since the previous call.

        The first call returns everything the port still retains.  ``lost`` in
        the returned record is non-zero when the emulator had already dropped
        older bytes; that is reported, never hidden.
        """
        if self._position is None:
            self._position = 0
        reply = self._read(self._position)
        data = bytes.fromhex(reply['data'])
        self._position = reply['next']
        return data, reply

    def send(self, data):
        """Queue bytes for the guest; delivery is paced by its UART settings."""
        if not isinstance(data, (bytes, bytearray)) or not data:
            raise ValueError('send requires non-empty bytes')
        try:
            return self.client._call(f'serial write {self.port} {bytes(data).hex()}')
        except Exception as exc:
            raise LinkError(f'COM{self.port} write failed: {exc}') from exc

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
    other station was given.
    """

    def __init__(self, station_a, station_b, journal=None):
        self.a = station_a
        self.b = station_b
        self.journal = journal
        self.totals = {'a_to_b': 0, 'b_to_a': 0}
        self.events = []

    def _record(self, event):
        self.events.append(event)
        if self.journal is not None:
            self.journal(event)

    def pump(self):
        delivered = []
        for source, target, label in ((self.a, self.b, 'a_to_b'), (self.b, self.a, 'b_to_a')):
            try:
                data, meta = source.receive()
            except LinkError as exc:
                self._record({'event': 'receive_error', 'station': source.name,
                              'direction': label, 'error': str(exc)})
                continue
            if not data:
                continue
            try:
                reply = target.send(data)
            except LinkError as exc:
                self._record({'event': 'send_error', 'station': target.name,
                              'direction': label, 'error': str(exc), 'data': data.hex()})
                continue
            self.totals[label] += len(data)
            event = {'event': 'relay', 'direction': label, 'bytes': len(data),
                     'data': data.hex(), 'from_position': meta['from'],
                     'to_position': meta['next'], 'guest_ms': meta['ms'],
                     'queued': reply.get('queued')}
            delivered.append(event)
            self._record(event)
        return delivered
