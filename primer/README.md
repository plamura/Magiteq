# Primer by Magiteq
A multilingual virtual companion with natural voice, selective memory, real shared activities and a persistent relationship.

## Current direction
Read [Companion vision v0.2](docs/companion-vision-v2.md) first. It supersedes the earlier story-centred and text-first assumptions.
The spatial design now has a shared Garden, Lumi's own house, the child's private house and a summonable Wizard; see [shared-world core](world/README.md).

- [Lumi and Wizard character proposal](docs/character-proposal-v1.md): identity, voice direction and Italian/English audition scripts.
- [Visible-world walkthrough](world/WALKTHROUGH.md): bilingual local interface connected to the engine; see [Start here](world/START_HERE.txt).
- [Shared-world core](world/README.md): implemented persistence, room invitations, object permissions and explicit memory sharing.
- [Voice-provider feasibility](docs/voice-provider-feasibility.md): verified starting points, unresolved eligibility and setup sequence.
- [Existing clickable story demo](demo/README.md): early scripted interface experiment.
- [Team working agreement](AGENTS.md)
- Earlier context: [original product plan](docs/product-plan.md), [budget](docs/budget-and-delivery.md), [first demo scope](docs/first-prototype.md).

## Status — 17 September 2026
Implemented: offline Italian/English story demo; Python/SQLite shared-world engine; connected Italian/English local visible-world interface.
Validation: 18 Python core/HTTP tests passed, plus JavaScript locale/DOM/state checks. Independent reviews informed permission and privacy-view fixes. Browser layout and real-device testing remain outstanding.
Persistent objects, private rooms, visit expiration/revocation, protected projects and explicit shared notes work in trusted local calls.
Not yet implemented: production authentication, live voice, full relationship memory/commitment lifecycle, actual Wizard conversation or autonomous activity. The new service is an adult-operated loopback walkthrough, not a production child account system.
No live AI service, paid usage, deployment, Android package or child pilot.
Prototype layout/device review remains outstanding; see demo/README.md.
Ages 7–10 remains provisional. Piero and agents initially; Edgardo may join later.
Monthly budget ceiling: €500. No new spending activated.

## Next milestone
Try the connected visible-world walkthrough locally; review layout and interactions on actual devices.
Integrate live voice after secure account setup and configuration checks.
The target experience is meeting, creating together, and returning to a world and relationship that persist.
Activities remain optional: the participant can simply talk.

All changes remain in review branches until merged. The company README is preserved.
