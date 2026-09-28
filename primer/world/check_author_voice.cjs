/* Synthetic lifecycle checks. No live browser, microphone, model or audio device. */
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const {VoiceRuntime,words}=require('./static/author_voice.js');
const source=fs.readFileSync(__dirname+'/static/author_voice.js','utf8');
const html=fs.readFileSync(__dirname+'/static/author_voice.html','utf8');
const flush=async()=>{for(let i=0;i<16;i++)await new Promise(resolve=>setImmediate(resolve));};
const deferred=()=>{let resolve,reject;const promise=new Promise((yes,no)=>{resolve=yes;reject=no;});return {promise,resolve,reject};};
function clock(){let current=1000,id=0;const tasks=new Map();return {now:()=>current,tasks,setTimeout(fn,delay){tasks.set(++id,{fn,at:current+delay});return id;},clearTimeout(id){tasks.delete(id);},advance(ms){const end=current+ms;let count=0;while(true){const next=[...tasks].filter(([,task])=>task.at<=end).sort((a,b)=>a[1].at-b[1].at)[0];if(!next)break;if(++count>2000)throw new Error('Timer loop');current=next[1].at;tasks.delete(next[0]);next[1].fn();}current=end;}};}
function contextFor(time){
  const context={destination:{},nodes:[],closed:false,state:'running',get currentTime(){return time.now()/1000;},resume:async()=>{},close:async()=>{context.closed=true;context.state='closed';},createMediaStreamSource(stream){const node={stream,connected:false,connections:0,disconnections:0,connect(destination){assert.equal(destination,context.destination);this.connected=true;this.connections++;},disconnect(){this.connected=false;this.disconnections++;}};context.nodes.push(node);return node;}};return context;
}
const performanceInstructions='Synthetic performance persona: warm, wise, playful Italian Wizard. Keep natural, conversational expression.';
function harness(options={}){
  const time=clock(),calls=[],events=[],contexts=[],peers=[],tracks=[],remoteTracks=[],polls=[],starts=[];let turns=0,uuid=0,mediaCalls=0;
  const media=()=>{const track={kind:'audio',enabled:true,stopped:0,stop(){this.stopped++;}};tracks.push(track);return {getTracks:()=>[track],getAudioTracks:()=>[track]};};
  const makePeer=()=>{
    const dc={onmessage:null,readyState:'connecting',closed:false,sent:[],open(){this.readyState='open';this.onopen?.();},close(){this.closed=true;this.readyState='closed';this.onclose?.();},send(value){assert.equal(this.readyState,'open');const event=JSON.parse(value);if(event.type==='response.create')assert(contexts.at(-1).nodes.at(-1)?.connected,'Remote output is connected before an authorized response can send RTP');this.sent.push(event);}};
    const peer={connectionState:'new',remote:[],closed:false,dc,addTrack(){},createDataChannel(name){assert.equal(name,'oai-events');return dc;},createOffer:async()=>({type:'offer',sdp:'synthetic-offer'}),async setLocalDescription(value){this.localDescription=value;},attachAudio(){const track={kind:'audio',stopped:0,stop(){this.stopped++;}},stream={getTracks:()=>[track],getAudioTracks:()=>[track]};remoteTracks.push(track);this.ontrack?.({track,streams:[stream]});return {track,stream};},async setRemoteDescription(value){this.remote.push(value);if(!options.holdTrack)this.attachAudio();if(!options.holdChannel){this.connectionState='connected';dc.open();}if(options.remoteDeferred)await options.remoteDeferred.promise;},close(){this.closed=true;this.connectionState='closed';this.onconnectionstatechange?.();}};peers.push(peer);return peer;
  };
  const api=async(path,body,settings={})=>{
    calls.push({path,body,settings});
    if(path==='/api/start'){starts.push(body);if(options.startDeferred)return options.startDeferred.promise;return {session:'session-1',sdp:'synthetic-answer',performance_instructions:options.noInstructions?undefined:performanceInstructions,state:{id:'trial-1',actor:'wizard'},expires_at:Date.now()/1000+300};}
    if(path.startsWith('/api/events?')){const item=deferred();polls.push(item);settings.signal?.addEventListener('abort',()=>item.reject(new Error('aborted')),{once:true});return item.promise;}
    if(path==='/api/turn'){if(options.turnDeferred)return options.turnDeferred.promise;return {turn:'turn-'+(++turns)};}
    if(path==='/api/ack')return options.ackResponse||{speech_match:true};
    if(['/api/interrupt','/api/stop','/api/stop_pending'].includes(path))return {};
    throw new Error('Unexpected route '+path);
  };
  const deps={api,now:time.now,audioContext:()=>{const context=contextFor(time);if(options.audioSuspended)context.state='suspended';if(options.resume)context.resume=()=>options.resume(context);contexts.push(context);return context;},getMedia:async constraints=>{mediaCalls++;assert.equal(constraints.video,false);assert.equal(constraints.audio.echoCancellation,true);assert.equal(constraints.audio.noiseSuppression,true);if(options.mediaError)throw options.mediaError;return options.mediaDeferred?options.mediaDeferred.promise:media();},peer:makePeer,uuid:()=>String(++uuid),event:(type,value)=>events.push({type,value})};
  if(!options.defaultTimers)deps.timers=time;
  const runtime=new (options.Runtime||VoiceRuntime)(deps);
  const start=async()=>{await runtime.start('trial-1',{adult:true,fictional:true,retain:true});await flush();};
  function speechStart(id){runtime.input({type:'input_audio_buffer.speech_started',item_id:id});}
  function speechStop(id){runtime.input({type:'input_audio_buffer.speech_stopped',item_id:id});runtime.input({type:'input_audio_buffer.committed',item_id:id});}
  function final(id,text){runtime.input({type:'conversation.item.input_audio_transcription.completed',item_id:id,transcript:text});}
  async function utterance(id,text){speechStart(id);speechStop(id);final(id,text);time.advance(161);await flush();return calls.filter(call=>call.path==='/api/turn').at(-1);}
  let eventId=0;
  async function output(...items){assert(polls.length);polls.shift().resolve({events:items.map(item=>({id:++eventId,...item})),closed:false});await flush();}
  function native(type,fields={}){runtime.input({type,...fields});}
  function created(turn='turn-1',id='response-'+turn){native('response.created',{response:{id,metadata:{turn}}});return id;}
  function done(id,status='completed',text){native('response.done',{response:{id,status,output:text===undefined?[]:[{type:'message',content:[{type:'audio',transcript:text}]}]}});}
  function spoken(id,text){native('response.output_audio_transcript.done',{response_id:id,output_index:0,content_index:0,transcript:text});}
  const commands=type=>peers.at(-1)?.dc.sent.filter(event=>event.type===type)||[];
  const acknowledgements=()=>calls.filter(call=>call.path==='/api/ack');
  return {runtime,time,calls,events,contexts,peers,tracks,remoteTracks,polls,starts,media,start,speechStart,speechStop,final,utterance,output,native,created,done,spoken,commands,acknowledgements,get mediaCalls(){return mediaCalls;}};
}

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
  // Strict Window timer receivers reproduce the browser-only failure fixed in
  // v1.2. Exercise startup using the production adapter, not an injected clock.
  const nativeClock=clock();let nativeGlobal;
  const nativeScope={module:{exports:{}},AbortController,performance:{now:nativeClock.now},
    setTimeout(fn,ms){if(this!==undefined&&this!==nativeGlobal)throw new TypeError('Illegal invocation');return nativeClock.setTimeout(fn,ms);},
    clearTimeout(id){if(this!==undefined&&this!==nativeGlobal)throw new TypeError('Illegal invocation');return nativeClock.clearTimeout(id);}};
  vm.createContext(nativeScope);nativeGlobal=vm.runInContext('globalThis',nativeScope);vm.runInContext(source,nativeScope,{filename:'author_voice.js'});
  const strict=harness({Runtime:nativeScope.module.exports.VoiceRuntime,defaultTimers:true});await strict.start();assert(strict.runtime.active);await strict.runtime.stop();assert.equal(nativeClock.tasks.size,0);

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
  const incoming=harness({holdTrack:true});const startingIncoming=incoming.start();await flush();assert.equal(incoming.peers[0].dc.readyState,'open');assert.equal(incoming.runtime.active,false,'An open data channel alone does not prove incoming audio is attached');assert.equal(incoming.tracks[0].enabled,false);incoming.peers[0].attachAudio();await startingIncoming;assert(incoming.runtime.active);assert.equal(incoming.contexts[0].nodes[0].connected,false,'Preparing remote playback must not open the speaker before an authorized response');await incoming.runtime.stop();
  const noTrack=harness({holdTrack:true});const startingNoTrack=noTrack.start();await flush();noTrack.time.advance(15001);await startingNoTrack;assert.equal(noTrack.runtime.lastStartup.error,'transport_timeout');assert.equal(noTrack.runtime.lastStartup.remote_audio_attached,false);assert.equal(noTrack.runtime.active,false);assert(noTrack.tracks[0].stopped);
  const noPersona=harness({noInstructions:true});await noPersona.start();assert.equal(noPersona.runtime.lastStartup.error,'provider_invalid_session');assert.equal(noPersona.peers[0].remote.length,0,'Never start a native performer without its session persona');assert(noPersona.calls.some(call=>call.path==='/api/stop'));
  // The channel may open before setRemoteDescription resolves: do not miss it.
  const remote=deferred(),earlyOpen=harness({remoteDeferred:remote});const startingEarly=earlyOpen.start();await flush();assert.equal(earlyOpen.peers[0].dc.readyState,'open');assert.equal(earlyOpen.runtime.active,false);remote.resolve();await startingEarly;assert(earlyOpen.runtime.active);await earlyOpen.runtime.stop();
  const blocked=harness({holdChannel:true});const startingBlocked=blocked.start();await flush();blocked.time.advance(15001);await startingBlocked;assert.equal(blocked.runtime.lastStartup.error,'transport_timeout');assert.equal(blocked.runtime.lastStartup.channel_state,'connecting');assert(blocked.tracks[0].stopped);assert(blocked.peers[0].closed);assert(blocked.calls.some(call=>call.path==='/api/stop'&&call.body.session==='session-1'));
  const failed=harness({holdChannel:true});const startingFailed=failed.start();await flush();failed.peers[0].dc.onmessage({data:JSON.stringify({type:'error',error:{message:'Never display a raw provider body'}})});await startingFailed;assert.equal(failed.runtime.lastStartup.error,'realtime_failed');assert(failed.tracks[0].stopped);assert(!JSON.stringify(failed.runtime.lastStartup).includes('provider body'));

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

  // Native output is connected before response.create; input audio references
  // carry prosody, and the session persona survives response-level instructions.
  await app.output({type:'line',turn:'turn-1',actor:'wizard',text:'<img src=x> A shell with a door?'});
  const create=app.commands('response.create')[0];assert(create);assert.equal(create.response.conversation,'none');assert.deepEqual(create.response.output_modalities,['audio']);assert.equal(create.response.metadata.turn,'turn-1');assert(create.response.instructions.startsWith(performanceInstructions));assert.deepEqual(create.response.input.slice(0,2),[{type:'item_reference',id:'one'},{type:'item_reference',id:'two'}]);assert.deepEqual(JSON.parse(create.response.input.at(-1).content[0].text),{authored_text:'<img src=x> A shell with a door?'});assert(!JSON.stringify(create).includes('local-capability'));assert.equal(app.contexts[0].nodes[0].connected,true);assert.equal(app.events.filter(event=>event.type==='caption').length,0,'Planned words must never masquerade as spoken words');
  const response=app.created();app.native('output_audio_buffer.started',{response_id:response});app.time.advance(900);app.spoken(response,'A shell with a door?');app.done(response);
  await flush();assert.equal(app.acknowledgements().length,0,'Completed generation does not confirm drained voice output');
  app.native('output_audio_buffer.stopped',{response_id:response});await flush();const completed=app.acknowledgements();assert.equal(completed.length,1);assert.equal(completed[0].body.status,'completed');assert.equal(completed[0].body.spoken_text,'A shell with a door?');assert.equal(completed[0].body.playback_ms,900);assert(!('audio_gaps' in completed[0].body));assert.equal(app.contexts[0].nodes[0].connected,true,'A server stop signal must not clip the browser audio tail');
  const before=app.events.filter(event=>event.type==='caption').length;app.speechStart('three');await flush();assert.equal(app.contexts[0].nodes[0].connected,false,'New participant speech silences any remaining audio tail');assert.equal(app.events.filter(event=>event.type==='caption').length,before,'A completed line must not later become interrupted');assert.equal(app.acknowledgements().length,1);

  app.speechStop('three');app.final('three','It is a secret door.');app.time.advance(161);await flush();await app.output({type:'line',turn:'turn-2',actor:'wizard',text:'Perhaps it opens only when—'});
  const interruptedResponse=app.created('turn-2');app.native('output_audio_buffer.started',{response_id:interruptedResponse});app.time.advance(80);app.speechStart('four');await flush();assert.equal(app.contexts[0].nodes[0].connected,false,'Barge-in silences native output immediately');const interrupted=app.acknowledgements().at(-1);assert.equal(interrupted.body.status,'interrupted');assert.equal(interrupted.body.playback_ms,80);assert(!('spoken_text' in interrupted.body));assert.equal(app.commands('response.cancel').at(-1).response_id,interruptedResponse);assert.equal(app.commands('output_audio_buffer.clear').length,1);
  app.speechStop('four');app.final('four','No, it opens in daylight.');app.time.advance(161);await flush();const paths=app.calls.map(call=>call.path);assert(paths.lastIndexOf('/api/interrupt')<paths.lastIndexOf('/api/turn'),'Interruption reaches the backend before the next utterance');await app.output({type:'line',turn:'turn-3',actor:'wizard',text:'Daylight! That is a useful clue.'});assert.equal(app.commands('response.create').length,2,'A newer response waits for the cancelled native output to terminate');
  app.done(interruptedResponse,'cancelled');assert.equal(app.commands('response.create').length,2);app.native('output_audio_buffer.cleared',{response_id:interruptedResponse});assert.equal(app.commands('response.create').length,3);assert.equal(app.contexts[0].nodes[0].connected,true);
  app.native('output_audio_buffer.stopped',{response_id:interruptedResponse});app.spoken(interruptedResponse,'Never present this late transcript.');assert.equal(app.contexts[0].nodes[0].connected,true,'Late old output events must not disconnect a newer response');assert(!app.events.some(event=>event.type==='caption'&&event.value.text.includes('Never present')));

  // Two quick utterances queued behind an acknowledgement must not lose the first.
  for(const second of ['And it has wings.','']){
    const queued=harness();await queued.start();const gate=deferred();queued.runtime.serial=gate.promise;
    await queued.utterance('a','My boat is blue.');queued.speechStart('b');gate.resolve();await flush();assert.equal(queued.calls.filter(call=>call.path==='/api/turn').length,0);
    queued.speechStop('b');queued.final('b',second);queued.time.advance(161);await flush();const sent=queued.calls.filter(call=>call.path==='/api/turn');assert.equal(sent.length,1);assert.equal(sent[0].body.text,second?'My boat is blue. And it has wings.':'My boat is blue.','Even an empty second transcript must release the earlier unsent utterance');await queued.runtime.stop();
  }

  // Events may beat the local /turn response. Wait for its ID before speech.
  const turnDeferred=deferred(),early=harness({turnDeferred});await early.start();await early.utterance('early','Hello there.');
  await early.output({type:'line',turn:'early-turn',actor:'wizard',text:'Hello.'});assert.equal(early.commands('response.create').length,0);
  turnDeferred.resolve({turn:'early-turn'});await flush();assert.equal(early.commands('response.create').length,1);await early.runtime.stop();
  const cancelledTurn=deferred(),cancelEarly=harness({turnDeferred:cancelledTurn});await cancelEarly.start();await cancelEarly.utterance('old','An old thought.');
  await cancelEarly.output({type:'line',turn:'old-turn',actor:'wizard',text:'A response.'});cancelEarly.speechStart('new');cancelledTurn.resolve({turn:'old-turn'});await flush();assert.equal(cancelEarly.commands('response.create').length,0);assert(cancelEarly.calls.some(call=>call.path==='/api/interrupt'));await cancelEarly.runtime.stop();

  // The native buffer can stop before its final transcript is delivered. A
  // single completion receipt requires started + done(completed) + stopped + text.
  for(const missing of ['transcript','started','done','stopped']){
    const gate=harness();await gate.start();await gate.utterance('gate','Hello.');await gate.output({type:'line',turn:'turn-1',actor:'lumi',text:'Hello, you!'});const id=gate.created();
    if(missing!=='started')gate.native('output_audio_buffer.started',{response_id:id});gate.time.advance(60);
    if(missing!=='stopped')gate.native('output_audio_buffer.stopped',{response_id:id});
    if(missing!=='done')gate.done(id);
    if(missing!=='transcript')gate.spoken(id,'Hello, you!');await flush();assert.equal(gate.acknowledgements().length,0,'No receipt without '+missing);
    if(missing==='transcript')gate.spoken(id,'Hello, you!');
    if(missing==='started')gate.native('output_audio_buffer.started',{response_id:id});
    if(missing==='done')gate.done(id);
    if(missing==='stopped')gate.native('output_audio_buffer.stopped',{response_id:id});await flush();
    if(missing==='started')assert.equal(gate.acknowledgements().length,0,'Out-of-order started does not complete stale stopped output');else assert.equal(gate.acknowledgements().filter(call=>call.body.status==='completed').length,1);
    await gate.runtime.stop();
  }
  const short=harness();await short.start();await short.utterance('short','Ciao.');await short.output({type:'line',turn:'turn-1',actor:'wizard',text:'Ciao!'});const shortId=short.created();short.native('output_audio_buffer.started',{response_id:shortId});short.time.advance(60);short.done(shortId,'completed','Ciao!');short.native('output_audio_buffer.stopped',{response_id:shortId});await flush();assert.equal(short.acknowledgements()[0].body.spoken_text,'Ciao!');assert.equal(short.acknowledgements()[0].body.playback_ms,60);await short.runtime.stop();

  // Never cancel an unspecified response. A barge-in before response.created
  // stays silent and waits for that response ID before issuing cancel + clear.
  const beforeCreated=harness();await beforeCreated.start();await beforeCreated.utterance('before','My boat.');await beforeCreated.output({type:'line',turn:'turn-1',actor:'wizard',text:'A boat!'});beforeCreated.speechStart('after');await flush();assert.equal(beforeCreated.commands('response.cancel').length,0);assert.equal(beforeCreated.contexts[0].nodes[0].connected,false);beforeCreated.speechStop('after');beforeCreated.final('after','It flies.');beforeCreated.time.advance(161);await flush();await beforeCreated.output({type:'line',turn:'turn-2',actor:'wizard',text:'Which way?'});assert.equal(beforeCreated.commands('response.create').length,1);
  const lateResponse=beforeCreated.created();assert.equal(beforeCreated.commands('response.cancel')[0].response_id,lateResponse);beforeCreated.done(lateResponse,'cancelled');assert.equal(beforeCreated.commands('response.create').length,1,'Done alone cannot prove no RTP remains when started has not arrived');beforeCreated.native('output_audio_buffer.cleared',{response_id:lateResponse});assert.equal(beforeCreated.commands('response.create').length,2);assert.equal(beforeCreated.acknowledgements().filter(call=>call.body.status==='completed').length,0);await beforeCreated.runtime.stop();

  // A drained buffer without a terminal generation event is also insufficient.
  const clearFirst=harness();await clearFirst.start();await clearFirst.utterance('first','One.');await clearFirst.output({type:'line',turn:'turn-1',actor:'wizard',text:'First.'});const clearId=clearFirst.created();clearFirst.speechStart('second');clearFirst.native('output_audio_buffer.cleared',{response_id:clearId});clearFirst.speechStop('second');clearFirst.final('second','Two.');clearFirst.time.advance(161);await flush();await clearFirst.output({type:'line',turn:'turn-2',actor:'wizard',text:'Second.'});assert.equal(clearFirst.commands('response.create').length,1);clearFirst.done(clearId,'cancelled');assert.equal(clearFirst.commands('response.create').length,2);await clearFirst.runtime.stop();

  // Cancellation errors are suppressed only for our known request ID and the
  // narrowly expected already-terminal code. Other provider failures stop audio.
  const cancelError=harness();await cancelError.start();await cancelError.utterance('err','Hello.');await cancelError.output({type:'line',turn:'turn-1',actor:'wizard',text:'Hello.'});cancelError.created();cancelError.speechStart('interrupt');const cancelId=cancelError.commands('response.cancel')[0].event_id;cancelError.native('error',{error:{event_id:cancelId,code:'response_cancel_not_active'}});assert(cancelError.runtime.active);cancelError.native('error',{error:{event_id:cancelId,code:'different_problem',message:'Do not show raw body'}});assert.equal(cancelError.runtime.active,false);assert.equal(cancelError.contexts[0].nodes[0].connected,false);assert(!JSON.stringify(cancelError.events).includes('raw body'));

  // Failed, empty and stalled native responses never become completed memories.
  for(const mode of ['failed','missing-transcript','no-first-audio','never-finishes','cancel-without-drain']){
    const failure=harness();await failure.start();await failure.utterance('fail','Hello.');await failure.output({type:'line',turn:'turn-1',actor:'wizard',text:'Hello.'});const id=failure.created();
    if(mode==='failed')failure.done(id,'failed');
    if(mode==='missing-transcript'){failure.native('output_audio_buffer.started',{response_id:id});failure.done(id);failure.native('output_audio_buffer.stopped',{response_id:id});failure.time.advance(5001);}
    if(mode==='no-first-audio')failure.time.advance(25001);
    if(mode==='never-finishes'){failure.native('output_audio_buffer.started',{response_id:id});failure.time.advance(90001);}
    if(mode==='cancel-without-drain'){failure.speechStart('stop');failure.done(id,'cancelled');failure.time.advance(10001);}
    await flush();assert.equal(failure.runtime.active,false,mode);assert(!failure.acknowledgements().some(call=>call.body.status==='completed'),mode);assert.equal(failure.contexts[0].nodes[0].connected,false,mode);
  }
  const mismatch=harness({ackResponse:{speech_match:false}});await mismatch.start();await mismatch.utterance('mis','Hello.');await mismatch.output({type:'line',turn:'turn-1',actor:'wizard',text:'Hello.'});const mismatchId=mismatch.created();mismatch.native('output_audio_buffer.started',{response_id:mismatchId});mismatch.done(mismatchId,'completed','Hello there.');mismatch.native('output_audio_buffer.stopped',{response_id:mismatchId});await flush();assert.equal(mismatch.acknowledgements()[0].body.spoken_text,'Hello there.');assert(mismatch.runtime.active,'Speech mismatch is advisory; never replace actual speech with the planned line');assert(mismatch.events.some(event=>event.type==='problem'&&event.value==='speech_mismatch'));await mismatch.runtime.stop();

  const unexpected=harness();await unexpected.start();unexpected.native('response.created',{response:{id:'unapproved',metadata:{turn:'unapproved'}}});await flush();assert.equal(unexpected.runtime.active,false);assert.equal(unexpected.contexts[0].nodes[0].connected,false);assert(unexpected.events.some(event=>event.type==='phase'&&event.value==='unexpected_response'));
  const badTranscript=harness();await badTranscript.start();await badTranscript.utterance('bad','Hello.');await badTranscript.output({type:'line',turn:'turn-1',actor:'wizard',text:'Hello.'});const badId=badTranscript.created();badTranscript.spoken(badId,'x'.repeat(2001));await flush();assert.equal(badTranscript.runtime.active,false);assert(!badTranscript.acknowledgements().some(call=>call.body.status==='completed'));

  // Stop closes both microphone and incoming stream. A late ontrack callback
  // cannot revive playback or allocate another WebAudio source.
  const stopped=harness();await stopped.start();await stopped.utterance('stop','Hello.');await stopped.output({type:'line',turn:'turn-1',actor:'wizard',text:'Hello.'});const lateTrackCallback=stopped.peers[0].ontrack;await stopped.runtime.stop();const orphan={kind:'audio',stopped:0,stop(){this.stopped++;}};lateTrackCallback({track:orphan,streams:[]});assert.equal(orphan.stopped,1);assert(stopped.remoteTracks[0].stopped);assert(stopped.tracks[0].stopped);assert.equal(stopped.contexts[0].nodes[0].connected,false);assert.equal(stopped.contexts[0].nodes.length,1);assert.equal(stopped.time.tasks.size,0);stopped.done('response-turn-1','completed','Hello.');assert(!stopped.acknowledgements().some(call=>call.body.status==='completed'));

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
  assert(!source.includes('.innerHTML'));assert(!source.includes('localStorage'));assert(source.includes("conversation:'none'"));assert(!source.includes('PCMPlayer'));assert(!source.includes('createBufferSource'));
  clearTimeout(watchdog);
  console.log('PASS: native Realtime author-voice lifecycle, strict Window timers, sanitized diagnostics, local audio/mic readiness, bounded transport, remote-track readiness and cleanup, consent, IT/EN, ordered and queued transcripts, response-level persona, raw-audio prosody references, connect-before-response, output drain and final transcript receipts, short lines, cancellation/new-response races, native timeouts, actual spoken-text retention, advisory mismatch, tab cleanup and local capability. Synthetic only; no live provider, browser or audio device tested.');
})().catch(error=>{clearTimeout(watchdog);console.error(error);process.exitCode=1;});
