---
title: The retriever answer cache is off by default and skips conversations
date: 2026-12-25
status: accepted
related: [13, 16, 17]
---

# The retriever answer cache is off by default and skips conversations

## Context

This supersedes ADR 0013 (`0013_semantic-caching.md`), which decided to cache answers by question similarity and estimated a 40% hit rate. That estimate assumed separate, repeated questions. ADR 0017 (`0017_conversation-history-schema.md`) then gave each user a stored conversation, and the model reads the earlier turns when it answers. Answers now draw on the conversation as well as the question, so the cache suits only questions that stand alone.

With hybrid retrieval on (ADR 0016, `0016_hybrid-retrieval.md`), which is the default, answers do not reach the confidence level that the cache asks for, so no answer is added to it. The estimate was never measured in use.

## Decision

The answer cache is off by default, and `CACHE_ENABLED=true` switches it on.

When it is on, it applies only to a question asked with no conversation history. A question with history neither reads nor writes the cache. The rest of the cache stays as built: the similarity match and its threshold, storing only answers with high or medium confidence, and clearing the cache when a document is deleted. Adding a document does not clear it. The 24-hour expiry in ADR 0013 was not built and is not adopted here, so a stored answer stays until a document is deleted.

## Consequences

Every question costs one embedding, one retrieval, and one generated answer. The default settings already cost that, so speed and spending do not change.

Because a stored conversation lasts until its owner clears it, the cache can serve only the first question of a conversation when it is on. A cache that also helps later questions needs a new design, such as rewriting each question to stand alone before the lookup.

While the cache is off, the service does not read or write the `semantic_cache` table. Switching the cache on starts with emptying the table, because deleting a document clears it only while the cache is on, then measuring the hit rate and deciding which questions should share an answer. It also takes semantic-only retrieval (`HYBRID_RETRIEVAL_ENABLED=false`) until hybrid scores and the confidence levels line up. The deployed Worker does not forward `CACHE_ENABLED`, so switching it on there takes a code change and a review.
