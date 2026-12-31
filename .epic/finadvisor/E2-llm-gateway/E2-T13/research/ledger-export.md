# E2-T13 research: backend/src/llm_gateway/ledger_export.py (export, import, mtd)

W = /Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T13. V = /Users/keshav/Projects/FinAdvisor/backend/.venv/lib/python3.12/site-packages (versions equal to W/backend/poetry.lock).

## Answer

### Hypotheses
- **H8, first bullet: holds, with one addition.** fa_app cannot list `tenants`. Tenants = DISTINCT `llm_ledger.tenant_id` (all months) + PUBLIC + EVAL **+ tenants of the open-reservation rows in the old object**. No new SECURITY DEFINER function.
- **H8, second bullet: holds, but incomplete as written.** "This database knows the turn" = any `budget_reservation` row for it (open or closed marker), or a ledger row with that `turn_id` **and another id**. It must be evaluated **before any other row of the file is inserted**. Otherwise a fresh target sees R(T) from the same file, skips S(T) and loses the rest of the reservation.
- **H5, import side: holds.** Sum per `coalesce(turn_id, id)`, ceil each group to 6 decimals. It equals settle only if settle uses the same ceil.
- **H1, import side: holds only with `amount_usd > 0` in every "open reservation" query.** Without it, a settled turn whose marker still exists has its ledger rows excluded and the marker adds 0: the spend is lost.

Terms: T = turn_id. S(T) = the export's synthetic row, `id = uuid5(uuid.NAMESPACE_OID, str(T))`. Ledger ids are uuid4 (`meter.py:74`), so S rows are recognisable from the file alone: `turn_id and tenant_id and id == s_id(turn_id)`. No extra key.

`known(T)` (one helper, used by export and import):
```sql
SELECT turn_id FROM budget_reservation WHERE turn_id = ANY(CAST(:turns AS uuid[]))
UNION
SELECT turn_id FROM llm_ledger WHERE turn_id = ANY(CAST(:turns AS uuid[]))
  AND NOT (id = ANY(CAST(:s_ids AS uuid[])))
```
Run with `app.tenant_id` set (reservations are under RLS).

### Algorithms

**export**
1. `month` = first day of the UTC month, computed **once**; default key `ledger/{month:%Y-%m}.jsonl`.
2. Read the old object first (keep its ETag), **then** the database. Missing key: no old rows. Unparsable object: exit 1, write nothing.
3. Tenant set as above.
4. Per tenant, one REPEATABLE READ, READ ONLY transaction: set `app.tenant_id`; ledger rows `WHERE tenant_id=:t AND month=:m`; open reservations `WHERE tenant_id=:t AND month=:m AND amount_usd > 0`; `SUM(cost_usd)` by their turn_id (no tenant or month filter, as settle does); `known()` for the old S rows of this tenant. The `tenant_id` filter is required: the `llm_ledger` policy is `USING (true)`.
5. Rows with `tenant_id IS NULL` for the month: once (same transaction as the DISTINCT query is fine).
6. S row when `amount - sum > 0`: `ts` = the reservation's `created_at` (never now()), tenant, turn, month of the reservation, `estimated=true`, `provider='openai'`, `model='estimated'`, tokens 0, `request_id` null, cost = exact difference (not rounded).
7. Merge: old rows, minus old S(T) where `known(T)`, then overwritten by database rows by `id`.
8. Sort by `(ts, str(id))`, write, `put_object` with `IfMatch=<etag>` or `IfNoneMatch="*"`.

