verdict: PASS
sha: ef723512d291f7a60e81caa75391911c730f0680

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| - | - | no new finding in 88d58d9..ef72351 (the three notes below carry over) | - | - |

## Diff
`git diff 88d58d9 --stat`:
```
 backend/tests/conftest.py              | 3 +++
 backend/tests/integration/conftest.py  | 7 ++++---
 backend/tests/integration/test_chat.py | 8 +++++++-
 3 files changed, 14 insertions(+), 4 deletions(-)
```
Nothing under `backend/src` or `backend/migrations` changed (`git diff 88d58d9 --stat -- backend/src backend/migrations` is empty). So no migration, grant, policy, SQL or database limit changed. The one commit is test code only.

## Checked and fine (by reading; no container started)
- `set_env` alters no database setting of the app under test. The `DB_*` values (`backend/tests/integration/test_chat.py:246-252`) are unchanged lines. The added lines 257-260 patch only `src.cache.valkey._CONNECT_TIMEOUT_S` and `src.main.build_valkey`, whose two callers are the Valkey clients (`backend/src/main.py:88`, `:92`). `DB_POOL_SIZE`, `DB_CONNECT_TIMEOUT_S` and `DB_STATEMENT_TIMEOUT_MS` (`backend/src/config.py:100-102`, statement timeout applied at `backend/src/db/session.py:22`) are neither set nor patched by the commit.
- No database assertion in `test_chat.py` depends on the Valkey limit for what it expects. Rows are written through `TurnStore` on Postgres; the assertions read them with `conn` (`check_saved`, `messages`, `seq0`, `counts`), and the commit changes none of them. A slow Valkey call that ran past the old 50 ms could make a test take a fallback path (cache miss, replay from rows) and fail; 1 s removes that flake and does not change the expected rows.
- `test_db_down` (`test_chat.py:552-568`): the database is still a closed port (`env` at 561); 503, no model call and `counts(conn) == rows` mean the same.
- `test_valkey_stopped` (`test_chat.py:793-818`): Valkey is a closed port, so the connect is refused whatever the limit; `check_saved` still proves the save without Valkey, and `valkey_error` is still asserted.
- `running` (`test_chat.py:298-317`) is unchanged: same `set_env`, lifespan and `finish`.
- The `< 6` s bounds of `test_shutdown_waits_for_turns` (`test_chat.py:899`, `:914`) are unchanged. They are not database assertions; a healthy Valkey does not reach the 1 s limit.

## Not checked
- The integration tests at ef72351: not run here (no container, by instruction); the code part runs them.
- The CI flake itself and the 1 s value on a runner: not this lens.

## Carried over from 88d58d9
The line numbers in `backend/src` still hold, because nothing there changed. The first table and evidence below are the earlier report, unchanged except for heading levels; "HEAD" in it means 88d58d9.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/main.py:130, backend/src/db/session.py:28-32 (added by E2-T11, not by the fix) | `dispose_engine` has no time limit. SQLAlchemy 2.0.49 closes an idle asyncpg connection with `close()` and no timeout. | Measured: Postgres paused, 1 or 5 idle pooled connections (the normal state): dispose not done after 60 s; lifespan exit with no running turn not done after 100 s, done right after the unpause. The process then ends only by SIGKILL at `stop_grace_period` 75 s. The "at most TURN_DEADLINE_S + 13 s" bound does not hold in this case. No row is lost. | `await bounded(dispose_engine(app.state.db), set(), 2.0)`. |
| note | backend/src/chat_pipeline/store.py `open_turn` (`_limited(insert())`) | An `open_turn` whose COMMIT lands after its 503 leaves a conversation with no message and a seq 0 row `running` that no turn will finish. | Measured: the client retries the retryable 503 with the same key and body and gets 200, then `error UPSTREAM_INTERRUPTED` after 30.1 s; a second such retry did the same after 30.0 s. A new key works at once. No second conversation for the key. This is what the ticket orders for a dead producer; E4-T7 marks the row. | None now. |
| note | backend/src/db/session.py:14-24 (engine, unchanged by the fix) | An abandoned call on an established connection keeps it until the server answers; there is no client-side `command_timeout`. | Measured: 15 in-flight calls abandoned on a paused Postgres: checked out 15, still 15 after 30 more s; each new POST and resume gets 503 after 10.0 s; all freed at the unpause. By reading: on a silent network loss they stay until TCP gives up. | Later, if wanted: `command_timeout` in `connect_args`. |

