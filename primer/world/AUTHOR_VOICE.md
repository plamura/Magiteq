# The central author, spoken

This is a separate adult voice rehearsal of the author setup selected in the text
comparison. The author stays GPT-5.4 with medium reasoning and the same founding
characters, literary direction and private canon. Its exact completed first line
goes to speech synthesis; the remaining memory fields continue streaming privately.
There is one author call per received participant turn, with at most one TTS call.

This is an experiment in rhythm and continuity, not a claim of natural latency or
child readiness. We have not changed to a faster, cheaper author model before
testing the version whose writing the product owner preferred.

## What prompted this implementation

The supplied adult comparison export contained five Mago rounds: three preferences
for the author, one tie and one unrated round. Its complete author responses took
approximately 11–28 seconds, including structured memory output. The product owner
separately reported preferring the author with Lumi; that Lumi session was not in
this particular export. The report itself and its dialogue are not committed here.

Those full-response timings are not voice latency measurements. They show why it
would be a poor starting point to wait for the entire memory object before asking
for speech. This implementation overlaps speech with the JSON tail. It cannot
remove the author's reasoning time or the time needed to finish its first line.

## Run

Use Python 3.10 or later and its standard library. Stop the previous program,
extract `primer-author-voice-v1.zip` into its separate folder, and run:

```sh
python3 author_voice.py --port 0 --state-dir ./author-voice-data
```

The API key is requested in the terminal without echo; `OPENAI_API_KEY` can also
provide it. It stays in the Python process, is never saved by this program, and
never reaches the browser. No dependency installation is required. The browser
needs WebRTC microphone support and Web Audio. Use the browser on the same computer
as Python: the server deliberately binds to `127.0.0.1`. This is not a phone-hosted
Android build or a network deployment.

The program prints a private local link containing a control token in `#key=...`.
Keep the entire link private. Reopen that link if the page loses authorization.
`--no-browser` skips opening it automatically. `--no-api` inspects saved trials
without requesting a key, opening a microphone session, or calling the provider.

Choose Italian or English, a fictional nickname, age 7–11, Lumi's gender and a voice.
The three confirmations require an adult conducting a fictional rehearsal and
agreeing to local transcript retention. Begin with the Mago/Wizard and say hello.
The characters do not know the configured nickname until it is volunteered or
explicitly transferred by the introduction action.

After agreeing to an introduction in conversation, press **End conversation**,
then **Visit Lumi**, then **Start talking**. The introduction transfers the configured
fictional name, not the visitor's private conversation with the Mago. Lumi's first
visit belongs to the same encounter. **A new encounter** starts a later visit and
keeps prior history and learned state. A spoken yes alone does not click the button.

Saved trials can be resumed from the same data folder. For future upgrades, copy
`author-voice-data` from the previous program folder into the new one. Old Realtime
profiles and A/B reports are not imported. Use one running program per data folder.

## A useful first listening trial

1. Rehearse the same fictional visitor used in the text experiment. Offer a small,
   concrete interest or unfinished idea, and listen for a specific response.
2. Meet Lumi. Pay attention to whether the exact authored words still sound like a
   child when spoken, and whether the wait disrupts the exchange.
3. Interrupt once during a reply, then correct a detail. Check that the reply stops
   and that the continuation attends to the correction without assuming agreement.
4. End and return for another encounter. Begin with a simple greeting and observe
   whether Lumi selects a relevant memory herself. Check the report's learned state.
5. Download the JSON report. Record a short listening impression separately: natural
   rhythm, warmth, awkward pauses, interruptions, and whether brevity survives speech.

Open-microphone mode allows speech to interrupt playback. Background voices can
also trigger it. The noisy-room option keeps the microphone muted unless the
hold-to-speak button is held (pointer or keyboard). Headphones help with echo.
Turning off a track does not prove a provider never received earlier buffered audio.

## Timing definitions

The JSON uses two different clocks. Never subtract absolute browser and server
timestamps. Values below are durations in milliseconds; null means unobserved.

| Field | Start → finish | Interpretation |
| --- | --- | --- |
| `line_ready_ms` | Server receives final transcript → complete authored line | The text is ready for TTS; memory edits may still be arriving. |
| `first_audio_received_ms` | Same server start → first PCM chunk from provider | Audio has reached Python, not necessarily the speaker. |
| `tts_complete_ms` | Same server start → all PCM received | Audio may still be queued in the browser. |
| `author_complete_ms` | Same server start → full author output validated | Private proposals are ready; this is not necessarily a memory commit. |
| `memory_committed_ms` | Same server start → edits committed locally | Requires full output validation and completed browser playback. |
| `first_audio_ms` | Browser sends transcript → estimated first scheduled playback | Includes the local request, author and first speech generation. |
| `end_to_audio_ms` | Browser receives VAD speech-stop event → estimated playback | UI label: **Detected pause → voice**. Excludes the preceding 700 ms VAD silence wait and transport; not total perceived latency. |
| `stt_delay_ms` | Same VAD event receipt → final transcript receipt | UI label: **Detected pause → text**; has the same excluded stage. |
| `playback_ms` | Scheduled playback start → completion/interruption | Approximate played duration; hardware latency and actual listening are not measured. |

`audio_gaps`, reported by the browser and saved with its playback receipt, counts observed PCM scheduling gaps. It is a
diagnostic hint, not an acoustic measurement. The report also records output bytes,
author token usage when provided, and delivery/error/memory status for every turn.
No target latency or improvement percentage is claimed before real listening tests.

## Memory and delivery rules

- The server atomically saves a final participant transcript before starting its
  author request. Model failure, interruption and the five-minute stop do not erase
  a transcript that the server already received. Audio still awaiting transcription
  at disconnection is not guaranteed to be recovered.
