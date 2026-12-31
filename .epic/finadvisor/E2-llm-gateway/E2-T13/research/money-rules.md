# E2-T13 Every money rule and the test that goes red

## Answer

The tables below are the list. Each row is worked out on paper (nothing ran). Where the planned data gives the same value with and without the break, the row is **CHANGED** and "For the plan" holds the edit. No test is added, so B stays 17 and E stays 9.

Beyond the four defects of plan-check.md, the walk found more green breaks: the 5-minute constant (R-age), `forget` just before COMMIT (S-forget2), more than one unanswered call per turn (X-sum), ALB status set (X-alb500), an unparsable old object on export (E-badold), a bad bucket on import (I-bucket), the file-total limit (I-total), rounding of the synthetic row (E-scost), and a skip that drops real rows (I-only).

Tests: FT first_turn_of_new_month, PR parallel_reserves, TU top_up, DT dead_turn, ST settle_twice, FA settle_failed_append, PW settle_waits_for_pending_write, UZ unreached_and_429, UM settle_usage_missing, DZ default_budget_zero, SR small_cost_rounds_up, RS reserve_against_settle, SC settle_cancelled, DB reserve_db_error, GR grants_and_rls (all `B::`). T1-T9 as in plan step 7 (`E::`). Z/K/C/O/CR/BI/CAP/DR = unbilled, billable, cancel_points, open_stream, committed_row, bad_id, capped, drain_waits (transport unit tests). A20/R20 = the two tests in `test_budget_calls.py`.

"RLS" as a reason: the policies of `tenant_budget` and `budget_reservation` filter `tenant_id = app.tenant_id` (ticket line 28), proved by GR. It is never used for `llm_ledger`.

## Test data

