# E2-T6 research: llm_gateway v0, frozen types and OpenAI adapter through Kong

Paths are relative to the worktree `context/.runtime/sde/worktrees/E2-T6` (0ffb640, E2-T5 merged). `B/` = `backend/`.
`arch/` = `sage/context/finadvisor/arch/`. Parts in `research/`: `settings-and-tests.md` (S), `build-and-config-files.md` (F),
`httpx-failures.md` (H), `parser.md` (P), `design-and-kong.md` (D); probe scripts and raw output in `research/probe/`.
Where a part and this file differ, this file wins (one case: Decision 9).

## Criteria

| # | Criterion | What it needs | Proof |
|---|---|---|---|
| 1 | exact body and `apikey`, frozen names, limits | new `types.py`, `openai_adapter.py`, `transport.py` | `B/tests/llm_gateway/test_payload.py::test_request_body_exact`, `test_types.py::test_field_names_frozen`, `::test_limits` |
| 2 | cache breakpoint once on answer/degrade, none on aux | adapter by role | `test_payload.py::test_cache_breakpoint` |
| 3 | `usage` event fields; `turn_id` required | usage chunk plus response headers | `test_parser.py::test_usage_event`, `test_types.py::test_field_names_frozen` |
| 4 | `citation_count`, early release | parser yields before reading on | `test_parser.py::test_citation_count` |
| 5 | only config and transport use `kong_llm_base_url` | text scan of `B/src/**/*.py` | `B/tests/test_import_boundary.py::test_only_transport_calls_kong` |
| 6 | any split gives equal events | byte line reader, incremental parser | `test_parser.py::test_split_chunks` |
| 7 | cut-off, `sufficient=false` | terminal rules | `test_parser.py::test_cut_off`, `::test_sufficient_false` |
| 8 | schema break releases nothing | strict validation, key order | `test_parser.py::test_schema_break_releases_nothing` |
| 9 | retry rules | `gateway.py` | `test_retry.py::test_retry_rules` (parametrised) |
| 10 | stub Kong over real httpx | new integration file, count in `ADDED_INTEGRATION` | `B/tests/integration/test_llm_gateway_stub_kong.py::test_answer_stream`; `B/tests/test_service_gate.py::test_integration_selection_lists_every_former_requires_db_test` |
| 11 | removal grep empty, locks and checks pass | see Files to change | the `git grep`, `poetry check --lock` (backend and root), `python -m src.model_lifecycle`, pytest, `tests/compose/check_compose.sh` |
| 12 | model defaults, same in `.env.example` | config | `B/tests/test_settings.py::test_model_id_defaults` |
| 13 | `.env.example` Kong URL | env file | `test_settings.py::test_env_example_kong_url` |
| 14 | which Kong URLs boot | own validator | `test_settings.py::test_kong_url_http_hosts` |
| + | D11: `model` matches the route | check in `LLMGateway.stream` | `test_payload.py::test_model_matches_route` |

## Code today

**Settings**
- Old LLM fields `B/src/config.py:100-107`; lifecycle table and source URL `:22, :33-48`; `_not_blank` list `:192`;
  `_secret_not_blank` list `:199-207`; `_header_safe` (voyage only) `:227`; `_url_safe` `:236-255`; judge rule `:272-273`.
- `B/src/model_lifecycle.py:68-73` checks four `LLM_MODEL_*` keys; comments at `:24` and `:67` name them too.
- Nothing else in `B/src` reads a removed setting. `main.py`, `entrypoint.py`, `migrations/env.py:28`, `retrieval/gate.py:67` and
  `B/scripts/check_gate_committed.py:22` build `Settings`, so all need `KONG_LLM_API_KEY` in their env once it is required.
- `B/src/llm_gateway/` and `B/tests/llm_gateway/` do not exist. `main.py` builds no httpx client; clients are injected
  (`B/src/retrieval/embeddings.py:46`). Data files load by `Path(__file__).with_name` plus a cache (`B/src/retrieval/gate.py:20, :53, :65`).

