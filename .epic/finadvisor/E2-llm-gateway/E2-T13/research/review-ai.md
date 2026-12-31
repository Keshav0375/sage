verdict: PASS
sha: 9f5e6bcd4a15480dc42640913bd8904839c6d080

Commit 9f5e6bc does not change the AI lens's round 1 verdict (PASS). In range, `usage` is priced to the same digit as before, on both paths. No recorded real reply exists that breaks 0..prompt_tokens. The new branch only fires on impossible counts, and its estimate is the reserved worst case of the call.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/llm_gateway/transport.py:157-158 | `cache_write_tokens <= prompt_tokens` rests on the ASSUMPTION that writes are part of the input. The SDK text calls the field "the unadjusted number of prompt tokens written to cache" (E2-T2 research/openai-fields.md:67). | If a live model reports writes above the prompt, each such call is charged its byte bound with `estimated=true`. It over-counts, never under. UNVERIFIED until a live run. | None now. E9-T1: count `estimated` rows on normal replies. |
| note | backend/src/llm_gateway/transport.py:289 | A reply with a present but out-of-range `usage` is logged as `ledger_usage_missing`, without the counts. | An operator cannot tell a faulty provider count from a cut stream. | E8, if wanted: log a reason. |

## Same replies at both commits

The old `transport.py` was copied to the scratchpad (`r2/old_transport.py`); `meter.py`, `openai_adapter.py` and `prices.py` did not change. Real `KongTransport`, `httpx.MockTransport`, `FakeLedger`. Usage is prompt/cached/written/completion; "-" is absent. Cost in USD, then `estimated`. Answer rows: terra; degrade and rerank: luna; hand-made rows use a request body of about 3 KB.

| reply | path | usage (p/c/w/out) | 1bb3072 cost, est | 9f5e6bc cost, est | same |
|---|---|---|---|---|---|
| no details | stream | 100/-/-/20 | 0.00020000 False | 0.00020000 False | yes |
| no details | post_json | 100/-/-/20 | 0.00020000 False | 0.00020000 False | yes |
| cached only | stream | 100/64/-/20 | 0.00013920 False | 0.00013920 False | yes |
| cached only | post_json | 100/64/-/20 | 0.00013920 False | 0.00013920 False | yes |
| written only | stream | 100/-/32/20 | 0.00020800 False | 0.00020800 False | yes |
| written only | post_json | 100/-/32/20 | 0.00020800 False | 0.00020800 False | yes |
| both | stream | 100/64/32/20 | 0.00014720 False | 0.00014720 False | yes |
| both | post_json | 100/64/32/20 | 0.00014720 False | 0.00014720 False | yes |
| both, sum>prompt | stream | 100/80/50/20 | 0.00026650 False | 0.00026650 False | yes |
| both, sum>prompt | post_json | 100/80/50/20 | 0.00026650 False | 0.00026650 False | yes |
| forum reply (real, sum 8525>4583) | stream | 4583/3945/4580/15 | 0.01058025 False | 0.01058025 False | yes |
| forum reply (real, sum 8525>4583) | post_json | 4583/3945/4580/15 | 0.01058025 False | 0.01058025 False | yes |
| cached == prompt | stream | 100/100/-/20 | 0.00010500 False | 0.00010500 False | yes |
| cached == prompt | post_json | 100/100/-/20 | 0.00010500 False | 0.00010500 False | yes |
| written == prompt | stream | 100/-/100/20 | 0.00022500 False | 0.00022500 False | yes |
| written == prompt | post_json | 100/-/100/20 | 0.00022500 False | 0.00022500 False | yes |
| both == prompt | stream | 100/100/100/20 | 0.00033000 False | 0.00033000 False | yes |
| both == prompt | post_json | 100/100/100/20 | 0.00033000 False | 0.00033000 False | yes |
| cached = prompt+1 | stream | 100/101/-/20 | 0.00020505 False | 0.00987000 True | NO |
| cached = prompt+1 | post_json | 100/101/-/20 | 0.00020505 False | 0.00987000 True | NO |
| written = prompt+1 | stream | 100/-/101/20 | 0.00032625 False | 0.00987000 True | NO |
| written = prompt+1 | post_json | 100/-/101/20 | 0.00032625 False | 0.00987000 True | NO |
| cached = -1 | stream | 100/-1/-/20 | 0.00020000 False | 0.00987000 True | NO |
| cached = -1 | post_json | 100/-1/-/20 | 0.00020000 False | 0.00987000 True | NO |
| cached = 1e15 | stream | 100/1000000000000000/-/20 | 50000000.00020000 False | 0.00987000 True | NO |
| cached = 1e15 | post_json | 100/1000000000000000/-/20 | 50000000.00020000 False | 0.00987000 True | NO |
| embeddings | post_json | 6/-/-/- | 0.00000012 False | 0.00000012 False | yes |
| S-K1 stub stream | stream | 7351/0/5813/2467 | 0.02113925 False | 0.02113925 False | yes |
| S-K1 stub stream | post_json | 7351/0/5813/2467 | 0.02113925 False | 0.02113925 False | yes |
| S-K1 stub json | stream | 7351/0/6199/2467 | 0.02123575 False | 0.02123575 False | yes |
| S-K1 stub json | post_json | 7351/0/6199/2467 | 0.02123575 False | 0.02123575 False | yes |
| kong stub, cached 1000 | stream | 7351/1000/5813/2467 | 0.02018925 False | 0.02018925 False | yes |
| kong stub, cached 1000 | post_json | 7351/1000/5813/2467 | 0.02018925 False | 0.02018925 False | yes |
| cassette openai_answer_429_then_200 | stream | 6100/1800/0/800 | 0.00839000 False | 0.00839000 False | yes |
| cassette openai_answer_429_then_200 | post_json | 6100/1800/0/800 | 0.00839000 False | 0.00839000 False | yes |
| cassette openai_answer_cited | stream | 6100/1800/0/800 | 0.00839000 False | 0.00839000 False | yes |
| cassette openai_answer_cited | post_json | 6100/1800/0/800 | 0.00839000 False | 0.00839000 False | yes |
| cassette openai_answer_insufficient | stream | 100/64/32/20 | 0.00014720 False | 0.00014720 False | yes |
| cassette openai_answer_insufficient | post_json | 100/64/32/20 | 0.00014720 False | 0.00014720 False | yes |
| cassette openai_answer_truncated | stream | 100/64/32/20 | 0.00014720 False | 0.00014720 False | yes |
| cassette openai_answer_truncated | post_json | 100/64/32/20 | 0.00014720 False | 0.00014720 False | yes |
| cassette openai_degrade_cited | stream | 6100/1800/0/800 | 0.000848000 False | 0.000848000 False | yes |
| cassette openai_degrade_cited | post_json | 6100/1800/0/800 | 0.000848000 False | 0.000848000 False | yes |
| cassette openai_embeddings | post_json | 6/-/-/- | 0.00000012 False | 0.00000012 False | yes |
| cassette openai_rerank | stream | 900/0/0/300 | 0.000240000 False | 0.000240000 False | yes |
| cassette openai_rerank | post_json | 900/0/0/300 | 0.000240000 False | 0.000240000 False | yes |

