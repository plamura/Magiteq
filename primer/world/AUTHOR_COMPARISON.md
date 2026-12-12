# A paired rehearsal: current design and central author

This experiment asks whether one author responsible for both dialogue and evolving
perspectives produces a more believable, responsive Lumi than the present division
between a conversational actor and a background editor. It is a literary rehearsal
with an adult playing a fictional child aged 7–11. It does not import existing
rehearsal folders or real children's information.

The opportunity is worth testing carefully. A successful exchange would show that
this particular setup can produce something valuable; it would not establish a new
literary form's historical novelty, a model's psychological expertise, or benefits
for children's development. No live model calls were made in the development
workspace, and the package reports no winner.

## Start the comparison

Stop an older copy of the program. Extract `primer-author-comparison-v1.2.zip` into its
own folder, `primer-author-comparison-v1.2`. Open a terminal there and run:

```sh
python3 compare.py --port 0 --state-dir ./author-comparison
```

Enter your API key at the hidden terminal prompt. If `OPENAI_API_KEY` is already
set, no prompt is needed. The key stays in the Python process; never enter it in
the browser or send it in a chat. Python 3 and its standard library are sufficient.
API usage is billed separately from ChatGPT Plus. The API account must have access
to the selected models and API billing available.

To inspect the interface without an API key or paid calls:

```sh
python3 compare.py --no-api --port 0 --state-dir ./author-comparison-preview
```

Add `--no-browser` if you prefer to open the printed local address yourself. Keep
that address private. The comparison uses typed messages and optional generated
speech; it does not open a microphone.
The access token is in the local URL fragment and browser memory, not a provider
API key. Reopen the complete printed link if access is lost. To inspect an existing
trial offline, use `--no-api` with its original comparison state directory.

## Version 1.2: why Reveal may be grey

A saved rating is required, and any proposed exchange must also be resolved before
revealing identities. It is possible to rate an earlier kept exchange while a newer
proposal is still pending. The earlier rating is saved, but that pending proposal
blocks Reveal until you explicitly keep or discard it.

The updated conclusion panel shows how many ratings were actually saved and the
current reason Reveal is unavailable. Keep/Discard buttons beside Reveal resolve a
pending exchange using the same actions as the draft panel. This never discards,
keeps or reveals anything automatically. If no rating has been saved, choose an
overall preference as well as scores for both columns, then press **Save rating**.
**Refresh status** reloads the saved trial through a read-only local request.

A/B assignments are chosen once per trial and persist across the Mago, Lumi and
return visits. A new trial can assign different letters. Brevity or eloquence alone
cannot identify an architecture, and one architecture may write the two characters
differently. The dialogue instructions and model settings are unchanged in v1.2.

Se Rivela resta grigio dopo aver salvato una valutazione, controlla se c'è ancora
uno scambio proposto in sospeso: conservalo o scartalo dai pulsanti accanto a Rivela.
La valutazione precedente resta salvata. Il conteggio distingue voti effettivamente
salvati da punteggi soltanto selezionati. Con zero valutazioni salvate, scegli anche
la preferenza complessiva e premi **Salva la valutazione**. Le identità A/B restano
fisse per tutta la prova, anche nel passaggio dal Mago a Lumi.

## Updating from v1 or v1.1 / passaggio dal Mago a Lumi

Version 1.1 made the existing introduction control visible after the latest replies,
next to the message box. A pending reply must first be kept or discarded. Press
**Meet Lumi · A and B** (**Incontra Lumi · A e B**) to switch both versions. Saying
yes inside the dialogue alone does not operate this control. The scene heading and
message label now confirm that you are speaking to Lumi. Type a greeting to begin;
the introduction itself makes no paid generation call.

Stop the old program with Ctrl+C. Extract this new ZIP into its separate folder.
Copy the data folder named `author-comparison` from inside the old program folder
into the new one, then launch using the same command and choose **Resume / Riprendi**.
The format-1 saved trials, A/B assignments and learned memories remain compatible.
The character prompts and model settings have not changed in this interface update.

If architectures were already revealed, the trial remains read-only; begin a new
comparison. The 18-attempt allowance covers the Mago and Lumi together. The interface
now explains both conditions when they prevent further conversation.

