# E2-T13 plan check, attempt 2

```
verdict: FAIL plan-missing-criterion
```

The four gaps of attempt 1 are closed and nothing of attempt 1 was lost. Two money rules are still
untested: the month of a settle or dead turn, and the import order into an empty database.

`P` = E2-T13/plan.md, `R` = E2-T13/research.md, `S` = E2-T13/research/budget-sql-races.md,
`X` = E2-T13/research/ledger-export.md, `B` = `context/.runtime/sde/worktrees/E2-T13/backend` (HEAD e477289, clean).

## Checks

| check | result | evidence |
|---|---|---|
| every criterion has a test | ok | P:11-22 against the ticket's 12 boxes |
| each test can fail when its rule is broken | FAIL | defects 1 and 2 under "Fix" |
| no `after merge` dodge | ok | no criterion is marked so |
| paths and symbols | ok | opened now: budget.py, transport.py:100-300, gateway.py:60-135, pipeline.py:360-700, rerank.py:100-175, embeddings.py:120-200, meter.py, prices.py, chat_pipeline/support.py:246-295,375-393. Other paths: attempt 1 and research-check, same HEAD, plan lines for them unchanged (diff) |
| callers | ok, carried | same HEAD and the same lists in P:174-179; attempt 1 grepped them. Not re-grepped |
| change-together table, config, docs | ok, carried | P lines unchanged except ADDED_INTEGRATION 16 -> 17 (17 B names and 9 E names counted) |
| arch match | ok | 09 9.5, 05 5.3/5.4, ADR-062 read; departures are R decisions, in decision.md:115-121 |
| stale providers, scope | ok | none added |
| tests run | not checked | no code exists yet |

## The four gaps of attempt 1

| gap | state | plan line | can the new test fail |
|---|---|---|---|
| 1 settle without drain | closed | P:14, P:131 | yes: without drain, `missing_usd` is above 0, an estimate is added, then the gated row lands: two rows |
| 2 dead-turn 5 min age | closed | P:13, P:128 | yes: B at 4 min is closed if the filter goes or the age drops; A at 6 min stays if the age grows past 6 |
| 3 rerank excess size | closed | P:155 | yes: `held >= need` from the sent bytes; dropped embeds, a small excess or a late top_up are red; `_Bound.retrieve` really calls the embedder (support.py:284) |
| 4 estimate amount | closed | P:22, P:133 | yes: `cost_usd == bound < 0.015`; rerank bound is about 0.0006 (prices.py, max 1000 tokens), so `missing=None` gives 0.015 and is red |

## New edits

| edit | result | evidence |
|---|---|---|
| null `tenant_id` rows on import: no `tenants` check, no recompute (P:162) | agrees | X case 10a "no budget row"; ticket "for each (tenant, month) in the file" |
| `_CLOSE` with no row stops (P:118) | agrees | ticket "no row = already settled, stop"; S "Transaction order" `_CLOSE` (none: stop); arch 09 9.5 settle step 1 |

## Diff of the two plans

Changed: P:13, 14, 22, 26, 36, 118, 128, 131 (new), 133, 155, 162, 169. Each answers a gap or the note of
attempt 1, or is the test count. No edit, order or test was removed.

## Per criterion

| # | test | fails when the rule is broken |
|---|---|---|
| 1 | B::test_first_turn_of_new_month | yes |
| 2 | B::test_parallel_reserves, test_top_up | yes |
| 3 | B::test_dead_turn | yes for age and estimate; NO for "the month of that reservation" (defect 1) |
| 4 | test_settle_twice, test_settle_failed_append, test_settle_waits_for_pending_write | yes; month at settle NO (defect 1) |
| 5 | B::test_chat_over_budget | yes |
| 6 | B::test_budget_grants_and_rls | yes |
| 7 | E::test_roundtrip..., test_import_with_open_turn, test_bad_line | NO for the import order into an empty database (defect 2) |
| 8 | E::test_mtd_exit_codes, B::test_no_global_stop | yes |
| 9 | B::test_unreached_and_429_cost_zero | yes |
| 10 | B::test_default_budget_zero | yes |
| 11 | B::test_reserve_db_error | yes |
| 12 | B::test_settle_usage_missing | yes |
| D20 | test_budget_calls two cases, test_steps row | yes |

## Fix

1. Wrong total: no planned test settles or dead-closes a last-month reservation (only test_top_up moves one, P:127, and it never settles). If `_close` takes today's month instead of `_MONTH_OF`, every test stays green, and a turn across the month boundary takes last month's amount off this month's `used_usd`, so the tenant can pass its limit. Arch 09 9.5: "Every ledger row of a turn has the `month` of its reservation"; ticket step 0 "which can be last month". test_dead_turn must move turn A (reservation, ledger row and its charge) to last month and assert: last month's `used_usd` = A's amount, the estimated row has last month, this month's `used_usd` = B's + C's amounts.
2. Lost spend: test_import_with_open_turn imports into the same database, where the reservation makes the turn known, and T1's "an open turn" (X "Tests") need not have a ledger row. So an import that inserts the other rows before the reservation rows passes every test, while a fresh target then skips the reservation row and loses the rest of the reservation (R "Export, import, mtd": "That order matters"). E::test_roundtrip_keeps_tenant_totals must give the open turn at least one ledger row below its amount and assert the target's `used_usd` = the source's (the full amount).

## Notes (not reasons to fail)

- P:128 "`used_usd` = A's ledger sum + ..." is true only for A's sum after the estimate, that is A's amount. Write A's amount, so nobody changes `_SETTLE` to fit a smaller number.
- No planned test asserts that `top_up` returns False on a database error (P:116). One line in test_reserve_db_error, `top_up` on the dead engine is False, would pin it.
