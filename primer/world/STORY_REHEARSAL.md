# Primer Mago v2 — adult rehearsal (2026-09-24)

This update repairs the live-context update path and deepens the Mago/Lumi founding
characters within Piero's researcher/child/refuge story. The target character age is 7–11. Only an adult playing a fictional child
may use this new mode while child privacy/provider readiness remains unresolved.
The previous supervised-teen path is retained separately; this mode does not relax it.

## Start here

Use a fresh folder for this story, not an existing child's or adult tester's history.
From the newly extracted **`primer-mago-v2`** folder (keep it separate from the older `primer-world`):

```sh
python3 start.py --voice --story --port 0 --state-dir ./story-rehearsal
```

Enter your API key at the hidden terminal prompt. Never put it in the browser, a
file shared with others, or a chat. This uses your API billing, separate from Plus.
No new Python packages are required. You can open the setup without paid calls using
`python3 start.py --story --port 0 --state-dir ./story-rehearsal` (voice remains disabled).

1. Choose **Adult rehearsal**, fictional age 7–11, Lumi's gender, Italian/English,
   and Lumi's voice. Confirm that you, an adult, are playing a fictional child.
2. Save setup. Gender/language become part of the founding character; use a new
   folder to try a different character. Voice casting can still be saved separately.
3. Enable **Background Wizard memory** to test evolving continuity. This explicitly
   enables an additional model and input transcription. Leave it off for voice
   without automatic relationship memory. The founding story and accepted
   introduction remain persistent setup state in either case.
4. Talk with the Wizard first. His voice is Cedar. Say a fictional preferred name and
   get acquainted. The Wizard can offer an introduction; you choose **Visit Lumi**.
5. The app stops the microphone before changing places. If the Wizard is still saving,
   wait a few seconds and click Visit Lumi again. There is no automatic recording restart.
6. At Lumi's house, click **Talk with Lumi**. Lumi uses the selected voice and learns
   about you from this meeting, not from the earlier Wizard transcript.
7. End voice and let pending memory work finish before closing the program or starting
   another encounter. The character inspector shows pending/busy/update/error status.
   Start may report that memory is still saving; retry after it finishes.

Use the same state folder next time. Four voice starts per hour and five minutes per
voice session remain enforced locally; Wizard and Lumi each count as a start. Changing
rooms or hiding the page stops audio. Noisy-room mode starts with microphone muted.

## Changes in this version

- Realtime context updates include the required session type. A new revision is considered
  active only after the provider acknowledges the matching instructions. A rejected update
  or a missing acknowledgement pauses live context sync for that call, while voice and the
  background editor can continue. Saved memories still load at the next encounter.
- Audio playback, response generation and user speech are tracked separately. Tool replies
  wait for a suitable boundary. A response already in progress is not a reason to close the
  call. A transient connection loss has an eight-second recovery window; the microphone is
  never reopened automatically. Stop, page hiding, room changes and the five-minute limit
  still close capture. The diagnostics panel contains event/error codes, not provider prose.
- An expired introduction no longer leaves the start button locked. Pending memory work
  allows an invitation retry; a permanent failure allows a new manually started call.
- The Mago's missing earlier autobiography is distinct from his remembered life with Lumi.
  He knows Lumi's age/gender and remembers specific shared experiences. His care and humour
  have reasons. In Italian his name is Mago. Both actors have original, fuller soul,
  founding-memory and mindset material; see `EDITORIAL_DIRECTION.md`.
- His encounter direction calls for meaningful attention to a volunteered detail, a concrete
  account of Lumi and a reason these two might enjoy meeting. The invitation tool requires
  those three pieces of context. The server validates their structure, not their literary
  merit or truth: semantic grounding still depends on model behaviour.
- The background editor distinguishes a particular shared event, a tentative interpretation,
  and a specific change to the character's outlook. It writes in the actor's language and
  revises established entries instead of reducing each encounter to generic interests.
- Empty observer patches do not churn the live briefing version. Each briefing's instructions
  and revision come from one snapshot. Invalid nickname edits preserve existing state; a
  deliberate relationship reset revokes outstanding invitations.

