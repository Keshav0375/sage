EVIDENCE (r5 Q1, Anthropic + Langfuse docs). All pages read 2026-12-13 via WebFetch (small-model extraction; quotes as returned). API version header on pages: anthropic-version 2026-10-21. ADRs 005-018 not re-read; only r4/V-docs-ai.md (it has no Anthropic/Langfuse content, so "changed vs r4" = n/a for all sections).

## Q1 Models and prices
Source: https://platform.claude.com/docs/en/models/overview and https://platform.claude.com/docs/en/about-claude/pricing (read 2026-12-13)
- Current lineup is Fable 5.2, Opus 5.5, Sonnet 5.5, Haiku 5.5 (Fable is a new top tier above Opus). "If you're unsure which model to use, start with Claude Opus 5.5 for most workloads. Use Claude Fable 5.2 for demanding reasoning and long-horizon agentic work".
- IDs: claude-opus-5-5, claude-sonnet-5-5, claude-haiku-5-5, claude-fable-5-2. Bedrock: anthropic.claude-opus-5-5 / anthropic.claude-sonnet-5-5 / anthropic.claude-haiku-5-5 (Fable: global.anthropic.claude-fable-5-2). Google Cloud (Google managed) and Foundry use the same ids as the API.
- All four: context "1M tokens", max output "128K tokens", adaptive thinking, knowledge cutoff Jun 2026. Retirement not sooner than: Opus 5.5 2027-09-22, Sonnet 5.5 2027-09-28, Haiku 5.5 2027-10-07.
- Price per MTok (input / 5m write / 1h write / cache read / output):
  - Opus 5.5: $4 / $5 / $8 / $0.20 / $20
  - Sonnet 5.5: $2 / $2.50 / $4 / $0.10 / $10
  - Haiku 5.5 (prompt <=100K): $0.10 / $0.125 / $0.20 / $0.01 / $0.50; (prompt >100K): $0.50 / $0.625 / $1 / $0.05 / $2.50. "a request over the threshold pays the higher prices even when part of its prompt is a cache hit". Haiku 5.5 is the only model with length-tiered pricing.
  - Fable 5.2: $8 / $10 / $16 / $0.20 / $40
- Cache read is 0.05x on Opus 5.5 and Sonnet 5.5 (not 0.1x): "Cache hits and refreshes on Claude Opus 5.5 and Claude Sonnet 5.5 are priced at 0.05x the base input price."
- Batch: "50 percent discount on both input and output tokens". Opus 5.5 $2/$10, Sonnet 5.5 $1/$5, Haiku 5.5 $0.05/$0.25 (<=100K). Batch and caching stack.
- Tokenizer: "Claude 4.7 and later models ... produces approximately 30% more tokens for the same text" (budget tokens with count_tokens on the target model, not old estimates).
- Tool-use system prompt: 286 tokens (auto/none) on Opus/Sonnet/Haiku 5.5.
- US-only inference (inference_geo "us"): "1.1x multiplier on all token pricing categories". Bedrock/Vertex regional endpoints "include a 10 percent premium over global endpoints".
- Routing guidance from vendor: "start with Claude Opus 5.5 for most workloads. Then, try a lower effort level, Claude Sonnet 5.5, or Claude Haiku 5.5, and compare cost per completed task." Haiku 5.5 described as "For high-volume, latency-sensitive tasks such as classification, extraction, and routing". Sonnet 5.5 "best combination of speed and intelligence".
- Models API note: Sonnet 5.5 reports thinking.types.disabled.supported = false (cannot turn thinking fully off; can use "between_tools"). Default effort: Opus/Haiku medium, Sonnet high. Check this for latency of a RAG answer call (UNCONFIRMED how it affects short QA latency; set effort explicitly).
- Note: Opus 4.x/Sonnet 4.6 older ids are cheaper/dearer differently (Opus 5 and 4.x at $5/$25; Sonnet 4.6 $3/$15). Opus 5.5 is cheaper than Opus 5.
changed vs r4/V-docs-ai.md: n/a (r4 did not cover Anthropic).

