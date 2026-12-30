# E2-T1 research: spike S-K1, Kong 3.9.5 model egress without a licence

Paths: `K/` = `/private/tmp/claude-501/s/498598513722/scratchpad/kong395/kong/` (Lua copied from the `kong:3.9.5` image). `WT/` = `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T1/`. `ARCH/` = `/Users/keshav/Projects/sage/context/finadvisor/arch/`. `T1` = the ticket file.
Parts, with more quotes: `research/chat-route.md`, `research/preserve-body-vault-plugin.md`, `research/repo-and-arch.md`. Where a part and this file differ, this file wins. Known errors in `preserve-body-vault-plugin.md`: its 400 text for a body over the limit, and its 400 for a chunked body of 1048577 bytes (see row 7).

**The spike was not run.** Every Kong behaviour below is a prediction from source. The research checker started Kong 3.9.5 once with its own small stub to test the recipe (`research-check.md`); this is marked "probe". A probe is not a result: `run.sh` decides, and the note records only what `run.sh` measured.

## Criteria

1. `env -u OPENAI_API_KEY bash backend/scripts/spikes/s_k1/run.sh` prints exactly one PASS or FAIL line per table row (14), leaves no container, and exits non-zero only if a check could not run.
2. The note's `## Model egress` has all 14 rows, each with a result (PASS, FAIL or a recorded value) and a fallback cell, and `## ADR-054 addendum` exists. Test: `test_s_k1_has_every_row`.
3. For a FAIL row the fallback is the one of the ticket, and the addendum names it (same test).
4. The rows for the six `x-ratelimit-*` headers, the two prompt cache fields and `cache_write_tokens` each print their own PASS or FAIL; a missing header or field prints FAIL; the test requires these three rows by name.
5. `cd backend && poetry run ruff check . && poetry run pytest tests/spikes` passes.

## Code today

- None of the new files exists: `WT/backend/scripts/spikes/` holds only `s_c2_cognito.py` and `s_v1_voyage.py`; `WT/docs/spikes/` holds `S-C2.md` and `S-V1.md`.
- `WT/backend/tests/spikes/test_spike_result_files.py` exists and is changed: notes are read by fixed name from `SPIKES_DIR` (:11, :19, :46), sections are cut with `re.split(..., flags=re.MULTILINE)` (:21), and the whole module is skipped outside a checkout (:9). Keep the new test in this module.
- Bash patterns: `WT/tests/compose/check_compose.sh` (`set -euo pipefail`, `mktemp -d` :18, `cleanup` + `trap cleanup EXIT` :24-33); `WT/backend/tests/docker/check_image.sh` (throwaway container with `docker run -d --rm --name`, host port `127.0.0.1::<port>` read with `docker port` :116-125, single-file mount `-v file:/path:ro` :39, `python3 -I - args <<'PY_EOF'` :74).
- Python image pin to reuse: `python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14` (`WT/backend/Dockerfile:10`).
- `kong:3.9.5` is in the local Docker cache since the probe. `run.sh` still pulls it when absent; if the pull fails: say why, exit 2 (T1:22 "stop and report").

## Arch rules

- `ARCH/deep-dive/06-interfaces-and-contracts.md` 6.5:
  - :104 "each route has one model, and embeddings use `preserve` (UNCONFIRMED; fallback: a plain Kong service with `request-transformer` that adds the key)"
  - :106 "set `ai-proxy` `max_request_body_size` and the Kong body buffer to 1 MB (ASSUMPTION); plugin default UNCONFIRMED (S-K1)"
  - :108 "the OpenAI key lives only in Kong (Kong `env` vault reference)"
  - :109 "Kong service read and write 65,000 ms; retries 0; `response_buffering=false`"
