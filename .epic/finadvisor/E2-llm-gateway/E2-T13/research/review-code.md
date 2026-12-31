verdict: PASS
sha: 9f5e6bcd4a15480dc42640913bd8904839c6d080

Round 2, commit 9f5e6bc only. No blocker, no fix, no new note. The code lens verdict of round 1 (PASS, 6 notes) is unchanged. Paths are relative to `backend/` of the worktree.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| - | - | none | - | - |

## Checked and fine

- HEAD is 9f5e6bc. `git diff 1bb3072 9f5e6bc` changes two files: `src/llm_gateway/transport.py` (+5 -1, `_counts`) and `tests/llm_gateway/test_transport_ledger.py` (+25: six `NO_USAGE` cases and one test with two cases). Every hunk serves the finding.
- The bound: `0 <= cached <= tokens_in and 0 <= written <= tokens_in` (transport.py:156-159), else None, so `_append` writes the byte-bound `estimated` row and logs `ledger_usage_missing`. This matches the intent and arch 09 9.5.
- Red on 1bb3072, green on 9f5e6bc (temporary copy with the old transport.py; the import path was checked):

| new case | 1bb3072 | 9f5e6bc |
|---|---|---|
| `test_post_json_without_usage_is_estimated[cached_tokens_over_prompt]` | red | green |
| `...[cached_tokens_huge]` | red | green |
| `...[cached_tokens_negative]` | red | green |
| `...[cache_write_tokens_over_prompt]` | red | green |
| `...[cache_write_tokens_huge]` | red | green |
| `...[cache_write_tokens_negative]` | red | green |
| `test_detail_equal_to_prompt_tokens_is_priced[cached_tokens-0.01]` | green | green |
| `...[cache_write_tokens-0.125]` | green | green |

  The last two are the boundary guard (`<=`, not `<`), so green on both is expected.
- Callers: `_counts` has one caller, `_append` (transport.py:287), reached through `_record` from both `stream` and `post_json`. The new cases drive `post_json`; the stream path shares the same function (read, no separate stream case).
- `usage_event` has two callers: `_counts` and gateway.py:163. The second still passes the raw counts in the client-facing `UsageEvent`; no code under `src/` reads `tokens_cached_in` or `cache_write_tokens` from it to price anything.
- Missing details, a non-dict `prompt_tokens_details` and non-int counts still read as 0 and pass the bound, as before. The cassette values are within their `prompt_tokens`.
- No comment or docstring became untrue: `_counts` ("None when `usage` cannot price the call"), the new comment and `meter.cost_usd` still hold.
- `make test-unit`: `1018 passed, 191 deselected, 6 warnings in 29.59s`.
- `ruff check .`: All checks passed. `ruff format --check .`: 186 files already formatted. `mypy src/`: no issues in 57 source files (one note on unused `jose.*`, `pgvector.*` sections).
- `git status --porcelain` of the worktree is empty.

## Not checked

- Integration suite and mutation runs: not asked for in round 2; the commit touches no SQL.
- Real provider replies: no paid call; UNVERIFIED until E9-T1.

# Round 1 (1bb3072)

verdict: PASS
sha: 1bb30724670bffdda7a19878dfa3667e814a3d4f

No blocker and no fix. Six notes. Paths are relative to `backend/` of the worktree unless they start with `.`.

