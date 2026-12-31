# E2-T13 plan check, attempt 1

```
verdict: FAIL plan-missing-criterion
```

The edits, the SQL and the statement orders are right. The tests are not: four money rules can be broken
with every planned test still green. All four need only extra asserts or one extra case.

`P` = E2-T13/plan.md, `R` = E2-T13/research.md, `S` = E2-T13/research/budget-sql-races.md,
`B` = `context/.runtime/sde/worktrees/E2-T13/backend` (HEAD e477289, clean).

## Checks

| check | result | evidence |
|---|---|---|
| every criterion has a test | ok, but see the next table | P "Criteria" 1-12 against the ticket's 12 boxes |
| each test can fail when its rule is broken | FAIL | defects 1-4 under "Fix" |
| no `after merge` dodge | ok | no criterion is marked so |
| paths and symbols exist or are new | ok | opened or grepped: budget.py, transport.py, meter.py, gateway.py, pipeline.py, rerank.py, embeddings.py:80-87, config.py:75-183,273, main.py:90-132, db/rls.py:30,49, test_rls_roles.py:61, test_v3_schema.py:33,248,332,557, rls_support.py:94-152, test_leak_matrix.py:208, test_retry_top_up.py:59, test_transport_ledger.py:109, chat_pipeline/support.py:375, test_steps.py:121,150, test_budget_calls.py:57, test_turn_limits.py:196, test_lifespan.py, test_service_gate.py:40, test_chat.py:157,199,214, head pins, docs/testing.md:63, repo-layout.md:21, .env.example:129, compose:45. New: 0010, ledger_export.py, test_budget.py, test_ledger_export.py. research/probe/0010 exists |
| callers (own grep) | ok | `AlwaysAllowBudget`: 10 test files plus main.py, budget.py, equals P; `reserve`/`settle`/`top_up`: pipeline.py:370,453, gateway.py:114; `_writes`: support.py:251, test_transport_ledger.py:260,266 (a dict keeps them) |
| other chat posts under budget 0 | ok | test_rate_limit.py:83 posts as world.b, which has no egress ack: refused before reserve |
| change-together table | ok | config, compose, env, test_settings, ADDED_INTEGRATION 16+9 (names counted), migration, RLS lists, leak matrix, v3 schema |
| arch match | ok | 09 9.5 (reserve, settle, dead turn, import, export), 05 5.3/5.4, 12.2, ADR-062. Departures are R decisions 1-13, in decision.md |
| stale providers, scope, module borders | ok | none added; llm_ledger_turn_idx is measured in S; test_import_rules allows chat_pipeline -> llm_gateway/retrieval |
| prove-it commands | ok | Makefile:21,41,59 (PYTEST), check_compose.sh, check_image.sh, check_no_litellm.sh, coverage_gate.sh |
| tests run | not checked | no code exists yet |

## Statement order, plan against research.md

| path | plan step 5.1 / 7 | research.md and S "Transaction order" | result |
|---|---|---|---|
| reserve step 0 | tx `_SCOPE`,`_DEAD_TURNS`; one close tx per turn | same | equal |
| reserve 1-3 | `_SCOPE`,`_LOCK_TURN`,`_ENSURE_MONTH`,`_LOCK_MONTH`,`_INSERT_RESERVATION`,`_CHARGE` | same | equal |
| top_up | `_SCOPE`,`_MONTH_OF`,`_LOCK_MONTH`,`_TOP_UP`,`_CHARGE` | same | equal |
| settle | drain 1 s; `_SCOPE`,`_LOCK_TURN`,`_MONTH_OF`,`_LOCK_MONTH`,`_CLOSE`, missing_usd, `_ESTIMATE`,`_SETTLE`; forget after commit | same (S adds "`_CLOSE` none: stop", not repeated in P; cannot happen under the turn lock) | equal |
| dead turn | same close with missing = None | same | equal |
| import | one tx all inserts, reservation rows first; then per (tenant, month) `_SCOPE`,`_ENSURE_MONTH`,`_LOCK_MONTH`,`_RECOMPUTE` | same | equal |

## Points (a)-(g), D20, N1-N4

