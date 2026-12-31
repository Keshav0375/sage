---
key: "E2-T13"
title: "Per-tenant monthly budgets and ledger export"
type: "story"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "done"
depends_on: ["E2-T7", "E2-T11", "E2-T8", "E2-T9"]
arch_refs: ["deep-dive/09-observability.md#95-spend-control", "deep-dive/05-data-model-and-storage.md#53-tables", "deep-dive/05-data-model-and-storage.md#54-roles-d13", "deep-dive/09-observability.md#921-config-keys", "deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9", "deep-dive/12-ai-system.md#123-model-routing-d2-d31-adr-043-adr-055", "decision-logs.md#adr-062-budget-per-tenant-with-reservations"]
issue: {"repo":"Keshav0375/FinAdvisor","number":383,"id":7043463130,"node_id":"I_kwDOSfd6OM8AAAABo9K32g","url":"https://github.com/Keshav0375/FinAdvisor/issues/383"}
branch: "feat/E2-T13-budget-guard-ledger-export"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/550"
updated: "2026-12-27"
---
## Summary
Each tenant has a monthly budget that a turn reserves before its first paid call and settles after, and the spend ledger can be exported to and imported from the persist bucket.

## Description
Arch 09 9.5: "Rule that is always true: `used_usd` = settled spend + open reservations. There is no nightly reset." "No paid call without a reservation." "`used_usd` is never recomputed in normal work; only `ledger_export import` sets it." Arch 05 5.3: money is `numeric(12,6)`; `month` is a `date`, the first day of the UTC month. There is no global monthly stop. Paths are relative to the FinAdvisor repo.

Earlier tickets give: `llm_ledger.tenant_id`, `turn_id`, `month`, `estimated` and `Ledger.append` (E2-T7), and `backend/src/llm_gateway/budget.py` with a small budget protocol and an always-allow implementation that the chat route calls (E2-T11; `top_up` also used by E2-T12). Replace that implementation. Change nothing else in the E2-T11 code.

**Migration** (the next free migration number in `backend/migrations/versions/`; follow the grant and policy style of `0003_roles_rls.py`)
- `tenants.monthly_budget_usd numeric(12,6) NOT NULL DEFAULT 0` (ASSUMPTION: default 0, so no spend until a limit is set). `fa_app` and `fa_eval` can only read it (table SELECT exists); give `fa_worker` column SELECT on it.
- `tenant_budget(tenant_id uuid REFERENCES tenants, month date, used_usd numeric(12,6) NOT NULL DEFAULT 0, PRIMARY KEY (tenant_id, month))`.
- `budget_reservation(turn_id uuid PRIMARY KEY, tenant_id uuid NOT NULL REFERENCES tenants, month date NOT NULL, amount_usd numeric(12,6) NOT NULL, created_at timestamptz NOT NULL DEFAULT now())`.
- ENABLE and FORCE RLS on both, tenant policy `tenant_id = app.tenant_id`. `fa_app`, `fa_worker` and `fa_eval`: SELECT, INSERT, UPDATE on `tenant_budget`; SELECT, INSERT, UPDATE, DELETE on `budget_reservation`. Every `fa_eval` policy, writes included, is also pinned to the `eval` tenant.
- `llm_ledger`: grant `fa_worker` SELECT, INSERT and add its two policies; grant `fa_eval` INSERT (it has SELECT) and add its insert policy. Existing policies stay.
- Not here: `fa_worker` INSERT on `outbox` (E4).
- Add the two tables wherever `src/db/rls.py` or the RLS tests list tables.

**Budget** (`budget.py`). Every method takes the `tenant_id` and runs short transactions with `app.tenant_id` set.
- `reserve(tenant_id, turn_id, amount_usd)` returns the reservation (with its `month`) or None when refused.
  0. Clean up first: settle each reservation of this tenant older than 5 min by the dead-turn rule, each in its own transaction that locks the row of that reservation's month. One transaction never holds two budget rows.
  1. `INSERT INTO tenant_budget ... VALUES (:t, :m, 0) ON CONFLICT DO NOTHING`.
  2. `SELECT ... FOR UPDATE` that row. This is the lock for every budget change.
  3. `:r = max(amount_usd, 0.015)`. If `used_usd + :r` is over `tenants.monthly_budget_usd`, return None. Else add `:r` to `used_usd` and insert the reservation row.
  - On success bind `tenant_id`, `turn_id` and `budget_month` in structlog contextvars, so the ledger rows of the turn (embed and rerank too) carry them (E2-T7).
  - A database error returns None (ASSUMPTION: no paid call without a reservation).
