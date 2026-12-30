# E2-T1 How does the Kong 3.9.5 ai-proxy chat route (openai, llm/v1/chat) behave for the S-K1 questions?

All paths are under `/private/tmp/claude-501/s/498598513722/scratchpad/kong395/kong/` (Lua copied from the kong:3.9.5 image). Every result below is a PREDICTION from source. Nothing was run.

## Answer

| # | Item | Prediction |
|---|---|---|
| 1 | SSE not buffered | NOT SETTLED by Lua. Default route has nginx `proxy_buffering on`; ai-proxy does not turn it off. Set `response_buffering: false` on the route and measure both. |
| 2-5 | `response_format`, `reasoning_effort`, `stream_options`, `store:false` | PASS. Body is decoded and re-encoded; these keys are never touched. Usage chunk comes back. |
| 6 | six `x-ratelimit-*` headers | PASS (no code reads or clears them). |
| 7 | `prompt_cache_options`, `prompt_cache_breakpoint` | PASS (`messages` is passed by reference). |
| 8 | `cache_write_tokens` | PASS. Non-streamed body is returned byte for byte (after gunzip); stream `data:` strings are re-emitted verbatim. |
| 9 | `upstream_url` | PASS. Scheme, host, port and FULL path come from the URL; client path and `/v1/chat/completions` are not appended. |
| 10 | body `model` | absent: 200, upstream gets the configured name. equal: 200. different: 400. absent in both: 400. |

Three findings the ticket does not expect:
1. `data: [DONE]` is re-emitted WITHOUT the trailing blank line.
2. The stream filter never clears its parsed events, so an empty non-final chunk would repeat the previous frames (source reading; needs the exact-event-list check).
3. Default `max_request_body_size` is 8 KiB. A larger chat body is not proxied and ends as a 400 "valid prompts" error.

## Evidence

### Request path, in order

Plugin: `plugins/ai-proxy/handler.lua:8-13` enables the shared filters. `llm/plugin/base.lua:89-90` runs `REQ_INTROSPECTION` then `REQ_TRANSFORMATION` in access.

| Step | file:line | Quote | Effect |
|---|---|---|---|
| remember client gzip | `llm/plugin/shared-filters/parse-request.lua:31` | `match("%f[%a]gzip%f[%A]")` | reads `Accept-Encoding` |
| parse body | `parse-request.lua:41` | `kong.request.get_body(content_type, nil, conf.max_request_body_size)` | decode |
| decode | `pdk/request.lua:876` | `local json = cjson.decode_with_array_mt(body)` | arrays keep array metatable |
| too big / bad | `parse-request.lua:44-48` | `-- not a valid llm request, fall through` | returns early |
| model, stream | `parse-request.lua:86-87`, `:97` | `set_global_ctx("stream_mode", not not request_table.stream)` | reads |
| buffering | `shared-filters/enable-buffering.lua:11-12` | `if ngx.get_phase() == "access" and (not get_global_ctx("stream_mode"))` | buffered for non-stream only |
| merge config model | `shared-filters/normalize-request.lua:69` | `ai_shared.merge_model_options(kong.request, ...)` | copy of `conf.model` |
| validate | `normalize-request.lua:89-91` | `bail(400, "request body doesn't contain valid prompts")` | needs non-empty `messages` |
| copy | `normalize-request.lua:42-48` | `new_t[k] = cycle_aware_deep_copy(v)` ... `new_t.messages = request_table.messages` | metatables kept (`tools/table.lua:244-263`) |
| model check | `normalize-request.lua:99-116` | see item 10 | reads / 400 |
| stream decision | `normalize-request.lua:133-149` | `kong.service.request.enable_buffering()` in the non-stream branch | |
| upstream Accept-Encoding | `llm/drivers/openai.lua:186` | `set_header("Accept-Encoding", "gzip, identity")` | REPLACES the client value |
| config defaults | `llm/drivers/shared.lua:216-221` | `request.temperature = options.temperature or request.temperature` (also max_tokens, top_p, top_k) | runs only when `model.options` exists; adds only values set in config |
| openai transform | `openai.lua:22-24` | `request_table.model = model_info.name or request_table.model` / `request_table.stream = request_table.stream or false` / `request_table.top_k = nil` | ADDS/overwrites `model`, ADDS `stream:false`, DROPS `top_k` |
| re-encode | `normalize-request.lua:190` -> `pdk/service/request.lua:509`, `:681` | `local encoded, err = cjson.encode(args)` / `ngx.req.set_body_data(body)` | new bytes; `set_header(CONTENT_TYPE, ...)` at `:682`; nginx sends the new length |
| target | `openai.lua:201-219` | `parsed_url = socket_url.parse(model.options.upstream_url)` ... `set_target(parsed_url.host, (tonumber(parsed_url.port) or 443))` | |
| auth | `openai.lua:227-231` | `kong.service.request.set_header(auth_header_name, auth_header_value)` | replaces client header unless `allow_override` |

