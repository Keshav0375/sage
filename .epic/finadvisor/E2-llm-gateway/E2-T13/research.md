# E2-T13 research: per-tenant monthly budgets and ledger export

W = `context/.runtime/sde/worktrees/E2-T13`; paths without a prefix are under `W/backend/`. Parts, all in `research/`: P1 `budget-sql-races.md`, P2 `ledger-gaps.md`, P3 `reservation-size.md`, P4 `migration-tests-guards.md`, P5 `ledger-export.md`, P6 `money-rules.md` (attempt 2). `00-hypotheses.md` is history, not a finding.

Attempt 2: the text of attempt 1 (`history/attempt-3/research.md`, checked PASS) is carried over; its check notes are merged and marked (N1) to (N7). New: "Money rules and the test that goes red".

**This file wins over the parts.** Overrides:
- P5 `amount_usd > 0` and "closed marker": dropped. "Open" = any `budget_reservation` row (Decision 1).
- P2 `Decimal("Infinity")` for a failed append: use `None` = "the whole rest" (Decision 4).
- P2 "do not change the bytes / 3 row": changed here (Decision 6).
- P6: its row ids, its T2 data and its rows R11, S31, X-cap2, E-another, I-tenant differ here; L12, W1, E21 and I17 are new.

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
11. Database failing: reserve None, no Kong request. B `test_reserve_db_error`. (N4) It can pass vacuously: with the whole database down, `open_turn` answers 503 before `reserve`. Give only the budget a dead engine and keep the rest of the turn real.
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
| tests, pins, lists | "Tests" |

### Budget transactions and lock order

SQL: P1 "SQL (paste)", the text that ran (58/58 and 4/4 checks). Lock order everywhere: **1. turn advisory lock, 2. one `tenant_budget` row, 3. that turn's reservation row.**

| Method | Transactions, statements in order |
|---|---|
| `reserve` step 0 | tx: `_SCOPE`, `_DEAD_TURNS`. Then one `close(missing=None)` tx per dead turn |
| `reserve` steps 1-3 | one tx: `_SCOPE`, `_LOCK_TURN`, `_ENSURE_MONTH`, `_LOCK_MONTH`, `_INSERT_RESERVATION` (no row: None), `_CHARGE` |
| `top_up` | one tx: `_SCOPE`, `_MONTH_OF` (none: False), `_LOCK_MONTH`, `_TOP_UP` (none: False), `_CHARGE` |
| `settle` = `close` | `transport.drain(turn_id, limit_s=1.0)` with no connection held; one tx: `_SCOPE`, `_LOCK_TURN`, `_MONTH_OF` (none: stop), `_LOCK_MONTH`, `_CLOSE`, then `missing = transport.missing_usd(turn_id)`, `_ESTIMATE(amount, missing)`, `_SETTLE(amount)`; after the commit `transport.forget(turn_id)` |
| `import` | one tx for all inserts; then per (tenant, month) one tx: `_SCOPE`, `_ENSURE_MONTH`, `_LOCK_MONTH`, `_RECOMPUTE` |

(N3) The import order was not measured: the probe inserted under the month lock in the same transaction. The split is what arch 9.5 describes, and a settle in the gap is covered by the absolute recompute (reasoned). `test_import_with_open_turn` must run that order.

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

(N1) The bound has two texts: P2 `bound_usd` (tolerant defaults) and P3 `worst_case_usd` (`body["model"]`, output default 0). In the transport compute it only when the call has a turn, and accept a missing `model` and `max_completion_tokens: null`. Measured: `worst_case_usd` on every call turns `test_payload.py::test_post_json[ok]`, `[server_error]` and `test_transport_ledger.py::test_null_max_completion_tokens_is_estimated` red; only with a turn, 554 passed.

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
- `chat_pipeline/support.py:375-393` `FakeBudget`: a flag to refuse `top_up`, and its amounts in a NEW list (N2: `test_budget_calls.py:57` asserts `budget.amounts == [turn_amount_usd(settings)]`); new row in `test_steps.py` ROWS. `test_turn_limits.py:199`: add the drain to the sum. `test_settings.py`: the new key.
- `test_service_gate.py:39-65` `ADDED_INTEGRATION`: both new files; it counts collected items, so each parametrized case counts.

New tests beyond the criteria:

| Point | Test |
|---|---|
| (a) drain, late row | `llm_gateway/test_transport_ledger.py::test_drain_waits_then_leaves_pending`; `tests/test_lifespan.py::test_shutdown_drains_ledger_writes`; B `test_settle_waits_for_pending_write` |
| (b) outcomes | `test_transport_ledger.py::test_unbilled_outcomes_leave_nothing`, `::test_billable_outcomes_stay_missing`, `::test_cancel_points_stay_missing`, `::test_open_stream_is_missing`, `::test_committed_row_closes_entry` |
| (c) bad ids | `::test_bad_id_writes_row_with_null` |
| (d) cap | `::test_ledger_writes_are_capped` |
| (e) rounding | B `test_small_cost_rounds_up`: 0.0000004 per turn gives 0.000001 by settle and by import |
| (f) closed turn | B `test_reserve_against_settle`: hold a reserve open before its COMMIT, start settle, commit: no row left. Reserve of a settled turn with spend: None |
| (g) settle cancelled | B `test_settle_cancelled`: before COMMIT nothing changes; the second run closes it once |
| D20 | `chat_pipeline/test_budget_calls.py`: amount equals `worst_case_usd` of the body sent; refused gives passages only; a refused rerank excess sends no rerank |
| Export | E: P5 T4 to T9 |

