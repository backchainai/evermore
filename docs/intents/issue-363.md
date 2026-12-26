---
title: Tidy migration and logging setup
issue: 363
date: 2026-12-26
---

# Tidy migration and logging setup

## Problem

Three pieces of setup in retriever and petdata do more than they need to:

- Each `alembic/env.py` writes the database URL into the Alembic config, then reads it back to build the engine.
- Petdata uses structlog's default console output. Its traceback format depends on which packages are installed, so development and production differ.
- The retriever and petdata deploy jobs install test and lint tools that no step in them uses.

## Outcome

Migrations build their engine directly from the service's database URL. Petdata logs errors in one traceback format everywhere. The deploy jobs install only the packages their steps use.

## Constraints

- Build the engine from the URL itself (operator).
- Make the smallest logging change that gives petdata one format (operator).
- Add no dependency (operator).
- Never weaken or remove a test (operator).
- Every production deploy runs the migration step before the new version takes traffic (ADR 0029).

## Open questions

None.

## Acceptance criteria

- Migrations work with a URL that contains URL-encoded characters.
- A URL that cannot be parsed stops the migration with a short, clear message.
- Petdata logs an error with the plain Python traceback, whichever packages are installed. Other log lines do not change.
- The retriever and petdata deploy jobs install no development packages, and their migration step still runs.
- Existing tests pass unchanged, and `make check` and `make verify` exit 0.
- After the merge, the deploy succeeds and the health checks respond.