- A generated line and its private edits begin as proposals. The line can stream
  to speech while the rest of the response is being produced. Nothing from an
  incomplete or malformed editorial object is applied.
- Complete playback is a browser receipt, not evidence of understanding, agreement
  or even hearing. The author is explicitly instructed to preserve that distinction.
- Interrupted, failed and unconfirmed lines are visible as such to the operator but
  excluded from completed assistant history. Their exact audible prefix cannot be
  determined from duration alone; no proportional word-count guess is made.
- Raw participant turns remain in actor-local history, including after interrupted
  bookkeeping and across visits. The next author call can consolidate them into
  stable memories using exact event ids. A new turn supersedes an older unfinished
  proposal, which cannot overwrite newer state.
- A fully played line may finish its private updates after **End conversation**.
  A failure in the JSON tail rejects edits while retaining a truthful, timely
  playback receipt. Application shutdown can leave a final proposal uncommitted;
  received dialogue still supplies recovery context on a later visit.
- Soul, founding memories and founding mindset are immutable here. The author can
  upsert or remove learned memories, current mindset and its tentative editorial
  notes. Evidence ids are validated against supplied actor-local history/current
  events; other characters' private dialogue is not evidence for this actor.
- Neither character learns the author's secret about the Mago and Lumi's father.
  The author sees both characters to maintain coherence; this is a prompt-enforced
  literary knowledge boundary, not cryptographic isolation within one model call.
- Deleting a trial cancels its outstanding jobs and prevents late callbacks from
  recreating its file. Exported reports and provider-held data are outside that
  local deletion operation.

Mindsets remain revisable creative expectations, not diagnoses or an expert
psychological assessment of a child. The author receives transcripts, not raw
audio: prosody, emotion in the voice, accent and other auditory nuance are not
directly available to it. This is a material difference from native speech models.

## Data, access and costs

The trial's JSON contains the fictional profile, full received dialogue, generated
lines with delivery labels, learned state, tentative notes, timings and token
counts. Files are local plaintext, inspectable by the computer operator. The
original microphone audio and synthesized PCM are not saved by this program;
in-flight PCM and event queues exist briefly in memory. Provider processing still
receives audio/transcripts/context. `store=false` disables Responses storage; it is
not Zero Data Retention approval. This release does not change the under-13 gate.

The browser receives a local control token and SDP only. The ordinary API key and
the short-lived transcription credential remain on the Python server. The HTTP
server checks authorization, Host and Origin, rejects cross-site requests, uses
strict bounded JSON, serves an explicit static allowlist and disables access logs.
It is a local prototype, not an authenticated multi-user service.

Costs are separate from ChatGPT Plus: transcription uses `gpt-4o-mini-transcribe`,
the author uses `gpt-5.4`/medium, and speech uses `gpt-4o-mini-tts`. Lumi's chosen
voice is Marin or Cedar; the Mago uses Cedar. Up to 6,000 author output tokens are
allowed per request, including reasoning and memory output. Context grows within
the bounded rehearsal, so later requests can cost more than earlier ones.

Bounds: 40 author attempts per trial, at most one speech call per attempt, up to
five minutes per browser session, and four connection attempts per rolling hour
per data folder. Failed starts count. The non-personal start counter survives
trial deletion and restart. These are local rehearsal controls, not an account-wide
euro cap or a guarantee about provider billing. Closing an in-flight request is
best-effort cancellation; already processed work may be billed. There are no
automatic paid retries or calls on page load. The transcription connection is
closed by the browser; the Python process is not a production remote-call watchdog.

## Implementation and verification

`author_voice.py` launches a separate stdlib server. `author_voice_core.py` owns
durable state and delivery transactions; `author_voice_provider.py` owns bounded
SSE, speech and SDP transport; `static/author_voice.*` handles the microphone and
PCM playback. Existing `compare.py` and `start.py` remain available.

Run the synthetic checks from the program folder:

```sh
python3 -m unittest -q
node check_author_voice.cjs
node check_compare.cjs
node check_realtime.cjs
node check_voice.cjs
node check_story.cjs
node check_ui.cjs
```

Verification for this package: the complete suite passed 164 Python tests and all
six JavaScript check scripts. After the final audio-gap accounting change, the
43 focused voice Python tests and the JavaScript checks passed again.

These checks cover first-line release before the JSON tail, malformed/refused/
truncated streams, Unicode/chunk boundaries, provider cancellation, delivery versus
memory commits, persistence/restart, deletion and late callbacks, name introduction,
profile separation, local HTTP access rules, and mocked browser stopping/interruption.
They do not establish real model quality, physical audio latency, microphone
recognition, echo behaviour or rendered phone/tablet usability. No live API key or
browser executable was available for those checks in this development environment.
An independent reviewer examined the delivery, cancellation and input-queue paths;
the concrete races found were covered by corrective regressions.

Provider interfaces checked against official documentation for this implementation:

- [Realtime client secrets, including transcription sessions](https://developers.openai.com/api/reference/resources/realtime/subresources/client_secrets/methods/create/)
- [WebRTC ephemeral-token SDP exchange](https://developers.openai.com/api/docs/guides/voice-webrtc?voice-api=realtime)
- [Structured output key ordering](https://developers.openai.com/api/docs/guides/structured-outputs)
- [Responses streaming events](https://developers.openai.com/api/docs/guides/streaming-responses)
- [Speech streaming format](https://developers.openai.com/api/reference/resources/audio/subresources/speech/methods/create/)

The microphone deliberately uses the supported mini-transcribe/server-VAD path.
The newer live-transcribe model's lack of built-in VAD would require a different
turn detector; it is not silently substituted in this trial.
