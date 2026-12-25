---
title: Update petdata dependencies
issue: 355
date: 2026-12-25
---

# Update petdata dependencies

## Requirements

1. `services/petdata/uv.lock` locks the sixteen packages in issue #355 at their targets.
2. Three more development packages change because `virtualenv` 21 needs them: `distlib` 0.4.5, `packaging` 26.4, and `python-discovery` 1.9.16, which is new. No other package changes.
3. The image installs the same 38 third-party packages as before. Nine change version, and none is added or removed.
4. `services/petdata/pyproject.toml`, application code, migrations, and tests do not change.
5. Petdata's OpenAPI description still equals the committed `services/petdata/openapi.json`, so the portal's generated types do not change.

## Design

A lockfile-only change, made with `uv lock --upgrade-package`. The version ranges in `pyproject.toml` already allow the targets, and the image installs with `uv sync --frozen --no-dev`, so the lockfile alone decides what is deployed. FastAPI stays at 0.135.3, which sets no upper limit on Starlette. Starlette and PyJWT move to the versions retriever already runs.

Behaviors that change include:

- PyJWT no longer follows a redirect when it fetches the signing keys, so the configured address must serve them directly.
- PyJWT waits up to 30 seconds after a key fetch before it fetches again for a key it does not know, so a newly rotated signing key can take that long to be accepted.
- PyJWT accepts only strict base64url in all three parts of a token, so `=` padding, which the JWT format does not allow, is refused.
- Every response except an unhandled error carries `Vary: Origin`, including one to a request with no `Origin` header, and preflight responses list more request headers in `Vary`.

## Decisions applied

- ADR 0024: dependencies stay managed by uv through one lockfile per service.
- ADR 0025: petdata stays on Postgres through SQLAlchemy and Alembic; no migration is added.
- ADR 0029: a merge to `main` builds and deploys the petdata container.
- ADR 0039: this change runs through intent, spec, and plan.

## Flagged concerns

None.

## Acceptance tests

- Requirements 1 and 2: `git diff origin/main -- services/petdata/uv.lock` changes only the named packages, plus the lockfile's own `revision` line.
- Requirement 3: `uv export --frozen --no-dev` lists the same package names before and after.
- Requirement 4: `git diff --stat origin/main` lists only the lockfile and this issue's intent, spec, and plan.
- Requirement 5: `app.openapi()` equals the parsed `services/petdata/openapi.json`.
- All: `make verify` exits 0.
