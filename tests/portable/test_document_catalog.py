# SPDX-FileCopyrightText: 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.archive.document_catalog import (
    classify_page, coverage, document_type, normalize_text, printed_header,
    reconcile, refresh_fts,
)


def fake_index(root):
    index = root / 'index.sqlite'
    db = sqlite3.connect(index)
    db.executescript("""
        CREATE TABLE record(
            url TEXT PRIMARY KEY, path TEXT, sha256 TEXT, number INTEGER,
            format TEXT, display_title TEXT, product_candidate TEXT,
            subject_candidate TEXT, identity_state TEXT, stated_number INTEGER,
            text_state TEXT, dates_json TEXT);
        CREATE TABLE catalog_ref(url TEXT, catalog TEXT, evidence TEXT);
    """)
    db.execute("INSERT INTO record VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
               ('u1', 'tandy1000/faxback/04347.txt', 'a' * 64, 4347, 'txt',
                'DMP-240  (260-2839)     Deskmate Color Driver', 'DMP-240',
                '(260-2839)     Deskmate Color Driver', 'body-confirmed', 4347,
                'indexed', '[]'))
    db.execute("INSERT INTO record VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
               ('u2', 'tandy1000/faxback/03138.pdf', 'b' * 64, 3138, 'pdf',
                'Scanned notice', None, None, 'body-conflict', 9996,
                'text-not-extracted', '[]'))
    db.execute("INSERT INTO catalog_ref VALUES ('u1', '260-2839', 'title')")
    db.execute("INSERT INTO catalog_ref VALUES ('u1', '260-2839', 'body')")
    db.execute("INSERT INTO catalog_ref VALUES ('u2', '26-2839', 'title')")
    db.commit()
    db.close()
    return index


def fake_library(root):
    library = root / 'library.sqlite'
    db = sqlite3.connect(library)
    db.executescript("""
        CREATE TABLE analysis(id TEXT PRIMARY KEY, digest TEXT, kind TEXT,
                              size INTEGER, status TEXT, detail TEXT);
        CREATE VIRTUAL TABLE document USING fts5(
            analysis_id UNINDEXED, page UNINDEXED, title UNINDEXED, body);
    """)
    db.execute("INSERT INTO analysis VALUES ('p1', ?, 'pdf', 10, 'ok', '1/1 pages with text')",
               ('b' * 64,))
    db.execute("INSERT INTO document VALUES ('p1', 1, 't', 'embedded body')")
    db.commit()
    db.close()
    return library


class CatalogTextTests(unittest.TestCase):
    def test_normalization_preserves_identifiers_and_page_content(self):
        text = 'Doc # 00410\r\r\nCatalog 25-1082A\r\n\x00  value 0007\t\r\n\r\n\r\nEnd'
        result = normalize_text(text)
        self.assertIn('00410', result)
        self.assertIn('25-1082A', result)
        self.assertIn('0007', result)
        self.assertNotIn('\r', result)
        self.assertNotIn('\x00', result)
        self.assertNotIn('\n\n\n', result)

    def test_printed_header_removes_only_the_document_number(self):
        self.assertEqual(
            printed_header('DMP-240  (260-2839)  Deskmate Color Driver   Faxback Doc. # 4347\n'),
            'DMP-240  (260-2839)  Deskmate Color Driver')
        self.assertIsNone(printed_header('\n\n'))

    def test_page_classification_keeps_mixed_and_blank_distinct(self):
        self.assertEqual(classify_page(120, 0), 'text')
        self.assertEqual(classify_page(120, 1), 'mixed')
        self.assertEqual(classify_page(5, 0), 'incomplete')
        self.assertEqual(classify_page(0, 1), 'image-only')
        self.assertEqual(classify_page(0, 0), 'blank')
        self.assertEqual(classify_page(0, 0, failed=True), 'failed')

    def test_document_types_do_not_claim_unreviewed_content(self):
        self.assertEqual(document_type(4347, 'DMP-240 Printer View # 1', None),
                         'service-diagram')
        self.assertEqual(document_type(5390, 'FaxMate DeskMate Usage', None),
                         'technical-support-bulletin')
        self.assertEqual(document_type(3144, 'MSDS sheets', None),
                         'material-safety-data-sheet')
        self.assertEqual(document_type(1209, 'TANDY 1000 TL Music', 'Music'),
                         'technical-support-bulletin')


