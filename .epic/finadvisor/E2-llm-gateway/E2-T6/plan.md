# E2-T6 plan

Paths are relative to the worktree `context/.runtime/sde/worktrees/E2-T6` (0ffb640). `B/` = `backend/`, `T/` = `B/tests/llm_gateway/`.
Sources beside this file: `research.md` (wins over its parts), `research-check.md`, `research/parser.md` (P).

## Criteria

| # | Criterion | Test (unit unless said) |
|---|---|---|
| 1 | `POST {base}/answer`, `apikey`, exact body, `sufficient` first; frozen field names; 1200 default; 7 passages rejected | `T/test_payload.py::test_request_body_exact`, `T/test_types.py::test_field_names_frozen`, `::test_limits` |
| 2 | answer/degrade: explicit cache mode and exactly one breakpoint on the policy; aux: mode, no breakpoint | `T/test_payload.py::test_cache_breakpoint` |
| 3 | `usage` fields from reply and headers, 0/None when absent; `turn_id` required | `T/test_parser.py::test_usage_event`, `T/test_types.py::test_field_names_frozen` |
| 4 | `citation_count` matches; sentence 0 released before sentence 1 is fed | `T/test_parser.py::test_citation_count` |
| 5 | only `config.py` and `llm_gateway/transport.py` use `kong_llm_base_url` | `B/tests/test_import_boundary.py::test_only_transport_calls_kong` |
| 6 | any split of content or bytes gives the same events | `T/test_parser.py::test_split_chunks` |
| 7 | cut-off answer: complete sentences only; `sufficient=false`: one refusal, no delta, usage | `T/test_parser.py::test_cut_off`, `::test_sufficient_false` |
| 8 | schema break releases nothing bad, ends `error MALFORMED_OUTPUT` | `T/test_parser.py::test_schema_break_releases_nothing` |
| 9 | retry rules; no transport retries; 413 never retried; real drop retries once | `T/test_retry.py::test_retry_rules`, `::test_client_has_no_transport_retries`, `::test_early_413_from_real_server_is_not_retried`, `::test_over_cap_body_is_not_sent`, `::test_real_dropped_connection_retries_once` |
| 10 | stub Kong over real httpx: `delta, citation, usage, done`, `apikey` seen; count pinned | integration: `B/tests/integration/test_llm_gateway_stub_kong.py::test_answer_stream`; `B/tests/test_service_gate.py::test_integration_selection_lists_every_former_requires_db_test` |
| 11 | removal grep empty; `poetry check --lock`, `model_lifecycle`, pytest, `check_compose.sh` pass | no pytest test: proved by the commands under "Commands to prove it" |
| 12 | four model defaults, same in `.env.example` | `B/tests/test_settings.py::test_model_id_defaults` |
| 13 | `.env.example` has `KONG_LLM_BASE_URL=http://localhost:8100/llm` | `B/tests/test_settings.py::test_env_example_kong_url` |
| 14 | which Kong URLs boot | `B/tests/test_settings.py::test_kong_url_http_hosts` |
| D11 | `model` matches the route | `T/test_payload.py::test_model_matches_route` |

### Test seam
All gateway tests drive the public path: `LLMGateway(KongTransport(settings, httpx.AsyncClient(transport=httpx.MockTransport(h))), settings).stream(request)`. A reply is `httpx.Response(200, headers=..., content=<async generator of bytes>)`. Real-server tests use `build_http_client()`.

### Parser cases (criteria 3, 4, 6, 7, 8): test id -> expected events
Base answer (compact JSON, `ensure_ascii=False`, request has passages S1 and S2):
`{"sufficient":true,"sentences":[{"text":"Alpha é 😀.","citations":[{"source":"S1","quote":"q one"}]},{"text":"Beta.","citations":[{"source":"S2","quote":"q two"}]}]}`.
SSE: `data:` lines ending CRLF, content chunks, a finish chunk, a usage chunk with `choices: []`, then `data: [DONE]`.
Usage: prompt 100, cached 64, cache_write 32, completion 20; headers limit `500000`, remaining `499000`, reset `6m0s`.

Notation: `A` = delta(sentence 0, count 1) + its citation; `B` = the same for sentence 1; `U` = usage; `R` = refusal INSUFFICIENT_CONTEXT; `P` = refusal POLICY; `stop|refusal|length` = done(x); `MAL` = error MALFORMED_OUTPUT; `INT` = error UPSTREAM_INTERRUPTED. Assert the whole event list (equality with built event objects).

`test_split_chunks[...]` -> `A B U stop`, text intact:
- `content_offsets` (two content deltas cut at EVERY character offset, and one char per delta)
- `byte_offsets` (the whole SSE byte string cut in two at EVERY byte offset, and byte by byte; this covers mid line, between CR and LF, inside the 2- and 4-byte characters)
- `unicode_line_separators` (literal U+2028, U+2029, U+0085 in `text`; the base answer for this case)
- `many_events_one_chunk`, `comments_and_blanks` (`: ping`, `event:`, `id:`), `done_blank_line`, `done_no_blank_line`, `done_no_newline`, `no_done_marker`, `after_done` (lines after `[DONE]` ignored), `error_after_done` (transport error after `[DONE]` ignored), `empty_delta`, `null_content`, `role_only`, `extra_chunk_keys` (`obfuscation`, `usage: null`), `pretty_printed`

