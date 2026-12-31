# E2-T13 What changes outside the budget logic (migration 0010, pins, lists, merged tests, config, docs)

Paths: `W` = `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T13`, `B` = `W/backend`.
`P` = `/Users/keshav/Projects/sage/.epic/finadvisor/E2-llm-gateway/E2-T13/research/probe`.

## Answer

- Migration `0010` below ran on PostgreSQL 17 (image `pgvector/pgvector:0.8.5-pg17`) on a copy of the worktree. With only `0010` and `rls.py`, 9 merged integration tests fail; with the test edits of section 3, 162 pass, 1 skips (Kafka).
- Without `OWNER TO fa_owner` two merged tests fail. Keep it.
- No compose, Kong or CI script posts `/v1/chat`. Default budget 0 turns no merged test red by itself (chat tests use `FakeBudget`); removing `AlwaysAllowBudget` breaks the imports of 10 test files.
- `LLM_MONTHLY_HARD_STOP_USD` and `PREFLIGHT_LEDGER_MAX_USD` exist nowhere in the worktree.

## Evidence

### 1. Migration (`B/migrations/versions/0010_tenant_budgets.py`)

Exact probed file: `P/0010_tenant_budgets.py`.

```python
from alembic import op

from src.db.rls import EVAL_TENANT_ID

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None

_OWN = "tenant_id = current_setting('app.tenant_id')::uuid"
_IS_EVAL = f"tenant_id = '{EVAL_TENANT_ID}'::uuid"
_ROLES = "fa_app, fa_worker, fa_eval"


def upgrade() -> None:
    op.execute(
        "ALTER TABLE tenants ADD COLUMN monthly_budget_usd numeric(12,6) NOT NULL DEFAULT 0"
    )
    op.execute(
        "CREATE TABLE tenant_budget ("
        "tenant_id uuid NOT NULL REFERENCES tenants (id), "
        "month date NOT NULL, "
        "used_usd numeric(12,6) NOT NULL DEFAULT 0, "
        "PRIMARY KEY (tenant_id, month))"
    )
    op.execute(
        "CREATE TABLE budget_reservation ("
        "turn_id uuid PRIMARY KEY, "
        "tenant_id uuid NOT NULL REFERENCES tenants (id), "
        "month date NOT NULL, "
        "amount_usd numeric(12,6) NOT NULL, "
        "created_at timestamptz NOT NULL DEFAULT now())"
    )
    for table in ("tenant_budget", "budget_reservation"):
        # fa_owner owns every table, whoever runs this (superuser, RDS admin or fa_owner).
        op.execute(f"ALTER TABLE {table} OWNER TO fa_owner")
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        for suffix in ("app", "worker", "eval"):
            op.execute(
                f"CREATE POLICY {table}_{suffix} ON {table} FOR ALL TO fa_{suffix} "
                f"USING ({_OWN}) WITH CHECK ({_OWN})"
            )
        # fa_eval reads and writes the eval tenant's budget only, whatever app.tenant_id says.
        op.execute(
            f"CREATE POLICY {table}_eval_pin ON {table} AS RESTRICTIVE FOR ALL TO fa_eval "
            f"USING ({_IS_EVAL}) WITH CHECK ({_IS_EVAL})"
        )
    op.execute(f"GRANT SELECT, INSERT, UPDATE ON tenant_budget TO {_ROLES}")
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON budget_reservation TO {_ROLES}")
    op.execute("GRANT SELECT (monthly_budget_usd) ON tenants TO fa_worker")

    # shortcut: plain CREATE INDEX blocks writes until commit; use CONCURRENTLY once a live
    # environment holds enough rows for that to matter.
    op.execute("CREATE INDEX llm_ledger_turn_idx ON llm_ledger (turn_id)")
    op.execute("GRANT SELECT, INSERT ON llm_ledger TO fa_worker")
    op.execute("GRANT INSERT ON llm_ledger TO fa_eval")
    op.execute(
        "CREATE POLICY llm_ledger_read_worker ON llm_ledger FOR SELECT TO fa_worker USING (true)"
    )
    op.execute(
        "CREATE POLICY llm_ledger_insert_worker ON llm_ledger FOR INSERT TO fa_worker "
        "WITH CHECK (true)"
    )
    # A literal, not app.tenant_id: `Ledger.append` sets no setting.
    op.execute(
        "CREATE POLICY llm_ledger_insert_eval ON llm_ledger FOR INSERT TO fa_eval "
        f"WITH CHECK ({_IS_EVAL})"
    )


def downgrade() -> None:
    for name in ("insert_eval", "insert_worker", "read_worker"):
        op.execute(f"DROP POLICY llm_ledger_{name} ON llm_ledger")
    op.execute("REVOKE INSERT ON llm_ledger FROM fa_eval")
    op.execute("REVOKE SELECT, INSERT ON llm_ledger FROM fa_worker")
    op.execute("DROP INDEX llm_ledger_turn_idx")
    op.execute("DROP TABLE budget_reservation, tenant_budget")
    # The column grant of fa_worker goes with the column.
    op.execute("ALTER TABLE tenants DROP COLUMN monthly_budget_usd")
```

