verdict: PASS
sha: 9f5e6bcd4a15480dc42640913bd8904839c6d080

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/llm_gateway/budget.py:98-103 and :112-125 (`used_usd numeric(12,6)`, column: 0010_tenant_budgets.py:33) | the bound of 9f5e6bc is per call; the sum of many calls has none | needs a faulty provider: 64 replies at int32 tokens (terra), or 32 (sol), from turns already open in one tenant and month. The last settle raises `NumericValueOutOfRangeError`, its reservation stays open. One such settle already refuses new turns of a tenant with a normal limit | none in this ticket |

Round 1 verdict unchanged (PASS). The 3 round 1 notes stand. 9f5e6bc makes a single call always fit, which closes the case of attempt 6's finding for this lens.

## Change
`git diff --stat 1bb3072 9f5e6bc`: `transport.py` (+5 -1) and `test_transport_ledger.py` (+25). No migration, grant, policy or SQL text changed.

## Values written from a reply (9f5e6bc)

| value | column type | largest possible | bound at (backend/src/llm_gateway/) |
|---|---|---|---|
| tokens_in | `llm_ledger.tokens_in integer` | 2,147,483,647; code accepts more, the append then fails and no row is written | 0002_v3_schema.py:255 (column); `_counts` only requires > 0 |
| tokens_out | `llm_ledger.tokens_out integer` | the same | 0002_v3_schema.py:256; `_counts` only requires >= 0 |
| cost_usd, reported usage | `llm_ledger.cost_usd numeric` (no precision) | 15,676.6306231 (terra); 31,353.2612462 (sol, dearest priced model) | transport.py `_counts` (cached and written within 0..prompt_tokens) + the two int32 columns; meter.py:44-46 prices all input again as ordinary when both equal it |
| cost_usd, unusable usage | same | body of at most 1 MiB as cache writes plus the request's `max_completion_tokens` (under 3 USD at sol, plus output) | transport.py:336-341 `_bound_tokens`, :364 413 above `KONG_MAX_BODY_BYTES` |
| estimate (`_ESTIMATE`) | `llm_ledger.cost_usd numeric` | the reservation: at most 999,999.999999 | budget.py:92 and :96 `LEAST(amount - cost, missing) > 0`; `amount_usd numeric(12,6)`, limited by `monthly_budget_usd` (budget.py:69, :109) |
| used_usd after settle | `tenant_budget.used_usd numeric(12,6)` | column maximum 999,999.999999; one largest call gives 31,353.261247. No bound on the sum of calls | budget.py:99-101 |
| used_usd after recompute | same | the same: closed turns rounded up, plus open reservations | budget.py:113-123 |

The export line also holds one largest call: `_COST` allows 6 integer digits (ledger_export.py:52), tokens are within `_MAX_INT`.

## Measured
`research/probe/review-db/r2.py`, output `r2.out` (`run-r2.sh`): Postgres 17.10, head 0010, shipped `TenantBudget`, `KongTransport`, `Ledger`, role `fa_app`, stub replies.

| case | settle | recompute | ledger cost | used_usd | open |
|---|---|---|---|---|---|
| one call, int32 tokens, cached = written = prompt, terra | ok | ok | 15676.63062310 | 15676.630624 | 0 |
| the same, sol | ok | ok | 31353.26124620 | 31353.261247 | 0 |
| prompt_tokens = 2^31 | ok | ok | estimate 0.015000 | 0.015000 | 0 |
| completion_tokens = 2^31 | ok | ok | estimate 0.015000 | 0.015000 | 0 |
| reservation 999,999.999999, append fails | ok | ok | estimate 999999.999999 | 999999.999999 | 0 |

For both int32 failures the append failed (`missing_usd` was None) and settle charged the whole reservation and closed the turn.

## How many largest calls pass 999999.999999

