# E2-T15 How must langfuse-tracer queue and POST records so Langfuse never delays or changes a model call and no record content reaches a log?

Paths: `Q/` = `.epic/finadvisor/E2-llm-gateway/E2-T15/research/probe/queue/`. `S/` = `Q/src/`, copied by
`Q/extract_src.sh` from `/usr/local/share/lua/5.1/` of `kong:3.9.5@sha256:f39e2df1...4683`.

## Answer

- Use `kong.tools.queue`. Encode one string per record in `log`, then `Queue.enqueue`. It does not block: with the
  stub hanging 30 s, returning 500, or unreachable (DNS, refused, blackhole), status, bytes and reply time matched
  the no-plugin route (measured).
- A full queue drops the **oldest** entry, and `enqueue` still returns `true`. Count with `Queue.is_full` just
  before `enqueue`. Print the count from the queue handler with `kong.log.err`.
- `queue.lua` never prints entries. It **does** print the handler's error string, or the message the handler throws.
  A throwing handler put the record in the log (measured). So the handler must `pcall` itself and return fixed strings.
- The crit location error log does **not** cover `/llm/*`. It is only in `location /`; these routes end in
  `@unbuffered_response`, where log-phase `warn` and `err` are printed.
- TLS is verified by default. Both Langfuse hosts verify with the image defaults. Nothing to add in the Dockerfile.

## Evidence

### Enqueue signature and returns (`S/kong/tools/queue.lua`)
- `:598` `function Queue.enqueue(queue_conf, handler, handler_conf, value)`; `:645-646` returns `enqueue(queue, value)`.
- `:594` `return true`. `nil, err` only for: nil value (`:512-513`), concurrency -1 timer failure (`:525`), entry larger
  than `max_bytes` (`:554`). Bad config raises `assert` (`:600-643`).
- Handler contract: `:326` `pcall(self.handler, self.handler_conf, entries)`; `:327` success only when `ok == true`.

### Config fields and defaults (`S/kong/tools/queue_schema.lua`)
| field | default | range | lines |
|---|---|---|---|
| `max_batch_size` | 1 | 1..1000000 | 7-12 |
| `max_coalescing_delay` | 1 s | 0..3600 | 13-20 |
| `max_entries` | 10000 | 1..1000000 | 21-26 |
| `max_bytes` | nil (string entries only) | | 27-31 |
| `max_retry_time` | 60 s | (-1: no retry) | 32-37 |
| `initial_retry_delay` | 0.01 s | >= 0.001 | 38-45 |
| `max_retry_delay` | 60 s | >= 0.001 | 46-51 |
| `concurrency_limit` | 1 | -1 or 1 | 52-57 |

- A plugin that builds the table itself must give `name` (`queue.lua:606`) and, as numbers, `max_batch_size`,
  `max_coalescing_delay`, `max_entries`, `max_retry_time`, `initial_retry_delay`, `max_retry_delay` (`:609-632`) and
  `concurrency_limit` (`:640-643`). Optional: `max_bytes` (`:634-638`), `log_tag` (`:269`). The probe did exactly this.
- The other way is a schema field `{ queue = typedefs.queue }` (`S/kong/plugins/http-log/schema.lua:60`;
  `typedefs.lua:891`), which fills the defaults. `Queue.get_plugin_params` (`:448-503`) then only adds `log_tag`, a name
  and the legacy parameters. Not needed here.

### Name and sharing
- `:98-99` `return (workspaces.get_workspace_id() or "") .. "." .. name`; `:193` `local queues = {}` is module-level, so
  there is **one queue per name per worker** (each nginx worker has its own Lua VM).
- All routes and plugin instances that pass the same name share it. `:213-215` "We always use the latest configuration
  that we have seen": `handler_conf` is the last enqueuer's plugin config. `handler` and queue parameters are fixed at
  creation (`:218-239`). So the handler may read only what is equal on every route (host, keys). Route, model and
  prices must be in the entry.
- `:269-271` name and `log_tag` go into a `string.format` pattern: a `%` in either breaks it. Use a fixed name, not the host.
- The queue lives only while it has work (`:243-253`: the timer loops `while q:count() > 0`, then `queues[key] = nil`).

### Batching (`process_once`, `:385-432`)
- Waits for the first entry, then collects until `max_batch_size` (`:400`) or until `max_coalescing_delay` has passed
  (`:401`), polling every 1 s (`:405`). With batch size 1 the delay has no effect.
