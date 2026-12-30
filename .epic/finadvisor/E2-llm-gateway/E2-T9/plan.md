# E2-T9 plan

Paths are relative to the worktree `context/.runtime/sde/worktrees/E2-T9` (base 0024905). `B/` = `backend/`. Line numbers are the current ones; edit by symbol. `research.md` wins over the ticket and over `research/`.

## Criteria

| # | Criterion | Test (unit unless said) |
|---|---|---|
| 1 | 30 passages: first 15 in RRF order, one call, also after a 500 | `B/tests/unit/test_rerank.py::test_sends_first_15_once` |
| 2 | cassette: 6 by score, score / 100, 0 live calls; exact body | `B/tests/unit/test_rerank.py::test_replay_keeps_top_6`, `::test_request_body` |
| 3 | extra id 99 ignored | `B/tests/unit/test_rerank.py::test_unknown_id_ignored` |
| 4 | every bad reply: RRF order, `degraded=True`, no score; defaults 1500 and 15 | `B/tests/unit/test_rerank.py::test_failures_keep_rrf_order`; `B/tests/test_settings.py::test_rerank_defaults` |
| 5 | `RERANK_MODEL` != `AUX_MODEL`: boot fails, both keys named | `B/tests/test_settings.py::test_rerank_model_must_equal_aux_model` |
| 6 | gate scripts exit 0; thresholds `gpt-6-luna`, `demo_set: true` | `B/tests/unit/test_gate.py::test_committed_config_loads_and_is_labelled_demo`; also `B/tests/unit/test_fit_gate.py::test_committed_thresholds_pass_the_check`, `B/tests/unit/test_gate.py::test_stale_thresholds_detected`, command 5 |
| 7 | grep for `voyage\|rerank-3` empty; `make test-unit` passes | no pytest test: it is a repo-wide text check and the suite itself; commands 6 and 10 |
| 8 | gate, lifecycle and probe tests pass with the boot check | `B/tests/unit/test_gate.py::test_stale_thresholds_detected`, `B/tests/test_model_lifecycle.py::TestCheckModels::test_default_models_are_clean`, `B/tests/test_probes.py::test_readyz_ok_with_stub_db_and_default_models` |
| 9 | client over real `KongTransport` and stub server; slow stub raises `RerankUnavailable` | integration: `B/tests/integration/test_rerank_stub_kong.py::test_rerank_through_stub_kong`; `B/tests/test_service_gate.py::test_integration_selection_lists_every_former_requires_db_test` |

### test_rerank.py (rewrite)

Setup: `build_settings`, `FakeLedger` from `tests.llm_gateway.support`; client = `LunaRerankClient(KongTransport(settings, httpx.AsyncClient(transport=httpx.MockTransport(h)), FakeLedger()), settings)`, as `test_embed.py:77-81`. Import `hang`, `body_reply`, `raising`, `broken_gzip`, `KEY` from `tests.unit.test_embed` (importing them does not import its autouse fixture). Delete `voyage_env`; `conftest.settings_env` already clears every Settings key. Keep `candidates()` and `assert_fallback()`.

Helpers: `items(n=15)` = `[{"id": i, "score": 50}]`; `chat(content, finish="stop", refusal=None)` = the bytes of `{"choices":[{"message":{"content":content,"refusal":refusal},"finish_reason":finish}],"usage":{"prompt_tokens":1,"completion_tokens":1}}`; `content` = `json.dumps({"scores": items})` (writes NaN and Infinity).

`test_failures_keep_rrf_order[case]`: each case is (handler, env, query, first passage text, error match, calls). On 30 passages: `client.rerank(query, texts[:15])` raises `RerankUnavailable` matching the text, `KEY` not in it, `__cause__ is None`, handler calls == `calls`; clear the count; `rerank_passages` passes `assert_fallback` with the same `calls`. `calls` is 1 unless said. `match` is `unexpected response` unless said.

Reply-failure table of research.md (row numbers in table order):

