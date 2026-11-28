"""Guest-level pointer delivery, calibration and verification for 86Box.

Layer split, so that application knowledge does not leak into the transport:

* :class:`PointerTransport` sends relative mouse counts and an absolute button
  mask. It knows nothing about pixels, controls or applications.
* :class:`Frame` decodes the emulator's native PNG framebuffer and finds
  changed regions; :class:`FrameCursor` uses that to localise the guest's drawn
  pointer without any guest cooperation.
* :class:`MemoryMouseOracle` reads an independently authored resident guest
  diagnostic that publishes ``INT 33h`` position, buttons and transition
  counters. It is the only supported position source.
* :class:`Pointer` calibrates the guest driver's counts-to-pixels response and
  closes the loop: move, sample, correct. Every operation returns a structured
  receipt separating acknowledgement, delivery, guest-driver state, visible
  cursor and an optional application-visible observation.
* :class:`ScreenState` observes application-visible results in the framebuffer.

Measured properties of the production guest (Tandy 1000 RSX, PS/2 mouse,
Logitech 6.00 driver, DeskMate 3.05) are recorded in
``docs/research/graphical-input-qualification-001.md``. The two that shape this
code: the response is accelerated (about 0.5 px/unit for 4 units up to about
1.9 px/unit at 64), and a single request of 128 units or more delivers nothing.
Neither is guessed here: calibration measures the curve per axis, and every move
is bounded and observed.

Position tracking requires the resident guest diagnostic. The framebuffer is
used as corroboration (was the sprite drawn, did a region change), not as a
position source: this campaign did not qualify locating an XOR cursor from an
arbitrary screen, so :class:`Pointer` refuses to run without an oracle rather
than advertising a path that cannot initialize or update its position.

Held buttons dominate recovery, so the interval in which one is down is
protected as a whole rather than path by path: ``Pointer._held`` wraps it and
anything that escapes — a transport error, a position read, an advancement
that is not aligned to the emulator's quantum, a caller's highlight predicate
raising — reaches one place that attempts an idempotent release, records that
cleanup separately from the original failure and marks the pointer unresolved
when the release cannot be proven. Every ordinary operation then refuses to run
until :meth:`Pointer.release_all` succeeds.

A release is never inferred from a socket reply or from a record read at the
wrong moment. The resident diagnostic publishes sampled state from its timer
hook, so a release is confirmed only by a sample published after it, with the
tick word advanced; a stale zero mask proves nothing, and a driver that does not
advance leaves the release unresolved.

A verified release also corrects the transport's cached mask. When the reply to
a release is lost but the driver applied it, the cache would otherwise still
name the held button, and the next relative move would send it back down as an
absolute mask. The guest's published state is therefore adopted after every
confirmed observation, not only after an acknowledged reply.

Nothing retries a gesture whose reply was lost. Elapsed time is the sum of the
emulator's own ``advance`` receipts for the whole operation, including homing,
calibration, settling, holds and cleanup; when a transport failure interrupts
advancement the receipt says the time is partial.
"""
from __future__ import annotations

import hashlib
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from enum import StrEnum
import struct
import zlib

from .client import CommandError, ProtocolError

LEFT = 1
RIGHT = 2
MIDDLE = 4

#: A single relative request of this many units or more delivered nothing in
#: native trials; callers are therefore bounded well below it.
MAX_REQUEST_UNITS = 64

#: The diagnostic publishes 16-bit transition counters and a 16-bit tick word.
UINT16 = 0x10000

#: Measured clamp corner of this driver: (0, 5), never (0, 0).
CLAMP_X_MAX = 2
CLAMP_Y_MAX = 8

#: The emulator advances in whole quanta; a request that is not aligned to one
#: is refused before any guest state changes.
QUANTUM_MS = 10

ESC = 0x01


class PointerError(RuntimeError):
    """A pointer operation could not be completed or attributed."""


class DiagnosticStale(PointerError):
    """The guest diagnostic did not advance, so its record cannot be trusted."""


class Failure(StrEnum):
    """Explicit outcome classes; absence of success is never assumed."""

    UNSUPPORTED = 'unsupported_capability'
    REJECTED = 'command_rejected'
    UNCERTAIN = 'uncertain_delivery'
    NOT_LOCATED = 'cursor_not_located'
    AMBIGUOUS = 'ambiguous_screen'
    BLOCKED = 'clamped_or_blocked'
    NOT_REACHED = 'target_not_reached'
    OUT_OF_RANGE = 'target_outside_framebuffer'
    NO_GUEST_STATE = 'guest_state_unavailable'
    UNDELIVERED = 'button_not_delivered'
    UNVERIFIED = 'highlight_unverified'
    UNRESOLVED = 'pointer_state_unresolved'
    ABORTED = 'operation_aborted'


def counter_advance(before, after):
    """Transitions between two 16-bit counters, including rollover.

    The diagnostic increments words; ordinary subtraction makes a wrap look
    like a large negative delta, which stalls settling for an hour at a time.
    """
    if (type(before) is not int or type(after) is not int
            or not 0 <= before < UINT16 or not 0 <= after < UINT16):
        raise ValueError('counters must be 16-bit words')
    return (after - before) % UINT16


@dataclass(frozen=True)
class Box:
    x0: int
    y0: int
    x1: int
    y1: int

    @property
    def width(self):
        return self.x1 - self.x0

    @property
    def height(self):
        return self.y1 - self.y0

    @property
    def area(self):
        return self.width * self.height

    def contains(self, x, y):
        return self.x0 <= x < self.x1 and self.y0 <= y < self.y1

    def as_list(self):
        return [self.x0, self.y0, self.x1, self.y1]


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    return a if pa <= pb and pa <= pc else (b if pb <= pc else c)


def decode_png(png):
    """Decode an 8-bit truecolour PNG (with or without alpha) to RGB bytes.

    The emulator emits non-interlaced 8-bit RGB. Anything outside that profile
    is rejected rather than guessed at, so a changed encoder cannot silently
    produce wrong pixels.
    """
    if png[:8] != b'\x89PNG\r\n\x1a\n':
        raise PointerError('not a PNG')
    offset = 8
    width = height = depth = color = interface = None
    compressed = bytearray()
    palette = None
    while offset + 12 <= len(png):
        length = int.from_bytes(png[offset:offset + 4], 'big')
        kind = png[offset + 4:offset + 8]
        data = png[offset + 8:offset + 8 + length]
        crc = int.from_bytes(png[offset + 8 + length:offset + 12 + length], 'big')
        if zlib.crc32(kind + data) != crc:
            raise PointerError('PNG checksum mismatch')
        if kind == b'IHDR':
            width, height, depth, color, _, _, interface = struct.unpack('>IIBBBBB', data)
        elif kind == b'PLTE':
            palette = data
        elif kind == b'IDAT':
            compressed += data
        elif kind == b'IEND':
            break
        offset += 12 + length
    if depth != 8 or color not in (2, 3, 6) or interface != 0 or not width or not height:
        raise PointerError('unsupported PNG profile')
    channels = {2: 3, 3: 1, 6: 4}[color]
    stride = width * channels
    raw = zlib.decompress(bytes(compressed))
    if len(raw) != (stride + 1) * height:
        raise PointerError('truncated PNG data')
    rows = []
    previous = bytearray(stride)
    for y in range(height):
        start = y * (stride + 1)
        kind = raw[start]
        line = bytearray(raw[start + 1:start + 1 + stride])
        if kind == 0:
            pass
        elif kind == 1:
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 0xFF
        elif kind == 2:
            for i in range(stride):
                line[i] = (line[i] + previous[i]) & 0xFF
        elif kind == 3:
            for i in range(stride):
                left = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((left + previous[i]) >> 1)) & 0xFF
        elif kind == 4:
            for i in range(stride):
                left = line[i - channels] if i >= channels else 0
                upleft = previous[i - channels] if i >= channels else 0
                line[i] = (line[i] + _paeth(left, previous[i], upleft)) & 0xFF
        else:
            raise PointerError('unknown PNG filter')
        previous = line
        if color == 3:
            if palette is None:
                raise PointerError('indexed PNG without palette')
            expanded = bytearray(width * 3)
            for x, index in enumerate(line):
                expanded[3 * x:3 * x + 3] = palette[3 * index:3 * index + 3]
            rows.append(bytes(expanded))
        elif color == 6:
            rows.append(bytes(b for x in range(width) for b in line[4 * x:4 * x + 3]))
        else:
            rows.append(bytes(line))
    return width, height, b''.join(rows)