| severity | file:line | defect | how it fails (input -> outcome) | fix |
|---|---|---|---|---|
| note | src/llm_gateway/ledger_export.py:315-319 | Open reservation of a tenant with no ledger row in any month is not exported (known limit L1; the ticket says "for each open reservation"). Reasoned. | Brand-new firm, first turn open (or dead) at env-down -> no `estimated` row; after rebuild its `used_usd` lacks that reservation (bounded by its amount). `fa_app` cannot list tenants under RLS and arch 05 5.4 forbids a new SECURITY DEFINER function. Source: ticket, Export | None in this ticket. Keep L1 |
| note | src/llm_gateway/ledger_export.py:396-401 | A turn that settles with zero spend between export and import is charged its full reservation by the import. Ran. | Open turn 0.015, export, settle (used 0), import into the same DB -> `used_usd` 0.016 with a 0.001 NULL-turn row (0.015 over); the next export keeps the S row. Over-count only, the direction arch 09 9.5 allows. The docstring L3 names only the export side | Optional: say "and import" in L3 |
| note | src/llm_gateway/ledger_export.py:446 | No way to export a month that has ended (ticket: "this UTC month"). Ran. | Last-month reservation 0.050 with a 0.001 row, export today -> file total 0. An env that stays up over a month end never exports the tail of the old month, also with `--key`. The current month's `mtd` and budgets are not affected | E7-T17: decide whether env-down needs `--month` |
| note | src/llm_gateway/ledger_export.py:392-393 | One unknown tenant refuses the whole file (decided, research D2). Ran. | File: known tenant 3.9 USD + one row of a tenant not in the target -> exit 1, 0 rows, no `used_usd` for anyone. Fail closed, but any tenant that the seed does not recreate blocks every import of that month | E4-T10 / E7-T13 / E8-T6 (below) |
| note | src/llm_gateway/ledger_export.py:459-460 | A failure logs only the error class. Ran (clean process, no bucket). | `mtd` without PERSIST_BUCKET logs error `FinAdvisorError`, exit 1; the "set PERSIST_BUCKET or --bucket" text is lost; a missing database setting in `export` shows only `ValidationError` | Log the fixed text of `FinAdvisorError` |
| note | src/llm_gateway/ledger_export.py:444-445 | The "no bucket" exit has no test. Ran by hand: exit 1. | Removing the guard would not turn a test red (boto3 would still fail with exit 1) | None needed |

## Criteria (all met)

"Red" means that I broke the feature in a scratch copy and the named test failed.

| # | code | test | red when broken |
|---|---|---|---|
| 1 first turn | src/llm_gateway/budget.py:154 (`reserve`), :64 | test_budget.py::test_first_turn_of_new_month | not mutated in this run (read: asserts row, 0.015, 0.020001, last month, UTC month) |
| 2 parallel, top_up | budget.py:154, :182 | ::test_parallel_reserves, ::test_top_up | yes: no `FOR UPDATE` gives 16 != 3. `test_top_up` not mutated |
| 3 dead turn | budget.py:78, :206 | ::test_dead_turn | yes: no clean-up; dead turn uses `missing_usd` |
| 4 settle twice, failed append, above amount | budget.py:88, :98, :200-227; transport.py:180 | ::test_settle_twice, ::test_settle_failed_append | yes: failed append counts 0; spend capped at amount. `test_settle_twice` not mutated |
| 5 chat over budget | src/chat_pipeline/pipeline.py:455, :788 | ::test_chat_over_budget | yes: limit check removed, Kong got `embeddings`, `aux` |
| 6 grants and RLS | migrations/versions/0010_tenant_budgets.py:47-78 | ::test_budget_grants_and_rls | yes: eval pin removed |
| 7 export, import, open turn, bad line | src/llm_gateway/ledger_export.py:299, :378, :213; budget.py:112 | test_ledger_export.py::test_roundtrip_keeps_tenant_totals, ::test_import_with_open_turn, ::test_bad_line | yes: no recompute, no ON CONFLICT, open-turn rows counted, S rows last, bad line skipped |
| 8 mtd, no global stop | ledger_export.py:409-414 | ::test_mtd_exit_codes, test_budget.py::test_no_global_stop | yes: `>` for `>=`, current month only, old stop setting put back in .env.example. The ticket grep prints nothing |
| 9 unreached and 429 | transport.py:379 (`_unbilled`) | ::test_unreached_and_429_cost_zero | yes: 429 treated as billed |
| 10 default 0 | 0010_tenant_budgets.py:28 | ::test_default_budget_zero | yes: default 100 |
| 11 DB error | budget.py:154-180 | ::test_reserve_db_error | yes: error returns a Reservation |
| 12 usage missing | transport.py:180, :379; budget.py:88 | ::test_settle_usage_missing | yes: estimate not capped. The zero list was not mutated one entry at a time |

