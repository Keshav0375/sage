# Shared fact sheet for the v3.1 arch edit

Owner: boss:designer. Binding for all writers, next to `decision-v3.1.md` (D29-D39). Where this sheet names something the record leaves open, this sheet decides it, so that all files agree. Marks (UNCONFIRMED, ESTIMATE, ASSUMPTION) must be copied with the fact.

## 1. New ADRs (decision-logs.md, newest first: 057, 056, 055, 054)

| ADR | Title | Records | Decided by |
|---|---|---|---|
| ADR-054 | Model egress through Kong, custom `langfuse-tracer` plugin | D29, D33, D34, D38 | D29 and "a custom plugin for Langfuse": Keshav 2026-12-24; layout and plugin design: boss |
| ADR-055 | Models: OpenAI, with Ollama for local use | D30, D31, D32 | providers: Keshav; model ids, removal of Anthropic (boss reading), Ollama local only: boss |
| ADR-056 | Embeddings `text-embedding-3-small`, rerank by `gpt-6-luna` | D35, D36 | "OpenAI embeddings, no Voyage": Keshav (D30); model, dimension, rerank design: boss |
| ADR-057 | JSON citation contract with own verifiers | D37 | boss |

Spikes (D39) go in the ADR they gate. Amend with a dated note `**Amended 2026-12-24 (v3.1).**` in: ADR-038, 040 (Kong sidecar in the ingest and eval-probe tasks), 041, 043, 044, 045 (the "Kong ai-* plugins drop citations" reason no longer applies; ai-prompt-guard not adopted), 046, 048, 050, 051, 053. Old text stays. Where a whole decision is replaced, say "superseded in part by ADR-05x".

Honest "Dissent" / "harder later" points to record:
- One vendor now serves answer, degrade, rerank and embeddings. Before, an Anthropic outage left Voyage retrieval intact. With OpenAI down the system falls to FTS only, RRF order and retrieval-only passages ($0).
- Kong becomes part of every model call: a Kong plugin bug affects answers and ingest, not only the edge.
- Luna rerank inside 700 ms is UNCONFIRMED and the largest risk.
- Model-written quotes are weaker than native citations: a wrong quote is dropped by the verifier, so answers can lose sentences.
- The price table exists twice (api ledger, plugin); the ledger is the truth.

## 2. Request path

- api -> Kong on localhost (`/llm/<route>`) -> OpenAI. Compose: api -> `kong` service -> OpenAI or Ollama at `host.docker.internal:11434`.
- Routes, exactly six: `/llm/answer`, `/llm/degrade`, `/llm/aux`, `/llm/offline`, `/llm/local`, `/llm/embeddings`. Plugins on each: `key-auth`, `ip-restriction`, `rate-limiting`, `ai-proxy`, `langfuse-tracer`. `/llm/offline`: local and eval-run only. `/llm/local`: only when `OLLAMA_ENABLED=true`; no provider key.
- `key-auth` uses `hide_credentials: true`, so the consumer key is not sent to OpenAI.
- The edge `request-size-limiting` (16 KB) and `request-transformer` belong to the `/v1/*` routes only, not to `/llm/*`: a rerank body (~18k tokens) or an embedding batch is larger than 16 KB. `ai-proxy` has its own body size setting (`max_request_body_size`) and Kong has a body buffer setting; set both explicitly to 1 MB (ASSUMPTION). Plugin default UNCONFIRMED, checked in S-K1.
- `rate-limiting` value on `/llm/*`: TBD, set after S-L1 shows the account's rate tier; it must allow the ingest load. Kong counts requests, not tokens.
- Kong retries = 0 on `/llm/*`.
- `kong.yml` is a template. The container entrypoint renders the two optional routes from `KONG_OFFLINE_ROUTE_ENABLED` and `OLLAMA_ENABLED`, and the consumer key from its env secret. The OpenAI key uses the Kong `env` vault reference. CI runs `kong config parse` on every rendered variant.
- Not reachable from the internet: ALB listener rules forward only the public paths; `ip-restriction` allows loopback (and the compose network locally); `key-auth`. Test: `/llm/answer` through the ALB, also with a forged `X-Forwarded-For: 127.0.0.1`, returns 403/404.
- Run-task: the ingest and eval-probe task definitions have two containers: `kong` (sidecar, `essential=false`) and the job (`essential=true`, `dependsOn` kong HEALTHY). The task ends when the job ends. Migrate and drills need no sidecar.
- PR replay smoke needs no Kong: cassettes are recorded and replayed in `llm_gateway`.
- The `worker` makes no model call for ingest or relay. If the async history summary runs in `api` or `worker`, it uses localhost Kong in the same task.

## 3. `langfuse-tracer`

