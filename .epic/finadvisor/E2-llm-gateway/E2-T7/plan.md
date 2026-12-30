# E2-T7 plan

Worktree `context/.runtime/sde/worktrees/E2-T7` (base `79f2f17`). Paths below are relative to it. Facts and SQL:
`research.md` (wins), `research/schema.md`, `research/callers-and-tests.md` section 7. The `asyncio.shield`, 2 s and
`send(stream=True)` design in `research/transport.md` is stale: do not use it.

## Criteria

1. Terra 0.00839 / 0.01055 and every price row -> `backend/tests/llm_gateway/test_prices.py::test_answered_request_cost`, `::test_cache_write_price`, `::test_every_model` (unit)
2. Stream, `post_json` embeddings and aux each append one right row -> `backend/tests/llm_gateway/test_transport_ledger.py::test_stream_and_post_json_append` (unit)
3. Interrupted stream one `estimated` row and warning, 500 none -> `test_transport_ledger.py::test_interrupted_stream_upper_bound` (unit)
4. New columns as `fa_app` -> `backend/tests/integration/test_llm_ledger.py::test_append_new_columns` (integration); ids from contextvars -> `test_transport_ledger.py::test_ids_from_contextvars` (unit)
5. Raising ledger: events arrive, log has request id and no text -> `test_transport_ledger.py::test_append_failure_does_not_fail_call` (unit)
6. Seven cassettes replay strictly, no credential word -> `backend/tests/llm_gateway/test_cassettes.py::test_all_replay_offline` (unit)
7. Unpriced model costs as sol and logs an error -> `test_prices.py::test_unpriced_model_billed_as_sol` (unit)

## Edits (in order)

Each step ends with its check. Test files may be written first; each passes at the step shown. `pytest X` below means
`python3 -I factory/sde/scripts/worktree.py run E2-T7 -- sh -c 'cd backend && poetry run pytest X -q'` from the sage root.

### Step 0: install

`python3 -I factory/sde/scripts/worktree.py run E2-T7 -- sh -c 'cd backend && poetry install --with dev'`
Check: `... run E2-T7 -- make test-unit` is green before any edit (baseline 815 passed in the research check).

### Step 1: prices and cost (criteria 1, 7)

1.1 `backend/src/llm_gateway/prices.py` (new). Docstring: USD per 1M tokens, https://platform.openai.com/docs/pricing,
read 2026-12-24, cache write 1.25x input (decision-v3.2 section 1, row 21).
`@dataclass(frozen=True) class Price: input, cached_input, cache_write, output` (all `Decimal`, built from strings).
`PRICES: dict[str, Price]` = the four ticket rows (`text-embedding-3-small`: 0.02, 0.02, 0.02, 0).
`FALLBACK_MODEL = "gpt-6.2-sol"`.

1.2 `backend/src/llm_gateway/meter.py` (new), first part: `log = structlog.get_logger()` and
`cost_usd(provider: str, model: str, tokens_in: int, tokens_cached_in: int, tokens_cache_write: int, tokens_out: int) -> Decimal`.
- `rate = PRICES.get(model)`; if None: `log.error("ledger_unpriced_model", provider=provider, model=model)` and use `PRICES[FALLBACK_MODEL]`.
- Negative counts become 0. `ordinary = tokens_in - cached - write`; if `ordinary < 0`, `ordinary = tokens_in` (Decision 4).
- Return `(ordinary*input + cached*cached_input + write*cache_write + tokens_out*output).scaleb(-6)`. No rounding, no float.
- No model id anywhere in this file, comments included (guard test).

1.3 `backend/tests/test_no_hardcoded_models.py:17`: also skip `path == BACKEND_DIR / "src/llm_gateway/prices.py"`.

1.4 `backend/tests/llm_gateway/test_prices.py` (new):
- `test_answered_request_cost`: `("openai", "gpt-6.1-terra", 6100, 1800, 0, 800) == Decimal("0.00839")`.
- `test_cache_write_price`: `(..., 6100, 0, 1800, 800) == Decimal("0.01055")`.
- `test_every_model`: parametrized over the four ticket rows typed as literals; one assert per rate (1,000,000 tokens of
  that kind only); also `set(PRICES)` equals the four names.
