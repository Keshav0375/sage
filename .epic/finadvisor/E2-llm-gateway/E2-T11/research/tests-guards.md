# E2-T11 Test infrastructure, guards and pinned lists

All paths are relative to the worktree `context/.runtime/sde/worktrees/E2-T11/` unless absolute. `T/` = `backend/tests/`.
`V/` = `/Users/keshav/Library/Caches/pypoetry/virtualenvs/finadvisor-backend-lCjtSTVp-py3.12/lib/python3.12/site-packages/` (starlette 1.11.2 = lock, fastapi 0.136.1 = lock).

## Answer

### Existing tests that the ticket's change breaks (edit in the same commit)
| Test | Why |
|---|---|
| `T/test_lifespan.py:29-31` | `build.assert_called_once()` and `client.mock_calls == [call.aclose()]` fail when lifespan builds the second Valkey client (`socket_timeout_s=15`). |
| `T/unit/test_gate.py:80-81` `test_degraded_and_empty` | Asserts `gate([None]*7)` = `DEGRADED, answer=True`. With floor None the new branch returns `retrieval_only`. |
| `T/unit/test_rerank.py:427-428` | Same: `gate(fallback.passages, config)` asserted `(True, "DEGRADED")`. |
| `LLMGateway(...)` callers, only if the new budget argument has no default | `T/llm_gateway/support.py:257`, `test_cassettes.py:94`, `test_retry.py:189`, `test_transport_ledger.py:141,179`, `T/integration/test_llm_gateway_stub_kong.py:42`. Give it a default (`AlwaysAllowBudget`). |
| `T/llm_gateway/test_cassettes.py:83-84` | Only if a new `openai_*.json` is added: it asserts the exact set of names. |

### (a) Cassettes (`T/fixtures/cassettes/`, all hand-made, UNVERIFIED)
All answer cassettes: `POST http://localhost:8000/llm/answer` (= `Settings` default), labels only `S1`, `S2`, quotes `"q one"`, `"q two"`, sentences `"Alpha."`, `"Beta."`.

| File | Gateway events (`test_cassettes.py:49-76`) |
|---|---|
| `openai_answer_cited` | Alpha (1 cit S1), Beta (1 cit S2), usage 6100/1800 cached/800, `done stop` |
| `openai_answer_insufficient` | `{"sufficient":false}`: `refusal INSUFFICIENT_CONTEXT`, usage, `done refusal` |
| `openai_answer_interrupted` | Alpha + cit, body ends: `error UPSTREAM_INTERRUPTED` (the mid-stream failure) |
| `openai_answer_truncated` | Alpha + cit, usage, `done length` |
| `openai_answer_429_then_200` | 429 (retry-after 0), then the cited stream (2 requests) |
| `openai_answer_500_twice` | `error UNAVAILABLE` (2 requests; needs `top_up` True) |
| `openai_degrade_cited` | cited stream on `/llm/degrade` |
| `openai_embeddings`, `openai_rerank` | used by `test_embed.py`, `test_rerank.py`; not needed (fake retriever and reranker) |

- `sufficient=false` and the mid-stream failure DO have cassettes.
- No cassette: 4 sentences (3 of 4 or 1 of 4 failing), quote differing by spacing or curly quotes, `degraded retrieval_only` (the gateway cannot emit it until E2-T12), any pause mid-stream (the body arrives at once).
- Fill the gaps without new cassettes: `T/llm_gateway/support.py` `sse_reply(content_pieces, ...)` (:177) + `gateway_over(settings, handler)` (:251) runs the real parser on any content. A fake gateway that yields `GatewayEvent`s covers `degraded`, pauses and hangs. Spacing only: keep quote `"q one"` and put `"q   one"` in the passage text.
- Serving: `T/helpers/http_replay.py`. `replay(name)` (:325) patches every httpx client; match = method + URL (:111); same key repeats in recorded order, the last one repeats forever (:270-271); one cassette per test (:243-244); unrecorded request fails the test (:274). Outside `tests/helpers/` import it: `from tests.helpers.http_replay import replay  # noqa: F401`.
- TRAP: respx's default mocker patches `httpcore` (`V/respx/mocks.py:263-266,339`, `router.py:451-452`), so with `replay` active a client talking to a real localhost server (uvicorn) is intercepted too. The ASGI driver below and `httpx.MockTransport` are not.

