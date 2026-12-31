# E2-T13 budget SQL: exact statements, lock order and races

## Answer

Measured on Postgres 17.10, as `fa_app` with FORCE RLS, after `alembic upgrade head` (0009) plus the probe's own T13 DDL, through SQLAlchemy 2.0.49 + asyncpg 0.31.0: 58/58 checks and 4/4 forced-order checks pass. The SQL below is the text that ran.

| Hypothesis | Verdict |
|---|---|
| H1 closing a turn_id | Goal holds, mechanism replaced. **No marker rows, no `amount_usd = 0`, no marker clean-up.** `reserve` and settle/dead turn first take `pg_advisory_xact_lock` on the turn_id, and `reserve` refuses a turn_id that already has ledger rows. Settle deletes the row, as the ticket says. |
| H5 rounding | Holds. Ceil the per-turn ledger sum to 6 places in settle and import; quantize Python amounts with `ROUND_CEILING`. |
| H7 locks | Holds, with the turn lock in front. No transaction holds two budget rows; 0 deadlocks in 750 turn lives + 150 imports. The index on `llm_ledger.turn_id` is needed. |
| H3, lock side | Holds. A settle cancelled at any point is all or nothing and frees its locks. A ledger append is not blocked by the budget lock, so one that lands after settle's SUM is NOT in `used_usd`: only settle's estimate covers it. |

### SQL (paste)

Every transaction starts with `_SCOPE`. `budget.py` has no `Principal`, and the budget, tenants and ledger policies need only `app.tenant_id`.

```python
_SCOPE = text("SELECT set_config('app.tenant_id', :t, true)")  # :t is str
_LOCK_TURN = text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))")  # :key = str(turn_id)
_ENSURE_MONTH = text(
    "INSERT INTO tenant_budget (tenant_id, month, used_usd) VALUES (:t, :m, 0) "
    "ON CONFLICT (tenant_id, month) DO NOTHING"
)
_LOCK_MONTH = text("SELECT used_usd FROM tenant_budget WHERE tenant_id = :t AND month = :m FOR UPDATE")
_INSERT_RESERVATION = text(
    """INSERT INTO budget_reservation (turn_id, tenant_id, month, amount_usd)
    SELECT CAST(:turn AS uuid), b.tenant_id, b.month, CAST(:amount AS numeric)
    FROM tenant_budget b JOIN tenants t ON t.id = b.tenant_id
    WHERE b.tenant_id = :t AND b.month = :m
        AND b.used_usd + CAST(:amount AS numeric) <= t.monthly_budget_usd
        AND NOT EXISTS (SELECT 1 FROM llm_ledger WHERE turn_id = CAST(:turn AS uuid))
    ON CONFLICT (turn_id) DO NOTHING
    RETURNING turn_id"""
)
_CHARGE = text(
    "UPDATE tenant_budget SET used_usd = used_usd + CAST(:amount AS numeric) "
    "WHERE tenant_id = :t AND month = :m"
)
_DEAD_TURNS = text(
    "SELECT turn_id FROM budget_reservation "
    "WHERE tenant_id = :t AND created_at < now() - interval '5 minutes' ORDER BY created_at"
)
_MONTH_OF = text("SELECT month FROM budget_reservation WHERE turn_id = :turn AND tenant_id = :t")
_CLOSE = text(
    "DELETE FROM budget_reservation WHERE turn_id = :turn AND tenant_id = :t RETURNING amount_usd"
)
# :missing = how much may have been billed with no ledger row. 0: none. NULL: the whole rest.
# (LEAST ignores NULL.)
_ESTIMATE = text(
    """INSERT INTO llm_ledger (id, provider, model, tokens_in, tokens_out, cost_usd,
        tenant_id, turn_id, month, estimated)
    SELECT gen_random_uuid(), 'openai', 'estimated', 0, 0,
        LEAST(CAST(:amount AS numeric) - s.cost, CAST(:missing AS numeric)),
        CAST(:t AS uuid), CAST(:turn AS uuid), CAST(:m AS date), true
    FROM (SELECT coalesce(sum(cost_usd), 0) AS cost FROM llm_ledger
          WHERE turn_id = :turn AND tenant_id = :t) s
    WHERE LEAST(CAST(:amount AS numeric) - s.cost, CAST(:missing AS numeric)) > 0"""
)
_SETTLE = text(
    """UPDATE tenant_budget SET used_usd = used_usd - CAST(:amount AS numeric) + (
        SELECT ceil(coalesce(sum(cost_usd), 0) * 1000000) * 0.000001 FROM llm_ledger
        WHERE turn_id = :turn AND tenant_id = :t)
    WHERE tenant_id = :t AND month = :m"""
)
_TOP_UP = text(
    """UPDATE budget_reservation r SET amount_usd = r.amount_usd + CAST(:amount AS numeric)
    FROM tenant_budget b JOIN tenants t ON t.id = b.tenant_id
    WHERE r.turn_id = :turn AND r.tenant_id = :t
        AND b.tenant_id = r.tenant_id AND b.month = r.month
        AND b.used_usd + CAST(:amount AS numeric) <= t.monthly_budget_usd
    RETURNING r.turn_id"""
)
_RECOMPUTE = text(  # ledger_export import
    """UPDATE tenant_budget SET used_usd = (
        SELECT coalesce(sum(ceil(g.cost * 1000000)), 0) * 0.000001 FROM (
            SELECT sum(l.cost_usd) AS cost FROM llm_ledger l
            WHERE l.tenant_id = :t AND l.month = :m AND NOT EXISTS (
                SELECT 1 FROM budget_reservation r
                WHERE r.tenant_id = :t AND r.turn_id = l.turn_id)
            GROUP BY coalesce(l.turn_id, l.id)) g
    ) + (
        SELECT coalesce(sum(amount_usd), 0) FROM budget_reservation
        WHERE tenant_id = :t AND month = :m
    )
    WHERE tenant_id = :t AND month = :m"""
)
```

