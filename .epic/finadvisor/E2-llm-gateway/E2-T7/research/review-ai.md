verdict: PASS
sha: f364af575964e6480a1cd5a08f2f843267bd0208

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/llm_gateway/transport.py `_UsageTap._read` (the `choices == []` test) | The tap takes `usage` only from a `choices: []` chunk. `openai_adapter.read_chunk` takes it from any chunk. | Stub: finish chunk `{"choices":[{"index":0,"delta":{},"finish_reason":"stop"}],"usage":{100/64/32/20}}`. The caller gets `usage` (100/20) and `done:stop`; the ledger gets in=364 out=1200 cost=0.00645500 est=True. Over-count. The ticket names the `choices: []` chunk. | None now. Compare with real usage in E9-T1. |
| note | backend/src/llm_gateway/transport.py `_append` (bytes / 3 estimate) | An estimated row can be below the real cost. | See "Can an estimate be too low". The ticket accepts it (formula prescribed, marked ASSUMPTION); the code has a `shortcut:` comment. | Check in E9-T1. |
| note | backend/src/llm_gateway/transport.py `stream` (the `finally`) | The row is written only when the caller exhausts or closes the event stream. | Stubs: `aclose`, task cancel and dropped generator (after `gc.collect`) after the first delta each wrote one est. row. A caller that holds the generator after `done` without closing it has no row yet. | For E2-T11/T13: exhaust or `aclose()` the stream before settle. |
| note | backend/tests/fixtures/cassettes/openai_*.json | The chunks have only `choices` / `usage`: no `id`, `model`, `delta.role` or `usage: null`, and no rate-limit headers. No request body is stored (replay matches method and URL, as the ticket says). | The match with the live wire shape is UNVERIFIED; the files and docs/testing.md say so. The shape equals what E2-T6 sends to and parses (`/llm/answer`, `/llm/degrade`, `choices[0].delta.content`, `finish_reason`, `choices: []` usage, `[DONE]`). | Record in E9-T1. |

## Stub runs
Real `LLMGateway` + `KongTransport`, `httpx.MockTransport`, fake ledger. Chat model `gpt-6.1-terra` (in 1.00, cached 0.05, write 1.25, out 5.00 per 1M). Request body 1090 bytes, so an estimate is in = ceil(1090/3) = 364, out = 1200: (364x1.25 + 1200x5) / 1e6 = 0.006455.
Usage "U" = prompt 100, cached 64, write 32, completion 20: (4x1 + 64x0.05 + 32x1.25 + 20x5) / 1e6 = 0.0001472.
"full" = delta,citation,delta,citation,usage,done:stop.

| input | events | ledger rows (in / out / cost / estimated) | by hand |
|---|---|---|---|
| 200 with U (also in 1-byte chunks, also gzip) | full | 100/20/0.0001472/F | U |
| 200 usage 6100/1800/0/800 | full | 6100/800/0.00839/F | 4300x1 + 1800x0.05 + 800x5 = 8390 |
| 200 cut before first token, then 200 | full, 2 calls | 364/1200/0.006455/T and U/F | estimate + U |
| 200 cut before first token, twice | error:UNAVAILABLE | two rows 364/1200/0.006455/T | estimate x2 |
| 200 cut after first token | delta,citation,error:UPSTREAM_INTERRUPTED | 364/1200/0.006455/T | estimate |
| 200, clean EOF, no bytes | error:UPSTREAM_INTERRUPTED | 364/1200/0.006455/T | estimate |
| 429 retry-after 0, then 200 | full, 2 calls | one row, U/F | U |
| 429 without retry-after | error:UNAVAILABLE, 1 call | none | 0 |
| 500 twice | error:UNAVAILABLE, 2 calls | none | 0 |
| cached+written above prompt: 100/80/50/10 | full | 100/10/0.0002165/F | 100 + 80x0.05 + 50x1.25 + 10x5 = 216.5 |
| negative cached -5, write -1 (100, out 20) | full | 100/20/0.0002/F | 100 + 100 = 200 |
| negative prompt; negative completion; missing prompt; missing completion | full | 364/1200/0.006455/T | estimate |
| no `prompt_tokens_details` | full | 100/20/0.0002/F | 200 |
| no usage chunk | delta..done:stop, no usage | 364/1200/0.006455/T | estimate |
| model refusal delta, U | refusal:POLICY,usage,done:refusal | U/F | U |
| sufficient=false, U | refusal:INSUFFICIENT_CONTEXT,usage,done:refusal | U/F | U |
| finish_reason length, U | delta,citation,usage,done:length | U/F | U |
| unparsable chunk before the usage chunk | ..error:UPSTREAM_INTERRUPTED | 364/1200/0.006455/T | estimate |
| degrade, 6100/1800/0/800 (`gpt-6-luna`) | full | 6100/800/0.000848/F | 430 + 18 + 400 = 848 |
| consumer aclose / cancel / drop after first delta | (stopped) | 364/1200/0.006455/T each | estimate |
| post_json embeddings, prompt 40 (`text-embedding-3-small`) | ok | 40/0/0.0000008/F | 40x0.02 |
| post_json embeddings, no usage (17-token estimate) | ok | 17/0/0.00000034/T | 17x0.02 |
| post_json aux 9000/150 | ok | 9000/150/0.000975/F | 900 + 75; equals arch 12.9 rerank |
| post_json aux, no usage / 200 non-JSON body (65 bytes, cap 1000) | ok / JSONDecodeError | 22/1000/0.00050275/T | 22x0.125 + 1000x0.5 |
| post_json aux 500, 429 | HTTPStatusError | none | 0 |

