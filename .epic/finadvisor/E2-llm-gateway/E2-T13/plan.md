# E2-T13 plan

`W` = `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T13`; `R` = `/Users/keshav/Projects/sage/.epic/finadvisor/E2-llm-gateway/E2-T13/research`. Paths without a prefix are under `W/backend/`. `R/../research.md` wins over every file in `R`. `R/../research-check.md` notes N1 to N4 are part of this plan.

## Criteria

What each test does is written in the edit step that owns it (tests of a step are written first).

B = `tests/integration/test_budget.py` (new, integration). E = `tests/integration/test_ledger_export.py` (new, integration).

1. First turn of a month or tenant: row created, `used_usd` = reservation (>= 0.015), last month's row unchanged, month is the UTC month -> B::test_first_turn_of_new_month (integration)
2. Room for 3: 20 parallel reserves give 3 and 17 None, never over the limit; top_up over the limit is False and changes nothing; top_up of a last-month reservation changes last month's row -> B::test_parallel_reserves, B::test_top_up (integration)
3. Dead turn: a reserve 5 min later adds one `estimated` row; a younger reservation of another turn survives that reserve; a last-month dead turn changes last month; late settle changes nothing -> B::test_dead_turn (integration)
4. Settle twice counts once; failed append counts the whole reservation; an upper-bound row above the amount counts in full; a ledger write still pending at settle is counted once; a settle of a last-month reservation changes last month only -> B::test_settle_twice, B::test_settle_failed_append, B::test_settle_waits_for_pending_write (integration)
5. Tenant at its limit: `degraded retrieval_only`, passages, `done`, no Kong request; another tenant live; embed and rerank rows carry tenant, turn, month -> B::test_chat_over_budget (integration)
6. RLS and grants of the three roles -> B::test_budget_grants_and_rls (integration)
7. Export/import keep totals and exact keys, repeats change nothing; open turn counted once; a bad line imports nothing -> E::test_roundtrip_keeps_tenant_totals, E::test_import_with_open_turn, E::test_bad_line (integration)
8. `mtd` exits 3 at 21, 0 at 19.99 and with no object; no `LLM_MONTHLY_HARD_STOP_USD` -> E::test_mtd_exit_codes, B::test_no_global_stop (integration)
9. Not reached or 429: cost 0, no row, whole reservation returned -> B::test_unreached_and_429_cost_zero (integration)
10. Default budget 0: reserve returns None -> B::test_default_budget_zero (integration)
11. Database failing: reserve None, no Kong request -> B::test_reserve_db_error (integration)
12. Rerank timeout after sending: one `estimated` row; its cost is the bound of the sent call, not the whole reservation; connect error, Kong 401/404/429, ALB 502/503/504, provider 429: none -> B::test_settle_usage_missing (integration)

Points of research.md "Tests" (`T` = `tests/llm_gateway/test_transport_ledger.py`, unit):

- (a) drain and late row -> T::test_drain_waits_then_leaves_pending; `tests/test_lifespan.py`::test_shutdown_drains_ledger_writes (unit); settle itself drains: B::test_settle_waits_for_pending_write (integration)
- (b) outcomes -> T::test_unbilled_outcomes_leave_nothing, T::test_billable_outcomes_stay_missing, T::test_cancel_points_stay_missing, T::test_open_stream_is_missing, T::test_committed_row_closes_entry
- (c) bad ids -> T::test_bad_id_writes_row_with_null
- (d) cap -> T::test_ledger_writes_are_capped
- (e) rounding -> B::test_small_cost_rounds_up (integration)
- (f) closed turn -> B::test_reserve_against_settle (integration)
- (g) settle cancelled -> B::test_settle_cancelled (integration)
- D20 -> `tests/chat_pipeline/test_budget_calls.py`::test_no_answer_call_above_reservation, ::test_rerank_excess_is_topped_up_or_skipped; `tests/chat_pipeline/test_steps.py` ROWS "answer top_up refused" (unit)
- Export T4 to T9 -> E::test_export_reads_one_snapshot, E::test_export_merge_old_rows, E::test_export_conflict, E::test_import_unknown_tenant, E::test_mtd_exit_codes, E::test_import_runner_file (integration)

No `parametrize` in B or E, so B collects 17 tests and E collects 9.

## Money rules and the test that goes red

| Rule broken | Red test |
|---|---|
| month: reserve not UTC, computed twice, or not bound for ledger rows | B::test_first_turn_of_new_month |
| month: settle or dead turn uses today (charge; estimated row) | B::test_settle_twice; B::test_dead_turn |
| month: top_up checks, locks or charges today's | B::test_top_up |
| month: export filter (ledger, NULL tenant, reservations) | E::test_roundtrip_keeps_tenant_totals |
| month: recompute filters; mtd sums all months | E::test_import_runner_file; E::test_mtd_exit_codes |
| tenant: ledger SUM in estimate / settle | B::test_dead_turn, B::test_settle_twice |
| tenant: export SUM, recompute ledger / export ledger read | E::test_roundtrip_keeps_tenant_totals / E::test_export_reads_one_snapshot |
| tenant: visit set (all months, public, eval / old object) | E::test_roundtrip_keeps_tenant_totals / E::test_export_merge_old_rows |
| turn: month lookup, delete, SUM, top_up of the one turn; transport per turn | B::test_settle_twice, B::test_dead_turn, B::test_top_up; T::test_drain_waits_then_leaves_pending, T::test_committed_row_closes_entry |
| age: 5 minutes | B::test_dead_turn |
| order: turn lock first | B::test_reserve_against_settle |
| order: month row before reservation row (settle, top_up) | B::test_settle_cancelled, B::test_top_up |
| order: row lock before the check | B::test_parallel_reserves, B::test_top_up, E::test_import_with_open_turn |
| order: dead turns first, one transaction each | B::test_dead_turn part 2 |
| order: settle in one transaction, forget after commit | B::test_settle_cancelled |
| order: drain before settle | B::test_settle_waits_for_pending_write |
| order: import reservation rows first; inserts commit before recompute | E::test_roundtrip_keeps_tenant_totals; E::test_import_with_open_turn |
| order: export reads object, then one snapshot | E::test_export_conflict; E::test_export_reads_one_snapshot |
| order: import all or nothing | E::test_bad_line, E::test_import_unknown_tenant |
| rounding: `money()`; per-turn ceil and grouping | B::test_first_turn_of_new_month, B::test_top_up; B::test_small_cost_rounds_up |
| limit: `<=`, the tenant's own limit, minimum 0.015 | B::test_parallel_reserves, B::test_top_up, B::test_default_budget_zero, B::test_first_turn_of_new_month |
| limit: estimate is at most amount minus sum, and at most the bound | B::test_settle_usage_missing |
| limit: mtd `>=`, configured value, default key | E::test_mtd_exit_codes |