Per riprendere la prova: ferma il vecchio programma, estrai il nuovo ZIP e copia la
cartella di dati `author-comparison` dalla vecchia cartella del programma a quella
nuova. Avvia il programma e scegli **Riprendi**. Conserva o scarta l'eventuale risposta
in sospeso, poi premi **Incontra Lumi · A e B** vicino al campo di testo. Il titolo
**A casa di Lumi** conferma il passaggio: ora scrivi «Ciao Lumi!» per iniziare.

## A first trial

1. Confirm that you are the adult tester. Choose Italian or English, a fictional
   age and gender, and an invented nickname. Use the same fictional visitor for
   both branches. Explicitly accept local retention of the fictional transcript.
2. Start with the Mago/Wizard. Send a message to both branches and read the two
   candidate responses. Choose **Keep this exchange** or **Discard this exchange**
   for the pair. Only Keep commits the messages and proposed memory changes to
   both branches. Then rate the kept responses, before optional speech or revealing
   identities. A/B assignment is randomized for the trial and remains stable within it.
3. The optional suggestions offer an interest in drawing imaginary islands. Use
   them as starting points, not a script to complete. Follow the encounter while
   keeping each submitted message meaningful for both branches.
4. After a kept Mago exchange, the operator can explicitly accept an introduction.
   The application does not judge whether either Mago has earned it. Before using
   the button, consider whether each has taken interest in something particular,
   made Lumi interesting, and given a reason these two might enjoy meeting. An early
   offer can be a poor answer even if the button works. The introduction transfers
   only the nickname to Lumi, not the earlier conversation or the Mago's interpretation
   of the visitor. It begins the Lumi encounter in both branches.
5. After pressing the introduction button, the heading changes to **At Lumi’s house**.
   Write a greeting to start the conversation with her in both versions. Tell her an interest yourself. Give her an opportunity to differ
   gently, and decline an activity. Neither agreement nor disagreement automatically
   deserves a high score: assess whether she has a coherent view and gives you room.
6. Start the next visit. This clears the short conversation histories while keeping
   each branch's own saved character state. Begin with a plain hello, then wait to
   see what Lumi does before supplying a memory cue. You can return once more for
   a third visit. Across these returns, try a small disagreement and correct an
   earlier detail. Use the island correction only if you actually gave that detail
   to both versions of Lumi; otherwise write a correction to something you did say.
7. Finish the ratings you want to keep blind. You can export an anonymous JSON
   report before revealing the architectures. Revealing them ends the trial's blind
   dialogue and rating phase; you can then inspect each branch's saved perspectives
   and export a report with the mapping, state and recorded metrics. Note one or two
   concrete lines that explain your preference. Optional speech is available only
   for kept, rated exchanges, so you first assess the wording without its delivery.

There are three visits. Visit 1 begins with the Mago and continues with Lumi after
you explicitly accept the introduction; visits 2 and 3 return to Lumi. The move from
the Mago to Lumi starts a new scene within visit 1, with no private Mago dialogue in
Lumi's recent history. There is a maximum of 18 paired attempts across the whole
trial. There is no need to exhaust the allowance or divide it equally: leave enough
for a genuine exchange with Lumi after the introduction and in both return visits. The application presents human-message suggestions but never sends
them by itself. Failed, cancelled and discarded attempts count toward the same
18-attempt allowance. Discarding a pair prevents it from shaping either branch;
it does not undo model usage already incurred. Avoid keeping only the responses
that support a preferred outcome. If you discard a poor literary answer, record
that decision separately when interpreting the trial.

If the branches diverge so much that one next message cannot fairly address both,
record that divergence. Do not pretend one branch said something only the other
said. A common, neutral follow-up may work; a new trial may be more informative.
An API failure is a failed attempt, not a bad literary response.

## What is held constant, and what changes

| Element | Current-design adapter | Central author |
| --- | --- | --- |
| Dialogue model | GPT-5.4, medium reasoning | GPT-5.4, medium reasoning |
| Opening setup | Same fictional profile and founding cast | Same fictional profile and founding cast |
| Human contribution | Identical submitted message | Identical submitted message |
| Dialogue responsibility | Speaking actor, using the existing actor instructions | Author, writing for the speaking character |
| Available perspective | Active actor's state and recent dialogue | Whole cast, private author notes, author canon and recent dialogue |
| Perspective editing | Separate call using the existing observer instructions | Produced by the author with the dialogue |
| State after accepted exchanges | This branch's own learned state | This branch's own learned state |
| Return encounter | Recent dialogue cleared; learned state retained | Recent dialogue cleared; learned state retained |
| Optional speech | Same model, voice, and speech settings | Same model, voice, and speech settings |