### (b) Fake clock
No asyncio fake clock helper exists. Precedent: `T/unit/test_embed.py:274-276` patches `loop.time`. (`FakeClock` in `test_langfuse_stub.py:15` is an injected callable for a threaded stub.)
Put this in `T/helpers/fake_clock.py`:

```python
class FakeClock:
    """Frozen loop time that only advance() moves."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        loop = asyncio.get_running_loop()
        self.now = loop.time()
        monkeypatch.setattr(loop, "time", lambda: self.now)

    async def advance(self, seconds: float, step: float = 0.5) -> None:
        for _ in range(round(seconds / step)):
            self.now += step
            for _ in range(10):  # let due timers and the tasks they wake run
                await asyncio.sleep(0)
```
Why it works (CPython 3.12.15 `asyncio/`): `timeout()` sets `loop.time() + delay` (`timeouts.py:146`) and arms `call_at` (:68-71); `sleep` uses `call_later` (`tasks.py:661`), which is `call_at(self.time() + delay)` (`base_events.py:765`); `_run_once` decides what is due with `self.time()` (:1959, :1967). `wait_for` uses `timeouts.timeout` (`tasks.py:519`). The instance attribute shadows the method.

Uses: 31 s silence: `advance(31)` gives pings at 15 and 30. Heartbeat: `advance(30)` gives 3. 30 s rule: `advance(31)`. Deadline: `advance(61)`. `duration_ms`: `advance` between stage start and end.
Rules: (1) production code measures with asyncio primitives and `loop.time()`, never `time.monotonic()`; (2) the test runs the stream in a task and never awaits a virtual timer without `advance` (frozen time makes it hang); (3) fakes only, no real sockets (their timeouts would freeze); fake `XREAD block=` must wait with `asyncio.sleep`; (4) do not jump in one step: a periodic timer would fire once.

### (c) Integration fixtures
| Need | What exists |
|---|---|
| migrated Postgres per test | `database` (`T/integration/test_v3_schema.py:355`, via `new_database` `T/test_migrations.py:85`), admin `conn` (:363); re-exported by `T/integration/conftest.py:17-24` |
| session-wide schema | `integration_schema`, `async_engine` (`T/conftest.py:199-222`) |
| seeded tenants A, B, public, eval | `world` (`integration/conftest.py:79`, `rls_support.seed_world` :175): one user, document, version, parent chunk, conversation, message per tenant, plus one `turn_events` row |
| fa_app login | `rls_support.password("fa_app")` (:21), `login` (:25). Engine: set `DB_USER=fa_app`, `DB_PASSWORD`, `DB_NAME=database` and let the app build it (`test_principal.py:56-76`) |
| Valkey | `valkey` fixture (`integration/conftest.py:84-103`), URL from `TEST_VALKEY_URL` (`T/conftest.py:53`); `settings_env` deletes `VALKEY_URL`, so `setenv` it again for the app |
| principal and token | `T/helpers/cognito.py` (`ENV`, `make_key`, `claims`, `sign`, `FakeJwks`); patch `app.state.auth.verifier.jwks.client.fetch_data` (`test_principal.py:73`); `UPDATE users SET idp_sub=...` (`test_principal.py:105-112`). Shortcut: `app.dependency_overrides[get_principal]` with a `Principal(...)` (`src/auth/principal.py:41-49`) |
| app with lifespan | `async with lifespan(app)` (`test_rls_roles.py:166-171`, `test_probes.py:303`) |
| ASGI client | only `httpx.ASGITransport` (not usable for streaming, below) |