Migration (the measured index): `CREATE INDEX llm_ledger_turn_idx ON llm_ledger (turn_id)`.

### Transaction order

Lock order everywhere: **1 turn advisory lock, 2 one `tenant_budget` row, 3 that turn's reservation row and unique-index entry, then the ledger insert.** Each numbered line below is its own statement.

`reserve(t, turn, amount)`: one `try` around all of it, any `Exception` gives None.
- **Step 0**, own transaction: `_SCOPE`, `_DEAD_TURNS`. Then for each dead turn a separate `close(missing=None)` transaction.
- **Steps 1-3**, one transaction, with `r = money(max(amount, Decimal("0.015")))`, `m` = first day of the UTC month, computed once: `_SCOPE`, `_LOCK_TURN`, `_ENSURE_MONTH`, `_LOCK_MONTH`, `_INSERT_RESERVATION` (no row: return None; committing the empty month row is harmless), `_CHARGE(r)`. Commit, return `Reservation(m)`.

`close(t, turn, missing)` = settle and dead turn, one transaction: `_SCOPE`, `_LOCK_TURN`, `_MONTH_OF` (none: stop), `_LOCK_MONTH`, `_CLOSE` (none: stop), `_ESTIMATE(amount, missing)`, `_SETTLE(amount)`.

`top_up(t, turn, a)`, one transaction, no turn lock: `_SCOPE`, `_MONTH_OF` (none: False), `_LOCK_MONTH`, `_TOP_UP(money(a))` (none: False), `_CHARGE(money(a))`.

`import`, one transaction per (tenant, month): `_SCOPE`, `_ENSURE_MONTH`, `_LOCK_MONTH`, `_RECOMPUTE`.

```python
def money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.000001"), rounding=ROUND_CEILING)
```

### Why no two budget rows are held at once
Each transaction names exactly one `(tenant, month)`: reserve today's, `close` and `top_up` the month read from the one reservation, import one pair. Step 0 is one transaction per dead turn. A transaction waiting for the turn lock holds nothing, since it is the first lock taken. So no cycle can form, including on a hash collision of two turn_ids (they only queue).

### Why the turn lock closes the race
`reserve` sends COMMIT only after `_LOCK_TURN` returned. So any reserve that can still commit holds the turn lock, and settle waits for it. Settle and dead turn then read in a LATER statement, which gets a fresh snapshot (READ COMMITTED). Both parts are needed:
- without the lock the reservation is orphaned (measured);
- lock and read in ONE statement also orphans it: it waited 0.82 s and still saw no row (measured).

Residual, reasoned: a reserve that had not yet taken the lock when settle committed, yet went on, would orphan a row. A cancelled coroutine sends nothing more, so this needs a swallowed cancel. The result would be an over-count by the dead-turn rule, never a loss.

### Interleavings

