# E2-T2 research: spikes S-L1 and S-E1 through Kong

Code paths are in the worktree `context/.runtime/sde/worktrees/E2-T2/` (`K1/` = `backend/scripts/spikes/s_k1/`).
Parts: `research/kong-harness.md`, `research/scripts-tests-ci.md`, `research/openai-fields.md`. This file wins where it differs from a part.
Marks: measured (S-K1 run), tried (docker trial in `research-check.md`, local stubs), source-read (Kong 3.9.5 Lua), docs (vendor page, read 2026-12-30), ASSUMPTION, UNVERIFIED.
After the checker's PASS only its own notes and trial results were added here.

## Criteria

| # | Criterion | Needs |
|---|---|---|
| C1 | Request bodies, metrics, budget abort; offline tests | `s_l1.py`, `s_e1.py`, `s_l1_passages.json`, two test files |
| C2 | `test_rerank_failure_rate`: 15 and 30 candidates, 3/1,000 PASS, 4 FAIL, fewer calls no PASS, hedge | pure failure rule and hedge in `s_e1.py` |
| C3 | Stub run: both notes hold only `UNVERIFIED` numbers and no `Verdict: PASS` | notes rendered by the scripts; `test_s_l1_s_e1_notes` |
| C4 | One line `KONG_LLM_RATE_LIMIT_PER_MINUTE: <600 or more, or TBD>` in `S-L1.md` | same test; `TBD` now |
| C5 | `up.sh stub` answers on four routes, `live` without a key exits non-zero, `down` leaves nothing | `up.sh`, `kong-live.yml`, stub change; output in the PR |
| optional | `--live` later, no code change | not run here (D5) |

## Code today

**run.sh and the key**
- Key: `export S_K1_AUTH_HEADER="Bearer demo-$RANDOM_PART"` (K1/run.sh:40). It goes to the container by name only, `-e S_K1_AUTH_HEADER` (run.sh:79), so it is not in argv.
- Render (run.sh:804-805): the image command is replaced by
  `sed "s|__S_K1_AUTH_HEADER__|$S_K1_AUTH_HEADER|" /opt/kong.yml >/tmp/kong.yml && KONG_DECLARATIVE_CONFIG=/tmp/kong.yml exec /docker-entrypoint.sh kong docker-start`, run as `sh -c "$CONTAINER_CMD"` (run.sh:79). Single quotes: the variable expands in the container.
- The template is mounted read-only at `/opt/kong.yml` (run.sh:75). Placeholder line: `headers: ["Authorization:__S_K1_AUTH_HEADER__"]` (K1/kong-fallback.yml:22).
- Embeddings uses `header_value: "{vault://env/s-k1-auth-header}"` (K1/kong.yml:45); the env vault reads the same env `S_K1_AUTH_HEADER` (measured, S-K1.md:27). One env therefore feeds both forms.
- Stub: `--network-alias openai-stub`, mounts only `stub_openai.py`, `python -u` (run.sh:55-57). Readiness: `/__requests` (run.sh:59-66). Kong readiness: `/status/ready` on container port 8100 (run.sh:78-88).
- Names `fa-s-k1-$$-*`, label `fa.spike=s-k1` (run.sh:13-15, 54). Exit status comes from a flag, not `$?` (bash 3.2, run.sh:18-31).

**Every reader of stub output** (nothing in `backend/tests/` or `tests/` imports the stub; `test_spike_result_files.py` reads only the committed `S-K1.md`)

run.sh's own `answer_body()` (run.sh:240-290) and `plain_body()` (293-297) already send `response_format` named `cited_answer`, so run.sh will hit the new stub branch, streamed and not.

