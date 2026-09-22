# Latest: founding story and background continuity

See [STORY_REHEARSAL.md](STORY_REHEARSAL.md) for the new adult-only 7–11 fictional-child mode. This mode supersedes older static Lumi origin/project prompts. The instructions below describe the retained earlier mode.

# Latest update: individual profile and character

Read [PROFILE_AND_CHARACTER.md](PROFILE_AND_CHARACTER.md) first. A saved setup is now required before voice starts. Supervised teen mode is Italy 14–17 while ZDR remains unresolved; adult rehearsal remains available. Older instructions below describe earlier milestones.

# Evolving continuity and noisy-room mode — current update

## Upgrade without losing your existing memories

Stop the old program. Extract this package into a new folder. Copy the **local-data** folder from the previous demo folder into the new folder before launching it. This preserves the existing database and approved notes. Keep the old folder as a backup. Do not share either database.

Run `python3 start.py --voice --port 0`, enter the key locally, and use the newly opened browser tab.

## Try it

1. Enable **Memoria automatica / Automatic memory** before starting voice. This allows Lumi to save and update short summaries of volunteered, fictional, non-sensitive project details without a Keep click for each note. Garden build consent remains separate. With this option off, existing context is still read, but automatic writes are denied.
2. Describe an invented project in stages: its purpose, design, constraints, a decision, then a correction. Lumi is instructed to update the same topic, preserving relevant earlier details. The summaries and open questions are visible under the memory panel, where you can correct or forget them.
3. End voice and start a second meeting. Project summaries, approved notes and the count of earlier meetings are included in the initial model instructions **before** the first response. Lumi is instructed to choose a relevant detail herself and avoid repeating her introduction.
4. In noise, enable **Ambiente rumoroso / Noisy room** before starting. The microphone initially sends silence. Tap **Apri microfono per parlare / Open microphone to speak**, speak, then **Spegni microfono / Mute microphone**. This is a manual microphone gate, not speaker identification or background-voice separation. Noise can still enter while the microphone is open. The browser may continue displaying microphone capture permission while the audio track is muted; ending voice stops the tracks.

## What is real and what remains provisional

- Topic summaries persist in the same SQLite database. Updates use versions: a stale update fails rather than silently replacing newer information. Adult correction and deletion end the current voice session first in the UI.
- The briefing contains all currently stored topics (maximum 12, each up to 2,000 summary characters and 400 characters of open questions), ordered by update time. Lumi selects relevance from that bounded context; this is not a separate semantic search system. A read_context tool can refresh it during conversation.
- The meeting count advances once per session when the browser reports audio playback starting. Failed connection attempts do not count. It does not prove a full conversation happened, does not reconstruct older meetings, and can be reset in the review panel.
- Automatic summaries are model-generated interpretations of volunteered information, not verified facts or verbatim quotations. They can omit or misinterpret details. The model is instructed to avoid sensitive data and inferred psychology, but this is not a production data classifier. Continue using fictional adult trial data only.
- This is one local test profile. No speaker recognition, sibling separation, background planning or comprehensive relationship history is implemented. Shared intentions and project decisions can be summarized; a complete ledger of every exchange is not stored.
- No audio or transcript archive is added. Summaries are shared with the voice provider in subsequent sessions. Disabling automatic memory prevents new writes; use Forget to remove stored material from future context. Deletion cannot retract context already delivered to the provider.
- The five-minute voice limit and existing API charges still apply. This update adds no separate summarization API call; memory tool calls and richer context may still increase voice-session token usage.

42 Python tests pass, including opt-in enforcement, project updates, stale versions, real database reopen, correction/deletion, meeting-count idempotency and pre-connection briefing. Existing DOM and syntax checks pass. A new mocked voice-UI test verifies opt-in forwarding, initially muted noisy-room capture, microphone toggling, playback notification and track cleanup (run `node check_voice.cjs`). Live recall quality, proactive greetings and noisy-room microphone behaviour have not yet been tested in a real browser by the developer. Model compliance with conversation instructions remains a live evaluation question.

The following sections document earlier milestones; the current behaviour above supersedes their memory descriptions.

---

# First meeting and returning to Lumi — update

This version makes conversation central. Lumi introduces herself, follows what you say, shares her own fictional preferences, and has an aspiration to understand a windmill. She should not automatically turn the meeting into a building lesson. Her fictional background does not establish real offscreen experiences.

## Try two meetings

1. Launch `python3 start.py --voice --port 0` and use the new browser tab.
2. Use headphones for this trial if available. Meet Lumi as an invented adult test character; mention a non-sensitive interest and let the conversation wander. Try a thoughtful pause, a disagreement, and a change of topic.
3. End voice. Open **Memories for next time / Ricordi per il prossimo incontro**. Lumi may have proposed up to two short notes. Correct and keep one that matters, or discard it. No proposal means there is nothing to save: the model chooses whether to call the tool.
4. Start another conversation. Lumi receives the approved notes and should refer to a relevant detail naturally, without reciting a profile or pretending to remember more.
5. **Forget** removes a saved note from future sessions. Reviewing a note during voice ends that conversation first, so a later meeting uses fresh context.

This is one adult test profile per database, not multiple child profiles. Approved notes persist locally and are explicitly shared with the voice provider at every subsequent connection. Unapproved suggestions stay only in server memory and disappear on a new connection or program restart. The adult review panel is a prototype evaluation control, not the intended final child experience. No transcript or audio is saved by the app. Provider retention is a separate matter; deleting a note cannot retract data already sent.

## Speech changes and diagnosis

Microphone capture requests echo cancellation and noise suppression. Semantic turn detection with low eagerness gives the speaker more time to finish. It still allows interruption and is not a guaranteed fix for echo or connection faults. The five-minute ending now has its own visible message.