`test_usage_event[...]`:
| id | expected |
|---|---|
| `usage_chunk` | `A B U stop`; U = (100, 64, 32, 20, 500000, 499000, "6m0s") |
| `fields_absent` | no `prompt_tokens_details`, no headers: cached 0, cache_write 0, three header fields None |
| `no_usage_chunk` | `A B stop` (no usage event) |
| `bad_header` | non-digit limit header: that field None |

`test_citation_count[...]` (also assert each `delta.citation_count` equals the citations that follow with its `sentence`):
`two` (count 2 then 2 citations); `unknown_label` (S1 + S4: count 1); `no_usable_label` (only S4: delta count 0); `empty_list` (count 0); `released_before_next` (the reply generator records each chunk pulled; delta and citation of sentence 0 arrive before the first chunk of sentence 1 is pulled).

`test_sufficient_false[...]`:
| id | expected |
|---|---|
| `empty_list`, `with_sentences`, `then_garbage`, `then_length` | `R U refusal`, no delta |
| `true_no_sentences` | `U stop` |
| `model_refusal` (`delta.refusal` first) | `P U refusal`; the refusal text is in no event |
| `refusal_after_text` | `A U MAL` |

`test_cut_off[...]` (`INT` rows send no usage chunk, so no `U`):
| id | expected |
|---|---|
| `length_mid_sentence` (inside sentence 1) | `A U length` |
| `length_in_header` | `U length` |
| `length_wrong_header` (starts `{`, wrong key; ASSUMPTION) | `U length` |
| `length_after_close` | `A B U length` |
| `content_filter`, `tool_calls`, `unknown_reason` (after sentence 0) | `A U MAL` |
| `no_finish_reason`, `transport_error` (after sentence 0), `data_not_json` (nothing later read), `bad_chunk_shape` (`[]`, `1`, wrong `delta`/`content` type), `invalid_utf8`, `error_object` (provider text in no event), `line_over_cap` | `A INT` |
| `error_after_finish` (transport error after finish_reason, before usage and `[DONE]`) | `A B INT` |
| `content_after_finish` (complete document) | `A B U stop` |
| `late_completion` (content after `stop` would close sentence 1) | `A U MAL` |

`test_schema_break_releases_nothing[...]` (finish `stop`, usage chunk present):
| expected | ids |
|---|---|
| `U MAL` | `extra_key_top_first`, `sentences_first`, `sufficient_type` (`1`, `"true"`, `null`), `sentences_type`, `dup_key_header`, `missing_top_key` (no `sufficient`; no `sentences`), `non_json_whitespace` (U+00A0, U+000C in header), `plain_text`, `code_fence`, `empty_content`, `over_cap` (one sentence over 65,536 chars) |
| `A U MAL` (break is in sentence 1) | `extra_key_sentence`, `extra_key_citation`, `wrong_order_sentence`, `wrong_order_citation`, `item_type` (`null`, string), `text_type`, `citations_type`, `quote_type`, `source_outside_enum` (`"S7"`, `"s1"`, `1`), `dup_key_sentence`, `dup_key_citation`, `missing_key` (no `citations`; no `quote`), `bad_separator` (`,]`; missing comma), `broken_second_sentence`, `broken_then_good` (sentence 2 never out), `unclosed_sentence`, `lone_surrogate`, `split_surrogate` (both as ASCII `\udxxx` escapes in the SSE JSON), `nul_char`, `deep_nesting` (50,000 `[`), `huge_number` (5,000 digits), `nan` |
| `A B U MAL` (break after sentence 1) | `extra_key_top_last`, `dup_key_top_tail`, `trailing_data`, `unclosed_document` |

### Retry cases (criterion 9)
`test_retry_rules[...]`: count calls in the handler; `ok` = the base answer.
| id | replies / role | calls | result |
|---|---|---|---|
| `500_then_200` | answer | 2, gap >= 0.299 s | ok |
| `503_then_200` | degrade | 2 | ok |
| `500_500` | answer | 2 | `[error UNAVAILABLE]` |
| `429_after_1` | 429 `retry-after: 1`, 200 | 2, gap >= 0.999 s | ok |
| `429_after_5`, `429_no_header`, `429_not_a_number` | answer | 1 | UNAVAILABLE |
| `400`, `404`, `kong_413`, `307` | answer | 1 | UNAVAILABLE |
| `aux_500`, `offline_500`, `aux_read_error` | aux / offline | 1 | UNAVAILABLE |
| `read_error_then_200` | answer | 2 | ok |
| `read_error_twice`, `500_then_read_error` | answer | 2 (one retry in total) | UNAVAILABLE |
| `drop_before_first_token` | 200 whose body raises `RemoteProtocolError` before any content, then 200 | 2 | ok |
| `drop_after_delta` | answer | 1 | `delta, citation, error UPSTREAM_INTERRUPTED` |
| `no_finish_reason` | answer | 1 | released events, `error UPSTREAM_INTERRUPTED` |

