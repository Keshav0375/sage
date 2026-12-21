---
key: "E2-T6"
title: "Budget guard: $25/month hard stop on live calls, ledger export to persist bucket"
epic: "E2"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E2-T3"]
arch_refs: ["deep-dive/09-observability.md#95-spend-control", "deep-dive/12-ai-system.md#123-model-routing-d2-adr-043", "deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9", "decision-logs.md#adr-051", "decision-logs.md#adr-043"]
issue: {"repo":"Keshav0375/FinAdvisor","number":383,"id":7043463130,"node_id":"I_kwDOSfd6OM8AAAABo9K32g","url":"https://github.com/Keshav0375/FinAdvisor/issues/383"}
branch: null
pr: null
updated: "2026-12-20"
---
## Summary
Make the gateway return retrieval-only once month-to-date LLM plus embed spend reaches `LLM_MONTHLY_HARD_STOP_USD` (25), and export and re-import the ledger through the bootstrap S3 bucket so the month total survives env-down.

## Description
Why: "Hard stop: month-to-date ledger >= USD 25 makes `llm_gateway` return retrieval-only (stage 9 of 12.2)" and "Export: env-down step 1 writes the ledger rows (and the Langfuse unit counter) to the bootstrap S3 bucket; env-up preflight reads that S3 object, so month-to-date spans environments" (9.5). Preflight itself (fails at ledger MTD >= USD 20) is an E7/E8 workflow; this ticket supplies the callable.

Build in `backend/src/llm_gateway/`:
1. `budget.py`: `BudgetGuard.check()` runs before any provider call (stage 9, before the concurrency slot): reads `month_to_date_usd` (T3) plus the imported prior-env total; at or above `LLM_MONTHLY_HARD_STOP_USD=25` the gateway emits `degraded retrieval_only` and `done` with no network call. Cache the MTD for 5 s to keep the check inside the 2 / 10 ms stage budget. Offline eval takes `budget_usd` and aborts at it: expose `BudgetGuard(limit_usd=...)` for E5.
2. `ledger_export.py` and a CLI `python -m llm_gateway.ledger_export export|import --bucket $PERSIST_BUCKET --key ledger/<YYYY-MM>.jsonl`. `export` writes this month's rows (and a placeholder slot for the Langfuse unit counter that E8-T5 fills); `import` loads them into `llm_ledger`, idempotent on a row id, so repeated env-up runs do not double count. Boto3 with the task role (`boto3` and dev `moto` may already be added by E1-T5; if not, add them to `backend/pyproject.toml` and the lockfile here); no new AWS resources (the bucket is E7).
3. A `mtd` command printing the total for the preflight to call (exit 0 below 20, exit 3 at or above, matching the 9.5 threshold).

Out of scope: the AWS Budgets API check and the 6-month account-end check (E7 preflight), Langfuse counter content (E8-T5), Voyage call sites.

## Acceptance criteria
- [ ] Given ledger rows summing to 24.99 USD, when a request streams, then it is served live; given 25.00, then the stream is `degraded retrieval_only` + `done` and the Anthropic adapter is never called (`backend/tests/llm_gateway/test_budget.py::test_hard_stop_at_25`, `::test_below_stop_is_live`).
- [ ] Given `LLM_MONTHLY_HARD_STOP_USD=5`, then the stop moves to 5 (`test_budget.py::test_threshold_from_config`).
- [ ] Given `export` then `import` into an empty DB (moto S3), then month-to-date equals the exported total, and a second `import` leaves it unchanged (`tests/integration/test_ledger_export.py::test_roundtrip_idempotent`).
- [ ] Given MTD 21 USD, when `mtd` runs, then it exits 3; given 19.99 it exits 0 (`test_ledger_export.py::test_mtd_exit_codes`).
- [ ] Given `BudgetGuard(limit_usd=1)` and 1.00 USD spent, then the eval-style call raises `BudgetExceeded` (`test_budget.py::test_eval_budget_aborts`).
