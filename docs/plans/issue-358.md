---
title: Update portal dependencies
issue: 358
date: 2026-12-25
---

# Update portal dependencies

## Context

Implements `docs/specs/issue-358.md`: the portal's lockfile moves seventeen packages to their targets, with the packages those need, and nothing else changes.

## Files

- `apps/stacker/package-lock.json`
- `docs/intents/issue-358.md`
- `docs/specs/issue-358.md`
- `docs/plans/issue-358.md`

## Work order

1. Use npm 11; npm 10, which comes with Node 22, installs from this lockfile but fails at this step. In `apps/stacker`, set these exact versions in `package.json` for the moment: `@sveltejs/kit` 2.70.4, `@sveltejs/adapter-cloudflare` 7.2.10, `svelte` 5.55.7, `vite` 6.4.6, `vitest` 4.1.12, `wrangler` 4.171.0, and `dompurify` 3.5.0. Add temporary `overrides` for `devalue` 5.9.3, `qs` 6.16.1, `postcss` 8.5.23, `source-map-js` 1.2.2, `picomatch` 4.0.4, `brace-expansion` 2.1.7, `@redocly/openapi-core` 1.34.20, `ws` 8.23.0 under `@supabase/realtime-js`, and `undici` 7.30.1 under `jsdom`. Run `npm install --package-lock-only`.
2. Restore `package.json` from `origin/main` and run `npm install --package-lock-only` again. npm keeps the new versions, because the original ranges allow them. `nanoid` settles at 3.3.20, within the range `postcss` 8.5.23 asks for.
3. Put back what npm changed without need. Restore the `origin/main` entries for `chai`, `tinyrainbow`, and `@speed-highlight/core`. Give the copy of `@cloudflare/workers-types` under the adapter its `origin/main` version, 4.20260312.1. Remove the six new entries under `@tailwindcss/oxide-wasm32-wasi`, which are bundled inside that package. npm may add those six back when it rewrites the lockfile; `npm ci` accepts the lockfile without them.
4. Run `npm ci` in `apps/stacker`, then `make check` from the repository root. Commit the lockfile once it exits 0.

## Tests

No tests are added or changed. The unit tests cover markdown rendering and the Stripe webhook, and the browser tests cover the signed-out pages, the redirects to sign-in, and the response headers. Neither signs in, so the signed-in comparison below covers chat and documents.

## Verification

Before the push:

- `make check` exits 0, with 19 portal unit tests passed, the same count as on `origin/main`.
- `make verify` exits 0, including the production build and the generated types.
- `npm run test:e2e` passes all 12 browser tests. CI does not run them.
- `git diff --stat origin/main` lists only the four files above.
- A clean `npm ci`, type check, unit test run, and build pass on Linux with Node 22, the version CI and the deploy use.

On the pull request: every check is green, including `deploy-stacker`, which publishes a preview. On the preview, `/` and `/login` load, `/app` redirects to `/login`, and `/favicon.png` answers `200`.

After the merge:

- The deploy job succeeded.
- `https://evermore.backchain.app/_app/version.json` shows a later version than `1798216962470`, so the new build is the one answering.
- The same four pages answer as they did on the preview, and `/login` loads in a browser with no console errors.
- The operator signs in, opens the chat page, and signs out. The signed-in comparison before the push covers chat answers and documents.

Rollback: note the new build's version first. If any check after the merge fails, the operator re-runs only the `deploy-stacker` job of Actions run 51816291998, the last portal deploy, which took about one minute. The operator then merges a revert of the pull request so `main` matches. Both rebuild the portal from the previous lockfile, so `version.json` changes again; once it has, repeat the page checks.

## Experiments

Run in two scratch copies of `origin/main`, one with the current lockfile and one with the new one.

- The existing ranges allow every target: supported. Evidence: after `package.json` was restored, npm kept the new versions and `npm ci` accepted the lockfile. Plan change: none.
- Only required packages change: refuted at first. Evidence: four packages had moved although their locked versions still fit, and npm had added six entries that nothing needs. Plan change: step 3 undoes both.
- The checks pass unchanged: supported. Evidence: 19 unit tests, the type check, and the build pass on both, and the 12 browser tests pass on both. Plan change: none.
- The live server code contains the same packages: supported. Evidence: bundling both builds gave the same 37 package names, four at new versions, with `svelte` compiled in. Plan change: none.
- The pages answer the same: supported. Evidence: 23 requests to each build in Cloudflare's local runtime, bundled by the deploy's own wrangler version, gave the same status, headers, and body. Only the `link` header differs, with one more entry. Plan change: recorded in the spec.
- Signed-in use stays the same: supported. Evidence: with a local stand-in for Supabase and the retriever, signing in, a refused password, chat history, a question, the document list, and signing out gave the same pages on both. 22 sample answers rendered to identical HTML. Plan change: none.

## Architect review

- Important: the spec said SvelteKit stops prefetching links on a slow connection, which both versions handle the same way -> amended: the claim is removed.
- Important: `@cloudflare/workers-types` had moved although its locked version still fits -> amended in the lockfile and step 3.
- Important: the work order did not produce six of the lockfile's entries, and nothing needs them -> amended: they are removed.
- Important: the work order did not say which npm version it needs -> amended.
- Important: nothing after the merge covered sign-in -> amended: the operator signs in, opens the chat page, and signs out.
- Nit: no check that a rollback took effect -> amended.
- Nit: the count of live packages at new versions did not explain `svelte` -> amended here and in the spec.
