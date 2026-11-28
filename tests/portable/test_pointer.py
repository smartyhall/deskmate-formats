"""Portable pointer tests: synthetic guest with the measured response curve.

No ROMs, no emulator and no DeskMate media are needed. The fake guest models
the behaviour measured natively in campaign graphical-input-qualification-001:
requests under 128 counts are scaled by an accelerated curve, the driver only
consumes motion on its 18.2 Hz tick, the clamp corner is (0, 5), and its
diagnostic counters are 16-bit words that wrap.

The fake also keeps device-level button state separate from what the resident
diagnostic last published from its timer hook, because that difference is what
makes an immediate read after a release command look like proof when it is not.

Fault injection covers the paths that native trials cannot force on demand:
rejected and lost press replies (including one that is applied before the reply
is lost), lost and delayed releases, a stalled diagnostic, a lagging publish, a
guest that stops observing while a button is held, motion that is accepted but
never applied, a caller's verification predicate raising, counter rollover, and
transport failures during advancement.
"""
import struct
import unittest
import zlib

from deskmate_formats.automation.client import CommandError, ProtocolError
from deskmate_formats.automation.pointer import (
    ESC, MDIAG_LAYOUT, MDIAG_SIGNATURE, Calibration, Cursor, Failure, Frame,
    FrameCursor, MemoryMouseOracle, Pointer, PointerError, counter_advance,
)

CURVE = ((4, 2), (8, 10), (16, 26), (24, 42), (32, 58), (48, 90), (64, 122))
CLAMP = (0, 5)
SIZE = (640, 480)


def _chunk(tag, data):
    return (struct.pack('>I', len(data)) + tag + data
            + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF))


def png(width, height, cursor=None):
    """Minimal RGB PNG with an optional 12x16 cursor block."""
    rows = []
    for y in range(height):
        row = bytearray(b'\x00')
        for x in range(width):
            inside = (cursor is not None
                      and cursor[0] <= x < cursor[0] + 12
                      and cursor[1] <= y < cursor[1] + 16)
            row.extend(b'\x00\x00\x00' if inside else b'\xc0\xc0\xc0')
        rows.append(bytes(row))
    raw = zlib.compress(b''.join(rows), 1)
    return (b'\x89PNG\r\n\x1a\n'
            + _chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
            + _chunk(b'IDAT', raw) + _chunk(b'IEND', b''))


def deliver(units):
    """Apply the measured curve to one axis, as the guest driver would."""
    if abs(units) >= 128:
        return 0
    sign = 1 if units >= 0 else -1
    magnitude = abs(units)
    if magnitude < CURVE[0][0]:
        return sign * 1
    for (u0, p0), (u1, p1) in zip(CURVE, CURVE[1:]):
        if magnitude <= u1:
            return sign * int(round(p0 + (magnitude - u0) * (p1 - p0) / (u1 - u0)))
    return sign * int(round(magnitude * CURVE[-1][1] / CURVE[-1][0]))