- `ARCH/deep-dive/12-ai-system.md` 12.4, :89-118: the request body to send (`reasoning_effort: "none"`, `stream_options: {"include_usage": true}`, `store: false`, strict `response_format`), and ":118 `prompt_cache_options: {"mode": "explicit"}` and `prompt_cache_breakpoint` on the last content part of the static policy ... E2-T1 must prove that Kong passes these fields."
- `ARCH/deep-dive/12-1-token-limits-and-cost.md:49`: "If Kong does not pass the headers (E2-T1), only 429 and `retry-after` drive the ladder."
- `ARCH/decision-logs.md` ADR-054 (:605 on) is where the addendum text is pasted later. The factory does not edit the arch: that is a follow-up. Style of an earlier one, :811: "Addendum S-V1 (2026-12-23): FAIL, ... ; fallback: ... Result: FinAdvisor `docs/spikes/S-V1.md`."
- Arch asks more than the ticket: "which OSS plugins load unlicensed" and "trace export" (`10-open-questions.md:11`). The ticket has no row for `key-auth` / `rate-limiting`, and puts trace export out of scope (T1:54). Do not add rows. Write this as a follow-up for E2-T5 and E2-T15.

## Library facts (Kong 3.9.5 source)

Phase order: `ai-proxy` PRIORITY is 770 (`K/plugins/ai-proxy/handler.lua:4`). Chat requests are decoded, changed and re-encoded; chat streams are parsed and written again; `preserve` leaves both bodies alone (`K/llm/plugin/shared-filters/normalize-request.lua:189-191`, `normalize-sse-chunk.lua:214-216`). nginx is 1.25.3.2 (`K/meta.lua:27`).

### The 14 questions

"Main" and "defaults" are the two Kong starts described under "Files to change", `run.sh`. Every check first requires that the stub recorded a request (else FAIL), and asserts by exact path and value.

