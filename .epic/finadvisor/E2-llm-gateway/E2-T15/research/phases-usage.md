# E2-T15 langfuse-tracer: priority, phases, headers, usage, timing

Base: worktree `context/.runtime/sde/worktrees/E2-T15`. **Measured** = `kong:3.9.5@sha256:f39e2df1…` built from the real
`kong/` files plus a probe plugin, stub upstream, demo keys, `KONG_LOG_LEVEL=info`. Probe in `research/probe/phases/`
(`run.sh`, `run2.sh`; raw output `out/`, `out2/`; copied Kong sources `src/`). All `fa-t15p-` resources removed. No
real OpenAI call. `S` below = `research/probe/phases/src/`.

## Answer

- **Priority 760** (below key-auth 1250, rate-limiting 910, request-transformer 801, ai-proxy 770).
- **Phases:** `access` (read and strip headers, make ids), `body_filter` (first-chunk time, keep a tail), `log` (parse
  usage, status, latency, hand the record to the queue). **No `header_filter` is needed.**
- **Gzip on embeddings: keep gzip and inflate a copy in `log` (option b).** The plugin does **not** set
  `Accept-Encoding`, and `request-transformer` stays as it is. Setting identity either changes nothing or lets a reply
  be cut silently.
- "No `ctx` in `log` = not a model call" holds for every refusal **except one**: a chunked chat body over 1 MiB with a
  valid key runs `access` and then gets 413. Add the guard `status == 413 and source ~= "service"`.
- When usage cannot be read (abort, corrupt gzip, body over 8 MiB, unknown encoding, `usage` not in the tail) the token
  fields and cost are omitted. Client bytes are never touched, because the plugin never assigns `ngx.arg`.

## Evidence

### Phase order
- `S/db_dao_plugins.lua:361-369` (`kong/db/dao/plugins.lua`): `return prio_a > prio_b` (equal priorities: by name).
  `:386` `table.sort(list, sort_by_handler_priority)`; `S/runloop_plugins_iterator.lua:591-601` builds the per-request
  list in that order.
- Priorities: E2-T5 research "Library facts": 1250, 910, 801, 770 (`plugins-*-handler.lua`);
  `S/plugins_ai-proxy_handler.lua:4`.
- `S/runloop_plugins_iterator.lua:390-404`: `header_filter`, `body_filter`, `log` are registered while the access
  iterator walks, before that plugin's access runs. `S/init.lua:379-380`: after an exit, later plugins are still walked
  but not executed (`if not ctx.delayed_response`). So **a refused call still runs our header_filter, body_filter and
  log, with an empty `kong.ctx.plugin`**.
- `S/runloop_plugins_iterator.lua:357-369`: if access never started, only global plugins run.
- Our routes have `response_buffering: false`, so plugin phases run in `location @unbuffered_response`
  (`E2-T5/research/probe/combined/src/runloop_handler.lua:1379-1380`). The `location /` `crit` error log of the
  Dockerfile does not hide plugin log lines (measured: notice and error lines appear).

### Refused and failed calls (measured)
| Call | Status | our access | our log | `kong.ctx.plugin` | export |
|---|---|---|---|---|---|
| no key | 401 | no | yes | empty | no |
| rate limit (chat, embeddings) | 429 | no | yes | empty | no |
| ai-proxy, other model | 400 | no | yes | empty | no |
| over 1 MiB, Content-Length (chat, embeddings, with or without key) | 413 | no | **no phase runs** | - | no |
| over 1 MiB, chunked, embeddings (ai-proxy reads the body in access) | 413 | no | no phase runs | - | no |
| over 1 MiB, chunked, chat, **no key** | **401**, not 413 | no | yes | empty | no |
| over 1 MiB, chunked, chat, key | 413, 0 upstream calls, source `error` | **yes** | yes | **set** | **guard** |
| invalid JSON (ai-proxy passes it on) | upstream's 400 | yes | yes | set | yes |
| upstream closes / upstream 500 | 502 / 500 | yes | yes | set | yes |
| bug in our own access | 500, 0 upstream calls | partly | yes | empty | no |

