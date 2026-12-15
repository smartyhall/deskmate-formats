"""Portable checks for the Archival Research 008 corpus expansion publication.

Campaign 008 extends the documented corpus and reuses the 006 extraction by content
identity. These tests keep the committed metadata self-consistent: the manifest,
topics, locator-only index, reconciliation, findings, crosswalk, backlog and report
must agree, and no private text may appear in Git. They also exercise the new
document_mining helpers for technical flags, content-identity reuse and the strict
recovery gate without needing the archive or a PDF engine.

Nothing here opens a PDF, reads the private store or starts an emulator.
"""

import json
import re
import unittest
from pathlib import Path

from tools.archive.document_mining import (
    MANIFEST_SCHEMA,
    TOOL_VERSION,
    find_reusable_row,
    manifest_identity,
    page_flags,
    recovery_usable,
    row_matches_document,
    select_recovered_text,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
RESEARCH = REPO_ROOT / 'docs' / 'research'
AGENT_USAGE = REPO_ROOT / 'docs' / 'evidence' / 'agent-usage'

MANIFEST_PATH = RESEARCH / 'archival-research-008-corpus.json'
TOPICS_PATH = RESEARCH / 'archival-research-008-topics.json'
INDEX_PATH = RESEARCH / 'archival-evidence-index-008.json'
RECONCILIATION_PATH = RESEARCH / 'archival-research-008-reconciliation.json'
FINDINGS_PATH = RESEARCH / 'archival-findings-008.json'
CROSSWALK_PATH = RESEARCH / 'archival-runtime-services-crosswalk-008.json'
BACKLOG_PATH = RESEARCH / 'archival-research-008-backlog.json'
REPORT_PATH = RESEARCH / 'archival-research-008-20261215.md'
PREDECESSOR_FINDINGS_PATH = RESEARCH / 'archival-findings-006.json'
STARTUP_RECEIPT_PATH = AGENT_USAGE / 'freebuff-archival-research-008-20261215-startup.json'
COMPLETION_RECEIPT_PATH = AGENT_USAGE / 'freebuff-archival-research-008-20261215-completion.json'

ALLOWED_VERIFICATION = {
    'source-text': {'exact-source-text'},
    'page-image': {'page-image-inspected'},
    'embedded-text': {'machine-text-only', 'page-image-inspected'},
    'ocr': {'machine-text-only', 'page-image-inspected'},
}
FINDING_CLASSES = {'newly-established', 'corroborating', 'contradiction', 'provisional'}
RELATIONS = {'resolves', 'supports', 'refines', 'contradicts', 'unresolved'}
AREAS = {'database', 'printing', 'fonts', 'runtime', 'sound', 'files',
         'release-history', 'ecosystem', 'third-party'}
PRIORITIES = {'P0', 'P1', 'P2'}
FORBIDDEN_KEYS = {'text', 'excerpt', 'snippet', 'match', 'content', 'ocr_text'}
PAGE_LOCATOR = re.compile(r'^page (\d+)\b')


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)


