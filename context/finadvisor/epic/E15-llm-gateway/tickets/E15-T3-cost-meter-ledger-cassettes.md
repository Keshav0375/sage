---
key: "E15-T3"
title: "Cost meter, llm_ledger appends and record/replay cassettes"
epic: "E15"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E15-T2", "E16-T2"]
arch_refs: ["deep-dive/09-observability.md#95-spend-control", "deep-dive/12-ai-system.md#129-cost-and-latency-per-request-estimate-proposal-b-section-3", "deep-dive/12-ai-system.md#121-components-and-interfaces", "decision-logs.md#adr-051", "decision-logs.md#adr-043"]
issue: {"repo":"Keshav0375/FinAdvisor","number":382,"id":7043462203,"node_id":"I_kwDOSfd6OM8AAAABo9K0Ow","url":"https://github.com/Keshav0375/FinAdvisor/issues/382"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Compute the cost of every provider call from a price table, append it to the `llm_ledger` table, and ship the recorded Anthropic cassettes that PR CI replays with zero live calls.

## Description
Why: 9.5 says "Ledger: Postgres table `llm_ledger` in the env, appended by `llm_gateway` after every provider call (Anthropic and Voyage, tokens and cost from the price table). No DynamoDB." The hard stop (T6) and `eval-run budget_usd` read it.

Build in `backend/src/llm_gateway/`:
1. `pricing.py`: price table in a checked-in `pricing.yaml` (per MTok): Sonnet 5.5 $2 in / $10 out, cache read 0.05x of input, cache write multiplier from `docs/spikes/S-C1.md` (12.9 marks it UNCONFIRMED until then), Haiku 5.5 rates and Voyage rates read from the S-C1 / S-V1 results or the provider pages (put the source URL and date in the file). `cost_usd(model, usage) -> Decimal`.
2. `ledger.py`: `append(request_id, tenant_id, provider, model, tokens_in, tokens_out, cache_read, cache_write, cost_usd, prompt_version, ts)` into `llm_ledger` (table from E16-T2; this ticket does not change its schema; any column the table lacks goes to Questions). The gateway appends one row per provider call from the `usage` event, with no text content, through the app DB role. A failed append logs and never fails the request (a retry queue is out of scope).
3. `month_to_date_usd(now) -> Decimal` for T6.
4. Cassettes: a `record` pytest option (E0-T15 `REPLAY_RECORD=1`, refused in CI) that records Anthropic streams to `backend/tests/fixtures/cassettes/llm/*.yaml` with `x-api-key` and `authorization` headers scrubbed. Commit cassettes for: cited answer, sentinel refusal, 529 then 200, 529 twice, mid-stream failure, Haiku degrade answer. Reuse the E0-T15 `replay` fixture; do not write a second recorder. ASSUMPTION: the E0-T15 helper intercepts httpx (the Anthropic SDK transport); if not, extend it in this ticket and say so in the PR.

Out of scope: Voyage call sites (E16-T5 appends through `ledger.append`), the budget guard (T6), S3 export (T6), the cassette set for the 40-fixture smoke (E18-T1).

## Acceptance criteria
- [ ] Given a usage of 1,800 cached-read, 4,300 fresh input and 450 output tokens on Sonnet 5.5, when `cost_usd` runs, then it equals the 12.9 arithmetic (about 0.0002 + 0.0086 + 0.0045 = 0.0133 USD, within 1e-4) (`backend/tests/llm_gateway/test_pricing.py::test_answered_request_cost`).
- [ ] Given a `usage` event, when the gateway finishes a stream against the integration Postgres, then one `llm_ledger` row exists with the right tokens, cost, `request_id`, `tenant_id` and no text column filled (`tests/integration/test_ledger.py::test_one_row_per_call`).
- [ ] Given ledger rows dated this and last month, when `month_to_date_usd` runs, then only this month is summed (`test_ledger.py::test_month_to_date_boundary`).
- [ ] Given the ledger insert raises, when a stream completes, then the answer events are still delivered and an error is logged (`test_ledger.py::test_append_failure_does_not_fail_request`).
- [ ] Given `grep -ril "x-api-key\|sk-ant" backend/tests/fixtures/cassettes/llm`, then it prints nothing, and all six cassettes replay under `REPLAY_STRICT=1` with 0 network calls (`test_cassettes.py::test_all_cassettes_replay_offline`).
