const fs=require('fs'),vm=require('vm'),assert=require('assert');
class Element{
 constructor(tag,text){this.tag=tag;this.textContent=text;this.children=[];this.handlers={};this.checked=false;this.value='';}
 append(...c){this.children.push(...c);} after(){} replaceChildren(...c){this.children=c;}
 setAttribute(){} addEventListener(n,f){this.handlers[n]=f;} play(){return Promise.resolve();}
}
const all=[],nodes={},requests=[],track={enabled:true,stop(){this.stopped=true;}};
const make=(tag,text)=>{const e=new Element(tag,text);all.push(e);return e;};
let channel;
const context={console,JSON,Promise,Date,setTimeout:()=>1,clearTimeout(){},state:{lang:'en',room:'garden',view:'child'},window:{addEventListener(){}},document:{querySelectorAll:()=>[],addEventListener(){}},navigator:{mediaDevices:{getUserMedia:async()=>({getTracks:()=>[track],getAudioTracks:()=>[track]})}},
 el:make,$:id=>nodes[id]||(nodes[id]=make('div')),button:(label,handler)=>{const e=make('button',label);e.click=handler;return e;},Option:function(t,v){return {text:t,value:v};},load:async()=>{},
 api:async(path,body)=>{requests.push({path,body});if(path.endsWith('/profile'))return {profile:{mode:'adult_rehearsal',age:15,gender:'girl',language:'it',voice:'marin'}};if(path.endsWith('/status'))return {available:true};if(path.endsWith('/notes'))return {saved:[],pending:[],topics:[],previous_meetings:0};if(path.endsWith('/start'))return {session:'test-session',sdp:'test',expires_at:Date.now()/1000+300};return {confirmed:true};},
 RTCPeerConnection:class{addTrack(){}createDataChannel(){channel={readyState:'open',send(){},close(){}};return channel;}async createOffer(){return {sdp:'offer'};}async setLocalDescription(){}async setRemoteDescription(){}close(){} }
};
vm.createContext(context);vm.runInContext(fs.readFileSync(__dirname+'/static/voice.js','utf8'),context);
const flush=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
 await flush();
 const inputs=all.filter(e=>e.tag==='input'&&!e.id);assert.equal(inputs.length,4);
 all.find(e=>e.id==='profile-assent').checked=true;
 const [adult,build,automatic,noisy]=inputs;adult.checked=true;automatic.checked=true;noisy.checked=true;
 const start=all.find(e=>e.tag==='button'&&e.textContent==='Talk with Lumi');assert.equal(start.disabled,false);await start.click();
 assert.equal(track.enabled,false,'Noisy-room capture must start muted');
 assert.equal(requests.find(r=>r.path.endsWith('/start')).body.automatic_memory,true);
 assert.equal(requests.filter(r=>r.path.endsWith('/met')).length,0,'Negotiation is not a meeting');
 const mic=all.find(e=>e.id==='voice-mic');mic.click();assert.equal(track.enabled,true);mic.click();assert.equal(track.enabled,false);
 const audio=all.find(e=>e.tag==='audio');audio.handlers.playing();await flush();assert.equal(requests.filter(r=>r.path.endsWith('/met')).length,1);
 const stop=all.find(e=>e.id==='voice-stop');stop.click();assert.equal(track.stopped,true);assert.equal(mic.hidden,true);
 assert(requests.some(r=>r.path.endsWith('/stop')));
 console.log('PASS: mocked voice UI opt-in, noisy-room mute/toggle, playback meeting notification and microphone cleanup. No real browser/audio tested.');
})().catch(e=>{console.error(e);process.exitCode=1;});