class PublishedFilesAreLocatorOnly(unittest.TestCase):
    def test_expected_files_exist_with_schemas(self):
        for path in (MANIFEST_PATH, TOPICS_PATH, INDEX_PATH, RECONCILIATION_PATH,
                     FINDINGS_PATH, CROSSWALK_PATH, BACKLOG_PATH, REPORT_PATH,
                     STARTUP_RECEIPT_PATH, COMPLETION_RECEIPT_PATH):
            self.assertTrue(path.is_file(), path)
        self.assertEqual(load(MANIFEST_PATH)['schema'], MANIFEST_SCHEMA)
        self.assertEqual(load(RECONCILIATION_PATH)['schema'], 'deskmate-archival-reconciliation/1')
        self.assertEqual(load(FINDINGS_PATH)['schema'], 'deskmate-archival-findings/1')
        self.assertEqual(load(CROSSWALK_PATH)['schema'], 'deskmate-runtime-services-crosswalk/1')
        self.assertEqual(load(BACKLOG_PATH)['schema'], 'deskmate-archival-backlog/1')

    def test_no_published_metadata_carries_document_text(self):
        for path in (MANIFEST_PATH, TOPICS_PATH, INDEX_PATH, RECONCILIATION_PATH,
                     FINDINGS_PATH, CROSSWALK_PATH, BACKLOG_PATH):
            data = load(path)
            if isinstance(data, dict):
                data = {key: value for key, value in data.items() if key != 'leads'}
            for node in walk(data):
                for key in node:
                    self.assertNotIn(key, FORBIDDEN_KEYS,
                                     f'{path.name} carries a {key!r} field')

    def test_index_declares_itself_locator_only(self):
        index = load(INDEX_PATH)
        self.assertIs(index['locators_only'], True)
        self.assertTrue(index['caution'])
        for topic in index['topics']:
            self.assertTrue(topic['hits'], topic['id'])
            self.assertEqual(len(topic['hits']), topic['hits_returned'], topic['id'])
            self.assertLessEqual(topic['hits_returned'], topic['hits_total'], topic['id'])
            for hit in topic['hits']:
                self.assertIn(hit['evidence'], ALLOWED_VERIFICATION, topic['id'])
                self.assertTrue(hit['locator'], topic['id'])
                self.assertGreaterEqual(int(hit['page']), 1, topic['id'])

    def test_topic_file_and_index_agree_on_topic_count(self):
        topics = load(TOPICS_PATH)
        index = load(INDEX_PATH)
        self.assertEqual(len(topics), 45)
        self.assertEqual([topic['id'] for topic in topics],
                         [topic['id'] for topic in index['topics']])


class CorpusAgreement(unittest.TestCase):
    def setUp(self):
        self.manifest = load(MANIFEST_PATH)
        self.index = load(INDEX_PATH)
        self.reconciliation = load(RECONCILIATION_PATH)
        self.documents = {doc['id']: doc for doc in self.manifest['documents']}

    def test_corpus_has_sixty_unique_documents(self):
        self.assertEqual(len(self.manifest['documents']), 60)
        ids = [doc['id'] for doc in self.manifest['documents']]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual({doc['id'] for doc in self.manifest['documents'][:11]},
                         {doc['id'] for doc in load(RESEARCH / 'archival-research-006-corpus.json')['documents']})

    def test_index_corpus_counts_match_manifest_and_reconciliation(self):
        corpus = self.index['corpus']
        recon = self.reconciliation['corpus']
        self.assertEqual(corpus['documents'], 60)
        self.assertEqual(corpus['pages'], 6141)
        self.assertEqual(corpus['pages_with_text'], 6026)
        self.assertEqual(corpus['pages_without_text'], 115)
        self.assertEqual(recon['documents'], corpus['documents'])
        self.assertEqual(recon['pages'], corpus['pages'])
        self.assertEqual(recon['pages_with_text'], corpus['pages_with_text'])
        self.assertEqual(recon['pages_without_text'], corpus['pages_without_text'])
        self.assertEqual(len(self.index['provenance']['documents']), 60)
        self.assertEqual(sum(doc['page_count'] for doc in self.index['provenance']['documents']),
                         corpus['pages'])

    def test_index_binds_this_manifest_and_content_identity_store(self):
        provenance = self.index['provenance']
        self.assertEqual(provenance['manifest']['digest'], manifest_identity(self.manifest))
        self.assertEqual(provenance['manifest']['documents'], 60)
        self.assertEqual(provenance['store']['manifest_binding'], 'content-identities')
        for item in provenance['documents']:
            self.assertIn(item['document_id'], self.documents)
            self.assertTrue(item['container_sha256'])

    def test_every_document_records_public_provenance(self):
        for document in self.manifest['documents']:
            self.assertTrue(document['container']['sha256'], document['id'])
            self.assertTrue(document['container']['path'], document['id'])
            self.assertTrue(document['source_url'].startswith('http'), document['id'])
            self.assertTrue(document.get('edition'), document['id'])

    def test_reconciliation_has_inventory_duplicates_and_recovery_states(self):
        inventory = self.reconciliation['inventory']
        self.assertEqual(inventory['candidate_files'], 686)
        self.assertEqual(inventory['exact_duplicate_groups'], 35)
        self.assertEqual(inventory['files_in_duplicate_groups'], 70)
        self.assertEqual(inventory['redundant_copies'], 35)
        self.assertEqual(len(inventory['unhashed_files']), 4)
        recovery = self.reconciliation['recovery_006']
        self.assertEqual(recovery['pages_considered'], 22)
        self.assertEqual(recovery['states'],
                         {'recovered': 1, 'blank-scan': 9, 'no-usable-text': 12})
        self.assertEqual(len(recovery['pages']), 22)


