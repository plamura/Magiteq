# Visible-world walkthrough

The bilingual interface is connected to the Python/SQLite engine through a local HTTP service.
There is no parallel browser-only simulation of permissions or storage.

## Start

See START_HERE.txt. Run `python3 start.py` from this folder. A browser opens on loopback.
Python standard library only; no accounts, external assets, service fees or model access.
The program binds only to 127.0.0.1. A random per-launch capability in the URL fragment authorizes
API requests through a header. Static files never contain this capability; it is not an AI-provider key.
Only this computer should use the app. Do not forward the port or share the capability URL.

## Implemented in the interface

- Garden and two house views, with illustrations, engine-backed object cards and scene labels.
- Add, remove or move an owned object between the Garden and the child's house.
- Hide an object from visitors, or protect it from a permitted collaborator's edits.
- Invite/dismiss Lumi and the Wizard where the participant is the host.
- Explicitly rehearsed invitation from Lumi into Lumi's own house.
- Explicitly rehearsed Lumi edit to test successful and blocked actions.
- A quiet, humorous Wizard arrival line following a confirmed invitation. No audio or flashing animation.
- Save, selectively share and forget fictional notes. Note sharing is session-scoped (up to one hour),
  independent of room access; the UI says that it applies outside the room too.
- Adult read-only inspection of child/Lumi/Wizard views. These are controlled test identities,
  not authenticated real children or autonomous characters.
- Italian/English interface switching without resetting the world. User-created names and notes
  are retained as written, not automatically translated. Initial fixtures use bilingual names.

Invitations mean access, not an autonomous character's decision to visit. The decorative character
figures indicate room access in this rehearsal. The notebook is a separate collection of notes;
attaching memories to individual objects is not implemented yet.

## Data and permission behaviour

The service returns only engine-authorized objects/notes for the requested inspection identity.
The browser removes old view content before changing identity/room and on failed refreshes.
Views refresh every five seconds, on focus, and when returning to a visible tab. A server-supplied
expiry deadline clears the view when permissions expire. Another tab's changes can take up to five
seconds to appear; any attempted action is still checked against current engine permissions.

The adult owns all local test identities. The request schema does not accept arbitrary mutation actors;
the service chooses the child identity, except for two explicitly labelled rehearsal actions.
This is not a production family authentication/authorization implementation.
Host and Origin checks, a per-launch token, a strict static-file allowlist, a request-size bound and
Content Security Policy reduce accidental exposure. They are not a production security certification.

Objects and notes persist across server restarts. Restart ends all visits/sharing grants and issues
fresh session/capability tokens. SQLite is local and unencrypted; no raw audio or transcripts exist.
Browser-side forgotten data can have existed in earlier responses: forgetting is not a claim of
erasing already delivered information, filesystem pages or backups.

## Verification

```sh
python -m unittest -v
node check_ui.cjs
```

18 Python tests passed: 12 core tests plus 6 end-to-end HTTP tests, including process restart,
authorization/origin checks, private-object filtering, rejected protected edits and idempotent retries.
JavaScript syntax and locale/DOM/state regression checks passed. The UI regression checks use a DOM
stub and verify stale-private-view clearing, network failure, read-only retries and expiry clearing.
Independent review prompted these client fixes and the clarification of session-wide note sharing.

No real-browser layout, screen-reader or Android-device testing has been completed in this environment.
There is no test browser installed. Phone/tablet CSS is implemented but visual quality remains to be
verified by opening the walkthrough; do not interpret the logic tests as browser screenshots.

## Still to build

Live voice; model-driven action proposals; actual character handoffs and independent experiences;
production authentication, lifecycle/deletion and account isolation; full relationship memory;
room-interior art and spatial object placement/physics; Android packaging.

This local, adult-only experience provides the connected foundation for those steps. It does not
replace the core product aim of free vocal companionship with menu-driven play.
