# Product plan v0.1

## Confirmed founder decisions
- Commercial consumer product through Magiteq Srl.
- Android tablets and phones.
- Multilingual from the outset, including English.
- Initially Piero and AI agents; Magiteq engineer Edgardo may join later.
- Cheapest practical route; approximately €500 per month maximum if necessary.
- Therapeutic/social-services product is separate.
- Evolving companion: stories, play, humour, ordinary conversation and learning.
- Ordinary frustration about family or friends should not automatically be reported to parents.

## Working assumptions, not confirmed commitments
- Ages 7–10.
- Italian and English as the first two fully implemented and evaluated languages.
- Initial commercial geography: Italy. Language availability does not imply worldwide distribution.
- Subscription purchased by the parent; no advertising.
- One companion with a stable character and several activities.
- Native Android client is provisional until the first experience has been tested.

## Core experience
A child returns to a familiar companion, resumes an invented world, asks questions and makes choices.
Learning emerges through stories and activities. The experience should invite real-world creativity and comfortable stopping.
Use original characters, art and stories. Primer is a working name pending brand clearance.

## First scope
1. Parent-managed setup and separate child profiles.
2. Spoken interaction with supporting text, pictures and touch.
3. Collaborative storytelling and simple creative challenges.
4. Guided explanations and homework help.
5. Selective, correctable memory for preferences and story continuity.
6. Clear session endings, parent controls and data deletion.

## Multilingual contract
- Keep interface language, conversation language and story language explicit.
- Store UI text in locale resources with stable keys; no embedded English in production UI.
- Prototype supports Italian and English equally, including parent screens.
- The child can deliberately change language; do not silently infer nationality or age from language.
- Preserve story state and character identity when switching languages.
- Parent controls and behaviour protections must work in every supported language.
- Evaluate child speech recognition, pronunciation, idioms, code-switching and regional accents separately for each language.
- Adding a locale requires translated UI, reviewed behaviour examples, voice checks and completed evaluation, not just model capability.
- Design layouts for longer translations; avoid concatenated sentences; use locale-aware plural/date/number formatting.
- Prototype uses text-first interaction; live voice follows as a separate milestone.

## Relationship, privacy and memory
- Be clear that the companion is artificial; do not imply physical supervision.
- No exclusivity, guilt for leaving, affection tied to payment or pressure for longer sessions.
- No routine parent transcript stream or inferred emotional profile.
- Explain actual visibility and retention to parents and children; never promise absolute secrecy.
- Separate fictional story facts from personal facts and uncertain observations.
- Do not retain sensitive disclosures as permanent character traits.
- Offer correction and forgetting; prevent cross-child memory access.
- Serious-risk response requires a reviewed policy before child testing. Do not automatically notify a caregiver named in an abuse disclosure.
- No raw audio retention by default; no child conversation data in ordinary development logs.
- No real child data in prototype fixtures.

## Deferred
Unrestricted browsing, child-to-child social features, camera input, advanced animation,
complete school curricula, diagnosis/therapy, institutional reporting and global distribution.

## Validation
Begin with adult walkthroughs and synthetic dialogues.
Only after provider eligibility, consent/data arrangements and specialist review: a small family pilot.
Observe return beyond novelty, welcome/accurate memory, creative outcomes, comfortable stopping,
parent trust, cost, latency and failures. Do not equate session length with success.

## Decisions still open
Confirm age range; select companion identity; approve exact pilot geography and family research process;
select eligible AI/voice provider after testing; choose subscription and limits from measured costs.
