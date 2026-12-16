---
key: "E18-T11"
title: "Add release gate, eval-run workflow and deterministic CI gate"
epic: "E18"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E18-T10", "E14-T8"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#136-release-gate", "deep-dive/13-evaluation-and-llmops.md#137-prompt-and-model-versioning-report-format-d17", "deep-dive/13-evaluation-and-llmops.md#139-failure-modes", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#143-pr-ci-d17", "decision-logs.md#adr-050"]
issue: {"repo":"Keshav0375/FinAdvisor","number":417,"id":7043495515,"node_id":"I_kwDOSfd6OM8AAAABo9M2Ww","url":"https://github.com/Keshav0375/FinAdvisor/issues/417"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Compute the release-gate verdict from a report, add the `full` and gate logic of `eval-run`, and enforce the deterministic gate in CI until the judge passes.

## Description
Implements 13.6, the `eval-run` row of 14.5/14.5a and the PR CI rules of 14.3.
- Gate evaluator `backend/src/eval/gate.py`: rows and thresholds from config `CITATION_ACCURACY_MIN=0.95`, `FAITHFULNESS_MIN=0.90`, leaks = 0 (honeytokens), `RECALL_REGRESSION_MAX_PTS=2` vs last release report, judge TPR/TNR >= 0.8 (only when a judge-based metric gates, read from `eval/judge-status.json`), PR smoke green with 0 live calls, gate thresholds committed after any rerank-model change, spend within `budget_usd` (hard stop $25/month). Before the judge passes only the deterministic rows gate (citation accuracy and faithfulness, which need the judge, are reported but not gating). A failed row blocks; verdict written into the report.
- `eval run --suite full --target env`: 400 answers + judge metrics, TTFT; aborts at `budget_usd` (gateway goes retrieval-only).
- Workflow `eval-run` (`workflow_dispatch` and `workflow_call`; inputs `env_id`, `suite` smoke/ladder/full/judge-calib, `arms`, `budget_usd`, `llm_mode` live/replay; role eval-rw via OIDC): runs the suite against the env URL, writes `evals/<run_id>/report.json` to bootstrap S3, Langfuse dataset run, git job summary; red job on gate failure; env stays up until TTL.
- `model_retirement_days` check: fails the run when a pinned model id is within the configured days of its retirement date (shared with the supply-chain job).
- CI: the `eval-smoke` job stays the only eval PR gate (deterministic). A PR that changes a prompt without refreshed cassettes fails (hash mismatch, E18-T1).
Out of scope: Terraform/OIDC roles (E14), online scoring (E18-T12).

## Acceptance criteria
- [ ] Given reports crafted to miss exactly one row each (citation 0.94, faithfulness 0.89, one leak, recall drop 2.5 pts, spend over budget), when the gate runs, then each fails alone with that row named (`backend/tests/eval/test_gate.py::test_each_row_blocks`, parametrised); a passing report passes.
- [ ] Given `judge_passed: false`, when the gate runs, then judge-dependent rows are reported but do not gate and the verdict uses deterministic rows only (`test_gate.py::test_deterministic_only_before_judge`).
- [ ] Given a pinned model id 10 days from retirement and a 30-day window, when the check runs, then it exits non-zero (`backend/tests/eval/test_model_retirement.py::test_within_window_fails`).
- [ ] Given a live run whose spend reaches `budget_usd`, when the next call is attempted, then the run aborts and the report records `aborted: budget` (`backend/tests/eval/test_full_run.py::test_budget_abort`).
- [ ] Given `.github/workflows/eval-run.yml`, when linted with actionlint, then exit 0 and the inputs are exactly `env_id`, `suite`, `arms`, `budget_usd`, `llm_mode` (`backend/tests/eval/test_workflow_contract.py::test_eval_run_inputs`).
