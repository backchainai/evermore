# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What Evermore is

An AI platform for nonprofit animal shelters: it ingests animal data from any shelter system, generates research-backed adoption marketing, answers staff questions, and is measured against one outcome, more healthy, safe, and permanent adoptions. It rides on top of the Shelter Management System (SMS) a shelter already runs rather than replacing it. Owned by Backchain LLC, Apache-2.0. Initial design partner: a nonprofit animal shelter, served pro bono.

**Read the canonical docs before doing real work:**
- Product and architecture: `docs/evermore-vision-and-architecture.md`
- Decisions: `docs/decisions/0022_monorepo-structure.md`, `0023_github-native-project-management.md`, `0024_standardized-tech-stack.md`
- Research corpus: `docs/research/README.md`

## Current stage: migration planning

Evermore is in design, with the operator as its only user. The work in front of it is planning, not building: `docs/planning/proposal_platform-migration.md` is the operator's working plan for moving the design partner's two adoption pages (Profile Writing and Analytics) onto Evermore as modules on Cloudflare: per-shelter storage, sign-in through each shelter's Google Workspace with Google groups setting roles, cache-first integration modules, AI work on Cloudflare's AI layer with models and effort set only by the operator, a stable address per shelter under `backchain.app` that maps to its own deployment, and no outside Postgres service. Its decisions are the operator's; no implementation has started.

- Do not start implementing the plan without the operator's go-ahead, and do not extend the current stack (the portal's login, the tenant model, the container services) in ways the plan replaces. Ask first.
- Nothing of the prototype is deployed. On 2026-12-28 its outside Postgres projects were deleted, and its Cloudflare deployment was torn down: the two backend Workers, their containers, and the portal's Pages project. All three deploy jobs are switched off (#368, #370). Local setups that point at a hosted database will fail. Do not recreate those databases or redeploy the prototype.
- Each shelter's environment (its address name, resource identifiers, identity provider) stays in private configuration, never in this repository.
- The sections below describe the prototype's code as it sits in the repository. Where they and the plan disagree, they describe the present code and the plan describes where it is going.
- The plan names no shelter. Keep shelter-identifying values out of this repository; they belong in per-shelter settings and private seed files.

## Current state: consolidated monorepo (post Phase 3)

The four formerly-separate module repos are now tracked directly in this one git repo. Phase 2 imported each module's committed tree as a clean snapshot (a true monorepo: no submodules, no subtrees, no nested `.git`); the granular pre-consolidation history lives in the archived `ckrough/*` origin repos, not here. Per-module build and test commands live in each module's own `CLAUDE.md`; the tech-stack standard governs all of them.

| Module path | From | Notes |
|---|---|---|
| `services/petdata/` | `petbio` | Directory moved and code renamed `petbio` -> `petdata` (Phase 3): Python package `src/petdata/`, all imports, env prefix `PETDATA_`, FastAPI title "Pet Data". |
| `services/retriever/` | `retriever` | The inner `backend/` was flattened up to the service root. |
| `apps/stacker/` | `stacker` | SvelteKit portal. |
| `services/biowriter/` | (new) | Not yet scaffolded; the greenfield scaffold is plan Phase 5, the wedge build on top of it is Phase 6. |

`platform` is retired; its docs (`architecture.md`, `auth-flow.md`, `subscriptions.md`, `module-template.md`) folded into `docs/`.

For the current top-level directory inventory (including `packages/`, `docs/`, `tools/`, `scripts/`), see README.md's Structure section; this table is the Phase 3 rename history, not a general inventory.

Pending follow-ups from the plan: tech-stack conformance, which includes scaffolding `services/biowriter` greenfield to the standard (Phase 5), then building the wedge on it (Phase 6).

## The data spine (settled vocabulary, do not overload)

`Sources -> Animal Record -> Package -> Composition -> Export`

- **Animal Record:** canonical normalized data for one animal (Pet Data owns it).
- **Package:** a curated, versioned, named evidence selection; every item carries provenance `{source, location, category}`.
- **Composition:** the generated + human-edited piece (Package + Template + edits); auto-versioned, retains provenance.
- **Export:** a flat file (PDF/DOCX/Drive) rendered from a Composition; no provenance.
- **"Extraction"** means retrieving existing data out of a shelter system (a Pet Data capability), not distilling research.

## Settled decisions

