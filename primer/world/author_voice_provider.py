"""Bounded provider transport for the adult author-led voice rehearsal.

Only a complete first ``line`` field is released early. All editorial fields wait
for the final Responses object and local schema validation. Early speech is not
a state commit: callers must discard proposals on error or interrupted playback.
No audio, key, provider error body, or transcript is written or logged here.
"""
import codecs
from contextlib import contextmanager
import json
import re
import socket
import threading
import time
import urllib.error
import urllib.request

from compare_provider import Provider, ProviderError, _decode_json, _matches_schema, _safe_usage


def _elapsed(started):
    return max(0, round((time.monotonic() - started) * 1000))


def _valid_line(line):
    if not isinstance(line, str) or not line.strip() or len(line) > 900:
        raise ProviderError('provider_invalid_line')
    try:
        line.encode('utf-8')  # Reject unpaired JSON surrogate escapes before TTS.
    except UnicodeError:
        raise ProviderError('provider_invalid_line') from None
    return line


def _first_line(text):
    """Return one complete first JSON string, never a partial escaped value.

    A following comma/closing brace is required. Final strict decoding still
    rejects duplicate members, malformed tails and changed/repeated lines.
    """
    prefix = re.match(r'^\s*\{\s*"line"\s*:\s*', text)
    if not prefix:
        return None
    try:
        value, end = json.JSONDecoder().raw_decode(text, prefix.end())
    except ValueError:
        return None
    tail = text[end:].lstrip()
    if not tail:
        return None
    if tail[0] not in ',}':
        raise ProviderError('provider_invalid_structure')
    return _valid_line(value)


class _ReadGuard:
    """Interrupt a connected socket on cancellation or the whole-call deadline.

    Opening the HTTPS connection has its own 25-second timeout. Once headers
    arrive the socket timeout changes to the remaining whole-call allowance and
    the watchdog can shut down urllib's socket, including a blocked read.
    Closing a request is best effort provider cancellation, not a billing refund.
    """
    def __init__(self, cancel, seconds):
        self.cancel = cancel
        self.started = time.monotonic()
        self.deadline = self.started + seconds
        self.finished = threading.Event()
        self.response = None

    def check(self):
        if self.cancel.is_set():
            raise ProviderError('provider_cancelled')
        if time.monotonic() >= self.deadline:
            raise ProviderError('provider_timeout')

    def watch(self):
        while not self.finished.wait(0.05):
            if self.cancel.is_set() or time.monotonic() >= self.deadline:
                response = self.response
                if response is not None:
                    try:
                        response.fp.raw._sock.shutdown(socket.SHUT_RDWR)
                    except (AttributeError, OSError):
                        pass
                    try:
                        response.close()
                    except Exception:
                        pass
                return


