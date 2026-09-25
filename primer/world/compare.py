#!/usr/bin/env python3
"""Standalone adult author comparison; leaves the working voice app untouched."""
import argparse
import getpass
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import sys
from urllib.parse import parse_qs, urlsplit
import webbrowser

from compare_core import Comparison, CompareError, MAX_TURNS, MAX_SPEECH
from compare_provider import ProviderError, _decode_json
from comparison_cases import CASES, RUBRIC

VERSION = 'Primer Author Comparison v1.1 (2026-09-25)'
ROOT = Path(__file__).resolve().parent
STATIC = {'/': ('compare.html', 'text/html; charset=utf-8'),
          '/compare.js': ('compare.js', 'text/javascript; charset=utf-8'),
          '/compare.css': ('compare.css', 'text/css; charset=utf-8')}
ACTIONS = {'new', 'turn', 'accept', 'cancel', 'encounter', 'rate', 'reveal', 'speech', 'delete'}


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, engine, token, port=0):
        self.engine, self.token = engine, token
        super().__init__(('127.0.0.1', port), Handler)
        self.authority = '127.0.0.1:' + str(self.server_port)
        self.origin = 'http://' + self.authority

    def handle_error(self, request, client_address):
        # Requests and provider failures must never print dialogue or credentials.
        pass


class Handler(BaseHTTPRequestHandler):
    server_version = 'PrimerComparison'
    sys_version = ''

    def log_message(self, format, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def _send(self, status, value, content_type='application/json; charset=utf-8'):
        data = value if isinstance(value, bytes) else json.dumps(value, ensure_ascii=False, allow_nan=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Permissions-Policy', 'microphone=(), camera=(), geolocation=()')
        self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; media-src 'self' blob:; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _guard(self, api=False):
        if self.headers.get('Host') != self.server.authority:
            self._send(403, {'error': 'host_rejected'})
            return False
        origin = self.headers.get('Origin')
        if origin is not None and origin != self.server.origin:
            self._send(403, {'error': 'origin_rejected'})
            return False
        if self.headers.get('Sec-Fetch-Site') == 'cross-site':
            self._send(403, {'error': 'origin_rejected'})
            return False
        expected = ('Bearer ' + self.server.token).encode('utf-8')
        actual = self.headers.get('Authorization', '').encode('utf-8')
        if api and not hmac.compare_digest(actual, expected):
            self._send(401, {'error': 'authorization_required'})
            return False
        return True

    def do_GET(self):
        try:
            parsed = urlsplit(self.path)
            api = parsed.path.startswith('/api/')
            if not self._guard(api):
                return
            if parsed.path in STATIC and not parsed.query:
                filename, mime = STATIC[parsed.path]
                self._send(200, (ROOT / 'static' / filename).read_bytes(), mime)
                return
            if parsed.path == '/api/config' and not parsed.query:
                engine = self.server.engine
                self._send(200, {'available': engine.available, 'model': engine.model,
                                 'max_turns': MAX_TURNS, 'max_speech_calls': MAX_SPEECH,
                                 'cases': CASES, 'rubric': RUBRIC, 'trials': engine.summaries(),
                                 'unreadable_trials': engine.unreadable})
                return
            if parsed.path in ('/api/state', '/api/report'):
                query = parse_qs(parsed.query, strict_parsing=True, max_num_fields=2)
                if set(query) != {'trial'} or len(query['trial']) != 1:
                    raise CompareError('invalid_request')
                action = self.server.engine.state if parsed.path.endswith('/state') else self.server.engine.report
                self._send(200, action(query['trial'][0]))
                return
            self._send(404, {'error': 'not_found'})
        except (CompareError, ProviderError) as error:
            self._send(400 if str(error) == 'invalid_request' else 409, {'error': str(error)})
        except (ValueError, TypeError, KeyError):
            self._send(400, {'error': 'invalid_request'})
        except OSError:
            self._send(500, {'error': 'local_read_failed'})
        except Exception:
            self._send(500, {'error': 'server_error'})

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
            raw_length = self.headers.get('Content-Length', '')
            if not raw_length.isdigit() or not 1 <= int(raw_length) <= 32768:
                self._send(413, {'error': 'request_too_large'})
                return
            raw = self.rfile.read(int(raw_length))
            if len(raw) != int(raw_length):
                raise CompareError('invalid_request')
            body = _decode_json(raw)
            if not isinstance(body, dict):
                raise CompareError('invalid_request')
            result = getattr(self.server.engine, action)(body)
            self._send(200, result, 'audio/mpeg' if action == 'speech' else 'application/json; charset=utf-8')
        except (CompareError, ProviderError) as error:
            self._send(400 if str(error) == 'invalid_request' else 409, {'error': str(error)})
        except (ValueError, TypeError, KeyError, UnicodeError):
            self._send(400, {'error': 'invalid_request'})
        except OSError:
            self._send(500, {'error': 'local_write_failed'})
        except Exception:
            self._send(500, {'error': 'server_error'})

    def do_OPTIONS(self):
        self._send(403, {'error': 'origin_rejected'})


def main(argv=None):
    parser = argparse.ArgumentParser(description=VERSION + '. Adult fictional text comparison; optional speech, no microphone.')
    parser.add_argument('--version', action='version', version=VERSION)
    parser.add_argument('--port', type=int, default=0, help='Local port; 0 chooses a free port.')
    parser.add_argument('--state-dir', type=Path, default=ROOT / 'author-comparison', help='Separate local experiment data folder.')
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--no-api', action='store_true', help='Preview or inspect saved trials without an API key.')
    args = parser.parse_args(argv)
    if not 0 <= args.port <= 65535:
        parser.error('port must be between 0 and 65535')
    key = ''
    if not args.no_api:
        key = os.environ.get('OPENAI_API_KEY', '').strip()
        if not key:
            try:
                key = getpass.getpass('OpenAI API key (hidden; never saved): ').strip()
            except (EOFError, KeyboardInterrupt):
                print('\nUse --no-api to open the comparison without a key.', file=sys.stderr)
                return 2
        if not key:
            print('No key entered. Use --no-api for an offline preview.', file=sys.stderr)
            return 2
    engine = None
    try:
        engine = Comparison(args.state_dir, key=key)
        server = Server(engine, secrets.token_urlsafe(32), args.port)
    except (OSError, ProviderError):
        if engine:
            engine.close()
        print('Could not open the local comparison. Check the port and writable state folder.', file=sys.stderr)
        return 2
    url = server.origin + '/#key=' + server.token
    print(VERSION, flush=True)
    print('Open this private local link:\n' + url, flush=True)
    print('Adult fictional rehearsal. Paid API calls begin only when you request a pair or speech.' if key else 'Offline preview: generation and new speech are disabled.', flush=True)
    if not args.no_browser:
        try:
            webbrowser.open(url)
        except webbrowser.Error:
            pass
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        print('\nComparison stopped.', flush=True)
    finally:
        engine.close()
        server.server_close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