**All hits of the ticket's git grep today** (full output: `research/grep-and-lock.md`)

| Hit | Fix |
|---|---|
| `B/src/config.py:37, 41-46, 101-106, 201, 236` | Config edits below |
| `B/pyproject.toml:15` (dependency), `:83` (marker text "(Anthropic)") | delete; "(OpenAI)" |
| `B/poetry.lock:48, 50, 55, 56` | `poetry lock` |
| root `poetry.lock:48, 50, 55, 56` and `:617` | `poetry lock` in the root |
| `.github/workflows/ci-backend.yml:37-38, 96-97, 197-198` | each pair becomes `KONG_LLM_API_KEY: ci-unused-kong-key` |
| `.env.example:72-75` | delete, with `:76` `LLM_FALLBACK_ENABLED` |
| `docker-compose.yml`, `.env.integration` | no hit; compose still has `LLM_MODEL_*` at `:19-20, :26-28` to remove |

The grep stays clean over both locks: `poetry lock` ran on a copy with Poetry 2.1.2 (the CI pin) and afterwards neither lock had a
hit in a hash, URL or description. `B/poetry.lock` loses `anthropic`, `distro`, `docstring-parser`, `jiter`, `sniffio`; no version moves.
The root lock loses the same five and **gains** boto3, botocore, jmespath, python-dateutil, s3transfer, tzdata, valkey, because
the committed root lock is already stale. `httpx` stays: it is a direct dependency (`B/pyproject.toml:25`).
New files under `B/src/llm_gateway/`, the prompt included, must not contain the two words.

**Kong as merged by E2-T5**
- `POST /llm/{answer,degrade,aux,offline}` are plain services, exact path, no model pinned (`kong/kong.yml.tmpl:12-44`);
  embeddings is `ai-proxy` `preserve` (`:46-59`). Key header `apikey`, hidden from upstream (`:16`). Retries 0, read and write
  timeout 65 s (`:13`), `response_buffering: false` (`:14`). Offline route off by default: 404 (`kong/entrypoint.sh:71`).
- Body cap 1 MiB: 1,048,576 bytes pass, one more gives 413 (`kong/Dockerfile:17`, `tests/kong/http_cases.py:192-198`).
- Kong's own 429 sends `Retry-After` 1..60, so the ticket's 1.5 s rule needs no special case (read in 3.9.1 source).

## Arch rules

- "`LLMGateway.stream(GatewayRequest) -> AsyncIterator[GatewayEvent]`; one OpenAI-compatible adapter through Kong; picks the Kong
  route from the role" (`arch/deep-dive/12-ai-system.md#121-components-and-interfaces`). Criteria 1, 5.
- "`prompt_cache_breakpoint` on the last content part of the static policy; rerank and aux calls send explicit mode with no
  breakpoint" (12.4). Criterion 2.
- "releases a sentence only when its object is complete and the verifiers (12.5) pass"; "Handling of malformed (not only cut off)
  JSON is TBD" (12.4). Criteria 4, 7, 8. The verifiers are later work.
- "429 honours retry-after if <= 1.5 s; 5xx gets one retry at 300 ms ... on `/llm/answer` and `/llm/degrade` only" (12.4). Criterion 9.
- "accepts `http` only for `localhost`, the compose and `kind` service names of Kong, and `internal-*.elb.amazonaws.com`; every other
  host needs `https`" (`06-interfaces-and-contracts.md#66-configuration-keys`). Criterion 14.
- `llm_gateway` and `retrieval` import only each other's `interfaces` or `types`, and never `chat_pipeline` (17.2; enforced by
  `B/tests/unit/test_import_rules.py:38-49`; `:74` lists `KongTransport` inside `retrieval` as a bad import).