Seed traps for `test_chat.py`:
- `tenants.llm_egress_ack` defaults to **false** (`migrations/versions/0002_v3_schema.py:48`) and `_seed_tenant` does not set it: without `UPDATE tenants SET llm_egress_ack = true` every turn is `refusal POLICY`.
- Seeded chunk is valid 2020-01-01..2021-01-01, its version 1990..1991 (`test_v3_schema.py:435, 503-504`). Add own rows with `_insert(conn, "chunks", {**_row("chunks", ids), "content": "... q one ..."})` (pattern `test_answer_cache.py:211-215`) and own `document_versions` for the `as_of` test; pass `as_of` in the body.
- Fake retriever must return the seeded chunk ids (the citation SQL joins them).
- Retriever takes a per-turn session (`src/retrieval/retriever.py:108`), so the injection seam must be a factory the test can replace after lifespan.

**Stopping Valkey:** no fixture exists (only `kafka_stopped`). Set the app's `VALKEY_URL` to a closed port (`redis://127.0.0.1:{_closed_port()}/0`, pattern `T/unit/test_answer_cache_valkey.py:63-65`; `_closed_port` in `T/test_service_gate.py:88`). Do not mark `compose_only`: CI deselects those (`integration/conftest.py:56-60`), so the criterion would never run there.

**DB down:** engine at a closed port as `test_probes_integration.py:24-36`, with `get_principal` overridden (else auth fails first).

**Does `httpx.ASGITransport` stream? No.** `V/httpx/_transports/asgi.py` (0.28.1): :170 `await self.app(scope, receive, send)` finishes before any `Response` exists; :60 yields `b"".join(self._body)`; :137-139 `receive()` returns `http.disconnect` only after the response is complete. So no live SSE, no disconnect. Starlette `TestClient` also waits for the app to finish (`V/starlette/testclient.py`, `response_complete`). ASGITransport is fine for finished turns, 404, 409, 503.
For disconnect, heartbeat and shutdown use a ~20-line driver in the test support (no port, no new dependency):
```python
gone, out = asyncio.Event(), asyncio.Queue()
async def receive():
    if body: return {"type": "http.request", "body": body.pop(), "more_body": False}
    await gone.wait(); return {"type": "http.disconnect"}
task = asyncio.create_task(app(scope, receive, out.put))  # scope["asgi"] spec_version "2.3"
```
spec_version < 2.4 makes Starlette listen for the disconnect (`V/starlette/responses.py:272-287`). The app's `BaseHTTPMiddleware` passes chunks through as they come (`V/starlette/middleware/base.py:184-185`).

### (d) `T/test_service_gate.py`
`ADDED_INTEGRATION` (:39-59) maps file to collected item count; `EXPECTED_INTEGRATION_COUNT` (:62) sums it; :292-300 runs `--collect-only -m integration` and compares total and per file. Edit: insert before the `}` at :59
```python
    # The chat route and turn over Postgres and Valkey (E2-T11).
    "integration/test_chat.py": 18,
```
18 = the named `test_chat.py` tests in the ticket, unparametrized (count each parameter and any extra test). `test_chat.py` needs `pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("postgres_available")]`. `tests/chat_pipeline/` needs NO entry (unit; unmarked tests become `unit`, `T/conftest.py:120-121`). Add `T/chat_pipeline/__init__.py`.

### Acceptance criteria
U = unit, I = integration. Missing pieces: **FC** FakeClock; **FV** fake Valkey (`get,set,xadd,expire,xread`); **FR** fake retriever/reranker; **FG** fake gateway (records requests, can pause/hang); **ST** fake persistence/session factory that counts open sessions; **FB** fake budget; **APP** fixture: env + lifespan + token + fake injection; **SEED** chat seeding; **DRV** ASGI driver. New support file: `T/chat_pipeline/support.py`; APP/SEED/DRV live in `test_chat.py`.

