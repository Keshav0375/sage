# E2-T7 ledger design and OpenAI price facts

## Answer
- `llm_gateway` (the Kong transport) appends one `llm_ledger` row per provider response with `usage`, chat, embeddings and rerank included. An interrupted 2xx stream gets an `estimated` upper-bound row. A ledger failure never fails the call. E2-T13 settles by summing the rows of a `turn_id`.
- The ticket prices match arch 12.3, ADR-055 and OpenAI's current pricing page. Both worked costs are right: 0.00839 and 0.01055 USD.
- No disagreement blocks the ticket. The differences are in the table below.
- Two facts are not stated by OpenAI for Chat Completions: that `prompt_tokens` includes cache writes, and that `completion_tokens` includes reasoning tokens.

Arch paths below are under `context/finadvisor/arch/`.

## Evidence

### Binding design text

**Who writes, when**
- "Ledger: Postgres table `llm_ledger` in the env, the spend truth, written by `llm_gateway` from the `usage` object of each model response, embed and rerank calls included because their clients send through its transport (OpenAI tokens and cost from the price table). The plugin holds per-route prices too, so the price table exists twice; the ledger wins. No DynamoDB." (deep-dive/09-observability.md#95-spend-control)
- "both send through the `llm_gateway` transport, so `llm_gateway` writes their spend to `llm_ledger` (D34)" (deep-dive/12-ai-system.md#121-components-and-interfaces)
- "`usage` (tokens in, cached in, out; ASSUMPTION, feeds `llm_ledger`)" and "ASSUMPTION: `usage` is a separate event so the ledger append needs no text." (same anchor)
- Stage 13, "25 / 80 after `done`": "persist message and citations, outbox rows (usage, audit, sampled eval), cache write, ledger append, budget settle" (deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9)
- "No DB connection or transaction is held during a model stream; use short transactions only." (same anchor, Turn rules D46)

**Columns**
- "`llm_ledger` | `(id)` | spend ledger: `tenant_id`, `turn_id`, `month` (copied from the reservation), `estimated`, `ts`, `provider`, `model`, `tokens_in`, `tokens_out`, `cost_usd`, `request_id`; the export carries the four new columns" (deep-dive/05-data-model-and-storage.md#53-tables)
- "Types: money is `numeric(12,6)`; `month` is a `date`, the first day of the UTC month." (same anchor)
- "The gateway reads `usage.prompt_tokens_details.cache_write_tokens` and returns it with the remaining tokens; the ledger prices cache writes. E2-T1 must prove that Kong passes these fields." (deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-d37-adr-044-adr-057)
- Current table: `id, ts DEFAULT now(), provider, model, tokens_in, tokens_out, cost_usd numeric, request_id` (`/Users/keshav/Projects/FinAdvisor/backend/migrations/versions/0002_v3_schema.py:250-258`, main checkout).

**Interrupted call, dead turn, cost 0**
- "If a ledger append failed or `usage` is missing, add an `estimated` ledger row for the missing part, up to the amount. Estimate only when the provider may have billed. A call that did not reach the provider (connect error, 502/503/504 from the internal ALB before any byte, Kong 401, 404 or 429), or that the provider refused with 429, costs 0 and adds no row. Every ledger row of a turn has the `month` of its reservation, also when it is written after midnight. If the gateway already wrote its own upper bound for an interrupted stream (E2-T7), that row counts, also when it is above the amount: real or bounded spend always wins over the reservation." (deep-dive/09-observability.md#95-spend-control, Settle step 2)
- "**Dead turn** (process died, or settle failed): the settle steps, but always add an `estimated` ledger row for amount minus ledger sum when that is above 0. Money is over-counted, never lost." (same anchor)

**Ledger failure**
- "| Ledger write fails after a provider call | log with request id; settle adds an `estimated` ledger row (9.5) |" (deep-dive/09-observability.md#99-failure-modes)
- "| Clock or month boundary | ledger month key from UTC date; a turn belongs to the month of its reservation (9.5); unit counter resets per month |" (same anchor)

**How E2-T13 reads the ledger**
- "`used_usd = used_usd + actual - amount`, where actual = SUM of the ledger rows of this `turn_id`." (deep-dive/09-observability.md#95-spend-control, Settle step 3)
- "`used_usd` = SUM(ledger rows of that `month` whose `turn_id` has no open reservation) + SUM(open reservations of that month)" (same anchor, Month and import)
- "Each row carries `tenant_id`, `turn_id`, `month` and `estimated`." and "It also writes one `estimated` row for each open reservation, for amount minus the ledger rows of that turn" (same anchor, Export)
- "Before a reserve, the same code settles this tenant's reservations older than 5 min by the dead-turn rule" (same anchor, Clean up first)
- "`:r` = the larger of $0.015 and the worst case computed for this request. A normal turn at worst: 6.1k x $1.25/M + 1.2k x $5/M + luna $0.0011 = $0.0147 (ESTIMATE)." (same anchor, Reserve)
- "The history summary (after the turn) and the sampled online judge each make their own reservation on the same tenant, with their own uuid as `turn_id`" (same anchor)

**Retry counts** (deep-dive/12-ai-system.md#124)
- "Before the first token: 429 honours retry-after if <= 1.5 s; 5xx gets one retry at 300 ms, then degrade to luna. SDK retries are 0 and Kong retries are 0 on `/llm/*`; the gateway makes one retry, on `/llm/answer` and `/llm/degrade` only. The embedding client keeps its 3 calls; for a question all of them fit in the 350 ms limit. Rerank: no retry. Failed calls count against the OpenAI limits."
- "**Failure after the first token**: no retry inside a stream. Emit SSE `error UPSTREAM_INTERRUPTED`, persist the partial with `status=interrupted`, skip the cache write"

**Roles**
- `fa_app`: "`llm_ledger` INSERT plus SELECT". `fa_worker`: "`llm_ledger` SELECT, INSERT". `fa_eval`: "writes to `llm_ledger` (INSERT, SELECT)" (deep-dive/05-data-model-and-storage.md#54-roles-d13)
- "`llm_ledger` keeps today's policy (a runtime role with the grant reads and inserts all rows; it holds ids and costs, no text), so the export as `fa_app` is complete. The policies of migration 0003 name roles, so `fa_worker` and `fa_eval` each need a new `llm_ledger` policy as well as the grant." (same anchor)
- Today only `fa_app` can insert: `backend/migrations/versions/0003_roles_rls.py:81` (grant), `:240` (insert policy `fa_app`); `fa_eval` has SELECT only (`:82-83`, `:239`).

**Must not be logged**
- "Logs: JSON to stdout, redacted before writing: `ts`, `level`, `trace_id`, `request_id`, `tenant_id`, `user_hash`, `event`, `error_code`, `env_id`." and "No request bodies, queries, prompts or exception text for clients." (deep-dive/09-observability.md#92-metrics-and-logs)
- "no bodies, queries, prompts, exception text; SQL parameter capture off" (deep-dive/08-security-and-privacy.md:127)
- "Logs contain no prompt, question or answer text (grep test on the smoke run)." (deep-dive/09-observability.md#910-done-checks)

**Budget decision**: "Reserve before the first paid call and settle after the turn, with one row per open turn, all under one row lock in Postgres. A dead turn is over-counted, never lost." (decision-logs.md#adr-062-budget-per-tenant-with-reservations)

### Prices and worked costs
- deep-dive/12-ai-system.md#123-model-routing-d2-d31-adr-043-adr-055, "$ per 1M in / cached / out": terra "1.00 / 0.05 / 5.00", luna "0.10 / 0.01 / 0.50", sol "2.00 / 0.10 / 10.00", embeddings "0.02".
- decision-logs.md#adr-055-models-openai-with-ollama-for-local-use has the same numbers. Its "Ollama" parts are removed by the 2026-12-25 amendment, and "The $25/month hard stop stays" is superseded by ADR-062.
- deep-dive/12-1-token-limits-and-cost.md#129-cost-and-latency-per-request-estimate-d31-d36: "cached system | 1.8k x 0.05/M | 0.0001", "fresh input (history, 6 passages, question) | 4.3k x 1/M | 0.0043", "output | 800 (450 text + 350 quotes and JSON, ASSUMPTION) x 5/M | 0.0040", "rerank (15 candidates) | 9k x 0.10/M + 150 x 0.50/M | 0.000975", "**Answered request** | sum | **$0.0093658**".

**Cost A** (6,100 in, 1,800 cached, 800 out, terra)
1. Ordinary input = 6100 - 1800 - 0 = 4300. 4300 x 1.00 / 1e6 = 0.0043
2. Cached: 1800 x 0.05 / 1e6 = 0.00009
3. Output: 800 x 5.00 / 1e6 = 0.004
4. Total = **0.00839**. Matches the ticket.

**Cost B** (same, the 1,800 written to cache)
1. Ordinary input 4300 -> 0.0043
2. Cache write: 1800 x 1.25 / 1e6 = 0.00225
3. Output 0.004
4. Total = **0.01055**. Matches the ticket.

Cross-check with 12.9: 0.00839 (terra) + 0.000975 (rerank) + 0.0000008 (embed) = 0.0093658. Same.

### OpenAI facts (all read 2026-12-30; platform.openai.com redirects (301) to developers.openai.com)

| Fact | Status | Source and quote | If false, the code |
|---|---|---|---|
| `prompt_tokens` includes cached tokens | UNVERIFIED as a sentence (strongly worded) | https://developers.openai.com/api/reference/resources/chat : `prompt_tokens` "Number of tokens in the prompt."; `cached_tokens` "Cached tokens present in the prompt." | subtracts cached from a total that lacks them: ordinary input is undercounted |
| `prompt_tokens` includes cache-write tokens | UNVERIFIED for Chat Completions | same page: "The unadjusted number of prompt tokens written to cache." For the Responses API only, https://developers.openai.com/api/docs/guides/prompt-caching gives "ordinary_input_tokens = input_tokens - cached_tokens - cache_write_tokens" | same undercount. Clamp ordinary input at >= 0 and check the sum in the live run E9-T1 |
| Field name and place | Confirmed | chat reference: "prompt_tokens_details: optional object { audio_tokens, cache_write_tokens, cached_tokens, 2 more }"; "cache_write_tokens: optional integer (default: 0)" | missing = 0 (ticket) |
| `max_completion_tokens` includes reasoning | Confirmed | chat reference: "including visible output tokens and reasoning tokens." | - |
| `completion_tokens` includes reasoning | UNVERIFIED for Chat Completions | Responses API only: https://developers.openai.com/api/docs/guides/reasoning shows `output_tokens` 1186 with `reasoning_tokens` 1024 inside it, and says they are billed as output tokens | undercounts reasoning on effort `low` (offline sol). Request path uses `none`. Do not add `reasoning_tokens` on top (it would double count if included) |
| Usage chunk can be missing on an interrupted stream | Confirmed | chat reference, `stream_options.include_usage`: "If the stream is interrupted, you may not receive the final usage chunk which contains the total token usage for the request." On that chunk "the `choices` field will always be an empty array." | - |
| `/v1/embeddings` usage | Confirmed | https://developers.openai.com/api/reference/resources/embeddings/methods/create : "usage: object { prompt_tokens, total_tokens }" | - |
| List prices | Confirmed | https://developers.openai.com/api/docs/pricing , standard, short context, in / cached / cache write 30m (12h) / out: terra 1.00 / 0.05 / 1.25 (2.50) / 5.00; luna 0.10 / 0.01 / 0.125 (0.25) / 0.50; sol 2.00 / 0.10 / 2.50 (5.00) / 10.00; text-embedding-3-small input 0.02 | - |
| Cache write = 1.25x input | Confirmed | caching guide: "cache writes cost 1.25x the standard, uncached input-token rate for the default 30-minute lifetime." (GPT-5.6 and later) | - |

Also on the pricing page: long-context rates (2x in, 1.5x out) apply above 272,000 input tokens (not reachable here). "Regional processing (data residency) adds 10%"; whether it applies to these models is UNVERIFIED, and the arch does not use it.

Search results showed third-party issues and PRs that say cache counts are subsets of `prompt_tokens`. They are not used as proof.

## For the plan

### Ticket and arch compared

| Item | Ticket | Arch | Result, which wins and why |
|---|---|---|---|
| Prices in / cached / out | 4 rows | 12.3, ADR-055, 12.9 | same |
| Cache write 1.25x column | present | no column in 12.3; 12.4 "the ledger prices cache writes" | same intent; ticket gives the number, pricing page confirms it |
| Embedding cached / write / out | 0.02 / 0.02 / 0 | "0.02" | same in effect |
| Unpriced model billed as sol | yes, ASSUMPTION | silent | ticket adds |
| Columns | adds `tenant_id`, `turn_id`, `month`, `estimated` | 5.3 lists the same | same |
| `tenant_id` null | nullable | 5.3 "All tenant tables: first key column `tenant_id uuid NOT NULL`" | differs on paper only; `llm_ledger` is keyed by `(id)` with a global policy (5.4), so ticket holds |
| `id` | `uuid4` | 5.3 "Ids are UUIDv7 or ULID with the `cell_id` prefix where cell-ready" | differs; ticket wins (ledger is not cell-routed, and Python 3.12 has no `uuid7`) |
| `cost_usd` type | column unchanged (`numeric`, no scale) | "money is `numeric(12,6)`" | differs; keep unscaled, so per-token fractions (1.25e-7) are not rounded per row. Do not quantize in `cost_usd` |
| `month` | arg, else contextvar `budget_month`, else UTC month of `ts` | "copied from the reservation"; 9.9 "from UTC date" | same, with a fallback for calls outside a turn |
| Roles that insert | only `fa_app` in this ticket | 5.4 also `fa_worker`, `fa_eval` | same end state; E2-T13 adds those grants and policies. No worker or eval call can record until then |
| Where appended | in `KongTransport`, per response | 9.5/12.1 "`llm_gateway`"; 12.2 stage 13 lists "ledger append" after `done` | compatible; ticket wins (covers embed and rerank). The append must be awaited before settle runs |
| Interrupted stream | `estimated` row: bytes/3 up as cache write + `max_completion_tokens` | settle step 2 accepts "its own upper bound for an interrupted stream (E2-T7)" | same; the formula is the ticket's ASSUMPTION |
| Provider 4xx / 5xx | no row | only 429 and unreached calls are stated as cost 0; a provider 500 falls under "may have billed", which is not defined | open in arch; ticket wins (criterion 3). Settle does not estimate it unless E2-T13 records the turn |
| `post_json` timeout or no `usage` | no row in T7 | settle adds `estimated` for the missing part | same; T13 owns it |
| Ledger failure | catch, log request id, model, tokens; no retry queue | 9.9 "log with request id; settle adds an `estimated` ledger row" | same |
| Retries | one row per response with `usage` | 12.4 counts above | same; several rows may share `request_id` and `turn_id`, so no unique constraint |
| `GatewayRequest.turn_id` | gateway passes it | 12.1 frozen field list has no `turn_id` | E2-T6 ticket line 83: "`GatewayRequest` requires `turn_id`"; ticket wins |
| Langfuse plugin cost (not this ticket) | - | E2-T15 line 30: "Cost = (prompt - cached) x in + cached x cached-in + completion x out, per million." | the plugin prices cache writes at 1x, the ledger at 1.25x. "the ledger wins". Tell E2-T15 |

### What later tickets need from E2-T7
- **E2-T13** (`E2-T13-budget-guard-ledger-export.md`):
  - line 22: "Earlier tickets give: `llm_ledger.tenant_id`, `turn_id`, `month`, `estimated` and `Ledger.append` (E2-T7)"
  - line 39: "On success bind `tenant_id`, `turn_id` and `budget_month` in structlog contextvars, so the ledger rows of the turn (embed and rerank too) carry them (E2-T7)."
  - line 42: "(`Ledger` and `KongTransport` keep these `turn_id`s in memory; add this.)" and "An upper-bound row of E2-T7 counts, also when it is above the amount." The "add this" is E2-T13's work, not E2-T7's.
  - line 44: "An `estimated` row has `provider='openai'`, `model='estimated'`, zero tokens (ASSUMPTION) and the reservation's `tenant_id`, `turn_id` and `month`." `append` as specified can write it.
  - line 50: export keys "`id, ts, tenant_id, turn_id, month, estimated, provider, model, tokens_in, tokens_out, cost_usd, request_id`"
- **E2-T8** (line 20): "send through `KongTransport.post_json("embeddings", body, timeout_s)` (`backend/src/llm_gateway/transport.py`, E2-T6; E2-T7 records spend there from the response `usage`)." Line 25: it retries itself and relies on `post_json` raising `httpx.HTTPStatusError` or `httpx.TransportError`, so the ledger code must not change those.
- **E2-T9** (line 25): "`KongTransport(settings, http, ledger)` as E2-T7 made it." Line 26: "The transport records spend (E2-T7). A call cancelled at the timeout writes no row here; `settle` adds the `estimated` row". So `CancelledError` in `post_json` must propagate, with no row.
- **E2-T15** (line 44): "`KongTransport.stream` and `post_json` take optional keywords `tenant_id` and `prompt_version` beside E2-T7's `request_id`; `gateway.py` passes them from `GatewayRequest`; otherwise `request_id` and `tenant_id` come from the structlog context." Line 39: the prices "duplicate the ledger price table; the ledger wins."

### Traps
- The interrupted row must also be written on client close and on task cancel (`aclose`, `CancelledError` at `TURN_DEADLINE_S`): append in `finally`, shield it, and re-raise.
- Exactly one row per response: a stream that delivered `usage` and then broke must not add an estimate.
- Log `type(exc).__name__`, never `str(exc)` or the request body.
- bytes/3 is not a proven upper bound (digit- or punctuation-heavy text can exceed one token per 3 bytes). Keep the ASSUMPTION mark.
- `model` comes from the request body, not the response (ticket).

## Decisions
- Ticket wins on `uuid4`, unscaled `cost_usd`, provider 5xx writing no row, and `turn_id` in `GatewayRequest` (reasons in the table). For `decision.md`.

## Unverified
- `prompt_tokens` includes cached and cache-write tokens (Chat Completions). Check in the E9-T1 live run.
- `completion_tokens` includes reasoning tokens (Chat Completions).
- The meaning of "unadjusted" in the `cache_write_tokens` description.
- Whether Kong passes these usage fields through: not part of this question (E2-T1 spike).
- The last 28k characters of the chat reference page were not read.
- The `llm_gateway` code was not read (another part owns it).
