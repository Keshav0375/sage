verdict: PASS
sha: b4b1bbce8b1e9bac929b1fa77c2a109656a46cd7

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | tests/kong/langfuse_cases.py:202-207 | Time to first chunk is only bounded by `first >= start` and `end - first >= 1 s`; the stub sends its first event at once | A handler that reports the request start as `completion_start_time` passes (by trace of the asserts) | Delay the stub's first event and assert `first - start >= delay` |
| note | kong/plugins/langfuse-tracer/handler.lua:157 | Of the three unknown-count branches only `cached > prompt` has a test (`cost_unknown`); cached absent and completion absent do not | `cached or 0` or `completion or 0` would send a guessed cost and every test passes. The code today is right (mock run: no `cost_details`) | A stub header that omits `prompt_tokens_details` or `completion_tokens` |
| note | handler.lua:71, 195, 117-120, 190 | No repo test reaches the `pcall` in `body_filter` or `log`, the `queue_full` count or `enqueue_failed` | Removing any of them passes all tests. The repo has no Lua harness; I ran them in a mock (below) and they behave | A small resty harness in `tests/kong`, if wanted |
| note | tests/kong/check_langfuse_tracer.sh:127-135 | `grep -q langfuse_drop` accepts any drop reason; the closed-port stack asserts only speed and bytes | A `reason=internal` line satisfies the 401 check; an export turned off on stack B also passes it | grep `reason=status_401`; on stack B require the queue's "could not process entries" warning |
| note | tests/kong/test_render.py:239-262 | No `https://u@host` value (userinfo without password) | Tried: adding `@` to the entrypoint's host class keeps the suite green; `u:p@host` is still refused only because of the port check. The code today refuses both | Add `https://u@host.example` to the list |
| note | handler.lua:60-64 | The gzip buffer is rebuilt on every chunk (quadratic) | Measured: 3 ms at 0.6 MiB, 51 ms at 2 MiB, 0.5 s of worker CPU in total at 8 MiB. Needs replies far above the default `EMBED_BATCH_SIZE=64`; the setting allows 1000 | Collect chunks in a table and `concat` in `log` |
| note | kong/entrypoint.sh:53-56 | The four chat model names are now checked with `[A-Za-z0-9._-]` | A fine-tuned id (`ft:...:...`) in `ANSWER_MODEL` stops Kong at start; before this change Kong ignored the variable. Pinned models pass | Allow `:` when such a model is ever used |

## Acceptance criteria

H = kong/plugins/langfuse-tracer/handler.lua; S = tests/kong/check_langfuse_tracer.sh; C = tests/kong/langfuse_cases.py; T = backend/tests/llm_gateway/test_trace_headers.py. Script cases are judged by reading; I did not run them.

| # | Criterion | Code | Test id |
|---|---|---|---|
| 1 | one generation per call, all fields | H:130-192 | S::generation_fields (C:156), S::cost_unknown (C:252) |
| 2 | headers stripped, client bytes equal | H:32-52, 68-76 | S::headers_stripped (C:296; S:112, 140) |
| 3 | no text exported or logged | H:95-113, 145-187 | S::no_text_exported (C:348; S:115-123) |
| 4 | Langfuse failure adds no wait | H:95-128, 188-197 | S::langfuse_failure (C:402; S:125, 133) |
| 5 | LANGFUSE_HOST checked when enabled | backend/src/config.py:279-285 | test_settings.py::test_langfuse_host_checked_when_enabled:137 |
| 6 | headers on stream and post_json; no api generation spans | transport.py:53-73, 159, 190; gateway.py:72 | T::test_headers_sent:80; the `git grep` prints nothing (run) |
| 7 | bad host: healthy, one line, no export | entrypoint.sh:69-90 | S::bad_host (S:147-153); test_render.py::test_bad_langfuse_host_turns_export_off:239, ::test_good_langfuse_host:267, ::test_blank_langfuse_key_turns_export_off:279 |
| 8 | sample flag followed | H:44, 133 | S::sample_flag (C:310) |
| 9 | gateway sends the flag | transport.py:55-59 | T::test_sample_flag:115 |
| 10 | compose healthy with plugin | kong/Dockerfile | check_compose.sh::kong_healthy_with_plugin (not run here) |
| 11 | config parse with tracer on every route | kong.yml.tmpl | check_kong.sh::config_parse (not run here); test_render.py::test_compose_langfuse_env:382 |
| 12 | tenant hash; tracing test passes | transport.py:63 | T::test_tenant_hash:125; test_tracing.py::test_turn_completes_without_a_tracer:397 (passed) |
| 13 | tracer on every route with prices (4 chat, 5 embeddings, per decision.md) | kong.yml.tmpl | test_render.py::test_tracer_on_every_route:201 |
| 14 | CI job runs script, gate needs it | ci-kong.yml:58-69 | test_workflow_rules.py::test_kong_gate_runs_tracer_check:192, ::test_gate_needs_all_jobs:168 |
| D17 | refuse the debug-log variables | entrypoint.sh:96-107 | test_render.py::test_debug_log_variables_refused:285 |

## Breaks tried (copy of the tree in the session scratchpad)

Control run: 134 passed.

