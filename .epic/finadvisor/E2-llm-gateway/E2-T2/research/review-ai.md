verdict: FAIL live-verdicts-not-honest
sha: a487aa9c8e536f23fb0f5fdaf00ce9a6f0c7c3af

Paths are under `backend/scripts/spikes/` in the worktree. "Mock" = `httpx.MockTransport`, run through `worktree.py run E2-T2`.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | s_l1.py:426, s_e1.py:272, s_l1.py:343 | A run without `--live` does not check that it reached the stub | `up.sh live`, then a script without `--live`: mock with reply id `chatcmpl-real123` sent all 44 calls ($0.24) and all 2022 calls ($3.05, mock usage). Rerank is unpaced (s_e1.py:303). The note says "not measured (stub, no OpenAI key)", which is false, and `--out` overwrites the note. Paid data is thrown away | Without `--live`, `SystemExit` on the first chat reply whose id is not `STUB_REPLY_ID`, in both scripts |
| fix | s_e1.py:337 (samples at s_e1.py:212) | A rerank latency row needs only one sample; fast non-timeout errors are left out of the p95 | Mock: 999 of 1000 calls answer 429 at 15 and at 30: both rows print `p95 0 ms, n=1000, failures=999`, `Verdict: PASS`; the addendum would list them as PASS | Require enough samples, e.g. `len(times) * 1000 >= 997 * stats.calls`, and print the sample count instead of only `n=calls` |
| fix | s_l1.py:484, s_l1.py:491 | `complete` means all HTTP 200, not that every call gave a sample | Mock: 19 of 20 terra replies are `{"sufficient":false,"sentences":[]}`, one has a sentence: `first sentence after first delta` prints `ok=20/20`, `Verdict: PASS` from one sample. Output rate (491) does the same when `completion_tokens` is missing on most replies | Keep the sample counts in `summarize`; require them to equal `calls` (or the answerable-with-sentences count, with a stated minimum) and print them |
| fix | s_l1.py:469, s_l1.py:512 | A failed call counts as schema-invalid output | Mock: one 429 among the terra calls: `strict-schema streaming` prints `terra 20/21 valid`, `FAIL`, fallback "stop and report to the boss". The model produced no invalid output; the row does not show that a call failed | Count validity over status-200 replies, print `ok=` in the result, and fail for incomplete separately |
| note | s_l1.py:157, s_l1.py:423, s_e1.py:185 | Budget margin is thin and an abort writes nothing | No normal run aborts (table below). With `cache_write_tokens` missing S-E1 is $3.75 of $4 (6% left; a real token count above chars/4 by more than that ends the run late). Every non-200 is charged at the upper bound, so many 429s also abort: the mock with about all 500s stopped at $3.9991 with nothing written. A hedge run where every call passes 700 ms is $7.57 of $8, $8.27 without cache_write: abort near the end | Raise the defaults (5 and 10), or write the note from the finished calls before the `SystemExit` |
| note | s_e1.py:303 | A paced run is long and nothing is saved until the end | 3.1 h at 200k tokens/min (6.3 h hedged); a crash or Ctrl-C loses the paid data | Tell the person running it, or dump raw results as they come |
| note | s_e1.py:272 | The stub refusal in S-E1 reads only the rerank warm-up; embeddings replies are never checked | A Kong whose `aux` route is real and `embeddings` route is a stub passes `embedding query` | Accept: `up.sh` cannot build that mix |
| note | s_l1.py:121 | Answer body differs from arch 12.4: no section path, no `(as_of=..., jurisdiction=..., answer only from the sources)` suffix, no prior turns | Measured input is about 5.8k estimated tokens (1.8k policy + 4k); arch 12.9 counts 1.8k cached + 4.3k fresh. Close, so latency is comparable; quote accuracy and `sufficient` are measured on a slightly different prompt | Accept for a spike (ticket asks for passages and question only) |

## Live cost (mock; prompt = `len(json.dumps(body))//4`, output 800 per answer and 10 per rerank candidate; PRICES)
Sizes: policy 7,364 chars; passages 2,401-2,470 chars; answer input 5,831-5,847 estimated tokens; rerank 9,476 (15) and 18,722 (30).

| case | S-L1, 44 calls (budget $1) | S-E1, 2,022 calls (budget $4) | S-E1 with hedge (budget $8) |
|---|---|---|---|
| usage complete | $0.238 | $3.046 | analytic: $3.05 if no call passes 700 ms; $7.57 + warm-ups if all do |
| cache_write_tokens missing | $0.273 | $3.751 | analytic, all hedged: about $8.27, over $8 |
| 1% timeouts | $0.238 | $3.061 | not simulated; small addition |
| both | $0.273 | $3.759 | not simulated |

