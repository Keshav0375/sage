---
key: "E2-T6"
title: "Stop paid model calls at $25 a month and export the ledger"
epic: "E2"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E2-T3", "E2-T4", "E2-T11", "E2-T12"]
arch_refs: ["deep-dive/09-observability.md#95-spend-control", "deep-dive/09-observability.md#921-config-keys", "deep-dive/12-ai-system.md#123-model-routing-d2-d31-adr-043-adr-055", "deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9"]
issue: {"repo":"Keshav0375/FinAdvisor","number":383,"id":7043463130,"node_id":"I_kwDOSfd6OM8AAAABo9K32g","url":"https://github.com/Keshav0375/FinAdvisor/issues/383"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
Once month-to-date spend in `llm_ledger` reaches `LLM_MONTHLY_HARD_STOP_USD`, requests are served retrieval-only, and the ledger can be exported to and imported from the persist bucket.

## Description
Arch (09 9.5): "Hard stop: month-to-date ledger >= USD 25 makes `llm_gateway` return retrieval-only ... Export: env-down step 1 writes the ledger rows ... env-up preflight reads that S3 object, so month-to-date spans environments." Spend includes embed and rerank calls; they are already in the ledger because E2-T11 and E2-T12 send through the transport. Paths are relative to the FinAdvisor repo.

**Budget guard** (new `backend/src/llm_gateway/budget.py`; change `transport.py`, `gateway.py`)
- `BudgetGuard(limit_usd, spent)`: `check()` raises `BudgetExceeded` when `spent()` >= `limit_usd`. The app's guard uses the month-to-date sum of `llm_ledger` for the current UTC month (the function in `meter.py`, E2-T3; add it there if missing), cached 5 s.
- `class BudgetExceeded(httpx.HTTPError)`: `EmbedClient` and `LunaRerankClient` already catch `httpx.HTTPError`, so they need no change.
- `KongTransport.stream` and `post_json` call `check()` before any HTTP for every role except `local` ($0). So at the stop: no embed (full-text only), no rerank (RRF order), no answer call. ASSUMPTION: no paid call at all, embed and rerank included (reading of 12.3 "live calls" and D24).
- `LLMGateway.stream` calls `check()` first, before the concurrency slot and the breaker (12.2 stage 9), except for role `local`, and turns `BudgetExceeded` into `degraded(reason="retrieval_only")`, `done(stop_reason="retrieval_only")`; no `delta`, no retry, no breaker count. E2-T4 sends the passages.
- If the ledger cannot be read, use the last good value; with none, let the call pass and log `budget_check_failed` (ASSUMPTION: arch 09 9.9 only says the next call still checks the stored total).
- E5 reuses the class with its own `limit_usd` (`budget_usd`) and `spent` function.

**Export** (new `backend/src/llm_gateway/ledger_export.py`, run from `backend/` as `python -m src.llm_gateway.ledger_export`)
- Row format: one JSON object per line with exactly `id, ts, provider, model, tokens_in, tokens_out, cost_usd, request_id` (`ts` ISO 8601 UTC, `cost_usd` a decimal string). E5-T11 reuses it. No other lines.
- `export [--bucket B] [--key K]`: this UTC month's rows; defaults `PERSIST_BUCKET` and `ledger/<YYYY-MM>.jsonl`. If the object already exists, merge with it by `id`, so a fresh env without an import never lowers the total (ASSUMPTION).
- `import [--bucket B] [--key K]`: insert into `llm_ledger`, `ON CONFLICT (id) DO NOTHING`. The whole file is checked before any insert; a bad line fails with exit 1.
- `mtd [--bucket B] [--key K]`: no database; prints the sum of `cost_usd` in the object; exit 0 below `PREFLIGHT_LEDGER_MAX_USD`, exit 3 at or above; a missing object is 0; any other error exits 1.
- Uses `boto3` (already a dependency) with the default credential chain; bucket creation is E7.

**Config** (`backend/src/config.py`, `.env.example`, `docker-compose.yml` `x-backend-env`)
- `LLM_MONTHLY_HARD_STOP_USD=25` (> 0) and `PREFLIGHT_LEDGER_MAX_USD=20` (> 0; key name is an arch ASSUMPTION). Both have defaults. Reuse either field if an earlier ticket added it.

The criteria that use `/v1/chat` build on E2-T4.

Keep: the export needs no AWS account locally; tests use `moto`. Tests in `backend/tests/llm_gateway/test_budget.py` and `backend/tests/integration/test_ledger_export.py`; add the integration count to `ADDED_INTEGRATION` in `backend/tests/test_service_gate.py`.

Out of scope: AWS Budgets API and account-age preflight checks (E7), the Langfuse unit counter (E8-T5 stores it in its own object), the `llm_spend_mtd_usd` metric (E8), runner spend (E5-T11).

## Acceptance criteria
- [ ] Given ledger rows of 24.99 USD the request is served live; given 25.00 (including one embed and one rerank row) the events are `degraded retrieval_only`, `done`, and a capturing transport saw no HTTP request (`test_budget.py::test_hard_stop_at_25`, `::test_below_stop_is_live`).
- [ ] With the ledger at 25 USD, `POST /v1/chat` over seeded chunks streams `degraded retrieval_only`, the passages and `done`, with no HTTP request to Kong (`backend/tests/integration/test_ledger_export.py::test_chat_at_hard_stop`).
- [ ] At the stop, `embed` raises `EmbedUnavailable`, `rerank_passages` returns RRF order degraded, and a `local` call still goes out (`test_budget.py::test_paid_roles_blocked`).
- [ ] `LLM_MONTHLY_HARD_STOP_USD=5` moves the stop to 5; last month's rows do not count (`test_budget.py::test_threshold_and_month`).
- [ ] `BudgetGuard(limit_usd=1, spent=lambda: Decimal("1"))` raises `BudgetExceeded` (`test_budget.py::test_custom_limit_aborts`).
- [ ] Export then import into an empty database (moto S3) gives the same month total and exact row keys; a second import and a second export change nothing (`test_ledger_export.py::test_roundtrip_idempotent`); a bad line imports nothing (`::test_bad_line`).
- [ ] `mtd` exits 3 at 21 USD, 0 at 19.99 and 0 with no object (`test_ledger_export.py::test_mtd_exit_codes`).
