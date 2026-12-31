verdict: PASS
sha: 47cabb823839bbb10336c06d9a874ccfeaadd6af

AI-behaviour lens on `git diff 3155e8a..47cabb8` (shed.py, transport.py, two test files). No blocker, no fix.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note (N7, new in this round) | backend/src/llm_gateway/shed.py:73-78 | While a 429 level has an end time, every non-429 low reading is dropped, also one sent after the 429 (the turn's own retry). | Probe G: terra 429 `slow_down` `retry-after: 1`, the retry is a 200 with low tokens and reset `6m0s`. At t=1 the next turn calls terra (3155e8a: luna until 360 s). That reply's low reading starts the level again, so it costs one terra call (more if concurrent) per window. | None required. If wanted: a low reply may move the end later, never earlier. |
| note (N8, same behaviour at 3155e8a) | backend/src/llm_gateway/shed.py:76-78 | A 429 over a 429 takes the newer end time, also a shorter one. The comment "must not shorten ... a 429's level" says more than the guard does. | Probe H: `retry-after: 60` at t=0, an older call's 429 `retry-after: 2` lands at t=5; terra is called at t=7. Same at base. | Keep the later end, or narrow the comment. |
| note (N9) | backend/src/llm_gateway/shed.py:17-18,82 | `MAX_LEVEL_S` also caps `x-ratelimit-reset-tokens`; arch 12.15 and the ticket say a level ends at the header time. Not in decision.md. | A real limit over 1 h gives one extra call each hour, which 429s again. | One line in decision.md. |

Carried, unchanged code (gateway.py is not in the diff): N3, N5, N6 of attempt 3. N5 seen again (probe F: a terra `slow_down` with `retry-after: 1` is retried once, with its own top_up).

## Method
Scratch copies of HEAD and 3155e8a under /private/tmp/claude-501/s/498598513722/scratchpad/e2t12-ai2 (`head/`, `base/`, `probe/probe.py`), worktree venv. Every turn ran through `pipeline.answer` with the real `LLMGateway` and `KongTransport` over a local socket stub, an injected `ManualClock`, a recording budget fake (its `settle` reads `missing_usd`) and a fake ledger. No paid call. D1 = `degraded(answer_model_unavailable)`, D2 = `degraded(retrieval_only)`.

## Checked and fine

**Older terra call lands low-token 200 (reset 120ms) after a 429 `slow_down`, `retry-after: 60`**
| turn | t | routes | events | top_ups | missing_usd |
|---|---|---|---|---|---|
| 429 turn | 0 | answer, degrade | D1, done | 2 | 0 |
| older call ends | 5 | its own answer call | done | 1 | 0 |
| next | 5.2, 15, 59.9 | degrade | D1, done | 1 | 0 |
| next | 60 | answer | done | 1 | 0 |
3155e8a called `answer` at 5.2, so the defect of the last round is fixed.

**Luna 429 `slow_down` on `/llm/degrade`** (terra 500): answer, answer, degrade; D1, D2, done; `optional_aux_allowed()` False. Next turn, terra still 500: answer, answer, degrade; D1, done. Matches ticket row "degrade call goes on" and arch 12.15.

**Luna other 429 with terra short**
| turn | t | routes | events |
|---|---|---|---|
| terra 200 low, reset 60s | 0 | answer | done |
| luna `rate_limit_exceeded`, retry-after 60 | 0 | degrade | D1, D2, done |
| both short | 0, 59.9 | none | D2, done |
| both ended | 60 | answer | done |

**Unread 429 body** (cut, dripped, over 64 KiB; all carry `slow_down`)
| model | first turn | level after | next turn |
|---|---|---|---|
| terra, each of 3 | answer, degrade; D1, done (dripped: 1.0 s) | none | answer |
| luna, each of 3 | answer, answer, degrade; D1, D2, done | refused, no end time | answer, answer (terra still 500), no degrade; D2, done |
Code unknown: terra starts no level by itself (low headers still would), luna is "refused". This matches the ticket ("A 429 on terra starts it when its code is `slow_down`", "any real 429 from luna starts the luna level as refused") and decision.md line 127. Cost of the limit: a real `slow_down` in such a body is read as unknown, so terra gets no level and luna is refused until the 10 s test. At 3155e8a the dripped body was read in full after 3.2 s.

**429 with `retry-after: 1`** (terra, whole and dripped, `slow_down` and `rate_limit_exceeded`): answer, answer, degrade in all four, 3 top_ups, same as 3155e8a. Dripped took 3.0 s (base 7.3 to 9.4 s). Retry that succeeds: answer, answer, done. The read adds at most 1 s per 429 attempt, so at most 4 s of the 60 s turn deadline.

**Money**: each model call sent had its own top_up (first call by the D20 top_up in the pipeline, each retry and fallback one more); a skipped terra is covered by the D20 amount. 429 calls leave nothing open: the only non-zero `missing_usd` (0.018925) is in turns with two proxied terra 500s, and it is the same with and without a luna 429 (E2-T13 rule: a proxied 5xx is estimated).

**Verifiers, events, cache**: parser.py, gateway.py and pipeline.py are not in the diff. The new read runs only for status 429, so no 200 stream byte takes a new path.

**One way out, model ids**: the diff adds no URL, provider name or model id (grep of added lines empty; the `gpt-*` hits in prices.py and gate_thresholds.json are old).

**Constants**: `ERROR_BODY_LIMIT_S`, `ERROR_BODY_MAX_BYTES`, `MAX_LEVEL_S` have no key in arch 12.10. They are safety bounds on input from the provider, not values an operator tunes, and sit beside `LEDGER_WAIT_S`, `TEST_AFTER_S`, `RETRY_BACKOFF_S`, which follow the same pattern. No breach of CLAUDE.md rule 2 by that reading. N9 is the one arch difference.

**Tests**: `tests/llm_gateway` in the scratch copy of HEAD: 283 passed.

**Worktree**: HEAD 47cabb8, `git status --porcelain` empty at the end.

**Carried over from 3155e8a** (unchanged code, not run again except as seen above): slot acquire and release, breaker probe, no retry or fallback after the first token, cancel starts no new call, log content, luna answers not cached.

## Not checked
- Real OpenAI and Kong: the `slow_down` field, header names, how fast a real 429 body arrives. UNVERIFIED until E9-T1.
- Real `TenantBudget` on Postgres: budget.py is unchanged.
- Mutation runs of the new tests and the memory bound of a compressed 429 body: the code and security reviewers own them.