## Recorded real replies that break 0..prompt_tokens

None. None of the recorded values is from a real provider call: the 7 cassettes are hand-made, `docs/spikes/S-L1.md` says UNVERIFIED (stub) for every row, and `S-K1.md` values (7351/2467, writes 5813 and 6199) are the stub's.

One real reply is published: OpenAI community thread 1386256 (2026-07-10, GPT-5.6), prompt 4583, cached 3945, written 4580. The sum is 8525, but each part is within the prompt, so it is priced as before (table). Staff called it an accounting bug and said it was fixed. A rule on the sum would have estimated it; the per-part rule does not.

## Can the estimate be lower than the real cost?

No, under the byte bound the reservation already uses (at most one input token per body byte, output at most `max_completion_tokens`): the worst-case shortfall is 0.000000 USD. The estimate prices every byte at the cache-write rate, the dearest input rate, plus the full output cap. It equals `worst_case_usd(body)`: answer 0.00987000 in the table and from `meter.worst_case_usd`; the same function gives 0.000986625 (luna) and 0.00006094 (embeddings) for the other test bodies. So the reservation or top-up made before the call covers it, with the margins of round 1 (smallest 0.000001). Round 1 showed the measured body equals the sent body byte for byte.

It is lower only if the byte bound itself is false (the provider bills more input tokens than bytes; UNVERIFIED, E9-T1) and the same reply also has a bad detail. Then each token above the byte count is missed at up to 1.25 USD per 1M (terra). The reservation rests on the same assumption.

The other direction: an estimate is above the price the same reply got at 1bb3072 (0.00987 against 0.000205 in the small case), except for absurd detail counts, where the old row was 50,000,000 USD.

## Checked and fine

