"""Measured multicontact Address Book transitions, invariants and refusals.

Every expected file is an actual native specimen from the 2026-11-29 campaign;
the writer reproduces them from their pinned parents without loading them.
"""
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from deskmate_formats.addressbook.multicontact import (
    Book, NATIVE_TESTED_MAX_CONTACTS, STRUCTURAL_MAX_CONTACTS,
    append_contact, delete_contact, update_field)
from deskmate_formats.addressbook.personal import Contact, parse_bytes
from deskmate_formats.addressbook.writer import write_new
from deskmate_formats.database import DatabaseError

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / 'tests/fixtures/application-generated/addressbook'
EXPECTED = {
    'm1-third-contact-20261129.adr':
        '743019344fbdb8e32017f73037232b09f13ba053a95939be2d8c5178a8cb3d75',
    'm2-tie-earlier-first-name-20261129.adr':
        'c54294bf8100de993acb259583169db003016e4cc726a539638d7fa0e0d4df72',
    'm3-tie-later-first-name-20261129.adr':
        'f8357848e16d899e6c61698ba0b4bf7132ca03de9deefc85dd6bbc3b3bf8bb82',
    'm4-same-length-first-name-20261129.adr':
        '136435e06443353a9cdbde70e0c3cfacb5a9a8fd1a63b560d4fc9a025e040628',
    'm5-city-growth-middle-row-20261129.adr':
        'cb46ba8e763b94f40c72582bd010a51c415981c5ff8527ff1fecd8dca0a1870f',
    'm6-phone-growth-last-row-20261129.adr':
        '2abb2bc542f21c626c3abad2f915bb51ff52269c87c1389f37a38896bb1ca16c',
    'm7-phone-same-length-20261129.adr':
        '82b55d6fb6be2337739399ea8d9baf6742acbb0fe1d87dc1b3a717a82a30867f',
    'm8-delete-contact-20261129.adr':
        'e82d2e67f52f1d95157057d99e205545db766e40987d62bbc3657fcca14c755a',
    'm9-insert-after-delete-20261129.adr':
        '536a3c1eb8a662277b09721f2933c1808fb2ad1b72fffb8b9d38fc878614cc87',
}
CHAIN = (
    ('m1-third-contact-20261129.adr', 'append', Contact('MIKE', 'BRAVO', work_phone='555-0111')),
    ('m2-tie-earlier-first-name-20261129.adr', 'append', Contact('ANNA', 'BRAVO', work_phone='555-0122')),
    ('m3-tie-later-first-name-20261129.adr', 'append', Contact('ZOE', 'BRAVO', work_phone='555-0133')),
    ('m4-same-length-first-name-20261129.adr', 'update', (1, 'first_name', 'ANNE')),
    ('m5-city-growth-middle-row-20261129.adr', 'update', (1, 'city', 'METRO')),
    ('m6-phone-growth-last-row-20261129.adr', 'update', (1, 'work_phone', '555-09998')),
    ('m7-phone-same-length-20261129.adr', 'update', (1, 'work_phone', '555-08888')),
    ('m8-delete-contact-20261129.adr', 'delete', 2),
    ('m9-insert-after-delete-20261129.adr', 'append', Contact('KILO', 'DELTA', work_phone='555-0144')),
)
TWO_CONTACT = 'c37c62bf2fb16963f910c4d4c80e395d3a42305b55e954435d30ca0f9d3cdf40'


def fixture(name):
    return (FIXTURES / name).read_bytes()


def apply(source, operation, argument):
    if operation == 'append':
        return append_contact(source, argument, experimental=True)
    if operation == 'update':
        return update_field(source, *argument, experimental=True)
    return delete_contact(source, argument, experimental=True)


