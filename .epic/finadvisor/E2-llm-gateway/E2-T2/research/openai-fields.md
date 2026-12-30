# E2-T2 OpenAI API facts for s_l1.py and s_e1.py

All URLs read 2026-12-30. No key used, no paid call. Quotes come through a page-to-text fetcher (short excerpts).
`platform.openai.com/docs/*` answers 301 to `developers.openai.com/api/docs/*`.

Sources:
- [PR] https://developers.openai.com/api/docs/pricing
- [TERRA] https://developers.openai.com/api/docs/models/gpt-6.1-terra
- [LUNA] https://developers.openai.com/api/docs/models/gpt-6-luna
- [EMB-M] https://developers.openai.com/api/docs/models/text-embedding-3-small
- [PC] https://developers.openai.com/api/docs/guides/prompt-caching
- [SO] https://developers.openai.com/api/docs/guides/structured-outputs
- [RL] https://developers.openai.com/api/docs/guides/rate-limits
- [CC] https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create
- [EMB] https://developers.openai.com/api/reference/resources/embeddings/methods/create
- [SDK] https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/ (vendor's generated types, `main`)

## Answer

Both scripts can build their bodies as the ticket says. All fields below exist on Chat Completions in the current docs.
Budgets 1 and 4 USD hold without hedging. With `--hedge-ms` the s_e1 run can pass 4 USD.
What Kong passes through is not covered here.

### 1. Request fields (`POST /v1/chat/completions`)

| Field | Exact JSON | Quote | Source |
|---|---|---|---|
| cache mode | `"prompt_cache_options": {"mode": "explicit"}` | "Options for prompt caching. Supported for `gpt-5.6` and later models." | [CC]; [SDK] `chat/completion_create_params.py` |
| breakpoint | on a text part: `{"type": "text", "text": "...", "prompt_cache_breakpoint": {"mode": "explicit"}}` | "Marks the exact end of a reusable prompt prefix." | [CC]; [SDK] `chat/chat_completion_content_part_text_param.py` |
| system as parts | `{"role": "system", "content": [ <part> ]}` | content is `Union[str, Iterable[ChatCompletionContentPartTextParam]]` | [SDK] `chat/chat_completion_system_message_param.py` |
| explicit, no breakpoint | rerank body: options only | "When no explicit breakpoints are placed, the request does not use prompt caching or create cache writes." | [PC] |
| min prefix | 1,024 tokens | "The minimum cacheable prompt length is 1,024 tokens for GPT-5.6 and later"; "Tokens in the OpenAI-provided hidden system content do not count toward this minimum." | [PC] |
| ttl | do not send | default `30m`; breakpoint `ttl` is `"30m"` or `"12h"` | [SDK], [PC] |
| effort | `"reasoning_effort": "none"` | "`none`, `low`, `medium` (default), `high`, `xhigh`, and `max`." (both models) | [TERRA], [LUNA] |
| output cap | `"max_completion_tokens": 1200` | "An upper bound for the number of tokens that can be generated for a completion" (includes reasoning tokens) | [CC] |
| stream usage | `"stream": true, "stream_options": {"include_usage": true}` | "an additional chunk will be streamed before the `data: [DONE]` message." | [CC] |
| store | `"store": false` | "Whether to store this chat completion for later retrieval". Omitted: the project's logging setting applies | [CC], [SDK] |
| schema | `"response_format": {"type": "json_schema", "json_schema": {"name": "cited_answer", "strict": true, "schema": {...}}}` | name: "Must be a-z, A-Z, 0-9, or contain underscores and dashes, with a maximum length of 64." | [CC]; [SDK] `shared_params/response_format_json_schema.py` |

A 1.8k-token policy qualifies (above 1,024). It is a count of real tokens, so the script's policy text must be long enough in tokens, not characters. Each model has to write its own entry (ASSUMPTION: cache is per model).

Strict schema rules [SO] (second page half, offset 100000):
- "all fields or function parameters must be specified as `required`."
- "we require developers to set `additionalProperties: false`" (every object).
- "Use an object at the root of your schema."
- Limits: "5,000 object properties", "up to 10 levels of nesting", strings "can total up to 120,000 Unicode code points", "1,000 values per schema" for enums. The answer schema is far below all of them.
- Order: "Structured Outputs emits keys in the order they appear in the schema the model receives." So `sufficient` first works.
- `minimum` / `maximum` ARE supported for base models ("The number must be greater than or equal to `minimum`"). Only fine-tuned models lack them. So `"score": {"type": "integer", "minimum": 0, "maximum": 100}` is allowed. `integer` as the type is ASSUMPTION (usual JSON Schema type; not quoted). Still validate the range in the script.
- Unsupported: "`allOf`, `not`, `dependentRequired`, `dependentSchemas`, `if`, `then`, `else`".
- First request with a new schema has extra latency: "the first request you make with any schema will have additional latency". Send one unmeasured warm-up call per schema and model (charge it to the budget).

Embeddings (`POST /v1/embeddings`): `{"model": "text-embedding-3-small", "input": "<query>", "dimensions": 1024}`. `dimensions`: "Only supported in `text-embedding-3` and later models." Limits: "8,192 tokens" per input, "300,000 tokens per request", 1 to 2,048 inputs. `encoding_format` defaults to float. [EMB]

### 2. Response fields

Stream chunks [SDK] `chat/chat_completion_chunk.py`, `chat/chat_completion_stream_options_param.py`:
- `choices[0].delta.content`, `choices[0].delta.refusal` (`Optional[str]`, "The refusal message generated by the model."). Collect refusal; a refusal is not schema-valid output.
- `choices[0].finish_reason`: `"stop" | "length" | "tool_calls" | "content_filter" | "function_call" | null`.
- Last chunk: `"choices": []` with `usage`; other chunks have `usage: null`. Test `if chunk["choices"]` and `if chunk.get("usage")`.
- "An interrupted stream may cut off that final usage chunk". Handle missing usage.
- Chunks may carry an `obfuscation` string; ignore it.

Usage [SDK] `completion_usage.py` (only the three totals are required):
```
usage.prompt_tokens, usage.completion_tokens, usage.total_tokens
usage.prompt_tokens_details.cached_tokens        optional  "Cached tokens present in the prompt."
usage.prompt_tokens_details.cache_write_tokens   optional  "The unadjusted number of prompt tokens written to cache."
usage.completion_tokens_details.reasoning_tokens optional  "Tokens generated by the model for reasoning."
```
(also audio/text/image/prediction counters, not needed.)

Does `prompt_tokens` include both? Cached and write are parts of the prompt total. Evidence is indirect for Chat Completions: [PC] computes `ordinaryInputTokens = input_tokens - cached_tokens - cache_write_tokens` (Responses API names), and "`cached_tokens` counts billed reads and excludes tokens charged as writes". Treat as ASSUMPTION for the Chat field names. A forum report showed cached + write > prompt_tokens; OpenAI staff said "This turned out to be a bug" (2026-07-10, https://community.openai.com/t/question-about-gpt-5-6-api-cache-read-write-token-billing/1386256). So clamp the uncached count at 0.

Embeddings: `data[0].embedding` (float list), `usage.prompt_tokens`, `usage.total_tokens`. [EMB]

Rate-limit headers [RL]:

| Header | Meaning | Example |
|---|---|---|
| `x-ratelimit-limit-requests` | "maximum number of requests that are permitted before exhausting the rate limit" | 60 |
| `x-ratelimit-limit-tokens` | same, tokens | 150000 |
| `x-ratelimit-remaining-requests` / `-tokens` | remaining | 59 / 149984 |
| `x-ratelimit-reset-requests` / `-tokens` | "time until the rate limit ... resets" | `1s` / `6m0s` |
| `x-ratelimit-limit-project-tokens`, `-remaining-project-tokens`, `-reset-project-tokens` | project-scoped tokens | 60000 / 57000 / `3s` |
| `retry-after` | "a delay in seconds or an HTTP date"; "may be present on `429` responses" | |

`limit-requests` = RPM and `limit-tokens` = TPM is ASSUMPTION: the page does not say "per minute". Cross-check the values with the model-page tier table in the note (which also identifies the tier). The reset format is a duration string (parse `h`, `m`, `s`, `ms`; `ms` is ASSUMPTION). 429 can also be `slow_down` even inside RPM/TPM. "Each unsuccessful request can count toward your per-minute limit."

### 3. Prices, USD per 1M tokens (Standard, short context) [PR], [TERRA], [LUNA], [EMB-M]

| Model | Input | Cached input | Cache write (30m) | Output |
|---|---|---|---|---|
| gpt-6.1-terra | 1.00 | 0.05 | 1.25 | 5.00 |
| gpt-6-luna | 0.10 | 0.01 | 0.125 | 0.50 |
| text-embedding-3-small | 0.02 | none | none | none |

"cache writes cost 1.25x the standard, uncached input-token rate"; "not an additive fee: input tokens use the uncached-input, cached-input, or cache-write rate." [PC]
Long rates apply only above 272,000 input tokens. Regional processing adds 10% (not used).

Formula (chat), per call, divide by 1e6:
```
c = cached_tokens, w = cache_write_tokens, u = max(0, prompt_tokens - c - w)
cost = u*input + c*cached + w*write + completion_tokens*output
```
Upper bound:
- `cache_write_tokens` missing: `w = prompt_tokens - c`, `u = 0` (everything not read is priced at write rate).
- `cached_tokens` missing: `c = 0` (then apply the line above if w is missing too).
- `usage` missing (timeout, cut stream, error): `estimated_input_tokens*write + max_completion_tokens*output`. That OpenAI bills a client-abandoned call is ASSUMPTION; charge it.
- embeddings: `prompt_tokens*0.02`.
`reasoning_tokens` are inside `completion_tokens` (ASSUMPTION); do not add them.

### 4. Expected spend (ESTIMATE; arithmetic on the prices above)

Token assumptions:
- Answer call: 1.8k static + 4.3k fresh = 6.1k input, 800 output (cap 1200). Source arch `deep-dive/12-1` 12.9 (includes history the spike does not send, so high).
- Rerank 15 candidates: 9k input, 150 output (12.9). 30 candidates: 18k / 300 (scaled linearly, ASSUMPTION).
- Query embed: 40 tokens (12.9). Stability: 20 repeats at each size. Embed calls: 20 (up to 1,000 changes nothing: under $0.001).

s_l1.py, n=20 per model, one cache write then 19 reads:

| Model | Expected | Upper (no cache, all at write rate, 1200 output) |
|---|---|---|
| terra | 0.170 | 0.273 |
| luna | 0.017 | 0.027 |
| total | **0.19** | **0.30** (budget 1: fits) |

s_e1.py:

| Item | Expected | Input at write rate (usage field missing) |
|---|---|---|
| 1,000 x 15 cand | 0.975 | 1.20 |
| 1,000 x 30 cand | 1.95 | 2.40 |
| stability 20 + 20 | 0.059 | 0.072 |
| embeddings | <0.001 | <0.001 |
| total | **2.98** (budget 4: fits) | **3.67** (fits, 8% margin) |

`--hedge-ms 700`: each hedged call is billed twice; if most calls pass 700 ms, up to about 5.96 USD (7.3 at write rate) and the 4 USD abort fires mid-run. Pass `--budget-usd 8` for a hedge run, or accept the abort. This is the user's money, so keep the default and record it in the note.

### 5. Rate tiers (model pages) against the L1 need

| Tier (buy) | monthly cap | terra RPM / TPM | luna RPM / TPM | embed-3-small RPM / TPM |
|---|---|---|---|---|
| Build ($5) | $500 | 5,000 / 1,000,000 | 5,000 / 2,000,000 | 5,000 / 1,000,000 |
| Launch ($100) | $5,000 | 10,000 / 4,000,000 | 10,000 / 10,000,000 | 10,000 / 5,000,000 |
| Grow ($500) | $200,000 | 15,000 / 40,000,000 | 30,000 / 180,000,000 | 10,000 / 10,000,000 |

Free tier: not supported for terra and luna.
L1 need 0.41M (terra) and 0.55M (luna) TPM is under even Build's 1M / 2M. What makes Build too small in the arch is the $500 cap against $1.9k spend, not TPM.
Real account tier: UNVERIFIED until a live run reads the headers. "Cached input tokens still count toward tokens-per-minute limits." [PC]

Pacing 30-candidate rerank (18.3k tokens/call), at 80% of TPM (the 80% is ASSUMPTION):

| Tier | 30 cand: calls/min, interval | 15 cand (9.15k) |
|---|---|---|
| Build (2M) | 87/min, 0.69 s | 175/min, 0.34 s |
| Launch (10M) | 437/min, 0.14 s | 874/min, 0.07 s |

At Build, 1,000 calls of 30 candidates take at least 11.5 min. A hedge can double the tokens, so double the interval. How OpenAI counts `max_completion_tokens` against TPM is not in the rate-limit guide; help/cookbook text says the cap feeds the estimate (UNVERIFIED; https://help.openai.com/en/articles/6891753-what-are-the-best-practices-for-managing-my-rate-limits-in-the-api, seen as a search summary only). So set a tight rerank cap (ASSUMPTION: `max_completion_tokens` 1000; 30 `{id,score}` items are about 400 tokens) and pace on `input + cap` = about 19k (about 84/min at Build). Ramp rule ("no more than 50% every 15 minutes") starts at 1M input TPM: staying under 1M (55 calls/min at 30 cand, 1.1 s) avoids it. Read `x-ratelimit-remaining-tokens` and sleep for `reset-tokens` when low.

### 6. Differences between arch/ticket and current docs

- Prices in arch 12.3: match [PR]. Cache-write rate 1.25x matches.
- Arch 12.4 ASSUMPTION "name, required / additionalProperties form": confirmed by docs (name rule, all fields required, `additionalProperties: false`). Acceptance by OpenAI live and pass-through by Kong stay unproven.
- Arch 12.15 "Build tier ... is too small for L1": true for the $500 cap, not for TPM.
- Arch 12.15 tier TPM values: match the model pages.
- Arch 12.14 `KONG_LLM_RATE_LIMIT_PER_MINUTE=6000` (ESTIMATE) vs ticket rule max(600, highest live RPM): Build gives 5,000, Launch 10,000, Grow luna 30,000.
- Ticket S-E1 does not set `max_completion_tokens` for rerank: set it (cost bound and TPM estimate).
- Ticket `--budget-usd` 4: does not cover the hedge rerun (section 4).
- Arch usage path `prompt_tokens_details.cache_write_tokens`: exists in SDK types; [PC] only shows the Responses names (`input_tokens_details`).
- Vendor docs disagree on ttl: SDK request-level `ttl` allows only `30m`, [PC] also describes `12h`. Send no ttl.

## Evidence
Source URL and quote are on each row above (all read 2026-12-30). Repo/arch lines:
- `context/finadvisor/arch/deep-dive/12-ai-system.md` 12.3, 12.4, 12.14; `12-1-token-limits-and-cost.md` 12.9, 12.15.
- `context/finadvisor/arch/decision-logs.md` ADR-056, ADR-057, ADR-060.
- Ticket `E2-T2-spikes-s-l1-s-e1.md`, S-L1, S-E1, `--budget-usd`.
- `backend/poetry.lock` not relevant: the ticket forbids the `openai` SDK; the SDK files are cited only as the API's type spec.

## For the plan
- Parse every usage sub-field with `.get`, default per section 3; never assume `prompt_tokens_details` exists.
- TTFT = first chunk with non-empty `delta.content`, not the role-only chunk.
- Warm-up call per (model, schema) before measuring; charge it to the budget.
- Count the first answer call (cache write) apart when reporting cached prefix: expect `cache_write_tokens` > 0 on call 1 and `cached_tokens` > 0 after (ASSUMPTION; live only).
- Rerank wrapper (ticket leaves name open): e.g. `name: "rerank_scores"`, `{"scores": [{"id": str, "score": int 0-100}]}` (ASSUMPTION).
- Check the estimated spend before each call (spent + upper bound of the next call > budget: abort).
- Stub usage should use exactly the field names in section 2.

## Decisions
- Quote SDK generated types where the reference page gave no field-level text.
- Recommend not changing the 4 USD default; flag the hedge run instead.

## Unverified
- All live behaviour: acceptance by OpenAI and Kong of every field, latency, tier, cache hits.
- `prompt_tokens` includes cached and write tokens (indirect evidence on Chat Completions).
- Header limits are per minute; `ms` in reset strings; TPM counting of the output cap; billing of abandoned calls; cache per model.
- 30-candidate token count (scaled); real token size depends on the passages file.