- Diff: `git diff 1bb3072 9f5e6bc` touches `_counts` and `test_transport_ledger.py` only.
- Absent, `null` or non-int details still count as 0 (`openai_adapter._count`, unchanged).
- Embeddings: no details, same row.
- The yielded `UsageEvent` still carries the raw counts; no code in `backend/src` prices from it (grep).
- Round 1 probes and notes are unaffected: the commit adds no send, no model text, no cache or prompt change.
- `pytest tests/llm_gateway -q`: 225 passed in 9.91s. `git status --porcelain` of the worktree: empty.

## Not checked

- Live OpenAI or Kong `usage`: no paid or live call.
- The 27 pipeline stub runs, the integration suite, ruff and mypy: not repeated (limits; other stages).

# Round 1 (1bb3072)

verdict: PASS
sha: 1bb30724670bffdda7a19878dfa3667e814a3d4f

No paid call without a reservation, no reservation smaller than its calls at the default config, and no outcome (outside the decided ALB 502/503/504) where the provider may have billed and settle returns the money. Refused paths show passages only. Five notes, none blocks.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/llm_gateway/gateway.py:93-95 | The retry has no turn-ended guard. The pipeline's other paid calls are behind `turn.emit`; this one relies on the task cancel reaching it. | Stub: a `top_up` that commits, swallows the deadline cancel and returns True after settle. A second `/llm/answer` is sent after settle; its 0.009821 row is in `llm_ledger`, not in `used_usd`. The swallow is hypothetical: with a real row lock held past the deadline, no second call was sent (probe2). | Before the sleep: `if asyncio.current_task().cancelling(): raise asyncio.CancelledError`. |
| note | backend/src/llm_gateway/transport.py:360 (for T12, E4) | History plus passages can pass Kong's 1 MiB. Passage length has no bound in code, and the history of 4 turns stays. | Body of 1,066,917 bytes (control-character history, redacted-size caps): the pipeline tops up about 1.34 USD, the transport answers 413 locally, settle returns it, the client gets `error UNAVAILABLE`, and again on each retry of that conversation. Needs hostile input or very large parents. No money lost. Computed, not driven. | Bound history and parent size (E4), or drop the oldest history when the body is over the limit. |
| note | backend/src/config.py:219 | `TURN_DEADLINE_S` has no upper bound; the dead-turn rule is a fixed 5 min (budget.py:78-81). | Above about 300 s another reserve closes a live turn as dead: full amount charged, later `top_up` False. Over-count; the default is 60. | `le=240` or derive the 5 min from the setting. |
| note | backend/src/config.py:230 | The base 0.015 pays 3 embeds only while the embed body is under 250,000 bytes. | With `REQUEST_MAX_BYTES` raised far above 16,384 and no passages (no rerank top-up), 3 embeds could pass 0.015. The model's 8,192-token input limit would refuse such a call first (arch 12, not tested). Not reachable at the default. | None now; say it where the knob is documented. |
| note | backend/src/chat_pipeline/pipeline.py:588-593 | A rerank skipped for budget sends `meta.retrieval_degraded=false` and no degraded reason of its own. With `SIMILARITY_FLOOR` set, the model can then answer from unranked passages under its own answer `top_up`. | Read from code; not driven (in my stubs the answer top-up was refused too). The answer is still reserved and verified. Researched and decided ("No contract change"), so not a defect of this diff. | E5/E8: count skipped reranks. |

## Call sites

`git grep`: the only `.send(` is transport.py:370. `_send` is reached by `stream` (only caller gateway.py:69, only used by pipeline `_answering`) and `post_json` (embeddings.py:177, rerank.py:145). `EmbedClient.embed_documents` also reaches it and has no caller in `src` (ingest, E4). No direct provider URL.

Worst case = bytes sent x cache-write price + `max_completion_tokens` x output price (terra 1.25/5.00, luna 0.125/0.50, embed 0.02 per 1M), computed by me in `size.py` and asserted equal to `worst_case_usd`. USD. Reserved and margin are cumulative over the turn. Passage sizes are ASSUMPTIONS (child about 2 KB; "long" 8 KB; no bound in code).

A. Plain question, 2 KB passages (embed 79 B, rerank 31,257 B, answer 14,871 B)

| call | who | reserved before | worst case | margin |
|---|---|---|---|---|
| embed 1..3 | `EmbedClient._request` | 0.015000 (reserve) | 0.000002 each | 0.014996 after 3 |
| rerank | `LunaRerankClient.rerank` | 0.015000 | 0.004408 | 0.010589 |
| answer | gateway `stream` | 0.039589 (+W) | 0.024589 | 0.010589 |
| answer retry | gateway retry | 0.064178 (+W) | 0.024589 | 0.010589 |

