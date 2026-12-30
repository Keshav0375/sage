# E2-T11 plan

Read before any slice. Code root: `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T11` (base `c6484e5`). Paths are relative to `backend/` unless they start with `/`, `docs/`, `.env`, `docker-compose` or `root`.

- R = `/Users/keshav/Projects/sage/.epic/finadvisor/E2-llm-gateway/E2-T11/research.md`. It wins over the part files; **this plan wins over R** where they differ.
- Part files with code that ran: `R`'s folder `research/` (`probe-data.md`, `probe-fastapi.md`, `gateway-budget.md`, `retrieval-gate.md`, `tests-guards.md`).
- Ticket: `/Users/keshav/Projects/sage/context/finadvisor/epic/E2-llm-gateway/tickets/E2-T11-answer-workflow-sse-mapper.md`.
- **Event order** = the table "Event order" in R. Tests pin those lists exactly (decision D18: ticket line 110's one `status` is "one or more").
- Rules for every slice: `from __future__ import annotations`; mypy strict; line length 100; no `str(exc)`, no traceback, no question, answer or passage text in a log (class name only); no `print`; no TODO; time only through asyncio and `loop.time()`; no DB session across a `yield` or a model call.
- Unit = `tests/chat_pipeline/` (C/), `tests/unit/`, `tests/llm_gateway/`; integration = `tests/integration/` (I = `tests/integration/test_chat.py`).
- `W` = `python3 /Users/keshav/Projects/sage/factory/sde/scripts/worktree.py run E2-T11` (write it out; exit 3 = run the same command again). `B` = `sh -c 'cd backend && <cmd>'`.
- Order: slices 1, 2, 3 first (independent), then 4, 5, 6, 7. Each commit leaves the unit suite green. No file is in two slices.

## Criteria

Ticket criteria in file order (ticket lines 110-138).

1. Event order, no citation before its delta, 31 s silence = 2 pings -> `C/test_sse_order.py::test_order_and_ping` (unit)
2. Refusal reasons, gateway not called, egress false = `POLICY` -> `C/test_refusals.py::test_refusal_reasons` (unit)
3. 3 of 4 dropped = `UNVERIFIED`; 1 of 4 = `partial` -> `C/test_verify_gate.py::test_dropped_sentences` (unit)
4. Mid-stream failure, repeat, 409, `Last-Event-ID: 3`, seq 0 status -> `I::test_failure_replay_resume` (integration)
5. No cache row; key inputs read once -> `C/test_cache_rules.py::test_no_cache_write` (unit), `I::test_no_cache_write` (integration)
6. Passages only, three sources -> `C/test_retrieval_only.py::test_passages_only` (unit)
7. Epoch not re-read, `embed_gen`, refusal `refused`, source documents -> `I::test_cache_key_and_sources`
8. DB down = 503 -> `I::test_db_down`
9. `citation.doc_version` valid on `as_of` -> `I::test_citation_version_on_as_of`
10. Six steps, skips, no text in facts -> `C/test_steps.py::test_each_stage_starts_and_ends`, `::test_cache_hit_skips`, `::test_refusal_and_passages_only`, `::test_facts_hold_no_text` (unit)
11. No exception text; schema export current -> `I::test_no_exception_text`, `C/test_sse_schema.py::test_export_is_current`
12. Normalized quote gives stored `cited_text`, title, section, licence -> `I::test_citation_fields_from_store`
13. One new conversation, none on replay -> `I::test_new_conversation`
14. Unknown or foreign conversation = 404 -> `I::test_foreign_conversation_404`
15. Second turn stays in the conversation -> `I::test_meta_conversation_id`
16. Cache hit replays, no gateway call -> `I::test_cache_hit_replay`
17. No rerank score, similarity floor -> `C/test_gate_branch.py::test_similarity_floor` (unit)
18. Stream entries, TTL, heartbeat, gap, silence, replay -> `C/test_turn_stream.py::test_entries_gap_and_replay` (unit)
19. Valkey stopped; foreign resume 404 -> `I::test_valkey_stopped`, `I::test_foreign_resume_404`
20. Reserve first, settle once, refused reserve -> `C/test_budget_calls.py::test_reserve_and_settle` (unit)
21. Retry needs `top_up` -> `tests/llm_gateway/test_retry_top_up.py::test_retry_needs_top_up` (unit)
22. Deadline; no held connection -> `C/test_turn_limits.py::test_deadline_and_no_held_connection` (unit; the real pool in criterion 23)
23. Shutdown waits for turns -> `I::test_shutdown_waits_for_turns`
24. seq 0 `expires_at` -> `I::test_seq0_expires_at`
25. One outbox row, no text -> `I::test_turn_completed_outbox`
26. Cache `get` blocks, embed already started -> `C/test_cache_rules.py::test_lookup_parallel_with_embed` (unit)
27. Gate with no score -> `tests/unit/test_gate.py::test_retrieval_only_branch` (unit)
28. `meta.message_id` = saved id, same on replay -> `I::test_meta_message_id`
29. User and assistant rows; next request holds them -> `I::test_history_rows`

Carried items (R "Carried items"):

| Item | Test | Slice |
|---|---|---|
| `turn_id`, `model`, `max_completion_tokens` filled | `C/test_budget_calls.py::test_gateway_request_fields` | 6 |
| one client, closed | `tests/test_lifespan.py::test_lifespan_builds_and_closes_the_clients` | 7 |
| close the stream before settle | `tests/llm_gateway/test_transport_ledger.py::test_aclosing_writes_the_row_before_exit` (and the order assert in `test_reserve_and_settle`) | 3, 6 |
| caller-cancel race | `tests/llm_gateway/test_retry.py::test_cancel_survives_a_failing_close` | 3 |
| XREAD client | `C/test_turn_stream.py`, `tests/test_lifespan.py` | 5, 7 |
| retrieval transaction ends before the model stream | `C/test_turn_limits.py::test_deadline_and_no_held_connection` | 6 |
| lone surrogate refused | `tests/unit/test_chat_route.py::test_http_errors` | 7 |
| 16 KB cap | `tests/unit/test_chat_route.py::test_http_errors` | 7 |
| `EmbedUnavailable` cause | `tests/integration/test_retrieval_sql.py::test_degrades_to_fts_only` | 2 |
| `RERANK_CANDIDATES` `ge=6` | `tests/test_settings.py::test_rerank_defaults` | 2 |
| never log `repr(GatewayRequest)` | `I::test_no_exception_text` | 7 |
| ids bound before retrieval | `C/test_budget_calls.py::test_ids_on_rerank_request` | 6 |

## Edits (in order)

### Slice 1: pin fastapi

Files: `pyproject.toml`, `poetry.lock`, root `poetry.lock`.

1. `pyproject.toml`: `fastapi = "0.168.1"`; delete the `sse-starlette` line and `"sse_starlette.*",` in the mypy override. (criterion 11, D8)
2. Relock with **Poetry 2.1.2**, no `--regenerate`: `python3 -m venv "$TMPDIR/p212" && "$TMPDIR/p212/bin/pip" install poetry==2.1.2`; `"$TMPDIR/p212/bin/poetry" lock` in `backend/`, then in the repo root (the root lock pins fastapi through the path dependency and no check catches a stale one); then `sync --with dev` in `backend/`.
   Expected diff in both locks: fastapi 0.136.1 -> 0.168.1, sse-starlette gone, starlette stays 1.11.2, content hash. Any other package moving = stop and report.

Tests: none new; the whole unit and integration suite is the test (measured green, R "Library facts").
Proof: `W -- B 'poetry check --lock && poetry run ruff check . && poetry run mypy src/'`; `W -- make test-unit`; `W --slot integration -- make test-integration`; `W -- grep -A1 'name = "fastapi"' poetry.lock backend/poetry.lock` (both 0.168.1); `W -- grep -c sse-starlette poetry.lock backend/poetry.lock` (0 and 0).
Commit: `[Fin-E2T11] Pin fastapi 0.168.1 for fastapi.sse and drop sse-starlette`

### Slice 2: settings, retriever, gate

Files: `src/config.py`, `.env.example`, `docker-compose.yml`, `src/retrieval/{interfaces,retriever,gate}.py`, `tests/test_settings.py`, `tests/unit/test_gate.py`, `tests/unit/test_rerank.py`, `tests/integration/test_retrieval_sql.py`.

3. `src/config.py`: `sse_ping_s: float = _env("SSE_PING_S", default=15, gt=0)`; `turn_deadline_s: float = _env("TURN_DEADLINE_S", default=60, gt=0)`; `similarity_floor: float | None = _env("SIMILARITY_FLOOR", default=None, ge=-1, le=1)`; `rerank_candidates` `gt=0` -> `ge=6`. No blank validator for the floor.
4. `.env.example`: `# SIMILARITY_FLOOR=` (commented, after `# GATE_GAP_MIN=`); `SSE_PING_S=15` and `TURN_DEADLINE_S=60` after `ANSWER_CACHE_TTL_S`, each with a one-line comment; the `RERANK_CANDIDATES` comment says "at least 6".
5. `docker-compose.yml`: in `x-backend-env` add `SIMILARITY_FLOOR:` after `GATE_GAP_MIN:`, `SSE_PING_S:` and `TURN_DEADLINE_S:` after `ANSWER_CACHE_TTL_S:`; on service `api` add `stop_grace_period: 75s`.
6. `interfaces.py` `RetrievalResult`: `embed_gen: int | None = None`, `top_similarity: float | None = None` (1 minus the smallest cosine distance of the dense leg).
7. `retriever.py`: apply the diff of `probe-data.md` "4. Retriever change" as written (`_LEG`, `dense_distance`, the two-line `distance =`, `embed_gen=int(gen)`). The embed handler becomes `except EmbedUnavailable as exc: log.warning("retrieval_degraded", reason="embed_unavailable", error=str(exc))` (that text is a status or a class name only, `embeddings.py:5`; comment it).
8. `retriever.py`, `source_meta` (SQL = `SOURCE_META` of `probe-data.md` "3", chunk predicates unaliased inside the subquery):
   ```python
   class SourceMeta(NamedTuple): document_id: UUID; title: str; licence_class: str; doc_version: UUID
   async def source_meta(session: AsyncSession, passages: Sequence[Passage], as_of: date
                         ) -> dict[tuple[UUID, UUID], SourceMeta]  # key (chunk_id, passage.doc_version)
   ```
9. `gate.py`: `GateDecision.reason` gains `"retrieval_only"`; `gate(passages, config=None, *, similarity: float | None = None, floor: float | None = None)` as in `retrieval-gate.md` "(b) `gate`". `decide` unchanged.

Signatures offered: `Settings.sse_ping_s/turn_deadline_s/similarity_floor`, `RetrievalResult.embed_gen/top_similarity`, `source_meta`, `SourceMeta`, `gate(..., similarity=, floor=)`.

Tests:
- `test_settings.py`: new `test_chat_settings` (defaults 15, 60, None; example holds `15`, `60`, no `SIMILARITY_FLOOR`; `"0.4"` loads; `"-1.5"`, `"1.5"`, `""` raise naming the key); add `SSE_PING_S`, `TURN_DEADLINE_S` to `test_non_positive_int_rejected`; `test_rerank_defaults` sets `"5"` instead of `"0"`.
- `tests/unit/test_gate.py:80-81`: expect `GateDecision(answer=False, reason="retrieval_only", score=None, gap=None)`. New `test_retrieval_only_branch`: floor None, and similarity None with floor 0.5 -> `retrieval_only`; 0.4 vs 0.5 -> refuse `LOW_CONFIDENCE`; 0.5 and 0.6 -> answer `DEGRADED`; NaN -> refuse; partly scored with floor and similarity -> refuse; `[]` -> `LOW_CONFIDENCE`.
- `tests/unit/test_rerank.py:107,110`: `"6"` and `first[:6]`; `:427-428`: `(False, "retrieval_only")`.
- `test_retrieval_sql.py` (asserts only, no new test function, the count stays 18): in `test_as_of_hard_filter`, inside `_as_app`: `old.embed_gen == 2`, `old.top_similarity == pytest.approx(1.0)`, `source_meta(session, old.passages, IN_2020)[(first, world.a["version"])]` has the `documents` row's `title` and `licence_class` and `doc_version == world.a["version"]`; `source_meta(session, [], IN_2020) == {}`. In `test_degrades_to_fts_only`: `down.top_similarity is None`, `late.top_similarity is None`, and under `capture_logs` (set `retriever.log` to a fresh `structlog.get_logger()` first) the `embed_unavailable` entry has `error == "down"`.

Proof: `W -- B 'poetry run pytest tests/test_settings.py tests/unit -q && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'`; `W --slot integration -- make test-integration PYTEST='poetry run pytest tests/integration/test_retrieval_sql.py'`.
Commit: `[Fin-E2T11] Add chat settings, retrieval similarity and source metadata, and the no-score gate branch`

### Slice 3: gateway and budget

Files: new `src/llm_gateway/budget.py`; `src/llm_gateway/gateway.py`; new `tests/llm_gateway/{test_budget,test_retry_top_up}.py`; `tests/llm_gateway/{support,test_retry,test_cassettes,test_transport_ledger}.py`; `tests/integration/test_llm_gateway_stub_kong.py`.

10. `budget.py` as `gateway-budget.md` "For the plan (a)": `TURN_INPUT_TOKENS = 6100`, `RERANK_COST_USD = Decimal("0.0011")`, `@dataclass(frozen=True) Reservation(month: date)`, `Budget(Protocol)` with async `reserve(tenant_id, turn_id, amount_usd: Decimal) -> Reservation | None`, `top_up(tenant_id, turn_id, amount_usd: Decimal) -> bool`, `settle(tenant_id, turn_id) -> None`; `AlwaysAllowBudget` (month = first day of the UTC month); `turn_amount_usd(settings: Settings) -> Decimal` (argument 4 of `cost_usd` is cached, 5 is cache write).
11. `gateway.py`: `LLMGateway(transport, settings, budget: Budget)`, required; `stream` returns `AsyncGenerator[GatewayEvent, None]`.
12. `gateway.py`, first lines of `except httpx.RequestError`: the cancel guard of `probe-data.md` "6" (`task.cancelling()` -> `raise asyncio.CancelledError from None`).
13. `gateway.py`, top-up before the retry: `if delay is not None and retries and await self._top_up(request, body):` then decrement, sleep, `continue`; else the existing `UNAVAILABLE` end. `async def _top_up(self, request, body) -> bool`: inside one `try`, `size = len(json.dumps(body, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode())`, `tokens = (size + 2) // 3` (`shortcut:` comment as in `transport.py`), `amount = cost_usd("openai", request.model, tokens, 0, tokens, request.max_completion_tokens)`, return `await self._budget.top_up(...)`; `except Exception` logs `budget_top_up_failed` with the class name, returns False.
14. Six constructors get `AlwaysAllowBudget()`: `support.py:257`, `test_retry.py:189`, `test_cassettes.py:94`, `test_transport_ledger.py:141` and `:179`, `test_llm_gateway_stub_kong.py:42`. `support.gateway_over(settings, handler, ledger=None, budget: Budget | None = None)`.

Signatures offered: `Budget`, `Reservation`, `AlwaysAllowBudget`, `turn_amount_usd`, `LLMGateway(transport, settings, budget)`, `gateway_over(..., budget=)`.

Tests:
- `test_budget.py::test_turn_amount_and_always_allow`: amount `== Decimal("0.014725")`; `reserve` month is day 1 of the UTC month; `top_up` True; `settle` returns None.
- `test_retry_top_up.py::test_retry_needs_top_up`: 500 + `top_up` False -> 1 request, `[error UNAVAILABLE]`; True -> 2 requests, exactly one `top_up(tenant_id, turn_id, amount)` with `n = (len(sent.content)+2)//3`, `amount = (n*Decimal("1.25") + 1200*Decimal("5.00")).scaleb(-6)`; `top_up` raising -> 1 request; role `aux` 500 -> `top_up` not called.
- `test_retry.py::test_cancel_survives_a_failing_close[cancel|deadline]`: copy the test of `probe-data.md` "6" (1 request; `CancelledError` / `TimeoutError`).
- `test_transport_ledger.py::test_aclosing_writes_the_row_before_exit`: FakeLedger; `async with contextlib.aclosing(gateway.stream(...))`, break at `done`; after the block and `drain`, the response is closed and there is exactly one row with `estimated` False.

Proof: `W -- B 'poetry run pytest tests/llm_gateway -q && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'`; `W --slot integration -- make test-integration PYTEST='poetry run pytest tests/integration/test_llm_gateway_stub_kong.py'`.
Commit: `[Fin-E2T11] Add the budget protocol, top up before a retry and keep a caller's cancel`

### Slice 4: events (after 1)

Files: new `src/textmatch.py`, `src/chat_pipeline/{__init__,sse,sse_schema}.py`, `docs/contracts/sse-events.json`; new `tests/helpers/fake_clock.py`, `tests/chat_pipeline/{__init__,test_quote_offsets,test_sse_schema,test_sse_frames}.py`.

15. `textmatch.py`: the module of `probe-data.md` "7" (`normalize(text) -> tuple[str, list[int], list[int]]`, `locate(quote, passage) -> tuple[int, int] | None`).
16. `sse_schema.py`: frozen pydantic models, `extra="forbid"`, `hide_input_in_errors=True`:
    - `Meta(turn_id: UUID, message_id: UUID, conversation_id: UUID, as_of: date, retrieval_degraded: bool)`
    - `SourceRef(title: str, section_path: str)`; `StatusFacts(cached: bool|None, passages: int|None, scored: int|None, kept: int|None, answer: bool|None, sources: list[SourceRef]|None, dropped: int|None)`, all default None
    - `Stage = Literal["checking","searching","reranking","deciding","answering","verifying"]`, `State = Literal["start","done","skipped","failed"]`; `Status(stage, state, duration_ms: int|None=None, facts: StatusFacts|None=None)`
    - `Delta(sentence: int, text: str)`; `Citation(sentence: int, chunk_id: UUID, doc_version: UUID, title: str, section_path: str, quote: str, cited_text: str|None, start: int|None, end: int|None, licence_class: str)` (no defaults; `start`/`end` description: "offsets in Unicode code points into the passage text sent")
    - `Refusal(reason: Literal["NO_FIRM_DOCUMENTATION","INSUFFICIENT_CONTEXT","UNVERIFIED","POLICY"])`; `Degraded(reason: Literal["answer_model_unavailable","retrieval_only"])`; `ErrorPayload(code: str, retryable: bool)`; `Done(finish_reason: Literal["stop","refusal","length","retrieval_only"], verification: Literal["partial"]|None=None)`
    - `EVENTS = {"meta": Meta, "status": Status, "delta": Delta, "citation": Citation, "refusal": Refusal, "degraded": Degraded, "error": ErrorPayload, "done": Done}`; `export_schema() -> str` = `json.dumps({name: m.model_json_schema() ...}, indent=2, sort_keys=True) + "\n"`; `if __name__ == "__main__": sys.stdout.write(export_schema())`.
17. `sse.py`: `@dataclass(frozen=True) SseEvent(seq: int, event: str, data: dict[str, Any])`; `encode(e: SseEvent) -> bytes` = `format_sse_event(data_str=json.dumps(e.data), event=e.event, id=str(e.seq))`; `async def sse_frames(events: AsyncIterator[SseEvent], ping_s: float) -> AsyncGenerator[bytes, None]`: keep one `pending = asyncio.ensure_future(anext(events, None))`; loop `done, _ = await asyncio.wait({pending}, timeout=ping_s)`; nothing done -> yield `KEEPALIVE_COMMENT` and keep the same `pending`; None -> return; else yield `encode` and renew. `except Exception` logs the class name and ends; `finally: pending.cancel()`.
18. Generate the file: `W -- sh -c 'mkdir -p docs/contracts && cd backend && poetry run python -m src.chat_pipeline.sse_schema > ../docs/contracts/sse-events.json'`.
19. `tests/helpers/fake_clock.py`: `FakeClock` of `tests-guards.md` "(b) Fake clock" (attribute `now`, `advance(seconds, step=0.5)`).

Signatures offered: `SseEvent`, `encode`, `sse_frames`, the models, `locate`, `FakeClock`.

Tests:
- `test_quote_offsets.py::test_offsets_map_back`: `passage[start:end]` equals the stored text for double spaces plus newline, curly quotes on either side, ligature `ﬁ`, `e` + U+0301, padded quote, non-breaking space; None for empty, blank, absent, other case, empty passage.
- `test_sse_schema.py::test_export_is_current`: `(REPO_ROOT / "docs/contracts/sse-events.json").read_text() == export_schema()`; `skipif(not IN_CHECKOUT)` (both from `tests.spikes`); the keys are the 8 event names.
- `test_sse_frames.py::test_ping_only_on_silence`: FakeClock, queue-fed source; an event after 10 s resets the timer (no ping at 15 s); 31 s of silence gives exactly two `b": ping\n\n"`; `encode` of seq 3 holds `event:`, `data:` (one line) and `id: 3`; None ends it.

Proof: `W -- B 'poetry run pytest tests/chat_pipeline -q && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'`.
Commit: `[Fin-E2T11] Add the SSE event schemas, the framing with its own ping and quote offsets` with body: "SSE: fastapi.sse of fastapi 0.168.1 (format_sse_event, KEEPALIVE_COMMENT, EventSourceResponse) with our own SSE_PING_S loop; sse-starlette is removed (11-tech-stack)."

### Slice 5: store and turn stream (after 2, 4)

Files: new `src/chat_pipeline/{store,turn_stream}.py`; `src/db/session.py`; `src/errors.py`; new `tests/chat_pipeline/{fakes,test_turn_stream}.py`.

20. `errors.py`: `class ApiError(FinAdvisorError)` with `__init__(self, status: int, code: str, message: str, retryable: bool = False)`, the four as attributes.
21. `db/session.py`: `async def dispose_engine(sessions) -> None`: `bind = getattr(sessions, "kw", {}).get("bind")`; `if isinstance(bind, AsyncEngine): await bind.dispose()` (tests pass mocks).
22. `store.py`: every SQL of the pipeline; each method opens its own session, `scope_session(session, principal)`, `async with session.begin()`.
    ```python
    @dataclass(frozen=True) class Opened:      new: bool; conversation_id: UUID
    @dataclass(frozen=True) class TurnContext: egress_ack: bool; acl_version: int; user_corpus_epoch: int
        public_corpus_epoch: int; embed_gen: int; today: date; history: list[GatewayMessage]
    @dataclass(frozen=True) class SavedTurn:   turn_id, conversation_id, user_message_id, message_id: UUID
        status: Literal["complete","refused","interrupted","failed"]; question: str | None
        events: Sequence[SseEvent]; model: str | None = None; chunk_ids: Sequence[UUID] = ()
        degraded: bool = False; refusal_code: str | None = None
    class TurnStore:  # __init__(self, db: async_sessionmaker[AsyncSession], settings: Settings)
        async def open_turn(self, principal, *, turn_id, message_id, conversation_id: UUID | None, request_hash: str) -> Opened
        async def context(self, principal, conversation_id: UUID) -> TurnContext
        async def save(self, principal, turn: SavedTurn) -> None
        async def seq0_status(self, principal, turn_id) -> str | None          # None: no visible row
        async def replay(self, principal, turn_id, after: int) -> list[SseEvent] | None
        async def source_meta(self, principal, passages, as_of) -> dict[tuple[UUID, UUID], SourceMeta]
        async def cited_chunks(self, principal, chunk_ids, as_of) -> dict[UUID, CitedChunk] | None
    class Packed(NamedTuple): content: str; citations: list[dict[str, Any]]; entries: list[dict[str, Any]]
    def pack(events: Sequence[SseEvent]) -> Packed
    def rebuild(content: str, citations: list[dict], entries: list[dict]) -> list[SseEvent]
    ```
    - SQL: `T1_*`, `T4_*` of `probe-data.md` "1" (T4_MESSAGE also writes `refusal_code`); history SQL of `research/api-db.md` "(e) Message ids"; context: `SELECT id, acl_version, corpus_epoch, active_embed_gen, llm_egress_ack, current_date AS today FROM tenants WHERE id = ANY(:ids)` with `[tenant, PUBLIC_TENANT_ID]` (`src.db.rls`; missing public row = epoch 0).
    - `open_turn`, one transaction under `asyncio.timeout(settings.db_connect_timeout_s)`; `ttl = settings.answer_cache_ttl_s`; `cid = conversation_id or uuid5(_CONVERSATION_NS, str(turn_id))`; seq 0 data `{"status":"running","conversation_id","message_id"}`. No row back: select; other hash -> `ApiError(409, "IDEMPOTENCY_KEY_REUSED", ...)`, else `Opened(False, stored id)`. New row with a given id that is not visible -> `ApiError(404, "NOT_FOUND", ...)` inside the transaction (rollback). No id given -> insert the conversation.
    - `pack`: skips `error`; `content` = delta texts joined by one space; delta entry payload `{sentence, start, end}` (code-point offsets in content); citation entry `{index}`; status payload without `facts.sources` (copy, never mutate the event); others whole. Entry = `{seq, event, payload}`. `rebuild` is the inverse.
    - `save`, one transaction: if `question` is not None, the `user` row (status `complete`) and the `assistant` row (id `message_id`, `content`/`citations` from `pack`, `prompt_version` = `PROMPT_VERSION` when `model` else None); seq 0 `data || {"status": "done" for complete/refused else "failed", "events": entries}`; only for complete/refused one outbox row `turn.completed` v1, `id = to_uuid(new_id(home_cell))`, payload `{turn_id, conversation_id, message_id, question_message_id, question_sha256, answer_sha256}`.
    - `replay`: None unless seq 0 status is `done` and the assistant row is `complete` or `refused`; else `rebuild(...)` filtered to `seq > after`.
    - `source_meta` calls `retriever.source_meta`; `cited_chunks` calls `answer_cache.refetch_cited_chunks`.
23. `turn_stream.py`: `HEARTBEAT_S=10.0`, `SILENCE_S=30.0`, `BLOCK_MS=12_000`, `STREAM_SOCKET_TIMEOUT_S=15.0`, `TTL_S=600`.
    - `stream_key(tenant_id, turn_id) -> str` = `fa:turn:{tenant_id}:{turn_id}`; `parse_last_event_id(value: str | None) -> int` = `int` only for `re.fullmatch(r"[0-9]{1,9}")`, else 0.
    - `async def write_stream(client: Valkey, key: str, queue: asyncio.Queue[SseEvent | None]) -> None`, the only writer: `async with asyncio.timeout(HEARTBEAT_S): item = await queue.get()`; `except TimeoutError` -> heartbeat `{last}-{n}` (n from 1, reset on each event; fields `{"event": "heartbeat", "data": "{}"}`); None -> return; event -> id `{seq}-0`, fields `event`, `data` (json). Each write is one `client.pipeline()` with `xadd(key, fields, id=...)`, `expire(key, TTL_S)`, `execute()`; `except Exception` logs `valkey_error`, operation, class name, and goes on.
    - `async def read_turn(*, client: Valkey, stream_client: Valkey, store: TurnStore, principal: Principal, turn_id: UUID, after: int, running: bool) -> AsyncGenerator[SseEvent, None]`: `last = after`, cursor `f"{after}-0"`. `running`: `stream_client.xread({key: cursor}, block=max(1, min(BLOCK_MS, ms left to the silence deadline)))`; else `client.xread({key: cursor})` without block. Silence deadline = `loop.time() + SILENCE_S`, reset by any entry. Heartbeat `{seq}-{n}`: `seq > last` = gap, else skip. Event: `seq != last+1` = gap; else yield, `last = seq`, return after `done` or `error`. Stop reading on: gap, an empty reply when not running or past the deadline, any `Exception` (log class name).
    - Fallback after that: `events = await store.replay(principal, turn_id, last)`; a list -> yield all; None -> yield `SseEvent(last+1, "error", {"code": "UPSTREAM_INTERRUPTED", "retryable": True})`; replay raising -> same id, `UNAVAILABLE`.
24. `tests/chat_pipeline/fakes.py`: `FakeValkey(calls: list[str] | None = None)` with `data`, `streams`, `ttls`, `blocks` (each `xread` block value), `broken: bool`, `get_gate: asyncio.Event | None`; async `get` (returns bytes; appends `"get"`; waits on `get_gate`), `set(name, value, ex=None)` (appends `"set"`), `pipeline()` (async context with `xadd`, `expire`, async `execute`), `xread(streams, block=None)` (RESP2 shape `[[key, [(b"1-0", {b"event":..., b"data":...})]]]`, `[]` on timeout; waits with asyncio so FakeClock drives it). `broken` makes every call raise `valkey.exceptions.ConnectionError`.

Signatures offered: all of 20-24.

Tests (`test_turn_stream.py`, FakeClock, FakeValkey, a stub store with `replay`):
- `::test_entries_gap_and_replay`: writer with seq 1, 2, then 25 s, then None -> key ids `1-0, 2-0, 2-1, 2-2`, TTL 600; reader yields only events up to `done`; `1-0, 3-0` -> 1, then the replayed events with seq > 1; same with replay None -> `[1, error UPSTREAM_INTERRUPTED retryable id 2]`, no `done`; `1-0, 2-1` = gap; 30 s without an entry (advance 31) -> fallback, `blocks` never above 12000; broken client -> fallback; `running=False` calls `client.xread` with block None and never `stream_client`.
- `::test_pack_rebuild_roundtrip`: `rebuild(*pack(events)) ==` the events without `error` and without `facts.sources`; content is the sentences joined by one space; no entry holds answer or quote text.
- `::test_last_event_id`: None, `""`, `"$"`, `"-1"`, ten digits -> 0; `"3"` -> 3.

Proof: `W -- B 'poetry run pytest tests/chat_pipeline tests/test_lifespan.py -q && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'`.
Commit: `[Fin-E2T11] Add the turn store and the Valkey turn stream with resume`

### Slice 6: pipeline (after 3, 5)

Files: new `src/chat_pipeline/pipeline.py`; new `tests/chat_pipeline/{support,test_sse_order,test_steps,test_refusals,test_verify_gate,test_cache_rules,test_retrieval_only,test_gate_branch,test_budget_calls,test_turn_limits}.py`. Uses the "offered" signatures of slices 2 to 5.

25. Types and hooks in `pipeline.py`:
    ```python
    class ChatRequest(BaseModel):  # extra="forbid", hide_input_in_errors=True
        conversation_id: UUID | None = None; message: str = Field(min_length=1); as_of: date | None = None
        # field_validator("message"): value.encode() (lone surrogate raises ValueError); "\0" raises
    @dataclass(frozen=True) class GuardResult: text: str|None=None; as_of: date|None=None; refusal: Literal["POLICY"]|None=None; error: str|None=None
    @dataclass(frozen=True) class VerifyResult: ok: bool; reason: str|None=None; citations: Sequence[CitationEvent]=()
    VerifySentence = Callable[[str, Sequence[CitationEvent], Sequence[GatewayPassage]], Awaitable[VerifyResult]]
    async def check_input(text: str, request_as_of: date | None) -> GuardResult   # GuardResult(text=text, as_of=request_as_of)
    async def verify_sentence(sentence, citations, retrieved) -> VerifyResult
    ```
    Default `verify_sentence`: no citation -> `VerifyResult(False, "no_citation")`; any `source` not a label of `retrieved` -> `(False, "unknown_source")`; else **`VerifyResult(True, citations=tuple(citations))`** (the `()` default would drop every sentence).
    ```python
    @dataclass(frozen=True) class ChatDeps:
        settings: Settings; db: async_sessionmaker[AsyncSession]; store: TurnStore; redactor: RegexRedactor
        budget: Budget; gateway: LLMGateway; embedder: Embedder
        make_retriever: Callable[[AsyncSession, Embedder], Retriever]; reranker: LunaRerankClient
        valkey: Valkey; valkey_stream: Valkey; turns: set[asyncio.Task[None]]
        check_input: Callable[[str, date|None], Awaitable[GuardResult]] = check_input
        make_verifier: Callable[[Principal, date], VerifySentence] = lambda principal, as_of: verify_sentence
    async def answer(deps: ChatDeps, principal: Principal, request: ChatRequest, idempotency_key: str) -> AsyncIterator[SseEvent]
    async def resume(deps: ChatDeps, principal: Principal, turn_id: UUID, after: int) -> AsyncIterator[SseEvent]
    ```
26. `resume`: `status = await store.seq0_status`; None -> `ApiError(404, "NOT_FOUND", ...)`; return `read_turn(client=valkey, stream_client=valkey_stream, ..., running=status == "running")`.
27. `answer` (awaited, so errors come before the stream): `len(message.encode()) > MAX_MESSAGE_BYTES = 16_384` -> `ApiError(413, "INPUT_TOO_LONG", ...)`; `turn_id = uuid5(_TURN_NS, f"{tenant}:{user}:{key}")`; with no `await` between, `user_message_id`, then `message_id`, each `to_uuid(new_id(settings.home_cell))`; `request_hash = sha256(request.model_dump_json())`; `open_turn`; not new -> `return await resume(deps, principal, turn_id, 0)`; else create the turn task, add it to `deps.turns` with `add_done_callback(deps.turns.discard)`, return a generator that drains the client queue until None.
28. Turn task. State: `seq`, emitted events, client and writer queues (unbounded), open stages with start times, `kept`, `dropped`, `released` (any delta sent), `status`, `question`. `_emit(name, payload_model)`: `seq += 1`; `SseEvent(seq, name, payload.model_dump(mode="json", exclude_unset=True))`; append; `put_nowait` to both queues (no await). Status: `_start(stage)`, `_end(stage, state="done", facts=None)` with `duration_ms = round((loop.time()-t0)*1000)`, `_skip(*stages)` = one `skipped`, `duration_ms=0`, no `start`, no facts.
    Run: start `write_stream(deps.valkey, stream_key(...), writer_queue)` as a task; bind `tenant_id`, `turn_id` (strings) in structlog contextvars (`request_id` is already copied). No `await` comes before the outer `try`. Exact nesting:
    ```python
    try:
        try:
            async with asyncio.timeout(settings.turn_deadline_s) as deadline:
                await stages()
        except Exception as exc:
            task = asyncio.current_task()   # cancelling(): cleanup replaced the CancelledError
            stopped = deadline.expired() or (task is not None and task.cancelling() > 0)
            code = "UPSTREAM_INTERRUPTED" if stopped else exc.code if isinstance(exc, _TurnFailed) else "UNAVAILABLE"
            log.warning("turn_failed", error_type=type(exc).__name__, code=code)
            _fail(code)
        except asyncio.CancelledError:      # shutdown; the deadline arrives above as TimeoutError
            _fail("UPSTREAM_INTERRUPTED")
            raise
    finally:
        try:
            await _save_and_cache()
        finally:
            try:                            # always, once, also with no reservation
                await _bounded(deps.budget.settle(principal.tenant_id, turn_id), deps.turns)
            except Exception as exc:
                log.warning("settle_failed", error_type=type(exc).__name__)
            finally:
                client_queue.put_nowait(None)
                writer_queue.put_nowait(None)
                try:
                    await asyncio.wait({writer}, timeout=2.0)
                finally:
                    writer.cancel()         # no-op when done
    ```
    `_fail(code)`: nothing if `done` or `error` was already emitted; else end each open stage `failed` in opening order, then emit one `error` with `retryable` = code in {UNAVAILABLE, UPSTREAM_INTERRUPTED, MALFORMED_OUTPUT, BUSY}. No `done` after `error`.
    `_save_and_cache()`: `status = self.status or ("interrupted" if released else "failed")`; `await _bounded(deps.store.save(principal, SavedTurn(...)), deps.turns)`, on any `Exception` (the time limit too) one retry, then a log line and return (the message ids are fixed, so a retry after a late commit fails on the key and writes nothing twice). Then, when cacheable (item 37), `_bounded(put(...), deps.turns)`. Each step catches its own `Exception` and logs the class name only.
    Time limit, also in `pipeline.py`:
    ```python
    STORE_LIMIT_S = 2.0

    async def _bounded(call: Coroutine[Any, Any, None], tasks: set[asyncio.Task[None]]) -> None:
        task = asyncio.create_task(call)
        tasks.add(task)                     # strong reference while an abandoned call unwinds
        task.add_done_callback(tasks.discard)
        task.add_done_callback(lambda t: None if t.cancelled() else t.exception())  # else asyncio logs its text
        try:
            done, _ = await asyncio.wait({task}, timeout=STORE_LIMIT_S)
        finally:
            task.cancel()                   # no-op when done; never awaited, so a hung call cannot hold the turn
        if not done:
            raise TimeoutError
        task.result()
    ```
    Not `asyncio.timeout` around the call: it waits for the cancel to finish, and on a frozen database that can hang (`decision.md`, E2-T7 review).
29. Stage `checking`: `_start`; `redacted = (await asyncio.to_thread(deps.redactor.redact, message)).redacted_text`; `guard = await deps.check_input(redacted, request.as_of)`. A raise in either, `guard.error`, or `text is None and refusal is None` -> `_TurnFailed(guard.error or "GUARD_ERROR")`, `question` stays None (no message rows). `question = guard.text if not None else redacted`; `ctx = await store.context(...)`; **`as_of = guard.as_of or ctx.today`, computed before any refusal**; `_end`. `guard.refusal` or `not ctx.egress_ack` -> `meta` (`retrieval_degraded=False`, that `as_of`), refusal `POLICY`; nothing paid, no reserve.
    `_refuse(reason)`: emit `refusal`, `done(finish_reason="refusal")`, `status="refused"`, `refusal_code=reason`.
30. Reserve and `searching`: `reservation = await budget.reserve(tenant, turn_id, turn_amount_usd(settings))` (a raise ends `UNAVAILABLE`); if not None bind `budget_month=reservation.month.isoformat()` **before any `create_task`**. `_start("searching")`. Only with empty `ctx.history`: build the key once with `answer_cache.cache_key(question=question, tenant=principal.tenant_id, tier=principal.tier, jurisdictions=principal.jurisdictions, acl_version=ctx.acl_version, user_corpus_epoch=ctx.user_corpus_epoch, public_corpus_epoch=ctx.public_corpus_epoch, as_of=as_of, embed_gen=ctx.embed_gen, prompt_version=PROMPT_VERSION, model=settings.answer_model)` (keyword-only, `src/cache/answer_cache.py:59`); `get` and `put` use that object. `_retrieve()` owns its session (`async with deps.db()`, `scope_session`, `deps.make_retriever(session, embedder).retrieve(principal, question, as_of)`); `embedder` = `deps.embedder`, or `_NoEmbed` (raises `EmbedUnavailable`) when the reservation is None. Run it as a task in parallel with `_lookup()`, cancel and await it with the block of `research/turn-stream-cache.md` "(h)".
    `_lookup()`: `answer_cache.get`; parse `answer` as a list of str, each stored citation with `Citation.model_validate`; `store.cited_chunks(hit.chunk_ids)`; label distinct chunk ids `S1`.. in order; build `retrieved` (`text` = re-read content) and one `CitationEvent` per stored citation. Anything that fails = miss. Cancel the retrieval only after this passed.
31. Cache hit: `_end("searching", facts={cached: True, passages: len(hit.chunk_ids)})`; `meta` (degraded False); `_skip("reranking","deciding","answering")`; run each stored sentence i with its citations through `_release` (item 34); the end rules (35); the stored `Citation` payload goes out for each kept event; `model = answer_model`, `chunk_ids = hit.chunk_ids`.
32. Miss: `searching` facts `{cached: False, passages: len(result.passages)}`. `reranking`: none for zero passages (no event at all); reservation None -> `_skip`; else `_start`, `rerank_passages(question, result.passages, deps.reranker, settings)`, then `failed` if `reranked.degraded` else `done {scored: non-None scores, kept: len}`. Kept = reranked or `result.passages`; `send = kept[:6]`. `rerank_degraded = False`, set to `reranked.degraded` only when `rerank_passages` ran (not for zero passages or a refused reserve). Emit `meta` with `retrieval_degraded = result.degraded or rerank_degraded`.
    `deciding`: `_start`; `decision = gate(kept, similarity=result.top_similarity, floor=settings.similarity_floor)` (reservation None: `gate(send, similarity=None, floor=...)`); `metas = await store.source_meta(principal, send, as_of)`; `sources` = the `send` passages that have a row. `answer = bool(sources) and decision.answer`; `_end` with `{answer}` plus `sources: [{title, section_path}]` only when answer. No sources, or refused with reason other than `retrieval_only` -> `_refuse("NO_FIRM_DOCUMENTATION")`. `retrieval_only` -> `_skip("answering","verifying")`, passages only (36).
33. `answering`: labels `S1`..`S6` from a `tuple[Literal[...], ...]` in `sources` order; `GatewayPassage(label, chunk_id, doc_version=passage.doc_version, title=meta.title, section_path, text)`; `GatewayRequest(request_id=<bound request_id or str(turn_id)>, tenant_id, turn_id, role="answer", model=settings.answer_model, system=load_static_policy(), messages=ctx.history, passages, question, as_of, max_completion_tokens=settings.answer_max_completion_tokens, prompt_version=PROMPT_VERSION, jurisdiction=", ".join(principal.jurisdictions))`. `_start`; `async with contextlib.aclosing(deps.gateway.stream(req)) as events:` read to the end. `DeltaEvent`: hold until `citation_count` citations arrived (0: at once), then `_release`. `RefusalEvent`: remember reason. `DegradedEvent`: set degraded; emit at once if `answer_model_unavailable`; `retrieval_only` is only remembered. `ErrorEvent`: `_TurnFailed(code)`. `UsageEvent`: ignore. No `DoneEvent` at the end: `_TurnFailed("UPSTREAM_INTERRUPTED")`. `model = answer_model` once the call starts; `chunk_ids` = sent chunk ids.
    Gateway `retrieval_only`: `_end("answering","skipped")`, `_skip("verifying")`, passages only; `model = None`.
34. `_release(index, text, citation_events, retrieved, payload_of)`, shared by live and hit: first call does `_start("verifying")` (before the first delta); `result = await verifier(...)` (`deps.make_verifier(principal, as_of)`, once per turn); ok with no citation = `no_citation`; not ok: `dropped += 1`, `log.warning("verifier_fail", reason=..., sentence=index)`; else `delta{sentence:index, text}`, one `citation` per `result.citations` item via `payload_of`, `kept += 1`. The sentence index is the gateway's (not renumbered).
    Live `payload_of(c)`: passage and meta of `c.source`; `span = textmatch.locate(c.quote, passage.text)`; `Citation(sentence, chunk_id, doc_version=meta.doc_version, title, section_path, quote=c.quote, cited_text=passage.text[start:end] or None, start, end, licence_class)`, all passed explicitly (null stays in the JSON).
35. End rules: on `length` first `dropped += 1` and log `verifier_fail` `token_limit`. End `answering` done (live). Model refusal -> end `verifying` if open, `_refuse(reason)`. Else end `verifying` if open with `{kept, dropped}`; `kept + dropped == 0` or `dropped * 2 > kept + dropped` -> `_refuse("UNVERIFIED")`; else `done(finish_reason="stop"|"length", verification="partial" only if dropped)`, `status="complete"`.
36. Passages only: `degraded{reason:"retrieval_only"}`; for passage i in `sources`: `delta{sentence:i, text}` and `citation` with `quote` = `cited_text` = text, `start=0`, `end=len(text)`, `doc_version` of the meta; `done{finish_reason:"retrieval_only"}`; `status="complete"`, `model=None`. No `verify_sentence`.
37. Cacheable (all true): no hit, empty history, finish `stop`, `status="complete"`, not passages only, `dropped == 0`, neither retrieval nor rerank degraded, no `DegradedEvent`, `result.embed_gen == ctx.embed_gen`. `put(deps.valkey, principal.tenant_id, key, json.dumps(sentences), [citation payload dicts], distinct document_ids of the cited chunks, "complete", ttl_s=settings.answer_cache_ttl_s)`, after the save.

Signatures offered: `ChatRequest`, `ChatDeps`, `answer`, `resume`, `GuardResult`, `VerifyResult`, `tests/chat_pipeline/support.py`: `FakeDb` (async-context factory with `.open` count, yields an object whose `sync_session` is a real `sqlalchemy.orm.Session()`), `FakeStore` (the 7 `TurnStore` methods; records calls in a shared `calls` list; keeps `saved`), `FakeRetriever` (calls `embedder.embed`, returns a canned `RetrievalResult`; `EmbedUnavailable` -> degraded, `top_similarity=None`), `FakeReranker` (`rerank()`), `FakeEmbedder`, `FakeGateway` (scripted events, can pause, records requests), `FakeBudget`, `build_deps(**overrides) -> ChatDeps`, `run(deps, request=None, key="k1") -> list[SseEvent]`, `shape(events) -> list[tuple]` = `(event,)` or `("status", stage, state)`.

Test notes: with FakeClock use fakes only and first `await` a real event (the fake is paused) before `advance`, because redaction runs in a thread. For durations the fakes add to `clock.now` themselves. Set `pipeline.log` to a fresh `structlog.get_logger()` before `capture_logs`. Real parser: `gateway_over(settings, handler)` with `sse_reply`, or `replay` (`from tests.helpers.http_replay import replay  # noqa: F401`, one cassette per test, quotes `q one`/`q two`). Thresholds 0.68/0.38: rerank scores 0.99 then 0.1 answer, all 0.1 refuse.

Tests:
- `test_sse_order.py::test_order_and_ping`: `openai_answer_cited` with the real gateway; `shape` equals the "cited" row, ids 1..n consecutive, each `citation` after the `delta` of its sentence; with a paused gateway behind `sse_frames(events, 15)`, 31 s of silence gives two pings.
- `test_steps.py::test_each_stage_starts_and_ends`: six stages, `start` then `done` in the table's order, exact `duration_ms` from the added clock time, the facts keys of the ticket table. `::test_cache_hit_skips`: the "cache hit" row, `{cached: true, passages: n}`, three `skipped` with `duration_ms` 0, `verifying {kept, dropped: 0}`, no gateway call. `::test_refusal_and_passages_only`: the exact rows "refusal: no passages", "refusal: gate", "no rerank score, passages only", "reserve refused, no hit", "passages only from the gateway"; also the "error" row (gateway `ErrorEvent`). `::test_facts_hold_no_text`: marker words in question, answer, a dropped sentence, passage text and the prompt (`monkeypatch.setattr(pipeline, "load_static_policy", lambda: marker)`; assert the recorded `GatewayRequest.system` is the marker) appear in no `status`; a refusing gate has no `sources`.
- `test_refusals.py::test_refusal_reasons`: `openai_answer_insufficient` -> `INSUFFICIENT_CONTEXT`; no passages, and low scores -> `NO_FIRM_DOCUMENTATION`, gateway 0 calls; egress false -> `POLICY`, no embed, rerank, gateway or `reserve`, `meta.as_of == ctx.today`; guard `refusal` with `as_of` None -> today, with a date -> that date. `::test_no_sentence_is_unverified`: `sufficient=true` with no sentence -> `UNVERIFIED`, no `verifying`. `::test_guard_fails_closed`: redactor raises -> `error GUARD_ERROR`, saved `question` None, `failed`.
- `test_verify_gate.py::test_dropped_sentences`: 4 sentences; 3 uncited -> `refusal UNVERIFIED`; 1 uncited -> `verification: partial`, its text in no `delta`. `::test_default_hook`: ok result's `citations == tuple(input)`; no citation; unknown label; `verifier_fail` logged with no text. `::test_truncated_is_partial`: `openai_answer_truncated` -> `done length`, `partial`, no cache `set`.
- `test_cache_rules.py::test_no_cache_write`: first a clean turn **does** write one `fa:ac:{tenant}:` key; then none for degraded retrieval, degraded rerank (floor set, similarity above), refusal, partial, history (also no `get`), other `embed_gen`, `answer_model_unavailable`; `store.context` once, before retrieval. `::test_lookup_parallel_with_embed`: `get_gate` closed, the embedder has started; then release; `FakeDb.open == 0` at the end.
- `test_retrieval_only.py::test_passages_only`: (a) gateway `degraded retrieval_only` + `done`; (b) the same with an embedder raising `EmbedUnavailable`; (c) reranker with no score, gateway 0 calls. Each: `degraded`, one `delta` + `citation` per passage with `quote == text`, `done retrieval_only`, nothing else of the answer, no cache key, saved `model` None. `::test_at_most_six_sources`: `RERANK_TOP_N=7`, 7 passages, 6 deltas.
- `test_gate_branch.py::test_similarity_floor`: no score; floor unset, or `top_similarity` None -> passages only, gateway 0 calls; below -> `refusal NO_FIRM_DOCUMENTATION`; equal and above -> gateway called, `meta.retrieval_degraded` true, no cache key.
- `test_budget_calls.py::test_reserve_and_settle`: one shared call list; `reserve` before the cache `get` and before the first Kong request; `settle` exactly once after a full turn, a gateway error, a disconnect (close the iterator, await `deps.turns`) and the deadline, each time after the gateway stream closed; reserve None with a stored entry -> the cached answer; without -> passages only; in both no gateway, embed or rerank call. `::test_gateway_request_fields` (`ANSWER_MAX_COMPLETION_TOKENS=777`): `turn_id == meta.turn_id`, `model == settings.answer_model`, `max_completion_tokens == 777`. `::test_ids_on_rerank_request`: real `LunaRerankClient` + `KongTransport` over `MockTransport` with `FakeLedger`, `request_id` bound by the test: the request has `X-FA-Request-Id`, `X-FA-Tenant-Hash`; the ledger row has `turn_id` and `month`.
- `test_turn_limits.py::test_deadline_and_no_held_connection`: gateway sends one sentence, then hangs; `FakeDb.open == 0` while it hangs; advance 61 s -> `answering failed`, `verifying failed`, `error UPSTREAM_INTERRUPTED` retryable; saved `interrupted`; `settle` once.
- `test_turn_limits.py::test_cancel_while_save_hangs[first|retry]`: `deps.store.save` patched to set an event and wait for ever (`retry`: the first call raises, the second hangs); take `task = next(iter(deps.turns))` right after `answer`, before any other await; await the event, `task.cancel()`, `await asyncio.wait({task})`. `task.cancelled()`; the client iterator ends, its last event is `done` and there is no `error`; `settle` once; a spy in place of `pipeline.write_stream` got the `None`; `deps.turns` is empty.
- `test_turn_limits.py::test_cancel_during_stream`: gateway sends one sentence, then hangs; read up to the `delta`, `task.cancel()`: `answering failed`, `verifying failed`, exactly one `error UPSTREAM_INTERRUPTED` retryable, no `done`, the iterator ends; saved `interrupted`; `settle` once.
- `test_turn_limits.py::test_hanging_save_and_put_end` (FakeClock, no cancel): `save` never returns, advance 5 s: two `save` calls, `settle` once, the iterator ends; the same with `answer_cache.put` patched to hang, advance 3 s.

Proof: `W -- B 'poetry run pytest tests/chat_pipeline -q && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'`.
Commit: `[Fin-E2T11] Add the answer workflow with the eight events`

### Slice 7: route and wiring (after 6)

Files: new `src/api/{chat,envelope}.py`; `src/main.py`; `docs/repo-layout.md`; new `tests/unit/test_chat_route.py`, `tests/integration/test_chat.py`; `tests/test_lifespan.py`; `tests/test_service_gate.py`.

38. `api/envelope.py`: `error_response(status: int, code: str, message: str, retryable: bool, headers: dict[str, str] | None = None) -> JSONResponse` with the body of `main.auth_exception_handler`; that handler now calls it.
39. `api/chat.py`: `class ChatRoute(APIRoute)`, `get_route_handler` wraps the original: auth errors (`AuthenticationError`, `AuthUnavailableError`, `WrongCellError`) re-raise; `ApiError` -> its envelope; `RequestValidationError` and `starlette.exceptions.HTTPException` -> 422 `INVALID_REQUEST`; any other `Exception` -> 503 `UNAVAILABLE` retryable, log class name only. Fixed messages; never read `exc.errors()` or `exc.body`. `router = APIRouter(prefix="/v1", route_class=ChatRoute)`:
    - `POST /chat`, `operation_id="chat"`: `body: ChatRequest`, header `Idempotency-Key` (required, 1-255, `^[\x21-\x7e]+$`), `principal = Depends(get_principal)`; `events = await answer(request.app.state.chat, ...)`.
    - `GET /chat/{turn_id}/events`, `operation_id="chat_events"`: `turn_id: UUID`, header `Last-Event-ID: str | None`, owner through `resume(..., parse_last_event_id(value))`.
    - Both return `EventSourceResponse(sse_frames(events, settings.sse_ping_s), headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})`; **no `response_class=`** on the decorator. No business logic here.
40. `main.py` `create_app`: `FastAPI(..., telemetry={"tracing": False, "metrics": False, "logs": False, "operation_spans": False})`; include the chat router next to the probes router.
41. `main.py` `lifespan`: after the tracer, `app.state.valkey_stream = build_valkey(settings, socket_timeout_s=STREAM_SOCKET_TIMEOUT_S)`; `turns: set[asyncio.Task[None]] = set()`; `async with build_http_client() as http:` build `KongTransport(settings, http, Ledger(app.state.db))`, one `AlwaysAllowBudget`, `app.state.chat = ChatDeps(..., gateway=LLMGateway(transport, settings, budget), embedder=EmbedClient(settings, transport, InMemoryEmbeddingCache()), make_retriever=lambda session, embedder: Retriever(session, embedder, settings), reranker=LunaRerankClient(transport, settings), ...)`; log `verification_off` once (full verification is off until E6-T1); `yield`; then, still inside the `async with`, wait for the turns (`SHUTDOWN_GRACE_S = 5.0`, `SHUTDOWN_CANCEL_S = 8.0` in `main.py`):
    ```python
    if turns:
        _, pending = await asyncio.wait(set(turns), timeout=settings.turn_deadline_s + SHUTDOWN_GRACE_S)
        if pending:
            for task in pending:
                task.cancel()
            await asyncio.wait({asyncio.gather(*pending, return_exceptions=True)}, timeout=SHUTDOWN_CANCEL_S)
    ```
    A cancelled turn sends `error`, saves, settles and ends both queues (item 28); `return_exceptions=True` keeps its `CancelledError` out of the lifespan. The outer `wait` returns at its timeout whatever the tasks do, so the whole wait is at most `turn_deadline_s + 13` s (73 s with the default, under `stop_grace_period: 75s`). Then, after the client closes: tracer shutdown, `dispose_engine(app.state.db)`, `valkey_stream.aclose()`, `valkey.aclose()`.
42. `docs/repo-layout.md`: rows for `backend/src/chat_pipeline/`, `backend/src/api/chat.py` and `envelope.py`, `backend/src/textmatch.py`, `budget.py` in the `llm_gateway/` row, `docs/contracts/`.
43. `tests/test_lifespan.py`: `build_valkey` patched with `side_effect=[client, blocking]`; the old test asserts two calls, the second with `socket_timeout_s=15.0`, both closed, no other call. New `::test_lifespan_builds_and_closes_the_clients`: patch `src.main.build_http_client` with a real `httpx.AsyncClient`; `app.state.chat` set, one transport shared by gateway, embedder, reranker; `is_closed` after exit; `capsys` holds `verification_off`.
44. `tests/test_service_gate.py` `ADDED_INTEGRATION`: `# The chat route and turn over Postgres and Valkey (E2-T11).` `"integration/test_chat.py": 19,` (count again after writing).
45. `tests/unit/test_chat_route.py` (app from `create_app()` without lifespan, `app.state.chat` = `support.build_deps()`, `get_principal` overridden):
    - `::test_http_errors`: 16,385 bytes -> 413 `INPUT_TOO_LONG`, no `open_turn`; 16,384 passes; raw body `{"message":"MARKER\ud800"}`, a NUL, bad JSON, an extra field, a missing header -> 422 `INVALID_REQUEST`; `open_turn` raising `OSError("MARKER")` -> 503 `UNAVAILABLE` retryable; `ApiError` 409 passes through; `MARKER` is in no body.
    - `::test_stream_headers`: 200, `text/event-stream`, both headers.
46. `tests/integration/test_chat.py`: `pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("postgres_available")]`; no `compose_only`; 19 unparametrized tests. Setup helper: env as `test_principal.running_api` (fa_app, `world.database`), `VALKEY_URL=TEST_VALKEY_URL` (request the `valkey` fixture), `app = create_app()`, `async with lifespan(app)`, override `get_principal` with `Principal(tenant, user, "sub", "advisor", 2, ("US","UK"))`, then `app.state.chat = dataclasses.replace(app.state.chat, make_retriever=..., reranker=..., gateway=..., budget=...)`. Fake retriever returns seeded chunk ids; model calls are a fake or `gateway_over` or one cassette per test. Seeds: `UPDATE tenants SET llm_egress_ack = true`; own chunks and versions that cover the date used (`_row`, `_insert`, `_years(2020, None)`; the seeded ones cover 2020 and 1990 only). ASGITransport buffers the body, which is enough here. For logs re-bind each module `log` after lifespan start and also read `capsys`.

| Test | Asserts |
|---|---|
| `test_failure_replay_resume` | interrupted stream -> `error UPSTREAM_INTERRUPTED`, message `interrupted`, no `fa:ac:` key; same key and body replays, 1 gateway call; other body 409; resume with `Last-Event-ID: 3` only seq > 3; one `turn_events` row, `data.status` `failed`; a full turn (new key) `done` |
| `test_no_cache_write` | degraded, refused, partial, history turns leave no new `fa:ac:` key |
| `test_cache_key_and_sources` | the fake retriever bumps the corpus epoch mid-turn: the entry is under the old key; other `embed_gen` stores nothing; gate refusal row is `refused`; `source_document_ids` = documents of the cited chunks |
| `test_db_down` | app DB at a closed port: 503 `UNAVAILABLE` envelope |
| `test_citation_version_on_as_of` | versions v1 (2020, superseded), v2 (2021-, active), chunk `version_last_id` v2, `as_of` 2020-06-01 -> `citation.doc_version` v1 |
| `test_no_exception_text` | retriever raising `RuntimeError(question)` and a gateway raising with it: marker in no log line and no response |
| `test_citation_fields_from_store` | quote differs by spacing and curly quotes: `cited_text == stored[start:end]`; `title`, `section_path`, `licence_class` equal the rows |
| `test_new_conversation` | one new row for the principal, its id in `meta`; replay adds none; SSE headers present |
| `test_foreign_conversation_404` | unknown id and a second user's conversation: 404, 0 model calls, no new row in `conversations`, `messages`, `turn_events` |
| `test_meta_conversation_id` | second turn with `meta.conversation_id` stored there, same id returned |
| `test_cache_hit_replay` | same sentences and citation payloads in order, 0 gateway calls on the second |
| `test_valkey_stopped` | `VALKEY_URL` at a closed port: turn ends `done`; resume replays the saved message |
| `test_foreign_resume_404` | another user's `GET .../events` -> 404 |
| `test_shutdown_waits_for_turns` | gateway waits on an event: `pool.checkedout() == 0`, lifespan exit not done; release: exit after messages saved and `settle`; a hanging gateway with `TURN_DEADLINE_S=1` holds exit no longer than the deadline plus a margin |
| `test_seq0_expires_at` | `expires_at - answer_cache_ttl_s` lies between two DB `now()` reads |
| `test_turn_completed_outbox` | exactly one `outbox` row of type `turn.completed`, v1, payload without question or answer text (filter the type: `world` seeds others) |
| `test_meta_message_id` | equals the assistant row id; replay sends the same |
| `test_history_rows` | one `user`, one `assistant` row; the next turn's `GatewayRequest.messages` holds both texts |
| `test_concurrent_same_key` | two equal POSTs with `asyncio.gather` and a repeat while the gateway waits: 1 gateway call, same `turn_id` |

Signatures offered: none (last slice).
Proof: `W -- B 'poetry run pytest tests/unit/test_chat_route.py tests/test_lifespan.py tests/test_service_gate.py tests/unit/test_import_rules.py -q && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'`; `W --slot integration -- make test-integration PYTEST='poetry run pytest tests/integration/test_chat.py'`; then the full proof run below.
Commit: `[Fin-E2T11] Add POST /v1/chat and the resume route, and wire the model clients in lifespan`

## Also touched

| File | Slice | Why |
|---|---|---|
| `backend/poetry.lock`, root `poetry.lock` | 1 | fastapi pin |
| `.env.example`, `docker-compose.yml` | 2 | three settings, `stop_grace_period: 75s` |
| `tests/test_settings.py` | 2 | new keys, `ge=6` |
| `tests/unit/test_gate.py:80-81`, `tests/unit/test_rerank.py:107,110,427-428` | 2 | gate branch, `ge=6` |
| six `LLMGateway` constructors | 3 | required budget |
| `docs/contracts/sse-events.json` | 4 | new contract |
| `tests/test_lifespan.py`, `tests/test_service_gate.py` `ADDED_INTEGRATION`, `docs/repo-layout.md` | 7 | second Valkey client, new integration file, new package |

No edit: `.env.integration`, `tests/conftest.py` `TEST_ENV`, `Dockerfile`, `Makefile`, workflows, `tests/ci`, `docs/ci.md`, `migrations/`, `src/entrypoint.py`, `src/cache/*`, `src/llm_gateway/{types,parser,transport}.py`, cassettes.

## Commands to prove it

Full run, after slice 7, everything committed:
```
W -- sh -c 'cd backend && poetry check --lock && poetry install --with dev'
W -- sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'
W -- make test-unit
W --slot integration -- make test-integration
# coverage limit (total 80, changed lines 90)
W -- sh -c 'cd backend && COVERAGE_FILE=.coverage.unit poetry run pytest -m "not integration" -q --cov --cov-fail-under=0 --cov-report='
W --slot integration -- make test-integration PYTEST='env COVERAGE_FILE=.coverage.integration poetry run pytest --cov --cov-fail-under=0 --cov-report='
W -- sh -c 'cd backend && poetry run bash scripts/coverage_gate.sh origin/master'
# CI-only checks
W -- sh -c 'set -a; . ./.env.integration; set +a; cd backend && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'
W -- bash scripts/check_no_litellm.sh
W -- python3 -m unittest discover -s tests/ci -p 'test_*.py'
W -- python3 -m unittest discover -s tests/kong -p 'test_*.py'
W --slot compose -- tests/compose/check_compose.sh
```

## Out of scope

Guard and verifier logic (E6); breaker, degrade, `Busy` mapping (E2-T12); budget tables and the drain of `KongTransport._writes` (E2-T13); request limits, edge middleware (E2-T14, T16); `messages.steps`, `conversations.updated_at` (E2-T17); OpenAPI contract and route error models (E3-T2); dead-turn job (E4-T7); floor value (E5-T10); live run (E9-T1); any migration.

Follow-ups for the executor to file: the five of R's last paragraph under "Decisions".

## Decisions

- R decisions 1-26 and `decision.md` D7, D8, D18 hold. D18: acceptance reads ticket line 110's `status` as "one or more".
- R "Turn, in order" 3 gives each `finally` step its own `try`; a `CancelledError` passes that, so item 28 nests them.
- `STORE_LIMIT_S = 2.0` is a constant, not a setting (ASSUMPTION); it covers `save`, `put` and also `settle`, which E2-T13 moves to the database. A save dropped by the limit or by a cancel leaves seq 0 `running` (E4-T7 marks it).
- Shutdown (R decision 6): after `turn_deadline_s + 5` s, cancelled turns get 8 s more: two saves, `settle` and the writer drain at 2 s each.
- A `skipped` stage carries `duration_ms: 0` (ticket: every end status has its duration).
- A guard failure (`GUARD_ERROR`) saves no message rows; seq 0 is `failed`.
- `settle` is called for every turn, also with no reservation (E2-T13: "no row = already settled, stop").
- The sentence index is the gateway's, also after a drop; cached turns are never partial, so index = array position.
- The floor in `.env.example` is commented out; a blank value stops the boot, as for `GATE_*`.
- The route's error models stay for E3-T2, which builds the contract files.
- FastAPI telemetry off has no test of its own (configuration; measured in `probe-fastapi.md` "4b").
