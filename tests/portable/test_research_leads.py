# SPDX-FileCopyrightText: 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
from contextlib import redirect_stdout
from io import StringIO
import json
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.archive.document_catalog import SCHEMA, refresh_fts
from tools.archive.research_leads import build, query


def catalog(root):
    db = sqlite3.connect(root / 'catalog.sqlite')
    db.executescript(SCHEMA)
    for number, sha, url in ((1, 'a' * 64, 'http://archive/1.pdf'),
                             (2, 'b' * 64, 'http://archive/2.pdf')):
        db.execute("INSERT INTO document(id,archive_path,source_url,sha256,size,number,"
                   "format,catalog_title,document_type,page_count) VALUES (?,?,?,?,1,?,"
                   "'pdf','title','technical-support-bulletin',1)",
                   (f'faxback:{number:05d}', f'tandy1000/faxback/{number:05d}.pdf', url,
                    sha, number))
    db.execute("INSERT INTO page(document_id,page_number,source_sha256,kind,char_count,"
               "embedded_text) VALUES ('faxback:00001',1,?,'text',80,?)",
               ('a' * 64, 'The printer driver file is named DMPDE.RES on this disk.'))
    db.execute("INSERT INTO page(document_id,page_number,source_sha256,kind,char_count) "
               "VALUES ('faxback:00002',1,?,'image-only',0)", ('b' * 64,))
    db.execute("INSERT INTO ocr_page(document_id,page_number,profile,source_sha256,"
               "raster_sha256,language,engine,raw_text,normalized_text) VALUES "
               "('faxback:00002',1,'p',?,'r','en-US','o',?,?)",
               ('b' * 64, 'Set the PC-Link modem to 2400 baud.',
                'Set the PC-Link modem to 2400 baud.'))
    refresh_fts(db)
    db.commit()
    return db


class ResearchLeadTests(unittest.TestCase):
    def test_index_separates_native_text_from_unreviewed_ocr(self):
        with TemporaryDirectory() as temp:
            db = catalog(Path(temp))
            index = build(db, document_limit=10)
            topics = {topic['id']: topic for topic in index['topics']}
            printing = topics['printing-graphics-fonts']['leads']
            telecom = topics['telecommunications-and-pclink']['leads']
            self.assertEqual([lead['number'] for lead in printing], [1])
            self.assertEqual(printing[0]['evidence'], 'embedded-text')
            self.assertEqual(printing[0]['verification'], 'embedded-pdf-text')
            self.assertTrue(printing[0]['verification_required'])
            self.assertEqual([lead['number'] for lead in telecom], [2])
            self.assertEqual(telecom[0]['evidence'], 'raw-ocr')
            self.assertEqual(telecom[0]['verification'], 'unreviewed-ocr')
            self.assertTrue(telecom[0]['verification_required'])
            self.assertEqual(telecom[0]['pages'], [1])
            self.assertEqual(telecom[0]['source_url'], 'http://archive/2.pdf')
            db.close()

    def test_index_never_publishes_document_text(self):
        with TemporaryDirectory() as temp:
            db = catalog(Path(temp))
            text = json.dumps(build(db, document_limit=10))
            self.assertNotIn('DMPDE.RES on this disk', text)
            self.assertNotIn('2400 baud', text)
            self.assertIn('unreviewed OCR', text)
            db.close()

    def test_reviewed_correction_does_not_require_verification(self):
        with TemporaryDirectory() as temp:
            db = catalog(Path(temp))
            db.execute("INSERT INTO transcription VALUES "
                       "('faxback:00002',1,'corrected',?,?,'manual','reviewer','now',"
                       "'reviewed against the page')",
                       ('b' * 64, 'Set the PC-Link modem for the FaxMate test.'))
            refresh_fts(db)
            db.commit()
            index = build(db, document_limit=10)
            topics = {topic['id']: topic for topic in index['topics']}
            lead = topics['telecommunications-and-pclink']['leads'][0]
            self.assertEqual(lead['verification'], 'human-reviewed-correction')
            self.assertFalse(lead['verification_required'])
            db.close()

    def test_mixed_reviewed_and_ocr_pages_still_require_verification(self):
        with TemporaryDirectory() as temp:
            db = catalog(Path(temp))
            db.execute("INSERT INTO page(document_id,page_number,source_sha256,kind,"
                       "char_count) VALUES ('faxback:00002',2,?,'image-only',0)",
                       ('b' * 64,))
            db.execute("INSERT INTO ocr_page(document_id,page_number,profile,source_sha256,"
                       "raster_sha256,language,engine,raw_text,normalized_text) VALUES "
                       "('faxback:00002',2,'p',?,'r','en-US','o',?,?)",
                       ('b' * 64, 'Connect the FaxMate modem to COM2.',
                        'Connect the FaxMate modem to COM2.'))
            db.execute("INSERT INTO transcription VALUES "
                       "('faxback:00002',1,'corrected',?,?,'manual','reviewer','now',"
                       "'reviewed against the page')",
                       ('b' * 64, 'Set the PC-Link modem for the FaxMate test.'))
            refresh_fts(db)
            db.commit()
            index = build(db, document_limit=10)
            lead = {topic['id']: topic for topic in index['topics']}[
                'telecommunications-and-pclink']['leads'][0]
            self.assertEqual(lead['pages'], [1, 2])
            self.assertEqual(lead['evidence'], 'reviewed-correction')
            self.assertEqual(lead['evidence_classes'], ['reviewed-correction', 'raw-ocr'])
            self.assertEqual(lead['verification'], 'mixed-requires-page-verification')
            self.assertTrue(lead['verification_required'])
            self.assertEqual(lead['pages_requiring_verification'], [2])
            db.close()

    def test_query_searches_topics_and_document_numbers(self):
        with TemporaryDirectory() as temp:
            db = catalog(Path(temp))
            index = build(db, document_limit=10)
            db.close()
            stream = StringIO()
            with redirect_stdout(stream):
                query(index, '00002')
            self.assertIn('telecommunications-and-pclink', stream.getvalue())
            with redirect_stdout(stream):
                query(index, 'printing')
            self.assertIn('00001', stream.getvalue())
            self.assertFalse(Path(temp, 'catalog.sqlite').is_dir())


if __name__ == '__main__':
    unittest.main()