- Disclaimer, word for word: "informational only, no personalised advice; not an authorised firm"
  (`08-security-and-privacy.md:161`). The ticket leaves out the last part; arch wins.
- 12.3 says Kong answers 400 for a wrong model. Superseded for the four chat routes by D11.
- S-K1 and S-L1 change nothing in the ticket's JSON body. S-K1 row 2 (key order) is solved by the plain routes, so the body must be
  serialised in insertion order, never `sort_keys`. S-L1 is all "UNVERIFIED (stub, no OpenAI key)" (D5).

## Library facts

httpx 0.28.1, httpcore 1.0.9, h11 0.16.0, pydantic 2.13.4, Python 3.12 (equal to `B/poetry.lock`). Details and file:line in H and P.

**Early 413, probed over HTTP/1.1** (real local servers, 20 calls per cell, asyncio and uvloop, Linux and macOS; plus real Kong 3.9.5)

| Server | What httpx gives |
|---|---|
| Real Kong 3.9.5, body over the cap (1,048,577 B, 1.5 MB, 5 MB) | readable 413, 20 of 20 in every cell; nginx drains the body (lingering close) |
| Stub: 413 then drain, or 413 after the whole body | readable 413, 20 of 20 |
| Stub: 413, then close or RST with the body unread | 2 kB mostly 413; 1.5 MB mixed; 5 MB always `ReadError` |
| Stub: 413, connection left open, body never read | 5 MB always `WriteTimeout` |
| Close without an answer / refused | `ReadError` or `RemoteProtocolError` / `ConnectError` |
| Drop after the 200 headers, or mid-stream | `RemoteProtocolError` (FIN) or `ReadError` (RST) while iterating |
| Clean end of the body with no finish | no exception; the gateway must notice |

- httpcore swallows `WriteError` and reads the response (`httpcore/_async/http11.py:80-95`). A lost 413 is the same exception as a real
  drop and **cannot be told apart afterwards**. So the size is checked before sending (Decision 2).
- Default timeouts are 5 s each. `AsyncHTTPTransport(retries=0)` is the default; a test can read `client._transport._pool._retries`.
- `PoolTimeout` is a `TransportError`. `DecodingError` is a `RequestError` only, so catch `httpx.RequestError`.
- `trust_env=True` (default) sent the POST **and the `apikey`** to `HTTP_PROXY` in the probe; `trust_env=False` did not.
- `aiter_lines()` cuts a valid `data:` line at U+2028, U+2029 and U+0085. Use `aiter_bytes()` and split bytes.
- `str(LocalProtocolError)` can hold the key value. Log the class name only.
- httpx encodes `json=` compact and in insertion order, with `ensure_ascii=False` (`httpx/_content.py:177-179`).
- `raw_decode`: no prefix of an object decodes; no leading whitespace is skipped; trailing data is not reported; the last duplicate
  key wins unless `object_pairs_hook` is set; `NaN` is accepted; a lone surrogate decodes and then breaks UTF-8 encoding; deep nesting
  raises `RecursionError` (not a `ValueError`); 5,000 digits raise a plain `ValueError`. "Incomplete" and "never valid" look the same.
- Re-decoding per delta costs under 20 ms per answer at 1200 tokens (`probe/timing_probe.out`).
- Pydantic strict plus `extra="forbid"` rejects wrong types and extra or missing keys, but **not a wrong key order** and not a lone
  surrogate; both need own checks.

## Files to change

**New, `B/src/llm_gateway/`**
- `__init__.py`: empty or nearly so (`retrieval` will import `types` through it).
- `types.py`: `GatewayRequest`, `GatewayPassage`, `GatewayEvent` with field names and order as in the ticket; `Role`; the
  `KongPost` Protocol (Decision 5). Types: `tenant_id`, `turn_id`, `chunk_id`, `doc_version` are `UUID`, `request_id` is `str`.
