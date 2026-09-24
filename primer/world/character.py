"""Versioned fictional characters for adult rehearsals, backed by the existing SQLite world.

Model-facing snapshots never contain the author-only explanation of the Wizard's origin.
JSON files are readable mirrors; SQLite is authoritative. This module makes no API calls.
"""
import copy
import json
import os
from pathlib import Path
import re
import tempfile
import threading
from world import WorldError
from profile import validate_nickname
from founding_cast import founding, FOUNDING_REVISION

KEY = 'character_experience'
ACTORS = ('wizard', 'lumi')
MAX_ITEMS = 40


def _text(value, maximum=800):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise WorldError('invalid_character_text')
    return value.strip()


def _nickname(value):
    try:
        return validate_nickname(value)
    except WorldError:
        raise WorldError('invalid_character_nickname') from None


def _founding(profile):
    """Only facts each character knows. Author secrets never belong in snapshots."""
    return founding(profile)


def _upgrade_founding(experience):
    """Upgrade authored material once, preserving all learned relationship state."""
    if experience.get('founding_revision', 1) >= FOUNDING_REVISION:
        return False
    authored = _founding(experience['binding'])
    for actor in ACTORS:
        target = experience['actors'][actor]
        target['soul'] = authored[actor]['soul']
        target['memories']['founding'] = authored[actor]['memories']['founding']
        target['mindset']['founding'] = authored[actor]['mindset']['founding']
    experience['founding_revision'] = FOUNDING_REVISION
    experience['version'] += 1
    return True