class FindingsAgreement(unittest.TestCase):
    def setUp(self):
        self.findings = load(FINDINGS_PATH)
        self.index = load(INDEX_PATH)
        self.manifest = load(MANIFEST_PATH)
        self.documents = {doc['id']: doc for doc in self.manifest['documents']}
        self.page_counts = {doc['document_id']: doc['page_count']
                            for doc in self.index['provenance']['documents']}
        self.predecessor_ids = {item['id'] for item in
                                load(PREDECESSOR_FINDINGS_PATH)['findings']}
        self.items = {finding['id']: finding for finding in self.findings['findings']}

    def test_finding_ids_are_unique_and_continue_007(self):
        ids = [finding['id'] for finding in self.findings['findings']]
        self.assertEqual(len(ids), len(set(ids)))
        numbers = sorted(int(name[1:]) for name in ids)
        self.assertEqual(numbers, list(range(43, 43 + len(numbers))))
        self.assertEqual(len(self.findings['findings']), 18)

    def test_every_locator_names_a_manifest_document_and_page_within_bounds(self):
        for finding in self.findings['findings']:
            self.assertTrue(finding['documents'], finding['id'])
            for locator in finding['documents']:
                self.assertIn(locator['document_id'], self.documents, finding['id'])
                self.assertTrue(locator['locator'].strip(), finding['id'])
                match = PAGE_LOCATOR.match(locator['locator'])
                if match:
                    self.assertIn(locator['document_id'], self.page_counts, finding['id'])
                    self.assertLessEqual(int(match.group(1)),
                                         self.page_counts[locator['document_id']],
                                         f'{finding["id"]} points past the end of the document')

    def test_every_locator_declares_a_compatible_verification(self):
        for finding in self.findings['findings']:
            for locator in finding['documents']:
                self.assertIn(locator['evidence'], ALLOWED_VERIFICATION)
                self.assertIn(locator['verification'],
                              ALLOWED_VERIFICATION[locator['evidence']],
                              f'{finding["id"]}: {locator["evidence"]} cannot be '
                              f'verified as {locator["verification"]}')

    def test_classes_match_locators_and_provisional_stays_unestablished(self):
        for finding in self.findings['findings']:
            self.assertIn(finding['class'], FINDING_CLASSES, finding['id'])
            used = {locator['verification'] for locator in finding['documents']}
            self.assertEqual(set(finding['verification']), used, finding['id'])
            if finding['class'] == 'newly-established':
                self.assertNotIn('machine-text-only', used, finding['id'])
                self.assertTrue(finding['support']['established'], finding['id'])
            if finding['class'] == 'provisional':
                self.assertTrue(finding['support']['provisional'], finding['id'])
            if finding['class'] == 'contradiction':
                self.assertGreaterEqual(len(finding['documents']), 2, finding['id'])

    def test_featured_findings_and_contradictions_are_covered(self):
        for name in ('F43', 'F44', 'F45', 'F46', 'F47', 'F48', 'F49', 'F50',
                     'F51', 'F52', 'F53', 'F54', 'F55', 'F56', 'F57', 'F58',
                     'F59', 'F60'):
            self.assertIn(name, self.items)
        self.assertEqual(self.items['F50']['class'], 'contradiction')
        self.assertEqual(self.items['F60']['class'], 'provisional')
        self.assertEqual(self.items['F46']['class'], 'newly-established')

    def test_prior_updates_reference_existing_006_findings(self):
        updates = self.findings['prior_finding_updates']
        self.assertTrue(updates)
        for name, update in updates.items():
            self.assertIn(name, self.predecessor_ids, name)
            self.assertTrue(update['status'], name)
            self.assertTrue(update['update'], name)
            self.assertTrue(update['locators'], name)

    def test_report_mentions_every_finding_and_the_limit(self):
        report = REPORT_PATH.read_text(encoding='utf-8')
        for name in self.items:
            self.assertIn(name, report, name)
        lowered = report.lower()
        self.assertIn('no emulator', lowered)
        self.assertIn('machine-text-only', lowered)
        for name in ('archival-research-008-corpus.json', 'archival-evidence-index-008.json',
                     'archival-research-008-backlog.json'):
            self.assertIn(name, report)


