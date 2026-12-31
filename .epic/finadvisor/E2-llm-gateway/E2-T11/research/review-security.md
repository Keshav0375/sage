verdict: PASS
sha: ef723512d291f7a60e81caa75391911c730f0680

Short security review of the one commit since 88d58d9 (ef72351). No blocker, no fix, no new note. Test code only.

`git diff 88d58d9 --stat`:

```
 backend/tests/conftest.py              | 3 +++
 backend/tests/integration/conftest.py  | 7 ++++---
 backend/tests/integration/test_chat.py | 8 +++++++-
 3 files changed, 14 insertions(+), 4 deletions(-)
```

Nothing changed under backend/src, compose files, .github (workflows), Dockerfiles, lock files or .env files. No production limit, secret or exposure changed.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| (none new; the one carried note is below) | | | | |

## Checked and fine

- Production limits: backend/src/cache/valkey.py still has `_CONNECT_TIMEOUT_S = 0.05` and `socket_timeout_s: float = 0.05`; backend/src/main.py:88 and :92 are as before.
- Can production reach 1 s: no. `grep -rn VALKEY_TEST_TIMEOUT_S` finds it only under backend/tests (conftest.py:56, integration/conftest.py:95-96, integration/test_chat.py:258-259), none in backend/src. The overrides are `monkeypatch.setattr` in a test process, undone after each test. No env key or setting was added.
- XREAD limit: by reading, the keyword at main.py:92 overrides the `functools.partial` default, so the stream client keeps `STREAM_SOCKET_TIMEOUT_S`; its connect limit is 1 s in these tests only.
- URL or password in output (by reading): the new lines print, log and assert nothing. The fixture's failure text is still `Valkey not reachable: <exception class name>` (integration/conftest.py, `require_service("Valkey", False, type(exc).__name__)`), and the unset case says `VALKEY_URL is not set`. The `partial` holds only the function and a float. `settings.valkey_url` stays a `SecretStr`.
- gitleaks `git --log-opts=88d58d9..HEAD --config .gitleaks.toml --redact`: 1 commit, no leaks.
- No container started, nothing written in the worktree, `git status --short` there is empty.

## Not checked

- No test run: the goal is a diff review, and a run needs containers. The integration tests at ef72351 are not claimed as passed by this lens.
- pip-audit, npm audit, trivy: not run (lock files and Dockerfiles unchanged).

## Carried over from 88d58d9

The verdict there was PASS. The text below describes 88d58d9; no backend/src file changed since, so its findings on the code stand. Its test runs were not repeated at ef72351.

Second security review (attempt 2). No blocker, no fix, one note. Base origin/master c6484e5. Paths are under backend/.

### Changed since the first review

`git diff --stat 1622d86..HEAD` (commits 2e63e7f, 88d58d9):

```
 backend/src/chat_pipeline/pipeline.py           |  92 ++++++++--------
 backend/src/chat_pipeline/store.py              | 113 ++++++++++++-------
 backend/src/main.py                             |   4 +-
 backend/tests/chat_pipeline/support.py          |  21 +++-
 backend/tests/chat_pipeline/test_cache_rules.py |  29 +++++
 backend/tests/chat_pipeline/test_turn_limits.py | 139 +++++++++++++++++++++++-
 backend/tests/integration/test_chat.py          |  18 +++
 backend/tests/unit/test_chat_route.py           |  66 ++++++++++-
 8 files changed, 390 insertions(+), 92 deletions(-)
```

No file outside the fix changed: api, sse, turn_stream, config, db, migrations, compose, .env files and lock files are as at 1622d86. In main.py only the two shutdown constants moved. The first review's results for the unchanged parts carry over (identity, injection, outbound, exposure, secrets in output, dependencies, redactor, route errors). Its path and request-id notes are follow-up 6 and its 422 note is N7; none is raised again.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | src/chat_pipeline/store.py:223 | no test holds `read_exception` | measured: with its body replaced by `pass`, 58 tests (chat_pipeline, test_chat_route, test_lifespan) stay green, while an abandoned task that raises late then makes asyncio log "Task exception was never retrieved" with the exception text. The code is right today | one test: a call that raises a marker after its limit; assert the marker is not in the log |