class FakeGuest:
    """Synthetic guest: device state, the driver's tick, and what was published.

    ``buttons`` is the device-level mask a socket command sets. The diagnostic
    record carries ``sampled_buttons`` and ``sampled`` position, which only
    change when the timer hook runs; with ``sample_lag`` the record keeps
    publishing the previous state for that many ticks.
    """

    RECORD_ADDRESS = 0x49A * 16

    def __init__(self, width=640, height=480, period_ms=55, dead=(), ticks=0,
                 y_scale=1.0):
        self.width = width
        self.height = height
        self.period_ms = period_ms
        self.dead = set(dead)
        self.y_scale = y_scale
        self.x, self.y = 320, 100
        self.buttons = 0
        self.sampled_buttons = 0
        self.sampled = [self.x, self.y]
        self.presses = 0
        self.releases = 0
        self.ticks = ticks & 0xFFFF
        self.pending = [0, 0]
        self.clock = 0
        self.frozen = False
        self.silent = False
        self.silent_after_press = False
        self.stall_held = False
        self.memory_fail = False
        self.diagnostic_available = True
        self.advance_fail = False
        self.reject_all = False
        self.fail_all = False
        self.reject_sequence = []
        # Review faults: a late publish, a late device release, a press applied
        # before its reply is lost, and failures armed only while held.
        self.sample_lag = 0
        self.release_delay_ticks = 0
        self.apply_before_fail = False
        self.advance_fail_held_after = None
        self.memory_fail_held_after = None
        self.tap_fault = None
        self._stale = 0
        self._pending_release = None
        self._held_advances = 0
        self._held_reads = 0
        self.commands = []
        self.show_cursor = True
        self.shown = (self.x, self.y)

    # -- socket surface -------------------------------------------------
    def _fault_mode(self):
        if self.fail_all:
            return 'fail'
        if self.reject_all:
            return 'reject'
        if self.reject_sequence:
            return self.reject_sequence.pop(0)
        return None

    def mouse(self, dx, dy, buttons):
        mode = self._fault_mode()
        if mode in (None, 'ok') or (mode == 'fail' and self.apply_before_fail):
            self._apply_mouse(dx, dy, buttons)
        if mode == 'reject':
            raise CommandError('fake rejection')
        if mode == 'fail':
            raise ProtocolError('fake transport failure')
        self.commands.append(('mouse', dx, dy, buttons))
        return {'ok': True}

    def advance(self, milliseconds, stop=None):
        if type(milliseconds) is not int or milliseconds % 10:
            raise ValueError('advance requires quantum-aligned milliseconds')
        if self.advance_fail:
            raise ProtocolError('fake advance failure')
        if self.buttons:
            self._held_advances += 1
            if (self.advance_fail_held_after is not None
                    and self._held_advances > self.advance_fail_held_after):
                raise ProtocolError('fake advance failure while the button was held')
        self.commands.append(('advance', milliseconds))
        remaining = milliseconds
        while remaining >= self.period_ms:
            remaining -= self.period_ms
            self.clock += self.period_ms
            self._tick()
        self.clock += remaining
        return {'ok': True, 'actual_delta_ms': milliseconds}

    def tap(self, code):
        if self.tap_fault == 'reject':
            raise CommandError('fake rejection')
        if self.tap_fault == 'fail':
            raise ProtocolError('fake transport failure')
        self.commands.append(('tap', code))
        return {'ok': True}

    def framebuffer(self):
        cursor = (self.shown[0], self.shown[1]) if self.show_cursor else None
        return png(self.width, self.height, cursor), {'w': self.width}

    def memory(self, address, length):
        if self.memory_fail or not self.diagnostic_available:
            raise ProtocolError('fake memory failure')
        if self.buttons:
            self._held_reads += 1
            if (self.memory_fail_held_after is not None
                    and self._held_reads > self.memory_fail_held_after):
                raise ProtocolError('fake memory failure while the button was held')
        record = MDIAG_LAYOUT.pack(MDIAG_SIGNATURE, self.sampled[0], self.sampled[1],
                                   self.sampled_buttons, self.presses, self.releases,
                                   self.ticks, 1, 0)
        buf = bytearray(length)
        start = self.RECORD_ADDRESS - address
        for index, value in enumerate(record):
            position = start + index
            if 0 <= position < length:
                buf[position] = value
        return bytes(buf)

    # -- driver model ---------------------------------------------------
    def _apply_mouse(self, dx, dy, buttons):
        device = buttons
        for mask in (1, 2, 4):
            was = bool(self.buttons & mask)
            want = bool(buttons & mask)
            if want and not was:
                self.presses = (self.presses + 1) & 0xFFFF
            elif was and not want:
                if self.release_delay_ticks:
                    device |= mask
                    self._pending_release = (mask, self.release_delay_ticks)
                else:
                    self.releases = (self.releases + 1) & 0xFFFF
        if device and not self.buttons and self.silent_after_press:
            self.silent = True
        self.buttons = device
        self.pending[0] += dx
        self.pending[1] += dy
        self._stale = self.sample_lag

    def _tick(self):
        if self.silent:
            return
        self.ticks = (self.ticks + 1) & 0xFFFF
        if self._pending_release is not None:
            mask, left = self._pending_release
            if left <= 1:
                self.buttons &= ~mask
                self.releases = (self.releases + 1) & 0xFFFF
                self._pending_release = None
            else:
                self._pending_release = (mask, left - 1)
        if self._stale > 0:
            self._stale -= 1
        else:
            self.sampled_buttons = self.buttons
            self.sampled[0], self.sampled[1] = self.x, self.y
        if self.frozen or (self.stall_held and self.buttons):
            self.pending = [0, 0]
            return
        dx, dy = self.pending
        self.pending = [0, 0]
        if dx and abs(dx) not in self.dead:
            self.x = self._axis(self.x + deliver(dx), self.width)
        if dy and abs(dy) not in self.dead:
            self.y = self._axis(self.y + int(deliver(dy) * self.y_scale), self.height)
        self.x = max(CLAMP[0], min(self.width - 1, self.x))
        self.y = max(CLAMP[1], min(self.height - 1, self.y))
        self.shown = (self.x, self.y)

    @staticmethod
    def _axis(value, extent):
        return max(0, min(extent - 1, value))


def oracle_for(guest):
    return MemoryMouseOracle(guest, 0x49A)


def make_pointer(guest, **kwargs):
    return Pointer(guest, oracle=oracle_for(guest), **kwargs)


def frame_with(blocks, size=100):
    rgb = bytearray(b'\xc0' * (size * size * 3))
    for x0, y0 in blocks:
        for y in range(y0, y0 + 4):
            for x in range(x0, x0 + 4):
                i = 3 * (y * size + x)
                rgb[i:i + 3] = b'\x00\x00\x00'
    return Frame(size, size, bytes(rgb))


