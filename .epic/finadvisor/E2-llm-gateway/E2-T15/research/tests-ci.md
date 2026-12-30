# E2-T15 How must check_langfuse_tracer.sh, stub_langfuse.py and the CI job kong-plugin be built on E2-T5?

Paths are relative to the worktree `context/.runtime/sde/worktrees/E2-T15` unless absolute.

## Answer

Build a new script with its own compose project, on the same `docker-compose.yml` + `tests/kong/docker-compose.stub.yml`
pair, with a new in-container case file that imports `post`, `check`, `stub` from `http_cases.py`. Add small opt-in
knobs to `stub_openai.py`, a stdlib `stub_langfuse.py` with two ports, and a `kong-plugin` job that `kong-gate`
needs. No existing CI guard goes red if the job is added completely. One real conflict: ticket line 35
(`Accept-Encoding: identity`) on the embeddings route breaks `check_kong.sh http`.

### 1. stub_openai.py today
- Records every POST: method, path, all request headers (lower-cased), `body_b64`, `sent` (stream payloads)
  (`tests/kong/stub_openai.py:156-165`). `GET /__requests` returns them, `DELETE /__requests` clears (`:141-153`).
  GETs are not recorded. A case reads them with `stub("GET")` on `127.0.0.1:8080` inside the stub container
  (`http_cases.py:67-72`, run through `compose exec`, `check_kong.sh:84`).
- `usage`: stream only with `stream_options.include_usage: true` (`:102-105`); non-stream chat always (`:112,125`);
  embeddings `prompt_tokens`/`total_tokens` only (`:133`). Fixed 7351 / 2467, `cached_tokens` always 0 (`:34-35,104,112`).
- gzip: only in `_json`, when `Accept-Encoding` has `gzip` (`:207-209`). Streams are never gzipped.
- Controls: `"fail": true` in the body gives 500 `stub 500` (`:173-175`); header `X-Stub-Split: 1` splits the usage
  line (`:227-231`); env `STUB_CHUNK_GAP_S` 0.5 (`:23`), so a stream takes about 1.5 s (`:224-225`).
- Reply text is fixed (`part1 ..`, `stub answer`, `:81,111`). No way to put a marker in the reply.

Smallest additions (all opt-in, so `check_kong.sh` is unaffected):
- header `X-Stub-Reply: <a>,<b>`: stream deltas 1 and 2 carry `a` and `b` (a marker split across chunks); non-stream
  content is `a+b`; with `"fail": true` the 500 message is `a+b`.
- header `X-Stub-Cached: <n>`: `prompt_tokens_details.cached_tokens = n`, so the cost test covers the cached price.
- Headers are already recorded and `usage` already sent. Nothing else.

Compose override (`docker-compose.stub.yml`):
```yaml
  langfuse-stub:
    image: <same pinned python image as openai-stub>
    command: ["python", "-u", "/tests/stub_langfuse.py"]
    volumes: ["./tests/kong:/tests:ro"]
  kong:
    environment:
      OPENAI_UPSTREAM_URL: ${STUB_UPSTREAM_URL-http://openai-stub:8080}   # single dash: empty stays empty
      KONG_LOG_LEVEL: ${KONG_LOG_LEVEL:-notice}                           # compose does not pass it today
      KONG_NGINX_WORKER_PROCESSES: ${STUB_KONG_WORKERS:-auto}
    extra_hosts: ["api.openai.com:127.0.0.1"]                             # keeps the no-upstream start offline
```
`LANGFUSE_HOST/PUBLIC_KEY/SECRET_KEY` reach kong through `docker-compose.yml` (ticket line 41, other part); shell
exports override `--env-file .env.integration`. `check_kong.sh` names its services (`:102`), so it never starts the new one.

### 2. stub_langfuse.py (stdlib, same style)
- `ThreadingHTTPServer` on **8090** (export) and a second on **8091** (control), so control traffic is not counted.
- 8090: count every accepted TCP connection (override `get_request`; a TLS or garbage attempt then shows too).
  On POST record `path`, `authorization`, `content-type`, `content-encoding`, `body_b64` **before** answering.
  Mode `ok` = 200 `{}`; `500`; `hang` = `time.sleep(30)` then 200. Threads are daemons.
- 8091: `GET /__requests` -> `{"connections": n, "requests": [...]}`; `DELETE /__requests` resets both;
  `PUT /__mode/<ok|500|hang>`.
- Unreachable: a closed port, `LANGFUSE_HOST=http://langfuse-stub:9` (immediate refuse, deterministic). A name that
  does not resolve adds DNS timing and proves nothing more.

### 3. Script and cases