**Voice diagnostics** displays counts of detected speech starts and cancelled responses, the last response status, and the ending/connection reason. It contains no key, audio or transcript. If a cutoff happens, note whether the cancellation count increased and whether the connection ended. This helps distinguish interruption detection from connection trouble; it cannot by itself prove the cause.

37 Python tests and existing DOM/syntax checks pass. New tests cover proposal review, correction, bounded suggestions, forgetting, and next-session prompt inclusion. The revised voice, timing and personality have not been live-tested by the developer. The existing voice transport did work in Piero's first trial, but sounded impersonal and sometimes cut off.

Acceptance for this milestone: an engaging five-minute conversation with no requirement to build; natural reciprocal sharing; a relevant callback in the next meeting; respect for correction/refusal; no invented offscreen activities. These are live evaluation goals, not claims proved by automated tests.

Decision: keep Marin/Cedar as audition voices for now; personality/prosody instructions changed, but no custom voice or gender configuration has been added. Official turn-taking reference: [OpenAI VAD documentation](https://developers.openai.com/api/docs/guides/realtime-vad).

---

# Playable Garden + optional Lumi voice

## Start playing

1. Extract the whole folder and open a terminal inside it.
2. Run `python3 start.py` (Windows: `py start.py`). Keep the terminal open.
3. In the browser, choose the Garden and the “You” view.
4. Choose a block, plant or stone and a colour; tap a square to place it.
5. Select your piece, then tap another square to move it. Select a plant and press **Water** to grow it through four stages.
6. Choose **New object** to stop moving the selected piece and build another.

The Garden has an 8 × 5 grid and a maximum of 80 pieces. Pieces may overlap. Ownership, private objects and protection still apply. Objects and growth survive restarting the program. Older named keepsakes remain in the object list; they are not automatically converted into building pieces.

## Turn on voice — adult trial only

Stop the program with Ctrl+C, then run:

```sh
python3 start.py --voice
```

Enter your OpenAI API key at the terminal's hidden prompt. It is held in process memory, never sent to the browser or written into source files. Do not paste it into this chat. If `OPENAI_API_KEY` is already configured in your environment, the program uses it when `--voice` is supplied.

In the Garden:

1. Confirm the adult trial checkbox. Use invented characters and situations.
2. If desired, check **Allow Lumi to build**. Without it, Lumi can inspect the shared Garden but cannot change it.
3. Choose a voice to audition and press **Talk with Lumi**.
4. Allow browser microphone access. Try: “Lumi, shall we make a little garden together? Can you plant something beside my blue block?”
5. Talk naturally; voice activity detection is configured to let your speech interrupt Lumi. **End voice** closes the connection and stops microphone tracks.

Lumi can place its own pieces, move accessible permitted pieces and water plants. It cannot grant itself edit rights, enter houses, delete objects or write memories. To let Lumi edit one of your pieces, use that object's existing permission control. Protected pieces still reject Lumi's edits.

Switching room, inspection view or language, hiding the tab, or ending the call stops voice. Each trial has a five-minute browser timeout; tool permissions also expire server-side. At most four connection attempts per hour per server process are allowed. These are trial safeguards, **not a hard monetary spending cap**. Restarting resets the attempt count. Browser closure is relied on to end the upstream audio connection; the server-side deadline independently blocks later world actions.

## Italian quick start

Avvia `python3 start.py` per giocare senza servizi a pagamento. Nel Giardino scegli materiale e colore, poi tocca una casella. Seleziona un tuo oggetto per spostarlo; seleziona una pianta e premi **Annaffia**. **Nuovo oggetto** torna alla costruzione.

Per la voce, ferma il programma e avvia `python3 start.py --voice`. Inserisci la chiave API nel terminale: non viene mostrata né salvata. Nel browser conferma la prova adulta, scegli se consentire a Lumi di costruire, premi **Parla con Lumi** e autorizza il microfono. **Termina voce** spegne il microfono. Si usano soltanto dati inventati; l'audio e il contesto condiviso vengono inviati a OpenAI e possono generare costi API.

## What is implemented and what remains unverified

- Real persistent spatial actions, a bilingual board, and a server-side OpenAI Realtime WebRTC adapter.
- The voice model is `gpt-realtime-2.1`; Marin and Cedar are audition options, not a completed gender/personality design.
- Lumi receives only its visible Garden and explicitly shared notes at connection time. Tool results use Lumi's permissions, not the adult inspection view. Dialogue claims about successful actions are instructed to follow confirmed receipts.
- Audio and captions are not saved by this application. The provider receives audio and supplied context; this is not a promise of zero provider retention. Removing sharing does not erase context already sent into an ongoing conversation: end voice before revising sensitive test notes.
- Persistent memory currently means objects and selectively shared notes. Model-proposed continuity notes now require adult review; there is no background life, Minecraft integration, or live Wizard conversation.
- 34 Python tests pass, including mocked upstream negotiation, opt-in checks, action ownership, idempotency and permission expiry. Existing DOM checks and JavaScript syntax checks pass.
- Browser layout, actual microphone capture/playback, latency, pronunciation, model tool behaviour and interruption timing have **not** been tested end to end. No paid call was made during development. Test on a desktop browser first; this is not an Android release.

The standard launch stays offline apart from loading the local page. Voice requires network access and an API account with access to the configured model. If connection fails, check that account and the browser microphone permission; no secrets are printed in errors.

Implementation references: [OpenAI WebRTC guide](https://developers.openai.com/api/docs/guides/voice-webrtc), [Realtime conversations](https://developers.openai.com/api/docs/guides/realtime-conversations).