Downgrade and rows: limits, budget rows and open reservations are lost; `llm_ledger` rows stay, also those written by `fa_worker` and `fa_eval`. After a new upgrade every limit is 0 and `tenant_budget` is empty. So export before a downgrade, then import recomputes `used_usd`. Checked by `P/test_zz_probe_budget.py::test_probe_down`: after downgrade the schema dump, ACLs and policy list equal those of 0009.

How `fa_eval`'s pins combine:
- Existing `_eval_pin` (`B/migrations/versions/0003_roles_rls.py:150-153`) is RESTRICTIVE, SELECT only, `IN (eval, public)`. A restrictive policy ANDs with the permissive ones.
- `tenants` keeps that pin, so `fa_eval` reads the limit of `eval` and `public` only and has no UPDATE grant.
- The two new tables get one restrictive FOR ALL pin, `eval` only. `fa_eval` must still set `app.tenant_id` = eval.
- `llm_ledger` has no eval pin; reads stay `true`, the new insert policy takes `tenant_id` = eval only (NULL is refused).

Probe `test_probe_roles` (`P/migration/out/03-probe.txt`, 2 passed with `test_probe_down`): `fa_app`, `fa_worker`, `fa_eval` (and `fa_app` as `public`) can init, lock, read the limit, reserve, insert into the ledger, update `used_usd` and delete a reservation; none can delete `tenant_budget` or update `monthly_budget_usd`; `fa_eval` under another tenant sees, changes and inserts nothing; `fa_owner` gets `UPDATE 0` on `tenants`.

### 2. Head pins 0009 -> 0010

Grep: `grep -rnw 0009 W --exclude=poetry.lock --exclude='*.json'`

| File:line | Change |
|---|---|
| `B/tests/test_migrations.py:36` | `HEAD = "0010"` (imported by `test_v3_schema.py`, `test_rls_roles.py`) |
| `W/tests/compose/check_compose.sh:152` | `[ "$version" = "0010" ]` |
| `W/tests/compose/check_compose.sh:155` | echo text |
| `B/tests/docker/check_image.sh:139-140` | check and echo text |

Not pins (leave): `test_entrypoint.py:190,219` (own fake revision), `test_migrations.py:339`, `test_service_gate.py:33`, `test_leak_matrix.py:139` (text about the 0009 migration), `0009_conversation_routes.py`.

### 3. Table, policy, grant, column and default lists

Grep: `grep -rnE 'llm_ledger|llm_egress_ack|eval_scores|EXPECTED_POLICIES|TENANT_TABLES|SUBJECT_TABLES|GLOBAL_TABLES' W --include='*.py' --include='*.sh' --include='*.yml'`

"Red" = CI fails without the edit (measured in `P/migration/out/01-red.txt` or read from the assert). "Silent" = stays green, the new table is just untested (ticket line 31 asks for it).

