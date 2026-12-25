---
title: Shorten error details in service logs
issue: 354
date: 2026-12-25
---

# Shorten error details in service logs

## Problem

When retriever or grader logs an error, the entry's traceback is longer than it needs to be. The lines that matter, which error happened and where, are slow to find.

## Outcome

An error entry in either service is compact: the error's type and message, and a traceback that gives the file, line, and function of each step.

## Constraints

- Change the logging setup in retriever and grader, and nothing else (operator).
- Keep the traceback (operator).
- Add no dependency (operator).
- Never weaken or remove a test (operator).
- A merge to `main` deploys retriever, so the change is checked before it merges (`.github/workflows/deploy.yml`).

## Open questions

None.

## Acceptance criteria

- An error entry is still one line of JSON with the error's type, message, and traceback.
- Retriever and grader log tracebacks in the same compact form.
- Existing retriever and grader tests pass unchanged.
- `make check` exits 0.
- After the merge, the retriever deploy succeeds and its health check responds.
