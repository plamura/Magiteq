# Primer: voice companion and shared garden — v0.2
Status: implementation specification, not a working voice app. 17 September 2026.

## Supersedes
This document supersedes story-centred and text-first assumptions in product-plan.md,
budget-and-delivery.md and first-prototype.md. The existing clickable demo is retained as an
early interface experiment. It is not the target product.

## Confirmed direction
- Relationship is central; stories and learning are optional parts of it.
- Lumi contributes personally meaningful interests and invitations, asks direct caring questions,
  and avoids default assistant-style menus. Respecting refusal does not mean withdrawing attention.
- Founder preference: same-gender companion, explicitly configured without inference from speech or interests.
- Natural, emotionally attuned, interruptible voice conversation is essential.
- Italian and English from the outset; room for more languages.
- Persistent, selective memory and understanding operating tactfully in the background.
- Lumi has a distinctive identity and actual, traceable activities, eventually including bounded independent activity.
- Shared play with visible consequences and persistent world state.
- Lumi as peer; summonable supporting characters, initially a Wizard, with a Fairy later.
- Build an experience worth paying for, measure costs, retain the €500/month overall ceiling.
- Initial team: Piero and agents; Edgardo may join later. Adult testing first.
- Ages 7–10 remains provisional.

## First vertical slice
Open a browser-based Lumi room, speak freely, build a miniature garden together, invite
the Wizard with scoped context, end the session, return to the same garden and commitments.
Garden is a first test environment, not a requirement to participate in every conversation.
No activity menu required before speaking. Android application packaging follows validation.

## Three visits
A. Meeting: Lumi responds to free speech; user names a garden and suggests a bridge.
B. Building: Lumi proposes a support; user says “leave the roof for me”.
   Wizard can be invited to discuss the bridge, without receiving unrelated private conversation.
C. Returning: garden state and boundary persist; Lumi accurately reports what changed.
   If no background task ran, it does not invent an intervening experience.

## Components (proposed)
- Browser client: audio start/mute/end controls, active-speaker identity, garden and optional captions.
- Voice adapter: bidirectional audio, interruptions, explicit IT/EN preference and natural code-switching.
- Application server: authentication for adult test profiles, session lifecycle, policy and action validation.
- Persistent database: world objects, authorized memories, commitments and event records.
- Character configuration: Lumi and Wizard prompts/voice configuration; one active speaker at a time.
- No need for parallel model calls or always-running agents in the initial version.

## Voice requirements
Microphone starts only after explicit user action. Mute and end must actually stop capture.
Handle permission denial and network loss honestly. Do not resume recording automatically.
User speech interrupts playback; reconcile the model's conversation state with audio actually heard.
Do not infer that an interrupted proposal was accepted. Critical permissions require an explicit answer.
Allow thinking pauses; avoid interpreting silence as distress or repeatedly demanding an answer.
Distinct voices may require separate provider sessions: verify that before implementation;
no promise of mid-session voice switching. Transfer only permitted context.
Measure end-of-turn-to-first-audio latency, interruption-stop latency and IT/EN intelligibility.
Proposed adult-test targets: p95 response onset under 2 seconds, playback stop under 300 ms.
These are targets, not measured capabilities. Test on the actual phone/tablet and network.

## World action contract
Allowed initial actions: inspect, propose, place, move, rename, remove, undo.
Every mutation receives actor, profile/world ID, object ID, expected revision,
request ID (idempotency), and explicit permission evidence where required.
Server checks ownership, protected objects and commitments; executes a transaction;
returns confirmed result or error. Spoken completion follows confirmation, never precedes it.
Duplicate requests cannot duplicate objects. Stale revisions reject safely and request a refresh.
Actions already committed before an interruption remain real; inspect and explain instead of silently undoing.
No damage to another participant's work without permission.
Lumi may propose freely; changing shared work requires consent to a specific action or bounded grant.

## Memory and commitments
Memory fields: ID, profile ID, type, content, source event, uncertainty, visibility,
created/updated times, expiry/review time, status.
Types: stated preference, shared event, open project, commitment, protected boundary, tentative interpretation.
Speculative explanations of distress remain transient unless a separately justified, authorized memory
purpose exists; never promote an unverified explanation to fact. A declined disclosure sets a boundary.
Care can influence considerate actions without hidden tests, repeated probing or invented personal history.
Lumi's factual account of its activities must cite actual event IDs internally.
Fictional origin lore is tagged as fiction, never mixed with activity evidence.
Sensitive disclosures are not automatically persisted as preferences or personality traits.
Routine continuity uses authorized project events; ask before adding personal long-term details.
Participant can inspect, correct and forget memories; a correction supersedes old versions.
Deletion covers derived summaries and retrieval indexes; do not revive forgotten material from old prompts.
Security/event records retain only necessary minimal fields under a documented retention policy.
Persist world state separately: forgetting a conversation does not silently destroy a garden.
Profile deletion removes both; provide an explicit separate world-reset action.
Do not persist raw audio by default. Disable content-bearing debug traces for real conversations.
No automatic parent transcript feed or inference of emotional diagnoses.

Commitment fields: actor, beneficiary, action, scope, status, permission, due condition,
source event and associated object IDs. Statuses: proposed, accepted, fulfilled, cancelled, blocked.
“Leave the roof for me” creates an enforceable object boundary, not just a prose reminder.
Permission must survive neither scope expansion nor revocation; no fabricated consent.

## Supporting character handoff
1. Suggest or respond to invitation; permit refusal without repeated persuasion.
2. Offer a minimal summary: “Tell the Wizard about the bridge, and nothing else?”
3. Record scope, then start the Wizard with only allowed world state and summary.
4. Wizard ends or participant dismisses it. Resume Lumi without sharing additional disclosures automatically.
Summoning the Wizard is not authorization to share all memory. Character-to-character secrecy claims
must match actual backend access controls. Serious-risk policy remains explicit at product level.

## Work order
1. Review character proposal and dialogue tone with Piero.
2. Build provider-independent garden engine and memory/commitment persistence with synthetic fixtures.
3. Establish secure voice account/configuration for adult trials; integrate audio and authorized tool actions.
4. Run three adult visits and independent review, fix failures, then select voices.
5. Only later add explicit sandbox tasks between visits.
6. Child testing and distribution require the earlier provider/privacy/specialist readiness gates.

## Acceptance before calling the slice complete
- Free voice interaction in both languages, interruption and microphone controls verified on devices.
- Reconnection does not lose confirmed actions or repeat them.
- Project and “leave it for me” boundary survive application restart.
- No successful action claim after rejected/failed tool call.
- Wizard invitation refusal honored; unrelated memories absent from its supplied context.
- Correction/deletion works across summaries; profiles do not leak data.
- No invented independent activities and no pressure to return.
- Audition includes spontaneous sharing, a direct caring question, refusal without repeated probing,
  and support that does not assert a guessed cause. Gender configuration and IT/EN agreement verified.
- Actual cost ledger and application usage ceilings tested.
No completion claim based only on a polished interface or a prompt simulation.
