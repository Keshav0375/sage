# E2-T15 plan

Paths: `W` = `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T15` (code paths are relative to it),
`R` = `/Users/keshav/Projects/sage/.epic/finadvisor/E2-llm-gateway/E2-T15/research`.
Line numbers are from commit `0024905`. E2-T9 may merge first, so anchor on the quoted text or symbol, not the number.
The plugin and the gateway headers ship in one PR.

## Criteria

| # | Criterion (ticket lines 62-75, D17) | Test `file::name` | Kind |
|---|---|---|---|
| 1 | one generation per call with all fields | `tests/kong/check_langfuse_tracer.sh::generation_fields` (plus `::cost_unknown` for unknown counts) | integration |
| 2 | no `X-FA-*` upstream, client bytes equal | `tests/kong/check_langfuse_tracer.sh::headers_stripped` | integration |
| 3 | no prompt or reply text in OTLP or Kong log | `tests/kong/check_langfuse_tracer.sh::no_text_exported` | integration |
| 4 | Langfuse 500, hang, unreachable adds no wait | `tests/kong/check_langfuse_tracer.sh::langfuse_failure` | integration |
| 5 | `LANGFUSE_HOST` checked when enabled | `backend/tests/test_settings.py::test_langfuse_host_checked_when_enabled` | unit |
| 6 | headers on `stream` and `post_json`; no generation spans in the api | `backend/tests/llm_gateway/test_trace_headers.py::test_headers_sent`; `git grep -nE "as_type=.generation" -- backend/src` prints nothing | unit |
| 7 | bad host: healthy, one line, no export | `tests/kong/check_langfuse_tracer.sh::bad_host`; `tests/kong/test_render.py::test_bad_langfuse_host_turns_export_off`, `::test_good_langfuse_host`, `::test_blank_langfuse_key_turns_export_off` | integration + unit |
| 8 | sample flag followed | `tests/kong/check_langfuse_tracer.sh::sample_flag` | integration |
| 9 | gateway sends the sample flag | `backend/tests/llm_gateway/test_trace_headers.py::test_sample_flag` | unit |
| 10 | compose healthy with the plugin | `tests/compose/check_compose.sh::kong_healthy_with_plugin` | integration |
| 11 | `kong config parse` with the tracer | `tests/kong/check_kong.sh::config_parse`; `tests/kong/test_render.py::test_compose_langfuse_env` | integration + unit |
| 12 | tenant hash; tracing test still passes | `backend/tests/llm_gateway/test_trace_headers.py::test_tenant_hash`; `backend/tests/test_tracing.py::test_turn_completes_without_a_tracer` (exists, unchanged) | unit |
| 13 | tracer on every route with prices | `tests/kong/test_render.py::test_tracer_on_every_route` (4 plugins on chat routes, 5 on embeddings) | unit |
| 14 | CI runs the script and the gate needs it | `tests/ci/test_workflow_rules.py::test_kong_gate_runs_tracer_check`, `::test_gate_needs_all_jobs` (exists) | unit |
| D17 | refuse `KONG_LOG_LEVEL_FILE` and every `KONG_*ERROR_LOG[_FILE]` | `tests/kong/test_render.py::test_debug_log_variables_refused` (one subTest per name) | unit |
| - | unsafe header values left out | `backend/tests/llm_gateway/test_trace_headers.py::test_unsafe_header_values_dropped` | unit |

## Edits (in order)

### A. Test-writer files (written first; red until part B)

A1. `backend/tests/llm_gateway/test_trace_headers.py` (new). Capture requests with `httpx.MockTransport`. Reuse from
`backend/tests/llm_gateway/support.py`: `sse_reply`, `build_settings`, `make_request`, `FakeLedger`, `drain`, `gateway_over`, `collect`.
Call `structlog.contextvars.clear_contextvars()` around each test.
- `test_headers_sent`: through `gateway_over(...)` + `make_request` for `answer` and `degrade`: `X-FA-Request-Id` = `req-1`,
  `X-FA-Tenant-Hash`, `X-FA-Prompt-Version` = `static_policy_v1`, `X-FA-Trace-Sample` = `1`. `aux` stream and
  `post_json("embeddings", ..., prompt_version="p")`: no `X-FA-Prompt-Version`. Ids bound in the context only are sent.
  `post_json` with nothing bound sends `X-FA-Trace-Sample` as the only `X-FA-*` header and no `traceparent`.
  A bound `traceparent` is sent on both methods.
