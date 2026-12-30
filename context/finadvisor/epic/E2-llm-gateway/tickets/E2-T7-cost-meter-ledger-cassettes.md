---
key: "E2-T7"
title: "Cost meter, llm_ledger appends and OpenAI replay cassettes"
type: "story"
epic: "E2"
repo: "FinAdvisor"
size: "S"
status: "done"
depends_on: ["E2-T6"]
arch_refs: ["deep-dive/09-observability.md#95-spend-control", "deep-dive/09-observability.md#99-failure-modes", "deep-dive/12-ai-system.md#123-model-routing-d2-d31-adr-043-adr-055", "deep-dive/12-ai-system.md#129-cost-and-latency-per-request-estimate-d31-d36", "deep-dive/12-ai-system.md#121-components-and-interfaces", "decision-logs.md#adr-055-models-openai-with-ollama-for-local-use", "deep-dive/05-data-model-and-storage.md#53-tables", "deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-d37-adr-044-adr-057", "decision-logs.md#adr-062-budget-per-tenant-with-reservations"]
issue: {"repo":"Keshav0375/FinAdvisor","number":382,"id":7043462203,"node_id":"I_kwDOSfd6OM8AAAABo9K0Ow","url":"https://github.com/Keshav0375/FinAdvisor/issues/382"}
branch: "feat/E2-T7-cost-meter-ledger-cassettes"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/542"
updated: "2026-12-27"
---
## Summary
Price every model call, append it to `llm_ledger` inside the Kong transport (chat, embeddings, rerank), and commit the OpenAI cassettes that CI replays with no live call.

## Description
The ledger is the spend truth (9.5): `llm_gateway` writes it from each response's `usage`; the tenant budgets (E2-T13) settle each turn from it. Arch 05 5.3: "`llm_ledger` ... `tenant_id`, `turn_id`, `month` (copied from the reservation), `estimated`". Arch 12.4: "The gateway reads `usage.prompt_tokens_details.cache_write_tokens` ... the ledger prices cache writes". E2-T6 created `backend/src/llm_gateway/` with `KongTransport.stream(role, body)` and `post_json(role, body, timeout_s)`, the only code that calls Kong.

**`prices.py` (new).** USD per 1M tokens with the source URL https://platform.openai.com/docs/pricing and read date 2026-12-24. A cache write is billed at 1.25x the input price (decision-v3.2 section 1, row 21):

| Model | in | cached in | cache write | out |
|---|---|---|---|---|
| `gpt-6.1-terra` | 1.00 | 0.05 | 1.25 | 5.00 |
| `gpt-6-luna` (degrade, aux, rerank) | 0.10 | 0.01 | 0.125 | 0.50 |
| `gpt-6.2-sol` | 2.00 | 0.10 | 2.50 | 10.00 |
| `text-embedding-3-small` | 0.02 | 0.02 | 0.02 | 0 |

**`meter.py` (new).**
- `cost_usd(provider, model, tokens_in, tokens_cached_in, tokens_cache_write, tokens_out) -> Decimal`. `tokens_in` includes the cached and the cache-write tokens; each is billed only at its own rate (ASSUMPTION: OpenAI counts cache writes inside `prompt_tokens`). An unpriced OpenAI model is billed at the `gpt-6.2-sol` rates and logs an error (ASSUMPTION: never undercount).
- `Ledger(sessionmaker)`: `append(provider, model, tokens_in, tokens_out, cost_usd, request_id, tenant_id=None, turn_id=None, month=None, estimated=False)`. `month=None` means the first day of the UTC month of `ts`. There is no spend total here: budgets are E2-T13.

**Table and migration.** `llm_ledger` exists with `id uuid, ts timestamptz default now(), provider text, model text, tokens_in int, tokens_out int, cost_usd numeric, request_id text`. This ticket owns one Alembic migration (the next free migration number in `backend/migrations/versions/`) that adds exactly four columns and nothing else: `tenant_id uuid NULL`, `turn_id uuid NULL` (ASSUMPTION: nullable, for calls made outside a turn), `month date NOT NULL` (backfill existing rows from `ts` in UTC, then set NOT NULL) and `estimated boolean NOT NULL DEFAULT false`. No new grant or policy: the table keeps today's policy (arch 05 5.4), and only `fa_app` may insert. Update `backend/tests/test_migrations.py` if it pins the head. `id` is a new `uuid4`. `provider` is `openai`. `model` is the model in the request body (not the dated name in the response). There is no column for cache-write tokens; they are only priced into `cost_usd`.