Hedge numbers are arithmetic: winner at actual usage, cancelled loser at the upper bound ($0.00168 and $0.00284). At the default $4, a hedge run can abort late; the note says to pass `--budget-usd 8`.

PRICES equal arch 12.3 (terra 1.00/0.05/5.00, luna 0.10/0.01/0.50, embed 0.02); cache write 1.25x input.

## Pacing (`pace_s`, per 1,000 calls)
| limit, tokens/min | 15 cand. | 30 cand. | both | both, hedged |
|---|---|---|---|---|
| 200,000 | 3.93 s, 1.09 h | 7.40 s, 2.05 h | 3.14 h | 6.29 h |
| 800,000 | 0.98 s, 0.27 h | 1.85 s, 0.51 h | 0.78 h | 1.58 h |
| 2,000,000 (capped at 1M) | 0.79 s, 0.22 h | 1.48 s, 0.41 h | 0.63 h | 1.26 h |

The limit is luna's header from the warm-up. Unpaced: all of S-L1 (44 sequential calls, about 7k tokens each with the output cap, far under terra 1M), the two S-E1 warm-ups and the 20 embedding calls (tiny). Without `--live` everything is unpaced (first finding).

## Every path to `Verdict: PASS`
`render_note`: `live` (the `--live` flag) and `row.passed`. No other path.

| row | must be true |
|---|---|
| terra first content delta | all measured HTTP 200 with a finish_reason; TTFT p50 <= 700 and p95 <= 1800 ms |
| first sentence after first delta | same; sentence p50 <= 350, p95 <= 700 ms over at least 1 sample |
| terra output rate | same; p50 >= 124 tok/s over at least 1 sample |
| terra full answer | same; 0.5 s + p95 < 8 s |
| rate tier | max `x-ratelimit-limit-tokens` terra >= 410,000 and luna >= 550,000 (no successful call needed) |
| strict-schema streaming | every measured and unanswerable reply of both models: 200, `stop`, no refusal, parses strictly |
| embedding query | no failed call, at least 1, p95 <= 350 ms |
| rerank 15/30 latency | at least 1 sample (valid or timeout), p95 < 700 ms |
| rerank 15/30 failures | calls >= 1000 and failures * 1000 <= 3 * calls |

`--n` has no minimum, so `--live --n 1` can PASS S-L1 rows on one call; the count is printed.

## Checked and fine
- Answer body vs ticket and arch 12.4: model, `reasoning_effort: none`, `max_completion_tokens` 1200, `stream`, `stream_options.include_usage`, `store: false`, explicit cache mode, one breakpoint on the static policy, strict `cited_answer` schema with `sufficient` first, S1..S6 enum, all required, no additional properties: all equal. Policy is 1,326 words and caps the answer at 180 words.
- Rerank body: luna, effort none, `max_completion_tokens` 1000 (recorded ASSUMPTION), `store: false`, explicit mode with no breakpoint, `{id, score}` strict schema, ids and text only: matches the ticket.
- Embedding body: `text-embedding-3-small`, `input`, `dimensions` 1024: matches.
- `--live` stub refusal through MockTransport with the real stub replies: both scripts exit on request 1 with no note (also tests/spikes, 33 passed). A fake server that gets past it: any one whose reply id is not `chatcmpl-stub` (the tests' `chatcmpl-x`, a replay cassette, a later test stub in `kong/`); mock with `chatcmpl-x` wrote "measured live".
- Thresholds in code equal the ticket table (700/1800, 350/700, 124, < 8 s, 410k/550k, <= 350, < 700, 0.3% of >= 1000). Each live FAIL row prints the ticket fallback; "same" for terra full answer is read as the row above (cut output tokens).
- A run without `--live` writes `UNVERIFIED` for every row and record, no PASS; the committed notes do.
- Rerank failure counting: timeout over the whole logical call, no retry, hedge fails only if both fail, a second request cancelled before it is sent is not charged.

## Not checked
- Real token counts against chars/4, real usage fields under explicit cache mode, whether OpenAI accepts `prompt_cache_options` and the schema names, latency, quality: UNVERIFIED, only a live run shows them.
- `up.sh`, `kong-live.yml`, docker, port 8100: infra reviewer.
