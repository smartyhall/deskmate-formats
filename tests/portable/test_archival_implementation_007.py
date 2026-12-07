"""Portable checks for the Archival Research 007 implementation publication.

Campaign 006 checked documentary agreement: a corpus manifest, an index, a
findings file and a crosswalk that had to describe each other. This campaign
publishes implementation-side evidence instead, so the checks are different in
kind even though they are the same in spirit: a finding may not cite an artifact
the evidence index does not identify, a "newly established" claim may not rest on
a documentary statement carried from 006, a negative result must say what it
scanned, and the crosswalk, the revision block and the report must agree about
which relations are still open.

Nothing here needs the archive, a Ghidra installation or a retained binary. Every
assertion is about committed metadata.
"""

import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
RESEARCH = REPO_ROOT / 'docs' / 'research'

FINDINGS_PATH = RESEARCH / 'archival-implementation-findings-007.json'
CROSSWALK_PATH = RESEARCH / 'archival-implementation-crosswalk-007.json'
EVIDENCE_PATH = RESEARCH / 'archival-implementation-evidence-007.json'
REPORT_PATH = RESEARCH / 'archival-research-007-20261207.md'
PREDECESSOR_PATH = RESEARCH / 'archival-runtime-services-crosswalk-006.json'

FINDINGS_SCHEMA = 'deskmate-archival-implementation-findings/1'
CROSSWALK_SCHEMA = 'deskmate-implementation-crosswalk/1'
EVIDENCE_SCHEMA = 'deskmate-implementation-evidence/1'

# An implementation finding may rest on decoded instructions, raw data, measured
# files, or a documentary statement carried from 006. Only the first three can
# make a claim newly established.
EVIDENCE_CLASSES = {'static-instruction', 'static-data', 'measured-file',
                    'documentary'}
IMPLEMENTATION_EVIDENCE = {'static-instruction', 'static-data', 'measured-file'}
FINDING_CLASSES = {'newly-established', 'negative', 'provisional'}
RELATIONS = {'resolves', 'supports', 'refines', 'contradicts', 'unresolved'}
AREAS = {'database', 'fonts', 'communications', 'loading'}

FIRST_FINDING_NUMBER = 32

# Keys that would mean bytes, listing or document text had been published.
# 'detail' and 'claim' are the campaign's own prose and are not listed.
FORBIDDEN_KEYS = {'text', 'excerpt', 'snippet', 'content', 'ocr_text', 'bytes',
                  'disassembly', 'listing', 'hexdump', 'raw'}

SHA256 = re.compile(r'^[0-9a-f]{64}$')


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
    def test_files_exist_and_declare_the_expected_schemas(self):
        self.assertEqual(load(FINDINGS_PATH)['schema'], FINDINGS_SCHEMA)
        self.assertEqual(load(CROSSWALK_PATH)['schema'], CROSSWALK_SCHEMA)
        self.assertEqual(load(EVIDENCE_PATH)['schema'], EVIDENCE_SCHEMA)
        self.assertTrue(REPORT_PATH.is_file())

    def test_no_published_file_carries_program_or_document_text(self):
        for path in (FINDINGS_PATH, CROSSWALK_PATH, EVIDENCE_PATH):
            data = load(path)
            for node in walk(data):
                for key in node:
                    self.assertNotIn(key, FORBIDDEN_KEYS,
                                     f'{path.name} carries a {key!r} field')

    def test_evidence_index_declares_itself_locator_only(self):
        evidence = load(EVIDENCE_PATH)
        self.assertIs(evidence['locators_only'], True)
        self.assertTrue(evidence['caution'])
        self.assertTrue(evidence['excluded'])

    def test_every_claim_names_its_evidence_class(self):
        findings = load(FINDINGS_PATH)
        self.assertEqual(set(findings['evidence_classes']), EVIDENCE_CLASSES)
        for finding in findings['findings']:
            self.assertTrue(finding['documents'], finding['id'])
            for locator in finding['documents']:
                self.assertIn(locator['kind'], EVIDENCE_CLASSES, finding['id'])
                self.assertTrue(locator['locator'].strip(), finding['id'])


