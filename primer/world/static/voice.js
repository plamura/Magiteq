'use strict';
(()=>{
 const words={it:{time_limit:'La prova di cinque minuti è terminata. Microfono spento.',title:'Parla con Lumi',adult:'Confermo la prova per questa persona: sono il genitore/tutore presente (oppure l’adulto che simula). In modalità adolescente in Italia l’età minima è 14 anni. Audio e contesto sono inviati a OpenAI, con costi API.',build:'Consenti a Lumi di costruire nel Giardino durante questa conversazione',start:'Parla con Lumi',stop:'Termina voce',off:'Voce non configurata. Avvia il programma con --voice per la prova supervisionata.',ready:'Pronto · massimo 5 minuti per conversazione',connecting:'Collegamento…',listening:'Lumi ascolta',speaking:'Lumi sta rispondendo',ended:'Conversazione terminata. Microfono spento.',failed:'Collegamento non riuscito. Controlla microfono, rete e configurazione API.',voice:'Voce da provare',consent:'Servono configurazione salvata, approvazione del supervisore e consenso del partecipante.',identity_check:'Conversazione fermata: il supervisore deve verificare il profilo.'},en:{time_limit:'The five-minute trial has ended. Microphone off.',title:'Talk with Lumi',adult:'I approve this trial for this person as their present parent/guardian (or as the adult rehearsing). Supervised teen mode in Italy requires age 14+. Audio and context go to OpenAI and incur API charges.',build:'Allow Lumi to build in the Garden during this conversation',start:'Talk with Lumi',stop:'End voice',off:'Voice is not configured. Start the program with --voice for a supervised trial.',ready:'Ready · maximum 5 minutes per conversation',connecting:'Connecting…',listening:'Lumi is listening',speaking:'Lumi is responding',ended:'Conversation ended. Microphone off.',failed:'Could not connect. Check microphone, network and API configuration.',voice:'Voice to audition',consent:'Save the setup and confirm supervisor approval and participant agreement first.',identity_check:'Conversation stopped: the supervisor must check the profile.'}};
 const root=el('section',undefined,'voice-panel');$('play-panel').after(root);

 const setup=el('section'),setupTitle=el('h3'),setupHint=el('p'),setupStatus=el('p'),mode=el('select'),age=el('input'),gender=el('select'),lang=el('select'),assent=el('input'),assentLabel=el('label'),assentText=el('span');
 mode.id='profile-mode';age.id='profile-age';gender.id='profile-gender';lang.id='profile-language';assent.id='profile-assent';age.type='number';age.min='5';age.max='99';age.value='15';assent.type='checkbox';
 let profile=null,profileReady=false;
 const setupLabels=[el('label'),el('label'),el('label'),el('label')];[mode,age,gender,lang].forEach((field,i)=>{setupLabels[i].append(el('span'),field);});
 mode.append(new Option('Adult rehearsal','adult_rehearsal'),new Option('Supervised teen · Italy 14–17','supervised_teen_it'));mode.value='adult_rehearsal';
 gender.append(new Option('Girl','girl'),new Option('Boy','boy'),new Option('Neutral','neutral'));gender.value='girl';lang.append(new Option('Italiano','it'),new Option('English','en'));lang.value='it';
 const saveProfile=button('',async()=>{if(active)return;if(!adult.checked||!assent.checked){message='consent';paint();return;}try{profile=await api('/api/voice/configure_profile',{mode:mode.value,age:Number(age.value),gender:gender.value,language:lang.value,voice:voice.value,guardian:true,assent:true});profileReady=true;setupStatus.textContent=state.lang==='it'?'Profilo salvato.':'Profile saved.';paint();}catch(e){const it=state.lang==='it';setupStatus.textContent=e.message==='age_not_eligible'?(it?'In Italia questa prova richiede 14–17 anni; attendiamo la verifica ZDR per età inferiori.':'This Italy trial requires age 14–17; younger ages await ZDR verification.'):(it?'Profilo non salvato. Per una persona diversa usa una nuova cartella dati; termina prima la voce.':'Profile not saved. Use a fresh data folder for a different person; end voice first.');}});
 setup.append(setupTitle,setupHint,...setupLabels,saveProfile,setupStatus);root.append(setup);assentLabel.append(assent,assentText);root.append(assentLabel);
 function paintSetup(){const it=state.lang==='it';setupTitle.textContent=it?'Il vostro primo incontro · configurazione':'Your first meeting · setup';setupHint.textContent=it?'Una persona per cartella dati. Lumi è un personaggio AI: età narrativa e genere si scelgono qui. La voce è una scelta separata. I ricordi sono ispezionabili da chi gestisce il computer.':'One person per data folder. Lumi is an AI character: choose story age and gender here. Voice is a separate casting choice. The computer operator can inspect saved memories.';const labels=it?['Modalità','Età della persona (o fittizia nella simulazione)','Genere di Lumi','Lingua di Lumi']:['Mode','Person’s age (or fictional rehearsal age)','Lumi’s gender','Lumi’s language'];setupLabels.forEach((label,i)=>label.children[0].textContent=labels[i]);if(mode.options){mode.options[0].text=it?'Simulazione con adulto':'Adult rehearsal';mode.options[1].text=it?'Adolescente supervisionato · Italia 14–17':'Supervised teen · Italy 14–17';gender.options[0].text=it?'Ragazza':'Girl';gender.options[1].text=it?'Ragazzo':'Boy';gender.options[2].text=it?'Neutro':'Neutral';}saveProfile.textContent=it?'Salva configurazione':'Save setup';assentText.textContent=it?'Voglio parlare con Lumi, un personaggio AI. Capisco che usa un servizio online e che posso fermarmi quando voglio.':'I want to talk with Lumi, an AI character. I understand it uses an online service and I can stop whenever I want.';mode.disabled=age.disabled=active||!!profile;gender.disabled=lang.disabled=saveProfile.disabled=assent.disabled=active;}
 const heading=el('h2'),adult=el('input'),build=el('input'),aLabel=el('label'),bLabel=el('label'),aText=el('span'),bText=el('span'),voice=el('select'),start=button('',connect),stop=button('',()=>end('ended')),info=el('p'),caption=el('p'),audio=el('audio');
 adult.type=build.type='checkbox';aLabel.append(adult,aText);bLabel.append(build,bText);voice.append(new Option('Marin','marin'),new Option('Cedar','cedar'));stop.id='voice-stop';audio.autoplay=true;info.setAttribute('role','status');caption.className='voice-caption';root.append(heading,aLabel,bLabel,voice,start,stop,info,caption,audio);


 const automatic=el('input'),noisy=el('input'),autoLabel=el('label'),noiseLabel=el('label'),autoText=el('span'),noiseText=el('span'),mic=button('',()=>{micOpen=!micOpen;stream?.getAudioTracks().forEach(t=>t.enabled=micOpen);paint();});
 automatic.type=noisy.type='checkbox';autoLabel.append(automatic,autoText);noiseLabel.append(noisy,noiseText);mic.id='voice-mic';let micOpen=false;
 root.append(autoLabel,noiseLabel,mic);
 const notesPanel=el('details'),notesHeading=el('summary'),notesHint=el('p'),notesList=el('div'),diagnosticsPanel=el('details'),diagnosticsHeading=el('summary'),diagnostics=el('pre');
 const diag={speech:0,cancelled:0,last:'',end:''};
 notesPanel.append(notesHeading,notesHint,notesList);diagnosticsPanel.append(diagnosticsHeading,diagnostics);root.append(notesPanel,diagnosticsPanel);
 let noteData={saved:[],pending:[]},notesLang=null;
 function paintNotes(){
  notesLang=state.lang;const it=state.lang==='it';notesHeading.textContent=it?'Ricordi per il prossimo incontro · prova supervisionata':'Memories for next time · supervised trial';
  notesHint.textContent=it?'Un solo profilo di prova. Ricordi e sintesi dei progetti vengono inviati a Lumi nei prossimi incontri. Le sintesi automatiche possono contenere errori: controllale o correggile.':'One test profile. Stored notes and project summaries are sent to Lumi at future meetings. Automatic summaries may contain errors: inspect or correct them.';
  diagnosticsHeading.textContent=it?'Diagnostica voce · senza audio o trascrizioni':'Voice diagnostics · no audio or transcripts';notesList.replaceChildren();
  async function review(id,action,text=''){if(active)end();try{await api('/api/voice/review',{id,action,text});await refreshNotes();}catch{notesHint.textContent=it?'Modifica non salvata. Riprova.':'Change not saved. Try again.';}}
  const nickname=el('input');nickname.id='profile-nickname';nickname.value=noteData.profile?.nickname||'';nickname.maxLength=40;nickname.setAttribute('aria-label',it?'Nome o soprannome salvato':'Saved name or nickname');async function editName(value){if(active){notesHint.textContent=it?'Termina prima la voce.':'End voice first.';return;}try{await api('/api/voice/edit_nickname',{nickname:value});await refreshNotes();}catch{notesHint.textContent=it?'Nome non salvato.':'Name not saved.';}}notesList.append(el('p',it?'Nome o soprannome salvato':'Saved name or nickname'),nickname,button(it?'Correggi nome':'Correct name',()=>editName(nickname.value)),button(it?'Dimentica nome':'Forget name',()=>editName('')));
  for(const n of noteData.pending){const row=el('div'),input=el('input');input.value=n.text;input.maxLength=240;input.setAttribute('aria-label',it?'Correggi il ricordo proposto':'Edit proposed memory');row.append(input,button(it?'Conserva':'Keep',()=>review(n.id,'keep',input.value)),button(it?'Scarta':'Discard',()=>review(n.id,'discard')));notesList.append(row);}
  for(const n of noteData.topics||[]){const row=el('div'),input=el('textarea');input.value=n.summary;input.maxLength=2000;input.setAttribute('aria-label',n.topic);row.append(el('strong',n.topic),input,el('p',n.open_question),button(it?'Correggi':'Correct',()=>review(n.id,'edit_topic',input.value)),button(it?'Dimentica progetto':'Forget project',()=>review(n.id,'forget_topic')));notesList.append(row);}
  notesList.append(el('p',(it?'Incontri con audio avviato: ':'Meetings with audio started: ')+(noteData.previous_meetings||0)),button(it?'Azzera gli incontri':'Reset meeting count',()=>review('','reset_history')));
  for(const n of noteData.saved){const row=el('div');row.append(el('p',n.text),button(it?'Dimentica':'Forget',()=>review(n.id,'forget')));notesList.append(row);}
 }
 async function refreshNotes(){try{noteData=await api('/api/voice/notes');paintNotes();}catch{}}
 let available=false,pc,stream,dc,session,timer,active=false,epoch=0,message='off',queue=Promise.resolve(),speech=0;
 function paint(){paintSetup();const it=state.lang==='it';autoText.textContent=it?'Memoria automatica · aggiorna e conserva sintesi di progetti, storie e interessi, per i prossimi incontri':'Automatic memory · update and keep summaries of projects, stories and interests for future meetings';noiseText.textContent=it?'Ambiente rumoroso · microfono spento finché lo attivi':'Noisy room · microphone off until you enable it';automatic.disabled=noisy.disabled=active;mic.hidden=!active||!noisy.checked;mic.disabled=!active||!stream;mic.textContent=it?(micOpen?'Spegni microfono':'Apri microfono per parlare'):(micOpen?'Mute microphone':'Open microphone to speak');if(notesLang!==state.lang)paintNotes();const w=words[state.lang];root.hidden=state.room!=='garden'||state.view!=='child';heading.textContent=w.title;aText.textContent=w.adult;bText.textContent=w.build;voice.setAttribute('aria-label',w.voice);start.textContent=w.start;stop.textContent=w.stop;info.textContent=w[message]||w.failed;start.disabled=!available||active||!profileReady;stop.disabled=!active;adult.disabled=build.disabled=voice.disabled=active;}
 function end(reason='ended'){if(reason==='identity_check'){adult.checked=assent.checked=false;}epoch++;active=false;clearTimeout(timer);if(session)api('/api/voice/stop',{session}).catch(()=>{});session=null;refreshNotes();dc?.close();pc?.close();stream?.getTracks().forEach(t=>t.stop());stream=null;pc=dc=null;audio.srcObject=null;caption.textContent='';diag.end=reason;diagnostics.textContent=JSON.stringify(diag);message=reason;paint();}
 function emit(data){if(dc?.readyState==='open')dc.send(JSON.stringify(data));}
 async function connect(){
  if(active)return;if(!adult.checked||!assent.checked||!profileReady){message='consent';paint();return;}
  active=true;const attempt=++epoch;message='connecting';paint();timer=setTimeout(()=>end('failed'),35000);
  try{
   const acquired=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:true}});if(attempt!==epoch){acquired.getTracks().forEach(t=>t.stop());return;}stream=acquired;micOpen=!noisy.checked;stream.getAudioTracks().forEach(t=>t.enabled=micOpen);paint();
   pc=new RTCPeerConnection();pc.ontrack=e=>{audio.srcObject=e.streams[0];audio.play().catch(()=>end('failed'));};stream.getTracks().forEach(t=>pc.addTrack(t,stream));
   pc.onconnectionstatechange=()=>{if(pc&&['failed','disconnected','closed'].includes(pc.connectionState)){diag.connection=pc.connectionState;end('failed');};};
   dc=pc.createDataChannel('oai-events');dc.onopen=()=>{message='listening';paint();emit({type:'response.create'});};dc.onmessage=e=>{let event;try{event=JSON.parse(e.data);}catch{return;}handle(event,attempt);};
   const offer=await pc.createOffer();await pc.setLocalDescription(offer);
   const answer=await api('/api/voice/start',{sdp:offer.sdp,lang:state.lang,voice:voice.value,adult:true,assent:true,build:build.checked,automatic_memory:automatic.checked});
   if(attempt!==epoch){api('/api/voice/stop',{session:answer.session}).catch(()=>{});return;}
   session=answer.session;clearTimeout(timer);timer=setTimeout(()=>end('time_limit'),Math.max(0,answer.expires_at*1000-Date.now()));await pc.setRemoteDescription({type:'answer',sdp:answer.sdp});
  }catch{if(attempt===epoch)end('failed');}
 }
 function handle(event,attempt){
  if(attempt===epoch){if(event.type==='input_audio_buffer.speech_started')diag.speech++;if(event.type==='response.done'){diag.last=event.response?.status||'unknown';if(diag.last==='cancelled')diag.cancelled++;}diagnostics.textContent=JSON.stringify(diag);}
  if(attempt!==epoch)return;
  if(event.type==='error'){end('failed');return;}
  if(event.type==='input_audio_buffer.speech_started'){speech++;message='listening';caption.textContent='';paint();}
  if(event.type==='response.output_audio_transcript.delta'){message='speaking';caption.textContent=(caption.textContent+event.delta).slice(-1500);paint();}
  if(event.type==='response.done'){
   const allCalls=(event.response?.output||[]).filter(o=>o.type==='function_call');const pause=allCalls.find(o=>o.name==='pause_for_identity');const calls=pause?[pause]:allCalls;const turn=speech;
   queue=queue.catch(()=>{}).then(async()=>{
    for(const call of calls){if(attempt!==epoch)return;let result;
     if(turn!==speech&&call.name!=='pause_for_identity')result={error:'interrupted_before_action'};
     else try{result=await api('/api/voice/tool',{session,call_id:call.call_id,name:call.name,args:JSON.parse(call.arguments)});if(result?.stop_session){end('identity_check');return;}await refreshNotes();await load();}catch(e){result={error:e.message};}
     if(attempt!==epoch)return;if(result?.stop_session){end('identity_check');return;}emit({type:'conversation.item.create',item:{type:'function_call_output',call_id:call.call_id,output:JSON.stringify(result)}});
    }if(calls.length&&attempt===epoch&&turn===speech)emit({type:'response.create'});
   });
  }
 }
 document.addEventListener('visibilitychange',()=>{if(document.hidden&&active)end();});window.addEventListener('pagehide',()=>end());
 document.querySelectorAll('[data-room]').forEach(b=>b.addEventListener('click',()=>{if(active)end();paint();}));
 ['language','view'].forEach(id=>$(id).addEventListener('change',()=>{if(active)end();paint();}));
 [mode,age,gender,lang,voice].forEach(field=>field.addEventListener('change',()=>{profileReady=false;setupStatus.textContent=state.lang==='it'?'Salva le modifiche prima di parlare.':'Save changes before talking.';paint();}));
 build.addEventListener('change',()=>{if(active)end();});
 audio.addEventListener('playing',()=>{if(session)api('/api/voice/met',{session}).then(()=>refreshNotes()).catch(()=>{});});
 api('/api/voice/profile').then(data=>{profile=data.profile;profileReady=!!profile;if(profile){mode.value=profile.mode;age.value=String(profile.age);gender.value=profile.gender;lang.value=profile.language;voice.value=profile.voice;}paint();}).catch(()=>{});
 window.PrimerVoice={paint,stop:()=>end()};refreshNotes();
 api('/api/voice/status').then(s=>{available=s.available;message=available?'ready':'off';paint();}).catch(()=>{message='failed';paint();});paint();
})();