`upstream_addr` cannot be the guard: it is empty on the buffered embeddings route even on success.

### Headers
- `S/pdk_request.lua:641`: "By default, this function returns up to **100** headers"; `:55` `MAX_HEADERS = 1000`;
  `:679` `return get_headers(max_headers)`.
- Measured on `/llm/answer` and `/llm/embeddings` with the X-FA headers after 150 others: with the default
  `kong.request.get_headers()` **all 8 X-FA headers reached the stub**; with `ngx.req.get_headers(0)` none did.
  Mixed case, `X-FA-Other`, `X_FA_Under`, `x-fa_half` all gone with pattern `^x[-_]fa[-_]` (names arrive lower-case).
  The pattern `^x%-fa%-` of run 1 let `X_FA_Under` through.
- Up to 980 padding headers (about 994 lines) pass; 990 (about 1004) gets 400, log `client sent too many header lines`,
  0 upstream calls. So `kong.request.get_headers(1000)` would also cover every accepted request today.
- `X-FA-a.b` is dropped by nginx as invalid and never forwarded.
- A repeated header arrives as a table; the sketch drops the value (so a doubled `X-FA-Trace-Sample: 0` samples).
- Embeddings uses a buffered subrequest (`S/init.lua:1502`); headers cleared in `access` are absent there too.
- Removal calls: `ngx.req.get_headers(0)` + `kong.service.request.clear_header(name)`
  (`S/pdk_service_request.lua:383-390`).

### Gzip on embeddings
How ai-proxy behaves (`preserve`, non-stream):
- `S/llm_drivers_openai.lua:186` sends `Accept-Encoding: gzip, identity` upstream (a later plugin can override it).
- `S/llm_plugin_shared-filters_parse-request.lua:31` sets `accept_gzip` from the header **after request-transformer**.
- `S/llm_plugin_shared-filters_enable-buffering.lua:11-12`: non-stream replies are buffered.
- header_filter: `parse-json-response.lua:22-28` takes the whole body and inflates it;
  `normalize-response-header.lua:28-33` sets `Content-Encoding: gzip` and clears `Content-Length` if `accept_gzip`,
  else clears `Content-Encoding`; in preserve mode `normalize-json-response.lua:92-94` returns before setting a length.
- body_filter: `S/llm_plugin_base.lua:119-130` **replaces** the body, gzipping it again if `accept_gzip`.

Measured with a 64 x 1024 reply (plain 1,364,865 bytes), callers sending no `Accept-Encoding`, `identity` and `gzip`
(all three gave the same result), stub obeying and stub forcing gzip:

| Variant | Client gets | JSON whole | usage read | upstream sends gzip although not asked |
|---|---|---|---|---|
| **(b)** request-transformer `gzip`, plugin inflates | `CE: gzip`, no CL, 601,368 bytes | yes | yes | same |
| (a1) request-transformer `gzip`, plugin sets `identity` after ai-proxy | same as (b): ai-proxy gzips again | yes | yes, still has to inflate | same |
| (a2) request-transformer `identity`, plugin sets `identity` | no CE, CL 1,364,865, **equal to the stub's bytes** | yes | yes | **cut: CL 597,979, status 200, broken JSON** |
| request-transformer `identity`, no override | cut always | no | yes (plugin side) | cut |

- So under (b) the client bytes are **not** byte-equal to the stub's gzip bytes (ai-proxy recompresses; already so
  today). Decoded they are equal. A caller that asked for no gzip still gets gzip (known from E2-T5).
- Memory and CPU for the full reply: the plugin holds the 601 KB gzip string; inflating in `log` adds about 4.1 MB of
  Lua heap for that moment and 6 to 9 ms CPU.
