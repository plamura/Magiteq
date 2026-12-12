#!/usr/bin/env python3
"""Standalone central-author voice trial; Python standard library only."""
import argparse
import getpass
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import sys
from urllib.parse import parse_qs, urlsplit
import webbrowser

from author_voice_core import AuthorVoice, MAX_TURNS
from compare import Handler as GuardedHandler
from compare_core import CompareError
from compare_provider import ProviderError, _decode_json

VERSION = 'Primer Author Realtime v2 (2026-09-28)'
ROOT = Path(__file__).resolve().parent
STATIC = {'/': ('author_voice.html', 'text/html; charset=utf-8'),
          '/author_voice.js': ('author_voice.js', 'text/javascript; charset=utf-8'),
          '/author_voice.css': ('author_voice.css', 'text/css; charset=utf-8')}
ACTIONS = {'new', 'start', 'stop_pending', 'turn', 'ack', 'interrupt', 'stop', 'encounter', 'delete'}


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, engine, token, port=0):
        self.engine, self.token = engine, token
        super().__init__(('127.0.0.1', port), Handler)
        self.authority = '127.0.0.1:' + str(self.server_port)
        self.origin = 'http://' + self.authority

    def handle_error(self, request, client_address):
        pass  # Never print requests, dialogue, SDP or provider bodies.


class Handler(GuardedHandler):
    server_version = 'PrimerAuthorVoice'

    def _send(self, status, value, content_type='application/json; charset=utf-8'):
        data = value if isinstance(value, bytes) else json.dumps(value, ensure_ascii=False, allow_nan=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Permissions-Policy', 'microphone=(self), camera=(), geolocation=()')
        self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; media-src 'self' blob:; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _error(self, error):
        if isinstance(error, (CompareError, ProviderError)):
            self._send(400 if str(error) == 'invalid_request' else 409, {'error': str(error)})
        elif isinstance(error, (ValueError, TypeError, KeyError, UnicodeError)):
            self._send(400, {'error': 'invalid_request'})
        elif isinstance(error, OSError):
            self._send(500, {'error': 'local_file_error'})
        else:
            self._send(500, {'error': 'server_error'})

    def do_GET(self):
        try:
            parsed = urlsplit(self.path)
            if not self._guard(parsed.path.startswith('/api/')):
                return
            if parsed.path in STATIC and not parsed.query:
                filename, mime = STATIC[parsed.path]
                self._send(200, (ROOT / 'static' / filename).read_bytes(), mime)
                return
            engine = self.server.engine
            if parsed.path == '/api/config' and not parsed.query:
                self._send(200, {'version': VERSION, 'available': engine.available,
                    'model': engine.model, 'reasoning': engine.author_effort,
                    'author_effort': engine.author_effort, 'realtime_model': engine.realtime_model,
                    'realtime_effort': engine.realtime_effort,
                    'transcription_model': engine.transcription_model, 'speech_backend': 'realtime',
                    'max_turns': MAX_TURNS,
                    'trials': engine.summaries(), 'unreadable_trials': engine.unreadable})
                return
            query = parse_qs(parsed.query, strict_parsing=True, max_num_fields=3)
            if any(len(v) != 1 for v in query.values()):
                raise CompareError('invalid_request')
            if parsed.path in ('/api/state', '/api/report') and set(query) == {'trial'}:
                method = engine.state if parsed.path == '/api/state' else engine.report
                self._send(200, method(query['trial'][0]))
                return
            if parsed.path == '/api/events' and set(query) == {'session', 'after'}:
                self._send(200, engine.events(query['session'][0], int(query['after'][0])))
                return
            self._send(404, {'error': 'not_found'})
        except Exception as error:
            self._error(error)

    def do_POST(self):
        try:
            if not self._guard(True):
                return
            parsed = urlsplit(self.path)
            action = parsed.path.removeprefix('/api/')
            if parsed.query or not parsed.path.startswith('/api/') or action not in ACTIONS:
                self._send(404, {'error': 'not_found'})
                return
            if self.headers.get_content_type() != 'application/json' or self.headers.get('Transfer-Encoding'):
                self._send(415, {'error': 'json_required'})
                return
            length = self.headers.get('Content-Length', '')
            if not length.isdigit() or not 1 <= int(length) <= 65536:
                self._send(413, {'error': 'request_too_large'})
                return
            raw = self.rfile.read(int(length))
            if len(raw) != int(length):
                raise CompareError('invalid_request')
            body = _decode_json(raw)
            if not isinstance(body, dict):
                raise CompareError('invalid_request')
            self._send(200, getattr(self.server.engine, action)(body))
        except Exception as error:
            self._error(error)


def main(argv=None):
    parser = argparse.ArgumentParser(description=VERSION + '. Adult fictional rehearsal with a central author and native Realtime speech.')
    parser.add_argument('--version', action='version', version=VERSION)
    parser.add_argument('--port', type=int, default=0)
    parser.add_argument('--state-dir', default=str(ROOT / 'author-voice-data'))
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--no-api', action='store_true', help='Inspect saved trials without API calls or microphone sessions.')
    parser.add_argument('--author-effort', choices=('low', 'medium'), default='low',
                        help='GPT-5.4 reasoning effort: low for the latency trial; medium to compare with the earlier author setting.')
    parser.add_argument('--transcription-model', choices=('gpt-4o-transcribe', 'gpt-4o-mini-transcribe'),
                        default='gpt-4o-transcribe', help='Model for the transcript sent to the central author.')
    args = parser.parse_args(argv)
    if not 0 <= args.port <= 65535:
        parser.error('port must be between 0 and 65535')
    key = '' if args.no_api else os.environ.get('OPENAI_API_KEY', '').strip()
    if not key and not args.no_api:
        if not sys.stdin.isatty():
            print('Use a terminal to enter the API key, or add --no-api for an offline preview.', file=sys.stderr)
            return 2
        try:
            key = getpass.getpass('OpenAI API key (hidden, not saved): ').strip()
        except (EOFError, KeyboardInterrupt):
            print('\nCancelled.', file=sys.stderr)
            return 2
        if not key:
            print('No key entered. Add --no-api to inspect the trial offline.', file=sys.stderr)
            return 2
    engine = None
    try:
        engine = AuthorVoice(args.state_dir, key, author_effort=args.author_effort,
                            transcription_model=args.transcription_model)
        server = Server(engine, secrets.token_urlsafe(32), args.port)
    except (OSError, ProviderError):
        if engine:
            engine.close()
        print('Could not open the voice trial. Check the port and writable data folder.', file=sys.stderr)
        return 2
    url = server.origin + '/#key=' + server.token
    print(VERSION, flush=True)
    print('Open this private local link:\n' + url, flush=True)
    print('Adult fictional rehearsal. Start voice makes paid API calls.' if key else
          'Offline preview. Voice and paid generation are disabled.', flush=True)
    if not args.no_browser:
        try:
            webbrowser.open(url)
        except webbrowser.Error:
            pass
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        print('\nVoice trial stopped.', flush=True)
    finally:
        engine.close()
        server.server_close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
