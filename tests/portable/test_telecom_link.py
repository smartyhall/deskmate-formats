"""Serial endpoint and null-modem relay behaviour, against a fake client.

The fake client mimics the automation device's read and write receipts,
including its position accounting, its loss counter and the queue count it
returns for a write.  These tests pin the rule that an attempted write is not a
delivery and that an unverifiable transfer fails closed.
"""
import unittest

from deskmate_formats.telecom.link import (
    ACCEPTED, PARTIAL, REJECTED, UNKNOWN, DeliveryError, LinkError, NullModem,
    SerialPort, encode_text,
)


class FakeClient:
    """Replays programmable read chunks and reports writes the test dictates."""

    def __init__(self, port=2, chunks=(), write_reply=None):
        self.port = port
        self.chunks = list(chunks)
        self.write_reply = write_reply
        self.calls = []
        self.pos = 0
        self.taken = 0
        self.writes = []

    def info(self):
        return {'serial': [{'port': self.port, 'device': 'automation'}]}

    def _call(self, command):
        self.calls.append(command)
        if command.startswith('serial read'):
            _, _, _, start, _maximum = command.split()
            start = int(start)
            chunk = self.chunks.pop(0) if self.chunks else {'data': ''}
            lost = chunk.get('lost', 0)
            from_ = chunk.get('from', start + lost)
            raw = bytes.fromhex(chunk['data'])
            next_ = chunk.get('next', from_ + len(raw))
            self.pos = chunk.get('pos', max(next_, self.pos))
            self.taken = chunk.get('taken', self.taken)
            return {'ok': True, 'port': self.port,
                    'attached': chunk.get('attached', True),
                    'data': chunk['data'], 'from': from_, 'next': next_,
                    'pos': self.pos, 'lost': lost,
                    'last_ms': chunk.get('last_ms', 0),
                    'pending': chunk.get('pending', 0), 'taken': self.taken,
                    'ms': chunk.get('ms', 1)}
        if command.startswith('serial write'):
            payload = bytes.fromhex(command.rsplit(' ', 1)[1])
            self.writes.append(payload)
            if self.write_reply is not None:
                return dict(self.write_reply)
            return {'ok': True, 'port': self.port, 'queued': len(payload)}
        if command.startswith('serial lines'):
            return {'ok': True}
        raise AssertionError('unexpected command ' + command)


def ports(*chunks, write_reply=None):
    client_a = FakeClient(port=2, chunks=chunks[0] if chunks else ())
    client_b = FakeClient(port=2, chunks=chunks[1] if len(chunks) > 1 else ())
    if write_reply is not None:
        client_a.write_reply = write_reply
        client_b.write_reply = write_reply
    return (SerialPort(client_a, port=2, name='a'),
            SerialPort(client_b, port=2, name='b'))


