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
        self.assertLessEqual(result['line_ms'], result['elapsed_ms'])
        self.assertEqual(result['usage']['total_tokens'], 22)
        self.assertNotIn('private', result['usage'])
        body = json.loads(request.call_args.args[0].data)
        self.assertFalse(body['store'])
        self.assertTrue(body['stream'])
        self.assertEqual(body['model'], 'gpt-5.4')
        self.assertEqual(body['reasoning'], {'effort': 'medium'})
        self.assertEqual(body['max_output_tokens'], 6000)
        self.assertEqual(next(iter(body['text']['format']['schema']['properties'])), 'line')
        self.assertTrue(response.closed)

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
                     lambda: self.provider.speech_stream('Ciao.', 'lumi', 'it', 'marin', lambda _: None, self.cancel),
                     lambda: self.provider.transcription(SDP, 'it')]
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

    def test_pcm_stream_aligned_bounded_and_exact_input(self):
        raw = bytes(range(256)) * 20
        response = Response(raw, 'application/octet-stream', width=513)
        chunks = []
        with patch('urllib.request.urlopen', return_value=response) as request:
            result = self.provider.speech_stream('Ciao! 🌙', 'lumi', 'it', 'marin', chunks.append, self.cancel)
        self.assertEqual(b''.join(chunks), raw)
        self.assertTrue(all(0 < len(chunk) <= 2048 and len(chunk) % 2 == 0 for chunk in chunks))
        self.assertEqual(result['bytes'], len(raw))
        self.assertLessEqual(result['first_chunk_ms'], result['elapsed_ms'])
        body = json.loads(request.call_args.args[0].data)
        self.assertEqual(body['input'], 'Ciao! 🌙')
        self.assertEqual(body['model'], 'gpt-4o-mini-tts')
        self.assertEqual(body['voice'], 'marin')
        self.assertEqual(body['response_format'], 'pcm')
        self.assertEqual(body['stream_format'], 'audio')

    def test_pcm_cancel_and_odd_empty_or_wrong_format(self):
        for raw, content, code in ((b'\x00', 'audio/pcm', 'provider_invalid_audio'),
                                    (b'', 'audio/pcm', 'provider_empty_audio'),
                                    (b'{}', 'application/json', 'provider_invalid_content_type')):
            with patch('urllib.request.urlopen', return_value=Response(raw, content)):
                self.assert_error(code, lambda: self.provider.speech_stream(
                    'Ciao.', 'wizard', 'it', 'cedar', lambda _: None, self.cancel))
        seen = []
        def callback(chunk):
            seen.append(chunk)
            self.cancel.set()
        with patch('urllib.request.urlopen', return_value=Response(b'\x00\x01' * 100, 'audio/pcm')):
            self.assert_error('provider_cancelled', lambda: self.provider.speech_stream(
                'Ciao.', 'wizard', 'it', 'cedar', callback, self.cancel))
        self.assertEqual(len(seen), 1)

    def test_pcm_byte_limit(self):
        self.provider.PCM_LIMIT = 8
        seen = []
        with patch('urllib.request.urlopen', return_value=Response(b'\x00\x01' * 5, 'audio/pcm', width=2)):
            self.assert_error('provider_response_limit', lambda: self.provider.speech_stream(
                'Ciao.', 'lumi', 'en', 'marin', seen.append, self.cancel))
        self.assertEqual(sum(map(len, seen)), 8)

    def test_transcription_two_step_server_only_secret_flow(self):
        secret = {'value': 'ek_synthetic', 'session': {'type': 'transcription'}}
        responses = [Response(json.dumps(secret).encode(), 'application/json'), Response(SDP.encode(), 'application/sdp')]
        with patch('urllib.request.urlopen', side_effect=responses) as request:
            result = self.provider.transcription(SDP, 'it', 'far_field')
        self.assertEqual(result['sdp'], SDP)
        self.assertEqual(set(result), {'sdp', 'elapsed_ms'})
        first = request.call_args_list[0].args[0]
        second = request.call_args_list[1].args[0]
        self.assertEqual(first.full_url, 'https://api.openai.com/v1/realtime/client_secrets')
        self.assertEqual(second.full_url, 'https://api.openai.com/v1/realtime/calls')
        self.assertEqual(first.get_header('Authorization'), 'Bearer synthetic-key-not-a-secret')
        self.assertEqual(second.get_header('Authorization'), 'Bearer ek_synthetic')
        self.assertEqual(second.get_header('Content-type'), 'application/sdp')
        self.assertEqual(second.data, SDP.encode())
        body = json.loads(first.data)
        self.assertEqual(body, {
            'expires_after': {'anchor': 'created_at', 'seconds': 60},
            'session': {'type': 'transcription', 'audio': {'input': {
                'format': {'type': 'audio/pcm', 'rate': 24000},
                'transcription': {'model': 'gpt-4o-mini-transcribe', 'language': 'it'},
                'noise_reduction': {'type': 'far_field'},
                'turn_detection': {'type': 'server_vad', 'threshold': 0.6,
                                   'prefix_padding_ms': 300, 'silence_duration_ms': 700},
            }}},
        })

    def test_transcription_rejects_wrong_session_or_invalid_sdp(self):
        bad = {'value': 'ek_synthetic', 'session': {'type': 'realtime'}}
        with patch('urllib.request.urlopen', return_value=Response(json.dumps(bad).encode(), 'application/json')) as request:
            self.assert_error('provider_invalid_session', lambda: self.provider.transcription(SDP, 'en'))
            self.assertEqual(request.call_count, 1)
        secret = {'value': 'ek_synthetic', 'session': {'type': 'transcription'}}
        with patch('urllib.request.urlopen', side_effect=[Response(json.dumps(secret).encode(), 'application/json'),
                                                        Response(b'not an SDP answer', 'application/sdp')]):
            self.assert_error('provider_invalid_sdp', lambda: self.provider.transcription(SDP, 'en'))
        with patch('urllib.request.urlopen') as request:
            self.assert_error('provider_invalid_input', lambda: self.provider.transcription('{}', 'en'))
            self.assert_error('provider_invalid_input', lambda: self.provider.transcription(SDP, 'de'))
            request.assert_not_called()


if __name__ == '__main__':
    unittest.main()