class MeasuredChainTests(unittest.TestCase):
    def test_chain_reproduces_every_native_specimen_exactly(self):
        source = fixture('native-two-contact-20261117.adr')
        self.assertEqual(sha256(source).hexdigest(), TWO_CONTACT)
        for name, operation, argument in CHAIN:
            with self.subTest(name=name):
                source = apply(source, operation, argument)
                self.assertEqual(sha256(fixture(name)).hexdigest(), EXPECTED[name])
                self.assertEqual(source, fixture(name))

    def test_appended_row_is_physical_tail_with_sorted_index(self):
        book = Book(fixture('m1-third-contact-20261129.adr'))
        self.assertEqual([row.ordinal for row in book.rows], [16, 17, 18])
        self.assertEqual([(row.offset, row.ordinal) for row in book.ordered],
                         [(61, 17), (117, 18), (0, 16)])
        self.assertEqual(book.count, 3)
        self.assertEqual(book.raw[0x431:0x436], b'00003')
        self.assertEqual(book.raw[0x43B:0x440], b'00019')
        self.assertEqual(book.current, 2)
        self.assertEqual([c.known_fields for c in parse_bytes(book.raw).contacts],
                         [dict(first_name='ZULU', last_name='ALPHA', city='', work_phone='555-0100'),
                          dict(first_name='MIKE', last_name='BRAVO', city='', work_phone='555-0111'),
                          dict(first_name='TEST', last_name='USER A', city='', work_phone='202-555-0142')])

    def test_first_name_ties_sort_both_ways_around_the_existing_tie(self):
        earlier = Book(fixture('m2-tie-earlier-first-name-20261129.adr'))
        later = Book(fixture('m3-tie-later-first-name-20261129.adr'))
        self.assertEqual([row.key() for row in earlier.ordered],
                         [(b'ALPHA', b'ZULU'), (b'BRAVO', b'ANNA'),
                          (b'BRAVO', b'MIKE'), (b'USER A', b'TEST')])
        self.assertEqual([row.key() for row in later.ordered],
                         [(b'ALPHA', b'ZULU'), (b'BRAVO', b'ANNA'),
                          (b'BRAVO', b'MIKE'), (b'BRAVO', b'ZOE'), (b'USER A', b'TEST')])

    def test_same_length_edits_change_only_the_edited_field(self):
        before = fixture('m3-tie-later-first-name-20261129.adr')
        after = fixture('m4-same-length-first-name-20261129.adr')
        changed = [n for n, (a, b) in enumerate(zip(before, after)) if a != b]
        # One renamed character (ANNA -> ANNE) plus the CONFIG current-record digit.
        self.assertEqual(changed, [0x10B3, 0x200B])
        self.assertEqual(before[0x1428:0x1446], after[0x1428:0x1446])
        self.assertEqual(before[0x431:0x440], after[0x431:0x440])
        phone_before = fixture('m6-phone-growth-last-row-20261129.adr')
        phone_after = fixture('m7-phone-same-length-20261129.adr')
        changed = [n for n, (a, b) in enumerate(zip(phone_before, phone_after)) if a != b]
        self.assertEqual(changed, [0x1101, 0x1102, 0x1103])
        self.assertEqual(phone_before[0x1428:0x1464], phone_after[0x1428:0x1464])
        self.assertEqual(len(phone_before), len(phone_after))

    def test_middle_row_growth_moves_the_row_and_renumbers_ordinals(self):
        before = Book(fixture('m4-same-length-first-name-20261129.adr'))
        after = Book(fixture('m5-city-growth-middle-row-20261129.adr'))
        self.assertEqual([(row.offset, row.ordinal) for row in before.rows],
                         [(0, 16), (61, 17), (117, 18), (173, 19), (229, 20)])
        self.assertEqual([(row.offset, row.ordinal) for row in after.rows],
                         [(0, 16), (61, 17), (117, 18), (173, 19), (228, 20)])
        self.assertEqual((after.count, after.raw[0x431:0x436], after.raw[0x43B:0x440]),
                         (5, b'00005', b'00021'))
        self.assertEqual(after.current, before.current)
        moved = after.ordered[1]
        self.assertEqual((moved.offset, moved.ordinal, moved.fields[4]), (228, 20, b'METRO'))

    def test_last_row_growth_stays_in_place(self):
        before = Book(fixture('m5-city-growth-middle-row-20261129.adr'))
        after = Book(fixture('m6-phone-growth-last-row-20261129.adr'))
        self.assertEqual([row.ordinal for row in before.rows], [row.ordinal for row in after.rows])
        self.assertEqual([row.offset for row in before.rows], [row.offset for row in after.rows])
        self.assertEqual(len(after.rows[-1].tobytes()), len(before.rows[-1].tobytes()) + 1)

    def test_deletion_compacts_and_decrements_both_counters(self):
        before = fixture('m7-phone-same-length-20261129.adr')
        deleted = fixture('m8-delete-contact-20261129.adr')
        after = Book(deleted)
        self.assertEqual(len(after.rows), 4)
        self.assertEqual(after.raw[0x431:0x436], b'00004')
        self.assertEqual(after.raw[0x43B:0x440], b'00020')
        self.assertEqual([row.ordinal for row in after.rows], [16, 17, 18, 19])
        self.assertEqual([row.offset for row in after.rows], [0, 61, 117, 172])
        self.assertNotIn(b'MIKE', after.raw)
        self.assertEqual(after.current, 3)
        changed = [n for n, (a, b) in enumerate(zip(before, deleted)) if a != b]
        self.assertEqual(min(changed), 0x435)
        self.assertEqual(deleted[0x1000:0x1075], before[0x1000:0x1075])  # rows before the deleted one
        self.assertEqual(deleted[0x1075:0x1075 + 6], b'\x80\x12\x01ZOE')  # ZOE compacted in
        self.assertEqual(deleted[0x10EA], 3)  # page marker
        self.assertEqual(deleted[0x10EB:0x1400], bytes(0x1400 - 0x10EB))  # zeroed tail

    def test_insert_after_deletion_appends_and_reuses_no_hole(self):
        after = Book(fixture('m9-insert-after-delete-20261129.adr'))
        self.assertEqual([(row.offset, row.ordinal) for row in after.rows],
                         [(0, 16), (61, 17), (117, 18), (172, 19), (234, 20)])
        self.assertEqual((after.raw[0x431:0x436], after.raw[0x43B:0x440]), (b'00005', b'00021'))
        self.assertEqual(after.current, 4)
        self.assertEqual(after.ordered[3].fields[1], b'KILO')


