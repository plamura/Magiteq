// Synthetic transport events only: no browser, microphone, model, or API calls.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const source=fs.readFileSync(__dirname+'/static/voice.js','utf8');
const flush=async()=>{await new Promise(r=>setImmediate(r));await new Promise(r=>setImmediate(r));};
class Element{
 constructor(tag,text){this.tag=tag;this.textContent=text;this.children=[];this.handlers={};this.checked=false;this.value='';}
 append(...c){this.children.push(...c);}after(){}replaceChildren(...c){this.children=c;}
 setAttribute(){}addEventListener(n,f){this.handlers[n]=f;}play(){return Promise.resolve();}
}
async function harness(){
 const h={all:[],nodes:{},requests:[],sent:[],timers:new Map(),nextTimer:0,documentHandlers:{},windowHandlers:{},brief:{version:2,instructions:'Briefing two'},stopCount:0};
 h.track={enabled:true,stop(){h.stopCount++;}};
 const make=(tag,text)=>{const e=new Element(tag,text);h.all.push(e);return e;};
 h.tool=async()=>({confirmed:true});h.introduce=async()=>({stage:'lumi'});
 h.context={console,JSON,Promise,Date,state:{lang:'en',room:'garden',view:'child'},
  setTimeout(f,delay){const id=++h.nextTimer;h.timers.set(id,{f,delay});return id;},clearTimeout:id=>h.timers.delete(id),
  window:{addEventListener:(name,f)=>h.windowHandlers[name]=f},document:{hidden:false,querySelectorAll:()=>[],addEventListener:(name,f)=>h.documentHandlers[name]=f},
  navigator:{mediaDevices:{getUserMedia:async()=>({getTracks:()=>[h.track],getAudioTracks:()=>[h.track]})}},
  el:make,$:id=>h.nodes[id]||(h.nodes[id]=make('div')),button:(label,f)=>{const e=make('button',label);e.click=f;return e;},Option:function(text,value){return {text,value};},load:async()=>{},
  api:async(path,body)=>{
   h.requests.push({path,body});
   if(path.endsWith('/profile'))return {profile:{mode:'adult_rehearsal',age:9,gender:'girl',language:'en',voice:'marin'}};
   if(path.endsWith('/status'))return {available:true,story:true};
   if(path.endsWith('/character'))return {enabled:true,stage:'wizard',character:{version:1,soul:{},memories:[],mindset:{}}};
   if(path.endsWith('/briefing'))return h.brief;
   if(path.endsWith('/notes'))return {saved:[],pending:[],topics:[],previous_meetings:0};
   if(path.endsWith('/start'))return {actor:'wizard',character_revision:1,session:'synthetic-session',sdp:'test',expires_at:Date.now()/1000+300};
   if(path.endsWith('/tool'))return h.tool(body);
   if(path.endsWith('/introduce'))return h.introduce(body);
   return {confirmed:true};
  },
  RTCPeerConnection:class{
   constructor(){h.pc=this;this.connectionState='connected';this.closeCount=0;}
   addTrack(){}
   createDataChannel(){h.channel={readyState:'connecting',closeCount:0,send(data){h.sent.push(JSON.parse(data));},close(){this.closeCount++;this.readyState='closed';this.onclose?.();}};return h.channel;}
   async createOffer(){return {sdp:'offer'};}async setLocalDescription(){}
   async setRemoteDescription(){h.channel.readyState='open';h.channel.onopen();}
   close(){this.closeCount++;this.connectionState='closed';this.onconnectionstatechange?.();}
  }
 };
 vm.createContext(h.context);vm.runInContext(source,h.context);await flush();
 const [adult,,automatic]=h.all.filter(e=>e.tag==='input'&&!e.id);adult.checked=true;automatic.checked=true;
 h.all.find(e=>e.id==='profile-assent').checked=true;
 h.start=h.all.find(e=>e.tag==='button'&&e.textContent==='Talk with the Wizard');
 await h.start.click();
 h.dispatch=e=>h.channel.onmessage?.({data:JSON.stringify(e)});
 h.done=(status='completed',output=[],id='synthetic-response')=>h.dispatch({type:'response.done',response:{id,status,output}});
 h.dispatch({type:'response.created'});h.done();await flush();
 h.diag=()=>JSON.parse(h.all.find(e=>e.tag==='pre'&&e.textContent?.includes('briefing_sync')).textContent);
 h.runTimer=async delay=>{const entry=[...h.timers].find(([,v])=>v.delay===delay);assert(entry,`No ${delay}ms timer`);h.timers.delete(entry[0]);await entry[1].f();await flush();};
 h.updates=()=>h.sent.filter(e=>e.type==='session.update');
 h.replies=()=>h.sent.filter(e=>e.type==='response.create');
 h.tools=()=>h.requests.filter(r=>r.path.endsWith('/tool'));
 return h;
}
(async()=>{
 // Never commit a revision before acknowledgement; queue the next revision.
 const ack=await harness();await ack.runTimer(3000);
 assert.equal(ack.updates()[0].session.type,'realtime');assert.equal(ack.diag().briefing_version,1);
 assert.equal(ack.diag().briefing_sync,'awaiting_ack');
 ack.dispatch({type:'session.updated',session:{type:'realtime',instructions:'unrelated'}});
 assert.equal(ack.diag().briefing_version,1);
 ack.brief={version:3,instructions:'Briefing three'};await ack.runTimer(3000);assert.equal(ack.updates().length,1);
 ack.dispatch({type:'session.updated',session:{type:'realtime',instructions:'Briefing two'}});
 assert.equal(ack.diag().briefing_version,2);assert.equal(ack.updates().length,2);
 ack.dispatch({type:'session.updated',session:{type:'realtime',instructions:'Briefing three'}});
 assert.equal(ack.diag().briefing_version,3);assert.equal(ack.stopCount,0);

 // A request validation error must not close audio or stop background memory.
 const rejected=await harness();await rejected.runTimer(3000);
 rejected.dispatch({type:'error',error:{type:'invalid_request_error',code:'missing_required_parameter',param:'session.type',event_id:rejected.updates()[0].event_id,message:'PRIVATE TRANSCRIPT MUST NEVER BE LOGGED'}});
 assert.equal(rejected.stopCount,0);assert.equal(rejected.diag().briefing_version,1);assert.equal(rejected.diag().briefing_sync,'update_rejected');
 assert(!JSON.stringify(rejected.diag()).includes('PRIVATE'));
 rejected.dispatch({type:'conversation.item.input_audio_transcription.completed',item_id:'user-1',transcript:'Synthetic interest'});await flush();
 assert(rejected.requests.some(r=>r.path.endsWith('/observe')));
 rejected.brief={version:4,instructions:'New revision'};await rejected.runTimer(3000);assert.equal(rejected.updates().length,1,'Rejected update must not retry every poll');

 const malformed=await harness();malformed.brief={version:2,instructions:{untrusted:'not a string'}};await malformed.runTimer(3000);
 assert.equal(malformed.diag().briefing_sync,'invalid_briefing');assert.equal(malformed.stopCount,0);assert.equal(malformed.updates().length,0);
 const timeout=await harness();await timeout.runTimer(3000);await timeout.runTimer(6000);
 assert.equal(timeout.diag().briefing_sync,'ack_timeout');assert.equal(timeout.diag().briefing_version,1);assert.equal(timeout.stopCount,0);
 await timeout.runTimer(3000);assert.equal(timeout.updates().length,1);

 // Generation and playback are separate; neither may be interrupted by a brief.
 const busy=await harness();busy.dispatch({type:'response.created'});await busy.runTimer(3000);
 busy.dispatch({type:'output_audio_buffer.stopped'});assert.equal(busy.updates().length,0,'Playback stop is not generation completion');
 busy.done();await flush();assert.equal(busy.updates().length,1);
 const speaking=await harness();speaking.dispatch({type:'input_audio_buffer.speech_started'});await speaking.runTimer(3000);assert.equal(speaking.updates().length,0);
 speaking.dispatch({type:'input_audio_buffer.speech_stopped'});speaking.dispatch({type:'response.created'});speaking.done();await flush();assert.equal(speaking.updates().length,1);

 // A VAD/client response.create race is recoverable and must not retry in a loop.
 const race=await harness(),replyCount=race.replies().length;
 race.dispatch({type:'error',error:{type:'invalid_request_error',code:'conversation_already_has_active_response',message:'Ignored provider prose'}});
 assert.equal(race.stopCount,0);assert.equal(race.replies().length,replyCount);
 race.dispatch({type:'response.created'});race.done();await flush();assert.equal(race.replies().length,replyCount);
 race.dispatch({type:'error',error:{type:'invalid_request_error',code:'unsafe prose with details',param:'private value',message:'not diagnostic'}});
 assert.equal(race.diag().error.code,'unspecified');assert.equal(race.diag().error.param,'unspecified');assert.equal(race.stopCount,0);

 // No second response.create while a different generation is already running.
 const contention=await harness();let resolveTool;contention.tool=()=>new Promise(r=>resolveTool=r);
 const call={type:'function_call',name:'read_context',call_id:'read-1',arguments:'{}'};
 contention.done('completed',[call]);await flush();contention.dispatch({type:'response.created'});
 const before=contention.replies().length;resolveTool({context:'synthetic'});await flush();assert.equal(contention.replies().length,before);
 contention.done();await flush();assert.equal(contention.replies().length,before+1);
 const playback=await harness();playback.dispatch({type:'response.created'});const beforePlayback=playback.replies().length;
 playback.done('completed',[{type:'message',role:'assistant',id:'audio-1',content:[{type:'audio',transcript:'A synthetic short acknowledgement'}]},call]);await flush();
 assert.equal(playback.replies().length,beforePlayback,'Tool follow-up must wait for buffered audio to finish');
 playback.dispatch({type:'output_audio_buffer.stopped'});assert.equal(playback.replies().length,beforePlayback+1);

 // Incomplete generations never perform actions; a safety pause still executes.
 const cancelled=await harness();const action={type:'function_call',name:'offer_introduction',call_id:'intro-1',arguments:JSON.stringify({visitor_detail:'Enjoys trees',shared_possibility:'Compare tree drawings',lumi_introduction:'Lumi likes drawing a tree she remembers.'})};
 cancelled.done('cancelled',[action]);cancelled.done('failed',[{...action,call_id:'intro-2'}]);await flush();assert.equal(cancelled.tools().length,0);
 cancelled.done('completed',[{...action,call_id:'intro-3'}]);cancelled.dispatch({type:'input_audio_buffer.speech_started'});await flush();assert.equal(cancelled.tools().length,0,'Interruption epoch must prevent action');
 cancelled.tool=async()=>({stop_session:true});cancelled.done('cancelled',[{...action,name:'pause_for_identity',call_id:'pause-1',arguments:'{}'}]);cancelled.dispatch({type:'input_audio_buffer.speech_started'});await flush();
 assert.equal(cancelled.tools().length,1);assert.equal(cancelled.diag().end,'identity_check');assert.equal(cancelled.stopCount,1);

 // Transient disconnection can recover; a failed transport or closed channel ends.
 const recovered=await harness();recovered.pc.connectionState='disconnected';recovered.pc.onconnectionstatechange();assert.equal(recovered.stopCount,0);
 recovered.pc.connectionState='connected';recovered.pc.onconnectionstatechange();assert(![...recovered.timers.values()].some(t=>t.delay===8000));assert.equal(recovered.stopCount,0);
 recovered.pc.connectionState='disconnected';recovered.pc.onconnectionstatechange();await recovered.runTimer(8000);assert.equal(recovered.diag().end,'connection_lost');assert.equal(recovered.stopCount,1);
 assert.equal(recovered.pc.closeCount,1);assert.equal(recovered.channel.closeCount,1);assert.equal(recovered.timers.size,0);
 const failed=await harness();const lateCallback=failed.pc.onconnectionstatechange;failed.pc.connectionState='failed';lateCallback();lateCallback();assert.equal(failed.stopCount,1);
 const closed=await harness();closed.channel.onclose();assert.equal(closed.stopCount,1);assert.equal(closed.requests.filter(r=>r.path.endsWith('/start')).length,1,'No automatic microphone restart');
 const hidden=await harness();hidden.context.document.hidden=true;hidden.documentHandlers.visibilitychange();assert.equal(hidden.diag().end,'page_hidden');assert.equal(hidden.stopCount,1);
 // A permanent introduction failure must not lock the start button forever.
 const expired=await harness();expired.tool=async()=>({offer_introduction:true});
 expired.done('completed',[{type:'function_call',name:'offer_introduction',call_id:'expired-offer',arguments:JSON.stringify({visitor_detail:'Enjoys trees',shared_possibility:'Compare tree drawings',lumi_introduction:'Lumi likes noticing unusual leaves.'})}]);await flush();
 expired.introduce=async()=>{throw new Error('introduction_unavailable');};
 const visitExpired=expired.all.find(e=>e.id==='voice-visit-lumi');await visitExpired.click();await flush();
 assert.equal(expired.start.disabled,false,'Expired offer must allow a new manual call');assert.equal(visitExpired.hidden,true);
 assert.equal(expired.stopCount,1);assert.equal(expired.requests.filter(r=>r.path.endsWith('/start')).length,1);
 assert(expired.all.some(e=>e.textContent?.includes('start a new conversation')));
 console.log('PASS: synthetic Realtime update schema/ack/failure, sanitized diagnostics, generation/VAD races, cancelled actions, safety pause, disconnection recovery, shutdown and no automatic microphone restart. No real browser/audio/API tested.');
})().catch(e=>{console.error(e);process.exitCode=1;});
