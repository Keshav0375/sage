# E2-T13 research: per-tenant monthly budgets and ledger export

W = `context/.runtime/sde/worktrees/E2-T13`; paths without a prefix are under `W/backend/`. Parts, all in `research/`: P1 `budget-sql-races.md`, P2 `ledger-gaps.md`, P3 `reservation-size.md`, P4 `migration-tests-guards.md`, P5 `ledger-export.md`. `00-hypotheses.md` is history, not a finding.

**This file wins over the parts.** Overrides:
- P5 `amount_usd > 0` and "closed marker": dropped. "Open" = any `budget_reservation` row (Decision 1).
- P2 `Decimal("Infinity")` for a failed append: use `None` = "the whole rest" (Decision 4).
- P2 "do not change the bytes / 3 row": changed here (Decision 6).

## Criteria

Tests in `tests/integration/test_budget.py` (B) and `test_ledger_export.py` (E).

1. First turn of a month or tenant: row created, `used_usd` = reservation (>= 0.015), last month's row unchanged. B `test_first_turn_of_new_month`
2. Room for 3: 20 parallel reserves give 3 and 17 None; top_up over the limit is False and changes nothing; top_up of a last-month reservation changes last month's row. B `test_parallel_reserves`, `test_top_up`
3. Dead turn: after 5 min a reserve adds one `estimated` row and sets real spend + new reservation; a late settle changes nothing. B `test_dead_turn`
4. Settle twice counts once; a failed append counts the whole reservation; an upper-bound row above the amount counts in full. B `test_settle_twice`, `test_settle_failed_append`
5. Tenant at its limit: `degraded retrieval_only`, passages, `done`, no Kong request; another tenant live; embed and rerank rows carry tenant, turn, month. B `test_chat_over_budget`
6. RLS and grants for the three roles. B `test_budget_grants_and_rls`
7. Export and import keep totals and exact keys; repeats change nothing; open turn counted once; a bad line imports nothing. E `test_roundtrip_keeps_tenant_totals`, `test_import_with_open_turn`, `test_bad_line`
8. `mtd` exits 3 at 21, 0 at 19.99, 0 with no object; no `LLM_MONTHLY_HARD_STOP_USD`. E `test_mtd_exit_codes`, B `test_no_global_stop`
9. Not reached or 429: cost 0, no row, whole reservation returned. B `test_unreached_and_429_cost_zero`
10. Default budget 0: reserve returns None. B `test_default_budget_zero`
11. Database failing: reserve None, no Kong request. B `test_reserve_db_error`
12. Rerank timeout after sending: one `estimated` row; connect error, Kong 401/404/429, internal ALB 502/503/504, provider 429: none. B `test_settle_usage_missing`

## Code today

| Fact | Where |
|---|---|
| `Budget` protocol has the ticket's three signatures; `AlwaysAllowBudget` is the placeholder; `Reservation(month)` | `src/llm_gateway/budget.py:19-46` |
| `turn_amount_usd` = 6,100 input tokens + 1,200 output + 0.0011 = 0.014725 | `budget.py:15-16,49-59` |
| Built once, given to `ChatDeps` and `LLMGateway` | `src/main.py:30,95,96-109` |
| Shutdown: turn deadline + 4 s + 9 s; then tracer, `dispose_engine` | `src/main.py:54-55,115-131` |
| Transport writes a row only after a 2xx; each write is its own task; 5 s limit; caller waits 0.1 s | `src/llm_gateway/transport.py:142,167-174,192-201,217-271` |
| A bad `tenant_id`, `turn_id` or `month` raises inside the `try`, so the row is lost | `transport.py:257-259` |
| Missing `usage` is priced at bytes / 3 | `transport.py:232-239`; retry top_up `gateway.py:109-113` |
| `Ledger.append` is its own transaction; NULL month = current UTC month in SQL | `src/llm_gateway/meter.py:17-23,86-87` |
| Turn: reserve before search; `budget_month` bound by the pipeline; settle always runs, once, abandoned after 2 s | `src/chat_pipeline/pipeline.py:450-457,366-373,76` |
| Cancelled stages get 1 s, then are abandoned | `pipeline.py:79,383-401` |
| A cache hit cancels the retrieval and the embed in it | `pipeline.py:487-488` |
| `bounded` cancels the call and does not await it | `src/chat_pipeline/store.py:200-217` |
| Embed: 350 ms for up to 3 attempts. Rerank: 1,500 ms, one call | `src/retrieval/embeddings.py:126-137,172`; `rerank.py:135-140` |
| Pool = `DB_POOL_SIZE` (5) + 10 overflow | `src/db/session.py:19-20` |
| `llm_ledger` has only its primary key as index; `cost_usd` is plain `numeric`; no FK on `tenant_id` | `migrations/versions/0002_v3_schema.py:250-258`, `0007_llm_ledger_columns.py:18-26` |
| `fa_app` sees only its own and the public row of `tenants`; ledger policies are `true` | `0003_roles_rls.py:164-170,239-240` |
| `LLM_MONTHLY_HARD_STOP_USD`, `PREFLIGHT_LEDGER_MAX_USD`: 0 hits in the whole worktree | grep, 2026-12-31 |