class FindingsAgreement(unittest.TestCase):
    def setUp(self):
        self.findings = load(FINDINGS_PATH)
        self.artifacts = {artifact['id']: artifact
                          for artifact in load(EVIDENCE_PATH)['artifacts']}

    def test_ids_are_unique_and_continue_campaign_006(self):
        ids = [finding['id'] for finding in self.findings['findings']]
        self.assertEqual(len(ids), len(set(ids)))
        numbers = sorted(int(name[1:]) for name in ids)
        self.assertEqual(numbers,
                         list(range(FIRST_FINDING_NUMBER,
                                    FIRST_FINDING_NUMBER + len(numbers))))

    def test_every_finding_has_an_area_class_and_support_split(self):
        for finding in self.findings['findings']:
            self.assertIn(finding['area'], AREAS, finding['id'])
            self.assertIn(finding['class'], FINDING_CLASSES, finding['id'])
            self.assertTrue(finding['claim'], finding['id'])
            self.assertTrue(finding['limits'], finding['id'])
            self.assertIn('established', finding['support'], finding['id'])
            self.assertIn('provisional', finding['support'], finding['id'])

    def test_every_cited_artifact_is_identified_in_the_index(self):
        for finding in self.findings['findings']:
            for locator in finding['documents']:
                self.assertIn(locator['artifact'], self.artifacts, finding['id'])
                self.assertTrue(locator['detail'], finding['id'])

    def test_newly_established_claims_rest_on_implementation_evidence(self):
        for finding in self.findings['findings']:
            if finding['class'] != 'newly-established':
                continue
            kinds = {locator['kind'] for locator in finding['documents']}
            self.assertLessEqual(kinds, IMPLEMENTATION_EVIDENCE, finding['id'])
            self.assertEqual(finding['support']['provisional'], [], finding['id'])
            self.assertTrue(finding['support']['established'], finding['id'])

    def test_provisional_claims_say_which_clause_is_inferred(self):
        for finding in self.findings['findings']:
            if finding['class'] != 'provisional':
                continue
            self.assertTrue(finding['support']['provisional'], finding['id'])

    def test_negative_results_name_what_was_scanned(self):
        negatives = [finding for finding in self.findings['findings']
                     if finding['class'] == 'negative']
        self.assertTrue(negatives)
        for finding in negatives:
            kinds = {locator['kind'] for locator in finding['documents']}
            self.assertTrue(kinds & IMPLEMENTATION_EVIDENCE, finding['id'])
            self.assertIn('no ', finding['claim'].lower(), finding['id'])
            self.assertTrue(finding['limits'], finding['id'])


class EvidenceIndexIdentities(unittest.TestCase):
    def setUp(self):
        self.evidence = load(EVIDENCE_PATH)
        self.artifacts = {artifact['id']: artifact
                          for artifact in self.evidence['artifacts']}

    def test_every_artifact_carries_a_role_and_an_opaque_locator(self):
        for artifact in self.evidence['artifacts']:
            self.assertTrue(artifact['file'], artifact['id'])
            self.assertTrue(artifact['role'], artifact['id'])
            self.assertTrue(artifact['release'], artifact['id'])
            locator = artifact['private_locator']
            self.assertNotIn(':', locator, artifact['id'])
            self.assertNotIn('\\', locator, artifact['id'])

    def test_every_digest_is_complete_or_a_member_list(self):
        """A file has one digest; a member set has one each; a directory says why not."""
        for artifact in self.evidence['artifacts']:
            digest = artifact['sha256']
            if digest is None:
                members = artifact.get('members')
                if not members:
                    self.assertTrue(artifact.get('digest_note'), artifact['id'])
                    continue
                for member in members:
                    self.assertTrue(SHA256.match(member['sha256']),
                                    f'{artifact["id"]}/{member["file"]}')
                    self.assertGreater(member['size'], 0)
                continue
            self.assertTrue(SHA256.match(digest), artifact['id'])

    def test_size_payload_and_header_arithmetic_agree(self):
        for artifact in self.evidence['artifacts']:
            header = artifact['mz_header_bytes']
            payload = artifact['payload_size']
            size = artifact['size']
            if header is None or payload is None or size is None:
                continue
            self.assertEqual(size - header, payload, artifact['id'])

    def test_toolchain_records_the_language_and_the_coordinate_caution(self):
        toolchain = self.evidence['toolchain']
        self.assertEqual(toolchain['loader']['processor'],
                         'x86:LE:16:Real Mode')
        self.assertIn('synthetic', toolchain['loader']['coordinate_caution'].lower())
        self.assertEqual(toolchain['ghidra']['version'], '12.2')

    def test_every_decode_names_an_artifact_and_its_windows(self):
        for decode in self.evidence['decodes']:
            self.assertIn(decode['artifact'], self.artifacts)
            self.assertTrue(decode['windows'])
            for window in decode['windows']:
                self.assertRegex(window, r'^0x[0-9a-f]+:0x[0-9a-f]+$')
            self.assertTrue(decode['outcome'])

    def test_every_scan_names_an_artifact_and_a_target(self):
        for scan in self.evidence['scans']:
            self.assertIn(scan['artifact'], self.artifacts)
            self.assertTrue(scan['target'])


