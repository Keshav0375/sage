# E2-T17 migration 0009 and the SQL of the six routes (schema, SQL, indexes, migration tests)

Short names: `W/` = `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T17/`,
`P/` = `/Users/keshav/Projects/sage/.epic/finadvisor/E2-llm-gateway/E2-T17/research/probe/`.
All measurements: PostgreSQL 17.10 (`pgvector/pgvector:0.8.5-pg17`, container removed afterwards),
the real Alembic chain, `fa_app` under FORCE RLS. Outputs are in `P/out/`.

## Answer
- Migration 0009 is below. It is expand only, rewrites no table, upgrades and downgrades on 500,190
  messages, and the schema after downgrade equals the 0008 schema.
- Sort messages by `id` alone. `created_at` is not in the key.
- Add three indexes: `messages (tenant_id, conversation_id, id)`, `messages (tenant_id, turn_id)`,
  and a partial `conversations (tenant_id, user_id, updated_at, id) WHERE deleted_at IS NULL`.
- One pin the ticket does not name goes red: `test_leak_matrix.py:138` (second feedback row for the
  same user and message).
- An old image runs on 0009. A new image fails on 0008. An image rollback across 0009 needs no
  downgrade.

### Migration (`W/backend/migrations/versions/0009_conversation_routes.py`; copy in `P/`)
```python
"""Conversation routes: soft delete, message time and steps, display name, one feedback row per
user and message, and the read indexes (arch 05 5.3, ADR-081, E2-T17).

Expand only, so the previous api image runs on this schema. The downgrade loses `deleted_at`
(deleted conversations show again), `steps`, `created_at` and `display_name`.

Revision ID: 0009
Revises: 0008
"""

from __future__ import annotations

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE conversations ADD COLUMN deleted_at timestamptz")
    # now() is not volatile: PostgreSQL stores it once and rewrites no row.
    op.execute(
        "ALTER TABLE messages ADD COLUMN created_at timestamptz NOT NULL DEFAULT now(), "
        "ADD COLUMN steps jsonb"
    )
    op.execute("ALTER TABLE users ADD COLUMN display_name text")
    op.execute("ALTER TABLE feedback ADD UNIQUE (tenant_id, user_id, message_id)")
    # shortcut: plain CREATE INDEX blocks writes until commit; use CONCURRENTLY once a live
    # environment holds enough rows for that to matter.
    op.execute(
        "CREATE INDEX messages_conversation_idx ON messages (tenant_id, conversation_id, id)"
    )
    op.execute("CREATE INDEX messages_turn_idx ON messages (tenant_id, turn_id)")
    op.execute(
        "CREATE INDEX conversations_list_idx ON conversations (tenant_id, user_id, updated_at, id) "
        "WHERE deleted_at IS NULL"
    )


def downgrade() -> None:
    op.execute("DROP INDEX conversations_list_idx")
    op.execute("DROP INDEX messages_turn_idx")
    op.execute("DROP INDEX messages_conversation_idx")
    op.execute("ALTER TABLE feedback DROP CONSTRAINT feedback_tenant_id_user_id_message_id_key")
    op.execute("ALTER TABLE users DROP COLUMN display_name")
    op.execute("ALTER TABLE messages DROP COLUMN steps, DROP COLUMN created_at")
    op.execute("ALTER TABLE conversations DROP COLUMN deleted_at")
```
No grant and no policy: the 0003 grants are table-level (`W/backend/migrations/versions/0003_roles_rls.py:77-80`).

### SQL (measured text is `P/queries.py`)
Conversation list. `n` = 21. First page: `at = datetime(9999, 12, 31, tzinfo=UTC)`,
`id = UUID(int=2**128 - 1)`, so one statement serves both pages (no `OR cursor IS NULL`).
```sql
SELECT c.id,
    COALESCE(c.title, (SELECT left(m.content, 80) FROM messages m
        WHERE m.tenant_id = c.tenant_id AND m.conversation_id = c.id AND m.role = 'user'
        ORDER BY m.id LIMIT 1)) AS title,
    c.created_at, c.updated_at
FROM conversations c
WHERE c.tenant_id = :t AND c.deleted_at IS NULL
    AND (c.updated_at, c.id) < (CAST(:at AS timestamptz), CAST(:id AS uuid))
ORDER BY c.updated_at DESC, c.id DESC LIMIT :n
```
One conversation (the title expression is the first-user-message title): the same `SELECT ... FROM
conversations c`, then `WHERE c.tenant_id = :t AND c.id = :c AND c.deleted_at IS NULL`.