## Q2 Prompt caching
Source: https://platform.claude.com/docs/en/build-with-claude/prompt-caching (read 2026-12-13; page 156K chars, first 100K read)
- TTL: "By default, the cache has a 5-minute lifetime. The cache is refreshed for no additional cost each time the cached content is used." 1h via "cache_control": {"type":"ephemeral","ttl":"1h"}.
- Min cacheable tokens: 512 for Opus 5.5, Sonnet 5.5, Haiku 5.5, Fable 5.2 (also Opus 5, Fable 5.x); 1,024 for Opus 4.8, Sonnet 5, Sonnet 4.6; 2,048 Opus 4.7; 4,096 Opus 4.6/4.5, Haiku 4.5. Shorter prompts "no error is returned" (silently uncached).
- Breakpoints: "up to 4 cache breakpoints". Automatic caching exists: one top-level "cache_control": {"type":"ephemeral"}; "applies the cache breakpoint to the last cacheable block and moves it forward as conversations grow". It uses one of the 4 slots; if all 4 explicit slots used the API returns 400. Not available on Bedrock bedrock-runtime (400 on top-level cache_control).
- Lookback: "The system checks at most 20 positions for each breakpoint".
- Multipliers: 5m write 1.25x, 1h write 2x, read 0.1x (0.05x Opus/Sonnet 5.5). Break-even: 1 read for 5m, 2 reads for 1h.
- Priority Tier counting uses same multipliers (not relevant, see Q7).
- Design impact: a RAG answer prompt is usually system prompt + policy + per-query retrieved chunks. Cache only the static prefix (system, tools, disclaimers); chunks vary and break the prefix. 512-token minimum makes caching easy for small system prompts on 5.5 models.
changed vs r4: n/a.

## Q3 Structured outputs
Source: https://platform.claude.com/docs/en/build-with-claude/structured-outputs (read 2026-12-13; 100K of 114K chars read)
- GA: frontmatter "status: stable"; all platforms stable (Claude API, Bedrock, Claude Platform on AWS, Google Cloud, Foundry).
- Models: claude-opus-5-5, claude-sonnet-5-5, claude-haiku-5-5 (plus Fable, Opus 5, Sonnet 5, Opus 4.5-4.8, Sonnet 4.6, Haiku 4.5).
- Parameter: output_config.format = {"type":"json_schema","schema":{...}}. Strict tools: "strict: true" on a tool "Guarantee schema validation on tool names and inputs"; both can be combined.
- Schema limits: "required and additionalProperties (must be set to false for objects)"; "Array minItems (only values 0 and 1 supported)"; NOT supported: "Recursive schemas", "oneOf (use anyOf instead)", "not" (list continues past what I read, UNCONFIRMED remainder, e.g. numeric min/max, string length).
- "Compiled grammars are cached for 24 hours from last use." First use of a schema adds compile latency (warm schemas at deploy/startup).
- INCOMPATIBLE with citations (see Q4): 400 error if both.
- UNCONFIRMED: numeric limits (max schema properties/depth, max optional params) in the unread tail of the page.
changed vs r4: n/a.

## Q4 Citations
Source: https://platform.claude.com/docs/en/build-with-claude/citations (read 2026-12-13)
- Stable on all platforms; supports Opus 5.5, Sonnet 5.5, Haiku 5.5 ("All active models support citations").
- Custom RAG fit: documents may be PDF, plain text, or "custom content" documents; for custom content "The API uses your content blocks as they are and does no further chunking" and citations return content-block index ranges. Doc text: "if you want Claude to be able to cite specific sentences from your RAG chunks, you should put each RAG chunk into a plain text document. Otherwise, if you do not want any further chunking ... you can put RAG chunks into custom content document(s)." Also search_result blocks exist (named in the incompatibility note: "document blocks or search_result blocks"). I did not read the dedicated search_result section (UNCONFIRMED details: required fields, per-request limits).
- Rule: "Set citations.enabled=true on each of your documents. A request can't mix documents that have citations enabled with documents that don't." "Claude can cite text but not images."
- CONTRADICTS a combined design: "Citations cannot be used together with structured outputs ... If you enable citations on any user-provided document ... and also include the output_config.format parameter ... the API returns a 400 error." Reason: "citations require interleaving citation blocks with text output".
  - Implication: if ADR needs both a JSON answer schema and native citations, pick one: (a) native citations + free text, parse sources from citation blocks; or (b) structured output with your own chunk-id fields and validate server-side; or (c) two calls. UNCONFIRMED: whether strict tool use (strict:true tools) with citations is also blocked (page names output_config.format only).
- Cited text does not count toward output tokens (UNCONFIRMED here; not read).
- Streaming: "citations arrive as a citations_delta delta type inside content_block_delta events. Each delta contains a single citation to add to the citations list on the current text content block."
changed vs r4: n/a.

