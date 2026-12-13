---
title: Bring the module CLAUDE.md files in line with the current stack
date: 2026-12-13
---

# Bring the module CLAUDE.md files in line with the current stack

## Requirements

1. `apps/stacker/CLAUDE.md` names the hosting of the Retriever and Pet Data backends as Cloudflare Containers, not Cloud Run.
2. `apps/stacker/CLAUDE.md` Commands lists `npm run test:unit` (Vitest).
3. `services/grader/CLAUDE.md` has no bullet calling CI wiring a follow-up, and each reference to #294, #296, and #298 carries a 3-5 word description.
4. `services/petdata/CLAUDE.md` replaces the Phase 1/2/3 sections with a status of at most three lines: data layer complete, behavioral analysis next, profile generation owned by BioWriter.
5. `services/petdata/CLAUDE.md` makes no reference to `pre_tool_use_uv.py`.
6. `services/petdata/CLAUDE.md` Project Structure lists `modules/auth/`, `modules/shelterluv/` (with a signpost to its own CLAUDE.md), `worker/`, and `docker-compose.yml`.
7. `services/retriever/CLAUDE.md` names deploy as Cloudflare Containers (ADR 0029) in the Stack list and in the CI/CD description of `deploy.yml`.
8. `services/retriever/CLAUDE.md` has no per-ADR tables or ADR Quick Reference; one signpost to `docs/decisions/README.md` replaces them, naming the retriever-relevant accepted ADRs (0020, 0026, 0027, 0028, 0029).
9. `services/retriever/CLAUDE.md` mypy gotcha no longer forbids `uv run mypy`, and the Commands block does not claim it fails.
10. `services/retriever/CLAUDE.md` Documentation Index lists `docs/guides/cloudflare-containers.md` and marks `docs/guides/deployment.md` as the legacy Cloud Run guide.
11. The retriever GCP Cloud Trace exporter gotcha and the Observability stack line are unchanged.
12. No new text contains an em-dash, a client name, or a branded SMS tool name.
13. `python3 scripts/check-doc-links.py` reports no broken link beyond the baseline one.
14. Only the intent, spec, plan, and the four CLAUDE.md files differ from `main`.

## Design

Four markdown files change, each by targeted in-place edits; no section is reordered and no unrelated text is touched.

- `apps/stacker/CLAUDE.md`: two table cells in Architecture; one entry appended to the Commands code block.
- `services/grader/CLAUDE.md`: the opening paragraph's issue references gain descriptions drawn from the issue titles (#294 port the pipeline core, #296 Supabase-backed store, #298 API routes with auth); the matching "Out of scope" bullets gain the same; the CI-wiring bullet is deleted.
- `services/petdata/CLAUDE.md`: Repository Overview and Project Status collapse into one Overview stating what petdata does today (extraction and storage of the Animal Record) and the status line; the Development list drops nothing but the hook reference in Build/Test Commands is removed; the structure tree gains four entries.
- `services/retriever/CLAUDE.md`: the Stack Deploy line; the `deploy.yml` description in CI/CD; the Commands comment and "mypy invocation" gotcha rewritten to say both `uv run mypy` and `uv run python -m mypy` work and `make lint` uses the former; the "Architectural Decision Records (ADRs)" subsection and the "Quick Reference" table replaced by a two-line signpost; one Guides row added and one relabeled. The `[Documentation Index](#documentation-index)` anchor at the top stays valid because the Documentation Index heading is kept.

No code, configuration, ADR, or living doc under `docs/` changes.

## Decisions applied

- ADR 0029: backends run on Cloudflare Containers, Worker-fronted; frontend on Cloudflare Pages. Hosting statements in the edited files follow it.
- ADR 0002, 0004, 0006, 0019: superseded. The retriever file stops presenting them as current; the records themselves are not edited (append-only rule, `docs/CLAUDE.md`).
- ADR 0027 and 0028: accepted successors for telemetry and the LLM gateway; named in the retriever signpost.
- ADR 0039: daedalus SDLC; this change runs through intent, spec, and plan accordingly.

## Flagged concerns

- ADR 0029 makes telemetry OTLP-only and ADR 0027 names Datadog, yet retriever code still selects a GCP Cloud Trace exporter. The intent keeps the retriever Observability line and exporter gotcha because they describe the code as it is; the code-versus-ADR gap is out of scope here and may merit its own issue.
- Out of scope by operator decision: the ShelterLuv CLAUDE.md "ADR 0035 is being amended" claim, and the body of `services/retriever/docs/guides/deployment.md`.

## Acceptance tests

- Requirement 1: `grep -n "Cloud Run" apps/stacker/CLAUDE.md` returns nothing.
- Requirement 2: `grep -n "npm run test:unit" apps/stacker/CLAUDE.md` returns a line inside the Commands block.
- Requirement 3: `grep -n "CI wiring" services/grader/CLAUDE.md` returns nothing; each `#294`, `#296`, `#298` occurrence is followed by a parenthetical description.
- Requirement 4: `grep -n "Phase [123]" services/petdata/CLAUDE.md` returns nothing, and the status reads as stated.
- Requirement 5: `grep -n "pre_tool_use_uv" services/petdata/CLAUDE.md` returns nothing.
- Requirement 6: the structure tree in `services/petdata/CLAUDE.md` shows the four entries.
- Requirement 7: `grep -n "Cloud Run" services/retriever/CLAUDE.md` returns only the legacy guide row; the Stack and CI/CD lines name Cloudflare Containers.
- Requirement 8: `grep -n "^| 00" services/retriever/CLAUDE.md` returns nothing; `grep -n "docs/decisions/README.md" services/retriever/CLAUDE.md` returns the signpost.
- Requirement 9: `grep -n "NOT uv run mypy\|not \`uv run mypy\`" services/retriever/CLAUDE.md` returns nothing.
- Requirement 10: the Guides table in `services/retriever/CLAUDE.md` shows both rows as described.
- Requirement 11: `git diff main -- services/retriever/CLAUDE.md` shows no change to the Observability line or the "OTel exporter selection" gotcha.
- Requirement 12: `git diff main | grep '^+' | grep -c '—'` returns 0; review of added lines shows no client or SMS brand names.
- Requirement 13: `python3 scripts/check-doc-links.py` prints `BROKEN RELATIVE LINKS: 1` with only the baseline entry.
- Requirement 14: `git diff --stat main` lists exactly the seven files.
