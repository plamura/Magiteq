'use strict';
(() => {
  const words = {
    it: {
      language:'Lingua', eyebrow:'UN CONFRONTO, DUE PROSPETTIVE', title:'Due modi di incontrare Lumi.',
      lede:'Le stesse parole, due risposte. Scopriamo quale lascia più spazio a una voce di bambina, a un pensiero proprio e a un’amicizia che cresce.',
      method:'Entrambe le architetture usano GPT-5.4 con ragionamento medio. Il sistema attuale è adattato al testo: questa prova non confronta direttamente la sua voce Realtime. A e B restano anonimi fino alla rivelazione.',
      setupTag:'01 · PREPARA LA PROVA', setupTitle:'Un personaggio immaginario, interpretato da te.',
      setupHint:'Prova risposte spontanee, un piccolo disaccordo e un ritorno a qualcosa lasciato in sospeso. Entrambe le versioni ricevono esattamente le tue parole.',
      nickname:'Nome di fantasia', age:'Età del personaggio', gender:'Personaggio e Lumi', girl:'Bambina', boy:'Bambino', neutral:'Neutro',
      adult:'Sono adulto/a e svolgo io questa prova.', fictional:'Uso solo un personaggio e situazioni immaginari, senza dati di bambini reali.',
      retain:'Accetto di salvare sul mio computer i dialoghi completi e le valutazioni di questa prova, fino alla loro eliminazione.',
      dataNote:'Le richieste e il contesto sono inviati a OpenAI e comportano costi API. La voce facoltativa ha un costo aggiuntivo. Questa prova non attiva la conservazione zero dei dati presso il fornitore.',
      create:'Prepara il confronto', resumeLabel:'Oppure riprendi una prova salvata', resume:'Riprendi',
      trialTag:'02 · OSSERVA LE DIFFERENZE', introduce:'Incontra Lumi · A e B', return:'Inizia l’incontro successivo',
      wizardScene:'Con il Mago', lumiScene:'A casa di Lumi',
      sceneStart:'Conserva almeno uno scambio con il Mago per rendere disponibile la presentazione a Lumi.',
      scenePending:'Prima di cambiare incontro, conserva o scarta lo scambio in sospeso qui sopra. Se le risposte sono ancora in preparazione, puoi attendere o scartare.',
      sceneInvite:'Quando accetti la presentazione, premi «Incontra Lumi · A e B». Dire sì al Mago nel testo non cambia da solo il personaggio con cui stai parlando.',
      sceneLumi:'Ora scrivi a Lumi in entrambe le versioni. Puoi iniziare con «Ciao Lumi!». A e B mantengono la stessa identità e le loro memorie separate.',
      sceneReturn:'Stai parlando con Lumi in entrambe le versioni. Per il ritorno successivo, conserva prima almeno uno scambio in questo incontro.',
      sceneLimit:'I 18 tentativi comprendono il Mago, Lumi e i ritorni. Questa prova li ha esauriti: puoi valutarla ed esportarla, poi iniziare un nuovo confronto.',
      sceneRevealed:'Hai rivelato le architetture e concluso questa prova. Per continuare a conversare, avvia un nuovo confronto.',
      introduced:'La presentazione è avvenuta in A e B. Ora stai parlando con Lumi.', returned:'È iniziata una nuova visita a Lumi in A e B.',
      messageWizard:'Che cosa dici al Mago?', messageLumi:'Che cosa dici a Lumi?',
      draftTag:'SCAMBIO PROPOSTO · ANCORA DA CONSERVARE', accept:'Conserva questo scambio', discard:'Scarta questo scambio',
      draftNote:'Solo uno scambio conservato entra nella storia e nelle memorie. Scartarlo non annulla necessariamente il costo delle richieste già avviate.',
      messageLabel:'Che cosa dice il tuo personaggio?', send:'Invia a entrambe le versioni', retry:'Riprova lo stesso invio',
      ratingTag:'03 · PRIMA DI CONOSCERE GLI AUTORI', ratingTitle:'Quale incontro ti ha convinto?',
      ratingHint:'Valuta da 1 (poco) a 5 (molto), oppure lascia un asse non valutato. Serve almeno un asse valutato per entrambe le risposte. Nessun voto è preselezionato. La continuità può non essere ancora osservabile.',
      ratingRound:'Scambio da valutare', preference:'Nel complesso preferisco', choose:'Scegli…', tie:'Alla pari', neither:'Nessuna delle due',
      comment:'Una nota (facoltativa)', saveRating:'Salva la valutazione', stopAudio:'Ferma l’ascolto', conclusionTitle:'Quando hai finito',
      reveal:'Rivela le architetture', export:'Scarica il resoconto JSON', newTrial:'Un nuovo confronto', inspect:'Esamina prospettive e memorie',
      inspectHint:'Materiale di lavoro per l’adulto: interpretazioni di personaggi immaginari, non valutazioni psicologiche di persone reali.',
      delete:'Elimina questa prova dal computer', deleteWarning:'Verranno eliminati dialoghi e valutazioni locali di questa prova. L’azione non può essere annullata e non elimina eventuali copie già esportate o dati presso il fornitore.',
      deleteYes:'Sì, elimina', keep:'Conserva', footer:'Laboratorio narrativo Magiteq · Solo prove adulte di finzione · Nessun microfono',
      wizard:'Mago', lumi:'Lumi', encounter:'Incontro', round:'Scambio', years:'anni', blind:'A e B anonimi', revealed:'Architetture rivelate · sola lettura',
      attempts:'tentativi utilizzati', rated:'scambi valutati', notRated:'Non valutato', listen:'Ascolta', rateFirst:'Valuta prima di ascoltare',
      generating:'Le due risposte sono in preparazione…', draftReady:'Leggi, poi scegli se conservare lo scambio.', draftFailed:'Lo scambio non è riuscito.',
      generationNote:'Le memorie non cambiano finché non conservi entrambe le risposte. Puoi scartare anche mentre la preparazione è in corso.',
      sendHint:'Scrivi al massimo 2.000 caratteri. Gli spunti riempiono il campo senza inviarlo. Limite: 18 tentativi per prova, inclusi quelli scartati o falliti.',
      revealNote:'Dopo almeno una valutazione puoi rivelare le architetture. La rivelazione conclude la prova: dialoghi e voti non saranno più modificabili.',
      savedRatings:'Valutazioni salvate', revealSaving:'Attendi il completamento dell’operazione in corso.',
      revealPending:'C’è ancora uno scambio proposto da conservare o scartare. La valutazione di uno scambio precedente resta salvata. Puoi risolvere quello in sospeso con i pulsanti qui sotto, poi rivelare le architetture.',
      revealNeedsRating:'Non risulta ancora una valutazione salvata. Valuta almeno un aspetto per A e B, scegli la preferenza complessiva e premi «Salva la valutazione». Conservare lo scambio e salvare la valutazione sono due azioni distinte.',
      revealReady:'Puoi rivelare le architetture. Questo conclude la prova: dialoghi e voti non saranno più modificabili.',
      keepPending:'Conserva lo scambio in sospeso', discardPending:'Scarta lo scambio in sospeso', refreshState:'Aggiorna lo stato',
      revealedNote:'Questa prova è conclusa. Puoi ascoltare gli scambi già valutati, esaminare le prospettive o scaricare il resoconto.',
      currentTitle:'Interprete + editor', currentDescription:'L’interprete scrive dalla prospettiva del personaggio; l’editor aggiorna poi memorie e intenzioni. Versione testuale del sistema attuale.',
      authorTitle:'Autore centrale', authorDescription:'L’autore vede i personaggi e la storia, scrive la battuta e propone gli aggiornamenti alla prospettiva del personaggio presente e ai propri appunti.',
      saved:'Scambio conservato.', discarded:'Scambio scartato.', ratingSaved:'Valutazione salvata.', deleted:'Prova eliminata.', created:'Confronto pronto. Puoi iniziare dal Mago.',
      audioLoading:'Preparazione della voce AI…', audioPlaying:'Voce AI', audioReady:'Voce AI pronta: premi il tasto di riproduzione.', exported:'Resoconto scaricato.',
      missingKey:'Apri il collegamento completo stampato dal programma, compresa la parte dopo #. Non condividere quel collegamento.',
      api_unavailable:'La chiave API non è configurata. Riavvia il programma e inseriscila nel terminale; non qui.',
      offline:'Il programma locale non risponde. Controlla che sia aperto. Un nuovo tentativo dello stesso invio riutilizza la richiesta già creata.',
      unauthorized:'Il collegamento di accesso non è valido. Riapri quello stampato dal programma.', forbidden:'Accesso non consentito.',
      invalid_request:'Controlla i campi richiesti e la lunghezza del testo.', invalid_nickname:'Usa un nome di fantasia breve, senza numeri, indirizzi o collegamenti.',
      adult_fiction_consent_required:'Servono le tre conferme per una prova adulta di finzione con salvataggio locale.',
      rating_required:'Valuta almeno un asse per entrambe le risposte e indica la preferenza complessiva.',
      trial_limit:'Questa prova ha raggiunto il limite di 18 tentativi. Puoi valutare, rivelare o iniziarne un’altra.',
      generation_busy:'Altre richieste sono ancora in corso. Riprova tra poco.', finish_pending_exchange:'Conserva o scarta lo scambio in sospeso prima di continuare.',
      trial_revealed:'Le architetture sono state rivelate: questa prova è di sola lettura.', trial_unavailable:'Questa prova non è più disponibile.',
      exchange_unavailable:'Questo scambio non è più disponibile. La prova verrà aggiornata.', exchange_required:'Conserva prima uno scambio in questo incontro.',
      introduction_unavailable:'La presentazione a Lumi non è disponibile in questo momento.', encounter_unavailable:'Non è possibile iniziare un altro incontro.',
      audio_busy:'Questa voce è già in preparazione. Riprova tra poco.', speech_limit:'Raggiunto il limite delle richieste vocali per questa prova.',
      audio_failed:'Non è stato possibile preparare l’audio.', generation_failed:'Non è stato possibile completare lo scambio. Scartalo e riprova.',
      providerError:'La richiesta API non è riuscita. Controlla la chiave, l’accesso al modello e il credito del progetto.',
      invalidPatch:'La risposta non rispettava il formato o i limiti delle memorie. Non è stata conservata.',
      unreadable:'Alcune prove salvate non sono state caricate. I file originali non sono stati eliminati.',
      error:'L’operazione non è riuscita. Nessun messaggio tecnico del fornitore viene mostrato qui.'
    },
    en: {
      language:'Language', eyebrow:'ONE COMPARISON, TWO PERSPECTIVES', title:'Two ways to meet Lumi.',
      lede:'The same words, two replies. Let’s discover which leaves more room for a child’s voice, a mind of her own, and a friendship that grows.',
      method:'Both architectures use GPT-5.4 with medium reasoning. The current system is adapted to text: this does not directly compare its Realtime voice. A and B stay anonymous until you reveal them.',
      setupTag:'01 · PREPARE THE TRIAL', setupTitle:'An imaginary child, played by you.',
      setupHint:'Try spontaneous replies, a small disagreement, and a return to something unfinished. Both versions receive exactly the same words from you.',
      nickname:'Fictional name', age:'Character’s age', gender:'Character and Lumi', girl:'Girl', boy:'Boy', neutral:'Neutral',
      adult:'I am an adult and will carry out this trial myself.', fictional:'I will use only fictional characters and situations, without real children’s information.',
      retain:'I agree to save the complete trial dialogue and ratings on this computer until I delete them.',
      dataNote:'Requests and context are sent to OpenAI and incur API charges. Optional speech costs extra. This trial does not enable Zero Data Retention at the provider.',
      create:'Prepare comparison', resumeLabel:'Or resume a saved trial', resume:'Resume',
      trialTag:'02 · NOTICE THE DIFFERENCES', introduce:'Meet Lumi · A and B', return:'Begin the next encounter',
      wizardScene:'With the Wizard', lumiScene:'At Lumi’s house',
      sceneStart:'Keep at least one exchange with the Wizard to make the introduction to Lumi available.',
      scenePending:'Before changing encounters, keep or discard the pending exchange above. If replies are still being prepared, you can wait or discard.',
      sceneInvite:'When you accept the introduction, press “Meet Lumi · A and B”. Saying yes to the Wizard in the text does not switch the character you are speaking to.',
      sceneLumi:'You are now writing to Lumi in both versions. You can begin with “Hi Lumi!”. A and B keep the same identities and their separate memories.',
      sceneReturn:'You are speaking with Lumi in both versions. To begin another return visit, first keep at least one exchange in this encounter.',
      sceneLimit:'The 18 attempts cover the Wizard, Lumi and return visits together. This trial has used them all: you can rate and export it, then start a new comparison.',
      sceneRevealed:'You revealed the architectures and ended this trial. Start a new comparison to continue talking.',
      introduced:'The introduction has taken place in A and B. You are now speaking with Lumi.', returned:'A new visit to Lumi has begun in A and B.',
      messageWizard:'What do you say to the Wizard?', messageLumi:'What do you say to Lumi?',
      draftTag:'PROPOSED EXCHANGE · NOT YET KEPT', accept:'Keep this exchange', discard:'Discard this exchange',
      draftNote:'Only a kept exchange enters the history and memories. Discarding it does not necessarily cancel the cost of requests already started.',
      messageLabel:'What does your character say?', send:'Send to both versions', retry:'Retry the same request',
      ratingTag:'03 · BEFORE MEETING THE AUTHORS', ratingTitle:'Which encounter convinced you?',
      ratingHint:'Score from 1 (little) to 5 (much), or leave an axis unscored. At least one axis must be scored for both replies. Nothing is preselected. Continuity may not yet be assessable.',
      ratingRound:'Exchange to rate', preference:'Overall, I prefer', choose:'Choose…', tie:'A tie', neither:'Neither',
      comment:'A note (optional)', saveRating:'Save rating', stopAudio:'Stop listening', conclusionTitle:'When you have finished',
      reveal:'Reveal architectures', export:'Download JSON report', newTrial:'A new comparison', inspect:'Inspect perspectives and memories',
      inspectHint:'Working material for the adult: interpretations of fictional characters, not psychological assessments of real people.',
      delete:'Delete this trial from the computer', deleteWarning:'This permanently deletes this trial’s local dialogue and ratings. It does not delete copies you already exported or data held by the provider.',
      deleteYes:'Yes, delete', keep:'Keep', footer:'Magiteq narrative laboratory · Adult fictional trials only · No microphone',
      wizard:'Wizard', lumi:'Lumi', encounter:'Encounter', round:'Exchange', years:'years', blind:'A and B anonymous', revealed:'Architectures revealed · read only',
      attempts:'attempts used', rated:'exchanges rated', notRated:'Not scored', listen:'Listen', rateFirst:'Rate before listening',
      generating:'Both replies are being prepared…', draftReady:'Read, then decide whether to keep the exchange.', draftFailed:'The exchange could not be completed.',
      generationNote:'Memories do not change until you keep both replies. You can also discard while preparation is still running.',
      sendHint:'Write up to 2,000 characters. Suggestions fill the field without sending it. Limit: 18 attempts per trial, including discarded or failed attempts.',
      revealNote:'After at least one rating, you can reveal the architectures. Revealing ends the trial: dialogue and ratings can no longer be edited.',
      savedRatings:'Saved ratings', revealSaving:'Wait for the current operation to finish.',
      revealPending:'A proposed exchange still needs to be kept or discarded. Any earlier rating remains saved. You can resolve the pending exchange with the buttons below, then reveal the architectures.',
      revealNeedsRating:'No saved rating is recorded yet. Score at least one aspect for A and B, choose an overall preference, and press “Save rating”. Keeping an exchange and saving its rating are separate actions.',
      revealReady:'You can reveal the architectures. This ends the trial: dialogue and ratings can no longer be edited.',
      keepPending:'Keep pending exchange', discardPending:'Discard pending exchange', refreshState:'Refresh status',
      revealedNote:'This trial has ended. You can listen to rated exchanges, inspect the perspectives, or download the report.',
      currentTitle:'Performer + editor', currentDescription:'The performer writes from the character’s perspective; the editor then updates memories and intentions. A text adaptation of the current system.',
      authorTitle:'Central author', authorDescription:'The author sees the cast and story, writes the line, and proposes updates to the present character’s perspective and the author’s own notes.',
      saved:'Exchange kept.', discarded:'Exchange discarded.', ratingSaved:'Rating saved.', deleted:'Trial deleted.', created:'The comparison is ready. You can begin with the Wizard.',
      audioLoading:'Preparing AI speech…', audioPlaying:'AI-generated voice', audioReady:'AI speech is ready: press the playback button.', exported:'Report downloaded.',
      missingKey:'Open the complete link printed by the program, including the part after #. Keep that link private.',
      api_unavailable:'The API key is not configured. Restart the program and enter it in the terminal, not here.',
      offline:'The local program is not responding. Check that it is still running. Retrying the same text reuses the request already created.',
      unauthorized:'This access link is invalid. Reopen the link printed by the program.', forbidden:'Access is not permitted.',
      invalid_request:'Check the required fields and the text length.', invalid_nickname:'Use a short fictional name, without numbers, addresses, or links.',
      adult_fiction_consent_required:'All three confirmations are required for an adult fictional trial with local saving.',
      rating_required:'Score at least one axis for both replies and choose an overall preference.',
      trial_limit:'This trial has reached its 18-attempt limit. You can rate, reveal, or start another one.',
      generation_busy:'Other requests are still running. Try again shortly.', finish_pending_exchange:'Keep or discard the pending exchange before continuing.',
      trial_revealed:'The architectures have been revealed: this trial is now read only.', trial_unavailable:'This trial is no longer available.',
      exchange_unavailable:'This exchange is no longer available. The trial will be refreshed.', exchange_required:'Keep an exchange in this encounter first.',
      introduction_unavailable:'An introduction to Lumi is not available at this point.', encounter_unavailable:'Another encounter cannot be started.',
      audio_busy:'This voice is already being prepared. Try again shortly.', speech_limit:'This trial has reached its speech-request limit.',
      audio_failed:'The audio could not be prepared.', generation_failed:'The exchange could not be completed. Discard it and try again.',
      providerError:'The API request failed. Check the key, model access, and project credit.',
      invalidPatch:'The response did not meet the format or memory limits. It was not kept.',
      unreadable:'Some saved trials could not be loaded. Their original files were not deleted.',
      error:'The operation failed. Raw provider error messages are not displayed here.'
    }
  };
  const $ = id => document.getElementById(id);
  const state = {lang:'it', config:null, trial:null, busy:false, epoch:0, readEpoch:0, poll:null, status:null, pending:null, ratingRound:null, drafts:new Map(), audioEpoch:0, audioAbort:null, audioUrl:null};
  const capability = new URLSearchParams(location.hash.slice(1)).get('key');
  const axes = ['age','attention','personality','freedom','continuity'];
  const t = key => words[state.lang][key] || words[state.lang].error;
  const local = value => value?.[state.lang] || value?.en || '';
  const element = (tag, text, className) => {
    const item = document.createElement(tag);
    if (text !== undefined) item.textContent = text;
    if (className) item.className = className;
    return item;
  };
  const button = (text, handler, className) => {
    const item = element('button', text, className);
    item.type = 'button'; item.addEventListener('click', handler); return item;
  };
  function errorCode(error) {
    const code = error?.message;
    if (Object.prototype.hasOwnProperty.call(words.it, code)) return code;
    if (typeof code === 'string' && code.startsWith('provider_')) return 'providerError';
    if (['invalid_model_patch','unsupported_evidence','memory_full'].includes(code)) return 'invalidPatch';
    return 'error';
  }
  function status(code, bad = false) {
    state.status = code ? {code, bad} : null;
    $('status').textContent = code ? t(code) : '';
    $('status').className = bad ? 'status error' : 'status';
  }
  async function request(path, body, signal, audio = false) {
    if (!capability) throw new Error('missingKey');
    let response;
    try {
      response = await fetch(path, {method:body ? 'POST' : 'GET', headers:{Authorization:'Bearer '+capability,...(body ? {'Content-Type':'application/json'} : {})}, ...(body ? {body:JSON.stringify(body)} : {}), ...(signal ? {signal} : {})});
    } catch (error) {
      if (error.name === 'AbortError') throw error;
      throw new Error('offline');
    }
    if (!response.ok) {
      let code = 'error';
      try { const payload = await response.json(); if (typeof payload.error === 'string') code = payload.error; } catch (_) {}
      throw new Error(code);
    }
    if (audio) {
      if (!(response.headers.get('Content-Type') || '').startsWith('audio/mpeg')) throw new Error('audio_failed');
      const data = await response.blob();
      if (!data.size || data.size > 2*1024*1024) throw new Error('audio_failed');
      return data;
    }
    try { return await response.json(); } catch (_) { throw new Error('error'); }
  }
  function stopAudio() {
    state.audioEpoch += 1;
    state.audioAbort?.abort(); state.audioAbort = null;
    const audio = $('voice-audio'); audio.pause(); audio.removeAttribute('src'); audio.load();
    if (state.audioUrl) URL.revokeObjectURL(state.audioUrl);
    state.audioUrl = null; $('audio-panel').hidden = true; $('audio-label').textContent = '';
  }
  async function listen(round, column) {
    if (!round.ratings || !state.trial || document.hidden) return;
    stopAudio();
    const epoch = state.audioEpoch, trial = state.trial.id, controller = new AbortController();
    state.audioAbort = controller; $('audio-panel').hidden = false; $('audio-label').textContent = t('audioLoading');
    try {
      const blob = await request('/api/speech', {trial, round_id:round.id, column}, controller.signal, true);
      if (epoch !== state.audioEpoch || state.trial?.id !== trial || document.hidden) return;
      state.audioUrl = URL.createObjectURL(blob); $('voice-audio').src = state.audioUrl;
      $('audio-label').textContent = t('audioPlaying')+' · '+column+' · '+t('round')+' '+(state.trial.rounds.findIndex(x=>x.id===round.id)+1);
      try { await $('voice-audio').play(); } catch (_) {
        if (epoch === state.audioEpoch && !document.hidden) $('audio-label').textContent = t('audioReady');
      }
    } catch (error) {
      if (epoch !== state.audioEpoch || error.name === 'AbortError') return;
      stopAudio(); status(errorCode(error), true);
    } finally {
      if (epoch === state.audioEpoch) state.audioAbort = null;
    }
  }
  function clearPoll() { if (state.poll !== null) clearTimeout(state.poll); state.poll = null; }
  function schedulePoll() {
    clearPoll();
    if (state.trial?.job?.status !== 'running' || document.hidden) return;
    state.poll = setTimeout(() => refreshTrial(true), 1200);
  }
  async function refreshTrial(background = false, afterFailure = false) {
    if (!state.trial || (state.busy && !afterFailure)) return;
    const epoch = state.epoch, readEpoch=++state.readEpoch, id = state.trial.id;
    try {
      const incoming = await request('/api/state?trial='+encodeURIComponent(id));
      if (epoch !== state.epoch || readEpoch!==state.readEpoch || state.trial?.id !== id) return;
      if(incoming.job && state.pending?.trial===id) {state.pending=null;$('message').value='';}
      if (JSON.stringify(incoming) !== JSON.stringify(state.trial)) { state.trial = incoming; render(); }
      if (!background && state.status?.code === 'offline') status(null);
    } catch (error) {
      if (epoch === state.epoch && readEpoch===state.readEpoch) status(errorCode(error), true);
    } finally { if (epoch === state.epoch && readEpoch===state.readEpoch) schedulePoll(); }
  }
  function setTrial(trial) {
    clearPoll(); stopAudio(); state.epoch += 1; state.trial = trial;
    state.pending = null; state.ratingRound = null; state.drafts.clear();
    $('message').value = ''; $('delete-confirm').hidden = true; render(); schedulePoll();
  }
  function replyCard(column, text, round) {
    const card = element('article', undefined, 'reply column-'+column.toLowerCase());
    const top = element('div', undefined, 'reply-top');
    top.append(element('span', column, 'column-label'), element('p', t(round?.actor || state.trial.actor), 'fine'));
    card.append(top, element('p', text, 'spoken'));
    if (round) {
      const audio = button(t(round.ratings ? 'listen' : 'rateFirst')+' '+column, () => listen(round, column), 'listen');
      audio.disabled = !round.ratings || !state.config?.available;
      card.append(audio);
    }
    return card;
  }
  function renderRounds() {
    const area = $('rounds'); area.replaceChildren();
    for (const [index, round] of state.trial.rounds.entries()) {
      const item = element('section', undefined, 'round');
      item.append(element('p', t('encounter')+' '+round.encounter+' · '+t('round')+' '+(index+1), 'round-label'));
      const user = element('div', undefined, 'visitor-line');
      user.append(element('span', state.trial.profile.nickname, 'speaker'), element('p', round.user, 'spoken'));
      const pair = element('div', undefined, 'pair');
      for (const column of ['A','B']) pair.append(replyCard(column, round.replies[column], round));
      item.append(user, pair); area.append(item);
    }
  }
  function blankDraft(round) {
    return {ratings:round.ratings ? structuredClone(round.ratings) : {A:Object.fromEntries(axes.map(x=>[x,null])), B:Object.fromEntries(axes.map(x=>[x,null]))}, preference:round.preference || '', comment:round.comment || ''};
  }
  function renderRating() {
    const trial = state.trial, rounds = trial.rounds;
    $('rating-panel').hidden = !rounds.length;
    if (!rounds.length) return;
    if (!rounds.some(round=>round.id===state.ratingRound)) state.ratingRound = (rounds.find(round=>!round.ratings) || rounds.at(-1)).id;
    const select = $('rating-round'); select.replaceChildren();
    for (const [index, round] of rounds.entries()) select.append(new Option(t('round')+' '+(index+1)+' · '+t(round.actor)+(round.ratings ? ' ✓' : ''), round.id));
    select.value = state.ratingRound;
    const round = rounds.find(item=>item.id===state.ratingRound);
    if (!state.drafts.has(round.id)) state.drafts.set(round.id, blankDraft(round));
    const draft = state.drafts.get(round.id), fields = $('rating-fields');
    fields.replaceChildren(element('span'), element('span','A','rating-column'),element('span','B','rating-column'));
    for (const axis of state.config.rubric) {
      const cell = element('div', undefined, 'criterion');
      const detail = element('details'); detail.append(element('summary', local(axis.label)), element('p', local(axis.description), 'fine')); cell.append(detail); fields.append(cell);
      for (const column of ['A','B']) {
        const label = element('label'); label.append(element('span',column+' · '+local(axis.label),'sr-only'));
        const score = element('select'); score.id = 'rating-'+column+'-'+axis.id;
        score.append(new Option(t('notRated'),''));
        for (let n=1;n<=5;n++) score.append(new Option(String(n),String(n)));
        score.value = draft.ratings[column][axis.id] === null ? '' : String(draft.ratings[column][axis.id]);
        score.disabled = state.busy || trial.revealed;
        score.addEventListener('change',()=>{draft.ratings[column][axis.id] = score.value ? Number(score.value) : null;});
        label.append(score); fields.append(label);
      }
    }
    $('preference').value = draft.preference; $('comment').value = draft.comment;
    for (const id of ['preference','comment','save-rating']) $(id).disabled = state.busy || trial.revealed;
    const rated = rounds.filter(round=>round.ratings).length;
    $('rating-progress').textContent = rated+' / '+rounds.length+' '+t('rated');
  }
  function render() {
    document.documentElement.lang = state.lang; document.title = 'Primer · '+t('title'); $('language').value = state.lang;
    document.querySelectorAll('[data-i18n]').forEach(item=>{item.textContent=t(item.dataset.i18n);});
    $('rounds').setAttribute('aria-label', t('round'));
    if (state.status) status(state.status.code,state.status.bad);
    const trial = state.trial, config = state.config;
    $('setup').hidden = !!trial; $('trial').hidden = !trial;
    $('create').disabled = state.busy || !config || !capability || !config.available;
    $('resume').disabled = state.busy || !$('saved-trial').value;
    for (const id of ['nickname','age','gender','adult','fictional','retain','saved-trial']) $(id).disabled = state.busy;
    if (!trial) return;
    const job = trial.job, blocked = state.busy || !!job || trial.revealed;
    const atLimit = trial.attempts >= trial.max_turns;
    $('trial-title').textContent = trial.profile.nickname+' · '+trial.profile.age+' '+t('years');
    $('trial-meta').textContent = t('encounter')+' '+trial.encounter+' / 3 · '+t(trial.actor)+' · '+trial.attempts+' / '+trial.max_turns+' '+t('attempts')+' · '+(trial.profile.language==='it'?'Italiano':'English');
    $('blind-label').textContent = t(trial.revealed ? 'revealed' : 'blind');
    $('introduce').hidden = trial.actor !== 'wizard' || trial.revealed;
    $('introduce').disabled = blocked || atLimit || !trial.rounds.length;
    $('return').hidden = trial.actor !== 'lumi' || trial.encounter >= 3 || trial.revealed;
    $('return').disabled = blocked || atLimit || !trial.rounds.some(round=>round.actor==='lumi'&&round.encounter===trial.encounter);
    $('scene-title').textContent = t(trial.actor==='wizard' ? 'wizardScene' : 'lumiScene');
    const sceneHelp = trial.revealed ? 'sceneRevealed' : job ? 'scenePending' : atLimit ? 'sceneLimit' :
      trial.actor==='wizard' ? (trial.rounds.length ? 'sceneInvite' : 'sceneStart') :
      trial.encounter===1 ? 'sceneLumi' : 'sceneReturn';
    $('scene-help').textContent = t(state.status?.bad ? state.status.code : sceneHelp);
    $('message-label').textContent = t(trial.actor==='wizard' ? 'messageWizard' : 'messageLumi');
    const caseKey = trial.actor === 'wizard' ? 'wizard' : trial.encounter === 1 ? 'lumi' : 'return', example = config.cases[caseKey];
    $('encounter-note').textContent = local(example.purpose);
    renderRounds();
    $('job-panel').hidden = !job; $('job-panel').setAttribute('aria-busy',String(job?.status==='running'));
    $('draft-replies').replaceChildren();
    if (job) {
      $('job-title').textContent = t(job.status==='ready'?'draftReady':job.status==='failed'?'draftFailed':'generating');
      $('job-note').textContent = job.error ? t(errorCode({message:job.error})) : t('generationNote');
      if(job.user) {
        const user=element('div',undefined,'visitor-line');
        user.append(element('span',trial.profile.nickname,'speaker'),element('p',job.user,'spoken'));
        $('draft-replies').append(user);
      }
      if (job.status==='ready') for (const column of ['A','B']) $('draft-replies').append(replyCard(column,job.replies[column]));
      $('accept').disabled = state.busy || job.status!=='ready'; $('cancel').disabled = state.busy;
    }
    $('turn-form').hidden = trial.revealed;
    $('message').disabled = blocked || !config.available || trial.attempts>=trial.max_turns;
    $('send').disabled = $('message').disabled;
    $('send').textContent = t(state.pending && state.pending.text === $('message').value.trim() ? 'retry' : 'send');
    $('turn-hint').textContent = t(trial.attempts>=trial.max_turns ? 'trial_limit':'sendHint');
    $('suggestions').replaceChildren();
    for (const text of example.suggestions[trial.profile.language]) {
      const suggest = button(text,()=>{$('message').value=text;$('message').focus();$('send').textContent=t('send');});
      suggest.disabled = $('message').disabled; $('suggestions').append(suggest);
    }
    renderRating();
    const ratedCount = trial.rounds.filter(round=>round.ratings).length;
    $('reveal').disabled = blocked || ratedCount===0;
    $('reveal').hidden = trial.revealed;
    const revealReason = trial.revealed ? 'revealedNote' : state.busy ? 'revealSaving' : job ? 'revealPending' : ratedCount===0 ? 'revealNeedsRating' : 'revealReady';
    $('reveal-note').textContent = t('savedRatings')+': '+ratedCount+' / '+trial.rounds.length+'. '+t(revealReason);
    for(const id of ['reveal-accept','reveal-cancel']) $(id).hidden = !job || trial.revealed;
    $('reveal-accept').disabled = state.busy || job?.status!=='ready';
    $('reveal-cancel').disabled = state.busy || !job;
    $('refresh-trial').disabled = state.busy;
    $('new-trial').disabled = state.busy || !!job;
    $('export').disabled = state.busy;
    $('delete').disabled = state.busy; $('delete-yes').disabled = state.busy;
    $('revelation').hidden = !trial.revealed; $('mapping').replaceChildren(); $('inspection').textContent = '';
    if (trial.revealed) {
      for (const column of ['A','B']) {
        const current = trial.mapping[column] === 'current', card = element('div',undefined,'reply');
        card.append(element('h3',column+' · '+t(current?'currentTitle':'authorTitle')),element('p',t(current?'currentDescription':'authorDescription'))); $('mapping').append(card);
      }
      $('inspection').textContent = JSON.stringify(trial.inspection,null,2);
    }
  }
  async function loadConfig() {
    const data = await request('/api/config'); state.config = data;
    const selected = $('saved-trial').value; $('saved-trial').replaceChildren();
    for (const trial of data.trials) $('saved-trial').append(new Option(trial.nickname+' · '+trial.age+' · '+(trial.language==='it'?'Italiano':'English'),trial.id));
    if (data.trials.some(trial=>trial.id===selected)) $('saved-trial').value = selected;
    $('saved').hidden = !data.trials.length;
    if (!data.available) status('api_unavailable',true);
    else if (data.unreadable_trials) status('unreadable',true);
    render();
  }
  async function mutate(path, body, code, after) {
    if (state.busy) return false;
    state.busy=true; state.readEpoch+=1; stopAudio(); clearPoll(); render();
    const epoch=state.epoch;
    try {
      const result=await request(path,body);
      if (epoch !== state.epoch) return false;
      if (after) after(result); else state.trial=result;
      status(code);
      return true;
    } catch (error) { if(epoch===state.epoch) { status(errorCode(error),true); if(state.trial) await refreshTrial(true,true); } return false; }
    finally { state.busy=false; render(); schedulePoll(); }
  }
  $('setup-form').addEventListener('submit',event=>{
    event.preventDefault();
    if (!$('adult').checked || !$('fictional').checked || !$('retain').checked) {status('adult_fiction_consent_required',true);return;}
    mutate('/api/new',{language:state.lang,age:Number($('age').value),gender:$('gender').value,nickname:$('nickname').value.trim(),adult:true,fictional:true,retain:true},'created',setTrial);
  });
  $('resume').addEventListener('click',async()=>{
    if(state.busy || !$('saved-trial').value)return; state.busy=true; render();
    try {setTrial(await request('/api/state?trial='+encodeURIComponent($('saved-trial').value)));status(null);}
    catch(error){status(errorCode(error),true);} finally{state.busy=false;render();}
  });
  $('saved-trial').addEventListener('change',render);
  $('turn-form').addEventListener('submit',async event=>{
    event.preventDefault(); const trial=state.trial, text=$('message').value.trim();
    if(state.busy || !trial || trial.job || trial.revealed || !text || text.length>2000)return;
    if(!state.pending || state.pending.trial!==trial.id || state.pending.text!==text) state.pending={trial:trial.id,request_id:crypto.randomUUID(),text};
    await mutate('/api/turn',state.pending,null,result=>{state.pending=null;$('message').value='';state.trial.job={id:result.job,status:'running',user:text};});
    await refreshTrial(true);
  });
  $('message').addEventListener('input',()=>{$('send').textContent=t(state.pending?.text===$('message').value.trim()?'retry':'send');});
  async function resolveExchange(keep, nearReveal=false) {
    const trial=state.trial;
    if(state.busy || !trial?.job || trial.revealed || (keep && trial.job.status!=='ready')) return;
    const changed=await mutate(keep?'/api/accept':'/api/cancel',{trial:trial.id,job:trial.job.id},keep?'saved':'discarded',incoming=>{
      state.pending=null; state.trial=incoming;
      if(keep) state.ratingRound=incoming.rounds.at(-1)?.id;
    });
    if(changed && nearReveal) {
      $('conclusion-title').scrollIntoView({block:'start',behavior:'auto'});
      ($('reveal').disabled ? $('conclusion-title') : $('reveal')).focus({preventScroll:true});
    }
  }
  $('accept').addEventListener('click',()=>resolveExchange(true));
  $('cancel').addEventListener('click',()=>resolveExchange(false));
  $('reveal-accept').addEventListener('click',()=>resolveExchange(true,true));
  $('reveal-cancel').addEventListener('click',()=>resolveExchange(false,true));
  for(const [id,action] of [['introduce','introduce'],['return','return']]) $(id).addEventListener('click',async()=>{
    if(!state.trial || $(id).disabled) return;
    const changed = await mutate('/api/encounter',{trial:state.trial.id,action},action==='introduce'?'introduced':'returned',trial=>{
      state.trial=trial; state.pending=null;
    });
    $('encounter-controls').scrollIntoView({block:'start',behavior:'auto'});
    if(changed && !$('message').disabled) $('message').focus({preventScroll:true});
  });
  $('rating-round').addEventListener('change',()=>{stopAudio();state.ratingRound=$('rating-round').value;renderRating();});
  $('preference').addEventListener('change',()=>{const draft=state.drafts.get(state.ratingRound);if(draft)draft.preference=$('preference').value;});
  $('comment').addEventListener('input',()=>{const draft=state.drafts.get(state.ratingRound);if(draft)draft.comment=$('comment').value;});
  $('rating-form').addEventListener('submit',event=>{
    event.preventDefault(); const draft=state.drafts.get(state.ratingRound);
    if(!draft || !draft.preference || !axes.some(axis=>draft.ratings.A[axis]!==null&&draft.ratings.B[axis]!==null)){status('rating_required',true);return;}
    mutate('/api/rate',{trial:state.trial.id,round_id:state.ratingRound,...draft},'ratingSaved');
  });
  $('reveal').addEventListener('click',()=>{if(state.trial && !$('reveal').disabled)mutate('/api/reveal',{trial:state.trial.id},null);});
  $('refresh-trial').addEventListener('click',()=>refreshTrial());
  $('stop-audio').addEventListener('click',stopAudio);
  $('export').addEventListener('click',async()=>{
    if(state.busy || !state.trial)return; const id=state.trial.id,epoch=state.epoch;
    try {
      const report=await request('/api/report?trial='+encodeURIComponent(id));
      if(epoch!==state.epoch)return;
      const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)+'\n'],{type:'application/json'}));
      const link=element('a');link.href=url;link.download='primer-comparison-'+id.slice(0,8)+'.json';document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);status('exported');
    }catch(error){if(epoch===state.epoch)status(errorCode(error),true);}
  });
  $('new-trial').addEventListener('click',async()=>{
    if(state.busy || state.trial?.job)return;
    setTrial(null);status(null);
    try{await loadConfig();}catch(error){status(errorCode(error),true);}
  });
  $('delete').addEventListener('click',()=>{stopAudio();$('delete-confirm').hidden=false;});
  $('delete-no').addEventListener('click',()=>{$('delete-confirm').hidden=true;});
  $('delete-yes').addEventListener('click',async()=>{
    if(!state.trial)return;
    await mutate('/api/delete',{trial:state.trial.id},'deleted',()=>setTrial(null));
    if(!state.trial)try{await loadConfig();}catch(error){status(errorCode(error),true);}
  });
  $('language').addEventListener('change',()=>{stopAudio();state.lang=$('language').value==='en'?'en':'it';render();});
  document.addEventListener('visibilitychange',()=>{
    if(document.hidden){stopAudio();clearPoll();}else if(state.trial)refreshTrial(true);
  });
  window.addEventListener('pagehide',()=>{stopAudio();clearPoll();state.epoch+=1;});
  // The capability stays in memory and the URL fragment; it never enters a query,
  // localStorage, exported report, or a provider request.
  const brand=document.querySelector('.brand');if(brand)brand.href=location.pathname+location.hash;
  render();
  if(!capability)status('missingKey',true);else loadConfig().catch(error=>status(errorCode(error),true));
})();