Conversation exists (replaces `_HAS_CONVERSATION`; used by chat and by the messages route for 404):
```sql
SELECT 1 FROM conversations WHERE tenant_id = :t AND id = :c AND deleted_at IS NULL
```
Messages page. `n` = 51, first page `after = UUID(int=0)`. Run the exists statement first.
RLS on `feedback` keeps the join to the caller's own row, and the UNIQUE makes it at most one.
```sql
SELECT m.id, m.turn_id, m.role, m.content, m.status, m.citations, m.refusal_code,
    m.retrieval_degraded, m.steps, m.created_at, f.score AS feedback_score
FROM messages m
LEFT JOIN feedback f ON f.tenant_id = m.tenant_id AND f.message_id = m.id
WHERE m.tenant_id = :t AND m.conversation_id = :c AND m.id > CAST(:after AS uuid)
ORDER BY m.id LIMIT :n
```
Soft delete (no row returned = 404, also for a second delete):
```sql
UPDATE conversations SET deleted_at = now()
WHERE tenant_id = :t AND id = :c AND deleted_at IS NULL RETURNING id
```
Message lookup for feedback (no row = 404):
```sql
SELECT 1 FROM messages m
JOIN conversations c ON c.tenant_id = m.tenant_id AND c.id = m.conversation_id
WHERE m.tenant_id = :t AND m.id = :m AND m.role = 'assistant' AND c.deleted_at IS NULL
```
Feedback upsert:
```sql
INSERT INTO feedback (tenant_id, id, message_id, user_id, score, comment)
VALUES (:t, :id, :m, :u, :score, :comment)
ON CONFLICT (tenant_id, user_id, message_id)
DO UPDATE SET score = EXCLUDED.score, comment = EXCLUDED.comment
```
display_name, and the `updated_at` touch:
```sql
SELECT display_name FROM users WHERE tenant_id = :t AND id = :u
UPDATE conversations SET updated_at = now() WHERE tenant_id = :t AND id = :c
```
History (`store.py:58-65`) and replay (`_SAVED`, `store.py:85-91`): SQL unchanged.

## Evidence

### Sort key
- `W/backend/src/ids.py:27-41`: 48 bits of ms, 80 random bits, monotonic inside one process.
  `W/backend/src/chat_pipeline/pipeline.py:294-295` makes the question id, then the answer id.
- Measured (`out/13`): two processes, 20,000 ids each: each increasing; PostgreSQL `ORDER BY id`
  equals the ULID string order; the merged order never goes back in ms. Inside one ms the two
  processes interleave (35 switches). A question still sorts before its own answer (same process).
  Two turns of one conversation opened in the same ms on two processes can interleave q, q, a, a.
- Both rows of one saved turn have the same `created_at` (`out/13`, "share created_at [1]"), and all
  500,190 rows older than the migration have one `created_at` (`out/08`:
  `distinct_created_at = 1`). So `created_at` cannot order a turn or old rows; `id` does both.
- Sorting by `created_at` would order turns by save time, not by ask time, and would differ from the
  history read (`store.py:62,64`).
- Fixture ids are `uuid4` (`W/backend/tests/integration/test_v3_schema.py:443`): their order is
  random. Order tests must use `new_id` (decision D7). The page walk with `new_id` ids passed.

### Cursor
`out/13`, 28 rows of which 25 share one `updated_at`: page sizes 1, 3, 20 give every row once, in
`ORDER BY` order. A cursor cut to milliseconds saw 1 of 28. A turn between two page reads moves its
row to the top: an unread row is skipped by that walk, a read row is not repeated, both show on a new
page 1. The messages cursor has the same small case: a turn still in flight while a later turn is
already saved gets an older id and is missed until a refetch (from the design, not run).

### RLS, upsert, delete (`out/13`, 48 PASS, 0 FAIL)
- Another user (same tenant and another tenant): not in the list; one and page empty; delete returns
  no row and `deleted_at` stays null; feedback lookup empty.
