# E2-T1 S-K1: preserve route, body limit, custom plugin, vault reference (Kong 3.9.5 source)

All paths below are under `kong395/kong/` (Lua copied from `kong:3.9.5`). Nothing was run. Everything is a prediction from source.

## Answer

| | Prediction |
|---|---|
| (a) preserve + `/v1/embeddings` | Works. Body forwarded byte for byte, method and query kept, key header set by Kong. **Trap:** with `upstream_url` set, `upstream_path` is ignored (URL path wins); with `upstream_url` and no `upstream_path`, the client path (`/llm/embeddings`) is used. **Trap:** `model.name` is optional in the schema, but without it a request with no `model` gets a 500. Set it. |
| (b) body limit | `max_request_body_size` default is 8192. It is checked **only when nginx spilled the body to a temp file**. Over it: **400**, not 413. It is not a hard cap: with a 1m buffer, Content-Length bodies up to about 1.31 MB stay in memory and pass (nginx C, see Unverified). Hard 1 MiB cap needs `KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE=1m` (413). |
| (c) `s-k1-hello` | Loads. Use PRIORITY 760 (below ai-proxy 770), read `ngx.arg[1]`, never `kong.response.get_raw_body()` (it swallows chunks = buffers the stream). |
| (d) vault | `auth.header_value` is referenceable. `{vault://env/s-k1-auth-header}` reads `S_K1_AUTH_HEADER`. Unresolved: request still goes upstream with an empty/absent header (fail open). **The D4 `request-transformer` fallback cannot use a vault reference.** |

## Evidence

### (a) preserve
Path selection, `llm/drivers/openai.lua:201-209`:
```
if (model.options and model.options.upstream_url) then
  parsed_url = socket_url.parse(model.options.upstream_url)
else
  parsed_url = socket_url.parse(ai_shared.upstream_url_format[DRIVER_NAME])
  parsed_url.path = (model.options and model.options.upstream_path) or (...operation_map...) or "/"
```
`llm/drivers/shared.lua:1040-1047`:
```
if conf.route_type == "preserve" then
  if model.options and model.options.upstream_path then return end
  parsed_url.path = kong.request.get_path()
```
Resulting matrix:

| `upstream_url` | `upstream_path` | path sent |
|---|---|---|
| unset | `/v1/embeddings` | `https://api.openai.com:443/v1/embeddings` (production) |
| `http://stub:8080/v1/embeddings` | set | the URL's path |
| `http://stub:8080` | set | `/` (broken) |
| set | unset | client path `/llm/embeddings` (broken) |

- Port: `openai.lua:219` `set_target(parsed_url.host, (tonumber(parsed_url.port) or 443))`. An `http://` stub URL needs an explicit port.
- Body unchanged: `normalize-request.lua:189-190` `if route_type ~= "preserve" then kong.service.request.set_body(...)`. No prompt validation (`:85-87`), no format check (`llm/init.lua:68-70`).
- Method: `configure_request` (`openai.lua:192-244`) sets only path, scheme, target, auth header/query. No `set_method`.
- Key: `openai.lua:227-231`; `allow_override=false` (default, `llm/schemas/init.lua:114-118`) overwrites a client `Authorization`.
- Side effect: `openai.lua:186` sets upstream `Accept-Encoding: gzip, identity`.
- Body must be JSON with a JSON content type: `normalize-request.lua:79-80` 400 `content-type header does not match request body, or bad JSON formatting`.
- `model.name` not required: `llm/schemas/init.lua:210-213` `required = false`.
- `model` different from configured (both route types): `normalize-request.lua:107-110` 400 `{"error":{"message":"cannot use own model - must be: <name>"}}`.
- `model` absent: chat injects the configured one (`openai.lua:22` `request_table.model = model_info.name or request_table.model`). Preserve forwards the body without `model` (the upstream decides; a lenient stub returns 200).
- No `model.name` and no body `model` on preserve: upstream is called, then `normalize-json-response.lua:86-88` `assert(model_t and model_t.name, "model name is missing")` (`model_name_header` default true, `plugins/ai-proxy/schema.lua:23-25`) gives a 500.
- Response: a non-streamed request is buffered (`normalize-request.lua:146-149` `enable_buffering()`), expected for embeddings.

