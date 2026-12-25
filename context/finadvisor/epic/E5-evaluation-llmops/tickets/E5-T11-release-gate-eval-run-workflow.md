---
key: "E5-T11"
title: "Add release gate, eval-run workflow and deterministic CI gate"
epic: "E5"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E5-T10", "E7-T8"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#136-release-gate", "deep-dive/13-evaluation-and-llmops.md#137-prompt-and-model-versioning-report-format-d17", "deep-dive/13-evaluation-and-llmops.md#139-failure-modes", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#143-pr-ci-d17", "deep-dive/09-observability.md#95-spend-control", "decision-logs.md#adr-050-evaluation-four-arm-ladder-judge-gate-harness"]
issue: {"repo":"Keshav0375/FinAdvisor","number":417,"id":7043495515,"node_id":"I_kwDOSfd6OM8AAAABo9M2Ww","url":"https://github.com/Keshav0375/FinAdvisor/issues/417"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
Compute the release-gate verdict from a report, add the `full` and gate logic of `eval-run`, and enforce the deterministic gate in CI until the judge passes.

## Description
Implements 13.6, the `eval-run` row of 14.5/14.5a and the PR CI rules of 14.3.
- Gate evaluator `backend/src/eval/gate.py`: rows and thresholds from config `CITATION_ACCURACY_MIN=0.95`, `FAITHFULNESS_MIN=0.90`, leaks = 0 (honeytokens), `RECALL_REGRESSION_MAX_PTS=2` vs last release report, judge TPR/TNR >= 0.8 (only when a judge-based metric gates, read from `eval/judge-status.json`), PR smoke green with 0 live calls, gate thresholds committed after any rerank-model change, spend within `budget_usd` (hard stop $25/month). Before the judge passes only the deterministic rows gate (citation accuracy and faithfulness, which need the judge, are reported but not gating). A failed row blocks; verdict written into the report.
- `eval run --suite full --target env`: 400 answers + judge metrics, TTFT; aborts at `budget_usd` (gateway goes retrieval-only).
- Workflow `eval-run` (`workflow_dispatch` and `workflow_call`; inputs `env_id`, `suite` smoke/ladder/full/judge-calib, `arms`, `budget_usd`, `llm_mode` live/replay; role eval-rw via OIDC): runs the suite against the env URL, writes `evals/<run_id>/report.json` to bootstrap S3, Langfuse dataset run, git job summary; red job on gate failure; env stays up until TTL.
- `model_retirement_days` check: fails the run when a pinned model id is within the configured days of its retirement date (shared with the supply-chain job).
- Runner Kong: the workflow starts the Kong container with `KONG_OFFLINE_ROUTE_ENABLED=true` and `OPENAI_API_KEY` from GitHub environment secrets (Kong only). All judge calls go through it: `gpt-6.2-sol` on `/llm/offline` for calibration, the calibrated judge's route otherwise. The `eval-probe` run-task sidecar serves only retrieval, rerank and answer calls and keeps the flag `false`. PR CI gets no `OPENAI_API_KEY`.
- Runner spend: the runner's gateway writes one row per call with the `LLM_LEDGER_FILE` sink of E5-T3 (row format of the E2-T6 export). An `if: always()` step uploads the file to `ledger/runner/<YYYY-MM>/<run_id>.jsonl` in the persist bucket, also when the run aborts or fails. The last step, also `if: always()`, runs `ecs run-task` of the api image with `python -m src.llm_gateway.ledger_export import --bucket $PERSIST_BUCKET --key <that key>`. The import is idempotent on row id, so the rows land in `llm_ledger` once and the $25 stop sees them. It runs on the `ledger-import` task definition of E7-T8 as `fa_app`, which already has `SELECT, INSERT` on `llm_ledger` (migration 0003), so this ticket adds no grant and no migration.
- `fa_eval` ledger grant: this is the first ticket whose `eval-probe` run-task makes live calls, and `llm_gateway` writes their spend as `fa_eval`, which migration 0003 lets only read `llm_ledger`. A new migration adds the single write of arch 05 (ASSUMPTION there, 10.2): `GRANT INSERT ON llm_ledger TO fa_eval` plus the INSERT policy (FORCE RLS). Update the expected grants in `backend/tests/integration/test_rls_roles.py`.
- Limit: until the import runs, the live $25 stop does not see runner spend; `budget_usd` caps each run.
- CI: the `eval-smoke` job stays the only eval PR gate (deterministic). A PR that changes a prompt without refreshed cassettes fails (hash mismatch, E5-T1).
Out of scope: Terraform/OIDC roles (E7), online scoring (E5-T12).

## Acceptance criteria
- [ ] Given reports crafted to miss exactly one row each (citation 0.94, faithfulness 0.89, one leak, recall drop 2.5 pts, spend over budget), when the gate runs, then each fails alone with that row named (`backend/tests/eval/test_gate.py::test_each_row_blocks`, parametrised); a passing report passes.
- [ ] Given `judge_passed: false`, when the gate runs, then judge-dependent rows are reported but do not gate and the verdict uses deterministic rows only (`test_gate.py::test_deterministic_only_before_judge`).
- [ ] Given a pinned model id 10 days from retirement and a 30-day window, when the check runs, then it exits non-zero (`backend/tests/eval/test_model_retirement.py::test_within_window_fails`).
- [ ] Given a live run whose spend reaches `budget_usd`, when the next call is attempted, then the run aborts and the report records `aborted: budget` (`backend/tests/eval/test_full_run.py::test_budget_abort`).
- [ ] Given `.github/workflows/eval-run.yml`, when linted with actionlint, then exit 0 and the inputs are exactly `env_id`, `suite`, `arms`, `budget_usd`, `llm_mode` (`backend/tests/eval/test_workflow_contract.py::test_eval_run_inputs`).
- [ ] Given a `judge-calib` run with stubbed Kong and no database, when it makes N judge calls, then the spend file has N rows in the E2-T6 export format (`backend/tests/integration/test_runner_ledger_file.py::test_eval_run_rows`).
- [ ] Given `eval-run.yml`, when parsed, then the upload step and the final import step have `if: always()`, the upload key is `ledger/runner/<YYYY-MM>/<run_id>.jsonl`, and the import is an `ecs run-task` of the api image running `python -m src.llm_gateway.ledger_export import` with that key (`backend/tests/eval/test_workflow_contract.py::test_eval_run_runner_spend`).
- [ ] Given a run aborted at `budget_usd` or failed mid-way, then the rows written so far are in the file and are uploaded (`backend/tests/eval/test_full_run.py::test_spend_file_kept_on_abort`).
- [ ] Given an uploaded file (moto S3), when `import` runs twice, then month-to-date rises by the file total exactly once (`backend/tests/integration/test_runner_ledger_file.py::test_import_idempotent`).
- [ ] Given a migrated DB, when `import` runs connected as `fa_app`, then the rows are in `llm_ledger` (`backend/tests/integration/test_runner_ledger_file.py::test_import_as_fa_app`).
- [ ] Given a migrated DB, when connected as `fa_eval`, then an `INSERT` into `llm_ledger` succeeds, `UPDATE` and `DELETE` on it are refused, and no other table grants `fa_eval` INSERT, UPDATE or DELETE (`backend/tests/integration/test_rls_roles.py::test_fa_eval_only_write_is_llm_ledger`).
