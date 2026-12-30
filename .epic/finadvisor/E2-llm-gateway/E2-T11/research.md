# E2-T11 research: answer workflow, SSE contract, turn stream, budget protocol

Base: worktree `context/.runtime/sde/worktrees/E2-T11` at `c6484e5`. Paths without a root are relative to `backend/`. Detail and full code texts are in `research/`:

| Short name | File | Kind |
|---|---|---|
| GB | `gateway-budget.md` | read |
| RG | `retrieval-gate.md` | read |
| AD | `api-db.md` | read |
| TS | `turn-stream-cache.md` | read |
| TG | `tests-guards.md` | read |
| PF | `probe-fastapi.md` | **run** (fastapi bump, telemetry, SSE, fake clock) |
| PD | `probe-data.md` | **run** (SQL as `fa_app`, Valkey, cancel race, textmatch) |
| CK | `../research-check.md` | **run by the checker** (history SQL, one-writer queue, integration suite on 0.168.1, `APIRoute` with `EventSourceResponse`) |

Where this file and a part differ, this file wins (see "Changes against the parts" at the end).

**In short.** No migration is needed. Pin `fastapi==0.168.1`; it has `fastapi.sse`, starlette stays 1.11.2, and no existing unit or integration test breaks. Use `EventSourceResponse`, `format_sse_event` and `KEEPALIVE_COMMENT`, with our own ping loop. Build in 7 slices. **One criterion (ticket line 110) cannot be met to the letter; see Decision 1.**

## Criteria

`I` = `tests/integration/test_chat.py`, `C` = `tests/chat_pipeline/`. "Line" is the line in the ticket file.

| # | Line | Criterion | Test | Needs (code today -> change) |
|---|---|---|---|---|
| 1 | 110 | event order; no citation before its delta; 31 s silence = 2 pings | `C/test_sse_order.py::test_order_and_ping` | nothing exists; `sse.py`, `pipeline.py`; cassette `openai_answer_cited`; assert the "cited" row of "Event order" (Decision 1) |
| 2 | 111 | refusal reasons; gateway not called | `C/test_refusals.py::test_refusal_reasons` | parser gives `INSUFFICIENT_CONTEXT` (`llm_gateway/parser.py:175`); `llm_egress_ack` default false (`0002_v3_schema.py:48`) |
| 3 | 112 | 3 of 4 dropped = `UNVERIFIED`; 1 of 4 = `partial` | `C/test_verify_gate.py::test_dropped_sentences` | `DeltaEvent.citation_count` (`types.py:95`); the `verify_sentence` hook |
| 4 | 113 | mid-stream failure, repeat, 409, resume > 3, seq 0 status | `I::test_failure_replay_resume` | T1 and T4 SQL (PD 1, 2); reader (TS d) |
| 5 | 114 | no cache row for degraded, refused, partial, history; key read once | `C/test_cache_rules.py::test_no_cache_write`, `I::test_no_cache_write` | `cache/answer_cache.py:59-156` |
| 6 | 115 | passages only from the gateway, from the embedder, from no score | `C/test_retrieval_only.py::test_passages_only` | gate branch; `DegradedEvent` (`types.py:112`) |
| 7 | 116 | mid-turn epoch change not re-read; `embed_gen` differs = no store; refusal stored `refused`; source documents | `I::test_cache_key_and_sources` | `RetrievalResult.embed_gen` (new); `source_meta` (new) |
| 8 | 117 | DB down before the stream = 503 | `I::test_db_down` | `ChatRoute` maps errors; today a raw `OSError` gives a non-envelope 500 (`main.py:151-163`) |
| 9 | 118 | `citation.doc_version` valid on `as_of` | `I::test_citation_version_on_as_of` | `source_meta` SQL (PD 3) |
| 10 | 119 | six steps, `duration_ms`, skips, no text in facts | `C/test_steps.py::test_each_stage_starts_and_ends`, `::test_cache_hit_skips`, `::test_refusal_and_passages_only`, `::test_facts_hold_no_text` | `duration_ms` from `loop.time()`; rows of "Event order" |
| 11 | 120 | no exception text; schema export is current | `I::test_no_exception_text`, `C/test_sse_schema.py::test_export_is_current` | `docs/contracts/` is new |
| 12 | 121 | normalized quote gives stored `cited_text`; title, section, licence from the store | `I::test_citation_fields_from_store` | `textmatch.py` (new, PD 7) |
| 13 | 122 | one new conversation, none on replay | `I::test_new_conversation` | uuid5 of `turn_id` |
| 14 | 123 | unknown or foreign conversation = 404, no model call, no row | `I::test_foreign_conversation_404` | T1 rollback leaves no seq 0 (PD 1) |
| 15 | 124 | second turn stays in the conversation | `I::test_meta_conversation_id` | T1 |
| 16 | 125 | cache hit replays sentences and citations, no gateway call | `I::test_cache_hit_replay` | `refetch_cited_chunks` (`answer_cache.py:159`) |
| 17 | 126 | similarity floor | `C/test_gate_branch.py::test_similarity_floor` | `top_similarity`, `SIMILARITY_FLOOR` |
| 18 | 127 | stream entries, TTL, heartbeat, gap, silence, replay | `C/test_turn_stream.py::test_entries_gap_and_replay` | `turn_stream.py` (new) |
| 19 | 128 | Valkey stopped; foreign resume 404 | `I::test_valkey_stopped`, `::test_foreign_resume_404` | `VALKEY_URL` at a closed port |
| 20 | 129 | reserve first, settle once; refused reserve | `C/test_budget_calls.py::test_reserve_and_settle` | `budget.py` (new) |
| 21 | 130 | retry needs `top_up` | `tests/llm_gateway/test_retry_top_up.py::test_retry_needs_top_up` | `gateway.py:87-92` |
| 22 | 131 | deadline; no held connection | `C/test_turn_limits.py::test_deadline_and_no_held_connection` | counting session factory, FakeClock; the real pool is asserted in `I::test_shutdown_waits_for_turns` (`checkedout() == 0` while the fake gateway waits) |
| 23 | 132 | shutdown waits | `I::test_shutdown_waits_for_turns` | `main.py:78-83` |
| 24 | 133 | seq 0 `expires_at` | `I::test_seq0_expires_at` | bound it between two DB `now()` reads |
| 25 | 134 | one outbox row | `I::test_turn_completed_outbox` | `world` seeds other outbox rows: filter `event_type` |
| 26 | 135 | cache lookup parallel with embed | `C/test_cache_rules.py::test_lookup_parallel_with_embed` | TS (h) |
| 27 | 136 | gate branch | `tests/unit/test_gate.py::test_retrieval_only_branch` | `retrieval/gate.py:70-91` |
| 28 | 137 | `meta.message_id` = saved id, same on replay | `I::test_meta_message_id` | ids made at turn start |
| 29 | 138 | one user and one assistant row; next request holds them | `I::test_history_rows` | history SQL (AD e, run in CK) |

