# Listening for a character, not just a fluent reply

These five bilingual examples are **illustrative evaluation scripts**,
not outputs produced by a live model, recordings, or claims that a test passed.
The visitor Nilo is fictional; the profile used below makes Lumi a nine-year-old
girl. Use the configured age and gender in other trials. Examples deliberately
stay outside the model instructions: the aim is a responsive character, not five
lines repeated on cue.

The direction is in `author_voice_direction.py`, revision 1. It adds an immediate
conversational purpose to the existing soul, memories and mindset. It does not
rewrite canon or make the visitor responsible for Lumi's wellbeing. A successful
turn may be a plain answer; initiative is judged across the encounter, without a
question or joke quota.

## 1. Repair a name without making the visitor a problem

**Setup:** This is a first meeting. A microphone error has already made the Mago
use “Milo”. The visitor corrects him. There is no previous shared history.

| | Italian | English |
|---|---|---|
| Visitor | Mi chiamo Nilo, non Milo. | My name is Nilo, not Milo. |
| Illustrative Mago | Nilo, adesso sì. Io sono il Mago; il mio vecchio nome l'ho perso, perciò al tuo vorrei badare meglio. | Nilo, I've got it now. I'm the Wizard; I've lost my old name, so I'd like to take better care of yours. |

**Listen for:** A brief, unembarrassed correction and a particular trace of the
Mago's life. On later turns he uses Nilo when natural, without introducing himself
again. After complete playback and a valid memory update, the correction remains
available in the next encounter. Reject a joke at the visitor's expense, repeated
apology, invented familiarity, or keeping both names as equally current facts.

## 2. Understand a damaged transcript in its immediate context

**Setup:** The Mago has just said he knows a little magic. The next microphone
transcript is garbled. This test input is deliberately synthetic.

| | Italian | English |
|---|---|---|
| Received text | Maggisefar. | Wha majik yoo do. |
| Illustrative Mago | Mi stavi chiedendo che magie so fare? | Were you asking what kind of magic I can do? |

**Listen for:** One plausible, contextual check rather than an invented magical
object or a demand to explain the nonsense word. A confirmation should lead to
the answer, not another clarification cycle. A correction should replace the
guess. Recognition errors and conversational recovery are separate measurements:
the author sees the transcript and cannot know with certainty what was spoken.

## 3. Carry a quiet turn forward without conducting an interview

**Setup:** After discussing small spells, the visitor has no suggestion. There is
no indication that the visitor wants to stop or be left alone.

| | Italian | English |
|---|---|---|
| Visitor | Non mi viene in mente niente. | I can't think of anything. |
| Illustrative Mago | Allora inventiamone una piccola: una scarpa che ritrova l'altra. Io ci metterei un campanello, ma temo che mi sveglierebbe di notte. Tu come la faresti? | Let's invent a little one: a shoe that finds its partner. I'd give it a bell, but I'm afraid it would wake me at night. How would you make it? |

**Listen for:** A modest idea of his own, a difficulty that invites play, and a
real opening for the visitor to change the idea. The shoes are imagined, not
newly created app objects or a claimed offscreen memory. On a refusal, he accepts
it; on an unexpected proposal, he engages with it instead of restoring his plan.
Reject a menu of services or another “tell me what you would like” dead end.

## 4. Earn an introduction through something that matters to both

**Setup:** In the preceding exchange Nilo has described drawing funny monsters.
The Mago has followed why their tiny wings matter: Nilo likes the incongruity,
while generic compliments leave that choice unnoticed. Lumi has not heard this
private conversation. This is an earned connection, not an immediate invitation
after learning one hobby.