- `top_up(tenant_id, turn_id, amount_usd) -> bool`: lock the month row of the existing reservation (not of today), check the limit, add to `amount_usd` and to `used_usd`. No reservation or over the limit: False.
- `settle(tenant_id, turn_id)`, one transaction, also after an error or a disconnect: lock the budget row, delete the reservation and read its amount; no row = already settled, stop. If a ledger append failed for this turn, or a call of this turn that the provider may have billed returned no `usage` (rerank or embed timeout, dropped reply), `KongTransport` records the `turn_id` and settle adds an `estimated` row for amount minus the ledger sum when above 0. (`Ledger` and `KongTransport` keep these `turn_id`s in memory; add this.) Then `used_usd = used_usd + actual - amount`, where actual = SUM of the ledger rows of this `turn_id`. An upper-bound row of E2-T7 counts, also when it is above the amount.
- Dead turn (clean-up in step 0): as settle, but always add the `estimated` row for amount minus ledger sum when that is above 0.
- An `estimated` row has `provider='openai'`, `model='estimated'`, zero tokens (ASSUMPTION) and the reservation's `tenant_id`, `turn_id` and `month`.
- A refused reserve needs no new code in the chat route: arch 09 9.5: "The api still looks in the answer cache; on a miss it searches with full text only (no embedding, OR words) and shows passages only. Other tenants are not affected." E2-T11 does this.
- Other paid calls (history summary, online judge, ingest or eval batch) use the same class with their own uuid as `turn_id`; if refused, the step is skipped. A batch is at most 2 min. Their callers are not in this ticket.
- Remove the always-allow class, `LLM_MONTHLY_HARD_STOP_USD` wherever it appears, and any global spend check.

**Export** (new `backend/src/llm_gateway/ledger_export.py`, run from `backend/` as `python -m src.llm_gateway.ledger_export`)
- Row format: one JSON object per line with exactly `id, ts, tenant_id, turn_id, month, estimated, provider, model, tokens_in, tokens_out, cost_usd, request_id` (`ts` ISO 8601 UTC, `month` `YYYY-MM-DD`, `cost_usd` a decimal string, ids may be null). E5 runner files reuse it. No other lines.
- `export [--bucket B] [--key K]`: rows with this UTC month in `month`; defaults `PERSIST_BUCKET` and `ledger/<YYYY-MM>.jsonl`. Run as `fa_app`. Read the ledger and the reservations in one REPEATABLE READ transaction per tenant (rows without a tenant once). For each open reservation also write one `estimated` row for amount minus the ledger rows of that turn, when above 0; its `id` is `uuid5` of the `turn_id`. If the object exists, merge by `id`; drop an old open-reservation row whose turn is now settled in this database (ASSUMPTION).
- `import [--bucket B] [--key K]`: check the whole file first (a bad line: exit 1, nothing inserted). Insert into `llm_ledger`, `ON CONFLICT (id) DO NOTHING`. Then for each (tenant, month) in the file, in its own transaction with that tenant set and under the same row lock (reserve steps 1 and 2): `used_usd` = SUM(ledger rows of that `month` whose `turn_id` has no open reservation, or is null) + SUM(open reservations of that month).
- `mtd [--bucket B] [--key K]`: no database; prints the sum of `cost_usd` in the object; exit 0 below `PREFLIGHT_LEDGER_MAX_USD`, exit 3 at or above; a missing object is 0; any other error exits 1.
- Uses `boto3` (already a dependency) with the default credential chain; bucket creation is E7.

**Config** (`backend/src/config.py`, `.env.example`, `docker-compose.yml` `x-backend-env`): `PREFLIGHT_LEDGER_MAX_USD=20` (> 0; reuse the field if it exists).