class BoundedRefusalTests(unittest.TestCase):
    def setUp(self):
        self.source = fixture('native-two-contact-20261117.adr')

    def test_multicontact_operations_require_explicit_opt_in(self):
        for value in (False, None, 1, 'yes'):
            with self.assertRaises(DatabaseError):
                append_contact(self.source, Contact('KILO', 'DELTA'), experimental=value)
            with self.assertRaises(DatabaseError):
                update_field(self.source, 0, 'city', 'METRO', experimental=value)
            with self.assertRaises(DatabaseError):
                delete_contact(self.source, 0, experimental=value)

    def test_unmeasured_names_and_encodings_are_refused(self):
        for contact in (Contact('Kilo', 'DELTA'), Contact('KILO', 'Delta')):
            with self.assertRaises(DatabaseError):
                append_contact(self.source, contact, experimental=True)
        for value in ('Caf\u00e9', 'M\u00fcller', 'A\tB'):
            with self.assertRaises(DatabaseError):
                update_field(self.source, 0, 'city', value, experimental=True)
        with self.assertRaises(DatabaseError):
            update_field(self.source, 0, 'city', 'X' * 21, experimental=True)
        with self.assertRaises(DatabaseError):
            update_field(self.source, 0, 'first_name', 'Y' * 19, experimental=True)
        with self.assertRaises(DatabaseError):
            update_field(self.source, 0, 'city', 5, experimental=True)

    def test_only_verified_fields_and_positions_are_accepted(self):
        for field in ('title', 'address', 'home_phone', 'birthday', 'notes'):
            with self.assertRaises(DatabaseError):
                update_field(self.source, 0, field, 'X', experimental=True)
        for position in (-1, 2, 99, '1', 1.0):
            with self.assertRaises(DatabaseError):
                update_field(self.source, position, 'city', 'METRO', experimental=True)
            with self.assertRaises(DatabaseError):
                delete_contact(self.source, position, experimental=True)

    def test_unqualified_source_profiles_are_refused(self):
        cases = {}
        tampered = bytearray(self.source); tampered[0x431:0x436] = b'00003'
        cases['count'] = bytes(tampered)
        tampered = bytearray(self.source); tampered[0x43B:0x440] = b'00019'
        cases['next'] = bytes(tampered)
        tampered = bytearray(self.source); tampered[0x142C] ^= 0x01
        cases['entry'] = bytes(tampered)
        tampered = bytearray(self.source); tampered[0x200B:0x200C] = b'3'
        cases['current'] = bytes(tampered)
        tampered = bytearray(self.source); tampered[0x1002] = 0x82
        cases['ordinal'] = bytes(tampered)
        for name, source in cases.items():
            with self.subTest(name=name), self.assertRaises(DatabaseError):
                append_contact(source, Contact('KILO', 'DELTA'), experimental=True)
        with self.assertRaises(DatabaseError):
            append_contact(fixture('302-native-added.adr'), Contact('KILO', 'DELTA'),
                           experimental=True)
        with self.assertRaises(DatabaseError):
            append_contact(self.source[:10240 - 1], Contact('KILO', 'DELTA'), experimental=True)

    def test_duplicate_full_name_and_empty_book_have_no_measured_target(self):
        renamed = apply(self.source, 'append', Contact('MIKE', 'BRAVO'))
        target = renamed.index(b'BRAVO')
        duplicated = bytearray(renamed)
        duplicated[target:target + 5] = b'ALPHA'  # duplicate (ALPHA, ZULU) key
        with self.assertRaises(DatabaseError):
            append_contact(bytes(duplicated), Contact('KILO', 'DELTA'), experimental=True)
        one = fixture('a01-historical-match-tool-generated.adr')
        with self.assertRaises(DatabaseError):
            delete_contact(one, 0, experimental=True)

    def test_measured_name_domain_is_enforced_on_destination_values(self):
        for value in ('MIKE2', "O'NEIL", 'MIKE-', 'M1KE', 'M@KE', '', '   '):
            with self.subTest(value=value), self.assertRaises(DatabaseError):
                update_field(self.source, 1, 'first_name', value, experimental=True)
        for value in ('MIKE2', "O'NEIL", 'MIKE-', 'M1KE', 'M@KE', '   '):
            with self.subTest(value=value), self.assertRaises(DatabaseError):
                append_contact(self.source, Contact(value, 'DELTA'), experimental=True)
        with self.assertRaises(ValueError):
            # The verified Contact type already refuses a blank name.
            append_contact(self.source, Contact('', 'DELTA'), experimental=True)
        for value in ('MIKE', 'MARCUS', 'MARY ANN'):
            with self.subTest(value=value):
                # Upper-case A-Z and spaces are the measured domain and are accepted
                # whenever length and index position stay qualified.
                result = update_field(self.source, 1, 'first_name', value, experimental=True)
                self.assertEqual(Book(result).ordered[1].fields[1], value.encode('ascii'))

    def test_measured_name_domain_is_enforced_on_source_rows(self):
        for offset, byte in ((0x1005, ord('1')), (0x1005, ord('a')), (0x1005, ord('.'))):
            with self.subTest(byte=byte):
                tampered = bytearray(self.source)
                tampered[offset] = byte
                with self.assertRaises(DatabaseError) as caught:
                    Book(bytes(tampered))
                self.assertEqual(caught.exception.code, 'unsupported_collation')
        spaced = bytearray(self.source)
        spaced[0x1005] = 0x20  # 'TE T' stays inside the measured A-Z/space domain
        self.assertEqual(Book(bytes(spaced)).count, 2)

    def test_shrinking_a_field_is_refused(self):
        grown_city = fixture('m5-city-growth-middle-row-20261129.adr')
        with self.assertRaises(DatabaseError) as caught:
            update_field(grown_city, 1, 'city', 'MET', experimental=True)
        self.assertEqual(caught.exception.code, 'unsupported_shrink')
        grown_phone = fixture('m6-phone-growth-last-row-20261129.adr')
        with self.assertRaises(DatabaseError) as caught:
            update_field(grown_phone, 1, 'work_phone', '555-0999', experimental=True)
        self.assertEqual(caught.exception.code, 'unsupported_shrink')
        with self.assertRaises(DatabaseError) as caught:
            update_field(grown_phone, 1, 'work_phone', '', experimental=True)
        self.assertEqual(caught.exception.code, 'unsupported_shrink')

    def test_rename_that_reorders_the_index_is_refused(self):
        five = fixture('m3-tie-later-first-name-20261129.adr')
        with self.assertRaises(DatabaseError) as caught:
            update_field(five, 1, 'last_name', 'ALPHA', experimental=True)
        self.assertEqual(caught.exception.code, 'unsupported_collation')
        three = fixture('m1-third-contact-20261129.adr')
        with self.assertRaises(DatabaseError) as caught:
            update_field(three, 2, 'last_name', 'AARDVARK', experimental=True)
        self.assertEqual(caught.exception.code, 'unsupported_collation')

    def test_update_preserves_unrelated_contacts_and_display_positions(self):
        before = Book(fixture('m3-tie-later-first-name-20261129.adr'))
        result = update_field(fixture('m3-tie-later-first-name-20261129.adr'),
                              3, 'work_phone', '555-0144', experimental=True)
        after = Book(result)
        self.assertEqual([row.fields for row in after.ordered],
                         [row.fields if row is not before.ordered[3]
                          else before.ordered[3].fields[:8] + (b'555-0144',) + before.ordered[3].fields[9:]
                          for row in before.ordered])
        for untouched in (0, 1, 2, 4):
            self.assertEqual(after.ordered[untouched].fields,
                             before.ordered[untouched].fields)
        self.assertEqual(after.current, 4)
        self.assertEqual([row.ordinal for row in after.rows],
                         [row.ordinal for row in before.rows])

    def test_structural_limit_is_distinct_from_the_native_tested_maximum(self):
        self.assertEqual(NATIVE_TESTED_MAX_CONTACTS, 5)
        self.assertEqual(STRUCTURAL_MAX_CONTACTS, 9)
        self.assertEqual(Book(fixture('m9-insert-after-delete-20261129.adr')).count, 5)

    def test_capacity_and_current_digit_bounds_are_enforced(self):
        source = self.source
        for first in ('BRAVO', 'CHARLIE', 'DELTA', 'ECHO', 'FOXTROT', 'GOLF', 'HOTEL'):
            source = append_contact(source, Contact(first, first), experimental=True) \
                if len(Book(source).rows) < 9 else source
        book = Book(source)
        self.assertEqual(book.count, 9)
        with self.assertRaises(DatabaseError):
            append_contact(source, Contact('INDIA', 'INDIA'), experimental=True)

    def test_sources_are_immutable_and_publication_never_overwrites(self):
        source = bytearray(self.source)
        result = append_contact(bytes(source), Contact('KILO', 'DELTA'), experimental=True)
        self.assertEqual(bytes(source), self.source)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'out.adr'
            write_new(path, result)
            self.assertEqual(path.read_bytes(), result)
            with self.assertRaises(FileExistsError):
                write_new(path, result)


if __name__ == '__main__':
    unittest.main()
