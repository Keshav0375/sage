# E2-T15 research: langfuse-tracer Kong plugin

Base: worktree `context/.runtime/sde/worktrees/E2-T15`, code at `0024905`. Code paths are relative to it. Parts in `research/`:
`phases-usage.md` (PU), `queue-export.md` (QE), `otlp.md` (OT), `kong-config.md` (KC), `backend.md` (BE), `tests-ci.md` (TC).
**Measured** = run on `kong:3.9.5@sha256:f39e2df1...` with stubs and demo keys; scripts and raw output under `research/probe/`.
Where this file and a part differ, this file wins (see "Changed against the parts").

## Criteria

| # | Ticket line | Criterion | Status |
|---|---|---|---|
| 1 | 62 | `generation_fields` | as written; tokens go out as exclusive buckets, so the stub checks `input + input_cached_tokens == prompt` |
| 2 | 63 | `headers_stripped` | as written; on embeddings compare the **decoded** bytes, because `ai-proxy` gzips again (already so today) |
| 3 | 64 | `no_text_exported` | as written; at `KONG_LOG_LEVEL=info` |
| 4 | 65 | `langfuse_failure` | as written |
| 5 | 66 | `test_langfuse_host_checked_when_enabled` | as written |
| 6 | 67 | `test_headers_sent`, no `as_type=.generation` | as written; the grep has no match today |
| 7 | 68 | `bad_host` | as written |
| 8 | 69 | `sample_flag` | as written |
| 9 | 70 | `test_sample_flag` | as written |
| 10 | 71 | `kong_healthy_with_plugin` | as written; the script must print the name |
| 11 | 72 | `config_parse` | as written; the script must print the name |
| 12 | 73 | `test_tenant_hash`, `test_turn_completes_without_a_tracer` | as written |
| 13 | 74 | `test_tracer_on_every_route` | **changed**: four plugins on each chat route, **five** on embeddings (D11, D13 added `request-transformer` beside `ai-proxy`) |
| 14 | 75 | `test_kong_gate_runs_tracer_check`, `test_gate_needs_all_jobs` | as written |
| 15 | D17 | refuse `KONG_LOG_LEVEL_FILE` and every `KONG_NGINX_*ERROR_LOG`, a test for each | widened to `KONG_*ERROR_LOG`, with one exact exception (Decision 9) |

## Code today

- Routes: `kong/kong.yml.tmpl:12-59`. Chat: key-auth, rate-limiting, request-transformer (`Accept-Encoding:identity`, `:18,26,34,43`).
  Embeddings: the same with `Accept-Encoding:gzip` (`:52`) plus `ai-proxy` `preserve` (`:53`). All have `response_buffering: false`.
- `kong/Dockerfile:12` `KONG_PLUGINS=bundled`; `:23` `KONG_NGINX_LOCATION_ERROR_LOG="logs/error.log crit"`.
- `kong/entrypoint.sh`: `check_chars` `:17`, `require_key` `:21`, `EMBED_MODEL` `:40-42`, `OPENAI_UPSTREAM_URL` `:45-52`,
  `KONG_LOG_LEVEL` `:55-58`, the `sed` list `:60-74`.
- `docker-compose.yml:140-151`: `kong` has the five `*_MODEL` values and no `LANGFUSE_*`. The api gets `LANGFUSE_*` at `:46-49`.
- Spike plugin: `backend/scripts/spikes/s_k1/plugins/kong/plugins/s-k1-hello/handler.lua` (priority 760, tail buffer).
- Backend: `transport.py` `_ids` `:36-46`, `stream` `:117`, `post_json` `:146`, `_send` `:241-259` (the only header is `apikey`, `:253`);
  the one `stream` caller is `gateway.py:66-73`, which already passes `tenant_id` (`:70`) and `request_id`.
  `GatewayRequest.prompt_version` is `types.py:81`; the `KongPost` Protocol is `types.py:146`. `user_hash` is `observability/tracing.py:213-215`.