**import**
1. `get_object`; `NoSuchKey`: log, exit 0 (first env of a month; E7-T13 step 4 "A missing ledger file for this month is not an error").
2. Parse and validate **all** lines. Any error: exit 1.
3. One write transaction for all inserts: for each tenant, set `app.tenant_id`, `SELECT 1 FROM tenants WHERE id=:t` (none: raise, exit 1, rollback), then insert its S rows that are not `known`. After **all** S rows, insert all other rows. `ON CONFLICT (id) DO NOTHING`. Insert `ts`, `month`, `estimated` explicitly (`ts` has `DEFAULT now()`).
4. For each (tenant, month) of the file (skipped S rows included), its own transaction: set tenant; `INSERT INTO tenant_budget ... ON CONFLICT DO NOTHING`; `SELECT ... FOR UPDATE`; then one statement:
```sql
UPDATE tenant_budget SET used_usd =
 (SELECT coalesce(sum(c), 0) FROM (
    SELECT ceil(sum(l.cost_usd) * 1000000) * 0.000001 AS c FROM llm_ledger l
    WHERE l.tenant_id = :t AND l.month = :m AND NOT EXISTS (
      SELECT 1 FROM budget_reservation r WHERE r.turn_id = l.turn_id AND r.amount_usd > 0)
    GROUP BY coalesce(l.turn_id, l.id)) g)
 + (SELECT coalesce(sum(amount_usd), 0) FROM budget_reservation
    WHERE tenant_id = :t AND month = :m)
WHERE tenant_id = :t AND month = :m
```
A crash between steps 3 and 4 is healed by running import again.

**mtd**: get, parse with the same parser, `total = sum(cost_usd)` over every row whatever its month; write the total to stdout; return 3 if `total >= PREFLIGHT_LEDGER_MAX_USD`, else 0.

### Case table
Tests (all in `test_ledger_export.py`): T1 `test_roundtrip_keeps_tenant_totals`, T2 `test_import_with_open_turn`, T3 `test_bad_line`, T4 `test_export_reads_one_snapshot`, T5 `test_export_merge_old_rows`, T6 `test_export_conflict`, T7 `test_import_unknown_tenant`, T8 `test_mtd_exit_codes`, T9 `test_import_runner_file`.

| # | Case | Chosen answer | Test |
|---|---|---|---|
| 1 | Turn settles during the export | The snapshot is taken at the first statement, so the export sees either (reservation + rows so far) giving S(T), or (no open reservation + all rows). Never both or neither | T4: wrap the reservation-reading function so it settles through an admin connection first; the file must still hold S(T) and total = amount. Fails under READ COMMITTED |
| 2 | A row lands after the snapshot | Open turn: covered by S(T) up to the reservation; the next export replaces it. Otherwise in the next export. Lost only if no later export runs (limit L2) | T5: export, append, export again: row present once |
| 3 | Two exports at once on one key | Conditional put. 412 `PreconditionFailed`, 409 `ConditionalRequestConflict` or 404 on the put: exit 1, `ledger_export_conflict`, no retry loop (rerun is idempotent). E7-T17 stops before destroy on exit 1. boto3 1.45.8 and moto 5.2.7 both support IfMatch and IfNoneMatch | T6: write the object with boto3 between read and put (both the create and the replace form); exit 1, the other writer's bytes remain |
| 4a | Old S(T), turn settled here | `known(T)`: drop it. DB rows carry the real spend | T5 |
| 4b | Old S(T), turn settled in another database | Unknown here: keep. If that database never exported again, the upper bound stays (over-count at most the reservation) | T5 |
| 4c | Old S(T), turn still open here | Drop the old one, write the recomputed one; if `amount - sum <= 0` write none. Dropping is needed in that case too | T5 |
| 5 | Import while a turn of the file is open here | `known(T)`: S(T) is not inserted. Its real rows conflict (already there). `used_usd` = other turns + the open amount | T2 |
| 6 | That turn settles later | S(T) is not in the ledger, so actual = real rows; `used_usd` = real spend | T2 (call settle, check the value) |
| 7 | Second import | Same ids conflict or are skipped as known; recompute gives the same value | T1 |
| 8 | Second export (nothing changed) | Byte-identical object (canonical format, stable S `ts`), from the source and from the imported target | T1 |
| 9 | Row whose tenant does not exist in the target | Exit 1, nothing inserted (fail closed: skipping the budget would give a re-keyed tenant its whole limit again). The object stays untouched in S3 | T7 |
| 10a | `tenant_id` null | Exported (read once), imported, counted by mtd, no budget row | T1 |
| 10b | `turn_id` null | Own group `coalesce(turn_id,id)`, always counted by import | T1 |
| 10c | `request_id` null | JSON null, no special handling | T1 |
| 11 | File month differs from the key | import uses each row's `month`, never the key; one file may hold two months. mtd sums all rows. export keeps old rows of other months (union never deletes) | T9 |
| 12 | Same id, different values | Twice in one file: invalid, exit 1. File vs database on import: database wins (`DO NOTHING`). Old object vs database on export: database wins | T3 (duplicate), T5 (S row replaced) |
| 13 | Empty file (0 bytes) | Valid: import exit 0 and nothing changes; mtd 0; export of zero rows writes an empty object | T9, T8 |
| 14 | E5 runner file, no reservations | Ordinary rows; each turn_id its own ceil group; open reservations of that tenant and month are added on top | T9 |

