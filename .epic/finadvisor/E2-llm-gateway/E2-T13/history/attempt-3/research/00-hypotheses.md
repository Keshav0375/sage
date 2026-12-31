# E2-T13: design hypotheses for the research parts to confirm or refute

Not findings. The researcher read budget.py, transport.py, meter.py, gateway.py, pipeline.py, store.py, main.py, db/rls.py, 0003, 0007 and wrote these. A part answers "holds" or "refuted: <evidence>, use <X>". W = context/.runtime/sde/worktrees/E2-T13.

## H1 Closing a turn_id (settle, late reserve or top_up, across processes)
- `reserve` always stores `amount_usd >= 0.015`, so `amount_usd = 0` is free as a "closed" marker. Settle and dead-turn clean-up set the row to amount 0 and `created_at = now()` instead of leaving nothing. No extra column. Clean-up deletes markers older than 5 min (FOR UPDATE SKIP LOCKED).
- reserve: `INSERT INTO budget_reservation ... ON CONFLICT (turn_id) DO NOTHING`; no row inserted (open or closed) = roll back, None. top_up on amount 0 = False.
- settle: (1) read the row without a lock. None: insert a marker ON CONFLICT DO NOTHING. This waits for an uncommitted reserve of the same turn_id, while settle holds no budget row, so no deadlock. Conflict: read again. (2) lock `tenant_budget (tenant, month of the row)`; (3) read the amount again under that lock; 0 = already settled, stop.
- Every reader of "open reservations" (clean-up, export, import) needs `amount_usd > 0`.

## H2 Calls with no ledger row (in memory, KongTransport)
- Pessimistic by default: before the request is sent, the transport files an entry (turn_id -> call -> upper bound USD). The entry goes away only when the ledger row is committed, or when the outcome is known to cost 0: ConnectError, ConnectTimeout, PoolTimeout, local 413, Kong 401/404/413/429, provider 429, 502/503/504 before any byte. Then a cancel at any point is covered without its own except branch.
- Settle's `estimated` row = min(amount - ledger sum, sum of the entries still there), rounded up to 6 decimals, when above 0. A failed ledger append sets its entry to "whole reservation" (ticket AC 4). Arch 09 9.5 Settle step 2: "for the missing part, up to the amount". The ticket says amount minus sum. Reason for the bound: a cache hit cancels the query embed nearly every time, and would else cost the tenant about $0.015 for a cached answer.
- Dead turn: always the whole amount minus the ledger sum.
- Entries of a turn are dropped only after settle has committed, so a settle that was cancelled and is run again still sees them.

## H3 Drain and time limits
- settle first waits at most 1.0 s for this turn's pending writes, then runs its transaction; the pipeline abandons settle after 2.0 s. A write still pending counts as missing.
- Lifespan: after the turns have ended and before the pool closes, wait at most 1 s for all writes (73 + 1 < 75 s grace).
- Writes are capped by an asyncio.Semaphore in the transport, below the pool size; a waiting write holds no connection; the wait is inside the 5 s write limit.
- A settle that is cancelled or abandoned: one transaction, so all or nothing; the reservation stays and the dead-turn rule counts it.

## H4 Ids that do not parse
- tenant_id, turn_id, month: a bad value becomes NULL (month: the current UTC month), the row is written, and one error line names the field, never the value.

## H5 Rounding
- `used_usd` and `amount_usd` stay numeric(12,6). llm_ledger.cost_usd stays plain numeric, the exact truth. Settle rounds the turn's ledger sum UP to 6 decimals. Import groups by coalesce(turn_id, id) and rounds each group up the same way, so export + import gives the same `used_usd` as settle did. Over-count at most 1e-6 USD per turn. Amounts from Python are quantized ROUND_CEILING.

## H6 Reservation size (D20)
- One token is at least one byte, so `len(body bytes)` as input tokens at the cache-write price plus max_completion_tokens at the output price is an upper bound (limit: assumes the provider adds fewer hidden tokens than the JSON wrapper has bytes). bytes / 3 is not.
- `LLMGateway.worst_case_usd(request) -> Decimal` uses the bytes that `_top_up` already encodes; `_top_up` (retry) and later E2-T12 (fallback) use it too.
- In `_answering`, before `turn.start("answering")`: top_up the full worst case of the answer call. The base reservation (>= 0.015) then pays for the embed attempts and the rerank only. False = `turn.skip("answering", "verifying")` and `_passages_only`, as for a refused reserve.
- To check: is 0.015 a true bound for 3 embed attempts plus one rerank at the largest question and 15 largest candidates? If not, what makes it one with the least code?

## H7 Locks
- Only `tenant_budget` rows are contended. reserve: budget row, then reservation insert. settle and top_up: budget row, then reservation row. Clean-up: one transaction per dead turn. Import: one transaction per (tenant, month). No transaction holds two budget rows.
- The ledger SUM by turn_id runs under the row lock, so llm_ledger needs an index on turn_id in this migration.

## H8 Export
- fa_app sees only its own and the public row of `tenants`, so the export finds tenants from llm_ledger (all months) plus PUBLIC and EVAL. A tenant whose first turn ever is open and has no ledger row is missed.
- Import must not insert an open-reservation row (id = uuid5 of turn_id) when this database already knows that turn (a reservation row or another ledger row), else the turn counts twice after it settles.