No blocker and no fix. Nothing left behind after an unpause: no lock, no open transaction, no leaked connection.

#### What changed since 1622d86
`git diff --stat 1622d86..HEAD`: 8 files, 390+, 92-: `chat_pipeline/pipeline.py`, `chat_pipeline/store.py`, `main.py`, and tests (`chat_pipeline/support.py`, `test_cache_rules.py`, `test_turn_limits.py`, `integration/test_chat.py`, `unit/test_chat_route.py`). No file outside the fix changed. No migration, RLS, grant or `src/db` change. No SQL statement text changed (by reading the diff); `seq0_status` and `replay` now read through `_row` with the same `_tx` scope. The first review's results carry over.

#### Checked and fine (all measured unless marked)
Setup: copy of HEAD (`git archive`), Postgres 17 of compose project `e2t11r2-db` (ports 47520-47524), app logged in as `fa_app`, `DB_POOL_SIZE=5` (+10 overflow), real `Retriever`, fake model, `docker pause` / `unpause`.

- `test_chat.py` at HEAD: 19 passed.
- Abandon matrix, `open_turn`, `context`, `retrieve`, `save`, `replay`, `seq0_status`, frozen before the call (idle pooled connection; new connection), before statement 1, 2, 3 and at COMMIT, abandoned after 1 s through `bounded`:
  - idle or in-flight connection: 1 checked out per call until the unpause;
  - new connection needed: 0 (the cancelled connect frees itself);
  - after the unpause, every case: 0 checked out, no task alive, no `fa_app` session `idle in transaction`, no lock (`pg_stat_activity`, `pg_locks`; a control with one open session did show it).
- Tenant settings: after matrix and after pool exhaustion, `current_setting('app.tenant_id', true)` on 15 checkouts outside a transaction is NULL. By reading, `set_config(..., true)` is transaction-local (`auth/principal.py`).
- Pool used up (15 held): POST 503 `UNAVAILABLE` in 10.0 s, resume 503 in 10.0 s, a checkout with no store limit fails at 30.0 s (pool timeout). After the unpause: 0 checked out, and a new turn ends `done` in 0.03 s.
- Three whole turns frozen at `reserve`, `TURN_DEADLINE_S=5`: each stream ends `error UPSTREAM_INTERRUPTED` at 10.0 s; 3 connections checked out and 3 `_stages` tasks alive while paused; 0 and 0 after the unpause; seq 0 stays `running` (the save never reached the server).
- Late `open_turn` commit: 503 at 10.0 s; after the unpause +1 conversation, +1 seq 0 `running`, +0 messages. Same key, other body: 409 at once. New key: `done` at once.
- Late `save` commit, unpause after the turn ended, and unpause at 2.6 s during the retry: 1 user row, 1 assistant row, 1 outbox row, seq 0 `done`; the same key replays `meta`, `delta`/`citation` x2, `done` with no new row.
- `dispose_engine` with 15 abandoned calls and no idle connection: 0.0 s. With idle connections: see the first note. A bare `asyncpg` `close(timeout=2)` on the paused server returns in 2.0 s.
- Lifespan exit with one frozen turn and no idle connection, `TURN_DEADLINE_S=3`: 7.0 s, no task left, 0 checked out, no session after the unpause (the second cancel leaves nothing).

#### Not checked
- A network partition that drops packets (only `docker pause`).
- The connections of the real ledger writes and of the auth lookup (`auth/principal.py` `_load`): fakes and a dependency override here; neither is in the fix.
- A frozen Valkey: not this lens.
- The skill's migration, RLS, grant, cross-tenant, time-filter and index probes were not run again: no schema or SQL change since 1622d86.

#### Cleanup
Compose project `e2t11r2-db` removed with its volume and `migrate` image. `git status --short` of the worktree is empty. The probe copy stays in its `mktemp` folder.