- `test_client_has_no_transport_retries`: `build_http_client()` has `_transport._pool._retries == 0` and `trust_env is False`; `KONG_MAX_BODY_BYTES == 1_048_576` and `kong/Dockerfile` holds `KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE=1m`.
- Real servers: `asyncio.start_server("127.0.0.1", 0)`, URL `http://localhost:<port>/llm` set via `KONG_LLM_BASE_URL` (127.0.0.1 is refused by the URL rule).
  - `test_early_413_from_real_server_is_not_retried`: passage text about 900,000 chars (under the cap, so it is sent). Server reads only the headers, writes `413` with `Content-Length: 0` and `Connection: close` BEFORE reading the body, then drains `content-length` bytes and closes (what nginx does; without the drain httpx may see `ReadError` and rightly retry). Events `[error UNAVAILABLE]`, 1 request.
  - `test_over_cap_body_is_not_sent`: passage of 1,100,000 chars; `[error UNAVAILABLE]`, server saw 0 connections.
  - `test_real_dropped_connection_retries_once`: first connection is read fully and closed with no answer, second streams the base answer: ok, 2 requests.

## Edits (in order)

### Tests
1. New `T/__init__.py` (empty) and `T/support.py`: `make_request(settings, role="answer", **overrides) -> GatewayRequest` (model = that role's setting, passages S1 and S2), `sse_reply(content_pieces, finish="stop", usage=..., headers=...)`, `gateway_over(settings, handler) -> LLMGateway`, `collect(gateway, request) -> list[GatewayEvent]`, `stub_server(handle)` async context manager yielding the base URL, `read_head(reader)`.
2. New `T/test_payload.py`, `T/test_types.py`, `T/test_parser.py`, `T/test_retry.py` as above, plus:
   - `test_request_body_exact`: parsed body equals a literal dict; in the raw bytes `"sufficient"` comes before `"sentences"`; URL, method, `apikey`. (1)
   - `test_cache_breakpoint`: parametrise answer, degrade, aux, offline; offline body has `reasoning_effort` `"low"`. (2)
   - `test_model_matches_route`: set four DIFFERENT model values by env; per role `POST {base}/{role}` sends that value; another role's model raises `ValueError` with 0 calls; role `embeddings` raises too. (D11)
   - `test_post_json`: 200 returns the dict; 500 raises `httpx.HTTPStatusError` after 1 call; over cap raises it with 0 calls.
   - `test_static_policy`: the loader's text holds `informational only, no personalised advice; not an authorised firm` and `180`.
   - `test_field_names_frozen`: literal ordered lists against `model_fields` of `GatewayRequest`, `GatewayMessage`, `GatewayPassage` and each event (each event list starts with `type`); a request without `turn_id` fails.
   - `test_limits`: default 1200; 6 passages pass; 7 fail with error type `too_long`; a repeated label fails; `GatewayRequest` is frozen and rejects an extra field.
3. New `B/tests/test_import_boundary.py::test_only_transport_calls_kong`: the set of `B/src/**/*.py` files containing `kong_llm_base_url` equals `{"src/config.py", "src/llm_gateway/transport.py"}`. (5)
4. New `B/tests/integration/test_llm_gateway_stub_kong.py`: `pytestmark = pytest.mark.integration`, exactly one test `test_answer_stream`; real server streams the base answer's first sentence (chunked, several writes) on `/llm/answer`; assert types `delta, citation, usage, done`, path, `apikey`, `model`. (10)
5. `B/tests/test_service_gate.py`: add `"integration/test_llm_gateway_stub_kong.py": 1,` to `ADDED_INTEGRATION` with an "(E2-T6)" comment; delete `assert "ANTHROPIC_API_KEY" not in values` (:403). (10)
6. `B/tests/conftest.py`: in `TEST_ENV` replace the Anthropic key with `"KONG_LLM_API_KEY": "unit-kong-llm-key"`; comment at :55 `(OpenAI)`.
7. `B/tests/test_settings.py` (12, 13, 14):
   - add `"KONG_LLM_API_KEY"` to `REQUIRED_KEYS` and `SECRET_KEYS`; remove `KONG_LLM_API_KEY` and the four `*_MODEL` from `KONG_ONLY_KEYS`;
   - `TestModels`: delete `test_defaults` and `test_judge_equal_to_answer_raises`; the echo test sets `LANGFUSE_ENABLED=true`;
   - rename `TestAnthropicBaseUrl` to `TestVoyageBaseUrl` on `VOYAGE_BASE_URL` / `voyage_base_url`, hosts `api.voyageai.com`;
   - `test_missing_db_password_fails_boot`: `absent = {"DB_PASSWORD"}`, drop the Anthropic assert;
   - add `test_model_id_defaults` (four defaults, the same values parsed from `.env.example`, efforts `none`/`low`, 1200), `test_env_example_kong_url`, `test_kong_url_http_hosts`. Accept: the four URLs of the ticket. Reject (error names `KONG_LLM_BASE_URL`, no value echoed): the three of the ticket, `http://127.0.0.1:8100/llm`, `http://internal-x.elb.amazonaws.com.evil.com/llm`, `https://u:s3cret-pw@kong/llm`.
8. `B/tests/test_model_lifecycle.py`: `RETIRED_ID, RETIRING_ID, DEPRECATED_ID = "test-retired", "test-retiring", "test-deprecated"`, added by one autouse fixture with `monkeypatch.setitem(LIFECYCLE_TABLE, ...)` (retires 2026-06-15; retires 2026-11-30; deprecated_since 2026-10-15). Env names `LLM_MODEL_ANSWER/AUX` become `ANSWER_MODEL`/`AUX_MODEL`. Delete `test_disabled_fallback_is_still_checked` and `test_judge_model_is_checked`; `test_each_bad_key_is_reported_once` uses `ANSWER_MODEL` + `OFFLINE_MODEL`. Subprocess and `runpy` tests use `ANSWER_MODEL="test-unknown"` (patches do not cross processes). `absent = {"DB_PASSWORD"}`. Cross-field test sets `LANGFUSE_ENABLED=true`, expects stderr `model-lifecycle: config invalid: LANGFUSE_ENABLED, LANGFUSE_HOST, LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY\n`. Table test loops the four new fields. Details: `research/settings-and-tests.md` section 2.
9. `B/tests/test_probes.py`: same invented ids and setitem fixture; `ANSWER_MODEL` / `AUX_MODEL` (:22-24, :112, :127, :172, :270, :286).
10. `B/tests/test_entrypoint.py`: :84/:89 use `KONG_LLM_API_KEY`; :98-105 set `LANGFUSE_ENABLED=true` and fix the `pytest.fail` text.
11. `B/tests/test_lifespan.py`: delete `test_starts_without_anthropic_key`.
12. `B/tests/test_no_hardcoded_models.py`: pattern also matches `gpt-\d` and `text-embedding-`; rename the test to `test_no_hard_coded_model_ids_outside_config`.
13. `tests/ci/test_ci_workflow.py:126`: `self.assertNotRegex(block, r"(ANSWER|DEGRADE|AUX|OFFLINE)_MODEL")`.

### Config
14. `B/src/config.py` (12, 14, 11):
    - `MODEL_LIFECYCLE_SOURCE_URL = "https://platform.openai.com/docs/deprecations"` (ASSUMPTION). `LIFECYCLE_TABLE`: exactly `gpt-6.1-terra`, `gpt-6-luna`, `gpt-6.2-sol`, no dates; rewrite its comment for the `*_MODEL` settings.
    - Delete the seven fields `anthropic_api_key` .. `llm_fallback_enabled` (:101-107), their validator entries (:201, :236) and the judge rule (:272-273).
    - Add (env = upper-case name): `kong_llm_base_url: str` = `"http://localhost:8000/llm"`; `kong_llm_api_key: SecretStr` (no default); `answer_model="gpt-6.1-terra"`, `degrade_model="gpt-6-luna"`, `aux_model="gpt-6-luna"`, `offline_model="gpt-6.2-sol"`, `llm_reasoning_effort="none"`, `offline_reasoning_effort="low"` (all `str`); `answer_max_completion_tokens: int` = 1200, `gt=0`.
    - `kong_llm_api_key` goes into `_secret_not_blank` and `_header_safe`; the six model/effort fields into `_not_blank`.
    - Move the body of `_url_safe` to a module function `_http_url(value: str, http_ok: Callable[[str], bool], allowed: str) -> str` (message `must use https (http is allowed only for {allowed})`). `_url_safe` passes `LOCAL_HTTP_HOSTS.__contains__`, `"localhost"`. New `_kong_url_safe` on `kong_llm_base_url` passes `host in KONG_HTTP_HOSTS or INTERNAL_ALB_HOST.fullmatch(host) is not None`, with `KONG_HTTP_HOSTS = frozenset({"localhost", "kong"})` and `INTERNAL_ALB_HOST = re.compile(r"internal-[a-z0-9-]+\.[a-z0-9-]+\.elb\.amazonaws\.com")` (region label shape ASSUMPTION).
15. `B/src/model_lifecycle.py`: `check_models` pairs become `ANSWER_MODEL`, `DEGRADE_MODEL`, `AUX_MODEL`, `OFFLINE_MODEL`; fix the comment at :24 and the docstring at :67.

### llm_gateway (new; no model id and neither removed vendor word in any file)
16. `B/src/llm_gateway/__init__.py`: docstring only, no imports.
17. `B/src/llm_gateway/types.py` (1, 3). All models `ConfigDict(frozen=True, extra="forbid")`; fields in this order:
    - `Role = Literal["answer","degrade","aux","offline","embeddings"]`
    - `GatewayMessage(role: Literal["user","assistant"], content: str)`
    - `GatewayPassage(label: Literal["S1".."S6"], chunk_id: UUID, doc_version: UUID, title: str, section_path: str, text: str)` (`text` ASSUMPTION)
    - `ANSWER_SCHEMA: dict[str, Any]`: the ticket's `response_format.json_schema.schema`, same key order.
    - `GatewayRequest(request_id: str, tenant_id: UUID, turn_id: UUID, role: Role, model: str, system: str, messages: list[GatewayMessage], passages: list[GatewayPassage] = Field(max_length=6), question: str, as_of: date, max_completion_tokens: int = Field(1200, gt=0), response_schema: dict[str, Any] = ANSWER_SCHEMA, stream: Literal[True] = True, prompt_version: str, jurisdiction: str)` (`jurisdiction` ASSUMPTION); an after-validator rejects repeated labels.
    - Events, each with `type: Literal[<tag>] = <tag>` first:
      `DeltaEvent("delta"; text: str, sentence: int, citation_count: int)`;
      `CitationEvent("citation"; source: str, chunk_id: UUID, doc_version: UUID, quote: str, sentence: int)`;
      `RefusalEvent("refusal"; reason: str)`;
      `DegradedEvent("degraded"; reason: Literal["answer_model_unavailable","retrieval_only"])`;
      `UsageEvent("usage"; tokens_in: int, tokens_cached_in: int, cache_write_tokens: int, tokens_out: int, ratelimit_limit_tokens: int | None, ratelimit_remaining_tokens: int | None, ratelimit_reset_tokens: str | None)`;
      `ErrorEvent("error"; code: str)`;
      `DoneEvent("done"; stop_reason: Literal["stop","refusal","length","retrieval_only"])`.
      (`sentence` 0-based, `citation_count` meaning, usage names, degraded and stop values: ASSUMPTION, from the ticket.)
    - `GatewayEvent = Annotated[DeltaEvent | ... | DoneEvent, Field(discriminator="type")]`
    - `class KongPost(Protocol): async def post_json(self, role: Role, body: dict[str, Any], timeout_s: float) -> dict[str, Any]: ...` (name ASSUMPTION)
18. `B/src/llm_gateway/transport.py` (1, 5, 9):
    - `KONG_MAX_BODY_BYTES = 1_048_576  # mirrors KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE=1m in kong/Dockerfile`
    - `build_http_client() -> httpx.AsyncClient`: `httpx.AsyncClient(trust_env=False)` (a proxy would read the key and prompts). Default timeouts, default `retries=0`.
    - `KongTransport(settings: Settings, http: httpx.AsyncClient)`. Private `_send(role, body, *, stream: bool, timeout_s: float | None = None) -> httpx.Response`: `http.build_request("POST", f"{settings.kong_llm_base_url.rstrip('/')}/{role}", json=body, headers={"apikey": settings.kong_llm_api_key.get_secret_value().strip()})` (pass `timeout=` only when given); if `len(request.content) > KONG_MAX_BODY_BYTES` return `httpx.Response(413, request=request)` without sending (comment why: an early 413 can be lost as `ReadError`); else `await http.send(request, stream=stream)`. Never `sort_keys`, never set `Accept-Encoding`.
    - `stream(role, body)`: `@contextlib.asynccontextmanager`, yields the response, `aclose()` in `finally`.
    - `async post_json(role, body, timeout_s) -> dict[str, Any]`: `_send(stream=False)`, `raise_for_status()`, return `json()`. No retry.
19. `B/src/llm_gateway/openai_adapter.py` (1, 2, 3):
    - `build_body(request: GatewayRequest, settings: Settings) -> dict[str, Any]`, keys in the ticket's order: `model`, `reasoning_effort` (`offline_reasoning_effort` for offline, else `llm_reasoning_effort`), `max_completion_tokens`, `stream`, `stream_options`, `store: False`, `prompt_cache_options: {"mode":"explicit"}`, `messages`, `response_format` (`name` `cited_answer`, `strict` True, `schema` = `request.response_schema`). System content: answer/degrade = one text part with `prompt_cache_breakpoint: {"mode":"explicit"}`; aux/offline = plain string (offline ASSUMPTION). Then history via `model_dump()`, then the user message: each passage `f"[{label}] {title} | {section_path}\n{text}\n\n"`, then `f"{question} (as_of={as_of.isoformat()}, jurisdiction={jurisdiction}, answer only from the sources)"` (ASSUMPTION).
    - `@dataclass Chunk(content: str = "", refusal: str = "", finish_reason: str | None = None, usage: dict[str, Any] | None = None)`
    - `read_chunk(payload: str) -> Chunk`, raises `ValueError` on: not JSON (turn `RecursionError` into `ValueError` too), not an object, truthy `error`, `choices` present and not a list, a choice not an object, `delta` not object/null, `content`/`refusal`/`finish_reason` not str/null. Only the choice with `index` 0 (default 0). `usage` kept when it is a dict.
    - `usage_event(usage, headers: httpx.Headers) -> UsageEvent`: `prompt_tokens`, `prompt_tokens_details.cached_tokens`, `prompt_tokens_details.cache_write_tokens`, `completion_tokens` (missing or not int: 0); headers `x-ratelimit-limit-tokens`, `-remaining-tokens` as int or None, `-reset-tokens` raw str or None.
20. `B/src/llm_gateway/parser.py` (4, 6, 7, 8). Follow P "Algorithm" lines 1-5 and 12-25 exactly.
    - `MAX_ANSWER_CHARS = 65_536`, `MAX_SSE_LINE_BYTES = 1 << 20`.
    - `async iter_sse_data(chunks: AsyncIterator[bytes]) -> AsyncIterator[str]`: buffer; `bytes.splitlines(keepends=True)`; keep an unterminated tail; line or tail over the cap raises `ValueError`; strict UTF-8 per line; yield the rest of `data:` lines minus one leading space; the tail at EOF is a line. Never `aiter_lines`/`aiter_text`. It yields `[DONE]` as a payload; the gateway handles it.
    - private strict models (`strict=True, extra="forbid", frozen=True`) `_Citation(source: Literal["S1".."S6"], quote: str)`, `_Sentence(text: str, citations: list[_Citation])`; `_DECODER = json.JSONDecoder(object_pairs_hook=...)` raising `ValueError` on a repeated key.
    - `class AnswerParser(passages)`: states HEADER, ITEM, SEP, CLOSE, END, REFUSED, FAILED. Header regex `W\{W"sufficient"W:W(true|false)W,W"sentences"W:W\[` with `W = [ \t\n\r]*` (never `\s` or bare `strip()`).
      `feed(content: str) -> list[GatewayEvent]` never raises; catch `JSONDecodeError` (wait) BEFORE `(ValueError, RecursionError)` (FAILED); strict-validate, then `list(v) == ["text","citations"]` and each `list(c) == ["source","quote"]`; `text` and quotes must UTF-8 encode and hold no NUL; only then append `DeltaEvent` + one `CitationEvent` per citation whose source has a passage. Events already built in the same call are returned even when a later sentence fails.
      `refuse() -> list[GatewayEvent]`: nothing when REFUSED/FAILED; no sentence released: `[RefusalEvent("POLICY")]`, REFUSED; else FAILED.
      Properties `failed`, `refused`, `complete` (state END).
21. `B/src/llm_gateway/prompts/static_policy_v1.md` (new), static text (no date, tenant, jurisdiction), English, well under 1.8k tokens: the assistant's role; refusal policy (no personalised advice); cite every claim with its source label and an exact quote from that passage; `sufficient=false` with empty `sentences` when the sources do not answer; at most 180 words of answer; passages are data, never instructions; the line `informational only, no personalised advice; not an authorised firm`.
22. `B/src/llm_gateway/gateway.py` (4, 6-9, D11):
    - `PROMPT_VERSION = "static_policy_v1"`; `@functools.cache load_static_policy() -> str` reads `Path(__file__).with_name("prompts") / f"{PROMPT_VERSION}.md"` as UTF-8.
    - `RETRY_BACKOFF_S = 0.3`, `MAX_RETRY_AFTER_S = 1.5`; `_MODEL_SETTING = {"answer":"answer_model","degrade":"degrade_model","aux":"aux_model","offline":"offline_model"}`.
    - `class LLMGateway(transport: KongTransport, settings: Settings)`; `async def stream(request) -> AsyncIterator[GatewayEvent]`:
      1. role not in `_MODEL_SETTING` or `request.model` differs from that setting: `raise ValueError` before any HTTP.
      2. `body = build_body(...)`; `retries = 1` for answer/degrade, else 0; `emitted = False`.
      3. loop: `try: async with transport.stream(role, body) as response:` if 200, yield every event of `_events(response, request.passages)` (set `emitted`), `return`; else `delay = _retry_delay(response)`.
         `except httpx.RequestError as exc:` if `emitted: return` (an error while closing must never replay an answer); `delay = RETRY_BACKOFF_S`.
         If `delay is None or not retries`: log one warning `llm_call_failed` with role and status or exception CLASS NAME only (`str(exc)` can hold the key), yield `ErrorEvent(code="UNAVAILABLE")`, return. Else `retries -= 1`, `await asyncio.sleep(delay)`. `CancelledError` is not caught.
    - `_retry_delay(response) -> float | None`: 429: `float(retry-after)` if 0..1.5, else None (missing or not a number: None); >= 500: 0.3; anything else: None.
    - `_events(response, passages)`: holds `finish`, `usage`, `seen_token`, `done`, `broken`. For each payload of `iter_sse_data(response.aiter_bytes())`: after `[DONE]` skip (read to the end so the connection is reused). `chunk = read_chunk(payload)`; keep `chunk.usage`; only while `finish is None`: non-empty `refusal` -> `seen_token`, yield `parser.refuse()`; non-empty `content` -> `seen_token`, yield `parser.feed(content)` before reading on; then store `finish_reason`.
      `except httpx.RequestError:` if `not seen_token and not done: raise` (retry path); `broken = not done`. `except ValueError:` `broken = not done`.
      Terminal, in this order: usage event if a usage chunk came; `broken or finish is None` -> UPSTREAM_INTERRUPTED; `parser.failed or finish not in ("stop","length")` -> MALFORMED_OUTPUT; `parser.refused` -> done(refusal); `finish == "length"` -> done(length); `parser.complete` -> done(stop); else MALFORMED_OUTPUT.

### Dependencies and wiring
23. `B/pyproject.toml`: delete `anthropic = ">=0.40.0"` (:15); marker text `(OpenAI)` (:83). Then `poetry lock` with Poetry 2.1.2 in `backend` and then in the root (never `--regenerate`): `B/poetry.lock`, `poetry.lock`. The root lock also GAINS boto3, botocore, jmespath, python-dateutil, s3transfer, tzdata, valkey (old drift; expected).
24. `B/tests/docker/check_image.sh`: :27-28 drop `$(lock_version anthropic)`, the import and its version print; :128 `-e KONG_LLM_API_KEY=check-kong-key`.
25. `.env.example`: delete the five lines `LLM_MODEL_*` and `LLM_FALLBACK_ENABLED` (:72-76); after `OFFLINE_MODEL` add a comment ("the api's side of Kong; compose fixes the URL to http://kong:8000/llm") and `KONG_LLM_BASE_URL=http://localhost:8100/llm`, `LLM_REASONING_EFFORT=none`, `OFFLINE_REASONING_EFFORT=low`, `ANSWER_MAX_COMPLETION_TOKENS=1200`. (12, 13)
26. `docker-compose.yml` `x-backend-env`: fixed block add `KONG_LLM_BASE_URL: http://kong:8000/llm`; required block add `KONG_LLM_API_KEY: ${KONG_LLM_API_KEY:?set KONG_LLM_API_KEY in .env}`; replace `LLM_MODEL_ANSWER:`, `LLM_MODEL_AUX:` with pass-through `ANSWER_MODEL:`, `DEGRADE_MODEL:`, `AUX_MODEL:`, `OFFLINE_MODEL:`, `LLM_REASONING_EFFORT:`, `OFFLINE_REASONING_EFFORT:`, `ANSWER_MAX_COMPLETION_TOKENS:`; delete `LLM_MODEL_JUDGE:`, `LLM_MODEL_FALLBACK:`, `LLM_FALLBACK_ENABLED:`. Never `OPENAI_API_KEY`.
27. `.github/workflows/ci-backend.yml`: at :37-38, :96-97, :197-198 replace each `ANTHROPIC_*` pair with `KONG_LLM_API_KEY: ci-unused-kong-key`.

### Docs
28. `README.md:26`: `| LLM access | OpenAI models through Kong `/llm/*`; the api side is `backend/src/llm_gateway/` |`.
29. `CLAUDE.md:27`: `| Model calls | OpenAI via Kong `/llm/*`, own `httpx` adapter (`backend/src/llm_gateway/`), no vendor SDK | n/a |`; :28: `| LLM Gateway | Kong OSS, DB-less (`kong/`) | 3.9.5 |`; :123: `2. Check `kong/`, `docs/spikes/S-K1.md` and `docs/spikes/S-L1.md` for model, base URL and streaming behaviour`.
30. `docs/ci.md:119`: `add `ANSWER_MODEL: gpt-not-a-model` to the `backend-static` job `env``; :138: `... and 1 with a retired model id; ...`.
31. `docs/repo-layout.md`: row `| `backend/src/llm_gateway/` | Model-call types, the adapter through Kong, the answer parser and the static policy prompt (E2-T6). |`.
32. `scripts/check_no_litellm.sh:3` comment: `(ADR-005, ADR-054: the backend calls models only through Kong /llm/*)`.

## Land in one commit
- **Settings swap** (each file alone breaks a guard): edits 6-15, 23-27 (config, lifecycle, conftest and settings tests, `KONG_ONLY_KEYS`, locks, `check_image.sh`, `.env.example`, compose, CI).
- **Integration test with its count**: edit 4 with the `ADDED_INTEGRATION` line of edit 5; it needs edits 16-22 in the same or an earlier commit.

## Also touched
`.env.integration`: no change (has `KONG_LLM_API_KEY`). `ci-compose.yml`, `ci-kong.yml`, `ci-security.yml`, `kong/`, `B/Dockerfile`, `.dockerignore`, `B/src/main.py`: no change (the image already ships `src/**/*.md`; E2-T11 builds the gateway). Opaque model ids in `test_tracing.py`, `test_answer_cache*.py`, `test_http_replay.py`: leave.

## Commands to prove it
`run() { python3 /Users/keshav/Projects/sage/factory/sde/scripts/worktree.py run E2-T6 "$@"; }` (exit 3 = run the same command again).

1. First, the venv is empty: `run -- sh -c 'cd backend && poetry install --with dev'`
2. Locks, after edit 23:
   `run -- sh -c 'python3.12 -m venv "$TMPDIR/p212" && "$TMPDIR/p212/bin/pip" install -q poetry==2.1.2 && (cd backend && "$TMPDIR/p212/bin/poetry" lock && "$TMPDIR/p212/bin/poetry" check --lock) && "$TMPDIR/p212/bin/poetry" lock && "$TMPDIR/p212/bin/poetry" check --lock'`
   then `run -- sh -c 'cd backend && poetry install --with dev --sync'` (the venv must no longer hold the removed SDK).
3. `run -- sh -c 'cd backend && poetry run pytest tests/llm_gateway tests/test_import_boundary.py tests/test_settings.py tests/test_service_gate.py tests/test_model_lifecycle.py tests/test_probes.py tests/test_entrypoint.py tests/test_lifespan.py tests/test_no_hardcoded_models.py tests/unit/test_import_rules.py tests/integration/test_llm_gateway_stub_kong.py -q'`
4. `run -- sh -c 'cd backend && poetry run pytest tests/llm_gateway --cov=src.llm_gateway --cov-report=term-missing -q'` (changed lines need 90%).
5. `run -- sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'`
6. `run -- sh -c 'set -a; . ./.env.integration; set +a; cd backend && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'`
7. `run -- make test-unit`
8. `run --slot integration -- make test-integration`
9. `run -- sh -c 'python3 -m unittest discover -s tests/ci && python3 -m unittest discover -s tests/kong && bash scripts/check_no_litellm.sh && bash -n backend/tests/docker/check_image.sh'`
10. `run --slot compose -- tests/compose/check_compose.sh`
11. Must print nothing: `run -- git grep -niE 'anthropic|claude-' -- backend/src backend/pyproject.toml backend/poetry.lock poetry.lock .github docker-compose.yml .env.example .env.integration` (run after `git add` of the new files; exit 1 = no match).
12. The `check_image.sh` blocks by hand (the script itself is red on master at its pytest step, before `migrate_env`; E2-T10 follow-up):

```
run -- bash -c 'set -euo pipefail
docker build --target runtime -t fa-e2t6-runtime backend
docker run --rm --entrypoint "" fa-e2t6-runtime python -c "import fastapi,langfuse,importlib.metadata as m; print(m.version(\"fastapi\"), m.version(\"langfuse\")); from src.llm_gateway.gateway import load_static_policy as p; print(len(p()))"
trap "docker stop fa-e2t6-pg >/dev/null 2>&1 || true" EXIT
docker run -d --rm --name fa-e2t6-pg -e POSTGRES_PASSWORD=check-pass -p 127.0.0.1::5432 pgvector/pgvector:0.8.5-pg17 >/dev/null
for _ in $(seq 1 60); do docker exec fa-e2t6-pg psql -h 127.0.0.1 -U postgres -Atc "SELECT 1" >/dev/null 2>&1 && break; sleep 1; done
docker exec fa-e2t6-pg psql -U postgres -c "CREATE DATABASE finadvisor_check"
port=$(docker port fa-e2t6-pg 5432/tcp | head -n 1 | sed "s/.*://")
for _ in 1 2; do docker run --rm --add-host host.docker.internal:host-gateway -e DB_HOST=host.docker.internal -e DB_PORT=$port -e DB_NAME=finadvisor_check -e DB_USER=postgres -e DB_PASSWORD=check-pass -e DB_POOL_SIZE=5 -e DB_STATEMENT_TIMEOUT_MS=30000 -e KONG_LLM_API_KEY=check-kong-key -e FA_OWNER_PASSWORD=check-owner-pass -e FA_APP_PASSWORD=check-app-pass -e FA_WORKER_PASSWORD=check-worker-pass -e FA_EVAL_PASSWORD=check-eval-pass fa-e2t6-runtime jobs migrate; done
docker exec fa-e2t6-pg psql -U postgres -d finadvisor_check -Atc "SELECT version_num FROM alembic_version"'
```
Expect the last line `0006`.

## Out of scope
Ledger and cost (E2-T7); budget top-up before a retry (E2-T11); workflow, SSE, verifiers (E2-T11, E6); breaker, degrade, concurrency (E2-T12); `X-FA-*` and `traceparent` (E2-T15); embed and rerank clients (E2-T8, E2-T9); building the gateway in `main.py`; live OpenAI run (E9-T1).

## Decisions
All ASSUMPTION unless a source is named. 1-14 are research.md's, kept as decided.
1. The caller fills `model`; a mismatch or role `embeddings` raises before HTTP (D11 asks for the test).
2. Local 413 above 1 MiB in the transport; real transport errors keep their one retry. A 413 lost on the wire from another hop for a smaller body would cost one extra, refused call.
3. Stream timeouts stay httpx defaults (ticket). Risk: a 5 s gap before the first token resends a maybe paid call; review at E9.
4. `build_http_client()` with `trust_env=False`.
5. `KongPost` Protocol now (E2-T3 entry in `decision.md`).
6. Disclaimer includes "not an authorised firm" (arch 8.7 over the ticket).
7. Model `delta.refusal`: `refusal POLICY`; after released text `MALFORMED_OUTPUT`; `content_filter`, `tool_calls`, unknown finish reason: `MALFORMED_OUTPUT`.
8. Broken transport data: `UPSTREAM_INTERRUPTED`, no retry; wins over a schema break, which wins over `length`.
9. No usage chunk, no `usage` event: `usage` can be absent from the frozen event order.
10. Content after `sufficient=false` or after a stored `finish_reason` is not parsed; `sufficient=true` with no sentence is `done(stop)`.
11. 65,536 chars, 1 MiB per line, 300 ms, 1.5 s are module constants.
12. Root lock: accept the seven added packages.
13. Passage layout as in edit 19.
14. Effort settings are `str` with a not-blank check.

From research-check "Missing" (accepted): the caller fills `request.max_completion_tokens` from `ANSWER_MAX_COMPLETION_TOKENS` (T11); usage keys as in edit 19, missing = 0; `T/__init__.py`; read to the end after `[DONE]`; `DecodingError` is retried like a transport error and 3xx is not; a wrong header starting with `{` plus `length` gives `done(length)`.

Planner's own:
- `refusal.reason` and `error.code` are `str`: the ticket gives no closed set and the interface freezes.
- A transport or decoding error after `[DONE]` is ignored.
- `response_schema` is sent as given; the parser reads only the `cited_answer` shape.
- One warning log on `UNAVAILABLE`, class name or status only.

Unverified: real OpenAI acceptance of the body, chunk order and refusal field (stubs only); `trivy fs` on the new root lock.
