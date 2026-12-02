"""Portable checks for the campaign 006 runtime-services publication.

The published files are a small, self-referential set: a corpus manifest states
which documents and pages were mined, an index binds topic hits to those pages,
a findings file binds claims to locators and evidence classes, and a crosswalk
binds documented findings to project claims and to a discriminating test. Each
file is worthless if it drifts from the others, so these tests check agreement
rather than content.

Nothing here needs the archive, the private store, a PDF engine or Dorado: every
assertion is about committed metadata.
"""

import json
import re
import unittest
from pathlib import Path

from tools.archive.document_mining import MANIFEST_SCHEMA, manifest_identity

REPO_ROOT = Path(__file__).resolve().parents[2]
RESEARCH = REPO_ROOT / 'docs' / 'research'
MANIFEST_PATH = RESEARCH / 'archival-research-006-corpus.json'
INDEX_PATH = RESEARCH / 'archival-evidence-index-006.json'
FINDINGS_PATH = RESEARCH / 'archival-findings-006.json'
CROSSWALK_PATH = RESEARCH / 'archival-runtime-services-crosswalk-006.json'
REPORT_PATH = RESEARCH / 'archival-research-006-20261202.md'

# Which verification class may accompany which evidence class. A claim read
# from a shipped plain-text file is never a page-image observation, a claim read
# from a page image is never machine text, and OCR is never anything better than
# machine text until a page check says otherwise.
ALLOWED_VERIFICATION = {
    'source-text': {'exact-source-text'},
    'page-image': {'page-image-inspected'},
    'embedded-text': {'machine-text-only', 'page-image-inspected'},
    'ocr': {'machine-text-only', 'page-image-inspected'},
}

FINDING_CLASSES = {'newly-established', 'corroborating', 'contradiction',
                   'provisional'}

# Keys that would mean document text had been copied into a published file. The
# campaign publishes locators and paraphrase, never manual wording.
# 'body' is not listed: the corpus manifest uses it for an opaque container
# identity (bytes and SHA-256), not for document content.
FORBIDDEN_KEYS = {'text', 'excerpt', 'snippet', 'match', 'content', 'ocr_text'}

RELATIONS = {'resolves', 'supports', 'refines', 'contradicts', 'unresolved'}
AREAS = {'database', 'fonts', 'communications', 'loading'}

PAGE_LOCATOR = re.compile(r'^page (\d+)\b')


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def walk(node):
    """Yield every dict in a nested structure."""
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)


class PublishedFilesAreLocatorOnly(unittest.TestCase):
    """No published metadata file may carry document text."""

    def test_no_published_file_carries_document_text(self):
        for path in (MANIFEST_PATH, INDEX_PATH, FINDINGS_PATH, CROSSWALK_PATH):
            self.assertTrue(path.is_file(), path)
            data = load(path)
            # A lead's 'text' is the campaign's own next-step prose, not a
            # quotation; it is excluded here and checked separately below.
            data = {key: value for key, value in data.items() if key != 'leads'}
            for node in walk(data):
                for key in node:
                    self.assertNotIn(key, FORBIDDEN_KEYS,
                                     f'{path.name} carries a {key!r} field')

    def test_leads_are_our_own_prose_and_carry_no_locator(self):
        for lead in load(FINDINGS_PATH).get('leads', []):
            self.assertTrue(lead['text'], lead['id'])
            self.assertNotIn('documents', lead, lead['id'])
            self.assertNotIn('locator', lead, lead['id'])

    def test_index_declares_itself_locator_only(self):
        index = load(INDEX_PATH)
        self.assertIs(index['locators_only'], True)
        self.assertTrue(index['caution'])

    def test_index_hits_are_locators_with_an_evidence_class(self):
        index = load(INDEX_PATH)
        for topic in index['topics']:
            self.assertTrue(topic['hits'], topic['id'])
            for hit in topic['hits']:
                self.assertIn(hit['evidence'], ALLOWED_VERIFICATION, topic['id'])
                self.assertTrue(hit['locator'], topic['id'])
                self.assertGreaterEqual(int(hit['page']), 1, topic['id'])

    def test_index_reports_more_hits_than_it_returns_where_capped(self):
        index = load(INDEX_PATH)
        for topic in index['topics']:
            self.assertLessEqual(topic['hits_returned'], topic['hits_total'],
                                 topic['id'])
            self.assertEqual(len(topic['hits']), topic['hits_returned'],
                             topic['id'])


