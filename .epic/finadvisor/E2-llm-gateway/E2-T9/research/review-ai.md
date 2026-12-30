verdict: PASS
sha: 40e8ed3871afe44d064d46fe0c4ee21f36f37e2b

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/config.py:142 | `RERANK_CANDIDATES` accepts 1 to 5, below what the gate needs (`RERANK_TOP_N` has `ge=6` for this reason). The ticket asks only for > 0 (research Decision 10). | `RERANK_CANDIDATES=1`: a good reply gives one passage, gap = top - last = 0 (retrieval/gate.py:81-83) < 0.38, so every reranked question is refused. It fails closed. | `ge=6`, and in `test_sends_first_15_once` use 6 instead of 3. Or leave as the ticket says. |

No blocker or fix finding. No hostile reply gave a score on the wrong passage or a wrong score, none that a real transport can produce escaped `rerank_passages`, and none made a second call.

## Probes
| Probe | Result and evidence |
|---|---|
| One way out | `git grep -nE 'api\.openai\.com\|anthropic\|voyage\|OPENAI_API_KEY' -- src`: no hit. The call is `post_json("aux", ...)` (rerank.py:139). |
| Verifier bypass | Does not apply: the diff yields no text to a client, cache or stream. |
| Adversarial output | 54 replies below. |
| Refusal paths | Bad or no score: RRF order, `degraded=True`, every score None. gate.py:78 still answers `DEGRADED` for that; passages-only is E2-T11 (ticket), and nothing in `src` calls `rerank_passages` yet (grep). |
| Retry and degrade | One call in every case (0 when the request cannot be built); 500 and 429 in `FAILURES`. `post_json` has no retry, redirects are not followed, Kong `llm-aux` has `retries: 0` (kong/kong.yml.tmpl:29). |
| Money | 2xx: one row (usage, else estimated with 1000 output tokens). Non-2xx and timeout: no row; reservation and settle are E2-T13 (ticket; 09 9.5 settle step 2). No production caller yet. |
| Cache key | Does not apply. |
| Injection | The user message is one JSON string (rerank.py:126-127), so a passage cannot close its field. Out-of-set ids are ignored and the schema is checked. A passage that argues for a high score is not stopped by code (research Decision 4; public corpus). Live behaviour UNVERIFIED. |
| Prompt version | Does not apply: `RERANK_SYSTEM` is a constant with no version or cache key; the cassette matches on method and URL. |
| Model ids | `git grep -nE 'gpt-[0-9]\|text-embedding-' -- src ':!src/config.py' ':!src/llm_gateway/prices.py'`: only `gate_thresholds.json:4` (the fitted model, expected). |
| Config | See the two tables below. |
| Gate thresholds | `rerank_model` = `gpt-6-luna` = `RERANK_MODEL`; `fit_gate.py --check` and `check_gate_committed.py` exit 0. |
| Eval honesty | The demo set diff is the model name only; thresholds 0.68 and 0.37999999999999995 unchanged; `demo_set: true`; refusal precision 7/7 on a synthetic set (not a quality measurement). |

## Request body against the arch
| Field | Code | Sentence |
|---|---|---|
| route | `aux` | 12.2 stage 7: "in one call (`/llm/aux`)" |
| model | `rerank_model` | 12.10: "`RERANK_MODEL=gpt-6-luna` (must equal `AUX_MODEL`, boot check...)" (config.py:324) |
| reasoning_effort | `llm_reasoning_effort` = `none` | 12.2: "`{id, score 0-100}` per candidate, effort `none`"; 12.10: "`LLM_REASONING_EFFORT=none` (answer, degrade, aux)" |
| max_completion_tokens | 1000 | No arch sentence for rerank; research Decision 3 (D15, ASSUMPTION). 15 items fit; a `length` stop gives RRF order. |
| store | false | 12.4: "`store: false` is sent where the endpoint supports it" (through Kong UNCONFIRMED) |
| prompt_cache_options | `{"mode": "explicit"}`, no breakpoint | 12.4: "rerank and aux calls send explicit mode with no breakpoint" |
| stream | absent | ticket: "no stream" |
| response_format | strict `rerank_scores`, `{scores:[{id, score}]}` | 12.2: "structured output, `{id, score 0-100}`"; "The wrapper object and schema name are TBD". The 0-100 range is checked in code (rerank.py:93). |
| messages | system constant, one JSON user string | ticket Request section |

