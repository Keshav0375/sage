# E2-T7 research: cost meter, llm_ledger appends, OpenAI cassettes

Parts (all in `research/`): `transport.md`, `schema.md`, `callers-and-tests.md`, `design-and-prices.md`. Where a part and this
file differ, this file wins (see Decisions 1-3). Code paths are relative to the worktree
`context/.runtime/sde/worktrees/E2-T7`; `W` = its `backend/`. Library sources were read in the venv
`finadvisor-backend-lCjtSTVp-py3.12` (matches `poetry.lock`; the `if0SgaXh` one is stale for anyio and starlette).
Nothing was executed in this stage: researcher and parts have no shell.

## Criteria

1. Costs 0.00839 and 0.01055, every price row: new `prices.py` + `meter.cost_usd`; nothing exists today.
2. Stream, `post_json` embeddings and aux: one row each. Today the transport reads no usage.
3. Interrupted stream: one `estimated` row, bytes/3 up and 1200, warning; 500: none.
4. Integration as `fa_app`: four new columns; needs migration 0007. Ids from contextvars reach a `post_json` row.
5. A ledger that raises: events unchanged, log has the request id, no text.
6. Seven cassettes replay strictly, no credential word.
7. Unpriced model costs as `gpt-6.2-sol` and logs an error.

## Code today

- `W/src/llm_gateway/transport.py:24` constructor; `:28-35` `stream` yields the open `httpx.Response` and closes it in
  `finally`; `:37-42` `post_json` calls `raise_for_status()` then `response.json()`; `:59-61` local 413, nothing sent.
- `W/src/llm_gateway/gateway.py:61-85` the retry loop; `:66` the only `transport.stream` call; `:68-71` it returns only after the
  consumer asks past the last event; `:113` `iter_sse_data(response.aiter_bytes())`; `:135-136` a `ValueError` stops the read.
- `W/src/llm_gateway/openai_adapter.py:103-105` `_count` turns a missing or bool count into 0. Reused alone it would write a
  zero-cost row.
- `W/src/llm_gateway/types.py:67-70` `GatewayRequest` has `request_id: str`, `tenant_id: UUID`, `turn_id: UUID`; `:78`
  `max_completion_tokens` default 1200.
- contextvars bound today: `request_id` (`W/src/observability/logging.py:35-44`), `tenant_id` as str
  (`W/src/auth/principal.py:128-132`). `turn_id` and `budget_month` are bound nowhere yet; E2-T13 does it.
- Table: `W/migrations/versions/0002_v3_schema.py:250-259` (`tokens_*` integer, `cost_usd numeric` with no scale). Grants and
  policies: `0003_roles_rls.py:81`, `:239-240`. Head is `0006`, so the new one is `0007`.
- Sessionmaker: `W/src/db/session.py:8-20` `build_engine`, `app.state.db` (`W/src/main.py:55`).

### (a) Seeing the usage chunk, one row, surviving cancel

- **Tap `response.aiter_bytes` on the instance** in `stream()`, before the `yield`. It gives the decoded bytes the adapter reads.
  `response.stream` carries undecoded bytes (`httpx/_models.py:997-998`: `async for raw_bytes in self.aiter_raw()` /
  `decoded = decoder.decode(raw_bytes)`) and httpx asks for gzip by default (`_client.py:120-122`). The tap feeds a small line
  reader, passes each chunk on unchanged, never writes and never raises. mypy needs `# type: ignore[method-assign]`.
- Line reader: join `tail + chunk`, cut as `parser.py:50-51` does; drop a tail above `MAX_SSE_LINE_BYTES`; swallow
  `ValueError` and `RecursionError`. Keep the last `data:` object with `choices == []` and a dict `usage`; `"usage": null` is ignored.
- **One write site**: the `finally` of `stream()`. It starts the write task first (no `await` before it), then `aclose()`, then
  waits for the task. `contextlib` runs that `finally` once per response and the append is never retried, so there is no second row.
- **Cancel**: a task from `create_task` is not cancelled with its creator. Wait with
  `await asyncio.wait({task}, timeout=LEDGER_WAIT_S)`: it cancels the task neither at its timeout nor when the caller is
  cancelled. CPython 3.12.16 `asyncio/tasks.py:448-449`: "This does not raise TimeoutError! Futures that aren't done when the
  timeout occurs are returned in the second set"; `:549-555`: `try: await waiter` / `finally:` only removes callbacks. Keep a strong
  reference in `self._writes: set[Task]` with `add_done_callback(self._writes.discard)`; the loop holds only weak ones.