| model of the call | calls that fit | the call that passes | measured (limit 5, all turns reserved first) |
|---|---|---|---|
| gpt-6.1-terra (default answer) | 63 | 64th | settle 64 raised; used_usd 987627.744312, 1 open |
| gpt-6.2-sol (dearest) | 31 | 32nd | settle 32 raised; used_usd 971951.113657, 1 open |

What stops it earlier: `reserve` (and `top_up`) require `used_usd + amount <= monthly_budget_usd`. After the first such settle a new reserve returned None (measured, both models). So the further calls must belong to turns that were already open before that settle (a limit of 5 USD allows about 333 reservations of 0.015), or be later calls of those same turns. The column does not stop that; only the number of concurrently open turns does. `recompute` still succeeded afterwards, because the turn that stayed open counts its reservation, not its ledger rows.

The export's file total has the same 999,999.999999 cap (ledger_export.py:53), over all tenants of the month together (read, not run).

## Checked and fine
- Negative or oversized details no longer reach SQL: `_counts` returns None and the call is priced by the byte bound (diff; the new tests were read, not run).
- Worktree `git status --porcelain` empty; container `t13-r2-db-pg` (port 28441) removed.

## Not checked
- Concurrency, cancel, policy and migration runs of round 1: not repeated, no SQL changed.
- The repo's pytest, lint and type runs: not this lens.
- Calls without a turn (no reservation, counted by `recompute`): no such caller was exercised.
- Whether a real provider can send such counts: no account.

# Round 1 (1bb3072)

verdict: PASS
sha: 1bb30724670bffdda7a19878dfa3667e814a3d4f
| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/llm_gateway/budget.py:137-144 (same for every `session.begin()` in the app) | SQLAlchemy library behaviour, not budget code: a second cancel on the very next await leaves a closed connection in the pool | cancel at await k and again at k+1 during `reserve`, `top_up` or `settle`; the next DB call raises `InterfaceError: connection is closed` once, then the pool heals. A `reserve` would refuse one turn; a `settle` would leave the row for the 5 minute rule (over-count). No money lost. `control.py` shows the same with a plain `select 1` session. The pipeline cancels once; only shutdown cancels twice | none in this ticket |
| note | backend/src/llm_gateway/ledger_export.py:74-77, budget.py:119-133 | no index serves `WHERE tenant_id AND month` or `DISTINCT tenant_id` on `llm_ledger` | EXPLAIN at 200,000 rows: seq scan, 4.7 ms per tenant in export, 9.4 ms in recompute while the month row is locked; export cost grows with tenants x rows | when the ledger is large (E7): index `llm_ledger (tenant_id, month)` |
| note | backend/migrations/versions/0010_tenant_budgets.py:36 | only a superuser can set `monthly_budget_usd`; arch 05 line 32 says seed or onboarding sets it | `set role fa_owner; update tenants set monthly_budget_usd=5` gives `UPDATE 0` (FORCE RLS, no owner policy). Default 0 refuses every tenant | E4-T10 / E8-T20 must add the owner policy they name |

No finding of severity blocker or fix. In every run below `used_usd` equalled open reservations plus, per closed turn, the ledger sum rounded up to 6 places. No row needed explaining: no late ledger row occurred.

## Checked and fine
Probe: `research/probe/review-db/` (`run.sh up`, `run.sh alembic fin upgrade head`, `run.sh py <script>`; output in the `.out` file of each script). Postgres 17.10, shipped `TenantBudget`, `KongTransport` (stub `httpx.MockTransport`, replies and `ReadTimeout`), real `Ledger`, role `fa_app`.

Races (`races.py`). Each ended with diffs none, idle-in-transaction 0, deadlocks 0, limit violations 0 (trigger on `tenant_budget`), pool checked out 0, and no open reservation.