Nothing in `llm/` mentions `response_format`, `reasoning_effort`, `stream_options`, `include_usage`, `store` or `prompt_cache` (grep over `llm/init.lua`, `schemas`, `plugin/`, `drivers/openai.lua`, `drivers/shared.lua`: no handling). Kong does not inject `stream_options`.

### Response path, header phase

`base.lua:102-107` runs `REQ_POST_PROCESSING`, `RES_INTROSPECTION`, `RES_TRANSFORMATION` inside header_filter.

| file:line | Quote | Effect |
|---|---|---|
| `shared-filters/normalize-response-header.lua:23-24` | `set_header("Content-Type", "text/event-stream")` | stream: rewrites Content-Type. Does NOT clear `Content-Encoding` |
| `normalize-response-header.lua:30-31` | `clear_header("Content-Length")` / `set_header("Content-Encoding", "gzip")` | non-stream, gzip client |
| `normalize-response-header.lua:33`, `:36` | `clear_header("Content-Encoding")` | identity client, or non-service response |
| `shared-filters/parse-json-response.lua:22-28` | `get_raw_body()` ... `inflate_gzip` ... `set_global_ctx("response_body", response_body)` | non-stream: whole body |
| `shared-filters/normalize-json-response.lua:68` | `get_status() ~= 200 then return true` | errors are not transformed |
| `normalize-json-response.lua:86-89` | `set_header("X-Kong-LLM-Model", conf.model.provider .. "/" .. model_t.name)` | added on 200, stream and non-stream |
| `normalize-json-response.lua:21` (inside `transform_body`, only when not streaming) + `openai.lua:180`, `shared.lua:184-186` | `clear_header(v)` for `"Set-Cookie"` | non-stream only |
| `openai.lua:45-46` | `if response_object.choices then return response_string, nil` | same string back; no `choices` -> 500 (`normalize-json-response.lua:39-41`) |
| `normalize-json-response.lua:113-115` | `set_header("Content-Length", body_length)` | identity, non-stream |
| `runloop/handler.lua:1543-1577` | `UPSTREAM_LATENCY`, `PROXY_LATENCY`, `VIA`, `SERVER` | Kong adds `X-Kong-Upstream-Latency`, `X-Kong-Proxy-Latency`, `Via`; `Server` only if upstream sent none |
| `templates/kong_defaults.lua:71` | `headers = server_tokens, latency_tokens, x-kong-request-id` | also `X-Kong-Request-Id`; `X-Kong-Upstream-Status` off |

Non-stream uses the buffered path: `init.lua:1243-1250` (`return Kong.response()`), `:1502` `ngx.location.capture("/kong_buffered_http", ...)`, `:1550-1551` `set_headers(headers)` (all upstream headers copied), `:1559` `ngx.print(body)`; `base.lua:119-134` then replaces the body with `response_body` (re-gzipped at `:125-126` for a gzip client).

### Response path, SSE body_filter

The stream is parsed and re-emitted, not passed as is.