| # | Prediction | Source | Check | False pass, and the guard |
|---|---|---|---|---|
| 1 SSE not buffered | PASS with route `response_buffering: false`; not settled for the default route | `K/runloop/handler.lua:1379-1380` `exec("@unbuffered_response")`; `K/templates/nginx_kong.lua:292` `proxy_buffering off` against `:182` `on` | Main: stub sends 4 or more small events 500 ms apart. The client stamps each `data:` line on arrival with its own clock. PASS when last minus first arrival is at least 0.8 x (N-1) x 0.5 s. Defaults: same measurement, printed as detail only | Total time alone is long even when all chunks come at the end: use the arrival spread. Large events flush nginx buffers: keep the stream under 2 KiB. The stub must not send `X-Accel-Buffering`. Read with `readline`, not `read()` (that would be a false FAIL) |
| 2 `response_format` | PASS | copied with the body, `normalize-request.lua:41-45`; no code names the field | Stub's parsed body holds the nested strict schema, equal to what was sent | "Key exists" is not enough: compare the value, and the whole body as canonical JSON (`json.dumps(..., sort_keys=True)`; key order is not kept). Control: a request with `top_k: 5` must arrive without it (`K/llm/drivers/openai.lua:24`), which proves the comparison can fail |
| 3 `reasoning_effort` | PASS | same | `"none"` arrives; a second request with `"low"` arrives as `"low"` | A stale record of an earlier request: clear the stub's records before each check |
| 4 `stream_options` + usage chunk | PASS | request: same. Response: event data goes back as the same string, `openai.lua:16-18`, `normalize-sse-chunk.lua:90-93` | Request value equal; the client's ordered list of `data:` payloads equals the stub's list exactly, with the `usage` chunk (`choices: []`) once and `[DONE]` last. Repeat with the stub cutting the usage line into two writes | A stub that always sends usage: send it only when `include_usage` is true. "Contains usage" hides repeated or merged events: compare the full list. Parse by lines: Kong writes `data: [DONE]` with no blank line after it (`normalize-sse-chunk.lua:93`); record that as detail |
| 5 `store: false` | PASS | `normalize-request.lua:41-45` | `recorded["store"] is False` | `not body.get("store")` is also true when the field was dropped: test identity |
| 6 `preserve` + `upstream_path` | PASS | path: `openai.lua:204-209` and `K/llm/drivers/shared.lua:1040-1045`; body untouched: `normalize-request.lua:189-191`; key: `openai.lua:227-231` | **Defaults start only** (no `upstream_url`): stub records `POST /v1/embeddings`, raw bytes equal to the sent bytes (odd spacing and key order on purpose), `Authorization` equal to the run's value, status 200 | With `upstream_url` set, `upstream_path` is ignored (`openai.lua:201-209`), so a check in the main start proves nothing about it. The stub answers 404 on every other path. Compare raw bytes, not JSON |
| 7 body size default | Default 8192 bytes. Over it, the chat route answers **400** `request body doesn't contain valid prompts`, not 413. 1 MB works after the two settings | default: `K/plugins/ai-proxy/schema.lua:17-20` `default = 8 * 1024`. Checked only when nginx wrote the body to disk: `K/pdk/request.lua:719-738`. The error is dropped (`parse-request.lua:41-48`), the body table is then empty (`K/llm/plugin/ctx.lua:166-170`), and `normalize-request.lua:89-91` answers. nginx buffer: `K/templates/kong_defaults.lua:91` `8k` | Chat route. Defaults: bodies of 4096, 8193, 10241, 12288, 16384, 20480 and 1100000 bytes; record the largest that passes and the first that fails, with status and message. Main: 1048576 must be 200 and reach the stub whole (this decides PASS or FAIL); 1048577 and 1500000 with Content-Length and 1048577 chunked are recorded as detail | The same 400 text comes back for a body with no `messages`: send valid JSON of the exact byte length with a real `messages` list, padded in the content, and require 200 for the small body of the same shape. nginx's own limit is a 413 (off by default, `kong_defaults.lua:90`). On a refusal the stub must have no new record. A limit below the buffer is not enforced, so the observed edge is above 8192 (probe: 10241 passes, 12288 fails): write both the schema default and the observed edge. Do not measure the limit on the embeddings route: it is not enforced there (Findings) |
| 8 custom plugin | PASS | module name keeps hyphens, `K/db/schema/plugin_loader.lua:17`, `K/db/dao/plugins.lua:162`; order `:368` | After the stream of row 4, `docker logs <kong>` holds one line `s-k1 usage prompt_tokens=<n> completion_tokens=<n> cache_write_tokens=<n>` with the stub's numbers | Row 1 must pass on the same route with the plugin on: `kong.response.get_raw_body()` would log the numbers but hold back the stream (`K/pdk/response.lua:591-604`). Use token numbers that appear nowhere else |
| 9 six `x-ratelimit-*` | PASS | no code in `K/llm`, `K/init.lua` or `K/runloop/handler.lua` names them | All six names, each with its own value, on a streamed and a non-streamed reply; a missing one is printed and makes the row FAIL | Kong's own rate limit plugin writes similar names: do not load it on a route. Six different odd values |
| 10 prompt cache fields | PASS | `messages` is the same table, `normalize-request.lua:48`; the rest as row 2 | `body["prompt_cache_options"] == {"mode": "explicit"}` and `body["messages"][0]["content"][-1]["prompt_cache_breakpoint"] == {"mode": "explicit"}` | A text search for `explicit` is satisfied by one field alone: check both exact paths. The system `content` must be a list of at least two parts (the 12.4 sample shows a string) |
| 11 `cache_write_tokens` | PASS | stream: `openai.lua:16-18`; JSON reply: the same string goes back, `openai.lua:45-46` | `usage.prompt_tokens_details.cache_write_tokens` equals the stub's number, streamed and non-streamed; one missing makes the row FAIL | Different numbers for the streamed and the non-streamed reply; require the header `X-Kong-LLM-Model` (`normalize-json-response.lua:86-90`), so the reply did come through `ai-proxy` |
| 12 `upstream_url` | PASS for both route types | `openai.lua:201-202`, `:217-219` | Main start: stub records both `/v1/chat/completions` and `/v1/embeddings` | The service `url` must not be the stub: it is `http://localhost:32000`, where nothing listens. The port must be in the URL: without one Kong uses 443 even for http (`openai.lua:219`) |
| 13 key from the env vault | PASS | `K/llm/schemas/init.lua:64-69` `referenceable = true`; name rule `K/vaults/env/init.lua:47` | Stub sees exactly `S_K1_AUTH_HEADER` (a random value per run) on both routes; both config files hold `{vault://env/s-k1-auth-header}` and not the value | The client's own header could reach the stub: the client sends a different `Authorization` on purpose. A fixed demo value could be in a file: use a random one |
| 14 `model` absent or different | chat: absent = 200, Kong adds the configured name; different = 400 `cannot use own model - must be: <name>`. `preserve`: absent = 200 and forwarded without `model`; different = the same 400 | `normalize-request.lua:100-116`, `openai.lua:22` | 4 cases, small bodies: status, body, and the `model` the stub saw (or "stub not called") | With equal names a rewrite is invisible: the "different" case uses another name, and the check shows what the stub got. Match the message, so a 400 with another cause is not counted |