| Reader (run.sh line) | What the stub must keep |
|---|---|
| start and `stub()` 60-66, 189-197 | `GET` and `DELETE /__requests` answer 200 with a JSON list |
| records 226-229 | fields `method`, `path`, `headers` (lower-case names), `body_b64`, `sent` |
| row 1 and SSE details 122-124, 305-319, 718-723 | at least 4 `data:` lines; first to last >= 1.2 s, so the 0.5 s sleep before events 1 to 3 stays (stub_openai.py:165-167) |
| row 4 371-388, usage 300-302 | caller payloads equal `rec["sent"]`; exactly one event whose `usage` is an object, with `choices == []`; `[DONE]` last |
| row 8, `USAGE_LOG` 137-139, 489-512, Lua plugin | streamed usage 7351 / 2467 / cache write 5813, once, also with `X-Stub-Split: 1` (stub_openai.py:169-173) |
| row 9 127-134, 515-531 | the six `x-ratelimit-*` values, streamed and non-streamed chat |
| row 11 548-562, fallback 731-733 | `cache_write_tokens` 5813 streamed, 6199 non-streamed `cited_answer` |
| row 7 423-437 | 200 for a chat with only `model` and `messages`, up to 1 MB |
| rows 13, 14, `routes_loaded` 576-631 | 200 for `{"probe": 1}`, a chat with no `model`, an embeddings body with only `input` |
| fallback 708-709 | 200 and a full stream when the user message is 1.5 MB of `a` with `cited_answer`: do not parse the user message in that branch |
| rows 2, 3, 5, 6, 10, 12 | read only what the stub received |

Embedding numbers are read by no check, so 1024 numbers are safe. Tried: a stub that streams JSON content through `ai-proxy` `llm/v1/chat` keeps row 4 and the usage log line right.

**Scripts and tests**
- `s_v1_voyage.py`: injected `transport` (:60), `SystemExit(message)` with only the class name or HTTP status, never a body (:39-57), `statistics.quantiles(..., n=100, method="inclusive")` with `[49]` and `[94]` (:92-98; needs at least 2 samples). Sync, no argparse. argparse and `main(argv) -> int` precedent: `backend/scripts/fit_gate.py:148-180`.
- A script that imports a sibling puts `backend/` on the path first: `sys.path.insert(0, ...)` then `# noqa: E402` (`backend/scripts/fit_gate.py:21-23`). Run as a file, `sys.path[0]` is `scripts/spikes`, so `from scripts.spikes...` fails without it.
- Tests: `IN_CHECKOUT` and `REPO_ROOT` (`backend/tests/spikes/__init__.py:3-5`); module skip, then `from scripts.spikes import ... # noqa: E402` (`test_s_v1_script.py:9-14`). `test_spike_result_files.py` opens notes by name (:19, :46, :138), no glob.
- `backend/tests/conftest.py:160-171` clears only Settings names: tests must `monkeypatch.delenv` `KONG_LLM_BASE_URL` and `KONG_LLM_API_KEY`.

**CI that touches these paths**

| Check | scripts/spikes | tests/spikes | Note |
|---|---|---|---|
| `ruff check .`, `ruff format --check .` (`.github/workflows/ci-backend.yml:60-64`; `backend/ruff.toml:1-13`) | yes | yes | line 100; E F I N UP B A SIM |
| `mypy src/` (`ci-backend.yml:66-67`) | no | no | still write full type hints |
| `pytest -m "not integration"` (`ci-backend.yml:119-121`, `Makefile:41-42`) | imported | run | do not mark the tests |
| coverage limits | no | no | none exist today (E2-T4 adds them) |
| shellcheck | no | no | not in CI |
| gitleaks on history (`ci-security.yml:82-85`) | yes | yes | also `docs/`; fake keys from letters and `-` only |
| `scripts/check_no_litellm.sh:28` | yes | yes | do not write that word |
| `backend/Dockerfile:54` | not copied | copied | why the `IN_CHECKOUT` skip is needed |
| `test_settings.py:252-260, 305-311` | no | no | fails if a new key goes into `.env.example`: add none |
| `test_service_gate.py:56, 220-227, 270-290` | no | yes | only for integration marks or the old dev password literal |