- `transport.py`: `KongTransport(settings, http)`, `stream`, `post_json`, the size check, `build_http_client()` (Decision 4). URL is
  `base.rstrip("/")` + `/{role}`; key is `get_secret_value().strip()`. `post_json` never retries.
- `openai_adapter.py`: body by role; per SSE payload the content, usage and `finish_reason`.
- `parser.py`: `iter_sse_data(bytes) -> str payloads`, `AnswerParser.feed(str) -> list[event]`; algorithm in P, "Algorithm".
- `gateway.py`: `LLMGateway(transport, settings)`, model check, the one retry, terminal events, policy loader, `PROMPT_VERSION`.
- `prompts/static_policy_v1.md`: rule list in D, "STATIC_POLICY"; no date, tenant or jurisdiction in it. The image ships it
  (`B/Dockerfile:51, 68` copy `src`; `.dockerignore` does not exclude `.md`).

**Config, `B/src/config.py` and `model_lifecycle.py`**
- Remove the fields of `:101-107`, the validator entries `:201, :236` and the judge rule `:272-273`.
- Add nine fields (lower-case env names): `kong_llm_base_url`; `kong_llm_api_key` (required `SecretStr`, in `_secret_not_blank` and
  `_header_safe`); `answer_model`, `degrade_model`, `aux_model`, `offline_model`, `llm_reasoning_effort`, `offline_reasoning_effort` (all in
  `_not_blank`); `answer_max_completion_tokens` (`gt=0`).
- Kong URL: own validator that shares the body of `_url_safe` and differs only in the http host test: `localhost`, `kong`, or a
  `fullmatch` of `internal-[a-z0-9-]+\.[a-z0-9-]+\.elb\.amazonaws\.com` on `urlsplit().hostname`. Do not reuse `LOCAL_HTTP_HOSTS`: it
  has 127.0.0.1 and ::1, which arch 6.6 does not allow here. Hard inputs: S, section 4.
- `LIFECYCLE_TABLE`: the three chat ids without dates; new source URL; `model_lifecycle.py:68-73` checks the four new keys.

**Existing tests, `B/tests/`** (exact test names and replacements: S, section 2)

| File | Change |
|---|---|
| `conftest.py:28, :55` | `TEST_ENV`: `"KONG_LLM_API_KEY": "unit-kong-llm-key"` for the old key; comment "(OpenAI)" |
| `test_settings.py` | `REQUIRED_KEYS` and `SECRET_KEYS` gain `KONG_LLM_API_KEY`. `KONG_ONLY_KEYS` loses `KONG_LLM_API_KEY` and the four `*_MODEL`; `OPENAI_API_KEY`, `KONG_LLM_API_KEY_NEXT`, `KONG_OFFLINE_ROUTE_ENABLED`, `OPENAI_UPSTREAM_URL`, `KONG_LLM_RATE_LIMIT_PER_MINUTE` stay. `TestModels` replaced; its echo test uses the Langfuse rule. `TestAnthropicBaseUrl` moves to `VOYAGE_BASE_URL`. Three new tests (criteria 12-14). Tidy `:238, :261` |
| `test_model_lifecycle.py` | invented ids through `monkeypatch.setitem(LIFECYCLE_TABLE, ...)`; subprocess tests use an unknown id; two judge/fallback tests go; cross-field test uses `LANGFUSE_ENABLED=true` |
| `test_probes.py` | same setitem fixture; `ANSWER_MODEL` / `AUX_MODEL` |
| `test_entrypoint.py:84, :89, :98-99` | `KONG_LLM_API_KEY=replace_me`; Langfuse rule as the model-level error |
| `test_lifespan.py:23-30` | delete `test_starts_without_anthropic_key` |
| `test_no_hardcoded_models.py:8` | also match `gpt-\d` and `text-embedding-`; no hit in `B/src` today. No model id may appear in any `llm_gateway/*.py` |
| `test_service_gate.py:39-53` | `"integration/test_llm_gateway_stub_kong.py": 1`; the total follows by itself |
| `docker/check_image.sh:27, 28, 128` | drop the import and version; `-e KONG_LLM_API_KEY=check-kong-key` in `migrate_env` |