class SerialPortTests(unittest.TestCase):
    def test_receive_returns_hex_decoded_bytes_and_advances(self):
        client = FakeClient(chunks=[{'data': '414243'}, {'data': '44'}])
        port = SerialPort(client, port=2, name='a')
        data, meta = port.receive()
        self.assertEqual(data, b'ABC')
        self.assertEqual(meta['next'], 3)
        self.assertEqual(meta['retained'], 0)
        second, meta = port.receive()
        self.assertEqual(second, b'D')
        self.assertEqual(meta['from'], 3)

    def test_receive_reports_retained_bytes(self):
        client = FakeClient(chunks=[{'data': '41', 'pos': 9}])
        _, meta = SerialPort(client, port=2).receive()
        self.assertEqual(meta['retained'], 8)

    def test_receive_survives_an_empty_read(self):
        data, _ = SerialPort(FakeClient(chunks=[{'data': ''}]), port=2).receive()
        self.assertEqual(data, b'')

    def test_malformed_read_reply_is_refused(self):
        class Missing(FakeClient):
            def _call(self, command):
                return {'ok': True, 'port': 2, 'data': '', 'from': 0, 'next': 0,
                        'pos': 0}

        with self.assertRaises(LinkError):
            SerialPort(Missing(), port=2).receive()

    def test_inconsistent_read_span_is_refused(self):
        class Short(FakeClient):
            def _call(self, command):
                return {'ok': True, 'port': 2, 'attached': True,
                        'data': '414243', 'from': 0, 'next': 2, 'pos': 2,
                        'ms': 1, 'last_ms': 0, 'lost': 0, 'pending': 0,
                        'taken': 0}

        with self.assertRaises(LinkError):
            SerialPort(Short(), port=2).receive()

    def test_position_behind_next_is_refused(self):
        with self.assertRaises(LinkError):
            SerialPort(FakeClient(chunks=[{'data': '41', 'pos': 0}]), port=2).receive()

    def test_start_before_oldest_must_report_its_loss(self):
        with self.assertRaises(LinkError):
            SerialPort(FakeClient(chunks=[{'data': '41', 'from': 1, 'lost': 0}]),
                       port=2).receive()

    def test_loss_count_must_match_the_skipped_span(self):
        with self.assertRaises(LinkError):
            SerialPort(FakeClient(chunks=[{'data': '41', 'lost': 9, 'from': 0}]),
                       port=2).receive()

    def test_negative_or_non_integer_counters_are_refused(self):
        for chunk in ({'data': '', 'taken': -1}, {'data': '', 'pending': '2'},
                      {'data': '', 'ms': True}):
            with self.assertRaises(LinkError):
                SerialPort(FakeClient(chunks=[chunk]), port=2).receive()

    def test_last_ms_after_read_time_is_refused(self):
        with self.assertRaises(LinkError):
            SerialPort(FakeClient(chunks=[{'data': '', 'last_ms': 5, 'ms': 4}]),
                       port=2).receive()

    def test_taken_cannot_move_backwards(self):
        port = SerialPort(FakeClient(chunks=[{'data': '41', 'taken': 5},
                                             {'data': '', 'taken': 4}]), port=2)
        port.receive()
        with self.assertRaises(LinkError):
            port.receive()

    def test_read_ahead_of_pos_is_clamped_by_the_protocol(self):
        port = SerialPort(FakeClient(), port=2)
        port._position = 5
        port.client.chunks = [{'data': '', 'from': 1, 'next': 1, 'pos': 1, 'lost': 0}]
        data, meta = port.receive()
        self.assertEqual(data, b'')
        self.assertEqual(meta['next'], 1)

    def test_delayed_read_keeps_guest_transmit_time_as_provenance(self):
        _, meta = SerialPort(FakeClient(chunks=[{
            'data': '41', 'last_ms': 10, 'ms': 1000}]), port=2).receive()
        self.assertEqual(meta['last_ms'], 10)
        self.assertEqual(meta['ms'], 1000)

    def test_receive_all_drains_more_than_one_read(self):
        port = SerialPort(FakeClient(chunks=[{'data': '41', 'pos': 3},
                                             {'data': '4242', 'from': 1, 'pos': 3}]),
                          port=2)
        data, meta = port.receive_all()
        self.assertEqual(data, b'ABB')
        self.assertEqual(meta['reads'], 2)
        self.assertEqual(meta['from'], 0)
        self.assertEqual(meta['next'], 3)
        self.assertEqual(meta['retained'], 0)
        self.assertTrue(meta['drained'])

    def test_receive_all_refuses_history_it_cannot_drain(self):
        port = SerialPort(FakeClient(chunks=[{'data': '41', 'pos': 9}]), port=2)
        with self.assertRaises(LinkError):
            port.receive_all(max_reads=3)

    def test_baseline_reports_the_initial_queue_and_taken_counter(self):
        port = SerialPort(FakeClient(chunks=[{'data': '', 'pending': 4, 'taken': 2},
                                             {'data': '', 'pending': 1, 'taken': 2}]),
                          port=2)
        _, first = port.receive()
        self.assertTrue(first['baseline'])
        self.assertEqual(first['initial_pending'], 4)
        self.assertEqual(first['initial_taken'], 2)
        _, second = port.receive()
        self.assertFalse(second['baseline'])
        self.assertEqual(second['initial_pending'], 4)
        self.assertEqual(second['initial_taken'], 2)

    def test_failed_baseline_read_does_not_become_the_baseline(self):
        class Flaky(FakeClient):
            def _call(self, command):
                if command.startswith('serial read') and not self.calls:
                    self.calls.append(command)
                    raise RuntimeError('endpoint busy')
                return super()._call(command)

        client = Flaky(chunks=[{'data': '41', 'taken': 3, 'pending': 2}])
        port = SerialPort(client, port=2)
        with self.assertRaises(LinkError):
            port.receive()
        self.assertIsNone(port._taken)
        data, meta = port.receive()
        self.assertEqual(data, b'A')
        self.assertTrue(meta['baseline'])
        self.assertEqual(meta['initial_taken'], 3)
        self.assertEqual(meta['initial_pending'], 2)

    def test_consumed_delta_comes_from_the_taken_counter(self):
        port = SerialPort(FakeClient(chunks=[{'data': '41', 'taken': 2},
                                             {'data': '', 'taken': 5}]), port=2)
        _, first = port.receive()
        _, second = port.receive()
        # The first read is the cumulative counter's baseline; only later
        # movement is consumption of bytes relayed during this observation.
        self.assertEqual(first['consumed_delta'], 0)
        self.assertEqual(first['taken_total'], 2)
        self.assertEqual(second['consumed_delta'], 3)

    def test_reported_loss_is_surfaced_not_hidden(self):
        _, meta = SerialPort(FakeClient(chunks=[{'data': '41', 'lost': 7}]), port=2).receive()
        self.assertEqual(meta['lost'], 7)

    def test_send_returns_an_accepted_receipt(self):
        client = FakeClient()
        receipt = SerialPort(client, port=2).send(b'ABC')
        self.assertEqual(receipt.status, ACCEPTED)
        self.assertEqual(receipt.accepted, 3)
        self.assertEqual(client.writes, [b'ABC'])

    def test_send_classifies_partial_rejection_and_unknown(self):
        for reply, status in (({'ok': True, 'port': 2, 'queued': 2}, PARTIAL),
                              ({'ok': True, 'port': 2, 'queued': 0}, REJECTED),
                              ({'ok': True, 'port': 2}, UNKNOWN)):
            receipt = SerialPort(FakeClient(write_reply=reply), port=2).send(b'ABCDE')
            self.assertEqual(receipt.status, status)

    def test_send_refuses_an_over_reported_queue(self):
        reply = {'ok': True, 'port': 2, 'queued': 99}
        with self.assertRaises(LinkError):
            SerialPort(FakeClient(write_reply=reply), port=2).send(b'ABC')

    def test_send_rejects_empty_payloads(self):
        with self.assertRaises(ValueError):
            SerialPort(FakeClient()).send(b'')

    def test_detached_port_is_refused(self):
        with self.assertRaises(LinkError):
            SerialPort(FakeClient(chunks=[{'data': '', 'attached': False}]), port=2).receive()

    def test_missing_port_is_a_link_error(self):
        class NoPort(FakeClient):
            def info(self):
                return {'serial': []}

        with self.assertRaises(LinkError):
            SerialPort(NoPort(), port=2).state()

    def test_wrong_backend_is_refused(self):
        class Wrong(FakeClient):
            def info(self):
                return {'serial': [{'port': 2, 'device': 'pipe'}]}

        with self.assertRaises(LinkError):
            SerialPort(Wrong(), port=2).check_attached()

    def test_line_control_keeps_previous_values(self):
        port = SerialPort(FakeClient(), port=2)
        port.set_lines(dcd=1)
        port.set_lines(ri=1)
        self.assertEqual(port._lines, {'cts': 1, 'dsr': 1, 'dcd': 1, 'ri': 1})