- `test_sample_flag`: context `trace_sample=False` gives `0`; `True`, `0`, `"false"` and unbound give `1`; on `stream` and `post_json`.
- `test_tenant_hash`: header == `src.observability.tracing.user_hash(str(TENANT))`, with a `UUID` keyword and with a context string.
- `test_unsafe_header_values_dropped`: request id `"a\nb"`, `"é"`, `"x"*129`, `"a "`, `"a b"`, and a bad `traceparent`:
  the header is absent and the call returns. Assert absence, not a raise (`MockTransport` skips h11).

A2. `backend/tests/llm_gateway/test_transport_ledger.py`: add three tests (E2-T7 follow-ups, research Decision 13).
- `test_null_max_completion_tokens_is_estimated`: `post_json("aux", {**AUX_BODY, "max_completion_tokens": None}, 5)`, reply without
  `usage`: one estimated row with `tokens_out == settings.answer_max_completion_tokens`. (Red until B2.)
- `test_ids_are_read_at_stream_open`: rebind `request_id` inside `async with transport.stream(...)`; the row keeps the first one.
- `test_usage_on_a_chunk_with_choices_is_estimated`: a stream whose `usage` chunk has non-empty `choices` gives an estimated row.

A3. `backend/tests/test_settings.py`:
- In `TestLangfuse::test_enabled_with_keys_ok` change `http://langfuse.test.invalid` to `https://langfuse.test.invalid`.
- Add module-level `test_langfuse_host_checked_when_enabled` between the end of `TestLangfuse` and `class TestModels`
  (nowhere else: E2-T9 edits other parts of this file). With both demo keys set: enabled + `http://langfuse.example.com` and
  `https://u:s3cret-pw@host` raise, message holds `LANGFUSE_HOST` and neither the URL nor `s3cret-pw`; enabled + empty host
  raises naming `LANGFUSE_HOST`; enabled + `http://localhost:3000` boots; disabled + `REPLACE_ME` boots.
- `KONG_ONLY_KEYS` does not change.