No test can go red, by design: the `tenant_id` filters on `tenant_budget` and `budget_reservation` (RLS holds the same rule, proved by B::test_budget_grants_and_rls); `ORDER BY created_at` of dead turns (no money effect); `missing_usd` read before the SUM (it is a bind parameter of that statement); no month filter on the per-turn SUM (a turn's rows all have its reservation's month).

## Edits (in order)

### 0. Read before editing: where the parts are wrong (research.md version, in words)

- "Open" means any `budget_reservation` row. There are no closed markers and no `amount_usd > 0` filter anywhere (P5 `ledger-export.md` says otherwise). Settle deletes the row.
- A failed ledger append is `None` = "the whole rest", never `Decimal("Infinity")` (P2). Entry type is `Decimal | None`. The min/LEAST runs in SQL `_ESTIMATE`, not in Python.
- Missing `usage` is priced at body bytes, NOT bytes / 3 (P2 says keep bytes / 3: wrong).
- Import and recompute use P1's `_RECOMPUTE`, not the UPDATE statement in P5 step 4.
- The per-turn SUM in export filters `tenant_id` as settle does (no month filter). P5 says "no tenant filter": wrong, the ledger policy is `USING (true)`.
- Answer call: `top_up` the FULL worst case of the body on every answer call, not the difference and not "only when over the reserved amount" (P4 "For the plan" says that: wrong). Only the rerank tops up just its excess.
- Settle's estimate is the smaller of "amount minus ledger sum" and the sum of the bounds of unanswered calls, not the whole "amount minus sum" of the ticket line. Failed append and dead turn count the whole rest.

Money rules to keep exactly: lock order 1 turn advisory lock, 2 one `tenant_budget` row, 3 that turn's reservation row. One transaction never holds two budget rows. Lock and read are separate statements. `missing_usd` is read before `_ESTIMATE` runs its SUM. A call is filed BEFORE `http.send`. READ COMMITTED on the budget engine (set no isolation level).

### 1. Migration and lists (criterion 6)

1. New `migrations/versions/0010_tenant_budgets.py`: copy `R/probe/0010_tenant_budgets.py` unchanged (its code equals `R/migration-tests-guards.md` "1. Migration"). Keep `OWNER TO fa_owner` and `llm_ledger_turn_idx`.
2. `src/db/rls.py`: `"llm_ledger": ("read", "insert", "read_worker", "insert_worker", "insert_eval")`, `"tenant_budget": _SHARED`, `"budget_reservation": _SHARED`; docstring names 0010.
3. Head pins 0009 -> 0010 and the RLS/table/grant/default lists: see "Also touched". Follow the table in `R/migration-tests-guards.md` "3. Table, policy, grant, column and default lists" line by line.
4. New B with `test_budget_grants_and_rls`: as each of `fa_app`, `fa_worker`, `fa_eval` (`rls_support.session`/`principal`): another tenant's budget rows cannot be read, updated, inserted or deleted; `fa_eval` writes only under the eval tenant (also with `app.tenant_id` = another); nobody can update `tenants.monthly_budget_usd` or delete `tenant_budget`; `fa_worker` and `fa_eval` (eval `tenant_id` only) can insert into `llm_ledger`.

Check: `test_migrations.py`, `test_v3_schema.py`, `test_rls_roles.py`, `test_leak_matrix.py`, the new test.

### 2. Config (criteria 8)

`src/config.py`: new `class LedgerStoreSettings(BaseSettings)` above `Settings`, holding the `model_config` (moved), `persist_bucket`, `s3_timeout_s`, `s3_max_attempts`, the `_unfilled_is_unset` validator (moved) and `preflight_ledger_max_usd: Decimal = _env("PREFLIGHT_LEDGER_MAX_USD", default=Decimal("20"), gt=0)`. Then `class Settings(LedgerStoreSettings)`; no field stays duplicated. `mtd` needs no `DB_*` or Kong key.
`W/.env.example` (next to `S3_MAX_ATTEMPTS`): a comment and `PREFLIGHT_LEDGER_MAX_USD=20`. `W/docker-compose.yml` `x-backend-env`: `PREFLIGHT_LEDGER_MAX_USD:`. `tests/test_settings.py`: default 20, `0` rejected, `LedgerStoreSettings` builds with `DB_*` and `KONG_LLM_API_KEY` removed.

### 3. Bound function, rerank body, gateway top_up (D20)

