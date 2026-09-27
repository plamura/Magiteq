/* Synthetic lifecycle checks. No live browser, microphone, model or audio device. */
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const {PCMPlayer,VoiceRuntime,words}=require('./static/author_voice.js');
const source=fs.readFileSync(__dirname+'/static/author_voice.js','utf8');
const html=fs.readFileSync(__dirname+'/static/author_voice.html','utf8');
const flush=async()=>{for(let i=0;i<16;i++)await new Promise(resolve=>setImmediate(resolve));};
const deferred=()=>{let resolve,reject;const promise=new Promise((yes,no)=>{resolve=yes;reject=no;});return {promise,resolve,reject};};
function clock(){let current=1000,id=0;const tasks=new Map();return {now:()=>current,tasks,setTimeout(fn,delay){tasks.set(++id,{fn,at:current+delay});return id;},clearTimeout(id){tasks.delete(id);},advance(ms){const end=current+ms;let count=0;while(true){const next=[...tasks].filter(([,task])=>task.at<=end).sort((a,b)=>a[1].at-b[1].at)[0];if(!next)break;if(++count>2000)throw new Error('Timer loop');current=next[1].at;tasks.delete(next[0]);next[1].fn();}current=end;}};}
function contextFor(time){
  const context={destination:{},nodes:[],closed:false,state:'running',get currentTime(){return time.now()/1000;},resume:async()=>{},close:async()=>{context.closed=true;context.state='closed';},createBuffer(channels,length,rate){assert.equal(channels,1);assert.equal(rate,24000);return {length,duration:length/rate,copyToChannel(samples,channel){assert.equal(channel,0);this.samples=[...samples];}};},createBufferSource(){const node={onended:null,stopped:0,disconnected:0,connect(){},disconnect(){this.disconnected++;},start(at){this.at=at;this.endTimer=time.setTimeout(()=>this.onended?.(),Math.max(0,(at-context.currentTime+this.buffer.duration)*1000));},stop(){this.stopped++;time.clearTimeout(this.endTimer);this.onended?.();}};context.nodes.push(node);return node;}};return context;
}
function harness(options={}){
  const time=clock(),calls=[],events=[],contexts=[],peers=[],tracks=[],polls=[],starts=[];let turns=0,uuid=0,mediaCalls=0;
  const media=()=>{const track={enabled:true,stopped:0,stop(){this.stopped++;}};tracks.push(track);return {getTracks:()=>[track],getAudioTracks:()=>[track]};};
  const makePeer=()=>{const dc={onmessage:null,readyState:'connecting',closed:false,open(){this.readyState='open';this.onopen?.();},close(){this.closed=true;this.readyState='closed';this.onclose?.();},send(){throw new Error('Client must not generate character responses');}};const peer={connectionState:'new',remote:[],closed:false,dc,addTrack(){},createDataChannel(name){assert.equal(name,'oai-events');return dc;},createOffer:async()=>({type:'offer',sdp:'synthetic-offer'}),async setLocalDescription(value){this.localDescription=value;},async setRemoteDescription(value){this.remote.push(value);if(!options.holdChannel){this.connectionState='connected';dc.open();}if(options.remoteDeferred)await options.remoteDeferred.promise;},close(){this.closed=true;this.connectionState='closed';this.onconnectionstatechange?.();}};peers.push(peer);return peer;};
  const api=async(path,body,settings={})=>{
    calls.push({path,body,settings});
    if(path==='/api/start'){starts.push(body);if(options.startDeferred)return options.startDeferred.promise;return {session:'session-1',sdp:'synthetic-answer',state:{id:'trial-1',actor:'wizard'},expires_at:Date.now()/1000+300};}
    if(path.startsWith('/api/events?')){const item=deferred();polls.push(item);settings.signal?.addEventListener('abort',()=>item.reject(new Error('aborted')),{once:true});return item.promise;}
    if(path==='/api/turn'){if(options.turnDeferred)return options.turnDeferred.promise;return {turn:'turn-'+(++turns)};}
    if(['/api/ack','/api/interrupt','/api/stop','/api/stop_pending'].includes(path))return {};
    throw new Error('Unexpected route '+path);
  };
  const runtime=new VoiceRuntime({api,now:time.now,timers:time,audioContext:()=>{const context=contextFor(time);if(options.audioSuspended)context.state='suspended';if(options.resume)context.resume=()=>options.resume(context);contexts.push(context);return context;},getMedia:async constraints=>{mediaCalls++;assert.equal(constraints.video,false);assert.equal(constraints.audio.echoCancellation,true);assert.equal(constraints.audio.noiseSuppression,true);if(options.mediaError)throw options.mediaError;return options.mediaDeferred?options.mediaDeferred.promise:media();},peer:makePeer,uuid:()=>String(++uuid),event:(type,value)=>events.push({type,value})});
  const start=async()=>{await runtime.start('trial-1',{adult:true,fictional:true,retain:true});await flush();};
  function speechStart(id){runtime.input({type:'input_audio_buffer.speech_started',item_id:id});}
  function speechStop(id){runtime.input({type:'input_audio_buffer.speech_stopped',item_id:id});runtime.input({type:'input_audio_buffer.committed',item_id:id});}
  function final(id,text){runtime.input({type:'conversation.item.input_audio_transcription.completed',item_id:id,transcript:text});}
  async function utterance(id,text){speechStart(id);speechStop(id);final(id,text);time.advance(161);await flush();return calls.filter(call=>call.path==='/api/turn').at(-1);}
  let eventId=0;
  async function output(...items){assert(polls.length);polls.shift().resolve({events:items.map(item=>({id:++eventId,...item})),closed:false});await flush();}
  return {runtime,time,calls,events,contexts,peers,tracks,polls,starts,media,start,speechStart,speechStop,final,utterance,output,get mediaCalls(){return mediaCalls;}};
}
const pcm=seconds=>Buffer.alloc(Math.round(seconds*24000)*2).toString('base64');

