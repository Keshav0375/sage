# Decision record v3.1: OpenAI + Ollama, all model calls through Kong
> Ticket keys in this file are the old numbers (before 2026-12-27). Old to new: `context/finadvisor/epic/ticket-renumber.md`.

Date: 2026-12-24. Amends `context/finadvisor/library/research/r5/decision-v3.md` (D1-D28). Numbering continues at D29.
"Keshav" = decided by Keshav in chat on 2026-12-24. "boss" = design consequence decided by the boss.
"UNCONFIRMED" = not measured or not run; keep that word in the arch text.

## Decisions

**D29 (Keshav). Every model call from the backend goes through Kong.** Chat, rerank, embeddings, evals and ingest. No code calls a provider directly. Reverses ruling R4 and the "LLM egress direct" part of D22 / ADR-041.

**D30 (Keshav). Providers are OpenAI and a local LLM (Ollama). Voyage is removed. Anthropic is not a provider any more** (boss reading of "OpenAI, free LLMs like ollama": Keshav did not list Anthropic). The Bedrock stub is removed.

**D31 (boss). Models.** All ids come from config.

| Role | Model | Setting | $ per 1M in / cached / out |
|---|---|---|---|
| answer | `gpt-6.1-terra` | `reasoning_effort=none` | 1.00 / 0.05 / 5.00 |
| degrade | `gpt-6-luna` | `reasoning_effort=none` | 0.10 / 0.01 / 0.50 |
| rerank, history summary, contextual prefix (arm A3) | `gpt-6-luna` | `reasoning_effort=none` | same |
| offline (golden set, judge calibration) | `gpt-6.2-sol` | Batch API is 50% off; Batch is not a chat route, see D33 | 2.00 / 0.10 / 10.00 |
| embeddings | `text-embedding-3-small` | `dimensions=1024` | 0.02 |
| local | Ollama, tag from `OLLAMA_MODEL` (example `qwen3:8b`) | OpenAI-compatible `/v1/chat/completions` | 0 |

Why terra and not sol for answers: the OpenAI models page lists effort `none` for terra and luna, but sol starts at `low`; `none` avoids reasoning tokens before the first visible token, and the TTFT target is p50 < 2.0 s. Terra latency is UNCONFIRMED.
Sources (read 2026-12-24): https://platform.openai.com/docs/pricing , https://platform.openai.com/docs/models , https://platform.openai.com/docs/models/gpt-6.1-terra , https://platform.openai.com/docs/models/gpt-6-luna , https://platform.openai.com/docs/models/text-embedding-3-small , https://platform.openai.com/docs/guides/embeddings , https://docs.ollama.com/api/openai-compatibility .
OpenAI free tier does not include terra or luna ("Free: Not supported"), so a prepaid OpenAI balance is needed. The $25/month hard stop (D24) stays.

**D32 (boss). Ollama is for local development and an exploratory eval arm.** It runs on the developer's Mac; Kong in docker compose reaches it at `host.docker.internal:11434`. `OLLAMA_ENABLED=false` in AWS: the 1 vCPU / 2 GB task cannot host a useful model and the free plan has no GPU path. It is not a production fallback.

**D33 (boss). Kong layout: the same single Kong 3.9.5 DB-less container serves two sets of routes.**

| Route | Purpose | Plugins |
|---|---|---|
| `/v1/*` (existing edge) | user traffic | as today |
| `/llm/answer` | terra chat | `key-auth`, `ip-restriction`, `rate-limiting`, `ai-proxy`, `langfuse-tracer` |
| `/llm/degrade` | luna chat | same |
| `/llm/aux` | luna: rerank, summary, contextual prefix | same |
| `/llm/offline` | sol chat; local and eval-run only | same |
| `/llm/local` | Ollama; exists only when `OLLAMA_ENABLED=true` | same, no provider key |
| `/llm/embeddings` | OpenAI embeddings | same; `ai-proxy` with `route_type: preserve` and `upstream_path: /v1/embeddings` |