Carried items (the follow-ups and D7, D8):

| Item | Design | Test |
|---|---|---|
| `turn_id`, `model`, `max_completion_tokens` filled | `GatewayRequest(turn_id=turn_id, model=settings.answer_model, max_completion_tokens=settings.answer_max_completion_tokens, ...)`; a wrong model raises (`gateway.py:58-59`) | `C/test_budget_calls.py::test_gateway_request_fields` |
| one client, closed | `async with build_http_client()` around `yield` (`transport.py:35`) | `tests/test_lifespan.py::test_lifespan_builds_and_closes_the_clients` |
| close the stream before settle | `gateway.stream` typed `AsyncGenerator`; `contextlib.aclosing`; `settle` after it | `tests/llm_gateway/test_transport_ledger.py::test_aclosing_writes_the_row_before_exit` |
| caller-cancel race | `cancelling()` guard, first lines in `gateway.py:81` | `tests/llm_gateway/test_retry.py::test_cancel_survives_a_failing_close` (PD 6: 2 calls today, 1 with the guard) |
| XREAD client | second `build_valkey(settings, socket_timeout_s=15)`, BLOCK 12000 ms, closed at shutdown | `C/test_turn_stream.py`, `tests/test_lifespan.py` |
| retrieval transaction ended before the model stream | `_retrieve()` owns its session and closes it on return | `C/test_turn_limits.py::test_deadline_and_no_held_connection` |
| lone surrogate refused | 422 `INVALID_REQUEST` before the stream (pydantic lets `\ud800` through, CK) | `tests/unit/test_chat_route.py::test_http_errors` |
| 16 KB cap | `len(message.encode()) > 16_384` = 413 before the stream | same |
| `EmbedUnavailable` cause | `log.warning("retrieval_degraded", reason="embed_unavailable", error=str(exc))`; its text is only `HTTP <n>` or a class name (`embeddings.py:5,190`) | extend `tests/integration/test_retrieval_sql.py::test_degrades_to_fts_only` |
| `RERANK_CANDIDATES` `ge=6` | `config.py:142` | `tests/test_settings.py::test_rerank_defaults` |
| never log `repr(GatewayRequest)` | log only class name, `request_id`, `turn_id` | `I::test_no_exception_text` |
| ids bound before retrieval | bind in the turn task, before any child task | `C/test_budget_calls.py::test_ids_on_rerank_request` (real `LunaRerankClient` over `MockTransport`: `X-FA-Request-Id`, `X-FA-Tenant-Hash`) |

## Code today

- `src/main.py:45-83` lifespan: settings, `app.state.db`, role check, auth, redactor, `app.state.valkey` (`:73`), tracer, `yield`, tracer shutdown, `valkey.aclose()`. No model client, no engine dispose. `:103-118` `create_app`. `:121-131` the envelope, inline, for auth errors only. `:134-163` and `:173-187` log `str(exc)` or `exc_info=True`.
- `src/llm_gateway/gateway.py:48` `LLMGateway(transport, settings)`; `:52` `stream(...) -> AsyncIterator`; `:61` one retry for answer and degrade; `:81-86` the handler that can lose a cancel; `:87-92` the only retry decision. `:27,42` `PROMPT_VERSION`, `load_static_policy()`.
- `src/llm_gateway/transport.py:40-50` reads `request_id`, `tenant_id`, `turn_id`, `budget_month` from structlog contextvars; `:168-174` starts the ledger write, closes the response, waits 0.1 s; `:234` `(len(content) + 2) // 3` is the only token estimate.
- `src/llm_gateway/meter.py:26` `cost_usd(provider, model, tokens_in, tokens_cached_in, tokens_cache_write, tokens_out) -> Decimal`; `:57` `Ledger(sessionmaker)`.
- `src/observability/logging.py:35-46` clears and binds `request_id` at request start only. `src/auth/principal.py:128-132` binds `tenant_id`, `user_hash`. **Nothing binds `turn_id` or `budget_month`.** `asyncio.create_task` copies the context (PF 5).
- `src/auth/principal.py:110` `get_principal`; `:139` `scope_session(session, principal)`; `:155` `get_principal_session` holds a session for the whole request: do not use it here.
- `src/retrieval/retriever.py:42` has the cosine distance, `:38-39` drops it; `:117-123` embeds first, then reads `gen`; `:148` returns no `gen`. The caller's transaction stays open after `retrieve` returns.
- `src/retrieval/gate.py:26-32` reasons `OK`, `LOW_CONFIDENCE`, `DEGRADED`; `:75-78` no score answers `DEGRADED` inside `decide`; `:89-91` `gate(passages, config=None)`. No caller in `src/`; `scripts/fit_gate.py:90,104` call `decide`.
- `src/retrieval/rerank.py:102` `LunaRerankClient(transport, settings)`; `:155` `rerank_passages(query, passages, client, settings) -> RerankResult(passages, degraded)`; no score: `degraded=True`, every `rerank_score` None (`:166-171`).
- `src/retrieval/embeddings.py:115` `EmbedClient(settings, transport, cache)` (argument order is the reverse of the reranker). `embed()` never uses the cache.
- `src/cache/answer_cache.py:59` `cache_key(...)`, `:104` `get`, `:127` `put(..., status, *, ttl_s)`, `:159` `refetch_cited_chunks(session, chunk_ids, *, as_of)`. There is no key type. `put` can raise outside its `try` (`:145-152`).
- `src/cache/valkey.py:14` `build_valkey(settings, *, socket_timeout_s=0.05)`, no retry.
- `src/entrypoint.py:70` sets no `timeout_graceful_shutdown`; uvicorn waits for open responses, then runs lifespan shutdown. A task made by the route is not in that wait.
- `src/pii/`: `redact(text) -> RedactionResult` is **synchronous** (the DLP one makes a network call); `Finding.original` can hold personal data.
- Tables (AD d): every column, constraint, policy and grant that T11 needs exists.