Frame: `tests/kong/check_langfuse_tracer.sh` (no argument) + `tests/kong/langfuse_cases.py <case>` run by
`compose exec -T openai-stub python /tests/langfuse_cases.py ...` (name does not match `test_*.py`, so unittest
discovery skips it). Project `fa-langfuse-check` (own variable default, `COMPOSE_PROJECT_NAME` override), port
`KONG_LLM_HOST_PORT` default 28110 (check_kong uses `fa-kong-check`/28100, `check_kong.sh:25-28`). No stub port is
published. Clean-up: copy `check_kong.sh:45-57,95-98` (`compose rm -s -f -v kong openai-stub langfuse-stub`, network
only if own, no `down -v`).

Helpers: **copy** `fail`, `compose`, `cleanup`, `kong_log`, `no_keys` (about 25 lines). `check_kong.sh` runs on
source (`:181-187`), so it cannot be sourced; a lib would edit a file other work may touch for little gain.
Python: import from `http_cases` (main guard at `:261`).

Names: each case ends `echo "ok: check_langfuse_tracer.sh::<name>"`; each failure is
`cases <name> || fail "check_langfuse_tracer.sh::<name>"`.

Stacks (all: `OPENAI_API_KEY=demo-openai-api-key`, `KONG_LLM_API_KEY=demo-kong-llm-key`, `KONG_LOG_LEVEL=info`,
`STUB_KONG_WORKERS=1`; D = `LANGFUSE_PUBLIC_KEY=demo-langfuse-public LANGFUSE_SECRET_KEY=demo-langfuse-secret`,
upstream = stub unless said). Start with `compose up -d --build --wait kong openai-stub langfuse-stub`, later
`--force-recreate` for kong, then `case_ready`. Save the kong log **before** each recreate (it is lost with the container).

| Stack | LANGFUSE_HOST | Keys | Cases |
|---|---|---|---|
| A | `http://langfuse-stub:8090` | D | generation_fields, headers_stripped (1), sample_flag, no_text_exported, langfuse_failure (500, hang) |
| B | `http://langfuse-stub:9` | D | langfuse_failure (unreachable) |
| C | `http://langfuse-stub:8090` | both empty | headers_stripped (2) |
| E1 | empty (`export LANGFUSE_HOST=`) | D | bad_host unset |
| E2 | `REPLACE_ME` | D | bad_host |
| E3 | `https://u:zqsecretpw@langfuse-stub:8090` | D | bad_host |
| E4 | `http://langfuse-stub:8090`, `STUB_UPSTREAM_URL=` (empty) | D | bad_host |

**Waiting rule (used by all).** Every call sends a unique `X-FA-Request-Id`; generations are matched by the
`request_id` attribute (exact attribute names: queue-export.md), never by a raw total.
Exactly one: poll (15 s limit) until the id is seen, then stay quiet for 3 s (more than the queue coalescing delay,
default 1 s) and count again == 1.
Proves absence: after the call under test send a **sentinel** call (normal, sample `1`) on the **same route** and wait
for its generation. With one worker and the default `concurrency_limit` 1 the queue is first in, first out, so
anything from the earlier call has arrived. Then count the earlier id == 0. If the plugin uses one queue per route,
"same route" is what makes this hold.
Parse: walk `resourceSpans[].scopeSpans[].spans[]`, flatten `attributes[].value.*`; accept `intValue` as string or number.

- **generation_fields**: A. Streamed `/llm/answer` with `stream_options.include_usage`, `X-FA-Request-Id`,
  `X-FA-Prompt-Version`, `X-FA-Tenant-Hash`, `traceparent: 00-<32hex>-<16hex>-01`, `X-Stub-Cached: 1000`. Assert one
  span named `llm.answer`; `traceId` and `parentSpanId` equal the sent ids; route, model (send `gpt-6.1-terra`),
  7351 / 1000 / 2467, cost `isclose(0.018736)` = (6351x1.00 + 1000x0.05 + 2467x5.00)/1e6; status 200; prompt version,
  request id, tenant hash; `0 < ttfc < latency` and `latency - ttfc >= 1.0` (stub gaps, so "ttfc = latency" fails);
  `Authorization` == `Basic base64(pk:sk)`, path `/api/public/otel/v1/traces`. Then `/llm/embeddings`
  (model `text-embedding-3-small`): one more, 7351 prompt, cost 0.00014702, no completion or cached value.
  False pass: counting before arrival, or checking key presence only.
- **headers_stripped**: (1) on A and (2) on C (keys unset). For each of the 5 routes (offline needs
  `KONG_OFFLINE_ROUTE_ENABLED=true`) send all four `X-FA-*` headers; assert the stub got exactly one request and
  `not any(k.startswith("x-fa-") for k in headers)`. Client bytes: chat, compare with a direct call to
  `127.0.0.1:8080` with the same body; stream, compare the `data:` payloads with the record's `sent`; embeddings,
  compare after gunzip if gzipped. On C also assert stub connections == 0. False pass: no request at the stub
  (`one_record` covers it); the client never sent the headers.
