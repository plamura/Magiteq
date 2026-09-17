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
- Persistent memory currently means objects and selectively shared notes. There is no automatic friendship-memory extraction, background life, Minecraft integration, or live Wizard conversation.
- 34 Python tests pass, including mocked upstream negotiation, opt-in checks, action ownership, idempotency and permission expiry. Existing DOM checks and JavaScript syntax checks pass.
- Browser layout, actual microphone capture/playback, latency, pronunciation, model tool behaviour and interruption timing have **not** been tested end to end. No paid call was made during development. Test on a desktop browser first; this is not an Android release.

The standard launch stays offline apart from loading the local page. Voice requires network access and an API account with access to the configured model. If connection fails, check that account and the browser microphone permission; no secrets are printed in errors.

Implementation references: [OpenAI WebRTC guide](https://developers.openai.com/api/docs/guides/voice-webrtc), [Realtime conversations](https://developers.openai.com/api/docs/guides/realtime-conversations).
