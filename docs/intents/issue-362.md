---
title: Handle malformed portal addresses
issue: 362
date: 2026-12-26
---

# Handle malformed portal addresses

## Problem

When an address under `/app` contains invalid percent-encoding, a signed-out visitor gets a generic error page with status 500 instead of a "bad request" reply. SvelteKit used to answer these addresses itself. Since the update in issue #358 it runs the portal's hooks first, and the redirect to sign-in is not handled there.

## Outcome

Any address with invalid percent-encoding that reaches the portal's hooks gets a plain reply with status 400, signed in or not. Every other address behaves as before.

## Constraints

- The fix stays in the portal's own code; no package changes (operator).
- The sign-in redirect stays as it is for valid addresses (operator).
- Never weaken or remove a test (operator).
- A merge to `main` deploys the portal, so the change is checked before it merges (`.github/workflows/deploy.yml`).

## Open questions

None.

## Acceptance criteria

- An address with invalid percent-encoding that reaches the hooks gets status 400, signed in or not.
- Valid addresses, including ones with encoded characters, behave as before.
- Signed-out visitors to `/app` are still redirected to `/login`.
- Tests cover the new reply, and the existing tests pass unchanged.