| Ticket line, test | Lvl | Reuse | Missing |
|---|---|---|---|
| 110 `test_sse_order.py::test_order_and_ping` | U | `replay("openai_answer_cited")` or `gateway_over` | FC, FR, FV, ST |
| 111 `test_refusals.py::test_refusal_reasons` | U | `openai_answer_insufficient` | FR, FG (count 0 calls), ST (egress false) |
| 112 `test_verify_gate.py::test_dropped_sentences` | U | `sse_reply` | 4-sentence content with uncited / unknown label |
| 113 `test_chat.py::test_failure_replay_resume` | I | `openai_answer_interrupted` then `_cited`-style full turn (second turn needs `gateway_over`: one cassette per test), `world`, `valkey` | APP, SEED |
| 114a `test_cache_rules.py::test_no_cache_write` | U | | FR (degraded flags), FV, FG, ST |
| 114b `test_chat.py::test_no_cache_write` | I | `valkey`, `_cited` | APP, SEED |
| 115 `test_retrieval_only.py::test_passages_only` | U | `EmbedUnavailable` (`retrieval/interfaces.py:9`) | FG emitting `degraded`, FR |
| 116 `test_chat.py::test_cache_key_and_sources` | I | `_key` pattern (`test_answer_cache.py:70-91`) | APP, SEED, FR that bumps epoch/`embed_gen` mid-turn |
| 117 `::test_db_down` | I | `_client_for_db` pattern | principal override |
| 118 `::test_citation_version_on_as_of` | I | `_insert`, `_row` | SEED with two versions |
| 119 `test_steps.py` (4 tests) | U | | FC, FR, FG, FV, ST; marker strings |
| 120a `test_chat.py::test_no_exception_text` | I | `structlog.testing.capture_logs` or `capsys` (lifespan reconfigures logging) | APP, FR that raises with the question |
| 120b `test_sse_schema.py::test_export_is_current` | U | `tests.spikes.IN_CHECKOUT, REPO_ROOT` | `docs/contracts/sse-events.json` + generator; `skipif(not IN_CHECKOUT)` |
| 121 `test_chat.py::test_citation_fields_from_store` | I | `gateway_over` or `_cited` with spaced passage text | curly-quote case needs `sse_reply`; SEED |
| 122 `::test_new_conversation` | I | `_cited` | APP, SEED |
| 123 `::test_foreign_conversation_404` | I | `world.b` conversation; "another user" needs a second user row in tenant A | APP |
| 124 `::test_meta_conversation_id` | I | `_cited` (last recording repeats) | APP, SEED |
| 125 `::test_cache_hit_replay` | I | `_cited`, `valkey` | APP, SEED |
| 126 `test_gate_branch.py::test_similarity_floor` | U | | FR with `top_similarity`, `SIMILARITY_FLOOR` via setenv |
| 127 `test_turn_stream.py::test_entries_gap_and_replay` | U | | FC, FV, ST |
| 128a `test_chat.py::test_valkey_stopped` | I | closed port | APP, SEED |
| 128b `::test_foreign_resume_404` | I | `cognito` two users | APP |
| 129 `test_budget_calls.py::test_reserve_and_settle` | U | `gateway_over` handler records order | FB, FV, FC (deadline), disconnect = cancel the consumer |
| 130 `llm_gateway/test_retry_top_up.py::test_retry_needs_top_up` | U | `support.status(500)` pattern (`test_retry.py:51`), `gateway_over` | FB with `top_up` |
| 131 `test_turn_limits.py::test_deadline_and_no_held_connection` | U | | FC, FG that hangs, ST. No Postgres in unit: "0 checked-out" = the counting session factory |
| 132 `test_chat.py::test_shutdown_waits_for_turns` | I | enter/exit `lifespan(app)` by hand | APP, FG with `asyncio.Event`, small `TURN_DEADLINE_S` for the hang |
| 133 `::test_seq0_expires_at` | I | `conn` | APP, SEED |
| 134 `::test_turn_completed_outbox` | I | `conn` (`world` already adds one `outbox` row per tenant: filter `event_type`) | APP, SEED |
| 135 `test_cache_rules.py::test_lookup_parallel_with_embed` | U | | FV with blocking `get`, FR with a started `Event` |
| 136 `unit/test_gate.py::test_retrieval_only_branch` | U | `passages`, `CONFIG` (`test_gate.py:30-46`) | nothing |
| 137 `test_chat.py::test_meta_message_id` | I | `_cited` | APP, SEED |
| 138 `::test_history_rows` | I | `_cited` | APP, SEED, request capture (MockTransport handler) |