- Also measured: ai-proxy's own counter `require("kong.llm.plugin.observability").metrics_get
  ("llm_prompt_tokens_count")` gave the right number in every variant. Not taken (Decisions 2).
- Chat routes have no ai-proxy. With forced gzip (stream and non-stream) the client got the stub's bytes unchanged and
  the sketch still read usage.

### Streams and non-stream replies (measured, all gave prompt, cached, completion)
Plain; usage frame cut into 17-byte chunks; CRLF + cut; last line without newline and no `[DONE]`; `"usage":null` on
every content chunk; degrade route; non-stream JSON on `aux`; forced gzip. The stub put the text `"usage":{…}` inside
the reply content: it was not picked up, because inside a JSON string the quotes are escaped.

`rerank` with `stream: false` takes the same path: the last 4 KiB hold `usage`. No separate collector.

Client leaves:
- mid stream: `log` runs, **status 200**, no eof, no usage (record has status, latency, TTFC).
- before the reply headers (chat): `log` runs, **status 499**; `header_filter` and `body_filter` do not run.

### Text in logs and Lua errors
- `S/init.lua:392-406`: an access error is caught and `kong.log.err(cerr)`; the call gets 500.
- `S/init.lua:462`: `header_filter`, `body_filter`, `log` are called with no pcall. **Measured: a runtime error in
  `body_filter` gives the client no response at all** (`RemoteDisconnected`, both routes); nginx logs
  `failed to run body_filter_by_lua*: …handler.lua:NN: attempt to index field 'a' (a nil value)` plus a traceback.
- `errors.lua` in the image (`out/errors.txt`): LuaJIT and cjson messages carry names, types and positions, **not
  values** (index, call, arithmetic, concat, compare, `string.format`, `ipairs`, `table.concat`, `cjson.decode`, three
  cases). The ones that did carry the value: `error(x)`, `assert(false, x)`, and `ngx.re` compile errors (they quote
  the pattern). `cjson.safe` returns `nil, "Expected value but found invalid token at character 7"`;
  `inflate_gzip(garbage)` returns `INFLATE: data error` and does not raise.
- Markers in prompt, reply, an error reply, an invalid JSON body and a header read by the failing access: **0 hits** in
  1,585 (run 1) and 1,705 (run 2) Kong log lines at `info`; demo keys 0 hits.

### Timing
- Latency: `ngx.update_time(); ngx.now() - ngx.req.start_time()` in `log`; matched `$request_time` within 1 to 3 ms.
  Kong's `KONG_PROCESSING_START` (`S/init.lua:1580`) equalled `floor(start_time()*1000)`.
- TTFC: `ngx.now()` at the first **non-empty** chunk in `body_filter`. Do not use `ngx.ctx.KONG_BODY_FILTER_START`
  (`S/init.lua:1661-1662`): nginx first calls body_filter empty when headers arrive. Stub with 0.5 s before headers and
  0.5 s before the first chunk: `KONG_WAITING_TIME` 501 ms, `KONG_BODY_FILTER_START` +502 ms, TTFC 1005 ms, total 2.8 s.
- SSE: first chunk = first upstream body data as nginx reads it (`proxy_buffering off`,
  `S/templates_nginx_kong.lua:292`). Embeddings is buffered, so TTFC = latency; non-stream chat is about the same.

### traceparent and ids
- W3C Trace Context Recommendation 2021-11-23 (https://www.w3.org/TR/trace-context/, read through WebFetch): version
  `00`; trace-id 16 bytes, parent-id 8 bytes, "All zeroes forbidden"; lower-case hex; an invalid traceparent is ignored.
- Kong's own extractor (`S/observability_tracing_propagation_extractors_w3c.lua:9,33,39,45,51`): version `00`,
  `#trace_id ~= 32`, `#parent_id ~= 16`, `tonumber(..) == 0`, `#flags ~= 2`; it accepts upper case (`%x`). It also
  warns on bad input and returns binary ids, so the sketch does not call it.
- New ids: `require("kong.tools.rand").get_rand_bytes` (`S/tools_rand.lua:68-102`) and
  `require("resty.string").to_hex`; 16 and 8 bytes gave 32 and 16 hex characters. `kong.tools.string` has no `to_hex`.
- Measured: valid header kept (trace and parent); upper case, zero trace id, version `01`, short: new trace id, no
  parent. `traceparent` itself is still forwarded upstream.