| Break | Result |
|---|---|
| ignore the sample flag | red: test_sample_flag (both methods) |
| send 0 when `trace_sample` is unbound | red: 13 tests |
| prompt_version on any role | red: test_headers_sent |
| raw tenant id instead of hash | red: test_headers_sent, test_tenant_hash |
| no header value filter | red: 10 tests |
| gateway drops prompt_version | red: test_headers_sent |
| revert the null max_completion_tokens fix | red: test_null_max_completion_tokens_is_estimated |
| remove the host check; check it also when disabled | red: test_langfuse_host_checked_when_enabled |
| swap offline prices | red: test_tracer_on_every_route |
| tracer off the aux route | red: test_render |
| allow http without stub upstream | red: test_bad_langfuse_host_turns_export_off |
| allow KONG_LOG_LEVEL_FILE; widen the image exception | red: test_debug_log_variables_refused |
| remove the CI command; remove the `needs` entry | red: test_workflow_rules |
| allow `@` in the host | green (note above) |

Script breaks, by trace of the asserts:

| Break | Caught by |
|---|---|
| no header strip, or only the first 100 headers | C:296 `leaked` (150 filler headers go first) |
| ignore the sample flag in the plugin | C:310 counts `off: 1` |
| swap a price on answer or embeddings | C:156 `expect_cost` |
| drop the `cached > prompt` guard | C:252 usage and no-cost checks |
| drop the 413 guard | C:310 counts `too_large: 1` |
| retry a 401 | C:402 `only_span` sees more than one |
| text in the export or the Kong log | C:348 and S:116-122 |
| synchronous export | C:402 1 s bound in `hang` |
| drop the body_filter pcall; drop the log pcall; drop the queue_full line; TTFC = request start; `or 0` on unknown counts | passes unseen (notes above) |

## Cases: what breaks each, what passes unseen

| Case | Fails on | Passes unseen |
|---|---|---|
| generation_fields | missing or wrong field, price, trace id, auth, extra text attribute | TTFC = start; wrong prices on degrade, aux, offline (test_render covers them) |
| cost_unknown | dropped cached guard | the other unknown counts |
| headers_stripped | leak, changed bytes, export without keys | - |
| sample_flag | flag ignored, header forwarded, 413 guard gone | - |
| no_text_exported | text in a span or an info log line | text logged only at debug |
| langfuse_failure | call slowed or changed, 401 retried | which drop line; closed port never attempted |
| bad_host | Kong down, second line, value logged, export sent | - (E1, E2 have no target, so "no export" is trivial there) |
| T tests, test_render, workflow tests, test_settings, the 3 ledger tests | see breaks above | `u@host`; `ids_are_read_at_stream_open` and `usage_on_a_chunk_with_choices` pin old behaviour and were not broken |

## Checked and fine
- Unit suites -> tests/kong: 16 OK; tests/ci: 72 OK; test_trace_headers, test_transport_ledger, test_settings, test_tracing, test_import_rules: 173 passed; `make test-unit`: 889 passed, 131 deselected.
- handler.lua phases -> run in a mock under `resty` of the pinned Kong image (`--network none`, mocked ngx, kong, Queue, resty.http): normal and 7-byte split give the same span; empty chunk, cut SSE frame, `usage: null`, `prompt_tokens: null`, bad gzip: no usage, no cost; no cached details or no completion: no cost; cached > prompt: no cached key, no cost; 400, 500, 499, service 413: ERROR and `HTTP n`; Kong 413, refused call, sample 0, empty key: nothing queued; full queue: `langfuse_drop reason=queue_full count=1` once; enqueue failure, body_filter raise, log raise: one fixed line each.
- queue handler -> 200 true; 401 true with drop line; 408, 429, 302, 503, no response, throw: false with fixed text; the peer's error text never appears.
- Hard rule, no text -> entry holds numbers, config names, `HTTP n` and pattern-checked header values only; no log call takes a variable beyond a status or count (H:73, 109, 119, 190, 196).
- Hard rule, no delay or change -> `ngx.arg` never assigned; export runs in the queue timer; `log` runs after the bytes. `access` is deliberately not caught (fail closed) and does no network.
- transport.py -> unbound context sends only `X-FA-Trace-Sample: 1`; non-string or unsafe values left out; `_trace_headers` cannot raise. Both callers (gateway.py:72, retrieval/embeddings.py:273) work; no other signature caller.
- config.py -> `langfuse_enabled` is declared before `langfuse_host`, so `info.data` holds it; empty host still gets the missing-values message.
- Queue API -> `Queue.is_full(conf)` and the drop-oldest behaviour match research/probe/queue/src/kong/tools/queue.lua.
- Scope -> every hunk maps to the ticket, plan or decisions; no skip, noqa or lowered limit; the new `type: ignore` lines are in test and stub code only.
- Docs -> docs/ci.md (three jobs, kong-plugin row) and docs/repo-layout.md match the code; `.env.example` comment matches.

## Not checked
- check_langfuse_tracer.sh, check_kong.sh, check_compose.sh, make test-integration -> no Docker stacks in this review (infra and security reviewers run them).
- ruff, mypy -> not run in this review.
- Real Langfuse and OpenAI -> no paid or live call; UNVERIFIED until E9-T3.