class CorpusManifestAgreement(unittest.TestCase):
    """The index must describe the manifest it claims to have been built from."""

    def setUp(self):
        self.manifest = load(MANIFEST_PATH)
        self.index = load(INDEX_PATH)
        self.documents = {doc['id']: doc for doc in self.manifest['documents']}

    def test_manifest_schema_and_identities_are_unique(self):
        self.assertEqual(self.manifest['schema'], MANIFEST_SCHEMA)
        ids = [doc['id'] for doc in self.manifest['documents']]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), 11)

    def test_index_bound_to_this_manifest(self):
        manifest = self.index['provenance']['manifest']
        self.assertEqual(manifest['digest'], manifest_identity(self.manifest))
        self.assertEqual(manifest['documents'], len(self.documents))
        self.assertEqual(manifest['campaign'], self.manifest['campaign'])
        self.assertEqual(self.index['provenance']['store']['manifest_binding'],
                         'content-identities')

    def test_index_corpus_counts_match_the_manifest_documents(self):
        pages = sum(int(doc['page_count'])
                    for doc in self.index['provenance']['documents'])
        self.assertEqual(pages, self.index['corpus']['pages'])
        self.assertEqual(self.index['corpus']['documents'], len(self.documents))
        for document in self.index['provenance']['documents']:
            self.assertIn(document['document_id'], self.documents)
            self.assertTrue(document['container_sha256'])
        self.assertGreater(pages, 0)

    def test_the_include_group_shares_the_header_container(self):
        """The 006 extension must be the same archive, not a lookalike copy."""
        headers = self.documents['sdk-api-headers']
        includes = self.documents['sdk-api-includes']
        self.assertEqual(headers['container']['sha256'],
                         includes['container']['sha256'])
        self.assertEqual(len(includes['members']), 13)
        self.assertTrue(all(name.upper().endswith('.INC')
                            for name in includes['members']))

    def test_every_document_records_public_provenance(self):
        for document in self.manifest['documents']:
            self.assertTrue(document['container']['sha256'], document['id'])
            self.assertTrue(document['container']['path'], document['id'])
            self.assertTrue(document['source_url'].startswith('http'), document['id'])
            self.assertTrue(document.get('edition'), document['id'])


class FindingsAgreement(unittest.TestCase):
    """Findings must stay bound to real pages and to their own evidence classes."""

    def setUp(self):
        self.findings = load(FINDINGS_PATH)
        self.index = load(INDEX_PATH)
        self.manifest = load(MANIFEST_PATH)
        self.documents = {doc['id']: doc for doc in self.manifest['documents']}
        self.page_counts = {
            doc['document_id']: doc['page_count']
            for doc in self.index['provenance']['documents']
        }

    def test_schema_and_required_sections(self):
        self.assertEqual(self.findings['schema'], 'deskmate-archival-findings/2')
        self.assertTrue(self.findings['caution'])
        self.assertTrue(self.findings['locator_policy'])
        self.assertTrue(self.findings['findings'])

    def test_finding_ids_are_unique_and_continue_campaign_005(self):
        ids = [finding['id'] for finding in self.findings['findings']]
        self.assertEqual(len(ids), len(set(ids)))
        numbers = sorted(int(name[1:]) for name in ids)
        self.assertEqual(numbers, list(range(13, 13 + len(numbers))))

    def test_every_locator_names_a_manifest_document(self):
        for finding in self.findings['findings']:
            self.assertTrue(finding['documents'], finding['id'])
            for locator in finding['documents']:
                self.assertIn(locator['document_id'], self.documents, finding['id'])
                self.assertTrue(locator['locator'].strip(), finding['id'])

    def test_page_locators_stay_inside_the_document_page_count(self):
        for finding in self.findings['findings']:
            for locator in finding['documents']:
                match = PAGE_LOCATOR.match(locator['locator'])
                if not match:
                    continue
                document = locator['document_id']
                self.assertIn(document, self.page_counts, finding['id'])
                self.assertLessEqual(int(match.group(1)),
                                     self.page_counts[document],
                                     f'{finding["id"]} points past the end of {document}')

    def test_every_locator_declares_a_compatible_verification(self):
        for finding in self.findings['findings']:
            for locator in finding['documents']:
                self.assertIn(locator['evidence'], ALLOWED_VERIFICATION)
                self.assertIn(locator['verification'],
                              ALLOWED_VERIFICATION[locator['evidence']],
                              f'{finding["id"]}: {locator["evidence"]} cannot '
                              f'be verified as {locator["verification"]}')

    def test_finding_level_classes_match_their_locators(self):
        for finding in self.findings['findings']:
            used = {locator['verification'] for locator in finding['documents']}
            self.assertEqual(set(finding['verification']), used, finding['id'])

    def test_plain_text_claims_are_never_called_page_observations(self):
        """A source-text locator may not be reported as an inspected page."""
        for finding in self.findings['findings']:
            for locator in finding['documents']:
                if locator['evidence'] == 'source-text':
                    self.assertEqual(locator['verification'],
                                     'exact-source-text', finding['id'])

    def test_contradictions_name_at_least_two_documents(self):
        for finding in self.findings['findings']:
            self.assertIn(finding['class'], FINDING_CLASSES, finding['id'])
            if finding['class'] == 'contradiction':
                self.assertGreaterEqual(len(finding['documents']), 2, finding['id'])

    def test_findings_carry_no_invented_native_observation(self):
        """This campaign ran nothing; no finding may claim a measurement."""
        for finding in self.findings['findings']:
            for key in ('measured', 'native_observation', 'experiment_result'):
                self.assertNotIn(key, finding, finding['id'])


