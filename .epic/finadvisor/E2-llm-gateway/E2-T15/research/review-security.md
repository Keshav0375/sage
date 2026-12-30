verdict: PASS
sha: b4b1bbce8b1e9bac929b1fa77c2a109656a46cd7

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | kong/plugins/langfuse-tracer/handler.lua:38, :171; backend/src/observability/logging.py:42 | The api takes the client's `X-Request-Id` unchecked. Values matching `[A-Za-z0-9._:-]{1,128}` now also leave to Langfuse. | A signed-in client that sends `X-Request-Id: what.is.my.fee` sees that string in Langfuse metadata. Only its own text, only if it chooses to. The api log and ledger already stored it; the outbound copy is new. | In the api, keep a client id only if it parses as a UUID, else make one (ticket that owns the API edge). |

No blocker or fix. No question, passage or answer text, and no key, left in any probe.

## Checked and fine

Text paths ("before" = allowed before this diff)

| Path | Evidence | Before |
|---|---|---|
| Queue record | handler.lua:181-189 encodes ids, times, status and `attr` values. Attrs are config `model`/`route`, numbers through `num()` (:149-150), status, and three pattern-checked headers. `ctx.buf` is only read by `usage_of`, and only numbers are taken from it. | no queue |
| OTLP body | handler.lua:99-101 sends only queue entries. Live, `?q=zqQUERY`, `Referer`, `X-Request-Id`, bad prompt version, bad `traceparent`, body, malformed bodies and wrong model: only `zqRID` and `zqTENANT` (the two valid X-FA values) were in the bodies. Suite `no_text_exported`: ok. | no export |
| Kong log, lines from the plugin and queue.lua | Live at info with hang mode and a probe copy with `max_entries=3`: `queue full`, `queue at 80%`, `export failed: no response` and `langfuse_drop reason=queue_full count=6` appeared. `grep zq` of the log: 0 hits. queue.lua:337 prints only the fixed strings of handler.lua:105, :112, :123. | no plugin |
| Request line and query on lines logged in a request | Log-phase lines end `while logging request, client: <ip>`, with no request line or query. A forced `body_filter` error in a copy, with `?q=zqQUERY` and `Referer`, logged `... while reading response header from upstream, client: <ip>`; 0 `zq` hits. Upstream refused (502) with the same markers: 0 hits. | yes (no change seen) |
| Lua error messages | `log` and `body_filter` are under `pcall` with fixed lines (handler.lua:71-73, :194-196). `access` (:32-49) passes only header names to the PDK. resty.http's error value is never used (:98-105). | no plugin |
| Entrypoint output | entrypoint.sh:84, :86, :107 print variable names only. The bypass table below shows no value in any output. | refusals of values: yes |
| `X-FA-Request-Id` | Pattern on both sides (transport.py:30, :70; handler.lua:38). See the note. | header new; id already in api log and ledger |
| `X-Request-Id` through the api | logging.py:42 to transport.py:62 to Langfuse; same note. Spaces, newlines, non-ASCII and more than 128 characters are dropped. | accepted and logged: yes. Outbound: no |
| `X-FA-Prompt-Version` | Sent from the server-side `GatewayRequest.prompt_version` (gateway.py:72), answer and degrade only. | new |
| `X-FA-Tenant-Hash` | `user_hash(str(tenant_id))`, 16 hex (tracing.py:213-215), as the arch specifies. | new |
| `traceparent` | handler.lua takes only 32-hex and 16-hex ids. Nothing in backend/src binds it today (grep). It also reaches the upstream with those ids only. | new, unbound |
| `X-FA-*` to OpenAI | handler.lua:35-37 reads all headers and clears them. Suite `headers_stripped` (keys set and unset) and `sample_flag`: ok. | headers did not exist |

Key paths

| Key / path | Evidence |
|---|---|
| `OPENAI_API_KEY` | 0 hits in the live Kong logs, the suite output and entrypoint output. The plugin never reads it. Rendered config holds it as before (D11). |
| `KONG_LLM_API_KEY` | 0 hits in the same outputs. `apikey` is not in any queue entry (handler.lua keeps only `^x[-_]fa[-_]` headers and `traceparent`). |
| `LANGFUSE_SECRET_KEY` | 0 hits in Kong logs. `grep -c demo-langfuse /tmp/kong.yml` = 0 (vault references, entrypoint.sh:88). `.kong_env` holds only `plugins = bundled,langfuse-tracer`. |
| Basic header | Built only at handler.lua:104. 0 hits for `Basic ` or its base64 in the live log. resty/http.lua:129, :746 logs the request only if `DEBUG`, which is `false`. |
| resty.http redirects and errors | No redirect handling in resty/http.lua (grep "redirect": 0 lines); a 3xx is retried against the same host (handler.lua:112). The error value is discarded. |
| Rendered config | 0 `demo-langfuse` hits for every host case below. File written under `umask 077`. |
| CI logs | ci-kong.yml job `kong-plugin` uses no secret, demo values only, pinned checkout. Suite output: 0 demo-key hits. |

Entrypoint refusals (`render` mode, demo values, image built from a copy)

| Input | Result | What Kong's conf_loader reads for a name let through |
|---|---|---|
| `KONG_LOG_LEVEL_FILE`, `kong_log_level_file` | refused | - |
| `KONG_PROXY_ERROR_LOG`, `..._FILE`, `Kong_Admin_Error_Log`, `kong_nginx_http_error_log`, `KONG_NGINX_STREAM_ERROR_LOG`, newline value | refused | - |
| Exception value with two spaces, tab, trailing space, newline; lowercase exception name | refused | - |
| `KONG_NGINX_LOCATION_ERROR_LOG=logs/error.log crit` exact | allowed | `error_log logs/error.log crit` in location; no debug |
| `kong_log_level=debug`, `Kong_Log_Level=debug` | allowed | Nothing: `kong prepare` gives `log_level = notice` and no debug `error_log`. Not a bypass. |
| `KONG_LOG_LEVEL` = `debug`, `DEBUG`, `info\ndebug` | refused | - |
| `LANGFUSE_HOST` with userinfo, path, query, fragment, newline (middle or in port), `__`, `\|`, `&`, `\n` text, quote, `//`, empty port, no host, `HTTPS://`, http without `OPENAI_UPSTREAM_URL` | export off, one line, no value, nothing rendered | - |
| `https://cloud.langfuse.com/`, `https://h:443`, `http://h` with `OPENAI_UPSTREAM_URL`, `https://169.254.169.254` | rendered as scheme, host, port | operator env only |

Other

- gitleaks 8.30.1, `--log-opts=origin/master..HEAD`: 2 commits, no leaks found.
- `tests/kong/check_langfuse_tracer.sh` in a copy (project fa-revsec, port 28200): rc 0, all seven cases ok.
- `config.py` `_langfuse_host_safe`: `hide_input_in_errors=True` (config.py:83) and fixed messages, so no URL or password is echoed.
- `transport.py:73` logs the exception class name only.
- Containers, network and the fa-revsec image were removed; the worktree was not changed (`git status --short` empty).

## Not checked

- Real Langfuse and real OpenAI: stubs only.
- A real 10000-entry queue overflow: reproduced with `max_entries=3` in a copy.
- `kong.log.err` in the `log` phase for `reason=internal` and `enqueue_failed`: not forced; fixed text, same log context as the measured queue lines.
- Backend unit tests: not run by this review.
- pip-audit, trivy: no lock file change; the Dockerfile only adds a COPY and a plugin name.
- amd64.
- `KONG_NGINX_*` debug injection and the export stop: already filed as follow-ups.