1. `src/llm_gateway/meter.py`: `def worst_case_usd(body: dict[str, Any]) -> Decimal`, text in `R/reservation-size.md` "Edit points" (imports `json`, `Any`).
2. `src/retrieval/rerank.py:114-134`: move the body into `def rerank_body(query: str, docs: list[str], settings: Settings) -> dict[str, Any]`; `rerank` calls it. No new import.
3. `src/llm_gateway/gateway.py`: `_top_up(request, body) -> bool` keeps its signature (E2-T12 calls it) and its `try`; the body becomes `return await self._budget.top_up(request.tenant_id, request.turn_id, worst_case_usd(body))`. Drop `import json` and the `cost_usd` import.
4. `tests/llm_gateway/test_retry_top_up.py:59`: `tokens = len(sent[0].content)`.

### 4. Transport (criteria 9, 12; points a to d)

`src/llm_gateway/transport.py`. Interface (`R/ledger-gaps.md` "Interface for settle", with the overrides above):

```python
async def drain(self, turn_id: UUID | None = None, *, limit_s: float) -> None   # None: every write
def missing_usd(self, turn_id: UUID) -> Decimal | None   # 0: nothing; None: an append failed
def forget(self, turn_id: UUID) -> None
```

- State: `_writes: dict[asyncio.Task[None], str | None]` (task -> turn; `len` and `gather(*_writes)` in merged tests keep working); `_open: dict[str, dict[object, Decimal | None]]` (turn -> call key -> bound); `_slots = asyncio.Semaphore(settings.db_pool_size)`.
- Turn key = `str(UUID(str(value)))`; a missing or bad turn gives no key, silently.
- One method `_bound_tokens(request, role, body) -> tuple[int, int]`: `(len(request.content), int(body.get("max_completion_tokens") or default_out))`, `default_out` = 0 for embeddings else `answer_max_completion_tokens`. Used by BOTH the estimated row in `_append` (replaces bytes / 3; drop the shortcut comment, say "a token is at least one byte; E9-T1 checks") and the entry bound `cost_usd("openai", str(body.get("model")), n, 0, n, out)`.
- **N1:** the bound is computed only when the call has a turn key, and a body with no `model` or `max_completion_tokens: null` must work. Do not call `worst_case_usd` here.
- `_send(role, body, headers, turn, *, stream, timeout_s=None)`: after the local 413 check (which files nothing), if `turn`: file the entry and set `request.extensions["fa_call"] = (turn, key)`, with NO await between filing and `http.send`. Store no request or prompt in `_open`. Remove the entry only on the zero list:
  - `except (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout)`: remove, re-raise;
  - reply not 2xx and status < 500;
  - status >= 500 with header `x-kong-response-latency`;
  - status 502, 503 or 504 with header `server` starting `awselb/`.
  Every other exception (also `CancelledError`) and every other status keeps the entry.
- `_append`: `async with asyncio.timeout(LEDGER_WRITE_LIMIT_S), self._slots:` around `ledger.append`; after the commit remove the entry; in `except` set it to `None`. Change only an entry still in `_open` (never re-create after `forget`).
- Ids (c): parse `tenant_id`, `turn_id`, `month` one by one; a `ValueError` gives None (month None = current UTC month in SQL) and one `log.error("ledger_bad_id", field=...)`, never the value.
- `drain`: pick the writes of that turn (all for None); if none, return (`asyncio.wait` of an empty set raises); else `await asyncio.wait(writes, timeout=limit_s)`. Never `gather` or `wait_for` (they cancel).
- `missing_usd`: sum of the turn's bounds; None if any is None; `Decimal(0)` if no entry. `forget`: pop the turn.

Tests in T (all with a turn id, asserting `missing_usd`):
- test_drain_waits_then_leaves_pending: gated `FakeLedger`; `drain` with a short limit returns with the write pending and the bound still counted; open the gate, drain, 0; drain of another turn does not wait and its `missing_usd` is 0 while the first is pending.
- test_unbilled_outcomes_leave_nothing: ConnectError, ConnectTimeout, PoolTimeout, 401, 404, 413, 429, local 413, 500 and 503 with `x-kong-response-latency`, 502/503/504 with `server: awselb/2.0`; 0 and no rows; post_json and stream.
- test_billable_outcomes_stay_missing: ReadTimeout, WriteTimeout, ReadError, RemoteProtocolError, bare 500, Kong-proxied 502 (`via`, no response-latency header): bound from the sent bytes. One case with no `model` and `max_completion_tokens: null` (N1).
- test_cancel_points_stay_missing: cancel before headers (post_json and stream) and in a post_json body.
- test_open_stream_is_missing: inside `async with transport.stream(...)` the bound counts; after exit and drain 0.
- test_committed_row_closes_entry: 2xx leaves 0; failing ledger gives None; `forget` gives 0 and leaves the entry of a second turn; a write failing after `forget` leaves 0.
- test_bad_id_writes_row_with_null: row written with NULL field, one `ledger_bad_id` line with the field name only.
- test_ledger_writes_are_capped: more writes than `DB_POOL_SIZE` against a gated ledger: at most that many inside `append`; with a small patched `LEDGER_WRITE_LIMIT_S` the waiters fail and give None.
- Change `bound()` at lines 109-111 to `return len(sent.content)` (docstring: body bytes). `test_payload.py::test_post_json[*]` and `test_null_max_completion_tokens_is_estimated` must stay green.

### 5. TenantBudget replaces the placeholder (criteria 1-6, 9-12; e, f, g)