| point | edit | test | can it fail |
|---|---|---|---|
| (a) drain, late row | 4 `drain`, 5.1 settle, 5.2 shutdown | T::test_drain_waits..., test_shutdown_drains_ledger_writes | transport and shutdown yes; settle's own drain NO (defect 1) |
| (b) outcomes | 4 `_send` zero list | four T tests | yes |
| (c) bad ids | 4 `_append` | T::test_bad_id... | yes |
| (d) cap | 4 `_slots` | T::test_ledger_writes_are_capped | yes |
| (e) rounding | 5.1 `money`, SQL ceil | B::test_small_cost_rounds_up | yes |
| (f) closed turn | 5.1 turn lock | B::test_reserve_against_settle | yes |
| (g) cancel | 5.1 one tx | B::test_settle_cancelled | yes for the transaction; no unanswered call is filed, so "entries stay after rollback" is not shown (dead turn covers it) |
| D20 answer | 3, 6 | test_no_answer_call_above_reservation, test_steps row | yes |
| D20 rerank | 3, 6 | test_rerank_excess... | only sign and refusal (defect 3) |
| N1 | 4 `_bound_tokens` | T billable case | yes |
| N2 | 6 `top_ups` list | test_budget_calls.py:57 | yes |
| N3 | 7 | E::test_import_with_open_turn | yes |
| N4 | 5.6 | B::test_reserve_db_error | yes |

## Per criterion

| # | test | fails when the rule is broken |
|---|---|---|
| 1 | B::test_first_turn_of_new_month | yes |
| 2 | B::test_parallel_reserves, test_top_up | yes (no lock gives more than 3) |
| 3 | B::test_dead_turn | yes for the estimate; NO for the 5 min boundary (defect 2) |
| 4 | B::test_settle_twice, test_settle_failed_append | yes; the pending-write case is absent (defect 1) |
| 5 | B::test_chat_over_budget | yes |
| 6 | B::test_budget_grants_and_rls | yes |
| 7 | E::test_roundtrip..., test_import_with_open_turn, test_bad_line | yes |
| 8 | E::test_mtd_exit_codes, B::test_no_global_stop | yes |
| 9 | B::test_unreached_and_429_cost_zero | yes |
| 10 | B::test_default_budget_zero | yes |
| 11 | B::test_reserve_db_error | yes |
| 12 | B::test_settle_usage_missing | row count yes, row amount NO (defect 4) |

## Fix

1. Double count: no test fails if `TenantBudget.settle` skips `transport.drain` (the T test calls `drain` itself; every B ledger writes at once). Settle would add an estimate and the late row would then land too. Add a B case: real TenantBudget, gated ledger, settle while the write is pending, open the gate within `SETTLE_DRAIN_S`: exactly one ledger row, no `estimated` row, `used_usd` = its cost.
2. Unreserved spend: no test fails if `_DEAD_TURNS` loses `created_at < now() - interval '5 minutes'` (test_dead_turn ages its only reservation; the parallel test counts returns and `used_usd`, which a dead close leaves unchanged). A running turn would be closed, its top_up refused and its later rows kept out of `used_usd`. test_dead_turn (or first_turn) must reserve a second turn under 5 min and assert the first reservation row is still there and no `estimated` row exists.
3. Unreserved paid call: test_rerank_excess_is_topped_up_or_skipped asserts only `top_ups[0] > 0`, so an excess that omits the 3 embeds or is otherwise too small passes. It must assert, against the sent rerank body, `max(amounts[0], RESERVE_MIN_USD) + top_ups[0] >= worst_case_usd(sent rerank body) + embed_max_attempts * worst_case_usd(embed body)`.
4. Wrong total: test_settle_usage_missing asserts that one `estimated` row exists, not its cost, so `settle` passing `missing=None` (or ignoring `missing_usd`) passes and every cancelled embed on a cache hit is charged the whole rest (decision 2). Assert the row's `cost_usd` equals the bound of the sent rerank body (computed from its bytes) and is below the reserved amount, and `used_usd` equals it (rounded up).

## Note (not a reason to fail)

Step 7 says import requires the `tenants` row per tenant and recomputes per (tenant, month): the editor must skip both for `tenant_id` null (ledger-export.md cases 10a and 9). T1 holds such rows, so it would turn red.
