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

## Attempt 1

sha: 1bb3072 (on top of the test commit 0d7eee1; not pushed)

### Edits (plan.md 0 to 8 and "Also touched")

- `migrations/versions/0010_tenant_budgets.py`: copy of `research/probe/0010_tenant_budgets.py`, unchanged. `db/rls.py` policy list.
- `config.py`: `LedgerStoreSettings` base, `PREFLIGHT_LEDGER_MAX_USD=20`; `.env.example`, `docker-compose.yml`.
- `meter.worst_case_usd`, `rerank.rerank_body`, `gateway._top_up` uses the bound.
- `transport.py`: call entries filed before send, zero list, `drain`/`missing_usd`/`forget`, write cap, ids parsed one by one, bytes instead of bytes / 3.
- `budget.py`: `TenantBudget`, the 13 statements of budget-sql-races.md (only `_LOCK_MONTH` wrapped to the line limit), `recompute`, `money`, `this_month`. `main.py`: wiring and `SHUTDOWN_DRAIN_S`.
- `pipeline.py`: D20 top-ups for the answer and for the rerank excess.
- `llm_gateway/ledger_export.py` (new).
- `docs/testing.md` ("Tenant budget": a local tenant gets `monthly_budget_usd` by SQL), `docs/repo-layout.md`.

### Commands (at 1bb3072 unless named; each through `worktree.py run E2-T13`)

- `ruff check .`: "All checks passed!"; `ruff format --check .`: "186 files already formatted"; `mypy src/`: "Success: no issues found in 57 source files"
- `pytest -m "not integration" -q`: 1010 passed, 191 deselected
- `make test-integration` (full): 191 passed, 1010 deselected, 0 skipped
- test_budget.py + test_ledger_export.py: 26 passed (17 + 9), 0 skipped
- at 7b82494 (1bb3072 differs only in the except branch of the export's put):
  - test_parallel_reserves, test_top_up, test_dead_turn, test_reserve_against_settle, test_settle_cancelled: "5 passed, 12 deselected" 5 times in a row
  - coverage gate against origin/master: total 98.57%, changed lines 99% (ledger_export.py 2 lines missing)
  - `check_no_litellm.sh`: exit 0; CI script tests: 72 OK; model_lifecycle, fit_gate --check, check_gate_committed: exit 0; `check_compose.sh`: exit 0
  - `check_image.sh`: exit 1 in its dev-image pytest step (11 failed, 33 errors: no database, `make` or `kong/` in the image). `git archive origin/master` gives the identical failure list, so not from this ticket. The script stops there: its head pin (0010) was NOT run. No workflow calls this script.

### Rules broken on purpose, then restored with `git checkout` (at 7b82494)

| Broken | Test | Red with |
|---|---|---|
| no `ceil` in `_SETTLE` | test_small_cost_rounds_up | `0.000000 == 0.000001` |
| no `drain` in `settle` | test_settle_waits_for_pending_write | two ledger rows for one call (unpack of 1 failed) |
| no `FOR UPDATE` in `_LOCK_MONTH` | test_parallel_reserves | `15 == 3` |
| `forget` inside the transaction (before COMMIT) | test_settle_cancelled | no `estimated` row (expected 1, got 0) |

After the restore: tree clean, test_budget.py 17 passed.

### Tests changed

None.

### Findings fixed (own review)

- The export logged `ledger_export_conflict` for any S3 error on the put; now only for PreconditionFailed, ConditionalRequestConflict and NoSuchKey.

### Decisions

- `drain` matches writes by `str(turn_id)`, the same key as `missing_usd` and `forget`.
- Ledger rows read from the database go into `LedgerRow` with `strict=False`; file lines stay strict.
- A line error names the line and the model field, else the pydantic error type, so a made-up key name is never logged.

## Attempt 2 (review fix: usage-details-unbounded)

sha: 9f5e6bc (on top of 1bb3072; not pushed)

### Edits
- `backend/src/llm_gateway/transport.py` `_counts`: returns None unless `0 <= cached <= tokens_in` and `0 <= written <= tokens_in`; the call is then priced at its byte bound, `estimated`. `_append` is its only caller, so stream and post_json are both covered.
- `backend/tests/llm_gateway/test_transport_ledger.py`: `NO_USAGE` gets cached and written above the input (101), huge (1e15) and negative (6 cases); `test_detail_equal_to_prompt_tokens_is_priced` keeps a part equal to `prompt_tokens` priced (2 cases).

### Commands (each through `worktree.py run E2-T13`)
- before the fix, test_transport_ledger.py: the 6 new `NO_USAGE` cases failed (7 failed, 50 passed; the 7th was a wrong cached rate in the new equality test, corrected to 0.01)
- after: test_transport_ledger.py: 57 passed
- `ruff check .`: "All checks passed!"; `ruff format --check .`: "186 files already formatted"; `mypy src/`: "Success: no issues found in 57 source files"
- `pytest -m "not integration" -q`: 1018 passed, 191 deselected
- `make test-integration` on test_budget.py + test_ledger_export.py: 26 passed
- not rerun at 9f5e6bc: full integration suite, coverage gate, compose and image checks
- git status clean; no `sde-e2-t13` container or volume left

### Findings fixed
- usage-details-unbounded (review.md).

### Decisions
- A negative cached or written count is also unusable (before: clamped to 0 by `cost_usd`).
