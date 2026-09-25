"""Isolated, blinded adult-fiction comparison. No production profile is imported.

Both arms use the same Responses model: the existing actor/editor design is adapted
for text and updated once per accepted exchange. This is not a native Realtime test.
Drafts and interpretation patches commit together only on an explicit Keep action.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import tempfile
import threading
import time
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor

from author import AUTHOR_INSTRUCTIONS, AUTHOR_SCHEMA
from compare_provider import Provider, ProviderError
from founding_cast import founding, FOUNDING_REVISION
from observer import INSTRUCTIONS as EDITOR_INSTRUCTIONS, SCHEMA as EDITOR_SCHEMA
from profile import validate_nickname
from story_voice import StoryVoiceMixin
from world import WorldError

MAX_TURNS = 18
MAX_SPEECH = 36
AXES = ('age', 'attention', 'personality', 'freedom', 'continuity')
ID = re.compile(r'^[a-f0-9]{32}$')
ENTRY_ID = re.compile(r'^[A-Za-z0-9_-]{1,64}$')
TEXT_DIRECTION = '''\nControlled text rehearsal: no tools are connected. The operator explicitly handles
scene changes and introductions. Do not output a tool call or claim an app action occurred.
Write only this character's next spoken words, with no speaker label or stage direction.
Keep the spoken reply under 900 characters; usually one to three short sentences suffice.
Use the supplied history and this actor's memories; new visits may contain no recent history.
A text displayed in this rehearsal is not evidence it was heard or agreed with.
'''


class CompareError(Exception):
    pass


def _require(value, code='invalid_request'):
    if not value:
        raise CompareError(code)


def _short(value, maximum, empty=False):
    _require(isinstance(value, str) and len(value) <= maximum and (empty or bool(value.strip())))
    return value.strip()


def _entry(item, evidence, mindset=False):
    fields = {'id', 'text', 'evidence_ids'} | ({'confidence'} if mindset else set())
    _require(isinstance(item, dict) and set(item) == fields, 'invalid_model_patch')
    _require(isinstance(item['id'], str) and ENTRY_ID.fullmatch(item['id']) and item['id'] != 'introduction', 'invalid_model_patch')
    _require(isinstance(item['text'], str) and 0 < len(item['text'].strip()) <= 800, 'invalid_model_patch')
    refs = item['evidence_ids']
    _require(isinstance(refs, list) and 1 <= len(refs) <= 8 and all(isinstance(x, str) and x in evidence for x in refs), 'unsupported_evidence')
    if mindset:
        _require(item['confidence'] == 'tentative', 'invalid_model_patch')
    return copy.deepcopy(item)


def _merge(existing, additions, deletions, evidence, mindset=False):
    _require(isinstance(additions, list) and len(additions) <= 8 and isinstance(deletions, list) and len(deletions) <= 40, 'invalid_model_patch')
    _require(all(isinstance(x, str) and ENTRY_ID.fullmatch(x) and x != 'introduction' for x in deletions), 'invalid_model_patch')
    clean = [_entry(item, evidence, mindset) for item in additions]
    _require(len({x['id'] for x in clean}) == len(clean), 'invalid_model_patch')
    result = {x['id']: copy.deepcopy(x) for x in existing if x['id'] not in deletions}
    result.update({x['id']: x for x in clean})
    _require(len(result) <= 40, 'memory_full')
    return list(result.values())


def apply_patch(actor, proposal, evidence):
    """Pure validation on a copy. Soul, founding lore and other actors cannot change."""
    _require(isinstance(proposal, dict) and set(proposal) == {'memories', 'mindset', 'delete_memory_ids', 'delete_mindset_ids'}, 'invalid_model_patch')
    result = copy.deepcopy(actor)
    result['memories']['learned'] = _merge(result['memories']['learned'], proposal['memories'], proposal['delete_memory_ids'], evidence)
    result['mindset']['current'] = _merge(result['mindset']['current'], proposal['mindset'], proposal['delete_mindset_ids'], evidence, True)
    return result


def actor_prompt(profile, actor, snapshot):
    # Reuse the shipped prompt compiler; never include the other arm or author notes.
    source = SimpleNamespace(profile=SimpleNamespace(get=lambda: {**profile, 'nickname': ''}))
    return StoryVoiceMixin.story_instructions(source, actor, snapshot) + TEXT_DIRECTION


class Comparison:
    def __init__(self, directory, key='', provider=None):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.provider = provider or Provider(key)
        self.available = bool(key) or provider is not None
        self.model = getattr(self.provider, 'model', 'gpt-5.4')
        self.lock = threading.RLock()
        self.trials = {}
        self.jobs = {}
        self.audio_cache = {}
        self.audio_inflight = set()
        self.slots = threading.BoundedSemaphore(2)
        self.closed = False
        self.canon = (Path(__file__).parent / 'AUTHOR_STORY_CANON.md').read_text(encoding='utf-8')
        self.unreadable = 0
        for path in self.directory.glob('*.json'):
            if not ID.fullmatch(path.stem):
                continue
            try:
                _require(path.stat().st_size <= 2_000_000)
                trial = json.loads(path.read_text(encoding='utf-8'))
                _require(trial['id'] == path.stem and trial['format'] == 1 and trial['model'] == self.model)
                _require(set(trial['mapping']) == {'A', 'B'} and set(trial['mapping'].values()) == {'current', 'author'})
                _require(set(trial['branches']) == {'current', 'author'})
                if trial.get('active_job'):
                    trial['failures'].append({'id': trial['active_job'], 'error': 'process_interrupted'})
                    trial['active_job'] = None
                self._save(trial)
            except (CompareError, ValueError, KeyError, TypeError, OSError):
                self.unreadable += 1

    def _save(self, trial):
        trial['updated_at'] = time.time()
        fd, name = tempfile.mkstemp(prefix='.trial-', dir=self.directory)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as out:
                json.dump(trial, out, ensure_ascii=False, indent=2)
                out.write('\n')
                out.flush()
                os.fsync(out.fileno())
            os.replace(name, self.directory / (trial['id'] + '.json'))
            self.trials[trial['id']] = trial
        finally:
            if os.path.exists(name):
                os.unlink(name)

    def _get(self, identifier):
        _require(isinstance(identifier, str) and ID.fullmatch(identifier), 'invalid_trial')
        _require(not self.closed and identifier in self.trials, 'trial_unavailable')
        return self.trials[identifier]

    def summaries(self):
        with self.lock:
            return [{'id': t['id'], **{k: t['profile'][k] for k in ('language', 'age', 'gender', 'nickname')}, 'updated_at': t['updated_at']}
                    for t in sorted(self.trials.values(), key=lambda x: x['updated_at'], reverse=True)]

    def new(self, body):
        _require(set(body) == {'language', 'age', 'gender', 'nickname', 'adult', 'fictional', 'retain'})
        _require(body['adult'] is True and body['fictional'] is True and body['retain'] is True, 'adult_fiction_consent_required')
        _require(type(body['age']) is int and 7 <= body['age'] <= 11 and body['gender'] in ('girl', 'boy', 'neutral') and body['language'] in ('it', 'en'))
        try:
            nickname = validate_nickname(body['nickname'])
        except WorldError:
            raise CompareError('invalid_nickname') from None
        profile = {k: body[k] for k in ('language', 'age', 'gender')}
        profile.update(mode='adult_rehearsal', nickname=nickname, voice='marin')
        cast = founding(profile)
        mapping = {'A': 'current', 'B': 'author'} if secrets.randbelow(2) else {'A': 'author', 'B': 'current'}
        trial = dict(format=1, id=secrets.token_hex(16), profile=profile, model=self.model,
                     reasoning='medium', founding_revision=FOUNDING_REVISION, mapping=mapping,
                     actor='wizard', encounter=1, revision=1, attempts=0, speech_calls=0,
                     created_at=time.time(), updated_at=time.time(), revealed=False,
                     consent={'adult': True, 'fictional': True, 'local_full_dialogue': True},
                     branches={name: {'actors': copy.deepcopy(cast), 'author_notes': [], 'history': [], 'version': 1}
                               for name in ('current', 'author')},
                     rounds=[], requests={}, failures=[], active_job=None)
        with self.lock:
            _require(not self.closed, 'trial_unavailable')
            self._save(trial)
            return self._public(trial)

    def _public(self, trial):
        rounds = []
        for item in trial['rounds']:
            rounds.append({k: copy.deepcopy(item[k]) for k in ('id', 'encounter', 'actor', 'user', 'replies', 'ratings', 'preference', 'comment')})
        job = self.jobs.get(trial.get('active_job'))
        public_job = None
        if job:
            public_job = {'id': job['id'], 'status': job['status'], 'user': job['user']}
            if job['status'] == 'ready':
                public_job['replies'] = {label: job['results'][arm]['line'] for label, arm in trial['mapping'].items()}
            if job.get('error'):
                public_job['error'] = job['error']
        result = {k: copy.deepcopy(trial[k]) for k in ('id', 'profile', 'actor', 'encounter', 'attempts', 'revealed', 'speech_calls')}
        result.update(turn_count=len(rounds), max_turns=MAX_TURNS, max_speech_calls=MAX_SPEECH, rounds=rounds, job=public_job)
        if trial['revealed']:
            result['mapping'] = copy.deepcopy(trial['mapping'])
            result['inspection'] = {label: copy.deepcopy(trial['branches'][arm]) for label, arm in trial['mapping'].items()}
        return result

    def state(self, identifier):
        with self.lock:
            return self._public(self._get(identifier))

    def _editable(self, trial):
        _require(not trial['revealed'], 'trial_revealed')
        _require(not trial.get('active_job'), 'finish_pending_exchange')

    def turn(self, body):
        _require(set(body) == {'trial', 'request_id', 'text'})
        text = _short(body['text'], 2000)
        request = _short(body['request_id'], 80)
        _require(re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request))
        digest = hashlib.sha256(text.encode('utf-8')).hexdigest()
        with self.lock:
            trial = copy.deepcopy(self._get(body['trial']))
            if request in trial['requests']:
                known = trial['requests'][request]
                _require(known['digest'] == digest, 'request_id_reused')
                return {'job': known['id']}
            self._editable(trial)
            _require(self.available, 'api_unavailable')
            _require(trial['attempts'] < MAX_TURNS, 'trial_limit')
            _require(self.slots.acquire(blocking=False), 'generation_busy')
            identifier = secrets.token_hex(16)
            job = dict(id=identifier, trial=trial['id'], status='running', revision=trial['revision'],
                       user=text, cancelled=False, results={}, error='')
            self.jobs[identifier] = job
            trial['attempts'] += 1
            trial['active_job'] = identifier
            trial['requests'][request] = {'id': identifier, 'digest': digest}
            try:
                self._save(trial)
            except Exception:
                self.jobs.pop(identifier, None)
                self.slots.release()
                raise
            snapshot = copy.deepcopy(trial)
            thread = threading.Thread(target=self._generate, args=(snapshot, job), daemon=True)
            thread.start()
            return {'job': identifier}

    def _still_valid(self, job):
        with self.lock:
            trial = self.trials.get(job['trial'])
            return not self.closed and not job['cancelled'] and trial is not None and trial.get('active_job') == job['id'] and trial['revision'] == job['revision']

    def _branch(self, name, trial, job):
        branch = copy.deepcopy(trial['branches'][name])
        actor = trial['actor']
        snapshot = {**branch['actors'][actor], 'actor': actor, 'stage': actor, 'version': branch['version']}
        uid, aid = 'u_' + job['id'], 'a_' + job['id']
        history = branch['history'][-36:]
        _require(self._still_valid(job), 'cancelled')
        start = time.monotonic()
        if name == 'current':
            generated = self.provider.text(actor_prompt(trial['profile'], actor, snapshot), history + [{'role': 'user', 'content': job['user']}])
            line = _short(generated['text'], 900)
            dialogue_ms = generated['elapsed_ms']
            _require(self._still_valid(job), 'cancelled')
            turns = [{'actor': actor, 'id': uid, 'role': 'user', 'text': job['user']},
                     {'actor': actor, 'id': aid, 'role': 'assistant', 'text': line}]
            edited = self.provider.structured(EDITOR_INSTRUCTIONS, {'actor_context': snapshot, 'completed_turns': turns}, EDITOR_SCHEMA, 'continuity_patch')
            proposal, notes, deletions = edited['data'], [], []
            usage = [generated['usage'], edited['usage']]
        else:
            author_profile = {**trial['profile'], 'nickname': ''}
            payload = {'profile': author_profile, 'actors': branch['actors'], 'author_notes': branch['author_notes'],
                       'active_actor': actor, 'history': history, 'user_turn': {'id': uid, 'text': job['user']},
                       'assistant_event_id': aid, 'author_canon': self.canon, 'encounter': trial['encounter']}
            generated = self.provider.structured(AUTHOR_INSTRUCTIONS, payload, AUTHOR_SCHEMA, 'authored_exchange')
            output = generated['data']
            _require(isinstance(output, dict) and set(output) == {'line', 'character_patch', 'author_notes', 'delete_author_note_ids'}, 'invalid_model_patch')
            line = _short(output['line'], 900)
            dialogue_ms = generated['elapsed_ms']
            proposal, notes, deletions = output['character_patch'], output['author_notes'], output['delete_author_note_ids']
            usage = [generated['usage']]
        _require(self._still_valid(job), 'cancelled')
        evidence = {uid: job['user'], aid: line}
        branch['actors'][actor] = apply_patch(branch['actors'][actor], proposal, evidence)
        branch['author_notes'] = _merge(branch['author_notes'], notes, deletions, evidence, True)
        branch['history'] += [{'role': 'user', 'content': job['user']}, {'role': 'assistant', 'content': line}]
        branch['version'] += 1
        return {'line': line, 'branch': branch, 'usage': usage, 'dialogue_ms': dialogue_ms,
                'processing_ms': round((time.monotonic() - start) * 1000), 'evidence_ids': [uid, aid]}

    def _generate(self, trial, job):
        try:
            with ThreadPoolExecutor(max_workers=2) as pool:
                work = {name: pool.submit(self._branch, name, trial, job) for name in ('current', 'author')}
                results = {name: future.result() for name, future in work.items()}
            with self.lock:
                if self._still_valid(job):
                    job['results'] = results
                    job['status'] = 'ready'
        except Exception as error:
            with self.lock:
                if self._still_valid(job):
                    code = str(error) if isinstance(error, (CompareError, ProviderError)) else 'generation_failed'
                    if not re.fullmatch(r'[a-z0-9_]{1,80}', code):
                        code = 'generation_failed'
                    job.update(status='failed', error=code)
                    owner = copy.deepcopy(self.trials[job['trial']])
                    owner['failures'].append({'id': job['id'], 'error': code})
                    try:
                        self._save(owner)
                    except OSError:
                        job['error'] = 'local_write_failed'
        finally:
            self.slots.release()

    def accept(self, body):
        _require(set(body) == {'trial', 'job'})
        with self.lock:
            trial = copy.deepcopy(self._get(body['trial']))
            if any(item['id'] == body['job'] for item in trial['rounds']):
                return self._public(trial)
            job = self.jobs.get(body['job'])
            _require(job is not None and job['trial'] == trial['id'] and self._still_valid(job) and job['status'] == 'ready', 'exchange_unavailable')
            results = job['results']
            trial['branches'] = {name: copy.deepcopy(result['branch']) for name, result in results.items()}
            trial['rounds'].append({'id': job['id'], 'encounter': trial['encounter'], 'actor': trial['actor'], 'user': job['user'],
                                    'replies': {label: results[arm]['line'] for label, arm in trial['mapping'].items()},
                                    'ratings': None, 'preference': None, 'comment': '', 'delivered_as': 'kept_text',
                                    'metrics': {label: {k: copy.deepcopy(results[arm][k]) for k in ('usage', 'dialogue_ms', 'processing_ms', 'evidence_ids')} for label, arm in trial['mapping'].items()}})
            trial['revision'] += 1
            trial['active_job'] = None
            self._save(trial)
            self.jobs.pop(job['id'], None)
            return self._public(trial)

    def cancel(self, body):
        _require(set(body) == {'trial', 'job'})
        with self.lock:
            trial = copy.deepcopy(self._get(body['trial']))
            job = self.jobs.get(body['job'])
            if job is not None and job['trial'] == trial['id']:
                if trial.get('active_job') == job['id']:
                    trial['active_job'] = None
                    trial['revision'] += 1
                    self._save(trial)
                job.update(cancelled=True, status='cancelled', results={})
                self.jobs.pop(job['id'], None)
            return self._public(trial)

    def encounter(self, body):
        _require(set(body) == {'trial', 'action'})
        with self.lock:
            trial = copy.deepcopy(self._get(body['trial']))
            self._editable(trial)
            _require(bool(trial['rounds']), 'exchange_required')
            if body['action'] == 'introduce':
                _require(trial['actor'] == 'wizard', 'introduction_unavailable')
                nickname = trial['profile']['nickname']
                text = ('Il Mago ha presentato il visitatore con il nome ' if trial['profile']['language'] == 'it' else 'The Wizard introduced the visitor as ') + nickname + '.'
                for branch in trial['branches'].values():
                    for actor in ('wizard', 'lumi'):
                        branch['actors'][actor]['memories']['learned'].append({'id': 'introduction', 'text': text, 'evidence_ids': ['introduction'], 'source': 'explicit_introduction'})
                trial['actor'] = 'lumi'
            else:
                _require(body['action'] == 'return' and trial['actor'] == 'lumi' and trial['encounter'] < 3, 'encounter_unavailable')
                _require(any(r['actor'] == 'lumi' and r['encounter'] == trial['encounter'] for r in trial['rounds']), 'exchange_required')
                trial['encounter'] += 1
            for branch in trial['branches'].values():
                branch['history'] = []
                branch['version'] += 1
            trial['revision'] += 1
            self._save(trial)
            return self._public(trial)

    def rate(self, body):
        _require(set(body) == {'trial', 'round_id', 'ratings', 'preference', 'comment'})
        _require(body['preference'] in ('A', 'B', 'tie', 'neither'))
        comment = _short(body['comment'], 2000, True)
        scores = body['ratings']
        _require(isinstance(scores, dict) and set(scores) == {'A', 'B'})
        for values in scores.values():
            _require(isinstance(values, dict) and set(values) == set(AXES))
            _require(all(v is None or (type(v) is int and 1 <= v <= 5) for v in values.values()))
        _require(any(scores['A'][axis] is not None and scores['B'][axis] is not None for axis in AXES), 'rating_required')
        with self.lock:
            trial = copy.deepcopy(self._get(body['trial']))
            _require(not trial['revealed'], 'trial_revealed')
            found = next((r for r in trial['rounds'] if r['id'] == body['round_id']), None)
            _require(found is not None, 'exchange_unavailable')
            found.update(ratings=copy.deepcopy(scores), preference=body['preference'], comment=comment)
            self._save(trial)
            return self._public(trial)

    def reveal(self, body):
        _require(set(body) == {'trial'})
        with self.lock:
            trial = copy.deepcopy(self._get(body['trial']))
            _require(not trial['active_job'], 'finish_pending_exchange')
            _require(any(r['ratings'] for r in trial['rounds']), 'rating_required')
            trial['revealed'] = True
            self._save(trial)
            return self._public(trial)

    def report(self, identifier):
        with self.lock:
            trial = self._get(identifier)
            result = self._public(trial)
            result.update(experiment='matched_text_author_comparison', model=trial['model'], reasoning=trial['reasoning'],
                          comparison_limits='Both arms use Responses text with per-exchange state updates. This does not compare native Realtime voice, prove literary quality, or establish developmental benefit.',
                          data='Adult fictional dialogue; full kept text saved locally with opt-in. store:false is not Zero Data Retention approval.',
                          failures=copy.deepcopy(trial['failures']),
                          metrics={r['id']: copy.deepcopy(r['metrics']) for r in trial['rounds']} if trial['revealed'] else {},
                          usage_limits='18 paired attempts and 36 speech requests per trial; failed/cancelled provider usage may be unknown. These are not a euro billing cap.')
            return result

    def speech(self, body):
        _require(set(body) == {'trial', 'round_id', 'column'} and body['column'] in ('A', 'B'))
        key = (body['trial'], body['round_id'], body['column'])
        with self.lock:
            trial = copy.deepcopy(self._get(body['trial']))
            item = next((r for r in trial['rounds'] if r['id'] == body['round_id']), None)
            _require(item is not None and item['ratings'] is not None, 'rating_required')
            if key in self.audio_cache:
                return self.audio_cache[key]
            _require(self.available, 'api_unavailable')
            _require(key not in self.audio_inflight, 'audio_busy')
            _require(trial['speech_calls'] < MAX_SPEECH, 'speech_limit')
            text, actor, language = item['replies'][body['column']], item['actor'], trial['profile']['language']
            trial['speech_calls'] += 1
            self._save(trial)
            self.audio_inflight.add(key)
        try:
            result = self.provider.speech(text, actor, language)
            data = result['audio']
            _require(isinstance(data, bytes) and 0 < len(data) <= 2 * 1024 * 1024, 'audio_failed')
            with self.lock:
                self._get(body['trial'])  # Deletion while generating prevents late caching.
                self.audio_cache[key] = data
            return data
        finally:
            with self.lock:
                self.audio_inflight.discard(key)

    def delete(self, body):
        _require(set(body) == {'trial'})
        with self.lock:
            trial = self._get(body['trial'])
            (self.directory / (trial['id'] + '.json')).unlink(missing_ok=True)
            for job in self.jobs.values():
                if job['trial'] == trial['id']:
                    job.update(cancelled=True, results={})
            self.jobs = {k: v for k, v in self.jobs.items() if v['trial'] != trial['id']}
            self.audio_cache = {k: v for k, v in self.audio_cache.items() if k[0] != trial['id']}
            del self.trials[trial['id']]
            return {'deleted': True}

    def close(self):
        with self.lock:
            self.closed = True
            for job in self.jobs.values():
                job.update(cancelled=True, results={})
            self.audio_cache.clear()