function uiHarness({hasKey=true,audioSuspended=false}={}){
  const nodes={},all=[],calls=[],handlers={},windowHandlers={},timers=clock(),audioContexts=[];let trial=null,startCalls=0;
  let browserGlobal;
  // Web IDL accepts a bare call or Window receiver, not an arbitrary clock object.
  function nativeSetTimeout(fn,ms){if(this!==undefined&&this!==browserGlobal)throw new TypeError('Illegal invocation');return timers.setTimeout(fn,ms);}
  function nativeClearTimeout(id){if(this!==undefined&&this!==browserGlobal)throw new TypeError('Illegal invocation');return timers.clearTimeout(id);}
  class Element{
    constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.dataset={};this.attrs={};this.handlers={};this.text='';this.value='';this.hidden=false;this.disabled=false;this.checked=false;all.push(this);}
    set id(value){this._id=value;nodes[value]=this;}get id(){return this._id;}
    set textContent(value){this.text=String(value);this.children=[];}get textContent(){return this.text+this.children.map(child=>child.textContent).join('');}
    set innerHTML(_){throw new Error('Unsafe HTML sink');}
    append(...children){this.children.push(...children);for(const child of children)child.parent=this;if(this.tagName==='SELECT'&&this.children.length===children.length)this.value=children[0]?.value||'';}
    replaceChildren(...children){this.children=[];this.text='';this.append(...children);}
    setAttribute(name,value){this.attrs[name]=String(value);}addEventListener(type,fn){(this.handlers[type]??=[]).push(fn);}
    async emit(type,event={}){for(const fn of this.handlers[type]||[])await fn({preventDefault(){},target:this,...event});}
    click(){return this.emit('click');}remove(){if(this.parent)this.parent.children=this.parent.children.filter(child=>child!==this);}scrollIntoView(){}focus(){}setPointerCapture(){}
  }
  const body=new Element('body');
  for(const match of html.matchAll(/<([a-z][a-z0-9]*)\b([^>]*)>/g)){const [,tag,attrs]=match,id=attrs.match(/\bid="([^"]+)"/),i18n=attrs.match(/data-i18n="([^"]+)"/);if(!id&&!i18n)continue;const node=new Element(tag);if(id)node.id=id[1];if(i18n)node.dataset.i18n=i18n[1];node.hidden=/\bhidden\b/.test(attrs);body.append(node);}
  nodes.age.value='9';nodes.gender.value='girl';nodes.voice.value='marin';nodes.language.value='it';
  const document={body,hidden:false,documentElement:{lang:'it'},getElementById:id=>nodes[id],querySelectorAll:selector=>selector==='[data-i18n]'?all.filter(node=>node.dataset.i18n):[],createElement:tag=>new Element(tag),addEventListener(type,fn){handlers[type]=fn;}};
  const answer=value=>({ok:true,json:async()=>structuredClone(value)});
  const fetch=async(path,options)=>{
    assert.equal(options.headers.Authorization,'Bearer local-capability');assert(!path.includes('local-capability'));
    const body=options.body?JSON.parse(options.body):undefined;calls.push({path,body});
    if(path==='/api/config')return answer({available:true,model:'gpt-5.4',version:'synthetic',max_turns:40,trials:trial?[{id:trial.id,...trial.profile}]:[]});
    if(path==='/api/new'){assert.equal(body.adult,true);assert.equal(body.fictional,true);assert.equal(body.retain,true);trial={id:'trial-ui',profile:body,actor:'wizard',encounter:1,turn_count:0,max_turns:40,transcript:[],active:false};return answer({state:trial});}
    if(path==='/api/start'){startCalls++;return new Promise(()=>{});}
    if(path.startsWith('/api/state?'))return answer(trial);
    if(path==='/api/encounter'){trial.actor='lumi';return answer(trial);}
    if(path==='/api/stop'||path==='/api/stop_pending')return answer({});
    throw new Error('Unexpected UI route '+path);
  };
  const mic={enabled:true,stopped:false,stop(){this.stopped=true;}},peer={addTrack(){},createDataChannel(){return {close(){}};},createOffer:async()=>({sdp:'offer'}),async setLocalDescription(value){this.localDescription=value;},close(){}};
  const context={console,document,location:{hash:hasKey?'#key=local-capability':''},URLSearchParams,URL,Blob,AbortController,crypto:{randomUUID:()=> 'request'},navigator:{mediaDevices:{getUserMedia:async()=>({getTracks:()=>[mic],getAudioTracks:()=>[mic]})}},AudioContext:function(){const audio=contextFor(timers);if(audioSuspended){audio.state='suspended';audio.resume=()=>new Promise(()=>{});}audioContexts.push(audio);return audio;},RTCPeerConnection:function(){return peer;},fetch,performance:{now:timers.now},setTimeout:nativeSetTimeout,clearTimeout:nativeClearTimeout,atob,addEventListener(type,fn){windowHandlers[type]=fn;}};
  vm.createContext(context);browserGlobal=vm.runInContext('globalThis',context);vm.runInContext(source,context);
  return {nodes,calls,document,handlers,windowHandlers,mic,audioContexts,get starts(){return startCalls;},get trial(){return trial;},async event(id,type='click',event={}){await nodes[id].emit(type,event);await flush();}};
}

