"""Adversarial protocol transcripts for the experimental queue contract."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from deskmate_formats.automation.client import Client, FeatureUnavailable, ProtocolError
from test_86box_client import Wire, line

SPEC = importlib.util.spec_from_file_location(
    'accounted_input', Path(__file__).resolve().parents[2] / 'tools/experimental/accounted_input.py')
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)
AccountingClient = module.AccountingClient


def counters(**changes):
    return dict(dict(capacity=64, seq=17, generation=2, queue=0, pending=0,
                     accepted=18, forwarded=15, dropped=3), **changes)


def status(state, **changes):
    return line(**dict(dict(protocol=1, held=True, paused=False,
                            caps=sorted(AccountingClient.required),
                            input=dict(accounting=True, **state)), **changes))


def complete(**changes):
    return dict(dict(counters(seq=18, accepted=20, forwarded=17),
                     events=2, replaced=0, held=True), **changes)


class AccountingTests(unittest.TestCase):
    def peer(self, *responses, cls=AccountingClient):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        token = Path(directory.name) / 'token'
        token.write_text('ab' * 32)
        wire = Wire([line(auth=True), *responses])
        with patch('socket.create_connection', return_value=wire):
            client = cls(token)
        self.addCleanup(client.close)
        return client, wire

    def test_first_completion_relative_to_nonzero_baseline(self):
        client, _ = self.peer(status(counters()), line(**complete()))
        self.assertEqual(client.key('down', 1, 2)['forwarded'], 17)

    def test_balanced_drops_reset_replacement_and_sequence_are_failures(self):
        for changes in [dict(forwarded=16, dropped=4), dict(generation=3),
                        dict(seq=17), dict(seq=19), dict(replaced=1), dict(queue=1, pending=1,
                        forwarded=16), dict(accepted=19), dict(dropped=-1), dict(events=True),
                        dict(held=False), dict(matched=False), dict(stopped='debugger')]:
            with self.subTest(changes=changes):
                client, wire = self.peer(status(counters()), line(**complete(**changes)))
                with self.assertRaises(ProtocolError):
                    client.key('down', 1, 2)
                self.assertTrue(wire.closed)

    def test_incomplete_receipts_and_transport_loss_never_replay(self):
        for field in complete():
            data = complete()
            del data[field]
            with self.subTest(field=field):
                client, wire = self.peer(status(counters()), line(**data))
                with self.assertRaises(ProtocolError):
                    client.key('down', 1, 2)
                self.assertTrue(wire.closed)
        client, wire = self.peer(status(counters()), b'{"ok":tr')
        with self.assertRaises(ProtocolError):
            client.key('down', 1, 2)
        self.assertEqual(wire.sent.count(b'key down 0x1 0x2\n'), 1)

    def test_bad_status_or_full_queue_prevents_submission(self):
        full = counters(accepted=82, pending=64, queue=64)
        for state in (full, counters(accepted=17), counters(generation=True),
                      counters(queue=1), counters(capacity=0), counters(accounting=False)):
            reply = status(counters(), input={**state, 'accounting': state.get('accounting', True)})
            client, wire = self.peer(reply)
            with self.assertRaises(ProtocolError):
                client.key('up', 1)
            self.assertEqual(wire.sent[-1], b'status\n')

    def test_generation_change_between_keys_prevents_mutation(self):
        after = counters(seq=18, accepted=20, forwarded=17, generation=3)
        client, wire = self.peer(status(counters()), line(**complete()), status(after))
        client.key('down', 1, 2)
        with self.assertRaises(ProtocolError):
            client.key('up', 1)
        self.assertEqual(wire.sent[-1], b'status\n')

    def test_stock_compatibility_and_stop_without_sequence(self):
        client, wire = self.peer(line(protocol=1))
        with self.assertRaises(FeatureUnavailable):
            client.key('down', 1)
        self.assertEqual(wire.sent[-1], b'status\n')
        client, _ = self.peer(line(held=True), line(stopped='debugger'), cls=Client)
        self.assertTrue(client.key('down', 1)['ok'])
        with self.assertRaises(ProtocolError):
            client.key('up', 1)

    def test_recover_interrupted_sequence_and_bounded_timeout(self):
        before = counters(queue=2, pending=2, accepted=20)
        for remaining in (2, 1, 0):
            after = counters(queue=remaining, pending=remaining, accepted=20, forwarded=17-remaining)
            client, wire = self.peer(status(before), line(**after, held=True, matched=not remaining),
                                     status(after))
            self.assertIs(client.recover_keys(2, 17)['matched'], not remaining)
            self.assertIn(b'wait queue 1000 2 17\n', wire.sent)

    def test_targeted_cancel_preserves_forwarded_history(self):
        before = counters(queue=2, pending=2, accepted=20)
        after = counters(accepted=20, dropped=5)
        client, wire = self.peer(status(before), line(seq=17, generation=2, cancelled=2,
                                                     dropped=5, held=True), status(after))
        self.assertEqual(client.recover_keys(2, 17, cancel=True)['cancelled'], 2)
        self.assertIn(b'key cancel 2 17\n', wire.sent)

    def test_recovery_refuses_stale_target_and_reset_or_drop_during_pump(self):
        for target in [(1, 17), (2, 16)]:
            client, wire = self.peer(status(counters()))
            with self.assertRaises(ProtocolError):
                client.recover_keys(*target, cancel=True)
            self.assertEqual(wire.sent[-1], b'status\n')
        before = counters(queue=2, pending=2, accepted=20)
        for after in [counters(accepted=20, dropped=5), counters(accepted=20,
                      forwarded=17, generation=3)]:
            client, _ = self.peer(status(before), line(**after, held=True, matched=True),
                                  status(after))
            with self.assertRaises(ProtocolError):
                client.recover_keys(2, 17)


    def test_cancel_rejects_false_or_incomplete_receipt(self):
        before = counters(queue=2, pending=2, accepted=20)
        after = counters(accepted=20, dropped=5)
        for receipt in [dict(cancelled=True), dict(dropped=3), dict(seq=19),
                        dict(stopped='debugger'), dict(generation=3)]:
            reply = dict(seq=17, generation=2, cancelled=2, dropped=5, held=True)
            reply.update(receipt)
            client, wire = self.peer(status(before), line(**reply), status(after))
            with self.assertRaises(ProtocolError):
                client.recover_keys(2, 17, cancel=True)
            self.assertTrue(wire.closed)

    def test_unaddressed_wait_does_not_pump_an_orphan(self):
        client, wire = self.peer(status(counters(queue=1, pending=1, accepted=19)))
        with self.assertRaises(ProtocolError):
            client.wait_queue(25)
        self.assertEqual(wire.sent[-1], b'status\n')

class PublishedTrialTests(unittest.TestCase):
    def test_native_documents_and_wire_counts_match_the_observations(self):
        root = Path(__file__).resolve().parents[2]
        receipt = root / 'docs/evidence/input-accounting-001/qualification.json'
        arms = {r['arm']: r for r in json.loads(receipt.read_bytes())['arms']}
        for arm, line2 in [('paced', b'ALPHA BRAVO CHARLIE'), ('pressure', b'ALPHA BRAVO CHARLI')]:
            text = b'FF INPUT 01\r' + line2
            path = root / f'tests/fixtures/application-generated/corkboard/accounting-{arm}/DMCORKBD'
            document = path.read_bytes()
            self.assertEqual(document, len(text).to_bytes(4, 'little') + text + bytes(2860 - len(text)))
            self.assertEqual(hashlib.sha256(document).hexdigest(), arms[arm]['document_sha256'])
            for row in arms[arm]['lines']:
                n = row['wire_events']
                self.assertEqual(n, row['requested'])
                self.assertEqual(n, row['after']['accepted'] - row['before']['accepted'])
                self.assertEqual(n, row['after']['forwarded'] - row['before']['forwarded'])
        self.assertEqual(arms['paced']['document_sha256'], arms['production']['document_sha256'])
        self.assertEqual(arms['paced']['typed'], arms['production']['typed'])
