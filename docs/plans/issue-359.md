---
title: Generate every retriever answer fresh by default
issue: 359
date: 2026-12-25
---

# Generate every retriever answer fresh by default

## Context

Implements `docs/specs/issue-359.md`: the answer cache is off by default, and when it is on it applies only to a question asked with no conversation history.

## Files

- `services/retriever/src/retriever/config.py`
- `services/retriever/src/retriever/modules/rag/service.py`
- `services/retriever/tests/test_config.py`
- `services/retriever/tests/test_rag_service.py`
- `services/retriever/tests/test_ask_conversations.py`
- `services/retriever/.env.example`
- `services/retriever/README.md`
- `services/retriever/CLAUDE.md`
- `services/retriever/docs/architecture.md`
- `services/retriever/docs/guides/adding-documents.md`
- `docs/intents/issue-359.md`
- `docs/specs/issue-359.md`
- `docs/plans/issue-359.md`
- `docs/decisions/0013_semantic-caching.md`
- `docs/decisions/0040_retriever-cache-off-by-default.md`
- `docs/decisions/README.md`

## Work order

1. Add the tests listed under Tests, and commit them first. The ones for new behavior pass after step 2.
2. Set `cache_enabled` to false in `config.py`. In `RAGService.ask`, take the cache as absent when the caller passes conversation history, before screening, and use that for both the lookup and the write. Update the pipeline docstring and the comment at step 5b. Say that the cache is off by default in `.env.example`, `README.md`, `CLAUDE.md`, and `docs/architecture.md`, and correct the cache step in `docs/guides/adding-documents.md`. Run `make check`, and commit once it exits 0.

## Tests

- `test_config.py`: `cache_enabled` is false with no environment file and `CACHE_ENABLED` unset (new), and true with `CACHE_ENABLED=true` (holds before and after).
- `test_rag_service.py`, in `TestAskWithCache`: with a matching entry in the cache, a question with history gets the generated answer, and the cache is neither read nor written. The same holds when screening drops every turn. The confidence stand-in scores high, so an answer would otherwise be stored.
- `test_ask_conversations.py` (new): the ask route with the real `RAGService`, an in-memory message store and cache, and a model stand-in whose answer names the conversation it was given. Two chunks at 0.9 keep the confidence high, and the in-memory cache matches every question.
  - Default settings: the cache comes from `get_semantic_cache` with the default `Settings`, two callers ask the same question, and both answers are generated.
  - Cache on: two conversations ask the same follow-up question, and each answer is generated from the conversation it was asked in.
  - Cache on: a second caller with no history is answered from the cache.
- Existing tests do not change. They cover a cache hit, a miss followed by a write, and a low-confidence answer that is not written.

## Verification

Before the push:

- The tests for new behavior fail at step 1, and all tests pass at step 2.
- `make check` exits 0.
- `make verify` exits 0 (ADR 0039; needs Docker).
- The service runs against a local pgvector database with signed test tokens and a model stand-in, three times: with the default settings; with `HYBRID_RETRIEVAL_ENABLED=false`, where `semantic_cache` gains no rows; and with `CACHE_ENABLED=true` added to that. It answers as requirements 2, 3, and 4 say.
- `git diff --name-only origin/main...HEAD` lists only the paths under Files.

On the pull request: every check is green, including `container-build`, which builds the image.

After the merge, once the Worker logs show the new container's startup lines:

- The deploy job succeeded and `/health` reports `healthy`.

Rollback: the operator re-runs the `deploy-retriever` job of the last successful retriever deploy, then merges a revert of the pull request so `main` matches. No migration is involved.

## Experiments

No experiment warranted: the setting, the wiring, and the pipeline are all in this repository, and the new tests settle their effect.

## Architect review

- Important: the default-settings test must build the cache from the settings and use high scores -> amended: Tests says how.
- Important: one caller asking twice has history the second time -> amended: a second caller asks.
- Important: the cache stores nothing with hybrid retrieval on, and no document says so -> amended: ADR 0040, the spec, and `.env.example` say it.
- Important: a local run with only the default settings does not show the new default at work -> amended: a run with hybrid retrieval off.
- Nit: a stored boolean does not narrow types under strict mypy -> amended: the cache itself is taken as absent.
- Nit: the comment at step 5b goes stale -> amended.
- Nit: `adding-documents.md` names a route that does not exist -> amended: added to Files.
- Nit: the `CACHE_ENABLED=true` test holds before and after -> amended.
- Nit: "not written" proves nothing at low confidence -> amended: the stand-ins score high. The in-memory cache matches every question on purpose, so the embedding stand-in stays constant.
- Nit: "has no effect" is not exact -> amended: no answer is added.
- Nit: ADR 0040 left out ADR 0013's other rules -> amended.