class Character:
    def __init__(self, app):
        self.app = app
        self._export_lock = threading.RLock()

    def ensure(self, profile):
        if not isinstance(profile, dict) or profile.get('mode') != 'adult_rehearsal' or type(profile.get('age')) is not int or not 7 <= profile['age'] <= 11:
            raise WorldError('character_rehearsal_required')
        if profile.get('gender') not in ('girl', 'boy', 'neutral') or profile.get('language') not in ('en', 'it'):
            raise WorldError('invalid_character_profile')
        binding = {key: profile[key] for key in ('mode', 'age', 'gender', 'language')}
        with self.app.world.transaction(self.app.ID) as state:
            existing = state.get(KEY)
            if existing:
                if existing['binding'] != binding:
                    raise WorldError('character_profile_locked')
                _upgrade_founding(existing)
            else:
                if (state.get('companion_notes') or state.get('companion_topics') or state.get('companion_meetings') or state.get('memories') or state.get('companion_profile', {}).get('nickname') or len(state.get('events', [])) > 3):
                    raise WorldError('fresh_profile_required')
                state[KEY] = dict(version=1, founding_revision=FOUNDING_REVISION, stage='wizard', binding=binding, actors=_founding(profile))
            return copy.deepcopy(state[KEY])

    def stage(self):
        with self.app.world.transaction(self.app.ID) as state:
            return state.get(KEY, {}).get('stage')

    def snapshot(self, actor):
        if actor not in ACTORS:
            raise WorldError('invalid_character_actor')
        with self.app.world.transaction(self.app.ID) as state:
            experience = state.get(KEY)
            if not experience:
                raise WorldError('character_required')
            result = copy.deepcopy(experience['actors'][actor])
            result.update(version=experience['version'], founding_revision=experience.get('founding_revision', 1), stage=experience['stage'], actor=actor)
            return result

    def introduce(self, nickname):
        """Trusted caller invokes only after explicit agreement to the introduction."""
        nickname = _nickname(nickname)
        with self.app.world.transaction(self.app.ID) as state:
            experience = state.get(KEY)
            if not experience:
                raise WorldError('character_required')
            if experience['stage'] != 'wizard':
                raise WorldError('already_introduced')
            experience['stage'] = 'lumi'
            for actor in ACTORS:
                experience['actors'][actor]['memories']['learned'].append({
                    'id': 'introduction', 'text': ('Il Mago ha presentato chi è venuto in visita con il nome ' if experience['binding']['language'] == 'it' else 'The Wizard introduced the visitor as ') + nickname + '.',
                    'evidence_ids': ['introduction'], 'source': 'explicit_introduction',
                })
            if state.get('companion_profile'):
                state['companion_profile']['nickname'] = nickname
            experience['version'] += 1
            return {'confirmed': True, 'stage': 'lumi', 'version': experience['version']}

    def apply_observation(self, actor, result, expected_version, evidence=None):
        """Apply bounded structured model proposals linked to trusted completed-turn evidence.

        evidence is supplied separately by the application, never trusted from model JSON.
        Linkage proves provenance only, not semantic entailment or child-safety of prose.
        The caller must discard observations crossing identity, consent or deletion boundaries.
        """
        if actor not in ACTORS:
            raise WorldError('invalid_character_actor')
        fields = {'memories', 'mindset', 'delete_memory_ids', 'delete_mindset_ids'}
        if not isinstance(result, dict) or set(result) != fields:
            raise WorldError('invalid_character_observation')
        if not isinstance(evidence, dict) or len(evidence) > 80 or any(not isinstance(k, str) or not isinstance(v, str) or not v.strip() or len(v) > 16000 for k, v in evidence.items()):
            raise WorldError('invalid_character_evidence')
        if type(expected_version) is not int:
            raise WorldError('invalid_character_version')
        for key in fields:
            if not isinstance(result[key], list) or len(result[key]) > MAX_ITEMS:
                raise WorldError('invalid_character_observation')
        def identifier(value):
            if not isinstance(value, str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}', value) or value == 'introduction':
                raise WorldError('invalid_character_id')
            return value
        validated = {}
        for key in ('memories', 'mindset'):
            entries = []
            for item in result[key]:
                wanted = {'id', 'text', 'evidence_ids'} | ({'confidence'} if key == 'mindset' else set())
                if not isinstance(item, dict) or set(item) != wanted:
                    raise WorldError('invalid_character_observation')
                identifier(item['id'])
                refs = item['evidence_ids']
                if not isinstance(refs, list) or not 1 <= len(refs) <= 8 or any(not isinstance(ref, str) or ref not in evidence for ref in refs):
                    raise WorldError('unsupported_character_evidence')
                if key == 'mindset' and item['confidence'] != 'tentative':
                    raise WorldError('character_inference_must_be_tentative')
                clean = copy.deepcopy(item)
                clean['text'] = _text(item['text'])
                clean['source'] = 'observer_interpretation' if key == 'mindset' else 'observer_summary'
                entries.append(clean)
            if len({entry['id'] for entry in entries}) != len(entries):
                raise WorldError('duplicate_character_id')
            validated[key] = entries
        for key in ('delete_memory_ids', 'delete_mindset_ids'):
            for item in result[key]:
                identifier(item)
        with self.app.world.transaction(self.app.ID) as state:
            experience = state.get(KEY)
            if not experience:
                raise WorldError('character_required')
            if experience['version'] != expected_version:
                raise WorldError('character_version_conflict')
            if actor == 'lumi' and experience['stage'] != 'lumi':
                raise WorldError('introduction_required')
            target = experience['actors'][actor]
            changed = False
            for key, bucket, deletions in (('memories', 'learned', 'delete_memory_ids'), ('mindset', 'current', 'delete_mindset_ids')):
                current = {item['id']: item for item in target[key][bucket] if item['id'] not in result[deletions]}
                current.update({item['id']: item for item in validated[key]})
                if len(current) > MAX_ITEMS:
                    raise WorldError('character_memory_full')
                replacement = list(current.values())
                changed = changed or replacement != target[key][bucket]
                target[key][bucket] = replacement
            if changed:
                experience['version'] += 1
            return {'confirmed': True, 'changed': changed, 'version': experience['version']}

    def forget(self):
        """Erase derived relationship state and invalidate every in-flight proposal."""
        with self.app.world.transaction(self.app.ID) as state:
            experience = state.get(KEY)
            if not experience:
                return {'confirmed': True}
            experience['actors'] = _founding(experience['binding'])
            experience['founding_revision'] = FOUNDING_REVISION
            experience['stage'] = 'wizard'
            experience['version'] += 1
            if state.get('companion_profile'):
                state['companion_profile']['nickname'] = ''
            return {'confirmed': True, 'stage': 'wizard', 'version': experience['version']}

    def export(self, directory):
        """Atomic per-file JSON mirrors. Read manifest version to detect interrupted export.

        Files are not live inputs and are not an encrypted store. The caller must export
        again after successful mutations, especially forget; database remains authoritative.
        """
        with self._export_lock:
            directory = Path(directory)
            directory.mkdir(parents=True, exist_ok=True)
            with self.app.world.transaction(self.app.ID) as state:
                experience = copy.deepcopy(state.get(KEY))
            if not experience:
                raise WorldError('character_required')
            paths = []
            payloads = [(f'{actor}-{part}.json', {'version': experience['version'], part: experience['actors'][actor][part]})
                        for actor in ACTORS for part in ('soul', 'memories', 'mindset')]
            payloads.append(('manifest.json', {'version': experience['version'], 'founding_revision': experience.get('founding_revision', 1), 'stage': experience['stage'], 'files': [name for name, _ in payloads]}))
            for name, payload in payloads:
                fd, temporary = tempfile.mkstemp(prefix='.character-', dir=directory)
                try:
                    with os.fdopen(fd, 'w', encoding='utf-8') as output:
                        json.dump(payload, output, ensure_ascii=False, indent=2)
                        output.write('\n')
                        output.flush()
                        os.fsync(output.fileno())
                    os.replace(temporary, directory / name)
                    paths.append(str(directory / name))
                finally:
                    if os.path.exists(temporary):
                        os.unlink(temporary)
            return paths