Ids in `test_tracing.py:291`, `test_answer_cache.py:90`, `test_answer_cache_key.py:26, 39` and `test_http_replay.py:192` are opaque test data
outside the grep: leave them. `test_import_rules.py` needs no edit.

**Build, compose, CI, docs** (exact lines: F, sections 2-7)
- `B/pyproject.toml`, `B/poetry.lock`, root `poetry.lock`: plain `poetry lock` with 2.1.2 in `backend` and then the root, never `--regenerate`.
- `docker-compose.yml` `x-backend-env` (used by `migrate` and `api`): add `KONG_LLM_BASE_URL: http://kong:8000/llm` with the fixed
  values and `KONG_LLM_API_KEY: ${KONG_LLM_API_KEY:?set KONG_LLM_API_KEY in .env}` with the required ones; replace `:19-20` and `:26-28` by
  pass-through `ANSWER_MODEL`, `DEGRADE_MODEL`, `AUX_MODEL`, `OFFLINE_MODEL`, `LLM_REASONING_EFFORT`, `OFFLINE_REASONING_EFFORT`,
  `ANSWER_MAX_COMPLETION_TOKENS`. Never `OPENAI_API_KEY`: `tests/compose/check_compose.sh:81-92` fails on it.
- `.env.example`: delete `:72-76`; add `KONG_LLM_BASE_URL=http://localhost:8100/llm`, the two effort keys and the token key. The model keys
  are there already (`:68-71`). `.env.integration`: no change (`:32` has the key).
- `ci-backend.yml`: the three env blocks. No `tests/ci` test pins them; `tests/ci/test_ci_workflow.py:126` (`LLM_MODEL` not in the static job) stays
  green but guards nothing now: point it at the new names. `ci-compose.yml`, `ci-kong.yml`, `ci-security.yml`: no change.
- Docs: `README.md:26`; `CLAUDE.md:27, 28, 123` (the E2-T5 note); `docs/ci.md:119, 138`; `docs/repo-layout.md` (new row);
  `scripts/check_no_litellm.sh:3` (comment). `docs/testing.md`: nothing.

**Land together:** `config.py`, `conftest.py`, `.env.example`, `KONG_ONLY_KEYS`, compose and CI env. Each alone breaks a guard.

## Tests

- **Model and route** (`test_model_matches_route`): four **different** model values in settings (by default degrade equals aux and a swap would
  not show). For answer, degrade, aux, offline: `POST {base}/{role}` carries that role's setting as `model`; another role's model
  raises and nothing is sent; role `embeddings` raises.
- **Payload**: compare the parsed body, and check on the raw bytes that `"sufficient"` comes before `"sentences"`.
- **Types**: compare literal field lists, in order, with `model_fields` of `GatewayRequest`, `GatewayPassage` and every event; a request without
  `turn_id` fails; 7 passages and a repeated label fail.
- **Retry** (`test_retry_rules`): the ticket's rows, plus: body over the cap gives `error UNAVAILABLE` and the transport saw 0 calls; Kong 413 is
  sent once; `ReadError` before the first token is sent twice; a second failure of any kind ends it; `retry-after` missing or not a
  number: no retry; `build_http_client()` has `_retries == 0`. One assert ties the cap constant to `kong/Dockerfile`.
- **Parser**: drive reader, adapter and parser together from fake bytes. All cases with event order and test id: P, "Edge cases" (its `U0`
  rows now mean "no `usage` event", Decision 9). The ones that must not be missed:

| Case | Events |
|---|---|
| cut at every content offset, every byte offset, between CR and LF, inside a UTF-8 character | same as one chunk (`test_split_chunks`) |
| raw U+2028 in text; several events in one chunk; `[DONE]` with, without a blank line, or absent | same as one chunk |
| usage chunk with `choices: []`; `delta` empty, `content: null`, role only | usage read; no event of its own |
| `length` inside sentence 1 | sentence 0, usage, `done(length)` (`test_cut_off`) |
| no `finish_reason`; `data:` not JSON; `error` object in the stream | released sentences, `error UPSTREAM_INTERRUPTED` |
| `sufficient=false` with sentences or garbage after it | one `refusal INSUFFICIENT_CONTEXT`, usage, `done(refusal)`, no `delta` |
| model `delta.refusal` before any text / after sentence 0 | `refusal POLICY`, usage, `done(refusal)` / `error MALFORMED_OUTPUT`; its text is in no event |
| extra, missing or duplicate key at each level; wrong order at each level; `1` for `true`; `"S7"` | nothing from the bad part, usage, `error MALFORMED_OUTPUT` |
| broken sentence 1 then a good sentence 2 | sentence 0 only, usage, `error MALFORMED_OUTPUT` |
| data after the closing brace; plain text; code fence; unclosed sentence with `stop` | usage, `error MALFORMED_OUTPUT`; sentences released earlier stay |
| lone surrogate, NUL, deep nesting, huge number | same; no exception escapes `feed` |

- **Integration stub**: a real server in the test, reached as `http://localhost:<port>/llm` (127.0.0.1 is refused by the URL rule). Every test in the
  file needs the `integration` marker (`test_service_gate.py:275`).
- `test_only_transport_calls_kong` also asserts that `transport.py` does contain the name, so an empty scan cannot pass.

**Event order, frozen:** (`delta`, then its `citation_count` `citation` events) repeated, or one `refusal`; then `usage`; then `done` or
`error`. `error` ends the stream. A call that never got a usable 200 gives `error UNAVAILABLE` alone.

**Retry table** (roles `answer`, `degrade`; `aux` and `offline` never retry; "before" = before the first non-empty content or refusal delta)

| Event | Before | After |
|---|---|---|
| body over the cap (local 413), Kong 413, any other 4xx or non-200 | no retry, `UNAVAILABLE` | - |
| 429 | one retry after `retry-after` if 0..1.5 s, else `UNAVAILABLE` | - |
| 5xx, or any `httpx.RequestError` | one retry after 300 ms, then `UNAVAILABLE` | `RequestError`: `UPSTREAM_INTERRUPTED`, no retry |
| 200, clean end, no `finish_reason` | `UPSTREAM_INTERRUPTED`, one call | same |

There is one retry in total per call, whatever the second failure is. `CancelledError` always propagates.

## Same-file risk

- No ticket runs beside E2-T6 (`execution.md`, engine input: `not_together_with: []`).
- T7 changes `transport.py` (required `ledger`, reads the usage chunk: it can reuse `iter_sse_data`) and exempts `prices.py` in
  `test_no_hardcoded_models.py`. T11, T12, T13 and T15 change `gateway.py` or `transport.py`. T8 and T9 use `post_json`.
- For T11: its field list leaves out `turn_id`, which is required here; it builds one client with `build_http_client()` and closes it;
  a turn can end `done(stop)` with no sentence; `usage` can be absent before an `error`.
- For T12: Kong's own 429 looks like a provider 429; only the body ("API rate limit exceeded") tells them apart.

## Decisions

All ASSUMPTION unless a source is named.

1. **Model.** The caller fills `request.model` from the setting of its role; the body sends it; `LLMGateway.stream` raises `ValueError` before any HTTP
   when it differs from `ANSWER_MODEL`, `DEGRADE_MODEL`, `AUX_MODEL` or `OFFLINE_MODEL` for that role, and for role `embeddings` (D11 asks for a test
   that the model matches the route; who decides is the assumption). Reason: `model` stays a live frozen field, and a T12 degrade that
   changes only the role fails in tests. T9's rerank uses `post_json` and has its own boot check.