## Arch rules

- 12.1 (`12-ai-system.md:13`): `check_input(text) -> GuardResult`, `verify_sentence(sentence, citations, retrieved) -> VerifyResult`. `:19`: fields not named there are ASSUMPTION. `GatewayRequest` and `GatewayEvent` are frozen: do not change `types.py`.
- 12.2 turn rules (`:46`): "No DB connection or transaction is held during a model stream"; "The live response does not depend on a read from Valkey"; "On SIGTERM the process waits for running turns, up to the deadline."
- 12.2 stage 3 (`:34`): "while the turn runs, the POST returns its resume stream; DB down: 503 `UNAVAILABLE`". Stage 5 (`:36`): reserve first, then cache lookup in parallel with the query embed; "hit: re-verify, stream stored answer".
- 12.11 (`:193-199`): floor unset, or no query vector: passages only; below: refuse; above: answer, marked degraded.
- 12.8 and 06 6.2 (`06-interfaces-and-contracts.md:43-65`): 8 events, consecutive `id`, resume rules 1 to 5; a `status` is "one step of the work starts or ends"; "Clients ignore unknown events and unknown fields."
- 06 6.1 (`:9`): error envelope, "a stable code and a fixed message, never exception text".
- 04 4.13 (`04-components-and-responsibilities.md:107-111`): key, TTL 10 min, 50 ms client timeout except the blocking XREAD, heartbeat 10 s, 30 s silence, never `done` after a gap; `:97` every key has a TTL.
- 09 9.5: no paid call without a reservation. 06 6.4: outbox payload is ids and hashes only.
- `tests/unit/test_import_rules.py:38-49`: only `main.py` and `src/api/` import `src.api`; `llm_gateway` and `retrieval` never import `chat_pipeline`. So `ChatRequest`, `ApiError` and the SSE types live outside `src/api`.
- `tests/test_import_boundary.py:14-17`: the text `kong_llm_base_url` only in `config.py` and `transport.py`. `tests/test_no_hardcoded_models.py:7-17`: no model id in `src` outside `config.py` and `prices.py`.

## Library facts

| Library | Fact | Source |
|---|---|---|
| fastapi 0.136.1 (locked, installed) | has `fastapi/sse.py`; ping 15 s in the private `_PING_INTERVAL` | installed `fastapi/sse.py:218,222` |
| fastapi 0.168.1 | exists, not yanked, uploaded 2026-12-14 | https://pypi.org/pypi/fastapi/0.168.1/json |
| the bump | only fastapi moves; **starlette stays 1.11.2**; removing `sse-starlette` drops that one package; nothing is added | PF 2 (lock diff) |
| the suite on 0.168.1 | unit 912 passed in a git copy, the same tests as before; ruff and mypy clean; 0 new warnings. Integration 130 passed, 0 failed | PF 1 and 3; CK |
| two lock files | the root `poetry.lock` pins fastapi (`:563`) and sse-starlette (`:2063`) through the path dependency on `backend`; `poetry check --lock` at the root stays green when it is stale | CK |
| `fastapi.sse` 0.168.1 | `format_sse_event(*, data_str, event, id, retry, comment) -> bytes`; `KEEPALIVE_COMMENT = b": ping\n\n"`; `EventSourceResponse` is a `StreamingResponse` | installed `sse.py:165-241` |
| built-in ping | only for a generator endpoint with `response_class=EventSourceResponse`; an endpoint that returns the response with no `response_class` gets none; a plain coroutine **with** `response_class` crashes | PF 4a, measured |
| telemetry in 0.168.1 | on by default; with a global logger provider it logs the exception message and stack; `telemetry={"tracing": False, "metrics": False, "logs": False, "operation_spans": False}` records nothing | PF 4b, measured |
| sse-starlette 3.6 | pings on a fixed timer, not on silence; text `: ping - <time>` by default | AD (a) |
| valkey-py 6.2.0, server 8.1.13 | BLOCK 12000 with socket timeout 15 returns `[]` after 12 s; BLOCK on a missing key waits and gets a later entry; `{seq}-{n}` ids in a MULTI with EXPIRE work; BLOCK >= socket timeout raises `valkey.exceptions.TimeoutError`, which is **not** the builtin one | PD 5, measured |
| httpx 0.28.1 `ASGITransport` | buffers the whole body: no live SSE, no disconnect | `httpx/_transports/asgi.py:170` (TG c) |
| CPython 3.12 | `asyncio.timeout` and `sleep` use `loop.time()`, so a patched `loop.time` drives them; a timeout around `Queue.get` loses no item (3,200 events at the border) | PF 5; CK |

**Ping design (D8), chosen:** a normal endpoint returns `EventSourceResponse(frames, headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})`, with no `response_class` on the decorator. `frames` is our generator: it waits on the pending `anext` task and an `asyncio.sleep(SSE_PING_S)` timer, and yields `KEEPALIVE_COMMENT` on silence. It never cancels the pending task for a ping. PF 5 ran this: 2 pings in 31 s.

## Design

