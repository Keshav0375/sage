---
key: "E2-T15"
title: "Add the langfuse-tracer Kong plugin for one generation per model call"
type: "story"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "done"
depends_on: ["E2-T5", "E2-T7"]
arch_refs: ["deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "deep-dive/09-observability.md#91-tracing", "deep-dive/09-observability.md#93-langfuse-hobby-and-unit-budget", "decision-logs.md#adr-054-model-egress-through-kong-custom-langfuse-tracer-plugin"]
issue: {"repo":"Keshav0375/FinAdvisor","number":378,"id":7043458344,"node_id":"I_kwDOSfd6OM8AAAABo9KlKA","url":"https://github.com/Keshav0375/FinAdvisor/issues/378"}
branch: "feat/E2-T15-langfuse-generation-spans"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/545"
updated: "2026-12-27"
---
## Summary
A custom Kong plugin sends one Langfuse generation for every `/llm/*` call, without any text, and the gateway sends the `X-FA-*` headers the plugin reads and removes, including the sample flag it follows.

## Description
Arch (ADR-054): "one Langfuse generation per `/llm/*` call ... never prompt, passage or answer text ... a Langfuse failure never delays or fails a model call ... The api keeps the Langfuse SDK for pipeline spans and scores and emits no generation spans. `llm_ledger` in Postgres stays the spend truth." Paths are relative to the FinAdvisor repo. Read `docs/spikes/S-K1.md` first (custom plugin loading, reading `usage` in `body_filter`); where it differs from this ticket on Kong behaviour, the spike wins.

**Plugin** (new `kong/plugins/langfuse-tracer/handler.lua`, `schema.lua`)
| Phase | Rule (06 6.5 contract) |
|---|---|
| `access` | read `X-FA-Request-Id`, `X-FA-Prompt-Version`, `X-FA-Tenant-Hash`, `X-FA-Trace-Sample`, keep them in `kong.ctx.plugin`, remove every `X-FA-*` header before upstream; read `traceparent` |
| `body_filter` | never change the bytes; note the time of the first chunk; streams: buffer by SSE line and take the `usage` object; other replies: take `usage` from the JSON body |
| `log` | if `X-FA-Trace-Sample` is `0`, stop: export nothing (absent or any other value = `1`); else put one record in a bounded `kong.tools.queue` (default queue limits of Kong); the handler exports batches as OTLP HTTP/JSON, generation name `llm.<route>` (degrade calls show apart) |
- Sampling (arch 6.5): "the plugin follows the sample flag `X-FA-Trace-Sample: 1\|0` that the api sends on `/llm/*` (absent = 1), so it samples the same traces as the SDK". The plugin does not hash or draw by itself.
- Export: `POST {LANGFUSE_HOST}/api/public/otel/v1/traces`, Basic auth with the public and secret key. Use the attribute names in https://langfuse.com/integrations/native/opentelemetry (check them there) so the span is a generation.
- Fields: route, model, prompt / cached / completion tokens, cost, latency, time to first chunk, HTTP status, `prompt_version`, `request_id`, hashed tenant. A missing value is omitted, never guessed. Cost = (prompt - cached) x in + cached x cached-in + completion x out, per million.
- Trace: with a valid `traceparent`, use its trace id and parent span id; else make new ids.
- No request or response text enters the record, the queue or a log line.
- Failure: queue full = drop and count (`langfuse_drop` log); export errors are logged without body and never touch the call. Keys or host unset or placeholder: no export, headers still removed.
- Schema: `route`, `model`, `price_in`, `price_cached_in`, `price_out`, `langfuse_host`, `public_key`, `secret_key` (keys `referenceable`, from the Kong `env` vault).
- Set `Accept-Encoding: identity` upstream so the body can be read (ASSUMPTION).

**Image and config** (from E2-T5)
- `kong/Dockerfile`: copy the plugin into the Lua plugin path; `KONG_PLUGINS=bundled,langfuse-tracer`; image stays `USER kong`.
- `kong/kong.yml.tmpl`: enable it on all five `/llm/*` routes (also the optional one); `tests/kong/test_render.py` now expects four plugins per route. Prices $/1M in / cached / out (12.3): terra 1.00 / 0.05 / 5.00; luna 0.10 / 0.01 / 0.50; sol 2.00 / 0.10 / 10.00; embeddings 0.02 in. They duplicate the ledger price table; the ledger wins.
- `kong/entrypoint.sh`: a `LANGFUSE_HOST` that is missing, a placeholder or invalid (not a URL, has userinfo, or non-https) disables the export with one log line naming `LANGFUSE_HOST`, never its value; Kong still starts. Non-https is allowed only for the test stub, that is when `OPENAI_UPSTREAM_URL` is set (never in AWS). `tests/compose/check_compose.sh` stays green.
- `docker-compose.yml` `kong` service: pass `LANGFUSE_HOST`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`; keep `tests/test_settings.py`'s kong-key set and `.env.example` in step.

**Gateway headers** (`backend/src/llm_gateway/transport.py`, `gateway.py`; same PR as the plugin, so the provider never receives them)
- Every Kong request carries `X-FA-Request-Id`, `X-FA-Tenant-Hash` = `user_hash(str(tenant_id))` from `src.observability.tracing`, and for answer and degrade calls `X-FA-Prompt-Version`. They also carry `X-FA-Trace-Sample`: `0` when the structlog context holds `trace_sample=False`, else `1` (ASSUMPTION: E8-T5 binds `trace_sample` from the hash of the trace id; until then every call is `1`). `KongTransport.stream` and `post_json` take optional keywords `tenant_id` and `prompt_version` beside E2-T7's `request_id`; `gateway.py` passes them from `GatewayRequest`; otherwise `request_id` and `tenant_id` come from the structlog context. Absent values send no header.
- Send `traceparent` when the structlog context holds `traceparent` (no `GatewayRequest` change; E8-T2 binds it).
- The api emits no generation spans.

**`LANGFUSE_HOST` check** (open row 10.3, owned here)
- In `backend/src/config.py`, when `LANGFUSE_ENABLED=true`, apply the `_url_safe` rule to `LANGFUSE_HOST` (https, or http on localhost; no userinfo). Do not check it when disabled: `.env.example` holds a placeholder. In `tests/test_settings.py` change the `http://langfuse.test.invalid` host to https.

**Tests** (new `tests/kong/stub_langfuse.py`, `tests/kong/check_langfuse_tracer.sh`): build the image and run it with E2-T5's `tests/kong/stub_openai.py` and `docker-compose.stub.yml` (extend them: record headers, send `usage`, add the Langfuse stub) and the stub Langfuse (records OTLP bodies; can be set to fail or hang). Add the job `kong-plugin` to `.github/workflows/ci-kong.yml` (same `needs: changes` rule; `kong-gate` needs it); it runs the plugin tests, that is this script, with no real key; assert in `tests/ci/test_workflow_rules.py` that job `kong-plugin` runs the command. Each case of the script has a name (used below as `script::case`) and prints it.

Out of scope: unit counter, sampler and how the Hobby cap stops the export (TBD; E8-T5), the sampling decision itself (E8-T5), api pipeline spans and X-Ray (E8), prompt mirror (E5).
Live run: E9-T3 (real Langfuse on the env).

## Tests
- Unit: `backend/tests/test_settings.py`, `backend/tests/test_tracing.py`, `backend/tests/llm_gateway/test_trace_headers.py`, `tests/kong/test_render.py`
- Integration: `tests/kong/check_langfuse_tracer.sh` (Kong, stub OpenAI, stub Langfuse), `tests/kong/check_kong.sh`, `tests/compose/check_compose.sh`
- Plan / workflow: `tests/ci/test_workflow_rules.py`

## Acceptance criteria
- [ ] `tests/kong/check_langfuse_tracer.sh::generation_fields`: one streamed call gives exactly one generation at the stub with route, model, the three token counts, the cost from the route prices, latency, time to first chunk, status, `prompt_version`, `request_id`, tenant hash and the trace id of the sent `traceparent`; an embeddings call gives one more.
- [ ] `check_langfuse_tracer.sh::headers_stripped`: the stub OpenAI saw no `X-FA-*` header, also on a route with the keys unset; the client bytes equal the stub's bytes.
- [ ] `check_langfuse_tracer.sh::no_text_exported`: with a marker string in the prompt and in the reply, the marker is in no OTLP body and no Kong log line.
- [ ] `check_langfuse_tracer.sh::langfuse_failure`: with the stub Langfuse returning 500, hanging, or unreachable, the model call returns the same bytes and status without added wait: with the stub hanging for 30 s the call still finishes within 1 s.
- [ ] Given `LANGFUSE_ENABLED=true` and a host `http://langfuse.example.com` or `https://u:p@host`, boot fails naming `LANGFUSE_HOST`; disabled with `REPLACE_ME` boots (`backend/tests/test_settings.py::test_langfuse_host_checked_when_enabled`).
- [ ] Given a capturing transport, then stream and `post_json` requests carry the headers above (`backend/tests/llm_gateway/test_trace_headers.py::test_headers_sent`); `git grep -nE "as_type=.generation" -- backend/src` prints nothing.
- [ ] `check_langfuse_tracer.sh::bad_host`: with `LANGFUSE_HOST` unset, `REPLACE_ME`, `https://u:p@host`, or `http://` without `OPENAI_UPSTREAM_URL`, Kong becomes healthy, logs one line naming `LANGFUSE_HOST` without its value, exports nothing and still removes the `X-FA-*` headers (the `http://` case asserts only healthy, the log line and no export).
- [ ] `check_langfuse_tracer.sh::sample_flag`: a call with `X-FA-Trace-Sample: 0` gives no generation at the stub; with `1` and with no header it gives one; the stub OpenAI sees the header in none of the three.
- [ ] A capturing transport sees `X-FA-Trace-Sample: 0` when the context holds `trace_sample=False`, else `1`, on `stream` and `post_json` (`backend/tests/llm_gateway/test_trace_headers.py::test_sample_flag`).
- [ ] `tests/compose/check_compose.sh::kong_healthy_with_plugin`: `bash tests/compose/check_compose.sh` passes with the plugin in the image.
- [ ] `tests/kong/check_kong.sh::config_parse`: `bash tests/kong/check_kong.sh` passes and `kong config parse` accepts both rendered variants with `langfuse-tracer` on every route.
- [ ] The sent `X-FA-Tenant-Hash` equals `user_hash(str(tenant_id))` of `backend/src/observability/tracing.py` (`test_trace_headers.py::test_tenant_hash`), and `backend/tests/test_tracing.py::test_turn_completes_without_a_tracer` still passes.
- [ ] `python -m unittest tests/kong/test_render.py`: both rendered variants have four plugins per route, `langfuse-tracer` with the route prices above (`tests/kong/test_render.py::test_tracer_on_every_route`).
- [ ] `ci-kong.yml` job `kong-plugin` runs `check_langfuse_tracer.sh` and `kong-gate` needs it; removing the command or the `needs` entry fails the tests (`tests/ci/test_workflow_rules.py::test_kong_gate_runs_tracer_check`, `::test_gate_needs_all_jobs`).
