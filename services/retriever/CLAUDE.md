# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**Context Loading:** Use the [Documentation Index](#documentation-index) below to find and load only relevant docs for your current task. Avoid loading all documentation at once.

## Project: Retriever

AI-powered Q&A system for shelter volunteers, using RAG to answer questions from policy/procedure documents.

## Issue Tracking

Evermore uses GitHub Issues for tracking (see ADR 0023 (github-native-project-management) and the root `CLAUDE.md`).

**Architecture:** Cloud-native microservices

### Stack (backend only — frontend lives in [`apps/stacker`](../../apps/stacker/))
- **Backend:** Python 3.13+, FastAPI, Pydantic 2.x, SQLAlchemy 2.0 async
- **Document Processing:** Docling (PDF, DOCX, PPTX, XLSX, HTML, images, MD, TXT) with HybridChunker
- **LLM:** One OpenAI-compatible LLM gateway (Cloudflare AI Gateway by default), `OpenAICompatProvider` for chat
- **Vector DB:** Supabase Postgres + pgvector (HNSW cosine + GIN full-text)
- **Auth:** Supabase Auth / JWKS (RS256 JWT), RLS
- **Observability:** structlog (JSON) + OpenTelemetry (GCP Cloud Trace / Jaeger) + Langfuse
- **Deploy:** Cloudflare Containers (ADR 0029)

## Commands

### Backend (run from the service root `services/retriever/`)

```bash
# Install dependencies (dev)
uv sync --dev

# Run development server
uv run uvicorn retriever.main:app --reload --port 8001

# Linting and formatting
uv run ruff check src/ tests/ --fix
uv run ruff format src/ tests/

# Type checking (strict mode required; `uv run mypy` and `uv run python -m mypy` both work, and `make lint` uses the former)
uv run python -m mypy src/ --strict

# Run tests with coverage (unit tests only, 80% minimum)
uv run python -m pytest tests/ --cov=src/retriever --cov-report=term-missing --cov-fail-under=80

# Security audit
uv run pip-audit

# All quality checks (run before PR)
uv run ruff check src/ tests/ --fix && uv run ruff format src/ tests/ && uv run python -m mypy src/ --strict && uv run python -m pytest tests/ --cov=src/retriever --cov-fail-under=80
```

The default `addopts` (in `pyproject.toml`) apply `-m 'not integration'`, so a plain `uv run pytest` (or the commands above) run the unit suite only; the 80% coverage gate applies to that unit suite.

### Integration tests

`tests/integration/` is a live-server E2E suite (marked `@pytest.mark.integration`): it needs the full stack running (Supabase Auth, a running retriever server, and an LLM gateway). Bring up the stack with `make dev-full` from the repo root, then run it locally:

```bash
uv run pytest -m integration --no-cov
```

This suite is a local pre-merge / release check, intentionally not run in CI: it needs the full local stack (Supabase Auth, the app DB, the LLM gateway, a running server), which CI does not stand up.

## Local Development

The dev workflow runs infrastructure in Docker + Supabase CLI, with the backend running natively for fast live reload. The frontend lives in the [`apps/stacker`](../../apps/stacker/) portal.

For the integrated stack (Supabase + databases + Retriever + Pet Data + portal in one command), use the root `Makefile` (`make dev` or `make dev-full`); see `../../docs/local-development.md`. The standalone steps below run the same pieces by hand. The app database is pgvector Postgres on host **5433** (database `retriever`), and Retriever runs on port **8001** — the port the portal expects (`PUBLIC_RETRIEVER_API_URL`).

```bash
# 1. Start Supabase (auth, realtime, storage)
supabase start

# 2. Start infrastructure (pgvector postgres + jaeger)
docker compose up -d

# 3. Backend
cd services/retriever && uv sync --dev
uv run alembic upgrade head          # first time / after migrations
uv run uvicorn retriever.main:app --reload --port 8001

# 4. Stop everything
docker compose down && supabase stop
```

### Local dev: LLM gateway

Outbound model calls (chat, embeddings, moderation) route through one OpenAI-compatible LLM gateway (Cloudflare AI Gateway by default) via a single `AsyncOpenAI` client built by `build_gateway_client`. Chat uses `OpenAICompatProvider`. The gateway holds the provider keys (BYOK), so the only LLM secret needed to run against it is `LLM_GATEWAY_TOKEN` (sent on the `llm_gateway_auth_header`, default `cf-aig-authorization`), alongside `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_GATEWAY_ID`. Set `LLM_GATEWAY_URL` to swap to any other OpenAI-compatible gateway.

