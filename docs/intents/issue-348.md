---
title: Use neutral shelter wording and sample values
issue: 348
date: 2026-12-24
---

# Use neutral shelter wording and sample values

## Problem

`docs/planning/profile-grader-integration-spec.md` describes the prototype's input in terms of one website's layout, while the rest of the repository describes shelters and their systems generically. Three petdata test files use one-off sample values for a volunteer and a kennel, while the tests around them share common ones.

## Outcome

The grader integration spec reads the same for any shelter that adopts Evermore, and the petdata tests use the repository's usual sample values. No behavior changes.

## Constraints

- Use the generic terms already in the repository: "the shelter's website", "Shelter Management System (SMS)" (root `CLAUDE.md`, Working conventions).
- Change only the grader integration spec and the three petdata test files (operator).
- Each edited test keeps checking the same behavior (operator).
- New text uses no em-dashes (root `CLAUDE.md`, Working conventions).

## Open questions

None.

## Acceptance criteria

- The four passages in the grader integration spec that describe the prototype's website input use generic wording.
- `services/petdata/tests/unit/api/test_parser.py`, `services/petdata/tests/unit/web/test_routes.py`, and `services/petdata/tests/unit/db/test_models.py` use the sample volunteer "Sam" and the sample location "Kennel 12".
- `make check` exits 0, with the same number of petdata tests as `origin/main`.
