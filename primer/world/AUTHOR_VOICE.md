# Primer Author Realtime v2 — 2026-09-28

This restores **gpt-realtime-2.1 native audio** while keeping the central author
responsible for dialogue and evolving character state. The author-voice launcher
makes no TTS requests and has no automatic TTS fallback.

## Start and preserve trials

Stop the previous program with Ctrl+C. Extract `primer-author-realtime-v2.zip`.
To keep Author Voice v1/v1.1/v1.2 trials, copy its `author-voice-data` folder into
the new extracted folder before launching. Keep the old copy as a backup.

```sh
python3 author_voice.py --port 0 --state-dir ./author-voice-data
```

Enter the API key at the hidden terminal prompt (unless `OPENAI_API_KEY` is set).
Choose **Resume**, or prepare a new fictional profile. This remains an adult
performing a fictional child aged 7–11; the under-13 testing gate has not changed.
The Mago uses Cedar; Lumi uses the selected Marin or Cedar voice.

After accepting the Mago's invitation: **End conversation → Visit Lumi → Start
talking**. A spoken yes alone does not change the scene. **A new encounter** keeps
Lumi's learned state. Older `start.py` and A/B `compare.py` stores remain separate.

Use `--no-api` to inspect saved trials without paid calls; `--version` checks the
build. Python 3.10+ and its standard library suffice. This local rehearsal runs
on the computer hosting Python; it is not an Android release.

## Configuration and literary direction

| Role | Configuration |
| --- | --- |
| Dialogue and private memory proposals | GPT-5.4, low reasoning by default |
| Native audio input and performance | gpt-realtime-2.1, minimal reasoning |
| Transcript supplied to the author | gpt-4o-transcribe, selected language |
| Speech transport | WebRTC remote audio; no PCM chunk scheduler |
| Automatic Realtime replies | Disabled; one authorized performance per authored turn |

The performer receives the current raw microphone audio as rhythm/intonation
context, alongside the authored line. The central author still receives text,
not raw audio. Realtime is instructed to speak the line exactly. This is not an
exact-text guarantee: the actual output transcript is checked before memory commits.
Full expressive direction is included in every response because response-level
instructions replace session instructions.

The new literary direction in `author_voice_direction.py` asks the Mago to answer,
notice a particular detail, and contribute one fitting next move. He should find
an earned reason to introduce Lumi through what he learns about the visitor and
knows from life with her, without rushing, profile interviews or stock jokes.
Lumi should use age-appropriate words with emotional depth. Existing souls and
learned state are preserved; no fixed bridge or windmill project is installed.

[AUTHOR_VOICE_LISTENING.md](AUTHOR_VOICE_LISTENING.md) contains five bilingual
illustrative exchanges and a listening rubric. They are authored examples, not
outputs of a live model test. The direction is implemented; its quality still
needs listening evaluation.

## Latency experiment

The supplied v1.2 measurement was 8.4 seconds to the authored line within a
9.1-second request-to-voice interval. Restoring Realtime changes the speech path;
it does not remove the author wait. The first complete line is released while
the same author request continues its private bookkeeping.

The default now uses **low** author reasoning. To compare with the earlier
reasoning setting, stop the program and restart:

```sh
python3 author_voice.py --port 0 --state-dir ./author-voice-data --author-effort medium
```

Use fresh fictional trials with the same profile and similar opening remarks,
keeping voice, microphone and room conditions similar. A resumed trial tests
continuity, but its evolved history makes it a different comparison condition.
Reports record current settings and each new turn's settings. Neither a speed
improvement nor literary quality parity has been established.

The full transcriber is now the default. Add
`--transcription-model gpt-4o-mini-transcribe` to select the earlier lower-cost
transcriber explicitly. This does not change native speech output.

## Playback and memory

Final participant transcripts are saved before generation. Failure or the session
cutoff cannot erase a transcript already accepted locally. Speech still awaiting
transcription at disconnection may be lost.

Output is connected before requesting an authorized performance, to avoid clipping
audio that arrives ahead of its start event. Interruption disconnects it immediately.
Before a successor uses the stream, the cancelled response must finish generation
and confirm its output buffer stopped or cleared. Missing signals close the session
after a bounded wait; there is no automatic retry.

A completed receipt requires a completed response, observed output-buffer start
and stop, and a nonempty final output transcript. These software signals do not
prove the listener heard or understood the words.