class TrackingRequirementTests(unittest.TestCase):
    def test_pointer_requires_the_guest_diagnostic(self):
        guest = FakeGuest()
        with self.assertRaises(PointerError):
            Pointer(guest)

    def test_framecursor_refuses_ambiguous_regions(self):
        cursor = FrameCursor(FakeGuest())
        before = frame_with([])
        after = frame_with([(10, 10), (40, 40)])
        with self.assertRaises(PointerError):
            cursor.locate(before, after, None)

    def test_framecursor_follows_a_known_sprite(self):
        cursor = FrameCursor(FakeGuest())
        before = frame_with([(10, 10)])
        after = frame_with([(40, 40)])
        located = cursor.locate(before, after, Cursor(10, 10, 4, 4))
        self.assertEqual((40, 40), (located.x, located.y))

    def test_home_establishes_the_measured_clamp_corner(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        home = pointer.home()
        self.assertEqual([0, 5], home['origin'])
        self.assertEqual('guest_oracle', home['source'])

    def test_home_reports_a_pointer_stalled_away_from_the_clamp(self):
        guest = FakeGuest()
        guest.frozen = True
        pointer = make_pointer(guest)
        with self.assertRaises(PointerError):
            pointer.home()

    def test_home_does_not_invent_a_sprite_size(self):
        guest = FakeGuest()
        guest.show_cursor = False
        pointer = make_pointer(guest)
        home = pointer.home()
        self.assertIsNone(home['sprite'])
        self.assertFalse(home['sprite_confirmed'])


class CalibrationTests(unittest.TestCase):
    def test_inverse_curve_matches_measured_response(self):
        curve = [(4, 2.0), (8, 10.0), (16, 26.0), (24, 42.0), (32, 58.0),
                 (48, 90.0), (64, 122.0)]
        calibration = Calibration(x_ratio=1.9, y_ratio=1.9,
                                  curves={'x': curve, 'y': curve})
        for units, pixels in curve:
            self.assertEqual(pixels, deliver(calibration.units_for(int(pixels))))

    def test_requests_never_reach_the_truncation_limit(self):
        calibration = Calibration(x_ratio=1.9, y_ratio=1.9,
                                  curves={'x': list(map(tuple, CURVE))})
        for delta in (1, 5, 200, 5000, -5000):
            self.assertLess(abs(calibration.units_for(delta)), 128)

    def test_dead_zone_size_is_skipped_not_fatal(self):
        guest = FakeGuest(dead=(4,))
        pointer = make_pointer(guest)
        calibration = pointer.calibrate()
        self.assertTrue(calibration.skipped)
        self.assertIsNone(pointer.move_to(300, 200).failure)

    def test_axes_are_measured_and_inverted_separately(self):
        guest = FakeGuest(y_scale=0.5)
        pointer = make_pointer(guest)
        calibration = pointer.calibrate()
        x_curve = dict(calibration.curves['x'])
        y_curve = dict(calibration.curves['y'])
        self.assertLess(y_curve[64], x_curve[64])
        self.assertGreater(calibration.units_for(60, 'y'),
                           calibration.units_for(60, 'x'))

    def test_calibration_records_its_measured_scope(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        calibration = pointer.calibrate()
        self.assertEqual(SIZE, calibration.screen)
        self.assertEqual(CLAMP, calibration.clamp)
        self.assertGreater(calibration.emulated_ms, 0)
        self.assertIn('640x480', calibration.notes[0])


class MovementTests(unittest.TestCase):
    def test_move_to_reaches_target(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        receipt = pointer.move_to(120, 90)
        self.assertIsNone(receipt.failure)
        self.assertLessEqual(abs(receipt.actual[0] - 120), 2)
        self.assertLessEqual(abs(receipt.actual[1] - 90), 2)
        self.assertGreater(receipt.steps, 0)
        self.assertTrue(receipt.delivered)

    def test_move_to_out_of_range_is_classified(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        before = len(guest.commands)
        receipt = pointer.move_to(700, 90)
        self.assertEqual(Failure.OUT_OF_RANGE, receipt.failure)
        self.assertFalse(receipt.ok)
        self.assertFalse(receipt.acknowledged)
        self.assertEqual(before, len(guest.commands))

    def test_already_at_target_does_not_claim_delivery(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        pointer.home()
        pointer.calibrate()
        receipt = pointer.move_to(pointer.position.x, pointer.position.y)
        self.assertTrue(receipt.ok)
        self.assertFalse(receipt.acknowledged)
        self.assertFalse(receipt.delivered)

    def test_stalled_driver_is_reported_as_blocked(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        pointer.home()
        pointer.calibrate()
        guest.frozen = True
        receipt = pointer.move_to(40, 300)
        self.assertIn(receipt.failure, (Failure.BLOCKED, Failure.AMBIGUOUS))
        self.assertFalse(receipt.ok)

    def test_queued_motion_waits_for_the_driver_tick(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        pointer.home()
        before = guest.ticks
        pointer.sample_settled(min_ticks=2)
        self.assertGreaterEqual(counter_advance(before, guest.ticks), 2)

    def test_silent_driver_raises_instead_of_guessing(self):
        guest = FakeGuest()
        pointer = make_pointer(guest, settle_ms=20)
        guest.mouse(8, 0, 0)
        guest.silent = True
        with self.assertRaises(PointerError):
            pointer.sample_settled(min_ticks=2, timeout_ms=200)

    def test_settling_handles_tick_rollover(self):
        guest = FakeGuest(ticks=65534)
        pointer = make_pointer(guest)
        pointer.sample_settled(min_ticks=2, timeout_ms=400)
        self.assertLess(guest.ticks, 65534)
        self.assertGreaterEqual(counter_advance(65534, guest.ticks), 2)

    def test_counter_advance_is_modular(self):
        self.assertEqual(3, counter_advance(65535, 2))
        self.assertEqual(0xFFFF, counter_advance(0, 0xFFFF))
        with self.assertRaises(ValueError):
            counter_advance(-1, 2)


class ButtonTests(unittest.TestCase):
    def test_click_delivers_one_press_and_one_release(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        receipt = pointer.click_at(200, 200)
        self.assertIsNone(receipt.failure)
        self.assertEqual(1, guest.presses)
        self.assertEqual(1, guest.releases)
        self.assertEqual(0, guest.buttons)
        self.assertEqual(1, receipt.guest['press_events'])
        self.assertEqual(1, receipt.guest['release_events'])
        self.assertEqual('released', receipt.cleanup)

    def test_press_counter_rollover_is_measured_modularly(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        pointer.home()
        pointer.calibrate()
        guest.presses = 65535
        guest.releases = 65535
        receipt = pointer.click()
        self.assertIsNone(receipt.failure)
        self.assertEqual(1, receipt.guest['press_events'])
        self.assertEqual(1, receipt.guest['release_events'])
        self.assertEqual(0, guest.presses)

    def test_rejected_press_requires_no_cleanup(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        guest.reject_sequence = ['reject']
        receipt = pointer.click()
        self.assertEqual(Failure.REJECTED, receipt.failure)
        self.assertEqual('not_required', receipt.cleanup)
        self.assertEqual(0, guest.buttons)
        self.assertIn('fake rejection', receipt.detail)

    def test_uncertain_press_is_released_and_keeps_the_original_failure(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        guest.reject_sequence = ['fail']
        receipt = pointer.click()
        self.assertEqual(Failure.UNCERTAIN, receipt.failure)
        self.assertEqual('released', receipt.cleanup)
        self.assertIn('fake transport failure', receipt.detail)
        self.assertEqual(0, guest.buttons)

    def test_failed_release_marks_the_pointer_unresolved(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        guest.reject_sequence = ['ok', 'reject', 'reject', 'reject']
        receipt = pointer.click()
        self.assertEqual(Failure.REJECTED, receipt.failure)
        self.assertEqual('unresolved', receipt.cleanup)
        self.assertFalse(receipt.ok)
        self.assertEqual(1, guest.buttons)
        self.assertIsNotNone(pointer.unresolved)

        before = len(guest.commands)
        blocked = pointer.click()
        self.assertEqual(Failure.UNRESOLVED, blocked.failure)
        self.assertEqual(before, len(guest.commands))

        recovered = pointer.release_all()
        self.assertTrue(recovered.ok)
        self.assertIsNone(pointer.unresolved)
        self.assertEqual(0, guest.buttons)
        self.assertIsNone(pointer.click().failure)

    def test_uncertain_release_marks_the_pointer_unresolved(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        guest.reject_sequence = ['ok', 'fail', 'fail', 'fail']
        receipt = pointer.click()
        self.assertEqual(Failure.UNCERTAIN, receipt.failure)
        self.assertEqual('unresolved', receipt.cleanup)
        self.assertEqual(1, guest.buttons)
        self.assertIsNotNone(pointer.unresolved)

    def test_release_all_is_idempotent(self):
        guest = FakeGuest()
        guest.mouse(0, 0, 1)
        pointer = make_pointer(guest)
        receipt = pointer.release_all()
        self.assertTrue(receipt.ok)
        self.assertEqual('released', receipt.cleanup)
        self.assertEqual(0, guest.buttons)
        self.assertTrue(pointer.release_all().ok)

    def test_double_click_records_two_press_release_pairs(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        receipt = pointer.double_click_at(120, 120)
        self.assertEqual(2, guest.presses)
        self.assertEqual(2, guest.releases)
        self.assertIn('gap', receipt.detail or '')
        self.assertEqual(2, receipt.guest['expected_events'])

    def test_double_click_interval_is_validated_before_input(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        before = list(guest.commands)
        with self.assertRaises(ValueError):
            pointer.double_click_at(120, 120, interval_ms=5000)
        self.assertEqual(before, guest.commands)


class DragTests(unittest.TestCase):
    def test_drag_presses_moves_and_releases(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        receipt = pointer.drag((80, 60), (200, 300), step_pixels=16)
        self.assertIsNone(receipt.failure)
        self.assertLessEqual(abs(receipt.actual[1] - 300), 2)
        self.assertEqual(1, guest.presses)
        self.assertEqual(1, guest.releases)
        self.assertEqual(0, guest.buttons)
        self.assertEqual('released', receipt.cleanup)

    def test_drag_holds_the_button_across_intermediate_moves(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        pointer.drag((80, 60), (300, 300), step_pixels=20)
        presses = [i for i, c in enumerate(guest.commands)
                   if c[0] == 'mouse' and c[3] == 1 and not (c[1], c[2]) == (0, 0)]
        releases = [i for i, c in enumerate(guest.commands) if c[0] == 'mouse' and c[3] == 0]
        self.assertTrue(presses and releases)
        after = guest.commands[presses[0]:releases[-1]]
        moves = [c for c in after if c[0] == 'mouse' and (c[1] or c[2])]
        self.assertTrue(moves)
        self.assertTrue(all(c[3] == 1 for c in moves))

    def test_drag_without_endpoint_convergence_is_not_success(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        pointer.home()
        pointer.calibrate()
        start = (pointer.position.x, pointer.position.y)
        receipt = pointer.drag(start, (start[0] + 1, start[1]), tolerance=0)
        self.assertIn(receipt.failure, (Failure.NOT_REACHED, Failure.BLOCKED))
        self.assertFalse(receipt.ok)
        self.assertEqual(0, guest.buttons)
        self.assertEqual('released', receipt.cleanup)

    def test_drag_reports_stalled_motion_as_blocked(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        guest.stall_held = True
        receipt = pointer.drag((80, 60), (300, 300), step_pixels=20)
        self.assertEqual(Failure.BLOCKED, receipt.failure)
        self.assertFalse(receipt.ok)
        self.assertEqual(0, guest.buttons)
        self.assertEqual('released', receipt.cleanup)

    def test_generic_drag_has_no_menu_nudge(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        pointer.home()
        pointer.calibrate()
        pointer.move_to(400, 300)
        mark = len(guest.commands)
        receipt = pointer.drag((400, 300), (400, 300))
        self.assertTrue(receipt.ok)
        segment = guest.commands[mark:]
        self.assertFalse(any(c[0] == 'mouse' and (c[1], c[2]) == (1, 0)
                             for c in segment))

    def test_drag_validates_its_target_before_input(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        before = list(guest.commands)
        receipt = pointer.drag((80, 60), (700, 90))
        self.assertEqual(Failure.OUT_OF_RANGE, receipt.failure)
        self.assertFalse(receipt.acknowledged)
        self.assertEqual(before, guest.commands)

    def test_invalid_parameters_never_touch_the_guest(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        before = list(guest.commands)
        cases = (
            lambda: pointer.move_to(10, 10, tolerance=-1),
            lambda: pointer.move_to(10, 10, max_steps=0),
            lambda: pointer.move_to(10.5, 10),
            lambda: pointer.drag((0, 0), (10, 10), step_pixels=0),
            lambda: pointer.drag((0, 0), (10, 10), tolerance=99),
            lambda: pointer.drag((0, 0), (10, 10), hold_ms=90000),
            lambda: pointer.drag((0, 0), (10, 10), hold_ms=125),
            lambda: pointer.drag((0, 0), (10, 10), button=8),
            lambda: pointer.click_at(10, 10, button=8),
            lambda: pointer.menu_drag((35, 42), (50, 79), verify=42),
            lambda: pointer.menu_drag((35, 42), (50, 79), hold_ms=105),
        )
        for case in cases:
            with self.assertRaises(ValueError):
                case()
        self.assertEqual(before, guest.commands)


class MenuTests(unittest.TestCase):
    def test_menu_gesture_verifies_the_highlight_before_release(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        checks = []

        def verify(frame):
            checks.append(frame)
            return len(checks) >= 2

        receipt = pointer.menu_drag((35, 42), (50, 79), verify=verify)
        self.assertTrue(receipt.ok)
        self.assertTrue(receipt.highlight_verified)
        self.assertEqual('immediately_before_release', receipt.highlight_stage)
        self.assertGreaterEqual(len(checks), 2)
        self.assertEqual('released', receipt.cleanup)
        self.assertIsNone(receipt.observed)

    def test_menu_gesture_cancels_when_the_highlight_never_arrives(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        receipt = pointer.menu_drag((35, 42), (50, 79), verify=lambda frame: False,
                                    hold_ms=100, max_hold_ms=200)
        self.assertEqual(Failure.UNVERIFIED, receipt.failure)
        self.assertFalse(receipt.highlight_verified)
        self.assertEqual('expired', receipt.highlight_stage)
        self.assertFalse(receipt.ok)
        self.assertIn(('tap', ESC), guest.commands)
        self.assertEqual(0, guest.buttons)
        self.assertEqual('released', receipt.cleanup)

    def test_menu_gesture_without_verification_records_the_gap(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        receipt = pointer.menu_drag((35, 42), (50, 79))
        self.assertTrue(receipt.ok)
        self.assertIsNone(receipt.highlight_verified)
        self.assertIn('unconfirmed', receipt.detail)
        self.assertEqual(0, guest.buttons)


class HeldIntervalTests(unittest.TestCase):
    """Every escape from a held interval releases, or records why it could not."""

    def test_drag_advance_failure_while_held_releases_the_button(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        guest.advance_fail_held_after = 1     # the second advancement while held fails
        receipt = pointer.drag((80, 60), (300, 300), step_pixels=20, hold_ms=800)
        self.assertEqual(Failure.UNCERTAIN, receipt.failure)
        self.assertEqual('released', receipt.cleanup)
        self.assertIn('ProtocolError', receipt.aborted)
        self.assertTrue(receipt.time_uncertain)
        self.assertEqual(0, guest.buttons)
        self.assertIsNone(pointer.unresolved)

    def test_drag_position_read_failure_while_held_releases_the_button(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        guest.memory_fail_held_after = 2      # the press observation reads twice
        receipt = pointer.drag((80, 60), (300, 300), step_pixels=20)
        self.assertEqual(Failure.UNCERTAIN, receipt.failure)
        self.assertEqual('released', receipt.cleanup)
        self.assertIn('ProtocolError', receipt.aborted)
        self.assertEqual(0, guest.buttons)

    def test_menu_predicate_raising_releases_and_keeps_the_reason(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)

        def verify(frame):
            raise RuntimeError('caller predicate failed')

        receipt = pointer.menu_drag((35, 42), (50, 79), verify=verify)
        self.assertEqual(Failure.UNVERIFIED, receipt.failure)
        self.assertEqual('released', receipt.cleanup)
        self.assertIn('RuntimeError', receipt.aborted)
        self.assertTrue(receipt.cancel['attempted'])
        self.assertTrue(receipt.cancel['acknowledged'])
        self.assertEqual(0, guest.buttons)
        self.assertFalse(receipt.ok)

    def test_drag_handed_a_non_quantum_hold_is_rejected_before_input(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        before = list(guest.commands)
        with self.assertRaises(ValueError):
            pointer.drag((0, 0), (10, 10), hold_ms=125)
        self.assertEqual(before, guest.commands)

    def test_advance_refuses_a_non_quantum_interval(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        before = list(guest.commands)
        with self.assertRaises(ValueError):
            pointer._advance(125)
        self.assertEqual(before, guest.commands)

    def test_initial_held_button_is_reported_and_cleared(self):
        guest = FakeGuest()
        guest.mouse(0, 0, 1)
        guest.advance(200)                    # the diagnostic publishes the held state
        pointer = make_pointer(guest)
        receipt = pointer.click()
        self.assertEqual(1, receipt.initial['buttons'])
        self.assertTrue(receipt.initial['cleared'])
        self.assertTrue(receipt.ok)
        self.assertEqual(0, guest.buttons)
        self.assertEqual(2, guest.releases)   # the stray hold and the click

    def test_stray_hold_is_cleared_before_a_drag_aims(self):
        guest = FakeGuest()
        guest.mouse(0, 0, 1)
        guest.advance(200)                    # the diagnostic publishes the held state
        pointer = make_pointer(guest)
        mark = len(guest.commands)
        receipt = pointer.drag((200, 200), (260, 260), step_pixels=20)
        # The hold is seen and cleared before the aim, so aiming cannot mask it.
        self.assertEqual(1, receipt.initial['buttons'])
        self.assertTrue(receipt.initial['cleared'])
        self.assertTrue(receipt.ok)
        first_mouse = next(c for c in guest.commands[mark:] if c[0] == 'mouse')
        self.assertEqual(0, first_mouse[3])
        self.assertEqual(0, guest.buttons)

    def test_stray_hold_is_cleared_before_a_click_aims(self):
        guest = FakeGuest()
        guest.mouse(0, 0, 1)
        guest.advance(200)
        pointer = make_pointer(guest)
        mark = len(guest.commands)
        receipt = pointer.click_at(200, 200)
        self.assertEqual(1, receipt.initial['buttons'])
        self.assertTrue(receipt.initial['cleared'])
        self.assertTrue(receipt.ok)
        first_mouse = next(c for c in guest.commands[mark:] if c[0] == 'mouse')
        self.assertEqual(0, first_mouse[3])
        self.assertEqual(0, guest.buttons)

    def test_cancellation_failure_cannot_bypass_the_held_cleanup(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)

        def verify(frame):
            guest.framebuffer = lambda: (_ for _ in ()).throw(
                RuntimeError('framebuffer exploded'))
            raise RuntimeError('caller predicate failed')

        receipt = pointer.menu_drag((35, 42), (50, 79), verify=verify)
        self.assertEqual(Failure.UNVERIFIED, receipt.failure)
        self.assertEqual('released', receipt.cleanup)
        self.assertEqual(0, guest.buttons)
        self.assertFalse(receipt.ok)
        self.assertTrue(receipt.cancel['attempted'])
        self.assertFalse(receipt.cancel['acknowledged'])
        self.assertIn('RuntimeError', receipt.cancel['detail'])
        self.assertIn('held-button cleanup still ran', receipt.cancel['detail'])
        self.assertIn('RuntimeError', receipt.aborted)

    def test_unobservable_initial_state_sends_no_input(self):
        guest = FakeGuest()
        guest.diagnostic_available = False
        pointer = make_pointer(guest)
        receipt = pointer.click()
        self.assertEqual(Failure.NO_GUEST_STATE, receipt.failure)
        self.assertFalse(receipt.acknowledged)
        self.assertEqual([], guest.commands)
        self.assertEqual(0, guest.presses)


class ReleaseObservationTests(unittest.TestCase):
    """A release is proven by a sample published after it, never by a stale zero."""

    def test_lost_but_applied_press_is_released(self):
        guest = FakeGuest()
        guest.apply_before_fail = True
        guest.reject_sequence = ['fail']
        pointer = make_pointer(guest)
        receipt = pointer.click()
        self.assertEqual(Failure.UNCERTAIN, receipt.failure)
        self.assertEqual('released', receipt.cleanup)
        self.assertEqual(1, guest.presses)
        self.assertEqual(0, guest.buttons)
        self.assertTrue(receipt.release['fresh_after_release'])

    def test_stale_zero_record_is_not_proof_of_release(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        guest.mouse(0, 0, 1)                  # the device holds the button
        self.assertEqual(0, oracle_for(guest).read()['buttons'])  # the record is stale
        guest.silent = True                   # and the diagnostic never runs again
        receipt = pointer.release_all()
        self.assertEqual(Failure.UNCERTAIN, receipt.failure)
        self.assertEqual('unresolved', receipt.cleanup)
        self.assertFalse(receipt.ok)
        self.assertIsNotNone(pointer.unresolved)

        guest.silent = False
        recovered = pointer.release_all()
        self.assertTrue(recovered.ok)
        self.assertEqual('released', recovered.cleanup)
        self.assertIsNone(pointer.unresolved)

    def test_delayed_release_is_confirmed_after_it_is_applied(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        guest.release_delay_ticks = 4
        receipt = pointer.click()
        self.assertTrue(receipt.ok)
        self.assertEqual('released', receipt.cleanup)
        self.assertEqual(0, guest.buttons)
        self.assertGreaterEqual(receipt.release['waited_ms'], 200)

    def test_cleanup_survives_an_earlier_rejection(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        guest.reject_sequence = ['ok', 'reject']   # press accepted, release rejected once
        receipt = pointer.click()
        self.assertEqual(Failure.REJECTED, receipt.failure)
        self.assertEqual('released', receipt.cleanup)
        self.assertIsNone(pointer.unresolved)
        self.assertEqual(0, guest.buttons)
        self.assertIn('release rejected', receipt.detail)

    def test_lagging_publish_does_not_report_an_undelivered_press(self):
        guest = FakeGuest()
        guest.sample_lag = 2
        pointer = make_pointer(guest)
        receipt = pointer.click()
        self.assertTrue(receipt.ok)
        self.assertTrue(receipt.delivered)
        self.assertEqual(1, guest.presses)
        self.assertEqual(0, guest.buttons)

    def test_silent_diagnostic_after_press_leaves_the_release_unresolved(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        guest.silent_after_press = True
        receipt = pointer.click()
        self.assertEqual(Failure.AMBIGUOUS, receipt.failure)
        self.assertEqual('unresolved', receipt.cleanup)
        self.assertFalse(receipt.ok)
        self.assertIsNotNone(pointer.unresolved)

        guest.silent = False
        self.assertTrue(pointer.release_all().ok)
        self.assertIsNone(pointer.unresolved)


class ReleaseCacheTests(unittest.TestCase):
    """A verified release also corrects the mask the transport would resend.

    Review case: the press is acknowledged, the release is applied by the driver
    while its reply is lost, and the cleanup release reply is lost as well. The
    fresh diagnostic sample proves the button is up, so the cached mask must
    follow the guest; otherwise the next relative move reasserts the button.
    """

    @staticmethod
    def _recovered(guest):
        pointer = make_pointer(guest)
        pointer.home()
        pointer.calibrate()
        guest.apply_before_fail = True
        guest.reject_sequence = ['ok', 'fail', 'fail']
        return pointer, pointer.click()

    def test_lost_release_reply_leaves_no_button_cached(self):
        guest = FakeGuest()
        pointer, receipt = self._recovered(guest)
        self.assertEqual(Failure.UNCERTAIN, receipt.failure)
        self.assertEqual('released', receipt.cleanup)
        self.assertEqual(0, guest.buttons)
        self.assertTrue(receipt.release['fresh_after_release'])
        self.assertEqual(0, receipt.release['buttons'])
        self.assertEqual(0, receipt.release['cached_mask'])
        self.assertEqual(0, pointer.transport.buttons)

    def test_movement_after_a_recovered_release_does_not_reassert_it(self):
        guest = FakeGuest()
        pointer, receipt = self._recovered(guest)
        self.assertEqual(0, pointer.transport.buttons)
        presses = guest.presses
        mark = len(guest.commands)
        moved = pointer.move_by(16, 16)
        self.assertTrue(moved.ok, moved.detail)
        masks = [c[3] for c in guest.commands[mark:] if c[0] == 'mouse']
        self.assertTrue(masks)               # ordinary movement really was sent
        self.assertFalse(any(masks))         # and never reasserted the button
        self.assertEqual(0, guest.buttons)
        self.assertEqual(presses, guest.presses)
        clicked = pointer.click()
        self.assertTrue(clicked.ok, clicked.detail)
        self.assertEqual(presses + 1, guest.presses)
        self.assertEqual(0, guest.buttons)
        self.assertEqual(0, clicked.release['cached_mask'])


class MenuCancellationTests(unittest.TestCase):
    """Cancellation and its evidence are separate; a late match is re-checked."""

    def test_highlight_lost_before_release_cancels_instead_of_selecting(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        answers = [True, False]
        receipt = pointer.menu_drag(
            (35, 42), (50, 79),
            verify=lambda frame: answers.pop(0) if answers else False)
        self.assertEqual(Failure.UNVERIFIED, receipt.failure)
        self.assertEqual('immediately_before_release', receipt.highlight_stage)
        self.assertFalse(receipt.highlight_verified)
        self.assertEqual('released', receipt.cleanup)
        self.assertTrue(receipt.cancel['attempted'])
        self.assertEqual(0, guest.buttons)
        self.assertFalse(receipt.ok)

    def test_cancel_not_acknowledged_is_not_reported_as_a_cancellation(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        guest.tap_fault = 'reject'
        receipt = pointer.menu_drag((35, 42), (50, 79), verify=lambda frame: False,
                                    hold_ms=100, max_hold_ms=200)
        self.assertEqual(Failure.UNVERIFIED, receipt.failure)
        self.assertTrue(receipt.cancel['attempted'])
        self.assertFalse(receipt.cancel['acknowledged'])
        self.assertNotIn('menu cancelled', (receipt.detail or '').lower())
        self.assertIn('not acknowledged', receipt.cancel['detail'])
        self.assertEqual(0, guest.buttons)
        self.assertEqual('released', receipt.cleanup)

    def test_cancellation_records_only_what_the_screen_showed(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        receipt = pointer.menu_drag((35, 42), (50, 79), verify=lambda frame: False,
                                    hold_ms=100, max_hold_ms=100)
        self.assertTrue(receipt.cancel['acknowledged'])
        self.assertFalse(receipt.cancel['screen_changed'])
        self.assertIn('unknown', receipt.cancel['detail'])
        self.assertIsNone(receipt.observed)


class TimeReceiptTests(unittest.TestCase):
    def test_click_receipt_matches_the_guest_clock(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        before = guest.clock
        receipt = pointer.click_at(200, 200)
        self.assertEqual(receipt.emulated_ms, guest.clock - before)

    def test_drag_receipt_matches_the_guest_clock(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        pointer.home()
        pointer.calibrate()
        before = guest.clock
        receipt = pointer.drag((80, 60), (200, 300), step_pixels=16)
        self.assertEqual(receipt.emulated_ms, guest.clock - before)

    def test_homing_and_calibration_report_their_own_time(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        before = guest.clock
        home = pointer.home()
        self.assertEqual(home['emulated_ms'], guest.clock - before)
        before = guest.clock
        calibration = pointer.calibrate()
        self.assertEqual(calibration.emulated_ms, guest.clock - before)

    def test_move_that_homes_charges_the_setup_to_the_receipt(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        before = guest.clock
        receipt = pointer.move_to(300, 200)
        self.assertEqual(receipt.emulated_ms, guest.clock - before)
        self.assertGreater(receipt.emulated_ms, 0)

    def test_transport_failure_marks_elapsed_time_uncertain(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        guest.advance_fail = True
        receipt = pointer.move_to(300, 200)
        self.assertIsNotNone(receipt.failure)
        self.assertTrue(receipt.time_uncertain)
        self.assertIn('partial', receipt.detail)


class OracleTests(unittest.TestCase):
    def test_signature_mismatch_is_rejected(self):
        guest = FakeGuest()
        oracle = oracle_for(guest)
        original = guest.memory

        def blank(address, length):
            return b'\x00' * length

        guest.memory = blank
        with self.assertRaises(PointerError):
            oracle.read()
        guest.memory = original
        self.assertEqual(guest.y, oracle.read()['y'])

    def test_invalid_button_mask_is_rejected(self):
        guest = FakeGuest()
        oracle = oracle_for(guest)
        original = guest.memory

        def bad(address, length):
            return MDIAG_LAYOUT.pack(MDIAG_SIGNATURE, 1, 1, 9, 0, 0, 0, 1, 0)

        guest.memory = bad
        with self.assertRaises(PointerError):
            oracle.read()
        guest.memory = original

    def test_missing_diagnostic_is_reported(self):
        guest = FakeGuest()
        guest.memory = lambda address, length: b'\x00' * length
        with self.assertRaises(PointerError):
            MemoryMouseOracle.discover(guest)

    def test_live_check_reports_tick_progress(self):
        guest = FakeGuest()
        oracle = oracle_for(guest)
        result = oracle.verify_live()
        self.assertGreater(result['ticks_delta'], 0)

    def test_live_check_handles_tick_rollover(self):
        guest = FakeGuest(ticks=65530)
        oracle = oracle_for(guest)
        result = oracle.verify_live(milliseconds=400)
        self.assertGreater(result['ticks_delta'], 0)
        self.assertLess(result['ticks_after'], result['ticks_before'])

    def test_receipt_serialises_without_dataclass_objects(self):
        guest = FakeGuest()
        pointer = make_pointer(guest)
        payload = pointer.move_to(150, 150).as_dict()
        self.assertEqual('move_to', payload['operation'])
        self.assertIsInstance(payload['target'], tuple)
        self.assertIsInstance(payload['guest'], dict)
        self.assertIn('cleanup', payload)
        self.assertIn('release', payload)
        self.assertIn('time_uncertain', payload)


if __name__ == '__main__':
    unittest.main()