- `backend/src/config.py`: `_http_url` `:57-72`, `_url_safe` `:272-277`, `langfuse_*` `:185-190`, the missing-value rule `:303-314`.
- Prices in the ticket equal `backend/src/llm_gateway/prices.py:24-29`.
- Test tools: `tests/kong/check_kong.sh`, `http_cases.py` (`post`, `check`, `stub`, main guard `:261`), `stub_openai.py` (records all request
  headers, sends `usage`, gzip for JSON when asked; `cached_tokens` always 0, no way to set the reply text).

## Arch rules

- One generation per `/llm/*` call; "Never prompt, passage or answer text"; "never delays or fails a model call; queue full: drop + counter"
  (06 6.5, `langfuse-tracer` contract). `access` "removes every `X-FA-*` header before the call goes upstream, so OpenAI never gets them".
- The plugin follows `X-FA-Trace-Sample: 1|0` (absent = 1). The api emits no generation spans. `llm_ledger` is the spend truth (06 6.5, 09 9.1, ADR-054).
- Kong logs hold no `Authorization`, no bodies, no query strings (06 6.5).
- Arch 06 6.5 still shows `ai-proxy` on every route; D11 replaces that for the chat routes.

## Library facts

Kong 3.9.5, read in the image source unless marked measured.

**Priority and phases (PU).** Order: key-auth 1250, rate-limiting 910, request-transformer 801, ai-proxy 770, then ours at **760**.
Kong registers our `body_filter` and `log` before a refusing plugin exits, so a refused call still runs our `log`, with an empty `kong.ctx.plugin`.

| Call (measured) | our `access` | our `log` | export |
|---|---|---|---|
| 401, 429, `ai-proxy` 400 for another model | no | yes, ctx empty | no |
| 413 with Content-Length; 413 chunked on embeddings | no | no phase runs | no |
| **413, chunked, chat, valid key** | **yes** | yes, ctx set | needs the guard `status == 413 and kong.response.get_source() ~= "service"` |
| upstream 4xx, 5xx, 502 | yes | yes | yes |

- Header removal on `/llm/answer` and `/llm/embeddings` (measured): with the default `kong.request.get_headers()` (100 headers) all `X-FA-*`
  headers behind 150 others **reached the stub**. `ngx.req.get_headers(0)` plus `kong.service.request.clear_header(name)`, pattern `^x[-_]fa[-_]`, removes all.
- A runtime error in `body_filter` gives the client **no reply at all** (measured). An error in `access` gives 500. An error in `log` loses only the record.
- LuaJIT and `cjson` errors hold names and positions, not values. `error(x)`, `assert(false, x)` and `ngx.re` compile errors do hold the value.
- First chunk: the first **non-empty** `body_filter` chunk. Latency: `ngx.now() - ngx.req.start_time()` after `ngx.update_time()`.
- Client gone mid stream: status 200, no usage. Gone before the headers: 499, and `body_filter` does not run.

**Gzip on embeddings (PU, measured, 64 x 1024 reply, callers with no `Accept-Encoding`, `identity` and `gzip`).**

| Variant | Client | Usage read |
|---|---|---|
| **keep gzip, plugin inflates a copy in `log`** | whole; same as today | yes |
| plugin sets `identity` after `ai-proxy` | whole, but no gain: `ai-proxy` gzips again | yes |
| `identity` in request-transformer and in the plugin | whole and byte-equal, **but cut with status 200 when the upstream sends gzip anyway** | yes |
| `identity` in request-transformer only | cut always | no |

Inflating the full 601 KB reply costs about 4.1 MB of Lua heap for a moment and 6 to 9 ms CPU, after the client has its bytes.

**`kong.tools.queue` (QE; `S` = `research/probe/queue/src/kong/tools`).**
- `Queue.enqueue(queue_conf, handler, handler_conf, value)` (`S/queue.lua:598`), returns `true` or `nil, err`. It does not block.
- Defaults (`S/queue_schema.lua:7-57`): `max_batch_size` 1, `max_coalescing_delay` 1 s, `max_entries` 10000, `max_bytes` unset, `max_retry_time` 60 s,
  `initial_retry_delay` 0.01 s, `max_retry_delay` 60 s, `concurrency_limit` 1. A plugin that builds the table itself must give all but `max_bytes`, plus `name`.
