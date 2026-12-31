verdict: PASS
sha: ec04a01b138c597d6c45a56a48b73b9213804267
| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/chat_pipeline/store.py:91 (run at :370) | carried over, file unchanged: `_TOUCH` writes the transaction start time | `updated_at` can move back by at most one save's lifetime | optional: `GREATEST(updated_at, now())` |
| note | backend/src/conversations.py:224-227 | carried over: feedback reads, then writes, no lock | a delete between them leaves one hidden row of the caller's own | none needed |
| note | backend/migrations/versions/0009_conversation_routes.py:29 | carried over: `ADD UNIQUE` fails over duplicate feedback rows | no code on master writes feedback, so no such data | none needed |

No new finding on ec04a01.

## New evidence (ec04a01)

`git diff --stat 03373ea ec04a01`:
```
 backend/src/api/edge.py                         | 13 +++++++++++++
 backend/tests/integration/test_conversations.py | 10 +++++++++-
 backend/tests/unit/test_conversation_schemas.py | 12 +++++++++---
 backend/tests/unit/test_edge.py                 | 11 +++++++++++
 4 files changed, 42 insertions(+), 4 deletions(-)
```
backend/migrations, backend/src/conversations.py, backend/src/chat_pipeline, backend/src/auth and backend/src/db are unchanged (`git diff --quiet` on those paths succeeds). The database part is the one passed at 03373ea, so its probes were not repeated.

### Integration files (worktree, `--slot integration`, real Postgres)
`test_conversations.py test_chat.py tests/test_migrations.py test_v3_schema.py test_leak_matrix.py`, `-m integration -rs`: `71 passed in 51.83s`, no skip line. (`test_migrations.py` is in `backend/tests/`, not `tests/integration/`.)

### Copy of ec04a01 (`git archive`, imports checked to come from the copy)
| run | change in the copy | result |
|---|---|---|
| A | `_no_store` and its call removed from edge.py | `2 failed`: test_me at :162 `assert None == 'no-store'` (200); test_other_user_404 at :322 `assert None == 'no-store'` (404) |
| B | extra policy `ON conversations FOR SELECT TO fa_app USING (tenant matches AND current_setting('app.role') = 'admin')` | `1 failed`: colleague passes, then the admin gets `200 == 404` with the owner's conversation in the body |
| C | same policy, admin caller skipped | `1 passed` |

So the new admin caller is a real admin in the database session (the policy fires only on `app.role = 'admin'`), and only that case catches this break. `_ONE` and `_EXISTS` filter by tenant only, so RLS alone keeps the admin out.

### Real HTTP (uvicorn on 127.0.0.1, the same app and middleware, real Postgres as in the tests)
| request | status | Cache-Control |
|---|---|---|
| GET /v1/me | 200 | no-store |
| GET /v1/conversations | 200 | no-store |
| GET /v1/conversations/{c} | 200 | no-store |
| GET /v1/conversations/{c}/messages | 200 | no-store |
| POST /v1/messages/{m}/feedback | 204 (0 bytes) | no-store |
| DELETE /v1/conversations/{c} | 204 (0 bytes) | no-store |
| GET the deleted conversation | 404 | no-store |

The caller identity is the test helper's (no real token), and Kong and the compose `api` container were not in the path.