## Event stream equals the old one
The same script ran the gateway on origin/master code and on HEAD: all 24 stream cases and degrade gave byte-identical event JSON. `openai_adapter.py` and `parser.py` are unchanged; `gateway.py` only passes ids. The abandon and post_json cases were not compared (they check rows). Only timing differs: the generator can wait up to 0.1 s for the write after its last event.

## Can an estimate be too low
Yes. It is low when real input tokens exceed bytes/3 and the unused output allowance does not cover the gap: real_in x input-or-write rate + real_out x 5 > ceil(bytes/3) x 1.25 + 1200 x 5 (terra). Input: an interrupted long answer (output near the cap) over dense text below 3 bytes per token (digit tables, hex, ids, base64). Real token counts: UNVERIFIED (no tokenizer or live call). The ticket prescribes this formula. Also no row at all for a cancel or timeout before response headers (stream) or before the full body (post_json); already decided in decision.md (E2-T7 research) and left to E2-T13.

## Probes of sde:review-ai
| probe | result |
|---|---|
| One way out | pass: no provider URL or key in the diff; grep of `backend/src/llm_gateway` for anthropic/voyage/api.openai.com is empty |
| Verifier bypass | does not apply: no change to any path that yields text (events identical) |
| Adversarial output | does not apply: parser unchanged |
| Refusal paths | pass for the billed model refusal and sufficient=false (rows above); gate reasons do not apply |
| Retry and degrade | pass: rows above; degrade policy itself does not apply (not in this ticket) |
| Money | pass for one row per billed reply; reservation and settle do not apply (E2-T13) |
| Cache key | does not apply |
| Injection | does not apply |
| Prompt version | does not apply: no prompt change |
| Model ids | pass: the only hits outside config.py are the four rows and fallback in prices.py |
| Config | pass: estimate uses `answer_max_completion_tokens` (default 1200 = arch 12.10). `LEDGER_WAIT_S`, `LEDGER_WRITE_LIMIT_S` are fixed safety limits |
| Gate thresholds | does not apply |
| Eval honesty | does not apply |

## Checked and fine
- Prices: `prices.py` = ticket table (all four columns). in / cached / out equal arch 12.3 and ADR-055 (embeddings 0.02). Arch and ADR have no write column; 1.25x input holds for the three chat rows.
- Cassettes: `CI=true REPLAY_STRICT=1 pytest tests/llm_gateway` = 183 passed, the seven `test_all_replay_offline` cases included. `grep -il 'authorization\|api-key'` over the cassettes is empty. docs/testing.md marks them "UNVERIFIED (hand-made, not recorded)", and each file has a `note`.
- Contextvar `tenant_id` is bound by auth/principal.py as a UUID string, which `_append` parses.
- `git status --porcelain` in the worktree is empty; probe files are in the session scratchpad.

## Not checked
- Migration 0007, RLS, integration test, compose and image checks: the integration slot belongs to the database part.
- Live OpenAI/Kong usage fields and real token counts: no key, no paid call (UNVERIFIED).
- `EMBED_MODEL` still defaults to `voyage-4` (config.py:170), which would be priced as `gpt-6.2-sol` (over-count). No caller uses `post_json` yet; E2-T8 changes it.
