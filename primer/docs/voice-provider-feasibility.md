# Voice-provider feasibility — preliminary review, 17 September 2026

## Recommendation and status
OpenAI voice over WebRTC is a candidate for adult prototype evaluation, not an approved
provider for Magiteq's child-directed launch. No account, API key, model access, pricing
agreement, ZDR approval or paid usage has been verified or activated.
This is a focused feasibility check, not a comparative market survey.

## Verified official starting points
- [WebRTC guide](https://developers.openai.com/api/docs/guides/voice-webrtc)
  establishes a documented browser voice connection route. Exact model/endpoint and voice handoff
  behaviour must be selected from current documentation at implementation.
- [Under-18 guidance](https://developers.openai.com/api/docs/guides/safety-checks/under-18-api-guidance)
  says not to process personal data of under-13s or those below applicable digital-consent age
  without implementing API zero data retention; it also describes additional safeguards.
- [Data controls](https://developers.openai.com/api/docs/guides/your-data)
  says ZDR and Modified Abuse Monitoring require prior approval and additional requirements.
  Its endpoint/model and regional tables need checking for our exact configuration.
  It specifically says Realtime tracing is not currently EU data-residency compliant.

## Implications for this project
Do not mistake documented technical capability for account eligibility.
Do not assume “not used for training”, EU hosting, ordinary API access, or parent permission
is equivalent to ZDR approval. Magiteq-owned persistent memory is a separate processing decision.
Keep real children's personal data out of provider tests until the required arrangement is established.
Adult testing uses adults' own voices and fictional child scenarios, not recordings or histories of children.

## Before paying or selecting production stack
1. Obtain confirmation of the intended child-directed companion use and exact retention configuration.
2. Verify eligible voice model/endpoints, region and every added processing service.
3. Confirm available voices and Italian/English behaviour; no voice cloning in the first slice.
4. Check current rates, account access, server-held credentials, restricted test project and usage controls.
5. Test turn timing, interruption, tool calls and separate-character handoffs with adults.
6. Record actual cost per session and projected light/typical/heavy family usage.
If commercial eligibility is unresolved, continue provider-independent world/memory work and
evaluate alternatives through their own official terms. Do not silently replace child-use approval with adult-only success.

## Budget and setup
€500/month remains total ceiling, not advance authorization to spend it.
Propose at most €30 for an initial supervised adult voice audition, only after secure account setup
and a concrete price estimate. This is a proposed allocation, not activated credit.
Existing subscriptions, taxes and other project spend count when reconciling available budget.
Use application limits and provider controls; do not describe billing alerts as hard caps.
Never ask Piero to paste an API key in chat or commit it to GitHub.
No new connector subscription required for the specification stage.

## What remains unknown
Magiteq ZDR eligibility, account limits, exact model choice, observed quality/latency,
voice-switch mechanism, final legal review and family-pilot readiness.
Consequently no production-provider approval or date is promised.
