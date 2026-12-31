# E2-T13 How KongTransport and Ledger make every possibly-billed call a committed row or a known-missing one

W = `context/.runtime/sde/worktrees/E2-T13`. Probe output: `research/probe/gaps/run.out` (one run, 2026-12-31: host venv httpx 0.28.1, Kong 3.9.5 image of `kong/Dockerfile`, pgvector 0.8.5-pg17).

## Answer

- **H2 holds, with three changes.** (a) 502/503/504 costs 0 only when the **ALB** made it (`server: awselb/...`); Kong's own 502 and 504 carry the same headers whether or not OpenAI got the request. (b) Settle must read the missing amount **before** it runs the ledger SUM. (c) Add one zero case: a 5xx with `x-kong-response-latency` (Kong answered without proxying, for example DNS failure).
- **H3 holds.** Drain 1.0 s inside the 2.0 s settle limit; shutdown drain 1.0 s (74 < 75 s); semaphore of `DB_POOL_SIZE` permits. `command_timeout` is not needed here.
- **H4 holds**, and no merged test pins today's drop. Current callers cannot produce a bad value.
- **Provider 5xx after forwarding: an estimate, not 0.**

### The rule (one place, in `_send`)

Before `http.send`, file an entry `turn_id -> call -> bound_usd`. Remove it only when (1) the row is committed, or (2) the outcome is on this allowlist:

- `httpx.ConnectError`, `ConnectTimeout`, `PoolTimeout`
- status not 2xx and below 500 (includes local 413, Kong 401/404/413/429, provider 429)
- status >= 500 with header `x-kong-response-latency`
- status 502, 503 or 504 with header `server` starting `awselb/`

Everything else stays. Unknown means billed. A failed append turns the entry into `Decimal("Infinity")` (whole reservation).

`bound_usd = cost_usd("openai", model, n, 0, n, out)`, `n = len(request.content)`, `out = body max_completion_tokens`, else 0 for embeddings, else `answer_max_completion_tokens`. Use the same function as H6's reservation and top-up.

No `turn_id` (or one that does not parse): no entry.

### Outcome table (post_json and stream)

Cost "bound" means settle counts `min(amount - ledger sum, sum of bounds)`. "whole" means `amount - ledger sum`. New unit tests go in `W/backend/tests/llm_gateway/test_transport_ledger.py` and assert `missing_usd(TURN)`:
- Z = `::test_unbilled_outcomes_leave_nothing` (ticket: `::test_unreached_and_429_cost_zero`)
- K = `::test_billable_outcomes_stay_missing` (ticket: `::test_settle_usage_missing`)
- C = `::test_cancel_points_stay_missing`
- R = `::test_committed_row_closes_entry`

