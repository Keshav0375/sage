verdict: PASS
sha: f6c317df0ac66a408715e28b76e52e28067548d7

No blocker and no fix. Four notes; none is reached by a reply OpenAI sends today or by a caller in the repo.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | tests/kong/langfuse_cases.py:156-250 (handler.lua:58) | No committed test splits a `usage` event across chunks on purpose: the stub's `X-Stub-Split` is never sent by the tracer cases | Input: `usage` cut in two chunks. A regression to `buf = chunk` is caught only if nginx happens to hand over `usage` and `[DONE]` apart (not run). The code is right today (probe below) | Send `X-Stub-Split: 1` on the generation_fields call |
| note | kong/plugins/langfuse-tracer/handler.lua:88,151,153 | Negative and fractional counts in `usage` are not treated as unknown | A prompt count of -5 is exported as input -5; a cached count of -3 out of 5 gives input 8 and a negative cached cost; 1.5 is exported as it is | In `num`, accept only whole numbers from 0 up |
| note | backend/src/llm_gateway/transport.py:63 | A bound empty-string tenant_id is hashed, not left out | Sends `X-FA-Tenant-Hash` e3b0c44298fc1c14 (hash of nothing). No code binds an empty string (auth/principal.py:129 binds `str(uuid)`) | `if not tenant_id` |
| note | tests/kong/langfuse_cases.py:410-427 (timed_calls) | Already known (history/attempt-3 N1): the streamed call is timed to its first chunk only | A plugin that holds back the end of a stream passes | none needed here |

## Worktree (run in the worktree)
`git rev-parse HEAD`
```
f6c317df0ac66a408715e28b76e52e28067548d7
```
`git status --porcelain` -> empty, before and after the review.

`git diff --stat origin/master...HEAD`
```
 .env.example                                       |   4 +-
 .github/workflows/ci-kong.yml                      |  11 +-
 backend/src/config.py                              |  10 +-
 backend/src/llm_gateway/gateway.py                 |   1 +
 backend/src/llm_gateway/transport.py               |  44 +-
 backend/tests/llm_gateway/test_trace_headers.py    | 150 +++++++
 backend/tests/llm_gateway/test_transport_ledger.py |  49 +++
 backend/tests/test_settings.py                     |  24 +-
 docker-compose.yml                                 |   3 +
 docs/ci.md                                         |   3 +-
 docs/repo-layout.md                                |   4 +-
 kong/Dockerfile                                    |   4 +-
 kong/entrypoint.sh                                 |  60 ++-
 kong/kong.yml.tmpl                                 |  15 +-
 kong/plugins/langfuse-tracer/handler.lua           | 200 +++++++++
 kong/plugins/langfuse-tracer/schema.lua            |  19 +
 tests/ci/test_ci_workflow.py                       |   2 +-
 tests/ci/test_workflow_rules.py                    |   9 +
 tests/compose/check_compose.sh                     |   1 +
 tests/kong/check_kong.sh                           |   7 +-
 tests/kong/check_langfuse_tracer.sh                | 161 ++++++++
 tests/kong/docker-compose.langfuse.yml             |  18 +
 tests/kong/langfuse_cases.py                       | 450 +++++++++++++++++++++
 tests/kong/stub_langfuse.py                        |  93 +++++
 tests/kong/stub_openai.py                          |  34 +-
 tests/kong/test_render.py                          | 139 ++++++-
 26 files changed, 1482 insertions(+), 33 deletions(-)
```

## Acceptance criteria
SH = tests/kong/check_langfuse_tracer.sh, PY = tests/kong/langfuse_cases.py, H = handler.lua. "reused" = the Docker run of history/attempt-3/review.md at this sha; "run" = run by me now. "Can fail" is from reading the asserts.