- One route per model: `ai-proxy` in 3.9 fixes one model per plugin and answers 400 when the request names another model. Balancing across models is `ai-proxy-advanced`, which needs an AI licence. So `llm_gateway` in Python selects the route.
- Chat routes: `provider: openai`, `route_type: llm/v1/chat`. Ollama also uses `provider: openai` with `model.options.upstream_url`.
- `ai-proxy` has no embeddings route type in 3.9 (`llm/v1/embeddings` needs 3.11), so it uses `preserve`. UNCONFIRMED; fallback = a plain Kong service with `request-transformer` that adds the key.
- `/llm/*` must not be reachable from the internet: ALB forwards only the public paths, `ip-restriction` allows loopback (and the compose network locally), and `key-auth` requires the api's own key. A test sends `/llm/answer` through the ALB and expects 403/404.
- The OpenAI key lives only in Kong (SSM SecureString, Kong `env` vault reference). The api holds only the Kong consumer key.
- `rate-limiting` counts requests, not tokens (token limits are `ai-rate-limiting-advanced`, licence). Kong retries = 0 on `/llm/*`; retry, breaker, degrade, concurrency and the $25 stop stay in `llm_gateway`.
- Ingest and eval-probe `ecs run-task` need the Kong container as a sidecar in their task definition, because they also call models.
- OpenAI Batch and Files endpoints are not used in v3.1 (they would need `preserve` routes); offline cost is at the standard rate.
- `ai-prompt-guard` can now load (it needs `ai-proxy`) but is not adopted: injection checks stay in-app.

Evidence: https://developer.konghq.com/plugins/ai-proxy/ (route types and minimum versions; native formats 3.10+); Kong source at tag 3.9.1, `kong/llm/schemas/init.lua` (route types `llm/v1/chat`, `llm/v1/completions`, `preserve`), `kong/llm/plugin/shared-filters/normalize-request.lua` ("cannot use own model"), `kong/llm/drivers/openai.lua` (the chat body is passed on; only `top_k` is removed). So `response_format`, `reasoning_effort` and `stream_options` should survive. Read from source at 3.9.1, not run on 3.9.5: UNCONFIRMED, spike S-K1.

