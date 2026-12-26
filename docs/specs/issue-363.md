---
title: Tidy migration and logging setup
issue: 363
date: 2026-12-26
---

# Tidy migration and logging setup

## Requirements

1. Both `alembic/env.py` files build the engine directly from the service's database URL.
2. A migration connects with the decoded form of a URL-encoded password.
3. A database URL that cannot be parsed, or that contains more than one `@`, stops the migration with the message "The database URL is not valid."
4. Petdata logs an error with the plain Python traceback, whichever packages are installed.
5. Petdata's other log lines keep their current format.
6. The retriever and petdata deploy jobs install and run without development packages.

## Design

**Migrations.** `_async_db_url()` in each `env.py` returns a parsed SQLAlchemy `URL` in place of a string, and raises Alembic's `CommandError` when parsing fails. The offline path passes that `URL` to `context.configure`, which accepts one. The online path passes it to `create_async_engine` with the same `NullPool`. The `alembic.ini` files hold no other `sqlalchemy.*` option, so the engine is otherwise the same.

**Petdata logging.** `petdata/main.py` sets the exception formatter of structlog's active console renderer to `structlog.dev.plain_traceback`. The rest of the default configuration stays. The setter arrived in structlog 25.5.0, the version already locked, so the minimum in `pyproject.toml` rises to match.

**Deploy jobs.** Retriever keeps its development packages in uv's `dev` dependency group, which uv installs by default, so its job uses `uv sync --no-dev` and `uv run --no-dev`. Petdata keeps them in an optional extra, so its job uses plain `uv sync`.

## Decisions applied

- ADR 0024: Alembic with async SQLAlchemy, and structlog, stay as they are. Petdata's move to JSON logs is separate conformance work.
- ADR 0029: the gated migration still runs before each production cutover.
- ADR 0039: this change runs through intent, spec, and plan.

## Flagged concerns

- A change to `deploy.yml` matches the path filter of all three services, so the merge also redeploys the portal. The operator accepted this.

## Acceptance tests

- Requirements 1 and 2: a new test in each service runs an upgrade with a URL-encoded password and checks the password the driver receives.
- Requirement 3: a new test in each service runs an upgrade with a URL whose port is not a number, one with an unencoded `@` in the password, and a string that is not a URL, and checks the message.
- Requirement 4: a new petdata test makes the health check fail and checks the logged traceback. Development installs include rich, so the test covers the case that differs today. A run in an environment without it covers the other.
- Requirement 5: a startup line is identical before and after the change, apart from the timestamp.
- Requirement 6: each migration step runs in an environment synced as the deploy job syncs it.
- All: `make check` and `make verify` exit 0.
