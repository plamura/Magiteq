"""Opt-in adult voice trial. Standard API key stays in this process."""
import json
from pathlib import Path
import secrets
import time
import urllib.request
from world import WorldError

SCHEMAS = {
 'propose_memory': {'text': {'type':'string','maxLength':240}},
 'inspect_garden': {},
 'place_piece': {'name': {'type':'string'}, 'piece': {'type':'string','enum':['block','plant','stone']}, 'color': {'type':'string','enum':['blue','amber','green','purple','gray']}, 'x': {'type':'integer','minimum':0,'maximum':7}, 'y': {'type':'integer','minimum':0,'maximum':4}},
 'position': {'id': {'type':'string'}, 'x': {'type':'integer','minimum':0,'maximum':7}, 'y': {'type':'integer','minimum':0,'maximum':4}},
 'water': {'id': {'type':'string'}}
}

class Voice:
 def __init__(self, app, key=''):
  self.app, self.key, self.sessions, self.starts = app, key, {}, []
 def snapshot(self):
  return self.app.world.inspect(self.app.ID, self.app.tokens['lumi'], 'garden')
 def start(self, body):
  if not self.key: raise WorldError('voice_unconfigured')
  if set(body) != {'sdp','lang','voice','adult','build'} or body['adult'] is not True or type(body['build']) is not bool or body['lang'] not in ('it','en') or body['voice'] not in ('marin','cedar') or not isinstance(body['sdp'],str) or not 1 <= len(body['sdp']) <= 24000: raise WorldError('invalid_request')
  now=time.time(); self.starts=[s for s in self.starts if now-s<3600]
  if len(self.starts)>=4: raise WorldError('voice_limit')
  self.starts.append(now)
  snapshot=self.snapshot()
  notes=self.app.world.recall(self.app.ID,self.app.tokens['lumi'])
  prompt=(Path(__file__).parent / 'lumi.txt').read_text().replace('LANGUAGE', 'Italian' if body['lang']=='it' else 'English')
  with self.app.world.transaction(self.app.ID) as state:
   continuity=list(state.get('companion_notes',{}).values())
  prompt+='\nApproved continuity notes: '+json.dumps(continuity)
  config={'type':'realtime','model':'gpt-realtime-2.1','instructions':prompt+'\nVisible Garden: '+json.dumps(snapshot)+'\nShared notes: '+json.dumps(notes), 'audio':{'input':{'turn_detection':{'type':'semantic_vad','eagerness':'low','interrupt_response':True,'create_response':True}},'output':{'voice':body['voice']}},'tools':[{'type':'function','name':n,'description':'Propose a non-sensitive fictional continuity note for adult review; this does not store it permanently.' if n=='propose_memory' else 'Read the garden' if n=='inspect_garden' else 'Change the shared Garden subject to owner permissions.','parameters':{'type':'object','properties':p,'required':list(p),'additionalProperties':False}} for n,p in SCHEMAS.items()]}
  boundary='primer'+secrets.token_hex(12)
  parts=[]
  for name,value in [('sdp',body['sdp']),('session',json.dumps(config))]:
   parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n')
  payload=(''.join(parts)+f'--{boundary}--\r\n').encode()
  req=urllib.request.Request('https://api.openai.com/v1/realtime/calls',data=payload,headers={'Authorization':'Bearer '+self.key,'Content-Type':'multipart/form-data; boundary='+boundary},method='POST')
  try:
   with urllib.request.urlopen(req,timeout=25) as response: answer=response.read(65536).decode()
  except Exception: raise WorldError('voice_connection_failed') from None
  token=secrets.token_urlsafe(24); expires=time.time()+300
  self.sessions.clear()
  self.sessions[token]={'expires':expires,'build':body['build'],'calls':{},'proposals':{}}
  return {'sdp':answer,'session':token,'expires_at':expires}
 def tool(self,body):
  if set(body)!={'session','call_id','name','args'} or not isinstance(body['session'],str): raise WorldError('invalid_request')
  session=self.sessions.get(body['session'])
  if not session or session['expires']<=time.time(): raise WorldError('voice_expired')
  name,args,call=body['name'],body['args'],body['call_id']
  if not isinstance(name,str) or name not in SCHEMAS or not isinstance(args,dict) or set(args)!=set(SCHEMAS[name]) or not isinstance(call,str) or not 1<=len(call)<=150: raise WorldError('invalid_request')
  fingerprint=json.dumps([name,args],sort_keys=True)
  if call in session['calls']:
   old,result=session['calls'][call]
   if old!=fingerprint: raise WorldError('request_id_reused')
   return result
  if len(session['calls'])>=100: raise WorldError('voice_limit')
  if name=='propose_memory':
   text=args['text']
   if not isinstance(text,str) or not text.strip() or len(text)>240: raise WorldError('invalid_text')
   if len(session['proposals'])>=2: raise WorldError('voice_limit')
   mid=secrets.token_hex(12);session['proposals'][mid]={'id':mid,'text':text}
   result={'proposed':True,'id':mid,'saved':False}
  elif name=='inspect_garden': result=self.snapshot()
  else:
   if not session['build']: raise WorldError('voice_build_denied')
   if name!='place_piece' and args.get('id') not in {o['id'] for o in self.snapshot()['objects']}: raise WorldError('object_unavailable')
   result=self.app.run('lumi',name,**({'room':'garden',**args} if name=='place_piece' else args))
  session['calls'][call]=(fingerprint,result)
  return result
 def stop(self,body):
  if set(body)!={'session'} or not isinstance(body['session'],str): raise WorldError('invalid_request')
  if body['session'] in self.sessions: self.sessions[body['session']]['expires']=0
  return {'stopped':True}

 def notes(self):
  with self.app.world.transaction(self.app.ID) as state:
   saved=list(state.get('companion_notes',{}).values())
  pending=[p for session in self.sessions.values() for p in session['proposals'].values()]
  return {'saved':saved,'pending':pending}
 def review(self,body):
  if set(body)!={'id','action','text'} or not all(isinstance(v,str) for v in body.values()): raise WorldError('invalid_request')
  mid,action,text=body['id'],body['action'],body['text']
  if action not in ('keep','discard','forget'): raise WorldError('invalid_request')
  proposal=next((s['proposals'][mid] for s in self.sessions.values() if mid in s['proposals']),None)
  if action=='keep' and (not proposal or not text.strip() or len(text)>240): raise WorldError('invalid_request')
  with self.app.world.transaction(self.app.ID) as state:
   notes=state.setdefault('companion_notes',{})
   if action=='keep':
    if len(notes)>=20: raise WorldError('voice_limit')
    notes[mid]={'id':mid,'text':text,'source':'adult_reviewed'}
   elif action=='forget': notes.pop(mid,None)
  for session in self.sessions.values(): session['proposals'].pop(mid,None)
  return {'confirmed':True}
