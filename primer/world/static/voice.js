'use strict';
(()=>{
 const words={it:{introduction_retry:'La visita non è stata confermata. Il microfono è spento: avvia una nuova conversazione per continuare.',time_limit:'La prova di cinque minuti è terminata. Microfono spento.',title:'Parla con Lumi',adult:'Confermo la prova per questa persona: sono il genitore/tutore presente (oppure l’adulto che simula). In modalità adolescente in Italia l’età minima è 14 anni. Audio e contesto sono inviati a OpenAI, con costi API.',build:'Consenti a Lumi di costruire nel Giardino durante questa conversazione',start:'Parla con Lumi',stop:'Termina voce',off:'Voce non configurata. Avvia il programma con --voice per la prova supervisionata.',ready:'Pronto · massimo 5 minuti per conversazione',connecting:'Collegamento…',listening:'Lumi ascolta',speaking:'Lumi sta rispondendo',ended:'Conversazione terminata. Microfono spento.',failed:'Collegamento non riuscito. Controlla microfono, rete e configurazione API.',voice:'Voce da provare',consent:'Servono configurazione salvata, approvazione del supervisore e consenso del partecipante.',identity_check:'Conversazione fermata: il supervisore deve verificare il profilo.'},en:{introduction_retry:'The visit was not confirmed. The microphone is off: start a new conversation to continue.',time_limit:'The five-minute trial has ended. Microphone off.',title:'Talk with Lumi',adult:'I approve this trial for this person as their present parent/guardian (or as the adult rehearsing). Supervised teen mode in Italy requires age 14+. Audio and context go to OpenAI and incur API charges.',build:'Allow Lumi to build in the Garden during this conversation',start:'Talk with Lumi',stop:'End voice',off:'Voice is not configured. Start the program with --voice for a supervised trial.',ready:'Ready · maximum 5 minutes per conversation',connecting:'Connecting…',listening:'Lumi is listening',speaking:'Lumi is responding',ended:'Conversation ended. Microphone off.',failed:'Could not connect. Check microphone, network and API configuration.',voice:'Voice to audition',consent:'Save the setup and confirm supervisor approval and participant agreement first.',identity_check:'Conversation stopped: the supervisor must check the profile.'}};
 Object.assign(words.it,{reconnecting:'La rete è instabile. Tentativo di ripristino…',connection_lost:'La connessione si è interrotta. Microfono spento; premi Parla per riprovare.',page_hidden:'Voce fermata perché la pagina è stata nascosta. Microfono spento.',page_left:'Voce fermata all’uscita dalla pagina. Microfono spento.',room_changed:'Voce fermata al cambio di stanza. Microfono spento.',settings_changed:'Voce fermata al cambio di impostazioni. Microfono spento.',introduction:'Introduzione accettata. Microfono spento durante il passaggio a Lumi.',audio_failed:'Il browser non ha avviato l’audio. Microfono spento.',provider_error:'Il servizio vocale ha rifiutato la conversazione. Microfono spento; controlla account e diagnostica.'});
 Object.assign(words.en,{reconnecting:'The network is unstable. Trying to recover…',connection_lost:'The connection was lost. Microphone off; press Talk to try again.',page_hidden:'Voice stopped because the page was hidden. Microphone off.',page_left:'Voice stopped when leaving the page. Microphone off.',room_changed:'Voice stopped when changing rooms. Microphone off.',settings_changed:'Voice stopped when changing settings. Microphone off.',introduction:'Introduction accepted. Microphone off while moving to Lumi.',audio_failed:'The browser could not start audio. Microphone off.',provider_error:'The voice service rejected the conversation. Microphone off; check account and diagnostics.'});
 const root=el('section',undefined,'voice-panel');$('play-panel').after(root);

 const setup=el('section'),setupTitle=el('h3'),setupHint=el('p'),setupStatus=el('p'),mode=el('select'),age=el('input'),gender=el('select'),lang=el('select'),assent=el('input'),assentLabel=el('label'),assentText=el('span');
 mode.id='profile-mode';age.id='profile-age';gender.id='profile-gender';lang.id='profile-language';assent.id='profile-assent';age.type='number';age.min='5';age.max='99';age.value='15';assent.type='checkbox';
 let introductionToken=null,transitionBusy=false,observerError='';
 let profile=null,profileReady=false,story=false,actor='lumi',characterData=null,introductionOffered=false,observeQueue=Promise.resolve(),briefTimer=null,pendingBrief=null,characterRevision=0,responding=false,userSpeaking=false;
 let generating=false,responseRequested=false,pendingResponseSpeech=null,briefInFlight=null,briefAckTimer=null,liveSync=true,disconnectTimer=null,ending=false,clientEvent=0,realtimeIssue='';
 const setupLabels=[el('label'),el('label'),el('label'),el('label')];[mode,age,gender,lang].forEach((field,i)=>{setupLabels[i].append(el('span'),field);});
 mode.append(new Option('Adult rehearsal','adult_rehearsal'),new Option('Supervised teen · Italy 14–17','supervised_teen_it'));mode.value='adult_rehearsal';
 gender.append(new Option('Girl','girl'),new Option('Boy','boy'),new Option('Neutral','neutral'));gender.value='girl';lang.append(new Option('Italiano','it'),new Option('English','en'));lang.value='it';
 const saveProfile=button('',async()=>{if(active)return;if(!adult.checked||!assent.checked){message='consent';paint();return;}try{profile=await api('/api/voice/configure_profile',{mode:mode.value,age:Number(age.value),gender:gender.value,language:lang.value,voice:voice.value,guardian:true,assent:true});profileReady=true;if(story)await refreshCharacter();setupStatus.textContent=state.lang==='it'?'Profilo salvato.':'Profile saved.';paint();}catch(e){const it=state.lang==='it';setupStatus.textContent=e.message==='age_not_eligible'?(it?'In Italia questa prova richiede 14–17 anni; attendiamo la verifica ZDR per età inferiori.':'This Italy trial requires age 14–17; younger ages await ZDR verification.'):(it?'Profilo non salvato. Per una persona diversa usa una nuova cartella dati; termina prima la voce.':'Profile not saved. Use a fresh data folder for a different person; end voice first.');}});
 setup.append(setupTitle,setupHint,...setupLabels,saveProfile,setupStatus);root.append(setup);assentLabel.append(assent,assentText);root.append(assentLabel);
 function paintSetup(){const it=state.lang==='it';setupTitle.textContent=it?'Il vostro primo incontro · configurazione':'Your first meeting · setup';setupHint.textContent=it?'Una persona per cartella dati. Lumi è un personaggio AI: età narrativa e genere si scelgono qui. La voce è una scelta separata. I ricordi sono ispezionabili da chi gestisce il computer.':'One person per data folder. Lumi is an AI character: choose story age and gender here. Voice is a separate casting choice. The computer operator can inspect saved memories.';const labels=it?['Modalità','Età della persona (o fittizia nella simulazione)','Genere di Lumi','Lingua di Lumi']:['Mode','Person’s age (or fictional rehearsal age)','Lumi’s gender','Lumi’s language'];setupLabels.forEach((label,i)=>label.children[0].textContent=labels[i]);if(mode.options){mode.options[0].text=it?'Simulazione con adulto':'Adult rehearsal';mode.options[1].text=it?'Adolescente supervisionato · Italia 14–17':'Supervised teen · Italy 14–17';gender.options[0].text=it?'Ragazza':'Girl';gender.options[1].text=it?'Ragazzo':'Boy';gender.options[2].text=it?'Neutro':'Neutral';}saveProfile.textContent=it?'Salva configurazione':'Save setup';assentText.textContent=it?'Voglio parlare con Lumi, un personaggio AI. Capisco che usa un servizio online e che posso fermarmi quando voglio.':'I want to talk with Lumi, an AI character. I understand it uses an online service and I can stop whenever I want.';if(story){setupHint.textContent=it?'Solo un adulto interpreta un bambino immaginario di 7–11 anni. Storia e personaggi sono finzione. Usa una cartella dati nuova.':'An adult plays a fictional child aged 7–11. Story and characters are fiction. Use a fresh data folder.';if(mode.options)mode.options[1].disabled=true;age.min='7';age.max='11';assentText.textContent=it?'Sono un adulto e interpreto un bambino immaginario; non sto collegando un bambino reale.':'I am an adult playing a fictional child; I am not connecting a real child.';}mode.disabled=age.disabled=active||!!profile;gender.disabled=lang.disabled=saveProfile.disabled=assent.disabled=active;}
 const heading=el('h2'),adult=el('input'),build=el('input'),aLabel=el('label'),bLabel=el('label'),aText=el('span'),bText=el('span'),voice=el('select'),start=button('',connect),stop=button('',()=>end('ended')),info=el('p'),caption=el('p'),audio=el('audio');
 adult.type=build.type='checkbox';aLabel.append(adult,aText);bLabel.append(build,bText);voice.append(new Option('Marin','marin'),new Option('Cedar','cedar'));stop.id='voice-stop';audio.autoplay=true;info.setAttribute('role','status');caption.className='voice-caption';root.append(heading,aLabel,bLabel,voice,start,stop,info,caption,audio);


 const automatic=el('input'),noisy=el('input'),autoLabel=el('label'),noiseLabel=el('label'),autoText=el('span'),noiseText=el('span'),mic=button('',()=>{micOpen=!micOpen;stream?.getAudioTracks().forEach(t=>t.enabled=micOpen);paint();});
 automatic.type=noisy.type='checkbox';autoLabel.append(automatic,autoText);noiseLabel.append(noisy,noiseText);mic.id='voice-mic';let micOpen=false;
 root.append(autoLabel,noiseLabel,mic);
 const notesPanel=el('details'),notesHeading=el('summary'),notesHint=el('p'),notesList=el('div'),diagnosticsPanel=el('details'),diagnosticsHeading=el('summary'),diagnostics=el('pre');
 const diag={speech:0,cancelled:0,last:'',end:'',briefing_version:0,briefing_sync:'ready'};
 const warning=el('p');warning.setAttribute('role','status');root.append(warning);
 notesPanel.append(notesHeading,notesHint,notesList);diagnosticsPanel.append(diagnosticsHeading,diagnostics);root.append(notesPanel,diagnosticsPanel);
 const characterPanel=el('details'),characterHeading=el('summary'),characterText=el('pre'),characterHint=el('p');
 const visit=button('',async()=>{
  if(transitionBusy||!introductionOffered||(!session&&!introductionToken))return;
  introductionToken=introductionToken||session;transitionBusy=true;end('introduction');paint();
  try{await observeQueue;await api('/api/voice/introduce',{session:introductionToken,accepted:true});
   introductionToken=null;introductionOffered=false;actor='lumi';state.room='lumi_house';await load();await refreshCharacter();message='ready';
  }catch(e){
   if(e.message==='memory_busy')message='memory_busy';
   else{
    introductionToken=null;introductionOffered=false;message='introduction_retry';
    // A lost HTTP reply may follow a committed introduction. Refresh before the next
    // manually started call so it opens with the authoritative actor.
    await refreshCharacter();
    if(actor==='lumi'){state.room='lumi_house';await load().catch(()=>{});}
   }
  }
  finally{transitionBusy=false;paint();}
 });visit.id='voice-visit-lumi';
 const forgetCharacter=button('',async()=>{if(active)return;try{await observeQueue;await api('/api/voice/forget_character',{});introductionToken=null;introductionOffered=false;observerError='';await refreshCharacter();await refreshNotes();}catch{characterHint.textContent=state.lang==='it'?'Termina la voce prima di cancellare.':'End voice before forgetting.';}});forgetCharacter.id='voice-forget-character';
 characterPanel.append(characterHeading,characterHint,characterText,forgetCharacter);root.append(visit,characterPanel);
 async function refreshCharacter(){if(!story)return;try{characterData=await api('/api/voice/character');actor=characterData.stage||'wizard';characterText.textContent=JSON.stringify(characterData,null,2);if(characterData.observer?.limit_reached)observerError=state.lang==='it'?'Limite memoria raggiunto per questa conversazione.':'Memory limit reached for this conversation.';if(characterData.observer?.error)observerError=state.lang==='it'?'Il Mago non ha salvato un aggiornamento. Controlla connessione e modello.':'The Wizard could not save an update. Check connection and model.';paint();}catch{}}
 function observe(role,id,text){if(!story||!automatic.checked||!session||!text)return;const token=session;observeQueue=observeQueue.catch(()=>{}).then(()=>api('/api/voice/observe',{session:token,event_id:role+':'+id,role,text})).catch(()=>{observerError=state.lang==='it'?'Invio alla memoria non riuscito.':'Sending to memory failed.';paint();});}
 function updateDiagnostics(){diagnostics.textContent=JSON.stringify(diag);}
 function safeDiagnostic(value){return typeof value==='string'&&/^[A-Za-z0-9_.\[\]-]{1,100}$/.test(value)?value:'unspecified';}
 function rememberError(error){diag.error={type:safeDiagnostic(error?.type),code:safeDiagnostic(error?.code),param:safeDiagnostic(error?.param)};updateDiagnostics();}
 function disableLiveSync(code){liveSync=false;pendingBrief=null;briefInFlight=null;clearTimeout(briefAckTimer);briefAckTimer=null;diag.briefing_sync=code;updateDiagnostics();paint();}
 function applyBrief(){
  if(!active||!liveSync||!pendingBrief||briefInFlight||responding||generating||responseRequested||userSpeaking||dc?.readyState!=='open')return;
  const b=pendingBrief;pendingBrief=null;
  if(typeof b.instructions!=='string'||!b.instructions.trim()||!Number.isInteger(b.version)){disableLiveSync('invalid_briefing');return;}
  const eventId='brief-'+epoch+'-'+(++clientEvent),attempt=epoch;
  briefInFlight={...b,eventId};diag.briefing_sync='awaiting_ack';updateDiagnostics();
  // Instructions are effective only after a matching session.updated response.
  if(!emit({event_id:eventId,type:'session.update',session:{type:'realtime',instructions:b.instructions}})){disableLiveSync('send_failed');return;}
  briefAckTimer=setTimeout(()=>{if(attempt===epoch&&briefInFlight?.eventId===eventId)disableLiveSync('ack_timeout');},6000);
 }
 async function pollBrief(attempt){
  if(!active||!story||attempt!==epoch)return;
  try{if(liveSync){const b=await api('/api/voice/briefing',{session});if(attempt!==epoch)return;if(b.instructions&&b.version!==characterRevision&&b.version!==briefInFlight?.version){pendingBrief=b;applyBrief();}}await refreshCharacter();}catch{}
  if(active&&attempt===epoch)briefTimer=setTimeout(()=>pollBrief(attempt),3000);
 }
 let noteData={saved:[],pending:[]},notesLang=null;
 function paintNotes(){
  notesLang=state.lang;const it=state.lang==='it';notesHeading.textContent=it?'Ricordi per il prossimo incontro · prova supervisionata':'Memories for next time · supervised trial';
  notesHint.textContent=it?'Un solo profilo di prova. Ricordi e sintesi dei progetti vengono inviati a Lumi nei prossimi incontri. Le sintesi automatiche possono contenere errori: controllale o correggile.':'One test profile. Stored notes and project summaries are sent to Lumi at future meetings. Automatic summaries may contain errors: inspect or correct them.';
  diagnosticsHeading.textContent=it?'Diagnostica voce · senza audio o trascrizioni':'Voice diagnostics · no audio or transcripts';notesList.replaceChildren();
  async function review(id,action,text=''){if(active)end();try{await api('/api/voice/review',{id,action,text});await refreshNotes();}catch{notesHint.textContent=it?'Modifica non salvata. Riprova.':'Change not saved. Try again.';}}
  const nickname=el('input');nickname.id='profile-nickname';nickname.value=noteData.profile?.nickname||'';nickname.maxLength=40;nickname.setAttribute('aria-label',it?'Nome o soprannome salvato':'Saved name or nickname');async function editName(value){if(active){notesHint.textContent=it?'Termina prima la voce.':'End voice first.';return;}try{await observeQueue;await api('/api/voice/edit_nickname',{nickname:value});if(story){introductionToken=null;introductionOffered=false;await refreshCharacter();}await refreshNotes();}catch{notesHint.textContent=it?'Nome non salvato.':'Name not saved.';}}notesList.append(el('p',it?'Nome o soprannome salvato':'Saved name or nickname'),nickname,button(story?(it?'Correggi nome e ricomincia gli incontri':'Correct name and restart encounters'):(it?'Correggi nome':'Correct name'),()=>editName(nickname.value)),button(story?(it?'Dimentica nome e incontri':'Forget name and encounters'):(it?'Dimentica nome':'Forget name'),()=>editName('')));
  for(const n of noteData.pending){const row=el('div'),input=el('input');input.value=n.text;input.maxLength=240;input.setAttribute('aria-label',it?'Correggi il ricordo proposto':'Edit proposed memory');row.append(input,button(it?'Conserva':'Keep',()=>review(n.id,'keep',input.value)),button(it?'Scarta':'Discard',()=>review(n.id,'discard')));notesList.append(row);}
  for(const n of noteData.topics||[]){const row=el('div'),input=el('textarea');input.value=n.summary;input.maxLength=2000;input.setAttribute('aria-label',n.topic);row.append(el('strong',n.topic),input,el('p',n.open_question),button(it?'Correggi':'Correct',()=>review(n.id,'edit_topic',input.value)),button(it?'Dimentica progetto':'Forget project',()=>review(n.id,'forget_topic')));notesList.append(row);}
  notesList.append(el('p',(it?'Incontri con audio avviato: ':'Meetings with audio started: ')+(noteData.previous_meetings||0)),button(it?'Azzera gli incontri':'Reset meeting count',()=>review('','reset_history')));
  for(const n of noteData.saved){const row=el('div');row.append(el('p',n.text),button(it?'Dimentica':'Forget',()=>review(n.id,'forget')));notesList.append(row);}
 }
 async function refreshNotes(){try{noteData=await api('/api/voice/notes');paintNotes();}catch{}}
 let available=false,pc,stream,dc,session,timer,active=false,epoch=0,message='off',queue=Promise.resolve(),speech=0;
 function paint(){paintSetup();const it=state.lang==='it';warning.textContent=active&&!liveSync?(it?'La voce continua. Gli aggiornamenti del contesto durante questa chiamata sono sospesi; i ricordi salvati saranno disponibili al prossimo incontro.':'Voice continues. Context updates during this call are paused; saved memories will be available at the next meeting.'):(active&&realtimeIssue?(it?'Una risposta vocale non è stata completata. La chiamata resta aperta: puoi parlare di nuovo.':'A voice response did not complete. The call remains open; you can speak again.'):'');warning.hidden=!warning.textContent;autoText.textContent=it?'Memoria automatica · aggiorna e conserva sintesi di progetti, storie e interessi, per i prossimi incontri':'Automatic memory · update and keep summaries of projects, stories and interests for future meetings';noiseText.textContent=it?'Ambiente rumoroso · microfono spento finché lo attivi':'Noisy room · microphone off until you enable it';automatic.disabled=noisy.disabled=active;mic.hidden=!active||!noisy.checked;mic.disabled=!active||!stream;mic.textContent=it?(micOpen?'Spegni microfono':'Apri microfono per parlare'):(micOpen?'Mute microphone':'Open microphone to speak');if(notesLang!==state.lang)paintNotes();const w=words[state.lang];root.hidden=!(state.room==='garden'||(story&&state.room==='lumi_house'))||state.view!=='child';heading.textContent=w.title;aText.textContent=w.adult;bText.textContent=w.build;voice.setAttribute('aria-label',w.voice);start.textContent=w.start;stop.textContent=w.stop;info.textContent=w[message]||w.failed;start.disabled=!available||active||!profileReady||(story&&(!profile||profile.mode!=='adult_rehearsal'||profile.age<7||profile.age>11));stop.disabled=!active;start.disabled=start.disabled||transitionBusy||!!introductionToken;adult.disabled=build.disabled=voice.disabled=active;bLabel.hidden=story;build.disabled=story||active;if(message==='memory_busy')info.textContent=it?'Il Mago sta salvando i ricordi. Attendi qualche secondo, poi riprova.':'The Wizard is saving memories. Wait a few seconds, then try again.';if(story){heading.textContent=start.textContent=actor==='wizard'?(it?'Parla con il Mago':'Talk with the Wizard'):w.title;aText.textContent=it?'Confermo: sono un adulto che interpreta un bambino immaginario di 7–11 anni. Audio e contesto sono inviati a OpenAI e comportano costi API.':'I confirm I am an adult playing a fictional child aged 7–11. Audio and context go to OpenAI and incur API charges.';autoText.textContent=it?'Memoria con Mago in sottofondo: un modello aggiuntivo elabora le trascrizioni completate, conserva sintesi locali e comporta costi API.':'Background Wizard memory: an additional model processes completed transcripts, keeps local summaries and incurs API charges.';if(message==='listening'||message==='speaking')info.textContent=actor==='wizard'?(it?'Il Mago è in conversazione':'The Wizard is in conversation'):w[message];}visit.hidden=!story||!introductionOffered;visit.disabled=transitionBusy||(!session&&!introductionToken);visit.textContent=it?'Visita Lumi':'Visit Lumi';characterPanel.hidden=!story;characterHeading.textContent=it?'Ispezione personaggio · solo adulto':'Character inspection · adult only';characterHint.textContent=observerError||(it?'Le interpretazioni possono essere errate. Le risposte generate non sono necessariamente state ascoltate.':'Interpretations may be wrong. Generated responses were not necessarily heard.');forgetCharacter.textContent=it?'Cancella ricordi e mentalità derivati':'Forget derived memories and mindset';forgetCharacter.disabled=active;}
 function end(reason='ended'){
  if(ending||(!active&&!session&&!pc&&!stream))return;
  ending=true;
  if(reason==='identity_check'){adult.checked=assent.checked=false;introductionToken=null;introductionOffered=false;}
  epoch++;active=false;clearTimeout(timer);clearTimeout(briefTimer);clearTimeout(briefAckTimer);clearTimeout(disconnectTimer);
  briefTimer=briefAckTimer=disconnectTimer=null;pendingBrief=briefInFlight=null;responding=userSpeaking=generating=responseRequested=false;pendingResponseSpeech=null;
  const token=session,oldChannel=dc,oldConnection=pc,oldStream=stream;session=null;stream=null;pc=dc=null;
  // Detach before closing: close callbacks may be synchronous in some browsers.
  if(oldChannel){oldChannel.onclose=oldChannel.onmessage=oldChannel.onopen=null;try{oldChannel.close();}catch{}}
  if(oldConnection){oldConnection.onconnectionstatechange=oldConnection.ontrack=null;try{oldConnection.close();}catch{}}
  oldStream?.getTracks().forEach(t=>t.stop());audio.srcObject=null;caption.textContent='';
  if(token){if(story)observeQueue=observeQueue.catch(()=>{}).then(()=>api('/api/voice/stop',{session:token})).catch(()=>{});else api('/api/voice/stop',{session:token}).catch(()=>{});}
  refreshNotes();diag.end=reason;updateDiagnostics();message=reason;paint();ending=false;
 }
 function emit(data){if(dc?.readyState!=='open')return false;try{dc.send(JSON.stringify(data));return true;}catch{return false;}}
 function flushResponse(){
  if(pendingResponseSpeech===null)return;
  if(pendingResponseSpeech!==speech){pendingResponseSpeech=null;return;}
  if(!active||generating||responding||responseRequested||userSpeaking||dc?.readyState!=='open')return;
  pendingResponseSpeech=null;responseRequested=true;
  if(!emit({type:'response.create',event_id:'reply-'+epoch+'-'+(++clientEvent)})){responseRequested=false;end('connection_lost');}
 }
 function requestResponse(turn=speech){pendingResponseSpeech=turn;flushResponse();}
 async function connect(){
  if(active)return;if(!adult.checked||!assent.checked||!profileReady){message='consent';paint();return;}
  if(story&&(!profile||profile.mode!=='adult_rehearsal'||profile.age<7||profile.age>11)){message='consent';paint();return;}
  active=true;introductionOffered=false;liveSync=true;realtimeIssue='';pendingBrief=briefInFlight=null;responding=userSpeaking=generating=responseRequested=false;pendingResponseSpeech=null;
  diag.briefing_sync='ready';diag.end='';delete diag.error;const attempt=++epoch;message='connecting';paint();timer=setTimeout(()=>{if(attempt===epoch)end('failed');},35000);
  try{
   await observeQueue;if(attempt!==epoch)return;
   const acquired=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:true}});if(attempt!==epoch){acquired.getTracks().forEach(t=>t.stop());return;}stream=acquired;micOpen=!noisy.checked;stream.getAudioTracks().forEach(t=>t.enabled=micOpen);paint();
   const connection=new RTCPeerConnection();pc=connection;
   connection.ontrack=e=>{if(attempt!==epoch)return;audio.srcObject=e.streams[0];audio.play().catch(()=>{if(attempt===epoch)end('audio_failed');});};stream.getTracks().forEach(t=>connection.addTrack(t,stream));
   connection.onconnectionstatechange=()=>{
    if(attempt!==epoch||!active)return;const status=connection.connectionState;diag.connection=safeDiagnostic(status);updateDiagnostics();
    if(status==='failed'||status==='closed'){end('connection_lost');return;}
    if(status==='disconnected'&&disconnectTimer===null){message='reconnecting';paint();disconnectTimer=setTimeout(()=>{disconnectTimer=null;if(attempt===epoch&&connection.connectionState==='disconnected')end('connection_lost');},8000);}
    if(status==='connected'){clearTimeout(disconnectTimer);disconnectTimer=null;if(message==='reconnecting'){message=responding?'speaking':'listening';paint();}}
   };
   const channel=connection.createDataChannel('oai-events');dc=channel;
   channel.onopen=()=>{if(attempt!==epoch)return;message='listening';paint();requestResponse();};
   channel.onclose=()=>{if(attempt===epoch&&active)end('connection_lost');};
   channel.onmessage=e=>{let event;try{event=JSON.parse(e.data);}catch{return;}handle(event,attempt);};
   const offer=await connection.createOffer();await connection.setLocalDescription(offer);
   const answer=await api('/api/voice/start',{sdp:offer.sdp,lang:state.lang,voice:voice.value,adult:true,assent:true,build:build.checked,automatic_memory:automatic.checked});
   if(attempt!==epoch){api('/api/voice/stop',{session:answer.session}).catch(()=>{});return;}
   session=answer.session;actor=answer.actor||'lumi';characterRevision=answer.character_revision||0;diag.briefing_version=characterRevision;updateDiagnostics();if(story)briefTimer=setTimeout(()=>pollBrief(attempt),3000);paint();clearTimeout(timer);timer=setTimeout(()=>{if(attempt===epoch)end('time_limit');},Math.max(0,answer.expires_at*1000-Date.now()));await connection.setRemoteDescription({type:'answer',sdp:answer.sdp});
  }catch(e){if(attempt===epoch)end(e.message==='memory_busy'?'memory_busy':'failed');}
 }
 function handle(event,attempt){
  if(attempt!==epoch||!active)return;
  if(event.type==='input_audio_buffer.speech_started')diag.speech++;
  if(event.type==='response.done'){diag.last=safeDiagnostic(event.response?.status);if(diag.last==='cancelled')diag.cancelled++;}
  updateDiagnostics();
  if(event.type==='error'){
   const error=event.error||{};rememberError(error);
   // Request failures are not transport failures. In particular, VAD can start a
   // response before a concurrent client response.create reaches the service.
   if(['conversation_already_has_active_response','response_already_in_progress','response_in_progress'].includes(error.code)){responseRequested=false;generating=true;pendingResponseSpeech=null;return;}
   const sessionError=typeof error.param==='string'&&(error.param==='session'||error.param.startsWith('session.'));
   if(briefInFlight&&(error.event_id===briefInFlight.eventId||sessionError||(!error.event_id&&error.type==='invalid_request_error'))){disableLiveSync('update_rejected');return;}
   if(sessionError&&story){disableLiveSync('update_rejected');return;}
   if(['authentication_error','permission_error'].includes(error.type)||['invalid_api_key','insufficient_quota','billing_hard_limit_reached'].includes(error.code)){end('provider_error');return;}
   responseRequested=false;pendingResponseSpeech=null;realtimeIssue='request_failed';paint();return;
  }
  if(event.type==='session.updated'&&briefInFlight&&event.session?.instructions===briefInFlight.instructions){
   characterRevision=briefInFlight.version;diag.briefing_version=characterRevision;diag.briefing_sync='ready';clearTimeout(briefAckTimer);briefAckTimer=null;briefInFlight=null;updateDiagnostics();applyBrief();return;
  }
  if(event.type==='response.created'){generating=true;responseRequested=false;responding=true;realtimeIssue='';paint();}
  if(event.type==='input_audio_buffer.speech_started'){userSpeaking=true;speech++;pendingResponseSpeech=null;message='listening';caption.textContent='';paint();}
  if(event.type==='input_audio_buffer.speech_stopped')userSpeaking=false;
  if(event.type==='output_audio_buffer.started')responding=true;
  if(event.type==='output_audio_buffer.stopped'||event.type==='output_audio_buffer.cleared'){responding=false;flushResponse();applyBrief();}
  if(event.type==='conversation.item.input_audio_transcription.completed')observe('user',event.item_id||event.event_id,event.transcript);
  if(event.type==='response.output_audio_transcript.delta'){message='speaking';caption.textContent=(caption.textContent+event.delta).slice(-1500);paint();}
  if(event.type==='response.done'){
   generating=responseRequested=false;
   const completed=event.response?.status==='completed',output=event.response?.output||[];
   const hasAudio=output.some(item=>item.type==='message'&&(item.content||[]).some(c=>c.type==='audio'||c.type==='output_audio'||typeof c.transcript==='string'));
   if(!completed||!hasAudio)responding=false;
   if(event.response?.status==='failed'){rememberError(event.response.status_details?.error);realtimeIssue='response_failed';paint();}
   if(completed)for(const item of output){if(item.type==='message'&&item.role==='assistant'){const text=(item.content||[]).map(c=>c.transcript||c.text||'').join('\n');observe('assistant',item.id||event.response.id,text);}}
   const allCalls=output.filter(o=>o.type==='function_call'),pause=allCalls.find(o=>o.name==='pause_for_identity');
   // Cancelled/failed generations must not mutate the world or introduce Lumi.
   // Identity safety pauses still take priority, even after an interruption.
   const calls=pause?[pause]:(completed?allCalls:[]),turn=speech;
   queue=queue.catch(()=>{}).then(async()=>{
    for(const call of calls){if(attempt!==epoch)return;let result;
     if(turn!==speech&&call.name!=='pause_for_identity')result={error:'interrupted_before_action'};
     else try{result=await api('/api/voice/tool',{session,call_id:call.call_id,name:call.name,args:JSON.parse(call.arguments)});if(result?.stop_session){end('identity_check');return;}if(result?.offer_introduction){introductionOffered=true;paint();}await refreshNotes();await load();}catch(e){result={error:e.message};}
     if(attempt!==epoch)return;emit({type:'conversation.item.create',item:{type:'function_call_output',call_id:call.call_id,output:JSON.stringify(result)}});
    }
    if(calls.length&&attempt===epoch&&turn===speech)requestResponse(turn);
    if(attempt===epoch){flushResponse();applyBrief();}
   });
   if(!calls.length){flushResponse();applyBrief();}
  }
 }
 document.addEventListener('visibilitychange',()=>{if(document.hidden&&active)end('page_hidden');});window.addEventListener('pagehide',()=>end('page_left'));
 document.querySelectorAll('[data-room]').forEach(b=>b.addEventListener('click',()=>{if(active)end('room_changed');paint();}));
 ['language','view'].forEach(id=>$(id).addEventListener('change',()=>{if(active)end('settings_changed');paint();}));
 [mode,age,gender,lang,voice].forEach(field=>field.addEventListener('change',()=>{profileReady=false;setupStatus.textContent=state.lang==='it'?'Salva le modifiche prima di parlare.':'Save changes before talking.';paint();}));
 build.addEventListener('change',()=>{if(active)end('settings_changed');});
 audio.addEventListener('playing',()=>{if(session)api('/api/voice/met',{session}).then(()=>refreshNotes()).catch(()=>{});});
 api('/api/voice/profile').then(data=>{profile=data.profile;profileReady=!!profile;if(profile){mode.value=profile.mode;age.value=String(profile.age);gender.value=profile.gender;lang.value=profile.language;voice.value=profile.voice;}paint();}).catch(()=>{});
 window.PrimerVoice={paint,stop:()=>end()};refreshNotes();
 api('/api/voice/status').then(s=>{available=s.available;story=!!s.story;if(story&&!profile){mode.value='adult_rehearsal';age.value='9';}message=available?'ready':'off';paint();refreshCharacter();}).catch(()=>{message='failed';paint();});paint();
})();