### Findings later tickets need (put them in the note if `run.sh` confirms them; else mark them "from source")

- `upstream_url` must hold the full path; `upstream_path` is then ignored. `upstream_url` is not `referenceable` (`K/llm/schemas/init.lua:184`), so E2-T5 must render `OPENAI_UPSTREAM_URL` into the config.
- `max_request_body_size` is not a hard cap on the chat route: a body that fits nginx's memory buffer is never checked. With a 1 MB buffer, bodies up to about 1.31 MB with a Content-Length are expected to pass (from nginx 1.25.3 C source, web only).
- **On `preserve` it is no cap at all.** The prompt check that refuses the body is skipped there (`normalize-request.lua:85-92`), so a body over the limit is sent on to OpenAI. Its `model` is not checked either, because Kong sees an empty table (`:106-111`). From source, not run.
- An exact cap for both routes needs `KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE=1m`, which answers 413.
- `model.name` must be set on the embeddings route: without it, a body with no `model` ends in a 500 (`normalize-json-response.lua:86-88`).
- An SSE reader must accept `data: [DONE]` with no blank line after it. `event:` lines and comments do not survive the chat route.
- An unresolved vault reference does not stop Kong: the call goes upstream with an empty key (`K/db/schema/init.lua:1695-1702`).
- `KONG_DECLARATIVE_CONFIG_STRING` with multi-line YAML starts Kong with no routes, every call is 404 (probe). Use a file.
- `request-transformer` has no `referenceable` field (grep over the plugin folder: none), so the D4 fallback puts the key into the rendered config inside the Kong container.

## Files to change

All new, except the test file. No compose, settings, `.env.example`, workflow or dependency change.

### `backend/scripts/spikes/s_k1/stub_openai.py`
One stdlib file (E2-T2 extends it, E2-T5 copies it): `ThreadingHTTPServer` on `0.0.0.0:8080`, HTTP/1.1, `from __future__ import annotations`, full type hints, no `print`. Port and gap come from env (`STUB_PORT`, `STUB_CHUNK_GAP_S`, default 0.5). It reads request bodies with a Content-Length and chunked ones.
- `POST /v1/chat/completions`: with `stream: true`, chunked `text/event-stream`, 4 or more small content events, one flush per event, gap between them, then the usage event (`choices: []`) only when `stream_options.include_usage` is true, then `data: [DONE]\n\n`. With request header `X-Stub-Split: 1`, the usage line goes out in two writes with a short pause. Otherwise a JSON reply with `choices` (Kong answers 500 without it, `openai.lua:45-49`) and `usage`. Echo the received `model`.
- `POST /v1/embeddings`: a JSON reply with one short vector and `usage`.
- Both: the six rate limit headers. Every other path: 404.
- Records in memory: method, path, headers, raw body as base64. `GET /__requests` returns them, `DELETE /__requests` clears them. These two are for `run.sh` and are never recorded.
- One response-builder function per endpoint, so E2-T2 can replace the content.
- Ruff: `do_GET`, `do_POST`, `do_DELETE` hit N802 and `log_message(self, format, ...)` hits A002. Decorate them with `@override` (`from typing import override`, Python 3.12); both rules exempt it.