- `base.lua:137-138` runs `STREAMING` filters in order: `parse-sse-chunk`, `normalize-sse-chunk`.
- `parse-sse-chunk.lua:31-32`: `if not finished and ... "Content-Encoding") == "gzip" then chunk = inflate_gzip(chunk)`; `:35` `ai_shared.frame_to_events(chunk, ...)`.
- `shared.lua:510` `split(frame, "\n")`; `:514-516` an empty line closes an event; `:520-526` a last line with no newline is saved in `truncated_frame`; `:530-534` and prepended to the next chunk; `:544-546` only `event`, `id`, `data` are read.
- So: LF only (a `\r\n` separator line has length 1 and never closes an event); multi-line `data:` keeps only the last line; comments and `retry:` are dropped.
- `openai.lua:16-17` `return event_t.data`: the JSON string is not decoded or re-encoded, so unknown fields (`cache_write_tokens`, `choices: []`) survive.
- `normalize-sse-chunk.lua:90-93`: `frame_buffer:put("data: ")`, `put(formatted)`, `put((formatted ~= ...SSE_TERMINATOR) and "\n\n" or "")`. `event:`/`id:` lines are lost; `[DONE]` gets no `\n\n`.
- `normalize-sse-chunk.lua:135-136`: `if conf.llm_format and conf.llm_format == "openai" then ngx.arg[1] = response_frame`. Frames can be merged (several events in one upstream chunk) or delayed (a split line).
- The usage chunk: `:101` `if event_t.choices and #event_t.choices > 0` only guards logging; the chunk is already buffered for output at `:92`.
- `normalize-sse-chunk.lua:139-191`: on the `finished` call, `ngx.arg[1] = nil`. Data arriving in the same call as eof would be dropped.
- Stale events: only writer is `parse-sse-chunk.lua:40` and it skips empty chunks (`:27` `chunk ~= ""`); `normalize-sse-chunk.lua:40` reads `current_events` and nothing clears it. An empty non-final chunk after a real one would re-emit the real one.
- Status other than 200: `parse-sse-chunk.lua:57` and `normalize-sse-chunk.lua:200` do nothing.

### JSON re-encode of the request

| Aspect | Source | Effect |
|---|---|---|
| empty `[]` vs `{}` | `tools/cjson.lua:5` `decode_array_with_array_mt(true)`; copy keeps metatables `tools/table.lua:261-263` | expected preserved |
| `null` | `cjson` decodes to `cjson.null`, which encodes as `null` (C library, not visible here) | expected preserved |
| numbers | `globalpatches.lua:21` `encode_number_precision(constants.CJSON_MAX_PRECISION)`, `constants.lua:103` = 16 | `1.0` -> `1`; integers above 2^53 lose precision |
| key order, whitespace, escapes | Lua tables are unordered; `/` may become `\/` | bytes differ, value equal |
| `false` | `store:false` is a normal value in the copy at `normalize-request.lua:42-46` | preserved |

Comparison rule: `json.dumps(json.loads(upstream), sort_keys=True) == json.dumps(expected, sort_keys=True)`, where `expected` = sent body + `stream: false` if absent + `model` = configured name. This separates `{}`/`[]`, `null`/absent, `false`/`0`, `1`/`1.0`. Do not send floats such as `1.0`, or expect them as integers. Compare the WHOLE body: any other added or dropped key is then seen.

### Settings that could change a result

| Setting | file:line | Default | Effect |
|---|---|---|---|
| route `response_buffering` | `db/schema/entities/routes.lua:176`; `runloop/handler.lua:1379-1380` `exec("@unbuffered_response")`; `templates/nginx_kong.lua:182` vs `:292` | `true` | item 1 |
| `response_streaming` | `plugins/ai-proxy/schema.lua:9-15` | `"allow"` | `deny` -> 400 on stream (`normalize-request.lua:139-140`); `always` forces stream and runs after buffering was already chosen. Keep `allow` |
| `max_request_body_size` | `schema.lua:17-22` | `8 * 1024` | every row (body part owns the value) |
| `model_name_header` | `schema.lua:23-25` | `true` | `X-Kong-LLM-Model` only |
| `llm_format` | `schema.lua:26-32` | `"openai"` | `bedrock`/`gemini` not allowed with openai (`schema.lua:49-63`) |
| `logging.log_statistics` / `log_payloads` | `llm/schemas/init.lua:224-233` | `false` / `false` | logs only; client bytes unchanged. `log_payloads` puts prompts in logs: keep off |
| `model.options.max_tokens/temperature/top_p/top_k` | `llm/schemas/init.lua:128-156` | unset | would OVERRIDE the request (`shared.lua:216-221`). Do not set |
| `auth.allow_override` | `llm/schemas/init.lua:114-118` | `false` | client `Authorization` is replaced |

### Items: prediction, check, false pass, guard