The integration job has no Kong (`.github/workflows/ci-backend.yml:183-199`): every model call must be replayed or faked.

### (g) fastapi pin and SSE choice
- Pinned only in `backend/pyproject.toml:9` (`fastapi = ">=0.115.0"`) and `backend/poetry.lock:889-891` (0.136.1). No requirements file, no root `pyproject.toml` mention.
- 0.168.1 exists on PyPI (not yanked; `starlette>=1.6.0`, `pydantic>=2.9.0`, python `>=3.11`; lock has starlette 1.11.2, pydantic 2.13.4).
- Regenerate: set `fastapi = "0.168.1"`, then `cd backend && poetry lock && poetry install --with dev` with Poetry 2.1.2 (`ci-backend.yml:21`, `Dockerfile:11`, lock header). `poetry lock` keeps other locked packages by default (Poetry CLI docs); do not use `--regenerate`.
- Checked by `poetry check --lock` in all four backend jobs (`ci-backend.yml:54,112,216,284`; enforced by `tests/ci/test_ci_workflow.py:96-102`), in `backend/Dockerfile:26,39`; `ci-security.yml:54` exports the lock to pip-audit; `T/docker/check_image.sh:27-29` compares image to lock (not run by any workflow).
- 0.168.1 has `fastapi.sse` (`EventSourceResponse`, `format_sse_event`, `KEEPALIVE_COMMENT = b": ping\n\n"`, private `_PING_INTERVAL = 15.0`). Its `routing.py` adds the ping only for a route whose `response_class` is `EventSourceResponse`, with that fixed module constant, so it cannot honour `SSE_PING_S`.

## Evidence
Cited inline as `path:line`. External:
- https://pypi.org/pypi/fastapi/0.168.1/json : "0.168.1", `starlette>=1.6.0`, `pydantic>=2.9.0`, yanked false, uploaded 2026-12-14.
- https://raw.githubusercontent.com/fastapi/fastapi/0.168.1/fastapi/sse.py : `KEEPALIVE_COMMENT` `b": ping\n\n"`, `_PING_INTERVAL` 15.0 (summarised by the fetch tool).
- https://raw.githubusercontent.com/fastapi/fastapi/0.168.1/fastapi/routing.py : ping only inside the `is_sse_stream` branch (first 100k chars, summarised).
- https://python-poetry.org/docs/cli/ : "By default, packages that have already been added to the lock file before will not be updated."
- `context/finadvisor/arch/deep-dive/11-tech-stack.md:13-14`: FastAPI 0.168.1; "`fastapi.sse` `EventSourceResponse` ... (alt: sse-starlette 3.6)".

## For the plan