B. Question of 16,384 bytes (REQUEST_MAX_BYTES), 2 KB passages

| call | ascii: reserved / worst / margin | control chars: reserved / worst / margin |
|---|---|---|
| embed x3 | 0.015 / 0.000329 each / 0.014014 | 0.015 / 0.001968 each / 0.009098 |
| rerank | 0.015 / 0.006454 / 0.007560 | 0.024644 (excess top-up) / 0.018742 / 0.000001 |
| answer | 0.060052 / 0.045052 / 0.007561 | 0.172096 / 0.147452 / 0.000002 |
| retry | 0.105104 / 0.045052 / 0.007562 | 0.319548 / 0.147452 / 0.000002 |

C. Longest history the store returns (4 complete turns with a model, store.py `_HISTORY`; question 16,384 control chars, answer 65,536 two-byte chars each; answer body 932,627 B) and D. six long passages (8 KB; rerank 121,257 B, answer 50,871 B)

| call | C: reserved / worst / margin | D: reserved / worst / margin |
|---|---|---|
| embed x3 | 0.015 / 0.000002 each / 0.014996 | same |
| rerank | 0.015 / 0.004408 / 0.010589 | 0.015662 / 0.015658 / 0.000001 |
| answer | 1.186784 / 1.171784 / 0.010589 | 0.085251 / 0.069589 / 0.000001 |
| retry | 2.358568 / 1.171784 / 0.010589 | 0.154840 / 0.069589 / 0.000001 |

When the sum of the calls can pass the sum reserved: never at the default config under the byte bound. It can if the provider bills more tokens than the body has bytes (UNVERIFIED, E9-T1; margin is 0.000001 when the rerank is topped up), or in the two config cases in the findings.

## Measured body = sent body

`size.py`: `json.dumps(ensure_ascii=False, separators=(",",":"), allow_nan=False)` equals `httpx.Request(json=...).content` byte for byte (httpx 0.28.1) for embed (109 B), rerank (1,348 B) and answer (3,238 B) with é, €, an emoji, U+2028/9, U+0001/7/1F/7F, quote, backslash, newline, tab. Redaction can grow a question (16,380 to 39,780 B); every top-up measures the redacted text, so it is covered.

## Stub runs

Real pipeline, gateway, transport, `EmbedClient`, `LunaRerankClient`, `TenantBudget` and `Ledger` on Postgres 17 as `fa_app`; `httpx.MockTransport`; fake store, retriever and Valkey. Full output: `probe/review-ai/probe.out`, `probe2.out`. "bound" = 0.009821 (answer, 3,057 B). "base" = embed + rerank rows 0.000170. E/R/A = embed/rerank/answer requests.

| input | sent | client | ledger rows | missing_usd | used_usd |
|---|---|---|---|---|---|
| ok | E R A | delta, done stop | 3 real | 0 | 0.001670 |
| 429 retry-after, then ok | E R A A | done stop | 3 real | 0 | 0.001670 |
| 429 no retry-after | E R A | error UNAVAILABLE | base | 0 | 0.000170 |
| 500 proxied, then ok | E R A A | done stop | 3 real + estimated bound | bound | 0.011492 |
| 500 proxied twice | E R A A | error | base + estimated 2x bound | 0.019643 | 0.019813 |
| 500 with x-kong-response-latency | E R A A | error | base | 0 | 0.000170 |
| 502 awselb | E R A A | error | base | 0 | 0.000170 |
| connect error twice | E R A A | error | base | 0 | 0.000170 |
| ReadTimeout before headers twice | E R A A | error | base + estimated | 0.019643 | 0.019813 |
| 200, ReadTimeout before first token, ok | E R A A | done stop | bound row + real | 0 | 0.011492 |
| ReadTimeout after first token | E R A | delta, error UPSTREAM_INTERRUPTED | bound row | 0 | 0.009992 |
| cut stream | E R A | delta, error UPSTREAM_INTERRUPTED | bound row | 0 | 0.009992 |
| 200 without usage (all three) | E R A | done stop | 3 bound rows | 0 | 0.010473 |
| embed 500 x3 | E E E R A | done stop | R, A + estimated | 0.000005 | 0.001655 |
| embed ReadTimeout | E E R A (350 ms) | done stop | R, A + estimated | 0.000003 | 0.001654 |
| embed hang past 350 ms | E R A | done stop | R, A + estimated | 0.000002 | 0.001652 |
| cache hit, lookup first | none | delta, done stop | none | 0 | unchanged |
| cache hit cancels embed in flight | E | delta, done stop | estimated | 0.000002 | +0.000002 |
| rerank timeout | E R | degraded retrieval_only, 6 passages | E + estimated | 0.000650 | 0.000671 |
| client disconnect | E R A | turn completes | 3 real | 0 | 0.001670 |
| deadline while streaming | E R A | delta, error | bound row | 0 | 0.009992 |
| deadline before answer headers | E R A | error | base + estimated | 0.009821 | 0.009992 |
| shutdown while streaming | E R A | delta, error | bound row | 0 | 0.009992 |
| reserve refused (limit 0) | none | degraded retrieval_only, 6 passages | none | 0 | 0 |
| answer top_up refused | E R | degraded retrieval_only, 6 passages | base | 0 | 0.000170 |
| rerank excess top_up refused | E | degraded retrieval_only, 6 passages | E | 0 | 0.000020 |
| retry top_up refused | E R A | error UNAVAILABLE | base + estimated | 0.009821 | 0.009992 |