class CrosswalkAgreement(unittest.TestCase):
    """The crosswalk must resolve to real findings and real project paths."""

    def setUp(self):
        self.crosswalk = load(CROSSWALK_PATH)
        self.findings = {finding['id'] for finding in load(FINDINGS_PATH)['findings']}

    def test_schema_relations_and_caution(self):
        self.assertEqual(self.crosswalk['schema'],
                         'deskmate-runtime-services-crosswalk/1')
        self.assertTrue(self.crosswalk['caution'])
        self.assertEqual(set(self.crosswalk['relations']), RELATIONS)

    def test_entry_ids_are_unique(self):
        ids = [entry['id'] for entry in self.crosswalk['entries']]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(ids)

    def test_every_entry_is_complete(self):
        for entry in self.crosswalk['entries']:
            self.assertIn(entry['area'], AREAS, entry['id'])
            self.assertIn(entry['relation'], RELATIONS, entry['id'])
            self.assertTrue(entry['question'].endswith('?'), entry['id'])
            self.assertTrue(entry['documented_position'], entry['id'])
            self.assertTrue(entry['interpretation'], entry['id'])

    def test_findings_exist_and_cover_every_published_finding(self):
        covered = set()
        for entry in self.crosswalk['entries']:
            self.assertTrue(entry['documented_findings'], entry['id'])
            for name in entry['documented_findings']:
                self.assertIn(name, self.findings, entry['id'])
                covered.add(name)
        self.assertEqual(covered, self.findings)

    def test_project_references_exist_in_the_repository(self):
        for entry in self.crosswalk['entries']:
            self.assertTrue(entry['project_reference'], entry['id'])
            for reference in entry['project_reference']:
                path = REPO_ROOT / reference['path']
                self.assertTrue(path.is_file(), f'{entry["id"]}: {reference["path"]}')
                self.assertTrue(reference['what'], entry['id'])

    def test_every_entry_states_a_discriminating_test_and_both_outcomes(self):
        for entry in self.crosswalk['entries']:
            experiment = entry['discriminating_experiment']
            for key in ('design', 'requires', 'if_supported', 'if_refuted',
                        'authority'):
                self.assertTrue(experiment[key], f'{entry["id"]}: {key}')
            self.assertNotEqual(experiment['if_supported'],
                                experiment['if_refuted'], entry['id'])

    def test_interpretation_is_labelled_as_such(self):
        self.assertIn('interpretation', self.crosswalk['caution'].lower())


class ReportAccountsForTheCampaign(unittest.TestCase):
    """The report must mention every finding and every open contradiction."""

    def test_report_exists_and_names_each_finding(self):
        text = REPORT_PATH.read_text(encoding='utf-8')
        for finding in load(FINDINGS_PATH)['findings']:
            self.assertIn(finding['id'], text, finding['id'])

    def test_report_links_the_published_artifacts(self):
        text = REPORT_PATH.read_text(encoding='utf-8')
        for name in ('archival-runtime-services-crosswalk-006.json',
                     'archival-evidence-index-006.json',
                     'archival-research-006-topics.json'):
            self.assertIn(name, text)

    def test_report_states_the_no_emulator_limit(self):
        text = REPORT_PATH.read_text(encoding='utf-8').lower()
        self.assertIn('no emulator', text)
        self.assertIn('machine-text-only', text)


CHECKED_VERIFICATIONS = {'page-image-inspected', 'exact-source-text'}
CORRECTION_RECEIPT_PATH = (
    REPO_ROOT / 'docs' / 'evidence' / 'agent-usage'
    / 'freebuff-archival-research-006-20261202-review-corrections.json')
COMPLETION_RECEIPT_PATH = (
    REPO_ROOT / 'docs' / 'evidence' / 'agent-usage'
    / 'freebuff-archival-research-006-20261202-completion.json')
TOPICS_PATH = RESEARCH / 'archival-research-006-topics.json'


def finding(name):
    for item in load(FINDINGS_PATH)['findings']:
        if item['id'] == name:
            return item
    raise AssertionError(f'no finding {name}')


def crosswalk_entry(name):
    for item in load(CROSSWALK_PATH)['entries']:
        if item['id'] == name:
            return item
    raise AssertionError(f'no crosswalk entry {name}')


