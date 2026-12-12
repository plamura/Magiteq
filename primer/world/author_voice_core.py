"""Local author-led voice rehearsal; generation and playback are separate facts.

One adult fictional profile per trial. User transcripts are durable before any
generation. A character's proposed edits commit only after complete playback AND
validation of the author's complete response. Interrupted text is never supplied
as a completed assistant turn. The original voice and comparison stores are separate.
"""
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import secrets
import tempfile
import threading
import time
import unicodedata

from author import AUTHOR_INSTRUCTIONS, AUTHOR_SCHEMA
from author_voice_provider import VoiceProvider
from author_voice_direction import VOICE_DIRECTION
from compare_core import CompareError, ID, _merge, _require, apply_patch
from compare_provider import ProviderError, _decode_json
from founding_cast import FOUNDING_REVISION, founding
from profile import validate_nickname
from world import WorldError

MAX_TURNS = 40
SESSION_SECONDS = 300
VOICE_INSTRUCTIONS = AUTHOR_INSTRUCTIONS + """

VOICE REHEARSAL — this delivery contract replaces the text trial's acceptance rule.
Write the same restrained, particular dialogue as in the text rehearsal. The first
JSON property, line, is sent to the Realtime performer as soon as its entire string
is available. The performer is instructed to speak exactly that line. It can still
depart from the script: the application records its final speech transcript and
discards your proposed edits if the spoken words differ. There is no need for
filler while you think. Usually one or two short sentences are enough.
Your remaining properties are private proposals, never spoken. The application
commits them only after reported complete audio playback, a matching speech
transcript, AND full validation of the author's response; it never
infers that the listener understood, agreed, or even heard the loudspeaker.

History contains only this actor's received participant transcripts and completed
playback lines, with their event ids. Transcription can be wrong: accept corrections
and ask briefly about a confusing detail instead of guessing an elaborate meaning.
The separate delivery_notices list says when speech was interrupted or never
completed; its unplayed words are deliberately absent. Do not assume an unheard
question was asked, a suggestion was accepted, or an activity happened. The visitor
can respond to a fragment they heard, which you can acknowledge without pretending
the whole line was delivered. Never infer tone of voice from text alone.

For this voice trial, evidence_ids may use ids from the supplied history,
user_turn.id, and assistant_event_id (the proposed line). This replaces the text
trial's current-turn-only restriction. Use exact supplied ids, only for this actor.
Earlier raw turns are included so that you can recover useful details after an
interrupted memory update. Consolidate facts into stable, revisable entries; keep
a volunteered name and still-relevant project details when the topic changes.
Do not treat the operator's profile nickname as a name already learned. The
application-owned introduction is the only automatic transfer between characters.
""" + VOICE_DIRECTION


def _metric(value):
    _require(value is None or (type(value) in (int, float) and math.isfinite(value)
                             and 0 <= value <= 600000), 'invalid_metrics')
    return None if value is None else round(value)


def _code(error):
    code = str(error) if isinstance(error, (CompareError, ProviderError)) else 'generation_failed'
    return code if re.fullmatch(r'[a-z0-9_]{1,80}', code) else 'generation_failed'


def _speech_key(text):
    """Ignore casing/sentence punctuation, retaining word and numeric meaning.

    Be conservative: different number spellings may reject a proposal, but a
    lost minus sign, decimal separator or word boundary must never approve it.
    """
    normalized = unicodedata.normalize('NFKC', text).casefold().replace('−', '-')
    return tuple(re.findall(r'\d+(?:[.,]\d+)*|[^\W_]+|[+\-*/=<>%€$£^]', normalized))


def _completed_text(turn):
    # Pre-Realtime stores contain only the exact TTS input. New completed turns
    # must use the browser-reported final speech transcript, never the proposal.
    return turn.get('performed_line', '') if turn.get('speech_backend') == 'realtime' else turn['line']