## Arch rules

From `arch/deep-dive/09-observability.md#95-spend-control` unless named:
- "`used_usd` = settled spend + open reservations. There is no nightly reset." "No paid call without a reservation."
- "So one transaction never holds two budget rows." "This is the lock for every budget change."
- "`:r` = the larger of $0.015 and the worst case computed for this request." "If the top-up is refused, that extra call is skipped."
- Settle: "add an `estimated` ledger row for the missing part, up to the amount. Estimate only when the provider may have billed." "real or bounded spend always wins over the reservation."
- Dead turn: "always add an `estimated` ledger row for amount minus ledger sum when that is above 0. Money is over-counted, never lost."
- "`used_usd` is never recomputed in normal work; only `ledger_export import` sets it."
- `05-data-model-and-storage.md` 5.3: "money is `numeric(12,6)`; `month` is a `date`, the first day of the UTC month." 5.4: "No new `SECURITY DEFINER` function."
- `12-ai-system.md` 12.2: "No DB connection or transaction is held during a model stream."

## Library facts

- Postgres 17.10 (probe): `INSERT ... ON CONFLICT DO NOTHING` waits for an uncommitted equal key; `statement_timeout` (30,000 ms in the app) counts lock waits; `numeric(12,6)` rounds half away from zero. READ COMMITTED is the default and is required: under REPEATABLE READ 19 of 20 reserves failed with 40001.
- SQLAlchemy 2.0.49, asyncpg 0.31.0: `await session.connection(execution_options={"isolation_level": "REPEATABLE READ", "postgresql_readonly": True})` before the first `execute` (P5).
- httpx 0.28.1, httpcore 1.0.9: exception classes and which reach the server, P2 outcome table.
- Kong 3.9.5 (probe): a reply Kong makes without proxying has `x-kong-response-latency` and no `via`; a proxied one has `via` and `x-kong-upstream-latency`. Its 502 "refused" and 502 "closed after the request" are identical.
- AWS ALB (docs, 2026-12-31): its own errors carry `server: awselb/2.0`; default on.
- boto3 1.45.8, moto 5.2.7 (probe): `put_object` supports `IfMatch` and `IfNoneMatch`; 412 on a conflict.

## Files to change

