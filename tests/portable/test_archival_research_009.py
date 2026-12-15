"""Portable checks for the Archival Research 009 documentary campaign.

Campaign 009 reuses the 008 corpus by content identity and adds six documents.
These tests keep the committed metadata self-consistent: the manifest, topics,
locator-only index, reconciliation, findings, crosswalk, backlog, dialog
reference and report must agree, and no private text may appear in Git.

Nothing here opens a PDF, reads the private store or starts an emulator.
"""

import json
import re
import unittest
from pathlib import Path

from tools.archive.document_mining import MANIFEST_SCHEMA, manifest_identity

REPO_ROOT = Path(__file__).resolve().parents[2]
RESEARCH = REPO_ROOT / 'docs' / 'research'
AGENT_USAGE = REPO_ROOT / 'docs' / 'evidence' / 'agent-usage'

MANIFEST_PATH = RESEARCH / 'archival-research-009-corpus.json'
TOPICS_PATH = RESEARCH / 'archival-research-009-topics.json'
INDEX_PATH = RESEARCH / 'archival-evidence-index-009.json'
RECONCILIATION_PATH = RESEARCH / 'archival-research-009-reconciliation.json'
FINDINGS_PATH = RESEARCH / 'archival-findings-009.json'
CROSSWALK_PATH = RESEARCH / 'archival-runtime-services-crosswalk-009.json'
BACKLOG_PATH = RESEARCH / 'archival-research-009-backlog.json'
REPORT_PATH = RESEARCH / 'archival-research-009-20261215.md'
DIALOG_PATH = RESEARCH / 'archival-dialog-event-api-009.md'
PREDECESSOR_FINDINGS_PATH = RESEARCH / 'archival-findings-008.json'
EARLIER_FINDINGS_PATH = RESEARCH / 'archival-findings-006.json'
STARTUP_RECEIPT_PATH = AGENT_USAGE / 'freebuff-archival-research-009-20261215-startup.json'
COMPLETION_RECEIPT_PATH = AGENT_USAGE / 'freebuff-archival-research-009-20261215-completion.json'

ALLOWED_VERIFICATION = {
    'source-text': {'exact-source-text'},
    'page-image': {'page-image-inspected'},
    'embedded-text': {'machine-text-only', 'page-image-inspected'},
    'ocr': {'machine-text-only', 'page-image-inspected'},
}
FINDING_CLASSES = {'newly-established', 'corroborating', 'contradiction', 'provisional'}
RELATIONS = {'resolves', 'supports', 'refines', 'contradicts', 'unresolved'}
AREAS = {'database', 'printing', 'fonts', 'runtime', 'sound', 'files',
         'release-history', 'ecosystem', 'third-party', 'forms', 'input'}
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
                     DIALOG_PATH, STARTUP_RECEIPT_PATH, COMPLETION_RECEIPT_PATH):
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
        self.assertEqual(len(topics), 60)
        self.assertEqual([topic['id'] for topic in topics],
                         [topic['id'] for topic in index['topics']])


