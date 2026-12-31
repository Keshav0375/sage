# E2-T13 execution

## Tests written

sha: 0d7eee1

B = `backend/tests/integration/test_budget.py` (17), E = `backend/tests/integration/test_ledger_export.py` (9), T = `backend/tests/llm_gateway/test_transport_ledger.py`. C1..C12 = criteria of plan.md.

### Commands (each prefixed `python3 -I factory/sde/scripts/worktree.py run E2-T13`)

- unit: `-- sh -c 'cd backend && poetry run pytest -m "not integration" -q'` -> 30 failed, 980 passed
- B and E: `--slot integration -- make test-integration PYTEST="poetry run pytest tests/integration/test_budget.py tests/integration/test_ledger_export.py"` -> 22 failed, 1 passed, 3 errors
- ruff check and `ruff format --check`: clean

### B (failure: missing table, column or module)

| Test | Crit | Seen |
|---|---|---|
| test_first_turn_of_new_month | C1 | UndefinedColumn/Table (`monthly_budget_usd`, `tenant_budget`) |
| test_parallel_reserves, test_top_up | C2 | same |
| test_dead_turn | C3 | ImportError (`TenantBudget`) |
| test_settle_twice, test_settle_failed_append, test_settle_waits_for_pending_write | C4 | UndefinedColumn/Table |
| test_chat_over_budget | C5 | UndefinedTable in `world` |
| test_budget_grants_and_rls | C6 | UndefinedTable in `world` |
| test_unreached_and_429_cost_zero | C9 | UndefinedColumn/Table |
| test_default_budget_zero | C10 | UndefinedColumn/Table |
| test_reserve_db_error | C11 | UndefinedTable in `world` |
| test_settle_usage_missing | C12 | ImportError (`rerank_body`) |
| test_small_cost_rounds_up, test_reserve_against_settle, test_settle_cancelled | points e, f, g | ImportError `recompute` / UndefinedColumn/Table |
| test_no_global_stop | C8 | PASSES today: a guard, the string is nowhere |

With the probe migration 0010 and `rls.py` applied for one run (then removed): all 166 merged integration tests passed; B and E failed on ImportError `TenantBudget` / `ledger_export` / `recompute` / `rerank_body`, test_chat_over_budget on no `degraded` event (the placeholder allows). test_budget_grants_and_rls had a seed clash, fixed, then passed.

### E (C7; mtd is C8)

test_roundtrip_keeps_tenant_totals, test_import_with_open_turn, test_bad_line, test_export_reads_one_snapshot, test_export_merge_old_rows, test_export_conflict, test_import_unknown_tenant, test_mtd_exit_codes, test_import_runner_file: missing `tenant_budget`/column, or ImportError `ledger_export` (with the schema).

### Unit

| Test | Crit / point | Seen |
|---|---|---|
| T::test_unbilled_outcomes_leave_nothing, ::test_billable_outcomes_stay_missing, ::test_cancel_points_stay_missing (3), ::test_open_stream_is_missing, ::test_committed_row_closes_entry | C9, C12, point b | no `missing_usd` |
| T::test_bad_id_writes_row_with_null (3) | point c | no row written for a bad id |
| T::test_ledger_writes_are_capped, ::test_drain_waits_then_leaves_pending | points d, a | no `drain` |
| T bytes pins (test_interrupted_stream_upper_bound, test_post_json_without_usage_is_estimated x9) | decision 6 | row priced at bytes / 3 |
| llm_gateway/test_retry_top_up.py::test_retry_needs_top_up | D20 | amount at bytes / 3 |
| chat_pipeline/test_budget_calls.py::test_no_answer_call_above_reservation, ::test_rerank_excess_is_topped_up_or_skipped | D20 | ImportError `RESERVE_MIN_USD` |
| chat_pipeline/test_steps.py row "answer top_up refused" | D20 | the answer is still called |
| chat_pipeline/test_turn_limits.py::test_shutdown_bound_fits_the_grace_period | point a | no `SHUTDOWN_DRAIN_S` |
| test_lifespan.py::test_lifespan_builds_and_closes_the_clients, ::test_shutdown_drains_ledger_writes | W1, X29 | no `TenantBudget`; 0 rows at exit |
| test_settings.py::test_preflight_ledger_limit | C8 | no `LedgerStoreSettings` |

Pins and lists moved: head 0010 (test_migrations, check_compose.sh, check_image.sh), RLS/grant/schema lists, `AlwaysAllowBudget` into `tests/llm_gateway/support.py`, `FakeBudget`, `allow_egress` budget, `ADDED_INTEGRATION` 17 and 9. Until 0010 exists, 118 merged integration tests also error (the `world` fixture seeds the two new tables).

### Names the tests rely on

`budget.TenantBudget(sessions, transport)` with `_transport`; `budget.recompute(sessions, tenant_id, month)`; `budget._SETTLE`, `budget.datetime`, `budget.SETTLE_DRAIN_S`, `budget.RESERVE_MIN_USD`; `ledger_export.main(argv)`, `ledger_export.recompute` (module name, called positionally), `ledger_export._open_reservations(session, tenant_id, month)` (awaited); `meter.worst_case_usd`; `rerank.rerank_body`; `config.LedgerStoreSettings`; `main.Ledger`, `main.SHUTDOWN_DRAIN_S`.

### Not proven yet

The bodies of B and E have not run past their first missing name: a wrong expected value or helper there shows only once the code exists. Send it back with the ticket or arch line.
