---
title: Update petdata dependencies
issue: 355
date: 2026-12-25
---

# Update petdata dependencies

## Context

Implements `docs/specs/issue-355.md`: petdata's lockfile moves sixteen packages to their targets, with the three that `virtualenv` needs, and nothing else changes.

## Files

- `services/petdata/uv.lock`
- `docs/intents/issue-355.md`
- `docs/specs/issue-355.md`
- `docs/plans/issue-355.md`

## Work order

1. In `services/petdata`, run `uv lock` with `--upgrade-package` for `starlette==1.11.2`, `pyjwt==2.15.0`, `cryptography==50.0.0`, `anyio==4.14.2`, `certifi==2026.10.18`, `idna==3.15`, `mako==1.4.2`, `pydantic-settings==2.14.2`, `python-dotenv==1.2.2`, `gitpython==3.2.1`, `filelock==4.4.2`, `virtualenv==21.16.0`, `urllib3==2.8.1`, `requests==2.33.0`, `pygments==2.20.0`, `pytest==9.0.3`, `distlib==0.4.5`, `packaging==26.4`, and `python-discovery==1.9.16`. Run `uv sync --locked --all-extras`, then `make check` from the repository root. Commit the lockfile once it exits 0.

## Tests

No tests are added or changed. The existing suite covers sign-in and subscription checks, the animal routes, the database repository, and the migrations. It replaces the signing-key fetch with a mock, so the image check below covers that.

## Verification

Before the push:

- `make check` exits 0, with 205 petdata tests passed, the same count as on `origin/main`.
- `make verify` exits 0, with 221 petdata tests passed including the integration tests.
- `git diff origin/main -- services/petdata/uv.lock` changes only the named packages, plus the lockfile's own `revision` line, and `git diff --stat origin/main` lists only the four files above.
- `uv export --frozen --no-dev` lists the same 38 third-party package names as on `origin/main`.
- The image built with `docker build -f services/petdata/Dockerfile .` from the repository root starts against a Postgres database over TLS, reports `healthy` on `/health`, and stops cleanly. With signed test tokens it lists animals for a subscriber, and answers `401` and `403` where it should.

On the pull request: every check is green, including the `container-build` job.

After the merge:

- The deploy job succeeded.
- A `/health` request with no `Origin` header gets `Vary: Origin` in its response. Only the new version sends it, so it shows that the new container has replaced the old one, which can take a few minutes.
- From that container, `/health` reports `healthy` with the database connected, and `/api/v1/animals` without a token answers `401`.

Rollback: if any check after the merge fails, the operator re-runs only the `deploy-petdata` job of Actions run 51705318308, the last petdata deploy, which took about one minute. The operator then merges a revert of the pull request so `main` matches. Both restore the previous lockfile and rebuild the image on current base images. No migration is involved.

## Experiments

Run in a scratch copy of `origin/main` on Python 3.14, the image's version, once with the current lockfile and once with the new one.

- Only the expected packages change: supported. Evidence: `uv lock` reported eighteen updates and one addition. Plan change: `distlib`, `packaging`, and `python-discovery` are named in the spec.
- The image's set of packages stays the same: supported. Evidence: 38 third-party names on both, nine at new versions. Plan change: none.
- The suite passes unchanged: supported. Evidence: 205 passed on both, 221 with a database on the new one, and mypy and ruff clean. Plan change: none.
- API responses stay the same: supported. Evidence: in-process requests (health, routing errors, CORS preflight, missing and invalid tokens, subscriber and non-subscriber requests, a bad query value, a handler failure) returned the same status and body on both. Only `Vary` differs. Plan change: recorded in the spec.
- The built image works with real tokens and a database: supported. Evidence: a subscriber listed and read an animal, other callers got `401` or `403`, and the container stopped with exit code 0. Plan change: none.

## Architect review

- Important: the sign-in check after the merge could not be run as written -> amended: the check uses `/health` and a request without a token, and the image check covers signed-in requests before the push.
- Important: nothing showed that the new container was the one answering -> amended: wait for the `Vary` header that only the new version sends.
- Important: the rollback had no trigger -> amended, with the note about base images.
- Nit: the exact versions were not in the work order -> amended.
- Nit: the lockfile and file-list checks were missing from Verification -> amended.
- Nit: the spec's list of behavior changes was incomplete -> amended for token encoding and `Vary`.
- Nit: ADR 0029 was missing from the spec -> amended.