| outcome | may be billed | row or entry | cost | test |
|---|---|---|---|---|
| `ConnectError` (refused, DNS, TLS) | no | entry removed | 0 | Z |
| `ConnectTimeout` | no | removed | 0 | Z |
| `PoolTimeout` | no | removed | 0 | Z |
| `ReadTimeout` | yes | stays | bound | K |
| `WriteTimeout` | unknown | stays | bound | K |
| `ReadError` (RST, early close: measured) | yes | stays | bound | K |
| `WriteError` (httpcore swallows it and reads the reply) | unknown | stays | bound | K |
| `RemoteProtocolError` (close with no reply, cut body: measured) | yes | stays | bound | K |
| `DecodingError` (bad gzip on post_json) | yes | stays | bound | K |
| `LocalProtocolError` (not sent: measured) | no | stays (over-count; our headers are fixed) | bound | K |
| `ProxyError`, `UnsupportedProtocol`, `TooManyRedirects` | unreachable (`trust_env=False`, validated URL, no redirects) | stays by default | bound | K (default branch) |
| base classes `TransportError`, `NetworkError`, `ProtocolError`, `TimeoutException`, `RequestError`, `HTTPError` | unknown | stays by default | bound | K |
| `CloseError` | row already recorded (`transport.py:168-171`) | unchanged | row | existing `test_close_failure_still_appends` |
| `HTTPStatusError` | from `raise_for_status`, after the status rule | per status | per status | Z, K |
| `InvalidURL`, `CookieConflict` | no (raised at `build_request`, before filing) | none | 0 | Z |
| `StreamError` family (`StreamConsumed`, `StreamClosed`, `ResponseNotRead`, `RequestNotRead`) | after 2xx headers | stream `finally` writes the row | row | R |
| 1xx, 3xx, 4xx (400, 401, 403, 404, 408, 413, 422, 429) | no | removed | 0 | Z |
| local 413 (`transport.py:293-294`) | not sent | none | 0 | Z |
| 500/503 with `x-kong-response-latency` | no | removed | 0 | Z |
| 502/503/504 with `server: awselb/...` | ticket says no | removed | 0 | Z |
| provider 5xx through Kong (`via`, provider's `server`) | may be | stays | bound | K |
| Kong 502 (upstream closed, or refused) and 504 (read timeout) | may be | stays | bound | K |
| any other 5xx | unknown | stays | bound | K |
| 2xx with `usage` | yes | row; entry removed on commit | real | R |
| 2xx, no `usage` | yes | E2-T7 estimated row (bytes/3); removed on commit | row | existing `test_post_json_without_usage_is_estimated` |
| 2xx, bad JSON (post_json) | yes | estimated row, `ValueError` raised | row | existing, case `reply_not_json` |
| 2xx stream cut or unreadable chunk | yes | estimated row from `finally` | row | existing `test_interrupted_stream_upper_bound` |
| post_json body cut (no response object) | yes | stays | bound | K |
| embeddings route, upstream body cut: Kong answers **200** with its own error body (measured) | yes | estimated row (no `usage`) | row | same as "2xx, no usage" |
| cancel before the entry is filed (no await between filing and `send`) | no, not sent | none | 0 | C |
| cancel during connect | no | stays (over-count) | bound | C |
| cancel after send / while awaiting headers | yes | stays | bound | C |
| cancel in the body, post_json | yes | stays | bound | C |
| cancel in the body, stream | yes | estimated row from `finally` | row | existing `test_cancel_while_reading_keeps_one_row` |
| cancel in the ledger wait | yes | write task goes on; removed on commit | real | existing `test_cancel_during_append_keeps_one_row` + R |

### Provider 5xx against "internal ALB 502, 503 or 504 before any byte"

One answer: **a 5xx that went through Kong's proxy is an estimate; only the ALB's own 502/503/504 is 0.** The client tells them apart by headers (measured for Kong, documented for the ALB):

| source | headers |
|---|---|
| provider error passed through | `via: 1.1 kong/3.9.5`, `x-kong-upstream-latency`, provider's `server` |
| Kong 502 (upstream closed after reading the request) | `server: kong/3.9.5`, `via`, `x-kong-upstream-latency` |
| Kong 502 (connection refused, nothing sent) | **identical to the line above, body included** |
| Kong 504 (read timeout) | the same shape |
| Kong 503 DNS, 401, 404, 429 | `server: kong/3.9.5`, `x-kong-response-latency`, no `via` |
| internal ALB | `server: awselb/2.0` (AWS default) |

Identify the ALB positively (`awselb/`), not by "no Kong header": if a header setting changes, the code over-counts, never under.

Cost of this choice: an OpenAI outage charges the tenant one bound per attempt (never above the reservation). The gateway's retry after a 500 also leaves one bound beside the real row.

Residual under-count, accepted because the ticket orders 0: the ALB also returns 502 when a Kong task closes the connection with a request outstanding (a crash mid-call). Its 504 includes "target did not respond before the idle timeout" (120 s), which no chat call reaches, as the client gives up first (0.35 s, 1.5 s, 5 s between reads).

### Interface for settle

```python
# KongTransport
async def drain(self, turn_id: UUID | None = None, *, limit_s: float) -> None   # None = every write
def missing_usd(self, turn_id: UUID) -> Decimal   # 0 = nothing; Decimal("Infinity") = an append failed
def forget(self, turn_id: UUID) -> None
```

State:
- `_writes: dict[asyncio.Task[None], str | None]` (task -> turn). Keeps `len(_writes)` and `gather(*_writes)` in the merged tests working.
- `_open: dict[str, dict[object, Decimal]]`. Key by `str(turn_id)`. Carry `(turn, object())` in `request.extensions`; do not key by the request, which would keep prompts in memory.
- `_slots = asyncio.Semaphore(settings.db_pool_size)`; in `_append`: `async with asyncio.timeout(LEDGER_WRITE_LIMIT_S), self._slots:`.
- After a commit or a failure, only change an entry whose turn is still in `_open` (never re-create after `forget`).

Settle order:
1. `await transport.drain(turn_id, limit_s=1.0)` before the transaction (no lock, no connection held).
2. Begin, lock the budget row, read the reservation (none: stop, forget).
3. `missing = transport.missing_usd(turn_id)`. Dead turn: `Decimal("Infinity")` instead.
4. `actual = SUM(ledger rows of turn_id)`, a later statement under READ COMMITTED (the default; `db/session.py` sets none).
5. `extra = min(amount - actual, missing)`; if > 0 insert the estimated row, add to `actual`; update `used_usd`.
6. After commit: `transport.forget(turn_id)`.

Traps:
- `missing` after the SUM can under-count: a write commits between the two and is in neither.
- REPEATABLE READ for settle does the same.
- `asyncio.wait` of an empty set raises `ValueError` (measured): return early.
- Use `asyncio.wait`, never `gather` or `wait_for`, which cancel the writes.
- `Decimal("Infinity").quantize(...)` raises: round after `min`.
- An abandoned or cancelled settle leaves reservation and entries; the dead-turn rule counts the whole amount.

### Rows that land after settle never cause an under-count

Each call is filed before it is sent and removed only after its commit. At step 3 a call is either still filed (counted by its bound, even if its row is also in the SUM: twice at worst) or removed (committed before step 3, so step 4's SUM sees it). Never zero times.

- A write pending at 1.0 s, or a stream abandoned after `STAGE_CANCEL_S` = 1 s (`pipeline.py:394-398`, no write yet): counted by bound. The late row adds to `llm_ledger` only; `used_usd` does not change. A later import or `mtd` sums estimate plus real: over.
- Two premises: (i) `bound_usd` >= real cost of the call; (ii) reservation >= sum of the bounds of the turn's calls (H6, other part). If (ii) fails, `min` caps at the reservation, as arch 09 9.5 says ("up to the amount"), and then a lost or late row above it is under-counted. H6 must hold.

### Lost-row cases: one answer and one test each

| # | case | answer | test |
|---|---|---|---|
| L1 | row still being written when settle sums | drain 1.0 s, then count the entry | `test_transport_ledger.py::test_drain_waits_then_leaves_pending` |
| L2 | write pending at process shutdown | `drain(limit_s=1.0)` in lifespan | `tests/test_lifespan.py::test_shutdown_drains_ledger_writes` |
| L3 | append fails or passes 5 s | entry = whole | ticket `::test_settle_failed_append` |
| L4 | frozen or locked database, writes pile up | cap; entry counts; if settle cannot run, dead turn | `::test_ledger_writes_are_capped` |
| L5 | no reply (timeout, drop, RST) | entry = bound | ticket `::test_settle_usage_missing` |
| L6 | cancel before headers (cache hit, 350 ms, 1,500 ms, turn deadline) | entry = bound | C |
| L7 | post_json body cut or cancelled | entry = bound | K / C |
| L8 | stream not closed at settle | entry = bound | `::test_open_stream_is_missing` |
| L9 | 5xx after forwarding | entry = bound | K |
| L10 | 2xx without usable `usage` | E2-T7 estimated row | existing `test_post_json_without_usage_is_estimated` |
| L11 | bad `tenant_id`, `turn_id` or `month` | row with NULL (month: current), one error line | `::test_bad_id_writes_row_with_null` |
| L12 | paid call with no `turn_id` (ingest, eval, judge callers, not built yet) | each caller reserves with its own uuid and passes it (ticket); nothing is filed without one | `::test_explicit_turn_id_is_filed` |
| L13 | process killed | dead turn, whole amount (H1 part) | ticket `::test_dead_turn` |
| L14 | call attempted after settle (abandoned stage, retry) | refused: `top_up`/`reserve` closed (H1); `emit` raises before a next paid stage (`pipeline.py:235-237`) | H1 part's closed-turn test |

L12 residual: a call with no turn that gets no reply leaves nothing anywhere. No such live caller exists on this branch.

### Pending-write cap and the frozen database

Pool: `pool_size=settings.db_pool_size` and `max_overflow=10` (`db/session.py:19-20`); `DB_POOL_SIZE=5` (`.env.example:20`, `.env.integration:20`, CI). Cap: `Semaphore(db_pool_size)` in `KongTransport`, so 10 connections always stay for requests. No new setting.

Measured, 40 writes, 5 s limit:

| fault | cap | command_timeout | connections held | other result |
|---|---|---|---|---|
| table locked | none | none | 15 | query on another table not answered in 3 s |
| table locked | 5 | none | 5 | same query 0.02 s |
| `docker pause` | none | none | 15 at 1 s; 5 still held at 7-25 s | freed on unpause, 0 rows |
| `docker pause` | 5 | none | 5 held at 7-25 s | freed on unpause, 0 rows |
| `docker pause` | none | 3 s | 0 at 7 s | next write ok |
| `docker pause` | 5 | 3 s | 0 at 7 s | **next write `InterfaceError`** |

In the pause run only the 5 warm connections stayed stuck; E2-T7 measured all 15 held past 90 s (`E2-T7/review.md` notes 4 and 5). The cap bounds that at 5.

**`command_timeout` is not needed for E2-T13; it stays with `E2-T11-frozen-database-limits.md`.** It does free connections, but it is engine-wide and left a broken pooled connection in one run, so it wants `pool_pre_ping` decided with it. Without it, permits stay held while a connection is stuck; later writes then fail at 5 s, are logged, and count as whole. Over-count, never under.

### Shutdown

In `main.py`, inside `async with build_http_client()`, right after the `if turns:` block (ends line 125), before `tracer.shutdown()` (128) and `dispose_engine` (129):

`await transport.drain(limit_s=SHUTDOWN_DRAIN_S)` with `SHUTDOWN_DRAIN_S = 1.0`.

Sum: `TURN_DEADLINE_S` 60 + grace 4 + cancel 9 + drain 1 = **74 s < 75 s** (`docker-compose.yml:194`). It leaves 1 s for tracer, pool and Valkey close in the worst case. A write lost there was already counted by settle's estimate, so no budget loss. Add the constant to the sum in `tests/chat_pipeline/test_turn_limits.py:199`.

### H4

Binders:
- `pipeline.py:348-349`: `tenant_id=str(principal.tenant_id)`, `turn_id=str(turn.turn_id)`
- `pipeline.py:456`: `budget_month=reservation.month.isoformat()` (in the stages task; the ledger calls inherit it)
- `auth/principal.py:130-134`: `tenant_id` as str for the request's logs
- `gateway.py:73-75`: passes `UUID` objects; month comes from the contextvar

All come from `UUID` and `date` objects, so a bad value needs a new caller. Today's drop: `transport.py:257-259` raises inside the `try`, so the whole row is lost. Change: parse each field on its own; on `ValueError` pass `None` and log `ledger_bad_id` with `field=` only. `month=None` already becomes the current UTC month in SQL (`meter.py:21`). Note: a row with NULL `turn_id` is in `mtd` and export totals but not in that turn's `used_usd`.

Merged tests: none pins the drop (no bad id or month in `test_transport_ledger.py` or `tests/integration/test_llm_ledger.py`). Those that pin log lines, all stay green: `test_transport_ledger.py:193-194` (`ledger_usage_missing`), `:237-245` (`ledger_append_failed` fields, no text), `:270-271` (`TimeoutError`). `:202-221` pins the month handling and stays green.

### Merged tests in `backend/tests/llm_gateway` that break

The design above breaks none (same constructor and method shapes). The ticket's "remove the always-allow class" breaks:

- `support.py:261-265` (`gateway_over`, so most gateway tests)
- `test_budget.py:9,20-29`
- `test_transport_ledger.py:26,144,184`
- `test_retry.py:12,238`
- `test_retry_top_up.py:10,22`
- `test_cassettes.py:10,95`

Cheapest fix: move the small class into `tests/llm_gateway/support.py`; keep only the `turn_amount_usd` assert in `test_budget.py` if the function stays. Outside this folder: `tests/chat_pipeline/test_refusals.py:9,45`, `test_sse_order.py:10,35`, `test_verify_gate.py:14,103`, `tests/integration/test_llm_gateway_stub_kong.py:10,44`.

## Evidence

- `W/backend/src/llm_gateway/transport.py:142` `_writes: set[asyncio.Task[None]]`, no drain; `:167-174` stream records only when `response.is_success`; `:192-201` post_json records only past `raise_for_status`; `:249` 5 s limit; `:273-295` `_send`.
- `W/backend/src/chat_pipeline/pipeline.py:76` `STORE_LIMIT_S = 2.0`; `:370-371` settle runs under `bounded`; `:487-488` a cache hit cancels retrieval, the embed with it.
- `W/backend/src/retrieval/embeddings.py:130` 350 ms; `rerank.py:139` 1,500 ms. httpx default 5 s: installed `httpx/_config.py:246` `Timeout(timeout=5.0)`; `build_http_client` sets none.
- httpx classes: installed `httpx-0.28.1/_exceptions.py:74-353`. httpcore 1.0.9 raises `ConnectError`/`ConnectTimeout` only from `connect_tcp`, `connect_unix`, `start_tls` (`_backends/anyio.py:55-141`); `_async/http11.py:89` swallows `WriteError`.
- run.out: refused, `ConnectTimeout`, `LocalProtocolError`, `InvalidURL`, `PoolTimeout` never reached the server; close and cut gave `RemoteProtocolError`, RST and early close `ReadError`.
- Kong 3.9.1 source, `kong/runloop/handler.lua` `header_filter.after`: upstream and proxy latency and `Via` under `if ctx.KONG_PROXIED`, response latency in the `else`. https://raw.githubusercontent.com/Kong/kong/3.9.1/kong/runloop/handler.lua (3.9.5 behaviour matched in run.out).
- ALB header: "disable the `server:awselb/2.0` header ... `routing.http.response.server.enabled` ... The default value is `true`." https://docs.aws.amazon.com/elasticloadbalancing/latest/application/header-modification.html (read 2026-12-31).
- ALB causes: 502 "The target closed the connection with a TCP RST or a TCP FIN while the load balancer had an outstanding request to the target"; 503 "no registered targets"; 504 includes "the target did not respond before the idle timeout period elapsed". https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-troubleshooting.html
- `arch/deep-dive/04-components-and-responsibilities.md:18` internal ALB "Idle timeout 120 s".
- `arch/deep-dive/09-observability.md` 9.5 Settle step 2: "Estimate only when the provider may have billed ... add an `estimated` ledger row for the missing part, up to the amount."
- `W/backend/migrations/versions/0003_roles_rls.py:239-240`: `llm_ledger` policies for `fa_app` are `true`, so the append needs no `app.tenant_id`.

## For the plan

Files:
- `llm_gateway/transport.py`: entries, rule, `drain`/`missing_usd`/`forget`, semaphore, per-field id parsing.
- `llm_gateway/meter.py`: `bound_usd(model, body_bytes, max_out)`, shared with H6.
- `llm_gateway/budget.py`: takes the transport; settle order above. An import inside `llm_gateway` is allowed by `tests/unit/test_import_rules.py`.
- `main.py`: build the budget with `app.state.db` and `transport`; `SHUTDOWN_DRAIN_S`.
- Tests: `test_transport_ledger.py`, `tests/test_lifespan.py`, `tests/chat_pipeline/test_turn_limits.py:199`, the always-allow users above.

Do not change the E2-T7 `bytes/3` row formula: merged tests pin it (`test_transport_ledger.py:109-111`).

## Decisions

1. 5xx through Kong's proxy is an estimate; only Kong-not-proxied and ALB-made 502/503/504 are 0.
2. The ALB is recognised by `server: awselb/`; E7 must keep `routing.http.response.server.enabled` at `true` (if false: over-count).
3. Allowlist for zero; everything unknown is counted.
4. Failed append = whole reservation; pending or unanswered call = its bound.
5. Cap = `DB_POOL_SIZE`, no new setting; no `command_timeout` in this ticket.
6. Drain 1.0 s in settle and 1.0 s at shutdown.

## Unverified

- Whether OpenAI bills a 5xx, a timed-out or a cancelled request. Treated as billed.
- ALB behaviour and header: AWS docs only, no ALB run.
- That body bytes bound the billed input tokens (hidden tokens): H6 and E9-T1.
- A network partition without RST (only `docker pause` and a table lock were run); each probe ran once.
- `command_timeout` broken-connection result: seen in one of two runs, cause not traced.
- The duration of `tracer.shutdown()` and pool close inside the 1 s margin; no SIGTERM run.
- The design itself is not implemented or run.
