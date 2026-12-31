verdict: FAIL usage-details-unbounded
sha: 1bb30724670bffdda7a19878dfa3667e814a3d4f

One small fix stands. All 12 criteria are met, and no wrong total, race, uncovered paid call or cross-tenant path was found at the default config.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| fix | `backend/src/llm_gateway/transport.py:154-155` (`_counts`) | `prompt_tokens` and `completion_tokens` of a reply are checked, `cached_tokens` and `cache_write_tokens` are priced with no upper bound | A 200 reply with `prompt_tokens` 100 and `cached_tokens` 1e15 writes a ledger row of 10,000,000.0000105 USD. `settle` then raises (`used_usd` is `numeric(12,6)`) and the reservation stays. After 5 min each `reserve` of that tenant runs the dead-turn close first, it raises again, and `reserve` is None: passages only, also in later months. `export` writes a line that its own parser refuses, so the next `export` and `mtd` exit 1 and spend is no longer carried between environments. Only a manual repair of the database and the object helps | security (measured with a mock upstream) |

**Smallest fix:** in `_counts`, return None unless `0 <= cached <= tokens_in and 0 <= written <= tokens_in`. The call is then priced at its byte bound, like any other unusable `usage`. Add one case to `test_transport_ledger.py` (red today). `test_prices.py:44` (80 + 50 > 100) stays valid: each part is within the input.

**How I confirmed it (read, not run by me):** `openai_adapter.py:103-105` accepts any int; `meter.py:44-46` resets only the ordinary tokens, so the cached ones stay priced; `llm_ledger.cost_usd` is plain `numeric` (`0002_v3_schema.py:257`), so the append succeeds; `budget.py:162-175` closes dead turns inside the `try` that returns None; `ledger_export.py:52` allows 6 integer digits. With the bound, one call costs at most about 15,000 USD (int32 columns), which fits.

**Why it is a fix and not a note:** it fails closed and needs a faulty provider reply, so it is not a blocker. `_counts` is older (E2-T7), but there a bad row was only a bad row; this diff makes it a permanent stop of the tenant and of the export.

## Result per lens

| lens | verdict | main evidence |
|---|---|---|
| code | PASS, 6 notes | `test_budget.py` + `test_ledger_export.py`: 26 passed. More than 30 broken-rule copies each turned their test red. Unit suite 1009 passed (1 failure from a copy with no `.git`, then green); ruff and mypy clean |
| security | FAIL, 1 fix, 3 notes | gitleaks clean; 22 hostile import cases exit 1 with 0 rows; every grant and policy of 0010 traced to the ticket or arch |
| database | PASS, 3 notes | shipped code on Postgres 17, see below |
| ai | PASS, 5 notes | 27 stub runs of the real pipeline, see below |

**Concurrency (database).** `used_usd` was compared with ledger plus open reservations after each run: no difference, no deadlock, no open transaction left, never above the limit. Runs: reserve against settle, settle twice (one and two transports), dead-turn clean-up against a live settle, top_up against both (300 rounds each); 20 parallel reserves (100 rounds); last month closed while this month reserves (150); cancel at each await of `reserve` (18), `reserve` with dead turns (34), `top_up` (9) and `settle` (10); two processes, 3,200 turns; 208 imports against 1,800 live turns. I read the check itself (`research/probe/review-db/common.py:48`) and the outputs. The label `rounds=300` in `races.out` is wrong for two lines; the counts in the same lines match 100 and 150.

**Every path to `http.send` (ai).** There is one `send` (`transport.py:370`) with four uses in a chat turn.

| call | covered by | smallest margin found (USD) |
|---|---|---|
| embed, up to 3 attempts | the base 0.015 | 0.009098 (16 KB of control characters) |
| rerank | the base, plus a top_up of the excess | 0.000001 |
| answer, also with the longest history (932,627 bytes) | top_up of the worst case of that body | 0.000001 |
| answer retry | a second top_up of the same size | 0.000001 |

The measured body equals the sent body byte for byte. The margins hold if the provider bills at most one token per byte: UNVERIFIED until E9-T1. Kong adds `x-kong-response-latency` only to replies it did not proxy (read in the 3.9.5 image, not run).

## Dropped findings

Real but not failures of this ticket; all were reported as notes.

- `gateway.py:93`, no turn-ended guard before the retry: needs a `top_up` that swallows a cancel and returns True. `TenantBudget.top_up` catches only `Exception`, and an error there returns False. A real row lock held past the deadline sent no second call.
- `transport.py:379`, a forged 5xx header costs 0: the same upstream could report 1 token, so it gains nothing.
- `transport.py:144`, huge `prompt_tokens`: arch 9.5 says real spend wins, and the value fits the columns.
- `config.py:219`, `TURN_DEADLINE_S` above about 300 s lets a live turn be closed as dead: only over-counts, default is 60. `config.py:230`: not reachable at the default.
- `ledger_export.py:396`, a turn that settles with zero spend between export and import is charged its reservation: over-count, stated limit L3.
- `ledger_export.py:315`, a tenant with no ledger row is not exported: stated limit L1.
- `ledger_export.py:392`, one unknown tenant refuses the whole file: decided.
- `ledger_export.py:459`, only the error class is logged; the "no bucket" exit has no test: exit code 1 is right.
- `pipeline.py:588`, a rerank skipped for budget is not shown to the client: decided, no contract change.
- A second cancel on the very next await leaves one dead pooled connection: SQLAlchemy behaviour, the same with a plain `select 1`; no money lost.

## Follow-ups (real, but outside this ticket)

- **E2-T12:** the fallback calls `_top_up(fallback_request, fallback_body)`; False means retrieval only. Check `cancelling()` before that call and before the retry.
- **E4:** ingest reserves per batch (at most 2 min) with its own uuid and passes tenant, turn and month. Bound parent and history size: a body over 1 MiB gets a local 413 on every retry of that conversation. E4-T10: limits 4, 5 and 8 USD, fixed tenant ids, and an `fa_owner` policy on `tenants`, because today only a superuser can set `monthly_budget_usd`.
- **E5:** runner files use `LedgerRow` and `row_line`; bind the eval tenant, or rows are refused; judge and eval reserve for themselves; count skipped reranks.
- **E7:** `s3:ListBucket`, else the first `mtd` of a month exits 1; only the env-down role writes `ledger/`; keep the ALB `server` header on; decide on a `--month` option, because the tail of an ended month cannot be exported; export while the api serves loses later turns (L2); index `llm_ledger (tenant_id, month)` when the table is large.
- **E8:** alarms on `budget_reserve_failed`, `settle_failed` and `ledger_append_failed`. The spend gauge as `fa_worker` sees one tenant per setting and needs a tenant list. A tenant made by `tenant-create` that a rebuild does not make again blocks the import. `tenant-create` needs the same owner policy as E4-T10.
- **E9:** T1 compares provider tokens with body bytes, hidden tokens included, and reads real error headers; T3 runs export and import on a real environment.

## Not checked

- Live Kong, ALB, OpenAI and S3; RDS; a frozen database (existing follow-up); two imports at once.
- The full integration suite, `check_compose.sh` and `check_image.sh`: for the test stage.
- Not mutated: criterion 1, `test_top_up`, `test_settle_twice`, and the zero-cost list one entry at a time.
- A ledger row that lands after settle was not provoked (stated: ledger only, never lost).

Reports: `research/review-code.md`, `review-security.md`, `review-database.md`, `review-ai.md`. Each part reported its containers removed and the worktree clean.
