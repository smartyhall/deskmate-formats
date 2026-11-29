# SPDX-FileCopyrightText: 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.archive.document_catalog import SCHEMA, ocr_page_unit
from tools.archive.ocr_triage import (
    aspect_rotated, classify, recommended_action, text_profile, triage,
)


def catalog(root):
    db = sqlite3.connect(root / 'catalog.sqlite')
    db.executescript(SCHEMA)
    db.execute("INSERT INTO document(id,archive_path,source_url,sha256,size,number,"
               "format,catalog_title,document_type,page_count) VALUES "
               "('faxback:00020','tandy1000/faxback/00020.pdf','u',?,1,20,'pdf',"
               "'DMP-240 parts view','service-diagram',4)", ('a' * 64,))
    for page, kind in ((1, 'image-only'), (2, 'mixed'), (3, 'incomplete'),
                       (4, 'image-only')):
        db.execute("INSERT INTO page(document_id,page_number,source_sha256,kind,"
                   "image_count,width,height) VALUES ('faxback:00020',?,?,?,1,612,792)",
                   (page, 'a' * 64, kind))
    db.commit()
    return db


class TriageFeatureTests(unittest.TestCase):
    def test_dense_numeric_columns_are_distinguished_from_prose(self):
        dense = '\n'.join(f'{row}\t{row * 11}\t{row * 137}\t{row * 91}' for row in range(9))
        prose = '\n'.join(['This document describes the printer driver installation.',
                           'Use the DeskMate setup program to select the printer.'] * 4)
        self.assertGreaterEqual(text_profile(dense)['numeric_line_ratio'], 0.9)
        self.assertEqual(text_profile(prose)['numeric_line_ratio'], 0.0)
        self.assertEqual(text_profile('')['line_count'], 0)

    def test_rotation_and_source_resolution_are_reported_as_flags(self):
        features = {'rotation_degrees': 270, 'source_dpi': 96.0, 'kind': 'mixed',
                    'ocr': text_profile('recognized line'), 'ocr_attempted': True}
        flags = classify(features)
        self.assertIn('rotated-page', flags)
        self.assertIn('low-resolution-source', flags)
        self.assertIn('mixed-text-and-graphic', flags)
        self.assertEqual(recommended_action(flags), 'source-resolution-limit')

    def test_unprobed_geometry_never_asserts_rotation_or_resolution(self):
        features = {'kind': 'image-only', 'ocr': text_profile(''),
                    'ocr_attempted': True}
        flags = classify(features)
        self.assertNotIn('rotated-page', flags)
        self.assertNotIn('low-resolution-source', flags)
        self.assertIn('empty-ocr', flags)
        self.assertEqual(recommended_action(flags), 'try-higher-resolution')

    def test_quarter_turn_image_is_only_suspected_when_aspects_invert(self):
        self.assertTrue(aspect_rotated(612, 792, 3300, 2550))
        self.assertFalse(aspect_rotated(612, 792, 2550, 3300))
        self.assertFalse(aspect_rotated(0, 0, 2550, 3300))

    def test_low_confidence_shapes_are_reported_as_fragmented(self):
        features = {'kind': 'image-only', 'ocr': text_profile('\n'.join(
            ['12', 'A', 'B', '|', '4', 'l1', '7'])), 'ocr_attempted': True}
        self.assertIn('fragmented-recognition', classify(features))


class TriageCatalogTests(unittest.TestCase):
    def test_triage_reads_pages_without_writing_the_catalog(self):
        with TemporaryDirectory() as temp:
            db = catalog(Path(temp))
            db.execute("INSERT INTO ocr_page(document_id,page_number,profile,source_sha256,"
                       "raster_sha256,language,engine,raw_text,normalized_text) VALUES "
                       "('faxback:00020',1,'p',?,'r','en-US','o','\n\t ',?)",
                       ('a' * 64, '\n\t '))
            db.execute("INSERT INTO receipt VALUES (?,?,?,?,?,?,?,?,?)",
                       (ocr_page_unit('faxback:00020', 1, 'p' * 64), 'faxback:00020', 1,
                        'document-catalog', 'p' * 64, 'empty-output', None, 'now', 'a' * 64))
            db.execute("INSERT INTO ocr_page(document_id,page_number,profile,source_sha256,"
                       "raster_sha256,language,engine,raw_text,normalized_text) VALUES "
                       "('faxback:00020',3,'p',?,'r','en-US','o',?,?)",
                       ('a' * 64, 'Mfg part No qty', 'Mfg part No qty'))
            db.commit()
            report = triage(db)
            self.assertEqual(report['pages_examined'], 4)
            self.assertEqual(report['pages_probed'], 0)
            pages = {page['page_number']: page for page in report['pages']}
            self.assertIn('empty-ocr', pages[1]['flags'])
            self.assertIn('technical-diagram', pages[1]['flags'])
            self.assertIn('mixed-text-and-graphic', pages[2]['flags'])
            self.assertEqual(pages[1]['geometry'], 'unprobed')
            self.assertEqual(db.execute("SELECT count(*) FROM receipt").fetchone()[0], 1)
            db.close()

    def test_probe_budget_zero_never_opens_a_source_file(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            db = catalog(root)
            missing = root / 'originals'
            report = triage(db, missing, probe_limit=0)
            self.assertEqual(report['pages_probed'], 0)
            db.close()


if __name__ == '__main__':
    unittest.main()