class VoiceProvider(Provider):
    STREAM_SECONDS = 90
    PCM_LIMIT = 4 * 1024 * 1024
    CHUNK_BYTES = 2048
    REQUEST_LIMIT = 1024 * 1024
    SDP_LIMIT = 24000

    @staticmethod
    def _cancel(cancel):
        if not isinstance(cancel, threading.Event):
            raise ProviderError('provider_invalid_input')

    def _body(self, payload):
        try:
            body = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode('utf-8')
        except Exception:
            raise ProviderError('provider_invalid_input') from None
        if len(body) > self.REQUEST_LIMIT:
            raise ProviderError('provider_invalid_input')
        return body

    @contextmanager
    def _open(self, path, body, content_type, accepted_types, cancel, guard, key=None):
        if not self.key:
            raise ProviderError('provider_key_missing')
        guard.check()
        response = None
        try:
            request = urllib.request.Request(
                'https://api.openai.com/v1/' + path, data=body, method='POST',
                headers={'Authorization': 'Bearer ' + (key or self.key),
                         'Content-Type': content_type})
            response = urllib.request.urlopen(
                request, timeout=max(0.1, min(25, guard.deadline - time.monotonic())))
            guard.response = response
            guard.check()
            try:
                # urllib keeps the opening timeout on its socket. A valid quiet
                # reasoning interval may last longer; the watchdog still owns
                # the total deadline and can interrupt a blocked connected read.
                response.fp.raw._sock.settimeout(max(0.1, guard.deadline - time.monotonic()))
            except AttributeError:
                # In-memory/mock transports have no connected socket.
                pass
            watcher = threading.Thread(target=guard.watch, daemon=True)
            watcher.start()
            guard.check()
            received_type = response.headers.get('Content-Type', '').split(';', 1)[0].strip().lower()
            if received_type not in accepted_types:
                raise ProviderError('provider_invalid_content_type')
            yield response
            guard.check()
        except ProviderError:
            raise
        except urllib.error.HTTPError as exc:
            # Never read the body: it may contain input or credential details.
            exc.close()
            guard.check()
            code = ('provider_auth_failed' if exc.code in (401, 403) else
                    'provider_rate_limited' if exc.code == 429 else 'provider_request_failed')
            raise ProviderError(code) from None
        except (TimeoutError, urllib.error.URLError, OSError):
            guard.check()
            raise ProviderError('provider_connection_failed') from None
        except Exception:
            guard.check()
            raise ProviderError('provider_malformed_response') from None
        finally:
            guard.finished.set()
            if response is not None:
                try:
                    response.close()
                except Exception:
                    pass
            guard.response = None

    def _chunks(self, response, guard, limit):
        total = 0
        read = getattr(response, 'read1', response.read)
        while True:
            guard.check()
            chunk = read(self.CHUNK_BYTES)
            guard.check()
            if not isinstance(chunk, bytes):
                raise ProviderError('provider_malformed_response')
            if not chunk:
                return
            total += len(chunk)
            if total > limit:
                raise ProviderError('provider_response_limit')
            yield chunk

    def _events(self, response, guard):
        decoder = codecs.getincrementaldecoder('utf-8')('strict')
        pending = ''
        data = []
        event_name = None
        for chunk in self._chunks(response, guard, self.RESPONSE_LIMIT):
            pending += decoder.decode(chunk)
            while '\n' in pending:
                line, pending = pending.split('\n', 1)
                line = line.rstrip('\r')
                if not line:
                    if data:
                        raw = '\n'.join(data)
                        data = []
                        if raw == '[DONE]':
                            yield {'type': '_done'}
                        else:
                            event = _decode_json(raw)
                            if (not isinstance(event, dict) or not isinstance(event.get('type'), str)
                                    or (event_name and event_name != event['type'])):
                                raise ProviderError('provider_malformed_response')
                            yield event
                    event_name = None
                elif line.startswith('data:'):
                    data.append(line[5:].lstrip(' '))
                elif line.startswith('event:'):
                    if event_name is not None:
                        raise ProviderError('provider_malformed_response')
                    event_name = line[6:].strip()
                elif line.startswith(':') or line.startswith(('id:', 'retry:')):
                    continue
                else:
                    raise ProviderError('provider_malformed_response')
        pending += decoder.decode(b'', final=True)
        if pending.strip() or data:
            raise ProviderError('provider_incomplete')

    @staticmethod
    def _final_text(response):
        if not isinstance(response, dict):
            raise ProviderError('provider_malformed_response')
        if response.get('status') != 'completed':
            raise ProviderError('provider_incomplete')
        output = response.get('output')
        if not isinstance(output, list):
            raise ProviderError('provider_malformed_response')
        messages = []
        for item in output:
            if not isinstance(item, dict):
                raise ProviderError('provider_malformed_response')
            if item.get('type') == 'refusal':
                raise ProviderError('provider_refused')
            if item.get('type') == 'reasoning':
                continue
            if item.get('type') != 'message':
                raise ProviderError('provider_invalid_structure')
            if item.get('status') != 'completed' or item.get('role', 'assistant') != 'assistant':
                raise ProviderError('provider_incomplete')
            content = item.get('content')
            if not isinstance(content, list):
                raise ProviderError('provider_malformed_response')
            if any(isinstance(part, dict) and part.get('type') == 'refusal' for part in content):
                raise ProviderError('provider_refused')
            if (len(content) != 1 or not isinstance(content[0], dict)
                    or content[0].get('type') != 'output_text'
                    or not isinstance(content[0].get('text'), str)):
                raise ProviderError('provider_invalid_structure')
            messages.append((item.get('id'), content[0]['text']))
        if len(messages) != 1:
            raise ProviderError('provider_invalid_structure')
        return messages[0]

    def author_stream(self, instructions, payload, schema, on_line, cancel):
        """Release line once; return the complete validated editorial proposal.

        ``on_line`` must enqueue work promptly, not block on speech generation.
        The callback can occur before a later error, so it does not authorise a
        memory commit. Cancellation prevents all subsequent callbacks.
        """
        self._cancel(cancel)
        properties = schema.get('properties') if isinstance(schema, dict) else None
        if (not isinstance(instructions, str) or not instructions.strip()
                or not isinstance(properties, dict) or not callable(on_line)
                or list(properties)[:1] != ['line']
                or not isinstance(properties['line'], dict)
                or properties['line'].get('type') != 'string'):
            raise ProviderError('provider_invalid_input')
        input_text = self._body(payload).decode('utf-8')
        body = self._body({
            'model': self.model, 'store': False, 'stream': True,
            'instructions': instructions, 'input': input_text,
            'reasoning': {'effort': 'medium'}, 'max_output_tokens': 6000,
            'text': {'format': {'type': 'json_schema', 'name': 'author_voice_turn',
                                'strict': True, 'schema': schema}},
        })
        guard = _ReadGuard(cancel, self.STREAM_SECONDS)
        spoken = None
        line_ms = None
        text = ''
        identity = None
        text_done = False
        with self._open('responses', body, 'application/json', {'text/event-stream'}, cancel, guard) as response:
            for event in self._events(response, guard):
                guard.check()
                kind = event['type']
                if kind.startswith('response.refusal.'):
                    raise ProviderError('provider_refused')
                if kind in ('response.incomplete', 'response.failed', 'error', '_done'):
                    raise ProviderError('provider_incomplete' if kind != 'error' else 'provider_request_failed')
                if kind in ('response.output_text.delta', 'response.output_text.done'):
                    current = (event.get('item_id'), event.get('output_index'), event.get('content_index'))
                    if (not isinstance(current[0], str) or not current[0]
                            or type(current[1]) is not int or current[1] < 0
                            or type(current[2]) is not int or current[2] != 0
                            or (identity is not None and current != identity) or text_done):
                        raise ProviderError('provider_stream_mismatch')
                    identity = current
                    if kind.endswith('.done'):
                        if event.get('text') != text:
                            raise ProviderError('provider_stream_mismatch')
                        text_done = True
                        continue
                    delta = event.get('delta')
                    if not isinstance(delta, str):
                        raise ProviderError('provider_malformed_response')
                    text += delta
                    if spoken is None:
                        spoken = _first_line(text)
                        if spoken is not None:
                            guard.check()
                            line_ms = _elapsed(guard.started)
                            on_line(spoken)
                            guard.check()
                elif kind == 'response.completed':
                    final = event.get('response')
                    item_id, final_text = self._final_text(final)
                    if not identity or identity[0] != item_id or final_text != text:
                        raise ProviderError('provider_stream_mismatch')
                    try:
                        value = _decode_json(final_text)
                        if not _matches_schema(value, schema):
                            raise ValueError('schema')
                        json.dumps(value, ensure_ascii=False, allow_nan=False).encode('utf-8')
                    except Exception:
                        raise ProviderError('provider_invalid_structure') from None
                    if spoken is None or value.get('line') != spoken:
                        raise ProviderError('provider_stream_mismatch')
                    guard.check()
                    return {'data': value, 'usage': _safe_usage(final.get('usage')),
                            'elapsed_ms': _elapsed(guard.started), 'line_ms': line_ms}
        raise ProviderError('provider_incomplete')

    def speech_stream(self, text, actor, language, voice, on_chunk, cancel):
        """Stream mono 24 kHz signed little-endian PCM, aligned to 16-bit samples."""
        self._cancel(cancel)
        _valid_line(text)
        if (actor not in ('lumi', 'wizard') or language not in ('it', 'en')
                or voice not in ('marin', 'cedar') or not callable(on_chunk)):
            raise ProviderError('provider_invalid_input')
        locale = 'Italiano naturale.' if language == 'it' else 'Natural English.'
        style = (
            'Speak as Lumi, a fictional child character. Light, spontaneous everyday '
            'conversation, with interest in the particular words. Unhurried, simple '
            'phrasing; no assistant or counsellor cadence, baby talk or exaggerated acting.'
            if actor == 'lumi' else
            'Speak as the fictional Mago (Wizard). Warm, thoughtful conversation with '
            'understated playful dignity. Gentle humour comes from the words; no booming '
            'caricature or theatrical announcement.'
        )
        body = self._body({'model': 'gpt-4o-mini-tts', 'voice': voice, 'input': text,
                           'instructions': locale + ' ' + style, 'response_format': 'pcm',
                           'stream_format': 'audio'})
        guard = _ReadGuard(cancel, self.STREAM_SECONDS)
        first_ms = None
        total = 0
        pending = b''
        with self._open('audio/speech', body, 'application/json',
                        {'audio/pcm', 'audio/x-pcm', 'application/octet-stream'}, cancel, guard) as response:
            for chunk in self._chunks(response, guard, self.PCM_LIMIT):
                pending += chunk
                while len(pending) >= 2:
                    size = min(self.CHUNK_BYTES, len(pending) // 2 * 2)
                    chunk, pending = pending[:size], pending[size:]
                    guard.check()
                    if first_ms is None:
                        first_ms = _elapsed(guard.started)
                    on_chunk(chunk)
                    total += len(chunk)
                    guard.check()
            if pending:
                raise ProviderError('provider_invalid_audio')
            if not total:
                raise ProviderError('provider_empty_audio')
        return {'elapsed_ms': _elapsed(guard.started), 'first_chunk_ms': first_ms, 'bytes': total}

    @classmethod
    def _valid_sdp(cls, sdp):
        return (isinstance(sdp, str) and 0 < len(sdp.encode('utf-8')) <= cls.SDP_LIMIT
                and sdp.startswith(('v=0\r\n', 'v=0\n')) and '\nm=audio ' in sdp and '\x00' not in sdp)

    def transcription(self, sdp, language, noise='near_field'):
        """Exchange a browser offer for a transcription-only WebRTC answer.

        The client_secrets endpoint explicitly supports transcription sessions;
        the multipart calls schema supports realtime sessions only. Use the
        documented ephemeral-token/raw-SDP flow, but retain BOTH keys server-side.
        The returned secret expires after 60 s; it is not a session duration cap.
        """
        try:
            valid = self._valid_sdp(sdp)
        except UnicodeError:
            valid = False
        if not valid or language not in ('it', 'en') or noise not in ('near_field', 'far_field'):
            raise ProviderError('provider_invalid_input')
        session = {'type': 'transcription', 'audio': {'input': {
            'format': {'type': 'audio/pcm', 'rate': 24000},
            'transcription': {'model': 'gpt-4o-mini-transcribe', 'language': language},
            'noise_reduction': {'type': noise},
            'turn_detection': {'type': 'server_vad', 'threshold': 0.6,
                               'prefix_padding_ms': 300, 'silence_duration_ms': 700},
        }}}
        body = self._body({'expires_after': {'anchor': 'created_at', 'seconds': 60}, 'session': session})
        started = time.monotonic()
        cancel = threading.Event()
        guard = _ReadGuard(cancel, 45)
        with self._open('realtime/client_secrets', body, 'application/json', {'application/json'}, cancel, guard) as response:
            raw = b''.join(self._chunks(response, guard, 32768))
            try:
                created = _decode_json(raw)
                token = created['value']
                effective = created['session']
                if (not isinstance(token, str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,1024}', token)
                        or not isinstance(effective, dict) or effective.get('type') != 'transcription'):
                    raise ValueError('session')
            except Exception:
                raise ProviderError('provider_invalid_session') from None
        # Same total handshake deadline; a fresh guard owns the second socket.
        guard = _ReadGuard(cancel, max(0, 45 - (time.monotonic() - started)))
        with self._open('realtime/calls', sdp.encode('utf-8'), 'application/sdp',
                        {'application/sdp', 'text/plain'}, cancel, guard, key=token) as response:
            raw = b''.join(self._chunks(response, guard, self.SDP_LIMIT))
            try:
                answer = raw.decode('utf-8')
                if not self._valid_sdp(answer):
                    raise ValueError('sdp')
            except Exception:
                raise ProviderError('provider_invalid_sdp') from None
        return {'sdp': answer, 'elapsed_ms': _elapsed(started)}
