"""A small Hayes-style virtual modem pair over the automation serial channel.

This is deliberately not a general network-service emulator.  It implements the
subset of AT behaviour needed to join two native terminal programs on one host:
command and data modes, dial and answer, ring indication, carrier, guard-time
escape, hangup and result codes.  Every claim in the campaign report about
modem behaviour comes from this implementation plus the observed guest bytes;
nothing here is asserted to match a particular physical modem.

The state machines are transport-agnostic.  ``feed`` accepts bytes the guest
wrote to its serial port, ``tick`` takes emulated milliseconds, and everything
the modem has to say goes to the ``sink`` callback.
"""
from dataclasses import dataclass, field

COMMAND = 'command'
DATA = 'data'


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
    ringing: bool = False
    carrier: bool = False
    events: list = field(default_factory=list)
    registers: dict = field(default_factory=dict)
    selectors: dict = field(default_factory=dict)
    _line: bytearray = field(default_factory=bytearray)
    _plus: int = 0
    _escape_pending: bool = False
    _last_rx_ms: int | None = None
    _next_ring_ms: int | None = None
    _rings: int = 0
    _last_number: str = ''
    on_answer: object = None

    def __post_init__(self):
        if not self.number:
            raise ValueError('a modem needs a fictional extension')
        if self.sink is None:
            self.sink = lambda data: None  # noqa: E731 - explicit no-op sink
        if self.config.guard_ms < 0 or self.config.baud <= 0:
            raise ValueError('invalid modem configuration')

    # ---- output helpers -------------------------------------------------
    def _emit(self, text):
        if self.config.verbose:
            self.sink(text.encode('ascii') + b'\r\n')
        else:
            self.sink(b'\r\n')

    def _result(self, code, numeric, text):
        value = text if self.config.verbose else str(numeric)
        self.sink(value.encode('ascii') + b'\r\n')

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
        """A peer dialled this extension; begin ringing."""
        if self.connected:
            self._log('busy', caller=caller)
            return False
        self.ringing = True
        self._rings = 0
        self._next_ring_ms = now_ms
        self._log('incoming_call', caller=caller)
        return True

    def answer(self, now_ms):
        """Go off-hook; the pair marks both ends connected."""
        if not self.ringing:
            self._result(3, 3, 'ERROR')
            return False
        self.ringing = False
        self._next_ring_ms = None
        return True

    def joined(self, now_ms):
        self.state = DATA
        self.connected = True
        self.ringing = False
        self._escape_pending = False
        self._plus = 0
        self._line.clear()
        self._carrier(True)
        self._result(1, 1, f'CONNECT {self.config.baud}')
        self._log('connected', baud=self.config.baud, ms=now_ms)

    def peer_hung_up(self, now_ms):
        if self.connected:
            self._result(3, 3, 'NO CARRIER')
        self.connected = False
        self.state = COMMAND
        self._carrier(False)
        self._log('remote_hangup', ms=now_ms)

    def deliver(self, data):
        """Bytes from the peer, in data mode or as a wake-up ring."""
        if self.state == DATA and self.connected:
            self.sink(bytes(data))

    # ---- guest-facing API ----------------------------------------------
    def tick(self, now_ms):
        if self._escape_pending and self._last_rx_ms is not None:
            if now_ms - self._last_rx_ms >= self.config.guard_ms:
                self._escape_pending = False
                self._plus = 0
                self.state = COMMAND
                self._result(0, 0, 'OK')
                self._log('escape', ms=now_ms)
        if self.ringing and self._next_ring_ms is not None and now_ms >= self._next_ring_ms:
            self._next_ring_ms = now_ms + self.config.ring_interval_ms
            self._rings += 1
            self._result(2, 2, 'RING')
            self._log('ring', count=self._rings, ms=now_ms)
            if self.config.auto_answer and self._rings >= self.config.auto_answer:
                self._log('auto_answer', rings=self._rings, ms=now_ms)
                if self.on_answer is not None:
                    self.on_answer(self, now_ms)

    def feed(self, data, now_ms):
        """Consume guest bytes.  Returns a list of (kind, payload) requests."""
        requests = []
        for value in bytes(data):
            if self.state == DATA and self.connected:
                if value == ord('+'):
                    self._plus += 1
                    if self._plus == 3:
                        self._escape_pending = True
                        self._plus = 0
                    self._last_rx_ms = now_ms
                    continue
                if self._plus:
                    # A plus run shorter than the escape sequence is ordinary
                    # payload and belongs to the peer, not to the local guest.
                    requests.append(('data', b'+' * self._plus))
                    self._plus = 0
                if self._escape_pending:
                    self.sink(bytes([value]))
                    continue
                requests.append(('data', bytes([value])))
                self._last_rx_ms = now_ms
                continue

            self._last_rx_ms = now_ms
            if value in (0x00, 0x0A):
                # Inert NUL padding and stray line feeds: DeskMate Telecom
                # prefixes its hang-up escape with a NUL and follows CR with LF.
                continue
            if value == 0x2B:
                # DeskMate Telecom sends "+++AT H" as one burst.  An escape run
                # is not part of the command line, so a run of three is dropped
                # (and reported) and a shorter run is restored when it ends.
                self._plus += 1
                if self._plus >= 3:
                    self._plus = 0
                    self._log('escape_in_command_mode', ms=now_ms)
                continue
            if self._plus:
                self._line.extend(b'+' * self._plus)
                self._plus = 0
            if value == 0x08:
                if self._line:
                    self._line.pop()
                    if self.config.echo:
                        self.sink(b'\x08 \x08')
                continue
            if value == 0x0D:
                if self.config.echo:
                    self.sink(b'\r\n')
                command = bytes(self._line).decode('ascii', 'replace')
                self._line.clear()
                requests.extend(self._command(command, now_ms))
                continue
            self._line.append(value)
            if self.config.echo:
                self.sink(bytes([value]))
        return requests

    def _command(self, command, now_ms):
        """Parse one command line, left to right, as Hayes modems do.

        A line may carry several commands (DeskMate Telecom sends
        ``AT X1 S10=20 DT5550100``).  Registers this modem does not model are
        accepted and recorded, because a terminal program must be able to finish
        its setup sequence before it can dial.
        """
        text = command.strip()
        upper = text.upper()
        if not upper.startswith('AT'):
            if text:
                self._result(4, 4, 'ERROR')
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
                requests.append(('dial', number or self._last_number))
                return requests
            if char == 'S':
                end = rest.find('=')
                if end < 0 or not rest[1:end].isdigit():
                    break
                digits = rest[end + 1:]
                stop = 0
                while stop < len(digits) and digits[stop].isdigit():
                    stop += 1
                name = 'S' + rest[1:end]
                value = int(digits[:stop] or 0)
                self.registers[name] = value
                if name == 'S0':
                    self.config.auto_answer = max(0, min(9, value))
                index += end + 1 + stop
                continue
            if char in 'XEMQV' and rest[1:2].isdigit():
                self.selectors[char] = int(rest[1])
                index += 2
                continue
            if char == 'H':
                if self.connected:
                    self._carrier(False)
                    self.connected = False
                    self.state = COMMAND
                    self._result(3, 3, 'NO CARRIER')
                    self._log('local_hangup', ms=now_ms)
                    return [('hangup', None)]
                index += 1
                continue
            if char == 'A':
                index += 1
                if not self.ringing:
                    self._result(3, 3, 'NO CARRIER')
                    return []
                requests.append(('answer', None))
                continue
            if char == 'O':
                index += 1
                if self.connected:
                    self.state = DATA
                continue
            if char == 'Z':
                self._reset()
                index += 1
                continue
            if char == 'I':
                index += 1
                while rest[index:index + 1].isdigit():
                    index += 1
                continue
            if char == '&':
                index += 2
                continue
            break
        else:
            self._result(0, 0, 'OK')
            self._log('command', text=text, ms=now_ms)
            return requests
        self._result(4, 4, 'ERROR')
        self._log('unsupported_command', text=text, ms=now_ms)
        return []

    def _reset(self):
        self.state = COMMAND
        self.connected = False
        self.ringing = False
        self._next_ring_ms = None
        self._line.clear()
        self._plus = 0
        self._escape_pending = False
        self._carrier(False)