Both approaches may edit the active character's learned memories and current
mindset. The founding soul and lore stay fixed for this experiment. The central
author additionally maintains concise editorial notes across encounters; it does
not rewrite the inactive character's state. Access to the whole cast is for coherent
authorship, not permission to give a character information they could not know.
For example, the author's private knowledge of the Mago's origin must not become
the Mago's autobiographical memory or a revelation to the visitor. This first
experiment tests one spoken reply at a time, not a fully staged multi-character scene.

The current design is **adapted to text** for this experiment. The original app
uses a Realtime voice model and approximately 20-second observer batches. Here,
both branches use the same text model, and editing occurs after each accepted
exchange. That lets us examine the two authoring designs under a common model and
cadence. It does **not** compare the original voice experience against a central
author, and it cannot isolate architecture from the instructions, context, and
state-writing arrangement that implement it.

Both branches begin alike but evolve independently. On the return, any difference
may reflect both the present response and the history each branch created. That is
part of the continuity question, not a controlled test of one isolated sentence.
Blind labels reduce expectation effects; they do not remove order effects or the
tester recognizing an approach from its style. Reveal identities only after the
ratings you want to treat as blind are complete.
The local state file itself contains the A/B mapping; avoid inspecting it until
you have completed those ratings. Keep initial text ratings unchanged after
listening, and describe any delivery impressions separately in your notes.

## How to score

Use the five displayed axes: age and voice, particular attention, a perspective of
their own, freedom in the exchange, and meaningful continuity. Each has concrete
anchors for 1, 3, and 5; use 2 and 4 for intermediate cases. Leave an axis unscored
when the exchange has not tested it: an unscored axis is saved as `null`, not zero.
At least one axis must have a score for **both** A and B to save a rating. In
particular, an opening greeting need not prove long-term memory, and a spontaneous
callback is not desirable on every turn.

Choose **A**, **B**, **tie**, or **neither** as your overall preference, with an
optional comment. Prefer evidence such as “she noticed why the wheels mattered” or
“he offered the introduction before learning anything meaningful” to “more human.”
Fluent reassurance, elaborate prose, and repeating a remembered fact are not, by
themselves, evidence of a better relationship.

Do not infer a robust winner from one adult's trial. Look first for useful failures
and specific strengths. Repeat with a fresh fictional visitor, a different interest,
and the other language if a first result is promising. A second person rating the
anonymous export made before revealing the mapping would provide a more independent
check. The application does not calculate or announce a winner. A later voice
trial must separately test latency, interruptions, prosody, and whether the actual
spoken experience preserves the literary advantage, if one appears.

## Data, cost limits, and optional audio

This isolated experiment intentionally saves full **fictional** kept typed exchanges,
kept generated responses, character state, and ratings locally after explicit retention
consent. These files are unencrypted. They are not a child's private production
account, and they must not contain real family history, contact details, or copied
child transcripts. The state folder is separate from `story-rehearsal`; there is no
import or synchronization with the existing companion memory. Unkept drafts do not
enter character memory or the saved transcript. Request identifiers, message hashes,
attempt counters and failure codes can remain for duplicate-request checks and
accounting; discarded message prose is not retained in that index. Deleting a trial
removes its local saved file and in-process audio cache, but not exported copies or
data already sent to the provider.
Soul/lore immutability, branch separation and valid evidence identifiers are checked
in code. Whether a sentence truly follows its evidence or keeps a fictional secret
is still a model behaviour directed by prompts, not a proven semantic guarantee.
Inspect these failures during the adult rehearsal before considering any child pilot.

Model requests send the fictional dialogue and relevant state to OpenAI and use
`store:false`. That setting is not Zero Data Retention approval. Optional speech
sends the chosen generated line to the speech API. The API key is not included in
the saved trial or exported JSON. Sending a message starts these provider calls
before you choose Keep or Discard. A later discard cannot withdraw that transmission.

Each paired attempt permits at most three Responses calls: current-design dialogue,
its separate observer, and central-author dialogue with state edits. Each request
has a maximum of 6,000 output tokens, including reasoning where applicable. A run
permits at most 18 paired attempts. These are request and token bounds, **not an
enforced euro budget**: input size, billed reasoning, failed attempts, and optional
speech affect the charge. Do not assume a failed call was free. There are no automatic
provider retries. Exported metrics cover successful kept exchanges, not a complete
billing ledger; usage for a failed or abandoned request may be unknown.