### Turn, in order
1. **Route (before the stream).** `get_principal`; body and header checks; 413, 422. T1 in one transaction (SQL in PD 1): insert seq 0; no row back = repeat (other hash: 409; same hash: resume from 0); a given `conversation_id` that is not visible: 404 and rollback; else insert the conversation. Then create the turn task and return the response. `answer(principal, request: ChatRequest, idempotency_key)` is a coroutine that returns the iterator, because a generator cannot fail before its first frame.
2. **Ids.** With no `await` between: user row id, then `message_id`, both `to_uuid(new_id(settings.home_cell))` (`ids.py:32-58`, D7).
3. **Task `run_turn`** (shape in TS e): bind `request_id` (kept), `tenant_id`, `turn_id` as strings; `async with asyncio.timeout(settings.turn_deadline_s) as deadline:` around all stages; `except Exception` logs the class only and emits `error` (`UPSTREAM_INTERRUPTED` when `deadline.expired()`); `finally`: save (T4, one retry), `settle`, the end mark for the client, then the writer drain. Each `finally` step has its own `try`.
4. **checking**: `await asyncio.to_thread(redactor.redact, message)`, then `check_input(redacted, request.as_of)`; its text and its `as_of` are used for everything after. Redactor error: `error GUARD_ERROR`, no message rows, seq 0 `failed`. T2: one read of both tenant rows (`acl_version`, `corpus_epoch`, `active_embed_gen`, `llm_egress_ack`; SQL in TS g), `current_date` and the history. Ack false: `refusal POLICY`.
5. `reserve`, then bind `budget_month=reservation.month.isoformat()`. **searching**: TS (h) runs the cache lookup (`get`, then `refetch_cited_chunks`) and `_retrieve()` together; cancel the retrieval only after the refetch passed. History turn: no lookup. Refused reserve: lookup, else retrieval with an embedder that raises `EmbedUnavailable`.
6. **reranking** (not run for zero passages), then `meta`, then **deciding**: `gate(passages, similarity=result.top_similarity, floor=settings.similarity_floor)`; `source_meta` for `kept[:6]`; a passage with no row is dropped, and none left means `NO_FIRM_DOCUMENTATION`.
7. **answering**: `async with contextlib.aclosing(gateway.stream(request)) as events`. Hold a `delta` until its `citation_count` citations are in, call `verify_sentence`, then release or drop.
8. End rules (dropped share, `partial`), then `refusal` or not, then `done`. Then T4, `put` in its own `try`, `settle`.

### Event order
`x s/d` = `status` of stage x with `start`, then `done`. Each stage's events go out when it really starts or ends. **`verifying` starts with the check of the first sentence, so its `start` is before the first `delta`.** `answering` ends when the gateway stream ends.

| Turn | Sequence |
|---|---|
| cited | checking s/d, searching s/d, reranking s/d, `meta`, deciding s/d, answering start, verifying start, (`delta`, `citation`+)+, answering done, verifying done, `done stop` or `length` |
| cache hit | checking s/d, searching s/d `{cached: true, passages: n}`, `meta`, reranking, deciding, answering `skipped`, verifying start, (`delta`, `citation`+)+, verifying done, `done stop` |
| no rerank score, passages only | checking s/d, searching s/d, reranking start, `failed`, `meta`, deciding s/d `{answer: false}`, answering, verifying `skipped`, `degraded`, (`delta`, `citation`)+, `done retrieval_only` |
| reserve refused, no hit | the same, but reranking `skipped` only |
| passages only from the gateway | as cited to answering start, then answering, verifying `skipped`, `degraded`, (`delta`, `citation`)+, `done retrieval_only` |
| gateway falls back to luna | `degraded answer_model_unavailable` when it comes (after answering start), then as cited |
| no rerank score, floor set | as cited, with reranking start, `failed` and `meta.retrieval_degraded` true; below the floor as "refusal: gate" with the same reranking |
| refusal: policy | checking s/d, `meta`, `refusal`, `done refusal` |
| refusal: no passages | checking s/d, searching s/d, `meta`, deciding s/d `{answer: false}`, `refusal`, `done refusal` (no reranking) |
| refusal: gate | as cited to deciding s/d `{answer: false}`, `refusal`, `done refusal` |
| refusal: `sufficient=false`, or no sentence at all | as cited to answering start, answering done, `refusal`, `done refusal` (no verifying) |
| refusal: more than 50% dropped | as cited to verifying done `{kept, dropped}`, `refusal UNVERIFIED`, `done refusal` |
| error | each stage that is open sends `failed` with its `duration_ms`, then `error`; no `done` |

- On a cache hit, `passages` is the number of cited chunks that were read again (`len(hit.chunk_ids)`), because the search is cancelled. `verifying` really runs: each stored sentence goes through the same check-and-release code as a live one; facts `{kept, dropped}`.
- A stage that never ran sends one `skipped` and no `start`.

### Hooks and seams
All in `chat_pipeline/pipeline.py`; `ChatRequest` is there too (`store.py` takes plain values).

```python
@dataclass(frozen=True)
class GuardResult:
    text: str | None = None    # None only with `refusal` or `error`
    as_of: date | None = None  # the date the guard resolved; None = DB current_date
    refusal: Literal["POLICY"] | None = None
    error: str | None = None   # an error code of 06 6.1

@dataclass(frozen=True)
class VerifyResult:
    ok: bool
    reason: str | None = None  # default hook: "no_citation" or "unknown_source" (names of E6-T1)
    citations: Sequence[CitationEvent] = ()  # the kept ones; only these are sent

async def check_input(text: str, request_as_of: date | None) -> GuardResult: ...
    # default: GuardResult(text=text, as_of=request_as_of)
async def verify_sentence(sentence: str, citations: Sequence[CitationEvent],
                          retrieved: Sequence[GatewayPassage]) -> VerifyResult: ...

@dataclass(frozen=True)
class ChatDeps:
    settings: Settings
    db: async_sessionmaker[AsyncSession]
    store: TurnStore                                       # T1, T2, T4, source_meta, rebuild
    redactor: ...                                          # app.state.redactor
    budget: Budget
    gateway: Gateway                                       # Protocol: stream(request) -> AsyncGenerator[GatewayEvent, None]
    embedder: Embedder
    make_retriever: Callable[[AsyncSession, Embedder], RetrieverLike]  # Retriever needs a session per turn
    reranker: ...                                          # the client type that rerank_passages takes
    valkey: Valkey
    valkey_stream: Valkey
    turns: set[asyncio.Task[None]]
    check_input: ... = check_input
    make_verifier: Callable[[Principal, date], VerifySentence] = lambda principal, as_of: verify_sentence
```

