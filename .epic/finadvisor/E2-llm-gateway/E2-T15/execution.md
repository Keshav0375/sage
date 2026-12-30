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