class NullModemTests(unittest.TestCase):
    def test_bytes_reach_the_other_station_unchanged(self):
        a, b = ports([{'data': '53544154494f4e2041'}], [{'data': '4241434b'}])
        bridge = NullModem(a, b)
        events = bridge.pump()
        self.assertEqual([event['direction'] for event in events], ['a_to_b', 'b_to_a'])
        self.assertIn('serial write 2 53544154494f4e2041', b.client.calls)
        self.assertIn('serial write 2 4241434b', a.client.calls)
        self.assertEqual(bridge.totals, {'a_to_b': 9, 'b_to_a': 4})
        summary = bridge.accounting_summary()
        self.assertEqual(summary['observed'], 13)
        self.assertEqual(summary['accepted'], 13)
        self.assertEqual(summary['port_consumed'], 0)
        self.assertEqual(summary['verified'], 0)
        self.assertNotIn('consumed', summary)

    def test_reported_loss_fails_closed_and_is_journaled(self):
        a, b = ports([{'data': '41', 'lost': 3}], [])
        bridge = NullModem(a, b)
        with self.assertRaises(DeliveryError):
            bridge.pump()
        self.assertEqual(bridge.accounting.observed_lost, 3)
        self.assertEqual(bridge.totals, {'a_to_b': 0, 'b_to_a': 0})
        self.assertEqual(bridge.events[-1]['event'], 'delivery_failure')
        self.assertEqual(b.client.writes, [])

    def test_non_strict_relay_records_loss_and_continues(self):
        a, b = ports([{'data': '4142', 'lost': 2}], [])
        bridge = NullModem(a, b, strict=False)
        bridge.pump()
        self.assertEqual(bridge.totals['a_to_b'], 2)
        self.assertEqual(bridge.accounting.observed_lost, 2)
        self.assertEqual(b.client.writes, [b'AB'])

    def test_partial_write_is_accounted_but_not_counted_as_delivery(self):
        a, b = ports([{'data': '41424344'}], [], write_reply={'ok': True, 'port': 2, 'queued': 2})
        bridge = NullModem(a, b)
        with self.assertRaises(DeliveryError):
            bridge.pump()
        self.assertEqual(bridge.totals['a_to_b'], 0)
        self.assertEqual(bridge.accounting.partial, 4)
        self.assertEqual(bridge.accounting.accepted, 2)
        self.assertEqual(bridge.accounting.offered, 4)

    def test_port_consumed_bytes_are_attributed_to_the_counterpart(self):
        a, b = ports([{'data': '41'}], [{'data': '', 'taken': 0}, {'data': '', 'taken': 3}])
        bridge = NullModem(a, b)
        bridge.pump()
        bridge.pump()
        summary = bridge.accounting_summary()
        self.assertEqual(summary['port_consumed'], 3)
        self.assertEqual(summary['port_consumed_by_direction'],
                         {'a_to_b': 3, 'b_to_a': 0})

    def test_pump_drains_retained_history_before_offering_it(self):
        a, b = ports([{'data': '41', 'pos': 3},
                      {'data': '4242', 'from': 1, 'pos': 3}], [{'data': ''}])
        bridge = NullModem(a, b)
        bridge.pump()
        self.assertEqual(b.client.writes, [b'ABB'])
        self.assertEqual(bridge.totals['a_to_b'], 3)
        self.assertIn('retained_history_drained',
                      [event['event'] for event in bridge.events])

    def test_port_consumption_is_reported_as_an_aggregate_domain(self):
        a, b = ports([{'data': '41'}], [{'data': '', 'taken': 0}])
        summary = NullModem(a, b).accounting_summary()
        self.assertIn('modem-generated', summary['port_consumed_semantics'])
        self.assertIn('not the relayed peer-payload', summary['port_consumed_domain'])
        self.assertEqual(summary['port_consumed_not_comparable_to'],
                         ['observed', 'offered', 'accepted'])

    def test_termination_separates_accepted_pending_consumed_and_verified(self):
        a, b = ports([{'data': '414243'}], [],
                     write_reply={'ok': True, 'port': 2, 'queued': 3, 'pending': 5})
        bridge = NullModem(a, b)
        bridge.pump()
        termination = bridge.termination()
        self.assertEqual(termination['status'], 'complete')
        self.assertEqual(termination['accepted'], 3)
        self.assertEqual(termination['pending'], {'a': None, 'b': 5})
        self.assertEqual(termination['port_consumed'], 0)
        self.assertEqual(termination['verified'], 0)
        self.assertEqual(termination['undelivered'], [])

    def test_failed_relay_terminates_incomplete(self):
        a, b = ports([{'data': '41'}], [], write_reply={'ok': True, 'port': 2})
        bridge = NullModem(a, b)
        with self.assertRaises(DeliveryError):
            bridge.pump()
        self.assertEqual(bridge.termination()['status'], 'incomplete')

    def test_rejected_write_fails_closed(self):
        a, b = ports([{'data': '41'}], [], write_reply={'ok': True, 'port': 2, 'queued': 0})
        with self.assertRaises(DeliveryError):
            NullModem(a, b).pump()

    def test_unknown_acceptance_fails_closed(self):
        a, b = ports([{'data': '41'}], [], write_reply={'ok': True, 'port': 2})
        with self.assertRaises(DeliveryError):
            NullModem(a, b).pump()

    def test_encode_text_is_ascii_only(self):
        self.assertEqual(encode_text('A'), b'A\r\n')
        with self.assertRaises(ValueError):
            encode_text('é')


if __name__ == '__main__':
    unittest.main()