**D34 (Keshav: a custom plugin for Langfuse; boss: its design). Custom Kong plugin `langfuse-tracer` (Lua).**
- Scope: one Langfuse generation per `/llm/*` call. Fields: route, model, prompt/cached/completion tokens, cost, latency, time to first chunk, HTTP status, `prompt_version`, `request_id`, hashed tenant. Never prompt, passage or answer text (the capture-off rule of [09] stays).
- It reads the `usage` object itself in `body_filter`. Reason: in 3.9.1 the OpenAI stream handler returns no token metadata, so `ai-proxy` statistics for streams are an estimate or zero (`normalize-sse-chunk.lua`). The api always sends `stream_options: {include_usage: true}`.
- It exports in the `log` phase through a `kong.tools.queue` batch queue, as OTLP HTTP/JSON to Langfuse `/api/public/otel/v1/traces` (https://langfuse.com/integrations/native/opentelemetry). A Langfuse failure never delays or fails a model call; the queue is bounded and drops with a counter.
- It joins the api's trace through the W3C `traceparent` header. The api keeps the Langfuse SDK for pipeline spans and scores and does not emit generation spans, so no double count. The plugin counts toward the Hobby unit cap.
- Lua code sits in the FinAdvisor repo under `kong/plugins/langfuse-tracer/`, is baked into the Kong image and loaded with `KONG_PLUGINS=bundled,langfuse-tracer`. It has unit tests against a stub Langfuse.
- `llm_ledger` in Postgres stays the spend truth. `llm_gateway` writes it from `usage` in the response.

**D35 (boss). Embeddings: `text-embedding-3-small` with `dimensions=1024`.** Keeps `halfvec(1024)` and the HNSW index unchanged. No `input_type` (a Voyage concept): documents and queries are embedded the same way. Max input 8,192 tokens. The model change is a new embedding generation (05-1 section 5.14); vectors of two models never mix. Embedding cache key: `sha256(chunk)+model+dim`. Full corpus of ~2,600 chunks x <= 512 tokens = <= 1.33M tokens = about $0.03 (ESTIMATE). Query-embed latency UNCONFIRMED; the 350 ms limit and the FTS-only fallback stay. German and French quality of this model on our corpus is unmeasured.

**D36 (boss). Rerank: `gpt-6-luna` scores the 30 candidates in one call** with structured output (`{id, score 0-100}` per candidate), effort `none`, keep 6. Reason: OpenAI has no rerank endpoint; a cross-encoder on the 1 vCPU task is too slow (one CPU test: about 10 s for 20 passages with bge-reranker-v2-m3, about 1 s with MiniLM, https://raw.githubusercontent.com/zaidwhy/tiebreak/main/README.md ).
- Ids not in the candidate set are ignored; missing or malformed scores count as a rerank failure.
- Timeout 700 ms, then RRF order with `retrieval_degraded` (unchanged). Whether luna answers inside 700 ms is UNCONFIRMED and is the largest risk of this change. If the spike fails: raise the budget, cut the candidates to 15, or run on RRF order only.
- Scores from an LLM are coarser and less stable than cross-encoder scores, so the confidence gate thresholds (D7) must be fitted again. The committed demo thresholds are invalid for this reranker.
- A refusal is no longer "$0 LLM": it costs the rerank call, about $0.002.
- Ladder arms (D16): A2 = A1 + luna rerank; A3 = + contextual prefix by luna. The harness may compare rerank off / 15 / 30 candidates as exploratory arms. Voyage-based exploratory arms are removed.

**D37 (boss). Citation contract without native Citations.** `gpt-6.1-terra` returns a streamed JSON object that matches a strict schema: `{"sufficient": bool, "sentences": [{"text": str, "citations": [{"source": "S1".."S6", "quote": str}]}]}`, `sufficient` first.
- `llm_gateway` parses the stream step by step and releases a sentence only when its object is complete and the verifiers pass. The verifiers of 12.5 are unchanged in effect: the source must be one of this request's passages, the quote must be a normalized substring of the chunk re-read under RLS, numbers must appear in the quote.
- `sufficient=false` replaces the `<<INSUFFICIENT_CONTEXT>>` sentinel and gives `refusal INSUFFICIENT_CONTEXT`.
- Short labels S1..S6 go to the model; the api maps them to `chunk_id@doc_version`.
- `max_tokens` 600 becomes `max_completion_tokens=1200`, because quotes are output tokens. Answer text stays <= 180 words. Incomplete JSON at the limit: the last incomplete sentence is dropped.
- The SSE contract to the browser (8 events) does not change.
- Same contract for terra, luna and Ollama. Ollama schema adherence is UNCONFIRMED.
- Prompt caching: no `cache_control` markers. OpenAI caches prompt prefixes; keep the static policy first and volatile text last. The minimum prefix length and hit rate are UNCONFIRMED.
- Request fields: `store: false` where the endpoint supports it (UNCONFIRMED through Kong).

**D38 (boss). Privacy.** OpenAI replaces Anthropic and Voyage as the only external model processor (amends ADR-038). Prompt, passage, rerank and embedding text leaves AWS to OpenAI. Presidio still runs first. Provider retention terms: UNCONFIRMED.

**D39 (boss). Spikes.** S-C1 becomes **S-L1**: terra and luna TTFT, strict-schema streaming, quote accuracy, cached-prefix behaviour, rate tier, all through Kong. S-V1 is closed as obsolete and replaced by **S-E1**: `text-embedding-3-small` query latency, and luna rerank latency and score stability. **S-K1** grows: on Kong 3.9.5 without a licence, `ai-proxy` chat with SSE not buffered, field pass-through (`response_format`, `reasoning_effort`, `stream_options`), `preserve` for embeddings, Ollama through `upstream_url`, custom plugin loading and trace export.

**D40 (Keshav, 2026-12-25). OpenAI is the only model provider.** Removed: Ollama, route `/llm/local`, gateway role `local`, `OLLAMA_ENABLED`, `OLLAMA_MODEL`, `OLLAMA_UPSTREAM_URL`, error `LOCAL_DISABLED`, the `ollama` ledger provider and price row, and the Ollama eval arm. Reason: no resources to host a local LLM. Supersedes D32 and the Ollama parts of D29, D30 and D33. Kong has five `/llm/*` routes. A second provider or local model needs a new ADR.

## Cost per answered request (ESTIMATE, replaces 12.9)
- static system 1.8k cached x $0.05/M = $0.0001
- fresh input 4.3k x $1/M = $0.0043
- output about 800 (450 text + 350 quotes and JSON, ASSUMPTION) x $5/M = $0.0040
- rerank about 18k in x $0.10/M + 300 out x $0.50/M = $0.0020
- query embed: below $0.0001
- total about **$0.010**; refusal after rerank about $0.002; answer-cache hit: query embed only
Target mean <= $0.03 stays. Monthly totals that used Opus / Sonnet / Haiku / Voyage rates must be recomputed from these rates or marked "to recompute"; do not invent figures.

## What does not change
AWS platform, edge, Cognito, RLS, bitemporal data, pgvector 0.8.1, HNSW + FTS + RRF in one SQL statement, answer cache, S3 layers, outbox, erasure, delivery workflows, the $25 hard stop, `GatewayRequest`/`GatewayEvent` and `Retriever` as interfaces (fields change only where D31-D37 need it).

## Known effects outside arch/ (record in 10-open-questions.md; do not edit those files now)
- Merged E1 code uses Voyage (`backend/src/retrieval/embeddings.py`, `rerank.py`, config keys, cassette, `gate_thresholds.json`) and must be replaced. `backend/src/main.py` imports `anthropic`.
- Epics and tickets, mostly E2 (E2-T1, T2, T4, T5, T7, T8), E4 ingest, E5 arms and gate, E7 Kong: Keshav updates these later.
