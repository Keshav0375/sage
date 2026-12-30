verdict: PASS
sha: f364af575964e6480a1cd5a08f2f843267bd0208

No blocker and no fix. No path in the diff puts prompt, passage, question, answer or key text in a log or the ledger. Four notes. Paths below are under backend/.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | src/llm_gateway/transport.py:218 (limit), :181 (tasks) | `LEDGER_WRITE_LIMIT_S` does not bound a write on an already open pooled connection when the database stops answering. asyncio cancels at 5 s, then session cleanup waits on the server. | Database stall (no outside actor needed): with Postgres frozen, 5 writes (the pool_size ones) were still pending with their connections checked out at t=90 s. They ended only after unpause. Overflow and still-connecting writes ended by 6 s. Stuck writes are capped at pool size plus overflow. | Correct the "up to 5 s" claim in E2-T7/research.md and decision.md, or bound the driver with an asyncpg `command_timeout` (not tried here). |
| note | src/llm_gateway/transport.py:181 | No cap on pending writes, and they use the request pool. | A lock or stall on `llm_ledger` alone, during a burst of asks: 40 writes took all 15 connections (pool 5 + 10) and an unrelated `select 1` waited 4.94 s. All writes ended at 5.05 s. | E2-T13 or E8 load test: cap in-flight writes below the pool size, or accept it. |
| note | src/llm_gateway/transport.py:41 | `request_id` falls back to the contextvar, which holds the client's `X-Request-Id` unchecked (src/observability/logging.py:43). | A signed-in browser sends a 9,000-character or free-text header and it is stored in `llm_ledger.request_id` (probe: 9,020 characters stored). No route calls the gateway today. E2-T16 (UUID only, else a new uuid4) closes it. | None here. E2-T16 must land before the chat route reaches users. |
| note | src/llm_gateway/transport.py:225-227 | A `tenant_id`, `turn_id` or `budget_month` that does not parse drops the whole row. | A later code bug that binds a bad value: the paid call succeeds and no spend is recorded (probe: 0 rows, `error: ValueError`). No user or model can set these three. | E2-T13 binds `budget_month` as `date.isoformat()` and tests it. |

## Where the ids come from

| id | source in this diff | set by a browser today | set by the model |
|---|---|---|---|
| tenant_id | `GatewayRequest.tenant_id` (gateway.py:70), else contextvar bound from the verified principal (src/auth/principal.py:128-132) | no: no header or body field is read | no |
| turn_id | `GatewayRequest.turn_id`, else contextvar. Nothing in src binds it yet | no: no route builds a GatewayRequest yet | no |
| request_id | `GatewayRequest.request_id`, else contextvar bound by `RequestContextMiddleware` from `X-Request-Id`, else uuid4 | yes, through the header (note 3) | no |
| budget_month | contextvar only. Nothing binds it until E2-T13, so SQL takes the UTC month | no | no |

`_ids` reads only arguments and contextvars, never the request body or the model's reply. `usage` is taken only from a `data:` line with `choices == []` (transport.py:96-104). Model text travels JSON-escaped inside `delta.content`, so it cannot forge that line.

## Bounds

- `_UsageTap`: `_tail` is reset above `MAX_SSE_LINE_BYTES` (1 MiB), so the peak is 1 MiB plus one decoded network chunk. `_usage` holds one parsed line. From the code, not measured.
- Pending writes: one per 2xx provider response. No explicit cap. Callers wait at most 0.1 s (measured 0.10 to 0.11 s for 40 calls, locked and frozen).
- Life with a locked table: 5.05 s. Life with a frozen database: notes 1 and 2.
- Pool: the writes share `build_engine`'s pool with requests (src/db/session.py). Nothing in src constructs `KongTransport` or `Ledger` yet, so no live path has this effect today.
- Shutdown: nothing drains `_writes`, so rows still pending are lost. decision.md already gives the drain to E2-T13 before settle.

## Checked and fine

Skill probes.