class CrosswalkAgreement(unittest.TestCase):
    def setUp(self):
        self.crosswalk = load(CROSSWALK_PATH)
        self.findings = {finding['id']
                         for finding in load(FINDINGS_PATH)['findings']}
        self.predecessor = {entry['id']
                            for entry in load(PREDECESSOR_PATH)['entries']}

    def test_schema_relations_and_caution(self):
        self.assertTrue(self.crosswalk['caution'])
        self.assertIn('interpretation', self.crosswalk['caution'].lower())
        self.assertEqual(set(self.crosswalk['relations']), RELATIONS)

    def test_entries_revise_predecessor_relations(self):
        for entry in self.crosswalk['entries']:
            self.assertIn(entry['id'], self.predecessor, entry['id'])
            self.assertIn(entry['prior_relation'], RELATIONS, entry['id'])

    def test_every_entry_is_complete(self):
        for entry in self.crosswalk['entries']:
            self.assertIn(entry['area'], AREAS, entry['id'])
            self.assertIn(entry['relation'], RELATIONS, entry['id'])
            self.assertTrue(entry['question'].endswith('?'), entry['id'])
            self.assertTrue(entry['documented_position'], entry['id'])
            self.assertTrue(entry['implementation_position'], entry['id'])
            self.assertTrue(entry['disposition'], entry['id'])

    def test_findings_exist_and_cover_every_published_finding(self):
        covered = set()
        for entry in self.crosswalk['entries']:
            self.assertTrue(entry['findings'], entry['id'])
            for name in entry['findings']:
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

    def test_every_entry_states_a_discriminating_test(self):
        for entry in self.crosswalk['entries']:
            experiment = entry['discriminating_experiment']
            for key in ('design', 'requires', 'if_supported', 'if_refuted',
                        'authority'):
                self.assertTrue(experiment[key], f'{entry["id"]}: {key}')
            self.assertNotEqual(experiment['if_supported'],
                                experiment['if_refuted'], entry['id'])

    def test_declared_open_set_and_counts_match_the_entries(self):
        counted = {}
        for entry in self.crosswalk['entries']:
            counted[entry['relation']] = counted.get(entry['relation'], 0) + 1
        declared = self.crosswalk['revision']['relation_counts']
        for relation in self.crosswalk['relations']:
            self.assertEqual(declared[relation], counted.get(relation, 0), relation)
        unresolved = sorted(entry['id'] for entry in self.crosswalk['entries']
                            if entry['relation'] == 'unresolved')
        self.assertEqual(sorted(self.crosswalk['revision']['unresolved']), unresolved)

    def test_the_dispositioned_lead_names_real_findings(self):
        leads = self.crosswalk['leads_dispositioned']
        self.assertEqual([lead['id'] for lead in leads], ['L06'])
        for lead in leads:
            self.assertTrue(lead['disposition'])
            self.assertTrue(lead['residual'])
            for name in lead['findings']:
                self.assertIn(name, self.findings)


class TheRecordedImplementationPositions(unittest.TestCase):
    """The load-bearing numbers, checked directly rather than by pattern."""

    def test_the_shared_entry_is_recorded_for_all_three_selectors(self):
        entry = next(item for item in load(CROSSWALK_PATH)['entries']
                     if item['id'] == 'X13')
        for token in ('0206', '0209', '020C', '0x00CD'):
            self.assertIn(token, entry['implementation_position'])
        self.assertIn('selector - 6', entry['implementation_position'])

    def test_the_calendar_branch_direction_is_not_reversed(self):
        entry = next(item for item in load(CROSSWALK_PATH)['entries']
                     if item['id'] == 'X13')
        self.assertIn('signed helper result', entry['documented_position'])
        self.assertNotIn('LOAD_RES when', entry['disposition'])

    def test_the_open_questions_keep_their_class(self):
        entries = {item['id']: item for item in load(CROSSWALK_PATH)['entries']}
        for name in ('X08', 'X09', 'X16'):
            self.assertEqual(entries[name]['relation'], 'unresolved', name)
        self.assertIn('no 0x02 immediate mask',
                      entries['X08']['disposition'].replace('immediate 0x02', '0x02 immediate'))
        self.assertIn('no auxiliary metrics resource', entries['X09']['disposition'])
        self.assertIn('data-driven', entries['X16']['disposition'])

    def test_the_release_boundary_states_presence_and_absence(self):
        entry = next(item for item in load(CROSSWALK_PATH)['entries']
                     if item['id'] == 'X14')
        self.assertEqual(entry['relation'], 'resolves')
        self.assertIn('3.03', entry['implementation_position'])
        self.assertIn('no .R89 file', entry['implementation_position'])
        self.assertIn('not established', entry['disposition'])
        self.assertIn('3.01', entry['disposition'])


class ReportAccountsForTheCampaign(unittest.TestCase):
    def setUp(self):
        self.text = REPORT_PATH.read_text(encoding='utf-8')

    def test_report_names_each_finding_and_each_entry(self):
        for finding in load(FINDINGS_PATH)['findings']:
            self.assertIn(finding['id'], self.text, finding['id'])
        for entry in load(CROSSWALK_PATH)['entries']:
            self.assertIn(entry['id'], self.text, entry['id'])
        self.assertIn('L06', self.text)

    def test_report_links_the_published_artifacts(self):
        for name in ('archival-implementation-findings-007.json',
                     'archival-implementation-crosswalk-007.json',
                     'archival-implementation-evidence-007.json'):
            self.assertIn(name, self.text)

    def test_report_states_the_no_native_execution_limit(self):
        lowered = self.text.lower()
        self.assertIn('no emulator', lowered)
        self.assertIn('not code that was run', lowered)
        self.assertIn('static-instruction', self.text)

    def test_report_does_not_claim_a_native_observation(self):
        lowered = self.text.lower()
        for phrase in ('we measured natively', 'native execution confirms',
                       'the guest executed'):
            self.assertNotIn(phrase, lowered)


if __name__ == '__main__':
    unittest.main()
