---
title: Shorten error details in service logs
issue: 354
date: 2026-12-25
---

# Shorten error details in service logs

## Context

Implements `docs/specs/issue-354.md`: retriever and grader log an error with a compact traceback.

## Files

- `services/retriever/src/retriever/infrastructure/observability/logging.py`
- `services/retriever/tests/test_observability.py`
- `services/grader/src/grader/observability/logging.py`
- `services/grader/tests/test_logging.py`
- `docs/intents/issue-354.md`
- `docs/specs/issue-354.md`
- `docs/plans/issue-354.md`

## Work order

1. Add one test per service for the shape of an error entry. Each fails on the current configuration, on the frame fields. Commit the tests.
2. In both `logging.py` files, replace `structlog.processors.dict_tracebacks` with `structlog.processors.ExceptionRenderer(structlog.tracebacks.ExceptionDictTransformer(show_locals=False))`. Run `make check`, and commit once it exits 0.

## Tests

- `test_configure_logging_production_mode_logs_compact_traceback` in retriever and `test_configure_logging_logs_compact_traceback` in grader log an error raised from another one. They check that the entry is one line of JSON with both errors' type and message, that the last frame names the function that raised, and that every frame holds only the file, line, and function.
- Existing tests do not change. They cover ordinary events in both services and debug mode in retriever. Grader's debug branch has no test, and this change does not touch it.

## Verification

Before the push:

- The new tests fail at step 1 and pass at step 2.
- `make check` exits 0.
- `make verify` exits 0 (ADR 0039; needs Docker).
- `git diff --name-only origin/main...HEAD` lists only the paths under Files.

On the pull request: every check is green, including `container-build`, which builds the image.

After the merge, once the Worker logs show the new container's startup lines:

- The deploy job succeeded and `/health` reports `healthy`.

Rollback: the operator re-runs only the `deploy-retriever` job of Actions run 51816291998, the last retriever deploy, then merges a revert of the pull request so `main` matches. No migration is involved. If the service is healthy and only the log format is wrong, a follow-up fix is better than a rollback.

## Experiments

No experiment warranted: structlog documents the option, and the new tests settle its effect in both locked versions (25.5.0 in retriever, 26.1.0 in grader).

## Architect review

- Important: the existing tests do not cover grader's debug mode -> amended, here and in the spec.
- Nit: a revert alone waits for a second pull request -> amended: re-run the last deploy job first.
- Nit: no check is named between the push and the merge -> amended.
- Nit: a test with one error does not show the whole chain -> amended: each test raises one error from another.
- Nit: `git diff --stat` shortens long paths -> amended.
