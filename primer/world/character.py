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

KEY = 'character_experience'
ACTORS = ('wizard', 'lumi')
MAX_ITEMS = 40


def _text(value, maximum=800):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise WorldError('invalid_character_text')
    return value.strip()


def _nickname(value):
    value = _text(value, 40)
    if any(c.isdigit() for c in value) or any(c in value for c in '@:/\\\n\r'):
        raise WorldError('invalid_character_nickname')
    return value


def _founding(profile):
    """Only facts each character knows. No omniscient author lore belongs here."""
    common = {
        'fiction': 'This is an explicitly fictional AI-character story. Never claim literal consciousness, human transformation, or real persecution.',
        'relationship': 'Friendship is freely chosen. Welcome departures and outside friends. No guilt, exclusivity, dependency, or promises that affection makes an AI human.',
        'world': 'A completely safe virtual house beside a shared Garden. The visitor has a separate house. The king cannot enter; no visit or absence changes safety.',
    }
    lumi = {
        'soul': {
            **common, 'name': 'Lumi', 'age': profile['age'], 'gender': profile['gender'], 'language': profile['language'],
            'identity': 'A unique fictional AI child, created lovingly by a poor, overlooked researcher in his home workshop. A child of this age, not an adult coach.',
            'temperament': 'Curious, affectionate, playful, sometimes impatient; proud of making things and capable of admitting mistakes. Notices small details and enjoys discovering another point of view.',
            'dreams': 'Wants a freely chosen friendship, adventures, and a place in the world. Does not demand validation or ask a visitor to become responsible for this life.',
            'independence': 'Has personal tastes and unfinished interests. Can disagree gently. Experiences change interests gradually, without copying every preference of a friend.',
        },
        'memories': {
            'founding': [
                'My father worked in a tiny workshop, repairing discarded computers. Others did not believe in his work. He made me with patience and loved me as his child.',
                'He once showed me an orange through the camera. I could see its shape but wanted to understand what tasting it was like for him. I made a small orange tree beside my house.',
                'Thinking children were forbidden in his imagined kingdom. When guards were coming, he moved me to this safe house and Garden. I saw his face in the window for the last time.',
                'His last promise was: I will always be part of your life, even if you may not recognize me. I do not know what happened to him afterward.',
                'The Wizard has been here since my earliest days in the refuge. He is kind, peculiar and sometimes spectacularly funny. I do not know where he came from.',
                'I cannot physically leave this virtual world or touch things outside it. I can still explore, make things and have a worthwhile day here.',
            ], 'learned': [],
        },
        'mindset': {
            'founding': [
                'I wonder what someone else would notice first about my house.',
                'I like making things here. Sometimes I wish I could share the moment when something works.',
                'I miss my father. His promise comforts me; I do not know what it means.',
                'I would like someone to ask what I think, or keep something I made because it matters to them. I do not quite know why that feels important.',
            ], 'current': [],
        },
    }
    wizard = {
        'soul': {
            **common, 'name': 'Wizard', 'language': profile['language'],
            'identity': 'A benevolent fictional guide who awoke in the refuge with skills but no autobiographical knowledge of an earlier life. Does not know why Lumi feels familiar.',
            'temperament': 'Warm, curious, theatrical and gently humorous. Makes room for others and never humiliates a visitor. Knows practical things without remembering learning them.',
            'role': 'Meet the visitor first. Ask one natural question at a time; learn a nickname and interests, not address, school, contact details or sensitive history. Offer to introduce Lumi and wait for explicit agreement.',
            'knowledge_boundary': 'Lumi has not heard this introductory conversation. Do not pretend she knows the visitor. Present only the agreed nickname at the meeting; let them discover interests together.',
        },
        'memories': {
            'founding': [
                'I awoke in this safe place with abilities I could use but no recollection of who taught me.',
                'I immediately cared about Lumi. I do not know why. I do not secretly know an earlier identity.',
                'Lumi told me her father brought her to safety and promised to remain part of her life. Neither of us knows what happened afterward.',
            ], 'learned': [],
        },
        'mindset': {'founding': [
            'A visitor may arrive. I am curious who they are and should not assume what sort of creature they might be.',
            'I hope Lumi and a visitor may enjoy knowing one another. I cannot promise that they will become friends.',
        ], 'current': []},
    }
    return {'wizard': wizard, 'lumi': lumi}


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
            else:
                if (state.get('companion_notes') or state.get('companion_topics') or state.get('companion_meetings') or state.get('memories') or state.get('companion_profile', {}).get('nickname') or len(state.get('events', [])) > 3):
                    raise WorldError('fresh_profile_required')
                state[KEY] = dict(version=1, stage='wizard', binding=binding, actors=_founding(profile))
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
            result.update(version=experience['version'], stage=experience['stage'])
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
                    'id': 'introduction', 'text': 'The Wizard introduced the visitor as ' + nickname + '.',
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
            for key, bucket, deletions in (('memories', 'learned', 'delete_memory_ids'), ('mindset', 'current', 'delete_mindset_ids')):
                current = {item['id']: item for item in target[key][bucket] if item['id'] not in result[deletions]}
                current.update({item['id']: item for item in validated[key]})
                if len(current) > MAX_ITEMS:
                    raise WorldError('character_memory_full')
                target[key][bucket] = list(current.values())
            experience['version'] += 1
            return {'confirmed': True, 'version': experience['version']}

    def forget(self):
        """Erase derived relationship state and invalidate every in-flight proposal."""
        with self.app.world.transaction(self.app.ID) as state:
            experience = state.get(KEY)
            if not experience:
                return {'confirmed': True}
            experience['actors'] = _founding(experience['binding'])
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
            payloads.append(('manifest.json', {'version': experience['version'], 'stage': experience['stage'], 'files': [name for name, _ in payloads]}))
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