## Sketch (tested: run 2; it is `probe/phases/build/plugins/langfuse-tracer/handler.lua` without the PROBE lines)

```lua
local cjson = require("cjson.safe")
local inflate_gzip = require("kong.tools.gzip").inflate_gzip
local get_rand_bytes = require("kong.tools.rand").get_rand_bytes
local to_hex = require("resty.string").to_hex

local TAIL = 4 * 1024             -- `usage` is at the end of every reply
local MAX_GZIP = 8 * 1024 * 1024  -- a gzip body cannot be cut, so keep all of it up to this

local Handler = { PRIORITY = 760, VERSION = "0.1.0" }

local function traceparent(value)
  local trace, parent = (value or ""):match("^00%-([0-9a-f]+)%-([0-9a-f]+)%-[0-9a-f][0-9a-f]$")
  if trace and #trace == 32 and #parent == 16 and trace:find("[^0]") and parent:find("[^0]") then
    return trace, parent
  end
end

function Handler:access(_)
  local ctx, xfa = kong.ctx.plugin, {}
  local headers = ngx.req.get_headers(0) -- 0 = all; the PDK call stops at 100 (1000 at most)
  for name, value in pairs(headers) do
    if name:find("^x[-_]fa[-_]") then
      kong.service.request.clear_header(name)
      -- ids only, never free text; a repeated header is a table and is dropped
      if type(value) == "string" and #value <= 128 and value:find("^[%w._:-]+$") then
        xfa[name] = value
      end
    end
  end
  ctx.call = true
  ctx.sampled = xfa["x-fa-trace-sample"] ~= "0"
  ctx.request_id = xfa["x-fa-request-id"]
  ctx.prompt_version = xfa["x-fa-prompt-version"]
  ctx.tenant = xfa["x-fa-tenant-hash"]
  ctx.trace_id, ctx.parent_id = traceparent(kong.request.get_header("traceparent"))
  ctx.trace_id = ctx.trace_id or to_hex(get_rand_bytes(16))
  ctx.span_id = to_hex(get_rand_bytes(8))
end

-- Read only: an error here would cut the client's reply, so nothing here may raise.
function Handler:body_filter(_)
  local ctx = kong.ctx.plugin
  local chunk = ngx.arg[1] -- never assign ngx.arg
  if not ctx.call or ctx.overflow or chunk == "" then return end
  if not ctx.first_chunk_s then
    ngx.update_time()
    ctx.first_chunk_s = ngx.now() - ngx.req.start_time()
    ctx.gzip = kong.response.get_header("Content-Encoding") == "gzip"
  end
  local buf = (ctx.buf or "") .. chunk
  if not ctx.gzip then
    buf = buf:sub(-TAIL)
  elseif #buf > MAX_GZIP then
    ctx.overflow, buf = true, nil
  end
  ctx.buf = buf
end

local function usage_of(ctx)
  local body = ctx.buf
  if body and ctx.gzip then body = inflate_gzip(body) end
  if not body then return end
  local last
  -- only the `usage` object is decoded, so no reply text reaches the JSON parser
  for object in body:gmatch('"usage"%s*:%s*(%b{})') do last = object end
  local usage = last and cjson.decode(last)
  return type(usage) == "table" and usage or nil
end

local function num(value)
  return type(value) == "number" and value or nil
end

function Handler:log(_)
  local ctx = kong.ctx.plugin
  -- not a model call (Kong refused before access), or not sampled
  if not ctx.call or not ctx.sampled then return end
  local status = kong.response.get_status()
  -- a chunked body over the cap is refused only after access ran
  if status == 413 and kong.response.get_source() ~= "service" then return end
  ngx.update_time()
  local latency = ngx.now() - ngx.req.start_time()
  local usage = usage_of(ctx) or {}
  local details = type(usage.prompt_tokens_details) == "table" and usage.prompt_tokens_details or {}
  local record = {
    status = status,
    request_id = ctx.request_id, prompt_version = ctx.prompt_version, tenant = ctx.tenant,
    trace_id = ctx.trace_id, parent_id = ctx.parent_id, span_id = ctx.span_id,
    prompt_tokens = num(usage.prompt_tokens),
    cached_tokens = num(details.cached_tokens),
    completion_tokens = num(usage.completion_tokens),
    latency_s = latency, ttfc_s = ctx.first_chunk_s,
  }
  -- hand `record` to the queue (queue-export.md)
end

return Handler
```