- Both hooks are async: E6-T1 reads the database, E6-T2 uses a process pool. `make_verifier` is called once per turn, because E6-T1 needs the principal and `as_of` for its re-read, and arch 12.1 fixes the three arguments of `verify_sentence`. `VerifySentence` is a Protocol with those three.
- **Use of the results.** `error` gives `error <code>`; `refusal` gives `refusal POLICY`; neither, but `text` None, counts as `GUARD_ERROR` (fail closed). Else `text` replaces the question, and `as_of` = `guard.as_of`, else DB `current_date`. For a released sentence, one `citation` goes out per item of `result.citations`; `ok` with none kept counts as failed (`no_citation`). The default `verify_sentence` fails a sentence with no citation, or with a `source` that is not a label in `retrieved`.
- Lifespan builds it once as `app.state.chat`; the route reads it. A test uses `app.state.chat = dataclasses.replace(app.state.chat, gateway=fake, ...)` after lifespan start; unit tests build `ChatDeps` with fakes and no app.
- The ticket also lists the gate and the cache as injected. Both are plain functions; what a test changes is their input (`similarity_floor`, the Valkey client), so they get no seam of their own.
- E6-T1 and E6-T2 then change only `make_verifier` and `check_input` in the lifespan, not the pipeline (Decision 26).
- **Counting.** A failed sentence is dropped, `dropped += 1`, and `log.warning("verifier_fail", reason=result.reason, sentence=index)`: no text. The cut sentence at `length` counts with reason `token_limit`. `dropped / (kept + dropped) > 0.5` is `UNVERIFIED`; any drop is `verification: partial`.
- "Full verification is off" is logged once at startup, like `auth_not_configured` (`main.py:67-68`).
- **Verify again on a hit.** Stored citations have a `chunk_id` and no label. Give the distinct chunks the labels `S1`.. in order (at most six were sent, so at most six are cited), build `retrieved` from them with the re-read `CitedChunk.content`, and rebuild one `CitationEvent` per stored citation. For each kept event its stored payload goes out. A sentence that fails is dropped under the same rules (ASSUMPTION: only a stricter verifier released within the cache TTL can cause this; the refetch already covers hidden, superseded and not valid chunks).

### `emit` and the turn stream
- `emit` gives the event the next `seq` and does two `put_nowait`: one to the unbounded client queue, one to the writer queue. No `await`, so order is fixed and a slow Valkey never delays the answer.
- **One writer task** is the only code that writes the stream: it waits on its queue for at most 10 s (`asyncio.timeout(HEARTBEAT_S)`); an event gives `XADD {seq}-0`, a timeout gives the heartbeat `{seq}-{n}`. Each write is one MULTI of XADD and `EXPIRE 600`. Errors: `except Exception`, class name only. At the end `run_turn` waits up to 2 s for it, then cancels it.
- Reader numbers: `HEARTBEAT_S=10`, `SILENCE_S=30`, `BLOCK_MS=12_000`, socket timeout 15 s. 12 s is above the heartbeat, so a live producer always answers inside one block, and 3 s below the socket timeout. Silence is measured on `loop.time()`; each call blocks `max(1, min(BLOCK_MS, ms left to the 30 s))`.
- Cursor: XREAD from `f"{after}-0"`. `Last-Event-ID` must match `[0-9]{1,9}`, else 0. Never pass the raw header on.
- Gap: an event whose seq is not `last + 1`, or a heartbeat whose seq is above `last`.
- seq 0 not `running`: a non-blocking read on `app.state.valkey`; else a blocking read on the stream client. Fallback on error, gap, silence, or an end without `done` or `error`: read seq 0 again; `done` = rebuild the events with `seq > last sent`; else `error UPSTREAM_INTERRUPTED`, retryable, with id `last + 1`.

| End state (seq 0 / message) | Stream there | Stream gone, gap or Valkey down |
|---|---|---|
| complete (`done` / `complete`) | events after N to `done` | rebuilt events after the last sent, to `done` |
| refused (`done` / `refused`) | to `refusal`, `done` | the same, rebuilt |
| interrupted or failed (`failed`) | events after N to the live `error` | `error UPSTREAM_INTERRUPTED`, retryable |
| running, producer alive | live events | the same error; the turn goes on |
| running, producer dead | released events, 30 s, then the same error | the same error |

### Database: no migration 0009
Run as `fa_app` under RLS on head 0008 (PD 1, 2, 3; CK): seq 0 insert and patch, conversation insert, two messages with one `turn_id`, assistant `model` NULL and `content` `''`, all four statuses, citations, one outbox row, the reads of `source_meta` and the history. All allowed. A concurrent equal insert waits for the first commit and then returns no row. `messages.steps` of ADR-081 is E2-T17's migration (its ticket line 52); T11 keeps the finished steps in seq 0 `data.events`.

- seq 0 insert: `event='turn'`, `data={"status":"running","conversation_id","message_id"}`, `expires_at = now() + make_interval(secs => :ttl)`.
- T4: both messages, `data = data || patch` (`status`, `events`), one outbox row `turn.completed`, version 1, `aggregate_id=turn_id`, `aggregate_seq=1`, payload ids and sha256 hashes. The outbox row is written only when the turn ends with `done`.
- Cached answer: the assistant row has `model = ANSWER_MODEL`; NULL marks passages only and refusals without a call.
- History: the last 4 turns with an assistant row `complete` and `model IS NOT NULL`, ordered by `id` (SQL in AD e). "History turn" = this list is not empty.

