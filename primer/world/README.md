# Latest: Primer Author Voice v1.2 (2026-09-27)

The central author selected in the adult text comparison now has a separate voice
rehearsal. GPT-5.4 with medium reasoning writes each exact spoken line and proposes
memory edits. Streaming speech starts when that first line is complete, while the
same author call finishes its private bookkeeping. The microphone uses a
transcription-only connection; it cannot improvise character replies.

Extract `primer-author-voice-v1.2.zip`, open a terminal in its folder, and run:

```sh
python3 author_voice.py --port 0 --state-dir ./author-voice-data
```

Version 1.2 fixes a browser timer invocation error that can fail immediately after
audio starts, before the microphone result is recorded. A strict browser-timer
simulation reproduced the reported v1.1 diagnostic; the corrected startup and
playback timer calls now pass that check. Earlier fake timers had hidden the bug.
Diagnostics now also retain an allowlisted exception name and code line/column,
without raw messages or stack traces. Saved v1/v1.1 trials remain compatible.

Version 1.1 fixed a startup path where blocked audio playback could prevent the
microphone permission request. It shows each connection stage, offers **Enable
audio** when needed, and waits for an open voice channel before announcing that it
is listening. Every startup wait has a timeout and a specific message. To keep
existing trials, stop the old program and copy its `author-voice-data` folder into
the new program folder before launching, then choose **Resume**.

Read **START_HERE.txt** for the short bilingual guide, then
[AUTHOR_VOICE.md](AUTHOR_VOICE.md) for the trial, timing definitions and limits.
Use `python3 author_voice.py --version` to identify this build. Add `--no-api`
to inspect the interface and saved trials without a key or paid calls.
This remains an adult playing a fictional child aged 7–11. Author Voice v1 data
can be resumed; the older voice and A/B programs and their data are separate.

Every accepted final participant transcript is saved before generation. Character
edits commit only after complete playback and full validation. Interrupted lines
are excluded from completed dialogue history; raw received participant turns remain
available to the author, including at the next visit. The exported report distinguishes
line readiness, speech, memory completion and interruptions.

No live API, microphone, browser rendering or listening test has been performed in
this development environment. Synthetic checks cover blocked/rejected audio,
microphone permission delays, browser timer receivers, voice-channel readiness, startup timeouts and late
cancellation, alongside the existing audio and memory checks. The next adult
rehearsal establishes actual latency and voice quality.

# Latest: Primer Author Comparison v1.2 (2026-09-25)

The new, separate experiment compares the current actor/editor design adapted to
text with a central literary author. Both use GPT-5.4 with medium reasoning,
identical founding characters, independent evolving memories, and anonymous A/B
labels until you finish rating. This is an adult performing a fictional child
aged 7–11; it does not import existing companion profiles.

Extract `primer-author-comparison-v1.2.zip`, open a terminal in its folder, and run:

```sh
python3 compare.py --port 0 --state-dir ./author-comparison
```

Read **START_HERE.txt** for the short bilingual guide and
[AUTHOR_COMPARISON.md](AUTHOR_COMPARISON.md) for the protocol, costs and limitations.
`python3 compare.py --version` identifies this experiment. `--no-api` opens a
preview or lets you inspect saved trials without requesting a key.

Version 1.2 explains why **Reveal architectures** is disabled, shows the saved-rating
count, and provides explicit Keep/Discard controls for any pending exchange beside
Reveal. **Refresh status** reads the saved trial without generating dialogue.
A/B assignments remain fixed throughout a saved trial, including Mago and Lumi.

Version 1.1 placed **Meet Lumi · A and B** beside the message box, explains when
the transition is blocked, and identifies the active character after the switch.
To resume a v1 or v1.1 trial, copy the `author-comparison` data folder from your old program
folder into the new `primer-author-comparison-v1.2` folder before launching.

The original voice program and its launch command remain available below. The
new experiment uses typed input and optional speech after rating; it does not
replace the live voice experience or establish which architecture is better.

Verification for v1.2: 22 comparison Python tests and the mocked comparison UI
check passed. The v1.1 baseline passed 120 Python tests and five JavaScript checks. Development verification uses mocked providers and
browser behaviour; live dialogue and listening are assessed in the adult rehearsal.
See the protocol for the exact commands and review limits.

# Existing voice prototype: Primer Mago v2 (2026-09-24)

Read **START_HERE.txt** for the current launch command and **STORY_REHEARSAL.md** for
voice fixes, richer character state, preserved-memory migration and costs. The earlier voice-only download
extracts to `primer-mago-v2` to distinguish it from older `primer-world` packages.
Use `python3 start.py --version` to identify this build.