class ModemPair:
    """Two virtual modems joined by a private, in-process line."""

    def __init__(self, a, b, journal=None):
        self.a = a
        self.b = b
        self.journal = journal
        self.totals = {'a_to_b': 0, 'b_to_a': 0}
        self.events = []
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

    def _transfer(self, direction, data):
        self.totals[direction] += len(data)
        self._record({'event': 'data', 'direction': direction, 'bytes': len(data),
                      'data': data.hex()})

    def dial(self, modem, number, now_ms):
        number = ''.join(ch for ch in number if ch.isdigit())
        if not number:
            modem._result(3, 3, 'NO DIALTONE')
            return
        modem._last_number = number
        peer = self._peer(modem)
        if peer.number.lstrip('0') != number.lstrip('0'):
            modem._result(3, 3, 'NO ANSWER')
            self._record({'event': 'dial_failed', 'from': modem.number, 'number': number})
            return
        if not peer.offer_call(now_ms, caller=modem.number):
            modem._result(7, 7, 'BUSY')
            self._record({'event': 'busy', 'from': modem.number, 'number': number})
            return
        self._record({'event': 'dial', 'from': modem.number, 'number': number, 'ms': now_ms})

    def answer(self, modem, now_ms):
        if not modem.answer(now_ms):
            return
        peer = self._peer(modem)
        modem.joined(now_ms)
        peer.joined(now_ms)
        self._record({'event': 'connection', 'a': self.a.number, 'b': self.b.number,
                      'ms': now_ms, 'baud': modem.config.baud})

    def hangup(self, modem, now_ms):
        self._peer(modem).peer_hung_up(now_ms)
        self._record({'event': 'hangup', 'by': modem.number, 'ms': now_ms})

    def _handle(self, modem, payload, now_ms):
        kind, value = payload
        if kind == 'data':
            direction = 'a_to_b' if modem is self.a else 'b_to_a'
            self._peer(modem).deliver(value)
            self._transfer(direction, value)
        elif kind == 'dial':
            self.dial(modem, value, now_ms)
        elif kind == 'answer':
            self.answer(modem, now_ms)
        elif kind == 'hangup':
            self.hangup(modem, now_ms)

    def feed(self, modem, data, now_ms):
        for payload in modem.feed(data, now_ms):
            self._handle(modem, payload, now_ms)

    def pump(self, ports, now_ms):
        """Read both ports, feed both modems, run their timers, apply lines."""
        modem_a, modem_b = self.a, self.b
        for modem, port in ((modem_a, ports[0]), (modem_b, ports[1])):
            data, meta = port.receive()
            if data:
                self.feed(modem, data, meta['ms'])
        for modem in (modem_a, modem_b):
            modem.tick(now_ms)
        # tick() may have auto-answered and joined both ends already.
        for modem, port in ((modem_a, ports[0]), (modem_b, ports[1])):
            port.set_lines(dcd=modem.line_state()['dcd'], ri=1 if modem.ringing else 0)
        return list(self.events)
