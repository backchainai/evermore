---
title: Update retriever web framework dependencies
issue: 350
date: 2026-12-24
---

# Update retriever web framework dependencies

## Context

Implements `docs/specs/issue-350.md`: retriever's lockfile moves five web-layer packages to their target versions and changes nothing else.

## Files

- `services/retriever/uv.lock`
- `docs/intents/issue-350.md`
- `docs/specs/issue-350.md`
- `docs/plans/issue-350.md`

## Work order

1. In `services/retriever`, run `uv lock` with `--upgrade-package` for `python-multipart==0.0.36`, `starlette==1.11.2`, `pyjwt==2.15.0`, `anyio==4.14.2`, and `certifi==2026.10.19`. Run `uv sync --locked --all-extras`, then `make check` from the repository root. Commit the lockfile once it exits 0.

## Tests

No tests are added or changed. The existing suite covers claim and signature checks (`tests/test_auth.py`), CORS and error responses (`tests/test_error_handling.py`), request IDs (`tests/test_observability.py`), rate limiting (`tests/test_rate_limit.py`), and document upload (`tests/test_document_routes.py`).

It does not cover app startup or the fetch of the signing keys, which `tests/test_auth.py` replaces with a mock. The experiments and the image check below cover those.

## Verification

Before the push:

- `make check` exits 0, with 379 retriever tests passed, the same count as on `origin/main`.
- `make verify` exits 0 (ADR 0039; needs Docker).
- `git diff origin/main -- services/retriever/uv.lock` changes the version of exactly the five named packages, plus the lockfile's own `revision` line.
- `app.openapi()` equals the parsed `services/retriever/openapi.json`.
- The image built with `docker build -f services/retriever/Dockerfile .` from the repository root starts against a local pgvector database, logs `retriever.startup` and `retriever.document_service_configured`, reports `healthy` on `/health`, and stops cleanly. The same image accepts a 15 MB upload as its non-root user.

On the pull request: every check is green, including the `container-build` job, which builds the image.

After the merge, once the Worker logs show the new container's startup lines:

- The deploy job succeeded and `/health` reports `healthy`.
- The operator signs in to the portal and asks the chat one question. A failure here looks like a 401 on signed-in requests while `/health` stays healthy; the app logs no reason for it.

Rollback: if any check after the merge fails, the operator re-runs only the `deploy-retriever` job of Actions run 49165445302, the last retriever deploy, which took under three minutes. The operator then merges a revert of the pull request so `main` matches. Both restore the previous lockfile and rebuild the image on current base images. No migration is involved.

## Experiments

Run in a scratch copy on Python 3.13, the image's version. The comparisons ran once with the current lockfile and once with the new one.

- Only the five packages change: supported. Evidence: `uv lock` reported five updates, with nothing added or removed. Plan change: none.
- The suite passes unchanged: supported. Evidence: 379 passed at 89.49% coverage, and mypy clean, on both lockfiles. Plan change: none.
- API responses stay the same: supported. Evidence: 18 in-process requests (health, routing errors, CORS preflight, missing and invalid tokens, uploads up to 15 MB, handler failure, malformed bodies) returned the same status and body on both. The only header that differs is `Vary` on the two preflight responses, which lists more request headers. Plan change: recorded in the spec.
- The app starts and stops on the new versions: supported. Evidence: under uvicorn it logged both startup lines, answered `/health`, returned 401 for a missing and an invalid token, and shut down cleanly. No database was attached. Plan change: the image check adds one.
- Token validation stays the same: supported. Evidence: ES256 and RS256 tokens were accepted, and expired, wrong-audience, wrong-key, and HS256 tokens were rejected, on both. The new version also read the portal's published signing keys, which are served without a redirect. Plan change: the behavior changes are recorded in the spec.
- Outgoing TLS works with the new certificate bundle: supported. Evidence: `httpx` connected to the LLM gateway host and the model download host. Plan change: none.

## Architect review

- Important: nothing ran the app's startup on the new versions -> amended: run under uvicorn, and an image check added.
- Important: the preview deploy does not build the image -> amended to cite the `container-build` job.
- Important: the suite mocks the signing-key fetch -> amended: stated under Tests, and tested against the published keys. A full local sign-in pass is not added, because startup, key fetch, uploads, and TLS are each checked.
- Important: the production `SUPABASE_URL` was checked only after the merge -> not amended, because a stored secret cannot be read back. The spec records the risk, and the sign-in check and rollback cover it.
- Important: no rollback -> amended.
- Important: `make verify` was made conditional, against ADR 0039 -> amended.
- Nit: opening the chat does not reach the model call -> amended: the operator asks one question.
- Nit: `/health` cannot show which revision answered -> amended: wait for the new startup lines.
- Nit: the spec left out the order of key lookups -> not amended: a key already cached is returned directly.
- Nit: the evidence did not say the requests ran in-process -> amended.
