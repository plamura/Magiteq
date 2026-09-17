# Primer working agreement

## Authority and source of truth
Piero is product owner. Read README.md and docs/ before changing scope.
Confirmed decisions and provisional assumptions must remain distinct.
Edgardo may join later; maintain clear setup instructions and a decision log.
No purchases, new subscriptions or public release without an explicit applicable instruction.

## Delivery
Work in focused branches and reviewable pull requests.
Preserve existing company files outside primer/.
Prefer the smallest working increment. Record what works, what was checked and what remains simulated.
Do not claim that a prototype is an app, that a planned cap is enforced or that a connection is a deployment.
No additional paid tools merely to simplify agent work.
Use synthetic data only in development fixtures.
Keep credentials out of repositories, files presented to users and logs.

## Roles
Coordinator: product decisions, dependencies and user-facing progress.
Implementation: small bounded changes with acceptance criteria.
Independent reviewer: substantive code/security/behaviour risks before live pilots.
Activate agent roles as needed; avoid parallel edits to the same files.
Agents do not substitute for qualified legal or child-development review.

## Architecture
Maintain locale resources from the first screen, initially Italian and English.
No provider keys on clients; backend owns production policy and provider access.
Keep story state distinct from child memory; isolate profiles.
Do not add a microservice or agent framework without a demonstrated need.
Defer provider/framework versions until implementation and verify current official documentation.

## Quality
Check representative phone/tablet widths, accessibility, language parity and stopping flows.
Use tests for meaningful behavioural risks, not mirrors of trivial implementation.
Never use actual child dialogues in test fixtures.
Review unsafe output, prompt injection, memory contamination, sibling isolation and deletion before a child pilot.
Safety checks cannot be disabled to lower costs.

## Handoff
Every implemented milestone must document how to run it, dependencies, tests,
known limits, data handling and any operating costs.