Common rules for `run.sh`: the client is a raw HTTP client (stdlib `http.client`), never the OpenAI SDK (it can hide or reshape fields); it sends the exact 12.4 body shape (`12-ai-system.md:89-116`) plus `prompt_cache_options` and `prompt_cache_breakpoint` (`:118`); the stub records raw bytes, path and headers per request and is reset before each check; a check with no recorded request is FAIL; keep the body under 8 KiB or set `max_request_body_size`; first assert status 200 and `X-Kong-LLM-Model: openai/<model>`.

1. SSE not buffered. Prediction: unsettled; `@unbuffered_response` (route `response_buffering: false`) is expected to stream, the default route may hold small frames in nginx buffers.
   - Check: stream request; stub sends N>=4 events 500 ms apart, `\n\n` framed, chunked; client stamps each `data:` line with its own monotonic clock. PASS if first-to-last arrival spread is at least 0.8 x (N-1) x 0.5 s. Run on the default route and on `response_buffering: false`; record both.
   - False pass: a large stream fills the nginx buffer and flushes early; a stub `X-Accel-Buffering: no` header disables buffering; container and host clocks differ; `read()` in the client would give a false FAIL.
   - Guard: whole stream under 2 KiB; stub sends no `X-Accel-Buffering`; client clock only; use `read1`/`readline`.
2. `response_format`. Prediction: unchanged value (`normalize-request.lua:42-45`).
   - Check: canonical whole-body comparison, including the nested strict schema with `additionalProperties:false`, `required` arrays and `enum`. Add `metadata: {}` and one empty array to a second request.
   - False pass: comparing only that the key exists; comparing with the body Kong logged instead of the stub's record.
   - Guard: whole-body compare against stub bytes; control request with `top_k` must arrive WITHOUT `top_k` (`openai.lua:24`), proving the comparison sees a real change.
3. `reasoning_effort`. Prediction: `"none"` as sent. Check: same comparison; send string `"none"`. False pass: stale record from an earlier request, or a configured default equal to the sent value. Guard: reset the record; also send `"low"` once; no `model.options` besides `upstream_url`.
4. `stream_options` and usage chunk. Prediction: request unchanged; client gets the final chunk with `choices: []` and `usage`, then `data: [DONE]` with no blank line.
   - Check: the client's ordered list of `data:` payloads equals the stub's list exactly (string equality), usage chunk once, `[DONE]` present in raw bytes. Parse by lines, and separately record whether the bytes end `data: [DONE]` with or without `\n\n`.
   - False pass: searching for "usage" anywhere (every chunk may carry `"usage": null`); a stub that sends usage without being asked; duplicates hidden by a set or "contains" test.
   - Guard: stub emits the usage chunk only when `stream_options.include_usage` is true; exact ordered list with distinctive token numbers. Also run once with a stub that splits one `data:` line across two writes with a pause.
5. `store:false`. Prediction: arrives as JSON `false`. Check: `recorded["store"] is False`, plus whole-body compare. False pass: `not recorded.get("store")` is true when the key was dropped. Guard: identity test `is False`.
6. `x-ratelimit-*`. Prediction: all six reach the client, streamed and not (no `ratelimit` match in `llm/`, `init.lua`, `runloop/handler.lua`; buffered path copies headers at `init.lua:1551`).
   - Check: six distinct stub values; assert each by name and value, one PASS/FAIL line each, on a streamed and a non-streamed reply.
   - False pass: Kong's own rate-limiting plugin emits `X-RateLimit-*` names; one value reused; prefix count.
   - Guard: no rate-limiting plugin in `kong.yml`; improbable unique numbers per header.
7. Prompt cache fields. Prediction: both unchanged; `prompt_cache_breakpoint` stays on the last content part of the system message (`messages` is the same table, `normalize-request.lua:48`). The system `content` must then be an array of parts, not the string shown in `12-ai-system.md:98`.
   - Check: `recorded["prompt_cache_options"] == {"mode":"explicit"}` and `recorded["messages"][0]["content"][-1]["prompt_cache_breakpoint"] == {"mode":"explicit"}`, separate rows, plus whole-body compare.
   - False pass: substring search for `explicit` satisfied by the other field. Guard: check by exact path.
