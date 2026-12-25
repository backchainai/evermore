---
title: Update petdata dependencies
issue: 355
date: 2026-12-25
---

# Update petdata dependencies

## Problem

Sixteen packages in petdata's lockfile are behind their current releases: nine that the service runs and seven development tools. `.github/dependabot.yml` covers only GitHub Actions, so nothing proposes Python updates and the lockfile drifts further.

## Outcome

Petdata runs on the target versions listed in issue #355. Its API behaves the same for the portal and its users.

## Constraints

- Move each package no further than its target, and change no other package beyond what `virtualenv` needs (operator).
- Change petdata only; other services and npm lockfiles are separate work (operator).
- Never weaken or remove a test to make an upgrade pass (operator).
- A merge to `main` deploys petdata, so the change is checked before it merges (`.github/workflows/deploy.yml`).

## Open questions

None.

## Acceptance criteria

- `services/petdata/uv.lock` locks the sixteen packages at their targets and leaves every unrelated package as it is on `origin/main`.
- The image installs the same set of packages as before.
- Petdata's tests pass unchanged, including the integration tests.
- `make check` and `make verify` exit 0.
- After the merge, the petdata deploy succeeds and its health check responds.
