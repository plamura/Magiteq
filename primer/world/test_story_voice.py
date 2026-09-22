"""Integration checks use synthetic adults/fictional children and mock provider calls."""
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from start import App
from voice import Voice
from observer import Observer
from world import WorldError

class StoryVoiceTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.directory=Path(self.tmp.name)
  self.app=App(self.directory);self.voice=Voice(self.app,'fake-key',story=True)
  self.profile=dict(mode='adult_rehearsal',age=9,gender='girl',language='it',voice='marin',guardian=True,assent=True)
  self.voice.configure_profile(self.profile)
 def tearDown(self):
  self.voice.close_story();self.app.world.close();self.tmp.cleanup()
 def start(self,automatic=True):
  response=MagicMock();response.__enter__.return_value.read.return_value=b'v=0'
  with patch('voice.urllib.request.urlopen',return_value=response) as upstream:
   answer=self.voice.start(dict(sdp='v=0',lang='en',voice='cedar',adult=True,assent=True,build=False,automatic_memory=automatic))
   payload=upstream.call_args.args[0].data.decode()
  return answer,payload
 def offer(self,session):
  return self.voice.tool(dict(session=session,call_id='offer',name='offer_introduction',args={}))
 def test_child_target_still_requires_adult_rehearsal(self):
  for change in ({'mode':'supervised_teen_it','age':15},{'age':6},{'age':12}):
   with self.assertRaisesRegex(WorldError,'character_rehearsal_required'):self.voice.configure_profile({**self.profile,**change})
 def test_initial_wizard_has_no_author_secret_or_lumi_interests(self):
  answer,payload=self.start()
  self.assertEqual(answer['actor'],'wizard')
  self.assertIn('"voice": "cedar"',payload)
  self.assertIn('gpt-4o-mini-transcribe',payload)
  self.assertNotIn('uploaded his soul',payload)
  self.assertNotIn('memories remain in the laboratory',payload)
  self.assertNotIn('A model windmill',payload)
 def test_explicit_offered_intro_only_and_normal_stop_preserves_offer(self):
  answer,_=self.start(False);token=answer['session']
  with self.assertRaisesRegex(WorldError,'introduction_unavailable'):self.voice.introduce(dict(session=token,accepted=True))
  self.offer(token)
  with self.assertRaises(WorldError):self.voice.introduce(dict(session=token,accepted=False))
  self.voice.stop({'session':token})
  self.voice.introduce(dict(session=token,accepted=True))
  self.assertEqual(self.voice.characters.stage(),'lumi')
  self.assertTrue(self.app.state('lumi_house','child')['accessible'])
  answer,payload=self.start(False)
  self.assertEqual(answer['actor'],'lumi');self.assertIn('"voice": "marin"',payload)
  self.assertNotIn('"name": "offer_introduction"',payload)
 def test_identity_pause_revokes_introduction_and_observation(self):
  answer,_=self.start();token=answer['session'];self.offer(token)
  self.voice.tool(dict(session=token,call_id='pause',name='pause_for_identity',args={}))
  with self.assertRaisesRegex(WorldError,'introduction_unavailable'):self.voice.introduce(dict(session=token,accepted=True))
  with self.assertRaisesRegex(WorldError,'voice_expired'):self.voice.observe(dict(session=token,event_id='u1',role='user',text='Synthetic'))
 def test_observer_off_does_not_transcribe_or_accept_turns(self):
  answer,payload=self.start(False)
  self.assertNotIn('gpt-4o-mini-transcribe',payload)
  with self.assertRaisesRegex(WorldError,'memory_disabled'):self.voice.observe(dict(session=answer['session'],event_id='u1',role='user',text='Synthetic'))
 def test_no_legacy_memory_tool_in_story(self):
  answer,_=self.start()
  with self.assertRaisesRegex(WorldError,'story_tool_denied'):
   self.voice.tool(dict(session=answer['session'],call_id='write',name='update_context',args=dict(topic='x',summary='x',open_question='',version=0)))
 def test_background_write_changes_next_briefing_and_survives_restart(self):
  self.voice.characters.introduce('Robin')
  answer,_=self.start();token=answer['session'];self.voice.observer.cancel()
  applied=threading.Event()
  def apply(actor,result,version,evidence):
   self.voice.apply_story_observation(actor,result,version,evidence);applied.set()
  def provider(key,context,turns):
   return dict(memories=[dict(id='kites',text='Robin enjoys drawing imaginary kites.',evidence_ids=['user:u1'])],mindset=[dict(id='curiosity',text='Perhaps we could draw one together; I wonder how it flies.',evidence_ids=['user:u1'],confidence='tentative')],delete_memory_ids=[],delete_mindset_ids=[])
  self.voice.observer=Observer('fake',self.voice.characters.snapshot,apply,provider=provider,interval=100)
  self.voice.observe(dict(session=token,event_id='user:u1',role='user',text='I like drawing imaginary kites.'))
  self.voice.stop({'session':token});self.assertTrue(applied.wait(5))
  # cancel waits for the already-started apply callback before closing SQLite.
  self.voice.close_story();self.app.world.close();self.app=App(self.directory);self.voice=Voice(self.app,'fake-key',story=True)
  answer,payload=self.start(False)
  self.assertEqual(answer['actor'],'lumi');self.assertIn('imaginary kites',payload)
  self.assertTrue(self.app.state('lumi_house','child')['accessible'])
  self.voice.stop({'session':answer['session']});self.voice.forget_character({})
  self.assertNotIn('Robin',json.dumps(self.voice.character_state()))
  for path in (self.directory/'characters').glob('*.json'):self.assertNotIn('imaginary kites',path.read_text())
 def test_busy_intro_can_be_retried_without_losing_offer(self):
  answer,_=self.start();token=answer['session'];self.offer(token)
  fake=MagicMock();fake.status.return_value={'busy':True,'pending':0};self.voice.observer.cancel();self.voice.observer=fake
  self.voice.stop({'session':token})
  with self.assertRaisesRegex(WorldError,'memory_busy'):self.voice.introduce(dict(session=token,accepted=True))
  fake.status.return_value={'busy':False,'pending':0}
  self.assertEqual(self.voice.introduce(dict(session=token,accepted=True))['stage'],'lumi')

if __name__=='__main__':unittest.main()