| File | Change |
|---|---|
| `migrations/versions/0010_tenant_budgets.py` (new) | text in P4 section 1, probed: column, two tables `OWNER TO fa_owner`, RLS, policies, grants, `llm_ledger_turn_idx` |
| `src/db/rls.py:49` | policy suffixes of the two tables and the three new `llm_ledger` policies; docstring |
| `src/llm_gateway/budget.py` | `TenantBudget(sessions, transport)` replaces `AlwaysAllowBudget`; SQL of P1; `money()`; `RESERVE_MIN_USD` |
| `src/llm_gateway/meter.py` | `worst_case_usd(body)` (P3) |
| `src/llm_gateway/transport.py` | call entries, outcome rule, `drain`, `missing_usd`, `forget`, write cap, ids parsed one by one, bytes instead of bytes / 3 |
| `src/llm_gateway/gateway.py:102-117` | `_top_up` uses `worst_case_usd(body)`; drop the unused imports |
| `src/retrieval/rerank.py:114-134` | body moved into `rerank_body(query, docs, settings)` |
| `src/chat_pipeline/pipeline.py` | two top_up points (D20 below) |
| `src/main.py:30,95,125` | build `TenantBudget(app.state.db, transport)`; shutdown drain |
| `src/llm_gateway/ledger_export.py` (new) | P5 |
| `src/config.py`, `.env.example`, `docker-compose.yml` `x-backend-env` | `LedgerStoreSettings` base class (P5), `PREFLIGHT_LEDGER_MAX_USD=20`, > 0, `Decimal` |
| `docs/testing.md`, `docs/repo-layout.md:21` | text in P4 section 7 |
| tests, pins, lists | next section |

### Budget transactions and lock order

SQL: P1 "SQL (paste)", the text that ran (58/58 and 4/4 checks). Lock order everywhere: **1. turn advisory lock, 2. one `tenant_budget` row, 3. that turn's reservation row.**

| Method | Transactions, statements in order |
|---|---|
| `reserve` step 0 | tx: `_SCOPE`, `_DEAD_TURNS`. Then one `close(missing=None)` tx per dead turn |
| `reserve` steps 1-3 | one tx: `_SCOPE`, `_LOCK_TURN`, `_ENSURE_MONTH`, `_LOCK_MONTH`, `_INSERT_RESERVATION` (no row: None), `_CHARGE` |
| `top_up` | one tx: `_SCOPE`, `_MONTH_OF` (none: False), `_LOCK_MONTH`, `_TOP_UP` (none: False), `_CHARGE` |
| `settle` = `close` | `transport.drain(turn_id, limit_s=1.0)` with no connection held; one tx: `_SCOPE`, `_LOCK_TURN`, `_MONTH_OF` (none: stop), `_LOCK_MONTH`, `_CLOSE`, then `missing = transport.missing_usd(turn_id)`, `_ESTIMATE(amount, missing)`, `_SETTLE(amount)`; after the commit `transport.forget(turn_id)` |
| `import` | one tx for all inserts; then per (tenant, month) one tx: `_SCOPE`, `_ENSURE_MONTH`, `_LOCK_MONTH`, `_RECOMPUTE` |

No two budget rows are held at once: each transaction names one (tenant, month): today's for reserve, the month stored in the one reservation for close and top_up, one pair for import. The turn lock is taken before any row, so a waiter holds nothing. No deadlock in 750 turn lives + 150 imports.

Traps:
- Lock and read in separate statements; one combined statement still saw the old snapshot (measured).
- `missing_usd` is read before `_ESTIMATE` runs its SUM. The other order can miss a row that commits between the two.
- `reserve` has one `try` around all steps, `except Exception` gives None. No inner `try` that goes on: a cleanup error can replace a cancel, and the code must then stop.
- `top_up` catches `Exception` and returns False. `settle` may raise; the pipeline logs it.
- `reserve` binds `tenant_id`, `turn_id` and `budget_month` (ISO strings) in contextvars, as the ticket says. The bind at `pipeline.py:456` stays: tests with `FakeBudget` need it.
- `actual` filters on `tenant_id` too, because the ledger policy is `USING (true)`.

### Transport

```python
async def drain(self, turn_id: UUID | None = None, *, limit_s: float) -> None  # None: every write
def missing_usd(self, turn_id: UUID) -> Decimal | None  # 0: nothing; None: an append failed, count the whole rest
def forget(self, turn_id: UUID) -> None
```
State and details: P2 "Interface for settle". Rule: file an entry (turn, call, upper bound) before `http.send`. Remove it only when the row is committed or the outcome is on the zero list. So a cancel at any point needs no code of its own.

Zero list (all else counts as billed):
- `ConnectError`, `ConnectTimeout`, `PoolTimeout`
- any status that is not 2xx and is below 500 (Kong 401, 404, 413, 429; provider 429; local 413)
- status >= 500 with `x-kong-response-latency`
- 502, 503 or 504 with `server` starting `awselb/`