- **sample_flag**: A. Three calls on `answer`: header `0`, header `1`, no header; then the sentinel. Assert 0, 1, 1
  generations by id, and no `x-fa-trace-sample` at the OpenAI stub in any of the three. False pass: counting the `0`
  call before the queue flushed (the sentinel fixes it).
- **no_text_exported**: A. Markers, each a pair of unique halves (`zqSys1`,`zqSys2`; user; reply; emb; err), so a
  split or partial copy shows. Calls: streamed chat (system and user markers, `X-Stub-Reply`), non-streamed chat
  (same), embeddings with the marker as `input`, and `"fail": true` with `X-Stub-Reply` (upstream 500 carrying a
  marker). First assert the client **did** receive the reply and error markers. Wait for all four generations.
  Then no half appears in: any raw OTLP body (decompress if `content-encoding`), any string of the parsed JSON, or
  `compose logs --no-color kong` of this container. Positive controls: 4 generations exist; the log has `[notice]`
  and a `[info]` line (proves the level took effect). False pass: empty stub, export not yet arrived,
  `KONG_LOG_LEVEL` not passed by compose (today it is not).
- **langfuse_failure**: timing with `time.monotonic()` inside the stub container around `post()` including the body
  read. Use **non-streamed** calls (a stream already takes 1.5 s). Baseline with mode `ok`: 5 calls, keep bytes and
  status, each < 1 s, print the maximum. Then `500`: 5 calls; then `hang` (30 s): 5 calls in a row (chat and one
  embeddings). Assert each < 1.0 s, status 200 and bytes equal the baseline. Also assert the stub received >= 1
  POST **during each mode** (proves an export was in flight; without it a dead exporter passes). Stack B: 5 calls,
  same asserts. One worker makes a blocked worker show. Run this case last on A: a 500 is retried (Kong queue
  default `max_retry_time` 60 s) and would arrive in later cases; recreating kong for B drops it.
- **bad_host** (E1-E4): `up --wait` succeeds (healthy); `grep -c LANGFUSE_HOST` on the kong log == 1; the value is
  not in the log (E2 `REPLACE_ME`, E3 `zqsecretpw` and `langfuse-stub:8090`, E4 `http://langfuse-stub`);
  one call, then wait 3 s; stub `connections == 0`. E1-E3 upstream = stub: status 200 and no `x-fa-*` at the stub.
  E4 has no `OPENAI_UPSTREAM_URL`, so the upstream is `https://api.openai.com` (`entrypoint.sh:61`): the
  `extra_hosts` entry sends it to 127.0.0.1; call `/llm/answer` only, with `{}`-like body without text, and assert
  status **502** (the real API would answer 401), which also runs the log phase. Ticket line 68 asks only healthy,
  line and no export for E4. In E1/E2 `connections == 0` is weak (there is no destination to reach); the log line is
  the real assertion there.

### 4. CI job
Insert between `kong-integration` and `kong-gate` in `.github/workflows/ci-kong.yml`:
```yaml
  kong-plugin:
    needs: changes
    if: needs.changes.outputs.run == 'true'
    runs-on: ubuntu-24.04
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2
      - run: bash tests/kong/check_langfuse_tracer.sh
```
and `needs: [changes, kong-config, kong-integration, kong-plugin]` on the gate (`ci-kong.yml:60`). The results step
needs no edit (`ci_gate.py:54-63` reads every need). Concurrency is workflow-level (`ci-kong.yml:14-16`).

`test_workflow_rules.py` is stdlib only, text and regex, no YAML (`:1-5`, `jobs()` `:63-67`). Add to the class:
```python
    def test_kong_gate_runs_tracer_check(self) -> None:
        found = jobs(workflow_texts()["ci-kong.yml"])
        self.assertRegex(found["kong-plugin"], r"(?m)^      - run: bash tests/kong/check_langfuse_tracer\.sh$")
        self.assertRegex(found["kong-plugin"], r"(?m)^    needs: changes$")
        self.assertRegex(found["kong-gate"], r"(?m)^    needs: \[.*\bkong-plugin\b.*\]$")
```
`::test_gate_needs_all_jobs` exists (`:168-190`) and already fails when the `needs` entry is removed; no edit.