class CrosswalkAndBacklogAgreement(unittest.TestCase):
    def setUp(self):
        self.findings = load(FINDINGS_PATH)
        self.finding_ids = {item['id'] for item in self.findings['findings']}
        self.predecessor_ids = {item['id'] for item in load(PREDECESSOR_FINDINGS_PATH)['findings']}
        self.all_finding_ids = self.finding_ids | self.predecessor_ids
        self.crosswalk = load(CROSSWALK_PATH)
        self.backlog = load(BACKLOG_PATH)
        self.manifest = load(MANIFEST_PATH)
        self.document_ids = {doc['id'] for doc in self.manifest['documents']}

    def test_crosswalk_ids_continue_006(self):
        ids = [entry['id'] for entry in self.crosswalk['entries']]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), 13)
        self.assertEqual(sorted(int(name[1:]) for name in ids),
                         list(range(17, 17 + len(ids))))

    def test_entries_are_well_formed_and_cover_all_findings(self):
        covered = set()
        for entry in self.crosswalk['entries']:
            self.assertIn(entry['area'], AREAS, entry['id'])
            self.assertIn(entry['relation'], RELATIONS, entry['id'])
            self.assertTrue(entry['question'], entry['id'])
            self.assertTrue(entry['documented_position'], entry['id'])
            self.assertTrue(entry['interpretation'], entry['id'])
            self.assertTrue(entry['documented_findings'], entry['id'])
            for name in entry['documented_findings']:
                self.assertIn(name, self.all_finding_ids, entry['id'])
                covered.add(name)
        self.assertIn('F43', covered)
        self.assertIn('F49', covered)
        self.assertIn('F60', covered)

    def test_project_references_exist_and_tests_have_both_outcomes(self):
        for entry in self.crosswalk['entries']:
            self.assertTrue(entry['project_reference'], entry['id'])
            for reference in entry['project_reference']:
                self.assertTrue((REPO_ROOT / reference['path']).is_file(),
                                f'{entry["id"]}: {reference["path"]}')
                self.assertTrue(reference['what'], entry['id'])
            experiment = entry['discriminating_experiment']
            for key in ('design', 'requires', 'if_supported', 'if_refuted'):
                self.assertTrue(experiment[key], f'{entry["id"]}: {key}')
            self.assertNotEqual(experiment['if_supported'], experiment['if_refuted'],
                                entry['id'])

    def test_backlog_is_prioritized_and_references_crosswalk_subjects(self):
        items = self.backlog['items']
        self.assertGreaterEqual(len(items), 10)
        seen = set()
        for item in items:
            self.assertNotIn(item['id'], seen)
            seen.add(item['id'])
            self.assertIn(item['priority'], PRIORITIES, item['id'])
            self.assertTrue(item['question'], item['id'])
            self.assertTrue(item['next_step'], item['id'])
            self.assertTrue(item['basis_findings'], item['id'])
            for name in item['basis_findings']:
                self.assertIn(name, self.all_finding_ids, item['id'])
        self.assertEqual({item['priority'] for item in items}, PRIORITIES)


