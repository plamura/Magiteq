"""Synthetic transport checks; no paid requests, microphone or recordings."""
import io
import json
import threading
from types import SimpleNamespace
import unittest
import urllib.error
from unittest.mock import patch

from author_voice_provider import VoiceProvider
from compare_provider import ProviderError


SCHEMA = {
    'type': 'object', 'properties': {'line': {'type': 'string'},
                                    'notes': {'type': 'array', 'items': {'type': 'string'}}},
    'required': ['line', 'notes'], 'additionalProperties': False,
}
SDP = 'v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\n'


class Response:
    def __init__(self, raw, content_type='text/event-stream', width=37):
        self.raw = raw
        self.position = 0
        self.headers = {'Content-Type': content_type}
        self.width = width
        self.closed = False

    def read(self, size):
        if self.closed:
            raise OSError('private response body must not escape')
        end = min(len(self.raw), self.position + min(size, self.width))
        value = self.raw[self.position:end]
        self.position = end
        return value

    read1 = read

    def close(self):
        self.closed = True


def sse(event):
    return ('event: ' + event['type'] + '\r\ndata: ' +
            json.dumps(event, ensure_ascii=False) + '\r\n\r\n').encode('utf-8')


def delta(text, item='msg_1', output=0):
    return {'type': 'response.output_text.delta', 'item_id': item,
            'output_index': output, 'content_index': 0, 'delta': text}


def completed(text, status='completed', item='msg_1', content=None):
    return {'type': 'response.completed', 'response': {
        'status': status,
        'output': [{'id': item, 'type': 'message', 'role': 'assistant', 'status': 'completed',
                    'content': content if content is not None else [{'type': 'output_text', 'text': text}]}],
        'usage': {'input_tokens': 14, 'output_tokens': 8, 'total_tokens': 22,
                  'output_tokens_details': {'reasoning_tokens': 3}, 'private': 'omit'},
    }}


def stream(text, parts=None, final=None):
    return b''.join(sse(delta(part)) for part in (parts if parts is not None else [text])) + sse(
        final if final is not None else completed(text))


