## Tests written

sha: 1c3528a (branch `feat/E2-T15-langfuse-generation-spans`, edits A1 to A11 of plan.md)

Seen on 2026-12-30 with no product code. Backend unit (`-m "not integration"`): 16 failed, 873 passed.
`tests/kong` unit: 16 tests run, 59 failed subtests and 4 errors. `tests/ci`: 72 run, 3 failed.
`check_kong.sh` (all): exit 0 with the changed stub. `C` = criterion number of plan.md.

### Backend

| Test | C | Failure today | Why it is the missing behaviour |
|---|---|---|---|
| `tests/llm_gateway/test_trace_headers.py::test_headers_sent` | 6 | no `x-fa-*` header on the request | the transport sends only `apikey` |
| `::test_sample_flag[stream, post_json]` | 9 | `x-fa-trace-sample` is None, not `1` | header not sent |
| `::test_tenant_hash` | 12 | `x-fa-tenant-hash` is None | header not sent |
| `::test_unsafe_header_values_dropped` (10 cases) | - | the control `x-fa-trace-sample == "1"` is None | header building does not exist |
| `tests/llm_gateway/test_transport_ledger.py::test_null_max_completion_tokens_is_estimated` | E2-T7 note | no ledger row | `int(None)` raises in `_append` |
| `tests/test_settings.py::test_langfuse_host_checked_when_enabled` | 5 | did not raise for `http://langfuse.example.com` | no host rule |

Pins that pass today, on purpose (plan A2): `test_ids_are_read_at_stream_open`, `test_usage_on_a_chunk_with_choices_is_estimated`.
`test_tracing.py::test_turn_completes_without_a_tracer` passes unchanged (C12).
`test_enabled_with_keys_ok` now uses an https host and passes.

### `tests/kong/test_render.py`

| Test | C | Failure today |
|---|---|---|
| `test_tracer_on_every_route` | 13 | 3 or 4 plugins, not 4 or 5; `KeyError: 'langfuse-tracer'` |
| `test_routes_and_plugins` | 13 | `langfuse-tracer` missing from each route |
| `test_bad_langfuse_host_turns_export_off`, `test_blank_langfuse_key_turns_export_off` | 7 | 0 "Langfuse export is off" lines, not 1 |
| `test_good_langfuse_host` | 7 | `KeyError: 'langfuse-tracer'` |
| `test_debug_log_variables_refused` (8 names) | D17 | render exits 0: nothing is refused |
| `test_placeholder_in_value_refused` (4 chat models) | 13 | exit 0: the chat model names are not rendered or checked |
| `test_compose_langfuse_env` | 11 | `LANGFUSE_HOST: ${LANGFUSE_HOST:-}` not in compose |
| `test_image_settings` | 13 | no `COPY --chmod=0755 plugins/langfuse-tracer` |

### `tests/ci`

| Test | C | Failure today |
|---|---|---|
| `test_workflow_rules.py::test_kong_gate_runs_tracer_check` | 14 | `'kong-plugin' not found` in `ci-kong.yml` jobs |
| `test_ci_workflow.py::test_every_job_is_present`, `::test_every_job_has_a_timeout` | 14 | `job kong-plugin not found` |

### `tests/kong/check_langfuse_tracer.sh` (with `langfuse_cases.py`, `stub_langfuse.py`, `docker-compose.langfuse.yml`)

The script stops at the first failure (`generation_fields`, exit 1). The other cases were seen with a scratch copy
whose `fail` does not exit.

| Case | C | Failure today |
|---|---|---|
| `generation_fields` | 1 | no generation for the request id within 15 s |
| `cost_unknown` | 1 | no generation within 15 s |
| `headers_stripped` (keys set and unset) | 2 | the OpenAI stub saw all `x-fa-*` and `x_fa_under` |
| `no_text_exported` | 3 | no generation within 15 s (the positive control) |
| `langfuse_failure` | 4 | mode `401`: no generation within 15 s; no `langfuse_drop` line. Closed port passes today (nothing is exported) |
| `bad_host` (4 hosts) | 7 | 0 log lines name `LANGFUSE_HOST`, not 1; the stub saw `x-fa-*` |
| `sample_flag` | 8 | the OpenAI stub saw `X-FA-Trace-Sample` |

Not reached today, so first proven in the build: the span field asserts, the `hang` and `500` modes (the `500`
priming wait is up to 150 s), the `sample_flag` counts, the OTLP marker scan.
Checked apart with a scratch run: the raw bytes through Kong equal the stub's on the four chat routes, plain and
streamed; the Langfuse stub records and counts; 150 filler headers reach the OpenAI stub.

### Scripts that only print the case name (A9, A10)

| Case | C | State today |
|---|---|---|
| `check_kong.sh::config_parse` | 11 | passes (the tracer is not in the config yet; `test_render.py` covers that) |
| `check_compose.sh::kong_healthy_with_plugin` | 10 | not run; one `echo` line added |

### Differences from plan.md and notes

- N1: in `hang` and `500` one call goes first and the case waits until its POST is at the stub, then times five calls.
  In `500` that POST waits behind the `hang` batch until the queue drops it, so this adds about 60 to 90 s.
