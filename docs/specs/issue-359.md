---
title: Generate every retriever answer fresh by default
issue: 359
date: 2026-12-25
---

# Generate every retriever answer fresh by default

## Requirements

1. `cache_enabled` is false when nothing sets it, and `CACHE_ENABLED=true` switches the cache on.
2. With the default settings, `POST /api/v1/ask` generates the answer to every question, and writes nothing to the cache.
3. With the cache on, a question asked with conversation history neither reads nor writes the cache.
4. With the cache on, a question asked without conversation history reads and writes the cache as it does today.
5. The service's documents that describe the cache say that it is off by default and match the code.

## Design

`Settings.cache_enabled` in `config.py` changes its default to false. `get_semantic_cache` already returns no cache when the setting is off, so the wiring does not change.

`RAGService.ask` decides once, before the lookup, whether the cache applies to the question: there is a cache, a tenant, and no conversation history. The lookup and the write both use that decision. It is made from the history the caller passes in, before the turns are screened, so a turn that screening drops does not change it.

With hybrid retrieval on, answers do not reach the confidence level that the cache asks for, so it stores nothing. Trying the cache out therefore takes `HYBRID_RETRIEVAL_ENABLED=false` as well. Confidence scoring is out of scope; ADR 0040 and `.env.example` say this.

The `semantic_cache` table, its rows, and the similarity threshold do not change. The API contract does not change.

## Decisions applied

- ADR 0013: superseded by ADR 0040, which this change adds. The similarity match stays; the default and the conversation rule are new.
- ADR 0016: hybrid retrieval stays on, unchanged.
- ADR 0017: conversation history is loaded and passed to the model as before.
- ADR 0029: a merge to `main` builds and deploys the retriever container. The Worker does not forward `CACHE_ENABLED`, so the deployed service uses the default.
- ADR 0039: this change runs through intent, spec, and plan.

## Flagged concerns

None.

## Acceptance tests

- Requirement 1: a settings test checks the default, and that the environment variable switches the cache on.
- Requirement 2: a route test builds the cache from the default settings, asks the same question as two callers with high-scoring chunks, and checks that both answers are generated.
- Requirement 3: a service test gives the cache a matching entry and checks that a question with history does not read it or add one, including when screening drops every turn. A route test checks the answers of two conversations that ask the same question.
- Requirement 4: the existing cache tests pass unchanged, and a route test checks that a second caller with no history is answered from the cache.
- Requirement 5: read the service's `README.md`, `CLAUDE.md`, `docs/architecture.md`, `docs/guides/adding-documents.md`, and `.env.example`.
- All: `make check` exits 0.