- Upsert by another user, with their own or the victim's `user_id`: `42501 new row violates
  row-level security policy for table "feedback"`; no row written.
- Upsert 1 then -1: one row, -1. Two parallel posts: the second blocks, then one row with its score.
- https://www.postgresql.org/docs/17/sql-createpolicy.html: with ON CONFLICT DO UPDATE "an error is
  thrown (the `INSERT` is _never_ silently avoided)".

### Leakproof (why RLS still allows the indexes)
`out/03`: `uuid_eq`, `uuid_lt`, `uuid_gt`, `texteq`, `timestamptz_eq`, `timestamp_lt` are leakproof.
https://www.postgresql.org/docs/17/ddl-rowsecurity.html: leakproof functions "may" run "ahead of the
row-security check". Direct proof: the `fa_app` plan of the list has
`Index Cond: tenant_id = $1 AND user_id = current_setting(..) AND ROW(updated_at, id) < ROW($2, $3)`
(`out/23`, `out/24`). So no `WHERE user_id` is needed.

### EXPLAIN (ANALYZE, BUFFERS): one tenant, 1,000 users, 50,000 conversations, 500,190 messages
Execution ms, custom / generic plan. Before = 0008 (`out/21`), after = 0009 (`out/23`).

| Statement | Before | Before: access | After | After: index |
|---|---|---|---|---|
| history | 177 / 137 | `messages_pkey` on tenant only, 499,990 rows filtered | 0.076 / 0.050 | `messages_conversation_idx`, `messages_turn_idx` |
| replay | 117 / 105 | Seq Scan `messages` | 0.017 / 0.019 | `turn_events_pkey`, `messages_turn_idx` |
| messages first page | 131 / 99 | `messages_pkey`, 499,990 filtered | 0.118 / 0.120 | `messages_conversation_idx`, `feedback_..._message_id_key` |
| messages next page | 36 / 67 | `messages_pkey` | 0.109 / 0.120 | same |
| list, user with 2,000 | 192 / 183 | Seq Scan `conversations` + title scans | 0.074 / 0.067 | `conversations_list_idx`, `messages_conversation_idx` |
| list next page | 198 / 180 | same | 0.068 / 0.072 | same |
| list, user with ~49 | 173 / 165 | same | 0.071 / 0.069 | same |
| one conversation | 60 / 61 | title read scans `messages` | 0.015 / 0.017 | `conversations_pkey`, `messages_conversation_idx` |

Delete, touch, exists, feedback lookup, upsert, display_name: primary keys, under 0.06 ms (`out/23`).

### Does the list need its own index? Yes (`out/24`, messages indexes present)
| list_idx | user with 2,000 | user with ~49 | plan |
|---|---|---|---|
| none | 13.0 / 9.5 | 7.6 / 8.7 | Seq Scan of all 50,000 tenant rows, grows with the tenant |
| full | 0.098 / 0.099 | 0.074 / 0.075 | backward index scan, 21 rows |
| full, half of the user's rows deleted | 0.253 / 0.217 | - | 1,001 rows filtered |
| partial, same data | 0.091 / 0.086 | - | 21 rows |

Sizes (`out/08`): `messages_conversation_idx` 32 MB, `messages_turn_idx` 16 MB, list 3.8 MB.

### Proving the index in a repo test without flaking (`out/15`, `P/tiny.py`)
- 8 messages after ANALYZE, default planner: Seq Scan. So the default planner is not safe.
- `SET LOCAL enable_seqscan = off`: the intended index is chosen at 8 and at 20,000 messages, with
  and without ANALYZE.
- With the three indexes dropped the plans use `messages_pkey` / `conversations_pkey`, so an
  assertion on the index name goes red (checking only "no Seq Scan" would not).

### Locks and rewrite (`out/06`; `relfilenode` unchanged for every ALTER)
| Statement | Lock measured | Rewrite | Time |
|---|---|---|---|
| ADD `deleted_at` | ACCESS EXCLUSIVE conversations | no | 0.3 ms |
| ADD `created_at`, `steps` | ACCESS EXCLUSIVE messages | no (`atthasmissing = t`) | 0.5 ms |
| ADD `display_name` | ACCESS EXCLUSIVE users | no | 0.1 ms |
| ADD UNIQUE (5,000 rows) | ACCESS EXCLUSIVE + SHARE feedback | builds an index | 2 ms |
| CREATE INDEX x3 | SHARE on the table | no | 193, 123, 15 ms |
| DROP INDEX, DROP CONSTRAINT, DROP COLUMN | ACCESS EXCLUSIVE on the table | no | under 1 ms |

- https://www.postgresql.org/docs/17/sql-altertable.html: "An `ACCESS EXCLUSIVE` lock is acquired
  unless explicitly noted"; a non-volatile DEFAULT: "In neither case is a rewrite of the table
  required"; "The `DROP COLUMN` form does not physically remove the column".
- https://www.postgresql.org/docs/17/sql-createindex.html: a standard build locks against writes,
  others "can still read"; CONCURRENTLY cannot run in a transaction block.
- https://www.postgresql.org/docs/17/explicit-locking.html: locks are "held until the end of the
  transaction"; only ACCESS EXCLUSIVE blocks a plain SELECT. Alembic runs the upgrade in one
  transaction (`W/backend/migrations/env.py:21-24`), so reads of `messages` and `users` also wait
  until commit. `alembic upgrade` took 1.8 s in all on the 500k rows, Python start included
  (`out/08`).

### Duplicates before the UNIQUE
- No code writes feedback: in `W/backend/src` the word is only in `db/rls.py:41`.
- Measured (`out/14`): with a duplicate the upgrade fails `23505`, the version stays 0008 and no new
  column is left. A plain `DELETE` as `fa_owner` under FORCE RLS removes 0 rows.
- RLS does not hide rows from the constraint: "unique or primary key constraints ... always bypass
  row security" (ddl-rowsecurity).

### Up, down, old and new image
- `out/12`: downgrade exit 0, row counts unchanged (50,000 / 500,190 / 5,000 / 1,000),
  `SCHEMA AFTER DOWN EQUALS 0008`, upgrade again exit 0.
- Down loses: `deleted_at` (deleted conversations show again and accept chat), `steps`,
  `created_at` (a new upgrade gives all rows one new time), `display_name`. Feedback rows stay.
- Old code on 0009 (`out/25`): startup role and policy check, save, history, replay pass as
  `fa_app`; `created_at` defaults, `steps` null, `updated_at` not moved. It ignores `deleted_at`.
  Full suite on old code + 0009 + patched pins (`out/26`): 124 integration passed, 29 skipped;
  991 unit passed; ruff check and format pass.
- New SQL on 0008 (`out/22`): `UndefinedColumnError` for `deleted_at`, `steps`, `display_name`.
  Run migrate before the new api. An image rollback keeps the schema
  (`context/finadvisor/arch/deep-dive/15-images-and-rollback.md`, 15.5: "roll back the image, keep
  the schema"). A rollback past E2-T8 still needs `downgrade 0007`, which also undoes 0009.

## For the plan

### Files
- New `backend/migrations/versions/0009_conversation_routes.py` (above).
- `backend/src/chat_pipeline/store.py`:
  - `:49` `_HAS_CONVERSATION` gets `AND deleted_at IS NULL`.
  - `:56-57` drop both comments (no time column, shortcut: no index).
  - `:66-71` `_MESSAGE` gets column `steps` with `CAST(:steps AS jsonb)`; null for the user row.
  - `:310-369` `save`: run the touch inside `if turn.question is not None:`.
- Route SQL: use the texts above; `get_principal_session` does not commit
  (`W/backend/src/auth/principal.py:155-161`), so delete and upsert must `commit()`.
- `title` is null for a conversation with no saved message (a failed turn leaves one): schema
  `str | None`. A user row has `citations` NULL.

### Trap for the pipeline part
`open_turn` returns for a repeated key before it reaches `_HAS_CONVERSATION`
(`store.py:267-281`, `pipeline.py:303-304`), so a deleted conversation is replayed to the same key.
Fix: when the request names a `conversation_id`, run the exists statement first in that transaction.
`GET /v1/chat/{turn_id}/events` (`W/backend/src/api/chat.py:77-86`) also still replays a deleted
conversation's turn; the ticket does not list that route.

### Pins
| Path:line (under `W/`) | New value |
|---|---|
| `backend/tests/test_migrations.py:36` | `HEAD = "0009"` |
| `backend/tests/integration/test_v3_schema.py:50` | users add `display_name: text` |
| same `:111` | conversations add `deleted_at: TS` |
| same `:127` | messages add `created_at: TS`, `steps: jsonb` |
| same `:269` | feedback unique add `"(tenant_id, user_id, message_id)"` |
| same `:307` (NULLABLE) | add `conversations.deleted_at`, `messages.steps`, `users.display_name` |
| same `:334` (DEFAULTS) | add `"messages.created_at": "now()"` |
| `backend/tests/integration/test_leak_matrix.py:138-139` | the new feedback row points at the new message (code below) |
| `tests/compose/check_compose.sh:152,155` | `0009` |
| `backend/tests/docker/check_image.sh:139,140` | `0009` |
| `tests/compose/check_compose.sh:42-46,153-154` (D19) | 35432/39092/38000/36379/38100 -> e.g. 25432/25092/28000/26379/27100 |
| same `:158-162,166` (D19) | 45432/49092/48000/46379/48100 -> e.g. 22432/22092/22000/22379/22100 |
| `backend/tests/test_service_gate.py:39-63` | add `"integration/test_conversations.py": <count>` |
| same `:33` | `test_migrations.py: 7`, change only if a test is added to that file |

No change needed (passed as is): `test_entrypoint.py:190` (its fake revision is also "0009"),
`test_rls_roles.py` (imports `HEAD`), `test_generations.py`, `rls_support.py`, `src/db/rls.py`,
`src/db/migration_guard.py`. No pin lists non-unique indexes.

`test_leak_matrix.py:138-139` (as run, `P/patch_pins.py`):
```python
        rows = {table: row_for(table, a) for table in (*SUBJECT_TABLES, "outbox")}
        # One feedback row per user and message (0009): the new row points at the new message.
        rows["feedback"]["message_id"] = rows["messages"]["id"]
        for table, row in rows.items():
            await db.execute(*insert_sql(table, row))
