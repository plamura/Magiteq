"""Synthetic character persistence and knowledge-boundary checks; no model calls."""
import json
from pathlib import Path
import tempfile
import unittest
import threading
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
import os
from character import Character
from world import World, WorldError


class App:
    ID = "character-test"

    def __init__(self, path):
        self.world = World(path / "test.sqlite")
        try:
            self.world.create(self.ID)
        except WorldError as error:
            if str(error) != "world_exists":
                raise

    def run(self, actor, action, **args):
        token = self.world.start_session(self.ID, actor)
        return self.world.command(self.ID, token, "fixture", 0, action, **args)


class CharacterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)
        self.app = App(self.path)
        self.character = Character(self.app)
        self.profile = dict(mode='adult_rehearsal', age=9, gender='girl', language='it', voice='marin', nickname='')

    def tearDown(self):
        self.app.world.close()
        self.tmp.cleanup()

    def initialize(self):
        return self.character.ensure(self.profile)

    def proposal(self, text='The visitor enjoys imaginary kites.'):
        return dict(memories=[dict(id='interest', text=text, evidence_ids=['turn1'])],
                    mindset=[dict(id='curiosity', text='Perhaps we could draw a kite together.', evidence_ids=['turn1'], confidence='tentative')],
                    delete_memory_ids=[], delete_mindset_ids=[])

    def test_only_adult_rehearsal_child_age_and_empty_database(self):
        for changed in ({'mode': 'supervised_teen_it'}, {'age': 15}, {'age': True}):
            with self.assertRaisesRegex(WorldError, 'character_rehearsal_required'):
                self.character.ensure({**self.profile, **changed})
        self.app.run('child', 'remember', text='Synthetic legacy person')
        with self.assertRaisesRegex(WorldError, 'fresh_profile_required'):
            self.initialize()

    def test_idempotent_initialization_binding_locked(self):
        state = self.initialize()
        self.assertEqual(self.initialize(), state)
        with self.assertRaisesRegex(WorldError, 'character_profile_locked'):
            self.character.ensure({**self.profile, 'age': 10})

    def test_wizard_intro_private_and_author_secret_absent(self):
        self.initialize()
        self.character.apply_observation('wizard', self.proposal(), 1, evidence={'turn1': 'I like imaginary kites.'})
        lumi = json.dumps(self.character.snapshot('lumi'))
        self.assertNotIn('kites', lumi)
        for actor in ('wizard', 'lumi'):
            text = json.dumps(self.character.snapshot(actor)).lower()
            for secret in ('uploaded his soul', 'memories remain in the laboratory', 'wizard is the father'):
                self.assertNotIn(secret, text)
        with self.assertRaisesRegex(WorldError, 'introduction_required'):
            self.character.apply_observation('lumi', self.proposal(), 2, evidence={'turn1': 'Kites'})
        self.character.introduce('Robin')
        lumi = json.dumps(self.character.snapshot('lumi'))
        self.assertIn('Robin', lumi)
        self.assertNotIn('kites', lumi)
        self.assertEqual(self.character.stage(), 'lumi')

    def test_persistence_separate_files_and_database_isolation(self):
        self.initialize()
        self.character.introduce('Robin')
        self.app.world.close()
        self.app = App(self.path)
        self.character = Character(self.app)
        self.assertIn('Robin', json.dumps(self.character.snapshot('lumi')))
        exported = self.character.export(self.path / 'characters')
        self.assertEqual(len(exported), 7)
        for path in exported:
            self.assertEqual(json.loads(Path(path).read_text())['version'], 2)
        with tempfile.TemporaryDirectory() as directory:
            other = App(Path(directory))
            try:
                self.assertIsNone(Character(other).stage())
            finally:
                other.world.close()

    def test_atomic_updates_stale_version_and_founding_immutable(self):
        self.initialize()
        self.character.introduce('Robin')
        before = self.character.snapshot('lumi')
        with self.assertRaisesRegex(WorldError, 'unsupported_character_evidence'):
            self.character.apply_observation('lumi', self.proposal(), 2, evidence={'other': 'Kites'})
        self.assertEqual(before, self.character.snapshot('lumi'))
        self.character.apply_observation('lumi', self.proposal(), 2, evidence={'turn1': 'I like imaginary kites.'})
        with self.assertRaisesRegex(WorldError, 'character_version_conflict'):
            self.character.apply_observation('lumi', self.proposal(), 2, evidence={'turn1': 'Kites'})
        after = self.character.snapshot('lumi')
        self.assertEqual(before['soul'], after['soul'])
        self.assertEqual(before['memories']['founding'], after['memories']['founding'])
        bad = self.proposal()
        bad['soul'] = {'identity': 'overwrite'}
        with self.assertRaisesRegex(WorldError, 'invalid_character_observation'):
            self.character.apply_observation('lumi', bad, 3, evidence={'turn1': 'Kites'})

    def test_forget_invalidates_inflight_clears_names_and_mirrors(self):
        self.initialize()
        self.character.introduce('Robin')
        self.character.apply_observation('lumi', self.proposal(), 2, evidence={'turn1': 'Kites'})
        self.character.export(self.path / 'characters')
        self.character.forget()
        with self.assertRaisesRegex(WorldError, 'character_version_conflict'):
            self.character.apply_observation('lumi', self.proposal(), 3, evidence={'turn1': 'Kites'})
        self.assertEqual(self.character.stage(), 'wizard')
        self.character.export(self.path / 'characters')
        for path in (self.path / 'characters').glob('*.json'):
            self.assertNotIn('Robin', path.read_text())
            self.assertNotIn('imaginary kites', path.read_text())
        self.assertTrue(self.character.snapshot('lumi')['memories']['founding'])

    def test_concurrent_export_cannot_restore_pre_forget_mirror(self):
        self.initialize()
        self.character.introduce('Robin')
        blocked = threading.Event()
        release = threading.Event()
        second_started = threading.Event()
        second_finished = threading.Event()
        original_replace = os.replace
        first = [True]

        def hold_first_replace(source, destination):
            if first[0]:
                first[0] = False
                blocked.set()
                if not release.wait(5):
                    raise RuntimeError('test export was not released')
            return original_replace(source, destination)

        def export_after_forget():
            second_started.set()
            result = self.character.export(self.path / 'characters')
            second_finished.set()
            return result

        with patch('character.os.replace', side_effect=hold_first_replace):
            with ThreadPoolExecutor(max_workers=2) as pool:
                old = pool.submit(self.character.export, self.path / 'characters')
                self.assertTrue(blocked.wait(5))
                self.character.forget()
                new = pool.submit(export_after_forget)
                self.assertTrue(second_started.wait(5))
                try:
                    self.assertFalse(second_finished.wait(0.05))
                finally:
                    release.set()
                old.result(timeout=5)
                new.result(timeout=5)
        for path in (self.path / 'characters').glob('*.json'):
            self.assertNotIn('Robin', path.read_text())
            self.assertEqual(json.loads(path.read_text())['version'], 3)

    def test_inferences_must_be_tentative_and_introduction_cannot_be_overwritten(self):
        self.initialize()
        self.character.introduce('Robin')
        bad = self.proposal()
        bad['mindset'][0]['confidence'] = 'certain'
        with self.assertRaisesRegex(WorldError, 'character_inference_must_be_tentative'):
            self.character.apply_observation('lumi', bad, 2, evidence={'turn1': 'Kites'})
        bad = self.proposal()
        bad['memories'][0]['id'] = 'introduction'
        with self.assertRaisesRegex(WorldError, 'invalid_character_id'):
            self.character.apply_observation('lumi', bad, 2, evidence={'turn1': 'Kites'})
        with self.assertRaisesRegex(WorldError, 'already_introduced'):
            self.character.introduce('Another')

    def test_empty_patch_does_not_churn_live_briefing_version(self):
        self.initialize()
        empty = dict(memories=[], mindset=[], delete_memory_ids=[], delete_mindset_ids=[])
        result = self.character.apply_observation('wizard', empty, 1, evidence={})
        self.assertFalse(result['changed'])
        self.assertEqual(self.character.snapshot('wizard')['version'], 1)

    def test_authored_upgrade_preserves_both_actors_and_invalidates_old_proposals(self):
        self.initialize()
        self.character.apply_observation('wizard', self.proposal(), 1, {'turn1': 'Synthetic kite interest'})
        self.character.introduce('Robin')
        self.character.apply_observation('lumi', self.proposal('We imagined a green kite.'), 3, {'turn1': 'Synthetic kite story'})
        before = {actor: self.character.snapshot(actor) for actor in ('wizard', 'lumi')}
        with self.app.world.transaction(self.app.ID) as state:
            state['character_experience'].pop('founding_revision')
            for actor in ('wizard', 'lumi'):
                state['character_experience']['actors'][actor]['soul'] = {'old': 'authored revision one'}
                state['character_experience']['actors'][actor]['memories']['founding'] = ['Old authored prose']
        upgraded = self.character.ensure(self.profile)
        self.assertEqual(upgraded['version'], 5)
        self.assertEqual(upgraded['founding_revision'], 2)
        self.assertEqual(upgraded['stage'], 'lumi')
        for actor in ('wizard', 'lumi'):
            after = self.character.snapshot(actor)
            self.assertEqual(after['memories']['learned'], before[actor]['memories']['learned'])
            self.assertEqual(after['mindset']['current'], before[actor]['mindset']['current'])
            self.assertNotIn('old', after['soul'])
        self.assertEqual(self.character.ensure(self.profile), upgraded)
        with self.assertRaisesRegex(WorldError, 'character_version_conflict'):
            self.character.apply_observation('lumi', self.proposal(), 4, {'turn1': 'Late old proposal'})

    def test_cast_binding_known_to_mago_in_both_languages(self):
        from founding_cast import founding
        for language in ('en', 'it'):
            for gender in ('girl', 'boy', 'neutral'):
                for age in (7, 9, 11):
                    with self.subTest(language=language, gender=gender, age=age):
                        cast = founding(dict(language=language, gender=gender, age=age))
                        known = cast['wizard']['soul']['known_lumi']
                        self.assertEqual((known['age'], known['gender']), (age, gender))
                        self.assertEqual(cast['wizard']['soul']['name'], 'Mago' if language == 'it' else 'Wizard')
                        for actor in ('wizard', 'lumi'):
                            self.assertEqual(cast[actor]['memories']['learned'], [])
                            self.assertEqual(cast[actor]['mindset']['current'], [])
                        cast['lumi']['memories']['learned'].append('Changed fixture')
                        self.assertFalse(founding(dict(language=language, gender=gender, age=age))['lumi']['memories']['learned'])


if __name__ == '__main__':
    unittest.main()