class Frame:
    """A decoded native framebuffer; exactly what the guest displayed."""

    __slots__ = ('width', 'height', 'rgb')

    def __init__(self, width, height, rgb):
        if len(rgb) != width * height * 3:
            raise PointerError('frame size does not match its dimensions')
        self.width = width
        self.height = height
        self.rgb = rgb

    @classmethod
    def from_png(cls, png):
        return cls(*decode_png(png))

    def pixel(self, x, y):
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise PointerError('pixel outside the framebuffer')
        i = 3 * (y * self.width + x)
        return tuple(self.rgb[i:i + 3])

    def digest(self, box=None):
        if box is None:
            data = self.rgb
            prefix = b'frame'
        else:
            rows = []
            for y in range(box.y0, box.y1):
                rows.append(self.rgb[3 * (y * self.width + box.x0):3 * (y * self.width + box.x1)])
            data = b''.join(rows)
            prefix = b'region'
        return hashlib.sha256(prefix + data).hexdigest()

    def diff_pixels(self, other, threshold=8):
        """Changed pixel coordinates; identical rows are skipped wholesale."""
        if (self.width, self.height) != (other.width, other.height):
            raise PointerError('frames have different dimensions')
        changed = []
        stride = self.width * 3
        for y in range(self.height):
            start = y * stride
            if self.rgb[start:start + stride] == other.rgb[start:start + stride]:
                continue
            for x in range(self.width):
                i = start + 3 * x
                a = self.rgb[i:i + 3]
                b = other.rgb[i:i + 3]
                if (abs(a[0] - b[0]) > threshold or abs(a[1] - b[1]) > threshold
                        or abs(a[2] - b[2]) > threshold):
                    changed.append((x, y))
        return changed

    def diff_boxes(self, other, threshold=8, min_pixels=1, gap=0):
        """Connected changed regions, largest first.

        ``gap`` merges fragments that are close but not touching. The guest's
        XOR-drawn pointer breaks into several pieces over text or patterned
        backgrounds; the sprite is still one object.
        """
        return components(self.diff_pixels(other, threshold), min_pixels, gap)


def components(points, min_pixels=1, gap=0):
    """Connected components of a coordinate list, largest first."""
    if type(gap) is not int or not 0 <= gap <= 8:
        raise ValueError('invalid component merge gap')
    remaining = set(points)
    boxes = []
    while remaining:
        start = remaining.pop()
        stack = [start]
        x0 = x1 = start[0]
        y0 = y1 = start[1]
        count = 0
        while stack:
            x, y = stack.pop()
            count += 1
            x0, x1 = min(x0, x), max(x1, x)
            y0, y1 = min(y0, y), max(y1, y)
            for dx in range(-gap, gap + 1):
                for dy in range(-gap, gap + 1):
                    neighbour = (x + dx, y + dy)
                    if neighbour in remaining:
                        remaining.remove(neighbour)
                        stack.append(neighbour)
        if count >= min_pixels:
            boxes.append(Box(x0, y0, x1 + 1, y1 + 1))
    boxes.sort(key=lambda b: b.area, reverse=True)
    return boxes


@dataclass(frozen=True)
class Cursor:
    """Top-left pixel of the guest's drawn pointer, with its sprite size."""

    x: int
    y: int
    width: int = 0
    height: int = 0

    @property
    def box(self):
        return Box(self.x, self.y, self.x + self.width, self.y + self.height)

    def as_dict(self):
        return asdict(self)


@dataclass
class PointerReceipt:
    """Independent evidence attributes for one pointer operation.

    ``acknowledged`` is a socket reply. ``delivered`` is the guest driver
    accepting the event (position change or button transition). ``guest`` is
    the driver's own state, ``visible`` a framebuffer observation, and
    ``observed`` only ever a caller-supplied application observation. A receipt
    therefore never claims more than the layer that was actually inspected.

    ``release`` records the fresh diagnostic observation that proved a button
    up, ``initial`` the state seen before a gesture (including an unexpected
    button that had to be cleared), ``cancel`` an attempted menu cancellation
    with its acknowledgement and screen evidence kept apart, and ``aborted`` the
    exception that ended a held interval, so a cleanup failure never replaces
    the reason the gesture stopped.
    """

    operation: str
    acknowledged: bool = False
    delivered: bool = False
    guest: dict | None = None
    visible: dict | None = None
    target: tuple | None = None
    actual: tuple | None = None
    steps: int = 0
    emulated_ms: int = 0
    time_uncertain: bool = False
    cleanup: str | None = None
    cleanup_detail: str | None = None
    release: dict | None = None
    initial: dict | None = None
    cancel: dict | None = None
    highlight_verified: bool | None = None
    highlight_stage: str | None = None
    observed: bool | None = None
    aborted: str | None = None
    failure: str | None = None
    detail: str | None = None

    @property
    def ok(self):
        return self.failure is None and self.cleanup != 'unresolved'

    def as_dict(self):
        return asdict(self)


class PointerTransport:
    """Relative motion and absolute button state over the authenticated socket."""

    def __init__(self, client):
        self.client = client
        self.buttons = 0
        self.moves = 0

    def move(self, dx, dy, buttons=None):
        """Send a relative move carrying an absolute mask.

        The mask becomes the cached one only when the reply arrives: a lost
        reply leaves it unchanged, because the device may or may not have
        applied it. :meth:`confirm` is the only way a later observation, rather
        than a reply, corrects it.
        """
        mask = self.buttons if buttons is None else buttons
        reply = self.client.mouse(dx, dy, mask)
        self.buttons = mask
        self.moves += 1
        return reply

    def confirm(self, buttons):
        """Adopt the guest's observed mask as the cached one.

        The driver's published state is authoritative. If a release was applied
        while its reply was lost, the cache must follow it; otherwise the next
        relative move would reassert the held button through its absolute mask.
        """
        self.buttons = buttons

    def press(self, button):
        return self.move(0, 0, self.buttons | button)

    def release(self, button):
        return self.move(0, 0, self.buttons & ~button)

    def release_all(self):
        return self.move(0, 0, 0)

    def advance(self, milliseconds, stop=None):
        return self.client.advance(milliseconds, stop=stop)


class FrameCursor:
    """Localise the drawn pointer by differencing consecutive native frames.

    This is corroboration for the oracle, not a position source. It needs a
    known previous cursor box; when the changed regions cannot be attributed to
    one sprite it refuses instead of choosing one.
    """

    def __init__(self, client, settle_ms=120, threshold=8, gap=2):
        if settle_ms < 0 or not 0 <= threshold <= 255:
            raise ValueError('invalid settle time or threshold')
        self.client = client
        self.settle_ms = settle_ms
        self.threshold = threshold
        self.gap = gap

    def capture(self):
        png, meta = self.client.framebuffer()
        return Frame.from_png(png), meta, png

    def locate(self, before, after, previous, expected=None):
        """Identify the cursor after one move.

        Returns ``previous`` only when exactly one region (the old sprite) is
        unchanged or the move is unexplained, and raises when the delta cannot
        be attributed. ``expected`` is the requested (dx, dy) and only breaks a
        tie between two equal-sized regions; it never invents a position.
        """
        boxes = before.diff_boxes(after, self.threshold, gap=self.gap)
        if not boxes:
            return previous
        if previous is not None:
            for box in boxes:
                if box.x0 == previous.x and box.y0 == previous.y:
                    others = [b for b in boxes if b != box]
                    if len(others) == 1:
                        return Cursor(others[0].x0, others[0].y0,
                                      previous.width or others[0].width,
                                      previous.height or others[0].height)
                    if not others:
                        return previous
                    raise PointerError('more than two changed regions')
        if len(boxes) == 2 and (boxes[0].width, boxes[0].height) == (boxes[1].width, boxes[1].height):
            if expected is None:
                raise PointerError('two changed regions; cannot attribute the cursor')
            dx, dy = expected
            reference = previous or Cursor(0, 0)

            def score(b):
                return (((b.x0 - reference.x) * (1 if dx >= 0 else -1))
                        + ((b.y0 - reference.y) * (1 if dy >= 0 else -1)))

            chosen = max(boxes, key=score)
            return Cursor(chosen.x0, chosen.y0, chosen.width, chosen.height)
        raise PointerError(f'{len(boxes)} changed regions cannot be attributed to the pointer')


