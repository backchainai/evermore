# Evermore Architecture

Canonical reference for how the Evermore subscription portal is structured. Read this before making cross-repo changes.

## Topology

```
                ┌──────────────────────────────────┐
                │  Customer (browser)              │
                └──────────────┬───────────────────┘
                               │  Supabase Auth (JWT, RS256)
                ┌──────────────▼───────────────────┐
                │  stacker (SvelteKit @ CF Pages)  │
                │  ─ Module registry               │
                │  ─ Subscription gate (UI)        │
                │  ─ BaseApiClient forwards JWT    │
                └──┬───────────────────────────┬───┘
                   │ Authorization: Bearer     │ Authorization: Bearer
        ┌──────────▼──────────┐     ┌──────────▼──────────┐
        │  retriever          │     │  petdata            │
        │  (FastAPI)          │     │  (FastAPI)          │
        │  ─ JWKS validation  │     │  ─ JWKS validation  │
        │  ─ Subscription gate│     │  ─ Subscription gate│
        │  ─ /openapi /health │     │  ─ /openapi /health │
        │  ─ /llms.txt        │     │  ─ /llms.txt        │
        └──────────┬──────────┘     └──────────┬──────────┘
                   │                           │
                   └─────────────┬─────────────┘
                                 ▼
                       ┌─────────────────────┐
                       │  Supabase           │
                       │  ─ Auth (JWKS)      │
                       │  ─ Postgres         │
                       │    · subscriptions  │
                       │    · pgvector       │
                       └─────────────────────┘
```

Deploy targets are governed by ADR `0029_all-cloudflare-hosting.md`, not restated here: Cloudflare Pages for `stacker`, Cloudflare Containers behind a Worker router for backend services.

> **Status, 2026-12-29:** nothing described here is deployed. The prototype's hosted database projects and its Cloudflare deployment were removed on 2026-12-28, and the deploy jobs are switched off. The code still runs locally. What replaces this is planned in [`proposal_platform-migration.md`](planning/proposal_platform-migration.md).

## Module backend contract

Every Evermore module backend MUST expose:

| Endpoint | Auth | Purpose |
|---|---|---|
| `GET /health` | None | Liveness for the host platform and monitoring |
| `GET /openapi.json` | None | FastAPI auto-generated; consumed by stacker for type generation |
| `GET /llms.txt` | None | LLM-readable surface description (via `fast-llms-txt`) |
| `GET /manifest` | None | Self-description: `{id, name, version, capabilities[], openapi_url, llms_url}` (optional but recommended) |
| `*` (any other) | Required | Validate JWT via JWKS, then check subscription entitlement for this module |

Conventions:

- Routes prefixed `/api/v1/`
- Errors return JSON: `{error: <slug>, message: <human>}`
- 401 = bad/missing JWT; 403 = no subscription or wrong role
- Structured logs (JSON via structlog), OTel span per request

## Module shim contract (in stacker)

Each module contributes a frontend shim under `apps/stacker/src/lib/modules/{id}/`:

```
apps/stacker/src/lib/modules/{id}/
├── index.ts         # exports ModuleDefinition (id, name, basePath, navItems, icon)
├── api/
│   ├── client.ts    # extends BaseApiClient (src/lib/api/base-client.ts)
│   └── types.generated.ts  # generated from backend's /openapi.json
└── components/      # Svelte components used by /app/{id}/* routes
```

Plus:

- A SvelteKit route at `apps/stacker/src/routes/app/{id}/` with subroutes per nav item
- Registration in `apps/stacker/src/lib/portal/config.ts` `MODULE_REGISTRY`
- Env var `PUBLIC_{ID_UPPER}_API_URL` pointing at the backend

## Cross-cutting concerns

| Concern | Owner | Reference |
|---|---|---|
| Authentication | Supabase Auth, validated per-backend via JWKS | `auth-flow.md` |
| Authorization | Subscription table + per-module gate (UI + backend) | `subscriptions.md` |
| Observability | structlog JSON + OpenTelemetry API | tech-stack standard |
| LLM gateway | One OpenAI-compatible LLM gateway, Cloudflare AI Gateway by default (retriever uses it; future modules should too) | tech-stack standard, ADR 0028 (llm-gateway-consolidation) |
| Type contracts | OpenAPI 3.1 → TS via `openapi-typescript`, regenerated in stacker CI | `module-template.md` |

## What lives where

| Type of code/doc | Repo |
|---|---|
| Portal UI shell, routing, theme | `apps/stacker/src/lib/portal/` |
| Module UI shim (per module) | `apps/stacker/src/lib/modules/{id}/` |
| Module backend implementation | `services/{module}/` (the portal itself is `apps/stacker/`) |
| Cross-cutting contracts | `docs/` (the retired `platform` repo's docs folded in here) |
| Per-module conventions | each module's own `CLAUDE.md` |
| Architecture decisions (ADRs) | `docs/decisions/` (single consolidated, chronologically numbered sequence) |

## Adding a new module

See `module-template.md` for the step-by-step. Summary: scaffold a FastAPI service that meets the backend contract, add a shim in stacker, register, deploy.