### Limits (put in docstring or docs)
- **L1 (H8).** A tenant other than public/eval with no ledger row in any month and no S row in the object is not visited: its open reservations are not written. Possible only before its first ledger row ever (first turn, or first turns that died with no row). At most the sum of those reservations.
- **L2.** Anything written after the last export of an env that is then destroyed is lost. E7-T17 orders export **before** desired count 0 (`E7-T17:52`), so the api still serves during the export: a turn reserved after the snapshot is missed. Follow-up for E7-T17, not fixable here.
- **L3 (over-count, never under).** (a) A turn open at one export that then settles at cost 0 in the same database, after its marker is gone, keeps S(T). (b) If one database imports S(T) and later receives the real rows of T from a source that was still running, both count. fa_app has no UPDATE or DELETE on `llm_ledger`. At most one reservation per turn.

### Validation of one line (all before the first insert)
Split the bytes on `b"\n"`, drop one final empty piece (never `splitlines()`). A blank line elsewhere is bad. Each line:
- UTF-8, `json.loads` with `object_pairs_hook` that raises on a repeated key and `parse_constant` that raises (NaN, Infinity); catch `ValueError` and `RecursionError`.
- A JSON object with exactly the 12 keys.
- `id`: string equal to `str(UUID(s))`. `tenant_id`, `turn_id`: null or the same form.
- `ts`: string, `datetime.fromisoformat`, timezone-aware with `utcoffset() == 0` (a date alone parses as naive: reject).
- `month`: string equal to `date.fromisoformat(s).isoformat()`, day 1.
- `estimated`: bool. `provider`, `model`: string. `request_id`: null or string. No `\x00`, and `.encode()` must work (lone surrogates), in all three.
- `tokens_in`, `tokens_out`: `type(v) is int`, `0 <= v <= 2147483647`.
- `cost_usd`: string matching `[0-9]{1,6}(\.[0-9]{1,18})?` with `fullmatch` (`[0-9]`, not `\d`). This refuses sign, exponent, NaN, spaces, `_` and a JSON number.
- Whole file: no repeated `id`; `sum(cost_usd) <= 999999.999999` (so no `numeric(12,6)` overflow after the inserts are committed).

Errors log the line number and field name or error type only, never a value (a pydantic error text holds input: use `loc` and `type` only, as `entrypoint.config_errors` does).

Model: `LedgerRow(BaseModel)`, `ConfigDict(extra="forbid", strict=True, frozen=True)`, `mode="before"` validators that check the string and return `UUID`/`datetime`/`date`/`Decimal` (strict Python mode accepts only real instances). Its serialiser is the one row writer; make it public so E5 runners reuse it.

### REPEATABLE READ, READ ONLY per tenant
```python
async with sessions() as session, session.begin():
    await session.connection(execution_options={
        "isolation_level": "REPEATABLE READ", "postgresql_readonly": True})
    await session.execute(text("SELECT set_config('app.tenant_id', :t, true)"), {"t": str(tenant)})
    ...  # plain SELECTs only: FOR UPDATE is not for this transaction
```
`session.connection(...)` must come before the first `execute`, else the options are ignored with a warning. SQLAlchemy applies them before `begin()` and resets them when the connection returns to the pool.