class VoiceProviderTests(unittest.TestCase):
    def setUp(self):
        self.provider = VoiceProvider('synthetic-key-not-a-secret')
        self.cancel = threading.Event()

    def call(self, response, callback=None):
        with patch('urllib.request.urlopen', return_value=response) as request:
            result = self.provider.author_stream('Write a short fictional line.', {}, SCHEMA,
                                                 callback or (lambda _: None), self.cancel)
        return result, request

    def assert_error(self, code, function):
        with self.assertRaises(ProviderError) as caught:
            function()
        self.assertEqual(caught.exception.code, code)
        self.assertEqual(str(caught.exception), code)

    def test_line_released_before_tail_with_unicode_and_split_escape(self):
        line = 'C’è una luce. "Guarda!" 🌙\nDavvero?'
        text = json.dumps({'line': line, 'notes': ['only after the complete proposal']}, ensure_ascii=True)
        end = text.index(', "notes"') + 1
        raw = stream(text, [text[:12], text[12:20], text[20:end], text[end:]])
        response = Response(raw, width=1)
        seen = []
        result, request = self.call(response, lambda value: seen.append((value, response.position)))
        self.assertEqual([entry[0] for entry in seen], [line])
        self.assertLess(seen[0][1], len(raw) // 2)
        self.assertEqual(result['data'], {'line': line, 'notes': ['only after the complete proposal']})
        self.assertLessEqual(result['first_text_ms'], result['line_ms'])
        self.assertLessEqual(result['line_ms'], result['elapsed_ms'])
        self.assertEqual(result['usage']['total_tokens'], 22)
        self.assertNotIn('private', result['usage'])
        body = json.loads(request.call_args.args[0].data)
        self.assertFalse(body['store'])
        self.assertTrue(body['stream'])
        self.assertEqual(body['model'], 'gpt-5.4')
        self.assertEqual(body['reasoning'], {'effort': 'low'})
        self.assertEqual(body['max_output_tokens'], 6000)
        self.assertEqual(next(iter(body['text']['format']['schema']['properties'])), 'line')
        self.assertTrue(response.closed)

    def test_explicit_medium_preserves_author_model_and_output_contract(self):
        self.provider = VoiceProvider('synthetic-key-not-a-secret', author_effort='medium',
                                      transcription_model='gpt-4o-mini-transcribe')
        result, request = self.call(Response(stream('{"line":"Ciao.","notes":[]}')))
        body = json.loads(request.call_args.args[0].data)
        self.assertEqual(self.provider.author_effort, 'medium')
        self.assertEqual(self.provider.transcription_model, 'gpt-4o-mini-transcribe')
        self.assertEqual(body['reasoning'], {'effort': self.provider.author_effort})
        self.assertEqual(body['model'], 'gpt-5.4')
        self.assertFalse(body['store'])
        self.assertEqual(body['text']['format']['schema'], SCHEMA)
        self.assertEqual(result['data']['line'], 'Ciao.')

    def test_invalid_provider_settings_rejected_without_network(self):
        with patch('urllib.request.urlopen') as request:
            for effort in ('none', 'high', None, 1):
                self.assert_error('provider_invalid_input', lambda: VoiceProvider('test', author_effort=effort))
            for model in ('gpt-live-transcribe', 'gpt-transcribe', '', None, 1):
                self.assert_error('provider_invalid_input', lambda: VoiceProvider('test', transcription_model=model))
            request.assert_not_called()

    def test_first_text_metric_precedes_complete_line_and_ignores_empty_deltas(self):
        text = '{"line":"Ciao.","notes":[]}'
        pieces = [sse(delta('')), sse(delta('{')), sse(delta('"line":"Ciao.",')),
                  sse(delta('"notes":[]}')), sse(completed(text))]
        now = [100.0]
        class TimedResponse(Response):
            def read(self, size):
                if not pieces:
                    return b''
                now[0] += 0.01
                return pieces.pop(0)
            read1 = read
        response = TimedResponse(b'')
        with patch('author_voice_provider.time.monotonic', side_effect=lambda: now[0]):
            result, _ = self.call(response)
        self.assertEqual(result['first_text_ms'], 20)
        self.assertEqual(result['line_ms'], 30)
        self.assertEqual(result['elapsed_ms'], 50)

    def test_utf8_codepoint_can_cross_network_chunks(self):
        value = {'line': 'Perché? 🌙', 'notes': []}
        response = Response(stream(json.dumps(value, ensure_ascii=False)), width=1)
        result, _ = self.call(response)
        self.assertEqual(result['data'], value)

    def test_text_done_consistency(self):
        text = '{"line":"Ciao.","notes":[]}'
        done = {'type': 'response.output_text.done', 'item_id': 'msg_1',
                'output_index': 0, 'content_index': 0, 'text': text}
        result, _ = self.call(Response(sse(delta(text)) + sse(done) + sse(completed(text))))
        self.assertEqual(result['data']['line'], 'Ciao.')
        done['text'] = 'changed'
        self.assert_error('provider_stream_mismatch', lambda: self.call(
            Response(sse(delta(text)) + sse(done) + sse(completed(text)))))

    def test_duplicate_editorial_keys_rejected_after_early_line(self):
        text = '{"line":"Ciao.","notes":[],"notes":["duplicate"]}'
        seen = []
        self.assert_error('provider_invalid_structure', lambda: self.call(Response(stream(text)), seen.append))
        self.assertEqual(seen, ['Ciao.'])  # Callers must not commit this failed proposal.

    def test_duplicate_line_rejected(self):
        text = '{"line":"Ciao.","line":"Different.","notes":[]}'
        self.assert_error('provider_invalid_structure', lambda: self.call(Response(stream(text))))

    def test_duplicate_sse_envelope_key_rejected(self):
        raw = b'data: {"type":"response.created","type":"response.completed"}\n\n'
        self.assert_error('provider_malformed_response', lambda: self.call(Response(raw)))

    def test_refusal_before_line_and_in_final(self):
        seen = []
        raw = sse({'type': 'response.refusal.delta', 'delta': 'private refusal text'})
        self.assert_error('provider_refused', lambda: self.call(Response(raw), seen.append))
        self.assertEqual(seen, [])
        text = '{"line":"Ciao.","notes":[]}'
        raw = stream(text, final=completed(text, content=[{'type': 'refusal', 'refusal': 'private'}]))
        self.assert_error('provider_refused', lambda: self.call(Response(raw)))

    def test_incomplete_and_missing_completion_rejected(self):
        text = '{"line":"Ciao.","notes":[]}'
        for raw in (sse(delta(text)), stream(text, final=completed(text, status='incomplete')),
                    sse({'type': 'response.incomplete'}), b'data: [DONE]\n\n'):
            with self.subTest(raw=raw[:30]):
                self.assert_error('provider_incomplete', lambda: self.call(Response(raw)))

    def test_final_text_and_stream_identity_must_match(self):
        text = '{"line":"Ciao.","notes":[]}'
        for raw in (stream(text, final=completed(text.replace('Ciao', 'Hello'))),
                    stream(text, final=completed(text, item='msg_other')),
                    sse(delta(text[:8])) + sse(delta(text[8:], item='msg_other'))):
            self.assert_error('provider_stream_mismatch', lambda: self.call(Response(raw)))

    def test_no_partial_string_or_second_property_can_be_spoken(self):
        seen = []
        self.assert_error('provider_incomplete', lambda: self.call(
            Response(sse(delta('{"line":"An unfinished \\'))), seen.append))
        self.assertEqual(seen, [])
        self.assert_error('provider_stream_mismatch', lambda: self.call(
            Response(stream('{"notes":[],"line":"Wrong order."}')), seen.append))
        self.assertEqual(seen, [])

    def test_invalid_line_length_empty_and_surrogate_rejected(self):
        for line in (' ', 'a' * 901, '\ud800'):
            text = json.dumps({'line': line, 'notes': []})
            seen = []
            self.assert_error('provider_invalid_line', lambda: self.call(Response(stream(text)), seen.append))
            self.assertEqual(seen, [])

    def test_final_schema_failure_nonfinite_and_trailing_data(self):
        for text in ('{"line":"Ciao.","notes":[7]}',
                     '{"line":"Ciao.","notes":[],"extra":NaN}',
                     '{"line":"Ciao.","notes":["\\ud800"]}',
                     '{"line":"Ciao.","notes":[]} {}'):
            self.assert_error('provider_invalid_structure', lambda: self.call(Response(stream(text))))

    def test_cancel_before_network_and_in_line_callback(self):
        self.cancel.set()
        with patch('urllib.request.urlopen') as request:
            self.assert_error('provider_cancelled', lambda: self.provider.author_stream(
                'instructions', {}, SCHEMA, lambda _: None, self.cancel))
            request.assert_not_called()
        self.cancel.clear()
        seen = []
        def callback(line):
            seen.append(line)
            self.cancel.set()
        self.assert_error('provider_cancelled', lambda: self.call(
            Response(stream('{"line":"Ciao.","notes":[]}')), callback))
        self.assertEqual(seen, ['Ciao.'])

    def test_deadline_and_stream_bound(self):
        self.provider.STREAM_SECONDS = 0
        with patch('urllib.request.urlopen') as request:
            self.assert_error('provider_timeout', lambda: self.provider.author_stream(
                'instructions', {}, SCHEMA, lambda _: None, self.cancel))
            request.assert_not_called()
        self.provider.STREAM_SECONDS = 90
        self.provider.RESPONSE_LIMIT = 20
        self.assert_error('provider_response_limit', lambda: self.call(
            Response(stream('{"line":"Ciao.","notes":[]}'))))

    def test_connected_read_uses_remaining_deadline_not_opening_timeout(self):
        now = [100.0]
        configured = []
        class ConnectedSocket:
            def settimeout(self, value):
                configured.append(value)
            def shutdown(self, how):
                pass
        response = Response(stream('{"line":"Ciao.","notes":[]}'))
        response.fp = SimpleNamespace(raw=SimpleNamespace(_sock=ConnectedSocket()))
        def opened(request, timeout):
            self.assertEqual(timeout, 25)
            now[0] = 120.0  # Twenty seconds consumed while connecting/reading headers.
            return response
        with patch('author_voice_provider.time.monotonic', side_effect=lambda: now[0]), \
                patch('urllib.request.urlopen', side_effect=opened):
            result = self.provider.author_stream('instructions', {}, SCHEMA, lambda _: None, self.cancel)
        self.assertEqual(configured, [70.0])
        self.assertEqual(result['data']['line'], 'Ciao.')

    def test_cancel_closes_a_blocked_connected_read(self):
        entered = threading.Event()
        closed = threading.Event()
        class BlockedResponse(Response):
            def read(self, size):
                entered.set()
                if not closed.wait(2):
                    raise AssertionError('watchdog did not close the stream')
                raise OSError('closed')
            read1 = read
            def close(self):
                closed.set()
        response = BlockedResponse(b'')
        result = []
        def worker():
            try:
                self.provider.author_stream('instructions', {}, SCHEMA, lambda _: None, self.cancel)
            except ProviderError as exc:
                result.append(exc.code)
        with patch('urllib.request.urlopen', return_value=response):
            thread = threading.Thread(target=worker)
            thread.start()
            self.assertTrue(entered.wait(1))
            self.cancel.set()
            thread.join(2)
            self.assertFalse(thread.is_alive())
        self.assertTrue(closed.is_set())
        self.assertEqual(result, ['provider_cancelled'])

    def test_no_key_means_no_network_for_any_method(self):
        self.provider = VoiceProvider('')
        with patch('urllib.request.urlopen') as request:
            calls = [lambda: self.provider.author_stream('instructions', {}, SCHEMA, lambda _: None, self.cancel),
                     lambda: self.provider.realtime(SDP, 'it', 'wizard', 'cedar')]
            for call in calls:
                self.assert_error('provider_key_missing', call)
            request.assert_not_called()

    def test_transport_errors_are_sanitized(self):
        for status, code in ((401, 'provider_auth_failed'), (403, 'provider_auth_failed'),
                             (429, 'provider_rate_limited'), (500, 'provider_request_failed')):
            error = urllib.error.HTTPError('https://example.invalid/private', status,
                                          'private provider message', {}, io.BytesIO(b'private body'))
            with patch('urllib.request.urlopen', side_effect=error):
                self.assert_error(code, lambda: self.provider.author_stream(
                    'instructions', {}, SCHEMA, lambda _: None, self.cancel))

    def test_invalid_content_type_and_truncated_utf8(self):
        self.assert_error('provider_invalid_content_type', lambda: self.call(Response(b'{}', 'application/json')))
        self.assert_error('provider_malformed_response', lambda: self.call(Response(b'data: \xf0\x9f')))

    def realtime_responses(self, effective=None, answer=SDP):
        secret = {'value': 'ek_synthetic', 'session': effective if effective is not None else
                  {'type': 'realtime', 'model': 'gpt-realtime-2.1'}}
        return [Response(json.dumps(secret).encode(), 'application/json'),
                Response(answer.encode(), 'application/sdp')]

    def test_realtime_two_step_server_only_secret_flow(self):
        with patch('urllib.request.urlopen', side_effect=self.realtime_responses()) as request:
            result = self.provider.realtime(SDP, 'it', 'wizard', 'cedar')
        self.assertEqual(result['sdp'], SDP)
        self.assertEqual(set(result), {'sdp', 'elapsed_ms', 'performance_instructions'})
        self.assertEqual(request.call_count, 2)
        first = request.call_args_list[0].args[0]
        second = request.call_args_list[1].args[0]
        self.assertEqual(first.full_url, 'https://api.openai.com/v1/realtime/client_secrets')
        self.assertEqual(second.full_url, 'https://api.openai.com/v1/realtime/calls')
        self.assertEqual(first.get_header('Authorization'), 'Bearer synthetic-key-not-a-secret')
        self.assertEqual(second.get_header('Authorization'), 'Bearer ek_synthetic')
        self.assertEqual(second.get_header('Content-type'), 'application/sdp')
        self.assertEqual(second.data, SDP.encode())
        body = json.loads(first.data)
        session = body['session']
        self.assertEqual(result['performance_instructions'], session['instructions'])
        self.assertEqual(body['expires_after'], {'anchor': 'created_at', 'seconds': 60})
        self.assertEqual(session['type'], 'realtime')
        self.assertEqual(session['model'], 'gpt-realtime-2.1')
        self.assertEqual(self.provider.realtime_model, session['model'])
        self.assertEqual(self.provider.realtime_effort, 'minimal')
        self.assertEqual(session['reasoning'], {'effort': self.provider.realtime_effort})
        self.assertEqual(session['output_modalities'], ['audio'])
        self.assertEqual(session['audio']['output'], {'voice': 'cedar'})
        self.assertEqual(session['tools'], [])
        self.assertEqual(session['tool_choice'], 'none')
        self.assertEqual(session['max_output_tokens'], 2048)
        prompt = session['audio']['input']['transcription']['prompt']
        self.assertIsInstance(prompt, str)
        self.assertIn('Lumi', prompt)
        self.assertIn('Mago', prompt)
        self.assertLess(len(prompt), 500)
        self.assertEqual(session['audio']['input'], {
            'format': {'type': 'audio/pcm', 'rate': 24000},
            'transcription': {'model': 'gpt-4o-transcribe', 'language': 'it', 'prompt': prompt},
            'noise_reduction': {'type': 'near_field'},
            'turn_detection': {'type': 'server_vad', 'threshold': 0.6,
                               'prefix_padding_ms': 300, 'silence_duration_ms': 700,
                               'create_response': False, 'interrupt_response': True},
        })
        self.assertNotIn('idle_timeout_ms', session['audio']['input']['turn_detection'])
        self.assertIn('Speak exactly that line', session['instructions'])
        self.assertIn('performance context only', session['instructions'])
        self.assertIn('Raw participant audio', session['instructions'])
        self.assertIn('il Mago, never Wizard', session['instructions'])
        self.assertIn('quietly wise', session['instructions'])
        self.assertNotIn('ek_synthetic', json.dumps(result))
        self.assertNotIn('synthetic-key-not-a-secret', json.dumps(result))
        self.assertFalse(hasattr(self.provider, 'speech_stream'))

    def test_lumi_english_and_explicit_mini_transcriber(self):
        self.provider = VoiceProvider('test', transcription_model='gpt-4o-mini-transcribe')
        with patch('urllib.request.urlopen', side_effect=self.realtime_responses()) as request:
            self.provider.realtime(SDP, 'en', 'lumi', 'marin')
        session = json.loads(request.call_args_list[0].args[0].data)['session']
        transcription = session['audio']['input']['transcription']
        self.assertEqual(transcription['model'], self.provider.transcription_model)
        self.assertEqual(transcription['language'], 'en')
        self.assertIn('Lumi', transcription['prompt'])
        self.assertIn('Wizard', transcription['prompt'])
        self.assertEqual(session['audio']['output']['voice'], 'marin')
        self.assertIn('Perform Lumi, a fictional child', session['instructions'])
        self.assertIn('natural English', session['instructions'])
        self.assertNotIn('Perform the Mago', session['instructions'])
        # Legacy 4o transcribers accept prompt, not the newer keywords/languages fields.
        self.assertEqual(set(transcription), {'model', 'language', 'prompt'})

    def test_realtime_rejects_wrong_effective_session_before_connecting(self):
        for effective in ({'type': 'transcription'}, {'type': 'realtime'},
                          {'type': 'realtime', 'model': 'gpt-realtime'},
                          {'type': 'realtime', 'model': 'gpt-4o-mini-tts'}, None, []):
            with self.subTest(effective=effective):
                secret = {'value': 'ek_synthetic', 'session': effective}
                with patch('urllib.request.urlopen', return_value=Response(
                        json.dumps(secret).encode(), 'application/json')) as request:
                    self.assert_error('provider_invalid_session', lambda:
                                      self.provider.realtime(SDP, 'en', 'wizard', 'cedar'))
                    self.assertEqual(request.call_count, 1)

    def test_realtime_invalid_secret_never_reaches_second_request(self):
        for token in ('', 'line\nbreak', 'x' * 1025, None, {'value': 'nested'}):
            secret = {'value': token, 'session': {'type': 'realtime', 'model': 'gpt-realtime-2.1'}}
            with patch('urllib.request.urlopen', return_value=Response(
                    json.dumps(secret).encode(), 'application/json')) as request:
                self.assert_error('provider_invalid_session', lambda:
                                  self.provider.realtime(SDP, 'it', 'lumi', 'marin'))
                self.assertEqual(request.call_count, 1)

    def test_realtime_invalid_input_has_no_network_or_fallback(self):
        with patch('urllib.request.urlopen') as request:
            for arguments in (('{}', 'en', 'wizard', 'cedar'),
                              ('v=0\r\n\ud800', 'it', 'wizard', 'cedar'),
                              (SDP + 'x' * 24000, 'it', 'wizard', 'cedar'),
                              (SDP, 'de', 'wizard', 'cedar'),
                              (SDP, 'en', 'unknown', 'cedar'),
                              (SDP, 'en', 'lumi', 'unknown')):
                self.assert_error('provider_invalid_input', lambda:
                                  self.provider.realtime(*arguments))
            request.assert_not_called()

    def test_realtime_invalid_answer_and_wrong_content_type(self):
        with patch('urllib.request.urlopen', side_effect=self.realtime_responses(answer='not SDP')):
            self.assert_error('provider_invalid_sdp', lambda:
                              self.provider.realtime(SDP, 'en', 'wizard', 'cedar'))
        responses = self.realtime_responses()
        responses[1] = Response(SDP.encode(), 'application/json')
        with patch('urllib.request.urlopen', side_effect=responses):
            self.assert_error('provider_invalid_content_type', lambda:
                              self.provider.realtime(SDP, 'en', 'wizard', 'cedar'))
        with patch('urllib.request.urlopen', side_effect=self.realtime_responses(answer=SDP + 'x' * 24000)):
            self.assert_error('provider_response_limit', lambda:
                              self.provider.realtime(SDP, 'en', 'wizard', 'cedar'))

    def test_handshake_has_one_total_45_second_deadline(self):
        now = [100.0]
        requests = []
        responses = self.realtime_responses()
        def opened(request, timeout):
            requests.append((request, timeout))
            if len(requests) == 1:
                now[0] = 140.0
            return responses.pop(0)
        with patch('author_voice_provider.time.monotonic', side_effect=lambda: now[0]), \
                patch('urllib.request.urlopen', side_effect=opened):
            result = self.provider.realtime(SDP, 'it', 'wizard', 'cedar')
        self.assertEqual([timeout for _, timeout in requests], [25, 5])
        self.assertEqual(result['elapsed_ms'], 40000)

    def test_expired_first_handshake_does_not_connect_or_fallback(self):
        now = [100.0]
        response = self.realtime_responses()[0]
        def opened(request, timeout):
            now[0] = 145.0
            return response
        with patch('author_voice_provider.time.monotonic', side_effect=lambda: now[0]), \
                patch('urllib.request.urlopen', side_effect=opened) as request:
            self.assert_error('provider_timeout', lambda:
                              self.provider.realtime(SDP, 'it', 'wizard', 'cedar'))
            self.assertEqual(request.call_count, 1)
        self.assertTrue(response.closed)

    def test_realtime_error_after_secret_is_sanitized_without_tts_fallback(self):
        secret_response = self.realtime_responses()[0]
        error = urllib.error.HTTPError('https://example.invalid/ek_synthetic', 500,
                                      'private provider message', {}, io.BytesIO(b'private body'))
        with patch('urllib.request.urlopen', side_effect=[secret_response, error]) as request:
            self.assert_error('provider_request_failed', lambda:
                              self.provider.realtime(SDP, 'it', 'wizard', 'cedar'))
            self.assertEqual(request.call_count, 2)
            self.assertFalse(any('audio/speech' in call.args[0].full_url
                                 for call in request.call_args_list))


if __name__ == '__main__':
    unittest.main()