class CatalogDatabaseTests(unittest.TestCase):
    def test_reconcile_imports_embedded_pages_and_keeps_conflicts(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            originals = root / 'originals'
            (originals / 'tandy1000/faxback').mkdir(parents=True)
            (originals / 'tandy1000/faxback/04347.txt').write_bytes(b'x')
            (originals / 'tandy1000/faxback/03138.pdf').write_bytes(b'%PDF-1.4')
            catalog = root / 'catalog.sqlite'
            index, library = fake_index(root), fake_library(root)
            db = sqlite3.connect(catalog)
            from tools.archive.document_catalog import SCHEMA
            db.executescript(SCHEMA)
            summary = reconcile(db, index, library, originals)
            self.assertEqual(summary['documents'], 2)
            self.assertEqual(summary['embedded_pages_imported'], 1)
            row = db.execute('SELECT catalog_title, text_state, uncertainties, page_count '
                             'FROM document WHERE number=3138').fetchone()
            self.assertEqual(row[0], 'Scanned notice')
            self.assertEqual(row[1], 'complete')
            self.assertEqual(row[3], 1)
            self.assertIn('9996', row[2])
            self.assertEqual(db.execute('SELECT catalog_numbers FROM document WHERE number=4347')
                             .fetchone()[0], '["260-2839"]')
            self.assertEqual(db.execute('SELECT catalog_numbers FROM document WHERE number=3138')
                             .fetchone()[0], '["26-2839"]')
            self.assertEqual(db.execute('SELECT count(*) FROM page WHERE document_id=?',
                                        ('faxback:03138',)).fetchone()[0], 1)
            db.execute("UPDATE page SET kind='image-only', embedded_text=NULL "
                       "WHERE document_id='faxback:03138'")
            db.commit()
            reconcile(db, index, library, originals)
            self.assertEqual(db.execute('SELECT text_state FROM document WHERE number=3138')
                             .fetchone()[0], 'none')
            db.close()

    def test_search_prefers_reviewed_correction_over_raw_ocr(self):
        with TemporaryDirectory() as temp:
            catalog = Path(temp) / 'catalog.sqlite'
            db = sqlite3.connect(catalog)
            from tools.archive.document_catalog import SCHEMA
            db.executescript(SCHEMA)
            db.execute("INSERT INTO document(id, archive_path, source_url, sha256, size, "
                       "number, format, catalog_title, document_type) VALUES "
                       "('faxback:00001','p','u',?,1,1,'pdf','t','technical-support-bulletin')",
                       ('a' * 64,))
            db.execute("INSERT INTO page(document_id,page_number,kind,char_count,embedded_text) "
                       "VALUES ('faxback:00001',1,'image-only',0,NULL)")
            db.execute("INSERT INTO ocr_page(document_id,page_number,profile,raster_sha256,"
                       "language,engine,raw_text,normalized_text) VALUES "
                       "('faxback:00001',1,'p',?, 'en-US','Windows.Media.Ocr','raw text','raw text')",
                       ('b' * 64,))
            refresh_fts(db)
            self.assertEqual(db.execute('SELECT source FROM page_text').fetchone()[0], 'raw-ocr')
            db.execute("INSERT INTO transcription VALUES "
                       "('faxback:00001',1,'corrected','corrected text','manual','reviewer','now','n')")
            refresh_fts(db)
            self.assertEqual(db.execute('SELECT source FROM page_text').fetchone()[0],
                             'reviewed-correction')
            report = coverage(db)
            self.assertEqual(report['documents'], 1)
            self.assertEqual(report['ocr_pages'], 1)
            self.assertEqual(report['reviewed_transcriptions'], 1)
            db.close()


if __name__ == '__main__':
    unittest.main()
