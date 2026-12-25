---
title: Shorten error details in service logs
issue: 354
date: 2026-12-25
---

# Shorten error details in service logs

## Requirements

1. Outside debug mode, an error entry is one line of JSON whose `exception` field gives the error's type, message, and traceback.
2. Each traceback frame holds the file, line, and function, and nothing else.
3. Retriever and grader meet requirements 1 and 2 with the same structlog configuration.
4. Other log events, log levels, and debug mode's console output do not change.

## Design

`configure_logging` in each service builds the list of structlog processors. Outside debug mode, both lists use structlog's ready-made `dict_tracebacks`. Each now builds the same processor itself, `ExceptionRenderer` with an `ExceptionDictTransformer`, and sets `show_locals=False` for the compact form.

The entry keeps its shape: `exception` is still a list with one object per error in the chain, under the same field names.

## Decisions applied

- ADR 0024: both services keep structlog JSON logging.
- ADR 0029: a merge to `main` builds and deploys the retriever container.
- ADR 0039: this change runs through intent, spec, and plan.

## Flagged concerns

None.

## Acceptance tests

- Requirements 1 and 2: a new test in each service logs an error raised from another one and checks both errors' type and message, the last function name, and the fields of every frame.
- Requirement 3: `git diff origin/main` shows the same processor in both services.
- Requirement 4: the existing logging tests pass unchanged. They cover ordinary events in both services and debug mode in retriever. The diff leaves grader's debug branch untouched.
- All: `make check` exits 0.