| row | parameter ids (reply -> match) |
|---|---|
| 1 status | `500`, `429`, `401`, `307` -> `HTTP <n>` |
| 2 over 1 MiB | `over-cap` (first text `"x" * 1_100_000`) -> `HTTP 413`, calls 0 |
| 3 transport | `connect` -> `ConnectError`, `read-error` -> `ReadError`, `read-timeout` -> `ReadTimeout` |
| 4 bad gzip | `broken-gzip` -> `DecodingError` |
| 5 bad URL | `bad-url` (`KONG_LLM_BASE_URL=http://kong:abc/llm`) -> `InvalidURL`, calls 0 |
| 6 surrogate | `surrogate` (query `"q\ud800"`) -> `UnicodeEncodeError`, calls 0 |
| 7 body | `not-json` (`b"<html>"`) -> `JSONDecodeError`; `not-utf8` (`b'{"a":"\xff"}'`) -> `UnicodeDecodeError`; `huge-int-body` (`b'{"a":' + b"1"*5000 + b"}"`) -> `ValueError` |
| 8 deep body | `deep-body` (`b"[" * 200_000`) -> `RecursionError` |
| 9 slow | `hang` (`RERANK_TIMEOUT_MS=20`) -> `deadline exceeded` |
| 10 cancel | not a fallback: `test_programming_error_and_cancel_are_not_caught[cancel]` (handler raises `CancelledError`, it propagates); second id `programming-error` (`RuntimeError`) |
| 11 top level | `top-list` `[]`, `top-string` `"x"`, `top-number` `5`, `top-null` `null` |
| 12 choices | `no-choices` `{}`, `empty-choices`, `choices-not-list`, `message-null`, `content-null`, `content-not-str` (an object) |
| 13 refusal, finish | `refusal`, `finish-length`, `finish-content-filter`, `finish-null` (scores otherwise good) |
| 14 content parse | `content-not-json`, `content-deep` (`"[" * 200_000`), `content-huge-int` (5000-digit score) |
| 15 content shape | `content-list`, `content-extra-key`, `content-missing-key` (`{}`), `scores-not-list`, `item-not-object`, `item-extra-key`, `item-no-score`, `repeated-key` (`"scores"` twice, both valid) |
| 16 oversized | `oversized` (content `"x" * 2_000_000`): refused for its shape; no size cap is added (Decision 8) |

Id-or-score table of research.md:

| row | parameter ids |
|---|---|
| 1 score type | `score-bool` `True`, `score-float` `1.0`, `score-str` `"5"`, `score-null`, `score-nan`, `score-inf` (on id 0) |
| 2 score range | `score-negative` -1, `score-101`, `score-huge` `10**400` |
| 3 id type | `id-bool` `True`, `id-float` `1.0`, `id-str` `"1"` (each replaces id 1), `id-null` |
| 4 id outside set | not a failure: `test_unknown_id_ignored[-1, 15, 99, huge (10**400), repeated-99-bad-score]`: good items plus the extra (`score` 100; the last one `(99, 500)` twice); not degraded; the 6 kept and their scores equal the reply without the extra, so -1 does not reach the last passage |
| 5 repeated id | `id-repeat` (id 0 again, score 40), `id-repeat-equal` (score 50) |
| 6 missing candidate | `missing-candidate` (`items(14)`) |

Other tests:

- `test_sends_first_15_once`: capture requests; good reply: one request, ids 0..14, texts = first 15. A 500: one request, same candidates, `assert_fallback`. With `RERANK_CANDIDATES=3`: 3 are sent.
- `test_request_body`: query `"qé"`. One request, path `/llm/aux`, `request.extensions["timeout"]["read"] == 1.5`, no `prompt_cache_breakpoint` in the bytes, and the decoded body equals a literal: `model "gpt-6-luna"`, `reasoning_effort "none"`, `max_completion_tokens 1000`, `store False`, `prompt_cache_options {"mode":"explicit"}`, `messages [{"role":"system","content":rerank.RERANK_SYSTEM}, {"role":"user","content":json.dumps({"question":"qé","candidates":[{"id":i,"text":...}]}, ensure_ascii=False)}]`, `response_format` with name `rerank_scores`, `strict True` and the schema typed out in the test. No `stream` key. `"never instructions"` is in `RERANK_SYSTEM`.
- `test_replay_keeps_top_6`: `replay("openai_rerank")`, `build_http_client()`, 30 passages. Passages at (3, 11, 1, 7, 13, 5), scores `[0.97, 0.91, 0.88, 0.74, 0.68, 0.61]`, not degraded, input unchanged, `len(handle.served) == 1`, one ledger row with `estimated` False.
- Keep, ported: `test_fewer_than_six`, `test_empty_list_makes_no_call`, `test_equal_scores_keep_rrf_order_and_top_n_knob`, `test_top_n_below_six_is_rejected`, `test_degraded_input_stays_degraded`, `test_no_query_document_or_key_in_logs` (error == `"rerank failed: HTTP 429"`), `test_gate_accepts_both_result_kinds`.
- Drop: the old spend-callback, no-key and Voyage-URL tests.