### (b) body size
- `plugins/ai-proxy/schema.lua:17-22`: `type = "integer", default = 8 * 1024, gt = 0`. Value is bytes, so 1 MB = `1048576`.
- `parse-request.lua:41`: `kong.request.get_body(content_type, nil, conf.max_request_body_size)`; the error is dropped, then `:44-49` falls through, then `normalize-request.lua:79-80` gives the 400 above.
- `pdk/request.lua:719-738`: `local body = get_body_data(); if not body then local body_file = get_body_file() ...`; `if max_allowed_file_size > 0 and size > max_allowed_file_size then return nil, ("request body file too big...`. So: in memory = no check; comparison is `>` (inclusive limit: 1048576 passes, 1048577 fails when on disk).
- Buffer: `templates/kong_defaults.lua:91` `nginx_http_client_body_buffer_size = 8k`; env `KONG_NGINX_HTTP_CLIENT_BODY_BUFFER_SIZE` (`1m` = 1048576). Max body: `:90` `nginx_http_client_max_body_size = 0` (unlimited); env `KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE`. Injected into `http {}` by `templates/nginx_kong.lua:41-44` (prefix rule `conf_loader/constants.lua:125-126`). Do not use `KONG_CLIENT_BODY_BUFFER_SIZE` (`kong_defaults.lua:117`): no use of it found in `conf_loader` or the nginx template.
- Over `client_max_body_size`: nginx 413, routed by `nginx_kong.lua:100` `error_page ... 413 ... /kong_error_handler;`; message `error_handlers.lua:20` `[413] = "Payload too large"`, body `{"message":"Payload too large","request_id":"..."}` with `Accept: application/json` (`tools/http.lua:411-412`), plain text otherwise.
- nginx 1.25.3 `ngx_http_request_body.c` (web, not Kong Lua): `size = clcf->client_body_buffer_size; size += size >> 2; ... if (!r->headers_in.chunked && rb->rest < size) { size = (ssize_t) rb->rest; ... rb->buf = ngx_create_temp_buf(r->pool, size);` https://raw.githubusercontent.com/nginx/nginx/release-1.25.3/src/http/ngx_http_request_body.c

Outcomes with `buffer=1m`, `max_request_body_size=1048576`, `client_max_body_size=0`:

| body | result |
|---|---|
| <= 1048576 | 200 |
| 1048577 to ~1310720 (+ preread), Content-Length | 200 (limit skipped) |
| 1048577+, chunked | 400 ai-proxy message |
| 1500000+, Content-Length | 400 ai-proxy message |
| over plugin limit but under buffer (e.g. limit 8192, buffer 1m) | 200 |
| over buffer but under plugin limit (e.g. buffer 8k, limit 1m) | read from file, 200 |
| over `client_max_body_size` (when set) | 413 nginx/Kong message |

With nothing set (8k buffer, 8192 limit): bodies up to about 10 KB + preread pass, larger get 400. Record "default 8192 bytes; 400".

With `client_max_body_size=1m` added: <= 1048576 gives 200, larger gives 413, and the plugin's 400 is never reached. This is the only exact cap. It also applies to the fallback route, which has no plugin limit at all.