| File:line | Edit | Effect |
|---|---|---|
| `B/src/db/rls.py:49` | `"llm_ledger": ("read", "insert", "read_worker", "insert_worker", "insert_eval")`, add `"tenant_budget": _SHARED, "budget_reservation": _SHARED` (also the docstring, lines 3-6) | red (`test_policies_are_exactly...`, from the assert) |
| `B/tests/integration/test_rls_roles.py:61-91` `_expected_grants` | `fa_app`, `fa_worker`, `fa_eval`: SELECT, INSERT, UPDATE `tenant_budget budget_reservation`, DELETE `budget_reservation`; `fa_worker` SELECT `tenants.monthly_budget_usd llm_ledger`, INSERT `llm_ledger`; `fa_eval` INSERT `llm_ledger` | red (`test_grants_are_exact`) |
| `B/tests/integration/test_v3_schema.py:33-219` `COLUMNS` | `tenants.monthly_budget_usd` `numeric(12,6)`; both new tables | red (`test_all_tables_exist:558`, table set; hidden behind the head pin in the red run) |
| same `:248-274` `UNIQUE_KEYS` | `"tenant_budget": {"PK (tenant_id, month)"}`, `"budget_reservation": {"PK (turn_id)"}` | needed once in `COLUMNS` |
| same `:332-351` `DEFAULTS` | `"tenants.monthly_budget_usd": "0"`, `"tenant_budget.used_usd": "0"`, `"budget_reservation.created_at": "now()"` | red (`test_keys_checks_and_defaults`) |
| same `:557` | `len(COLUMNS) == 18` -> `20` | red once `COLUMNS` grows |
| `B/tests/integration/rls_support.py:136-151` `TENANT_TABLES`, `:152-161` `_EXTRA_ROWS` | add both | silent |
| same `:97-128` `row_for` | `{"tenant_id", "month": date(2026, 1, 1)}`; `{"turn_id": uuid4, "tenant_id", "month", "amount_usd": Decimal("0.015")}`; import `date`, `Decimal` | needed by the row above |
| `B/tests/integration/test_leak_matrix.py:208-212` `writable` | add `BUDGET_TABLES = ("tenant_budget", "budget_reservation")` to `fa_app`, and `fa_eval: set(BUDGET_TABLES)` (`fa_worker` is computed) | red once in `TENANT_TABLES` |

Unchanged: `GLOBAL_TABLES` (`:221`), `TENANT_FK` (`:224`, computed), CHECKS, NULLABLE. Do not add the budget tables to the loop at `test_leak_matrix.py:229` or to `SUBJECT_TABLES`: `fa_app` may write `public`'s budget.

The 9 red tests: `test_rls_roles.py` `test_grants_are_exact`, `test_owner_can_migrate_again`, `test_non_superuser_admin_migrates_up_and_down`; `test_v3_schema.py` `test_all_tables_exist`, `test_keys_checks_and_defaults`, `test_migration_roundtrip`; `test_migrations.py` `test_migrate_on_empty_database_reaches_head_and_is_idempotent`, `test_stamp_then_migrate_adopts_a_schema_sql_database`, `test_answer_cache_dropped_and_roundtrip`. All but the grants and defaults ones stopped at the head pin. `test_owner_can_migrate_again` shows "cannot drop column tenant_id of table llm_ledger" there only because `alembic stamp 0009` skips the 0010 downgrade; it passes once `HEAD` is 0010.

Mutation (`P/migration/out/04-mutate-owner.txt`): without `OWNER TO fa_owner`, `test_owner_owns_every_table` and `test_owner_can_migrate_again` fail.

### 4. Merged tests that run a turn

Greps: `grep -rnE 'AlwaysAllowBudget|FakeBudget|ADDED_INTEGRATION' B --include='*.py'`; `grep -rnE '/v1/chat|allow_egress|def seed\b|running,' W`; `grep -rnE 'lifespan\(|budget' B/tests`; `grep -rnE 'v1/chat|budget|0009|llm_ledger' W/.github` (0 hits).

| Test | Budget it uses | Change |
|---|---|---|
| `integration/test_chat.py` (`fake_models:284`, `running:297-317`, `:935`) | real lifespan, `deps.budget` = `FakeBudget`; with `model=None` the lifespan gateway keeps the real budget | `allow_egress:200`: `UPDATE tenants SET llm_egress_ack = true, monthly_budget_usd = 100 WHERE id = $1` through `conn` (admin superuser) |
| `integration/test_conversations.py`, `test_rate_limit.py` | import `seed` and `running` from `test_chat` | covered by the line above. `test_rate_limit.py:83-84` posts as `world.b` with no egress ack, refused before reserve |
| `test_chat.py:1074` | `FakeBudget(refused=True)` | none |
| `unit/test_chat_route.py`, `unit/test_edge.py`, `unit/test_rate_limit.py`, `chat_pipeline/*` | `build_deps` -> `FakeBudget` (`chat_pipeline/support.py:404`) | none for default 0 |
| `tests/compose/check_compose.sh`, `W/tests/kong/*` | post no `/v1/chat` | head pin only (compose) |
| `test_lifespan.py`, `test_probes.py`, `test_tracing.py`, `test_rls_roles.py:166,170` | lifespan, no post | none |

Who can set the limit: of the roles tried, only the superuser `conn`. `fa_app`, `fa_worker`, `fa_eval` are refused; `fa_owner` updates 0 rows because FORCE RLS binds it (probe). E4-T10 adds the `fa_owner` policy for the seed (arch 05 line 72); do not add it in 0010.