## Config defaults against the arch (12.10)
| Key | Code | `.env.example` | Arch |
|---|---|---|---|
| RERANK_MODEL | gpt-6-luna | gpt-6-luna | "`RERANK_MODEL=gpt-6-luna`" |
| RERANK_TIMEOUT_MS | 1500 | 1500 | "`RERANK_TIMEOUT_MS=1500`"; 12.2 "hard timeout 1,500 ms, no retry" |
| RERANK_TOP_N | 6 | 6 | "`RERANK_TOP_N=6`"; 12.2 "keep 6" |
| RERANK_CANDIDATES | 15 | 15 | "`RERANK_CANDIDATES=15`"; ADR-060 |

`docker-compose.yml` passes `RERANK_CANDIDATES` through.

## Hostile replies (scratch script, httpx MockTransport, through `rerank_passages`)
Good scores are score = id, so `wrong=[]` means each score is on its own passage. The `score 100` row changes candidate 0 to 100, so its "wrong" entry is the correct result. Ledger rows are (tokens_in, tokens_out, estimated).

| reply | outcome | calls | ledger rows |
|---|---|---|---|
| two choices, good first, bad second | SCORED [(14, 0.14), (13, 0.13), (12, 0.12)] wrong=[] | 1 | [(10, 5, False)] |
| two choices, bad first, good second | RRF order, degraded | 1 | [(10, 5, False)] |
| choices is dict keyed '0' | RRF order, degraded | 1 | [(487, 1000, True)] |
| choices is string | RRF order, degraded | 1 | [(487, 1000, True)] |
| choice is list | RRF order, degraded | 1 | [(487, 1000, True)] |
| message is string | RRF order, degraded | 1 | [(10, 5, False)] |
| message is list | RRF order, degraded | 1 | [(10, 5, False)] |
| no refusal key | SCORED [(14, 0.14), (13, 0.13), (12, 0.12)] wrong=[] | 1 | [(10, 5, False)] |
| refusal empty string | SCORED [(14, 0.14), (13, 0.13), (12, 0.12)] wrong=[] | 1 | [(10, 5, False)] |
| refusal false | SCORED [(14, 0.14), (13, 0.13), (12, 0.12)] wrong=[] | 1 | [(10, 5, False)] |
| finish STOP | RRF order, degraded | 1 | [(10, 5, False)] |
| finish tool_calls | RRF order, degraded | 1 | [(10, 5, False)] |
| content double encoded JSON string | RRF order, degraded | 1 | [(10, 5, False)] |
| content parts list | RRF order, degraded | 1 | [(10, 5, False)] |
| content fenced | RRF order, degraded | 1 | [(10, 5, False)] |
| content two documents | RRF order, degraded | 1 | [(10, 5, False)] |
| content UTF-8 BOM | RRF order, degraded | 1 | [(10, 5, False)] |
| body UTF-8 BOM | SCORED [(14, 0.14), (13, 0.13), (12, 0.12)] wrong=[] | 1 | [(10, 5, False)] |
| body UTF-16 | SCORED [(14, 0.14), (13, 0.13), (12, 0.12)] wrong=[] | 1 | [(10, 5, False)] |
| score -0 | SCORED [(14, 0.14), (13, 0.13), (12, 0.12)] wrong=[] | 1 | [(10, 5, False)] |
| score -0.0 | RRF order, degraded | 1 | [(10, 5, False)] |
| score 1e2 | RRF order, degraded | 1 | [(10, 5, False)] |
| score 100 | SCORED [(0, 1.0), (14, 0.14), (13, 0.13)] wrong=[(0, 1.0)] | 1 | [(10, 5, False)] |
| score 007 | RRF order, degraded | 1 | [(10, 5, False)] |
| score arabic-indic digit | RRF order, degraded | 1 | [(10, 5, False)] |
| score fullwidth digit string | RRF order, degraded | 1 | [(10, 5, False)] |
| score +5 | RRF order, degraded | 1 | [(10, 5, False)] |
| score object | RRF order, degraded | 1 | [(10, 5, False)] |
| id -0 | SCORED [(14, 0.14), (13, 0.13), (12, 0.12)] wrong=[] | 1 | [(10, 5, False)] |
| id 0e0 | RRF order, degraded | 1 | [(10, 5, False)] |
| duplicate scores key in content | RRF order, degraded | 1 | [(10, 5, False)] |
| duplicate score key in item | RRF order, degraded | 1 | [(10, 5, False)] |
| escaped duplicate key sc\u006fre | RRF order, degraded | 1 | [(10, 5, False)] |
| key Scores | RRF order, degraded | 1 | [(10, 5, False)] |
| ids 1..15 (one-based) | RRF order, degraded | 1 | [(10, 5, False)] |
| ids reversed order | SCORED [(14, 0.14), (13, 0.13), (12, 0.12)] wrong=[] | 1 | [(10, 5, False)] |
| deep nesting in ignored item | RRF order, degraded | 1 | [(10, 5, False)] |
| moderate nesting in ignored item | RRF order, degraded | 1 | [(10, 5, False)] |
| ignored item malformed (str score) | RRF order, degraded | 1 | [(10, 5, False)] |
| NaN outside content in body | SCORED [(14, 0.14), (13, 0.13), (12, 0.12)] wrong=[] | 1 | [(10, 5, False)] |
| duplicate choices keys, bad then good | SCORED [(14, 0.14), (13, 0.13), (12, 0.12)] wrong=[] | 1 | [(10, 5, False)] |
| duplicate choices keys, good then bad | RRF order, degraded | 1 | [(10, 5, False)] |
| duplicate finish_reason length then stop | SCORED [(14, 0.14), (13, 0.13), (12, 0.12)] wrong=[] | 1 | [(10, 5, False)] |
| error object beside choices | SCORED [(14, 0.14), (13, 0.13), (12, 0.12)] wrong=[] | 1 | [(10, 5, False)] |
| 201 with good body | SCORED [(14, 0.14), (13, 0.13), (12, 0.12)] wrong=[] | 1 | [(10, 5, False)] |
| 204 empty | RRF order, degraded | 1 | [(487, 1000, True)] |
| 302 bad Location | RRF order, degraded | 1 | [] |
| 302 idna Location | RRF order, degraded | 1 | [] |
| bad gzip header only | RRF order, degraded | 1 | [(487, 1000, True)] |
| usage is a string | SCORED [(14, 0.14), (13, 0.13), (12, 0.12)] wrong=[] | 1 | [(487, 1000, True)] |
| usage details is a string | SCORED [(14, 0.14), (13, 0.13), (12, 0.12)] wrong=[] | 1 | [(10, 5, False)] |
| usage huge ints | SCORED [(14, 0.14), (13, 0.13), (12, 0.12)] wrong=[] | 1 | [(10^400, 1, False)] |
| HTTP RemoteProtocolError | RRF order, degraded | 1 | [] |
| OSError from transport | ESCAPED OSError | 1 | [] |