`KONG_LLM_*` and `OPENAI_API_KEY` are in neither `.env.example` nor `config.py`; reading `os.environ` in a spike script breaks no guard.

## Arch rules

- Answer body and schema: arch 12.4 (`12-ai-system.md:87-116`), `sufficient` first; explicit cache mode, "`prompt_cache_breakpoint` on the last content part of the static policy; rerank and aux calls send explicit mode with no breakpoint" (:118).
- Rerank: "Target p95 < 700 ms. Hard timeout 1,500 ms ... One call, no retry ... timeouts plus errors <= 0.3% of at least 1,000 calls ... If it fails: send a second equal call at 700 ms and use the first valid reply ... Never switch the gate off" (:58). "Ids not in the candidate set are ignored; missing or malformed scores count as a rerank failure" (:56).
- Budgets: first delta 700 / 1800 (:41), first sentence 350 / 700 (:42), embed 130 / 350 (:36); full answer p95 < 8 s (:48); 124 tok/s = 800 / 6.43 s after the first token (:52).
- L1 need: terra 0.41M, luna 0.55M tokens per minute (`12-1-token-limits-and-cost.md:34-35`).
- `/llm/*` rate limit is "a loop guard only, and must allow the ingest load" (`06-interfaces-and-contracts.md:107`).
- D11 and D12: chat routes are plain services with `request-transformer`, exact path, headers only; the scripts send `model`. D5: no live run; not measured starts no fallback.

## Library facts

**OpenAI request fields** (docs; URLs and quotes in `research/openai-fields.md` sections 1 and 2; live acceptance UNVERIFIED)

| Field | Form |
|---|---|
| cache mode | `"prompt_cache_options": {"mode": "explicit"}` (vendor SDK types for Chat Completions; the caching guide shows only Responses examples) |
| breakpoint | on a text content part: `{"type": "text", "text": "...", "prompt_cache_breakpoint": {"mode": "explicit"}}` (same source); the system message content is then a list |
| explicit, no breakpoint | "the request does not use prompt caching or create cache writes" (prompt caching guide) |
| minimum prefix | 1,024 tokens; a policy of about 1.8k real tokens qualifies |
| strict schema | `{"type": "json_schema", "json_schema": {"name": ..., "strict": true, "schema": ...}}`; name `[a-zA-Z0-9_-]`, 64 at most; every field in `required`; `additionalProperties: false` on every object; keys come out in schema order (structured outputs guide) |
| `minimum`, `maximum` | allowed on base models |
| first call with a new schema | "additional latency": one unmeasured warm-up call per model and schema (the checker did not find this sentence; harmless if wrong) |
| `stream_options.include_usage` | last chunk has `choices: []` and `usage`; an interrupted stream may lack it |
| others | `reasoning_effort: "none"` for both models, `max_completion_tokens`, `store: false`, embeddings `dimensions: 1024` |

The ticket's ASSUMPTION on the schema name and strict form is confirmed by the docs, not live.

**Usage**: `prompt_tokens`, `completion_tokens`, `prompt_tokens_details.cached_tokens`, `prompt_tokens_details.cache_write_tokens` (both optional; vendor SDK types). `prompt_tokens` includes both: ASSUMPTION.
**Delta**: first content delta = first non-empty `choices[0].delta.content`; `delta.refusal` text or `finish_reason` other than `stop` = not schema-valid.
**Headers**: `x-ratelimit-limit-requests`, `x-ratelimit-limit-tokens` (per minute: ASSUMPTION, the guide does not say it).

**Prices, USD per 1M tokens** (docs pricing page, equal to arch 12.3)

| Model | input | cached | cache write | output |
|---|---|---|---|---|
| gpt-6.1-terra | 1.00 | 0.05 | 1.25 | 5.00 |
| gpt-6-luna | 0.10 | 0.01 | 0.125 | 0.50 |
| text-embedding-3-small | 0.02 | - | - | - |