- One queue per name and worker. `handler_conf` is the config of the last enqueuer, so route, model and prices must be inside the entry.
- **Full queue:** it drops the **oldest** entry, logs `queue full, dropping old entries until processing is successful again` at `err` (`:540-543`), and
  `enqueue` still returns `true`. `Queue.is_full(conf)` exists (`:288`); nothing between it and `enqueue` yields, so the count is right (measured: 6 of 6).
- **Retry:** any return other than `true`, or a throw, retries with doubling delay until 60 s have passed (measured: 14 POSTs in 82 s), then logs
  `could not send entries due to max_retry_time exceeded. %d queue entries were lost`. New entries wait behind the retried batch.
- **Shutdown:** waiting entries are flushed at once (measured). With a hanging Langfuse, `docker stop -t 10` kills Kong and the records are lost with no line.
- **Log lines never print entries, but `:337` prints the handler's error string or thrown message.** A throwing handler put a record in the log (measured).
- Lines from the queue timer appear in the log. Log-phase lines on `/llm/*` appear too: the `crit` setting is only in `location /`, and these routes end in
  `@unbuffered_response` (measured).
- Client effect with Langfuse hanging 30 s, 500, DNS failure, refused, blackhole: same status, bytes and time as without a plugin (measured, 1 worker).

**TLS and timeouts (QE).** `resty.http` verifies by default; trust is the OS bundle with verify depth 1. `cloud.langfuse.com` and `us.cloud.langfuse.com`
verify with the image as it is (measured); a private CA and a wrong name fail. The `KONG_NGINX_PROXY_PROXY_SSL_*` lines do not act here. Timeouts:
`set_timeouts(1000, 5000, 5000)` ms, the values of the bundled `opentelemetry` plugin. Pass `ssl_verify = true`.

