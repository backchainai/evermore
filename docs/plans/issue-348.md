---
title: Use neutral shelter wording and sample values
issue: 348
date: 2026-12-24
---

# Use neutral shelter wording and sample values

## Context

Implements `docs/specs/issue-348.md`: the grader integration spec describes the prototype's input generically, and three petdata test files use the repository's usual sample values. No behavior changes.

## Files

- `docs/planning/profile-grader-integration-spec.md`
- `services/petdata/tests/unit/api/test_parser.py`
- `services/petdata/tests/unit/web/test_routes.py`
- `services/petdata/tests/unit/db/test_models.py`
- `docs/plans/issue-348.md`

## Work order

Each step is one commit, made once `make check` exits 0.

1. Planning document (requirements 1, 2). Only the quoted phrases change; all other text in these sentences and table rows stays as it is.
   - Section 1.3, lines 64-65: the prototype scraped both out of "one shelter web page".
   - Section 2.1, line 81, the `parse.py` row: "Shelter-website markdown", and the rubric v1.1 additions are "both specific to that website's layout".
   - Section 2.1, line 82, the `scrape.py` row: "Firecrawl crawl of the shelter's website into a local cache".
   - Section 2.3, line 128: "The parsing tests are specific to the shelter website's layout and mostly retire with `parse.py`".
2. Petdata tests (requirements 3, 4).
   - `test_parser.py`: the two volunteer-note tests that use a full name (inputs at lines 243 and 339, assertions at lines 256 and 353) use "Sam".
   - `test_routes.py` (lines 15 and 23) and `test_models.py` (line 52): the location is "Kennel 12".

## Tests

No tests are added. In the two parser tests and the route test, the input and its assertion change together, so each still proves the same field mapping. The model test sets a location but never asserts on it, and its assertions are unchanged.

## Verification

- `make check` exits 0.
- `make verify` exits 0 (ADR 0039 gate; needs Docker).
- `uv run pytest` in `services/petdata` reports the same passed count as on `origin/main`.
- `check-docs` reports 0 problems.
- `python3 scripts/check-doc-links.py` prints `BROKEN RELATIVE LINKS: 1`, the existing baseline.
- Each acceptance test in `docs/specs/issue-348.md` passes.
- `git diff --stat origin/main` lists only the five paths under Files plus `docs/intents/issue-348.md` and `docs/specs/issue-348.md`.

## Experiments

No experiment warranted: every assumption is settled by reading the four files.

## Architect review

- Important: Verification omitted `make verify`, which ADR 0039 requires -> amended.
- Nit: Verification had no `check-docs` run, and the draft had no frontmatter -> amended.
- Nit: the replacements are fragments, and the plan did not say the text around them stays -> amended.
- Nit: the model test never asserts on location, so it does not prove a mapping -> amended.
- Nit: the last Verification bullet counted seven files while Files lists five -> amended.
