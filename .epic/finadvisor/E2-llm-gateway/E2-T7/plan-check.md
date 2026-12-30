# E2-T7 plan check (attempt 1)

verdict: PASS

Paths without a prefix are in `context/.runtime/sde/worktrees/E2-T7` (base `79f2f17`, equal to `origin/master`).
No project test was run; the check is by reading code, plus one Decimal recomputation.

| check | result | evidence (file:line or command) |
|---|---|---|
| AC1 costs and every price row | ok | plan 1.4 `test_answered_request_cost`, `test_cache_write_price`, `test_every_model`; rates equal ticket:24-29 |
| AC2 one row for stream, embeddings, aux | ok | plan 6 `test_stream_and_post_json_append` |
| AC3 interrupted `estimated`, 500 none | ok | plan 6 `test_interrupted_stream_upper_bound`; 1200 = `types.py` `max_completion_tokens` default |
| AC4 columns as fa_app, ids from contextvars | ok | plan 3.2 `test_append_new_columns`, plan 6 `test_ids_from_contextvars`; `tenant_id` bound as str, `src/auth/principal.py:128-132` |
| AC5 raising ledger | ok | plan 6 `test_append_failure_does_not_fail_call` |
| AC6 seven cassettes, no credential word | ok | plan 5.2 `test_all_replay_offline`; loader refusal `tests/helpers/http_replay.py` `load_cassette` |
| AC7 unpriced model as sol | ok | plan 1.4 `test_unpriced_model_billed_as_sol` |
| no `after merge` dodge | ok | plan uses none |
| expected costs recomputed | ok | python3 Decimal: 0.008390, 0.010550, 0.0001665 (cached + write above input), embeddings 0.000020, aux 0.000150 |
| every "Files to change" row has an edit | ok | transport 4.1; gateway 4.2; support 4.3; three constructor tests 4.4; three head pins 2.2; v3_schema 2.3; leak_matrix 2.4; service_gate 3.3; no_hardcoded_models 1.3; testing.md 7.1; repo-layout 7.2; all new files in 1.1, 1.2, 2.1, 3.2, 5, 6 |
| roundtrip through 0007 by an existing test | ok | `backend/tests/test_migrations.py` `test_answer_cache_dropped_and_roundtrip`: upgrade 0005, upgrade head, downgrade 0005, downgrade base, upgrade head; also `test_v3_schema.py:808-830` |
| head pins complete | ok | `git grep '\b0006\b'`: only `check_image.sh:139`, `test_migrations.py:36`, `check_compose.sh:141` (and the messages beside them) |
| raw ledger inserts broken by `month NOT NULL` | ok | `git grep llm_ledger`: the only one is `test_leak_matrix.py:133-136`, planned in 2.4 |
| callers of `KongTransport` | ok | grep: `gateway.py`, `support.py:229`, `test_payload.py:170`, `test_retry.py:187`, `test_llm_gateway_stub_kong.py:41`; none else in `src` |
| paths and symbols | ok | `transport.py`, `gateway.py:66`, `parser.MAX_SSE_LINE_BYTES`, `openai_adapter.usage_event`, `config.py:129`, conftest and replay helpers read |
| arch match | ok | 09 9.5 (ledger written from usage, embed and rerank too; budget month; interrupted upper bound), 9.9 (log, no failure), 12.1, 12.3 prices, 12.4 cache writes, 05 5.3 columns, ADR-062 |
| sde:finadvisor-map rules | ok | RLS kept and restored (plan 2.1); no transaction across a stream (append runs after the read); no text in logs (plan 4.1); `LEDGER_WAIT_S` and `LEDGER_WRITE_LIMIT_S` are safety limits, not tunables, as `gateway.py:29` `RETRY_BACKOFF_S`; no new Settings key, no paid call |
| change-together table | ok | column: revision, FORCE RLS, leak matrix, v3_schema; no new key, job, dependency or folder |
| stale providers, scope | ok | no Anthropic, Voyage or Ollama added; no budget, export or embed client |
| prove-it commands exist | ok | `factory/sde/scripts/worktree.py:129-131`; `Makefile:41-62`; the named scripts and `tests/ci` listed |
| execution and decisions | ok | `decision.md:12`, `:76-77`; `execution.md` E2-T7 depends on E2-T6 |

## Traces of the planned code (rows per case)

| case | rows |
|---|---|
| stream success | 1 real |
| 429 or 5xx, then 200 | 1 real (`is_success` guard) |
| 200 dropped before first token, then 200 | 2: estimated, real (both dropped: 2 estimated) |
| early stop (bad chunk, long line) | 1: real if the usage line was read, else estimated |
| consumer `aclose()` | 1: estimated before usage, real after |
| cancel while reading (task or anyio scope) | 1: no await between the `finally` and `_record` |
| cancel during the ledger wait | 1, the task is not cancelled |
| failing `aclose()` | 2xx: 1, task started before the close; 4xx: 0 |
| abandoned generator | 1 once the loop finalizes it, ids read at entry; 0 if the loop closes first or it is never finalized. No planned test |
| `post_json` 2xx | 1: real, or estimated (no usable usage, non-JSON) |
| `post_json` error status, local 413, no status, body not complete | 0 (ticket, and E2-T13 for the last two) |

A ledger error cannot reach the caller: `_append` catches in its own task, `asyncio.wait` does not raise it, and the caller waits at most 0.1 s.

## Notes for the editor (not defects)

- `_UsageTap`: "never raises" needs an `isinstance(data, dict)` test before `.get` (`data: null` is valid JSON).
- `_append`: bind `tokens_in` and `tokens_out` before the `try`, or the `except` log line can raise `NameError`.

## Fix

none
