import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from start import App
from voice import Voice
from world import WorldError

class VoiceTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.app=App(Path(self.tmp.name));self.voice=Voice(self.app,'test-key')
  self.voice.configure_profile(dict(mode='adult_rehearsal',age=15,gender='girl',language='it',voice='marin',guardian=True,assent=True))
 def tearDown(self):
  self.app.world.close();self.tmp.cleanup()
 def start(self,build=True):
  response=MagicMock();response.__enter__.return_value.read.return_value=b'v=0\r\n'
  with patch('voice.urllib.request.urlopen',return_value=response) as upstream:
   result=self.voice.start({'sdp':'v=0','lang':'it','voice':'marin','adult':True,'assent':True,'build':build})
   request=upstream.call_args.args[0]
   self.assertNotIn(b'test-key',request.data)
   self.assertIn(b'gpt-realtime-2.1',request.data)
  self.session=result['session'];return result
 def tool(self,name,args,call='one'):
  return self.voice.tool({'session':self.session,'call_id':call,'name':name,'args':args})
 def test_disabled_without_key(self):
  with self.assertRaisesRegex(WorldError,'voice_unconfigured'): Voice(self.app).start({})
 def test_consent_and_schema(self):
  with self.assertRaises(WorldError): self.voice.start({'adult':False})
 def test_grant_and_scope(self):
  self.start(False)
  with self.assertRaisesRegex(WorldError,'voice_build_denied'): self.tool('place_piece',dict(name='tree',piece='plant',color='green',x=1,y=1))
  with self.assertRaises(WorldError): self.tool('invite',{})
 def test_real_action_and_idempotency(self):
  self.start();args=dict(name='tree',piece='plant',color='green',x=1,y=1)
  result=self.tool('place_piece',args);self.assertTrue(result['confirmed']);self.assertEqual(result,self.tool('place_piece',args))
  item=next(o for o in self.voice.snapshot()['objects'] if o['id']==result['id']);self.assertEqual(item['owner'],'lumi')
  self.assertEqual(len([o for o in self.voice.snapshot()['objects'] if o.get('piece')]),1)
 def test_private_and_protected(self):
  self.start();obj=self.app.run('child','place_piece',room='garden',name='mine',piece='plant',color='blue',x=0,y=0)['id']
  with self.assertRaisesRegex(WorldError,'edit_denied'):self.tool('water',{'id':obj})
  self.app.run('child','private',id=obj,value=True)
  with self.assertRaisesRegex(WorldError,'object_unavailable'):self.tool('water',{'id':obj})
 def test_stop_expiry(self):
  self.start();self.voice.stop({'session':self.session})
  with self.assertRaisesRegex(WorldError,'voice_expired'):self.tool('inspect_garden',{})
  self.start();self.voice.sessions[self.session]['expires']=0
  with self.assertRaisesRegex(WorldError,'voice_expired'):self.tool('inspect_garden',{})
 def test_upstream_errors_redacted(self):
  with patch('voice.urllib.request.urlopen',side_effect=RuntimeError('secret test-key')):
   with self.assertRaisesRegex(WorldError,'^voice_connection_failed$'):self.voice.start({'sdp':'v=0','lang':'en','voice':'cedar','adult':True,'assent':True,'build':False})

 def test_proposal_requires_review_and_survives_restart_only_when_kept(self):
  self.start(False)
  result=self.tool('propose_memory',{'text':'Fictional Alex likes spiral towers.'})
  self.assertFalse(result['saved']);self.assertEqual(self.voice.notes()['saved'],[])
  self.voice.stop({'session':self.session})
  self.assertEqual(len(self.voice.notes()['pending']),1)
  self.voice.review({'id':result['id'],'action':'keep','text':'Fictional Alex likes round towers.'})
  self.assertEqual(self.voice.notes()['pending'],[])
  other=Voice(self.app,'test-key')
  self.assertEqual(other.notes()['saved'][0]['text'],'Fictional Alex likes round towers.')
  self.voice=other;self.start()
  self.voice.review({'id':result['id'],'action':'forget','text':''})
  self.assertEqual(other.notes()['saved'],[])
 def test_memory_tool_cannot_directly_keep_and_is_bounded(self):
  self.start(False)
  with self.assertRaises(WorldError):self.tool('keep',{'text':'no'})
  for i in range(2):self.tool('propose_memory',{'text':'Fictional preference '+str(i)},str(i))
  with self.assertRaisesRegex(WorldError,'voice_limit'):self.tool('propose_memory',{'text':'third'},'third')
 def test_next_prompt_uses_only_approved_continuity(self):
  self.start();r=self.tool('propose_memory',{'text':'Fictional Alex likes towers.'})
  self.voice.review({'id':r['id'],'action':'keep','text':'Fictional Alex likes towers.'})
  response=MagicMock();response.__enter__.return_value.read.return_value=b'v=0'
  with patch('voice.urllib.request.urlopen',return_value=response) as upstream:
   self.voice.start({'sdp':'v=0','lang':'en','voice':'marin','adult':True,'assent':True,'build':False})
   payload=upstream.call_args.args[0].data.decode()
   self.assertIn('Fictional Alex likes towers.',payload)
   self.assertIn('semantic_vad',payload)
   self.assertNotIn('Start with a brief invitation to build',payload)


 def test_automatic_memory_requires_separate_opt_in(self):
  self.start(True)
  with self.assertRaisesRegex(WorldError,'memory_disabled'):
   self.tool('update_context',{'topic':'tower','summary':'Fictional tower','open_question':'','version':0})
  self.voice.sessions[self.session]['automatic_memory']=True
  result=self.tool('update_context',{'topic':'tower','summary':'Fictional tower','open_question':'roof?','version':0})
  self.assertTrue(result['confirmed'])
 def test_project_updates_preserve_one_record_and_detect_stale_writes(self):
  self.start();self.voice.sessions[self.session]['automatic_memory']=True
  args={'topic':'Tower','summary':'Round tower.','open_question':'roof?','version':0}
  self.tool('update_context',args)
  self.tool('update_context',{**args,'summary':'Round tower with a blue roof.','open_question':'door?','version':1},'two')
  data=self.tool('read_context',{},'read')
  self.assertEqual(len(data['topics']),1);self.assertEqual(data['topics'][0]['version'],2)
  with self.assertRaisesRegex(WorldError,'memory_version_conflict'):self.tool('update_context',args,'stale')
 def test_meeting_count_is_not_connection_count(self):
  self.start();self.assertEqual(self.voice.context()['previous_meetings'],0)
  for _ in range(3):self.voice.met({'session':self.session})
  self.assertEqual(self.voice.context()['previous_meetings'],1)
  self.voice.stop({'session':self.session})
  with self.assertRaisesRegex(WorldError,'voice_expired'):self.voice.met({'session':self.session})
 def test_context_survives_database_reopen_and_can_be_corrected_or_forgotten(self):
  self.voice.update_context({'topic':'tower','summary':'Round tower','open_question':'roof?','version':0})
  self.app.world.close();self.app=App(Path(self.tmp.name));self.voice=Voice(self.app,'test-key')
  self.assertEqual(self.voice.context()['topics'][0]['summary'],'Round tower')
  self.voice.review({'id':'tower','action':'edit_topic','text':'Square tower'})
  self.assertEqual(self.voice.context()['topics'][0]['summary'],'Square tower')
  self.voice.review({'id':'tower','action':'forget_topic','text':''})
  self.assertEqual(self.voice.context()['topics'],[])
 def test_briefing_exists_before_upstream_negotiation(self):
  self.start();self.voice.met({'session':self.session})
  self.voice.update_context({'topic':'tower','summary':'Round tower','open_question':'roof?','version':0})
  response=MagicMock();response.__enter__.return_value.read.return_value=b'v=0'
  with patch('voice.urllib.request.urlopen',return_value=response) as upstream:
   self.voice.start({'sdp':'v=0','lang':'en','voice':'marin','adult':True,'assent':True,'build':False,'automatic_memory':True})
   payload=upstream.call_args.args[0].data.decode()
   self.assertIn('Round tower',payload);self.assertIn('previous_meetings',payload)
   self.assertIn('do NOT introduce yourself again',payload)

if __name__=='__main__':unittest.main()