Embed cancelled at 350 ms or by a cache hit, rerank at 1,500 ms, a stream cancelled before its headers, a cut `post_json` body: the entry stays, settle counts its bound. A 2xx stream that is cut or cancelled: the existing row from `finally`. Full table: P2.

Cap: `asyncio.Semaphore(settings.db_pool_size)`, taken inside the 5 s limit: 5 of 15 connections. Measured with a locked table: 15 held without the cap and other queries blocked; 5 held with it and other queries answered in 0.02 s. With `docker pause` the 5 stay held until unpause; later writes fail at 5 s and count as the whole rest.

Shutdown: `await transport.drain(limit_s=SHUTDOWN_DRAIN_S)` (1.0) after the `if turns:` block, inside the http client's `async with`. 60 + 4 + 9 + 1 = 74 s < 75 s.

### D20: the reservation covers the call

- `worst_case_usd(body)`: encoded body bytes as input tokens at the cache-write price, plus `max_completion_tokens` at the output price. Byte-level BPE gives at most one token per byte. Limit: it holds only if the provider's own template and schema tokens are fewer than the wrapper bytes, and if the served models use such a tokenizer (UNVERIFIED, E9-T1).
- **Answer:** in `_answering`, between `pipeline.py:652` and `:653`, `top_up` the full worst case of `build_body(request, settings)`. The base 0.015 then pays embed and rerank.
- **Rerank:** in `_reranking`, between `:572` and `:573`, `top_up` only the excess of rerank + 3 embeds over 0.015. Usually 0. A 16 KB question of control characters needs 0.0247.
- **Refused:** answer: `skip("answering", "verifying")` and `_passages_only`, the same look as a refused reserve. Rerank: `skip("reranking")`, no cache entry, passages unscored. No contract change.
- Size: a usual question holds 0.040 while it runs; the largest plain one 0.167. Settle returns the rest.
- **E2-T12:** call `await self._top_up(fallback_request, fallback_body)` in `gateway.py`; signature unchanged; False = retrieval only.

Code for both points: P3 "Edit points".

### Export, import, mtd

P5 holds the algorithm, line validation, canonical format and case table. Essentials:
- Export reads the object before the database, one REPEATABLE READ, READ ONLY transaction per tenant, conditional put. A conflict exits 1.
- Row of an open reservation: `id = uuid5(NAMESPACE_OID, str(turn_id))`, `ts` = the reservation's `created_at`, so two exports are byte-equal.
- Import checks the whole file, then inserts the open-reservation rows of turns this database does not know, then all others, then recomputes. That order matters: a fresh target would else skip them and lose the rest of those reservations.
- "Knows the turn" = a reservation row, or a ledger row of that turn with another id.
- Recompute uses P1's `_RECOMPUTE`, not the statement in P5.
- `mtd` builds only `LedgerStoreSettings`: a GitHub runner has no `DB_*` or Kong key, and `Settings()` would make it exit 1.

## Tests