| Case | End state | Probe |
|---|---|---|
| 20 parallel reserves, room for 3 | 3 reservations, 17 None, used 0.045000 | pass, 20 rounds |
| reserve commits before settle | used 0, no row | pass |
| reserve commits during settle | settle waits (0.84 s), used 0, no row | pass; control without lock: used 0.015, 1 orphan |
| reserve cancelled during COMMIT, then settle (commit lands / aborted) | used 0, no row | pass, both |
| reserve cancelled while waiting for the month row, then settle | nothing added | pass |
| settle of a turn not yet reserved, then reserve of it | accepted as a new reservation (prior spend is 0) | pass |
| top_up wins the lock, then settle | settle releases the raised amount; used = real spend | pass, 100 |
| settle wins, then top_up | top_up False, used = real spend | pass, forced |
| top_up wins, then dead-turn clean-up | used = amount incl. top-up, estimate for it | pass, 100 |
| clean-up wins, then top_up | False, used = 0.015 | pass, forced |
| two clean-ups of one dead turn | one estimate row, used = amount once | pass, 100 |
| settle twice in parallel | used changes once | pass, 100 |
| late settle of a dead turn | no change | pass |
| settle cancelled while waiting for the row | unchanged; backend stops waiting; rerun closes | pass |
| settle cancelled before COMMIT | rolled back, no idle-in-transaction session | pass |
| settle cancelled during COMMIT (lands / aborted), then settle | same final state, once | pass, both |
| import against open reserve (same db) | open turn counted once, at its amount | pass |
| import first, then settle / settle first, then import | used = real spend | pass, 100 + forced |
| import against reserve | both counted | pass, 50 |
| reservation of last month next to today's | two rows, independent; top_up and dead clean-up change last month only | pass |
| second reserve, open turn_id (also 10 at once) | one reservation, others None | pass |
| second reserve, closed turn_id with ledger rows | None, used unchanged | pass |
| second reserve, closed turn_id with no spend | new reservation, correct accounting | pass |
| random mix, 5 rounds x 150 turns, 2 importers, 2 months | used = per-turn ceil of ledger in all 10 tenant-months; peak 0.598853 <= limit 0.6 | pass |

### Database questions
- **ON CONFLICT DO NOTHING** waits for the uncommitted row: 0 rows after its commit, 1 after its rollback. It works under RLS with `fa_app`'s grants, and on `tenant_budget` too. Another tenant's equal turn_id also waits and inserts nothing, with no error (turn_id is `uuid5(tenant:user:key)`, `pipeline.py:292`, so this cannot happen in normal work).
- **FK to tenants** works for `fa_app` and `fa_worker` (the worker has no table SELECT on `tenants`); an unknown tenant gives 23503. `fa_app` cannot `FOR UPDATE` `tenants` (42501), so lock `tenant_budget` only.
- **Isolation: READ COMMITTED** (server default; `db/session.py:13-25` sets none). Under REPEATABLE READ, 20 parallel reserves gave 19 errors 40001.
- **statement_timeout** counts lock waits: at 1000 ms both a row-lock wait and an advisory wait ended with 57014 after 1.0 s. The app value is 30000 ms. Settle is abandoned after 2 s by `bounded` first; reserve is bounded only by these 30 s and the turn deadline. No `lock_timeout` is needed: holders are short.
- **Index: yes.** `llm_ledger` has only its primary key (`0002:250`, `0007` adds none). SUM by turn_id over 500,000 rows: 11.6 ms parallel seq scan, under the row lock; with the index 0.039 ms. `CREATE INDEX` took 0.077 s, 7 MB. `_INSERT_RESERVATION` uses it too. Recompute over 100,000 rows of one tenant-month took 0.062 s: no second index.

### Rounding numbers (cost 0.0000004 USD)

| | used_usd after |
|---|---|
| 1 turn, settle | 0.015 - 0.015 + 0.000001 = **0.000001** (ledger keeps 4E-7) |
| same, import | **0.000001** |
| 10 such turns, settle and import | **0.000010** both (exact ledger 0.000004) |
| dead turn with that spend | estimate 0.0149996, ledger 0.0150000, used **0.015000**, import the same |
| without ceil | 0.0000004 stores as 0.000000: spend lost |

`numeric(12,6)` rounds half away from zero: 0.0000004 -> 0.000000, 0.0000005 -> 0.000001, 0.0147004 -> 0.014700, a bound Decimal 0.0147004999 -> 0.014700. `money()` gives 0.0147004 -> 0.014701.

## Evidence

Probe: `research/probe/sql-races/` (`probe.py`, `probe2.py`, `run.sh`, `run2.sh`). Output `budget-races.out` (`SUMMARY checks=58 failed=0`, line 153) and `budget-races-2.out` (`checks=4 failed=0`). The container and its volume are removed; both runs end with an empty leftovers list.

