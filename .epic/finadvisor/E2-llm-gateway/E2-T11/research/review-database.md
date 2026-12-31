verdict: PASS
sha: 1622d86b08928ace29048b39b1056befc4c14bb1

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/chat_pipeline/store.py:57-64 (_HISTORY), :85-91 (_SAVED); called from pipeline.py:420 | No index serves `messages` by `conversation_id` or `turn_id`; the `shortcut:` comment says so. Arch names no such index and the ticket adds no migration, so this is not a "fix". | As fa_app with 500,251 messages in one tenant, `EXPLAIN ANALYZE` shows `Seq Scan on messages` in both. History for a brand-new conversation took 484 ms (500,254 rows removed by filter), `_SAVED` took 145 ms. History runs on every turn, also the first one of a new conversation. | With the next migration (E2-T17): index `messages (tenant_id, conversation_id, id)` and `(tenant_id, turn_id)`. |
| note | backend/src/chat_pipeline/pipeline.py:771-778; store.py:271-330 | `save` is safe to repeat but reports failure: the retry after a committed save raises. | fa_app, `save` committed with the reply lost, then `save` again: `UniqueViolationError messages_pkey`. End state is right (user + assistant, 1 outbox row, seq 0 `done`), but the pipeline logs `turn_save_failed` and returns before `answer_cache.put`. | `ON CONFLICT (tenant_id, id) DO NOTHING` on `_MESSAGE` and skip the outbox insert when it inserted nothing, or treat that violation as saved. |
| note | backend/src/db/session.py:14-24 (not changed by this ticket) | The engine has no `pool_pre_ping`. | fa_app, idle pooled backends terminated: the first statement after it raised `ConnectionDoesNotExistError`, the next ones passed. After a Postgres restart one turn can get 503. | `pool_pre_ping=True`, or leave it. |

No blocker and no fix.

## How it was run
Copy of the tree (`git archive HEAD`) in scratchpad, probe file `backend/tests/integration/test_zz_probe.py`, Postgres 17 migrated from empty by the compose `migrate` job, project `fa-e2t11-rev-db`, ports 47410-47414. Store, app and pool logged in as `fa_app` (`current_user=fa_app, rolsuper=f, rolbypassrls=f`). `test_chat.py` + `test_retrieval_sql.py`: 37 passed.

Note for the factory: the given command does not work as written. `worktree.py run` sets `POSTGRES_HOST_PORT` and the other ports in the shell, which beats `--env-file`, so Postgres came up on 22113 while the tests looked at 47410. It worked with `-- env POSTGRES_HOST_PORT=47410 KAFKA_HOST_PORT=47411 API_HOST_PORT=47412 VALKEY_HOST_PORT=47413 KONG_LLM_HOST_PORT=47414 make ...`.

## Checked and fine

### Scopes (rows each one saw or wrote, tenant A's turn and conversation; tenant B's fixture uses the same user id as A's owner)
| query | owner | peer (same tenant) | tenant B | no `app.tenant_id` |
|---|---|---|---|---|
| seq0_status / _STATUS | `done` | None / [] | None / [] | raises |
| replay / _SAVED | answer | None / [] | None / [] | raises |
| context / _HISTORY | question, answer | [] | [] | raises |
| _EXISTING | 1 row | [] | [] | raises |
| _HAS_CONVERSATION; open_turn on A's conversation | 1; opened | []; NOT_FOUND, no row | []; NOT_FOUND, no row | raises |
| _TENANTS(A) | 1 | 1 (own tenant) | [] | raises |
| _PATCH_SEQ0 | 1 row | 0 rows | 0 rows | raises |
| _SEQ0, _NEW_CONVERSATION with A's owner id | written | RLS refusal | RLS refusal | raises |
| _MESSAGE into A's conversation | written | RLS refusal on `messages` | RLS refusal | raises |
| _OUTBOX for tenant A | written | written | RLS refusal | raises |
| save() of A's turn | written | RLS refusal, 0 rows, seq 0 unchanged | same | - |
| save() with no question (patch only) | patched | 0 rows | 0 rows | - |
| source_meta | row | row (tenant document, same tier) | {} | raises |
| cited_chunks | found | found | None | raises |

- "raises" is `invalid input syntax for type uuid: ""`: the statement fails and returns no row.
- The owner check of `turn_events`, `conversations` and `messages` comes from RLS (`user_id = app.user_id`, `messages` through its conversation), since the SQL has only tenant predicates. `_OUTBOX` is tenant-only by policy; `save` stops at the first `messages` insert before it reaches it.
- Peer calling `open_turn` with the owner's turn_id raised `NoResultFound`. Not reachable: `turn_id` is uuid5 of tenant, user and key.