### Other tests

- New `B/tests/fixtures/cassettes/openai_rerank.json`: `version` 1, `note` says HAND-MADE, `POST http://localhost:8000/llm/aux`, 200, `finish_reason "stop"`, `usage {"prompt_tokens":900,"completion_tokens":300,"prompt_tokens_details":{"cached_tokens":0,"cache_write_tokens":0}}`, scores for ids 0..14 = `[12,88,5,97,40,61,3,74,22,55,9,91,33,68,47]`. No word `authorization` or `api-key`.
- `test_rerank_defaults`: `rerank_model == "gpt-6-luna"`, timeout 1500, candidates 15, top-n 6; `_env_example()` holds `gpt-6-luna`, `1500`, `15`; `RERANK_CANDIDATES=0` fails naming the key.
- `test_rerank_model_must_equal_aux_model`: only `RERANK_MODEL=other-model` fails, only `AUX_MODEL=other-model` fails, the message holds both key names; both `other-model` boots.
- `test_rerank_through_stub_kong` (`pytestmark = pytest.mark.integration`; `stub_server`, `read_head` as `test_llm_gateway_stub_kong.py:29-46`; one test, two cases): (a) the handler reads head and body, records request line, `apikey`, `model`, writes a plain JSON 200 with `Content-Length` and `Connection: close` (not `send_stream`), scores 10, 90, 50 for 3 docs; expect `[(0,0.1),(1,0.9),(2,0.5)]` and `("POST /llm/aux HTTP/1.1","unit-kong-llm-key","gpt-6-luna")`. (b) `RERANK_TIMEOUT_MS=100`, the handler sleeps 0.5 s; `pytest.raises(RerankUnavailable)`. Set `KONG_LLM_BASE_URL` to the yielded `localhost` URL and build settings after the env.

## Edits (in order)

One commit holds edits 1-11: no subset boots and passes. Inside it, two pairs must never be split: `.env.example` with `config.py` (tests and `check_compose.sh` boot from that file), and `gate_demo_set.json` with `gate_thresholds.json` (hash).

1. Tests, from `## Criteria` (criteria 1-9):
   - `B/tests/unit/test_rerank.py` rewrite; new `openai_rerank.json`; delete `voyage_rerank.json`.
   - New `B/tests/integration/test_rerank_stub_kong.py`.
   - `B/tests/test_service_gate.py` after `:56`: comment `# Rerank against a stub Kong (E2-T9).` and `"integration/test_rerank_stub_kong.py": 1,`.
   - `B/tests/llm_gateway/test_cassettes.py:82-84`: expected set is `set(CASES) | {"openai_embeddings", "openai_rerank"}`; the comment says `openai_rerank` is replayed by `tests/unit/test_rerank.py`.
   - `B/tests/llm_gateway/test_payload.py` `test_model_matches_route`, after the loop at `:137`: `monkeypatch.setenv("RERANK_MODEL", ROLE_MODELS["aux"])`.
   - `B/tests/unit/test_gate.py`: `:22` and `:103` to `gpt-6-luna`; in `test_stale_thresholds_detected` set `AUX_MODEL` to the same value as `RERANK_MODEL` both times (`:166`, `:169`). `:134` stays.
   - `B/tests/test_model_lifecycle.py`: in `_settings`, first line `if "AUX_MODEL" in env: env.setdefault("RERANK_MODEL", env["AUX_MODEL"])` (covers `:64-107`); in `TestCli` add `monkeypatch.setenv("RERANK_MODEL", <same id>)` beside `:137`, `:144`, `:151`.
   - `B/tests/test_probes.py:136`: add `monkeypatch.setenv("RERANK_MODEL", DEPRECATED_ID)`.
   - `B/tests/test_settings.py`, only these places (E2-T15 edits `:123` and `:134-137`): delete `TestVoyageBaseUrl` (`:148-185`); `test_voyage_key_loaded` (`:312-329`) becomes `test_env_example_keys_are_read()` keeping `:313-321`, key set `{"EMBED_MODEL","EMBED_DIM","PERSIST_BUCKET"}`, no monkeypatch; `test_unfilled_optional_keys_read_as_unset` keeps `PERSIST_BUCKET` only; delete `:340-353` and put `test_rerank_defaults` and `test_rerank_model_must_equal_aux_model` there.