// An unresolved mock promise must fail the check, not let Node exit successfully.
const watchdog=setTimeout(()=>{console.error('FAIL: author-voice check stalled at an unresolved operation');process.exitCode=1;},10000);
(async()=>{
  // Exercise the PCM default timer adapter too: production uses Window methods,
  // whereas injected fake clocks and Node timers allow a plain-object receiver.
  const nativeClock=clock();let nativeGlobal;
  const nativeScope={module:{exports:{}},atob,performance:{now:nativeClock.now},
    setTimeout(fn,ms){if(this!==undefined&&this!==nativeGlobal)throw new TypeError('Illegal invocation');return nativeClock.setTimeout(fn,ms);},
    clearTimeout(id){if(this!==undefined&&this!==nativeGlobal)throw new TypeError('Illegal invocation');return nativeClock.clearTimeout(id);}};
  vm.createContext(nativeScope);nativeGlobal=vm.runInContext('globalThis',nativeScope);vm.runInContext(source,nativeScope,{filename:'author_voice.js'});
  const NativePCM=nativeScope.module.exports.PCMPlayer;let firstPlayback=0,completedPlayback=0;
  const playback=new NativePCM(contextFor(nativeClock),{first:()=>firstPlayback++,complete:()=>completedPlayback++});playback.push(pcm(.1),0);playback.finish();nativeClock.advance(200);assert.equal(firstPlayback,1);assert.equal(completedPlayback,1);
  const cancelledPlayback=new NativePCM(contextFor(nativeClock),{first:()=>firstPlayback++});cancelledPlayback.push(pcm(.1),0);cancelledPlayback.cancel();nativeClock.advance(200);assert.equal(firstPlayback,1,'Cancellation clears the native first-playback timer');

  // A blocked or rejected playback resume must not hide the permission request.
  for(const rejection of [false,true]){
    const audio=harness({audioSuspended:true,resume:()=>rejection?Promise.reject(new Error('gesture_required')):new Promise(()=>{})});
    const starting=audio.start();assert.equal(audio.mediaCalls,1,'Permission is requested in the initial click');await flush();
    assert.equal(audio.runtime.startStage,'audio_starting');assert.equal(audio.starts.length,0,'Do not pay for a connection before local playback is ready');assert.equal(audio.tracks[0].enabled,false);
    const context=audio.contexts[0];context.resume=async()=>{context.state='running';context.onstatechange?.();};
    audio.runtime.resumeAudio();audio.runtime.resumeAudio();await starting;assert(audio.runtime.active);assert.equal(audio.starts.length,1,'Repeated audio-enable clicks cannot duplicate starts');await audio.runtime.stop();
  }
  const silent=harness({audioSuspended:true,resume:()=>new Promise(()=>{})});const startingSilent=silent.start();await flush();silent.time.advance(20001);await startingSilent;assert.equal(silent.runtime.lastStartup.error,'audio_start_timeout');assert.equal(silent.starts.length,0);assert(silent.tracks[0].stopped);assert(silent.contexts[0].closed);

  // Permission can be ignored, denied, unavailable or granted after cancellation.
  const permission=deferred(),ignored=harness({mediaDeferred:permission});const startingIgnored=ignored.start();await flush();ignored.time.advance(30001);await startingIgnored;assert.equal(ignored.runtime.lastStartup.error,'microphone_permission_timeout');assert.equal(ignored.starts.length,0);const grant=ignored.media();permission.resolve(grant);await flush();assert(ignored.tracks[0].stopped);assert.equal(ignored.runtime.active,false);
  for(const [name,code] of [['NotAllowedError','microphone_denied'],['NotFoundError','microphone_missing'],['NotReadableError','microphone_busy']]){
    const denied=harness({mediaError:Object.assign(new Error('browser detail'),{name})});await denied.start();assert.equal(denied.runtime.lastStartup.error,code);assert.equal(denied.starts.length,0);assert(denied.contexts[0].closed);
  }
  const privateError={name:'TypeError',message:'SYNTHETIC_PRIVATE_DETAIL',stack:'TypeError: SYNTHETIC_PRIVATE_DETAIL\n at http://127.0.0.1:9000/author_voice.js:93:27\nSYNTHETIC_PRIVATE_DETAIL'};
  const diagnostic=harness({mediaError:privateError});await diagnostic.start();assert.equal(diagnostic.runtime.lastStartup.exception_name,'TypeError');assert.deepEqual(diagnostic.runtime.lastStartup.code_location,{line:93,column:27});assert.equal(diagnostic.runtime.lastStartup.elapsed_ms,0);assert(!JSON.stringify(diagnostic.runtime.lastStartup).includes('SYNTHETIC_PRIVATE_DETAIL'));assert(!JSON.stringify(diagnostic.runtime.lastStartup).includes('127.0.0.1'));
  const unknownError=harness({mediaError:{name:'SYNTHETIC_PRIVATE_DETAIL',message:'SYNTHETIC_PRIVATE_DETAIL'}});await unknownError.start();assert.equal(unknownError.runtime.lastStartup.exception_name,'UnknownError');assert(!JSON.stringify(unknownError.runtime.lastStartup).includes('SYNTHETIC_PRIVATE_DETAIL'));

  // An SDP response alone must never announce listening or enable the track.
  const opening=harness({holdChannel:true});const startingOpening=opening.start();await flush();assert.equal(opening.runtime.startStage,'transport_connecting');assert.equal(opening.runtime.active,false);assert.equal(opening.tracks[0].enabled,false);assert.equal(opening.polls.length,0);opening.peers[0].dc.open();await startingOpening;assert(opening.runtime.active);assert.equal(opening.tracks[0].enabled,true);await opening.runtime.stop();
  // The channel may open before setRemoteDescription resolves: do not miss it.
  const remote=deferred(),earlyOpen=harness({remoteDeferred:remote});const startingEarly=earlyOpen.start();await flush();assert.equal(earlyOpen.peers[0].dc.readyState,'open');assert.equal(earlyOpen.runtime.active,false);remote.resolve();await startingEarly;assert(earlyOpen.runtime.active);await earlyOpen.runtime.stop();
  const blocked=harness({holdChannel:true});const startingBlocked=blocked.start();await flush();blocked.time.advance(15001);await startingBlocked;assert.equal(blocked.runtime.lastStartup.error,'transport_timeout');assert.equal(blocked.runtime.lastStartup.channel_state,'connecting');assert(blocked.tracks[0].stopped);assert(blocked.peers[0].closed);assert(blocked.calls.some(call=>call.path==='/api/stop'&&call.body.session==='session-1'));
  const failed=harness({holdChannel:true});const startingFailed=failed.start();await flush();failed.peers[0].dc.onmessage({data:JSON.stringify({type:'error',error:{message:'Never display a raw provider body'}})});await startingFailed;assert.equal(failed.runtime.lastStartup.error,'transcription_failed');assert(failed.tracks[0].stopped);assert(!JSON.stringify(failed.runtime.lastStartup).includes('provider body'));

  // Service waits are bounded too, even when a local request ignores abort.
  const service=deferred(),waitingService=harness({startDeferred:service});const startingService=waitingService.start();await flush();waitingService.time.advance(48001);await startingService;assert.equal(waitingService.runtime.lastStartup.error,'service_timeout');assert(waitingService.tracks[0].stopped);service.resolve({session:'late-timeout-session',sdp:'late'});await flush();assert(waitingService.calls.some(call=>call.path==='/api/stop'&&call.body.session==='late-timeout-session'));assert.equal(waitingService.runtime.active,false);
  const resume=deferred(),stoppedAudio=harness({audioSuspended:true,resume:()=>resume.promise});const startingAudio=stoppedAudio.start();await flush();await stoppedAudio.runtime.stop();resume.resolve();await startingAudio;assert.equal(stoppedAudio.starts.length,0);assert.equal(stoppedAudio.runtime.active,false);assert(stoppedAudio.contexts[0].closed);

  // Cancellation while device permission is open must close a late microphone.
  const mediaDeferred=deferred(),lateMic=harness({mediaDeferred});const startingMic=lateMic.runtime.start('trial-1',{adult:true,fictional:true,retain:true});await flush();await lateMic.runtime.stop();const lateStream=lateMic.media();mediaDeferred.resolve(lateStream);await startingMic;await flush();assert.equal(lateMic.tracks[0].stopped,1);assert.equal(lateMic.starts.length,0);assert(lateMic.contexts[0].closed);assert(lateMic.calls.some(call=>call.path==='/api/stop_pending'&&call.body.start_id));

  // A late SDP answer can only be closed; it may never resurrect the session.
  const startDeferred=deferred(),late=harness({startDeferred});const starting=late.runtime.start('trial-1',{adult:true,fictional:true,retain:true});await flush();assert.equal(late.starts.length,1);await late.runtime.stop();assert(late.calls.some(call=>call.path==='/api/stop_pending'&&call.body.start_id===late.starts[0].start_id),'Cancellation identifies an in-flight start before its SDP answer arrives');startDeferred.resolve({session:'late-session',sdp:'late-answer'});await starting;await flush();assert.equal(late.runtime.active,false);assert.equal(late.peers[0].remote.length,0);assert(late.peers[0].closed);assert(late.tracks[0].stopped);assert(late.calls.some(call=>call.path==='/api/stop'&&call.body.session==='late-session'));

  const app=harness();await app.start();assert(app.runtime.active);assert.equal(app.calls.filter(call=>call.path==='/api/turn').length,0,'Start must not generate a greeting');assert.equal(app.tracks[0].enabled,true);
  app.runtime.setNoisy(true);assert.equal(app.tracks[0].enabled,false);app.runtime.hold(true);assert.equal(app.tracks[0].enabled,true);app.runtime.hold(false);assert.equal(app.tracks[0].enabled,false);app.runtime.setNoisy(false);app.runtime.setMuted(true);assert.equal(app.tracks[0].enabled,false);app.runtime.setMuted(false);

  // Transcription finals may arrive out of order; committed order is preserved.
  app.speechStart('one');app.speechStop('one');app.speechStart('two');app.speechStop('two');app.final('two','Then I found a shell.');app.time.advance(161);await flush();assert.equal(app.calls.filter(call=>call.path==='/api/turn').length,0);app.final('one','I built a boat.');app.time.advance(161);await flush();assert.equal(app.calls.filter(call=>call.path==='/api/turn').at(-1).body.text,'I built a boat. Then I found a shell.');
  app.final('one','duplicate');app.time.advance(161);await flush();assert.equal(app.calls.filter(call=>call.path==='/api/turn').length,1);

  // No completion acknowledgement until both audio_end and device-node completion.
  await app.output({type:'line',turn:'turn-1',actor:'wizard',text:'<img src=x> A shell with a door?'},{type:'audio',turn:'turn-1',seq:0,pcm:pcm(.1)});
  app.time.advance(200);await flush();assert.equal(app.calls.filter(call=>call.path==='/api/ack').length,0,'An exhausted queue is not an audio_end event');
  await app.output({type:'audio_end',turn:'turn-1'});await flush();const completed=app.calls.filter(call=>call.path==='/api/ack');assert.equal(completed.length,1);assert.equal(completed[0].body.status,'completed');assert(completed[0].body.first_audio_ms>=0);
  const before=app.events.filter(event=>event.type==='caption').length;app.speechStart('three');await flush();assert.equal(app.events.filter(event=>event.type==='caption').length,before,'A completed line must not later become interrupted');assert.equal(app.calls.filter(call=>call.path==='/api/ack').length,1);

  app.speechStop('three');app.final('three','It is a secret door.');app.time.advance(161);await flush();
  await app.output({type:'line',turn:'turn-2',actor:'wizard',text:'Perhaps it opens only when—'},{type:'audio',turn:'turn-2',seq:0,pcm:pcm(1)});app.time.advance(80);await flush();
  const playingNode=app.contexts[0].nodes.at(-1);app.speechStart('four');await flush();assert.equal(playingNode.stopped,1);assert.equal(playingNode.onended,null);const interrupted=app.calls.filter(call=>call.path==='/api/ack').at(-1);assert.equal(interrupted.body.status,'interrupted');assert(interrupted.body.playback_ms<1000);assert(interrupted.body.playback_ms>0);
  await app.output({type:'audio',turn:'turn-2',seq:1,pcm:pcm(.1)},{type:'audio_end',turn:'turn-2'});assert.equal(app.contexts[0].nodes.length,2,'Late chunks from the interrupted turn must not play');
  app.speechStop('four');app.final('four','No, it opens in daylight.');app.time.advance(161);await flush();const paths=app.calls.map(call=>call.path);assert(paths.lastIndexOf('/api/interrupt')<paths.lastIndexOf('/api/turn'),'Interruption must reach the backend before the next utterance');

  // Two quick utterances queued behind an acknowledgement must not lose the first.
  for(const second of ['And it has wings.','']){
    const queued=harness();await queued.start();const gate=deferred();queued.runtime.serial=gate.promise;
    await queued.utterance('a','My boat is blue.');queued.speechStart('b');gate.resolve();await flush();assert.equal(queued.calls.filter(call=>call.path==='/api/turn').length,0);
    queued.speechStop('b');queued.final('b',second);queued.time.advance(161);await flush();const sent=queued.calls.filter(call=>call.path==='/api/turn');assert.equal(sent.length,1);assert.equal(sent[0].body.text,second?'My boat is blue. And it has wings.':'My boat is blue.','Even an empty second transcript must release the earlier unsent utterance');await queued.runtime.stop();
  }

  // Events may beat the local /turn response. Wait for its ID before playback.
  const turnDeferred=deferred(),early=harness({turnDeferred});await early.start();await early.utterance('early','Hello there.');
  await early.output({type:'line',turn:'early-turn',actor:'wizard',text:'Hello.'},{type:'audio',turn:'early-turn',seq:0,pcm:pcm(.1)});assert.equal(early.contexts[0].nodes.length,0);
  turnDeferred.resolve({turn:'early-turn'});await flush();assert.equal(early.contexts[0].nodes.length,1);await early.runtime.stop();
  const cancelledTurn=deferred(),cancelEarly=harness({turnDeferred:cancelledTurn});await cancelEarly.start();await cancelEarly.utterance('old','An old thought.');
  await cancelEarly.output({type:'line',turn:'old-turn',actor:'wizard',text:'A response.'},{type:'audio',turn:'old-turn',seq:0,pcm:pcm(.1)});cancelEarly.speechStart('new');cancelledTurn.resolve({turn:'old-turn'});await flush();assert.equal(cancelEarly.contexts[0].nodes.length,0);assert(cancelEarly.calls.some(call=>call.path==='/api/interrupt'));await cancelEarly.runtime.stop();

  // Transport chunks can divide an int16 sample; only a final unmatched byte fails.
  const pt=clock(),pc=contextFor(pt),pcmPlayer=new PCMPlayer(pc,{},pt,pt.now);pcmPlayer.push(Buffer.from([0xff]).toString('base64'),0);assert.equal(pc.nodes.length,0);pcmPlayer.push(Buffer.from([0x7f,0,0x80]).toString('base64'),1);assert.equal(pc.nodes.length,1);assert(Math.abs(pc.nodes[0].buffer.samples[0]-32767/32768)<1e-7);assert.equal(pc.nodes[0].buffer.samples[1],-1);pcmPlayer.finish();
  const broken=new PCMPlayer(contextFor(pt),{},pt,pt.now);broken.push(Buffer.from([1]).toString('base64'),0);assert.throws(()=>broken.finish(),/audio_truncated/);assert.throws(()=>new PCMPlayer(contextFor(pt),{},pt,pt.now).push('AAAA',1),/audio_sequence/);

  const malformed=harness();await malformed.start();await malformed.utterance('x','Hello.');await malformed.output({type:'line',turn:'turn-1',actor:'lumi',text:'Hello.'},{type:'audio',turn:'turn-1',seq:0,pcm:'AQ=='},{type:'audio_end',turn:'turn-1'});await flush();assert.equal(malformed.runtime.active,false);assert(malformed.tracks[0].stopped);assert(!malformed.calls.some(call=>call.path==='/api/ack'&&call.body.status==='completed'));
  const timeout=harness();await timeout.start();timeout.speechStart('waiting');timeout.speechStop('waiting');timeout.time.advance(30001);await flush();assert.equal(timeout.runtime.active,false);assert(timeout.events.some(event=>event.type==='phase'&&event.value==='transcription_timeout'));
  const oversized=harness();await oversized.start();oversized.speechStart('huge');oversized.speechStop('huge');oversized.final('huge','x'.repeat(2001));await flush();assert.equal(oversized.runtime.active,false);assert.equal(oversized.calls.filter(call=>call.path==='/api/turn').length,0);
  const expiry=harness();await expiry.start();expiry.time.advance(300001);await flush();assert.equal(expiry.runtime.active,false);assert(expiry.tracks[0].stopped);assert(expiry.events.some(event=>event.type==='phase'&&event.value==='time_limit'));
  await app.runtime.stop();assert(app.peers[0].closed);assert(app.tracks[0].stopped);assert(app.contexts[0].closed);

  // UI opt-ins, key handling and tab-leave cleanup are exercised in a mock DOM.
  const missing=uiHarness({hasKey:false});await flush();assert.equal(missing.calls.length,0);assert.equal(missing.nodes.create.disabled,true);assert.match(missing.nodes.status.textContent,/#key/);
  const ui=uiHarness();await flush();assert.equal(ui.nodes.create.disabled,true);await ui.event('setup-form','submit');assert.equal(ui.calls.filter(call=>call.path==='/api/new').length,0);
  for(const id of ['adult','fictional','retain']){ui.nodes[id].checked=true;await ui.event(id,'change');}
  ui.nodes.nickname.value='Fictional Mira';ui.nodes.voice.value='cedar';await ui.event('setup-form','submit');assert.equal(ui.trial.profile.voice,'cedar');assert.equal(ui.trial.actor,'wizard');assert.equal(ui.starts,0);assert.equal(ui.nodes.introduce.disabled,true);
  ui.nodes.language.value='en';await ui.event('language','change');assert.equal(ui.document.documentElement.lang,'en');assert.equal(ui.nodes['scene-title'].textContent,'The Wizard');assert.equal(ui.trial.profile.language,'it','UI language must not rewrite a saved character');
  await ui.event('start');assert.equal(ui.starts,1);assert.equal(ui.nodes.stop.disabled,false);assert.equal(ui.nodes['voice-state'].textContent,words.en.service_connecting);assert.equal(ui.nodes['mic-note'].textContent,words.en.mic_preparing);ui.document.hidden=true;ui.handlers.visibilitychange();await flush();assert.equal(ui.mic.stopped,true,'Leaving the tab stops local media immediately even with a pending SDP request');assert.equal(ui.nodes.stop.disabled,true);
  ui.document.hidden=false;await ui.event('new-trial');assert.equal(ui.nodes['startup-diagnostic'].textContent,words.en.startup_empty,'A different trial cannot inherit the last profile’s startup diagnostic');
  const gatedUI=uiHarness({audioSuspended:true});await flush();for(const id of ['adult','fictional','retain'])gatedUI.nodes[id].checked=true;await gatedUI.event('setup-form','submit');await gatedUI.event('start');assert.equal(gatedUI.starts,0);assert.equal(gatedUI.nodes['enable-audio'].hidden,false);assert.equal(gatedUI.nodes['mic-note'].textContent,words.it.mic_preparing);gatedUI.audioContexts[0].resume=async()=>{gatedUI.audioContexts[0].state='running';gatedUI.audioContexts[0].onstatechange?.();};await gatedUI.event('enable-audio');assert.equal(gatedUI.starts,1);assert.equal(gatedUI.nodes['enable-audio'].hidden,true);await gatedUI.event('stop');assert.equal(gatedUI.nodes.stop.disabled,true);
  assert.deepEqual(Object.keys(words.it).sort(),Object.keys(words.en).sort(),'Every UI label has Italian and English text');
  for(const [,key] of html.matchAll(/data-i18n="([^"]+)"/g))assert(words.it[key]&&words.en[key]);
  assert(!source.includes('.innerHTML'));assert(!source.includes('localStorage'));assert(!source.includes('response.create'));
  clearTimeout(watchdog);
  console.log('PASS: author-voice strict browser timer receivers, sanitized exception diagnostics, startup stages, blocked audio recovery, microphone permission/errors, channel readiness, bounded waits, early provider errors, cancellation/late cleanup, consent, IT/EN, ordered transcription, queued utterances, PCM boundaries, playback acknowledgements, barge-in, microphone modes, tab cleanup and protected local capability. No live provider, browser or audio device tested.');
})().catch(error=>{clearTimeout(watchdog);console.error(error);process.exitCode=1;});