### Byte equality
- Keys in the fixed order `id, ts, tenant_id, turn_id, month, estimated, provider, model, tokens_in, tokens_out, cost_usd, request_id`; `json.dumps(row, separators=(",", ":"))` (default `ensure_ascii`); every line ends with `\n`.
- `cost_usd`: `format(value.normalize(), "f")`. Probe: `str(Decimal("4E-7"))` is `4E-7`; this form gives `0.0000004`, and `0.5000` gives `0.5`, `0.000000` gives `0`. Independent of the stored scale.
- `ts`: `value.astimezone(UTC).isoformat(timespec="microseconds")` (ends `+00:00`).
- Old-object rows are re-serialised through the same model. Sort by `(ts, str(id))`.

### mtd and S3 errors
Catch only `s3.exceptions.NoSuchKey` (total 0). `NoSuchBucket` (404) and `AccessDenied` (403) are other errors: exit 1. Do not use `head_object`: its missing-key code is a bare `404`. Without `s3:ListBucket`, S3 answers 403 for a **missing** key, so the first preflight of a month exits 1: E7 roles need `s3:ListBucket`, `s3:GetObject`, `s3:PutObject`. Exit codes: 0 below, 3 at or above, 1 anything else (bad line, no bucket, config, network), 2 argparse. A catch-all in `main` must make sure an error never returns 0 or 3.

### CLI
`python -m src.llm_gateway.ledger_export {export|import|mtd} [--bucket B] [--key K]`, argparse subparsers with `required=True` (pattern `entrypoint.py:32-39`); `def main(argv: Sequence[str] | None = None) -> int`; `if __name__ == "__main__": sys.exit(main())`. `configure_logging(json_output=True)`; structlog events `ledger_exported`, `ledger_imported`, `ledger_file_invalid`, `ledger_export_conflict`, `ledger_export_failed` (error type only). Async functions `export_ledger(...)`, `import_ledger(...)` so tests can await them.

Print: ruff would allow `print` (`W/backend/ruff.toml:5` `select = ["E", "F", "I", "N", "UP", "B", "A", "SIM"]`, no T20; lint rules are in ruff.toml, not pyproject.toml). The project rule forbids `print`, so use `sys.stdout.write(f"{total}\n")`. mtd logs nothing on success, so stdout is the number alone.

**Trap: mtd must not need `Settings()`.** `Settings` requires `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_POOL_SIZE`, `DB_STATEMENT_TIMEOUT_MS`, `KONG_LLM_API_KEY`; the E7-T13 preflight runs `mtd` from a GitHub runner and lists none of them. Chosen: move `persist_bucket`, `s3_timeout_s`, `s3_max_attempts`, the new `preflight_ledger_max_usd: Decimal` (default 20, gt 0) and the `_unfilled_is_unset` validator into a base class `LedgerStoreSettings(BaseSettings)` in `config.py` (same `model_config`); `class Settings(LedgerStoreSettings)`. mtd builds the base class only. No field is duplicated and `Settings.model_fields` still lists them.

### Tests
`pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("postgres_available")]`; `ADDED_INTEGRATION["integration/test_ledger_export.py"] = 9` (no parametrize, or count each id).

Fixtures:
- S3: copy the `bucket` fixture of `test_embedding_cache_s3.py:24-35` (env creds, `PERSIST_BUCKET`, `mock_aws()`, `create_bucket`). moto also covers the `asyncio.to_thread` calls, as it does there.
- Second empty database: a **sync** fixture, because `new_database`'s factory calls `asyncio.run` and fails inside a running loop:
```python
@pytest.fixture
def target(new_database: Callable[[], str]) -> str:
    name = new_database()
    migrated = _migrate(name)
    assert migrated.returncode == 0, migrated.stdout + migrated.stderr
    return name
```
(as `database`, `test_v3_schema.py:363-368`). Seed it with the **same tenant ids** through an admin asyncpg connection (`_insert(conn, "tenants", ...)`), public and eval with their fixed ids.
- fa_app settings per database: `Settings(_env_file=None).model_copy(update=...)` + `build_engine` (`test_llm_ledger.py:35-45`). For tests that call `main()`: sync tests, DB_* set with monkeypatch.

