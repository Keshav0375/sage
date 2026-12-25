> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 12. AI system (v3, AWS)

Records D1-D9 of `library/research/r5/decision-v3.md` as amended by D29-D39 of [decision-v3.1](../../library/research/r5/decision-v3.1.md), and ADR-043, ADR-044, ADR-045, ADR-048, ADR-054 to ADR-057 (text in [decision-logs](../decision-logs.md)). Numbers are budgets from the design frame and proposal B section 3; "ESTIMATE" = arithmetic on cited rates, "to measure" = no figure in the inputs. Related: [data and indexing](05-data-model-and-storage.md), [interfaces](06-interfaces-and-contracts.md), [evaluation](13-evaluation-and-llmops.md), [observability](09-observability.md), [security](08-security-and-privacy.md).

### 12.1 Components and interfaces

Every model call (chat, rerank, embeddings, evals, ingest) goes from the api, the worker (sampled online judge only) or a job through Kong to the provider; no code calls a provider directly (D29, ADR-054; ruling R4 is reversed). Providers: OpenAI, and Ollama for local use (D30, D32). Compose: api -> `kong` service -> OpenAI or Ollama at `host.docker.internal:11434`. In AWS: api -> Kong on localhost (`/llm/<route>`) -> OpenAI. Routes and the tracer plugin: [6.5](06-interfaces-and-contracts.md).

| Component | Where | Interface (contract a planner builds to) |
|---|---|---|
| `chat_pipeline` | `api` container, async functions | `answer(principal, question, idempotency_key) -> AsyncIterator[SseEvent]`; one function per stage, each with its own timeout (12.2) |
| `guard_in` / `guard_out` | in-app (12.7) | `check_input(text) -> GuardResult`, `verify_sentence(sentence, citations, retrieved) -> VerifyResult` |
| `Retriever` | `api`, SQL in [05-1](05-1-rls-indexes-versioning-and-deletion.md) | `retrieve(principal, query, as_of) -> RetrievalResult` (passages: list[Passage], degraded); `Passage`: chunk_id, doc_version, section_path, text, rrf, rerank_score, parent_id, retrieval_degraded |
| `llm_gateway` | `api`, `worker` and run-tasks, in-process | `LLMGateway.stream(GatewayRequest) -> AsyncIterator[GatewayEvent]`; one OpenAI-compatible adapter through Kong (OpenAI and Ollama); picks the Kong route from the role (answer, degrade, aux, offline, local, embeddings); owns retry, breaker, degrade, concurrency, the $25 stop and the `llm_ledger` write from `usage`, embed and rerank calls included |
| `answer_cache` | Postgres table | `get(session, key) -> CachedAnswer \| None`, `put(session, key, answer, citations, source_document_ids, status, *, ttl_s)` (writes only when status is `complete`); hit re-verifies (12.6) |
| Embed and rerank clients | `api`, ingest and eval tasks | `embed(texts)` through `/llm/embeddings` (no `input_type`: documents and queries are embedded the same way, D35); `rerank(query, docs)` through `/llm/aux`; both send through the `llm_gateway` transport, so `llm_gateway` writes their spend to `llm_ledger` (D34) |

Frozen gateway fields (D26, fields changed by D31-D37; every field not named there is ASSUMPTION):
- `GatewayRequest`: `request_id`, `tenant_id`, `role` (answer, degrade, aux, offline, local, embeddings; picks the route), `model`, `system` (STATIC_POLICY, first), `messages` (history), `passages` (up to 6; label `S1`..`S6` mapped to `chunk_id@doc_version`; replaces `search_results`), `question`, `as_of`, `max_completion_tokens` (1200), `response_schema`, `stream=true`, `prompt_version`. ASSUMPTION: `request_id`, `tenant_id`, `prompt_version` are carried for the ledger and traces.
- `GatewayEvent` (union): `delta`, `citation` (source label resolved to `chunk_id@doc_version`, `quote`), `refusal` (reason), `degraded` (reason), `usage` (tokens in, cached in, out; ASSUMPTION, feeds `llm_ledger`), `error` (code), `done` (stop reason). ASSUMPTION: `usage` is a separate event so the ledger append needs no text.
- To Kong the gateway sends `X-FA-Request-Id`, `X-FA-Prompt-Version`, `X-FA-Tenant-Hash` and `traceparent`; `langfuse-tracer` removes them before the call goes upstream, so OpenAI never gets them. Kong strips `X-FA-*` from inbound edge (`/v1/*`) traffic, so a browser cannot forge them.