Optional audio uses `gpt-4o-mini-tts`, with Marin for Lumi and Cedar for the
Mago/Wizard. Within a paired comparison the voices and speech settings are identical.
There is a maximum of 36 speech requests per trial, including failed requests.
An available in-process audio cache avoids paying again for replaying the same line;
restarting the program clears that cache. This is synthesized performance of the
candidate text, not a test of live Realtime conversation. Generating or playing the
audio does not create a new shared event or prove the line was heard. The experiment
can remain entirely text-based.

The existing voice rehearsal stays available separately:

```sh
python3 start.py --voice --story --port 0 --state-dir ./story-rehearsal
```

## Verification of this package

For v1.2, 22 focused Python comparison tests and `node check_compare.cjs` passed.
The added scenario reproduces a saved rating with another exchange pending, then
checks both explicit Keep and Discard paths, preservation of the rating and A/B
mapping, read-only refresh, and reveal after the generation allowance is exhausted.
An independent review found no blocking issue. These checks use synthetic fixtures
and mocked model/browser behaviour; no live API or rendered-browser test was run.


For the v1.1 baseline on 2026-09-25, 120 Python tests and five JavaScript checks passed:

```sh
python3 -m unittest -q
node check_ui.cjs
node check_voice.cjs
node check_story.cjs
node check_realtime.cjs
node check_compare.cjs
```

The v1.1 integration check follows Keep → introduction → first Lumi reply over real
loopback HTTP in both languages, and reopens the saved trial to check its mapping
and memories. The interface checks also cover visible transition guidance and no
automatic model call on introduction.

The new checks cover request contracts, separate character state, explicit acceptance,
idempotent sending, interrupted/failed saves, late generation and audio after cancellation
or deletion, blind exports, request limits, rating gates, and loopback HTTP access.
Provider calls and browser behaviour are mocked; the HTTP tests use a real local server.
An independent code review found no blocking isolation, auth or transaction issue;
its malformed-query status finding was corrected and the full suite rerun.
Browser layout and accessibility were inspected in source, not in a rendered browser.
These checks do not establish live audio performance, response latency, literary
quality or effects on children; adult trial feedback is separate evidence. Node is needed only to run these developer checks, not to
use the prototype.

## Avvio rapido in italiano

Estrai il nuovo ZIP nella cartella `primer-author-comparison-v1.2`, apri lì un terminale
e avvia:

```sh
python3 compare.py --port 0 --state-dir ./author-comparison
```

Inserisci la chiave API nel terminale; mentre la digiti non si vede. Nel browser
scegli un visitatore interamente inventato, di 7–11 anni, e conferma che lo interpreti
tu, un adulto. Accetta il salvataggio locale della conversazione inventata.

La prima visita comincia con il Mago e prosegue con Lumi, quando accetti la
presentazione. Puoi poi tornare da Lumi per una seconda e una terza visita. Ogni
tuo messaggio raggiunge entrambe le versioni. Leggi le due proposte e scegli se conservare
o scartare lo scambio completo: solo ciò che conservi entra nella storia e nelle
memorie. Poi valuta A e B, prima di scoprirne l'identità o ascoltarne la voce. Gli
spunti sono facoltativi: non devi recitare un copione né forzare una risposta prevista. Al ritorno comincia con un semplice
«Ciao, eccomi!», senza chiedere subito di ricordare.

Non assegnare un voto a un aspetto che non hai ancora potuto osservare; per salvare
la valutazione serve almeno un aspetto valutato per entrambe le versioni. Preferisci
esempi concreti a un'impressione generale, e annota se nessuna delle due risposte
funziona. Puoi esportare il JSON anonimo prima di rivelare le architetture. La
rivelazione chiude la fase di dialogo e valutazione; dopo, il resoconto include anche
l'identità delle versioni e le loro prospettive. Una prova non stabilisce un vincitore:
ci serve a capire che cosa merita di essere sviluppato e che cosa non funziona ancora.

La prova usa testo e voce sintetizzata facoltativa; non attiva il microfono. Per
vedere soltanto l'interfaccia, senza chiave e senza chiamate a pagamento, aggiungi
`--no-api` e usa una cartella separata, per esempio `./author-comparison-preview`.
