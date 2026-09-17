# First prototype: meet your companion and create a story

## Purpose
Validate a friendly, comprehensible experience with Italian/English parity at zero API cost.
This is a scripted interaction demonstration for adult review, not a live AI app or child trial.

## Flow
1. Adult introduction: explains demo, provisional age group and fictional data.
2. Language choice: Italiano / English.
3. Meet the companion: brief AI identity explanation; optional fictional nickname, no real name required.
4. Choose story ingredients: protagonist, location and a challenge.
5. Read a short branching story; choose what happens next.
6. Change language without losing selections or story progress.
7. Finish: recap the invented story and offer a drawing or family activity.
8. Restart or close without guilt, rewards pressure or a subscription prompt.

## Example text
English introduction: “I’m a make-believe companion powered by a computer. Shall we invent a story?”
Italian introduction: “Sono un compagno di fantasia che funziona grazie a un computer. Inventiamo una storia?”
English ending: “Our story can rest here. Would you like to draw the place we imagined?”
Italian ending: “La nostra storia può riposare qui. Ti va di disegnare il luogo che abbiamo immaginato?”

Copy is provisional and should be reviewed for naturalness with the final character.

## Implementation boundaries
- Single small browser prototype; Android phone/tablet responsive layout.
- No API keys, network services, accounts, analytics, uploads, microphone permission or paid assets.
- Use fictional choices and in-memory state. No persistence across page reloads.
- Do not display a microphone button as if voice were working.
- Label scripted content as a demonstration.
- Keep IT/EN strings separate from interaction logic.
- Include keyboard access, clear focus, readable contrast and generous touch targets.
- Prefer simple original graphics to animation or generated assets requiring more services.

## Acceptance checks
- Complete the whole flow independently in Italian and English.
- Switch language on each stage; all UI updates and selections remain intact.
- Every referenced translation key exists in both locales.
- Story choices visibly affect the next passage; no dead ends.
- Finish/restart works; no personal data survives reload.
- Layout works at representative phone and tablet widths without clipped controls.
- No outgoing application network requests and no secret or personal data.
- Adult reviewer can distinguish implemented interactions from future voice/memory features.

## Next prototype, only after this one is reviewed
A measured live voice slice for adult testers, subject to provider eligibility and data design.
This first demonstration cannot establish speech quality, safety, model reliability,
persistent memory performance, subscription demand or long-term engagement.
