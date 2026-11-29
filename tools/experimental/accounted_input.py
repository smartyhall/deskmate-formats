"""Opt-in keyboard diagnostics for the targeted-recovery 86Box patch.

One controller owns the held, unpaused guest throughout each transaction.
The server services one connection at a time. This client's lock serializes
its own calls. Status, mutation, and recovery observations are separate requests.
A second controller or process restart invalidates attribution to that request.
An uncertain mutation ends the transaction.
Reauthenticate, inspect the current queue and guest, then explicitly choose
whether to pump or cancel the observed request. Never resend it automatically.
"""
from deskmate_formats.automation.client import Client, FeatureUnavailable, ProtocolError


class AccountingClient(Client):
    required = {'input_queue', 'event_seq', 'input_accounting', 'wait_queue',
                'queue_pump', 'key_cancel', 'targeted_recovery'}

    def _invalid(self, message):
        self.close()
        raise ProtocolError(message)

    def _counts(self, data):
        fields = ('seq', 'generation', 'capacity', 'accepted', 'forwarded',
                  'dropped', 'pending', 'queue')
        if not isinstance(data, dict) or any(
            type(data.get(k)) is not int or data[k] < 0 for k in fields
        ):
            self._invalid('missing or invalid accounting fields')
        if (data['capacity'] == 0 or not data['queue'] == data['pending'] <= data['capacity']
                or data['accepted'] != data['forwarded'] + data['dropped'] + data['pending']):
            self._invalid('inconsistent keyboard queue accounting')
        return {k: data[k] for k in fields}

    def input_state(self):
        status = self.status()
        caps = status.get('caps', [])
        if not isinstance(caps, list) or any(type(c) is not str for c in caps):
            self._invalid('invalid diagnostic capabilities')
        if not self.required.issubset(caps):
            raise FeatureUnavailable('targeted input accounting unavailable')
        if status.get('held') is not True or status.get('paused') is not False:
            self._invalid('diagnostic requires a held, unpaused guest')
        data = status.get('input')
        state = self._counts(data)
        if data.get('accounting') is not True:
            self._invalid('emulator reported an accounting failure')
        return state

    def key(self, action, *codes):
        with self.lock:
            before = self.input_state()
            previous = getattr(self, '_last_completion', None)
            if previous is not None and before != previous:
                self._invalid('queue changed since previous completion')
            if before['pending'] or len(codes) > before['capacity']:
                raise ProtocolError('pending queue or insufficient capacity')
            reply = super().key(action, *codes)
            after = self._counts(reply)
            expected = dict(before, seq=before['seq'] + 1,
                            accepted=before['accepted'] + len(codes),
                            forwarded=before['forwarded'] + len(codes))
            if (after != expected or type(reply.get('replaced')) is not int
                    or reply['replaced'] != 0 or reply.get('held') is not True
                    or reply.get('events') != len(codes) or 'matched' in reply):
                self._invalid('request did not forward every event in the same generation')
            self._last_completion = after
            return reply

    def wait_queue(self, timeout_ms):
        """Compatibility wait for a completed key. Pumping needs an explicit target."""
        with self.lock:
            state = self.input_state()
            if state['pending']:
                raise ProtocolError('choose an explicit recovery target for pending keys')
            return self.recover_keys(state['generation'], state['seq'], timeout_ms=timeout_ms)

    def recover_keys(self, generation, seq, *, cancel=False, timeout_ms=1000):
        """Reconcile only this observed request. Return partial progress on timeout."""
        if (any(type(n) is not int or n < 0 for n in (generation, seq))
                or type(timeout_ms) is not int or not 1 <= timeout_ms <= 600000
                or type(cancel) is not bool):
            raise ValueError('invalid recovery target or bounds')
        with self.lock:
            before = self.input_state()
            if (generation, seq) != (before['generation'], before['seq']):
                raise ProtocolError('stale recovery target')
            command = 'key cancel' if cancel else f'wait queue {timeout_ms}'
            result = self._call(f'{command} {generation} {seq}')
            if ('stopped' in result or result.get('held') is not True
                    or any(type(result.get(k)) is not int or result[k] != before[k]
                           for k in ('generation', 'seq'))):
                self._invalid('interrupted or unexpected recovery receipt')
            after = self.input_state()
            moved = before['pending'] - after['pending']
            expected = dict(before, pending=after['pending'], queue=after['pending'])
            if cancel:
                expected['dropped'] += moved
                if (type(result.get('cancelled')) is not int or result['cancelled'] != moved
                        or after['pending'] or type(result.get('dropped')) is not int
                        or result['dropped'] != expected['dropped']):
                    self._invalid('incomplete cancellation receipt')
            else:
                expected['forwarded'] += moved
                if (self._counts(result) != after
                        or result.get('matched') is not (after['pending'] == 0)):
                    self._invalid('inconsistent queue wait receipt')
            if moved < 0 or after != expected:
                self._invalid('recovery counters diverged')
            self._last_completion = after
            self.last_key_seq = seq
            return result
