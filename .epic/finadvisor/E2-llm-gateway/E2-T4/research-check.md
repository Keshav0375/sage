# E2-T4 research check (attempt 1)

verdict: PASS

## Acceptance criteria

| criterion | research line | file to change | named test | result |
|---|---|---|---|---|
| 1 coverage gate tests | Criteria 1; Tests table; "Rules for test_coverage_gate.py" | backend/scripts/coverage_gate.sh, backend/pyproject.toml | test_combine_counts_both_jobs, test_total_below_limit_fails, test_uncovered_changed_lines_fail | covered |
| 2 job log + PR states the value | Criteria 2; Measured value; Decision 6 | ci-backend.yml, docs/ci.md | the PR's backend-coverage log (no unit test) | covered, see note 1 |
| 3 ORDER ends with 525 | Files 6, 7 | .github/scripts/epic_flow.py, tests/ci/test_epic_flow.py | test_order_ends_with_e9 | covered |
| 4 Ticket type from label | Files 6, 7; Decisions 7-9 | same | test_ticket_type_from_label | covered |
| 5 gate needs backend-coverage | Criteria 5; Files 4 | ci-backend.yml | test_gate_needs_all_jobs, test_workflow_basics | covered |

## Claims and checks

| claim or check | result | evidence |
|---|---|---|
| ci-backend.yml lines 21, 24, 92, 121, 123, 237-239, 241-243, 245, 247; no changes job, no artifact action | ok | opened |
| test_ci_workflow.py:46 (job key regex), :96, :97, :127, :131-144, :207-209 | ok | 46 is job_block's pattern; 204-209 is test_move_has_no_path_skip |
| test_workflow_rules.py:84, 90-93, 123-128, 276-280 | ok | opened |
| ci_gate.py:54-60: a skipped job passes only with changes run=false | ok | opened |
| epic_flow.py:20, 29-30, 35-40, 67, 104-105, 109-111, 137, 145, 149-152 | ok | opened |
| Numbers 99.11 (1568/14), 98.98 (16), 89.86 (159; 596 passed, 1 failed, 126 deselected), 74.04 (407; 126 passed, 0 skipped), commands | ok | agree with research/measure.md |
| Board: #514 Ready -> In progress, #374 -> Ready, #377 gets Story, #525 on project with Status Ready, field options Spike/Story/Bug | ok | epic-flow-board-raw.md Q1-Q4; only #374 and #355 are In progress (not re-read live) |
| PR text does not reference #525 | ok | factory/sde/templates/pr_body.md has "Refs #{issue}" only; ticket title says "E9" |
| Script as printed (no GIT_CONFIG line), real backend/pyproject.toml plus the proposed tool sections, real pytest --cov | ok | covered change exit 0; uncovered change, total 97.59, exit 1 "Missing lines 82-83"; total 57.14 exit 2; integration data file missing exit 1 "Couldn't combine"; docs only exit 0 "No lines". Scripts: scratchpad/e2t4-check/run.sh, gate.sh. Venv e2t4-cov/diffcover (coverage 7.17.4, pytest-cov 7.1.0, diff-cover 12.1.1, pytest 9.2.0) |
| Planned ci-backend.yml and ORDER edits keep tests/ci green | ok | applied to a scratch copy (e2t4-check/apply_plan.py): 67 tests OK. check_no_litellm.sh and check_pg_major.sh not run there (need git checkout / Postgres) |
| Pins of job names, pytest-cov, ORDER, epic_flow, ci-backend | ok | own git grep: no unlisted pin that a planned edit breaks. check_pg_major.sh:20 and check_no_litellm.sh:15 read ci-backend.yml; neither depends on the edited text |
| D2: no changes job, no if | ok | decision.md D2; arch 14.3.1 rule 5 |
| arch 14.3 quote and limits marked ASSUMPTION | ok | 14-delivery-workflows.md, 14.3 row ci-backend.yml |
| Ticket type: set stays, missing option, missing field | ok, no contradiction | null field is skipped and printed (Decision 9); whether GitHub returns null or an error is marked Unverified, both end without a wrong write |
| Unproven claims marked | ok | Linux/Actions, artifact path after download, new GraphQL fields, pip-audit, COVERAGE_FILE trap |

## Notes for the plan (not failures)

1. Criterion 2 says "the PR states the value". ship.py writes a fixed body, so Decision 6 relies on docs/ci.md and the commit message. The acceptance check may want the number in the PR text; have the commit message carry "measured 99.11% before the limit" and do not leave it only optional.
2. The Unverified line "version without GIT_CONFIG_* was not run by itself" is now closed for the five cases above.

## Missing

none