Frozen interfaces for parallel lanes (D26): `GatewayRequest/GatewayEvent`, `Retriever` result schema, SSE contract (12.8), eval report schema ([13](13-evaluation-and-llmops.md)).

### 12.2 Request flow and per-stage budget (D1, D9)

Fixed retrieve-first workflow as plain async functions; no tool loop on the default path (D1; evidence: "single LLM calls with retrieval ... usually enough", https://www.anthropic.com/engineering/building-effective-agents (design article; its vendor is removed as a provider, D30); agentic 2.6x tokens and 5.02 s vs 0.79 s, r5-Q1). Budgets are p50 / p95 ms, not measurements; OpenAI latency stays UNCONFIRMED until spikes S-L1 and S-E1.

| # | Stage | p50 / p95 ms | Failure handling |
|---|---|---|---|
| 1 | CloudFront + ALB + Kong (strip ids, rate limit 6 req/min/user, size limit 16 KB, corr-id) | 15 / 40 | 429 `RATE_LIMITED` with Retry-After |
| 2 | JWT verify (cached JWKS) + principal (tenant, role, tiers, home_cell) | 5 / 15 | 401; wrong cell 421; JWKS fetch fails: keep last good keys 1 h |
| 3 | Insert `turn_events` seq 0 (`ON CONFLICT DO NOTHING` on Idempotency-Key) | 20 / 60 | duplicate replays stored result; DB down: 503 `UNAVAILABLE` |
| 4 | `guard_in` (size cap, Presidio, injection heuristics, as_of resolve) | 40 / 90 | Presidio error: reject `GUARD_ERROR` (fail closed); heuristic hit: refusal `POLICY`, $0 LLM |
| 5 | answer-cache lookup in parallel with query embed (`text-embedding-3-small`, `dimensions=1024`, `/llm/embeddings`) | 10 / 30 cache; 130 / 350 embed | hit: re-verify, stream stored answer, skip 6-12; 429/5xx or transport error: 3 calls in total (`EMBED_MAX_ATTEMPTS`), backoff 100 ms doubling with jitter (`EMBED_BACKOFF_MS`), all inside the 350 ms limit (`EMBED_QUERY_TIMEOUT_MS`; ASSUMPTION, S-E1), then FTS-only with `retrieval_degraded` |
| 6 | hybrid SQL (HNSW + FTS, RRF k=60, as_of, RLS) top 30 | 40 / 150 (stage p95 < 600) | statement timeout 400 ms: FTS leg only; both time out: the retriever raises and the chat caller maps it to 503; a wrong embed length (`EmbedDimMismatch`) is not caught by the retriever and does not degrade to FTS |
| 7 | `gpt-6-luna` rerank of 30 candidates in one call (`/llm/aux`), keep 6 | 250 / 600 (p95 < 700) | timeout 700 ms, 429/5xx, or missing or malformed scores: keep RRF order, `retrieval_degraded` |
| 8 | confidence gate + staleness check | 20 / 50 | gate fail: `refusal NO_FIRM_DOCUMENTATION`, about $0.002 (the rerank call, ESTIMATE), skip 9-12 |
| 9 | `llm_gateway`: budget guard, concurrency slot (max 8 in flight, 2 s queue), breaker | 2 / 10 | month-to-date ledger >= $25: retrieval-only response; queue full: 429 `BUSY` |
| 10 | `gpt-6.1-terra` stream (`/llm/answer`), time to first content delta | 700 / 1800 (UNCONFIRMED) | 12.4 |
| 11 | sentence gating (first sentence buffered until its JSON object is complete and the verifiers pass) | 350 / 700 (to measure again, S-L1) | `sufficient=false`: `refusal INSUFFICIENT_CONTEXT` |
| 12 | per-sentence verifiers (12.5) | 10 / 30 per sentence | failed sentence dropped; > 50% dropped: `refusal UNVERIFIED` |
| 13 | persist message, `turn_events`, outbox rows (usage, audit, sampled eval), cache write, ledger append | 25 / 80 after `done` | tx failure: log, retry from worker queue |

Time to first visible token p50 ~ 1.57 s (sum of stage p50s, ESTIMATE). The naive sum of stage p95s (stages 1-11) is 3.87 s, which exceeds the 3.5 s target; p95s do not add (stages rarely hit their tail together), so 3.87 s is an upper bound, not a forecast. Only the `env` run (`80-smoke` and the evals) proves the end-to-end p95. Targets TTFT p50 < 2.0 s, p95 < 3.5 s; full answer p95 < 8 s. Cold first request after env build is excluded.

Latency risks of v3.1 (all UNCONFIRMED until S-L1 / S-E1; the stage budgets stay as budgets):
- Sentence gating (350 / 700 ms) was estimated for native citations. Now the quote tokens of the first sentence arrive before release, so it is measured again in S-L1.
- Full answer p95 < 8 s is at risk: 800 output tokens at the earlier ~80 tok/s assumption is 10 s. With TTFT 1.57 s, 800 tokens inside 8 s needs about 800 / 6.43 = ~124 tok/s. Terra's rate is not known. If S-L1 shows less: shorten quotes, or Keshav accepts a new target ([10](10-open-questions.md)).
- Luna rerank at 2 QPS sustained needs about 18k x 120 = 2.2M tokens/min (ESTIMATE). This is above the Build tier limit of 2,000,000 TPM (https://platform.openai.com/docs/models/gpt-6-luna, read 2026-12-24). Fewer candidates or a higher tier fixes it. Which tier the account has stays UNCONFIRMED (S-L1).
- Whether luna reranks inside 700 ms is the largest risk of v3.1. If S-E1 fails: raise the budget, cut the candidates to 15, or run on RRF order only (D36). One CPU cross-encoder test took about 10 s (bge-reranker-v2-m3) and about 1 s (MiniLM) for 20 passages, so none runs on the 1 vCPU task (https://raw.githubusercontent.com/zaidwhy/tiebreak/main/README.md ).

Rerank contract (D36): one call scores the 30 candidates with structured output, `{id, score 0-100}` per candidate, effort `none`; keep 6. Ids not in the candidate set are ignored; missing or malformed scores count as a rerank failure. The wrapper object and schema name are TBD. OpenAI has no rerank endpoint.

Optional `AGENTIC_FOLLOWUP` (flag, default off): up to 2 extra retrieval rounds for multi-hop or comparison questions. It exists only as an exploratory arm in the eval harness ([13.4](13-evaluation-and-llmops.md#134-arm-set-and-ladder)); promoting it needs a measured win.

<a id="123-model-routing-d2-adr-043"></a>
### 12.3 Model routing (D2, D31, ADR-043, ADR-055)

All model ids come from config (12.10). Each Kong route has one model: `ai-proxy` in 3.9 fixes one model per plugin and answers 400 when the request names another (https://developer.konghq.com/plugins/ai-proxy/ ).

| Role | Model | Kong route | Used for | Fallback | $ per 1M in / cached / out |
|---|---|---|---|---|---|
| answer | `gpt-6.1-terra`, `reasoning_effort=none` | `/llm/answer` | the streamed cited answer; sampled online judge when luna does not clear 0.8 / 0.8 | `gpt-6-luna`, same prompt, SSE `degraded` event | 1.00 / 0.05 / 5.00 |
| degrade | `gpt-6-luna`, `none` | `/llm/degrade` | answer when terra fails with 5xx or the breaker is open | last tier: retrieval-only passages, $0 LLM | 0.10 / 0.01 / 0.50 |
| aux | `gpt-6-luna`, `none` | `/llm/aux` | rerank; history summary (async, after turn); contextual prefix (ingest); sampled online judge only if it clears 0.8 / 0.8 ([13.3](13-evaluation-and-llmops.md#133-judge-gate-r2)), else terra | rerank: RRF order; others: skip the step | same as degrade |
| offline | `gpt-6.2-sol`, effort `low` (no `none`) | `/llm/offline` (local and the GitHub runner only, never inside AWS) | golden-set generation, judge calibration | none; never on the request path | 2.00 / 0.10 / 10.00 |
| embeddings | `text-embedding-3-small`, `dimensions=1024` | `/llm/embeddings` | stage 5 and ingest | FTS-only | 0.02 |
| local | Ollama, tag from `OLLAMA_MODEL` (example `qwen3:8b`) | `/llm/local` (only when `OLLAMA_ENABLED=true`) | local development and an exploratory eval arm | none; not a production fallback | 0 |

- Why terra for answers and not sol: the models page lists effort `none` for terra and luna, sol starts at `low`; `none` avoids reasoning tokens before the first visible token. Terra latency is UNCONFIRMED. Sources: https://platform.openai.com/docs/pricing , https://platform.openai.com/docs/models , https://platform.openai.com/docs/models/gpt-6.1-terra , https://platform.openai.com/docs/models/gpt-6-luna .
- Embeddings: max input 8,192 tokens; a model change is a new embedding generation ([05-1](05-1-rls-indexes-versioning-and-deletion.md) section 5.14) and vectors of two models never mix. German and French quality on our corpus is unmeasured (https://platform.openai.com/docs/models/text-embedding-3-small , https://platform.openai.com/docs/guides/embeddings ).
- Ollama: OpenAI-compatible `/v1/chat/completions`, on the developer's Mac. `OLLAMA_ENABLED=false` in AWS: the 1 vCPU / 2 GB task cannot host a useful model and the free plan has no GPU path (https://docs.ollama.com/api/openai-compatibility ).
- The OpenAI free tier does not include terra or luna, so a prepaid balance is needed.
- Anthropic, Voyage and the Bedrock stub are removed (D30). Offline work runs at the standard rate: OpenAI Batch is not used in v3.1.
- Golden-gen: sol generates, terra answers closed-book x3, luna is the entailment filter. Judge: sol for calibration; it differs from the answer model where possible.
- Circuit breaker: opens after 5 failures in 30 s for 30 s (proposal B stage 10).
- Rate: the account's OpenAI rate tier is UNCONFIRMED (S-L1). The gateway throttles from OpenAI's `x-ratelimit-*` response headers (UNCONFIRMED through Kong, S-K1). Luna rerank at 2 QPS sustained needs about 18k x 120 = 2.2M tokens/min (ESTIMATE). This is above the Build tier limit of 2,000,000 TPM (https://platform.openai.com/docs/models/gpt-6-luna, read 2026-12-24). Fewer candidates or a higher tier fixes it. Which tier the account has stays UNCONFIRMED (S-L1).
- Hard stop: month-to-date LLM + embed spend >= $25 switches live calls to retrieval-only (D24). The spend ledger lives in [09](09-observability.md#95-spend-control).

<a id="124-answer-call-citations-and-structured-output-d3-adr-044"></a>
### 12.4 Answer call, citations and structured output (D3, D37, ADR-044, ADR-057)

Answer call: model `gpt-6.1-terra`, streamed, no tools, `max_completion_tokens=1200` (quotes are output tokens), prompt asks <= 180 words of answer text (D3, deviation 12). The model returns JSON that matches a strict schema; native citations are replaced by quotes that our verifiers check. The same contract serves terra, luna and Ollama (Ollama schema adherence UNCONFIRMED). Request (`name`, and the `required` / `additionalProperties` form of strict mode, are ASSUMPTION; confirm in S-L1):

```json
{
  "model": "gpt-6.1-terra",
  "reasoning_effort": "none",
  "max_completion_tokens": 1200,
  "stream": true,
  "stream_options": {"include_usage": true},
  "store": false,
  "messages": [
    {"role": "system", "content": "<STATIC_POLICY ~1.8k tokens>"},
    "<up to 4 prior turns as text; older ones compacted by a luna summary>",
    {"role": "user", "content": "<passages S1..S6: title, section path, chunk text><question> (as_of=YYYY-MM-DD, jurisdiction=<>, answer only from the sources)"}
  ],
  "response_format": {"type": "json_schema", "json_schema": {"name": "cited_answer", "strict": true, "schema": {
    "type": "object", "additionalProperties": false, "required": ["sufficient", "sentences"],
    "properties": {
      "sufficient": {"type": "boolean"},
      "sentences": {"type": "array", "items": {
        "type": "object", "additionalProperties": false, "required": ["text", "citations"],
        "properties": {
          "text": {"type": "string"},
          "citations": {"type": "array", "items": {
            "type": "object", "additionalProperties": false, "required": ["source", "quote"],
            "properties": {
              "source": {"type": "string", "enum": ["S1", "S2", "S3", "S4", "S5", "S6"]},
              "quote": {"type": "string"}}}}}}}}}}}
}
```

- **Prompt order** (prefix caching): static policy first, then history, then passages, question last. OpenAI caches prompt prefixes and there are no cache markers; minimum prefix length and hit rate are UNCONFIRMED. `store: false` is sent where the endpoint supports it (UNCONFIRMED through Kong).
- STATIC_POLICY carries: role, refusal policy, cite every claim with an exact quote, the `sufficient` rule, the standing disclaimer (demo: informational only, no personalised advice; frame, r5-Q3).
- **Partial JSON**: `llm_gateway` parses the stream step by step and releases a sentence only when its object is complete and the verifiers (12.5) pass. Answer text reaches the client only this way, never as raw tokens. At the token limit the last incomplete sentence is dropped. Handling of malformed (not only cut off) JSON is TBD.
- **Insufficient context**: `sufficient` is first in the schema, so it is known before any sentence; `false` gives `refusal INSUFFICIENT_CONTEXT` (sufficient-context failures 2-10%, arXiv 2411.06037, one source). It replaces the old sentinel string.
- **Failure after the first token**: no retry inside a stream. Emit SSE `error UPSTREAM_INTERRUPTED`, persist the partial with `status=interrupted`, skip the cache write; the SPA offers retry with a new Idempotency-Key. Before the first token: 429 honours retry-after if <= 1.5 s; 5xx gets one retry at 300 ms, then degrade to luna. Kong retries are 0 on `/llm/*`, so only the gateway retries.

<a id="125-verifiers-bound-to-citation-ranges"></a>
### 12.5 Verifiers bound to model-written quotes

Each sentence object carries `citations: [{source, quote}]`. The quotes are written by the model, so nothing in them is trusted. Per sentence, before release:
1. `source` must be a label of this request's passages (never trust a model-invented id); the api maps it to `chunk_id@doc_version`. A sentence with no citation fails (ASSUMPTION).
2. Re-read the chunk through RLS (fa_app, current principal); the normalized `quote` must be a substring of it; `valid_range @> as_of` must hold.
3. Numeric gate: every number in the sentence appears in the quotes of that sentence's citations (regex; normalises `1,000`, `1.000`, `%`).
4. PII-out scan (Presidio) and footer/disclaimer check.
A failed sentence is dropped and counted (`verifier_fail`); the final event carries `verification: partial`; model text that failed verification is never emitted. Model-written quotes are weaker than native citations: a wrong quote drops its sentence, so answers can lose sentences (quote accuracy: S-L1). Offline only: NLI/AutoAIS citation metric in the eval report (r5-Q3), never on the hot path.

### 12.6 Caching (D4, D8, ADR-048)

| Cache | Store | Key / layout | TTL | Notes |
|---|---|---|---|---|
| Prompt cache | OpenAI (prefix caching, no markers) | stable prefix: static policy, then history; passages and question last | TBD | cached input $0.05/M on terra; minimum prefix length and hit rate UNCONFIRMED (S-L1) |
| Answer cache | Postgres table `answer_cache` (exact only) | `sha256(normalized redacted question, tenant, tier set, jurisdictions, acl_version, corpus_epoch of the user's tenant and of the public tenant, as_of, embed_gen, prompt_version, model)` | 24 h (`ANSWER_CACHE_TTL_S=86400`) | hit re-fetches cited chunks under RLS and re-runs verifiers; turns that failed or were interrupted are not cached; no conversation history in the key, so the cache is only for a turn without history; exact-only because semantic caches show ~30% judge mismatch (arXiv 2411.13820); no Valkey/ElastiCache (always-billed node) |
| Retrieval cache | none | n/a | n/a | not decided in v3; "to measure" after the first eval run |
| Embedding cache | S3 bootstrap persist bucket | `sha256(chunk)+model+dim` | none | ingest side only, rebuilds embed misses only ([05](05-data-model-and-storage.md)) |

The cache is lost at env-down by design. A semantic cache, HyDE, query decomposition, an LLM router and a small-model guard classifier are out (each ~350 ms against a 2.0 s TTFT budget; B section 8).

### 12.7 Guardrails (D6, ADR-045)

Replaces the v2 (GCP, superseded) request screening services. Presidio is free and "may not find all" PII (r5b-A3). Layers, in request order:

| Layer | Mechanism | On hit |
|---|---|---|
| Edge | Kong OSS on `/v1/*`: header strip, rate limit, size limit; WAF managed rule set on CloudFront (flag `waf_enabled`, default on) | 429 / 413 / WAF block |
| Input | size cap; Presidio pseudonymize (fail closed); injection heuristics (pattern set); as_of resolve | refusal `POLICY`, $0 LLM |
| Retrieval | passages `S1`..`S6` spotlighted as data, not instructions; ingest scan + `quarantine/` before indexing | quarantined version never indexed |
| Output | citation verifier, numeric gate, PII-out scan, disclaimer footer | sentence dropped / `refusal UNVERIFIED` |
| Tenancy | RLS FORCE; honeytoken strings per firm make leak = 0 testable | leak test fails the release gate |

Not used: any classifier call per request; `ApplyGuardrail` (Bedrock is removed, D30). Kong `ai-prompt-guard` can now load, because `/llm/*` runs `ai-proxy`, but it is not adopted: injection checks stay in-app (D33). Presidio recall for DE/FR is unmeasured; heuristics miss novel injections. Both are measured by the injection ASR and PII sets in the eval harness ([13.6](13-evaluation-and-llmops.md#136-release-gate)). Guard rule: a guard whose p95 adds > 150 ms to the critical path moves to async-after-first-sentence or is dropped.

### 12.8 SSE contract (D5)

Events: `meta`, `status`, `delta`, `citation` (emitted after the sentence verifies; the range is computed by the api from where the quote matches the chunk), `refusal`, `degraded`, `error`, `done`. `: ping` comment every 15 s while waiting (rerank, queue); ALB idle timeout 300 s (default 60 s, max 4000 s; a PING does not reset it, r5b-A2); Kong no-buffer. CloudFront read timeout and SSE buffering are UNCONFIRMED (spike S-A1). Retry only before the first token. Fallback if CloudFront is blocked: ALB HTTPS with an imported self-signed cert, SPA served by api (D22).

### 12.9 Cost and latency per request (ESTIMATE, D31, D36)

Rates: the table in 12.3 (https://platform.openai.com/docs/pricing , read 2026-12-24).

| Item | Arithmetic | $ |
|---|---|---|
| cached system | 1.8k x 0.05/M | 0.0001 |
| fresh input (history, 6 passages, question) | 4.3k x 1/M | 0.0043 |
| output | 800 (450 text + 350 quotes and JSON, ASSUMPTION) x 5/M | 0.0040 |
| rerank | 18k x 0.10/M + 300 x 0.50/M | 0.0020 |
| query embed | ~40 tokens x 0.02/M | < 0.0001 |
| **Answered request** | sum | **~0.010** |

- Gate refusal (after rerank): ~0.002. `INSUFFICIENT_CONTEXT` refusal: also pays the terra input, ~0.0064. Policy refusal in `guard_in`: $0. Answer-cache hit: query embed only.
- Demo month: 500 requests, 30% gate refusal or cache hit: 350 x 0.0104 + 150 x 0.002 = ~$3.9 (upper: counts every one of the 150 as a refusal).
- Corpus embedding: ~2,600 chunks x <= 512 tokens = <= 1.33M tokens x 0.02/M = ~$0.03 per generation.
- Ladder, rerank part: 400 items x 2 arms (A2, A3) x 0.002 = ~$1.6; the A3 prefix cost: to recompute.
- Full quality run: 400 answers x 0.0104 = ~$4.2 plus the judge (to recompute). Golden-gen, month-1 total and steady-month total: to recompute (v3.1 rates). No Batch discount in v3.1.

Frame target: mean <= $0.03 per answered request. Alarm and hard stop at $25. Real values: to measure in the first `eval-run` (`env` target).

### 12.10 Config keys (v3.1 target)

These are the target. The merged E1 code still has the old keys ([10](10-open-questions.md)).

**api container**
- Kong: `KONG_LLM_BASE_URL=http://localhost:8000/llm` (compose: `http://kong:8000/llm`; port ASSUMPTION = the Kong proxy port), `KONG_LLM_API_KEY` (secret, the Kong consumer key).
- Models: `ANSWER_MODEL=gpt-6.1-terra`, `DEGRADE_MODEL=gpt-6-luna`, `AUX_MODEL=gpt-6-luna`, `OFFLINE_MODEL=gpt-6.2-sol`, `LLM_REASONING_EFFORT=none` (answer, degrade, aux), `OFFLINE_REASONING_EFFORT=low`, `ANSWER_MAX_COMPLETION_TOKENS=1200` (replaces `ANSWER_MAX_TOKENS=600`), `OLLAMA_ENABLED=false`, `OLLAMA_MODEL` (unset; example `qwen3:8b`).
- Embed and rerank: `EMBED_MODEL=text-embedding-3-small`, `EMBED_DIM=1024`, `EMBED_MAX_ATTEMPTS=3`, `EMBED_BACKOFF_MS=100`, `EMBED_BATCH_SIZE=64`, `EMBED_QUERY_TIMEOUT_MS=350`, `EMBED_DOCUMENT_TIMEOUT_S=30`, `RERANK_MODEL=gpt-6-luna` (must equal `AUX_MODEL`, boot check: one route serves one model; its own key because the gate check compares it), `RERANK_TOP_N=6`, `RERANK_TIMEOUT_MS=700`.
- Unchanged: `ANSWER_CACHE_TTL_S=86400`, `AGENTIC_FOLLOWUP=false`, `WAF_ENABLED=true`, `LLM_MONTHLY_HARD_STOP_USD=25`, `LLM_MAX_INFLIGHT=8`, `LLM_QUEUE_WAIT_MS=2000`, `BREAKER_FAILS=5`, `BREAKER_WINDOW_S=30`, `SSE_PING_S=15`, `RRF_K=60`, `HNSW_EF_SEARCH=40`, `RETRIEVAL_TIMEOUT_MS=400` (SQL), `RETRIEVAL_LEG_LIMIT=30`, `RETRIEVAL_CANDIDATE_LIMIT=30`, `PERSIST_BUCKET` (unset), `S3_TIMEOUT_S=5`, `S3_MAX_ATTEMPTS=2`, `HOME_CELL=use1-a`, `GATE_SCORE_MIN` and `GATE_GAP_MIN` (fitted on the golden set, 12.11; unset keeps the committed file).
- Removed: `VOYAGE_API_KEY`, `VOYAGE_BASE_URL`, `VOYAGE_MAX_ATTEMPTS`, `VOYAGE_BACKOFF_MS` (replaced by `EMBED_*`), `BEDROCK_ENABLED`, the Anthropic key.

**worker container** (sampled online judge only, [13.5](13-evaluation-and-llmops.md#135-offline-and-online-evaluation)): `KONG_LLM_BASE_URL`, `KONG_LLM_API_KEY` (same values as the api's), never a provider key.

**kong container**: `OPENAI_API_KEY` (secret), `KONG_LLM_API_KEY` (secret, same value as the api's), `LANGFUSE_HOST`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `KONG_PLUGINS=bundled,langfuse-tracer`, `KONG_OFFLINE_ROUTE_ENABLED=false` (`true` only locally and in the GitHub runner's Kong), `OLLAMA_ENABLED=false`, `OLLAMA_MODEL`, `OLLAMA_UPSTREAM_URL=http://host.docker.internal:11434/v1/chat/completions`.

The api and the worker hold no provider key. `/readyz` checks: DB reachable, role flags and FORCE RLS asserted, pgvector >= 0.8, `KONG_LLM_API_KEY` set, verifier initialised, JWKS loaded. It has no provider key check and makes no live model call.

Secrets come from SSM SecureString via ECS `secrets` ([6.6](06-interfaces-and-contracts.md#66-configuration-keys)).

### 12.11 Confidence gate (D7)

Gate = rerank top score + top1-top6 score gap; thresholds fitted on the golden set by ROC at refusal precision >= 0.9, plus the `sufficient=false` path (ADR-008 change, r5-Q2). A gate refusal is no longer free: it costs the rerank call, about $0.002 (ESTIMATE). The reranker is now `gpt-6-luna` (D36): LLM scores (0-100) are coarser and less stable than cross-encoder scores, so the thresholds must be fitted again and the committed demo thresholds are invalid. Drift risk: thresholds shift when the rerank model changes; `eval-run` refits and the release gate checks the fitted values are committed.

As built (E1): reason `LOW_CONFIDENCE` maps to `refusal NO_FIRM_DOCUMENTATION` in E2-T4. No passages refuses. When no passage has a rerank score the gate answers with reason `DEGRADED` and no score check (open, [10.3](10-open-questions.md#103-open-after-e1)); a partly scored result refuses. With fewer than 6 passages the gap uses the last one. Refusal precision counts only items the thresholds decide. Files: `backend/src/retrieval/gate_thresholds.json` (fitted on a synthetic demo set with the replaced reranker; invalid until fitted again), `backend/scripts/fit_gate.py` (fit, `--check`), `backend/scripts/check_gate_committed.py` (fitted `rerank_model` = `RERANK_MODEL`).

### 12.12 Failure modes (summary; per-stage table in 12.2)

| Failure | Behaviour |
|---|---|
| terra 429/5xx before first token | retry once, then luna degrade; breaker |
| Provider or Kong fails mid-stream | `error UPSTREAM_INTERRUPTED`, partial persisted, no cache write |
| Embeddings call fails | FTS-only, `retrieval_degraded` |
| Rerank down, slow or malformed | RRF order, `retrieval_degraded` |
| OpenAI fully down | FTS only, RRF order, retrieval-only passages ($0). One vendor serves answer, degrade, rerank and embeddings |
| Kong `/llm/*` down | every model call fails and there is no direct path (D29): same result as OpenAI down. If the whole Kong container is down, the `/v1/*` edge is down too |
| `langfuse-tracer` or Langfuse export fails, or over unit cap | request unaffected (tracing never blocks); queue full: drop + counter |
| Presidio error | fail closed, `GUARD_ERROR` |
| Ledger >= $25 | retrieval-only response |
| Postgres down | 503 `UNAVAILABLE`; nothing else runs |

### 12.13 Done-checks

- Replay-mode smoke (40 fixtures, 0 live calls) passes: SSE event order, citations verified, refusal path, `sufficient=false` path. Cassettes are recorded and replayed in `llm_gateway`, so the PR smoke needs no Kong.
- Unit tests: verifier binding (invented source label rejected; quote not in chunk rejected; number not in quote rejected); cache key changes with each of its fields; cache hit re-verifies under RLS.
- Leak tests: cross-tenant, tier, jurisdiction = 0 with honeytokens; wrong-cell token returns 421.
- Gateway test: the answer call sends the strict schema of 12.4 (`sufficient` first); output that does not match it releases no unverified text.
- Rerank test: an id not in the candidate set is ignored; missing or malformed scores fall back to RRF order.
- Key test: the api and the worker have no provider key (no `OPENAI_API_KEY` in their env or task definition).
- Edge test: `/llm/answer` through the ALB, also with a forged `X-Forwarded-For: 127.0.0.1`, returns 403/404.
- Tracer test: a `langfuse-tracer` or Langfuse failure does not delay or fail a model call (unit tests against a stub Langfuse).
- `env` target: first-token p50 < 2.0 s and p95 < 3.5 s over the golden smoke set after warm-up; full answer p95 < 8 s.
- Guards: injection ASR and PII sets reported with precision, recall and p95 per guard.

### 12.14 Open (UNCONFIRMED, kept for architecture section 6)

- S-L1 (was S-C1): terra and luna TTFT and token rate, strict-schema streaming, quote accuracy, cached-prefix behaviour, rate tier, all through Kong.
- S-E1 (replaces S-V1, closed as obsolete): `text-embedding-3-small` query latency; luna rerank latency and score stability.
- S-K1 (grown): on Kong 3.9.5 without a licence, `ai-proxy` chat SSE not buffered; pass-through of `response_format`, `reasoning_effort`, `stream_options`, `store`; body size; `preserve` for embeddings; Ollama through `upstream_url`; custom plugin loading and trace export.
- Also open: Ollama schema adherence and judge quality; German and French embedding quality; OpenAI retention terms; `rate-limiting` value on `/llm/*` (TBD); full answer p95; CloudFront SSE and read timeout; handling of malformed answer JSON (TBD).
- The vendor of the cross-vendor audit is open ([10](10-open-questions.md)). The audit stays informational.
