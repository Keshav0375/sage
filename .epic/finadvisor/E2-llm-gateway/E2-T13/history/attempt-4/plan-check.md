# E2-T13 plan check, attempt 3

```
verdict: FAIL plan-missing-criterion
```

Both gaps of attempt 2 are closed. Four money rules are still untested; one of them was tested in
attempt 2 and was weakened in attempt 3.

`P` = E2-T13/plan.md, `R` = E2-T13/research.md, `S` = research/budget-sql-races.md,
`X` = research/ledger-export.md, `B` = `context/.runtime/sde/worktrees/E2-T13/backend` (HEAD e477289, clean).

## Checks

| check | result | evidence |
|---|---|---|
| every criterion has a test | ok | P:11-22 against the ticket's 12 boxes |
| each money rule has a test that goes red | FAIL | defects 1-4 |
| no `after merge` dodge | ok | none marked |
| paths and symbols | ok, partly carried | B HEAD unchanged since attempts 1 and 2; prices.py, meter.py `cost_usd`, rls.py:23-24 opened now |
| callers | ok | `grep -rln AlwaysAllowBudget`: budget.py, main.py and the 10 test files of P:219; `_top_up` only gateway.py:94,102 |
| change-together table, config, docs | ok, carried | diff: those lines unchanged |
| arch match | ok | 09 9.5 and ADR-062 read; departures are R decisions 1-3, 6, 12 |
| stale providers, scope | ok | none added |
| additions of attempt 3 | ok | `this_month()` once (P:142,145; S "computed once"; X export step 1); forget only after commit (P:148; R table "after the commit"); sorted tenants and set (P:195; X step 3 and "all months") |
| nothing lost against attempt 2 (diff) | FAIL | P:169, defect 1; every other changed line adds asserts |
| tests run | not checked | no code exists yet; defect 1 arithmetic run with `python3` Decimal |

## The two gaps of attempt 2

| gap | state | plan line | can the test fail |
|---|---|---|---|
| 1 no settle or dead close of a last-month reservation | closed | P:161 (dead), P:163 (settle) | yes: `_close` on today's month puts the estimate or the charge in the wrong month |
| 2 roundtrip open turn had no ledger row | closed | P:200 | yes: other rows first makes A's turn known, the reservation row is skipped, target is below source |

## Rule table (P:40-64)

| table line | rule | judged |
|---|---|---|
| 42 | month: UTC, once, bound | red (P:158) |
| 43 | month: settle, dead turn | red (P:161, P:163) |
| 44 | month: top_up | red (P:160: limit check and `_free` under a held row) |
| 45 | month: export filters | red (P:200, exact id set) |
| 46 | month: recompute; mtd all months | red (P:208, P:207) |
| 47 | tenant: ledger SUM | red (other tenant's row, P:161, P:163) |
| 48 | tenant: export SUM, recompute, ledger read | red (P:200, P:203; `UUID(int=1)` sorts before public) |
| 49 | tenant: visit set | red for all months, eval, old object; NOT for public (defect 2) |
| 50 | turn filters, per-turn transport | red (P:163, P:160, P:129, P:134) |
| 51 | age 5 min | red (6 min and 4 min) |
| 52 | turn lock first | red (second lock wait never appears) |
| 53 | month row before reservation row | red (`_free`) |
| 54 | row lock before check | red (P:159, P:160, P:201) |
| 55 | dead turns first, one tx each | red (P:162) |
| 56 | one settle tx, forget after commit | red (P:171) |
| 57 | drain before settle | red (second ledger row) |
| 58 | import order, commit before recompute | red (P:200) |
| 59 | export object first, one snapshot | red (P:205, P:203) |
| 60 | import all or nothing | red (P:202, P:206) |
| 61 | rounding | `money()` red; recompute ceil red; settle ceil NOT (defect 1) |
| 62 | `<=`, own limit, minimum | red |
| 63 | estimate min of both | red (P:167, both cases) |
| 64 | mtd `>=`, value, default key | red |

## Defects

1. `_SETTLE` without its `ceil` passes every planned test by design. P:169 now uses two rows of
   0.0000004: their sum 0.0000008 is stored in `numeric(12,6)` as 0.000001 with or without `ceil`
   (run: no ceil 0.000001, ceil 0.000001). "red with a per-row ceil" is true, "no ceil" is not.
   Attempt 2 (one row 0.0000004) was red. The `money(bound)` assert at P:167 catches it only for
   some body lengths. A settle would then charge 0 for a turn under 0.0000005 (R decision 5).
2. Public dropped from the export visit set stays green. X T1 gives `public` ledger rows, so it is
   found by the DISTINCT query; only `eval` has an open reservation with no ledger row (P:200).
   A public first turn still open would not be exported. P:49 claims this is covered.
3. The reservation half of `known(T)` (X "Terms": reservation row, or ledger row with another id) is
   untested. P:201 opens the turn with partial ledger rows, so the ledger half alone passes. For an
   open turn with no ledger row, a same-database import would insert the reservation row and the
   later settle would count the turn twice (ticket: "an import while a turn is open does not count
   it twice").
4. "Merge by `id`" for ordinary rows is untested. P:204 keeps only old reservation rows that the
   database lacks (cases 4b and 4c). An export that drops an old real row which this database does
   not hold stays green, and `mtd` then reports less than was spent across environments.

## Fix

1. P:169: `_SETTLE` must be tested with a per-turn sum that half-up rounds down, e.g. one row of
   0.0000004, or two rows of 0.0000002: settle gives 0.000001 (no ceil gives 0, per-row ceil
   gives 0.000002). Adjust the `recompute` expected value to match.
2. P:200 (or P:204): an open reservation of `public` when `public` has no ledger row in any month and
   no row in the old object must appear in the file.
3. P:201: also an open turn with NO ledger row: export, import into the same database, no ledger row
   with the reservation-row id; then a real row and settle give `used_usd` = that row.
4. P:204: the old object also holds a real (not reservation) row whose id this database lacks; it
   must be in the new file unchanged. Add defects 2-4 to the rule table.
