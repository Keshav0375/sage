> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 12-1. AI system: token limits and cost

Split from [12](12-ai-system.md) to keep it within the line limit. Section numbers stay 12.9 and 12.15.

### 12.9 Cost and latency per request (ESTIMATE, D31, D36)

Rates: the table in [12.3](12-ai-system.md#123-model-routing-d2-d31-adr-043-adr-055) (https://platform.openai.com/docs/pricing , read 2026-12-24).

| Item | Arithmetic | $ |
|---|---|---|
| cached system | 1.8k x 0.05/M | 0.0001 |
| fresh input (history, 6 passages, question) | 4.3k x 1/M | 0.0043 |
| output | 800 (450 text + 350 quotes and JSON, ASSUMPTION) x 5/M | 0.0040 |
| rerank (15 candidates) | 9k x 0.10/M + 150 x 0.50/M | 0.000975 |
| query embed | ~40 tokens x 0.02/M | < 0.0001 |
| **Answered request** | sum | **$0.0093658** |

- Gate refusal (after rerank): ~0.001. `INSUFFICIENT_CONTEXT` refusal: also pays the terra input, ~0.0054. Policy refusal in `guard_in`: $0. Answer-cache hit: query embed only.
- Demo month: 500 requests, 30% gate refusal or cache hit: 350 x 0.0094 + 150 x 0.001 = ~$3.4 (upper: counts every one of the 150 as a refusal).
- Corpus embedding: ~2,600 chunks x <= 512 tokens = <= 1.33M tokens x 0.02/M = ~$0.03 per generation.
- Ladder, rerank part: 400 items x 2 arms (A2, A3) x 0.000975 = ~$0.8; the A3 prefix cost: to recompute.
- Full quality run: 400 answers x 0.0094 = ~$3.75 plus the judge (to recompute). Golden-gen, month-1 total and steady-month total: to recompute (v3.1 rates). No Batch discount in v3.1.

Frame target: mean <= $0.03 per answered request. Spend limits are per tenant ([09 9.5](09-observability.md#95-spend-control)). The costs of the prod load steps are in [02 2.5](02-quality-attributes.md#25-cost-monthly-us-east-1). Real values: to measure in the first `eval-run` (`env` target).

### 12.15 OpenAI token limits, tiers and shed ladder (D43, ADR-060)

Control tokens, not slots. OpenAI limits and price are the real capacity limit ([decision-v3.2](../../library/research/r5/decision-v3.2.md) sections 1 and 3). Load steps L1 / L2 / L3 = 1 / 10 / 50 questions per second at peak (ASSUMPTION). Prod only for the tiers; all numbers ESTIMATE.

| | L1 | L2 | L3 |
|---|---|---|---|
| Tier; spend / monthly cap | Launch; $1.9k / $5k | Grow; $18.5k / $200k | Grow; $92.7k / $200k |
| terra need (6.9k tokens a question) / limit per minute | 0.41M / 4M | 4.14M / 40M | 20.7M / 40M |
| luna need (9.15k) / limit per minute | 0.55M / 10M | 5.49M / 180M | 27.5M / 180M |

- The Build tier (cap $500, terra 1M TPM, luna 2M TPM) is too small for L1: buy credit for Launch first, and reach Grow before L2. Alarm at 70% of the cap.
- OpenAI ramp rule: over 1M input TPM, at most +50% per 15 min, so an L2 morning ramp takes 60 min (terra) to 75 min (luna). The ladder covers it; ask OpenAI for a higher ramp before L2. Whether the rule counts per model is not documented.

**Shed ladder, per model.** It starts when the remaining tokens (OpenAI headers) are < 20%, or on a 429 `slow_down`.

| Short model | Action |
|---|---|
| luna | stop the optional luna calls (history summaries, online judge); rerank goes on |
| terra | answer with luna, marked degraded |
| real 429 from luna, or both refuse | passages only |

- Recovery: a level ends at the time in `x-ratelimit-reset-tokens` or `retry-after`. With neither, one call tests it after 10 s.
- If Kong does not pass the headers (E2-T1), only 429 and `retry-after` drive the ladder.
- The ladder state comes from OpenAI's headers, which all tasks share. Slots and the breaker stay per process, on purpose.
- Trigger for a shared Lua token bucket in Valkey: 429s stay over 1% of calls for 15 min although shedding works (expected near L3).
- Ingest and evals use their own OpenAI projects with limits (D50, ADR-067), so they do not eat the chat limits.