No reservation was left open after any run of `probe.py`/`probe2.py` that printed the count. Every passages-only delta equalled a stored passage text.

## Abandoned stages and calls after a refusal

- Real row lock on `tenant_budget` held past the deadline at the rerank, answer and retry `top_up`: no request after it (rerank: only E; answer: only E R; retry: only the first A), no reservation left.
- A refused answer or retry `top_up` sent no further call (table). After a refused rerank `top_up` the only possible paid call is the answer, which has its own `top_up`.
- After settle the reservation is gone, so `top_up` is False (budget.py, `_MONTH_OF` then `_TOP_UP` under the month lock). `embed`, `rerank` and the first answer are each behind a `turn.emit`, which raises after `done`/`error`. A `reserve` that commits late only leaves a reservation for the dead-turn rule. The one gap needs a swallowed cancel (first finding).

## Kong: can a proxied reply carry `x-kong-response-latency`?

No. Read in the `kong:3.9.5` image (digest f39e2df1, extracted with `docker image save`, no container): `runloop/handler.lua:1579-1581` adds the header only when `ctx.KONG_PROXIED` is false; `init.lua:1102,1240` only ever set it to true. Error pages restore the same ctx (`Kong.handle_error`, 3.9.1 source). The `ai-proxy` exits in the image run before the upstream call. `kong/plugins/langfuse-tracer` changes no response header. Not run against a live Kong with a failing upstream; E9-T3 would show it on the wire.

## Checked and fine

- One way out: `git grep` for direct provider names and keys in `backend/src`: no hit.
- Model ids outside config.py/prices.py: only the existing `gate_thresholds.json`; diff adds none.
- Cache key, prompts, gate and thresholds: not changed by the diff. Passages-only and skipped-rerank turns set `cache_key = None`.
- Verifier: the diff adds no path that yields model text; refused paths end in `_passages_only` (stored text) or `error`.
- Zero-cost list matches arch 9.5 and the decided list; a proxied 5xx is charged its bound.
- `main.py`: budget and gateway share one transport, so settle sees the open calls (every `missing_usd` above).
- Gateway retry bound is now `worst_case_usd(body)` of the body sent.
- `tests/integration/test_budget.py`, `tests/llm_gateway`, `tests/chat_pipeline`: 291 passed on my Postgres with a dead `VALKEY_URL`. I did not read their asserts; the claims above rest on my probes.

## Pieces for later tickets

- E2-T12: call `_top_up` for the fallback body; refused = retrieval only. The `cancelling()` guard belongs before that call too.
- E4: bound parent/passage size; ingest reserves per batch (embed bytes, 3 attempts).
- E5: eval and judge callers need their own reservation and the eval tenant bound.
- E8: count skipped reranks and local 413s.
- E9-T1: check provider tokens <= body bytes (hidden template and schema tokens).

## Not checked

- Real provider usage, tokenizer bound, live Kong or ALB behaviour: no live calls.
- `ledger_export.py`, migration, RLS, SQL races: other lenses.
- ruff, mypy, the full integration suite, real Valkey: not run.
- A ledger append failure and a failing database at `top_up` were not in my stubs (code read only).
- The 8 KB passage cases and the over-1-MiB case are computed, not driven through the pipeline.

Probes: `probe/review-ai/` (`pg.sh`, `env.sh`, `probe.py`, `probe2.py`, `size.py`, outputs). Container `t13-rev-ai-pg` removed; worktree clean.
