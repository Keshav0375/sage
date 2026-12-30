# E2-T5 Kong config: template, entrypoint, Dockerfile (Kong OSS 3.9.5, DB-less)

Paths below are under `R=.epic/finadvisor/E2-llm-gateway/E2-T5/research/probe/kong-config/` (in sage).

## Answer
Use `R/kong.yml.tmpl`, `R/entrypoint.sh`, `R/Dockerfile` as the three `kong/` files. They built, parsed and ran
against a stub (demo keys, internal network, everything removed). Real OpenAI behaviour is UNVERIFIED.

**Routes.** `paths: ["~/llm/<name>$"]`, `methods: [POST]`, `retries: 0`, read/write 65000, `response_buffering: false`.

| Route | Service `url` | Plugins (execution order = priority) |
|---|---|---|
| answer, degrade, aux, offline (optional) | `<base>/v1/chat/completions`, base = `OPENAI_UPSTREAM_URL` or `https://api.openai.com` | key-auth 1250, rate-limiting 910, request-transformer 801 |
| embeddings | `http://localhost:32000` (ai-proxy sets the target) | key-auth 1250, rate-limiting 910, request-transformer 801, ai-proxy 770 |

- key-auth: `key_names: [apikey]`, `hide_credentials: true`, `key_in_query: false`.
- rate-limiting: `minute: <n>`, `policy: local`, `limit_by: consumer`. Counted per route (measured).
- request-transformer, chat: `remove.headers [Authorization, Accept-Encoding]`,
  `add.headers ["Authorization:Bearer <key>", "Accept-Encoding:identity"]`.
- request-transformer, embeddings: `remove [Accept-Encoding]`, `add ["Accept-Encoding:gzip"]`.
- ai-proxy: `preserve`, `upstream_path: /v1/embeddings` (+ `upstream_url` only with a stub), `auth.header_value:
  "{vault://env/fa-openai-auth}"`, `log_payloads: false`, `max_request_body_size: 1048576` (the real cap: part size-cap).
- No model is configured on chat routes (D4), so `ANSWER_MODEL`, `DEGRADE_MODEL`, `AUX_MODEL`, `OFFLINE_MODEL`
  are not rendered. Compose keeps them for T15 (D12). Only `EMBED_MODEL` is rendered.

**apikey.** `hide_credentials` removes it on both route kinds (stub never saw it). No extra remove is needed (D15 met).

**Header semantics.** request-transformer runs remove, then replace, then add-if-absent. So remove + add = always our
value, whether or not the caller sent one. `replace` alone acts only if sent; `add` alone never overrides.
Measured: a caller `Authorization: Bearer evil` became the OpenAI key on all five routes (embeddings: ai-proxy
overwrites it, `allow_override` unset). Chat upstream got `identity` whatever the caller sent.

**Accept-Encoding on embeddings.** The plugin's value does NOT reach OpenAI: ai-proxy (runs later) sets
`gzip, identity`. It does decide the reply, because ai-proxy reads the (already rewritten) request header:

| embeddings request-transformer | caller sends none / identity / br | caller sends gzip |
|---|---|---|
| sets `gzip` (chosen) | 200, `Content-Encoding: gzip`, chunked, valid | same |
| none | 200, **cut body** (inflated body, compressed `Content-Length`) | valid gzip |
| sets `identity` | 200, **cut body** | 200, **cut body** |

So the line is mandatory and every caller gets gzip, even one that did not ask (httpx decodes it; curl needs
`--compressed`). T8 still sends `Accept-Encoding: gzip` (D13).

**Key flow.** Rendered only inside the container by `entrypoint.sh`, to `/tmp/kong.yml`, mode 0600, `kong`:`kong`
(uid 1001, `umask 077` in a subshell). Kong also copies it to `/usr/local/kong/dbless.lmdb/data.mdb` (0600, dir 0700).
It is also in the container's env (and `docker inspect`). Not in the image, git, `.kong_env` or default-level logs.
- `sed` with `|` is safe: in `[A-Za-z0-9._-]` nothing is special to sed replacement, YAML double quotes, or the
  request-transformer `$(...)` template. Keys are substituted last. Values are checked before anything is written.
