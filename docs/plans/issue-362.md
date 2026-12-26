---
title: Handle malformed portal addresses
issue: 362
date: 2026-12-26
---

# Handle malformed portal addresses

## Context

Implements `docs/specs/issue-362.md`: the portal answers an address it cannot decode with a plain 400 reply, before the session lookup and the sign-in redirect.

## Files

- `apps/stacker/src/hooks.server.ts`
- `apps/stacker/src/hooks.server.test.ts` (new)
- `apps/stacker/tests/e2e/malformed-address.spec.ts` (new)
- `docs/auth-flow.md`
- `docs/intents/issue-362.md`
- `docs/specs/issue-362.md`
- `docs/plans/issue-362.md`

## Work order

1. Write `hooks.server.test.ts` against the exported `handle`, with stand-ins for the Supabase client and for SvelteKit's `sequence`, which only works while SvelteKit is handling a request. Run it: the malformed addresses fail, and the valid ones pass.
2. Write `malformed-address.spec.ts` for the browser suite, which goes through the real `sequence`. Run it against a build: it fails.
3. Add `rejectMalformedAddress` to `hooks.server.ts` and order the sequence as `securityHeaders`, `rejectMalformedAddress`, `supabaseHandle`, `authGuard`. Both tests pass.
4. Update the `hooks.server.ts` line in `docs/auth-flow.md`.

## Tests

- Unit, run in CI: five malformed addresses signed out and one signed in get the 400 reply; six valid addresses, one with an invalid sequence in its query string, are served with a hardening header; three valid addresses under `/app` redirect to `/login` when signed out; `/app` is served when signed in.
- Browser suite, not run in CI: three malformed addresses get the 400 reply from a running build.

No existing test changes.

## Verification

Before the push:

- `make check` exits 0, with 35 portal unit tests passed, up from 19.
- `make verify` exits 0, including the petdata database tests, the generated types, and the production build.
- `npm run test:e2e` passes all 15 browser tests, up from 12.
- The same requests to a build of `origin/main` and a build of this branch, in Cloudflare's local runtime, differ only for malformed addresses.

On the pull request: every check is green, including `deploy-stacker`, which publishes a preview. On the preview, `/` and `/login` load, `/app` redirects to `/login`, and `/app/%ff` answers 400.

After the merge:

- The deploy job succeeded.
- `https://evermore.backchain.app/_app/version.json` shows a later version than `1798238238389`, so the new build is the one answering.
- The same four addresses answer as they did on the preview.
- The operator signs in, opens the chat page, and signs out.

Rollback: if any check after the merge fails, the operator re-runs only the `deploy-stacker` job of Actions run 51858463413, the last portal deploy. The operator then merges a revert of the pull request so `main` matches. Once `version.json` changes again, repeat the checks of `/`, `/login`, and `/app`; the previous build does not give the new reply.

## Experiments

- The new tests fail without the fix for the expected reason: supported. Evidence: signed out, addresses under `/app` threw the redirect to `/login`, and the others were passed on instead of refused. Plan change: none.
- SvelteKit's `text()` helper is enough for the reply: refuted. Evidence: it sets no content type. Plan change: the hook returns a standard `Response`, which sets `text/plain`.
- Adding the hook first in the sequence is enough: refuted. Evidence: the reply then lacked the hardening headers. Plan change: `securityHeaders` runs first.
- Valid addresses are unaffected: supported. Evidence: 20 valid addresses, each requested with GET and HEAD, gave the same status, headers, and body on both builds, signed out and with a local stand-in for a signed-in session. Plan change: none.

## Architect review

- Important: the plan skipped the petdata database tests in `make verify` -> amended: `make verify` runs in full before the push.
- Important: the intent said every malformed address gets status 500, but only those under `/app` do -> amended.
- Important: `docs/auth-flow.md` said every request calls `getUser()`, but a signed-out request does not -> amended.
- Important: the checks after a rollback included the new reply, which the previous build does not give -> amended.
- Nit: some addresses never reach the hooks, such as built assets -> amended in the intent and the spec.
- Nit: no unit test checked a hardening header on an ordinary page, although the hook that sets them moves -> amended: the valid-address test checks one.
- Nit: the spec and the test comment simplified how SvelteKit decodes addresses and when `sequence` works -> amended.