@dataclass
class Calibration:
    """Measured guest response: emulator counts to guest pixels, per axis."""

    x_ratio: float
    y_ratio: float
    curves: dict = field(default_factory=dict)
    samples: list = field(default_factory=list)
    spread: float = 0.0
    nonlinear: bool = False
    skipped: list = field(default_factory=list)
    screen: tuple | None = None
    clamp: tuple | None = None
    emulated_ms: int = 0
    notes: list = field(default_factory=list)

    def as_dict(self):
        return asdict(self)

    def units_for(self, pixels, axis='x'):
        """Inverse response: the request that should deliver ``pixels``.

        Interpolates the measured curve for that axis; beyond it, extrapolates
        with the last measured ratio. Never returns a request at or above the
        truncation limit.
        """
        if type(pixels) is not int:
            raise ValueError('pixel delta must be an integer')
        if axis not in ('x', 'y'):
            raise ValueError('axis must be x or y')
        if pixels == 0:
            return 0
        sign = 1 if pixels > 0 else -1
        magnitude = abs(pixels)
        ratio = self.x_ratio if axis == 'x' else self.y_ratio
        points = self.curves.get(axis) or []
        if not points:
            units = int(round(magnitude / ratio))
        elif magnitude <= points[0][1]:
            units = points[0][0]
        else:
            units = None
            for (u0, p0), (u1, p1) in zip(points, points[1:]):
                if magnitude <= p1:
                    if p1 == p0:
                        units = u1
                    else:
                        units = int(round(u0 + (magnitude - p0) * (u1 - u0) / (p1 - p0)))
                    break
            if units is None:
                u_last, p_last = points[-1]
                units = int(round(magnitude * u_last / p_last)) if p_last else int(round(magnitude / ratio))
        units = max(1, min(MAX_REQUEST_UNITS, abs(units)))
        return sign * units