- `OPENAI_UPSTREAM_URL` must be validated (it goes into sed and the config, and redirects the real key):
  `http(s)://host[:port]`, no path, no trailing slash. `EMBED_MODEL` (charset) and the rate (digits) too.
- Env vault: still used on embeddings (`FA_OPENAI_AUTH="Bearer $OPENAI_API_KEY"`, exported by the entrypoint).
  request-transformer fields are not referenceable, so chat needs the literal.
- `KONG_LLM_API_KEY` (and NEXT) are clear text in the consumer credential; `keyauth_credentials.key` is not referenceable.

**Can Kong print a key?**
- `KONG_LOG_LEVEL=debug`: **yes, the OpenAI key** (request-transformer logs the rendered header, 11 lines). The
  entrypoint refuses it: `entrypoint.sh: KONG_LOG_LEVEL=debug would log the OpenAI key`.
- Parse error: a duplicate consumer key prints the **consumer key** (`uniqueness violation: ... key set to '...'`).
  The NEXT == current dedupe prevents it. The other 7 mutations printed field names or line:column only; a start
  failure printed no key.
- Start and request logs at notice level: no key.

**Optional blocks (POSIX sh).** Offline: `# offline-begin` / `# offline-end` lines; unless the flag is exactly `true`,
`sed '/^# offline-begin/,/^# offline-end/d'` runs before `/^#/d`. Second credential: its own line, placed BEFORE
the first one so deletion leaves no trailing comma; dropped with `/__KONG_LLM_API_KEY_NEXT__/d` when NEXT is unset,
blank or equal. The template body is JSON (valid YAML), so tests read the render with `json`; no PyYAML.

**`entrypoint.sh`** (no args: render and start; `render <file>`: write only, exit 0; anything else: usage, exit 2).
Use a `.yml` or `.json` output name (Kong picks the parser by extension). Exit 1, no file, stderr exactly
`entrypoint.sh: <msg>`, never a value:
- `<NAME> is blank or REPLACE_ME` (`OPENAI_API_KEY`, `KONG_LLM_API_KEY`; NEXT only when it is `REPLACE_ME`)
- `<NAME> has a character outside [A-Za-z0-9._-]` (the three keys, `EMBED_MODEL`)
- `KONG_LLM_RATE_LIMIT_PER_MINUTE is not a positive whole number` (unset or empty: 600)
- `OPENAI_UPSTREAM_URL is not http(s)://host[:port]` (unset or empty: api.openai.com)
- `KONG_LOG_LEVEL=debug would log the OpenAI key`

**Dockerfile.** `FROM kong:3.9.5@sha256:f39e2df1b00f104c8c430f423e6753b669a901da7bb420803524dafdf6594683`: an OCI
image index with `linux/amd64` and `linux/arm64/v8`, the same digest as in S-K1.md. The base already has `USER kong`,
`HEALTHCHECK kong health`, `STOPSIGNAL SIGQUIT`; write `USER kong` anyway (ticket). Setting `ENTRYPOINT` empties the
base `CMD`, so the script ends with `exec /docker-entrypoint.sh kong docker-start` (works as `kong`, restart too).
No `RUN` step, so a cross-platform build needs no emulation. ENV as in the file (status 8100, access log off).

**Query strings.** Access log off. Measured with a query string: upstream connection refused (502) and a 1.5 MB body
("buffered to a temporary file") logged lines that end at `client: <ip>`; the query string appeared 0 times in the
whole log. No log level change is needed. The plugins log nothing with it at notice level. A query string IS
forwarded to the upstream on chat routes (harmless: our client sends none).