class FindingClassesFollowTheEvidence(unittest.TestCase):
    """A claim resting on machine text is never published as established."""

    def test_newly_established_findings_cite_only_checked_locators(self):
        for item in load(FINDINGS_PATH)['findings']:
            if item['class'] != 'newly-established':
                continue
            used = {locator['verification'] for locator in item['documents']}
            self.assertEqual(used - CHECKED_VERIFICATIONS, set(), item['id'])
            self.assertEqual(item['support']['provisional'], [], item['id'])

    def test_machine_text_makes_a_finding_provisional(self):
        for item in load(FINDINGS_PATH)['findings']:
            if item['class'] not in ('newly-established', 'provisional'):
                continue
            used = {locator['verification'] for locator in item['documents']}
            self.assertEqual(item['class'] == 'provisional',
                             'machine-text-only' in used, item['id'])

    def test_support_split_matches_the_locators(self):
        for item in load(FINDINGS_PATH)['findings']:
            used = {locator['verification'] for locator in item['documents']}
            if used & CHECKED_VERIFICATIONS:
                self.assertTrue(item['support']['established'], item['id'])
            else:
                self.assertEqual(item['support']['established'], [], item['id'])
            if item['class'] == 'provisional':
                self.assertTrue(item['support']['provisional'], item['id'])


class CalendarBranchIsRecordedInTheDocumentedDirection(unittest.TestCase):
    def test_positive_result_selects_nload(self):
        entry = crosswalk_entry('X13')
        self.assertEqual(
            entry['recorded_control_flow'],
            'Positive signed helper result selects 020C DM_EXEC_NLOAD_RES; '
            'otherwise 0206 DM_EXEC_LOAD_RES.')
        self.assertIn('020C', entry['interpretation'])
        self.assertIn('signed-positive', entry['interpretation'])
        self.assertNotIn('LOAD_RES when', entry['interpretation'])


class OpenQuestionsAreReconciled(unittest.TestCase):
    def setUp(self):
        self.crosswalk = load(CROSSWALK_PATH)
        self.receipt = load(CORRECTION_RECEIPT_PATH)
        self.report = REPORT_PATH.read_text(encoding='utf-8')
        self.completion = load(COMPLETION_RECEIPT_PATH)

    def test_receipt_names_exactly_the_unresolved_entries(self):
        unresolved = sorted(entry['id'] for entry in self.crosswalk['entries']
                            if entry['relation'] == 'unresolved')
        self.assertEqual(sorted(self.receipt['open_questions']), unresolved)
        self.assertEqual(self.receipt['open_leads'], ['L06'])

    def test_declared_relation_counts_match_the_entries(self):
        counted = {}
        for entry in self.crosswalk['entries']:
            counted[entry['relation']] = counted.get(entry['relation'], 0) + 1
        declared = self.crosswalk['revision']['relation_counts']
        for relation in self.crosswalk['relations']:
            self.assertEqual(declared[relation], counted.get(relation, 0),
                             relation)

    def test_report_and_completion_receipt_state_the_same_open_set(self):
        limits = self.completion['attribution_limits']
        self.assertIn('four', limits.lower())
        for entry_id in self.receipt['open_questions']:
            self.assertIn(entry_id, self.report, entry_id)
            self.assertIn(entry_id, limits, entry_id)
        self.assertIn('L06', self.report)
        self.assertIn('L06', limits)


class DisputedClaimsKeepTheirProvisionalClass(unittest.TestCase):
    def test_eighth_date_character_has_no_assigned_value(self):
        item = finding('F18')
        self.assertNotIn('YYYYDDD0', item['claim'])
        self.assertIn('does not identify', item['claim'])
        self.assertIn('NUL termination', item['notes'])

    def test_com_close_locator_is_named(self):
        locators = [locator['locator']
                    for locator in finding('F23')['documents']]
        self.assertTrue(any('com_close' in text for text in locators), locators)

    def test_telecom_and_host_locators_are_named(self):
        locators = {(locator['document_id'], locator['locator'])
                    for locator in finding('F27')['documents']}
        for page in ('page 210', 'page 212', 'page 215'):
            self.assertTrue(
                any(document == 'guide-to-tandy1000'
                    and text.startswith(page)
                    for document, text in locators),
                f'{page} missing from F27')


class TopicsAcceptTheirOwnIdentifiers(unittest.TestCase):
    def test_fixup_is_accepted_by_the_executive_topic(self):
        topics = load(TOPICS_PATH)
        topic = next(item for item in topics
                     if item['id'] == 'exec-interface-identifiers')
        self.assertIn('FIXUP', topic['query'])
        self.assertRegex(topic['require'], r'(?i)(^|\|)fixup($|\|)')
        published = next(item for item in load(INDEX_PATH)['topics']
                         if item['id'] == 'exec-interface-identifiers')
        self.assertEqual(published['require'], topic['require'])


if __name__ == '__main__':
    unittest.main()