### Gateway and budget
- `budget.py`: `Reservation(month)`, `Budget` Protocol, `AlwaysAllowBudget`, `turn_amount_usd(settings)`. With the defaults: 6100 x 1.25 + 1200 x 5.00 = 13,625 per million = 0.013625, plus 0.0011 = **`Decimal("0.014725")`**. In `cost_usd` argument 4 is cached and argument 5 is cache write.
- `LLMGateway(transport, settings, budget)`, **required**. Before the retry: `if delay is not None and retries and await self._top_up(request, body)`. Amount: `n = (len(body as httpx encodes it) + 2) // 3`, `cost_usd("openai", request.model, n, 0, n, request.max_completion_tokens)`. A `top_up` that raises counts as refused.
- Cancel guard (PD 6), first lines of `except httpx.RequestError`: `task = asyncio.current_task()`; `if task is not None and task.cancelling(): raise asyncio.CancelledError from None`.
- Constructors that break: `tests/llm_gateway/support.py:257`, `test_retry.py:189`, `test_cassettes.py:94`, `test_transport_ledger.py:141,179`, `tests/integration/test_llm_gateway_stub_kong.py:42`. None in `src/` or `scripts/`.

### Lifespan
After `:75`: the stream Valkey client, `async with build_http_client() as http:` with `KongTransport(settings, http, Ledger(app.state.db))`, `AlwaysAllowBudget()`, `LLMGateway`, `EmbedClient(settings, transport, InMemoryEmbeddingCache())`, `LunaRerankClient(transport, settings)`, all put into `app.state.chat = ChatDeps(...)`, then `yield`. The route adds each turn task to `turns` with `add_done_callback(discard)`.
Shutdown: wait for the turns at most `turn_deadline_s + 5` s, cancel and gather the rest (their `finally` still saves and settles), then http, tracer, engine, both Valkey clients. New `dispose_engine(sessions)` in `src/db/session.py` disposes only a real `AsyncEngine`, because `tests/test_lifespan.py:15`, `test_tracing.py:413,431`, `test_probes.py:300` and `unit/test_cell_directory.py:35` pass a mock.

## Files to change

New: `src/chat_pipeline/{__init__,pipeline,store,sse,sse_schema,turn_stream}.py`, `src/textmatch.py`, `src/llm_gateway/budget.py`, `src/api/chat.py`, `src/api/envelope.py`, `docs/contracts/sse-events.json` (repo root), and the tests below. Also changed: `src/errors.py` (`ApiError`), `src/db/session.py` (`dispose_engine`), `src/main.py`. `store.py`, `textmatch.py` and `envelope.py` are not in the ticket's list (Decisions 15, 16).

Must move in the same commit as its cause:

| Cause | Files |
|---|---|
| fastapi pin | `pyproject.toml:9` (`fastapi = "0.168.1"`), delete `:17` and the `sse_starlette.*` entry at `:68`; `poetry.lock` with Poetry 2.1.2 `poetry lock` (no `--regenerate`), then `poetry sync --with dev`; **then `poetry lock` at the repo root for the root `poetry.lock`** (no check catches a stale one). CI runs `poetry check --lock` in `backend` (`ci-backend.yml:54,112,216,284`) |
| three settings and `ge=6` | `src/config.py:142,144,196`; `.env.example` after `:91` (`# SIMILARITY_FLOOR=`, commented like `GATE_*`) and after `:143`; `.env.example:87` comment "at least 6"; `docker-compose.yml` `x-backend-env` after `:33` and `:57`; `tests/test_settings.py:92-94` (two non-positive cases), `:324` (`"5"`); `tests/unit/test_rerank.py:107,110` (`"6"`, `first[:6]`) |
| gate branch | `tests/unit/test_gate.py:80-81`; **`tests/unit/test_rerank.py:427-428`** (not in the ticket): both expect `(False, "retrieval_only")` |
| budget argument | the six constructors above |
| second Valkey client, engine dispose | `tests/test_lifespan.py:24-31` (`side_effect=[client, blocking]`, both closed) |
| new integration file | `tests/test_service_gate.py:58-59`: `"integration/test_chat.py": 19` (18 of the ticket plus `test_concurrent_same_key`; count again after writing). `integration/test_retrieval_sql.py` keeps its count: add asserts, no new test |
| new package | `docs/repo-layout.md:8-28` |

No edit: `.env.integration`, `tests/conftest.py` `TEST_ENV`, `Dockerfile` (`COPY src`), `Makefile`, `ci-backend.yml`, `tests/ci/*`, `docs/ci.md`, `tests/compose/check_compose.sh`, `passage.v1.json`, `gate_thresholds.json`, `scripts/fit_gate.py`, `src/entrypoint.py`, `src/cache/*`, `src/llm_gateway/{types,parser,transport}.py`, `migrations/`.

### Build slices (no file is in two slices)

