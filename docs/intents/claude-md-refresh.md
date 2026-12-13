---
title: Bring the module CLAUDE.md files in line with the current stack
date: 2026-12-13
---

# Bring the module CLAUDE.md files in line with the current stack

## Problem

Four module CLAUDE.md files describe the stack as it stood before ADR 0029 (all-Cloudflare hosting) and the daedalus quality gate:

- `apps/stacker/CLAUDE.md` and `services/retriever/CLAUDE.md` say the backends deploy to Cloud Run; `.github/workflows/deploy.yml` deploys with wrangler.
- `services/retriever/CLAUDE.md` keeps its own ADR index that lists superseded records 0002, 0004, 0006, and 0019 as current and omits 0020, 0026, 0027, and 0028. Its mypy gotcha forbids `uv run mypy`, which `make lint` runs successfully.
- `services/petdata/CLAUDE.md` cites a `pre_tool_use_uv.py` hook that does not exist, carries a phase roadmap assigning profile generation to petdata (now BioWriter's job), and its structure tree omits `modules/auth/`, `modules/shelterluv/`, `worker/`, and `docker-compose.yml`.
- `services/grader/CLAUDE.md` lists CI wiring as a follow-up although `ci.yml` has a `grader` job.
- `apps/stacker/CLAUDE.md` omits `npm run test:unit`, which `make test` runs.

These errors mislead Claude Code sessions that work inside those modules.

## Outcome

The stacker, grader, petdata, and retriever CLAUDE.md files make no claim that contradicts the current code, CI workflows, or accepted ADRs. Retriever points to `docs/decisions/README.md` for ADRs rather than keeping its own index. Stacker lists `npm run test:unit`. Nothing else in those files changes.

## Constraints

- Edit only `apps/stacker/CLAUDE.md`, `services/grader/CLAUDE.md`, `services/petdata/CLAUDE.md`, and `services/retriever/CLAUDE.md`, and only for the listed changes (operator).
- Each fact has one owning doc; any other mention is a one-line signpost to it (`docs/CLAUDE.md`, Living docs).
- ADRs are append-only: point to them, never edit them (`docs/CLAUDE.md`, decisions).
- Name no client and no branded SMS tool (root `CLAUDE.md`, Working conventions).
- Each issue reference carries a 3-5 word description (`~/.claude/rules/issue-tracking.md`, Ticket ID Formatting).
- Keep the retriever GCP Cloud Trace exporter gotcha and the Observability line, because the exporter is still in the code (`services/retriever/src/retriever/infrastructure/observability/tracing.py`).
- New text uses no em-dashes (root `CLAUDE.md`, Working conventions).
- `python3 scripts/check-doc-links.py` reports no new broken relative links (`scripts/check-doc-links.py`).

## Open questions

None. Out of scope by operator decision: the ShelterLuv CLAUDE.md claim that ADR 0035 is being amended, and `services/retriever/docs/guides/deployment.md`, which still describes Cloud Run. Retriever's Documentation Index lists `docs/guides/cloudflare-containers.md` so readers find the current guide.

## Acceptance criteria

- `grep -n "Cloud Run"` finds no deploy claim in `apps/stacker/CLAUDE.md` or `services/retriever/CLAUDE.md`, except the deployment.md guide row, which is marked legacy.
- `apps/stacker/CLAUDE.md` Commands lists `npm run test:unit`.
- `services/grader/CLAUDE.md` has no CI-wiring follow-up bullet, and each of #294, #296, and #298 carries a 3-5 word description.
- `services/petdata/CLAUDE.md` has no Phase 1/2/3 sections and no `pre_tool_use_uv.py` reference, and its structure tree lists `modules/auth/`, `modules/shelterluv/`, `worker/`, and `docker-compose.yml`.
- `services/retriever/CLAUDE.md` has no per-ADR tables, points to `docs/decisions/README.md`, and its mypy gotcha no longer forbids `uv run mypy`.
- `python3 scripts/check-doc-links.py` reports no broken link that this change introduces (baseline: one, `docs/planning/profile-grader-integration-spec.md -> MIGRATION.md`).
- `git diff --stat main` lists only the intent, spec, plan, and the four CLAUDE.md files.