2. `B/src/config.py` (criteria 4, 5, 7):
   - comment `:133-134`: add that `RERANK_MODEL` must also equal `AUX_MODEL`.
   - `:135` default `"gpt-6-luna"`; `:137` default `1500`.
   - after `:139`: comment `# Passages sent to the one rerank call, the first in RRF order (arch 12.2).` and `rerank_candidates: int = _env("RERANK_CANDIDATES", default=15, gt=0)`.
   - delete `:163-166` (comment, `voyage_api_key`, `voyage_base_url`).
   - decorators only: `:255` `("persist_bucket", mode="before")`; `:263` `("kong_llm_api_key", mode="after")`; `:272` `("cognito_jwks_url", mode="after")`. Method bodies stay. Touch nothing in `:273-279` (E2-T15).
   - in `_check_cross_field_rules`, before `return self` (`:325`):
     ```python
     if self.rerank_model != self.aux_model:
         raise ValueError("RERANK_MODEL must equal AUX_MODEL: /llm/aux serves one model")
     ```

3. `.env.example` (criteria 4, 5, 7):
   - `:79-85`: comment says `RERANK_MODEL` must equal `AUX_MODEL`; `RERANK_MODEL=gpt-6-luna`; `RERANK_TIMEOUT_MS=1500`; after `RERANK_TOP_N=6` a comment line and `RERANK_CANDIDATES=15`.
   - delete `:109-113` (Voyage comment, both keys, blank line).
   - `:125-126` comment: add "PERSIST_BUCKET is optional for boot: REPLACE_ME or empty reads as not set." Do not touch `:131` or below.

4. `docker-compose.yml` `x-backend-env` (criterion 7): after `:30` add `  RERANK_CANDIDATES:`; delete `VOYAGE_API_KEY:` and `VOYAGE_BASE_URL:` (`:34-35`). Leave the `kong` service.

5. `B/src/retrieval/rerank.py` (criteria 1-4, 9). Keep `RerankResult`. Imports: `asyncio`, `json`, `typing.Any`, `httpx`, `structlog`, pydantic, `Settings`, `from src.llm_gateway.types import KongPost` (the only `llm_gateway` import), `Passage`. The text must not contain `kong_llm_base_url`.
   - `class RerankUnavailable(Exception):  # noqa: N818 (the name is the ticket's)`.
   - `RERANK_SYSTEM`: the text of `B/scripts/spikes/s_e1.py:29-33`, copied.
   - `_MAX_COMPLETION_TOKENS = 1000  # ASSUMPTION (D15)`; `_SCHEMA`: the literal of `s_e1.py:34-45`.
   - `_Strict` (`strict=True, extra="forbid", frozen=True`), `_Score(id: int, score: int)`, `_Scores(scores: list[_Score])`.
   - `_unique_keys(pairs)`: as `llm_gateway/parser.py:75-79`, copied (import is forbidden).
   - `_scores(reply: Any, count: int) -> list[tuple[int, float]] | None`:
     ```python
     try:
         choice = reply["choices"][0]
         if choice["finish_reason"] != "stop" or choice["message"].get("refusal"):
             return None
         content = choice["message"]["content"]
         parsed = _Scores.model_validate(json.loads(content, object_pairs_hook=_unique_keys))
     except (KeyError, IndexError, TypeError, AttributeError, ValueError, RecursionError):
         return None
     found: dict[int, int] = {}
     for item in parsed.scores:
         if not 0 <= item.id < count:
             continue  # not a candidate; never used as a list index
         if item.id in found or not 0 <= item.score <= 100:
             return None
         found[item.id] = item.score
     if len(found) != count:
         return None
     return [(index, found[index] / 100) for index in range(count)]
     ```
   - `class LunaRerankClient`: `__init__(self, transport: KongPost, settings: Settings) -> None`; `async def rerank(self, query: str, docs: list[str]) -> list[tuple[int, float]]`: empty `docs` returns `[]`. Body keys as in `test_request_body`: `model=settings.rerank_model`, `reasoning_effort=settings.llm_reasoning_effort`, `max_completion_tokens`, `store`, `prompt_cache_options`, `messages`, `response_format`. Then:
     ```python
     timeout_s = self._settings.rerank_timeout_ms / 1000
     # shortcut: a reply that lands during post_json's ledger wait (<= 0.1 s) is lost to the
     # deadline; revisit if retrieval_degraded shows it.
     try:
         async with asyncio.timeout(timeout_s):
             reply = await self._transport.post_json("aux", body, timeout_s)
     except httpx.HTTPStatusError as exc:
         failure = f"HTTP {exc.response.status_code}"
     except TimeoutError:
         failure = "deadline exceeded"
     except (httpx.HTTPError, httpx.InvalidURL, ValueError, RecursionError) as exc:
         failure = type(exc).__name__
     else:
         scores = _scores(reply, len(docs))
         if scores is not None:
             return scores
         failure = "unexpected response"
     raise RerankUnavailable(f"rerank failed: {failure}")
     ```
   - `rerank_passages`: `client: LunaRerankClient`; `candidates = passages[: settings.rerank_candidates]`; send their texts; sort `range(len(candidates))` and build `kept` from `candidates`. The fallback stays on `passages[:top_n]`, with its log line unchanged.