- `OSError from transport` escapes only because the mock raises it raw; the real httpx transport maps socket and TLS errors to `httpx.TransportError`, which is caught. Not a finding.
- Slow ledger (200 ms append): default deadline keeps the scores, 1 call, 1 row; 50 ms deadline loses the good reply to RRF order, 1 row (the `shortcut:` at rerank.py:135-136).
- Duplicate keys in the outer envelope: the last one wins (`response.json()`), so `finish_reason` "length" then "stop" is accepted. The envelope is written by the provider's server, not by the model; the content, which the model writes, refuses repeated keys. Not a finding.
- `usage` of 10^400 reaches `ledger.append` unchanged: transport code from E2-T7, outside this diff, and it does not fail the call.

## Checked and fine
- Index mapping: ids index `candidates`, the same list whose texts were sent (rerank.py:164-174); ties keep RRF order.
- Exceptions: non-2xx, transport, InvalidURL, ValueError, RecursionError and deadline become `RerankUnavailable`; cancel and RuntimeError propagate (test). The error text is a status or class name, with no cause.
- `python scripts/fit_gate.py --check` from backend/: exit 0, `GATE_SCORE_MIN=0.68 GATE_GAP_MIN=0.37999999999999995 refusal precision 7/7, refused 7/7 of the refuse class, answered-recall 1.00 (synthetic DEMO set, not a quality measurement)`.
- `python scripts/check_gate_committed.py` (throwaway env values): exit 0, `thresholds match RERANK_MODEL=gpt-6-luna`.
- `pytest tests/unit/test_rerank.py tests/unit/test_gate.py tests/test_settings.py tests/test_model_lifecycle.py`: 194 passed.
- Worktree clean after all runs (`git status --porcelain` empty).

## Not checked
- Integration tests, docker compose, `make test-integration`: the tester owns that stack.
- Live reply shape, latency against 1,500 ms, score stability, `store` and cache fields through Kong: no key, no paid call (UNVERIFIED; E2-T2, E9-T1).
- 15 against 30 candidates (13.12): E5-T10.
- Budget reserve, redaction, the "no score" gate branch: later tickets own them.