| Check | Rounds | End state |
|---|---|---|
| reserve against settle, same turn | 300 | settle ran first in 226, leaving the row open until a second settle closed it. The pipeline settles only after `reserve` ended or was cancelled |
| two settles of one turn, same transport / second transport | 300 / 300 | no turn with 2 estimates |
| dead-turn clean-up against live settle | 300 | dead won 76, settle won 224; closed exactly once |
| top_up against settle | 300 | True 153, False 147 |
| top_up against dead-turn clean-up | 300 | True: estimate 0.040 (212); False: 0.020 (88). The top-up is never lost |
| 20 parallel reserve + top_up, limit 0.1 | 100 (2,000 turns) | never above the limit |
| last month's reservations closed (settle, top_up, dead) while this month is reserved | 150 | each month row correct |

- Cancel at each await (`cancel.py`): `reserve` 18 points, `reserve` with 2 dead turns 34, `top_up` 9, `settle` 10, then `settle`. No cancel was swallowed, no orphan, no diff, no stuck session. Also with a second cancel 2 and 3 awaits later (+1: the first note). Cancel while blocked on the month row lock in Postgres, for all three: no diff, no session left.
- Two OS processes, one tenant (`procs.py`): 1,600 turns at limit 100 (11 abandoned rows still open, as intended) and 1,600 at limit 0.15 (used 0.140923, none open). No diff, no duplicate estimate, no violation, no deadlock.
- `import_ledger` + `export_ledger` in a loop against 900 turns (reserve, append, top_up, settle), moto (`imp.py`): 131 imports with rows in every turn: no diff, no synthetic row imported. 77 imports with turns that had no ledger row: no diff; 13 synthetic rows imported for turns that then settled empty, none beside a real row: stated limit L3. A further import changes nothing.
- Migration (`migrate.sh`): empty to head; 0009 with 1,000 ledger rows to head, downgrade, head again; downgrade and upgrade of the probe database. One new revision, one head (0010), no merged file changed. Expand only.
- RLS: both new tables ENABLE + FORCE, owner `fa_owner`. `pg_policies` holds every name in `rls.py` (only extra: `v2_chunks.chunk_visibility`, not from this ticket).
- Cross-tenant (`rls.py`), `fa_app`, `fa_worker`, `fa_eval` (also with `app.tenant_id` spoofed to the victim), victims a firm and `public`: select 0 rows, insert refused by policy, update 0, delete 0 or no grant. Unset setting raises. None of the three can update `monthly_budget_usd`, or update or delete `llm_ledger`.
- `reserve`, `top_up`, `settle` and the dead-turn path work as `fa_app`, as `fa_worker`, and as `fa_eval` on the eval tenant; `fa_eval` on a firm tenant gets None.
- Grants match arch 05 lines 67-68. `llm_ledger` read policy `true` for `fa_worker`: arch 05 5.4.
- EXPLAIN (`ex.py`, 200,000 ledger rows): settle, estimate, insert check and export per-turn SUM use `llm_ledger_turn_idx` (under 0.4 ms). Dead-turn query: seq scan of `budget_reservation` at 400 rows, 0.02 ms; the table holds open turns only. Recompute: see note 2.
- Held connection: `settle` drains before it opens a transaction (budget.py:203-204); no transaction of `budget.py` spans a model call.

## Not checked
- Frozen or paused database: Docker is shared, and frozen-database limits are a recorded follow-up.
- The budget inside the running pipeline or app: the methods were called directly.
- The repo's pytest, lint and type runs: not this lens.
- A late ledger row after settle: stated limit, not provoked.
- Two imports at once: the rule list marks it NO TEST.
- RDS behaviour (no true superuser): not reachable here.

## Pieces for later tickets
- E4 (E4-T10): owner policy so seed can set budgets (note 3).
- E5: the eval run must pass the eval tenant on every ledger write; `fa_eval` rows with another tenant are refused.
- E7: index for export and recompute (note 2); export while the api serves loses turns reserved after the read (stated limit L2).
- E8: `tenant-create` needs the same owner policy (E8-T20). The spend gauges (E8-T3/T4) read `tenant_budget` as `fa_worker`, which sees one tenant per `app.tenant_id` and cannot list firm tenants: a sum over all tenants needs a tenant list or a new read path.