| # | criterion | code | test id | evidence |
|---|---|---|---|---|
| 1 | generation_fields | H:131-192 | SH:108 `::generation_fields` (PY:156): exact counts, cost, ids, one span per call | reused |
| 2 | headers_stripped | H:32-50 | SH:112,147 `::headers_stripped` (PY:296): 150 fillers, byte compare | reused |
| 3 | no_text_exported | H:77-86,131-192 | SH:115-123 `::no_text_exported` (PY:348): markers in OTLP and log | reused |
| 4 | langfuse_failure | H:95-125,194-198 | SH:125-142 `::langfuse_failure` (PY:410); the closed-port poll is still there at SH:134-141 | reused |
| 5 | LANGFUSE_HOST check | config.py `_langfuse_host_safe` | test_settings.py:137 `test_langfuse_host_checked_when_enabled` | run |
| 6 | headers sent; no generation spans | transport.py:53-74; gateway.py:72 | test_trace_headers.py:80 `test_headers_sent`; `git grep` for generation spans is empty | run |
| 7 | bad_host | entrypoint.sh LANGFUSE block | SH:154-160 `::bad_host` (PY:430): one log line, no value, 0 connections | reused |
| 8 | sample_flag (Kong) | H:44,133 | SH:113 `::sample_flag` (PY:310): off 0, on 1, absent 1 | reused |
| 9 | sample flag (transport) | transport.py:55-59 | test_trace_headers.py:115 `test_sample_flag` (stream and post_json) | run |
| 10 | kong_healthy_with_plugin | kong/Dockerfile, docker-compose.yml | tests/compose/check_compose.sh:146 | reused |
| 11 | config_parse | kong/kong.yml.tmpl | tests/kong/check_kong.sh:84 `::config_parse` | reused |
| 12 | tenant hash | transport.py:63 | test_trace_headers.py:125 `test_tenant_hash`; test_tracing.py:397 | run |
| 13 | tracer on every route | kong.yml.tmpl | test_render.py:201 `test_tracer_on_every_route` | run |
| 14 | CI job | ci-kong.yml `kong-plugin` | test_workflow_rules.py:192 `test_kong_gate_runs_tracer_check`, :168 `test_gate_needs_all_jobs` | run |

Run now: pytest of test_trace_headers, test_tracing, test_settings, test_transport_ledger -> 155 passed; test_render.py -> 16 OK; tests/ci -> 72 OK.

## Odd inputs
The real handler.lua was loaded with `resty` in kong:3.9.5 (`--network none`, mounts read-only) with fake `kong`, `ngx` request/reply and queue, so this proves the Lua logic and not nginx chunking. Script: scratchpad p/probe.lua.

| input | result | deciding line |
|---|---|---|
| SSE cut in two at every byte (209 cuts), and one byte per chunk | same export every time | H:58 |
| CRLF, no final newline | usage read | H:82 (no line split) |
| escaped `"usage": {}` in reply text | not matched | H:82 |
| `usage` null or empty object | no counts, no cost | H:82, H:152 |
| usage in two events; object then null | last object wins | H:82 |
| empty body, or no body_filter call | one record, status only | H:52, H:79 |
| HEAD | not run; the routes allow POST only (test_render asserts it), so Kong answers 404 with no plugin | kong.yml.tmpl |
| refused before access (Kong 401, 429) | no record | H:133 |
| 4xx, 5xx | level ERROR, http_status, no counts | H:171-174 |
| zero counts | input 0, output 0; no cost without a cached count | H:152, H:157 |
| negative, float | exported as they are (note 2) | H:88 |
| count sent as a string, or 1e999 | omitted | H:88; pcall at H:195 |
| cached above prompt | cached and cost left out | H:151 |
| cached equal to prompt | input 0, cost right | H:151-163 |
| null prompt details, completion missing | unknown value and cost left out | H:148, H:157 |
| usage more than 4 KiB before the end (plain reply) | counts left out; OpenAI puts usage at the end | H:60 |
| gzip split; gzip truncated | read; left out without error | H:59-63, H:79 |
| two `X-FA-Trace-Sample` headers, both 0 | header removed, call sampled; the api sends one | H:38, H:44 |
| underscore `x_fa_` header | removed | H:36-37 |
| traceparent in upper case, zero id, version 01 | new trace id, no parent | H:25-28 |

## Gateway headers, half-bound context (run)
| bound | headers beside Trace-Sample |
|---|---|
| request_id only | Request-Id |
| tenant_id only (str or UUID) | Tenant-Hash, same value for both |
| tenant_id empty string | Tenant-Hash of nothing (note 3) |
| request_id not a str, traceparent not a str | none |
| traceparent `00-x`, trace_sample False | Sample 0, traceparent as bound (the plugin rejects it, H:26) |

Prompt-Version goes only for answer and degrade (transport.py:64). Explicit arguments win over the context, key by key (transport.py `_ids`).

## Checked and fine
- Scope: every file in the stat serves the ticket or D17. The one change outside tracing (null `max_completion_tokens` in the ledger estimate) has its own test (test_transport_ledger.py, run).
- No weakened gate seen in the diff: no skip, xfail or lowered limit.

## Not checked
- check_langfuse_tracer.sh, check_kong.sh, check_compose.sh, integration tests -> not repeated, reused as above.
- Whether generation_fields would fail with `buf = chunk` -> needs the Docker suite.
- HEAD against a running Kong; real Langfuse and OpenAI (E9-T3).
- ruff, mypy -> reused from attempt 3.