### Checked and fine

Probes ran on a `git archive` copy, own postgres and valkey (project e2t11r2-sec, ports 47410 and 47411). "Frozen" means `docker pause` of postgres.

- Late raise, measured: `context`, retrieval, `source_meta`, `save` (both tries), `settle`, `open_turn`, `seq0_status` and `replay` each swallowed the cancel, then raised `RuntimeError("MKEXC")` after being abandoned. No marker, no "never retrieved", no loop exception-handler call. The probe is sensitive: with `read_exception` neutered all 8 logged the marker.
- "Task was destroyed", measured on `bounded`: a loop closed with the abandoned task still pending logs the task repr (coroutine name, file, line, callbacks). A marker held in its argument and local did not appear. By reading, the stage and retrieval tasks have the same kind of repr (no arguments, no locals).
- Real frozen database, measured: question marker and passage text absent from stdout, stderr and the asyncio logger; no traceback, no "never retrieved", no "destroyed".
- 503 bodies, measured: a timed-out `open_turn` or `seq0_status` gives only `code UNAVAILABLE`, the fixed message, `request_id`, `retryable`. All 170 requests of each of 3 waves (150 POST, 20 resume) got 503 in 2.1 to 2.2 s. Timed-out `replay`: by the diff's `test_frozen_database` (run, green) it yields only the `UNAVAILABLE` error event.
- 404 rules: by reading, the SQL and the raise sites are the same, `ApiError` passes through `bounded`, and `seq0_status` returning no row or a null status is still 404. `tests/integration/test_chat.py` 19 passed (foreign and unknown turn and conversation included). 401 comes from the unchanged dependency before any store call. A timeout is the same 503 for any id, so it tells a stranger nothing.
- Owner check before Valkey: `resume` still calls `seq0_status` under RLS first (pipeline.py `resume`); `replay` keeps the principal-scoped transaction. An abandoned task holds its own `_Turn`, principal and session (by reading). `emit` raises once `done` or `error` is out, so it adds no event and reaches no next paid call; the diff's `test_stage_that_never_unwinds` (green) covers this for context, retrieval, `source_meta` and the gateway.
- Unbounded use, measured on the frozen database: `TurnStore._calls` rose to 170 per wave and was 0 as soon as the 503s were out; the pool peaked at its limit (5 + 10) and fell back to the one connection of the turn already running; task count went back to 4. It does not grow across waves. `deps.turns` got nothing from the new requests, because a turn starts only after `open_turn` returns. So one caller piles up at most (request rate x `DB_CONNECT_TIMEOUT_S`) tasks; request limits are E2-T14. The timed-out POSTs left no `running` row after unpause. `deps.turns` holds only the turns in flight at the freeze and their stage and store tasks.
- Real retriever, frozen at `reserve`, deadline 4 s, measured: `error UPSTREAM_INTERRUPTED` after 9.0 s, `settle` once, no rerank or model call; after unpause `deps.turns` and checked-out connections were 0.
- Tests run: the chat unit tests, test_chat_route and test_lifespan 58 passed; test_chat.py 19 passed.
- gitleaks `git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact`: 15 commits, no leaks.
- Containers, volume and network of e2t11r2-sec removed; worktree `git status --short` empty.

### Not checked

- A network that drops packets (no TCP reply at all); `docker pause` keeps the socket open.
- A frozen Valkey.
- Live Kong, OpenAI, Cognito.
- pip-audit and trivy: not run again (lock files and Dockerfiles unchanged since 1622d86).
- The full unit and integration suites: the code lens owns them.
