"""Real loopback HTTP checks with a fake provider, no external traffic."""
import http.client
import json
import tempfile
import threading
import unittest

from compare import Server
from compare_core import Comparison
from test_compare import FakeProvider, fictional_profile, wait_for


class ComparisonServerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.engine = Comparison(self.temp.name, provider=FakeProvider())
        self.server = Server(self.engine, 'synthetic-capability')
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={'poll_interval': 0.01}, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.engine.close()
        self.server.server_close()
        self.thread.join(1)
        wait_for(lambda: self.engine.slots._value == 2)
        self.temp.cleanup()

    def request(self, path, body=None, headers=None, raw=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=3)
        hdr = {'Authorization': 'Bearer synthetic-capability'}
        if body is not None or raw is not None:
            hdr['Content-Type'] = 'application/json'
        hdr.update(headers or {})
        connection.request('POST' if body is not None or raw is not None else 'GET', path,
                           body=raw if raw is not None else json.dumps(body) if body is not None else None, headers=hdr)
        response = connection.getresponse()
        status, result_headers, data = response.status, dict(response.getheaders()), response.read()
        connection.close()
        return status, result_headers, data

    def test_static_allowlist_and_browser_security_headers(self):
        for path in ('/', '/compare.js', '/compare.css'):
            status, headers, data = self.request(path)
            self.assertEqual(status, 200)
            self.assertTrue(data)
            self.assertEqual(headers['Cache-Control'], 'no-store')
            self.assertIn("frame-ancestors 'none'", headers['Content-Security-Policy'])
            self.assertIn('microphone=()', headers['Permissions-Policy'])
        for path in ('/AUTHOR_STORY_CANON.md', '/compare_core.py', '/../author.py', '/author-comparison/data.json'):
            self.assertEqual(self.request(path)[0], 404)

    def test_capability_host_and_origin_reject_before_state_changes(self):
        for headers, expected in (({'Authorization': ''}, 401), ({'Authorization': 'Bearer wrong'}, 401),
                                  ({'Host': 'untrusted.test'}, 403), ({'Origin': 'https://untrusted.test'}, 403),
                                  ({'Sec-Fetch-Site': 'cross-site'}, 403)):
            self.assertEqual(self.request('/api/new', fictional_profile(), headers)[0], expected)
        self.assertFalse(self.engine.trials)
        self.assertEqual(self.request('/api/config', headers={'Origin': self.server.origin})[0], 200)

    def test_strict_json_and_query_routes(self):
        for raw in ('[]', '{"age":9,"age":10}', '{"age":NaN}', '{'):
            self.assertGreaterEqual(self.request('/api/new', raw=raw)[0], 400)
        self.assertEqual(self.request('/api/new', raw='{}', headers={'Content-Type': 'text/plain'})[0], 415)
        self.assertEqual(self.request('/api/state?trial=a&trial=b')[0], 400)
        self.assertEqual(self.request('/api/state?other=a')[0], 400)

    def test_config_creation_state_generation_and_export(self):
        status, _, raw = self.request('/api/config')
        config = json.loads(raw)
        self.assertEqual(status, 200)
        self.assertEqual(config['model'], 'gpt-5.4')
        self.assertIn('rubric', config)
        status, _, raw = self.request('/api/new', fictional_profile())
        trial = json.loads(raw)['id']
        self.assertEqual(status, 200)
        status, _, raw = self.request('/api/turn', {'trial': trial, 'request_id': 'one', 'text': 'Una mappa di isole.'})
        job = json.loads(raw)['job']
        self.assertEqual(status, 200)
        wait_for(lambda: self.engine.state(trial)['job']['status'] == 'ready')
        self.assertEqual(self.request('/api/accept', {'trial': trial, 'job': job})[0], 200)
        status, _, raw = self.request('/api/report?trial=' + trial)
        report = json.loads(raw)
        self.assertEqual(status, 200)
        self.assertEqual(report['turn_count'], 1)
        self.assertNotIn('mapping', report)
        self.assertNotIn('synthetic-capability', raw.decode())
        self.assertEqual(self.request('/api/delete', {'trial': trial})[0], 200)
        self.assertEqual(self.request('/api/state?trial=' + trial)[0], 409)

    def test_introduction_reaches_both_lumis_and_survives_resume(self):
        for language in ('it', 'en'):
            with self.subTest(language=language):
                _, _, raw = self.request('/api/new', {**fictional_profile(), 'language': language})
                trial = json.loads(raw)['id']
                mapping = dict(self.engine.trials[trial]['mapping'])
                _, _, raw = self.request('/api/turn', {'trial': trial, 'request_id': 'wizard', 'text': 'A fictional island.'})
                job = json.loads(raw)['job']
                wait_for(lambda: self.engine.state(trial)['job']['status'] == 'ready')
                status, _, raw = self.request('/api/encounter', {'trial': trial, 'action': 'introduce'})
                self.assertEqual(status, 409)
                self.assertEqual(json.loads(raw)['error'], 'finish_pending_exchange')
                self.request('/api/accept', {'trial': trial, 'job': job})
                provider_calls = len(self.engine.provider.calls)
                status, _, raw = self.request('/api/encounter', {'trial': trial, 'action': 'introduce'})
                state = json.loads(raw)
                self.assertEqual(status, 200)
                self.assertEqual(state['actor'], 'lumi')
                self.assertEqual(state['rounds'][0]['actor'], 'wizard')
                self.assertNotIn('mapping', state)
                self.assertEqual(self.engine.trials[trial]['mapping'], mapping)
                self.assertEqual(len(self.engine.provider.calls), provider_calls)
                for branch in self.engine.trials[trial]['branches'].values():
                    self.assertEqual(branch['history'], [])
                    learned = branch['actors']['lumi']['memories']['learned']
                    self.assertEqual(len(learned), 1)
                    self.assertEqual(learned[0]['id'], 'introduction')
                    self.assertIn('Nina', learned[0]['text'])
                    self.assertNotIn('island', learned[0]['text'])
                # Reopen the original format-1 save without a migration or mapping reset.
                reopened = Comparison(self.temp.name)
                try:
                    self.assertEqual(reopened.state(trial)['actor'], 'lumi')
                    self.assertEqual(reopened.trials[trial]['mapping'], mapping)
                    self.assertEqual(reopened.state(trial)['turn_count'], 1)
                finally:
                    reopened.close()
                self.engine.provider.calls.clear()
                _, _, raw = self.request('/api/turn', {'trial': trial, 'request_id': 'lumi', 'text': 'Hi Lumi! A red boat.'})
                job = json.loads(raw)['job']
                wait_for(lambda: self.engine.state(trial)['job']['status'] == 'ready')
                calls = dict(self.engine.provider.calls)
                self.assertEqual(calls['authored_exchange']['active_actor'], 'lumi')
                self.assertEqual(calls['continuity_patch']['actor_context']['actor'], 'lumi')
                self.assertEqual(calls['actor']['messages'], [{'role': 'user', 'content': 'Hi Lumi! A red boat.'}])
                self.request('/api/accept', {'trial': trial, 'job': job})
                self.assertEqual(self.engine.state(trial)['rounds'][-1]['actor'], 'lumi')
                self.assertEqual(set(self.engine.state(trial)['rounds'][-1]['replies']), {'A', 'B'})


if __name__ == '__main__':
    unittest.main()