class ToolHelperTests(unittest.TestCase):
    def test_tool_version_and_technical_flags(self):
        self.assertEqual(TOOL_VERSION, '1.2.1')
        declaration = ('int db_open_table(DB far *pDb, UNSIGNED rec_num, '
                       'char *table_name);')
        flags = page_flags(declaration)
        self.assertIn('technical:api-declaration', flags)
        listing = '\n'.join([
            'MOV AX, 0206H',
            'PUSH DS',
            'INT 21H',
            'MOV DX, [SI+04H]',
            'CALL FAR PTR LOAD_RESOURCE',
            'RET',
            'NOP',
        ])
        self.assertIn('technical:assembly-listing', page_flags(listing))
        table = '\n'.join([
            'Name     Value   Size',
            'Alpha    0010    12',
            'Beta     0020    24',
            'Gamma    0030    36',
            'Delta    0040    48',
            'Epsilon  0050    60',
            'Zeta     0060    72',
        ]).replace('    ', '    ')
        table = '\n'.join(line.replace('  ', '    ') for line in table.splitlines())
        self.assertIn('technical:table-likely', page_flags(table))

    def test_recovery_gate_rejects_garbage_and_prefers_plain(self):
        self.assertFalse(recovery_usable(''))
        self.assertFalse(recovery_usable('....'))
        self.assertFalse(recovery_usable('A1 2B 3C ... 12'))
        self.assertFalse(recovery_usable('ab cd efgh'))  # too short
        self.assertTrue(recovery_usable('Beginning the Sample Session'))
        variants = {
            'plain': 'Beginning the Sample Session today',
            'stretch': 'A much longer but related sample session heading for testing',
            'r90': '',
            'binary': 'xy',
        }
        name, value = select_recovered_text(variants)
        self.assertEqual(name, 'stretch')
        self.assertEqual(value, variants['stretch'])
        self.assertEqual(select_recovered_text({'plain': '...', 'binary': '12'}), (None, None))

    def test_content_identity_reuse_is_independent_of_document_id(self):
        manifest = load(MANIFEST_PATH)
        document = dict(manifest['documents'][0])
        digest = document['container']['sha256']
        rows = [{
            'document_id': 'old-campaign-id',
            'title': 'old title',
            'kind': document['kind'],
            'container_sha256': digest,
            'members': document.get('members'),
            'member': document.get('member'),
            'body_sha256': (document.get('body') or {}).get('sha256'),
            'body_bytes': (document.get('body') or {}).get('bytes'),
            'page_count': 1,
            'pages': [{'page': 1}],
            'manifest_sha256': 'old-manifest',
        }]
        if document.get('members'):
            rows[0]['pages'] = [{'page': index + 1}
                                for index in range(len(document['members']))]
        self.assertTrue(row_matches_document(document, rows[0]))
        reused = find_reusable_row(document, rows)
        self.assertIsNotNone(reused)
        self.assertEqual(reused['document_id'], document['id'])
        self.assertNotIn('manifest_sha256', reused)
        rows[0]['container_sha256'] = '0' * 64
        self.assertFalse(row_matches_document(document, rows[0]))
        self.assertIsNone(find_reusable_row(document, rows))


class ReceiptTests(unittest.TestCase):
    def test_receipts_use_schema_one_and_record_observed_metrics(self):
        for path, checkpoint in ((STARTUP_RECEIPT_PATH, 'startup'),
                                 (COMPLETION_RECEIPT_PATH, 'completion')):
            receipt = load(path)
            self.assertEqual(receipt['schema_version'], 1)
            self.assertEqual(receipt['provider'], 'Freebuff')
            self.assertEqual(receipt['campaign_id'], 'archival-research-008')
            self.assertEqual(receipt['checkpoint'], checkpoint)
            self.assertIsNone(receipt['model'])
            self.assertIsNone(receipt['reasoning_effort'])
            self.assertTrue(receipt['execution_mode'])
            self.assertTrue(receipt['measurements'])
            self.assertTrue(any(item['value'] for item in receipt['measurements']))
            for measurement in receipt['measurements']:
                for key in ('name', 'value', 'unit', 'scope', 'semantics',
                            'observed_at', 'reset_boundary'):
                    self.assertIn(key, measurement)
            self.assertIn('token', receipt['attribution_limits'].lower())
            self.assertTrue(path.with_suffix(path.suffix + '.license').is_file())


if __name__ == '__main__':
    unittest.main()