## Q5 Agent patterns, tool use
- Building effective agents (published 2024-12-19; page now carries a note that tooling has changed and points to Managed Agents) https://www.anthropic.com/engineering/building-effective-agents (read 2026-12-13): "we recommend finding the simplest solution possible, and only increasing complexity when needed." Often "a single LLM call with retrieval and examples is enough." Workflows = "predefined code paths"; agents = LLM "decide its own process and tool use", with "higher latency and cost, plus the risk of compounding errors". => Retrieval-first QA should be a fixed workflow (retrieve, rerank, one generation call); agentic search only where step count is unpredictable.
- Tool runner (SDK): status beta on all platforms; "handles the agentic loop, error wrapping, and type safety"; "When you need human-in-the-loop approval, custom logging, or conditional execution, use the manual loop instead." https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-runner (read 2026-12-13). For a financial advice product with compliance checks, manual loop is the vendor-suggested choice.
- Programmatic tool calling: status stable, supports Opus 5.5/Sonnet 5.5/Haiku 5.5; requires code execution tool "code_execution_20260120 or later"; ZDR "not-eligible ... data retained up to 30 days"; available on Claude API, Claude Platform on AWS, Google Cloud (Anthropic managed), Foundry; NOT on Bedrock or Google managed. https://platform.claude.com/docs/en/agents-and-tools/tool-use/programmatic-tool-calling (frontmatter only read). => Poor fit for PII/financial data under retention rules; skip.
- Context editing: beta (header context-management-2025-06-27); clear_tool_uses_20250919 defaults "trigger of 100,000 input tokens and keep of 3 tool uses"; memory tool memory_20250818; "For most use cases, server-side compaction is the primary strategy for managing context in long-running conversations" (compact_20260112). https://platform.claude.com/docs/en/build-with-claude/context-editing (read 2026-12-13). Not needed for single-turn RAG; relevant only to long chat sessions.
- Claude Managed Agents exists ($0.08 per session-hour plus tokens, no Batch discount, not on Vertex/Foundry-Google). Not recommended for this design (UNCONFIRMED relevance).
changed vs r4: n/a.

## Q6 Streaming
- Fine-grained tool streaming: status stable, all listed models incl. 5.5 family, all platforms; enable per tool "eager_input_streaming": true. Warning: "you might receive partial or invalid JSON"; guard parse, handle max_tokens cut. The old beta header fine-grained-tool-streaming-2025-05-14 is superseded by the per-tool field. https://platform.claude.com/docs/en/agents-and-tools/tool-use/fine-grained-tool-streaming (read 2026-12-13).
  - Note: with strict tools the doc says eager streaming skips validation; combining with strict:true guarantees is UNCONFIRMED.
- Streaming + citations: citations_delta events (see Q4).
- Errors: "an error can occur after the API returns a 200 response" mid-stream; "The SDK doesn't retry an error in a stream." https://platform.claude.com/docs/en/api/errors (read 2026-12-13). Design: the UI/gateway must handle a mid-stream failure (restart or show partial + error).
changed vs r4: n/a.

## Q7 Resilience
Source: https://platform.claude.com/docs/en/api/errors ; https://platform.claude.com/docs/en/api/service-tiers (read 2026-12-13)
- "529 - overloaded_error: The API is temporarily overloaded." and "A 529 error can occur when the API experiences high traffic across all users." (not tied to your own rate limit, unlike 429).
- SDK retries: "By default, the SDK retries a failed request up to two times (three attempts in all)"; retries connection errors, timeouts, 408, 409, 429, and 500+; waits per retry-after else "exponential backoff from 0.5 to 8 seconds"; follow x-should-retry. Spend-cap 429 "keeps failing until access resumes" so cap retries on 429.
- Priority Tier is effectively gone: "Priority Tier capacity commitments are no longer available for purchase"; "Service tiers are legacy"; supported models list EXCLUDES Opus 5.5, Sonnet 5.5, Haiku 5.5, Fable 5.2. Target when it existed: "99.5 percent uptime". => No vendor-sold way to reduce 529s on the 5.5 models; ADRs that assume Priority Tier must change. For guaranteed capacity: "contact sales".
- Multi-provider: the 5.5 models are listed on Bedrock (anthropic.claude-*-5-5), Google Cloud Google-managed and Anthropic-managed, Foundry, and Claude Platform on AWS (same ids as API). Caveats: automatic caching not on Bedrock bedrock-runtime; programmatic tool calling not on Bedrock/Google managed; Bedrock/Vertex set their own lifecycle dates and pricing; regional endpoints cost +10%. Bedrock ID shown is for the bedrock-mantle endpoint (a model served only on bedrock-runtime shows an inference profile id instead). Per-region availability of the 5.5 models: UNCONFIRMED (not checked via AWS/GCP docs).
- Fallback pattern (inference, not a vendor quote): same model via second platform (Bedrock/Vertex) is the vendor-offered failover; also drop one tier (Opus -> Sonnet -> Haiku) on 529.
changed vs r4: n/a.