Changes to merged tests:
- **Head pins (D6):** `tests/test_migrations.py:36`; `W/tests/compose/check_compose.sh:152,155`; `tests/docker/check_image.sh:139-140`.
- **RLS, table, grant and default lists:** `test_rls_roles.py:61-91`; `test_v3_schema.py:33-219, 248-274, 332-351, 557` (18 to 20 tables); `rls_support.py:97-161`; `test_leak_matrix.py:208-212`. With 0010 and `rls.py` only, 9 tests are red; with these edits 162 pass, 1 Kafka skip (probe).
- **D9, chat posts:** only `test_chat.py:199-200` (`allow_egress`, used by its `seed`; also imported by `test_conversations.py` and `test_rate_limit.py`) must set `monthly_budget_usd = 100`, through the superuser `conn`: `fa_app` may not and FORCE RLS hides the row from `fa_owner`. Unit chat tests use `FakeBudget`. No compose, Kong, CI script or workflow posts to `/v1/chat`.
- **`AlwaysAllowBudget` importers (10 files):** `chat_pipeline/test_refusals.py:9`, `test_sse_order.py:10`, `test_verify_gate.py:14`; `integration/test_llm_gateway_stub_kong.py:10`; `llm_gateway/support.py:261`, `test_budget.py:9`, `test_cassettes.py:10`, `test_retry.py:12`, `test_retry_top_up.py:10`, `test_transport_ledger.py:26`. Move the class into `tests/llm_gateway/support.py`, change the imports.
- **Bytes / 3 pins:** `test_transport_ledger.py:109-111`, `test_retry_top_up.py:59`.
- `chat_pipeline/support.py:375-393` `FakeBudget`: a flag to refuse `top_up`, and its amounts; new row in `test_steps.py` ROWS. `test_turn_limits.py:199`: add the drain to the sum. `test_settings.py`: the new key.
- `test_service_gate.py:39-65` `ADDED_INTEGRATION`: both new files; it counts collected items, so each parametrized case counts.

New tests beyond the criteria:

| Point | Test |
|---|---|
| (a) drain, late row | `llm_gateway/test_transport_ledger.py::test_drain_waits_then_leaves_pending`; `tests/test_lifespan.py::test_shutdown_drains_ledger_writes` |
| (b) outcomes | `test_transport_ledger.py::test_unbilled_outcomes_leave_nothing`, `::test_billable_outcomes_stay_missing`, `::test_cancel_points_stay_missing`, `::test_open_stream_is_missing` |
| (c) bad ids | `::test_bad_id_writes_row_with_null` |
| (d) cap | `::test_ledger_writes_are_capped` |
| (e) rounding | B `test_small_cost_rounds_up`: 0.0000004 gives 0.000001 by settle and by import |
| (f) closed turn | B `test_reserve_against_settle`: hold a reserve open before its COMMIT, start settle, commit: no row left. Reserve of a settled turn with spend: None |
| (g) settle cancelled | B `test_settle_cancelled`: before COMMIT nothing changes; the second run closes it once |
| D20 | `chat_pipeline/test_budget_calls.py`: amount equals `worst_case_usd` of the body sent; refused gives passages only; a refused rerank excess sends no rerank |
| Export | E: P5 T4 to T9 |

Recipes:
- `test_chat_over_budget`: patch `src.main.build_http_client` to return a client on `httpx.MockTransport` that answers `/embeddings` (1,024 numbers), `/aux` and `/answer`. Use `lifespan` without `fake_models`, so budget, transport, ledger, embedder and reranker are real, and replace only `make_retriever` with `FakeRetriever(passages)`, which calls the real embedder. Each tenant needs its own chunks (`add_chunk(conn, world.b, ...)`), its egress ack and its limit; the live one needs more than 0.05.
- Age a reservation: `UPDATE budget_reservation SET created_at = now() - interval '6 minutes'`.
- An ALB error in `test_settle_usage_missing` must carry `server: awselb/2.0`. A bare 502 counts as billed.

## Same-file risk

E2-T13 runs alone (`execution.md`). E2-T12 comes next and edits `transport.py`, `gateway.py`, `config.py`, `docker-compose.yml` and `pipeline.py`: it finds `_top_up` unchanged and `worst_case_usd` in `meter.py`. No other migration is open; 0010 is free.

## Decisions

