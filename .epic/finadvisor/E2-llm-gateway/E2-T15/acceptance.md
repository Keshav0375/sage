verdict: PASS
sha: f6c317df0ac66a408715e28b76e52e28067548d7

All runs below are from this accept step, on the ticket worktree through `worktree.py run`. Script = `tests/kong/check_langfuse_tracer.sh` (run once, exit 0, 7 `ok:` lines); asserts read in `tests/kong/langfuse_cases.py` and the script.

| criterion | met / not met / after merge | evidence |
|---|---|---|
| 1 generation_fields | met | script ok. `case_generation_fields`: exactly 1 generation per call, route, model, usage 6351/1000/2467, cost 0.018736, first chunk and end times, status 200, prompt_version, request_id, tenant hash, traceparent trace and parent ids; the embeddings call gives the 2nd |
| 2 headers_stripped | met | script ok. `stripped`: all 5 routes (chat plain and streamed), 150 filler headers, stub sees no `x-fa-`/`x_fa_`, client bytes equal stub bytes (embeddings after gunzip); repeated with keys unset, 0 Langfuse connections |
| 3 no_text_exported | met | script ok. Ten marker halves (system, user, reply, embeddings input, error) in no OTLP body and no Kong log line at info level. Own probe: 0 marker hits in 2 export bodies and 64 log lines |
| 4 langfuse_failure | met | script ok: 401, hang, 500, closed port; each timed call < 1.0 s (streamed: first chunk), same bytes, an export to the closed port was tried. Own probe with stub hanging 30 s: answer 0.007 s, embeddings 0.051 s; streamed answer first chunk 0.047 s, end 1.520 s (the stub's own 3 x 0.5 s gaps) |
| 5 host checked when enabled | met | `test_settings.py::test_langfuse_host_checked_when_enabled` PASSED; asserts both bad hosts fail naming `LANGFUSE_HOST` without the value, disabled `REPLACE_ME` boots |
| 6 headers sent, no api generation | met | `test_trace_headers.py::test_headers_sent` PASSED; `git grep -nE "as_type=.generation" -- backend/src` exit 1, no output |
| 7 bad_host | met | script ok: unset, `REPLACE_ME`, userinfo, http without upstream: Kong healthy, exactly 1 log line naming `LANGFUSE_HOST`, value absent, 0 Langfuse connections, `x-fa-` removed on the 200 cases |
| 8 sample_flag | met | script ok. `case_sample_flag`: generations off=0, on=1, absent=1; stub never sees the header |
| 9 test_sample_flag | met | `test_sample_flag[stream]` and `[post_json]` PASSED |
| 10 kong_healthy_with_plugin | met | `bash tests/compose/check_compose.sh` exit 0, `ok: check_compose.sh::kong_healthy_with_plugin` |
| 11 config_parse | met | `bash tests/kong/check_kong.sh` exit 0, parse successful offline=false and true, `ok: check_kong.sh::config_parse` and `all`; `langfuse-tracer` is on every service of `kong/kong.yml.tmpl` |
| 12 tenant hash | met | `test_trace_headers.py::test_tenant_hash` and `test_tracing.py::test_turn_completes_without_a_tracer` PASSED |
| 13 tracer on every route | met | `tests/kong/test_render.py` 16 OK including `test_tracer_on_every_route` (route prices; 4 plugins, 5 on embeddings, which replaces "four per route") |
| 14 kong-plugin job | met | `test_kong_gate_runs_tracer_check`, `test_gate_needs_all_jobs` ok. Broken in scratch copies: command replaced gives 1 failure, `needs` entry removed gives 2. The job on a real runner is the PR's CI |
| D17.1 `KONG_LOG_LEVEL_FILE` refused | met | `test_debug_log_variables_refused` ok; built image: exit 1, names the variable, 0 demo-key hits |
| D17.2 `KONG_*ERROR_LOG` refused | met | same test (proxy, http, main, location, lower case, proxy_error_log, `_FILE`); built image with PROXY, HTTP, STREAM: exit 1, 0 key hits. The image's own location value passes (stack healthy) |
| D11/D12 gzip embeddings count (replaces Accept-Encoding identity) | met | own probe: stub received `accept-encoding: gzip, identity` (it gzips when asked), client got 200 gzip, complete (1024 floats, equal to the stub's), exported input 7351, cost 0.00014702 |
| D11 tail buffer, usage on D4 route, trace export | met | criterion 1; `handler.lua` `keep`/`usage_of` |

Other checks: tree clean before and after, HEAD equals the sha of tests.md and review.md; 26 files, all ticket work; no key or `.env` in the diff; no TODO, FIXME, skip, xfail or noqa added; no Claude attribution. Three `# type: ignore[...]` are added, all in test code (mypy gate covers `src/`). `tests/ci` 72 OK; `make test-unit` 912 passed. Not repeated here: `make test-integration`, ruff, mypy (tests.md commands 5 and 13).

## Follow-ups (after merge, needs a human, or unverified with demo values)
- UNVERIFIED with demo values: real OpenAI, authenticated export to real Langfuse (E9-T3).
- `kong-plugin` on a GitHub amd64 runner: PR checks; `backend-gate`, `kong-gate` and others per D14.
- Owner step: make `kong-gate` required (D3). D17 item 3 stays with E7-T8.
- Filed: `follow-ups/E2-T15-{bind-ids-before-rerank,client-request-id,export-stop,kong-env-debug-injection,kong-stop-timeout,tracer-test-hardening}.md`. review.md notes M1 to M5 stand; none fails a criterion.
