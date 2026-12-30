verdict: PASS
sha: f364af575964e6480a1cd5a08f2f843267bd0208

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/llm_gateway/transport.py:206 | `int(body.get("max_completion_tokens", default_out))` covers a missing key but not `null` | `post_json("aux", {"model": "gpt-6-luna", "max_completion_tokens": None}, 5)` with a 2xx reply without `usage`: `TypeError`, `ledger_append_failed`, 0 rows (run). No caller in the diff sends null (`GatewayRequest` requires an int > 0) | `int(body.get("max_completion_tokens") or default_out)` |
| note | backend/src/llm_gateway/transport.py:225-227 | A bad context id or month drops the whole row, not only that field | `budget_month="2026-11"`, a `datetime`, or `tenant_id="t-1"` bound, then a paid `post_json`: 0 rows, one `ledger_append_failed` (run). `tenant_id` bound by `auth/principal.py:129` is a valid UUID string; nothing binds `budget_month` yet | E2-T13 binds an ISO date; or write the row with NULL or the current month when a value does not parse |
| note | backend/src/llm_gateway/transport.py:178-183 | A write still pending at process shutdown is lost without any log | Gated ledger, `post_json` returns after 0.1 s, `asyncio.run` ends: 0 rows, no log event (run). Deferred to E2-T13 (decision.md, "drain the pending ledger writes") | E2-T13: public drain in the app lifespan |
| note | backend/src/llm_gateway/transport.py:88 | No test sends `usage` with non-empty `choices` | Mutation M5 (drop `choices == []`) survives. Today such a reply gives 1 estimated row (364 in, 1200 out) while the `usage` event carries the real 100/20 (run): over-count, as the ticket words it | One test that pins the estimated row |
| note | backend/src/llm_gateway/transport.py:129 | No test pins that ids are read when the stream opens | Mutation M10 (read them at close) survives. With it, a stream closed later in another task would lose a contextvar-only `budget_month` | Test: open under `bound_contextvars(budget_month=...)`, close outside it |

## Criteria

| # | criterion | code | test id (all passed, `REPLAY_STRICT=1`) |
|---|---|---|---|
| 1 | terra 0.00839 / 0.01055, every price row | prices.py `PRICES`; meter.py:26-51 | test_prices.py::test_answered_request_cost, ::test_cache_write_price, ::test_every_model |
| 2 | stream, embeddings, aux: one row each | transport.py:117-144, 146-169, 185-229 | test_transport_ledger.py::test_stream_and_post_json_append |
| 3 | interrupted: one estimated row; 500: none; warning | transport.py:136-139, 201-216 | test_transport_ledger.py::test_interrupted_stream_upper_bound |
| 4a | `fa_app` append on real Postgres, month default, NULL ids | meter.py:17-23, 60-87; migration 0007 | integration/test_llm_ledger.py::test_append_new_columns (read only, NOT run here) |
| 4b | ids from contextvars reach the row | transport.py:36-46 | test_transport_ledger.py::test_ids_from_contextvars |
| 5 | raising ledger: events arrive, no text in log | transport.py:230-239 | test_transport_ledger.py::test_append_failure_does_not_fail_call |
| 6 | seven cassettes replay; no credential words | tests/fixtures/cassettes/openai_*.json | test_cassettes.py::test_all_replay_offline (7 passed); `grep -ril` printed nothing |
| 7 | unpriced model costs as sol, logs error | meter.py:35-38 | test_prices.py::test_unpriced_model_billed_as_sol |

## Rows per path