1. `src/llm_gateway/budget.py`: keep `Reservation`, `Budget`, `turn_amount_usd`; delete `AlwaysAllowBudget`; update the module docstring.
   - `RESERVE_MIN_USD = Decimal("0.015")`, `SETTLE_DRAIN_S = 1.0`, `def money(value: Decimal) -> Decimal` (quantize 0.000001, `ROUND_CEILING`), `def this_month() -> date` = `datetime.now(UTC).date().replace(day=1)` (`from datetime import UTC, date, datetime`; a test patches `budget.datetime`).
   - SQL: copy all 13 statements from `R/budget-sql-races.md`, heading "Answer > SQL (paste)", unchanged (keep every `CAST` and `tenant_id` filter). Order per method: same file, "Transaction order". `:t` of `_SCOPE` and `:key` of `_LOCK_TURN` are str.
   - `class TenantBudget: __init__(self, sessions: async_sessionmaker[AsyncSession], transport: KongTransport)`.
   - `reserve(tenant_id, turn_id, amount_usd) -> Reservation | None`: ONE `try`, `except Exception` (not BaseException) logs `budget_reserve_failed` (class name only) and returns None; no inner `try`. `amount = money(max(amount_usd, RESERVE_MIN_USD))`, `month = this_month()`, called once and passed on. Step 0: tx `_SCOPE`, `_DEAD_TURNS`; then `await self._close(tenant_id, turn, dead=True)` per turn. Then one tx: `_SCOPE`, `_LOCK_TURN`, `_ENSURE_MONTH`, `_LOCK_MONTH`, `_INSERT_RESERVATION` (no row: return None), `_CHARGE`. After the commit bind contextvars `tenant_id`, `turn_id`, `budget_month` (str, str, ISO) and return `Reservation(month)`.
   - `top_up(...) -> bool`: `try`/`except Exception` -> False. One tx: `_SCOPE`, `_MONTH_OF` (none: False), `_LOCK_MONTH` (that month, not today), `_TOP_UP` (none: False), `_CHARGE`; both with `money(amount_usd)`. No turn lock.
   - `settle(tenant_id, turn_id)`: `await self._transport.drain(turn_id, limit_s=SETTLE_DRAIN_S)` with no connection held, then `_close(..., dead=False)`. It may raise (the pipeline logs).
   - `_close(tenant_id, turn_id, *, dead: bool)`: one tx: `_SCOPE`, `_LOCK_TURN`, `_MONTH_OF` (none: nothing), `_LOCK_MONTH`, `_CLOSE` (none: nothing), `missing = None if dead else transport.missing_usd(turn_id)`, `_ESTIMATE(amount, missing)`, `_SETTLE(amount)`. `transport.forget(turn_id)` only after the transaction committed (also when it found nothing to close); never in a `finally`: a settle that raised or was cancelled must keep the entries. The estimate never goes through `Ledger.append`.
   - `async def recompute(sessions, tenant_id: UUID, month: date) -> None`: one tx `_SCOPE`, `_ENSURE_MONTH`, `_LOCK_MONTH`, `_RECOMPUTE` (import calls it).
