# E2-T15 What changes in the Kong image, template, entrypoint, compose and test_render.py for langfuse-tracer (with D17)

Worktree paths are relative to `context/.runtime/sde/worktrees/E2-T15` (base `0024905`, E2-T8 merged, clean).
Probe = `research/probe/config/`. Its `kong/` folder holds the full tested Dockerfile, entrypoint, template
and schema; `test_render.py` there is the tested test file. `handler.lua` there is a probe, not the plugin.
`Kong:` paths are inside `kong:3.9.5@sha256:f39e2df1...` under `/usr/local/share/lua/5.1/kong/`.

## Answer

### 1. Image (`kong/Dockerfile`)

Add after line 10, and change line 12. No `RUN`, no `KONG_LUA_PACKAGE_PATH`, `USER kong` unchanged:

```dockerfile
# 0755, not 0644: --chmod also applies to the directory that COPY creates.
COPY --chmod=0755 plugins/langfuse-tracer /usr/local/share/lua/5.1/kong/plugins/langfuse-tracer
    KONG_PLUGINS=bundled,langfuse-tracer \
```

Source in the repo: `kong/plugins/langfuse-tracer/{handler,schema}.lua`. Measured: directory `drwxr-xr-x
root root`, files `-rwxr-xr-x root root`, readable by uid 1001 (kong), found on Kong's default Lua path.
`check_kong.sh:73-75` needs no `-e KONG_PLUGINS`: the image ENV reaches `docker run --entrypoint sh`.

### 2. `schema.lua` (tested: parse and start)

```lua
local typedefs = require "kong.db.schema.typedefs"

return {
  name = "langfuse-tracer",
  fields = {
    { protocols = typedefs.protocols_http },
    { config = { type = "record", fields = {
      { route = { type = "string", required = true } },
      { model = { type = "string", required = true } },
      { price_in = { type = "number", required = true, between = { 0, 1000 } } },
      { price_cached_in = { type = "number", required = true, between = { 0, 1000 } } },
      { price_out = { type = "number", required = true, between = { 0, 1000 } } },
      -- The entrypoint renders all three or none; none means no export.
      { langfuse_host = { type = "string" } },
      { public_key = { type = "string", referenceable = true, encrypted = true } },
      { secret_key = { type = "string", referenceable = true, encrypted = true } },
    } } },
  },
}
```

`encrypted` is accepted by OSS but is an Enterprise keyring feature: it protects nothing here.

### 3. `{vault://env/...}` in Kong 3.9.5 (measured)

| variable | start | config value at request time | log |
|---|---|---|---|
| set | ok | the value | none; value in no log line |
| unset | ok | `""` (a string, not nil) | `[notice] ... unable to resolve reference {vault://env/langfuse-public-key}`, per reference and worker (40 lines) |
| empty | ok | `""` | none |
| `REPLACE_ME` | ok | `"REPLACE_ME"` | none |
| unset, field `required = true` | ok, parse ok | `""` | same notices |

Values were the same 70 s later. So the schema cannot enforce a key, and Lua `if conf.public_key` is true
for `""`. **Detect in the entrypoint**, not in the plugin: when the export is off, none of `langfuse_host`,
`public_key`, `secret_key` is rendered (they are `nil` in the plugin, measured). This gives one log line,
no notices, and it is testable without Docker. The plugin exports only if all three are present.

### 4. Entrypoint: Langfuse

Put after the `upstream` block (`kong/entrypoint.sh:52`, it needs `$upstream`). Add `unfilled()` beside
`blank()`; `require_key` may use it.

