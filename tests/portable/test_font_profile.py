"""Check the marker face and the measured consumer-profile comparison."""
from struct import pack
import unittest

from deskmate_formats import ff1, ff1_marker
from deskmate_formats.font_profile import describe_container, compare_face
from deskmate_formats.font_resources import FontResourceError


def resource_map(types=(b'FONT',), entries=10):
    """Build one synthetic big-endian resource map with the measured layout."""
    data_size, map_size = 64, 38
    map_at = 256 + data_size
    header = pack('>IIII', 256, map_at, data_size, map_size)
    type_list = pack('>H', len(types) - 1)
    for index, name in enumerate(types):
        type_list += pack('>4sHH', name, entries - 1, 2 + 8 * len(types) + 12 * index)
    body = bytes(256 + data_size - len(header))
    head = bytes(24) + pack('>HH', 28, map_size)
    mapping = head + type_list
    assert len(mapping) <= map_size
    return header + body + mapping.ljust(map_size, b'\0')


class MarkerFaceTests(unittest.TestCase):
    def setUp(self):
        self.model = ff1_marker.marker_face()
        self.data = ff1.serialize_resource(self.model)

    def test_roundtrip_and_identity(self):
        self.assertEqual(ff1.serialize_resource(ff1.parse_resource(self.data)), self.data)
        self.assertEqual(self.model.family, 'FR07 Marker')
        self.assertEqual(len(self.model.glyphs), 224)
        self.assertEqual({glyph.advance for glyph in self.model.glyphs}, {620, 700, 780, 860})

    def test_overhang_and_descender_groups(self):
        overhang = [glyph for code, glyph in enumerate(self.model.glyphs, 32)
                    if code in ff1_marker.OVERHANG_CODES]
        self.assertEqual(len(overhang), 14)
        for glyph in overhang:
            self.assertGreater(glyph.outline.bounds[2], glyph.advance)
        descender = [glyph for code, glyph in enumerate(self.model.glyphs, 32)
                     if code in ff1_marker.DESCENDER_CODES]
        self.assertTrue(descender)
        for glyph in descender:
            self.assertGreater(glyph.outline.bounds[3], 0)

    def test_bit_patterns_identify_every_slot(self):
        patterns = {code: ff1_marker.height_pattern(code) for code in range(256)}
        self.assertEqual(len(set(patterns.values())), 256)
        self.assertEqual(patterns[0x41], (220, 700, 220, 220, 220, 220, 220, 700))
        self.assertEqual(len(ff1_marker.bit_bars(0x41)), 8)
        with self.assertRaises(FontResourceError):
            ff1_marker.height_pattern(256)

    def test_extended_profile_changes_only_signatures(self):
        extended = ff1.serialize_resource(ff1_marker.marker_face(profile='extended'))
        self.assertEqual(extended[:5], b'\xbd\x7a\x01\x01\x01')
        self.assertEqual(extended[0x42 + 46 + 4:0x42 + 46 + 8], b'\x1e\xf3\x00\x01')
        self.assertEqual(extended[5:0x42], self.data[5:0x42])
        self.assertNotEqual(ff1.parse_resource(extended), self.model)
        with self.assertRaises(FontResourceError):
            ff1_marker.marker_face(profile='dialect')


class ProfileComparisonTests(unittest.TestCase):
    def setUp(self):
        self.data = ff1.serialize_resource(ff1_marker.marker_face())

    def test_draw_accepts_the_generated_base_profile(self):
        report = compare_face(self.data, 'draw-3.05')
        self.assertEqual(report['container']['container'], 'ff1')
        self.assertEqual(report['verdict'], 'compatible')
        self.assertEqual(report['measurements']['glyphs_with_ink_beyond_advance'], 14)
        self.assertEqual(report['measurements']['advance_min'], 620)
        self.assertEqual(report['native_acceptance'], 'unverified')

    def test_express_publisher_requires_registration(self):
        report = compare_face(self.data, 'express-publisher-1.00')
        self.assertEqual(report['verdict'], 'requires-native-verification')
        states = {item['check']: item['state'] for item in report['checks']}
        self.assertEqual(states['registration'], 'unknown')
        self.assertEqual(states['required_companion_fonts'], 'unknown')
        self.assertEqual(states['outer_signature'], 'pass')
        self.assertIn('slvefont.dat', ' '.join(report['restrictions']))

    def test_extended_profile_is_not_credited(self):
        extended = ff1.serialize_resource(ff1_marker.marker_face(profile='extended'))
        report = compare_face(extended, 'draw-3.05')
        self.assertEqual(report['verdict'], 'requires-native-verification')
        states = {item['check']: item['state'] for item in report['checks']}
        self.assertEqual(states['base_profile'], 'unknown')
        self.assertEqual(report['profile'], 'extended')

    def test_incompatible_signature_and_range(self):
        damaged = bytearray(self.data)
        damaged[0] ^= 0xFF
        report = compare_face(bytes(damaged), 'draw-3.05')
        self.assertEqual(report['verdict'], 'incompatible')
        states = {item['check']: item['state'] for item in report['checks']}
        self.assertEqual(states['outer_signature'], 'fail')
        shortened = ff1.serialize_resource(ff1.parse_resource(self.data))
        self.assertEqual(shortened, self.data)

    def test_first_publisher_container_is_refuted(self):
        report = compare_face(self.data, 'first-publisher-2.01')
        self.assertEqual(report['verdict'], 'incompatible')
        self.assertEqual(report['checks'][0]['check'], 'fnt_resource_map')
        foreign = resource_map()
        self.assertEqual(describe_container(foreign)['container'], 'macintosh-resource-map')
        accepted = compare_face(foreign, 'first-publisher-2.01')
        self.assertEqual(accepted['verdict'], 'compatible')
        self.assertEqual(accepted['container']['types'], [{'type': 'FONT', 'resources': 10}])

    def test_unknown_container_and_target(self):
        self.assertEqual(describe_container(b'\x00' * 40)['container'], 'unknown')
        report = compare_face(b'\x00' * 40, 'draw-3.05')
        self.assertEqual(report['verdict'], 'incompatible')
        with self.assertRaises(FontResourceError):
            compare_face(self.data, 'no-such-target')
