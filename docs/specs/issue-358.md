---
title: Update portal dependencies
issue: 358
date: 2026-12-25
---

# Update portal dependencies

## Requirements

1. `apps/stacker/package-lock.json` locks the seventeen packages in issue #358 at their targets.
2. Every other package that changes is required by one of the seventeen. Most come with `wrangler`: `miniflare`, `workerd`, `sharp`, `esbuild`, and the `cloudflare` client with its own dependencies. A package whose locked version still fits stays where it is.
3. The server code that runs on Cloudflare contains the same npm packages as before. Five of them change version: `@sveltejs/kit`, `devalue`, `dompurify`, `qs`, and `svelte`, which Vite compiles into the portal's own code.
4. `apps/stacker/package.json`, application code, and tests do not change.
5. The generated API types do not change.

## Design

A lockfile-only change. The ranges in `package.json` already allow the targets, and both CI and the deploy install with `npm ci`, so the lockfile alone decides what is built.

SvelteKit stays on 2.70.4, the current release of version 2, with adapter 7.2.10. The adapter uses the locked `wrangler`, 4.171.0, to read the Cloudflare configuration and for local development and preview. The deploy itself runs the version pinned in `.github/workflows/deploy.yml`, which does not change.

npm labels SvelteKit, its adapter, and Vite as development dependencies, but SvelteKit's code is part of what runs live.

Behaviors that change include:

- Each page's `link` header lists one more file to preload, because the build splits its scripts differently.
- SvelteKit moves focus off the active element before it updates the page during a navigation.
- An address with invalid percent-encoding now reaches the portal's hooks instead of getting SvelteKit's plain-text reply.
- SvelteKit counts only a cookie's name and value toward the 4,096-byte limit. Supabase splits its session cookie well below that.

## Decisions applied

- ADR 0029: the portal deploys to Cloudflare Pages on a merge to `main`, with a preview deploy for each pull request.
- ADR 0032: the session cookie and the response headers that go with it stay as they are.
- ADR 0039: this change runs through intent, spec, and plan.

## Flagged concerns

None.

## Acceptance tests

- Requirements 1 and 2: comparing the lockfile with `origin/main` shows the seventeen packages at their targets, and each other changed package has a dependent that needs the new version.
- Requirement 3: bundling the built Worker lists the same package names before and after. `svelte` is not listed by name, because Vite has already compiled it in.
- Requirement 4: `git diff --stat origin/main` lists only the lockfile and this issue's intent, spec, and plan.
- Requirement 5: `make verify` regenerates the types and finds no difference.
- All: `make verify` exits 0, and `npm run test:e2e` passes.