### Cleanup
Worktree `git status --porcelain` empty before and after; nothing written in it. Own compose project `e2t17-dbrev2` (so no other reviewer's stack could be torn down): containers, network and both volumes removed by the make trap, image `e2t17-dbrev2-migrate` removed; a search of `ps -a`, `network ls`, `volume ls` and `images` for that name finds 0. Nothing else was touched. The copy and scripts are in the session scratchpad.

### Not checked
Unit tests (including the new ones in test_edge.py and test_conversation_schemas.py), lint, types, `check_compose.sh`, and `no-store` on streamed `/v1/chat` answers over real HTTP: outside this lens, not run.

## Earlier report (03373ea)

verdict: PASS
sha: 03373eaa5dc77f638a5fecece755f71d7858b096
| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/chat_pipeline/store.py:91 (run at :370) | `_TOUCH` writes `now()`, which is the start of the save's transaction, not the time of the write | The save that starts first and writes last moves `updated_at` back: newer committed `updated=28.180822`, then the older one left `updated=27.873517` (0.3 s hold added by the probe). The list order can be off by at most one save's lifetime (2 s limit). No row is lost. | optional: `SET updated_at = GREATEST(updated_at, now())` |
| note | backend/src/conversations.py:224-227 | feedback reads its target, then writes; no lock between | A delete that commits between the two: delete 204, feedback 204, row `(1, None)` stored on the deleted conversation. It is the caller's own row and no route shows it. | none needed |
| note | backend/migrations/versions/0009_conversation_routes.py:29 | `ADD UNIQUE` cannot be added over duplicate rows | A 0008 database with two feedback rows of one (user, message): `UniqueViolationError ... feedback_tenant_id_user_id_message_id_key`, version stays `0008`. No code on origin/master writes feedback (`git grep -i "insert into feedback"` over src, migrations, scripts: no hit), so no such data exists. | none needed |

## Checked and fine

Real Postgres (pgvector 0.8.5-pg17), stack of `make test-integration` through `worktree.py --slot integration`. Probes used the real `TurnStore.save` (inside `bounded(..., STORE_LIMIT_S=2.0)`), `delete_conversation` and `send_feedback`, logged in as `fa_app`, one connection per actor. Probes and mutations ran in a temp copy of the same sha.

### Integration files (run in the worktree)
`test_conversations.py test_chat.py test_migrations.py test_v3_schema.py test_leak_matrix.py`, `-m integration`: `71 passed in 48.21s`.

### (a) two saves of one conversation
- Interleaving: pid 567 and pid 568 both inserted both messages and stopped before `_TOUCH`. 568 updated (rowcount 1). 567 waited: `('fa_app','Lock','transactionid','ShareLock','UPDATE conversations SET updated_at = now() ...')`. 568 committed, then 567 updated (rowcount 1).
- No deadlock: the message inserts take only a key-share lock on the conversation row, which the update does not conflict with.
- `ok after 0.536s`, `ok after 0.530s`, of which 0.5 s is a sleep the probe added while holding the lock.
- End: `messages=4 outbox=2 seq0 done=2`, `updated` moved from `25.517012` to `25.522491`.
- No gate: 2, 10 and 30 saves at once, none failed, slowest 0.014 s, 0.139 s, 0.278 s. After: `messages=88 outbox=44 done=44`; `pg_stat_database.deadlocks = 0`.

### (b) delete before, during, after a save
| case | interleaving | end state | reads by the owner |
|---|---|---|---|
| before | open_turn, delete 204, save ok 0.007 s | messages=2, outbox=1, done, deleted set | get and messages NOT_FOUND, not listed, `seq0_status=None` |
| during | save has inserted, delete returns 204 in 0.014 s without waiting (`save done=False`), save ok | messages=2, outbox=1, done, `deleted=28.961546` kept, `updated=28.949635` | same |
| after | save, delete 204 | same shape | same; second delete NOT_FOUND |

The rows written into a deleted conversation, and its outbox row, are the recorded choice in plan.md "Decisions".

### (c) one waits on the other
- Delete on an open save (save holds the row after `_TOUCH`): delete waited on `UPDATE conversations SET deleted_at = now()`, `delete done=False`. Release: save ok, delete 204, deleted set, reads NOT_FOUND.
- Save on an open delete (held 0.3 s before commit): save waited on `_TOUCH`; `ok after 0.325s`; `deleted_at` kept, messages=2.
- Delete held 2.6 s (artificial; the real delete is one update and a commit): `TimeoutError after 2.002s`, messages=0, outbox=0, seq0 `running`, delete committed, 0 sessions left idle in transaction or waiting.
- Two deletes at once: the second waited, then `NOT_FOUND`; the first 204.

### (d) two feedback upserts on one message
- Second insert waited on the first (`INSERT INTO feedback ...`, ShareLock on the transaction). Both 204, one row `(-1, 'second')`: the last wins.
- 30 at once: all 204, one row.

### Other users, as fa_app
Owner control: `_LIST` 2 rows with the target, `_ONE` 1, `_EXISTS` 1, `_MESSAGES` 2, `_FEEDBACK_TARGET` 1, `_HAS_CONVERSATION` 1, `_STATUS` 1.

Strangers: (1) `app.role=admin`, same tenant; (2) plain user of tenant B with `:t`=B; (3) the same with `:t`=A. B's user has the same user uuid as the owner (seeded), so the tenant alone separates them.

| statement | all three strangers |
|---|---|
| `_LIST` | the target is never included (0 rows; B with own `:t` sees 1 row, its own) |
| `_ONE` (with its title subquery), `_EXISTS`, `_MESSAGES`, `_FEEDBACK_TARGET`, `_HAS_CONVERSATION`, `_STATUS` | 0 rows |
| `_DELETE` | 0 rows returned |
| `_TOUCH` | rowcount=0 |
| `_UPSERT` with own user_id, and with the owner's user_id | `new row violates row-level security policy for table "feedback"` |

Owner's conversation `(updated_at, deleted_at)` and feedback rows were unchanged afterwards: `True`. `_DISPLAY_NAME` is run with the caller's own id only; for the admin it returned the admin's own (null) name.

### Migration 0009
- 0008 with 50 conversations, 100 messages, 50 feedback, 1 user: upgrade to 0009 keeps the counts; `messages` is not rewritten (same filenode); one distinct `created_at`, none null.
- Before and after: grants 239 = 239, column grants 7 = 7, policies 47 = 47, RLS flags 22 = 22. No table without forced RLS. So no new grant.
- Downgrade to 0008: schema dump equal, same snapshot, same counts. Up again: dump equal to the first upgrade, same counts.
- `alembic heads`: `['0009 (head)']`. `git diff --stat` shows one new revision file and no merged one changed.
- Old code on the new schema: `store.py` of origin/master ran `open_turn`, `save`, `replay` on 0009: messages=2, outbox=1, done, 2 events replayed.
- No new foreign key, no new table, no `chunks` read, no model or network call inside a transaction (the redactor runs before the first query, conversations.py).

### Plans (fa_app, 25,004 conversations, 150,010 messages, ANALYZE)
- `_LIST`, first page and at offset 4000: `Index Scan Backward using conversations_list_idx`, with tenant, user and the `ROW(updated_at, id) <` cursor all in the Index Cond; 0.27 ms and 0.18 ms. Title subquery uses `messages_conversation_idx`.
- `_MESSAGES`: `messages_conversation_idx` with `id >` in the Index Cond; 0.06 ms.

### Vacuity: code broken in the copy, the named test went red
| test | break | red result |
|---|---|---|
| test_me | `_DISPLAY_NAME` without the id test | `:176 assert 503 == 200` |
| test_list_pages | cursor ignores id; oldest first | `assert (20, 0) == (20, 5)`; `(20, 19) == (20, 5)` |
| test_message_pages | `id >=`; order by created_at, role | `(50, 4) == (50, 3)`; `ValueError: too many values to unpack` |
| test_messages_after_turn | steps keep the `start` events | `:283` steps lists differ |
| test_other_user_404 | no `_EXISTS` check; delete never 404 | `assert 200 == 404`; `204 == 404` |
| test_soft_delete | each `deleted_at` filter removed (list/get, messages, feedback target, chat, delete); delete not committed | all six red (`200 == 404`, `204 == 404`, chat streams, id still listed) |
| test_feedback_upsert | `DO NOTHING`; comment not redacted; feedback on a question; redactor error swallowed | `1 == -1`; phone number stored; `204 == 404`; `204 == 503` |
| test_query_plans | each of the three indexes not created | `AssertionError: ('<index name>', ...)` |
| test_delete_during_turn | `_STATUS` without `deleted_at`; `_TOUCH` also clears `deleted_at` | `TimeoutError` at `:902`; `assert None is not None` at `:910` |
| test_conversation_routes_roundtrip_with_rows | downgrade keeps `steps`; `created_at` without default | schema dumps differ `:366`; upgrade fails `:359` |

Read only: test_soft_delete "message rows stay" is held by `assert count(*) == rows` (fa_app has no DELETE grant, so it was not broken).

One first try at test_me stayed green (`ORDER BY display_name LIMIT 1` happens to return the caller's "Ada" before "Colleague"); the plain removal above is red. Not a test gap worth a change.

### Guards
Schema columns, unique keys, nullable and defaults in test_v3_schema.py and `HEAD = "0009"` are updated and green. Arch 05 5.3 does not list the new columns yet; plan.md records that as a sage follow-up.

### Cleanup
`git status --porcelain` of the worktree: empty. `docker ps -a`, `network ls`, `volume ls`: nothing named `e2-t17`. The temp folder is in ~/.Trash. No image was built or removed (compose reused the ticket's existing `sde-e2-t17-it-*` image; the tests migrate their own databases from source).

## Not checked
- Migration under live traffic -> not run. It is one transaction with plain `CREATE INDEX` and `ALTER TABLE`, so writes wait; the `shortcut:` comment says so and no live environment exists.
- A save cancelled while its COMMIT is already in flight, then retried -> not forced. Read only: the fixed message ids make the retry hit the primary key.
- A resume (GET events) already open when the delete commits -> read only: `turn_stream.py:123` calls `replay`, which has no `deleted_at` filter; only a request authorised before the delete reaches it.
- Feedback join plan with many feedback rows -> not measured (seq scan on a 4-row table).
- `check_compose.sh`, `check_image.sh`, unit tests, lint, types -> outside this lens, not run.