- **Monorepo** (ADR `0022_monorepo-structure.md`), owner `github.com/backchainai`, repo `evermore`.
- **GitHub-native tracking** (ADR `0023_github-native-project-management.md`): Issues + Projects + PRs + the Claude Code action.
- **Aggressive tech-stack standardization** (ADR `0024_standardized-tech-stack.md`): every module conforms to `~/.claude/standards/tech-stack-standard.md`; nothing is grandfathered. petdata's SQLite -> Supabase Postgres migration is done (ADR `0025_petdata-postgres-pgvector.md`): its code targets Postgres + pgvector via SQLAlchemy async (asyncpg) with Alembic migrations. No hosted database exists any more; it runs against local Postgres only.
- **Shared design system** (ADR `0031_shared-design-system-package.md`): the cool blue/slate Evermore design system is vendored at `packages/design-system/` as the single source of truth (tokens, fonts, `styles.css` entry, per-primitive `.prompt.md`/`.d.ts` contracts). Every module consumes the same tokens so the suite reads as one product; stacker maps them into its Skeleton theme. The system is designed in a Claude Design project and synced down via `/design-sync`; the repo copy is a mirror, not an independent fork. A new top-level `packages/` directory holds cross-module shared assets, not service code.
- **The wedge:** the research-backed kennel card.

## Working conventions

- The repo is now under one git history. Treat moves and deletes carefully and get approval before deleting.
- User-visible content avoids em-dashes (use colons, parentheses, commas).
- Per-module build/test commands live in each module's own `CLAUDE.md`; the tech-stack standard governs all of them.
- The design partner's name was scrubbed from the working tree in Phase 3: code, tests, and docs are genericized to "Shelter Management System (SMS)". Do not reintroduce the design partner's name, domain, people, or other identifying values. Naming vendors and integrations (ShelterLuv, Adopt-a-Pet, Petfinder, and the like) is fine. An integration module is named after its integration point, for example `modules/shelterluv/`. The repository is public. Its older history still contains the design partner's name; the operator has decided not to rewrite it, so keep new commits clean.
- **Claude Code configuration:** the tracked `.claude/settings.json` holds only public plugins and the deny list. daedalus, github, and astral are enabled per clone in the gitignored `.claude/settings.local.json`, which also declares the `backchain` and `astral-sh` marketplaces (`backchain` is a private repo). The tracked `.worktreeinclude` copies that file into every worktree Claude Code creates (`claude --worktree`, EnterWorktree, subagent worktree isolation); a worktree made with `git worktree add` needs it copied in by hand.

## Commands

The six daedalus targets, run from the repo root. There is no root `pyproject.toml`, so each target loops over the Python modules (`services/petdata`, `services/retriever`, `services/grader`, `packages/auth`, `packages/llm`, `packages/schema`) with `uv run --frozen`, plus `apps/stacker` for the portal.

| Target | Runs |
|---|---|
| `make setup` | `uv sync --locked --all-extras` per module; in stacker `npm ci`, creates `.env` from `.env.example` if absent, `svelte-kit sync` |
| `make test` | `pytest` per module (integration tests excluded by default); stacker `npm run test:unit` |
| `make lint` | `ruff check src/ tests/` and `mypy src/` per module; stacker `npm run check` |
| `make format` | `ruff format src/ tests/` per module |
| `make check` | `test`, `lint`, and `ruff format --check src/ tests/` per module (read-only) |
| `make verify` | `check`, then `petdata-integration` (Postgres via Docker on :5434), stacker `gen:types` with no diff in the two `types.generated.ts` files, and `npm run build` |

Healthy `make check` ends with each module reporting `N files already formatted` and exits 0; the tests report `N passed` per module (petdata, retriever, grader, auth, llm, schema) and `Success: no issues found in N source files` from mypy. It runs in about one minute.

- `make check` needs a stacker `.env` that carries every key in `apps/stacker/.env.example`; a stale `.env` fails `svelte-check` on missing `$env/static/public` members. Refresh it from the example.
- `.github/workflows/ci.yml` runs the gate per module behind path filters rather than one `make check` job.
- `make verify` needs Docker running. `petdata-integration` fails fast if port 5434 is in use and always tears down its `petdata-test` compose project.
- Petdata's `bandit` scan runs only in CI, not in `make check`.

## Issue tracker

GitHub Issues on `backchainai/evermore`.
