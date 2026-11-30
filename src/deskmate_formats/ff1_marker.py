"""Distinctive marker face for cross-application FF1 acceptance trials.

Every slot carries eight vertical bars whose heights spell the character code
in binary: a tall bar is a one, a short bar a zero, most significant bit on the
left.  A substituted glyph, a wrong slot mapping or a fallback face is therefore
visible in a screenshot without letter-shape guesswork, and two captures can be
compared bar by bar.  The advance is varied by code, and the gauge bar along the
baseline stops 20 units short of the advance, so the advance itself is visible
in a rendered run.  Two small groups add ink outside the advance and below the
baseline so clipping can be separated from advance width.

Coordinates follow the measured FF1 convention: Y increases downward from the
baseline, so cap height is negative.
"""
from dataclasses import replace

from .ff1 import CODE_COUNT, FIRST_CODE, Glyph, create_resource, outline_bounds
from .ff1_geometric import rectangle
from .font_resources import FontResourceError, GlyphOutline

BITS = 8
CELL_WIDTH = 50
CELL_PITCH = 70
FIRST_CELL_X = 40
TALL_HEIGHT = 700
SHORT_HEIGHT = 220
BASE_ADVANCE = 620
ADVANCE_STEPS = (0, 80, 160, 240)

OVERHANG_CODES = frozenset(code for code in range(FIRST_CODE, FIRST_CODE + CODE_COUNT)
                           if code & 0x0F == 0x0F)
DESCENDER_CODES = frozenset(code for code in range(FIRST_CODE, FIRST_CODE + CODE_COUNT)
                            if code & 0x07 == 0x03)
ASCENDER_CODES = frozenset(code for code in range(FIRST_CODE, FIRST_CODE + CODE_COUNT)
                           if code & 0x03 == 0x02)


def height_pattern(code):
    """Return the eight bar heights, most significant bit first."""
    if not 0 <= code <= 0xFF:
        raise FontResourceError('a marker code must be one byte')
    return tuple(TALL_HEIGHT if code & (1 << shift) else SHORT_HEIGHT
                 for shift in range(BITS - 1, -1, -1))


def bit_bars(code):
    """Return one filled bar per binary digit of the code."""
    contours = []
    for index, height in enumerate(height_pattern(code)):
        x = FIRST_CELL_X + index * CELL_PITCH
        contours.append(rectangle(x, -height, x + CELL_WIDTH, 0))
    return contours


def marker_glyphs():
    """Yield the 224 marker glyphs with their per-code metric variation."""
    for code in range(FIRST_CODE, FIRST_CODE + CODE_COUNT):
        advance = BASE_ADVANCE + ADVANCE_STEPS[code % len(ADVANCE_STEPS)]
        cap = 820 if code in ASCENDER_CODES else 760
        # Cap-height gauge on the left, and a baseline gauge that stops 20 units
        # short of the advance so the advance is visible in a rendered run.
        contours = [rectangle(8, -cap, 30, 0), rectangle(0, -44, advance - 20, 0)]
        contours.extend(bit_bars(code))
        if code in OVERHANG_CODES:
            # Deliberate ink past the advance, to separate clipping from advance.
            contours.append(rectangle(advance - 20, -140, advance + 140, -90))
        if code in DESCENDER_CODES:
            contours.append(rectangle(FIRST_CELL_X, 0, FIRST_CELL_X + 100, 120))
        yield Glyph(advance, GlyphOutline(outline_bounds(contours), tuple(contours), b''))


def marker_face(family='FR07 Marker', *, face_id=2, profile='base'):
    """Build a single-variant marker resource in the base or extended profile.

    ``profile='extended'`` changes only the two measured signature bytes, so a
    consumer's acceptance of the second observed outline profile can be tested
    without any commercial bytes.
    """
    if profile not in ('base', 'extended'):
        raise FontResourceError("profile must be 'base' or 'extended'")
    resource = create_resource(family, tuple(marker_glyphs()), face_id=face_id)
    if profile == 'extended':
        header, inner = bytearray(resource.header), bytearray(resource.inner_header)
        header[2], inner[2] = 1, 0
        resource = replace(resource, header=bytes(header), inner_header=bytes(inner))
    return resource