| # | Slice | Files | Tests in it | After |
|---|---|---|---|---|
| 1 | Pin | `pyproject.toml`, `poetry.lock`, root `poetry.lock` | whole unit and integration suite | - |
| 2 | Settings, retriever, gate | `config.py`, `.env.example`, `docker-compose.yml`, `retrieval/{interfaces,retriever,gate}.py` (diff in PD 4, `source_meta` in PD 3) | `test_settings.py`, `unit/test_gate.py`, `unit/test_rerank.py`, `integration/test_retrieval_sql.py` | - |
| 3 | Gateway and budget | `llm_gateway/{budget,gateway}.py` | new `llm_gateway/test_budget.py`, `test_retry_top_up.py`; `support.py`, `test_retry.py`, `test_cassettes.py`, `test_transport_ledger.py`, `integration/test_llm_gateway_stub_kong.py` | - |
| 4 | Events | `textmatch.py`, `chat_pipeline/{__init__,sse,sse_schema}.py`, `docs/contracts/sse-events.json` | `helpers/fake_clock.py`, `chat_pipeline/{__init__,test_quote_offsets,test_sse_schema,test_sse_frames}.py` | 1 |
| 5 | Store and turn stream | `chat_pipeline/{store,turn_stream}.py`, `db/session.py`, `errors.py` (`ApiError`) | `chat_pipeline/fakes.py` (fake Valkey), `chat_pipeline/test_turn_stream.py` | 2, 4 |
| 6 | Pipeline | `chat_pipeline/pipeline.py` | `chat_pipeline/support.py`, `test_sse_order`, `test_steps`, `test_refusals`, `test_verify_gate`, `test_cache_rules`, `test_retrieval_only`, `test_gate_branch`, `test_budget_calls`, `test_turn_limits` | 3, 5 |
| 7 | Route and wiring | `api/{chat,envelope}.py`, `main.py`, `docs/repo-layout.md` | `unit/test_chat_route.py`, `test_lifespan.py`, `integration/test_chat.py`, `test_service_gate.py` | 6 |

## Tests

- Names per criterion are in "Criteria"; reuse and gaps per test are in TG, "Acceptance criteria".
- Extra tests: `C/test_quote_offsets.py::test_offsets_map_back`, `C/test_sse_frames.py::test_ping_only_on_silence`, `C/test_retrieval_only.py::test_at_most_six_sources`, `C/test_refusals.py::test_no_sentence_is_unverified`, `C/test_verify_gate.py::test_default_hook` (no citation, unknown label, `verifier_fail` logged with no text), `I::test_concurrent_same_key` (two equal POSTs and a repeat during the turn: one gateway call).
- `test_steps.py` and `test_sse_order.py` compare the whole list of (event, stage, state) with the rows of "Event order".
- Cassettes: `openai_answer_cited`, `_insufficient`, `_interrupted`, `_truncated` cover their cases; labels `S1`, `S2`, quotes `"q one"`, `"q two"`. No new cassette (`test_cassettes.py:83-84` pins the set): use `support.sse_reply` with `gateway_over`, or a fake gateway, for 4 sentences, curly quotes, `degraded` and pauses. One cassette per test; the replay fixture also catches a client that talks to a real localhost server.
- `FakeClock` and the ASGI driver are in PF 5 and ran. With the fake clock use fakes only, never real sockets, and advance in small steps.
- Seeds: set `tenants.llm_egress_ack = true`, else every turn is `refusal POLICY`; add chunks and versions that cover `as_of` (the seeded chunk is valid in 2020 only); "another user" needs a second user row.
- Valkey stopped = `VALKEY_URL` at a closed port. Do not use the `compose_only` marker: CI deselects it. A skip fails CI.
- `test_export_is_current` skips outside a checkout (`tests.spikes.IN_CHECKOUT`).

## Same-file risk

- E2-T15 is merged, so `gateway.py` is free. Nothing else runs beside T11 (`execution.md`, wave 6).
- Next tickets edit these files: T14 (`api/chat.py`, `main.py`), T16 (`main.py`, `config.py`), T17 (`pipeline.py`, `store.py`, a migration), T13 (`budget.py`, `transport.py`), T12 (`gateway.py`, `pipeline.py`).
- T13 may change only the budget implementation: `pipeline.py` and `gateway.py` must use the Protocol only.
- E3 builds on `sse-events.json`: after the merge a rename breaks it.

## Decisions

Contradictions first (ticket, arch, code), then open choices. "ASSUMPTION" marks what no source states.