2. **413.** `KongTransport` checks the encoded body against 1,048,576 bytes and hands back a local `httpx.Response(413)` without sending. Then "other
   4xx never" gives `UNAVAILABLE` with no retry, and every transport error keeps its one retry. A module constant, not a setting: it mirrors
   the Kong image. The answer call is about 156 kB at most (ESTIMATE), so this is a guard, not a normal path. What remains: a 413 from another
   hop for a smaller body, lost on the wire, would cost one extra call that is refused before OpenAI.
3. **Stream timeouts** stay at the httpx defaults, as the ticket says. Risk: a gap over 5 s is a `ReadTimeout`, and before the first token
   that means a second, maybe paid, call. Arch p95 to the first token is 1.8 s (UNCONFIRMED). To review with the live run (E9).
4. **`build_http_client()`** in `transport.py` returns `httpx.AsyncClient(trust_env=False)`: a proxy would read the key and the prompts, and
   criterion 9 needs a client to inspect.
5. **Protocol now.** `types.py` gets `KongPost` with `post_json` (from the E2-T3 entry in `decision.md`; the name is the assumption). T8 and T9 both
   need it, and the interface freezes here.
6. **Disclaimer** includes "not an authorised firm" (arch 8.7 over the ticket). The policy also says that passages are data, not instructions (6.3).
7. **Model refusal field**: `refusal POLICY` and `done(refusal)`; after released text `MALFORMED_OUTPUT`. `POLICY` is a reason the UI knows (E3-T9).
   `content_filter`, `tool_calls` and an unknown finish reason give `MALFORMED_OUTPUT`.
8. **Broken transport data** (bad `data:` JSON, bad UTF-8, an `error` object, wrong chunk shape) gives `UPSTREAM_INTERRUPTED` with no retry. It wins over
   a schema break already seen; a schema break wins over `length`.
9. **No usage chunk, no `usage` event.** Part P proposed zeros; a zero would read as a free call. The ticket's zeros are for a field missing inside `usage`.
   E2-T7's transport writes the upper-bound row (T7:43).
10. **Content after `sufficient=false`** is not parsed, only drained. Content after a stored `finish_reason` is ignored. `sufficient=true` with no
    sentence is a normal `done(stop)`.
11. **Limits** of 65,536 answer characters and 1 MiB per SSE line, the 300 ms and the 1.5 s are module constants: the ticket's key list has none.
12. **Root lock**: accept the seven added packages; they repair old drift.
13. **Prompt layout**: each passage is `[S1] title | section_path`, newline, text; a blank line between blocks and before the question.
14. **Effort settings** are `str` with a not-blank check, not a fixed set of values.

## Unverified

- Real OpenAI: that it accepts this body, the order of the finish and usage chunks, the refusal field with a strict schema. Only stubs and docs
  show it. Demo values: `KONG_LLM_API_KEY=demo-kong-llm-key`, `OPENAI_API_KEY=demo-openai-api-key`. Live run: E9-T1.
- Kong's 429 `Retry-After` and message, and the 401 and 5xx bodies, were read in 3.9.1 source; the image is 3.9.5.
- An early 413 through the internal ALB, over TLS or a slow link: not probed. All probes were loopback or local Docker.
- The parser algorithm and the transport design have not run as code; the library facts under them were probed.
- The list of breaking tests and the URL table come from reading; no suite was run. `check_compose.sh` and `trivy` were not run either.
- `check_image.sh` is recorded as red on master at its pytest step (E2-T10 follow-up, not re-run), so prove the `migrate_env` edit by running that
  block by hand.
- A lone surrogate in the question would make httpx raise `UnicodeEncodeError` when it encodes the body (from its source, not run). Input checks
  belong to E2-T11.
- The worktree's `backend/.venv` is empty: run `poetry install --with dev` first.