The missing session type plus the old "close on any API error" handler are a concrete
failure path consistent with early disconnects. We have not captured the reported live
calls, so this is not a confirmed diagnosis of every disconnect.

## What is implemented

- Fixed, authored founding lore adapted to the configured fictional age/gender/language;
  initialization is deterministic, not a fresh unconstrained origin invented on every run.
- Separate soul, memories, and mindset for Lumi and the Wizard. Their soul and founding
  memories are protected from observer rewrites. The founding mindset now has specific motives, with an
  implicit wish to belong rather than a demand to become human through a visitor's love.
- Wizard-first conversation and explicit introduction at Lumi's house. Only the preferred
  name crosses the introduction boundary. Lumi discovers interests through her own meeting.
- Authored truth about the father becoming the Wizard is in `AUTHOR_STORY_CANON.md` ONLY.
  It is never read by the runtime or supplied to the voice or observation model. The
  Wizard does not knowingly conceal his identity. The father's later fate is unresolved.
- Background continuity processes completed turns about every 20 seconds, independently
  of the conversational model choosing a memory tool; stopping flushes accepted turns.
- Structured incremental memory/mindset edits have evidence IDs and version checks.
  Inferences are marked tentative; the soul cannot be edited by model output.
- The next call loads committed state before its first response. During a call, changed
  instructions are sent at an idle speech boundary. An in-flight response is not retroactively
  changed. An absent father, workshop mystery, or private earlier introduction is not invented.
- The inspector shows current character state. Forgetting derived memories resets the
  relationship to the Wizard introduction and removes derived data for both characters.
  Correcting/deleting the nickname in story mode also restarts encounters; the UI labels
  that explicitly. Founding fictional history and world objects remain.
- Initial demonstration bridge/windmill labels were replaced with a bench and a small
  orange tree. Their presence is authored scene setup, not an autonomous activity claim.

## Files and truth

`garden.db` is the transactionally authoritative local source. In the same state folder,
`characters/` contains readable, versioned JSON mirrors:

- `lumi-soul.json`, `lumi-memories.json`, `lumi-mindset.json`
- `wizard-soul.json`, `wizard-memories.json`, `wizard-mindset.json`
- `manifest.json`

These files are refreshed automatically, using serialized atomic per-file replacement.
The manifest is written last. A interrupted export can leave mismatched mirror versions;
SQLite remains authoritative and next startup rebuilds mirrors. Editing the mirrors by
hand does not change the running character. The rare soul revisions are authored changes,
not arbitrary changes proposed by the observer.

An existing **adult story-rehearsal** folder can be reused by passing its full path to
`--state-dir`. Stop the older program first. Make a private backup of the entire state
folder if you want an unchanged copy. On startup this version upgrades the authored soul,
founding memories and founding mindset to revision 2, increments the state version, and
refreshes the JSON mirrors. Learned memories, current mindset, nickname, world objects and
whether Lumi has already been introduced are preserved. The upgrade runs only once. It
does not translate or rewrite older learned entries. To rehearse the new first encounter
from the beginning, use the fresh folder in the command above; keep old data separate.

`python3 start.py --version` prints `Primer Mago v2 (2026-09-24)` without asking for a key.

The background editor is a technical role associated with the Wizard design. It works
on the speaking character's perspective; it does not make the visible Wizard omniscient
or grant Lumi access to a conversation she did not attend.

## Data and costs

The API key stays in the Python process. Realtime audio goes to OpenAI. With background
memory enabled, completed input transcripts and generated assistant text plus the current
actor state also go to the Responses API. The Responses request sets `store:false`;
this is NOT Zero Data Retention approval. Current provider retention still applies.
Raw audio is not stored by this application. Raw transcript batches are bounded RAM data,
not durable logs; generated summaries are saved locally. The observer receives no external
tools or author secrets. Local data is unencrypted and inspectable by the computer operator.
This is an adult-owned loopback prototype, not authenticated child accounts.

