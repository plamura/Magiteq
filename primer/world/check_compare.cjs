/* Synthetic DOM/network checks. These do not exercise a browser, paid APIs,
   actual speech, model quality, or developmental outcomes. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(__dirname+'/static/compare.js','utf8');
const html = fs.readFileSync(__dirname+'/static/compare.html','utf8');
const clone = value => JSON.parse(JSON.stringify(value));
const axes = ['age','attention','personality','freedom','continuity'];
const wait = async () => { for(let i=0;i<12;i++)await new Promise(resolve=>setImmediate(resolve)); };

function boot({key=true,available=true}={}) {
  const nodes={},all=[],calls=[],timers=new Map(),blobs=new Map(),revoked=[],speech=[];
  let timer=0,uuid=0,blob=0,trial=null,configTrials=[],lostNext=false,failNext=false,delayState=false,releaseState=null,commitCount=0,playCount=0;
  const documentHandlers={};
  class Element {
    constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.handlers={};this.dataset={};this.attrs={};this._text='';this._value='';this.hidden=false;this.disabled=false;this.checked=false;this.className='';all.push(this);}
    set id(value){this._id=value;nodes[value]=this;}get id(){return this._id;}
    set textContent(value){this._text=String(value);this.children=[];}get textContent(){return this._text+this.children.map(x=>x.textContent||'').join('');}
    set innerHTML(_){throw new Error('HTML injection sink must not be used');}
    set value(value){this._value=String(value);}get value(){return this._value;}
    append(...items){for(const item of items){item.parent=this;this.children.push(item);if(this.tagName==='SELECT'&&this.children.length===1)this.value=item.value;}}
    replaceChildren(...items){this.children=[];this._text='';if(this.tagName==='SELECT')this._value='';this.append(...items);}
    setAttribute(key,value){this.attrs[key]=String(value);}removeAttribute(key){delete this.attrs[key];if(key==='src')this.src='';}
    addEventListener(type,handler){(this.handlers[type]??=[]).push(handler);}
    async emit(type){for(const handler of this.handlers[type]||[])await handler({target:this,preventDefault(){}});}
    click(){return this.emit('click');}focus(){this.focused=true;}scrollIntoView(){this.scrolled=true;}pause(){this.paused=true;}load(){}play(){playCount++;this.paused=false;return Promise.resolve();}
    remove(){if(this.parent)this.parent.children=this.parent.children.filter(x=>x!==this);}
  }
  const body=new Element('body');
  for(const match of html.matchAll(/<([a-z][a-z0-9]*)\b([^>]*)>/g)){
    const [,tag,attributes]=match,id=attributes.match(/\bid="([^"]+)"/),i18n=attributes.match(/data-i18n="([^"]+)"/);
    if(id||i18n||attributes.includes('class="brand"')){
      const node=new Element(tag);if(id)node.id=id[1];if(i18n)node.dataset.i18n=i18n[1];
      if(attributes.includes('class="brand"'))node.className='brand';
      node.hidden=/\bhidden\b/.test(attributes);body.append(node);
    }
  }
  nodes.age.value='9';nodes.gender.value='girl';nodes.language.value='it';
  const document={body,hidden:false,documentElement:{lang:'it'},title:'',createElement:tag=>new Element(tag),getElementById:id=>nodes[id],querySelector:selector=>selector==='.brand'?all.find(x=>x.className==='brand'):null,querySelectorAll:selector=>selector==='[data-i18n]'?all.filter(x=>x.dataset.i18n):[],addEventListener:(type,fn)=>{documentHandlers[type]=fn;}};
  const config={available,model:'gpt-5.4',max_turns:18,unreadable_trials:0,cases:Object.fromEntries(['wizard','lumi','return'].map(id=>[id,{purpose:{it:'Scopo '+id,en:'Purpose '+id},suggestions:{it:['Spunto '+id],en:['Suggestion '+id]}}])),rubric:axes.map(id=>({id,label:{it:id,en:id},description:{it:'Descrizione '+id,en:'Description '+id}}))};
  const result=(data,ok=true,mime='application/json')=>({ok,headers:{get:()=>mime},json:async()=>clone(data),blob:async()=>new Blob([data],{type:mime})});
  const pub=()=>clone(trial);
  const fetch=async(path,options={})=>{
    const payload=options.body?JSON.parse(options.body):null;calls.push({path,options,payload});
    assert.equal(options.headers.Authorization,'Bearer test-capability');
    assert(!path.includes('test-capability'),'Capability must never enter the request URL');
    if(path==='/api/config')return result({...config,trials:configTrials});
    if(path.startsWith('/api/state?')){
      const snapshot=trial?result(pub()):result({error:'trial_unavailable'},false);
      if(delayState){delayState=false;return new Promise(resolve=>{releaseState=()=>resolve(snapshot);});}
      return snapshot;
    }
    if(path==='/api/new'){
      assert.equal(payload.adult,true);assert.equal(payload.fictional,true);assert.equal(payload.retain,true);
      trial={id:'a'.repeat(32),profile:{...payload,mode:'adult_rehearsal',voice:'marin'},actor:'wizard',encounter:1,attempts:0,speech_calls:0,revealed:false,turn_count:0,max_turns:18,max_speech_calls:36,rounds:[],job:null};
      configTrials=[{id:trial.id,...trial.profile,updated_at:1}];return result(pub());
    }
    if(path==='/api/turn'){
      if(failNext){failNext=false;throw new Error('simulated transport failure before request');}
      trial.attempts++;trial.job={id:'j'+trial.attempts,status:'running',user:payload.text};
      if(lostNext){lostNext=false;throw new Error('simulated lost response after server accepted');}
      return result({job:trial.job.id});
    }
    if(path==='/api/accept'){
      assert.equal(trial.job.status,'ready');commitCount++;
      trial.rounds.push({id:trial.job.id,encounter:trial.encounter,actor:trial.actor,user:trial.job.user,replies:trial.job.replies,ratings:null,preference:null,comment:''});trial.job=null;trial.turn_count++;return result(pub());
    }
    if(path==='/api/cancel'){trial.job=null;return result(pub());}
    if(path==='/api/rate'){const round=trial.rounds.find(x=>x.id===payload.round_id);Object.assign(round,{ratings:payload.ratings,preference:payload.preference,comment:payload.comment});return result(pub());}
    if(path==='/api/encounter'){if(payload.action==='introduce')trial.actor='lumi';else trial.encounter++;return result(pub());}
    if(path==='/api/reveal'){trial.revealed=true;trial.mapping={A:'author',B:'current'};trial.inspection={A:{author_notes:[{text:'fictional interpretation'}]},B:{author_notes:[]}};return result(pub());}
    if(path==='/api/speech')return new Promise(resolve=>speech.push({resolve:()=>resolve(result('synthetic MP3 bytes',true,'audio/mpeg')),signal:options.signal}));
    if(path.startsWith('/api/report?'))return result(pub());
    if(path==='/api/delete'){trial=null;configTrials=[];return result({deleted:true});}
    throw new Error('Unexpected API route '+path);
  };
  class TestURL extends URL {}
  TestURL.createObjectURL=value=>{const url='blob:test-'+(++blob);blobs.set(url,value);return url;};
  TestURL.revokeObjectURL=url=>revoked.push(url);
  const context={console,document,window:{addEventListener(){}},location:{hash:key?'#key=test-capability':'',pathname:'/'},URLSearchParams,URL:TestURL,Blob,Map,structuredClone,AbortController,crypto:{randomUUID:()=>`request_${++uuid}`},fetch,Option:function(label,value){const option=new Element('option');option.textContent=label;option.value=value;return option;},setTimeout:(fn,delay)=>{timers.set(++timer,{fn,delay});return timer;},clearTimeout:id=>timers.delete(id)};
  vm.createContext(context);vm.runInContext(source,context);
  async function event(id,type='click'){await nodes[id].emit(type);await wait();}
  async function create(){nodes.nickname.value='Marta';for(const id of ['adult','fictional','retain'])nodes[id].checked=true;await event('setup-form','submit');}
  async function poll(){const next=[...timers.entries()].find(([,item])=>item.delay===1200);assert(next,'Pending generation must schedule a read-only poll');timers.delete(next[0]);await next[1].fn();await wait();}
  async function ready(){trial.job.status='ready';trial.job.replies={A:'<img src=x onerror=bad()> Ciao.',B:'Ehi, che isola hai disegnato?'};await poll();}
  async function rate(){nodes['rating-A-age'].value='4';await event('rating-A-age','change');nodes['rating-B-age'].value='3';await event('rating-B-age','change');nodes.preference.value='A';await event('preference','change');await event('rating-form','submit');}
  const listen=()=>nodes.rounds.children.flatMap(round=>round.children).flatMap(child=>child.children).flatMap(card=>card.children).find(node=>node.className==='listen');
  return {nodes,all,calls,timers,blobs,revoked,speech,document,documentHandlers,event,create,poll,ready,rate,listen,get trial(){return trial;},get commits(){return commitCount;},get plays(){return playCount;},loseResponse(){lostNext=true;},failRequest(){failNext=true;},delayState(){delayState=true;},releaseState(){assert(releaseState);releaseState();}};
}

(async()=>{
  const noKey=boot({key:false});await wait();assert.equal(noKey.calls.length,0);assert.equal(noKey.nodes.create.disabled,true);assert.match(noKey.nodes.status.textContent,/collegamento completo/);
  const app=boot();await wait();assert.equal(app.calls.length,1);assert.equal(app.nodes.revelation.hidden,true);
  await app.event('setup-form','submit');assert.equal(app.calls.filter(x=>x.path==='/api/new').length,0,'All three opt-ins must be explicit');
  await app.create();assert.equal(app.trial.actor,'wizard');assert.equal(app.nodes.trial.hidden,false);assert.equal(app.commits,0);
  assert.equal(app.nodes.introduce.disabled,true);assert.match(app.nodes['scene-help'].textContent,/Conserva almeno uno scambio/);
  assert(html.indexOf('id="encounter-controls"')>html.indexOf('id="job-panel"'),'Scene controls must follow the latest replies');
  assert(html.indexOf('id="encounter-controls"')<html.indexOf('id="turn-form"'),'Scene controls must be next to the composer');
  const callsBefore=app.calls.length;await app.nodes.suggestions.children[0].click();await wait();assert.equal(app.nodes.message.value,'Spunto wizard');assert.equal(app.calls.length,callsBefore,'Suggestion must not submit automatically');
  app.nodes.message.value='La mia isola ha le ruote.';await app.event('turn-form','submit');
  assert.equal(app.nodes['job-panel'].hidden,false);assert.equal(app.nodes.accept.disabled,true);assert.equal(app.nodes.send.disabled,true);assert.equal(app.commits,0);
  await app.ready();assert.equal(app.nodes.accept.disabled,false);assert.equal(app.nodes.rounds.children.length,0,'Ready drafts must not count as kept exchanges');assert.equal(app.nodes.inspection.textContent,'');assert.equal(app.nodes.mapping.children.length,0);
  assert.equal(app.nodes.introduce.disabled,true);assert.match(app.nodes['scene-help'].textContent,/conserva o scarta/);
  await app.event('introduce');assert.equal(app.calls.filter(x=>x.path==='/api/encounter').length,0,'An unresolved draft cannot be bypassed');
  assert(app.nodes['draft-replies'].textContent.includes('<img src=x onerror=bad()>'),'Generated content is plain text');assert(!app.all.some(x=>x.tagName==='IMG'));
  await app.event('accept');assert.equal(app.commits,1);assert.equal(app.trial.rounds.length,1);assert.equal(app.nodes['rating-A-age'].value,'');assert.equal(app.nodes['rating-B-continuity'].value,'');assert.equal(app.listen().disabled,true);assert.equal(app.nodes.reveal.disabled,true);
  assert.match(app.nodes['reveal-note'].textContent,/Valutazioni salvate: 0 \/ 1/);assert.match(app.nodes['reveal-note'].textContent,/Salva la valutazione/);
  assert.equal(app.nodes.introduce.disabled,false);assert.match(app.nodes['scene-help'].textContent,/Dire sì al Mago/);
  await app.event('rating-form','submit');assert.equal(app.calls.filter(x=>x.path==='/api/rate').length,0,'All N/A is not a rating');
  app.nodes['rating-A-age'].value='5';await app.event('rating-A-age','change');app.nodes.preference.value='A';await app.event('preference','change');await app.event('rating-form','submit');assert.equal(app.calls.filter(x=>x.path==='/api/rate').length,0,'An axis must be scored for both columns');
  await app.rate();const scores=app.calls.find(x=>x.path==='/api/rate').payload.ratings;assert.equal(scores.A.age,4);assert.equal(scores.B.age,3);assert.equal(scores.A.continuity,null);assert.equal(app.listen().disabled,false);assert.equal(app.nodes.reveal.disabled,false);assert.equal(app.plays,0,'Saving ratings must not synthesize or play audio');
  assert.match(app.nodes['reveal-note'].textContent,/Valutazioni salvate: 1 \/ 1/);assert.match(app.nodes['reveal-note'].textContent,/Puoi rivelare/);
  app.listen().click();await wait();assert.equal(app.speech.length,1);assert.equal(app.plays,0);await app.event('stop-audio');assert.equal(app.speech[0].signal.aborted,true);app.speech[0].resolve();await wait();assert.equal(app.plays,0,'Late speech must not play after Stop');
  app.listen().click();await wait();app.document.hidden=true;app.documentHandlers.visibilitychange();app.speech[1].resolve();await wait();assert.equal(app.plays,0,'Late speech must not play on a hidden page');app.document.hidden=false;app.documentHandlers.visibilitychange();await wait();
  app.listen().click();await wait();app.speech[2].resolve();await wait();assert.equal(app.plays,1);assert.equal(app.nodes['audio-panel'].hidden,false);
  app.nodes.language.value='en';await app.event('language','change');assert.equal(app.nodes['audio-panel'].hidden,true);assert(app.revoked.length>0);assert.equal(app.nodes['page-title'].textContent,'Two ways to meet Lumi.');assert.equal(app.nodes.suggestions.children[0].textContent,'Spunto wizard','Changing UI language must not silently change the trial language');
  const callsBeforeIntroduction=app.calls.length;
  await app.event('introduce');assert.equal(app.trial.actor,'lumi');assert.equal(app.nodes.return.disabled,true);
  assert.equal(app.nodes['scene-title'].textContent,'At Lumi’s house');assert.equal(app.nodes['message-label'].textContent,'What do you say to Lumi?');
  assert.match(app.nodes['scene-help'].textContent,/writing to Lumi in both versions/);assert.match(app.nodes.status.textContent,/now speaking with Lumi/);
  assert.equal(app.nodes.message.focused,true);assert.equal(app.nodes['encounter-controls'].scrolled,true);
  assert.equal(app.trial.rounds[0].actor,'wizard','The earlier Mago comparison remains available');
  assert.deepEqual(app.calls.slice(callsBeforeIntroduction).map(x=>x.path),['/api/encounter'],'A scene switch must not send text or make a paid generation call');
  app.nodes.message.value='Ciao Lumi.';await app.event('turn-form','submit');
  assert.equal(app.nodes.reveal.disabled,true,'A saved rating does not resolve another pending exchange');
  assert.match(app.nodes['reveal-note'].textContent,/Saved ratings: 1 \/ 1/);assert.match(app.nodes['reveal-note'].textContent,/still needs to be kept or discarded/);
  assert.equal(app.nodes['reveal-accept'].hidden,false);assert.equal(app.nodes['reveal-accept'].disabled,true);assert.equal(app.nodes['reveal-cancel'].disabled,false);
  await app.event('reveal');assert(!app.calls.some(x=>x.path==='/api/reveal'),'Reveal must not silently discard a proposal');
  await app.ready();assert.equal(app.nodes['reveal-accept'].disabled,false);
  await app.event('reveal-cancel');assert.equal(app.commits,1,'Discard must never commit memories');assert.equal(app.trial.rounds.length,1);
  assert.equal(app.nodes.reveal.disabled,false);assert.equal(app.nodes.reveal.focused,true);assert.equal(app.nodes['reveal-cancel'].hidden,true);
  app.nodes.message.value='Un altro scambio.';await app.event('turn-form','submit');app.delayState();const oldPoll=app.poll();await wait();await app.event('cancel');app.releaseState();await oldPoll;assert.equal(app.nodes['job-panel'].hidden,true,'A late poll must not resurrect a cancelled draft');
  app.nodes.message.value='Ciao ancora.';app.loseResponse();await app.event('turn-form','submit');assert.equal(app.nodes['job-panel'].hidden,false,'A lost turn response must recover the pending job from read-only state');await app.event('cancel');
  app.nodes.message.value='Un nuovo tentativo.';app.failRequest();await app.event('turn-form','submit');const failed=app.calls.filter(x=>x.path==='/api/turn').at(-1).payload;await app.event('turn-form','submit');assert.equal(app.calls.filter(x=>x.path==='/api/turn').at(-1).payload.request_id,failed.request_id,'Retry must reuse its idempotency key');await app.ready();await app.event('reveal-accept');
  assert.equal(app.nodes.reveal.disabled,false);assert.equal(app.trial.rounds.at(-1).ratings,null,'A new kept exchange does not overwrite the earlier saved rating');await app.rate();
  await app.event('return');assert.equal(app.trial.encounter,2);assert.equal(app.nodes['encounter-note'].textContent,'Purpose return');
  app.trial.attempts=18;const beforeRefresh=app.calls.length;await app.event('refresh-trial');
  assert.deepEqual(app.calls.slice(beforeRefresh).map(x=>x.path),['/api/state?trial='+app.trial.id],'Refresh only reads saved state');
  assert.equal(app.nodes.send.disabled,true);assert.equal(app.nodes.reveal.disabled,false,'The generation cap must not block revealing saved ratings');
  await app.event('reveal');assert.equal(app.nodes['turn-form'].hidden,true);assert.equal(app.nodes['save-rating'].disabled,true);assert.equal(app.nodes.revelation.hidden,false);assert.match(app.nodes.mapping.textContent,/Central author/);assert.match(app.nodes.inspection.textContent,/fictional interpretation/);
  await app.event('export');const exported=[...app.blobs.values()].find(x=>x.type==='application/json');assert(exported);assert(!(await exported.text()).includes('test-capability'),'Export must not contain the capability');
  app.listen().click();await wait();const pending=app.speech.at(-1);await app.event('delete');await app.event('delete-yes');pending.resolve();await wait();assert.equal(app.plays,1,'Deleting a trial must prevent late playback');assert.equal(app.trial,null);assert.equal(app.nodes.setup.hidden,false);
  assert(!source.includes('innerHTML'));assert(!source.includes('getUserMedia'));assert(!source.includes('localStorage.'));
  console.log('PASS: mocked comparison consent, identical paired input, pending/keep/discard flow, anonymous inspection boundary, unselected/N/A paired ratings, click-only audio cancellation, response-loss recovery, idempotent retry, reveal lock, export and deletion. No real browser, model, or audio tested.');
})().catch(error=>{console.error(error);process.exitCode=1;});