2. `src/main.py`: `budget = TenantBudget(app.state.db, transport)` (same object for `ChatDeps` and `LLMGateway`); `SHUTDOWN_DRAIN_S = 1.0`; after the `if turns:` block, still inside `async with build_http_client()`: `await transport.drain(limit_s=SHUTDOWN_DRAIN_S)`; comment says 60 + 4 + 9 + 1 < 75.
3. Move `AlwaysAllowBudget` (same name and code) into `tests/llm_gateway/support.py` (top-level imports, drop the lazy one in `gateway_over`); change the import line in the other files (list below). In `tests/llm_gateway/test_budget.py` keep only the `turn_amount_usd` assert.
4. `tests/integration/test_chat.py:199-200` `allow_egress`: `SET llm_egress_ack = true, monthly_budget_usd = 100` (superuser `conn`).
5. `tests/chat_pipeline/test_turn_limits.py:199`: add `+ main.SHUTDOWN_DRAIN_S` to the bound. `tests/test_lifespan.py`: new test_shutdown_drains_ledger_writes (patched `Ledger` = gated `FakeLedger`, MockTransport client; one post_json inside lifespan leaves a pending write; `loop.call_later` opens the gate; after exit the row is there); in the existing client test assert `chat.budget` is a `TenantBudget` and `is chat.gateway._budget`.
6. B, the rest (real `TenantBudget` on an `fa_app` engine as `test_llm_ledger.py:35-45`; limits and rows set through the superuser `conn`; `pytestmark` integration + `postgres_available`). Three local helpers:
     - `_move_to_last_month(conn, turn)`: in one transaction set `month` of the reservation and of its ledger rows to last month, and move its amount from this month's `tenant_budget` row to last month's (upsert).
     - `_blocked(watch, n)`: poll on a SECOND admin connection, outside any transaction, `SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() AND wait_event_type = 'Lock'` until it is >= n; fail after 5 s. "Hold a row" = `SELECT ... FOR UPDATE` in an open `conn` transaction.
     - `_free(conn, turn)`: inside that transaction, `SELECT 1 FROM budget_reservation WHERE turn_id = $1 FOR UPDATE NOWAIT` succeeds (nobody else has updated or deleted the row).
   - test_first_turn_of_new_month: last-month row seeded first, unchanged at the end; reserve 0.001 gives `used_usd` 0.015 in this month; `Reservation.month`, the reservation row and the budget row are this month. A second turn with `Decimal("0.0200004")`: amount 0.020001, `used_usd` 0.035001 (red without `max` or `money`). Then UTC: `monkeypatch` `budget.datetime` with a `datetime` subclass whose `now(tz)` returns 2031-01-31 23:30 UTC on the first call and 2031-02-01 00:30 UTC later, converted to `tz`, and without `tz` a naive 2031-02-01: reserve for a new tenant gives month 2031-01-01 on the `Reservation`, both rows, and `structlog.contextvars.get_contextvars()["budget_month"] == "2031-01-01"` (with `tenant_id` and `turn_id`).
   - test_parallel_reserves: limit 0.045; seed this month's row at 0 and HOLD it; start 20 reserves as tasks; `_blocked(watch, 4)`; commit; `gather`: 3 and 17, used 0.045. Red every time without `FOR UPDATE` (the waiters have already passed the limit check) or with `<` for `<=`.
   - test_top_up: a `public` tenant with limit 100 exists (red if the join to `tenants` loses `t.id = b.tenant_id`). Reserve X, then Y. Over the limit: False, both amounts and `used_usd` unchanged. Exactly to the limit: True, Y's amount and `used_usd` rise, X unchanged. `Decimal("0.0000004")` (limit raised) adds 0.000001. A turn with no reservation: False. `_move_to_last_month(Y)`; set limit 1 and, by `conn`, this month's `used_usd` to 1: top_up of Y is True and changes Y and last month only. Then set this month back to X's amount and last month to 1: False. Lock: put last month back below 1; HOLD last month's row, set its `used_usd` to 1 inside that transaction, start top_up of Y, `_blocked(watch, 1)`, `_free(conn, Y)`, commit: False. Red without the row lock or with today's month locked.
   - test_dead_turn, part 1 (ample limit): reserve turns A and B of one tenant; add a ledger row below the amount for A and one for B, and a row of ANOTHER tenant with A's `turn_id` and `cost_usd` 1; `_move_to_last_month(A)`; age both (A `created_at = now() - interval '6 minutes'`, B `interval '4 minutes'`); reserve turn C. Assert: A's reservation is gone; B's is there with its amount unchanged; the tenant has exactly one `estimated` row: A's, `month` = LAST month, `cost_usd` = A's amount minus A's own row (provider openai, model estimated, zero tokens); last month's `used_usd` = A's amount; this month's `used_usd` = B's amount + C's amount. Then `settle` of A changes nothing (both months, both reservations). Red if `_close` takes today's month (the estimated row), if a ledger SUM loses its turn or tenant filter, or if the age filter goes.
     Part 2, tenant D, limit 0.040: reserve D1 and D2 (amount 0.015); ledger row 0.030 for D2; `_move_to_last_month(D1)`; age D1 7 min, D2 6 min. HOLD D's this-month row; start reserve D3; wait until D1's reservation is gone (poll on `watch`, 5 s) and `_blocked(watch, 1)`; `SELECT ... FOR UPDATE NOWAIT` on D's last-month row succeeds; commit. D3 is None; D2 has no estimated row; this month 0.030, last month 0.015. Red if dead turns share one transaction (with each other or with the reserve), or are closed after the limit check.
   - test_settle_twice (the normal settle of a last-month reservation): reserve X, then L with 0.020; a ledger row 0.001 for X, 0.004 for L, and one of another tenant with L's `turn_id`; `_move_to_last_month(L)`. `settle(L)`: last month's `used_usd` = 0.004; this month's = X's amount, unchanged; X's reservation is there, L's is gone; no `estimated` row. Second `settle(L)` changes nothing. Red if `_close` charges today's month, or `_MONTH_OF`, `_CLOSE` or the SUM loses the turn filter (or the SUM the tenant filter).
   - test_settle_failed_append: failing ledger on a real call: estimated row for the whole amount; a ledger row above the amount counts in full, no estimate.
   - test_settle_waits_for_pending_write: real `TenantBudget`, real `KongTransport` over `MockTransport` (200 with `usage` 100/20), and a local `class _GatedLedger(Ledger)` whose `append` does `await gate.wait()` then `super().append(**row)`. `reserve`, then `transport.post_json("aux", {"model": settings.aux_model, "max_completion_tokens": 100, "messages": []}, 1.0)` (ids come from the contextvars `reserve` bound). Assert the turn has no ledger row yet. `monkeypatch` `budget.SETTLE_DRAIN_S` to 5.0 (no flake on a slow runner), `loop.call_later(0.5, gate.set)`, `await budget.settle(...)`, then `await transport.drain(limit_s=5.0)` so a late row lands before the asserts. Exactly one ledger row for the turn, `estimated` false; `used_usd` = `money(its cost_usd)`. Red if `settle` skips `drain`: it adds an estimate and the real row lands as a second one.
   - test_unreached_and_429_cost_zero: ConnectError and 429: no row, used back to 0.
   - test_settle_usage_missing: fresh tenant; first case: `reserve(..., Decimal("0.015"))`, `body = rerank_body("q", ["doc"], settings)`, `post_json("aux", body, 1.0)` against a handler that keeps `len(request.content)` as `n` and raises `httpx.ReadTimeout`; `settle`. `bound = cost_usd("openai", body["model"], n, 0, n, body["max_completion_tokens"])`. Assert exactly one `estimated` row, its `cost_usd == bound`, `bound < Decimal("0.015")`, `used_usd == money(bound)`. Red if `settle` ignores `missing_usd` or passes None (the row would be the whole 0.015). Second case, the cap: a new turn of 0.015, a ledger row of 0.005 added by `conn`, the same body with `max_completion_tokens` 100_000, `ReadTimeout`, `settle`: the estimated row is 0.010 (amount minus sum, not the bound) and the turn adds 0.015 to `used_usd`. Then loop, a new turn each: ConnectError, Kong 401, 404, 429, ALB 502/503/504 (`server: awselb/2.0`; a bare 502 is billed, so the header is required), provider 429 (with `via`): no new row, `used_usd` unchanged.
   - test_default_budget_zero: a `public` tenant with limit 100 exists; a tenant inserted with no `monthly_budget_usd` reads 0, and `reserve` is None, no rows charged.
   - test_small_cost_rounds_up: one turn with TWO ledger rows of 0.0000004: settle gives 0.000001 (red with a per-row ceil). Add two rows of 0.0000004 with NULL `turn_id`: `recompute` gives 0.000003 (red if it groups by `turn_id` alone).
   - test_reserve_against_settle: ample limit, month row seeded and HELD; start reserve; `_blocked(watch, 1)` (it holds the turn lock); start settle; `_blocked(watch, 2)`; commit: no reservation row, used unchanged. Red without the turn lock, or if `_close` reads `_MONTH_OF` before it. Then add a ledger row for that turn: reserve of it is None and used unchanged.
   - test_settle_cancelled: reserve, one real call through a transport with a failing ledger (so `missing_usd` is None), `_move_to_last_month`. HOLD last month's row, start settle, `_blocked(watch, 1)`, `_free(conn, turn)` (month row is locked before the reservation is touched), cancel, commit: reservation there, both months unchanged. `monkeypatch` `budget._SETTLE` to `text("SELECT 1/0")`: `settle` raises; reservation still there, no `estimated` row (one transaction). Undo the patch, `settle`: one `estimated` row of the whole amount, `month` last month, reservation gone, this month unchanged. Red if `forget` runs on a failed or cancelled settle (no estimate).
   - test_reserve_db_error (**N4**): run the app as below; the real store and DB stay; replace only `deps.budget` with `TenantBudget(build_engine(<settings with db_port=closed_port()>), transport)`; direct `reserve` is None and direct `top_up` is False; the POST is 200 `retrieval_only` (not 503) and the Kong stub counted 0 requests.
   - test_chat_over_budget: recipe in research.md "Tests > Recipes": patch `src.main.build_http_client` to a counting `MockTransport` client (`/embeddings`, `/aux`, `/answer`); `lifespan` without `fake_models`; replace only `make_retriever` with `FakeRetriever(passages)` (real embedder, reranker, budget, ledger). Own chunks per tenant (seed 6), egress ack each; tenant A has `used_usd` = limit, B has limit 4. A: `degraded retrieval_only`, passages, `done`, the stub count does not move. B: answered; its embed and rerank `llm_ledger` rows have B's `tenant_id`, the `turn_id` and the month.
   - test_no_global_stop: `backend/src`, `.env.example`, `docker-compose.yml` do not contain the string.

