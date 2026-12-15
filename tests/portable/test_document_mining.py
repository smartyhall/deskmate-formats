"""Portable tests for bounded page-level document mining.

These tests need no PDF engine and no archive: every fixture is a small ZIP or
plain file written into a temporary directory, so the corpus semantics can be
checked on any host.

The index tests are deliberately hostile. An index is only worth publishing if
it refuses a store that is stale, duplicated, foreign or inconsistent, so each
of those cases is asserted to fail rather than to degrade quietly.
"""

import hashlib
import json
import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.archive.document_mining import (
    MANIFEST_SCHEMA,
    STORE_SCHEMA,
    IdentityError,
    ManifestError,
    StoreError,
    binarize_grayscale,
    build_index,
    container_path,
    extract_document,
    group_pages,
    load_manifest,
    load_topics,
    manifest_identity,
    otsu_threshold,
    page_flags,
    store_status,
    text_pages,
    validate_store,
    verify,
    verify_index,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
FINDINGS_PATHS = (
    REPO_ROOT / 'docs' / 'research' / 'archival-findings-005.json',
    REPO_ROOT / 'docs' / 'research' / 'archival-findings-006.json',
)

# Which verification class may accompany which evidence class. A claim read
# from a shipped plain-text file is never a page-image observation, and a claim
# read from a page image is never machine text.
ALLOWED_VERIFICATION = {
    'source-text': {'exact-source-text'},
    'page-image': {'page-image-inspected'},
    'embedded-text': {'machine-text-only', 'page-image-inspected'},
    'ocr': {'machine-text-only', 'page-image-inspected'},
}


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


def pdf_document(document_id='doc-pdf', container_sha='a' * 64,
                 member='body.pdf'):
    """Manifest entry for a PDF; indexing never opens the container."""
    return {
        'id': document_id,
        'title': document_id + ' title',
        'kind': 'pdf',
        'container': {'path': document_id + '.zip', 'bytes': 10,
                      'sha256': container_sha},
        'member': member,
        'source_url': 'http://example.invalid/' + document_id,
    }


def pdf_page_records(count, text='the modem driver loads',
                     method='embedded-text'):
    return [{'page': number, 'locator': 'page %d' % number, 'method': method,
             'chars': len(text), 'text': text, 'flags': []}
            for number in range(1, count + 1)]


def group_page_records(document, bodies):
    records = []
    for number, name in enumerate(document['members'], start=1):
        text = bodies[name].decode('cp437')
        records.append({
            'page': number,
            'locator': '%s (lines 1-%d)' % (name, max(text.count('\n') + 1, 1)),
            'member': name,
            'member_sha256': sha256(bodies[name]),
            'method': 'source-text',
            'chars': len(text),
            'lines': text.count('\n') + 1,
            'text': text,
            'flags': [],
        })
    return records


def store_row(document, pages, **overrides):
    """A store record with the identity fields the manifest requires."""
    row = {
        'schema': STORE_SCHEMA,
        'document_id': document['id'],
        'title': document['title'],
        'kind': document['kind'],
        'container_path': document['container']['path'],
        'container_sha256': document['container']['sha256'],
        'page_count': len(pages),
        'pages': pages,
        'ocr_attempts': [],
    }
    members = list(document.get('members') or [])
    if members:
        row['members'] = members
    else:
        row['member'] = document.get('member')
        body = document.get('body') or {}
        row['body_sha256'] = body.get('sha256')
        row['body_bytes'] = body.get('bytes')
    row.update(overrides)
    return row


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

    def test_manifest_identity_ignores_notes_but_tracks_content(self):
        first = manifest_for([pdf_document()])
        annotated = manifest_for([dict(pdf_document(), notes='rewritten')])
        self.assertEqual(manifest_identity(first), manifest_identity(annotated))
        replaced = manifest_for([pdf_document(container_sha='b' * 64)])
        self.assertNotEqual(manifest_identity(first), manifest_identity(replaced))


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

    def test_extract_records_the_manifest_digest_it_was_run_under(self):
        with TemporaryDirectory() as directory:
            document = text_document(directory, 'a.txt', b'modem')
            manifest = manifest_for([document])
            digest = manifest_identity(manifest)
            row = extract_document(document, directory,
                                   Path(directory) / 'rasters', False, 2000,
                                   'en-US', manifest_sha256=digest)
            self.assertEqual(row['manifest_sha256'], digest)


class BinarizationTests(unittest.TestCase):
    """Two-tone controls: the Otsu threshold stays in the dark class."""

    def test_black_white_two_tone_keeps_threshold_pixels_dark(self):
        samples = bytes([0] * 20 + [255] * 80)
        threshold = otsu_threshold(samples)
        self.assertEqual(threshold, 0)
        binary = binarize_grayscale(samples, threshold)
        self.assertEqual(binary, bytes([0] * 20 + [255] * 80))
        self.assertEqual(sum(1 for value in binary if value == 0), 20)

    def test_intermediate_grayscale_two_tone_keeps_threshold_pixels_dark(self):
        samples = bytes([40] * 20 + [220] * 80)
        threshold = otsu_threshold(samples)
        self.assertEqual(threshold, 40)
        binary = binarize_grayscale(samples, threshold)
        self.assertEqual(binary, bytes([0] * 20 + [255] * 80))
        self.assertEqual(sum(1 for value in binary if value == 0), 20)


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


class StoreBindingTests(unittest.TestCase):
    def setUp(self):
        self.manifest = manifest_for([pdf_document()])
        self.document = self.manifest['documents'][0]
        self.rows = [store_row(self.document, pdf_page_records(2))]

    def test_accepts_a_store_that_matches_the_manifest(self):
        ordered = validate_store(self.manifest, self.rows)
        self.assertEqual([row['document_id'] for row in ordered], ['doc-pdf'])

    def test_accepts_a_record_carrying_the_manifest_digest(self):
        digest = manifest_identity(self.manifest)
        rows = [store_row(self.document, pdf_page_records(2),
                          manifest_sha256=digest)]
        self.assertEqual(len(validate_store(self.manifest, rows)), 1)

    def test_returns_records_in_manifest_order(self):
        documents = [pdf_document('doc-a'), pdf_document('doc-b')]
        manifest = manifest_for(documents)
        rows = [store_row(documents[1], pdf_page_records(1)),
                store_row(documents[0], pdf_page_records(1))]
        ordered = validate_store(manifest, rows)
        self.assertEqual([row['document_id'] for row in ordered],
                         ['doc-a', 'doc-b'])

    def test_refuses_a_container_hash_mismatch(self):
        rows = [store_row(self.document, pdf_page_records(2),
                          container_sha256='b' * 64)]
        with self.assertRaisesRegex(StoreError, 'container SHA-256'):
            validate_store(self.manifest, rows)

    def test_refuses_a_stale_record(self):
        rows = [store_row(self.document, pdf_page_records(2),
                          manifest_sha256='c' * 64)]
        with self.assertRaisesRegex(StoreError, 'stale'):
            validate_store(self.manifest, rows)

    def test_refuses_a_foreign_document(self):
        rows = self.rows + [store_row(pdf_document('doc-ghost'),
                                      pdf_page_records(1))]
        with self.assertRaisesRegex(StoreError, 'not in the manifest'):
            validate_store(self.manifest, rows)

    def test_refuses_a_duplicate_record(self):
        rows = self.rows + [store_row(self.document, pdf_page_records(2))]
        with self.assertRaisesRegex(StoreError, 'duplicate'):
            validate_store(self.manifest, rows)

    def test_refuses_a_missing_document(self):
        documents = [pdf_document('doc-a'), pdf_document('doc-b')]
        manifest = manifest_for(documents)
        rows = [store_row(documents[0], pdf_page_records(1))]
        with self.assertRaisesRegex(StoreError, 'no store record'):
            validate_store(manifest, rows)

    def test_refuses_a_page_count_mismatch(self):
        rows = [store_row(self.document, pdf_page_records(2), page_count=3)]
        with self.assertRaisesRegex(StoreError, 'page_count'):
            validate_store(self.manifest, rows)

    def test_refuses_a_gapped_page_inventory(self):
        pages = pdf_page_records(2)
        pages[1]['page'] = 7
        with self.assertRaisesRegex(StoreError, 'without gaps'):
            validate_store(self.manifest,
                           [store_row(self.document, pages)])

    def test_refuses_a_duplicate_locator(self):
        pages = pdf_page_records(2)
        pages[1]['locator'] = 'page 1'
        with self.assertRaisesRegex(StoreError, 'locators are not unique'):
            validate_store(self.manifest,
                           [store_row(self.document, pages)])

    def test_refuses_a_locator_that_contradicts_its_page(self):
        pages = pdf_page_records(2)
        pages[0]['locator'] = 'page 99'
        with self.assertRaisesRegex(StoreError, 'does not describe its page'):
            validate_store(self.manifest,
                           [store_row(self.document, pages)])

    def test_refuses_an_unknown_store_schema(self):
        rows = [store_row(self.document, pdf_page_records(2),
                          schema='deskmate-document-text/0')]
        with self.assertRaisesRegex(StoreError, 'schema'):
            validate_store(self.manifest, rows)

    def test_refuses_an_unknown_text_method(self):
        pages = pdf_page_records(2)
        pages[0]['method'] = 'guess'
        with self.assertRaisesRegex(StoreError, 'unknown text method'):
            validate_store(self.manifest,
                           [store_row(self.document, pages)])

    def test_refuses_source_text_attributed_to_a_pdf_page(self):
        pages = pdf_page_records(2, method='source-text')
        with self.assertRaisesRegex(StoreError, 'cannot be plain source text'):
            validate_store(self.manifest,
                           [store_row(self.document, pages)])

    def test_refuses_a_group_whose_members_are_out_of_order(self):
        with TemporaryDirectory() as directory:
            document = text_document(
                directory, 'g.zip', b'',
                members={'A.H': b'int a;', 'B.H': b'int b;'})
            document['member_digests'] = {'A.H': sha256(b'int a;'),
                                          'B.H': sha256(b'int b;')}
            manifest = manifest_for([document])
            pages = group_page_records(document, {'A.H': b'int a;',
                                                  'B.H': b'int b;'})
            row = store_row(document, pages, members=['B.H', 'A.H'])
            with self.assertRaisesRegex(StoreError, 'out of order|members'):
                validate_store(manifest, [row])

    def test_refuses_a_member_digest_mismatch(self):
        with TemporaryDirectory() as directory:
            document = text_document(
                directory, 'g.zip', b'',
                members={'A.H': b'int a;', 'B.H': b'int b;'})
            document['member_digests'] = {'A.H': sha256(b'int a;'),
                                          'B.H': sha256(b'int b;')}
            manifest = manifest_for([document])
            pages = group_page_records(document, {'A.H': b'int a;',
                                                  'B.H': b'int b;'})
            pages[0]['member_sha256'] = '0' * 64
            with self.assertRaisesRegex(StoreError, 'member SHA-256'):
                validate_store(manifest, [store_row(document, pages)])

    def test_refuses_a_multi_page_single_body_text_document(self):
        with TemporaryDirectory() as directory:
            document = text_document(directory, 'a.txt', b'modem')
            pages = text_pages(b'modem') + text_pages(b'again')
            pages[1]['page'] = 2
            pages[1]['locator'] = 'lines 1-3'
            with self.assertRaisesRegex(StoreError, 'exactly one page'):
                validate_store(manifest_for([document]),
                               [store_row(document, pages)])


class IndexTests(unittest.TestCase):
    def setUp(self):
        self.manifest = manifest_for([pdf_document()])
        self.document = self.manifest['documents'][0]
        self.rows = [store_row(self.document, pdf_page_records(2))]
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
        self.assertEqual(topic['hits_total'], 2)
        hit = topic['hits'][0]
        self.assertEqual(hit['document_id'], 'doc-pdf')
        self.assertEqual(hit['page'], 1)
        self.assertEqual(hit['evidence'], 'embedded-text')
        self.assertTrue(hit['verification_required'])
        self.assertEqual(index['corpus']['pages'], 2)
        self.assertEqual(index['corpus']['pages_with_text'], 2)

    def test_output_is_locator_only_by_default(self):
        index = build_index(self.manifest, self.rows, self.topics, 10)
        self.assertTrue(index['locators_only'])
        for hit in index['topics'][0]['hits']:
            self.assertNotIn('match_excerpt', hit)

    def test_private_excerpts_need_an_explicit_request(self):
        index = build_index(self.manifest, self.rows, self.topics, 10,
                            include_excerpts=True)
        self.assertFalse(index['locators_only'])
        self.assertIn('modem', index['topics'][0]['hits'][0]['match_excerpt'])

    def test_provenance_binds_manifest_and_store(self):
        index = build_index(self.manifest, self.rows, self.topics, 10,
                            store_digest='e' * 64)
        provenance = index['provenance']
        self.assertEqual(provenance['manifest']['digest'],
                         manifest_identity(self.manifest))
        self.assertEqual(provenance['manifest']['documents'], 1)
        self.assertEqual(provenance['store']['digest'], 'e' * 64)
        self.assertEqual(provenance['store']['manifest_binding'],
                         'content-identities')
        document = provenance['documents'][0]
        self.assertEqual(document['container_path'], self.document['container']['path'])
        self.assertEqual(document['container_sha256'],
                         self.document['container']['sha256'])
        self.assertEqual(document['page_count'], 2)
        self.assertEqual(document['member'], 'body.pdf')

    def test_provenance_records_a_digest_binding(self):
        digest = manifest_identity(self.manifest)
        rows = [store_row(self.document, pdf_page_records(2),
                          manifest_sha256=digest)]
        index = build_index(self.manifest, rows, self.topics, 10)
        self.assertEqual(index['provenance']['store']['manifest_binding'],
                         'manifest-digest')

    def test_refuses_to_index_an_unbound_store(self):
        rows = [store_row(self.document, pdf_page_records(2),
                          container_sha256='b' * 64)]
        with self.assertRaises(StoreError):
            build_index(self.manifest, rows, self.topics, 10)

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
        pages = pdf_page_records(3, text='modem')
        rows = [store_row(self.document, pages)]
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


class VerifyIndexTests(unittest.TestCase):
    def setUp(self):
        self.manifest = manifest_for([pdf_document()])
        self.document = self.manifest['documents'][0]
        self.rows = [store_row(self.document, pdf_page_records(2))]
        self.topics = [{
            'id': 'telecom',
            'title': 'Telecommunications',
            'query': 'modem',
            'require': 'modem',
        }]
        self.index = build_index(self.manifest, self.rows, self.topics, 5,
                                 store_digest='e' * 64)

    def test_accepts_an_index_it_built(self):
        self.assertEqual(
            verify_index(self.index, self.manifest, store_digest='e' * 64,
                         store_rows=self.rows),
            [])

    def test_refuses_an_index_from_another_manifest(self):
        other = manifest_for([pdf_document(container_sha='b' * 64)])
        problems = verify_index(self.index, other)
        self.assertTrue(any('manifest digest' in item for item in problems))

    def test_refuses_an_index_from_another_store(self):
        problems = verify_index(self.index, self.manifest, store_digest='0' * 64)
        self.assertTrue(any('store' in item for item in problems))

    def test_refuses_a_tampered_document_identity(self):
        index = json.loads(json.dumps(self.index))
        index['provenance']['documents'][0]['container_sha256'] = 'c' * 64
        problems = verify_index(index, self.manifest)
        self.assertTrue(any('container digest' in item for item in problems))

    def test_refuses_excerpts_unless_they_are_allowed(self):
        index = build_index(self.manifest, self.rows, self.topics, 5,
                            include_excerpts=True)
        self.assertTrue(verify_index(index, self.manifest))
        self.assertEqual(verify_index(index, self.manifest,
                                      allow_excerpts=True), [])

    def test_refuses_an_index_that_does_not_declare_locators_only(self):
        index = json.loads(json.dumps(self.index))
        del index['locators_only']
        problems = verify_index(index, self.manifest)
        self.assertTrue(any('locator-only' in item for item in problems))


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


class FindingsFileTests(unittest.TestCase):
    """Every committed findings file must keep evidence and verification apart."""

    def setUp(self):
        self.bundles = [
            (path.name, json.loads(path.read_text(encoding='utf-8')))
            for path in FINDINGS_PATHS
        ]

    def test_every_locator_declares_a_compatible_verification(self):
        for name, findings in self.bundles:
            for finding in findings['findings']:
                for locator in finding['documents']:
                    with self.subTest(bundle=name, finding=finding['id']):
                        self.assertIn(locator['evidence'], ALLOWED_VERIFICATION)
                        self.assertIn(locator['verification'],
                                      ALLOWED_VERIFICATION[locator['evidence']],
                                      f'{finding["id"]}: {locator["evidence"]} '
                                      f'cannot be verified as '
                                      f'{locator["verification"]}')

    def test_finding_ids_are_unique(self):
        for name, findings in self.bundles:
            ids = [finding['id'] for finding in findings['findings']]
            with self.subTest(bundle=name):
                self.assertEqual(len(ids), len(set(ids)))

    def test_every_finding_has_a_locator(self):
        for name, findings in self.bundles:
            for finding in findings['findings']:
                with self.subTest(bundle=name, finding=finding['id']):
                    self.assertTrue(finding['documents'], finding['id'])
                    for locator in finding['documents']:
                        self.assertTrue(locator['locator'], finding['id'])

    def test_finding_level_classes_match_their_locators(self):
        for name, findings in self.bundles:
            for finding in findings['findings']:
                used = {locator['verification']
                        for locator in finding['documents']}
                with self.subTest(bundle=name, finding=finding['id']):
                    self.assertEqual(set(finding['verification']), used,
                                     finding['id'])

    def test_both_campaigns_are_covered(self):
        """A regression that dropped a file from the tuple would hide it."""
        names = {name for name, _ in self.bundles}
        self.assertEqual(names, {'archival-findings-005.json',
                                 'archival-findings-006.json'})


if __name__ == '__main__':
    unittest.main()