6. `B/src/retrieval/embeddings.py` (criterion 7): line 1 becomes `"""Embeddings through Kong (arch 12.6, ADR-056).`; delete `from collections.abc import Callable` (`:15`), `PROVIDER` (`:27`), `SpendCallback` and its comment (`:32-33`), `RerankUnavailable`, `VoyageError`, `voyage_post` (`:42-77`), `VoyageClient` (`:152-202`). Keep `EmbedDimMismatch`, `_finite`, `_halfvec`, the caches and `EmbedClient`.

7. `B/scripts/gate_demo_set.json:4`: `"rerank_model": "gpt-6-luna"`; nothing else (criterion 6).
8. `B/src/retrieval/gate_thresholds.json`: never by hand. `cd backend && poetry run python scripts/fit_gate.py`. Expect 0.68 and 0.37999999999999995 unchanged; only `rerank_model`, `fitted_on`, `date` change (criterion 6).
9. `B/pyproject.toml:23`: delete the Voyage comment line; no dependency or lock change (criterion 7).
10. `README.md:91`: delete the "Rerank still calls Voyage" bullet.
11. `docs/testing.md` after `:60`: "`openai_rerank` (URL `/llm/aux`, hand-made scores) is replayed by `backend/tests/unit/test_rerank.py`."

## Also touched

### Callers of changed symbols
- `rerank_passages`, `RerankUnavailable`, the client class: only `rerank.py` and `test_rerank.py`. Nothing in `src/main.py` builds the client (E2-T11).
- `voyage_post`, `VoyageClient`, `VoyageError`, `PROVIDER`, `SpendCallback`, `voyage_api_key`, `voyage_base_url`: only `embeddings.py`, `config.py`, `rerank.py`, `test_rerank.py`, `test_settings.py`.
- `Settings.rerank_model`: `check_gate_committed.py:22` (no edit), `rerank.py`, gate tests.

### Every row of the `voyage|rerank-3` table
| row | edit or keep |
|---|---|
| `.env.example:81`; `:109-112` | edit 3 |
| `docker-compose.yml:34,35` | edit 4 |
| `B/pyproject.toml:23` | edit 9 |
| `config.py:135`; `:163-166`; `:255,263,272` | edit 2 |
| `embeddings.py:1`; old blocks | edit 6 |
| `rerank.py:12,26` | edit 5 |
| `gate_thresholds.json:4`; `gate_demo_set.json:4` | edits 8, 7 |
| `voyage_rerank.json`; `test_rerank.py`; `test_gate.py:22,103`; `test_settings.py:148-187,312-353` | edit 1 |
| `README.md:91` | edit 10 |
| migrations `0002_v3_schema.py`, `0008_openai_embed_generation.py` | keep: history |
| `test_generations.py:448,459`, `test_v3_schema.py:615` | keep: they assert those rows |
| `docs/spikes/S-V1.md` | keep: the ticket excludes `docs/spikes/` |