## Q8 Contextual retrieval
Source: https://www.anthropic.com/news/contextual-retrieval (read 2026-12-13)
- "Contextual Embeddings reduced the top-20-chunk retrieval failure rate by 35%" (5.7% -> 3.7%).
- "Combining Contextual Embeddings and Contextual BM25 reduced the top-20-chunk retrieval failure rate by 49%" (5.7% -> 2.9%).
- "Reranked Contextual Embedding and Contextual BM25 reduced the top-20-chunk retrieval failure rate by 67%" (5.7% -> 1.9%).
- Cost: "the one-time cost to generate contextualized chunks is $1.02 per million document tokens" (computed with prompt caching at the 2024 Claude 3 Haiku prices; not valid today). Recompute for Haiku 5.5: cache-read $0.01/MTok, input $0.10, output $0.50 per MTok, but check 100K-prompt threshold (a whole document in the prompt over 100K tokens costs 5x).
- Pairs with the Voyage contextual models already in r4 (voyage-context-4) as an alternative that avoids the per-chunk LLM cost.
changed vs r4: n/a (new topic).

## Q9 Langfuse
- Python SDK: major version 5 ("Python SDK v5" alongside JS/TS v6), OTel based: "Based on OpenTelemetry, so you can use any OTEL-based instrumentation library for your LLM stack." Package "langfuse". APIs: get_client() singleton, start_as_current_observation(as_type=...), propagate_attributes() (user_id, session_id), flush(), auth_check(). https://langfuse.com/docs/observability/sdk/overview (read 2026-12-13). The decorator name (observe) not confirmed on this page.
- Prompt management: versioning + labels; "Prompts are cached client-side by the SDK, so retrieving them is as fast as reading from memory." https://langfuse.com/docs/prompt-management/overview (read 2026-12-13). Self-host/Hobby availability of the feature: UNCONFIRMED (page silent).
- Datasets/experiments: langfuse.run_experiment(...) (local data) and dataset.run_experiment(...) (hosted); item-level evaluators via evaluators=, run-level via run_evaluators=; "By default, fetching a dataset returns its latest version." Min SDK version for run_experiment: UNCONFIRMED (only multi-modal >= 4.10.0 stated). https://langfuse.com/docs/evaluation/experiments/experiments-via-sdk (read 2026-12-13).
- LLM-as-judge: evaluators attach to rules that select incoming observations/traces; "Observation evaluators also work in batch evaluation and prompt experiments"; judge uses an LLM connection; "The judge model should support structured output so scores can be reliably parsed." Self-host: "the worker container... needs network egress to the LLM provider". Hobby availability: UNCONFIRMED (page silent). https://langfuse.com/docs/evaluation/evaluation-methods/llm-as-a-judge (read 2026-12-13).
  - Note: judge model on Claude cannot combine citations with structured outputs, but a judge call has no citations so fine.
- Pricing (cloud): Hobby free, "50k units/month, 2 users, and 30 days of data access", "no credit card required", 1 annotation queue, 2 alerts. Core $29/month: 100k units, $8 per extra 100k, 90 days, unlimited users. Pro $199/month: 3 years data; Teams add-on $300/month. https://langfuse.com/pricing (read 2026-12-13).
- Self-host: "Langfuse is open source and you can self-host it for free"; license name and feature gating NOT stated on pricing page (UNCONFIRMED; read langfuse.com/self-hosting).
changed vs r4: n/a. (Open item from the project context: ticket E0-T8 "SDK 5.x wrapper" matches the current v5 major.)

## Improvements
- Citations and output_config.format are mutually exclusive (400): decide the answer contract (native citations with parsed text, or JSON with own source ids) before writing the generation ADR.
- Remove any reliance on Priority Tier for the 5.5 models; use SDK retry (max_retries) plus tier fallback (Opus -> Sonnet -> Haiku) and a same-model Bedrock/Vertex secondary; handle mid-stream errors in the gateway.
- Re-cost all LLM budgets with 5.5 prices: Sonnet 5.5 $2/$10 (cache read $0.10), Haiku 5.5 $0.10/$0.50 (watch the >100K prompt tier), Opus 5.5 $4/$20; plus ~30% token inflation from the new tokenizer.
- Use Batch (50% off) for contextual-chunk generation and eval runs.
- Prefer a fixed RAG workflow and manual tool loop; skip programmatic tool calling (30-day retention, not on Bedrock/Google managed) and Managed Agents.
- Cache only static prefix; 512-token minimum on 5.5 models.
- Langfuse: stay on Python SDK v5 (OTel); Hobby cap 50k units and 30 days retention may be too small for production, plan Core ($29) or self-host.

## Gaps (UNCONFIRMED)
- search_result block spec details; whether strict tools also conflict with citations; remaining structured-output limits.
- Whether Sonnet 5.5 "thinking cannot be disabled" hurts short QA latency; effort setting guidance for QA.
- Rate limits (RPM/TPM per tier) for 5.5 models; per-region 5.5 availability on Bedrock/Vertex.
- Langfuse: license, feature gating on self-host, Hobby access to LLM-as-judge and prompt management, observe decorator name.
- Mid-stream 5.5 behaviour with eager_input_streaming plus strict.