### `backend/scripts/spikes/s_k1/kong.yml`
Kong 3.9.5 accepted this file and the `sed` variant below (probe).
```yaml
_format_version: "3.0"
services:
  - name: llm-answer
    url: http://localhost:32000   # nothing listens here; ai-proxy sets the target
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
                  upstream_path: /v1/chat/completions
                  upstream_url: http://openai-stub:8080/v1/chat/completions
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
                  upstream_url: http://openai-stub:8080/v1/embeddings
```
Do not set `max_tokens`, `temperature`, `top_p` or `top_k` in `options` (they would override the request), and leave `logging` out (payload logging is off by default). `upstream_path` stays on the chat route so that `options` is not empty in the defaults variant.

### `backend/scripts/spikes/s_k1/plugins/kong/plugins/s-k1-hello/handler.lua`, `schema.lua`
Full text of both: `research/preserve-body-vault-plugin.md`, section (c) (they load and log the numbers: probe). What matters: integer `PRIORITY = 760` and `VERSION = "0.1.0"` are both required; read `ngx.arg[1]` only, never assign it, never call `get_raw_body`; keep a tail for a line cut between chunks; `type(u) == "table"`, because JSON `null` is not Lua `nil`; log with `kong.log.notice` (the default level is `notice`, `kong_defaults.lua:3`).

### `backend/scripts/spikes/s_k1/run.sh`
1. Header comment, `set -euo pipefail`, `mktemp -d`, `trap cleanup EXIT` before the first docker create, and `INT`/`TERM` traps that exit. `cleanup` removes both containers, the network and the temp dir, each with `|| true`.
2. Names from a prefix `fa-s-k1-$$`, label `fa.spike=s-k1` on both containers, one docker network. The stub gets the network aliases `openai-stub` and `api.openai.com`.
3. Stub: the pinned Python image, script mounted read-only, `python -u`, published on `127.0.0.1::8080` so the checks can read `/__requests`.
4. Kong: `kong:3.9.5`, plugin folder mounted at `/opt/s-k1:ro`, proxy and status port on `127.0.0.1` with random host ports. The config is a file: mount the one file with `-v "<config file>:/opt/kong.yml:ro"` and set `KONG_DECLARATIVE_CONFIG=/opt/kong.yml` (start B mounts `kong.yml` itself, start A the variant in the temp dir, readable for all: mode 644). Never use `KONG_DECLARATIVE_CONFIG_STRING`. Other env: `KONG_DATABASE=off`, `KONG_PLUGINS=bundled,s-k1-hello`, `KONG_LUA_PACKAGE_PATH=/opt/s-k1/?.lua;;`, `KONG_STATUS_LISTEN=0.0.0.0:8100`, `KONG_PROXY_ERROR_LOG=/dev/stderr`, `S_K1_AUTH_HEADER="Bearer demo-<random>"`. Never read or pass `OPENAI_API_KEY`.
5. Wait, with a limit, for 200 on `/status/ready`. On a timeout or a dead container: print `docker logs`, exit 2. Ready does not prove that the routes loaded: one small call per route must not answer 404 `no Route matched`, else exit 2.
6. **Start A, "defaults"**: `kong.yml` with the `upstream_url:`, `max_request_body_size:` and `response_buffering:` lines removed by `sed` (check that 2 lines of each went), plus `OPENAI_TEST_PORT=8080`. Kong then calls `http://api.openai.com:8080` (`K/llm/drivers/shared.lua:55,93`; works in the image: probe), which is the stub's alias. Gives rows 6 and 7 (default) and the detail of row 1. Control: a chat call must reach the stub too. If neither call does, the test hook did not work and the check could not run: exit 2, not FAIL.
7. **Start B, "main"**: `kong.yml` as it is, plus `KONG_NGINX_HTTP_CLIENT_BODY_BUFFER_SIZE=1m`, no `OPENAI_TEST_PORT`. Gives all other rows and the 1 MB part of row 7.
8. The checks are host `python3 -I -` heredocs with `http.client` (no OpenAI SDK; keep the syntax valid for an older host Python). Start A writes its results to the temp dir; start B reads them and prints the 14 lines in table order. Each line is `PASS <question>` or `FAIL <question>`; details (missing header, recorded sizes, statuses) go on indented lines that do not start with PASS or FAIL.
9. A false assertion is FAIL. An exception (connection refused, crash) is "could not run". Exit 0 when all 14 checks ran, whatever the results; else 2.
10. Print the Kong image digest (`docker image inspect`) for the note.

