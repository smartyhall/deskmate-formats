"""Portable tests for bounded page-level document mining.

These tests need no PDF engine and no archive: every fixture is a small ZIP or
plain file written into a temporary directory, so the corpus semantics can be
checked on any host.
"""

import hashlib
import json
import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.archive.document_mining import (
    MANIFEST_SCHEMA,
    ManifestError,
    IdentityError,
    build_index,
    container_path,
    extract_document,
    group_pages,
    load_manifest,
    load_topics,
    page_flags,
    store_status,
    text_pages,
    verify,
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def manifest_for(documents):
    return {'schema': MANIFEST_SCHEMA, 'documents': documents}


def text_document(root, name, body, document_id='doc-1', members=None):
    """Write a container and return its manifest entry."""
    path = Path(root) / name
    if members is None:
        path.write_bytes(body)
        return {
            'id': document_id,
            'title': document_id,
            'kind': 'text',
            'container': {'path': name, 'bytes': len(body), 'sha256': sha256(body)},
            'source_url': 'http://example.invalid/' + name,
        }
    with zipfile.ZipFile(path, 'w') as archive:
        for member, content in members.items():
            archive.writestr(member, content)
    data = path.read_bytes()
    return {
        'id': document_id,
        'title': document_id,
        'kind': 'text',
        'container': {'path': name, 'bytes': len(data), 'sha256': sha256(data)},
        'members': list(members),
        'source_url': 'http://example.invalid/' + name,
    }


class ManifestTests(unittest.TestCase):
    def test_rejects_unknown_schema(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'manifest.json'
            path.write_text(json.dumps({'schema': 'other/1', 'documents': []}))
            with self.assertRaises(ManifestError):
                load_manifest(path)

    def test_rejects_duplicate_document_ids(self):
        entry = {
            'id': 'same',
            'title': 'same',
            'kind': 'text',
            'container': {'path': 'a.txt', 'bytes': 1, 'sha256': '0' * 64},
            'source_url': 'http://example.invalid/a',
        }
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'manifest.json'
            path.write_text(json.dumps(manifest_for([entry, dict(entry)])))
            with self.assertRaises(ManifestError):
                load_manifest(path)

    def test_requires_container_digest(self):
        entry = {
            'id': 'doc',
            'title': 'doc',
            'kind': 'text',
            'container': {'path': 'a.txt', 'bytes': 1},
            'source_url': 'http://example.invalid/a',
        }
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'manifest.json'
            path.write_text(json.dumps(manifest_for([entry])))
            with self.assertRaises(ManifestError):
                load_manifest(path)

    def test_container_path_refuses_escape(self):
        with TemporaryDirectory() as directory:
            document = {
                'id': 'escape',
                'container': {'path': '../outside.txt'},
            }
            with self.assertRaises(IdentityError):
                container_path(document, directory)


class VerifyTests(unittest.TestCase):
    def test_reports_hash_mismatch(self):
        with TemporaryDirectory() as directory:
            document = text_document(directory, 'a.txt', b'hello')
            document['container']['sha256'] = '0' * 64
            rows = verify(manifest_for([document]), directory)
            self.assertEqual(rows[0]['status'], 'failed')
            self.assertIn('SHA-256', rows[0]['error'])

    def test_accepts_matching_container(self):
        with TemporaryDirectory() as directory:
            document = text_document(directory, 'a.txt', b'hello')
            rows = verify(manifest_for([document]), directory)
            self.assertEqual(rows[0]['status'], 'ok')
            self.assertEqual(rows[0]['body_sha256'], sha256(b'hello'))

    def test_reports_missing_member(self):
        with TemporaryDirectory() as directory:
            document = text_document(
                directory, 'a.zip', b'', members={'present.txt': b'x'})
            document['members'] = ['present.txt', 'absent.txt']
            rows = verify(manifest_for([document]), directory)
            self.assertEqual(rows[0]['status'], 'failed')
            self.assertIn('absent.txt', rows[0]['error'])


class TextPageTests(unittest.TestCase):
    def test_decodes_cp437_and_normalizes_layout(self):
        pages = text_pages(b'\x82hello   world\r\n\r\nnext\tline')
        self.assertEqual(pages[0]['method'], 'source-text')
        self.assertEqual(pages[0]['text'], '\u00e9hello world\nnext line')

    def test_marks_empty_body(self):
        pages = text_pages(b'   \r\n  ')
        self.assertEqual(pages[0]['method'], 'empty')
        self.assertEqual(pages[0]['flags'], ['empty-text'])

    def test_group_pages_keep_member_locators(self):
        with TemporaryDirectory() as directory:
            document = text_document(
                directory, 'g.zip', b'',
                members={'B.H': b'int a;\nint b;', 'A.H': b'int c;'})
            data = (Path(directory) / 'g.zip').read_bytes()
            pages = group_pages(document, data)
            self.assertEqual([page['page'] for page in pages], [1, 2])
            self.assertTrue(pages[0]['locator'].startswith('B.H'))
            self.assertEqual(pages[0]['member_sha256'], sha256(b'int a;\nint b;'))

    def test_extract_group_document_counts_members(self):
        with TemporaryDirectory() as directory:
            document = text_document(
                directory, 'g.zip', b'',
                members={'A.H': b'int a;', 'B.H': b'int b;'})
            row = extract_document(document, directory,
                                   Path(directory) / 'rasters', False, 2000, 'en-US')
            self.assertEqual(row['page_count'], 2)
            self.assertEqual(row['ocr_attempts'], [])
            self.assertEqual([page['member'] for page in row['pages']],
                             ['A.H', 'B.H'])


class FlagTests(unittest.TestCase):
    def test_marks_replacement_characters(self):
        self.assertIn('replacement-characters', page_flags('Riplace \ufffd pages'))

    def test_marks_identifier_kinds(self):
        flags = page_flags('Set DMPDE.RES and 0x1F00 in version 3.05 (26-2839)')
        self.assertIn('identifier:filename', flags)
        self.assertIn('identifier:hexadecimal', flags)
        self.assertIn('identifier:version', flags)
        self.assertIn('identifier:catalog-number', flags)

    def test_marks_dense_numeric_lines(self):
        text = '\n'.join(['1 234', '2 345', '3 456', '4 567',
                          '5 678', '6 789', '7 890', '8 901'])
        self.assertIn('dense-numeric-lines', page_flags(text))

    def test_marks_short_text(self):
        self.assertIn('short-text', page_flags('abc'))


class IndexTests(unittest.TestCase):
    def setUp(self):
        self.manifest = manifest_for([{
            'id': 'doc-a',
            'title': 'Doc A',
            'kind': 'text',
            'container': {'path': 'a.txt', 'bytes': 1, 'sha256': '0' * 64},
            'source_url': 'http://example.invalid/a',
        }])
        self.rows = [{
            'document_id': 'doc-a',
            'title': 'Doc A',
            'page_count': 2,
            'pages': [
                {'page': 1, 'locator': 'page 1', 'method': 'embedded-text',
                 'chars': 30, 'text': 'The modem driver is loaded at COM1.',
                 'flags': []},
                {'page': 2, 'locator': 'page 2', 'method': 'ocr',
                 'chars': 20, 'text': 'No relevant term here at all.', 'flags': []},
            ],
        }]
        self.topics = [{
            'id': 'telecom',
            'title': 'Telecommunications',
            'query': '(modem|telecommunications)',
            'require': 'modem',
        }]

    def test_binds_hit_to_page_and_evidence_class(self):
        index = build_index(self.manifest, self.rows, self.topics, 10)
        topic = index['topics'][0]
        self.assertEqual(topic['documents_with_hits'], 1)
        self.assertEqual(topic['hits_total'], 1)
        hit = topic['hits'][0]
        self.assertEqual(hit['document_id'], 'doc-a')
        self.assertEqual(hit['page'], 1)
        self.assertEqual(hit['evidence'], 'embedded-text')
        self.assertTrue(hit['verification_required'])
        self.assertEqual(index['corpus']['pages'], 2)
        self.assertEqual(index['corpus']['pages_with_text'], 2)

    def test_requires_topic_require_term(self):
        topics = [{
            'id': 'strict',
            'title': 'Strict',
            'query': '(modem|nothing)',
            'require': 'faxback',
        }]
        index = build_index(self.manifest, self.rows, topics, 10)
        self.assertEqual(index['topics'][0]['hits_total'], 0)

    def test_caps_hits_but_reports_total(self):
        rows = [{
            'document_id': 'doc-a',
            'title': 'Doc A',
            'page_count': 3,
            'pages': [
                {'page': number, 'locator': 'page %d' % number,
                 'method': 'source-text', 'chars': 20,
                 'text': 'modem', 'flags': []}
                for number in (1, 2, 3)
            ],
        }]
        index = build_index(self.manifest, rows, self.topics, 2)
        topic = index['topics'][0]
        self.assertEqual(topic['hits_total'], 3)
        self.assertEqual(topic['hits_returned'], 2)
        self.assertEqual(len(topic['hits']), 2)

    def test_rejects_topic_without_require(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'topics.json'
            path.write_text(json.dumps([{'id': 'x', 'title': 'x', 'query': 'y'}]))
            with self.assertRaises(ManifestError):
                load_topics(path)


class StatusTests(unittest.TestCase):
    def test_counts_methods_and_ocr_attempts(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'store.jsonl'
            path.write_text('\n'.join([
                json.dumps({
                    'document_id': 'a', 'title': 'A', 'page_count': 2,
                    'pages': [
                        {'page': 1, 'locator': 'p1', 'method': 'embedded-text',
                         'chars': 5, 'text': 'hello', 'flags': []},
                        {'page': 2, 'locator': 'p2', 'method': 'empty',
                         'chars': 0, 'text': '', 'flags': ['empty-text']},
                    ],
                    'ocr_attempts': [{'page': 2, 'usable': False}],
                }),
            ]))
            status = store_status(path)
            self.assertEqual(status['documents'], 1)
            self.assertEqual(status['pages'], 2)
            self.assertEqual(status['methods']['embedded-text'], 1)
            self.assertEqual(status['ocr_attempts'], 1)
            self.assertEqual(status['ocr_usable'], 0)


if __name__ == '__main__':
    unittest.main()