### (c) custom plugin
- Module name keeps hyphens: `db/dao/plugins.lua:162` `"kong.plugins." .. plugin .. ".handler"`; `db/schema/plugin_loader.lua:17` same for `.schema`.
- `plugins.lua:184-197`: integer `PRIORITY` and `"x.y.z"` `VERSION` are both required.
- `KONG_PLUGINS=bundled,s-k1-hello`: `conf_loader/init.lua:818-826`.
- Path: `templates/nginx_kong.lua:6` `lua_package_path '${{LUA_PACKAGE_PATH}};;';`. Mount `backend/scripts/spikes/s_k1/plugins` at `/opt/s-k1:ro`, set `KONG_LUA_PACKAGE_PATH=/opt/s-k1/?.lua;;` so the file is `/opt/s-k1/kong/plugins/s-k1-hello/handler.lua`.
- Order: `plugins/ai-proxy/handler.lua:4` `PRIORITY = 770`; sort is descending (`plugins.lua:368` `return prio_a > prio_b`). At 760 the plugin runs after ai-proxy and sees what ai-proxy wrote into `ngx.arg[1]`.
- What ai-proxy writes (chat, stream): `normalize-sse-chunk.lua:90-93` `"data: " .. formatted .. "\n\n"` per event, decompressed (`parse-sse-chunk.lua:31-33`), put in `ngx.arg[1]` at `:135-136`. On the eof call it sets `ngx.arg[1] = nil` (`:191`). On preserve, ai-proxy leaves chunks untouched (`:214`), so the plugin sees raw upstream bytes.
- `[DONE]` gets no trailing blank line (`normalize-sse-chunk.lua:93`). This matters to the SSE part's client parser.
- Split events: ai-proxy rejoins truncated lines (`llm/drivers/shared.lua:519-535`). Keep a tail buffer anyway; it is needed on routes without ai-proxy.
- Why not the PDK: `pdk/response.lua:591-604` returns nil and sets `arg[1] = nil` until eof. That holds the whole stream.
- Logging: `kong_defaults.lua:3` `log_level = notice`, so use `kong.log.notice` (info is dropped).

`handler.lua`:
```lua
local cjson = require("cjson.safe")

local Handler = { PRIORITY = 760, VERSION = "0.1.0" }

function Handler:body_filter(_)
  local chunk = ngx.arg[1]            -- read only: never assign ngx.arg, never get_raw_body
  if not chunk or chunk == "" then return end
  local buf = (kong.ctx.plugin.tail or "") .. chunk
  for line in buf:gmatch("([^\n]*)\n") do
    local data = line:match("^data:%s*(.-)\r?$")
    local obj = data and cjson.decode(data)
    local u = type(obj) == "table" and obj.usage
    if type(u) == "table" then       -- "usage": null decodes to a truthy userdata
      local d = type(u.prompt_tokens_details) == "table" and u.prompt_tokens_details or {}
      kong.log.notice("s-k1 usage prompt_tokens=", u.prompt_tokens,
        " completion_tokens=", u.completion_tokens,
        " cache_write_tokens=", d.cache_write_tokens)
    end
  end
  kong.ctx.plugin.tail = buf:match("[^\n]*$")
end

return Handler
```
`schema.lua`:
```lua
local typedefs = require "kong.db.schema.typedefs"
return {
  name = "s-k1-hello",
  fields = {
    { protocols = typedefs.protocols_http },
    { config = { type = "record", fields = {
      { log_prefix = { type = "string", default = "s-k1" } },
    } } },
  },
}
```
(`log_prefix` is unused; it only avoids an untested empty record. Field shape per `db/schema/metaschema.lua:247-256` and `:998-1009`.)

### (d) vault
- `llm/schemas/init.lua:64-69`: `header_value ... referenceable = true`.
- `vaults/env/init.lua:47` `resource = upper(gsub(resource, "-", "_"))`, `:53` `return ENV[resource]`. So `{vault://env/s-k1-auth-header}` and `{vault://env/s_k1_auth_header}` both read `S_K1_AUTH_HEADER`. No `KONG_` prefix (avoid it: `KONG_*` vars are read as config). The value is `Bearer <key>`. Env is read once at init (`:21-37`), so a change needs a restart.
- `vaults = bundled` by default (`kong_defaults.lua:14`), includes `env`.
- DB-less resolve: `db/schema/init.lua:1933-1937` collects `$refs` on select; `runloop/plugins_iterator.lua:388` `kong.vault.update(cfg)` per request.
- Unresolved: `db/schema/init.lua:1695-1702` logs `unable to resolve reference` and returns `""`; `pdk/vault.lua:950-953` warns `error updating secret reference` and sets `value or ""`. `openai.lua:227-231` then sets the header to `""` (truthy in Lua). The request is still proxied.
- `request-transformer` `add.headers` elements are not `referenceable` (`plugins/request-transformer/schema.lua:83-88`), and `"Authorization:{vault://...}"` does not start with `{vault://` (`pdk/vault.lua:79-90`). Its templates cannot read env either (`access.lua:509-523` exposes only `headers`, `query_params`, `uri_captures`, `shared`).

