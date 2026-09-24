"""Loopback-only adult walkthrough. Run: python3 start.py. No third-party packages."""
import argparse
import os
import getpass
import hmac
import json
import secrets
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from world import World, WorldError
from voice import Voice


BUILD_VERSION = 'Primer Mago v2 (2026-09-24)'


class App:
    ID = 'adult-walkthrough'

    def __init__(self, directory):
        directory.mkdir(parents=True, exist_ok=True)
        self.directory = directory
        self.world = World(str(directory / 'garden.db'))
        fresh = False
        try:
            self.world.create(self.ID)
            fresh = True
        except WorldError as error:
            if str(error) != 'world_exists':
                raise
        # A process restart ends all visits; objects/notes remain. One local adult operator.
        with self.world.transaction(self.ID) as s:
            for key in ('sessions', 'invitations', 'editors', 'memory_grants', 'requests'):
                s[key] = {}
        self.tokens = {actor: self.world.start_session(self.ID, actor)
                       for actor in ('child', 'lumi', 'wizard')}
        if fresh:
            for actor, room, name in (
                ('child', 'garden', 'A wooden bench / Una panchina di legno'),
                ('child', 'child_house', 'A curious stone / Una pietra curiosa'),
                ('lumi', 'lumi_house', 'A little orange tree / Un piccolo arancio'),
            ):
                self.run(actor, 'place', room=room, name=name)

    def revision(self):
        with self.world.transaction(self.ID) as s:
            return s['revision']

    def run(self, actor, action, **args):
        return self.world.command(self.ID, self.tokens[actor], secrets.token_hex(12),
                                  self.revision(), action, **args)

    def state(self, room, view):
        if room not in World.OWNERS or view not in self.tokens:
            raise WorldError('invalid_request')
        token = self.tokens[view]
        try:
            result = self.world.inspect(self.ID, token, room)
            accessible = True
        except WorldError as error:
            if str(error) != 'invitation_required':
                raise
            result = dict(revision=self.revision(), objects=[])
            accessible = False
        guests = []
        with self.world.transaction(self.ID) as s:
            expires = self.world.session(s, token)['expires']
            for bucket in ('invitations', 'memory_grants'):
                for grant in s[bucket].values():
                    if grant['guest'] == token and self.world.grant_active(s, grant):
                        expires = min(expires, s['sessions'][grant['host']]['expires'])
            for actor in ('lumi', 'wizard'):
                if self.world.access(s, self.tokens[actor], room):
                    guests.append(actor)
        # Room-access flags are adult-inspection metadata, not character presence or dialogue.
        return {**result, 'room': room, 'view': view, 'accessible': accessible, 'guests': guests, 'expires_at': expires,
                'memories': self.world.recall(self.ID, token)}

    def command(self, body):
        if not isinstance(body, dict) or set(body) != {'action', 'args', 'request_id', 'revision'}:
            raise WorldError('invalid_request')
        action, args = body['action'], body['args']
        if not isinstance(args, dict) or not isinstance(action, str):
            raise WorldError('invalid_request')
        if type(body['revision']) is not int:
            raise WorldError('invalid_request')
        schemas = {
            'place_piece': {'room','name','piece','color','x','y'}, 'position': {'id','x','y'}, 'water': {'id'},
            'place': {'room', 'name'}, 'move': {'id', 'room'}, 'rename': {'id', 'name'},
            'remove': {'id'}, 'private': {'id', 'value'}, 'protect': {'id', 'value'},
            'invite': {'room', 'guest'}, 'revoke': {'room', 'guest'},
            'remember': {'text'}, 'forget': {'id'}, 'share_memory': {'id', 'guest'},
            'lumi_invite': set(), 'lumi_edit_trial': {'id'}, 'allow_edit': {'id', 'guest'},
        }
        if action not in schemas or set(args) != schemas[action]:
            raise WorldError('invalid_request')
        # Shapes validated before passing arguments to the core; model/caller cannot choose actor.
        for key, value in args.items():
            if key in ('x','y'):
                if type(value) is not int: raise WorldError('invalid_request')
            elif key == 'value':
                if type(value) is not bool:
                    raise WorldError('invalid_request')
            elif not isinstance(value, str) or len(value) > 500:
                raise WorldError('invalid_request')
        actor = 'child'
        if action == 'lumi_invite':
            # Deliberate adult-triggered rehearsal, labelled in UI; not autonomous Lumi behaviour.
            actor, action, args = 'lumi', 'invite', {'room': 'lumi_house', 'guest': self.tokens['child']}
        elif action == 'lumi_edit_trial':
            actor, action, args = 'lumi', 'rename', {'id': args['id'], 'name': 'Lumi edit / Modifica di Lumi'}
        elif 'guest' in args:
            if args['guest'] not in ('lumi', 'wizard'):
                raise WorldError('invalid_request')
            args = {**args, 'guest': self.tokens[args['guest']]}
        return self.world.command(self.ID, self.tokens[actor], body['request_id'],
                                  body['revision'], action, **args)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # URLs and tokens never enter an access log.

    def reply(self, code, data, mime='application/json'):
        payload = json.dumps(data).encode() if mime == 'application/json' else data
        self.send_response(code)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; media-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(payload)

    def guard(self, api=False):
        expected = f'127.0.0.1:{self.server.server_port}'
        if self.headers.get('Host') != expected:
            self.reply(403, {'error': 'forbidden'})
            return False
        origin = self.headers.get('Origin')
        if origin and origin != 'http://' + expected:
            self.reply(403, {'error': 'forbidden'})
            return False
        if api and not hmac.compare_digest(self.headers.get('Authorization', ''), 'Bearer ' + self.server.secret):
            self.reply(401, {'error': 'unauthorized'})
            return False
        return True

    def do_GET(self):
        parsed = urlsplit(self.path)
        if not self.guard(api=parsed.path.startswith('/api/')):
            return
        if parsed.path == '/api/voice/character':
            self.reply(200, self.server.voice.character_state())
            return
        if parsed.path == '/api/voice/profile':
            self.reply(200, {'profile': self.server.voice.profile.get()})
            return
        if parsed.path == '/api/voice/notes':
            self.reply(200, self.server.voice.notes())
            return
        if parsed.path == '/api/voice/status':
            self.reply(200, {'available': bool(self.server.voice.key), 'story': self.server.voice.story})
            return
        if parsed.path == '/api/state':
            q = parse_qs(parsed.query)
            try:
                self.reply(200, self.server.app.state(q.get('room', ['garden'])[0], q.get('view', ['child'])[0]))
            except WorldError as error:
                self.reply(400, {'error': str(error)})
            return
        files = {'/play.js': ('play.js','text/javascript'), '/voice.js': ('voice.js','text/javascript'), '/': ('index.html', 'text/html'), '/app.js': ('app.js', 'text/javascript'),
                 '/style.css': ('style.css', 'text/css')}
        if parsed.path not in files:
            self.reply(404, {'error': 'not_found'})
            return
        name, mime = files[parsed.path]
        self.reply(200, (Path(__file__).parent / 'static' / name).read_bytes(), mime)

    def do_POST(self):
        if not self.guard(api=True):
            return
        if self.path not in ('/api/command','/api/voice/start','/api/voice/tool','/api/voice/stop','/api/voice/review','/api/voice/met','/api/voice/configure_profile','/api/voice/edit_nickname','/api/voice/observe','/api/voice/briefing','/api/voice/introduce','/api/voice/forget_character'):
            self.reply(404, {'error': 'not_found'})
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 32768:
                raise ValueError()
            if self.headers.get('Content-Type') != 'application/json':
                raise ValueError()
            body = json.loads(self.rfile.read(length))
            if not isinstance(body,dict): raise ValueError()
            operation = self.server.app.command if self.path == '/api/command' else getattr(self.server.voice,self.path.rsplit('/',1)[1])
            self.reply(200, operation(body))
        except (ValueError, TypeError, KeyError):
            self.reply(400, {'error': 'invalid_request'})
        except WorldError as error:
            self.reply(409, {'error': str(error)})


