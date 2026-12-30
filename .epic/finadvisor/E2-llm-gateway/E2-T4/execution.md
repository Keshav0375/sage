# E2-T4 execution

## Tests written

sha: 076e774d08dff6b49b95e79a6816ceb527b3b827

Gate tests are in `backend/tests/unit/test_coverage_gate.py` (criterion 1; the last two cover script guards).

| Test | Criterion | Failure seen |
|---|---|---|
| `test_combine_counts_both_jobs` | 1 | FileNotFoundError: `backend/scripts/coverage_gate.sh` missing |
| `test_total_below_limit_fails` | 1 | same |
| `test_uncovered_changed_lines_fail` | 1 | same |
| `test_missing_data_file_fails` | 1 (extra) | same |
| `test_changed_file_missing_from_report_fails` | 1 (extra) | same |
| `tests/ci/test_epic_flow.py::test_order_ends_with_e9` | 3 | `9 != 10` |
| `tests/ci/test_epic_flow.py::test_ticket_type_from_label` | 4 | AttributeError: `epic_flow` has no `ticket_type` |
| `tests/ci/test_ci_workflow.py::test_installs_come_from_lock_files` (tuple only) | 5 | `job backend-coverage not found` |

Fixture proof: with a temporary copy of the script and the `[tool.coverage]` config from plan.md, diff-cover 12.1.1
from a scratch venv and `COVERAGE_FILE` set on the outer run, the five gate tests gave 5 passed. Both were removed
before the commit. `ruff check` and `ruff format --check` are clean on the new file.
