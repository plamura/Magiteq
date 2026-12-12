"""Exercise actual loopback HTTP guards and voice routes with a synthetic provider."""
import http.client
import json
import tempfile
import threading
import unittest

from author_voice import AuthorVoice, Server
from test_author_voice_core import ControlledProvider, wait_for


class VoiceHTTPTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.provider = ControlledProvider()
        self.engine = AuthorVoice(self.temp.name, provider=self.provider)
        self.server = Server(self.engine, 'test-control-token')
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.provider.tail.set()
        self.engine.close()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(2)
        self.temp.cleanup()

    def call(self, method, path, body=None, headers=None, raw=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=3)
        actual = {'Authorization': 'Bearer test-control-token'}
        if body is not None or raw is not None:
            actual['Content-Type'] = 'application/json'
        actual.update(headers or {})
        data = raw if raw is not None else (None if body is None else json.dumps(body))
        conn.request(method, path, data, actual)
        response = conn.getresponse()
        result = (response.status, dict(response.getheaders()), response.read())
        conn.close()
        return result

    def test_static_voice_permissions_and_api_authentication(self):
        status, headers, data = self.call('GET', '/')
        self.assertEqual(status, 200)
        self.assertIn('microphone=(self)', headers['Permissions-Policy'])
        self.assertIn("connect-src 'self'", headers['Content-Security-Policy'])
        self.assertEqual(headers['Cache-Control'], 'no-store')
        self.assertNotIn(b'test-control-token', data)
        self.assertEqual(self.call('GET', '/api/config', headers={'Authorization': ''})[0], 401)
        self.assertEqual(self.call('GET', '/api/config', headers={'Host': 'evil.example'})[0], 403)
        self.assertEqual(self.call('GET', '/api/config', headers={'Origin': 'https://evil.example'})[0], 403)
        self.assertEqual(self.call('GET', '/author_voice_core.py')[0], 404)
        status, _, raw = self.call('GET', '/api/config')
        self.assertEqual(status, 200)
        config = json.loads(raw)
        self.assertEqual(config['speech_backend'], 'realtime')
        self.assertEqual(config['realtime_model'], 'gpt-realtime-2.1')
        self.assertEqual(config['realtime_effort'], 'minimal')
        self.assertEqual(config['author_effort'], self.engine.author_effort)

    def test_strict_json_body_and_local_routes(self):
        self.assertEqual(self.call('POST', '/api/new', raw='{"age":9,"age":10}')[0], 400)
        self.assertEqual(self.call('POST', '/api/new', raw='{"age":NaN}')[0], 400)
        self.assertEqual(self.call('POST', '/api/new', raw='{}', headers={'Content-Type': 'text/plain'})[0], 415)
        self.assertEqual(self.call('GET', '/api/events?session=x&after=0&after=1')[0], 400)
        self.assertEqual(self.call('GET', '/api/report?trial=../secret')[0], 409)

    def test_complete_http_streaming_lifecycle_without_paid_calls(self):
        status, _, raw = self.call('POST', '/api/new', dict(language='it', age=9,
            gender='girl', nickname='Nora', voice='marin', adult=True, fictional=True, retain=True))
        self.assertEqual(status, 200)
        trial = json.loads(raw)['state']['id']
        _, _, raw = self.call('POST', '/api/start', dict(trial=trial, sdp='v=0\r\n',
                                                   adult=True, fictional=True, retain=True, start_id='http-start'))
        started = json.loads(raw)
        self.assertEqual(started['performance_instructions'],
                         'Speak the authored line with warmth and curiosity.')
        session = started['session']
        _, _, raw = self.call('POST', '/api/turn', dict(session=session, request_id='hello',
                                                     text='Sto inventando una vela.', stt_delay_ms=30))
        turn = json.loads(raw)['turn']
        wait_for(lambda: self.engine.jobs[turn]['line_emitted'])
        status, _, raw = self.call('GET', '/api/events?session=' + session + '&after=0')
        self.assertEqual(status, 200)
        events = json.loads(raw)['events']
        self.assertIn('line', [e['type'] for e in events])
        self.assertFalse({'audio', 'audio_end'} & {e['type'] for e in events})
        line = next(e['text'] for e in events if e['type'] == 'line')
        status, _, raw = self.call('POST', '/api/ack', dict(session=session, turn=turn,
            status='completed', first_audio_ms=200, playback_ms=500, end_to_audio_ms=280,
            spoken_text=line))
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(raw)['speech_match'])
        self.provider.tail.set()
        wait_for(lambda: self.engine.report(trial)['turns'][0]['memory_status'] == 'committed')
        status, _, raw = self.call('GET', '/api/report?trial=' + trial)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)['turns'][0]['delivery'], 'completed')
        self.assertEqual(self.call('POST', '/api/stop', {'session': session})[0], 200)
        self.assertEqual(self.call('POST', '/api/delete', {'trial': trial})[0], 200)
        self.assertEqual(self.call('GET', '/api/state?trial=' + trial)[0], 409)


if __name__ == '__main__':
    unittest.main()