Removing `AlwaysAllowBudget` (`B/src/llm_gateway/budget.py:36-46`) breaks these imports: `chat_pipeline/test_refusals.py:9`, `chat_pipeline/test_sse_order.py:10`, `chat_pipeline/test_verify_gate.py:14`, `integration/test_llm_gateway_stub_kong.py:10`, `llm_gateway/support.py:261`, `llm_gateway/test_cassettes.py:10`, `llm_gateway/test_retry.py:12`, `llm_gateway/test_retry_top_up.py:10,22`, `llm_gateway/test_transport_ledger.py:26`, `llm_gateway/test_budget.py:9`. Smallest fix: move the class, same name, into `tests/llm_gateway/support.py` and change only the import lines (`gateway_over:265` keeps it as default). In `llm_gateway/test_budget.py:16-29` keep the `turn_amount_usd` assert, drop the test of the placeholder. In `src/main.py` replace `:30` and `:95` (one object for `ChatDeps` and `LLMGateway`). The `Budget` protocol (`budget.py:24-33`) already has the ticket's signatures.

`test_service_gate.py`: add `"integration/test_budget.py": N` and `"integration/test_ledger_export.py": M` to `ADDED_INTEGRATION` (`:39-65`). The guard counts collected items (`pytest --collect-only -m integration -q`, lines with `::`, `:281-311`), so each parametrized case counts one. The ticket names 13 budget and 4 export tests (lines 70-81), so N=13, M=4 only without parametrize. Both files need the `integration` mark. `test_migrations.py: 8` stays.

### 5. Config keys

Grep: `grep -rniE 'PERSIST_BUCKET|LLM_MONTHLY_HARD_STOP|PREFLIGHT_LEDGER|tenant_budget|monthly_budget|ledger_export' W`

- `LLM_MONTHLY_HARD_STOP_USD`: 0 hits in src, `.env.example`, compose, docs, tests, README, CLAUDE.md. Nothing to remove; `test_no_global_stop` only guards it.
- `PREFLIGHT_LEDGER_MAX_USD`: 0 hits; new.
- `PERSIST_BUCKET`: `.env.example:126-127`, `B/src/config.py:181` (validator `:273-279`), `docker-compose.yml:43`, `B/src/retrieval/embeddings.py:71,77-79`, `tests/test_settings.py:343,348-349`, `tests/integration/test_embedding_cache_s3.py:30,84-85`.

How the new key gets in:

| Where | Neighbour | Add |
|---|---|---|
| `B/src/config.py:180-183` | `persist_bucket: str \| None = _env("PERSIST_BUCKET", default=None)` | `preflight_ledger_max_usd: Decimal = _env("PREFLIGHT_LEDGER_MAX_USD", default=Decimal("20"), gt=0)` |
| `W/.env.example:127-129` | `S3_MAX_ATTEMPTS=2` | a comment and `PREFLIGHT_LEDGER_MAX_USD=20` |
| `W/docker-compose.yml:43-45` (`x-backend-env`) | `  S3_MAX_ATTEMPTS:` | `  PREFLIGHT_LEDGER_MAX_USD:` |
| `B/tests/test_settings.py` | `test_edge_settings:211-227` | a default and `gt=0` test; `:333-343` and `:428-445` already require every `.env.example` key to be a Settings alias |

`.env.integration` needs nothing. No test guards the compose pass-through.

### 6. Fixtures for `tests/integration/test_budget.py`

- `integration/conftest.py`: `database` (a new migrated database per test, so no truncation is needed), `conn` (superuser asyncpg), `world` (`:79-81`; tenants a, b, public, eval; `world.eval["tenant"] == EVAL_TENANT_ID`), `valkey` (`:84-104`), `new_database`.
- `rls_support`: `session(database, role)` / `login` (`:25-39`, real logins), `principal(conn, tenant, ...)` (`:42-64`, transaction-local `app.*`), `denied`, `violates_rls`; `password(role)` from `tests/conftest.py`.
- A SQLAlchemy engine per role: `build_engine(Settings().model_copy(update={db_host, db_port, db_name, db_user, db_password}))`, as `test_llm_ledger.py:33-45`; URL form `_role_url`, `test_rls_roles.py:103`.
- `fa_worker` and `fa_eval`: the same helpers with that role name. Both need `app.tenant_id` to read `tenants` or a budget row; `fa_eval` must use the eval tenant.
- Kong stub that counts: `Model` (`test_chat.py:92-101`, `.requests`), `gateway_over(settings, handler, ledger, budget)` (`llm_gateway/support.py:254-265`; its default ledger is fake, so a real-budget test passes the real `Ledger`), `closed_port()` (`test_chat.py:214`), `running(..., env={"DB_PORT": ...})` for a dead database.

