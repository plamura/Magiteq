"""Synthetic concurrency, durability and knowledge-boundary checks; no API calls."""
import copy
import json
from pathlib import Path
import secrets
import tempfile
import threading
import time
import unittest

from author_voice_core import AuthorVoice, _speech_key
from compare_core import CompareError


class ControlledProvider:
    model = 'gpt-5.4'
    author_effort = 'low'
    transcription_model = 'gpt-4o-transcribe'
    realtime_model = 'gpt-realtime-2.1'

    def __init__(self):
        self.tail = threading.Event()
        self.line_gate = threading.Event()
        self.line_gate.set()
        self.payloads = []
        self.handshakes = []
        self.speech_calls = []
        self.line = 'Quella vela la immagini rossa?'
        self.bad_patch = False
        self.finished = threading.Event()

    def realtime(self, sdp, language, actor, voice):
        self.handshakes.append((sdp, language, actor, voice))
        return {'sdp': 'v=0\r\n', 'elapsed_ms': 1,
                'performance_instructions': 'Speak the authored line with warmth and curiosity.'}

    def author_stream(self, instructions, payload, schema, on_line, cancel):
        self.payloads.append(copy.deepcopy(payload))
        line = self.line
        self.line_gate.wait(3)
        on_line(line)
        self.tail.wait(3)
        data = {'line': line, 'character_patch': {
            'memories': [{'id': 'project', 'text': 'Il visitatore immagina una vela.',
                          'evidence_ids': [payload['user_turn']['id']]}],
            'mindset': [], 'delete_memory_ids': [], 'delete_mindset_ids': []},
            'author_notes': [], 'delete_author_note_ids': []}
        if self.bad_patch:
            data['character_patch']['memories'][0]['evidence_ids'] = ['invented_evidence']
        self.finished.set()
        return {'data': data, 'usage': {'total_tokens': 50}, 'elapsed_ms': 12, 'line_ms': 1, 'first_text_ms': 5}

    def speech_stream(self, *args, **kwargs):
        self.speech_calls.append((args, kwargs))
        raise AssertionError('Native Realtime must not call TTS')


def wait_for(predicate):
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(.005)
    raise AssertionError('Background operation did not reach the expected state')


class VoiceStateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.provider = ControlledProvider()
        self.engine = AuthorVoice(self.temp.name, provider=self.provider)
        self.trial = self.new()
        self.session = self.start(self.trial)

    def tearDown(self):
        self.provider.tail.set()
        self.provider.line_gate.set()
        self.engine.close()
        self.temp.cleanup()

    def new(self, **changes):
        body = dict(language='it', age=9, gender='girl', nickname='Nora', voice='marin',
                    adult=True, fictional=True, retain=True)
        body.update(changes)
        return self.engine.new(body)['state']['id']

    def start(self, trial):
        return self.engine.start(dict(trial=trial, sdp='v=0\r\n', adult=True,
                                      fictional=True, retain=True, start_id=secrets.token_hex(8)))['session']

    def turn(self, text='Sto inventando una vela.', request='one', session=None):
        return self.engine.turn(dict(session=session or self.session, request_id=request,
                                     text=text, stt_delay_ms=120))['turn']

    def record(self, identifier):
        return next(t for t in self.engine.report(self.trial)['turns'] if t['id'] == identifier)

    def ack(self, identifier, status='completed', session=None, spoken_text=None):
        return self.engine.ack(dict(session=session or self.session, turn=identifier,
            status=status, first_audio_ms=300, playback_ms=500, end_to_audio_ms=430, audio_gaps=2,
            spoken_text=self.record(identifier)['line'] if spoken_text is None else spoken_text))

    def line_ready(self, identifier):
        wait_for(lambda: self.engine.jobs[identifier]['line_emitted'])

    def commit(self, identifier):
        self.line_ready(identifier)
        self.ack(identifier)
        self.provider.tail.set()
        wait_for(lambda: self.record(identifier)['memory_status'] == 'committed')

    def test_authored_line_precedes_bookkeeping_and_user_is_durable_first(self):
        identifier = self.turn()
        self.line_ready(identifier)
        saved = json.loads((Path(self.temp.name) / (self.trial + '.json')).read_text())
        self.assertEqual(saved['turns'][0]['user'], 'Sto inventando una vela.')
        self.assertEqual(saved['actors']['wizard']['memories']['learned'], [])
        self.ack(identifier)
        self.assertEqual(self.record(identifier)['delivery'], 'completed')
        self.assertEqual(self.record(identifier)['memory_status'], 'pending')
        self.provider.tail.set()
        wait_for(lambda: self.record(identifier)['memory_status'] == 'committed')
        self.assertEqual(len(self.engine.report(self.trial)['actors']['wizard']['memories']['learned']), 1)
        self.assertEqual(self.provider.speech_calls, [])
        self.assertEqual(self.record(identifier)['performed_line'], self.record(identifier)['line'])
        self.assertEqual(self.record(identifier)['metrics']['end_to_audio_ms'], 430)
        self.assertEqual(self.record(identifier)['metrics']['audio_gaps'], 2)

    def test_interrupt_discards_proposals_but_recovers_user_history(self):
        first = self.turn()
        self.line_ready(first)
        self.ack(first, 'interrupted')
        self.provider.tail.set()
        self.provider.finished.wait(2)
        self.assertEqual(self.record(first)['delivery'], 'interrupted')
        second = self.turn('La vela dovrebbe essere verde.', 'two')
        wait_for(lambda: len(self.provider.payloads) == 2)
        payload = self.provider.payloads[-1]
        self.assertEqual(payload['history'], [{'id': 'u_' + first, 'role': 'user', 'content': 'Sto inventando una vela.'}])
        self.assertEqual(payload['delivery_notices'][0]['delivery'], 'interrupted')
        self.assertEqual(payload['actors']['wizard']['memories']['learned'], [])
        self.commit(second)

    def test_completed_playback_memory_finishes_after_stop(self):
        identifier = self.turn()
        self.line_ready(identifier)
        self.ack(identifier)
        self.engine.stop({'session': self.session})
        self.provider.tail.set()
        wait_for(lambda: self.record(identifier)['memory_status'] == 'committed')
        self.assertFalse(self.engine.state(self.trial)['active'])

    def test_old_session_interrupt_cannot_cancel_resumed_turn(self):
        old_session = self.session
        self.engine.stop({'session': old_session})
        self.session = self.start(self.trial)
        identifier = self.turn()
        self.line_ready(identifier)
        self.engine.interrupt({'session': old_session})
        self.engine.stop({'session': old_session})
        self.assertEqual(self.record(identifier)['delivery'], 'pending')
        self.assertFalse(self.engine.jobs[identifier]['cancel'].is_set())
        self.commit(identifier)

    def test_spoken_word_boundaries_signs_and_decimals_cannot_disappear(self):
        for authored, spoken in [('La risposta è -3.', 'La risposta è 3.'),
                                 ('Misura 1.5 metri.', 'Misura 15 metri.'),
                                 ('Misura 1,5 metri.', 'Misura 15 metri.'),
                                 ('Un amico.', 'Una mico.')]:
            with self.subTest(authored=authored):
                self.assertNotEqual(_speech_key(authored), _speech_key(spoken))
        self.assertEqual(_speech_key('«Ciao, NILO!»'), _speech_key('ciao nilo'))
        self.provider.line = 'La risposta è -3.'
        identifier = self.turn()
        self.line_ready(identifier)
        self.assertFalse(self.ack(identifier, spoken_text='La risposta è 3.')['speech_match'])
        self.provider.tail.set()
        self.provider.finished.wait(2)
        self.assertEqual(self.record(identifier)['memory_status'], 'not_committed_speech_mismatch')
        self.assertEqual(self.engine.report(self.trial)['actors']['wizard']['memories']['learned'], [])

    def test_duplicate_requests_and_acknowledgements_do_not_repeat_calls(self):
        identifier = self.turn()
        self.assertEqual(identifier, self.turn())
        with self.assertRaises(CompareError):
            self.turn('Changed text with same request id')
        self.commit(identifier)
        self.ack(identifier)
        self.assertEqual(len(self.provider.payloads), 1)
        self.assertEqual(self.provider.speech_calls, [])
        self.assertEqual(len(self.engine.report(self.trial)['turns']), 1)

    def test_mismatch_retains_actual_words_in_next_history_and_after_restart(self):
        identifier = self.turn()
        self.line_ready(identifier)
        spoken = 'Quella vela la immagini verde?'
        self.assertFalse(self.ack(identifier, spoken_text=spoken)['speech_match'])
        self.provider.tail.set()
        wait_for(lambda: self.engine.trials[self.trial]['active_job'] is None)
        self.assertEqual(self.engine.state(self.trial)['transcript'][-1]['text'], spoken)
        self.assertEqual(self.record(identifier)['line'], self.provider.line)
        self.assertEqual(self.engine.report(self.trial)['actors']['wizard']['memories']['learned'], [])
        self.turn('Verde, sì.', 'second')
        wait_for(lambda: len(self.provider.payloads) == 2)
        self.assertEqual(self.provider.payloads[-1]['history'][1]['content'], spoken)
        self.engine.close()
        reopened = AuthorVoice(self.temp.name, provider=ControlledProvider())
        try:
            self.assertEqual(reopened.report(self.trial)['turns'][0]['performed_line'], spoken)
            self.assertFalse(reopened.report(self.trial)['turns'][0]['speech_match'])
            self.assertEqual(reopened.state(self.trial)['transcript'][1]['text'], spoken)
        finally:
            reopened.close()

    def test_pre_realtime_trial_keeps_completed_history_and_learned_state(self):
        identifier = self.turn()
        self.commit(identifier)
        legacy = copy.deepcopy(self.engine.trials[self.trial])
        for field in ('speech_backend', 'realtime_model', 'realtime_effort',
                      'transcription_model', 'author_effort'):
            legacy.pop(field, None)
        for turn in legacy['turns']:
            for field in ('speech_backend', 'realtime_model', 'realtime_effort',
                          'transcription_model', 'author_effort', 'performed_line', 'speech_match'):
                turn.pop(field, None)
        legacy['reasoning'] = 'medium'
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / (self.trial + '.json')).write_text(json.dumps(legacy))
            reopened = AuthorVoice(directory, provider=ControlledProvider())
            try:
                self.assertEqual(reopened.unreadable, 0)
                self.assertEqual(reopened.state(self.trial)['transcript'][-1]['text'], self.provider.line)
                self.assertEqual(reopened.report(self.trial)['actors'], legacy['actors'])
                self.assertEqual(reopened.report(self.trial)['current_settings']['speech_backend'], 'realtime')
            finally:
                reopened.close()

    def test_complete_ack_requires_authored_line_and_final_spoken_text(self):
        self.provider.line_gate.clear()
        identifier = self.turn()
        with self.assertRaisesRegex(CompareError, 'authored_line_not_ready'):
            self.ack(identifier, spoken_text='Una frase inventata.')
        self.assertEqual(self.record(identifier)['delivery'], 'pending')
        self.provider.line_gate.set()
        self.line_ready(identifier)
        for text in ('', '   '):
            with self.assertRaisesRegex(CompareError, 'spoken_text_required'):
                self.ack(identifier, spoken_text=text)
        with self.assertRaisesRegex(CompareError, 'spoken_text_required'):
            self.engine.ack(dict(session=self.session, turn=identifier, status='completed',
                first_audio_ms=300, playback_ms=500, end_to_audio_ms=430))
        with self.assertRaisesRegex(CompareError, 'invalid_spoken_text'):
            self.ack(identifier, spoken_text='x' * 2001)
        self.commit(identifier)

    def test_delete_cannot_be_undone_by_late_model_result(self):
        identifier = self.turn()
        self.line_ready(identifier)
        self.engine.delete({'trial': self.trial})
        self.provider.tail.set()
        self.provider.finished.wait(2)
        self.assertFalse((Path(self.temp.name) / (self.trial + '.json')).exists())
        self.assertNotIn(self.trial, self.engine.trials)
        self.assertEqual(self.engine.sessions[self.session]['events'], [])

    def test_bad_patch_cannot_erase_actually_completed_dialogue(self):
        self.provider.bad_patch = True
        identifier = self.turn()
        self.line_ready(identifier)
        self.ack(identifier)
        self.provider.tail.set()
        wait_for(lambda: self.record(identifier)['memory_status'] == 'not_committed_error')
        self.assertEqual(self.record(identifier)['delivery'], 'completed')
        self.assertEqual(self.engine.report(self.trial)['actors']['wizard']['memories']['learned'], [])
        next_id = self.turn('Verde!', 'two')
        wait_for(lambda: len(self.provider.payloads) == 2)
        history = self.provider.payloads[-1]['history']
        self.assertEqual(history[1]['role'], 'assistant')
        self.assertEqual(history[1]['content'], self.record(identifier)['line'])
        self.assertNotEqual(next_id, identifier)

    def test_restart_does_not_turn_unacknowledged_audio_into_memory(self):
        identifier = self.turn()
        self.line_ready(identifier)
        other = AuthorVoice(self.temp.name, provider=ControlledProvider())
        try:
            record = other.report(self.trial)['turns'][0]
            self.assertEqual(record['delivery'], 'unknown_after_restart')
            self.assertEqual(record['memory_status'], 'not_committed_after_restart')
            self.assertFalse(other.state(self.trial)['active'])
        finally:
            other.close()

    def test_introduction_shares_only_explicit_name_and_other_trials_are_isolated(self):
        first = self.turn('Il mio progetto segreto è una vela.')
        self.commit(first)
        self.assertEqual(self.provider.payloads[0]['profile']['nickname'], '')
        self.engine.stop({'session': self.session})
        state = self.engine.encounter({'trial': self.trial, 'action': 'introduce'})
        self.assertEqual(state['actor'], 'lumi')
        self.session = self.start(self.trial)
        second = self.turn('Ciao Lumi.', 'two')
        wait_for(lambda: len(self.provider.payloads) == 2)
        payload = self.provider.payloads[-1]
        self.assertEqual(payload['history'], [])
        learned = payload['actors']['lumi']['memories']['learned']
        self.assertEqual([n['id'] for n in learned], ['introduction'])
        self.assertIn('Nora', learned[0]['text'])
        self.commit(second)
        other = self.new(nickname='Leo', gender='boy', voice='cedar')
        self.assertEqual(self.engine.report(other)['actors']['lumi']['memories']['learned'], [])
        self.assertEqual(self.engine.report(other)['turns'], [])

    def test_events_deliver_authored_line_without_pcm_and_bound_cursor(self):
        identifier = self.turn()
        self.line_ready(identifier)
        result = self.engine.events(self.session, 0, wait=0)
        kinds = [e['type'] for e in result['events']]
        self.assertIn('line', kinds)
        self.assertNotIn('audio', kinds)
        self.assertNotIn('audio_end', kinds)
        last = result['events'][-1]['id']
        self.engine.events(self.session, last, wait=0)
        self.assertEqual(self.engine.sessions[self.session]['buffer_bytes'], 0)
        with self.assertRaises(CompareError):
            self.engine.events(self.session, last + 100, wait=0)

    def test_invalid_consent_and_nonfinite_metrics_make_no_request(self):
        with self.assertRaises(CompareError):
            self.new(adult=False)
        with self.assertRaises(CompareError):
            self.engine.turn(dict(session=self.session, request_id='bad', text='Hello', stt_delay_ms=float('nan')))
        self.assertEqual(self.provider.payloads, [])

    def test_start_allowance_survives_trial_deletion_and_restart(self):
        self.engine.delete({'trial': self.trial})
        for name in ('One', 'Two', 'Three'):
            trial = self.new(nickname=name)
            self.start(trial)
            self.engine.delete({'trial': trial})
        blocked = self.new(nickname='Four')
        with self.assertRaisesRegex(CompareError, 'session_rate_limit'):
            self.start(blocked)
        reopened = AuthorVoice(self.temp.name, provider=ControlledProvider())
        try:
            with self.assertRaisesRegex(CompareError, 'session_rate_limit'):
                reopened.start(dict(trial=blocked, sdp='v=0\r\n', adult=True, fictional=True, retain=True, start_id='restart'))
        finally:
            reopened.close()

    def test_stop_overtaking_start_prevents_handshake(self):
        self.engine.stop({'session': self.session})
        self.engine.stop_pending({'trial': self.trial, 'start_id': 'cancel-before-offer'})
        with self.assertRaisesRegex(CompareError, 'start_cancelled'):
            self.engine.start(dict(trial=self.trial, sdp='v=0\r\n', adult=True, fictional=True,
                                   retain=True, start_id='cancel-before-offer'))
        self.assertFalse(self.engine.state(self.trial)['active'])

    def test_stop_during_handshake_does_not_leave_trial_active(self):
        self.engine.stop({'session': self.session})
        entered, release = threading.Event(), threading.Event()
        errors = []
        def handshake(sdp, language, actor, voice):
            entered.set()
            release.wait(2)
            return {'sdp': 'v=0\r\n'}
        self.provider.realtime = handshake
        def run():
            try:
                self.engine.start(dict(trial=self.trial, sdp='v=0\r\n', adult=True, fictional=True,
                                       retain=True, start_id='cancel-during-offer'))
            except CompareError as error:
                errors.append(str(error))
        worker = threading.Thread(target=run)
        worker.start()
        self.assertTrue(entered.wait(2))
        self.engine.stop_pending({'trial': self.trial, 'start_id': 'cancel-during-offer'})
        self.assertFalse(self.engine.state(self.trial)['active'])
        release.set()
        worker.join(2)
        self.assertEqual(errors, ['session_ended'])

    def test_late_completed_receipt_after_bad_tail_preserves_playback_not_edits(self):
        self.provider.bad_patch = True
        identifier = self.turn()
        self.line_ready(identifier)
        self.provider.tail.set()
        wait_for(lambda: self.record(identifier)['delivery'] == 'failed')
        self.ack(identifier)
        self.assertEqual(self.record(identifier)['delivery'], 'completed')
        self.assertEqual(self.record(identifier)['memory_status'], 'not_committed_error')
        self.assertEqual(self.engine.report(self.trial)['actors']['wizard']['memories']['learned'], [])

    def test_late_receipt_cannot_revive_interrupted_or_stopped_playback(self):
        self.provider.bad_patch = True
        identifier = self.turn()
        self.line_ready(identifier)
        self.provider.tail.set()
        wait_for(lambda: self.record(identifier)['delivery'] == 'failed')
        self.ack(identifier, 'interrupted')
        self.ack(identifier, 'completed')
        self.assertEqual(self.record(identifier)['delivery'], 'interrupted')
        other = self.turn(request='two')
        wait_for(lambda: self.record(other)['memory_status'] == 'not_committed_error')
        self.engine.stop({'session': self.session})
        self.ack(other)
        self.assertNotEqual(self.record(other)['delivery'], 'completed')


if __name__ == '__main__':
    unittest.main()
