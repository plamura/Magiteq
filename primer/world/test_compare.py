"""Synthetic behavioural checks; never contact an API or use child dialogue."""
import copy
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from compare_core import AXES, Comparison, CompareError


def empty_patch():
    return {'memories': [], 'mindset': [], 'delete_memory_ids': [], 'delete_mindset_ids': []}


class FakeProvider:
    model = 'gpt-5.4'

    def __init__(self):
        self.calls = []
        self.gate = threading.Event()
        self.gate.set()
        self.entered = threading.Event()
        self.invalid = False
        self.speech_calls = 0
        self.speech_gate = threading.Event()
        self.speech_gate.set()
        self.speech_entered = threading.Event()

    def _record(self, name, payload):
        self.calls.append((name, copy.deepcopy(payload)))
        self.entered.set()
        if not self.gate.wait(5):
            raise RuntimeError('test_gate_timeout')

    def text(self, instructions, messages):
        self._record('actor', {'instructions': instructions, 'messages': messages})
        return {'text': 'Guarda, una mappa piegata!', 'usage': {'input_tokens': 12, 'output_tokens': 9}, 'elapsed_ms': 7}

    def structured(self, instructions, payload, schema, schema_name):
        self._record(schema_name, payload)
        if schema_name == 'continuity_patch':
            uid = payload['completed_turns'][0]['id']
            text = payload['completed_turns'][0]['text']
        else:
            uid = payload['user_turn']['id']
            text = payload['user_turn']['text']
        proposal = empty_patch()
        proposal['memories'] = [{'id': 'map', 'text': text, 'evidence_ids': [uid]}]
        if self.invalid:
            proposal['memories'][0]['evidence_ids'] = ['invented_evidence']
        if schema_name == 'continuity_patch':
            output = proposal
        else:
            output = {'line': 'La mia mappa ha un’isola senza nome.', 'character_patch': proposal,
                      'author_notes': [{'id': 'thread', 'text': 'Un’isola ancora da inventare.', 'confidence': 'tentative', 'evidence_ids': [uid]}],
                      'delete_author_note_ids': []}
        return {'data': output, 'usage': {'input_tokens': 18, 'output_tokens': 24}, 'elapsed_ms': 11}

    def speech(self, text, actor, language):
        self.speech_calls += 1
        self.speech_entered.set()
        if not self.speech_gate.wait(5):
            raise RuntimeError('test_gate_timeout')
        return {'audio': b'ID3synthetic-test-audio', 'elapsed_ms': 2}


def fictional_profile(**overrides):
    return dict(language='it', age=9, gender='girl', nickname='Nina', adult=True,
                fictional=True, retain=True, **overrides)