| path | rows | why | evidence |
|---|---|---|---|
| stream finished | 1 real | usage chunk tapped, write at close | test_stream_and_post_json_append, run |
| stream cut after content | 1 estimated | 2xx without usage (1 real if usage already arrived) | test_interrupted_stream_upper_bound, test_unreadable_chunk_is_estimated |
| consumer closes early | 1: estimated before usage, real after | `finally` of `stream` | test_consumer_closes_keeps_one_row[delta, done] |
| generator abandoned, not closed | 1 estimated | closed by the asyncgen finalizer | probe |
| task cancelled while reading | 1 estimated | no await before `_record` | test_cancel_while_reading_keeps_one_row[task, anyio_scope] |
| task cancelled while waiting for the write | 1 real | the write is its own task | test_cancel_during_append_keeps_one_row[stream, post_json] |
| cancelled before headers / during a post_json body | 0 | no status or no full body; the provider may bill (decision.md, left to E2-T13) | probes |
| retry after a drop before content | 2: estimated + real | one per 2xx response | test_retry_gives_one_row_per_2xx[drop_before_first_token] |
| retry after 429 or 500 | 1 | error answers append none | same test [429, 500] |
| usage chunk split over reads (plain, gzip) | 1 real | tail buffer on decoded bytes | test_usage_read_across_chunk_boundaries |
| usage with non-empty choices | 1 estimated | only `choices: []` is read | probe |
| `max_completion_tokens` missing | 1 estimated, out = 1200 (embeddings 0) | setting used as default | probe |
| `max_completion_tokens` null, no usage | 0 | finding 1 (with usage: 1 real) | probe |
| post_json bad body (not JSON, a list) | 1 estimated | 2xx was paid; row written in `finally` | test_post_json_without_usage_is_estimated[reply_not_json, reply_is_a_list] |
| post_json timeout | 0 | `send` raised, no response (decision.md) | test_no_row_for_error_status[read_timeout] |
| 4xx, 5xx, 307, local 413 | 0 | not 2xx | test_no_row_for_error_status |
| shutdown with a write pending | 0, no log | finding 3 | probe |

## Mutations (copy outside the worktree, `tests/llm_gateway`)

The copy has one baseline failure (`test_client_has_no_transport_retries`: `kong/Dockerfile` not copied); it is not counted.

| mutation | result |
|---|---|
| M1 no estimated row | caught: test_interrupted_stream_upper_bound |
| M2 cache write priced as plain input | caught: test_prices.py::test_cache_write_price |
| M3 row on a 500 stream | caught: test_cassettes[openai_answer_500_twice] |
| M4 row on a 500 post_json | caught: test_no_row_for_error_status[500] |
| M5 usage taken from any chunk | survives |
| M6 estimate ignores the body limit | caught: test_post_json_without_usage_is_estimated[aux_body_limit] |
| M7 stream awaits the write without bound | caught: test_hanging_ledger_does_not_delay_call |
| M8 no strong reference to the write task | caught: test_cancel_during_append_keeps_one_row[stream] |
| M9 gateway drops tenant_id | caught: test_stream_and_post_json_append |
| M10 ids read at close | survives |
| M11 row only on normal exit | caught: test_cancel_while_reading_keeps_one_row[task] |
| M12 cached tokens ignored | caught: test_cassettes[openai_answer_cited] |
| M13 estimate priced as plain input | caught: test_interrupted_stream_upper_bound |
| M14 unpriced billed as terra | caught: test_unpriced_model_billed_as_sol |

## Checked and fine

- Unit: `pytest tests/llm_gateway tests/test_no_hardcoded_models.py tests/test_service_gate.py` -> 217 passed.
- `ruff check .` passed; `ruff format --check .` 139 files formatted; `mypy src/` no issues in 41 files.
- Slow ledger: the caller waits at most 0.1 s per call, the write ends after 5 s (test_hanging_ledger_does_not_delay_call, M7). A raising ledger fails no call; the log holds the class name only.
- Two rows for one response: none found; each of `stream` and `post_json` calls `_record` once. The two-row case is two responses.
- Too low a cost: cached and written tokens above the input are priced on top of the full input; unpriced models bill as sol; missing `cache_write_tokens` = 0 as the ticket says; bytes/3 is the ticket's assumption, marked `shortcut:`.
- Callers: no code in `src/` builds `KongTransport` yet; all test callers pass a ledger.
- Scope: head pins (0007), `test_v3_schema`, `test_leak_matrix`, `test_service_gate`, docs match plan.md and D6. The model-id exemption covers `prices.py` only. No skip, `xfail` or lowered limit; the one new `type: ignore` is the method tap (transport.py:65).
- `git status --porcelain` empty at the end.

## Not checked

- Integration tests, migration 0007 and backfill on Postgres, `check_compose.sh`, `check_image.sh`: the integration slot belongs to the database review.
- Slow or black-holed real database (whether the 5 s limit ends a stuck asyncpg rollback, pool exhaustion, a timeout after commit): needs Postgres; the caller's 0.1 s bound does not depend on it.
- Real OpenAI and Kong `usage` shape: no key; UNVERIFIED until E9-T1.