- `test_cached_and_written_above_input`: `(terra, 100, 80, 50, 0) == Decimal("0.0001665")`; negative counts cost 0.
- `test_unpriced_model_billed_as_sol`: an unknown model equals the literal sol cost for the same counts; `capture_logs`
  holds `ledger_unpriced_model` with `log_level == "error"` (patch `meter.log`, see step 6 `logs` fixture).

Check: `pytest tests/llm_gateway/test_prices.py tests/test_no_hardcoded_models.py`; `poetry run mypy src/`.

### Step 2: migration 0007 and every pin (criterion 4)

2.1 `backend/migrations/versions/0007_llm_ledger_columns.py` (new), `revision = "0007"`, `down_revision = "0006"`,
docstring in the style of 0006. If master has a newer head by now, take the next number and move every pin (D6).
- `upgrade`: `ADD COLUMN tenant_id uuid`; `turn_id uuid`; `month date`; `estimated boolean NOT NULL DEFAULT false`;
  `ALTER TABLE llm_ledger NO FORCE ROW LEVEL SECURITY`;
  `UPDATE llm_ledger SET month = date_trunc('month', ts AT TIME ZONE 'UTC')::date`;
  `FORCE ROW LEVEL SECURITY`; `ALTER COLUMN month SET NOT NULL`. One `op.execute` each. One comment: FORCE RLS binds the
  owner and no policy lets it update, so a plain backfill matches 0 rows. No month default, grant, policy, index or FK.
- `downgrade`: one `ALTER TABLE llm_ledger DROP COLUMN estimated, DROP COLUMN month, DROP COLUMN turn_id, DROP COLUMN tenant_id`.

2.2 Head `0006` -> `0007`: `backend/tests/test_migrations.py:36` (`HEAD`), `tests/compose/check_compose.sh:141,144`,
`backend/tests/docker/check_image.sh:139-140` (test and both messages).

2.3 `backend/tests/integration/test_v3_schema.py`: `COLUMNS["llm_ledger"]` (`:183-192`) add `"tenant_id": "uuid"`,
`"turn_id": "uuid"`, `"month": "date"`, `"estimated": "boolean"`; `NULLABLE` add `"llm_ledger.tenant_id"`,
`"llm_ledger.turn_id"`; `DEFAULTS` add `"llm_ledger.estimated": "false"`.

2.4 `backend/tests/integration/test_leak_matrix.py:133-136`: add column `month` with `'2026-12-01'` to the ledger insert.

Check: integration slot, `tests/test_migrations.py tests/integration/test_v3_schema.py
tests/integration/test_leak_matrix.py tests/integration/test_rls_roles.py` (command C1). Upgrade head / downgrade base /
upgrade head is proven through 0007 by the existing
`test_migrations.py::test_answer_cache_dropped_and_roundtrip` (head, 0005, base, head), with
`::test_downgrade_to_base_leaves_only_alembic_version` and `test_v3_schema.py::test_migration_roundtrip`. No new test.

### Step 3: Ledger and integration test (criterion 4)

3.1 `meter.py`, second part:
```python
class Ledger:
    def __init__(self, sessionmaker: async_sessionmaker[AsyncSession]) -> None: ...
    async def append(self, provider: str, model: str, tokens_in: int, tokens_out: int, cost_usd: Decimal,
                     request_id: str | None, tenant_id: UUID | None = None, turn_id: UUID | None = None,
                     month: date | None = None, estimated: bool = False) -> None: ...
```
`async with self._sessionmaker() as session, session.begin():` one `text()` INSERT with `id=uuid4()`, no `ts`, and for
month `coalesce(CAST(:month AS date), date_trunc('month', now() AT TIME ZONE 'UTC')::date)`. No `set_config`, no
try/except (the transport owns errors), no spend total.

3.2 `backend/tests/integration/test_llm_ledger.py` (new), `pytestmark = [pytest.mark.integration,
pytest.mark.usefixtures("postgres_available")]`.
- `test_append_new_columns` (`database` fixture): sessionmaker from the real `build_engine` as `fa_app`, settings as in
  `test_answer_cache.py:185-196`; dispose with `await sessions.kw["bind"].dispose()` in `finally`. Append (a) with
  `tenant_id`, `turn_id`, `month=date(2026, 1, 1)` and (b) with none; read back by `request_id` in a plain session.
  (a) reads the same values and cost; (b) has `month == row.ts.date().replace(day=1)`, NULL ids, `estimated` false.