**Limits.** Demo limits (3 firms x $4, `public` $5, `eval` $8) are set by the seed (E4-T10). The tests here set their own limits. Write in `docs/testing.md` that until the seed exists a local tenant needs `monthly_budget_usd` set by SQL, or every answer is passages only. Update the E2-T11 chat tests to set a limit.

**Tests** run on the integration Postgres and `moto`; no AWS account. Files `backend/tests/integration/test_budget.py` and `test_ledger_export.py`; add their counts to `ADDED_INTEGRATION` in `backend/tests/test_service_gate.py`.

Out of scope: seed values (E4-T10), ingest and eval callers (E4, E5), `llm_spend_mtd_usd` and budget alarms (E8), env-down and env-up steps (E7), AWS Budgets and account-age preflight (E7), the Langfuse unit counter (E8).
Live run: E9-T3 (ledger export and import on a real env).

## Tests
- Unit: none. Every rule needs Postgres row locks, RLS or S3, so the tests are integration tests.
- Integration: `backend/tests/integration/test_budget.py` (Postgres), `backend/tests/integration/test_ledger_export.py` (Postgres, moto S3)

## Acceptance criteria
- [ ] The first turn of a new month or tenant reserves with no job: the `tenant_budget` row is created, `used_usd` equals the reservation (at least 0.015), and last month's row is unchanged (`backend/tests/integration/test_budget.py::test_first_turn_of_new_month`).
- [ ] With room for exactly 3 reservations, 20 parallel `reserve` calls give 3 reservations and 17 None, and `used_usd` never passes the limit; `top_up` over the limit returns False and changes nothing; a `top_up` of a last-month reservation changes last month's row (`::test_parallel_reserves`, `::test_top_up`).
- [ ] After a reserve with no settle (process death), a reserve more than 5 min later adds one `estimated` row for amount minus the ledger rows and sets `used_usd` to real spend plus the new reservation; a late settle of the dead turn changes nothing (`::test_dead_turn`).
- [ ] `settle` twice changes `used_usd` once; after a failed ledger append, settle counts the whole reservation through an `estimated` row; an upper-bound row above the amount counts in full (`::test_settle_twice`, `::test_settle_failed_append`).
- [ ] A tenant at its limit gets `degraded retrieval_only`, passages and `done` from `POST /v1/chat` with no HTTP request to Kong, while another tenant is answered live; rows of an embed and a rerank call of a live turn carry its `tenant_id`, `turn_id` and `month` (`::test_chat_over_budget`).
- [ ] As `fa_app`, `fa_worker` and `fa_eval`: a tenant cannot read or write another tenant's budget rows, `fa_eval` writes only for `eval`, no runtime role can update `monthly_budget_usd`, and `fa_worker` and `fa_eval` can insert into `llm_ledger` (`::test_budget_grants_and_rls`).
- [ ] Export then import into an empty database (moto S3) keeps each tenant's total and the exact row keys; a second import and a second export change nothing (`backend/tests/integration/test_ledger_export.py::test_roundtrip_keeps_tenant_totals`); an import while a turn is open does not count it twice (`::test_import_with_open_turn`); a bad line imports nothing (`::test_bad_line`).
- [ ] `mtd` exits 3 at 21 USD, 0 at 19.99 and 0 with no object (`::test_mtd_exit_codes`), and `grep -r LLM_MONTHLY_HARD_STOP_USD backend/src .env.example docker-compose.yml` prints nothing (`backend/tests/integration/test_budget.py::test_no_global_stop`).
- [ ] A call that did not reach the provider, or that got 429, costs 0 and adds no ledger row, and `settle` returns its whole reservation (`::test_unreached_and_429_cost_zero`).
- [ ] After the migration a tenant with no set budget has `monthly_budget_usd` = 0 and `reserve` returns None (`::test_default_budget_zero`).
- [ ] With the database failing, `reserve` returns None and no request goes to Kong (`::test_reserve_db_error`).
- [ ] Given a rerank call that times out after the request was sent, settle adds one `estimated` row; a connect error, Kong 401, 404 or 429, an internal ALB 502, 503 or 504 before any byte, or a provider 429 adds none (`test_budget.py::test_settle_usage_missing`).