1. **(f) A per-turn advisory lock closes the turn; the reservation is deleted, as the ticket says.** A reserve can commit only while it holds the lock, and settle waits for the lock, in any process. So a late or abandoned reserve is either seen and released by settle, or never commits. After settle: `top_up` finds no row and is False; `reserve` of a turn with ledger rows is refused. Stated limit: a new `reserve` of a turn that settled with no spend is accepted as a fresh reservation with correct accounting. No code does that: seq 0 of `turn_events` stops a second run, and a cancelled reserve sends nothing more. If it ever happened, the dead-turn rule would over-count, not lose. Rejected: marker rows with amount 0; not measured, and every reader needs a filter.
2. **(b) Settle's estimate is the smaller of "amount minus ledger sum" and the sum of the bounds of the unanswered calls.** The ticket says amount minus sum; arch 9.5 says "the missing part, up to the amount", and the arch wins. Reason: a cache hit cancels the embed nearly every time, and the ticket's wording would charge about $0.015 for each cached answer.
3. **A 5xx that Kong proxied is estimated, not 0.** The provider may have billed it and Kong's 502 cannot tell. Only ALB-made and Kong-not-proxied 5xx cost 0.
4. **A failed append counts the whole rest** (criterion 4): `missing_usd` returns None, which `LEAST` ignores. The dead turn passes None too.
5. **(e) `numeric(12,6)` stays for `used_usd` and `amount_usd`; `llm_ledger.cost_usd` stays plain `numeric`.** Settle and import both round each turn's sum up to 6 places, so they agree. Over-count at most 0.000001 per turn. Without it 0.0000004 is stored as 0.
6. **Missing `usage` is priced at bytes, not bytes / 3.** Settle never under-counts only if each bound is at least the real cost and the reservation covers their sum. One formula everywhere. The cost: an interrupted stream is charged up to 3 times its input estimate of today.
7. **Why a late row is safe (a).** At `missing_usd` a call is either still filed (its bound counts) or its row is committed (the later SUM sees it). A row that lands after settle adds to the ledger only; a later import can over-count it, never lose it.
8. **(c)** Each id is parsed on its own: a bad one is stored as NULL (month: the current UTC month), with one error line that names the field only. A row with NULL turn is in export and `mtd`, not in that turn's `used_usd`. No caller can produce one today.
9. **(d)** Cap = `DB_POOL_SIZE`, no new setting. asyncpg `command_timeout` stays with `follow-ups/E2-T11-frozen-database-limits.md`: engine-wide, and one probe run left a broken pooled connection.
10. **(g)** Settle is one transaction: cancelled halfway, it rolls back, entries and reservation stay, and a second settle or the dead-turn rule finishes. Run twice, the second finds no row.
11. Index `llm_ledger (turn_id)`: the SUM runs under the row lock; 11.6 ms without it and 0.039 ms with it at 500,000 rows.
12. `fa_eval` inserts into `llm_ledger` only with the `eval` tenant (ticket line 28). Arch 05 line 70 is looser. E5 must bind the eval tenant, or its rows are refused.
13. Import of a tenant that is not in the target: exit 1, nothing inserted. Import of a missing object: exit 0.

For the executor's `decision.md`: 1, 2, 3, 5, 6, 12. Follow-ups:
- Sage arch: 05 5.3 (ledger `cost_usd` is plain numeric, the rounding rule), 9.5 (turn lock, bytes bound).
- E7-T17: export runs while the api still serves, so a turn reserved after it is lost.
- E7 IAM: `s3:ListBucket`, else a missing object looks like 403 and `mtd` exits 1. Keep the ALB `server` header on.
- E5-T3: reuse the public row writer.

Known limits, all named in P5: a tenant whose first turn ever is open and has no ledger row is not exported (at most its open reservations); an old open-turn row imported into the same database after that turn settled with no spend is over-counted (measured).

## Unverified

- The new code does not exist. The SQL was measured as a copy, 0010 on a copy of the worktree. The ticket's tests must prove both again.
- OpenAI billing of failed, timed-out or cancelled calls: treated as billed. The tokenizer and hidden tokens of the served models: E9-T1.
- ALB headers: AWS docs only. Demo value: a stub reply with `server: awselb/2.0`.
- S3: moto only; its conditional put is not atomic.
- Export SQL, REPEATABLE READ through SQLAlchemy and the line model: not run; P5 T1, T2 and T4 prove them.
- A network partition with no reset, and the time `tracer.shutdown()` needs in the last second of the grace period.
- Unit tests, `check_compose.sh` and `check_image.sh` were not run with the changes.
- Leftover: a probe made `backend/.venv` (pip only, git-ignored) in the worktree. Remove it before `poetry run` there, since Poetry may pick it up. `research/probe/budget-races.out` is a failed run; the valid output is in `probe/sql-races/`.