### 7. Docs

- `W/docs/testing.md`: new section before `## Race harness` (line 63):

  ```markdown
  ## Tenant budget

  A tenant starts with `monthly_budget_usd` = 0, so every answer is passages only. Until the seed
  exists (E4-T10), set a limit by SQL as the Postgres admin (`fa_app` may not, and FORCE RLS hides
  the row from `fa_owner`): `UPDATE tenants SET monthly_budget_usd = 4 WHERE id = '<tenant id>';`
  ```
- `W/docs/repo-layout.md:21`: replace "with its always-allow placeholder in `budget.py` (E2-T11)" by the per-tenant budget, and name `llm_gateway/ledger_export.py` (E2-T13).
- No change: `docs/ci.md` (no table or test-file list; `:133` only mentions the count guard), `README.md:146-151` (names 0001-0003, then the folder), `CLAUDE.md`. Grep: `grep -rnE 'always-allow|LLM_MONTHLY|llm_ledger|\b000[1-9]\b|test_[a-z_]+\.py' W --include='*.md'`.

## For the plan

- Files: `0010_tenant_budgets.py` (new), `src/db/rls.py`, `src/main.py`, `src/config.py`, `.env.example`, `docker-compose.yml`, `test_migrations.py`, `check_compose.sh`, `check_image.sh`, `test_v3_schema.py`, `rls_support.py`, `test_leak_matrix.py`, `test_rls_roles.py`, `test_chat.py`, the 10 importers of section 4, `test_settings.py`, `test_service_gate.py`, `docs/testing.md`, `docs/repo-layout.md`.
- Shell pins (`check_compose.sh`, `check_image.sh`) do not run in pytest; miss one and only CI shows it.
- D20 top-up: call it on `deps.budget` in the pipeline and only when the worst case is over the reserved amount. In the gateway it would hit the real budget with no reservation in `model=None` chat tests, and `chat_pipeline/test_budget_calls.py:57` pins the reserved amounts.
- Keep `FakeBudget` as the chat-test default: `test_shutdown_waits_for_turns` counts "settle" in `calls`; `test_chat.py:576,752` assert `calls == []`.
- `ledger_export` sits in `llm_gateway`, so `unit/test_import_rules.py` forbids importing `retrieval` internals; copy the boto3 client pattern of `retrieval/embeddings.py:80-86`.
- Coverage: the gate fails a changed `src` file missing from `coverage.xml`; test `ledger_export` in-process, not only by subprocess.
- `mtd` needs no database but `Settings()` still requires `DB_*` and `KONG_LLM_API_KEY`.

## Decisions

- One restrictive FOR ALL pin, `eval` only, on the two budget tables. Arch 05 line 68 says "every policy pinned to the dedicated `eval` tenant plus `public` reads"; `public` budget reads are not needed, so this is stricter.
- `llm_ledger` insert for `fa_eval` is pinned to the `eval` tenant. Arch 05 line 70 says of `llm_ledger` that "a runtime role with the grant reads and inserts all rows"; line 68 and ticket line 28 ("Every `fa_eval` policy, writes included, is also pinned to the `eval` tenant") win. So the E5 eval runner must bind the eval `tenant_id`, or its ledger rows are refused. `llm_ledger_read` stays as is.
- `OWNER TO fa_owner` in the migration.
- The `llm_ledger (turn_id)` index comes from the research goal; the ticket does not name it.
- `Decimal` for the new setting (ASSUMPTION: money is `Decimal` in `budget.py`).

## Unverified

- The real budget code does not exist: the green run covers schema, policies, grants and the test edits, not that chat tests pass with a real `Budget` (mainly `model=None` retry paths).
- Unit tests, `check_compose.sh` and `check_image.sh` were not run; the config, import and service-gate points are from reading code.
- The `seed` UPDATE with `monthly_budget_usd = 100` was not run.
- The non-superuser RDS admin is only simulated (`test_non_superuser_admin_migrates_up_and_down` passed in the green run); no real RDS.
- `P/budget-races.out` is not a result: an earlier reader of this part ran a sibling's `run.sh` that had overwritten mine, and it wrote a failed run there. That script also removes container `t13-sql-pg`. The sibling's results are under `P/sql-races/`. My runner is `P/migration/run.sh`.
