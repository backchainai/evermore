---
title: Generate every retriever answer fresh by default
issue: 359
date: 2026-12-25
---

# Generate every retriever answer fresh by default

## Problem

The retriever's answer cache is switched on in the configuration, but with the default retrieval settings no answer is added to it. This change aligns the default with that, and defines how the cache applies to conversations.

## Outcome

The cache is off by default, and every question gets a newly generated answer. Anyone who switches the cache on gets one clear rule for conversations.

## Constraints

- Switch the cache off by default, and keep the setting that switches it on (operator).
- With the cache on, a question that continues a conversation neither reads nor writes the cache (operator).
- With the cache on, a question with no earlier messages behaves as it does today (operator).
- Add no dependency and no migration (operator).
- Never weaken or remove a test (operator).
- A change to a settled decision arrives with a decision that supersedes it (`REVIEW.md`).
- A merge to `main` deploys retriever, so the change is checked before it merges (`.github/workflows/deploy.yml`).

## Open questions

None.

## Acceptance criteria

- The cache is off by default, and one setting switches it on.
- With the default settings, every question gets a newly generated answer.
- With the cache on, a question that continues a conversation gets a newly generated answer.
- With the cache on, a question with no earlier messages uses the cache as it does today.
- `make check` exits 0.
- After the merge, the retriever deploy succeeds and its health check responds.