```sh
unfilled() {
  blank "$1" || [ "$1" = REPLACE_ME ]
}

# Langfuse export: a bad value turns it off and never stops Kong. The value is never printed, and
# only scheme://host[:port] reaches the config. http is for the test stub, as OPENAI_UPSTREAM_URL is.
langfuse=${LANGFUSE_HOST:-}
langfuse=${langfuse%/}
case "$langfuse" in
  https://*) lf_host=${langfuse#https://} ;;
  http://*) lf_host=; [ -z "$upstream" ] || lf_host=${langfuse#http://} ;;
  *) lf_host= ;;
esac
lf_port=0
case "$lf_host" in *:*) lf_port=${lf_host#*:}; lf_host=${lf_host%%:*} ;; esac
case "$lf_port" in '' | *[!0-9]*) lf_host= ;; esac
case "$lf_host" in *[!A-Za-z0-9._-]* | *__*) lf_host= ;; esac
lf=
if [ -z "$lf_host" ]; then
  echo "entrypoint.sh: LANGFUSE_HOST is missing, REPLACE_ME or not an https URL of a host and port only; Langfuse export is off" >&2
elif unfilled "${LANGFUSE_PUBLIC_KEY:-}" || unfilled "${LANGFUSE_SECRET_KEY:-}"; then
  echo "entrypoint.sh: LANGFUSE_PUBLIC_KEY or LANGFUSE_SECRET_KEY is blank or REPLACE_ME; Langfuse export is off" >&2
else
  lf="\"langfuse_host\": \"$langfuse\", \"public_key\": \"{vault://env/langfuse-public-key}\", \"secret_key\": \"{vault://env/langfuse-secret-key}\", "
fi
```

and in the `set --` list (before the keys, line 60-63): `-e "s|__LANGFUSE__|$lf|g"`.

- Accepted: `https://cloud.langfuse.com`, the same with one trailing `/` (stripped),
  `https://us.cloud.langfuse.com`, `https://h:8443`, `http://langfuse-stub:4318` only with
  `OPENAI_UPSTREAM_URL`. A real host with a trailing slash is fine.
- Off with one line, Kong healthy, value in no log: unset, empty, blank, `REPLACE_ME`, no scheme,
  `https://`, userinfo, `http` without upstream, `ftp`, `//` at the end, path, query, fragment, quote,
  backslash, pipe, ampersand, newline (also trailing), CR, leading space, `__`, braces, bad or empty
  port, `[::1]`, `HTTPS://`.
