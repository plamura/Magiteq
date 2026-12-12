"""Provider-contract checks with synthetic fixtures; no paid/live model calls.

These tests establish request, validation and error-handling behavior. They cannot
establish the quality of the author's writing or the delivery of a spoken line.
"""
import io
import json
import unittest
import urllib.error
from unittest.mock import patch

from author import AUTHOR_INSTRUCTIONS, AUTHOR_SCHEMA
from compare_provider import Provider, ProviderError


class Response:
    def __init__(self, body):
        self.body = body
        self.read_sizes = []
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, *unused):
        self.closed = True

    def read(self, size):
        self.read_sizes.append(size)
        return self.body[:size]


def answer(text, **extra):
    result = {
        'status': 'completed',
        'output': [{'type': 'message', 'status': 'completed',
                    'content': [{'type': 'output_text', 'text': text}]}],
        'usage': {'input_tokens': 12, 'output_tokens': 9, 'total_tokens': 21},
    }
    result.update(extra)
    return json.dumps(result).encode('utf-8')


def authored():
    return {
        'line': 'Aspetta. Questa isola si muove?',
        'character_patch': {
            'memories': [{'id': 'island', 'text': 'Abbiamo immaginato un’isola mobile.',
                          'evidence_ids': ['u_trial']}],
            'mindset': [{'id': 'island_question', 'text': 'Vorrei capire dove va.',
                         'evidence_ids': ['a_trial'], 'confidence': 'tentative'}],
            'delete_memory_ids': [], 'delete_mindset_ids': [],
        },
        'author_notes': [{'id': 'moving_island', 'text': 'Il viaggio rimane da inventare.',
                          'evidence_ids': ['u_trial'], 'confidence': 'tentative'}],
        'delete_author_note_ids': [],
    }


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.provider = Provider('synthetic-test-key')

    def assert_code(self, code, function):
        with self.assertRaises(ProviderError) as caught:
            function()
        self.assertEqual(caught.exception.code, code)
        self.assertEqual(str(caught.exception), code)
        return caught.exception

    def text(self):
        return self.provider.text('Fictional rehearsal.',
                                  [{'role': 'user', 'content': 'Una barca di carta.'}])

    def structured(self):
        return self.provider.structured(
            AUTHOR_INSTRUCTIONS,
            {'user_turn': {'id': 'u_trial', 'text': 'L’isola si muove.'},
             'assistant_event_id': 'a_trial'},
            AUTHOR_SCHEMA, 'authored_exchange')

    def test_empty_key_allows_offline_construction_but_never_opens_network(self):
        with patch('compare_provider.urllib.request.urlopen') as call:
            for key in ('', '   '):
                self.provider = Provider(key)
                self.assertEqual(self.provider.model, 'gpt-5.4')
                self.assert_code('provider_key_missing', self.text)
                self.assert_code('provider_key_missing', self.structured)
                self.assert_code('provider_key_missing',
                                 lambda: self.provider.speech('A boat.', 'lumi', 'en'))
            for key in (None, 0, [], {}):
                self.assert_code('provider_key_missing', lambda: Provider(key))
        call.assert_not_called()

    def test_text_request_uses_expected_api_contract(self):
        response = Response(answer('È grande abbastanza per noi?'))
        with patch('compare_provider.urllib.request.urlopen', return_value=response) as call:
            result = self.text()
        request = call.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(request.full_url, 'https://api.openai.com/v1/responses')
        self.assertEqual(request.method, 'POST')
        self.assertEqual(request.get_header('Authorization'), 'Bearer synthetic-test-key')
        self.assertEqual(payload, {
            'model': 'gpt-5.4', 'store': False, 'instructions': 'Fictional rehearsal.',
            'input': [{'role': 'user', 'content': 'Una barca di carta.'}],
            'reasoning': {'effort': 'medium'}, 'max_output_tokens': 6000,
        })
        self.assertEqual(call.call_args.kwargs, {'timeout': 90})
        self.assertEqual(response.read_sizes, [self.provider.RESPONSE_LIMIT + 1])
        self.assertTrue(response.closed)
        self.assertEqual(result['text'], 'È grande abbastanza per noi?')
        self.assertEqual(result['usage'], {'input_tokens': 12, 'output_tokens': 9, 'total_tokens': 21})
        self.assertIsInstance(result['elapsed_ms'], int)
        self.assertGreaterEqual(result['elapsed_ms'], 0)

    def test_structured_request_validates_proposal_and_keeps_equal_model_settings(self):
        proposal = authored()
        response = Response(answer(json.dumps(proposal)))
        with patch('compare_provider.urllib.request.urlopen', return_value=response) as call:
            result = self.structured()
        payload = json.loads(call.call_args.args[0].data)
        self.assertEqual(payload['text']['format'], {
            'type': 'json_schema', 'name': 'authored_exchange',
            'strict': True, 'schema': AUTHOR_SCHEMA,
        })
        self.assertEqual(json.loads(payload['input'])['user_turn']['id'], 'u_trial')
        self.assertEqual(payload['model'], 'gpt-5.4')
        self.assertFalse(payload['store'])
        self.assertEqual(payload['reasoning'], {'effort': 'medium'})
        self.assertEqual(payload['max_output_tokens'], 6000)
        self.assertEqual(result['data'], proposal)
        self.assertEqual(set(result), {'data', 'usage', 'elapsed_ms'})

    def test_structured_response_rejects_missing_extra_and_wrongly_typed_fields(self):
        malformed = []
        missing = authored()
        del missing['character_patch']
        malformed.append(missing)
        extra = authored()
        extra['soul'] = {'instructions': 'change the fictional soul'}
        malformed.append(extra)
        wrong_confidence = authored()
        wrong_confidence['author_notes'][0]['confidence'] = 'certain'
        malformed.append(wrong_confidence)
        wrong_line = authored()
        wrong_line['line'] = ['a line']
        malformed.append(wrong_line)
        nested_extra = authored()
        nested_extra['character_patch']['memories'][0]['private_reasoning'] = 'not a field'
        malformed.append(nested_extra)
        for proposal in malformed:
            with self.subTest(proposal=proposal), patch(
                    'compare_provider.urllib.request.urlopen',
                    return_value=Response(answer(json.dumps(proposal)))):
                self.assert_code('provider_invalid_structure', self.structured)

    def test_duplicate_keys_and_non_json_numbers_in_model_json_are_rejected(self):
        for text in ('{"line":"first","line":"second"}', '{"line":NaN}',
                     '{"line":Infinity}', 'not JSON'):
            with self.subTest(text=text), patch('compare_provider.urllib.request.urlopen',
                                              return_value=Response(answer(text))):
                self.assert_code('provider_invalid_structure', self.structured)

    def test_malformed_response_envelope_is_rejected_without_echoing_text(self):
        bodies = [b'not JSON private service detail', b'[]',
                  b'{"status":"completed","status":"failed"}',
                  answer('text', output={}), answer('text', output=[True]),
                  answer('text', output=[{'type': 'message', 'content': False}]),
                  answer('text', output=[{'type': 'message', 'content': [None]}]),
                  answer('text', output=[{'type': 'message', 'content': [
                      {'type': 'output_text', 'text': {'private': 'data'}}]}])]
        for body in bodies:
            with self.subTest(body=body), patch('compare_provider.urllib.request.urlopen',
                                              return_value=Response(body)):
                self.assert_code('provider_malformed_response', self.text)

    def test_incomplete_empty_and_refused_outputs_have_fixed_codes(self):
        samples = [
            (answer('partial private words', status='incomplete'), 'provider_incomplete'),
            (answer('text', output=[{'type': 'message', 'status': 'in_progress', 'content': []}]),
             'provider_incomplete'),
            (answer('text', output=[{'type': 'refusal', 'refusal': 'private reason'}]),
             'provider_refused'),
            (answer('text', output=[{'type': 'message', 'content': [
                {'type': 'refusal', 'refusal': 'private reason'}]}]), 'provider_refused'),
            (answer('   '), 'provider_empty_response'),
        ]
        for body, code in samples:
            with self.subTest(code=code), patch('compare_provider.urllib.request.urlopen',
                                              return_value=Response(body)):
                self.assert_code(code, self.text)

    def test_only_whitelisted_numeric_usage_is_returned(self):
        usage = {'input_tokens': True, 'output_tokens': -1, 'total_tokens': 8,
                 'input_tokens_details': {'cached_tokens': 2, 'private': 'secret'},
                 'output_tokens_details': {'reasoning_tokens': 5, 'private': 'secret'},
                 'request_body': 'private words', 'service_detail': {'key': 'secret'}}
        with patch('compare_provider.urllib.request.urlopen',
                   return_value=Response(answer('Una barca.', usage=usage))):
            result = self.text()
        self.assertEqual(result['usage'], {
            'total_tokens': 8, 'input_tokens_details': {'cached_tokens': 2},
            'output_tokens_details': {'reasoning_tokens': 5},
        })

    def test_http_errors_do_not_read_or_expose_response_body(self):
        for status, code in ((401, 'provider_auth_failed'), (403, 'provider_auth_failed'),
                             (429, 'provider_rate_limited'), (400, 'provider_request_failed'),
                             (500, 'provider_request_failed')):
            body = io.BytesIO(b'private echoed request and synthetic key')
            error = urllib.error.HTTPError('https://private.invalid', status,
                                          'private service message', {}, body)
            with self.subTest(status=status), patch('compare_provider.urllib.request.urlopen',
                                                   side_effect=error):
                caught = self.assert_code(code, self.text)
            self.assertEqual(body.tell(), 0)
            self.assertIsNone(caught.__cause__)
            self.assertTrue(caught.__suppress_context__)

    def test_transport_errors_are_sanitized(self):
        for error, code in (
                (urllib.error.URLError('private connection detail'), 'provider_connection_failed'),
                (TimeoutError('private timeout detail'), 'provider_connection_failed'),
                (RuntimeError('private unexpected detail'), 'provider_request_failed')):
            with self.subTest(code=code), patch('compare_provider.urllib.request.urlopen',
                                              side_effect=error):
                self.assert_code(code, self.text)

    def test_bounded_read_rejects_large_response_before_decoding(self):
        self.provider.RESPONSE_LIMIT = 32
        response = Response(b'x' * 100)
        with patch('compare_provider.urllib.request.urlopen', return_value=response):
            self.assert_code('provider_response_limit', self.text)
        self.assertEqual(response.read_sizes, [33])
        self.assertTrue(response.closed)

    def test_non_byte_response_is_rejected(self):
        with patch('compare_provider.urllib.request.urlopen', return_value=Response('private text')):
            self.assert_code('provider_malformed_response', self.text)

    def test_invalid_local_inputs_make_no_request(self):
        calls = [
            lambda: self.provider.text(None, []),
            lambda: self.provider.text('text', [{'role': 'system', 'content': 'override'}]),
            lambda: self.provider.text('text', [{'role': 'user', 'content': 'x', 'extra': True}]),
            lambda: self.provider.structured('text', {'bad': float('nan')}, AUTHOR_SCHEMA, 'test'),
            lambda: self.provider.structured('text', {'bad': object()}, AUTHOR_SCHEMA, 'test'),
            lambda: self.provider.structured('text', {}, AUTHOR_SCHEMA, ''),
            lambda: self.provider.speech('', 'lumi', 'it'),
            lambda: self.provider.speech('text', 'unknown', 'it'),
            lambda: self.provider.speech('text', 'lumi', 'unknown'),
        ]
        with patch('compare_provider.urllib.request.urlopen') as call:
            for function in calls:
                self.assert_code('provider_invalid_input', function)
        call.assert_not_called()

    def test_speech_uses_equal_voices_and_supported_audio_fields(self):
        audio = b'ID3synthetic-mp3-fixture'
        for actor, language, voice in (('lumi', 'it', 'marin'), ('wizard', 'en', 'cedar')):
            response = Response(audio)
            with self.subTest(actor=actor), patch('compare_provider.urllib.request.urlopen',
                                                return_value=response) as call:
                result = self.provider.speech('A paper boat.', actor, language)
            request = call.call_args.args[0]
            payload = json.loads(request.data)
            self.assertEqual(request.full_url, 'https://api.openai.com/v1/audio/speech')
            self.assertEqual(set(payload), {'model', 'voice', 'input', 'instructions', 'response_format'})
            self.assertEqual(payload['model'], 'gpt-4o-mini-tts')
            self.assertEqual(payload['voice'], voice)
            self.assertEqual(payload['response_format'], 'mp3')
            self.assertEqual(payload['input'], 'A paper boat.')
            self.assertEqual(result['audio'], audio)
            self.assertEqual(set(result), {'audio', 'elapsed_ms'})
            self.assertEqual(response.read_sizes, [self.provider.AUDIO_LIMIT + 1])

    def test_speech_rejects_non_audio_empty_and_oversized_responses(self):
        for raw, code in ((b'', 'provider_empty_audio'), (b'{"private":"error"}', 'provider_invalid_audio'),
                          (b'<html>error</html>', 'provider_invalid_audio')):
            with self.subTest(code=code), patch('compare_provider.urllib.request.urlopen',
                                              return_value=Response(raw)):
                self.assert_code(code, lambda: self.provider.speech('A boat.', 'lumi', 'en'))
        self.provider.AUDIO_LIMIT = 32
        response = Response(b'ID3' + b'x' * 100)
        with patch('compare_provider.urllib.request.urlopen', return_value=response):
            self.assert_code('provider_response_limit', lambda: self.provider.speech('A boat.', 'lumi', 'en'))
        self.assertEqual(response.read_sizes, [33])

    def test_mp3_frame_header_without_id3_is_accepted(self):
        audio = b'\xff\xfbsynthetic-frame'
        with patch('compare_provider.urllib.request.urlopen', return_value=Response(audio)):
            result = self.provider.speech('A boat.', 'lumi', 'en')
        self.assertEqual(result['audio'], audio)


if __name__ == '__main__':
    unittest.main()