Check: `make test-unit`, `make test-integration` (watch the `test_chat.py` tests that keep the lifespan gateway, `model=None`: it now holds the real budget).

### 6. D20 in the pipeline

`src/chat_pipeline/pipeline.py`, code in `R/reservation-size.md` "Edit points"; imports `build_body`, `worst_case_usd`, `RESERVE_MIN_USD`, `rerank_body`.
- `_answering`: between `turn.documents = ...` and `turn.start("answering")`: `top_up(..., worst_case_usd(build_body(request, settings)))`, the same `request` that goes to `gateway.stream`; False: `turn.skip("answering", "verifying")`, `_passages_only(turn, sources)`, return.
- `_reranking`: between `assert turn.question is not None` and `turn.start("reranking")`: excess = worst case of `rerank_body(question, first rerank_candidates texts)` + `embed_max_attempts` x worst case of the embed body - `RESERVE_MIN_USD`; only if > 0 `top_up(excess)`; False: `turn.cache_key = None`, `turn.skip("reranking")`, `return passages, False`.
- `_reserve` does not change. No contract change.

Tests:
- `tests/chat_pipeline/support.py` `FakeBudget` (**N2**): new arg `refuse_top_up: bool = False` and a NEW list `self.top_ups`; `top_up` appends there and returns `not self.refuse_top_up`. `self.amounts` stays reserve-only (`test_budget_calls.py:57` pins it).
- test_no_answer_call_above_reservation: `FakeStore(history=...)` with 4 turns (user 16 KB, assistant about 4,800 bytes) and a question of exactly 16,384 bytes; real gateway over a Kong stub. In the handler record `held_now = max(amounts[0], RESERVE_MIN_USD) + sum(top_ups)` and the call's worst case computed from `len(request.content)` (`cost_usd(answer_model, n, 0, n, 1200)`); assert one call, worst > 0.1, `worst <= held_now - RESERVE_MIN_USD`, and `top_ups == [worst_case_usd(sent body)]`. Again with `refuse_top_up=True`: no Kong request, `degraded retrieval_only`, passage deltas, `done` `retrieval_only`, one settle.
- test_rerank_excess_is_topped_up_or_skipped: question `"\x01" * 16384`, 15 passages of 2,048 bytes. The rerank and embed bodies must really be sent: one `KongTransport(settings, MockTransport client, FakeLedger())` under `reranker=LunaRerankClient(transport, settings)` and `embedder=EmbedClient(settings, transport, InMemoryEmbeddingCache())`; `make_retriever=FakeRetriever(passages, calls=calls)` calls that embedder; gateway stays `FakeGateway`. The handler answers `/embeddings` (`embed_dim` zeros) and `/aux` (15 scores), keeps both request contents, and inside the `/aux` call records `held = max(budget.amounts[0], RESERVE_MIN_USD) + sum(budget.top_ups)`. With `r`, `e` = byte lengths of the sent rerank and embed bodies and `out` = `max_completion_tokens` read from the sent rerank body: `need = cost_usd("openai", settings.rerank_model, r, 0, r, out) + settings.embed_max_attempts * cost_usd("openai", settings.embed_model, e, 0, e, 0)`. Assert one request of each, `need > RESERVE_MIN_USD` (the case is not empty), `held >= need`. Red if the excess drops the embeds, is too small, or is topped up after the call. Again with `refuse_top_up=True`: no `/aux` request and `reranking` skipped.
- `tests/chat_pipeline/test_steps.py` ROWS "answer top_up refused" (`FakeBudget(refuse_top_up=True)`): `ran("checking","searching","reranking")`, meta, `ran("deciding")`, answering skipped, verifying skipped, `PASSAGES_ONLY_TAIL`; facts `answer` True.