- N2: `headers_stripped` compares the whole raw body (SSE framing included) with the stub's own body for the same
  request. HTTP chunk boundaries are not compared (hop-by-hop, Kong re-frames).
- In the 150-header calls `apikey` is sent first: Kong's `key-auth` reads only the first 100 headers (from Kong's
  behaviour as known, not tried the other way).
- `check_langfuse_tracer.sh` uses `"${WORK:?}"` in its clean-up; `check_kong.sh` still has the unguarded `rm "$WORK"/*.log`.

## Attempt 1

sha: b4b1bbc (on the test commit 1c3528a; 13 files; tree clean)

### Edits (part B of plan.md)

- B1 `backend/src/config.py`: `_langfuse_host_safe` and the `ValidationInfo` import, between `_url_safe` and `_kong_url_safe`.
- B2, B3 `transport.py`, `gateway.py`: `_trace_headers`, `prompt_version` on `stream` and `post_json`, `headers` on `_send`, the `max_completion_tokens: null` fix.
- B4, B5 `kong/plugins/langfuse-tracer/{schema,handler}.lua`: schema copied unchanged; handler from the checked probe plus items 1 to 8.
- B6 to B8 `kong/Dockerfile`, `kong.yml.tmpl`, `entrypoint.sh` (five `check_model`, Langfuse block, D17 refusal). `require_key` now uses `unfilled()`.
- B9 to B12 `docker-compose.yml` (`kong` only), `.env.example` (comment), `ci-kong.yml` job `kong-plugin`, `docs/ci.md`, `docs/repo-layout.md`.
- No test file changed. `config.py`, `docker-compose.yml` and `.env.example` edits are in the places the plan names; `test_settings.py` not touched.

### Commands (each through `worktree.py run E2-T15`)

| # | Command | Summary line |
|---|---|---|
| 1 | `poetry install --with dev` | `No dependencies to install or update` |
| 2 | `unittest discover -s tests/kong` | `Ran 16 tests ... OK` |
| 3 | `unittest discover -s tests/ci` | `Ran 72 tests ... OK` |
| 4 | pytest, the five files of the plan | `173 passed, 2 warnings` |
| 5 | ruff check, format check, mypy src/ | `All checks passed!`, `139 files already formatted`, `Success: no issues found in 41 source files` |
| 6 | `make test-unit` | `889 passed, 131 deselected, 4 warnings` |
| 7 | model lifecycle and gate checks | `gate-committed: thresholds match RERANK_MODEL=rerank-3-lite` |
| 8 | `scripts/check_no_litellm.sh` | exit 0 |
| 9 | `git grep -nE "as_type=.generation" -- backend/src` | no output, exit 1 (pass) |
| 10 | `tests/kong/check_kong.sh` | `ok: check_kong.sh::config_parse`, `ok: check_kong.sh all` |
| 11 | `tests/kong/check_langfuse_tracer.sh` | exit 0; `ok:` for generation_fields, cost_unknown, headers_stripped, sample_flag, no_text_exported, langfuse_failure, bad_host |
| 12 | `tests/compose/check_compose.sh` | exit 0; `ok: check_compose.sh::kong_healthy_with_plugin` |
| 13 | `make test-integration` | `131 passed, 889 deselected` |

The warnings in 4 and 6 are unawaited `AsyncMock` coroutines in `src/db/rls.py:76`, code this ticket does not touch.

### handler.lua safety list: how it was checked

- Read, and `grep -nE "kong\.log|ngx\.log|print\(|ngx\.arg|pcall|ngx\.sleep|error\("`: six log calls, all of the allowed forms
  (`status_<code>`, `queue_full`, `enqueue_failed`, `internal`, `body_filter failed`), none with a value of the call, config or reply;
  `ngx.arg[1]` is only read; `body_filter`, `log` and `post` run in `pcall`.
- `access`: header strip first, pattern checks and `traceparent` only; no random bytes, JSON or network.
- Queue entry: span ids, name, times, status code, model and route from the config, three token numbers, cost, status, and
  request id, prompt version and tenant hash that passed the header pattern.
- Fault injection on a scratch image (not committed): `keep` and `post` raise on every call, `record` raises on route `aux`, two of the
  messages holding the secret key. Plain and streamed calls on `answer` and `aux`: all 200 with the complete reply. Log: only
  `langfuse_tracer body_filter failed`, `export failed: internal error`, `langfuse_drop reason=internal count=1`;
  0 lines with the raise text or the secret.

### Decisions

- The first chunk time is stored as an absolute `ngx.now()`, not as an offset from the request start: same value, less code.
- `record` returns for "keys or host unset" before it reads the reply.

### Not proven here

- Full queue (`reason=queue_full`) and the 8 MiB gzip limit: no test; the research probe ran the full-queue count.
- Real Langfuse and real OpenAI: stub only (E9-T3). amd64: first run by CI.
- Nginx adds the request line to a plugin log line written during a request, so a caller's query string would show in the
  failure lines. The gateway sends no query string.
