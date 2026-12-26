---
title: Tidy migration and logging setup
issue: 363
date: 2026-12-26
---

# Tidy migration and logging setup

## Context

Implements `docs/specs/issue-363.md`: migrations build their engine directly from the database URL, petdata logs errors in one traceback format, and the deploy jobs install only the packages they use.

## Files

- `services/retriever/alembic/env.py`
- `services/retriever/tests/test_migration_env.py`
- `services/petdata/alembic/env.py`
- `services/petdata/tests/test_migration_env.py`
- `services/petdata/src/petdata/main.py`
- `services/petdata/tests/unit/test_logging.py`
- `services/petdata/pyproject.toml`
- `services/petdata/uv.lock`
- `.github/workflows/deploy.yml`
- `services/retriever/docs/guides/deployment.md`
- `docs/intents/issue-363.md`
- `docs/specs/issue-363.md`
- `docs/plans/issue-363.md`

## Work order

1. Add the three test files. Every new test fails on the current code. Commit the tests.
2. Change the service code, then commit once `make check` exits 0.
   - In both `env.py` files, `_async_db_url()` returns `make_url(...)`. On `ArgumentError`, `ValueError`, or a second `@` in the URL it raises Alembic's `CommandError("The database URL is not valid.")` `from None`. `run_async_migrations()` passes the result to `create_async_engine(..., poolclass=pool.NullPool)`.
   - In `petdata/main.py`, at module level, set `structlog.dev.ConsoleRenderer.get_active().exception_formatter = structlog.dev.plain_traceback`.
   - Raise petdata's structlog minimum to 25.5.0 and run `uv lock`. No locked version changes.
3. In `deploy.yml`, the retriever job runs `uv sync --no-dev` and `uv run --no-dev alembic upgrade head`, and the petdata job runs `uv sync`. Update the retriever deployment guide to match. Commit once `make check` exits 0.

## Tests

- `test_migration_env.py`, in each service, starts `alembic upgrade head` in process. The tests are plain functions, because `env.py` calls `asyncio.run`. Both build the Alembic `Config` without an ini file, so `fileConfig` does not change logging for the rest of the suite. The retriever tests also replace `load_dotenv`, so a developer's `.env` does not reach other tests.
  - One test uses a URL-encoded password. A stand-in for `asyncpg.connect` records its arguments and raises a test-only error, so the upgrade stops there and needs no database. The test checks that the driver received the decoded password.
  - One test, over a URL whose port is not a number, one with an unencoded `@` in the password, and a string that is not a URL, checks the message.
- `test_logging.py` patches `petdata.main._get_factory` to raise, calls the health check, and reads the entry with `capsys`. The entry ends in the plain Python traceback.
- Existing tests do not change. `test_alembic.py` covers a real upgrade and downgrade in `make verify`.

## Verification

Before the push:

- The new tests fail at step 1 and pass at step 2.
- `make check` exits 0.
- `make verify` exits 0 (needs Docker).
- Against a local Postgres, each service's `alembic upgrade head` succeeds for a user whose password needs URL encoding.
- `alembic upgrade head --sql` prints the same SQL before and after, in each service.
- In a separate environment (`UV_PROJECT_ENVIRONMENT`) synced as each deploy job syncs it, pytest is absent and `alembic upgrade head` runs.
- In a petdata environment without the `dev` extra, a failed health check is still logged with a plain traceback.
- A petdata startup line is the same before and after, apart from the timestamp.
- The `uv.lock` diff shows only petdata's structlog specifier.
- `git diff --name-only origin/main...HEAD` lists only the paths under Files.

On the pull request: every check is green, including `container-build`.

After the merge:

- The retriever, petdata, and portal deploy jobs succeed, each migration step included.
- Once the Worker logs show the new containers' startup lines, both `/health` endpoints report `healthy`.
- The portal loads.

Rollback: for each service, the operator re-runs that service's deploy job from the last run on `main` before this merge in which it succeeded (retriever 51858499792, portal 51858463413, petdata 51828680477; refresh these just before the merge), then merges a revert. The change adds no migration, so the databases need nothing.

## Experiments

No experiment warranted: the new tests and the verification runs settle every assumption.

## Architect review

- Important: re-running one deploy run restores only the services that run deployed -> amended: the rollback names a run per service.
- Important: the retriever deployment guide describes the deploy job's install command -> amended: added to Files and step 3.
- Important: petdata's mutation run selects all of `tests/unit/` and has no `alembic/` folder -> amended: the migration test sits in `tests/`.
- Nit: the migration tests must be plain functions and stop at the connect call -> amended.
- Nit: a non-numeric port covers one of two parse errors -> amended: the test covers both.
- Nit: nothing runs the offline path -> amended: its SQL is compared before and after.
- Nit: the plan does not say how the logging test captures output -> amended.
- Nit: a startup line cannot be byte-identical, since it carries a timestamp -> amended, here and in the spec.
- Nit: the deploy-style syncs would change the working environment -> amended: they use a separate one.
- Nit: the check after the merge does not say how to see the new containers, and skips the portal -> amended.
- Nit: nothing checks that no locked version changes -> amended.
- Nit: the retriever `env.py` could reuse `_async_url` from `models/base.py` -> not amended, because the smaller diff is enough here.
