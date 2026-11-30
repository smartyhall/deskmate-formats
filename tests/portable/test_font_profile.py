"""Check the marker face and the measured consumer-profile comparison."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
import unittest

from deskmate_formats import ff1, ff1_marker
from deskmate_formats.font_cli import main as font_cli_main
from deskmate_formats.font_profile import describe_container, compare_face
from deskmate_formats.font_resources import FontResourceError, parse_glyph_index


FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures/application-generated/fonts'
BASE_FIXTURE = FIXTURES / 'fr07-marker-base.ff1'
EXTENDED_FIXTURE = FIXTURES / 'fr07-marker-extended.ff1'


def resource_map(types=(b'FONT',), entries=10, data_size=64):
    """Build one synthetic big-endian resource map with the measured layout."""
    map_size = 38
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


def mutate_first_contour(data):
    """Replace the first contour opcode with the equal-length value 0xff."""
    entry = next(item for item in parse_glyph_index(data).entries if item.size > 14)
    damaged = bytearray(data)
    damaged[entry.offset + 14] = 0xFF
    return bytes(damaged)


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
        self.assertEqual(report['structural'], 'pass')
        self.assertEqual(report['measurements']['glyphs_with_ink_beyond_advance'], 14)
        self.assertEqual(report['measurements']['advance_min'], 620)
        self.assertEqual(report['native_acceptance'], 'unverified')

    def test_a_structural_pass_is_not_an_interoperability_claim(self):
        report = compare_face(self.data, 'draw-3.05')
        self.assertEqual(report['stages'], {
            'structural': 'pass',
            'registration': 'not-applicable',
            'native_loading': 'unmeasured',
            'glyph_rendering': 'unmeasured',
            'measured_interoperability': 'unmeasured',
        })
        self.assertIn('separate gates', ' '.join(report['limitations']))

    def test_express_publisher_requires_registration(self):
        report = compare_face(self.data, 'express-publisher-1.00')
        self.assertEqual(report['structural'], 'pass-with-unmeasured-preconditions')
        states = {item['check']: item['state'] for item in report['checks']}
        self.assertEqual(states['registration'], 'unknown')
        self.assertEqual(states['required_companion_fonts'], 'unknown')
        self.assertEqual(states['outer_signature'], 'pass')
        self.assertEqual(report['stages']['registration'], 'unmeasured')
        self.assertIn('slvefont.dat', ' '.join(report['restrictions']))

    def test_extended_profile_is_not_credited(self):
        extended = ff1.serialize_resource(ff1_marker.marker_face(profile='extended'))
        report = compare_face(extended, 'draw-3.05')
        self.assertEqual(report['structural'], 'pass-with-unmeasured-preconditions')
        states = {item['check']: item['state'] for item in report['checks']}
        self.assertEqual(states['base_profile'], 'unknown')
        self.assertEqual(report['profile'], 'extended')

    def test_incompatible_signature_and_range(self):
        damaged = bytearray(self.data)
        damaged[0] ^= 0xFF
        report = compare_face(bytes(damaged), 'draw-3.05')
        self.assertEqual(report['structural'], 'fail')
        states = {item['check']: item['state'] for item in report['checks']}
        self.assertEqual(states['outer_signature'], 'fail')
        shortened = ff1.serialize_resource(ff1.parse_resource(self.data))
        self.assertEqual(shortened, self.data)

    def test_first_publisher_container_is_refuted(self):
        report = compare_face(self.data, 'first-publisher-2.01')
        self.assertEqual(report['structural'], 'fail')
        self.assertEqual(report['checks'][0]['check'], 'fnt_resource_map')
        foreign = resource_map()
        self.assertEqual(describe_container(foreign)['container'], 'macintosh-resource-map')
        accepted = compare_face(foreign, 'first-publisher-2.01')
        self.assertEqual(accepted['structural'], 'pass')
        self.assertEqual(accepted['container']['types'], [{'type': 'FONT', 'resources': 10}])

    def test_unknown_container_and_target(self):
        self.assertEqual(describe_container(b'\x00' * 40)['container'], 'unknown')
        report = compare_face(b'\x00' * 40, 'draw-3.05')
        self.assertEqual(report['structural'], 'fail')
        with self.assertRaises(FontResourceError):
            compare_face(self.data, 'no-such-target')


class MalformedGlyphTests(unittest.TestCase):
    def setUp(self):
        if not BASE_FIXTURE.exists():
            self.skipTest('Git-only binary fixture')
        self.data = BASE_FIXTURE.read_bytes()

    def test_strict_parser_still_rejects_the_mutation(self):
        with self.assertRaisesRegex(FontResourceError, 'unknown FF1 opcode 0xff'):
            ff1.parse_resource(mutate_first_contour(self.data))

    def test_comparison_reports_the_malformed_glyph_payload(self):
        report = compare_face(mutate_first_contour(self.data), 'draw-3.05')
        self.assertEqual(report['structural'], 'fail')
        states = {item['check']: item['state'] for item in report['checks']}
        self.assertEqual(states['directory_extent'], 'pass')
        self.assertEqual(states['glyph_index'], 'pass')
        self.assertEqual(states['glyph_outlines'], 'fail')
        detail = next(item['detail'] for item in report['checks']
                      if item['check'] == 'glyph_outlines')
        self.assertIn('opcode', detail)
        self.assertEqual(report['stages']['structural'], 'fail')
        self.assertEqual(report['measurements']['variants'], 1)
        self.assertNotEqual(report['candidate_sha256'],
                            compare_face(self.data, 'draw-3.05')['candidate_sha256'])


class FontCliComparisonTests(unittest.TestCase):
    def setUp(self):
        if not BASE_FIXTURE.exists():
            self.skipTest('Git-only binary fixture')
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)

    def compare(self, data, target, name='candidate.bin'):
        path = Path(self.directory.name, name)
        path.write_bytes(data)
        stream = StringIO()
        with redirect_stdout(stream):
            status = font_cli_main(['compare', str(path), '--target', target])
        self.assertEqual(status, 0)
        return json.loads(stream.getvalue())

    def test_valid_ff1_candidate(self):
        report = self.compare(BASE_FIXTURE.read_bytes(), 'draw-3.05', 'FR07BASE.FF1')
        self.assertEqual(report['container']['container'], 'ff1')
        self.assertEqual(report['structural'], 'pass')
        self.assertEqual(report['stages']['registration'], 'not-applicable')
        self.assertEqual(report['stages']['native_loading'], 'unmeasured')

    def test_malformed_ff1_candidate_is_reported_not_rejected(self):
        report = self.compare(mutate_first_contour(BASE_FIXTURE.read_bytes()),
                              'draw-3.05', 'damaged.FF1')
        self.assertEqual(report['container']['container'], 'ff1')
        self.assertEqual(report['structural'], 'fail')
        states = {item['check']: item['state'] for item in report['checks']}
        self.assertEqual(states['glyph_outlines'], 'fail')

    def test_first_publisher_fnt_candidate(self):
        report = self.compare(resource_map(), 'first-publisher-2.01', 'MASTER.FNT')
        self.assertEqual(report['container']['container'], 'macintosh-resource-map')
        self.assertEqual(report['structural'], 'pass')
        self.assertEqual(report['stages']['registration'], 'not-applicable')

    def test_fnt_larger_than_the_ff1_snapshot_is_readable(self):
        report = self.compare(resource_map(data_size=160 * 1024),
                              'first-publisher-2.01', 'BIG.FNT')
        self.assertGreater(report['candidate_size'], 128 * 1024)
        self.assertEqual(report['structural'], 'pass')

    def test_incompatible_container_candidate(self):
        report = self.compare(b'\x00' * 40, 'draw-3.05', 'unknown.bin')
        self.assertEqual(report['container']['container'], 'unknown')
        self.assertEqual(report['structural'], 'fail')
        self.assertEqual(report['checks'][0]['check'], 'outer_signature')
        self.assertEqual(report['stages']['native_loading'], 'unmeasured')

    def test_ff1_candidate_against_the_fnt_target(self):
        report = self.compare(BASE_FIXTURE.read_bytes(), 'first-publisher-2.01', 'FR07BASE.FF1')
        self.assertEqual(report['structural'], 'fail')
        self.assertEqual(report['checks'][0]['check'], 'fnt_resource_map')

    def test_strict_commands_still_require_valid_ff1(self):
        path = Path(self.directory.name, 'damaged.FF1')
        path.write_bytes(mutate_first_contour(BASE_FIXTURE.read_bytes()))
        for command in ('inspect', 'validate'):
            with self.assertRaises(SystemExit) as caught:
                with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                    font_cli_main([command, str(path)])
            self.assertEqual(caught.exception.code, 2)


if __name__ == '__main__':
    unittest.main()