| probe | result |
|---|---|
| Secrets | `gitleaks git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact` (8.30.1): 2 commits, no leaks. All 7 `openai_*.json` cassettes read: hand-made, synthetic text ("Alpha.", "q one"), no real data, no `authorization`, `api-key`, `apikey`, `bearer` or `sk-`. No new env key. The loader refuses `authorization` and `api-key` on load and save. |
| Secret in output | The key is used only in the request header (transport.py `_send`). No log in the diff takes a request, response, body or exception text. |
| Identity spoofing | See "Where the ids come from". |
| Authorization | No new route. `llm_ledger` has no tenant policy on purpose (arch 05 5.4) and holds ids, counts and costs, apart from note 3. |
| Text leak | Log captures below. |
| Injection | `_APPEND` (meter.py:18) is a static statement with bound parameters. Migration 0007 is static SQL. The URL is the configured base plus a `Role` literal. |
| Outbound requests | No new host. `trust_env=False` unchanged. |
| Unbounded use | No new retry and no new paid call. Timeouts and pool: notes 1 and 2. Budget reservation belongs to E2-T13. A cancel or timeout before the full response writes no row (decision.md, E2-T13 estimates it). |
| Exposure | No compose port, path or security group change. check_compose.sh changes only the revision number. |
| CI trust | No workflow change. |
| Dependencies | Lock files unchanged, so pip-audit and npm audit do not apply. |
| Images | No Dockerfile change (check_image.sh changes only the revision number), so trivy does not apply. |

Log captures (real `configure_logging` JSON, marker text planted in question, passage, answer and errors; scripts outside the worktree). Every line also has `event`, `level`, `timestamp` and any bound contextvars.

| case | fields printed | marker text or key in the log |
|---|---|---|
| ledger raises `RuntimeError(marker)` | request_id, model, tokens_in, tokens_out, error="RuntimeError" | no |
| real SQLAlchemy `IntegrityError` from Postgres 16 with bound parameters (`build_engine`) | same, error="IntegrityError" | no. `str(exc)` did hold the marker (the database's "failing row" detail) even with `hide_parameters=True`, so logging only the class name is needed and is done |
| bad `tenant_id` or `budget_month` in contextvars | same, error="ValueError" | the bad value is printed because `merge_contextvars` adds every bound var to every line, not because the diff logs it. Only server code binds those keys |
| cut stream (`ReadError(marker)` mid-answer) | `ledger_usage_missing`: request_id, model, tokens_in=361, tokens_out=1200. Row estimated=true | no |
| unpriced model | `ledger_unpriced_model`: provider, model (from settings) | no |
| task exception nobody awaits | an `Exception` is caught inside `_append`. A `BaseException` subclass, planted on purpose, makes asyncio print "Task exception was never retrieved" with its message and traceback | yes, only for that planted class. The driver and SQLAlchemy errors seen here (IntegrityError, TimeoutError) are `Exception` and were logged by class name |

No SQLAlchemy or asyncpg stdlib log line at WARNING or above appeared in the locked or frozen runs.

Other: `REPLAY_STRICT=1 pytest tests/llm_gateway` 183 passed. `git status --porcelain` in the worktree is empty. Migration 0007 lifts FORCE RLS and restores it inside Alembic's transaction (migrations/env.py:21).

## Not checked

| check | why |
|---|---|
| Integration tests and migration 0007 on a migrated database | the integration slot is in use by the database review. The probes used a throwaway `postgres:16` container on 127.0.0.1:55977 with a hand-made `llm_ledger` table without RLS, not the pinned pg17 image. It is stopped and removed |
| Frozen database for longer than 90 s, or a real network partition | only `docker pause` was used |
| Real OpenAI or Kong | no key, no paid call. Cassettes are UNVERIFIED (hand-made) |

Probe scripts and output: /private/tmp/claude-501/s/498598513722/scratchpad/ (probe.py, probe.out, probe2.py, probe2.out).