The gateway is required: there is no no-gateway path. When none is configured, `settings.llm_gateway_base_url` raises `ValueError` and the app fails fast with a clear error, so every environment that makes model calls (local dev, CI, production) configures a gateway. See ADR `docs/decisions/0028_llm-gateway-consolidation.md`.

See [CONTRIBUTING.md](../../CONTRIBUTING.md) for full setup instructions including prerequisites and environment configuration.

## CI/CD

Repo-wide workflows live in `.github/workflows/`: `ci.yml` (lint/typecheck/test, path-filtered per stack, gated by the `ci-success` job), `claude.yml` and `claude-code-review.yml` (`@claude` automation), `deploy.yml` (Cloudflare Containers / Pages deploys; all three jobs switched off since 2026-12-28, when the prototype's deployment was removed), and `mutation.yml` (mutation testing). See `ci.yml` for the current job graph.

## Project Structure

### Repository Layout

```
services/retriever/
├── src/retriever/          # Application source
├── tests/                  # Tests
├── alembic/                # Database migrations
├── docs/                   # Architecture docs and guides
└── pyproject.toml          # uv-managed dependencies
```

> **Frontend** lives in the [`apps/stacker`](../../apps/stacker/) portal.

### Backend Structure (`src/retriever/`)

```
retriever/
├── config.py               # pydantic-settings; llm_gateway_base_url computed field
├── main.py                 # FastAPI app, /health, CORS
├── models/                 # SQLAlchemy 2.0 async: User, Message, Document
├── infrastructure/
│   ├── cache/              # PgSemanticCache (pgvector cosine similarity); off by default, skips questions with history (ADR 0040)
│   ├── database/           # async session factory
│   ├── embeddings/         # OpenAIEmbeddingProvider (via LLM gateway)
│   ├── llm/                # OpenAICompatProvider + FallbackLLMProvider (via LLM gateway)
│   ├── observability/      # structlog JSON + OTel (GCP/OTLP/console) + Langfuse + RequestIdMiddleware
│   ├── request_limits.py   # RequestSizeLimitMiddleware (413 by path)
│   ├── safety/             # PromptInjectionDetector, OpenAIModerator, HallucinationDetector, ConfidenceScorer, SafetyService
│   └── vectordb/           # PgVectorStore (HNSW cosine + GIN full-text)
└── modules/
    ├── auth/               # JwksValidator, require_auth, require_admin
    ├── documents/          # upload/list/delete with /api/v1/documents endpoints
    ├── messages/           # conversation history with /api/v1/history endpoints
    └── rag/                # Docling processor, hybrid retriever, RAG service, /api/v1/ask
        ├── docling_processor.py  # DoclingProcessor + FormatAwareProcessor (lazy Docling imports)
        ├── exceptions.py         # DocumentConversionError, UnsupportedFormatError
        ├── loader.py             # File validation, format-aware size limits
        ├── prompts.py            # RAG system prompt with heading/table instructions
        ├── retriever.py          # HybridRetriever (semantic + keyword search)
        ├── schemas.py            # DocumentProcessor protocol, ProcessingResult, Chunk, etc.
        └── service.py            # RAGService: index_document(bytes), ask()
```

## Backend Gotchas

These are non-obvious issues discovered during development:

**mypy invocation:** Both `uv run mypy` and `uv run python -m mypy` work. `make lint` uses `uv run mypy`.

**aiobreaker mypy override:** `aiobreaker` has no type stubs. Using `ignore_missing_imports = true` alone is insufficient — set `follow_imports = "skip"` in the override block:
```toml
[[tool.mypy.overrides]]
module = "aiobreaker"
follow_imports = "skip"
```

**tenacity must NOT share the aiobreaker override:** `tenacity` ships `py.typed`. If you add it to the same override as aiobreaker, mypy silently drops type inference for `@retry` decorators, causing false-positive errors.

**LLM gateway routing:** `settings.llm_gateway_base_url` resolves the gateway base URL. `LLM_GATEWAY_URL` overrides it to any OpenAI-compatible gateway; otherwise `CLOUDFLARE_ACCOUNT_ID` + `CLOUDFLARE_GATEWAY_ID` derive the Cloudflare AI Gateway URL; with neither set it raises `ValueError` (the gateway is required, there is no no-gateway path). All LLM and embedding providers must use this property, not hardcoded URLs.

**File upload:** Uses ephemeral FS (process-and-discard) — processes, chunks, and embeds content, stores in pgvector, discards raw file. If Supabase Storage is needed later, only the upload handler changes. Take the uploaded file from the `_uploaded_file` dependency, not a route parameter, so the checks keep their order: access, size, content. `RequestSizeLimitMiddleware` limits every request body: 20 MB plus form overhead for uploads, 64 KB for everything else. A new route that takes a larger body needs its own entry in `path_limits` in `main.py`.

**Docling document processing:** Document processing uses Docling's `DocumentConverter` + `HybridChunker`. All Docling imports are lazy (inside methods) to avoid loading PyTorch at import time. `FormatAwareProcessor` routes `.md`/`.txt` through a lightweight `SimplePipeline` (no ML) and binary formats (PDF, DOCX, PPTX, XLSX, HTML, images) through the full ML pipeline. The `process()` method is sync; `RAGService.index_document()` wraps it with `asyncio.to_thread()`.

**Docling mypy override:** Docling ships `py.typed` but has complex internal types. Using `ignore_missing_imports = true` alone causes type-check failures — set `follow_imports = "skip"` in the override block (same pattern as aiobreaker).

**Docling OpenAITokenizer API:** `OpenAITokenizer` takes `tokenizer=tiktoken.encoding_for_model("text-embedding-3-small")` (a `tiktoken.Encoding` object), NOT `model_name="text-embedding-3-small"`. Online docs and context7 show the old API — always check the actual constructor signature.

**Environment files:** This service reads its own `.env` via pydantic-settings (do NOT add `extra="ignore"`: it hides typos). When deployed, the deploy target sets its env vars directly (nothing is deployed at present). See `.env.example`. The SvelteKit frontend is a separate app at [`apps/stacker`](../../apps/stacker/) with its own `.env` for `PUBLIC_*` vars; the two are not shared.

**OTel exporter selection:** `tracing.py` auto-selects exporter: GCP Cloud Trace (`gcp_project_id` set) → OTLP/gRPC (`OTEL_EXPORTER_OTLP_ENDPOINT` set, for Jaeger) → Console (debug) → no-op. GCP exporter gracefully falls through if credentials are unavailable (local dev without ADC).

**Langfuse @observe() is a no-op without credentials:** The decorator is always imported but only sends traces when `langfuse_secret_key`, `langfuse_public_key`, and `langfuse_host` are all set. Safe to ignore in local dev.

See `docs/development-standards.md` for git workflow, code standards, PR requirements, and security.

See `docs/architecture.md` for key design patterns (LLM provider abstraction, module structure, configuration).

## Documentation Index

Use this index to find relevant documentation without loading all files. Read only what's needed for the current task.

### Core Documentation

| Path | Purpose | Read When |
|------|---------|-----------|
| `docs/architecture.md` | System design, tech stack, module patterns | Understanding codebase structure |
| `docs/development-standards.md` | Code quality, Git workflow, PR process | Writing code, creating PRs |

### Guides

| Path | Purpose | Read When |
|------|---------|-----------|
| `docs/guides/cloudflare-containers.md` | Cloudflare Containers deployment (ADR 0029) | Deploying, configuring environments |
| `docs/guides/deployment.md` | Legacy Cloud Run guide | Only for history on the old Cloud Run setup |
| `docs/guides/adding-documents.md` | Managing policy documents for RAG | Working with document ingestion |

### Architectural Decision Records (ADRs)

ADRs live at the repo root, not under this service's `docs/`: see [docs/decisions/README.md](../../docs/decisions/README.md) for the index and current status of each.
The ADRs most relevant here are 0020, 0026, 0027, 0028, 0029, and 0030; the index carries each one's status.

### Other Resources

| What | Where |
|------|-------|
| API Docs | Auto-generated at `/docs` (OpenAPI) |
| Setup | `README.md` |
| Config | `.env.example` |
