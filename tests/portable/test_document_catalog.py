# SPDX-FileCopyrightText: 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
import sqlite3
import os
import hashlib
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.archive.document_catalog import (
    SourceIdentityError, add_transcription, classify_page, coverage, document_type,
    normalize_text, ocr_empty_attempted, ocr_page_unit, printed_header, reconcile,
    receipt_is_current, refresh_fts, snapshot, take_ocr_batch,
    text_state_for, update_ocr_state, verify_source,
)


def fake_index(root, sha='a' * 64):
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
               ('u1', 'tandy1000/faxback/04347.txt', sha, 4347, 'txt',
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

    def test_normalization_collapses_whitespace_only_output_to_empty(self):
        for value in ('', '\n', '\t', ' \n\t\r\v\f '):
            self.assertEqual(normalize_text(value), '')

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

    def test_relative_originals_root_is_resolved_before_containment(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / 'originals/tandy1000/faxback/04347.txt'
            source.parent.mkdir(parents=True)
            source.write_bytes(b'x')
            document = {'archive_path': 'tandy1000/faxback/04347.txt', 'size': 1,
                        'sha256': hashlib.sha256(b'x').hexdigest()}
            previous = Path.cwd()
            os.chdir(root)
            try:
                self.assertEqual(verify_source(Path('originals'), document), source.resolve())
                document['archive_path'] = '../outside.txt'
                with self.assertRaises(ValueError):
                    verify_source(Path('originals'), document)
            finally:
                os.chdir(previous)

    def test_text_state_requires_the_exact_expected_page_range(self):
        with TemporaryDirectory() as temp:
            db = sqlite3.connect(Path(temp) / 'catalog.sqlite')
            from tools.archive.document_catalog import SCHEMA
            db.executescript(SCHEMA)
            db.execute("INSERT INTO document(id,archive_path,source_url,sha256,size,number,"
                       "format,catalog_title,document_type,page_count) VALUES "
                       "('faxback:00002','p','u',?,1,2,'pdf','t','technical-support-bulletin',2)",
                       ('a' * 64,))
            db.execute("INSERT INTO page(document_id,page_number,source_sha256,kind) "
                       "VALUES ('faxback:00002',1,?,'text')", ('a' * 64,))
            self.assertEqual(text_state_for(db, 'faxback:00002'), 'partial')
            db.execute("INSERT INTO page(document_id,page_number,source_sha256,kind) "
                       "VALUES ('faxback:00002',2,?,'blank')", ('a' * 64,))
            self.assertEqual(text_state_for(db, 'faxback:00002'), 'complete')
            db.execute("UPDATE page SET kind='failed' WHERE document_id='faxback:00002' "
                       "AND page_number=2")
            self.assertEqual(text_state_for(db, 'faxback:00002'), 'partial')
            db.close()

    def test_reconcile_refuses_changed_source_without_touching_evidence(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            originals = root / 'originals'
            (originals / 'tandy1000/faxback').mkdir(parents=True)
            (originals / 'tandy1000/faxback/04347.txt').write_bytes(b'x')
            (originals / 'tandy1000/faxback/03138.pdf').write_bytes(b'%PDF-1.4')
            catalog = root / 'catalog.sqlite'
            source_sha = hashlib.sha256(b'x').hexdigest()
            index, library = fake_index(root, source_sha), fake_library(root)
            db = sqlite3.connect(catalog)
            from tools.archive.document_catalog import SCHEMA
            db.executescript(SCHEMA)
            reconcile(db, index, library, originals)
            reconcile(db, index, library, originals)
            self.assertEqual(db.execute("SELECT sha256 FROM document "
                                        "WHERE id='faxback:04347'").fetchone()[0], source_sha)
            db.execute("INSERT INTO receipt VALUES ('faxback:04347:extract:old',"
                       "'faxback:04347',NULL,'document-catalog','old','complete','{}','now',?)",
                       (source_sha,))
            db.commit()
            index.unlink()
            with self.assertRaises(SourceIdentityError):
                reconcile(db, fake_index(root, 'c' * 64), library, originals)
            row = db.execute("SELECT sha256 FROM document WHERE id='faxback:04347'").fetchone()
            self.assertEqual(row[0], source_sha)
            self.assertIsNotNone(db.execute(
                "SELECT 1 FROM receipt WHERE unit='faxback:04347:extract:old'").fetchone())
            db.close()

    def test_ocr_batch_never_exceeds_the_caller_budget(self):
        candidates = list(range(5))
        self.assertEqual(take_ocr_batch(candidates, 0, 1), [0])
        self.assertEqual(candidates, [1, 2, 3, 4])
        self.assertEqual(take_ocr_batch(candidates, 9, 10), [1])
        self.assertEqual(take_ocr_batch(candidates, 10, 10), [])

    def test_ocr_receipts_are_scoped_to_their_recognition_profile(self):
        with TemporaryDirectory() as temp:
            db = sqlite3.connect(Path(temp) / 'catalog.sqlite')
            from tools.archive.document_catalog import SCHEMA
            db.executescript(SCHEMA)
            db.execute("INSERT INTO receipt VALUES (?,?,?,?,?,?,?,?,?)",
                       (ocr_page_unit('faxback:00009', 1, 'a' * 64), 'faxback:00009', 1,
                        'document-catalog', 'a' * 64, 'empty-output', None, 'now', 'a' * 64))
            db.commit()
            self.assertTrue(ocr_empty_attempted(db, 'faxback:00009', 1, 'a' * 64))
            self.assertFalse(ocr_empty_attempted(db, 'faxback:00009', 1, 'b' * 64))
            self.assertNotEqual(ocr_page_unit('d', 1, 'a' * 64),
                                ocr_page_unit('d', 1, 'b' * 64))
            db.execute("INSERT INTO receipt VALUES (?,?,?,?,?,?,?,?,?)",
                       ('faxback:00010:ocr:1', 'faxback:00010', 1,
                        'document-catalog', 'c' * 64, 'empty-output', None, 'now', 'a' * 64))
            db.commit()
            self.assertTrue(ocr_empty_attempted(db, 'faxback:00010', 1, 'c' * 64))
            db.close()

    def test_snapshot_copies_the_catalog_and_refuses_a_silent_overwrite(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            catalog = root / 'catalog.sqlite'
            db = sqlite3.connect(catalog)
            from tools.archive.document_catalog import SCHEMA
            db.executescript(SCHEMA)
            db.execute("INSERT INTO document(id,archive_path,source_url,sha256,size,number,"
                       "format,catalog_title,document_type,page_count) VALUES "
                       "('faxback:00011','p','u',?,1,11,'pdf','t','technical-support-bulletin',1)",
                       ('a' * 64,))
            db.execute("INSERT INTO page(document_id,page_number,source_sha256,kind) "
                       "VALUES ('faxback:00011',1,?,'text')", ('a' * 64,))
            db.commit()
            db.close()
            output = root / 'published/catalog-snapshot.sqlite'
            manifest = snapshot(catalog, output, 'concurrent research')
            self.assertEqual(manifest['integrity_check'], 'ok')
            self.assertTrue(manifest['read_only'])
            self.assertEqual(manifest['counts']['document'], 1)
            self.assertEqual(manifest['counts']['page'], 1)
            self.assertEqual(manifest['note'], 'concurrent research')
            self.assertTrue(output.is_file())
            self.assertTrue(output.with_name(output.name + '.manifest.json').is_file())
            with self.assertRaises(SystemExit):
                snapshot(catalog, output)
            snapshot(catalog, output, force=True)
            db = sqlite3.connect(f'{catalog.as_uri()}?mode=ro', uri=True)
            self.assertEqual(db.execute('SELECT count(*) FROM document').fetchone()[0], 1)
            db.close()

    def test_completed_receipts_are_not_reused_for_changed_source(self):
        self.assertTrue(receipt_is_current(('complete', 'a' * 64), 'a' * 64))
        self.assertFalse(receipt_is_current(('complete', 'a' * 64), 'b' * 64))
        self.assertFalse(receipt_is_current(('partial', 'a' * 64), 'a' * 64))
        self.assertFalse(receipt_is_current(None, 'a' * 64))

    def test_ocr_state_matches_exact_required_pages_and_usable_text(self):
        with TemporaryDirectory() as temp:
            db = sqlite3.connect(Path(temp) / 'catalog.sqlite')
            from tools.archive.document_catalog import SCHEMA
            db.executescript(SCHEMA)
            db.execute("INSERT INTO document(id,archive_path,source_url,sha256,size,number,"
                       "format,catalog_title,document_type,page_count) VALUES "
                       "('faxback:00003','p','u',?,1,3,'pdf','t','technical-support-bulletin',2)",
                       ('a' * 64,))
            for page in (1, 2):
                db.execute("INSERT INTO page(document_id,page_number,source_sha256,kind) "
                           "VALUES ('faxback:00003',?,?,'image-only')", (page, 'a' * 64))
            db.execute("INSERT INTO ocr_page(document_id,page_number,profile,source_sha256,"
                       "raster_sha256,language,engine,raw_text,normalized_text) VALUES "
                       "('faxback:00003',1,'p',?,'b','en-US','o','one','one')", ('a' * 64,))
            db.execute("INSERT INTO ocr_page(document_id,page_number,profile,source_sha256,"
                       "raster_sha256,language,engine,raw_text,normalized_text) VALUES "
                       "('faxback:00003',9,'p',?,'b','en-US','o','extra','extra')", ('a' * 64,))
            update_ocr_state(db, 'faxback:00003')
            self.assertEqual(db.execute("SELECT ocr_state FROM document "
                                        "WHERE id='faxback:00003'").fetchone()[0], 'partial')
            db.execute("INSERT INTO ocr_page(document_id,page_number,profile,source_sha256,"
                       "raster_sha256,language,engine,raw_text,normalized_text) VALUES "
                       "('faxback:00003',2,'p',?,'b','en-US','o',?,?)",
                       ('a' * 64, '\n\t ', normalize_text('\n\t ')))
            update_ocr_state(db, 'faxback:00003')
            self.assertEqual(db.execute("SELECT ocr_state FROM document "
                                        "WHERE id='faxback:00003'").fetchone()[0], 'partial')
            db.execute("UPDATE ocr_page SET raw_text='two', normalized_text='two' "
                       "WHERE document_id='faxback:00003' AND page_number=2")
            update_ocr_state(db, 'faxback:00003')
            self.assertEqual(db.execute("SELECT ocr_state FROM document "
                                        "WHERE id='faxback:00003'").fetchone()[0], 'complete')
            db.execute("DELETE FROM page WHERE document_id='faxback:00003'")
            for page in (1, 2):
                db.execute("INSERT INTO page(document_id,page_number,source_sha256,kind) "
                           "VALUES ('faxback:00003',?,?,'image-only')", (page, 'a' * 64))
            update_ocr_state(db, 'faxback:00003')
            self.assertEqual(db.execute("SELECT ocr_state FROM document "
                                        "WHERE id='faxback:00003'").fetchone()[0], 'complete')
            db.close()

    def test_one_corrected_page_is_not_a_human_reviewed_document(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            db = sqlite3.connect(root / 'catalog.sqlite')
            from tools.archive.document_catalog import SCHEMA
            db.executescript(SCHEMA)
            db.execute("INSERT INTO document(id,archive_path,source_url,sha256,size,number,"
                       "format,catalog_title,document_type,page_count) VALUES "
                       "('faxback:00004','p','u',?,1,4,'pdf','t','technical-support-bulletin',2)",
                       ('a' * 64,))
            for page in (1, 2):
                db.execute("INSERT INTO page(document_id,page_number,source_sha256,kind) "
                           "VALUES ('faxback:00004',?,?,'text')", (page, 'a' * 64))
            body = root / 'page.txt'
            body.write_text('reviewed text', encoding='utf-8')
            add_transcription(db, 4, 1, 'corrected', body, 'manual', 'reviewer', 'one page')
            self.assertEqual(db.execute("SELECT review_state FROM document "
                                        "WHERE id='faxback:00004'").fetchone()[0],
                             'partially-reviewed')
            add_transcription(db, 4, 2, 'corrected', body, 'manual', 'reviewer', 'second page')
            self.assertEqual(db.execute("SELECT review_state FROM document "
                                        "WHERE id='faxback:00004'").fetchone()[0],
                             'human-reviewed')
            db.close()

    def test_review_requires_reviewer_identity_and_preserves_reviewed_blank_pages(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            db = sqlite3.connect(root / 'catalog.sqlite')
            from tools.archive.document_catalog import SCHEMA
            db.executescript(SCHEMA)
            db.execute("INSERT INTO document(id,archive_path,source_url,sha256,size,number,"
                       "format,catalog_title,document_type,page_count) VALUES "
                       "('faxback:00006','p','u',?,1,6,'pdf','t','technical-support-bulletin',1)",
                       ('a' * 64,))
            db.execute("INSERT INTO page(document_id,page_number,source_sha256,kind) "
                       "VALUES ('faxback:00006',1,?,'blank')", ('a' * 64,))
            db.execute("INSERT INTO transcription VALUES (?,?,?,?,?,?,?,?,?)",
                       ('faxback:00006', 1, 'corrected', 'a' * 64, '', 'manual',
                        'unreviewed', 'now', 'draft'))
            db.commit()
            from tools.archive.document_catalog import refresh_document_review_state
            refresh_document_review_state(db, 'faxback:00006')
            self.assertEqual(db.execute("SELECT review_state FROM document "
                                        "WHERE id='faxback:00006'").fetchone()[0],
                             'unreviewed')
            from tools.archive.document_catalog import coverage
            self.assertEqual(coverage(db)['reviewed_transcriptions'], 0)
            db.execute("UPDATE transcription SET reviewer='reviewer', notes='draft' "
                       "WHERE document_id='faxback:00006'")
            db.commit()
            refresh_document_review_state(db, 'faxback:00006')
            self.assertEqual(db.execute("SELECT review_state FROM document "
                                        "WHERE id='faxback:00006'").fetchone()[0],
                             'unreviewed')
            db.execute("UPDATE transcription SET notes='blank page reviewed' "
                       "WHERE document_id='faxback:00006'")
            db.commit()
            refresh_document_review_state(db, 'faxback:00006')
            self.assertEqual(db.execute("SELECT review_state FROM document "
                                        "WHERE id='faxback:00006'").fetchone()[0],
                             'human-reviewed')
            self.assertEqual(coverage(db)['reviewed_transcriptions'], 1)
            refresh_fts(db)
            self.assertEqual(db.execute('SELECT source FROM page_text').fetchone()[0], 'none')
            db.close()

    def test_search_prefers_reviewed_correction_over_raw_ocr(self):
        with TemporaryDirectory() as temp:
            catalog = Path(temp) / 'catalog.sqlite'
            db = sqlite3.connect(catalog)
            from tools.archive.document_catalog import SCHEMA
            db.executescript(SCHEMA)
            db.execute("INSERT INTO document(id, archive_path, source_url, sha256, size, "
                       "number, format, catalog_title, document_type, page_count) VALUES "
                       "('faxback:00001','p','u',?,1,1,'pdf','t','technical-support-bulletin',1)",
                       ('a' * 64,))
            db.execute("INSERT INTO page(document_id,page_number,source_sha256,kind,char_count,"
                       "embedded_text) VALUES ('faxback:00001',1,?,'image-only',0,NULL)",
                       ('a' * 64,))
            db.execute("INSERT INTO ocr_page(document_id,page_number,profile,raster_sha256,"
                       "source_sha256,language,engine,raw_text,normalized_text) VALUES "
                       "('faxback:00001',1,'p',?,?,'en-US','Windows.Media.Ocr','raw text','raw text')",
                       ('b' * 64, 'a' * 64))
            db.execute("INSERT INTO ocr_page(document_id,page_number,profile,raster_sha256,"
                       "source_sha256,language,engine,raw_text,normalized_text) VALUES "
                       "('faxback:00001',1,'newer',?,?,'en-US','Windows.Media.Ocr',?,?)",
                       ('c' * 64, 'a' * 64, '\n\t ', normalize_text('\n\t ')))
            refresh_fts(db)
            self.assertEqual(db.execute('SELECT source FROM page_text').fetchone()[0], 'raw-ocr')
            self.assertEqual(db.execute('SELECT body FROM page_text').fetchone()[0], 'raw text\n')
            db.execute("INSERT INTO transcription VALUES "
                       "('faxback:00001',1,'corrected',?,'draft text','manual','unreviewed','now','draft')",
                       ('a' * 64,))
            refresh_fts(db)
            self.assertEqual(db.execute('SELECT source FROM page_text').fetchone()[0], 'raw-ocr')
            self.assertEqual(coverage(db)['reviewed_transcriptions'], 0)
            db.execute("UPDATE transcription SET body='corrected text', reviewer='reviewer', "
                       "notes='reviewed' "
                       "WHERE document_id='faxback:00001'")
            refresh_fts(db)
            self.assertEqual(db.execute('SELECT source FROM page_text').fetchone()[0],
                             'reviewed-correction')
            report = coverage(db)
            self.assertEqual(report['documents'], 1)
            self.assertEqual(report['ocr_pages'], 1)
            self.assertEqual(report['reviewed_transcriptions'], 1)
            db.close()

    def test_ocr_whitespace_variants_are_not_usable_text(self):
        with TemporaryDirectory() as temp:
            db = sqlite3.connect(Path(temp) / 'catalog.sqlite')
            from tools.archive.document_catalog import SCHEMA
            db.executescript(SCHEMA)
            db.execute("INSERT INTO document(id,archive_path,source_url,sha256,size,number,"
                       "format,catalog_title,document_type,page_count) VALUES "
                       "('faxback:00005','p','u',?,1,5,'pdf','t','technical-support-bulletin',1)",
                       ('a' * 64,))
            db.execute("INSERT INTO page(document_id,page_number,source_sha256,kind) "
                       "VALUES ('faxback:00005',1,?,'image-only')", ('a' * 64,))
            for profile, value in (('empty', ''), ('newline', '\n'),
                                   ('tab', '\t'), ('mixed', ' \n\t\r\v\f ')):
                db.execute("INSERT INTO ocr_page(document_id,page_number,profile,source_sha256,"
                           "raster_sha256,language,engine,raw_text,normalized_text) VALUES "
                           "('faxback:00005',1,?,?,?, 'en-US','o',?,?)",
                           (profile, 'a' * 64, profile, value, value))
            update_ocr_state(db, 'faxback:00005')
            self.assertEqual(db.execute("SELECT ocr_state FROM document "
                                        "WHERE id='faxback:00005'").fetchone()[0], 'none')
            db.execute("UPDATE ocr_page SET normalized_text='usable' "
                       "WHERE document_id='faxback:00005' AND profile='tab'")
            update_ocr_state(db, 'faxback:00005')
            self.assertEqual(db.execute("SELECT ocr_state FROM document "
                                        "WHERE id='faxback:00005'").fetchone()[0], 'complete')
            db.close()

    def test_ocr_state_keeps_incomplete_enumeration_unknown(self):
        with TemporaryDirectory() as temp:
            db = sqlite3.connect(Path(temp) / 'catalog.sqlite')
            from tools.archive.document_catalog import SCHEMA
            db.executescript(SCHEMA)
            db.execute("INSERT INTO document(id,archive_path,source_url,sha256,size,number,"
                       "format,catalog_title,document_type,page_count) VALUES "
                       "('faxback:00007','p','u',?,1,7,'pdf','t','technical-support-bulletin',2)",
                       ('a' * 64,))
            db.execute("INSERT INTO page(document_id,page_number,source_sha256,kind) "
                       "VALUES ('faxback:00007',1,?,'text')", ('a' * 64,))
            update_ocr_state(db, 'faxback:00007')
            self.assertEqual(db.execute("SELECT ocr_state FROM document "
                                        "WHERE id='faxback:00007'").fetchone()[0], 'unknown')
            db.execute("INSERT INTO page(document_id,page_number,source_sha256,kind) "
                       "VALUES ('faxback:00007',2,?,'blank')", ('a' * 64,))
            update_ocr_state(db, 'faxback:00007')
            self.assertEqual(db.execute("SELECT ocr_state FROM document "
                                        "WHERE id='faxback:00007'").fetchone()[0], 'not-required')
            db.close()

    def test_ocr_state_treats_failed_extraction_pages_as_unknown(self):
        with TemporaryDirectory() as temp:
            db = sqlite3.connect(Path(temp) / 'catalog.sqlite')
            from tools.archive.document_catalog import SCHEMA
            db.executescript(SCHEMA)
            db.execute("INSERT INTO document(id,archive_path,source_url,sha256,size,number,"
                       "format,catalog_title,document_type,page_count) VALUES "
                       "('faxback:00008','p','u',?,1,8,'pdf','t','technical-support-bulletin',2)",
                       ('a' * 64,))
            db.execute("INSERT INTO page(document_id,page_number,source_sha256,kind) "
                       "VALUES ('faxback:00008',1,?,'image-only')", ('a' * 64,))
            db.execute("INSERT INTO page(document_id,page_number,source_sha256,kind) "
                       "VALUES ('faxback:00008',2,?,'failed')", ('a' * 64,))
            db.execute("INSERT INTO ocr_page(document_id,page_number,profile,source_sha256,"
                       "raster_sha256,language,engine,raw_text,normalized_text) VALUES "
                       "('faxback:00008',1,'p',?,'b','en-US','o','recognized','recognized')",
                       ('a' * 64,))
            update_ocr_state(db, 'faxback:00008')
            self.assertEqual(db.execute("SELECT ocr_state FROM document "
                                        "WHERE id='faxback:00008'").fetchone()[0], 'unknown')
            db.execute("UPDATE page SET kind='text' WHERE document_id='faxback:00008' "
                       "AND page_number=2")
            update_ocr_state(db, 'faxback:00008')
            self.assertEqual(db.execute("SELECT ocr_state FROM document "
                                        "WHERE id='faxback:00008'").fetchone()[0], 'complete')
            db.close()


if __name__ == '__main__':
    unittest.main()
