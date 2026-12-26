---
title: Handle malformed portal addresses
issue: 362
date: 2026-12-26
---

# Handle malformed portal addresses

## Requirements

1. When the path of an address cannot be decoded, the portal replies with status 400 and the plain text `Malformed URI`, for every path and method that reaches the hooks, signed in or not.
2. That reply does not contact Supabase.
3. That reply carries the hardening headers from ADR 0032.
4. Every address whose path can be decoded gets the same status, headers, and body as before. An invalid sequence in the query string alone does not count as malformed.

## Design

A new hook, `rejectMalformedAddress` in `apps/stacker/src/hooks.server.ts`, tries `decodeURI` on the path and returns the 400 reply when that fails. SvelteKit's own check also uses `decodeURI`, and both accept the same addresses.

The hook runs before `supabaseHandle` and `authGuard`, so no session lookup or redirect happens for these addresses. `securityHeaders` moves from last to first in the sequence, so its headers also reach the new reply. Existing replies do not change: the hooks between return the response untouched, and a redirect or error thrown from one skips `securityHeaders` in either order.

The text and status match the reply SvelteKit gave before issue #358. Since that update, SvelteKit shows the portal's error page, also with status 400, wherever the redirect does not happen. Those addresses now get the plain reply too, so every malformed address that reaches the hooks is answered the same way.

## Decisions applied

- ADR 0032: the session cookie does not change, and the hardening headers on existing replies do not change.
- ADR 0039: this change runs through intent, spec, and plan.

## Flagged concerns

None.

## Acceptance tests

- Requirements 1 to 3: `apps/stacker/src/hooks.server.test.ts` checks the status, text, content type, one hardening header, and that no Supabase client is created. `apps/stacker/tests/e2e/malformed-address.spec.ts` checks the reply from a running build.
- Requirement 4: the unit tests cover valid encoded addresses, a hardening header on them, and the redirect. Before the push, the same requests to a build with and without the change give the same replies, signed out and signed in.
- All: `make check` and `make verify` exit 0, and `npm run test:e2e` passes.