Voice remains `gpt-realtime-2.1`. Input transcription uses `gpt-4o-mini-transcribe` only
with memory enabled. The default **literary** background preset is now `gpt-5.4`, medium
reasoning, strict JSON output and a maximum of 6,000 output tokens per request. This costs
more than the previous editor and is a quality hypothesis to test, not a guarantee.
The previous economy configuration remains available:

```sh
python3 start.py --voice --story --observer-quality economy --port 0 --state-dir ./story-rehearsal
```

Economy uses `gpt-5-mini`, low reasoning, maximum 4,000 output tokens. Both presets have
at most 12 observer requests per voice session and bounded transcript batches. No observer
requests run when background memory is off. The preset prints at launch; the inspector
reports the active model once an observer exists. `PRIMER_OBSERVER_MODEL`, if set, overrides
the preset's model; it must support Responses, strict structured output and that preset's
reasoning effort. Model access must be enabled in the API account.

For scale only: at the GPT-5.4 standard rates checked on 2026-09-24 ($2.50/million input,
$15/million output tokens), twelve requests each with 5,000 input tokens and 3,000 billed
output tokens would cost about **$0.69 for the observer alone**. Input size, reasoning
usage, caching and number of calls change this; voice/transcription are additional. This
illustration is not an enforced euro budget or company-wide billing cap. No paid API calls
were made during development of this update.

References verified for this implementation:
- https://developers.openai.com/api/docs/guides/realtime-conversations
- https://developers.openai.com/api/docs/guides/structured-outputs
- https://developers.openai.com/api/docs/models/gpt-5.4
- https://developers.openai.com/api/docs/models/gpt-5-mini
- https://developers.openai.com/api/docs/models/gpt-4o-mini-transcribe

## Known limitations — important when interpreting a trial

- Live voices, model adherence, warmth, literary quality, and whether state causes
  convincing conversational change have not been verified by a paid live test.
- Browser checks are mocked. Chromium installation failed in this environment; real
  phone/tablet layout, microphone transport and playback remain unverified.
- A completed generated assistant response may be interrupted during playback. The
  observer must not treat it as evidence the participant heard or accepted every word.
- An abrupt page/process/network shutdown can lose unsent or in-flight transcript work.
  Completed committed memories survive; raw transcript replay is deliberately absent.
- Failed observer batches expose an error and are discarded, not silently counted as saved.
  There is no automatic retry or durable transcript recovery. The next batch may still
  succeed; inspect status and saved state when assessing a test.
- At most 40 learned memory and 40 current mindset entries per character. The observer
  can revise/delete superseded entries, but a full-capacity patch can fail; automated
  long-term salience/expiry/consolidation needs further work.
- Sensitive-information exclusion, speaker mismatch detection and narrative compliance
  are prompt-based, not guaranteed by evidence IDs or JSON validation. This is not
  child-ready or a clinical assessment system.
- No autonomous life between encounters, real-world monitoring, browsing tool, visible
  Wizard resummoning into the ongoing Lumi voice, laboratory quest or father-memory
  recovery is included. The original world-only summon icon remains a separate rehearsal.
- No direct single-entry editor for generated character memory yet; spoken corrections
  are model-mediated, while the whole derived-state reset is deterministic.

## Review and evidence

Run `python3 -m unittest discover -s . -p 'test*.py'`, `node check_ui.cjs`,
`node check_voice.cjs`, `node check_story.cjs`, and `node check_realtime.cjs`.
The 83 Python tests and four mocked JavaScript checks pass with synthetic fixtures and
mock providers. Coverage includes migration without relationship loss, stale proposal
rejection, one-snapshot briefing consistency, default/economy request settings, nickname
validation before reset, invitation revocation, session-update acknowledgements and
rejection, generation/playback races, transient disconnection and microphone shutdown.
Independent review found and informed fixes for missing Lumi cast facts in the Mago's
context, expired invitation lockout, invalid-nickname data loss and reset revocation.
These checks verify software behaviour, not the quality of the generated conversations.

For a listening trial, use three adult encounters: establish one interest/shared question;
restart and see whether Lumi spontaneously connects to it; then correct the interest and
see whether her perspective changes. Compare dialogue against saved state. Passing the
software checks does not establish that the live character feels like a friend.