class CorpusAgreement(unittest.TestCase):
    def setUp(self):
        self.manifest = load(MANIFEST_PATH)
        self.index = load(INDEX_PATH)
        self.reconciliation = load(RECONCILIATION_PATH)
        self.documents = {doc['id']: doc for doc in self.manifest['documents']}

    def test_corpus_has_sixty_six_unique_documents(self):
        self.assertEqual(len(self.manifest['documents']), 66)
        ids = [doc['id'] for doc in self.manifest['documents']]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual({doc['id'] for doc in self.manifest['documents'][:60]},
                         {doc['id'] for doc in load(RESEARCH / 'archival-research-008-corpus.json')['documents']})

    def test_index_corpus_counts_match_manifest_and_reconciliation(self):
        corpus = self.index['corpus']
        recon = self.reconciliation['corpus']
        self.assertEqual(corpus['documents'], 66)
        self.assertEqual(corpus['pages'], 6712)
        self.assertEqual(corpus['pages_with_text'], 6557)
        self.assertEqual(corpus['pages_without_text'], 155)
        self.assertEqual(recon['documents'], corpus['documents'])
        self.assertEqual(recon['pages'], corpus['pages'])
        self.assertEqual(recon['pages_with_text'], corpus['pages_with_text'])
        self.assertEqual(recon['pages_without_text'], corpus['pages_without_text'])
        self.assertEqual(len(self.index['provenance']['documents']), 66)
        self.assertEqual(sum(doc['page_count'] for doc in self.index['provenance']['documents']),
                         corpus['pages'])

    def test_index_binds_this_manifest_and_content_identity_store(self):
        provenance = self.index['provenance']
        self.assertEqual(provenance['manifest']['digest'], manifest_identity(self.manifest))
        self.assertEqual(provenance['manifest']['documents'], 66)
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

    def test_reconciliation_has_inventory_duplicates_and_empty_pages(self):
        inventory = self.reconciliation['inventory']
        self.assertEqual(inventory['candidate_files'], 686)
        self.assertEqual(inventory['selected_containers'], 57)
        self.assertEqual(inventory['unselected_candidates'], 629)
        self.assertEqual(inventory['exact_duplicate_groups'], 35)
        self.assertEqual(inventory['files_in_duplicate_groups'], 70)
        self.assertEqual(inventory['redundant_copies'], 35)
        self.assertEqual(inventory['unhashed_files'], 4)
        recovery = self.reconciliation['recovery_009']
        self.assertEqual(recovery['pages_considered'], 94)
        self.assertEqual(recovery['states'],
                         {'blank-or-divider': 93, 'section-divider-text': 1,
                          'failed-extraction': 0})
        self.assertEqual(len(recovery['pages']), 14)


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
        self.earlier_ids = {item['id'] for item in
                            load(EARLIER_FINDINGS_PATH)['findings']}
        self.items = {finding['id']: finding for finding in self.findings['findings']}

    def test_finding_ids_are_unique_and_continue_008(self):
        ids = [finding['id'] for finding in self.findings['findings']]
        self.assertEqual(len(ids), len(set(ids)))
        numbers = sorted(int(name[1:]) for name in ids)
        self.assertEqual(numbers, list(range(61, 61 + len(numbers))))
        self.assertEqual(len(self.findings['findings']), 12)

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
        for name in ('F61', 'F62', 'F63', 'F64', 'F65', 'F66', 'F67', 'F68',
                     'F69', 'F70', 'F71', 'F72'):
            self.assertIn(name, self.items)
        self.assertEqual(self.items['F67']['class'], 'contradiction')
        self.assertEqual(self.items['F70']['class'], 'contradiction')
        self.assertEqual(self.items['F69']['class'], 'corroborating')
        self.assertEqual(self.items['F72']['class'], 'newly-established')

    def test_prior_updates_reference_existing_006_or_008_findings(self):
        updates = self.findings['prior_finding_updates']
        self.assertEqual(len(updates), 11)
        for name, update in updates.items():
            self.assertIn(name, self.predecessor_ids | self.earlier_ids, name)
            self.assertTrue(update['status'], name)
            self.assertTrue(update['update'], name)
            self.assertTrue(update['locators'], name)

    def test_report_mentions_every_finding_and_the_limit(self):
        report = REPORT_PATH.read_text(encoding='utf-8')
        for name in self.items:
            self.assertIn(name, report, name)
        lowered = report.lower()
        self.assertIn('no emulator', lowered)
        for name in ('archival-research-009-corpus.json', 'archival-evidence-index-009.json',
                     'archival-research-009-backlog.json'):
            self.assertIn(name, report)


class CrosswalkAndBacklogAgreement(unittest.TestCase):
    def setUp(self):
        self.findings = load(FINDINGS_PATH)
        self.finding_ids = {item['id'] for item in self.findings['findings']}
        self.predecessor_ids = {item['id'] for item in load(PREDECESSOR_FINDINGS_PATH)['findings']}
        self.earlier_ids = {item['id'] for item in load(EARLIER_FINDINGS_PATH)['findings']}
        self.all_finding_ids = self.finding_ids | self.predecessor_ids | self.earlier_ids
        self.crosswalk = load(CROSSWALK_PATH)
        self.backlog = load(BACKLOG_PATH)
        self.manifest = load(MANIFEST_PATH)
        self.document_ids = {doc['id'] for doc in self.manifest['documents']}

    def test_crosswalk_ids_continue_008(self):
        ids = [entry['id'] for entry in self.crosswalk['entries']]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), 10)
        self.assertEqual(sorted(int(name[1:]) for name in ids),
                         list(range(30, 30 + len(ids))))

    def test_entries_are_well_formed_and_cover_all_new_findings(self):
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
        self.assertEqual(covered, self.finding_ids)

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

    def test_backlog_is_prioritized_and_references_findings(self):
        items = self.backlog['items']
        self.assertEqual(len(items), 9)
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
        self.assertEqual(len(self.backlog['closed_from_008']), 10)

    def test_dialog_reference_covers_the_actionable_sequence(self):
        text = DIALOG_PATH.read_text(encoding='utf-8')
        for token in ('dlg_run', 'DIALOG_BOX.return_value', 'CMP_NO_TAB',
                      'event_read', 'event_scan', 'event_purge', 'focus_index',
                      'CSRFORM.H', 'DIALOG-INPUT-001'):
            self.assertIn(token, text)


class ReceiptTests(unittest.TestCase):
    def test_receipts_use_schema_one_and_record_observed_metrics(self):
        for path, checkpoint in ((STARTUP_RECEIPT_PATH, 'startup'),
                                 (COMPLETION_RECEIPT_PATH, 'completion')):
            receipt = load(path)
            self.assertEqual(receipt['schema_version'], 1)
            self.assertEqual(receipt['provider'], 'Freebuff')
            self.assertEqual(receipt['campaign_id'], 'archival-research-009')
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