**OTLP for Langfuse (OT; https://langfuse.com/integrations/native/opentelemetry, read 2026-12-30).** `POST /api/public/otel/v1/traces`,
`Content-Type: application/json`, `Authorization: Basic base64(public:secret)`, `x-langfuse-ingestion-version: 4` ("Without this header, directly ingested
OpenTelemetry data can be delayed by up to 10 minutes"). The full example payload is in OT.

| Field | Where |
|---|---|
| name, ids, start, end | span fields; `llm.<route>`; hex ids; nanoseconds as strings, `string.format("%.0f000000", ms)` |
| type | `langfuse.observation.type` = `generation` ("A recognized `langfuse.observation.type` always wins") |
| model | `langfuse.observation.model.name` |
| tokens | `langfuse.observation.usage_details`, a JSON string `{"input": prompt - cached, "input_cached_tokens": cached, "output": completion}` ("`input` excludes any `input_*` values") |
| cost | `langfuse.observation.cost_details`, a JSON string with the same keys and `total`, USD |
| first chunk | `langfuse.observation.completion_start_time`, ISO 8601 |
| failure, status >= 400 | `langfuse.observation.level` = `ERROR`, `langfuse.observation.status_message` = `HTTP <status>`, span `status.code` 2 |
| status, prompt_version, request_id, route, tenant hash | `langfuse.observation.metadata.` + `http_status`, `prompt_version`, `request_id`, `route`, `tenant_hash` |

Send no `langfuse.trace.*`, `langfuse.tags`, `user.id`, `session.id`, `langfuse.observation.input/output` or `gen_ai.*`: trace-level names would change the
api's trace. `prompt_version` is a string such as `static_policy_v1`; Langfuse's own field takes only an integer plus a prompt name, so it goes into metadata.

**Vault (KC, measured).** `{vault://env/x}` with `x` unset or empty gives `""`, not nil, also with `required = true`, and Kong starts. The log line names the reference, not the value.

**httpx 0.28.1, h11 0.16.0 (BE; run by the checker).** A non-ASCII header value raises `UnicodeEncodeError` in `build_request`, which the gateway does not
catch. CR, LF, NUL or outer spaces raise `LocalProtocolError` at send. `request_id` is today the unchecked client `X-Request-Id` (`observability/logging.py:42`).

**Merged plugin (run by the checker, `research/probe/check/kong/plugins/langfuse-tracer/handler.lua`).** Phases, queue, OTLP and changes 1 and 2 together: a streamed chat
call and a gzip embeddings call gave one right span each; no `x-fa-*` at the stub; no prompt, reply, embeddings or Langfuse error marker in an OTLP body or the Kong log
at `info`; 15 calls under 401, hang and 500 took 2 to 9 ms each. It is the best start for `handler.lua`, but it lacks: `completion_start_time`, `level` and
`status_message`, the span status, and the cost rules of Decision 4.

## Files to change

**New**
| File | Content |
|---|---|
| `kong/plugins/langfuse-tracer/handler.lua` | the merged plugin named above, plus what it lacks |
| `kong/plugins/langfuse-tracer/schema.lua` | KC section 2 (tested) |
| `tests/kong/stub_langfuse.py` | TC section 2: port 8090 export, 8091 control; modes `ok`, `500`, `401`, `hang` |
| `tests/kong/check_langfuse_tracer.sh`, `tests/kong/langfuse_cases.py` | TC section 3 |
| `tests/kong/docker-compose.langfuse.yml` | the stub Langfuse and the test-only Kong settings (Decision 11) |
| `backend/tests/llm_gateway/test_trace_headers.py` | BE |

**Changed**
| File:line | Change |
|---|---|
| `kong/Dockerfile:10,12` | `COPY --chmod=0755 plugins/langfuse-tracer /usr/local/share/lua/5.1/kong/plugins/langfuse-tracer`; `KONG_PLUGINS=bundled,langfuse-tracer`. **0644 stops Kong from starting** (measured) |
| `kong/kong.yml.tmpl:18,26,34,43,58` | a comma, then the tracer line of KC section 6 |
| `kong/entrypoint.sh:40-42`, after `:52`, after `:58`, `:60-63` | `check_model` for five models; the Langfuse block; the D17 block; the new `sed` items (KC sections 4 to 6) |
| `docker-compose.yml`, after `:151` | three lines `LANGFUSE_X: ${LANGFUSE_X:-}` in `kong` |
| `.env.example:131` | comment only; the keys exist |
| `backend/src/llm_gateway/transport.py` | `_trace_headers`, `prompt_version` on `stream` and `post_json`, `headers` on `_send`; the null fix at `:206` |
| `backend/src/llm_gateway/gateway.py`, after `:72` | `prompt_version=request.prompt_version,` |
| `backend/src/config.py:10`, between `:277` and `:279` | `ValidationInfo` import; `_langfuse_host_safe` |
| `backend/tests/test_settings.py:123`, `:135` | https host; the new test |
| `backend/tests/llm_gateway/test_transport_ledger.py` | the three small E2-T7 tests |
| `tests/kong/test_render.py:101` | add `langfuse-tracer` to `want`; the only existing assertion that goes red. New tests below |
| `tests/kong/check_kong.sh:22-24,74,80` | unset `LANGFUSE_*`, so a developer's real keys never export; parse with export on; print `check_kong.sh::config_parse` |
| `tests/kong/stub_openai.py` | opt-in headers `X-Stub-Reply` (reply and error text) and `X-Stub-Cached` |
| `tests/compose/check_compose.sh:145` | print `check_compose.sh::kong_healthy_with_plugin` |
| `.github/workflows/ci-kong.yml`, before `kong-gate`, and `:60` | job `kong-plugin` (TC section 4); add it to `needs` |
| `tests/ci/test_workflow_rules.py`; `tests/ci/test_ci_workflow.py:43` | `test_kong_gate_runs_tracer_check`; `"kong-plugin"` in `JOBS` |
| `docs/ci.md:24,26`; `docs/repo-layout.md:23,26` | TC section 6 |

**Not changed:** `types.py`, `KongPost`, `embeddings.py`, `_ids`, `_url_safe`, every test double, `KONG_ONLY_KEYS` (`Settings` already reads the three
keys), `test_service_gate.py` counts, `branch_rules.py`, `ci_gate.py`, `.env.integration`, `tests/kong/docker-compose.stub.yml`, request-transformer.

**Changed against the parts** (the planner takes these, not the part's text)
1. `handler.lua`: make the trace id and span id in `log`, not in `access`. `get_rand_bytes` can return nil (`tools_rand.lua:83-97`) and `to_hex(nil)` raises;
   in `access` that would answer the model call with 500. `access` then only strips headers and reads `traceparent`. (Run in the merged plugin.)
2. `handler.lua` `post`: a 4xx other than 408 and 429 is final. Log `langfuse_drop reason=status_<code> count=<n>` and return `true`. OTLP says other 4xx
   "MUST NOT be retried", and a wrong key would else block the queue for about 82 s per batch. 3xx, 408, 429 and 5xx return `false, "export failed: status N"`.
   (Run in the merged plugin.)
3. `transport.py`: the header pattern is `[A-Za-z0-9._:-]{1,128}`, the same set the plugin accepts (BE has `[!-~]`), so one contract holds on both sides.
4. `entrypoint.sh`: the off line must not hold the text `REPLACE_ME` (KC's does), because `bad_host` checks that the value `REPLACE_ME` is not in the log. Use
   `LANGFUSE_HOST is missing, a placeholder or not an https URL of a host and port only; Langfuse export is off`.
5. `_langfuse_host_safe`: return early on `not value`, so an empty host still gets the old message that lists all missing names.
6. TC puts `KONG_NGINX_WORKER_PROCESSES` into `docker-compose.stub.yml`; `test_render.py:235-240` forbids `KONG_NGINX_` there. Use the new compose file.
7. OT sends no completion start time on embeddings. Send it whenever a first chunk was seen: it is measured, and one rule serves all routes.
8. TC runs `langfuse_failure` as `500`, then `hang`. The order is **`ok`, `401`, `hang`, `500`**, then the closed port on a new Kong start (see Tests).

**Traps:** never assign `ngx.arg`; nothing in `body_filter` may raise; never pass `entry`, `conf`, `res.body` or a raw `pcall` message to a log call (`conf` holds the
secret key); map the `resty.http` error `couldn't parse...` to a fixed text, because it echoes the peer's line; treat `""` like absent for host and keys.

## Tests

`tests/kong/check_langfuse_tracer.sh`: project `fa-langfuse-check`, port 28110, one Kong worker, `KONG_LOG_LEVEL=info`, seven Kong starts (table in TC). Generations are
matched by `request_id`. "None" is proven with a later sentinel call on the same route whose generation did arrive.

| Case | Assert | # |
|---|---|---|
| `generation_fields` | streamed answer with `X-Stub-Cached: 1000`: one span, all fields, cost 0.018736, sent trace and parent ids, `0 <= ttfc` and `latency - ttfc >= 1.0`, path, Basic header; none of the forbidden names; embeddings: one more, 7351 tokens, cost 0.00014702, **through a gzip reply** | 1 |
| `headers_stripped` | five routes, keys set and unset: no `x-fa-*` at the stub, also behind 150 other headers (raise `http.client._MAXHEADERS` in the stub) and as `X_FA_Under`; client bytes equal (embeddings decoded) | 2 |
| `sample_flag` | `0` gives none, `1` and absent give one; header never at the stub. Also: a chunked chat body over 1 MiB gives none | 8 |
| `no_text_exported` | markers in system, user, streamed, plain, embeddings and upstream error text; in no OTLP body and no Kong line; controls: the client got the markers, 4 generations came, an `[info]` line exists | 3 |
| `langfuse_failure` | last case on its Kong start. Plain calls timed inside the stub container, 5 per mode, modes in the order **`ok`, `401`, `hang`, `500`**, then a closed port on a new start. In every mode each call is under 1 s with the bytes and status of `ok`. `401`: each of its request ids is in exactly one POST, and a `langfuse_drop` line exists. `hang` and `500`: a POST arrived (poll 15 s), whatever ids it holds | 4 |
| `bad_host` | unset, `REPLACE_ME`, userinfo, http without upstream: healthy, one line with `LANGFUSE_HOST`, no value, 0 connections at the stub, headers gone (not for http) | 7 |

Why this order (measured by the checker, `research/probe/check/stub/order_fixed.py`): the queue retries one batch and holds everything else behind it. `401` empties the
queue, so it must come before the modes that retry. In `500` the POST that arrives is still the older `hang` batch, so do not match its ids. Putting `500` first is
bad too: its retry delay doubles, so the next POST can be 40 s away.

For http without upstream Kong points at `api.openai.com`: `extra_hosts` sends that name to 127.0.0.1 and the call gives 502 (measured by the checker). Assert 502.

| Test | # |
|---|---|
| `backend/tests/llm_gateway/test_trace_headers.py`: `test_headers_sent`, `test_sample_flag`, `test_tenant_hash`, `test_unsafe_header_values_dropped` | 6, 9, 12 |
| `backend/tests/test_settings.py::test_langfuse_host_checked_when_enabled` (module level, message holds no value) | 5 |
| `backend/tests/test_tracing.py::test_turn_completes_without_a_tracer` (unchanged) | 12 |
| `git grep -nE "as_type=.generation" -- backend/src` prints nothing | 6 |
| `tests/kong/test_render.py`: `test_tracer_on_every_route`, `test_bad_langfuse_host_turns_export_off`, `test_good_langfuse_host`, `test_blank_langfuse_key_turns_export_off`, `test_compose_langfuse_env` (tested copy: `research/probe/config/test_render.py`; fix the message text there) | 7, 11, 13 |
| `tests/kong/test_render.py::test_debug_log_variables_refused`: each refused name; the image's own value passes, any other value of that name is refused | 15 |
| `tests/ci/test_workflow_rules.py::test_kong_gate_runs_tracer_check`, `::test_gate_needs_all_jobs` (exists) | 14 |
| `bash tests/kong/check_kong.sh`, `bash tests/compose/check_compose.sh` | 10, 11 |

## Same-file risk

E2-T9 runs now (build done, in review; `E2-T9/plan.md` leaves these places to E2-T15). Edit only here:

| File | E2-T15 | E2-T9 |
|---|---|---|
| `backend/src/config.py` | a new validator between `:277` and `:279`, the import at `:10`; do not touch the `_url_safe` decorator | `:135-139`, `:163-166`, `:255`, `:263`, `:272`, the cross-field rules |
| `backend/tests/test_settings.py` | `:123`; the new test at `:135`, between `TestLangfuse` and `TestModels` | `:148-185`, `:312-353` |
| `docker-compose.yml` | after `:151`, in `kong` | `:30`, `:34-35`, in `x-backend-env` |
| `.env.example` | the comment at `:131` | `:79-85`, `:109-112` |

E2-T9 calls `post_json("aux", body, timeout_s)`, which stays valid. Later tickets on `transport.py` and `gateway.py`: E2-T11, T12, T13.

## Decisions

1. **Priority 760.** `access` then runs only for calls that Kong lets through, after every plugin that sets headers. A call that Kong refuses is not a model call and
   gives no generation. Plus the 413 guard.
2. **Embeddings keep gzip; the plugin inflates a copy in `log`.** This replaces ticket line 35 (`Accept-Encoding: identity`, an ASSUMPTION). Reason: the table above;
   `identity` can cut a reply with status 200, and `http_cases.py:159-162,222` require gzip there. Chat already sends `identity`. The plugin sets no `Accept-Encoding`.
3. **A 4 KiB tail and a match of the `usage` object** replace "buffer by SSE line". Measured with cut frames, CRLF, no final newline, `usage: null` and plain JSON. No reply
   text is decoded. A gzip body is kept up to 8 MiB; above that, or when it cannot be read, tokens and cost are left out.
4. **Cost.** Ticket formula, and never a guess ("A missing value is omitted, never guessed"). Send no cost when a count it needs is unknown: prompt; cached (missing, or larger
   than prompt) unless `price_cached_in == price_in`; completion unless `price_out == 0`. The two exceptions are exact, not guesses, and embeddings needs both.
   With cached unknown, send `input` = prompt and no `input_cached_tokens`. Cache writes are not in the formula, so Langfuse shows less than the ledger on such calls;
   the ledger wins.
5. **Queue.** One fixed name, batch 200 (the bundled `opentelemetry` value; the default 1 would not batch), all other limits Kong's defaults.
6. **`langfuse_drop`.** Count with `Queue.is_full` just before `enqueue`; the handler prints `langfuse_drop reason=queue_full count=N` with `kong.log.err` and resets it. Kong adds its
   own fixed line per dropped entry. The handler runs its work in `pcall` and returns only fixed strings. No criterion tests a full queue; a probe with 3 entries did.
7. **Basic auth**, as the ticket says. Langfuse's page now shows Bearer plus a project id, but its API spec and the locked SDK 5.1.0 use Basic.
8. **The entrypoint alone switches the export off**, by rendering all three Langfuse settings or none. A blank key also switches it off, with its own line. Host rule:
   `https://host[:port]`, one trailing slash allowed, no path, no `__`; http only with `OPENAI_UPSTREAM_URL`.
9. **D17.** Refuse, in any letter case, `KONG_LOG_LEVEL_FILE` and `KONG_*ERROR_LOG` with or without `_FILE`. Wider than D17, because `KONG_PROXY_ERROR_LOG` with `debug;#` also
   switched debug on (measured). One exception: `KONG_NGINX_LOCATION_ERROR_LOG` with exactly `logs/error.log crit`, which our own image sets (`Dockerfile:23`).
10. **Unsafe header values are left out, never raised.** `_trace_headers` cannot fail a call. `X-FA-Trace-Sample` is `0` only for `trace_sample is False`.
11. **`tests/kong/docker-compose.langfuse.yml`** holds one worker, the log level, `extra_hosts` and `OPENAI_UPSTREAM_URL: ${STUB_UPSTREAM_URL-http://openai-stub:8080}`. The stack of
    `check_kong.sh` and the `KONG_NGINX_` guard stay as they are.
12. **`LANGFUSE_HOST` in `Settings` is a field validator**, because a model-level error logs only `settings` as the field (`entrypoint.py:61-66`).
13. **E2-T7 list.** Take: `max_completion_tokens: null` (`int(body.get("max_completion_tokens") or default_out)`), and tests for ids read at stream open and for `usage` on a chunk
    with choices. Leave: the `AT TIME ZONE 'UTC'` pin, a database test outside this ticket.
14. **Follow-ups to file:** (a) any `KONG_NGINX_*` value can inject `; error_log ... debug` (measured, 194 debug lines; needs write access to Kong's env; for E7-T8);
    (b) Kong exports whenever host and keys are real, also with `LANGFUSE_ENABLED=false` on the api (E8-T5 owns the export stop).

## Unverified

| Point | State, demo value |
|---|---|
| Real Langfuse: rendering, Basic auth, a parent span that never arrives, 413 and 429 replies | stub only, `demo-langfuse-public` / `demo-langfuse-secret`; live run E9-T3 |
| Real OpenAI: `usage` in the last 4 KiB, gzip replies | stub only, `demo-openai-api-key`; if false, tokens are left out and nothing breaks |
| The fields the merged plugin lacks (first-chunk time, level, span status, cost rules) | to prove in build |
| `check_langfuse_tracer.sh` as a whole | not run; the failure order, `extra_hosts` and the merged plugin were run by the checker |
| Several workers, many parallel embeddings calls, amd64, the 8 MiB branch | not measured (arm64, one worker); CI runs amd64 |
| Log lines below `crit` for calls Kong refuses in `location /` | read from the template; no criterion uses them |
| 128 characters as the header value limit | ASSUMPTION |

Probe leftovers: throwaway test keys of the TLS probe (2-day CA, trusted nowhere) are in sage commit `cec96be`; the folder now shows as deleted.
One probe request with the demo key reached `api.openai.com` and got 401.