## Evidence
Image facts: `R/image-facts.txt`. Sources copied from the image: `R/src/` (`kong version` = 3.9.5).
- `src/plugins-key-auth-handler.lua:22` `PRIORITY = 1250`; `:145-147` `if conf.hide_credentials then
  kong.service.request.clear_query_arg(name) kong.service.request.clear_header(name)`
- `src/plugins-rate-limiting-handler.lua:57` `RateLimitingHandler.PRIORITY = 910`
- `src/plugins-request-transformer-handler.lua:7` `PRIORITY = 801`; `-access.lua:170-208` remove, rename, replace
  (`if headers[name]`), add (`if not headers[name]`)
- `src/plugins-ai-proxy-handler.lua:4` `local PRIORITY = 770`
- `src/llm/drivers/openai.lua:186` `set_header("Accept-Encoding", "gzip, identity")`; `:227-231` auth header set
  `if exist_value == nil or not conf.auth.allow_override`
- `src/llm/plugin/shared-filters/parse-request.lua:30-31` `accept_gzip` from `kong.request.get_header("Accept-Encoding")`
- `.../normalize-response-header.lua:28-33` gzip: clear `Content-Length`, set `Content-Encoding`; else clear it
- `.../normalize-json-response.lua:92-93` preserve returns before the `Content-Length` fix at `:113-115`;
  `parse-json-response.lua:22-28` inflates; `llm/plugin/base.lua:118-130` sends that body. Together: the cut reply.
- `src/plugins-key-auth-daos.lua:17` `key = { type = "string", required = false, unique = true, auto = true }`
- request-transformer `schema.lua`: no `referenceable`. `src/docker-entrypoint.sh:44-69` `docker-start` path.

Measured (scripts and raw output in `R/`):
- `probe.out:6-7` arm64 build, `User=kong`, `Cmd=null`; `:9-42` render cases on macOS `sh` and in-image dash;
  `:44-60` `parse successful` for offline false/true x upstream set/unset, without `FA_OPENAI_AUTH`
- `probe.out:62-183` parse-error leak cases; `:188-216` 401/200/404, headers at the stub, `stub 500 -> 500 stub calls: 1`
- `probe.out:217-227` SSE 4 events over 1.21 s with no `Content-Encoding`; `/status/ready` 200 from another
  container; embeddings reply matrix; `kong health` exit 0, docker `healthy`
- `probe.out:229-239` file modes and places; `:304-311` next key 200, offline on; `:314-328` debug leak;
  `:330-342` cut replies; `:344-360` start failure output
- `probe2.out:2-6` linux/amd64 built on arm64; `:21-24` `0600` files; `:29` restart 200; `:32-35` `429 retry-after=20`
  on the third call with limit 2, other route 200; `:38-39` debug guard
- `probe3.out:45-47`, `probe4.out:5-7` error and warn lines without a query string

## For the plan
Files: `kong/Dockerfile`, `kong/kong.yml.tmpl`, `kong/entrypoint.sh` (mode 755), `tests/kong/{test_render.py,
check_kong.sh,stub_openai.py,docker-compose.stub.yml}`. Compose healthcheck `["CMD","kong","health"]`. `${VAR:-}` for
`KONG_LLM_API_KEY_NEXT` and `OPENAI_UPSTREAM_URL` is fine (empty = unset).

