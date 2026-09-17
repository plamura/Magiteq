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
 def tearDown(self):
  self.app.world.close();self.tmp.cleanup()
 def start(self,build=True):
  response=MagicMock();response.__enter__.return_value.read.return_value=b'v=0\r\n'
  with patch('voice.urllib.request.urlopen',return_value=response) as upstream:
   result=self.voice.start({'sdp':'v=0','lang':'it','voice':'marin','adult':True,'build':build})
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
   with self.assertRaisesRegex(WorldError,'^voice_connection_failed$'):self.voice.start({'sdp':'v=0','lang':'en','voice':'cedar','adult':True,'build':False})
if __name__=='__main__':unittest.main()