## For the plan

### `kong.yml` (stub form)
```yaml
_format_version: "3.0"
services:
  - name: llm-answer
    url: http://localhost:32000        # dummy; ai-proxy sets the target
    retries: 0
    read_timeout: 65000
    write_timeout: 65000
    routes:
      - name: llm-answer
        paths: ["/llm/answer"]
        methods: ["POST"]
        response_buffering: false
        plugins:
          - name: ai-proxy
            config:
              route_type: llm/v1/chat
              max_request_body_size: 1048576
              auth:
                header_name: Authorization
                header_value: "{vault://env/s-k1-auth-header}"
              model:
                provider: openai
                name: gpt-6.1-terra
                options:
                  upstream_url: http://s-k1-stub:8080/v1/chat/completions
          - name: s-k1-hello
  - name: llm-embeddings
    url: http://localhost:32000
    retries: 0
    read_timeout: 65000
    write_timeout: 65000
    routes:
      - name: llm-embeddings
        paths: ["/llm/embeddings"]
        methods: ["POST"]
        response_buffering: false
        plugins:
          - name: ai-proxy
            config:
              route_type: preserve
              max_request_body_size: 1048576
              auth:
                header_name: Authorization
                header_value: "{vault://env/s-k1-auth-header}"
              model:
                provider: openai
                name: text-embedding-3-small
                options:
                  upstream_path: /v1/embeddings
                  upstream_url: http://s-k1-stub:8080/v1/embeddings
```
Schema check: `_format_version` `db/schema/others/declarative_config.lua:254`; `url`, `retries`, timeouts `db/schema/entities/services.lua:33-42,75-106`; `response_buffering` `entities/routes.lua:176`; `route_type` `llm/schemas/init.lua:248-253`; `auth`, `model.options.upstream_url/upstream_path` `:55-69,184-192`; `max_request_body_size` `plugins/ai-proxy/schema.lua:17`. `logging` may be omitted (defaults). Timeouts and `response_buffering=false` follow arch 06 line 109. Production drops the two `upstream_url` lines. `upstream_url` is not referenceable and DB-less YAML has no env interpolation, so `OPENAI_UPSTREAM_URL` must be rendered in.

### Kong container env
```
KONG_DATABASE=off
KONG_DECLARATIVE_CONFIG=/kong/kong.yml
KONG_PLUGINS=bundled,s-k1-hello
KONG_LUA_PACKAGE_PATH=/opt/s-k1/?.lua;;
KONG_NGINX_HTTP_CLIENT_BODY_BUFFER_SIZE=1m
KONG_PROXY_ERROR_LOG=/dev/stderr
S_K1_AUTH_HEADER=Bearer <random per run>
```
Kong and stub on one user-defined docker network (stub name `s-k1-stub`).

### Fallback (D4), separate file, embeddings and chat
```yaml
_format_version: "3.0"
services:
  - name: llm-embeddings
    url: http://s-k1-stub:8080/v1/embeddings      # prod: https://api.openai.com:443/v1/embeddings
    retries: 0
    read_timeout: 65000
    write_timeout: 65000
    routes:
      - name: llm-embeddings
        paths: ["/llm/embeddings"]
        methods: ["POST"]
        strip_path: true
        response_buffering: false
        plugins:
          - name: request-transformer
            config:
              remove:
                headers: ["Authorization"]
              add:
                headers: ["Authorization:__OPENAI_AUTH_HEADER__"]
  - name: llm-answer
    url: http://s-k1-stub:8080/v1/chat/completions   # prod: https://api.openai.com:443/v1/chat/completions
    retries: 0
    read_timeout: 65000
    write_timeout: 65000
    routes:
      - name: llm-answer
        paths: ["/llm/answer"]
        methods: ["POST"]
        strip_path: true
        response_buffering: false
        plugins:
          - name: request-transformer
            config:
              remove:
                headers: ["Authorization"]
              add:
                headers: ["Authorization:__OPENAI_AUTH_HEADER__"]
```
`__OPENAI_AUTH_HEADER__` must be replaced by the container start script, so the **rendered file holds the key** (inside Kong only). Remove runs before add (`access.lua:169-208`), and headers are cleared before set (`:227-231`). The fallback loses model pinning and the plugin body limit; set `client_max_body_size=1m`.

