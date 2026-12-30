verdict: PASS
sha: b4b1bbce8b1e9bac929b1fa77c2a109656a46cd7

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | kong/kong.yml.tmpl:19 (same on :27, :35, :44) | The model name comes from env, the prices are fixed per route (as the ticket says) | `ANSWER_MODEL=gpt-6.2-sol` would report sol with terra prices (1.00/0.05/5.00). The ledger prices by model and stays right | None now; the ledger wins |
| note | kong/plugins/langfuse-tracer/handler.lua:152 | The cost formula has no cache-write term (ticket formula) | A call with cache writes costs more in `llm_ledger` (1.25x input) than in Langfuse | None; known in research Decision 4 |
| note | kong/plugins/langfuse-tracer/handler.lua:170 | A stream that stops after the 200 (client gone, upstream timeout) has no usage and no ERROR level | Stub: chunks with `usage:null` only give one span with status 200 and no tokens or cost. It looks like a success with missing counts | Nothing is guessed, so it is correct per the ticket |
| note | backend/src/llm_gateway/transport.py:30 | A client `X-Request-Id` outside `[A-Za-z0-9._:-]{1,128}` is left off the header, while the ledger keeps it | That call's generation has no `request_id` to join with the ledger row | None needed; safe by design (research Decision 10) |

## Checked and fine

Usage parser: `handler.lua` unchanged, run by `resty` in the pinned `kong:3.9.5@sha256:f39e2df1...` (container `fa-revai-lua`, `--rm`, no network). Real `cjson` and Kong gzip; `ngx`, `kong` and the queue stubbed. Route prices read from `kong.yml.tmpl`. Bytes were unchanged in every case.

| input | tokens read (input / cached / output) | cost USD |
|---|---|---|
| stream, `usage:null` on earlier chunks, final usage chunk (prompt 7351, cached 1000, completion 2467, nested details), answer | 6351 / 1000 / 2467 | 0.018736 |
| same, degrade and aux | same | 0.0018786 |
| same, offline | same | 0.037472 |
| plain JSON, nested details, fields after `usage`, aux | same | 0.0018786 |
| split into 1-byte chunks; CRLF | same | 0.018736 |
| only `usage:null` (interrupted); cut inside the usage object | none | none |
| reply text holds `"usage": {... 999999}` (escaped), no real usage, stream and plain | none | none |
| same text plus a real usage (10/0/5), before or after the text | 10 / 0 / 5 | answer 0.000035, aux 0.0000035 |
| 4 KiB window: 3000 bytes after `usage` | read | 0.018736 |
| window starts inside the usage object, or usage wholly before it (3883, 3937, 5000 bytes after) | none, not guessed | none |
| embeddings, 64 x 1024 vectors then usage (7351), plain and gzip | input 7351 | 0.00014702 |
| cached 9 > prompt 5; cached `null` | 5 / omitted / 5 | none |
| no completion count | 5 / 0 / omitted | none |
| no prompt count; 500 error body | none | none |

- Cost by hand, `(prompt - cached) x in + cached x cached-in + completion x out`, per million:
  - answer (1.00/0.05/5.00): 0.006351 + 0.00005 + 0.012335 = 0.018736.
  - degrade and aux (0.10/0.01/0.50): 0.0006351 + 0.00001 + 0.0012335 = 0.0018786.
  - offline (2.00/0.10/10.00): 0.012702 + 0.0001 + 0.02467 = 0.037472.
  - embeddings (0.02): 7351 x 0.02 / 1e6 = 0.00014702.
  - The template prices equal `prices.py:25-28` and the ticket.
- One generation per HTTP call:
  - The `log` phase enqueues at most one record per request. Kong service `retries: 0`.
  - A gateway retry or degrade call is a new request with its own record, and degrade is named `llm.degrade`.
  - The transport's local 413 sends no HTTP. A Kong chunked 413 gave 0 spans. Sample `0` gave 0 spans.
  - A queue retry resends the same span ids.
- Backend behaviour unchanged by the headers:
  - `gateway.py` adds only `prompt_version=`. `_send` only merges headers, and `apikey` is written last.
  - `_trace_headers` catches everything. Retry, ledger and SSE code are untouched.
  - The one ledger change is `max_completion_tokens: null` now being estimated with the default, and it has a test.
- Header trace, `stream` and `post_json`:
  - `X-FA-Trace-Sample` comes from contextvar `trace_sample` (`0` only for `False`).
  - `X-FA-Request-Id` and `X-FA-Tenant-Hash` come from the argument (from `GatewayRequest` for gateway calls), else the context. The api binds both (`logging.py:37`, `principal.py:132`), so embeddings calls carry them.
  - `X-FA-Prompt-Version` is sent on answer and degrade only. `traceparent` comes from the context.
  - Unsafe values are dropped, never raised (`test_unsafe_header_values_dropped`).
  - Stub run: request id, prompt version, tenant hash, trace id and parent id reached the span.
- No `X-FA-*` to the provider: `access` clears every `^x[-_]fa[-_]` header from `get_headers(0)` (stub: 4 sent, 4 cleared). Kong-refused calls never reach upstream. Real Kong header removal was not re-run here.
- Hard rules:
  - The record holds config values, numbers from `usage` and four charset-limited header values.
  - A marker in the reply text was not in the dumped OTLP entry.
  - Every log line in the plugin is fixed text plus a status or count. Queue errors are fixed strings.
  - Export runs from the queue timer after the reply. `enqueue` does not block.
- The api emits no generation span: `git grep -nE "as_type=.generation" -- backend/src` prints nothing. The diff adds no provider URL, no provider key and no model id in `backend/src` outside `config.py` and `prices.py`.
- Tests, on a copy of the worktree with its venv:
  - `tests/llm_gateway`: `200 passed in 8.82s`.
  - `test_tracing.py`, `test_settings.py`, `test_no_hardcoded_models.py`, `test_import_boundary.py`: `123 passed, 2 warnings in 4.62s`.
  - `tests/kong/test_render.py`: `Ran 16 tests, OK`.

## Not checked

- `tests/kong/check_langfuse_tracer.sh`, `check_kong.sh`, `check_compose.sh`: compose stacks belong to the infra reviewer. So the hang, 500 and unreachable timing, the live header stripping, the Kong log marker scan and `ai-proxy` gzip behaviour are UNVERIFIED by this review.
- A full queue and queue retry on a real Kong: the queue was stubbed here.
- Real OpenAI reply shapes and real Langfuse ingestion: no live calls. UNVERIFIED (E9-T3).
