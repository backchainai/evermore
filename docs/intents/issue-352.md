---
title: Validate uploads earlier in retriever
issue: 352
date: 2026-12-25
---

# Validate uploads earlier in retriever

## Problem

Retriever checks a document upload in several places, and the size check sits last, in the document service. An upload that will be refused should be refused at the first check that applies, with a status code that says why.

## Outcome

Upload checks run in one order: access, then size, then content. An upload over the limit gets a `413` response. Admins upload the same files as before.

## Constraints

- The limits people see stay the same: 20 MB for documents and images, 1 MB for text files (`services/retriever/src/retriever/modules/rag/loader.py`).
- Existing tests stay as they are and pass (operator).
- No new dependency (operator).
- Application code uses no Cloudflare feature (ADR 0029).
- A merge to `main` deploys retriever, and the portal when a file under `apps/stacker` changes (`.github/workflows/deploy.yml`).

## Open questions

None.

## Acceptance criteria

- An admin can upload a file of exactly 20 MB.
- An upload over the request limit, 20 MB plus room for the form itself, gets a `413` response that carries CORS headers.
- The longest allowed question still works.
- Existing retriever tests pass unchanged.
- `make check` and `make verify` exit 0.
- After the merge, both deploys succeed and a document upload works.