### Every row of the `RERANK_MODEL == AUX_MODEL` table
| row | edit or keep |
|---|---|
| `test_model_lifecycle.py` via `_settings`; CLI `:137,144,151`; `test_probes.py:136`; `test_payload.py:134-138`; `test_gate.py:166,169` | edit 1 |
| `test_gate.py:134` | keep: the field validator fails first |
| `.env.example:70,81` | edit 3 |
| `docker-compose.yml:23,28` pass-through, `:149` kong | keep: setting only one of the two now fails boot, as intended |
| `ci-backend.yml:29-37`, `.env.integration`, `tests/conftest.py` `TEST_ENV` | keep: they set neither |
| `tests/kong/check_kong.sh:23`, `tests/kong/test_render.py:252` | keep: Kong only |
| `scripts/check_gate_committed.py:22` | keep: a mismatch exits 1 with "config invalid" |
| a developer's `.env` with `RERANK_MODEL=rerank-3-lite` | no code edit; the executor writes an owner note in `.epic/finadvisor/E2-llm-gateway/follow-ups/` |

No change: `gate.py`, `main.py`, `kong/`, `.github/`, `tests/ci`, `tests/compose/check_compose.sh`, `docs/ci.md`, `docs/repo-layout.md`, `.env.integration`, `tests/conftest.py`, `poetry.lock`.

## Commands to prove it

`run() { python3 -I /Users/keshav/Projects/sage/factory/sde/scripts/worktree.py run E2-T9 "$@"; }` (Bash timeout 600000).

1. `run -- sh -c 'cd backend && poetry install --with dev'`
2. `run -- sh -c 'cd backend && poetry run pytest tests/unit/test_rerank.py tests/unit/test_gate.py tests/unit/test_fit_gate.py tests/unit/test_import_rules.py tests/test_import_boundary.py tests/test_settings.py tests/test_model_lifecycle.py tests/test_probes.py tests/test_service_gate.py tests/llm_gateway tests/integration/test_rerank_stub_kong.py -q'`
3. `run -- sh -c 'cd backend && poetry run pytest tests/unit/test_rerank.py --cov=src.retrieval.rerank --cov-report=term-missing -q'` (changed lines need 90%)
4. `run -- sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/ && poetry check --lock'`
5. `run -- sh -c 'set -a; . ./.env.integration; set +a; cd backend && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'`
6. `run -- make test-unit`
7. `run --slot integration -- make test-integration`
8. `run -- sh -c 'python3 -m unittest discover -s tests/ci -p "test_*.py" && bash scripts/check_no_litellm.sh'`
9. `run --slot compose -- tests/compose/check_compose.sh`
10. Must print nothing (exit 1), after `git add`: `run -- git grep -niE 'voyage|rerank-3' -- backend/src backend/scripts .env.example docker-compose.yml .github backend/pyproject.toml`

## Out of scope

The no-score gate branch and wiring (E2-T11, so no `gate.py` or `main.py`), the second rerank call (D5), 15 against 30 candidates, live latency and score stability (E2-T2, E9-T1), golden-set fit (E5-T10), PII redaction and egress ack before the call (E2-T11), a reply size cap, any change to the transport or Kong, `post_json` keywords of E2-T15.

## Decisions

- research.md Decisions 1-11 are followed: `KongPost` type, wider catch list, `max_completion_tokens` 1000, JSON user message with `ensure_ascii=False`, strict reply check with `stop` only, unknown ids skip range and repeat checks, no cause on errors, no reply cap, the 0.1 s `shortcut:`, no `RERANK_CANDIDATES`/`RERANK_TOP_N` cross-check, no replacement for the Voyage URL tests.
- The 1000 cap is a constant, not a setting: the arch names no key for it.
- The client returns pairs in index order; `rerank_passages` sorts stably, so ties keep RRF order.
- One `setdefault` line in `_settings` replaces eight per-case edits and still sets both keys to the same value.
- UNVERIFIED: live OpenAI through Kong (no key); proven with stubs and a hand-made cassette only. E2-T15 has no plan yet, so its lines in the shared files can move.
