import json
import os
import select
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit, parse_qs
from urllib.request import Request, urlopen


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.proc = None
        self.count = 0
        self.launch()

    def launch(self):
        self.proc = subprocess.Popen([sys.executable, str(Path(__file__).with_name('start.py')),
                                      '--no-browser', '--port', '0', '--state-dir', self.tmp.name, *getattr(self,'extra_args',[])],
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if os.name == 'posix' and not select.select([self.proc.stdout], [], [], 8)[0]:
            self.proc.kill()
            raise RuntimeError('Server did not start')
        url = urlsplit(self.proc.stdout.readline().strip())
        self.base = f'{url.scheme}://{url.netloc}'
        self.key = parse_qs(url.fragment)['key'][0]

    def stop(self):
        self.proc.terminate()
        self.proc.communicate(timeout=5)

    def tearDown(self):
        if self.proc and self.proc.poll() is None:
            self.stop()
        self.tmp.cleanup()

    def request(self, path, body=None, auth=True, headers=None):
        h = {'Authorization': 'Bearer ' + self.key} if auth else {}
        if body is not None:
            h['Content-Type'] = 'application/json'
        h.update(headers or {})
        req = Request(self.base + path, data=json.dumps(body).encode() if body is not None else None, headers=h)
        try:
            with urlopen(req, timeout=5) as response:
                return response.status, response.read(), response.headers
        except HTTPError as error:
            return error.code, error.read(), error.headers

    def state(self, room='garden', view='child'):
        code, raw, _ = self.request('/api/state?room='+room+'&view='+view)
        self.assertEqual(code, 200)
        return json.loads(raw)

    def command(self, action, **args):
        self.count += 1
        rev = self.state()['revision']
        code, raw, _ = self.request('/api/command', dict(action=action, args=args,
                                  request_id=str(self.count), revision=rev))
        return code, json.loads(raw)

    def test_local_auth_origin_and_private_files(self):
        self.assertEqual(self.request('/api/state', auth=False)[0], 401)
        self.assertEqual(self.request('/api/state', headers={'Origin':'https://untrusted.example'})[0], 403)
        self.assertEqual(self.request('/api/state', headers={'Host':'untrusted.example'})[0], 403)
        self.assertEqual(self.request('/local-data/garden.db')[0], 404)
        code, html, headers = self.request('/', auth=False)
        self.assertEqual(code, 200)
        self.assertIn(b'/app.js', html)
        self.assertIn("frame-ancestors 'none'", headers['Content-Security-Policy'])
        self.assertEqual(self.request('/style.css', auth=False)[0], 200)

    def test_invitation_private_object_and_read_only_actor(self):
        self.assertFalse(self.state('child_house','lumi')['accessible'])
        code, placed = self.command('place', room='child_house', name='Private drawing')
        self.assertEqual(code, 200)
        self.command('private', id=placed['id'], value=True)
        self.command('invite', room='child_house', guest='lumi')
        view = self.state('child_house','lumi')
        self.assertTrue(view['accessible'])
        self.assertNotIn('Private drawing', str(view))
        self.assertEqual(self.command('place', actor='lumi', room='lumi_house', name='Injected')[0], 409)
        self.command('revoke', room='child_house', guest='lumi')
        self.assertFalse(self.state('child_house','lumi')['accessible'])

    def test_protection_failure_and_lumi_house_invitation(self):
        obj = self.state()['objects'][0]['id']
        self.command('allow_edit', id=obj, guest='lumi')
        self.command('protect', id=obj, value=True)
        rev = self.state()['revision']
        code, result = self.command('lumi_edit_trial', id=obj)
        self.assertEqual(code, 409)
        self.assertEqual(result['error'], 'edit_denied')
        self.assertEqual(self.state()['revision'], rev)
        self.assertFalse(self.state('lumi_house')['accessible'])
        self.assertEqual(self.command('lumi_invite')[0], 200)
        self.assertTrue(self.state('lumi_house')['accessible'])

    def test_note_sharing_and_forgetting_through_http(self):
        _, note = self.command('remember', text='A fictional day at the pond')
        self.command('invite', room='garden', guest='wizard')
        self.assertEqual(self.state(view='wizard')['memories'], [])
        self.command('share_memory', id=note['id'], guest='wizard')
        self.assertEqual(len(self.state(view='wizard')['memories']), 1)
        self.command('forget', id=note['id'])
        self.assertEqual(self.state(view='wizard')['memories'], [])

    def test_persistence_and_visits_end_on_restart(self):
        self.command('place', room='child_house', name='La mia pietra — my stone')
        self.command('invite', room='child_house', guest='lumi')
        self.stop()
        self.launch()
        self.assertIn('La mia pietra — my stone', str(self.state('child_house')))
        self.assertFalse(self.state('child_house', 'lumi')['accessible'])

    def test_idempotent_http_retry(self):
        data = dict(action='place', args=dict(room='garden', name='Only once'),
                    request_id='retry', revision=self.state()['revision'])
        first = self.request('/api/command', data)
        second = self.request('/api/command', data)
        self.assertEqual(first[:2], second[:2])
        self.assertEqual(sum(o['name']=='Only once' for o in self.state()['objects']), 1)

    def test_story_http_setup_gates_and_no_author_files(self):
        self.stop()
        self.extra_args=['--story']
        self.launch()
        self.assertEqual(self.request('/api/voice/character',auth=False)[0],401)
        profile=dict(mode='adult_rehearsal',age=9,gender='girl',language='it',voice='marin',guardian=True,assent=True)
        self.assertEqual(self.request('/api/voice/configure_profile',{**profile,'mode':'supervised_teen_it','age':15})[0],409)
        self.assertEqual(self.request('/api/voice/configure_profile',profile)[0],200)
        code,raw,_=self.request('/api/voice/character')
        self.assertEqual(code,200)
        data=json.loads(raw)
        self.assertEqual(data['stage'],'wizard')
        self.assertNotIn('uploaded his soul',raw.decode())
        self.assertEqual(self.request('/AUTHOR_STORY_CANON.md')[0],404)
        self.assertEqual(self.request('/characters/lumi-soul.json')[0],404)
        self.assertEqual(self.request('/api/voice/introduce',dict(session='fake',accepted=True))[0],409)
        self.assertEqual(self.request('/api/voice/forget_character',{})[0],200)


if __name__ == '__main__':
    unittest.main()
