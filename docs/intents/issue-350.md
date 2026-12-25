---
title: Update retriever web framework dependencies
issue: 350
date: 2026-12-24
---

# Update retriever web framework dependencies

## Problem

Five packages behind retriever's web layer are locked at versions from early 2026: `python-multipart`, `starlette`, `pyjwt`, `anyio`, and `certifi`. `.github/dependabot.yml` covers only GitHub Actions, so nothing proposes Python updates and the lockfile drifts further from the maintained releases.

## Outcome

Retriever runs on the target versions listed in issue #350. Its API behaves the same for the portal and its users.

## Constraints

- Move each package no further than its target, and change no other package (operator).
- Change retriever only; the document-processing packages, other services, and npm lockfiles are separate work (operator).
- Never weaken or remove a test to make an upgrade pass (operator).
- A merge to `main` deploys retriever, so the change is checked before it merges (`.github/workflows/deploy.yml`).

## Open questions

None.

## Acceptance criteria

- `services/retriever/uv.lock` locks the five packages at their targets and leaves every other package as it is on `origin/main`.
- Retriever's tests pass unchanged.
- `make check` exits 0.
- After the merge, the retriever deploy succeeds and its health check responds.