Cost = (max(0, prompt - cached - write) x input + cached x cached rate + write x write rate + completion x output) / 1e6. `cache_write_tokens` missing: price all uncached input at the write rate. `usage` missing (timeout, error, cut stream): estimated input x write rate + `max_completion_tokens` x output.
Expected live spend (ESTIMATE): `s_l1.py` $0.19, `s_e1.py` $2.98, both inside the defaults 1 and 4. With `--hedge-ms`, up to about $6: that run needs `--budget-usd 8`.

**httpx 0.28.1** (`backend/poetry.lock`; installed source read): `httpx.AsyncClient(transport=httpx.MockTransport(handler))`, the handler may be async; `httpx.Response(200, content=<async generator>)` streams, read with `client.stream(...)` and `aiter_lines()`. There is no total timeout: use `asyncio.timeout(1.5)`, which raises the builtin `TimeoutError`. Count `(TimeoutError, httpx.TransportError)` and any non-200. Default timeout is 5 s: set 65 s for answer calls. Default `Accept-Encoding` includes gzip, which embeddings need (D12).
`jsonschema` is not installed; pydantic 2.13.4 is: use `ConfigDict(extra="forbid", strict=True)` models.

**Kong 3.9.5**
- Exact path `paths: ["~/llm/answer$"]`: tried. The stub gets `POST /v1/chat/completions` with Kong's key and no `apikey`; `/llm/answer/x`, `/llm/answer/` and `/llm/answerx` get 404.
- `/llm/embeddings` answers 200 for `text-embedding-3-small` or no `model`, 400 for another one (tried).
- Upstream certificates are not verified by default (source-read, `kong/db/schema/entities/services.lua:45`, `kong/runloop/upstream_ssl.lua:44-51`; nginx default off). `tls_verify` on a service is refused for an `http` url (services.lua:61-72), so it cannot be in a file that also serves the stub. The three env values below turn it on for chat and embeddings: a self-signed or wrong-name upstream gets 502 (tried).

## Files to change

All new unless noted. No product code, no `.env.example`, no workflow, no dependency. Do not edit `run.sh`, `kong.yml` (run.sh:46-51 counts its lines), `kong-fallback.yml` or `plugins/`.

1. **`K1/stub_openai.py` (change)**, stays one stdlib file (run.sh mounts only it). Read `response_format.json_schema.name` with `isinstance` guards:
   - `cited_answer`: one fixed schema-valid JSON text, `sufficient` first, at least one sentence with a citation `S1`. Streamed: split into exactly `CONTENT_EVENTS` (4) deltas, `finish_reason: stop` on the last; usage chunk, gaps, split and headers as today. Non-streamed: the same JSON as `content`, usage as today (6199).
   - `rerank_scores` (non-streamed): parse the last message content as JSON, take the ids of `candidates` (none found: empty list), return `{"scores": [{"id": <id>, "score": <int 0-100>}]}`, for example `100 - 3 * position`. Usage of this branch only: `prompt_tokens = len(raw) // 4`, `completion_tokens = 10 * n`, `cached_tokens` 0, `cache_write_tokens` 0. Reason: with the fixed 7351 / 6199 / 2467, 2,000 calls are priced at $4.25 and the default $4 budget would abort the keyless run.
   - Anything else: today's reply. Embeddings: `[0.1] * 1024`, whatever the body says. Keep the id `chatcmpl-stub`.
   - `RECORDS` keeps every body (about 150 MB for a full `s_e1.py` stub run, ESTIMATE; gone with `up.sh down`). No cap.