- **FT**: limit 100. Seed last month `used_usd` 1. Reserve 0.001, then `0.0200004`. Then the UTC clock case on a new tenant.
- **PR**: limit 0.045, this month row at 0 and held, 20 reserves of 0.015.
- **TU**: `public` limit 100. Tenant limit 0.040. X=Y=0.015 (used 0.030). Over: +0.010001. Exact: +0.010. Then limit 1, +0.0000004 (Y 0.025001, used 0.040001). Move Y to last month (this 0.015, last 0.025001). Set this=1, +0.01 True. Set this=0.015, last=1, +0.01 False. Then the held-row case (last 0.035001, set to 1 while held).
- **DT1**: limit 100. A=B=0.015. Ledger: A 0.004, B 0.002, other tenant with A's turn 1. Move A to last month. Age A **5 min 1 s**, B **4 min 30 s**. Reserve C=0.015.
- **DT2**: as plan (D limit 0.040; D2 has a row 0.030; D1 in last month; ages 7 and 6 min; this month held).
- **ST**: X=0.015 (this month), L=0.020 (moved to last). Ledger: X 0.001, L 0.004, other tenant with L's turn 1.
- **UM**: as plan. Case 1 leaves used = c = money(bound) > 0; case 2 (cap) starts from c.
- **SR**: one turn (0.015) with **two rows of 0.0000002**; settle; then two NULL-turn rows of 0.0000004 and `recompute`.
- **T1**: A=`UUID(int=1)`, B, public, eval. This month: A NULL-turn row 0.0000004; A open turn TA 0.015 with row 0.0040004; B open TB 0.015 (no row); eval open TE 0.015; public row 0.003 with `request_id` "req-1", tokens 7/3; NULL-tenant row 0.002. Last month (`ts`=now): B row 0.001 with `turn_id`=TA (B's only ledger row); a NULL-tenant row; an open reservation of A. Source `used_usd`: A 0.015001, B 0.015, public 0.003, eval 0.015.
- **T2**: tenant A open turn 0.015, row 0.004. Tenant B open turn T0 0.015, **no row**.
- **T5** old object / database: see rows E-*. **T9**: eval only. File: M1 (last) turn row 0.001 + NULL-turn row 0.0000004; M2 (this) turn row 0.002 + NULL-turn row 0.0000004. Target: open eval reservations M1 0.010, M2 0.020 (other turns).

## Scope and lock statements

| id | rule | smallest break | test | data | assert: right / broken |
|---|---|---|---|---|---|
| L1 | every tx starts with `_SCOPE` | omit it in one method | FT, DT, TU, ST, T1 | above | rows visible / RLS hides them: reserve None, no clean-up, False, no settle, empty export |
| L2 | `set_config(..., true)` is local | `false` | NOT TESTABLE | every budget tx sets it again, so no money effect | |
| L3 | `_LOCK_TURN` in reserve, before the month row | drop it, or after `_LOCK_MONTH` | RS | month row held | second lock wait appears / settle finds no row and returns, wait never appears |
| L4 | `_LOCK_TURN` in close, before `_MONTH_OF` | drop it, or after | RS | same | same |
| L5 | same key on both sides, released at commit | session lock, or other key | RS | same | 2 waits, then used unchanged / hang or 1 wait |
| L6 | key is per turn | constant key | NOT TESTABLE | only serialises turns; no money effect | |
| L7 | reserve locks the month row before the check | no `FOR UPDATE` | PR | PR | 3 reservations, used 0.045 / all waiters pass the check |
| L8 | close locks the month row before it touches the reservation | no `FOR UPDATE` | SC | last month held | `_free` succeeds / NOWAIT fails |
| L9 | top_up locks the stored month before the check | no `FOR UPDATE`, or today's month | TU | held-row case | `_free` ok and False / NOWAIT fails |
| L10 | recompute locks the month row | no `FOR UPDATE` | T2 | A: admin holds the row and deletes the reservation; start recompute | used 0.004 / 0.015 |
| L11 | tenant filter on `_LOCK_MONTH` | drop | NOT TESTABLE | RLS | |

## Reserve: statements, minimum, money(), contextvars, error path

| id | rule | smallest break | test | data | assert: right / broken |
|---|---|---|---|---|---|
| R1 | minimum 0.015 | drop `max` | FT | reserve 0.001 | used 0.015 / 0.001 |
| R2 | minimum constant | 0.014725 | FT | same | 0.015 / 0.014725 |
| R3 | `money()` ceils at 6 places, amount and charge | no `money`, half-up, or 7 places | FT | 0.0200004 | amount 0.020001, used 0.035001 / 0.020000, 0.035000 |
| R4 | ceil, not round-up away from zero | `ROUND_UP` | NOT TESTABLE | equal for amounts >= 0 | |
| R5 | month is UTC | `date.today()` or naive `now()` | FT | clock case | 2031-01-01 / real month or 2031-02-01 |
| R6 | month computed once | second `this_month()` call | FT | clock case | all 2031-01-01 / one is 02 |
| R7 | first day of month | no `replace(day=1)` | FT | clock case | 01-01 / 01-31 |
| R8 | `_ENSURE_MONTH` starts at 0 | 1 | FT | | used 0.015 / 1.015 |
| R9 | `ON CONFLICT DO NOTHING` on the month | remove; or `DO UPDATE SET used_usd=0` | FT | second reserve | 0.035001 / None; or 0.020001 |
| R10 | insert joins own tenant `t.id = b.tenant_id` | drop ON | DZ | own limit 0, public 100 | None / reservation |
| R11 | insert filters `b.month` | drop | FT (CHANGED) | last month used 1, limit 100 | reservation month = this / last month |
| R12 | insert filters `b.tenant_id` | drop | NOT TESTABLE | RLS | |
| R13 | `<=` | `<` | PR | | 3 / 2 |
| R14 | check includes the new amount | `used_usd <= limit` | PR | | 3 / 4 |
| R15 | tenant's own limit; column default 0 | default 100 | DZ | no limit set | None / reservation |
| R16 | refuse a turn that has ledger rows | drop `NOT EXISTS` | RS part 2 | settled turn plus a row | None, used same / accepted |
| R17 | that refusal is for this turn only | drop `turn_id=` in it | DT1 | rows exist, reserve C | C accepted, this month 0.030 / None |
| R18 | `ON CONFLICT (turn_id)` | remove | NOT TESTABLE | PK raises, tx rolls back, None either way | |
| R19 | inserted columns: turn, tenant, month, amount | wrong turn or month | ST, FT | | rows as asserted / settle finds nothing; wrong month |
| R20 | no returned row: None, no charge | charge anyway | PR | | used 0.045 / 0.300 |
| R21 | `_CHARGE` adds | `used_usd = :amount` | FT | second reserve | 0.035001 / 0.020001 |
| R22 | `_CHARGE` one month | drop `month=` | FT | | last month 1 / 1.015 |
| R23 | `_CHARGE` tenant filter | drop | NOT TESTABLE | RLS | |
| R24 | bind `budget_month`, `tenant_id`, `turn_id` | drop one | FT | clock case; assert all 3 equal the new call's values | present / missing or stale |
| R25 | DB error: None, no paid call | let it raise, or return a reservation | DB | closed port | None, 200 retrieval_only, 0 Kong calls / error or calls |
| R26 | one `try`, no inner one | swallow a clean-up error | NOT TESTABLE | the uncleaned dead reservation is still in `used_usd`, so the limit holds | |
| R27 | `except Exception`, not `BaseException` | catch cancel | NOT TESTABLE | settle always runs once (`pipeline.py:366-373`) and releases what committed | |

## Clean-up (dead turns)

| id | rule | smallest break | test | data | assert: right / broken |
|---|---|---|---|---|---|
| C1 | step 0 runs | remove | DT1 | | A closed / A stays |
| R-age | older than 5 min | interval 6 min (planned A=6 min stays green) | DT1 (CHANGED) | A 5:01 | A closed / stays |
| C2 | younger survives | interval 4 min (planned B=4 min is on the edge) | DT1 (CHANGED) | B 4:30 | B stays / closed |
| C3 | `<` | `>`, or no age filter | DT1 | | A gone, B stays / reverse, or both gone |
| C4 | `<` against `<=` | | NOT TESTABLE | equal `now()` cannot be built | |
| C5 | `_DEAD_TURNS` tenant filter | drop | NOT TESTABLE | RLS | |
| C6 | `ORDER BY created_at` | drop | NOT TESTABLE | each turn closes alone; no money effect (DT2 relies on it) | |
| C7 | one tx per dead turn | shared tx | DT2 | | D1 gone while D2 waits / never gone |
| C8 | clean-up before the limit check | after | DT2 | | D3 None, D1 gone early / D1 never gone |
| C9 | dead turn counts the whole rest (`missing=None`) | use `missing_usd` | DT1 | no entries | A estimate 0.011 / none |

## top_up

| id | rule | smallest break | test | data | assert: right / broken |
|---|---|---|---|---|---|
| U1 | only this turn's reservation | drop `r.turn_id` | TU | exact case | X 0.015 / 0.025 |
| U2 | only the stored month is checked | drop `b.month = r.month` | TU | this=0.015, last=1 | False / True |
| U3 | own tenant's limit | drop `t.id = b.tenant_id` | TU | over case, public 100 | False / True |
| U4 | `r.tenant_id`, `b.tenant_id` filters | drop | NOT TESTABLE | RLS | |
| U5 | `<=` | `<` | TU | exact case | True / False |
| U6 | check includes the addition | `used_usd <= limit` | TU | over case | False / True |
| U7 | adds to the amount | `amount_usd = :amount` | TU | exact case | Y 0.025 / 0.010 |
| U8 | charges used, the stored month | no `_CHARGE`, or today's | TU | exact; this=1 case | last 0.035001, this 1 / unchanged or this moves |
| U9 | `money()` on amount and charge | none | TU | 0.0000004 | Y 0.025001, used 0.040001 / 0.025000, 0.040000 |
| U10 | `_MONTH_OF` picks this turn | drop `turn_id=` | TU | X this, Y last | last month changes / this month |
| U11 | no reservation or refused: False | return True | TU | over; unknown turn | False / True |
| U12 | early return when `_MONTH_OF` is empty | remove | NOT TESTABLE | `_TOP_UP` returns no row anyway | |
| U13 | DB error: False | raise | DB | | False / raises |

## settle and dead close

| id | rule | smallest break | test | data | assert: right / broken |
|---|---|---|---|---|---|
| S1 | month is the reservation's | today's | ST, DT1 | | last 0.004, this 0.015; estimate in last month / this month moves |
| S2 | `_MONTH_OF` picks this turn | drop `turn_id=` | ST | | last 0.004 / last 0.020 |
| S3 | `_CLOSE` deletes only this turn | drop `turn_id=` | ST | | X stays / gone |
| S4 | `_CLOSE` deletes (second settle is a no-op) | read without delete | ST | settle twice | last 0.004 / -0.012 |
| S5 | `_MONTH_OF`/`_CLOSE` tenant filters; the two "none: stop" branches | drop | NOT TESTABLE | RLS; the turn lock serialises closers, so `_CLOSE` cannot miss after `_MONTH_OF` hit | |
| S6 | `_ESTIMATE` sum: this turn | drop turn filter | DT1 | | 0.011 / 0.009 |
| S7 | `_ESTIMATE` sum: this tenant | drop tenant filter | DT1 | other tenant 1 | row 0.011 / no row |
| S8 | `_ESTIMATE` `coalesce(sum,0)` | drop | FA | no rows, missing None | row 0.015 / no row |
| S9 | at most `amount - sum` | `missing` alone, or `amount` | UM cap | row 0.005, bound about 0.05 | 0.010 / 0.05 or 0.015 |
| S10 | at most the bound | pass None | UM case 1 | | row = bound / 0.015 |
| S11 | the bound is used | pass 0 | UM case 1 | | 1 row / 0 rows |
| S12 | failed append: whole rest (NULL) | 0 | FA | failing ledger | 0.015 / no row |
| S13 | only above 0 | `>= 0` or no WHERE | ST | missing 0 | no estimated row / a 0 row |
| S14 | estimated row: openai, `estimated`, 0/0, tenant, turn, month, flag true | change one | DT1 (assert every column) | A | as listed / differs |
| S15 | estimated row id is random | constant | UM | two estimates | both settle / PK error |
| S16 | random id rather than the export's uuid5 | | NOT TESTABLE | SQL has no uuid5 here; any other unique id has no money effect | |
| S17 | `_SETTLE` releases the amount | drop `- amount` | ST | | 0.004 / 0.024 |
| S18 | `_SETTLE` keeps other spend | `used_usd = (sum)` | UM cap (ST is green) | used c before | c+0.015 / 0.015 |
| S19 | `_SETTLE` ceils the turn sum (defect 1) | no ceil | SR (CHANGED) | two 0.0000002 | 0.000001 / 0.000000 |
| S20 | ceil per turn, not per row | per-row ceil | SR (CHANGED) | same | 0.000001 / 0.000002 |
| S21 | `_SETTLE` `coalesce` | drop | UZ | no rows | used 0 / NOT NULL error |
| S22 | sum: this turn / this tenant | drop one | ST | X 0.001; other 1 | 0.004 / 0.005 or 1.004 |
| S23 | `_SETTLE` one month | drop `month=` | ST | | this 0.015 / -0.001 |
| S24 | rows above the amount count in full | cap the sum at the amount | FA part 2 | amount 0.015, row 0.030 | +0.030, no estimate / +0.015 |
| S25 | no month filter on the turn sum | add one | NOT TESTABLE | a turn's rows carry its reservation's month (reserve binds it) | |
| S26 | `missing_usd` read before the SUM | after | NOT TESTABLE | it is a bind parameter of that statement | |
| S27 | drain before reading `missing_usd` | skip drain | PW | gate opens at 0.5 s | 1 real row / estimate plus real |
| S28 | drain limit 1.0 s; no connection held in drain | other value | NOT TESTABLE | a shorter wait only over-counts | |
| S29 | one transaction, estimate not via `Ledger.append` | split it | SC | `_SETTLE` = `SELECT 1/0` | reservation there, no estimate / gone or estimate |
| S30 | `forget` not on failure or cancel | in `finally` | SC | final settle | estimate 0.015 / none |
| S-forget2 | `forget` only after COMMIT | last line inside the tx | SC (CHANGED) | COMMIT fails by a deferred trigger | final estimate 0.015 / none |
| S31 | `forget` after a good settle, or when nothing closed | never | NOT TESTABLE | memory only; a second settle finds no reservation | |

## Transport

| id | rule | smallest break | test | data | assert: right / broken |
|---|---|---|---|---|---|
| X-file | filed before `send` | file after the reply | C | cancel before headers | bound / 0 |
| X-noawait | no await between filing and send | add one | NOT TESTABLE | could only count an unsent call (over) | |
| X-turn | turn from the argument, else the contextvar | contextvar only | K (CHANGED), PW | one call with `turn_id=` and nothing bound | bound / 0 |
| X-noturn | no or bad turn: no entry, call goes on | raise | BI | bad `turn_id` | reply returned / raises |
| X-413 | local 413 files nothing | file before the size check | Z | big body | 0 / bound |
| X-connect | ConnectError, ConnectTimeout, PoolTimeout cost 0 | drop one | Z | each | 0 / bound |
| X-wide | only those three | `TransportError` | K | ReadTimeout | bound / 0 |
| X-4xx | below 500 and not 2xx costs 0 | drop rule | Z | 401, 404, 413, 429 | 0 / bound |
| X-3xx | "not 2xx", so 3xx too | `400 <= s < 500` | Z (CHANGED) | add a 302 | 0 / bound |
| X-500 | the edge is `< 500` | `<= 500` | K | bare 500 | bound / 0 |
| X-2xx | 2xx stays until commit | remove all `< 500` | DR, O | gated ledger / open stream | bound / 0 |
| X-kong | `>= 500` with `x-kong-response-latency` costs 0 | `> 500`, or drop | Z | 500, 503 | 0 / bound |
| X-kong2 | that rule only at `>= 500` | drop status test | NOT TESTABLE | a 2xx Kong made itself was not billed | |
| X-alb | 502/503/504 from `awselb/` costs 0 | drop a status | Z | each | 0 / bound |
| X-alb2 | only the ALB | drop header test | K | Kong-proxied 502 | bound / 0 |
| X-alb500 | only 502/503/504 | any `>= 500` from ALB | K (CHANGED) | 500 with `server: awselb/2.0` | bound / 0 |
| X-cancel | cancel keeps the entry | remove on `BaseException` | C | | bound / 0 |
| X-commit | commit removes the entry | never remove | CR | 2xx | 0 / bound |
| X-own | commit removes only its own call | pop the whole turn | K (CHANGED) | ReadTimeout, then a 200, same turn | b1 / 0 |
| X-sum | `missing_usd` sums all calls, one key per call | last, max, or key by turn | K (CHANGED) | two ReadTimeouts, one turn | b1+b2 / b |
| X-fail | failed or timed-out append: None | remove or keep the bound | CR, CAP | failing ledger | None / 0 or bound |
| X-mixed | None if any entry is None | skip the Nones | CR (CHANGED) | one failed append plus one ReadTimeout | None / b |
| X-noentry | no entry: `Decimal(0)` | None | Z | | 0 / None |
| X-forget | `forget` pops one turn | clear all | CR | two turns | second stays / 0 |
| X-recreate | a late failure does not re-create | set without check | CR | fail after forget | 0 / None |
| X-drain1 | drain waits for that turn's writes | pick none | DR, PW | | 0 after gate / bound |
| X-drain2 | drain does not cancel | `wait_for` or `gather` | DR | short limit, then gate | 0 / bound |
| X-drain3 | no writes: return | `asyncio.wait` of empty | UZ | | settles / ValueError |
| X-shut | shutdown drains | remove | lifespan test | gate opens 0.2 s after exit starts | row present at exit / absent |
| X-cap | at most `DB_POOL_SIZE` writes in `append` | no semaphore | CAP | pool+3 writes | max == pool / pool+3 |
| X-cap2 | the wait is inside the 5 s limit | semaphore outside | CAP | small limit | waiters None / never fail |
| X-bad | each id parsed alone; bad one NULL (month: current) | one `try`, row lost | BI (CHANGED) | 3 cases: bad tenant, turn, month | row with other two kept / no row or all NULL |
| X-bytes | n = body bytes | bytes / 3 | K, `bound()`, retry top_up | | bytes / a third |
| X-write | all input at cache-write price | plain input price | K, UM | luna, formula `cost_usd(.., n, 0, n, out)` | equal / lower |
| X-out | output = `max_completion_tokens`, else answer max | ignore it; default 0 | K | 100; and null | 100 and 1200 / 1200 or 0 |
| X-emb | embeddings default output 0 | 1200 | NOT TESTABLE | embed output has no price (P3 formula) | |

## Export

| id | rule | smallest break | test | data | assert: right / broken |
|---|---|---|---|---|---|
| E-clock | key and filter from one `this_month()` call | `date.today()`, or two calls | T9 (CHANGED) | two-value fake clock as in FT; eval rows in 2031-01 and 02; export, no `--key` | `ledger/2031-01.jsonl` with the Jan row / other key or rows |
| E-month | ledger rows of the month, by `month` | no filter, or by `ts` | T1 | last-month rows have `ts`=now | ids = this month's + 3 / more |
| E-null | NULL-tenant rows read, month filtered | not read | T1 | | present / missing |
| E-ten | ledger read filters tenant | drop | T4 | TA 0.015, row 0.004; wrapper adds 0.002 and deletes reservation | total 0.015 / 0.017 |
| E-rr | REPEATABLE READ per tenant | READ COMMITTED | T4 | same | 0.015 / 0.004 or 0.006 |
| E-ro | READ ONLY; NULL rows once; sort order | | NOT TESTABLE | no effect on sums (merge is by id) | |
| E-rmon | reservations of this month only | drop | T1 | A's last-month reservation | 3 synthetic rows / 4 |
| E-ssum | synthetic sum: tenant | drop | T1 | B row with TA | TA cost 0.0109996 / 0.0099996 |
| E-sturn | synthetic sum: turn | tenant total | T1 (assert cost) | A other row 4E-7 | 0.0109996 / 0.0109992 |
| E-scost | cost is the exact difference | `money()` it | T1 (CHANGED) | row 0.0040004 | "0.0109996", target A 0.015001 / "0.011", 0.015002 |
| E-scol | `id`=uuid5(OID, turn), `ts`=`created_at`, tenant, turn, month, estimated true, openai, estimated, 0, 0, request_id null | change one | T1 (CHANGED: assert the whole row) | TA | equal / differs; `ts`=now also breaks byte equality |
| E-pos | synthetic row only when `amount - sum > 0` | `>= 0` | T5 (CHANGED) | open turn, rows = amount 0.015; another with 0.020 | no row / a "0" row |
| E-all | DISTINCT tenants over all months | month filter | T1 | B's only row is last month's | TB row / missing |
| E-eval | EVAL always visited | drop | T1 | eval has no ledger row | TE row / missing |
| E-pub | PUBLIC always visited (defect 2) | drop | T5 (CHANGED) | public open 0.015, no ledger row ever, not in old object | row / missing |
| E-oldt | tenants of old reservation rows | drop | T5 | tenant C open 0.030, no ledger row, old row 0.015 | "0.03" / "0.015" |
| E-4a | settled here: drop old synthetic | keep | T5 | old synthetic 0.015, real row 0.004 | absent / present |
| E-4b | unknown here: keep | drop all old synthetic | T5 | | present / absent |
| E-4c | open here with nothing left: drop old | drop only when replaced | T5 | the E-pos turns plus old rows 0.015 | absent / present |
| E-keep | old real row the DB lacks stays (defect 4) | keep only synthetic old rows | T5 (CHANGED) | old row 0.5, unknown id | present / lost |
| E-omon | old rows of other months stay | filter old by month | T5 (CHANGED) | old last-month row 0.25, unknown id | present / lost |
| E-win | equal id: database wins | old wins | T5 (CHANGED) | same id: DB 0.004, old 0.5 | "0.004" / "0.5" |
| E-another | `known`: ledger row with another id | any id | NOT TESTABLE | the row is that id itself: merge (DB wins) and `ON CONFLICT` give the same rows | |
| E-knownres | `known` reservation half, in export | drop | NOT TESTABLE | an open turn's old row is overwritten, or the turn has ledger rows; import half is I-known1 | |
| E-first | object read before the database | after | T6 | writer inside `_open_reservations` | exit 1 / 0 |
| E-none | create with `IfNoneMatch="*"` | no condition | T6 create | | writer's bytes stay / overwritten |
| E-match | replace with `IfMatch` | no condition | T6 replace | writer's bytes differ | same |
| E-badold | unparsable old object: exit 1, no write | treat as empty | T6 (CHANGED) | object `b"x\n"` | exit 1, bytes same / exit 0, replaced |
| E-geterr | other get errors exit 1 | treat as missing | NOT TESTABLE | `IfNoneMatch="*"` still refuses to overwrite | |

## Import and _RECOMPUTE

| id | rule | smallest break | test | data | assert: right / broken |
|---|---|---|---|---|---|
| I-miss | missing object: exit 0 | exit 1 | T9 | | 0 / 1 |
| I-bucket | any other S3 error: exit 1 | all errors = missing | T9 (CHANGED) | missing bucket | 1 / 0 |
| I-bad | whole file checked first: keys, cost sign and form, month day 1, repeated id, blank line | drop a check | T3 | each bad line after a good one | exit 1, 0 rows / rows |
| I-total | file sum <= 999999.999999 | drop | T3 (CHANGED) | two rows "999999" | exit 1, 0 rows / rows committed, recompute overflows |
| I-atomic | one tx for all inserts | commit per tenant | T7 | unknown tenant last | 0 rows / some |
| I-tenant | tenant must exist | skip check | T7 | | exit 1, 0 rows / rows (ledger has no FK) |
| I-null | NULL tenant: no check, no recompute | check it | T1 | | exit 0 / 1 |
| I-order | all synthetic rows first | others first | T1 | | A 0.015001 / 0.004002 |
| I-known1 | `known`: reservation half (defect 3) | ledger half only | T2 (CHANGED) | T0, no row; then real row 0.004, settle | no synthetic id; B 0.004 / 0.019 |
| I-known2 | `known`: ledger half | reservation half only | T2 | A settled, import again | 0.004 / 0.015 |
| I-only | only synthetic rows are skipped | skip every row of a known turn | T2 (CHANGED) | file plus one new real row 0.001 of A's turn | 0.005 / 0.004 |
| I-conf | `ON CONFLICT (id) DO NOTHING` | none | T1 | second import | exit 0 / 1 |
| I-cols | `ts`, `month`, `estimated`, every other column written | omit one | T1 (CHANGED: `request_id` row; export to a new key on both sides), T9 | | equal bytes / differ |
| I-commit | inserts commit before recompute | recompute inside the insert tx | T1 (not the patched T2 case: nothing new is inserted there) | empty target | totals / 0 |
| I-all | recompute every (tenant, month) of the file | only newly inserted | T1 | used set to 0, import again | restored / 0 |
| I-own | one tx per (tenant, month) | one for all | NOT TESTABLE | a deadlock aborts and a rerun heals; no stored money changes | |
| M-ensure | `_ENSURE_MONTH` before recompute | drop | T1 | empty target | totals / no row |
| M-ten | ledger part filters tenant | drop `l.tenant_id` | T1 | | B 0.015 / includes others |
| M-mon | ledger part filters month | drop `l.month` | T9 | | M1 0.011001 / 0.013002 |
| M-open | open turn's rows excluded | drop `NOT EXISTS` | T2 | A | 0.015 / 0.019 |
| M-corr | excluded per turn only | drop `r.turn_id = l.turn_id` | T9 | | 0.011001 / 0.010 |
| M-nullturn | NULL-turn rows count with a reservation open | `NOT IN` | T9 | | 0.011001 / 0.011 |
| M-group | group `coalesce(turn_id, id)` | `turn_id` | SR | | 0.000003 / 0.000002 |
| M-ceil | ceil per group | none; per row; on the total | SR | | 0.000003 / 0.000001; 0.000004; 0.000002 |
| M-co1 | ledger part `coalesce` | drop | T2 | B has no counted row | B 0.015 / NOT NULL error |
| M-co2 | reservation part `coalesce` | drop | SR | no reservation | 0.000003 / error |
| M-res | open amounts added | drop term | T2 | | 0.015 / NULL or 0 |
| M-rmon | reservations of the month | drop `month` | T9 | | 0.011001 / 0.031001 |
| M-upd | update one month | drop outer `month` | T9 | | M1 0.011001, M2 0.022001 / both equal |
| M-rls | `r.tenant_id`, reservation and outer tenant filters | drop | NOT TESTABLE | RLS | |

## mtd

| id | rule | smallest break | test | data | assert: right / broken |
|---|---|---|---|---|---|
| P1 | all months | this month only | T8 | 11 last + 10 this | 3 / 0 |
| P2 | `>=` | `>` | T8 | 20 | 3 / 0 |
| P3 | configured limit, default 20 | hard 20; other default | T8 | 21 with 22; 19.99, 20 | 0; 0, 3 / 3; differs |
| P4 | missing or empty object: 0 | error | T8 | | 0 / 1 |
| P5 | other errors: 1, never 0 or 3 | catch all as missing | T8 | bucket, deny, bad line | 1 / 0 |
| P6 | no database or Kong env | build `Settings()` | T8 | env removed | 0 or 3 / 1 |
| P7 | default key of this UTC month | own clock | T8 (CHANGED) | fake clock 2031-01-31 23:30 UTC, object at `ledger/2031-01.jsonl` = 21 | 3 / 0 |
| P8 | limit > 0 | allow 0 | test_settings | 0 | rejected / accepted |

## D20

| id | rule | smallest break | test | data | assert: right / broken |
|---|---|---|---|---|---|
| D1 | answer: full worst case | difference only | A20 | worst > 0.1 | `top_ups == [W]` / `[W-0.015]` |
| D2 | top up before the call, from the sent body | after, or other body | A20 | held read in the handler | worst <= held-0.015 / not |
| D3 | refused answer: no call | ignore False | A20 refused | | 0 requests / 1 |
| D4 | W: bytes, cache-write price, plus output | bytes/3, input price, no output | A20 | test computes its own cost | holds / W too small |
| D5 | `ensure_ascii=False` | True | NOT TESTABLE | only over-holds | |
| D6 | rerank excess includes 3 embeds | no embeds, or 1 | R20 | need about 0.024734 | held = need / 0.018831 or 0.020798 |
| D7 | only the excess over 0.015 | no subtraction | R20 (CHANGED) | same | `held == need` / need+0.015 (`>=` stays green) |
| D8 | top up only if > 0 (a negative one shrinks the reservation) | no guard | A20 | plain 16 KB, excess about -0.0075 | `[W]` / negative entry first |
| D9 | `> 0` against `>= 0` | | NOT TESTABLE | adds 0 | |
| D10 | before the rerank and embed bill | after | R20 | | held = need / 0.015 |
| D11 | refused excess: no rerank | ignore False | R20 refused | | no `/aux` / one |
| D12 | retry tops up W; refused: no retry | bytes/3; ignore False | `test_retry_top_up` | | amount by bytes, one call / less, two |

## Evidence

- Statements and order: `research/budget-sql-races.md`, "SQL (paste)" and "Transaction order".
- Algorithms: `research/ledger-export.md`, "Algorithms", "Case table", "Validation of one line", with the overrides of `history/attempt-3/research.md`.
- Outcome rule: `research/ledger-gaps.md`, "The rule"; today's code `backend/src/llm_gateway/transport.py:136-295` (worktree).
- D20 sizes: `research/reservation-size.md`, "Numbers" and "Edit points".
- Defects 1-4: `plan-check.md`, "Defects".

## For the plan

Every CHANGED row, as an edit to `plan.md`. Write the "Test data" values above into the steps.

| step / test | new data and assert | rows |
|---|---|---|
| 5 FT | last month `used_usd` 1 with limit 100 (must have room); assert the three contextvars | R11, R24 |
| 5 DT part 1 | ages `interval '5 minutes 1 second'` (A) and `'4 minutes 30 seconds'` (B); assert every column of the estimated row | R-age, C2, S14 |
| 5 SR | settle: two rows 0.0000002, used 0.000001. Recompute stays 0.000003: ceil(0.0000004)=0.000001 for the turn plus 0.000001 for each NULL row | S19, S20 |
| 5 SC | keep `SELECT 1/0`; then, patch undone, admin creates a `CONSTRAINT TRIGGER ... AFTER DELETE ON budget_reservation DEFERRABLE INITIALLY DEFERRED` that raises; `settle` raises, reservation there; drop it; final `settle` gives the 0.015 estimate | S-forget2 |
| 4 Z | add 302: 0 | X-3xx |
| 4 K | one case with `turn_id=` argument and nothing bound; 500 with `server: awselb/2.0` stays; two ReadTimeouts on one turn give b1+b2; then a 200 on that turn leaves b1+b2 | X-turn, X-alb500, X-sum, X-own |
| 4 CR | failed append plus a ReadTimeout on one turn: None | X-mixed |
| 4 BI | three cases, one bad field each; the other two are kept | X-bad |
| 6 R20 | `held == need`, not `>=` | D7 |
| 7 T1 | data above; assert the whole TA synthetic row, `cost_usd` "0.0109996"; targets A 0.015001, B 0.015, public 0.003, eval 0.015; the second exports go to a fresh key | E-scost, E-scol, E-sturn, I-cols |
| 7 T2 | tenant B turn T0 with no ledger row: export, import same DB, no row with its uuid5 id; add real row 0.004, settle, B = 0.004. After A's last step, import the file plus one new real row 0.001: A = 0.005 | I-known1, I-only |
| 7 T3 | add a file of two "999999" rows: exit 1, 0 rows | I-total |
| 7 T5 | add: public open 0.015 with no ledger row or old row (must appear); old rows with unknown ids, this month 0.5 and last month 0.25 (stay); one id in DB at 0.004 and old at 0.5 ("0.004"); 4c uses rows = 0.015 exactly, plus one with 0.020 | E-pub, E-keep, E-omon, E-win, E-pos |
| 7 T6 | old object `b"x\n"`: exit 1, bytes unchanged | E-badold |
| 7 T8 | default-key call under the fake clock with the object at `ledger/2031-01.jsonl` | P7 |
| 7 T9 | data above (M1 0.011001, M2 0.022001); import from a missing bucket: 1; export with no `--key` under the two-value fake clock | M-*, I-bucket, E-clock |
| "Money rules" table | replace it with a pointer to this file; its "no test can go red" sentence is covered by the NOT TESTABLE rows | all |

Traps: T9's `used_usd` values differ per month on purpose. T5 must not use `public` elsewhere. A20 must keep a plain (no control characters) question, or D8 loses its proof.

## Decisions

- Test data changes only; no new test, count or production rule.
- Equal-id rule tested with a real row, because known synthetic rows are dropped before the merge.

## Unverified

- Nothing ran. All values are hand arithmetic.
- R11 and U10 rely on Postgres returning the older row first (seq scan or the primary key order).
- Prices are those quoted in `reservation-size.md`; `prices.py` was not opened. X-write and D4 need cache-write above plain input for the model used; X-emb needs a zero embed output price.
- That `public` sorts after `UUID(int=1)` (T4) is taken from plan-check.md.
- D6 to D8 numbers are P3's measurements; the fake pipeline's bodies may differ by some bytes, the signs do not.