- Path `kong/plugins/langfuse-tracer/` (FinAdvisor repo), baked into the Kong image, `KONG_PLUGINS=bundled,langfuse-tracer`.
- `access`: reads and removes the headers `X-FA-Request-Id`, `X-FA-Prompt-Version`, `X-FA-Tenant-Hash`, so they do not go to OpenAI; reads `traceparent`. `body_filter`: reads `usage` and the time of the first chunk. `log`: puts one record in a bounded `kong.tools.queue`; batch export as OTLP HTTP/JSON to Langfuse `/api/public/otel/v1/traces`.
- Fields: route, model, prompt/cached/completion tokens, cost (from per-route prices in the plugin config), latency, time to first chunk, HTTP status, `prompt_version`, `request_id`, hashed tenant. Never prompt, passage or answer text.
- Langfuse failure never delays or fails a model call; queue full = drop + counter.
- The api keeps the Langfuse SDK for pipeline spans and scores and emits no generation spans. Plugin generations count toward the Hobby unit cap.
- `llm_ledger` in Postgres is the spend truth, written by `llm_gateway` from `usage`.

## 4. Config keys (12.10 owns the list)

api container:
`KONG_LLM_BASE_URL=http://localhost:8000/llm` (compose: `http://kong:8000/llm`; port ASSUMPTION = the Kong proxy port), `KONG_LLM_API_KEY` (secret, the Kong consumer key), `ANSWER_MODEL=gpt-6.1-terra`, `DEGRADE_MODEL=gpt-6-luna`, `AUX_MODEL=gpt-6-luna`, `OFFLINE_MODEL=gpt-6.2-sol`, `LLM_REASONING_EFFORT=none` (answer, degrade, aux), `OFFLINE_REASONING_EFFORT=low` (sol has no `none`), `ANSWER_MAX_COMPLETION_TOKENS=1200` (replaces `ANSWER_MAX_TOKENS=600`), `OLLAMA_ENABLED=false`, `OLLAMA_MODEL` (unset; example `qwen3:8b`), `EMBED_MODEL=text-embedding-3-small`, `EMBED_DIM=1024`, `EMBED_MAX_ATTEMPTS=3` and `EMBED_BACKOFF_MS=100` (replace `VOYAGE_MAX_ATTEMPTS`, `VOYAGE_BACKOFF_MS`), `RERANK_MODEL=gpt-6-luna` (must equal `AUX_MODEL`, boot check: one route serves one model; kept as its own key because the gate check compares it).
Unchanged: `EMBED_BATCH_SIZE=64`, `EMBED_QUERY_TIMEOUT_MS=350`, `EMBED_DOCUMENT_TIMEOUT_S=30`, `RERANK_TOP_N=6`, `RERANK_TIMEOUT_MS=700`, `RETRIEVAL_*`, `GATE_*`, cache, breaker, queue, SSE and stop keys.
Removed: `VOYAGE_API_KEY`, `VOYAGE_BASE_URL`, `BEDROCK_ENABLED`, the Anthropic key.
kong container: `OPENAI_API_KEY` (secret), `KONG_LLM_API_KEY` (secret, same value), `LANGFUSE_HOST`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `KONG_PLUGINS=bundled,langfuse-tracer`, `KONG_OFFLINE_ROUTE_ENABLED=false`, `OLLAMA_ENABLED=false`, `OLLAMA_MODEL`, `OLLAMA_UPSTREAM_URL=http://host.docker.internal:11434/v1/chat/completions`.
These are the v3.1 target. The merged E1 code still has the old keys (10-open-questions.md).

`/readyz`: DB reachable, role flags and FORCE RLS asserted, pgvector >= 0.8, `KONG_LLM_API_KEY` set, verifier initialised, JWKS loaded. No provider key check (the api has none), no live model call.

## 5. Gateway fields

- `GatewayRequest`: `request_id`, `tenant_id`, `model`, `system` (STATIC_POLICY, first), `messages` (history), `passages` (up to 6; label `S1`..`S6` mapped to `chunk_id@doc_version`; replaces `search_results`), `question`, `as_of`, `max_completion_tokens` (1200), `response_schema`, `stream=true`, `prompt_version`. `llm_gateway` picks the Kong route from the model.
- `GatewayEvent`: `delta`, `citation` (source label resolved to `chunk_id@doc_version`, `quote`), `refusal`, `degraded`, `usage` (tokens in, cached in, out), `error`, `done`.
- Browser SSE: the 8 events are unchanged. The `citation` range is computed by the api from the place where the quote matches the chunk; the fields no longer depend on a spike.
- Schema: `{"sufficient": bool, "sentences": [{"text": str, "citations": [{"source": "S1".."S6", "quote": str}]}]}`, strict, `sufficient` first. `sufficient=false` -> `refusal INSUFFICIENT_CONTEXT`. Same contract for terra, luna, Ollama (Ollama adherence UNCONFIRMED). The old "degrade tier answers without native citations, `verification: partial`" fallback is gone; `verification: partial` stays only for dropped sentences.
- Requests send `stream_options: {include_usage: true}` and `store: false` (UNCONFIRMED through Kong).

## 6. Costs (ESTIMATE; arithmetic)