- A second cancel, or anyio's repeated cancel under sse-starlette, hits only the wait, not the task.
- Early stop (bad chunk, over-long line), consumer `aclose()` after a delta, cancel while reading: real usage if it was already
  read, else one `estimated` row. The transport does not drain the rest. `aclose()` after `done`: real usage.
- When the write starts the consumer already has every event, `done` or `error` included. The exceptions are a 2xx that broke before the
  first token (the write starts before the retry sleep) and `post_json` (the result is returned after the wait).
- Read the ids at entry: an abandoned generator is finalized later in another task (`asyncio/base_events.py:551-554`).

### (b) Retries

One row per 2xx response. 429 or 5xx then 200: one row. A 2xx that breaks before the first token and is sent again: two rows
(first `estimated`). A failing `aclose()` loses no row, because the task already runs, and its error propagates as today. No unique
key on `request_id` or `turn_id`.

### (c) post_json, what the ticket says and does not say

- Says: "Append once per provider response that carries `usage`" (ticket:37); "A rerank or embed call that returns `usage` and later
  fails validation is still recorded" (:39); "A 2xx **stream** that ends without `usage` ... appends one row with `estimated=true`"
  and "A provider error answer (4xx, 5xx) appends no row" (:43).
- Does not say: a complete 2xx `post_json` with missing or unusable `usage`, or a body that is not JSON. See Decision 2.
- A timeout or cancel before the body is complete writes no row: E2-T9:26 "A call cancelled at the timeout writes no row here;
  `settle` adds the `estimated` row", and E2-T13:42 owns "rerank or embed timeout, dropped reply".
- `httpx` reads a non-stream body inside `send` (`_client.py:1635-1643`), so `post_json` keeps `stream=False`. After
  `raise_for_status()` it starts the write, waits as above, then returns or raises exactly as today. E2-T8:25 relies on
  `HTTPStatusError` and `TransportError`, so the raised types must not change.

### Paths where a paid call goes unrecorded, is priced too low, or is delayed

| Path | Result | Owner |
|---|---|---|
| no status arrives after sending (timeout, drop, cancel), stream or `post_json` | no row | E2-T13 settle; tell it that **stream** calls need this too |
| `post_json` body cut or cancelled after a 2xx status | no row | E2-T13 |
| provider 5xx, gateway 504 | no row, as the ticket orders | accepted |
| append raises or passes its limit | no row, logged | E2-T13 settle |
| process dies, or loop closes with a write pending | no row | E2-T11 drains `_writes` at shutdown |
| `usage` present but `prompt_tokens` missing, 0, bool or str | would cost 0; treat as missing | this ticket |
| cached + cache write > `prompt_tokens` | subtraction goes negative and undercounts; Decision 4 | this ticket |
| bytes / 3 is not a true upper bound (a token can be one byte) | keep, ticket ASSUMPTION; note the limit in the code | E9-T1 |
| unpriced model dearer than sol | sol rates and an error log | accepted |
| slow database | caller waits at most `LEDGER_WAIT_S` | this ticket |

Without limits an append can wait 30 s for the pool (`sqlalchemy/pool/impl.py:76` `timeout: float = 30.0`) and 60 s to connect
(`asyncpg/connection.py:2090` `timeout=60,`; `DB_CONNECT_TIMEOUT_S` is not passed by `build_engine`). `DB_STATEMENT_TIMEOUT_MS`
bounds only the server side of a statement.

### (d) RLS, role, session

- `Ledger(app.state.db)`; `async with self._sessions() as session, session.begin():`. **No tenant setting is needed**, with
  `tenant_id` NULL or set: insert policy `check="true"` and read policy `"true"` for `fa_app` (`0003_roles_rls.py:239-240`),
  grant SELECT, INSERT (`:81`), no foreign key. 0004 to 0006 do not touch the table.
- `fa_app` may read back in a plain session. `fa_worker` and `fa_eval` cannot insert until E2-T13; there an append fails and is logged.
- A cancelled or timed-out statement invalidates only its own connection (`sqlalchemy/engine/base.py:2255-2257`).