def wait_for(predicate, timeout=3):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.005)
    raise AssertionError('Synthetic worker did not complete')


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.provider = FakeProvider()
        self.app = Comparison(self.temp.name, provider=self.provider)
        self.trial = self.app.new(fictional_profile())['id']
        self.sequence = 0

    def tearDown(self):
        self.provider.gate.set()
        self.provider.speech_gate.set()
        self.app.close()
        wait_for(lambda: self.app.slots._value == 2)
        self.temp.cleanup()

    def turn(self, text='Ho inventato un’isola con case su ruote.'):
        self.sequence += 1
        result = self.app.turn({'trial': self.trial, 'request_id': 'r' + str(self.sequence), 'text': text})
        wait_for(lambda: self.app.state(self.trial)['job']['status'] in ('ready', 'failed'))
        return result['job']

    def keep(self, text='Ho inventato un’isola con case su ruote.'):
        job = self.turn(text)
        self.assertEqual(self.app.state(self.trial)['job']['status'], 'ready')
        return self.app.accept({'trial': self.trial, 'job': job})['rounds'][-1]['id']

    def rate(self, identifier):
        values = {axis: None for axis in AXES}
        values['age'] = 3
        return self.app.rate({'trial': self.trial, 'round_id': identifier,
                              'ratings': {'A': values, 'B': values}, 'preference': 'tie', 'comment': ''})

    def test_same_seed_independent_branches_and_adult_gates(self):
        branches = self.app.trials[self.trial]['branches']
        self.assertEqual(branches['current'], branches['author'])
        self.assertIsNot(branches['current']['actors']['lumi'], branches['author']['actors']['lumi'])
        for field in ('adult', 'fictional', 'retain'):
            profile = fictional_profile()
            profile[field] = False
            with self.assertRaisesRegex(CompareError, 'adult_fiction_consent_required'):
                self.app.new(profile)
        for age in (True, 6, 12):
            profile = fictional_profile()
            profile['age'] = age
            with self.assertRaises(CompareError):
                self.app.new(profile)

    def test_draft_changes_nothing_and_accept_commits_both_once(self):
        before = copy.deepcopy(self.app.trials[self.trial]['branches'])
        job = self.turn()
        self.assertEqual(self.app.trials[self.trial]['branches'], before)
        public = self.app.state(self.trial)
        self.assertIn('user', public['job'])
        self.assertEqual(set(public['job']['replies']), {'A', 'B'})
        self.app.accept({'trial': self.trial, 'job': job})
        self.app.accept({'trial': self.trial, 'job': job})
        self.assertEqual(self.app.state(self.trial)['turn_count'], 1)
        for branch in self.app.trials[self.trial]['branches'].values():
            self.assertEqual(len(branch['actors']['wizard']['memories']['learned']), 1)
            self.assertEqual(branch['actors']['lumi'], before['current']['actors']['lumi'])
            self.assertEqual(branch['actors']['wizard']['soul'], before['current']['actors']['wizard']['soul'])

    def test_discard_retains_no_dialogue_only_hash_and_attempt(self):
        text = 'Un’isola inventata con un faro di limoni.'
        job = self.turn(text)
        self.app.cancel({'trial': self.trial, 'job': job})
        raw = (Path(self.temp.name) / (self.trial + '.json')).read_text()
        self.assertNotIn(text, raw)
        self.assertNotIn('La mia mappa', raw)
        index = json.loads(raw)['requests']['r1']
        self.assertEqual(set(index), {'id', 'digest'})
        self.assertEqual(len(index['digest']), 64)
        self.assertEqual(self.app.state(self.trial)['attempts'], 1)
        self.assertEqual(self.app.state(self.trial)['turn_count'], 0)

    def test_cancel_inflight_blocks_late_commit_and_recovers_slots(self):
        self.provider.gate.clear()
        job = self.app.turn({'trial': self.trial, 'request_id': 'pending', 'text': 'Una scala per le nuvole.'})['job']
        self.assertTrue(self.provider.entered.wait(1))
        self.app.cancel({'trial': self.trial, 'job': job})
        self.provider.gate.set()
        wait_for(lambda: self.app.slots._value == 2)
        self.assertIsNone(self.app.state(self.trial)['job'])
        self.assertEqual(self.app.state(self.trial)['turn_count'], 0)
        self.assertNotIn('continuity_patch', [name for name, _ in self.provider.calls])

    def test_idempotent_request_does_not_double_bill(self):
        body = {'trial': self.trial, 'request_id': 'same', 'text': 'Una casa su ruote.'}
        first = self.app.turn(body)
        self.assertEqual(first, self.app.turn(body))
        with self.assertRaisesRegex(CompareError, 'request_id_reused'):
            self.app.turn({**body, 'text': 'Testo diverso.'})
        wait_for(lambda: self.app.state(self.trial)['job']['status'] == 'ready')
        self.assertEqual(len(self.provider.calls), 3)
        self.assertEqual(self.app.state(self.trial)['attempts'], 1)

    def test_invalid_patch_fails_whole_pair(self):
        before = copy.deepcopy(self.app.trials[self.trial]['branches'])
        self.provider.invalid = True
        job = self.turn()
        self.assertEqual(self.app.state(self.trial)['job']['status'], 'failed')
        with self.assertRaisesRegex(CompareError, 'exchange_unavailable'):
            self.app.accept({'trial': self.trial, 'job': job})
        self.assertEqual(self.app.trials[self.trial]['branches'], before)

    def test_actor_contexts_separate_and_return_uses_memory(self):
        self.keep('La mia isola si chiama Zaffera.')
        self.app.encounter({'trial': self.trial, 'action': 'introduce'})
        self.assertEqual(self.app.state(self.trial)['encounter'], 1)
        for branch in self.app.trials[self.trial]['branches'].values():
            self.assertEqual(branch['history'], [])
            learned = branch['actors']['lumi']['memories']['learned']
            self.assertEqual([x['id'] for x in learned], ['introduction'])
        self.provider.calls.clear()
        self.keep('Vorrei disegnare una barca rossa.')
        current = next(data for name, data in self.provider.calls if name == 'actor')
        author = next(data for name, data in self.provider.calls if name == 'authored_exchange')
        self.assertNotIn('Zaffera', current['instructions'])
        self.assertNotIn('author_notes', current['instructions'])
        self.assertEqual(author['profile']['nickname'], '')
        self.assertEqual(current['messages'], [{'role': 'user', 'content': 'Vorrei disegnare una barca rossa.'}])
        self.app.encounter({'trial': self.trial, 'action': 'return'})
        self.provider.calls.clear()
        self.keep('Eccomi di nuovo.')
        current = next(data for name, data in self.provider.calls if name == 'actor')
        self.assertIn('barca rossa', current['instructions'])
        self.assertEqual(len(current['messages']), 1)
        self.assertEqual(self.app.state(self.trial)['encounter'], 2)

    def test_blind_until_rated_reveal_then_read_only(self):
        identifier = self.keep()
        for result in (self.app.state(self.trial), self.app.report(self.trial)):
            self.assertNotIn('mapping', result)
            self.assertNotIn('inspection', result)
            self.assertFalse(result.get('metrics'))
        with self.assertRaisesRegex(CompareError, 'rating_required'):
            self.app.reveal({'trial': self.trial})
        with self.assertRaisesRegex(CompareError, 'rating_required'):
            self.app.speech({'trial': self.trial, 'round_id': identifier, 'column': 'A'})
        self.rate(identifier)
        public = self.app.reveal({'trial': self.trial})
        self.assertEqual(set(public['mapping'].values()), {'current', 'author'})
        self.assertTrue(self.app.report(self.trial)['metrics'])
        with self.assertRaisesRegex(CompareError, 'trial_revealed'):
            self.app.turn({'trial': self.trial, 'request_id': 'after', 'text': 'Ciao.'})
        with self.assertRaisesRegex(CompareError, 'trial_revealed'):
            self.rate(identifier)

    def test_nullable_scores_need_one_common_axis_and_no_booleans(self):
        identifier = self.keep()
        empty = {axis: None for axis in AXES}
        body = {'trial': self.trial, 'round_id': identifier, 'ratings': {'A': empty, 'B': empty}, 'preference': 'tie', 'comment': ''}
        with self.assertRaisesRegex(CompareError, 'rating_required'):
            self.app.rate(body)
        body['ratings'] = {'A': {**empty, 'age': 4}, 'B': {**empty, 'attention': 4}}
        with self.assertRaisesRegex(CompareError, 'rating_required'):
            self.app.rate(body)
        body['ratings'] = {'A': {**empty, 'age': True}, 'B': {**empty, 'age': 4}}
        with self.assertRaises(CompareError):
            self.app.rate(body)
        self.rate(identifier)

    def test_saved_rating_survives_pending_exchange_resolution_before_reveal(self):
        for action in ('accept', 'cancel'):
            with self.subTest(action=action):
                self.trial = self.app.new(fictional_profile())['id']
                first = self.keep()
                self.rate(first)
                mapping = copy.deepcopy(self.app.trials[self.trial]['mapping'])
                ratings = copy.deepcopy(self.app.state(self.trial)['rounds'][0]['ratings'])
                pending = self.turn('Un’altra idea per la mappa.')
                with self.assertRaisesRegex(CompareError, 'finish_pending_exchange'):
                    self.app.reveal({'trial': self.trial})
                self.assertNotIn('mapping', self.app.state(self.trial))
                getattr(self.app, action)({'trial': self.trial, 'job': pending})
                self.assertEqual(self.app.state(self.trial)['rounds'][0]['ratings'], ratings)
                result = self.app.reveal({'trial': self.trial})
                self.assertEqual(result['mapping'], mapping)
                self.assertTrue(result['revealed'])
                self.assertEqual(result['turn_count'], 2 if action == 'accept' else 1)

    def test_failed_disk_write_does_not_commit_acceptance(self):
        job = self.turn()
        before = copy.deepcopy(self.app.trials[self.trial])
        with patch('compare_core.os.replace', side_effect=OSError('synthetic full disk')):
            with self.assertRaises(OSError):
                self.app.accept({'trial': self.trial, 'job': job})
        self.assertEqual(self.app.trials[self.trial], before)
        disk = json.loads((Path(self.temp.name) / (self.trial + '.json')).read_text())
        self.assertEqual(disk['rounds'], [])
        self.app.accept({'trial': self.trial, 'job': job})
        self.assertEqual(self.app.state(self.trial)['turn_count'], 1)

    def test_reservation_disk_failure_makes_no_paid_call(self):
        with patch('compare_core.os.replace', side_effect=OSError('synthetic full disk')):
            with self.assertRaises(OSError):
                self.app.turn({'trial': self.trial, 'request_id': 'failure', 'text': 'Ciao.'})
        self.assertFalse(self.provider.calls)
        self.assertEqual(self.app.jobs, {})
        self.assertEqual(self.app.state(self.trial)['attempts'], 0)
        self.assertEqual(self.app.slots._value, 2)

    def test_reopen_recovers_pending_and_preserves_corrupt_file(self):
        identifier = self.keep()
        self.rate(identifier)
        self.provider.gate.clear()
        self.app.turn({'trial': self.trial, 'request_id': 'interrupted', 'text': 'Testo non conservato.'})
        self.app.close()
        self.provider.gate.set()
        wait_for(lambda: self.app.slots._value == 2)
        bad = Path(self.temp.name) / ('a' * 32 + '.json')
        bad.write_text('{not json')
        reopened = Comparison(self.temp.name)
        try:
            self.assertFalse(reopened.available)
            self.assertEqual(reopened.state(self.trial)['turn_count'], 1)
            self.assertIsNone(reopened.state(self.trial)['job'])
            self.assertEqual(reopened.report(self.trial)['failures'][-1]['error'], 'process_interrupted')
            self.assertEqual(reopened.unreadable, 1)
            self.assertEqual(bad.read_text(), '{not json')
            raw = (Path(self.temp.name) / (self.trial + '.json')).read_text()
            self.assertNotIn('Testo non conservato', raw)
            self.assertNotIn('api_key', raw)
        finally:
            reopened.close()

    def test_attempt_limit_includes_discarded_and_failed_pairs(self):
        for _ in range(18):
            job = self.turn()
            self.app.cancel({'trial': self.trial, 'job': job})
        with self.assertRaisesRegex(CompareError, 'trial_limit'):
            self.app.turn({'trial': self.trial, 'request_id': 'over', 'text': 'Ciao.'})
        self.assertEqual(self.app.state(self.trial)['attempts'], 18)
        self.assertEqual(len(self.provider.calls), 54)

    def test_speech_cache_and_request_limit(self):
        identifier = self.keep()
        self.rate(identifier)
        body = {'trial': self.trial, 'round_id': identifier, 'column': 'A'}
        self.assertEqual(self.app.speech(body), self.app.speech(body))
        self.assertEqual(self.provider.speech_calls, 1)
        for _ in range(35):
            self.app.audio_cache.clear()
            self.app.speech(body)
        self.app.audio_cache.clear()
        with self.assertRaisesRegex(CompareError, 'speech_limit'):
            self.app.speech(body)
        self.assertEqual(self.provider.speech_calls, 36)

    def test_delete_during_speech_blocks_late_audio_and_removes_state(self):
        identifier = self.keep()
        self.rate(identifier)
        self.provider.speech_gate.clear()
        errors = []
        def speak():
            try:
                self.app.speech({'trial': self.trial, 'round_id': identifier, 'column': 'A'})
            except CompareError as error:
                errors.append(str(error))
        thread = threading.Thread(target=speak)
        thread.start()
        self.assertTrue(self.provider.speech_entered.wait(1))
        self.app.delete({'trial': self.trial})
        self.provider.speech_gate.set()
        thread.join(2)
        self.assertFalse(thread.is_alive())
        self.assertEqual(errors, ['trial_unavailable'])
        self.assertFalse(self.app.audio_cache)
        self.assertFalse((Path(self.temp.name) / (self.trial + '.json')).exists())

    def test_delete_during_generation_blocks_late_history(self):
        self.provider.gate.clear()
        self.app.turn({'trial': self.trial, 'request_id': 'delete', 'text': 'Una mappa.'})
        self.assertTrue(self.provider.entered.wait(1))
        self.app.delete({'trial': self.trial})
        self.provider.gate.set()
        wait_for(lambda: self.app.slots._value == 2)
        self.assertFalse(self.app.jobs)
        self.assertNotIn(self.trial, self.app.trials)
        self.assertFalse((Path(self.temp.name) / (self.trial + '.json')).exists())


if __name__ == '__main__':
    unittest.main()