class Pointer:
    """Calibrated aiming and clicking with explicit evidence per operation."""

    def __init__(self, client, oracle=None, settle_ms=120, press_ms=80,
                 double_click_ms=90, threshold=8, max_request=MAX_REQUEST_UNITS):
        if oracle is None:
            raise PointerError(
                'the guest mouse diagnostic is required: framebuffer-only position '
                'tracking was not qualified, so Pointer has no supported position source')
        if not 1 <= max_request <= MAX_REQUEST_UNITS:
            raise ValueError('max_request must be 1..64; larger requests are dropped')
        if not 0 <= settle_ms <= 2000 or not 0 <= press_ms <= 2000:
            raise ValueError('settle and press times must be 0..2000 emulated ms')
        if not 0 <= double_click_ms <= 1000:
            raise ValueError('double-click interval must be 0..1000 emulated ms')
        if not 0 <= threshold <= 255:
            raise ValueError('pixel threshold must be 0..255')
        self.client = client
        self.oracle = oracle
        self.transport = PointerTransport(client)
        self.cursor = FrameCursor(client, settle_ms=settle_ms, threshold=threshold)
        self.calibration = None
        self.position = None
        self.home_origin = None
        self.unresolved = None
        self.settle_ms = settle_ms
        self.press_ms = press_ms
        self.double_click_ms = double_click_ms
        self.max_request = max_request
        self._emulated_total = 0
        self._uncertain_events = 0
        # Bounded emulated-time budgets for proving a button transition.
        self.press_timeout_ms = 1200
        self.release_timeout_ms = 1200

    # -- metering --------------------------------------------------------
    def _begin(self):
        return self._emulated_total, self._uncertain_events

    def _end(self, receipt, start):
        receipt.emulated_ms = self._emulated_total - start[0]
        if self._uncertain_events > start[1]:
            receipt.time_uncertain = True
            note = 'elapsed time is partial: a transport failure interrupted advancement'
            receipt.detail = f'{receipt.detail}; {note}' if receipt.detail else note
        return receipt

    def _advance(self, milliseconds, stop=None):
        if (type(milliseconds) is not int or not 0 <= milliseconds <= 600000
                or milliseconds % QUANTUM_MS):
            raise ValueError(
                'advance needs 0..600000 emulated milliseconds in 10 ms quanta')
        try:
            result = self.transport.advance(milliseconds, stop=stop)
        except (CommandError, ProtocolError):
            self._uncertain_events += 1
            raise
        self._emulated_total += int(result['actual_delta_ms'])
        return result

    # -- observation -----------------------------------------------------
    def _frame(self):
        return self.cursor.capture()[0]

    def frame(self):
        """Current native frame and its PNG bytes."""
        frame, _meta, png = self.cursor.capture()
        return frame, png

    def guest_state(self):
        """The guest driver's own position/buttons; the oracle is mandatory."""
        return self.oracle.read()

    def sample_settled(self, min_ticks=2, timeout_ms=3000, step_ms=60):
        """Advance until the guest driver has run and consumed queued motion.

        Measured failure mode: while DeskMate repaints, the driver's timer hook
        does not run, so relative motion accumulates in the device. Reading
        before the driver processes it looks like a dropped move; several
        requests then land together and overshoot. Waiting for two driver ticks
        makes each observation correspond to consumed input. Tick deltas are
        modular, so the diagnostic's 16-bit counter may wrap mid-wait.
        """
        if type(min_ticks) is not int or not 1 <= min_ticks <= 100:
            raise ValueError('min_ticks must be 1..100')
        if type(timeout_ms) is not int or not 1 <= timeout_ms <= 60000:
            raise ValueError('timeout must be 1..60000 emulated ms')
        if type(step_ms) is not int or not 1 <= step_ms <= 1000 or step_ms % 10:
            raise ValueError('step must be 1..1000 quantum-aligned milliseconds')
        first = self.oracle.read()
        elapsed = 0
        while elapsed < timeout_ms:
            self._advance(step_ms)
            elapsed += step_ms
            current = self.oracle.read()
            if counter_advance(first['ticks'], current['ticks']) >= min_ticks:
                return current
        raise PointerError(f'guest driver did not run within {timeout_ms} ms of emulated time')

    def _settled_position(self):
        sample = self.sample_settled()
        self.position = Cursor(sample['x'], sample['y'],
                               self.position.width if self.position else 0,
                               self.position.height if self.position else 0)
        return sample['x'], sample['y']

    def _position_tuple(self):
        sample = self.oracle.read()
        return sample['x'], sample['y']

    def _observe_until(self, predicate, timeout_ms, what, step_ms=60):
        """Poll the diagnostic until it publishes a *fresh* matching sample.

        The resident diagnostic publishes sampled state from its timer hook. A
        read taken immediately after a command may therefore still describe the
        previous state, so a sample only counts once the tick word has advanced
        since the previous observation. When the driver does not advance, the
        record is stale and nothing is concluded from it — in particular a zero
        button mask is not treated as proof of a release.
        """
        if type(timeout_ms) is not int or not 1 <= timeout_ms <= 60000:
            raise ValueError('observation budget must be 1..60000 emulated ms')
        if type(step_ms) is not int or not 1 <= step_ms <= 1000 or step_ms % QUANTUM_MS:
            raise ValueError('observation step must be quantum-aligned milliseconds')
        first = baseline = self.oracle.read()
        elapsed = 0
        seen = baseline
        advanced = False
        while elapsed < timeout_ms:
            self._advance(step_ms)
            elapsed += step_ms
            seen = self.oracle.read()
            if not counter_advance(baseline['ticks'], seen['ticks']):
                continue
            advanced = True
            if predicate(seen):
                return {'sample': seen, 'emulated_ms': elapsed,
                        'ticks_delta': counter_advance(first['ticks'], seen['ticks'])}
            baseline = seen
        if not advanced:
            raise DiagnosticStale(
                f'the guest diagnostic did not advance within {timeout_ms} ms; '
                'its sampled state is stale and cannot confirm anything')
        raise PointerError(
            f'the guest diagnostic did not confirm {what} within {timeout_ms} ms '
            f'(buttons {seen["buttons"]})')

    def _observe_fresh(self, timeout_ms=600):
        """One sample proven to have been published after this call."""
        return self._observe_until(lambda state: True, timeout_ms, 'a fresh sample')['sample']

    def _blocked_receipt(self, operation):
        if self.unresolved is None:
            return None
        return PointerReceipt(
            operation, failure=Failure.UNRESOLVED, cleanup='unresolved',
            detail=f'pointer state unresolved ({self.unresolved}); '
                   'call release_all() before any further pointer operation')

    @staticmethod
    def _validate_point(point, name):
        if (not isinstance(point, (tuple, list)) or len(point) != 2
                or any(type(value) is not int for value in point)):
            raise ValueError(f'{name} must be two integer pixels')
        if not (0 <= point[0] < 8192 and 0 <= point[1] < 8192):
            raise ValueError(f'{name} is outside any supported framebuffer')

    # -- calibration -----------------------------------------------------
    def home(self):
        """Drive into the driver's clamp corner and measure the sprite.

        The clamp is the only absolute reference the relative protocol offers.
        Measured clamp corner on this guest is (0, 5), not (0, 0): the driver
        reserves a few scan lines. That value is observed, never assumed, and a
        pointer that stops elsewhere is an error, not a clamp.
        """
        start = self._begin()
        if self.unresolved is not None:
            raise PointerError(f'pointer state unresolved; call release_all(): {self.unresolved}')
        origin = self._clamp()
        before = self._frame()
        self.transport.move(24, 24)
        position = self._settled_position()
        after = self._frame()
        boxes = [b for b in after.diff_boxes(before, self.cursor.threshold, gap=self.cursor.gap)
                 if 0 < b.width <= 64 and 0 < b.height <= 64]
        sprite = None
        if boxes:
            others = [b for b in boxes if not (b.x0 == origin[0] and b.y0 == origin[1])]
            sprite = min(others or boxes, key=lambda b: b.area)
        self.position = Cursor(position[0], position[1],
                               sprite.width if sprite else 0,
                               sprite.height if sprite else 0)
        self.home_origin = origin
        return {'origin': list(origin), 'source': 'guest_oracle',
                'sprite': [sprite.width, sprite.height] if sprite else None,
                'sprite_confirmed': sprite is not None,
                'emulated_ms': self._emulated_total - start[0]}

    def _clamp(self):
        """Drive into the clamp corner; a dropped request is not a clamp."""
        previous = None
        quiet = 0
        for _ in range(80):
            current = self._position_tuple()
            if current[0] <= CLAMP_X_MAX and current[1] <= CLAMP_Y_MAX:
                return current
            if current == previous:
                quiet += 1
                if quiet >= 2:
                    raise PointerError(
                        f'pointer stopped at {current}, away from the clamp corner')
            else:
                quiet = 0
            previous = current
            self.transport.move(-self.max_request, -self.max_request)
            self._settled_position()
        raise PointerError('no clamp corner within 80 bounded requests')

    def calibrate(self, sizes=(4, 8, 16, 24, 32, 48, 64)):
        """Measure the accelerated response, per axis, and build its inverse.

        Very small requests fall below the guest driver's dead zone (measured:
        4 units sometimes moved nothing). A size that produces no motion is
        retried once and then skipped; each axis needs at least two usable
        sizes, because the two axes are measured separately rather than
        assumed equal.
        """
        start = self._begin()
        if self.unresolved is not None:
            raise PointerError(f'pointer state unresolved; call release_all(): {self.unresolved}')
        if not isinstance(sizes, (tuple, list)) or not sizes:
            raise ValueError('calibration sizes must be a non-empty sequence')
        if any(type(size) is not int or not 1 <= size <= self.max_request for size in sizes):
            raise ValueError('calibration sizes must be 1..max_request')
        if self.home_origin is None:
            self.home()
        samples = {'x': [], 'y': []}
        skipped = []
        for size in sizes:
            for axis in ('x', 'y'):
                dx, dy = (size, 0) if axis == 'x' else (0, size)
                travelled = 0
                for _attempt in range(2):
                    before = self._settled_position()
                    self.transport.move(dx, dy)
                    after = self._settled_position()
                    travelled = (after[0] - before[0]) if axis == 'x' else (after[1] - before[1])
                    if travelled:
                        break
                if not travelled:
                    skipped.append({'axis': axis, 'units': size})
                    continue
                samples[axis].append({'axis': axis, 'units': size, 'pixels': travelled,
                                      'ratio': travelled / size})
        curves = {}
        for axis in ('x', 'y'):
            if len(samples[axis]) < 2:
                raise PointerError(f'not enough usable calibration samples on the {axis} axis')
            by_size = {}
            for sample in samples[axis]:
                by_size.setdefault(sample['units'], []).append(abs(sample['pixels']))
            curves[axis] = [(units, sum(by_size[units]) / len(by_size[units]))
                            for units in sorted(by_size)]
        xs = [s['ratio'] for s in samples['x']]
        ys = [s['ratio'] for s in samples['y']]
        ratios = xs + ys
        mean = sum(ratios) / len(ratios)
        spread = max(ratios) - min(ratios)
        frame = self._frame()
        self.calibration = Calibration(
            x_ratio=sum(xs) / len(xs), y_ratio=sum(ys) / len(ys), curves=curves,
            samples=samples['x'] + samples['y'], spread=spread,
            nonlinear=spread > 0.08 * mean, skipped=skipped,
            screen=(frame.width, frame.height), clamp=tuple(self.home_origin),
            notes=['measured on this guest only: Tandy 1000 RSX, PS/2 mouse, '
                   'Logitech 6.00, DeskMate 3.05, 640x480 graphics mode',
                   'axes measured independently; no other geometry is implied'])
        x, y = self._settled_position()
        self.position = Cursor(x, y, self.position.width if self.position else 0,
                               self.position.height if self.position else 0)
        # Charge the final settling read to the calibration, not to the caller.
        self.calibration.emulated_ms = self._emulated_total - start[0]
        return self.calibration

    # -- movement --------------------------------------------------------
    def move_to(self, x, y, tolerance=2, max_steps=20, verify_visible=False):
        """Close the loop until the cursor reaches the target pixel."""
        start = self._begin()
        self._validate_point((x, y), 'target')
        if type(tolerance) is not int or not 0 <= tolerance <= 32:
            raise ValueError('tolerance must be 0..32 pixels')
        if type(max_steps) is not int or not 1 <= max_steps <= 200:
            raise ValueError('max_steps must be 1..200')
        blocked = self._blocked_receipt('move_to')
        if blocked:
            return blocked
        receipt = PointerReceipt('move_to', target=(x, y))
        try:
            frame = self._frame()
        except (PointerError, ProtocolError, CommandError) as exc:
            receipt.failure = Failure.NOT_LOCATED
            receipt.detail = f'framebuffer unavailable: {exc}'
            return self._end(receipt, start)
        if not (0 <= x < frame.width and 0 <= y < frame.height):
            receipt.failure = Failure.OUT_OF_RANGE
            receipt.detail = f'framebuffer is {frame.width}x{frame.height}'
            return self._end(receipt, start)
        try:
            if self.home_origin is None or self.calibration is None:
                self.home()
                self.calibrate()
        except (PointerError, ProtocolError, CommandError) as exc:
            receipt.failure = Failure.NOT_LOCATED
            receipt.detail = f'position source not ready: {exc}'
            return self._end(receipt, start)
        before = frame if verify_visible else None
        stationary = 0
        for step in range(1, max_steps + 1):
            px, py = self._position_tuple()
            if abs(x - px) <= tolerance and abs(y - py) <= tolerance:
                receipt.actual = (px, py)
                receipt.guest = self.guest_state()
                receipt.steps = step - 1
                if verify_visible:
                    receipt.visible = self._visible_evidence(before, (px, py))
                return self._end(receipt, start)
            ux = self.calibration.units_for(x - px, 'x')
            uy = self.calibration.units_for(y - py, 'y')
            try:
                self.transport.move(ux, uy)
                receipt.acknowledged = True
            except CommandError as exc:
                receipt.failure = Failure.REJECTED
                receipt.detail = str(exc)
                return self._end(receipt, start)
            except ProtocolError as exc:
                receipt.failure = Failure.UNCERTAIN
                receipt.detail = f'{exc}; do not replay the move'
                return self._end(receipt, start)
            try:
                nx, ny = self._settled_position()
            except (PointerError, ProtocolError, CommandError) as exc:
                receipt.failure = Failure.AMBIGUOUS
                receipt.detail = f'position could not be observed after the move: {exc}'
                return self._end(receipt, start)
            receipt.steps += 1
            if (nx, ny) != (px, py):
                receipt.delivered = True
                stationary = 0
            else:
                stationary += 1
                if stationary >= 2:
                    receipt.actual = (nx, ny)
                    receipt.guest = self.guest_state()
                    receipt.failure = Failure.BLOCKED
                    receipt.detail = 'two accepted requests produced no cursor movement'
                    return self._end(receipt, start)
        receipt.actual = self._position_tuple()
        receipt.guest = self.guest_state()
        receipt.failure = Failure.NOT_REACHED
        receipt.detail = f'stopped at {receipt.actual} after {max_steps} steps'
        return self._end(receipt, start)

    def move_by(self, dx, dy):
        """Relative move in guest pixels, resolved through the calibration."""
        if type(dx) is not int or type(dy) is not int:
            raise ValueError('relative deltas must be integer pixels')
        px, py = self._position_tuple()
        return self.move_to(px + dx, py + dy)

    def _visible_evidence(self, before, position, tolerance=6):
        """Did the guest draw the sprite at the reported position?"""
        try:
            after = self._frame()
        except (PointerError, ProtocolError, CommandError) as exc:
            return {'confirmed': None, 'reason': f'framebuffer unavailable: {exc}'}
        boxes = before.diff_boxes(after, self.cursor.threshold, gap=self.cursor.gap)
        if not boxes:
            return {'confirmed': False, 'boxes': 0,
                    'reason': 'no changed region; the cursor may not be drawn'}
        sprites = [b for b in boxes if b.width <= 64 and b.height <= 64]
        matched = [b for b in sprites
                   if abs(b.x0 - position[0]) <= tolerance and abs(b.y0 - position[1]) <= tolerance]
        if matched:
            return {'confirmed': True, 'boxes': len(boxes),
                    'at': [matched[0].x0, matched[0].y0]}
        if len(boxes) > 2:
            return {'confirmed': False, 'boxes': len(boxes),
                    'reason': 'more than two changed regions; not attributable'}
        return {'confirmed': False, 'boxes': len(boxes),
                'reason': 'changed region is not at the reported position'}

    # -- buttons ---------------------------------------------------------
    def _cleanup_release(self, receipt, button, why, timeout_ms=None):
        """Attempt an idempotent release and prove it with a fresh observation.

        A socket reply is not a release: the resident diagnostic publishes
        sampled state, so an observation only counts when the driver has run
        since the release was sent. A record that still says zero because it
        predates the press is not accepted, and a release the driver applies a
        few ticks later is still confirmed. Returns True only when the guest
        driver is observed with every button up; on failure the pointer is
        marked unresolved so no ordinary operation can continue from an unknown
        button state.

        The original failure stays on the receipt: a cleanup error is recorded
        as the cleanup outcome and never replaces it, and an earlier rejection
        is discarded once a later attempt is accepted. A confirmed observation
        also adopts the guest's mask as the transport's cached one, because a
        release whose reply was lost would otherwise be re-sent by the next
        relative move.
        """
        budget = self.release_timeout_ms if timeout_ms is None else timeout_ms
        rejected = None
        sent = False
        for _attempt in range(2):
            try:
                self.transport.release_all()
            except CommandError as exc:
                rejected = exc
                continue
            except ProtocolError:
                sent = True          # it may have been applied; observe it
                break
            else:
                sent = True
                rejected = None      # the earlier rejection is superseded
                break
        if not sent:
            self._mark_unresolved(receipt, f'{why}; release rejected',
                                  rejected or PointerError('release was rejected twice'))
            return False
        try:
            observation = self._observe_until(lambda state: state['buttons'] == 0,
                                              budget, 'a released state')
        except (PointerError, ProtocolError, CommandError) as exc:
            self._mark_unresolved(receipt, f'{why}; release not confirmed', exc)
            return False
        self.transport.confirm(observation['sample']['buttons'])
        receipt.release = {'buttons': observation['sample']['buttons'],
                           'ticks_delta': observation['ticks_delta'],
                           'waited_ms': observation['emulated_ms'],
                           'fresh_after_release': True,
                           'cached_mask': self.transport.buttons}
        receipt.cleanup = 'released'
        receipt.cleanup_detail = why
        return True

    def _mark_unresolved(self, receipt, why, error):
        self.unresolved = f'{why}: {error}'
        receipt.cleanup = 'unresolved'
        receipt.cleanup_detail = str(error)

    def _initial_state(self, receipt, timeout_ms=1200):
        """Observe the guest before a gesture; clear and report an unexpected hold.

        A button that is already down when the operation begins belongs to no
        gesture of ours, so it is released and reported separately from the
        press we are about to attempt. The state returned was observed after
        that cleanup, so the caller's transition baselines are current.
        """
        try:
            state = self._observe_fresh(timeout_ms)
        except (PointerError, ProtocolError, CommandError) as exc:
            receipt.failure = Failure.NO_GUEST_STATE
            receipt.detail = f'the guest state could not be observed before the gesture: {exc}'
            return None
        receipt.initial = {'buttons': state['buttons'], 'presses': state['presses'],
                           'releases': state['releases'], 'cleared': False}
        if not state['buttons']:
            return state
        cleared = self._cleanup_release(
            receipt, state['buttons'], 'a button was already held before this gesture')
        receipt.initial['cleared'] = cleared
        if not cleared:
            receipt.failure = Failure.UNRESOLVED
            receipt.detail = ('a button was already held when the gesture started and '
                              'could not be released')
            return None
        try:
            return self._observe_fresh(timeout_ms)
        except (PointerError, ProtocolError, CommandError) as exc:
            receipt.failure = Failure.NO_GUEST_STATE
            receipt.detail = f'the guest state could not be re-read after cleanup: {exc}'
            return None

    @contextmanager
    def _held(self, receipt, button, why, failure=None, cancel=False):
        """Protect the whole interval in which this object holds a button.

        Anything that escapes the interval reaches exactly this place: a
        transport error, a position read, an advancement that is not aligned to
        the emulator's quantum, or a caller-supplied highlight predicate
        raising. The original failure is kept, the release is attempted once
        and its outcome recorded separately, and a release that cannot be
        proven marks the pointer unresolved. The exception is recorded on the
        receipt rather than re-raised, so callers get the same structured
        outcome as an ordinary failure and never a leaked held button.
        """
        try:
            yield
        except Exception as exc:            # noqa: BLE001 - recorded, not swallowed
            if cancel:
                # Cancellation is best effort: whatever it raises, the release
                # below is reached and recorded, so no held button leaks.
                try:
                    self._cancel_menu(receipt, why)
                except Exception as cancel_exc:      # noqa: BLE001
                    record = (receipt.cancel if isinstance(receipt.cancel, dict)
                              else {'attempted': True, 'acknowledged': False,
                                    'screen_changed': None, 'why': why})
                    note = (f'cancellation raised {type(cancel_exc).__name__}: '
                            f'{cancel_exc}; the held-button cleanup still ran')
                    record['detail'] = (f'{record["detail"]}; {note}'
                                        if record.get('detail') else note)
                    receipt.cancel = record
            self._abort(receipt, button, why, exc, failure)

    def _abort(self, receipt, button, why, exc, failure=None):
        receipt.aborted = f'{type(exc).__name__}: {exc}'
        if receipt.failure is None:
            for kind, name in ((CommandError, Failure.REJECTED),
                               (ProtocolError, Failure.UNCERTAIN),
                               (DiagnosticStale, Failure.AMBIGUOUS),
                               (PointerError, Failure.AMBIGUOUS)):
                if isinstance(exc, kind):
                    receipt.failure = name
                    break
            else:
                receipt.failure = failure or Failure.ABORTED
        note = f'{why}: {type(exc).__name__}: {exc}'
        receipt.detail = f'{receipt.detail}; {note}' if receipt.detail else note
        try:
            self._cleanup_release(receipt, button, why)
        except Exception as cleanup_exc:        # noqa: BLE001 - the release is the point
            self._mark_unresolved(receipt, why, cleanup_exc)

    def _cancel_menu(self, receipt, why):
        """Attempt Escape and keep attempt, acknowledgement and screen separate.

        Acknowledged Escape is not a closed menu: the record says only what was
        sent and what the screen did afterwards.
        """
        record = receipt.cancel
        if record is not None and record.get('acknowledged'):
            note = (f'Escape was already acknowledged for {record.get("why")}; '
                    f'not sent again for {why}')
            record['detail'] = (f'{record["detail"]}; {note}'
                                if record.get('detail') else note)
            return True
        record = {'attempted': True, 'acknowledged': False,
                  'screen_changed': None, 'detail': None, 'why': why}
        receipt.cancel = record
        try:
            before = self._frame().digest()
        except (PointerError, ProtocolError, CommandError):
            before = None
        try:
            self.client.tap(ESC)
            record['acknowledged'] = True
        except (CommandError, ProtocolError) as exc:
            record['detail'] = f'Escape was attempted but not acknowledged: {exc}'
            return False
        try:
            self._advance(200)
            after = self._frame().digest()
        except (PointerError, ProtocolError, CommandError) as exc:
            record['detail'] = (f'Escape acknowledged; whether the menu closed could '
                                f'not be observed: {exc}')
            return True
        if before is None:
            record['detail'] = ('Escape acknowledged; there is no comparable frame from '
                                'before it, so cancellation is unconfirmed')
            return True
        record['screen_changed'] = after != before
        record['detail'] = (
            'Escape acknowledged; the screen changed, which is consistent with a '
            'cancelled menu but does not prove it' if after != before else
            'Escape acknowledged; the screen did not change, so the menu state is '
            'unknown')
        return True

    def _press_guarded(self, receipt, button):
        """Press, observe a fresh button-down sample, or clean up and report."""
        try:
            self.transport.press(button)
        except CommandError as exc:
            receipt.failure = Failure.REJECTED
            receipt.detail = f'{exc}; the device did not accept the press'
            receipt.cleanup = 'not_required'
            return False
        except ProtocolError as exc:
            receipt.failure = Failure.UNCERTAIN
            receipt.detail = f'{exc}; press delivery is unknown'
            self._cleanup_release(receipt, button, 'press reply lost')
            return False
        receipt.acknowledged = True
        try:
            observation = self._observe_until(
                lambda state: bool(state['buttons'] & button),
                self.press_timeout_ms, 'the button down')
        except DiagnosticStale as exc:
            receipt.failure = Failure.AMBIGUOUS
            receipt.detail = f'the held button could not be observed: {exc}'
            self._cleanup_release(receipt, button, 'observation failed while held')
            return False
        except (PointerError, ProtocolError, CommandError) as exc:
            receipt.failure = (Failure.UNDELIVERED if isinstance(exc, PointerError)
                               else Failure.UNCERTAIN)
            receipt.detail = f'the guest driver did not confirm the press: {exc}'
            self._cleanup_release(receipt, button, 'press not observed while held')
            return False
        receipt.guest = observation['sample']
        receipt.delivered = True
        return True

    def _release_guarded(self, receipt, button):
        """Release and confirm it from a sample published after the command."""
        try:
            self.transport.release(button)
        except CommandError as exc:
            receipt.failure = Failure.REJECTED
            receipt.detail = f'{exc}; release rejected'
            self._cleanup_release(receipt, button, 'release rejected')
            return False
        except ProtocolError as exc:
            receipt.failure = Failure.UNCERTAIN
            receipt.detail = f'{exc}; release delivery is unknown'
            self._cleanup_release(receipt, button, 'release reply lost')
            return False
        try:
            observation = self._observe_until(lambda state: state['buttons'] == 0,
                                              self.release_timeout_ms,
                                              'a released state')
        except (PointerError, ProtocolError, CommandError) as exc:
            receipt.failure = Failure.UNCERTAIN
            receipt.detail = f'release sent but the guest driver did not confirm it: {exc}'
            self._cleanup_release(receipt, button, 'release state unconfirmed')
            return False
        self.transport.confirm(observation['sample']['buttons'])
        receipt.guest = observation['sample']
        receipt.release = {'buttons': observation['sample']['buttons'],
                           'ticks_delta': observation['ticks_delta'],
                           'waited_ms': observation['emulated_ms'],
                           'fresh_after_release': True,
                           'cached_mask': self.transport.buttons}
        receipt.cleanup = 'released'
        return True

    def _button_events(self, mask, presses, gap_ms=None, initial=None):
        start = self._begin()
        if mask not in (LEFT, RIGHT, MIDDLE):
            raise ValueError('exactly one of LEFT, RIGHT or MIDDLE is required')
        if type(presses) is not int or not 1 <= presses <= 3:
            raise ValueError('presses must be 1..3')
        gap = self.settle_ms if gap_ms is None else gap_ms
        if (type(gap) is not int or not 0 <= gap <= 2000 or gap % QUANTUM_MS):
            raise ValueError('gap must be 0..2000 emulated ms in 10 ms quanta')
        blocked = self._blocked_receipt('button')
        if blocked:
            return blocked
        receipt = PointerReceipt('button')
        # A caller that already inspected the guest before aiming passes that
        # observation in, so its transition counters are the baseline used here.
        before = self._initial_state(receipt) if initial is None else initial
        if before is None:
            return self._end(receipt, start)
        for index in range(presses):
            if not self._press_guarded(receipt, mask):
                return self._end(receipt, start)
            with self._held(receipt, mask, 'button gesture aborted while held'):
                if not self._release_guarded(receipt, mask):
                    return self._end(receipt, start)
                if index + 1 < presses:
                    self._advance(gap)
            if receipt.failure:
                return self._end(receipt, start)
        try:
            after = self._observe_fresh()
            receipt.actual = (after['x'], after['y'])
        except (PointerError, ProtocolError, CommandError) as exc:
            receipt.failure = Failure.UNCERTAIN
            receipt.detail = f'final guest state could not be read: {exc}'
            return self._end(receipt, start)
        press_events = counter_advance(before['presses'], after['presses'])
        release_events = counter_advance(before['releases'], after['releases'])
        receipt.guest = {
            'before': {k: before[k] for k in ('buttons', 'presses', 'releases')},
            'after': {k: after[k] for k in ('buttons', 'presses', 'releases')},
            'press_events': press_events,
            'release_events': release_events,
            'expected_events': presses,
            'counter_width': 16,
        }
        if press_events != presses or release_events != presses:
            receipt.failure = Failure.UNDELIVERED
            receipt.detail = (f'expected {presses} press and release transitions, '
                              f'saw {press_events} and {release_events}')
        elif after['buttons'] != 0:
            receipt.failure = Failure.UNCERTAIN
            receipt.detail = 'guest still reports a button down after the final release'
            self._cleanup_release(receipt, mask, 'guest still held after final release')
        return self._end(receipt, start)

    def click(self, button=LEFT):
        """Click at the current position; no aiming is implied."""
        return self._button_events(button, 1)

    @staticmethod
    def _adopt_aim(receipt, aim):
        """Carry a separate aiming receipt's evidence onto the caller's."""
        receipt.steps = aim.steps
        receipt.actual = aim.actual
        receipt.visible = aim.visible
        receipt.acknowledged |= aim.acknowledged
        receipt.delivered = aim.delivered
        if aim.ok:
            return
        receipt.guest = aim.guest
        receipt.failure = aim.failure
        receipt.detail = aim.detail
        if aim.cleanup is not None:
            receipt.cleanup = aim.cleanup
            receipt.cleanup_detail = aim.cleanup_detail

    def click_at(self, x, y, button=LEFT, tolerance=2):
        """Aim, then click once at the target.

        The guest's button state is inspected before aiming: a hold that is
        already down when the gesture starts is released and reported first, so
        aiming cannot clear it silently and a later press cannot inherit it.
        """
        if button not in (LEFT, RIGHT, MIDDLE):
            raise ValueError('exactly one of LEFT, RIGHT or MIDDLE is required')
        start = self._begin()
        self._validate_point((x, y), 'target')
        receipt = PointerReceipt('click_at', target=(x, y))
        initial = self._initial_state(receipt)
        if initial is None:
            return self._end(receipt, start)
        self._adopt_aim(receipt, self.move_to(x, y, tolerance=tolerance))
        if not receipt.ok:
            return self._end(receipt, start)
        click = self._button_events(button, 1, initial=initial)
        receipt.acknowledged |= click.acknowledged
        receipt.delivered = click.delivered
        receipt.guest = click.guest or receipt.guest
        receipt.cleanup = click.cleanup
        receipt.cleanup_detail = click.cleanup_detail
        receipt.release = click.release
        receipt.initial = click.initial or receipt.initial
        receipt.aborted = click.aborted
        receipt.cancel = click.cancel
        if click.failure:
            receipt.failure = click.failure
            receipt.detail = click.detail
        return self._end(receipt, start)

    def double_click_at(self, x, y, button=LEFT, interval_ms=None, tolerance=2):
        if button not in (LEFT, RIGHT, MIDDLE):
            raise ValueError('exactly one of LEFT, RIGHT or MIDDLE is required')
        start = self._begin()
        self._validate_point((x, y), 'target')
        interval = self.double_click_ms if interval_ms is None else interval_ms
        if type(interval) is not int or not 0 <= interval <= 1000:
            raise ValueError('double-click interval must be 0..1000 emulated ms')
        receipt = PointerReceipt('double_click_at', target=(x, y))
        initial = self._initial_state(receipt)
        if initial is None:
            return self._end(receipt, start)
        self._adopt_aim(receipt, self.move_to(x, y, tolerance=tolerance))
        if not receipt.ok:
            return self._end(receipt, start)
        click = self._button_events(button, 2, gap_ms=interval, initial=initial)
        receipt.acknowledged |= click.acknowledged
        receipt.delivered = click.delivered
        receipt.guest = click.guest or receipt.guest
        receipt.cleanup = click.cleanup
        receipt.cleanup_detail = click.cleanup_detail
        receipt.release = click.release
        receipt.initial = click.initial or receipt.initial
        receipt.aborted = click.aborted
        receipt.cancel = click.cancel
        if click.failure:
            receipt.failure = click.failure
            receipt.detail = click.detail
        note = f'gap {interval} ms between the release and the second press'
        receipt.detail = f'{receipt.detail}; {note}' if receipt.detail else note
        return self._end(receipt, start)

    # -- drags -----------------------------------------------------------
    def _drag_motion(self, receipt, start, end, button, step_pixels, tolerance):
        """Move in bounded increments while held; returns False on failure."""
        x0, y0 = start
        x1, y1 = end
        distance = max(abs(x1 - x0), abs(y1 - y0))
        steps = max(1, (distance + step_pixels - 1) // step_pixels)
        stationary = 0
        for index in range(1, steps + 1):
            px, py = self._position_tuple()
            target = (int(round(x0 + (x1 - x0) * index / steps)),
                      int(round(y0 + (y1 - y0) * index / steps)))
            dxp, dyp = target[0] - px, target[1] - py
            if abs(dxp) > 1 or abs(dyp) > 1:
                ux = self.calibration.units_for(dxp, 'x')
                uy = self.calibration.units_for(dyp, 'y')
                try:
                    self.transport.move(ux, uy)
                except CommandError as exc:
                    receipt.failure = Failure.REJECTED
                    receipt.detail = f'held move rejected: {exc}'
                    self._cleanup_release(receipt, button, 'held move rejected')
                    return False
                except ProtocolError as exc:
                    receipt.failure = Failure.UNCERTAIN
                    receipt.detail = f'held move uncertain: {exc}'
                    self._cleanup_release(receipt, button, 'held move reply lost')
                    return False
                try:
                    nx, ny = self._settled_position()
                except (PointerError, ProtocolError, CommandError) as exc:
                    receipt.failure = Failure.AMBIGUOUS
                    receipt.detail = f'position could not be observed during the drag: {exc}'
                    self._cleanup_release(receipt, button, 'observation failed during the drag')
                    return False
                receipt.steps += 1
                if (nx, ny) == (px, py):
                    stationary += 1
                    if stationary >= 2:
                        receipt.actual = (nx, ny)
                        receipt.failure = Failure.BLOCKED
                        receipt.detail = 'held motion was accepted but not applied'
                        self._cleanup_release(receipt, button, 'drag motion stalled')
                        return False
                else:
                    stationary = 0
                    receipt.delivered = True
        return True

    def _await_highlight(self, receipt, verify, hold_ms, max_hold_ms):
        """Capture and ask the caller's predicate until the deadline.

        A frame that cannot be captured is an error, not a negative answer; it
        reaches the held-interval protection like any other failure.
        """
        waited = 0
        while True:
            if verify(self._frame()):
                receipt.highlight_verified = True
                receipt.highlight_stage = 'before_settle'
                return True
            if waited >= max_hold_ms:
                receipt.highlight_verified = False
                receipt.highlight_stage = 'expired'
                return False
            self._advance(hold_ms)
            waited += hold_ms

    @staticmethod
    def _cancel_note(receipt):
        record = receipt.cancel or {}
        return record.get('detail') or 'Escape was not attempted'

    def drag(self, start, end, button=LEFT, step_pixels=24, tolerance=2, hold_ms=0):
        """Press at ``start``, move in bounded increments, release at ``end``.

        A generic drag has no menu semantics: no nudge, no fixed hold, and no
        success unless the endpoint is reached within ``tolerance``. Use
        :meth:`menu_drag` for DeskMate-style menu gestures.
        """
        begin = self._begin()
        self._validate_point(start, 'start')
        self._validate_point(end, 'end')
        if button not in (LEFT, RIGHT, MIDDLE):
            raise ValueError('exactly one of LEFT, RIGHT or MIDDLE is required')
        if type(step_pixels) is not int or not 1 <= step_pixels <= 64:
            raise ValueError('step_pixels must be 1..64')
        if type(tolerance) is not int or not 0 <= tolerance <= 16:
            raise ValueError('tolerance must be 0..16 pixels')
        if (type(hold_ms) is not int or not 0 <= hold_ms <= 5000
                or hold_ms % QUANTUM_MS):
            raise ValueError('hold_ms must be 0..5000 emulated ms in 10 ms quanta')
        blocked = self._blocked_receipt('drag')
        if blocked:
            return blocked
        receipt = PointerReceipt('drag', target=tuple(end))
        try:
            frame = self._frame()
        except (PointerError, ProtocolError, CommandError) as exc:
            receipt.failure = Failure.NOT_LOCATED
            receipt.detail = f'framebuffer unavailable: {exc}'
            return self._end(receipt, begin)
        for point, name in ((start, 'start'), (end, 'end')):
            if not (0 <= point[0] < frame.width and 0 <= point[1] < frame.height):
                receipt.failure = Failure.OUT_OF_RANGE
                receipt.detail = f'{name} {tuple(point)} is outside {frame.width}x{frame.height}'
                return self._end(receipt, begin)
        # Before aiming: an unexpected hold belongs to no gesture of ours, and a
        # move would otherwise clear it silently through its absolute mask.
        if self._initial_state(receipt) is None:
            return self._end(receipt, begin)
        aim = self.move_to(*start, tolerance=tolerance)
        if not aim.ok:
            receipt.failure = aim.failure
            receipt.detail = f'aim failed: {aim.detail}'
            receipt.actual = aim.actual
            return self._end(receipt, begin)
        if not self._press_guarded(receipt, button):
            return self._end(receipt, begin)
        with self._held(receipt, button, 'drag aborted while held'):
            if hold_ms:
                self._advance(hold_ms)
            if self._drag_motion(receipt, start, end, button, step_pixels, tolerance):
                px, py = self._settled_position()
                receipt.actual = (px, py)
                if abs(px - end[0]) > tolerance or abs(py - end[1]) > tolerance:
                    receipt.failure = Failure.NOT_REACHED
                    receipt.detail = (f'endpoint {tuple(end)} not reached: '
                                      f'actual {(px, py)}, tolerance {tolerance}')
                    self._cleanup_release(receipt, button, 'endpoint not reached')
                    return self._end(receipt, begin)
                if self._release_guarded(receipt, button):
                    receipt.detail = 'endpoint reached; application action is not observed'
                    return self._end(receipt, begin)
        if receipt.failure is None:
            receipt.failure = Failure.ABORTED
            receipt.detail = ('the held interval ended without a recorded release: '
                              + (receipt.detail or 'no further evidence'))
        return self._end(receipt, begin)

    def menu_drag(self, title, item, button=LEFT, step_pixels=8, tolerance=2,
                  hold_ms=120, max_hold_ms=2400, verify=None):
        """Arm a menu on its title, drag to an item, then release.

        ``verify`` is a callable receiving the current :class:`Frame` and
        returning True only when the intended entry is highlighted. DeskMate
        highlights one processing tick late, so a fixed hold is not evidence.
        Without ``verify`` the gesture still completes, but the receipt records
        that the highlight was not verified and never claims activation.

        If verification does not succeed within ``max_hold_ms``, Escape cancels
        the open menu before the release, so a stale highlight cannot activate
        the wrong entry.
        """
        begin = self._begin()
        self._validate_point(title, 'title')
        self._validate_point(item, 'item')
        if button not in (LEFT, RIGHT, MIDDLE):
            raise ValueError('exactly one of LEFT, RIGHT or MIDDLE is required')
        if type(step_pixels) is not int or not 1 <= step_pixels <= 64:
            raise ValueError('step_pixels must be 1..64')
        if type(tolerance) is not int or not 0 <= tolerance <= 16:
            raise ValueError('tolerance must be 0..16 pixels')
        if (type(hold_ms) is not int or not 20 <= hold_ms <= 1000
                or hold_ms % QUANTUM_MS):
            raise ValueError('hold_ms must be 20..1000 emulated ms in 10 ms quanta')
        if (type(max_hold_ms) is not int or not hold_ms <= max_hold_ms <= 60000
                or max_hold_ms % QUANTUM_MS):
            raise ValueError(
                'max_hold_ms must be at least hold_ms and at most 60000, in 10 ms quanta')
        if verify is not None and not callable(verify):
            raise ValueError('verify must be callable or None')
        blocked = self._blocked_receipt('menu_drag')
        if blocked:
            return blocked
        receipt = PointerReceipt('menu_drag', target=tuple(item))
        try:
            frame = self._frame()
        except (PointerError, ProtocolError, CommandError) as exc:
            receipt.failure = Failure.NOT_LOCATED
            receipt.detail = f'framebuffer unavailable: {exc}'
            return self._end(receipt, begin)
        for point, name in ((title, 'title'), (item, 'item')):
            if not (0 <= point[0] < frame.width and 0 <= point[1] < frame.height):
                receipt.failure = Failure.OUT_OF_RANGE
                receipt.detail = f'{name} {tuple(point)} is outside {frame.width}x{frame.height}'
                return self._end(receipt, begin)
        # Before aiming: an unexpected hold belongs to no gesture of ours, and a
        # move would otherwise clear it silently through its absolute mask.
        if self._initial_state(receipt) is None:
            return self._end(receipt, begin)
        aim = self.move_to(*title, tolerance=tolerance)
        if not aim.ok:
            receipt.failure = aim.failure
            receipt.detail = f'aim failed: {aim.detail}'
            receipt.actual = aim.actual
            return self._end(receipt, begin)
        if not self._press_guarded(receipt, button):
            return self._end(receipt, begin)
        with self._held(receipt, button, 'menu gesture aborted while held',
                        failure=Failure.UNVERIFIED, cancel=True):
            if not self._drag_motion(receipt, title, item, button, step_pixels, tolerance):
                return self._end(receipt, begin)
            if verify is None:
                self._advance(hold_ms)
            elif not self._await_highlight(receipt, verify, hold_ms, max_hold_ms):
                receipt.failure = Failure.UNVERIFIED
                self._cancel_menu(receipt, 'highlight not confirmed')
                receipt.detail = (f'highlight not confirmed within {max_hold_ms} ms; '
                                  f'Escape before release: {self._cancel_note(receipt)}')
                self._cleanup_release(receipt, button, 'highlight unverified')
                return self._end(receipt, begin)
            px, py = self._settled_position()
            receipt.actual = (px, py)
            if abs(px - item[0]) > tolerance or abs(py - item[1]) > tolerance:
                receipt.failure = Failure.NOT_REACHED
                receipt.detail = (f'item {tuple(item)} not reached: actual {(px, py)}, '
                                  f'tolerance {tolerance}')
                self._cancel_menu(receipt, 'menu item not reached')
                self._cleanup_release(receipt, button, 'menu item not reached')
                return self._end(receipt, begin)
            if verify is None:
                receipt.detail = ('released without highlight verification; the selected '
                                  'entry and any application action are unconfirmed')
            else:
                # Re-check as late as possible: settling between the first match
                # and the release must not be able to invalidate the evidence
                # without the receipt recording it.
                if not verify(self._frame()):
                    receipt.highlight_verified = False
                    receipt.highlight_stage = 'immediately_before_release'
                    receipt.failure = Failure.UNVERIFIED
                    self._cancel_menu(receipt, 'highlight lost before release')
                    receipt.detail = ('the highlight no longer matched when re-checked '
                                      'immediately before release; Escape before '
                                      f'release: {self._cancel_note(receipt)}')
                    self._cleanup_release(receipt, button, 'highlight unverified')
                    return self._end(receipt, begin)
                receipt.highlight_stage = 'immediately_before_release'
                receipt.detail = ('highlight confirmed immediately before release; '
                                  'application activation is not observed')
            if not self._release_guarded(receipt, button):
                return self._end(receipt, begin)
            return self._end(receipt, begin)
        if receipt.failure is None:
            receipt.failure = Failure.ABORTED
            receipt.detail = ('the held interval ended without a recorded release: '
                              + (receipt.detail or 'no further evidence'))
        return self._end(receipt, begin)

    def release_all(self):
        """Idempotent recovery: leave every button released and prove it.

        This is the only operation allowed while the pointer is unresolved, and
        only a fresh post-release observation clears that state. A zero mask
        read from a record that predates the release, or from a diagnostic that
        has stopped advancing, is not accepted as proof.
        """
        start = self._begin()
        receipt = PointerReceipt('release_all')
        try:
            self.transport.release_all()
            receipt.acknowledged = True
        except (CommandError, ProtocolError) as exc:
            receipt.failure = Failure.UNCERTAIN
            receipt.detail = str(exc)
            receipt.cleanup = 'unresolved'
            receipt.cleanup_detail = str(exc)
            self.unresolved = f'release_all failed: {exc}'
            return self._end(receipt, start)
        try:
            observation = self._observe_until(lambda state: state['buttons'] == 0,
                                              self.release_timeout_ms,
                                              'a released state')
        except (PointerError, ProtocolError, CommandError) as exc:
            receipt.failure = Failure.UNCERTAIN
            receipt.detail = f'release sent but not confirmed: {exc}'
            receipt.cleanup = 'unresolved'
            receipt.cleanup_detail = str(exc)
            self.unresolved = f'release could not be confirmed: {exc}'
            return self._end(receipt, start)
        self.transport.confirm(observation['sample']['buttons'])
        receipt.guest = observation['sample']
        receipt.release = {'buttons': observation['sample']['buttons'],
                           'ticks_delta': observation['ticks_delta'],
                           'waited_ms': observation['emulated_ms'],
                           'fresh_after_release': True,
                           'cached_mask': self.transport.buttons}
        receipt.delivered = True
        receipt.cleanup = 'released'
        self.unresolved = None
        return self._end(receipt, start)


class ScreenState:
    """Framebuffer observation for application-visible expectations."""

    def __init__(self, client, step_ms=100):
        self.client = client
        self.step_ms = step_ms

    def capture(self):
        png, meta = self.client.framebuffer()
        return Frame.from_png(png), meta

    def digest(self, box=None):
        return self.capture()[0].digest(box)

    def wait_change(self, before, timeout_ms=3000, box=None):
        """Advance until the frame (or a region) differs from ``before``."""
        frame = None
        elapsed = 0
        while elapsed <= timeout_ms:
            frame, meta = self.capture()
            if frame.digest(box) != before.digest(box):
                return {'changed': True, 'emulated_ms': elapsed, 'status': meta,
                        'frame': frame, 'digest': frame.digest(box)}
            if elapsed == timeout_ms:
                break
            step = min(self.step_ms, timeout_ms - elapsed)
            self.client.advance(step)
            elapsed += step
        return {'changed': False, 'emulated_ms': elapsed, 'frame': frame,
                'digest': frame.digest(box) if frame else None}


# -- optional guest oracle -------------------------------------------------

MDIAG_SIGNATURE = b'MDIAG001'
MDIAG_LAYOUT = struct.Struct('<8sHHHHHHHH')


class MemoryMouseOracle:
    """Read the guest ``INT 33h`` state published by the resident diagnostic.

    The diagnostic is independently authored (``tools/experimental/
    guest_mouse_diag``) and installed by the experiment. Reading it proves the
    guest mouse driver processed motion and buttons, which a socket reply
    cannot. It does not prove an application acted on them.
    """

    def __init__(self, client, segment, offset=0):
        if not 0 <= segment < 0x10000 or not 0 <= offset < 0x10000:
            raise ValueError('invalid diagnostic address')
        self.client = client
        self.address = segment * 16 + offset

    @classmethod
    def discover(cls, client, limit=0xA0000, chunk=65536, image=None):
        """Find the resident record by signature in conventional RAM."""
        if not 0x1000 <= limit <= 0xA0000 or not 1024 <= chunk <= 65536:
            raise ValueError('invalid discovery bounds')
        if image is None:
            chunks = []
            for base in range(0, limit, chunk):
                length = min(chunk, limit - base)
                chunks.append((base, client.memory(base, length)))
        else:
            chunks = [(0, image)]
        for base, data in chunks:
            index = data.find(MDIAG_SIGNATURE)
            while index >= 0:
                address = base + index
                if address + MDIAG_LAYOUT.size <= limit:
                    try:
                        cls(client, address >> 4, address & 0xF).read()
                        return cls(client, address >> 4, address & 0xF)
                    except (PointerError, ProtocolError, CommandError):
                        pass
                index = data.find(MDIAG_SIGNATURE, index + 1)
        raise PointerError('guest mouse diagnostic not found in conventional RAM')

    def read(self):
        """One held read; ticks only advance when the caller advances time."""
        data = self.client.memory(self.address, MDIAG_LAYOUT.size)
        (signature, x, y, buttons, presses, releases, ticks,
         version, _reserved) = MDIAG_LAYOUT.unpack(data)
        if signature != MDIAG_SIGNATURE:
            raise PointerError('guest mouse diagnostic signature mismatch')
        if version != 1:
            raise PointerError(f'unsupported guest diagnostic version {version}')
        if buttons > 7:
            raise PointerError('guest diagnostic reports an invalid button mask')
        return {'x': x, 'y': y, 'buttons': buttons, 'presses': presses,
                'releases': releases, 'ticks': ticks, 'address': self.address}

    def verify_live(self, milliseconds=120):
        """Prove the record is being updated by advancing emulated time.

        The tick delta is modular: the diagnostic's counter is a 16-bit word
        and rolls over roughly hourly at 18.2 Hz.
        """
        if type(milliseconds) is not int or not 10 <= milliseconds <= 60000:
            raise ValueError('verify_live needs 10..60000 emulated milliseconds')
        first = self.read()
        self.client.advance(milliseconds)
        second = self.read()
        delta = counter_advance(first['ticks'], second['ticks'])
        if delta == 0:
            raise PointerError('guest diagnostic is not advancing; state is unusable')
        return {'ticks_before': first['ticks'], 'ticks_after': second['ticks'],
                'ticks_delta': delta, 'emulated_ms': milliseconds, 'sample': second}
