---
title: Use neutral shelter wording and sample values
issue: 348
date: 2026-12-24
---

# Use neutral shelter wording and sample values

## Requirements

1. In `docs/planning/profile-grader-integration-spec.md`, Section 1.3, the `parse.py` and `scrape.py` rows of Section 2.1, and the last paragraph of Section 2.3 describe the prototype's input generically, as the shelter's website.
2. The meaning of those passages is unchanged: what each module does, why it does not port, and which tests retire.
3. The volunteer-note tests in `services/petdata/tests/unit/api/test_parser.py` that use a full name use "Sam" instead.
4. `services/petdata/tests/unit/web/test_routes.py` and `services/petdata/tests/unit/db/test_models.py` use the location "Kennel 12".
5. No application code, schema, or configuration changes.

## Design

Text edits in one planning document and literal swaps in three test files. In each test the input value and the assertion on it change together, so every test checks the same mapping as before. "Sam" and "Kennel 12" are values other petdata tests already use.

## Decisions applied

- ADR 0039: this change runs through intent, spec, and plan.

## Flagged concerns

None.

## Acceptance tests

- Requirements 1 and 2: reading `git diff origin/main -- docs/planning/` shows four edited passages, each generic, with the same technical content.
- Requirement 3: `grep -c '"Volunteer Name": "Sam"' services/petdata/tests/unit/api/test_parser.py` counts two more than on `origin/main`.
- Requirement 4: `grep -n 'Kennel 12'` finds one line in `test_models.py` and two in `test_routes.py`.
- Requirement 5: `git diff --stat origin/main` lists only the intent, spec, plan, planning document, and three test files.
- All: `make check` exits 0.