2. **`K1/kong-live.yml`**: `_format_version: "3.0"`, four services, all with `retries: 0`, `read_timeout` and `write_timeout` 65000, `methods: ["POST"]`, `response_buffering: false`:
   ```yaml
     - name: llm-answer          # same block for llm-degrade and llm-aux
       url: __S_K1_UPSTREAM__/v1/chat/completions
       retries: 0
       read_timeout: 65000
       write_timeout: 65000
       routes:
         - name: llm-answer
           paths: ["~/llm/answer$"]
           methods: ["POST"]
           response_buffering: false
           plugins:
             - name: request-transformer
               config:
                 remove:
                   headers: ["Authorization", "apikey"]
                 add:
                   headers: ["Authorization:__S_K1_AUTH_HEADER__"]
   ```
   `llm-embeddings`: kong.yml:28-51 as it is, with path `~/llm/embeddings$` and `upstream_url: __S_K1_UPSTREAM__/v1/embeddings`. No `s-k1-hello`. No placeholder inside a comment (sed would write the key there).
3. **`K1/up.sh`** (executable, `set -euo pipefail`, header in run.sh style):
   - `stub|live|down`, else usage and exit 2.
   - Names `fa-s-k1-live-net`, `-stub`, `-kong`; label `fa.spike=s-k1-live` (not run.sh's). `down`: `docker info` first, then remove kong, stub, network, each `|| true`. `stub` and `live` do the same removal first, so a second start replaces the first.
   - `live`: exit non-zero on a blank `OPENAI_API_KEY` (also only spaces) before any docker call; `export S_K1_AUTH_HEADER="Bearer $OPENAI_API_KEY"`, `S_K1_UPSTREAM=https://api.openai.com`. No stub container.
   - `stub`: `S_K1_AUTH_HEADER="Bearer demo-stub"`, `S_K1_UPSTREAM=http://openai-stub:8080`; never reads `OPENAI_API_KEY`.
   - Kong: `-p 127.0.0.1:8100:8000` (host 8100 is the proxy; the container's status port 8100 is not published), `KONG_DATABASE=off`, `KONG_STATUS_LISTEN=127.0.0.1:8100`, `KONG_PROXY_ERROR_LOG=/dev/stderr`, `KONG_NGINX_HTTP_CLIENT_BODY_BUFFER_SIZE=1m`, `-e S_K1_AUTH_HEADER -e S_K1_UPSTREAM` (names only), images as run.sh:11-12.
   - Command: run.sh:804-805 with `umask 077;` and a second `-e "s|__S_K1_UPSTREAM__|$S_K1_UPSTREAM|"` (tried).
   - Live only: `KONG_NGINX_PROXY_PROXY_SSL_VERIFY=on`, `KONG_NGINX_PROXY_PROXY_SSL_TRUSTED_CERTIFICATE=/etc/ssl/certs/ca-certificates.crt`, `KONG_NGINX_PROXY_PROXY_SSL_VERIFY_DEPTH=5` (tried; the file exists in the image).
   - Ready: stub with `docker exec <stub> python -c` on `/__requests`; Kong with `docker exec <kong> bash -c` on `/dev/tcp/127.0.0.1/8100`, `GET /status/ready` = 200 (tried; the line is in `research/kong-harness.md` section 4), 120 x 0.5 s. On failure print `docker logs` with `Bearer ...` masked, remove everything, exit non-zero (flag plus EXIT trap, as run.sh:18-31).
   - Header comment: the key can be read with `docker inspect` and in `/tmp/kong.yml` inside the container; local use only.
4. **`s_l1_passages.json`**: `policy` (about 1,350 words, about 1.8k tokens; must pass 1,024), `passages` (30: integer `id` 0 to 29, `title`, `text`), `questions` (`id`, `text`, six `passage_ids`, `answerable`; exactly one `false`). Synthetic, no real firm or person.
5. **`s_l1.py`**, **`s_e1.py`**: behaviour under Decisions. Shared helpers (client, price, budget, note rendering, passage loading) live in `s_l1.py`; `s_e1.py` imports them with the `fit_gate.py:21` pattern (`parents[2]` is `backend/`).
6. **`backend/tests/spikes/test_s_l1_script.py`**, **`test_s_e1_script.py`**; **`test_spike_result_files.py` (change)**: add `test_s_l1_s_e1_notes`.
7. **`docs/spikes/S-L1.md`**, **`S-E1.md`**: written by the stub run with `--out`.

## Tests

| Criterion | Test |
|---|---|
| C1 | `test_s_l1_script.py::test_request_body`: every field above, key order `sufficient` first, breakpoint on the last policy part, `model` per route, question last. `::test_metrics`: canned SSE and a fake clock give known TTFT, first-sentence time, tok/s, 0.5 s + p95, quote accuracy (case and spaces differ = hit; wrong passage = miss). `::test_over_budget_aborts`: `SystemExit` with a non-zero code |
| C1 | `test_s_e1_script.py::test_request_body`: embeddings with `dimensions: 1024`; rerank with explicit mode, no `prompt_cache_breakpoint` anywhere in the body, 15 and 30 candidates; id checks (unknown id counted apart, missing and repeated id = failure) |
| C2 | `::test_rerank_failure_rate`: handler raises `httpx.ReadTimeout`, returns 500, returns bad scores, at 15 and 30; 3/1,000 PASS, 4/1,000 FAIL, 999 calls no PASS; hedge: first call slow or bad, second good = success |
| C3, C4 | `test_spike_result_files.py::test_s_l1_s_e1_notes`: base on the code in `research/scripts-tests-ci.md` ("Proposed assertions"), with the verdict pattern widened to `Verdict: (PASS\|FAIL)(?: \(.+\))?` (non-capturing, or `found.groups()` no longer unpacks), a check that every `Result:` line in a stub note (record-only lines too) is the `UNVERIFIED` text, and a doctored copy that must fail |
| C5 | by hand, output in the PR: `up.sh stub`; one POST per route (200; embeddings with `text-embedding-3-small`) and `/llm/answer/x` (404); both scripts without `--live`; `up.sh down`; `docker ps -aq --filter label=fa.spike=s-k1-live` empty; `env -u OPENAI_API_KEY up.sh live` non-zero |
| regression | `bash backend/scripts/spikes/s_k1/run.sh` after the stub change: 13 PASS and the one known FAIL, `response_format` |

A test that calls `main()` is a plain `def` (`asyncio.run` fails inside auto-mode async tests). `asyncio.timeout` uses the loop clock, so a patched `perf_counter` does not move it.

## Same-file risk

None open. E2-T10 (running) shares no file with this ticket (`execution.md`, wave table). E2-T5 builds its own `tests/kong/stub_openai.py`. `s_k1/stub_openai.py` is shared only with run.sh (table above).

## Decisions

1. **Notes are rendered by the scripts.** `--out PATH` writes the whole note; without it the note goes to stdout. Without `--live` the renderer writes `UNVERIFIED (stub, no OpenAI key)` for every result, so C3 holds by code and a later `--live` run needs no edit. Row shape: `## Row: <name>` with `Threshold:`, `Result:`, `Verdict:`, `Fallback:` lines; `## Record only`; `## Fallback`; the command and sample size; the addendum last. Row names: `scripts-tests-ci.md`, `NOTES`. Live: the fallback of a PASS row starts `none needed`, that of a FAIL row names the ticket's fallback. Record only, S-L1, per model: schema-valid share, output tokens, `cached_tokens`, `cache_write_tokens`, `store: false` accepted, `sufficient=false` on the unanswerable question, quote accuracy, and all luna times. Record only, S-E1: vector length, unknown ids, score range per id, share of equal top 6 sets.
2. **Stub verdict** is `Verdict: FAIL (not measured)`, and the fallback line names the ticket's fallback plus `not started (D5)`. The ticket allows only PASS or FAIL and forbids PASS here; D5 says not measured starts nothing.
3. **Budget is always on; pacing only with `--live`.** Before each call: spent + upper bound of the next call > budget means `SystemExit`. The budget must also hold if someone forgets `--live` against a live Kong. Pacing on the stub's fixed 800009 token header would make the keyless run last over half an hour.
4. **Pace** rerank at min(1,000,000, `x-ratelimit-limit-tokens`) x 0.8 tokens per minute, on estimated input plus output cap, doubled with hedging. Under 1M also avoids OpenAI's ramp rule (12-1:38). 80% is an ASSUMPTION.
5. **`--live` refuses the stub**: a chat reply with id `chatcmpl-stub` ends the run non-zero before a note is written, so stub numbers can never be written as live. Embedding replies have no id, so `s_e1.py` makes its rerank warm-up call first.
6. **Rerank contract follows E2-T9** (ticket lines 28-36): name `rerank_scores`, `{"scores": [{"id": integer, "score": integer}]}`; a repeated id, a score outside 0-100 or not an integer, a refusal and `finish_reason: length` are failures. Schema name and wrapper stay ASSUMPTION in the note.
7. **Rerank user message is JSON**, `{"question": ..., "candidates": [{"id": 0, "text": ...}]}`: the stub reads the ids from it.
8. **Rerank sends `max_completion_tokens: 1000`** (ASSUMPTION; 30 scores are about 400 tokens). The ticket names no cap; without one the cost has no upper bound. E2-T9's body has no cap: name it in the note as a point for E2-T9.
9. **Passage size**: about 100 to 150 own words per passage in the JSON, padded by the script to about 2,400 characters (about 600 tokens) with neutral text, as `s_v1_voyage.py:28-29` pads its chunk. This gives the 9k input of arch 12.9 at 15 candidates (`12-1:15`).
10. **Chat calls send `Accept-Encoding: identity`** from the script, so a compressed SSE cannot distort the first-delta time; embeddings keep httpx's gzip default (D12). This keeps the measured D4 plugin block, plus the `apikey` removal.
11. **Metrics**: one warm-up call per model and schema, not in latency, charged to the budget, its `cache_write_tokens` recorded. The unanswerable question is one extra call per model, not in latency. First sentence = first object after `"sentences"` that `json.JSONDecoder().raw_decode` accepts, counted from the first delta. Output rate = `completion_tokens` / (end - first delta), p50 against 124 (the arch sum counts time after the first token). Rerank latency = valid replies plus timeouts at their elapsed time.
12. **Failure rule in integers**: PASS when calls >= 1000 and failures x 1000 <= 3 x calls.
13. **Rate tier row** passes when terra >= 410,000 and luna >= 550,000 tokens per minute. Say in the note that the Build tier passes this and is still too small for L1 because of its $500 monthly cap (12-1:37). The rate limit line is max(600, highest `x-ratelimit-limit-requests`) with `--live`, else `TBD`.
14. **One config file, two placeholders**; TLS verification by live-only env. A `~...$` path is used because a prefix path forwards sub-paths with the key (`follow-ups/E2-T1-chat-routes.md:31`).
15. New scripts write with `sys.stdout.write` (repo rule: no `print`).
16. Document `env -u KONG_LLM_API_KEY` for the spike Kong: the chat routes drop `apikey`, the embeddings route would pass it on.

## Unverified

| Point | Value used now | Settled by |
|---|---|---|
| Every OpenAI number, field acceptance, tier, cache hits | `UNVERIFIED (stub, no OpenAI key)` | live run, E9 |
| `KONG_LLM_RATE_LIMIT_PER_MINUTE` | `TBD` (E2-T5 uses 600) | live run |
| `run.sh` with the changed stub | expected 13 PASS, 1 FAIL | the regression run in the build |
| DNS and TLS to the real `api.openai.com` | the three env values above; if a live start fails, correct the CA path, never drop verification silently | live run |
| `prompt_tokens` includes cached and write tokens; headers are per minute; abandoned calls are billed | ASSUMPTION, the cost side rounds up | live run |