### Time and state
- `SOURCE_META` carries both predicates on `chunks` (retriever.py, subquery `c`) and on `document_versions`; `answer_cache._CHUNKS` carries both on `chunks`.
- `as_of` 2019: nothing. 2021-06-01, between versions: `doc_version` v1 (superseded, valid then). 2022-01-01 and 2025: v2.
- Version covering `as_of` quarantined: the passage's own version is sent (ticket: "if none, send the passage's"), also when that one is the quarantined only version. `cited_chunks` still finds those chunks: chunks have no quarantine status, both as designed.
- Chunk with closed `system_range`: absent from both at every date.
- Compared with probe-data.md: the shipped `SOURCE_META`, seq 0, conversation and outbox SQL match what was probed; `_MESSAGE` adds `refusal_code`.

### Concurrency (equal key, two sessions)
| case | result | seq 0 | new conversations |
|---|---|---|---|
| same body | one new, one replay | 1 | 1 |
| other body | one new, one `IDEMPOTENCY_KEY_REUSED` | 1, first hash | 1 |
| first rolls back (404), second same body | second waits, then `NOT_FOUND` | 0 | 0 |
| first rolls back, second other body, valid | second waits, then inserts | 1, second hash | 1 |
| both unknown conversation | both `NOT_FOUND` | 0 | 0 |
- `save` twice, two at once, and retried after a lost reply: one user and one assistant row, one outbox row, seq 0 `done`.
- A lone surrogate would make `save` fail (`DataError`), but `parser.py:94` rejects it before release.

### Pool (DB_POOL_SIZE=5, max_overflow=10, real Retriever, real lifespan)
- 40 parallel turns: 0 connections checked out while all 40 waited in embed, again in rerank, again in the gateway. All 40 ended 200 with `done`, 80 messages, peak 15, 0 after. No deadlock.
- 40 parallel cache hits with a retriever holding a connection mid-query: 40 `done`, peak 15, 0 after, no deadlock.
- Most per turn: open_turn 1; checking (context) 1; searching 1, or 2 on a cache hit (retrieval plus `cited_chunks`, measured peak 2); deciding (source_meta) 1; answering 0; save 1. No path holds one connection while it waits for a second.
- No transaction around a model call: `retriever.retrieve` embeds before its first statement, rerank runs after the retrieval session closed, the gateway call has no session.

### Cancel, kill, dispose
- `save` cancelled while blocked on a table lock: 0 checked out, no row. Cancelled twice: 0 checked out (the server backend stayed `active` until the lock went).
- Cache hit cancelling a retrieval mid-query: 0 checked out after.
- `pg_terminate_backend` mid-save: error raised, 0 checked out, the next `save` worked.
- `docker kill` of Postgres with 15 transactions in flight and 5 waiting: errors raised, 0 checked out; `save` and `open_turn` while down raised; reads worked after restart.
- `dispose_engine`: 0 fa_app backends, 0 checked in.

### Skill probes
| probe | result |
|---|---|
| Migration applies | from empty: yes. From origin/master with rows: does not apply, no new revision |
| Single head, no rewrite | `git diff --stat origin/master -- backend/migrations` empty |
| Old code still runs; RLS on; policies match; grants minimal; composite keys | do not apply: no schema, policy or grant change. Every new statement ran as fa_app under the existing grants |
| Cross-tenant, unset settings | tables above |
| Time filter | above |
| Index use | first note |
| Concurrency | above |
| Connection held | none found |
| Guards updated | `test_chat.py` ran; the integration count in `test_service_gate.py` is left to the code part |

### Cleanup
`git status --porcelain` of the worktree is empty. No container or volume of `fa-e2t11-rev-db` is left; its `migrate` image was removed.

## Not checked
- Peak with the background ledger writes of a real transport: the fakes make no ledger write. Each is its own short session, outside the turn's count.
- A frozen (paused) Postgres, and the 2 s `_bounded` abandon against one.
- The HNSW plan at real size: the retrieval SQL change only adds `distance` to the select list; `test_retrieval_sql.py` passed.
- Budget tables (E2-T13), dead-turn job (E4-T7), `conversations.updated_at` and new message columns (E2-T17): out of scope.
- Code, security and AI behaviour: other parts. 50 ms Valkey `xadd` timeouts appeared under 40 parallel turns (they cost resume only); not examined.