### `docs/spikes/S-K1.md`
`# Spike S-K1: ...`, `Date: ... Ticket: E2-T1.`, the command, the image and digest, then `## Model egress` with the 14-row table `| question | command or check | result | fallback |`, then `## ADR-054 addendum` as the last section. No bare `|` inside a cell. The question cell is the ticket's text (T1:37-50; exact strings in `research/repo-and-arch.md`). A result starts with PASS or FAIL; rows 7 and 14 may start with `recorded:`. Say that a stub proves Kong's behaviour, not OpenAI's.
Addendum: `Addendum S-K1 (<date>): ...`, one line per FAIL (question and fallback) and one per **changed** item, or `model egress confirmed`. If the predictions hold, these are changed items: the body limit (default 8192 bytes, status 400, not a hard cap on chat and, from source, no cap on `preserve`), `upstream_path` ignored when `upstream_url` is set, and a body with another `model` refused with 400.

### `backend/tests/spikes/test_spike_result_files.py`
Add `test_s_k1_has_every_row` (below).

## Tests

| Criterion | Test |
|---|---|
| 1 | Run the command of criterion 1; count the lines that match `^(PASS\|FAIL) ` = 14; exit code 0; `docker ps -aq --filter label=fa.spike=s-k1` is empty. Could-not-run path: a run with an image tag that does not exist (image name from an env knob) exits 2 and leaves no container |
| 2, 3, 4 | `backend/tests/spikes/test_spike_result_files.py::test_s_k1_has_every_row` |
| 4, "missing prints FAIL" | By hand, once: remove one rate limit header from the stub, then one cache field from the sent body, then `cache_write_tokens`; rows 9, 10 and 11 must turn FAIL. Put the output in the PR |
| 5 | `cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run pytest tests/spikes` (CI also runs the format check) |

`test_s_k1_has_every_row`: a helper `_check_s_k1(text)` asserts: both sections exist and the addendum is last; exactly the 14 question strings in order; 4 non-empty cells per row; each result starts with PASS or FAIL (rows 7 and 14 also `recorded:`); each fallback cell equals the expected text (Decision R1); the addendum has a line `Addendum S-K1 (YYYY-MM-DD):`; for each FAIL row one addendum line holds its question and its fallback; with a FAIL the text `model egress confirmed` is absent. Call it on the real note, then on changed copies inside `pytest.raises(AssertionError)`: a row removed, the `x-ratelimit-*` row renamed, a fallback changed, a PASS turned into FAIL with the addendum unchanged. Do not require PASS anywhere: a FAIL with its fallback is a valid spike result.

Guards that can fail: ruff rules `E F I N UP B A SIM` at line length 100 (`WT/backend/ruff.toml`) and `ruff format --check`; gitleaks on a key-like string (use `demo-` values, no `sk-`, no literal `Authorization: Bearer x`); `scripts/check_no_litellm.sh` if a new file says that word. No hit: mypy (`src/` only), `test_service_gate`, `test_settings`, `test_no_hardcoded_models`, `tests/ci`, `check_compose.sh` (its `kong` ban reads compose images only).

## Same-file risk

- None now: T3 runs in parallel and shares no file with this ticket.
- Later: E2-T2 edits `stub_openai.py` and `test_spike_result_files.py` and adds `kong-live.yml` and `up.sh` in the same folder; it depends on this ticket. Do not write `up.sh` here.

## Decisions