**test_render.py** (stdlib `unittest`; `subprocess.run(["sh", ENTRYPOINT, "render", out.yml], env={"PATH":...} + demo
values)`, so a developer's real key never leaks in; `json.load` the output):
| Test | Asserts | Changed by D11/D12 |
|---|---|---|
| `test_routes_and_plugins` | offline true: 5 routes with exact paths and POST, every service `retries: 0`, key-auth (hide_credentials, `key_in_query` false) + rate-limiting on each, no `ip-restriction`, output mode 0600 | `ai-proxy` ONLY on embeddings; chat has request-transformer and url `.../v1/chat/completions`. "No OpenAI key in the rendered file" becomes: template holds no key; rendered file holds it only in the chat `Authorization:` adds; embeddings holds the vault reference |
| `test_blank_key_exits_non_zero` | unset, empty, spaces, `REPLACE_ME`, bad char per key: exit != 0, exact message, value absent from stderr, no file | none |
| `test_equal_next_key` | equal: one credential. Also unset and blank: one; different: two | none |
| `test_rate_limit` | default 600 and env value on each route, `local`; `:-600` equals `.env.example`, compose and S-L1 (TBD = 600) | none |
| `test_body_size` | embeddings `max_request_body_size` 1048576; Dockerfile sets the 1m buffer | ai-proxy exists on embeddings only; the chat cap assertion is part size-cap's |
| `test_optional_blocks` | offline only for exact `true`; upstream unset: api.openai.com and no `upstream_url`; set: both | new |
| `test_debug_log_level_refused` | exit != 0 | new |

**check_kong.sh** (`config`: build, then per variant `docker run --entrypoint sh <img> -c '/opt/kong/entrypoint.sh
render /tmp/k.yml && kong config parse /tmp/k.yml'` with offline false/true, with NEXT, upstream unset; `http`: compose
with the stub, all calls from the stub container):
| Criterion | Cases |
|---|---|
| 401/200/404 | no and wrong apikey 401; right 200 on each route; `/v1/me`, `/llm/answer/`, `/llm/answer/x` 404 |
| next key | NEXT set: both 200; unset: next 401 |
| offline | false 404; true 200; `config` parses both |
| 500 once, headers | chat and embeddings: one stub request; stub saw `Bearer demo-openai-api-key`, no `apikey`; caller `Authorization` replaced |
| D11/D13 | chat: stub got `identity` although the caller sent gzip; SSE events spread in time; embeddings with and without caller gzip: decodes to whole JSON (stub must gzip when asked) |
| D11 load | limit 2: third call 429 |
| AC arm64/status/log | `docker buildx build --platform linux/arm64 kong/`; `/status/ready` 200 inside and at `kong:8100`; after `?probe=secret123`, `docker compose logs kong` has neither it nor a demo key |

Traps: keep each placeholder line alone and in its position (NEXT first, offline block not last). Never run Kong with
debug logging, in CI either. A client that sets no `Accept-Encoding` must still decode gzip on embeddings.
For part size-cap: 1.5 MB bodies returned 200 on both route kinds, and Kong wrote them to
`/usr/local/kong/client_body_temp/` (prompt text on the container disk). For part tls: chat services are `https` urls;
the embeddings service is a placeholder `http` url whose target ai-proxy replaces.

## Decisions
1. Embeddings gets request-transformer `Accept-Encoding:gzip` (implements D13; anything else cuts replies).
2. `key_in_query: false`: the consumer key is accepted only in the header, never in a URL.
3. `hide_credentials` alone removes `apikey`; no second removal.
4. Template body in JSON syntax, so tests need no YAML parser.
5. Beyond the ticket: refuse `KONG_LOG_LEVEL=debug` (measured leak); reject `REPLACE_ME` as NEXT (it would be a
   publicly known credential); validate upstream URL, rate and `EMBED_MODEL`.
6. `KONG_NGINX_HTTP_KEEPALIVE_TIMEOUT=125s` (arch 6.6) is not in the Dockerfile: AWS service settings are E7-T8.

## Unverified
- Real OpenAI (gzip, SSE, auth): stub only.
- To prove in build: log lines for read-timeout and TLS failures carry no query string (only refused and
  body-buffered were measured); `--platform linux/arm64` on the amd64 GitHub runner (only the reverse was measured);
  the compose service, its healthcheck and `docker compose logs`.
- Not checked: `KONG_ANONYMOUS_REPORTS` default; read-only root filesystem (Kong writes under `/usr/local/kong`, E7).
- The render cases ran before the two-line debug guard was added; the guard itself was run (`probe2.out:38`).
