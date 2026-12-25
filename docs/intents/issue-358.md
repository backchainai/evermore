---
title: Update portal dependencies
issue: 358
date: 2026-12-25
---

# Update portal dependencies

## Problem

Seventeen packages in the portal's lockfile are behind their current releases, including the SvelteKit framework, the markdown sanitizer, and the build tools. `.github/dependabot.yml` covers only GitHub Actions, so nothing proposes npm updates and the lockfile drifts further.

## Outcome

The portal is built from the target versions listed in issue #358. Its pages, sign-in, and chat behave the same for the people who use it.

## Constraints

- Move each package no further than its target, and change no other package beyond what those need (operator).
- Stay on SvelteKit 2. Version 3 needs new major versions of Vite, TypeScript, and the Svelte plugin (operator).
- Change the portal only; the two Worker lockfiles are separate work (operator).
- Never weaken or remove a test to make an upgrade pass (operator).
- A merge to `main` deploys the portal, so the change is checked before it merges (`.github/workflows/deploy.yml`).

## Open questions

None.

## Acceptance criteria

- `apps/stacker/package-lock.json` locks the seventeen packages at their targets, and any other package changes only because one of them needs it.
- `apps/stacker/package.json`, application code, and tests do not change.
- The portal's unit and browser tests pass unchanged.
- `make check` and `make verify` exit 0.
- After the merge, the portal deploy succeeds and its pages load.