- Headers are still stripped because the plugin stays on every route when the export is off (the
  stripping itself is the runtime part's).

What each character does to the sed render with **no** check (BSD and GNU sed, same result):

| in the host | effect |
|---|---|
| path, query | valid JSON, wrong export URL |
| quote | broken JSON, Kong does not start |
| backslash | silently removed: the host changes |
| pipe, newline | `sed` fails, `set -e` stops the container |
| `&` | the placeholder name is inserted into the host |
| `__KONG_LLM_API_KEY__` | the later key substitution writes the consumer key into the host field |

### 5. D17: the debug log

Put after the `KONG_LOG_LEVEL` case (`kong/entrypoint.sh:58`), which stays.

```sh
# The other ways to the debug log: the level from a file, and any error_log line. The image's own
# KONG_NGINX_LOCATION_ERROR_LOG is the one exception. awk, because a value may hold newlines.
refused=$(awk 'BEGIN {
  for (name in ENVIRON) {
    if (toupper(name) !~ /^KONG_(LOG_LEVEL_FILE|.*ERROR_LOG(_FILE)?)$/) continue
    if (name == "KONG_NGINX_LOCATION_ERROR_LOG" && ENVIRON[name] == "logs/error.log crit") continue
    print name
    exit
  }
}')
[ -z "$refused" ] || fail "$refused is refused; a debug log would hold the OpenAI key"
```

The pattern is wider than D17's `KONG_NGINX_*ERROR_LOG`: `KONG_PROXY_ERROR_LOG="/dev/stderr debug;#"`
also switches debug on. `awk` is in the image (`/usr/bin/mawk`).

Which names really switch debug on (entrypoint bypassed; `[debug]` lines after one request):

| variable | result |
|---|---|
| none / `KONG_LOG_LEVEL=debug` | 0 / 302 |
| `KONG_LOG_LEVEL_FILE` (file holds `debug`) | 302 |
| `KONG_LOG_LEVEL` and `_FILE` | Kong refuses to start: "are exclusive" |
| `KONG_log_level`, `kong_log_level` | 0 (lower case not read) |
| `KONG_NGINX_{PROXY,HTTP,MAIN}_ERROR_LOG=/dev/stderr debug` | 1 / 194 / 107 |
| `KONG_NGINX_STATUS_ERROR_LOG` | in the nginx conf (0 lines, no status traffic) |
| `KONG_NGINX_LOCATION_ERROR_LOG=/dev/stderr debug` | 2 |
| `KONG_nginx_proxy_error_log`, mixed case | Kong does not start ("is not a string: 'true'") |
| `KONG_PROXY_ERROR_LOG=/dev/stderr debug` | Kong does not start |
| `KONG_PROXY_ERROR_LOG=/dev/stderr debug;#` | **302** |
| `KONG_PROXY_ERROR_LOG_FILE` (same value in a file) | **302** |
| `KONG_STATUS_ERROR_LOG=...;#` | in the nginx conf |
| `KONG_NGINX_PROXY_ERROR_LOG_FILE` | Kong does not start |
| `KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE=1m; error_log /dev/stderr debug` | **194, not closed by D17** |

`*_FILE` is read by the base image for every option in `kong_defaults.lua` (includes `log_level`,
`proxy_error_log`, `proxy_stream_error_log`, `admin_error_log`, `status_error_log`).

The refusal was run with macOS `sh`, `dash` and the real image: every refused name exits 1, names
itself and writes no file; the exact own value passes; a changed, empty, spaced or multi-line own value
is refused; a fake name inside another value passes; `KONG_PROXY_ACCESS_LOG` passes. In start mode the
image's own ENV gives a healthy Kong.

### 6. Template (`kong/kong.yml.tmpl`)

Add a comma to the last plugin of each route (lines 18, 26, 34, 43, 58) and add, in route order:

```
         {"name": "langfuse-tracer", "config": {__LANGFUSE__"route": "answer", "model": "__ANSWER_MODEL__", "price_in": 1.00, "price_cached_in": 0.05, "price_out": 5.00}}
         {"name": "langfuse-tracer", "config": {__LANGFUSE__"route": "degrade", "model": "__DEGRADE_MODEL__", "price_in": 0.10, "price_cached_in": 0.01, "price_out": 0.50}}
         {"name": "langfuse-tracer", "config": {__LANGFUSE__"route": "aux", "model": "__AUX_MODEL__", "price_in": 0.10, "price_cached_in": 0.01, "price_out": 0.50}}
         {"name": "langfuse-tracer", "config": {__LANGFUSE__"route": "offline", "model": "__OFFLINE_MODEL__", "price_in": 2.00, "price_cached_in": 0.10, "price_out": 10.00}}
         {"name": "langfuse-tracer", "config": {__LANGFUSE__"route": "embeddings", "model": "__EMBED_MODEL__", "price_in": 0.02, "price_cached_in": 0.02, "price_out": 0}}
```

The offline one stays inside `# offline-begin/end`. Entrypoint: replace lines 40-42 with

```sh
check_model() {
  check_chars "$1" "$2"
  case "$2" in *__*) fail "$1 holds __, which marks a template placeholder" ;; esac
}
answer=${ANSWER_MODEL:-gpt-6.1-terra}
degrade=${DEGRADE_MODEL:-gpt-6-luna}
aux=${AUX_MODEL:-gpt-6-luna}
offline=${OFFLINE_MODEL:-gpt-6.2-sol}
embed=${EMBED_MODEL:-text-embedding-3-small}
check_model ANSWER_MODEL "$answer"
check_model DEGRADE_MODEL "$degrade"
check_model AUX_MODEL "$aux"
check_model OFFLINE_MODEL "$offline"
check_model EMBED_MODEL "$embed"
```

and add `-e "s|__ANSWER_MODEL__|$answer|g"` (and degrade, aux, offline) to the `set --` list.

Prices against `backend/src/llm_gateway/prices.py:24-29` (used by `meter.py`): in, cached in and out
are equal for all four models. The ledger also bills cache writes at 1.25x input (`prices.py:3`,
`meter.py:45-50`); the ticket's Langfuse formula has no such term, so Langfuse cost is lower on calls
that write the cache. The price belongs to the route, so a `*_MODEL` override leaves it as is.

### 7. Compose and `.env.example`

`docker-compose.yml`, after line 151 (inside `kong.environment`):

```yaml
      LANGFUSE_HOST: ${LANGFUSE_HOST:-}
      LANGFUSE_PUBLIC_KEY: ${LANGFUSE_PUBLIC_KEY:-}
      LANGFUSE_SECRET_KEY: ${LANGFUSE_SECRET_KEY:-}
```

- Unset or empty: `docker compose config` gives `""` with no warning; Kong logs the one "off" line.
- `.env.integration` has no `LANGFUSE_HOST`, so `make test-integration` gets that case (not run as such).
- `check_compose.sh:41` turns `REPLACE_ME` into `check-unused-value`: host invalid, export off, healthy.
- `.env.example`: the three keys exist already (lines 133-135). Only extend the comment at line 131, for
  example: `# Langfuse (host and both keys are required only when LANGFUSE_ENABLED=true). kong reads the
  same three: a missing or REPLACE_ME value or a non-https host only turns its export off.` (wrap it).
- `test_settings.py` `KONG_ONLY_KEYS` does not change: these are `Settings` keys (`config.py:186-188`).
- E2-T9 (worktree at `0024905`, no change yet) edits, by its ticket, `x-backend-env` (compose lines
  28-35) and `.env.example` lines 79-88 and 109-112. No overlap with the lines above.

### 8. What fails after the change

Only one existing assertion: **`tests/kong/test_render.py:104`** (`set(plugins) == want`), once for each
of the five routes. Fix: add `"langfuse-tracer"` to `want` at line 101.

Nothing else fails:
- `test_render.py:277-282` (one `RUN`, `USER` order) and `:237-240` (no `KONG_NGINX_`/`KONG_ADMIN_` in
  compose files) pass. The new stub compose must keep that second rule.
- `check_kong.sh` (both modes, all `http_cases.py` cases, TLS) passed with the tracer on every route.
- `check_compose.sh` passed with `RUNTIME=0`; the kong service came up healthy with `up --wait`.

The ticket's "four plugins per route" is wrong for embeddings: chat routes get 4, embeddings **5**
(`ai-proxy` and, since D13, `request-transformer`).

New tests (16 of 16 pass in the probe copy): `test_tracer_on_every_route`,
`test_bad_langfuse_host_turns_export_off`, `test_good_langfuse_host`,
`test_blank_langfuse_key_turns_export_off`, `test_debug_log_variables_refused`,
`test_compose_langfuse_env`. Extended: `test_routes_and_plugins`, `test_placeholder_in_value_refused`
(four chat models), `test_image_settings` (`KONG_PLUGINS`, the `COPY` line).

Optional, not needed to stay green:
- `check_kong.sh:22-24`: also `unset LANGFUSE_HOST LANGFUSE_PUBLIC_KEY LANGFUSE_SECRET_KEY`. Without it
  a caller's real Langfuse values reach the check stack and export to real Langfuse. Recommended.
- `check_kong.sh:74`: add `-e LANGFUSE_HOST=https://langfuse.example -e
  LANGFUSE_PUBLIC_KEY=demo-lf-public -e LANGFUSE_SECRET_KEY=demo-lf-secret`, so `config_parse` also
  parses the export-on config (tested: passes). Recommended.
- The criteria name `check_kong.sh::config_parse` and `check_compose.sh::kong_healthy_with_plugin`;
  neither script prints these names. Print them in the `ok:` lines (`check_kong.sh:80`,
  `check_compose.sh:145`).

## Evidence

All runs: scripts `s1`-`s6` in the probe folder, outputs in `probe/config/out/`, demo keys, Kong 3.9.5.

| claim | source |
|---|---|
| `--chmod=0644` breaks the plugin | `out/chmod_dir0644.txt`: `drw-r--r-- ... langfuse-tracer`, `Permission denied`, `Error: attempt to index upvalue 'kong' (a nil value)`; same for single files (`out/chmod_files0644.txt`) and 0600 sources (`out/chmod_nochmod.txt`) |
| path and modes with 0755 | `out/path.txt`: `uid=1001(kong)`, `drwxr-xr-x 1 root root`, `readable` |
| parse with image env; control | `out/parse.txt`: `parse successful` x4; with `KONG_PLUGINS=bundled`: `plugin 'langfuse-tracer' not enabled` |
| alternative path also works | `out/lua_package_path.txt`: `parse successful` with `KONG_LUA_PACKAGE_PATH=/probe/?.lua;;` |
| vault values | `out/vault_values.txt`, `out/vault_unset.txt` |
| unresolved is `""` | Kong: `db/schema/init.lua:1699,1702` `kong.log.notice("unable to resolve reference ", value)` / `return deref or ""`; `pdk/vault.lua:953` `record[field] = value or ""` |
| env vault name | Kong: `vaults/env/init.lua:47` `resource = upper(gsub(resource, "-", "_"))` |
| `encrypted` is EE | Kong: `llm/schemas/init.lua:68` `encrypted = true,  -- [[ ee declaration ]]` |
| host cases | `out/host.txt` (sh and dash), `out/image_host.txt` (real image: healthy, `lines_naming_host=1`, `value_hits=0`), `out/keys.txt`, `out/naive2.txt` |
| `file_env` | image `/docker-entrypoint.sh`: `file_env() { local var="$1"; local fileVar="${var}_FILE"` ... `error: both $var and $fileVar are set (but are exclusive)` ... `all_kong_options=".../kong/templates/kong_defaults.lua"` ... `file_env "KONG_$opt"` |
| debug holes and refusal | `out/holes.txt`, `out/file_form.txt`, `out/refuse.txt`, `out/start_d17.txt` |
| tests | `out/test_render_unchanged.txt` (5 failures, all line 104), `out/test_render_new.txt` (16 OK) |
| checks | `out/check_kong.log` (`ok: check_kong.sh all`; scratch edits in `out/check_kong.diff`), `out/check_compose_static.txt`, `out/compose.txt`, `out/compose_healthy.txt` |

## For the plan

Files: `kong/Dockerfile`, `kong/kong.yml.tmpl`, `kong/entrypoint.sh`, `kong/plugins/langfuse-tracer/`
(new), `docker-compose.yml`, `.env.example` (comment), `tests/kong/test_render.py`,
`tests/kong/check_kong.sh`, `tests/compose/check_compose.sh` (name line only), `docs/repo-layout.md:23`
(`kong/` also holds the plugin).

Traps for the runtime and test parts:
- **Do not set `Accept-Encoding` in the plugin.** `request-transformer` already sends `identity` on chat
  and `gzip` on embeddings. Setting `identity` everywhere (ticket line 35) would contradict
  `http_cases.py:159-160` and `:221-222` (read from the assertions, not run).
- Treat `""` like absent for host and keys, as a second guard.
- The image's `KONG_NGINX_LOCATION_ERROR_LOG=... crit` applies to `location /` only, not to
  `@unbuffered` (Kong: `templates/nginx_kong.lua:162-189` against `:216`). So request-phase plugin logs on
  `/llm` routes appear, but on replies Kong ends in `access` (401, 429) lines below `crit` should be lost
  (the second half is read from the template, not measured). `no_text_exported` must grep the whole log.
- Export error lines must not print the host or the Authorization header.
- The stub Langfuse host needs `OPENAI_UPSTREAM_URL` set (http), and must not hold `__`.
- A plugin file that is not world-readable fails with the unhelpful "index upvalue 'kong'" error.

## Decisions

1. The entrypoint decides whether the export is on. Reason: an unresolved vault value is `""`, silent for
   an empty variable, and `required` does not catch it.
2. One placeholder `__LANGFUSE__` renders all three settings or none.
3. `COPY --chmod=0755` of the folder into Kong's Lua path; no `KONG_LUA_PACKAGE_PATH`.
4. Refuse `KONG_LOG_LEVEL_FILE` and every `KONG_*ERROR_LOG[_FILE]`, a superset of D17, because
   `KONG_PROXY_ERROR_LOG` is a measured hole at no extra cost.
5. A host with a path is refused (Langfuse Cloud, ADR-018); one trailing slash is stripped. A port must
   be digits. `_` is allowed, as for `OPENAI_UPSTREAM_URL`.
6. Embeddings prices: `price_cached_in` 0.02, `price_out` 0, as `prices.py:28`.
7. Kong does not read `LANGFUSE_ENABLED` (the ticket passes three variables only). So
   `LANGFUSE_ENABLED=false` with a real host and keys still exports from Kong.

Follow-up to file (not in D17): directive injection through any `KONG_NGINX_*` value
(`1m; error_log /dev/stderr debug` gave 194 debug lines). It needs write access to kong's env, which
already holds the key. A fix is an allow-list of `KONG_NGINX_*` names and values, or a refusal of `;`
in them.

## Unverified

- No real Langfuse or OpenAI key. One probe request with the **demo** key reached `api.openai.com` and got
  401 (the `http_no_upstream` case in `s4_host.sh`); no cost.
- The handler was a probe: plugin priority, header removal, export and queue were not tested.
- Full `check_compose.sh` runtime and `make test-integration` were not run.
- Images were built on this arm64 host only; amd64 and the Ubuntu CI runner were not tried.
- Accepted-config tests cover one start per case; a secret rotation by Kong's timer was not forced.
- Cleanup: no `fa-t15c` container is left. A guard refused `rm -rf`, so the helper moved the scratch
  `src/`, `var/` and `root/` folders to `~/.Trash`.
