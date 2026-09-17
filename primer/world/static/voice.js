'use strict';
(()=>{
 const words={it:{title:'Parla con Lumi',adult:'Sono adulto e userò soltanto dati inventati. L’audio e il contesto condiviso saranno inviati a OpenAI; la prova può generare costi API.',build:'Consenti a Lumi di costruire nel Giardino durante questa conversazione',start:'Parla con Lumi',stop:'Termina voce',off:'Voce non configurata. Avvia il programma con --voice per la prova adulta.',ready:'Pronto · massimo 5 minuti per conversazione',connecting:'Collegamento…',listening:'Lumi ascolta',speaking:'Lumi sta rispondendo',ended:'Conversazione terminata. Microfono spento.',failed:'Collegamento non riuscito. Controlla microfono, rete e configurazione API.',voice:'Voce da provare',consent:'Conferma prima la prova per adulti.'},en:{title:'Talk with Lumi',adult:'I am an adult and will use fictional data only. Audio and shared context go to OpenAI; this trial may incur API charges.',build:'Allow Lumi to build in the Garden during this conversation',start:'Talk with Lumi',stop:'End voice',off:'Voice is not configured. Start the program with --voice for an adult trial.',ready:'Ready · maximum 5 minutes per conversation',connecting:'Connecting…',listening:'Lumi is listening',speaking:'Lumi is responding',ended:'Conversation ended. Microphone off.',failed:'Could not connect. Check microphone, network and API configuration.',voice:'Voice to audition',consent:'First confirm the adult trial.'}};
 const root=el('section',undefined,'voice-panel');$('play-panel').after(root);
 const heading=el('h2'),adult=el('input'),build=el('input'),aLabel=el('label'),bLabel=el('label'),aText=el('span'),bText=el('span'),voice=el('select'),start=button('',connect),stop=button('',()=>end('ended')),info=el('p'),caption=el('p'),audio=el('audio');
 adult.type=build.type='checkbox';aLabel.append(adult,aText);bLabel.append(build,bText);voice.append(new Option('Marin','marin'),new Option('Cedar','cedar'));stop.id='voice-stop';audio.autoplay=true;info.setAttribute('role','status');caption.className='voice-caption';root.append(heading,aLabel,bLabel,voice,start,stop,info,caption,audio);
 let available=false,pc,stream,dc,session,timer,active=false,epoch=0,message='off',queue=Promise.resolve(),speech=0;
 function paint(){const w=words[state.lang];root.hidden=state.room!=='garden'||state.view!=='child';heading.textContent=w.title;aText.textContent=w.adult;bText.textContent=w.build;voice.setAttribute('aria-label',w.voice);start.textContent=w.start;stop.textContent=w.stop;info.textContent=w[message]||w.failed;start.disabled=!available||active;stop.disabled=!active;adult.disabled=build.disabled=voice.disabled=active;}
 function end(reason='ended'){epoch++;active=false;clearTimeout(timer);if(session)api('/api/voice/stop',{session}).catch(()=>{});session=null;dc?.close();pc?.close();stream?.getTracks().forEach(t=>t.stop());stream=null;pc=dc=null;audio.srcObject=null;caption.textContent='';message=reason;paint();}
 function emit(data){if(dc?.readyState==='open')dc.send(JSON.stringify(data));}
 async function connect(){
  if(active)return;if(!adult.checked){message='consent';paint();return;}
  active=true;const attempt=++epoch;message='connecting';paint();timer=setTimeout(()=>end('failed'),35000);
  try{
   const acquired=await navigator.mediaDevices.getUserMedia({audio:true});if(attempt!==epoch){acquired.getTracks().forEach(t=>t.stop());return;}stream=acquired;
   pc=new RTCPeerConnection();pc.ontrack=e=>{audio.srcObject=e.streams[0];audio.play().catch(()=>end('failed'));};stream.getTracks().forEach(t=>pc.addTrack(t,stream));
   pc.onconnectionstatechange=()=>{if(pc&&['failed','disconnected','closed'].includes(pc.connectionState))end('failed');};
   dc=pc.createDataChannel('oai-events');dc.onopen=()=>{message='listening';paint();emit({type:'response.create'});};dc.onmessage=e=>{let event;try{event=JSON.parse(e.data);}catch{return;}handle(event,attempt);};
   const offer=await pc.createOffer();await pc.setLocalDescription(offer);
   const answer=await api('/api/voice/start',{sdp:offer.sdp,lang:state.lang,voice:voice.value,adult:true,build:build.checked});
   if(attempt!==epoch){api('/api/voice/stop',{session:answer.session}).catch(()=>{});return;}
   session=answer.session;clearTimeout(timer);timer=setTimeout(()=>end(),Math.max(0,answer.expires_at*1000-Date.now()));await pc.setRemoteDescription({type:'answer',sdp:answer.sdp});
  }catch{if(attempt===epoch)end('failed');}
 }
 function handle(event,attempt){
  if(attempt!==epoch)return;
  if(event.type==='error'){end('failed');return;}
  if(event.type==='input_audio_buffer.speech_started'){speech++;message='listening';caption.textContent='';paint();}
  if(event.type==='response.output_audio_transcript.delta'){message='speaking';caption.textContent=(caption.textContent+event.delta).slice(-1500);paint();}
  if(event.type==='response.done'){
   const calls=(event.response?.output||[]).filter(o=>o.type==='function_call');const turn=speech;
   queue=queue.catch(()=>{}).then(async()=>{
    for(const call of calls){if(attempt!==epoch)return;let result;
     if(turn!==speech)result={error:'interrupted_before_action'};
     else try{result=await api('/api/voice/tool',{session,call_id:call.call_id,name:call.name,args:JSON.parse(call.arguments)});await load();}catch(e){result={error:e.message};}
     if(attempt!==epoch)return;emit({type:'conversation.item.create',item:{type:'function_call_output',call_id:call.call_id,output:JSON.stringify(result)}});
    }if(calls.length&&attempt===epoch&&turn===speech)emit({type:'response.create'});
   });
  }
 }
 document.addEventListener('visibilitychange',()=>{if(document.hidden&&active)end();});window.addEventListener('pagehide',()=>end());
 document.querySelectorAll('[data-room]').forEach(b=>b.addEventListener('click',()=>{if(active)end();paint();}));
 ['language','view'].forEach(id=>$(id).addEventListener('change',()=>{if(active)end();paint();}));
 build.addEventListener('change',()=>{if(active)end();});
 window.PrimerVoice={paint,stop:()=>end()};
 api('/api/voice/status').then(s=>{available=s.available;message=available?'ready':'off';paint();}).catch(()=>{message='failed';paint();});paint();
})();
