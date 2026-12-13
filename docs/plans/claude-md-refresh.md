---
title: Bring the module CLAUDE.md files in line with the current stack
date: 2026-12-13
---

# Bring the module CLAUDE.md files in line with the current stack

## Context

Implements `docs/specs/claude-md-refresh.md`: four module CLAUDE.md files contradict ADR 0029 hosting, the daedalus quality gate, and the current tree. Documentation-only; no code, configuration, ADR, or living doc changes.

## Files

- `apps/stacker/CLAUDE.md`
- `services/grader/CLAUDE.md`
- `services/petdata/CLAUDE.md`
- `services/retriever/CLAUDE.md`
- `docs/plans/claude-md-refresh.md`

## Work order

Run the steps one after another. Each ends in a commit of its own file only (`git commit -- <path>`) once `make check` exits 0 and its spec acceptance greps pass.

1. stacker: replace "(Cloud Run)" with "(Cloudflare Containers)" in both Architecture table rows; append `npm run test:unit` (Vitest) to the Commands block. Requirements 1, 2.
2. grader: give #294, #296, #298 descriptions from their issue titles (port the pipeline core; Supabase-backed store; API routes with auth) in the opening paragraph and the Out of scope list; delete the CI-wiring bullet. Requirement 3.
3. petdata: collapse Repository Overview and Project Status into one Overview (what petdata does today: extract and store the Animal Record) plus a status of at most three lines (data layer complete; next, time-decay behavioral analysis and listing engagement data per ADR 0036; profile generation owned by BioWriter). Remove the `pre_tool_use_uv.py` hook mention from Build/Test Commands. Add to the structure tree, each with a one-line comment:
   - `modules/auth/`: request auth dependencies.
   - `modules/shelterluv/`: "read-only SMS source extraction client (docs only so far); see its CLAUDE.md". The path is the allowed integration-point exception in the root `CLAUDE.md`; the comment stays generic and names no SMS brand.
   - `worker/`: Cloudflare Worker router fronting the container (ADR 0029).
   - `docker-compose.yml`: persistent dev Postgres on 5434; shares the port with `docker-compose.test.yml`, so run one at a time.
   Requirements 4, 5, 6.
4. retriever: Stack "Deploy" line to Cloudflare Containers (ADR 0029); CI/CD `deploy.yml` description to Cloudflare Containers / Pages; rewrite the Commands comment and "mypy invocation" gotcha so both `uv run mypy` and `uv run python -m mypy` are valid and `make lint` uses the former. Replace the "Architectural Decision Records (ADRs)" subsection and "Quick Reference" table with a two-line signpost written as the repo-root link `[docs/decisions/README.md](../../docs/decisions/README.md)`, stating that ADRs live at the repo root (not under this service's `docs/`) and naming 0020, 0026, 0027, 0028, 0029, 0030. Add a Guides row for `docs/guides/cloudflare-containers.md` and relabel `docs/guides/deployment.md` as the legacy Cloud Run guide. Leave the Observability line and OTel exporter gotcha untouched. Requirements 7-11.

## Departures

- Review fixes beyond the listed edits, in `services/retriever/CLAUDE.md` and `services/petdata/CLAUDE.md`: the retriever layout comment now reads "Architecture docs and guides" (it contradicted the ADR signpost), the signpost no longer calls 0030 accepted (its body says proposed), the mypy gotcha drops an unverified claim, and petdata's Local database section notes the shared port 5434.

## Tests

No automated tests are added: the change is prose. Each spec acceptance test is a grep or diff observation, run after its step.

## Verification

- `make check` exits 0.
- `make verify` exits 0 (ADR 0039 gate; needs Docker).
- `sh "$DAEDALUS/scripts/daedalus.sh" check-docs` reports 0 problems.
- `python3 scripts/check-doc-links.py` prints `BROKEN RELATIVE LINKS: 1`, the baseline `docs/planning/profile-grader-integration-spec.md -> MIGRATION.md`.
- Every acceptance test in `docs/specs/claude-md-refresh.md` passes, with two scoped as below.
- Requirement 12 em-dash check, scoped to the four edited files: `git diff main -- apps/stacker/CLAUDE.md services/grader/CLAUDE.md services/petdata/CLAUDE.md services/retriever/CLAUDE.md | grep '^+' | grep -c '—'` returns 0. The brand-name review covers the same four files' added lines, excluding the `modules/shelterluv/` path itself.
- `git diff --stat main` lists exactly the intent, spec, plan, and the four CLAUDE.md files.

## Experiments

No experiment warranted: every assumption (file contents, ADR statuses, ci.yml grader job, retriever venv mypy binary, GCP exporter still in tracing.py, petdata worker and compose headers) was confirmed by reading the repository.

## Architect review

- Important: the em-dash grep over the whole diff can never return 0, because the spec itself contains an em-dash in that pattern -> amended: check scoped to the four CLAUDE.md files.
- Important: the `modules/shelterluv/` tree entry trips the brand-name review -> amended: the path is the allowed integration-point exception, its comment is generic, and the review excludes the path.
- Important: a `docs/decisions/README.md` signpost would resolve under `services/retriever/docs/` and break the link check -> amended: written as the repo-root relative link `../../docs/decisions/README.md`.
- Nit: the layout comment `docs/  # Architecture docs and ADRs` in `services/retriever/CLAUDE.md` will contradict the signpost -> not amended, because the intent limits edits to the listed changes; recorded as a known leftover for the operator.
- Nit: parallel steps in one worktree can race on the index -> amended: steps run one after another, each committing only its own path.
- Nit: Files omitted the plan -> amended.
- Nit: Verification lacked `make verify` and check-docs -> amended: both added.
- Nit: the petdata `worker/` and `docker-compose.yml` entries lacked comments -> amended with one-line comments.
- Nit: the petdata status omits ADR 0036 and the retriever signpost omits ADR 0030 -> amended: both added within the line limits.