**`transport.py` (change).** `KongTransport(settings, http, ledger)`: `ledger` is required, so no call goes unrecorded. Append once per provider response that carries `usage`:
- `stream`: from the final `usage` chunk (`choices: []`): `prompt_tokens`, `completion_tokens`, `prompt_tokens_details.cached_tokens` and `prompt_tokens_details.cache_write_tokens` (missing = 0). The transport reads it as lines pass through; the adapter keeps parsing the same stream.
- `post_json`: from the JSON `usage` object; embeddings have `prompt_tokens` only, `tokens_out` 0. The rerank call is chat on role `aux` and needs no extra code. A rerank or embed call that returns `usage` and later fails validation is still recorded.
- `request_id`: an optional keyword argument, else the `request_id` bound in structlog contextvars. `gateway.py` passes `GatewayRequest.request_id`. The signatures stay compatible.
- `tenant_id` and `turn_id` reach the transport the same way: an optional keyword argument, else the value bound in structlog contextvars (else NULL). `gateway.py` passes them from `GatewayRequest`. The embed and rerank clients need no new parameter.
- `month`: an optional keyword argument, else `budget_month` (ISO date) bound in structlog contextvars (E2-T13 binds the reservation's month), else the first day of the UTC month of `ts`.
- A 2xx stream that ends without `usage` (interrupted, also when the client closes it) appends one row with `estimated=true` at an upper bound, so a tenant budget never undercounts (ASSUMPTION): `tokens_in` = request body bytes / 3 rounded up, all priced as cache writes, and `tokens_out` = the request's `max_completion_tokens`. It logs a warning `ledger_usage_missing` with the request id. A provider error answer (4xx, 5xx) appends no row.

**Ledger failure (9.9).** Any append error is caught, logged with request id, model and tokens (no text), and the model call succeeds. No retry queue. E2-T13 adds an `estimated` row for the missing part when the turn settles.

**Cassettes.** `backend/tests/fixtures/cassettes/openai_<case>.json`, served by the existing `replay` fixture (`backend/tests/helpers/http_replay.py`; do not write a second recorder): `openai_answer_cited` (with a `usage` chunk), `openai_answer_insufficient`, `openai_answer_truncated`, `openai_answer_429_then_200`, `openai_answer_500_twice`, `openai_answer_interrupted` (body ends mid-answer with no `finish_reason`), `openai_degrade_cited` (URL `/llm/degrade`). Test base URL `http://localhost:8000/llm`. Replay matches method and URL only, so body assertions use a capturing transport. Hand-write them from the E2-T6 request and response shapes and say "UNVERIFIED (hand-made, not recorded)" in `docs/testing.md` (change). CI has no OpenAI key and makes no live call. The loader refuses files containing `authorization` or `api-key`.

**Other changes:** `backend/tests/test_no_hardcoded_models.py` exempts `prices.py`; update the E2-T6 tests for the new constructor argument; add the new integration file and its test count to `ADDED_INTEGRATION` in `backend/tests/test_service_gate.py`.

Out of scope: budgets, the budget tables and ledger export (E2-T13), embed and rerank clients (E2-T8, E2-T9, which record through `post_json`), Langfuse cost (E2-T15), ledger grants for `fa_worker` and `fa_eval` (E2-T13). Live run with real OpenAI, also to record the cassettes: E9-T1.

## Tests
- Unit: `backend/tests/llm_gateway/test_prices.py`, `test_transport_ledger.py`, `test_cassettes.py` (same folder)
- Integration: `backend/tests/integration/test_llm_ledger.py`

## Acceptance criteria
- [ ] On `gpt-6.1-terra`, 6,100 input tokens of which 1,800 cached, plus 800 output, cost 0.00839 USD; the same call with the 1,800 written to the cache instead costs 0.01055 USD; each row of the table above is checked (`backend/tests/llm_gateway/test_prices.py::test_answered_request_cost`, `::test_cache_write_price`, `::test_every_model`).
- [ ] A cassette answer stream, a `post_json` to `embeddings` and one to `aux` each append exactly one row with the right provider, model, tokens, cost and `request_id` (`test_transport_ledger.py::test_stream_and_post_json_append`).
- [ ] `openai_answer_interrupted` appends exactly one row with `tokens_out` 1200 and `tokens_in` equal to body bytes / 3 rounded up and `estimated` true, and logs `ledger_usage_missing`; a 500 answer appends none (`test_transport_ledger.py::test_interrupted_stream_upper_bound`).
- [ ] As `fa_app` on the migrated integration Postgres, a row appended with `tenant_id`, `turn_id` and a given `month` reads back the same; with no `month` it gets the first day of the UTC month of `ts`; with no ids they are NULL and `estimated` is false (`backend/tests/integration/test_llm_ledger.py::test_append_new_columns`). `tenant_id` and `turn_id` bound only in contextvars reach the row of a `post_json` to `embeddings` (`test_transport_ledger.py::test_ids_from_contextvars`).
- [ ] With a ledger that raises, all answer events still arrive, the log holds the request id and no answer text (`test_transport_ledger.py::test_append_failure_does_not_fail_call`).
- [ ] All seven cassettes replay under `REPLAY_STRICT=1`, and `grep -il 'authorization\|api-key' backend/tests/fixtures/cassettes` prints nothing (`test_cassettes.py::test_all_replay_offline`).
- [ ] An unpriced OpenAI model costs what `gpt-6.2-sol` costs for the same tokens and logs an error (`test_prices.py::test_unpriced_model_billed_as_sol`).