8. `cache_write_tokens`. Prediction: present with the stub value in both modes.
   - Check: non-stream `body["usage"]["prompt_tokens_details"]["cache_write_tokens"] == 4321`; stream: same path in the usage chunk. Run non-stream once with `Accept-Encoding: identity` and once with `gzip` (client decompresses), stub gzipping the JSON when asked: both paths exist in the code.
   - False pass: regex for the key; only one mode tested; client reads the stub directly.
   - Guard: exact path and value; separate row per mode; require `X-Kong-LLM-Model` on the reply.
9. `upstream_url`. Prediction: stub receives `POST <path of upstream_url>`; `Host` = stub host.
   - Check: `upstream_url: http://<stub>:<port>/stub-marker/v1/chat/completions`, client calls `/llm/answer`; stub must record exactly `/stub-marker/v1/chat/completions` and `Authorization: Bearer <dummy>`; the Service `url` points to an unresolvable host.
   - False pass: the Service URL points at the stub too, so the stub is reached without `upstream_url`. Guard: dummy Service URL; unique path marker.
10. Body `model`. Record only.

| Case | Status | Body / upstream | Source |
|---|---|---|---|
| absent | 200 | upstream gets configured name | `normalize-request.lua:100-107` skip; `openai.lua:22` |
| equal | 200 | same | `:108` false |
| different | 400 | `{"error":{"message":"cannot use own model - must be: <configured>"}}`, stub gets nothing | `:107-109`; `bail` `:33` |
| absent in body and config | 400 | `{"error":{"message":"model parameter not found in request, nor in gateway configuration"}}` | `:114-115` (needs a second route with no `model.name`; `llm/schemas/init.lua:210-213` allows it) |
| extra: `""` or a number | 200 | replaced by configured name | `:107` `type == "string" and ~= ""` |

   - False pass: a 400 from another cause (size, bad messages) counted as "different". Guard: assert the exact message and that the stub recorded nothing.
   - `preserve` (other part): the check at `:99-111` also runs there; `:114` exempts it.

## For the plan

- `kong.yml`: chat route with `response_buffering: false` (plus a default twin for the item 1 measurement); `config.route_type: llm/v1/chat`, `model.provider: openai`, `model.name`, `model.options.upstream_url` with explicit port and full path (port defaults to 443 even for http, `openai.lua:219`), `auth.header_name/header_value`; a dummy `service.url` (a route with no service gets 503, `init.lua:1219-1230`).
- `upstream_url` is `typedefs.url` (`llm/schemas/init.lua:184`, `db/schema/typedefs.lua:331-335`), not `referenceable`: a `{vault://env/...}` there will not resolve; `run.sh` must render `OPENAI_UPSTREAM_URL` into the config.
- Stub: chunked SSE, `\n\n` only, never gzip the SSE (see Unverified), echo `model`.
- Product (E2-T5/T7) traps: the SSE reader must accept a final `data: [DONE]` with no blank line; SSE `event:` names, `id:` and comment keep-alives do not survive; send `model` equal to the route's model or omit it.
- Error replies: Kong asks upstream for gzip (`openai.lua:186`) but only rewrites 200 bodies, while `parse-json-response.lua:22-28` inflates any status. For an identity client and a gzipped 429/5xx, the upstream `Content-Length` would remain on the inflated body (truncation risk). Worth one extra probe: stub returns a gzipped 429, client sends `Accept-Encoding: identity`.

## Decisions

- Compare parsed, canonicalised JSON of the whole body, not bytes (key order is not kept).
- Measure item 1 on both buffering settings; the product route uses `response_buffering: false` unless the default also passes.

## Unverified

- Whether nginx holds small SSE frames with `proxy_buffering on`: nginx C behaviour, not in the Lua.
- What happens if the upstream gzips SSE: `inflate_gzip` runs per chunk (`parse-sse-chunk.lua:31-32`) and `Content-Encoding` is not cleared (`normalize-response-header.lua:20-27`). Whether OpenAI gzips SSE is unknown; needs a live check.
- Whether nginx/OpenResty sends empty non-final chunks to body_filter (decides the duplicate-frame risk), or data together with eof (decides the drop risk).
- Encoding of empty arrays, `null` and `/` by the cjson C library; the whole-body comparison settles it.
- Unset `model.options` fields are assumed nil, not `ngx.null`, at run time; if not, `"temperature": null` would be added and the whole-body comparison would show it.
- Route with no `model.name`: the schema allows it, not loaded here.
- Real OpenAI behaviour (accepts the fields, header names, `cache_write_tokens`): no key.
