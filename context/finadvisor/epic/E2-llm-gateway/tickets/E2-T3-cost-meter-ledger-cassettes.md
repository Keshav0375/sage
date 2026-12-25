---
key: "E2-T3"
title: "Cost meter, llm_ledger appends and OpenAI replay cassettes"
epic: "E2"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E2-T2"]
arch_refs: ["deep-dive/09-observability.md#95-spend-control", "deep-dive/09-observability.md#99-failure-modes", "deep-dive/12-ai-system.md#123-model-routing-d2-d31-adr-043-adr-055", "deep-dive/12-ai-system.md#129-cost-and-latency-per-request-estimate-d31-d36", "deep-dive/12-ai-system.md#121-components-and-interfaces", "decision-logs.md#adr-055-models-openai-with-ollama-for-local-use"]
issue: {"repo":"Keshav0375/FinAdvisor","number":382,"id":7043462203,"node_id":"I_kwDOSfd6OM8AAAABo9K0Ow","url":"https://github.com/Keshav0375/FinAdvisor/issues/382"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
Price every model call, append it to `llm_ledger` inside the Kong transport (chat, embeddings, rerank), and commit the OpenAI cassettes that CI replays with no live call.

## Description
The ledger is the spend truth (9.5): `llm_gateway` writes it from each response's `usage`; the $25 stop (E2-T6) reads it. E2-T2 created `backend/src/llm_gateway/` with `KongTransport.stream(role, body)` and `post_json(role, body, timeout_s)`, the only code that calls Kong.

**`prices.py` (new).** USD per 1M tokens (input / cached input / output), with the source URL https://platform.openai.com/docs/pricing and read date 2026-12-24:

| Model | in | cached in | out |
|---|---|---|---|
| `gpt-6.1-terra` | 1.00 | 0.05 | 5.00 |
| `gpt-6-luna` (degrade, aux, rerank) | 0.10 | 0.01 | 0.50 |
| `gpt-6.2-sol` | 2.00 | 0.10 | 10.00 |
| `text-embedding-3-small` | 0.02 | 0.02 | 0 |
| any Ollama tag (role `local`) | 0 | 0 | 0 |

**`meter.py` (new).**
- `cost_usd(provider, model, tokens_in, tokens_cached_in, tokens_out) -> Decimal`. `tokens_in` includes the cached tokens, which are billed only at the cached rate. An unpriced OpenAI model is billed at the `gpt-6.2-sol` rates and logs an error (ASSUMPTION: never undercount).
- `Ledger(sessionmaker)`: `append(provider, model, tokens_in, tokens_out, cost_usd, request_id)` and `month_to_date_usd(now) -> Decimal` (calendar month of the UTC date; E2-T6 uses it).

**Table (exists, no migration):** `llm_ledger(id uuid, ts timestamptz default now(), provider text, model text, tokens_in int, tokens_out int, cost_usd numeric, request_id text)`. There is no `kind`, tenant or cache column. `id` is a new `uuid4`. Only `fa_app` may insert, which is the api's role. `provider` is `openai`, or `ollama` for role `local`. `model` is the model in the request body (not the dated name in the response).

**`transport.py` (change).** `KongTransport(settings, http, ledger)`: `ledger` is required, so no call goes unrecorded. Append once per provider response that carries `usage`:
- `stream`: from the final `usage` chunk (`choices: []`): `prompt_tokens`, `completion_tokens`, `prompt_tokens_details.cached_tokens` (missing = 0). The transport reads it as lines pass through; the adapter keeps parsing the same stream.
- `post_json`: from the JSON `usage` object; embeddings have `prompt_tokens` only, `tokens_out` 0. The rerank call is chat on role `aux` and needs no extra code. A rerank or embed call that returns `usage` and later fails validation is still recorded.
- `request_id`: an optional keyword argument, else the `request_id` bound in structlog contextvars. `gateway.py` passes `GatewayRequest.request_id`. The signatures stay compatible.
- A 2xx stream that ends without `usage` (interrupted, also when the client closes it) appends one row at an upper bound, so the $25 stop never undercounts (ASSUMPTION): `tokens_in` = request body bytes / 3 rounded up, none cached, and `tokens_out` = the request's `max_completion_tokens`. It logs a warning `ledger_usage_missing` with the request id. A provider error answer (4xx, 5xx) appends no row.

**Ledger failure (9.9).** Any append error is caught, logged with request id, model and tokens (no text), and the model call succeeds. No retry queue. The next spend check reads the stored total.

**Cassettes.** `backend/tests/fixtures/cassettes/openai_<case>.json`, served by the existing `replay` fixture (`backend/tests/helpers/http_replay.py`; do not write a second recorder): `openai_answer_cited` (with a `usage` chunk), `openai_answer_insufficient`, `openai_answer_truncated`, `openai_answer_429_then_200`, `openai_answer_500_twice`, `openai_answer_interrupted` (body ends mid-answer with no `finish_reason`), `openai_degrade_cited` (URL `/llm/degrade`). Test base URL `http://localhost:8000/llm`. Replay matches method and URL only, so body assertions use a capturing transport. Record with `REPLAY_RECORD=1` against a local Kong with a real key if there is one; otherwise hand-write them and say "UNVERIFIED (hand-made, not recorded)" in `docs/testing.md` (change). CI has no OpenAI key and makes no live call. The loader refuses files containing `authorization` or `api-key`.

**Other changes:** `backend/tests/test_no_hardcoded_models.py` exempts `prices.py`; update the E2-T2 tests for the new constructor argument; add the new integration file and its test count to `ADDED_INTEGRATION` in `backend/tests/test_service_gate.py`.

Out of scope: the budget stop and ledger export (E2-T6), embed and rerank clients (E2-T11, E2-T12, which record through `post_json`), Langfuse cost (E2-T8), ledger writes by the worker role (needs a grant; E4).

## Acceptance criteria
- [ ] On `gpt-6.1-terra`, 6,100 input tokens of which 1,800 cached, plus 800 output, cost 0.00839 USD; each row of the table above is checked, Ollama is 0 (`backend/tests/llm_gateway/test_prices.py::test_answered_request_cost`, `::test_every_model`).
- [ ] A cassette answer stream, a `post_json` to `embeddings` and one to `aux` each append exactly one row with the right provider, model, tokens, cost and `request_id` (`test_transport_ledger.py::test_stream_and_post_json_append`).
- [ ] `openai_answer_interrupted` appends exactly one row with `tokens_out` 1200 and `tokens_in` equal to body bytes / 3 rounded up, and logs `ledger_usage_missing`; a 500 answer appends none (`test_transport_ledger.py::test_interrupted_stream_upper_bound`).
- [ ] As `fa_app` on the integration Postgres, rows dated last month and this month give a month-to-date of this month only (`backend/tests/integration/test_llm_ledger.py::test_append_and_month_to_date`).
- [ ] With a ledger that raises, all answer events still arrive, the log holds the request id and no answer text (`test_transport_ledger.py::test_append_failure_does_not_fail_call`).
- [ ] All seven cassettes replay under `REPLAY_STRICT=1`, and `grep -il 'authorization\|api-key' backend/tests/fixtures/cassettes` prints nothing (`test_cassettes.py::test_all_replay_offline`).