Wiring: main.py:97 builds `TenantBudget` on the transport that sends; the drain runs after the turns, inside the http client (test_lifespan.py::test_shutdown_drains_ledger_writes, red without the drain). `LedgerStoreSettings` lets `mtd` run with no database or Kong settings (ran in an empty environment). The preflight limit (default 20) is in config.py, .env.example and docker-compose.yml `x-backend-env`; name and default match arch 09 9.2.1. docs/testing.md has the SQL note the ticket asks for.

## Walk of export, import, mtd (ran unless marked)

| input | export | import | mtd |
|---|---|---|---|
| missing object | creates it, `IfNoneMatch` (tests) | exit 0, 0 rows | exit 0 |
| bad line | exit 1, bytes kept | exit 1, 0 rows | exit 1 |
| changed between read and put | exit 1, the other writer's bytes stay (create and replace) | reads once, no put (reasoned) | reads once, no put (reasoned) |
| open turn | one S row, amount minus ledger rows (tests); a last-month open turn is not written (note 3) | S row skipped, `used_usd` unchanged (tests) | S row counted (reasoned) |
| turn settled between export and import | zero spend: S row stays on the next export (note 2) | with spend: S row skipped, `used_usd` = real rows; zero spend: over by the reservation | reads the file only |
| NULL tenant | kept; 3 of 3 rows after re-export | inserted, no budget row | counted (0.009 = 0.002 + 0.003 + 0.004) |
| NULL turn | kept | inserted, counted as its own group | counted |
| two months in one file | rows of the other month kept | each month recomputed: 0.003 and 0.004 | both summed |

## Money rules mutated (scratch copy, container t13-rev-code-pg)

All went red: S9, S12, S27, S30, S32, X17, X20, I3, I6, I8, I10, I15, M4, M8, E2, E5, E14, E15, E16, E17, E20, E22, E28, P1, P2, C1, C10, L7, S24, LS, and the criterion breaks above (ON CONFLICT, limit check, eval pin, 429, default, DB error, old stop setting). My first S30 mutation changed nothing (my error); the corrected one went red.

## Checked and fine

- Integration, unchanged code: `tests/integration/test_budget.py` + `test_ledger_export.py` gave `26 passed in 21.08s` (compose project fa-t13-rev-code, ports 28432, 28092, 28379; stack removed).
- Unit: `-m "not integration"` gave `1009 passed, 1 failed, 191 deselected`; the failure was my copy without `.git`; after `git init` that file gave `5 passed`.
- `ruff check`, `ruff format --check` (186 files), `mypy src/` (57 files): clean.
- The import recompute equals what settle builds (per-turn ceil, open turns excluded, amounts added), under the same month lock. Read and ran.
- Rows that export writes pass `parse_file`: the month filter gives only first days; costs stay within 6 and 18 digits. Read.
- The worktree is unchanged: `git status --porcelain` prints nothing.

## Not checked

- Real S3 (conditional put, 403 for a missing object without `s3:ListBucket`): no account; moto only.
- Compose check script, image check, Kong gate, full integration suite: outside this lens.
- Concurrency of the budget SQL, the walk of every paid call, security: other reviewers.
- Byte-based upper bound against real provider tokens: E9-T1.

## Later tickets must pick up

- E2-T12: the fallback calls `self._top_up(...)` in gateway.py; False means retrieval only.
- E4: ingest and seed reserve with their own uuid, batches at most 2 min, and pass tenant, turn and month to the gateway; E4-T7 adds the `outbox` grant. E4-T10: fixed tenant ids (its criteria have them for firms), `public` and `eval` fixed, limits 4/5/8, or import refuses the file.
- E5: runner rows use `LedgerRow` and `row_line` (an exponent from `str(Decimal)` is refused); the eval tenant exists before import; E5-T12 reserves before the judge call.
- E7: ledger-import and preflight roles need `s3:ListBucket` besides get and put (else the first `mtd` of a month exits 1); the task needs the full `Settings` environment; export runs while the api serves (L2); month tail (note 3).
- E8: T6 reads `ledger/runner/*` in preflight and dedups by id; T20 `tenant-create` of a non-fixed tenant in an env that is rebuilt makes the next import refuse the month file (note 4); the spend gauge reads `tenant_budget` as `fa_worker`.
- E9: T1 checks hidden provider tokens against the bound; T3 runs export and import on a real env.
