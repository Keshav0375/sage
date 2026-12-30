---
key: "E2-T4"
title: "Add the coverage gate and E9 to the epic order"
type: "story"
epic: "E2"
repo: "FinAdvisor"
size: "S"
status: "done"
depends_on: ["E2-T3"]
arch_refs: ["deep-dive/14-delivery-workflows.md#143-pr-ci-d17", "deep-dive/14-delivery-workflows.md#1431-merge-rules-adr-079", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract"]
issue: {"repo":"Keshav0375/FinAdvisor","number":514,"id":7324009507,"node_id":"I_kwDOSfd6OM8AAAABtIuEIw","url":"https://github.com/Keshav0375/FinAdvisor/issues/514"}
branch: "feat/E2-T4-coverage-gate-and-epic-order"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/537"
updated: "2026-12-27"
---
## Summary
Add a coverage gate to `ci-backend.yml` and put E9 in the epic order.

## Description
Paths are in the FinAdvisor repo. E2-T3 has split `ci.yml`: `.github/workflows/ci-backend.yml` has the jobs `changes`, `backend-static`, `backend-unit`, `backend-integration` and `backend-gate`. Arch [14.3](../../../arch/deep-dive/14-delivery-workflows.md#143-pr-ci-d17): "`backend-coverage` (80% of lines, unit and integration together; 90% of changed lines; ASSUMPTION; the limits never go down)".

**1. Coverage in `ci-backend.yml`.** `pytest-cov==7.1.0` is already a dev dependency. Add `diff-cover` to the dev group with an exact pin (the version `poetry add` selects) for the changed-lines limit.
- `backend/pyproject.toml`: `[tool.coverage.run]` with `source = ["src"]` and `relative_files = true`; `[tool.coverage.report] fail_under = 80`.
- `backend-unit` runs pytest with `COVERAGE_FILE=.coverage.unit` and `--cov`; `backend-integration` does the same with `.coverage.integration`. The existing `-m` filters, `tee` and skip check stay. Each job uploads its data file as an artifact (`include-hidden-files: true`; the file name starts with a dot). A missing file fails the upload (`if-no-files-found: error`).
- New job `backend-coverage` needs both jobs, downloads both artifacts and runs `backend/scripts/coverage_gate.sh [base-ref]`: `coverage combine`, `coverage report` (total limit), `coverage xml`, and, when a base ref is given (PR only), `diff-cover coverage.xml --compare-branch=<base-ref> --fail-under=90`. The job uses `fetch-depth: 0`.
- Like the other work jobs it also needs `changes` and has `if: needs.changes.outputs.run == 'true'`; `backend-gate` lists it in `needs`. It has `timeout-minutes` and actions pinned to a full SHA with a tag comment (the E2-T3 tests check this).
- Both limits are ASSUMPTIONS: 80% of lines for unit and integration together, 90% of changed lines in a PR. First measure the present combined value and write it in the PR. If it is lower than 80, set `fail_under` to the present value (rounded down). The limit only goes up.
- `docs/ci.md` and `docs/repo-layout.md`: add the coverage limits.

**2. Epic order.** Append the E9 epic issue number to `ORDER` in `.github/scripts/epic_flow.py` and its comment. The number is 525.

**3. Ticket type.** Each ticket issue has one label `story`, `spike` or `bug`, and the board has the field `Ticket type` with the options Story, Spike and Bug. `epic_flow.py` sets an empty `Ticket type` from the label (no such label: Story) on tickets, not on epics. It starts tickets in the sub-issue order of the epic, and spikes come first in that order.

Out of scope: the workflow split, gates and branch rules (E2-T3), frontend coverage (E3-T1). No new required check: `backend-gate` covers the job.

## Tests
- Unit: `backend/tests/unit/test_coverage_gate.py`.
- Integration: none. The present integration tests only gain coverage flags.
- Plan / workflow: `tests/ci/test_epic_flow.py`; the present `tests/ci/test_workflow_rules.py` and `tests/ci/test_ci_workflow.py` still pass.

## Acceptance criteria
- [ ] `backend/tests/unit/test_coverage_gate.py::test_combine_counts_both_jobs` (two data files, each below the limit, together pass), `::test_total_below_limit_fails` and `::test_uncovered_changed_lines_fail` pass. The last one runs `coverage_gate.sh` in a temporary git repo with the same `relative_files` layout and fails if diff-cover reports no lines.
- [ ] The `backend-coverage` job log of the PR shows the combined total and the diff-cover result, and the PR states the value measured before the limit was set.
- [ ] `tests/ci/test_epic_flow.py::test_order_ends_with_e9` passes (ten entries, the E9 epic issue number last).
- [ ] `tests/ci/test_epic_flow.py::test_ticket_type_from_label` passes: `spike`, `bug` and `story` give their option, no label gives Story, a set value stays, and an epic gets none.
- [ ] With the new job, `tests/ci/test_workflow_rules.py::test_gate_needs_all_jobs` and `::test_workflow_basics` pass on `ci-backend.yml`, so `backend-gate` needs `backend-coverage`.