A4. `tests/kong/test_render.py`: copy `R/probe/config/test_render.py` over it (checked: purely additive to today's file).
One fix: in `test_bad_langfuse_host_turns_export_off` change `if value and value.strip() and value != "REPLACE_ME":` to
`if value and value.strip():`, because the off line must not hold `REPLACE_ME`.

A5. `tests/kong/stub_openai.py`: opt-in only, no change without the headers.
- Module level `http.client._MAXHEADERS = 1000` (import `http.client`).
- `X-Stub-Reply: <a>,<b>`: stream deltas 1 and 2 carry `a` and `b`; non-stream content is `a+b`; with `"fail": true` the 500 message is `a+b`.
- `X-Stub-Cached: <n>`: `usage.prompt_tokens_details.cached_tokens = n` on stream and non-stream chat.

A6. `tests/kong/stub_langfuse.py` (new, stdlib; `R/tests-ci.md` section 2). `ThreadingHTTPServer` on 8090 (export) and 8091 (control),
daemon threads. 8090 counts every accepted connection (override `get_request`) and, before answering, records `path`,
`authorization`, `content-type`, `x-langfuse-ingestion-version`, `content-encoding`, `body_b64`. Modes: `ok` (200 `{}`), `500`,
`401` (not listed in section 2, needed), `hang` (sleep 30, then 200). 8091: `GET /__requests` ->
`{"connections": n, "requests": [...]}`; `DELETE /__requests` resets both; `PUT /__mode/<mode>`.

A7. `tests/kong/docker-compose.langfuse.yml` (new), used as a third `-f` after `docker-compose.stub.yml`:
- service `langfuse-stub`: the same pinned python image as `openai-stub`, `command: ["python", "-u", "/tests/stub_langfuse.py"]`,
  `volumes: ["./tests/kong:/tests:ro"]`.
- `kong.environment`: `OPENAI_UPSTREAM_URL: ${STUB_UPSTREAM_URL-http://openai-stub:8080}` (single dash: empty stays empty),
  `KONG_LOG_LEVEL: info`, `KONG_NGINX_WORKER_PROCESSES: "1"`; `kong.extra_hosts: ["api.openai.com:127.0.0.1"]`.
- Put no `KONG_NGINX_` line in `docker-compose.stub.yml` (`test_render.py::test_body_size` forbids it).

A8. `tests/kong/langfuse_cases.py` (new) and `tests/kong/check_langfuse_tracer.sh` (new). Frame: `R/tests-ci.md` section 3.
Where it differs, this plan wins (mode order, `401`, `cost_unknown`, compose file, `0 <= ttfc`).
- Script: copy `fail`, `compose`, `cleanup`, `kong_log`, `no_keys` from `tests/kong/check_kong.sh`; `no_keys` also greps
  `demo-langfuse-secret` and `base64("demo-langfuse-public:demo-langfuse-secret")` (compute it, no literal). Project
  `${COMPOSE_PROJECT_NAME:-fa-langfuse-check}`, `KONG_LLM_HOST_PORT` default 28110, `--env-file .env.integration`, never start `api`,
  no `down -v`. Export demo keys only; unset the same caller variables as `check_kong.sh` plus `LANGFUSE_*` and `STUB_UPSTREAM_URL`.
  Cases run by `compose exec -T openai-stub python /tests/langfuse_cases.py <case>`; import `post`, `check`, `stub`, `case_ready`
  logic from `http_cases`. Save and check the kong log before each recreate. Each case prints once
  `ok: check_langfuse_tracer.sh::<name>` and fails with that name.
- Stacks (7 Kong starts; `up -d --build --wait kong openai-stub langfuse-stub`, later `--force-recreate` kong, then ready check).
  D = `LANGFUSE_PUBLIC_KEY=demo-langfuse-public LANGFUSE_SECRET_KEY=demo-langfuse-secret`.

| Stack | `LANGFUSE_HOST` | Keys | Cases, in order |
|---|---|---|---|
| A (offline route on) | `http://langfuse-stub:8090` | D | generation_fields, cost_unknown, headers_stripped (1), sample_flag, no_text_exported, langfuse_failure (last) |
| B | `http://langfuse-stub:9` | D | langfuse_failure (closed port) |
| C (offline route on) | `http://langfuse-stub:8090` | both empty | headers_stripped (2) |
| E1 | empty | D | bad_host |
| E2 | `REPLACE_ME` | D | bad_host |
| E3 | `https://u:zqsecretpw@langfuse-stub:8090` | D | bad_host |
| E4 | `http://langfuse-stub:8090`, `STUB_UPSTREAM_URL=` | D | bad_host |

- Matching: every call sends its own `X-FA-Request-Id`; match spans by attribute `langfuse.observation.metadata.request_id`.
  "Exactly one": poll (15 s) until seen, wait 3 s, count == 1. "None": send a sentinel call on the same route after it, wait for
  the sentinel's span, then count the earlier id == 0. Attribute names and payload: `R/otlp.md` "Answer".
- `generation_fields`: (a) streamed `answer`, `stream_options.include_usage`, model `gpt-6.1-terra`, all `X-FA-*`,
  `traceparent: 00-<32hex>-<16hex>-01`, `X-Stub-Cached: 1000`: one span `llm.answer`; type `generation`; sent trace id and parent
  span id; model, route; `usage_details == {"input":6351,"input_cached_tokens":1000,"output":2467}`; `cost_details.total`
  `isclose 0.018736`; metadata `http_status` `"200"`, `prompt_version`, `request_id`, `tenant_hash`; with start/end nanos and
  `completion_start_time` (ISO 8601): `0 <= ttfc` and `latency - ttfc >= 1.0 s`; path `/api/public/otel/v1/traces`, Basic header,
  `x-langfuse-ingestion-version: 4`; none of `langfuse.trace.*`, `user.id`, `session.id`, `langfuse.observation.input/output`, `gen_ai.*`.
  (b) `embeddings` (model `text-embedding-3-small`), no `traceparent`: one more; 32-hex `traceId`, no `parentSpanId`;
  `usage_details == {"input":7351}`; `cost_details.total` `isclose 0.00014702` (the stub replies gzip here).
  (c) `answer` with `"fail": true`: level `ERROR`, `status_message` `HTTP 500`, span `status.code` 2, no usage or cost attribute.
- `cost_unknown`: `answer` with `X-Stub-Cached: 9000` (above the 7351 prompt tokens): the span has
  `usage_details == {"input":7351,"output":2467}` (no `input_cached_tokens`) and no `cost_details` attribute.
- `headers_stripped`: A and C, all five routes. Send 150 `X-Filler-<n>` headers first, then the four `X-FA-*` and `X_FA_Under`.
  Stub got exactly one request and no header starting `x-fa-` or `x_fa_`. Client bytes equal: non-stream chat against a direct
  call to `127.0.0.1:8080` with the same body; stream `data:` payloads against the record's `sent`; embeddings compare decoded.
  On C also Langfuse stub `connections == 0`.
- `sample_flag`: `answer` with `X-FA-Trace-Sample` `0`, `1`, absent, then the sentinel: 0, 1, 1 spans; the OpenAI stub saw the
  header in none. Also a chunked chat body over 1 MiB with a valid key (413) gives no span.
- `no_text_exported`: split markers per source (system, user, reply, embeddings input, error). Calls: streamed chat and non-stream
  chat with `X-Stub-Reply`, embeddings with the marker as `input`, `"fail": true` with `X-Stub-Reply`. Client did receive reply and
  error markers; all 4 spans arrived; no marker half in any raw OTLP body, any parsed string, or `compose logs --no-color kong`;
  that log holds an `[info]` line.
- `langfuse_failure`: 4 non-stream `answer` + 1 `embeddings` per mode, timed with `time.monotonic()` inside the stub container
  around `post()`. Mode order `ok`, `401`, `hang`, `500` (A), then closed port (B). `DELETE` the Langfuse records at every mode
  change. Every call < 1.0 s with the status and body of `ok` (embeddings decoded). `401`: each request id of the mode is in
  exactly one POST and the kong log has a `langfuse_drop` line. `hang` and `500`: a POST arrived (poll 15 s), whatever ids it holds.
  Why the order: `R/probe/check/stub/row.py` and research.md "Tests".
- `bad_host`: `up --wait` succeeds; `grep -c LANGFUSE_HOST` on the kong log == 1; the value is not in it (E2 `REPLACE_ME`,
  E3 `zqsecretpw` and `langfuse-stub:8090`, E4 `http://langfuse-stub`); `DELETE` stub records, one `answer` call, wait 3 s,
  `connections == 0`. E1-E3: status 200 and no `x-fa-*` at the OpenAI stub. E4: status 502 (`extra_hosts` keeps it offline).

A9. `tests/kong/check_kong.sh`: add `LANGFUSE_HOST LANGFUSE_PUBLIC_KEY LANGFUSE_SECRET_KEY` to the `unset` list; in `check_config`
add to the parse `docker run` `-e LANGFUSE_HOST=https://langfuse.example -e LANGFUSE_PUBLIC_KEY=demo-lf-public
-e LANGFUSE_SECRET_KEY=demo-lf-secret`; after the offline loop `echo "ok: check_kong.sh::config_parse"`.

A10. `tests/compose/check_compose.sh`: after the line `echo "ok: postgres, kafka, valkey, kong, api healthy; ..."` add
`echo "ok: check_compose.sh::kong_healthy_with_plugin"`.

A11. `tests/ci/test_workflow_rules.py`: add `test_kong_gate_runs_tracer_check` (code in `R/tests-ci.md` section 4).
`tests/ci/test_ci_workflow.py`: `JOBS` gets `"kong-plugin"` beside `"kong-config", "kong-integration"`.

### B. Editor files

B1. `backend/src/config.py` (criterion 5): add `ValidationInfo` to the `from pydantic import ...` line; insert after the `_url_safe`
method and before the `@field_validator("kong_llm_base_url", ...)` decorator. Do not touch the `_url_safe` decorator (E2-T9 edits it).
```python
@field_validator("langfuse_host", mode="after")
@classmethod
def _langfuse_host_safe(cls, value: str | None, info: ValidationInfo) -> str | None:
    # A disabled install may hold the placeholder of .env.example.
    if not value or not info.data.get("langfuse_enabled"):
        return value
    return _http_url(value, LOCAL_HTTP_HOSTS.__contains__, "localhost")
```

B2. `backend/src/llm_gateway/transport.py` (6, 9, 12): `import re`, `from src.observability.tracing import user_hash`. Add
`_HEADER_VALUE = re.compile(r"[A-Za-z0-9._:-]{1,128}")` (comment: same set as the plugin; 128 is an ASSUMPTION) and
`_trace_headers(role: Role, ids: dict[str, Any], prompt_version: str | None) -> dict[str, str]`, body exactly as in
`R/backend.md` "For the plan / transport.py" (never raises; `X-FA-Trace-Sample` is `0` only for `trace_sample is False`;
prompt version only for `answer`/`degrade`; values that fail `fullmatch` are left out; the except logs the class name only).
- `stream` and `post_json`: add keyword `prompt_version: str | None = None`; pass `headers=_trace_headers(role, ids, prompt_version)`.
- `_send`: add `headers: dict[str, str]`; send `headers={**headers, "apikey": ...}`.
- In `_append`: `tokens_out = int(body.get("max_completion_tokens") or default_out)`.

B3. `backend/src/llm_gateway/gateway.py`: in the `self._transport.stream(...)` call, after `turn_id=request.turn_id,` add
`prompt_version=request.prompt_version,`. Other callers need no change: `retrieval/embeddings.py` (`post_json`), the `KongPost`
Protocol in `types.py`, E2-T9's `post_json("aux", ...)`.

B4. `kong/plugins/langfuse-tracer/schema.lua` (new): copy `R/probe/check/kong/plugins/langfuse-tracer/schema.lua` unchanged.

B5. `kong/plugins/langfuse-tracer/handler.lua` (new): start from `R/probe/check/kong/plugins/langfuse-tracer/handler.lua`
(drop its probe header comment). It already has: priority 760, header stripping via `ngx.req.get_headers(0)`, the 4 KiB tail and
8 MiB gzip buffer, ids made in `log`, the 413 guard, the queue, `queue_full` count, final 4xx. It still lacks:

1. Empty is absent: export only if `langfuse_host`, `public_key`, `secret_key` are each non-nil and not `""`.
2. Unknown cached and cost (replace the usage and cost block):
```lua
if cached and prompt and cached > prompt then cached = nil end
if prompt then
  local c = cached or 0
  attr(a, "langfuse.observation.usage_details", cjson.encode({ input = prompt - c, input_cached_tokens = cached, output = completion }))
  -- A cost is sent only when no unknown count could change it.
  if (cached or conf.price_cached_in == conf.price_in) and (completion or conf.price_out == 0) then
    local cost = { input = (prompt - c) * conf.price_in / 1e6,
      input_cached_tokens = cached and c * conf.price_cached_in / 1e6,
      output = completion and completion * conf.price_out / 1e6 }
    cost.total = cost.input + (cost.input_cached_tokens or 0) + (cost.output or 0)
    attr(a, "langfuse.observation.cost_details", cjson.encode(cost))
  end
end
```
3. `langfuse.observation.completion_start_time` whenever `ctx.first_chunk_s` is set (all routes):
   `ms = math.floor((ngx.req.start_time() + ctx.first_chunk_s) * 1000 + 0.5)`, value
   `os.date("!%Y-%m-%dT%H:%M:%S", math.floor(ms / 1000)) .. string.format(".%03dZ", ms % 1000)`.
4. Status >= 400: `langfuse.observation.level` `ERROR`, `langfuse.observation.status_message` `"HTTP " .. status`, span
   `status = { code = 2 }`; otherwise all three absent.
5. `body_filter` never raises: move its work after `ctx.call`/`ctx.overflow` into a local function, call it with `pcall`,
   passing `ngx.arg[1]`; on failure `ctx.overflow, ctx.buf = true, nil` and `kong.log.err("langfuse_tracer body_filter failed")`.
6. `log` never raises: wrap its body in `pcall`; on failure `kong.log.err("langfuse_drop reason=internal count=1")`.
7. `post`, when `not res`: `return false, "export failed: no response"`. Do not use `err` at all (it can name the host or echo
   the peer's line).
8. Enqueue failure: `kong.log.err("langfuse_drop reason=enqueue_failed count=1")`, without `err`.

**Safety list for handler.lua**

| Phase | Errors | Rule |
|---|---|---|
| `access` | not caught, on purpose | only header strip, pattern checks and `traceparent`; strip first. Fail closed: a 500 is better than `X-FA-*` reaching OpenAI. No random bytes, JSON or network here |
| `body_filter` | `pcall`, fixed line | a raise here gives the client no reply; never assign `ngx.arg`; no yield |
| `log` | `pcall`, fixed line | covers gzip inflate, JSON decode, `get_rand_bytes`, encode, enqueue |
| queue handler (timer) | `pcall` around `post` | never throws; returns only `true` or `false` plus `export failed: status N` / `no response` / `internal error` (Kong's `queue.lua` prints that string) |

- Never in any log call: `entry`/`entries`, `conf` or any `conf` key or host, `Authorization`, `res` body or headers, `err` from
  `resty.http` or the queue, a `pcall` message, `ctx.buf`, a chunk, `usage`, any header value (`X-FA-*`, `traceparent`).
- Never in a queue entry: request or response bytes or text, the `usage` object (only the three numbers), `apikey` or
  `Authorization`, any key, a raw tenant id, a query string, a header value that is not `^[%w._:-]+$` of at most 128 characters.
- Allowed lines: `langfuse_drop reason=status_<code>|queue_full|enqueue_failed|internal count=<n>`, `langfuse_tracer body_filter failed`.

B6. `kong/Dockerfile`: after the `kong.yml.tmpl` `COPY` add the one line
`COPY --chmod=0755 plugins/langfuse-tracer /usr/local/share/lua/5.1/kong/plugins/langfuse-tracer` (0644 stops Kong starting);
`KONG_PLUGINS=bundled,langfuse-tracer`. No new `RUN`; `USER kong` unchanged.

B7. `kong/kong.yml.tmpl` (11, 13): a comma after the last plugin of each of the five routes, then that route's `langfuse-tracer`
line from `R/kong-config.md` section 6 (offline one stays inside `# offline-begin/end`). Do not set `Accept-Encoding` anywhere new.

B8. `kong/entrypoint.sh` (7, D17), from `R/kong-config.md`:
- Replace the three `embed` lines with `check_model` for the five `*_MODEL` values (section 6).
- After the `OPENAI_UPSTREAM_URL` block: `unfilled()` and the Langfuse block (section 4), with these two messages instead of its own:
  `entrypoint.sh: LANGFUSE_HOST is missing, a placeholder or not an https URL of a host and port only; Langfuse export is off`
  `entrypoint.sh: LANGFUSE_PUBLIC_KEY or LANGFUSE_SECRET_KEY is blank or a placeholder; Langfuse export is off`
- After the `KONG_LOG_LEVEL` `case`: the `awk` refusal block (section 5).
- In the first `set --`: `-e "s|__LANGFUSE__|$lf|g"` and the four chat `__*_MODEL__` items. Keys stay last.

B9. `docker-compose.yml`: in `kong.environment` only, after `EMBED_MODEL: ${EMBED_MODEL:-text-embedding-3-small}`:
`LANGFUSE_HOST: ${LANGFUSE_HOST:-}`, `LANGFUSE_PUBLIC_KEY: ${LANGFUSE_PUBLIC_KEY:-}`, `LANGFUSE_SECRET_KEY: ${LANGFUSE_SECRET_KEY:-}`.
Do not touch `x-backend-env` (E2-T9).

B10. `.env.example`: change only the comment above `LANGFUSE_ENABLED` (no key added):
`# Langfuse (host and both keys are required only when LANGFUSE_ENABLED=true; the host is then https,`
`# or http on localhost). kong reads the same three: a missing or placeholder value, or a host that is`
`# not https, only turns its export off.`

B11. `.github/workflows/ci-kong.yml` (14): add job `kong-plugin` before `kong-gate` (YAML in `R/tests-ci.md` section 4) and set
`kong-gate` `needs: [changes, kong-config, kong-integration, kong-plugin]`.

B12. `docs/ci.md` and `docs/repo-layout.md`: the lines in `R/tests-ci.md` section 6 ("two jobs" -> "three jobs", new `kong-plugin`
row, `tests/kong/` row, and name `kong/plugins/langfuse-tracer/` in the `kong/` row).

## Also touched

Files that must change together:
- Headers: `transport.py`, `gateway.py`, `handler.lua`, `test_trace_headers.py` (same header names and value pattern on both sides).
- Plugin on: `Dockerfile` (COPY and `KONG_PLUGINS`), `plugins/langfuse-tracer/{handler,schema}.lua`, `kong.yml.tmpl`,
  `entrypoint.sh`, `test_render.py`, `docker-compose.yml`, `check_kong.sh`.
- CI: `ci-kong.yml`, `test_workflow_rules.py`, `test_ci_workflow.py` (`JOBS`), `docs/ci.md`, `check_langfuse_tracer.sh`,
  `langfuse_cases.py`, `stub_langfuse.py`, `stub_openai.py`, `docker-compose.langfuse.yml`, `docs/repo-layout.md`.
- Host rule: `config.py`, `test_settings.py`, `.env.example`.

Small edit places that keep clear of E2-T9: `config.py` (import line, new method between `_url_safe` and `_kong_url_safe`),
`test_settings.py` (the one host line, the new test between `TestLangfuse` and `TestModels`), `docker-compose.yml` (`kong` service
only), `.env.example` (the Langfuse comment only).

Not changed: `types.py`, `embeddings.py`, `_ids`, `_url_safe`, existing test doubles, `KONG_ONLY_KEYS`, `test_service_gate.py`
counts, `branch_rules.py`, `ci_gate.py`, `.env.integration`, `docker-compose.stub.yml`, `http_cases.py`.
Follow-ups are already filed (`E2-llm-gateway/follow-ups/E2-T15-export-stop.md`, `E2-T15-kong-env-debug-injection.md`).

## Commands to prove it

Each from `/Users/keshav/Projects/sage`, prefixed `python3 factory/sde/scripts/worktree.py run E2-T15 [--slot ...] --`
(exit 3 = PENDING, run the same command again). In order:

1. `sh -c 'cd backend && poetry install --with dev'`
2. `python3 -m unittest discover -s tests/kong -p "test_*.py"`
3. `python3 -m unittest discover -s tests/ci -p "test_*.py"`
4. `sh -c 'cd backend && poetry run pytest tests/llm_gateway/test_trace_headers.py tests/llm_gateway/test_transport_ledger.py tests/test_settings.py tests/test_tracing.py tests/unit/test_import_rules.py -q'`
5. `sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'`
6. `make test-unit`
7. `sh -c 'set -a; . ./.env.integration; set +a; cd backend && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'`
8. `bash scripts/check_no_litellm.sh`
9. `git grep -nE "as_type=.generation" -- backend/src` (no output, exit 1 is the pass)
10. DOCKER `--slot compose`: `bash tests/kong/check_kong.sh`
11. DOCKER `--slot compose`: `bash tests/kong/check_langfuse_tracer.sh`
12. DOCKER `--slot compose`: `bash tests/compose/check_compose.sh`
13. DOCKER `--slot integration`: `make test-integration`

## Out of scope

Unit counter, sampler, how the Hobby cap stops the export, the sampling decision (E8-T5); api pipeline spans and X-Ray (E8);
prompt mirror (E5); live run with real Langfuse (E9-T3); `OPENAI_UPSTREAM_URL` in AWS (E7-T8); injection through other
`KONG_NGINX_*` values and the export stop when `LANGFUSE_ENABLED=false` (follow-ups); the `AT TIME ZONE` backfill pin.

## Decisions

- Kept from research.md: priority 760 and no generation for calls Kong refuses; embeddings keep gzip and the plugin inflates a
  copy in `log` (replaces ticket line 35); 4 KiB tail instead of per-line SSE parsing; five plugins on embeddings; Basic auth;
  the entrypoint alone switches the export off; D17 widened, one exception (`KONG_NGINX_LOCATION_ERROR_LOG="logs/error.log crit"`);
  `LANGFUSE_HOST` is a field validator.
- Cached tokens above prompt tokens are unknown: no `input_cached_tokens`, no cost (decision.md).
- Stricter than the probe plugin: `pcall` in `body_filter` and `log`, and no `resty.http` or queue error text in any log line.
- The keys-off line says "a placeholder", so neither off line holds `REPLACE_ME`.
- One case beyond the ticket's names, `cost_unknown`, covers the cost left out for an unknown count.
- Unverified until E9-T3: real Langfuse rendering and auth, real OpenAI `usage` position. amd64 is first run by CI.