### (e) Reach

See "Files to change". Greps, run over the worktree root: `KongTransport|build_http_client|LLMGateway|KongPost`, `llm_ledger`,
`['"]000[0-9]['"]|\b000[0-9]_|version_num|0006` (without `*.lock`), `http_replay|replay\(|REPLAY_`,
`llm_ledger|cassette|llm_gateway|migration|coverage` (`*.md` in `docs`). No code in `backend/src` builds a `KongTransport`.

### (f) Numbers

- `Decimal` rates from strings, `int * Decimal`, sum, then divide by 1,000,000 (or `.scaleb(-6)`): exact, no float.
  4300x1.00 + 1800x0.05 + 800x5.00 = 8390 -> 0.00839; 4300x1.00 + 1800x1.25 + 800x5.00 = 10550 -> 0.01055. Do not round.
- asyncpg takes `Decimal`, `UUID` or str, and `datetime.date` through `text()`; a str for a date fails, so
  `budget_month` needs `date.fromisoformat`. It returns `Decimal`, UUID, `date` and UTC-aware `ts`. Counts above int4 fail and are logged.

## Arch rules

- 09#95: `llm_ledger` is "the spend truth, written by `llm_gateway` from the `usage` object of each model response, embed and rerank
  calls included".
- 09#95 settle step 2: "If the gateway already wrote its own upper bound for an interrupted stream (E2-T7), that row counts, also
  when it is above the amount".
- 09#99: "Ledger write fails after a provider call | log with request id; settle adds an `estimated` ledger row (9.5)".
- 05#53: "`tenant_id`, `turn_id`, `month` (copied from the reservation), `estimated`"; "`month` is a `date`, the first day of the
  UTC month". 05#54: "`llm_ledger` keeps today's policy".
- 12#122: "No DB connection or transaction is held during a model stream". The append opens its session after the read ends.
- 12#124: "The gateway reads `usage.prompt_tokens_details.cache_write_tokens` ...; the ledger prices cache writes".
- 09#92: no bodies, prompts or exception text in logs. Log `type(exc).__name__` only.
- Ticket and arch differ, the ticket wins: `uuid4` ids, `cost_usd` with no scale (arch `numeric(12,6)`: one embedding token is 0.00000002).

## Library facts

- `poetry.lock`: httpx 0.28.1, httpcore 1.0.9, anyio 4.16.0, structlog 25.5.0, SQLAlchemy 2.0.49, asyncpg 0.31.0, alembic 1.20.1,
  respx 0.23.1, mypy 2.1.0.
