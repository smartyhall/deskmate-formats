"""Exercise native Print Companion documents and malformed variants of measured structures."""
from pathlib import Path
from struct import pack_into
import unittest

from deskmate_formats import print_companion


FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures/application-generated/print-companion'


def read(name):
    return print_companion.parse_file(FIXTURES / name)


def raw(name):
    return (FIXTURES / name).read_bytes()


def fields(document):
    return {field.label: field for field in document.fields}


class NativeCardTest(unittest.TestCase):
    def test_description_face_and_two_pane_strings(self):
        card = read('W0414155.CRD')
        self.assertEqual((card.kind, card.size, card.description, card.face_name),
                         ('card', 242, 'LAB MOON', 'Cobb'))
        front, inside = fields(card)['front'], fields(card)['inside']
        self.assertEqual((front.offset, front.declared_length, front.text), (0xDA, 11, 'HELLO MOON'))
        self.assertEqual((inside.offset, inside.declared_length, inside.text), (0xE5, 13, 'FROM THE LAB'))
        self.assertEqual(card.graphics, None)
        self.assertFalse(card.unsupported)

    def test_one_variable_inside_text_moves_only_the_inside_length(self):
        card = read('p11-card-inside-longer.CRD')
        base = raw('W0414155.CRD')
        changed = raw('p11-card-inside-longer.CRD')
        self.assertEqual(card.size, 247)
        self.assertEqual(changed[:0xD8], base[:0xD8])
        self.assertEqual(int.from_bytes(changed[0xD8:0xDA], 'little'), 18)
        self.assertEqual([f.text for f in card.fields], ['HELLO MOON', 'FROM THE LAB PLUS'])
        self.assertEqual(changed[0xDA:], b'HELLO MOON\x00FROM THE LAB PLUS\x00')

    def test_one_variable_front_text_moves_only_the_front_length(self):
        card = read('p12-card-front-longer.CRD')
        base = raw('W0414155.CRD')
        changed = raw('p12-card-front-longer.CRD')
        self.assertEqual(card.size, 246)
        self.assertEqual(changed[:0x6B], base[:0x6B])
        self.assertEqual(int.from_bytes(changed[0x6B:0x6D], 'little'), 15)
        self.assertEqual(changed[0x6D:0xDA], base[0x6D:0xDA])
        self.assertEqual([f.text for f in card.fields], ['HELLO MOOBEAMN', 'FROM THE LAB'])

    def test_rejects_card_length_padding_and_style_disagreement(self):
        original = raw('W0414155.CRD')
        for offset, value in ((0x6B, 12), (0xD8, 14), (0x6D, 1), (0x84 + 0x14, ord('D'))):
            malformed = bytearray(original)
            if offset in (0x6B, 0xD8):
                pack_into('<H', malformed, offset, value)
            else:
                malformed[offset] = value
            with self.subTest(offset=offset), self.assertRaises(print_companion.PrintCompanionFormatError):
                print_companion.parse_bytes(malformed, 'card')
        for limit in (0x17, 0x6B, 0xD9, len(original) - 1):
            with self.subTest(limit=limit), self.assertRaises(print_companion.PrintCompanionFormatError):
                print_companion.parse_bytes(original[:limit], 'card')


class NativeNoticeTest(unittest.TestCase):
    def test_plain_notice_body_has_no_length_word(self):
        notice = read('W0414325.NOT')
        body, = notice.fields
        self.assertEqual((notice.description, notice.face_name, body.offset, body.declared_length),
                         ('MOON LAB NOTICE', 'Cobb', 0x6B, 20))
        self.assertEqual(body.text, 'MOON LAB\nOPEN TODAY')
        self.assertEqual(body.raw, b'MOON LAB\rOPEN TODAY')
        self.assertEqual(notice.graphics, None)

    def test_illustrated_notice_declares_its_graphics_span(self):
        notice = read('W0415039.NOT')
        body, = notice.fields
        self.assertEqual((notice.description, notice.size), ('MOON LINE NOTICE', 239))
        self.assertEqual(len(notice.graphics), 0x70)
        self.assertEqual(body.offset, 0x6B + 0x70)
        self.assertEqual(body.text, 'MOON LAB\nOPEN TODAY')
        self.assertTrue(notice.unsupported)

    def test_third_line_appends_without_any_length_change(self):
        notice = read('p16-notice-third-line.NOT')
        base = raw('W0414325.NOT')
        changed = raw('p16-notice-third-line.NOT')
        body, = notice.fields
        self.assertEqual((notice.size, body.offset, body.declared_length), (141, 0x6B, 34))
        self.assertEqual(changed[:len(base) - 1], base[:-1])
        self.assertEqual(changed[len(base) - 1:], b'\rBRING HELMETS\x00')
        self.assertEqual(body.text, 'MOON LAB\nOPEN TODAY\nBRING HELMETS')

    def test_rejects_notice_span_control_bytes_and_truncation(self):
        # The illustrated span is 112 bytes; a smaller nonzero value is not a
        # measured form and is refused rather than silently shifting the body.
        illustrated = raw('W0415039.NOT')
        malformed = bytearray(illustrated)
        pack_into('<H', malformed, 0x67, 0xFFF0)
        with self.assertRaises(print_companion.PrintCompanionFormatError):
            print_companion.parse_bytes(malformed, 'notice')
        plain = bytearray(raw('W0414325.NOT'))
        plain[0x6B] = 0x07
        with self.assertRaises(print_companion.PrintCompanionFormatError):
            print_companion.parse_bytes(plain, 'notice')
        with self.assertRaises(print_companion.PrintCompanionFormatError):
            print_companion.parse_bytes(raw('W0414325.NOT')[:-1], 'notice')
        with self.assertRaises(print_companion.PrintCompanionFormatError):
            print_companion.parse_bytes(raw('p16-notice-third-line.NOT') + b'\x00', 'notice')