| Item | Arithmetic | $ |
|---|---|---|
| cached system | 1.8k x 0.05/M | 0.0001 |
| fresh input | 4.3k x 1/M | 0.0043 |
| output | 800 (450 text + 350 quotes and JSON, ASSUMPTION) x 5/M | 0.0040 |
| rerank | 18k x 0.10/M + 300 x 0.50/M | 0.0020 |
| query embed | ~40 tokens x 0.02/M | < 0.0001 |
| answered request | sum | ~0.010 |

- Gate refusal (after rerank): ~0.002. `INSUFFICIENT_CONTEXT` refusal: also pays the terra input, ~0.0064. Policy refusal in `guard_in`: $0. Answer-cache hit: query embed only.
- Demo month: 500 requests, 30% gate refusal or cache hit: 350 x 0.0104 + 150 x 0.002 = ~$3.9 (upper: counts every one of the 150 as a refusal).
- Corpus embedding: <= 1.33M tokens x 0.02/M = ~$0.03 per generation.
- Ladder, rerank part: 400 items x 2 arms (A2, A3) x 0.002 = ~$1.6; the A3 prefix cost: to recompute.
- Full quality run: 400 answers x 0.0104 = ~$4.2 plus the judge (to recompute). Golden-gen, month-1 total and steady-month total: "to recompute (v3.1 rates)". No Batch discount in v3.1.
- $25 hard stop stays. Target mean <= $0.03 stays.

## 7. Latency consequences to state (all UNCONFIRMED until S-L1 / S-E1)

- Stage budgets of 12.2 stay as budgets.
- Sentence gating (350 / 700 ms) was estimated for native citations. Now the quote tokens of the first sentence arrive before release, so this is to be measured again in S-L1.
- Full answer p95 < 8 s is at risk: 800 output tokens at the earlier ~80 tok/s assumption is 10 s. With TTFT 1.57 s, 800 tokens inside 8 s needs about 800 / 6.43 = ~124 tok/s. Terra's rate is not known. If S-L1 shows less: shorten quotes, or Keshav accepts a new target. Record this in 12.2, 02, architecture.md section 6 and 10-open-questions.md.
- Rerank load at the 2 QPS design rate: 120 requests/min x ~18k tokens = ~2.2M tokens/min for luna (ESTIMATE). The account's OpenAI rate tier is UNCONFIRMED (S-L1). The gateway throttles from OpenAI's `x-ratelimit-*` response headers (UNCONFIRMED through Kong, S-K1).

## 8. Evaluation

- Ladder: A0 dense, A1 + hybrid/RRF, A2 = A1 + luna rerank, A3 = A2 + contextual prefix by luna. Exploratory: rerank off / 15 / 30 candidates, Ollama as answer model, `AGENTIC_FOLLOWUP`, and the ADR-037 arms that do not need Voyage. The Voyage arms are removed.
- Golden-gen: sol generates; terra closed-book x3; luna entailment filter. Judge: sol for calibration; luna as sampled online judge only if it clears 0.8 / 0.8, else terra. The judge differs from the answer model where possible.
- Cross-vendor audit: a non-OpenAI judge. A local Ollama model is the $0 candidate (quality UNCONFIRMED); still informational, skipped if not usable.
- Committed `gate_thresholds.json` is invalid for the luna reranker and must be fitted again.

## 9. Spikes

| Spike | Checks | Gates | Fallback |
|---|---|---|---|
| S-L1 (was S-C1) | terra and luna TTFT and token rate, strict-schema streaming, quote accuracy, cached-prefix behaviour, rate tier, all through Kong | D31, D37, D9 budgets | TTFT or rate: shorter quotes, new target by Keshav; schema: TBD |
| S-E1 (replaces S-V1, closed as obsolete) | `text-embedding-3-small` query latency; luna rerank latency and score stability | D35, D36 | embed: FTS only; rerank: raise the budget, 15 candidates, or RRF order only |
| S-K1 (grown) | Kong 3.9.5 without licence: edge SSE no-buffer; `ai-proxy` chat SSE not buffered; pass-through of `response_format`, `reasoning_effort`, `stream_options`, `store`; body size; `preserve` for embeddings; Ollama through `upstream_url`; custom plugin loading and trace export | D33, D34 | embeddings: plain Kong service with `request-transformer` that adds the key; other parts: TBD |

## 10. Style

Edit in place, keep each file's structure, numbering and anchors. Keep deep-dives under 250 lines where they are today. Section titles that say "D2, ADR-043" also get the new ids. Simple English, short sentences. No emojis. v2 history sections: do not rewrite; if a history section with old vendor names has no clear "v2 / superseded" mark near the names, add the mark. In live text delete the old vendor names; use "removed" or "replaced" wording only where a reader needs it. Header lines "D1-D28, ADR-040 to ADR-053" become "D1-D39, ADR-040 to ADR-057" and link `library/research/r5/decision-v3.1.md`.