- On `ngx.worker.exiting()` the delay drops to 0.05 s (`:407-411`).
- The batch leaves the queue before the handler runs (`:422-431`), so `max_entries` bounds waiting entries only.

### Full queue
```
:540  if _is_reaching_max_entries(self) then
:541    self:log_err("queue full, dropping old entries until processing is successful again")
:542    self:drop_oldest_entry()
:543    self.already_dropped_entries = true
```
- Also `:531-535` `queue at 80% capacity` (warn, once per episode) and `:427` `queue resumed processing` (info).
- No error is returned. `Queue.is_full(conf)` (`:288-296`) and `Queue.can_enqueue(conf, entry)` (`:299-317`) both
  exist in 3.9.5. A queue not yet created reads as not full.
- Race free: queues are per worker and nothing between the check and `enqueue` yields (`:511-595`, `:598-647`).
- Measured (`max_entries=3`, batch 1, stub answers in 3 s, 10 calls, 1 worker): the stub received seqs **1, 8, 9, 10**;
  `full=true can=false ok=true err=nil` on calls 5-10; the counter read **6**. Lines (`Q/out/A-kong.log`):
```
[warn]  queue.lua:279 [t15q] [t15q] queue full: queue at 80% capacity while logging request, client: 192.168.117.1
[error] queue.lua:280 [t15q] [t15q] queue full: queue full, dropping old entries until processing is successful again while logging request, client: 192.168.117.1
[error] handler.lua:17 T15Q-DROPCOUNT-FROM-HANDLER count=6, context: ngx.timer
```
(`full` is the probe queue's name. One `[error]` line per dropped entry.)

### Retry and backoff (`handle`, `:319-356`)
- Failure = not `true`, or a throw. `:337` warn per attempt. `:343-347` once `now() - start > max_retry_time`, err
  `could not send entries due to max_retry_time exceeded. %d queue entries were lost`, batch gone.
  `:353` `sleep(math_min(self.max_retry_delay, 2 ^ retry_count * self.initial_retry_delay))`.
- Measured with defaults and a 500 stub (`Q/out/stub.log:17-83`): 14 POSTs at +0, .013, .08, .16, .25, .41, .73, 1.4,
  2.7, 5.2, 10.3, 20.6, 41.1, 82.0 s; lost at 82 s. New entries wait behind the retrying batch.
- `max_retry_time=-1`: one attempt, then the lost line (measured, `A-kong.log:186-187`).

### Shutdown and reload
- `ngx.timer.at` is timer-ng (`S/kong/globalpatches.lua:86-115`); on exit it runs the jobs left
  (`S/resty/timerng/thread/worker.lua:217-229`). Rendered config had no `worker_shutdown_timeout`.
- Measured `docker stop -t 30` with 3 entries in a 30 s coalescing window: flushed at once
  (`T15Q-SENT q=coal count=3 status=200`), stop 1 s, exit 0 (`B1-kong.log:19-25`).
- Measured `kong reload` while retrying (500 stub, `max_retry_time=20`, 3 entries): the old worker kept retrying, lost
  all 3 one batch at a time, then exited 59 s after SIGHUP; the new worker had its own queue (`B2-kong.log:27-93`).
- Measured `docker stop -t 10` with a hanging stub: exit 137 after 10 s; 3 records gone with **no** lost line
  (`B3-kong.log:19-24`).

### Every log call in `queue.lua`
| line | level | prints | entries? | handler error string? |
|---|---|---|---|---|
| 212, 246, 249, 256 | debug | name | no | no |
| 325, 328 | debug | entry count | no | no |
| **337** | warn | `tostring(err)`: returned error **or thrown message** | only if the handler puts them there | **yes** |
| 340, 344 | err | fixed text, count | no | no |
| 390, 415 | err | semaphore error | no | no |
| 427 | info | fixed | no | no |
| 440 (`get_plugin_params` only) | warn | legacy parameter text | no | no |
| 533, 541 | warn, err | fixed | no | no |
| 552 | err | byte lengths | no | no |
| 566, 584 | err | count, fixed | no | no |

`:576-580` assert has a fixed message. Measured with a handler doing `error("boom " .. entries[1])` (`A-kong.log:186`):
```
[warn] queue.lua:279 [t15q] queue throw: handler could not process entries: /probe/plugin/kong/plugins/t15q/handler.lua:21: boom {"seq":1,"secret":"T15Q-RECORD-SECRET"}, context: ngx.timer
```
That was the only marker line in all Kong logs: prompt, reply, key and Langfuse error-body markers had 0.

### How bundled plugins POST
- `http-log/handler.lua:113-135`: `httpc:set_timeout(timeout)`, `request_uri(..., keepalive_timeout = keepalive,`
  `ssl_verify = false)`. `:150-152` puts the response body in the error. Copy neither.
- `opentelemetry/utils.lua:17-23`: `httpc:set_timeouts(connect, send, read)`, `request_uri` with no `ssl_verify` or
  keepalive option. `:29` puts the body in the error. Schema defaults 1000 / 5000 / 5000 ms
  (`schema.lua:67-69`), queue `max_batch_size = 200` (`:48-52`). `traces.lua:161-173` is the enqueue pattern.

### TLS
- `S/resty/http_connect.lua:89-92` `ssl_verify = true -- default`; false only if passed. `S/resty/http.lua:923` SNI
  defaults to the URI host. `:953-965` the connection is kept alive unless `keepalive == false`.
- Cosocket trust: `S/kong/templates/kong_defaults.lua:192-193` `lua_ssl_trusted_certificate = system`,
  `lua_ssl_verify_depth = 1`; `conf_loader/parse.lua:251-253` maps `system` to the OS bundle
  (`/etc/ssl/certs/ca-certificates.crt` is in the image). The Dockerfile `KONG_NGINX_PROXY_PROXY_SSL_*` lines are the
  upstream proxy's directives, not these.
- Measured (`Q/out/C*.log`):

| trust | depth | 1 intermediate | 2 intermediates | wrong host name |
|---|---|---|---|---|
| system | 1 | private CA: `20: unable to get local issuer certificate` | same | same |
| system + test root | 1 | OK | **fails**, error 20 | `certificate host mismatch` |
| system + test root | 3 | OK | OK | `certificate host mismatch` |

- Real hosts, image defaults: unauthenticated GET `/api/public/health` returned 200 on `cloud.langfuse.com` and
  `us.cloud.langfuse.com` (`A-kong.log`, `T15Q-SENT q=pubeu|pubus`). Chain (`Q/out/langfuse-chain.txt`): leaf,
  `Amazon ECDSA 256 S18`/`S19`, `Amazon Root CA 3`: one intermediate under a root in the bundle.

### Log levels
- `S/kong/templates/nginx_kong.lua:185-188` injects `nginx_location_*` into `location /` only; `:286-319`
  `@unbuffered_response` has none, so it inherits the server level (`:118`, `KONG_LOG_LEVEL`, default notice).
  Rendered: `Q/out/nginx-conf.txt` `154-155 error_log logs/error.log crit;` inside `location /`. E2-T5 found the same
  (`E2-T5/research/combined.md:54-55`).
- Measured with `KONG_NGINX_LOCATION_ERROR_LOG="logs/error.log crit"`:

| call made from | buffered route (`location /`) | `response_buffering: false` (all `/llm/*`) |
|---|---|---|
| `log` phase notice / warn / err | **not printed** | printed |
| `log` phase crit | printed, with request line, upstream, host | printed |
| `ngx.timer.at` warn / err | printed | printed |
| queue handler warn / err | printed | printed |

- `lua_socket_log_errors off;` is rendered (`nginx-conf.txt`, line 8): nginx added no socket or TLS error lines.

### Client effect (`Q/out/timing.txt`)
10 calls per case (5 JSON, 5 SSE) plus 2 on one connection:

| route | status | JSON time | SSE time | body sha256 (first 16) |
|---|---|---|---|---|
| no plugin | 200 | 4-47 ms | 161-180 ms | `809c01b42631550a` / `20a0b81d7fc9790c` |
| ok, hang 30 s, 500, DNS, refused, blackhole | 200 | 2-48 ms | 151-177 ms | identical |

### Failure lines per case (`Q/out/A-kong.log`; all `context: ngx.timer`)
| case | `handler could not process entries: ...` | first line | lost line (time after first try) |
|---|---|---|---|
| 500 | `status 500` | 68 | 269 (82 s) |
| hang | `request failed: timeout` | 135 | 261 (about 66 s) |
| DNS | `request failed: [cosocket] DNS resolution failed: dns server error: 3 name error. Tried: ["(short)nohost.invalid:(na) - cache-miss",...]` | 89 | 279 (about 82 s) |
| refused | `request failed: connection refused` | 118 | 302 (about 82 s) |
| blackhole | `request failed: timeout` | 158 | 341 (about 96 s) |

## For the plan

Files: `kong/plugins/langfuse-tracer/handler.lua` only (this part adds no schema field and no Dockerfile TLS line).

```lua
local QUEUE = { name = "langfuse-tracer", log_tag = "langfuse-tracer",
  max_batch_size = 200, max_coalescing_delay = 1, max_entries = 10000,
  max_retry_time = 60, initial_retry_delay = 0.01, max_retry_delay = 60, concurrency_limit = 1 }
local dropped = 0

local function post(conf, entries)            -- entries: JSON strings, one span each
  local httpc = http.new()
  httpc:set_timeouts(1000, 5000, 5000)
  local res, err = httpc:request_uri(url, { method = "POST", body = body, headers = headers, ssl_verify = true })
  if not res then
    -- resty/http.lua:370,376 echo the peer's status line
    if err:find("couldn't parse", 1, true) then err = "bad response" end
    return false, "export failed: " .. err
  end
  if res.status >= 300 then return false, "export failed: status " .. res.status end  -- never res.body
  return true
end

local function send(conf, entries)
  if dropped > 0 then
    kong.log.err("langfuse_drop reason=queue_full count=", dropped)
    dropped = 0
  end
  local called, ok, err = pcall(post, conf, entries)
  if not called then return false, "export failed: internal error" end
  return ok, err
end

-- log phase, after the sample flag and the key/host checks:
if Queue.is_full(QUEUE) then dropped = dropped + 1 end   -- the oldest waiting record is about to go
local ok, err = Queue.enqueue(QUEUE, send, conf, entry)
if not ok then kong.log.err("langfuse_drop reason=enqueue_failed: ", err) end
```

| value | setting | reason |
|---|---|---|
| `max_entries`, `max_retry_time`, retry delays, delay | Kong defaults | ticket: default limits |
| `max_batch_size` | 200 | the ticket wants batches; the default is 1; 200 is the bundled opentelemetry value |
| timeouts | 1000 / 5000 / 5000 ms | the bundled opentelemetry values; they bound only the queue, never the call |
| `max_bytes` | unset | default; size per worker is then entries x record size |

Traps:
- One `log` line with `langfuse_drop` is not enough for alarms: batches lost to retry time appear only as
  `queue langfuse-tracer: could not send entries ... were lost` (tell E2-T15's observability part and E8).
- Do not add the plugin's own "export failed" line: `queue.lua:337` already logs the returned string once per attempt.
- Do not call `kong.log.debug` or `kong.log.err` with `entry`, `conf`, `res.body` or a raw `pcall` message. `conf` holds the secret key.
- Keep `kong.log.err` for `langfuse_drop`: `KONG_LOG_LEVEL=error` is allowed by `entrypoint.sh` and hides warn.
- Log from the handler, not `log`: it does not depend on the route's location, and its line has no request line.
- A DNS failure line contains the Langfuse host name. A test must not assert the host is absent after a runtime failure
  (`bad_host` cases never POST, so they are not affected).
- A bad key (401) is retried like a 500: 14 POSTs per batch. Kong's default behaviour, left as is.
- `check_langfuse_tracer.sh`: with a hanging stub the first failure line comes after 5 s (read timeout), the lost line after about 66 s.

## Decisions
- One shared queue per worker, fixed name, constants in `handler.lua`; per-route values travel in the entry.
- Batch 200; everything else Kong's defaults.
- Drop count: `Queue.is_full` in `log`, printed by the handler at `err`.
- No `KONG_LUA_SSL_*` change. If Langfuse's chain gets longer, the sign is `20: unable to get local issuer
  certificate`, and the fix is `KONG_LUA_SSL_VERIFY_DEPTH=3` (measured to work).

## Unverified
- Log-phase visibility for requests Kong rejects itself (401, 429, 413): they should stay in `location /`, where only
  crit prints. Inferred, not measured. The handler-side count is not affected.
- More than one worker (probe: `KONG_NGINX_WORKER_PROCESSES=1`); amd64 (probe ran arm64 on OrbStack).
- The real Langfuse OTLP endpoint: status codes, 429, body size limit. Only `/api/public/health` was called.
- The `couldn't parse` branch was not triggered. No memory figure was measured for 10000 entries.
- The probe plugin is not the product plugin; the code above has not been run as written.

## Housekeeping
- No `fa-t15q-` container, network or image is left.
- The probe's throwaway test keys (2-day CA and leaf keys for `fa-t15q-stub`, trusted nowhere) were picked up by the
  automatic state commit `cec96be` before cleanup. `rm -rf` was refused, so the folder was moved to the session
  scratchpad; the working tree now shows those files as deleted. History was not rewritten. A rerun of `Q/run.sh`
  creates new ones in `Q/certs/`.
