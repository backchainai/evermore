---
title: Validate uploads earlier in retriever
issue: 352
date: 2026-12-25
---

# Validate uploads earlier in retriever

## Context

Implements `docs/specs/issue-352.md`: upload checks run in the order access, size, content, and request bodies have a size limit by path.

## Files

- `services/retriever/tests/test_request_limits.py` (new)
- `services/retriever/src/retriever/infrastructure/request_limits.py` (new)
- `services/retriever/src/retriever/main.py`
- `services/retriever/src/retriever/modules/documents/routes.py`
- `services/retriever/CLAUDE.md`: the file upload note and the source tree
- `services/retriever/openapi.json` (generated)
- `apps/stacker/src/lib/modules/retriever/api/types.generated.ts` (generated)
- `docs/intents/issue-352.md`, `docs/specs/issue-352.md`, `docs/plans/issue-352.md`

## Work order

1. Add `test_request_limits.py` and commit it as the failing test.
2. Add `RequestSizeLimitMiddleware` and register it first in `create_app`. Move the form read into a dependency of the upload route, and describe the form with `openapi_extra`. Update the file upload note in `services/retriever/CLAUDE.md`. Regenerate `openapi.json` with `scripts/export_openapi.py` and the portal's types with `npm run gen:types`. Commit once `make check` exits 0.

## Tests

New tests call the app as an ASGI callable, because they measure how much of a body the app reads before it answers. They cover requirements 1 to 6 in the spec, including a file of exactly 20 MB, a body at the limit and one byte over it, a question of 2,000 four-byte characters, a cancelled upload, and a request whose route never reads its body.

No existing test changes. `test_upload_document_file_read_error` calls the route function directly with a `file` argument, which still works.

## Verification

Before the push:

- `make check` exits 0, with 406 retriever tests passed: the 379 on `origin/main` and 27 new.
- `make verify` exits 0.
- The built image runs over HTTP against a pgvector database, a local signing-key server, and the LLM stub in `tools/llm-stub`. With a signed admin token it indexes a small document, lists it, and deletes it, and it reads a 19 MB file. It answers `401` to an upload without a token and `413` to one over the limit.

After the merge:

- Both deploy jobs succeed, and `/health` reports `healthy`.
- A refused upload gets a readable answer with CORS headers.
- A real document uploads and deletes in the portal.

Rollback: the operator re-runs only the `deploy-retriever` job of Actions run 51713803509, the last retriever deploy, which took about three minutes. The operator then merges a revert of the pull request so `main` matches. No migration is involved, and the portal's change is to types only.

## Experiments

Run in a scratch copy of `origin/main` on Python 3.13, the image's version.

- The new tests cover the change: supported. Evidence: run without it and with it, they went from red to green. Plan change: none.
- Existing behavior holds: supported. Evidence: the 379 existing tests pass, and 18 in-process responses (health, routing errors, CORS preflight, tokens, uploads up to 15 MB, handler failure, malformed bodies, questions) are identical. Plan change: none.
- Starlette's own limit middleware fits: not supported. Evidence: an upload over the limit got a `413` before the access answer, and a `DELETE` with a large body was answered `413` after it ran. Plan change: a middleware that limits only the read.
- A client gets a readable answer when the app refuses an upload early: supported. Evidence: Node's `fetch` got the expected status for 25 of 25 uploads directly and 25 of 25 through Cloudflare's local Worker runtime. Plan change: the Worker's log line is noted in the spec.
- The full local Worker and container setup (`npm run dev` in `services/retriever/worker`) can test the same thing: not supported. Evidence: the container started, but no request through it completed, including plain reads. Plan change: a check after the merge.

## Architect review

- Important: Starlette's middleware answered size before access -> amended: the limit wraps only the read, with tests.
- Important: a cancelled upload became a `500` -> amended: it is a `400`, with a test.
- Important: a successful upload after the merge does not test an early answer -> amended: a refused upload is checked too.
- Important: a real upload was tested only after the merge -> amended: the image check covers one before the push.
- Important: nothing sent an accepted upload over HTTP with a real token -> amended: the image check does. The live integration suite is not used, because it signs users up, which `apps/stacker/supabase/config.toml` turns off.
- Nit: the rollback waited for a revert to merge -> amended: re-run the last deploy first.
- Nit: no test checked the request ID on a `413` -> amended.
- Nit: the intent's `413` criterion ignored the form's own size -> amended.
- Nit: the upload path was written twice -> amended: one constant beside the router.
- Nit: the test counts would change -> amended.