To keep the key out of the file, the alternative (a deviation from D4's wording) is the bundled `pre-function` plugin, whose sandbox exposes the full PDK (`plugins/pre-function/_handler.lua:15-20`):
```yaml
- name: pre-function
  config:
    access:
      - 'kong.service.request.set_header("Authorization", kong.vault.get("{vault://env/s-k1-auth-header}") or "")'
```

### Checks for `run.sh`

| row | check | false pass | guard |
|---|---|---|---|
| preserve | POST a body with odd spacing and key order plus an unknown field; stub's recorded raw bytes `cmp` equal; path `/v1/embeddings`; method POST; `Authorization` equals the run's random value; 200 | Stub URL carries the path, so `upstream_path` is never proven. A stub that answers any path passes. JSON-equal hides re-serialisation | Stub 404s other paths; compare raw bytes; client sends a wrong `Authorization`. To prove `upstream_path`: second config without `upstream_url`, stub with network alias `api.openai.com`, Kong env `OPENAI_TEST_PORT=8080` (`shared.lua:55,93`) |
| body size | default config (no limit, 8k buffer): 4k, 9k, 20k, 1.1M. Then 1m config: 1048576, 1048577, 1500000 (Content-Length) and 1048577 chunked. Record status and body | Any non-200 read as "limit works"; a single 1 MB + 1 probe returns 200 and looks like no limit; a 400 for bad JSON | Valid JSON of exact byte length (`--data-binary @file`); match 400 `content-type header does not match` vs 413 `Payload too large`; stub request count does not move on a rejection; small body must be 200 |
| plugin | stream with unique token numbers; `docker logs kong 2>&1 \| grep 's-k1 usage prompt_tokens=1234'`; stub splits the usage event mid-line across two writes | Plugin buffers the stream and still logs; numbers matched from another log line; only the whole-event path tested | First-chunk-before-last-sent timing check runs on this same route with the plugin attached; grep the exact prefix and all three numbers; no `[s-k1-hello]` `[error]` lines; non-zero `cache_write_tokens` |
| vault | stub sees `Bearer <random>`; `grep -c '{vault://env/s-k1-auth-header}' kong.yml` > 0 and `! grep -F <random> kong.yml`; negative run without the env var: stub sees no or empty `Authorization`, Kong log has `unable to resolve reference` | Client's own header reaches the stub; literal key in yml; old container still running | Client sends no real key (or a different one); random value per run; negative run |
| model absent/differs | per route: no `model`, wrong `model`; record status and body | Stub returns 200 for anything | Record the stub-received body too. Expected: chat absent = 200 with injected name; preserve absent = 200, no `model` upstream; wrong = 400 on both, stub not called |

## Decisions
- PRIORITY 760: sees ai-proxy's decompressed, whole-event chunks.
- `model.name` set on the embeddings route (avoids the 500).
- Recommend for the boss: add `client_max_body_size 1m` if arch 6.5 "1 MB" is meant as a cap. The ticket's row ("max_request_body_size 1 MB and a 1 MB body buffer") will let 1048577 through with Content-Length, so it must not be marked as an exact cap.

## Unverified
- Nothing was run.
- The nginx in-memory threshold comes from nginx 1.25.3 source; the nginx version inside `kong:3.9.5` was not checked. The exact edge (~1310720 + preread) needs the run. That `client_max_body_size` rejects before plugins run is standard nginx behaviour, not read here.
- Whether an empty header value reaches the upstream as empty or is dropped.
- Upstream TLS verification, SNI and Host header against real `api.openai.com` with a dummy service URL (no live call possible).
- Whether the image already sends the error log to stderr (set explicitly above).
- A data chunk arriving together with eof would be dropped by `normalize-sse-chunk.lua:191`; not expected with chunked SSE.
- Model names are taken from arch 6.5, not checked against OpenAI.