1. **Line 110 against the steps table.** Line 110 writes one `status` between the last `citation` and `done`. Lines 73-84, 06 6.2 and ADR-081 want each stage to send its end when it really ends. The model call ends after its last sentence, and the checks end with that sentence, so two ends fall there: `answering done`, `verifying done`. No honest order has only one. Decision: the arch and the steps table win; read that `status` as "one or more". The test pins the exact list, which is stricter than the pattern. `verifying start` goes before the first `delta`: the check starts there, and E3-T8 closes the list as "6 steps" at the first sentence. **The acceptance check must use this reading; record it in `decision.md`.**
2. **SSE library.** Ticket and 11-tech-stack: `fastapi.sse`; D8: its ping is fixed. Use its response class, encoder and ping bytes with our own loop. No private name. The PR body is fixed by `ship.py`, so state the choice in the commit message and `decision.md`; 11-tech-stack needs a sage edit later.
3. **Telemetry.** 0.168.1 can log exception messages. Turn all four signals off in `create_app` ("no question text in logs or traces").
4. **`answer(principal, question, key)`** (arch 12.1) has no `conversation_id` or `as_of` and must raise 409, 404, 503. Use `answer(principal, ChatRequest, key)`, awaited.
5. **XREAD "15 s".** Read as the socket timeout; BLOCK is 12 s (equal values raise, PD 5).
6. **Shutdown "no longer than `TURN_DEADLINE_S`"**, but save and settle come after the deadline. Wait `turn_deadline_s + 5`; a turn that started before the shutdown has less than the full deadline left, so the criterion holds. `docker-compose.yml` has no `stop_grace_period`: set `75s` on `api` (slice 2). AWS `stopTimeout` is 120 s (arch 07).
7. **`decide` does not change**, but the no-score answer is in it. Put the new branch in `gate`, before `decide`. `similarity >= floor`, so NaN refuses.
8. **Errors.** The ticket says nothing reaches the handlers of `main.py`; FastAPI's default 422 returns the question, and a DB error in `get_principal` gives a plain 500. A custom `APIRoute` on the chat router maps: `ApiError` to its envelope; auth and cell errors are raised again; validation and `HTTPException` to 422 `INVALID_REQUEST` (code as in E2-T17); everything else to 503 `UNAVAILABLE`. It never reads `exc.errors()` or `exc.body`. CK ran this shape.
9. **Guard errors.** 413 and 422 come before the stream; `GUARD_ERROR` is an SSE `error`, not retryable (ASSUMPTION).
10. **Skipped steps.** The ticket asks for a `start` for each stage but also "an event goes out when the step really starts". A stage that never ran sends one `skipped`; E3-T7 keeps one entry per stage, so this is enough. When the gateway itself sends `retrieval_only`, `answering` had its `start`, then `skipped`.
11. **`meta`.** Sent after rerank, on a hit after the lookup, and before every `refusal`. An `error` before that point has no `meta`; the user's retry then uses a new key (E3-T7).
12. **Unknown label.** The parser already drops a citation with a label that was not sent (`parser.py:191`), so from the real gateway the pipeline sees only `citation_count`. Count 0 drops the sentence; a sentence with one good and one unknown label stays. The types are frozen; E6-T1 owns a stricter rule.
13. **`UNVERIFIED` after released sentences.** Sentences go out at once, so the refusal can follow some `delta`. The row is `refused` and keeps the released text, so a replay is equal.
14. **No sentence at all** (`done(stop)` or `length` with none): `refusal UNVERIFIED` (ASSUMPTION). At `length` the cut sentence counts as one dropped, so the turn is `partial` and is not cached.
15. **Quotes.** NFKC does not change curly quotes (PD 7), the criterion needs them. `src/textmatch.py` maps them; E6-T1 reuses it. Offsets are Python code points; say so in the schema, because JavaScript counts UTF-16 units.
16. **`store.py`** holds the SQL of T1, T2, T4 and the rebuild, so `pipeline.py` has only the stages. `source_meta` is in `retriever.py`, where the static SQL guard sees it. `envelope.py` is shared with `auth_exception_handler`; T14 reuses it.
17. **`RERANK_TOP_N` up to 100** against six labels: slice `[:6]`; no `le=6`, `test_rerank.py:380` sets 7.
18. **Quarantined version.** If only a quarantined version covers `as_of`, `source_meta` falls back to the passage's version (PD 3), as the ticket says. Ingest keeps such chunks out (arch 12.7).
19. **Outbox.** Arch stage 13 lists more rows; the ticket wants exactly one. `event_id` is a ULID in uuid form, not UUIDv7 (06 6.4): unique and in time order, as D7.
20. **Codes.** `retryable`: true for `UNAVAILABLE`, `UPSTREAM_INTERRUPTED`, `MALFORMED_OUTPUT`, `BUSY`; false for the rest (ASSUMPTION). `Busy` does not exist yet; E2-T12 adds its mapping.
21. **Small values** (ASSUMPTION): `Idempotency-Key` 1 to 255 visible ASCII characters; `jurisdiction` = the principal's jurisdictions joined by `", "`; `request_hash` = sha256 of `ChatRequest.model_dump_json()`; an exception in `reserve` ends the turn with `error UNAVAILABLE`, never with a paid call.
22. **Replay of `deciding`** has no `sources` when rebuilt from Postgres (ticket line 84): `sources` is optional in the schema.
23. **`SIMILARITY_FLOOR`** is commented out in `.env.example`, like `GATE_*`; a blank value stops the boot, as it does for them.
24. **`sse-starlette`** is removed: nothing imports it.
25. **Heartbeat.** It comes after 10 s without an entry, not on a fixed 10 s beat; the 30 s rule sees no difference.
26. **`check_input` has a second argument.** Arch 12.1 writes `check_input(text)`; E6-T2 builds `check_input(text, request_as_of)`, resolves the date and returns `error` with no text. Take the shape of E6-T2, because it is the later and more exact text, and `VerifyResult` with the kept `citations` of E6-T1. The size check of the route stays: a hook error `INPUT_TOO_LONG` would come after the stream started and be an SSE `error`.

**Changes against the parts.** GB and TG differed on the budget default: required, so a forgotten budget is a type error. AD and TG differed on the SSE helper: Decision 2, settled by PF. TS wrote the stream from two tasks with a lock; one writer task needs no lock and keeps Valkey off the live path. GB closed at `turn_deadline_s`, TS had no limit: Decision 6. TG wanted a blank `SIMILARITY_FLOOR=` and a validator: Decision 23. TG says fastapi is pinned only in `backend/`: the root lock pins it too. RG's `distance =` line is too long for ruff: use the text of PD 4. TS (g) has a second SQL for titles: use `source_meta` only. TS (h) verifies a hit before it cancels the retrieval: only the refetch comes before the cancel.

Follow-ups for the executor to file: the model sees the parent text but `refetch_cited_chunks` returns the child text, so E6-T1 must re-read the parent; a stored citation has the `as_of` version and not the passage's, so E6-T1 must add the passage's version to the cache entry before its verifier runs on a hit; `EmbedClient._request` (`embeddings.py:183-184`) and `rerank.py:145` have the same cancel shape (stub only); after the pin, E2-T16 can check `FastAPI(max_body_size=...)`; `KongTransport._writes` is not drained at shutdown (already with E2-T13).

## Unverified

- The pipeline, the store and the route as a whole were not run; only their risky pieces were (PF, PD, CK). The ASGI driver ran without uvicorn or a real socket. The image build on 0.168.1 was not run.
- The lost cancel was reproduced with a stub stream only; 80 real-socket cancels in E2-T6 did not hit it.
- The time of an OR-word search on a 16 KB question against `RETRIEVAL_TIMEOUT_MS=400` is not measured; too slow means `error UNAVAILABLE`.
- Real OpenAI replies, latency and the size of 6,100 input tokens: UNVERIFIED, live run E9-T1. Demo values: the hand-made E2-T7 cassettes and the key of `.env.integration`.
- `SIMILARITY_FLOOR` has no value until E5-T10; tests set their own.
- Whether Langfuse sets a global OpenTelemetry provider was not checked; Decision 3 makes it irrelevant for FastAPI's own signals.
- Docker's default stop time (thought to be 10 s) was not looked up; Decision 6 sets the value.
