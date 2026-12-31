# E2-T13 plan

`W` = `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T13`; `R` = `/Users/keshav/Projects/sage/.epic/finadvisor/E2-llm-gateway/E2-T13/research`. Paths without a prefix are under `W/backend/`. `R/../research.md` wins over every file in `R`, also over their test tables. Its notes (N1) to (N7) and the four gaps of `R/../research-check.md` are part of this plan.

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
- Transport wiring and shutdown (W1, X29) -> `tests/test_lifespan.py`::test_lifespan_builds_and_closes_the_clients, ::test_shutdown_drains_ledger_writes (unit)
- Export T4 to T9 -> E::test_export_reads_one_snapshot, E::test_export_merge_old_rows, E::test_export_conflict, E::test_import_unknown_tenant, E::test_mtd_exit_codes, E::test_import_runner_file (integration)

No `parametrize` in B or E, so B collects 17 tests and E collects 9.

## Money rules and the test that goes red

Binding list: `R/../research.md` "Money rules and the test that goes red" (its "Data" and its rule tables). Each test below takes its data and its right-value asserts from the rows named here; the row's "broken" value is what the test must not give. Rows marked NO TEST there are accepted (decision 14).

| Test | Rows of research.md |
|---|---|
| B::test_first_turn_of_new_month (FT) | L1, R1, R2, R3, R5, R6, R7, R8, R9, R19, R21, R22, R24 |
| B::test_parallel_reserves (PR) | L7, R11, R13, R14, R20 |
| B::test_top_up (TU) | L1, L9, U1, U2, U3, U5, U6, U7, U8, U9, U10, U11 |
| B::test_dead_turn part 1 (DT1) | L1, R17, C1, C2, C3, C4, C10, S1, S6, S7, S14 |
| B::test_dead_turn part 2 (DT2) | L12, C8, C9 |
| B::test_settle_twice (ST) | L1, R19, S1, S2, S3, S4, S13, S17, S22, S23 |
| B::test_settle_failed_append (FA) | S8, S12, S24 |
| B::test_settle_waits_for_pending_write (PW) | S27, X3 (contextvar) |
| B::test_unreached_and_429_cost_zero (UZ) | S21, X28 |
| B::test_settle_usage_missing (UM) | S9, S10, S11, S15, S18, S31 |
| B::test_default_budget_zero (DZ) | R10, R15 |
| B::test_small_cost_rounds_up (SR) | S19, S20, M7, M8, M10 |
| B::test_reserve_against_settle (RS) | L3, L4, L5, R16 |
| B::test_settle_cancelled (SC) | L8, S29, S30, S32 |
| B::test_reserve_db_error (DB) | R25, U13 |
| T::test_unbilled_outcomes_leave_nothing (Z) | X5, X6, X8, X9, X12, X14, X23 |
| T::test_billable_outcomes_stay_missing (K) | X3, X7, X10, X15, X16, X19, X20, X33, X34, X35 |
| T::test_cancel_points_stay_missing (CP) | X1, X17 |
| T::test_open_stream_is_missing (O) | X11 |
| T::test_committed_row_closes_entry (CR) | X18, X21, X22, X24, X25 |
| T::test_bad_id_writes_row_with_null (BI) | X4, X32 |
| T::test_ledger_writes_are_capped (CAP) | X30, X31 |
| T::test_drain_waits_then_leaves_pending (DR) | X11, X26, X27 |
| `tests/test_lifespan.py` (LS), two tests | X29, W1 |
| E::test_roundtrip_keeps_tenant_totals (T1) | L1, E2, E3, E7, E8, E9, E10, E11, E13, E14, I8, I11, I12, I13, I14, I15, M1, M2 |
| E::test_import_with_open_turn (T2) | L10, I5, I6, I7, M4, M9, M11 |
| E::test_bad_line (T3) | I3, I4 |
| E::test_export_reads_one_snapshot (T4) | E4, E5 |
| E::test_export_merge_old_rows (T5) | E12, E15, E16, E17, E18, E19, E20, E21, E22, E23, E24 |
| E::test_export_conflict (T6) | E26, E27, E28, E29 |
| E::test_import_unknown_tenant (T7) | I9, I10 |
| E::test_mtd_exit_codes (T8) | P1, P2, P3, P4, P5, P6, P7 |
| E::test_import_runner_file (T9) | E1, I1, I2, M3, M5, M6, M12, M13 |
| `tests/test_settings.py` | P8 |
| `test_budget_calls.py`::test_no_answer_call_above_reservation (A20) | D1, D2, D3, D4, D8 |
| `test_budget_calls.py`::test_rerank_excess_is_topped_up_or_skipped (R20) | D6, D7, D10, D11 |
| `test_retry_top_up.py`::test_retry_needs_top_up (RT) | D12 |

