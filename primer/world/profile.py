"""One person per database. Adult-operated prototype setup, not age verification."""
from world import WorldError
import time

def validate_nickname(name, allow_empty=False):
 """Validate without mutating state, before any relationship-reset operation."""
 if not isinstance(name,str) or (not name.strip() and not allow_empty) or len(name)>40 or any(c.isdigit() for c in name) or any(c in name for c in '@:/\\\n\r'):
  raise WorldError('invalid_text')
 return name.strip()

class Profile:
 def __init__(self,app): self.app=app
 def get(self):
  with self.app.world.transaction(self.app.ID) as s:
   return s.get('companion_profile')
 def save(self,body):
  fields={'mode','age','gender','language','voice','guardian','assent'}
  if not isinstance(body,dict) or set(body)!=fields: raise WorldError('invalid_request')
  if body['mode'] not in ('adult_rehearsal','supervised_teen_it') or type(body['age']) is not int or not 5<=body['age']<=99 or body['gender'] not in ('girl','boy','neutral') or body['language'] not in ('it','en') or body['voice'] not in ('marin','cedar') or body['guardian'] is not True or body['assent'] is not True: raise WorldError('invalid_request')
  if body['mode']=='supervised_teen_it' and not 14<=body['age']<=17: raise WorldError('age_not_eligible')
  profile={k:body[k] for k in ('mode','age','gender','language','voice')}
  with self.app.world.transaction(self.app.ID) as s:
   old=s.get('companion_profile')
   if old:
    # Prevent changing the person or reinterpreting adult fixtures as a teenager's history.
    if any(old[k]!=profile[k] for k in ('mode','age')): raise WorldError('separate_profile_required')
    profile['nickname']=old.get('nickname','')
   else:
    if profile['mode']=='supervised_teen_it' and (s.get('companion_notes') or s.get('companion_topics') or s.get('companion_meetings') or s.get('memories') or len(s.get('events',[]))>3): raise WorldError('fresh_profile_required')
    profile['nickname']=''
   s['companion_profile']=profile
   s['profile_setup_approval']={'version':'supervised-it-2026-09-19','guardian':True,'assent':True,'at':time.time()}
  return profile
 def nickname(self,name,allow_empty=False):
  name=validate_nickname(name,allow_empty=allow_empty)
  with self.app.world.transaction(self.app.ID) as s:
   p=s.get('companion_profile')
   if not p: raise WorldError('profile_required')
   p['nickname']=name.strip()
  return {'confirmed':True}