| Test | Content |
|---|---|
| T1 | A, B, public; rows incl. null tenant/turn/request, a cost of 4E-7, an open turn; export; import into `target`; per tenant `used_usd`, `sum(cost_usd)` and id set equal; exact 12 keys, no `E` in cost; second import unchanged; second export (from source and from target) gives equal bytes |
| T2 | open turn with partial rows, using the real budget class; export, import into the same database: `used_usd` unchanged; settle: `used_usd` = real spend |
| T3 | one loop: extra key, missing key, repeated JSON key, NaN, negative, exponent, huge, number for `cost_usd`, bool tokens, naive ts, month day 2, repeated id, blank line, NUL: exit 1, ledger count 0 |
| T4 | case 1 |
| T5 | cases 2, 4a, 4b, 4c (including `amount - sum <= 0`) |
| T6 | case 3 |
| T7 | case 9 |
| T8 | 21 gives 3, 20 gives 3, 19.99 gives 0, no object 0, empty 0, all with the DB and Kong env removed; missing bucket 1; bucket-policy Deny on `s3:GetObject` 1 (moto 5.2.7 returns 403, probed); bad line 1 |
| T9 | runner rows (eval, no reservation), two months, missing object gives import exit 0, empty file |

## Evidence
- Tenants RLS: `W/backend/migrations/versions/0003_roles_rls.py:164-170` `"SELECT", "fa_app, fa_eval, fa_worker", f"id = {_TENANT} OR id = {_PUBLIC}"`. Ledger: `:239-240` `_policy("llm_ledger", "read", "SELECT", "fa_app, fa_eval", "true")`, insert `check="true"`; `:81` `GRANT SELECT, INSERT ON llm_ledger TO fa_app`.
- Fixed ids: `W/backend/src/db/rls.py:23-24` `PUBLIC_TENANT_ID`, `EVAL_TENANT_ID`. No migration inserts a tenant (grep `INSERT INTO tenants` in versions: none).
- Columns: `0002_v3_schema.py:250-258` `ts timestamptz NOT NULL DEFAULT now()`, `tokens_in integer`, `cost_usd numeric NOT NULL`, `request_id text`; `0007_llm_ledger_columns.py:18-26` `tenant_id uuid`, `turn_id uuid`, `month date` NOT NULL, `estimated boolean NOT NULL DEFAULT false` (no FK on tenant_id).
- `meter.py:74` `"id": uuid4(),`. `transport.py:127-131` rejects non-positive prompt and negative completion counts.
- Arch: `09-observability.md:127` "`used_usd` = SUM(ledger rows of that `month` whose `turn_id` has no open reservation) + SUM(open reservations of that month), so a running turn is counted once."; `:129` "reads the ledger and the reservations in one REPEATABLE READ transaction per tenant ... (id made from the `turn_id`, so a second import adds nothing)". `05-data-model-and-storage.md:70` "`llm_ledger` keeps today's policy ... so the export as `fa_app` is complete ... No new `SECURITY DEFINER` function."
- Ticket lines 50-54 (row format, merge by id, "check the whole file first", mtd codes).
- E7-T13 line 30 (preflight `python -m src.llm_gateway.ledger_export mtd` from `backend/`), line 33 ("A missing ledger file for this month is not an error"). E7-T17 lines 52, 58.
- `W/backend/src/config.py:89-93,100-101,122` required fields (no default; `_env` at `:52-54`), `:181-183` bucket and S3 knobs, `:273-279` placeholder validator. No `PREFLIGHT_*` field exists (grep).
- moto 5.2.7 `V/moto/s3/responses.py:2341-2359`: `if_match` / `if_none_match` on put; `MissingKey`, `PreconditionFailed`. Its check and write are two steps.
- Probe `research/probe/ledger_export_s3.py`, output `ledger_export_s3.out` (boto3 1.45.8, botocore 1.45.8, moto 5.2.7): "PutObject has IfMatch True IfNoneMatch True"; existing + IfNoneMatch and stale IfMatch: `PreconditionFailed 412`; IfMatch on missing: `NoSuchKey 404`; missing key `NoSuchKey`, missing bucket `NoSuchBucket`; bucket-policy Deny `403`; Decimal accepts `'NaN'`, `' 1 '`, `'1_000'`, full-width digits, `'1e5'`; `json` accepts NaN and repeated keys.
- https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html (read 2026-12-31): "If multiple conditional writes or copies occur for the same object name, the first write operation to finish succeeds. Amazon S3 then fails subsequent writes with a `412 Precondition Failed` response." and "You can also receive a `409 Conflict` response in the case of concurrent requests."; If-Match needs `s3:PutObject` and `s3:GetObject`.
- https://docs.aws.amazon.com/AmazonS3/latest/API/API_GetObject.html (read 2026-12-31): "If you don't have the `s3:ListBucket` permission, Amazon S3 returns an HTTP status code `403 Access Denied` error."
- SQLAlchemy 2.0.49: https://docs.sqlalchemy.org/en/20/orm/session_transaction.html ("Set isolation level via Session.connection()", "Must be called before any other operations"); `V/sqlalchemy/orm/session.py:1159-1163` (ignored if already connected), `:1190-1194` (options, then begin); `V/sqlalchemy/dialects/postgresql/asyncpg.py:843-847,1097-1118` passes `isolation` and `readonly`; `engine/default.py:697-702` reset.
- asyncpg 0.31.0 `V/asyncpg/transaction.py:135-140` builds `BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY`. The SQLAlchemy dialect page still says asyncpg supports readonly only with SERIALIZABLE; the installed code has no such limit.
- https://www.postgresql.org/docs/17/transaction-iso.html: "a query in a repeatable read transaction sees a snapshot as of the start of the first non-transaction-control statement in the transaction". https://www.postgresql.org/docs/17/sql-set-transaction.html: the read-only disallowed list names writes and DDL, not SET.
- pydantic 2.13.4 `docs/api/standard_library_types.md`: "In strict mode, only UUID instances are accepted."