"FT's clock" below: `monkeypatch` `budget.datetime` with a `datetime` subclass whose `now(tz)` returns 2031-01-31 23:30 UTC on the first call and 2031-02-01 00:30 UTC later, converted to `tz`, and without `tz` a naive 2031-02-01.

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
- test_drain_waits_then_leaves_pending: gated `FakeLedger`; `drain` with a short limit returns with the write pending and the bound still counted; open the gate, drain, 0 (the row lands, `drain` cancelled nothing); `drain(other_turn, limit_s=5)` inside `asyncio.timeout(0.5)` returns at once and the other turn's `missing_usd` is 0 while the first is pending.
- test_unbilled_outcomes_leave_nothing: ConnectError, ConnectTimeout, PoolTimeout, 302, 401, 404, 413, 429, local 413, 500 and 503 with `x-kong-response-latency`, 502/503/504 with `server: awselb/2.0`; 0 and no rows; post_json and stream.
- test_billable_outcomes_stay_missing: ReadTimeout, WriteTimeout, ReadError, RemoteProtocolError, bare 500, Kong-proxied 502 (`via`, no response-latency header): bound from the sent bytes (input tokens = body bytes, all at the cache-write price, on a terra or luna body). Also: 500 with `server: awselb/2.0` stays. One body with `max_completion_tokens: 100` (output 100); one with no `model` and `max_completion_tokens: null` (N1; output `answer_max_completion_tokens`, 1200). One case passes `turn_id=` as the argument with nothing bound in contextvars. Two ReadTimeouts on one turn give b1 + b2; then a 200 on the same turn, drained: still b1 + b2.
- test_cancel_points_stay_missing: cancel before headers (post_json and stream) and in a post_json body.
- test_open_stream_is_missing: inside `async with transport.stream(...)` the bound counts; after exit and drain 0.
- test_committed_row_closes_entry: 2xx leaves 0; failing ledger gives None; a failed append and a ReadTimeout on one turn give None; `forget` gives 0 and leaves the entry of a second turn; a write failing after `forget` leaves 0.
- test_bad_id_writes_row_with_null: three cases, one bad field each (`tenant_id`, `turn_id`, `month`): the call gets its reply, the row is written with that field NULL and the other two kept, one `ledger_bad_id` line with the field name only.
- test_ledger_writes_are_capped: patch `LEDGER_WRITE_LIMIT_S` to 0.5, gate shut, `DB_POOL_SIZE` + 3 writes started AT ONCE (`gather`): at most `DB_POOL_SIZE` inside `append`; `drain(limit_s=0.75)` leaves no pending write and `missing_usd` is None.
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
5. `tests/chat_pipeline/test_turn_limits.py:199`: add `+ main.SHUTDOWN_DRAIN_S` to the bound. `tests/test_lifespan.py`: new test_shutdown_drains_ledger_writes (patched `Ledger` = gated `FakeLedger`, MockTransport client; one post_json inside lifespan leaves a pending write; `loop.call_later(0.5, gate.set)` opens the gate, under `SHUTDOWN_DRAIN_S` and longer than an exit without drain takes; after exit the row is there); in the existing client test assert `chat.budget` is a `TenantBudget`, `is chat.gateway._budget`, and `chat.budget._transport is chat.gateway._transport`.
6. B, the rest (real `TenantBudget` on an `fa_app` engine as `test_llm_ledger.py:35-45`; limits and rows set through the superuser `conn`; `pytestmark` integration + `postgres_available`). Three local helpers:
     - `_move_to_last_month(conn, turn)`: in one transaction set `month` of the reservation and of its ledger rows to last month, and move its amount from this month's `tenant_budget` row to last month's (upsert).
     - `_blocked(watch, n)`: poll on a SECOND admin connection, outside any transaction, `SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() AND wait_event_type = 'Lock'` until it is >= n; fail after 5 s. "Hold a row" = `SELECT ... FOR UPDATE` in an open `conn` transaction.
     - `_free(conn, turn)`: inside that transaction, `SELECT 1 FROM budget_reservation WHERE turn_id = $1 FOR UPDATE NOWAIT` succeeds (nobody else has updated or deleted the row).
   - test_first_turn_of_new_month: limit 100; last month's row seeded first with `used_usd` 1, still 1 at the end; reserve 0.001 gives `used_usd` 0.015 in this month; `Reservation.month`, the reservation row and the budget row are this month. A second turn with `Decimal("0.0200004")`: amount 0.020001, `used_usd` 0.035001 (red without `max` or `money`). Then UTC, under FT's clock: reserve for a new tenant gives month 2031-01-01 on the `Reservation` and both rows, and all three of `structlog.contextvars.get_contextvars()` equal this call's values: `tenant_id`, `turn_id`, `budget_month == "2031-01-01"`.
   - test_parallel_reserves: limit 0.045; seed this month's row at 0 and HOLD it, and last month's row at 0 (it has room); start 20 reserves of 0.015 as tasks; `_blocked(watch, 4)`; commit; `gather`: 3 and 17, used 0.045. Red every time without `FOR UPDATE` (the waiters have already passed the limit check) or with `<` for `<=`.
   - test_top_up: a `public` tenant with limit 100 exists (red if the join to `tenants` loses `t.id = b.tenant_id`). Tenant limit 0.040. Reserve X first, then Y, 0.015 each (used 0.030). +0.010001 on Y: False, both amounts and `used_usd` unchanged. +0.010 on Y: True, Y 0.025, `used_usd` 0.040, X 0.015. Set limit 1: +0.0000004 on Y: Y 0.025001, `used_usd` 0.040001. A turn with no reservation: False. `_move_to_last_month(Y)` (this month 0.015, last 0.025001); by `conn` set this month's `used_usd` to 1: top_up of Y by 0.01 is True, last month 0.035001, this month 1, X unchanged. Set this month to 0.015 and last month to 1: False. Lock: set last month back to 0.035001; HOLD last month's row, set its `used_usd` to 1 inside that transaction, start top_up of Y, `_blocked(watch, 1)`, `_free(conn, Y)`, commit: False. Red without the row lock or with today's month locked.
   - test_dead_turn, part 1 (limit 100): reserve turns A and B, 0.015 each; ledger rows A 0.004, B 0.002, and a row of ANOTHER tenant with A's `turn_id` and `cost_usd` 1; `_move_to_last_month(A)`; age both (A `created_at = now() - interval '5 minutes 1 second'`, B `interval '4 minutes 30 seconds'`); reserve turn C, 0.015. Assert: A's reservation is gone; B's is there with its amount unchanged; the tenant has exactly one `estimated` row, and each column of it is checked: `turn_id` A, the tenant, `month` = LAST month, `cost_usd` 0.011, provider `openai`, model `estimated`, tokens 0 and 0, `estimated` true; last month's `used_usd` 0.015; this month's `used_usd` 0.030 (B + C). Then `settle` of A changes nothing (both months, both reservations). Red if `_close` takes today's month (the estimated row), if a ledger SUM loses its turn or tenant filter, or if the age filter goes or moves to 4 or 6 minutes.
     Part 2, tenant D, limit 0.040: reserve D1 and D2 (amount 0.015); ledger row 0.030 for D2; `_move_to_last_month(D1)`; age D1 7 min, D2 6 min. HOLD D's this-month row; start reserve D3; wait until D1's reservation is gone (poll on `watch`, 5 s) and `_blocked(watch, 1)`; `SELECT ... FOR UPDATE NOWAIT` on D's last-month row succeeds; commit. D3 is None; D2 has no estimated row; this month 0.030, last month 0.015. Red if dead turns share one transaction (with each other or with the reserve), or are closed after the limit check.
   - test_settle_twice (the normal settle of a last-month reservation): reserve X, then L with 0.020; a ledger row 0.001 for X, 0.004 for L, and one of another tenant with L's `turn_id` and `cost_usd` 1; `_move_to_last_month(L)`. `settle(L)`: last month's `used_usd` = 0.004; this month's = X's amount, unchanged; X's reservation is there, L's is gone; no `estimated` row. Second `settle(L)` changes nothing. Red if `_close` charges today's month, or `_MONTH_OF`, `_CLOSE` or the SUM loses the turn filter (or the SUM the tenant filter).
   - test_settle_failed_append: failing ledger on a real call: estimated row for the whole amount (0.015). Part 2, a new turn of 0.015 with a ledger row of 0.030: settle adds 0.030 to `used_usd`, no estimate.
   - test_settle_waits_for_pending_write: real `TenantBudget`, real `KongTransport` over `MockTransport` (200 with `usage` 100/20), and a local `class _GatedLedger(Ledger)` whose `append` does `await gate.wait()` then `super().append(**row)`. `reserve`, then `transport.post_json("aux", {"model": settings.aux_model, "max_completion_tokens": 100, "messages": []}, 1.0)` (ids come from the contextvars `reserve` bound). Assert the turn has no ledger row yet. `monkeypatch` `budget.SETTLE_DRAIN_S` to 5.0 (no flake on a slow runner), `loop.call_later(0.5, gate.set)`, `await budget.settle(...)`, then `await transport.drain(limit_s=5.0)` so a late row lands before the asserts. Exactly one ledger row for the turn, `estimated` false; `used_usd` = `money(its cost_usd)`. Red if `settle` skips `drain`: it adds an estimate and the real row lands as a second one.
   - test_unreached_and_429_cost_zero: ConnectError and 429: no row, used back to 0.
   - test_settle_usage_missing: fresh tenant; first case: `reserve(..., Decimal("0.015"))`, `body = rerank_body("q", ["doc"], settings)`, `post_json("aux", body, 1.0)` against a handler that keeps `len(request.content)` as `n` and raises `httpx.ReadTimeout`; `settle`. `bound = cost_usd("openai", body["model"], n, 0, n, body["max_completion_tokens"])`. Assert exactly one `estimated` row, its `cost_usd == bound`, `bound < Decimal("0.015")`, `used_usd == money(bound)`, and `transport.missing_usd(turn) == 0` (red if `forget` never runs). Red if `settle` ignores `missing_usd` or passes None (the row would be the whole 0.015). Second case, the cap: a new turn of 0.015, a ledger row of 0.005 added by `conn`, the same body with `max_completion_tokens` 100_000, `ReadTimeout`, `settle`: the estimated row is 0.010 (amount minus sum, not the bound, which is over 0.05) and `used_usd` is case 1's value + 0.015. Then loop, a new turn each: ConnectError, Kong 401, 404, 429, ALB 502/503/504 (`server: awselb/2.0`; a bare 502 is billed, so the header is required), provider 429 (with `via`): no new row, `used_usd` unchanged.
   - test_default_budget_zero: a `public` tenant with limit 100 exists; a tenant inserted with no `monthly_budget_usd` reads 0, and `reserve` is None, no rows charged.
   - test_small_cost_rounds_up: one turn (0.015) with TWO ledger rows of 0.0000002: settle gives `used_usd` 0.000001 (no ceil: 0; ceil per row: 0.000002). Then add two rows of 0.0000004 with NULL `turn_id`: `recompute` gives 0.000003 (0.000001 per group; red if it groups by `turn_id` alone, or does not ceil per group).
   - test_reserve_against_settle: ample limit, month row seeded and HELD; start reserve; `_blocked(watch, 1)` (it holds the turn lock); start settle; `_blocked(watch, 2)`; commit: no reservation row, used unchanged. Red without the turn lock, or if `_close` reads `_MONTH_OF` before it. Then add a ledger row for that turn: reserve of it is None and used unchanged.
   - test_settle_cancelled: reserve, one real call through a transport with a failing ledger (so `missing_usd` is None), `_move_to_last_month`. HOLD last month's row, start settle, `_blocked(watch, 1)`, `_free(conn, turn)` (month row is locked before the reservation is touched), cancel, commit: reservation there, both months unchanged. `monkeypatch` `budget._SETTLE` to `text("SELECT 1/0")`: `settle` raises; reservation still there, no `estimated` row (one transaction). Undo the patch. Then COMMIT fails: by admin `conn` (outside a transaction) add a plpgsql trigger function that raises and `CREATE CONSTRAINT TRIGGER ... AFTER DELETE ON budget_reservation DEFERRABLE INITIALLY DEFERRED FOR EACH ROW`; `settle` raises; reservation still there, no `estimated` row; drop the trigger and function (in `finally`). The final `settle`: one `estimated` row of the whole amount, `month` last month, reservation gone, this month unchanged. Red if `forget` runs on a failed or cancelled settle, or before the COMMIT (no estimate).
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
- test_no_answer_call_above_reservation: `FakeStore(history=...)` with 4 turns (user 16 KB, assistant about 4,800 bytes) and a plain question (no control characters, else the rerank tops up and D8 loses its proof) of exactly 16,384 bytes; real gateway over a Kong stub. In the handler record `held_now = max(amounts[0], RESERVE_MIN_USD) + sum(top_ups)` and the call's worst case computed from `len(request.content)` (`cost_usd(answer_model, n, 0, n, 1200)`); assert one call, worst > 0.1, `worst <= held_now - RESERVE_MIN_USD`, and `top_ups == [worst_case_usd(sent body)]`. Again with `refuse_top_up=True`: no Kong request, `degraded retrieval_only`, passage deltas, `done` `retrieval_only`, one settle.
- test_rerank_excess_is_topped_up_or_skipped: question `"\x01" * 16384`, 15 passages of 2,048 bytes. The rerank and embed bodies must really be sent: one `KongTransport(settings, MockTransport client, FakeLedger())` under `reranker=LunaRerankClient(transport, settings)` and `embedder=EmbedClient(settings, transport, InMemoryEmbeddingCache())`; `make_retriever=FakeRetriever(passages, calls=calls)` calls that embedder; gateway stays `FakeGateway`. The handler answers `/embeddings` (`embed_dim` zeros) and `/aux` (15 scores), keeps both request contents, and inside the `/aux` call records `held = max(budget.amounts[0], RESERVE_MIN_USD) + sum(budget.top_ups)`. With `r`, `e` = byte lengths of the sent rerank and embed bodies and `out` = `max_completion_tokens` read from the sent rerank body: `need = cost_usd("openai", settings.rerank_model, r, 0, r, out) + settings.embed_max_attempts * cost_usd("openai", settings.embed_model, e, 0, e, 0)`. Assert one request of each, `need > RESERVE_MIN_USD` (the case is not empty), `held == need`. Red if the excess drops the embeds, is too small, is the whole sum, or is topped up after the call. Again with `refuse_top_up=True`: no `/aux` request and `reranking` skipped.
- `tests/chat_pipeline/test_steps.py` ROWS "answer top_up refused" (`FakeBudget(refuse_top_up=True)`): `ran("checking","searching","reranking")`, meta, `ran("deciding")`, answering skipped, verifying skipped, `PASSAGES_ONLY_TAIL`; facts `answer` True.