def main():
    p = argparse.ArgumentParser(description='Primer: local adult world walkthrough')
    p.add_argument('--version', action='version', version=BUILD_VERSION)
    p.add_argument('--observer-quality', choices=('literary', 'economy'), default='literary',
                   help='Story memory editor: literary=gpt-5.4/medium (default), economy=gpt-5-mini/low; extra API usage when memory is enabled')
    p.add_argument('--port', type=int, default=8765)
    p.add_argument('--state-dir', type=Path, default=Path(__file__).parent / 'local-data')
    p.add_argument('--voice', action='store_true', help='Enable adult voice trial; prompt for key securely if needed')
    p.add_argument('--story', action='store_true', help='Wizard/Lumi founding story: adult playing a fictional child aged 7–11')
    p.add_argument('--no-browser', action='store_true')
    args = p.parse_args()
    voice_key = (os.environ.get('OPENAI_API_KEY') or getpass.getpass('OpenAI API key (hidden): ')) if args.voice else ''
    app = App(args.state_dir)
    server = HTTPServer(('127.0.0.1', args.port), Handler)
    server.app, server.secret = app, secrets.token_urlsafe(32)
    server.voice = Voice(app, voice_key, story=args.story, observer_quality=args.observer_quality)
    server.timeout = 10
    url = f'http://127.0.0.1:{server.server_port}/#key={server.secret}'
    print(url, flush=True)
    print(BUILD_VERSION, flush=True)
    if args.story:
        print("Background memory preset / Memoria in sottofondo: " + args.observer_quality, flush=True)
    print('Adult local demo. Keep this link private. Stop with Ctrl+C. / Demo locale per adulti.', flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        server.voice.close_story()
        app.world.close()


if __name__ == '__main__':
    main()