## For the plan
Change:
- new `backend/src/llm_gateway/ledger_export.py`.
- `backend/src/config.py` (base class, `PREFLIGHT_LEDGER_MAX_USD`), `.env.example`, `docker-compose.yml` `x-backend-env` (next to lines 43-45).
- new `backend/tests/integration/test_ledger_export.py`; `backend/tests/test_service_gate.py` `ADDED_INTEGRATION`.
- boto3 client: same `Config` as `retrieval/embeddings.py:80-87`, calls through `asyncio.to_thread`. `build_engine` / `dispose_engine` from `db/session.py`.
- `import` is a keyword: name the function `import_ledger`.

Depends on the other parts: `budget_reservation`, `tenant_budget` and their grants (migration of this ticket); index on `llm_ledger.turn_id` (H7), used by `known()`; settle must use the same per-turn ceil (H5); `created_at` of an open reservation must not change on `top_up` (else two exports differ).

Traps, shortest form: S rows first on import; `amount_usd > 0` everywhere "open" is meant; explicit `tenant_id` filter on the ledger; month computed once; object read before the database; S `ts` = `created_at`; insert `ts` on import; mtd without `Settings()`; `CAST(:x AS uuid[])`, not `:x::uuid[]` in `text()`.

## Decisions
- D1 conflict on the conditional put: exit 1, no retry.
- D2 unknown tenant on import: exit 1, nothing inserted.
- D3 S row id `uuid5(NAMESPACE_OID, str(turn_id))`, `ts` = `created_at`.
- D4 import of a missing object: exit 0.
- D5 `LedgerStoreSettings` base class so mtd needs no DB env.
- D6 per-row bound: 6 integer digits and file total within `numeric(12,6)`.
- D7 L2 and L3 accepted and documented; over-count is the allowed direction (arch 09:125 "Money is over-counted, never lost").

Follow-ups for other tickets: E7-T17 (export runs while the api still serves, L2); E7 IAM `s3:ListBucket`; E5-T3 must reuse the row writer (`str(Decimal)` can emit an exponent, which import refuses) and seed the eval tenant in its "empty DB" test.

## Unverified
- Nothing ran against Postgres: the SQL above, `ANY(CAST(:ids AS uuid[]))` with a list through SQLAlchemy asyncpg, the READ ONLY + REPEATABLE READ begin, and the pydantic model. T1, T2, T4 will prove them; T4 should also assert `SHOW transaction_isolation`.
- Real S3: only the AWS pages; moto is in process and its conditional check is not atomic.
- That the E7 preflight sets no DB env is read from E7-T13's text (the workflow does not exist yet).
