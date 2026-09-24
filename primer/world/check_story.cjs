const fs=require('fs'),vm=require('vm'),assert=require('assert');
class Element{
 constructor(tag,text){this.tag=tag;this.textContent=text;this.children=[];this.handlers={};this.checked=false;this.value='';}
 append(...c){this.children.push(...c);} after(){} replaceChildren(...c){this.children=c;}
 setAttribute(){} addEventListener(n,f){this.handlers[n]=f;} play(){return Promise.resolve();}
}
const all=[],nodes={},requests=[],track={enabled:true,stop(){this.stopped=true;}};
const make=(tag,text)=>{const e=new Element(tag,text);all.push(e);return e;};
let channel;const timers=[],sent=[];let stage='wizard',introAttempts=0;
const context={console,JSON,Promise,Date,setTimeout:f=>{timers.push(f);return timers.length;},clearTimeout(){},state:{lang:'en',room:'garden',view:'child'},window:{addEventListener(){}},document:{querySelectorAll:()=>[],addEventListener(){}},navigator:{mediaDevices:{getUserMedia:async()=>({getTracks:()=>[track],getAudioTracks:()=>[track]})}},
 el:make,$:id=>nodes[id]||(nodes[id]=make('div')),button:(label,handler)=>{const e=make('button',label);e.click=handler;return e;},Option:function(t,v){return {text:t,value:v};},load:async()=>{},
 api:async(path,body)=>{requests.push({path,body});if(path.endsWith('/profile'))return {profile:{mode:'adult_rehearsal',age:9,gender:'girl',language:'it',voice:'marin'}};if(path.endsWith('/status'))return {available:true,story:true};if(path.endsWith('/character'))return {enabled:true,stage,character:{version:1,soul:{},memories:[],mindset:{}}};if(path.endsWith('/briefing'))return {version:2,instructions:'safe actor briefing'};if(path.endsWith('/tool'))return {offer_introduction:true};if(path.endsWith('/introduce')){if(++introAttempts===1)throw new Error('memory_busy');stage='lumi';return {stage};}if(path.endsWith('/notes'))return {saved:[],pending:[],topics:[],previous_meetings:0};if(path.endsWith('/start'))return {actor:stage,character_revision:1,session:'test-session',sdp:'test',expires_at:Date.now()/1000+300};return {confirmed:true};},
 RTCPeerConnection:class{addTrack(){}createDataChannel(){channel={readyState:'open',send(data){sent.push(JSON.parse(data));},close(){}};return channel;}async createOffer(){return {sdp:'offer'};}async setLocalDescription(){}async setRemoteDescription(){}close(){} }
};
vm.createContext(context);vm.runInContext(fs.readFileSync(__dirname+'/static/voice.js','utf8'),context);
const flush=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
 await flush();
 const inputs=all.filter(e=>e.tag==='input'&&!e.id);assert.equal(inputs.length,4);
 all.find(e=>e.id==='profile-assent').checked=true;
 const [adult,build,automatic,noisy]=inputs;adult.checked=true;automatic.checked=true;noisy.checked=true;
 const start=all.find(e=>e.tag==='button'&&e.textContent==='Talk with the Wizard');assert.equal(start.disabled,false);await start.click();
 assert.equal(track.enabled,false,'Noisy-room capture must start muted');
 assert.equal(requests.find(r=>r.path.endsWith('/start')).body.automatic_memory,true);
 assert.equal(requests.filter(r=>r.path.endsWith('/met')).length,0,'Negotiation is not a meeting');
 const mic=all.find(e=>e.id==='voice-mic');mic.click();assert.equal(track.enabled,true);mic.click();assert.equal(track.enabled,false);
 const audio=all.find(e=>e.tag==='audio');audio.handlers.playing();await flush();assert.equal(requests.filter(r=>r.path.endsWith('/met')).length,1);
 const dispatch=e=>channel.onmessage({data:JSON.stringify(e)});
 dispatch({type:'conversation.item.input_audio_transcription.completed',item_id:'u1',transcript:'I like trees'});
 dispatch({type:'response.created'});
 dispatch({type:'response.done',response:{id:'r1',status:'cancelled',output:[{type:'message',role:'assistant',id:'a0',content:[{transcript:'Never retain cancelled'}]}]}});
 dispatch({type:'response.created'});
 dispatch({type:'response.done',response:{id:'r2',status:'completed',output:[{type:'message',role:'assistant',id:'a1',content:[{transcript:'There is a tree nearby'}]}]}});
 await flush();
 const observed=requests.filter(r=>r.path.endsWith('/observe'));assert.equal(observed.length,2);assert.equal(observed[0].body.event_id,'user:u1');assert.equal(observed[1].body.event_id,'assistant:a1');
 // Briefing poll is third scheduled callback (connection timeout, poll, expiry).
 await timers[1]();assert(!sent.some(e=>e.type==='session.update'),'No update while assistant audio may still play');
 dispatch({type:'output_audio_buffer.stopped'});assert(sent.some(e=>e.type==='session.update'&&e.session.type==='realtime'&&e.session.instructions==='safe actor briefing'));
 dispatch({type:'session.updated',session:{type:'realtime',instructions:'safe actor briefing'}});
 dispatch({type:'response.done',response:{status:'completed',output:[{type:'function_call',name:'offer_introduction',call_id:'c1',arguments:JSON.stringify({visitor_detail:'Enjoys trees',shared_possibility:'Compare drawings of a favorite tree',lumi_introduction:'Lumi keeps a drawing of an orange tree and likes seeing how others draw.'})}]}});
 await flush();await flush();
 const visit=all.find(e=>e.id==='voice-visit-lumi');assert.equal(visit.hidden,false);await visit.click();assert.equal(track.stopped,true);assert.equal(context.state.room,'garden');assert.equal(visit.disabled,false,'Pending observer must allow introduction retry after microphone stops');await visit.click();assert.equal(context.state.room,'lumi_house');
 assert(requests.some(r=>r.path.endsWith('/introduce')&&r.body.accepted===true));assert.equal(requests.filter(r=>r.path.endsWith('/start')).length,1,'Visiting must not reopen microphone');
 const panel=all.find(e=>e.tag==='section'&&e.children.some(c=>c===start));assert.equal(panel.hidden,false,'Voice panel remains visible in Lumi house');
 assert.equal(start.textContent,'Talk with Lumi');
 console.log('PASS: mocked story adult setup, completed transcript queue, deferred briefing, explicit introduction with microphone shutdown, house visibility. No real browser/audio tested.');
})().catch(e=>{console.error(e);process.exitCode=1;});
