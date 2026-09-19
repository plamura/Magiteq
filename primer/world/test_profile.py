import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch,MagicMock
from start import App
from voice import Voice
from profile import Profile
from world import WorldError

class ProfileTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.app=App(Path(self.tmp.name));self.voice=Voice(self.app,'fake-key');self.profile=self.voice.profile
  self.body=dict(mode='supervised_teen_it',age=15,gender='girl',language='it',voice='marin',guardian=True,assent=True)
 def tearDown(self):self.app.world.close();self.tmp.cleanup()
 def test_italian_minimum_and_consents(self):
  for age in (10,13,18):
   with self.assertRaisesRegex(WorldError,'age_not_eligible'):self.profile.save({**self.body,'age':age})
  for key in ('guardian','assent'):
   with self.assertRaises(WorldError):self.profile.save({**self.body,key:False})
  self.profile.save({**self.body,'age':14})
 def test_legacy_world_and_memory_cannot_be_rebound(self):
  self.app.run('child','remember',text='Synthetic previous participant')
  with self.assertRaisesRegex(WorldError,'fresh_profile_required'):self.profile.save(self.body)
 def test_legacy_garden_cannot_be_rebound(self):
  self.app.run('child','place',room='garden',name='Synthetic previous project')
  with self.assertRaisesRegex(WorldError,'fresh_profile_required'):self.profile.save(self.body)
 def test_profile_persistence_and_no_rebinding(self):
  self.profile.save(self.body);self.profile.nickname('Robin')
  self.app.world.close();self.app=App(Path(self.tmp.name));self.profile=Profile(self.app)
  self.assertEqual(self.profile.get()['nickname'],'Robin')
  with self.assertRaisesRegex(WorldError,'separate_profile_required'):self.profile.save({**self.body,'age':16})
 def test_server_uses_bound_voice_language_and_rejects_missing_assent(self):
  self.profile.save(self.body)
  response=MagicMock();response.__enter__.return_value.read.return_value=b'v=0'
  request={'sdp':'v=0','lang':'en','voice':'cedar','adult':True,'assent':True,'build':False}
  with patch('voice.urllib.request.urlopen',return_value=response) as upstream:
   result=self.voice.start(request)
   payload=upstream.call_args.args[0].data.decode()
   self.assertIn('"voice": "marin"',payload);self.assertNotIn('"voice": "cedar"',payload)
  with self.assertRaises(WorldError):self.voice.start({**request,'assent':False})
  with self.assertRaisesRegex(WorldError,'end_voice_first'):self.voice.configure_profile(self.body)
  self.voice.stop({'session':result['session']})
 def test_identity_stop_revokes_tools_without_altering_memory(self):
  self.profile.save(self.body);self.voice.sessions['s']={'expires':9999999999,'build':True,'automatic_memory':True,'calls':{str(i):('x',{}) for i in range(100)},'proposals':{},'met':False}
  result=self.voice.tool({'session':'s','call_id':'pause','name':'pause_for_identity','args':{}})
  self.assertTrue(result['stop_session'])
  with self.assertRaisesRegex(WorldError,'voice_expired'):self.voice.tool({'session':'s','call_id':'read','name':'read_context','args':{}})
  self.assertEqual(self.voice.context()['topics'],[])
 def test_nickname_review_and_deletion(self):
  self.profile.save(self.body);self.profile.nickname('Robin')
  self.assertEqual(self.voice.notes()['profile']['nickname'],'Robin')
  self.voice.edit_nickname({'nickname':'Alex'})
  self.assertEqual(self.profile.get()['nickname'],'Alex')
  self.voice.sessions['s']={'expires':9999999999}
  with self.assertRaisesRegex(WorldError,'end_voice_first'):self.voice.edit_nickname({'nickname':''})
  self.voice.sessions.clear();self.voice.edit_nickname({'nickname':''})
  self.assertEqual(self.profile.get()['nickname'],'')
 def test_separate_databases_are_isolated(self):
  self.profile.save(self.body);self.profile.nickname('Robin');self.voice.update_context({'topic':'story','summary':'Synthetic silver dragon','open_question':'','version':0})
  with tempfile.TemporaryDirectory() as other:
   app=App(Path(other));voice=Voice(app)
   try:self.assertIsNone(voice.profile.get());self.assertEqual(voice.context()['topics'],[])
   finally:app.world.close()
if __name__=='__main__':unittest.main()