Recipes:
- `test_chat_over_budget`: patch `src.main.build_http_client` to return a client on `httpx.MockTransport` that answers `/embeddings` (1,024 numbers), `/aux` and `/answer`. Use `lifespan` without `fake_models`, so budget, transport, ledger, embedder and reranker are real, and replace only `make_retriever` with `FakeRetriever(passages)`, which calls the real embedder. Each tenant needs its own chunks (`add_chunk(conn, world.b, ...)`), its egress ack and its limit; the live one needs more than 0.05.
- Age a reservation: `UPDATE budget_reservation SET created_at = now() - interval '6 minutes'`.
- An ALB error in `test_settle_usage_missing` must carry `server: awselb/2.0`. A bare 502 counts as billed.

## Money rules and the test that goes red

Source: P6, each row worked out by hand from the SQL and the algorithms. The checker ran the main numbers of SR, TU, ST, DT1, UM, T1, T2 and T9 on Postgres 17 (`research-check.md`); the rest did not run (no code exists). Prices checked in `prices.py:24-29`. **This list is complete for the plan: the plan points to it instead of keeping its own table.** `C` in the last column = plan.md attempt 3 stays green or is unclear; the edit is in "Edits to plan.md attempt 3" below. No test is added: B stays 17, E stays 9.

B tests: FT `first_turn_of_new_month`, PR `parallel_reserves`, TU `top_up`, DT1 and DT2 `dead_turn` parts 1 and 2, ST `settle_twice`, FA `settle_failed_append`, PW `settle_waits_for_pending_write`, UZ `unreached_and_429_cost_zero`, UM `settle_usage_missing`, DZ `default_budget_zero`, SR `small_cost_rounds_up`, RS `reserve_against_settle`, SC `settle_cancelled`, DB `reserve_db_error`, GR `budget_grants_and_rls`.
E tests: T1 `roundtrip_keeps_tenant_totals`, T2 `import_with_open_turn`, T3 `bad_line`, T4 `export_reads_one_snapshot`, T5 `export_merge_old_rows`, T6 `export_conflict`, T7 `import_unknown_tenant`, T8 `mtd_exit_codes`, T9 `import_runner_file`.
`test_transport_ledger.py`: Z `unbilled_outcomes`, K `billable_outcomes`, CP `cancel_points`, O `open_stream`, CR `committed_row_closes_entry`, BI `bad_id`, CAP `writes_are_capped`, DR `drain_waits`. LS = `tests/test_lifespan.py`. A20, R20 = the two D20 tests of `test_budget_calls.py`. RT = `test_retry_top_up.py`.

**NO TEST** = no reasonable test can prove it; the reason stands in the row. "RLS" = the policies of `tenant_budget` and `budget_reservation` hold the same tenant filter, proved by GR. It is never a reason for `llm_ledger`, whose policy is `USING (true)`.

### Data