```

### Tests for schema and SQL
- Up and down with rows: at 0008 insert a conversation, a message and a feedback row; upgrade;
  assert the rows stay, `created_at` is set and `steps` is null; downgrade 0008; `_dump` equals the
  0008 dump (same shape as `test_answer_cache_dropped_and_roundtrip`,
  `test_migrations.py:319-335`).
- Index proof: as `fa_app` with the five `app.*` settings plus `enable_seqscan = off`,
  `PREPARE` the store's own SQL, `plan_cache_mode = force_generic_plan`,
  `EXPLAIN (FORMAT JSON) EXECUTE`, collect `Index Name`. Assert: history has
  `messages_conversation_idx`; replay `messages_turn_idx`; page `messages_conversation_idx`; list
  `conversations_list_idx` and `messages_conversation_idx`. Do not assert the second history index
  or the feedback index: they differ with statistics.

## Decisions
1. Order and cursor of messages: `id` only; index `(tenant_id, conversation_id, id)` (D19 first form).
2. Add `(tenant_id, turn_id)` for replay.
3. List index partial on `deleted_at IS NULL`; deleted rows are never removed, so they pile up.
4. No dedupe: no writer exists, and a duplicate fails the migration cleanly. If one is ever needed it
   must be `NO FORCE`, delete, `FORCE`, as in `0007:22-25` (not run here).
5. No backfill of `created_at`: old rows show the migration time (ASSUMPTION: no deployed data).
6. Plain `CREATE INDEX`, as 0008 did; the arch names no CONCURRENTLY rule in the files searched.
7. An image rollback across 0009 does not downgrade.

## Unverified
- `test_chat.py` and other Valkey/Kafka tests on 0009: skipped here (29); PR CI runs them.
- `check_compose.sh`, `check_image.sh` not run; the proposed ports were not tried.
- The `_MESSAGE` insert with `steps` was not run.
- Migration under live traffic (lock wait, deadlock; no `lock_timeout` is set) not run. Concurrent
  saves of one conversation with the touch not run (by the documented lock modes a non-key update
  does not conflict with the FK share lock).
- RDS (pgvector 0.8.1 per arch 05 5.1) not tried. Times are from a laptop with a warm cache.
- Write cost of the indexes (the `updated_at` update now touches an index) not measured.
- Clock skew between two api tasks not measured. Git history of other refs not searched for a
  feedback writer.