`record` still needs `route`, `model` (from `conf`) and cost (ticket formula; omit it when `prompt_tokens` is nil).

## For the plan

- Files: `kong/plugins/langfuse-tracer/handler.lua`, `schema.lua`; `kong/Dockerfile`.
- **Trap, Dockerfile:** `COPY --chmod=0644 <dir>/ …/kong/plugins/langfuse-tracer/` also makes the new directory 0644,
  and Kong fails to start with `langfuse-tracer plugin is enabled but not installed`. Use `--chmod=0755` (measured) .
- **Trap:** do not set `Accept-Encoding` on embeddings, in the plugin or in `request-transformer` (table above).
- **Trap:** `headers_stripped` "client bytes equal the stub's bytes": compare raw bytes on chat, **decoded** bytes on
  embeddings.
- **Trap:** a test with more than 100 headers must raise the Python stub's limit (`http.client._MAXHEADERS`), else the
  stub itself answers 431.
- Tests worth adding to `check_langfuse_tracer.sh`: 150 padding headers then X-FA; `X_FA_…`; chunked over-cap chat
  gives no generation; usage frame cut across chunks; gzip embeddings reply gives `prompt_tokens`.
- Never call `error()` or `assert()` with a header or body value, and never build a regex from one. Anything added to
  `body_filter` that can raise goes in `pcall`, with a fixed log string (not the error).
- A client abort is status 200 (mid stream) or 499 (before headers), with no tokens. The ticket has no "aborted" field.
- At `info`, nginx logs an invalid header line with its value (`client sent invalid header line: "X-FA-a.b: d"`); the
  default `notice` does not.

## Decisions

1. **Priority 760.** Below 770 so that `access` runs only for calls Kong and ai-proxy let through, and clears headers
   after request-transformer and ai-proxy. The spike used the same value.
2. **Option (b), inflate a copy.** Client behaviour stays exactly as today, a surprise gzip is harmless, and one parser
   serves all routes. Rejected: (a1) no effect; (a2) silent cut; ai-proxy's counter (one line, no inflate, but an
   internal module, embeddings only, a second code path). This replaces the ticket's ASSUMPTION line "Set
   `Accept-Encoding: identity` upstream": chat already gets it from `request-transformer`.
3. **4 KiB tail and a `usage` object match instead of an SSE line splitter** (ticket phase table, "buffer by SSE
   line"). Same fields; no line state, bounded by construction, handles cut frames, CRLF, missing newline and `null`,
   and decodes no reply text.
4. **Strip with `ngx.req.get_headers(0)` and `^x[-_]fa[-_]`.**
5. **Export only if `ctx.call`, sampled, and not a Kong-made 413.**
6. **No `header_filter`, no `pcall`** in the sketch: nothing in `body_filter` can raise on data, and a `log` error only
   loses the record.
7. **Lower-case traceparent only** (W3C), stricter than Kong's extractor.

## Unverified

| Point | State |
|---|---|
| Real OpenAI: `usage` inside the last 4 KiB, gzip behaviour | stub only; if `usage` is further up, tokens are omitted, nothing breaks |
| Memory with many parallel embeddings calls; HTTP/2 to Kong | not measured (listener is HTTP/1.1) |
| `MAX_GZIP` overflow branch | not run |
| Exact nginx header-line limit | between 994 and 1004 lines, measured on this image only |
| Buffered reply temp file | nginx warns `an upstream response is buffered to a temporary file` for the full embeddings reply (vectors on disk in the container); happens without this plugin's doing, inferred |
| Queue, export, OTLP names | other parts |