- **FT:** limit 100. Last month's row has `used_usd` 1. Reserve 0.001, then 0.0200004. Then the clock case on a new tenant (first `now()` 2031-01-31 23:30 UTC, later ones 2031-02-01 00:30).
- **PR:** limit 0.045; this month's row at 0 and held; last month's row at 0; 20 reserves of 0.015.
- **TU:** `public` limit 100. Tenant limit 0.040. X = Y = 0.015 (used 0.030). Over: +0.010001. Exact: +0.010 on Y. Limit 1: +0.0000004 (Y 0.025001, used 0.040001). Move Y to last month (this 0.015, last 0.025001). Set this = 1: +0.01 True, last 0.035001. Set this = 0.015, last = 1: False. Held row: last 0.035001, set to 1 while held: False.
- **DT1:** limit 100. A = B = 0.015. Ledger: A 0.004, B 0.002, another tenant with A's turn 1. A moved to last month. A is 5 min 1 s old, B 4 min 30 s. Reserve C = 0.015.
- **DT2:** limit 0.040. D1 = D2 = 0.015; D2 has a row of 0.030; D1 moved to last month; 7 and 6 min old; this month held; reserve D3.
- **ST:** X = 0.015 (this month), L = 0.020 (moved to last month). Ledger: X 0.001, L 0.004, another tenant with L's turn 1. No transport entry.
- **UM:** case 1 leaves used = c = `money(bound)`. Case 2 (cap): row 0.005, output 100,000, so bound > 0.05.
- **SR:** one turn (0.015) with TWO rows of 0.0000002; settle; then two NULL-turn rows of 0.0000004; `recompute`.
- **T1:** A = `UUID(int=1)`, B, public, eval. This month: A NULL-turn row 0.0000004; A open turn TA 0.015 with a row 0.0040004; B open TB 0.015, no row; eval open TE 0.015, no row; public row 0.003 with `request_id`, tokens 7/3; NULL-tenant row 0.002. Last month, `ts` = now: B row 0.001 with `turn_id` = TA (B's only ledger row); a NULL-tenant row; an open reservation of A. Source `used_usd`: A 0.015001, B 0.015, public 0.003, eval 0.015.
- **T2:** tenant A: open turn 0.015, row 0.004. Tenant B: open turn T0 0.015 with NO row, and one NULL-turn row 0.001 of LAST month, without which export never visits B and T0 is not in the file. The patched-recompute case and the lock case of plan.md each use a tenant of their own.
- **T4:** TA 0.015, row 0.004; the wrapper adds a real row 0.002 and deletes the reservation.
- **T5:** see E rows. `public` is used only for E15.
- **T9:** eval only. M1 (last month): turn row 0.001, NULL-turn row 0.0000004. M2 (this month): turn row 0.002, NULL-turn row 0.0000004. Target has open eval reservations of other turns: M1 0.010, M2 0.020.

### Scope and locks

| id | rule | smallest break | test | assert: right / broken | C |
|---|---|---|---|---|---|
| L1 | every tx starts with `_SCOPE` | leave it out in one method | FT, DT1, TU, ST, T1 | works / None, False, error or empty export | |
| L2 | `set_config(..., true)` is local | `false` | NO TEST | every budget tx sets it again: no effect on money | |
| L3 | reserve: `_LOCK_TURN` before the month row | drop or move it | RS | 2nd lock wait appears / settle finds no row, no wait | |
| L4 | close: `_LOCK_TURN` before `_MONTH_OF` | drop or move it | RS | reservation gone, used same / orphan | |
| L5 | same key on both sides, freed at commit | session lock, other key | RS | two waits, then done / hang or one wait | |
| L6 | key is per turn | constant key | NO TEST | turns only queue: no effect on money | |
| L7 | reserve: month row locked before the check | no `FOR UPDATE` | PR | 3, used 0.045 / all waiters pass | |
| L8 | close: month row before the reservation | no `FOR UPDATE`, or later | SC | `_free` succeeds / NOWAIT fails | |
| L9 | top_up: stored month locked before the check | no `FOR UPDATE`, today's month | TU held row | `_free` succeeds and False / NOWAIT fails | |
| L10 | recompute: month row locked before the read | no `FOR UPDATE` | T2 lock case | 0.004 / 0.015 (the row itself is not updated by the holder, so the old snapshot stays) | |
| L11 | tenant filter of `_LOCK_MONTH` | drop | NO TEST | RLS | |
| L12 | `_LOCK_MONTH` locks ONE month (never two budget rows in one tx) | drop `month =` | DT2 | D1 gone while this month is held / still there | |

### reserve

| id | rule | smallest break | test | assert: right / broken | C |
|---|---|---|---|---|---|
| R1 | minimum | no `max` | FT | used 0.015 / 0.001 | |
| R2 | minimum is 0.015 | 0.014725 | FT | 0.015 / 0.014725 | |
| R3 | `money()` on amount and on charge | none, or half-up | FT | 0.020001 and 0.035001 / 0.020000 or 0.035000 | |
| R4 | `ROUND_CEILING` | `ROUND_UP` | NO TEST | equal for amounts >= 0 | |
| R5 | month is UTC | `date.today()`, `now()` | FT clock | 2031-01-01 / other | |
| R6 | month computed once | second call | FT clock | all January / one February | |
| R7 | first day of the month | no `replace(day=1)` | FT clock | 01-01 / 01-31 | |
| R8 | new month row starts at 0 | 1 | FT | 0.015 / 1.015 | |
| R9 | `_ENSURE_MONTH` `DO NOTHING` | no conflict clause; `DO UPDATE SET used_usd = 0` | FT 2nd reserve | 0.035001 / None; 0.020001 | |
| R10 | limit of the own tenant (`t.id = b.tenant_id`) | drop it | DZ (own 0, public 100) | None / reservation | |
| R11 | insert filters `b.month` | drop it | PR: last month at 0 has room | 3 / 20 | C |
| R12 | insert filters `b.tenant_id` | drop it | NO TEST | RLS | |
| R13 | `<=` | `<` | PR | 3 / 2 | |
| R14 | the check adds the new amount | `used_usd <= limit` | PR | 3 / 4 | |
| R15 | column default 0 | 100 | DZ | None / reservation | |
| R16 | a turn with ledger rows is refused | drop `NOT EXISTS` | RS part 2 | None, used same / accepted | |
| R17 | only that turn's rows refuse | drop `turn_id =` in it | DT1 | C accepted / None | |
| R18 | `ON CONFLICT (turn_id) DO NOTHING` | remove | NO TEST | the primary key raises, the tx rolls back: None either way | |
| R19 | inserted turn, tenant, month, amount | wrong value | FT, ST | row as given / differs | |
| R20 | no returned row: None, no charge | charge anyway | PR | 0.045 / 0.300 | |
| R21 | `_CHARGE` adds | `used_usd = :amount` | FT | 0.035001 / 0.020001 | |
| R22 | `_CHARGE` one month | drop `month =` | FT | last month 1 / 1.035001 | |
| R23 | `_CHARGE` tenant filter | drop it | NO TEST | RLS | |
| R24 | binds `tenant_id`, `turn_id`, `budget_month` | leave one out | FT clock: all three equal this call's values | equal / missing or stale | C |
| R25 | DB error: None, no paid call | raise, or a reservation | DB | None, `retrieval_only`, 0 requests / error or requests | |
| R26 | a clean-up error stops the reserve | swallow it | NO TEST | the open dead reservation stays in `used_usd`, so the limit holds | |
| R27 | `except Exception` | `BaseException` | NO TEST | a swallowed cancel gives None = no paid call; settle always runs and releases | |

### Clean-up

| id | rule | smallest break | test | assert: right / broken | C |
|---|---|---|---|---|---|
| C1 | step 0 runs | remove | DT1 | A closed / stays | |
| C2 | 5 minutes, upper side | 6 minutes | DT1, A 5:01 | A closed / stays | C |
| C3 | 5 minutes, lower side | 4 minutes | DT1, B 4:30 | B stays / closed | C |
| C4 | direction, filter present | `>`; no filter | DT1 | A gone, B stays / reverse; both gone | |
| C5 | `<`, not `<=` | `<=` | NO TEST | two equal `now()` cannot be built | |
| C6 | tenant filter | drop | NO TEST | RLS | |
| C7 | `ORDER BY created_at` | drop | NO TEST | each turn closes alone: no effect on money | |
| C8 | one tx per dead turn | shared tx | DT2 | D1 gone while D2 waits / still there | |
| C9 | clean-up before the limit check | after | DT2 (0.030 + 0.015 > 0.040) | D3 None / accepted | |
| C10 | a dead turn counts the whole rest | use `missing_usd` (0) | DT1 | estimate 0.011 / none | |

### top_up

| id | rule | smallest break | test | assert: right / broken | C |
|---|---|---|---|---|---|
| U1 | only this turn's reservation | drop `r.turn_id` | TU exact | X 0.015 / 0.025 | |
| U2 | checks the stored month | drop `b.month = r.month` | TU this 0.015, last 1 | False / True | |
| U3 | own tenant's limit | drop `t.id = b.tenant_id` | TU over, public 100 | False / True | |
| U4 | `r.tenant_id`, `b.tenant_id` | drop | NO TEST | RLS | |
| U5 | `<=` | `<` | TU exact | True / False | |
| U6 | the check adds the amount | `used_usd <= limit` | TU over | False / True | |
| U7 | adds to `amount_usd` | `= :amount` | TU exact | Y 0.025 / 0.010 | |
| U8 | charges `used_usd` of the stored month | no `_CHARGE`; today's month | TU this = 1 | last 0.035001, this 1 / last 0.025001; this 1.01 | |
| U9 | `money()` on amount and on charge | none | TU 0.0000004 | 0.025001 and 0.040001 / 0.025000 or 0.040000 | |
| U10 | `_MONTH_OF` reads this turn | drop `turn_id =` | TU after the move (X is first in the heap; no index fits) | last month changes / this month | |
| U11 | refused or unknown turn: False | True | TU | False / True | |
| U12 | early return when `_MONTH_OF` is empty | remove | NO TEST | `_TOP_UP` then returns no row: False anyway | |
| U13 | DB error: False | raise | DB | False / raises | |

### settle and close

| id | rule | smallest break | test | assert: right / broken | C |
|---|---|---|---|---|---|
| S1 | month of the reservation | today's | ST; DT1 for the estimate | last 0.004, this 0.015; estimate in last month / this month | |
| S2 | `_MONTH_OF` this turn | drop `turn_id =` | ST | last 0.004 / 0.020 | |
| S3 | `_CLOSE` this turn | drop `turn_id =` | ST | X stays / gone | |
| S4 | `_CLOSE` deletes | read only | ST twice | 0.004 / -0.012 | |
| S5 | tenant filters; second "none: stop" | drop | NO TEST | RLS; the turn lock lets no other closer in between | |
| S6 | `_ESTIMATE` SUM: this turn | drop | DT1 | 0.011 / 0.009 | |
| S7 | `_ESTIMATE` SUM: this tenant | drop | DT1 | 0.011 / no row | |
| S8 | `_ESTIMATE` `coalesce` | drop | FA (no rows, missing None) | 0.015 / no row | |
| S9 | at most amount minus SUM | bound alone; whole amount | UM case 2 | 0.010 / > 0.05; 0.015 | |
| S10 | at most the bound | pass None | UM case 1 | bound / 0.015 | |
| S11 | the bound is used | pass 0 | UM case 1 | one row / none | |
| S12 | failed append: whole rest | 0 | FA | 0.015 / no row | |
| S13 | only above 0 | `>= 0`, no WHERE | ST (missing 0) | no `estimated` row / a row of 0 | |
| S14 | the row: `openai`, `estimated`, 0, 0, tenant, turn, month, flag true | change one | DT1, assert each column | as listed / differs | C |
| S15 | its id is new each time | constant | UM, two estimates | both settle / key error | |
| S16 | random id, not the export's uuid5 | uuid5 in Python | NO TEST | matters only if the synthetic row is already there; I6 keeps it out of a database that has the reservation | |
| S17 | `_SETTLE` releases the amount | drop `- amount` | ST | 0.004 / 0.024 | |
| S18 | `_SETTLE` keeps other spend | `used_usd = (SUM)` | UM case 2 | c + 0.015 / 0.015 | |
| S19 | `_SETTLE` rounds the SUM up (**defect 1**) | no `ceil` | SR: SUM 0.0000004 | 0.000001 / 0.000000 | C |
| S20 | `ceil` per turn | per row | SR | 0.000001 / 0.000002 | C |
| S21 | `_SETTLE` `coalesce` | drop | UZ (no rows) | 0 / NOT NULL error | |
| S22 | `_SETTLE` SUM: this turn, this tenant | drop one | ST | 0.004 / 0.005; 1.004 | |
| S23 | `_SETTLE` one month | drop `month =` | ST | this 0.015 / -0.001 | |
| S24 | rows above the amount count in full | cap at the amount | FA part 2: amount 0.015, row 0.030 | +0.030, no estimate / +0.015 | |
| S25 | no month filter on the turn SUM | add one | NO TEST | all rows of a turn have its reservation's month | |
| S26 | `missing_usd` before the SUM | after | NO TEST | it is a bind parameter of that statement | |
| S27 | drain before `missing_usd` | skip | PW | one real row / plus an estimate | |
| S28 | drain limit 1.0 s, no connection held | other value | NO TEST | a pending call still counts by its bound; a settle cut at 2 s goes to the dead-turn rule: only over-counts | |
| S29 | one tx for estimate, delete, charge | split | SC, `_SETTLE` = `SELECT 1/0` | reservation there, no estimate / one is not | |
| S30 | no `forget` after a failure or cancel | in `finally` | SC | final estimate 0.015 / none | |
| S32 | `forget` only after COMMIT | last line inside the tx | SC, COMMIT fails | final estimate 0.015 / none | C |
| S31 | `forget` after a good settle | never | UM: after settle `transport.missing_usd(turn) == 0` | 0 / bound | C |

### Transport

| id | rule | smallest break | test | assert: right / broken | C |
|---|---|---|---|---|---|
| X1 | filed before `send` | after the reply | CP | bound / 0 | |
| X2 | no await between filing and `send` | add one | NO TEST | would only count an unsent call | |
| X3 | turn from the argument, else the contextvar | contextvar only | K: `turn_id=` given, nothing bound (PW: contextvar) | bound / 0 | C |
| X4 | no or bad turn: no entry, call goes on | raise | BI | reply / raises | |
| X5 | local 413 files nothing | file before the size check | Z | 0 / bound | |
| X6 | ConnectError, ConnectTimeout, PoolTimeout: 0 | drop one | Z, each | 0 / bound | |
| X7 | only those three | `TransportError` | K, ReadTimeout | bound / 0 | |
| X8 | not 2xx and < 500: 0 | drop | Z: 401, 404, 413, 429 | 0 / bound | |
| X9 | 3xx too | `400 <= s` | Z: 302 | 0 / bound | C |
| X10 | `< 500` | `<= 500` | K, bare 500 | bound / 0 | |
| X11 | 2xx stays until the commit | all `< 500` | DR, O | bound / 0 | |
| X12 | >= 500 with `x-kong-response-latency`: 0 | drop; `> 500` | Z: 500, 503 | 0 / bound | |
| X13 | X12 only for >= 500 | any status | NO TEST | a 2xx that Kong made itself was not billed | |
| X14 | 502, 503, 504 from `awselb/`: 0 | drop one | Z, each | 0 / bound | |
| X15 | only with that header | any 502 | K, proxied 502 | bound / 0 | |
| X16 | only those three | any >= 500 from the ALB | K: 500 with `server: awselb/2.0` | bound / 0 | C |
| X17 | a cancel keeps the entry | remove on `BaseException` | CP | bound / 0 | |
| X18 | commit removes the entry | never | CR | 0 / bound | |
| X19 | commit removes only its own call | pop the turn | K: two ReadTimeouts, then a 200 on that turn | b1 + b2 / 0 | C |
| X20 | sum over all calls of the turn | last, max, one key per turn | K: two ReadTimeouts | b1 + b2 / one of them | C |
| X21 | failed or timed-out append: None | remove, or keep the bound | CR | None / 0 or bound | |
| X22 | one None makes the turn None | skip the Nones | CR: failed append and a ReadTimeout | None / b | C |
| X23 | no entry: 0 | None | Z | 0 / None | |
| X24 | `forget` pops one turn | clear all | CR | second turn's bound / 0 | |
| X25 | a late failure does not file again | set without a check | CR | 0 / None | |
| X26 | drain waits for that turn's writes | none, or all | DR | 0 after the gate; other turn returns at once / bound; waits | |
| X27 | drain does not cancel | `gather`, `wait_for` | DR | row lands later / lost | |
| X28 | no writes: return | `asyncio.wait` of nothing | UZ | settles / ValueError | |
| X29 | shutdown drains | remove | LS | row there at exit / not | |
| X30 | at most `DB_POOL_SIZE` writes inside `append` | no semaphore | CAP: pool + 3 | pool / pool + 3 | |
| X31 | the wait for a slot is inside the limit L | semaphore outside | CAP: all started at once, L = 0.5 s, gate shut, `drain(limit_s=0.75)` | no write pending / 3 pending until 2L | C |
| X32 | each id parsed alone; a bad one is NULL | one `try` | BI: three cases, one bad field each | other two kept / row lost or all NULL | C |
| X33 | input tokens = body bytes, in entry and in row | bytes / 3 | K; `bound()` tests | equal / a third | |
| X34 | all input at the cache-write price | input price | K on terra or luna (1.25 against 1.00) | equal / lower | |
| X35 | output = `max_completion_tokens`, else 1200 | ignore it; 0 | K: 100, and null | 100, 1200 / other | |
| X36 | embeddings: output 0 | 1200 | NO TEST | its output price is 0 (`prices.py:28`) | |
| W1 | `main.py`: the budget reads the SAME transport that sends | a second `KongTransport` for the budget | LS client test: `chat.budget._transport is transport` | same / other: `missing_usd` is always 0, every unanswered call is lost | C |

### Export

| id | rule | smallest break | test | assert: right / broken | C |
|---|---|---|---|---|---|
| E1 | key and month filter from one `this_month()` | second call; `date.today()` | T9: export, no `--key`, FT's clock, eval rows in 2031-01 and 2031-02 | `ledger/2031-01.jsonl` with the January row / other | C |
| E2 | ledger rows by `month` | no filter; by `ts` | T1 | exact id set / more | |
| E3 | NULL-tenant rows of the month | not read; no filter | T1 | exact id set / differs | |
| E4 | ledger read filters the tenant | drop | T4 (public and eval are read later) | total 0.015 / 0.017 | |
| E5 | one REPEATABLE READ tx per tenant | READ COMMITTED | T4 | 0.015 / 0.004 | |
| E6 | READ ONLY; NULL rows read once | drop | NO TEST | the merge by id removes repeats: no effect on money | |
| E7 | reservations of the month only | drop | T1 | 3 synthetic rows / 4 | |
| E8 | synthetic SUM: this tenant | drop | T1 | 0.0109996 / 0.0099996 | |
| E9 | synthetic SUM: this turn | tenant total | T1, assert the cost | 0.0109996 / 0.0109992 | C |
| E10 | synthetic cost is exact | `money()` | T1 | "0.0109996", target A 0.015001 / "0.011", 0.015002 | C |
| E11 | synthetic row: uuid5 id, `ts` = `created_at`, tenant, turn, month, true, `openai`, `estimated`, 0, 0, null | change one | T1, assert the whole row | equal / differs | C |
| E12 | only when amount minus SUM > 0 | `>= 0`; no check | T5: open turns with rows of 0.015 and 0.020 against 0.015 | no row / a row of 0; of -0.005 | C |
| E13 | tenants from all months | this month | T1 | TB's row / missing | |
| E14 | `eval` always visited | drop | T1 | TE's row / missing | |
| E15 | `public` always visited (**defect 2**) | drop | T5: public open 0.015, no ledger row in any month, not in the old object | its row / missing | C |
| E16 | tenants of old synthetic rows visited | drop | T5: open 0.030, no ledger row, old row 0.015 | "0.03" / "0.015" | |
| E17 | settled here: old synthetic row goes | keep | T5: old 0.015, real 0.004 | gone / there | |
| E18 | turn unknown here: old synthetic row stays | drop all | T5 | there / gone | |
| E19 | open here with nothing left: old one goes | drop only if replaced | T5: E12's turns with old rows | gone / there | C |
| E20 | an old REAL row this database lacks stays (**defect 4**) | keep only synthetic old rows | T5: E21's row | there, unchanged / lost | C |
| E21 | synthetic = `id == uuid5(turn_id)`, not by model or flag | test `model == 'estimated'` | T5: E20's row, 0.5, has a random id, `estimated` true, model `estimated`, and a `turn_id` that has another ledger row here | there / dropped as known | C |
| E22 | old rows of other months stay | filter by month | T5: old last-month row 0.25, id unknown here | there / lost | C |
| E23 | equal id: the database wins | old wins | T5: database 0.004, old 0.5 | "0.004" / "0.5" | C |
| E24 | known: a ledger row with ANOTHER id | any id | T5: a last-month synthetic row that is in the old object and, same id, in this ledger; no other row of its turn | there / dropped, and the month filter does not bring it back | C |
| E25 | known: reservation half, on export | drop | NO TEST | with a key of one month (known limits): an open turn's old row has the same id as the new one, or the turn has ledger rows; the shared helper is proved by I6 | |
| E26 | object read before the database | after | T6 | exit 1 / 0 | |
| E27 | create with `IfNoneMatch="*"` | none | T6 create | writer's bytes stay / overwritten | |
| E28 | replace with `IfMatch` | none | T6 replace | writer's bytes stay / overwritten | |
| E29 | unreadable old object: exit 1, no write | treat as empty | T6: `b"x\n"` | exit 1, same bytes / replaced | C |
| E30 | any other read error: exit 1 | treat as missing | NO TEST | `IfNoneMatch="*"` still refuses to overwrite | |

### Import and recompute

| id | rule | smallest break | test | assert: right / broken | C |
|---|---|---|---|---|---|
| I1 | missing object: exit 0 | 1 | T9 | 0 / 1 | |
| I2 | any other S3 error: exit 1 | treat as missing | T9: missing bucket | 1 / 0 | C |
| I3 | the whole file is checked first | drop a check of P5 | T3, a good line before each bad one | exit 1, 0 rows / rows | |
| I4 | file total fits `numeric(12,6)` | drop | T3: two rows "999999" | exit 1, 0 rows / rows, then an overflow | C |
| I5 | known: ledger half | drop | T2: A settled, import again | 0.004 / 0.015 | |
| I6 | known: reservation half (**defect 3**) | drop | T2: T0's synthetic row is in the file (assert it); after the import a real row 0.004, settle | B this month 0.004, no uuid5 row / 0.019, one uuid5 row (measured) | C |
| I7 | only synthetic rows of a known turn are skipped | skip all its rows, or by model | T2: file plus one row 0.001 of A's settled turn, random id, model `estimated` | 0.005 / 0.004 | C |
| I8 | synthetic rows go in first | last | T1 | A 0.015001 / 0.004002 | |
| I9 | one tx for all inserts | per tenant | T7, unknown tenant last | 0 rows / some | |
| I10 | the tenant must exist, checked before the inserts commit | no check | T7: exit 1 AND 0 ledger rows | exit 1, 0 rows / exit 1 from the `tenant_budget` FK at recompute, but the rows stay (measured) | |
| I11 | NULL tenant: no check, no recompute | check it | T1 | exit 0 / 1 | |
| I12 | `ON CONFLICT (id) DO NOTHING` | none | T1, second import | exit 0 / 1 | |
| I13 | every column is written, `ts`, `month`, `estimated` too | leave one out | T1: export from source and from target to FRESH keys | equal bytes / differ | C |
| I14 | inserts commit before recompute | recompute first, or inside | T1, empty target | totals / 0 | |
| I15 | recompute each (tenant, month) of the file | only new rows | T1: used set to 0, import again | restored / 0 | |
| I16 | one tx per (tenant, month) | one for all | NO TEST | only two imports at once can deadlock; one aborts, a rerun heals it | |
| I17 | a month whose only row was skipped as known is recomputed too | leave it out | NO TEST | the reserve or settle that made the turn known already set that month: same value | |
| M1 | `_ENSURE_MONTH` first | drop | T1 | row / no row | |
| M2 | ledger part: this tenant | drop | T1 | B 0.015 / more | |
| M3 | ledger part: this month | drop | T9 | M1 0.011001 / 0.013002 | |
| M4 | rows of open turns are left out | drop `NOT EXISTS` | T2, A open | 0.015 / 0.019 | |
| M5 | only the rows of THAT turn | drop `r.turn_id = l.turn_id` | T9 | 0.011001 / 0.010 | |
| M6 | NULL-turn rows count | `NOT IN` | T9 | 0.011001 / 0.011 | |
| M7 | group by `coalesce(turn_id, id)` | `turn_id` | SR | 0.000003 / 0.000002 | |
| M8 | `ceil` per group | none; per row; on the total | SR | 0.000003 / 0.000001; 0.000004; 0.000002 | |
| M9 | ledger part `coalesce` | drop | T2, A open (its only row is left out) | 0.015 / NOT NULL error | |
| M10 | reservation part `coalesce` | drop | SR | 0.000003 / NOT NULL error | |
| M11 | open amounts are added | drop | T2, A open | 0.015 / 0 | |
| M12 | reservations of the month | drop | T9 | 0.011001 / 0.031001 | |
| M13 | updates one month | drop | T9 | M1 0.011001, M2 0.022001 / equal | |
| M14 | `r.tenant_id`, reservation and outer tenant filters | drop | NO TEST | RLS | |

### mtd and D20

| id | rule | smallest break | test | assert: right / broken | C |
|---|---|---|---|---|---|
| P1 | sums all months | this month | T8: 11 + 10 | 3 / 0 | |
| P2 | `>=` | `>` | T8: 20 | 3 / 0 | |
| P3 | the configured limit, default 20 | fixed 20; other default | T8: 21 with limit 22; 19.99 and 20 | 0; 0 and 3 / 3; differs | |
| P4 | missing or empty object: 0 | error | T8 | 0 / 1 | |
| P5 | other errors: 1 | as missing | T8: no bucket, denied, bad line | 1 / 0 | |
| P6 | needs no database or Kong key | `Settings()` | T8, env removed | 0 or 3 / 1 | |
| P7 | default key of the UTC month | own clock | T8: FT's clock, 21 at `ledger/2031-01.jsonl` | 3 / 0 | C |
| P8 | limit > 0 | allow 0 | `test_settings.py` | refused / accepted | |
| D1 | answer: the full worst case W | only the difference | A20 | `top_ups == [W]` / `[W - 0.015]` | |
| D2 | before the call, of the body sent | after; other body | A20, read in the handler | W <= held - 0.015 / not | |
| D3 | refused: no answer call | ignore False | A20 refused | 0 requests / 1 | |
| D4 | W = bytes, cache-write price, output cap | bytes / 3; input price; no output | A20, own arithmetic | equal / too small | |
| D5 | `ensure_ascii=False` | `True` | NO TEST | only holds more | |
| D6 | the excess includes 3 embeds | none; one | R20 | held = need, about 0.0247 / 0.0188; 0.0208 | |
| D7 | only the excess over 0.015 | the whole sum | R20: `held == need` | equal / need + 0.015 | C |
| D8 | only if > 0 | no guard | A20, plain question | `[W]` / a negative amount first | |
| D9 | `>`, not `>=` | `>=` | NO TEST | adds 0 | |
| D10 | before the rerank call | after | R20, read in the handler | need / 0.015 | |
| D11 | refused: no rerank | ignore False | R20 refused | no `/aux` / one | |
| D12 | a retry tops up W; refused: no retry | bytes / 3; ignore False | RT | amount by bytes, one call / less; two | |

### Edits to plan.md attempt 3

Everything else in plan.md stays. Its table "Money rules" becomes a pointer to this section. Write the "Data" values above into the steps.

| Step, test | New data and assert | Rows |
|---|---|---|
| 4 Z | add 302: 0 | X9 |
| 4 K | `turn_id=` given and nothing bound; 500 with `server: awselb/2.0` stays; two ReadTimeouts on one turn: b1 + b2; then a 200 on it, drained: still b1 + b2 | X3, X16, X19, X20 |
| 4 CR | a failed append and a ReadTimeout on one turn: None | X22 |
| 4 BI | three cases, one bad field each | X32 |
| 4 CAP | limit L patched to 0.5 s, gate shut, pool + 3 writes started AT ONCE (`gather`): at most pool inside `append`; `drain(limit_s=0.75)` leaves no pending write and `missing_usd` is None | X31 |
| 5 LS client test | also `chat.budget._transport is transport` | W1 |
| 5 FT | last month's `used_usd` is 1, limit 100; assert the three contextvars | R24 |
| 5 PR | last month's row at 0 exists | R11 |
| 5 DT part 1 | ages `interval '5 minutes 1 second'` and `'4 minutes 30 seconds'`; assert each column of the estimated row | C2, C3, S14 |
| 5 SR | two rows of 0.0000002: settle gives 0.000001. Then `recompute` with the two NULL rows of 0.0000004: 0.000001 + 0.000001 + 0.000001 = 0.000003 | S19, S20 |
| 5 SC | after the `SELECT 1/0` step (patch undone): the admin adds a trigger function that raises and `CREATE CONSTRAINT TRIGGER ... AFTER DELETE ON budget_reservation DEFERRABLE INITIALLY DEFERRED FOR EACH ROW`, so COMMIT fails: `settle` raises, reservation there, no estimate; drop the trigger; the final settle writes the whole amount | S32 |
| 5 UM | after the settle of case 1: `transport.missing_usd(turn) == 0` | S31 |
| 6 R20 | `held == need`, not `>=` | D7 |
| 7 T1 | data above; the whole synthetic row of TA; target A 0.015001, B 0.015, public 0.003, eval 0.015; both second exports go to fresh keys, and one more to the first key changes nothing | E9, E10, E11, I13 |
| 7 T2 | tenant B with T0 (no row) and one NULL-turn row 0.001 of last month; assert that T0's uuid5 row IS in the file; import: no row with that id in the ledger, B 0.015; real row 0.004, settle: B this month 0.004 (I6). At the end A's file plus one row (I7) | I6, I7 |
| 7 T3 | a file of two rows "999999" | I4 |
| 7 T5 | public open with no row; the rows of E12, E19, E20 to E24 | E12, E15, E19-E24 |
| 7 T6 | old object `b"x\n"`: exit 1, bytes unchanged | E29 |
| 7 T8 | default key under FT's clock | P7 |
| 7 T9 | data above; import from a missing bucket: 1; export with no `--key` under FT's clock | I2, E1 |

Traps: A20 needs a plain question (no control characters), or D8 loses its proof. The T9 amounts differ per month on purpose. In T5 only E15 uses `public`. A tenant other than `public` and `eval` is exported only if it has a ledger row in some month or a synthetic row in the old object: give each such test tenant one.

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
8. **(c)** Each id is parsed on its own: a bad one is stored as NULL (month: the current UTC month), with one error line that names the field only. A row with NULL turn is in export and `mtd`, not in that turn's `used_usd`. (N5) A row with NULL tenant is also outside `used_usd`: settle and `_RECOMPUTE` filter on `tenant_id`. No caller can produce either today.
9. **(d)** Cap = `DB_POOL_SIZE`, no new setting. asyncpg `command_timeout` stays with `follow-ups/E2-T11-frozen-database-limits.md`: engine-wide, and one probe run left a broken pooled connection.
10. **(g)** Settle is one transaction: cancelled halfway, it rolls back, entries and reservation stay, and a second settle or the dead-turn rule finishes. Run twice, the second finds no row.
11. Index `llm_ledger (turn_id)`: the SUM runs under the row lock; 11.6 ms without it and 0.039 ms with it at 500,000 rows.
12. `fa_eval` inserts into `llm_ledger` only with the `eval` tenant (ticket line 28). Arch 05 line 70 is looser. E5 must bind the eval tenant, or its rows are refused.
13. Import of a tenant that is not in the target: exit 1, nothing inserted. Import of a missing object: exit 0.
14. (Attempt 2) The rule list above is settled here, with test data only: no production rule, test or count changed. Rows marked NO TEST are accepted as such.

For the executor's `decision.md`: 1, 2, 3, 5, 6, 12, and (N7) the one under-count that the arch orders: an ALB 502 after a Kong task dies mid-call costs 0. Follow-ups:
- Sage arch: 05 5.3 (ledger `cost_usd` is plain numeric, the rounding rule), 9.5 (turn lock, bytes bound).
- E7-T17: export runs while the api still serves, so a turn reserved after it is lost. (N6) A turn reserved before it can also top up and spend after it; the file holds the amount at the snapshot (P5 L2).
- E7 IAM: `s3:ListBucket`, else a missing object looks like 403 and `mtd` exits 1. Keep the ALB `server` header on.
- E5-T3: reuse the public row writer.

Known limits, the first two named in P5: a tenant whose first turn ever is open and has no ledger row is not exported (at most its open reservations); an old open-turn row imported into the same database after that turn settled with no spend is over-counted (measured). Third (attempt 2, reasoned): one key belongs to one month. An export with an explicit `--key` onto an object of another month drops that month's synthetic rows of turns known here and does not write their real rows. The default key never does this; say so in the module docstring.

## Unverified

- The new code does not exist. The SQL was measured as a copy, 0010 on a copy of the worktree. The ticket's tests must prove both again.
- The rule list: the checker measured the main numbers with the SQL and a Python copy of export and import; transport, `mtd`, D20 and most export rows are hand arithmetic. The D20 sizes are P3's measurements; U10 and S2 rely on a small table being read in heap order.
- OpenAI billing of failed, timed-out or cancelled calls: treated as billed. The tokenizer and hidden tokens of the served models: E9-T1.
- ALB headers: AWS docs only. Demo value: a stub reply with `server: awselb/2.0`.
- S3: moto only; its conditional put is not atomic.
- Export SQL, REPEATABLE READ through SQLAlchemy and the line model: not run; P5 T1, T2 and T4 prove them.
- A network partition with no reset, and the time `tracer.shutdown()` needs in the last second of the grace period.
- Unit tests: the checker of attempt 1 ran them on a copy with part of the change (631 passed; config base class and class move not applied). `check_compose.sh` and `check_image.sh` were not run with the changes.
- Leftover: a probe made `backend/.venv` (pip only, git-ignored) in the worktree. Remove it before `poetry run` there, since Poetry may pick it up. `research/probe/budget-races.out` is a failed run; the valid output is in `probe/sql-races/`.