### 5. Guards
| Guard | Result |
|---|---|
| `tests/ci/test_workflow_rules.py:92-93,188-190` | red only if the job is not in `needs` |
| `:124-125`, `:127-128` (and `test_ci_workflow.py:90-94`) | red without `timeout-minutes` or with an unpinned `uses` |
| `tests/ci/test_ci_workflow.py:43,229-232` | stays green; add `"kong-plugin"` to `JOBS` so presence and timeout are pinned |
| `test_branch_rules.py:24`, `branch_rules.py:17` | unchanged: the required check is still `kong-gate` |
| `ci_gate.py:15-23` | `kong/` and `tests/kong/` already give `run=true`; only `frontend/`, `docs/`, `*.md` skip |
| shell lint / docs lists | none exists (grep of `shellcheck`, `ci.md`, `repo-layout` in tests and `.github`) |
| `tests/kong/http_cases.py:159-160,221-222` | **red** if the embeddings route sends `identity` upstream |
| `tests/kong/test_render.py` | plugin count and image checks (kong-config.md); `:258-282` allows exactly one `RUN` in the Dockerfile |
| `ci-security` gitleaks | keep demo keys low-entropy and `demo-...` named; computed Basic header, never a literal |

### 6. Docs lines
- `docs/ci.md:24`: "skips the two jobs below" -> "skips the three jobs below".
- `docs/ci.md`, new row after `:26`:
  `| `kong-plugin` | `ci-kong` | on amd64: `tests/kong/check_langfuse_tracer.sh` (Kong, a stub OpenAI and a stub Langfuse with demo keys: one generation per call, no text exported, a Langfuse failure never slows a call, bad host, sample flag) |`
- `docs/repo-layout.md:26`:
  `| `tests/kong/` | Tests of the Kong render and image settings, `check_kong.sh` (the routes against a stub OpenAI) and `check_langfuse_tracer.sh` (the langfuse-tracer plugin against a stub Langfuse). |`
- `docs/repo-layout.md:23`: mention `kong/plugins/langfuse-tracer/` (E2-T15). `docs/testing.md` has no Kong text.

## Evidence
- Stubs, scripts, workflow, guards: path:line above, read from the worktree.
- `kong/Dockerfile:23` `KONG_NGINX_LOCATION_ERROR_LOG="logs/error.log crit"`; E2-T5
  `.epic/finadvisor/E2-llm-gateway/E2-T5/research/combined.md:54-55`: renders in "`location /` only ... not in
  `@unbuffered_response`, where these routes end". All routes have `response_buffering: false` (`kong.yml.tmpl:14-48`).
- `kong/entrypoint.sh:55-58` accepts `info`; `docker-compose.yml:140-151` passes no `KONG_LOG_LEVEL` and no `LANGFUSE_*`.
- https://raw.githubusercontent.com/Kong/kong/3.9.1/kong/tools/queue_schema.lua: `max_batch_size 1`,
  `max_coalescing_delay 1`, `max_entries 10000`, `max_retry_time 60`, `concurrency_limit 1`.
- https://raw.githubusercontent.com/Kong/kong/3.9.1/kong.conf.default: `nginx_worker_processes` default `auto`;
  `dns_hostsfile` default `/etc/hosts`, "read once".
- https://docs.docker.com/reference/compose-file/interpolation/: `${VAR-default}` = "value of `VAR` if set,
  otherwise `default`", so an empty value is kept.

## For the plan
Files: new `tests/kong/check_langfuse_tracer.sh`, `langfuse_cases.py`, `stub_langfuse.py`; edit `stub_openai.py`,
`docker-compose.stub.yml`, `.github/workflows/ci-kong.yml`, `tests/ci/test_workflow_rules.py`,
`tests/ci/test_ci_workflow.py` (JOBS), `docs/ci.md`, `docs/repo-layout.md`.
Traps:
1. `Accept-Encoding: identity` on embeddings (ticket line 35) contradicts `kong.yml.tmpl:52` and the
   `case_headers`/`case_gzip` asserts. The plugin owner must pick: identity on the four chat routes only (already set
   by request-transformer) and read the embeddings usage from ai-proxy or a decompressed body, or change those asserts.
2. Plugin log lines from the access phase, and from requests that end in `location /` (401, 413), are hidden by the
   `crit` setting. The script asserts only the entrypoint line (stderr) for bad_host; do not assert `langfuse_drop`
   or export-error lines before the plugin build shows they reach the log.
3. The plugin's export HTTP timeout must be below the 60 s the queue retries, and must run in the queue, not the request.
4. `epico.md:279` runs the script with no argument as the epic's final check.

## Decisions
- Copy the shell helpers, import the Python ones.
- One Kong worker in this script's stacks: ordering proof and a visible blocked worker.
- Closed port for "unreachable".

## Unverified
- Nothing was run. Queue and conf defaults read at tag 3.9.1, not inside the 3.9.5 image (plan: read
  `/usr/local/share/lua/5.1/kong/tools/queue_schema.lua` in the image).
- That `extra_hosts` wins for `api.openai.com` in Kong 3.9.5 (the 502 assert catches it if not).
- That timer-context (queue) log lines appear in `compose logs`.
- OTLP JSON span shape and Langfuse attribute names: owned by queue-export.md.
- Port 28110 free against other parallel tickets.
