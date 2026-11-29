# SPDX-FileCopyrightText: 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.archive.catalog_verify import check
from tools.archive.document_catalog import SCHEMA, refresh_fts

SHA = 'a' * 64


def catalog(root):
    (root / 'originals/tandy1000/faxback').mkdir(parents=True)
    (root / 'originals/tandy1000/faxback/00001.txt').write_bytes(b'native text')
    db = sqlite3.connect(root / 'catalog.sqlite')
    db.executescript(SCHEMA)
    db.execute("INSERT INTO document(id,archive_path,source_url,sha256,size,number,format,"
               "catalog_title,document_type,page_count) VALUES "
               "('faxback:00001','tandy1000/faxback/00001.txt','u',?,11,1,'txt','t',"
               "'technical-support-bulletin',1)", (SHA,))
    db.execute("INSERT INTO page(document_id,page_number,source_sha256,kind,char_count,"
               "embedded_text) VALUES ('faxback:00001',1,?,'text',80,'usable page text here')",
               (SHA,))
    db.execute("INSERT INTO receipt VALUES ('faxback:00001:extract','faxback:00001',NULL,"
               "'document-catalog','p','complete','{}','now',?)", (SHA,))
    refresh_fts(db)
    db.commit()
    return db


def issue_checks(report):
    return {issue['check'] for issue in report['issues']}


class VerifyTests(unittest.TestCase):
    def test_clean_catalog_passes_and_states_its_limits(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            db = catalog(root)
            report = check(db, root / 'originals')
            self.assertTrue(report['ok'])
            self.assertEqual(report['catalog']['documents'], 1)
            self.assertEqual(report['catalog']['enumerated_exactly'], 1)
            self.assertEqual(report['sources']['hashed'], 0)
            self.assertIn('does not establish', report['note'])
            db.close()

    def test_missing_page_is_reported_as_an_enumeration_gap(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            db = catalog(root)
            db.execute("UPDATE page SET page_number=2 WHERE document_id='faxback:00001'")
            db.commit()
            report = check(db)
            self.assertFalse(report['ok'])
            self.assertIn('page-enumeration', issue_checks(report))
            db.close()

    def test_stale_ocr_binding_and_stale_search_index_are_reported(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            db = catalog(root)
            db.execute("INSERT INTO ocr_page(document_id,page_number,profile,source_sha256,"
                       "raster_sha256,language,engine,raw_text,normalized_text) VALUES "
                       "('faxback:00001',1,'p','stale','r','en-US','o','t','t')")
            db.execute("DELETE FROM page_text")
            db.commit()
            report = check(db)
            checks = issue_checks(report)
            self.assertIn('ocr_page-source-binding', checks)
            self.assertIn('search-index', checks)
            db.close()

    def test_source_hash_mismatch_is_only_claimed_when_hashes_are_computed(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            db = catalog(root)
            (root / 'originals/tandy1000/faxback/00001.txt').write_bytes(b'other bytes')
            size_only = check(db, root / 'originals')
            self.assertTrue(size_only['ok'])
            hashed = check(db, root / 'originals', hashes=True)
            self.assertFalse(hashed['ok'])
            self.assertIn('source-hash', issue_checks(hashed))
            self.assertEqual(hashed['sources']['hashed'], 1)
            db.close()

    def test_missing_source_file_is_reported(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            db = catalog(root)
            (root / 'originals/tandy1000/faxback/00001.txt').unlink()
            report = check(db, root / 'originals')
            self.assertIn('source-files', issue_checks(report))
            db.close()


if __name__ == '__main__':
    unittest.main()
