---
title: Update retriever web framework dependencies
issue: 350
date: 2026-12-24
---

# Update retriever web framework dependencies

## Requirements

1. `services/retriever/uv.lock` locks `python-multipart` 0.0.31, `starlette` 1.3.1, `pyjwt` 2.15.0, `anyio` 4.14.2, and `certifi` 2026.10.19.
2. No other package in that lockfile changes version, and none is added or removed.
3. `services/retriever/pyproject.toml`, application code, and tests do not change.
4. Retriever's OpenAPI description still equals the committed `services/retriever/openapi.json`, so the portal's generated types do not change.

## Design

A lockfile-only change, made with `uv lock --upgrade-package`. The existing version ranges in `pyproject.toml` already allow the targets, and the image installs with `uv sync --frozen`, so the lockfile alone decides what is deployed. FastAPI stays at 0.135.1, which accepts Starlette 1.3.1.

Starlette 1.0 removes interfaces that were already deprecated. Retriever uses none of them: it registers a `lifespan` handler, `add_middleware`, and `add_exception_handler`.

Behaviors that change in PyJWT's key client include:

- It no longer follows a redirect when it fetches the signing keys, so `SUPABASE_URL` must be the `https://` address that serves them directly.
- It waits up to 30 seconds after a key fetch before it fetches again for a key it does not know, so a newly rotated signing key can take that long to be accepted.
- Key lookups take turns, so other signed-in requests wait while one request fetches the keys.

## Decisions applied

- ADR 0024: dependencies stay managed by uv through one lockfile per service.
- ADR 0029: a merge to `main` builds and deploys the retriever container.
- ADR 0039: this change runs through intent, spec, and plan.

## Flagged concerns

- The production `SUPABASE_URL` is a deployment secret and cannot be read back. If it began with `http://`, signed-in requests would fail after the deploy while `/health` stayed healthy. Signing in and using the chat straight after the deploy confirms it.

## Acceptance tests

- Requirements 1 and 2: `git diff origin/main -- services/retriever/uv.lock` changes the version of exactly the five named packages, plus the lockfile's own `revision` line.
- Requirement 3: `git diff --stat origin/main` lists only the lockfile and this issue's intent, spec, and plan.
- Requirement 4: `app.openapi()` equals the parsed `services/retriever/openapi.json`.
- All: `make check` exits 0.