- `budget-races.out:11-71` EXPLAIN plans and timings; `:73-76` server 17.10, read committed, `client_connection_check_interval = 0`; `:79-88` ON CONFLICT, FK, RLS; `:90-99` parallel and reserve-vs-settle; `:101-127` top_up, double close, cancel, import, months; `:129-139` rounding, timeout; `:141-152` stress.
- `budget-races-2.out:10-17`: forced settle-first orders, late append (`used=0.002000 ledger=0.007`), `TRAP one-statement lock+read: row=None ... reservations_after=1`, and the `LIMIT` line.
- https://www.postgresql.org/docs/17/transaction-iso.html (read 2026-12-31): a SELECT "sees a snapshot of the database as of the instant the query begins to run"; after a concurrent commit "The search condition of the command (the WHERE clause) is re-evaluated".
- https://www.postgresql.org/docs/17/runtime-config-client.html (read 2026-12-31): `idle_in_transaction_session_timeout` default 0.
- Code: `store.py:200-217` (`bounded` cancels, never awaits); `pipeline.py:369-373` (settle always runs, 2 s); `meter.py:86-87` (`Ledger.append` is its own transaction).
- Arch: `09-observability.md#95-spend-control` ("This is the lock for every budget change").

## For the plan

- `backend/src/llm_gateway/budget.py`: the SQL and orders above. `ledger_export.py`: `_RECOMPUTE` with the same per-turn ceil. Migration: add `llm_ledger_turn_idx` (the draft `probe/0010_tenant_budgets.py` has it).
- **For the export part (`ledger-export.md`):** there are no marker rows, so drop `amount_usd > 0` and "closed marker". "Open" = any reservation row. Its order (all S rows that are not `known` first, then the rest, then recompute per tenant-month) is race-safe: `known` turns false again only when a turn settles with no ledger row at all.
- Traps:
  1. Keep lock and read in separate statements.
  2. Take `_LOCK_TURN` before any budget row.
  3. The estimate row goes in the settle transaction, never through `Ledger.append`.
  4. Do not set `isolation_level` on this engine.
  5. Keep the `CAST`s: the same parameter is used in two type contexts. `:key` is a str.
  6. `_SETTLE` filters `tenant_id` and the ledger policy is `USING (true)`: keep the filter.
  7. Settle is keyed by turn_id only. A second run of an OPEN turn_id would be refused and then settle the first run's row. `turn_events` seq 0 prevents that run; batches must use a fresh uuid.
  8. `reserve` catches `Exception`, not `BaseException`. An ambiguous COMMIT that returns None is released by the unconditional settle.
- Tests: age a row with `UPDATE budget_reservation SET created_at = now() - interval '6 minutes'`. To force "settle first", hold `close` open before COMMIT; a plain `gather` never produced that order (the other side won 100 of 100 times).

## Decisions

- D1: turn advisory lock instead of H1's marker rows. Reason: one statement, no extra row state, no filters in export, import or clean-up. It adds to arch 9.5 and replaces nothing: the month row stays the lock for every budget change.
- D2: `reserve` refuses a turn_id that has ledger rows. Otherwise a re-run of a settled turn (possible once E4-T11 deletes its `turn_events` row) would count the first run's spend twice.
- D3: `actual` is the per-turn ledger sum rounded UP to 6 places, in settle and import (over-count at most 1e-6 per turn).
- D4: estimate rows of settle and dead turn get `gen_random_uuid()`, not the export's uuid5 id, so an imported row can never make a settle fail on the primary key.

## Unverified

- **Known limit, measured:** importing an old open-turn row into the SAME database, after that turn settled with no ledger row at all, adds its amount (`used 0.015`, true spend 0). Over-count only; `ledger-export.md` L3(a) is the same case.
- A network partition or frozen client could leave a session idle in transaction holding a month row (server default for `idle_in_transaction_session_timeout` is 0). Others would get 57014 after 30 s and be refused. Not probed, no change proposed.
- The probe ran a copy of this SQL with a pool of 30 in one process (separate server sessions), not the implementation with pool 5+10. The ticket's tests must run it again.
- A slow or cancelled COMMIT was simulated with a deferred trigger, not real commit latency.
- `fa_eval` policies and its eval pin were not probed; `fa_worker` only for reserve. The probe's policies are stand-ins for the migration's.
- `hashtextextended` works on 17.10 but I did not find or check a public docs page for it.
- H1's marker design was not probed; it was replaced on size, not on a failure.
