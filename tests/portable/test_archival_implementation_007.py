"""Portable checks for the Archival Research 007 implementation publication.

Campaign 006 checked documentary agreement: a corpus manifest, an index, a
findings file and a crosswalk that had to describe each other. This campaign
publishes implementation-side evidence instead, so the checks are different in
kind even though they are the same in spirit: a finding may not cite an artifact
the evidence index does not identify, a "newly established" claim may not rest on
a documentary statement carried from 006, a negative result must say what it
scanned, and the crosswalk, the revision block and the report must agree about
which relations are still open.

The first revision of this publication over-claimed in eleven places, so the
second revision adds checks that would have caught the specific failures: a count
that did not match its own location list, a decode total that did not match its
own invocation list, a sidecar whose license expression was wrong for a Python
file, and claims that turned a bounded scan into a proof of absence.

A third revision followed an independent re-review that found wording the second
revision had left in place: a delete that "does not compact", located immediates
described as calls, an executive equivalence wider than the scanned forms, and
name strings described as a demonstrated binding. The final class below rejects
those statements by name, so that a later edit cannot restore them quietly.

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
TEST_LICENSE_PATH = Path(__file__).with_suffix('.py.license')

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
FILE_OFFSET = re.compile(r'0x[0-9A-F]{4}')
WINDOW = re.compile(r'^0x[0-9a-f]+:0x[0-9a-f]+$')

# A claim may not turn a bounded scan into a proof that something cannot exist.
# These phrasings are the ones the first revision used to do it.
OVERCLAIM_PHRASES = (
    'is therefore data-driven',
    'port identity is data-driven',
    'never compacts',
    'does not compact',
    'deletes softly',
    'delete-then-refetch',
    'the only remaining way',
    'only constant bit test',
    'the executive does not distinguish',
    'the executive cannot',
    'the executive has no',
    'no effect inside',
    'binds the communications manager',
    'is the first measured confirmation',
)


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


def finding(findings, name):
    return next(item for item in findings['findings'] if item['id'] == name)


def entry(crosswalk, name):
    return next(item for item in crosswalk['entries'] if item['id'] == name)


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

    def test_the_publication_statement_describes_what_is_published(self):
        """The index publishes individual FF1 header values; it must say so."""
        caution = load(EVIDENCE_PATH)['caution']
        self.assertIn('FF1', caution)
        self.assertIn('no complete file header', caution.lower())
        excluded = ' '.join(load(EVIDENCE_PATH)['excluded']).lower()
        self.assertIn('complete ff1 headers', excluded)

    def test_every_claim_names_its_evidence_class(self):
        findings = load(FINDINGS_PATH)
        self.assertEqual(set(findings['evidence_classes']), EVIDENCE_CLASSES)
        for item in findings['findings']:
            self.assertTrue(item['documents'], item['id'])
            for locator in item['documents']:
                self.assertIn(locator['kind'], EVIDENCE_CLASSES, item['id'])
                self.assertTrue(locator['locator'].strip(), item['id'])


class FindingsAgreement(unittest.TestCase):
    def setUp(self):
        self.findings = load(FINDINGS_PATH)
        self.artifacts = {artifact['id']: artifact
                          for artifact in load(EVIDENCE_PATH)['artifacts']}

    def test_ids_are_unique_and_continue_campaign_006(self):
        ids = [item['id'] for item in self.findings['findings']]
        self.assertEqual(len(ids), len(set(ids)))
        numbers = sorted(int(name[1:]) for name in ids)
        self.assertEqual(numbers,
                         list(range(FIRST_FINDING_NUMBER,
                                    FIRST_FINDING_NUMBER + len(numbers))))

    def test_every_finding_has_an_area_class_and_support_split(self):
        for item in self.findings['findings']:
            self.assertIn(item['area'], AREAS, item['id'])
            self.assertIn(item['class'], FINDING_CLASSES, item['id'])
            self.assertTrue(item['claim'], item['id'])
            self.assertTrue(item['limits'], item['id'])
            self.assertIn('established', item['support'], item['id'])
            self.assertIn('provisional', item['support'], item['id'])

    def test_every_cited_artifact_is_identified_in_the_index(self):
        for item in self.findings['findings']:
            for locator in item['documents']:
                self.assertIn(locator['artifact'], self.artifacts, item['id'])
                self.assertTrue(locator['detail'], item['id'])

    def test_newly_established_claims_rest_on_implementation_evidence(self):
        for item in self.findings['findings']:
            if item['class'] != 'newly-established':
                continue
            kinds = {locator['kind'] for locator in item['documents']}
            self.assertLessEqual(kinds, IMPLEMENTATION_EVIDENCE, item['id'])
            self.assertEqual(item['support']['provisional'], [], item['id'])
            self.assertTrue(item['support']['established'], item['id'])

    def test_provisional_claims_say_which_clause_is_inferred(self):
        for item in self.findings['findings']:
            if item['class'] != 'provisional':
                continue
            self.assertTrue(item['support']['provisional'], item['id'])

    def test_negative_results_name_what_was_scanned(self):
        negatives = [item for item in self.findings['findings']
                     if item['class'] == 'negative']
        self.assertTrue(negatives)
        for item in negatives:
            kinds = {locator['kind'] for locator in item['documents']}
            self.assertTrue(kinds & IMPLEMENTATION_EVIDENCE, item['id'])
            self.assertIn('no ', item['claim'].lower(), item['id'])
            self.assertTrue(item['limits'], item['id'])

    def test_no_claim_turns_a_bounded_scan_into_a_proof_of_absence(self):
        for item in self.findings['findings']:
            lowered = item['claim'].lower()
            for phrase in OVERCLAIM_PHRASES:
                self.assertNotIn(phrase, lowered, f'{item["id"]}: {phrase}')

    def test_the_bounded_negatives_stay_bounded(self):
        """Each narrowed negative keeps both what it covered and what it did not."""
        for name in ('F34', 'F36', 'F37', 'F39', 'F40'):
            limits = finding(self.findings, name)['limits'].lower()
            self.assertTrue(limits, name)
            self.assertTrue(
                any(token in limits for token in
                    ('not performed', 'invisible', 'not traced', 'survive',
                     'not establish', 'absent', 'not searched', 'rules out',
                     'not evidence')),
                f'{name}: limits do not state a boundary')


class DerivedCounts(unittest.TestCase):
    """Counts must be derivable from the lists they summarise."""

    def setUp(self):
        self.findings = load(FINDINGS_PATH)
        self.evidence = load(EVIDENCE_PATH)
        self.crosswalk = load(CROSSWALK_PATH)

    def test_the_selector_site_count_matches_its_location_list(self):
        item = finding(self.findings, 'F34')
        locator = item['documents'][0]['locator']
        site_list = locator.split('sites at file', 1)[1]
        offsets = set(FILE_OFFSET.findall(site_list))
        self.assertEqual(len(offsets), 10, sorted(offsets))
        self.assertNotIn('0x2C9A', site_list, 'the phantom site is back')
        scan = next(scan for scan in self.evidence['scans']
                    if scan['artifact'] == 'desk-305'
                    and scan['kind'] == 'immediate-reference scan')
        self.assertEqual(scan['hits'], len(offsets))
        self.assertIn('ten', item['claim'])

    def test_the_frame_slot_statement_names_both_accesses(self):
        item = finding(self.findings, 'F34')
        locator = next(doc['locator'] for doc in item['documents']
                       if '0x2DE4' in doc['locator'])
        self.assertIn('0x2DE4', locator)
        self.assertIn('0x2F02', locator)
        self.assertIn('0x2F02', item['claim'])
        scan = next(scan for scan in self.evidence['scans']
                    if scan['kind'] == 'frame-slot scan')
        self.assertEqual(scan['hits'], 2)

    def test_the_decode_totals_match_the_invocation_list(self):
        decodes = self.evidence['decodes']
        attempts = self.evidence['decode_attempts']
        for decode in decodes:
            self.assertEqual(len(decode['windows']), 1, decode['invocation'])
        self.assertEqual(attempts['succeeded'], len(decodes))
        self.assertEqual(attempts['total_attempted'],
                         attempts['succeeded'] + attempts['failed'])
        self.assertTrue(attempts['failed_note'])
        self.assertEqual([decode['invocation'] for decode in decodes],
                         list(range(1, len(decodes) + 1)))

    def test_the_release_locator_carries_full_digests(self):
        item = finding(self.findings, 'F38')
        locator = ' '.join(doc['locator'] + ' ' + doc['detail']
                           for doc in item['documents'])
        digests = [token for token in re.split(r'[^0-9a-f]+', locator)
                   if len(token) == 64]
        for digest in digests:
            self.assertTrue(SHA256.match(digest), digest)
        self.assertGreaterEqual(len(set(digests)), 5, 'distinct release digests')
        self.assertIn('deskmate-installation-media.json', locator)

    def test_the_findings_state_which_revision_corrected_them(self):
        self.assertTrue(self.findings['revision_note'])
        self.assertTrue(self.crosswalk['revision_note'])
        self.assertTrue(self.evidence['revised_utc'])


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
                self.assertRegex(window, WINDOW.pattern)
            self.assertTrue(decode['outcome'])

    def test_every_scan_names_an_artifact_and_a_target(self):
        for scan in self.evidence['scans']:
            self.assertIn(scan['artifact'], self.artifacts)
            self.assertTrue(scan['target'])


class CrosswalkAgreement(unittest.TestCase):
    def setUp(self):
        self.crosswalk = load(CROSSWALK_PATH)
        self.findings = {item['id']
                         for item in load(FINDINGS_PATH)['findings']}
        self.predecessor = {item['id']
                            for item in load(PREDECESSOR_PATH)['entries']}

    def test_schema_relations_and_caution(self):
        self.assertTrue(self.crosswalk['caution'])
        self.assertIn('interpretation', self.crosswalk['caution'].lower())
        self.assertEqual(set(self.crosswalk['relations']), RELATIONS)

    def test_entries_revise_predecessor_relations(self):
        for item in self.crosswalk['entries']:
            self.assertIn(item['id'], self.predecessor, item['id'])
            self.assertIn(item['prior_relation'], RELATIONS, item['id'])

    def test_every_entry_is_complete(self):
        for item in self.crosswalk['entries']:
            self.assertIn(item['area'], AREAS, item['id'])
            self.assertIn(item['relation'], RELATIONS, item['id'])
            self.assertTrue(item['question'].endswith('?'), item['id'])
            self.assertTrue(item['documented_position'], item['id'])
            self.assertTrue(item['implementation_position'], item['id'])
            self.assertTrue(item['disposition'], item['id'])

    def test_findings_exist_and_cover_every_published_finding(self):
        covered = set()
        for item in self.crosswalk['entries']:
            self.assertTrue(item['findings'], item['id'])
            for name in item['findings']:
                self.assertIn(name, self.findings, item['id'])
                covered.add(name)
        self.assertEqual(covered, self.findings)

    def test_project_references_exist_in_the_repository(self):
        for item in self.crosswalk['entries']:
            self.assertTrue(item['project_reference'], item['id'])
            for reference in item['project_reference']:
                path = REPO_ROOT / reference['path']
                self.assertTrue(path.is_file(), f'{item["id"]}: {reference["path"]}')
                self.assertTrue(reference['what'], item['id'])

    def test_every_entry_states_a_discriminating_test(self):
        for item in self.crosswalk['entries']:
            experiment = item['discriminating_experiment']
            for key in ('design', 'requires', 'if_supported', 'if_refuted',
                        'authority'):
                self.assertTrue(experiment[key], f'{item["id"]}: {key}')
            self.assertNotEqual(experiment['if_supported'],
                                experiment['if_refuted'], item['id'])

    def test_declared_open_set_and_counts_match_the_entries(self):
        counted = {}
        for item in self.crosswalk['entries']:
            counted[item['relation']] = counted.get(item['relation'], 0) + 1
        declared = self.crosswalk['revision']['relation_counts']
        for relation in self.crosswalk['relations']:
            self.assertEqual(declared[relation], counted.get(relation, 0), relation)
        unresolved = sorted(item['id'] for item in self.crosswalk['entries']
                            if item['relation'] == 'unresolved')
        self.assertEqual(sorted(self.crosswalk['revision']['unresolved']), unresolved)

    def test_the_open_lead_names_real_findings_and_stays_open(self):
        leads = self.crosswalk['leads']
        self.assertEqual([lead['id'] for lead in leads], ['L06'])
        for lead in leads:
            self.assertEqual(lead['status'], 'open')
            self.assertTrue(lead['disposition'])
            self.assertTrue(lead['residual'])
            for name in lead['findings']:
                self.assertIn(name, self.findings)

    def test_no_entry_claims_more_than_its_scan_supports(self):
        for item in self.crosswalk['entries']:
            lowered = ' '.join([item['implementation_position'],
                                item['disposition']]).lower()
            for phrase in OVERCLAIM_PHRASES:
                self.assertNotIn(phrase, lowered, f'{item["id"]}: {phrase}')

    def test_the_executive_entry_keeps_equivalence_provisional(self):
        x13 = entry(self.crosswalk, 'X13')
        self.assertEqual(x13['relation'], 'refines')
        self.assertIn('provisional', x13['disposition'].lower())
        self.assertIn('no observed', x13['disposition'].lower())


class TheSecondReconciliationKeepsClaimsBounded(unittest.TestCase):
    """The 2026-12-08 re-review found statements that survived the first round.

    Each test names one of them, so that a later edit cannot restore it without
    a failure that says which one it is.
    """

    def setUp(self):
        self.text = REPORT_PATH.read_text(encoding='utf-8')
        self.body = self.text.split('## 10. Review reconciliation', 1)[0]
        self.findings = load(FINDINGS_PATH)
        self.crosswalk = load(CROSSWALK_PATH)

    def paragraph(self, opening):
        """One paragraph, lowercased and unwrapped, so line breaks do not hide a phrase."""
        raw = self.body.split(opening, 1)[1].split('\n\n', 1)[0]
        return ' '.join(raw.lower().split())

    def test_the_filer_paragraph_claims_no_soft_delete_or_compaction(self):
        paragraph = self.paragraph('Read with the earlier [database call review]')
        for phrase in ('deletes softly', 'does not compact', 'never compacts',
                       'delete-then-refetch'):
            self.assertNotIn(phrase, paragraph, phrase)
        self.assertIn('candidate selector references', paragraph)
        self.assertIn('is not established', paragraph)

    def test_the_calendar_branch_paragraph_stays_provisional(self):
        paragraph = self.paragraph('**Why the Calendar path chooses one or the other.**')
        self.assertIn('provisional', paragraph)
        self.assertIn('no observed access form distinguishes', paragraph)
        self.assertIn('not about every path the executive could take', paragraph)

    def test_the_telecom_paragraph_separates_strings_from_binding(self):
        paragraph = self.paragraph("**Telecom's immediate stays unclassified")
        self.assertIn('name strings', paragraph)
        self.assertIn('is a demonstrated resource binding', paragraph)
        self.assertIn('did not locate the routine', paragraph)
        self.assertIn('database-call-review.md', paragraph)
        self.assertNotIn('binds', paragraph)

    def test_the_communications_paragraph_makes_the_module_a_candidate(self):
        paragraph = self.paragraph('**Communications service surface.**')
        self.assertIn('candidate module', paragraph)
        self.assertNotIn('first measured confirmation', paragraph)

    def test_the_sub_question_table_does_not_claim_executive_equivalence(self):
        table = self.body.split('**Answers to the six requested sub-questions.**', 1)[1]
        table = table.split('**The nine-byte signature.**', 1)[0].lower()
        self.assertIn('not established', table)
        self.assertNotIn('the executive cannot', table)
        self.assertNotIn('consequence is the `ah` delta only', table)

    def test_the_finding_calls_the_immediates_candidates(self):
        claim = finding(self.findings, 'F36')['claim'].lower()
        self.assertIn('candidate selector references', claim)
        self.assertIn('no consumer of either was traced', claim)
        self.assertNotIn('delete-then-refetch', claim)
        for name in ('X01', 'X05'):
            position = entry(self.crosswalk, name)['implementation_position'].lower()
            self.assertIn('candidate selector references', position, name)

    def test_the_telecom_records_name_strings_and_not_a_binding(self):
        self.assertNotIn('binds', finding(self.findings, 'F37')['claim'].lower())
        x11 = entry(self.crosswalk, 'X11')
        self.assertIn('candidate resource references',
                      x11['implementation_position'])
        self.assertIn('candidate module', x11['disposition'])
        paths = [reference['path'] for reference in x11['project_reference']]
        self.assertIn('docs/research/database-call-review.md', paths)

    def test_the_experiment_outcomes_stay_inside_their_coverage(self):
        for item in self.crosswalk['entries']:
            experiment = item['discriminating_experiment']
            outcomes = ' '.join([experiment['if_supported'],
                                 experiment['if_refuted']]).lower()
            for phrase in ('must be explained', 'establishes that',
                           'proves that', 'the protocol lives in',
                           'is established for that edition'):
                self.assertNotIn(phrase, outcomes, f'{item["id"]}: {phrase}')

    def test_the_report_records_the_second_reconciliation(self):
        self.assertIn('Second reconciliation', self.text)
        self.assertIn('2026-12-08', self.text)


class TheRecordedImplementationPositions(unittest.TestCase):
    """The load-bearing numbers, checked directly rather than by pattern."""

    def setUp(self):
        self.crosswalk = load(CROSSWALK_PATH)
        self.findings = load(FINDINGS_PATH)

    def test_the_shared_entry_is_recorded_for_all_three_selectors(self):
        x13 = entry(self.crosswalk, 'X13')
        for token in ('0206', '0209', '020C', '0x00CD'):
            self.assertIn(token, x13['implementation_position'])
        self.assertIn('selector - 6', x13['implementation_position'])

    def test_the_calendar_branch_direction_is_not_reversed(self):
        x13 = entry(self.crosswalk, 'X13')
        self.assertIn('signed helper result', x13['documented_position'])
        self.assertNotIn('LOAD_RES when', x13['disposition'])

    def test_the_open_questions_keep_their_class(self):
        for name in ('X08', 'X09', 'X16'):
            self.assertEqual(entry(self.crosswalk, name)['relation'],
                             'unresolved', name)
        x08 = entry(self.crosswalk, 'X08')['disposition'].lower()
        self.assertIn('searched', x08)
        self.assertIn('whole-value compare', x08)
        x09 = entry(self.crosswalk, 'X09')['disposition'].lower()
        self.assertIn('catalogue records', x09)
        x16 = entry(self.crosswalk, 'X16')['disposition'].lower()
        self.assertIn('addressable port positions', x16)
        self.assertIn('simultaneously active lines', x16)

    def test_the_serial_port_experiment_respects_the_active_line_cap(self):
        design = entry(self.crosswalk, 'X16')['discriminating_experiment']['design']
        self.assertIn('third and fourth port positions', design)
        self.assertIn('at most two lines active', design)
        self.assertNotIn('open three ports', design)

    def test_the_protocol_location_stays_unresolved(self):
        x11 = entry(self.crosswalk, 'X11')
        self.assertIn('unresolved', x11['disposition'].lower())
        self.assertIn('open candidates', x11['disposition'].lower())
        self.assertNotIn('false positive',
                         finding(self.findings, 'F37')['claim'].lower())

    def test_the_filer_entry_does_not_deny_compaction(self):
        x05 = entry(self.crosswalk, 'X05')
        self.assertEqual(x05['relation'], 'refines')
        self.assertIn('renumbered', x05['implementation_position'])
        self.assertIn('withdrawn', x05['disposition'].lower())

    def test_the_release_boundary_states_presence_and_absence(self):
        x14 = entry(self.crosswalk, 'X14')
        self.assertEqual(x14['relation'], 'resolves')
        self.assertIn('3.03', x14['implementation_position'])
        self.assertIn('no .R89 file', x14['implementation_position'])
        self.assertIn('not established', x14['disposition'])
        self.assertIn('3.01', x14['disposition'])
        experiment = x14['discriminating_experiment']
        self.assertIn('earlier than 3.03', experiment['if_supported'])
        self.assertIn('consistent with', experiment['if_refuted'])
        self.assertNotIn('both printed sentences are wrong',
                         experiment['if_supported'])

    def test_the_font_fields_are_assigned_to_their_measured_offsets(self):
        claim = finding(self.findings, 'F42')['claim']
        self.assertIn('224', claim)
        self.assertIn('+0x10', claim)
        self.assertIn('+0x12', claim)
        self.assertIn('face-dependent', claim)
        self.assertNotIn('+0x10, +0x12 and +0x14 are 224', claim)


class ReportAccountsForTheCampaign(unittest.TestCase):
    def setUp(self):
        self.text = REPORT_PATH.read_text(encoding='utf-8')

    def test_report_names_each_finding_and_each_entry(self):
        for item in load(FINDINGS_PATH)['findings']:
            self.assertIn(item['id'], self.text, item['id'])
        for item in load(CROSSWALK_PATH)['entries']:
            self.assertIn(item['id'], self.text, item['id'])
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

    def test_report_does_not_overclaim_what_the_scans_settled(self):
        """The body must not assert what the reconciliation section records as fixed."""
        body = self.text.split('## 10. Review reconciliation', 1)[0].lower()
        for phrase in OVERCLAIM_PHRASES:
            self.assertNotIn(phrase, body, phrase)

    def test_report_records_the_review_reconciliation(self):
        lowered = self.text.lower()
        self.assertIn('review reconciliation', lowered)
        self.assertIn('0x2c9a', lowered)
        self.assertIn('thirteen', lowered)


class TheTestIsSoftwareLicensed(unittest.TestCase):
    def test_the_sidecar_offers_only_the_gpl(self):
        """LICENSING.md: Python tests are GPL-3.0-or-later, with no CC alternative."""
        sidecar = TEST_LICENSE_PATH.read_text(encoding='utf-8')
        expressions = [line.split(':', 1)[1].strip()
                       for line in sidecar.splitlines()
                       if line.startswith('SPDX-License-Identifier:')]
        self.assertEqual(expressions, ['GPL-3.0-or-later'])
        self.assertIn('SPDX-FileCopyrightText:', sidecar)


if __name__ == '__main__':
    unittest.main()
