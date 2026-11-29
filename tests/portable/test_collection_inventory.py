# SPDX-FileCopyrightText: 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import json
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.archive.collection_inventory import inventory, inventory_file, extract_sample
from tools.archive.collection_pilot import article_heading, pilot


def build_tree(root):
    documents = root / 'documents'
    documents.mkdir(parents=True)
    with zipfile.ZipFile(documents / 'series.zip', 'w') as archive:
        archive.writestr('ONE.TXT', b'first member body')
        archive.writestr('TWO.TXT', b'second member body')
        archive.writestr('IMAGE.PDF', b'%PDF-1.4\n')
    (documents / 'note.txt').write_bytes(b'a plain text note')
    return documents


def manifest(**overrides):
    entry = {'id': 'series', 'title': 'Series', 'kind': 'newsletter',
             'rights': 'third-party; not published',
             'paths': ['documents/series.zip', 'documents/note.txt']}
    entry.update(overrides)
    return {'schema_version': 1, 'source_root': 'originals',
            'collections': [entry, {'id': 'other', 'title': 'Other', 'kind': 'catalog',
                                    'rights': 'third-party; not published',
                                    'paths': ['documents/series.zip'], 'members': False}]}


class InventoryTests(unittest.TestCase):
    def test_inventory_records_identity_and_membership_without_content(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            build_tree(root)
            report = inventory(root, manifest())
            series = report['collections'][0]
            self.assertEqual(series['files'], 2)
            self.assertEqual(series['members'], 3)
            self.assertEqual(series['member_suffixes'], {'.pdf': 1, '.txt': 2})
            archive = series['entries'][0]
            self.assertEqual(archive['sha256'], hashlib.sha256(
                (root / 'documents/series.zip').read_bytes()).hexdigest())
            self.assertEqual(len(archive['members']), 3)
            self.assertFalse(report['processed'])
            self.assertNotIn('first member body', json.dumps(report))
            self.assertNotIn('a plain text note', json.dumps(report))

    def test_member_listing_can_be_suppressed_for_a_large_capture(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            build_tree(root)
            report = inventory(root, manifest())
            other = report['collections'][1]
            self.assertEqual(other['members'], 3)
            self.assertNotIn('members', other['entries'][0])
            self.assertIn('member_suffixes', other['entries'][0])

    def test_entry_outside_the_source_tree_is_refused(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            build_tree(root)
            with self.assertRaises(ValueError):
                inventory_file(root, '../outside.zip')
            with self.assertRaises(ValueError):
                inventory_file(root, 'documents/missing.zip')

    def test_sample_extraction_is_bounded_and_text_only(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            build_tree(root)
            record = {'path': 'documents/series.zip'}
            written = extract_sample(root, record, root / 'sample', limit=1)
            self.assertEqual(len(written), 1)
            self.assertEqual(written[0]['member'], 'ONE.TXT')
            self.assertTrue((root / 'sample/ONE.TXT').is_file())
            self.assertFalse((root / 'sample/IMAGE.PDF').exists())


class PilotTests(unittest.TestCase):
    def test_captured_article_header_and_date_are_indexed_without_its_body(self):
        text = ('Display article   Subject:  The Newsletter Guide\n'
                '   04/30/97   17:51:25\n\n\nTHE NEWSLETTER GUIDE\n\nprivate body text\n')
        heading = article_heading(text)
        self.assertEqual(heading['subject'], 'The Newsletter Guide')
        self.assertEqual(heading['captured'], '04/30/97 17:51:25')
        self.assertIsNone(article_heading('no header here'))

    def test_pilot_reports_article_counts_and_never_quotes_article_bodies(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            documents = root / 'documents'
            documents.mkdir()
            with zipfile.ZipFile(documents / 'capture.zip', 'w') as archive:
                archive.writestr('A.TXT', 'Display article   Subject:  First\n'
                                          '   01/02/97   03:04:05\n\nprivate body one\n')
                archive.writestr('B.TXT', 'Display article   Subject:  Second\n'
                                          '   01/02/97   03:05:05\n\nprivate body two\n')
            report = pilot(root, {'schema_version': 1, 'collections': [
                {'id': 'capture', 'title': 'Capture', 'kind': 'compuserve-newsletter',
                 'rights': 'third-party; not published',
                 'paths': ['documents/capture.zip']}]})
            capture = report['collections'][0]['files'][0]
            self.assertEqual(capture['articles'], 2)
            self.assertEqual(capture['capture_range'],
                             ['01/02/97 03:04:05', '01/02/97 03:05:05'])
            text = json.dumps(report)
            self.assertNotIn('private body', text)
            self.assertEqual(report['mode'], 'measurement-only')


if __name__ == '__main__':
    unittest.main()