class AuthorVoice:
    def __init__(self, directory, key='', provider=None, *, author_effort='low',
                 transcription_model='gpt-4o-transcribe'):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.provider = provider or VoiceProvider(key, author_effort=author_effort,
                                                 transcription_model=transcription_model)
        self.available = bool(key) or provider is not None
        self.model = getattr(self.provider, 'model', 'gpt-5.4')
        self.author_effort = getattr(self.provider, 'author_effort', author_effort)
        self.transcription_model = getattr(self.provider, 'transcription_model', transcription_model)
        self.realtime_model = getattr(self.provider, 'realtime_model', 'gpt-realtime-2.1')
        self.realtime_effort = getattr(self.provider, 'realtime_effort', 'minimal')
        self.speech_backend = 'realtime'
        self.lock = threading.RLock()
        self.changed = threading.Condition(self.lock)
        self.slots = threading.BoundedSemaphore(2)
        self.trials, self.sessions, self.jobs = {}, {}, {}
        self.cancelled_starts = {}
        self.closed = False
        self.unreadable = 0
        self.usage_unreadable = False
        self.start_attempts = []
        usage_path = self.directory / 'author_voice_usage.json'
        if usage_path.exists():
            try:
                _require(usage_path.stat().st_size < 16384)
                usage = _decode_json(usage_path.read_text(encoding='utf-8'))
                _require(usage['format'] == 'author_voice_usage_1')
                _require(isinstance(usage['starts'], list) and len(usage['starts']) <= 4)
                _require(all(type(t) in (int, float) and math.isfinite(t) and t >= 0 for t in usage['starts']))
                self.start_attempts = usage['starts']
            except (ValueError, KeyError, TypeError, OSError, CompareError):
                self.usage_unreadable = True
        self.canon = (Path(__file__).parent / 'AUTHOR_STORY_CANON.md').read_text(encoding='utf-8')
        for path in self.directory.glob('*.json'):
            if not ID.fullmatch(path.stem):
                continue
            try:
                _require(path.stat().st_size <= 4_000_000)
                trial = _decode_json(path.read_text(encoding='utf-8'))
                _require(trial['format'] == 'author_voice_1' and trial['id'] == path.stem)
                _require(trial['model'] == self.model and len(trial['turns']) <= MAX_TURNS)
                _require(trial['profile']['mode'] == 'adult_rehearsal')
                _require(set(trial['actors']) == {'lumi', 'wizard'})
                for turn in trial['turns']:
                    if turn.get('speech_backend') == 'realtime' and turn['delivery'] == 'completed':
                        _require(isinstance(turn.get('performed_line'), str)
                                 and 0 < len(turn['performed_line'].strip()) <= 2000)
                        _require(type(turn.get('speech_match')) is bool)
                    if turn['delivery'] == 'pending':
                        turn['delivery'] = 'unknown_after_restart'
                    if turn['memory_status'] == 'pending':
                        turn['memory_status'] = 'not_committed_after_restart'
                trial['active_job'] = None
                self._save(trial)
            except (ValueError, KeyError, TypeError, OSError, CompareError):
                self.unreadable += 1

    def _save(self, trial):
        trial['updated_at'] = time.time()
        self._write_json(self.directory / (trial['id'] + '.json'), trial)
        self.trials[trial['id']] = trial

    def _write_json(self, path, value):
        fd, name = tempfile.mkstemp(prefix='.author-voice-', dir=self.directory)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as out:
                json.dump(value, out, ensure_ascii=False, allow_nan=False, indent=2)
                out.write('\n')
                out.flush()
                os.fsync(out.fileno())
            os.replace(name, path)
        finally:
            if os.path.exists(name):
                os.unlink(name)

    def _get(self, identifier):
        _require(isinstance(identifier, str) and ID.fullmatch(identifier), 'invalid_trial')
        _require(not self.closed and identifier in self.trials, 'trial_unavailable')
        return self.trials[identifier]

    def _session(self, token, allow_closed=False):
        _require(isinstance(token, str) and token in self.sessions, 'session_unavailable')
        session = self.sessions[token]
        if not session['closed'] and time.time() >= session['expires_at']:
            self._stop(session)
        _require(allow_closed or not session['closed'], 'session_ended')
        return session

    def _active(self, trial):
        return any(s['trial'] == trial['id'] and not s['closed']
                   for s in self.sessions.values())

    def summaries(self):
        with self.lock:
            return [{'id': t['id'], **{k: t['profile'][k] for k in
                    ('nickname', 'language', 'age', 'gender')}} for t in
                    sorted(self.trials.values(), key=lambda t: t['updated_at'], reverse=True)]

    def new(self, body):
        _require(set(body) == {'language', 'age', 'gender', 'nickname', 'voice', 'adult', 'fictional', 'retain'})
        self._consent(body)
        _require(body['language'] in ('it', 'en') and body['gender'] in ('girl', 'boy', 'neutral'))
        _require(type(body['age']) is int and 7 <= body['age'] <= 11 and body['voice'] in ('marin', 'cedar'))
        try:
            name = validate_nickname(body['nickname'])
        except WorldError:
            raise CompareError('invalid_nickname') from None
        profile = {k: body[k] for k in ('language', 'age', 'gender', 'voice')}
        profile.update(nickname=name, mode='adult_rehearsal')
        trial = dict(format='author_voice_1', id=secrets.token_hex(16), profile=profile,
                     model=self.model, reasoning=self.author_effort, author_effort=self.author_effort,
                     speech_backend=self.speech_backend, realtime_model=self.realtime_model,
                     realtime_effort=self.realtime_effort,
                     transcription_model=self.transcription_model, founding_revision=FOUNDING_REVISION,
                     actor='wizard', encounter=1, actors=founding(profile), author_notes=[],
                     turns=[], active_job=None, session_attempts=[], requests={},
                     created_at=time.time(), consent={'adult': True, 'fictional': True,
                     'local_full_dialogue': True})
        with self.lock:
            _require(not self.closed and len(self.trials) < 20, 'trial_limit')
            self._save(trial)
            return {'state': self._public(trial)}

    @staticmethod
    def _consent(body):
        _require(body.get('adult') is True and body.get('fictional') is True
                 and body.get('retain') is True, 'adult_fiction_consent_required')

    def _public(self, trial):
        transcript = []
        for turn in trial['turns']:
            transcript.append({'id': 'u_' + turn['id'], 'turn': turn['id'], 'role': 'user', 'text': turn['user'],
                               'actor': turn['actor'], 'delivery': 'received'})
            if turn['line']:
                transcript.append({'id': 'a_' + turn['id'], 'turn': turn['id'], 'role': 'assistant',
                                   'actor': turn['actor'], 'text': _completed_text(turn)
                                   if turn['delivery'] == 'completed' else turn['line'],
                                   'delivery': turn['delivery']})
        latest = trial['turns'][-1] if trial['turns'] else None
        return {'id': trial['id'], 'profile': copy.deepcopy(trial['profile']),
                'actor': trial['actor'], 'encounter': trial['encounter'],
                'turn_count': len(trial['turns']), 'max_turns': MAX_TURNS,
                'transcript': transcript, 'active': self._active(trial),
                'current_settings': self.settings(),
                'latest_metrics': copy.deepcopy(latest['metrics']) if latest else {},
                'memory_status': latest['memory_status'] if latest else 'empty'}

    def settings(self):
        return {'author_model': self.model, 'author_effort': self.author_effort,
                'speech_backend': self.speech_backend, 'realtime_model': self.realtime_model,
                'realtime_effort': self.realtime_effort,
                'transcription_model': self.transcription_model}

    def state(self, identifier):
        with self.lock:
            return self._public(self._get(identifier))

    def report(self, identifier):
        with self.lock:
            trial = copy.deepcopy(self._get(identifier))
            trial.pop('requests', None)
            trial.pop('active_job', None)
            trial['experiment'] = 'central_author_realtime_voice'
            trial['current_settings'] = self.settings()
            trial['delivery_note'] = ('Completed playback is a browser report, not proof of listening or agreement. '
                'Realtime completed turns preserve authored line and performed_line separately. '
                'Author history uses performed_line; proposed edits require matching normalized spoken words. '
                'Interrupted/unknown generated lines are excluded from author history.')
            trial['timing_note'] = ('Server times start at transcript receipt. Browser end_to_audio_ms measures '
                'receipt of the provider speech_stopped event to estimated playback start; stt_delay_ms measures '
                'that same event to receipt of the final transcript. Both EXCLUDE the preceding 700ms VAD '
                'silence wait and transport. They are not full physical end-of-speech latency. '
                'Browser playback timing does not measure speaker hardware latency. Null means unavailable, not zero.')
            return trial

    def start(self, body):
        _require(set(body) == {'trial', 'sdp', 'adult', 'fictional', 'retain', 'start_id'})
        self._consent(body)
        self._start_id(body['start_id'])
        _require(isinstance(body['sdp'], str) and body['sdp'].startswith('v=0') and len(body['sdp']) <= 24000)
        with self.lock:
            trial = copy.deepcopy(self._get(body['trial']))
            self._prune_starts()
            _require((trial['id'], body['start_id']) not in self.cancelled_starts, 'start_cancelled')
            _require(self.available, 'api_unavailable')
            _require(not self._active(trial), 'session_already_active')
            _require(len(trial['turns']) < MAX_TURNS, 'trial_limit')
            now = time.time()
            _require(not self.usage_unreadable, 'usage_file_unreadable')
            starts = [stamp for stamp in self.start_attempts if now - stamp < 3600]
            _require(len(starts) < 4, 'session_rate_limit')
            starts.append(now)
            self._write_json(self.directory / 'author_voice_usage.json',
                             {'format': 'author_voice_usage_1', 'starts': starts})
            self.start_attempts = starts
            trial['session_attempts'] = [t for t in trial['session_attempts'] if now - t < 3600] + [now]
            self._save(trial)
            token = secrets.token_hex(24)
            session = {'id': token, 'trial': trial['id'], 'start_id': body['start_id'], 'closed': False,
                       'ready': False, 'expires_at': now + SESSION_SECONDS,
                       'events': [], 'counter': 0, 'acked': 0, 'buffer_bytes': 0}
            self.sessions[token] = session
            timer = threading.Timer(SESSION_SECONDS, self._expire, args=(token,))
            timer.daemon = True
            timer.start()
            session['timer'] = timer
        try:
            voice = trial['profile']['voice'] if trial['actor'] == 'lumi' else 'cedar'
            answer = self.provider.realtime(body['sdp'], trial['profile']['language'], trial['actor'], voice)
            with self.lock:
                self._session(token)
                self._get(trial['id'])
                session['ready'] = True
                return {'session': token, 'expires_at': session['expires_at'],
                        'speech_backend': self.speech_backend, 'realtime_model': self.realtime_model,
                        'sdp': answer['sdp'], 'performance_instructions': answer['performance_instructions'],
                        'state': self._public(self.trials[trial['id']])}
        except Exception:
            with self.lock:
                self._stop(session)
            raise

    @staticmethod
    def _start_id(value):
        _require(isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_-]{1,80}', value))

    def _prune_starts(self):
        now = time.monotonic()
        self.cancelled_starts = {k: expiry for k, expiry in self.cancelled_starts.items() if expiry > now}

    def stop_pending(self, body):
        """Cancel an offer even when Stop overtakes the original start request."""
        _require(set(body) == {'trial', 'start_id'})
        self._start_id(body['start_id'])
        _require(isinstance(body['trial'], str) and ID.fullmatch(body['trial']), 'invalid_trial')
        with self.lock:
            self._prune_starts()
            _require(len(self.cancelled_starts) < 256, 'cancellation_limit')
            self.cancelled_starts[(body['trial'], body['start_id'])] = time.monotonic() + 300
            for session in self.sessions.values():
                if session['trial'] == body['trial'] and session['start_id'] == body['start_id']:
                    self._stop(session)
            return {}

    def _expire(self, token):
        with self.lock:
            session = self.sessions.get(token)
            if session and not session['closed']:
                self._stop(session)

    def _emit(self, session, kind, **data):
        if session['closed']:
            return
        event = {'id': session['counter'] + 1, 'type': kind, **data}
        size = len(json.dumps(event, ensure_ascii=False).encode('utf-8'))
        _require(session['buffer_bytes'] + size <= 4 * 1024 * 1024, 'event_buffer_full')
        session['counter'] += 1
        session['events'].append((event, size))
        session['buffer_bytes'] += size
        self.changed.notify_all()

    def events(self, token, after, wait=15):
        _require(type(after) is int and after >= 0, 'invalid_cursor')
        with self.changed:
            session = self._session(token, True)
            _require(session['acked'] <= after <= session['counter'], 'invalid_cursor')
            session['acked'] = after
            kept = [(e, n) for e, n in session['events'] if e['id'] > after]
            session['events'] = kept
            session['buffer_bytes'] = sum(n for _, n in kept)
            if not kept and not session['closed']:
                self.changed.wait_for(lambda: session['closed'] or session['counter'] > after,
                                      timeout=min(15, max(0, wait)))
            return {'events': [copy.deepcopy(e) for e, _ in session['events'][:128]],
                    'closed': session['closed']}

    def _record(self, trial, identifier):
        return next(t for t in trial['turns'] if t['id'] == identifier)

    def _alive(self, job):
        trial = self.trials.get(job['trial'])
        return (not self.closed and not job['cancel'].is_set() and trial is not None
                and trial['active_job'] == job['id'])

    def _cancel(self, trial, reason='interrupted'):
        identifier = trial.get('active_job')
        job = self.jobs.get(identifier)
        if not job:
            return
        job['cancel'].set()
        record = self._record(trial, identifier)
        if record['delivery'] == 'pending':
            record['delivery'] = reason
        if record['memory_status'] == 'pending':
            record['memory_status'] = 'not_committed_' + reason
        trial['active_job'] = None
        self._emit(job['session'], 'interrupted', turn=identifier)

    def turn(self, body):
        _require(set(body) == {'session', 'request_id', 'text', 'stt_delay_ms'})
        text, request = body['text'], body['request_id']
        _require(isinstance(text, str) and 0 < len(text.strip()) <= 2000)
        _require(isinstance(request, str) and re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request))
        stt_delay = _metric(body['stt_delay_ms'])
        digest = hashlib.sha256(text.strip().encode('utf-8')).hexdigest()
        with self.lock:
            session = self._session(body['session'])
            _require(session['ready'], 'session_not_ready')
            trial = copy.deepcopy(self._get(session['trial']))
            request_key = session['id'] + ':' + request
            if request_key in trial['requests']:
                known = trial['requests'][request_key]
                _require(known['digest'] == digest, 'request_id_reused')
                return {'turn': known['id']}
            _require(len(trial['turns']) < MAX_TURNS, 'trial_limit')
            self._cancel(trial, 'superseded')
            identifier = secrets.token_hex(16)
            record = {'id': identifier, 'actor': trial['actor'], 'encounter': trial['encounter'],
                      'user': text.strip(), 'line': '', 'delivery': 'pending',
                      'performed_line': None, 'speech_match': None,
                      'speech_backend': self.speech_backend, 'realtime_model': self.realtime_model,
                      'author_effort': self.author_effort, 'transcription_model': self.transcription_model,
                      'realtime_effort': self.realtime_effort,
                      'memory_status': 'pending', 'metrics': {'stt_delay_ms': stt_delay},
                      'created_at': time.time()}
            trial['turns'].append(record)
            trial['requests'][request_key] = {'id': identifier, 'digest': digest}
            trial['active_job'] = identifier
            # Persist the received transcript before any paid generation or callbacks.
            self._save(trial)
            job = {'id': identifier, 'trial': trial['id'], 'session': session,
                   'cancel': threading.Event(), 'start': time.monotonic(), 'result': None,
                   'line_emitted': False,
                   'late_delivery_allowed': False}
            self.jobs[identifier] = job
            self._emit(session, 'user', turn=identifier, text=text.strip())
            self._emit(session, 'thinking', turn=identifier)
            if not self.slots.acquire(blocking=False):
                self._fail(job, CompareError('generation_busy'))
                return {'turn': identifier}
            snapshot = copy.deepcopy(trial)
            threading.Thread(target=self._generate, args=(snapshot, job), daemon=True).start()
            return {'turn': identifier}

    def _payload(self, trial, job):
        history, notices = [], []
        for turn in trial['turns']:
            if turn['actor'] != trial['actor'] or turn['id'] == job['id']:
                continue
            history.append({'id': 'u_' + turn['id'], 'role': 'user', 'content': turn['user']})
            if turn['delivery'] == 'completed':
                history.append({'id': 'a_' + turn['id'], 'role': 'assistant', 'content': _completed_text(turn)})
            elif turn['delivery'] != 'pending':
                notices.append({'after_user_id': 'u_' + turn['id'], 'delivery': turn['delivery']})
        current = self._record(trial, job['id'])
        return {'profile': {**trial['profile'], 'nickname': ''}, 'actors': trial['actors'],
                'author_notes': trial['author_notes'], 'active_actor': trial['actor'],
                'history': history, 'delivery_notices': notices,
                'user_turn': {'id': 'u_' + job['id'], 'text': current['user']},
                'assistant_event_id': 'a_' + job['id'], 'author_canon': self.canon,
                'encounter': trial['encounter']}

    def _on_line(self, job, line):
        _require(isinstance(line, str) and 0 < len(line.strip()) <= 900, 'invalid_authored_line')
        with self.lock:
            if not self._alive(job):
                return
            _require(not job['line_emitted'], 'duplicate_authored_line')
            trial = copy.deepcopy(self.trials[job['trial']])
            record = self._record(trial, job['id'])
            record['line'] = line
            record['metrics']['line_ready_ms'] = round((time.monotonic() - job['start']) * 1000)
            self._save(trial)
            job['line_emitted'] = True
            self._emit(job['session'], 'line', turn=job['id'], text=line, actor=record['actor'])

    def _generate(self, trial, job):
        try:
            payload = self._payload(trial, job)
            job['evidence'] = {e['id'] for e in payload['history']} | {
                payload['user_turn']['id'], payload['assistant_event_id']}
            result = self.provider.author_stream(VOICE_INSTRUCTIONS, payload, AUTHOR_SCHEMA,
                                                  lambda line: self._on_line(job, line), job['cancel'])
            with self.lock:
                if not self._alive(job):
                    return
                current = copy.deepcopy(self.trials[job['trial']])
                record = self._record(current, job['id'])
                _require(result['data']['line'] == record['line'] and job['line_emitted'], 'authored_line_mismatch')
                # Validate ALL edits before accepting any. No partial memory writes.
                self._validate_edits(current, job, result['data'])
                job['result'] = result['data']
                record['metrics']['author_complete_ms'] = round((time.monotonic() - job['start']) * 1000)
                record['metrics']['author_first_text_ms'] = _metric(result.get('first_text_ms'))
                record['metrics']['usage'] = result.get('usage', {})
                self._commit_if_delivered(current, job)
                self._save(current)
                self._emit(job['session'], 'metrics', turn=job['id'], timings=record['metrics'])
        except Exception as error:
            with self.lock:
                self._fail(job, error)
        finally:
            self.slots.release()

    def _validate_edits(self, trial, job, result):
        actor = self._record(trial, job['id'])['actor']
        updated = apply_patch(trial['actors'][actor], result['character_patch'], job['evidence'])
        notes = _merge(trial['author_notes'], result['author_notes'],
                       result['delete_author_note_ids'], job['evidence'], True)
        return actor, updated, notes

    def _commit_if_delivered(self, trial, job):
        record = self._record(trial, job['id'])
        if job['result'] is None or record['delivery'] != 'completed':
            return
        if record['speech_match'] is not True:
            record['memory_status'] = 'not_committed_speech_mismatch'
            trial['active_job'] = None
            return
        if record['memory_status'] != 'pending':
            return
        actor, updated, notes = self._validate_edits(trial, job, job['result'])
        trial['actors'][actor], trial['author_notes'] = updated, notes
        record['memory_status'] = 'committed'
        record['metrics']['memory_committed_ms'] = round((time.monotonic() - job['start']) * 1000)
        trial['active_job'] = None

    def _fail(self, job, error):
        if not self._alive(job):
            return
        job['cancel'].set()
        trial = copy.deepcopy(self.trials[job['trial']])
        record = self._record(trial, job['id'])
        code = _code(error)
        record['error'] = code
        # Native speech can finish after the author's JSON tail fails. A receipt
        # remains a browser report about delivery, never permission to apply a
        # rejected proposal. Stop, interruption, scene change and supersession
        # close this window even though the provider's speech is outside Python.
        job['late_delivery_allowed'] = job['line_emitted'] and record['delivery'] == 'pending'
        if record['delivery'] == 'pending':
            record['delivery'] = 'failed'
        if record['memory_status'] != 'not_committed_speech_mismatch':
            record['memory_status'] = 'not_committed_error'
        trial['active_job'] = None
        self._save(trial)
        self._emit(job['session'], 'error', turn=job['id'], code=code)

    def ack(self, body):
        required = {'session', 'turn', 'status', 'first_audio_ms', 'playback_ms', 'end_to_audio_ms'}
        _require(required <= set(body) <= required | {'audio_gaps', 'spoken_text'})
        _require(body['status'] in ('completed', 'interrupted'))
        if 'spoken_text' in body:
            _require(isinstance(body['spoken_text'], str) and len(body['spoken_text']) <= 2000,
                     'invalid_spoken_text')
        metrics = {key: _metric(body[key]) for key in ('first_audio_ms', 'playback_ms', 'end_to_audio_ms')}
        if 'audio_gaps' in body:
            _require(type(body['audio_gaps']) is int and 0 <= body['audio_gaps'] <= 5000, 'invalid_metrics')
            metrics['audio_gaps'] = body['audio_gaps']
        with self.lock:
            session = self._session(body['session'], True)
            job = self.jobs.get(body['turn'])
            _require(job is not None and job['session'] is session, 'turn_unavailable')
            if not self._alive(job):
                current = self.trials.get(job['trial'])
                if (job['late_delivery_allowed'] and not session['closed'] and current
                        and current['turns'][-1]['id'] == job['id']
                        and current['actor'] == self._record(current, job['id'])['actor']
                        and current['encounter'] == self._record(current, job['id'])['encounter']):
                    trial = copy.deepcopy(current)
                    record = self._record(trial, job['id'])
                    if record['delivery'] == 'failed':
                        if body['status'] == 'completed':
                            self._completed_receipt(record, job, body)
                        else:
                            record['delivery'] = 'interrupted'
                        record['metrics'].update(metrics)
                        self._save(trial)
                    job['late_delivery_allowed'] = False
                    return {'speech_match': record['speech_match']} if body['status'] == 'completed' else {}
                return {}
            trial = copy.deepcopy(self.trials[job['trial']])
            record = self._record(trial, job['id'])
            if record['delivery'] != 'pending':
                return {}
            record['metrics'].update(metrics)
            if body['status'] == 'interrupted':
                self._cancel(trial)
            else:
                self._completed_receipt(record, job, body)
                self._commit_if_delivered(trial, job)
            self._save(trial)
            self._emit(session, 'metrics', turn=job['id'], timings=record['metrics'])
            return {'speech_match': record['speech_match']} if body['status'] == 'completed' else {}

    @staticmethod
    def _completed_receipt(record, job, body):
        _require(job['line_emitted'], 'authored_line_not_ready')
        text = body.get('spoken_text')
        _require(isinstance(text, str) and 0 < len(text.strip()) <= 2000, 'spoken_text_required')
        # The browser must wait for final transcript, completed response, and
        # output buffer stopped. These are client reports, not hardware proof
        # that a listener heard or understood anything. Preserve the authored
        # proposal so an early receipt cannot change subsequent JSON validation.
        record['performed_line'] = text
        record['speech_match'] = _speech_key(text) == _speech_key(record['line'])
        record['delivery'] = 'completed'
        if not record['speech_match']:
            record['memory_status'] = 'not_committed_speech_mismatch'

    def interrupt(self, body):
        _require(set(body) == {'session'})
        with self.lock:
            session = self._session(body['session'], True)
            if session['closed']:
                return {}  # A delayed old-tab interrupt cannot affect a new session.
            trial = copy.deepcopy(self._get(session['trial']))
            job = self.jobs.get(trial.get('active_job'))
            if job and job['session'] is not session:
                return {}
            if job and self._record(trial, job['id'])['delivery'] == 'completed':
                return {}  # Only private bookkeeping remains; speech cannot interrupt it.
            for previous in self.jobs.values():
                if previous['session'] is session:
                    previous['late_delivery_allowed'] = False
            self._cancel(trial)
            self._save(trial)
            return {}

    def _stop(self, session):
        if session['closed']:
            return
        for job in self.jobs.values():
            if job['session'] is session:
                job['late_delivery_allowed'] = False
        trial = self.trials.get(session['trial'])
        if trial:
            trial = copy.deepcopy(trial)
            job = self.jobs.get(trial.get('active_job'))
            # Already played lines may finish their private edits after Stop.
            if (job and job['session'] is session
                    and self._record(trial, job['id'])['delivery'] != 'completed'):
                self._cancel(trial, 'stopped')
                self._save(trial)
        session['closed'] = True
        session['events'] = []
        session['buffer_bytes'] = 0
        if session.get('timer'):
            session['timer'].cancel()
        self.changed.notify_all()

    def stop(self, body):
        _require(set(body) == {'session'})
        with self.lock:
            session = self.sessions.get(body['session'])
            if session:
                self._stop(session)
            return {}

    def encounter(self, body):
        _require(set(body) == {'trial', 'action'})
        with self.lock:
            trial = copy.deepcopy(self._get(body['trial']))
            _require(not self._active(trial), 'stop_voice_first')
            _require(any(t['actor'] == trial['actor'] and t['delivery'] == 'completed'
                         for t in trial['turns']), 'exchange_required')
            self._cancel(trial, 'scene_changed')
            if body['action'] == 'introduce':
                _require(trial['actor'] == 'wizard', 'introduction_unavailable')
                name = trial['profile']['nickname']
                text = ('Il Mago ha presentato il visitatore con il nome ' if trial['profile']['language'] == 'it'
                        else 'The Wizard introduced the visitor as ') + name + '.'
                for actor in trial['actors'].values():
                    actor['memories']['learned'].append({'id': 'introduction', 'text': text,
                        'evidence_ids': ['introduction'], 'source': 'explicit_introduction'})
                trial['actor'] = 'lumi'
            else:
                _require(body['action'] == 'return' and trial['actor'] == 'lumi', 'encounter_unavailable')
                trial['encounter'] += 1
            self._save(trial)
            return self._public(trial)

    def delete(self, body):
        _require(set(body) == {'trial'})
        with self.lock:
            trial = self._get(body['trial'])
            # Cancel before removing the file: no callback may recreate deleted data.
            for job in self.jobs.values():
                if job['trial'] == trial['id']:
                    job['cancel'].set()
            for session in self.sessions.values():
                if session['trial'] == trial['id']:
                    self._stop(session)
            (self.directory / (trial['id'] + '.json')).unlink(missing_ok=True)
            self.trials.pop(trial['id'])
            self.jobs = {k: j for k, j in self.jobs.items() if j['trial'] != trial['id']}
            return {}

    def close(self):
        with self.lock:
            for session in self.sessions.values():
                self._stop(session)
            for job in self.jobs.values():
                job['cancel'].set()
            self.closed = True
            self.changed.notify_all()
