import json
import threading
import unittest
from unittest.mock import patch
from observer import Observer, request_observation, observer_settings

EMPTY={'memories':[],'mindset':[],'delete_memory_ids':[],'delete_mindset_ids':[]}

class ObserverTests(unittest.TestCase):
 def make(self,provider=None):
  self.applied=[]
  o=Observer('fake',lambda actor:{'version':3,'actor':actor},
   lambda *args:self.applied.append(args),provider or (lambda *args:EMPTY),interval=60)
  self.addCleanup(o.cancel)
  return o
 def finish(self,o):
  o.flush(); worker=o.worker
  if worker: worker.join(2); self.assertFalse(worker.is_alive())
 def test_completed_turn_dedup_and_evidence(self):
  o=self.make()
  self.assertTrue(o.submit('lumi','event-a','user','I like kites.'))
  self.assertFalse(o.submit('lumi','event-a','user','duplicate'))
  self.finish(o)
  self.assertEqual(self.applied,[('lumi',EMPTY,3,{'event-a':'user: I like kites.'})])
  self.assertEqual(o.status()['updates'],1)
 def test_cancel_discards_inflight_result(self):
  entered=threading.Event(); release=threading.Event()
  def provider(*args): entered.set(); release.wait(2); return EMPTY
  o=self.make(provider); o.submit('lumi','a','user','Hello'); o.flush()
  self.assertTrue(entered.wait(2)); o.cancel(); release.set(); o.worker.join(2)
  self.assertEqual(self.applied,[]); self.assertFalse(o.status()['enabled'])
 def test_failure_has_no_raw_error_or_transcript(self):
  def provider(*args): raise RuntimeError('secret fake key and private transcript')
  o=self.make(provider); o.submit('wizard','a','user','private'); self.finish(o)
  self.assertEqual(o.status()['error'],'observer_update_failed')
  self.assertEqual(o.status()['pending'],0)
  self.assertNotIn('private',json.dumps(o.status()))
 def test_limits(self):
  o=self.make()
  for i in range(12):
   self.assertTrue(o.submit('lumi',str(i),'user','a')); self.finish(o)
  self.assertFalse(o.submit('lumi','13','user','a'))
  self.assertTrue(o.status()['limit_reached'])
  with self.assertRaises(ValueError): o.submit('lumi','bad','user','x'*6001)
 def test_actor_contexts_separate(self):
  o=self.make(); o.submit('wizard','a','user','Hello wizard'); o.submit('lumi','b','user','Hello Lumi')
  self.finish(o); self.finish(o)
  self.assertEqual([entry[0] for entry in self.applied],['wizard','lumi'])
  self.assertEqual(list(self.applied[1][3]),['b'])
 def test_queue_is_bounded(self):
  o=self.make()
  for i in range(4): self.assertTrue(o.submit('lumi',str(i),'user','x'*6000))
  self.assertFalse(o.submit('lumi','overflow','user','x'))
  self.assertEqual(o.status()['error'],'observer_queue_full')
 def test_http_store_false_and_schema(self):
  captured=[]
  class Response:
   def __enter__(self): return self
   def __exit__(self,*args): pass
   def read(self,n): return json.dumps({'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':json.dumps(EMPTY)}]}]}).encode()
  def open_request(req,timeout): captured.append(json.loads(req.data)); return Response()
  with patch.dict('observer.os.environ',{},clear=True), patch('observer.urllib.request.urlopen',open_request):
   self.assertEqual(request_observation('fake',{'version':0},[]),EMPTY)
  self.assertIs(captured[0]['store'],False)
  self.assertTrue(captured[0]['text']['format']['strict'])
  self.assertNotIn('tools',captured[0])
  self.assertEqual(captured[0]['model'],'gpt-5.4')
  self.assertEqual(captured[0]['reasoning']['effort'],'medium')
  with patch.dict('observer.os.environ',{},clear=True), patch('observer.urllib.request.urlopen',open_request):
   request_observation('fake',{'version':0},[],settings=observer_settings('economy'))
  self.assertEqual(captured[1]['model'],'gpt-5-mini')
  self.assertEqual(captured[1]['reasoning']['effort'],'low')
  self.assertEqual(captured[1]['max_output_tokens'],4000)
  self.assertIs(captured[1]['store'],False)

if __name__=='__main__': unittest.main()