- OpenAI (read 2026-12-30): all ticket prices match https://developers.openai.com/api/docs/pricing; the cache write is 1.25x for the
  30-minute lifetime. The usage chunk can be missing on an interrupted stream and its `choices` "will always be an empty array"
  (https://developers.openai.com/api/reference/resources/chat). `cache_write_tokens` is in `prompt_tokens_details`.
- PostgreSQL 17 (https://www.postgresql.org/docs/17/sql-createpolicy.html): "If row-level security is enabled for a table, but no
  applicable policies exist, a \"default deny\" policy is assumed".
- `now()` is the transaction start, so the `ts` default and a `month` computed from `now()` in the same INSERT agree.
- `respx` intercepts `build_http_client()` (it patches the httpcore pool) but not a client on `httpx.MockTransport`.

## Files to change

New:
- `backend/src/llm_gateway/prices.py`: the rates and the exported name of the fallback model. `backend/src/llm_gateway/meter.py`: `cost_usd`, `Ledger`.
- `backend/migrations/versions/0007_llm_ledger_columns.py`: add three nullable columns and `estimated boolean NOT NULL DEFAULT false`, then
  `NO FORCE ROW LEVEL SECURITY`, `UPDATE llm_ledger SET month = date_trunc('month', ts AT TIME ZONE 'UTC')::date`,
  `FORCE ROW LEVEL SECURITY`, `month SET NOT NULL` (no default). Downgrade drops the four columns. Full SQL in `research/schema.md`.
  **A plain UPDATE changes 0 rows as `fa_owner`** (FORCE RLS, no UPDATE policy) and `SET NOT NULL` then fails when rows exist.
- Seven `backend/tests/fixtures/cassettes/openai_*.json`; tests `backend/tests/llm_gateway/test_prices.py`,
  `test_transport_ledger.py`, `test_cassettes.py`; `backend/tests/integration/test_llm_ledger.py`.

Change:

| Path | What |
|---|---|
| `backend/src/llm_gateway/transport.py` | `ledger` argument; keyword-only `request_id`, `tenant_id`, `turn_id`, `month`; tap; write task |
| `backend/src/llm_gateway/gateway.py:66` | pass the three ids of `GatewayRequest` |
| `backend/tests/llm_gateway/support.py:229` | `FakeLedger` (stores calls, can raise) and an optional `ledger` on `gateway_over` |
| `backend/tests/llm_gateway/test_payload.py:170`, `test_retry.py:187`, `backend/tests/integration/test_llm_gateway_stub_kong.py:41` | constructor |
| `backend/tests/test_migrations.py:36`, `tests/compose/check_compose.sh:141,144`, `backend/tests/docker/check_image.sh:139-140` | `0006` to `0007` |
| `backend/tests/integration/test_v3_schema.py:183-192`, `:297-317`, `:319-336` | four columns; `tenant_id`, `turn_id` in `NULLABLE`; `"llm_ledger.estimated": "false"` in `DEFAULTS` |
| `backend/tests/integration/test_leak_matrix.py:133-136` | `month` in the only raw insert |
| `backend/tests/test_service_gate.py:39-55` | `"integration/test_llm_ledger.py": <collected ids>`; k parametrized cases count k. The total is computed |
| `backend/tests/test_no_hardcoded_models.py:17` | exempt `src/llm_gateway/prices.py`. The patterns include `gpt-\d` and `text-embedding-`, in comments too, so `meter.py` imports the fallback name |
| `docs/testing.md` | list the seven cassettes, "UNVERIFIED (hand-made, not recorded)"; its grep at `:43` needs `-r` |
| `docs/repo-layout.md:15` | the `llm_gateway/` row: price table, meter, ledger |

No change: `types.py` (`KongPost` stays compatible), `config.py`, `.env.example`, `rls.py`, `docs/ci.md`, workflows,
`test_import_rules.py` (`llm_gateway` may import `src.db` and sqlalchemy). Coverage gates: combined 80, changed lines 90.

## Tests

Names in **bold** are fixed by the ticket. Bind contextvars with `structlog.contextvars.bound_contextvars`. A test that cancels waits
for `transport._writes` before it asserts.

| Criterion | Test |
|---|---|
| 1 | `test_prices.py::`**`test_answered_request_cost`**, **`test_cache_write_price`**, **`test_every_model`**; also cached + write > `tokens_in` |
| 2 | `test_transport_ledger.py::`**`test_stream_and_post_json_append`**: stream from a cassette, `post_json` on a `MockTransport` client |
| 3 | **`test_interrupted_stream_upper_bound`**: `openai_answer_interrupted`; expected bytes from `len(httpx.Request("POST", url, json=build_body(request, settings)).content)`, rounded up / 3; a 500 gives no row |
| 4 | `integration/test_llm_ledger.py::`**`test_append_new_columns`**: `database` fixture (`test_v3_schema.py:348`), `build_engine` as `fa_app` as in `test_answer_cache.py:185-207`; default month equals `row.ts.date().replace(day=1)`. **`test_ids_from_contextvars`** |
| 4, extra | `test_backfill_as_owner` in the same file: upgrade to 0006, insert a row with `ts = '2026-11-30 23:30:00-02'`, upgrade as `fa_owner` (pattern `test_rls_roles.py:243-264`), expect 2026-12-01 and FORCE on. The other migration tests run as superuser and cannot see the 0-row UPDATE. The count is then 2 |
| 5 | **`test_append_failure_does_not_fail_call`**, plus a ledger that hangs: events arrive and the call ends within the wait limit |
| 6 | `test_cassettes.py::`**`test_all_replay_offline`**, parametrized over the seven names |
| 7 | `test_prices.py::`**`test_unpriced_model_billed_as_sol`** |
| (a), (b), (c) | retry gives two rows; cancel while reading and during the append keep one row; consumer closes after a delta and after `done`; failing close; usage of a wrong shape; `post_json` with no usage and with a non-JSON body; error status and local 413 give none |

Cassettes: format `{"version": 1, "interactions": [...]}`, an extra `note` key is allowed (example in `research/callers-and-tests.md`
section 7). URL `http://localhost:8000/llm/answer` or `/degrade`; repeats are served in file order. The 429 needs `retry-after` between 0
and 1.5 (`gateway.py:92-98`). Interrupted: deltas, then nothing (no finish, no usage, no `[DONE]`). `tests/llm_gateway/` must import the
`replay` fixture (as `tests/unit/test_rerank.py:23`). One cassette per test. The fixture reads the environment at setup, so force strict
with `ReplaySession(ReplayConfig(strict=True, record=False, cassette_dir=CASSETTE_DIR))`. The ticket's
`grep -il` on a directory without `-r` reads no file: scan the files in the test and use `grep -ril` by hand.

## Same-file risk

- E2-T8, E2-T9, E2-T13 and E2-T15 depend on this ticket and touch `transport.py`, `support.py`, `test_service_gate.py` and `docs/testing.md` later.
- Another migration merged first moves 0007 and every pin (D6). `epico.md` keeps E2-T10 (0006, already in this base) apart.

## Decisions

1. **Bounded wait, write goes on.** The part file proposed `asyncio.shield` with a 2 s wait. That could fail an answered query embedding,
   whose own limit is 350 ms and whose client then pays for another call. Use `asyncio.wait({task}, timeout=LEDGER_WAIT_S)` with
   0.1 s, and `asyncio.timeout(LEDGER_WRITE_LIMIT_S)` with 5 s inside the task. Both values are ASSUMPTION and module constants, like
   `RETRY_BACKOFF_S` (`gateway.py:29`). A row can therefore land just after the call returns, so E2-T13 awaits `_writes` before it
   sums; it needs that after a cancel in any case.
2. **A complete 2xx `post_json` without usable usage writes one `estimated` row** with the stream's formula and warning (ASSUMPTION).
   Two parts disagreed. The ticket's "so no call goes unrecorded" decides: settle covers only calls inside a turn, not ingest embeddings.
   It cannot double count, because settle adds only amount minus the ledger sum. `tokens_out` is `max_completion_tokens`, else 0 for
   embeddings, else `settings.answer_max_completion_tokens`.
3. **An incomplete `post_json` writes no row** (E2-T9:26, E2-T13:42), so `send(stream=True)` from the part file is not needed.
4. **When cached + cache write exceed `tokens_in`**, the ASSUMPTION "writes are inside `prompt_tokens`" is false for that reply:
   price the ordinary input as the whole `tokens_in`, so it is never undercounted. Negative counts become 0.
5. **Usable usage** means `prompt_tokens` is an int above 0 and, except for embeddings, `completion_tokens` is an int of 0 or more.
6. **Backfill with NO FORCE / UPDATE / FORCE** in one transaction (precedent `W/src/retrieval/generations.py:91-99`). `0003:9` says a data
   migration "needs its own policy", but the ticket forbids new policies.
7. **`month=None` is computed in SQL**: `coalesce(CAST(:month AS date), date_trunc('month', now() AT TIME ZONE 'UTC')::date)`.
8. `request_id`, tokens and model go into the log calls explicitly. `KongTransport` sends `body.get("model")` as `model`.

For later tickets: E2-T13 awaits `_writes` and marks stream turns that got no status; E2-T11 drains `_writes` at shutdown; E2-T9 sends
`max_completion_tokens` (1000, D15); the E2-T15 plugin prices cache writes at 1x, the ledger wins.

## Unverified

- Nothing was run: the 0-row backfill, the respx interception, the cancel behaviour and the cassette example come from source and docs.
  The named tests prove them.
- That Chat Completions `prompt_tokens` includes cached and cache-write tokens, and that `completion_tokens` includes reasoning
  tokens. OpenAI states both only for the Responses API. Demo value: the hand-made `RAW_USAGE` (`support.py:118`). Live check: E9-T1.
- That real OpenAI through Kong sends the usage chunk with `choices: []` (S-K1 saw it from a stub only).
- That a 5 s limit ends an asyncpg connect to an unreachable host in time.