### 7. Ledger export (criteria 7, 8)

New `src/llm_gateway/ledger_export.py`; algorithm, validation, canonical form and case table in `R/ledger-export.md` "Algorithms" to "mtd and S3 errors" and "CLI", with the overrides of step 0. No import from `src.retrieval`; copy the boto3 `Config` of `retrieval/embeddings.py:80-86`, calls via `asyncio.to_thread`. Limits L1 to L3 go in the module docstring.
- `class LedgerRow(BaseModel)` (strict, forbid, frozen, `mode="before"` validators); public `row_line(row) -> str` (E5 reuses it); `reservation_row_id(turn_id) -> UUID` = `uuid5(NAMESPACE_OID, str(turn_id))`; `parse_file(data: bytes) -> list[LedgerRow]` raising a `FinAdvisorError` subclass with line number and field name only; `_open_reservations(session, tenant_id, month)` and `_known_turns(...)` as separate functions (tests patch the former).
- `async export_ledger(sessions, settings, bucket, key, month)`: object first (keep ETag), then DISTINCT ledger tenants + PUBLIC + EVAL + tenants of old reservation rows; per tenant one REPEATABLE READ, READ ONLY tx (`session.connection(execution_options=...)` before the first `execute`); NULL-tenant rows once; tenants visited in `sorted(..., key=str)` order, the set being the distinct ledger tenants of ALL months, PUBLIC, EVAL and the tenants of old reservation rows; reservation row only when `amount - sum > 0`, `ts` = `created_at`, model `estimated`; merge (drop an old reservation row whose turn is known), sort `(ts, str(id))`, `put_object` with `IfMatch` or `IfNoneMatch="*"`; conflict: exit 1, no retry.
- `async import_ledger(sessions, settings, bucket, key)`: missing object: exit 0. Parse ALL lines first. ONE tx for all inserts: per non-null tenant set it, require the `tenants` row (else exit 1, rollback), insert its reservation rows whose turn is not known; rows with `tenant_id` null get no `tenants` check and no recompute (`R/ledger-export.md` cases 10a, 9); after all of those, insert all other rows; `ON CONFLICT (id) DO NOTHING`, with `ts`, `month`, `estimated` explicit. Then `recompute(...)` (imported from `budget`) per (tenant, month) of the file with a tenant, skipped rows included.
- `mtd`: builds only `LedgerStoreSettings`; `sys.stdout.write(f"{total}\n")`, logs nothing on success; 3 at >= the limit, else 0; `NoSuchKey` = 0; any other error 1.
- `main(argv: Sequence[str] | None = None) -> int`: argparse subcommands `export|import|mtd`, `--bucket` (default `PERSIST_BUCKET`), `--key` (default `ledger/<YYYY-MM>.jsonl` of `budget.this_month()`, built in one place for the three subcommands; export's month is the same call); `configure_logging(json_output=True)`; catch-all gives 1, never 0 or 3.
- E: fixtures in `R/ledger-export.md` "Tests" (moto bucket, sync `target` database), test contents in its table T1 to T9, plus the asserts below. "Last month" rows are seeded by admin SQL.
  - T1 test_roundtrip_keeps_tenant_totals: tenants A (`UUID(int=1)`), B, public, eval. Source also holds: A's open turn with at least one ledger row below its amount; an open reservation of B whose only ledger row is last month's (and that row carries A's open `turn_id`); an open `eval` reservation with no ledger row ever; an open last-month reservation of A; a last-month row with NULL tenant. All last-month rows have `ts` = now. Assert: the file's ids are exactly this month's ledger ids plus one row for each of the three open turns of this month; target `used_usd` of this month = source `used_usd` per tenant (the full amount). Red if the other rows are inserted before the reservation rows, if export filters by `ts` or not at all, if a SUM loses the tenant filter, or if recompute loses `l.tenant_id`. Then set target `used_usd` to 0 by admin (a crash after the inserts) and import again: totals are back, no new ledger row (red if recompute covers only new rows). Second export from source and from target: equal bytes.
  - T2 test_import_with_open_turn: open turn with partial rows; export; import into the same database: `used_usd` unchanged; settle: real spend; import the same file again: still real spend and no row with the reservation-row id (red if "known turn" looks at reservations only). **N3:** patch `ledger_export.recompute` to settle an open turn first, then call the real one: `used_usd` = real spend (all inserts commit before recompute). Then recompute's lock, calling `budget.recompute` directly: open turn with a partial ledger row; admin transaction does `FOR UPDATE` on the month row and DELETEs the reservation (no UPDATE of `tenant_budget`); start recompute, wait for the lock wait (as B's `_blocked`), commit: `used_usd` = the ledger sum, not the amount.
  - T3 test_bad_line: a good line first, then the bad one; nothing inserted.
  - T4 test_export_reads_one_snapshot: asserts `SHOW transaction_isolation`; the open turn is tenant `UUID(int=1)`'s; the `_open_reservations` wrapper, on that tenant, first adds a real ledger row and deletes the reservation by admin. The file's total for the tenant = the amount. Red under READ COMMITTED, or if the ledger read has no tenant filter (a later tenant's read picks up the new row).
  - T5 test_export_merge_old_rows: cases 2, 4a, 4b, 4c, and a tenant with an open reservation of 0.030, no ledger row, whose row in the old object says 0.015: the new file says 0.030.
  - T6 test_export_conflict: the other writer's `put_object` happens inside the `_open_reservations` wrapper (red if the object is read after the database).
  - T7 test_import_unknown_tenant: the known tenant's rows first, the unknown one is `UUID(int=2**128-1)` with its rows last: nothing inserted, no budget change.
  - T8 test_mtd_exit_codes: 21 -> 3 as 11 of last month + 10 of this month, 21 with `PREFLIGHT_LEDGER_MAX_USD=22` -> 0, 20 -> 3, 19.99 -> 0, no object -> 0, empty -> 0, missing bucket, denied read and bad line -> 1, with `DB_*` and Kong env removed; one call with no `--bucket`/`--key` against the default key gives 3. Test in-process (coverage).
  - T9 test_import_runner_file: two months in one file and an open `eval` reservation in each in the target: each month's `used_usd` = its own rows (ceil per turn) + its own reservation (red if recompute loses either month filter); missing object -> exit 0; empty file.

### 8. Counts and docs

`tests/test_service_gate.py` `ADDED_INTEGRATION`: `"integration/test_budget.py": 17`, `"integration/test_ledger_export.py": 9` (add each when its file lands).
`W/docs/testing.md`: the "## Tenant budget" text of `R/migration-tests-guards.md` "7. Docs", before "## Race harness". `W/docs/repo-layout.md:21`: replace "the per-turn budget protocol with its always-allow placeholder in `budget.py` (E2-T11)" with "the per-tenant monthly budget in `budget.py` and the ledger export, import and month-to-date check in `ledger_export.py` (E2-T13)".

## Also touched

- Head pins: `tests/test_migrations.py:36` (`HEAD = "0010"`); `W/tests/compose/check_compose.sh:152,155`; `tests/docker/check_image.sh:139-140` (shell pins fail only in CI).
- RLS/table lists: `src/db/rls.py`; `tests/integration/test_rls_roles.py:61-91`; `test_v3_schema.py` (COLUMNS, UNIQUE_KEYS, DEFAULTS, `len(COLUMNS) == 20`); `rls_support.py:97-161`; `test_leak_matrix.py:208-212`.
- The 10 `AlwaysAllowBudget` importers: `tests/chat_pipeline/test_refusals.py:9`, `test_sse_order.py:10`, `test_verify_gate.py:14`; `tests/integration/test_llm_gateway_stub_kong.py:10`; `tests/llm_gateway/support.py:261` (gets the class), `test_budget.py:9`, `test_cassettes.py:10`, `test_retry.py:12`, `test_retry_top_up.py:10`, `test_transport_ledger.py:26`.
- Bytes / 3 pins: `test_transport_ledger.py:109-111`, `test_retry_top_up.py:59`.
- Also: `test_chat.py:199-200` (`allow_egress` sets the budget), `chat_pipeline/support.py`, `test_steps.py`, `test_budget_calls.py`, `test_turn_limits.py`, `test_lifespan.py`, `test_settings.py`, `test_service_gate.py`, `.env.example`, `docker-compose.yml`, `docs/testing.md`, `docs/repo-layout.md`.
- No change: `.env.integration`, workflows, `docs/ci.md`, `docs/contracts/`, `pyproject.toml` (boto3 and moto are present).

## Commands to prove it

Prefix each with `python3 -I /Users/keshav/Projects/sage/factory/sde/scripts/worktree.py run E2-T13` (Bash timeout 600000; on `PENDING` run again):

```
-- sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'
-- make test-unit
--slot integration -- make test-integration PYTEST="poetry run pytest tests/integration/test_budget.py tests/integration/test_ledger_export.py"
--slot integration -- make test-integration
--slot integration -- sh -c 'cd backend && set -a && . ../.env.integration && set +a && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'
-- bash scripts/check_no_litellm.sh
--slot compose -- bash tests/compose/check_compose.sh
--slot compose -- bash backend/tests/docker/check_image.sh
```

Plus: `grep -r LLM_MONTHLY_HARD_STOP_USD backend/src .env.example docker-compose.yml` prints nothing. Coverage gate: `backend/scripts/coverage_gate.sh` as CI runs it.

## Out of scope

Seed limits and the `fa_owner` policy for them (E4-T10); ingest, eval, judge, summary callers; E2-T12 fallback (it calls the unchanged `_top_up`); `fa_worker` INSERT on `outbox`; `command_timeout`/`pool_pre_ping` (follow-up E2-T11-frozen-database-limits); bucket, IAM, env-up/down (E7); spend metrics and alarms (E8); live export run (E9-T3).

## Decisions

- research.md decisions 1 to 13 are final; 1, 2, 3, 5, 6, 12 go to `decision.md`.
- N1: one `_bound_tokens` helper in the transport serves the estimated row and the entry; `worst_case_usd` stays as research wrote it. N2, N3, N4: steps 6, 7, 5.
- `recompute` and `this_month` live in `budget.py`: all budget SQL and the one UTC-month rule in one module.
- Lock and order rules are proved by holding a row from the admin connection and waiting for `pg_stat_activity` lock waits, not by timing.
- T::test_committed_row_closes_entry is added from P2 (outcome R): an entry that is never removed over-charges each turn.
- Carry to `decision.md` / follow-ups: N5 (a NULL-tenant row is also outside `used_usd`; no caller makes one), N6 (E7-T17: a turn reserved before the export can spend after it), N7 (an ALB 502 after a Kong task dies mid-call costs 0, as the arch orders), limits L1 to L3, E7 IAM `s3:ListBucket`, E5-T3 reuses `row_line` and binds the eval tenant, sage arch 05 5.3 and 09 9.5.
- Unverified, stays so: bytes >= billed tokens (hidden tokens, E9-T1); the base 0.015 covers 3 embeds only while `REQUEST_MAX_BYTES` is at most about 40,000 (no check runs before the embed).