The JSON keeps `line` (author proposal) separately from `performed_line` (native
output transcript). Completed dialogue history uses the latter. Memory proposals
commit only after the full author response validates and completed spoken words
match the authored line. Comparison ignores case and sentence punctuation while
retaining word boundaries, numeric signs and decimal separators. Different number
spellings can conservatively reject an edit. On mismatch, actual completed dialogue
remains available to the next author turn, but that turn's proposed edits are discarded.

Interrupted and unconfirmed lines do not become completed dialogue. Received
participant turns remain available across visits, allowing later recovery of salient
facts. New turns supersede unfinished proposals. A receipt accepted before Stop can
finish its valid private tail afterward; a new receipt after Stop cannot revive
unfinished delivery. An interrupt from a closed session cannot affect a newer session.
Deleting a trial cancels jobs and prevents late callbacks recreating its file.

Souls and founding state remain immutable here. Learned memories, current mindset
and tentative author notes can be revised with validated actor-local evidence.
The secret father/Mago identity remains an author-only fact by prompt instruction,
not cryptographic isolation within the author call. Mindsets are literary and
revisable, not clinical assessments.

## Reports and timing

Durations are milliseconds; browser and server clocks have different origins.
Never subtract their absolute timestamps. Absent/null means unavailable.

| Report field | Interval |
| --- | --- |
| `author_first_text_ms` | Server receives transcript → first nonempty author text delta |
| `line_ready_ms` / `author_line_ms` | Server receives transcript → complete authored line |
| `author_complete_ms` | Server receives transcript → validated full author output |
| `memory_committed_ms` | Server receives transcript → local memory commit |
| `first_audio_ms` | Browser submits transcript → native output-start event receipt |
| `end_to_audio_ms` | Browser receives speech-stop event → output-start receipt |
| `stt_delay_ms` | Browser receives speech-stop event → final input transcript |
| `playback_ms` | Output-start receipt → stop receipt or local interruption |

**Detected pause → voice** excludes the preceding 700 ms VAD silence wait and
transport. Native events estimate playback, not hardware latency. Audio gaps are
not measured in v2: the old PCM gap field is omitted, not reported as zero.
Legacy metrics remain inspectable.

The JSON report contains full dialogue, character state, private proposals,
delivery labels, settings and timings. Review it before sharing. No real test
dialogue is included in the source package.

## Startup, data and costs

Microphone permission is requested on the initial click even if playback is suspended.
Use **Enable audio** if shown. The microphone stays disabled until local playback,
the data channel and the remote audio track are ready. Startup stages are bounded;
late grants/sessions are closed. The v1.2 browser timer fix remains.

Startup diagnostics contain bounded states, timings and error details, without
audio, transcripts, credentials, raw provider messages, device names or SDP.
They are available for the current page session and its downloaded report.
Copy them before reloading if startup fails.

Local JSON is plaintext. This program does not save microphone or output audio.
OpenAI still processes audio, transcripts and context. Responses use `store=false`;
this does not itself establish Zero Data Retention. Both ordinary and ephemeral
provider keys stay on the Python server. The browser receives a local control
token, SDP and public performance instructions. Keep the complete local URL private.

Limits: 40 author attempts per trial, five-minute sessions, four connection starts
per rolling hour per data folder, and 20 saved trials. Failed starts count. There
are no automatic paid retries or calls on page load. These are local bounds, not
a euro cap or provider-billing guarantee. API usage is separate from Plus.
Stopping requests is best-effort; work already processed can be billed.

## Verification

Run from the program folder:

```sh
python3 -m unittest -q
node check_author_voice.cjs
node check_compare.cjs
node check_realtime.cjs
node check_voice.cjs
node check_story.cjs
node check_ui.cjs
```

Synthetic checks cover native provider payloads, server-only credentials,
first-line streaming, malformed author tails, actual-word receipts, cancellation,
resumed-session isolation, persistence, startup readiness, strict browser timer
receivers, request bounds and Italian/English controls.

No live API, physical microphone/speaker or rendered browser test was possible here.
These checks do not establish acoustic quality, actual latency, recognition accuracy,
literary quality or child readiness. The next adult rehearsal tests those qualities.

Official interfaces consulted:
- [Realtime 2.1](https://developers.openai.com/api/docs/models/gpt-realtime-2.1)
- [Realtime conversations](https://developers.openai.com/api/docs/guides/realtime-conversations)
- [Realtime client events](https://developers.openai.com/api/reference/resources/realtime/client-events)
- [Realtime client secrets](https://developers.openai.com/api/reference/resources/realtime/subresources/client_secrets/methods/create)