The current story editor defaults to the literary preset (`gpt-5.4`, medium reasoning).
Add `--observer-quality economy` to retain the previous `gpt-5-mini`/low configuration.
This remains an adult rehearsal of fictional characters aged 7–11.

Earlier milestone documentation follows; the files above take precedence for story mode.

# Latest: Lumi and the Wizard

For the new founding-story adult rehearsal, use [STORY_REHEARSAL.md](STORY_REHEARSAL.md). Start with `python3 start.py --voice --story --port 0 --state-dir ./story-rehearsal`. This is a local prototype, not a released child app.

# Shared-world core: Garden and two houses

The engine now has a connected bilingual local interface. See [Start here](START_HERE.txt) and
[Visible-world walkthrough](WALKTHROUGH.md). See [Playable Garden and voice](PLAY_AND_VOICE.md) for the current milestone. Voice is opt-in and has not yet been tested against a live API account.

The remaining sections describe the core engine milestone.
It implements the next provider-independent foundation from the companion specification.
The core and manual play need no paid services. The optional voice adapter makes API calls only after explicit activation.

## World design

- **Garden:** shared space for Lumi and the participant. Objects retain their own owner.
- **Child's house:** private by default; the child can invite Lumi or summon the Wizard.
- **Lumi's house:** distinct from the Garden; Lumi can invite the participant to visit.
- **Wizard:** no permanent presence; room access requires a summons/invitation. The later UI may
  depict a humorous, skippable arrival, adapted to the conversation and reduced-motion preferences.
- **Objects:** named keepsakes/projects can be placed, renamed, moved or removed by their owners.
  Private objects remain hidden from visitors. Protection prevents collaborators changing an
  unfinished project even when they have edit permission.
- **Memories:** explicitly saved notes, separately owned and selectively shared for a session.
  They are not inferred emotions, a transcript archive, or a complete friendship-memory system.

Inviting someone into a house does not grant editing rights or reveal private memories.
Invitations end when the host or guest session ends or expires (one-hour initial lifetime).
A new visit requires a new invitation. Explicit revocation withdraws that owner's edit and
memory grants to the visitor, including grants made from another session of the same owner.
Lumi may visit without being allowed to change anything. Cross-room object relocation requires its owner.

## Run the checks

Python 3 standard library only. From this directory:

```sh
python -m unittest -v
```

The original twelve core tests passed in the development environment, including real SQLite reopen/persistence,
cross-world isolation, private objects, revoked/expired invitations, protected projects,
scoped Wizard memory, forgotten notes, duplicate commands, stale revisions and rollback.
An independent agent review found two permission edge cases; both were fixed and covered by tests.

## Engine contract

1. Create a world with `World.create(world_id)`.
2. A **trusted application server** starts a session for child, lumi or wizard.
3. `inspect` returns only permitted room objects. `recall` returns only owned or explicitly shared notes.
4. `command` requires a session token, request ID and expected world revision.
5. A successful command returns `confirmed`, `event_id` and the committed revision. Future speech
   must not claim completion before that confirmation.
6. `end_session` removes the session and its grants. Objects, protected boundaries and notes persist.

Successful requests are idempotent within their session. Reusing a request ID for a different
operation fails. An exact retry returns the prior receipt, not a new action or fresh access permission.
Transactions commit world changes, receipts and minimal event metadata together.

## Important limits for the next implementation

- This is a trusted-caller library, **not an authenticated service**. Actor selection is not safe to
  expose to a browser or model. The future server must derive identity from authenticated context.
- No external/child data is authorized for this local prototype. Tests use synthetic data only.
- SQLite is not encrypted here. Sessions are stored locally. No production backup, retention,
  profile deletion/export or secure-erasure process exists yet.
- Forgetting removes the note and sharing from active application state. It is not a claim of
  forensic erasure of SQLite pages, backups or previously delivered model context.
- Requests/events currently accumulate; quotas, pruning and lifecycle cleanup precede deployment.
- Memory attachments to objects, semantic retrieval, corrections/versioning and the full commitment
  lifecycle remain future work. A persistent protected-object flag implements only the initial
  “leave this for me” boundary.
- Wizard invitations govern data access, not visual presence or actual model sessions yet.
- No autonomous background tasks, scene physics, undo or Android package. Spatial play and an optional voice adapter are now implemented.
- IDs are language-neutral. Italian/English names and object text are preserved verbatim; the
  future visible client must supply fully localized UI and voice.

## Next slice

Connect a small illustrated client to a local authenticated/trusted test service; show room entry,
invitations, object ownership and confirmations. Then attach adult-test voice through the selected
provider adapter. Object history must come from actual events; fictional character lore is separate.

The houses implement privacy between characters. They are not a promise that operators, a device
owner or someone with database access cannot access data. Explain actual product privacy accurately.