- **R1, fallback cells.** D4 replaces "TBD (report to the boss)". The texts the test expects:
  - Rows 1, 2, 3, 5, 12: `plain Kong service + request-transformer that adds the key (D4)`.
  - Rows 4, 10, 11: the same, plus `; if the field is still missing, price the call at its upper bound (D4)`.
  - Row 6: the ticket's text, `plain Kong service + request-transformer that adds the key`.
  - Row 7: `set 1 MB (arch ASSUMPTION); if 1 MB still fails, ` then the D4 text.
  - Row 8: `the api reads usage itself and llm_ledger stays the spend truth; re-plan E2-T15`. D4's plain route cannot help when a plugin does not load; arch 6.5:124 already says "`llm_ledger` in Postgres is the spend truth".
  - Row 9: the ticket's text, `the shed ladder runs on 429 and retry-after only (arch 12.15)`.
  - Row 13: the D4 text, plus `; the key is rendered into the config inside the Kong container at start`. `request-transformer` cannot take a vault reference.
  - Row 14: `record only`.
  The executor adds the row 8 and row 13 texts to `decision.md`, because D4 does not cover them.
- **R2.** The SSE row is judged on `response_buffering: false`, because arch 6.5:109 sets it for the product. The default setting is measured and shown as detail; it also shows that the check can fail.
- **R3.** Two Kong starts, not one: `upstream_path` and `upstream_url` cannot be proven in the same config, and the body default needs a start without the settings.
- **R4.** Requests are compared as parsed JSON on the chat route (Kong re-encodes) and as raw bytes on `preserve`.
- **R5.** The stub keeps its records in memory behind `/__requests` and is published on a random loopback port. The part file proposed stdout and `docker logs`; bodies over 1 MB make that fragile.
- **R6.** If Kong does not start, `run.sh` exits 2 with the log; there is no automatic reduced config. If the plugin or the vault reference is the cause, the editor takes it out by hand, runs the other rows, and records row 8 or 13 as FAIL.
- **R7.** Do not build the D4 fallback config unless a row FAILs. Its text is ready in `research/preserve-body-vault-plugin.md`, "Fallback (D4)".
- **R8.** No Enterprise licence variable is set, which is what "without a licence" means here. `key-auth` and `rate-limiting` stay out of the spike config; E2-T5 is the first to load them.

Follow-ups for the executor: paste the addendum into ADR-054 (sage repo); E2-T5 gets the body cap (both routes), rendered `OPENAI_UPSTREAM_URL`, config as a file, fail-open vault, and unlicensed `key-auth`/`rate-limiting` points; E2-T6 the `model` and `[DONE]` behaviour; E2-T8 the missing cap and model check on `preserve`; E2-T12 row 9; E2-T15 row 8 and trace export.

## Unverified

- All of the predictions above, until `run.sh` has run. The probe covered only parts of rows 1, 6, 7, 8, 11, 12, 13 and 14.
- Row 1: whether nginx holds small SSE events with buffering on is nginx C behaviour, not in the Lua.
- Row 4: `current_events` is never cleared (`parse-sse-chunk.lua:27,40`; `normalize-sse-chunk.lua:40`), so an empty chunk before the end would repeat the last events; data that arrives together with the end of the stream would be dropped (`:191`). The exact-list check shows either.
- Row 7: the 1.31 MB edge, and that nginx's 413 comes before any plugin. A chunked body of 1048577 bytes passed in the probe.
- `preserve` over the limit is proxied: from source only.
- The gzip path: Kong asks the upstream for gzip (`openai.lua:186`) and the stub answers plain. Real OpenAI replies may be gzipped. A gzipped error reply to a client that does not accept gzip, and gzipped SSE, are open: follow-up for E2-T5.
- Real OpenAI behaviour (accepts the fields, sends these header names, returns `cache_write_tokens`): no key. Demo value used: `S_K1_AUTH_HEADER="Bearer demo-<random>"`; no `OPENAI_API_KEY`.
- Ruff's `@override` exemption was read in the latest docs, not in 0.15.13; gitleaks was not run.