### 7. Ledger export (criteria 7, 8)

New `src/llm_gateway/ledger_export.py`; algorithm, validation, canonical form and case table in `R/ledger-export.md` "Algorithms" to "mtd and S3 errors" and "CLI", with the overrides of step 0. No import from `src.retrieval`; copy the boto3 `Config` of `retrieval/embeddings.py:80-86`, calls via `asyncio.to_thread`. Limits L1 to L3 go in the module docstring, plus: one key belongs to one month (an export with an explicit `--key` onto an object of another month drops that month's synthetic rows of turns known here and does not write their real rows; the default key never does this).
- `class LedgerRow(BaseModel)` (strict, forbid, frozen, `mode="before"` validators); public `row_line(row) -> str` (E5 reuses it); `reservation_row_id(turn_id) -> UUID` = `uuid5(NAMESPACE_OID, str(turn_id))`; `parse_file(data: bytes) -> list[LedgerRow]` raising a `FinAdvisorError` subclass with line number and field name only (whole-file checks too: no repeated `id`, total fits `numeric(12,6)`); `_open_reservations(session, tenant_id, month)` and `_known_turns(...)` as separate functions (tests patch the former).
- `async export_ledger(sessions, settings, bucket, key, month)`: object first (keep ETag), then DISTINCT ledger tenants + PUBLIC + EVAL + tenants of old reservation rows; per tenant one REPEATABLE READ, READ ONLY tx (`session.connection(execution_options=...)` before the first `execute`); NULL-tenant rows once; tenants visited in `sorted(..., key=str)` order, the set being the distinct ledger tenants of ALL months, PUBLIC, EVAL and the tenants of old reservation rows; reservation row only when `amount - sum > 0`, `ts` = `created_at`, model `estimated`; merge (drop an old reservation row whose turn is known), sort `(ts, str(id))`, `put_object` with `IfMatch` or `IfNoneMatch="*"`; conflict: exit 1, no retry.
- `async import_ledger(sessions, settings, bucket, key)`: missing object: exit 0. Parse ALL lines first. ONE tx for all inserts: per non-null tenant set it, require the `tenants` row (else exit 1, rollback), insert its reservation rows whose turn is not known; rows with `tenant_id` null get no `tenants` check and no recompute (`R/ledger-export.md` cases 10a, 9); after all of those, insert all other rows; `ON CONFLICT (id) DO NOTHING`, with `ts`, `month`, `estimated` explicit. Then `recompute(...)` (imported from `budget`) per (tenant, month) of the file with a tenant, skipped rows included.
- `mtd`: builds only `LedgerStoreSettings`; `sys.stdout.write(f"{total}\n")`, logs nothing on success; 3 at >= the limit, else 0; `NoSuchKey` = 0; any other error 1.
- `main(argv: Sequence[str] | None = None) -> int`: argparse subcommands `export|import|mtd`, `--bucket` (default `PERSIST_BUCKET`), `--key` (default `ledger/<YYYY-MM>.jsonl` of `budget.this_month()`, built in one place for the three subcommands; export's month is the same call); `configure_logging(json_output=True)`; catch-all gives 1, never 0 or 3.
- E: fixtures in `R/ledger-export.md` "Tests" (moto bucket, sync `target` database), data and asserts below. "Last month" rows are seeded by admin SQL. A tenant other than `public` and `eval` is exported only if it has a ledger row in some month or a synthetic row in the old object: give each such test tenant one.
  - T1 test_roundtrip_keeps_tenant_totals: tenants A (`UUID(int=1)`), B, public, eval (same ids in the target). This month: A's NULL-turn row 0.0000004; A's open turn TA 0.015 with a row 0.0040004; B's open turn TB 0.015, no row; `eval` open turn TE 0.015, no row ever; `public` row 0.003 with `request_id`, tokens 7/3; a NULL-tenant row 0.002. Last month, all with `ts` = now: B row 0.001 with `turn_id` = TA (B's only ledger row); a NULL-tenant row; an open reservation of A. Source `used_usd` of this month (seeded): A 0.015001, B 0.015, public 0.003, eval 0.015. Assert: the file's ids are exactly this month's ledger ids plus one row for each of TA, TB, TE; the whole synthetic row of TA (`id` = `uuid5(NAMESPACE_OID, str(TA))`, `ts` = the reservation's `created_at`, tenant A, turn TA, this month, `estimated` true, `openai`, `estimated`, tokens 0/0, `request_id` null, `cost_usd` "0.0109996"); import exit 0; target `used_usd` = A 0.015001, B 0.015, public 0.003, eval 0.015. Red if the other rows are inserted before the reservation rows, if export filters by `ts` or not at all, if a SUM loses the tenant or turn filter, if the synthetic cost is rounded, or if recompute loses `l.tenant_id`. Then set target `used_usd` to 0 by admin (a crash after the inserts) and import again: exit 0, totals are back, no new ledger row (red if recompute covers only new rows). Second export from the source and from the target, each to a FRESH key: equal bytes (every column was written). One more export to the first key leaves it unchanged.
  - T2 test_import_with_open_turn: tenant A: open turn 0.015 with a row 0.004. Tenant B: open turn T0 0.015 with NO ledger row, and one NULL-turn row 0.001 of LAST month (without it export never visits B). Export; assert T0's `uuid5` row IS in the file; import into the same database: no ledger row with that id, `used_usd` A unchanged, B 0.015. A real row 0.004 for T0, settle: B this month 0.004 and no `uuid5` row (red if "known turn" looks at ledger rows only). Settle A: real spend; import the same file again: still real spend and no row with the reservation-row id (red if "known turn" looks at reservations only). Then import A's file plus one row 0.001 of A's settled turn, random id, model `estimated`: A 0.005 (red if all rows of a known turn are skipped, or by model). **N3**, a tenant of its own (open turn, partial row): patch `ledger_export.recompute` to settle that turn first, then call the real one: `used_usd` = real spend (all inserts commit before recompute). Recompute's lock, another tenant of its own, calling `budget.recompute` directly: open turn 0.015 with a row 0.004; admin transaction does `FOR UPDATE` on the month row and DELETEs the reservation (no UPDATE of `tenant_budget`); start recompute, wait for the lock wait (as B's `_blocked`), commit: `used_usd` 0.004, not 0.015.
  - T3 test_bad_line: each bad case of `R/ledger-export.md` T3 with a good line first, then the bad one; also a file of two rows of `cost_usd` "999999". Each: exit 1, nothing inserted.
  - T4 test_export_reads_one_snapshot: asserts `SHOW transaction_isolation`; the open turn TA is tenant `UUID(int=1)`'s, 0.015 with a row 0.004; the `_open_reservations` wrapper, on that tenant, first adds a real ledger row 0.002 and deletes the reservation by admin. The file's total for the tenant = 0.015. Red under READ COMMITTED (0.004), or if the ledger read has no tenant filter (a later tenant's read picks up the new row: 0.017).
  - T5 test_export_merge_old_rows: one database and one old object. Cases 2 (export, append, export again: row present once) and 4c (open turn: old synthetic row replaced by the recomputed one) of `R/ledger-export.md`, plus:
    - E15: `public` has an open turn 0.015, no ledger row in any month and no row in the old object -> its synthetic row is in the file (only this case uses `public`);
    - E16: a tenant with an open 0.030, no ledger row, whose old synthetic row says 0.015 -> "0.03";
    - E12, E19: open turns of 0.015 with ledger rows of 0.015 and of 0.020, each with an old synthetic row -> no synthetic row for them, the old ones gone;
    - E17 (case 4a): turn settled here, old synthetic row 0.015, real row 0.004 -> old gone, real there;
    - E18 (case 4b): old synthetic row of a turn unknown here -> still there;
    - E20, E21: old row with a random id, `estimated` true, model `estimated`, cost 0.5, whose `turn_id` has another ledger row here; this database lacks its id -> in the file unchanged;
    - E22: old last-month row 0.25, id unknown here -> still there;
    - E23: same id in the database (0.004) and in the old object (0.5) -> "0.004";
    - E24: a last-month synthetic row that is in the old object and, with the same id, in this ledger, no other row of its turn -> still there.
  - T6 test_export_conflict: the other writer's `put_object` happens inside the `_open_reservations` wrapper (red if the object is read after the database) and puts one VALID 12-key ledger line that differs from the old object (opaque bytes would exit 1 for the wrong reason). Create form (no object yet) and replace form: exit 1, the writer's bytes remain. Then an old object `b"x\n"`: exit 1, bytes unchanged.
  - T7 test_import_unknown_tenant: the known tenant's rows first, the unknown one is `UUID(int=2**128-1)` with its rows last: exit 1, 0 ledger rows, no budget change.
  - T8 test_mtd_exit_codes: 21 -> 3 as 11 of last month + 10 of this month, 21 with `PREFLIGHT_LEDGER_MAX_USD=22` -> 0, 20 -> 3, 19.99 -> 0, no object -> 0, empty -> 0, missing bucket, denied read and bad line -> 1, with `DB_*` and Kong env removed; under FT's clock, 21 at `ledger/2031-01.jsonl` and one call with no `--bucket`/`--key` gives 3. Test in-process (coverage).
  - T9 test_import_runner_file: `eval` only. M1 (last month): a turn row 0.001 and a NULL-turn row 0.0000004; M2 (this month): a turn row 0.002 and a NULL-turn row 0.0000004; the target has open `eval` reservations of other turns, M1 0.010 and M2 0.020. After import M1 = 0.011001, M2 = 0.022001 (red if recompute loses either month filter, or the NULL-turn rows). Missing object -> exit 0; missing bucket -> 1; empty file -> 0. Export with no `--key` under FT's clock, `eval` rows seeded in 2031-01 and 2031-02: writes `ledger/2031-01.jsonl` with the January row only (month computed once).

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

- research.md decisions 1 to 14 are final; 1, 2, 3 (with N7), 5, 6, 12 are already in `decision.md`.
- N1: one `_bound_tokens` helper in the transport serves the estimated row and the entry; `worst_case_usd` stays as research wrote it. N2, N3, N4: steps 6, 7, 5.
- `recompute` and `this_month` live in `budget.py`: all budget SQL and the one UTC-month rule in one module.
- Lock and order rules are proved by holding a row from the admin connection and waiting for `pg_stat_activity` lock waits, not by timing.
- T::test_committed_row_closes_entry is added from P2 (outcome R): an entry that is never removed over-charges each turn.
- Not added (research-check "minor, not money"): an assert that a refused rerank writes no cache entry; with `SIMILARITY_FLOOR` unset `_passages_only` clears `cache_key` too, so it could not go red.
- Carry to `decision.md` / follow-ups: N5 (a NULL-tenant row is also outside `used_usd`; no caller makes one), N6 (E7-T17: a turn reserved before the export can spend after it), N7 (an ALB 502 after a Kong task dies mid-call costs 0, as the arch orders), limits L1 to L3, E7 IAM `s3:ListBucket`, E5-T3 reuses `row_line` and binds the eval tenant, sage arch 05 5.3 and 09 9.5.
- Unverified, stays so: bytes >= billed tokens (hidden tokens, E9-T1); the base 0.015 covers 3 embeds only while `REQUEST_MAX_BYTES` is at most about 40,000 (no check runs before the embed).