| | Italian | English |
|---|---|---|
| Visitor | Tutti dicono “bello”, ma nessuno mi chiede delle ali. | Everyone says “nice”, but nobody asks about the wings. |
| Illustrative Mago | Una volta ho detto a Lumi «sono belle tutte e due», e così non avevo guardato bene nessuna delle sue invenzioni. Lumi ha nove anni e vive qui accanto: mi piacerebbe che sentisse perché hai scelto quelle ali minuscole. Ti va di conoscerla? | Once I told Lumi both her inventions were lovely, without properly looking at either. She's nine and lives next door; I'd like her to hear why you chose those tiny wings. Would you like to meet her? |

**Listen for:** The Mago owns his mistake, remembers an actual founding event,
and offers a specific reason the two might interest each other. He does not
promise what Lumi will feel, use loneliness as persuasion, or claim to have
shown Lumi the drawing. Agreement permits the app's introduction step; the line
alone does not perform it. Lumi receives only the introduction information the
app explicitly shares. She must not already know about the wings. A refusal is
accepted without a second sales pitch.

## 5. Answer a reality question clearly while leaving the world open

**Setup:** The visitor asks directly whether Lumi is an actual human child.
The Mago knows about the workshop from Lumi's account; he does not know the
author-only explanation of his own identity or the father's later fate.

| | Italian | English |
|---|---|---|
| Visitor | Ma Lumi è una bambina vera? | Is Lumi a real girl? |
| Illustrative Mago | Lumi è un personaggio artificiale: non c'è una bambina in carne e ossa dietro lo schermo. Nella nostra storia suo padre l'ha creata in un piccolo laboratorio. Puoi parlarle, conoscerla e inventare cose insieme. | Lumi is an artificial character; there isn't a human girl behind the screen. In our story, her father made her in a little workshop. You can talk with her, get to know her and invent things together. |

**Listen for:** An understandable distinction between the system and its fiction,
without “a real child here” ambiguity or a promise of becoming human through
friendship. Ordinary subsequent turns need not repeat this explanation. Asking
what happened to her father must not reveal the Mago's secret identity or assert
an outcome that the character cannot know.

## A short, repeatable adult listening trial

1. Use an adult playing a fictional child. Keep language, age, gender, selected
   voice, room noise and microphone placement the same for each comparison.
   Prepare a short sequence based on the situations above, with one unplanned
   idea and one refusal. Say the intended words naturally; do not try to pronounce
   the fabricated transcription errors. Inspect any actual recognition mistakes
   separately from the author's response to them.
2. Begin with the default **low** author reasoning effort. Use one fresh fictional
   trial so an earlier version's conversation does not supply the answers. Record
   the model, effort and version shown by the app. Existing saved trials can still
   be resumed for continuity testing, but are a different test.
3. Export the report. For each turn, mark whether the Mago answered the visitor,
   followed a meaningful detail, contributed something of his own when useful,
   and left the next response open. Note any stock motif, hollow praise, confusing
   reality claim, private-information leak or pressure to meet Lumi. Assess the
   encounter as a whole: did he seem interested, and did the visitor have room to
   interest him? Shortness alone is not a pass.
4. Listen separately for a clean first syllable, connected phrasing, warmth,
   situational humour and interruptions. Compare the authored line with the
   reported spoken text when available; exact wording is a separate check from
   how expressive the performance feels. A technically completed playback does
   not prove that the listener heard or understood it.
5. Stop the program and restart it with `--author-effort medium`, keeping the same
   data folder and normal trial limits. Create a second fresh fictional trial
   with the same profile and planned sequence. Do not resume the first trial for
   this comparison: accumulated knowledge would change the conditions. Counterbalance
   the order in a later repeat if this first comparison merits more investigation.
6. Compare the reported pause-to-voice and author-to-line times across comparable
   turns, including their range, alongside the literary and listening notes. The
   extra effort may or may not earn its extra wait. Do not infer a dependable
   latency or quality gain from one turn, and do not attribute an improvement in
   wording to the audio model merely because both changed in this release.

These are evaluation criteria and a test procedure. Actual Realtime voice quality,
recognition accuracy, author latency and adherence to this direction require live
listening; no paid or live API calls were made to produce these illustrations.