- `test_backfill_as_owner` (sync, `new_database` fixture): `_alembic(db, "upgrade", "0006")`; as admin
  (`_run_async(_execute(db, ...))`) insert a row with `ts = '2026-11-30 23:30:00-02'`; env = `_settings_env(db)` with
  `DB_USER="fa_owner"`, `DB_PASSWORD=password("fa_owner")`, the `*_PASSWORD` role keys deleted (pattern
  `test_rls_roles.py:243-247`); `_run([sys.executable, "-m", "alembic", "upgrade", "head"], env)` returns 0; as admin,
  `month == date(2026, 12, 1)` and `relforcerowsecurity` of `llm_ledger` is true.

3.3 `backend/tests/test_service_gate.py:39-55`: `# The llm_ledger append and backfill (E2-T7).`
`"integration/test_llm_ledger.py": 2`.

Check: command C1 with `tests/integration/test_llm_ledger.py`; `pytest tests/test_service_gate.py`; mypy.

### Step 4: transport records every 2xx (criteria 2, 3, 4, 5)

4.1 `backend/src/llm_gateway/transport.py`:
- Module: `log = structlog.get_logger()`; `LEDGER_WAIT_S = 0.1` (the caller's wait) and `LEDGER_WRITE_LIMIT_S = 5.0`
  (the write's own limit), comment: safety limits, not tunables (ASSUMPTION).
- `KongTransport.__init__(self, settings: Settings, http: httpx.AsyncClient, ledger: Ledger) -> None`, required;
  `self._writes: set[asyncio.Task[None]] = set()`.
- `stream(self, role, body, *, request_id: str | None = None, tenant_id: UUID | None = None,
  turn_id: UUID | None = None, month: date | None = None)`; `post_json(self, role, body, timeout_s, *, <same four>)`.
- `_ids(request_id, tenant_id, turn_id, month) -> dict[str, Any]`: each argument, else the contextvar `request_id`,
  `tenant_id`, `turn_id`, `budget_month`. Called at ENTRY of both methods (an abandoned generator is finalized in
  another task). Raw values only; no conversion here.
- `class _UsageTap`: `attach(response)` replaces `response.aiter_bytes` on the instance
  (`# type: ignore[method-assign]`) with a wrapper `(chunk_size: int | None = None)` that feeds each chunk and yields it
  unchanged. Lines: `(tail + chunk).splitlines(keepends=True)`, unfinished last line kept as tail, a tail over
  `MAX_SSE_LINE_BYTES` (from `parser`) dropped. A line starting `b"data:"` is `json.loads`-ed, `ValueError` and
  `RecursionError` ignored; keep `usage` when `choices == []` and `usage` is a dict (last wins). `finish() -> object`
  reads the tail and returns it. It never raises and never writes.
- `stream()`: after `_send`, attach the tap only if `response.is_success`. Then
  ```python
  try:
      yield response
  finally:
      write = None
      if response.is_success:  # no await before this: a cancel must not skip the write
          write = self._record(response.request, role, body, tap.finish(), ids)
      try:
          await response.aclose()
      finally:
          if write is not None:
              await asyncio.wait({write}, timeout=LEDGER_WAIT_S)
  ```
- `post_json()`: `_send`; `response.raise_for_status()` (error answer: no row); then
  ```python
  usage = None
  try:
      result: dict[str, Any] = response.json()
      if isinstance(result, dict):
          usage = result.get("usage")
      return result
  finally:
      await asyncio.wait({self._record(response.request, role, body, usage, ids)}, timeout=LEDGER_WAIT_S)
  ```
  A send or body-read failure raises before this and writes nothing (Decision 3). Raised types do not change.
- `_record(request, role, body, usage, ids) -> asyncio.Task[None]`: `create_task(self._append(...))`, add to
  `_writes`, `add_done_callback(self._writes.discard)`.
- `_counts(usage: object, role: Role) -> tuple[int, int, int, int] | None` (in, cached, cache write, out): None unless
  `usage` is a dict, `type(prompt_tokens) is int` and `> 0`, and (not embeddings) `type(completion_tokens) is int` and
  `>= 0`; embeddings give out 0. Cached and write come from `openai_adapter.usage_event(usage, httpx.Headers())`.
- `async _append(...)`: everything inside one `try`. `model = str(body.get("model"))` is set before it.
  - `counts = _counts(...)`; if None (`estimated=True`): `n = (len(request.content) + 2) // 3`, cached 0, write `n`,
    out = `body["max_completion_tokens"]` if present, else 0 for embeddings, else
    `self._settings.answer_max_completion_tokens`; `log.warning("ledger_usage_missing", request_id=, model=,
    tokens_in=, tokens_out=)`. Comment: bytes/3 is the ticket's assumption, not a true bound (a token can be one byte).
  - `cost = cost_usd("openai", model, ...)`; `tenant_id`/`turn_id` -> `UUID(str(v))` or None; `month` ->
    `date.fromisoformat(str(v))` or None.
  - `async with asyncio.timeout(LEDGER_WRITE_LIMIT_S): await self._ledger.append(provider="openai", ...)` with explicit
    keyword arguments (no `**dict`, so mypy checks the signature).
  - `except Exception as exc:` `log.error("ledger_append_failed", request_id=, model=, tokens_in=, tokens_out=,
    error=type(exc).__name__)`. Never the message. No retry.

4.2 `backend/src/llm_gateway/gateway.py:66`: `self._transport.stream(request.role, body,
request_id=request.request_id, tenant_id=request.tenant_id, turn_id=request.turn_id)`. No `month`.

4.3 `backend/tests/llm_gateway/support.py`: add
```python
class FakeLedger:
    def __init__(self, error: Exception | None = None, gate: asyncio.Event | None = None) -> None
    rows: list[dict[str, Any]]; started: asyncio.Event
    async def append(self, **row: Any) -> None  # sleep(0) (real I/O yields), started.set(), await gate, raise error, keep row
```
`async def drain(transport)`: `await asyncio.gather(*transport._writes)`.
`gateway_over(settings, handler, ledger: FakeLedger | None = None)` passes `ledger or FakeLedger()`.

4.4 Pass `FakeLedger()` at `backend/tests/llm_gateway/test_payload.py:170`, `test_retry.py:187`,
`backend/tests/integration/test_llm_gateway_stub_kong.py:41`.

Check: `pytest tests/llm_gateway tests/integration/test_llm_gateway_stub_kong.py tests/test_import_boundary.py
tests/test_no_hardcoded_models.py tests/unit/test_import_rules.py`; mypy.

### Step 5: cassettes (criterion 6)

5.1 Seven new files `backend/tests/fixtures/cassettes/openai_<case>.json`, format of
`research/callers-and-tests.md` section 7: `"note": "UNVERIFIED (hand-made, not recorded)."`, `"version": 1`, URL
`http://localhost:8000/llm/answer` (degrade: `/llm/degrade`), 200 header `content-type: text/event-stream`, no
`content-length`/`content-encoding`/rate-limit headers, never the words `authorization` or `api-key`. Answer content has
`sufficient` first; sentences `Alpha.` (S1, `q one`) and `Beta.` (S2, `q two`). Default usage: prompt 100, completion
20, cached 64, write 32.

| Case | Interactions |
|---|---|
| `answer_cited` | 200: two sentences, `stop`, usage prompt 6100, completion 800, cached 1800, write 0, `[DONE]` |
| `answer_insufficient` | 200: `{"sufficient":false,"sentences":[]}`, `stop`, usage, `[DONE]` |
| `answer_truncated` | 200: header and first sentence, `length`, usage, `[DONE]` |
| `answer_429_then_200` | 429 with `retry-after: 0`, then 200 cited |
| `answer_500_twice` | 500, 500 |
| `answer_interrupted` | 200: header and first sentence deltas only (no finish, usage or `[DONE]`) |
| `degrade_cited` | URL `/llm/degrade`, 200 cited |

5.2 `backend/tests/llm_gateway/test_cassettes.py` (new): `test_all_replay_offline`, parametrized over the seven names
with role, expected events (literals from `support` builders), served count and ledger rows. Use
`ReplaySession(ReplayConfig(strict=True, record=False, cassette_dir=CASSETTE_DIR))`, `close()` in `finally`; gateway on
`build_http_client()` with a `FakeLedger`. Also assert `not FORBIDDEN_TEXT.search(file text)` and that
`CASSETTE_DIR.glob("openai_*.json")` is exactly these seven. Rows: one each, `estimated` only for interrupted, none for
500_twice (served 2), model of the degrade role for `degrade_cited`.

Check: `REPLAY_STRICT=1` pytest of the file; `grep -ril 'authorization\|api-key' backend/tests/fixtures/cassettes`
prints nothing (the ticket's form without `-r` reads no file).

### Step 6: transport tests (criteria 2, 3, 4, 5)

`backend/tests/llm_gateway/test_transport_ledger.py` (new). Import `replay` from `tests.helpers.http_replay`
(`# noqa: F401`, `F811` on the parameter). Fixture `logs`: `structlog.contextvars.clear_contextvars()`, monkeypatch
`log` of `transport` and `meter` to a fresh `structlog.get_logger()` (cached loggers ignore `capture_logs`), yield
`capture_logs()` entries. Rows are compared as whole dicts.

- `test_stream_and_post_json_append`: `openai_answer_cited` through `gateway.stream` on `build_http_client()` with other
  tenant and turn ids bound in contextvars; `post_json` embeddings (usage prompt 1000; `request_id` bound) and aux
  (prompt 1000, completion 100; `request_id=` argument) on a `MockTransport` client; same ledger. Exactly three rows:
  stream cost 0.00839, `req-1`, the request's tenant and turn; embeddings 1000/0, 0.00002; aux 1000/100, 0.00015;
  provider `openai`, model from the body, `estimated` false.
- `test_interrupted_stream_upper_bound`: replay `openai_answer_interrupted` ends `UPSTREAM_INTERRUPTED`; one row:
  `tokens_out` 1200, `tokens_in` = ceil(`len(httpx.Request("POST", url, json=build_body(request, settings)).content)`/3),
  cost `(n*Decimal("1.25") + 1200*Decimal("5.00")).scaleb(-6)`, `estimated`; `ledger_usage_missing` with `req-1`.
  Then a `MockTransport` 500: no row.
- `test_ids_from_contextvars`: bind `tenant_id`, `turn_id` (str), `budget_month="2026-11-01"`, `request_id`;
  `post_json` embeddings; row has `UUID`s and `date(2026, 11, 1)`. With nothing bound: all four None.
- `test_append_failure_does_not_fail_call`: `FakeLedger(error=RuntimeError("secret answer"))`; stream events are
  `[*A, *B, USAGE_EVENT, done("stop")]`; `post_json` returns its data; `ledger_append_failed` carries `req-1`, model,
  tokens; `str(logs)` has none of `Alpha`, `Beta`, `q one`, `secret`.
- `test_hanging_ledger_does_not_delay_call`: `FakeLedger(gate=asyncio.Event())` never set, `LEDGER_WRITE_LIMIT_S` 1.0;
  stream and `post_json` each return in under 0.8 s with full result while their write is still in `_writes`; after
  `drain`, `ledger_append_failed` with `error="TimeoutError"`.
- `test_retry_gives_one_row_per_2xx`: 429 then 200 -> 1; 500 then 200 -> 1; drop before first token then 200 -> 2
  (`estimated` True, False). Reuse `status`, `ok`, `drop_before_first_token` from `test_retry`.
- `test_cancel_while_reading_keeps_one_row[task|anyio_scope]`: body yields one sentence then waits forever; cancel after
  the first event (`task.cancel()`, or an anyio task group's `cancel_scope.cancel()`); drain; one `estimated` row, 1200.
- `test_cancel_during_append_keeps_one_row[stream|post_json]`: gate; `LEDGER_WAIT_S` 5.0; await `ledger.started`; cancel
  the caller and get `CancelledError`; `gate.set()`; drain; exactly one row, `estimated` false.
- `test_consumer_closes_keeps_one_row[after_delta|after_done]`: `aclose()` -> one row, `estimated` True / False.
- `test_close_failure_still_appends`: `full_answer_close_fails` from `test_retry` -> one real row.
- `test_usage_read_across_chunk_boundaries[plain|gzip]`: SSE bytes with a `"usage": null` chunk, cut into 7-byte
  pieces, and gzip-encoded with `content-encoding` -> one real row.
- `test_unreadable_chunk_is_estimated`: a bad chunk before the usage chunk stops the adapter -> one `estimated` row.
- `test_post_json_without_usage_is_estimated`: no `usage`; `{}`; `prompt_tokens` 0, `True`, `"5"`; aux without
  `completion_tokens`; reply `[1]` (returned as today); body `nope` (`ValueError` as today). One `estimated` row each
  with the warning; out 0 for embeddings, 1200 for aux, 1000 when the body says 1000.
- `test_no_row_for_error_status`: `post_json` 400, 500, 307, local 413 (`HTTPStatusError`) and `ReadTimeout`; stream
  400: no rows.

Check: `pytest tests/llm_gateway`.

### Step 7: docs

7.1 `docs/testing.md`: list the seven `openai_*` cassettes, "UNVERIFIED (hand-made, not recorded)"; `:43` use
`grep -ril`.
7.2 `docs/repo-layout.md:15`: the `llm_gateway/` row adds the price table, cost meter and `llm_ledger` appends (E2-T7).

Check: command C2 (all gates).

## Also touched

- Pinned lists and heads: `test_service_gate.py` (count 2), `test_migrations.py`, `check_compose.sh`, `check_image.sh`,
  `test_v3_schema.py`, `test_leak_matrix.py`, `test_no_hardcoded_models.py`.
- Constructor callers: `support.py`, `test_payload.py`, `test_retry.py`, `test_llm_gateway_stub_kong.py`,
  `gateway.py`. No code in `backend/src` builds a `KongTransport`.
- Docs: `docs/testing.md`, `docs/repo-layout.md`.
- No change: `types.py` (`KongPost` still fits), `config.py`, `.env.example`, compose, Kong, `rls.py`, workflows,
  `pyproject.toml`.

## Commands to prove it

All from `/Users/keshav/Projects/sage`; `W` = `python3 -I factory/sde/scripts/worktree.py run E2-T7`. Use Bash timeout
600000; exit 3 `PENDING` means run the same command again.

- C1 (one step's integration files): `W --slot integration -- make test-integration PYTEST='poetry run pytest <files>'`
- C2:
  - `W -- sh -c 'cd backend && REPLAY_STRICT=1 poetry run pytest tests/llm_gateway/test_cassettes.py -q'`
  - `W -- sh -c 'cd backend && poetry run pytest tests/llm_gateway tests/test_service_gate.py -q'`
  - `W -- make test-unit`
  - `W --slot integration -- make test-integration`
  - `W -- sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'`
  - `W -- sh -c 'set -a; . ./.env.integration; set +a; cd backend && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'`
  - `W -- bash scripts/check_no_litellm.sh` and `W -- python3 -m unittest discover -s tests/ci -p "test_*.py"`
  - `W --slot compose -- bash tests/compose/check_compose.sh` (must print alembic 0007)
- Coverage (after the commit): `W -- sh -c 'cd backend && COVERAGE_FILE=.coverage.unit poetry run pytest -m "not integration" -q --cov --cov-fail-under=0 --cov-report='`;
  `W --slot integration -- env COVERAGE_FILE=.coverage.integration make test-integration PYTEST='poetry run pytest --cov --cov-fail-under=0 --cov-report='`;
  `W -- sh -c 'cd backend && poetry run bash scripts/coverage_gate.sh origin/master'` (80 total, 90 changed lines).
- `check_image.sh` is not a gate: its pytest step is red on master
  (`follow-ups/E2-T10-check-image-red-on-master.md`); only its head string changes here.

## Out of scope

Budgets, budget tables, ledger export and any spend total (E2-T13); embed and rerank clients (E2-T8, E2-T9); Langfuse
cost (E2-T15); ledger grants for `fa_worker`/`fa_eval` (E2-T13); a public drain of pending writes and shutdown (E2-T13,
E2-T11); marking calls with no status (E2-T13); live run and recording (E9-T1).

## Decisions

- The eight decisions of `research.md` are planned as written (bounded wait with the write going on; `estimated` row for
  a 2xx `post_json` without usable usage; none for an incomplete one; cached + write above input; usable-usage rule;
  NO FORCE / UPDATE / FORCE; month in SQL; explicit log fields).
- `cost_usd` looks up by model only: an unknown provider or model is billed at sol rates (never undercount).
- `_counts` reuses `openai_adapter.usage_event` for the cached and write counts instead of a second parser.
- Contextvar strings are converted inside the write task, so a bad value is logged and never fails the call.
- Unverified, live check at E9-T1: OpenAI counts cache writes inside `prompt_tokens`; the usage chunk has
  `choices: []` through Kong.
- For E2-T13 (already in `decision.md`): it must drain `_writes` before summing the ledger; that needs a public method
  and a transport handle, which it adds. A write can land just after a call returns.
