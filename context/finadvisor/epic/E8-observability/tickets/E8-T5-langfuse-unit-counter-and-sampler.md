---
key: "E8-T5"
title: "Langfuse unit counter and sampler for the Hobby budget"
type: "story"
epic: "E8"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E0-T8", "E5-T12"]
arch_refs: ["deep-dive/09-observability.md#93-langfuse-hobby-and-unit-budget", "deep-dive/09-observability.md#921-config-keys", "deep-dive/09-observability.md#99-failure-modes", "deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "decision-logs.md#adr-051-observability-and-spend-control-on-aws", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "deep-dive/10-open-questions.md#102-unverified-facts-carried-from-proposal-b-unconfirmed", "decision-logs.md#adr-066-production-delivery-alarms-and-load-tests"]
issue: {"repo":"Keshav0375/FinAdvisor","number":430,"id":7043508101,"node_id":"I_kwDOSfd6OM8AAAABo9NnhQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/430"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Count Langfuse units per trace, model call (the generation that `langfuse-tracer` sends) and score, persist the month counter in Postgres, degrade sending in the 9.3 order near the cap, and sample traces by a hash of the trace id.

## Description
Why: "Client-side unit counter and sampler in the wrapper: counts units per trace, generation and score; the month counter is kept in a Postgres row and exported with the ledger so it survives env-down (ASSUMPTION; reset by month)." "Degrade order when the counter passes a soft line (value to set): drop online judge scoring first, then generation detail on cache hits, then non-error traces; error and refusal traces are kept; at the cap the wrapper stops sending and logs `langfuse_cap`." (9.3). Config: `LANGFUSE_UNIT_CAP=50000`, `EVAL_SAMPLE_RATE=0.05`.

Build in `backend/src/observability/langfuse_budget.py`, called by the wrapper from E0-T8:
1. `UnitCounter`: increments on each trace and score the wrapper sends, and by one for each model call `llm_gateway` sends through Kong (plugin generations count toward the cap; one unit per call is an ASSUMPTION, 9.3); month key from UTC date; stored in one row of the existing table `langfuse_usage(month date primary key, first day of the month; units bigint)` (migration 0002; 0003 already grants `SELECT, INSERT, UPDATE` to `fa_app`, which the api and the `ledger-import` task use; arch 05). The worker runs as `fa_worker` (online judge scores, ingest), so add a migration that grants `SELECT, INSERT, UPDATE` on `langfuse_usage` to `fa_worker`. Updated with a batched flush so it is off the request path.
2. `Sampler.allow(kind, is_error_or_refusal, is_cache_hit)`: at `units >= LANGFUSE_SOFT_LINE` (ASSUMPTION default 0.8 x cap) drops online judge scores first, at 0.9 cache-hit generation detail, at 0.95 non-error traces; error and refusal traces always pass until the cap; at the cap everything is dropped and `langfuse_cap` is logged once per month. Drops log `langfuse_drop`; the request is never affected.
3. `export_state()` / `import_state()` returning the counter JSON, consumed by E8-T6, which stores it in its own object in the persist bucket, not in the ledger file.
   The online sampler of E5-T12 asks an injected `unit_budget_ok()`. Supply the counter of 09.3 to it: it returns false when online judge scores are dropped (item 2).

4. Trace sampling (9.3, 6.5): "SDK and Kong plugin sample by the same hash of the trace id". One function `is_sampled(trace_id, rate)` in the same file: `int(sha256(trace_id)[:8], 16) / 2**32 < rate`. Setting `LANGFUSE_TRACE_SAMPLE_RATE` (ASSUMPTION name), default `1.0` (demo: every trace); E8-T16 sets the prod values. An unsampled turn sends nothing from the SDK and adds no units. The turn binds `trace_sample` (the result of `is_sampled`) in the structlog context; `llm_gateway` (E2-T15) then sends `X-FA-Trace-Sample: 1|0` on every `/llm/*` call of the turn, so the plugin keeps the same traces; absent means 1 (jobs). ASSUMPTION: the hash rule also covers error and refusal traces. Sampling runs first, then the degrade order.

Open (TBD in 9.3 and 10.2): how the degrade order and the cap stop the `langfuse-tracer` export. The sampler above acts only on what the wrapper sends, so at the cap the plugin still exports. The arch names no owner of this decision: Keshav decides it before E8 closes (ASSUMPTION) and records it as an ADR-054 addendum in `decision-logs.md`. Do not build a plugin stop before that.

Out of scope: wrapper creation (E0-T8), the `langfuse-tracer` plugin (E2-T15), the online judge (E5), measuring units per request on real traffic.

Live run: E9-T3.

## Tests
- Unit: `backend/tests/observability/test_langfuse_budget.py` (`test_degrade_order`, `test_cap_stops_sending`, `test_failure_isolated`, `test_hash_sampling`, `test_sample_header_matches_sdk`, `test_model_calls_counted`, `test_units_per_turn_under_budget`, `test_online_sampler_wired`)
- Integration: `backend/tests/observability/test_langfuse_budget.py`, Postgres container (`test_persist_and_month_reset`, `test_fa_app_grant`, `test_fa_worker_grant`)

## Acceptance criteria
- [ ] Given a counter at 0.81 x cap, when an online judge score is offered, then `allow` is false while a refusal trace is still allowed; at 0.91 cache-hit detail is refused, at 0.96 non-error traces too (`backend/tests/observability/test_langfuse_budget.py::test_degrade_order`).
- [ ] Given a counter at 0.81 x cap, then the `unit_budget_ok()` that the sampler of E5-T12 gets returns false, and below 0.8 x cap it returns true (`::test_online_sampler_wired`).
- [ ] Given a counter at the cap, when any event is offered, then `allow` is false and `langfuse_cap` is logged once, not per event (`::test_cap_stops_sending`).
- [ ] Given the Langfuse client raises, when a request runs, then it returns normally and `langfuse_drop` is logged (`::test_failure_isolated`).
- [ ] Given a counter restored by `import_state` after a simulated env restart, then the count equals the exported value, and a new month key starts at 0 (`::test_persist_and_month_reset`, Postgres test container).
- [ ] Given rate 0.10 and 10,000 trace ids, then `is_sampled` keeps 10% +/- 1 point and gives the same answer twice for one id; rate 1.0 keeps all (`backend/tests/observability/test_langfuse_budget.py::test_hash_sampling`).
- [ ] Given a stub Kong, when a sampled and an unsampled turn run, then every `/llm/*` call of each carries `X-FA-Trace-Sample: 1` or `0` to match, and the unsampled turn sends nothing from the SDK (`::test_sample_header_matches_sdk`).
- [ ] Given a full turn with every traced step and every model call, through a stub Kong and the stub Langfuse, then the units counted for that turn, model calls included, are at most 100 (the per-request budget) (`backend/tests/observability/test_langfuse_budget.py::test_units_per_turn_under_budget`).
- [ ] Given a turn that makes 3 model calls through a stub Kong, then the counter rises by 3 for those calls, and a cache hit with no model call adds none for calls (`backend/tests/observability/test_langfuse_budget.py::test_model_calls_counted`).
- [ ] Given a migrated DB, when connected as `fa_app`, then `export_state()` and `import_state()` succeed and `DELETE` on `langfuse_usage` is refused (`backend/tests/observability/test_langfuse_budget.py::test_fa_app_grant`).
- [ ] Given a migrated DB, when connected as `fa_worker`, then one flush and `export_state()` succeed and `DELETE` on `langfuse_usage` is refused (`backend/tests/observability/test_langfuse_budget.py::test_fa_worker_grant`).