class ReaderRejectionTest(unittest.TestCase):
    def test_undercounted_graphics_span_is_refused(self):
        original = raw('W0414325.NOT')
        for span in (1, 3, 5, print_companion.NOTICE_MIN_GRAPHICS - 1):
            malformed = bytearray(original)
            pack_into('<H', malformed, 0x67, span)
            with self.subTest(span=span), self.assertRaises(print_companion.PrintCompanionFormatError):
                print_companion.parse_bytes(malformed, 'notice')

    def test_carriage_return_is_only_valid_in_the_notice_body(self):
        for name, kind, offset in (('W0414155.CRD', 'card', 0xDA + 5),
                                   ('W0414444.PER', 'letter', 0x76 + 3),
                                   ('W0414359.NTG', 'tag', 0x31 + 1)):
            malformed = bytearray(raw(name))
            malformed[offset] = 0x0D
            with self.subTest(name=name), self.assertRaises(print_companion.PrintCompanionFormatError):
                print_companion.parse_bytes(malformed, kind)
        body, = read('p16-notice-third-line.NOT').fields
        self.assertEqual(body.text, 'MOON LAB\nOPEN TODAY\nBRING HELMETS')


class NativeLetterTest(unittest.TestCase):
    def test_four_counted_strings(self):
        letter = read('W0414444.PER')
        self.assertEqual((letter.kind, letter.size, letter.face_name), ('letter', 188, 'Cobb'))
        self.assertEqual([(f.label, f.offset, f.declared_length) for f in letter.fields],
                         [('date', 0x76, 17), ('salutation', 0x87, 15),
                          ('body', 0x96, 25), ('closing', 0xAF, 11)])
        self.assertEqual(letter.fields[1].text, 'Dear Moon Lab,')
        self.assertEqual(letter.unsupported, ('trailing zero bytes after the closing',))

    def test_rejects_letter_length_guard_and_truncation(self):
        original = raw('W0414444.PER')
        for offset, value in ((0x6A, 18), (0x70, 0), (0x72, 2)):
            malformed = bytearray(original)
            pack_into('<H', malformed, offset, value)
            with self.subTest(offset=offset), self.assertRaises(print_companion.PrintCompanionFormatError):
                print_companion.parse_bytes(malformed, 'letter')
        for limit in (0x76, 0x87, len(original) - 3):
            with self.subTest(limit=limit), self.assertRaises(print_companion.PrintCompanionFormatError):
                print_companion.parse_bytes(original[:limit], 'letter')


class NativeTagTest(unittest.TestCase):
    def test_tag_exposes_only_the_demonstrated_fields(self):
        tag = read('W0414359.NTG')
        self.assertEqual((tag.kind, tag.size, tag.description, tag.face_name),
                         ('tag', 205, 'MOON LAB TAG', 'Dixon'))
        self.assertEqual(tag.fields, ())
        self.assertEqual(tag.unsupported, ('name-tag body text representation not demonstrated',))

    def test_rejects_tag_gap_and_truncation(self):
        original = raw('W0414359.NTG')
        malformed = bytearray(original)
        malformed[0x38] = 1
        with self.assertRaises(print_companion.PrintCompanionFormatError):
            print_companion.parse_bytes(malformed, 'tag')
        with self.assertRaises(print_companion.PrintCompanionFormatError):
            print_companion.parse_bytes(original[:0x3F], 'tag')


class ProfileSelectionTest(unittest.TestCase):
    def test_unknown_kind_and_extension_are_refused(self):
        with self.assertRaises(print_companion.PrintCompanionFormatError):
            print_companion.parse_bytes(raw('W0414155.CRD'), 'cardx')
        with self.assertRaises(print_companion.PrintCompanionFormatError):
            print_companion.parse_file(FIXTURES / 'LABLINE.FIG')

    def test_description_padding_and_size_bound(self):
        malformed = bytearray(raw('W0414155.CRD'))
        malformed[0x14] = 1
        with self.assertRaises(print_companion.PrintCompanionFormatError):
            print_companion.parse_bytes(malformed, 'card')
        with self.assertRaises(print_companion.PrintCompanionFormatError):
            print_companion.parse_bytes(b'', 'card')
        with self.assertRaises(print_companion.PrintCompanionFormatError):
            print_companion.parse_bytes(b'\x00' * (print_companion.MAX_BYTES + 1), 'card')