### Files that must move together
| Change | File:line | Edit |
|---|---|---|
| 3 settings | `backend/src/config.py:143-144` (floor) and `:195-198` (others) | `similarity_floor: float \| None = _env("SIMILARITY_FLOOR", default=None, ge=-1, le=1)`; `sse_ping_s ... default=15, gt=0`; `turn_deadline_s ... default=60, gt=0` |
| | `config.py:203-210` | add `"similarity_floor"` to `_blank_is_unset` |
| | `.env.example` after :91 and :143 | `SSE_PING_S=15`, `TURN_DEADLINE_S=60`, `SIMILARITY_FLOOR=` |
| | `docker-compose.yml:17-69` (`x-backend-env`) | three passthrough keys (`SSE_PING_S:` ...). No guard checks this; forgetting is silent |
| | `T/test_settings.py:92-94` | optional: add the two numbers to the non-positive list. No change needed for `:294-304`, `:371-388` once config reads the keys |
| | `T/unit/test_gate.py:126-135` | optional bad values (`"2"`, `"nan"`). Do not add `""`: blank must load |
| | none | `conftest.TEST_ENV`, `.env.integration`, `Makefile`, `check_compose.sh`, `Dockerfile` |
| new package `chat_pipeline` | `docs/repo-layout.md:8-28` | rows for `chat_pipeline/`, `api/chat.py`, `llm_gateway/budget.py` (:15), `docs/contracts/` (:28) |
| | `backend/Dockerfile:68` | no edit (`COPY src`); build context is `./backend`, so runtime code must not read `docs/contracts` |
| | `backend/scripts/coverage_gate.sh:9-15`, `pyproject.toml:46-47` | no edit; total >= 80, changed lines >= 90, every changed `src` file must be in the report |
| | `pyproject.toml:55-61` | no edit; `mypy src/` strict |
| new integration file | `T/test_service_gate.py:58-59` | `"integration/test_chat.py": 18` |
| | `ci-backend.yml`, `Makefile:58` | no edit; `VALKEY_URL` already set; no skips allowed (`scripts/check_no_skips.sh`) |
| fastapi pin | `backend/pyproject.toml:9` | `fastapi = "0.168.1"` |
| | `backend/poetry.lock:889-891`, content-hash `:3336` | regenerate |
| | `pyproject.toml:17` and `:68`, lock `:2801` | recommended: delete `sse-starlette` (nothing imports it) |
| lifespan / gate | `T/test_lifespan.py:24-31`, `T/unit/test_gate.py:80-81`, `T/unit/test_rerank.py:427-428` | see first table |

### Guards with no edit, but code must obey them
- `T/test_import_boundary.py:17`: only `config.py` and `llm_gateway/transport.py` may contain the text `kong_llm_base_url` (comments count).
- `T/test_no_hardcoded_models.py:7-17`: no `gpt-N` or `text-embedding-` text in `src` outside `config.py` and `prices.py` (relevant to `budget.py`).
- `T/unit/test_import_rules.py:38-49` (run by `ci-backend.yml:88-89`): only `main.py` and `src/api/` import `src.api`, so `chat_pipeline` cannot; `llm_gateway` and `retrieval` never import `chat_pipeline`. No edit.
- `scripts/check_no_litellm.sh`: nothing to do.
- `tests/compose/check_compose.sh:39-47,142`: boots the api from `.env.example`; a blank `SIMILARITY_FLOOR=` without the validator stops the api.
- `.github/scripts/ci_gate.py:15` already treats `docs/contracts/` as backend. No `tests/ci` or `docs/ci.md` edit.
- `docs/testing.md:47-61`: edit only if a cassette is added (optionally note `fake_clock.py`).

### Blank optional float today
It fails boot: `T/unit/test_gate.py:133,137-140` pins `GATE_GAP_MIN=""` as a `ValidationError`. `.env.example:90-91` avoids it by commenting those keys out. `T/test_settings.py:381-383` sets every uncommented example line, blanks included, so `SIMILARITY_FLOOR=` needs the blank validator.

## Decisions
- Recommended: use `fastapi.sse` for `EventSourceResponse`, `format_sse_event`, `KEEPALIVE_COMMENT`, but with our own ping loop on `SSE_PING_S` in `chat_pipeline/sse.py`: return `EventSourceResponse(generator)` from a normal endpoint, without `response_class=` on the decorator (that would add fastapi's fixed 15 s ping).
- No new cassettes: use `sse_reply`/`gateway_over` and a fake gateway for the missing cases.
- "Valkey stopped" = closed port.

## Unverified
- Nothing was run (no shell): the FakeClock helper, the ASGI driver, the upgrade to fastapi 0.168.1 (32 minor versions: run the whole suite), `poetry lock` resolution, CI time of 18 more per-test migrations.
- fastapi 0.168.1 `sse.py`/`routing.py` read only through a summarising fetch; the installed 0.136.1 has the same ping design (`V/fastapi/sse.py:220-222`, `routing.py:376,496,572`).
- `git log` of the worktree not read; E2-T6/T9/T10 code is present in it.
